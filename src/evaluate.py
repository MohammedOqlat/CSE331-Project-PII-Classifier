"""
evaluate.py - compares the tool's output with the HUMAN-REVIEWED labels (FR-05).

Two views of the same results:

A) Case level - every field gets exactly one outcome:
     correct   : same id_roles AND same sensitivity as the reference
                 (or: reference says 'needs review' and the tool also sent it to review)
     missed    : tool answered REVIEW_NEEDED but the reference has a definite answer
                 (the tool failed to classify - safe, but it is a miss)
     incorrect : tool gave a definite answer that differs from the reference,
                 or the reference says 'needs review' but the tool answered confidently

B) Label level - precision and recall for each label (direct, quasi, none, low, medium, high),
   counted only on fields where the reference has a definite answer.
     precision = TP / (TP + FP)   "when the tool says this label, how often is it right?"
     recall    = TP / (TP + FN)   "of all fields that really have this label, how many did it find?"
   A REVIEW_NEEDED answer gives no label, so it counts as a false negative (FN) for the true label.

Review statistics: how often the tool asks for review and whether those requests were right.
"""
from engine import REVIEW
from loader import ROLES, SENSITIVITY_LEVELS


def _ratio(num, den):
    return None if den == 0 else round(num / den, 3)


def evaluate(fields, results, reference, split="all"):
    """
    fields    : rows from load_fields()
    results   : rows from engine.classify_rows()   (same order as fields)
    reference : dict from load_reference()
    split     : 'dev', 'test' or 'all'
    Returns a dict with 'counts', 'labels', 'review', 'errors', 'pending_reviews'.
    """
    problems = [f["field_id"] for f in fields if f["field_id"] not in reference]
    if problems:
        raise ValueError("no reference label for: " + ", ".join(problems))

    chosen = [(f, r) for f, r in zip(fields, results) if split == "all" or f["split"] == split]
    if not chosen:
        raise ValueError(f"no fields in split '{split}'")

    counts = {"correct": 0, "missed": 0, "incorrect": 0}
    errors = []
    label_stats = {lab: {"tp": 0, "fp": 0, "fn": 0} for lab in ROLES + SENSITIVITY_LEVELS}
    pred_review = ref_review = both_review = 0
    pending = 0

    for f, res in chosen:
        ref = reference[f["field_id"]]
        if ref["reviewed_by"].lower() == "pending":
            pending += 1
        tool_review = res["id_roles"] == REVIEW
        want_review = ref["review_needed"] == "yes"
        pred_review += tool_review
        ref_review += want_review
        both_review += tool_review and want_review

        pred_roles = set() if tool_review else set(res["id_roles"].split("|"))
        pred_sens = None if tool_review else res["sensitivity"]

        # ----- case level -----
        if want_review:
            outcome = "correct" if tool_review else "incorrect"
        elif tool_review:
            outcome = "missed"
        else:
            same = pred_roles == set(ref["roles"]) and pred_sens == ref["sensitivity"]
            outcome = "correct" if same else "incorrect"
        counts[outcome] += 1
        if outcome != "correct":
            errors.append({
                "field_id": f["field_id"], "scenario": f["scenario"], "field_name": f["field_name"],
                "outcome": outcome,
                "tool_roles": res["id_roles"], "tool_sensitivity": res["sensitivity"],
                "reference_roles": "|".join(ref["roles"]) or "REVIEW_NEEDED",
                "reference_sensitivity": ref["sensitivity"] or "REVIEW_NEEDED",
                "rules_fired": res["rule_ids_fired"],
            })

        # ----- label level (only where the reference is definite) -----
        if not want_review:
            ref_labels = set(ref["roles"]) | {ref["sensitivity"]}
            pred_labels = pred_roles | ({pred_sens} if pred_sens else set())
            for lab, st in label_stats.items():
                if lab in ref_labels and lab in pred_labels:
                    st["tp"] += 1
                elif lab in pred_labels:
                    st["fp"] += 1
                elif lab in ref_labels:
                    st["fn"] += 1

    n = len(chosen)
    labels = []
    for lab, st in label_stats.items():
        labels.append({"label": lab, **st,
                       "precision": _ratio(st["tp"], st["tp"] + st["fp"]),
                       "recall": _ratio(st["tp"], st["tp"] + st["fn"])})
    return {
        "split": split,
        "total": n,
        "counts": counts,
        "percent": {k: round(100 * v / n, 1) for k, v in counts.items()},
        "labels": labels,
        "review": {
            "tool_flagged": pred_review,
            "review_rate_percent": round(100 * pred_review / n, 1),
            "reference_needs_review": ref_review,
            "review_precision": _ratio(both_review, pred_review),
            "review_recall": _ratio(both_review, ref_review),
        },
        "errors": errors,
        "pending_reviews": pending,
    }


def format_report(rep):
    """Plain-text summary for the console / report."""
    c, p = rep["counts"], rep["percent"]
    lines = [
        f"=== Evaluation on split '{rep['split']}' ({rep['total']} fields) ===",
        f"correct   : {c['correct']:>3}  ({p['correct']}%)",
        f"missed    : {c['missed']:>3}  ({p['missed']}%)   [tool sent to REVIEW_NEEDED but a definite label exists]",
        f"incorrect : {c['incorrect']:>3}  ({p['incorrect']}%)",
        "",
        f"{'label':<10}{'TP':>4}{'FP':>4}{'FN':>4}{'precision':>11}{'recall':>9}",
    ]
    for l in rep["labels"]:
        pr = "n/a" if l["precision"] is None else f"{l['precision']:.2f}"
        rc = "n/a" if l["recall"] is None else f"{l['recall']:.2f}"
        lines.append(f"{l['label']:<10}{l['tp']:>4}{l['fp']:>4}{l['fn']:>4}{pr:>11}{rc:>9}")
    r = rep["review"]
    show = lambda x: "n/a" if x is None else x
    lines += [
        "",
        f"review rate      : {r['tool_flagged']}/{rep['total']} = {r['review_rate_percent']}%",
        f"review precision : {show(r['review_precision'])}  (flagged cases that really needed review)",
        f"review recall    : {show(r['review_recall'])}  (cases needing review that the tool flagged)",
    ]
    if rep["errors"]:
        lines.append("")
        lines.append("Cases that are not 'correct':")
        for e in rep["errors"]:
            lines.append(f"  {e['field_id']} {e['scenario']}/{e['field_name']}: {e['outcome']} - "
                         f"tool {e['tool_roles']}/{e['tool_sensitivity']} vs reference "
                         f"{e['reference_roles']}/{e['reference_sensitivity']}")
    if rep["pending_reviews"]:
        lines.append("")
        lines.append(f"WARNING: {rep['pending_reviews']} reference label(s) still have reviewed_by = 'pending'. "
                     f"Labels count as human-reviewed only after a team member checks them.")
    return "\n".join(lines)

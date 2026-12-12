"""
kanon.py - class sizes for quasi-identifiers (FR-04, objective O3).

An "equivalence class" is a group of records that share exactly the same values for the chosen
quasi-identifiers (QIs). Class size = how many records are in that group.
  - class size 1  -> that person is UNIQUE: anyone who knows those QI values finds them.
  - the smallest class size in the table is the 'k' of k-anonymity.
This file only MEASURES k. It does not anonymise anything.

SEC-02 gate: if a column of the records file is classified as a DIRECT identifier we refuse to
continue, because the file should not contain it at all (data minimisation).
"""
from collections import Counter

from engine import classify_field, REVIEW
from loader import RECORD_KEY


def class_sizes(rows, qis):
    """Return a Counter: {(value1, value2, ...): number_of_records}."""
    return Counter(tuple(row[q] for q in qis) for row in rows)


def summarize(sizes, total, thresholds=(3, 5)):
    """Numbers we report for one QI set."""
    unique_records = sum(1 for n in sizes.values() if n == 1)      # each size-1 class = 1 record
    summary = {
        "classes": len(sizes),
        "min_k": min(sizes.values()),
        "max_class": max(sizes.values()),
        "unique_records": unique_records,
        "unique_percent": round(100 * unique_records / total, 1),
    }
    for t in thresholds:
        small = sum(n for n in sizes.values() if n < t)             # records in classes smaller than t
        summary[f"records_in_classes_below_{t}"] = small
        summary[f"percent_below_{t}"] = round(100 * small / total, 1)
    return summary


def select_columns(columns, scenario, rules):
    """
    Classify every column of the records file (the OTHER columns act as its context) and sort them:
      - quasi-identifiers  : role contains 'quasi'
      - others             : kept for information (e.g. a sensitive attribute)
    Raises ValueError if a direct identifier is present (SEC-02).
    Returns (qis, info) where info maps column -> classification result.
    """
    info, qis, problems = {}, [], []
    for col in columns:
        others = [c for c in columns if c != col]
        res = classify_field(col, scenario, others, rules)
        info[col] = res
        roles = res["id_roles"].split("|")
        if "direct" in roles:
            problems.append(f"column '{col}' is a direct identifier ({res['rule_ids_fired']}); "
                            f"remove it before analysing (SEC-02)")
        elif res["id_roles"] == REVIEW:
            problems.append(f"column '{col}' needs human review - classify it before running k-analysis")
        elif "quasi" in roles:
            qis.append(col)
    if problems:
        raise ValueError("; ".join(problems))
    return qis, info


def sweep(rows, qis):
    """Add the QIs one by one and report how class sizes shrink. Returns a list of summaries."""
    table = []
    for i in range(1, len(qis) + 1):
        subset = qis[:i]
        s = summarize(class_sizes(rows, subset), len(rows))
        s["quasi_identifiers"] = "+".join(subset)
        table.append(s)
    return table

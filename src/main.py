"""
main.py - command line interface for the Context-Aware PII Classification Tool.

Commands (run from the repository root):
  python src/main.py classify --field date_of_birth --scenario healthcare --context postal_code,sex
  python src/main.py classify-file                     # classify data/fields.csv -> results/results.csv
  python src/main.py evaluate --split test             # compare with human-reviewed labels
  python src/main.py kanon                             # class sizes for the university records
  python src/main.py run-all                           # everything above, in order (reproducible run)
"""
import argparse
import csv
import sys
from pathlib import Path

from engine import classify_field, classify_rows
from evaluate import evaluate, format_report
from kanon import class_sizes, select_columns, summarize, sweep
from loader import (SCENARIOS, ValidationError, load_fields, load_records,
                    load_reference, load_rules, split_list)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"

RESULT_COLUMNS = ["field_id", "scenario", "field_name", "context_fields", "id_roles", "sensitivity",
                  "rule_ids_fired", "rules_overridden", "explanation"]


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ---------------- commands ----------------
def cmd_classify(args):
    rules = load_rules(args.rules)
    context = split_list(args.context, ",")
    res = classify_field(args.field, args.scenario, context, rules)
    print(f"field        : {args.field}")
    print(f"scenario     : {args.scenario}")
    print(f"context      : {', '.join(context) or '(none)'}")
    print(f"id_roles     : {res['id_roles']}")
    print(f"sensitivity  : {res['sensitivity']}")
    print(f"rules fired  : {res['rule_ids_fired'] or '(none)'}"
          + (f"   (overridden by a more specific rule: {res['rules_overridden']})" if res['rules_overridden'] else ""))
    print(f"explanation  : {res['explanation']}")


def cmd_classify_file(args):
    rules = load_rules(args.rules)
    fields = load_fields(args.input)
    results = classify_rows(fields, rules)
    write_csv(Path(args.output), RESULT_COLUMNS, results)
    flagged = sum(1 for r in results if r["id_roles"] == "REVIEW_NEEDED")
    print(f"classified {len(results)} fields -> {args.output}   ({flagged} flagged REVIEW_NEEDED)")


def cmd_evaluate(args, quiet=False):
    rules = load_rules(args.rules)
    fields = load_fields(args.input)
    reference = load_reference(args.reference)
    results = classify_rows(fields, rules)
    rep = evaluate(fields, results, reference, args.split)
    print(format_report(rep))
    write_csv(RESULTS / f"metrics_{args.split}.csv",
              ["label", "tp", "fp", "fn", "precision", "recall"], rep["labels"])
    write_csv(RESULTS / f"errors_{args.split}.csv",
              ["field_id", "scenario", "field_name", "outcome", "tool_roles", "tool_sensitivity",
               "reference_roles", "reference_sensitivity", "rules_fired"], rep["errors"])
    print(f"\nwritten: results/metrics_{args.split}.csv, results/errors_{args.split}.csv")


def cmd_kanon(args):
    rules = load_rules(args.rules)
    columns, rows = load_records(args.records)
    auto_qis, info = select_columns(columns, args.scenario, rules)     # also enforces SEC-02
    qis = split_list(args.qi, ",") if args.qi else auto_qis
    unknown = [q for q in qis if q not in columns]
    if unknown:
        raise ValidationError([f"unknown QI column(s): {', '.join(unknown)}"])

    print(f"records: {len(rows)}   scenario: {args.scenario}")
    print("column classification (other columns used as context):")
    for col in columns:
        print(f"  {col:<16} {info[col]['id_roles']:<14} {info[col]['sensitivity']:<8} rules: {info[col]['rule_ids_fired']}")
    print(f"quasi-identifiers used: {', '.join(qis)}"
          + ("  (chosen automatically by the classifier)" if not args.qi else "  (chosen by --qi)"))

    sizes = class_sizes(rows, qis)
    s = summarize(sizes, len(rows))
    print("\n--- class sizes for the full QI set ---")
    print(f"equivalence classes      : {s['classes']}")
    print(f"smallest class (k)       : {s['min_k']}")
    print(f"largest class            : {s['max_class']}")
    print(f"unique records (size 1)  : {s['unique_records']}  ({s['unique_percent']}%)")
    print(f"records in classes < 3   : {s['records_in_classes_below_3']}  ({s['percent_below_3']}%)")
    print(f"records in classes < 5   : {s['records_in_classes_below_5']}  ({s['percent_below_5']}%)")

    table = sweep(rows, qis)
    print("\n--- adding one QI at a time ---")
    print(f"{'QIs':<55}{'classes':>8}{'min k':>7}{'unique':>8}{'unique %':>10}")
    for t in table:
        print(f"{t['quasi_identifiers']:<55}{t['classes']:>8}{t['min_k']:>7}{t['unique_records']:>8}{t['unique_percent']:>10}")

    class_rows = [dict(zip(qis, key), class_size=n) for key, n in sizes.items()]
    class_rows.sort(key=lambda r: (r["class_size"], *[r[q] for q in qis]))
    write_csv(RESULTS / "class_sizes.csv", qis + ["class_size"], class_rows)
    write_csv(RESULTS / "kanon_sweep.csv",
              ["quasi_identifiers", "classes", "min_k", "max_class", "unique_records", "unique_percent",
               "records_in_classes_below_3", "percent_below_3", "records_in_classes_below_5", "percent_below_5"],
              table)
    print("\nwritten: results/class_sizes.csv (unique matches are the rows with class_size = 1), results/kanon_sweep.csv")


def cmd_run_all(args):
    print("##### 1. classify data/fields.csv #####")
    cmd_classify_file(args)
    for split in ("dev", "test", "all"):
        print(f"\n##### 2. evaluate ({split}) #####")
        args.split = split
        cmd_evaluate(args)
    print("\n##### 3. class sizes #####")
    cmd_kanon(args)


# ---------------- argument parsing ----------------
def build_parser():
    p = argparse.ArgumentParser(description="Context-Aware PII Classification Tool (CSE 331, Team 2)")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp, kanon=False, evaluation=False):
        sp.add_argument("--rules", default=str(DATA / "rules.csv"))
        if kanon:
            sp.add_argument("--records", default=str(DATA / "records_university.csv"))
            sp.add_argument("--scenario", default="university", choices=SCENARIOS)
            sp.add_argument("--qi", default="", help="comma list of QI columns (default: chosen by the classifier)")
        else:
            sp.add_argument("--input", default=str(DATA / "fields.csv"))
        if evaluation:
            sp.add_argument("--reference", default=str(DATA / "reference_labels.csv"))

    a = sub.add_parser("classify", help="classify one field")
    a.add_argument("--field", required=True)
    a.add_argument("--scenario", required=True, choices=SCENARIOS)
    a.add_argument("--context", default="", help="comma list of the other fields released with it")
    a.add_argument("--rules", default=str(DATA / "rules.csv"))
    a.set_defaults(func=cmd_classify)

    b = sub.add_parser("classify-file", help="classify every row of fields.csv")
    common(b)
    b.add_argument("--output", default=str(RESULTS / "results.csv"))
    b.set_defaults(func=cmd_classify_file)

    c = sub.add_parser("evaluate", help="precision/recall against human-reviewed labels")
    common(c, evaluation=True)
    c.add_argument("--split", default="all", choices=["dev", "test", "all"])
    c.set_defaults(func=cmd_evaluate)

    d = sub.add_parser("kanon", help="class sizes for quasi-identifiers")
    common(d, kanon=True)
    d.set_defaults(func=cmd_kanon)

    e = sub.add_parser("run-all", help="full reproducible run")
    common(e, evaluation=True)
    e.add_argument("--output", default=str(RESULTS / "results.csv"))
    e.add_argument("--records", default=str(DATA / "records_university.csv"))
    e.add_argument("--scenario", default="university", choices=SCENARIOS)
    e.add_argument("--qi", default="")
    e.set_defaults(func=cmd_run_all)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except ValidationError as err:
        print("INPUT REJECTED:", file=sys.stderr)
        for problem in err.problems:
            print("  - " + problem, file=sys.stderr)
        return 1
    except ValueError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

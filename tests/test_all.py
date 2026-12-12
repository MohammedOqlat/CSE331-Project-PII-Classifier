"""
Unit tests (run from the repository root:  python -m unittest discover -s tests -v)

Each test builds a tiny input in a temporary folder, so it never touches the real data.
Test names say which requirement they cover.
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from engine import REVIEW, classify_field                      # noqa: E402
from evaluate import evaluate                                    # noqa: E402
from kanon import class_sizes, select_columns, summarize        # noqa: E402
from loader import (FIELDS_COLUMNS, RULES_COLUMNS, ValidationError, load_fields,   # noqa: E402
                    load_records, load_rules)

ROOT = Path(__file__).resolve().parent.parent
RULES = load_rules(ROOT / "data" / "rules.csv")      # the team's real rule file


def write_csv(folder, name, header, rows):
    path = Path(folder) / name
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path


def good_field(**over):
    row = {"field_id": "T1", "scenario": "university", "field_name": "gpa", "sample_value": "3.4",
           "context_fields": "", "split": "dev", "synthetic": "yes"}
    row.update(over)
    return [row[c] for c in FIELDS_COLUMNS]


class LoaderTests(unittest.TestCase):          # FR-01, SEC-01, SEC-02
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def load(self, rows, header=FIELDS_COLUMNS):
        return load_fields(write_csv(self.tmp.name, "f.csv", header, rows))

    def test_valid_file_loads(self):
        self.assertEqual(len(self.load([good_field()])), 1)

    def test_missing_column_rejected(self):
        with self.assertRaises(ValidationError) as cm:
            self.load([["T1", "university", "gpa"]], header=["field_id", "scenario", "field_name"])
        self.assertIn("missing column", str(cm.exception))

    def test_extra_column_rejected(self):                    # SEC-02
        row = good_field() + ["secret"]
        with self.assertRaises(ValidationError) as cm:
            self.load([row], header=FIELDS_COLUMNS + ["real_name"])
        self.assertIn("extra column", str(cm.exception))

    def test_unknown_scenario_rejected(self):                # FR-01
        with self.assertRaises(ValidationError):
            self.load([good_field(scenario="banking")])

    def test_not_synthetic_flag_rejected(self):              # SEC-01
        with self.assertRaises(ValidationError):
            self.load([good_field(synthetic="no")])

    def test_real_looking_email_rejected(self):              # SEC-01
        with self.assertRaises(ValidationError):
            self.load([good_field(field_name="email", sample_value="ahmad@gmail.com")])

    def test_example_email_accepted(self):
        self.load([good_field(field_name="email", sample_value="a@example.test")])

    def test_real_looking_phone_rejected(self):              # SEC-01
        with self.assertRaises(ValidationError):
            self.load([good_field(field_name="phone", sample_value="0791234567")])

    def test_unmarked_name_rejected(self):                   # SEC-01
        with self.assertRaises(ValidationError):
            self.load([good_field(field_name="full_name", sample_value="Omar Haddad")])

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValidationError):
            self.load([good_field(), good_field()])

    def test_bad_rule_file_rejected(self):
        bad = ["R1", "any", "fuzzy", "x", "", "direct", "high", "why"]    # match_type 'fuzzy'
        with self.assertRaises(ValidationError):
            load_rules(write_csv(self.tmp.name, "r.csv", RULES_COLUMNS, [bad]))


class EngineTests(unittest.TestCase):          # FR-02, FR-03, SEC-03
    def test_direct_identifier_with_explanation(self):
        r = classify_field("national_id_number", "university", [], RULES)
        self.assertEqual((r["id_roles"], r["sensitivity"]), ("direct", "high"))
        self.assertTrue(r["explanation"])                     # FR-03

    def test_context_changes_the_label(self):                # context-awareness
        alone = classify_field("gender", "university", [], RULES)
        combined = classify_field("gender", "university", ["birth_date", "postal_code"], RULES)
        self.assertEqual(alone["id_roles"], "none")
        self.assertEqual(combined["id_roles"], "quasi")
        self.assertIn("R13", combined["rules_overridden"] + combined["rule_ids_fired"])
        self.assertEqual(combined["rules_overridden"], "R14")

    def test_same_field_different_scenario(self):            # context-awareness
        self.assertEqual(classify_field("name", "university", [], RULES)["id_roles"], "direct")
        self.assertEqual(classify_field("name", "shopping", [], RULES)["id_roles"], REVIEW)

    def test_multi_label(self):
        r = classify_field("home_address", "healthcare", [], RULES)
        self.assertEqual(r["id_roles"], "direct|quasi")

    def test_sensitivity_independent_of_role(self):          # role and sensitivity are separate
        r = classify_field("diagnosis", "healthcare", [], RULES)
        self.assertEqual((r["id_roles"], r["sensitivity"]), ("none", "high"))

    def test_unknown_field_goes_to_review(self):             # SEC-03
        r = classify_field("favourite_colour", "shopping", [], RULES)
        self.assertEqual(r["id_roles"], REVIEW)
        self.assertEqual(r["sensitivity"], REVIEW)

    def test_ambiguous_bare_id_goes_to_review(self):         # SEC-03
        self.assertEqual(classify_field("id", "healthcare", [], RULES)["id_roles"], REVIEW)

    def test_conflicting_rules_go_to_review(self):           # SEC-03
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        rows = [["A1", "any", "exact", "code", "", "direct", "high", "says direct"],
                ["A2", "any", "exact", "code", "", "none", "low", "says none"]]
        rules = load_rules(write_csv(tmp.name, "r.csv", RULES_COLUMNS, rows))
        r = classify_field("code", "university", [], rules)
        self.assertEqual(r["id_roles"], REVIEW)
        self.assertIn("contradictory", r["explanation"])

    def test_unknown_scenario_raises(self):                  # FR-01
        with self.assertRaises(ValueError):
            classify_field("gpa", "banking", [], RULES)


class KanonTests(unittest.TestCase):           # FR-04
    ROWS = [{"a": "x", "b": "1"}, {"a": "x", "b": "1"}, {"a": "x", "b": "2"},
            {"a": "y", "b": "2"}, {"a": "y", "b": "2"}, {"a": "y", "b": "2"}]

    def test_class_sizes_by_hand(self):
        sizes = class_sizes(self.ROWS, ["a", "b"])
        # classes: (x,1)=2  (x,2)=1  (y,2)=3
        self.assertEqual(sorted(sizes.values()), [1, 2, 3])

    def test_summary_by_hand(self):
        s = summarize(class_sizes(self.ROWS, ["a", "b"]), 6)
        self.assertEqual((s["classes"], s["min_k"], s["unique_records"]), (3, 1, 1))
        self.assertEqual(s["records_in_classes_below_3"], 3)    # the size-1 and size-2 classes
        self.assertEqual(s["percent_below_3"], 50.0)

    def test_single_qi(self):
        self.assertEqual(sorted(class_sizes(self.ROWS, ["a"]).values()), [3, 3])

    def test_direct_identifier_column_refused(self):         # SEC-02
        with self.assertRaises(ValueError) as cm:
            select_columns(["full_name", "gender"], "university", RULES)
        self.assertIn("direct identifier", str(cm.exception))

    def test_records_must_be_synthetic(self):                # SEC-01
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = write_csv(tmp.name, "r.csv", ["record_id", "gender"], [["12345", "female"]])
        with self.assertRaises(ValidationError):
            load_records(path)

    def test_real_data_file_loads_and_auto_selects_qis(self):
        columns, rows = load_records(ROOT / "data" / "records_university.csv")
        self.assertEqual(len(rows), 200)
        qis, _ = select_columns(columns, "university", RULES)
        self.assertEqual(qis, ["birth_year", "gender", "department", "residence_city"])


class EvaluateTests(unittest.TestCase):        # FR-05
    def make(self):
        fields = [{"field_id": i, "scenario": "university", "field_name": "x", "split": "dev"}
                  for i in ("A", "B", "C", "D", "E")]
        results = [
            {"id_roles": "direct", "sensitivity": "high", "rule_ids_fired": "R1"},   # A correct
            {"id_roles": "quasi", "sensitivity": "low", "rule_ids_fired": "R2"},     # B wrong role
            {"id_roles": REVIEW, "sensitivity": REVIEW, "rule_ids_fired": ""},       # C missed
            {"id_roles": REVIEW, "sensitivity": REVIEW, "rule_ids_fired": ""},       # D review ok
            {"id_roles": "none", "sensitivity": "low", "rule_ids_fired": "R3"},      # E should be review
        ]
        def ref(roles, sens, rv):
            return {"roles": roles.split("|") if roles else [], "sensitivity": sens,
                    "review_needed": rv, "reviewed_by": "x"}
        reference = {"A": ref("direct", "high", "no"), "B": ref("direct", "low", "no"),
                     "C": ref("none", "medium", "no"), "D": ref("", "", "yes"), "E": ref("", "", "yes")}
        return fields, results, reference

    def test_case_counts_by_hand(self):
        rep = evaluate(*self.make())
        self.assertEqual(rep["counts"], {"correct": 2, "missed": 1, "incorrect": 2})

    def test_label_precision_recall_by_hand(self):
        rep = evaluate(*self.make())
        lab = {l["label"]: l for l in rep["labels"]}
        # direct: ref has it for A and B; tool says it only for A  -> TP1 FP0 FN1
        self.assertEqual((lab["direct"]["tp"], lab["direct"]["fp"], lab["direct"]["fn"]), (1, 0, 1))
        self.assertEqual(lab["direct"]["recall"], 0.5)
        # quasi: tool says it for B, reference never does -> FP1
        self.assertEqual((lab["quasi"]["tp"], lab["quasi"]["fp"]), (0, 1))
        self.assertEqual(lab["quasi"]["precision"], 0.0)

    def test_review_statistics_by_hand(self):
        rep = evaluate(*self.make())
        self.assertEqual(rep["review"]["tool_flagged"], 2)           # C and D
        self.assertEqual(rep["review"]["review_precision"], 0.5)     # only D really needed review
        self.assertEqual(rep["review"]["review_recall"], 0.5)        # D found, E missed

    def test_missing_reference_rejected(self):
        fields, results, reference = self.make()
        del reference["A"]
        with self.assertRaises(ValueError):
            evaluate(fields, results, reference)


if __name__ == "__main__":
    unittest.main()

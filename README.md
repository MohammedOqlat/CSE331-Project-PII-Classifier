# Context-Aware PII Classification Tool
CSE 331 Confidentiality and Information Privacy - Yarmouk University - Team 2 (project 05)

A small rule-based tool that classifies data fields by **identification role** (direct / quasi / none)
and **sensitivity** (low / medium / high) **in context** (university, healthcare, shopping scenarios),
explains each decision, sends unclear cases to a human (`REVIEW_NEEDED`), evaluates itself against
human-reviewed labels, and measures class sizes (k) for quasi-identifiers.

**Synthetic data only.** No real personal data is used anywhere in this repository.

## Requirements
Python 3.10+ . No packages to install (standard library only).

## Run (from the repository root)
```
python src/main.py run-all                       # full reproducible run, writes everything to results/
python -m unittest discover -s tests -v          # 30 tests

python src/main.py classify --field date_of_birth --scenario healthcare --context postal_code,sex
python src/main.py classify-file                 # data/fields.csv -> results/results.csv
python src/main.py evaluate --split test         # dev | test | all
python src/main.py kanon                         # class sizes for data/records_university.csv
python data/generate_records.py                  # re-create the 200 fictional records (fixed seed)
```

## Layout
```
src/loader.py     validation: exact columns, synthetic-only checks (SEC-01, SEC-02)
src/engine.py     rule engine: role + sensitivity + explanation + REVIEW_NEEDED (FR-02, FR-03, SEC-03)
src/kanon.py      equivalence-class sizes for quasi-identifiers (FR-04)
src/evaluate.py   per-label precision/recall, correct/missed/incorrect, review rate (FR-05)
src/main.py       command line interface (FR-01, NFR-01)
data/             fields.csv (48 fields), rules.csv (26 rules), reference_labels.csv, records_university.csv
tests/            unit tests
results/          generated outputs (kept in the repo as evidence)
docs/             TAXONOMY.md, CODE_WALKTHROUGH.md
AI_USE_LOG.md     declaration of AI use
```

## Requirement -> code -> test -> evidence
| Req | Implemented in | Tests (tests/test_all.py) | Evidence file |
|---|---|---|---|
| FR-01 field + scenario input | `main.py classify`, `loader.load_fields`, `engine.classify_field` | `test_unknown_scenario_rejected`, `test_unknown_scenario_raises` | `results/results.csv` |
| FR-02 role + sensitivity | `engine.py`, `data/rules.csv` | `test_direct_identifier_with_explanation`, `test_sensitivity_independent_of_role`, `test_multi_label`, `test_context_changes_the_label`, `test_same_field_different_scenario` | `results/results.csv` |
| FR-03 explanation | `engine.classify_field` (explanation column) | `test_direct_identifier_with_explanation` | `results/results.csv` |
| FR-04 class sizes | `kanon.py` | `test_class_sizes_by_hand`, `test_summary_by_hand`, `test_single_qi` | `results/class_sizes.csv`, `results/kanon_sweep.csv` |
| FR-05 evaluation | `evaluate.py` | `test_case_counts_by_hand`, `test_label_precision_recall_by_hand`, `test_review_statistics_by_hand` | `results/metrics_*.csv`, `results/errors_*.csv` |
| SEC-01 synthetic only | `loader.looks_real`, `synthetic` column, `SYN-R-####` keys | `test_not_synthetic_flag_rejected`, `test_real_looking_email_rejected`, `test_real_looking_phone_rejected`, `test_unmarked_name_rejected`, `test_records_must_be_synthetic` | console output of rejected files |
| SEC-02 only necessary fields | `loader.read_csv_strict`, `kanon.select_columns` | `test_extra_column_rejected`, `test_missing_column_rejected`, `test_direct_identifier_column_refused` | console output |
| SEC-03 uncertain -> human review | `engine.classify_field` | `test_unknown_field_goes_to_review`, `test_ambiguous_bare_id_goes_to_review`, `test_conflicting_rules_go_to_review` | `REVIEW_NEEDED` rows in `results/results.csv` |
| NFR-01 reproducible run | fixed seed, `run-all`, no dependencies | run `run-all` twice and compare the outputs | `results/` |

## Current results (from `python src/main.py run-all`, after human label review)

All 48 reference labels were human-reviewed by a team member and second-checked by
another member (reviewer initials M.B. / A.A. / M.O. / T.A. in
`data/reference_labels.csv`); 11 labels were changed during review
(U10, U13, H03, H04, H08, H09, H10, H12, S03, S12, S13). The rules were
deliberately **not retuned** to the reviewed labels, because retuning after seeing
the evaluation would invalidate it.

| Split | Fields | Correct | Missed | Incorrect |
|---|---|---|---|---|
| dev | 30 | 23 | 0 | 7 |
| test | 18 | 11 | 5 | 2 |
| all | 48 | 34 (70.8%) | 5 (10.4%) | 9 (18.8%) |

* Review rate 9/48 = 18.8%, review precision 0.444, review recall 0.8.
  Per-label precision/recall (all 48): direct 1.00/1.00, quasi 0.83/0.67,
  none 0.56/0.56, low 1.00/1.00, medium 0.86/0.78, high 0.86/0.60.
* Human review exposed a real taxonomy-boundary disagreement: reviewers often
  treat sensitive attributes in context (diagnosis, medication, lab result,
  disability accommodation) and full addresses as more identifying or more
  sensitive than the rules do, and gender alone as quasi rather than none.
  This is a finding, not a failure to hide. Dev incorrect cases are mainly this
  disagreement (U10, H03, H04, H08, H09, H10, S03).
* Test errors are listed in `results/errors_test.csv`: 5 missed fields sent to
  review (U12 scholarship_status, H11 visit_date, H12 doctor_name,
  H13 blood_type, H15 weight_kg) and 2 incorrect (U13 gender: tool none/low vs
  reviewed quasi/low; S14 loyalty_card_number: tool direct/high vs reviewed
  direct/medium, matched the payment-card rule).
* The rules were written while looking at the **dev** fields, and the test fields
  were AI-generated, so neither split is a fully independent held-out set.
  Blind, team-written fields are planned for M3.
* Class sizes (200 records, QIs birth_year + gender + department + residence_city): smallest class k = 1,
  76 records (38%) are unique. With only birth_year + gender, k = 14 and nobody is unique.
* All 30 unit tests pass.

## Limitations (state these in the report)
* Rule-based: it only knows what `rules.csv` says; unseen field names go to review.
* 48 fields is a small sample; results do not generalise to real datasets.
* Taxonomy boundaries for sensitive attributes in context, full addresses and
  gender alone are disputed between the rules and the human reviewers (above).
* A field-level label is not a statement that a whole dataset is anonymous, and is not a legal decision.
* `looks_real` is a heuristic filter; it cannot prove that a value is fictional.
* k is measured only for the chosen QIs and says nothing about attacker knowledge outside them.

## M2 status and M3 next steps
M2 status: working prototype, 30 tests passing, evidence E01-E06, all 48 reference
labels human-reviewed and second-checked, AI use declared in `AI_USE_LOG.md`, and
every team member able to explain the code from `docs/CODE_WALKTHROUGH.md`.

M3 next steps:
1. Revise the taxonomy and rule boundaries exposed by the label review, then
   evaluate on new blind fields (team-written, labelled before running the tool).
2. Add team-written test fields towards the earlier 60-field aim.
3. Fix substring-matching false positives as a general bug fix (disclosed, not
   tuned to test labels) and whitelist records columns.
4. Log any further AI use in `AI_USE_LOG.md` and commit under each member's name.

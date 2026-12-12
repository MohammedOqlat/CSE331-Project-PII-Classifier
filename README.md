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

## Current results (from `python src/main.py run-all`)
| Split | Fields | Correct | Missed | Incorrect |
|---|---|---|---|---|
| dev | 30 | 30 | 0 | 0 |
| test | 18 | 13 | 4 | 1 |
| all | 48 | 43 (89.6%) | 4 (8.3%) | 1 (2.1%) |

* The rules were written while looking at the **dev** fields, so 100% on dev proves nothing. Use the **test** split.
* Test errors are listed in `results/errors_test.csv`: 4 fields no rule covers (sent to review) and 1 wrong
  sensitivity (`loyalty_card_number` matched the payment-card rule).
* Class sizes (200 records, QIs birth_year + gender + department + residence_city): smallest class k = 1,
  76 records (38%) are unique. With only birth_year + gender, k = 14 and nobody is unique.

## Limitations (state these in the report)
* Rule-based: it only knows what `rules.csv` says; unseen field names go to review.
* 48 fields is a small sample; results do not generalise to real datasets.
* A field-level label is not a statement that a whole dataset is anonymous, and is not a legal decision.
* `looks_real` is a heuristic filter; it cannot prove that a value is fictional.
* k is measured only for the chosen QIs and says nothing about attacker knowledge outside them.

## TODO for the team (do these before submitting)
1. Review every row of `data/reference_labels.csv` and replace `pending` with the reviewer's initials.
2. Write 10-12 NEW fields yourselves (add to `fields.csv` with `split=test`, label them in `reference_labels.csv`
   BEFORE running the tool) so the test split is truly independent.
3. Read `docs/CODE_WALKTHROUGH.md` and be able to explain every file.
4. Add your own commits and log any further AI use in `AI_USE_LOG.md`.

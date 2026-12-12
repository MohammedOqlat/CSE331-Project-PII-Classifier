# Code walkthrough (read this before the defence)

Read the files in this order. Each is short.

| File | What it does | Key things to understand |
|---|---|---|
| `src/loader.py` | Reads the CSV files and **rejects** bad ones | `read_csv_strict` (exact columns), `looks_real` (SEC-01 heuristic), `load_fields/load_rules/load_reference/load_records` |
| `src/engine.py` | Classifies one field | `rule_matches` -> `specificity` -> keep the most specific rules -> union of roles, max sensitivity -> `REVIEW_NEEDED` cases |
| `src/kanon.py` | Class sizes for QIs | `class_sizes` is one `Counter` line; `select_columns` uses the classifier to choose QIs and refuses direct identifiers |
| `src/evaluate.py` | Compares with human labels | case outcomes (correct/missed/incorrect), per-label TP/FP/FN, precision, recall, review rate |
| `src/main.py` | Command-line interface | sub-commands `classify`, `classify-file`, `evaluate`, `kanon`, `run-all` |
| `data/rules.csv` | THE KNOWLEDGE of the tool | 26 readable rules; changing a label never needs a code change |
| `tests/test_all.py` | 30 tests | each test name says the requirement it proves |

## Trace one example by hand
`classify --field gender --scenario university --context birth_date,postal_code`
1. Rules R13 (gender + context birth/postal -> quasi, low) and R14 (gender alone -> none, low) both match.
2. Specificity: R13 = 4 (context) + 1 (exact) = 5, R14 = 1. Only R13 is kept; R14 is listed as overridden.
3. Result: `quasi`, `low`, explanation of R13 plus "Context used: birth_date, postal_code".

## Questions you should be able to answer
1. Why do we keep identification role and sensitivity separate? (`diagnosis` is `none` + `high`; `student_id` is `direct` + `medium`.)
2. Why rules in a CSV and not in code? (Transparent, explainable, editable by a non-programmer, FR-03.)
3. What decides which rule wins when two match? (Specificity score.)
4. When does the tool answer `REVIEW_NEEDED` and why is that better than guessing? (SEC-03.)
5. What is an equivalence class and what does class size 1 mean? (A unique record: re-identifiable by anyone who knows its QI values.)
6. Why does adding QIs make `min k` drop? (More attributes -> smaller groups; see `results/kanon_sweep.csv`.)
7. What is the difference between precision and recall here? (Precision: tool's labels that are right. Recall: true labels the tool found.)
8. Why is a REVIEW_NEEDED answer counted as "missed" and not "incorrect"? (No wrong label was given, but the field was not classified.)
9. Why do dev and test results differ? (Rules were written while looking at the dev fields; test fields show how the rules generalise.)
10. How does the tool enforce "synthetic data only"? What can it NOT detect? (Heuristic checks in `looks_real`; it cannot prove a value is fictional.)
11. Why is k-anonymity measured only on the chosen QIs? (Class sizes depend on which attributes the attacker is assumed to know.)
12. Does a `none` label mean a field is safe? (No: it is not identifying alone; it can still be sensitive.)

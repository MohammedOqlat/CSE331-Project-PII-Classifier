# Context-Aware PII Classification Tool

**Course:** CSE 331 – Confidentiality and Data Privacy (Yarmouk University)
**Team:** Team 2 – Project 05

## What this tool does
We made a tool that takes a field name and a scenario (`university`, `healthcare` or `shopping`). Then it tells you:
- **Role:** `direct`, `quasi`, `none` or `REVIEW_NEEDED`
- **Sensitive:** `yes`, `no` or `REVIEW_NEEDED`
- **Reason:** why it gave this answer

It also checks **k-anonymity** on fake data.

## Team members
- Mohammad Ahmad Abdulkarim Bani-issa (2025904046)
- Abdullah Salahuddin Ali Abdulghani (2023904061)
- Mohammad Ahmad Hayel Oqleh (2023904088)
- Tamer Omar Husni Al-Zoubi (2022904015)

## How to run
You just need Python 3.10 or newer. Open the main project folder and run:

```bash
python main.py
```

Menu: `1` classify a field, `2` k-anonymity report, `3` run evaluation, `0` exit.

To run only the k-anonymity report:

```bash
python kanonymity.py
```

To run the unit tests:

```bash
python -m unittest discover tests
```

## Example output (k-anonymity)
| Columns | Groups | k | Unique people |
| --- | --- | --- | --- |
| birth_year | 4 | 7 | 0 |
| birth_year, gender, city | 12 | 1 | 4 |

When we use more columns, it is easier to find one person.

## Project files
| File | Owner | Description |
| --- | --- | --- |
| `main.py` | Mohammad Oqleh | Shows the menu and connects the other files. |
| `classifier.py` | Mohammad Oqleh | Looks for the best rule. If there is no rule, it says review. |
| `checks.py` | Abdullah | Rejects wrong input and checks that IDs start with `SYN-`. |
| `data/rules.csv` | Abdullah | 30 classification rules, each with a reason. |
| `data/dev_fields.csv` | Abdullah | 30 example fields used while writing the rules. |
| `kanonymity.py` | Mohammad Bani-issa | Counts groups, k and unique people. |
| `data/people.csv` | Mohammad Bani-issa | 40 fake students, 10 in each of 4 cities. |
| `evaluate.py` | Tamer | Calculates precision, recall and review rate, shows the wrong answers and saves the results. |
| `tests/test_tool.py` | Tamer | Nine unit tests for classification, input checks, synthetic data, k-anonymity and evaluation. |
| `data/test_fields.csv` | Tamer and Mohammad Bani-issa | 30 held-out test fields (10 per scenario) used to evaluate the tool. |
| `README.md` | Mohammad Bani-issa | This guide. |

## Limitations
1. We use fake data only. But checking `SYN-` can't prove the data is really fake.
2. The tool only knows the words in `rules.csv`. New names go to review.
3. It only looks at the field name and scenario, not at the other fields shared with it.
4. Names with spaces or hyphens (like `Home Phone`) are rejected.
5. k-anonymity is only for the columns we picked. It doesn't mean the data is anonymous.
6. Evaluation uses only 30 test fields, so it does not cover every real-world case.

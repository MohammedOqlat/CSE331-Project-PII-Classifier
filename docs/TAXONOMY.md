# Classification taxonomy

The tool gives every field TWO independent labels (they are never mixed):

## 1. Identification role (`id_roles`) - "can this field point to a person?"
| Label | Meaning | Example |
|---|---|---|
| `direct` | Identifies one person (or lets you look them up / contact them) on its own | student_id, email, national_id_number |
| `quasi` | Not unique alone, but combined with other fields it can single a person out (linkage) | birth_date, postal_code, department |
| `none` | Does not identify a person by itself | gpa, diagnosis, order_total |

A field may carry **more than one role**, written `direct|quasi` (e.g. `home_address`: the full address
identifies a household, while its parts such as city act as quasi-identifiers).

## 2. Sensitivity (`sensitivity`) - "how much harm if this is exposed (including with its context)?"
| Level | Meaning | Example |
|---|---|---|
| `high` | Special-category or high-harm data: health, government ID, payment card | diagnosis, national_id_number |
| `medium` | Personal data that enables contact, profiling or embarrassment | email, gpa, purchase_history |
| `low` | Little harm alone | department, gender, order_total |

## 3. Outcome `REVIEW_NEEDED`
The tool refuses to guess and sends the field to a human when:
1. **no rule matches** the field in that scenario,
2. a winning rule is an explicit review rule (ambiguous names such as a bare `id`, or `name` in a shop),
3. the winning rules **contradict** each other (`none` together with `direct`/`quasi`).

## Context awareness - three kinds of context
1. **Scenario**: the same name can be labelled differently (`name`: direct in university, REVIEW in shopping).
2. **Other fields released together** (`context_fields`): `gender` alone is `none`, but next to `birth_date` it is `quasi`.
3. **Class sizes (k)**: for a real records file, `kanon` measures how many people share the same QI values.

## Specificity (which rule wins)
When several rules match, only the most specific are kept:
context condition = 4 points, scenario-specific = 2 points, `exact` match = 1 point.

## What a label does NOT mean
A field-level label is not a statement about the whole dataset being anonymous, and it is not a legal
decision. Only the class-size analysis says something about a whole dataset, and only for the QIs chosen.

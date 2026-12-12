"""
loader.py - reads the CSV files and VALIDATES them before anything else runs.

Covers: SEC-01 (synthetic data only), SEC-02 (only the expected columns are accepted),
        FR-01 (a field must come with a valid scenario).

Rule of this file: if anything looks wrong we REJECT the whole file and say why.
We never "fix" bad input silently.
"""
import csv
import re
from pathlib import Path

# ---------- constants (change names here ONLY, everything else imports them) ----------
SCENARIOS = ("university", "healthcare", "shopping")
ROLES = ("direct", "quasi", "none")            # identification role labels
SENSITIVITY_LEVELS = ("low", "medium", "high")  # order matters: low < medium < high

FIELDS_COLUMNS = ["field_id", "scenario", "field_name", "sample_value",
                  "context_fields", "split", "synthetic"]
RULES_COLUMNS = ["rule_id", "scenario", "match_type", "field_keyword",
                 "context_needed", "id_role", "sensitivity", "explanation"]
REFERENCE_COLUMNS = ["field_id", "id_roles", "sensitivity", "review_needed", "reviewed_by"]

RECORD_KEY = "record_id"                       # row key of a records file (not a QI)
RECORD_KEY_PATTERN = re.compile(r"^SYN-R-\d{4}$")
FIELD_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")

ALLOWED_EMAIL_DOMAINS = ("example.test", "example.com", "example.org", "example.net")
# IPv4 ranges reserved for documentation (they can never belong to a real person)
DOC_IP_PREFIXES = ("192.0.2.", "198.51.100.", "203.0.113.")


class ValidationError(Exception):
    """Raised when an input file breaks a rule. Holds ALL problems found, not just the first."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))


# ---------- small helpers ----------
def normalize(name):
    """'Date Of-Birth ' -> 'date_of_birth'. Used for every field name we compare."""
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def split_list(text, sep):
    """'a;b; c' -> ['a','b','c'].  Empty text -> []."""
    return [part.strip() for part in text.split(sep) if part.strip()]


def read_csv_strict(path, expected_columns):
    """Return a list of (line_number, row_dict). Rejects missing/extra columns and ragged rows."""
    path = Path(path)
    if not path.exists():
        raise ValidationError([f"{path}: file not found"])
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = [h.strip() for h in (reader.fieldnames or [])]
        problems = []
        missing = [c for c in expected_columns if c not in header]
        extra = [c for c in header if c not in expected_columns]
        if missing:
            problems.append(f"{path.name}: missing column(s): {', '.join(missing)}")
        if extra:
            problems.append(f"{path.name}: unexpected extra column(s): {', '.join(extra)}")
        if problems:
            raise ValidationError(problems)
        rows = []
        for row in reader:
            line = reader.line_num
            if None in row:                      # more cells than header names
                problems.append(f"{path.name} line {line}: too many cells in row")
                continue
            if any(v is None for v in row.values()):   # fewer cells than header names
                problems.append(f"{path.name} line {line}: too few cells in row")
                continue
            clean = {k.strip(): v.strip() for k, v in row.items()}
            rows.append((line, clean))
        if problems:
            raise ValidationError(problems)
        return rows


def looks_real(field_name, value):
    """
    SEC-01 check. Return a reason string if `value` LOOKS like real personal data, else None.
    This is a heuristic filter (it cannot prove data is synthetic) - the team's convention is:
      emails @example.test, phones 555-01xx, ids start SYN-, cards start 0000, IPs 192.0.2.x,
      names contain the word 'Synthetic' or 'Sample'.
    """
    v = value.strip()
    if not v:
        return None
    # 1. e-mail addresses must use a reserved example domain
    for domain in re.findall(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", v):
        if domain.lower() not in ALLOWED_EMAIL_DOMAINS:
            return f"e-mail with non-example domain '{domain}'"
    # 2. IPv4 addresses must be in documentation ranges
    for ip in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", v):
        if not ip.startswith(DOC_IP_PREFIXES):
            return f"IP address {ip} is not in a documentation range"
    # 3. long digit strings (real phones / national ids / cards) unless marked synthetic
    is_date = re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) is not None
    marked = v.startswith(("0000", "SYN-", "555-01"))
    digits = re.sub(r"\D", "", v)
    if not is_date and not marked and len(digits) >= 8:
        return "contains a long digit string that looks like a real phone/ID/card number"
    # 4. name-like fields must carry the 'Synthetic' / 'Sample' marker
    if "name" in field_name and not re.search(r"synthetic|sample", v, re.I):
        return "name value is not marked 'Synthetic' or 'Sample'"
    return None


# ---------- loaders ----------
def load_fields(path):
    """fields.csv -> list of dicts (adds a parsed list under key 'context')."""
    rows = read_csv_strict(path, FIELDS_COLUMNS)
    problems, seen, out = [], set(), []
    for line, r in rows:
        where = f"{Path(path).name} line {line}"
        if not r["field_id"]:
            problems.append(f"{where}: field_id is empty")
        elif r["field_id"] in seen:
            problems.append(f"{where}: duplicate field_id '{r['field_id']}'")
        seen.add(r["field_id"])
        if r["scenario"] not in SCENARIOS:
            problems.append(f"{where}: scenario '{r['scenario']}' not in {SCENARIOS}")
        if not FIELD_NAME_PATTERN.match(r["field_name"]):
            problems.append(f"{where}: field_name '{r['field_name']}' must be lowercase_with_underscores")
        if r["synthetic"].lower() != "yes":
            problems.append(f"{where}: synthetic must be 'yes' (SEC-01), got '{r['synthetic']}'")
        if r["split"] not in ("dev", "test"):
            problems.append(f"{where}: split must be 'dev' or 'test', got '{r['split']}'")
        reason = looks_real(r["field_name"], r["sample_value"])
        if reason:
            problems.append(f"{where}: sample_value looks real ({reason}) - SEC-01")
        context = [normalize(c) for c in split_list(r["context_fields"], ";")]
        for c in context:
            if not FIELD_NAME_PATTERN.match(c):
                problems.append(f"{where}: bad context field name '{c}'")
        r["context"] = context
        out.append(r)
    if problems:
        raise ValidationError(problems)
    return out


def load_rules(path):
    """rules.csv -> list of dicts. Checks every rule is well-formed."""
    rows = read_csv_strict(path, RULES_COLUMNS)
    problems, seen, out = [], set(), []
    for line, r in rows:
        where = f"{Path(path).name} line {line}"
        if not r["rule_id"] or r["rule_id"] in seen:
            problems.append(f"{where}: rule_id empty or duplicated ('{r['rule_id']}')")
        seen.add(r["rule_id"])
        if r["scenario"] != "any" and r["scenario"] not in SCENARIOS:
            problems.append(f"{where}: scenario must be 'any' or one of {SCENARIOS}")
        if r["match_type"] not in ("exact", "contains"):
            problems.append(f"{where}: match_type must be 'exact' or 'contains'")
        if not r["field_keyword"]:
            problems.append(f"{where}: field_keyword is empty")
        roles = split_list(r["id_role"], "|")
        if not roles or any(x not in ROLES + ("review",) for x in roles):
            problems.append(f"{where}: id_role must use {ROLES + ('review',)} joined by '|'")
        if "review" in roles and len(roles) > 1:
            problems.append(f"{where}: 'review' cannot be mixed with other roles")
        if "review" not in roles and r["sensitivity"] not in SENSITIVITY_LEVELS:
            problems.append(f"{where}: sensitivity must be one of {SENSITIVITY_LEVELS}")
        if not r["explanation"]:
            problems.append(f"{where}: explanation is empty (FR-03 needs one)")
        r["keywords"] = [normalize(k) for k in split_list(r["field_keyword"], "|")]
        r["context_keywords"] = [normalize(k) for k in split_list(r["context_needed"], "|")]
        r["roles"] = roles
        out.append(r)
    if problems:
        raise ValidationError(problems)
    return out


def load_reference(path):
    """reference_labels.csv (human-reviewed answers) -> dict keyed by field_id."""
    rows = read_csv_strict(path, REFERENCE_COLUMNS)
    problems, out = [], {}
    for line, r in rows:
        where = f"{Path(path).name} line {line}"
        if r["field_id"] in out:
            problems.append(f"{where}: duplicate field_id '{r['field_id']}'")
        if r["review_needed"] not in ("yes", "no"):
            problems.append(f"{where}: review_needed must be yes/no")
        roles = split_list(r["id_roles"], "|")
        if r["review_needed"] == "no":
            if not roles or any(x not in ROLES for x in roles):
                problems.append(f"{where}: id_roles must use {ROLES} joined by '|'")
            if r["sensitivity"] not in SENSITIVITY_LEVELS:
                problems.append(f"{where}: sensitivity must be one of {SENSITIVITY_LEVELS}")
        if not r["reviewed_by"]:
            problems.append(f"{where}: reviewed_by is empty (use initials, or 'pending')")
        r["roles"] = roles
        out[r["field_id"]] = r
    if problems:
        raise ValidationError(problems)
    return out


def load_records(path):
    """
    A synthetic microdata file (one row per fictional person) used for class-size (k) calculation.
    Needs a SYN-R-#### record_id column; every other column is a data field.
    Returns (columns_without_key, rows).
    """
    path = Path(path)
    if not path.exists():
        raise ValidationError([f"{path}: file not found"])
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = [h.strip() for h in (reader.fieldnames or [])]
        if RECORD_KEY not in header:
            raise ValidationError([f"{path.name}: missing '{RECORD_KEY}' column"])
        columns = [h for h in header if h != RECORD_KEY]
        if not columns:
            raise ValidationError([f"{path.name}: no data columns besides {RECORD_KEY}"])
        problems, rows, seen = [], [], set()
        for row in reader:
            line = reader.line_num
            if None in row or any(v is None for v in row.values()):
                problems.append(f"{path.name} line {line}: wrong number of cells")
                continue
            clean = {k.strip(): v.strip() for k, v in row.items()}
            rid = clean[RECORD_KEY]
            if not RECORD_KEY_PATTERN.match(rid):
                problems.append(f"{path.name} line {line}: {RECORD_KEY} '{rid}' must look like SYN-R-0001 (SEC-01)")
            if rid in seen:
                problems.append(f"{path.name} line {line}: duplicate {RECORD_KEY} '{rid}'")
            seen.add(rid)
            for col in columns:
                reason = looks_real(col, clean[col])
                if reason:
                    problems.append(f"{path.name} line {line}: value in '{col}' looks real ({reason})")
            rows.append(clean)
        if problems:
            raise ValidationError(problems)
        return columns, rows

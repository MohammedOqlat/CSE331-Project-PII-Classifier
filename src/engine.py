"""
engine.py - the rule engine. It classifies ONE field in ONE scenario.

Covers: FR-02 (identification role + sensitivity), FR-03 (explanation), SEC-03 (REVIEW_NEEDED).

How it works (4 steps):
 1. Find every rule that MATCHES the field (right scenario, keyword found, context present).
 2. Give each matched rule a SPECIFICITY score. Only the most specific rules are kept.
       context condition  = 4 points   (a rule that looks at the other fields is more specific)
       scenario-specific  = 2 points   (beats scenario 'any')
       exact match        = 1 point    (beats 'contains')
 3. Combine the kept rules:  roles = union of roles,  sensitivity = the highest level.
 4. Send to a human (REVIEW_NEEDED) if: nothing matched, a kept rule asks for review,
    or the kept rules contradict each other ('none' together with direct/quasi).
"""
from loader import SCENARIOS, SENSITIVITY_LEVELS, ROLES, normalize

REVIEW = "REVIEW_NEEDED"


def rule_matches(rule, scenario, field_name, context):
    """True if this rule applies to this field in this scenario with this context."""
    if rule["scenario"] not in ("any", scenario):
        return False
    if rule["match_type"] == "exact":
        name_ok = field_name in rule["keywords"]
    else:  # contains
        name_ok = any(k in field_name for k in rule["keywords"])
    if not name_ok:
        return False
    if rule["context_keywords"]:
        # at least one context field must contain one of the required keywords
        return bool(context_hits(rule, context))
    return True


def context_hits(rule, context):
    """Which context fields satisfied the rule's context condition."""
    return [c for c in context if any(k in c for k in rule["context_keywords"])]


def specificity(rule):
    score = 0
    if rule["context_keywords"]:
        score += 4
    if rule["scenario"] != "any":
        score += 2
    if rule["match_type"] == "exact":
        score += 1
    return score


def _review(reason, fired=None, overridden=None):
    return {
        "id_roles": REVIEW,
        "sensitivity": REVIEW,
        "rule_ids_fired": ";".join(fired or []),
        "rules_overridden": ";".join(overridden or []),
        "explanation": reason,
    }


def classify_field(field_name, scenario, context, rules):
    """
    field_name : e.g. 'date_of_birth'
    scenario   : 'university' | 'healthcare' | 'shopping'
    context    : list of the OTHER field names released together with this one
    rules      : list loaded by loader.load_rules()
    Returns a dict: id_roles, sensitivity, rule_ids_fired, rules_overridden, explanation
    """
    if scenario not in SCENARIOS:                       # FR-01: scenario is mandatory
        raise ValueError(f"unknown scenario '{scenario}', expected one of {SCENARIOS}")
    name = normalize(field_name)
    ctx = [normalize(c) for c in context]

    matched = [r for r in rules if rule_matches(r, scenario, name, ctx)]
    if not matched:
        return _review("No rule matches this field in this scenario, so the tool will not guess.")

    top = max(specificity(r) for r in matched)
    winners = [r for r in matched if specificity(r) == top]
    losers = [r for r in matched if specificity(r) < top]
    fired = [r["rule_id"] for r in winners]
    overridden = [r["rule_id"] for r in losers]

    roles = set()
    for r in winners:
        roles.update(r["roles"])

    if "review" in roles:
        reasons = " ".join(r["explanation"] for r in winners if "review" in r["roles"])
        return _review("Needs human review: " + reasons, fired, overridden)
    if "none" in roles and len(roles) > 1:
        return _review("Needs human review: rules " + ", ".join(fired) +
                       " give contradictory identification roles.", fired, overridden)

    # sensitivity = highest level among the winning rules
    level = max(SENSITIVITY_LEVELS.index(r["sensitivity"]) for r in winners)
    sensitivity = SENSITIVITY_LEVELS[level]
    id_roles = "|".join(x for x in ROLES if x in roles)  # fixed order: direct, quasi, none

    parts = [r["explanation"] for r in winners]
    used_context = sorted({c for r in winners if r["context_keywords"] for c in context_hits(r, ctx)})
    if used_context:
        parts.append("Context used: " + ", ".join(used_context) + ".")
    return {
        "id_roles": id_roles,
        "sensitivity": sensitivity,
        "rule_ids_fired": ";".join(fired),
        "rules_overridden": ";".join(overridden),
        "explanation": " ".join(parts),
    }


def classify_rows(fields, rules):
    """Classify every row of a loaded fields.csv. Returns a list of result dicts."""
    results = []
    for f in fields:
        res = classify_field(f["field_name"], f["scenario"], f["context"], rules)
        results.append({"field_id": f["field_id"], "scenario": f["scenario"],
                        "field_name": f["field_name"], "context_fields": ";".join(f["context"]),
                        **res})
    return results

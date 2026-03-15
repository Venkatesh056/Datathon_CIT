REQUIRED_KEYS = [
    "rule_type",
    "diagnosis_code",
    "procedure_code",
    "decision"
]

def validate_rule(rule):

    for key in REQUIRED_KEYS:
        if key not in rule:
            raise ValueError(f"Missing key: {key}")

    return True
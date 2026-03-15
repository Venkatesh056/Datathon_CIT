from engine.code_validator import validate_procedure_code


def apply_rules(claim, rules, valid_codes):

    procedure = str(claim["procedure_code"])
    diagnosis = claim["diagnosis_code"]

    # validate CPT
    if not validate_procedure_code(procedure, valid_codes):

        return "invalid_procedure_code"

    for rule in rules:

        if (
            procedure == rule["procedure_code"]
            and diagnosis == rule["diagnosis_code"]
        ):
            return rule["decision"]

    return "allow"
def calculate_impact(df):

    approved = df[df["decision"] == "allow"]
    denied = df[df["decision"] == "deny"]
    manual = df[df["decision"] == "manual_review"]
    invalid = df[df["decision"] == "invalid_procedure_code"]

    report = {

        "total_claims": len(df),

        "approved_claims": len(approved),

        "denied_claims": len(denied),

        "manual_review_claims": len(manual),

        "invalid_code_claims": len(invalid),

        "approved_amount": approved["claim_amount"].sum(),

        "denied_amount": denied["claim_amount"].sum()
    }

    return report
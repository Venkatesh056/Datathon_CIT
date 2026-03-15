import pandas as pd
import json

from config import CLAIMS_PATH, RULES_PATH, PROCEDURE_CODES_PATH, OUTPUT_PATH
from engine.claim_loader import load_claims
from engine.code_validator import load_procedure_codes
from engine.rule_engine import apply_rules
from engine.impact_calculator import calculate_impact


def load_rules(path):

    with open(path) as f:
        return json.load(f)


def run_layer3():

    print("Loading claims...")

    claims = load_claims(CLAIMS_PATH)

    print("Loading procedure codes...")

    valid_codes = load_procedure_codes(PROCEDURE_CODES_PATH)

    print("Loading rules...")

    rules = load_rules(RULES_PATH)

    decisions = []

    for _, claim in claims.iterrows():

        decision = apply_rules(claim, rules, valid_codes)

        decisions.append(decision)

    claims["decision"] = decisions

    impact = calculate_impact(claims)

    print("\nImpact Report\n")

    print(impact)

    with open(OUTPUT_PATH, "w") as f:

        json.dump(impact, f, indent=4)


if __name__ == "__main__":

    run_layer3()
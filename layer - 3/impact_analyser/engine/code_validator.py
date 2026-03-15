import pandas as pd


def load_procedure_codes(path):

    df = pd.read_csv(path)

    df.columns = df.columns.str.strip()

    valid_codes = df["CPT Codes"].astype(str).tolist()

    return valid_codes


def validate_procedure_code(code, valid_codes):

    if str(code) in valid_codes:
        return True

    return False
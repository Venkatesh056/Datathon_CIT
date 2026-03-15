import pandas as pd


def load_claims(path):

    claims_df = pd.read_csv(path)

    claims_df.columns = claims_df.columns.str.strip()

    return claims_df
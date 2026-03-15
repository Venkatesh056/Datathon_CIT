from retriever import load_vector_db, retrieve_policy
from rule_extractor import extract_rule
from json_validator import validate_rule


def generate_rule(policy_query):

    vector_db = load_vector_db()

    context = retrieve_policy(policy_query, vector_db)

    rule = extract_rule(context)

    validate_rule(rule)

    return rule


if __name__ == "__main__":

    query = "CPT 39000 medical necessity"

    rule = generate_rule(query)

    print(rule)
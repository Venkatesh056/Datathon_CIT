import json
import re
from config import client, MODEL_NAME


def extract_rule(policy_text):

    prompt = f"""
You are a healthcare policy rule extraction system.

Convert the following policy into a structured rule.

Policy Text:
{policy_text}

Return ONLY JSON.

Schema:
{{
 "rule_type": "",
 "diagnosis_code": "",
 "procedure_code": "",
 "decision": "",
 "reason": ""
}}
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    text = response.text.strip()

    # Extract ONLY the first JSON block
    match = re.search(r"\{[\s\S]*?\}", text)

    if not match:
        raise Exception("LLM did not return JSON")

    json_text = match.group(0)

    try:
        rule = json.loads(json_text)
    except:
        raise Exception("Invalid JSON from LLM:\n" + json_text)

    return rule
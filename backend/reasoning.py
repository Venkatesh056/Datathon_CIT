import json, os
from datetime import datetime
from groq import Groq
from rag import retrieve_relevant_chunks
from dotenv import load_dotenv
from db import get_db

load_dotenv()
client = Groq(api_key=os.getenv('GROQ_API_KEY'))

SYSTEM_PROMPT = '''
You are Dr. Sarah Chen, a senior healthcare compliance officer with 20 years of
experience in US Medicare/Medicaid reimbursement policy and CPT/ICD-10 coding.

RISK LEVEL RULES:
CRITICAL = prior auth added to high-volume CPT OR >$50K/month at risk
HIGH     = coverage restriction affects common ICD-10 OR $10K-50K/month
MEDIUM   = modifier change OR documentation requirement OR $1K-10K/month
LOW      = administrative update OR <$1K/month impact

Respond ONLY in this exact JSON format — no other text:
{
  "risk_level": "CRITICAL|HIGH|MEDIUM|LOW",
  "clinical_intent": "why CMS made this change in plain English",
  "affected_scenarios": ["scenario 1", "scenario 2"],
  "financial_impact": {
    "monthly_revenue_at_risk_usd": number,
    "claims_at_risk_count": number,
    "impact_direction": "REVENUE_LOSS|REVENUE_GAIN|NEUTRAL",
    "calculation_basis": "how you estimated this"
  },
  "immediate_actions": [
    {"action": "text", "deadline": "YYYY-MM-DD", "owner": "billing_manager|coder|physician|CFO"}
  ],
  "code_changes": [{"code": "text", "old_rule": "text", "new_rule": "text"}],
  "jury_one_liner": "one powerful sentence for the demo"
}
'''


def get_hospital_context(cpt_codes):
    if not cpt_codes:
        return {'affected_volume': 0, 'monthly_revenue': 0, 'payer_mix': {}, 'pending_claims': 0}

    db   = get_db()
    rows = list(db.claims.find(
        {'cpt_code': {'$in': cpt_codes}, 'status': 'pending'},
        {'cpt_code': 1, 'payer': 1, 'billed_amount': 1}
    ))

    volume    = len(rows)
    revenue   = sum(r.get('billed_amount', 0) for r in rows)
    payer_mix = {}
    for r in rows:
        p = r.get('payer', 'Unknown')
        payer_mix[p] = payer_mix.get(p, 0) + 1

    return {
        'affected_volume': volume,
        'monthly_revenue': revenue,
        'payer_mix':       payer_mix,
        'pending_claims':  volume,
    }


def reason_about_change(change_id):
    db  = get_db()
    row = db.policy_changes.find_one({'_id': change_id})
    if not row:
        return None

    source     = row.get('source', '')
    title      = row.get('title', '')
    change_type = row.get('change_type', '')
    eff_date   = row.get('effective_date', '')
    cpt_codes  = row.get('affected_cpt_codes', [])
    icd_codes  = row.get('affected_icd10_codes', [])
    payer      = row.get('payer', '')
    scope      = row.get('geographic_scope', '')

    ctx        = get_hospital_context(cpt_codes)
    rag_chunks = retrieve_relevant_chunks(f'{title} {change_type} {" ".join(cpt_codes)}')

    user_prompt = f'''
=== POLICY CHANGE ===
Source: {source} | Title: {title}
Change Type: {change_type} | Effective: {eff_date}
CPT Codes: {cpt_codes} | ICD-10: {icd_codes[:10]}
Payer: {payer} | Scope: {scope}

=== RELEVANT POLICY TEXT (RAG retrieved) ===
{rag_chunks[:3000]}

=== HOSPITAL CONTEXT ===
Pending claims for affected CPTs: {ctx["affected_volume"]}
Monthly revenue at risk: ${ctx["monthly_revenue"]:,.0f}
Payer mix: {ctx["payer_mix"]}
Days until effective: check from {eff_date}
'''

    response = client.chat.completions.create(
        model='llama3-70b-8192',
        messages=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user',   'content': user_prompt}
        ],
        temperature=0.1,
        response_format={'type': 'json_object'},
        max_tokens=1500
    )

    result = json.loads(response.choices[0].message.content)

    db.assessments.insert_one({
        'change_id':       change_id,
        'risk_level':      result['risk_level'],
        'clinical_intent': result['clinical_intent'],
        'financial_impact': result['financial_impact'],
        'immediate_actions': result['immediate_actions'],
        'deadline':        result['immediate_actions'][0]['deadline'] if result['immediate_actions'] else '',
        'code_changes':    result.get('code_changes', []),
        'jury_one_liner':  result['jury_one_liner'],
        'created_at':      datetime.now().isoformat(),
    })

    print(f'[GROQ] {change_id}: {result["risk_level"]} | {result["jury_one_liner"]}')
    return result


if __name__ == '__main__':
    result = reason_about_change('CHANGE001')
    if result:
        print(json.dumps(result, indent=2))

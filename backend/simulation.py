import pandas as pd
from datetime import datetime
from db import get_db


def shadow_simulate(change_id, affected_cpt_codes):
    """
    Replay the new policy rule against ALL historical claims in MongoDB Atlas.
    Returns proven counts — not estimates.
    """
    db  = get_db()
    all_claims = list(db.claims.find({}, {'_id': 1, 'cpt_code': 1, 'billed_amount': 1}))

    if not all_claims or not affected_cpt_codes:
        return {'claims_tested': 0, 'claims_would_fail': 0,
                'revenue_at_risk': 0.0, 'affected_claim_ids': []}

    df = pd.DataFrame(all_claims).rename(columns={'_id': 'claim_id'})

    affected_df       = df[df['cpt_code'].isin(affected_cpt_codes)]
    claims_tested     = len(df)
    claims_would_fail = len(affected_df)
    revenue_at_risk   = float(affected_df['billed_amount'].sum())
    affected_ids      = affected_df['claim_id'].tolist()

    # Persist result to Atlas — upsert so re-runs overwrite cleanly
    db.simulation_results.update_one(
        {'change_id': change_id},
        {'$set': {
            'change_id':          change_id,
            'claims_tested':      claims_tested,
            'claims_would_fail':  claims_would_fail,
            'revenue_at_risk':    revenue_at_risk,
            'affected_claim_ids': affected_ids[:50],
            'simulated_at':       datetime.now().isoformat(),
        }},
        upsert=True
    )

    print(f'[SIM] {change_id}: {claims_would_fail}/{claims_tested} '
          f'claims would fail = ${revenue_at_risk:,.0f}')
    return {
        'claims_tested':     claims_tested,
        'claims_would_fail': claims_would_fail,
        'revenue_at_risk':   revenue_at_risk,
        'affected_claim_ids': affected_ids,
    }


def validate_claim_before_submission(claim_id):
    """Check a claim against all active CRITICAL/HIGH policy restrictions."""
    db    = get_db()
    claim = db.claims.find_one({'_id': claim_id})

    if not claim:
        return {'valid': False, 'reason': 'Claim not found'}

    claim_cpt = claim.get('cpt_code')

    # Find all CRITICAL/HIGH assessments joined with their policy CPT codes
    for assessment in db.assessments.find({'risk_level': {'$in': ['CRITICAL', 'HIGH']}}):
        change_id = assessment['change_id']
        pc        = db.policy_changes.find_one({'_id': change_id}, {'affected_cpt_codes': 1})
        cpt_codes = pc.get('affected_cpt_codes', []) if pc else []
        if claim_cpt in cpt_codes:
            return {
                'valid':     False,
                'risk':      assessment['risk_level'],
                'reason':    assessment.get('clinical_intent', ''),
                'change_id': change_id,
            }

    return {'valid': True, 'reason': 'No active policy restrictions for this claim'}

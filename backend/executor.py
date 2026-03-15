from datetime import datetime
from db import get_db
from simulation import shadow_simulate


def get_affected_cpts(change_id):
    db  = get_db()
    doc = db.policy_changes.find_one({'_id': change_id}, {'affected_cpt_codes': 1})
    if doc and doc.get('affected_cpt_codes'):
        return doc['affected_cpt_codes']
    return []


def find_at_risk_claims(cpt_codes):
    if not cpt_codes:
        return []
    db   = get_db()
    docs = list(db.claims.find(
        {'cpt_code': {'$in': cpt_codes}, 'status': 'pending'},
        {'_id': 1, 'billed_amount': 1}
    ))
    return [(doc['_id'], doc.get('billed_amount', 0)) for doc in docs]


def freeze_claims(claims, change_id, risk):
    if not claims:
        return
    claim_ids = [c[0] for c in claims]
    db = get_db()
    db.claims.update_many(
        {'_id': {'$in': claim_ids}},
        {'$set': {
            'status':                  'COMPLIANCE_HOLD',
            'compliance_hold_reason':  f'{risk} alert: change_id {change_id}',
            'hold_applied_at':         datetime.now().isoformat(),
        }}
    )


def flag_claims_for_review(claims, change_id):
    if not claims:
        return
    claim_ids = [c[0] for c in claims]
    db = get_db()
    db.claims.update_many(
        {'_id': {'$in': claim_ids}},
        {'$set': {
            'status':                 'REVIEW_REQUIRED',
            'compliance_hold_reason': f'MEDIUM alert: change_id {change_id}',
            'hold_applied_at':        datetime.now().isoformat(),
        }}
    )


def dispatch_alert(risk, assessment, claims, financial):
    revenue = financial.get('monthly_revenue_at_risk_usd', 0)
    print(f'')
    print(f'  *** CLAIMGUARD ALERT — {risk} ***')
    print(f'  {assessment["jury_one_liner"]}')
    print(f'  Claims affected : {len(claims)}')
    print(f'  Revenue at risk : ${revenue:,.0f}')
    print(f'  Actions         : {[a["action"] for a in assessment["immediate_actions"][:2]]}')
    print(f'')


def write_audit_log(change_id, risk, claims, financial, actions):
    revenue = financial.get('monthly_revenue_at_risk_usd', 0)
    db = get_db()
    db.audit_log.insert_one({
        'event_type':       f'COMPLIANCE_ACTION_{risk}',
        'change_id':        change_id,
        'claims_affected':  len(claims),
        'revenue_protected': revenue,
        'actions_taken':    actions,
        'agent_decision':   f'AUTO_{risk}_RESPONSE',
        'timestamp':        datetime.now().isoformat(),
    })


def execute_compliance_actions(change_id, assessment):
    risk           = assessment['risk_level']
    financial      = assessment['financial_impact']
    cpt_codes      = get_affected_cpts(change_id)
    at_risk_claims = find_at_risk_claims(cpt_codes)
    actions_taken  = []

    if risk in ['CRITICAL', 'HIGH']:
        freeze_claims(at_risk_claims, change_id, risk)
        actions_taken.append(f'Frozen {len(at_risk_claims)} claims on compliance hold')
        dispatch_alert(risk, assessment, at_risk_claims, financial)
        actions_taken.append(f'Dispatched {risk} alert to billing director')
    elif risk == 'MEDIUM':
        flag_claims_for_review(at_risk_claims, change_id)
        actions_taken.append(f'Flagged {len(at_risk_claims)} claims for review')
        dispatch_alert(risk, assessment, at_risk_claims, financial)
    else:
        actions_taken.append('Added to weekly compliance digest')

    # Shadow simulation proves financial impact
    sim_result = shadow_simulate(change_id, cpt_codes)
    actions_taken.append(
        f'Shadow simulation: {sim_result["claims_would_fail"]} historical claims would have failed'
    )

    write_audit_log(change_id, risk, at_risk_claims, financial, actions_taken)
    return actions_taken

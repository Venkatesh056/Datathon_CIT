"""
seed_data.py — bootstraps MongoDB on startup.
Uses real Excel dataset when available; synthetic data as fallback.
"""
from db import init_db


def seed_all():
    init_db()
    try:
        from load_dataset import load_all
        load_all()
        print('[SEED] Real dataset loaded from ClaimGuard_Datasets_FIXED.xlsx into local MongoDB')
    except Exception as e:
        print(f'[SEED] Excel load failed ({e}), falling back to synthetic data')
        _seed_synthetic()
    print('[SEED] MongoDB ready for demo.')


# ── Synthetic fallback ─────────────────────────────────────────────────────────

def _seed_synthetic():
    import random
    import numpy as np
    from datetime import datetime, timedelta
    from pymongo import UpdateOne
    from db import get_db

    db = get_db()

    # fee_schedule
    fs = [
        ('99213','Level 3 Office Visit',       92.36,  131.22, 2024),
        ('99214','Level 4 Office Visit',       129.04, 183.42, 2024),
        ('93000','ECG w/ interpretation',       26.58,  29.72,  2024),
        ('71046','Chest X-ray 2 views',          47.82,  55.26,  2024),
        ('27447','Total knee replacement',     1249.76,1249.76, 2024),
        ('95249','Ambulatory CGM',               74.24,  74.24,  2024),
        ('95250','CGM device supply',            85.50,  85.50,  2024),
        ('80053','Comprehensive metabolic panel',14.82,  14.82,  2024),
        ('99285','ED Level 5 visit',            226.64, 226.64, 2024),
        ('43239','Upper GI endoscopy w/ biopsy',338.92, 418.64, 2024),
    ]
    db.fee_schedule.bulk_write([
        UpdateOne({'_id': r[0]},
                  {'$set': {'_id':r[0],'description':r[1],'facility_fee':r[2],
                            'non_facility_fee':r[3],'year':r[4]}}, upsert=True)
        for r in fs])
    print('[SEED] Fee schedule: 10 CPT codes loaded')

    # claims
    CPT  = [r[0] for r in fs]
    ICD  = ['I10','E11.9','J18.9','M17.11','Z12.31','I25.10','K21.0','E11.649','F32.1']
    PAY  = ['Medicare','Medicaid','BlueCross','Aetna','UnitedHealth']
    STS  = ['pending','submitted','approved','denied']
    PROB = [0.35,0.35,0.20,0.10]
    np.random.seed(42); random.seed(42)
    start = datetime.now() - timedelta(days=180)
    claims = [{
        '_id': f'CLM{i:05d}', 'cpt_code': random.choice(CPT),
        'icd10_code': random.choice(ICD),
        'billed_amount': round(random.uniform(80,2500),2),
        'payer': random.choice(PAY),
        'status': np.random.choice(STS,p=PROB),
        'submission_date': (start+timedelta(days=random.randint(0,180))).strftime('%Y-%m-%d'),
        'compliance_hold_reason': None, 'hold_applied_at': None,
    } for i in range(500)]
    db.claims.bulk_write([UpdateOne({'_id':c['_id']},{'$set':c},upsert=True) for c in claims])
    print('[SEED] Claims: 500 synthetic claims loaded')

    # policy_changes
    pcs = [
        {'_id':'CHANGE001','source':'CMS_NCD','title':'CGM Coverage Restriction - Insulin Dependent Only',
         'change_type':'COVERAGE_RESTRICTED','effective_date':'2025-04-01',
         'affected_cpt_codes':['95249','95250','95251'],'affected_icd10_codes':['E11.9','E11.649','E10.649'],
         'payer':'Medicare','geographic_scope':'NATIONAL',
         'raw_text':'CMS restricts CGM coverage to insulin-dependent diabetes patients only.',
         'pdf_url':'','detected_at':'2025-03-12T03:17:42'},
        {'_id':'CHANGE002','source':'PAYER_UNITEDHEALTH','title':'Prior Auth Added - Total Knee Replacement',
         'change_type':'PA_REQUIRED','effective_date':'2025-05-01',
         'affected_cpt_codes':['27447','27446'],'affected_icd10_codes':['M17.11','M17.12','M17.31'],
         'payer':'UnitedHealth','geographic_scope':'PLAN_SPECIFIC',
         'raw_text':'UnitedHealth adding prior authorization for CPT 27447 effective May 1 2025.',
         'pdf_url':'','detected_at':'2025-03-12T06:45:22'},
    ]
    db.policy_changes.bulk_write([UpdateOne({'_id':p['_id']},{'$set':p},upsert=True) for p in pcs])
    print('[SEED] Policy changes: 2 synthetic changes loaded')

    # assessments
    assmts = [
        {'change_id':'CHANGE001','risk_level':'CRITICAL',
         'clinical_intent':'CMS restricting CGM to insulin-dependent patients only.',
         'financial_impact':{'monthly_revenue_at_risk_usd':127400,'claims_at_risk_count':43,
                             'impact_direction':'REVENUE_LOSS','calculation_basis':'43 x $2,963'},
         'immediate_actions':[{'action':'Freeze all pending CGM claims with E11.9','deadline':'2025-03-25','owner':'billing_manager'}],
         'deadline':'2025-03-25',
         'code_changes':[{'code':'95249','old_rule':'Covered for E11.9','new_rule':'Insulin-dependent only'}],
         'jury_one_liner':'43 CGM claims worth $127,400 protected from denial while the billing team slept.',
         'created_at':'2025-03-12T03:18:22'},
        {'change_id':'CHANGE002','risk_level':'HIGH',
         'clinical_intent':'UnitedHealth adding PA to knee replacements after utilization review.',
         'financial_impact':{'monthly_revenue_at_risk_usd':84000,'claims_at_risk_count':6,
                             'impact_direction':'REVENUE_LOSS','calculation_basis':'6 x $14,000'},
         'immediate_actions':[{'action':'Submit PA for all 6 scheduled knee replacements','deadline':'2025-04-01','owner':'billing_manager'}],
         'deadline':'2025-04-01',
         'code_changes':[{'code':'27447','old_rule':'No PA required','new_rule':'PA required'}],
         'jury_one_liner':'6 knee replacements worth $84,000 flagged for prior auth before a single patient entered the OR.',
         'created_at':'2025-03-12T06:45:40'},
    ]
    db.assessments.bulk_write([UpdateOne({'change_id':a['change_id']},{'$set':a},upsert=True) for a in assmts])
    print('[SEED] Assessments: 2 synthetic assessments loaded')

    # simulation_results
    sims = [
        {'change_id':'CHANGE001','claims_tested':500,'claims_would_fail':43,
         'revenue_at_risk':127400.0,'affected_claim_ids':[f'CLM{i:05d}' for i in range(43)],
         'simulated_at':'2025-03-12T03:18:28'},
        {'change_id':'CHANGE002','claims_tested':500,'claims_would_fail':6,
         'revenue_at_risk':84000.0,'affected_claim_ids':[f'CLM{i:05d}' for i in range(6)],
         'simulated_at':'2025-03-12T06:46:00'},
    ]
    db.simulation_results.bulk_write([UpdateOne({'change_id':s['change_id']},{'$set':s},upsert=True) for s in sims])
    print('[SEED] Simulation results: 2 synthetic results loaded')

    # audit_log
    logs = [
        {'event_type':'SCAN_COMPLETE',           'change_id':'CHANGE001','claims_affected':0, 'revenue_protected':0.0,
         'actions_taken':['CMS portal scanned','Page hash changed','Policy change detected'],
         'agent_decision':'AUTO_SCAN','timestamp':'2025-03-12T03:17:42'},
        {'event_type':'PARSE_COMPLETE',           'change_id':'CHANGE001','claims_affected':0, 'revenue_protected':0.0,
         'actions_taken':['CPT codes extracted: 95249,95250','ICD-10: E11.9','COVERAGE_RESTRICTED'],
         'agent_decision':'AUTO_PARSE','timestamp':'2025-03-12T03:17:58'},
        {'event_type':'RAG_INDEXED',              'change_id':'CHANGE001','claims_affected':0, 'revenue_protected':0.0,
         'actions_taken':['6 chunks embedded','Semantic search ready'],
         'agent_decision':'AUTO_RAG','timestamp':'2025-03-12T03:18:08'},
        {'event_type':'GROQ_ASSESSMENT',          'change_id':'CHANGE001','claims_affected':0, 'revenue_protected':127400.0,
         'actions_taken':['Risk: CRITICAL','Clinical intent generated','3 action items'],
         'agent_decision':'AUTO_ASSESS','timestamp':'2025-03-12T03:18:22'},
        {'event_type':'SIMULATION_RUN',           'change_id':'CHANGE001','claims_affected':43,'revenue_protected':127400.0,
         'actions_taken':['500 claims tested','43 would have failed','Revenue: $127,400'],
         'agent_decision':'AUTO_SIMULATE','timestamp':'2025-03-12T03:18:28'},
        {'event_type':'COMPLIANCE_ACTION_CRITICAL','change_id':'CHANGE001','claims_affected':43,'revenue_protected':127400.0,
         'actions_taken':['43 claims frozen','CRITICAL alert dispatched','Audit trail written'],
         'agent_decision':'AUTO_CRITICAL_RESPONSE','timestamp':'2025-03-12T03:18:35'},
    ]
    db.audit_log.insert_many(logs)
    print('[SEED] Audit log: 6 synthetic entries loaded')


if __name__ == '__main__':
    seed_all()

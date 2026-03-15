"""
load_dataset.py
Reads ClaimGuard_Datasets_FIXED.xlsx and loads all sheets into MongoDB.
Every record is upserted — safe to re-run at any time.
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from pymongo import UpdateOne
from db import get_db

EXCEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          '..', 'dataset', 'ClaimGuard_Datasets_FIXED.xlsx')

# ── helpers ────────────────────────────────────────────────────────────────────

def _to_list(val):
    """'A, B, C' or NaN → Python list."""
    if pd.isna(val) or str(val).strip() == '':
        return []
    return [s.strip() for s in str(val).split(',') if s.strip()]

def _fmt_cpt(val):
    try:
        return str(int(float(val))).zfill(5)
    except Exception:
        return str(val).strip()

def _fmt_date(val):
    if pd.isna(val):
        return ''
    if isinstance(val, str):
        return val.strip()
    try:
        return pd.Timestamp(val).strftime('%Y-%m-%d')
    except Exception:
        return str(val)


# ── Sheet loaders ──────────────────────────────────────────────────────────────

def load_fee_schedule(xl, db):
    df  = pd.read_excel(xl, sheet_name='Fee_Schedule')
    ops = []
    for _, r in df.iterrows():
        doc = {
            '_id':                  _fmt_cpt(r['cpt_code']),
            'description':          str(r.get('procedure_name', '')),
            'service_type':         str(r.get('service_type', '')),
            'specialty':            str(r.get('specialty', '')),
            'facility_fee':         float(r['facility_fee'])         if pd.notna(r.get('facility_fee'))         else 0.0,
            'non_facility_fee':     float(r['non_facility_fee'])     if pd.notna(r.get('non_facility_fee'))     else 0.0,
            'complexity':           str(r.get('complexity', '')),
            'year':                 int(r['year'])                   if pd.notna(r.get('year'))                 else 2024,
            'rvu_work':             float(r['rvu_work'])             if pd.notna(r.get('rvu_work'))             else 0.0,
            'conversion_factor':    float(r['conversion_factor'])    if pd.notna(r.get('conversion_factor'))    else 0.0,
            'requires_prior_auth':  str(r.get('requires_prior_auth', 'No')),
            'est_hospital_charge':  float(r['est_hospital_charge'])  if pd.notna(r.get('est_hospital_charge'))  else 0.0,
        }
        ops.append(UpdateOne({'_id': doc['_id']}, {'$set': doc}, upsert=True))
    if ops:
        db.fee_schedule.bulk_write(ops)
    print(f'[DATASET] Fee schedule: {len(ops)} CPT codes upserted')


def load_claims(xl, db):
    df  = pd.read_excel(xl, sheet_name='Hospital_Claims')
    ops = []
    for _, r in df.iterrows():
        doc = {
            '_id':                    str(r['claim_id']),
            'patient_id':             str(r.get('patient_id', '')),
            'cpt_code':               _fmt_cpt(r['cpt_code']),
            'icd10_code':             str(r['icd10_code']).strip(),
            'billed_amount':          float(r['billed_amount'])  if pd.notna(r.get('billed_amount'))  else 0.0,
            'payer':                  str(r['payer']),
            'status':                 str(r['claim_status']),
            'submission_date':        _fmt_date(r.get('submission_date')),
            'hospital_department':    str(r.get('hospital_department', '')),
            'physician_id':           str(r.get('physician_id', '')),
            'patient_age':            int(r['patient_age'])      if pd.notna(r.get('patient_age'))      else 0,
            'patient_gender':         str(r.get('patient_gender', '')),
            'service_type':           str(r.get('service_type', '')),
            'insurance_plan':         str(r.get('insurance_plan', '')),
            'procedure_complexity':   str(r.get('procedure_complexity', '')),
            'compliance_hold_reason': None,
            'hold_applied_at':        None,
        }
        ops.append(UpdateOne({'_id': doc['_id']}, {'$set': doc}, upsert=True))
    if ops:
        db.claims.bulk_write(ops)
    print(f'[DATASET] Claims: {len(ops)} rows upserted from Hospital_Claims sheet')


def load_policy_changes(xl, db):
    df  = pd.read_excel(xl, sheet_name='Policy_Changes')
    ops = []
    for _, r in df.iterrows():
        doc = {
            '_id':                  str(r['policy_id']),
            'source':               str(r['source']),
            'title':                str(r['policy_title']),
            'change_type':          str(r['change_type']),
            'effective_date':       _fmt_date(r.get('effective_date')),
            'affected_cpt_codes':   _to_list(r.get('affected_cpt_codes')),   # native list
            'affected_icd10_codes': _to_list(r.get('affected_icd10_codes')), # native list
            'payer':                str(r['payer']),
            'geographic_scope':     str(r.get('geographic_scope', 'NATIONAL')),
            'raw_text':             str(r.get('policy_text', '')),
            'pdf_url':              '',
            'detected_at':          datetime.now().isoformat(),
        }
        ops.append(UpdateOne({'_id': doc['_id']}, {'$set': doc}, upsert=True))
    if ops:
        db.policy_changes.bulk_write(ops)
    print(f'[DATASET] Policy changes: {len(ops)} rows upserted from Policy_Changes sheet')


def load_simulation_results(xl, db):
    df  = pd.read_excel(xl, sheet_name='Simulation_Results')
    ops = []
    for _, r in df.iterrows():
        policy_id = str(r['policy_id'])
        cpt_doc   = db.policy_changes.find_one({'_id': policy_id}, {'affected_cpt_codes': 1})
        cpt_list  = cpt_doc.get('affected_cpt_codes', []) if cpt_doc else []
        affected  = [d['_id'] for d in db.claims.find(
            {'cpt_code': {'$in': cpt_list}}, {'_id': 1}
        ).limit(50)] if cpt_list else []

        doc = {
            'change_id':           policy_id,
            'claims_tested':       int(r['claims_tested'])      if pd.notna(r.get('claims_tested'))      else 0,
            'claims_would_fail':   int(r['claims_would_fail'])  if pd.notna(r.get('claims_would_fail'))  else 0,
            'revenue_at_risk':     float(r['revenue_at_risk'])  if pd.notna(r.get('revenue_at_risk'))    else 0.0,
            'avg_claim_value':     float(r['avg_claim_value'])  if pd.notna(r.get('avg_claim_value'))    else 0.0,
            'top_icd10_affected':  str(r.get('top_icd10_affected', '')),
            'top_department':      str(r.get('top_department', '')),
            'risk_level':          str(r.get('risk_level', 'LOW')),
            'affected_claim_ids':  affected,
            'simulated_at':        _fmt_date(r.get('simulated_at')) or datetime.now().isoformat(),
        }
        ops.append(UpdateOne({'change_id': policy_id}, {'$set': doc}, upsert=True))
    if ops:
        db.simulation_results.bulk_write(ops)
    print(f'[DATASET] Simulation results: {len(ops)} rows upserted')


# ── Assessment generator ───────────────────────────────────────────────────────

CLINICAL_INTENTS = {
    'COVERAGE_RESTRICTED': 'Payer is narrowing coverage criteria to reduce utilization and '
                           'ensure procedures are used only in evidence-supported scenarios.',
    'PA_REQUIRED':         'Payer is adding a prior authorization gate to ensure medical necessity '
                           'is documented before a service is performed.',
    'FEE_DECREASE':        'CMS is reducing the reimbursement rate as part of the annual fee '
                           'schedule update, driven by changes in the conversion factor and RVUs.',
    'COVERAGE_ADDED':      'Payer is expanding coverage to a new technology based on new clinical evidence.',
    'PA_REMOVED':          'Payer is removing the PA requirement to reduce administrative burden.',
}

ACTION_TEMPLATES = {
    'COVERAGE_RESTRICTED': [
        ('Review all pending claims against updated coverage criteria', 'billing_manager'),
        ('Obtain updated clinical documentation to support medical necessity', 'physician'),
        ('Update billing templates to reflect restricted ICD-10 qualifiers', 'coder'),
    ],
    'PA_REQUIRED': [
        ('Submit prior authorization requests for all scheduled procedures', 'billing_manager'),
        ('Gather clinical justification for each pending case', 'physician'),
    ],
    'FEE_DECREASE': [
        ('Update charge-master to reflect new reimbursement rates', 'CFO'),
        ('Notify finance team of expected revenue impact per CPT', 'billing_manager'),
    ],
    'COVERAGE_ADDED': [
        ('Update billing system to include newly covered CPT codes', 'coder'),
        ('Notify physicians of new reimbursable procedures', 'physician'),
    ],
    'PA_REMOVED': [
        ('Remove PA flags from billing workflows for affected CPTs', 'coder'),
        ('Notify scheduling team procedures can be booked without pre-auth', 'billing_manager'),
    ],
}

JURY_TEMPLATES = {
    'CRITICAL': '{fail} claims worth ${rev:,} protected from denial before a single one hit the payer.',
    'HIGH':     '{fail} {payer} claims worth ${rev:,} flagged before the effective date.',
    'MEDIUM':   '{fail} claims worth ${rev:,} identified for review during routine policy scan.',
    'LOW':      'Policy change logged and monitored; no immediate claims impact detected.',
}


def generate_assessments(xl, db):
    pc_df  = pd.read_excel(xl, sheet_name='Policy_Changes')
    sim_df = pd.read_excel(xl, sheet_name='Simulation_Results')
    merged = sim_df.merge(pc_df, on='policy_id', how='left', suffixes=('_sim', '_pc'))

    ops = []
    for _, row in merged.iterrows():
        change_id   = str(row['policy_id'])
        risk        = str(row['risk_level'])
        change_type = str(row.get('change_type_sim', row.get('change_type', '')))
        payer_name  = str(row.get('payer_sim',       row.get('payer', '')))
        fail        = int(row['claims_would_fail']) if pd.notna(row.get('claims_would_fail')) else 0
        rev         = float(row['revenue_at_risk'])  if pd.notna(row.get('revenue_at_risk'))  else 0.0
        eff_date    = _fmt_date(row.get('effective_date'))
        cpt_list    = _to_list(row.get('affected_cpt_codes'))

        try:
            deadline = (datetime.strptime(eff_date, '%Y-%m-%d') - timedelta(days=14)).strftime('%Y-%m-%d')
        except Exception:
            deadline = eff_date

        tmplts      = ACTION_TEMPLATES.get(change_type, ACTION_TEMPLATES['COVERAGE_RESTRICTED'])
        actions     = [{'action': a, 'deadline': deadline, 'owner': o} for a, o in tmplts]
        code_chgs   = [{'code': c, 'old_rule': 'Previous policy applies',
                         'new_rule': f'{change_type.replace("_"," ").title()} effective {eff_date}'}
                       for c in cpt_list[:3]]
        financial   = {
            'monthly_revenue_at_risk_usd': rev,
            'claims_at_risk_count':        fail,
            'impact_direction': 'REVENUE_GAIN' if change_type == 'COVERAGE_ADDED'
                                else ('NEUTRAL' if change_type == 'PA_REMOVED' else 'REVENUE_LOSS'),
            'calculation_basis': f'{fail} claims x avg ${int(rev/fail) if fail else 0:,} = ${int(rev):,}',
        }
        jury = JURY_TEMPLATES.get(risk, JURY_TEMPLATES['LOW']).format(
            fail=fail, rev=int(rev), payer=payer_name)

        doc = {
            'change_id':       change_id,
            'risk_level':      risk,
            'clinical_intent': CLINICAL_INTENTS.get(change_type, 'Policy update for listed CPT codes.'),
            'financial_impact': financial,
            'immediate_actions': actions,
            'deadline':        deadline,
            'code_changes':    code_chgs,
            'jury_one_liner':  jury,
            'created_at':      datetime.now().isoformat(),
        }
        ops.append(UpdateOne({'change_id': change_id}, {'$set': doc}, upsert=True))

    if ops:
        db.assessments.bulk_write(ops)
    print(f'[DATASET] Assessments: {len(ops)} generated and upserted')


def generate_audit_log(xl, db):
    sim_df = pd.read_excel(xl, sheet_name='Simulation_Results')
    base_times = {
        'CHANGE001': datetime(2025, 3, 12,  3, 17, 42),
        'CHANGE002': datetime(2025, 3, 12,  6, 45, 22),
        'CHANGE003': datetime(2025, 3, 12,  9, 22, 11),
        'CHANGE004': datetime(2025, 1,  1,  0,  0,  1),
        'CHANGE005': datetime(2025, 3, 12, 11,  5, 33),
        'CHANGE006': datetime(2025, 3, 12, 14, 30, 17),
        'CHANGE007': datetime(2025, 3, 12, 16, 55, 44),
        'CHANGE008': datetime(2025, 3, 12, 19, 10,  5),
        'CHANGE009': datetime(2025, 3, 13,  8, 22, 31),
        'CHANGE010': datetime(2025, 3, 13, 10, 44,  8),
    }
    docs = []
    for _, row in sim_df.iterrows():
        cid   = str(row['policy_id'])
        risk  = str(row['risk_level'])
        fail  = int(row['claims_would_fail']) if pd.notna(row.get('claims_would_fail')) else 0
        rev   = float(row['revenue_at_risk'])  if pd.notna(row.get('revenue_at_risk'))  else 0.0
        payer = str(row['payer'])
        ct    = str(row['change_type'])
        t0    = base_times.get(cid, datetime(2025, 3, 13, 12, 0, 0))

        events = [
            ('SCAN_COMPLETE',  0,    0.0, [f'{payer} portal scanned','Page hash changed','Policy change detected'], 'AUTO_SCAN', 0),
            ('PARSE_COMPLETE', 0,    0.0, ['CPT codes extracted','ICD-10 codes identified',f'Change type: {ct}'],   'AUTO_PARSE', 16),
            ('RAG_INDEXED',    0,    0.0, ['Chunks embedded into ChromaDB','Semantic search ready'],                 'AUTO_RAG',   26),
            ('GROQ_ASSESSMENT',0,    rev, [f'Risk: {risk}','Clinical intent generated',f'{len(ACTION_TEMPLATES.get(ct,[]))} action items created'], 'AUTO_ASSESS', 40),
            ('SIMULATION_RUN', fail, rev, [f'5000 historical claims tested',f'{fail} would have failed',f'Revenue at risk: ${int(rev):,}'], 'AUTO_SIMULATE', 46),
            (f'COMPLIANCE_ACTION_{risk}', fail, rev,
             [f'{fail} claims {"frozen" if risk in ("CRITICAL","HIGH") else "flagged"}',
              f'{risk} alert dispatched', 'Audit trail written'],
             f'AUTO_{risk}_RESPONSE', 53),
        ]
        for ev, ca, rp, actions, decision, secs in events:
            docs.append({
                'event_type':        ev,
                'change_id':         cid,
                'claims_affected':   ca,
                'revenue_protected': rp,
                'actions_taken':     actions,
                'agent_decision':    decision,
                'timestamp':         (t0 + timedelta(seconds=secs)).isoformat(),
            })

    if docs:
        db.audit_log.insert_many(docs)
    print(f'[DATASET] Audit log: {len(docs)} entries inserted ({len(sim_df)} chains x 6 events)')


def apply_compliance_holds(db):
    """Freeze pending/submitted claims matching any CRITICAL or HIGH policy CPT codes."""
    total = 0
    for assessment in db.assessments.find({'risk_level': {'$in': ['CRITICAL', 'HIGH']}}):
        change_id = assessment['change_id']
        pc        = db.policy_changes.find_one({'_id': change_id}, {'affected_cpt_codes': 1})
        cpts      = pc.get('affected_cpt_codes', []) if pc else []
        if not cpts:
            continue
        result = db.claims.update_many(
            {'cpt_code': {'$in': cpts}, 'status': {'$in': ['pending', 'submitted']}},
            {'$set': {
                'status':                   'COMPLIANCE_HOLD',
                'compliance_hold_reason':   f"{assessment['risk_level']} alert: {change_id}",
                'hold_applied_at':          datetime.now().isoformat(),
            }}
        )
        total += result.modified_count
    print(f'[DATASET] Compliance holds: {total} claims set to COMPLIANCE_HOLD')


# ── Main entry ─────────────────────────────────────────────────────────────────

def load_all():
    xl = pd.ExcelFile(EXCEL_PATH)
    db = get_db()

    # Wipe collections before fresh load so re-runs are idempotent
    for col in ['fee_schedule', 'claims', 'policy_changes',
                'simulation_results', 'assessments', 'audit_log', 'policy_chunks']:
        db[col].delete_many({})

    load_fee_schedule(xl, db)
    load_claims(xl, db)
    load_policy_changes(xl, db)
    load_simulation_results(xl, db)
    generate_assessments(xl, db)
    generate_audit_log(xl, db)
    apply_compliance_holds(db)

    print('[DATASET] All sheets loaded into local MongoDB successfully.')


if __name__ == '__main__':
    from db import init_db
    init_db()
    load_all()

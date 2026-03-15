from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from db import get_db, init_db
from scanner import scan_for_changes, is_policy_relevant, get_last_scan_timestamps
from reasoning import reason_about_change
from executor import execute_compliance_actions
from seed_data import seed_all
from cpt_loader import load_cpt_codes
from rule_engine import init_rule_db, claim_validator, rule_updater
from regulation_manager import RegulationSourceManager, RegulationCategory
from update_classifier import RegulatoryUpdateClassifier, UpdateType
from compliance_analyzer import ComplianceAnalyzer
from medical_safety_analyzer import MedicalSafetyAnalyzer
from regulatory_monitor import RegulatoryMonitor
from notification_service import NotificationService
from regulatory_analytics import RegulatoryAnalytics
from alert_rules import AlertRulesEngine
from cpt_data_loader import CPTDataLoader
from company_scraper import CompanyScraper
from hybrid_chatbot import hybrid_chatbot

try:
    from policy_pipeline import PolicyPipeline
    from simulation_wrapper import SimulationEngine
except ImportError:
    from .policy_pipeline import PolicyPipeline
    from .simulation_wrapper import SimulationEngine

scheduler = BackgroundScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
        init_rule_db()
        db = get_db()
        if db.claims.count_documents({}) == 0:
            seed_all()
        else:
            print(f'[DB] Local MongoDB ready — {db.claims.count_documents({})} claims in database')

        if db.cpt_codes.count_documents({}) == 0:
            cpt_load = load_cpt_codes()
            if cpt_load.get('ok'):
                print(f"[DB] CPT reference loaded: {cpt_load.get('inserted_or_updated', 0)} codes")
            else:
                print(f"[WARNING] CPT reference load skipped: {cpt_load.get('error', 'unknown error')}")

        # Load CPT master data from Excel for hybrid chatbot
        if db.cpt_codes_master.count_documents({}) == 0:
            cpt_master_load = CPTDataLoader.load_excel_to_mongo(clear_existing=False)
            if cpt_master_load.get('ok'):
                print(f"[HYBRID-CHATBOT] {cpt_master_load.get('message')}")
            else:
                print(f"[WARNING] CPT master load skipped: {cpt_master_load.get('error', 'unknown error')}")
        else:
            total = CPTDataLoader.get_cpt_count()
            print(f'[HYBRID-CHATBOT] CPT master data ready — {total} codes in database')
    except Exception as e:
        print(f'[WARNING] MongoDB unavailable at startup: {e}')
        print('[WARNING] Server starting anyway — ensure MongoDB service is running')
    _start_scheduler()
    yield
    scheduler.shutdown()


app = FastAPI(title='ClaimGuard AI', version='1.0', lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)


def _start_scheduler():
    scheduler.add_job(scan_for_changes, 'interval', minutes=15, id='scanner')
    scheduler.start()
    print('[SCHEDULER] Scanner started — checking portals every 15 minutes')


# ── DASHBOARD STATS ────────────────────────────────────────────────────────────
@app.get('/api/dashboard/stats')
def dashboard_stats():
    db              = get_db()
    active_alerts   = db.assessments.count_documents({'risk_level': {'$in': ['CRITICAL', 'HIGH']}})
    claims_frozen   = db.claims.count_documents({'status': 'COMPLIANCE_HOLD'})
    rev_agg         = list(db.simulation_results.aggregate(
                          [{'$group': {'_id': None, 'total': {'$sum': '$revenue_at_risk'}}}]))
    revenue_at_risk = rev_agg[0]['total'] if rev_agg else 0.0
    today           = datetime.now().strftime('%Y-%m-%d')
    scans_today     = db.audit_log.count_documents(
                          {'event_type': 'SCAN_COMPLETE', 'timestamp': {'$regex': f'^{today}'}})
    return {
        'active_alerts':   active_alerts,
        'claims_frozen':   claims_frozen,
        'revenue_at_risk': round(revenue_at_risk, 2),
        'scans_today':     scans_today,
    }


# ── PAYER DISTRIBUTION ─────────────────────────────────────────────────────────
@app.get('/api/dashboard/payer-distribution')
def payer_distribution():
    db       = get_db()
    pipeline = [
        {'$group': {
            '_id':    '$payer',
            'count':  {'$sum': 1},
            'revenue':{'$sum': '$billed_amount'},
        }},
        {'$sort': {'count': -1}},
    ]
    rows = list(db.claims.aggregate(pipeline))
    return [{'payer': r['_id'], 'count': r['count'], 'revenue': round(r['revenue'], 2)}
            for r in rows if r['_id']]


# ── DEPT RISK HEATMAP ──────────────────────────────────────────────────────────
@app.get('/api/dashboard/dept-risk')
def dept_risk():
    db       = get_db()
    pipeline = [
        {'$match': {'status': 'COMPLIANCE_HOLD'}},
        {'$group': {
            '_id':    '$hospital_department',
            'count':  {'$sum': 1},
            'revenue':{'$sum': '$billed_amount'},
        }},
        {'$sort': {'revenue': -1}},
    ]
    rows = list(db.claims.aggregate(pipeline))
    # fallback estimate if no holds yet
    if not rows:
        pipeline2 = [
            {'$group': {'_id': '$hospital_department', 'count': {'$sum': 1}}},
            {'$sort': {'count': -1}},
        ]
        rows = [{'_id': r['_id'], 'count': r['count'], 'revenue': r['count'] * 850}
                for r in db.claims.aggregate(pipeline2) if r['_id']]
    return [{'department': r['_id'], 'count': r['count'], 'revenue': round(r['revenue'], 2)}
            for r in rows if r['_id']]


# ── ALERTS FEED ────────────────────────────────────────────────────────────────
RISK_ORDER = {'CRITICAL': 1, 'HIGH': 2, 'MEDIUM': 3, 'LOW': 4}

@app.get('/api/alerts')
def get_alerts():
    db      = get_db()
    results = []
    for a in db.assessments.find({}):
        pc = db.policy_changes.find_one({'_id': a['change_id']})
        results.append({
            'id':               str(a.get('_id', '')),
            'change_id':        a['change_id'],
            'risk_level':       a['risk_level'],
            'one_liner':        a.get('jury_one_liner', ''),
            'deadline':         a.get('deadline', ''),
            'financial_impact': a.get('financial_impact', {}),
            'actions':          a.get('immediate_actions', []),
            'created_at':       a.get('created_at', ''),
            'title':            pc['title']  if pc else '',
            'source':           pc['source'] if pc else '',
            'cpt_codes':        pc.get('affected_cpt_codes', []) if pc else [],
        })
    results.sort(key=lambda x: (RISK_ORDER.get(x['risk_level'], 5), x['created_at']))
    return results


# ── POLICY CHANGES ─────────────────────────────────────────────────────────────
@app.get('/api/policy-changes')
def policy_changes(source: str = 'All', limit: int = 100):
    db   = get_db()
    q = {}
    if source and source != 'All':
        q['$or'] = [
            {'payer': source},
            {'source': {'$regex': f'^{source}', '$options': 'i'}},
            {'title': {'$regex': source, '$options': 'i'}},
        ]

    safe_limit = max(1, min(int(limit or 100), 200))
    docs = list(db.policy_changes.find(q).sort('detected_at', -1).limit(safe_limit))
    return [{
        'id':                   d['_id'],
        'source':               d.get('source', ''),
        'title':                d.get('title', ''),
        'change_type':          d.get('change_type', ''),
        'effective_date':       d.get('effective_date', ''),
        'affected_cpt_codes':   d.get('affected_cpt_codes', []),
        'affected_icd10_codes': d.get('affected_icd10_codes', []),
        'payer':                d.get('payer', ''),
        'geographic_scope':     d.get('geographic_scope', ''),
        'detected_at':          d.get('detected_at', ''),
    } for d in docs if is_policy_relevant(d.get('title', ''))]


# ── CLAIMS AT RISK ─────────────────────────────────────────────────────────────
@app.get('/api/claims/at-risk')
def claims_at_risk():
    db   = get_db()
    docs = list(db.claims.find({'status': 'COMPLIANCE_HOLD'}).sort('hold_applied_at', -1))
    return [{
        'claim_id':      d['_id'],
        'cpt_code':      d.get('cpt_code', ''),
        'icd10_code':    d.get('icd10_code', ''),
        'billed_amount': d.get('billed_amount', 0),
        'payer':         d.get('payer', ''),
        'hold_reason':   d.get('compliance_hold_reason', ''),
        'hold_at':       d.get('hold_applied_at', ''),
    } for d in docs]


# ── RELEASE A CLAIM ────────────────────────────────────────────────────────────
@app.post('/api/claims/{claim_id}/release')
def release_claim(claim_id: str):
    db = get_db()
    db.claims.update_one(
        {'_id': claim_id},
        {'$set': {
            'status':                   'pending',
            'compliance_hold_reason':   None,
            'hold_applied_at':          None,
        }}
    )
    db.audit_log.insert_one({
        'event_type':        'CLAIM_RELEASED',
        'change_id':         '',
        'claims_affected':   1,
        'revenue_protected': 0,
        'actions_taken':     [f'Claim {claim_id} manually released from compliance hold'],
        'agent_decision':    'MANUAL_RELEASE',
        'timestamp':         datetime.now().isoformat(),
    })
    return {'released': claim_id, 'status': 'pending'}


# ── SIMULATION RESULTS ─────────────────────────────────────────────────────────
@app.get('/api/simulation')
def simulation_results():
    db      = get_db()
    results = []
    for sr in db.simulation_results.find({}).sort('revenue_at_risk', -1):
        pc = db.policy_changes.find_one({'_id': sr['change_id']}, {'title': 1})
        results.append({
            'change_id':         sr['change_id'],
            'title':             pc['title'] if pc else sr['change_id'],
            'claims_tested':     sr.get('claims_tested', 0),
            'claims_would_fail': sr.get('claims_would_fail', 0),
            'revenue_at_risk':   sr.get('revenue_at_risk', 0),
            'avg_claim_value':   sr.get('avg_claim_value', 0),
            'top_department':    sr.get('top_department', ''),
            'risk_level':        sr.get('risk_level', 'LOW'),
            'simulated_at':      sr.get('simulated_at', ''),
        })
    return results


# ── SIMULATION DRILL-DOWN CLAIMS ───────────────────────────────────────────────
@app.get('/api/simulation/{change_id}/claims')
def simulation_claims(change_id: str):
    db  = get_db()
    pc  = db.policy_changes.find_one({'_id': change_id}, {'affected_cpt_codes': 1})
    if not pc:
        return []
    cpts = pc.get('affected_cpt_codes', [])
    docs = list(db.claims.find({'cpt_code': {'$in': cpts}}).limit(200))
    return [{
        'claim_id':      d['_id'],
        'cpt_code':      d.get('cpt_code', ''),
        'icd10_code':    d.get('icd10_code', ''),
        'billed_amount': d.get('billed_amount', 0),
        'payer':         d.get('payer', ''),
        'status':        d.get('status', ''),
        'department':    d.get('hospital_department', ''),
    } for d in docs]


# ── AUDIT TRAIL ────────────────────────────────────────────────────────────────
@app.get('/api/audit-log')
def audit_log():
    db   = get_db()
    docs = list(db.audit_log.find({}).sort('timestamp', -1).limit(100))
    return [{
        'id':                str(d.get('_id', '')),
        'event_type':        d.get('event_type', ''),
        'change_id':         d.get('change_id', ''),
        'claims_affected':   d.get('claims_affected', 0),
        'revenue_protected': d.get('revenue_protected', 0),
        'actions':           d.get('actions_taken', []),
        'decision':          d.get('agent_decision', ''),
        'timestamp':         d.get('timestamp', ''),
    } for d in docs]


# ── VALIDATE CLAIM ─────────────────────────────────────────────────────────────
@app.get('/api/validate/{claim_id}')
def validate_claim(claim_id: str):
    from simulation import validate_claim_before_submission
    return validate_claim_before_submission(claim_id)


# ── TRIGGER MANUAL SCAN ────────────────────────────────────────────────────────
@app.post('/api/scan/trigger')
def trigger_scan(source: str = 'All'):
    result = scan_for_changes(source=source, return_details=True)
    db    = get_db()
    db.audit_log.insert_one({
        'event_type':        'SCAN_COMPLETE',
        'change_id':         '',
        'claims_affected':   0,
        'revenue_protected': 0,
        'actions_taken':     [
            f"Manual scan triggered (scope={source}) — {result.get('changes_detected', 0)} changes detected"
        ],
        'agent_decision':    'MANUAL_SCAN',
        'timestamp':         datetime.now().isoformat(),
    })
    return {
        'changes_detected': result.get('changes_detected', 0),
        'processed_targets': result.get('processed_targets', 0),
        'updates': result.get('updates', []),
        'last_scan_by_source': result.get('last_scan_by_source', {}),
        'scanned_at': datetime.now().isoformat(),
    }


@app.get('/api/scan/status')
def scan_status(source: str = 'All'):
    return {
        'source': source,
        'last_scan_by_source': get_last_scan_timestamps(source),
        'checked_at': datetime.now().isoformat(),
    }


# ── CPT REFERENCE IMPORT ─────────────────────────────────────────────────────
@app.post('/api/cpt/import')
def import_cpt_reference():
    result = load_cpt_codes()
    if not result.get('ok'):
        return {'ok': False, 'error': result.get('error', 'Import failed')}
    return result


# ── TRIGGER MANUAL ASSESSMENT ──────────────────────────────────────────────────
@app.post('/api/assess/{change_id}')
def assess_change(change_id: str):
    result = reason_about_change(change_id)
    if not result:
        return {'error': 'Change not found'}
    actions = execute_compliance_actions(change_id, result)
    return {'assessment': result, 'actions_taken': actions}


# ── CHATBOT: FILTER OPTIONS ─────────────────────────────────────────────────
@app.get('/api/chatbot/filters')
def chatbot_filters():
    from rag_engine import rag_chatbot
    try:
        return rag_chatbot.get_filters()
    except Exception as e:
        return {
            'sources': [],
            'codes': [],
            'departments': [],
            'categories': [],
            'code_types': [],
            'purposes': [],
            'error': str(e),
        }


# ── CHATBOT: QUERY ──────────────────────────────────────────────────────────
class ChatQuery(BaseModel):
    question:   str
    source:     str = 'All'
    code:       str = 'All'
    department: str = 'All'
    code_type:  str = 'All'
    purpose:    str = 'All'

@app.post('/api/chatbot/query')
def chatbot_query(q: ChatQuery):
    from rag_engine import rag_chatbot
    try:
        return rag_chatbot.query(
            question   = q.question,
            source     = q.source,
            code       = q.code,
            department = q.department,
            code_type  = q.code_type,
            purpose    = q.purpose,
        )
    except Exception as e:
        return {'answer': f'Error: {e}', 'policies': []}


# ── CHATBOT: EXPLAIN SINGLE POLICY ─────────────────────────────────────────
@app.get('/api/chatbot/explain/{code}')
def chatbot_explain(code: str):
    from rag_engine import rag_chatbot
    try:
        return rag_chatbot.explain_policy(code)
    except Exception as e:
        return {'error': str(e)}


# ── HYBRID CHATBOT: Enhanced CPT Search + Web Scraping ─────────────────────
class HybridChatQuery(BaseModel):
    question: str
    company: str = None
    department: str = None
    code: str = None
    category: str = None
    search_scope: str = 'both'  # both, database_only, web_only

@app.post('/api/hybrid-chatbot/query')
def hybrid_chatbot_query(q: HybridChatQuery):
    """
    Hybrid search combining:
    - CPT codes from MongoDB database
    - Real-time web scraping from company websites
    - Change detection and notifications
    """
    try:
        filters = {
            'company': q.company,
            'department': q.department,
            'code': q.code,
            'category': q.category,
            'search_scope': q.search_scope,
        }
        filters = {k: v for k, v in filters.items() if v}
        
        result = hybrid_chatbot.process_query(q.question, filters=filters)
        return result
    except Exception as e:
        return {
            'question': q.question,
            'error': str(e),
            'database_results': [],
            'web_results': [],
            'changes_detected': [],
        }


@app.get('/api/hybrid-chatbot/filters')
def hybrid_chatbot_filters():
    """Get available filter options for hybrid chatbot"""
    try:
        return hybrid_chatbot.get_filters()
    except Exception as e:
        return {
            'companies': [],
            'departments': [],
            'categories': [],
            'cpt_count': 0,
            'error': str(e),
        }


@app.get('/api/hybrid-chatbot/code/{code}')
def hybrid_chatbot_explain(code: str):
    """Get detailed info about a CPT code from database"""
    try:
        return hybrid_chatbot.explain_code(code)
    except Exception as e:
        return {'ok': False, 'error': str(e)}


@app.post('/api/hybrid-chatbot/scrape-now')
def manual_scrape(company: str = None):
    """Manually trigger web scraping for company updates"""
    try:
        if company:
            result = CompanyScraper.scrape_company(company)
        else:
            result = CompanyScraper.scrape_all_companies()
        
        if result.get('ok'):
            return {'ok': True, 'message': f'Scrape completed', 'result': result}
        else:
            return {'ok': False, 'error': result.get('error')}
    except Exception as e:
        return {'ok': False, 'error': str(e)}


@app.get('/api/hybrid-chatbot/recent-changes')
def get_recent_changes(company: str = None, limit: int = 10):
    """Get recently detected changes from web scraping"""
    try:
        changes = CompanyScraper.get_recent_changes(company=company, limit=limit)
        return {
            'ok': True,
            'changes': changes,
            'company': company or 'all',
            'count': len(changes),
        }
    except Exception as e:
        return {'ok': False, 'error': str(e)}


@app.get('/api/hybrid-chatbot/database-stats')
def database_stats():
    """Get statistics about CPT codes in database"""
    try:
        return {
            'ok': True,
            'total_codes': CPTDataLoader.get_cpt_count(),
            'companies': CPTDataLoader.get_all_companies(),
            'departments': CPTDataLoader.get_all_departments(),
            'categories': CPTDataLoader.get_all_categories(),
            'configured_scraper_companies': CompanyScraper.get_configured_companies(),
        }
    except Exception as e:
        return {'ok': False, 'error': str(e)}


@app.post('/api/hybrid-chatbot/load-excel')
def load_cpt_excel(clear_existing: bool = False):
    """Load/reload CPT codes from Excel file into MongoDB"""
    try:
        result = CPTDataLoader.load_excel_to_mongo(clear_existing=clear_existing)
        return result
    except Exception as e:
        return {'ok': False, 'error': str(e)}


# ═══════════════════════════════════════════════════════════════════════════════
# RULE ENGINE — SQLite rule_registry.db integration
# ═══════════════════════════════════════════════════════════════════════════════

# ── VALIDATE CLAIM (REST integration point) ─────────────────────────────────
class ClaimValidationRequest(BaseModel):
    payer:                  str
    cpt_code:               str
    modifier_present:       str   = 'None'
    prior_auth_present:     bool  = False
    billed_amount:          float = 0.0
    claim_id:               str   = ''
    documentation_complete: bool  = True
    coverage_criteria_met:  bool  = True
    step_therapy_documented:bool  = False
    frequency_this_period:  int   = 1

@app.post('/validate_claim')
def validate_claim_rule_engine(req: ClaimValidationRequest):
    """
    Method A integration endpoint.
    POST /validate_claim  →  {"status": "Approved|Rejected|Review", "reason": ...}
    Compatible with external EHR / billing platform calls.
    """
    return claim_validator.validate(req.dict())


# ── LIST ALL ACTIVE RULES ───────────────────────────────────────────────────
@app.get('/api/rules')
def list_rules(payer: str = None):
    """Return all rules from rule_registry.db, optionally filtered by payer."""
    return rule_updater.get_all(payer=payer)


# ── ADD / UPDATE A RULE ─────────────────────────────────────────────────────
class RulePayload(BaseModel):
    payer:                str
    procedure_code:       str
    rule_type:            str
    limit_val:            int   = None
    per:                  str   = None
    action_if_violation:  str   = 'deny_claim'
    effective_date:       str   = ''
    source:               str   = 'manual'

@app.post('/api/rules')
def upsert_rule(rule: RulePayload):
    """Insert or update a rule in the SQLite registry."""
    rule_id = rule_updater.upsert(rule.dict())
    return {'rule_id': rule_id, 'status': 'saved'}


# ── DELETE A RULE ────────────────────────────────────────────────────────────
@app.delete('/api/rules/{rule_id}')
def delete_rule(rule_id: int):
    rule_updater.delete(rule_id)
    return {'deleted': rule_id}


# ── RULE ENGINE SUMMARY ─────────────────────────────────────────────────────
@app.get('/api/rules/summary')
def rules_summary():
    """Count of active rules grouped by payer and rule_type."""
    import sqlite3, os
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           '..', 'database', 'rule_registry.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT payer, rule_type, COUNT(*) as count
        FROM active_rules
        GROUP BY payer, rule_type
        ORDER BY payer, count DESC
    """).fetchall()
    total = conn.execute("SELECT COUNT(*) FROM active_rules").fetchone()[0]
    conn.close()
    return {
        'total_rules': total,
        'breakdown':   [dict(r) for r in rows],
    }


# ────────────────────────────────────────────────────────────────────────────
# REGULATORY INTELLIGENCE PLATFORM ENDPOINTS
# (New integrated regulatory intelligence system)
# ────────────────────────────────────────────────────────────────────────────

from regulation_manager import RegulationSourceManager, RegulationCategory
from update_classifier import RegulatoryUpdateClassifier, UpdateType
from compliance_analyzer import ComplianceAnalyzer
from medical_safety_analyzer import MedicalSafetyAnalyzer


class RegulatoryIntelligenceQuery(BaseModel):
    """Query parameters for regulatory intelligence dashboard"""
    category: str = "all"  # reimbursement_policy, compliance_regulation, medical_safety_update, clinical_guideline_update
    payer: str = "all"
    department: str = "all"
    severity: str = "all"  # For safety alerts
    limit: int = 25


@app.get('/api/regulatory/sources')
def get_regulatory_sources(category: str = "all"):
    """Get all regulatory sources, optionally filtered by category"""
    try:
        if category.lower() == "all":
            sources = RegulationSourceManager.get_active_sources()
        else:
            # Convert filter string to enum
            try:
                cat_enum = RegulationCategory[category.upper()]
                sources = RegulationSourceManager.get_sources_by_category(cat_enum)
            except KeyError:
                return {"error": f"Invalid category: {category}"}
        
        return {
            "total": len(sources),
            "sources": sources
        }
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/categories')
def get_regulatory_categories():
    """Get all available regulatory categories"""
    return {
        "categories": RegulationSourceManager.get_categories(),
        "category_descriptions": {
            "reimbursement_policy": "Insurance payer coverage and reimbursement policy updates",
            "compliance_regulation": "Healthcare regulatory compliance requirements (HIPAA, audits, coding)",
            "medical_safety_update": "FDA/CDC medical safety alerts, recalls, outbreak notifications",
            "clinical_guideline_update": "Clinical practice guidelines from medical societies (ACC, ASCO, IDSA)"
        }
    }


@app.get('/api/regulatory/updates')
def get_regulatory_updates(category: str = "all", limit: int = 50):
    """Get recent regulatory updates with classifications and analysis"""
    try:
        db = get_db()
        
        # Build query filters
        query = {}
        if category != "all":
            query["category"] = category
        
        # Try to get from regulatory_updates first (new data)
        updates = list(db.regulatory_updates.find(query).sort("id", -1).limit(limit))
        
        # If no data, fallback to policy_changes (legacy)
        if not updates:
            updates = list(db.policy_changes.find(query).sort("detected_at", -1).limit(limit))
        
        # Normalize the data structure
        enriched = []
        for update in updates:
            enriched_update = {
                'id': update.get('id', update.get('_id')),
                'title': update.get('title', ''),
                'category': update.get('category', 'unknown'),
                'source_organization': update.get('source_name', update.get('source_organization', 'Unknown')),
                'department': update.get('department', ''),
                'regulatory_body': update.get('regulatory_body', ''),
                'code': update.get('code', ''),
                'code_type': update.get('code_type', ''),
                'purpose': update.get('purpose', update.get('description', '')),
                'risk_level': update.get('risk_level', 'Medium'),
                'impact_type': update.get('impact_type', ''),
                'effective_date': update.get('effective_date', ''),
                'policy_change_type': update.get('policy_change_type', update.get('update_type', '')),
            }
            enriched.append(enriched_update)
        
        return {
            "total": len(enriched),
            "category_filter": category,
            "updates": enriched
        }
    except Exception as e:
        return {"error": str(e), "updates": []}


@app.get('/api/regulatory/dashboard')
def get_regulatory_intelligence_dashboard():
    """Get comprehensive regulatory intelligence dashboard with category summary"""
    try:
        db = get_db()
        
        # Try regulatory_updates first, fallback to policy_changes
        if db.regulatory_updates.count_documents({}) > 0:
            collection = db.regulatory_updates
            date_field = "id"
        else:
            collection = db.policy_changes
            date_field = "detected_at"
        
        # Count updates by category (both old and new naming)
        reimbursement_count = collection.count_documents({"category": {"$in": ["Reimbursement", "reimbursement_policy"]}})
        compliance_count = collection.count_documents({"category": {"$in": ["Compliance", "compliance_regulation"]}})
        medical_safety_count = collection.count_documents({"category": {"$in": ["Medical Safety", "medical_safety_update"]}})
        guideline_count = collection.count_documents({"category": {"$in": ["Guidelines", "clinical_guideline_update"]}})
        
        # Get recent updates from each category
        reimbursement_updates = list(
            collection.find({"category": {"$in": ["Reimbursement", "reimbursement_policy"]}})
            .sort(date_field, -1).limit(3)
        )
        compliance_updates = list(
            collection.find({"category": {"$in": ["Compliance", "compliance_regulation"]}})
            .sort(date_field, -1).limit(3)
        )
        safety_updates = list(
            collection.find({"category": {"$in": ["Medical Safety", "medical_safety_update"]}})
            .sort(date_field, -1).limit(3)
        )
        
        return {
            "dashboard": {
                "reimbursement_policy": {
                    "count": reimbursement_count,
                    "icon": "💰",
                    "label": "Reimbursement Policy",
                    "recent_updates": reimbursement_updates,
                    "priority_color": "blue",
                    "description": "Insurance payer coverage and reimbursement updates"
                },
                "compliance_regulation": {
                    "count": compliance_count,
                    "icon": "⚖️",
                    "label": "Compliance Regulation",
                    "recent_updates": compliance_updates,
                    "priority_color": "red" if compliance_count > 5 else "orange",
                    "description": "Regulatory compliance requirements and audit alerts"
                },
                "medical_safety_update": {
                    "count": medical_safety_count,
                    "icon": "🚨",
                    "label": "Medical Safety",
                    "recent_updates": safety_updates,
                    "priority_color": "red" if medical_safety_count > 3 else "orange",
                    "description": "FDA/CDC medical safety and outbreak alerts"
                },
                "clinical_guideline_update": {
                    "count": guideline_count,
                    "icon": "📋",
                    "label": "Clinical Guidelines",
                    "recent_updates": [],
                    "priority_color": "green",
                    "description": "Clinical practice guidelines and standards updates"
                }
            },
            "total_updates": reimbursement_count + compliance_count + medical_safety_count + guideline_count,
            "critical_alerts": medical_safety_count + compliance_count,
            "last_updated": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        return {"error": str(e), "dashboard": {}}


@app.post('/api/regulatory/classify')
def classify_regulatory_update(request: dict):
    """Classify a specific update into regulatory category"""
    try:
        classification = RegulatoryUpdateClassifier.classify_update(
            title=request.get("title", ""),
            description=request.get("description", ""),
            source_name=request.get("source_name", "Unknown")
        )
        
        # Get recommendations
        recommendations = RegulatoryUpdateClassifier.get_update_recommendations(classification)
        
        return {
            "classification": classification,
            "recommendations": recommendations
        }
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/compliance-analysis')
def analyze_compliance_update(request: dict):
    """Analyze compliance update in detail"""
    try:
        analysis = ComplianceAnalyzer.analyze_compliance_update(
            title=request.get("title", ""),
            description=request.get("description", ""),
            source_name=request.get("source_name", "Unknown")
        )
        
        report = ComplianceAnalyzer.generate_compliance_report(analysis)
        
        return {
            "analysis": analysis,
            "report": report
        }
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/safety-analysis')
def analyze_safety_alert(request: dict):
    """Analyze medical safety alert in detail"""
    try:
        analysis = MedicalSafetyAnalyzer.analyze_safety_alert(
            title=request.get("title", ""),
            description=request.get("description", ""),
            source_name=request.get("source_name", "Unknown")
        )
        
        report = MedicalSafetyAnalyzer.generate_safety_alert_report(analysis)
        
        return {
            "analysis": analysis,
            "report": report
        }
    except Exception as e:
        return {"error": str(e)}


# ────────────────────────────────────────────────────────────────────────────
# MONITORING ENDPOINTS - Live Portal Scanning
# ────────────────────────────────────────────────────────────────────────────

@app.get('/api/regulatory/monitor/status')
def get_monitoring_status():
    """Get current monitoring status and statistics"""
    try:
        stats = RegulatoryMonitor.get_monitoring_stats()
        due_sources = RegulatoryMonitor.get_sources_needing_check()
        
        return {
            "status": "active",
            "stats": stats,
            "sources_due_for_check": len(due_sources),
            "sources_list": due_sources,
            "last_updated": datetime.now().isoformat()
        }
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/monitor/check/{source_id}')
def check_source_for_updates(source_id: str):
    """Manually trigger a check on a specific regulatory source"""
    try:
        result = RegulatoryMonitor.check_source_for_updates(source_id)
        return result
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/monitor/check-all')
def check_all_sources_for_updates():
    """Trigger checks on all regulatory sources"""
    try:
        result = RegulatoryMonitor.check_all_sources()
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/monitor/history/{source_id}')
def get_source_monitoring_history(source_id: str, limit: int = 50):
    """Get monitoring history for a specific source"""
    try:
        history = RegulatoryMonitor.get_monitoring_history(source_id, limit)
        return {
            "source_id": source_id,
            "history_count": len(history),
            "history": history
        }
    except Exception as e:
        return {"error": str(e)}


# ────────────────────────────────────────────────────────────────────────────
# NOTIFICATION ENDPOINTS - Automated Alerts
# ────────────────────────────────────────────────────────────────────────────

@app.post('/api/regulatory/notifications/send')
def send_notification(request: dict):
    """Send a notification about a regulatory update"""
    try:
        result = NotificationService.send_notification(
            title=request.get("title", ""),
            message=request.get("message", ""),
            update_id=request.get("update_id", ""),
            update_type=request.get("update_type", ""),
            severity=request.get("severity", "medium"),
            channels=request.get("channels"),
            recipients=request.get("recipients"),
            priority=request.get("priority", "high")
        )
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/notifications/history')
def get_notification_history(limit: int = 50):
    """Get recent notification history"""
    try:
        notifications = NotificationService.get_notification_history(limit)
        return {
            "total": len(notifications),
            "notifications": notifications
        }
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/notifications/webhooks/register')
def register_webhook(request: dict):
    """Register a webhook for receiving regulatory update notifications"""
    try:
        result = NotificationService.register_webhook(
            url=request.get("url", ""),
            description=request.get("description", ""),
            events=request.get("events")
        )
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/notifications/webhooks')
def get_registered_webhooks():
    """Get all registered webhooks"""
    try:
        webhooks = NotificationService.get_registered_webhooks()
        return {
            "total": len(webhooks),
            "webhooks": webhooks
        }
    except Exception as e:
        return {"error": str(e)}


# ────────────────────────────────────────────────────────────────────────────
# ANALYTICS ENDPOINTS - Historical Trending
# ────────────────────────────────────────────────────────────────────────────

@app.get('/api/regulatory/analytics/trends')
def get_regulatory_trends(days: int = 30):
    """Get regulatory update trends over time"""
    try:
        timeline = RegulatoryAnalytics.get_category_timeline(days)
        return {
            "period_days": days,
            "trends": timeline
        }
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/analytics/sources')
def get_source_analytics(days: int = 30):
    """Get analytics by regulatory source"""
    try:
        result = RegulatoryAnalytics.get_source_activity(days)
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/analytics/departments')
def get_department_impact_analytics(days: int = 30):
    """Get which departments are most impacted by regulatory changes"""
    try:
        result = RegulatoryAnalytics.get_department_impact(days)
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/analytics/trending-topics')
def get_trending_topics(days: int = 30):
    """Get trending regulatory topics and keywords"""
    try:
        result = RegulatoryAnalytics.get_trending_topics(days)
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/analytics/compliance-scorecard')
def get_compliance_scorecard():
    """Get compliance scorecard with key metrics"""
    try:
        result = RegulatoryAnalytics.get_compliance_scorecard()
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/analytics/alert-performance')
def get_alert_performance_analytics():
    """Get notification/alert performance metrics"""
    try:
        result = RegulatoryAnalytics.get_alert_performance()
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/analytics/executive-summary')
def get_executive_summary(days: int = 30):
    """Get comprehensive executive summary"""
    try:
        result = RegulatoryAnalytics.generate_executive_summary(days)
        return result
    except Exception as e:
        return {"error": str(e)}


# ────────────────────────────────────────────────────────────────────────────
# ALERT RULES ENDPOINTS - Department-Specific Configuration
# ────────────────────────────────────────────────────────────────────────────

@app.post('/api/regulatory/rules/create')
def create_alert_rule(request: dict):
    """Create a new alert rule for a department"""
    try:
        result = AlertRulesEngine.create_rule(
            name=request.get("name", ""),
            department=request.get("department", ""),
            update_type=request.get("update_type", "all"),
            severity_threshold=request.get("severity_threshold", "medium"),
            channels=request.get("channels", []),
            recipients=request.get("recipients", []),
            description=request.get("description", "")
        )
        return result
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/rules')
def get_all_alert_rules():
    """Get all alert rules"""
    try:
        rules = AlertRulesEngine.get_all_rules()
        return {
            "total": len(rules),
            "rules": rules
        }
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/rules/department/{department}')
def get_department_alert_rules(department: str):
    """Get alert rules for a specific department"""
    try:
        rules = AlertRulesEngine.get_rules_by_department(department)
        return {
            "department": department,
            "total": len(rules),
            "rules": rules
        }
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/rules/{rule_id}/update')
def update_alert_rule(rule_id: str, request: dict):
    """Update an existing alert rule"""
    try:
        result = AlertRulesEngine.update_rule(rule_id, request)
        return result
    except Exception as e:
        return {"error": str(e)}


@app.delete('/api/regulatory/rules/{rule_id}')
def delete_alert_rule(rule_id: str):
    """Delete an alert rule"""
    try:
        result = AlertRulesEngine.delete_rule(rule_id)
        return result
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/rules/evaluate')
def evaluate_alert_rules(request: dict):
    """Evaluate which rules would trigger for a specific update"""
    try:
        rules = AlertRulesEngine.evaluate_rules_for_update(
            update_type=request.get("update_type", ""),
            severity=request.get("severity", ""),
            department=request.get("department", "")
        )
        return {
            "matching_rules": len(rules),
            "rules": rules
        }
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/rules/statistics')
def get_alert_rules_statistics():
    """Get statistics about alert rules"""
    try:
        stats = AlertRulesEngine.get_rule_statistics()
        return stats
    except Exception as e:
        return {"error": str(e)}


@app.get('/api/regulatory/rules/defaults')
def get_default_alert_rules():
    """Get recommended default alert rules"""
    try:
        defaults = AlertRulesEngine.get_default_rules()
        return {
            "defaults_available": len(defaults),
            "rules": defaults
        }
    except Exception as e:
        return {"error": str(e)}


@app.post('/api/regulatory/rules/import-defaults')
def import_default_rules():
    """Import recommended default alert rules for all departments"""
    try:
        defaults = AlertRulesEngine.get_default_rules()
        result = AlertRulesEngine.import_rules(defaults)
        return {
            "status": "imported",
            "inserted": result["inserted_count"],
            "errors": result["error_count"]
        }
    except Exception as e:
        return {"error": str(e)}


# ────────────────────────────────────────────────────────────────────────────
# LIVE POLICY SCANNING ENDPOINTS - On-Demand Policy Analysis
# ────────────────────────────────────────────────────────────────────────────

class PolicyScanRequest(BaseModel):
    """Request model for on-demand policy scanning"""
    url: str
    source_name: str

@app.post('/api/scrape_policy')
def scrape_policy(request: PolicyScanRequest, background_tasks = None):
    """
    Trigger on-demand policy scraping and analysis
    
    Endpoint: POST /api/scrape_policy
    Request: {"url": "https://...", "source_name": "BCBS"}
    Response: {"status": "started"|"completed"|"failed", "result": {...}}
    
    Executes full 11-step pipeline in background:
    1. Scrape policy page (Playwright)
    2. Compare with previous version
    3. Detect policy changes
    4. Extract changed text
    5. Chunk text into segments
    6. Generate embeddings
    7. Store in vector DB
    8. Retrieve relevant chunks
    9. Extract rules with LLM
    10. Run claims impact simulation
    11. Save results to database
    """
    try:
        logger.info(f'Policy scan requested: {request.source_name} | {request.url}')
        
        # Execute pipeline synchronously (can be converted to async background task)
        # For now, running synchronously so user gets immediate feedback
        result = PolicyPipeline.run_full_pipeline(request.url, request.source_name)
        
        return {
            "status": result.get("status", "unknown"),
            "source": result.get("source"),
            "message": "Policy scan completed" if result.get("status") == "completed" else f"Policy scan {result.get('status')}",
            "result": result.get("final_result"),
            "error": result.get("error")
        }
    
    except Exception as e:
        logger.error(f'Policy scan error: {str(e)}')
        return {
            "status": "failed",
            "error": str(e),
            "message": "Policy scan failed"
        }

@app.get('/api/scrape_policy/results')
def get_policy_scan_results(source: str = None, limit: int = 20):
    """
    Get all policy scan results, optionally filtered by source
    
    Returns list of scan result files with metadata
    """
    try:
        import os
        results_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..',
            'database',
            'live_scan_results'
        )
        
        results = []
        if os.path.exists(results_dir):
            files = sorted(
                [f for f in os.listdir(results_dir) if f.endswith('_result.json')],
                reverse=True
            )[:limit]
            
            for filename in files:
                if source and source.lower() not in filename.lower():
                    continue
                    
                with open(os.path.join(results_dir, filename), 'r') as f:
                    result_data = json.load(f)
                    results.append({
                        'filename': filename,
                        'source': result_data.get('source'),
                        'policy_url': result_data.get('policy_url'),
                        'has_changes': result_data.get('has_changes'),
                        'affected_claims': result_data.get('affected_claims', 0),
                        'estimated_revenue_loss': result_data.get('estimated_revenue_loss', 0),
                        'risk_level': result_data.get('risk_level'),
                        'analysis_timestamp': result_data.get('analysis_timestamp')
                    })
        
        return {
            "total": len(results),
            "results": results
        }
    
    except Exception as e:
        logger.error(f'Error retrieving results: {str(e)}')
        return {
            "error": str(e),
            "total": 0,
            "results": []
        }

@app.get('/api/scrape_policy/results/{filename}')
def get_policy_scan_result_detail(filename: str):
    """
    Get detailed result of a specific policy scan
    
    Returns full analysis with rules, simulation data, etc.
    """
    try:
        import os
        
        # Security: validate filename
        if '..' in filename or '/' in filename or '\\' in filename:
            return {"error": "Invalid filename"}
        
        results_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..',
            'database',
            'live_scan_results'
        )
        
        file_path = os.path.join(results_dir, filename)
        
        if not os.path.exists(file_path):
            return {"error": f"Result file not found: {filename}"}
        
        with open(file_path, 'r') as f:
            result_data = json.load(f)
        
        return {
            "success": True,
            "result": result_data
        }
    
    except Exception as e:
        logger.error(f'Error retrieving result detail: {str(e)}')
        return {
            "error": str(e)
        }

@app.post('/api/scrape_policy/simulate')
def simulate_policy_impact(request: dict):
    """
    Run claims impact simulation on extracted policy rules
    
    Request: {"rules": [{rule_object}], "source_name": "BCBS"}
    Response: {affected_claims, revenue_loss, risk_level, ...}
    """
    try:
        rules = request.get('rules', [])
        source_name = request.get('source_name', 'Unknown')
        
        result = SimulationEngine.run_impact_simulation(rules, source_name)
        
        return {
            "status": "completed",
            "simulation": result
        }
    
    except Exception as e:
        logger.error(f'Simulation error: {str(e)}')
        return {
            "status": "failed",
            "error": str(e)
        }

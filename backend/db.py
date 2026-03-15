"""
db.py — central MongoDB connection for ClaimGuard AI.
All modules import get_db() and init_db() from here.
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from dotenv import load_dotenv
import os

# Load .env from the backend folder regardless of cwd
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
DB_NAME   = 'claimguard'

_client = None


def get_db():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return _client[DB_NAME]


def init_db():
    db = get_db()

    # Verify connection
    _client.admin.command('ping')

    # claims
    db.claims.create_index([('cpt_code',  ASCENDING)], background=True)
    db.claims.create_index([('status',    ASCENDING)], background=True)
    db.claims.create_index([('payer',     ASCENDING)], background=True)

    # policy_changes  (_id = policy_id string)
    db.policy_changes.create_index([('payer',       ASCENDING)],  background=True)
    db.policy_changes.create_index([('change_type', ASCENDING)],  background=True)
    db.policy_changes.create_index([('detected_at', DESCENDING)], background=True)

    # assessments
    db.assessments.create_index([('change_id',  ASCENDING)],  background=True)
    db.assessments.create_index([('risk_level', ASCENDING)],  background=True)
    db.assessments.create_index([('created_at', DESCENDING)], background=True)

    # simulation_results
    db.simulation_results.create_index([('change_id',       ASCENDING)],  background=True)
    db.simulation_results.create_index([('revenue_at_risk', DESCENDING)], background=True)

    # audit_log
    db.audit_log.create_index([('timestamp',  DESCENDING)], background=True)
    db.audit_log.create_index([('event_type', ASCENDING)],  background=True)
    db.audit_log.create_index([('change_id',  ASCENDING)],  background=True)

    # page_hashes  (_id = url string)
    # policy_chunks (_id = chunk_id string)
    # fee_schedule  (_id = cpt_code string)
    db.cpt_codes.create_index([('code', ASCENDING)], background=True)

    print('[DB] MongoDB (local) connected and indexes created')
    return db

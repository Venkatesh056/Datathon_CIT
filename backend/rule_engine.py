"""
Rule Engine — SQLite-backed billing rule registry + ClaimValidator.

Tables
------
active_rules  : structured rules extracted from policy changes
rule_audit    : log of every claim validation decision

Integration
-----------
REST  : POST /validate_claim   ->  {"status": "Approved|Rejected|Review", "reason": ...}
DB    : connect to database/rule_registry.db and read active_rules directly
Code  : from rule_engine import ClaimValidator; validator.validate(claim_dict)
"""
import sqlite3, os, json
from datetime import datetime

DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), '..', 'database', 'rule_registry.db'
)


# ── Schema bootstrap ──────────────────────────────────────────────────────────
def init_rule_db():
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS active_rules (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            payer               TEXT    NOT NULL,
            procedure_code      TEXT    NOT NULL,
            rule_type           TEXT    NOT NULL,
            limit_val           INTEGER,
            per                 TEXT,
            action_if_violation TEXT    DEFAULT 'deny_claim',
            effective_date      TEXT,
            source              TEXT,
            updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS rule_audit (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id      TEXT,
            payer         TEXT,
            cpt_code      TEXT,
            decision      TEXT,
            rule_id       INTEGER,
            reason        TEXT,
            checked_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Seed demo rules if table is empty
    if c.execute("SELECT COUNT(*) FROM active_rules").fetchone()[0] == 0:
        _seed_demo_rules(c)
    conn.commit()
    conn.close()
    print(f'[RULE-ENGINE] SQLite rule registry ready at: {DB_PATH}')


def _seed_demo_rules(cursor):
    rules = [
        ('UnitedHealth', 'CPT27447', 'prior_auth',      None, None,    'deny_claim',  '2026-04-01', 'UHC_PA_Policy'),
        ('UnitedHealth', 'CPT27130', 'prior_auth',      None, None,    'deny_claim',  '2026-04-01', 'UHC_PA_Policy'),
        ('BCBS',         'CPT45378', 'frequency_limit', 1,    'year',  'deny_claim',  '2026-05-01', 'BCBS_Colonoscopy_Policy'),
        ('BCBS',         'CPT45380', 'documentation',   None, None,    'review_claim','2026-05-01', 'BCBS_Colonoscopy_Policy'),
        ('Medicare',     'CPT95249', 'coverage_limit',  None, None,    'deny_claim',  '2026-04-01', 'CMS_NCD_CGM'),
        ('Medicare',     'CPT95250', 'coverage_limit',  None, None,    'deny_claim',  '2026-04-01', 'CMS_NCD_CGM'),
        ('Medicare',     'CPT70553', 'documentation',   None, None,    'review_claim','2026-03-15', 'CMS_LCD_MRI'),
        ('Medicare',     'CPT70552', 'documentation',   None, None,    'review_claim','2026-03-15', 'CMS_LCD_MRI'),
        ('Medicare',     'CPT75572', 'coverage_added',  None, None,    'approve',     '2026-02-01', 'CMS_NCD_CardiacCT'),
        ('Medicaid',     'CPT80053', 'prior_auth',      None, None,    'approve',     '2026-02-20', 'Medicaid_Lab_Policy'),
        ('Medicaid',     'CPT80061', 'prior_auth',      None, None,    'approve',     '2026-02-20', 'Medicaid_Lab_Policy'),
        ('CMS',          'CPT99213', 'modifier_required',None, None,   'deny_claim',  '2026-04-15', 'CMS_LCD_Modifier25'),
        ('CMS',          'CPT99215', 'audit_flag',      None, None,    'review_claim','2026-03-01', 'CMS_Audit_ED_L5'),
        ('Aetna',        'CPT95249', 'step_therapy',    None, None,    'deny_claim',  '2026-03-15', 'Aetna_CGM_StepTherapy'),
        ('Aetna',        'CPT29827', 'prior_auth',      None, None,    'deny_claim',  '2026-03-20', 'Aetna_PA_2026'),
        ('UnitedHealth', 'CPT99285', 'audit_flag',      None, None,    'review_claim','2026-03-01', 'UHC_ED_AuditProgram'),
    ]
    cursor.executemany("""
        INSERT INTO active_rules
            (payer, procedure_code, rule_type, limit_val, per,
             action_if_violation, effective_date, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, rules)


# ── RuleUpdater ───────────────────────────────────────────────────────────────
class RuleUpdater:
    """Insert or update rules in the registry."""

    def upsert(self, rule: dict) -> int:
        conn = sqlite3.connect(DB_PATH)
        c    = conn.cursor()
        # Check if identical payer+code+type already exists
        row = c.execute("""
            SELECT id FROM active_rules
            WHERE payer=? AND procedure_code=? AND rule_type=?
        """, (rule['payer'], rule['procedure_code'], rule['rule_type'])).fetchone()

        if row:
            c.execute("""
                UPDATE active_rules
                SET limit_val=?, per=?, action_if_violation=?,
                    effective_date=?, source=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """, (rule.get('limit_val'), rule.get('per'),
                  rule.get('action_if_violation', 'deny_claim'),
                  rule.get('effective_date'), rule.get('source'), row[0]))
            rule_id = row[0]
        else:
            c.execute("""
                INSERT INTO active_rules
                    (payer, procedure_code, rule_type, limit_val, per,
                     action_if_violation, effective_date, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (rule['payer'], rule['procedure_code'], rule['rule_type'],
                  rule.get('limit_val'), rule.get('per'),
                  rule.get('action_if_violation', 'deny_claim'),
                  rule.get('effective_date'), rule.get('source')))
            rule_id = c.lastrowid

        conn.commit()
        conn.close()
        return rule_id

    def get_all(self, payer: str = None) -> list:
        conn  = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c     = conn.cursor()
        if payer:
            rows = c.execute(
                "SELECT * FROM active_rules WHERE payer=? ORDER BY updated_at DESC", (payer,)
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT * FROM active_rules ORDER BY updated_at DESC"
            ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def delete(self, rule_id: int):
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DELETE FROM active_rules WHERE id=?", (rule_id,))
        conn.commit()
        conn.close()


# ── ClaimValidator ────────────────────────────────────────────────────────────
class ClaimValidator:
    """
    Validate a claim dict against active_rules.

    Claim dict schema
    -----------------
    {
        "payer"             : "Medicare",
        "cpt_code"          : "CPT99213",
        "modifier_present"  : "25",          # or "None"
        "prior_auth_present": true,
        "billed_amount"     : 150.00,
        "claim_id"          : "CLM12345"     # optional
    }
    """

    RISK_PRIORITY = {
        'deny_claim':    3,
        'review_claim':  2,
        'approve':       1,
    }

    def validate(self, claim: dict) -> dict:
        payer    = claim.get('payer', '').strip()
        cpt      = claim.get('cpt_code', '').strip()
        claim_id = claim.get('claim_id', 'UNKNOWN')

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c    = conn.cursor()

        # Fetch all rules matching this payer + code
        rules = c.execute("""
            SELECT * FROM active_rules
            WHERE (payer=? OR payer='ALL') AND procedure_code=?
            ORDER BY updated_at DESC
        """, (payer, cpt)).fetchall()
        conn.close()

        if not rules:
            self._log(claim_id, payer, cpt, 'Approved', None,
                      'No active rules found for this payer/code combination.')
            return {
                'status': 'Approved',
                'reason': 'No active rules found for this payer/code combination.',
                'rules_checked': 0,
                'claim_id': claim_id,
            }

        # Evaluate each rule
        violations = []
        for rule in rules:
            result = self._check_rule(claim, dict(rule))
            if result:
                violations.append((result, dict(rule)))

        if not violations:
            self._log(claim_id, payer, cpt, 'Approved', None,
                      f'Passed {len(rules)} active rule(s).')
            return {
                'status': 'Approved',
                'reason': f'Claim passed all {len(rules)} active rule(s).',
                'rules_checked': len(rules),
                'claim_id': claim_id,
            }

        # Pick highest-priority violation
        violations.sort(key=lambda x: self.RISK_PRIORITY.get(x[1]['action_if_violation'], 0), reverse=True)
        top_reason, top_rule = violations[0]
        action  = top_rule['action_if_violation']
        status  = 'Rejected' if action == 'deny_claim' else 'Review'

        self._log(claim_id, payer, cpt, status, top_rule['id'], top_reason)

        return {
            'status':         status,
            'reason':         top_reason,
            'action':         action,
            'rule_id':        top_rule['id'],
            'rule_type':      top_rule['rule_type'],
            'effective_date': top_rule['effective_date'],
            'source':         top_rule['source'],
            'rules_checked':  len(rules),
            'violations':     len(violations),
            'claim_id':       claim_id,
        }

    def _check_rule(self, claim: dict, rule: dict) -> str | None:
        rt     = rule['rule_type']
        action = rule.get('action_if_violation', 'deny_claim')

        # If the rule explicitly approves (e.g. prior auth removed / coverage added),
        # there is no violation to raise.
        if action == 'approve':
            return None

        if rt == 'prior_auth':
            if not claim.get('prior_auth_present'):
                return (f"Prior authorization required for {claim.get('cpt_code')} "
                        f"under {rule['payer']} (effective {rule['effective_date']}). "
                        f"No prior auth found on claim.")

        elif rt == 'modifier_required':
            mod = str(claim.get('modifier_present', 'None')).upper()
            if mod in ('NONE', '', 'NULL'):
                return (f"Modifier-25 required for {claim.get('cpt_code')} "
                        f"under {rule['payer']}. Claim submitted without required modifier.")

        elif rt == 'documentation':
            if not claim.get('documentation_complete', True):
                return (f"Insufficient documentation for {claim.get('cpt_code')} "
                        f"under {rule['payer']}. Medical necessity records required.")

        elif rt == 'frequency_limit':
            limit = rule.get('limit_val', 1)
            freq  = claim.get('frequency_this_period', 1)
            per   = rule.get('per', 'year')
            if freq and freq > limit:
                return (f"Frequency limit exceeded: {claim.get('cpt_code')} billed "
                        f"{freq}x but limit is {limit} per {per} under {rule['payer']}.")

        elif rt == 'coverage_limit':
            if not claim.get('coverage_criteria_met', True):
                return (f"Coverage criteria not met for {claim.get('cpt_code')} "
                        f"under {rule['payer']}. Patient eligibility criteria required.")

        elif rt == 'step_therapy':
            if not claim.get('step_therapy_documented'):
                return (f"Step therapy not documented for {claim.get('cpt_code')} "
                        f"under {rule['payer']}. Prior treatment failure must be on file.")

        elif rt == 'audit_flag':
            return (f"{claim.get('cpt_code')} is flagged for audit review under "
                    f"{rule['payer']} as of {rule['effective_date']}.")

        return None

    def _log(self, claim_id, payer, cpt, decision, rule_id, reason):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("""
                INSERT INTO rule_audit (claim_id, payer, cpt_code, decision, rule_id, reason)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (claim_id, payer, cpt, decision, rule_id, reason))
            conn.commit()
            conn.close()
        except Exception:
            pass


# ── Singletons ────────────────────────────────────────────────────────────────
rule_updater   = RuleUpdater()
claim_validator = ClaimValidator()

import requests, hashlib, re
from bs4 import BeautifulSoup
from datetime import datetime
from parser import parse_policy_document
from db import get_db

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept': 'text/html,application/xhtml+xml',
}

# ── Title relevance filter ────────────────────────────────────────────────────
_REJECT = {
    '404', 'news archives', 'communications', 'small business',
    'for employers', 'for producers', 'for providers', 'individuals and families',
    'provider enrollment', 'sign in', 'new user', 'user access',
    'opens in new window', 'accessibility', 'contact us', 'about us',
    'privacy policy', 'terms of use', 'site map', 'home', 'search',
    'language assistance', 'nondiscrimination',
}
_KEEP = {
    'coverage', 'reimbursement', 'prior auth', 'prior authorization',
    'medically necessary', 'cpt', 'icd', 'billing', 'fee schedule',
    'fee-schedule', 'documentation', 'audit', 'modifier', 'authorization',
    'restriction', 'colonoscopy', 'mri', 'cardiac', 'insulin',
    'arthroplasty', 'physician', 'clinical policy', 'medical policy',
    'benefit', 'denial', 'drug', 'formulary', 'procedure', 'diagnosis',
    'treatment', 'therapy', 'guideline', 'criterion', 'criteria',
    'lcd', 'ncd', 'transmittal', 'medicare', 'medicaid', 'coverage policy',
}

def is_policy_relevant(title: str) -> bool:
    """Return True only if the title looks like a genuine policy entry."""
    t = title.lower().strip()
    if len(t) < 15:
        return False
    for phrase in _REJECT:
        if phrase in t:
            return False
    return any(kw in t for kw in _KEEP)

TARGETS = [
    # ── Government / CMS ─────────────────────────────────────────────────────
    {'name':'CMS_NCD',          'payer':'Medicare',    'geo':'NATIONAL',
     'url':'https://www.cms.gov/medicare-coverage-database/view/ncds.aspx',
     'type':'ncd'},
    {'name':'CMS_LCD',          'payer':'Medicare',    'geo':'NATIONAL',
     'url':'https://www.cms.gov/medicare-coverage-database/view/lcds.aspx',
     'type':'lcd'},
    {'name':'CMS_TRANSMITTALS', 'payer':'Medicare',    'geo':'NATIONAL',
     'url':'https://www.cms.gov/regulations-and-guidance/guidance/transmittals/2025-transmittals',
     'type':'transmittal'},
    {'name':'CMS_FEE_SCHEDULE', 'payer':'Medicare',    'geo':'NATIONAL',
     'url':'https://www.cms.gov/medicare/payment/fee-schedules/physician',
     'type':'fee_schedule'},

    # ── UnitedHealthcare ──────────────────────────────────────────────────────
    {'name':'UHC_REIMBURSEMENT','payer':'UnitedHealth','geo':'NATIONAL',
     'url':'https://www.uhcprovider.com/en/policies-protocols/commercial-policies/commercial-reimbursement-policies.html',
     'type':'payer_policy'},
    {'name':'UHC_PRIOR_AUTH',   'payer':'UnitedHealth','geo':'NATIONAL',
     'url':'https://www.uhcprovider.com/en/prior-auth-advance-notification.html',
     'type':'pa_policy'},

    # ── Aetna ─────────────────────────────────────────────────────────────────
    {'name':'AETNA_CPB',        'payer':'Aetna',       'geo':'NATIONAL',
     'url':'https://www.aetna.com/health-care-professionals/clinical-policy-bulletins/medical-clinical-policy-bulletins.html',
     'type':'payer_policy'},
    {'name':'AETNA_PA',         'payer':'Aetna',       'geo':'NATIONAL',
     'url':'https://www.aetna.com/health-care-professionals/prior-authorization-overview.html',
     'type':'pa_policy'},

    # ── BlueCross BlueShield (Anthem) ─────────────────────────────────────────
    {'name':'BCBS_MEDICAL',     'payer':'BlueCross',   'geo':'NATIONAL',
     'url':'https://www.anthem.com/provider/medical-policies/',
     'type':'payer_policy'},
    {'name':'BCBS_PA',          'payer':'BlueCross',   'geo':'NATIONAL',
     'url':'https://www.anthem.com/provider/prior-authorization/',
     'type':'pa_policy'},
]


PAYER_ALIASES = {
    'Aetna': ['Aetna'],
    'UnitedHealth': ['UnitedHealth', 'United Healthcare', 'UnitedHealthcare', 'UHC'],
    'BlueCross': ['BlueCross', 'Blue Cross', 'Blue Cross Blue Shield', 'BCBS', 'Anthem', 'Elevance'],
    'Medicare': ['Medicare', 'CMS'],
    'Medicaid': ['Medicaid'],
}


def get_source_variants(source: str) -> list[str]:
    s = str(source or '').strip()
    if not s or s == 'All':
        all_variants = set()
        for vals in PAYER_ALIASES.values():
            all_variants.update(vals)
        return sorted(all_variants)

    for canonical, aliases in PAYER_ALIASES.items():
        if s.lower() == canonical.lower() or any(s.lower() == a.lower() for a in aliases):
            return sorted(set([canonical] + aliases))

    return [s]


def resolve_targets(source: str = 'All'):
    if not source or source == 'All':
        return TARGETS

    variants = {v.lower() for v in get_source_variants(source)}
    selected = []
    for t in TARGETS:
        payer = str(t.get('payer', '')).strip()
        if payer.lower() in variants:
            selected.append(t)
            continue

        for canonical, aliases in PAYER_ALIASES.items():
            if payer.lower() == canonical.lower() and any(a.lower() in variants for a in aliases):
                selected.append(t)
                break

    return selected


def get_last_scan_timestamps(source: str = 'All') -> dict:
    db = get_db()
    targets = resolve_targets(source)

    by_payer: dict[str, str] = {}
    for t in targets:
        payer = t.get('payer', 'Unknown')
        doc = db.page_hashes.find_one({'_id': t['url']}, {'updated_at': 1})
        ts = str(doc.get('updated_at', '')) if doc else ''
        if not ts:
            continue
        prev = by_payer.get(payer, '')
        if not prev or ts > prev:
            by_payer[payer] = ts

    if source == 'All' and by_payer:
        by_payer['All'] = max(by_payer.values())
    return by_payer


def get_page_hash(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        return hashlib.md5(resp.content).hexdigest()
    except Exception as e:
        print(f'Scan failed for {url}: {e}')
        return None


def scan_for_changes(source: str = 'All', return_details: bool = False):
    """
    Full autonomous pipeline on every detected change:
      L1 scan → L2 parse → L3 reason (Groq) → L4 execute (freeze + audit)
    """
    from reasoning import reason_about_change
    from executor  import execute_compliance_actions

    db        = get_db()
    new_count = 0

    targets = resolve_targets(source)
    updates = []

    for target in targets:
        new_hash = get_page_hash(target['url'])
        if not new_hash:
            continue

        doc = db.page_hashes.find_one({'_id': target['url']})

        if doc is None:
            # First time seeing this URL — store hash, no pipeline needed
            db.page_hashes.replace_one(
                {'_id': target['url']},
                {'_id': target['url'], 'hash': new_hash,
                 'updated_at': datetime.now().isoformat()},
                upsert=True
            )
            print(f'[SCANNER] First scan stored: {target["name"]}')

        elif doc['hash'] != new_hash:
            print(f'[SCANNER] CHANGE DETECTED: {target["name"]} at {datetime.now()}')

            # Update stored hash
            db.page_hashes.update_one(
                {'_id': target['url']},
                {'$set': {'hash': new_hash, 'updated_at': datetime.now().isoformat()}}
            )

            # L1→L2: scrape, parse, embed
            doc_ids = extract_and_store(target)
            updates.append({
                'source': target.get('name', ''),
                'payer': target.get('payer', ''),
                'url': target.get('url', ''),
                'documents_ingested': len(doc_ids),
            })

            # L3→L4: reason + execute for every new/updated policy doc
            for doc_id in doc_ids:
                print(f'[SCANNER] Running L3 reasoning for {doc_id} …')
                try:
                    assessment = reason_about_change(doc_id)
                    if assessment:
                        actions = execute_compliance_actions(doc_id, assessment)
                        risk    = assessment.get('risk_level', 'UNKNOWN')
                        print(f'[SCANNER] Pipeline complete: {doc_id} → {risk} '
                              f'| {len(actions)} compliance actions taken')
                    else:
                        print(f'[SCANNER] No assessment returned for {doc_id}')
                except Exception as e:
                    print(f'[SCANNER] Pipeline error for {doc_id}: {e}')

            new_count += 1

    print(f'[SCANNER] Scan complete — {new_count} changed portals processed (scope={source}).')
    if return_details:
        return {
            'source': source,
            'processed_targets': len(targets),
            'changes_detected': new_count,
            'updates': updates,
            'last_scan_by_source': get_last_scan_timestamps(source),
        }
    return new_count


def extract_and_store(target):
    """Scrape, parse into policy_changes, embed into ChromaDB. Returns list of doc_ids."""
    resp      = requests.get(target['url'], headers=HEADERS, timeout=30)
    soup      = BeautifulSoup(resp.content, 'lxml')
    payer     = target.get('payer', 'Medicare')
    geo       = target.get('geo',   'NATIONAL')
    page_text = soup.get_text(separator=' ', strip=True)[:5000]

    # Try table rows first (CMS style); fall back to headings/links (payer portals)
    entries = []
    for row in soup.select('table tr')[1:6]:
        cols = row.find_all('td')
        if len(cols) >= 2:
            entries.append((cols[0].get_text(strip=True),
                            cols[1].get_text(strip=True)))

    if not entries:
        for tag in soup.select('h2, h3, li a')[:5]:
            text = tag.get_text(strip=True)
            if len(text) > 10:
                entries.append((text, datetime.now().strftime('%Y-%m-%d')))

    if not entries:
        title_tag = soup.find('title')
        entries.append((title_tag.get_text(strip=True) if title_tag else target['name'],
                        datetime.now().strftime('%Y-%m-%d')))

    db      = get_db()
    doc_ids = []
    for title, date in entries:
        if not is_policy_relevant(title):
            print(f'[SCANNER] Skipped low-value entry: {repr(title)[:60]}')
            continue
        doc_id = hashlib.md5((target['name'] + title).encode()).hexdigest()[:16]
        db.policy_changes.replace_one(
            {'_id': doc_id},
            {
                '_id':                 doc_id,
                'source':              target['name'],
                'title':               title,
                'change_type':         target['type'],
                'effective_date':      date,
                'payer':               payer,
                'geographic_scope':    geo,
                'raw_text':            page_text,
                'detected_at':         datetime.now().isoformat(),
                'pdf_url':             '',
                'affected_cpt_codes':  [],
                'affected_icd10_codes': [],
            },
            upsert=True
        )
        # L2: extract CPT/ICD codes + embed into ChromaDB
        parse_policy_document(doc_id, title, page_text)
        doc_ids.append(doc_id)

    return doc_ids


if __name__ == '__main__':
    count = scan_for_changes()
    print(f'[SCANNER] {count} new changes detected and fully processed.')

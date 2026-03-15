import re, json
from rag import embed_and_store
from db import get_db


def load_code_lists():
    db = get_db()
    return set(db.fee_schedule.distinct('_id'))


CPT_PATTERN  = re.compile(r'\b(\d{5})\b')
ICD_PATTERN  = re.compile(r'\b([A-Z]\d{2}\.?\w{0,4})\b')
DATE_PATTERN = re.compile(r'\b(\d{1,2}/\d{1,2}/\d{4}|20\d{2}-\d{2}-\d{2})\b')

CHANGE_KEYWORDS = {
    'COVERAGE_REMOVED':     ['non-covered','no longer covered','excluded','denied'],
    'COVERAGE_RESTRICTED':  ['only covered when','limited to','requires','must have'],
    'COVERAGE_ADDED':       ['now covered','newly covered','expanded','added'],
    'PA_REQUIRED':          ['prior authorization required','PA required','preauthorization'],
    'PA_REMOVED':           ['prior authorization no longer','PA removed','authorization waived'],
    'FEE_DECREASE':         ['reduced','decrease','lower payment','conversion factor'],
    'FEE_INCREASE':         ['increased','higher payment','additional payment'],
}


def classify_change_type(text):
    text_lower = text.lower()
    for change_type, keywords in CHANGE_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return change_type
    return 'POLICY_UPDATE'


def extract_codes(text, valid_cpts):
    cpt_candidates = CPT_PATTERN.findall(text)
    icd_candidates = ICD_PATTERN.findall(text)
    valid_cpts_found = [c for c in cpt_candidates if c in valid_cpts]
    icd_filtered     = [c for c in icd_candidates if len(c) >= 3 and c[0].isalpha()]
    return list(set(valid_cpts_found)), list(set(icd_filtered[:20]))


def parse_policy_document(doc_id, title, text):
    cpts = load_code_lists()
    cpt_codes, icd_codes = extract_codes(text, cpts)
    change_type    = classify_change_type(text)
    dates          = DATE_PATTERN.findall(text)
    effective_date = dates[0] if dates else 'See document'

    db = get_db()
    db.policy_changes.update_one(
        {'_id': doc_id},
        {'$set': {
            'affected_cpt_codes':  cpt_codes,
            'affected_icd10_codes': icd_codes,
            'change_type':         change_type,
            'effective_date':      effective_date,
        }}
    )

    embed_and_store(doc_id, title, text)
    print(f'[PARSER] {doc_id}: {change_type} | CPTs:{cpt_codes} | ICDs:{icd_codes[:3]}')

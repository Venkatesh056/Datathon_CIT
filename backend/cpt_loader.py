"""
cpt_loader.py
Load CPT/HCPCS-style code reference data from dataset/CPT_codes.xlsx into MongoDB.
"""

import os
import pandas as pd
from pymongo import UpdateOne
from db import get_db

DEFAULT_CPT_XLSX = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    '..',
    'dataset',
    'CPT_codes.xlsx',
)


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lower().replace(' ', '_') for c in out.columns]
    return out


def _pick_code_column(columns: list[str]) -> str:
    preferred = ['code', 'cpt_code', 'cpt', 'hcpcs_code', 'procedure_code', 'cpt_hcpcs_code']
    for c in preferred:
        if c in columns:
            return c
    for c in columns:
        if 'code' in c and 'category' not in c:
            return c
    return columns[0]


def _pick_description_column(columns: list[str]) -> str:
    preferred = ['description', 'long_description', 'short_description', 'title', 'procedure_name']
    for c in preferred:
        if c in columns:
            return c
    return ''


def load_cpt_codes(file_path: str | None = None) -> dict:
    path = file_path or DEFAULT_CPT_XLSX
    if not os.path.exists(path):
        return {'ok': False, 'error': f'File not found: {path}', 'inserted_or_updated': 0}

    try:
        df = pd.read_excel(path, sheet_name=0)
    except Exception as e:
        return {'ok': False, 'error': f'Failed to read Excel: {e}', 'inserted_or_updated': 0}

    if df.empty:
        return {'ok': True, 'error': '', 'inserted_or_updated': 0, 'rows_read': 0}

    df = _normalize_columns(df).fillna('')
    code_col = _pick_code_column(df.columns.tolist())
    desc_col = _pick_description_column(df.columns.tolist())

    db = get_db()
    ops = []

    for _, row in df.iterrows():
        code = str(row.get(code_col, '')).strip().upper()
        if not code:
            continue

        payload = {k: ('' if pd.isna(v) else str(v).strip()) for k, v in row.to_dict().items()}
        payload['_id'] = code
        payload['code'] = code
        payload['description'] = str(row.get(desc_col, '')).strip() if desc_col else payload.get('description', '')

        ops.append(UpdateOne({'_id': code}, {'$set': payload}, upsert=True))

    if ops:
        db.cpt_codes.bulk_write(ops)

    return {
        'ok': True,
        'error': '',
        'inserted_or_updated': len(ops),
        'rows_read': int(len(df)),
        'code_column': code_col,
        'description_column': desc_col,
        'file_path': os.path.abspath(path),
    }

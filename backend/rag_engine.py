"""
RAG Engine for Healthcare Regulatory Intelligence Chatbot
Embeddings : Gemini text-embedding-004  (or sentence-transformers fallback)
LLM        : Gemini 1.5-flash            (or Groq llama fallback)
Vector DB  : FAISS  —  persisted to database/faiss_index.bin
Dataset    : dataset/policies.csv  (columns: source_organization, last_updated, …)
"""
import os, pickle
import re
import numpy as np
import pandas as pd
import faiss
from dotenv import load_dotenv
from db import get_db

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
GROQ_API_KEY   = os.getenv('GROQ_API_KEY', '')

CSV_PATH      = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             '..', 'dataset', 'policies.csv')
FAISS_BIN     = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             '..', 'database', 'faiss_index.bin')
FAISS_META    = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             '..', 'database', 'faiss_index_meta.pkl')

# ── Backend selection ─────────────────────────────────────────────────────────
USE_GEMINI = bool(GEMINI_API_KEY)

if USE_GEMINI:
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_API_KEY)
    print('[RAG-CHATBOT] Using Gemini (text-embedding-004 + gemini-1.5-flash)')
else:
    from sentence_transformers import SentenceTransformer
    _st_model = SentenceTransformer('all-MiniLM-L6-v2')
    from groq import Groq
    _groq     = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
    print('[RAG-CHATBOT] Using sentence-transformers + Groq fallback')

_st_model_fallback = None
_groq_fallback = None


def _get_st_fallback():
    global _st_model_fallback
    if _st_model_fallback is None:
        from sentence_transformers import SentenceTransformer
        _st_model_fallback = SentenceTransformer('all-MiniLM-L6-v2')
        print('[RAG-CHATBOT] Local embedding fallback ready (all-MiniLM-L6-v2)')
    return _st_model_fallback


def _get_groq_fallback():
    global _groq_fallback
    if _groq_fallback is None and GROQ_API_KEY:
        from groq import Groq
        _groq_fallback = Groq(api_key=GROQ_API_KEY)
    return _groq_fallback


# ── Embedding helpers ─────────────────────────────────────────────────────────
def _embed_gemini(texts: list[str]) -> np.ndarray:
    vecs = []
    model_names = ['models/text-embedding-004', 'models/embedding-001']
    last_err = None
    for model_name in model_names:
        try:
            vecs = []
            for t in texts:
                r = genai.embed_content(model=model_name, content=t)
                vecs.append(r['embedding'])
            return np.array(vecs, dtype='float32')
        except Exception as e:
            last_err = e
    raise RuntimeError(f'Gemini embedding unavailable: {last_err}')


def _embed_st(texts: list[str]) -> np.ndarray:
    return _st_model.encode(texts, convert_to_numpy=True).astype('float32')


def embed(texts: list[str]) -> np.ndarray:
    if USE_GEMINI:
        try:
            return _embed_gemini(texts)
        except Exception as e:
            print(f'[RAG-CHATBOT] Gemini embedding failed, using local fallback: {e}')
            return _get_st_fallback().encode(texts, convert_to_numpy=True).astype('float32')
    return _embed_st(texts)


def embed_one(text: str) -> np.ndarray:
    return embed([text])


# ── LLM helpers ───────────────────────────────────────────────────────────────
def _llm_gemini(prompt: str) -> str:
    model_names = ['gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-2.0-flash']
    last_err = None
    for name in model_names:
        try:
            model = genai.GenerativeModel(name)
            resp = model.generate_content(prompt)
            return getattr(resp, 'text', '') or str(resp)
        except Exception as e:
            last_err = e
    raise RuntimeError(f'Gemini generation unavailable: {last_err}')


def _llm_groq(prompt: str) -> str:
    groq_client = _groq if '_groq' in globals() else _get_groq_fallback()
    if groq_client is None:
        raise RuntimeError('Groq fallback is not configured')
    resp = groq_client.chat.completions.create(
        model='llama-3.1-8b-instant',
        messages=[{'role': 'user', 'content': prompt}],
        max_tokens=1024,
    )
    return resp.choices[0].message.content


def llm(prompt: str) -> str:
    if USE_GEMINI:
        try:
            return _llm_gemini(prompt)
        except Exception as e:
            print(f'[RAG-CHATBOT] Gemini generation failed, trying Groq: {e}')
            try:
                return _llm_groq(prompt)
            except Exception:
                return 'Model generation is temporarily unavailable. Showing the most relevant policy details from database and live sources.'
    try:
        return _llm_groq(prompt)
    except Exception:
        return 'Model generation is temporarily unavailable. Showing the most relevant policy details from database and live sources.'


def infer_code_type(code: str) -> str:
    c = str(code).strip().upper()
    if c.startswith('CPT'):
        return 'CPT'
    if c.startswith('ICD') or c.startswith('IDC'):
        return 'ICD'
    return 'OTHER'


CODE_IN_QUESTION = re.compile(r'\b(?:CPT|ICD|IDC)?\s*([A-Z]?\d{4,5}[A-Z]?)\b', re.IGNORECASE)


# ── Policy RAG ────────────────────────────────────────────────────────────────
class PolicyRAG:
    def __init__(self):
        self.df: pd.DataFrame | None = None
        self.index: faiss.Index | None = None
        self._raw_vecs: np.ndarray | None = None
        self.ready = False

    # ── Initialise (load or rebuild FAISS index) ──────────────────────────────
    def initialize(self):
        self.df = pd.read_csv(CSV_PATH).fillna('')

        # Normalise column: support both old name and new name
        if 'source_organization' not in self.df.columns and 'source_website' in self.df.columns:
            self.df.rename(columns={'source_website': 'source_organization'}, inplace=True)
        if 'last_updated' not in self.df.columns:
            self.df['last_updated'] = self.df.get('effective_date', '')
        if 'code_type' not in self.df.columns:
            self.df['code_type'] = self.df['code'].apply(infer_code_type)
        if 'purpose' not in self.df.columns:
            self.df['purpose'] = self.df.get('category', '')

        csv_mtime = os.path.getmtime(CSV_PATH)

        # Try loading persisted index (only if CSV hasn't changed)
        if os.path.exists(FAISS_BIN) and os.path.exists(FAISS_META):
            try:
                with open(FAISS_META, 'rb') as f:
                    meta = pickle.load(f)
                if meta.get('csv_mtime') == csv_mtime and meta.get('nrows') == len(self.df):
                    self.index     = faiss.read_index(FAISS_BIN)
                    self._raw_vecs = meta['vecs']
                    self.ready     = True
                    print(f'[RAG-CHATBOT] Loaded FAISS index from disk ({len(self.df)} policies)')
                    return
            except Exception:
                pass

        # Build fresh index
        texts = (
            self.df['code'] + ' ' +
            self.df['title'] + ' ' +
            self.df['description'] + ' ' +
            self.df['department'] + ' ' +
            self.df['source_organization']
        ).tolist()

        print(f'[RAG-CHATBOT] Embedding {len(texts)} policies…')
        vecs = embed(texts)
        faiss.normalize_L2(vecs)
        self._raw_vecs = vecs

        dim        = vecs.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(vecs)

        # Persist to disk
        os.makedirs(os.path.dirname(FAISS_BIN), exist_ok=True)
        faiss.write_index(self.index, FAISS_BIN)
        with open(FAISS_META, 'wb') as f:
            pickle.dump({'csv_mtime': csv_mtime, 'nrows': len(self.df), 'vecs': vecs}, f)

        self.ready = True
        print(f'[RAG-CHATBOT] FAISS index built and saved  ({len(texts)} vectors, dim={dim})')

    def _extract_query_code(self, question: str) -> str:
        m = CODE_IN_QUESTION.search(str(question or ''))
        if not m:
            return ''
        return m.group(1).upper().strip()

    def _source_to_payer_variants(self, source: str) -> list[str]:
        s = str(source or '').strip()
        if not s or s == 'All':
            return []
        try:
            from scanner import get_source_variants
            return get_source_variants(s)
        except Exception:
            return [s]

    def _refresh_company_sites(self, source: str) -> list[str]:
        """Check payer portals for hash changes; ingest updates into Mongo on change."""
        try:
            from scanner import get_page_hash, extract_and_store, resolve_targets
        except Exception:
            return []

        db = get_db()
        targets = resolve_targets(source)

        updates = []
        for t in targets:
            try:
                new_hash = get_page_hash(t['url'])
                if not new_hash:
                    continue

                doc = db.page_hashes.find_one({'_id': t['url']})
                if doc is None:
                    db.page_hashes.replace_one(
                        {'_id': t['url']},
                        {'_id': t['url'], 'hash': new_hash, 'updated_at': pd.Timestamp.now().isoformat()},
                        upsert=True,
                    )
                    continue

                if doc.get('hash') != new_hash:
                    db.page_hashes.update_one(
                        {'_id': t['url']},
                        {'$set': {'hash': new_hash, 'updated_at': pd.Timestamp.now().isoformat()}},
                    )
                    new_doc_ids = extract_and_store(t)
                    if new_doc_ids:
                        updates.append(f"{t.get('payer', t.get('name', 'source'))}: {len(new_doc_ids)} update(s) ingested")
            except Exception:
                continue

        return updates

    def _query_mongo_policy_changes(self, source: str, code: str, code_type: str, purpose: str) -> list[dict]:
        db = get_db()
        q = {}

        payer_variants = self._source_to_payer_variants(source)
        if payer_variants:
            q['payer'] = {'$in': payer_variants}

        if purpose and purpose != 'All':
            q['change_type'] = purpose

        if code and code != 'All':
            code_clean = str(code).replace(' ', '').upper()
            q['$or'] = [
                {'affected_cpt_codes': {'$in': [code_clean, code_clean.replace('CPT', '')]}},
                {'affected_icd10_codes': {'$in': [code_clean]}},
                {'title': {'$regex': re.escape(code_clean), '$options': 'i'}},
            ]
        elif code_type == 'CPT':
            q['affected_cpt_codes.0'] = {'$exists': True}
        elif code_type == 'ICD':
            q['affected_icd10_codes.0'] = {'$exists': True}

        docs = list(db.policy_changes.find(q).sort('detected_at', -1).limit(5))
        normalized = []
        for d in docs:
            code_out = ''
            if d.get('affected_cpt_codes'):
                code_out = f"CPT{d['affected_cpt_codes'][0]}"
            elif d.get('affected_icd10_codes'):
                code_out = d['affected_icd10_codes'][0]

            normalized.append({
                'code': code_out or str(d.get('_id', '')),
                'title': str(d.get('title', 'Policy update')),
                'department': 'Multiple',
                'source_organization': str(d.get('payer', d.get('source', 'Unknown'))),
                'effective_date': str(d.get('effective_date', '')),
                'last_updated': str(d.get('detected_at', '')),
                'description': str(d.get('raw_text', ''))[:1200],
                'category': str(d.get('change_type', 'policy_update')).lower(),
                'code_type': 'CPT' if d.get('affected_cpt_codes') else ('ICD' if d.get('affected_icd10_codes') else 'OTHER'),
                'purpose': str(d.get('change_type', 'policy_update')),
                'from_mongo': True,
            })
        return normalized

    def _query_cpt_reference(self, code: str) -> dict | None:
        if not code or code == 'All':
            return None
        db = get_db()
        code_clean = str(code).replace(' ', '').upper()
        cands = [code_clean, code_clean.replace('CPT', '')]
        doc = db.cpt_codes.find_one({'_id': {'$in': cands}})
        if not doc:
            return None
        return {
            'code': str(doc.get('code', doc.get('_id', code_clean))),
            'title': str(doc.get('description', 'CPT reference information')),
            'department': 'Reference',
            'source_organization': 'CPT Reference Database',
            'effective_date': '',
            'last_updated': '',
            'description': str(doc),
            'category': 'reference',
            'code_type': 'CPT' if str(doc.get('code', doc.get('_id', '')).upper()).startswith('CPT') or str(doc.get('_id', '')).isdigit() else 'OTHER',
            'purpose': 'reference_lookup',
            'from_mongo': True,
        }

    # ── Filter options ────────────────────────────────────────────────────────
    def get_filters(self) -> dict:
        if not self.ready:
            self.initialize()
        db = get_db()
        mongo_sources = [s for s in db.policy_changes.distinct('payer') if s]
        mongo_codes = [c for c in db.cpt_codes.distinct('_id') if c]
        mongo_purposes = [p for p in db.policy_changes.distinct('change_type') if p]
        codes = sorted(set(self.df['code'].unique().tolist()) | set(mongo_codes))
        sources = sorted(set(self.df['source_organization'].unique().tolist()) | set(mongo_sources))
        purposes = sorted(set(self.df['purpose'].unique().tolist()) | set(mongo_purposes))
        return {
            'sources':     sources,
            'codes':       codes,
            'departments': sorted(self.df['department'].unique().tolist()),
            'categories':  sorted(self.df['category'].unique().tolist()),
            'code_types':  sorted(self.df['code_type'].unique().tolist()),
            'purposes':    purposes,
        }

    # ── Main query ────────────────────────────────────────────────────────────
    def query(
        self,
        question:   str,
        source:     str = 'All',
        code:       str = 'All',
        department: str = 'All',
        code_type:  str = 'All',
        purpose:    str = 'All',
        top_k:      int = 3,
        check_live_updates: bool = True,
    ) -> dict:
        if not self.ready:
            self.initialize()

        query_code = code if code != 'All' else self._extract_query_code(question)
        live_updates = self._refresh_company_sites(source) if check_live_updates else []

        # 1. Structured filter
        filtered = self.df.copy()
        if source     and source     != 'All':
            filtered = filtered[filtered['source_organization'] == source]
        if code       and code       != 'All':
            filtered = filtered[filtered['code'] == code]
        if department and department != 'All':
            filtered = filtered[filtered['department'] == department]
        if code_type  and code_type  != 'All':
            filtered = filtered[filtered['code_type'] == code_type]
        if purpose    and purpose    != 'All':
            filtered = filtered[filtered['purpose'] == purpose]

        mongo_policies = self._query_mongo_policy_changes(source, query_code, code_type, purpose)
        cpt_reference = self._query_cpt_reference(query_code)

        # 2. Semantic search within the filtered subset
        top_rows = []
        if not filtered.empty:
            q_vec = embed_one(question)
            faiss.normalize_L2(q_vec)

            filtered_idx = filtered.index.tolist()
            sub_vecs     = self._raw_vecs[filtered_idx].copy()
            faiss.normalize_L2(sub_vecs)

            sub_idx = faiss.IndexFlatIP(sub_vecs.shape[1])
            sub_idx.add(sub_vecs)

            k       = min(top_k, len(filtered_idx))
            _, I    = sub_idx.search(q_vec, k)
            top_rows = [self.df.iloc[filtered_idx[i]] for i in I[0] if i < len(filtered_idx)]

        if not top_rows and not mongo_policies and not cpt_reference:
            return {
                'answer': 'No policies match the selected filters. Try removing one or more filters.',
                'policies': [],
                'live_updates': live_updates,
            }

        # 3. Context string
        context_parts = []
        for r in top_rows:
            context_parts.append(
                f"Code: {r['code']}\n"
                f"Title: {r['title']}\n"
                f"Department: {r['department']}\n"
                f"Source / Payer: {r['source_organization']}\n"
                f"Category: {r['category']}\n"
                f"Effective Date: {r['effective_date']}\n"
                f"Last Updated: {r['last_updated']}\n"
                f"Description: {r['description']}"
            )

        for p in mongo_policies:
            context_parts.append(
                f"Code: {p['code']}\n"
                f"Title: {p['title']}\n"
                f"Department: {p['department']}\n"
                f"Source / Payer: {p['source_organization']}\n"
                f"Category: {p['category']}\n"
                f"Effective Date: {p['effective_date']}\n"
                f"Last Updated: {p['last_updated']}\n"
                f"Description: {p['description']}"
            )

        if cpt_reference:
            context_parts.append(
                f"Code: {cpt_reference['code']}\n"
                f"Title: {cpt_reference['title']}\n"
                f"Source / Payer: {cpt_reference['source_organization']}\n"
                f"Description: {cpt_reference['description']}"
            )
        context = '\n\n---\n\n'.join(context_parts)

        # 4. LLM prompt
        prompt = f"""You are a healthcare revenue cycle and compliance expert helping hospital billing teams understand regulatory policy updates.

RELEVANT POLICY DOCUMENTS:
{context}

QUESTION: {question}

Provide a clear, structured answer in this format:

**Direct Answer:**
<one to two sentence direct answer>

**Clinical Impact:**
<how this affects clinical workflows and the department>

**Billing Team Actions:**
<specific steps billing or coding staff should take>

**Claim Denial Risk:**
<high / medium / low — and brief reason>

Keep the answer professional, practical, and concise. Reference specific policy codes and dates when relevant."""

        answer = llm(prompt)

        if live_updates:
            update_note = ' | '.join(live_updates)
            answer = (
                "**Live Update Check:**\n"
                f"Detected payer-site changes and synced MongoDB: {update_note}\n\n"
                + answer
            )

        policy_rows = [
            {
                'code':                str(r['code']),
                'title':               str(r['title']),
                'department':          str(r['department']),
                'source_organization': str(r['source_organization']),
                'effective_date':      str(r['effective_date']),
                'last_updated':        str(r['last_updated']),
                'description':         str(r['description']),
                'category':            str(r['category']),
                'code_type':           str(r['code_type']),
                'purpose':             str(r['purpose']),
            }
            for r in top_rows
        ]

        combined = policy_rows + mongo_policies
        if cpt_reference:
            combined.append(cpt_reference)

        return {
            'answer': answer,
            'policies': combined[:8],
            'live_updates': live_updates,
        }

    # ── Explain single policy ─────────────────────────────────────────────────
    def explain_policy(self, code: str) -> dict:
        if not self.ready:
            self.initialize()

        row = self.df[self.df['code'] == code]
        if row.empty:
            return {'error': f'Policy {code} not found.'}

        r = row.iloc[0]
        prompt = f"""You are a healthcare regulatory compliance expert.

Provide a detailed explanation of the following policy update for a hospital billing department:

Code: {r['code']}
Title: {r['title']}
Source / Payer: {r['source_organization']}
Department: {r['department']}
Category: {r['category']}
Effective Date: {r['effective_date']}
Last Updated: {r['last_updated']}
Description: {r['description']}

Structure your explanation as:

**Policy Summary:**
<2-3 sentence clear summary>

**Why This Policy Changed:**
<regulatory or clinical reasoning>

**Affected Claims:**
<types of claims, CPT codes, patient populations>

**Reimbursement Impact:**
<financial impact — rate change, denial risk, revenue at risk>

**Recommended Hospital Action:**
<step-by-step action checklist for billing and clinical staff>

**Compliance Deadline:**
<urgency and deadline based on effective date>"""

        return {
            'code':                str(r['code']),
            'title':               str(r['title']),
            'department':          str(r['department']),
            'source_organization': str(r['source_organization']),
            'effective_date':      str(r['effective_date']),
            'last_updated':        str(r['last_updated']),
            'category':            str(r['category']),
            'code_type':           str(r['code_type']),
            'purpose':             str(r['purpose']),
            'description':         str(r['description']),
            'explanation':         llm(prompt),
        }


# ── Singleton ─────────────────────────────────────────────────────────────────
rag_chatbot = PolicyRAG()

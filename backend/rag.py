import chromadb
from sentence_transformers import SentenceTransformer
import uuid
from db import get_db

# Load model ONCE at startup — downloads ~80MB on first run, cached after
print('[RAG] Loading embedding model (one-time ~80MB download)...')
EMBED_MODEL = SentenceTransformer('all-MiniLM-L6-v2')
print('[RAG] Model ready.')

# Initialize ChromaDB — fully local, no cloud needed
CHROMA_CLIENT = chromadb.PersistentClient(path='./chroma_db')
COLLECTION = CHROMA_CLIENT.get_or_create_collection(
    name='policy_chunks',
    metadata={'hnsw:space': 'cosine'}
)


def chunk_text(text, chunk_size=500, overlap=50):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = ' '.join(words[i:i + chunk_size])
        if chunk:
            chunks.append(chunk)
    return chunks


def embed_and_store(doc_id, title, text):
    chunks = chunk_text(text)
    if not chunks:
        return

    embeddings = EMBED_MODEL.encode(chunks).tolist()
    ids        = [f'{doc_id}_chunk_{i}' for i in range(len(chunks))]
    metadatas  = [{'doc_id': doc_id, 'title': title, 'chunk_idx': i} for i in range(len(chunks))]

    COLLECTION.add(documents=chunks, embeddings=embeddings, ids=ids, metadatas=metadatas)

    db = get_db()
    for i, chunk in enumerate(chunks):
        db.policy_chunks.replace_one(
            {'_id': ids[i]},
            {
                '_id':         ids[i],
                'change_id':   doc_id,
                'chunk_text':  chunk,
                'chunk_index': i,
            },
            upsert=True
        )
    print(f'[RAG] Stored {len(chunks)} chunks for {doc_id}')


def retrieve_relevant_chunks(query_text, top_k=3):
    query_embedding = EMBED_MODEL.encode([query_text]).tolist()
    results = COLLECTION.query(query_embeddings=query_embedding, n_results=top_k)
    chunks  = results['documents'][0] if results['documents'] else []
    return '\n\n---\n\n'.join(chunks)

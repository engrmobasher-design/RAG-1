import hashlib
import uuid
from pathlib import Path
from .config import MAX_MB
from .database import connect
from .parsers import extract
from .chunking import chunk_pages
from .embeddings import encode
from .retrieval import collection

def ingest(user_id, filename, content, size=500, overlap=100):
    filename = Path(filename).name[:255]
    if Path(filename).suffix.lower() not in ('.pdf', '.docx', '.txt'):
        raise ValueError('Unsupported file type.')
    if not content or len(content) > MAX_MB * 1024 * 1024:
        raise ValueError(f'File must be nonempty and at most {MAX_MB} MB.')
    digest = hashlib.sha256(content).hexdigest()
    with connect() as db:
        existing = db.execute('SELECT id FROM documents WHERE user_id=? AND sha256=?', (user_id, digest)).fetchone()
    if existing:
        return 'Duplicate document skipped.'
    try:
        pages = extract(filename, content)
        chunks = chunk_pages(pages, size, overlap)
    except Exception as exc:
        raise ValueError(f'Unable to read {filename}: {exc}') from exc
    if not chunks:
        raise ValueError('No extractable text found. Scanned PDFs require OCR.')
    doc_id = str(uuid.uuid4())
    with connect() as db:
        db.execute('INSERT INTO documents(id,user_id,filename,sha256,status) VALUES(?,?,?,?,?)',
                   (doc_id, user_id, filename, digest, 'processing'))
    col = collection()
    try:
        for start in range(0, len(chunks), 32):
            batch = chunks[start:start + 32]
            ids = [f'{doc_id}:{c["chunk_index"]}' for c in batch]
            texts = [c['text'] for c in batch]
            metas = [{'user_id': user_id, 'document_id': doc_id, 'filename': filename,
                      'page_number': c['page_number'], 'chunk_index': c['chunk_index']} for c in batch]
            col.add(ids=ids, documents=texts, embeddings=encode(texts), metadatas=metas)
        with connect() as db:
            db.execute('UPDATE documents SET status=?, chunk_count=? WHERE id=? AND user_id=?',
                       ('ready', len(chunks), doc_id, user_id))
    except Exception:
        col.delete(where={'document_id': doc_id})
        with connect() as db:
            db.execute('UPDATE documents SET status=? WHERE id=? AND user_id=?', ('failed', doc_id, user_id))
        raise
    return f'Processed {filename}: {len(chunks)} chunks.'

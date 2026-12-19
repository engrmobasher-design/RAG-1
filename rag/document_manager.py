from .database import connect
from .retrieval import collection

def list_documents(user_id):
    with connect() as db:
        return [dict(r) for r in db.execute('SELECT * FROM documents WHERE user_id=? ORDER BY uploaded_at DESC', (user_id,))]

def delete_document(user_id, document_id):
    with connect() as db:
        row = db.execute('SELECT id FROM documents WHERE id=? AND user_id=?', (document_id, user_id)).fetchone()
    if not row:
        raise ValueError('Document not found.')
    collection().delete(where={'$and': [{'document_id': document_id}, {'user_id': user_id}]})
    with connect() as db:
        db.execute('DELETE FROM documents WHERE id=? AND user_id=?', (document_id, user_id))

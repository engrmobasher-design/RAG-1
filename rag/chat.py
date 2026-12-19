import json
import uuid
from .database import connect

def create_conversation(user_id, title='New conversation'):
    cid = str(uuid.uuid4())
    with connect() as db:
        db.execute('INSERT INTO conversations(id,user_id,title) VALUES(?,?,?)', (cid, user_id, title))
    return cid

def conversations(user_id):
    with connect() as db:
        return [dict(r) for r in db.execute('SELECT * FROM conversations WHERE user_id=? ORDER BY created_at DESC', (user_id,))]

def messages(user_id, conversation_id):
    with connect() as db:
        rows = db.execute('''SELECT m.* FROM messages m JOIN conversations c ON c.id=m.conversation_id
                             WHERE c.id=? AND c.user_id=? ORDER BY m.created_at, m.rowid''', (conversation_id, user_id))
        return [dict(r) for r in rows]

def save_message(user_id, conversation_id, role, content, sources=None):
    if role not in ('user', 'assistant'):
        raise ValueError('Invalid role.')
    with connect() as db:
        cur = db.execute('''INSERT INTO messages(id,conversation_id,role,content,sources)
            SELECT ?,id,?,?,? FROM conversations WHERE id=? AND user_id=?''',
            (str(uuid.uuid4()), role, content, json.dumps(sources or []), conversation_id, user_id))
        if cur.rowcount != 1:
            raise ValueError('Conversation not found.')
        if role == 'user':
            db.execute('''UPDATE conversations SET title=? WHERE id=? AND user_id=? AND title='New conversation' ''',
                       (content[:65], conversation_id, user_id))

def delete_conversation(user_id, conversation_id):
    with connect() as db:
        db.execute('DELETE FROM conversations WHERE id=? AND user_id=?', (conversation_id, user_id))

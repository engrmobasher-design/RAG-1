import uuid
import bcrypt
from .database import connect

def register(username, password):
    username = username.strip()
    if not 3 <= len(username) <= 50 or not all(c.isalnum() or c in '._-' for c in username):
        raise ValueError('Username must be 3-50 characters: letters, numbers, dots, underscores or hyphens.')
    if len(password) < 12 or len(password.encode()) > 72:
        raise ValueError('Password must be 12+ characters and at most 72 UTF-8 bytes.')
    uid = str(uuid.uuid4())
    try:
        with connect() as db:
            db.execute('INSERT INTO users(id,username,password) VALUES(?,?,?)', (uid, username, bcrypt.hashpw(password.encode(), bcrypt.gensalt())))
    except Exception as e:
        if 'UNIQUE' in str(e):
            raise ValueError('Username already exists.') from e
        raise
    return uid

def login(username, password):
    with connect() as db:
        row = db.execute('SELECT id,username,password FROM users WHERE username=?', (username.strip(),)).fetchone()
    if row and len(password.encode()) <= 72 and bcrypt.checkpw(password.encode(), row['password']):
        return {'id': row['id'], 'username': row['username']}
    return None

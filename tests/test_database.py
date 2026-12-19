"""SQLite integration checks without external AI dependencies."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def test_database_import_and_schema(tmp_path):
    root = Path(__file__).resolve().parents[1]
    code = '''from rag.database import connect, init_db
init_db()
with connect() as db:
    names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
assert {'users','documents','conversations','messages'} <= names
print('SQLite import and schema OK')'''
    env = dict(os.environ, RAG_DATA_DIR=str(tmp_path / 'data'), RAG_CHROMA_DIR=str(tmp_path / 'chroma'))
    run = subprocess.run([sys.executable, '-c', code], cwd=root, env=env, text=True, capture_output=True)
    assert run.returncode == 0, run.stderr
    assert 'SQLite import and schema OK' in run.stdout

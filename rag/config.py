import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv('RAG_DATA_DIR', str(ROOT / 'data')))
CHROMA = Path(os.getenv('RAG_CHROMA_DIR', str(ROOT / 'chroma_db')))
DATA.mkdir(parents=True, exist_ok=True)
CHROMA.mkdir(parents=True, exist_ok=True)
DB = DATA / 'app.db'
MODEL = os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')
EMBED_MODEL = os.getenv('EMBED_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')
MAX_MB = int(os.getenv('MAX_FILE_MB', '15'))
FALLBACK = "I couldn't find this information in your uploaded documents."

def api_key():
    key = os.getenv('GROQ_API_KEY', '')
    if not key:
        try:
            import streamlit as st
            key = st.secrets.get('GROQ_API_KEY', '')
        except Exception:
            pass
    return key

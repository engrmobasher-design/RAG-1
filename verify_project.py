"""Run: python verify_project.py (no Groq API key needed)."""
import ast
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = ['auth','config','database','embeddings','parsers','chunking','ingestion','retrieval','generation','chat','document_manager']
required = [ROOT / 'app.py', ROOT / 'requirements.txt', ROOT / 'rag' / '__init__.py']
required += [ROOT / 'rag' / f'{name}.py' for name in MODULES]
missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
if missing:
    raise SystemExit('Missing files: ' + ', '.join(missing))
for path in [ROOT / 'app.py', *(ROOT / 'rag').glob('*.py')]:
    ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
module = importlib.import_module('rag.database')
assert callable(module.connect) and callable(module.init_db)
print('PASS: all files exist; Python syntax valid; rag.database.connect and init_db import successfully.')

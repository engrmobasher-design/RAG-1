from rag.chunking import chunk_pages
from rag.parsers import extract
from rag.config import FALLBACK
from rag.generation import answer

def test_chunk_overlap():
    chunks = chunk_pages([(1, ' '.join(str(i) for i in range(100)))], 50, 10)
    assert len(chunks) == 3
    assert chunks[0]['text'].split()[-10:] == chunks[1]['text'].split()[:10]

def test_txt():
    assert extract('a.txt', b'hello')[0] == (0, 'hello')

def test_no_context():
    assert answer('anything', []) == FALLBACK

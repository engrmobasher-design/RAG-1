from functools import lru_cache
from sentence_transformers import SentenceTransformer
from .config import EMBED_MODEL

@lru_cache(maxsize=1)
def model():
    return SentenceTransformer(EMBED_MODEL)

def encode(texts):
    if not texts:
        return []
    vectors = model().encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
    return vectors.tolist()

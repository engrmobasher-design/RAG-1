import chromadb
from functools import lru_cache
from .config import CHROMA
from .embeddings import encode

@lru_cache(maxsize=1)
def collection():
    client = chromadb.PersistentClient(path=str(CHROMA))
    return client.get_or_create_collection(name='document_chunks', metadata={'hnsw:space': 'cosine'})

def retrieve(user_id, question, top_k=5, threshold=0.35):
    col = collection()
    result = col.query(query_embeddings=encode([question]), n_results=top_k,
                       where={'user_id': user_id}, include=['documents', 'metadatas', 'distances'])
    output = []
    for text, meta, distance in zip(result['documents'][0], result['metadatas'][0], result['distances'][0]):
        similarity = 1 - distance
        if similarity >= threshold:
            output.append({'text': text, 'metadata': meta, 'similarity': similarity})
    return output

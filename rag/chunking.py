import re

def chunk_pages(pages, size=500, overlap=100):
    if not 50 <= size <= 1500 or not 0 <= overlap < size:
        raise ValueError('Chunk size must be 50-1500 words; overlap must be smaller.')
    result = []
    for page, text in pages:
        # Word-based approximation; preserve page mapping for PDFs.
        words = re.findall(r'\S+', text)
        start = 0
        while start < len(words):
            part = ' '.join(words[start:start + size]).strip()
            if part:
                result.append({'page_number': page, 'text': part, 'chunk_index': len(result) + 1})
            if start + size >= len(words):
                break
            start += size - overlap
    return result

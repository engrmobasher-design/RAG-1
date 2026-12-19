from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from docx import Document

def extract(filename, content):
    suffix = Path(filename).suffix.lower()
    if suffix == '.pdf':
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted:
            raise ValueError('Encrypted PDF files are not supported.')
        return [(i, page.extract_text() or '') for i, page in enumerate(reader.pages, 1)]
    if suffix == '.docx':
        doc = Document(BytesIO(content))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(' | '.join(cell.text for cell in row.cells))
        return [(0, '\n'.join(paragraphs))]
    if suffix == '.txt':
        return [(0, content.decode('utf-8-sig'))]
    raise ValueError('Only PDF, DOCX and TXT files are accepted.')

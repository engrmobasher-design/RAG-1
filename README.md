# Advanced Multi-User RAG Document Chatbot

Streamlit + Python + SQLite + local ChromaDB + local Sentence Transformers + Groq. **No Supabase or hosted database.**

## Features
- Register, log in and log out with bcrypt password hashes.
- Upload multiple PDF, DOCX and TXT documents; per-user SHA-256 duplicate detection.
- PDF page citations, configurable overlapping word chunks, local normalized embeddings and cosine retrieval.
- SQLite conversations and messages, ChromaDB persistent vectors, document and chat deletion.
- Groq answers constrained to retrieved context, with expandable source excerpts.

## Requirements
Python 3.11 recommended. Allow several GB of RAM/disk for PyTorch and the first Sentence Transformers model download. Internet is required for the first embedding model download and Groq calls.

## Local installation
1. Download/extract the project; open a terminal in `document-rag-chatbot`.
2. Create a virtual environment: `python -m venv .venv`.
3. Activate: Linux/macOS `source .venv/bin/activate`; Windows PowerShell `.venv\\Scripts\\Activate.ps1`.
4. Install: `pip install -r requirements.txt`.
5. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and replace the example with your Groq key.
6. Run: `streamlit run app.py`.
7. Register, log in, upload a document, click **Process documents**, and ask a question.

## Configuration
- `GROQ_API_KEY`: in Streamlit secrets or environment variable.
- `GROQ_MODEL`: defaults to `llama-3.3-70b-versatile`; editable in sidebar.
- `EMBED_MODEL`: defaults to `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
- `RAG_DATA_DIR`, `RAG_CHROMA_DIR`: persistent directory paths; default to `./data` and `./chroma_db`.
- `MAX_FILE_MB`: default 15 MB. Chunk size default 500 words, overlap 100 words, similarity 0.35, top 5.

## GitHub upload
Create an empty repository on GitHub. In the project folder run:

    git init
    git add .
    git commit -m "Initial RAG chatbot"
    git branch -M main
    git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
    git push -u origin main

Never commit `.streamlit/secrets.toml`, `data/` or `chroma_db/`. They are ignored.

## Streamlit Community Cloud
1. Connect your GitHub repository at https://share.streamlit.io/.
2. Select branch `main` and entrypoint `app.py`; choose Python 3.11 if available.
3. In advanced settings / Secrets, paste `GROQ_API_KEY = "your-real-key"`.
4. Deploy. The first run downloads the embedding model and may be slow or exceed Community Cloud resource limits.

**Critical:** Streamlit Community Cloud does **not guarantee local filesystem persistence**. SQLite users, chats and document metadata, and ChromaDB vectors may disappear on restart, redeployment, or instance replacement. This is suitable for a demonstration, **not permanent multi-user document storage**. For durable use, deploy on a single VM (e.g. Ubuntu on a VPS) with a mounted persistent disk, set `RAG_DATA_DIR` and `RAG_CHROMA_DIR` to folders on that disk, use HTTPS/reverse proxy, back up both folders together, and restrict disk access to the application process. Do not put database files in GitHub.

## Tests
Run `python -m pytest -q` for fast unit tests. Manual end-to-end checks:
1. Register users A and B. Upload different documents.
2. Verify A cannot see B's document list, chat history or retrieval results.
3. Upload the same file twice as A and verify duplicate detection.
4. Ask a supported and unsupported question; inspect sources and fallback response.
5. Restart Streamlit; verify users, vectors, and conversations persist on a durable local disk.
6. Delete one document and verify its chunks no longer appear in retrieval.
7. Delete a conversation and verify it disappears only for its owner.
8. Try empty, malformed and oversized files.

## Important limitations / hardening
- This is a deployable **starter implementation**, not a security-audited public SaaS. Streamlit session state is not a durable authenticated cookie; add a hardened session/auth gateway, rate limits, CSRF considerations and operational audit logs before public production use.
- SQLite/ChromaDB are local embedded databases: use a single app host and avoid multiple independent replicas writing the same directories. Back up both stores consistently.
- Chroma metadata filtering is enforced by server-side Python code, not by ChromaDB itself as an authorization boundary. Never expose ChromaDB storage or its API directly to end users.
- No OCR for image-only PDFs; DOCX/TXT page numbers are N/A.
- Chunks are **word approximations**, not exact tokenizer tokens. Very long documents may require more sophisticated sentence-aware chunking and reranking.
- Groq receives retrieved document excerpts. Do not upload confidential material unless your data-handling agreement permits this.
- LLM grounding and prompt-injection defenses reduce risk but cannot guarantee zero hallucinations. Check citations for critical decisions.
- Files are parsed in-process. For untrusted public uploads, add malware scanning, resource limits, isolated parsing workers, account quotas and backup/recovery tests.
- The default Groq model is listed in Groq documentation, but access can vary by account. If you get `model_not_found`, inspect your Groq console and change the model field.

## Fixing `ImportError: from .database import connect`
This distribution contains `rag/database.py` with both `connect()` and `init_db()`, and `rag/__init__.py`.
Make sure the GitHub repository **root** contains `app.py` and the **same-level** `rag/` folder. Do not upload an extra enclosing `document-rag-chatbot/` folder beside `app.py`.
Replace **all** previous project files together rather than mixing versions, commit, and reboot Streamlit.
Run `python verify_project.py` to check the file structure and SQLite imports, then `python -m pytest -q` after installing requirements.
If deployment still fails, copy the **final exception line** from Manage app > Logs; the traceback alone is insufficient to identify the missing symbol.

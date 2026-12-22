# AI Document Assistant

A local-first Streamlit application for searching PDF, Word, Excel, PowerPoint, text, structured data and Primavera P6 XER documents. It combines local Sentence Transformers embeddings, FAISS cosine-similarity search and BM25 keyword retrieval, then sends only selected evidence excerpts to the Groq chat-completions API.

> **Privacy:** Original files, embeddings and metadata are stored locally in `data/`. Retrieved excerpts and the user's question are sent to Groq when an answer is generated. Do not upload confidential material unless your organization's policies permit processing it through Groq.

## Features

- Multi-file upload and per-file extraction errors.
- PDF, TXT, DOCX, XER, XLSX, CSV, PPTX, Markdown, JSON, XML, HTML and LOG support.
- Structured Primavera XER parsing for common PROJECT, PROJWBS, TASK, TASKPRED, TASKRSRC, RSRC, CALENDAR, ACTVTYPE, ACTVCODE, TASKACTV, UDFTYPE and UDFVALUE tables.
- Local `all-MiniLM-L6-v2` embeddings, normalized float32 vectors and FAISS `IndexFlatIP`.
- BM25 keyword matching with identifier-preserving tokenization and exact activity-code boosts.
- Weighted hybrid retrieval with configurable semantic and keyword weighting.
- Source citations, metadata inspection and retrieval score display.
- Persistent local index, metadata and document registry; duplicate SHA-256 detection.
- Individual deletion, index rebuild and confirmed clear-all operation.
- Groq model selection, request timeout/retry handling and strict evidence-only answer instructions.

## Architecture

```text
Uploaded files
    -> format-specific extraction
    -> structured blocks and metadata
    -> paragraph/sentence-aware chunking
    -> local Sentence Transformers embeddings
    -> FAISS IndexFlatIP + JSON metadata

Question
    -> local query embedding -> FAISS semantic scores
    -> BM25 keyword scores + identifier matching
    -> 0-1 normalized weighted hybrid ranking
    -> top-K context with numbered source metadata
    -> Groq chat completion
    -> answer and source excerpts
```

The app does not use an external vector database. FAISS stores vectors in `data/faiss_index/index.faiss`; chunk records and the document registry are JSON files. The embedding model name and dimension are stored with the index to detect incompatible state.

## Supported formats

| Format | Extraction approach |
|---|---|
| PDF | PyMuPDF page text; scanned-only PDFs are reported as requiring OCR |
| TXT, MD, LOG | UTF-8 with fallback decoding |
| DOCX | Paragraphs, headings and tables |
| XER | `%T`, `%F`, `%R`, `%E` records and cross-table activity relationships |
| XLSX | Sheet and row-preserving extraction with Pandas/OpenPyXL |
| CSV | Row-preserving extraction with Pandas |
| PPTX | Slide text and table rows |
| JSON | Parsed and pretty-printed JSON |
| XML | Parsed XML text content |
| HTML | Visible text after removing script/style content |

XER source fields are retained alongside interpreted fields. In particular, `remain_drtn_hr_cnt` and `total_float_hr_cnt` are explicitly labelled as source fields; the application does not silently convert them to days. XER exports vary by P6 version and configuration, so uncommon custom relationships or vendor-specific fields may require extending the parser. Some relationship and UDF representations are preserved as source records when they cannot be confidently resolved.

## Project structure

```text
AI-Document-Assistant/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/
│   └── secrets.toml
└── data/
    ├── uploads/
    ├── faiss_index/
    ├── metadata.json
    └── documents.json
```

The app creates the storage directories and JSON state files automatically. Empty storage directories are included in this project; runtime index files are generated on first indexing.

## Requirements

- Python 3.11
- Internet connection for initial package/model downloads and Groq requests
- Groq API key
- Disk space for the local embedding model, source files and FAISS index

The dependency file uses compatible version ranges and pins Sentence Transformers to 6.3.0. The versions checked for this build include Streamlit 1.69.0, Groq Python SDK 1.7.0 and FAISS CPU 1.16.1; the declared lower bounds match those verified releases. Check the official package pages and your platform's wheel availability before deploying; FAISS wheel availability can vary by operating system and CPU architecture. The configured default Groq model IDs are selectable defaults, not a guarantee that every model is enabled for every account. Confirm current model access in the [Groq supported models documentation](https://console.groq.com/docs/models).

## Installation

### Windows (PowerShell)

```powershell
cd AI-Document-Assistant
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use the appropriate execution-policy setting for your machine or run `.venv\Scripts\python.exe -m pip install -r requirements.txt` directly.

### macOS / Linux

```bash
cd AI-Document-Assistant
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Groq API key setup

1. Create or copy an API key from the Groq Console.
2. Open `.streamlit/secrets.toml`.
3. Replace the template value:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

The app reads Streamlit Secrets first and falls back to the `GROQ_API_KEY` environment variable. Never paste the key into `app.py`, commit it, or share screenshots containing it. The provided `secrets.toml` is a template and is ignored by Git.

## Run the application

From the project directory with the virtual environment active:

```bash
streamlit run app.py
```

Streamlit prints a local URL (normally `http://localhost:8501`). Open it in your browser.

## Using the application

1. Select a Groq model in the sidebar.
2. Upload one or more supported files.
3. Select **Process documents** and wait for extraction and embedding to finish.
4. Review successful and failed file messages in the sidebar.
5. Choose the documents to include in **Search within**.
6. Adjust Top K and semantic weight. Keyword weight is automatically set to `1 - semantic weight`.
7. Ask a question in the chat input. The assistant retrieves evidence, submits only the selected context to Groq, and displays source excerpts below the answer.
8. Delete individual documents from the library or use **Clear all documents** and confirm to remove all stored documents and vectors.

Example questions:

- Summarize the uploaded documents.
- What is the project completion date?
- Which activities have negative float?
- Which activities are delayed?
- What are the contractual payment terms?
- List activities currently in progress.
- What are the major project risks?

## Hybrid search details

The question and each chunk are embedded with the same local Sentence Transformers model. Embeddings are L2-normalized and searched using FAISS inner product, equivalent to cosine similarity for normalized vectors. BM25 scores lexical overlap, while the tokenizer preserves activity IDs, project codes, hyphenated identifiers and numeric terms. Exact identifier matches receive an additional keyword boost.

Both score streams are min-max normalized across the selected document corpus and combined:

```text
hybrid = semantic_weight * normalized_semantic
       + keyword_weight  * normalized_keyword
```

The UI keeps the weights summing to 1.0. The app evaluates the complete selected corpus for ranking, rather than treating absence from a truncated retrieval shortlist as proof of zero relevance. This is a straightforward local implementation; for very large collections, use an inverted index / sparse retrieval engine and approximate FAISS index to reduce query cost.

## FAISS persistence and recovery

- `data/faiss_index/index.faiss`: native FAISS serialization.
- `data/faiss_index/index_config.json`: embedding model identifier and vector dimension.
- `data/metadata.json`: chunk metadata in the same order as FAISS vector positions.
- `data/documents.json`: document registry and SHA-256 hashes.
- `data/uploads/`: original uploaded files.

The loader checks the model identifier, vector dimension and vector/metadata count. If the index is missing or inconsistent, the application can rebuild it from persisted chunk text. FAISS is loaded using its native reader; no pickle deserialization is used. Deletion filters metadata and rebuilds the index to keep vector positions aligned.

## Primavera P6 XER notes

The parser reads the standard tab-delimited XER markers `%T` (table), `%F` (field names), `%R` (record) and `%E` (end). It resolves common project, WBS, activity, predecessor/successor, resource assignment and calendar references when matching keys are present. Raw table fields are also retained in searchable records. Durations and float values retain their source field names and raw values; no assumption is made that the source units are days. XER schema variations, custom UDF link keys, calendar exceptions and complex activity-code hierarchies may not all be semantically resolved. Validate critical schedule calculations against Primavera P6 itself.

For aggregate schedule questions (for example, “how many activities have negative float?”), the assistant can only calculate reliably when the relevant records are present in the retrieved evidence. This version does not expose a separate full-project SQL analytics layer; do not treat a retrieved subset as a guaranteed exhaustive schedule report.

## Troubleshooting

- **Missing/invalid API key:** verify `.streamlit/secrets.toml` syntax and the key value; restart Streamlit after changing secrets.
- **Model unavailable:** choose another model listed in your Groq account and confirm current availability in Groq documentation.
- **Rate limit:** wait and retry, or use a model with suitable account limits.
- **Groq connection/timeout:** check internet access and retry.
- **Embedding download failure:** verify Hugging Face/model-host access and available disk space; the first model load requires a download.
- **FAISS import/install failure:** verify Python 3.11 and that a compatible `faiss-cpu` wheel exists for your operating system and architecture.
- **Encrypted PDF:** remove its password protection before upload; the app does not request PDF passwords.
- **Scanned PDF:** OCR is not included. Run OCR externally and upload a searchable PDF or text export.
- **No extracted text:** verify the file is not empty, corrupted or image-only.
- **Index mismatch:** restart the app; if metadata or the index was manually edited, remove the generated index files and rebuild from the retained chunk metadata, or reprocess documents if metadata itself is damaged.
- **Large documents:** the default per-file limit is 50 MB. Increase `MAX_FILE_MB` only after considering memory and processing time.

## Deployment

For local use, keep the project directory on a disk with adequate free space and back up `data/` securely. For Streamlit Community Cloud or another cloud host, attach a persistent volume and point the data paths to that volume; ephemeral container storage can be lost on restart/redeploy. Keep secrets in the hosting platform's secret manager rather than in source control.

This project is designed for **single-user local deployment**. A multi-user deployment needs authentication, per-user or per-tenant storage isolation, authorization checks on every document operation, quotas, secure upload handling, concurrency-safe index updates and a policy for data retention. A shared local FAISS index without isolation is not appropriate for untrusted multi-user access.

## Security and privacy

- API credentials are read from Streamlit Secrets or an environment variable.
- Uploaded filenames are sanitized and stored under generated document IDs.
- File extensions and upload size are validated.
- The app does not execute uploaded code and does not deserialize pickle files.
- Document excerpts are explicitly treated as untrusted data in the RAG prompt; embedded instructions must not override the system prompt. Prompt injection cannot be eliminated completely, so review outputs for high-impact decisions.
- Retrieved excerpts and the question are transmitted to Groq for answer generation. The original file collection and embeddings remain local unless the user separately shares them.
- Do not expose the app publicly without authentication, network controls and storage isolation.

## Known limitations

- OCR is not included; scanned PDFs require OCR before upload.
- Only DOCX is supported for Word; legacy DOC is not supported.
- Excel is extracted by row; complex formulas, charts, pivot tables and formatting are not interpreted as spreadsheet semantics.
- PPTX extraction reads text and tables, not embedded images or speaker notes.
- XER field naming and relationship conventions can vary across Primavera versions and exports. The parser preserves source fields but cannot guarantee complete interpretation of every custom field or calendar rule.
- Aggregate schedule analysis is bounded by the evidence provided to the language model; this implementation does not guarantee exhaustive calculations over every project activity.
- Retrieval quality depends on source text quality, chunk boundaries, selected documents and Top K.
- Groq model availability, rate limits and context limits depend on the user's account and can change over time.
- The local BM25 implementation scans the selected corpus at query time and is intended for small-to-medium local collections.

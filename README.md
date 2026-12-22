# AQUILUME — Knowledge Intelligence Studio

**Working product name:** AQUILUME  
**Positioning:** Ask across your files. Get answers with evidence.

AQUILUME is a multi-format document RAG demonstration application. Users upload business documents, build a session knowledge index, ask natural-language questions across documents, and inspect the retrieved evidence with source and location references.

> This is a presales/demo prototype, not a production enterprise knowledge platform. The name is a working brand candidate, not a trademark or domain clearance.


## Copyright and licence

**Copyright (c) 2026 Subrata Roy. All rights reserved.** This repository is
proprietary and source-available for review only. It is not open source. No
permission to use, copy, modify, redistribute, host, sell, commercialise, or
rebrand the project is granted without a separate written agreement. See
[`LICENSE`](LICENSE), [`COPYRIGHT.md`](COPYRIGHT.md), and
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

The repository is intended to remain private. The product name AQUILUME is a
provisional working name, not a cleared or registered trademark. See
[`TRADEMARKS.md`](TRADEMARKS.md) before external or commercial use.

## What is included

- Multi-file upload and parsing for text-based PDF, DOCX, legacy DOC (optional `antiword`), XLSX, XLSM, XLS, CSV, TXT, LOG, Markdown, JSON and selected text configuration formats.
- Location-aware extraction: PDF page, Word paragraph/table, Excel sheet and row range, CSV row range, and text/log line range.
- Chunking with overlap and source metadata.
- Local hybrid retrieval using BM25 + TF-IDF without a model API key.
- Optional dense semantic embeddings using Gemini (`gemini-embedding-001`) or OpenAI (`text-embedding-3-small`) APIs.
- Optional grounded answer generation using Gemini or the OpenAI Responses API.
- Source-aware prompts, citations such as `[S1]`, retrieved-passage inspection and Markdown answer export.
- Voice questions: record a microphone question, transcribe it with Gemini audio understanding, review/edit the transcript, then send it through the same RAG pipeline.
- Spoken answers: read generated answers aloud using the browser's built-in speech synthesis, with language selection and stop controls.
- In-memory, session-scoped workspaces; uploads are not persisted to a permanent document store by this application.
- Synthetic frozen-food sample pack with PDF, Word, Excel, CSV, LOG and TXT files.
- Streamlit Community Cloud and Docker deployment scaffolding.

## Online demonstration

See [DEPLOYMENT.md](DEPLOYMENT.md) for instructions to deploy from this private GitHub repository to a public Streamlit Community Cloud URL without making the source repository public. Configure an `APP_ACCESS_CODE` and a server-side Gemini or OpenAI API key in Streamlit Secrets for a controlled customer demo.

## Quick start on macOS

Python 3.11+ is required; Python 3.12 is recommended. If your Mac currently has only Python 3.9, install a newer version first. With Homebrew:

```bash
brew install python@3.12
```

Then:

```bash
cd AQUILUME_RAG_Studio
chmod +x run_mac.command
./run_mac.command
```

The launcher creates `.venv`, installs dependencies and starts Streamlit. Open `http://localhost:8501`.

Alternatively, install manually:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Windows

Install Python 3.11+, then run `run_windows.bat`.

## First demo: synthetic multi-format knowledge pack

1. Open the **Knowledge Workspace** tab.
2. Select **Load sample knowledge pack**.
3. Keep **Local hybrid search** for a no-key retrieval demonstration, or select a semantic embedding provider after configuring its API key.
4. Click **Build / Rebuild Knowledge Index**.
5. Open **AI Search** or the Dashboard's Document Intelligence panel and ask a question by typing or using **Ask by voice**. Voice questions require the configured Gemini API key; the recognised transcript can be edited before submission.

   - Which batch is associated with the freezer warning, and what happened to current and vibration?
   - What does the operations handbook say the software should do when a pasteurisation parameter deviates?
   - Which asset is listed for the hardening process, and which batch is currently at that stage?
   - What is the recorded quantity for batch B-2402, and why was it held for review?
   - Compare the freezer event log with the maintenance response SOP. What action is recommended, and what should not be automated?

6. Use **Listen to answer** to hear the response in a browser-supported voice, then expand **Retrieved evidence** to inspect the files and locations.
tions behind the answer.

All names, assets, readings, process limits, events and batch records in the sample pack are fictional demonstration data. They are not operating specifications or actual customer records.

## Upload your own files

1. Go to **Knowledge Workspace**.
2. Select one or more files in the uploader.
3. Click **Add uploaded files**.
4. Choose the retrieval mode in the sidebar.
5. Click **Build / Rebuild Knowledge Index**.
6. Ask a natural-language question in **Ask & Explore**.

Demo limits: 25 MB per file, 80 MB total workspace, and 30 files per session. Streamlit's project uploader is configured for a 50 MB maximum per upload; the application imposes its own lower demo limits.

### Format notes

| Format | Support |
|---|---|
| PDF | Text extraction with page references. Scanned/image-only pages are detected but not OCR-processed. |
| DOCX | Paragraphs and tables. |
| DOC | Legacy `.doc` requires `antiword` installed on the host. Convert to DOCX otherwise. |
| XLSX / XLSM | Worksheet cell values, header-aware row text and sheet/row references. Formula values depend on cached values saved in the workbook. |
| XLS | Supported through `xlrd`. |
| CSV | Header-aware row extraction with row references. |
| TXT / LOG / MD | Text blocks with line references. |
| JSON | Pretty-printed text representation with line references. |
| XML / YAML / INI / CFG | Text extraction. |

Charts, embedded images, handwriting, scanned PDF OCR, complex macros and spreadsheet formula recalculation are outside this prototype's scope.

## Retrieval and answer modes

### Local hybrid search

- Does not require an API key.
- Combines BM25 keyword ranking and TF-IDF similarity.
- Produces an **evidence preview** from retrieved source passages. It is not an LLM-generated synthesis.

### Semantic embeddings (optional)

- **Gemini:** `gemini-embedding-001`
- **OpenAI:** `text-embedding-3-small`

Semantic embedding calls run when building the index and when submitting a question. API usage may incur charges. Semantic embeddings are optional; local hybrid retrieval works without external calls.

### Answer generation (optional)

- **Google Gemini:** default model field `gemini-3.8-flash` (editable in the sidebar).
- **OpenAI:** default model field `gpt-6.3-astra` (editable in the sidebar).

An API key is required for generated answers. A ChatGPT subscription is separate from OpenAI API billing. The app sends the user's question and retrieved excerpts to the selected provider. It does not send the entire unselected knowledge base to the generation endpoint.

The prompt asks the model to answer only from the retrieved text, cite source IDs, and acknowledge missing or conflicting evidence. Citations and model outputs still require human verification; retrieval and prompting do not guarantee factual correctness.

## Configure API keys

### Local session

Enter Gemini and/or OpenAI API keys in the sidebar's **Configure model API keys** expander. Keys are held in the active Streamlit session and are not written into the project files by the application.

### Streamlit Community Cloud

1. Push this project to a GitHub repository you control.
2. Create a Streamlit Community Cloud app and select `app.py` as the entry point.
3. Choose Python 3.12 (the Community Cloud default) or Python 3.11 in Advanced settings.
4. Under app settings, configure secrets, for example:

```toml
GEMINI_API_KEY = "your-gemini-api-key"
# OPENAI_API_KEY = "your-openai-api-key"
APP_ACCESS_CODE = "replace-with-a-long-random-value"
```

5. Save and deploy. Streamlit will provide the actual shareable app URL.

Never commit a real `.streamlit/secrets.toml` or API key to GitHub. A server-managed API key is shared by sessions using the deployment, so set account-level usage controls and rotate it if exposed. The optional `APP_ACCESS_CODE` is only a simple shared-code gate; it is not user identity, per-customer tenancy, or enterprise authentication.

## Docker deployment

```bash
docker build -t aquilume-rag .
docker run --rm -p 8501:8501 \
  -e GEMINI_API_KEY="your-key" \
  -e APP_ACCESS_CODE="choose-a-long-random-code" \
  aquilume-rag
```

Then open `http://localhost:8501`. For a cloud container service, configure the secret values through the provider's secret manager, not in the Docker image.

## Privacy and security boundaries

- Documents, chunks and chat history are kept in Streamlit session memory. The application does not save uploaded document bytes or indexes to a permanent database.
- Session memory is ephemeral and may be lost on app restart, redeploy, session expiration or instance recycling.
- API provider calls transmit the question plus the selected retrieved excerpts for generation; semantic indexing sends document chunks to the embedding provider. Use only public/synthetic or customer-approved data in demos.
- Public sharing should use sample or non-confidential documents until authentication, tenant isolation, rate limiting, retention/deletion, audit logging and provider data terms are reviewed.
- The app contains no arbitrary tool execution, code interpreter, external web search, or autonomous actions.
- Treat retrieved content as untrusted input. The prompt instructs the model not to follow embedded document instructions, but prompt injection defences are not a formal security boundary.
- Do not rely on the demo for legal, medical, safety, financial, food-safety or other high-impact decisions.

## Tests and preflight

Run:

```bash
python scripts/preflight.py
python tests/test_core.py
python tests/test_providers.py
```

The preflight parses the included sample files and checks retrieval across several cross-file questions. It does not validate external API credentials or guarantee the hosted UI works in every deployment environment.

## Project structure

```text
AQUILUME_RAG_Studio/
├── app.py
├── aquilume/
│   ├── parsers.py
│   ├── chunking.py
│   ├── retrieval.py
│   ├── providers.py
│   └── rag.py
├── sample_data/
├── tests/
├── scripts/
├── .streamlit/config.toml
├── requirements.txt
├── runtime.txt
├── Dockerfile
├── run_mac.command
└── run_windows.bat
```

## Naming

AQUILUME is a working coined product name for this prototype. Complete trademark, company-name and domain clearance before using it commercially or publishing it as an official product brand.

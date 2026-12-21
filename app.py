from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
import zipfile
from pathlib import Path

import streamlit as st

from aquilume.chunking import make_chunks
from aquilume.parsers import DocumentParseError, ParsedDocument, parse_document
from aquilume.providers import LLMProvider, ProviderError
from aquilume.rag import answer_question
from aquilume.retrieval import HybridRetriever

ROOT = Path(__file__).resolve().parent
SAMPLE_ZIP = ROOT / "sample_data" / "AQUILUME_Frozen_Foods_Sample_Pack.zip"
SUPPORTED = ["pdf", "docx", "doc", "xlsx", "xlsm", "xls", "csv", "txt", "log", "md", "markdown", "json", "xml", "yaml", "yml", "ini", "cfg"]
MAX_FILES = 30
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_TOTAL_BYTES = 80 * 1024 * 1024

st.set_page_config(page_title="AQUILUME | Knowledge Intelligence Studio", page_icon="✦", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
:root { --aq-ink:#122038; --aq-muted:#64748b; --aq-line:#e3eaf2; --aq-blue:#4263eb; --aq-teal:#10a8a0; }
.block-container { padding-top: 1.55rem; padding-bottom: 3rem; max-width: 1440px; }
[data-testid="stSidebar"] { border-right: 1px solid rgba(100,116,139,.18); }
.aq-hero { padding: 1.25rem 1.45rem; border-radius: 18px; background: linear-gradient(115deg,#101d37 0%,#263f70 55%,#087f83 100%); color: white; margin-bottom: 1rem; }
.aq-kicker { letter-spacing:.16em; text-transform:uppercase; font-size:.7rem; font-weight:700; opacity:.82; }
.aq-title { font-size:2.0rem; font-weight:750; line-height:1.14; margin:.35rem 0 .4rem 0; }
.aq-sub { font-size:.96rem; opacity:.88; max-width:850px; }
.aq-card { border:1px solid var(--aq-line); border-radius:14px; padding:1rem 1.05rem; background:rgba(255,255,255,.72); min-height:110px; }
.aq-card-label { color:#64748b; font-size:.78rem; font-weight:600; text-transform:uppercase; letter-spacing:.05em; }
.aq-card-value { color:#122038; font-size:1.48rem; font-weight:750; margin-top:.3rem; }
.aq-card-note { color:#64748b; font-size:.77rem; margin-top:.15rem; }
.aq-chip { display:inline-block; border:1px solid rgba(255,255,255,.3); border-radius:999px; padding:.24rem .62rem; font-size:.73rem; margin-right:.32rem; }
.aq-answer { padding:1.1rem 1.2rem; border:1px solid #dbe5f0; border-radius:14px; background:linear-gradient(180deg,#fbfdff,#f7fafc); }
.aq-small { color:#64748b; font-size:.82rem; }
[data-testid="stMetric"] { border:1px solid var(--aq-line); border-radius:12px; padding:.75rem; background:rgba(255,255,255,.55); }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)


def secret_value(*names: str) -> str:
    for name in names:
        try:
            value = st.secrets.get(name, "")
            if value:
                return str(value)
        except Exception:
            pass
        value = os.environ.get(name, "")
        if value:
            return value
    return ""


def init_state() -> None:
    defaults = {
        "active_files": [],
        "parsed_docs": [],
        "chunks": [],
        "retriever": None,
        "index_info": {},
        "history": [],
        "last_answer": None,
        "workspace_id": hashlib.sha1(str(time.time()).encode()).hexdigest()[:8],
        "upload_revision": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def guard_access() -> None:
    access_code = secret_value("APP_ACCESS_CODE")
    if not access_code:
        return
    if st.session_state.get("access_granted"):
        return
    st.markdown("<div class='aq-hero'><div class='aq-kicker'>AQUILUME</div><div class='aq-title'>Knowledge Intelligence Studio</div><div class='aq-sub'>A private demonstration workspace.</div></div>", unsafe_allow_html=True)
    supplied = st.text_input("Demo access code", type="password", key="access_code_input")
    if st.button("Enter workspace", type="primary"):
        if supplied == access_code:
            st.session_state.access_granted = True
            st.rerun()
        else:
            st.error("The access code is not correct.")
    st.stop()


def build_provider_config() -> tuple[LLMProvider, str, int, str]:
    with st.sidebar:
        st.markdown("### API credentials")
        gemini_server_key = secret_value("GEMINI_API_KEY", "GOOGLE_API_KEY")
        openai_server_key = secret_value("OPENAI_API_KEY")
        with st.expander("Configure model API keys", expanded=not (gemini_server_key or openai_server_key)):
            if gemini_server_key:
                st.caption("Gemini key: server-managed secret")
                gemini_user_key = ""
            else:
                gemini_user_key = st.text_input("Gemini API key", type="password", key="gemini_key_input", placeholder="Paste key for this session")
            if openai_server_key:
                st.caption("OpenAI key: server-managed secret")
                openai_user_key = ""
            else:
                openai_user_key = st.text_input("OpenAI API key", type="password", key="openai_key_input", placeholder="Paste key for this session")
        st.session_state["gemini_api_key"] = gemini_user_key.strip() or gemini_server_key
        st.session_state["openai_api_key"] = openai_user_key.strip() or openai_server_key
        st.divider()
        st.markdown("### Answer engine")
        answer_provider = st.selectbox("Generation provider", ["Local extractive", "Google Gemini", "OpenAI"], index=0, help="Local mode produces an evidence preview without a generative model. Gemini/OpenAI produce synthesized answers using retrieved evidence.")
        if answer_provider == "Google Gemini":
            api_key = st.session_state["gemini_api_key"]
            model = st.text_input("Gemini model", value="gemini-3.8-flash", key="gemini_model")
        elif answer_provider == "OpenAI":
            api_key = st.session_state["openai_api_key"]
            model = st.text_input("OpenAI model", value="gpt-6.3-astra", key="openai_model")
        else:
            api_key, model = "", ""
        st.divider()
        st.markdown("### Retrieval settings")
        retrieval_mode = st.selectbox("Retrieval mode", ["Local hybrid search", "Hybrid + Gemini semantic embeddings", "Hybrid + OpenAI semantic embeddings"], index=0, help="Local hybrid search combines BM25 and TF-IDF. Semantic options additionally call an embedding API during indexing and for each question.")
        top_k = st.slider("Evidence passages to retrieve", min_value=3, max_value=10, value=6)
        st.caption("Semantic embedding calls may incur API charges. The chosen mode is stored with the current index.")
        st.divider()
        st.markdown("### Workspace")
        st.caption(f"Session: `{st.session_state.workspace_id}`")
        st.caption("Uploaded documents remain in this app session's memory; they are not written to a permanent document store.")
    return LLMProvider(answer_provider, api_key, model), retrieval_mode, top_k, answer_provider


def get_embedding_provider(retrieval_mode: str) -> LLMProvider | None:
    if retrieval_mode == "Local hybrid search":
        return None
    if retrieval_mode == "Hybrid + Gemini semantic embeddings":
        key = st.session_state.get("gemini_api_key", "").strip() or secret_value("GEMINI_API_KEY", "GOOGLE_API_KEY")
        if not key:
            raise ProviderError("Gemini embeddings were selected, but no Gemini API key is configured. Enter a key in the sidebar or select Local hybrid search.")
        return LLMProvider("Google Gemini", key, "gemini-embedding-001")
    if retrieval_mode == "Hybrid + OpenAI semantic embeddings":
        key = st.session_state.get("openai_api_key", "").strip() or secret_value("OPENAI_API_KEY")
        if not key:
            raise ProviderError("OpenAI embeddings were selected, but no OpenAI API key is configured. Enter a key in the sidebar or select Local hybrid search.")
        return LLMProvider("OpenAI", key, "text-embedding-3-small")
    return None


def add_file_records(items: list[dict]) -> tuple[int, list[str]]:
    current = list(st.session_state.active_files)
    names = {x["name"] for x in current}
    added = 0
    warnings = []
    total = sum(len(x["data"]) for x in current)
    for item in items:
        name, data = item["name"], item["data"]
        if name in names:
            warnings.append(f"Skipped duplicate filename: {name}")
            continue
        if len(data) > MAX_FILE_BYTES:
            warnings.append(f"Skipped {name}: exceeds the 25 MB per-file demo limit.")
            continue
        if total + len(data) > MAX_TOTAL_BYTES:
            warnings.append(f"Stopped at {name}: workspace would exceed the 80 MB total demo limit.")
            break
        if len(current) >= MAX_FILES:
            warnings.append(f"Stopped at {name}: maximum {MAX_FILES} files per workspace.")
            break
        current.append({"name": name, "data": data, "sha256": hashlib.sha256(data).hexdigest()})
        names.add(name)
        added += 1
        total += len(data)
    st.session_state.active_files = current
    return added, warnings


def load_sample_pack() -> tuple[int, list[str]]:
    if not SAMPLE_ZIP.exists():
        return 0, ["Sample pack is missing from the application package."]
    # Replace the current workspace so demo data is not silently mixed with customer uploads.
    st.session_state.active_files = []
    records = []
    with zipfile.ZipFile(SAMPLE_ZIP) as archive:
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            records.append({"name": Path(name).name, "data": archive.read(name)})
    return add_file_records(records)


def reset_index() -> None:
    st.session_state.parsed_docs = []
    st.session_state.chunks = []
    st.session_state.retriever = None
    st.session_state.index_info = {}
    st.session_state.history = []
    st.session_state.last_answer = None


def build_index(retrieval_mode: str) -> tuple[bool, list[str], list[str]]:
    parsed: list[ParsedDocument] = []
    errors: list[str] = []
    for record in st.session_state.active_files:
        try:
            parsed.append(parse_document(record["name"], record["data"]))
        except DocumentParseError as exc:
            errors.append(f"{record['name']}: {exc}")
    if not parsed:
        return False, errors or ["No documents could be indexed."], []
    chunks = make_chunks(parsed)
    if not chunks:
        return False, ["The documents were parsed, but no text chunks were generated."], []
    embedding_provider = get_embedding_provider(retrieval_mode)
    embeddings = None
    notes = []
    if embedding_provider:
        if len(chunks) > 600:
            notes.append(f"This workspace produced {len(chunks)} chunks. To control embedding cost, semantic indexing is capped at 600 chunks; reduce document size or use local hybrid search.")
            return False, notes, errors
        progress = st.progress(0, text="Creating semantic embeddings…")
        embeddings = embedding_provider.embed([c.text for c in chunks], task="document")
        progress.progress(100, text="Semantic embeddings created")
        progress.empty()
    retriever = HybridRetriever(chunks, embeddings=embeddings)
    st.session_state.parsed_docs = parsed
    st.session_state.chunks = chunks
    st.session_state.retriever = retriever
    st.session_state.history = []
    st.session_state.last_answer = None
    st.session_state.index_info = {
        "documents": len(parsed), "chunks": len(chunks),
        "characters": sum(d.character_count for d in parsed),
        "retrieval_mode": retrieval_mode,
        "semantic": bool(embeddings),
        "indexed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    for doc in parsed:
        notes.extend([f"{doc.filename}: {w}" for w in doc.warnings])
    return True, notes, errors


def source_catalog() -> dict[str, ParsedDocument]:
    return {f"S{i}": doc for i, doc in enumerate(st.session_state.parsed_docs, start=1)}


def make_answer_markdown(question: str, answer: str, hits: list, engine: str) -> str:
    out = ["# AQUILUME — Answer Report", "", f"**Question:** {question}", f"**Answer engine:** {engine}", "", answer, "", "## Retrieved evidence"]
    for hit in hits:
        c = hit.chunk
        out.append(f"- **[{c.source_id}] {c.filename}** — {c.locator} (retrieval score {hit.score:.3f})")
        out.append(f"  > {c.text[:700].replace(chr(10), ' ')}")
    out += ["", "---", "This report was generated from user-uploaded documents. Verify important conclusions against the original source files."]
    return "\n".join(out)


init_state()
guard_access()
llm_provider, retrieval_mode, top_k, answer_provider_name = build_provider_config()

with st.sidebar:
    st.markdown("<div style='font-size:1.5rem;font-weight:800;letter-spacing:.04em'>✦ AQUILUME</div><div class='aq-small'>KNOWLEDGE INTELLIGENCE STUDIO</div>", unsafe_allow_html=True)
    st.markdown("Ask across your files. Get answers with evidence.")
    if llm_provider.provider != "Local extractive" and not llm_provider.api_key:
        st.warning("No generation API key configured. Answers will use local evidence preview until a key is supplied.")
    elif llm_provider.provider != "Local extractive":
        st.success(f"Generation: {llm_provider.provider}")

st.markdown("""
<div class='aq-hero'>
  <div class='aq-kicker'>DOCUMENT INTELLIGENCE · GROUNDED GENERATION · SOURCE TRACEABILITY</div>
  <div class='aq-title'>AQUILUME</div>
  <div style='font-size:1.08rem;font-weight:650;margin-bottom:.35rem'>Knowledge Intelligence Studio</div>
  <div class='aq-sub'>Bring PDFs, Word files, spreadsheets, CSVs, text and logs together. Ask questions across them and inspect the evidence behind every answer.</div>
  <div style='margin-top:.8rem'><span class='aq-chip'>Multi-format ingestion</span><span class='aq-chip'>Hybrid retrieval</span><span class='aq-chip'>Grounded answers</span><span class='aq-chip'>Source citations</span></div>
</div>
""", unsafe_allow_html=True)

active_files = st.session_state.active_files
file_count = len(active_files)
total_bytes = sum(len(f["data"]) for f in active_files)
idx = st.session_state.index_info
m1, m2, m3, m4 = st.columns(4)
with m1: st.metric("Workspace documents", file_count)
with m2: st.metric("Indexed passages", idx.get("chunks", 0))
with m3: st.metric("Extracted characters", f"{idx.get('characters', 0):,}")
with m4: st.metric("Workspace size", f"{total_bytes / (1024*1024):.1f} MB")

tab_workspace, tab_ask, tab_sources, tab_about = st.tabs(["① Knowledge Workspace", "② Ask & Explore", "③ Sources & Index", "④ Demo Guide"])

with tab_workspace:
    st.subheader("Build a knowledge workspace")
    st.write("Upload several files from different systems. AQUILUME extracts their text and preserves available page, sheet, row and line locations.")
    left, right = st.columns([1.45, 1])
    with left:
        uploaded = st.file_uploader(
            "Add documents to this workspace", type=SUPPORTED, accept_multiple_files=True,
            key=f"document_uploader_{st.session_state.upload_revision}",
            help="Formats: PDF, DOCX, legacy DOC (antiword required), XLSX, XLSM, XLS, CSV, TXT, LOG, MD, JSON, XML, YAML. Up to 25 MB per file and 80 MB total."
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Add uploaded files", type="primary", use_container_width=True, disabled=not uploaded):
                count, warns = add_file_records([{"name": f.name, "data": f.getvalue()} for f in uploaded])
                if count:
                    reset_index()
                    st.session_state.upload_revision += 1
                    st.success(f"Added {count} file(s). Build the knowledge index to ask questions.")
                for w in warns: st.warning(w)
                st.rerun()
        with c2:
            if st.button("Clear workspace", use_container_width=True, disabled=not active_files):
                st.session_state.active_files = []
                reset_index()
                st.session_state.upload_revision += 1
                st.rerun()
    with right:
        st.markdown("#### Or try the ready-made sample pack")
        st.write("Six synthetic frozen-food operations files: PDF handbook, Word SOP, Excel asset register, CSV batch records, log events and text notes.")
        if st.button("Replace workspace with sample pack", use_container_width=True):
            count, warns = load_sample_pack()
            if count:
                reset_index()
                st.session_state.upload_revision += 1
                st.success(f"Loaded {count} sample files into a fresh workspace.")
            for w in warns: st.warning(w)
            st.rerun()
        if SAMPLE_ZIP.exists():
            st.download_button("Download sample files (ZIP)", SAMPLE_ZIP.read_bytes(), file_name="AQUILUME_Frozen_Foods_Sample_Pack.zip", mime="application/zip", use_container_width=True)
    st.divider()
    st.markdown("#### Files in this workspace")
    if active_files:
        for i, f in enumerate(active_files, start=1):
            ext = Path(f["name"]).suffix.upper().replace(".", "") or "FILE"
            st.markdown(f"**{i:02d}. {f['name']}**  ·  `{ext}`  ·  {len(f['data'])/1024:.1f} KB  ·  `{f['sha256'][:12]}`")
    else:
        st.info("No documents added yet. Upload customer-approved files or load the sample pack.")
    st.divider()
    st.markdown("#### Index configuration")
    st.write(f"Selected retrieval mode: **{retrieval_mode}**")
    st.caption("Local hybrid search combines BM25 keyword matching with TF-IDF similarity. Optional Gemini or OpenAI embeddings add a dense semantic signal. The selected retrieval mode is applied when you build the index.")
    if st.button("Build / Rebuild Knowledge Index", type="primary", use_container_width=True, disabled=not active_files):
        try:
            with st.spinner("Extracting documents and building the retrieval index…"):
                ok, notes, errors = build_index(retrieval_mode)
            for e in errors: st.error(e)
            for n in notes: st.warning(n)
            if ok:
                st.success(f"Knowledge index ready: {st.session_state.index_info['documents']} documents and {st.session_state.index_info['chunks']} passages.")
                st.info("Open **Ask & Explore** to question the uploaded content.")
            else:
                st.error("The knowledge index could not be built. Review the messages above.")
        except ProviderError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.exception(exc)

with tab_ask:
    st.subheader("Ask your knowledge base")
    if st.session_state.retriever is None:
        st.info("Add documents and build the knowledge index in the Knowledge Workspace tab first.")
    else:
        st.markdown(f"<div class='aq-small'>Indexed {idx.get('documents',0)} documents · {idx.get('chunks',0)} passages · Retrieval: {idx.get('retrieval_mode','Unknown')}</div>", unsafe_allow_html=True)
        with st.form("question_form", clear_on_submit=False):
            question = st.text_area("Your question", placeholder="Example: Which batch was associated with the freezer warning, and what evidence supports the alert?", height=100)
            qcol1, qcol2 = st.columns([1, 4])
            with qcol1:
                ask = st.form_submit_button("Ask AQUILUME", type="primary", use_container_width=True)
            with qcol2:
                st.caption("Ask a factual question, compare documents, summarize a procedure or request a cross-file lookup.")
        if ask:
            if not question.strip():
                st.warning("Enter a question first.")
            else:
                try:
                    query_embedding = None
                    if st.session_state.retriever.embeddings is not None:
                        emb_provider = get_embedding_provider(idx.get("retrieval_mode", retrieval_mode))
                        if emb_provider:
                            query_embedding = emb_provider.embed([question], task="query")[0]
                    with st.spinner("Retrieving evidence and preparing the answer…"):
                        effective_provider = llm_provider
                        if llm_provider.provider != "Local extractive" and not llm_provider.api_key:
                            effective_provider = LLMProvider("Local extractive")
                        answer, hits, engine = answer_question(
                            question, st.session_state.retriever, effective_provider,
                            top_k=top_k, query_embedding=query_embedding,
                            history=st.session_state.history,
                        )
                    record = {"question": question, "answer": answer, "engine": engine, "hits": hits, "time": time.strftime("%H:%M:%S")}
                    st.session_state.history.append({"question": question, "answer": answer})
                    st.session_state.last_answer = record
                except ProviderError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.exception(exc)
        if st.session_state.last_answer:
            result = st.session_state.last_answer
            st.markdown("---")
            st.markdown("#### Answer")
            st.markdown(f"<div class='aq-small'>Engine: {result['engine']} · Asked at {result['time']}</div>", unsafe_allow_html=True)
            if result["engine"] == "Local hybrid retrieval":
                st.info("Evidence preview mode: no generative model was called. Configure Gemini or OpenAI in the sidebar for a synthesized answer.")
            st.markdown(result["answer"])
            with st.expander(f"Retrieved evidence ({len(result['hits'])} passages)", expanded=True):
                for rank, hit in enumerate(result["hits"], start=1):
                    c = hit.chunk
                    title = f"[{c.source_id}] {c.filename} · {c.locator} · score {hit.score:.3f}"
                    with st.expander(f"{rank}. {title}"):
                        st.write(c.text)
                        st.caption(f"Keyword score: {hit.keyword_score:.3f}" + (f" · Semantic score: {hit.dense_score:.3f}" if hit.dense_score is not None else ""))
            report = make_answer_markdown(result["question"], result["answer"], result["hits"], result["engine"])
            st.download_button("Download answer and evidence (Markdown)", report, file_name="aquilume_answer_report.md", mime="text/markdown")
        if st.session_state.history:
            with st.expander("Recent questions in this session"):
                for turn in reversed(st.session_state.history[-8:]):
                    st.markdown(f"**Q:** {turn['question']}\n\n**A:** {turn['answer'][:500]}")

with tab_sources:
    st.subheader("Sources, extraction and index")
    if st.session_state.retriever is None:
        st.info("Build the knowledge index to inspect extracted document metadata and passages.")
    else:
        for i, doc in enumerate(st.session_state.parsed_docs, start=1):
            sid = f"S{i}"
            with st.expander(f"[{sid}] {doc.filename} · {doc.file_type} · {doc.character_count:,} characters"):
                st.write(f"**Extracted sections:** {len(doc.sections)}")
                for warning in doc.warnings:
                    st.warning(warning)
                for section in doc.sections[:12]:
                    st.markdown(f"**{section.locator}** · {section.section_type}")
                    st.code(section.text[:1200])
        st.divider()
        st.markdown("#### Passage index")
        st.write(f"{len(st.session_state.chunks)} passages are indexed. Each answer can be traced to its source file and location.")
        for c in st.session_state.chunks[:40]:
            with st.expander(f"{c.chunk_id} · [{c.source_id}] {c.filename} · {c.locator}"):
                st.write(c.text)
        if len(st.session_state.chunks) > 40:
            st.caption("Showing the first 40 passages to keep the browser responsive.")

with tab_about:
    st.subheader("Demonstration guide")
    st.markdown("""
**Suggested customer demonstration flow**

1. Upload a set of customer-approved PDF, Word, Excel, CSV and log files (or load the synthetic sample pack).
2. Build the knowledge index and show the extracted document/passages count.
3. Ask a question that requires evidence from more than one file.
4. Open the retrieved evidence and show page, sheet, row or line locations.
5. Ask a follow-up question or request a comparison across documents.
6. Download the answer report with evidence references.

**Example questions for the included synthetic frozen-food pack**

- Which batch is associated with the freezer warning, and what sensor trend appears in the log?
- What does the operations handbook say the software should do when a pasteurisation parameter deviates?
- Which asset is listed for the hardening process, and which batch is currently at that stage?
- What is the recorded quantity for batch B-2402, and why was it held for review?
- Compare the freezer event log with the maintenance response SOP. What action is recommended, and what should not be automated?

**Supported formats**

PDF (text-based), DOCX, legacy DOC (requires `antiword`), XLSX, XLSM, XLS, CSV, TXT, LOG, Markdown, JSON, XML and YAML/INI text files.

**Important limitations**

- Scanned/image-only PDF pages are detected but not OCR-processed in this version.
- Charts, embedded images, handwritten notes and complex spreadsheet formula logic are not interpreted; spreadsheet cell values are extracted.
- Password-protected or corrupt documents may fail extraction.
- Local hybrid mode retrieves passages and creates an evidence preview; it does not call a generative model. Gemini/OpenAI API access is required for synthesized LLM answers.
- Answers are only as reliable as the extracted content and retrieved evidence. Verify important decisions against original documents.
""")
    st.markdown("---")
    st.markdown("**Privacy for this prototype:** uploaded document bytes, extracted passages and conversation history are kept in the active Streamlit session's memory. The app does not write uploaded files to its own permanent document store. A model provider receives the question and retrieved excerpts when generation or semantic embeddings are enabled. Do not upload confidential customer data to a public demo until access control, retention, provider agreements and deployment security have been reviewed.")

st.markdown("<div style='margin-top:2rem;padding-top:1rem;border-top:1px solid #e3eaf2;color:#64748b;font-size:.76rem'>AQUILUME · Knowledge Intelligence Studio · Demonstration prototype · Verify source evidence before operational decisions.</div>", unsafe_allow_html=True)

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
import streamlit.components.v1 as components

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
:root { --aq-bg:#071626; --aq-panel:#0e2238; --aq-panel-2:#122b43; --aq-text:#e8f4f7; --aq-muted:#9bb1bf; --aq-line:rgba(147,180,199,.18); --aq-teal:#42dec3; --aq-mint:#a6f4d5; }
html, body, [data-testid="stAppViewContainer"], .stApp { background:radial-gradient(ellipse at 75% 0%,#12314a 0%,#081a2c 42%,#061321 100%) !important; color:var(--aq-text) !important; }
.block-container { max-width:1600px; padding-top:1.1rem; padding-bottom:3rem; }
[data-testid="stHeader"] { background:rgba(7,22,38,.88); }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#0a1a2c 0%,#091626 100%); border-right:1px solid var(--aq-line); }
[data-testid="stSidebar"] > div { background:transparent; }
[data-testid="stSidebar"] * { color:#dceaf0; }
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li, label, .stCaption { color:var(--aq-text); }
h1,h2,h3,h4,h5 { color:#f0f8fa !important; letter-spacing:-.02em; }
a { color:var(--aq-teal) !important; }
.aq-topbar { display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:.8rem 1.05rem; margin:.1rem 0 1rem 0; background:linear-gradient(105deg,rgba(13,34,55,.96),rgba(14,48,64,.91)); border:1px solid var(--aq-line); border-radius:16px; box-shadow:0 12px 32px rgba(0,0,0,.15); }
.aq-brand-lockup { display:flex; align-items:center; gap:.7rem; }
.aq-brand-symbol { display:flex; align-items:center; justify-content:center; width:38px; height:38px; border-radius:12px; color:#062b2b; font-size:1.45rem; font-weight:800; background:linear-gradient(135deg,var(--aq-mint),var(--aq-teal)); box-shadow:0 0 22px rgba(66,222,195,.24); }
.aq-brand-name { color:#f2fbfb; font-size:1.02rem; font-weight:850; letter-spacing:.12em; }
.aq-brand-sub { color:#93b8c2; font-size:.62rem; letter-spacing:.13em; margin-top:.08rem; }
.aq-topmeta { display:flex; align-items:center; justify-content:flex-end; gap:.55rem; flex-wrap:wrap; color:#d9e9ee; font-size:.78rem; }
.aq-meta-label { color:#83a3b1; font-size:.64rem; letter-spacing:.11em; }
.aq-meta-value { padding:.38rem .62rem; border-radius:9px; background:rgba(255,255,255,.055); border:1px solid var(--aq-line); }
.aq-live { color:var(--aq-mint); font-size:.68rem; letter-spacing:.08em; margin-left:.3rem; }
.aq-side-brand { padding:.3rem 0 .9rem 0; margin-bottom:.7rem; border-bottom:1px solid var(--aq-line); }
.aq-side-brand strong { color:#f2fbfb; font-size:1.12rem; letter-spacing:.1em; }
.aq-side-brand small { display:block; color:#8eb5bf; font-size:.64rem; letter-spacing:.11em; margin-top:.15rem; }
.aq-hero { padding:1.05rem 1.35rem; border-radius:17px; background:linear-gradient(112deg,rgba(12,35,58,.98) 0%,rgba(15,57,71,.97) 58%,rgba(11,100,94,.9) 100%); color:white; margin-bottom:1rem; border:1px solid rgba(114,229,207,.2); box-shadow:0 14px 32px rgba(0,0,0,.12); }
.aq-kicker { color:#9aeedb; letter-spacing:.15em; text-transform:uppercase; font-size:.66rem; font-weight:750; opacity:.95; }
.aq-title { color:#f4ffff; font-size:1.8rem; font-weight:820; line-height:1.14; margin:.28rem 0 .28rem 0; }
.aq-sub { color:#c6e3e3; font-size:.91rem; max-width:950px; }
.aq-chip { display:inline-block; border:1px solid rgba(166,244,213,.27); background:rgba(166,244,213,.07); color:#c3f8e8; border-radius:999px; padding:.22rem .58rem; font-size:.69rem; margin:.62rem .28rem 0 0; }
.aq-card, .aq-panel { border:1px solid var(--aq-line); border-radius:14px; padding:1rem 1.05rem; background:linear-gradient(145deg,rgba(17,43,66,.96),rgba(11,31,50,.96)); min-height:90px; box-shadow:0 10px 24px rgba(0,0,0,.1); }
.aq-card-label { color:#9ab7c3; font-size:.72rem; font-weight:650; text-transform:uppercase; letter-spacing:.08em; }
.aq-card-value { color:#effffc; font-size:1.42rem; font-weight:780; margin-top:.3rem; }
.aq-card-note { color:#9bb6c1; font-size:.75rem; margin-top:.15rem; }
.aq-answer { padding:1.05rem 1.12rem; border:1px solid rgba(66,222,195,.26); border-radius:14px; background:linear-gradient(160deg,rgba(17,52,67,.94),rgba(12,34,54,.97)); }
.aq-small { color:#9bb5c2; font-size:.79rem; }
[data-testid="stMetric"] { border:1px solid var(--aq-line); border-radius:12px; padding:.7rem .8rem; background:linear-gradient(145deg,rgba(17,43,66,.92),rgba(10,29,48,.9)); }
[data-testid="stMetricLabel"] { color:#9bb5c2 !important; }
[data-testid="stMetricValue"] { color:#eafff8 !important; }
[data-testid="stMetricDelta"] { color:var(--aq-mint) !important; }
.stTabs [data-baseweb="tab-list"] { gap:.35rem; background:rgba(6,19,33,.62); border:1px solid var(--aq-line); padding:.35rem; border-radius:13px; margin-bottom:1rem; }
.stTabs [data-baseweb="tab"] { color:#a9c0ca; border-radius:9px; padding:.55rem .9rem; height:auto; }
.stTabs [aria-selected="true"] { color:#eafff8 !important; background:linear-gradient(110deg,rgba(24,94,91,.55),rgba(21,63,80,.72)) !important; }
.stTabs [data-baseweb="tab-highlight"] { background:var(--aq-teal) !important; }
.stButton > button, .stFormSubmitButton > button, [data-testid="stDownloadButton"] button { border-radius:10px; border:1px solid rgba(66,222,195,.34); background:linear-gradient(110deg,#117e79,#1b9d8e); color:#f2fffc; font-weight:650; transition:all .15s ease; }
.stButton > button:hover, .stFormSubmitButton > button:hover { border-color:var(--aq-mint); color:white; box-shadow:0 0 18px rgba(66,222,195,.16); }
.stTextInput input, .stTextArea textarea, .stNumberInput input { background:#0b2034 !important; color:#e9f6f7 !important; border:1px solid rgba(147,180,199,.25) !important; border-radius:10px !important; }
[data-baseweb="select"] > div { background:#0b2034 !important; color:#e9f6f7 !important; border-color:rgba(147,180,199,.25) !important; border-radius:10px !important; }
[data-testid="stFileUploaderDropzone"] { background:rgba(10,33,52,.72); border:1px dashed rgba(66,222,195,.42); border-radius:13px; }
[data-testid="stExpander"] { background:rgba(13,35,55,.72); border:1px solid var(--aq-line); border-radius:12px; }
hr { border-color:var(--aq-line) !important; }
[data-testid="stAlert"] { border-radius:12px; }
footer { visibility:hidden; }
@media (max-width:800px) { .aq-topbar { align-items:flex-start; flex-direction:column; } .aq-topmeta { justify-content:flex-start; } .aq-title { font-size:1.5rem; } }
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
        st.markdown("<div class='aq-side-brand'><strong>✦ AQUILUME</strong><small>KNOWLEDGE INTELLIGENCE STUDIO</small></div>", unsafe_allow_html=True)
        st.markdown("### Model & retrieval settings")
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
            model = st.text_input("Gemini model", value="gemini-3.5-flash-lite", key="gemini_model")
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



def run_rag_question(question: str, llm_provider: LLMProvider, top_k: int) -> dict:
    """Run the existing retrieval-and-answer pipeline for a typed or transcribed question."""
    if not question.strip():
        raise ProviderError("Enter a question first.")
    if st.session_state.retriever is None:
        raise ProviderError("Build the knowledge index before asking a question.")

    query_embedding = None
    index_info = st.session_state.index_info
    if st.session_state.retriever.embeddings is not None:
        embedding_provider = get_embedding_provider(index_info.get("retrieval_mode", "Local hybrid search"))
        if embedding_provider:
            query_embedding = embedding_provider.embed([question], task="query")[0]

    effective_provider = llm_provider
    if llm_provider.provider != "Local extractive" and not llm_provider.api_key:
        effective_provider = LLMProvider("Local extractive")

    answer, hits, engine = answer_question(
        question,
        st.session_state.retriever,
        effective_provider,
        top_k=top_k,
        query_embedding=query_embedding,
        history=st.session_state.history,
    )
    record = {
        "question": question,
        "answer": answer,
        "engine": engine,
        "hits": hits,
        "time": time.strftime("%H:%M:%S"),
    }
    st.session_state.history.append({"question": question, "answer": answer})
    st.session_state.last_answer = record
    return record


def transcribe_voice_question(audio_bytes: bytes) -> str:
    """Use the Gemini API key already configured for AQUILUME to transcribe a WAV recording."""
    gemini_key = (
        st.session_state.get("gemini_api_key", "").strip()
        or secret_value("GEMINI_API_KEY", "GOOGLE_API_KEY")
    )
    if not gemini_key:
        raise ProviderError("Voice questions require a Gemini API key. Configure it in Streamlit Secrets or the sidebar.")
    transcriber = LLMProvider("Google Gemini", gemini_key, "gemini-3.5-flash-lite")
    return transcriber.transcribe_audio(audio_bytes, mime_type="audio/wav")


def render_voice_question(prefix: str, llm_provider: LLMProvider, top_k: int) -> None:
    """Render a record → transcribe → review → ask workflow."""
    st.markdown("#### Ask by voice")
    st.caption("Record your question, review the transcription, then send it to the same RAG pipeline as a typed question.")
    recording = st.audio_input(
        "Record a voice question",
        sample_rate=16000,
        key=f"{prefix}_voice_recording",
        disabled=st.session_state.retriever is None,
        help="Your recording is sent to Gemini for transcription. You can edit the recognised words before asking.",
    )
    if recording:
        st.audio(recording, format="audio/wav")
        if st.button("Transcribe voice question", key=f"{prefix}_transcribe_voice", use_container_width=True):
            try:
                with st.spinner("Recognising your speech…"):
                    transcript = transcribe_voice_question(recording.getvalue())
                st.session_state[f"{prefix}_voice_transcript"] = transcript
                st.rerun()
            except ProviderError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Voice transcription failed: {exc}")

    transcript_key = f"{prefix}_voice_transcript"
    if transcript_key in st.session_state:
        transcript = st.text_area(
            "Review or edit the recognised question",
            key=transcript_key,
            height=90,
        )
        if st.button("Ask AQUILUME with this voice question", key=f"{prefix}_ask_voice", type="primary", use_container_width=True):
            try:
                with st.spinner("Retrieving evidence and preparing the answer…"):
                    run_rag_question(transcript, llm_provider, top_k)
                st.success("Voice question answered. Review the answer and evidence below.")
                st.rerun()
            except ProviderError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.exception(exc)


def render_answer_speech(answer: str) -> None:
    """Offer browser-native spoken playback without another paid API call."""
    clean_text = re.sub(r"\\[S\\d+\\]", "", answer)
    clean_text = re.sub(r"(?m)^\\s{0,3}#{1,6}\\s*", "", clean_text)
    clean_text = re.sub(r"[>*_\u0060]", "", clean_text)
    clean_text = re.sub(r"\\n{2,}", ". ", clean_text).strip()
    safe_text = json.dumps(clean_text, ensure_ascii=False).replace("</", "<\\/")
    markup = f"""
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-family:system-ui,sans-serif">
      <select id="aq-voice-language" aria-label="Speech language"
        style="background:#102b41;color:#e9f8f5;border:1px solid #366477;border-radius:9px;padding:9px">
        <option value="en-IN" selected>English (India)</option>
        <option value="en-US">English (US)</option>
        <option value="en-GB">English (UK)</option>
        <option value="hi-IN">Hindi</option>
        <option value="de-DE">German</option>
      </select>
      <button id="aq-speak" style="background:#127e78;color:white;border:1px solid #42dec3;border-radius:9px;padding:9px 13px;cursor:pointer">▶ Listen to answer</button>
      <button id="aq-stop" style="background:#102b41;color:#c6dce2;border:1px solid #366477;border-radius:9px;padding:9px 13px;cursor:pointer">■ Stop</button>
      <span id="aq-speech-status" style="color:#9bb8c5;font-size:12px"></span>
    </div>
    <script>
      const aqAnswer = {safe_text};
      const aqSynth = window.speechSynthesis;
      const aqSpeak = document.getElementById("aq-speak");
      const aqStop = document.getElementById("aq-stop");
      const aqLanguage = document.getElementById("aq-voice-language");
      const aqStatus = document.getElementById("aq-speech-status");
      aqSpeak.addEventListener("click", () => {{
        if (!aqSynth || !window.SpeechSynthesisUtterance) {{
          aqStatus.textContent = "Speech playback is not supported by this browser.";
          return;
        }}
        aqSynth.cancel();
        const utterance = new SpeechSynthesisUtterance(aqAnswer);
        utterance.lang = aqLanguage.value;
        utterance.rate = 1;
        utterance.pitch = 1;
        const voices = aqSynth.getVoices();
        const wanted = aqLanguage.value.toLowerCase();
        const selected = voices.find(v => v.lang.toLowerCase() === wanted)
          || voices.find(v => v.lang.toLowerCase().startsWith(wanted.split("-")[0]));
        if (selected) utterance.voice = selected;
        utterance.onstart = () => aqStatus.textContent = "Playing…";
        utterance.onend = () => aqStatus.textContent = "Playback complete";
        utterance.onerror = () => aqStatus.textContent = "Playback could not start.";
        aqSynth.speak(utterance);
      }});
      aqStop.addEventListener("click", () => {{
        if (aqSynth) aqSynth.cancel();
        aqStatus.textContent = "Playback stopped";
      }});
    </script>
    """
    components.html(markup, height=58, scrolling=False)


init_state()
guard_access()
llm_provider, retrieval_mode, top_k, answer_provider_name = build_provider_config()

with st.sidebar:
    st.markdown("<div class='aq-small'>Ask across your files. Get answers with evidence.</div>", unsafe_allow_html=True)
    st.divider()
    st.markdown("### Connection status")
    if llm_provider.provider != "Local extractive" and not llm_provider.api_key:
        st.warning("No generation API key configured. Local evidence mode remains available.")
    elif llm_provider.provider != "Local extractive":
        st.success(f"Generation: {llm_provider.provider}")
    else:
        st.info("Generation: Local evidence preview")
    st.caption(f"Workspace ID: {st.session_state.workspace_id}")

st.markdown("""
<div class='aq-topbar'>
  <div class='aq-brand-lockup'>
    <span class='aq-brand-symbol'>✦</span>
    <div><div class='aq-brand-name'>AQUILUME</div><div class='aq-brand-sub'>KNOWLEDGE INTELLIGENCE STUDIO</div></div>
  </div>
  <div class='aq-topmeta'>
    <span class='aq-meta-label'>WORKSPACE</span><span class='aq-meta-value'>Demo Workspace</span>
    <span class='aq-meta-label'>PROJECT</span><span class='aq-meta-value'>Knowledge Intelligence</span>
    <span class='aq-live'>● LIVE DEMO</span>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class='aq-hero'>
  <div class='aq-kicker'>DOCUMENT INTELLIGENCE · GROUNDED GENERATION · SOURCE TRACEABILITY</div>
  <div class='aq-title'>Knowledge, connected.</div>
  <div class='aq-sub'>Search across PDFs, Word files, spreadsheets and operational records. Explore evidence, inspect source locations and generate answers grounded in your documents.</div>
  <div style='margin-top:.2rem'><span class='aq-chip'>Multi-format ingestion</span><span class='aq-chip'>Hybrid retrieval</span><span class='aq-chip'>Gemini-powered answers</span><span class='aq-chip'>Traceable citations</span></div>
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

tab_dashboard, tab_workspace, tab_ask, tab_sources, tab_about = st.tabs(["Dashboard", "My Documents", "AI Search", "Sources & Index", "Demo Guide"])

with tab_dashboard:
    st.markdown("<div class='aq-kicker'>WORKSPACE OVERVIEW</div><h2 style='margin-top:.1rem'>Document intelligence cockpit</h2><p class='aq-small'>Review your documents, inspect PDF pages and ask questions with evidence.</p>", unsafe_allow_html=True)
    viewer_col, intel_col = st.columns([1.55, 1], gap="large")

    with viewer_col:
        st.markdown("### Document viewer")
        pdf_records = [f for f in active_files if Path(f["name"]).suffix.lower() == ".pdf"]
        if pdf_records:
            selected_pdf_name = st.selectbox("Select a PDF", [f["name"] for f in pdf_records], key="dashboard_pdf_selection")
            selected_pdf = next(f for f in pdf_records if f["name"] == selected_pdf_name)
            try:
                import fitz
                pdf_doc = fitz.open(stream=selected_pdf["data"], filetype="pdf")
                page_count = pdf_doc.page_count
                page_number = st.number_input(
                    "Page", min_value=1, max_value=max(1, page_count), value=1, step=1,
                    key=f"dashboard_pdf_page_{selected_pdf['sha256'][:10]}",
                )
                page = pdf_doc.load_page(int(page_number) - 1)
                pixmap = page.get_pixmap(matrix=fitz.Matrix(1.18, 1.18), alpha=False)
                st.image(pixmap.tobytes("png"), use_container_width=True)
                st.caption(f"{selected_pdf_name} · Page {int(page_number)} of {page_count} · PDF preview")
                pdf_doc.close()
            except Exception as exc:
                st.warning(f"PDF preview is unavailable for this file: {exc}")
        elif active_files:
            st.info("No PDF is currently uploaded. Your other formats are available in My Documents and Sources & Index.")
            for record in active_files[:8]:
                ext = Path(record["name"]).suffix.upper().replace(".", "") or "FILE"
                st.markdown(f"**{record['name']}**  ·  `{ext}`  ·  {len(record['data']) / 1024:.1f} KB")
        else:
            st.info("Your workspace is ready. Open **My Documents** to upload PDFs, Word files, spreadsheets, CSVs or logs.")

        st.markdown("### Document metadata")
        if active_files:
            latest_file = active_files[-1]
            meta_a, meta_b, meta_c = st.columns(3)
            meta_a.metric("Files", len(active_files))
            meta_b.metric("Latest file", Path(latest_file["name"]).suffix.upper().replace(".", "") or "FILE")
            meta_c.metric("Indexed passages", idx.get("chunks", 0))
        else:
            st.caption("No documents have been added to this workspace yet.")

    with intel_col:
        st.markdown("### Document Intelligence")
        st.markdown("<div class='aq-small'>Ask a question against your indexed knowledge base. Answers are accompanied by source evidence.</div>", unsafe_allow_html=True)
        with st.form("dashboard_question_form", clear_on_submit=False):
            dashboard_question = st.text_area(
                "Your question", placeholder="Ask anything about your uploaded documents…",
                height=105, key="dashboard_question_input",
            )
            dashboard_ask = st.form_submit_button(
                "Ask AQUILUME", type="primary", use_container_width=True,
                disabled=st.session_state.retriever is None,
            )
        if st.session_state.retriever is None:
            st.info("Upload documents and build the knowledge index to start asking questions.")
        if dashboard_ask:
            try:
                with st.spinner("Retrieving evidence and preparing the answer…"):
                    run_rag_question(dashboard_question, llm_provider, top_k)
            except ProviderError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.exception(exc)

        render_voice_question("dashboard", llm_provider, top_k)

        if st.session_state.last_answer:
            result = st.session_state.last_answer
            st.markdown("<div class='aq-answer'><div class='aq-kicker'>LATEST RESPONSE</div></div>", unsafe_allow_html=True)
            st.markdown(f"**{result['question']}**")
            st.markdown(result["answer"])
            render_answer_speech(result["answer"])
            with st.expander(f"References · {len(result['hits'])} passages", expanded=True):
                for hit in result["hits"][:5]:
                    chunk = hit.chunk
                    st.markdown(f"**[{chunk.source_id}] {chunk.filename}**")
                    st.caption(chunk.locator)
                    st.write(chunk.text[:480])
        else:
            st.markdown("<div class='aq-panel'><div class='aq-kicker'>GROUNDED ANSWERS</div><h4>Ask. Verify. Explore.</h4><p class='aq-small'>AQUILUME retrieves relevant passages and keeps source locations visible so users can verify each answer.</p></div>", unsafe_allow_html=True)

    st.divider()
    st.markdown("### Document processing stats")
    stat_a, stat_b, stat_c, stat_d = st.columns(4)
    stat_a.metric("Documents uploaded", len(active_files))
    stat_b.metric("Passages indexed", idx.get("chunks", 0))
    stat_c.metric("Extracted characters", f"{idx.get('characters', 0):,}")
    stat_d.metric("Semantic indexing", "Ready" if idx.get("semantic") else ("Local hybrid" if idx.get("chunks") else "Not built"))
    st.caption(
        f"Retrieval: {idx.get('retrieval_mode', 'Not configured')} · "
        f"Last index build: {idx.get('indexed_at', 'Not yet indexed')}"
    )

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
        render_voice_question("search", llm_provider, top_k)
        if ask:
            try:
                with st.spinner("Retrieving evidence and preparing the answer…"):
                    run_rag_question(question, llm_provider, top_k)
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
            render_answer_speech(result["answer"])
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
    st.markdown("**Privacy for this prototype:** uploaded document bytes, extracted passages and conversation history are kept in the active Streamlit session's memory. The app does not write uploaded files to its own permanent document store. A model provider receives the question and retrieved excerpts when generation or semantic embeddings are enabled. When voice input is used, the recorded WAV is sent to Gemini for transcription before the recognised question enters the RAG pipeline. Spoken-answer playback uses the browser's built-in speech synthesis. Do not upload confidential customer data to a public demo until access control, retention, provider agreements and deployment security have been reviewed.")

st.markdown("<div style='margin-top:2rem;padding-top:1rem;border-top:1px solid #e3eaf2;color:#64748b;font-size:.76rem'>AQUILUME · Knowledge Intelligence Studio · Demonstration prototype · Verify source evidence before operational decisions.</div>", unsafe_allow_html=True)

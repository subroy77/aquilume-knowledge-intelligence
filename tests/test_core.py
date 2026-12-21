from pathlib import Path
import sys, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aquilume.parsers import parse_document
from aquilume.chunking import make_chunks
from aquilume.retrieval import HybridRetriever
from aquilume.rag import answer_question
from aquilume.providers import LLMProvider


def load_sample_documents():
    pack = ROOT / "sample_data" / "AQUILUME_Frozen_Foods_Sample_Pack.zip"
    docs = []
    with zipfile.ZipFile(pack) as z:
        for name in z.namelist():
            if name.endswith("/"):
                continue
            docs.append(parse_document(Path(name).name, z.read(name)))
    return docs


def test_all_sample_file_types_parse():
    docs = load_sample_documents()
    assert len(docs) == 6
    assert {d.file_type for d in docs} >= {"PDF", "DOCX", "XLSX", "CSV", "LOG", "TEXT"}
    assert all(d.character_count > 0 for d in docs)


def test_chunk_and_retrieve_freezer_evidence():
    chunks = make_chunks(load_sample_documents())
    assert len(chunks) >= 6
    retriever = HybridRetriever(chunks)
    hits = retriever.search("At 13:04 what telemetry was recorded for AST-FRZ-01 and which batch was active?", top_k=6)
    joined = "\n".join(h.chunk.text for h in hits).lower()
    assert "freezer" in joined or "vibration" in joined
    assert any(h.chunk.filename.endswith(".log") for h in hits[:6])


def test_local_answer_has_source_markers():
    chunks = make_chunks(load_sample_documents())
    retriever = HybridRetriever(chunks)
    answer, hits, engine = answer_question(
        "What should operators do when a freezer shows rising current and vibration?",
        retriever,
        LLMProvider("Local extractive"),
        top_k=5,
    )
    assert hits
    assert "[S" in answer
    assert engine == "Local hybrid retrieval"


def test_unknown_query_returns_no_unsupported_claim():
    chunks = make_chunks(load_sample_documents())
    retriever = HybridRetriever(chunks)
    answer, hits, _ = answer_question("What is the CEO's home address?", retriever, LLMProvider("Local extractive"))
    assert "couldn't find" in answer.lower() or "evidence preview" in answer.lower()


if __name__ == "__main__":
    for test in [test_all_sample_file_types_parse, test_chunk_and_retrieve_freezer_evidence, test_local_answer_has_source_markers, test_unknown_query_returns_no_unsupported_claim]:
        test()
        print(f"PASS: {test.__name__}")

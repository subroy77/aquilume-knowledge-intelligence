from pathlib import Path
import sys, zipfile
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aquilume.parsers import parse_document
from aquilume.chunking import make_chunks
from aquilume.retrieval import HybridRetriever

pack = ROOT / "sample_data" / "AQUILUME_Frozen_Foods_Sample_Pack.zip"
docs=[]
with zipfile.ZipFile(pack) as z:
    for name in z.namelist():
        if name.endswith('/'):
            continue
        doc=parse_document(Path(name).name, z.read(name))
        docs.append(doc)
        print(f"PASS parse: {Path(name).name} -> {doc.file_type}, {doc.character_count} characters, {len(doc.sections)} sections")
chunks=make_chunks(docs)
retriever=HybridRetriever(chunks)
for query in [
    "Which batch is associated with the freezer warning?",
    "What is the illustrative pasteurisation holding time?",
    "What action is required when freezer current and vibration rise?",
    "Which batch quantity is recorded for B-2402?",
]:
    hits=retriever.search(query, top_k=4)
    assert hits, f"No retrieval hits for: {query}"
    print(f"PASS retrieval: {query} -> {hits[0].chunk.filename} ({hits[0].chunk.locator})")
print(f"\nPREFLIGHT OK: {len(docs)} documents, {len(chunks)} chunks")

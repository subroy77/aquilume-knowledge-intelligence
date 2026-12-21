from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Optional

from .chunking import DocumentChunk

TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:-]*")
STOPWORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "i", "in", "is", "it", "of", "on", "or", "that", "the", "their", "this", "to", "was", "what", "when", "where", "which", "who", "with", "does", "do", "did", "should", "could", "would", "the", "about", "associated", "happened"}


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(text):
        token = raw.lower()
        if token not in STOPWORDS:
            tokens.append(token)
        # Split common telemetry field names and identifier fragments so a query
        # for "current" can match a log field such as "current_a".
        tokens.extend(part for part in re.split(r"[_:/.-]+", token) if len(part) > 1 and part not in STOPWORDS)
    return tokens


@dataclass
class RetrievedChunk:
    chunk: DocumentChunk
    score: float
    keyword_score: float
    dense_score: Optional[float] = None


class HybridRetriever:
    """Lightweight BM25 + TF-IDF retrieval; optionally fuses dense API embeddings."""

    def __init__(self, chunks: list[DocumentChunk], embeddings: Optional[list[list[float]]] = None):
        if not chunks:
            raise ValueError("Cannot build an index without document chunks.")
        self.chunks = chunks
        self.tokenized = [tokenize(c.text) for c in chunks]
        self.doc_lens = [len(t) for t in self.tokenized]
        self.avgdl = sum(self.doc_lens) / max(1, len(self.doc_lens))
        self.term_freqs = [Counter(t) for t in self.tokenized]
        self.doc_freqs: Counter[str] = Counter()
        for tokens in self.tokenized:
            self.doc_freqs.update(set(tokens))
        self.vocab_idf = {
            term: math.log(1 + (len(chunks) + 1) / (df + 1))
            for term, df in self.doc_freqs.items()
        }
        self.tfidf_vectors = [self._tfidf_vector(tf) for tf in self.term_freqs]
        self.tfidf_norms = [math.sqrt(sum(v * v for v in vec.values())) for vec in self.tfidf_vectors]
        self.embeddings = embeddings
        if self.embeddings is not None and len(self.embeddings) != len(chunks):
            raise ValueError("Embedding count does not match chunk count.")
        if self.embeddings is not None:
            dim = len(self.embeddings[0])
            if any(len(v) != dim for v in self.embeddings):
                raise ValueError("Embedding dimensions are inconsistent.")

    def _tfidf_vector(self, tf: Counter[str]) -> dict[str, float]:
        total = max(1, sum(tf.values()))
        return {
            term: (1 + math.log(count)) * self.vocab_idf.get(term, 0.0) * (1 / math.sqrt(total))
            for term, count in tf.items()
        }

    def _bm25(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[float]:
        terms = tokenize(query)
        scores = [0.0] * len(self.chunks)
        n_docs = len(self.chunks)
        for term in terms:
            df = self.doc_freqs.get(term, 0)
            if df == 0:
                continue
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            for idx, tf_map in enumerate(self.term_freqs):
                tf = tf_map.get(term, 0)
                if not tf:
                    continue
                dl = self.doc_lens[idx]
                denom = tf + k1 * (1 - b + b * dl / max(self.avgdl, 1))
                scores[idx] += idf * (tf * (k1 + 1)) / denom
        return scores

    @staticmethod
    def _normalize(scores: list[float]) -> list[float]:
        if not scores:
            return []
        lo, hi = min(scores), max(scores)
        if hi - lo < 1e-12:
            return [0.0] * len(scores)
        return [(x - lo) / (hi - lo) for x in scores]

    def _tfidf_scores(self, query: str) -> list[float]:
        q_vec = self._tfidf_vector(Counter(tokenize(query)))
        q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
        scores = []
        for d_vec, d_norm in zip(self.tfidf_vectors, self.tfidf_norms):
            if not q_norm or not d_norm:
                scores.append(0.0)
                continue
            dot = sum(value * d_vec.get(term, 0.0) for term, value in q_vec.items())
            scores.append(dot / (q_norm * d_norm))
        return scores

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        if len(a) != len(b):
            return -1.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if not na or not nb:
            return 0.0
        return dot / (na * nb)

    def search(self, query: str, top_k: int = 6, query_embedding: Optional[list[float]] = None) -> list[RetrievedChunk]:
        if not query.strip():
            return []
        bm25 = self._normalize(self._bm25(query))
        tfidf = self._normalize(self._tfidf_scores(query))
        lexical = [0.58 * a + 0.42 * b for a, b in zip(bm25, tfidf)]
        dense = None
        if self.embeddings is not None and query_embedding is not None:
            dense = [self._cosine(v, query_embedding) for v in self.embeddings]
            # Shift cosine to [0,1], preserving the relative semantic ordering.
            dense = [(x + 1.0) / 2.0 for x in dense]
            final = [0.55 * lexical[i] + 0.45 * dense[i] for i in range(len(lexical))]
        else:
            final = lexical
        order = sorted(range(len(final)), key=lambda i: final[i], reverse=True)[:max(1, top_k)]
        return [RetrievedChunk(
            chunk=self.chunks[i], score=float(final[i]), keyword_score=float(lexical[i]),
            dense_score=float(dense[i]) if dense is not None else None,
        ) for i in order]

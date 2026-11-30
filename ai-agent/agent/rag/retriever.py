"""Deterministic, lightweight BM25 and TF-IDF retriever without external heavy dependencies."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple
from agent.rag.chunker import DocumentChunk


@dataclass(frozen=True)
class RetrievalResult:
    chunk: DocumentChunk
    score: float


class BM25Retriever:
    """Okapi BM25 ranking algorithm implemented in pure Python."""

    def __init__(self, chunks: List[DocumentChunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.doc_len: List[int] = []
        self.avg_doc_len: float = 0.0
        self.doc_freqs: Dict[str, int] = Counter()
        self.term_freqs: List[Counter] = []
        self._build_index()

    STOPWORDS = {
        "a", "an", "the", "and", "or", "of", "to", "in", "on", "at", "by", "for",
        "with", "about", "against", "between", "into", "through", "during", "before",
        "after", "above", "below", "from", "up", "down", "is", "are", "was", "were",
        "be", "been", "being", "have", "has", "had", "do", "does", "did", "doing",
        "not", "that", "this", "these", "those", "it", "its", "as", "if", "each",
        "first", "then", "finally", "both", "either", "neither", "using", "use"
    }

    @classmethod
    def tokenize(cls, text: str) -> List[str]:
        # Lowercase, extract terms, and filter common English stopwords
        raw_tokens = re.findall(r"\b[a-zA-Z0-9_\-\./#]{2,}\b", text.lower())
        return [t for t in raw_tokens if t not in cls.STOPWORDS]

    def _build_index(self) -> None:
        total_len = 0
        for chunk in self.chunks:
            tokens = self.tokenize(chunk.content)
            tf = Counter(tokens)
            self.term_freqs.append(tf)
            self.doc_len.append(len(tokens))
            total_len += len(tokens)
            for token in tf.keys():
                self.doc_freqs[token] += 1

        self.avg_doc_len = total_len / max(1, len(self.chunks))

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.01) -> List[RetrievalResult]:
        query_tokens = self.tokenize(query)
        if not query_tokens:
            return []

        num_docs = len(self.chunks)
        scores: List[float] = [0.0] * num_docs

        for token in query_tokens:
            if token not in self.doc_freqs:
                continue
            df = self.doc_freqs[token]
            # Standard BM25 IDF formulation with floor
            idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
            idf = max(0.001, idf)

            for i in range(num_docs):
                tf = self.term_freqs[i].get(token, 0)
                if tf == 0:
                    continue
                doc_len = self.doc_len[i]
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / max(1.0, self.avg_doc_len)))
                scores[i] += idf * (numerator / denominator)

        # Rank and filter top_k
        scored_indices = sorted(range(num_docs), key=lambda i: scores[i], reverse=True)
        results: List[RetrievalResult] = []
        seen_docs = set()

        for idx in scored_indices:
            score = scores[idx]
            if score < min_score:
                break
            chunk = self.chunks[idx]
            # Avoid duplicate chunks from the same doc if enough docs exist
            if chunk.doc_id in seen_docs and len(seen_docs) < len(self.chunks):
                continue
            seen_docs.add(chunk.doc_id)
            results.append(RetrievalResult(chunk=chunk, score=round(score, 4)))
            if len(results) >= top_k:
                break

        return results

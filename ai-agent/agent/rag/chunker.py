"""Text chunker preserving provenance and context."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List
from agent.rag.document_loader import RawDocument


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    doc_id: str
    source: str
    category: str
    content: str
    chunk_index: int


class TextChunker:
    """Splits documents into overlapping chunks by word/token count or sentences."""

    def __init__(self, chunk_size: int = 200, chunk_overlap: int = 40) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(self, doc: RawDocument) -> List[DocumentChunk]:
        words = doc.content.split()
        if not words:
            return []

        chunks: List[DocumentChunk] = []
        start = 0
        idx = 0

        while start < len(words):
            end = min(start + self.chunk_size, len(words))
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)

            chunk = DocumentChunk(
                chunk_id=f"{doc.doc_id}_c{idx}",
                doc_id=doc.doc_id,
                source=doc.source,
                category=doc.category,
                content=chunk_text,
                chunk_index=idx,
            )
            chunks.append(chunk)

            if end >= len(words):
                break
            start += max(1, self.chunk_size - self.chunk_overlap)
            idx += 1

        return chunks

    def chunk_documents(self, docs: List[RawDocument]) -> List[DocumentChunk]:
        all_chunks: List[DocumentChunk] = []
        for doc in docs:
            all_chunks.extend(self.chunk_document(doc))
        return all_chunks

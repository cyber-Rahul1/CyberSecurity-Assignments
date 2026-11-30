"""Formats retrieved context into non-intrusive prompt additions with source attribution."""

from __future__ import annotations

from typing import List
from agent.rag.retriever import RetrievalResult


class ContextBuilder:
    """Formats retrieved chunks with citations without leaking or conflicting with tool schemas."""

    HEADER = (
        "\n--- RELEVANT SECURITY REFERENCE CONTEXT ---\n"
        "Use the verified domain knowledge below when formulating your plan or response. "
        "Always cite the Source-ID when applying this information.\n"
    )
    FOOTER = "\n--- END CONTEXT ---\n"

    def __init__(self, max_context_chars: int = 1500) -> None:
        self.max_context_chars = max_context_chars

    def build_context_block(self, results: List[RetrievalResult]) -> str:
        if not results:
            return ""

        context_lines: List[str] = [self.HEADER]
        total_chars = len(self.HEADER) + len(self.FOOTER)

        for res in results:
            chunk = res.chunk
            entry = f"[{chunk.chunk_id}] (Source: {chunk.source}):\n{chunk.content}\n"
            if total_chars + len(entry) > self.max_context_chars and len(context_lines) > 1:
                break
            context_lines.append(entry)
            total_chars += len(entry)

        context_lines.append(self.FOOTER)
        return "\n".join(context_lines)

    def inject_context(self, user_prompt: str, results: List[RetrievalResult]) -> str:
        context_block = self.build_context_block(results)
        if not context_block:
            return user_prompt
        return f"{context_block}\nUser Objective: {user_prompt}"

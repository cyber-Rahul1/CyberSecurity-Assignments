"""Enhanced RAG pipeline integrating BM25 with intent routing and strict threshold filtering."""

from __future__ import annotations

from typing import List, Optional
from agent.rag.chunker import DocumentChunk, TextChunker
from agent.rag.context_builder import ContextBuilder
from agent.rag.document_loader import DocumentLoader, RawDocument
from agent.rag.intent_router import SecurityIntentClassifier
from agent.rag.retriever import BM25Retriever, RetrievalResult


class EnhancedRAGPipeline:
    """Selective RAG system that prevents injecting distractor tokens on generic or non-security queries."""

    def __init__(
        self,
        retriever: Optional[BM25Retriever] = None,
        context_builder: Optional[ContextBuilder] = None,
        min_relevance_score: float = 3.0,
        top_k: int = 2,
    ) -> None:
        if retriever is None:
            loader = DocumentLoader()
            docs = loader.load_curated_knowledge()
            chunker = TextChunker(chunk_size=120, chunk_overlap=25)
            chunks = chunker.chunk_documents(docs)
            retriever = BM25Retriever(chunks)

        self.retriever = retriever
        self.context_builder = context_builder or ContextBuilder(max_context_chars=1200)
        self.intent_classifier = SecurityIntentClassifier()
        self.min_relevance_score = min_relevance_score
        self.top_k = top_k

    def retrieve(self, query: str) -> List[RetrievalResult]:
        is_security, cat = self.intent_classifier.classify_intent(query)
        if not is_security:
            return []

        raw_results = self.retriever.retrieve(query, top_k=self.top_k, min_score=self.min_relevance_score)

        # Context alignment: If the primary detected intent is Juice Shop / web challenge,
        # prevent injecting unrelated domain chunks (such as Active Directory / AS-REP roasting)
        if "juice" in cat.lower() or "shop" in cat.lower():
            filtered = [r for r in raw_results if r.chunk.category in {"juice_shop", "web_security"}]
            if filtered:
                return filtered

        return raw_results

    def augment_prompt(self, user_prompt: str) -> str:
        results = self.retrieve(user_prompt)
        if not results:
            return user_prompt
        return self.context_builder.inject_context(user_prompt, results)

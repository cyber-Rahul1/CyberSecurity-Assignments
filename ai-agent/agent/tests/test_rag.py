"""Unit tests for the RAG pipeline."""

import sys
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.rag.chunker import TextChunker
from agent.rag.context_builder import ContextBuilder
from agent.rag.document_loader import DocumentLoader, RawDocument
from agent.rag.retriever import BM25Retriever


class TestRAGPipeline(unittest.TestCase):
    def test_document_loader_curated(self):
        loader = DocumentLoader()
        docs = loader.load_curated_knowledge()
        self.assertGreaterEqual(len(docs), 5)
        ids = [d.doc_id for d in docs]
        self.assertIn("juice_shop_scoreboard", ids)
        self.assertIn("asrep_roasting", ids)

    def test_chunker_basic(self):
        doc = RawDocument(
            doc_id="test_doc",
            source="test://path",
            category="test",
            content="This is a test document with several words intended to test chunking logic properly.",
        )
        chunker = TextChunker(chunk_size=5, chunk_overlap=2)
        chunks = chunker.chunk_document(doc)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0].doc_id, "test_doc")
        self.assertEqual(chunks[0].chunk_index, 0)

    def test_retriever_bm25_relevance(self):
        loader = DocumentLoader()
        docs = loader.load_curated_knowledge()
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        chunks = chunker.chunk_documents(docs)

        retriever = BM25Retriever(chunks)
        results = retriever.retrieve("How do I find the score-board challenge in Juice Shop?", top_k=2)

        self.assertGreater(len(results), 0)
        self.assertGreater(results[0].score, 0)
        self.assertIn("score-board", results[0].chunk.content.lower())

    def test_retriever_asrep_roasting(self):
        loader = DocumentLoader()
        docs = loader.load_curated_knowledge()
        chunker = TextChunker()
        chunks = chunker.chunk_documents(docs)

        retriever = BM25Retriever(chunks)
        results = retriever.retrieve("What is AS-REP roasting Kerberos preauthentication?", top_k=1)

        self.assertEqual(len(results), 1)
        content = results[0].chunk.content.lower()
        self.assertTrue("dont_req_preauth" in content or "preauthentication" in content)

    def test_context_builder_injection(self):
        loader = DocumentLoader()
        docs = loader.load_curated_knowledge()
        chunker = TextChunker()
        chunks = chunker.chunk_documents(docs)
        retriever = BM25Retriever(chunks)

        results = retriever.retrieve("acquisitions.md confidential document ftp", top_k=1)
        builder = ContextBuilder(max_context_chars=1000)

        injected = builder.inject_context("Find the confidential file", results)
        self.assertIn("RELEVANT SECURITY REFERENCE CONTEXT", injected)
        self.assertIn("acquisitions.md", injected)
        self.assertIn("Find the confidential file", injected)


if __name__ == "__main__":
    unittest.main()

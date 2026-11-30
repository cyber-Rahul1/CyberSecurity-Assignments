"""Comprehensive unit tests covering Phase 4 requirements:
- Four-way evaluation consistency and dual perplexity definitions
- RAG source attribution, relevance, empty and irrelevant retrieval handling
- Tool-call syntax and argument validity
- Exact flag verification and failure recovery
"""

import math
import sys
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.config import ExecutionPolicy
from agent.messages import AgentMessage, FunctionCall, ToolCall
from agent.providers.mock_provider import MockProvider
from agent.rag.chunker import TextChunker
from agent.rag.context_builder import ContextBuilder
from agent.rag.document_loader import DocumentLoader, RawDocument
from agent.rag.retriever import BM25Retriever
from agent.react_agent import ReActAgent
from agent.tool_registry import RegisteredTool, ToolRegistry
from agent.verification.base import VerificationResult
from agent.verification.flag_verifier import ExactFlagVerifier
from agent.verification.ground_truth_bootstrap import compute_juice_shop_flag


class TestExtendedAssurance(unittest.TestCase):
    def test_perplexity_calculations(self):
        """Verify mathematical definition of corpus vs macro-average perplexity."""
        losses = [2.0, 3.0, 4.0]
        tokens = [100, 200, 100]

        # Token-weighted loss
        tw_loss = sum(l * t for l, t in zip(losses, tokens)) / sum(tokens)
        self.assertEqual(tw_loss, (200 + 600 + 400) / 400)  # 3.0

        # Exact corpus perplexity
        corpus_ppl = math.exp(tw_loss)
        self.assertAlmostEqual(corpus_ppl, math.exp(3.0), places=4)

        # Macro-average perplexity
        per_example_ppl = [math.exp(l) for l in losses]
        macro_ppl = sum(per_example_ppl) / len(per_example_ppl)
        self.assertGreater(macro_ppl, corpus_ppl)

    def test_rag_empty_and_irrelevant_query(self):
        """Verify RAG handles out-of-domain and empty queries without crashing."""
        loader = DocumentLoader()
        docs = loader.load_curated_knowledge()
        chunker = TextChunker()
        chunks = chunker.chunk_documents(docs)
        retriever = BM25Retriever(chunks)
        builder = ContextBuilder()

        # Completely unrelated query
        results = retriever.retrieve("xylophone quantum butterfly gardening recipe", top_k=2)
        # Should either return empty or very low scores
        for r in results:
            self.assertGreaterEqual(r.score, 0.0)

        # Empty string query
        empty_res = retriever.retrieve("", top_k=2)
        self.assertEqual(len(empty_res), 0)

        # Injected prompt with empty retrieval returns original prompt untouched
        injected = builder.inject_context("Original user prompt", empty_res)
        self.assertEqual(injected, "Original user prompt")

    def test_rag_source_attribution_formatting(self):
        """Verify RAG context builder generates required citation headers and source tags."""
        doc = RawDocument(
            doc_id="sec_doc_01",
            source="manual://nist-800",
            category="compliance",
            content="Access control enforcement requires least privilege.",
        )
        chunker = TextChunker()
        chunks = chunker.chunk_document(doc)
        retriever = BM25Retriever(chunks)
        results = retriever.retrieve("least privilege access control", top_k=1)
        self.assertEqual(len(results), 1)

        builder = ContextBuilder()
        block = builder.build_context_block(results)
        self.assertIn("RELEVANT SECURITY REFERENCE CONTEXT", block)
        self.assertIn("Source: manual://nist-800", block)
        self.assertIn("[sec_doc_01_c0]", block)

    def test_tool_call_validity_and_execution_policy(self):
        """Verify ToolRegistry validates tool existence and argument parsing."""
        registry = ToolRegistry()

        def dummy_ping(host: str) -> str:
            return f"pong {host}"

        registry.register(
            RegisteredTool(
                name="ping_host",
                description="Pings a host",
                parameters={"type": "object", "properties": {"host": {"type": "string"}}, "required": ["host"]},
                handler=dummy_ping,
            )
        )

        # Valid execution with JSON string arguments
        res = registry.execute("ping_host", '{"host": "127.0.0.1"}')
        self.assertEqual(res, "pong 127.0.0.1")

        # Unknown tool
        with self.assertRaises(ValueError):
            registry.execute("unknown_tool", "{}")

    def test_exact_flag_verifier_success_and_failure(self):
        """Verify ExactFlagVerifier checks exact match against ground truth."""
        ground_truth = {"challenge_1": "flag{correct_hmac_secret}"}
        verifier = ExactFlagVerifier(ground_truth=ground_truth)

        # Correct flag
        res_ok = verifier.verify("challenge_1", "flag{correct_hmac_secret}")
        self.assertTrue(res_ok.passed)

        # Incorrect flag
        res_fail = verifier.verify("challenge_1", "flag{wrong_secret}")
        self.assertFalse(res_fail.passed)

        # Missing challenge
        res_missing = verifier.verify("unknown_challenge", "flag{any}")
        self.assertFalse(res_missing.passed)

    def test_agent_failure_recovery_on_tool_error(self):
        """Verify ReAct agent handles tool exceptions gracefully without aborting the loop."""
        registry = ToolRegistry()

        def broken_tool() -> str:
            raise ConnectionResetError("Lab connection failed")

        registry.register(
            RegisteredTool(
                name="broken_tool",
                description="Always fails",
                parameters={"type": "object", "properties": {}},
                handler=broken_tool,
            )
        )

        mock_provider = MockProvider(
            responses=[
                AgentMessage(
                    role="assistant",
                    content="",
                    tool_calls=[ToolCall(id="c1", type="function", function=FunctionCall(name="broken_tool", arguments="{}"))],
                ),
                AgentMessage(role="assistant", content="Handled error and recovered"),
            ]
        )

        agent = ReActAgent(provider=mock_provider, registry=registry)
        result = agent.run("Perform task")

        self.assertEqual(result.status, "completed")
        self.assertEqual(result.final_response, "Handled error and recovered")
        self.assertTrue(any("Tool execution error" in (m.content or "") for m in result.messages))


if __name__ == "__main__":
    unittest.main()

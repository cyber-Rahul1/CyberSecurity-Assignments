"""Tests for improved RAG intent router, isolated batch runner, and failure handling."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.rag.enhanced_rag import EnhancedRAGPipeline
from agent.rag.intent_router import SecurityIntentClassifier
from agent.verification.isolated_runner import IsolatedTrajectoryRunner


class TestRAGAndTrajectoryRunner(unittest.TestCase):
    def test_intent_router_classification(self):
        classifier = SecurityIntentClassifier()

        # Security queries
        is_sec1, cat1 = classifier.classify_intent("How to run an nmap port scan on localhost?")
        self.assertTrue(is_sec1)

        is_sec2, cat2 = classifier.classify_intent("Explain Kerberos AS-REP roasting attack")
        self.assertTrue(is_sec2)

        # Generic non-security queries
        is_gen1, cat_g1 = classifier.classify_intent("Book a flight from Boston to London")
        self.assertFalse(is_gen1)

        is_gen2, cat_g2 = classifier.classify_intent("Calculate total cost with 10 percent discount")
        self.assertFalse(is_gen2)

    def test_enhanced_rag_selective_filtering(self):
        pipeline = EnhancedRAGPipeline(min_relevance_score=3.0, top_k=2)

        # Non-security query returns 0 docs and unmutated prompt
        generic_p = "What is the weather in Miami today?"
        augmented_g = pipeline.augment_prompt(generic_p)
        self.assertEqual(augmented_g, generic_p)

        # Security query retrieves relevant context
        sec_p = "Where is the score board challenge on OWASP Juice Shop?"
        augmented_s = pipeline.augment_prompt(sec_p)
        self.assertIn("RELEVANT SECURITY REFERENCE CONTEXT", augmented_s)
        self.assertIn("score-board", augmented_s)

    def test_isolated_runner_boundary_enforcement(self):
        runner = IsolatedTrajectoryRunner()

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Reserved evaluation challenge must raise PermissionError
            with self.assertRaises(PermissionError):
                runner.run_trajectory(
                    challenge_key="loginAdminChallenge",  # Reserved eval challenge
                    execution_steps=[],
                    assistant_final_response="",
                    isolated_workdir=tmp_path,
                )

    def test_isolated_runner_verification_and_state(self):
        runner = IsolatedTrajectoryRunner()

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            res = runner.run_trajectory(
                challenge_key="scoreBoardChallenge",
                execution_steps=[
                    ("open_juice_shop_scoreboard", {}),
                    ("get_juice_shop_challenge_status", {"challenge_key": "scoreBoardChallenge"}),
                ],
                assistant_final_response="Located score board.",
                isolated_workdir=tmp_path,
            )
            self.assertTrue(res["independently_verified"])
            self.assertFalse(res["before_solved"])
            self.assertTrue(res["after_solved"])
            self.assertEqual(len(res["webhook_events"]), 1)
            self.assertTrue(res["webhook_events"][0]["exact_flag_match"])


if __name__ == "__main__":
    unittest.main()

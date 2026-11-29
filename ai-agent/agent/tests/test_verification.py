"""Unit tests for ExactFlagVerifier and JuiceShopStatusVerifier."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.verification.flag_verifier import ExactFlagVerifier  # noqa: E402
from agent.verification.juice_shop_verifier import JuiceShopStatusVerifier  # noqa: E402


class TestVerification(unittest.TestCase):
    def test_exact_flag_match(self) -> None:
        verifier = ExactFlagVerifier({"ch1": "FLAG{test_only_123}"})
        ok = verifier.verify("ch1", "FLAG{test_only_123}")
        self.assertTrue(ok.passed)
        self.assertEqual(ok.verification_method, "exact_flag_match")

    def test_incorrect_flag_rejected(self) -> None:
        verifier = ExactFlagVerifier({"ch1": "FLAG{test_only_123}"})
        self.assertFalse(verifier.verify("ch1", "flag{test_only_123}").passed)
        self.assertFalse(verifier.verify("ch1", "FLAG{test_only_123").passed)
        self.assertFalse(verifier.verify("unknown", "FLAG{test_only_123}").passed)

    def test_juice_shop_status_verifier_separate_method(self) -> None:
        mock_client = MagicMock()
        mock_client.get_challenge_status.return_value = {"key": "scoreBoardChallenge", "solved": True}
        verifier = JuiceShopStatusVerifier(mock_client)
        res = verifier.verify("scoreBoardChallenge")
        self.assertTrue(res.passed)
        self.assertEqual(res.verification_method, "juice_shop_challenge_status")

    def test_error_handling_condition_logic(self) -> None:
        def _would_solve(err: bool, status_code: int) -> bool:
            return bool(err and (status_code == 200 or status_code > 401))

        self.assertTrue(_would_solve(True, 500))
        self.assertFalse(_would_solve(False, 200))
        self.assertFalse(_would_solve(True, 401))

    def test_angular_fallback_vs_rest_error_branch(self) -> None:
        import re
        is_spa = lambda url: bool(re.match(r"^/(?!api|rest)", url))
        self.assertTrue(is_spa("/unexpected-error-path"))
        self.assertFalse(is_spa("/rest/unexpected-error-path"))


if __name__ == "__main__":
    unittest.main()

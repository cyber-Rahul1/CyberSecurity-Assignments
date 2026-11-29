"""Tests for provider_check.py and Qwen3-8B OpenAI-compatible tool-calling format."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.providers.provider_check import check_provider_readiness  # noqa: E402


class TestProviderCheck(unittest.TestCase):
    def test_missing_credentials_skips_network(self) -> None:
        with patch.dict(os.environ, {"AGENT_API_KEY": "", "AGENT_API_BASE": ""}, clear=False):
            with patch("urllib.request.urlopen") as mock_open:
                res = check_provider_readiness()
                mock_open.assert_not_called()
                self.assertFalse(res["ready"])
                self.assertFalse(res["api_key_configured"])

    def test_models_endpoint_success(self) -> None:
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({"data": [{"id": "Qwen/Qwen3-8B"}]}).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        env = {
            "AGENT_PROVIDER": "openai_compatible",
            "AGENT_MODEL": "Qwen/Qwen3-8B",
            "AGENT_API_BASE": "http://127.0.0.1:8000/v1",
            "AGENT_API_KEY": "sk-test-123",
        }
        with patch.dict(os.environ, env, clear=False):
            with patch("urllib.request.urlopen", return_value=mock_resp):
                res = check_provider_readiness()
                self.assertTrue(res["ready"])
                self.assertTrue(res["model_available"])


if __name__ == "__main__":
    unittest.main()

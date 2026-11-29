"""Unit tests for JuiceShopClient local-host and redirect restrictions."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.tools.juice_shop_client import JuiceShopClient, _NoExternalRedirectHandler  # noqa: E402


class TestJuiceShopClient(unittest.TestCase):
    def test_rejects_external_host(self) -> None:
        with self.assertRaises(PermissionError):
            JuiceShopClient(base_url="https://demo.owasp-juice.shop")

    def test_rejects_external_redirect(self) -> None:
        handler = _NoExternalRedirectHandler(("localhost", "127.0.0.1"))
        with self.assertRaises(PermissionError):
            handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example.com/")

    def test_parses_challenges_list(self) -> None:
        client = JuiceShopClient(base_url="http://127.0.0.1:3000")
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "status": "success",
            "data": [{"key": "scoreBoardChallenge", "name": "Score Board", "solved": False}],
        }).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        with patch.object(client._opener, "open", return_value=mock_resp):
            challenges = client.list_challenges()
            self.assertEqual(len(challenges), 1)
            self.assertEqual(challenges[0]["key"], "scoreBoardChallenge")


if __name__ == "__main__":
    unittest.main()

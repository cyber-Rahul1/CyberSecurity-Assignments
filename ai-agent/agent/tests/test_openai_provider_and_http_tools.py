"""Unit tests for OpenAICompatibleProvider, restricted HTTP tools, and challenge manifest."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.config import ExecutionPolicy  # noqa: E402
from agent.messages import AgentMessage  # noqa: E402
from agent.providers.base import OpenAICompatibleProvider  # noqa: E402
from agent.tools.juice_shop_client import JuiceShopClient  # noqa: E402


class TestOpenAIProviderAndHTTPTools(unittest.TestCase):
    def test_openai_provider_parses_tool_calls(self) -> None:
        provider = OpenAICompatibleProvider(
            api_base="http://127.0.0.1:8000/v1",
            model_name="Qwen/Qwen3-8B",
            api_key="test-key",
        )
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_abc",
                        "type": "function",
                        "function": {"name": "list_juice_shop_challenges", "arguments": '{"limit": 5}'},
                    }],
                }
            }]
        }).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp

        with patch("urllib.request.urlopen", return_value=mock_resp):
            msg = provider.generate([AgentMessage(role="user", content="List challenges")], [])
            self.assertEqual(msg.role, "assistant")
            self.assertEqual(len(msg.tool_calls), 1)
            self.assertEqual(msg.tool_calls[0].id, "call_abc")

    def test_port_3000_restriction(self) -> None:
        with self.assertRaises(PermissionError):
            JuiceShopClient(base_url="http://127.0.0.1:8080")

    def test_state_changing_request_requires_approval(self) -> None:
        client = JuiceShopClient(
            base_url="http://127.0.0.1:3000",
            policy=ExecutionPolicy(allow_state_changing_requests=False),
        )
        with self.assertRaises(PermissionError):
            client.request("POST", "/rest/user/login", '{"email":"a","password":"b"}')

    def test_challenge_manifest_118_unique_and_isolated(self) -> None:
        manifest = json.loads((AI_AGENT_DIR / "data" / "generated" / "challenge_manifest.json").read_text(encoding="utf-8"))
        splits = manifest["splits"]
        tr = set(splits["training_challenges"])
        va = set(splits["validation_challenges"])
        ev = set(splits["evaluation_challenges"])
        un = set(splits["unallocated_challenges"])
        self.assertEqual(len(tr) + len(va) + len(ev) + len(un), 118)
        self.assertEqual(len(tr & ev), 0)
        self.assertEqual(len(va & ev), 0)
        self.assertEqual(len(tr & va), 0)


if __name__ == "__main__":
    unittest.main()

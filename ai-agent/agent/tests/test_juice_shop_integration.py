"""Read-only integration tests for local OWASP Juice Shop."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.messages import AgentMessage, FunctionCall, ToolCall  # noqa: E402
from agent.providers.mock_provider import MockProvider  # noqa: E402
from agent.react_agent import ReActAgent  # noqa: E402
from agent.tool_registry import ToolRegistry  # noqa: E402
from agent.tools.juice_shop_client import JuiceShopClient  # noqa: E402
from agent.tools.juice_shop_tools import register_juice_shop_tools  # noqa: E402
from agent.trajectory_logger import TrajectoryLogger  # noqa: E402
from agent.verification.juice_shop_verifier import JuiceShopStatusVerifier  # noqa: E402


def _juice_shop_available() -> bool:
    try:
        return JuiceShopClient(base_url="http://127.0.0.1:3000").test_connection()
    except Exception:
        return False


class TestJuiceShopIntegration(unittest.TestCase):
    def test_external_host_rejected(self) -> None:
        with self.assertRaises(PermissionError):
            JuiceShopClient(base_url="https://demo.owasp-juice.shop")

    def test_connection_failure_handling(self) -> None:
        from agent.config import ExecutionPolicy
        client = JuiceShopClient(
            base_url="http://127.0.0.1:39999",
            policy=ExecutionPolicy(allowed_ports=(39999,)),
        )
        with self.assertRaises(Exception):
            client.list_challenges()

    @unittest.skipUnless(_juice_shop_available(), "Local OWASP Juice Shop is not running on 127.0.0.1:3000")
    def test_live_read_only_agent_workflow(self) -> None:
        client = JuiceShopClient(base_url="http://127.0.0.1:3000")
        challenges = client.list_challenges()
        self.assertGreater(len(challenges), 0)

        registry = ToolRegistry()
        register_juice_shop_tools(registry, client)

        provider = MockProvider(
            responses=[
                AgentMessage(
                    role="assistant",
                    tool_calls=[
                        ToolCall(
                            id="call_list_1",
                            function=FunctionCall(
                                name="list_juice_shop_challenges",
                                arguments='{"limit": 10}',
                            ),
                        )
                    ],
                ),
                AgentMessage(
                    role="assistant",
                    content="Retrieved the local Juice Shop challenge list and summarized categories.",
                ),
            ]
        )

        agent = ReActAgent(provider=provider, registry=registry)
        res = agent.run(
            "Retrieve the available challenge list from the local Juice Shop instance and summarize the challenge categories."
        )
        self.assertEqual(res.status, "completed")
        self.assertEqual(res.step_count, 2)

        verifier = JuiceShopStatusVerifier(client)
        first_key = challenges[0]["key"]
        ver_res = verifier.verify(first_key)
        self.assertEqual(ver_res.verification_method, "juice_shop_challenge_status")

        with tempfile.TemporaryDirectory() as tmp:
            logger = TrajectoryLogger(Path(tmp))
            log_path = logger.log(res, "juice_shop", first_key, ver_res)
            self.assertIn("candidates", str(log_path))
            self.assertTrue(log_path.exists())


if __name__ == "__main__":
    unittest.main()

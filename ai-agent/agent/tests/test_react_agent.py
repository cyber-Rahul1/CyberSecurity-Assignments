"""Unit tests for ReActAgent loop and TrajectoryLogger."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.config import ExecutionPolicy  # noqa: E402
from agent.messages import AgentMessage, FunctionCall, ToolCall  # noqa: E402
from agent.providers.mock_provider import MockProvider  # noqa: E402
from agent.react_agent import ReActAgent  # noqa: E402
from agent.tool_registry import RegisteredTool, ToolRegistry  # noqa: E402
from agent.trajectory_logger import TrajectoryLogger  # noqa: E402
from agent.verification.base import VerificationResult  # noqa: E402


class TestReActAgent(unittest.TestCase):
    def _build_registry(self) -> ToolRegistry:
        reg = ToolRegistry()
        reg.register(
            RegisteredTool(
                name="get_status",
                description="Get status",
                parameters={"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]},
                handler=lambda key: {"key": key, "solved": False},
            )
        )
        return reg

    def test_multiturn_tool_call_and_correlation(self) -> None:
        provider = MockProvider(
            responses=[
                AgentMessage(
                    role="assistant",
                    content=None,
                    tool_calls=[
                        ToolCall(
                            id="call_1",
                            function=FunctionCall(name="get_status", arguments='{"key": "scoreBoard"}'),
                        )
                    ],
                ),
                AgentMessage(role="assistant", content="The challenge is currently unsolved."),
            ]
        )
        agent = ReActAgent(provider=provider, registry=self._build_registry())
        res = agent.run("Check scoreBoard status")
        self.assertEqual(res.status, "completed")
        self.assertEqual(res.step_count, 2)
        self.assertEqual(res.messages[3].role, "tool")
        self.assertEqual(res.messages[3].tool_call_id, "call_1")

    def test_step_limit_enforced(self) -> None:
        provider = MockProvider(
            responder=lambda msgs, tools: AgentMessage(
                role="assistant",
                tool_calls=[
                    ToolCall(id="c", function=FunctionCall(name="get_status", arguments='{"key": "a"}'))
                ],
            )
        )
        agent = ReActAgent(
            provider=provider,
            registry=self._build_registry(),
            policy=ExecutionPolicy(max_steps=2),
        )
        res = agent.run("Loop forever")
        self.assertEqual(res.status, "max_steps_reached")
        self.assertEqual(res.step_count, 2)

    def test_trajectory_logger_separates_verified_and_candidates(self) -> None:
        provider = MockProvider(responses=[AgentMessage(role="assistant", content="Done")])
        res = ReActAgent(provider=provider, registry=self._build_registry()).run("Test")
        with tempfile.TemporaryDirectory() as tmp:
            logger = TrajectoryLogger(Path(tmp))
            p_cand = logger.log(
                res,
                "juice_shop",
                "ch1",
                VerificationResult(verification_method="juice_shop_challenge_status", passed=True),
            )
            p_ver = logger.log(
                res,
                "juice_shop",
                "ch1",
                VerificationResult(verification_method="exact_flag_match", passed=True),
            )
            self.assertIn("candidates", str(p_cand))
            self.assertIn("verified", str(p_ver))
            self.assertEqual(json.loads(p_ver.read_text(encoding="utf-8").strip())["execution_status"], "completed")


if __name__ == "__main__":
    unittest.main()

"""Unit tests for ToolRegistry."""

import sys
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.tool_registry import RegisteredTool, ToolRegistry  # noqa: E402


class TestToolRegistry(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = ToolRegistry()
        self.registry.register(
            RegisteredTool(
                name="echo_tool",
                description="Echo a message.",
                parameters={
                    "type": "object",
                    "properties": {"msg": {"type": "string"}},
                    "required": ["msg"],
                },
                handler=lambda msg: {"echo": msg},
            )
        )

    def test_valid_execution(self) -> None:
        out = self.registry.execute("echo_tool", '{"msg": "hello"}')
        self.assertEqual(out, '{"echo": "hello"}')

    def test_unknown_tool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.registry.execute("rm_rf", "{}")

    def test_malformed_json_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.registry.execute("echo_tool", "{bad json")

    def test_missing_required_arg_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.registry.execute("echo_tool", "{}")


if __name__ == "__main__":
    unittest.main()

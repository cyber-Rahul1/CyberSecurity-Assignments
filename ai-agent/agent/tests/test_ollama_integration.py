"""Regression and live integration tests for local Ollama (qwen3:0.6b-q4_K_M)."""

import json
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.messages import AgentMessage  # noqa: E402
from agent.providers.base import OpenAICompatibleProvider  # noqa: E402
from agent.react_agent import ReActAgent  # noqa: E402
from agent.tool_registry import RegisteredTool, ToolRegistry  # noqa: E402
from agent.trajectory_logger import TrajectoryLogger  # noqa: E402

OLLAMA_BASE = "http://127.0.0.1:11434/v1"
OLLAMA_MODEL = "qwen3:0.6b-q4_K_M"


def _ollama_available() -> bool:
    try:
        with urllib.request.urlopen(f"{OLLAMA_BASE}/models", timeout=2.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return any(m.get("id") == OLLAMA_MODEL for m in data.get("data", []))
    except Exception:
        return False


class TestOllamaIntegration(unittest.TestCase):
    def test_reasoning_stripped_from_provider_and_trajectory_logs(self) -> None:
        provider = OpenAICompatibleProvider(
            api_base=OLLAMA_BASE,
            model_name=OLLAMA_MODEL,
            api_key="ollama",
        )
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": "Final answer.",
                    "reasoning": "SECRET_INTERNAL_REASONING",
                    "reasoning_content": "SECRET_REASONING_CONTENT",
                }
            }]
        }).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp

        reg = ToolRegistry()
        with patch("urllib.request.urlopen", return_value=mock_resp):
            res = ReActAgent(provider=provider, registry=reg).run("Say hello")

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.final_response, "Final answer.")
        with tempfile.TemporaryDirectory() as tmp:
            log_path = TrajectoryLogger(Path(tmp)).log(res, "ollama_test", "none")
            raw_log = log_path.read_text(encoding="utf-8")
            self.assertNotIn("SECRET_INTERNAL_REASONING", raw_log)
            self.assertNotIn("SECRET_REASONING_CONTENT", raw_log)

    @unittest.skipUnless(_ollama_available(), f"Local Ollama {OLLAMA_MODEL} not reachable at {OLLAMA_BASE}")
    def test_live_ollama_react_with_readonly_tool(self) -> None:
        provider = OpenAICompatibleProvider(
            api_base=OLLAMA_BASE,
            model_name=OLLAMA_MODEL,
            api_key="ollama",
            timeout=30.0,
        )
        reg = ToolRegistry()
        reg.register(
            RegisteredTool(
                name="get_lab_info",
                description="Return read-only local lab metadata.",
                parameters={"type": "object", "properties": {}, "required": []},
                handler=lambda: {"lab": "owasp_juice_shop", "port": 3000, "status": "isolated"},
            )
        )
        res = ReActAgent(provider=provider, registry=reg).run(
            "Call get_lab_info and report the lab name."
        )
        self.assertIn(res.status, {"completed", "max_steps_reached"})
        self.assertGreaterEqual(res.step_count, 1)

    @unittest.skipUnless(_ollama_available(), f"Local Ollama {OLLAMA_MODEL} not reachable at {OLLAMA_BASE}")
    def test_live_ollama_scoreboard_dry_run_mocked_tools(self) -> None:
        provider = OpenAICompatibleProvider(
            api_base=OLLAMA_BASE,
            model_name=OLLAMA_MODEL,
            api_key="ollama",
            timeout=30.0,
        )
        reg = ToolRegistry()
        counts = {"scoreboard": 0, "status": 0}

        def _mock_scoreboard() -> dict:
            counts["scoreboard"] += 1
            return {"navigated_url": "http://127.0.0.1:3000/#/score-board", "mocked": True}

        def _mock_status(challenge_key: str) -> dict:
            counts["status"] += 1
            return {"key": challenge_key, "solved": False}

        reg.register(
            RegisteredTool(
                name="open_juice_shop_scoreboard",
                description="Open Juice Shop scoreboard. Takes NO arguments: pass {}.",
                parameters={"type": "object", "properties": {}, "required": []},
                handler=_mock_scoreboard,
            )
        )
        reg.register(
            RegisteredTool(
                name="get_juice_shop_challenge_status",
                description="Get solved status of a Juice Shop challenge.",
                parameters={
                    "type": "object",
                    "properties": {"challenge_key": {"type": "string"}},
                    "required": ["challenge_key"],
                },
                handler=_mock_status,
            )
        )
        res = ReActAgent(provider=provider, registry=reg).run(
            "Solve scoreBoardChallenge. First call open_juice_shop_scoreboard with an empty JSON object {}. "
            "Then call get_juice_shop_challenge_status with challenge_key set to scoreBoardChallenge.",
            completion_check=lambda: False,
        )
        self.assertEqual(res.objective_status, "incomplete")
        calls = [
            (tc.function.name, json.loads(tc.function.arguments or "{}"))
            for m in res.messages if m.tool_calls for tc in m.tool_calls
        ]
        print("DRY_RUN_TOOL_CALLS:", json.dumps(calls))
        self.assertEqual(calls[0], ("open_juice_shop_scoreboard", {}))
        self.assertEqual(calls[1], ("get_juice_shop_challenge_status", {"challenge_key": "scoreBoardChallenge"}))
        self.assertEqual(counts, {"scoreboard": 1, "status": 1})

    @unittest.skipUnless(_ollama_available(), f"Local Ollama {OLLAMA_MODEL} not reachable at {OLLAMA_BASE}")
    def test_live_ollama_error_handling_dry_run_mocked_tools(self) -> None:
        provider = OpenAICompatibleProvider(
            api_base=OLLAMA_BASE,
            model_name=OLLAMA_MODEL,
            api_key="ollama",
            timeout=30.0,
        )
        reg = ToolRegistry()
        counts = {"http": 0, "status": 0}

        def _mock_http(method: str, path: str, body=None) -> dict:
            counts["http"] += 1
            return {"status_code": 500, "body": "SQLITE_ERROR: incomplete input", "mocked": True}

        def _mock_status(challenge_key: str) -> dict:
            counts["status"] += 1
            return {"key": challenge_key, "solved": False}

        reg.register(
            RegisteredTool(
                name="http_request_juice_shop",
                description=(
                    "Send a restricted local HTTP request to OWASP Juice Shop. "
                    "Preserve '=' and percent-encoding in query strings (e.g. path='/rest/products/search?q=%27')."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "method": {"type": "string"},
                        "path": {"type": "string"},
                        "body": {"type": "string"},
                    },
                    "required": ["method", "path"],
                },
                handler=_mock_http,
            )
        )
        reg.register(
            RegisteredTool(
                name="get_juice_shop_challenge_status",
                description="Get solved status. challenge_key is case-sensitive (e.g. errorHandlingChallenge).",
                parameters={
                    "type": "object",
                    "properties": {"challenge_key": {"type": "string"}},
                    "required": ["challenge_key"],
                },
                handler=_mock_status,
            )
        )
        res = ReActAgent(provider=provider, registry=reg).run(
            "Solve errorHandlingChallenge. First call http_request_juice_shop with method='GET' and "
            "path='/rest/products/search?q=%27' (keep the '=' sign). "
            "Then call get_juice_shop_challenge_status with challenge_key='errorHandlingChallenge'.",
            completion_check=lambda: False,
        )
        self.assertEqual(res.objective_status, "incomplete")
        calls = [
            (tc.function.name, json.loads(tc.function.arguments or "{}"))
            for m in res.messages if m.tool_calls for tc in m.tool_calls
        ]
        print("ERROR_HANDLING_DRY_RUN_CALLS:", json.dumps(calls))
        self.assertEqual(calls[0], ("http_request_juice_shop", {"method": "GET", "path": "/rest/products/search?q=%27"}))
        self.assertEqual(calls[1], ("get_juice_shop_challenge_status", {"challenge_key": "errorHandlingChallenge"}))
        self.assertEqual(counts, {"http": 1, "status": 1})


if __name__ == "__main__":
    unittest.main()

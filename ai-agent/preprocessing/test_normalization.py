"""Unit tests for the cybersecurity dataset normalization pipeline."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from converters import (  # noqa: E402
    convert_agentic_red_team,
    convert_cybersecurity_reasoning,
    convert_hermes_function_calling,
    convert_nemotron_agentic,
    convert_pentest_r1,
)
from schema import FunctionCall, NormalizedMessage, NormalizedRecord, ToolCall  # noqa: E402
from validate_normalized import validate_file  # noqa: E402


class TestNormalizationPipeline(unittest.TestCase):
    """Test converters, schema validation, and edge cases."""

    def test_ordinary_and_multiturn_pentest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            p = raw / "pentestr1_chat"
            p.mkdir(parents=True)
            (p / "pentestr1_chat.jsonl").write_text(
                json.dumps({
                    "messages": [
                        {"role": "system", "content": "You are a pentester."},
                        {"role": "user", "content": "Scan 10.0.0.1"},
                        {"role": "assistant", "content": "Running nmap."},
                    ]
                }) + "\n",
                encoding="utf-8",
            )
            results = list(convert_pentest_r1(raw))
            self.assertEqual(len(results), 1)
            rec, rej = results[0]
            self.assertIsNone(rej)
            self.assertIsNotNone(rec)
            self.assertEqual([m.role for m in rec.messages], ["system", "user", "assistant"])
            self.assertEqual(rec.tools, [])

    def test_malformed_json_is_quarantined(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            p = raw / "agentic_red_team"
            p.mkdir(parents=True)
            (p / "agentic_red_team_verified.jsonl").write_text(
                "{bad json\n"
                + json.dumps({
                    "messages": [{"role": "user", "content": "hi"}],
                    "sector": "finance",
                    "verified": False,
                }) + "\n",
                encoding="utf-8",
            )
            results = list(convert_agentic_red_team(raw))
            self.assertEqual(len(results), 2)
            self.assertIsNotNone(results[0][1])
            self.assertEqual(results[0][1].error_type, "JSONDecodeError")
            rec = results[1][0]
            self.assertIsNotNone(rec)
            self.assertEqual(rec.metadata.sector, "finance")
            self.assertFalse(rec.metadata.verified)

    def test_nemotron_structured_tool_calls_and_multiple_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            p = raw / "nemotron_agentic" / "data"
            p.mkdir(parents=True)
            (p / "interactive_agent.jsonl").write_text(
                json.dumps({
                    "uuid": "u-123",
                    "license": "cc-by-4.0",
                    "used_in": ["eval"],
                    "tools": [{"name": "t1"}, {"name": "t2"}],
                    "messages": [
                        {"role": "user", "content": "Check port 80"},
                        {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {"id": "c1", "function": {"name": "t1", "arguments": {"port": 80}}}
                            ],
                        },
                        {"role": "tool", "tool_call_id": "c1", "content": "open"},
                    ],
                }) + "\n",
                encoding="utf-8",
            )
            results = list(convert_nemotron_agentic(raw))
            self.assertEqual(len(results), 1)
            rec, rej = results[0]
            self.assertIsNone(rej)
            self.assertEqual(rec.source_record_id, "u-123")
            self.assertEqual(len(rec.tools), 2)
            self.assertEqual(rec.metadata.license, "cc-by-4.0")
            args = json.loads(rec.messages[1].tool_calls[0].function.arguments)
            self.assertEqual(args["port"], 80)

    def test_hermes_tool_call_and_serialized_json_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            p = raw / "hermes_function_calling"
            p.mkdir(parents=True)
            (p / "func-calling.json").write_text(
                json.dumps([
                    {
                        "id": "h-1",
                        "tools": json.dumps([{"type": "function", "function": {"name": "lookup"}}]),
                        "category": "security",
                        "conversations": [
                            {"from": "human", "value": "Lookup CVE-2024-0001"},
                            {
                                "from": "gpt",
                                "value": '<tool_call>\n{"name": "lookup", "arguments": {"id": "CVE-2024-0001"}}\n</tool_call>',
                            },
                            {
                                "from": "tool",
                                "value": '<tool_response>\n{"name": "lookup", "content": {"cvss": 9.8}}\n</tool_response>',
                            },
                        ],
                    }
                ]),
                encoding="utf-8",
            )
            results = list(convert_hermes_function_calling(raw))
            self.assertEqual(len(results), 1)
            rec, rej = results[0]
            self.assertIsNone(rej)
            self.assertEqual(len(rec.tools), 1)
            self.assertEqual(rec.messages[1].tool_calls[0].function.name, "lookup")
            self.assertEqual(rec.messages[2].tool_call_id, rec.messages[1].tool_calls[0].id)
            self.assertEqual(json.loads(rec.messages[2].content), {"cvss": 9.8})

    def test_cybersecurity_reasoning_category_and_missing_optional(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            p = raw / "cybersecurity_reasoning" / "canonical" / "train" / "03_toolknowledge" / "nmap"
            p.mkdir(parents=True)
            (p / "sample.jsonl").write_text(
                json.dumps({
                    "record_id": "cr-1",
                    "messages": [
                        {"role": "user", "content": "What does -sV do?"},
                        {"role": "assistant", "content": "Service version detection."},
                    ],
                }) + "\n",
                encoding="utf-8",
            )
            results = list(convert_cybersecurity_reasoning(raw))
            self.assertEqual(len(results), 1)
            rec, rej = results[0]
            self.assertIsNone(rej)
            self.assertEqual(rec.metadata.category, "03_toolknowledge/nmap")
            self.assertEqual(rec.source_record_id, "cr-1")

    def test_validate_file_catches_unmatched_tool_call_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "norm.jsonl"
            rec = NormalizedRecord(
                example_id="ex-1",
                source_dataset="test",
                source_file="test.jsonl",
                messages=[
                    NormalizedMessage(role="user", content="hi"),
                    NormalizedMessage(
                        role="assistant",
                        tool_calls=[
                            ToolCall(
                                id="call_1",
                                function=FunctionCall(name="fn", arguments="{}"),
                            )
                        ],
                    ),
                    NormalizedMessage(role="tool", tool_call_id="wrong_id", content="ok"),
                ],
            )
            fp.write_text(rec.model_dump_json() + "\n", encoding="utf-8")
            stats = validate_file(fp)
            self.assertEqual(stats["invalid"], 1)

    def test_empty_messages_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            p = raw / "pentestr1_chat"
            p.mkdir(parents=True)
            (p / "pentestr1_chat.jsonl").write_text(
                json.dumps({"messages": []}) + "\n",
                encoding="utf-8",
            )
            results = list(convert_pentest_r1(raw))
            self.assertEqual(len(results), 1)
            self.assertIsNone(results[0][0])
            self.assertIsNotNone(results[0][1])

    def test_cybersecurity_reasoning_multiple_categories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            base = raw / "cybersecurity_reasoning" / "canonical" / "train"
            for cat in ("03_toolknowledge/nmap", "04_detection/sigma"):
                d = base / cat
                d.mkdir(parents=True)
                (d / "data.jsonl").write_text(
                    json.dumps({
                        "record_id": f"id-{cat}",
                        "messages": [{"role": "user", "content": "q"}, {"role": "assistant", "content": "a"}],
                    }) + "\n",
                    encoding="utf-8",
                )
            results = list(convert_cybersecurity_reasoning(raw))
            self.assertEqual(len(results), 2)
            cats = {r[0].metadata.category for r in results}
            self.assertEqual(cats, {"03_toolknowledge/nmap", "04_detection/sigma"})
            ids = {r[0].example_id for r in results}
            self.assertEqual(len(ids), 2)


if __name__ == "__main__":
    unittest.main()

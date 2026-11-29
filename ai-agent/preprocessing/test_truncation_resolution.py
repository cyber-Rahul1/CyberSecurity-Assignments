"""Automated tests for 8192-token truncation resolution."""

import json
import sys
import unittest
from pathlib import Path

from transformers import AutoTokenizer

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from resolve_truncation_8192 import segment_record  # noqa: E402


class TestTruncationResolution(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
        cls.ai_agent = PREPROCESSING_DIR.parent

    def test_all_emitted_segments_within_8192_and_valid_tool_ids(self) -> None:
        out_path = self.ai_agent / "data" / "train_ready_8192" / "train.jsonl"
        self.assertTrue(out_path.exists())
        count = 0
        with open(out_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                count += 1
                self.assertLessEqual(rec["token_count"], 8192)
                known = set()
                for m in rec["messages"]:
                    if m.get("tool_calls"):
                        for tc in m["tool_calls"]:
                            if tc.get("id"):
                                known.add(tc["id"])
                    if m.get("role") == "tool" and m.get("tool_call_id") is not None:
                        self.assertIn(m["tool_call_id"], known)
        self.assertEqual(count, 9249)

    def test_oversized_single_message_is_quarantined(self) -> None:
        huge = {
            "example_id": "huge-1",
            "source_dataset": "agentic_red_team",
            "source_file": "test.jsonl",
            "messages": [{"role": "user", "content": "word " * 9000}],
        }
        segs, quar = segment_record(huge, self.tokenizer, seq_limit=8192)
        self.assertEqual(len(segs), 0)
        self.assertEqual(len(quar), 1)
        self.assertEqual(quar[0]["reason"], "single_atomic_unit_exceeds_8192")


if __name__ == "__main__":
    unittest.main()

"""Tests for qwen3_serializer.py using actual records from train_balanced/train.jsonl."""

import json
import sys
import unittest
from pathlib import Path

from transformers import AutoTokenizer

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from qwen3_serializer import render_and_tokenize  # noqa: E402


class TestQwen3Serializer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
        cls.train_path = PREPROCESSING_DIR.parent / "data" / "train_balanced" / "train.jsonl"

    def _sample_records(self) -> tuple[list[dict], list[dict]]:
        ordinary, tool_call = [], []
        seen_ds_ord, seen_ds_tc = set(), set()
        with open(self.train_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                ds = rec["source_dataset"]
                has_tc = any(bool(m.get("tool_calls")) for m in rec["messages"])
                if has_tc and ds not in seen_ds_tc and len(tool_call) < 5:
                    tool_call.append(rec)
                    seen_ds_tc.add(ds)
                elif not has_tc and ds not in seen_ds_ord and len(ordinary) < 5:
                    ordinary.append(rec)
                    seen_ds_ord.add(ds)
                if len(ordinary) >= 3 and len(tool_call) >= 2:
                    break
        return ordinary, tool_call

    def test_ordinary_and_tool_call_records(self) -> None:
        ordinary, tool_call = self._sample_records()
        self.assertGreaterEqual(len(ordinary), 1)
        self.assertGreaterEqual(len(tool_call), 1)

        for rec in ordinary + tool_call:
            rendered, ids = render_and_tokenize(rec, self.tokenizer)
            direct_ids = self.tokenizer.encode(rendered, add_special_tokens=False)
            self.assertEqual(len(ids), len(direct_ids), f"Mismatch on {rec['example_id']}")
            for m in rec["messages"]:
                if m.get("tool_calls"):
                    for tc in m["tool_calls"]:
                        self.assertIn(tc["function"]["name"], rendered)


if __name__ == "__main__":
    unittest.main()

"""Tests for fifth-stage dataset correction and 8192-token preparation."""

import json
import sys
import unittest
from pathlib import Path

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from fifth_stage_prepare import _has_valid_tool_calls  # noqa: E402


class TestFifthStageDataset(unittest.TestCase):
    def setUp(self) -> None:
        self.ai_agent = PREPROCESSING_DIR.parent
        self.report = json.loads(
            (self.ai_agent / "reports" / "fifth_stage_dataset_report.json").read_text(encoding="utf-8")
        )
        self.v2_path = self.ai_agent / "data" / "train_balanced_v2" / "train.jsonl"

    def test_exact_60_20_20_and_zero_leakage(self) -> None:
        self.assertEqual(self.report["total_records"], 8254)
        self.assertEqual(self.report["quarantined_non_tool"], 225)
        self.assertEqual(self.report["replacements_added"], 225)
        self.assertEqual(self.report["by_category_pct"]["exploit_agentic"], 60.0)
        self.assertEqual(self.report["by_category_pct"]["cybersecurity_knowledge"], 20.0)
        self.assertEqual(self.report["by_category_pct"]["tool_call_replay"], 20.0)
        self.assertEqual(self.report["leakage_checks"]["train_v2_vs_val_hash_overlap"], 0)
        self.assertEqual(self.report["leakage_checks"]["train_v2_vs_eval_hash_overlap"], 0)

    def test_all_tool_call_replay_records_have_valid_tool_calls(self) -> None:
        checked = 0
        with open(self.v2_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec["source_dataset"] in {"nemotron_agentic", "hermes_function_calling"}:
                    self.assertTrue(_has_valid_tool_calls(rec), f"Invalid tool call in {rec['example_id']}")
                    checked += 1
        self.assertEqual(checked, 1651)


if __name__ == "__main__":
    unittest.main()

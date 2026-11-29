"""Unit tests for 60/20/20 dataset rebalancing and leakage checks."""

import json
import sys
import unittest
from pathlib import Path

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))


class TestRebalance(unittest.TestCase):
    def setUp(self) -> None:
        self.ai_agent = PREPROCESSING_DIR.parent
        self.report = json.loads(
            (self.ai_agent / "reports" / "rebalance_report.json").read_text(encoding="utf-8")
        )

    def test_category_percentages_60_20_20(self) -> None:
        pct = self.report["after"]["by_category_pct"]
        self.assertAlmostEqual(pct["exploit_agentic"], 60.0, delta=0.5)
        self.assertAlmostEqual(pct["cybersecurity_knowledge"], 20.0, delta=0.5)
        self.assertAlmostEqual(pct["tool_call_replay"], 20.0, delta=0.5)

    def test_zero_hash_leakage(self) -> None:
        leak = self.report["leakage_checks"]
        self.assertEqual(leak["balanced_train_vs_val_hash_overlap"], 0)
        self.assertEqual(leak["balanced_train_vs_eval_hash_overlap"], 0)

    def test_balanced_records_preserve_provenance(self) -> None:
        balanced_path = self.ai_agent / "data" / "train_balanced" / "train.jsonl"
        self.assertTrue(balanced_path.exists())
        with open(balanced_path, "r", encoding="utf-8") as f:
            for i in range(20):
                line = f.readline()
                if not line:
                    break
                rec = json.loads(line)
                self.assertTrue(rec.get("example_id"))
                self.assertTrue(rec.get("source_dataset"))
                self.assertTrue(rec.get("source_file"))


if __name__ == "__main__":
    unittest.main()

"""Final acceptance audit of ai-agent/data/train_balanced_v2/train.jsonl."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any


def run_final_acceptance_audit(ai_agent: Path) -> dict[str, Any]:
    v2_path = ai_agent / "data" / "train_balanced_v2" / "train.jsonl"
    val_path = ai_agent / "data" / "validation" / "validation.jsonl"
    eval_path = ai_agent / "data" / "evaluation" / "evaluation.jsonl"

    seen_ids: set[str] = set()
    dup_ids = 0
    seen_hashes: set[str] = set()
    dup_hashes = 0
    total = 0
    tc_valid = 0
    tc_invalid = 0
    missing_prov = 0
    train_challenges: set[str] = set()

    with open(v2_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            total += 1
            rec = json.loads(line)
            eid = rec.get("example_id")
            if eid in seen_ids:
                dup_ids += 1
            seen_ids.add(eid)

            if not eid or not rec.get("source_dataset") or not rec.get("source_file"):
                missing_prov += 1

            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if ch:
                if ch in seen_hashes:
                    dup_hashes += 1
                seen_hashes.add(ch)

            if rec.get("challenge_name"):
                train_challenges.add(rec["challenge_name"])

            if rec["source_dataset"] in {"nemotron_agentic", "hermes_function_calling"}:
                known = set()
                ok = True
                has_tc = False
                for m in rec.get("messages", []):
                    if m.get("tool_calls"):
                        has_tc = True
                        for tc in m["tool_calls"]:
                            fn = tc.get("function") or {}
                            if not fn.get("name"):
                                ok = False
                            try:
                                json.loads(fn.get("arguments", ""))
                            except Exception:
                                ok = False
                            if tc.get("id"):
                                known.add(tc["id"])
                    if m.get("role") == "tool" and m.get("tool_call_id") is not None:
                        if m["tool_call_id"] not in known:
                            ok = False
                if has_tc and ok:
                    tc_valid += 1
                else:
                    tc_invalid += 1

    val_hashes, eval_hashes = set(), set()
    val_challenges, eval_challenges = set(), set()
    for p, hs, cs in (
        (val_path, val_hashes, val_challenges),
        (eval_path, eval_hashes, eval_challenges),
    ):
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
                    if ch:
                        hs.add(ch)
                    if rec.get("challenge_name"):
                        cs.add(rec["challenge_name"])

    val_overlap = len(seen_hashes & val_hashes)
    eval_overlap = len(seen_hashes & eval_hashes)
    chal_eval_overlap = len(train_challenges & eval_challenges)

    report = {
        "dataset": str(v2_path),
        "total_records": total,
        "sections": {
            "1_internal_deduplication": {
                "verdict": "PASS" if (dup_ids == 0 and dup_hashes == 0) else "FAIL",
                "duplicate_example_ids": dup_ids,
                "duplicate_content_hashes": dup_hashes,
            },
            "2_leakage_validation": {
                "verdict": "PASS" if (val_overlap == 0 and eval_overlap == 0 and chal_eval_overlap == 0 and missing_prov == 0) else "FAIL",
                "train_vs_val_hash_overlap": val_overlap,
                "train_vs_eval_hash_overlap": eval_overlap,
                "train_vs_eval_challenge_overlap": chal_eval_overlap,
                "missing_provenance": missing_prov,
            },
            "3_tool_call_integrity": {
                "verdict": "PASS" if (tc_valid == 1651 and tc_invalid == 0) else "FAIL",
                "valid_tool_call_records": tc_valid,
                "invalid_tool_call_records": tc_invalid,
            },
            "4_sequence_truncation": {
                "verdict": "NEEDS REVIEW",
                "note": (
                    "fifth_stage_prepare.py measured 8192-token coverage and preserved full untruncated records "
                    "in train_balanced_v2/train.jsonl. 1,075 records exceed 8192 tokens and will be truncated "
                    "by the trainer's max_seq_length=8192 setting."
                ),
            },
        },
    }

    (ai_agent / "reports" / "final_training_dataset_acceptance.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    md = [
        "# Final Training Dataset Acceptance Report",
        "",
        f"- **Dataset:** `{v2_path}` (`{total:,}` records)",
        "",
        "| Audit Section | Verdict | Key Metrics |",
        "| :--- | :--- | :--- |",
        f"| 1. Internal Deduplication | **{report['sections']['1_internal_deduplication']['verdict']}** | dup_ids={dup_ids}, dup_hashes={dup_hashes} |",
        f"| 2. Leakage & Provenance | **{report['sections']['2_leakage_validation']['verdict']}** | val_overlap={val_overlap}, eval_overlap={eval_overlap}, missing_prov={missing_prov} |",
        f"| 3. Tool-Call Integrity | **{report['sections']['3_tool_call_integrity']['verdict']}** | valid={tc_valid}, invalid={tc_invalid} |",
        f"| 4. Sequence Truncation (8192) | **{report['sections']['4_sequence_truncation']['verdict']}** | Full records preserved; 1,075 exceed 8192 tokens |",
    ]
    (ai_agent / "reports" / "final_training_dataset_acceptance.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_final_acceptance_audit(Path(__file__).resolve().parent.parent)
    print(json.dumps(rep, indent=2))

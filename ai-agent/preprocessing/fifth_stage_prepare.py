"""Fifth-stage training dataset correction and 8192-token preparation."""

from __future__ import annotations

import json
import os
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from transformers import AutoTokenizer

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from qwen3_serializer import render_and_tokenize  # noqa: E402

CATEGORY_MAP = {
    "pentestr1_chat": "exploit_agentic",
    "agentic_red_team": "exploit_agentic",
    "cybersecurity_reasoning": "cybersecurity_knowledge",
    "nemotron_agentic": "tool_call_replay",
    "hermes_function_calling": "tool_call_replay",
}


def _has_valid_tool_calls(rec: dict[str, Any]) -> bool:
    msgs = rec.get("messages", [])
    has_tc = False
    known: set[str] = set()
    for m in msgs:
        if m.get("tool_calls"):
            has_tc = True
            for tc in m["tool_calls"]:
                fn = tc.get("function") or {}
                if not fn.get("name"):
                    return False
                try:
                    json.loads(fn.get("arguments", ""))
                except Exception:
                    return False
                if tc.get("id"):
                    known.add(tc["id"])
        if m.get("role") == "tool" and m.get("tool_call_id") is not None:
            if m["tool_call_id"] not in known:
                return False
    return has_tc


def run_fifth_stage(ai_agent: Path, seq_limit: int = 8192, seed: int = 42) -> dict[str, Any]:
    tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
    rng = random.Random(seed)

    balanced_v1 = ai_agent / "data" / "train_balanced" / "train.jsonl"
    full_train = ai_agent / "data" / "train" / "train.jsonl"
    out_dir = ai_agent / "data" / "train_balanced_v2"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "train.jsonl"
    quarantine_path = out_dir / "quarantined_non_tool.jsonl"

    kept_records: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    used_ids: set[str] = set()
    used_hashes: set[str] = set()

    with open(balanced_v1, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            cat = CATEGORY_MAP.get(rec["source_dataset"], "unclassified")
            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if cat == "tool_call_replay" and not _has_valid_tool_calls(rec):
                quarantined.append({"example_id": rec["example_id"], "reason": "ordinary_conversation_without_tool_calls"})
                continue
            kept_records.append(rec)
            used_ids.add(rec["example_id"])
            if ch:
                used_hashes.add(ch)

    needed_replacements = len(quarantined)
    candidates: list[dict[str, Any]] = []
    with open(full_train, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if CATEGORY_MAP.get(rec["source_dataset"]) != "tool_call_replay":
                continue
            if rec["example_id"] in used_ids:
                continue
            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if ch and ch in used_hashes:
                continue
            if _has_valid_tool_calls(rec):
                candidates.append(rec)
                if len(candidates) >= needed_replacements * 5:
                    break

    rng.shuffle(candidates)
    replacements = candidates[:needed_replacements]
    for r in replacements:
        kept_records.append(r)
        used_ids.add(r["example_id"])
        ch = ((r.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
        if ch:
            used_hashes.add(ch)

    # Sequence-length check & atomic write
    tmp_out = out_path.with_suffix(".jsonl.tmp")
    by_cat = Counter()
    ret_tokens = Counter()
    disc_tokens = Counter()
    exceeding = Counter()

    with open(tmp_out, "w", encoding="utf-8") as out_f:
        for rec in kept_records:
            cat = CATEGORY_MAP.get(rec["source_dataset"], "unclassified")
            by_cat[cat] += 1
            _, ids = render_and_tokenize(rec, tokenizer)
            raw_len = len(ids)
            if raw_len > seq_limit:
                exceeding[cat] += 1
                ret_tokens[cat] += seq_limit
                disc_tokens[cat] += raw_len - seq_limit
            else:
                ret_tokens[cat] += raw_len
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    os.replace(tmp_out, out_path)
    with open(quarantine_path, "w", encoding="utf-8") as qf:
        for q in quarantined:
            qf.write(json.dumps(q) + "\n")

    # Leakage check against val & eval
    val_hashes, eval_hashes = set(), set()
    for p, hs in (
        (ai_agent / "data" / "validation" / "validation.jsonl", val_hashes),
        (ai_agent / "data" / "evaluation" / "evaluation.jsonl", eval_hashes),
    ):
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    ch = ((json.loads(line).get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
                    if ch:
                        hs.add(ch)

    total = sum(by_cat.values())
    report = {
        "seed": seed,
        "seq_limit": seq_limit,
        "total_records": total,
        "quarantined_non_tool": len(quarantined),
        "replacements_added": len(replacements),
        "by_category": dict(by_cat),
        "by_category_pct": {k: round(v / total * 100, 2) for k, v in by_cat.items()},
        "tokens_retained": dict(ret_tokens),
        "tokens_discarded": dict(disc_tokens),
        "records_exceeding_seq_limit": dict(exceeding),
        "leakage_checks": {
            "train_v2_vs_val_hash_overlap": len(used_hashes & val_hashes),
            "train_v2_vs_eval_hash_overlap": len(used_hashes & eval_hashes),
        },
        "output_file": str(out_path),
    }

    (ai_agent / "reports" / "fifth_stage_dataset_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    md = [
        "# Fifth-Stage Dataset Correction & Preparation Report",
        "",
        f"- **Output:** `{out_path}` (`{total:,}` records)",
        f"- **Quarantined non-tool records:** `{len(quarantined)}` | **Valid replacements added:** `{len(replacements)}`",
        f"- **Category %:** `{report['by_category_pct']}`",
        f"- **Leakage:** `val_overlap={report['leakage_checks']['train_v2_vs_val_hash_overlap']}`, `eval_overlap={report['leakage_checks']['train_v2_vs_eval_hash_overlap']}`",
    ]
    (ai_agent / "reports" / "fifth_stage_dataset_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_fifth_stage(Path(__file__).resolve().parent.parent)
    print(json.dumps(rep, indent=2))

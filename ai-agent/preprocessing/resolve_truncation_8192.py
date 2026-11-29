"""Resolve >8192-token records via atomic message-boundary segmentation or quarantine."""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from transformers import AutoTokenizer

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from qwen3_serializer import render_and_tokenize  # noqa: E402


def _group_atomic_units(messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[list[dict[str, Any]]]]:
    """Separate optional system prefix and group assistant+tool_responses into atomic units."""
    prefix: list[dict[str, Any]] = []
    idx = 0
    if messages and messages[0].get("role") == "system":
        prefix = [messages[0]]
        idx = 1

    units: list[list[dict[str, Any]]] = []
    while idx < len(messages):
        m = messages[idx]
        if m.get("role") == "assistant" and m.get("tool_calls"):
            unit = [m]
            idx += 1
            while idx < len(messages) and messages[idx].get("role") == "tool":
                unit.append(messages[idx])
                idx += 1
            units.append(unit)
        else:
            units.append([m])
            idx += 1
    return prefix, units


def segment_record(
    rec: dict[str, Any],
    tokenizer: Any,
    seq_limit: int = 8192,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (emitted_segments, quarantined_items) for a single record."""
    _, full_ids = render_and_tokenize(rec, tokenizer)
    if len(full_ids) <= seq_limit:
        out = dict(rec)
        out["segment_index"] = 0
        out["token_count"] = len(full_ids)
        out["truncation_status"] = "fit_complete"
        return [out], []

    prefix, units = _group_atomic_units(rec.get("messages", []))
    segments: list[dict[str, Any]] = []
    current_units: list[list[dict[str, Any]]] = []

    def _tok_len(unit_list: list[list[dict[str, Any]]]) -> int:
        cand = dict(rec)
        cand["messages"] = prefix + [m for u in unit_list for m in u]
        return len(render_and_tokenize(cand, tokenizer)[1])

    for u in units:
        if _tok_len([u]) > seq_limit:
            return [], [{
                "example_id": rec["example_id"],
                "source_dataset": rec["source_dataset"],
                "reason": "single_atomic_unit_exceeds_8192",
                "full_token_count": len(full_ids),
            }]
        if current_units and _tok_len(current_units + [u]) > seq_limit:
            seg_msgs = prefix + [m for cu in current_units for m in cu]
            seg = dict(rec)
            seg["example_id"] = f"{rec['example_id']}#seg{len(segments)}"
            seg["messages"] = seg_msgs
            seg["segment_index"] = len(segments)
            seg["token_count"] = _tok_len(current_units)
            seg["truncation_status"] = "segmented_atomic"
            segments.append(seg)
            current_units = [u]
        else:
            current_units.append(u)

    if current_units:
        seg_msgs = prefix + [m for cu in current_units for m in cu]
        seg = dict(rec)
        seg["example_id"] = f"{rec['example_id']}#seg{len(segments)}"
        seg["messages"] = seg_msgs
        seg["segment_index"] = len(segments)
        seg["token_count"] = _tok_len(current_units)
        seg["truncation_status"] = "segmented_atomic"
        segments.append(seg)

    return segments, []


def run_resolution(ai_agent: Path, seq_limit: int = 8192) -> dict[str, Any]:
    tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
    in_path = ai_agent / "data" / "train_balanced_v2" / "train.jsonl"
    out_dir = ai_agent / "data" / "train_ready_8192"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "train.jsonl"
    quar_path = out_dir / "quarantined_oversized.jsonl"

    tmp_out = out_path.with_suffix(".jsonl.tmp")
    stats = Counter()
    all_quar: list[dict[str, Any]] = []
    max_emitted_tokens = 0

    with open(in_path, "r", encoding="utf-8") as in_f, open(tmp_out, "w", encoding="utf-8") as out_f:
        for line in in_f:
            if not line.strip():
                continue
            stats["original_records"] += 1
            rec = json.loads(line)
            segs, quar = segment_record(rec, tokenizer, seq_limit=seq_limit)
            if quar:
                stats["quarantined_records"] += 1
                all_quar.extend(quar)
            for s in segs:
                stats["emitted_segments"] += 1
                max_emitted_tokens = max(max_emitted_tokens, s["token_count"])
                out_f.write(json.dumps(s, ensure_ascii=False) + "\n")

    os.replace(tmp_out, out_path)
    with open(quar_path, "w", encoding="utf-8") as qf:
        for q in all_quar:
            qf.write(json.dumps(q) + "\n")

    report = {
        "seq_limit": seq_limit,
        "original_records": stats["original_records"],
        "emitted_segments": stats["emitted_segments"],
        "quarantined_records": stats["quarantined_records"],
        "max_emitted_tokens": max_emitted_tokens,
        "verdict": "PASS" if max_emitted_tokens <= seq_limit else "FAIL",
        "output_file": str(out_path),
        "quarantine_file": str(quar_path),
    }
    (ai_agent / "reports" / "sequence_truncation_resolution.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    md = [
        "# Sequence Truncation Resolution Report (8,192 Tokens)",
        "",
        f"- **Verdict:** **{report['verdict']}**",
        f"- **Original Records:** `{report['original_records']:,}`",
        f"- **Emitted Segments (`<= 8192` tokens):** `{report['emitted_segments']:,}`",
        f"- **Quarantined Oversized Records:** `{report['quarantined_records']:,}`",
        f"- **Max Emitted Token Count:** `{report['max_emitted_tokens']}`",
    ]
    (ai_agent / "reports" / "sequence_truncation_resolution.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_resolution(Path(__file__).resolve().parent.parent)
    print(json.dumps(rep, indent=2))

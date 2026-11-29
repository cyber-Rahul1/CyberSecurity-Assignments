"""Second-stage quality audit of ai-agent/data/train_balanced/train.jsonl."""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

CATEGORY_MAP = {
    "pentestr1_chat": "exploit_agentic",
    "agentic_red_team": "exploit_agentic",
    "cybersecurity_reasoning": "cybersecurity_knowledge",
    "nemotron_agentic": "tool_call_replay",
    "hermes_function_calling": "tool_call_replay",
}


def _percentile(sorted_vals: list[int], p: float) -> int:
    if not sorted_vals:
        return 0
    idx = min(len(sorted_vals) - 1, int(len(sorted_vals) * p))
    return sorted_vals[idx]


def _serialize_for_tok(rec: dict[str, Any]) -> str:
    parts = []
    for m in rec.get("messages", []):
        parts.append(f"{m.get('role', '')}: {m.get('content') or ''}")
        if m.get("tool_calls"):
            parts.append(json.dumps(m["tool_calls"], ensure_ascii=False))
    return "\n".join(parts)


def run_second_stage_audit(ai_agent: Path, seq_limit: int = 4096) -> dict[str, Any]:
    train_path = ai_agent / "data" / "train_balanced" / "train.jsonl"
    val_path = ai_agent / "data" / "validation" / "validation.jsonl"
    eval_path = ai_agent / "data" / "evaluation" / "evaluation.jsonl"

    # Task 1: Load Qwen/Qwen3-8B tokenizer
    tokenizer = None
    tokenizer_error = None
    try:
        from transformers import AutoTokenizer  # type: ignore

        tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
    except Exception as exc:  # noqa: BLE001
        tokenizer_error = f"{type(exc).__name__}: {exc}"

    tok_lengths: dict[str, list[int]] = defaultdict(list)
    tc_stats: dict[str, Counter] = defaultdict(Counter)
    by_cat_records: dict[str, list[dict[str, Any]]] = defaultdict(list)
    train_hashes: set[str] = set()
    missing_prov = 0

    with open(train_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            ds = rec["source_dataset"]
            cat = CATEGORY_MAP.get(ds, "unclassified")
            by_cat_records[cat].append(rec)

            if not rec.get("example_id") or not ds or not rec.get("source_file"):
                missing_prov += 1
            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if ch:
                train_hashes.add(ch)

            # Task 1: actual tokenizer count if available
            if tokenizer is not None:
                ids = tokenizer.encode(_serialize_for_tok(rec), add_special_tokens=False)
                tok_lengths[cat].append(len(ids))

            # Task 2: tool-call integrity
            msgs = rec.get("messages", [])
            has_tc = False
            valid_tc = True
            known_ids: set[str] = set()
            for m in msgs:
                if m.get("tool_calls"):
                    has_tc = True
                    for tc in m["tool_calls"]:
                        fn = tc.get("function") or {}
                        if not fn.get("name"):
                            valid_tc = False
                        try:
                            json.loads(fn.get("arguments", ""))
                        except Exception:
                            valid_tc = False
                        if tc.get("id"):
                            known_ids.add(tc["id"])
                if m.get("role") == "tool" and m.get("tool_call_id") is not None:
                    if m["tool_call_id"] not in known_ids:
                        valid_tc = False

            if not has_tc:
                tc_stats[cat]["missing_tool_calls"] += 1
            elif valid_tc:
                tc_stats[cat]["valid_tool_calls"] += 1
            else:
                tc_stats[cat]["invalid_tool_calls"] += 1

    # Summarize token stats
    token_summary: dict[str, Any] = {}
    if tokenizer is not None:
        for cat, lens in tok_lengths.items():
            s = sorted(lens)
            capped = [min(x, seq_limit) for x in s]
            token_summary[cat] = {
                "count": len(s),
                "total_tokens": sum(s),
                "avg": round(sum(s) / len(s), 2),
                "median": _percentile(s, 0.50),
                "p90": _percentile(s, 0.90),
                "p95": _percentile(s, 0.95),
                "p99": _percentile(s, 0.99),
                "max": s[-1],
                f"exceeding_{seq_limit}": sum(1 for x in s if x > seq_limit),
                f"total_tokens_capped_{seq_limit}": sum(capped),
            }

    # Task 3: Stratified sample of 100 per category
    rng = random.Random(42)
    sample_audit: dict[str, Any] = {}
    for cat, recs in by_cat_records.items():
        sample = rng.sample(recs, min(100, len(recs)))
        empty_msgs = sum(
            1 for r in sample if any(not (m.get("content") or m.get("tool_calls")) for m in r["messages"])
        )
        long_recs = sum(1 for r in sample if len(_serialize_for_tok(r)) > 32000)
        sample_audit[cat] = {
            "sampled": len(sample),
            "empty_message_records": empty_msgs,
            "very_long_records_gt_32k_chars": long_recs,
        }

    # Task 4: Leakage check
    val_hashes, eval_hashes = set(), set()
    for p, hs in ((val_path, val_hashes), (eval_path, eval_hashes)):
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    ch = ((json.loads(line).get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
                    if ch:
                        hs.add(ch)

    report = {
        "tokenizer": {
            "model": "Qwen/Qwen3-8B",
            "loaded": tokenizer is not None,
            "error": tokenizer_error,
            "stats_by_category": token_summary,
        },
        "tool_call_integrity": {k: dict(v) for k, v in tc_stats.items()},
        "sample_quality_audit": sample_audit,
        "leakage_and_provenance": {
            "missing_provenance_records": missing_prov,
            "train_vs_val_hash_overlap": len(train_hashes & val_hashes),
            "train_vs_eval_hash_overlap": len(train_hashes & eval_hashes),
        },
        "evaluation_tracks": {
            "track_1_static_dataset": "ai-agent/data/evaluation/evaluation.jsonl (90 records, 3 cybersecurity_reasoning groups)",
            "track_2_live_juice_shop": "ai-agent/data/generated/challenge_manifest.json (8 reserved OWASP Juice Shop challenges)",
        },
    }

    (ai_agent / "reports" / "second_stage_dataset_audit.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    md = [
        "# Second-Stage Dataset Quality Audit",
        "",
        f"- **Tokenizer (`Qwen/Qwen3-8B`) Loaded:** `{tokenizer is not None}`",
    ]
    if tokenizer_error:
        md.append(f"- **Tokenizer Error:** `{tokenizer_error}`")
    md.extend([
        f"- **Missing Provenance Records:** `{missing_prov}`",
        f"- **Train vs Val Hash Overlap:** `{report['leakage_and_provenance']['train_vs_val_hash_overlap']}`",
        f"- **Train vs Eval Hash Overlap:** `{report['leakage_and_provenance']['train_vs_eval_hash_overlap']}`",
        "",
        "## Tool-Call Integrity",
        "```json",
        json.dumps(report["tool_call_integrity"], indent=2),
        "```",
    ])
    (ai_agent / "reports" / "second_stage_dataset_audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_second_stage_audit(Path(__file__).resolve().parent.parent)
    print(json.dumps({
        "tokenizer_loaded": rep["tokenizer"]["loaded"],
        "tokenizer_error": rep["tokenizer"]["error"],
        "tool_call_integrity": rep["tool_call_integrity"],
        "leakage_and_provenance": rep["leakage_and_provenance"],
    }, indent=2))

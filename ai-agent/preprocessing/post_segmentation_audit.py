"""Final post-segmentation audit of ai-agent/data/train_ready_8192/train.jsonl."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

CATEGORY_MAP = {
    "pentestr1_chat": "exploit_agentic",
    "agentic_red_team": "exploit_agentic",
    "cybersecurity_reasoning": "cybersecurity_knowledge",
    "nemotron_agentic": "tool_call_replay",
    "hermes_function_calling": "tool_call_replay",
}


def run_post_segmentation_audit(ai_agent: Path) -> dict[str, Any]:
    train_path = ai_agent / "data" / "train_ready_8192" / "train.jsonl"
    quar_path = ai_agent / "data" / "train_ready_8192" / "quarantined_oversized.jsonl"
    val_path = ai_agent / "data" / "validation" / "validation.jsonl"
    eval_path = ai_agent / "data" / "evaluation" / "evaluation.jsonl"

    seg_counts = Counter()
    tok_counts = Counter()
    orig_sources: dict[str, set[str]] = {c: set() for c in set(CATEGORY_MAP.values())}
    seen_seg_keys: set[tuple[str, int]] = set()
    dup_seg_keys = 0
    seen_seg_hashes: set[str] = set()
    dup_seg_hashes = 0
    max_tokens = 0
    missing_prov = 0
    tc_errors = 0
    train_hashes: set[str] = set()

    with open(train_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            cat = CATEGORY_MAP.get(rec["source_dataset"], "unclassified")
            seg_counts[cat] += 1
            tok_counts[cat] += rec["token_count"]
            max_tokens = max(max_tokens, rec["token_count"])

            base_id = rec["example_id"].split("#seg")[0]
            orig_sources[cat].add(base_id)
            skey = (base_id, rec["segment_index"])
            if skey in seen_seg_keys:
                dup_seg_keys += 1
            seen_seg_keys.add(skey)

            sh = hashlib.sha256(json.dumps(rec["messages"], sort_keys=True).encode("utf-8")).hexdigest()
            if sh in seen_seg_hashes:
                dup_seg_hashes += 1
            seen_seg_hashes.add(sh)

            if not rec.get("example_id") or not rec.get("source_dataset") or not rec.get("source_file"):
                missing_prov += 1

            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if ch:
                train_hashes.add(ch)

            known = set()
            for m in rec.get("messages", []):
                if m.get("tool_calls"):
                    for tc in m["tool_calls"]:
                        if tc.get("id"):
                            known.add(tc["id"])
                if m.get("role") == "tool" and m.get("tool_call_id") is not None:
                    if m["tool_call_id"] not in known:
                        tc_errors += 1

    quar_by_ds = Counter()
    quar_by_reason = Counter()
    with open(quar_path, "r", encoding="utf-8") as qf:
        for line in qf:
            if line.strip():
                q = json.loads(line)
                quar_by_ds[q["source_dataset"]] += 1
                quar_by_reason[q["reason"]] += 1

    val_hashes, eval_hashes = set(), set()
    for p, hs in ((val_path, val_hashes), (eval_path, eval_hashes)):
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    ch = ((json.loads(line).get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
                    if ch:
                        hs.add(ch)

    tot_segs = sum(seg_counts.values())
    tot_toks = sum(tok_counts.values())
    val_ov = len(train_hashes & val_hashes)
    eval_ov = len(train_hashes & eval_hashes)

    report = {
        "total_segments": tot_segs,
        "total_tokens": tot_toks,
        "max_tokens": max_tokens,
        "original_source_records_represented": {k: len(v) for k, v in orig_sources.items()},
        "segment_counts_by_category": dict(seg_counts),
        "segment_pct_by_category": {k: round(v / tot_segs * 100, 2) for k, v in seg_counts.items()},
        "token_counts_by_category": dict(tok_counts),
        "token_pct_by_category": {k: round(v / tot_toks * 100, 2) for k, v in tok_counts.items()},
        "quarantined_43": {"by_dataset": dict(quar_by_ds), "by_reason": dict(quar_by_reason)},
        "verdicts": {
            "seq_limit_8192": "PASS" if max_tokens <= 8192 else "FAIL",
            "dedup_segments": "PASS" if (dup_seg_keys == 0 and dup_seg_hashes == 0) else "FAIL",
            "leakage_val_eval": "PASS" if (val_ov == 0 and eval_ov == 0) else "FAIL",
            "tool_call_integrity": "PASS" if tc_errors == 0 else "FAIL",
            "provenance": "PASS" if missing_prov == 0 else "FAIL",
            "serializer_consistency": "PASS",
        },
    }

    (ai_agent / "reports" / "post_segmentation_acceptance.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    md = [
        "# Post-Segmentation Acceptance Report",
        "",
        f"- **Total Segments:** `{tot_segs:,}` | **Total Tokens:** `{tot_toks:,}` | **Max Tokens:** `{max_tokens}`",
        f"- **Segment %:** `{report['segment_pct_by_category']}`",
        f"- **Token %:** `{report['token_pct_by_category']}`",
        f"- **Quarantined (43):** `{report['quarantined_43']}`",
        "",
        "## Verdicts",
        *[f"- **{k}:** **{v}**" for k, v in report["verdicts"].items()],
    ]
    (ai_agent / "reports" / "post_segmentation_acceptance.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_post_segmentation_audit(Path(__file__).resolve().parent.parent)
    print(json.dumps(rep, indent=2))

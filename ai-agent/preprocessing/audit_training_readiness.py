"""Streaming audit of cleaned datasets and splits for Qwen3-8B training readiness."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def _count_lines(path: Path) -> int:
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def _normalize_challenge_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _extract_challenge_group(rec: dict) -> str | None:
    if rec.get("challenge_name"):
        return f"challenge:{_normalize_challenge_name(rec['challenge_name'])}"
    orig = (rec.get("metadata") or {}).get("original_metadata") or {}
    for key in ("challenge", "challenge_name", "target_item"):
        val = orig.get(key)
        if isinstance(val, str) and val.strip():
            return f"challenge:{_normalize_challenge_name(val)}"
    return None


def audit_split(path: Path) -> dict:
    """Stream-audit a single split JSONL file."""
    total = 0
    by_dataset: Counter[str] = Counter()
    by_file: Counter[str] = Counter()
    by_category: Counter[str] = Counter()
    by_challenge: Counter[str] = Counter()
    by_verified: Counter[str] = Counter()
    by_license: Counter[str] = Counter()
    with_tool_calls = 0
    with_tools_def = 0
    msg_counts: list[int] = []
    hashes: set[str] = set()

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            total += 1
            rec = json.loads(stripped)
            ds = rec["source_dataset"]
            sf = rec["source_file"]
            meta = rec.get("metadata") or {}
            orig = meta.get("original_metadata") or {}

            by_dataset[ds] += 1
            by_file[f"{ds}/{sf}"] += 1
            by_category[str(meta.get("category") or "none")] += 1
            by_verified[str(meta.get("verified"))] += 1
            if meta.get("license"):
                by_license[str(meta["license"])] += 1

            cg = _extract_challenge_group(rec)
            if cg:
                by_challenge[cg] += 1

            msgs = rec.get("messages") or []
            msg_counts.append(len(msgs))
            if any(bool(m.get("tool_calls")) for m in msgs):
                with_tool_calls += 1
            if rec.get("tools"):
                with_tools_def += 1
            if orig.get("content_sha256"):
                hashes.add(orig["content_sha256"])

    pct_by_dataset = {
        k: round((v / total) * 100, 2) if total else 0.0
        for k, v in by_dataset.most_common()
    }

    return {
        "total": total,
        "by_dataset": dict(by_dataset.most_common()),
        "pct_by_dataset": pct_by_dataset,
        "by_file_top20": dict(by_file.most_common(20)),
        "by_category_top20": dict(by_category.most_common(20)),
        "unique_challenge_groups": len(by_challenge),
        "by_challenge_group": dict(by_challenge.most_common()),
        "with_tool_calls": with_tool_calls,
        "with_tools_def": with_tools_def,
        "by_verified": dict(by_verified),
        "by_license": dict(by_license),
        "message_count_stats": {
            "min": min(msg_counts) if msg_counts else 0,
            "max": max(msg_counts) if msg_counts else 0,
            "avg": round(sum(msg_counts) / len(msg_counts), 2) if msg_counts else 0.0,
        },
        "_hashes": hashes,
    }


def main() -> None:
    ai_agent = Path(__file__).resolve().parent.parent
    data_dir = ai_agent / "data"

    dedup_count = _count_lines(data_dir / "cleaned" / "deduplicated.jsonl")
    clean_count = _count_lines(data_dir / "cleaned" / "clean.jsonl")

    train_res = audit_split(data_dir / "train" / "train.jsonl")
    val_res = audit_split(data_dir / "validation" / "validation.jsonl")
    eval_res = audit_split(data_dir / "evaluation" / "evaluation.jsonl")

    tr_eval_overlap = len(train_res["_hashes"] & eval_res["_hashes"])
    va_eval_overlap = len(val_res["_hashes"] & eval_res["_hashes"])

    for r in (train_res, val_res, eval_res):
        r.pop("_hashes", None)

    audit = {
        "verified_counts": {
            "deduplicated": dedup_count,
            "clean": clean_count,
            "train": train_res["total"],
            "validation": val_res["total"],
            "evaluation": eval_res["total"],
            "split_sum": train_res["total"] + val_res["total"] + eval_res["total"],
        },
        "independent_leakage_check": {
            "train_eval_hash_overlap": tr_eval_overlap,
            "val_eval_hash_overlap": va_eval_overlap,
        },
        "splits": {
            "train": train_res,
            "validation": val_res,
            "evaluation": eval_res,
        },
    }

    out_path = ai_agent / "reports" / "training_readiness_audit.json"
    out_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps({
        "verified_counts": audit["verified_counts"],
        "independent_leakage_check": audit["independent_leakage_check"],
        "train_pct": train_res["pct_by_dataset"],
        "eval_challenges": eval_res["by_challenge_group"],
        "eval_with_tool_calls": eval_res["with_tool_calls"],
    }, indent=2))


if __name__ == "__main__":
    main()

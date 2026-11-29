"""Challenge-based decontamination and deterministic train/val/eval splitting."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Optional


def _normalize_challenge_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _extract_challenge_group(rec: dict) -> tuple[Optional[str], str]:
    """Return (canonical_challenge_id, kind) where kind is 'challenge' or 'knowledge'."""
    if rec.get("challenge_name"):
        return f"challenge:{_normalize_challenge_name(rec['challenge_name'])}", "challenge"

    orig = (rec.get("metadata") or {}).get("original_metadata") or {}
    for key in ("challenge", "challenge_name", "target_item"):
        val = orig.get(key)
        if isinstance(val, str) and val.strip():
            return f"challenge:{_normalize_challenge_name(val)}", "challenge"

    return None, "knowledge"


def _assign_split(group_key: str, kind: str, seed: int) -> str:
    """Deterministic hash-based split: 80/10/10 for challenges, 90/10/0 for knowledge."""
    digest = hashlib.sha256(f"{seed}:{group_key}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % 100
    if kind == "challenge":
        if bucket < 80:
            return "train"
        if bucket < 90:
            return "validation"
        return "evaluation"
    # Knowledge/general records go to train (90%) or validation (10%), never evaluation
    return "train" if bucket < 90 else "validation"


def run_decontamination(
    clean_path: Path,
    train_path: Path,
    val_path: Path,
    eval_path: Path,
    report_path: Path,
    seed: int = 42,
) -> dict:
    """Split clean.jsonl into train/validation/evaluation with zero challenge leakage."""
    for p in (train_path, val_path, eval_path, report_path):
        p.parent.mkdir(parents=True, exist_ok=True)

    tmp_train = train_path.with_suffix(".jsonl.tmp")
    tmp_val = val_path.with_suffix(".jsonl.tmp")
    tmp_eval = eval_path.with_suffix(".jsonl.tmp")

    split_counts = Counter()
    challenge_groups: dict[str, set[str]] = {"train": set(), "validation": set(), "evaluation": set()}
    content_hashes: dict[str, set[str]] = {"train": set(), "validation": set(), "evaluation": set()}

    with (
        open(clean_path, "r", encoding="utf-8") as in_f,
        open(tmp_train, "w", encoding="utf-8") as tr_f,
        open(tmp_val, "w", encoding="utf-8") as va_f,
        open(tmp_eval, "w", encoding="utf-8") as ev_f,
    ):
        writers = {"train": tr_f, "validation": va_f, "evaluation": ev_f}
        for line in in_f:
            stripped = line.strip()
            if not stripped:
                continue
            rec = json.loads(stripped)
            group_id, kind = _extract_challenge_group(rec)
            if group_id is None:
                group_id = f"record:{rec['example_id']}"

            split = _assign_split(group_id, kind, seed)
            split_counts[split] += 1
            if kind == "challenge":
                challenge_groups[split].add(group_id)
            chash = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if chash:
                content_hashes[split].add(chash)

            writers[split].write(stripped + "\n")

    os.replace(tmp_train, train_path)
    os.replace(tmp_val, val_path)
    os.replace(tmp_eval, eval_path)

    train_eval_overlap = len(challenge_groups["train"] & challenge_groups["evaluation"])
    val_eval_overlap = len(challenge_groups["validation"] & challenge_groups["evaluation"])
    hash_overlap = (
        len(content_hashes["train"] & content_hashes["evaluation"])
        + len(content_hashes["validation"] & content_hashes["evaluation"])
    )

    report = {
        "seed": seed,
        "split_counts": dict(split_counts),
        "challenge_group_counts": {k: len(v) for k, v in challenge_groups.items()},
        "leakage_checks": {
            "train_eval_challenge_overlap": train_eval_overlap,
            "val_eval_challenge_overlap": val_eval_overlap,
            "exact_content_hash_eval_overlap": hash_overlap,
            "passed": (train_eval_overlap == 0 and val_eval_overlap == 0 and hash_overlap == 0),
        },
    }
    with open(report_path, "w", encoding="utf-8") as rep_f:
        json.dump(report, rep_f, indent=2)

    print(
        f"[decontam] Done: train={split_counts['train']}, val={split_counts['validation']}, "
        f"eval={split_counts['evaluation']}, leakage_passed={report['leakage_checks']['passed']}",
        flush=True,
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Challenge-based decontamination and split.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ai_agent = Path(__file__).resolve().parent.parent
    run_decontamination(
        clean_path=ai_agent / "data" / "cleaned" / "clean.jsonl",
        train_path=ai_agent / "data" / "train" / "train.jsonl",
        val_path=ai_agent / "data" / "validation" / "validation.jsonl",
        eval_path=ai_agent / "data" / "evaluation" / "evaluation.jsonl",
        report_path=ai_agent / "reports" / "decontamination_report.json",
        seed=args.seed,
    )


if __name__ == "__main__":
    main()

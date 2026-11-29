"""Audit and stratified 60/20/20 rebalancing of the cybersecurity training dataset."""

from __future__ import annotations

import argparse
import json
import os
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


def _approx_tokens(rec: dict[str, Any]) -> int:
    chars = sum(len(str(m.get("content") or "")) for m in rec.get("messages", []))
    return max(1, chars // 4)


def _stratified_sample(
    indices_by_stratum: dict[str, list[int]],
    target_n: int,
    rng: random.Random,
) -> list[int]:
    """Deterministically sample target_n indices proportionally across strata."""
    total_avail = sum(len(v) for v in indices_by_stratum.values())
    if target_n >= total_avail:
        all_idx = [i for v in indices_by_stratum.values() for i in v]
        rng.shuffle(all_idx)
        return all_idx

    selected: list[int] = []
    remainders: list[tuple[float, str, list[int]]] = []
    for stratum, idxs in sorted(indices_by_stratum.items()):
        shuffled = list(idxs)
        rng.shuffle(shuffled)
        exact = (len(idxs) / total_avail) * target_n
        take = int(exact)
        selected.extend(shuffled[:take])
        remainders.append((exact - take, stratum, shuffled[take:]))

    remainders.sort(key=lambda x: x[0], reverse=True)
    needed = target_n - len(selected)
    for _, _, pool in remainders:
        if needed <= 0:
            break
        if pool:
            selected.append(pool[0])
            needed -= 1
    return selected


def run_audit_and_rebalance(
    train_path: Path,
    val_path: Path,
    eval_path: Path,
    out_train_path: Path,
    report_json_path: Path,
    report_md_path: Path,
    seed: int = 42,
) -> dict[str, Any]:
    """Stream-audit train/val/eval and produce a stratified 60/20/20 balanced train.jsonl."""
    rng = random.Random(seed)

    # Collect val/eval hashes for leakage verification
    val_hashes: set[str] = set()
    eval_hashes: set[str] = set()
    for p, hset in ((val_path, val_hashes), (eval_path, eval_hashes)):
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
                if ch:
                    hset.add(ch)

    # Pass 1: stream train.jsonl for audit & stratum indexing
    before_ds = Counter()
    before_cat = Counter()
    before_tokens = Counter()
    before_tc = 0
    strata: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    train_hashes: set[str] = set()

    total_train = 0
    with open(train_path, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if not line.strip():
                continue
            total_train += 1
            rec = json.loads(line)
            ds = rec["source_dataset"]
            cat = CATEGORY_MAP.get(ds, "unclassified")
            toks = _approx_tokens(rec)
            has_tc = any(bool(m.get("tool_calls")) for m in rec.get("messages", []))

            before_ds[ds] += 1
            before_cat[cat] += 1
            before_tokens[cat] += toks
            if has_tc:
                before_tc += 1

            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if ch:
                train_hashes.add(ch)

            stratum_key = f"{ds}:{rec.get('source_file', '')}"
            strata[cat][stratum_key].append(idx)

    # Target 60/20/20 anchored on all available exploit_agentic records (no oversampling)
    n_exploit = before_cat["exploit_agentic"]
    n_know = round(n_exploit / 3)
    n_tool = round(n_exploit / 3)

    chosen_indices: set[int] = set()
    chosen_indices.update(_stratified_sample(strata["exploit_agentic"], n_exploit, rng))
    chosen_indices.update(_stratified_sample(strata["cybersecurity_knowledge"], n_know, rng))
    chosen_indices.update(_stratified_sample(strata["tool_call_replay"], n_tool, rng))

    # Pass 2: stream train.jsonl and write selected records atomically
    out_train_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_train_path.with_suffix(".jsonl.tmp")

    after_ds = Counter()
    after_cat = Counter()
    after_tokens = Counter()
    after_tc = 0
    balanced_hashes: set[str] = set()

    with open(train_path, "r", encoding="utf-8") as in_f, open(tmp_out, "w", encoding="utf-8") as out_f:
        for idx, line in enumerate(in_f):
            if idx not in chosen_indices:
                continue
            out_f.write(line)
            rec = json.loads(line)
            ds = rec["source_dataset"]
            cat = CATEGORY_MAP.get(ds, "unclassified")
            after_ds[ds] += 1
            after_cat[cat] += 1
            after_tokens[cat] += _approx_tokens(rec)
            if any(bool(m.get("tool_calls")) for m in rec.get("messages", [])):
                after_tc += 1
            ch = ((rec.get("metadata") or {}).get("original_metadata") or {}).get("content_sha256")
            if ch:
                balanced_hashes.add(ch)

    os.replace(tmp_out, out_train_path)

    total_after = sum(after_cat.values())
    total_after_toks = sum(after_tokens.values())

    report = {
        "seed": seed,
        "before": {
            "total_records": total_train,
            "by_dataset": dict(before_ds),
            "by_category": dict(before_cat),
            "by_category_pct": {k: round(v / total_train * 100, 2) for k, v in before_cat.items()},
            "with_tool_calls": before_tc,
            "approx_tokens_by_category": dict(before_tokens),
        },
        "after": {
            "total_records": total_after,
            "by_dataset": dict(after_ds),
            "by_category": dict(after_cat),
            "by_category_pct": {k: round(v / total_after * 100, 2) for k, v in after_cat.items()},
            "approx_tokens_by_category": dict(after_tokens),
            "approx_tokens_pct": {k: round(v / total_after_toks * 100, 2) for k, v in after_tokens.items()},
            "with_tool_calls": after_tc,
        },
        "leakage_checks": {
            "balanced_train_vs_val_hash_overlap": len(balanced_hashes & val_hashes),
            "balanced_train_vs_eval_hash_overlap": len(balanced_hashes & eval_hashes),
        },
        "manifest_discrepancy": (
            "challenge_manifest.json reserves 8 OWASP Juice Shop challenges for live agentic evaluation, "
            "whereas data/evaluation/evaluation.jsonl contains 90 static knowledge records across 3 "
            "cybersecurity_reasoning challenge groups. These are two distinct evaluation suites."
        ),
        "output_file": str(out_train_path),
    }

    report_json_path.parent.mkdir(parents=True, exist_ok=True)
    report_json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# Training Dataset Rebalance Report (60/20/20)",
        "",
        f"- **Seed:** `{seed}`",
        f"- **Output:** `{out_train_path}`",
        "",
        "## Before vs. After Distribution",
        "| Category | Before Count | Before % | After Count | After % | After Approx Tokens % |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cat in ("exploit_agentic", "cybersecurity_knowledge", "tool_call_replay"):
        bc = before_cat.get(cat, 0)
        bp = report["before"]["by_category_pct"].get(cat, 0.0)
        ac = after_cat.get(cat, 0)
        ap = report["after"]["by_category_pct"].get(cat, 0.0)
        tp = report["after"]["approx_tokens_pct"].get(cat, 0.0)
        md_lines.append(f"| `{cat}` | {bc:,} | {bp}% | {ac:,} | {ap}% | {tp}% |")

    md_lines.extend([
        "",
        "## Leakage & Manifest Discrepancy",
        f"- **Balanced Train vs. Val Hash Overlap:** `{report['leakage_checks']['balanced_train_vs_val_hash_overlap']}`",
        f"- **Balanced Train vs. Eval Hash Overlap:** `{report['leakage_checks']['balanced_train_vs_eval_hash_overlap']}`",
        f"- **Manifest Discrepancy:** {report['manifest_discrepancy']}",
    ])
    report_md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit and rebalance training dataset to 60/20/20.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ai_agent = Path(__file__).resolve().parent.parent
    rep = run_audit_and_rebalance(
        train_path=ai_agent / "data" / "train" / "train.jsonl",
        val_path=ai_agent / "data" / "validation" / "validation.jsonl",
        eval_path=ai_agent / "data" / "evaluation" / "evaluation.jsonl",
        out_train_path=ai_agent / "data" / "train_balanced" / "train.jsonl",
        report_json_path=ai_agent / "reports" / "rebalance_report.json",
        report_md_path=ai_agent / "reports" / "rebalance_report.md",
        seed=args.seed,
    )
    print(json.dumps(rep["after"], indent=2))
    print("Leakage:", rep["leakage_checks"])


if __name__ == "__main__":
    main()

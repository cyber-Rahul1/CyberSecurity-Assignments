"""Phase 4: Full Qwen3-8B tokenization audit of data/train_balanced/train.jsonl."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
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


def _pct(sorted_vals: list[int], p: float) -> int:
    if not sorted_vals:
        return 0
    return sorted_vals[min(len(sorted_vals) - 1, int(len(sorted_vals) * p))]


def run_third_stage_audit(ai_agent: Path, seq_limit: int = 4096) -> dict[str, Any]:
    tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
    train_path = ai_agent / "data" / "train_balanced" / "train.jsonl"

    lens_by_cat: dict[str, list[int]] = defaultdict(list)
    failures: list[dict[str, Any]] = []
    total_processed = 0

    with open(train_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            if not line.strip():
                continue
            total_processed += 1
            rec = json.loads(line)
            cat = CATEGORY_MAP.get(rec["source_dataset"], "unclassified")
            try:
                _, ids = render_and_tokenize(rec, tokenizer)
                lens_by_cat[cat].append(len(ids))
            except Exception as exc:  # noqa: BLE001
                failures.append({
                    "line": line_num,
                    "example_id": rec.get("example_id"),
                    "source_dataset": rec.get("source_dataset"),
                    "error": f"{type(exc).__name__}: {exc}",
                })

    total_tokens_raw = sum(sum(v) for v in lens_by_cat.values())
    total_tokens_capped = sum(sum(min(x, seq_limit) for x in v) for v in lens_by_cat.values())

    stats: dict[str, Any] = {}
    for cat, vals in lens_by_cat.items():
        s = sorted(vals)
        capped = [min(x, seq_limit) for x in s]
        cat_raw = sum(s)
        cat_cap = sum(capped)
        stats[cat] = {
            "count": len(s),
            "total_tokens": cat_raw,
            "pct_tokens_raw": round(cat_raw / total_tokens_raw * 100, 2) if total_tokens_raw else 0.0,
            "mean": round(cat_raw / len(s), 2),
            "median": _pct(s, 0.50),
            "p90": _pct(s, 0.90),
            "p95": _pct(s, 0.95),
            "p99": _pct(s, 0.99),
            "max": s[-1],
            f"exceeding_{seq_limit}": sum(1 for x in s if x > seq_limit),
            f"total_tokens_capped_{seq_limit}": cat_cap,
            f"pct_tokens_capped_{seq_limit}": round(cat_cap / total_tokens_capped * 100, 2) if total_tokens_capped else 0.0,
        }

    report = {
        "model": "Qwen/Qwen3-8B",
        "seq_limit": seq_limit,
        "total_records_processed": total_processed,
        "total_failures": len(failures),
        "total_tokens_raw": total_tokens_raw,
        f"total_tokens_capped_{seq_limit}": total_tokens_capped,
        "by_category": stats,
        "failures_sample": failures[:20],
    }

    (ai_agent / "reports" / "third_stage_dataset_audit.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    md = [
        "# Third-Stage Dataset Audit (Exact Qwen3-8B Tokenization)",
        "",
        f"- **Model Tokenizer:** `Qwen/Qwen3-8B`",
        f"- **Records Processed:** `{total_processed:,}` | **Failures:** `{len(failures)}`",
        f"- **Total Raw Tokens:** `{total_tokens_raw:,}` | **Total Capped ({seq_limit}) Tokens:** `{total_tokens_capped:,}`",
        "",
        "## Token Distribution by Category",
        f"| Category | Count | Raw Tokens (%) | Mean | Median | P90 | P95 | P99 | Max | >{seq_limit} | Capped Tokens (%) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cat in ("exploit_agentic", "cybersecurity_knowledge", "tool_call_replay"):
        if cat not in stats:
            continue
        st = stats[cat]
        md.append(
            f"| `{cat}` | {st['count']:,} | {st['total_tokens']:,} ({st['pct_tokens_raw']}%) | "
            f"{st['mean']} | {st['median']} | {st['p90']} | {st['p95']} | {st['p99']} | "
            f"{st['max']:,} | {st[f'exceeding_{seq_limit}']:,} | "
            f"{st[f'total_tokens_capped_{seq_limit}']:,} ({st[f'pct_tokens_capped_{seq_limit}']}%) |"
        )
    (ai_agent / "reports" / "third_stage_dataset_audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_third_stage_audit(Path(__file__).resolve().parent.parent)
    print(json.dumps({
        "total_records_processed": rep["total_records_processed"],
        "total_failures": rep["total_failures"],
        "total_tokens_raw": rep["total_tokens_raw"],
        "total_tokens_capped_4096": rep["total_tokens_capped_4096"],
        "by_category": rep["by_category"],
    }, indent=2))

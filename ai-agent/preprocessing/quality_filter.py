"""Data-quality filtering for deduplicated normalized records."""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

from pydantic import ValidationError

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from schema import NormalizedRecord  # noqa: E402


def run_quality_filter(
    in_path: Path,
    clean_path: Path,
    review_path: Path,
    report_path: Path,
) -> dict:
    """Filter deduplicated.jsonl into clean.jsonl and review_required.jsonl."""
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    stats = Counter()
    issue_reasons = Counter()
    seen_ids: set[str] = set()

    tmp_clean = clean_path.with_suffix(".jsonl.tmp")
    tmp_review = review_path.with_suffix(".jsonl.tmp")

    with (
        open(in_path, "r", encoding="utf-8") as in_f,
        open(tmp_clean, "w", encoding="utf-8") as clean_f,
        open(tmp_review, "w", encoding="utf-8") as rev_f,
    ):
        for line in in_f:
            stripped = line.strip()
            if not stripped:
                continue
            stats["total_inspected"] += 1
            issues: list[str] = []

            try:
                rec = NormalizedRecord.model_validate_json(stripped)
            except (ValidationError, json.JSONDecodeError) as exc:
                issues.append(f"schema_error:{type(exc).__name__}")
                rev_f.write(json.dumps({"raw": stripped[:500], "issues": issues}) + "\n")
                stats["review_required"] += 1
                issue_reasons["schema_error"] += 1
                continue

            if rec.example_id in seen_ids:
                issues.append("duplicate_example_id")
            seen_ids.add(rec.example_id)

            if not rec.source_dataset or not rec.source_file:
                issues.append("missing_provenance")

            known_calls: set[str] = set()
            for m in rec.messages:
                if m.tool_calls:
                    for tc in m.tool_calls:
                        known_calls.add(tc.id)
                if m.role == "tool" and m.tool_call_id is not None:
                    if m.tool_call_id not in known_calls:
                        issues.append("unmatched_tool_call_id")

            orig_meta = rec.metadata.original_metadata or {}
            if "tools_parse_warning" in orig_meta or "tool_call_parse_warnings" in orig_meta:
                issues.append("partial_recovery_parse_warning")

            if issues:
                stats["review_required"] += 1
                for iss in issues:
                    issue_reasons[iss] += 1
                rev_f.write(
                    json.dumps({"record": rec.model_dump(), "issues": issues}, ensure_ascii=False)
                    + "\n"
                )
            else:
                stats["clean_retained"] += 1
                if any(bool(m.tool_calls) for m in rec.messages):
                    stats["clean_with_tool_calls"] += 1
                else:
                    stats["clean_knowledge_or_chat"] += 1
                clean_f.write(stripped + "\n")

    os.replace(tmp_clean, clean_path)
    os.replace(tmp_review, review_path)

    report = {
        "total_inspected": stats["total_inspected"],
        "clean_retained": stats["clean_retained"],
        "clean_with_tool_calls": stats["clean_with_tool_calls"],
        "clean_knowledge_or_chat": stats["clean_knowledge_or_chat"],
        "review_required": stats["review_required"],
        "issue_reasons": dict(issue_reasons),
        "clean_file": str(clean_path),
        "review_file": str(review_path),
    }
    with open(report_path, "w", encoding="utf-8") as rep_f:
        json.dump(report, rep_f, indent=2)

    print(
        f"[quality] Done: {stats['clean_retained']}/{stats['total_inspected']} clean, "
        f"{stats['review_required']} review_required.",
        flush=True,
    )
    return report


def main() -> None:
    ai_agent = Path(__file__).resolve().parent.parent
    run_quality_filter(
        in_path=ai_agent / "data" / "cleaned" / "deduplicated.jsonl",
        clean_path=ai_agent / "data" / "cleaned" / "clean.jsonl",
        review_path=ai_agent / "data" / "cleaned" / "review_required.jsonl",
        report_path=ai_agent / "reports" / "data_quality_report.json",
    )


if __name__ == "__main__":
    main()

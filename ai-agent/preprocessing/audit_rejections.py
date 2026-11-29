"""Audit rejected records from normalization_full_rejections.jsonl."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


def audit_rejections(
    rejections_path: Path,
    raw_dir: Path,
    report_path: Path,
    sample_limit: int = 2000,
) -> dict:
    """Analyze rejection reasons and inspect original source structures."""
    by_dataset: Counter[str] = Counter()
    by_file: Counter[str] = Counter()
    by_reason: Counter[str] = Counter()
    nemotron_content_types: Counter[str] = Counter()
    hermes_tools_types: Counter[str] = Counter()

    nemotron_lines: dict[str, list[int]] = {}
    hermes_samples: list[dict] = []

    with open(rejections_path, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            ds = rec["source_dataset"]
            sf = rec["source_file"]
            by_dataset[ds] += 1
            by_file[f"{ds}/{sf}"] += 1
            by_reason[f"{ds}:{rec['error_type']}:{rec['error_message'][:80]}"] += 1

            if ds == "nemotron_agentic":
                lst = nemotron_lines.setdefault(sf, [])
                if len(lst) < sample_limit:
                    lst.append(rec["line_number"])
            elif ds == "hermes_function_calling" and len(hermes_samples) < 20:
                hermes_samples.append(rec)

    # Inspect sampled Nemotron rejected lines in streaming fashion
    for sf, line_nums in nemotron_lines.items():
        target_set = set(line_nums)
        max_line = max(target_set)
        fp = raw_dir / "nemotron_agentic" / "data" / sf
        with open(fp, "r", encoding="utf-8") as f:
            for lnum, line in enumerate(f, start=1):
                if lnum > max_line:
                    break
                if lnum not in target_set:
                    continue
                obj = json.loads(line)
                for msg in obj.get("messages", []):
                    c = msg.get("content")
                    tname = type(c).__name__
                    if isinstance(c, list):
                        elem_types = sorted({type(x).__name__ for x in c})
                        keys = sorted({k for x in c if isinstance(x, dict) for k in x.keys()})
                        nemotron_content_types[f"list[{','.join(elem_types)}]:keys={keys}"] += 1
                    else:
                        nemotron_content_types[tname] += 1

    # Inspect Hermes tools patterns from raw_preview
    for hs in hermes_samples:
        hermes_tools_types[hs["error_type"]] += 1

    report = {
        "total_rejected": sum(by_dataset.values()),
        "by_dataset": dict(by_dataset),
        "by_source_file": dict(by_file),
        "reason_distribution": dict(by_reason.most_common(20)),
        "nemotron_sampled_content_types": dict(nemotron_content_types.most_common(20)),
        "hermes_sampled_errors": hermes_samples[:5],
        "recovery_assessment": {
            "nemotron_agentic": "List-of-text-blocks content can be joined preserving order; non-text/multimodal blocks remain quarantined.",
            "hermes_function_calling": "Valid conversations with unparseable tools or malformed <tool_call> can be recovered as text/partial records with warnings.",
        },
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


def main() -> None:
    ai_agent = Path(__file__).resolve().parent.parent
    report = audit_rejections(
        rejections_path=ai_agent / "reports" / "normalization_full_rejections.jsonl",
        raw_dir=ai_agent / "data" / "raw",
        report_path=ai_agent / "reports" / "rejection_audit.json",
    )
    print(json.dumps({k: v for k, v in report.items() if k != "hermes_sampled_errors"}, indent=2))


if __name__ == "__main__":
    main()

"""CLI entrypoint for normalizing all five cybersecurity and agentic datasets."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Callable, Iterator, Optional

# Ensure preprocessing/ is on sys.path when invoked as a script
PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from converters import (  # noqa: E402
    convert_agentic_red_team,
    convert_cybersecurity_reasoning,
    convert_hermes_function_calling,
    convert_nemotron_agentic,
    convert_pentest_r1,
)
from schema import NormalizedRecord, RejectionRecord  # noqa: E402

ConverterFn = Callable[
    [Path, Optional[int]],
    Iterator[tuple[Optional[NormalizedRecord], Optional[RejectionRecord]]],
]

CONVERTERS: dict[str, ConverterFn] = {
    "pentestr1_chat": convert_pentest_r1,
    "cybersecurity_reasoning": convert_cybersecurity_reasoning,
    "agentic_red_team": convert_agentic_red_team,
    "nemotron_agentic": convert_nemotron_agentic,
    "hermes_function_calling": convert_hermes_function_calling,
}


def run_normalization(
    raw_dir: Path,
    out_dir: Path,
    report_path: Path,
    rejection_path: Path,
    datasets: list[str],
    max_records: Optional[int],
) -> dict:
    """Run normalization for selected datasets using atomic temp files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    run_start = time.perf_counter()
    summary = {
        "mode": "sample" if max_records is not None else "full",
        "max_records_per_dataset": max_records,
        "totals": {
            "source_files_processed": 0,
            "inspected": 0,
            "normalized": 0,
            "rejected": 0,
            "with_tool_calls": 0,
            "without_tool_calls": 0,
            "parsing_errors": 0,
            "validation_errors": 0,
            "output_size_bytes": 0,
            "duration_seconds": 0.0,
        },
        "by_dataset": {},
    }

    tmp_rej = rejection_path.with_suffix(".jsonl.tmp")
    with open(tmp_rej, "w", encoding="utf-8") as rej_f:
        for name in datasets:
            ds_start = time.perf_counter()
            converter = CONVERTERS[name]
            ds_out = out_dir / f"{name}.jsonl"
            ds_tmp = out_dir / f"{name}.jsonl.tmp"
            seen_files: set[str] = set()

            stats = {
                "source_dataset": name,
                "source_files_processed": 0,
                "inspected": 0,
                "normalized": 0,
                "rejected": 0,
                "with_tool_calls": 0,
                "without_tool_calls": 0,
                "parsing_errors": 0,
                "validation_errors": 0,
                "output_size_bytes": 0,
                "duration_seconds": 0.0,
                "output_file": str(ds_out),
            }

            print(f"[{name}] Starting normalization...", flush=True)
            with open(ds_tmp, "w", encoding="utf-8") as out_f:
                for record, rejection in converter(raw_dir, max_records):
                    stats["inspected"] += 1
                    if record is not None:
                        seen_files.add(record.source_file)
                        stats["normalized"] += 1
                        has_tc = any(bool(m.tool_calls) for m in record.messages)
                        if has_tc:
                            stats["with_tool_calls"] += 1
                        else:
                            stats["without_tool_calls"] += 1
                        out_f.write(record.model_dump_json() + "\n")
                    elif rejection is not None:
                        seen_files.add(rejection.source_file)
                        stats["rejected"] += 1
                        if rejection.error_type == "JSONDecodeError":
                            stats["parsing_errors"] += 1
                        else:
                            stats["validation_errors"] += 1
                        rej_f.write(rejection.model_dump_json() + "\n")

                    if stats["inspected"] % 50000 == 0:
                        print(
                            f"[{name}] Progress: {stats['inspected']} inspected, "
                            f"{stats['normalized']} normalized, {stats['rejected']} rejected",
                            flush=True,
                        )

            os.replace(ds_tmp, ds_out)
            stats["source_files_processed"] = len(seen_files)
            stats["output_size_bytes"] = ds_out.stat().st_size
            stats["duration_seconds"] = round(time.perf_counter() - ds_start, 3)

            print(
                f"[{name}] Done in {stats['duration_seconds']}s: "
                f"{stats['normalized']}/{stats['inspected']} normalized, "
                f"{stats['rejected']} rejected, "
                f"{stats['output_size_bytes'] / (1024 * 1024):.2f} MB",
                flush=True,
            )

            summary["by_dataset"][name] = stats
            for k in (
                "source_files_processed",
                "inspected",
                "normalized",
                "rejected",
                "with_tool_calls",
                "without_tool_calls",
                "parsing_errors",
                "validation_errors",
                "output_size_bytes",
            ):
                summary["totals"][k] += stats[k]

    os.replace(tmp_rej, rejection_path)
    summary["totals"]["duration_seconds"] = round(time.perf_counter() - run_start, 3)

    tmp_rep = report_path.with_suffix(".json.tmp")
    with open(tmp_rep, "w", encoding="utf-8") as rep_f:
        json.dump(summary, rep_f, indent=2)
    os.replace(tmp_rep, report_path)

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize cybersecurity datasets.")
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        help="Bounded sample size per dataset (e.g. 100). Omit for full run.",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        choices=list(CONVERTERS.keys()),
        default=list(CONVERTERS.keys()),
        help="Datasets to normalize.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Optional custom output directory (e.g. ai-agent/data/normalized_v2).",
    )
    parser.add_argument(
        "--report-prefix",
        type=str,
        default=None,
        help="Optional report filename prefix (e.g. normalization_v2).",
    )
    args = parser.parse_args()

    ai_agent_dir = PREPROCESSING_DIR.parent
    raw_dir = ai_agent_dir / "data" / "raw"
    reports_dir = ai_agent_dir / "reports"

    if args.out_dir is not None:
        out_dir = args.out_dir
        prefix = args.report_prefix or "normalization_v2"
        report_path = reports_dir / f"{prefix}_report.json"
        rejection_path = reports_dir / f"{prefix}_rejections.jsonl"
    elif args.sample is not None:
        out_dir = ai_agent_dir / "data" / "normalized" / "samples"
        report_path = reports_dir / "normalization_sample_report.json"
        rejection_path = reports_dir / "normalization_sample_rejections.jsonl"
    else:
        out_dir = ai_agent_dir / "data" / "normalized"
        report_path = reports_dir / "normalization_full_report.json"
        rejection_path = reports_dir / "normalization_full_rejections.jsonl"

    run_normalization(
        raw_dir=raw_dir,
        out_dir=out_dir,
        report_path=report_path,
        rejection_path=rejection_path,
        datasets=args.datasets,
        max_records=args.sample,
    )


if __name__ == "__main__":
    main()

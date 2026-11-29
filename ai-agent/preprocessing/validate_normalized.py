"""Stream-validator for normalized JSONL dataset files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

PREPROCESSING_DIR = Path(__file__).resolve().parent
if str(PREPROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(PREPROCESSING_DIR))

from schema import NormalizedRecord  # noqa: E402


def validate_file(file_path: Path) -> dict:
    """Validate every record in a normalized JSONL file via streaming."""
    stats = {
        "file": str(file_path),
        "total": 0,
        "valid": 0,
        "invalid": 0,
        "with_tool_calls": 0,
        "without_tool_calls": 0,
        "errors": [],
    }
    seen_ids: set[str] = set()

    with open(file_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            stats["total"] += 1
            try:
                rec = NormalizedRecord.model_validate_json(stripped)
                if not rec.source_dataset or not rec.source_file:
                    raise ValueError("Missing source provenance (source_dataset/source_file)")
                if rec.example_id in seen_ids:
                    raise ValueError(f"Duplicate example_id: {rec.example_id}")
                seen_ids.add(rec.example_id)

                known_call_ids: set[str] = set()
                has_tc = False
                for msg in rec.messages:
                    if msg.tool_calls:
                        has_tc = True
                        for tc in msg.tool_calls:
                            known_call_ids.add(tc.id)
                    if msg.role == "tool" and msg.tool_call_id is not None:
                        if msg.tool_call_id not in known_call_ids:
                            raise ValueError(
                                f"Unmatched tool_call_id {msg.tool_call_id!r}"
                            )

                stats["valid"] += 1
                if has_tc:
                    stats["with_tool_calls"] += 1
                else:
                    stats["without_tool_calls"] += 1
            except (ValidationError, ValueError, json.JSONDecodeError) as exc:
                stats["invalid"] += 1
                if len(stats["errors"]) < 20:
                    stats["errors"].append({"line": line_num, "error": str(exc)})

    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate normalized JSONL files.")
    parser.add_argument("paths", nargs="+", type=Path, help="JSONL files or directories.")
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    files: list[Path] = []
    for p in args.paths:
        if p.is_dir():
            files.extend(sorted(p.glob("*.jsonl")))
        elif p.is_file():
            files.append(p)

    results = [validate_file(fp) for fp in files]
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

    print(json.dumps(results, indent=2))
    if any(r["invalid"] > 0 for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()

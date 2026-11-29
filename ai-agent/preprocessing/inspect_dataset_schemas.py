
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = REPORT_DIR / "dataset_schema_report.txt"


def describe(value):
    """Describe a JSON value without printing its actual content."""

    if isinstance(value, dict):
        return f"object(keys={list(value.keys())})"

    if isinstance(value, list):
        first = describe(value[0]) if value else "empty"
        return f"array(length={len(value)}, first={first})"

    if isinstance(value, str):
        return f"string(length={len(value)})"

    if value is None:
        return "null"

    return type(value).__name__


def inspect_record(record):
    lines = []

    if not isinstance(record, dict):
        return [f"Record type: {type(record).__name__}"]

    lines.append(f"Root keys: {list(record.keys())}")

    important_fields = [
        "messages",
        "conversations",
        "tools",
        "tool_calls",
        "prompt",
        "completion",
        "instruction",
        "output",
        "text",
        "metadata",
        "verified",
        "sector",
    ]

    for field in important_fields:
        if field not in record:
            continue

        value = record[field]
        lines.append(f"{field}: {describe(value)}")

        # Inspect the first two elements of important arrays.
        if isinstance(value, list) and field in {
            "messages", "conversations", "tools", "tool_calls"
        }:
            for index, item in enumerate(value[:2]):
                lines.append(
                    f"  {field}[{index}]: {describe(item)}"
                )

                if isinstance(item, dict):
                    content = item.get("content", item.get("value"))

                    if isinstance(content, str):
                        lines.append(
                            f"    content/value length: {len(content)}"
                        )

                        # Detect JSON embedded in text.
                        stripped = content.strip()

                        if stripped.startswith(("{", "[")):
                            try:
                                embedded = json.loads(stripped)
                                lines.append(
                                    "    Embedded JSON: "
                                    + describe(embedded)
                                )
                            except json.JSONDecodeError:
                                pass

    return lines


def inspect_jsonl(path):
    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
                return line_number, record, None
            except json.JSONDecodeError as error:
                return line_number, None, str(error)

    return None, None, "No non-empty records found"


def inspect_json(path):
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if isinstance(data, list):
        return data[0] if data else None

    return data


def main():
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Missing directory: {RAW_DIR}")

    report = []
    report.append("CYBERSECURITY DATASET SCHEMA REPORT")
    report.append("=" * 75)

    dataset_dirs = sorted(
        directory for directory in RAW_DIR.iterdir()
        if directory.is_dir() and directory.name != ".cache"
    )

    for dataset_dir in dataset_dirs:
        report.append("\n")
        report.append("=" * 75)
        report.append(f"DATASET: {dataset_dir.name}")
        report.append("=" * 75)

        files = sorted(
            path for path in dataset_dir.rglob("*")
            if path.is_file()
            and path.suffix.lower() in {".jsonl", ".json"}
            and ".cache" not in path.parts
        )

        extension_counts = Counter(path.suffix for path in files)

        report.append(f"Data files: {len(files)}")
        report.append(f"Extensions: {dict(extension_counts)}")

        for path in files:
            relative = path.relative_to(dataset_dir)
            size_mb = path.stat().st_size / (1024 * 1024)

            report.append("\n" + "-" * 65)
            report.append(f"FILE: {relative}")
            report.append(f"SIZE: {size_mb:.3f} MB")

            try:
                if path.suffix.lower() == ".jsonl":
                    line_number, record, error = inspect_jsonl(path)

                    if error:
                        report.append(f"Inspection error: {error}")
                        continue

                    report.append(
                        f"First valid record: line {line_number}"
                    )

                else:
                    record = inspect_json(path)

                if record is None:
                    report.append("Empty JSON data")
                    continue

                report.extend(inspect_record(record))

            except Exception as error:
                report.append(f"ERROR: {error}")

    OUTPUT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\nInspection completed.")
    print(f"Report saved to: {OUTPUT_FILE}")
    print(f"Datasets inspected: {len(dataset_dirs)}")
    print(f"Report lines: {len(report)}")


if __name__ == "__main__":
    main()

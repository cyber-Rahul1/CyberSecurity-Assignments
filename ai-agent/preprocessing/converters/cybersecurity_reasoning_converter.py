"""Converter for dpevzner/Cybersecurity_Reasoning_Dataset (canonical/train)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator, Optional

from pydantic import ValidationError

from schema import NormalizedMessage, NormalizedMetadata, NormalizedRecord, RejectionRecord

SOURCE_DATASET = "cybersecurity_reasoning"
ALLOWED_ROLES = {"system", "user", "assistant", "tool"}


def convert_cybersecurity_reasoning(
    raw_dir: Path,
    max_records: Optional[int] = None,
) -> Iterator[tuple[Optional[NormalizedRecord], Optional[RejectionRecord]]]:
    """Stream and normalize all canonical/train/*.jsonl files."""
    train_dir = raw_dir / "cybersecurity_reasoning" / "canonical" / "train"
    jsonl_files = sorted(train_dir.rglob("*.jsonl"))
    count = 0

    for file_path in jsonl_files:
        if max_records is not None and count >= max_records:
            break
        rel_path = file_path.relative_to(train_dir).as_posix()
        category = file_path.parent.relative_to(train_dir).as_posix()
        if category == ".":
            category = "uncategorized"

        with open(file_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, start=1):
                if max_records is not None and count >= max_records:
                    break
                stripped = line.strip()
                if not stripped:
                    continue
                count += 1
                try:
                    raw = json.loads(stripped)
                    if not isinstance(raw, dict) or "messages" not in raw:
                        raise ValueError("Missing 'messages' field in root object")

                    messages: list[NormalizedMessage] = []
                    for msg in raw["messages"]:
                        role = msg.get("role")
                        if role not in ALLOWED_ROLES:
                            raise ValueError(f"Unsupported role: {role!r}")
                        messages.append(
                            NormalizedMessage(
                                role=role,
                                content=msg.get("content"),
                            )
                        )

                    orig_meta = dict(raw.get("metadata") or {})
                    for prov_key in (
                        "source_file",
                        "curriculum_epoch",
                        "domain",
                        "target_item",
                        "mistral_layout",
                        "original_training_text_sha256",
                    ):
                        if prov_key in raw:
                            orig_meta[prov_key] = raw[prov_key]

                    record_id = raw.get("record_id")
                    record = NormalizedRecord(
                        example_id=f"{SOURCE_DATASET}:{rel_path}:{line_num}",
                        source_dataset=SOURCE_DATASET,
                        source_file=rel_path,
                        source_record_id=str(record_id) if record_id is not None else None,
                        messages=messages,
                        tools=[],
                        metadata=NormalizedMetadata(
                            original_metadata=orig_meta,
                            category=category,
                        ),
                    )
                    yield record, None
                except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                    yield None, RejectionRecord(
                        source_dataset=SOURCE_DATASET,
                        source_file=rel_path,
                        line_number=line_num,
                        error_type=type(exc).__name__,
                        error_message=str(exc),
                        raw_preview=stripped[:200],
                    )

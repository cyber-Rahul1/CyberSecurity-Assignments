"""Converter for sh111111111111111/agentic_red_team."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator, Optional

from pydantic import ValidationError

from schema import NormalizedMessage, NormalizedMetadata, NormalizedRecord, RejectionRecord

SOURCE_DATASET = "agentic_red_team"
ALLOWED_ROLES = {"system", "user", "assistant", "tool"}


def convert_agentic_red_team(
    raw_dir: Path,
    max_records: Optional[int] = None,
) -> Iterator[tuple[Optional[NormalizedRecord], Optional[RejectionRecord]]]:
    """Stream and normalize agentic_red_team_verified.jsonl."""
    file_path = raw_dir / "agentic_red_team" / "agentic_red_team_verified.jsonl"
    source_file = "agentic_red_team_verified.jsonl"
    count = 0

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

                sector = raw.get("sector")
                verified = raw.get("verified")
                extra_meta = {
                    k: v for k, v in raw.items() if k not in {"messages", "sector", "verified"}
                }

                record = NormalizedRecord(
                    example_id=f"{SOURCE_DATASET}:{source_file}:{line_num}",
                    source_dataset=SOURCE_DATASET,
                    source_file=source_file,
                    source_record_id=None,
                    messages=messages,
                    tools=[],
                    metadata=NormalizedMetadata(
                        original_metadata=extra_meta,
                        sector=sector if isinstance(sector, str) else None,
                        verified=verified if isinstance(verified, bool) else None,
                    ),
                )
                yield record, None
            except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                yield None, RejectionRecord(
                    source_dataset=SOURCE_DATASET,
                    source_file=source_file,
                    line_number=line_num,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    raw_preview=stripped[:200],
                )

"""Streaming converter for nvidia/Nemotron-Agentic-v1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator, Optional

from pydantic import ValidationError

from schema import (
    FunctionCall,
    NormalizedMessage,
    NormalizedMetadata,
    NormalizedRecord,
    RejectionRecord,
    ToolCall,
)

SOURCE_DATASET = "nemotron_agentic"
ALLOWED_ROLES = {"system", "user", "assistant", "tool"}
NEMOTRON_FILES = ("interactive_agent.jsonl", "tool_calling.jsonl")


def _normalize_tool_calls(raw_calls: Any, msg_idx: int) -> list[ToolCall]:
    if not isinstance(raw_calls, list):
        raise ValueError("tool_calls must be a list")
    normalized: list[ToolCall] = []
    for idx, tc in enumerate(raw_calls):
        if not isinstance(tc, dict):
            raise ValueError("tool_call entry must be an object")
        fn = tc.get("function") or {}
        if not isinstance(fn, dict) or "name" not in fn:
            raise ValueError("tool_call.function must contain 'name'")
        args = fn.get("arguments", "{}")
        if not isinstance(args, str):
            args = json.dumps(args, ensure_ascii=False)
        tc_id = tc.get("id") or f"call_{msg_idx}_{idx}"
        normalized.append(
            ToolCall(
                id=str(tc_id),
                type="function",
                function=FunctionCall(name=str(fn["name"]), arguments=args),
            )
        )
    return normalized


def convert_nemotron_agentic(
    raw_dir: Path,
    max_records: Optional[int] = None,
) -> Iterator[tuple[Optional[NormalizedRecord], Optional[RejectionRecord]]]:
    """Stream and normalize Nemotron-Agentic-v1 JSONL files line-by-line."""
    data_dir = raw_dir / "nemotron_agentic" / "data"
    count = 0

    for filename in NEMOTRON_FILES:
        if max_records is not None and count >= max_records:
            break
        file_path = data_dir / filename
        if not file_path.exists():
            continue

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
                    for msg_idx, msg in enumerate(raw["messages"]):
                        role = msg.get("role")
                        if role not in ALLOWED_ROLES:
                            raise ValueError(f"Unsupported role: {role!r}")

                        tool_calls = None
                        if msg.get("tool_calls"):
                            tool_calls = _normalize_tool_calls(msg["tool_calls"], msg_idx)

                        raw_content = msg.get("content")
                        if raw_content is not None and not isinstance(raw_content, str):
                            if role == "tool" and isinstance(raw_content, (dict, list, bool, int, float)):
                                raw_content = json.dumps(raw_content, ensure_ascii=False)
                            elif isinstance(raw_content, list) and all(
                                isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
                                for b in raw_content
                            ):
                                raw_content = "\n".join(b["text"] for b in raw_content)

                        messages.append(
                            NormalizedMessage(
                                role=role,
                                content=raw_content,
                                tool_calls=tool_calls,
                                tool_call_id=(
                                    str(msg["tool_call_id"])
                                    if msg.get("tool_call_id") is not None
                                    else None
                                ),
                                name=msg.get("name"),
                                reasoning_content=msg.get("reasoning_content"),
                            )
                        )

                    tools = raw.get("tools") or []
                    if not isinstance(tools, list):
                        raise ValueError("'tools' must be a list")

                    orig_meta = {}
                    for k in ("used_in", "reasoning"):
                        if k in raw:
                            orig_meta[k] = raw[k]

                    uuid_val = raw.get("uuid")
                    record = NormalizedRecord(
                        example_id=f"{SOURCE_DATASET}:{filename}:{line_num}",
                        source_dataset=SOURCE_DATASET,
                        source_file=filename,
                        source_record_id=str(uuid_val) if uuid_val is not None else None,
                        messages=messages,
                        tools=tools,
                        metadata=NormalizedMetadata(
                            original_metadata=orig_meta,
                            license=raw.get("license"),
                        ),
                    )
                    yield record, None
                except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                    yield None, RejectionRecord(
                        source_dataset=SOURCE_DATASET,
                        source_file=filename,
                        line_number=line_num,
                        error_type=type(exc).__name__,
                        error_message=str(exc),
                        raw_preview=stripped[:200],
                    )

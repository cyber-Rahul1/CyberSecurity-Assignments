"""Converter for NousResearch/hermes-function-calling-v1."""

from __future__ import annotations

import json
import re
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

SOURCE_DATASET = "hermes_function_calling"
ROLE_MAP = {
    "system": "system",
    "human": "user",
    "user": "user",
    "gpt": "assistant",
    "assistant": "assistant",
    "tool": "tool",
}

TOOL_CALL_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)
TOOL_RESP_RE = re.compile(r"<tool_response>\s*(.*?)\s*</tool_response>", re.DOTALL)


def _parse_tools_field(raw_tools: Any) -> tuple[list[dict[str, Any]], Optional[str]]:
    if raw_tools is None:
        return [], None
    if isinstance(raw_tools, str):
        stripped = raw_tools.strip()
        if not stripped or stripped.lower() in {"none", "null"}:
            return [], None
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return parsed, None
            if isinstance(parsed, dict):
                return [parsed], None
            return [], f"Parsed 'tools' string is {type(parsed).__name__}, expected list/dict"
        except json.JSONDecodeError as exc:
            return [], f"tools JSONDecodeError: {exc}"
    if isinstance(raw_tools, list):
        return raw_tools, None
    return [], f"Unsupported 'tools' type: {type(raw_tools).__name__}"


def _extract_tool_calls(content: str, msg_idx: int) -> tuple[Optional[str], Optional[list[ToolCall]]]:
    matches = TOOL_CALL_RE.findall(content)
    if not matches:
        return content, None

    calls: list[ToolCall] = []
    for idx, block in enumerate(matches):
        payload = json.loads(block)
        if not isinstance(payload, dict) or "name" not in payload:
            raise ValueError("Hermes <tool_call> must be a JSON object with 'name'")
        args = payload.get("arguments", {})
        if not isinstance(args, str):
            args = json.dumps(args, ensure_ascii=False)
        calls.append(
            ToolCall(
                id=f"call_{msg_idx}_{idx}",
                type="function",
                function=FunctionCall(name=str(payload["name"]), arguments=args),
            )
        )

    remaining = TOOL_CALL_RE.sub("", content).strip()
    return (remaining if remaining else None), calls


def _extract_tool_response(content: str) -> tuple[Optional[str], str]:
    match = TOOL_RESP_RE.search(content)
    if not match:
        return None, content
    try:
        payload = json.loads(match.group(1))
        if isinstance(payload, dict):
            name = payload.get("name")
            resp_content = payload.get("content", content)
            if not isinstance(resp_content, str):
                resp_content = json.dumps(resp_content, ensure_ascii=False)
            return (str(name) if name is not None else None), resp_content
    except json.JSONDecodeError:
        pass
    return None, content


def convert_hermes_function_calling(
    raw_dir: Path,
    max_records: Optional[int] = None,
) -> Iterator[tuple[Optional[NormalizedRecord], Optional[RejectionRecord]]]:
    """Normalize Hermes JSON array files one file at a time."""
    hermes_dir = raw_dir / "hermes_function_calling"
    json_files = sorted(hermes_dir.glob("*.json"))
    count = 0

    for file_path in json_files:
        if max_records is not None and count >= max_records:
            break
        filename = file_path.name
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, list):
            data = [data]

        for idx, raw in enumerate(data, start=1):
            if max_records is not None and count >= max_records:
                break
            count += 1
            try:
                if not isinstance(raw, dict) or "conversations" not in raw:
                    raise ValueError("Missing 'conversations' field")

                messages: list[NormalizedMessage] = []
                pending_call_ids: list[str] = []
                orig_meta_warnings: list[str] = []

                for msg_idx, turn in enumerate(raw["conversations"]):
                    raw_role = turn.get("from")
                    role = ROLE_MAP.get(raw_role)
                    if role is None:
                        raise ValueError(f"Unsupported Hermes role: {raw_role!r}")

                    value = turn.get("value")
                    if value is not None and not isinstance(value, str):
                        value = json.dumps(value, ensure_ascii=False)

                    if role == "assistant" and value:
                        try:
                            clean_content, tool_calls = _extract_tool_calls(value, msg_idx)
                        except (json.JSONDecodeError, ValueError):
                            clean_content, tool_calls = value, None
                            orig_meta_warnings.append(f"msg[{msg_idx}]: unparseable <tool_call> preserved as text")
                        if tool_calls:
                            pending_call_ids.extend(tc.id for tc in tool_calls)
                        messages.append(
                            NormalizedMessage(
                                role="assistant",
                                content=clean_content,
                                tool_calls=tool_calls,
                            )
                        )
                    elif role == "tool" and value:
                        tool_name, resp_content = _extract_tool_response(value)
                        tc_id = pending_call_ids.pop(0) if pending_call_ids else None
                        messages.append(
                            NormalizedMessage(
                                role="tool",
                                content=resp_content,
                                tool_call_id=tc_id,
                                name=tool_name,
                            )
                        )
                    else:
                        messages.append(NormalizedMessage(role=role, content=value))

                tools, tools_warn = _parse_tools_field(raw.get("tools"))
                orig_meta = {}
                for k in ("category", "subcategory", "task", "source", "schema", "__index_level_0__"):
                    if k in raw:
                        orig_meta[k] = raw[k]
                if tools_warn:
                    orig_meta["tools_parse_warning"] = tools_warn
                    orig_meta["raw_tools"] = raw.get("tools")
                if orig_meta_warnings:
                    orig_meta["tool_call_parse_warnings"] = orig_meta_warnings

                rec_id = raw.get("id")
                record = NormalizedRecord(
                    example_id=f"{SOURCE_DATASET}:{filename}:{idx}",
                    source_dataset=SOURCE_DATASET,
                    source_file=filename,
                    source_record_id=str(rec_id) if rec_id is not None else None,
                    messages=messages,
                    tools=tools,
                    metadata=NormalizedMetadata(
                        original_metadata=orig_meta,
                        category=raw.get("category"),
                    ),
                )
                yield record, None
            except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                yield None, RejectionRecord(
                    source_dataset=SOURCE_DATASET,
                    source_file=filename,
                    line_number=idx,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    raw_preview=str(raw)[:200],
                )

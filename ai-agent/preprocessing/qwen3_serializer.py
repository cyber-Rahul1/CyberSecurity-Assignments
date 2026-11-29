"""Reusable Qwen3-8B chat-template serializer for normalized cybersecurity records."""

from __future__ import annotations

import json
from typing import Any, Optional


def to_qwen3_messages(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert a normalized record's messages into Qwen3 apply_chat_template format."""
    qwen_msgs: list[dict[str, Any]] = []
    for m in record.get("messages", []):
        role = m.get("role")
        if role not in {"system", "user", "assistant", "tool"}:
            raise ValueError(f"Unsupported role: {role!r}")

        msg: dict[str, Any] = {
            "role": role,
            "content": m.get("content") if m.get("content") is not None else "",
        }
        if m.get("reasoning_content"):
            msg["reasoning_content"] = m["reasoning_content"]

        if role == "assistant" and m.get("tool_calls"):
            tcs = []
            for tc in m["tool_calls"]:
                fn = tc.get("function") or {}
                args = fn.get("arguments", "{}")
                if isinstance(args, str):
                    try:
                        parsed_args = json.loads(args)
                    except json.JSONDecodeError:
                        parsed_args = args
                else:
                    parsed_args = args
                tcs.append({
                    "id": tc.get("id", ""),
                    "type": "function",
                    "function": {
                        "name": fn.get("name", ""),
                        "arguments": parsed_args,
                    },
                })
            msg["tool_calls"] = tcs

        if role == "tool":
            if m.get("tool_call_id") is not None:
                msg["tool_call_id"] = m["tool_call_id"]
            if m.get("name") is not None:
                msg["name"] = m["name"]

        qwen_msgs.append(msg)
    return qwen_msgs


def render_and_tokenize(
    record: dict[str, Any],
    tokenizer: Any,
) -> tuple[str, list[int]]:
    """Render with Qwen3 chat template and return (rendered_text, input_ids)."""
    msgs = to_qwen3_messages(record)
    tools: Optional[list[dict[str, Any]]] = record.get("tools") or None

    rendered = tokenizer.apply_chat_template(
        msgs,
        tools=tools,
        tokenize=False,
        add_generation_prompt=False,
    )
    encoded = tokenizer.apply_chat_template(
        msgs,
        tools=tools,
        tokenize=True,
        add_generation_prompt=False,
        return_dict=True,
    )
    return rendered, list(encoded["input_ids"])

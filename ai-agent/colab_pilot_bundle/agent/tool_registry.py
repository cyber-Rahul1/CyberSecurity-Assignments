"""Strict tool registry with parameter validation and safe serialization."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class RegisteredTool:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[..., Any]

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """Allowlist-only tool registry. Rejects unknown tools and malformed arguments."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name] = tool

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    def list_schemas(self) -> list[dict[str, Any]]:
        return [t.to_openai_schema() for t in self._tools.values()]

    def execute(self, name: str, raw_arguments: str) -> str:
        if name not in self._tools:
            raise ValueError(f"Unknown or unauthorized tool: {name!r}")

        try:
            args = json.loads(raw_arguments) if raw_arguments.strip() else {}
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed JSON arguments for {name!r}: {exc}") from exc

        if not isinstance(args, dict):
            raise ValueError(f"Tool arguments for {name!r} must be a JSON object")

        tool = self._tools[name]
        required = tool.parameters.get("required", [])
        for req_key in required:
            if req_key not in args:
                raise ValueError(f"Missing required argument {req_key!r} for {name!r}")

        allowed_props = set((tool.parameters.get("properties") or {}).keys())
        unknown_keys = set(args.keys()) - allowed_props
        if unknown_keys:
            raise ValueError(f"Unexpected arguments {sorted(unknown_keys)} for {name!r}")

        result = tool.handler(**args)
        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False)

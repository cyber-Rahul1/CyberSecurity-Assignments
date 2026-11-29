"""Abstract and OpenAI-compatible model provider interfaces."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any, Optional

from agent.messages import AgentMessage, FunctionCall, ToolCall


class ModelProvider(ABC):
    """Abstract chat-completions provider."""

    @abstractmethod
    def generate(
        self,
        messages: list[AgentMessage],
        tools: list[dict[str, Any]],
    ) -> AgentMessage:
        """Return the next assistant message (with optional tool_calls)."""


class OpenAICompatibleProvider(ModelProvider):
    """Configurable OpenAI-compatible chat-completions provider (e.g. vLLM / Qwen3-8B)."""

    def __init__(
        self,
        api_base: str,
        model_name: str,
        api_key: str = "",
        timeout: float = 30.0,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.model_name = model_name
        self.api_key = api_key
        self.timeout = timeout

    def generate(
        self,
        messages: list[AgentMessage],
        tools: list[dict[str, Any]],
    ) -> AgentMessage:
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": [m.model_dump(exclude_none=True) for m in messages],
        }
        if tools:
            payload["tools"] = tools

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        req = urllib.request.Request(
            f"{self.api_base}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Provider HTTP {exc.code}: {body[:300]}") from exc
        except (urllib.error.URLError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Provider request failed: {exc}") from exc

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Provider returned empty 'choices'")

        msg = dict(choices[0].get("message") or {})
        msg.pop("reasoning", None)
        msg.pop("reasoning_content", None)
        raw_tcs = msg.get("tool_calls") or []
        tool_calls: Optional[list[ToolCall]] = None
        if raw_tcs:
            tool_calls = [
                ToolCall(
                    id=str(tc.get("id", f"call_{i}")),
                    type="function",
                    function=FunctionCall(
                        name=str(tc["function"]["name"]),
                        arguments=(
                            tc["function"]["arguments"]
                            if isinstance(tc["function"]["arguments"], str)
                            else json.dumps(tc["function"]["arguments"])
                        ),
                    ),
                )
                for i, tc in enumerate(raw_tcs)
            ]

        return AgentMessage(
            role="assistant",
            content=msg.get("content"),
            tool_calls=tool_calls,
        )

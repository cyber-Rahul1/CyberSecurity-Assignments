"""Deterministic mock model provider for testing the ReAct loop."""

from __future__ import annotations

from typing import Any, Callable, Optional

from agent.messages import AgentMessage


class MockProvider:
    """Returns pre-scripted responses or invokes a deterministic responder callback."""

    def __init__(
        self,
        responses: Optional[list[AgentMessage]] = None,
        responder: Optional[Callable[[list[AgentMessage], list[dict[str, Any]]], AgentMessage]] = None,
    ) -> None:
        self._responses = list(responses or [])
        self._responder = responder
        self._idx = 0

    def generate(
        self,
        messages: list[AgentMessage],
        tools: list[dict[str, Any]],
    ) -> AgentMessage:
        if self._responder is not None:
            return self._responder(messages, tools)
        if self._idx >= len(self._responses):
            return AgentMessage(role="assistant", content="No further scripted responses.")
        resp = self._responses[self._idx]
        self._idx += 1
        return resp

"""Structured message and trajectory models for the ReAct agent."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class FunctionCall(BaseModel):
    name: str
    arguments: str


class ToolCall(BaseModel):
    id: str
    type: Literal["function"] = "function"
    function: FunctionCall


class AgentMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: Optional[str] = None
    tool_calls: Optional[list[ToolCall]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


class AgentRunResult(BaseModel):
    run_id: str
    objective: str
    messages: list[AgentMessage] = Field(default_factory=list)
    final_response: Optional[str] = None
    step_count: int = 0
    status: Literal["completed", "max_steps_reached", "error", "cancelled"] = "completed"
    objective_status: Optional[Literal["solved", "incomplete", "verification_error"]] = None
    error: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

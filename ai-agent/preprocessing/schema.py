"""Pydantic models for the normalized cybersecurity dataset schema."""

from __future__ import annotations

import json
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class FunctionCall(BaseModel):
    """Function name and JSON-serialized arguments."""

    name: str
    arguments: str

    @field_validator("arguments")
    @classmethod
    def arguments_must_be_valid_json(cls, v: str) -> str:
        """Ensure arguments is a valid JSON string."""
        json.loads(v)
        return v


class ToolCall(BaseModel):
    """Structured tool call attached to an assistant message."""

    id: str
    type: Literal["function"] = "function"
    function: FunctionCall


class NormalizedMessage(BaseModel):
    """Single message in a normalized conversation."""

    role: Literal["system", "user", "assistant", "tool"]
    content: Optional[str] = None
    tool_calls: Optional[list[ToolCall]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None
    reasoning_content: Optional[str] = None


class NormalizedMetadata(BaseModel):
    """Provenance and source-specific metadata."""

    original_metadata: dict[str, Any] = Field(default_factory=dict)
    sector: Optional[str] = None
    verified: Optional[bool] = None
    license: Optional[str] = None
    category: Optional[str] = None


class NormalizedRecord(BaseModel):
    """Top-level normalized dataset record (schema v1.0)."""

    schema_version: str = "1.0"
    example_id: str
    source_dataset: str
    source_file: str
    source_record_id: Optional[str] = None
    challenge_name: Optional[str] = None
    messages: list[NormalizedMessage] = Field(min_length=1)
    tools: list[dict[str, Any]] = Field(default_factory=list)
    metadata: NormalizedMetadata = Field(default_factory=NormalizedMetadata)


class RejectionRecord(BaseModel):
    """Record quarantined due to parsing or validation failure."""

    source_dataset: str
    source_file: str
    line_number: int
    record_id: Optional[str] = None
    error_type: str
    error_message: str
    raw_preview: Optional[str] = None

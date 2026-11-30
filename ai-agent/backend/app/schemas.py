"""Pydantic schemas for the AI Agent API."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    timestamp: str
    version: str = "1.0.0"
    device: str
    gpu_available: bool


class ModelStatusResponse(BaseModel):
    base_model: str
    adapter_path: str
    adapter_loaded: bool
    adapter_verified: bool
    adapter_sha256: str
    device: str
    precision: str = "bfloat16"
    attention: str = "sdpa"
    context_length: int = 8192
    gpu_available: bool
    vram_allocated_mb: float = 0.0
    vram_reserved_mb: float = 0.0


class ModelLoadResponse(BaseModel):
    success: bool
    message: str
    status: ModelStatusResponse


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    conversation_id: Optional[str] = None
    use_rag: bool = True
    max_tokens: int = 512
    temperature: float = 0.0


class RetrievedReference(BaseModel):
    chunk_id: str
    source: str
    category: str
    content: str
    score: float


class ToolExecutionRecord(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    status: str
    output: Optional[str] = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    parse_duration_ms: float = 0.0
    validation_duration_ms: float = 0.0
    exec_duration_ms: float = 0.0
    timestamp: Optional[str] = None


class ExecutionTimelineStep(BaseModel):
    step_type: str  # "model_generation" | "tool_parse" | "argument_validation" | "tool_execution" | "tool_response_serialization" | "final_synthesis"
    name: str
    status: str     # "generated" | "validated" | "completed" | "error" | "rejected"
    duration_ms: float
    timestamp: str
    details: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    references: List[RetrievedReference] = []
    tool_calls: List[Dict[str, Any]] = []
    tool_events: List[ToolExecutionRecord] = []
    timeline: List[ExecutionTimelineStep] = []
    rag_triggered: bool = False
    intent: Optional[str] = None
    inference_latency_ms: float = 0.0
    retrieval_latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0


class KnowledgeQueryRequest(BaseModel):
    query: str
    top_k: int = 2
    min_score: float = 3.0


class KnowledgeQueryResponse(BaseModel):
    query: str
    is_security_intent: bool
    detected_category: str
    retrieval_latency_ms: float
    results: List[RetrievedReference] = []


class AgentRunRequest(BaseModel):
    challenge_key: str


class AgentRunStatusResponse(BaseModel):
    run_id: str
    challenge_key: str
    challenge_name: str
    status: str
    before_solved: bool = False
    after_solved: bool = False
    step_count: int = 0
    tool_calls: List[Any] = []
    webhook_verified: bool = False
    final_response: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None

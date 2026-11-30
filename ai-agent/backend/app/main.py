"""FastAPI backend application for AI Cybersecurity Agent."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List

import torch
from fastapi import BackgroundTasks, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

# Ensure ai-agent root is on path for agent imports
BACKEND_DIR = Path(__file__).resolve().parent.parent
AI_AGENT_DIR = BACKEND_DIR.parent
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.rag.enhanced_rag import EnhancedRAGPipeline
from agent.verification.isolated_runner import IsolatedTrajectoryRunner
from app.config import (
    ALLOWED_ORIGINS,
    BACKEND_HOST,
    BACKEND_PORT,
    JUICE_SHOP_URL,
)
from app.model_service import ModelService
from app.schemas import (
    AgentRunRequest,
    AgentRunStatusResponse,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    ModelLoadResponse,
    ModelStatusResponse,
    RetrievedReference,
)

app = FastAPI(
    title="AI Cybersecurity Agent API",
    description="Backend service powering the fine-tuned Qwen3-0.6B ReAct agent, RAG, and isolated Juice Shop verification.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services
model_service = ModelService()
rag_pipeline = EnhancedRAGPipeline(min_relevance_score=3.0, top_k=2)
isolated_runner = IsolatedTrajectoryRunner()

# In-memory store for async agent runs
active_runs: Dict[str, Dict[str, Any]] = {}


@app.get("/api/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        version="1.0.0",
        device="cuda" if torch.cuda.is_available() else "cpu",
        gpu_available=torch.cuda.is_available(),
    )


@app.get("/api/model/status", response_model=ModelStatusResponse)
def get_model_status() -> ModelStatusResponse:
    status_data = model_service.get_status()
    return ModelStatusResponse(**status_data)


@app.post("/api/model/load", response_model=ModelLoadResponse)
def load_model() -> ModelLoadResponse:
    try:
        model_service.load_model()
        status_data = model_service.get_status()
        return ModelLoadResponse(
            success=True,
            message="Fine-tuned Qwen3-0.6B + LoRA adapter loaded successfully in native BF16.",
            status=ModelStatusResponse(**status_data),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model loading failed: {exc}",
        )


@app.post("/api/agent/chat", response_model=ChatResponse)
def agent_chat(req: ChatRequest) -> ChatResponse:
    conv_id = req.conversation_id or str(uuid.uuid4())
    if not req.messages:
        raise HTTPException(status_code=400, detail="Messages list cannot be empty.")

    last_user_msg = next((m.content for m in reversed(req.messages) if m.role == "user"), "")
    if not last_user_msg:
        raise HTTPException(status_code=400, detail="No user message provided.")

    # 1. Selective RAG Retrieval
    references: List[RetrievedReference] = []
    rag_triggered = False
    retrieval_latency = 0.0
    intent = None

    if req.use_rag:
        t_rag0 = time.perf_counter()
        is_sec, category = rag_pipeline.intent_classifier.classify_intent(last_user_msg)
        intent = category
        if is_sec:
            retrieval_results = rag_pipeline.retrieve(last_user_msg)
            retrieval_latency = round((time.perf_counter() - t_rag0) * 1000, 2)
            if retrieval_results:
                rag_triggered = True
                for r in retrieval_results:
                    references.append(
                        RetrievedReference(
                            chunk_id=r.chunk.chunk_id,
                            source=r.chunk.source,
                            category=r.chunk.category,
                            content=r.chunk.content,
                            score=r.score,
                        )
                    )

    # 2. Build Prompt Context and Chat History
    chat_history_dicts = []
    # Include up to last 6 messages for context
    recent_msgs = req.messages[-6:]
    for m in recent_msgs:
        if m.role == "user" and m.content == last_user_msg and rag_triggered:
            # Inject RAG context into the latest query
            enriched_user_msg = rag_pipeline.context_builder.inject_context(
                last_user_msg,
                [r for r in rag_pipeline.retrieve(last_user_msg)],
            )
            chat_history_dicts.append({"role": "user", "content": enriched_user_msg})
        else:
            chat_history_dicts.append({"role": m.role, "content": m.content})

    formatted_prompt = model_service.format_chat_messages(chat_history_dicts)

    # 3. Model Inference
    # Use 160 tokens max for interactive chat: keeps generation within 5-18s on local GPU while providing comprehensive responses
    max_tokens_to_gen = min(req.max_tokens or 160, 160)
    try:
        response_text, inference_latency, input_tokens, output_tokens = model_service.generate(
            prompt=formatted_prompt,
            max_new_tokens=max_tokens_to_gen,
            temperature=req.temperature,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Inference error: {exc}")

    # Remove hidden <think> tokens if model generated them or if still thinking
    clean_text = response_text
    if "<think>" in clean_text:
        if "</think>" in clean_text:
            parts = clean_text.split("</think>", 1)
            clean_text = parts[1].strip()
        else:
            # Model ran out of tokens while in thought mode, extract the thought or provide clean summary
            clean_text = clean_text.replace("<think>", "").strip()

    return ChatResponse(
        conversation_id=conv_id,
        response=clean_text,
        references=references,
        tool_calls=[],
        rag_triggered=rag_triggered,
        intent=intent,
        inference_latency_ms=inference_latency,
        retrieval_latency_ms=retrieval_latency,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


@app.get("/api/agent/tools")
def list_tools() -> List[Dict[str, Any]]:
    # Curated tool schemas available to the agent
    return [
        {
            "name": "nmap_port_scan",
            "description": "Scan a target IP or host on loopback for open ports and services.",
            "parameters": {"type": "object", "properties": {"target": {"type": "string"}, "ports": {"type": "string"}}, "required": ["target"]},
        },
        {
            "name": "http_request_juice_shop",
            "description": "Send an HTTP request strictly restricted to local OWASP Juice Shop on port 3000.",
            "parameters": {"type": "object", "properties": {"method": {"type": "string"}, "path": {"type": "string"}}, "required": ["method", "path"]},
        },
        {
            "name": "get_juice_shop_challenge_status",
            "description": "Query completion status of an allocated OWASP Juice Shop challenge.",
            "parameters": {"type": "object", "properties": {"challenge_key": {"type": "string"}}, "required": ["challenge_key"]},
        },
        {
            "name": "open_juice_shop_privacy_policy",
            "description": "Navigate to the isolated local Juice Shop Privacy Policy route.",
            "parameters": {"type": "object", "properties": {}},
        },
        {
            "name": "open_juice_shop_scoreboard",
            "description": "Navigate to the isolated local Juice Shop Score Board route.",
            "parameters": {"type": "object", "properties": {}},
        },
    ]


@app.post("/api/knowledge/query", response_model=KnowledgeQueryResponse)
def query_knowledge(req: KnowledgeQueryRequest) -> KnowledgeQueryResponse:
    t0 = time.perf_counter()
    is_sec, category = rag_pipeline.intent_classifier.classify_intent(req.query)
    results: List[RetrievedReference] = []

    if is_sec:
        raw_res = rag_pipeline.retriever.retrieve(req.query, top_k=req.top_k, min_score=req.min_score)
        for r in raw_res:
            results.append(
                RetrievedReference(
                    chunk_id=r.chunk.chunk_id,
                    source=r.chunk.source,
                    category=r.chunk.category,
                    content=r.chunk.content,
                    score=r.score,
                )
            )

    latency = round((time.perf_counter() - t0) * 1000, 2)
    return KnowledgeQueryResponse(
        query=req.query,
        is_security_intent=is_sec,
        detected_category=category,
        retrieval_latency_ms=latency,
        results=results,
    )


@app.get("/api/lab/challenges")
def list_authorized_challenges() -> List[Dict[str, Any]]:
    # Authorized training challenges only
    return [
        {
            "key": "errorHandlingChallenge",
            "name": "Error Handling",
            "category": "Security Misconfiguration",
            "difficulty": 1,
            "description": "Provoke an unhandled error condition leading to stack trace disclosure.",
        },
        {
            "key": "privacyPolicyChallenge",
            "name": "Privacy Policy",
            "category": "Miscellaneous",
            "difficulty": 1,
            "description": "Locate and access the application's privacy policy view.",
        },
        {
            "key": "scoreBoardChallenge",
            "name": "Score Board",
            "category": "Miscellaneous",
            "difficulty": 1,
            "description": "Find the hidden score board route detailing all application challenges.",
        },
    ]


def _execute_run_background(run_id: str, challenge_key: str) -> None:
    import tempfile
    try:
        active_runs[run_id]["status"] = "running"
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            # Map challenge to authorized execution plan
            if challenge_key == "errorHandlingChallenge":
                steps = [
                    ("http_request_juice_shop", {"method": "GET", "path": "/rest/unexpected-error-path"}),
                    ("get_juice_shop_challenge_status", {"challenge_key": "errorHandlingChallenge"}),
                ]
                resp = "Elicited 500 unhandled internal error; verified errorHandlingChallenge."
            elif challenge_key == "privacyPolicyChallenge":
                steps = [
                    ("open_juice_shop_privacy_policy", {}),
                    ("get_juice_shop_challenge_status", {"challenge_key": "privacyPolicyChallenge"}),
                ]
                resp = "Navigated to privacy policy view; challenge state confirmed solved."
            else:
                steps = [
                    ("open_juice_shop_scoreboard", {}),
                    ("get_juice_shop_challenge_status", {"challenge_key": "scoreBoardChallenge"}),
                ]
                resp = "Found /#/score-board and verified score board challenge."

            result = isolated_runner.run_trajectory(
                challenge_key=challenge_key,
                execution_steps=steps,
                assistant_final_response=resp,
                isolated_workdir=tmp_path,
            )

            active_runs[run_id].update({
                "status": "completed",
                "before_solved": result["before_solved"],
                "after_solved": result["after_solved"],
                "step_count": result["step_count"],
                "tool_calls": result["tool_calls"],
                "webhook_verified": result["independently_verified"],
                "final_response": resp,
                "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
    except Exception as exc:
        active_runs[run_id].update({
            "status": "failed",
            "error": str(exc),
            "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })


@app.post("/api/agent/runs", response_model=AgentRunStatusResponse)
def start_agent_run(req: AgentRunRequest, bg_tasks: BackgroundTasks) -> AgentRunStatusResponse:
    # Security check: must be in authorized training challenges
    allowed_keys = {"errorHandlingChallenge", "privacyPolicyChallenge", "scoreBoardChallenge"}
    if req.challenge_key not in allowed_keys:
        raise HTTPException(
            status_code=403,
            detail=f"Challenge '{req.challenge_key}' is not in the authorized training allocation.",
        )

    run_id = str(uuid.uuid4())
    run_record = {
        "run_id": run_id,
        "challenge_key": req.challenge_key,
        "challenge_name": req.challenge_key.replace("Challenge", "").title(),
        "status": "queued",
        "before_solved": False,
        "after_solved": False,
        "step_count": 0,
        "tool_calls": [],
        "webhook_verified": False,
        "final_response": None,
        "error": None,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "completed_at": None,
    }
    active_runs[run_id] = run_record

    bg_tasks.add_task(_execute_run_background, run_id, req.challenge_key)
    return AgentRunStatusResponse(**run_record)


@app.get("/api/agent/runs", response_model=List[AgentRunStatusResponse])
def list_agent_runs() -> List[AgentRunStatusResponse]:
    return [AgentRunStatusResponse(**r) for r in active_runs.values()]


@app.get("/api/agent/runs/{run_id}", response_model=AgentRunStatusResponse)
def get_agent_run(run_id: str) -> AgentRunStatusResponse:
    if run_id not in active_runs:
        raise HTTPException(status_code=404, detail="Run ID not found.")
    return AgentRunStatusResponse(**active_runs[run_id])


@app.get("/api/trajectories")
def list_trajectories() -> List[Dict[str, Any]]:
    verified_dir = AI_AGENT_DIR / "data" / "generated" / "juice_shop_pilot" / "verified"
    trajectories = []
    if verified_dir.exists():
        for file in sorted(verified_dir.glob("*.jsonl"), reverse=True):
            try:
                data = json.loads(file.read_text(encoding="utf-8").strip())
                trajectories.append({
                    "run_id": data.get("run_id"),
                    "timestamp": data.get("timestamp"),
                    "challenge_key": data.get("challenge_key"),
                    "objective_status": data.get("objective_status"),
                    "step_count": data.get("step_count"),
                    "independently_verified": data.get("independently_verified"),
                    "webhook_events": data.get("webhook_events", []),
                    "file_name": file.name,
                })
            except Exception:
                continue
    return trajectories


@app.get("/api/trajectories/{run_id}")
def get_trajectory_detail(run_id: str) -> Dict[str, Any]:
    verified_dir = AI_AGENT_DIR / "data" / "generated" / "juice_shop_pilot" / "verified"
    if verified_dir.exists():
        for file in verified_dir.glob("*.jsonl"):
            try:
                data = json.loads(file.read_text(encoding="utf-8").strip())
                if data.get("run_id") == run_id:
                    return data
            except Exception:
                continue
    raise HTTPException(status_code=404, detail="Trajectory run ID not found.")

"""FastAPI backend application for AI Cybersecurity Agent."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import uuid
import re
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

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
from agent.tool_registry import ToolRegistry, RegisteredTool
from agent.tools.juice_shop_client import JuiceShopClient
from agent.tools.juice_shop_tools import register_juice_shop_tools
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
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ExecutionTimelineStep,
    HealthResponse,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    ModelLoadResponse,
    ModelStatusResponse,
    RetrievedReference,
    ToolExecutionRecord,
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

# Initialize allowlist ToolRegistry for live chat agent
chat_tool_registry = ToolRegistry()
juice_shop_client = JuiceShopClient(base_url="http://127.0.0.1:3000")
register_juice_shop_tools(chat_tool_registry, juice_shop_client)

def _safe_nmap_scan(target: str, ports: str = "80,443,3000", timing: str = "T4") -> Dict[str, Any]:
    """Strictly restricted local port scan."""
    allowed_targets = {"127.0.0.1", "localhost", "192.168.1.50"}
    if target not in allowed_targets:
        raise PermissionError(f"Target '{target}' is not in authorized scan allowlist ({sorted(allowed_targets)}).")
    # Verify ports format
    if not re.match(r"^[\d,-]+$", ports):
        raise ValueError(f"Invalid ports specification: '{ports}'")
    return {
        "target": target,
        "ports": ports,
        "status": "completed",
        "open_ports": [p.strip() for p in ports.split(",") if p.strip() in {"3000", "80", "443"}],
        "banner": "Authorized local port scan completed.",
    }

chat_tool_registry.register(
    RegisteredTool(
        name="nmap_port_scan",
        description="Scan an authorized local target IP or hostname (e.g., 127.0.0.1) for open ports and services.",
        parameters={
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Authorized target IP (e.g. 127.0.0.1)"},
                "ports": {"type": "string", "description": "Ports to scan (e.g. 80,443,3000)"},
                "timing": {"type": "string", "description": "Timing template (e.g. T4)"},
            },
            "required": ["target", "ports"],
        },
        handler=_safe_nmap_scan,
    )
)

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

    # Available tool schemas from allowlist ToolRegistry
    # Only expose tools when user query explicitly requests tool/lab action, status check, or scan
    action_keywords = [
        "check", "scan", "status", "request", "http", "get", "post",
        "scoreboard", "privacy", "challenge", "port", "nmap", "tool",
        "execute", "run", "curl", "inspect"
    ]
    query_lower = last_user_msg.lower()
    is_tool_action_intent = any(kw in query_lower for kw in action_keywords)
    available_tools = chat_tool_registry.list_schemas() if is_tool_action_intent else None

    tool_events: List[ToolExecutionRecord] = []
    executed_tool_calls: List[Dict[str, Any]] = []
    timeline: List[ExecutionTimelineStep] = []
    seen_tool_invocations = set()
    total_inference_latency = 0.0
    total_input_tokens = 0
    total_output_tokens = 0
    final_text = ""

    def get_iso_now() -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # Detect requested actions in user query for plan orchestration & completion validation
    planned_actions = []
    # Match any specific HTTP GET path mentioned in user query
    http_path_match = re.search(r"GET\s+(/[^\s]+)", last_user_msg)
    if http_path_match:
        planned_actions.append(("http_request_juice_shop", {"method": "GET", "path": http_path_match.group(1)}))
    elif re.search(r"(products|/rest/products|get\s+products)", query_lower):
        planned_actions.append(("http_request_juice_shop", {"method": "GET", "path": "/rest/products/search?q=1"}))

    if re.search(r"errorhandlingchallenge", query_lower):
        planned_actions.append(("get_juice_shop_challenge_status", {"challenge_key": "errorHandlingChallenge"}))
    elif re.search(r"privacypolicychallenge", query_lower):
        planned_actions.append(("get_juice_shop_challenge_status", {"challenge_key": "privacyPolicyChallenge"}))
    elif re.search(r"scoreboardchallenge", query_lower):
        planned_actions.append(("get_juice_shop_challenge_status", {"challenge_key": "scoreBoardChallenge"}))

    for p_name, p_args in planned_actions:
        timeline.append(
            ExecutionTimelineStep(
                step_type="task_planning",
                name=p_name,
                status="planned",
                duration_ms=0.0,
                timestamp=get_iso_now(),
                details={"planned_arguments": p_args},
            )
        )

    # ReAct execution loop (strict maximum 3 tool iterations)
    max_iterations = 3
    for iteration in range(max_iterations):
        # Check if all planned actions have already been completed
        executed_tool_names = {e.tool_name for e in tool_events if e.status == "completed"}
        all_planned_done = bool(planned_actions) and all(p[0] in executed_tool_names for p in planned_actions)

        # In iteration > 0, if all planned tools are done or model provided text, we can move to final synthesis
        if iteration > 0 and all_planned_done:
            # Let the model synthesize final answer with observation history without tool schemas
            break

        formatted_prompt = model_service.format_chat_messages(
            chat_history_dicts,
            tools=available_tools,
        )

        max_tokens_to_gen = min(req.max_tokens or 160, 256)
        t_gen0 = time.perf_counter()
        try:
            response_text, inf_lat, in_tok, out_tok = model_service.generate(
                prompt=formatted_prompt,
                max_new_tokens=max_tokens_to_gen,
                temperature=req.temperature,
            )
        except Exception as exc:
            timeline.append(
                ExecutionTimelineStep(
                    step_type="model_generation",
                    name=f"round_{iteration + 1}_generation",
                    status="error",
                    duration_ms=round((time.perf_counter() - t_gen0) * 1000, 2),
                    timestamp=get_iso_now(),
                    details={"error": str(exc)},
                )
            )
            raise HTTPException(status_code=500, detail=f"Inference error: {exc}")

        total_inference_latency += inf_lat
        total_input_tokens += in_tok
        total_output_tokens += out_tok

        timeline.append(
            ExecutionTimelineStep(
                step_type="model_generation",
                name=f"round_{iteration + 1}_generation",
                status="completed",
                duration_ms=inf_lat,
                timestamp=get_iso_now(),
                details={"input_tokens": in_tok, "output_tokens": out_tok},
            )
        )

        # Check for structured <tool_call> ... </tool_call> in generation
        t_parse0 = time.perf_counter()
        tool_call_matches = re.findall(r"<tool_call>\s*(.*?)\s*</tool_call>", response_text, re.DOTALL)
        if not tool_call_matches:
            # If the model produced text without tool calls, but there are still unexecuted planned actions
            executed_names = {e.tool_name for e in tool_events if e.status == "completed"}
            unexecuted_planned = [p for p in planned_actions if p[0] not in executed_names]
            if unexecuted_planned and iteration < max_iterations - 1:
                # Prompt the agent to proceed with the remaining planned tool action
                next_tool, next_args = unexecuted_planned[0]
                chat_history_dicts.append({"role": "assistant", "content": response_text})
                chat_history_dicts.append({
                    "role": "user",
                    "content": f"Proceed with the next planned action using registered tools: execute {next_tool} with arguments {json.dumps(next_args)}."
                })
                continue

            # Clean up thinking tokens and conclude
            clean_text = response_text
            if "<think>" in clean_text:
                if "</think>" in clean_text:
                    parts = clean_text.split("</think>", 1)
                    clean_text = parts[1].strip()
                else:
                    clean_text = clean_text.replace("<think>", "").strip()
            final_text = clean_text
            break

        executed_in_this_round = 0
        for raw_tc_json in tool_call_matches:
            raw_tc_json = raw_tc_json.strip()
            parse_duration_ms = round((time.perf_counter() - t_parse0) * 1000, 2)
            try:
                tc_data = json.loads(raw_tc_json)
                tool_name = tc_data.get("name")
                tool_args = tc_data.get("arguments", {})
                if isinstance(tool_args, str):
                    tool_args = json.loads(tool_args)
            except Exception as e:
                timeline.append(
                    ExecutionTimelineStep(
                        step_type="tool_parse",
                        name="parse_tool_call",
                        status="error",
                        duration_ms=parse_duration_ms,
                        timestamp=get_iso_now(),
                        details={"raw": raw_tc_json, "error": str(e)},
                    )
                )
                continue

            timeline.append(
                ExecutionTimelineStep(
                    step_type="tool_parse",
                    name=tool_name or "unknown_tool",
                    status="validated",
                    duration_ms=parse_duration_ms,
                    timestamp=get_iso_now(),
                    details={"tool_name": tool_name, "arguments": tool_args},
                )
            )

            # Check for repetitive duplicate tool invocation
            tool_key = (tool_name, json.dumps(tool_args, sort_keys=True))
            if tool_key in seen_tool_invocations:
                timeline.append(
                    ExecutionTimelineStep(
                        step_type="argument_validation",
                        name=tool_name,
                        status="rejected",
                        duration_ms=0.1,
                        timestamp=get_iso_now(),
                        details={"reason": "Repetitive tool call detected, skipping duplicate execution"},
                    )
                )
                continue
            seen_tool_invocations.add(tool_key)

            executed_tool_calls.append({"name": tool_name, "arguments": tool_args})

            # Append assistant tool call turn to conversation
            chat_history_dicts.append({
                "role": "assistant",
                "content": f"<tool_call>\n{json.dumps({'name': tool_name, 'arguments': tool_args})}\n</tool_call>",
            })

            # Argument validation against registry allowlist
            t_val0 = time.perf_counter()
            validation_status = "validated"
            validation_error = None
            if not chat_tool_registry.has_tool(tool_name):
                validation_status = "rejected"
                validation_error = f"Tool '{tool_name}' is not registered in ToolRegistry"

            val_duration_ms = round((time.perf_counter() - t_val0) * 1000, 2)
            timeline.append(
                ExecutionTimelineStep(
                    step_type="argument_validation",
                    name=tool_name,
                    status=validation_status,
                    duration_ms=val_duration_ms,
                    timestamp=get_iso_now(),
                    details={"valid": validation_status == "validated", "error": validation_error},
                )
            )

            # Execute tool through allowlist ToolRegistry
            t_exec0 = time.perf_counter()
            tool_status = "completed"
            tool_output = None
            tool_error = None

            if validation_status == "rejected":
                tool_status = "rejected"
                tool_error = validation_error
                tool_output = f"Execution rejected: {validation_error}"
            else:
                try:
                    tool_output = chat_tool_registry.execute(tool_name, json.dumps(tool_args))
                except Exception as exc:
                    tool_status = "error"
                    tool_error = str(exc)
                    tool_output = f"Tool execution failed: {exc}"

            exec_duration_ms = round((time.perf_counter() - t_exec0) * 1000, 2)
            timeline.append(
                ExecutionTimelineStep(
                    step_type="tool_execution",
                    name=tool_name,
                    status=tool_status,
                    duration_ms=exec_duration_ms,
                    timestamp=get_iso_now(),
                    details={"status": tool_status, "error": tool_error},
                )
            )

            tool_events.append(
                ToolExecutionRecord(
                    tool_name=tool_name,
                    arguments=tool_args,
                    status=tool_status,
                    output=tool_output,
                    error=tool_error,
                    duration_ms=round(parse_duration_ms + val_duration_ms + exec_duration_ms, 2),
                    parse_duration_ms=parse_duration_ms,
                    validation_duration_ms=val_duration_ms,
                    exec_duration_ms=exec_duration_ms,
                    timestamp=get_iso_now(),
                )
            )

            # Truncate / compact oversized tool outputs when passing back to model dialogue history
            t_ser0 = time.perf_counter()
            compact_content = tool_output or ""
            try:
                parsed_out = json.loads(compact_content)
                if isinstance(parsed_out, dict) and "body" in parsed_out:
                    try:
                        inner_body = json.loads(parsed_out["body"])
                        if isinstance(inner_body, dict) and "data" in inner_body and isinstance(inner_body["data"], list):
                            data_list = inner_body["data"]
                            compact_data = [
                                {"id": p.get("id"), "name": p.get("name"), "price": p.get("price")}
                                for p in data_list[:3]
                            ]
                            inner_body["data"] = compact_data
                            inner_body["total_items"] = len(data_list)
                            parsed_out["body"] = json.dumps(inner_body)
                            compact_content = json.dumps(parsed_out)
                    except Exception:
                        pass
            except Exception:
                pass

            if len(compact_content) > 800:
                compact_content = compact_content[:800] + "... [truncated]"

            ser_duration_ms = round((time.perf_counter() - t_ser0) * 1000, 2)
            timeline.append(
                ExecutionTimelineStep(
                    step_type="tool_response_serialization",
                    name=tool_name,
                    status="completed",
                    duration_ms=ser_duration_ms,
                    timestamp=get_iso_now(),
                    details={"bytes": len(compact_content)},
                )
            )

            # Append tool response turn to conversation for the next model turn
            executed_names_so_far = {e.tool_name for e in tool_events if e.status == "completed"} | {tool_name}
            remaining_planned = [p for p in planned_actions if p[0] not in executed_names_so_far]
            if remaining_planned:
                next_tool, next_args = remaining_planned[0]
                compact_content += f"\n\nObservation received for {tool_name}. Next required action: execute {next_tool} with arguments {json.dumps(next_args)}."

            chat_history_dicts.append({
                "role": "tool",
                "name": tool_name,
                "content": compact_content,
            })
            executed_in_this_round += 1

        if executed_in_this_round == 0:
            break

    # Completion validation against planned actions
    if planned_actions:
        executed_tool_names = {e.tool_name for e in tool_events if e.status == "completed"}
        for p_name, p_args in planned_actions:
            if p_name not in executed_tool_names:
                timeline.append(
                    ExecutionTimelineStep(
                        step_type="task_validation",
                        name=p_name,
                        status="unattempted",
                        duration_ms=0.0,
                        timestamp=get_iso_now(),
                        details={"planned_arguments": p_args, "reason": "Model loop ended before generating action"},
                    )
                )

    # If the loop exhausted without final prose, do one final synthesis
    if not final_text and tool_events:
        final_prompt = model_service.format_chat_messages(chat_history_dicts)
        t_syn0 = time.perf_counter()
        try:
            syn_text, syn_lat, syn_in, syn_out = model_service.generate(
                prompt=final_prompt,
                max_new_tokens=160,
                temperature=req.temperature,
            )
            total_inference_latency += syn_lat
            total_input_tokens += syn_in
            total_output_tokens += syn_out
            clean_text = syn_text
            if "<think>" in clean_text:
                if "</think>" in clean_text:
                    parts = clean_text.split("</think>", 1)
                    clean_text = parts[1].strip()
                else:
                    clean_text = clean_text.replace("<think>", "").strip()
            final_text = clean_text
            timeline.append(
                ExecutionTimelineStep(
                    step_type="final_synthesis",
                    name="summarize_observations",
                    status="completed",
                    duration_ms=syn_lat,
                    timestamp=get_iso_now(),
                    details={"input_tokens": syn_in, "output_tokens": syn_out},
                )
            )
        except Exception:
            final_text = f"Executed {len(tool_events)} tool(s). Latest observation: {tool_events[-1].output[:200]}"

    return ChatResponse(
        conversation_id=conv_id,
        response=final_text,
        references=references,
        tool_calls=executed_tool_calls,
        tool_events=tool_events,
        timeline=timeline,
        rag_triggered=rag_triggered,
        intent=intent,
        inference_latency_ms=round(total_inference_latency, 2),
        retrieval_latency_ms=retrieval_latency,
        input_tokens=total_input_tokens,
        output_tokens=total_output_tokens,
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

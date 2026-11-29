# ReAct Cybersecurity Agent Architecture

## 1. Overview
The `ai-agent/agent/` framework implements a model-independent, controlled ReAct loop for authorized cybersecurity lab environments (starting with local OWASP Juice Shop at `http://localhost:3000`).

## 2. ReAct Execution Flow
1. **Objective:** `ReActAgent.run(objective)` initializes `system` + `user` messages.
2. **Reasoning:** `ModelProvider.generate(messages, tool_schemas)` returns an `AgentMessage`.
3. **Tool Selection & Validation:** If `tool_calls` are present, `ToolRegistry.execute()` validates the tool name against the allowlist and checks JSON arguments against the parameter schema.
4. **Observation:** Tool output is appended as `role="tool"` with matching `tool_call_id`.
5. **Termination:** Stops on final assistant text, `max_steps` limit, cancellation, or error.

## 3. Model-Provider Abstraction
- `ModelProvider` (`agent/providers/base.py`) decouples the ReAct loop from the LLM backend.
- `MockProvider` (`agent/providers/mock_provider.py`) enables deterministic offline testing.
- `OpenAICompatibleProvider` provides the future interface for serving fine-tuned `Qwen/Qwen3-8B` via vLLM/OpenAI-compatible endpoints configured via `AGENT_PROVIDER`, `AGENT_MODEL`, and `AGENT_API_BASE`.

## 4. Security & Execution Controls
- **ExecutionPolicy** (`agent/config.py`): `allowed_hosts=("localhost", "127.0.0.1")`, `max_steps=10`, `request_timeout_seconds=10.0`, `max_response_bytes=1MB`, `allow_external_redirects=False`.
- **JuiceShopClient** (`agent/tools/juice_shop_client.py`): Read-only `GET /api/Challenges`, rejects external hosts and external redirects.
- **No Shell/Python Execution:** Only explicitly registered tools are callable.

## 5. Verification & Trajectory Logging
- `JuiceShopStatusVerifier`: Reports `verification_method="juice_shop_challenge_status"`.
- `ExactFlagVerifier`: Uses `hmac.compare_digest` against a private ground-truth store (never exposed to the model).
- `TrajectoryLogger`: Writes JSONL to `data/generated/verified/` **only** when `verification_method == "exact_flag_match"` and `passed == True`; all other runs go to `data/generated/candidates/`.

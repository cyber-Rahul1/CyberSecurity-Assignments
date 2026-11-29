# Provider Readiness Audit

## 1. Provider Implementation Status
- `OpenAICompatibleProvider` (`agent/providers/base.py`) is **ready**: supports `api_base`, `api_key` via `AGENT_API_KEY`, `model_name`, `timeout`, multi-turn `messages`, and structured `tool_calls` with `tool_call_id` preservation.
- `provider_check.py` validates environment variables and probes `GET /models` without exposing credentials.

## 2. Qwen3-8B Structured Tool-Calling Compatibility
- Requires an OpenAI-compatible server (e.g., vLLM with `--enable-auto-tool-choice --tool-call-parser hermes` or Qwen3 tool parser) so `choices[0].message.tool_calls` returns structured JSON `arguments`.

## 3. Network Isolation Status
- Juice Shop (`node build/app`) listens on `0.0.0.0:3000` / `[::]:3000`.
- **Control:** Windows Firewall inbound block rule `OWASP Juice Shop - Block External Port 3000` (`Enabled=True`, `Action=Block`, `Profile=Any`) prevents external access while `127.0.0.1:3000` remains accessible locally.

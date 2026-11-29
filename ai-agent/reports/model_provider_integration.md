# Model Provider Integration

## 1. Overview
`OpenAICompatibleProvider` (`ai-agent/agent/providers/base.py`) implements `ModelProvider.generate(messages, tools)` against any OpenAI-compatible `/chat/completions` endpoint (including future local/cloud `Qwen/Qwen3-8B` vLLM servers).

## 2. Environment Configuration (`ai-agent/.env.example`)
```dotenv
AGENT_PROVIDER=openai_compatible
AGENT_MODEL=Qwen/Qwen3-8B
AGENT_API_BASE=http://127.0.0.1:8000/v1
AGENT_API_KEY=your_api_key_here
JUICE_SHOP_URL=http://127.0.0.1:3000
```

## 3. Capabilities
- Multi-turn `messages` serialization.
- Structured `tools` schema passing and `tool_calls` response parsing.
- Configurable request timeouts and HTTP/JSON error handling.
- Verified offline via mocked HTTP responses in `test_openai_provider_and_http_tools.py`.

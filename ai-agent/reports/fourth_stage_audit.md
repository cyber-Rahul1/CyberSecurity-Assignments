# Fourth-Stage Training Dataset Audit

## 1. Sequence-Length Comparison (Exact Qwen3-8B Tokens)
| Limit | Exploit/Agentic Truncated | Exploit Tokens Retained % | Tool-Call Truncated | Tool-Call Tokens Retained % | Knowledge Tokens Retained % |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4096 | 4509 (91.05%) | 58.45% | 466 (28.23%) | 84.81% | 100.0% |
| 8192 | 1026 (20.72%) | 95.65% | 49 (2.97%) | 97.67% | 100.0% |
| 16384 | 9 (0.18%) | 99.83% | 2 (0.12%) | 99.98% | 100.0% |
| 32768 | 2 (0.04%) | 100.0% | 0 (0.0%) | 100.0% | 100.0% |

## 2. Tool-Call Replay Audit (1,651 records)
- **Valid structured tool calls:** `1426` (0 invalid)
- **Without structured tool calls (225):** `{'ordinary_conversation_without_tool_calls': 225}`

## 3. Recommendation
- **Recommended `max_seq_length`:** `8192` — 8192 retains >90% of exploit_agentic and >95% of tool_call_replay tokens while keeping truncation low; cloud GPU VRAM compatibility must be verified with an actual training memory test.

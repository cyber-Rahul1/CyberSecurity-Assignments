# Third-Stage Dataset Audit (Exact Qwen3-8B Tokenization)

- **Model Tokenizer:** `Qwen/Qwen3-8B`
- **Records Processed:** `8,254` | **Failures:** `0`
- **Total Raw Tokens:** `39,460,408` | **Total Capped (4096) Tokens:** `24,607,630`

## Token Distribution by Category
| Category | Count | Raw Tokens (%) | Mean | Median | P90 | P95 | P99 | Max | >4096 | Capped Tokens (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `exploit_agentic` | 4,952 | 33,726,320 (85.47%) | 6810.65 | 6774 | 9235 | 10150 | 12186 | 33,619 | 4,509 | 19,712,723 (80.11%) |
| `cybersecurity_knowledge` | 1,651 | 210,272 (0.53%) | 127.36 | 113 | 224 | 253 | 311 | 371 | 0 | 210,272 (0.85%) |
| `tool_call_replay` | 1,651 | 5,523,816 (14.0%) | 3345.74 | 3135 | 5771 | 7136 | 10857 | 17,212 | 466 | 4,684,635 (19.04%) |

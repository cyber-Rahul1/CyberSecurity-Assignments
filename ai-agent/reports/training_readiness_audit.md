# Qwen3-8B Training Readiness Audit

## 1. Verified Record Counts & Split Isolation
Independently verified by streaming `deduplicated.jsonl`, `clean.jsonl`, `train.jsonl`, `validation.jsonl`, and `evaluation.jsonl`:
- **Deduplicated:** `276,567`
- **Clean:** `275,774` (`793` in `review_required.jsonl`)
- **Train:** `247,964`
- **Validation:** `27,720`
- **Evaluation:** `90`
- **Split Sum:** `275,774` (exact match with `clean.jsonl`)
- **Independent Leakage Check:** `train_eval_hash_overlap = 0`, `val_eval_hash_overlap = 0`.

## 2. Source Distribution in Training (`247,964` records)
| Source Dataset | Train Count | Train % |
| :--- | ---: | ---: |
| `nemotron_agentic` | 230,444 | 92.93% |
| `hermes_function_calling` | 8,979 | 3.62% |
| `agentic_red_team` | 4,475 | 1.80% |
| `cybersecurity_reasoning` | 3,598 | 1.45% |
| `pentestr1_chat` | 468 | 0.19% |

**Finding:** `nemotron_agentic` heavily dominates training at **92.93%**. Unweighted training on `train.jsonl` will overwhelm cybersecurity-specific reasoning and pentesting behavior.

## 3. Evaluation-Set Adequacy Assessment
- **Total Challenge Groups:** 31 (`23` train, `5` validation, `3` evaluation: `challenge:cs_002`, `challenge:fd_008`, `challenge:tc_006` with 30 records each = `90` records).
- **Tool-Call Coverage:** `0 / 90` evaluation records contain `tool_calls`.
- **Assessment:** **Not representative** for agentic penetration-testing evaluation. The 3 challenge groups come from `cybersecurity_reasoning` (`target_item`) and test static knowledge/reasoning rather than multi-turn tool execution.
- **Recommendation:** Keep the current 90-record set only as a knowledge/reasoning sanity check, and build a dedicated agentic benchmark (e.g., authorized CTF/lab tasks with exact flag matching) for true agentic evaluation.

## 4. 60/20/20 Training Blend Feasibility
Target blend: **60% exploit/agentic**, **20% cybersecurity knowledge**, **20% tool-call replay**.
- **Exploit/Agentic (`pentestr1_chat` + `agentic_red_team`):** Currently `4,943` records (`1.99%` of `train.jsonl`). Self-generated verified trajectories are not yet collected.
- **Knowledge (`cybersecurity_reasoning`):** Currently `3,598` records (`1.45%`).
- **Tool-Call Replay (`nemotron_agentic` + `hermes_function_calling`):** Currently `239,423` records (`96.56%`).
- **Conclusion:** Achieving 60/20/20 requires **subsampling** `nemotron_agentic` (e.g., to ~2,000–3,000 records) and/or **generating verified trajectories** from the ReAct agent before training.

## 5. Licensing & Provenance Summary
- `nvidia/Nemotron-Agentic-v1`: `license` field preserved per record (e.g., `cc-by-4.0` / NVIDIA open dataset terms; attribution required).
- `NousResearch/hermes-function-calling-v1`: Apache-2.0 / open-source function-calling aggregation (verify upstream Glaive/Nous terms for commercial redistribution).
- `supersamdev/pentestr1-chat`, `dpevzner/Cybersecurity_Reasoning_Dataset`, `sh111111111111111/agentic_red_team`: Hugging Face community datasets; verify individual repo cards before commercial redistribution.

## 6. Outstanding Requirements Before Training
1. Implement the ReAct agent and controlled lab tool-execution harness (`ai-agent/agent/`) to generate verified trajectories.
2. Create a balanced 60/20/20 training mixture script (subsampling Nemotron rather than training on all 230k+ Nemotron rows).
3. Establish an agentic evaluation benchmark with tool-use and exact flag matching.

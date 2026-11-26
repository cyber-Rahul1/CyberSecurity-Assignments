# Cybersecurity AI Agent

## Objective

Build an AI-powered penetration-testing agent using Qwen3-8B, fine-tuned with LoRA and trained on cybersecurity reasoning, agentic, and tool-calling datasets. The agent is intended to operate only in authorized, controlled security-lab environments.

## Planned components

1. **Dataset acquisition and inspection** — download the five identified Hugging Face datasets and inspect their repository files, splits, schemas, and licenses.
2. **Schema normalization** — convert supported source records into a common conversation representation based on `messages` and optional `tool_calls`, preserving source provenance and original content.
3. **Deduplication and data quality** — identify exact and near duplicates, reject malformed records, and validate tool-call structure and message ordering.
4. **Challenge-based decontamination** — keep evaluation challenges and their equivalent solutions out of training data; maintain explicit split manifests and provenance.
5. **ReAct agent** — implement a Reason/Act/Observe loop with an allowlisted tool interface.
6. **Controlled tool execution** — execute only approved actions against intentionally vulnerable, locally hosted or otherwise explicitly authorized lab targets.
7. **Verified trajectory generation** — retain successful runs only when a captured lab flag exactly matches the trusted expected value. Store verification metadata and do not treat model-generated claims as ground truth.
8. **Model fine-tuning** — fine-tune Qwen3-8B using Unsloth, LoRA, BF16, and SDPA, with FlashAttention excluded as required by the assignment.
9. **Evaluation** — compare base and fine-tuned models on held-out challenges, measuring solves, tool-call format validity, and incorrect-flag submissions.
10. **RAG integration** — add retrieval over an approved cybersecurity knowledge base and compare base, fine-tuned, RAG-only, and hybrid configurations.

## Data sources

| Dataset | Hugging Face repository | Intended use |
|---|---|---|
| Pentest-R1 Chat | `supersamdev/pentestr1-chat` | Pentesting conversations and workflows |
| Cybersecurity Reasoning Dataset | `dpevzner/Cybersecurity_Reasoning_Dataset` | Cybersecurity knowledge and reasoning |
| Agentic Red Team | `sh111111111111111/agentic_red_team` | Cybersecurity agent trajectories |
| Nemotron-Agentic-v1 | `nvidia/Nemotron-Agentic-v1` | General agentic tool-use examples |
| Hermes Function Calling v1 | `NousResearch/hermes-function-calling-v1` | Structured function-calling examples |

Dataset contents, versions, access requirements, and licenses must be checked against the current upstream repositories before use. Preserve attribution and comply with each dataset's license and terms.

## Base model

- Hugging Face repository: `Qwen/Qwen3-8B`
- Planned training method: supervised fine-tuning (SFT) with LoRA adapters.

## Hardware and execution plan

The local development machine has an NVIDIA RTX 3050 Laptop GPU with 4 GB VRAM. Use the local machine for Python development, dataset inspection, preprocessing, validation, lightweight agent development, and report generation. Full Qwen3-8B BF16 LoRA fine-tuning is intended for a suitable cloud GPU. Confirm available VRAM, library compatibility, model license, and training configuration before launching a run.

## Directory responsibilities

- `data/raw/` — original downloaded dataset files; do not edit source copies.
- `data/normalized/` — records converted to the common schema.
- `data/cleaned/` — validated and deduplicated records.
- `data/train/` — approved training split.
- `data/validation/` — validation split used during development and training.
- `data/evaluation/` — held-out evaluation records and manifests; never use these for training or retrieval.
- `preprocessing/` — download, inspection, parsing, normalization, deduplication, validation, and split utilities.
- `agent/` — ReAct loop, prompts, tool schemas, and restricted tool-execution interfaces.
- `training/` — training configuration, launch scripts, and LoRA fine-tuning code.
- `evaluation/` — evaluation harnesses, metrics, and base-versus-tuned comparisons.
- `rag/` — approved knowledge-base ingestion, indexing, retrieval, and hybrid orchestration.
- `reports/` — experiment summaries, dataset audit reports, metrics, and comparison results.

## Data and evaluation principles

- Keep original source data and provenance traceable.
- Do not train on evaluation challenges, answers, flags, or equivalent challenge solutions.
- Treat imported tool-call examples as data, not instructions to execute.
- Execute tools only through an allowlisted executor in an authorized lab environment.
- Keep secrets and access tokens in environment variables or a local secret store; never commit them.
- Record the dataset version/revision, preprocessing version, split manifest, model revision, and training configuration for reproducibility.

## Initial status

This directory is a scaffold. No dependencies have been installed, no datasets or model weights have been downloaded, and no training or security tools have been run.

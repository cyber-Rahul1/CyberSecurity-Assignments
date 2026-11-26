# CyberSecurity Assignments

This workspace contains two independent cybersecurity-related engineering assignments. They share a parent directory for convenience, but each project has its own scope, dependencies, implementation, and documentation.

## Projects

### 1. Cybersecurity AI Agent (`ai-agent/`)

A research and engineering project to prepare cybersecurity and agentic datasets, build a controlled ReAct agent for authorized lab environments, fine-tune Qwen3-8B with LoRA, evaluate the tuned model, and compare fine-tuning with a RAG-plus-fine-tuning approach.

The local development machine has an NVIDIA RTX 3050 Laptop GPU with 4 GB VRAM. Local work is intended for dataset engineering and lightweight development. Full Qwen3-8B BF16 LoRA training is planned for a suitable cloud GPU.

See [`ai-agent/README.md`](ai-agent/README.md) for the project plan, data sources, and component responsibilities.

### 2. Web Security Scanning Dashboard (`frontend-dashboard/`)

A frontend-only dashboard for security analysts to manage authorized targets, initiate simulated scans, inspect findings, and generate reports. The interface will use a mock API; real scanning and backend logic are outside this assignment's scope.

See [`frontend-dashboard/README.md`](frontend-dashboard/README.md) for the required stack and screens.

## Workspace layout

```text
CyberSecurity-Assignments/
├── README.md
├── .gitignore
├── ai-agent/
│   ├── README.md
│   ├── data/
│   │   ├── raw/
│   │   ├── normalized/
│   │   ├── cleaned/
│   │   ├── train/
│   │   ├── validation/
│   │   └── evaluation/
│   ├── preprocessing/
│   ├── agent/
│   ├── training/
│   ├── evaluation/
│   ├── rag/
│   └── reports/
└── frontend-dashboard/
    └── README.md
```

## Navigation

- Work on dataset downloads, inspection, normalization, deduplication, agent workflows, model training, evaluation, and RAG inside `ai-agent/`.
- Work on the React dashboard exclusively inside `frontend-dashboard/`.
- Keep credentials, downloaded datasets, model weights, checkpoints, and generated training artifacts out of Git.

## Initial status

This repository is a workspace scaffold only. Dependencies have not been installed, datasets and model weights have not been downloaded, and neither application has been generated.

# AI Cybersecurity Agent — Full-Stack Application Integration Report

**Date:** November 30, 2026  
**Project:** AI Cybersecurity Agent (`CyberSecurity-Assignments/ai-agent/`)  
**Backend:** FastAPI on `http://127.0.0.1:8000`  
**Frontend:** React 18 + Vite + Tailwind CSS + Lucide Icons on `http://127.0.0.1:5173`  
**Isolation Guarantee:** Completely decoupled and isolated from `frontend-dashboard/`.

---

## 1. Executive Summary

A dedicated, operational full-stack application has been created specifically for the AI Cybersecurity Agent project. The web interface enables live interaction with the fine-tuned Qwen3-0.6B + LoRA model (native BF16, PyTorch SDPA, unquantized), selective RAG exploration, live ReAct agent trajectory monitoring, automated training challenge runs against OWASP Juice Shop in isolated database sandboxes, and verification audit reviews.

---

## 2. Architecture & Design

### 2.1 Backend Architecture (`ai-agent/backend/`)
- **FastAPI Core (`app/main.py`):** Configured with loopback binding (`127.0.0.1:8000`) and CORS restricted to local frontend hosts (`http://127.0.0.1:5173`, `http://localhost:5173`).
- **Model Service Singleton (`app/model_service.py`):**
  - Verifies the SHA-256 integrity of `outputs/qwen3_06b_full_bf16_lora_8192/final_adapter/adapter_model.safetensors` (`FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4`) prior to loading.
  - Loads base model `Qwen/Qwen3-0.6B` and attaches LoRA weights in native `torch.bfloat16` with SDPA attention.
  - Dynamically monitors GPU VRAM allocation and device status.
- **Selective RAG Pipeline (`agent/rag/`):**
  - Integrated via `RAGPipeline` (intent gating, BM25 retrieval across curated cybersecurity corpora, score thresholding, source attribution).
- **Authorized Lab & Runner (`agent/verification/isolated_runner.py`):**
  - Enforces challenge authorization: only permitted training challenges (`errorHandlingChallenge`, `privacyPolicyChallenge`, `scoreBoardChallenge`) can be executed.
  - Clones the primary Juice Shop database into a temporary isolated SQLite instance per run to guarantee zero persistent mutation of the benchmark baseline.
  - Verifies solves via HMAC webhook acceptance and challenge flag checks.

### 2.2 Frontend Architecture (`ai-agent/frontend/`)
- **Modern Dark-Themed Operations Interface:** Designed with a cybersecurity operations palette (`#080B12`, `#0E131F`, slate, cyan, emerald, crimson accents).
- **Navigation & Pages:**
  1. **Overview (`/`):** Executive telemetry dashboard, system health, fine-tuning loss curve stats, test suite breakdown (49 executed, 46 passed, 3 skipped), and verified trajectory summary.
  2. **Agent Console (`/agent`):** Interactive chat with the fine-tuned model, live token generation, toggleable RAG context injection, temperature and token controls, retrieved chunk citations, and step-by-step reasoning view.
  3. **Model Studio (`/model`):** Live model status, weights verification checksums, device VRAM telemetry, training configuration summary (1,157 optimizer steps, 8192 context window, 46.6% loss reduction), and one-click model reload.
  4. **RAG Explorer (`/knowledge`):** Security query testing, BM25 similarity scoring, intent categorization, top-k results inspection, and raw chunk analysis.
  5. **Lab Console (`/lab`):** Authorized OWASP Juice Shop training challenges, one-click execution launch, real-time status polling, isolated database protection confirmation, and HMAC verification badges.
  6. **Run History (`/runs`):** Session history of live lab executions, detailed before/after challenge state transitions, step counts, and tool invocation audits.
  7. **Trajectory Explorer (`/trajectories`):** Detailed repository browser of all 23 independently verified ReAct trajectories (`data/generated/juice_shop_pilot/verified/`), step sequences, and tool call payloads.

---

## 3. API Endpoints Specification

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | System status, version, GPU availability, and device type. |
| `GET` | `/api/model/status` | Current model state, adapter loaded/verified status, SHA-256, and VRAM. |
| `POST` | `/api/model/load` | Verified load of Qwen3-0.6B + LoRA adapter in BF16. |
| `POST` | `/api/agent/chat` | Inference endpoint supporting selective RAG context injection. |
| `GET` | `/api/agent/tools` | Inspect all registered cybersecurity agent tools. |
| `POST` | `/api/knowledge/query` | Direct BM25 retrieval and security intent classification. |
| `GET` | `/api/lab/challenges` | List authorized OWASP Juice Shop training challenges. |
| `POST` | `/api/agent/runs` | Trigger authorized challenge run in isolated database sandbox. |
| `GET` | `/api/agent/runs` | List active and historical challenge execution runs. |
| `GET` | `/api/agent/runs/{id}` | Inspect real-time status of a specific execution run. |
| `GET` | `/api/trajectories` | Audit all 23 verified pilot ReAct trajectories. |

---

## 4. Verification & Testing

### 4.1 Frontend Production Build
- Command: `npm run build` inside `ai-agent/frontend/`
- Result: **SUCCESS** (0 errors, 1540 modules transformed, bundled into `dist/assets/`).

### 4.2 Backend Integration Test Suite (`backend/test_api.py`)
- Command: `& "ai-agent\.venv-training\Scripts\python.exe" "ai-agent\backend\test_api.py"`
- Result: **ALL 8 TESTS PASSED**
  - Health check: 200 OK.
  - Model status: SHA-256 verified (`FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4`).
  - Model loading: Base + LoRA adapter loaded in GPU VRAM (1156.64 MB).
  - Tools registry: 5 registered tools enumerated.
  - Knowledge retrieval: BM25 retrieved relevant security documentation.
  - Lab challenges: Authorized challenges successfully enumerated.
  - Trajectory audit: 23 verified trajectories discovered and parsed.
  - Real model inference: Live generation verified on CUDA with custom cybersecurity query.

### 4.3 Agent Unit & Integration Test Suite
- Command: `& "ai-agent\.venv\Scripts\python.exe" -m unittest discover -s "ai-agent\agent\tests" -p "test_*.py"`
- Result: **Ran 49 tests in 16.842s — OK (skipped=3)**
  - 46 passed.
  - 3 skipped (Playwright browser tests skipped in headless non-browser CI environment).

---

## 5. Security & Isolation Assurances

1. **Target Restriction:** Network communication is restricted to loopback interfaces (`127.0.0.1`, `localhost`).
2. **Database Isolation:** Challenge verification executes against transient temporary SQLite database copies. The baseline SQLite file (`labs/juice-shop/data/juiceshop.sqlite`) is untouched.
3. **Application Separation:** Zero coupling or file references to `CyberSecurity-Assignments/frontend-dashboard/`.

---

## 6. How to Run

### Backend Server:
```powershell
cd ai-agent
.\.venv-training\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### Frontend Server:
```powershell
cd ai-agent\frontend
npm run dev
```
Open `http://127.0.0.1:5173` in a web browser.

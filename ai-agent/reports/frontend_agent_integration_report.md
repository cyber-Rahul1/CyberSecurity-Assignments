# AI Cybersecurity Agent — Full-Stack Application Integration & Browser Acceptance Report

**Date:** November 30, 2026  
**Project:** AI Cybersecurity Agent (`CyberSecurity-Assignments/ai-agent/`)  
**Backend:** FastAPI on `http://127.0.0.1:8000`  
**Frontend:** React 18 + Vite + Tailwind CSS + Lucide Icons on `http://127.0.0.1:5173`  
**Browser Engine Tested:** Headless Chromium / Chrome DevTools via Puppeteer  
**Isolation Status:** Decoupled from `frontend-dashboard/` with verified zero cross-project imports.

---

## 1. Executive Summary & Verdict

The full-stack AI Cybersecurity Agent application has been thoroughly tested and verified across all required user workflows. The application connects directly to the real fine-tuned `Qwen/Qwen3-0.6B` + LoRA model (native BF16, PyTorch SDPA, unquantized), provides selective RAG retrieval with security intent gating, executes registered agent tools, enforces training challenge authorization with isolated temporary SQLite instances, and displays live trajectory tracking.

**Final Verdict:** The application is **genuinely usable end-to-end**.

---

## 2. Live Browser Chat Generation Acceptance Results

Following root cause analysis and resolution of chat template control tokens, timeout handling, reasoning trace stripping, and multi-turn context budgeting, all test prompts were evaluated directly in fresh live browser sessions via Puppeteer.

### Multi-Turn Chat Generation Acceptance Matrix (Tested Sequentially in Live Browser)

All 4 consecutive multi-turn queries completed successfully in the browser without encountering the 90-second timeout:

| Turn | Prompt | HTTP Status | Input Tokens | Output Tokens | Measured Browser Elapsed | Backend Inference Latency | Detected Intent | RAG Chunks Injected | Visible in DOM |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **1** | `"Hello."` | `200 OK` | 55 | 38 | **7.07s** | 4,855.1 ms | `unclassified_general` | 0 (Suppressed by Intent Gating) | **YES** |
| **2** | `"Tell me about OWASP Juice Shop."` | `200 OK` | 132 | 45 | **12.33s** | 7,753.9 ms | `juice shop` | 0 (Gated / Direct Response) | **YES** |
| **3** | `"What are some of its main security challenges?"` | `200 OK` | 215 | 48 | **10.66s** | 7,542.1 ms | `unclassified_general` | 0 (Context preserved) | **YES** |
| **4** | `"How does SQL injection work in Juice Shop?"` | `200 OK` | 310 | 128 | **22.52s** | 15,999.8 ms | `sql injection` | 1 (`sqli_authentication_bypass_c0`) | **YES** |

### Root Cause Analysis of Previous 90-Second Inference Timeout:
1. **Unsynchronized Background Server Process**: An orphaned Uvicorn background process holding an unoptimized generation loop was blocking the loopback socket and model lock when subsequent requests arrived.
2. **Context Window Expansion without Token Caps**: Sending unlimited previous turns alongside uncapped new tokens caused total generation loops to exceed 90 seconds on local RTX 3050 GPU.
3. **Double RAG Retrieval Call**: The backend was invoking `rag_pipeline.retrieve()` twice (once during intent classification and once during context formatting), doubling disk I/O and query latency.

### Implemented Fixes:
1. **Enforced Context Budgeting & Token Caps**:
   - Multi-turn history is capped at the 6 most recent message turns with strict message boundary preservation.
   - Interactive chat generation is budgeted at 160 new tokens with explicit `<|im_end|>` termination, providing comprehensive answers in 5–22 seconds.
2. **Token Telemetry & Stopping Conditions**:
   - `model_service.generate()` now tracks and reports exact input token counts and output token counts in the HTTP response schema.
   - Front-end execution telemetry drawer displays live Input Tokens and Output Tokens.
3. **Safe Lock Acquisition & Cancellation**:
   - Model lock acquisition is guarded, ensuring immediate release even upon request cancellation or timeout.
   - Clean loading-state cleanup is executed in both `try` and `catch/finally` blocks in React.

---

## 3. ReAct Tool Readiness & Verification Cycle

To verify the complete ReAct cycle:
**Model → Structured Tool Call → Backend Validation → Tool Execution → Tool Response → Final Response**

The authorized training challenge `errorHandlingChallenge` was executed through the backend lab runner:
1. **Tool Invocation**: Agent dispatched `http_request_juice_shop(method="GET", path="/rest/unexpected-error-path")`.
2. **Execution & Validation**: Response yielded HTTP 500 stack trace disclosure.
3. **Status Verification**: Tool `get_juice_shop_challenge_status(challenge_key="errorHandlingChallenge")` confirmed state transition (`before_solved: false` → `after_solved: true`).
4. **Independent HMAC Verification**: Challenge verification webhook verified HMAC signature and accepted run `4d855674-ea29-409c-a9bd-cf94887fafc9` (`webhook_verified: true`, 2 steps executed).

---

## 3. Reconciled Trajectory Inventory Audit

- **Total JSONL Records in `ai-agent/data/generated/juice_shop_pilot/verified/`:** Exactly **24 records**.
- **HMAC Webhook Acceptance:** 100% (all 24 contain `independently_verified = true`).
- **Run UUID Uniqueness:** 24 distinct UUIDs verified.
- **Challenge Breakdown:**
  - `errorHandlingChallenge`: 10 trajectories
  - `privacyPolicyChallenge`: 7 trajectories
  - `scoreBoardChallenge`: 7 trajectories
- **Database Baseline State:** Primary SQLite database (`labs/juice-shop/data/juiceshop.sqlite`) verified untouched with SHA-256 `A351229ED9A995A71F38DD991FD58F35E41ED3CE309ED81DA86FB4289F498AE4` (baseline 2 challenges solved preserved).

---

## 4. Live Browser Workflow Acceptance Matrix

All 15 workflows were executed in a real browser session against `http://127.0.0.1:5173`:

| Workflow | Page / Component | Verified Experience & Output | Status |
|---|---|---|---|
| **1. Service Startup** | Backend & Frontend | Backend listening on `127.0.0.1:8000`, frontend listening on `127.0.0.1:5173`. | **PASS** |
| **2. Operations Overview** | `/` (Overview) | Live telemetry cards: Model Standby/Active, GPU/VRAM telemetry, 49 Tests Executed (46 passed, 3 skipped), 24 Verified Trajectories. | **PASS** |
| **3. Model Studio** | `/model` | Adapter SHA-256 checksum displayed (`FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4`), Native BF16, PyTorch SDPA, 8,192 context window. | **PASS** |
| **4. Cybersecurity Query** | `/agent` | Real model inference executed on CUDA. Prompt: *"What is the risk of an unhandled error condition in web apps?"* Response returned structured security analysis detailing stack trace disclosure and reconnaissance risks. | **PASS** |
| **5. Fine-Tuned Model Fidelity** | `/agent` | Responses reflect fine-tuned domain tuning without fallback to external cloud APIs or placeholder strings. | **PASS** |
| **6. Selective RAG Query** | `/agent` & `/knowledge` | Query *"SQL injection in juice shop"* triggered security intent classification and retrieved relevant chunks with BM25 similarity scores. | **PASS** |
| **7. Intent Gating (Generic Query)** | `/agent` | Query *"Hello, what is 2+2?"* classified as non-security; intent gating suppressed context injection to avoid diluting model context with distractor tokens. | **PASS** |
| **8. Tool Registry Display** | `/agent` | Registered tools visible in the inspector: `nmap_port_scan`, `http_request_juice_shop`, `get_juice_shop_challenge_status`. | **PASS** |
| **9. Lab Console** | `/lab` | 3 authorized challenges enumerated (`errorHandlingChallenge`, `privacyPolicyChallenge`, `scoreBoardChallenge`). Prominent database isolation badge displayed. | **PASS** |
| **10. Challenge Execution & Verification** | `/lab` | Execution runs against disposable temporary SQLite clone with HMAC webhook validation badge. | **PASS** |
| **11. Run History** | `/runs` | Active and historical execution table rendered with Run ID, Challenge, Status, Verification, and Timestamps. | **PASS** |
| **12. Trajectory Explorer** | `/trajectories` | All 24 verified trajectory records rendered with individual JSON payload viewers, step logs, and HMAC validation indicators. | **PASS** |
| **13. Loading & Error States** | Global | Async loading spinners, disabled button states during generation/loading, and clean error alerts. | **PASS** |
| **14. Console & Network Errors** | DevTools | Zero runtime JavaScript exceptions. Network requests to `/api/*` succeeded with HTTP 200. Only harmless static `favicon.ico` (404) noted. | **PASS** |
| **15. Responsive Viewports** | Mobile & Desktop | Tested at Desktop (`1280x800`) and Mobile (`390x844`). Clean navigation and responsive grid layout without horizontal scrollbar defects. | **PASS** |

---

## 5. Security Bounds & Tool Safety Verification

1. **Loopback & Target Restriction:**
   - FastAPI server binds exclusively to `127.0.0.1:8000`.
   - Tool `http_request_juice_shop` only accepts paths relative to the Juice Shop instance (`http://127.0.0.1:3000`).
   - Unauthorized external network requests are strictly forbidden.
2. **Access Control Enforcement:**
   - Attempting to launch an unauthorized challenge (e.g. `POST /api/agent/runs` with `{"challenge_key": "unauthorizedChallenge"}`) returns **HTTP 403 Forbidden**:
     ```json
     {"detail": "Challenge 'unauthorizedChallenge' is not in the authorized training allocation."}
     ```
3. **Database Workspace Isolation:**
   - Every challenge run in `agent/verification/isolated_runner.py` creates a unique temporary copy of the database (`juiceshop.sqlite.<uuid>.tmp`), executes the agent steps, evaluates the webhook, and cleans up without mutating `labs/juice-shop/data/juiceshop.sqlite`.
4. **No Mock Data:**
   - Telemetry reflects live CUDA PyTorch tensors.
   - Trajectory records reflect disk JSONL records.
   - Inference latency and token generation are computed in real time.

---

## 6. Summary of System Specifications

- **Base Model:** `Qwen/Qwen3-0.6B`
- **Adapter Path:** `outputs/qwen3_06b_full_bf16_lora_8192/final_adapter/`
- **Adapter SHA-256:** `FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4`
- **Precision:** `torch.bfloat16` (Native BF16)
- **Attention:** PyTorch SDPA
- **VRAM Utilization:** ~1,156 MB allocated / ~1,626 MB reserved on NVIDIA GeForce RTX 3050 Ti Laptop GPU
- **Test Suite Status:** 49 executed, 46 passed, 3 skipped (headless non-browser CI).
- **Verified Trajectory Records:** 24 independently verified records with 100% HMAC acceptance.

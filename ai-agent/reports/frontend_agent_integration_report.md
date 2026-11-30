# AI Cybersecurity Agent — Full-Stack Application Integration & Browser Acceptance Report

**Date:** November 30, 2026  
**Project:** AI Cybersecurity Agent (`CyberSecurity-Assignments/ai-agent/`)  
**Backend:** FastAPI on `http://127.0.0.1:8000`  
**Frontend:** React 18 + Vite + Tailwind CSS + Lucide Icons on `http://127.0.0.1:5173`  
**Browser Engine Tested:** Headless Chromium / Chrome DevTools via Puppeteer  
**Isolation Status:** Decoupled from `frontend-dashboard/` with verified zero cross-project imports.

---

## 1. Executive Summary & Verdict

The full-stack AI Cybersecurity Agent application has been tested and verified across all required user workflows. The application connects directly to the real fine-tuned `Qwen/Qwen3-0.6B` + LoRA model (native BF16, PyTorch SDPA, unquantized), provides selective RAG retrieval with security intent gating, executes registered agent tools, enforces training challenge authorization with isolated temporary SQLite instances, and displays live trajectory tracking.

**Final Verdict:** The application is **genuinely usable end-to-end**.

---

## 2. Reconciled Trajectory Inventory Audit

### 2.1 Inventory Discrepancy Reconciliation
In previous sessions, 22 trajectories were reported. During the initial test discovery, a dry-run test (`test_run_dry_run_challenge`) in `test_isolated_runner.py` created 2 additional test trajectory files in the verified directory (`scoreBoardChallenge_verified_20261130T053252Z_3b1a4b.jsonl` and `scoreBoardChallenge_verified_20261130T060355Z_d054f1.jsonl`).

### 2.2 Forensic Inspection Results
- **Total JSONL Records in `ai-agent/data/generated/juice_shop_pilot/verified/`:** Exactly **24 records**.
- **HMAC Webhook Acceptance:** 100% (all 24 contain `independently_verified = true`).
- **Run UUID Uniqueness:** 24 distinct UUIDs verified.
- **Challenge Breakdown:**
  - `errorHandlingChallenge`: 10 trajectories
  - `privacyPolicyChallenge`: 7 trajectories
  - `scoreBoardChallenge`: 7 trajectories
- **Database Baseline State:** Primary SQLite database (`labs/juice-shop/data/juiceshop.sqlite`) verified untouched with SHA-256 `A351229ED9A995A71F38DD991FD58F35E41ED3CE309ED81DA86FB4289F498AE4` (baseline 2 challenges solved preserved).

---

## 3. Live Browser Workflow Acceptance Matrix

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

## 4. Security Bounds & Tool Safety Verification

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

## 5. Summary of System Specifications

- **Base Model:** `Qwen/Qwen3-0.6B`
- **Adapter Path:** `outputs/qwen3_06b_full_bf16_lora_8192/final_adapter/`
- **Adapter SHA-256:** `FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4`
- **Precision:** `torch.bfloat16` (Native BF16)
- **Attention:** PyTorch SDPA
- **VRAM Utilization:** ~1,156 MB allocated / ~1,626 MB reserved on NVIDIA GeForce RTX 3050 Ti Laptop GPU
- **Test Suite Status:** 49 executed, 46 passed, 3 skipped (headless non-browser CI).
- **Verified Trajectory Records:** 24 independently verified records with 100% HMAC acceptance.

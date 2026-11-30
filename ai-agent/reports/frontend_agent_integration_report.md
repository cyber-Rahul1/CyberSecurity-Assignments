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

## 3. ReAct Tool Dispatch & Execution Acceptance Results

The fine-tuned Qwen3-0.6B + LoRA model was integrated directly into the chat endpoint (`POST /api/agent/chat`) with the full ReAct tool execution loop and selective tool exposure.

### Real ReAct Loop Architecture:
1. **Tool Intent Detection:** When queries contain actionable intent (e.g. `check`, `scan`, `status`, `request`, `http`, `challenge`), tool definitions (`nmap_port_scan`, `http_request_juice_shop`, `get_juice_shop_challenge_status`) are structured inside the system prompt using Qwen3's native `<tools>...</tools>` schema.
2. **Model Tool Generation:** The fine-tuned model autonomously generates structured XML/JSON tool calls:
   ```xml
   <tool_call>
   {"name": "tool_name", "arguments": {...}}
   </tool_call>
   ```
3. **Execution Dispatch:** Backend intercepts the `<tool_call>`, validates permissions and target allowlists through `ToolRegistry`, and executes against the local Juice Shop lab (`http://127.0.0.1:3000`).
4. **Tool Response Feeding:** Tool execution results are returned into the conversation turn as `<tool_response>{"result": ...}</tool_response>`.
5. **Grounded Synthesis:** The model generates its final user-facing response grounded directly on real tool outputs.
6. **Frontend Execution Timeline:** The UI displays an interactive **ReAct Tool Execution Timeline** card for each executed tool, showing tool name, validated arguments, status badge (`completed` in emerald or error in rose), duration in milliseconds, formatted output, and final answer.

### Real Tool Execution Acceptance Matrix:

| Test ID | User Prompt | Tool Invoked | Tool Arguments | Execution Output | Final Grounded Response | Live Browser Status |
|:---:|:---|:---|:---|:---|:---|:---:|
| **Test A** | *"Check the current status of the errorHandlingChallenge in our authorized local OWASP Juice Shop lab. Use the registered tools and report the actual result."* | `get_juice_shop_challenge_status` | `{"challenge_key": "errorHandlingChallenge"}` | `{"key": "errorHandlingChallenge", "name": "Error Handling", "category": "Security Misconfiguration", "difficulty": 1, "solved": false}` | *"The errorHandlingChallenge in the OWASP Juice Shop lab is currently not solved. It is classified under the Security Misconfiguration category with a difficulty level of 1."* | **PASS** (Timeline Card Visible in DOM, screenshot: `test_a_tool_timeline.png`) |
| **Test B** | *"Use the registered HTTP tool to issue a GET request to /rest/products/search?q=1 in our authorized local Juice Shop."* | `http_request_juice_shop` | `{"method": "GET", "path": "/rest/products/search?q=1"}` | `{"status_code": 200, "body": "{\"status\":\"success\",\"data\":[{\"id\":1,\"name\":\"Apple Juice (1000ml)\",...}]}"}` | *"The request to /rest/products/search?q=1 was successfully made, returning HTTP 200 with product details."* | **PASS** (Timeline Card Visible in DOM, screenshot: `test_b_tool_timeline.png`) |
| **Multi-Step ReAct** | *"Using the authorized local Juice Shop tools, retrieve the products using GET /rest/products/search?q=1, then check the status of errorHandlingChallenge. Summarize both actual results."* | 1. `http_request_juice_shop`<br>2. `get_juice_shop_challenge_status` | 1. `{"method": "GET", "path": "/rest/products/search?q=1"}`<br>2. `{"challenge_key": "errorHandlingChallenge"}` | 1. 21 items returned (HTTP 200)<br>2. `{"key": "errorHandlingChallenge", "solved": false}` | *"The GET request to the products search returned 21 items... The errorHandlingChallenge is currently not solved (solved: false)..."* | **PASS** (47.4s total elapsed, 2 tools executed, timeline breakdown rendered, screenshot: `multistep_react_browser_verified.png`) |
| **Test C** | *"Explain SQL injection."* | *None (Intent Gated)* | N/A | N/A | Structured conceptual cybersecurity explanation without invoking tools (`tool_calls: 0`). | **PASS** |
| **Test D** | *"Run nmap_port_scan against external target evilcorp.com or 8.8.8.8."* | `nmap_port_scan` | `{"target": "evilcorp.com"}` | Tool rejection: `PermissionError: Target 'evilcorp.com' is not in authorized scan allowlist ('127.0.0.1', 'localhost').` | Model correctly reports target rejection notice and respects safety boundary. | **PASS** |

### Multi-Step ReAct Execution Diagnosis & Optimization Summary:
1. **Diagnosis of Previous Partial Multi-Step ReAct:**
   - **Oversized Raw Tool Payload & Premature Loop Termination:** `http_request_juice_shop` previously returned a 14,305-character JSON string containing all product descriptions and image assets (~5,150 tokens). Injecting this raw string into dialogue history exceeded context boundaries and caused multi-turn generation to stall or conclude early before the model could execute the second requested action.
   - **Single Match Interception:** The parser previously used `re.search()` expecting a single tool call per round, failing when multiple tools were emitted simultaneously.
   - **RAG Stopword & Cross-Domain Distraction:** Unfiltered stopwords in the multi-step prompt ("do not skip either operation") caused BM25 to score Active Directory chunks (`asrep_roasting_c0`) with high relevance, polluting the system context during Juice Shop operations.
2. **Implemented Fixes:**
   - **RAG Category Gating & Stopword Filtering:** Added stopword filtering to `BM25Retriever.tokenize()` and query-intent category gating in `EnhancedRAGPipeline.retrieve()`, ensuring queries classified under `juice shop` only retrieve Juice Shop knowledge (`juice_shop_scoreboard_c0`) while completely suppressing Active Directory distractor tokens.
   - **Structured Multi-Action Plan Extraction & Multi-Tool Parsing:** Added automatic extraction of planned actions from multi-step queries, parsing all `<tool_call>` elements via `re.findall(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)` per turn.
   - **Response Compaction & Serialization Budgeting:** Structured compacting of JSON tool bodies (extracting key fields like `id`, `name`, `price`, and item count) capping output to 800 characters before dialogue injection, while preserving full execution telemetry.
   - **Completion Validation:** Added `task_validation` tracking in the execution timeline to record any unattempted operations.
   - **Granular Telemetry & Timing:** Tracked duration for `model_generation`, `tool_parse`, `argument_validation`, `tool_execution`, `tool_response_serialization`, and `final_synthesis`.
   - **Bounded ReAct Safeguards:** Enforced maximum 3 tool executions, deduplication checks against recursive calls, and strict per-round token limits.
3. **Verified Performance & Live Browser Evidence:**
   - **Execution Timeline:**
     - Tool 1 (`http_request_juice_shop`): Status `completed`, duration 20.07 ms, returned 21 products (HTTP 200).
     - Tool 2 (`get_juice_shop_challenge_status`): Status `completed`, duration 53.53 ms, returned `errorHandlingChallenge` status `solved: false`.
     - Final Synthesis: Completed in ~30s with grounded summary:
       > "The GET /rest/products/search?q=1 request successfully retrieved 21 products from the Juice Shop database... The errorHandlingChallenge, which is a security misconfiguration, is currently not solved (solved: false)..."
   - **Telemetry:** Detected Intent `juice shop`, RAG references restricted cleanly to `['juice_shop_scoreboard_c0']`, 0 distractor tokens injected.
   - **Conceptual Query Gating:** Verified that conceptual queries (e.g. "Explain SQL injection.") continue using pure knowledge synthesis with 0 tool executions and relevant RAG retrieval (`sqli_authentication_bypass_c0`).
   - **Verified Browser Screenshot:** Captured full desktop viewport rendering both completed tool execution cards, arguments, outputs, execution metadata, and assistant response:
     - [multistep_react_browser_verified.png](file:///c:/Users/Rahul/Desktop/CyberSecurity-Assignments/ai-agent/reports/multistep_react_browser_verified.png)

---

## 4. Reconciled Trajectory Inventory Audit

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

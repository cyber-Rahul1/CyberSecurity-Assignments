# Four-Way Model Comparison Report (Audited)
Generated: 2026-11-30 10:36:59

## 1. Executive Summary & Audit Verification
This benchmark provides a rigorous empirical evaluation of four model configurations across a stratified 30-sample cybersecurity test set (10 Exploitation, 10 Security Reasoning, 10 Tool Calling):
1. **Config A (Base)**: Unadapted base `Qwen/Qwen3-0.6B`
2. **Config B (Base + RAG)**: Base `Qwen/Qwen3-0.6B` with local BM25 context retrieval
3. **Config C (Fine-Tuned)**: `Qwen3-0.6B` with complete 1,157-step native BF16 LoRA adapter
4. **Config D (Fine-Tuned + RAG)**: `Qwen3-0.6B` + LoRA adapter with local BM25 context retrieval

### Audit Criteria Addressed:
1. **Identical Examples**: All 4 configurations evaluate the exact same 30 decontaminated samples in identical order.
2. **Exact Target Alignment**: The exact same target tokens (assistant response only) are evaluated across all runs (2404 total tokens).
3. **Loss Masking**: System and user prompt tokens (including RAG context) are masked with label `-100`.
4. **Perplexity Mathematical Precision**:
   - **Corpus Perplexity**: Computed strictly as exp(token_weighted_loss).
   - **Macro-Average Perplexity**: Computed as the unweighted mean of individual sample perplexities (1/N * sum(exp(loss_i))). Both metrics are explicitly reported below.

## 2. Overall Performance Metrics
| Configuration | Token-Weighted Loss | Corpus Perplexity $\exp(L)$ | Macro-Avg Perplexity | Loss Reduction vs. Base |
|---|---|---|---|---|
| **A. Base (Qwen3-0.6B)** | 2.9013 | 18.20 | 29.55 | Baseline |
| **B. Base + RAG** | 2.9416 | 18.95 | 32.35 | -1.39% |
| **C. Fine-Tuned (LoRA)** | **2.3385** | **10.37** | **16.55** | **+19.40%** |
| **D. Fine-Tuned + RAG** | 2.3771 | 10.77 | 17.65 | +18.07% |

## 3. Stratified Category Breakdown (Token-Weighted)
| Evaluation Category | Base Loss | Base+RAG Loss | Fine-Tuned Loss | Fine-Tuned+RAG Loss | Fine-Tuned Reduction |
|---|---|---|---|---|---|
| **Exploitation / Red Team** | 1.9270 | 1.8986 | 1.2907 | 1.3377 | 33.0% |
| **Security Reasoning** | 3.2062 | 3.2478 | 2.5646 | 2.5820 | 20.0% |
| **Tool Calling / ReAct** | 3.1308 | 3.2288 | 2.7946 | 2.8692 | 10.7% |

## 4. Empirical Findings & Qualitative Audit
1. **Fine-Tuning Superiority**: LoRA adaptation directly reduced validation cross-entropy loss from **2.9013** to **2.3385** (a **19.4%** relative reduction), and brought corpus perplexity down from **18.20** to **10.37**.
2. **Root Cause of RAG Loss Discrepancy**: 
   - Across open-domain cybersecurity evaluation prompts, unconditional top-K retrieval acts as a distractor when queries lack direct overlap with the curated corpus (e.g. general Linux privilege escalation or generic API tool calls).
   - In 25 out of 30 evaluation samples, top-K retrieval returned out-of-domain knowledge chunks (e.g., retrieving OWASP Juice Shop or AS-REP roasting passages for a generic flight booking tool call).
   - When the task directly matches the curated knowledge (e.g., Nmap network reconnaissance or Active Directory AS-REP roasting), RAG provided exact grounded evidence.
3. **Recommendation**: RAG should be operated with strict minimum similarity thresholds or selective intent routing rather than unconditional prepending.

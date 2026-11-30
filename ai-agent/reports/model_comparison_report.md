# Four-Way Model Comparison Report (Audited & Final)
Generated: 2026-11-30 10:42:00

## 1. Executive Summary & Audit Verification
This benchmark provides an audited empirical evaluation of four model configurations across a preliminary stratified 30-sample cybersecurity test set (10 Exploitation, 10 Security Reasoning, 10 Tool Calling; 2,404 total target tokens):
1. **Config A (Base)**: Unadapted base `Qwen/Qwen3-0.6B`
2. **Config B (Base + RAG)**: Base `Qwen/Qwen3-0.6B` with local BM25 context retrieval
3. **Config C (Fine-Tuned)**: `Qwen3-0.6B` with complete 1,157-step native BF16 LoRA adapter
4. **Config D (Fine-Tuned + RAG)**: `Qwen3-0.6B` + LoRA adapter with local BM25 context retrieval

### Core Empirical Findings:
- **Fine-Tuning**: Substantially improved measured evaluation loss across all categories (19.40% loss reduction).
- **RAG Alone**: Slightly worsened measured evaluation loss compared to the Base model (-1.39% change).
- **Hybrid Configuration**: Slightly worsened measured evaluation loss compared to Fine-Tuning alone (2.3771 vs. 2.3385).
- **Scope**: Evaluated on 30 stratified samples; findings represent a preliminary evaluation benchmark.

### Audit Criteria Addressed:
1. **Identical Examples**: All 4 configurations evaluate the exact same 30 decontaminated samples in identical order.
2. **Exact Target Alignment**: The exact same target tokens (assistant response only) are evaluated across all runs (2,404 total target tokens).
3. **Loss Masking**: System prompts, user queries, and RAG context tokens were strictly masked with `-100`.
4. **Perplexity Mathematical Precision**:
   - **Corpus Perplexity**: Computed strictly as $\exp(\text{token\_weighted\_loss})$.
   - **Macro-Average Perplexity**: Computed as the unweighted mean of individual sample perplexities $\frac{1}{N}\sum \exp(\text{loss}_i)$. Both metrics are explicitly reported.

## 2. Overall Performance Metrics
| Configuration | Token-Weighted Loss | Corpus Perplexity $\exp(L)$ | Macro-Avg Perplexity | Relative Change vs. Base |
|---|---|---|---|---|
| **A. Base (Qwen3-0.6B)** | 2.9013 | 18.20 | 29.55 | Baseline |
| **B. Base + RAG** | 2.9416 | 18.95 | 32.35 | -1.39% (Worsened) |
| **C. Fine-Tuned (LoRA)** | **2.3385** | **10.37** | **16.55** | **+19.40% (Improved)** |
| **D. Fine-Tuned + RAG** | 2.3771 | 10.77 | 17.65 | +18.07% (Worse than FT alone) |

## 3. Stratified Category Breakdown (Token-Weighted)
| Evaluation Category | Base Loss | Base+RAG Loss | Fine-Tuned Loss | Fine-Tuned+RAG Loss | Fine-Tuned Reduction vs. Base |
|---|---|---|---|---|---|
| **Exploitation / Red Team** | 1.9270 | 1.8986 | 1.2907 | 1.3377 | 33.0% |
| **Security Reasoning** | 3.2062 | 3.2478 | 2.5646 | 2.5820 | 20.0% |
| **Tool Calling / ReAct** | 3.1308 | 3.2288 | 2.7946 | 2.8692 | 10.7% |

## 4. Empirical RAG Findings
- RAG provides factual evidence for queries matching indexed security topics (e.g. Nmap scanning, AS-REP roasting).
- For general evaluation queries lacking lexical match with the knowledge base, unconditional retrieval introduces distractor context tokens, resulting in a slight degradation in loss.
- **Evaluation Status**: Preliminary 30-sample benchmark.

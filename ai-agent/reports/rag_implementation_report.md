# RAG Implementation & Empirical Effectiveness Report
Updated: 2026-11-30

## 1. Executive Summary & Core Finding
A lightweight, deterministic Retrieval-Augmented Generation (RAG) subsystem was developed and audited within `ai-agent/agent/rag/`.
- **Primary Finding**: In a preliminary stratified 30-sample benchmark, unconditional BM25 retrieval slightly worsened token-weighted cross-entropy loss from **2.3385** (Fine-Tuned alone) to **2.3771** (Fine-Tuned + RAG), and from **2.9013** (Base alone) to **2.9416** (Base + RAG).
- **Core Conclusion**: Measurable hybrid improvement was **not demonstrated** across the generalized 30-sample evaluation set. Unconditional retrieval injects out-of-domain distractor chunks when queries lack strong topic alignment with the curated knowledge base.

---

## 2. Audited Retrieval Metrics
Audited on the 30-sample evaluation benchmark (`ai-agent/benchmarks/audit_rag_retrieval.py`):
- **Total Queries Evaluated**: 30
- **Total Documents Retrieved (at Top-K=2)**: 58 (29 queries returned 2 docs; 1 query returned 0 docs due to no term matches)
- **Relevant Retrieved Documents**: 5
- **Queries with at Least One Relevant Document**: 5
- **Actual Precision@2**: $\frac{5}{58} = \mathbf{8.62\%}$ (relevant retrieved documents divided by total retrieved documents)
- **Actual Hit Rate@2**: $\frac{5}{30} = \mathbf{16.67\%}$ (queries with $\ge 1$ relevant document divided by total queries)
- **Query-Level Relevance Rate**: $\mathbf{16.67\%}$

---

## 3. Root Cause Analysis
1. **Curated Corpus Scope**: The knowledge base contains 9 focused chunks covering Active Directory (AS-REP Roasting, Kerberoasting), web vulnerabilities (SQLi bypass), and OWASP Juice Shop lab topology (`/#/score-board`, `/ftp/acquisitions.md`, error-handling endpoints).
2. **Distractor Token Injection**: 25 out of 30 queries in the generalized evaluation set represent diverse tasks (such as flight booking tool calls, generic Linux command line tasks, and generic TryHackMe/VulnHub CTFs). 
3. **Attention Displacement**: BM25 keyword matching returns chunks on partial lexical overlaps. Injecting ~150–200 tokens of irrelevant security context shifts the model's attention distribution away from the user's objective, resulting in a slight degradation in next-token prediction loss (+1.6% relative loss increase on Fine-Tuned).

---

## 4. Architectural Components
1. **`DocumentLoader`** (`agent/rag/document_loader.py`): Ingests curated reference materials with strict exclusion filters to prevent evaluation data leakage.
2. **`TextChunker`** (`agent/rag/chunker.py`): Slices text into 120-word segments with 25-word overlap, capturing full provenance (`chunk_id`, `source`, `category`).
3. **`BM25Retriever`** (`agent/rag/retriever.py`): Pure Python Okapi BM25 (`k1=1.5, b=0.75`) with floor-clamped IDF.
4. **`ContextBuilder`** (`agent/rag/context_builder.py`): Formats evidence into bracketed citation tags (`[source_id]`) without altering tool schemas.

---

## 5. Deployment Recommendations
- **Conditional Routing**: RAG should be invoked only when query intent matches indexed topics rather than unconditionally prepended to all queries.
- **Threshold Validation Note**: Any score filtering threshold (e.g. minimum score thresholds) must be validated against a separate development dataset before production deployment.
- **Current Status**: RAG implementation is complete and verified with unit tests, but measurable hybrid improvement over fine-tuning alone is not demonstrated on the preliminary 30-sample benchmark.

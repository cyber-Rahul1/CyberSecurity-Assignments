# RAG Implementation & Empirical Effectiveness Report
Updated: 2026-11-30

## 1. Executive Summary & Core Finding
A lightweight, deterministic Retrieval-Augmented Generation (RAG) subsystem was developed and benchmarked within `ai-agent/agent/rag/`.
- **Primary Finding**: In a stratified 30-sample benchmark, unconditional BM25 retrieval slightly increased token-weighted cross-entropy loss from **2.3385** (Fine-Tuned) to **2.3771** (Fine-Tuned + RAG).
- **Audit Conclusion**: Unconditional RAG across open-domain cybersecurity evaluation sets introduces out-of-domain distractor chunks (25 of 30 queries retrieved ungrounded context). RAG should only be triggered conditionally when query similarity exceeds a strict threshold.

---

## 2. Root Cause Analysis: Why Unconditional RAG Slightly Degraded Loss

```
+-----------------------------------------------------------------------------------------+
|                                    Query Analysis                                       |
|  - In-Domain Queries (5/30): Direct matches (Nmap, AS-REP, Juice Shop) -> Beneficial   |
|  - Out-of-Domain (25/30): Generic CTF, Linux shell, Flight API tool calls -> Distractors|
+--------------------------------------------+--------------------------------------------+
                                             |
                                             v
+-----------------------------------------------------------------------------------------+
|                                    BM25 Scoring                                         |
|  - Pure keyword matching forces top-K selection even with negligible IDF signal         |
|  - Example: Query for flight booking tool retrieves AS-REP roasting due to common terms |
+--------------------------------------------+--------------------------------------------+
                                             |
                                             v
+-----------------------------------------------------------------------------------------+
|                                   Context Injection                                     |
|  - Model prefix gets ~150-200 tokens of irrelevant security context                     |
|  - Attention shifts toward distractor concepts, increasing target prediction loss       |
+-----------------------------------------------------------------------------------------+
```

### Quantitative Metrics
- **Retrieval Precision at K=2** on Curated Tasks: **100%**
- **Retrieval Precision at K=2** across Generalized 30-sample Eval: **16.7%** (5 relevant, 25 distractor)
- **Token-Weighted Loss**:
  - Fine-Tuned: `2.3385`
  - Fine-Tuned + RAG: `2.3771` (+1.6% loss penalty from distractor tokens)

---

## 3. Architecture & Implementation
The system consists of 4 clean, zero-dependency components:
1. **`DocumentLoader`** (`agent/rag/document_loader.py`): Ingests curated Active Directory, OWASP Juice Shop, and network reconnaissance knowledge. Includes an immutable exclusion filter against validation and test datasets.
2. **`TextChunker`** (`agent/rag/chunker.py`): Slices text into 120-word segments with 25-word overlap, capturing full provenance (`chunk_id`, `source`, `category`).
3. **`BM25Retriever`** (`agent/rag/retriever.py`): Pure Python Okapi BM25 (`k1=1.5, b=0.75`) with floor-clamped IDF.
4. **`ContextBuilder`** (`agent/rag/context_builder.py`): Formats evidence into bracketed citation tags (`[source_id]`) without altering the tool schema.

---

## 4. Recommendations for Deployment
1. **Selective Intent Routing**: Employ an intent router to invoke RAG only when queries match indexed security concepts (e.g., OWASP lab topology or Active Directory protocol definitions).
2. **Relevance Floor**: Enforce a strict minimum BM25 threshold (`min_score > 15.0`) so unrelated queries receive an empty retrieval block.
3. **Hybrid Configuration Retention**: Retain the RAG module in the repository as a modular tool for domain-grounded question answering and reconnaissance planning, while bypassing it during structured function-calling tasks where tool definitions provide sufficient guidance.

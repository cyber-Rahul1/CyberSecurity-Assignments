# RAG Implementation Report
Generated: 2026-11-30

## 1. Executive Summary
To enhance domain precision, mitigate hallucinated endpoint routes, and supply verifiable security references to the fine-tuned cybersecurity agent, a lightweight, deterministic Retrieval-Augmented Generation (RAG) module was implemented within the `ai-agent/` framework.

The RAG module operates completely locally, relying on an in-memory Okapi BM25 ranking algorithm and deterministic TF-IDF term statistics. It requires zero external network access, avoids downloading large auxiliary embedding models, and introduces negligible latency and zero GPU VRAM overhead.

## 2. Architecture & Components

```
+--------------------------------------------------------------+
|                    Document Loader                           |
|  - Curated Security & Lab References                         |
|  - Strict exclusion of validation / test benchmark data     |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                     Text Chunker                             |
|  - Chunk Size: 120 words (~160 tokens)                       |
|  - Overlap: 25 words (~35 tokens)                            |
|  - Preserves Document ID, Source URI, and Category           |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                   BM25 Retriever                             |
|  - Pure Python Okapi BM25 implementation (k1=1.5, b=0.75)    |
|  - Term Frequency / Inverse Document Frequency ranking       |
|  - Deduplication and Top-K Relevance Filtering               |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                   Context Builder                            |
|  - Non-intrusive Context Framing                             |
|  - Explicit Provenance & Source-ID Citation Tags             |
|  - Zero Schema Contamination with Tool Function Calling      |
+--------------------------------------------------------------+
```

### Module Breakdown
1. **`agent/rag/document_loader.py`**:
   - Ingests structured domain reference materials covering Active Directory attacks (AS-REP Roasting, Kerberoasting), web vulnerabilities (SQLi, auth bypass), network reconnaissance, and OWASP Juice Shop challenge topologies (`/#/score-board`, `/ftp/acquisitions.md`, error-handling triggers).
   - Hardened `is_allowed_file()` filter ensures no evaluation or benchmark files (`validation`, `eval`, `benchmark`) can leak into the knowledge repository.
2. **`agent/rag/chunker.py`**:
   - Slices knowledge documents into overlapping segments while preserving full provenance metadata (`chunk_id`, `source`, `category`).
3. **`agent/rag/retriever.py`**:
   - Implements standard Okapi BM25 scoring with IDF floor protection to prevent negative weights on frequent tokens.
   - Computes deterministic relevance scores across tokenized alphanumeric queries.
4. **`agent/rag/context_builder.py`**:
   - Formats top-ranked evidence into a clear context section with explicit citation IDs (`[juice_shop_scoreboard_c0]`).
   - Bounds maximum character length (1,200 chars) to prevent context flooding.

## 3. Verification & Test Results
Unit tests located in `agent/tests/test_rag.py` verify all core behaviors:
- Document loading and schema validation: **PASS**
- Chunking boundary and overlap integrity: **PASS**
- BM25 query retrieval and relevance ranking: **PASS**
- Active Directory / AS-REP roasting domain query resolution: **PASS**
- Context injection and citation formatting: **PASS**

Ran 5 unit tests in `0.002s` with 100% pass rate.

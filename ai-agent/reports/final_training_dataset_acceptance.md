# Final Training Dataset Acceptance Report

- **Dataset:** `C:\Users\Rahul\Desktop\CyberSecurity-Assignments\ai-agent\data\train_balanced_v2\train.jsonl` (`8,254` records)

| Audit Section | Verdict | Key Metrics |
| :--- | :--- | :--- |
| 1. Internal Deduplication | **PASS** | dup_ids=0, dup_hashes=0 |
| 2. Leakage & Provenance | **PASS** | val_overlap=0, eval_overlap=0, missing_prov=0 |
| 3. Tool-Call Integrity | **PASS** | valid=1651, invalid=0 |
| 4. Sequence Truncation (8192) | **NEEDS REVIEW** | Full records preserved; 1,075 exceed 8192 tokens |

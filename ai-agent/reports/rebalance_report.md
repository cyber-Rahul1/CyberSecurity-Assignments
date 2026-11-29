# Training Dataset Rebalance Report (60/20/20)

- **Seed:** `42`
- **Output:** `C:\Users\Rahul\Desktop\CyberSecurity-Assignments\ai-agent\data\train_balanced\train.jsonl`

## Before vs. After Distribution
| Category | Before Count | Before % | After Count | After % | After Approx Tokens % |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `exploit_agentic` | 4,952 | 2.0% | 4,952 | 60.0% | 95.18% |
| `cybersecurity_knowledge` | 3,601 | 1.45% | 1,651 | 20.0% | 0.61% |
| `tool_call_replay` | 239,411 | 96.55% | 1,651 | 20.0% | 4.21% |

## Leakage & Manifest Discrepancy
- **Balanced Train vs. Val Hash Overlap:** `0`
- **Balanced Train vs. Eval Hash Overlap:** `0`
- **Manifest Discrepancy:** challenge_manifest.json reserves 8 OWASP Juice Shop challenges for live agentic evaluation, whereas data/evaluation/evaluation.jsonl contains 90 static knowledge records across 3 cybersecurity_reasoning challenge groups. These are two distinct evaluation suites.

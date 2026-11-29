# Post-Segmentation Acceptance Report

- **Total Segments:** `9,249` | **Total Tokens:** `34,165,382` | **Max Tokens:** `8192`
- **Segment %:** `{'exploit_agentic': 63.86, 'cybersecurity_knowledge': 17.85, 'tool_call_replay': 18.29}`
- **Token %:** `{'exploit_agentic': 83.05, 'cybersecurity_knowledge': 0.62, 'tool_call_replay': 16.34}`
- **Quarantined (43):** `{'by_dataset': {'agentic_red_team': 36, 'nemotron_agentic': 7}, 'by_reason': {'single_atomic_unit_exceeds_8192': 43}}`

## Verdicts
- **seq_limit_8192:** **PASS**
- **dedup_segments:** **PASS**
- **leakage_val_eval:** **PASS**
- **tool_call_integrity:** **PASS**
- **provenance:** **PASS**
- **serializer_consistency:** **PASS**

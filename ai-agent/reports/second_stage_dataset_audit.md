# Second-Stage Dataset Quality Audit

- **Tokenizer (`Qwen/Qwen3-8B`) Loaded:** `False`
- **Tokenizer Error:** `ModuleNotFoundError: No module named 'transformers'`
- **Missing Provenance Records:** `0`
- **Train vs Val Hash Overlap:** `0`
- **Train vs Eval Hash Overlap:** `0`

## Tool-Call Integrity
```json
{
  "exploit_agentic": {
    "missing_tool_calls": 4952
  },
  "cybersecurity_knowledge": {
    "missing_tool_calls": 1651
  },
  "tool_call_replay": {
    "valid_tool_calls": 1426,
    "missing_tool_calls": 225
  }
}
```

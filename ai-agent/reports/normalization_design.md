# Cybersecurity Dataset Normalization Design

## 1. Normalized Schema (`schema_version: "1.0"`)

All five datasets are normalized into a unified JSONL format validated by Pydantic (`ai-agent/preprocessing/schema.py`):

- `schema_version`: `"1.0"`
- `example_id`: Unique deterministic identifier (`"<source_dataset>:<source_file>:<line_or_index>"`).
- `source_dataset`: Dataset identifier (`pentestr1_chat`, `cybersecurity_reasoning`, `agentic_red_team`, `nemotron_agentic`, `hermes_function_calling`).
- `source_file`: Original filename or relative path under `canonical/train/`.
- `source_record_id`: Original record ID (`record_id`, `uuid`, `id`) if present, else `null`.
- `challenge_name`: `null` (reserved for downstream challenge-based decontamination; never fabricated).
- `messages`: Ordered list of `{role, content, tool_calls, tool_call_id, name, reasoning_content}`.
  - `role` is restricted to `system | user | assistant | tool`.
  - `tool_calls[].function.arguments` is always a valid JSON string.
- `tools`: List of structured tool definitions (empty list `[]` if none).
- `metadata`: `{original_metadata, sector, verified, license, category}`.

## 2. Source-Specific Formats & Mappings

### 2.1 Pentest-R1 Chat (`pentestr1_chat`)
- **Format:** JSONL (`pentestr1_chat.jsonl`).
- **Field Mapping:** `messages` -> `messages`. No `tools` or `tool_calls` in source.
- **Role Mapping:** `system`, `user`, `assistant` (1:1).
- **Tool Calls:** None; command text or narrative is preserved verbatim in `content`.

### 2.2 Cybersecurity Reasoning (`cybersecurity_reasoning`)
- **Format:** 123 canonical JSONL files under `canonical/train/`.
- **Field Mapping:** `record_id` -> `source_record_id`; `messages` -> `messages`; `metadata` + provenance fields (`source_file`, `curriculum_epoch`, `domain`, `target_item`, `mistral_layout`, `original_training_text_sha256`) -> `metadata.original_metadata`.
- **Category Derivation:** Derived from the relative directory path under `canonical/train/` (e.g., `03_toolknowledge/nmap`) and stored in `metadata.category`.
- **Role Mapping:** `system`, `user`, `assistant` (1:1).

### 2.3 Agentic Red Team (`agentic_red_team`)
- **Format:** JSONL (`agentic_red_team_verified.jsonl`).
- **Field Mapping:** `messages` -> `messages`; `sector` -> `metadata.sector`; `verified` -> `metadata.verified`.
- **Role Mapping:** `system`, `user`, `assistant` (1:1).
- **Safety Note:** `verified` is preserved as source metadata only, not treated as independent proof of real-world execution.

### 2.4 Nemotron Agentic v1 (`nemotron_agentic`)
- **Format:** Two large JSONL files (`interactive_agent.jsonl`, `tool_calling.jsonl`, ~5.79 GB total). Processed strictly via line-by-line streaming.
- **Field Mapping:** `uuid` -> `source_record_id`; `license` -> `metadata.license`; `used_in` & `reasoning` -> `metadata.original_metadata`; `tools` -> `tools`.
- **Tool Calls:** `messages[].tool_calls` normalized to `{id, type: "function", function: {name, arguments}}` with `arguments` serialized as a JSON string. `tool_call_id` and `reasoning_content` preserved.

### 2.5 Hermes Function Calling (`hermes_function_calling`)
- **Format:** Five JSON array files (`func-calling-singleturn.json`, `func-calling.json`, `glaive-function-calling-5k.json`, `json-mode-agentic.json`, `json-mode-singleturn.json`), loaded one file at a time.
- **Role Mapping:** `system` -> `system`, `human` -> `user`, `gpt` -> `assistant`, `tool` -> `tool`.
- **Tool Calls:** Extracted from `<tool_call>...</tool_call>` blocks in `gpt` turns into `tool_calls` with sequential `call_<msg_idx>_<idx>` IDs.
- **Tool Responses:** Extracted from `<tool_response>...</tool_response>` blocks in `tool` turns, matching `tool_call_id` to the corresponding pending assistant tool call.
- **Tools & Schema:** `tools` (JSON string or list) parsed into `tools[]`. `schema`, `category`, `subcategory`, `task`, `source`, `__index_level_0__` preserved in `metadata.original_metadata`.

## 3. Unsupported / Ambiguous Structures & Quarantine

- Any record with invalid JSON, missing `messages`/`conversations`, unsupported roles, or invalid tool-call JSON is quarantined into `normalization_rejections.jsonl` (or `normalization_sample_rejections.jsonl` in sample mode) with `source_dataset`, `source_file`, `line_number`, `error_type`, `error_message`, and `raw_preview`.

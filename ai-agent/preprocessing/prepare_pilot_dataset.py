import json
import os
import random
import time
from transformers import AutoTokenizer

start_time = time.time()
random.seed(42)

TRAIN_SRC = "ai-agent/data/train_balanced_v2/train.jsonl"
VAL_SRC = "ai-agent/data/validation/validation.jsonl"
OUT_DIR = "ai-agent/data/pilot_1024"
os.makedirs(OUT_DIR, exist_ok=True)

OUT_TRAIN = os.path.join(OUT_DIR, "train.jsonl")
OUT_VAL = os.path.join(OUT_DIR, "validation.jsonl")
OUT_MANIFEST = os.path.join(OUT_DIR, "pilot_manifest.json")
OUT_REPORT = os.path.join(OUT_DIR, "pilot_preparation_report.md")

MAX_SEQ_LEN = 1024
CANDIDATE_SEARCH_LIMIT = 300  # max candidates to inspect per category

TARGET_TRAIN_COUNTS = {
    "exploitation": 144,
    "knowledge_reasoning": 48,
    "tool_call_replay": 48
}
TOTAL_TARGET_TRAIN = 240

TARGET_VAL_COUNTS = {
    "exploitation": 14,      # ~60% of 24
    "knowledge_reasoning": 5, # ~20% of 24
    "tool_call_replay": 5     # ~20% of 24
}
TOTAL_TARGET_VAL = 24

print("Loading Qwen/Qwen3-0.6B tokenizer...")
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B")

def categorize_source(source_ds):
    if source_ds in ["agentic_red_team", "pentestr1_chat"]:
        return "exploitation"
    elif source_ds == "cybersecurity_reasoning":
        return "knowledge_reasoning"
    elif source_ds in ["hermes_function_calling", "nemotron_agentic"]:
        return "tool_call_replay"
    return "knowledge_reasoning"

def safely_segment_or_validate(record, target_cat, skipped_log):
    example_id = record.get("example_id", "unknown")
    msgs = record.get("messages", [])
    tools = record.get("tools") or None

    if not msgs:
        skipped_log.append({"example_id": example_id, "category": target_cat, "reason": "empty_messages"})
        return None

    # Check full sequence length
    try:
        full_text = tokenizer.apply_chat_template(msgs, tools=tools, tokenize=False, add_generation_prompt=False)
        full_ids = tokenizer(full_text, return_tensors=None)["input_ids"]
    except Exception as e:
        skipped_log.append({"example_id": example_id, "category": target_cat, "reason": f"template_error: {str(e)}"})
        return None

    if len(full_ids) <= MAX_SEQ_LEN:
        derived_rec = dict(record)
        derived_rec["pilot_category"] = target_cat
        derived_rec["token_count_1024"] = len(full_ids)
        derived_rec["provenance"] = {
            "source_file": record.get("source_file"),
            "source_record_id": record.get("source_record_id"),
            "original_example_id": example_id,
            "segmented": False
        }
        return derived_rec

    # Example > 1024: perform safe boundary segmentation
    # Rules:
    # 1. System messages preserved at the start of segmented sub-conversation.
    # 2. Assistant messages with tool_calls must NEVER be separated from their corresponding tool responses.
    # 3. Last message must be an assistant response or valid completion.
    # 4. Never split within an individual message (atomic messages).
    sys_msgs = [m for m in msgs if m.get("role") == "system"]
    non_sys = [m for m in msgs if m.get("role") != "system"]

    curr = list(sys_msgs)
    i = 0
    safe_segment = None

    while i < len(non_sys):
        m = non_sys[i]
        batch = [m]
        # If assistant with tool_calls, consume all immediate tool responses together
        if m.get("role") == "assistant" and m.get("tool_calls"):
            j = i + 1
            while j < len(non_sys) and non_sys[j].get("role") == "tool":
                batch.append(non_sys[j])
                j += 1
            i = j - 1

        candidate = curr + batch
        try:
            cand_text = tokenizer.apply_chat_template(candidate, tools=tools, tokenize=False, add_generation_prompt=False)
            cand_len = len(tokenizer(cand_text, return_tensors=None)["input_ids"])
        except Exception:
            break

        if cand_len <= MAX_SEQ_LEN:
            curr.extend(batch)
            if curr[-1].get("role") in ["assistant", "tool"]:
                safe_segment = (list(curr), cand_len)
        else:
            break
        i += 1

    if safe_segment is not None and len(safe_segment[0]) > len(sys_msgs):
        derived_rec = dict(record)
        derived_rec["messages"] = safe_segment[0]
        derived_rec["pilot_category"] = target_cat
        derived_rec["token_count_1024"] = safe_segment[1]
        derived_rec["provenance"] = {
            "source_file": record.get("source_file"),
            "source_record_id": record.get("source_record_id"),
            "original_example_id": example_id,
            "segmented": True,
            "original_token_count": len(full_ids),
            "kept_messages_count": len(safe_segment[0])
        }
        return derived_rec

    skipped_log.append({
        "example_id": example_id,
        "category": target_cat,
        "reason": f"unbreakable_long_sequence (len={len(full_ids)})"
    })
    return None

def build_subset(source_path, target_counts, name):
    print(f"\nProcessing {name} from {source_path}...")
    
    # Stratify records by category from the dataset
    records_by_category = {
        "exploitation": [],
        "knowledge_reasoning": [],
        "tool_call_replay": []
    }
    
    with open(source_path, "r", encoding="utf-8") as f:
        for line in f:
            data = json.loads(line)
            cat = categorize_source(data.get("source_dataset", ""))
            records_by_category[cat].append(data)
            
    print("  Available category pool sizes in source:")
    for c, rowlist in records_by_category.items():
        print(f"    {c}: {len(rowlist)} records")

    pools = {"exploitation": [], "knowledge_reasoning": [], "tool_call_replay": []}
    inspected_counts = {"exploitation": 0, "knowledge_reasoning": 0, "tool_call_replay": 0}
    skipped = []

    for cat in ["exploitation", "knowledge_reasoning", "tool_call_replay"]:
        target_n = target_counts[cat]
        candidates = records_by_category[cat]
        
        # Sub-stratify exploitation by source_dataset (pentestr1_chat and agentic_red_team)
        if cat == "exploitation":
            p1 = [r for r in candidates if r.get("source_dataset") == "pentestr1_chat"]
            ar = [r for r in candidates if r.get("source_dataset") == "agentic_red_team"]
            rng = random.Random(42)
            rng.shuffle(p1)
            rng.shuffle(ar)
            
            interleaved = []
            max_len = max(len(p1), len(ar))
            for k in range(max_len):
                if k < len(p1): interleaved.append(p1[k])
                if k < len(ar): interleaved.append(ar[k])
            eval_candidates = interleaved[:CANDIDATE_SEARCH_LIMIT]
        elif cat == "tool_call_replay":
            # Sub-stratify tool_call_replay across hermes_function_calling and nemotron_agentic
            hf = [r for r in candidates if r.get("source_dataset") == "hermes_function_calling"]
            nm = [r for r in candidates if r.get("source_dataset") == "nemotron_agentic"]
            rng = random.Random(42)
            rng.shuffle(hf)
            rng.shuffle(nm)
            
            interleaved = []
            max_len = max(len(hf), len(nm))
            for k in range(max_len):
                if k < len(hf): interleaved.append(hf[k])
                if k < len(nm): interleaved.append(nm[k])
            eval_candidates = interleaved[:CANDIDATE_SEARCH_LIMIT]
        else:
            rng = random.Random(42)
            shuffled = list(candidates)
            rng.shuffle(shuffled)
            eval_candidates = shuffled[:CANDIDATE_SEARCH_LIMIT]

        for record in eval_candidates:
            if len(pools[cat]) >= target_n and inspected_counts[cat] >= CANDIDATE_SEARCH_LIMIT:
                break
            inspected_counts[cat] += 1
            result = safely_segment_or_validate(record, cat, skipped)
            if result:
                pools[cat].append(result)
            if len(pools[cat]) >= target_n:
                break

    # Consolidate and report
    final_records = []
    achieved_counts = {}
    for cat, target_n in target_counts.items():
        avail = pools[cat]
        rng = random.Random(42)
        rng.shuffle(avail)
        chosen = avail[:target_n]
        achieved_counts[cat] = len(chosen)
        final_records.extend(chosen)
        print(f"  {cat}: target={target_n}, inspected={inspected_counts[cat]}, valid={len(avail)}, selected={len(chosen)}")

    random.Random(42).shuffle(final_records)
    return final_records, achieved_counts, inspected_counts, skipped

# 1. Build Train Pilot
train_records, train_counts, train_inspected, train_skipped = build_subset(
    TRAIN_SRC, TARGET_TRAIN_COUNTS, "Train Pilot (240 sequences)"
)

# 2. Build Validation Pilot
val_records, val_counts, val_inspected, val_skipped = build_subset(
    VAL_SRC, TARGET_VAL_COUNTS, "Validation Pilot (24 sequences)"
)

# 3. Write outputs
with open(OUT_TRAIN, "w", encoding="utf-8") as f:
    for r in train_records:
        f.write(json.dumps(r) + "\n")

with open(OUT_VAL, "w", encoding="utf-8") as f:
    for r in val_records:
        f.write(json.dumps(r) + "\n")

elapsed = time.time() - start_time

# 4. Manifest
manifest = {
    "creation_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "random_seed": 42,
    "max_seq_length": MAX_SEQ_LEN,
    "tokenizer": "Qwen/Qwen3-0.6B",
    "search_candidate_limit_per_category": CANDIDATE_SEARCH_LIMIT,
    "datasets": {
        "train": {
            "source_file": TRAIN_SRC,
            "output_file": OUT_TRAIN,
            "total_sequences": len(train_records),
            "target_counts": TARGET_TRAIN_COUNTS,
            "achieved_counts": train_counts,
            "category_percentages": {k: round(v / len(train_records) * 100, 2) for k, v in train_counts.items()} if train_records else {},
            "inspected_candidates": train_inspected,
            "skipped_candidates_count": len(train_skipped)
        },
        "validation": {
            "source_file": VAL_SRC,
            "output_file": OUT_VAL,
            "total_sequences": len(val_records),
            "target_counts": TARGET_VAL_COUNTS,
            "achieved_counts": val_counts,
            "category_percentages": {k: round(v / len(val_records) * 100, 2) for k, v in val_counts.items()} if val_records else {},
            "inspected_candidates": val_inspected,
            "skipped_candidates_count": len(val_skipped)
        }
    },
    "train_skipped_log_sample": train_skipped[:10],
    "val_skipped_log_sample": val_skipped[:10],
    "processing_duration_seconds": round(elapsed, 2)
}

with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

# 5. Markdown Report
report_md = f"""# Pilot Dataset Preparation Report (1024 Tokens)

**Generated**: {manifest['creation_timestamp']}  
**Random Seed**: {manifest['random_seed']}  
**Max Sequence Length**: {manifest['max_seq_length']}  
**Tokenizer**: `{manifest['tokenizer']}`  
**Processing Duration**: {manifest['processing_duration_seconds']} seconds  

---

## 1. Summary of Datasets

| Split | Output Path | Sequences | Exploitation | Reasoning | Tool-Call Replay | Ratio (Exp / Rea / Tool) |
|---|---|---|---|---|---|---|
| **Train** | `{manifest['datasets']['train']['output_file']}` | {manifest['datasets']['train']['total_sequences']} | {manifest['datasets']['train']['achieved_counts'].get('exploitation', 0)} ({manifest['datasets']['train']['category_percentages'].get('exploitation', 0)}%) | {manifest['datasets']['train']['achieved_counts'].get('knowledge_reasoning', 0)} ({manifest['datasets']['train']['category_percentages'].get('knowledge_reasoning', 0)}%) | {manifest['datasets']['train']['achieved_counts'].get('tool_call_replay', 0)} ({manifest['datasets']['train']['category_percentages'].get('tool_call_replay', 0)}%) | {manifest['datasets']['train']['category_percentages'].get('exploitation', 0)}% / {manifest['datasets']['train']['category_percentages'].get('knowledge_reasoning', 0)}% / {manifest['datasets']['train']['category_percentages'].get('tool_call_replay', 0)}% |
| **Validation** | `{manifest['datasets']['validation']['output_file']}` | {manifest['datasets']['validation']['total_sequences']} | {manifest['datasets']['validation']['achieved_counts'].get('exploitation', 0)} ({manifest['datasets']['validation']['category_percentages'].get('exploitation', 0)}%) | {manifest['datasets']['validation']['achieved_counts'].get('knowledge_reasoning', 0)} ({manifest['datasets']['validation']['category_percentages'].get('knowledge_reasoning', 0)}%) | {manifest['datasets']['validation']['achieved_counts'].get('tool_call_replay', 0)} ({manifest['datasets']['validation']['category_percentages'].get('tool_call_replay', 0)}%) | {manifest['datasets']['validation']['category_percentages'].get('exploitation', 0)}% / {manifest['datasets']['validation']['category_percentages'].get('knowledge_reasoning', 0)}% / {manifest['datasets']['validation']['category_percentages'].get('tool_call_replay', 0)}% |

---

## 2. Candidate Inspection & Yield Audit

| Split | Category | Target | Inspected Candidates (Limit={CANDIDATE_SEARCH_LIMIT}) | Valid Yield | Selected | Yield Rate |
|---|---|---|---|---|---|---|
| **Train** | Exploitation | {TARGET_TRAIN_COUNTS['exploitation']} | {manifest['datasets']['train']['inspected_candidates'].get('exploitation', 0)} | {manifest['datasets']['train']['achieved_counts'].get('exploitation', 0)} | {manifest['datasets']['train']['achieved_counts'].get('exploitation', 0)} | {round(manifest['datasets']['train']['achieved_counts'].get('exploitation', 0) / max(1, manifest['datasets']['train']['inspected_candidates'].get('exploitation', 0)) * 100, 1)}% |
| **Train** | Knowledge / Reasoning | {TARGET_TRAIN_COUNTS['knowledge_reasoning']} | {manifest['datasets']['train']['inspected_candidates'].get('knowledge_reasoning', 0)} | {manifest['datasets']['train']['achieved_counts'].get('knowledge_reasoning', 0)} | {manifest['datasets']['train']['achieved_counts'].get('knowledge_reasoning', 0)} | {round(manifest['datasets']['train']['achieved_counts'].get('knowledge_reasoning', 0) / max(1, manifest['datasets']['train']['inspected_candidates'].get('knowledge_reasoning', 0)) * 100, 1)}% |
| **Train** | Tool-Call Replay | {TARGET_TRAIN_COUNTS['tool_call_replay']} | {manifest['datasets']['train']['inspected_candidates'].get('tool_call_replay', 0)} | {manifest['datasets']['train']['achieved_counts'].get('tool_call_replay', 0)} | {manifest['datasets']['train']['achieved_counts'].get('tool_call_replay', 0)} | {round(manifest['datasets']['train']['achieved_counts'].get('tool_call_replay', 0) / max(1, manifest['datasets']['train']['inspected_candidates'].get('tool_call_replay', 0)) * 100, 1)}% |
| **Validation** | Exploitation | {TARGET_VAL_COUNTS['exploitation']} | {manifest['datasets']['validation']['inspected_candidates'].get('exploitation', 0)} | {manifest['datasets']['validation']['achieved_counts'].get('exploitation', 0)} | {manifest['datasets']['validation']['achieved_counts'].get('exploitation', 0)} | {round(manifest['datasets']['validation']['achieved_counts'].get('exploitation', 0) / max(1, manifest['datasets']['validation']['inspected_candidates'].get('exploitation', 0)) * 100, 1)}% |
| **Validation** | Knowledge / Reasoning | {TARGET_VAL_COUNTS['knowledge_reasoning']} | {manifest['datasets']['validation']['inspected_candidates'].get('knowledge_reasoning', 0)} | {manifest['datasets']['validation']['achieved_counts'].get('knowledge_reasoning', 0)} | {manifest['datasets']['validation']['achieved_counts'].get('knowledge_reasoning', 0)} | {round(manifest['datasets']['validation']['achieved_counts'].get('knowledge_reasoning', 0) / max(1, manifest['datasets']['validation']['inspected_candidates'].get('knowledge_reasoning', 0)) * 100, 1)}% |
| **Validation** | Tool-Call Replay | {TARGET_VAL_COUNTS['tool_call_replay']} | {manifest['datasets']['validation']['inspected_candidates'].get('tool_call_replay', 0)} | {manifest['datasets']['validation']['achieved_counts'].get('tool_call_replay', 0)} | {manifest['datasets']['validation']['achieved_counts'].get('tool_call_replay', 0)} | {round(manifest['datasets']['validation']['achieved_counts'].get('tool_call_replay', 0) / max(1, manifest['datasets']['validation']['inspected_candidates'].get('tool_call_replay', 0)) * 100, 1)}% |

---

## 3. Data Integrity and Segmentation Rules

1. **Deterministic Random Seed**: `42` applied to candidate shuffling and sample selection.
2. **Atomic Message Boundary Preservation**:
   - No individual message text is arbitrarily truncated.
   - For multi-turn conversations exceeding 1024 tokens, turn boundaries are walked sequentially starting with the system prompt.
   - Sequences are safely cut at valid conversational boundaries where the last turn is an assistant response or valid tool interaction.
3. **Tool Call Integrity**:
   - Assistant turns containing `tool_calls` are paired atomically with their corresponding `tool` response messages. They are never split across sequence boundaries.
4. **Full Provenance Tracked**:
   - Original `source_file`, `source_record_id`, and `original_example_id` are preserved on every single record.
   - For segmented records, `segmented: true` and `kept_messages_count` are recorded.
"""

with open(OUT_REPORT, "w", encoding="utf-8") as f:
    f.write(report_md)

print(f"\nPilot dataset generation complete in {round(elapsed, 2)}s!")
print(f"Train output: {OUT_TRAIN} ({len(train_records)} records)")
print(f"Validation output: {OUT_VAL} ({len(val_records)} records)")
print(f"Manifest: {OUT_MANIFEST}")
print(f"Report: {OUT_REPORT}")

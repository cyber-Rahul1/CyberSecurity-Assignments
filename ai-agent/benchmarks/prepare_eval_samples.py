"""Extract cleanly formatted, balanced 30 evaluation items with manageable sequence lengths (< 2048 tokens)."""

import json
from collections import defaultdict
from pathlib import Path

BENCHMARK_PATH = Path("ai-agent/data/validation/validation_benchmark_balanced.jsonl")
OUTPUT_PATH = Path("ai-agent/data/validation/stratified_30_eval.jsonl")

items_by_cat = defaultdict(list)

with open(BENCHMARK_PATH, "r", encoding="utf-8") as f:
    for line in f:
        item = json.loads(line)
        src = item.get("source_dataset", "")
        msgs = item.get("messages", [])

        # Find first user message and first assistant message
        user_msg = next((m for m in msgs if m["role"] == "user"), None)
        asst_msg = next((m for m in msgs if m["role"] == "assistant"), None)

        if not user_msg:
            continue

        u_content = user_msg.get("content", "") or ""
        a_content = ""
        if asst_msg:
            a_content = asst_msg.get("content", "") or ""
            if not a_content and asst_msg.get("tool_calls"):
                a_content = json.dumps(asst_msg["tool_calls"])

        if not a_content:
            continue

        total_chars = len(u_content) + len(a_content)
        # Filter for sequence lengths that fit comfortably in 4GB GPU without OOM (approx 200 - 1500 tokens)
        if total_chars < 50 or total_chars > 6000:
            continue

        item_repr = {
            "example_id": item["example_id"],
            "source_dataset": src,
            "user_content": u_content,
            "assistant_content": a_content,
        }

        if src in ("agentic_red_team", "pentestr1_chat") and len(items_by_cat["exploitation"]) < 10:
            item_repr["eval_category"] = "exploitation"
            items_by_cat["exploitation"].append(item_repr)
        elif src == "cybersecurity_reasoning" and len(items_by_cat["reasoning"]) < 10:
            item_repr["eval_category"] = "reasoning"
            items_by_cat["reasoning"].append(item_repr)
        elif src in ("nemotron_agentic", "hermes_function_calling") and len(items_by_cat["tool_calling"]) < 10:
            item_repr["eval_category"] = "tool_calling"
            items_by_cat["tool_calling"].append(item_repr)

print({k: len(v) for k, v in items_by_cat.items()})

selected = []
for cat in ["exploitation", "reasoning", "tool_calling"]:
    selected.extend(items_by_cat[cat])

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    for it in selected:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")

print(f"Saved {len(selected)} items to {OUTPUT_PATH}")

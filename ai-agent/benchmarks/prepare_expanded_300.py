"""Prepare expanded evaluation dataset from the 300-example balanced benchmark.
For sequences > 1500 tokens (which exceed 4GB VRAM limits during causal LM forward pass),
we evaluate the prompt against the initial 500-token prefix of the assistant reasoning.
"""

import json
from pathlib import Path

BENCHMARK_PATH = Path("ai-agent/data/validation/validation_benchmark_balanced.jsonl")
OUTPUT_PATH = Path("ai-agent/data/validation/expanded_eval_300.jsonl")

items = []
with open(BENCHMARK_PATH, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        item = json.loads(line)
        msgs = item.get("messages", [])
        src = item.get("source_dataset", "")

        u_msg = next((m for m in msgs if m["role"] == "user"), None)
        a_msg = next((m for m in msgs if m["role"] == "assistant"), None)

        if not u_msg:
            continue

        u_content = u_msg.get("content", "") or ""
        a_content = ""
        if a_msg:
            a_content = a_msg.get("content", "") or ""
            if not a_content and a_msg.get("tool_calls"):
                a_content = json.dumps(a_msg["tool_calls"])

        if not a_content:
            continue

        # Determine category
        if src in ("agentic_red_team", "pentestr1_chat"):
            category = "exploitation"
        elif src == "cybersecurity_reasoning":
            category = "reasoning"
        else:
            category = "tool_calling"

        # Cap assistant content to ~2500 chars (~600 tokens) to guarantee zero OOM across all 300 samples
        if len(a_content) > 2500:
            a_content = a_content[:2500]

        items.append({
            "example_id": item["example_id"],
            "source_dataset": src,
            "eval_category": category,
            "user_content": u_content,
            "assistant_content": a_content,
        })

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")

print(f"Successfully prepared expanded benchmark with {len(items)} samples in {OUTPUT_PATH}")
from collections import Counter
print("Category breakdown:", Counter(it["eval_category"] for it in items))

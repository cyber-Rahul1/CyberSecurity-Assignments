"""Comprehensive non-mutating audit script for all verified Juice Shop trajectories."""

import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path("ai-agent").resolve()
VERIFIED_DIR = PROJECT_ROOT / "data" / "generated" / "juice_shop_pilot" / "verified"
MANIFEST_PATH = PROJECT_ROOT / "data" / "generated" / "challenge_manifest.json"

manifest = json.load(open(MANIFEST_PATH, encoding="utf-8"))
training_allocated = set(manifest["splits"]["training_challenges"])
eval_reserved = set(manifest["splits"]["evaluation_challenges"])

files = sorted(list(VERIFIED_DIR.glob("*.jsonl")))
print(f"Total verified files found: {len(files)}")

run_ids = set()
challenge_counts = {}
accepted_records = []
rejected_records = []

for p in files:
    try:
        with open(p, "r", encoding="utf-8") as f:
            content = f.read().strip()
        data = json.loads(content)
    except Exception as exc:
        rejected_records.append((p.name, f"JSON parse error: {exc}"))
        continue

    run_id = data.get("run_id")
    challenge_key = data.get("challenge_key")
    before_solved = data.get("before_solved")
    after_solved = data.get("after_solved")
    obj_status = data.get("objective_status")
    indep_verified = data.get("independently_verified")
    tool_calls = data.get("tool_calls", [])
    webhook_events = data.get("webhook_events", [])
    messages = data.get("messages", [])

    # Checks
    rejection_reasons = []

    if not run_id:
        rejection_reasons.append("Missing run_id")
    elif run_id in run_ids:
        rejection_reasons.append(f"Duplicate run_id: {run_id}")
    else:
        run_ids.add(run_id)

    if challenge_key in eval_reserved:
        rejection_reasons.append(f"Reserved evaluation challenge: {challenge_key}")
    elif challenge_key not in training_allocated:
        rejection_reasons.append(f"Challenge not in training allocation: {challenge_key}")

    if before_solved is not False:
        rejection_reasons.append(f"Initial state not unsolved: before_solved={before_solved}")

    if after_solved is not True:
        rejection_reasons.append(f"Final state not solved: after_solved={after_solved}")

    if obj_status != "solved":
        rejection_reasons.append(f"Objective status not solved: {obj_status}")

    if not indep_verified:
        rejection_reasons.append("independently_verified flag is False")

    if not tool_calls:
        rejection_reasons.append("No tool calls recorded")

    if not webhook_events:
        rejection_reasons.append("No webhook events recorded")
    else:
        # Check webhook event validity
        ev = webhook_events[0]
        if not ev.get("exact_flag_match"):
            rejection_reasons.append("Webhook flag match is not True")
        if ev.get("challenge_key") != challenge_key:
            rejection_reasons.append("Webhook challenge key mismatch")

    if rejection_reasons:
        rejected_records.append((p.name, "; ".join(rejection_reasons)))
    else:
        accepted_records.append({
            "file": p.name,
            "run_id": run_id,
            "challenge_key": challenge_key,
            "tool_steps": len(tool_calls),
            "webhook_timestamp": webhook_events[0].get("timestamp"),
            "issuer_app": webhook_events[0].get("issuer_app"),
            "issuer_version": webhook_events[0].get("issuer_version"),
        })
        challenge_counts[challenge_key] = challenge_counts.get(challenge_key, 0) + 1

print("\n--- AUDIT RESULTS ---")
print(f"Total files inspected: {len(files)}")
print(f"Unique run IDs: {len(run_ids)}")
print(f"Accepted verified records: {len(accepted_records)}")
print(f"Rejected records: {len(rejected_records)}")

if rejected_records:
    print("\nREJECTED DETAILS:")
    for fn, reason in rejected_records:
        print(f"  - {fn}: {reason}")

print("\nCHALLENGE DISTRIBUTION OF ACCEPTED TRAJECTORIES:")
for k, v in challenge_counts.items():
    print(f"  - {k}: {v}")

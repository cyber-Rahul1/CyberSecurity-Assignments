"""Exact (SHA-256) and conservative near-duplicate detection for normalized_v2."""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path


def _canonical_hash(rec: dict) -> str:
    """Compute SHA-256 over canonical messages (role, content, tool_calls) and tools."""
    canon_msgs = []
    for m in rec.get("messages", []):
        canon_msgs.append({
            "role": m.get("role"),
            "content": m.get("content"),
            "tool_calls": [
                {"name": tc["function"]["name"], "arguments": tc["function"]["arguments"]}
                for tc in (m.get("tool_calls") or [])
            ] if m.get("tool_calls") else None,
        })
    payload = json.dumps(
        {"messages": canon_msgs, "tools": rec.get("tools", [])},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _text_signature(rec: dict) -> str:
    """Extract normalized text for scalable near-duplicate banding."""
    parts = [str(m.get("content") or "") for m in rec.get("messages", [])]
    text = re.sub(r"\s+", " ", " ".join(parts).lower()).strip()
    return text


def _band_hashes(text: str, num_bands: int = 4) -> list[str]:
    """Compute lightweight band hashes over word shingles for O(N) candidate grouping."""
    words = text.split()
    if len(words) < 12:
        return []
    shingles = [
        hashlib.md5(" ".join(words[i : i + 5]).encode("utf-8")).hexdigest()[:8]
        for i in range(0, min(len(words) - 4, 80), 4)
    ]
    if len(shingles) < num_bands:
        return []
    step = max(1, len(shingles) // num_bands)
    return [
        f"b{b}:" + ":".join(shingles[b * step : (b + 1) * step])
        for b in range(num_bands)
    ]


def run_deduplication(
    in_dir: Path,
    out_path: Path,
    report_path: Path,
    near_dup_path: Path,
) -> dict:
    """Stream-deduplicate all JSONL files in in_dir."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    seen_hashes: dict[str, dict] = {}
    band_index: dict[str, list[str]] = defaultdict(list)
    near_dup_pairs: list[dict] = []

    total_input = 0
    exact_dups = 0
    tmp_out = out_path.with_suffix(".jsonl.tmp")

    # Pass 1: stream and record exact duplicates + provenance
    jsonl_files = sorted(in_dir.glob("*.jsonl"))
    with open(tmp_out, "w", encoding="utf-8") as out_f:
        for fp in jsonl_files:
            print(f"[dedup] Reading {fp.name}...", flush=True)
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    total_input += 1
                    rec = json.loads(stripped)
                    h = _canonical_hash(rec)
                    prov = {
                        "example_id": rec["example_id"],
                        "source_dataset": rec["source_dataset"],
                        "source_file": rec["source_file"],
                    }
                    if h in seen_hashes:
                        exact_dups += 1
                        seen_hashes[h]["duplicates"].append(prov)
                        continue

                    seen_hashes[h] = {"primary": prov, "duplicates": []}
                    rec.setdefault("metadata", {}).setdefault("original_metadata", {})[
                        "content_sha256"
                    ] = h

                    # Conservative near-duplicate candidate check via band hashing
                    sig = _text_signature(rec)
                    for bh in _band_hashes(sig):
                        bucket = band_index[bh]
                        if bucket and len(near_dup_pairs) < 5000:
                            near_dup_pairs.append({
                                "candidate_a": bucket[0],
                                "candidate_b": rec["example_id"],
                                "band": bh,
                            })
                        if len(bucket) < 5:
                            bucket.append(rec["example_id"])

                    out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    os.replace(tmp_out, out_path)

    with open(near_dup_path, "w", encoding="utf-8") as nd_f:
        for pair in near_dup_pairs:
            nd_f.write(json.dumps(pair) + "\n")

    dup_provenance = [
        v for v in seen_hashes.values() if v["duplicates"]
    ]
    report = {
        "total_input_records": total_input,
        "exact_duplicates_removed": exact_dups,
        "unique_records_retained": len(seen_hashes),
        "near_duplicate_candidates": len(near_dup_pairs),
        "duplicate_provenance_groups": len(dup_provenance),
        "duplicate_provenance_sample": dup_provenance[:50],
        "output_file": str(out_path),
    }
    with open(report_path, "w", encoding="utf-8") as rep_f:
        json.dump(report, rep_f, indent=2)

    print(
        f"[dedup] Done: {len(seen_hashes)}/{total_input} unique retained, "
        f"{exact_dups} exact dups removed, {len(near_dup_pairs)} near-dup candidates.",
        flush=True,
    )
    return report


def main() -> None:
    ai_agent = Path(__file__).resolve().parent.parent
    run_deduplication(
        in_dir=ai_agent / "data" / "normalized_v2",
        out_path=ai_agent / "data" / "cleaned" / "deduplicated.jsonl",
        report_path=ai_agent / "reports" / "deduplication_report.json",
        near_dup_path=ai_agent / "reports" / "near_duplicate_candidates.jsonl",
    )


if __name__ == "__main__":
    main()

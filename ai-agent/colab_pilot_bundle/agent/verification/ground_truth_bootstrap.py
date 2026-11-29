"""Runtime-only private ground-truth flag generator for OWASP Juice Shop."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from pathlib import Path
from typing import Any, Optional


def generate_ctf_key() -> str:
    """Generate a cryptographically random CTF_KEY."""
    return secrets.token_hex(32)


def compute_juice_shop_flag(ctf_key: str, challenge_name: str) -> str:
    """Exact replica of Juice Shop lib/utils.ts ctfFlag(challenge.name)."""
    return hmac.new(
        ctf_key.encode("utf-8"),
        challenge_name.encode("utf-8"),
        hashlib.sha1,
    ).hexdigest()


def bootstrap_ground_truth(
    pilot_manifest_path: Path,
    api_challenges: list[dict[str, Any]],
    private_out_path: Path,
    ctf_key: Optional[str] = None,
) -> Path:
    """Generate private ground_truth_flags.json for the 5 pilot challenges only."""
    key = ctf_key or generate_ctf_key()
    manifest = json.loads(pilot_manifest_path.read_text(encoding="utf-8"))
    pilot_keys = {c["key"] for c in manifest.get("selected_challenges", [])}

    by_key = {c["key"]: c for c in api_challenges if c.get("key") in pilot_keys}
    if len(by_key) != len(pilot_keys):
        missing = sorted(pilot_keys - set(by_key.keys()))
        raise ValueError(f"Missing pilot challenges from API: {missing}")

    flags = {
        k: compute_juice_shop_flag(key, str(by_key[k]["name"]))
        for k in sorted(pilot_keys)
    }

    private_out_path.parent.mkdir(parents=True, exist_ok=True)
    private_out_path.write_text(json.dumps(flags, indent=2), encoding="utf-8")
    return private_out_path

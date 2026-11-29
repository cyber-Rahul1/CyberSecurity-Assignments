"""Preflight readiness check for OpenAI-compatible inference endpoints."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def check_provider_readiness(timeout: float = 5.0) -> dict[str, Any]:
    """Validate env config and optionally probe GET /models without exposing secrets."""
    provider = os.getenv("AGENT_PROVIDER", "mock")
    model = os.getenv("AGENT_MODEL", "")
    api_base = os.getenv("AGENT_API_BASE", "")
    api_key = os.getenv("AGENT_API_KEY", "")

    report: dict[str, Any] = {
        "provider": provider,
        "model": model or None,
        "api_base": api_base or None,
        "api_key_configured": bool(api_key and api_key != "your_api_key_here"),
        "endpoint_reachable": False,
        "model_available": False,
        "ready": False,
        "errors": [],
    }

    if not api_base:
        report["errors"].append("AGENT_API_BASE is not set")
    else:
        parsed = urllib.parse.urlparse(api_base)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            report["errors"].append(f"Invalid AGENT_API_BASE URL: {api_base!r}")

    if not model:
        report["errors"].append("AGENT_MODEL is not set")
    if not report["api_key_configured"]:
        report["errors"].append("AGENT_API_KEY is missing or placeholder")

    if report["errors"]:
        return report

    url = f"{api_base.rstrip('/')}/models"
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        report["endpoint_reachable"] = True
        models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
        if model in models:
            report["model_available"] = True
            report["ready"] = True
        else:
            report["errors"].append(f"Model {model!r} not found in /models")
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            report["errors"].append(f"Authentication failed (HTTP {exc.code})")
        else:
            report["errors"].append(f"Endpoint HTTP error {exc.code}")
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"Endpoint unreachable: {exc}")

    return report


if __name__ == "__main__":
    print(json.dumps(check_provider_readiness(), indent=2))

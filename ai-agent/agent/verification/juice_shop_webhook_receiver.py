"""Isolated loopback-only OWASP Juice Shop SOLUTIONS_WEBHOOK receiver."""

from __future__ import annotations

import hmac
import json
import secrets
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Optional


class WebhookState:
    """In-memory state for received Juice Shop solution webhooks."""

    def __init__(
        self,
        secret_path: str,
        expected_flags: dict[str, str],
        expected_app_name: str = "OWASP Juice Shop",
        expected_app_version: str = "20.4.0-SNAPSHOT",
    ) -> None:
        self.secret_path = secret_path.strip("/")
        self._expected_flags = dict(expected_flags)
        self.expected_app_name = expected_app_name
        self.expected_app_version = expected_app_version
        self.events: list[dict[str, Any]] = []
        self._seen_keys: set[str] = set()

    def process_payload(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        solution = payload.get("solution") or {}
        challenge_key = solution.get("challenge")
        received_flag = payload.get("ctfFlag")
        issuer = payload.get("issuer") or {}
        app_name = issuer.get("appName")
        app_version = issuer.get("version")

        if app_name != self.expected_app_name:
            return 403, {"status": "rejected", "reason": "invalid_issuer"}
        if app_version != self.expected_app_version:
            return 403, {"status": "rejected", "reason": "invalid_version"}
        if not isinstance(challenge_key, str) or challenge_key not in self._expected_flags:
            return 400, {"status": "rejected", "reason": "unexpected_or_unallocated_challenge"}
        if challenge_key in self._seen_keys:
            return 200, {"status": "duplicate_ignored"}

        expected = self._expected_flags[challenge_key]
        matched = isinstance(received_flag, str) and hmac.compare_digest(
            received_flag.encode("utf-8"), expected.encode("utf-8")
        )
        if not matched:
            return 403, {"status": "rejected", "reason": "flag_mismatch"}

        self._seen_keys.add(challenge_key)
        self.events.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "challenge_key": challenge_key,
            "issuer_app": app_name,
            "issuer_version": app_version,
            "exact_flag_match": True,
        })
        return 200, {"status": "ok"}


def create_webhook_server(
    expected_flags: dict[str, str],
    port: int = 0,
    secret_path: Optional[str] = None,
    expected_app_version: str = "20.4.0-SNAPSHOT",
) -> tuple[HTTPServer, WebhookState]:
    """Create an HTTPServer bound exclusively to 127.0.0.1."""
    path_token = secret_path or f"webhook-{secrets.token_urlsafe(24)}"
    state = WebhookState(
        secret_path=path_token,
        expected_flags=expected_flags,
        expected_app_version=expected_app_version,
    )

    class _Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            if self.path.strip("/") != state.secret_path:
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self.send_response(400)
                self.end_headers()
                return
            code, resp = state.process_payload(payload)
            body = json.dumps(resp).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            return  # Never log payloads or secrets

    server = HTTPServer(("127.0.0.1", port), _Handler)
    return server, state

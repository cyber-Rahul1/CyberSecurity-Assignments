"""Read-only HTTP client for local OWASP Juice Shop instances."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from agent.config import ExecutionPolicy


class _NoExternalRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject all HTTP redirects outside the local allowlist."""

    def __init__(self, allowed_hosts: tuple[str, ...]) -> None:
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        parsed = urllib.parse.urlparse(newurl)
        if parsed.hostname not in self.allowed_hosts:
            raise PermissionError(f"Blocked redirect to non-local host: {newurl!r}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class JuiceShopClient:
    """Controlled, read-only HTTP client for localhost OWASP Juice Shop."""

    def __init__(
        self,
        base_url: str = "http://localhost:3000",
        policy: ExecutionPolicy | None = None,
    ) -> None:
        self.policy = policy or ExecutionPolicy()
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError(f"Unsupported URL scheme: {parsed.scheme!r}")
        if parsed.hostname not in self.policy.allowed_hosts:
            raise PermissionError(
                f"Target host {parsed.hostname!r} is not in local allowlist {self.policy.allowed_hosts}"
            )
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        if port not in self.policy.allowed_ports:
            raise PermissionError(
                f"Target port {port} is not in allowed ports {self.policy.allowed_ports}"
            )
        self.base_url = base_url.rstrip("/")
        self._last_request_ts = 0.0
        self._opener = urllib.request.build_opener(
            _NoExternalRedirectHandler(self.policy.allowed_hosts)
        )

    def _get_json(self, path: str) -> dict[str, Any]:
        elapsed = time.monotonic() - self._last_request_ts
        if elapsed < self.policy.min_request_interval_seconds:
            time.sleep(self.policy.min_request_interval_seconds - elapsed)

        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
        self._last_request_ts = time.monotonic()

        with self._opener.open(req, timeout=self.policy.request_timeout_seconds) as resp:
            raw = resp.read(self.policy.max_response_bytes + 1)
            if len(raw) > self.policy.max_response_bytes:
                raise ValueError("Response exceeded maximum allowed size")
            return json.loads(raw.decode("utf-8"))

    def test_connection(self) -> bool:
        """Return True if /api/Challenges is reachable and returns valid JSON."""
        data = self._get_json("/api/Challenges")
        return isinstance(data, dict) and "data" in data

    def request(
        self,
        method: str,
        path: str,
        body: str | None = None,
    ) -> dict[str, Any]:
        """Execute a restricted local HTTP request against Juice Shop."""
        method_upper = method.upper()
        read_only_methods = {"GET", "HEAD", "OPTIONS"}
        state_changing_methods = {"POST", "PUT", "PATCH", "DELETE"}

        if method_upper not in read_only_methods | state_changing_methods:
            raise ValueError(f"Unsupported HTTP method: {method!r}")
        if method_upper in state_changing_methods and not self.policy.allow_state_changing_requests:
            raise PermissionError(
                f"State-changing HTTP method {method_upper} requires explicit human approval "
                "(ExecutionPolicy.allow_state_changing_requests=True)"
            )
        if not path.startswith("/"):
            raise ValueError("Path must start with '/'")

        elapsed = time.monotonic() - self._last_request_ts
        if elapsed < self.policy.min_request_interval_seconds:
            time.sleep(self.policy.min_request_interval_seconds - elapsed)

        url = f"{self.base_url}{path}"
        data = body.encode("utf-8") if body is not None else None
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, method=method_upper, headers=headers)
        self._last_request_ts = time.monotonic()

        with self._opener.open(req, timeout=self.policy.request_timeout_seconds) as resp:
            raw = resp.read(self.policy.max_response_bytes + 1)
            if len(raw) > self.policy.max_response_bytes:
                raise ValueError("Response exceeded maximum allowed size")
            return {
                "status_code": resp.status,
                "body": raw.decode("utf-8", errors="replace"),
            }

    def list_challenges(self) -> list[dict[str, Any]]:
        """Retrieve challenge list from GET /api/Challenges."""
        payload = self._get_json("/api/Challenges")
        challenges = payload.get("data", [])
        if not isinstance(challenges, list):
            raise ValueError("Unexpected /api/Challenges response format")
        return challenges

    def get_challenge_status(self, challenge_key: str) -> dict[str, Any]:
        """Inspect a specific challenge's completion state by key or name."""
        for ch in self.list_challenges():
            if ch.get("key") == challenge_key or ch.get("name") == challenge_key:
                return {
                    "key": ch.get("key"),
                    "name": ch.get("name"),
                    "category": ch.get("category"),
                    "difficulty": ch.get("difficulty"),
                    "solved": bool(ch.get("solved", False)),
                }
        raise ValueError(f"Challenge not found: {challenge_key!r}")

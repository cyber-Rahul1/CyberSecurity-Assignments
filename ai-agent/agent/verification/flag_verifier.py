"""Exact constant-time flag verifier using private ground-truth configuration."""

from __future__ import annotations

import hmac
import json
from pathlib import Path

from agent.verification.base import VerificationResult


class ExactFlagVerifier:
    """Verifies captured flags against a private ground-truth store using hmac.compare_digest."""

    verification_method = "exact_flag_match"

    def __init__(self, ground_truth: dict[str, str]) -> None:
        self._ground_truth = dict(ground_truth)

    @classmethod
    def from_json_file(cls, path: Path) -> ExactFlagVerifier:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Ground-truth flag store must be a JSON object")
        return cls({str(k): str(v) for k, v in data.items()})

    def verify(self, challenge_id: str, captured_flag: str) -> VerificationResult:
        if challenge_id not in self._ground_truth:
            return VerificationResult(
                verification_method=self.verification_method,
                passed=False,
                details="Challenge ID not found in ground-truth store",
            )
        expected = self._ground_truth[challenge_id]
        matched = hmac.compare_digest(captured_flag.encode("utf-8"), expected.encode("utf-8"))
        return VerificationResult(
            verification_method=self.verification_method,
            passed=matched,
            details="Exact flag match" if matched else "Flag mismatch",
        )

    def verify_with_webhook(
        self,
        challenge_id: str,
        captured_flag: str,
        webhook_events: list[dict],
    ) -> dict[str, bool]:
        """Distinguish candidate flag, exact match, webhook receipt, and full verification."""
        exact = self.verify(challenge_id, captured_flag).passed
        webhook_ok = any(
            ev.get("challenge_key") == challenge_id and ev.get("exact_flag_match") is True
            for ev in webhook_events
        )
        return {
            "candidate_flag_provided": bool(captured_flag),
            "exact_flag_match": exact,
            "webhook_received": webhook_ok,
            "independently_verified": bool(exact and webhook_ok),
        }

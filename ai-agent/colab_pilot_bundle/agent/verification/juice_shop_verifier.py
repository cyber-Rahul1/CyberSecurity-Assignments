"""Juice Shop challenge-status verifier (separate from exact flag matching)."""

from __future__ import annotations

from agent.tools.juice_shop_client import JuiceShopClient
from agent.verification.base import VerificationResult


class JuiceShopStatusVerifier:
    """Checks whether a challenge is reported as solved by /api/Challenges."""

    verification_method = "juice_shop_challenge_status"

    def __init__(self, client: JuiceShopClient) -> None:
        self.client = client

    def verify(self, challenge_key: str) -> VerificationResult:
        status = self.client.get_challenge_status(challenge_key)
        solved = bool(status.get("solved", False))
        return VerificationResult(
            verification_method=self.verification_method,
            passed=solved,
            details=f"challenge={challenge_key}, solved={solved}",
        )

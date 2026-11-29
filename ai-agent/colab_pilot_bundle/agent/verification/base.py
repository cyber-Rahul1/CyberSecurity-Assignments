"""Base verification result model."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel


class VerificationResult(BaseModel):
    verification_method: str
    passed: bool
    details: Optional[str] = None

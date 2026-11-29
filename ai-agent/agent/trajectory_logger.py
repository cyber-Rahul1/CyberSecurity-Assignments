"""Structured JSONL trajectory logger separating candidate and verified runs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from agent.messages import AgentRunResult
from agent.verification.base import VerificationResult


class TrajectoryLogger:
    """Logs agent runs to data/generated/candidates/ or data/generated/verified/."""

    def __init__(self, base_dir: Path) -> None:
        self.candidates_dir = base_dir / "candidates"
        self.verified_dir = base_dir / "verified"
        self.candidates_dir.mkdir(parents=True, exist_ok=True)
        self.verified_dir.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        result: AgentRunResult,
        lab_id: str,
        challenge_id: str,
        verification: Optional[VerificationResult] = None,
    ) -> Path:
        is_verified = (
            verification is not None
            and verification.verification_method == "exact_flag_match"
            and verification.passed is True
        )
        target_dir = self.verified_dir if is_verified else self.candidates_dir
        out_file = target_dir / f"{lab_id}_trajectories.jsonl"

        tool_calls = []
        tool_responses = []
        for m in result.messages:
            if m.tool_calls:
                tool_calls.extend([tc.model_dump() for tc in m.tool_calls])
            if m.role == "tool":
                tool_responses.append(m.model_dump())

        record = {
            "run_id": result.run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "lab_id": lab_id,
            "challenge_id": challenge_id,
            "objective": result.objective,
            "messages": [m.model_dump() for m in result.messages],
            "tool_calls": tool_calls,
            "tool_responses": tool_responses,
            "step_count": result.step_count,
            "final_response": result.final_response,
            "verification_method": verification.verification_method if verification else None,
            "verification_result": verification.passed if verification else None,
            "execution_status": result.status,
        }
        with open(out_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return out_file

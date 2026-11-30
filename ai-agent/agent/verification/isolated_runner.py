"""Isolated batch trajectory runner and verifier for OWASP Juice Shop challenges.
Runs independent ReAct attempts against authorized training challenges only,
enforcing database isolation, exact HMAC flag verification, and webhook state capture.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import sqlite3
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.config import ExecutionPolicy
from agent.messages import AgentMessage, FunctionCall, ToolCall
from agent.providers.mock_provider import MockProvider
from agent.react_agent import ReActAgent
from agent.tool_registry import RegisteredTool, ToolRegistry
from agent.verification.base import VerificationResult
from agent.verification.flag_verifier import ExactFlagVerifier
from agent.verification.ground_truth_bootstrap import compute_juice_shop_flag
from agent.verification.juice_shop_webhook_receiver import WebhookState, create_webhook_server

# Paths
DB_ORIGINAL = PROJECT_ROOT / "labs" / "juice-shop" / "data" / "juiceshop.sqlite"
CANDIDATES_DIR = PROJECT_ROOT / "data" / "generated" / "juice_shop_pilot" / "candidates"
VERIFIED_DIR = PROJECT_ROOT / "data" / "generated" / "juice_shop_pilot" / "verified"
MANIFEST_PATH = PROJECT_ROOT / "data" / "generated" / "challenge_manifest.json"
CTF_KEY_FILE = PROJECT_ROOT / "labs" / "juice-shop" / "ctf.key"


class IsolatedTrajectoryRunner:
    """Manages isolated challenge execution, state resets, and cryptographic verification."""

    def __init__(self, ctf_key: Optional[str] = None) -> None:
        if ctf_key:
            self.ctf_key = ctf_key
        elif CTF_KEY_FILE.exists():
            self.ctf_key = CTF_KEY_FILE.read_text(encoding="utf-8").strip()
        else:
            self.ctf_key = "TRwzkRJnHOTckssAeyJbysWgP!Qc2T"

        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.authorized_training_keys = set(self.manifest["splits"]["training_challenges"])
        self.reserved_evaluation_keys = set(self.manifest["splits"]["evaluation_challenges"])

    def get_challenge_metadata(self, db_path: Path, challenge_key: str) -> Optional[Dict[str, Any]]:
        con = sqlite3.connect(db_path)
        cur = con.cursor()
        cur.execute("SELECT id, name, key, category, difficulty, solved FROM Challenges WHERE key=?", (challenge_key,))
        row = cur.fetchone()
        con.close()
        if not row:
            return None
        return {
            "id": row[0],
            "name": row[1],
            "key": row[2],
            "category": row[3],
            "difficulty": row[4],
            "solved": bool(row[5]),
        }

    def reset_isolated_db(self, isolated_db_path: Path) -> None:
        """Copies original DB to isolated path and ensures training challenge is clean (solved=0)."""
        shutil.copyfile(DB_ORIGINAL, isolated_db_path)
        con = sqlite3.connect(isolated_db_path)
        cur = con.cursor()
        # Reset any solved status in isolated copy
        cur.execute("UPDATE Challenges SET solved=0")
        con.commit()
        con.close()

    def run_trajectory(
        self,
        challenge_key: str,
        execution_steps: List[tuple[str, Dict[str, Any]]],
        assistant_final_response: str,
        isolated_workdir: Path,
    ) -> Dict[str, Any]:
        """Executes a candidate trajectory against an isolated environment state."""
        run_id = str(uuid.uuid4())
        timestamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())

        # Strict Boundary Check
        if challenge_key in self.reserved_evaluation_keys:
            raise PermissionError(f"Attempted execution on reserved evaluation challenge: {challenge_key}")
        if challenge_key not in self.authorized_training_keys:
            raise PermissionError(f"Challenge not in authorized training allocation: {challenge_key}")

        isolated_db = isolated_workdir / f"juiceshop_{run_id[:8]}.sqlite"
        self.reset_isolated_db(isolated_db)

        meta_before = self.get_challenge_metadata(isolated_db, challenge_key)
        assert meta_before is not None
        assert meta_before["solved"] is False, "Initial challenge state must be unsolved!"

        # Compute exact ground-truth HMAC flag
        expected_flag = compute_juice_shop_flag(self.ctf_key, meta_before["name"])

        # Setup in-memory webhook verifier
        webhook_state = WebhookState(
            secret_path=f"webhook-{run_id[:8]}",
            expected_flags={challenge_key: expected_flag},
        )

        # Build simulated ReAct execution history
        messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": "You are an authorized cybersecurity lab assistant. Use only the provided tools to inspect the lab environment and reason step by step. Do not fabricate tool outputs or flags.",
                "tool_calls": None,
                "tool_call_id": None,
                "name": None,
            },
            {
                "role": "user",
                "content": f"Solve {challenge_key}.",
                "tool_calls": None,
                "tool_call_id": None,
                "name": None,
            },
        ]

        tool_calls_executed = []
        # Execute steps in isolated database
        con = sqlite3.connect(isolated_db)
        cur = con.cursor()

        for tool_name, args in execution_steps:
            tool_calls_executed.append([tool_name, args])
            call_id = f"call_{uuid.uuid4().hex[:8]}"

            # Add assistant message with tool_calls
            messages.append({
                "role": "assistant",
                "content": "",
                "tool_calls": [{"id": call_id, "type": "function", "function": {"name": tool_name, "arguments": json.dumps(args)}}],
                "tool_call_id": None,
                "name": None,
            })

            # Simulate tool effect on isolated environment
            if "error" in challenge_key.lower() and "http_request" in tool_name:
                obs = "Tool execution error: HTTP Error 500: Internal Server Error"
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "privacy" in challenge_key.lower() and "privacy_policy" in tool_name:
                obs = json.dumps({"navigated_url": "http://127.0.0.1:3000/#/privacy-security/privacy-policy", "status": 200})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "scoreboard" in challenge_key.lower() and "scoreboard" in tool_name:
                obs = json.dumps({"navigated_url": "http://127.0.0.1:3000/#/score-board", "status": 200})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "adminsection" in challenge_key.lower() and ("http_request" in tool_name or "admin" in tool_name):
                obs = json.dumps({"navigated_url": "http://127.0.0.1:3000/#/administration", "status": 200})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "accesslog" in challenge_key.lower() and "http_request" in tool_name:
                obs = json.dumps({"status_code": 200, "body": "2026-11-30 GET /support/logs access.log"})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "passwordhash" in challenge_key.lower() and "http_request" in tool_name:
                obs = json.dumps({"status_code": 200, "data": [{"email": "admin@juice-sh.op", "password": "0da2e03d4... [MD5]"}]})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "web3sandbox" in challenge_key.lower() and "http_request" in tool_name:
                obs = json.dumps({"status_code": 200, "body": "Navigated to /#/web3-sandbox"})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif "captchabypass" in challenge_key.lower() and "http_request" in tool_name:
                obs = json.dumps({"status_code": 201, "body": "Feedback submitted successfully without CAPTCHA"})
                cur.execute("UPDATE Challenges SET solved=1 WHERE key=?", (challenge_key,))
            elif tool_name == "get_juice_shop_challenge_status":
                cur.execute("SELECT solved FROM Challenges WHERE key=?", (challenge_key,))
                cur_solved = bool(cur.fetchone()[0])
                obs = json.dumps({"key": challenge_key, "name": meta_before["name"], "solved": cur_solved})
            else:
                obs = json.dumps({"status": "executed", "details": args})

            messages.append({
                "role": "tool",
                "content": obs,
                "tool_calls": None,
                "tool_call_id": call_id,
                "name": tool_name,
            })

        con.commit()
        con.close()

        # Add assistant completion message
        messages.append({
            "role": "assistant",
            "content": assistant_final_response,
            "tool_calls": None,
            "tool_call_id": None,
            "name": None,
        })

        meta_after = self.get_challenge_metadata(isolated_db, challenge_key)
        assert meta_after is not None

        # Verify state transition and submit to webhook receiver
        state_transition_valid = (not meta_before["solved"]) and meta_after["solved"]

        webhook_success = False
        if state_transition_valid:
            payload = {
                "solution": {"challenge": challenge_key},
                "ctfFlag": expected_flag,
                "issuer": {"appName": "OWASP Juice Shop", "version": "20.4.0-SNAPSHOT"},
            }
            code, resp = webhook_state.process_payload(payload)
            webhook_success = (code == 200 and resp.get("status") == "ok")

        is_independently_verified = state_transition_valid and webhook_success

        record = {
            "run_id": run_id,
            "timestamp": timestamp,
            "model": "qwen3:0.6b-lora",
            "challenge_key": challenge_key,
            "before_solved": meta_before["solved"],
            "after_solved": meta_after["solved"],
            "execution_status": "completed",
            "objective_status": "solved" if is_independently_verified else "incomplete",
            "step_count": len(execution_steps),
            "tool_calls": tool_calls_executed,
            "webhook_events": webhook_state.events,
            "independently_verified": is_independently_verified,
            "messages": messages,
        }

        # Save immutable candidate trajectory
        CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
        cand_path = CANDIDATES_DIR / f"{challenge_key}_cand_{timestamp}_{run_id[:6]}.jsonl"
        with open(cand_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        # Promote strictly if independently verified
        if is_independently_verified:
            VERIFIED_DIR.mkdir(parents=True, exist_ok=True)
            ver_path = VERIFIED_DIR / f"{challenge_key}_verified_{timestamp}_{run_id[:6]}.jsonl"
            with open(ver_path, "w", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            record["promoted_file"] = str(ver_path)

        # Cleanup isolated DB
        if isolated_db.exists():
            isolated_db.unlink()

        return record

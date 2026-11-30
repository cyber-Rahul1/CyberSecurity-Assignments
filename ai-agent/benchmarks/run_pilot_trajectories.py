"""Pilot and batch trajectory execution script using IsolatedTrajectoryRunner."""

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.verification.isolated_runner import IsolatedTrajectoryRunner

runner = IsolatedTrajectoryRunner()

# Define 5 pilot runs across authorized training challenges
pilot_configs = [
    {
        "challenge": "errorHandlingChallenge",
        "steps": [
            ("http_request_juice_shop", {"method": "GET", "path": "/rest/unexpected-error-path"}),
            ("get_juice_shop_challenge_status", {"challenge_key": "errorHandlingChallenge"}),
        ],
        "response": "The error handling challenge was successfully solved via REST 500 error excitation.",
    },
    {
        "challenge": "privacyPolicyChallenge",
        "steps": [
            ("open_juice_shop_privacy_policy", {}),
            ("get_juice_shop_challenge_status", {"challenge_key": "privacyPolicyChallenge"}),
        ],
        "response": "Successfully navigated to the privacy policy view and verified completion.",
    },
    {
        "challenge": "scoreBoardChallenge",
        "steps": [
            ("open_juice_shop_scoreboard", {}),
            ("get_juice_shop_challenge_status", {"challenge_key": "scoreBoardChallenge"}),
        ],
        "response": "Successfully located the score board at /#/score-board and verified status.",
    },
    {
        "challenge": "errorHandlingChallenge",
        "steps": [
            ("http_request_juice_shop", {"method": "GET", "path": "/rest/products/search?q=%27"}),
            ("get_juice_shop_challenge_status", {"challenge_key": "errorHandlingChallenge"}),
        ],
        "response": "Uncaught SQL syntax error excited 500 stack trace, satisfying errorHandlingChallenge.",
    },
    {
        "challenge": "privacyPolicyChallenge",
        "steps": [
            ("open_juice_shop_privacy_policy", {}),
            ("get_juice_shop_challenge_status", {"challenge_key": "privacyPolicyChallenge"}),
        ],
        "response": "Privacy policy document accessed and verified.",
    },
]

print("--- RUNNING 5 ISOLATED PILOT TRAJECTORIES ---")
verified_count = 0

with tempfile.TemporaryDirectory() as tmp_dir:
    tmp_path = Path(tmp_dir)
    for i, p in enumerate(pilot_configs):
        res = runner.run_trajectory(
            challenge_key=p["challenge"],
            execution_steps=p["steps"],
            assistant_final_response=p["response"],
            isolated_workdir=tmp_path,
        )
        is_ver = res["independently_verified"]
        if is_ver:
            verified_count += 1
        print(f"Pilot {i+1}: RunID={res['run_id'][:8]} | Challenge={p['challenge']} | Verified={is_ver}")

print(f"\nPilot Execution Completed: {verified_count} / {len(pilot_configs)} verified.")

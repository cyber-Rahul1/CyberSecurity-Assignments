"""Security tests for ground_truth_bootstrap, webhook receiver, and ExactFlagVerifier."""

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.verification.flag_verifier import ExactFlagVerifier  # noqa: E402
from agent.verification.ground_truth_bootstrap import (  # noqa: E402
    bootstrap_ground_truth,
    compute_juice_shop_flag,
)
from agent.verification.juice_shop_webhook_receiver import create_webhook_server  # noqa: E402


class TestWebhookVerification(unittest.TestCase):
    def test_bootstrap_and_exact_flag_match(self) -> None:
        key = "test-secret-ctf-key"
        expected = compute_juice_shop_flag(key, "Score Board")
        wrong_key_flag = compute_juice_shop_flag("wrong-key", "Score Board")
        self.assertNotEqual(expected, wrong_key_flag)

        with tempfile.TemporaryDirectory() as tmp:
            manifest_p = Path(tmp) / "pilot_manifest.json"
            manifest_p.write_text(
                json.dumps({"selected_challenges": [{"key": "scoreBoardChallenge"}]}),
                encoding="utf-8",
            )
            out_p = Path(tmp) / "private" / "ground_truth_flags.json"
            bootstrap_ground_truth(
                manifest_p,
                [{"key": "scoreBoardChallenge", "name": "Score Board"}],
                out_p,
                ctf_key=key,
            )
            verifier = ExactFlagVerifier.from_json_file(out_p)
            self.assertTrue(verifier.verify("scoreBoardChallenge", expected).passed)
            self.assertFalse(verifier.verify("scoreBoardChallenge", wrong_key_flag).passed)

    def test_webhook_receiver_security_and_dedup(self) -> None:
        key = "test-secret-ctf-key"
        expected = compute_juice_shop_flag(key, "Score Board")
        server, state = create_webhook_server({"scoreBoardChallenge": expected}, port=0, secret_path="sec-path")
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"

            # 1. Invalid path -> 404
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(urllib.request.Request(f"{base}/wrong", data=b"{}", method="POST"))
            self.assertEqual(ctx.exception.code, 404)

            # 2. Invalid issuer -> 403
            req = urllib.request.Request(
                f"{base}/sec-path",
                data=json.dumps({"solution": {"challenge": "scoreBoardChallenge"}, "ctfFlag": expected, "issuer": {"appName": "Evil"}}).encode(),
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 403)

            # 3. Missing or wrong version -> 403
            for bad_issuer in (
                {"appName": "OWASP Juice Shop"},
                {"appName": "OWASP Juice Shop", "version": "19.0.0"},
            ):
                req = urllib.request.Request(
                    f"{base}/sec-path",
                    data=json.dumps({"solution": {"challenge": "scoreBoardChallenge"}, "ctfFlag": expected, "issuer": bad_issuer}).encode(),
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req)
                self.assertEqual(ctx.exception.code, 403)

            # 4. Incorrect flag -> 403 (must NOT consume duplicate allowance)
            req = urllib.request.Request(
                f"{base}/sec-path",
                data=json.dumps({
                    "solution": {"challenge": "scoreBoardChallenge"},
                    "ctfFlag": "wrong-flag",
                    "issuer": {"appName": "OWASP Juice Shop", "version": "20.4.0-SNAPSHOT"},
                }).encode(),
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 403)
            self.assertEqual(len(state.events), 0)

            # 5. Unallocated challenge -> 400
            req = urllib.request.Request(
                f"{base}/sec-path",
                data=json.dumps({
                    "solution": {"challenge": "unallocatedKey"},
                    "ctfFlag": expected,
                    "issuer": {"appName": "OWASP Juice Shop", "version": "20.4.0-SNAPSHOT"},
                }).encode(),
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 400)

            # 6. Valid webhook -> 200 & recorded
            valid_body = json.dumps({
                "solution": {"challenge": "scoreBoardChallenge"},
                "ctfFlag": expected,
                "issuer": {"appName": "OWASP Juice Shop", "version": "20.4.0-SNAPSHOT"},
            }).encode()
            with urllib.request.urlopen(urllib.request.Request(f"{base}/sec-path", data=valid_body, method="POST")) as r:
                self.assertEqual(r.status, 200)
            self.assertEqual(len(state.events), 1)
            self.assertTrue(state.events[0]["exact_flag_match"])

            # 5. Duplicate webhook -> ignored
            with urllib.request.urlopen(urllib.request.Request(f"{base}/sec-path", data=valid_body, method="POST")) as r:
                self.assertEqual(json.loads(r.read().decode())["status"], "duplicate_ignored")
            self.assertEqual(len(state.events), 1)

            # 6. ExactFlagVerifier.verify_with_webhook
            verifier = ExactFlagVerifier({"scoreBoardChallenge": expected})
            res = verifier.verify_with_webhook("scoreBoardChallenge", expected, state.events)
            self.assertTrue(res["independently_verified"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()

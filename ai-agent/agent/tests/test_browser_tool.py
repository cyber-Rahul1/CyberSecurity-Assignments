"""Non-mutating unit tests for browser_tool, URL validation, and objective_status."""

import sys
import unittest
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parents[2]
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.messages import AgentMessage  # noqa: E402
from agent.providers.mock_provider import MockProvider  # noqa: E402
from agent.react_agent import ReActAgent  # noqa: E402
from agent.tool_registry import ToolRegistry  # noqa: E402
from agent.tools.browser_tool import validate_local_browser_url  # noqa: E402


class TestBrowserToolAndCompletion(unittest.TestCase):
    def test_strict_url_validation_rejects_bypasses(self) -> None:
        self.assertEqual(
            validate_local_browser_url("http://127.0.0.1:3000/#/score-board"),
            "http://127.0.0.1:3000/#/score-board",
        )
        for bad in (
            "https://127.0.0.1:3000/",
            "http://localhost:3000/",
            "http://127.0.0.1:8080/",
            "//evil.com/",
            "http://user:pass@127.0.0.1:3000/",
            "http://127.0.0.1:3000\\@evil.com",
            "https://demo.owasp-juice.shop/",
        ):
            with self.assertRaises(PermissionError, msg=f"Should reject {bad}"):
                validate_local_browser_url(bad)

    def test_objective_status_incomplete_and_fail_closed(self) -> None:
        provider = MockProvider(responses=[AgentMessage(role="assistant", content="Done")])
        agent = ReActAgent(provider=provider, registry=ToolRegistry())

        res_inc = agent.run("Solve", completion_check=lambda: False)
        self.assertEqual(res_inc.status, "completed")
        self.assertEqual(res_inc.objective_status, "incomplete")

        def _boom() -> bool:
            raise RuntimeError("verifier down")

        provider2 = MockProvider(responses=[AgentMessage(role="assistant", content="Done")])
        res_err = ReActAgent(provider=provider2, registry=ToolRegistry()).run("Solve", completion_check=_boom)
        self.assertEqual(res_err.objective_status, "verification_error")

    def test_chromium_about_blank_and_context_route_blocks_external(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright not installed in environment")

        blocked: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(service_workers="block", accept_downloads=False)

            def _route(route) -> None:
                try:
                    validate_local_browser_url(route.request.url)
                    route.continue_()
                except PermissionError:
                    blocked.append(route.request.url)
                    route.abort()

            ctx.route("**/*", _route)
            page = ctx.new_page()
            page.goto("about:blank")
            for bad_url in ("https://example.com/", "http://127.0.0.1:9999/"):
                with self.assertRaises(Exception):
                    page.goto(bad_url, timeout=3000)
            ctx.close()
            browser.close()

        self.assertIn("https://example.com/", blocked)
        self.assertIn("http://127.0.0.1:9999/", blocked)

    def test_external_redirect_popup_and_pixel_metadata_extraction(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright not installed in environment")
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class _MockHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path == "/redirect-external":
                    self.send_response(302)
                    self.send_header("Location", "https://example.com/evil")
                    self.end_headers()
                elif self.path == "/pixel-page":
                    body = b"<html><body><img src='/1px.png'></body></html>"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif self.path == "/1px.png":
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, format: str, *args) -> None:
                return

        srv = HTTPServer(("127.0.0.1", 0), _MockHandler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        blocked: list[str] = []
        captured: list[dict] = []

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                ctx = browser.new_context(service_workers="block", accept_downloads=False)

                def _route(route) -> None:
                    url = route.request.url
                    if url.startswith(f"http://127.0.0.1:{port}/"):
                        route.continue_()
                    else:
                        blocked.append(url)
                        route.abort()

                ctx.route("**/*", _route)
                page = ctx.new_page()

                def _on_resp(resp) -> None:
                    if resp.url.endswith("/1px.png"):
                        hdrs = resp.request.headers
                        captured.append({
                            "url": resp.url,
                            "referer": hdrs.get("referer"),
                            "sec_fetch_dest": hdrs.get("sec-fetch-dest"),
                            "status": resp.status,
                        })

                page.on("response", _on_resp)
                page.goto(f"http://127.0.0.1:{port}/pixel-page", wait_until="networkidle")

                # Verify service_workers="block" prevents any active controller
                sw_controller = page.evaluate("() => navigator.serviceWorker ? navigator.serviceWorker.controller : null")
                self.assertIsNone(sw_controller)

                ext_responses: list[tuple[str, int]] = []
                page.on("response", lambda r: ext_responses.append((r.url, r.status)) if "example.com" in r.url else None)
                page.goto(f"http://127.0.0.1:{port}/redirect-external", timeout=3000)
                self.assertEqual([s for _, s in ext_responses if 200 <= s < 400], [])

                page.evaluate("window.open('https://example.com/popup')")
                page.wait_for_timeout(300)

                ctx.close()
                browser.close()
        finally:
            srv.shutdown()
            srv.server_close()

        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0]["status"], 200)
        self.assertIn("sec_fetch_dest", captured[0])
        self.assertIn(f"http://127.0.0.1:{port}/pixel-page", captured[0]["referer"])
        self.assertIn("https://example.com/popup", blocked)


if __name__ == "__main__":
    unittest.main()

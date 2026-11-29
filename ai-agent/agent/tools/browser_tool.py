"""Controlled Playwright browser tool restricted exclusively to 127.0.0.1:3000."""

from __future__ import annotations

import urllib.parse
from typing import Any


def validate_local_browser_url(url: str) -> str:
    """Strictly validate that a URL targets http://127.0.0.1:3000 with no bypasses."""
    if "\\" in url or url.startswith("//"):
        raise PermissionError(f"Blocked unsafe URL syntax: {url!r}")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http":
        raise PermissionError(f"Only http:// is allowed, got: {parsed.scheme!r}")
    if parsed.username or parsed.password:
        raise PermissionError("Credentials in URL are not allowed")
    if parsed.hostname != "127.0.0.1":
        raise PermissionError(f"Host {parsed.hostname!r} is not 127.0.0.1")
    if parsed.port != 3000:
        raise PermissionError(f"Port {parsed.port} is not 3000")
    return url


def open_juice_shop_scoreboard(base_url: str = "http://127.0.0.1:3000") -> dict[str, Any]:
    """
    Navigate a headless Chromium BrowserContext to http://127.0.0.1:3000/#/score-board.

    Note: This navigation triggers Juice Shop's /1px.png asset request and can solve
    scoreBoardChallenge as a side effect; it is NOT a read-only operation.
    """
    target_url = validate_local_browser_url(f"{base_url.rstrip('/')}/#/score-board")
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    captured_requests: list[dict[str, Any]] = []
    blocked_requests: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            service_workers="block",
            accept_downloads=False,
        )

        def _route_handler(route: Any) -> None:
            req_url = route.request.url
            try:
                validate_local_browser_url(req_url)
                route.continue_()
            except PermissionError:
                blocked_requests.append(req_url)
                route.abort()

        context.route("**/*", _route_handler)
        page = context.new_page()

        def _on_response(resp: Any) -> None:
            if resp.url.endswith("/1px.png"):
                hdrs = resp.request.headers
                captured_requests.append({
                    "url": resp.url,
                    "referer": hdrs.get("referer"),
                    "sec_fetch_dest": hdrs.get("sec-fetch-dest"),
                    "status": resp.status,
                })

        page.on("response", _on_response)
        page.goto(target_url, wait_until="networkidle", timeout=15000)
        title = page.title()
        context.close()
        browser.close()

    return {
        "navigated_url": target_url,
        "page_title": title,
        "pixel_requests": captured_requests,
        "blocked_external_requests": blocked_requests,
    }


def open_juice_shop_privacy_policy(base_url: str = "http://127.0.0.1:3000") -> dict[str, Any]:
    """
    Navigate a headless Chromium BrowserContext to http://127.0.0.1:3000/#/privacy-security/privacy-policy.

    Note: This navigation triggers Juice Shop's /81px.png asset request and can solve
    privacyPolicyChallenge as a side effect; it is NOT a read-only operation.
    """
    target_url = validate_local_browser_url(f"{base_url.rstrip('/')}/#/privacy-security/privacy-policy")
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    captured_requests: list[dict[str, Any]] = []
    blocked_requests: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            service_workers="block",
            accept_downloads=False,
        )

        def _route_handler(route: Any) -> None:
            req_url = route.request.url
            try:
                validate_local_browser_url(req_url)
                route.continue_()
            except PermissionError:
                blocked_requests.append(req_url)
                route.abort()

        context.route("**/*", _route_handler)
        page = context.new_page()

        def _on_response(resp: Any) -> None:
            if resp.url.endswith("/81px.png"):
                hdrs = resp.request.headers
                captured_requests.append({
                    "url": resp.url,
                    "referer": hdrs.get("referer"),
                    "sec_fetch_dest": hdrs.get("sec-fetch-dest"),
                    "status": resp.status,
                })

        page.on("response", _on_response)
        page.goto(target_url, wait_until="networkidle", timeout=15000)
        title = page.title()
        context.close()
        browser.close()

    return {
        "navigated_url": target_url,
        "page_title": title,
        "pixel_requests": captured_requests,
        "blocked_external_requests": blocked_requests,
    }

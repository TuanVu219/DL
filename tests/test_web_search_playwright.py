"""Playwright E2E test verifying Vietnamese space typing and single clear button in search input."""

from __future__ import annotations

import http.server
import threading
from pathlib import Path

import pytest

WEB_ROOT = Path("web").resolve()
SUBPATH = "/alo-dai"


class _SubpathHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean == SUBPATH:
            clean = SUBPATH + "/"
        if not clean.startswith(SUBPATH + "/"):
            return str(WEB_ROOT / "__FORBIDDEN_ROOT_PATH__")
        rel = clean[len(SUBPATH) + 1 :]
        if not rel or rel.endswith("/"):
            rel = rel + "index.html"
        return str(WEB_ROOT / rel)

    def log_message(self, format: str, *args) -> None:
        pass


def test_search_preserves_spaces_and_narrows_results_playwright() -> None:
    sync_api = pytest.importorskip("playwright.sync_api")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SubpathHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        with sync_api.sync_playwright() as p:
            browser = None
            for ch in ("msedge", "chrome"):
                try:
                    browser = p.chromium.launch(channel=ch, headless=True)
                    break
                except Exception:
                    continue
            if browser is None:
                pytest.skip("No Chromium/Edge channel available for Playwright")

            page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.locator("#home-search-input").click()
            page.wait_for_selector("#search-input")

            # Verify <input> DOM node is NOT replaced while typing spaces
            page.evaluate("() => { window.__origSearchInput = document.getElementById('search-input'); }")

            # 1. Type "xe máy" character by character (with space)
            page.keyboard.type("xe máy", delay=25)
            page.wait_for_timeout(150)
            val1 = page.locator("#search-input").input_value()
            same_node = page.evaluate("() => window.__origSearchInput === document.getElementById('search-input')")
            cnt1 = page.locator("#search-results .phrase-card").count()
            assert val1 == "xe máy", f"Expected 'xe máy', got {val1!r}"
            assert same_node is True, "Search <input> was re-rendered while typing!"
            assert 1 <= cnt1 <= 15, f"Expected narrowed results for 'xe máy', got {cnt1}"

            # 2. Clear via our single X button, then type "hết pin"
            page.locator("#btn-clear-search").click()
            assert page.locator("#search-input").input_value() == ""
            page.keyboard.type("hết pin", delay=25)
            page.wait_for_timeout(150)
            val2 = page.locator("#search-input").input_value()
            cnt2 = page.locator("#search-results .phrase-card").count()
            assert val2 == "hết pin", f"Expected 'hết pin', got {val2!r}"
            assert 1 <= cnt2 <= 10, f"Expected narrowed results for 'hết pin', got {cnt2}"

            # 3. Trailing space must NOT be stripped from input.value
            page.keyboard.type(" ", delay=20)
            assert page.locator("#search-input").input_value() == "hết pin "

            assert not errors, f"Console/page errors: {errors}"
            browser.close()
    finally:
        server.shutdown()

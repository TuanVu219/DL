"""Playwright E2E tests for History API back navigation and iOS Standalone left-edge swipe."""

from __future__ import annotations

import http.server
import json
import threading
from pathlib import Path

import pytest

WEB_ROOT = Path("web").resolve()
SUBPATH = "/DL"

MOCK_WEATHER = {
    "latitude": 25.0261,
    "longitude": 121.5275,
    "timezone": "Asia/Taipei",
    "current": {"temperature_2m": 22.0, "weather_code": 0, "is_day": 1},
    "daily": {
        "time": ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"],
        "weather_code": [0, 1, 2, 3, 51, 61, 45],
        "temperature_2m_max": [26, 27, 25, 24, 22, 21, 23],
        "temperature_2m_min": [19, 20, 18, 18, 17, 16, 17],
        "precipitation_probability_max": [10, 10, 20, 30, 50, 70, 20],
    },
}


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


def _launch_browser(p):
    for ch in ("msedge", "chrome"):
        try:
            return p.chromium.launch(channel=ch, headless=True)
        except Exception:
            continue
    return None


def test_history_api_back_and_ios_standalone_edge_swipe_playwright() -> None:
    sync_api = pytest.importorskip("playwright.sync_api")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SubpathHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        with sync_api.sync_playwright() as p:
            browser = _launch_browser(p)
            if browser is None:
                pytest.skip("No Chromium/Edge channel available for Playwright")

            # --- 1 & 2. History API flow (Android/Desktop/Safari) + UI Back button stack sync ---
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = ctx.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            base_url = f"http://127.0.0.1:{port}{SUBPATH}/?review=1"
            page.goto(base_url, wait_until="networkidle")
            page.wait_for_selector("#btn-open-weather .weather-temp-now")

            # Home -> Category (sinh-vien) -> Detail -> Show modal
            page.locator("[data-open-cat='sinh-vien']").click()
            page.wait_for_selector(".phrase-card-body")
            page.locator(".phrase-card-body").first.click()
            page.wait_for_selector("#detail-sticky-bar:not(.hidden)")
            page.locator("#btn-sticky-show").click()
            page.wait_for_selector("#show-modal:not(.hidden)")

            # URL pathname & ?review=1 must never be altered
            assert page.url == base_url

            # 1st go_back -> closes Show modal, stays on Detail
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#show-modal.hidden").count() == 1
            assert page.locator("#detail-sticky-bar:not(.hidden)").count() == 1

            # 2nd go_back -> returns to sinh-vien Category list
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#detail-sticky-bar.hidden").count() == 1
            assert page.locator(".phrase-card-body").count() > 0

            # 3rd go_back -> returns to Home without leaving page
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator(".cat-card").count() == 8
            assert page.url == base_url

            # Open Weather 7-day modal -> go_back closes it cleanly
            page.locator("#btn-open-weather").click()
            page.wait_for_selector("#weather-modal:not(.hidden)")
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#weather-modal.hidden").count() == 1
            assert page.locator(".cat-card").count() == 8

            # Flow 2: Enter 2 levels -> click UI Back button (<-) -> then go_back goes straight to Home!
            page.locator("[data-open-cat='cua-hang-tien-loi']").click()
            page.wait_for_selector(".phrase-card-body")
            page.locator(".phrase-card-body").first.click()
            page.wait_for_selector("#detail-sticky-bar:not(.hidden)")

            page.locator("#btn-back").click()
            page.wait_for_timeout(150)
            assert page.locator("#detail-sticky-bar.hidden").count() == 1
            assert page.locator(".phrase-card-body").count() > 0

            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator(".cat-card").count() == 8
            assert not errors, f"History API flow errors: {errors}"
            ctx.close()

            # --- 3. iOS Standalone Left-Edge Swipe flow ---
            ios_ctx = browser.new_context(
                viewport={"width": 390, "height": 844},
                device_scale_factor=2,
                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148",
                has_touch=True,
            )
            ios_page = ios_ctx.new_page()
            ios_page.add_init_script("Object.defineProperty(window.navigator, 'standalone', { get: () => true });")
            ios_errors: list[str] = []
            ios_page.on("pageerror", lambda e: ios_errors.append(str(e)))
            ios_page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            ios_page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            ios_page.locator("[data-open-cat='kham-benh']").click()
            ios_page.wait_for_selector(".phrase-card-body")
            ios_page.locator(".phrase-card-body").first.click()
            ios_page.wait_for_selector("#detail-sticky-bar:not(.hidden)")

            def dispatch_swipe(selector: str | None, x1: int, x2: int, y: int = 320) -> None:
                ios_page.evaluate(
                    """({ selector, x1, x2, y }) => {
                        const target = selector ? document.querySelector(selector) : document.body;
                        const makeTouch = (x) => new Touch({
                            identifier: 1, target, clientX: x, clientY: y, pageX: x, pageY: y
                        });
                        const t1 = makeTouch(x1);
                        target.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, cancelable: true, touches: [t1], changedTouches: [t1] }));
                        const t2 = makeTouch(x2);
                        target.dispatchEvent(new TouchEvent('touchmove', { bubbles: true, cancelable: true, touches: [t2], changedTouches: [t2] }));
                        target.dispatchEvent(new TouchEvent('touchend', { bubbles: true, cancelable: true, touches: [], changedTouches: [t2] }));
                    }""",
                    {"selector": selector, "x1": x1, "x2": x2, "y": y},
                )

            # Mid-screen swipe (x=150 -> x=240) must NOT trigger back
            dispatch_swipe(None, 150, 240)
            ios_page.wait_for_timeout(150)
            assert ios_page.locator("#detail-sticky-bar:not(.hidden)").count() == 1

            # Left-edge swipe (x=10 -> x=95) MUST navigate back to Category
            dispatch_swipe(None, 10, 95)
            ios_page.wait_for_timeout(200)
            assert ios_page.locator("#detail-sticky-bar.hidden").count() == 1
            assert ios_page.locator(".chip-row").count() == 1

            # Left-edge swipe starting inside horizontal .chip-row must NOT navigate back
            dispatch_swipe(".chip-row", 10, 95)
            ios_page.wait_for_timeout(150)
            assert ios_page.locator(".chip-row").count() == 1

            # Left-edge swipe on Category body MUST navigate back to Home
            dispatch_swipe(None, 10, 95)
            ios_page.wait_for_timeout(200)
            assert ios_page.locator(".cat-card").count() == 8
            assert not ios_errors, f"iOS swipe flow errors: {ios_errors}"

            ios_ctx.close()
            browser.close()
    finally:
        server.shutdown()

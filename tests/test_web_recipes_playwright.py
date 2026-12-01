"""Playwright E2E test for Bếp Việt ở Đài (390px): list, filter/search, checklist, Đưa xem modal, History go_back."""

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
    "current": {"temperature_2m": 23.0, "weather_code": 1, "is_day": 1},
    "daily": {
        "time": ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"],
        "weather_code": [1, 0, 2, 3, 51, 61, 45],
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


def test_bep_viet_recipes_flow_and_history_back_playwright() -> None:
    sync_api = pytest.importorskip("playwright.sync_api")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SubpathHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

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

            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = ctx.new_page()
            errors: list[str] = []
            failed_404: list[tuple[int, str]] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: failed_404.append((r.status, r.url)) if r.status >= 400 else None)
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector(".cat-card")

            # 0. Verify 5 bottom tabs, no old #btn-open-bep-viet banner on Home, and Search opens from Home box
            tab_labels = page.locator("#bottom-nav .tab-btn span").all_inner_texts()
            assert tab_labels == ["Trang chủ", "Dịch", "Bếp Việt", "Khẩn cấp", "Cài đặt"], f"Unexpected tabs: {tab_labels}"
            assert page.locator("#btn-open-bep-viet").count() == 0
            page.locator("#home-search-input").click()
            page.wait_for_selector("#search-input")
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator(".cat-card").count() == 8

            # 1. Click "Bếp Việt" tab in bottom bar
            page.locator("#bottom-nav [data-tab='recipes']").click()
            page.wait_for_selector(".recipe-card")
            assert page.locator(".recipes-header-block h1").inner_text().strip() == "Bếp Việt"
            assert page.locator(".recipe-card").count() == 30

            # 2. Filter "Nồi cơm điện" -> narrowed; toggle off -> back to 30
            page.locator("#btn-filter-rice-cooker").click()
            rice_count = page.locator(".recipe-card").count()
            assert 1 <= rice_count < 15
            page.locator("#btn-filter-rice-cooker").click()
            assert page.locator(".recipe-card").count() == 30

            # 3. Search "trứng" (with diacritics/no input re-render)
            page.locator("#recipe-search-input").click()
            page.keyboard.type("trứng", delay=20)
            page.wait_for_timeout(150)
            assert page.locator("#recipe-search-input").input_value() == "trứng"
            egg_count = page.locator(".recipe-card").count()
            assert 1 <= egg_count < 15

            # 4. Open first recipe detail
            page.locator(".recipe-card").first.click()
            page.wait_for_selector("#ingredient-list .ingredient-row")
            hero_ok = page.evaluate("() => { const img = document.querySelector('.recipe-hero-img'); return img && img.complete && img.naturalWidth > 0; }")
            assert hero_ok, "Recipe hero image failed to load"
            assert page.locator(".ing-zh").count() >= 4

            # 5. Tick 1 ingredient -> verify .is-checked class
            page.locator("[data-toggle-ing='0']").click()
            assert page.locator("[data-ing-row='0'].is-checked").count() == 1

            # 6. Click "Đưa xem" on an ingredient -> fullscreen Hanzi modal opens
            page.locator("[data-show-ing='0']").click()
            page.wait_for_selector("#show-modal:not(.hidden)")
            assert len(page.locator("#show-modal-zh").inner_text().strip()) >= 1

            # 7. Step back via History API all the way to Home
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#show-modal.hidden").count() == 1
            assert page.locator("#ingredient-list").count() == 1

            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#recipe-search-input").count() == 1

            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator(".cat-card").count() == 8
            assert page.locator("#bottom-nav [data-tab='home'].active").count() == 1

            assert not failed_404, f"HTTP >=400 errors: {failed_404}"
            assert not errors, f"Console/page errors: {errors}"
            browser.close()
    finally:
        server.shutdown()

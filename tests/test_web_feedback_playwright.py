"""Playwright E2E tests for dedicated Góp ý tab, Header Settings gear button, Google Apps Script POST, cooldown & contextual triggers."""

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
    "current": {"temperature_2m": 24.0, "weather_code": 1, "is_day": 1},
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


@pytest.mark.parametrize("width,height", [(360, 800), (390, 844)])
def test_header_settings_gear_and_five_tabs_layout_playwright(width: int, height: int) -> None:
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

            ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
            page = ctx.new_page()
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector("#btn-header-settings")

            # Verify 5 bottom tabs (Trang chủ | Dịch | Bếp Việt | Khẩn cấp | Góp ý) on 1 row, no clipped labels
            boxes = page.evaluate("""() => Array.from(document.querySelectorAll('#bottom-nav .tab-btn')).map(el => {
                const r = el.getBoundingClientRect();
                const sp = el.querySelector('span').getBoundingClientRect();
                return { tab: el.getAttribute('data-tab'), text: el.querySelector('span').innerText.trim(), y: r.y, right: r.right, labelBottom: sp.bottom };
            })""")
            assert [b["text"] for b in boxes] == ["Trang chủ", "Dịch", "Bếp Việt", "Khẩn cấp", "Góp ý"]
            y0 = boxes[0]["y"]
            for b in boxes:
                assert abs(b["y"] - y0) <= 1.0, f"Tab wrapped at {width}x{height}: {boxes}"
                assert b["right"] <= width + 1.0, f"Tab overflowed at {width}x{height}: {boxes}"
                assert b["labelBottom"] <= height, f"Tab label clipped at {width}x{height}: {boxes}"

            # Verify header gear button fits inside viewport without overlapping brand title, and opens Settings modal
            hdr = page.evaluate("""() => {
                const gear = document.getElementById('btn-header-settings').getBoundingClientRect();
                const brand = document.querySelector('.brand-title').getBoundingClientRect();
                const calls = document.querySelector('.header-call-group').getBoundingClientRect();
                return { gearRight: gear.right, brandRight: brand.right, callsLeft: calls.left };
            }""")
            assert hdr["gearRight"] <= width + 1.0, f"Gear button overflowed {width}: {hdr}"
            assert hdr["brandRight"] <= hdr["callsLeft"] + 1.0, f"Header brand overlapped calls at {width}: {hdr}"

            page.locator("#btn-header-settings").click()
            page.wait_for_selector("#settings-modal:not(.hidden)")
            assert page.locator("#btn-settings-feedback").count() == 0
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#settings-modal.hidden").count() == 1

            browser.close()
    finally:
        server.shutdown()


def test_feedback_tab_submit_cooldown_and_contextual_clear_playwright() -> None:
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
            captured_posts: list[dict] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            def _handle_feedback_post(route):
                req = route.request
                ct = req.headers.get("content-type", "")
                raw_body = req.post_data or ""
                captured_posts.append({"content_type": ct, "body": json.loads(raw_body)})
                route.fulfill(status=200, content_type="application/json", body='{"ok":true}')

            page.route("https://script.google.com/macros/s/**", _handle_feedback_post)

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector("#bottom-nav [data-tab='feedback']")

            # 1. Open Góp ý tab directly -> verify 5 chips (incl. "Khác") -> pick chip -> fill -> submit
            page.locator("#bottom-nav [data-tab='feedback']").click()
            page.wait_for_selector("#fb-message")
            assert page.locator("#bottom-nav [data-tab='feedback'].active").count() == 1
            assert page.locator("#fb-context-box").count() == 0
            assert page.locator("[data-fb-type]").count() == 5
            assert page.locator("[data-fb-type='Khác']").count() == 1

            page.locator("[data-fb-type='Đề xuất câu mới']").click()
            page.locator("#fb-message").fill("Thêm câu hỏi đường ra chợ đêm Sĩ Lâm nhé!")
            page.locator("#fb-contact").fill("@testuser")
            page.locator("#btn-fb-submit").click()
            page.wait_for_selector(".fb-thankyou-card")

            assert len(captured_posts) == 1
            post = captured_posts[0]
            assert "text/plain" in post["content_type"].lower()
            body = post["body"]
            assert body["type"] == "Đề xuất câu mới"
            assert body["contextLabel"] == "Góp ý chung"
            assert body["originalContent"] == ""
            assert body["message"] == "Thêm câu hỏi đường ra chợ đêm Sĩ Lâm nhé!"
            assert body["contact"] == "@testuser"
            assert body["appVersion"] == "alodai-pwa-v29"

            # 2. Click "Gửi góp ý khác" -> try submitting immediately -> 30s cooldown triggers
            page.locator("#btn-fb-another").click()
            page.wait_for_selector("#fb-message")
            page.locator("#fb-message").fill("Thử gửi lại ngay trong vòng 30 giây")
            page.locator("#btn-fb-submit").click()
            page.wait_for_selector("#fb-status:not(.hidden)")
            assert "đợi chút xíu" in page.locator("#fb-status").inner_text()
            assert len(captured_posts) == 1

            # 3. Navigate to Phrase Detail -> click "Báo sai / Góp ý câu này" -> navigates to Góp ý tab with context box -> clear × -> go_back returns to Phrase Detail
            page.locator("#bottom-nav [data-tab='home']").click()
            page.wait_for_selector("[data-open-cat='an-uong']")
            page.locator("[data-open-cat='an-uong']").click()
            page.wait_for_selector(".phrase-card-body")
            page.locator(".phrase-card-body").first.click()
            page.wait_for_selector("#btn-phrase-report")
            page.locator("#btn-phrase-report").click()
            page.wait_for_selector("#fb-context-box")

            assert "Ăn uống" in page.locator("#fb-context-box").inner_text()
            assert page.locator("[data-fb-type='Sửa từ / phát âm'].active").count() == 1

            # Clear context via × button
            page.locator("#btn-fb-clear-ctx").click()
            page.wait_for_timeout(100)
            assert page.locator("#fb-context-box").count() == 0

            # go_back returns cleanly to Phrase Detail
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#btn-phrase-report").count() == 1
            assert not errors, f"Console/page errors: {errors}"

            browser.close()
    finally:
        server.shutdown()

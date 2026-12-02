"""Playwright E2E tests for Alo Đài Feedback & Correction modal (Google Apps Script POST + cooldown + contextual triggers)."""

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


def test_feedback_modal_submit_cooldown_and_contextual_triggers_playwright() -> None:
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
            page.wait_for_selector("#bottom-nav [data-tab='settings']")

            # 1. Open Settings -> click "Góp ý & Đề xuất thêm" -> pick chip -> fill -> submit
            page.locator("#bottom-nav [data-tab='settings']").click()
            page.wait_for_selector("#btn-settings-feedback")
            page.locator("#btn-settings-feedback").click()
            page.wait_for_selector("#feedback-modal:not(.hidden)")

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
            assert body["appVersion"] == "alodai-pwa-v23"

            # Close thank-you modal via "Xong"
            page.locator("#btn-fb-done").click()
            page.wait_for_timeout(150)

            # 2. Try submitting again immediately -> 30s anti-spam cooldown message
            page.locator("#btn-settings-feedback").click()
            page.wait_for_selector("#fb-message")
            page.locator("#fb-message").fill("Thử gửi lại ngay trong vòng 30 giây")
            page.locator("#btn-fb-submit").click()
            page.wait_for_selector("#fb-status:not(.hidden)")
            assert "đợi chút xíu" in page.locator("#fb-status").inner_text()
            assert len(captured_posts) == 1  # Blocked locally before hitting network

            # Close feedback + settings modals back to Home
            page.go_back()
            page.wait_for_timeout(100)
            page.go_back()
            page.wait_for_timeout(150)

            # 3. Open Phrase Detail -> click "Báo sai / Góp ý câu này" -> verify context box + pre-selected chip + go_back
            page.locator("[data-open-cat='an-uong']").click()
            page.wait_for_selector(".phrase-card-body")
            page.locator(".phrase-card-body").first.click()
            page.wait_for_selector("#btn-phrase-report")
            page.locator("#btn-phrase-report").click()
            page.wait_for_selector("#fb-context-box")

            ctx_text = page.locator("#fb-context-box").inner_text()
            assert "Ăn uống" in ctx_text
            assert page.locator("[data-fb-type='Sửa từ / phát âm'].active").count() == 1

            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#feedback-modal.hidden").count() == 1

            # 4. Open Bếp Việt recipe detail -> click "Báo sai / Góp ý món này" -> verify context box + go_back
            page.locator("#bottom-nav [data-tab='recipes']").click()
            page.wait_for_selector(".recipe-card")
            page.locator(".recipe-card").first.click()
            page.wait_for_selector("#btn-recipe-feedback")
            page.locator("#btn-recipe-feedback").click()
            page.wait_for_selector("#fb-context-box")
            assert "Bếp Việt —" in page.locator("#fb-context-box").inner_text()
            assert page.locator("[data-fb-type='Sửa từ / phát âm'].active").count() == 1

            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#feedback-modal.hidden").count() == 1
            assert not errors, f"Console/page errors: {errors}"

            browser.close()
    finally:
        server.shutdown()

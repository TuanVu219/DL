"""Playwright E2E tests for 2-layer Vietnamese <-> Taiwan Traditional Chinese Translator."""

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


def test_translate_two_layer_fallback_taiwan_norm_and_history_playwright() -> None:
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
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "console",
                lambda m: errors.append(m.text)
                if m.type == "error" and "502" not in m.text and "Failed to load resource" not in m.text
                else None,
            )

            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            worker_mode = {"mode": "ok_vi_zh"}

            def _handle_worker(route):
                if worker_mode["mode"] == "ok_vi_zh":
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps(
                            {
                                "translated": "微糖微冰，外帶，謝謝。",
                                "pinyin": "wéi táng wéi bīng, wài dài, xiè xie.",
                                "docBoi": "uây tháng uây ping, oai tai, xiê xiệ.",
                                "note": "Ở Đài Loan gọi trà sữa hay nói 微糖 (ít đường) và 微冰 (ít đá).",
                            },
                            ensure_ascii=False,
                        ),
                    )
                elif worker_mode["mode"] == "ok_zh_vi":
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps(
                            {
                                "translated": "Ít đường ít đá, mang về, cảm ơn.",
                                "pinyin": "wéi táng wéi bīng, wài dài, xiè xie.",
                                "docBoi": "",
                                "note": "",
                            },
                            ensure_ascii=False,
                        ),
                    )
                else:
                    route.fulfill(status=502, content_type="application/json", body='{"error":"upstream"}')

            page.route("https://alodai-translate.supersaza219.workers.dev*", _handle_worker)
            page.route(
                "https://translate.googleapis.com/translate_a/single*",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        [
                            [
                                ["我想坐公交車去買土豆。", "Tôi muốn đi xe buýt mua khoai tây.", None, None, 10],
                                [None, None, "Wǒ xiǎng zuò gōngjiāochē qù mǎi tǔdòu."],
                            ]
                        ],
                        ensure_ascii=False,
                    ),
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector("#bottom-nav [data-tab='translate']")

            # 1. Open Dịch tab -> verify empty welcome card -> translate via Layer 1
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector(".translate-empty-card")
            page.locator("#translate-input").fill("Ít đường, ít đá, mang về")
            page.locator("#btn-translate-go").click()
            page.wait_for_selector(".translate-result-card")

            result_txt = page.locator(".translate-result-card").inner_text()
            assert "微糖微冰，外帶，謝謝。" in result_txt
            assert "wéi táng wéi bīng" in result_txt
            assert "uây tháng uây ping" in result_txt
            assert "Chuẩn Đài" in result_txt

            # Open "Đưa cho họ xem" modal -> verify Hanzi -> page.go_back() closes modal cleanly
            page.locator("#btn-translate-show").click()
            page.wait_for_selector("#show-modal:not(.hidden)")
            assert "微糖微冰，外帶，謝謝。" in page.locator("#show-modal-zh").inner_text()
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#show-modal.hidden").count() == 1
            assert page.locator(".translate-result-card").count() == 1

            # 2. Simulate Layer 1 502 error -> fallback to Layer 2 Google gtx + Taiwan term normalization
            worker_mode["mode"] = "fail_502"
            page.locator("#translate-input").fill("Tôi muốn đi xe buýt mua khoai tây")
            page.locator("#btn-translate-go").click()
            page.wait_for_timeout(300)

            fb_txt = page.locator(".translate-result-card").inner_text()
            assert "Dịch nhanh" in fb_txt
            assert "公車" in fb_txt and "馬鈴薯" in fb_txt
            assert "公交車" not in fb_txt and "土豆" not in fb_txt

            # 3. Swap direction Việt <-> Đài and translate zh -> vi
            worker_mode["mode"] = "ok_zh_vi"
            page.locator("#btn-translate-swap").click()
            page.wait_for_timeout(100)
            assert page.locator("#translate-lang-left").inner_text().strip() == "Trung Đài Loan"
            assert page.locator("#translate-lang-right").inner_text().strip() == "Tiếng Việt"
            page.locator("#translate-input").fill("微糖微冰，外帶，謝謝。")
            page.locator("#btn-translate-go").click()
            page.wait_for_timeout(300)
            assert "Ít đường ít đá, mang về, cảm ơn." in page.locator(".translate-result-card").inner_text()

            # 4. Reload page -> navigate to Dịch -> verify history persists in localStorage
            page.reload(wait_until="networkidle")
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector(".translate-history-item")
            assert page.locator(".translate-history-item").count() >= 2

            assert not errors, f"Console/page errors: {errors}"
            browser.close()
    finally:
        server.shutdown()


@pytest.mark.parametrize("width,height", [(360, 800), (390, 844)])
def test_bottom_nav_five_tabs_single_row_and_home_back_hidden_playwright(width: int, height: int) -> None:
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
            page.wait_for_selector("#bottom-nav .tab-btn")

            # Back arrow in header must be hidden on Home
            assert page.locator("#btn-back.hidden").count() == 1

            # All 5 tabs must share the exact same y coordinate (single horizontal row, no wrapping)
            boxes = page.evaluate("""() => Array.from(document.querySelectorAll('#bottom-nav .tab-btn')).map(el => {
                const r = el.getBoundingClientRect();
                return { tab: el.getAttribute('data-tab'), x: r.x, y: r.y, right: r.right, h: r.height };
            })""")
            assert len(boxes) == 5, f"Expected 5 tabs, got {len(boxes)}"
            y0 = boxes[0]["y"]
            for b in boxes:
                assert abs(b["y"] - y0) <= 1.0, f"Tab {b['tab']} wrapped to another row at {width}x{height}: {boxes}"
                assert b["right"] <= width + 1.0, f"Tab {b['tab']} overflowed viewport {width}: {boxes}"

            # Clicking Dịch tab opens Translate screen cleanly
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector("#translate-input")
            assert page.locator(".translate-head h1").inner_text().strip() == "Dịch Việt ↔ Đài"

            browser.close()
    finally:
        server.shutdown()

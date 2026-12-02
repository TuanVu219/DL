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

            page.route("https://dl-gold-beta.vercel.app/api/translate*", _handle_worker)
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
            assert page.locator("#translate-lang-left").inner_text().strip() == "Trung Đài"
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
            page.add_init_script("""(() => {
                window.SpeechRecognition = class MockRec {
                    start() {}
                    stop() { if (this.onend) this.onend(); }
                };
            })();""")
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

            # All 5 tabs must share the exact same y coordinate (single horizontal row) and labels fully inside viewport
            boxes = page.evaluate("""() => Array.from(document.querySelectorAll('#bottom-nav .tab-btn')).map(el => {
                const r = el.getBoundingClientRect();
                const sp = el.querySelector('span').getBoundingClientRect();
                return { tab: el.getAttribute('data-tab'), x: r.x, y: r.y, right: r.right, h: r.height, labelBottom: sp.bottom };
            })""")
            assert len(boxes) == 5, f"Expected 5 tabs, got {len(boxes)}"
            y0 = boxes[0]["y"]
            for b in boxes:
                assert abs(b["y"] - y0) <= 1.0, f"Tab {b['tab']} wrapped to another row at {width}x{height}: {boxes}"
                assert b["right"] <= width + 1.0, f"Tab {b['tab']} overflowed viewport {width}: {boxes}"
                assert b["labelBottom"] <= height, f"Tab {b['tab']} label clipped below viewport {height}: {boxes}"

            # Clicking Dịch tab -> fill text (shows X button) AND turn on Mic (shows listening bar) -> "Dịch ngay" stays inside card
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector("#translate-input")
            assert page.locator(".translate-head h1").inner_text().strip() == "Dịch Việt · Đài · Anh"
            page.locator("#translate-input").fill("Cho 1 trà sữa ít đường ít đá")
            page.locator("#btn-translate-mic").click()
            page.wait_for_selector("#translate-mic-status:not(.hidden)")
            fit = page.evaluate("""() => {
                const card = document.getElementById('translate-input-card').getBoundingClientRect();
                const btn = document.getElementById('btn-translate-go').getBoundingClientRect();
                return { cardRight: card.right, btnRight: btn.right, cardLeft: card.left, btnLeft: btn.left };
            }""")
            assert fit["btnRight"] <= fit["cardRight"] + 0.5, f"Dịch ngay overflowed input card at {width}x{height}: {fit}"

            browser.close()
    finally:
        server.shutdown()


def test_mic_listening_ui_and_slower_tts_rates_playwright() -> None:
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
            page.add_init_script("""(() => {
                window.__spoken = [];
                window.__lastRec = null;
                window.SpeechRecognition = class MockSpeechRecognition {
                    constructor() {
                        this.lang = '';
                        this.interimResults = false;
                        this.maxAlternatives = 1;
                        window.__lastRec = this;
                    }
                    start() {}
                    stop() { if (this.onend) this.onend(); }
                };
                if (window.speechSynthesis) {
                    window.speechSynthesis.cancel = () => {};
                    window.speechSynthesis.getVoices = () => [];
                    window.speechSynthesis.speak = (u) => {
                        window.__spoken.push({ text: u.text, lang: u.lang, rate: u.rate });
                    };
                }
            })();""")
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )
            page.route(
                "https://dl-gold-beta.vercel.app/api/translate*",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        {
                            "translated": "謝謝" if "vi-zh" in (route.request.post_data or "") else "Cảm ơn",
                            "pinyin": "xiè xie",
                            "docBoi": "xiê xiệ",
                            "note": "",
                        },
                        ensure_ascii=False,
                    ),
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")

            # 1. Check phrasebook speakZhTW rate == 0.80
            page.locator("[data-open-cat='an-uong']").click()
            page.wait_for_selector("[data-quick-speak]")
            page.locator("[data-quick-speak]").first.click()
            spoken = page.evaluate("() => window.__spoken")
            assert len(spoken) == 1 and spoken[0]["lang"] == "zh-TW" and spoken[0]["rate"] == pytest.approx(0.80, abs=0.01)

            # 2. Open Dịch -> click Mic -> verify listening animations, "Đang nghe..." badge, interimResults
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector("#btn-translate-mic")
            page.locator("#btn-translate-mic").click()

            assert page.locator("#btn-translate-mic.is-listening").count() == 1
            assert page.locator("#translate-input-card.is-listening").count() == 1
            assert page.locator("#translate-mic-status:not(.hidden)").count() == 1
            assert "Đang nghe" in page.locator("#translate-mic-status").inner_text()
            assert page.locator("#translate-input").get_attribute("placeholder") == "Đang nghe, bạn cứ nói đi nha..."
            assert page.evaluate("() => window.__lastRec && window.__lastRec.interimResults === true") is True

            # Simulate interim speech result -> live update in textarea -> stop mic cleans up animations
            page.evaluate("""() => {
                window.__lastRec.onresult({
                    results: [{ 0: { transcript: 'Cảm ơn nhiều' }, isFinal: false }]
                });
            }""")
            assert page.locator("#translate-input").input_value() == "Cảm ơn nhiều"
            page.locator("#btn-translate-mic").click()
            assert page.locator("#btn-translate-mic.is-listening").count() == 0
            assert page.locator("#translate-mic-status.hidden").count() == 1

            # 3. Check Translate zh-TW rate == 0.80 and vi-VN rate == 0.88
            page.locator("#btn-translate-go").click()
            page.wait_for_selector("#btn-translate-speak")
            page.locator("#btn-translate-speak").click()

            page.locator("#btn-translate-swap").click()
            page.locator("#translate-input").fill("謝謝")
            page.locator("#btn-translate-go").click()
            page.wait_for_timeout(200)
            page.locator("#btn-translate-speak").click()

            spoken_all = page.evaluate("() => window.__spoken")
            zh_rates = [s["rate"] for s in spoken_all if s["lang"] == "zh-TW"]
            vi_rates = [s["rate"] for s in spoken_all if s["lang"] == "vi-VN"]
            assert zh_rates and all(r <= 0.85 and abs(r - 0.80) < 0.01 for r in zh_rates), f"Bad zh-TW rates: {zh_rates}"
            assert vi_rates and all(r <= 0.90 and abs(r - 0.88) < 0.01 for r in vi_rates), f"Bad vi-VN rates: {vi_rates}"

            browser.close()
    finally:
        server.shutdown()


def test_translate_three_languages_picker_ipa_and_en_zh_fallback_playwright() -> None:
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
            page.add_init_script("""(() => {
                window.__spoken = [];
                if (window.speechSynthesis) {
                    window.speechSynthesis.cancel = () => {};
                    window.speechSynthesis.getVoices = () => [];
                    window.speechSynthesis.speak = (u) => {
                        window.__spoken.push({ text: u.text, lang: u.lang, rate: u.rate });
                    };
                }
            })();""")
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            mode = {"fail_worker": False}

            def _handle_worker(route):
                if mode["fail_worker"]:
                    route.fulfill(status=502, content_type="application/json", body='{"error":"upstream"}')
                    return
                req_json = json.loads(route.request.post_data or "{}")
                src = req_json.get("sourceLang")
                tgt = req_json.get("targetLang")
                if src == "vi" and tgt == "en":
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps(
                            {
                                "translated": "Excuse me, is there an MRT station nearby?",
                                "ipa": "/ɪkˈskjuːz miː, ɪz ðeər ən ˌem.ɑːrˈtiː ˈsteɪ.ʃən ˌnɪrˈbaɪ/",
                                "pinyin": "",
                                "docBoi": "",
                                "note": "Ở Đài Loan người dân hay gọi tàu điện ngầm là MRT (捷運).",
                            },
                            ensure_ascii=False,
                        ),
                    )
                elif src == "en" and tgt == "zh":
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps(
                            {
                                "translated": "我想搭公車去買馬鈴薯和冬粉。",
                                "pinyin": "Wǒ xiǎng dā gōngchē qù mǎi mǎlíngshǔ hé dōngfěn.",
                                "ipa": "",
                                "docBoi": "ủa xẻng ta cung chơ truy mải má lính sủ hớ tung phẩn.",
                                "note": "Ở Đài Loan gọi khoai tây là 馬鈴薯, miến là 冬粉.",
                            },
                            ensure_ascii=False,
                        ),
                    )
                else:
                    route.fulfill(status=200, content_type="application/json", body='{"translated":"OK"}')

            page.route("https://dl-gold-beta.vercel.app/api/translate*", _handle_worker)
            page.route(
                "https://translate.googleapis.com/translate_a/single*",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        [
                            [
                                ["我想坐公交車去買土豆和粉絲。", "I want to take a bus to buy potatoes and glass noodles", None, None, 10],
                                [None, None, "Wǒ xiǎng zuò gōngjiāochē qù mǎi tǔdòu hé fěnsī."],
                            ]
                        ],
                        ensure_ascii=False,
                    ),
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector("#btn-lang-src")

            # 1. Auto-swap check: currently vi -> zh; pick zh on left -> auto-swaps to zh -> vi
            page.locator("#btn-lang-src").click()
            page.wait_for_selector("#translate-lang-picker:not(.hidden)")
            page.locator("[data-pick-lang='zh']").click()
            assert page.locator("#translate-lang-left").inner_text().strip() == "Trung Đài"
            assert page.locator("#translate-lang-right").inner_text().strip() == "Tiếng Việt"

            # 2. Pick vi -> en -> translate -> verify "Dịch AI", IPA, history "Việt → Anh", and TTS en-US <= 0.90
            page.locator("#btn-lang-src").click()
            page.locator("[data-pick-lang='vi']").click()  # auto-swaps to vi -> zh
            page.locator("#btn-lang-tgt").click()
            page.locator("[data-pick-lang='en']").click()
            assert page.locator("#translate-lang-left").inner_text().strip() == "Tiếng Việt"
            assert page.locator("#translate-lang-right").inner_text().strip() == "Tiếng Anh"

            page.locator("#translate-input").fill("Cho mình hỏi gần đây có trạm tàu điện ngầm không?")
            page.locator("#btn-translate-go").click()
            page.wait_for_selector(".translate-result-ipa")
            res_vi_en = page.locator(".translate-result-card").inner_text()
            assert "Dịch AI" in res_vi_en
            assert "Excuse me, is there an MRT station nearby?" in res_vi_en
            assert "/ɪkˈskjuːz miː" in res_vi_en
            assert "Việt → Anh" in page.locator("#translate-history-slot").inner_text()

            page.locator("#btn-translate-speak").click()

            # 3. Pick en -> zh -> translate -> verify "Chuẩn Đài", docBoi, pinyin, history "Anh → Đài", TTS zh-TW <= 0.85
            page.locator("#btn-lang-src").click()
            page.locator("[data-pick-lang='en']").click()  # auto-swaps to en -> vi
            page.locator("#btn-lang-tgt").click()
            page.locator("[data-pick-lang='zh']").click()
            page.locator("#translate-input").fill("I want to take a bus to buy potatoes and glass noodles")
            page.locator("#btn-translate-go").click()
            page.wait_for_selector(".translate-docboi-box")
            res_en_zh = page.locator(".translate-result-card").inner_text()
            assert "Chuẩn Đài" in res_en_zh
            assert "馬鈴薯" in res_en_zh and "冬粉" in res_en_zh
            assert "ủa xẻng ta cung chơ" in res_en_zh
            assert "Anh → Đài" in page.locator("#translate-history-slot").inner_text()

            page.locator("#btn-translate-speak").click()

            spoken = page.evaluate("() => window.__spoken")
            en_spoken = [s for s in spoken if s["lang"] == "en-US"]
            zh_spoken = [s for s in spoken if s["lang"] == "zh-TW"]
            assert en_spoken and en_spoken[0]["rate"] <= 0.90
            assert zh_spoken and zh_spoken[0]["rate"] <= 0.85

            # 4. Layer 1 502 on en -> zh -> fallback Layer 2 normalizes 公交車/土豆/粉絲 -> 公車/馬鈴薯/冬粉
            mode["fail_worker"] = True
            page.locator("#translate-input").fill("Bus potatoes glass noodles")
            page.locator("#btn-translate-go").click()
            page.wait_for_timeout(300)
            fb_txt = page.locator(".translate-result-card").inner_text()
            assert "Dịch nhanh" in fb_txt
            assert "公車" in fb_txt and "馬鈴薯" in fb_txt and "冬粉" in fb_txt
            assert "公交車" not in fb_txt and "土豆" not in fb_txt and "粉絲" not in fb_txt

            browser.close()
    finally:
        server.shutdown()


def test_translate_clear_swap_and_lang_change_state_sync_playwright() -> None:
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
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )
            page.route(
                "https://dl-gold-beta.vercel.app/api/translate*",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        {
                            "translated": "謝謝",
                            "pinyin": "xièxie",
                            "ipa": "",
                            "docBoi": "xia xịa",
                            "note": "Câu cảm ơn thông dụng nhất ở Đài Loan.",
                        },
                        ensure_ascii=False,
                    ),
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.locator("#bottom-nav [data-tab='translate']").click()
            page.wait_for_selector("#btn-lang-src")

            def _switch_to_en_zh():
                page.locator("#btn-lang-src").click()
                page.locator("[data-pick-lang='en']").click()
                page.locator("#btn-lang-tgt").click()
                page.locator("[data-pick-lang='zh']").click()

            # Case 1: Translate en -> zh ("thank you" -> "謝謝"), click × to clear -> result hides;
            # then switch lang & click ⇄ -> input stays EMPTY and result stays HIDDEN
            _switch_to_en_zh()
            page.locator("#translate-input").fill("thank you")
            page.locator("#btn-translate-go").click()
            page.wait_for_selector(".translate-result-card")

            page.locator("#btn-translate-clear").click()
            assert page.locator("#translate-input").input_value() == ""
            assert page.locator(".translate-result-card").count() == 0

            page.locator("#btn-lang-src").click()
            page.locator("[data-pick-lang='vi']").click()
            page.locator("#btn-translate-swap").click()
            assert page.locator("#translate-input").input_value() == ""
            assert page.locator(".translate-result-card").count() == 0

            # Case 2: Translate en -> zh ("thank you" -> "謝謝"), keep result then click ⇄ ->
            # languages swap to zh -> en, input becomes "謝謝", and old result card ("Chuẩn Đài", "xia xịa", "xièxie") is hidden
            _switch_to_en_zh()
            page.locator("#translate-input").fill("thank you")
            page.locator("#btn-translate-go").click()
            page.wait_for_selector(".translate-result-card")
            assert "Chuẩn Đài" in page.locator(".translate-result-card").inner_text()

            page.locator("#btn-translate-swap").click()
            assert page.locator("#translate-lang-left").inner_text().strip() == "Trung Đài"
            assert page.locator("#translate-lang-right").inner_text().strip() == "Tiếng Anh"
            assert page.locator("#translate-input").input_value() == "謝謝"
            assert page.locator(".translate-result-card").count() == 0

            # Case 3: Translate en -> zh, then change languages to vi -> en ->
            # old result card is hidden and input is NOT overwritten with "謝謝"
            _switch_to_en_zh()
            page.locator("#translate-input").fill("thank you")
            page.locator("#btn-translate-go").click()
            page.wait_for_selector(".translate-result-card")

            page.locator("#btn-lang-src").click()
            page.locator("[data-pick-lang='vi']").click()
            page.locator("#btn-lang-tgt").click()
            page.locator("[data-pick-lang='en']").click()
            assert page.locator("#translate-lang-left").inner_text().strip() == "Tiếng Việt"
            assert page.locator("#translate-lang-right").inner_text().strip() == "Tiếng Anh"
            assert page.locator(".translate-result-card").count() == 0
            assert page.locator("#translate-input").input_value() != "謝謝"

            browser.close()
    finally:
        server.shutdown()

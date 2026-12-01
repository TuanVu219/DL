"""Unit & Playwright E2E tests for NTNU Taipei 7-day weather feature (WMO icons, advice, offline fallback)."""

from __future__ import annotations

import http.server
import json
import threading
from pathlib import Path

import pytest

WEB_ROOT = Path("web").resolve()
SUBPATH = "/alo-dai"

MOCK_OPEN_METEO_PAYLOAD = {
    "latitude": 25.0261,
    "longitude": 121.5275,
    "timezone": "Asia/Taipei",
    "current": {"temperature_2m": 23.4, "weather_code": 61, "is_day": 1},
    "daily": {
        "time": [
            "2026-12-01",
            "2026-12-02",
            "2026-12-03",
            "2026-12-04",
            "2026-12-05",
            "2026-12-06",
            "2026-12-07",
        ],
        "weather_code": [61, 2, 0, 3, 51, 95, 45],
        "temperature_2m_max": [25.2, 27.1, 29.0, 24.4, 21.8, 22.0, 20.5],
        "temperature_2m_min": [19.4, 20.1, 21.0, 18.2, 16.5, 17.8, 16.0],
        "precipitation_probability_max": [70, 20, 10, 30, 60, 85, 15],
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


def test_weather_wmo_mapping_ui_and_offline_fallback_playwright() -> None:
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

            context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = context.new_page()
            page_errors: list[str] = []
            console_errors: list[str] = []
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on(
                "console",
                lambda m: console_errors.append(m.text)
                if m.type == "error" and "net::ERR_FAILED" not in m.text
                else None,
            )

            # Mock Open-Meteo API cleanly
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(MOCK_OPEN_METEO_PAYLOAD),
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector("#btn-open-weather .weather-temp-now")

            # 1. Unit assertions on window.ALODAI_WEATHER URL coords + WMO -> SVG + day/night labels + advice
            unit_check = page.evaluate("""() => {
                const w = window.ALODAI_WEATHER;
                const cases = [
                    [0, 1, 'sun', 'Nắng đẹp'],
                    [1, 1, 'partly-cloudy', 'Nắng nhẹ'],
                    [2, 1, 'partly-cloudy', 'Ít mây'],
                    [0, 0, 'moon', 'Trời quang'],
                    [1, 0, 'partly-cloudy-night', 'Ít mây'],
                    [2, 0, 'partly-cloudy-night', 'Ít mây'],
                    [3, 0, 'cloudy', 'Nhiều mây'],
                    [3, 1, 'cloudy', 'Nhiều mây'],
                    [45, 1, 'fog', 'Sương mù'],
                    [51, 1, 'drizzle', 'Mưa phùn'],
                    [61, 1, 'rain', 'Mưa rào'],
                    [65, 1, 'heavy-rain', 'Mưa to'],
                    [95, 1, 'thunder', 'Dông / Sấm sét'],
                    [71, 1, 'snow', 'Mưa lạnh / Tuyết'],
                    [999, 1, 'cloudy', 'Nhiều mây'],
                ];
                const mapResults = cases.map(([code, isDay, expKey, expLabel]) => {
                    const got = w.mapWmoCode(code, isDay);
                    return { code, isDay, ok: got.key === expKey && got.label === expLabel && got.svg.includes('<svg'), got };
                });
                const advice = {
                    rain: w.getWeatherAdvice(61, 20, 26, 20),
                    rainProb: w.getWeatherAdvice(2, 20, 26, 55),
                    cold: w.getWeatherAdvice(1, 16, 22, 10),
                    coldCur: w.getWeatherAdvice(1, 14, 19, 10, 17),
                    warmDayCoolNight: w.getWeatherAdvice(1, 14, 27, 10, 26),
                    hot: w.getWeatherAdvice(0, 25, 33, 10),
                    mild: w.getWeatherAdvice(2, 20, 27, 20),
                };
                return { url: w.WEATHER_URL, mapResults, advice };
            }""")
            assert "latitude=25.0261&longitude=121.5275" in unit_check["url"]
            assert "current=temperature_2m,weather_code,is_day" in unit_check["url"]
            for row in unit_check["mapResults"]:
                assert row["ok"], f"WMO mapping failed for code {row['code']} (isDay={row['isDay']}): {row['got']}"
            assert unit_check["advice"]["rain"] == "Nhớ mang ô nhé"
            assert unit_check["advice"]["rainProb"] == "Nhớ mang ô nhé"
            assert unit_check["advice"]["cold"] == "Trời lạnh, nhớ mặc áo ấm"
            assert unit_check["advice"]["coldCur"] == "Trời lạnh, nhớ mặc áo ấm"
            assert unit_check["advice"]["warmDayCoolNight"] == "Ngày ấm, tối se lạnh 14°, mang áo khoác mỏng"
            assert "Trời lạnh" not in unit_check["advice"]["warmDayCoolNight"]
            assert unit_check["advice"]["hot"] == "Trời nắng, nhớ che nắng & uống nước"
            assert unit_check["advice"]["mild"] == "Thời tiết dễ chịu"

            # 2. Verify Home weather card content
            card_text = page.locator("#btn-open-weather").inner_text()
            assert "Đài Bắc · NTNU" in card_text
            assert "23°C" in card_text
            assert "70% mưa" in card_text
            assert "Nhớ mang ô nhé" in card_text
            assert page.locator("#btn-open-weather svg.w-ic").count() == 1

            # 3. Click card -> verify 7-day forecast modal has 7 rows, 7 SVG icons, and CC BY attribution
            page.locator("#btn-open-weather").click()
            page.wait_for_selector("#weather-modal:not(.hidden)")
            assert page.locator("#weather-modal .weather-day-row").count() == 7
            assert page.locator("#weather-modal .weather-day-row svg.w-ic").count() == 7
            assert "Nguồn: Open-Meteo" in page.locator("#weather-modal").inner_text()
            page.locator("#btn-weather-close").click()

            # 4. Offline fallback WITH cache: abort Open-Meteo + force refresh -> shows stale cache + "Cập nhật lúc HH:mm"
            page.unroute("https://api.open-meteo.com/v1/forecast*")
            page.route("https://api.open-meteo.com/v1/forecast*", lambda route: route.abort("failed"))
            page.locator("#btn-open-weather").click()
            page.locator("#btn-weather-refresh").click()
            page.wait_for_timeout(200)
            assert "Cập nhật lúc" in page.locator("#weather-modal-meta").inner_text()
            assert page.locator("#weather-modal .weather-day-row").count() == 7
            page.locator("#btn-weather-close").click()

            # 5. Offline fallback WITHOUT cache: clear localStorage & reload -> compact offline message, app still works
            page.evaluate("() => localStorage.removeItem(window.ALODAI_WEATHER.CACHE_KEY)")
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(300)
            assert "Cần mạng để xem thời tiết" in page.locator("#btn-open-weather").inner_text()
            # Phrase categories still render cleanly (8 categories: 4x2 grid)
            assert page.locator(".cat-card").count() == 8
            assert not page_errors, f"Page errors: {page_errors}"
            assert not console_errors, f"Unexpected console errors: {console_errors}"
            browser.close()
    finally:
        server.shutdown()


def test_weather_location_picker_persistence_and_history_back_playwright() -> None:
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

            context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = context.new_page()
            page_errors: list[str] = []
            forecast_urls: list[str] = []
            page.on("pageerror", lambda e: page_errors.append(str(e)))

            def _handle_forecast(route):
                url = route.request.url
                forecast_urls.append(url)
                payload = json.loads(json.dumps(MOCK_OPEN_METEO_PAYLOAD))
                if "latitude=24.1477" in url:
                    payload["current"]["temperature_2m"] = 28.0
                    payload["current"]["weather_code"] = 0
                route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

            page.route("https://api.open-meteo.com/v1/forecast*", _handle_forecast)
            page.route(
                "https://geocoding-api.open-meteo.com/v1/search*",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"results": []}),
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector("#btn-change-weather-loc")
            assert "Đài Bắc · NTNU" in page.locator("#btn-change-weather-loc").inner_text()

            # 1. Click location button on weather card -> search "Đài Trung" -> select "Đài Trung"
            page.locator("#btn-change-weather-loc").click()
            page.wait_for_selector("#weather-location-modal:not(.hidden)")
            page.locator("#weather-loc-search").fill("Đài Trung")
            page.wait_for_timeout(100)
            page.locator("#weather-loc-results .weather-loc-item").first.click()
            page.wait_for_timeout(300)

            assert page.locator("#weather-location-modal.hidden").count() == 1
            assert "Đài Trung" in page.locator("#btn-change-weather-loc").inner_text()
            assert "28°C" in page.locator("#btn-open-weather").inner_text()
            assert any(
                "latitude=24.1477" in u and "longitude=120.6736" in u and "timezone=auto" in u
                for u in forecast_urls
            ), f"Expected Taichung forecast request, got: {forecast_urls}"

            # 2. Reload page -> verify "Đài Trung" persists from localStorage
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#btn-change-weather-loc")
            assert "Đài Trung" in page.locator("#btn-change-weather-loc").inner_text()

            # 3. Search "NTNU" -> pick "Đài Bắc · NTNU"
            page.locator("#btn-change-weather-loc").click()
            page.wait_for_selector("#weather-location-modal:not(.hidden)")
            page.locator("#weather-loc-search").fill("NTNU")
            page.wait_for_timeout(100)
            page.locator("#weather-loc-results .weather-loc-item").first.click()
            page.wait_for_timeout(300)
            assert "Đài Bắc · NTNU" in page.locator("#btn-change-weather-loc").inner_text()

            # 4. Open modal again -> page.go_back() closes location modal cleanly
            page.locator("#btn-change-weather-loc").click()
            page.wait_for_selector("#weather-location-modal:not(.hidden)")
            page.go_back()
            page.wait_for_timeout(150)
            assert page.locator("#weather-location-modal.hidden").count() == 1
            assert page.locator(".cat-card").count() == 8
            assert not page_errors, f"Page errors: {page_errors}"

            browser.close()
    finally:
        server.shutdown()

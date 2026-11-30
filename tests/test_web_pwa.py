"""Static verification tests for the Alo Đài offline PWA (web/)."""

from __future__ import annotations

import json
import re
from pathlib import Path

WEB_DIR = Path("web")


def test_web_pwa_required_files_and_manifest() -> None:
    required = [
        "index.html",
        "styles.css",
        "config.js",
        "weather.js",
        "app.js",
        "sw.js",
        "manifest.webmanifest",
        "icon.svg",
        "icons/apple-touch-icon.png",
        "icons/icon-192.png",
        "icons/icon-512.png",
        "data/phrases.json",
        "data/emergency.json",
        "data/emergency_routing.json",
        "data/slots.json",
    ]
    for rel in required:
        assert (WEB_DIR / rel).exists(), f"Missing PWA asset: web/{rel}"

    manifest = json.loads((WEB_DIR / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["display"] == "standalone"
    assert manifest["short_name"] == "Alo Đài"
    assert manifest["start_url"].startswith("./")
    assert manifest["scope"].startswith("./")
    assert all(ic["src"].startswith("./") for ic in manifest.get("icons", []))


def test_web_pwa_uses_relative_paths_for_subpath_deploy() -> None:
    # Ensure no absolute root-leading asset paths in HTML/CSS/SW so GitHub Pages subpath (/repo/) never 404s
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert not re.search(r'(?:href|src)="/', html), "Absolute root path found in web/index.html"
    assert 'rel="apple-touch-icon"' in html and "./icons/apple-touch-icon.png" in html
    assert 'apple-mobile-web-app-capable' in html and 'viewport-fit=cover' in html
    css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
    assert not re.search(r'url\(["\']?/', css), "Absolute root path found in web/styles.css"
    assert "env(safe-area-inset-bottom)" in css
    assert "::-webkit-search-cancel-button" in css
    sw = (WEB_DIR / "sw.js").read_text(encoding="utf-8")
    assert not re.search(r'["\']/(?:index|styles|app|data|fonts|icon)', sw), "Absolute root path found in web/sw.js"


def test_web_pwa_zero_external_urls_or_tracking() -> None:
    # Ensure HTML/CSS/SW contain zero external http(s) font/CSS/JS CDNs;
    # ONLY https://api.open-meteo.com (in weather.js) and production-guarded https://cloud.umami.is (in app.js) are allowed
    for rel in ("index.html", "styles.css", "sw.js"):
        txt = (WEB_DIR / rel).read_text(encoding="utf-8")
        assert not re.search(r"https?://", txt), f"External URL found in web/{rel} (must be 100% offline/static)"
    app_txt = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    app_urls = re.findall(r"https?://[^\s\"'`]+", app_txt)
    assert all(u.startswith("https://cloud.umami.is/") for u in app_urls), (
        f"Unexpected external URL in web/app.js: {app_urls}"
    )
    weather_txt = (WEB_DIR / "weather.js").read_text(encoding="utf-8")
    urls = re.findall(r"https?://[^\s\"'`]+", weather_txt)
    assert urls and all(u.startswith("https://api.open-meteo.com/") for u in urls), (
        f"Unexpected external URL in web/weather.js: {urls}"
    )


def test_web_data_in_sync_with_app_json() -> None:
    src = json.loads(Path("data/app/phrases.json").read_text(encoding="utf-8"))
    dst = json.loads((WEB_DIR / "data/phrases.json").read_text(encoding="utf-8"))
    assert len(dst["phrases"]) == len(src["phrases"]) >= 343


def test_web_noto_tc_font_covers_all_cjk_in_web_data() -> None:
    from fontTools.ttLib import TTFont

    cjk_chars: set[str] = set()
    for path in (WEB_DIR / "data").glob("*.json"):
        txt = path.read_text(encoding="utf-8")
        for ch in txt:
            cp = ord(ch)
            if 0x3400 <= cp <= 0x4DBF or 0x4E00 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF:
                cjk_chars.add(ch)
    assert len(cjk_chars) > 700, f"Expected >700 Hanzi chars in web/data, found {len(cjk_chars)}"

    for font_name in ("NotoSansTC-400.woff2", "NotoSansTC-700.woff2"):
        font_path = WEB_DIR / "fonts" / font_name
        assert font_path.exists(), f"Missing font subset: {font_path}"
        cmap = TTFont(str(font_path)).getBestCmap() or {}
        missing = sorted(ch for ch in cjk_chars if ord(ch) not in cmap)
        assert not missing, f"{font_name} missing {len(missing)} Hanzi char(s) from web/data/: {''.join(missing[:30])}"

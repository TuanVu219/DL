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
        "weather-locations.js",
        "weather.js",
        "recipes.js",
        "translate.js",
        "feedback.js",
        "notes.js",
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
        "data/recipes.json",
    ]
    for rel in required:
        assert (WEB_DIR / rel).exists(), f"Missing PWA asset: web/{rel}"

    manifest = json.loads((WEB_DIR / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["display"] == "standalone"
    assert manifest["short_name"] == "Alo Đài"
    assert manifest["background_color"] == "#7B61A8"
    assert manifest["theme_color"] == "#7B61A8"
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
    for rel in ("index.html", "styles.css", "recipes.js", "notes.js", "sw.js"):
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
    loc_txt = (WEB_DIR / "weather-locations.js").read_text(encoding="utf-8")
    loc_urls = re.findall(r"https?://[^\s\"'`]+", loc_txt)
    assert loc_urls and all(u.startswith("https://geocoding-api.open-meteo.com/") for u in loc_urls), (
        f"Unexpected external URL in web/weather-locations.js: {loc_urls}"
    )
    tr_txt = (WEB_DIR / "translate.js").read_text(encoding="utf-8")
    tr_urls = re.findall(r"https?://[^\s\"'`]+", tr_txt)
    allowed_tr = (
        "https://dl-gold-beta.vercel.app/api/translate",
        "https://translate.googleapis.com/",
        "https://api.mymemory.translated.net/",
    )
    assert tr_urls and all(u.startswith(allowed_tr) for u in tr_urls), (
        f"Unexpected external URL in web/translate.js: {tr_urls}"
    )
    fb_txt = (WEB_DIR / "feedback.js").read_text(encoding="utf-8")
    fb_urls = re.findall(r"https?://[^\s\"'`]+", fb_txt)
    assert fb_urls and all(u.startswith("https://script.google.com/") for u in fb_urls), (
        f"Unexpected external URL in web/feedback.js: {fb_urls}"
    )


def test_web_data_in_sync_with_app_json() -> None:
    src = json.loads(Path("data/app/phrases.json").read_text(encoding="utf-8"))
    dst = json.loads((WEB_DIR / "data/phrases.json").read_text(encoding="utf-8"))
    assert len(dst["phrases"]) == len(src["phrases"]) >= 343


def test_web_noto_tc_font_covers_all_cjk_in_web_data() -> None:
    from fontTools.ttLib import TTFont

    required_json = [WEB_DIR / "data" / "phrases.json", WEB_DIR / "data" / "recipes.json"]
    for p in required_json:
        assert p.exists(), f"Missing {p}"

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


def test_web_recipes_schema_lint_and_local_images() -> None:
    from scripts.taiwan_lint import lint_taiwan_text, lint_zh_anomalies

    src = json.loads(Path("data/recipes.json").read_text(encoding="utf-8"))
    dst = json.loads((WEB_DIR / "data/recipes.json").read_text(encoding="utf-8"))
    assert src["recipes"] == dst["recipes"], "web/data/recipes.json is out of sync with data/recipes.json"

    recipes = dst["recipes"]
    assert len(recipes) == 30, f"Expected 30 recipes, got {len(recipes)}"

    valid_cats = {"mon-man", "mon-canh", "mon-xao-rau", "nhanh-noi-com"}
    seen_slugs: set[str] = set()
    total_img_bytes = 0

    for rec in recipes:
        for field in ("id", "slug", "name", "category", "timeMinutes", "servings", "equipment", "difficulty", "image", "ingredients", "steps", "taiwanTip"):
            assert field in rec and rec[field], f"Missing {field} in recipe {rec.get('id')}"
        assert rec["slug"] not in seen_slugs, f"Duplicate slug: {rec['slug']}"
        seen_slugs.add(rec["slug"])
        assert rec["category"] in valid_cats, f"Invalid category: {rec['category']}"

        # Local image only (0 external URLs), must exist and be valid WebP or SVG
        img = str(rec["image"])
        assert img.startswith("./assets/recipes/"), f"Image must be local relative path: {img}"
        assert not re.search(r"https?://", img), f"External image URL forbidden: {img}"
        img_path = WEB_DIR / img.lstrip("./")
        assert img_path.exists(), f"Missing local recipe image: {img_path}"
        raw = img_path.read_bytes()
        assert len(raw) > 200, f"Empty/corrupt recipe image: {img_path}"
        total_img_bytes += len(raw)
        if img_path.suffix == ".webp":
            assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", f"Invalid WebP header: {img_path}"
            assert len(raw) <= 55 * 1024, f"WebP exceeds 55 KB: {img_path} ({len(raw)} bytes)"
        elif img_path.suffix == ".svg":
            assert b"<svg" in raw[:200], f"Invalid SVG header: {img_path}"
        else:
            raise AssertionError(f"Unsupported recipe image extension: {img_path}")

        # Strict Taiwan Traditional lint on every ingredient zh and taiwanTip
        for idx, ing in enumerate(rec["ingredients"]):
            for k in ("vi", "amount", "zh", "pinyin"):
                assert ing.get(k), f"Missing {k} on {rec['id']} ingredient[{idx}]"
            errs = [v for v in lint_taiwan_text(ing["zh"], field=f"ingredients[{idx}].zh", phrase_id=rec["id"]) if v.severity == "error"]
            errs.extend(lint_zh_anomalies(ing["zh"], field=f"ingredients[{idx}].zh", phrase_id=rec["id"]))
            assert not errs, f"Taiwan lint failed on {rec['id']} '{ing['zh']}': {errs}"
        tip_errs = [v for v in lint_taiwan_text(rec["taiwanTip"], field="taiwanTip", phrase_id=rec["id"]) if v.severity == "error"]
        assert not tip_errs, f"Taiwan lint failed on {rec['id']} taiwanTip: {tip_errs}"

    assert total_img_bytes < 2 * 1024 * 1024, f"Total recipe images exceed 2 MB: {total_img_bytes}"


def test_web_bottom_nav_4_tabs_header_sos_and_sw_version() -> None:
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    # Header quick SOS pills & Settings gear button
    assert 'href="tel:119"' in html and 'href="tel:110"' in html
    assert 'id="btn-header-settings"' in html
    # Exact 5 bottom tabs in order: Trang chủ | Dịch | Bếp Việt | Khẩn cấp | Góp ý
    nav_match = re.search(r'<nav id="bottom-nav"[^>]*>(.*?)</nav>', html, re.S)
    assert nav_match, "Missing #bottom-nav in web/index.html"
    nav_html = nav_match.group(1)
    tabs = re.findall(r'data-tab="([^"]+)"[^>]*>.*?<span>([^<]+)</span>', nav_html, re.S)
    assert tabs == [
        ("home", "Trang chủ"),
        ("translate", "Dịch"),
        ("recipes", "Bếp Việt"),
        ("emergency", "Khẩn cấp"),
        ("feedback", "Góp ý"),
    ], f"Unexpected bottom nav tabs: {tabs}"
    sw = (WEB_DIR / "sw.js").read_text(encoding="utf-8")
    assert 'alodai-pwa-v33' in sw, "Expected web/sw.js cache version alodai-pwa-v33"
    assert "self.skipWaiting()" in sw and "self.clients.claim()" in sw
    for asset in (
        "./styles.css?v=33",
        "./config.js?v=33",
        "./weather-locations.js?v=33",
        "./weather.js?v=33",
        "./recipes.js?v=33",
        "./translate.js?v=33",
        "./feedback.js?v=33",
        "./notes.js?v=33",
        "./app.js?v=33",
    ):
        assert asset in html, f"Missing versioned asset {asset} in web/index.html"
        assert asset in sw, f"Missing versioned asset {asset} in web/sw.js PRECACHE_URLS"

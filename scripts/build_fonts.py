"""Download official OFL-1.1 fonts from GitHub and build tiny offline woff2 subsets in web/fonts/.

- Be Vietnam Pro (400 Regular, 700 Bold) — full Vietnamese + Latin + Pinyin tone marks.
- Noto Sans TC (400 Regular, 700 Bold) — subsetted strictly to Hanzi & CJK punctuation used in web/data/*.json.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import httpx
from fontTools.subset import Options, Subsetter, load_font, save_font

CACHE_DIR = Path("sources/fonts_raw")
OUT_DIR = Path("web/fonts")

BE_VIETNAM_URLS = {
    "BeVietnamPro-400": "https://raw.githubusercontent.com/google/fonts/main/ofl/bevietnampro/BeVietnamPro-Regular.ttf",
    "BeVietnamPro-700": "https://raw.githubusercontent.com/google/fonts/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf",
}

NOTO_TC_URLS = {
    "NotoSansTC-400": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf",
    "NotoSansTC-700": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Bold.otf",
}

VI_CHECK_STRING = "Nhà ở, Ăn uống, Khẩn cấp, Cách đọc, ưu, ơ, ặ"


def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 10_000:
        return dest
    print(f"Downloading {url} -> {dest}...")
    with httpx.Client(follow_redirects=True, timeout=120.0) as c:
        with c.stream("GET", url) as r:
            r.raise_for_status()
            with dest.open("wb") as fh:
                for chunk in r.iter_bytes(65536):
                    fh.write(chunk)
    return dest


def _collect_cjk_chars() -> str:
    chars: set[str] = set("台臺，。？！、：；（）「」『』《》—…·")
    for p in Path("web/data").glob("*.json"):
        txt = p.read_text(encoding="utf-8")
        for ch in txt:
            cp = ord(ch)
            if (
                0x3000 <= cp <= 0x303F
                or 0x3400 <= cp <= 0x4DBF
                or 0x4E00 <= cp <= 0x9FFF
                or 0xF900 <= cp <= 0xFAFF
                or 0xFF00 <= cp <= 0xFFEF
            ):
                chars.add(ch)
    return "".join(sorted(chars))


def _subset_to_woff2(src_path: Path, dst_path: Path, unicodes_or_text: str, is_text: bool = True) -> int:
    font = load_font(str(src_path), Options())
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.hinting = False
    subsetter = Subsetter(options=opts)
    if is_text:
        subsetter.populate(text=unicodes_or_text)
    else:
        subsetter.populate(unicodes=[ord(c) for c in unicodes_or_text])
    subsetter.subset(font)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    save_font(font, str(dst_path), opts)
    return dst_path.stat().st_size


def rebuild_noto_tc_subsets() -> dict[str, int]:
    """Rebuild ONLY NotoSansTC-400.woff2 and NotoSansTC-700.woff2 from all CJK chars in web/data/*.json."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cjk_text = _collect_cjk_chars()
    summary: dict[str, int] = {"cjk_unique_chars": len(cjk_text)}
    for name, url in NOTO_TC_URLS.items():
        raw = _download(url, CACHE_DIR / f"{name}.otf")
        out = OUT_DIR / f"{name}.woff2"
        size = _subset_to_woff2(raw, out, cjk_text, is_text=True)
        summary[out.name] = size
    return summary


def main() -> int:
    import sys

    if "--noto-only" in sys.argv[1:]:
        print(json.dumps(rebuild_noto_tc_subsets(), ensure_ascii=False, indent=2))
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary: dict[str, int | str] = {}

    # 1. Be Vietnam Pro (400 & 700): keep full Latin + Vietnamese + Pinyin diacritics + symbols
    vi_unicode_chars = "".join(
        chr(cp)
        for rng in (
            range(0x0020, 0x007F),  # Basic Latin
            range(0x00A0, 0x0250),  # Latin-1 Supplement + Extended-A/B (includes Pinyin & VN)
            range(0x1E00, 0x1F00),  # Latin Extended Additional (full Vietnamese)
            range(0x2000, 0x2070),  # General Punctuation (—, –, …, “, ”, ‘, ’)
            range(0x2190, 0x21A0),  # Arrows
        )
        for cp in rng
    ) + "₫°•·"

    for name, url in BE_VIETNAM_URLS.items():
        raw = _download(url, CACHE_DIR / f"{name}.ttf")
        out = OUT_DIR / f"{name}.woff2"
        size = _subset_to_woff2(raw, out, vi_unicode_chars, is_text=True)
        # Verify VI_CHECK_STRING every glyph is present in final woff2 cmap!
        check_font = load_font(str(out), Options())
        cmap = check_font.getBestCmap()
        missing = [ch for ch in VI_CHECK_STRING if ord(ch) not in cmap]
        if missing:
            raise RuntimeError(f"{out.name} missing Vietnamese glyphs: {missing}")
        summary[out.name] = size

    # 2. Noto Sans TC (400 & 700): subset strictly to Hanzi + CJK punct in web/data/*.json
    cjk_text = _collect_cjk_chars()
    summary["cjk_unique_chars"] = len(cjk_text)
    for name, url in NOTO_TC_URLS.items():
        raw = _download(url, CACHE_DIR / f"{name}.otf")
        out = OUT_DIR / f"{name}.woff2"
        size = _subset_to_woff2(raw, out, cjk_text, is_text=True)
        summary[out.name] = size

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

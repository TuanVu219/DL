"""Fetch open-licensed Wikimedia Commons photos (CC0/CC-BY/CC-BY-SA) for Alo Dai recipes,
crop to 16:10 (640x400), compress to WebP <= 50 KB, record credits in data/recipes_image_credits.json,
and generate cohesive pastel SVG illustrations for dishes without a verified matching photo.
"""

from __future__ import annotations

import io
import json
import re
import time
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageOps

RECIPES_PATH = Path("data/recipes.json")
CREDITS_PATH = Path("data/recipes_image_credits.json")
ASSETS_DIR = Path("web/assets/recipes")

HEADERS = {
    "User-Agent": "AloDaiPWA/1.0 (https://tuanvu219.github.io/DL/; offline Vietnamese-Taiwan phrasebook) httpx/0.29"
}
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

ALLOWED_LICENSE_RE = re.compile(r"\b(cc0|public domain|cc[- ]by(?:[- ]sa)?(?:\s*[\d.]+)?)\b", re.IGNORECASE)
FORBIDDEN_LICENSE_RE = re.compile(r"\b(nc|nd|non-commercial|fair use|copyrighted)\b", re.IGNORECASE)

# Curated Wikimedia search queries + required title keywords (all lowercase) to prevent wrong-dish matches
SEARCH_SPECS: dict[str, tuple[list[str], list[str]]] = {
    "thit-kho-trung": (["Thit kho trung", "Thịt kho tàu"], ["thit kho", "thịt kho", "braised pork"]),
    "thit-rang-chay-canh": (["Thịt rang cháy cạnh", "Caramelized pork belly Vietnamese"], ["thit rang", "thịt rang", "caramelized pork"]),
    "dau-hu-sot-ca-chua": (["Đậu phụ sốt cà chua", "Đậu hũ sốt cà chua", "Tofu tomato sauce Vietnamese"], ["dau", "đậu", "tofu"]),
    "trung-chien-thit-bam": (["Trứng chiên thịt bằm", "Vietnamese omelette pork"], ["trung", "trứng", "omelette"]),
    "ga-kho-gung": (["Gà kho gừng", "Vietnamese ginger chicken"], ["ga kho", "gà kho", "ginger chicken"]),
    "suon-xao-chua-ngot": (["Sườn xào chua ngọt", "Sweet and sour pork ribs"], ["suon", "sườn", "sweet and sour", "ribs"]),
    "tom-rim-man-ngot": (["Tôm rim", "Caramelized shrimp Vietnamese"], ["tom rim", "tôm rim", "shrimp"]),
    "ca-basa-ap-chao-mam-toi": (["Cá chiên nước mắm", "Fried fish garlic sauce Vietnamese"], ["ca chien", "cá chiên", "fried fish", "basa"]),
    "thit-bo-xao-hanh-tay": (["Thịt bò xào hành tây", "Stir fried beef onion"], ["bo xao", "bò xào", "beef", "onion"]),
    "trung-hap-thit-bam": (["Chả trứng hấp", "Steamed egg minced pork"], ["cha trung", "chả trứng", "steamed egg"]),
    "canh-trung-ca-chua": (["Tomato egg drop soup", "Canh trứng cà chua"], ["tomato", "egg", "canh"]),
    "canh-bi-do-thit-bam": (["Canh bí đỏ", "Vietnamese pumpkin soup"], ["bi do", "bí đỏ", "pumpkin soup"]),
    "canh-cai-ngot-thit-bam": (["Canh cải", "Vietnamese vegetable soup pork"], ["canh cai", "canh cải"]),
    "canh-chua-tom": (["Canh chua tôm", "Canh chua"], ["canh chua", "canhchua"]),
    "canh-rong-bien-thit-bam": (["Canh rong biển", "Seaweed soup pork"], ["rong bien", "rong biển", "seaweed soup", "miyeok"]),
    "canh-suon-ham-cu-qua": (["Canh sườn khoai tây", "Pork rib potato carrot soup"], ["canh suon", "canh sườn", "rib", "soup"]),
    "canh-rau-muong-luoc-chanh": (["Rau muống luộc", "Boiled water spinach Vietnamese"], ["rau muong", "rau muống", "water spinach"]),
    "rau-muong-xao-toi": (["Rau muống xào tỏi", "Stir-fried morning glory garlic"], ["rau muong", "rau muống", "morning glory", "water spinach", "kongxin"]),
    "bap-cai-xao-trung": (["Bắp cải xào", "Stir fried cabbage egg"], ["bap cai", "bắp cải", "cabbage"]),
    "cai-thia-xao-dau-hao": (["Bok choy oyster sauce", "Stir fried bok choy"], ["bok choy", "pak choi", "cải thìa"]),
    "dau-que-xao-thit": (["Đậu que xào", "Stir fried green beans pork"], ["dau que", "đậu que", "green beans"]),
    "gia-do-xao-thit-bo": (["Giá đỗ xào", "Stir fried bean sprouts beef"], ["gia do", "giá đỗ", "bean sprouts"]),
    "nam-xao-toi-bo": (["Garlic butter mushrooms", "Sauteed mushrooms garlic"], ["mushroom", "nấm"]),
    "com-chien-trung": (["Egg fried rice", "Cơm chiên trứng"], ["fried rice", "com chien", "cơm chiên"]),
    "com-ga-noi-com-dien": (["Cơm gà", "Hainanese chicken rice"], ["com ga", "cơm gà", "chicken rice"]),
    "mi-xao-trung-rau-cai": (["Mì xào trứng", "Stir fried instant noodles egg"], ["mi xao", "mì xào", "fried noodles"]),
    "bun-thit-xao-sa": (["Bún thịt xào", "Vietnamese vermicelli stir fried pork"], ["bun thit", "bún thịt"]),
    "chao-thit-bam-trung-bac-thao": (["Century egg pork congee", "皮蛋瘦肉粥"], ["congee", "porridge", "chao", "皮蛋"]),
    "banh-mi-op-la-xiu-mai": (["Bánh mì chảo", "Bánh mì xíu mại"], ["banh mi", "bánh mì", "xiu mai", "xíu mại"]),
    "mien-xao-thap-cam": (["Miến xào", "Stir fried glass noodles"], ["mien xao", "miến xào", "glass noodles"]),
}

CATEGORY_PALETTES: dict[str, tuple[str, str, str, str]] = {
    # (bg_light, accent_soft, accent_main, text_dark)
    "mon-man": ("#FFF3EA", "#FFD9C9", "#C8623B", "#3B2B57"),
    "mon-canh": ("#F1F8EE", "#DCEBD5", "#4D7C4A", "#2C4A2B"),
    "mon-xao-rau": ("#EEF7F6", "#D2ECE8", "#2B7A6F", "#1B4F48"),
    "nhanh-noi-com": ("#FFF7E3", "#FFF2C6", "#B3801A", "#4A3A10"),
}


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def _is_valid_license(short_name: str) -> bool:
    if not short_name:
        return False
    if FORBIDDEN_LICENSE_RE.search(short_name):
        return False
    return bool(ALLOWED_LICENSE_RE.search(short_name))


def _title_matches(title: str, keywords: list[str]) -> bool:
    low = title.lower()
    if any(bad in low for bad in ("logo", "map", "flag", "icon", "diagram", "menu", "sign", "market stall", "plant", "flower", "seed")):
        return False
    return any(k in low for k in keywords)


def _fetch_wikimedia_webp(client: httpx.Client, slug: str, queries: list[str], keywords: list[str]) -> dict[str, Any] | None:
    for q in queries:
        try:
            r = client.get(
                COMMONS_API,
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"{q} filetype:bitmap",
                    "gsrnamespace": 6,
                    "gsrlimit": 6,
                    "prop": "imageinfo",
                    "iiprop": "url|extmetadata|mime|size",
                    "iiurlwidth": 800,
                    "format": "json",
                },
                timeout=15.0,
            )
            if r.status_code != 200:
                continue
            pages = (r.json().get("query") or {}).get("pages") or {}
        except Exception:
            continue

        for page in pages.values():
            title = str(page.get("title", ""))
            if not _title_matches(title, keywords):
                continue
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = str(info.get("mime", ""))
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            w = int(info.get("width") or 0)
            h = int(info.get("height") or 0)
            if w < 480 or h < 300 or not (0.75 <= (w / max(h, 1)) <= 2.4):
                continue

            meta = info.get("extmetadata") or {}
            lic = _strip_html((meta.get("LicenseShortName") or {}).get("value", ""))
            if not _is_valid_license(lic):
                continue

            dl_url = info.get("thumburl") or info.get("url")
            if not dl_url:
                continue

            try:
                img_resp = client.get(dl_url, timeout=20.0, follow_redirects=True)
                if img_resp.status_code != 200 or len(img_resp.content) < 5_000:
                    continue
                im = Image.open(io.BytesIO(img_resp.content)).convert("RGB")
                cropped = ImageOps.fit(im, (640, 400), method=Image.Resampling.LANCZOS)

                out_path = ASSETS_DIR / f"{slug}.webp"
                quality = 78
                buf = io.BytesIO()
                while quality >= 45:
                    buf = io.BytesIO()
                    cropped.save(buf, format="WEBP", quality=quality, method=6)
                    if buf.tell() <= 50 * 1024:
                        break
                    quality -= 8
                out_path.write_bytes(buf.getvalue())

                author = _strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons contributor"
                desc_url = str(info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{title.replace(' ', '_')}")
                return {
                    "slug": slug,
                    "type": "wikimedia_webp",
                    "file": f"./assets/recipes/{slug}.webp",
                    "bytes": out_path.stat().st_size,
                    "title": title,
                    "author": author[:120],
                    "license": lic,
                    "sourceUrl": desc_url,
                }
            except Exception:
                continue
        time.sleep(0.15)
    return None


def _generate_pastel_svg(rec: dict[str, Any]) -> dict[str, Any]:
    slug = rec["slug"]
    cat = rec["category"]
    bg, soft, main, dark = CATEGORY_PALETTES.get(cat, ("#FFF8F5", "#EFE6FA", "#7B61A8", "#3B2B57"))

    # Distinct clean flat dish silhouettes per category (zero emojis, 100% vector pastel)
    if cat == "mon-canh":
        motif = f"""
        <path d="M235 205 Q320 175 405 205 L390 278 C382 315 355 335 320 335 C285 335 258 315 250 278 Z" fill="#FFFFFF" stroke="{main}" stroke-width="6" stroke-linejoin="round"/>
        <ellipse cx="320" cy="205" rx="85" ry="22" fill="{soft}" stroke="{main}" stroke-width="5"/>
        <circle cx="290" cy="205" r="10" fill="{main}" opacity="0.55"/>
        <circle cx="332" cy="208" r="12" fill="#F6B93B" opacity="0.75"/>
        <circle cx="356" cy="200" r="8" fill="#5B9BD5" opacity="0.5"/>
        <path d="M285 150 Q292 132 285 116" fill="none" stroke="{main}" stroke-width="4.5" stroke-linecap="round" opacity="0.55"/>
        <path d="M320 142 Q327 122 320 105" fill="none" stroke="{main}" stroke-width="4.5" stroke-linecap="round" opacity="0.55"/>
        <path d="M355 150 Q362 132 355 116" fill="none" stroke="{main}" stroke-width="4.5" stroke-linecap="round" opacity="0.55"/>
        """
    elif cat == "mon-xao-rau":
        motif = f"""
        <ellipse cx="320" cy="232" rx="112" ry="62" fill="#FFFFFF" stroke="{main}" stroke-width="6"/>
        <ellipse cx="320" cy="228" rx="84" ry="42" fill="{soft}"/>
        <path d="M268 232 Q295 194 330 220 Q355 200 376 232" fill="none" stroke="{main}" stroke-width="7" stroke-linecap="round"/>
        <path d="M284 246 Q315 224 352 246" fill="none" stroke="{main}" stroke-width="6" stroke-linecap="round" opacity="0.7"/>
        <circle cx="305" cy="212" r="7" fill="#F6B93B"/>
        <circle cx="348" cy="222" r="6" fill="#E87A5D"/>
        """
    elif cat == "nhanh-noi-com":
        motif = f"""
        <rect x="235" y="172" width="170" height="122" rx="28" fill="#FFFFFF" stroke="{main}" stroke-width="6"/>
        <path d="M250 172 C250 134 390 134 390 172 Z" fill="{soft}" stroke="{main}" stroke-width="6"/>
        <rect x="295" y="122" width="50" height="14" rx="7" fill="{main}"/>
        <circle cx="320" cy="236" r="22" fill="{soft}" stroke="{main}" stroke-width="4"/>
        <circle cx="320" cy="236" r="8" fill="{main}"/>
        <line x1="215" y1="205" x2="235" y2="205" stroke="{main}" stroke-width="7" stroke-linecap="round"/>
        <line x1="405" y1="205" x2="425" y2="205" stroke="{main}" stroke-width="7" stroke-linecap="round"/>
        """
    else:  # mon-man
        motif = f"""
        <ellipse cx="320" cy="230" rx="108" ry="66" fill="#FFFFFF" stroke="{main}" stroke-width="6"/>
        <ellipse cx="320" cy="226" rx="82" ry="46" fill="{soft}"/>
        <rect x="275" y="205" width="44" height="34" rx="12" fill="{main}" opacity="0.85"/>
        <rect x="326" y="212" width="42" height="32" rx="12" fill="#E69A5C"/>
        <ellipse cx="308" cy="242" rx="22" ry="14" fill="#FFFFFF" stroke="#F6B93B" stroke-width="4"/>
        <circle cx="308" cy="242" r="6" fill="#F6B93B"/>
        <line x1="395" y1="162" x2="448" y2="195" stroke="{dark}" stroke-width="5" stroke-linecap="round" opacity="0.5"/>
        <line x1="388" y1="176" x2="444" y2="206" stroke="{dark}" stroke-width="5" stroke-linecap="round" opacity="0.5"/>
        """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400" width="640" height="400">
  <rect width="640" height="400" fill="{bg}"/>
  <circle cx="100" cy="80" r="76" fill="{soft}" opacity="0.65"/>
  <circle cx="555" cy="335" r="95" fill="{soft}" opacity="0.55"/>
  {motif}
</svg>
"""
    out_path = ASSETS_DIR / f"{slug}.svg"
    out_path.write_text(svg, encoding="utf-8")
    return {
        "slug": slug,
        "type": "local_svg",
        "file": f"./assets/recipes/{slug}.svg",
        "bytes": out_path.stat().st_size,
        "title": f"Local pastel SVG illustration for {rec['name']}",
        "author": "Alo Đài (project-owned)",
        "license": "project-owned",
        "sourceUrl": "",
    }


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(RECIPES_PATH.read_text(encoding="utf-8"))
    credits: list[dict[str, Any]] = []
    webp_count = 0
    svg_count = 0

    with httpx.Client(headers=HEADERS) as client:
        for rec in data["recipes"]:
            slug = rec["slug"]
            queries, keywords = SEARCH_SPECS.get(slug, ([], []))
            # Reuse existing webp if already downloaded, else query Wikimedia
            credit = _fetch_wikimedia_webp(client, slug, queries, keywords) if queries else None
            if credit is not None:
                # Remove old svg fallback if any
                old_svg = ASSETS_DIR / f"{slug}.svg"
                if old_svg.exists():
                    old_svg.unlink()
                rec["image"] = credit["file"]
                webp_count += 1
                print(f"  [WEBP] {slug:32s} -> {credit['bytes']//1024:>2d} KB | {credit['license']} | {credit['title'][:45]}")
            else:
                old_webp = ASSETS_DIR / f"{slug}.webp"
                if old_webp.exists():
                    old_webp.unlink()
                credit = _generate_pastel_svg(rec)
                rec["image"] = credit["file"]
                svg_count += 1
                print(f"  [SVG ] {slug:32s} -> {credit['bytes']:>4d} B  | pastel fallback")
            credits.append(credit)

    RECIPES_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    total_bytes = sum(c["bytes"] for c in credits)
    credits_payload = {
        "totalRecipes": len(credits),
        "wikimediaWebpCount": webp_count,
        "localSvgCount": svg_count,
        "totalAssetBytes": total_bytes,
        "items": credits,
    }
    CREDITS_PATH.write_text(json.dumps(credits_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDONE: {webp_count} Wikimedia WebP + {svg_count} local SVG | total {total_bytes / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

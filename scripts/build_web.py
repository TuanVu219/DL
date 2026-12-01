"""Sync verified app data files into web/data/ for static PWA deployment (GitHub Pages / Cloudflare Pages)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from scripts.export_app_json import export_app_phrases

WEB_DATA_DIR = Path("web/data")

FILES_TO_SYNC: list[tuple[Path, str]] = [
    (Path("data/app/phrases.json"), "phrases.json"),
    (Path("data/emergency.json"), "emergency.json"),
    (Path("data/emergency_routing.json"), "emergency_routing.json"),
    (Path("data/slots.json"), "slots.json"),
    (Path("data/recipes.json"), "recipes.json"),
]


def build_web_data() -> dict[str, int]:
    export_app_phrases()
    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    sizes: dict[str, int] = {}
    for src, dst_name in FILES_TO_SYNC:
        if not src.exists():
            raise FileNotFoundError(f"Missing required data file: {src}")
        dst = WEB_DATA_DIR / dst_name
        shutil.copy2(src, dst)
        sizes[dst_name] = dst.stat().st_size
    return sizes


if __name__ == "__main__":
    print(json.dumps(build_web_data(), ensure_ascii=False, indent=2))

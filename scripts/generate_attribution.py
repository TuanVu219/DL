"""Auto-generate ATTRIBUTION.md and data/credits.json (for the Alo Dai app Credits screen)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

TATOEBA_PHASE_A = Path("data/tatoeba_phase_a.json")
PHRASES_MAIN = Path("data/phrases.json")
ATTRIBUTION_OUT = Path("ATTRIBUTION.md")
CREDITS_JSON_OUT = Path("data/credits.json")

_TATOEBA_REF_RE = re.compile(r"tatoeba:vie=(\d+),cmn=(\d+)")


def generate_attribution(dataset_path: Path | None = None) -> tuple[Path, Path]:
    src_path = dataset_path
    if src_path is None:
        src_path = PHRASES_MAIN if PHRASES_MAIN.exists() else TATOEBA_PHASE_A
    if not src_path.exists():
        raise FileNotFoundError(f"No dataset found at {src_path}")

    data = json.loads(src_path.read_text(encoding="utf-8"))
    phrases = data.get("phrases", [])

    tatoeba_rows: list[dict] = []
    for p in phrases:
        src = p.get("source", {})
        ref = src.get("ref", "")
        if src.get("type") == "tatoeba" or "tatoeba:" in ref:
            m = _TATOEBA_REF_RE.search(ref)
            vie_id = m.group(1) if m else ""
            cmn_id = m.group(2) if m else ""
            tatoeba_rows.append(
                {
                    "phraseId": p["id"],
                    "sourceType": src.get("type", ""),
                    "tatoebaVieId": int(vie_id) if vie_id else None,
                    "tatoebaCmnId": int(cmn_id) if cmn_id else None,
                    "vieUrl": f"https://tatoeba.org/en/sentences/show/{vie_id}" if vie_id else None,
                    "cmnUrl": f"https://tatoeba.org/en/sentences/show/{cmn_id}" if cmn_id else None,
                    "author": src.get("author", ""),
                    "license": src.get("license", "CC BY 2.0 FR"),
                    "derivedFrom": src.get("derivedFrom"),
                }
            )

    now_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Write data/credits.json for the Alo Dai app Credits screen
    credits_payload = {
        "project": "Alo Đài",
        "generatedAt": now_iso,
        "datasetSource": src_path.as_posix(),
        "policy": {
            "shareAlikeExcluded": [
                "CC-CEDICT (CC BY-SA 4.0) — internal lookup only, NOT embedded in phrases.json",
                "Wikivoyage (CC BY-SA 4.0) — internal reference only, NOT embedded in phrases.json",
            ]
        },
        "datasets": [
            {
                "name": "Tatoeba (vie–cmn text sentences only, no audio)",
                "url": "https://tatoeba.org/en/downloads",
                "license": "CC BY 2.0 FR / CC0 1.0",
                "licenseUrl": "https://creativecommons.org/licenses/by/2.0/fr/",
                "sentenceCount": len(tatoeba_rows),
            }
        ],
        "tools": [
            {
                "name": "OpenCC (s2twp)",
                "license": "Apache-2.0",
                "url": "https://github.com/BYVoid/OpenCC",
            },
            {
                "name": "pypinyin",
                "license": "MIT",
                "url": "https://github.com/mozillazg/python-pinyin",
            },
        ],
        "tatoebaEntries": tatoeba_rows,
    }
    CREDITS_JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    CREDITS_JSON_OUT.write_text(
        json.dumps(credits_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 2. Write ATTRIBUTION.md
    lines: list[str] = [
        "# Ghi công nguồn dữ liệu (ATTRIBUTION)",
        "",
        f"> Tệp này (cùng `data/credits.json`) được sinh tự động bởi `scripts/generate_attribution.py` vào ngày **{now_date}** từ `{src_path.as_posix()}`.",
        "> Chi tiết kiểm tra điều khoản giấy phép xem tại [`docs/sources.md`](docs/sources.md).",
        "",
        "## 1. Nguồn dữ liệu mở đã sử dụng",
        "",
        "### Tatoeba (`vie–cmn`, chỉ văn bản — không dùng audio)",
        "- **Trang chính thức**: https://tatoeba.org/en/downloads",
        "- **Giấy phép**: Creative Commons Attribution 2.0 France (**CC BY 2.0 FR**, https://creativecommons.org/licenses/by/2.0/fr/) và một phần **CC0 1.0**.",
        f"- **Số câu sử dụng / tham chiếu từ Tatoeba**: **{len(tatoeba_rows)}**",
        "- **Tệp ghi công cho app**: `data/credits.json`",
        "",
        "### Nguồn KHÔNG nhúng vào `phrases.json` (ShareAlike)",
        "- **CC-CEDICT** (CC BY-SA 4.0) và **Wikivoyage** (CC BY-SA 4.0): chỉ tra cứu nội bộ, không nhúng vào dữ liệu phát hành.",
        "",
        "## 2. Công cụ mã nguồn mở",
        "",
        "- **OpenCC** (`opencc-python-reimplemented`, cấu hình `s2twp`): Apache License 2.0 — https://github.com/BYVoid/OpenCC",
        "- **pypinyin**: MIT License — https://github.com/mozillazg/python-pinyin",
        "",
        "## 3. Danh sách ghi công chi tiết từng câu Tatoeba",
        "",
        "| Phrase ID | Loại nguồn | Tatoeba `vie` ID | Tatoeba `cmn` ID | Tác giả (`vie`; `cmn`) | Giấy phép | Phái sinh (`derivedFrom`) |",
        "|---|---|---|---|---|---|---|",
    ]

    for row in tatoeba_rows:
        vie_link = (
            f"[{row['tatoebaVieId']}]({row['vieUrl']})"
            if row["tatoebaVieId"]
            else "-"
        )
        cmn_link = (
            f"[{row['tatoebaCmnId']}]({row['cmnUrl']})"
            if row["tatoebaCmnId"]
            else "-"
        )
        author_escaped = row["author"].replace("|", "\\|")
        derived = (row["derivedFrom"] or "-").replace("|", "\\|")
        lines.append(
            f"| `{row['phraseId']}` | `{row['sourceType']}` | {vie_link} | {cmn_link} | {author_escaped} | {row['license']} | {derived} |"
        )

    ATTRIBUTION_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ATTRIBUTION_OUT, CREDITS_JSON_OUT


if __name__ == "__main__":
    md_out, json_out = generate_attribution()
    print(f"Generated {md_out} and {json_out}")

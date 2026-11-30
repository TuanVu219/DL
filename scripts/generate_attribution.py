"""Auto-generate ATTRIBUTION.md from dataset files and verified sources."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

TATOEBA_PHASE_A = Path("data/tatoeba_phase_a.json")
PHRASES_MAIN = Path("data/phrases.json")
ATTRIBUTION_OUT = Path("ATTRIBUTION.md")

_TATOEBA_REF_RE = re.compile(r"tatoeba:vie=(\d+),cmn=(\d+)")


def generate_attribution(dataset_path: Path | None = None) -> Path:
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
                    "phrase_id": p["id"],
                    "source_type": src.get("type", ""),
                    "vie_id": vie_id,
                    "cmn_id": cmn_id,
                    "author": src.get("author", ""),
                    "license": src.get("license", "CC BY 2.0 FR"),
                }
            )

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines: list[str] = [
        "# Ghi công nguồn dữ liệu (ATTRIBUTION)",
        "",
        f"> Tệp này được sinh tự động bởi `scripts/generate_attribution.py` vào ngày **{now}** từ `{src_path.as_posix()}`.",
        "> Chi tiết kiểm tra điều khoản giấy phép xem tại [`docs/sources.md`](docs/sources.md).",
        "",
        "## 1. Nguồn dữ liệu mở đã sử dụng",
        "",
        "### Tatoeba (`vie–cmn`, chỉ văn bản — không dùng audio)",
        "- **Trang chính thức**: https://tatoeba.org/en/downloads",
        "- **Giấy phép**: Creative Commons Attribution 2.0 France (**CC BY 2.0 FR**, https://creativecommons.org/licenses/by/2.0/fr/) và một phần **CC0 1.0**.",
        f"- **Số câu sử dụng / tham chiếu từ Tatoeba**: **{len(tatoeba_rows)}**",
        "",
        "## 2. Công cụ mã nguồn mở",
        "",
        "- **OpenCC** (`opencc-python-reimplemented`, cấu hình `s2twp`): Apache License 2.0 — https://github.com/BYVoid/OpenCC",
        "- **pypinyin**: MIT License — https://github.com/mozillazg/python-pinyin",
        "",
        "## 3. Danh sách ghi công chi tiết từng câu Tatoeba",
        "",
        "| Phrase ID | Loại nguồn | Tatoeba `vie` ID | Tatoeba `cmn` ID | Tác giả (`vie`; `cmn`) | Giấy phép |",
        "|---|---|---|---|---|---|",
    ]

    for row in tatoeba_rows:
        vie_link = (
            f"[{row['vie_id']}](https://tatoeba.org/en/sentences/show/{row['vie_id']})"
            if row["vie_id"]
            else "-"
        )
        cmn_link = (
            f"[{row['cmn_id']}](https://tatoeba.org/en/sentences/show/{row['cmn_id']})"
            if row["cmn_id"]
            else "-"
        )
        author_escaped = row["author"].replace("|", "\\|")
        lines.append(
            f"| `{row['phrase_id']}` | `{row['source_type']}` | {vie_link} | {cmn_link} | {author_escaped} | {row['license']} |"
        )

    ATTRIBUTION_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ATTRIBUTION_OUT


if __name__ == "__main__":
    out = generate_attribution()
    print(f"Generated {out}")

"""Fetch official license pages directly from allowed domains and print short excerpts.

Strict domain allowlist enforced per user instructions.
"""

from __future__ import annotations

import json
import re
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ALLOWED_DOMAINS = (
    "tatoeba.org",
    "downloads.tatoeba.org",
    "mdbg.net",
    "www.mdbg.net",
    "commonvoice.mozilla.org",
    "en.wikivoyage.org",
    "wikivoyage.org",
    "data.gov.tw",
    "mol.gov.tw",
    "www.mol.gov.tw",
    "english.mol.gov.tw",
    "immigration.gov.tw",
    "www.immigration.gov.tw",
    "nhi.gov.tw",
    "www.nhi.gov.tw",
    "github.com",
    "raw.githubusercontent.com",
    "pypi.org",
)

TARGETS = [
    {
        "name": "Tatoeba Terms of Use",
        "url": "https://tatoeba.org/en/terms_of_use",
        "keywords": ["Creative Commons", "CC-BY", "CC BY", "CC0", "audio", "license"],
    },
    {
        "name": "Tatoeba Downloads",
        "url": "https://tatoeba.org/en/downloads",
        "keywords": ["Creative Commons", "CC BY", "CC-BY", "sentences", "links", "license"],
    },
    {
        "name": "CC-CEDICT (MDBG)",
        "url": "https://www.mdbg.net/chinese/dictionary?page=cc-cedict",
        "keywords": ["Creative Commons", "Attribution-ShareAlike", "CC BY-SA", "license"],
    },
    {
        "name": "Mozilla Common Voice Legal Terms",
        "url": "https://commonvoice.mozilla.org/en/terms",
        "keywords": ["CC0", "public domain", "Creative Commons", "license", "waive"],
    },
    {
        "name": "Mozilla Common Voice GitHub Legal Terms",
        "url": "https://raw.githubusercontent.com/common-voice/common-voice/main/web/locales/common-voice/en/pages/terms.ftl",
        "keywords": ["CC0", "public domain", "Creative Commons", "license", "dedicate"],
    },
    {
        "name": "Wikivoyage Chinese Phrasebook",
        "url": "https://en.wikivoyage.org/wiki/Chinese_phrasebook",
        "keywords": ["Creative Commons", "Attribution-ShareAlike", "CC BY-SA", "footer-info-copyright"],
    },
    {
        "name": "Wikivoyage Copyleft",
        "url": "https://en.wikivoyage.org/wiki/Wikivoyage:Copyleft",
        "keywords": ["Creative Commons", "Attribution-ShareAlike", "4.0", "3.0"],
    },
    {
        "name": "Taiwan Government Open Data License (data.gov.tw)",
        "url": "https://data.gov.tw/license",
        "keywords": ["政府資料開放授權條款", "Open Government Data License", "CC BY", "顯名", "授權"],
    },
    {
        "name": "Taiwan Ministry of Labor (mol.gov.tw)",
        "url": "https://www.mol.gov.tw/",
        "keywords": ["政府網站資料開放宣告", "開放", "著作權", "授權"],
    },
    {
        "name": "Taiwan Ministry of Labor English (english.mol.gov.tw)",
        "url": "https://english.mol.gov.tw/",
        "keywords": ["Open", "Government", "Copyright", "1955", "Declaration"],
    },
    {
        "name": "Taiwan National Immigration Agency (immigration.gov.tw)",
        "url": "https://www.immigration.gov.tw/",
        "keywords": ["政府網站資料開放宣告", "開放宣告", "授權"],
    },
    {
        "name": "Taiwan National Health Insurance Administration (nhi.gov.tw)",
        "url": "https://www.nhi.gov.tw/",
        "keywords": ["政府網站資料開放宣告", "開放宣告", "授權"],
    },
    {
        "name": "OpenCC License (GitHub)",
        "url": "https://raw.githubusercontent.com/BYVoid/OpenCC/master/LICENSE",
        "keywords": ["Apache License", "Version 2.0"],
    },
    {
        "name": "pypinyin License (GitHub)",
        "url": "https://raw.githubusercontent.com/mozillazg/python-pinyin/master/LICENSE.txt",
        "keywords": ["MIT License", "Permission is hereby granted"],
    },
]


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip = False
        self.chunks: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript"):
            self._skip = True
        if tag == "a":
            attr_map = dict(attrs)
            self._current_href = attr_map.get("href")
            self._current_link_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript"):
            self._skip = False
        if tag == "a" and self._current_href:
            text = " ".join(self._current_link_text).strip()
            if text:
                self.links.append((text, self._current_href))
            self._current_href = None
            self._current_link_text = []
        if tag in ("p", "div", "li", "h1", "h2", "h3", "br", "tr"):
            self.chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            cleaned = re.sub(r"\s+", " ", data).strip()
            if cleaned:
                self.chunks.append(cleaned)
                if self._current_href is not None:
                    self._current_link_text.append(cleaned)


def is_allowed(url: str) -> bool:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS)


def fetch_url(url: str, timeout: int = 20) -> tuple[int, str, str]:
    if not is_allowed(url):
        raise ValueError(f"Domain not in allowlist: {url}")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AloDai-DataPipeline/0.1 (license-verification; contact=local-dev)",
            "Accept-Language": "en-US,en;q=0.9,zh-TW;q=0.8",
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        final_url = resp.geturl()
        if not is_allowed(final_url):
            raise ValueError(f"Redirected outside allowlist: {final_url}")
        raw = resp.read()
        encoding = resp.headers.get_content_charset() or "utf-8"
        text = raw.decode(encoding, errors="replace")
        return resp.status, final_url, text


def extract_snippets(text: str, keywords: list[str], max_lines: int = 8) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    matched: list[str] = []
    seen: set[str] = set()
    for ln in lines:
        low = ln.lower()
        if any(kw.lower() in low for kw in keywords):
            snippet = ln[:350]
            if snippet not in seen:
                seen.add(snippet)
                matched.append(snippet)
            if len(matched) >= max_lines:
                break
    return matched


def main() -> None:
    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    results = []
    for target in TARGETS:
        entry: dict = {
            "name": target["name"],
            "url": target["url"],
            "checked_at": checked_at,
        }
        try:
            status, final_url, body = fetch_url(target["url"])
            entry["status"] = status
            entry["final_url"] = final_url
            if "<html" in body.lower() or "<body" in body.lower():
                parser = TextExtractor()
                parser.feed(body)
                plain = "\n".join(parser.chunks)
                # Also look for open-data / license links on gov homepages
                gov_links = [
                    {"text": t, "href": urllib.parse.urljoin(final_url, h)}
                    for t, h in parser.links
                    if any(
                        k in t.lower() or k in t
                        for k in ("開放宣告", "授權", "open", "license", "copyright", "terms")
                    )
                ][:10]
                entry["relevant_links"] = gov_links
            else:
                plain = body
            entry["snippets"] = extract_snippets(plain, target["keywords"])
            if not entry["snippets"]:
                entry["head"] = [ln.strip()[:250] for ln in plain.splitlines() if ln.strip()][:5]
        except Exception as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
        results.append(entry)

    out_path = Path("sources/license_check_raw.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in results:
        print(f"=== {r['name']} ===")
        print(f"URL: {r.get('final_url', r['url'])}")
        if "error" in r:
            print(f"ERROR: {r['error']}")
        else:
            print(f"STATUS: {r['status']}")
            for s in r.get("snippets", [])[:5]:
                print(f"  > {s}")
            if r.get("relevant_links"):
                print("  LINKS:")
                for lk in r["relevant_links"][:5]:
                    print(f"    - {lk['text']}: {lk['href']}")
        print()


if __name__ == "__main__":
    main()

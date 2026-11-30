"""Fetch detailed verbatim license excerpts from official pages on allowed domains."""

from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ALLOWED_DOMAINS = (
    "tatoeba.org",
    "downloads.tatoeba.org",
    "mdbg.net",
    "www.mdbg.net",
    "commonvoice.mozilla.org",
    "en.wikivoyage.org",
    "data.gov.tw",
    "mol.gov.tw",
    "www.mol.gov.tw",
    "english.mol.gov.tw",
    "immigration.gov.tw",
    "www.immigration.gov.tw",
    "nhi.gov.tw",
    "www.nhi.gov.tw",
    "github.com",
    "api.github.com",
    "raw.githubusercontent.com",
)


class PlainText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.skip = False
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._ltxt: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript"):
            self.skip = True
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._ltxt = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript"):
            self.skip = False
        if tag == "a" and self._href:
            self.links.append((" ".join(self._ltxt).strip(), self._href))
            self._href = None
            self._ltxt = []
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "br", "tr"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            s = re.sub(r"\s+", " ", data).strip()
            if s:
                self.parts.append(s)
                if self._href is not None:
                    self._ltxt.append(s)


def check_allowed(url: str) -> None:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if not any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS):
        raise ValueError(f"Disallowed domain: {url}")


def curl_get(url: str) -> tuple[int, str]:
    check_allowed(url)
    proc = subprocess.run(
        [
            "curl.exe",
            "-sS",
            "-L",
            "--max-time",
            "25",
            "-A",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AloDaiLicenseCheck/0.1",
            "-w",
            "\n__HTTP_CODE__:%{http_code}",
            url,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"curl failed ({proc.returncode}): {proc.stderr.strip()}")
    body, _, code_str = proc.stdout.rpartition("\n__HTTP_CODE__:")
    return int(code_str.strip()), body


def html_to_lines(html: str) -> tuple[list[str], list[tuple[str, str]]]:
    p = PlainText()
    p.feed(html)
    lines = [ln.strip() for ln in "\n".join(p.parts).splitlines() if ln.strip()]
    return lines, p.links


def main() -> None:
    out: dict = {}

    # 1. Tatoeba Terms of Use - license section
    code, html = curl_get("https://tatoeba.org/en/terms_of_use")
    lines, _ = html_to_lines(html)
    out["tatoeba_terms"] = {
        "status": code,
        "cc_lines": [
            ln for ln in lines
            if any(k in ln.lower() for k in ("cc by", "cc-by", "cc0", "creative commons", "licence", "license", "attribution"))
        ][:20],
    }

    # 2. Tatoeba Downloads - find exact cmn/vie/links export urls
    code, html = curl_get("https://tatoeba.org/en/downloads")
    lines, links = html_to_lines(html)
    out["tatoeba_downloads"] = {
        "status": code,
        "license_lines": [ln for ln in lines if any(k in ln.lower() for k in ("cc by", "cc0", "creative commons", "license", "sentences_detailed", "links"))][:20],
        "download_links": [
            {"text": t, "href": h} for t, h in links
            if any(k in h.lower() for k in ("downloads.tatoeba.org", "sentences", "links", "tar.bz2", "tsv"))
        ][:25],
    }

    # 3. data.gov.tw/license
    code, html = curl_get("https://data.gov.tw/license")
    lines, _ = html_to_lines(html)
    out["data_gov_tw"] = {
        "status": code,
        "key_lines": [
            ln for ln in lines
            if any(k in ln for k in ("政府資料開放授權條款", "無償", "非專屬", "顯名", "CC BY", "4.0", "著作財產權"))
        ][:15],
    }

    # 4. immigration.gov.tw open info announcement
    code, html = curl_get("https://www.immigration.gov.tw/6614/6673/15856/")
    lines, _ = html_to_lines(html)
    out["immigration_gov_tw"] = {
        "status": code,
        "key_lines": [
            ln for ln in lines
            if any(k in ln for k in ("政府網站資料開放宣告", "政府資料開放授權條款", "無償", "註明出處", "著作權"))
        ][:15],
    }

    # 5. mol.gov.tw & english.mol.gov.tw
    for key, url in [("mol_gov_tw", "https://www.mol.gov.tw/"), ("english_mol_gov_tw", "https://english.mol.gov.tw/")]:
        try:
            code, html = curl_get(url)
            lines, links = html_to_lines(html)
            open_links = [
                {"text": t, "href": urllib.parse.urljoin(url, h)}
                for t, h in links
                if any(k in t.lower() or k in t for k in ("開放宣告", "open", "copyright", "declaration", "授權"))
            ]
            out[key] = {"status": code, "open_links": open_links[:10]}
            # If open declaration link found, fetch it!
            for lk in open_links:
                if "開放宣告" in lk["text"] or "open" in lk["text"].lower():
                    c2, h2 = curl_get(lk["href"])
                    l2, _ = html_to_lines(h2)
                    out[key]["declaration_url"] = lk["href"]
                    out[key]["declaration_status"] = c2
                    out[key]["declaration_lines"] = [
                        ln for ln in l2
                        if any(k in ln.lower() or k in ln for k in ("授權", "open government", "license", "attribution", "註明出處", "無償", "copyright"))
                    ][:12]
                    break
        except Exception as e:
            out[key] = {"error": str(e)}

    # 6. nhi.gov.tw
    try:
        code, html = curl_get("https://www.nhi.gov.tw/")
        lines, links = html_to_lines(html)
        open_links = [
            {"text": t, "href": urllib.parse.urljoin("https://www.nhi.gov.tw/", h)}
            for t, h in links
            if any(k in t.lower() or k in t for k in ("開放宣告", "授權", "open", "copyright"))
        ]
        out["nhi_gov_tw"] = {"status": code, "open_links": open_links[:10]}
        for lk in open_links:
            if "開放宣告" in lk["text"]:
                c2, h2 = curl_get(lk["href"])
                l2, _ = html_to_lines(h2)
                out["nhi_gov_tw"]["declaration_url"] = lk["href"]
                out["nhi_gov_tw"]["declaration_status"] = c2
                out["nhi_gov_tw"]["declaration_lines"] = [
                    ln for ln in l2
                    if any(k in ln for k in ("授權", "註明出處", "無償", "著作權", "開放宣告"))
                ][:12]
                break
    except Exception as e:
        out["nhi_gov_tw"] = {"error": str(e)}

    # 7. Mozilla Common Voice legal terms via GitHub repo tree
    try:
        code, body = curl_get("https://api.github.com/repos/common-voice/common-voice/contents/web/public/legal")
        out["common_voice_github_legal"] = {"status": code, "body_preview": body[:600]}
    except Exception as e:
        out["common_voice_github_legal"] = {"error": str(e)}

    try:
        code, body = curl_get("https://raw.githubusercontent.com/common-voice/common-voice/main/docs/terms.md")
        out["common_voice_terms_md"] = {"status": code, "preview": body[:600]}
    except Exception as e:
        out["common_voice_terms_md"] = {"error": str(e)}

    try:
        code, body = curl_get("https://raw.githubusercontent.com/common-voice/common-voice/main/README.md")
        out["common_voice_readme"] = {
            "status": code,
            "cc_lines": [ln for ln in body.splitlines() if any(k in ln.lower() for k in ("cc0", "cc-0", "license", "public domain", "mozilla", "dataset"))][:15],
        }
    except Exception as e:
        out["common_voice_readme"] = {"error": str(e)}

    Path("sources/license_check_detail.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2)[:8000])


if __name__ == "__main__":
    main()

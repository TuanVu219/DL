"""Two-tier Taiwan Traditional Chinese normalizer and linter for Alo Dai.

Tier 1 — FORBIDDEN (severity="error"):
  - Simplified characters (OpenCC STCharacters.txt) & ambiguous simplified compounds.
  - Clear Mainland-only vocabulary (Spec 2.1 + unambiguous extended list).
  - Auto-replaced in normalize_to_taiwan(); HARD FAIL in lint_phrase_records().

Tier 2 — WARNING (severity="warning"):
  - Context-dependent terms or terms still occasionally used in Taiwan.
  - NEVER auto-replaced; NEVER fails pipeline; returned for review export.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from dataclasses import dataclass

import opencc


def _load_strict_simplified_chars() -> frozenset[str]:
    dict_dir = pathlib.Path(opencc.__file__).parent / "dictionary"
    st_path = dict_dir / "STCharacters.txt"
    ts_path = dict_dir / "TSCharacters.txt"

    simplified_keys: set[str] = set()
    traditional_vals: set[str] = set()

    if st_path.exists():
        for line in st_path.read_text(encoding="utf-8").splitlines():
            if not line or "\t" not in line:
                continue
            s_char, t_chars_str = line.split("\t", 1)
            if len(s_char) == 1:
                simplified_keys.add(s_char)
                for tc in t_chars_str.split():
                    if len(tc) == 1:
                        traditional_vals.add(tc)

    if ts_path.exists():
        for line in ts_path.read_text(encoding="utf-8").splitlines():
            if not line or "\t" not in line:
                continue
            t_char, _ = line.split("\t", 1)
            if len(t_char) == 1:
                traditional_vals.add(t_char)

    strict = simplified_keys - traditional_vals
    taiwan_allowed = {"台", "裡", "裏", "線", "麵", "為", "群", "峰"}
    return frozenset(strict - taiwan_allowed)


STRICT_SIMPLIFIED_CHARS: frozenset[str] = _load_strict_simplified_chars()

AMBIGUOUS_SIMPLIFIED_COMPOUNDS: dict[str, str] = {
    "里面": "裡面",
    "以后": "以後",
    "然后": "然後",
    "这里": "這裡",
    "那里": "那裡",
    "哪里": "哪裡",
    "怎么": "怎麼",
    "什么": "什麼",
    "头发": "頭髮",
    "面条": "麵條",
    "发现": "發現",
    "出发": "出發",
    "发票": "發票",
    "关系": "關係",
    "干什么": "做什麼 / 幹嘛",
    "之后": "之後",
    "后来": "後來",
    "最后": "最後",
    "后面": "後面",
}

# --- TIER 1 (FORBIDDEN): auto-replaced in normalize + HARD FAIL in lint ---
CORE_FORBIDDEN_VOCAB: dict[str, str] = {
    "出租车": "計程車",
    "出租車": "計程車",
    "地铁": "捷運",
    "地鐵": "捷運",
    "公交车": "公車",
    "公交車": "公車",
    "公共汽車": "公車",
    "外卖": "外送",
    "外賣": "外送",
    "视频": "影片",
    "視頻": "影片",
    "软件": "軟體",
    "軟件": "軟體",
    "硬件": "硬體",
    "信息": "資訊",
    "质量": "品質",
    "質量": "品質",
    "土豆": "馬鈴薯",
    "打印": "列印",
    "网络": "網路",
    "網絡": "網路",
    "鼠标": "滑鼠",
    "鼠標": "滑鼠",
    "手机": "手機",
    "酸奶": "優格",
    "方便面": "泡麵",
    "方便麵": "泡麵",
    "塑料袋": "塑膠袋",
    "打车": "叫車",
    "打車": "叫車",
    "房东": "房東",
    "租房": "租屋",
    "小区": "社區",
    "小區": "社區",
    "物业": "管理員",
    "物業": "管理員",
    "医保": "健保",
    "醫保": "健保",
    "居住证": "居留證",
    "居住證": "居留證",
    "身份证": "身分證",
    "身份證": "身分證",
    "银行卡": "金融卡",
    "銀行卡": "金融卡",
    "便利店": "便利商店",
    "充值": "儲值",
    "退税": "退稅",
    "快递": "宅配",
    "垃圾分类": "垃圾分類",
    "垃圾车": "垃圾車",
}

EXTENDED_FORBIDDEN_VOCAB: dict[str, str] = {
    # Transport (unambiguous)
    "摩托车": "機車",
    "摩托車": "機車",
    "电瓶车": "電動機車",
    "電瓶車": "電動機車",
    "打的": "搭計程車",
    "大巴": "客運",
    "驾驶证": "駕照",
    "駕駛證": "駕照",
    "立交桥": "交流道",
    "立交橋": "交流道",
    # Medical (unambiguous)
    "医保卡": "健保卡",
    "醫保卡": "健保卡",
    "创可贴": "OK繃",
    "創可貼": "OK繃",
    "挂点滴": "打點滴",
    "掛點滴": "打點滴",
    "输液": "打點滴",
    "輸液": "打點滴",
    "口腔科": "牙科",
    "卫生院": "診所",
    "衛生院": "診所",
    "B超": "超音波",
    # Housing (unambiguous)
    "空调": "冷氣",
    "空調": "冷氣",
    "卫生间": "廁所",
    "衛生間": "廁所",
    "煤气": "瓦斯",
    "煤氣": "瓦斯",
    "燃气": "瓦斯",
    "燃氣": "瓦斯",
    "宽带": "寬頻",
    "寬帶": "寬頻",
    "保洁": "清潔人員",
    "保潔": "清潔人員",
    "毛坯房": "毛胚屋",
    # Food & shopping (unambiguous)
    "服务员": "店員",
    "服務員": "店員",
    "买单": "結帳",
    "買單": "結帳",
    "小票": "明細",
    "收银台": "結帳櫃檯",
    "收銀台": "結帳櫃檯",
    "盒饭": "便當",
    "盒飯": "便當",
    "夜宵": "宵夜",
    "西红柿": "番茄",
    "西紅柿": "番茄",
    "菠萝": "鳳梨",
    "菠蘿": "鳳梨",
    "芝士": "起司",
    "黄油": "奶油",
    "黃油": "奶油",
    "三文鱼": "鮭魚",
    "三文魚": "鮭魚",
    "金枪鱼": "鮪魚",
    "金槍魚": "鮪魚",
    "牛油果": "酪梨",
    "冰激凌": "冰淇淋",
    "包邮": "免運",
    "包郵": "免運",
    # Work, documents, banking, tech (unambiguous)
    "工资": "薪水",
    "工資": "薪水",
    "社保": "勞健保",
    "公安局": "警察局",
    "公安": "警察",
    "暂住证": "居留證",
    "暫住證": "居留證",
    "户口本": "戶口名簿",
    "戶口本": "戶口名簿",
    "居委会": "里長辦公室",
    "居委會": "里長辦公室",
    "取钱": "領錢",
    "取錢": "領錢",
    "取款机": "提款機",
    "取款機": "提款機",
    "储蓄卡": "金融卡",
    "儲蓄卡": "金融卡",
    "充电宝": "行動電源",
    "充電寶": "行動電源",
    "短信": "簡訊",
    "话费": "電話費",
    "話費": "電話費",
    "优盘": "隨身碟",
    "優盤": "隨身碟",
    "U盘": "隨身碟",
    "U盤": "隨身碟",
    "笔记本电脑": "筆電",
    "筆記本電腦": "筆電",
    "数码": "數位",
    "數碼": "數位",
    "邮箱": "電子信箱",
    "郵箱": "電子信箱",
    "博客": "部落格",
    "评论区": "留言區",
    "評論區": "留言區",
    # Erhua / Beijing colloquialisms
    "哪儿": "哪裡",
    "哪兒": "哪裡",
    "这儿": "這裡",
    "這兒": "這裡",
    "那儿": "那裡",
    "那兒": "那裡",
    "一点儿": "一點",
    "一點兒": "一點",
    "一会儿": "一下",
    "一會兒": "一下",
    "没事儿": "沒關係",
    "沒事兒": "沒關係",
    "哥们": "朋友",
    "哥們": "朋友",
}

FORBIDDEN_VOCAB: dict[str, str] = {**CORE_FORBIDDEN_VOCAB, **EXTENDED_FORBIDDEN_VOCAB}

# --- TIER 2 (WARNING): NEVER auto-replaced; flagged for human review only ---
WARNING_VOCAB: dict[str, str] = {
    "公積金": "勞退（僅供參考，制度不同不可直接代換）",
    "五險一金": "勞健保（大陸制度名詞，請依台灣語境改寫）",
    "動車": "高鐵 / 火車（依車型確認，非絕對同義）",
    "司機師傅": "司機先生 / 司機大哥",
    "早上好": "早安（台灣較常用早安）",
    "大夫": "醫生 / 醫師（台灣口語偶見大夫）",
    "住院部": "病房（部分台灣醫院仍用住院部）",
    "保安": "警衛 / 保全（注意地名如保安宮不可亂改）",
    "米飯": "白飯（點餐常用白飯，但米飯在台灣亦通用）",
    "站台": "月台（注意站台另有「上台助陣」之意）",
}

_SORTED_FORBIDDEN_KEYS: tuple[str, ...] = tuple(
    sorted(FORBIDDEN_VOCAB.keys(), key=len, reverse=True)
)
_SORTED_WARNING_KEYS: tuple[str, ...] = tuple(
    sorted(WARNING_VOCAB.keys(), key=len, reverse=True)
)
_SORTED_AMBIGUOUS_KEYS: tuple[str, ...] = tuple(
    sorted(AMBIGUOUS_SIMPLIFIED_COMPOUNDS.keys(), key=len, reverse=True)
)

_OPENCC_S2TWP = opencc.OpenCC("s2twp")
_SLOT_PATTERN = re.compile(r"\{[a-z0-9_]+\}")


@dataclass(frozen=True)
class LintViolation:
    rule: str         # "simplified_char" | "simplified_compound" | "mainland_vocab" | "taiwan_vocab_warning"
    found: str
    suggestion: str
    severity: str = "error"   # "error" (Tier 1 FORBIDDEN) | "warning" (Tier 2 WARNING)
    field: str = "zh"
    phrase_id: str = ""


class TaiwanLintError(RuntimeError):
    """Raised when Tier 1 (FORBIDDEN) Taiwan Traditional Chinese lint fails."""


def _strip_slots(text: str) -> str:
    return _SLOT_PATTERN.sub("", text)


def normalize_to_taiwan(text: str) -> str:
    """Convert Simplified Chinese to Taiwan Traditional using OpenCC s2twp + Tier 1 FORBIDDEN rules.

    Does NOT auto-replace Tier 2 WARNING terms. Preserves {slot} placeholders.
    """
    if not text:
        return text

    slots: list[str] = []

    def _save_slot(m: re.Match[str]) -> str:
        slots.append(m.group(0))
        return f"__SLOT{len(slots) - 1}__"

    protected = _SLOT_PATTERN.sub(_save_slot, text)
    converted = _OPENCC_S2TWP.convert(protected)

    for bad in _SORTED_FORBIDDEN_KEYS:
        if bad in converted:
            converted = converted.replace(bad, FORBIDDEN_VOCAB[bad])

    for bad in _SORTED_AMBIGUOUS_KEYS:
        if bad in converted:
            converted = converted.replace(bad, AMBIGUOUS_SIMPLIFIED_COMPOUNDS[bad].split(" / ")[0])

    for i, slot in enumerate(slots):
        converted = converted.replace(f"__SLOT{i}__", slot)
    return converted


def lint_taiwan_text(
    text: str,
    field: str = "zh",
    phrase_id: str = "",
    include_warnings: bool = True,
) -> list[LintViolation]:
    """Check a Chinese text string for Tier 1 errors and optional Tier 2 warnings."""
    violations: list[LintViolation] = []
    clean = _strip_slots(text)

    # 1. Tier 1: strict simplified-only characters
    seen_chars: set[str] = set()
    for ch in clean:
        if ch in STRICT_SIMPLIFIED_CHARS and ch not in seen_chars:
            seen_chars.add(ch)
            violations.append(
                LintViolation(
                    rule="simplified_char",
                    found=ch,
                    suggestion=_OPENCC_S2TWP.convert(ch),
                    severity="error",
                    field=field,
                    phrase_id=phrase_id,
                )
            )

    # 2. Tier 1: ambiguous simplified compounds
    for bad in _SORTED_AMBIGUOUS_KEYS:
        if bad in clean:
            violations.append(
                LintViolation(
                    rule="simplified_compound",
                    found=bad,
                    suggestion=AMBIGUOUS_SIMPLIFIED_COMPOUNDS[bad],
                    severity="error",
                    field=field,
                    phrase_id=phrase_id,
                )
            )

    # 3. Tier 1: forbidden mainland vocabulary
    matched_spans: list[tuple[int, int]] = []
    for bad in _SORTED_FORBIDDEN_KEYS:
        start = 0
        while True:
            idx = clean.find(bad, start)
            if idx == -1:
                break
            end = idx + len(bad)
            if not any(s <= idx and end <= e for s, e in matched_spans):
                matched_spans.append((idx, end))
                violations.append(
                    LintViolation(
                        rule="mainland_vocab",
                        found=bad,
                        suggestion=FORBIDDEN_VOCAB[bad],
                        severity="error",
                        field=field,
                        phrase_id=phrase_id,
                    )
                )
            start = end

    # 4. Tier 2: warning-only vocabulary (never auto-replaced, never fails build)
    if include_warnings:
        for warn_term in _SORTED_WARNING_KEYS:
            if warn_term in clean:
                violations.append(
                    LintViolation(
                        rule="taiwan_vocab_warning",
                        found=warn_term,
                        suggestion=WARNING_VOCAB[warn_term],
                        severity="warning",
                        field=field,
                        phrase_id=phrase_id,
                    )
                )

    return violations


def lint_phrase_records(
    records: list[dict],
    fail_on_error: bool = True,
) -> tuple[list[LintViolation], list[LintViolation]]:
    """Lint all phrase records (zh and replies[*].zh).

    Returns (errors, warnings). Raises TaiwanLintError ONLY on Tier 1 errors if fail_on_error.
    """
    errors: list[LintViolation] = []
    warnings: list[LintViolation] = []
    for rec in records:
        pid = str(rec.get("id", ""))
        zh = str(rec.get("zh", ""))
        for v in lint_taiwan_text(zh, field="zh", phrase_id=pid, include_warnings=True):
            (errors if v.severity == "error" else warnings).append(v)
        for idx, rep in enumerate(rec.get("replies", []) or []):
            rzh = str(rep.get("zh", ""))
            for v in lint_taiwan_text(
                rzh, field=f"replies[{idx}].zh", phrase_id=pid, include_warnings=True
            ):
                (errors if v.severity == "error" else warnings).append(v)

    if errors and fail_on_error:
        sample = "; ".join(
            f"[{v.phrase_id}:{v.field}] {v.rule} '{v.found}' -> '{v.suggestion}'"
            for v in errors[:10]
        )
        raise TaiwanLintError(
            f"Taiwan lint FAILED with {len(errors)} Tier-1 violation(s): {sample}"
        )
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: python -m scripts.taiwan_lint <phrases.json>")
        return 2
    path = pathlib.Path(args[0])
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data["phrases"] if isinstance(data, dict) and "phrases" in data else data
    try:
        _, warnings = lint_phrase_records(records, fail_on_error=True)
        print(
            f"PASS: 0 Tier-1 errors, {len(warnings)} Tier-2 warning(s) across {len(records)} phrases."
        )
        for w in warnings[:20]:
            print(f"  WARN [{w.phrase_id}:{w.field}] '{w.found}' -> {w.suggestion}")
        return 0
    except TaiwanLintError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

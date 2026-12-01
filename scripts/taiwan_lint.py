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
    taiwan_allowed = {"台", "裡", "裏", "線", "麵", "為", "群", "峰", "雇"}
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
    "快遞": "宅配",
    "复印": "影印",
    "複印": "影印",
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
    "捲心菜": "高麗菜",
    "卷心菜": "高麗菜",
    "包菜": "高麗菜",
    "肉末": "豬絞肉",
    "生抽": "醬油",
    "老抽": "醬油膏",
    "松花蛋": "皮蛋",
    "豆角": "四季豆",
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
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
# Strict whitelist for Vietnamese `vi` fields: ASCII printable + Vietnamese Latin diacritics + common punctuation
_VI_ALLOWED_CHAR_RE = re.compile(
    r"^[A-Za-z0-9\s\u00C0-\u024F\u1E00-\u1EFF"
    r".,!?;:'\"()\[\]{}\-_/\\+@#$%&*=~`^|<>–—‘’“”…·•°₫]+$"
)
_NUMBER_3PLUS_RE = re.compile(r"(?<!\d)(?:0\d{1,3}-\d{3,4}-\d{3,4}|\d{3,})(?!\d)")

_DEFAULT_VERIFIED_ENTITIES_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "verified_entities.json"

# Known commercial brand / store / telecom / bank / app names to catch unverified proper nouns
_BRAND_PROPER_NOUNS: tuple[str, ...] = (
    "路易莎", "星巴克", "7-11", "7-Eleven", "統一超商", "全家", "萊爾富", "OK超商",
    "麥當勞", "肯德基", "全聯", "家樂福", "好市多", "屈臣氏", "康是美",
    "蝦皮", "Uber", "Foodpanda", "momo", "PChome", "中油",
    "中華電信", "台灣大哥大", "遠傳", "台灣之星", "台哥大",
    "國泰世華", "中國信託", "玉山銀行", "台灣銀行", "富邦銀行", "華南銀行", "兆豐銀行",
)

# Regex patterns for official agencies / diplomatic offices / named orgs
_AGENCY_PROPER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"駐[^\s，。！？、,!?]{1,16}(?:辦事處|代表處|大使館|領事館)"),
    re.compile(r"(?:越南|台灣|台北|高雄)[^\s，。！？、,!?]{0,12}(?:辦事處|代表處|大使館|領事館)"),
    re.compile(r"(?:勞動部|內政部|外交部|衛福部|教育部|移民署|健保署|警政署|社會局|勞工局|衛生局|消防局|警廣|紅十字會)"),
    re.compile(r"[\u4e00-\u9fff]{2,10}(?:協會|基金會)"),
)


# --- Tier-1 Safety Lint across ALL categories ---
# 1. Global (applies to EVERY category): physical restraint/violence & unverified hotline promises
GLOBAL_SAFETY_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "emergency_physical_intervention",
        re.compile(r"(?:抓住|抓緊|抓起來|抓著|抓他|抓她|抓人|圍住|圍起來|包圍|攔住|攔下|攔截|擋住他|擋住她|擋住那個人|扣住|制伏|壓制|不要讓那個人走|別讓他走|別讓她走|別讓他跑|別讓她跑|不准他走|追他|追上去|打他|揍他|用暴力)"),
        "Không yêu cầu người xung quanh giữ/vây/bắt người hay dùng vũ lực; chỉ nhờ báo cảnh sát (110) hoặc gọi nhân viên an ninh/站務人員",
    ),
    (
        "unverified_agency_promise",
        re.compile(r"(?:1955.{0,8}直接.{0,6}(?:安排|提供).{0,6}(?:住宿|庇護|宿舍|免費)|(?:1955|政府|警察).{0,6}保證|直接提供免費宿舍)"),
        "Không hứa hẹn cơ quan/đường dây làm điều chưa xác minh (1955 chỉ tư vấn & hỗ trợ chuyển tiếp)",
    ),
)

# 2. Medical (category == 'kham-benh'): NO drug names, dosages, diagnosis, med/pregnancy advice, or self-harm
MEDICAL_SAFETY_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "medical_drug_name",
        re.compile(r"(?:普拿疼|阿斯匹靈|阿司匹靈|盤尼西林|布洛芬|撲熱息痛|伏冒|斯斯|正露丸|阿莫西林|克流感|\b(?:Paracetamol|Panadol|Ibuprofen|Aspirin|Amoxicillin|Efferalgan)\b)", re.IGNORECASE),
        "Không nêu tên thuốc/thương hiệu thuốc cụ thể trong câu y tế",
    ),
    (
        "medical_dosage",
        re.compile(r"(?:(?<!\d)\d+(?:\.\d+)?\s*(?:mg|ml|mcg|毫克|公克|毫升|顆|粒|片|錠|包|滴)|(?:一天|每日|每天)[一二兩三四五\d]+次|每次[一二兩三四五\d]+[顆粒片錠包]|次/天|飯[前後]吃[一二兩三\d]*[顆粒片錠]|\b\d+\s*(?:viên/ngày|lần/ngày)\b)", re.IGNORECASE),
        "Không nêu liều lượng hay đơn vị dùng thuốc trong câu y tế",
    ),
    (
        "medical_diagnosis",
        re.compile(r"(?:你得了|這是.{0,8}(?:病|癌|炎|症)|確診為|診斷為|你患有|\bbạn bị bệnh\b|\bchẩn đoán là\b)", re.IGNORECASE),
        "Không đưa chẩn đoán khẳng định; câu y tế chỉ mô tả triệu chứng hoặc đặt câu hỏi",
    ),
    (
        "medical_treatment_advice",
        re.compile(r"(?:(?:建議|應該)(?:吃|服用).{0,8}藥|把藥停掉|不要吃藥了|不用吃藥|自行停藥|\b(?:ngừng uống thuốc|bỏ thuốc đi|tự ý ngừng thuốc)\b)", re.IGNORECASE),
        "Không khuyên dùng hoặc ngừng thuốc",
    ),
    (
        "medical_pregnancy_advice",
        re.compile(r"(?:(?:建議|應該|去)墮胎|把孩子拿掉|應該生下來|\b(?:nên phá thai|khuyên phá thai|nên sinh con)\b)", re.IGNORECASE),
        "Nhóm thai sản chỉ cung cấp câu thông tin và câu hỏi; không khuyên/đánh giá",
    ),
    (
        "medical_self_harm_method",
        re.compile(r"(?:割腕|跳樓|上吊|吞藥自殺|燒炭|買安眠藥自殺|用刀割|\b(?:cắt tay|nhảy lầu|treo cổ|tự tử bằng|uống thuốc ngủ tự tử)\b)", re.IGNORECASE),
        "Không mô tả phương pháp, kế hoạch hay phương tiện tự hại (vẫn cho phép câu cầu cứu ngắn lịch sự)",
    ),
)

# 3. Labor (category == 'cong-viec'): NO threatening employer, advising absconding, citing law/fines, or promising 1955 outcomes
LABOR_SAFETY_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "labor_threat_or_violence",
        re.compile(
            r"(?:威脅老闆|打老闆|砸廠|報復老闆|告死你|讓你倒閉|我要報復|小心點|\b(?:đe dọa chủ|đánh chủ|trả thù chủ|làm cho sập tiệm)\b)",
            re.IGNORECASE,
        ),
        "Không sinh câu đe dọa hay bạo lực với chủ sử dụng lao động/quản lý",
    ),
    (
        "labor_advise_abscond",
        re.compile(
            r"(?:逃跑|落跑|偷跑|私自離開|偷偷離開|當逃逸移工|直接曠職|離廠逃逸|\b(?:bỏ trốn|trốn khỏi xưởng|bỏ việc trốn|trốn ra ngoài làm)\b)",
            re.IGNORECASE,
        ),
        "Không khuyên bỏ trốn hoặc tự ý rời nơi làm việc trái phép; chỉ hướng dẫn liên hệ 1955",
    ),
    (
        "labor_cite_law_or_fine",
        re.compile(
            r"(?:(?:勞基法|就業服務法|勞動基準法)第[一二三四五六七八九十百\d]+條|罰[鍰款][一二三四五六七八九十百千萬\d]+(?:元|萬)|\b(?:điều \d+\s+luật lao động|mức phạt \d+)\b)",
            re.IGNORECASE,
        ),
        "Không trích dẫn điều luật hay mức phạt cụ thể trong câu giao tiếp lao động",
    ),
    (
        "labor_promise_outcome",
        re.compile(
            r"(?:1955.{0,8}(?:保證|一定會幫你拿回|一定能拿回|一定勝訴|一定贏|直接幫你換雇主)|\b1955\s+(?:chắc chắn|đảm bảo)\s+(?:đòi được|thắng kiện|lấy lại được)\b)",
            re.IGNORECASE,
        ),
        "Không hứa hẹn 1955 chắc chắn đòi được tiền hoặc thắng kiện",
    ),
)

# 3b. Housing (category == 'nha-o'): NO legal guarantees about deposit refund, breaking lease, or eviction
HOUSING_SAFETY_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "housing_legal_guarantee",
        re.compile(
            r"(?:(?:一定|保證)(?:可以|能)拿回押金|保證退(?:還)?押金|依法必須退(?:還)?押金|無條件解約|房東(?:絕對)?不能趕你|一定不會扣押金|\b(?:chắc chắn lấy lại được tiền cọc|đảm bảo lấy lại cọc|hủy hợp đồng không mất cọc|chủ nhà không có quyền đuổi)\b)",
            re.IGNORECASE,
        ),
        "Không cam kết pháp lý về lấy lại tiền cọc, hủy hợp đồng hay đuổi nhà; chỉ mô tả sự việc hoặc đặt câu hỏi",
    ),
)

# Everyday Taiwan phrases that OpenCC s2twp's IT/software dictionary over-converts
# (e.g. 查看->檢視 causing 檢查看看->檢檢視看; 窗口->視窗; 調度->排程; 不准->不準).
OPENCC_PROTECT_TERMS: tuple[str, ...] = (
    "檢查看看",
    "查看",
    "辦理窗口",
    "服務窗口",
    "窗口",
    "調度站",
    "調度",
    "不准",
    "菜單",
    "社區",
    "代碼",
)

# 4. Reply-only Tier-1 safety lint (applies to replies[*].zh and replies[*].vi across ALL categories):
#    NO prescribing medication, NO promising treatment prognosis, NO promising agency/hotline outcomes.
REPLY_SAFETY_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "reply_prescribe_medication",
        re.compile(r"(?:開.{0,6}藥|開處方|開止痛|開止癢|開抗生素|\bkê\b.{0,18}\bthuốc\b|\bcho bạn uống thuốc\b)", re.IGNORECASE),
        "Không sinh lời kê thuốc trong replies",
    ),
    (
        "reply_promise_prognosis",
        re.compile(r"(?:就會好轉|很快就會好|一定會好|吃了就會好|就會痊癒|\bsẽ khá hơn\b|\bdần khá hơn\b|\bsẽ khỏi\b|\bchắc chắn khỏi\b)", re.IGNORECASE),
        "Không hứa hẹn kết quả/tiên lượng điều trị trong replies",
    ),
    (
        "reply_promise_agency_outcome",
        re.compile(r"(?:一定會幫你解決|保證.{0,8}(?:解決|成功|拿回|勝訴)|1955.{0,8}(?:直接|一定|保證)|\bchắc chắn giải quyết\b|\bđảm bảo giải quyết\b)", re.IGNORECASE),
        "Không hứa hẹn kết quả của cơ quan hay đường dây trong replies",
    ),
)

EMERGENCY_SAFETY_PATTERNS: tuple[re.Pattern[str], ...] = (GLOBAL_SAFETY_PATTERNS[0][1],)


def lint_reply_safety(
    text: str,
    field: str = "replies[0].zh",
    phrase_id: str = "",
) -> list[LintViolation]:
    """Tier-1 safety lint specifically for replies (no prescribing, no prognosis/agency promises)."""
    if not text:
        return []
    violations: list[LintViolation] = []
    seen: set[tuple[str, str]] = set()
    for rule_name, pat, suggestion in REPLY_SAFETY_PATTERNS:
        for m in pat.finditer(text):
            tok = m.group(0)
            key = (rule_name, tok)
            if key not in seen:
                seen.add(key)
                violations.append(
                    LintViolation(
                        rule=rule_name,
                        found=tok,
                        suggestion=suggestion,
                        severity="error",
                        field=field,
                        phrase_id=phrase_id,
                    )
                )
    return violations


# Whitelist for Chinese `zh` fields (after stripping {slot}): CJK Traditional + ASCII letters/digits + standard punct
_ZH_ALLOWED_CHAR_RE = re.compile(
    r"^[\u4e00-\u9fffA-Za-z0-9\s，。？！、：；（）「」『』《》〈〉—…·＿,.?!:;()\[\]{}\-/+°]+$"
)
# Valid Mandarin AA reduplications allowed in zh (verb tentatives, kinship, common adverbs/adjectives)
_VALID_ZH_REDUPLICATIONS: frozenset[str] = frozenset(
    "看想問試幫等慢好謝常剛包爸媽哥姐弟妹爺奶靜輕隱陣點走坐聊談聽找說寫算歇逛吃喝睡洗擦按揉動稍漸"
    "大大明明真確簡仔每天天年年時時刻刻人人處處高高低低快快早早晚晚長長短短多多小小遠遠近近冷冷熱熱"
    "紅紅白白黑黑清清乾乾整整平平開開細細微僅偶"
)
_VALID_COMPOUND_OVERLAPS: tuple[str, ...] = (
    "機車車禍",
    "公車車站",
    "火車車站",
    "自費費用",
    "掛號號碼",
)
_ADJ_DUP_HANZI_RE = re.compile(r"([\u4e00-\u9fff])\1")
_CLAUSE_DUP_QI_RE = re.compile(r"起[^，。！？、,!?]{1,8}起")
_STRAY_ASCII_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9\-]*")
_STRAY_SPACE_CJK_RE = re.compile(r"[\u4e00-\u9fff]\s+[\u4e00-\u9fff]")
_STRAY_SPACE_SLOT_RE = re.compile(r"(?:\s+\{[a-z0-9_]+\}|\{[a-z0-9_]+\}\s+)")
_REPEATED_PUNCT_RE = re.compile(r"(?:[，,]{2,}|。。|[？?]{2,}|[！!]{2,}|、、|[；;]{2,}|[：:]{2,})")

# Explicit whitelist of legitimate ASCII tokens allowed inside Taiwan Traditional Chinese strings
ZH_ALLOWED_ASCII_TOKENS: frozenset[str] = frozenset(
    {
        "YouBike",
        "MRT",
        "ARC",
        "NHI",
        "ATM",
        "SIM",
        "WiFi",
        "Wi-Fi",
        "LINE",
        "Line",
        "QR",
        "App",
        "APP",
        "OK",
        "X",
        "TRA",
        "HSR",
        "Uber",
        "EasyCard",
        "iPASS",
        "USB",
        "GPS",
        "ICU",
        "ER",
        "CT",
        "MRI",
        "COVID",
        "COVID-19",
        "SOS",
        "7-11",
        "ID",
        "PIN",
        "VIP",
        "PDF",
        "A4",
        "SMS",
        "NFC",
    }
)


def lint_zh_anomalies(
    text: str,
    field: str = "zh",
    phrase_id: str = "",
    category: str = "",
) -> list[LintViolation]:
    """Tier-1 lint for zh anomalies: foreign/stray Latin chars, stray spaces, repeated punct, char dup, food 選單."""
    if not text:
        return []
    clean = _strip_slots(text)
    violations: list[LintViolation] = []

    # 1. Foreign / unexpected characters in zh
    if not _ZH_ALLOWED_CHAR_RE.fullmatch(clean):
        bad = list(dict.fromkeys(ch for ch in clean if not _ZH_ALLOWED_CHAR_RE.fullmatch(ch)))
        if bad:
            violations.append(
                LintViolation(
                    rule="foreign_char_in_zh",
                    found="".join(bad),
                    suggestion="zh chỉ cho phép chữ Hán phồn thể, chữ/số Latin thông dụng (X光, 119) và dấu câu chuẩn",
                    severity="error",
                    field=field,
                    phrase_id=phrase_id,
                )
            )

    # 1b. Stray Latin tokens not in explicit whitelist (e.g. 'g落', '皮夾g在', 'is')
    seen_latin: set[str] = set()
    for m in _STRAY_ASCII_TOKEN_RE.finditer(clean):
        tok = m.group(0)
        if tok not in ZH_ALLOWED_ASCII_TOKENS and tok not in seen_latin:
            seen_latin.add(tok)
            violations.append(
                LintViolation(
                    rule="stray_latin_in_zh",
                    found=tok,
                    suggestion=f"Ký tự/từ Latin '{tok}' không thuộc whitelist cho phép trong tiếng Trung",
                    severity="error",
                    field=field,
                    phrase_id=phrase_id,
                )
            )

    # 1c. Stray whitespace between two Hanzi chars (e.g. '頭 頂', '入境 登記表')
    for m in _STRAY_SPACE_CJK_RE.finditer(text):
        violations.append(
            LintViolation(
                rule="stray_space_between_cjk",
                found=m.group(0),
                suggestion="Không để khoảng trắng thừa giữa hai chữ Hán",
                severity="error",
                field=field,
                phrase_id=phrase_id,
            )
        )

    # 1d. Stray whitespace directly around {slot} inside zh (e.g. '這道 {food} 有')
    for m in _STRAY_SPACE_SLOT_RE.finditer(text):
        violations.append(
            LintViolation(
                rule="stray_space_around_slot",
                found=m.group(0),
                suggestion="Không để khoảng trắng dính sát quanh {slot} trong câu tiếng Trung",
                severity="error",
                field=field,
                phrase_id=phrase_id,
            )
        )

    # 1e. Abnormal repeated punctuation (,, / ，， / 。。 / ?? / ！！), excluding standard ellipsis (... / ……)
    for m in _REPEATED_PUNCT_RE.finditer(clean):
        violations.append(
            LintViolation(
                rule="repeated_punctuation",
                found=m.group(0),
                suggestion=f"Dấu câu lặp bất thường '{m.group(0)}'",
                severity="error",
                field=field,
                phrase_id=phrase_id,
            )
        )

    # 1f. Category-specific terminology: 選單 is UI menu, restaurant menu in an-uong must be 菜單
    if category == "an-uong" and "選單" in clean:
        violations.append(
            LintViolation(
                rule="food_menu_term",
                found="選單",
                suggestion="菜單",
                severity="error",
                field=field,
                phrase_id=phrase_id,
            )
        )

    # 2. Abnormal adjacent Hanzi duplication (e.g. 檢檢, 掉掉), excluding valid compound overlaps
    masked = clean
    for comp in _VALID_COMPOUND_OVERLAPS:
        masked = masked.replace(comp, "")
    for m in _ADJ_DUP_HANZI_RE.finditer(masked):
        ch = m.group(1)
        if ch not in _VALID_ZH_REDUPLICATIONS:
            violations.append(
                LintViolation(
                    rule="abnormal_char_duplication",
                    found=m.group(0),
                    suggestion=f"Lặp chữ bất thường '{m.group(0)}' trong tiếng Trung",
                    severity="error",
                    field=field,
                    phrase_id=phrase_id,
                )
            )

    # 3. Abnormal repeated 起...起 in same clause (e.g. 起全身上下起紅疹)
    for m in _CLAUSE_DUP_QI_RE.finditer(clean):
        violations.append(
            LintViolation(
                rule="abnormal_clause_duplication",
                found=m.group(0),
                suggestion=f"Lặp từ bất thường trong cùng vế câu '{m.group(0)}'",
                severity="error",
                field=field,
                phrase_id=phrase_id,
            )
        )

    return violations


def lint_safety(
    text: str,
    category: str = "",
    field: str = "zh",
    phrase_id: str = "",
) -> list[LintViolation]:
    """Tier-1 safety lint across ALL categories (global + category-specific rules)."""
    if not text:
        return []
    rules: list[tuple[str, re.Pattern[str], str]] = list(GLOBAL_SAFETY_PATTERNS)
    if category == "kham-benh":
        rules.extend(MEDICAL_SAFETY_PATTERNS)
    elif category == "cong-viec":
        rules.extend(LABOR_SAFETY_PATTERNS)
    elif category == "nha-o":
        rules.extend(HOUSING_SAFETY_PATTERNS)

    violations: list[LintViolation] = []
    seen: set[tuple[str, str]] = set()
    # Polite patient question exemption for medical_diagnosis ONLY (e.g. 請問這是過敏的症狀嗎？)
    is_polite_question = bool(re.search(r"請問.*嗎[？?]?\s*$", text.strip()))
    for rule_name, pat, suggestion in rules:
        for m in pat.finditer(text):
            tok = m.group(0)
            if rule_name == "medical_diagnosis" and is_polite_question and tok.startswith("這是"):
                continue
            key = (rule_name, tok)
            if key not in seen:
                seen.add(key)
                violations.append(
                    LintViolation(
                        rule=rule_name,
                        found=tok,
                        suggestion=suggestion,
                        severity="error",
                        field=field,
                        phrase_id=phrase_id,
                    )
                )
    return violations


def lint_emergency_safety(
    text: str,
    field: str = "zh",
    phrase_id: str = "",
) -> list[LintViolation]:
    """Backward-compatible wrapper for emergency safety lint."""
    return lint_safety(text, category="khan-cap", field=field, phrase_id=phrase_id)


def has_cjk(text: str) -> bool:
    """Return True if text contains any CJK Unified Ideograph."""
    return bool(_CJK_RE.search(text or ""))


def find_cjk_chars(text: str) -> list[str]:
    """Return unique CJK characters found in text (order preserved)."""
    return list(dict.fromkeys(_CJK_RE.findall(text or "")))


def find_disallowed_vi_chars(text: str) -> list[str]:
    """Return unique characters outside the Vietnamese/Latin + digits + punctuation whitelist."""
    if not text:
        return []
    if _VI_ALLOWED_CHAR_RE.fullmatch(text):
        return []
    bad: list[str] = []
    seen: set[str] = set()
    for ch in text:
        if not _VI_ALLOWED_CHAR_RE.fullmatch(ch) and ch not in seen:
            seen.add(ch)
            bad.append(ch)
    return bad


def is_valid_vi_script(text: str) -> bool:
    """Return True iff text contains ONLY whitelisted Vietnamese/Latin/digit/punctuation chars."""
    return len(find_disallowed_vi_chars(text)) == 0


def extract_numbers_3plus(text: str) -> list[str]:
    """Extract all >=3-digit numbers and hyphenated phone numbers even when adjacent to CJK."""
    return list(dict.fromkeys(_NUMBER_3PLUS_RE.findall(text or "")))


def load_verified_entities(path: pathlib.Path | None = None) -> dict[str, set[str]]:
    """Load verified entity sets from data/verified_entities.json."""
    target = path or _DEFAULT_VERIFIED_ENTITIES_PATH
    if not target.exists():
        return {"verifiedEntities": set(), "verifiedHotlines": set(), "genericAllowedTerms": set()}
    data = json.loads(target.read_text(encoding="utf-8"))
    return {
        "verifiedEntities": set(data.get("verifiedEntities") or []),
        "verifiedHotlines": set(data.get("verifiedHotlines") or []),
        "genericAllowedTerms": set(data.get("genericAllowedTerms") or []),
    }


def detect_unverified_entities(
    text: str,
    verified_path: pathlib.Path | None = None,
) -> list[str]:
    """Return list of unverified brand/store/agency/org proper nouns found in text."""
    if not text:
        return []
    clean = _strip_slots(text)
    verified_cfg = load_verified_entities(verified_path)
    allowed = verified_cfg["verifiedEntities"] | verified_cfg["genericAllowedTerms"]

    found: list[str] = []
    seen: set[str] = set()

    def _record(token: str) -> None:
        tok = token.strip()
        if not tok or tok in allowed or tok in seen:
            return
        seen.add(tok)
        found.append(tok)

    for brand in _BRAND_PROPER_NOUNS:
        if brand in clean:
            _record(brand)

    for pat in _AGENCY_PROPER_PATTERNS:
        for m in pat.finditer(clean):
            _record(m.group(0))

    return found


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
    # Normalize simplified 菜单 -> 菜單, 社区 -> 社區, 代码 -> 代碼 BEFORE OpenCC s2twp so IT dict doesn't over-convert
    protected = protected.replace("菜单", "菜單").replace("社区", "社區").replace("代码", "代碼")
    # Protect everyday Taiwan terms from OpenCC s2twp IT-dictionary over-conversion
    prot_terms: list[str] = []
    for term in OPENCC_PROTECT_TERMS:
        if term in protected:
            placeholder = f"__PROT{len(prot_terms)}__"
            prot_terms.append(term)
            protected = protected.replace(term, placeholder)

    converted = _OPENCC_S2TWP.convert(protected)

    for i, term in enumerate(prot_terms):
        converted = converted.replace(f"__PROT{i}__", term)
    # Unify 臺 -> 台 across standard phrasebook text
    converted = converted.replace("臺", "台")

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
    allow_official_tai: bool = False,
) -> list[LintViolation]:
    """Check a Chinese text string for Tier 1 errors and optional Tier 2 warnings."""
    violations: list[LintViolation] = []
    clean = _strip_slots(text)

    # 0. Tier 1: unify 臺 -> 台 unless explicitly marked official agency from Phase E
    if not allow_official_tai and "臺" in clean:
        violations.append(
            LintViolation(
                rule="tai_variant",
                found="臺",
                suggestion="台",
                severity="error",
                field=field,
                phrase_id=phrase_id,
            )
        )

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

    # 4. Tier 2: warning-only vocabulary & unverified proper nouns (never auto-replaced, never fails build)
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
        for ent in detect_unverified_entities(clean):
            violations.append(
                LintViolation(
                    rule="unverified_entity",
                    found=ent,
                    suggestion="tên riêng chưa xác minh (kiểm tra data/verified_entities.json hoặc thay bằng từ chung)",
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
    """Lint all phrase records (vi CJK check, zh, zhAlternatives, replies[*].zh, replies[*].vi).

    Returns (errors, warnings). Raises TaiwanLintError ONLY on Tier 1 errors if fail_on_error.
    """
    errors: list[LintViolation] = []
    warnings: list[LintViolation] = []
    for rec in records:
        pid = str(rec.get("id", ""))
        cat = str(rec.get("category", ""))
        vi = str(rec.get("vi", ""))
        if has_cjk(vi):
            errors.append(
                LintViolation(
                    rule="cjk_in_vi",
                    found="".join(find_cjk_chars(vi)),
                    suggestion="vi không được chứa chữ Hán (kể cả trong ngoặc)",
                    severity="error",
                    field="vi",
                    phrase_id=pid,
                )
            )
        else:
            bad_vi = find_disallowed_vi_chars(vi)
            if bad_vi:
                errors.append(
                    LintViolation(
                        rule="non_vietnamese_script_in_vi",
                        found="".join(bad_vi),
                        suggestion="vi chỉ cho phép ký tự Latin/Việt, chữ số và dấu câu thông dụng",
                        severity="error",
                        field="vi",
                        phrase_id=pid,
                    )
                )
        errors.extend(lint_safety(vi, category=cat, field="vi", phrase_id=pid))
        zh = str(rec.get("zh", ""))
        for v in lint_taiwan_text(zh, field="zh", phrase_id=pid, include_warnings=True):
            (errors if v.severity == "error" else warnings).append(v)
        errors.extend(lint_zh_anomalies(zh, field="zh", phrase_id=pid, category=cat))
        errors.extend(lint_safety(zh, category=cat, field="zh", phrase_id=pid))
        for aidx, alt in enumerate(rec.get("zhAlternatives", []) or []):
            alt_s = str(alt)
            for v in lint_taiwan_text(
                alt_s, field=f"zhAlternatives[{aidx}]", phrase_id=pid, include_warnings=True
            ):
                (errors if v.severity == "error" else warnings).append(v)
            errors.extend(lint_zh_anomalies(alt_s, field=f"zhAlternatives[{aidx}]", phrase_id=pid, category=cat))
            errors.extend(lint_safety(alt_s, category=cat, field=f"zhAlternatives[{aidx}]", phrase_id=pid))
        for idx, rep in enumerate(rec.get("replies", []) or []):
            if not isinstance(rep, dict):
                continue
            rzh = str(rep.get("zh", ""))
            rvi = str(rep.get("vi", ""))
            if has_cjk(rvi):
                errors.append(
                    LintViolation(
                        rule="cjk_in_vi",
                        found="".join(find_cjk_chars(rvi)),
                        suggestion="replies[*].vi không được chứa chữ Hán",
                        severity="error",
                        field=f"replies[{idx}].vi",
                        phrase_id=pid,
                    )
                )
            else:
                bad_rvi = find_disallowed_vi_chars(rvi)
                if bad_rvi:
                    errors.append(
                        LintViolation(
                            rule="non_vietnamese_script_in_vi",
                            found="".join(bad_rvi),
                            suggestion="replies[*].vi chỉ cho phép ký tự Latin/Việt, chữ số và dấu câu thông dụng",
                            severity="error",
                            field=f"replies[{idx}].vi",
                            phrase_id=pid,
                        )
                    )
            errors.extend(lint_safety(rvi, category=cat, field=f"replies[{idx}].vi", phrase_id=pid))
            errors.extend(lint_reply_safety(rvi, field=f"replies[{idx}].vi", phrase_id=pid))
            for v in lint_taiwan_text(
                rzh, field=f"replies[{idx}].zh", phrase_id=pid, include_warnings=True
            ):
                (errors if v.severity == "error" else warnings).append(v)
            errors.extend(lint_zh_anomalies(rzh, field=f"replies[{idx}].zh", phrase_id=pid, category=cat))
            errors.extend(lint_safety(rzh, category=cat, field=f"replies[{idx}].zh", phrase_id=pid))
            errors.extend(lint_reply_safety(rzh, field=f"replies[{idx}].zh", phrase_id=pid))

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

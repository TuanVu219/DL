"""Filter, normalize (OpenCC s2twp + Taiwan lint), generate pinyin, and classify Tatoeba vie-cmn pairs.

Per user Adjustment #2:
- Do NOT force irrelevant Tatoeba sentences into the 12 categories to inflate quantity.
- Report exact kept/rejected counts, rejection reasons, category distribution, and 20 sample sentences.
"""

from __future__ import annotations

import json
import logging
import random
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin
from scripts.schema import Phrase, PhraseDataset, PhraseDatasetMeta, SourceInfo
from scripts.taiwan_lint import lint_phrase_records, normalize_to_taiwan
from scripts.taxonomy import CATEGORY_BY_SLUG, SUB_BY_PAIR, TAXONOMY

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

PAIRED_IN = Path("sources/tatoeba/paired_vie_cmn.jsonl")
OUT_JSON = Path("data/tatoeba_phase_a.json")
FILTER_REPORT_OUT = Path("sources/tatoeba/filter_report.json")

# --- Filtering heuristics ---
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_NON_ALLOWED_SCRIPT_RE = re.compile(r"[\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u0600-\u06ff]")
_DIALOGUE_QUOTE_RE = re.compile(r'["“”「」–—]')

# Textbook character names & non-Taiwan foreign locales unsuitable for a Taiwan pocket phrasebook
_TEXTBOOK_NAMES_VI = re.compile(
    r"\b(tom|mary|sami|layla|john|jane|dan|ken|kenji|hanako|taro|yuki|maria|carlos|peter|paul|bob|alice|bill|linda|mike|susan|jim|jack|tony|yamada|tiểu trương|tiểu vương|tiểu lý|boston|paris|london|tokyo|kyoto|osaka|sapporo|berlin|moscow|bắc kinh|thượng hải|quảng châu|tân sơn nhất|zhongshan|australia|france|germany|russia|spain|italy|brazil|canada|america|washington|new york)\b",
    re.IGNORECASE,
)
_TEXTBOOK_NAMES_ZH = re.compile(
    r"(湯姆|瑪麗|瑪莉|薩米|約翰|湯尼|山田|小張|小王|小李|波士頓|巴黎|倫敦|東京|京都|大阪|札幌|柏林|莫斯科|北京|上海|廣州|新山一|中山公園|澳洲|法國|德國|俄羅斯|俄國|西班牙|義大利|巴西|加拿大|華盛頓|紐約)"
)

# Politics, military, crime, religion, violence, profanity, literary idioms/proverbs
_SENSITIVE_OR_IDIOM_VI = re.compile(
    r"\b(chính trị|tổng thống|quốc hội|bầu cử|chiến tranh|quân đội|quân ta|súng|bom|giết|tự tử|tự sát|ma túy|chúa trời|thượng đế|kinh thánh|nhà tù|tù nhân|tội phạm|cướp|âm mưu|đồ ngu|chết tiệt|khủng bố|cộng sản|độc tài|nô lệ|phát xít|ái quốc|đi cửa sau|cày đêm|sa thải sếp|cái kim trong bọc|thương em thương cả|chìa khóa dẫn đến hạnh phúc|hôn sự|rơi vào trong rừng|biến mất vào trong rừng|làm trò cười|mất mặt công ty|không khách khí)\b",
    re.IGNORECASE,
)
_SENSITIVE_OR_IDIOM_ZH = re.compile(
    r"(政治|總統|選舉|戰爭|軍隊|我軍|開槍|炸彈|殺人|自殺|毒品|上帝|耶穌|聖經|監獄|囚犯|罪犯|搶劫|密謀|去死|混蛋|白痴|白癡|他媽的|恐怖分子|共產|獨裁|奴隸|法西斯|愛國競賽|走後門|開夜車|炒了魷魚|水落石出|出洋相|敲邊鼓|碰釘子|拿我開心|通往幸福|愛我的狗|傷腦筋|叢林中|鬧笑話|出洋相)"
)

# Third-person narrative / storybook / grammar-drill statements (not standalone pocket phrases)
_NARRATIVE_VI = re.compile(
    r"(^(anh ấy|cô ấy|họ|chúng|ông ấy|bà ấy|nó|con mèo|con chó|con chim|mặt trời|mặt trăng|trái đất|ngày xửa|bố tôi|ba tui|ba tôi|cha tôi|mẹ tôi|anh trai tôi|thằng bé|ông giáo sư|người ta nói|hồi nhỏ|những cái này là|cái người này|bạn này|màu sắc của|thư viện trường|tối qua|hôm qua, tôi có nhận|trước mắt đang cân nhắc|bấy nhiêu việc|tôi tự hỏi không biết)\b|\b(anh ta|cô ta|ông ấy|bà ấy|bạn trai của bạn|anh trai tôi|hút một bao thuốc|ở nước ngoài|hai triệu rưỡi)\b)",
    re.IGNORECASE,
)
_NARRATIVE_ZH = re.compile(
    r"(^(他|她|他們|她們|牠|它|那隻|這隻|太陽|月亮|地球|我爸爸|我父親|我母親|弟弟|男孩子|教授|據說|小時候|這些是|這個人|這位朋友|我校圖書館|目前正在考慮|那麼多的工作|問題是|別人說什麼)|的男朋友|抽一包煙|在外國去世|兩年半了|沒有出席|哪裡買過|密謀|萬幸|該休息了|得太拼命|必須去做這事|這樣做的話|在這個時候打擾|這種方式把你請來|要跟他說的|愛你們的國家|有兩下子|速溶咖啡|既便宜又結實|既不是紅色|可真是的)"
)

# Priority-ordered practical 12-category classifier (high precision: off-topic stays None)
CLASSIFICATION_RULES: list[tuple[str, str, list[str]]] = [
    # 1. KHẨN CẤP
    ("khan-cap", "goi-119-110", [r"救命", r"報警", r"警察", r"救護車", r"119", r"110", r"cảnh sát", r"cấp cứu", r"xe cứu thương", r"cứu tôi", r"cứu với"]),
    ("khan-cap", "tai-nan-bi-thuong", [r"車禍", r"受傷", r"流血", r"撞到", r"tai nạn", r"bị thương", r"chảy máu"]),
    ("khan-cap", "bi-lac-het-pin", [r"迷路", r"沒電", r"bị lạc", r"lạc đường", r"hết pin"]),
    ("khan-cap", "mat-giay-to-do", [r"護照", r"錢包", r"皮夾", r"被偷", r"遺失", r"丟了", r"不見了", r"mất hộ chiếu", r"mất ví", r"mất điện thoại", r"bị trộm"]),
    ("khan-cap", "bi-quay-roi-xam-hai", [r"騷擾", r"跟蹤", r"別碰", r"離我遠", r"quấy rối", r"theo dõi"]),
    ("khan-cap", "hoa-hoan-dong-dat-bao", [r"失火", r"火災", r"地震", r"颱風", r"停電", r"hỏa hoạn", r"động đất", r"mất điện"]),
    # 2. ĐI KHÁM BỆNH (check sleep/mental BEFORE lost items!)
    ("kham-benh", "suc-khoe-tinh-than", [r"失眠", r"睡眠不足", r"壓力", r"寂寞", r"孤單", r"睡不著", r"mất ngủ", r"căng thẳng", r"cô đơn"]),
    ("kham-benh", "dang-ky-kham-bhyt", [r"掛號", r"健保", r"醫院", r"診所", r"看醫生", r"看病", r"bệnh viện", r"phòng khám", r"khám bệnh", r"bác sĩ"]),
    ("kham-benh", "trieu-chung-bo-phan", [r"頭痛", r"頭疼", r"肚子痛", r"胃痛", r"牙痛", r"喉嚨痛", r"腰痛", r"背痛", r"胸痛", r"眼睛痛", r"耳朵痛", r"鼻子沒辦法呼吸", r"太陽穴.*疼", r"đau đầu", r"đau bụng", r"đau họng", r"đau răng", r"đau lưng", r"thở bằng mũi", r"nhức thái dương"]),
    ("kham-benh", "sot-ho-cam-di-ung", [r"發燒", r"咳嗽", r"感冒", r"拉肚子", r"腹瀉", r"嘔吐", r"過敏", r"頭暈", r"生病", r"不舒服", r"bị sốt", r"bị ho", r"cảm cúm", r"tiêu chảy", r"chóng mặt", r"bị ốm", r"không khỏe"]),
    ("kham-benh", "phu-nu-thai-san", [r"懷孕", r"月經", r"生理期", r"產檢", r"mang thai", r"có thai", r"kinh nguyệt"]),
    ("kham-benh", "nhan-thuoc-hieu-thuoc", [r"藥局", r"吃藥", r"領藥", r"買藥", r"處方", r"hiệu thuốc", r"uống thuốc", r"mua thuốc"]),
    # 3. NHÀ Ở
    ("nha-o", "tim-nha-xem-nha", [r"租屋", r"租房子", r"房東", r"空房間", r"房間號", r"這房子真不錯", r"thuê nhà", r"chủ nhà", r"phòng trống", r"số phòng"]),
    ("nha-o", "gia-thue-coc-dien-nuoc", [r"房租", r"押金", r"水電費", r"電費", r"水費", r"tiền nhà", r"tiền thuê", r"tiền cọc", r"tiền điện", r"tiền nước"]),
    ("nha-o", "bao-hu-hong", [r"冷氣", r"熱水器", r"洗衣機", r"停水", r"漏水", r"壞了", r"修理", r"máy lạnh", r"máy giặt", r"bị hỏng", r"rò nước"]),
    ("nha-o", "quen-chia-khoa", [r"鑰匙", r"鎖門", r"chìa khóa"]),
    ("nha-o", "hang-xom-rac-phan-loai", [r"鄰居", r"垃圾", r"太吵", r"非常安靜", r"hàng xóm", r"đổ rác", r"vứt rác", r"yên tĩnh"]),
    ("nha-o", "chuyen-nha", [r"搬家", r"chuyển nhà"]),
    # 4. CÔNG VIỆC
    ("cong-viec", "nhan-viec-phong-van", [r"面試", r"找工作", r"工作經驗", r"工作做完", r"繼續工作", r"解僱", r"phỏng vấn", r"tìm việc", r"kinh nghiệm", r"bị sa thải"]),
    ("cong-viec", "xin-nghi-phep-nghi-om", [r"請假", r"病假", r"休假", r"xin nghỉ", r"nghỉ phép", r"nghỉ ốm"]),
    ("cong-viec", "bang-luong-khau-tru-ung-luong", [r"薪水", r"薪資", r"發薪", r"扣款", r"tiền lương", r"bảng lương"]),
    ("cong-viec", "tang-ca-doi-ca", [r"加班", r"換班", r"排班", r"tăng ca", r"làm thêm", r"đổi ca"]),
    ("cong-viec", "giao-tiep-quan-ly-dong-nghiep", [r"老闆", r"主管", r"同事", r"工廠", r"quản lý", r"đồng nghiệp", r"nhà máy"]),
    # 5. GIAO THÔNG
    ("giao-thong", "mrt-easycard", [r"捷運", r"悠遊卡", r"出口", r"換線", r"轉乘", r"tàu điện", r"mrt"]),
    ("giao-thong", "xe-buyt", [r"公車", r"巴士", r"站牌", r"下車", r"上車", r"xe buýt", r"trạm xe"]),
    ("giao-thong", "youbike-xe-may", [r"腳踏車", r"自行車", r"機車", r"加油站", r"駕照", r"xe đạp", r"xe máy", r"đổ xăng", r"bằng lái"]),
    ("giao-thong", "tau-tra-hsr", [r"火車", r"高鐵", r"台鐵", r"火車站", r"車票", r"月台", r"座位", r"tàu hỏa", r"xe lửa", r"ga tàu", r"vé tàu"]),
    ("giao-thong", "taxi-uber", [r"計程車", r"叫車", r"司機", r"taxi", r"tài xế"]),
    ("giao-thong", "hoi-duong", [r"怎麼走", r"在哪裡", r"一直往前走", r"直走", r"左轉", r"右轉", r"多遠", r"đi thẳng", r"rẽ trái", r"rẽ phải", r"bao xa", r"ở đâu"]),
    ("giao-thong", "san-bay-nhap-canh", [r"機場", r"海關", r"登機", r"航班", r"sân bay", r"hải quan", r"chuyến bay"]),
    # 6. ĂN UỐNG
    ("an-uong", "goi-mon-menu", [r"菜單", r"點菜", r"點餐", r"餐廳", r"飯館", r"早餐", r"午餐", r"晚餐", r"一杯水", r"thực đơn", r"gọi món", r"nhà hàng", r"cốc nước", r"đói bụng"]),
    ("an-uong", "yeu-cau-duong-da-cay", [r"不要辣", r"少糖", r"無糖", r"去冰", r"少冰", r"奶茶", r"來杯咖啡", r"喝茶", r"không cay", r"ít đường", r"ít đá", r"trà sữa", r"cốc cà phê"]),
    ("an-uong", "an-chay-di-ung-ton-giao", [r"吃素", r"素食", r"豬肉", r"牛肉", r"ăn chay", r"thịt heo", r"thịt bò"]),
    ("an-uong", "tinh-tien-mang-ve", [r"結帳", r"外帶", r"內用", r"打包", r"tính tiền", r"thanh toán", r"mang về"]),
    ("an-uong", "nau-an-cho-nguyen-lieu-viet", [r"做飯", r"煮飯", r"菜市場", r"好吃", r"nấu ăn", r"ngon quá", r"ngon lắm"]),
    # 7. MUA SẮM
    ("mua-sam", "sieu-thi-hoi-gia", [r"多少錢", r"超市", r"想買些什麼", r"太貴了", r"一點也不便宜", r"giá bao nhiêu", r"bao nhiêu tiền", r"siêu thị", r"đắt quá", r"muốn mua"]),
    ("mua-sam", "cua-hang-tien-loi", [r"便利商店", r"超商", r"塑膠袋", r"發票", r"加熱", r"微波", r"儲值", r"cửa hàng tiện lợi", r"hóa đơn", r"hâm nóng"]),
    ("mua-sam", "quan-ao-doi-tra", [r"試穿", r"尺寸", r"尺碼", r"退貨", r"換貨", r"這件衣服真漂亮", r"黑色很襯你", r"thử đồ", r"đổi trả"]),
    ("mua-sam", "dien-thoai-sim-data", [r"手機", r"網路", r"上網", r"wifi", r"sim", r"充電", r"mạng internet"]),
    # 8. NGÂN HÀNG, BƯU ĐIỆN, GIẤY TỜ
    ("giay-to-ngan-hang", "mo-tai-khoan-atm", [r"銀行", r"帳戶", r"開戶", r"金融卡", r"信用卡", r"換錢", r"匯率", r"ngân hàng", r"tài khoản", r"đổi tiền", r"tỷ giá"]),
    ("giay-to-ngan-hang", "chuyen-tien-ve-vn", [r"匯款", r"轉帳", r"手續費", r"chuyển tiền", r"chuyển khoản"]),
    ("giay-to-ngan-hang", "atm-rut-tien-nuot-the", [r"提款機", r"atm", r"領錢", r"密碼", r"rút tiền", r"mật khẩu"]),
    ("giay-to-ngan-hang", "gia-han-arc-so-di-tru", [r"居留證", r"簽證", r"移民署", r"身分證", r"證件", r"gia hạn", r"thị thực", r"visa"]),
    ("giay-to-ngan-hang", "buu-dien-gui-hang", [r"郵局", r"寄信", r"包裹", r"郵票", r"宅配", r"快遞", r"bưu điện", r"gửi thư", r"bưu kiện"]),
    # 9. TRƯỜNG HỌC VÀ CON CÁI
    ("truong-hoc", "du-hoc-sinh", [r"哪個學校上學", r"大學", r"宿舍", r"上課", r"下課", r"作業", r"考試順利", r"học ở trường nào", r"ký túc xá", r"thi cử thuận lợi"]),
    # 10. LÀM QUEN VÀ XÃ GIAO
    ("xa-giao", "cuu-nguy-giao-tiep", [r"聽不懂", r"看不懂", r"說慢一點", r"再說一次", r"什麼意思", r"會說英文", r"會英語", r"英文很差", r"這是什麼", r"我不知道", r"真的不知道", r"寫下來", r"không hiểu", r"nói chậm", r"nhắc lại", r"nghĩa là gì", r"cái này là gì", r"tôi không biết", r"tiếng anh của tôi"]),
    ("xa-giao", "chao-hoi-gioi-thieu", [r"你好", r"您好", r"早安", r"晚安", r"再見", r"拜拜", r"認識你", r"從哪個國家來", r"越南語", r"xin chào", r"tạm biệt", r"đến từ nước nào", r"tiếng việt"]),
    ("xa-giao", "cam-on-xin-loi-nho-giup", [r"不用了，謝謝", r"讓您久等了", r"不要擔心", r"需要我們的幫助", r"謝謝", r"對不起", r"不好意思", r"沒關係", r"不客氣", r"麻煩你", r"請幫我", r"cảm ơn", r"xin lỗi", r"đừng lo", r"cần.*giúp đỡ"]),
    ("xa-giao", "van-hoa-dai-le-tet", [r"聖誕節快樂", r"新年快樂", r"恭喜發財", r"giáng sinh", r"chúc mừng năm mới"]),
    ("xa-giao", "goi-dien-nhan-line", [r"打電話", r"電話號碼", r"電話響了", r"接電話", r"簡訊", r"留言", r"聯絡", r"gọi điện", r"số điện thoại", r"chuông điện thoại"]),
    ("xa-giao", "ket-ban-tu-choi-kheo", [r"今晚有空", r"和你一起去", r"和你一起走", r"約會好嗎", r"đi cùng với bạn", r"tôi rảnh"]),
    ("xa-giao", "gia-dinh-que-huong-cam-xuc", [r"玩得很開心", r"想家", r"故鄉", r"家鄉", r"hôm nay tôi rất vui", r"nhớ nhà"]),
    # 11. LÀM ĐẸP
    ("lam-dep", "tiem-toc", [r"剪頭髮", r"洗頭髮", r"染髮", r"燙髮", r"cắt tóc", r"gội đầu", r"nhuộm tóc"]),
    # 12. DU LỊCH VÀ ĐI CHƠI
    ("du-lich", "khach-san-homestay", [r"飯店", r"旅館", r"民宿", r"訂房", r"退房", r"入住", r"khách sạn", r"đặt phòng", r"trả phòng"]),
    ("du-lich", "chup-anh-diem-den", [r"拍照", r"照相", r"景點", r"旅遊", r"旅行", r"chụp ảnh", r"du lịch"]),
    ("du-lich", "thoi-tiet-suoi-nuoc-nong-nui", [r"天氣真好", r"天氣會變冷", r"突然天下起雨", r"今天很熱", r"好冷", r"好熱", r"溫泉", r"爬山", r"thời tiết", r"trời mưa", r"trở lạnh", r"cực nóng"]),
    ("du-lich", "ve-tham-quan-gio-mo-cua", [r"門票", r"營業時間", r"幾點開", r"幾點關", r"vé vào cửa", r"giờ mở cửa"]),
]

_COMPILED_RULES = [
    (cat, sub, [re.compile(pat, re.IGNORECASE) for pat in pats])
    for cat, sub, pats in CLASSIFICATION_RULES
]


def _strip_vi_diacritics(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")


def _extract_tags(vi: str, zh: str, cat_slug: str, sub_slug: str) -> list[str]:
    tags: list[str] = []
    cat = CATEGORY_BY_SLUG[cat_slug]
    _, sub = SUB_BY_PAIR[(cat_slug, sub_slug)]
    for kw in [cat.name_vi.lower(), _strip_vi_diacritics(cat.name_vi.lower())]:
        if kw not in tags:
            tags.append(kw)
    vi_words = re.findall(r"[a-zA-ZÀ-ỹà-ỹ]+", vi.lower())
    stop_vi = {
        "tôi", "bạn", "của", "một", "những", "được", "không", "này", "kia",
        "rất", "quá", "đang", "sẽ", "đã", "cho", "với", "như", "thì", "mà",
        "các", "có", "là", "ở", "vào", "ra", "đi", "đến", "lại", "nhé", "nha",
        "ạ", "ơi", "vậy", "thế", "nào", "đây", "đó", "làm", "hôm", "nay", "anh", "em",
    }
    for w in vi_words:
        if len(w) >= 3 and w not in stop_vi:
            if w not in tags:
                tags.append(w)
            plain = _strip_vi_diacritics(w)
            if plain not in tags:
                tags.append(plain)
        if len(tags) >= 8:
            break
    cjk_runs = re.findall(r"[\u4e00-\u9fff]{2,4}", zh)
    for run in cjk_runs[:3]:
        if run not in tags:
            tags.append(run)
    if len(tags) < 4:
        tags.append(sub.slug.replace("-", " "))
    return tags[:10]


def classify_pair(vi: str, zh: str) -> tuple[str, str] | None:
    """Classify a vie-cmn pair into (category_slug, sub_slug), or None if off-topic."""
    combined = f"{vi} ||| {zh}"
    for cat_slug, sub_slug, regexes in _COMPILED_RULES:
        if any(rx.search(combined) for rx in regexes):
            return cat_slug, sub_slug
    return None


def filter_reason(vi_raw: str, zh_tw: str) -> str | None:
    """Return rejection reason string if pair should be dropped, else None."""
    if not vi_raw or not zh_tw:
        return "empty_text"
    if _NON_ALLOWED_SCRIPT_RE.search(zh_tw) or _NON_ALLOWED_SCRIPT_RE.search(vi_raw):
        return "foreign_script_noise"
    if _DIALOGUE_QUOTE_RE.search(vi_raw) or _DIALOGUE_QUOTE_RE.search(zh_tw):
        return "multi_turn_or_quoted_dialogue"

    han_chars = _CJK_RE.findall(zh_tw)
    han_len = len(han_chars)
    if han_len < 4:
        return "too_short_zh"
    if han_len > 18:
        return "too_long_zh"

    latin_in_zh = re.findall(r"[A-Za-z]+", zh_tw)
    allowed_latin = {"wifi", "sim", "atm", "line", "mrt", "hsr", "tra", "ok", "uber", "youbike", "arc", "email", "qr"}
    if any(tok.lower() not in allowed_latin for tok in latin_in_zh):
        return "mixed_latin_in_zh"

    vi_words = vi_raw.split()
    if len(vi_words) < 2:
        return "too_short_vi"
    if len(vi_words) > 22:
        return "too_long_vi"

    if _TEXTBOOK_NAMES_VI.search(vi_raw) or _TEXTBOOK_NAMES_ZH.search(zh_tw):
        return "textbook_proper_noun"

    if _SENSITIVE_OR_IDIOM_VI.search(vi_raw) or _SENSITIVE_OR_IDIOM_ZH.search(zh_tw):
        return "sensitive_idiom_or_unsuitable"

    if _NARRATIVE_VI.search(vi_raw) or _NARRATIVE_ZH.search(zh_tw):
        return "third_person_or_non_standalone"

    return None


def _detect_register(zh: str, urgency: str) -> str:
    if urgency == "emergency":
        return "urgent"
    if any(p in zh for p in ("請問", "不好意思", "麻煩", "您好", "請", "謝謝")):
        return "polite"
    return "casual"


def process_tatoeba(seed: int = 42) -> dict:
    if not PAIRED_IN.exists():
        raise FileNotFoundError(f"Missing {PAIRED_IN}. Run scripts/tatoeba_fetch.py first.")

    rejection_counts: Counter[str] = Counter()
    seen_zh_norm: set[str] = set()
    seen_vi_norm: set[str] = set()
    kept_raw: list[dict] = []
    total_raw = 0

    with PAIRED_IN.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            total_raw += 1
            rec = json.loads(line)
            vi_raw = rec["vi_raw"].strip()
            zh_raw = rec["zh_raw"].strip()

            zh_tw = normalize_to_taiwan(zh_raw)

            reason = filter_reason(vi_raw, zh_tw)
            if reason is not None:
                rejection_counts[reason] += 1
                continue

            classified = classify_pair(vi_raw, zh_tw)
            if classified is None:
                rejection_counts["off_topic_not_everyday_taiwan"] += 1
                continue
            cat_slug, sub_slug = classified

            zh_key = re.sub(r"[\s，。？！、,.?!\"'「」]", "", zh_tw)
            vi_key = re.sub(r"[\s,.?!\"']", "", vi_raw.lower())
            if zh_key in seen_zh_norm or vi_key in seen_vi_norm:
                rejection_counts["duplicate_pair"] += 1
                continue
            seen_zh_norm.add(zh_key)
            seen_vi_norm.add(vi_key)

            kept_raw.append(
                {
                    **rec,
                    "zh_tw": zh_tw,
                    "category": cat_slug,
                    "sub": sub_slug,
                }
            )

    cat_order = {c.slug: c.index for c in TAXONOMY}
    sub_order = {(c.slug, s.slug): s.index for c in TAXONOMY for s in c.subs}
    kept_raw.sort(
        key=lambda r: (
            cat_order[r["category"]],
            sub_order[(r["category"], r["sub"])],
            r["cmn_id"],
            r["vie_id"],
        )
    )

    sub_counters: defaultdict[tuple[str, str], int] = defaultdict(int)
    phrases: list[Phrase] = []
    cat_counts: Counter[str] = Counter()

    for item in kept_raw:
        cat_slug = item["category"]
        sub_slug = item["sub"]
        cat_obj, sub_obj = SUB_BY_PAIR[(cat_slug, sub_slug)]
        sub_counters[(cat_slug, sub_slug)] += 1
        seq = sub_counters[(cat_slug, sub_slug)]
        pid = f"{cat_obj.prefix}-{sub_obj.index:03d}-{seq:03d}"

        zh_tw = item["zh_tw"]
        vi_txt = item["vi_raw"]
        py = generate_pinyin(zh_tw)
        tags = _extract_tags(vi_txt, zh_tw, cat_slug, sub_slug)

        lic = (
            "CC0 1.0"
            if (item["vie_license"] == "CC0 1.0" and item["cmn_license"] == "CC0 1.0")
            else "CC BY 2.0 FR"
        )
        authors = f"vie:{item['vie_author']}; cmn:{item['cmn_author']}"
        ref = f"tatoeba:vie={item['vie_id']},cmn={item['cmn_id']}"

        phrase = Phrase(
            id=pid,
            category=cat_slug,
            sub=sub_slug,
            vi=vi_txt,
            zh=zh_tw,
            pinyin=py,
            viRead="",
            viReadWarn=[],
            replies=[],
            tags=tags,
            slots=[],
            register=_detect_register(zh_tw, sub_obj.default_urgency),
            urgency=sub_obj.default_urgency,
            disclaimer=sub_obj.default_disclaimer,
            source=SourceInfo(
                type="tatoeba",
                ref=ref,
                author=authors,
                license=lic,
            ),
            reviewed=False,
            reviewedBy=None,
            reviewedAt=None,
            reviewNotes="Phase A Tatoeba candidate (rule-classified; awaiting Phase B/C enrichment & review)",
        )
        phrases.append(phrase)
        cat_counts[cat_slug] += 1

    phrase_dicts = [p.model_dump(by_alias=True) for p in phrases]
    lint_phrase_records(phrase_dicts, fail_on_error=True)

    dataset = PhraseDataset(
        meta=PhraseDatasetMeta(
            seed=seed,
            generatedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            phase="A",
        ),
        phrases=phrases,
    )

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    rng = random.Random(seed)
    by_cat: defaultdict[str, list[dict]] = defaultdict(list)
    for d in phrase_dicts:
        by_cat[d["category"]].append(d)

    samples: list[dict] = []
    for c in TAXONOMY:
        items = by_cat.get(c.slug, [])
        if items:
            samples.append(rng.choice(items))
    remaining_pool = [d for d in phrase_dicts if d["id"] not in {s["id"] for s in samples}]
    rng.shuffle(remaining_pool)
    while len(samples) < min(20, len(phrase_dicts)) and remaining_pool:
        samples.append(remaining_pool.pop())

    cat_distribution = [
        {
            "index": c.index,
            "slug": c.slug,
            "name_vi": c.name_vi,
            "target": c.target_count,
            "tatoeba_kept": cat_counts.get(c.slug, 0),
        }
        for c in TAXONOMY
    ]

    report = {
        "seed": seed,
        "total_raw_pairs": total_raw,
        "total_kept": len(phrases),
        "total_rejected": total_raw - len(phrases),
        "lint_violations": 0,
        "rejection_reasons": dict(rejection_counts.most_common()),
        "category_distribution": cat_distribution,
        "sample_20": [
            {
                "id": s["id"],
                "category": s["category"],
                "sub": s["sub"],
                "vi": s["vi"],
                "zh": s["zh"],
                "pinyin": s["pinyin"],
                "source_ref": s["source"]["ref"],
                "source_author": s["source"]["author"],
                "license": s["source"]["license"],
            }
            for s in samples[:20]
        ],
    }
    FILTER_REPORT_OUT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    logger.info(
        "Phase A processing complete: raw=%d, kept=%d, rejected=%d, lint_violations=0",
        total_raw,
        len(phrases),
        total_raw - len(phrases),
    )
    return report


if __name__ == "__main__":
    rep = process_tatoeba()
    print(json.dumps(rep, ensure_ascii=False, indent=2))

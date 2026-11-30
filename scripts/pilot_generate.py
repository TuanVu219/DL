"""Phase B Pilot (100 phrases): Generate 50 Khẩn cấp + 50 Y tế via LLM_MODEL,
with ALL pinyin, pinyinSpoken, viRead, viReadWarn, slotVariants, replies[*].pinyin,
disclaimers, and Taiwan lint generated/enforced strictly by code.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.llm_client import LLMConfig, OpenAICompatibleClient, get_model_pricing
from scripts.number_reading import NumberOneReading
from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.schema import (
    VIREAD_VERSION,
    Phrase,
    PhraseDataset,
    PhraseDatasetMeta,
    ReplyItem,
    SourceInfo,
)
from scripts.slot_render import load_slots_data, render_slot_variants
from scripts.taiwan_lint import (
    TaiwanLintError,
    detect_unverified_entities,
    extract_numbers_3plus,
    has_cjk,
    is_valid_vi_script,
    lint_safety,
    lint_phrase_records,
    lint_reply_safety,
    lint_taiwan_text,
    lint_zh_anomalies,
    normalize_to_taiwan,
)
from scripts.taxonomy import SUB_BY_PAIR, TAXONOMY
from scripts.viread_gen import generate_viread

logger = logging.getLogger(__name__)

# Exact 100-phrase pilot distribution: 50 Khẩn cấp (Group 1) + 50 Y tế (Group 2)
PILOT_100_PLAN: list[tuple[str, str, int, list[str]]] = [
    # (category_slug, sub_slug, count, allowed_slots)
    ("khan-cap", "goi-119-110", 8, ["place"]),
    ("khan-cap", "tai-nan-bi-thuong", 6, ["body_part"]),
    ("khan-cap", "bi-lac-het-pin", 5, ["place"]),
    ("khan-cap", "mat-giay-to-do", 6, ["place"]),
    ("khan-cap", "bi-quay-roi-xam-hai", 6, []),
    ("khan-cap", "ep-lam-viec-giu-giay-to-1955", 8, []),
    ("khan-cap", "hoa-hoan-dong-dat-bao", 6, []),
    ("khan-cap", "tru-an-van-phong-vn", 5, []),
    ("kham-benh", "dang-ky-kham-bhyt", 5, []),
    ("kham-benh", "chuyen-khoa", 4, []),
    ("kham-benh", "trieu-chung-bo-phan", 8, ["body_part", "duration"]),
    ("kham-benh", "sot-ho-cam-di-ung", 5, ["duration"]),
    ("kham-benh", "thoi-gian-muc-do-benh-nen", 4, ["duration"]),
    ("kham-benh", "phu-nu-thai-san", 5, []),
    ("kham-benh", "di-ung-thuoc-thuc-an", 3, []),
    ("kham-benh", "hoi-bac-si", 4, []),
    ("kham-benh", "nhan-thuoc-hieu-thuoc", 5, []),
    ("kham-benh", "giay-kham-nhap-vien-thanh-toan", 3, []),
    ("kham-benh", "suc-khoe-tinh-than", 4, []),
]

# Đợt 3: 50 Giao thông (Group 5, 8 subcats) + 50 Ăn uống (Group 6, 8 subcats)
DOT3_PLAN: list[tuple[str, str, int, list[str]]] = [
    ("giao-thong", "mrt-easycard", 6, ["place"]),
    ("giao-thong", "xe-buyt", 6, ["place"]),
    ("giao-thong", "youbike-xe-may", 5, []),
    ("giao-thong", "tau-tra-hsr", 7, ["date"]),
    ("giao-thong", "taxi-uber", 6, ["place"]),
    ("giao-thong", "hoi-duong", 7, ["place"]),
    ("giao-thong", "di-nham-quen-do", 7, ["place"]),
    ("giao-thong", "san-bay-nhap-canh", 6, []),
    ("an-uong", "goi-mon-menu", 7, ["food", "number"]),
    ("an-uong", "yeu-cau-duong-da-cay", 7, []),
    ("an-uong", "an-chay-di-ung-ton-giao", 7, []),
    ("an-uong", "nguyen-lieu-dac-san", 6, ["food"]),
    ("an-uong", "tinh-tien-mang-ve", 6, []),
    ("an-uong", "giao-do-an", 5, []),
    ("an-uong", "phan-nan-mon-an", 6, ["food"]),
    ("an-uong", "nau-an-cho-nguyen-lieu-viet", 6, []),
]

# Đợt 4: 50 Công việc (Group 4, 10 subcats) + 50 Nhà ở (Group 3, 8 subcats)
DOT4_PLAN: list[tuple[str, str, int, list[str]]] = [
    ("cong-viec", "nhan-viec-phong-van", 5, []),
    ("cong-viec", "hop-dong-noi-quy", 5, []),
    ("cong-viec", "xin-nghi-phep-nghi-om", 5, ["date", "duration"]),
    ("cong-viec", "bang-luong-khau-tru-ung-luong", 5, []),
    ("cong-viec", "tang-ca-doi-ca", 5, ["date"]),
    ("cong-viec", "tu-choi-viec-khac-hop-dong", 5, []),
    ("cong-viec", "tai-nan-lao-dong-bao-ho", 5, ["body_part"]),
    ("cong-viec", "giao-tiep-quan-ly-dong-nghiep", 5, []),
    ("cong-viec", "doi-chu-chuyen-viec-1955", 5, []),
    ("cong-viec", "nha-may-cong-truong-ho-ly", 5, []),
    ("nha-o", "tim-nha-xem-nha", 6, []),
    ("nha-o", "gia-thue-coc-dien-nuoc", 6, []),
    ("nha-o", "hop-dong-thue-tra-nha", 6, ["date"]),
    ("nha-o", "bao-hu-hong", 10, ["appliance"]),
    ("nha-o", "quen-chia-khoa", 5, []),
    ("nha-o", "hang-xom-rac-phan-loai", 6, []),
    ("nha-o", "goi-hang-quan-ly-thang-may", 6, []),
    ("nha-o", "chuyen-nha", 5, ["date"]),
]

# Đợt 5: 28 Sinh viên (5 subcats) + 28 Cửa hàng tiện lợi (5 subcats) = 56 phrases
DOT5_PLAN: list[tuple[str, str, int, list[str]]] = [
    ("sinh-vien", "thu-tuc-truong-hoc", 6, []),
    ("sinh-vien", "lop-hoc-giang-vien", 6, ["date"]),
    ("sinh-vien", "thu-vien-tu-hoc", 5, []),
    ("sinh-vien", "ky-tuc-xa-ban-cung-phong", 6, ["appliance"]),
    ("sinh-vien", "doi-song-uu-dai-sv", 5, []),
    ("cua-hang-tien-loi", "thu-ngan-thanh-toan", 6, []),
    ("cua-hang-tien-loi", "lay-gui-hang-online", 6, []),
    ("cua-hang-tien-loi", "in-an-photo", 6, []),
    ("cua-hang-tien-loi", "nap-the-hoa-don-dich-vu", 5, []),
    ("cua-hang-tien-loi", "do-an-nhanh-ca-phe", 5, []),
]

ALL_CATEGORY_PLANS: list[tuple[str, str, int, list[str]]] = PILOT_100_PLAN + DOT3_PLAN + DOT4_PLAN + DOT5_PLAN

GEN_SYSTEM_PROMPT = """Bạn là biên tập viên ngôn ngữ Việt - Trung phồn thể Đài Loan cho ứng dụng bỏ túi "Alo Đài" dành cho người Việt mới sang Đài Loan (lao động, du học sinh, kết hôn).

YÊU CẦU BẮT BUỘC:
1. CHỈ dùng chữ PHỒN THỂ CHUẨN ĐÀI LOAN, thống nhất dùng chữ 「台」 (KHÔNG dùng 「臺」), và từ vựng ĐÀI LOAN (捷運, 計程車, 健保卡, 居留證, 身分證, 診所, 掛號, 領藥, 藥局, 警察局, 派出所, 119, 110, 1955). TUYỆT ĐỐI KHÔNG dùng chữ giản thể hay từ Đại lục (醫保, 公安局, 空調, 身份證, 出租車, 地鐵, 服務員, 大夫, 掛點滴, 創可貼...).
2. Câu ngắn gọn (6–20 chữ Hán), dùng được ĐỘC LẬP ngay khi đưa màn hình cho người Đài đọc.
3. Với tình huống thông thường/y tế: lịch sự kiểu Đài (不好意思、請問、麻煩、謝謝). Với tình huống khẩn cấp cao độ (bị quấy rối, hỏa hoạn, tai nạn nặng): ngắn, rõ, dứt khoát.
4. Tiếng Việt tự nhiên chuẩn Việt Nam (xưng "tôi"), KHÔNG dịch máy. TUYỆT ĐỐI KHÔNG để bất kỳ chữ Hán nào trong trường `vi` hoặc `replies[*].vi` (kể cả trong ngoặc — ví dụ viết "thẻ cư trú (ARC)", KHÔNG viết "居留證 (ARC)"). KHÔNG đưa lời khuyên chẩn đoán/liều thuốc cụ thể hay khuyến khích hành vi trái luật.
5. CẤM tự bịa tên riêng, tên thương hiệu, tên chuỗi cửa hàng hay tên cơ quan cụ thể (ví dụ KHÔNG viết 路易莎, 星巴克, 7-11, 全家, tên văn phòng/cơ quan chưa xác minh). Trong `replies`, CHỈ dùng cách nói chung (便利商店, 警察, 醫院, 派出所, 藥局).
6. CHỈ sinh các trường: vi, zh, zhAlternatives (mảng chuỗi rỗng nếu không có), replies (BẮT BUỘC là mảng 2-3 object có đúng 2 khóa chuỗi {"zh": "...", "vi": "..."} — ví dụ [{"zh": "我幫你報警。", "vi": "Tôi giúp bạn báo cảnh sát."}], TUYỆT ĐỐI KHÔNG trả chuỗi trần), tags (từ khóa tiếng Việt có dấu, không dấu và từ khóa tiếng Trung), slots (tên slot nếu có dùng, ví dụ ["body_part"]), register ("urgent"|"polite"|"formal"|"casual"), urgency ("emergency"|"high"|"normal").
7. TUYỆT ĐỐI KHÔNG sinh pinyin, pinyinSpoken, viRead, id, disclaimer, source (hệ thống sẽ sinh bằng code).
8. Trả về JSON đúng dạng: {"items": [ ... ]}."""


ALLOWED_EMERGENCY_NUMBERS: frozenset[str] = frozenset({"119", "110", "112", "1955"})


def build_generation_prompt(
    cat_slug: str,
    sub_slug: str,
    count: int,
    allowed_slots: list[str],
    existing_zh: list[str],
) -> str:
    cat_obj, sub_obj = SUB_BY_PAIR[(cat_slug, sub_slug)]
    slot_hint = (
        f"Có thể dùng các slot hợp lệ sau ở 1–3 câu phù hợp (đặt đúng cú pháp {{tên_slot}} trong cả vi và zh): {allowed_slots}."
        if allowed_slots
        else "KHÔNG dùng placeholder {slot} trong nhóm con này."
    )
    cat_extra = ""
    if cat_slug == "khan-cap":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM KHẨN CẤP:\n"
            "- Câu phải ngắn gọn, dứt khoát, dùng được độc lập ngay khi đưa màn hình cho người Đài đọc.\n"
            "- KHÔNG viết '這裡' ngay trước {place} (KHÔNG viết '這裡{place}...'); nếu nêu vị trí hãy tách câu riêng theo mẫu '我在{place}。'.\n"
            "- Với báo cháy, ưu tiên dùng '失火了' hoặc '發生火災了' (tránh dùng '著火' nếu không cần thiết).\n"
            "- CHỈ được phép dùng các số khẩn cấp sau nếu cần: 119, 110, 112, 1955. TUYỆT ĐỐI KHÔNG tự bịa hay sinh bất kỳ số điện thoại, đường dây nóng hay quy định pháp lý nào khác (không 113, 165, 911, 120, 0800...).\n"
            "- AN TOÀN BẮT BUỘC: KHÔNG sinh câu hoặc replies yêu cầu người xung quanh dùng vũ lực, giữ người, vây bắt, chặn hay đối đầu (CẤM 抓住, 抓緊, 圍住, 攔住, 扣住, 制伏, 不要讓那個人走...). CHỈ nhờ báo cảnh sát (110) hoặc gọi nhân viên an ninh/站務人員.\n"
        )
    elif cat_slug == "kham-benh":
        sub_extra = ""
        if sub_slug == "phu-nu-thai-san":
            sub_extra = (
                "- RIÊNG NHÓM 2.6 (Phụ nữ, thai sản): CHỈ sinh câu thông tin ('我懷孕了', '我的月經遲到了') và câu hỏi cho bác sĩ; TUYỆT ĐỐI KHÔNG khuyên hay đánh giá về mang thai/phá thai.\n"
            )
        elif sub_slug == "suc-khoe-tinh-than":
            sub_extra = (
                "- RIÊNG NHÓM 2.11 (Sức khỏe tinh thần): KHÔNG mô tả phương pháp, kế hoạch hay phương tiện tự hại. "
                "Sinh các câu CẦU CỨU ngắn, lịch sự (ví dụ: 'Tôi đang rất buồn, cần người ở cùng', 'Tôi đang rất lo lắng, không ngủ được', 'Tôi có ý nghĩ làm hại bản thân, xin hãy giúp tôi'). "
                "KHÔNG đưa lời khuyên điều trị; nếu nhắc đường dây hỗ trợ chỉ dùng 119 hoặc 1925.\n"
            )
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM Y TẾ (KHÁM BỆNH):\n"
            "- Câu ngắn, lịch sự (請問、不好意思、醫生、藥師), dùng được độc lập.\n"
            "- CHỈ MÔ TẢ triệu chứng hoặc ĐẶT CÂU HỎI cho bác sĩ/dược sĩ.\n"
            "- TUYỆT ĐỐI KHÔNG nêu tên thuốc/thương hiệu thuốc cụ thể (普拿疼, Paracetamol...), KHÔNG nêu liều lượng hay đơn vị (mg, 毫克, 顆, 一天三次...), KHÔNG chẩn đoán khẳng định (你得了..., 這是...病), KHÔNG khuyên uống/ngừng thuốc trong cả `zh` lẫn `replies`.\n"
            "- KHÔNG tự bịa tên bệnh viện, tên thương hiệu hay số điện thoại; dùng 台 (không 臺), 皮夾 (không 錢包).\n"
            f"{sub_extra}"
        )
    elif cat_slug == "giao-thong":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM GIAO THÔNG:\n"
            "- KHÔNG tự bịa tên tuyến (không 紅線, 藍線, 板南線, 307路...), KHÔNG tự bịa tên ga hay địa danh cụ thể (không 台北車站, 西門站, 板橋, 台中, 桃園機場...), KHÔNG tự bịa giá vé hay số tiền/số tuyến/số điện thoại cụ thể.\n"
            "- Khi cần nhắc địa điểm/ga/trạm, hãy dùng slot {place} (KHÔNG viết '這裡{place}') hoặc cách nói chung ('這班車', '下一站', '這個出口', '機場', '火車站', '高鐵站').\n"
            "- Dùng đúng từ Đài Loan: 捷運 (không 地鐵), 公車 (không 公交車), 計程車 (không 出租車), 叫車 (không 打車), 悠遊卡, 儲值 (không 充值), 機車 (không 摩托車), 台鐵, 高鐵, 轉車, 出口, 刷卡.\n"
            "- Thống nhất dùng 台 (KHÔNG 臺), câu ngắn lịch sự (不好意思、請問、麻煩您).\n"
        )
    elif cat_slug == "an-uong":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM ĂN UỐNG:\n"
            "- KHÔNG tự bịa tên quán, tên chuỗi cửa hàng hay tên thương hiệu/app giao hàng cụ thể (KHÔNG viết 五十嵐, 鼎泰豐, 7-11, 全家, Uber Eats, Foodpanda, 麥當勞, 星巴克...). Dùng cách nói chung: 這家店, 飲料店, 餐廳, 外送, 外送員, 傳統市場.\n"
            "- Chú ý dị ứng, ăn chay, cay: đặt câu hỏi RÕ RÀNG, lịch sự cho nhân viên (ví dụ hỏi có đậu phộng/hải sản/thịt heo/thịt bò không, ăn chay trường 全素 hay ăn chay trứng sữa 蛋奶素, mức cay/đường/đá). TUYỆT ĐỐI KHÔNG tự đoán thành phần món ăn trong cả `zh` lẫn `replies` (trong `replies`, nhân viên xác nhận rõ hoặc nói '我幫您確認一下。').\n"
            "- Dùng đúng từ Đài Loan: 店員 (không 服務員), 結帳 (không 買單), 外帶, 內用, 外送 (không 外賣), 便當 (không 盒飯), 番茄 (không 西紅柿), 鳳梨 (không 菠蘿), 起司 (không 芝士), 微糖/無糖/去冰/少冰, 全素/蛋奶素.\n"
            "- KHÔNG tự bịa số tiền cụ thể hay số điện thoại; thống nhất dùng 台 (KHÔNG 臺).\n"
        )
    elif cat_slug == "cong-viec":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM CÔNG VIỆC (LAO ĐỘNG TẠI ĐÀI LOAN):\n"
            "- AN TOÀN BẮT BUỘC: CẤM đe dọa chủ/quản lý; CẤM khuyên bỏ trốn hoặc tự ý rời nơi làm trái phép (CẤM 逃跑, 落跑, 偷跑, 私自離開...); CẤM trích dẫn điều luật hay mức phạt cụ thể (không 勞基法第X條, 罰款X萬); CẤM hứa hẹn 1955 chắc chắn đòi được tiền hay thắng kiện trong cả `zh` lẫn `replies`.\n"
            "- Câu tranh chấp CHỈ mô tả sự việc khách quan, đặt câu hỏi lịch sự (請問、不好意思、主管、老闆), hoặc nhắc liên hệ đường dây 1955 (chỉ được dùng số 1955, không bịa số điện thoại hay tên công ty/môi giới cụ thể).\n"
            "- Dùng đúng từ Đài Loan: 薪水/薪資單 (không 工資), 加班, 請假, 病假, 休假, 排班, 勞健保 (không 社保), 合約/勞動契約, 仲介, 雇主, 主管, 移工, 看護/照服員, 工廠, 工地.\n"
            "- KHÔNG để khoảng trắng thừa giữa chữ Hán hoặc quanh {slot}; KHÔNG dùng ký tự Latin lẻ; thống nhất dùng 台 (KHÔNG 臺).\n"
        )
    elif cat_slug == "nha-o":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM NHÀ Ở (THUÊ NHÀ TẠI ĐÀI LOAN):\n"
            "- AN TOÀN BẮT BUỘC: CẤM cam kết pháp lý về lấy lại tiền cọc, hủy hợp đồng hay đuổi nhà (CẤM 一定可以拿回押金, 保證退押金, 依法必須退, 無條件解約, 房東不能趕你...) trong cả `zh` lẫn `replies`.\n"
            "- CẤM bịa tên chủ nhà, tên công ty môi giới, địa chỉ cụ thể, số tiền cố định hay số điện thoại.\n"
            "- Tập trung tình huống thực tế hằng ngày: hỏng thiết bị (dùng {appliance} không khoảng trắng quanh slot: 冷氣, 熱水器, 洗衣機, 網路, 門鎖, 電燈), quên chìa khóa, giờ đổ rác/phân loại rác, hỏi tiền điện nước/quản lý, hỏi quy định tiền cọc/ký hợp đồng, nhận gói hàng từ bảo vệ/quản lý tòa nhà.\n"
            "- Dùng đúng từ Đài Loan: 租屋 (không 租房), 房東, 押金, 房租, 水電費, 管理費, 管理員 (không 物業), 社區 (không 小區), 冷氣 (không 空調), 瓦斯 (không 煤氣/燃氣), 廁所 (không 衛生間), 垃圾車, 回收, 鑰匙, 門鎖, 退租.\n"
            "- KHÔNG để khoảng trắng thừa giữa chữ Hán hoặc quanh {slot}; KHÔNG dùng ký tự Latin lẻ; thống nhất dùng 台 (KHÔNG 臺).\n"
        )
    elif cat_slug == "sinh-vien":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM SINH VIÊN TẠI ĐÀI LOAN:\n"
            "- KHÔNG bịa tên trường đại học cụ thể (KHÔNG viết 師大, 台大, NTNU...), tên giảng viên, tên tòa nhà hay số điện thoại/giá tiền. Dùng cách nói chung: 學校, 國際處, 教務處, 圖書館, 宿舍, 學生餐廳.\n"
            "- Dùng đúng từ Đài Loan: 學生證, 在學證明, 加退選, 請假, 分組報告, 討論室, 宿舍, 門禁卡, 學生優惠, 學生餐廳, 社團, 冷氣 (không 空調), 列印 (không 打印), 影印 (không 複印), 行動電源 (không 充電寶).\n"
            "- Token ASCII kỹ thuật chỉ được dùng trong whitelist (WiFi, Wi-Fi, USB, PDF, A4, QR); KHÔNG dùng ký tự Latin lẻ, KHÔNG khoảng trắng giữa chữ Hán hoặc quanh {slot}; thống nhất dùng 台 (KHÔNG 臺).\n"
        )
    elif cat_slug == "cua-hang-tien-loi":
        cat_extra = (
            "\nQUY TẮC RIÊNG CHO NHÓM CỬA HÀNG TIỆN LỢI ĐÀI LOAN:\n"
            "- KHÔNG bịa tên chuỗi cửa hàng/thương hiệu riêng (KHÔNG viết 7-11, 全家, 萊爾富, OK超商, ibon, FamiPort, 蝦皮...), KHÔNG bịa giá tiền hay số điện thoại cụ thể. Dùng cách nói chung: 便利商店, 超商, 事務機, 網購包裹, 店員.\n"
            "- Dùng đúng từ Đài Loan: 便利商店/超商, 微波, 塑膠袋 (không 塑料袋), 載具, 發票, 取貨, 末三碼, 取貨付款, 寄貨, 包裹 (không 快遞), 悠遊卡, 儲值 (không 充值), 專用垃圾袋, 繳費, 列印 (không 打印), 影印 (không 複印), 餐具, 吸管.\n"
            "- Token ASCII kỹ thuật chỉ được dùng trong whitelist (USB, PDF, A4, QR, WiFi); KHÔNG dùng ký tự Latin lẻ, KHÔNG khoảng trắng giữa chữ Hán hoặc quanh {slot}; thống nhất dùng 台 (KHÔNG 臺).\n"
        )
    avoid_hint = (
        f"\nTránh trùng lặp với các câu đã có: {existing_zh[-15:]}"
        if existing_zh
        else ""
    )
    return (
        f"Sinh đúng {count} câu giao tiếp độc lập, đa dạng tình huống thực tế tại Đài Loan cho:\n"
        f"- Nhóm lớn: {cat_obj.name_vi} ({cat_slug})\n"
        f"- Nhóm con: {sub_obj.code} {sub_obj.name_vi} ({sub_slug})\n"
        f"- Mức khẩn cấp mặc định: {sub_obj.default_urgency}\n"
        f"- {slot_hint}{cat_extra}{avoid_hint}\n"
        f"Trả về JSON object có khóa 'items' chứa đúng {count} phần tử."
    )


def estimate_pilot_100_budget(config: LLMConfig, retry_buffer: int = 4) -> dict[str, Any]:
    """Estimate total LLM calls, USD cost (per-model official rates), and Free Tier / RPM limits."""
    gen_calls = len(PILOT_100_PLAN)
    eval_calls = 10  # 100 phrases / 10 per eval batch
    total_calls = gen_calls + eval_calls + retry_buffer

    gen_in = (gen_calls + retry_buffer) * 900
    gen_out = (gen_calls + retry_buffer) * 1800  # includes low-effort thinking tokens
    eval_in = eval_calls * 1600
    eval_out = eval_calls * 1100                 # includes low-effort thinking tokens

    gen_price = get_model_pricing(config.model)
    eval_price = get_model_pricing(config.eval_model)

    gen_usd = (gen_in / 1_000_000) * float(gen_price["input_per_1m"]) + (gen_out / 1_000_000) * float(gen_price["output_per_1m"])
    eval_usd = (eval_in / 1_000_000) * float(eval_price["input_per_1m"]) + (eval_out / 1_000_000) * float(eval_price["output_per_1m"])
    total_usd = gen_usd + eval_usd

    # Also compute post-Dec-1 rate if eval model has scheduled price change (e.g. gemini-4-argon)
    eval_usd_next = None
    if "input_per_1m_next" in eval_price:
        eval_usd_next = round(
            (eval_in / 1_000_000) * float(eval_price["input_per_1m_next"])
            + (eval_out / 1_000_000) * float(eval_price["output_per_1m_next"]),
            4,
        )

    delay = max(0.0, config.request_delay_sec)
    est_wall_sec = round(total_calls * (delay + 4.0))

    return {
        "llm_model": config.model or "(unset)",
        "llm_eval_model": config.eval_model or "(unset)",
        "distinct_eval_model": config.has_distinct_eval_model,
        "reasoning_effort": config.reasoning_effort,
        "request_delay_sec": delay,
        "max_retries_on_429": config.max_retries,
        "generation_calls": gen_calls,
        "evaluation_calls": eval_calls,
        "retry_buffer_calls": retry_buffer,
        "total_estimated_calls": total_calls,
        "estimated_tokens": {
            "generation_input": gen_in,
            "generation_output_incl_thinking": gen_out,
            "evaluation_input": eval_in,
            "evaluation_output_incl_thinking": eval_out,
        },
        "estimated_cost_usd_today": round(total_usd, 4),
        "estimated_cost_breakdown_usd": {
            "generation_model": round(gen_usd, 4),
            "evaluation_model_today": round(eval_usd, 4),
            "evaluation_model_after_2026_12_01": eval_usd_next,
        },
        "llm_budget_usd": config.max_budget_usd,
        "within_budget": total_usd <= config.max_budget_usd,
        "estimated_wall_time_sec": est_wall_sec,
        "free_tier_assessment": {
            "generation_model_free_tier": gen_price.get("free_tier_available"),
            "generation_model_note": gen_price.get("free_tier_note"),
            "evaluation_model_free_tier": eval_price.get("free_tier_available"),
            "evaluation_model_note": eval_price.get("free_tier_note"),
            "free_tier_rpm_rpd_guidance": (
                "Gói Free Tier Gemini thường giới hạn ~5–15 RPM và ~20–250 RPD tùy model/tài khoản "
                "(xem hạn mức thực tế tại https://aistudio.google.com/rate-limit). "
                "Với 19+4=23 lượt gọi sinh câu và độ trễ 4s/lượt (<=15 RPM), có thể cần nâng delay lên 6–12s nếu tài khoản giới hạn 5–10 RPM, "
                "và lưu ý nếu RPD của gói miễn phí là 20 lượt/ngày thì 19 nhóm con đã sát trần ngày!"
            ),
        },
    }


def _norm_key(s: str) -> str:
    return re.sub(r"[\s，。？！、,.?!\"'「」]", "", s).lower()


def enrich_raw_llm_item(
    raw: dict[str, Any],
    cat_slug: str,
    sub_slug: str,
    seq: int,
    model_name: str,
    slots_catalog: dict[str, list[dict]],
    number_one_reading: NumberOneReading = "yao",
) -> Phrase:
    """Convert raw LLM item into a fully enriched, linted Phrase using deterministic code."""
    cat_obj, sub_obj = SUB_BY_PAIR[(cat_slug, sub_slug)]
    pid = f"{cat_obj.prefix}-{sub_obj.index:03d}-{seq:03d}"

    vi = str(raw["vi"]).strip()
    if has_cjk(vi) or not is_valid_vi_script(vi):
        raise ValueError(f"Field 'vi' on {pid} contains non-Vietnamese/disallowed script: {vi!r}")
    vi_safety = lint_safety(vi, category=cat_slug, field="vi", phrase_id=pid)
    if vi_safety:
        raise TaiwanLintError(f"Field 'vi' on {pid} failed Tier-1 safety lint: {vi_safety}")

    zh = normalize_to_taiwan(str(raw["zh"]).strip()).replace("錢包", "皮夾")
    raw_alts = raw.get("zhAlternatives")
    alts = [
        normalize_to_taiwan(str(a).strip()).replace("錢包", "皮夾")
        for a in (raw_alts if isinstance(raw_alts, list) else [])
        if isinstance(a, str) and a.strip()
    ]

    # Verify Tier-1 Taiwan lint & safety lint on main zh & alternatives (fail hard if violated)
    for field_name, txt in [("zh", zh)] + [(f"zhAlternatives[{i}]", a) for i, a in enumerate(alts)]:
        errs = [v for v in lint_taiwan_text(txt, field=field_name, phrase_id=pid) if v.severity == "error"]
        errs.extend(lint_zh_anomalies(txt, field=field_name, phrase_id=pid, category=cat_slug))
        errs.extend(lint_safety(txt, category=cat_slug, field=field_name, phrase_id=pid))
        if errs:
            raise TaiwanLintError(f"Generated phrase {pid} failed Tier-1 lint: {errs}")

    # Collect Tier-2 warnings (excluding unverified_entity which has its own dedicated flag)
    all_t2 = [v for v in lint_taiwan_text(zh, field="zh", phrase_id=pid) if v.severity == "warning"]
    tier2_vocab_warns = [w for w in all_t2 if w.rule != "unverified_entity"]

    # Deterministic code-only pinyin, pinyinSpoken, viRead, viReadWarn
    py = generate_pinyin(zh, number_one_reading=number_one_reading)
    py_spoken, _ = generate_spoken_pinyin(zh, number_one_reading=number_one_reading)
    viread, vr_warns = generate_viread(zh, number_one_reading=number_one_reading)

    # Replies: MUST be non-empty list of valid {zh, vi} dicts with NO CJK in vi!
    replies: list[ReplyItem] = []
    raw_replies = raw.get("replies")
    if not isinstance(raw_replies, list) or not raw_replies:
        raise ValueError(f"Malformed/empty replies on {pid}: expected list of {{zh, vi}}")
    for idx, rep in enumerate(raw_replies):
        if not isinstance(rep, dict):
            raise ValueError(f"Malformed reply[{idx}] on {pid}: expected dict {{zh, vi}}, got {type(rep).__name__}")
        rzh = normalize_to_taiwan(str(rep.get("zh", "")).strip()).replace("錢包", "皮夾")
        rvi = str(rep.get("vi", "")).strip()
        if not rzh or not rvi:
            raise ValueError(f"Empty zh/vi in reply[{idx}] on {pid}")
        if has_cjk(rvi) or not is_valid_vi_script(rvi):
            raise ValueError(f"Disallowed non-Vietnamese script in replies[{idx}].vi on {pid}: {rvi!r}")
        r_errs = [v for v in lint_taiwan_text(rzh, field=f"replies[{idx}].zh", phrase_id=pid) if v.severity == "error"]
        r_errs.extend(lint_zh_anomalies(rzh, field=f"replies[{idx}].zh", phrase_id=pid, category=cat_slug))
        r_errs.extend(lint_safety(rzh, category=cat_slug, field=f"replies[{idx}].zh", phrase_id=pid))
        r_errs.extend(lint_safety(rvi, category=cat_slug, field=f"replies[{idx}].vi", phrase_id=pid))
        r_errs.extend(lint_reply_safety(rzh, field=f"replies[{idx}].zh", phrase_id=pid))
        r_errs.extend(lint_reply_safety(rvi, field=f"replies[{idx}].vi", phrase_id=pid))
        if r_errs:
            raise TaiwanLintError(f"Reply {idx} on {pid} failed Tier-1 lint: {r_errs}")
        replies.append(
            ReplyItem(zh=rzh, pinyin=generate_pinyin(rzh, number_one_reading=number_one_reading), vi=rvi)
        )

    # Slots & rendered slotVariants (with full lint + context sandhi!)
    detected_slots = list(dict.fromkeys(re.findall(r"\{([a-z0-9_]+)\}", zh)))
    slot_variants = (
        render_slot_variants(vi, zh, slots_catalog=slots_catalog, number_one_reading=number_one_reading)
        if detected_slots
        else []
    )

    reg = str(raw.get("register", "polite")).strip().lower()
    if reg not in ("formal", "polite", "casual", "urgent"):
        reg = "urgent" if sub_obj.default_urgency == "emergency" else "polite"

    urg = str(raw.get("urgency", sub_obj.default_urgency)).strip().lower()
    if urg not in ("emergency", "high", "normal"):
        urg = sub_obj.default_urgency
    if sub_slug == "suc-khoe-tinh-than":
        urg = "high"

    # Mandatory safety disclaimer & verified routing enforcement
    disclaimer = sub_obj.default_disclaimer
    if cat_slug == "kham-benh":
        disclaimer = "medical"
    if sub_slug == "suc-khoe-tinh-than":
        routing = ["119", "1925"]
    elif sub_slug in ("doi-chu-chuyen-viec-1955", "ep-lam-viec-giu-giay-to-1955"):
        routing = ["1955"]
    else:
        routing = []
    regen_when_strong = ("lite" in (model_name or "").lower()) and cat_slug in (
        "cong-viec",
        "nha-o",
        "sinh-vien",
        "cua-hang-tien-loi",
    )

    # Unverified proper nouns across zh, zhAlternatives, and replies[*].zh
    unverified_entities: list[str] = []
    for txt in [zh, *alts, *(r.zh for r in replies)]:
        for ent in detect_unverified_entities(txt):
            if ent not in unverified_entities:
                unverified_entities.append(ent)

    notes_parts: list[str] = []
    if unverified_entities:
        notes_parts.append(f"tên riêng chưa xác minh ({', '.join(unverified_entities)})")
    if tier2_vocab_warns:
        notes_parts.append(
            "Lint cảnh báo (Tầng 2): " + "; ".join(f"{w.found}->{w.suggestion}" for w in tier2_vocab_warns)
        )
    if "著火" in zh:
        notes_parts.append("cần người Đài chọn (著火 vs 失火了/發生火災了)")
    matched_nums = (
        extract_numbers_3plus(zh)
        + extract_numbers_3plus(vi)
        + [n for r in replies for n in (extract_numbers_3plus(r.zh) + extract_numbers_3plus(r.vi))]
    )
    allowed_hits = sorted({n for n in matched_nums if n in ALLOWED_EMERGENCY_NUMBERS})
    if allowed_hits:
        notes_parts.append(f"cần xác minh nguồn (Giai đoạn E: {', '.join(allowed_hits)})")
        notes_parts.append(f"cần người Đài xác nhận cách đọc số ({', '.join(allowed_hits)})")
    if any("chuỗi ≥3 thanh 3" in w for w in vr_warns):
        notes_parts.append("Cần duyệt nhịp biến điệu chuỗi ≥3 thanh 3")
    if any("đa âm - cần người xác nhận" in w for w in vr_warns):
        notes_parts.append(next(w for w in vr_warns if "đa âm - cần người xác nhận" in w))

    return Phrase(
        id=pid,
        category=cat_slug,
        sub=sub_slug,
        vi=vi,
        zh=zh,
        zhAlternatives=alts,
        pinyin=py,
        pinyinSpoken=py_spoken,
        viRead=viread,
        viReadWarn=vr_warns,
        replies=replies,
        tags=[
            str(t).strip()
            for t in (raw.get("tags") if isinstance(raw.get("tags"), list) else [])
            if str(t).strip()
        ][:12],
        slots=detected_slots,
        slotVariants=slot_variants,
        register=reg,
        urgency=urg,
        disclaimer=disclaimer,
        routing=routing,
        generatorModel=model_name,
        regenerateWhenStrongModelAvailable=regen_when_strong,
        source=SourceInfo(
            type="llm",
            ref="",
            author=model_name,
            license="project-owned",
        ),
        qualityFlag="ok",
        reviewed=False,
        reviewedBy=None,
        reviewedAt=None,
        reviewNotes=" | ".join(notes_parts),
    )


def _validate_emergency_constraints(cat_slug: str, vi: str, zh: str) -> str | None:
    """Return rejection reason if phrase violates hard constraints, else None."""
    if has_cjk(vi):
        return "cjk_in_vi"
    if not is_valid_vi_script(vi):
        return "non_vietnamese_script_in_vi"
    if cat_slug == "khan-cap":
        if "這裡{place}" in zh:
            return "bad_slot_pattern_zheli_place"
        for num in set(extract_numbers_3plus(zh) + extract_numbers_3plus(vi)):
            if num not in ALLOWED_EMERGENCY_NUMBERS:
                return f"disallowed_phone_or_number:{num}"
    elif cat_slug == "kham-benh":
        for num in set(extract_numbers_3plus(zh) + extract_numbers_3plus(vi)):
            if num not in ("119", "1925"):
                return f"disallowed_medical_number:{num}"
    elif cat_slug in ("giao-thong", "an-uong", "nha-o", "sinh-vien", "cua-hang-tien-loi"):
        if "這裡{place}" in zh:
            return "bad_slot_pattern_zheli_place"
        for num in set(extract_numbers_3plus(zh) + extract_numbers_3plus(vi)):
            return f"disallowed_invented_number:{num}"
    elif cat_slug == "cong-viec":
        for num in set(extract_numbers_3plus(zh) + extract_numbers_3plus(vi)):
            if num != "1955":
                return f"disallowed_labor_number:{num}"
    return None


def _has_valid_replies(raw_item: Any) -> bool:
    """Return True iff raw_item.replies is a non-empty list of valid {zh, vi} dicts without foreign scripts in vi."""
    if not isinstance(raw_item, dict):
        return False
    raw_replies = raw_item.get("replies")
    if not isinstance(raw_replies, list) or not raw_replies:
        return False
    for rep in raw_replies:
        if not isinstance(rep, dict):
            return False
        rzh = str(rep.get("zh", "")).strip()
        rvi = str(rep.get("vi", "")).strip()
        if not rzh or not rvi or has_cjk(rvi) or not is_valid_vi_script(rvi):
            return False
    return True


def generate_pilot_100(
    client: OpenAICompatibleClient,
    seed: int = 42,
    out_path: Path = Path("data/pilot_100.json"),
    categories: tuple[str, ...] = ("khan-cap", "kham-benh"),
    number_one_reading: NumberOneReading = "yao",
    max_reply_retries: int = 2,
) -> tuple[PhraseDataset, list[str], list[dict[str, str]]]:
    """Generate pilot phrases (Khẩn cấp first, then Y tế), saving progress incrementally
    via prompt-hash cache so any HTTP 429 daily limit pauses cleanly and resumes later.

    If LLM returns malformed `replies` (not `{zh, vi}` dicts), retries up to `max_reply_retries`
    times before rejecting malformed items.
    Returns (dataset_so_far, remaining_subcategories_if_paused, rejected_items_log).
    """
    from scripts.llm_client import QuotaExhaustedError

    slots_catalog = load_slots_data()
    all_phrases: list[Phrase] = []
    seen_zh: set[str] = set()
    seen_vi: set[str] = set()
    existing_zh_list: list[str] = []
    rejected_log: list[dict[str, str]] = []

    selected_plan = [row for row in (PILOT_100_PLAN + DOT3_PLAN + DOT4_PLAN + DOT5_PLAN) if row[0] in categories]
    remaining: list[str] = []

    for idx, (cat_slug, sub_slug, target_n, allowed_slots) in enumerate(selected_plan):
        logger.info("Generating %d phrases for %s/%s...", target_n, cat_slug, sub_slug)
        prompt = build_generation_prompt(cat_slug, sub_slug, target_n, allowed_slots, existing_zh_list)
        resp: dict[str, Any] = {}
        try:
            for attempt in range(max_reply_retries + 1):
                cur_prompt = (
                    prompt
                    if attempt == 0
                    else prompt
                    + "\n\nLƯU Ý SỬA LỖI SCHEMA: Trường `replies` BẮT BUỘC là mảng object "
                    '[{"zh": "...", "vi": "..."}], KHÔNG trả chuỗi trần và KHÔNG để chữ Hán trong `vi`.'
                )
                resp = client.chat_json(
                    GEN_SYSTEM_PROMPT,
                    cur_prompt,
                    temperature=0.35,
                    bypass_cache=(attempt > 0),
                )
                cand_items = resp.get("items", []) if isinstance(resp, dict) else []
                if cand_items and all(_has_valid_replies(it) for it in cand_items if isinstance(it, dict)):
                    break
                if attempt < max_reply_retries:
                    logger.warning(
                        "Malformed replies in %s/%s (attempt %d/%d) — retrying...",
                        cat_slug,
                        sub_slug,
                        attempt + 1,
                        max_reply_retries + 1,
                    )
        except QuotaExhaustedError as exc:
            logger.warning("Daily quota reached at %s/%s: %s. Saving partial progress!", cat_slug, sub_slug, exc)
            remaining = [f"{c}/{s}" for c, s, _, _ in selected_plan[idx:]]
            break

        items = resp.get("items", []) if isinstance(resp, dict) else []
        seq = 0
        for raw_item in items:
            if seq >= target_n:
                break
            if not isinstance(raw_item, dict):
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": "non_dict_item", "vi": "", "zh": str(raw_item)[:80]})
                continue
            raw_vi = str(raw_item.get("vi", "")).strip()
            raw_zh = str(raw_item.get("zh", "")).strip()
            zh_norm = _norm_key(raw_zh)
            vi_norm = _norm_key(raw_vi)
            if not zh_norm or not vi_norm:
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": "empty_text", "vi": raw_vi, "zh": raw_zh})
                continue
            if zh_norm in seen_zh or vi_norm in seen_vi:
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": "duplicate_phrase", "vi": raw_vi, "zh": raw_zh})
                continue
            if not _has_valid_replies(raw_item):
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": "malformed_replies", "vi": raw_vi, "zh": raw_zh})
                continue
            emg_err = _validate_emergency_constraints(cat_slug, raw_vi, raw_zh)
            if emg_err is not None:
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": emg_err, "vi": raw_vi, "zh": raw_zh})
                continue
            try:
                phrase = enrich_raw_llm_item(
                    raw_item,
                    cat_slug=cat_slug,
                    sub_slug=sub_slug,
                    seq=seq + 1,
                    model_name=client.config.model,
                    slots_catalog=slots_catalog,
                    number_one_reading=number_one_reading,
                )
            except (TaiwanLintError, KeyError, ValueError) as exc:
                rejected_log.append(
                    {"sub": f"{cat_slug}/{sub_slug}", "reason": f"validation_error:{type(exc).__name__}:{exc}", "vi": raw_vi, "zh": raw_zh}
                )
                continue
            seq += 1
            seen_zh.add(_norm_key(phrase.zh))
            seen_vi.add(_norm_key(phrase.vi))
            existing_zh_list.append(phrase.zh)
            all_phrases.append(phrase)

    phrase_dicts = [p.model_dump(by_alias=True) for p in all_phrases]
    if phrase_dicts:
        lint_phrase_records(phrase_dicts, fail_on_error=True)

    phase_label = f"B-pilot-{'-'.join(categories)}"
    if remaining:
        phase_label += "-partial"

    dataset = PhraseDataset(
        meta=PhraseDatasetMeta(
            viReadVersion=VIREAD_VERSION,
            numberOneReading=number_one_reading,
            seed=seed,
            generatedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            phase=phase_label,
        ),
        phrases=all_phrases,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return dataset, remaining, rejected_log

"""Build data/recipes.json — 30 offline Vietnamese home-cooked recipes tailored for students in Taipei.

All ingredient Traditional Chinese (Taiwan supermarket) names are verified with:
- scripts.taiwan_lint (0 Tier-1 errors, 0 Mainland terms: no 土豆, 西紅柿, 捲心菜, 肉末, 生抽, 老抽)
- scripts.pinyin_gen.generate_pinyin (deterministic code-generated pinyin)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.pinyin_gen import generate_pinyin
from scripts.taiwan_lint import TaiwanLintError, lint_taiwan_text, lint_zh_anomalies

OUT_PATH = Path("data/recipes.json")

# Curated 30 Vietnamese home-cooked dishes (10 mon-man, 7 mon-canh, 6 mon-xao-rau, 7 nhanh-noi-com)
RAW_RECIPES: list[dict[str, Any]] = [
    # ===================== 1. MÓN MẶN (10 món) =====================
    {
        "id": "rec-001",
        "slug": "thit-kho-trung",
        "name": "Thịt kho trứng",
        "category": "mon-man",
        "timeMinutes": 45,
        "servings": "2 người (ăn 2 bữa)",
        "equipment": ["Bếp đơn", "Nồi cơm điện"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Thịt ba chỉ", "amount": "300g", "zh": "五花肉", "note": "Mua khay cắt sẵn ở siêu thị PX Mart / Carrefour"},
            {"vi": "Trứng gà", "amount": "3 quả", "zh": "雞蛋", "note": "Hoặc dùng trứng cút 鳥蛋 cho nhanh thấm"},
            {"vi": "Nước mắm", "amount": "2 thìa canh", "zh": "魚露", "note": "Quầy gia vị Đông Nam Á hoặc tiệm tạp hóa Việt"},
            {"vi": "Hành tím", "amount": "2 củ", "zh": "紅蔥頭", "note": "Có bán gói nhỏ ở siêu thị hoặc chợ truyền thống"},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Đường", "amount": "2 thìa canh", "zh": "二砂糖", "note": "Đường vàng Đài Loan thắng màu rất đẹp"},
            {"vi": "Nước dừa tươi (tùy chọn)", "amount": "200ml", "zh": "椰子水", "note": "Dùng hộp nước dừa đóng chai ở siêu thị hoặc thay bằng nước lọc"},
        ],
        "steps": [
            "Luộc trứng 7–8 phút, ngâm nước lạnh rồi bóc vỏ. Thịt ba chỉ rửa sạch, cắt miếng vuông vừa ăn.",
            "Ướp thịt với hành tím băm, tỏi băm, 1 thìa canh nước mắm, chút tiêu trong 15 phút.",
            "Cho 1 thìa canh đường + 1 thìa nước vào nồi, đun lửa nhỏ đến khi đường chuyển màu cánh gián thì cho thịt vào đảo săn.",
            "Đổ nước dừa (hoặc nước lọc) xâm xấp mặt thịt, nêm thêm 1 thìa nước mắm và 1 thìa đường, cho trứng đã bóc vào.",
            "Đậy nắp kho lửa nhỏ 30–35 phút (hoặc bấm nấu nồi cơm điện 1 lượt) đến khi thịt mềm, nước hơi sánh là xong.",
        ],
        "taiwanTip": "Nếu không có nước dừa tươi, bạn có thể dùng nước lọc pha thêm 1 thìa nước tương Đài Loan (醬油) cho thịt lên màu đẹp và thơm đậm.",
    },
    {
        "id": "rec-002",
        "slug": "thit-rang-chay-canh",
        "name": "Thịt rang cháy cạnh",
        "category": "mon-man",
        "timeMinutes": 20,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Thịt ba chỉ", "amount": "250g", "zh": "五花肉", "note": "Chọn miếng có cả nạc lẫn mỡ sẽ không bị khô"},
            {"vi": "Hành tím", "amount": "2 củ", "zh": "紅蔥頭", "note": ""},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Nước mắm", "amount": "1.5 thìa canh", "zh": "魚露", "note": "Quầy gia vị Đông Nam Á"},
            {"vi": "Đường", "amount": "1 thìa cà phê", "zh": "砂糖", "note": ""},
            {"vi": "Tiêu xay", "amount": "1/2 thìa cà phê", "zh": "黑胡椒粉", "note": ""},
        ],
        "steps": [
            "Thịt ba chỉ thái lát mỏng khoảng 0.5 cm. Hành tím băm nhỏ, hành lá cắt khúc.",
            "Cho thịt vào chảo chống dính khô (không cần dầu), đảo lửa vừa cho thịt ra bớt mỡ và xém vàng hai mặt.",
            "Chắt bớt dầu mỡ thừa trong chảo, cho hành tím vào phi thơm khoảng 30 giây.",
            "Pha nước mắm + đường + 1 thìa nước lọc, rưới đều vào chảo, đảo nhanh tay lửa nhỏ 2–3 phút cho nước sốt bám bóng miếng thịt.",
            "Rắc tiêu xay và hành lá vào đảo đều rồi tắt bếp, ăn nóng với cơm trắng.",
        ],
        "taiwanTip": "Siêu thị Đài Loan có bán khay ba chỉ thái lát sẵn (五花肉片) dùng ăn lẩu/nướng, mua về rang cháy cạnh cực nhanh mà không cần thái nhiều.",
    },
    {
        "id": "rec-003",
        "slug": "dau-hu-sot-ca-chua",
        "name": "Đậu hũ sốt cà chua",
        "category": "mon-man",
        "timeMinutes": 15,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Đậu hũ non hoặc đậu hũ trắng", "amount": "1 hộp (300g)", "zh": "板豆腐", "note": "Đậu hũ cứng 板豆腐 chiên dễ hơn đậu hũ non 嫩豆腐"},
            {"vi": "Cà chua", "amount": "2 quả lớn", "zh": "牛番茄", "note": "Loại cà chua to ở siêu thị Đài Loan gọi là 牛番茄"},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Hành tím", "amount": "1 củ", "zh": "紅蔥頭", "note": ""},
            {"vi": "Nước mắm", "amount": "1 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Dầu ăn", "amount": "2 thìa canh", "zh": "食用油", "note": ""},
        ],
        "steps": [
            "Đậu hũ cắt miếng vuông dày 1.5 cm, thấm khô bằng khăn giấy. Cà chua bỏ hạt, thái hạt lựu.",
            "Làm nóng 2 thìa dầu ăn trên chảo chống dính, chiên đậu hũ lửa vừa cho vàng đều các mặt rồi gắp ra đĩa.",
            "Dùng lại chảo, phi thơm hành tím rồi cho cà chua vào xào nhuyễn với chút muối và 3 thìa nước lọc.",
            "Nêm nước mắm và 1/2 thìa cà phê đường cho dịu vị chua, thả đậu hũ vào rim lửa nhỏ 5 phút để đậu thấm sốt.",
            "Rắc hành lá thái nhỏ lên trên, tắt bếp và dùng nóng.",
        ],
        "taiwanTip": "Muốn tiết kiệm thời gian chiên, bạn có thể mua sẵn đậu hũ chiên (油豆腐) ở siêu thị Đài Loan rồi cho thẳng vào sốt cà chua.",
    },
    {
        "id": "rec-004",
        "slug": "trung-chien-thit-bam",
        "name": "Trứng chiên thịt bằm",
        "category": "mon-man",
        "timeMinutes": 12,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Trứng gà", "amount": "3 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Thịt heo bằm", "amount": "100g", "zh": "豬絞肉", "note": "Chọn loại ít mỡ 細絞肉 ở tủ lạnh siêu thị"},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Hành tím", "amount": "1 củ", "zh": "紅蔥頭", "note": ""},
            {"vi": "Nước mắm", "amount": "1 thìa cà phê", "zh": "魚露", "note": ""},
            {"vi": "Tiêu xay", "amount": "1/3 thìa cà phê", "zh": "黑胡椒粉", "note": ""},
        ],
        "steps": [
            "Phi thơm hành tím với 1 thìa dầu, cho thịt heo bằm vào xào chín tơi với chút tiêu và nước mắm rồi trút ra bát.",
            "Đập 3 quả trứng vào bát, thêm hành lá thái nhỏ, 1/2 thìa cà phê nước mắm và phần thịt bằm đã xào, đánh đều.",
            "Làm nóng 1 thìa dầu trên chảo chống dính lửa vừa, đổ hỗn hợp trứng thịt vào dàn đều.",
            "Đậy nắp 2 phút cho mặt trên se lại, lật nhẹ chiên thêm 1–2 phút cho vàng thơm hai mặt là hoàn thành.",
        ],
        "taiwanTip": "Xào thịt bằm (豬絞肉) chín trước khi trộn vào trứng giúp miếng trứng không bị sống bên trong và dậy mùi thơm hơn.",
    },
    {
        "id": "rec-005",
        "slug": "ga-kho-gung",
        "name": "Gà kho gừng",
        "category": "mon-man",
        "timeMinutes": 30,
        "servings": "2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Đùi gà lọc xương hoặc cánh gà", "amount": "300g", "zh": "去骨雞腿肉", "note": "Đùi gà lọc xương ở siêu thị Đài rất mềm và dễ cắt"},
            {"vi": "Gừng tươi", "amount": "1 nhánh (30g)", "zh": "嫩薑", "note": "Dùng gừng non 嫩薑 hoặc gừng già 老薑 đều ngon"},
            {"vi": "Hành tím", "amount": "2 củ", "zh": "紅蔥頭", "note": ""},
            {"vi": "Nước mắm", "amount": "2 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
            {"vi": "Đường", "amount": "1.5 thìa cà phê", "zh": "二砂糖", "note": ""},
        ],
        "steps": [
            "Thịt gà rửa sạch với chút muối, cắt miếng vừa ăn. Gừng cạo vỏ, thái sợi mảnh.",
            "Ướp gà với 1/2 lượng gừng, hành tím băm, nước mắm, nước tương và tiêu trong 15 phút.",
            "Làm nóng 1 thìa dầu, cho đường vào thắng nhẹ màu vàng nâu rồi trút gà vào đảo săn lửa vừa 3–4 phút.",
            "Thêm 100ml nước lọc và phần gừng còn lại, đậy nắp kho lửa nhỏ 15 phút cho gà chín mềm, nước sốt sệt lại.",
            "Nêm lại vừa ăn, rắc chút tiêu xay và ăn nóng rất hợp những ngày Đài Bắc mưa lạnh.",
        ],
        "taiwanTip": "Gà đùi lọc xương (去骨雞腿排) ở PX Mart đóng khay 1–2 miếng vừa đủ cho sinh viên ở một mình, không cần chặt xương ồn ào.",
    },
    {
        "id": "rec-006",
        "slug": "suon-xao-chua-ngot",
        "name": "Sườn xào chua ngọt",
        "category": "mon-man",
        "timeMinutes": 35,
        "servings": "2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Trung bình",
        "ingredients": [
            {"vi": "Sườn heo chặt sẵn", "amount": "300g", "zh": "豬小排", "note": "Chọn 豬小排 hoặc 排骨 đã chặt khúc sẵn ở siêu thị"},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Tương cà", "amount": "2 thìa canh", "zh": "番茄醬", "note": ""},
            {"vi": "Giấm gạo", "amount": "1.5 thìa canh", "zh": "白醋", "note": "Hoặc dùng nước cốt chanh 檸檬汁"},
            {"vi": "Đường", "amount": "1.5 thìa canh", "zh": "砂糖", "note": ""},
            {"vi": "Nước mắm", "amount": "1 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Bột năng / bột bắp", "amount": "1 thìa canh", "zh": "太白粉", "note": "Giúp sườn chiên giòn ngoài, mềm trong"},
        ],
        "steps": [
            "Chần sườn qua nước sôi 3 phút rồi rửa sạch. Luộc sơ lại 10 phút với chút muối cho sườn mềm, vớt ra để ráo.",
            "Áo nhẹ 1 lớp mỏng bột năng lên sườn, áp chảo với 2 thìa dầu lửa vừa đến khi sườn vàng đều các cạnh rồi gắp ra.",
            "Pha sốt: tương cà + giấm + đường + nước mắm + 3 thìa nước lọc, khuấy tan.",
            "Phi thơm tỏi băm trên chảo, đổ chén sốt vào đun sôi lăn tăn rồi thả sườn vào đảo đều lửa nhỏ 5 phút cho sốt bám bóng.",
            "Rắc chút hành lá hoặc mè rang nếu thích rồi dọn ra đĩa.",
        ],
        "taiwanTip": "Luộc sơ sườn 10 phút trước khi áp chảo giúp dùng rất ít dầu mà sườn vẫn chín mềm, không bị bắn dầu khắp bếp phòng trọ.",
    },
    {
        "id": "rec-007",
        "slug": "tom-rim-man-ngot",
        "name": "Tôm rim mặn ngọt",
        "category": "mon-man",
        "timeMinutes": 15,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Tôm tươi hoặc tôm bóc vỏ", "amount": "250g", "zh": "白蝦", "note": "Tôm bóc vỏ sẵn là 蝦仁, mua đông lạnh rất tiện"},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Hành lá", "amount": "1 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Nước mắm", "amount": "1.5 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Đường", "amount": "1 thìa canh", "zh": "二砂糖", "note": ""},
            {"vi": "Tiêu xay", "amount": "1/2 thìa cà phê", "zh": "黑胡椒粉", "note": ""},
        ],
        "steps": [
            "Tôm cắt râu, rút chỉ lưng, rửa sạch để ráo. Ướp tôm với 1/2 thìa nước mắm và tiêu trong 5 phút.",
            "Phi thơm tỏi băm với 1 thìa dầu ăn trên chảo lửa vừa, cho tôm vào đảo nhanh 2 phút đến khi tôm chuyển màu đỏ cam.",
            "Pha 1 thìa nước mắm + 1 thìa đường + 2 thìa nước lọc, đổ vào chảo tôm.",
            "Rim lửa nhỏ 3–4 phút, đảo đều tay cho nước sốt keo sánh bám quanh con tôm.",
            "Rắc hành lá thái nhỏ và thêm chút tiêu rồi tắt bếp.",
        ],
        "taiwanTip": "Tôm trắng đông lạnh (冷凍白蝦 hoặc 冷凍蝦仁) ở siêu thị Đài giá mềm và bảo quản ngăn đá được cả tháng.",
    },
    {
        "id": "rec-008",
        "slug": "ca-basa-ap-chao-mam-toi",
        "name": "Cá basa áp chảo sốt mắm tỏi",
        "category": "mon-man",
        "timeMinutes": 18,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Phi lê cá basa (hoặc cá hồi)", "amount": "250g", "zh": "巴沙魚片", "note": "Cá basa phi lê 巴沙魚片 (siêu thị hay ghi 多利魚) rẻ, không xương; cá hồi là 鮭魚"},
            {"vi": "Tỏi", "amount": "4 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Ớt tươi (tùy chọn)", "amount": "1 quả", "zh": "辣椒", "note": ""},
            {"vi": "Nước mắm", "amount": "1.5 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Đường", "amount": "1 thìa canh", "zh": "砂糖", "note": ""},
            {"vi": "Chanh tươi", "amount": "1/2 quả", "zh": "檸檬", "note": ""},
        ],
        "steps": [
            "Rã đông cá basa, thấm thật khô bằng khăn giấy, cắt miếng vừa ăn và rắc chút muối tiêu.",
            "Áp chảo cá với 1.5 thìa dầu lửa vừa, mỗi mặt 3–4 phút cho vàng giòn rồi vớt ra đĩa.",
            "Pha sốt: nước mắm + đường + 2 thìa nước lọc + nước cốt chanh + tỏi ớt băm.",
            "Lau bớt dầu trong chảo, đổ chén sốt mắm tỏi vào đun sôi nhẹ 1 phút cho hơi sánh.",
            "Cho cá vào lật nhanh 2 mặt cho thấm sốt (hoặc rưới trực tiếp lên đĩa cá) và ăn ngay.",
        ],
        "taiwanTip": "Siêu thị toàn Đài Loan đều có khay cá basa phi lê (巴沙魚) giá rất sinh viên, không xương dăm và ít mùi tanh.",
    },
    {
        "id": "rec-009",
        "slug": "thit-bo-xao-hanh-tay",
        "name": "Thịt bò xào hành tây",
        "category": "mon-man",
        "timeMinutes": 15,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Thịt bò thái lát mỏng", "amount": "200g", "zh": "牛肉片", "note": "Mua khay thịt bò lát lẩu 牛五花 hoặc 嫩肩牛肉片"},
            {"vi": "Hành tây", "amount": "1 củ vừa", "zh": "洋蔥", "note": ""},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Dầu hào", "amount": "1 thìa canh", "zh": "蠔油", "note": ""},
            {"vi": "Nước tương", "amount": "1/2 thìa canh", "zh": "醬油", "note": ""},
            {"vi": "Hành lá hoặc ngò rí", "amount": "1 ít", "zh": "青蔥", "note": ""},
        ],
        "steps": [
            "Ướp thịt bò với dầu hào, nước tương, 1/2 thìa dầu ăn và tiêu trong 10 phút cho mềm.",
            "Hành tây bóc vỏ, bổ múi cau mỏng. Tỏi băm nhỏ.",
            "Phi thơm 1/2 chỗ tỏi trên chảo lửa lớn, cho thịt bò vào xào nhanh 1 phút vừa tái thì trút ngay ra đĩa.",
            "Cho thêm chút dầu và phần tỏi còn lại, xào hành tây lửa lớn 2 phút đến khi hành vừa trong và giòn ngọt.",
            "Trút thịt bò vào đảo chung 30 giây, rắc hành lá và tiêu rồi tắt bếp ngay để thịt không dai.",
        ],
        "taiwanTip": "Nên xào thịt bò thật nhanh ở lửa lớn rồi múc ra trước khi xào hành tây để bò mềm mọng và hành vẫn giòn.",
    },
    {
        "id": "rec-010",
        "slug": "trung-hap-thit-bam",
        "name": "Trứng hấp thịt bằm",
        "category": "mon-man",
        "timeMinutes": 20,
        "servings": "1–2 người",
        "equipment": ["Nồi cơm điện"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Trứng gà", "amount": "2 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Thịt heo bằm", "amount": "120g", "zh": "豬絞肉", "note": ""},
            {"vi": "Nấm hương hoặc mộc nhĩ (tùy chọn)", "amount": "2 tai", "zh": "乾香菇", "note": "Hoặc dùng nấm mèo 黑木耳 thái nhỏ"},
            {"vi": "Hành lá", "amount": "1 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Nước mắm", "amount": "1 thìa cà phê", "zh": "魚露", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
        ],
        "steps": [
            "Trộn đều thịt heo bằm, trứng gà, nấm thái nhỏ, hành lá, nước mắm, tiêu và 2 thìa canh nước lọc trong bát chịu nhiệt.",
            "Dùng màng bọc thực phẩm bọc miệng bát (chọc vài lỗ nhỏ) hoặc đậy đĩa nhỏ để nước không nhỏ vào mặt trứng.",
            "Đặt bát lên xửng hấp trong nồi cơm điện (có thể hấp cùng lúc khi đang nấu cơm), hấp khoảng 15–18 phút.",
            "Xiên tăm vào giữa thấy khô ráo là chín, rưới 1 thìa cà phê nước tương lên mặt và ăn nóng với cơm.",
        ],
        "taiwanTip": "Món này tận dụng cực tốt nồi cơm điện Đài Loan (電鍋): nấu cơm phía dưới, đặt bát trứng thịt lên khay hấp phía trên là có ngay bữa cơm gọn gàng.",
    },

    # ===================== 2. MÓN CANH (7 món) =====================
    {
        "id": "rec-011",
        "slug": "canh-trung-ca-chua",
        "name": "Canh trứng cà chua (canh mây)",
        "category": "mon-canh",
        "timeMinutes": 10,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Cà chua", "amount": "2 quả", "zh": "牛番茄", "note": ""},
            {"vi": "Trứng gà", "amount": "2 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Hạt nêm", "amount": "1 thìa cà phê", "zh": "鮮味炒手", "note": "Hạt nêm phổ biến nhất ở siêu thị Đài Loan"},
            {"vi": "Dầu ăn", "amount": "1 thìa cà phê", "zh": "食用油", "note": ""},
        ],
        "steps": [
            "Cà chua bổ múi cau. Trứng gà đập ra bát đánh tan nhẹ. Hành lá cắt nhỏ.",
            "Phi thơm đầu hành với 1 thìa dầu, cho cà chua vào xào 2 phút với chút muối cho ra màu đỏ đẹp.",
            "Đổ 500ml nước vào đun sôi 3 phút, nêm hạt nêm và muối vừa khẩu vị.",
            "Hạ lửa vừa, khuấy nhẹ nước canh theo vòng tròn rồi rót từ từ trứng vào để tạo vân mây mềm mịn.",
            "Chờ canh sôi lại 15 giây thì tắt bếp, rắc hành lá và chút tiêu xay.",
        ],
        "taiwanTip": "Hạt nêm 鮮味炒手 (vị nguyên bản 原味 hoặc vị gà 雞肉風味) có bán ở mọi siêu thị Đài Loan, nêm canh Việt rất tròn vị.",
    },
    {
        "id": "rec-012",
        "slug": "canh-bi-do-thit-bam",
        "name": "Canh bí đỏ thịt bằm",
        "category": "mon-canh",
        "timeMinutes": 20,
        "servings": "2 người",
        "equipment": ["Bếp đơn", "Nồi cơm điện"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Bí đỏ", "amount": "250g", "zh": "南瓜", "note": "Siêu thị có bán miếng cắt sẵn 1/4 quả rất tiện"},
            {"vi": "Thịt heo bằm", "amount": "100g", "zh": "豬絞肉", "note": ""},
            {"vi": "Hành tím", "amount": "1 củ", "zh": "紅蔥頭", "note": ""},
            {"vi": "Hành lá & ngò rí", "amount": "1 ít", "zh": "香菜", "note": "Nếu không ăn ngò rí 香菜 có thể chỉ dùng hành lá 青蔥"},
            {"vi": "Nước mắm", "amount": "1 thìa cà phê", "zh": "魚露", "note": ""},
            {"vi": "Hạt nêm", "amount": "1 thìa cà phê", "zh": "鮮味炒手", "note": ""},
        ],
        "steps": [
            "Bí đỏ gọt vỏ, bỏ ruột, cắt miếng vuông vừa ăn. Ướp thịt bằm với chút nước mắm và tiêu.",
            "Phi thơm hành tím với 1 thìa dầu, xào săn thịt bằm rồi cho 600ml nước vào đun sôi, hớt bọt.",
            "Cho bí đỏ vào nấu lửa vừa khoảng 10–12 phút đến khi bí chín mềm bùi.",
            "Nêm hạt nêm và chút nước mắm vừa ăn, rắc hành lá/ngò rí rồi tắt bếp.",
        ],
        "taiwanTip": "Bí đỏ hạt dẻ Đài Loan (栗子南瓜) vỏ mỏng và rất ngọt, bạn có thể rửa sạch gọt sơ là nấu rất nhanh mềm.",
    },
    {
        "id": "rec-013",
        "slug": "canh-cai-ngot-thit-bam",
        "name": "Canh cải ngọt thịt bằm",
        "category": "mon-canh",
        "timeMinutes": 12,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Rau cải ngọt", "amount": "1 bó (250g)", "zh": "油菜", "note": "Ở Đài có 油菜 (cải ngọt) hoặc 小白菜 (cải trắng nhỏ) đều nấu canh rất ngon"},
            {"vi": "Thịt heo bằm", "amount": "100g", "zh": "豬絞肉", "note": ""},
            {"vi": "Gừng tươi", "amount": "3 lát mỏng", "zh": "嫩薑", "note": "Khử mùi hăng của cải và giúp ấm bụng"},
            {"vi": "Hạt nêm", "amount": "1 thìa cà phê", "zh": "鮮味炒手", "note": ""},
            {"vi": "Muối", "amount": "1/3 thìa cà phê", "zh": "鹽", "note": ""},
        ],
        "steps": [
            "Cải ngọt nhặt rửa sạch, cắt khúc 4 cm (tách riêng phần cọng và lá). Thịt bằm ướp chút muối tiêu.",
            "Đun sôi 550ml nước với vài lát gừng, thả thịt bằm (vo viên nhỏ hoặc đánh tơi) vào nấu sôi 2 phút, hớt bọt.",
            "Cho phần cọng cải vào nấu 1 phút trước, sau đó thả phần lá cải vào nấu thêm 1 phút.",
            "Nêm hạt nêm và muối vừa ăn rồi tắt bếp ngay để rau giữ được màu xanh mướt.",
        ],
        "taiwanTip": "Ở siêu thị Đài Loan, cải ngọt đóng túi sẵn tên là 油菜 hoặc 小白菜 — rửa nhẹ là nấu được ngay.",
    },
    {
        "id": "rec-014",
        "slug": "canh-chua-tom",
        "name": "Canh chua tôm",
        "category": "mon-canh",
        "timeMinutes": 20,
        "servings": "2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Tôm tươi", "amount": "150g", "zh": "白蝦", "note": "Có thể thay bằng phi lê cá basa 巴沙魚片"},
            {"vi": "Cà chua", "amount": "2 quả", "zh": "牛番茄", "note": ""},
            {"vi": "Thơm (dứa) cắt sẵn", "amount": "100g", "zh": "鳳梨", "note": "Mua hộp dứa cắt sẵn ở siêu thị rất tiện"},
            {"vi": "Giá đỗ", "amount": "100g", "zh": "豆芽菜", "note": ""},
            {"vi": "Đậu bắp", "amount": "5 quả", "zh": "秋葵", "note": ""},
            {"vi": "Me chua hoặc chanh tươi", "amount": "1 quả chanh", "zh": "檸檬", "note": "Cốt me 羅望子醬 bán ở tiệm tạp hóa Việt; không có thì dùng chanh 檸檬"},
            {"vi": "Nước mắm", "amount": "1.5 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Đường", "amount": "1 thìa canh", "zh": "砂糖", "note": ""},
        ],
        "steps": [
            "Tôm làm sạch. Cà chua bổ múi cau, thơm cắt miếng mỏng, đậu bắp cắt xéo, giá đỗ rửa sạch.",
            "Phi thơm chút tỏi, xào sơ cà chua và thơm 2 phút rồi đổ 650ml nước vào đun sôi.",
            "Thả tôm và đậu bắp vào nấu sôi khoảng 3 phút cho tôm chín đỏ.",
            "Nêm nước mắm, đường và nước cốt me (hoặc nước cốt chanh sau khi tắt bếp để không bị đắng) cho vị chua ngọt hài hòa.",
            "Thả giá đỗ vào đảo nhẹ rồi tắt bếp, thêm ngò rí hoặc hành lá cắt nhỏ.",
        ],
        "taiwanTip": "Nếu không tìm thấy gói me chua hay rau ngổ, chỉ cần cà chua (牛番茄) + dứa Đài Loan (鳳梨) + nước cốt chanh (檸檬) là đã ra vị canh chua rất thanh.",
    },
    {
        "id": "rec-015",
        "slug": "canh-rong-bien-thit-bam",
        "name": "Canh rong biển thịt bằm",
        "category": "mon-canh",
        "timeMinutes": 12,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Rong biển khô nấu canh", "amount": "10g", "zh": "海帶芽", "note": "Gói rong biển khô 海帶芽 nở rất nhiều, chỉ cần 1 nhúm nhỏ"},
            {"vi": "Thịt heo bằm", "amount": "100g", "zh": "豬絞肉", "note": ""},
            {"vi": "Đậu hũ non (tùy chọn)", "amount": "1/2 hộp", "zh": "嫩豆腐", "note": ""},
            {"vi": "Gừng tươi", "amount": "3 lát", "zh": "嫩薑", "note": ""},
            {"vi": "Dầu mè", "amount": "1/2 thìa cà phê", "zh": "香油", "note": ""},
            {"vi": "Hạt nêm", "amount": "1 thìa cà phê", "zh": "鮮味炒手", "note": ""},
        ],
        "steps": [
            "Ngâm rong biển khô trong nước lạnh 5 phút cho nở mềm, vớt ra rửa sạch và cắt khúc vừa ăn.",
            "Phi thơm gừng với 1/2 thìa dầu mè, cho thịt bằm vào xào săn với chút muối tiêu.",
            "Đổ 550ml nước vào đun sôi, hớt bọt rồi thả rong biển và đậu hũ non cắt khối vào.",
            "Nấu sôi nhẹ 2–3 phút, nêm hạt nêm vừa ăn rồi tắt bếp, rắc thêm chút tiêu xay.",
        ],
        "taiwanTip": "Một gói rong biển khô 海帶芽 ở siêu thị Đài dùng nấu được cả 15–20 lần, cực kỳ kinh tế cho sinh viên.",
    },
    {
        "id": "rec-016",
        "slug": "canh-suon-ham-cu-qua",
        "name": "Canh sườn hầm củ quả",
        "category": "mon-canh",
        "timeMinutes": 45,
        "servings": "2 người",
        "equipment": ["Nồi cơm điện", "Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Sườn heo chặt khúc", "amount": "250g", "zh": "排骨", "note": ""},
            {"vi": "Khoai tây", "amount": "1 củ vừa", "zh": "馬鈴薯", "note": "Tuyệt đối mua 馬鈴薯 (ở Đài 土豆 là đậu phộng!)"},
            {"vi": "Cà rốt", "amount": "1/2 củ", "zh": "紅蘿蔔", "note": ""},
            {"vi": "Hành lá & ngò rí", "amount": "1 ít", "zh": "青蔥", "note": ""},
            {"vi": "Hạt nêm", "amount": "1.5 thìa cà phê", "zh": "鮮味炒手", "note": ""},
            {"vi": "Muối", "amount": "1/2 thìa cà phê", "zh": "鹽", "note": ""},
        ],
        "steps": [
            "Chần sườn qua nước sôi 3 phút rồi rửa lại bằng nước sạch cho nước canh trong.",
            "Khoai tây và cà rốt gọt vỏ, cắt miếng vuông vừa ăn.",
            "Cho sườn vào nồi (hoặc nồi cơm điện) cùng 800ml nước và chút muối, hầm 25 phút cho sườn mềm.",
            "Thả cà rốt và khoai tây vào hầm thêm 15 phút đến khi củ quả chín bở.",
            "Nêm hạt nêm vừa miệng, rắc hành lá và tiêu rồi múc ra tô.",
        ],
        "taiwanTip": "Nhớ kỹ tên khoai tây ở siêu thị Đài Loan là 馬鈴薯; có thể thêm 1 miếng bắp Mỹ (玉米) cắt khúc để nước canh ngọt tự nhiên.",
    },
    {
        "id": "rec-017",
        "slug": "canh-rau-muong-luoc-chanh",
        "name": "Canh rau muống luộc dầm chanh",
        "category": "mon-canh",
        "timeMinutes": 10,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Rau muống", "amount": "1 bó (250g)", "zh": "空心菜", "note": "Bán rất phổ biến quanh năm ở siêu thị và chợ Đài"},
            {"vi": "Chanh tươi", "amount": "1/2 quả", "zh": "檸檬", "note": "Thay cho quả sấu khi ở Đài Loan"},
            {"vi": "Muối", "amount": "1/2 thìa cà phê", "zh": "鹽", "note": ""},
            {"vi": "Nước mắm (chấm rau)", "amount": "2 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Tỏi", "amount": "2 tép", "zh": "蒜頭", "note": ""},
        ],
        "steps": [
            "Rau muống nhặt bỏ lá úa và cọng già, rửa sạch rồi để ráo.",
            "Đun sôi 600ml nước cùng 1/2 thìa cà phê muối ở lửa lớn.",
            "Thả rau muống vào nhấn chìm, luộc nhanh 2–3 phút rồi vớt ngay ra đĩa để rau xanh giòn.",
            "Để nước luộc nguội bớt 2–3 phút rồi vắt nước cốt chanh vào (nước quá nóng vắt chanh dễ bị đắng), nêm lại chút muối.",
            "Pha chén nước mắm tỏi ớt để chấm rau luộc, ăn cùng canh chua thanh cực kỳ giải ngán.",
        ],
        "taiwanTip": "Ở Đài không có sấu tươi nên vắt nửa quả chanh Đài Loan (檸檬) hoặc thêm 1 quả cà chua nhỏ luộc cùng nước rau muống sẽ rất thanh mát.",
    },

    # ===================== 3. MÓN XÀO / RAU (6 món) =====================
    {
        "id": "rec-018",
        "slug": "rau-muong-xao-toi",
        "name": "Rau muống xào tỏi",
        "category": "mon-xao-rau",
        "timeMinutes": 10,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Rau muống", "amount": "1 bó (250g)", "zh": "空心菜", "note": ""},
            {"vi": "Tỏi", "amount": "5 tép", "zh": "蒜頭", "note": "Đập dập để dậy mùi thơm nhất"},
            {"vi": "Dầu hào", "amount": "1 thìa canh", "zh": "蠔油", "note": ""},
            {"vi": "Hạt nêm", "amount": "1/2 thìa cà phê", "zh": "鮮味炒手", "note": ""},
            {"vi": "Dầu ăn", "amount": "1.5 thìa canh", "zh": "食用油", "note": ""},
        ],
        "steps": [
            "Rau muống nhặt sạch, cắt khúc vừa ăn. Tỏi bóc vỏ đập dập.",
            "Làm nóng chảo với 1.5 thìa dầu ở lửa lớn, cho 1/2 số tỏi vào phi vàng thơm.",
            "Trút rau muống vào đảo nhanh tay khoảng 1.5 phút ở lửa lớn.",
            "Nêm dầu hào, hạt nêm và cho nốt 1/2 số tỏi còn lại vào đảo đều thêm 30 giây rồi tắt bếp ngay.",
        ],
        "taiwanTip": "Cho tỏi làm 2 lần (nửa phi đầu, nửa bỏ lúc sắp tắt bếp) là bí quyết giúp rau muống xào xanh giòn và thơm nức như ngoài quán.",
    },
    {
        "id": "rec-019",
        "slug": "bap-cai-xao-trung",
        "name": "Bắp cải xào trứng",
        "category": "mon-xao-rau",
        "timeMinutes": 12,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Bắp cải", "amount": "1/4 cái (250g)", "zh": "高麗菜", "note": "Bắp cải Đài Loan 高麗菜 rất ngọt và giòn"},
            {"vi": "Trứng gà", "amount": "2 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
            {"vi": "Hạt nêm", "amount": "1/2 thìa cà phê", "zh": "鮮味炒手", "note": ""},
        ],
        "steps": [
            "Bắp cải thái sợi to hoặc xé miếng vừa ăn, rửa sạch để ráo. Trứng đánh tan với chút muối.",
            "Làm nóng 1 thìa dầu, đổ trứng vào đảo tơi vừa chín tới rồi trút riêng ra bát.",
            "Cho thêm 1 thìa dầu, phi thơm tỏi rồi cho bắp cải vào xào lửa lớn 2–3 phút cùng 2 thìa nước lọc cho nhanh chín ngọt.",
            "Nêm hạt nêm và nước tương, cho trứng vào đảo chung 30 giây, rắc tiêu xay rồi tắt bếp.",
        ],
        "taiwanTip": "Bắp cải Đài Loan (高麗菜) cực kỳ ngọt và rẻ vào mùa thu đông; một cái bắp cải có thể chia ăn 3–4 bữa (xào, luộc, nấu canh).",
    },
    {
        "id": "rec-020",
        "slug": "cai-thia-xao-dau-hao",
        "name": "Cải thìa xào dầu hào",
        "category": "mon-xao-rau",
        "timeMinutes": 10,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Cải thìa", "amount": "250g", "zh": "青江菜", "note": "Cải thìa ở Đài tên là 青江菜, bán theo túi 250g"},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Dầu hào", "amount": "1.5 thìa canh", "zh": "蠔油", "note": ""},
            {"vi": "Bột năng (tùy chọn)", "amount": "1/2 thìa cà phê", "zh": "太白粉", "note": "Hòa chút nước để tạo độ bóng nhẹ"},
            {"vi": "Dầu ăn", "amount": "1 thìa canh", "zh": "食用油", "note": ""},
        ],
        "steps": [
            "Cải thìa cắt bỏ gốc, tách bẹ (hoặc bổ đôi dọc), rửa thật kỹ kẽ lá rồi để ráo.",
            "Chần nhanh cải thìa trong nước sôi có vài giọt dầu ăn 45 giây rồi vớt ra đĩa (cách này giúp rau xanh mướt không bị sậm).",
            "Phi thơm tỏi băm với 1 thìa dầu, đổ hỗn hợp dầu hào + 2 thìa nước lọc (và chút bột năng nếu thích) đun sôi nhẹ 30 giây.",
            "Rưới đều sốt dầu hào tỏi lên đĩa cải thìa hoặc đảo nhanh 30 giây trong chảo rồi dùng nóng.",
        ],
        "taiwanTip": "Rửa cải thìa (青江菜) nhớ tách nhẹ phần gốc vì hay đọng đất cát; chần nhanh trước khi rưới dầu hào vừa ít dầu vừa ngon như nhà hàng.",
    },
    {
        "id": "rec-021",
        "slug": "dau-que-xao-thit",
        "name": "Đậu que xào thịt",
        "category": "mon-xao-rau",
        "timeMinutes": 15,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Đậu que (đậu cô ve)", "amount": "200g", "zh": "四季豆", "note": ""},
            {"vi": "Thịt heo thái lát hoặc thịt bằm", "amount": "120g", "zh": "豬肉絲", "note": "Hoặc dùng thịt bằm 豬絞肉 đều tiện"},
            {"vi": "Tỏi", "amount": "3 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Dầu hào", "amount": "1 thìa canh", "zh": "蠔油", "note": ""},
            {"vi": "Nước tương", "amount": "1/2 thìa canh", "zh": "醬油", "note": ""},
        ],
        "steps": [
            "Đậu que tước xơ hai bên, rửa sạch, cắt khúc xéo 4 cm. Thịt ướp với chút nước tương và tiêu 5 phút.",
            "Chần sơ đậu que trong nước sôi 2 phút cho chín đều bên trong rồi vớt ra để ráo.",
            "Phi thơm tỏi với 1 thìa dầu, xào thịt lửa vừa 2 phút cho chín săn.",
            "Cho đậu que vào đảo chung với dầu hào và 2 thìa nước lọc thêm 2 phút cho thấm vị, rắc tiêu rồi tắt bếp.",
        ],
        "taiwanTip": "Đậu que (四季豆) cần nấu chín kỹ hoàn toàn, nên chần sơ 2 phút trước khi xào giúp đậu vừa chín an toàn vừa giữ màu xanh giòn.",
    },
    {
        "id": "rec-022",
        "slug": "gia-do-xao-thit-bo",
        "name": "Giá đỗ xào thịt bò",
        "category": "mon-xao-rau",
        "timeMinutes": 12,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Giá đỗ", "amount": "200g", "zh": "豆芽菜", "note": "Giá đỗ ở siêu thị Đài rất rẻ, khoảng 15–20 tệ/túi"},
            {"vi": "Thịt bò lát mỏng", "amount": "150g", "zh": "牛肉片", "note": "Hoặc thay bằng đậu hũ chiên 油豆腐 thái sợi nếu muốn ăn nhẹ"},
            {"vi": "Hẹ hoặc hành lá", "amount": "1 nắm nhỏ", "zh": "韭菜", "note": "Có thể thay bằng hành lá 青蔥"},
            {"vi": "Tỏi", "amount": "2 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Dầu hào", "amount": "1 thìa canh", "zh": "蠔油", "note": ""},
        ],
        "steps": [
            "Giá đỗ rửa sạch để thật ráo nước. Hẹ/hành lá cắt khúc 4 cm. Thịt bò ướp 1/2 thìa dầu hào và tiêu.",
            "Phi thơm tỏi ở lửa lớn, xào thịt bò thật nhanh 1 phút vừa tái rồi trút ra đĩa.",
            "Cho giá đỗ vào chảo đảo nhanh lửa lớn 1 phút, nêm nốt 1/2 thìa dầu hào.",
            "Trút thịt bò và hẹ/hành lá vào đảo đều 30 giây rồi tắt bếp ngay để giá không bị ra nước.",
        ],
        "taiwanTip": "Giá đỗ (豆芽菜) chín rất nhanh; nhớ để thật ráo nước và xào lửa lớn dưới 2 phút để giá giòn sần sật.",
    },
    {
        "id": "rec-023",
        "slug": "nam-xao-toi-bo",
        "name": "Nấm xào tỏi bơ",
        "category": "mon-xao-rau",
        "timeMinutes": 12,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Nấm đùi gà hoặc nấm linh chi nâu", "amount": "200g", "zh": "杏鮑菇", "note": "Nấm linh chi nâu là 鴻喜菇, siêu thị Đài bán rất nhiều loại nấm tươi"},
            {"vi": "Bơ lạt hoặc bơ mặn", "amount": "15g (1 thìa canh)", "zh": "奶油", "note": "Lưu ý: ở Đài bơ gọi là 奶油"},
            {"vi": "Tỏi", "amount": "4 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
            {"vi": "Tiêu đen xay", "amount": "1/2 thìa cà phê", "zh": "黑胡椒粉", "note": ""},
            {"vi": "Hành lá", "amount": "1 nhánh", "zh": "青蔥", "note": ""},
        ],
        "steps": [
            "Nấm cắt bỏ chân nấm, rửa nhanh rồi thấm khô, thái lát dày 0.5 cm (nếu dùng nấm linh chi thì tách nhánh).",
            "Cho nấm vào chảo khô áp chảo lửa vừa 2–3 phút cho nấm xém nhẹ và bốc bớt nước.",
            "Hạ lửa nhỏ, cho bơ và tỏi băm vào đảo đều tay cho tỏi dậy mùi thơm quyện bơ.",
            "Rưới 1 thìa cà phê nước tương và rắc tiêu đen, đảo thêm 1 phút, thêm hành lá rồi tắt bếp.",
        ],
        "taiwanTip": "Áp chảo nấm không dầu 2 phút trước khi cho bơ (奶油) giúp nấm săn ngọt, thơm lừng mà không bị sũng nước.",
    },

    # ===================== 4. NHANH / NỒI CƠM ĐIỆN (7 món) =====================
    {
        "id": "rec-024",
        "slug": "com-chien-trung",
        "name": "Cơm chiên trứng",
        "category": "nhanh-noi-com",
        "timeMinutes": 12,
        "servings": "1 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Cơm nguội", "amount": "1 tô (250g)", "zh": "白飯", "note": "Cơm để ngăn mát qua đêm chiên tơi hạt nhất"},
            {"vi": "Trứng gà", "amount": "2 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Tỏi", "amount": "2 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa canh", "zh": "醬油", "note": ""},
            {"vi": "Hạt nêm", "amount": "1/2 thìa cà phê", "zh": "鮮味炒手", "note": ""},
        ],
        "steps": [
            "Trộn 1 lòng đỏ trứng vào tô cơm nguội cho từng hạt cơm phủ màu vàng đẹp; phần trứng còn lại đánh tan.",
            "Làm nóng 1.5 thìa dầu, phi thơm tỏi và đầu hành, đổ phần trứng đánh tan vào đảo nhanh cho tơi.",
            "Cho tô cơm vào chảo đảo đều tay ở lửa vừa–lớn khoảng 4–5 phút đến khi hạt cơm săn tơi.",
            "Rưới nước tương quanh viền chảo để dậy mùi thơm, nêm hạt nêm, cho hành lá và tiêu xay vào đảo đều rồi tắt bếp.",
        ],
        "taiwanTip": "Nếu không nấu cơm sẵn, bạn có thể mua hộp cơm trắng hâm sẵn (微波白飯) ở cửa hàng tiện lợi về trộn trứng chiên cực nhanh.",
    },
    {
        "id": "rec-025",
        "slug": "com-ga-noi-com-dien",
        "name": "Cơm gà nồi cơm điện",
        "category": "nhanh-noi-com",
        "timeMinutes": 35,
        "servings": "1–2 người",
        "equipment": ["Nồi cơm điện"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Gạo trắng", "amount": "1 cốc đong (150g)", "zh": "白米", "note": ""},
            {"vi": "Đùi gà lọc xương", "amount": "1 miếng (220g)", "zh": "去骨雞腿排", "note": ""},
            {"vi": "Gừng tươi", "amount": "4 lát mỏng", "zh": "嫩薑", "note": ""},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Nước tương", "amount": "1.5 thìa canh", "zh": "醬油", "note": ""},
            {"vi": "Dầu mè", "amount": "1 thìa cà phê", "zh": "香油", "note": ""},
        ],
        "steps": [
            "Ướp miếng đùi gà với 1 thìa nước tương, dầu mè, 2 lát gừng băm và tiêu trong 10 phút.",
            "Vo gạo sạch, cho vào nồi cơm điện, đổ nước nấu cơm ít hơn bình thường một chút (vì thịt gà sẽ tiết thêm nước).",
            "Xếp lát gừng, đầu hành và đặt nguyên miếng đùi gà lên trên mặt gạo, bấm nút nấu như bình thường.",
            "Khi nồi bật nút chín, ủ thêm 10 phút rồi lấy gà ra thái lát, rưới thêm 1/2 thìa nước tương và rắc hành lá lên cơm.",
        ],
        "taiwanTip": "Đúng chuẩn món sinh viên ở ký túc xá: chỉ cần 1 nồi cơm điện, không cần chảo, không ám mùi dầu mỡ trong phòng.",
    },
    {
        "id": "rec-026",
        "slug": "mi-xao-trung-rau-cai",
        "name": "Mì xào trứng rau cải",
        "category": "nhanh-noi-com",
        "timeMinutes": 12,
        "servings": "1 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Mì gói hoặc mì trứng khô", "amount": "1–2 vắt", "zh": "泡麵", "note": "Hoặc dùng mì sợi Đài Loan 關廟麵 rất dai ngon"},
            {"vi": "Trứng gà", "amount": "1–2 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Rau cải ngọt hoặc cải thìa", "amount": "150g", "zh": "青江菜", "note": ""},
            {"vi": "Tỏi", "amount": "2 tép", "zh": "蒜頭", "note": ""},
            {"vi": "Dầu hào", "amount": "1 thìa canh", "zh": "蠔油", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
        ],
        "steps": [
            "Trụng mì trong nước sôi 1–2 phút cho sợi vừa mềm tới (không quá nhũn), vớt ra xả nhanh nước nguội và trộn 1/2 thìa dầu cho tơi.",
            "Đánh tan trứng, chiên tơi trên chảo chống dính rồi múc ra bát.",
            "Phi thơm tỏi, xào rau cải lửa lớn 1.5 phút rồi cho mì vào đảo cùng dầu hào và nước tương.",
            "Trút trứng vào đảo đều thêm 1 phút, rắc tiêu xay là xong bữa tối siêu nhanh.",
        ],
        "taiwanTip": "Mì khô 關廟麵 (mì Quan Miếu) bán túi lớn ở siêu thị Đài rất rẻ, sợi dai không bị bở khi xào như mì ăn liền.",
    },
    {
        "id": "rec-027",
        "slug": "bun-thit-xao-sa",
        "name": "Bún thịt xào sả",
        "category": "nhanh-noi-com",
        "timeMinutes": 20,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Bún khô", "amount": "120g", "zh": "米粉", "note": "Bún sợi nhỏ Đài Loan là 米粉; bún sợi tròn Việt Nam mua ở tiệm tạp hóa Việt"},
            {"vi": "Thịt heo thái mỏng", "amount": "150g", "zh": "豬肉片", "note": ""},
            {"vi": "Sả tươi hoặc sả băm hũ", "amount": "2 cây (hoặc 1 thìa canh)", "zh": "香茅", "note": "Mua sả tươi/đông lạnh ở chợ truyền thống hoặc tiệm tạp hóa Việt"},
            {"vi": "Dưa leo", "amount": "1/2 quả", "zh": "小黃瓜", "note": ""},
            {"vi": "Nước mắm", "amount": "2 thìa canh", "zh": "魚露", "note": ""},
            {"vi": "Chanh & đường", "amount": "1/2 quả chanh", "zh": "檸檬", "note": ""},
        ],
        "steps": [
            "Luộc bún khô theo hướng dẫn trên bao bì rồi xả nước nguội, để thật ráo.",
            "Ướp thịt heo với 1/2 chỗ sả băm, 1/2 thìa nước mắm, 1/2 thìa đường và tiêu 10 phút.",
            "Phi thơm phần sả còn lại với 1 thìa dầu, xào thịt lửa lớn 3 phút cho chín vàng thơm.",
            "Pha nước mắm chua ngọt: 1.5 thìa nước mắm + 1 thìa đường + 3 thìa nước ấm + nước cốt chanh + tỏi ớt.",
            "Cho bún, dưa leo thái sợi, rau sống vào tô, xếp thịt xào sả lên trên rồi chan nước mắm trộn đều.",
        ],
        "taiwanTip": "Dưa leo nhỏ Đài Loan (小黃瓜) rất giòn và ít hạt, không cần gọt vỏ, rửa sạch thái sợi ăn kèm bún thịt xào cực ngon.",
    },
    {
        "id": "rec-028",
        "slug": "chao-thit-bam-trung-bac-thao",
        "name": "Cháo thịt bằm trứng bắc thảo",
        "category": "nhanh-noi-com",
        "timeMinutes": 35,
        "servings": "2 người",
        "equipment": ["Nồi cơm điện", "Bếp đơn"],
        "difficulty": "Rất dễ",
        "ingredients": [
            {"vi": "Gạo trắng (hoặc cơm nguội)", "amount": "1/2 cốc gạo", "zh": "白米", "note": "Dùng cơm nguội nấu cháo chỉ mất 15 phút"},
            {"vi": "Thịt heo bằm", "amount": "120g", "zh": "豬絞肉", "note": ""},
            {"vi": "Trứng bắc thảo", "amount": "1 quả", "zh": "皮蛋", "note": "Trứng bắc thảo 皮蛋 bán rất sẵn ở mọi siêu thị Đài"},
            {"vi": "Hành lá", "amount": "2 nhánh", "zh": "青蔥", "note": ""},
            {"vi": "Gừng tươi", "amount": "3 lát thái sợi", "zh": "嫩薑", "note": ""},
            {"vi": "Hạt nêm", "amount": "1 thìa cà phê", "zh": "鮮味炒手", "note": ""},
            {"vi": "Dầu mè", "amount": "1/2 thìa cà phê", "zh": "香油", "note": ""},
        ],
        "steps": [
            "Vo gạo sạch, cho vào nồi cơm điện cùng 700–800ml nước (tỷ lệ 1 gạo : 8 nước), bấm nấu chế độ cháo hoặc nấu cơm rồi mở hé nắp khi sôi.",
            "Ướp thịt bằm với chút muối, tiêu và gừng băm.",
            "Khi cháo đã nở nhừ, thả thịt bằm đánh tơi vào khuấy đều nấu thêm 5 phút.",
            "Trứng bắc thảo bóc vỏ cắt miếng vừa ăn, thả vào nồi cháo, nêm hạt nêm và chút muối.",
            "Múc ra tô, rắc hành lá, gừng sợi, tiêu xay và vài giọt dầu mè, ăn nóng khi mệt hoặc trời lạnh.",
        ],
        "taiwanTip": "Khi cảm cúm hay mệt, bạn chỉ cần lấy cơm nguội nấu với nước sôi 15 phút là có ngay nồi cháo thịt bằm trứng bắc thảo (皮蛋瘦肉粥) ấm bụng.",
    },
    {
        "id": "rec-029",
        "slug": "banh-mi-op-la-xiu-mai",
        "name": "Bánh mì ốp la xíu mại nhanh",
        "category": "nhanh-noi-com",
        "timeMinutes": 18,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Bánh mì giòn hoặc bánh mì lát", "amount": "2 ổ / 4 lát", "zh": "法國麵包", "note": "Hoặc dùng bánh mì sandwich 吐司 áp chảo giòn"},
            {"vi": "Thịt heo bằm", "amount": "150g", "zh": "豬絞肉", "note": ""},
            {"vi": "Trứng gà", "amount": "2 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Cà chua", "amount": "2 quả", "zh": "牛番茄", "note": ""},
            {"vi": "Hành tím", "amount": "1 củ", "zh": "紅蔥頭", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
            {"vi": "Tương cà", "amount": "1 thìa canh", "zh": "番茄醬", "note": ""},
        ],
        "steps": [
            "Trộn thịt bằm với hành tím băm, 1 thìa cà phê nước tương, chút tiêu và vo thành 6–8 viên nhỏ.",
            "Phi thơm chút hành, xào nhuyễn cà chua cắt hạt lựu cùng tương cà và 100ml nước lọc, nêm chút đường và muối.",
            "Thả các viên thịt vào sốt cà chua, đậy nắp rim lửa nhỏ 8–10 phút cho viên xíu mại chín mềm và sốt sánh lại.",
            "Dùng góc chảo còn lại (hoặc chảo nhỏ) ốp la 2 quả trứng gà lòng đào.",
            "Rắc hành lá và tiêu lên chảo xíu mại trứng ốp la, chấm ăn nóng cùng bánh mì giòn.",
        ],
        "taiwanTip": "Ở tiệm bánh Đài Loan có bánh mì nhỏ vỏ giòn (小法國麵包) hoặc dùng bánh mì gối (吐司) áp chảo khô 1 phút chấm sốt xíu mại rất ngon.",
    },
    {
        "id": "rec-030",
        "slug": "mien-xao-thap-cam",
        "name": "Miến xào thập cẩm",
        "category": "nhanh-noi-com",
        "timeMinutes": 18,
        "servings": "1–2 người",
        "equipment": ["Bếp đơn"],
        "difficulty": "Dễ",
        "ingredients": [
            {"vi": "Miến dong hoặc miến đậu xanh", "amount": "2 vắt (80g)", "zh": "冬粉", "note": "Miến khô Đài Loan là 冬粉, rất dễ tìm ở siêu thị"},
            {"vi": "Trứng gà", "amount": "1 quả", "zh": "雞蛋", "note": ""},
            {"vi": "Thịt heo hoặc tôm", "amount": "100g", "zh": "豬肉絲", "note": ""},
            {"vi": "Cà rốt", "amount": "1/3 củ", "zh": "紅蘿蔔", "note": ""},
            {"vi": "Bắp cải hoặc cải ngọt", "amount": "100g", "zh": "高麗菜", "note": ""},
            {"vi": "Dầu hào", "amount": "1.5 thìa canh", "zh": "蠔油", "note": ""},
            {"vi": "Nước tương", "amount": "1 thìa cà phê", "zh": "醬油", "note": ""},
        ],
        "steps": [
            "Ngâm miến trong nước lạnh 10 phút cho mềm (không ngâm nước sôi để tránh bở), vớt ra cắt khúc và trộn 1/2 thìa dầu ăn.",
            "Chiên tơi trứng rồi múc ra bát. Cà rốt bào sợi, bắp cải thái sợi.",
            "Phi thơm tỏi, xào chín thịt (hoặc tôm), sau đó cho cà rốt và bắp cải vào đảo 2 phút.",
            "Cho miến vào chảo cùng dầu hào, nước tương và 3 thìa nước lọc, đảo đều tay lửa vừa 2–3 phút cho miến thấm đều gia vị.",
            "Cho trứng vào trộn nhẹ, rắc hành lá và tiêu xay rồi tắt bếp.",
        ],
        "taiwanTip": "Ngâm miến (冬粉) bằng nước lạnh thay vì nước nóng và trộn chút dầu ăn trước khi xào giúp miến tơi sợi, không bị dính bết vào chảo.",
    },
]


def build_recipes_dataset() -> dict[str, Any]:
    recipes: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()

    for rec in RAW_RECIPES:
        slug = rec["slug"]
        assert slug not in seen_slugs, f"Duplicate recipe slug: {slug}"
        seen_slugs.add(slug)

        enriched_ings: list[dict[str, str]] = []
        for idx, ing in enumerate(rec["ingredients"]):
            zh = ing["zh"].strip()
            # Strict Tier-1 Taiwan lint + anomaly lint on every ingredient zh
            errs = [v for v in lint_taiwan_text(zh, field=f"ingredients[{idx}].zh", phrase_id=rec["id"]) if v.severity == "error"]
            errs.extend(lint_zh_anomalies(zh, field=f"ingredients[{idx}].zh", phrase_id=rec["id"]))
            if errs:
                raise TaiwanLintError(f"Recipe {rec['id']} ingredient '{zh}' failed Tier-1 lint: {errs}")
            enriched_ings.append(
                {
                    "vi": ing["vi"],
                    "amount": ing["amount"],
                    "zh": zh,
                    "pinyin": generate_pinyin(zh, number_one_reading="yao"),
                    "note": ing.get("note", ""),
                }
            )

        # Also lint taiwanTip for any Mainland CJK vocabulary
        tip_errs = [v for v in lint_taiwan_text(rec["taiwanTip"], field="taiwanTip", phrase_id=rec["id"]) if v.severity == "error"]
        if tip_errs:
            raise TaiwanLintError(f"Recipe {rec['id']} taiwanTip failed Tier-1 lint: {tip_errs}")

        # Default image path (updated to .webp or .svg by fetch_recipe_images.py)
        img_webp = Path("web/assets/recipes") / f"{slug}.webp"
        img_svg = Path("web/assets/recipes") / f"{slug}.svg"
        if img_webp.exists():
            image_rel = f"./assets/recipes/{slug}.webp"
        elif img_svg.exists():
            image_rel = f"./assets/recipes/{slug}.svg"
        else:
            image_rel = f"./assets/recipes/{slug}.svg"

        recipes.append(
            {
                "id": rec["id"],
                "slug": slug,
                "name": rec["name"],
                "category": rec["category"],
                "timeMinutes": rec["timeMinutes"],
                "servings": rec["servings"],
                "equipment": rec["equipment"],
                "difficulty": rec["difficulty"],
                "image": image_rel,
                "ingredients": enriched_ings,
                "steps": rec["steps"],
                "taiwanTip": rec["taiwanTip"],
            }
        )

    payload = {
        "meta": {
            "project": "Alo Đài — Bếp Việt ở Đài",
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "totalRecipes": len(recipes),
            "categories": {
                "mon-man": "Món mặn",
                "mon-canh": "Món canh",
                "mon-xao-rau": "Món xào / rau",
                "nhanh-noi-com": "Nhanh / Nồi cơm",
            },
        },
        "recipes": recipes,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    ds = build_recipes_dataset()
    print(f"Built {ds['meta']['totalRecipes']} recipes -> {OUT_PATH.as_posix()} (0 Tier-1 lint errors)")

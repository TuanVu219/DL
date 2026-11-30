# Quy tắc từ vựng và chữ viết tiếng Trung phồn thể Đài Loan (Alo Đài)

Tài liệu này định nghĩa hệ thống kiểm tra **2 tầng** cho chữ viết và từ vựng Đài Loan trong `scripts/taiwan_lint.py`:
- **Tầng 1 — CẤM (`FORBIDDEN`)**: Tự động chuẩn hóa trong bước normalize; **FAIL pipeline bắt buộc** nếu xuất hiện trong dữ liệu đầu ra.
- **Tầng 2 — CẢNH BÁO (`WARNING`)**: **KHÔNG tự động thay thế** (tránh làm đổi nghĩa hoặc hỏng ngữ cảnh đặc thù Đài Loan); ghi nhận cảnh báo và đưa vào file review cho người Đài kiểm tra.

---

## 1. Quy tắc chữ viết (Tầng CẤM)
1. **Không còn bất kỳ ký tự giản thể nào**: Kiểm tra theo bảng `STCharacters.txt` của OpenCC (loại trừ các chữ dùng chung hợp lệ giữa phồn/giản) kết hợp danh sách cụm từ dễ sót giản thể (`里面`→`裡面`, `以后`→`以後`, `然后`→`然後`, `这里`→`這裡`, `那里`→`那裡`, `哪里`→`哪裡`, `怎么`→`怎麼`, `什么`→`什麼`, `头发`→`頭髮`, `面条`→`麵條`, `关系`→`關係`).
2. **Không dùng âm cuốn lưỡi Bắc Kinh (兒化音)** trong câu giao tiếp Đài Loan: `這兒`→`這裡`, `那兒`→`那裡`, `哪兒`→`哪裡`, `一點兒`→`一點`, `一會兒`→`一下`, `沒事兒`→`沒關係`.

---

## 2. Tầng CẤM — Danh sách gốc (từ đặc tả Mục 2.1)

| Từ Đại lục (giản/phồn) | Từ chuẩn Đài Loan | Ghi chú |
|---|---|---|
| 出租车 / 出租車 | 計程車 | |
| 地铁 / 地鐵 | 捷運 | |
| 公交车 / 公交車 / 公共汽車 | 公車 | |
| 外卖 / 外賣 | 外送 | |
| 视频 / 視頻 | 影片 | |
| 软件 / 軟件 | 軟體 | |
| 硬件 | 硬體 | |
| 信息 | 資訊 / 訊息 | |
| 质量 / 質量 | 品質 | |
| 土豆 | 馬鈴薯 | Ở Đài Loan 土豆 là đậu phộng (花生) |
| 打印 | 列印 | |
| 网络 / 網絡 | 網路 | |
| 鼠标 / 鼠標 | 滑鼠 | |
| 手机 | 手機 | Chữ giản thể bắt buộc đổi |
| 酸奶 | 優格 | |
| 方便面 / 方便麵 | 泡麵 | |
| 塑料袋 | 塑膠袋 | |
| 打车 / 打車 | 叫車 | |
| 房东 | 房東 | Chữ giản thể bắt buộc đổi |
| 租房 | 租屋 | |
| 小区 / 小區 | 社區 | |
| 物业 / 物業 | 管理員 / 管理室 | |
| 医保 / 醫保 | 健保 | |
| 居住证 / 居住證 | 居留證 | |
| 身份证 / 身份證 | 身分證 | Chuẩn Bộ Nội vụ & Bộ Giáo dục Đài Loan |
| 银行卡 / 銀行卡 | 金融卡 | |
| 便利店 | 便利商店 | |
| 充值 | 儲值 | |
| 退税 | 退稅 | Chữ giản thể bắt buộc đổi |
| 快递 | 宅配 / 快遞 | Chữ giản thể bắt buộc đổi |
| 垃圾分类 | 垃圾分類 | Chữ giản thể bắt buộc đổi |
| 垃圾车 | 垃圾車 | Chữ giản thể bắt buộc đổi |

---

## 3. Tầng CẤM — Danh sách mở rộng (từ đại lục rõ ràng, an toàn khi thay thế)

| Nhóm | Từ cấm (Đại lục) | Từ chuẩn Đài Loan |
|---|---|---|
| Giao thông | `摩托車`, `電瓶車`, `打的`, `大巴`, `駕駛證`, `立交橋` | `機車`, `電動機車`, `搭計程車`, `客運`, `駕照`, `交流道` |
| Y tế | `醫保卡`, `創可貼`, `掛點滴`, `輸液`, `口腔科`, `衛生院`, `B超` | `健保卡`, `OK繃`, `打點滴`, `打點滴`, `牙科`, `診所`, `超音波` |
| Nhà ở | `空調`, `衛生間`, `煤氣`, `燃氣`, `寬帶`, `保潔`, `毛坯房` | `冷氣`, `廁所`, `瓦斯`, `瓦斯`, `寬頻`, `清潔人員`, `毛胚屋` |
| Ăn uống & mua sắm | `服務員`, `買單`, `小票`, `收銀台`, `盒飯`, `夜宵`, `西紅柿`, `菠蘿`, `芝士`, `黃油`, `三文魚`, `金槍魚`, `牛油果`, `冰激凌`, `包郵` | `店員`, `結帳`, `明細`, `結帳櫃檯`, `便當`, `宵夜`, `番茄`, `鳳梨`, `起司`, `奶油`, `鮭魚`, `鮪魚`, `酪梨`, `冰淇淋`, `免運` |
| Công việc, giấy tờ, công nghệ | `工資`, `社保`, `公安局`, `公安`, `暫住證`, `戶口本`, `居委會`, `取錢`, `取款機`, `儲蓄卡`, `充電寶`, `短信`, `話費`, `優盤`, `U盤`, `筆記本電腦`, `數碼`, `郵箱`, `博客`, `評論區` | `薪水`, `勞健保`, `警察局`, `警察`, `居留證`, `戶口名簿`, `里長辦公室`, `領錢`, `提款機`, `金融卡`, `行動電源`, `簡訊`, `電話費`, `隨身碟`, `隨身碟`, `筆電`, `數位`, `電子信箱`, `部落格`, `留言區` |
| Xã giao / cuốn lưỡi | `哪兒`, `這兒`, `那兒`, `一點兒`, `一會兒`, `沒事兒`, `哥們` | `哪裡`, `這裡`, `那裡`, `一點`, `一下`, `沒關係`, `朋友` |

---

## 4. Tầng CẢNH BÁO (`WARNING` — KHÔNG tự thay thế, đưa vào file review)

Các từ dưới đây **không bị tự động thay** và **không làm FAIL pipeline**, nhưng sẽ được gắn cảnh báo để biên tập viên / người Đài kiểm tra ngữ cảnh:

| Từ cần cảnh báo | Gợi ý tham khảo tại Đài Loan | Lý do để ở tầng CẢNH BÁO |
|---|---|---|
| `公積金` | `勞退` | Khái niệm chế độ Đại lục, không tương đương 1-1 với `勞退` Đài Loan |
| `五險一金` | `勞健保` | Hệ thống bảo hiểm Đại lục; thay thẳng dễ sai ngữ cảnh pháp lý |
| `動車` | `高鐵` / `火車` | Không đồng nghĩa tuyệt đối với `高鐵` |
| `司機師傅` | `司機先生` / `司機大哥` | Cách gọi cần tùy ngữ cảnh tôn xưng, không thay mù |
| `早上好` | `早安` | Người Đài ưu tiên `早安`, nhưng `早上好` vẫn hiểu và đôi khi dùng |
| `大夫` | `醫生` / `醫師` | Đôi khi vẫn dùng tại Đài Loan (nhất là Đông y / văn nói) |
| `住院部` | `病房` | Một số bệnh viện tại Đài Loan vẫn dùng biển `住院部` |
| `保安` | `警衛` / `保全` | Tự thay sẽ làm sai tên riêng tại Đài Loan (ví dụ `保安宮`, `保安街`) |
| `米飯` | `白飯` | Người Đài vẫn dùng `米飯` trong nhiều ngữ cảnh (ví dụ `米飯類`) |
| `站台` | `月台` | Tự thay dễ sai nghĩa khi `站台` mang nghĩa "lên sân khấu ủng hộ" |

---

## 5. Thuật ngữ đặc thù Đài Loan khuyến khích sử dụng
- **Giao thông**: 悠遊卡 (EasyCard), 一卡通 (iPASS), 捷運 (MRT), 台鐵 (TRA), 高鐵 (HSR), YouBike, 公車, 客運, 計程車, 機車, 月台
- **Y tế**: 健保卡, 診所, 掛號, 領藥, 藥局, 急診, 轉診, OK繃, 打點滴
- **Giấy tờ & Lao động**: 居留證 (ARC), 身分證, 移民署, 勞動部, 1955專線, 勞健保, 薪水, 仲介
- **Nhà ở**: 房東, 租屋, 押金, 管理費, 管理員/管理室, 水電費, 電費單, 瓦斯, 冷氣, 垃圾車, 資源回收
- **Mua sắm & Ăn uống**: 便利商店/超商, 統一發票, 載具, 外送, 便當, 宵夜, 結帳, 儲值, 宅配, 金融卡, 提款機

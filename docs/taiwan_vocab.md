# Quy tắc từ vựng và chữ viết tiếng Trung phồn thể Đài Loan (Alo Đài)

Tài liệu này định nghĩa bảng quy chuẩn chữ viết phồn thể Đài Loan và danh sách cấm/thay thế từ vựng Đại lục được áp dụng tự động trong `scripts/taiwan_lint.py`. **Pipeline sẽ FAIL bắt buộc nếu phát hiện bất kỳ ký tự giản thể hoặc từ trong danh sách cấm nào.**

---

## 1. Quy tắc chung
1. **Không còn bất kỳ ký tự giản thể nào**: Kiểm tra theo bảng `STCharacters.txt` của OpenCC (loại trừ các ký tự dùng chung hợp lệ giữa phồn/giản) kết hợp danh sách cụm từ dễ sót giản thể (`里面`→`裡面`, `以后`→`以後`, `然后`→`然後`, `这里`→`這裡`, `那里`→`那裡`, `哪里`→`哪裡`, `怎么`→`怎麼`, `什么`→`什麼`, `头发`→`頭髮`, `面条`→`麵條`, `关系`→`關係`).
2. **Không dùng từ vựng Đại lục** dù đã chuyển sang chữ phồn thể (ví dụ `地鐵`→`捷運`, `身份證`→`身分證`, `充電寶`→`行動電源`).
3. **Không dùng âm cuốn lưỡi Bắc Kinh (兒化音)** trong hội thoại đời sống: `這兒`→`這裡`, `那兒`→`那裡`, `哪兒`→`哪裡`, `一點兒`→`一點`, `一會兒`→`一下` / `等一下`, `沒事兒`→`沒事` / `沒關係`.

---

## 2. Danh sách cấm/thay thế gốc (từ đặc tả Mục 2.1)

| Từ Đại lục (giản/phồn) | Từ chuẩn Đài Loan | Ghi chú |
|---|---|---|
| 出租车 / 出租車 | 計程車 | |
| 地铁 / 地鐵 | 捷運 | |
| 公交车 / 公交車 / 公交 | 公車 | |
| 外卖 / 外賣 | 外送 | |
| 视频 / 視頻 | 影片 | |
| 软件 / 軟件 | 軟體 | |
| 硬件 / 硬體 (giản: 硬件) | 硬體 | |
| 信息 | 資訊 / 訊息 | |
| 质量 / 質量 | 品質 | Trong đời sống hằng ngày dùng 品質 |
| 土豆 | 馬鈴薯 | Ở Đài Loan 土豆 nghĩa là đậu phộng (花生) |
| 打印 | 列印 | |
| 网络 / 網絡 | 網路 | |
| 鼠标 / 鼠標 | 滑鼠 | |
| 手机 | 手機 | Chữ giản thể bắt buộc đổi |
| 酸奶 | 優格 | |
| 方便面 / 方便麵 | 泡麵 | |
| 塑料袋 | 塑膠袋 | |
| 打车 / 打車 | 叫車 / 搭計程車 | |
| 房东 | 房東 | Chữ giản thể bắt buộc đổi |
| 租房 | 租屋 | |
| 小区 / 小區 | 社區 | |
| 物业 / 物業 | 管理員 / 管理室 | |
| 医保 / 醫保 | 健保 | |
| 居住证 / 居住證 | 居留證 | |
| 身份证 / 身份證 | 身分證 | Chuẩn Bộ Nội vụ & Bộ Giáo dục Đài Loan |
| 银行卡 / 銀行卡 | 金融卡 / 提款卡 | |
| 信用卡 | 信用卡 | Giữ chuẩn phồn thể |
| 便利店 | 便利商店 / 超商 | |
| 超市 | 超市 | Giữ chuẩn phồn thể |
| 充值 | 儲值 | |
| 退税 | 退稅 | Chữ giản thể bắt buộc đổi |
| 快递 | 宅配 / 快遞 | Chữ giản thể bắt buộc đổi; gửi hàng trong nước hay dùng 宅配 |
| 垃圾分类 | 垃圾分類 | Chữ giản thể bắt buộc đổi |
| 垃圾车 | 垃圾車 | Chữ giản thể bắt buộc đổi |

---

## 3. Danh sách mở rộng do pipeline bổ sung (bổ sung cho đời sống tại Đài Loan)

Các cặp từ dưới đây được bổ sung thêm ngoài danh sách gốc ở Mục 2.1, nhắm vào các tình huống thực tế của người Việt tại Đài Loan (khám bệnh, thuê nhà, đi làm, ăn uống, mua sắm, giao thông, ngân hàng):

### 3.1 Giao thông & đi lại (bổ sung)
| Từ cấm (Đại lục) | Từ chuẩn Đài Loan | Lý do bổ sung |
|---|---|---|
| 摩托車 / 摩托车 | 機車 | Người Đài gần như chỉ nói 機車 |
| 電瓶車 / 电瓶车 | 電動機車 / 電動自行車 | Phương tiện phổ biến của lao động Việt tại Đài |
| 打的 | 搭計程車 / 叫車 | Cách gọi taxi kiểu Đại lục |
| 動車 / 动车 | 高鐵 / 火車 | Đài Loan dùng 高鐵 (HSR) và 台鐵/火車 (TRA) |
| 大巴 | 遊覽車 / 客運 | Xe khách đường dài tại Đài là 客運 |
| 站台 / 站臺 | 月台 | Sân ga MRT / TRA / HSR |
| 駕駛證 / 驾驶证 | 駕照 | Bằng lái xe |
| 立交橋 / 立交桥 | 交流道 / 高架橋 | Đường cao tốc / cầu vượt |
| 司機師傅 / 司机师傅 | 司機先生 / 司機大哥 | Xưng hô tự nhiên tại Đài |

### 3.2 Y tế & sức khỏe (bổ sung)
| Từ cấm (Đại lục) | Từ chuẩn Đài Loan | Lý do bổ sung |
|---|---|---|
| 大夫 | 醫生 / 醫師 | Đài Loan dùng 醫生 hoặc 醫師 |
| 醫保卡 / 医保卡 | 健保卡 | Thẻ BHYT Đài Loan |
| 創可貼 / 创可贴 | OK繃 | Băng cá nhân |
| 掛點滴 / 挂点滴 / 輸液 / 输液 | 打點滴 | Truyền nước tại bệnh viện/phòng khám |
| 口腔科 | 牙科 | Khoa răng |
| 衛生院 / 卫生院 | 衛生所 / 診所 | Trạm y tế / phòng khám |
| B超 | 超音波 | Siêu âm |
| 住院部 | 病房 | Khu nội trú |

### 3.3 Nhà ở & sinh hoạt (bổ sung)
| Từ cấm (Đại lục) | Từ chuẩn Đài Loan | Lý do bổ sung |
|---|---|---|
| 空調 / 空调 | 冷氣 | Máy lạnh (rất hay gặp khi báo hỏng nhà trọ) |
| 衛生間 / 卫生间 | 廁所 / 浴室 | Nhà vệ sinh / phòng tắm |
| 煤氣 / 煤气 / 燃氣 / 燃气 | 瓦斯 | Bếp gas / bình nóng lạnh dùng gas |
| 寬帶 / 宽带 | 寬頻 / 網路 | Mạng internet cáp quang |
| 保安 | 警衛 / 保全 | Bảo vệ tòa nhà |
| 保潔 / 保洁 | 清潔人員 | Nhân viên vệ sinh |
| 毛坯房 | 毛胚屋 | Nhà thô chưa nội thất |

### 3.4 Ăn uống & mua sắm (bổ sung)
| Từ cấm (Đại lục) | Từ chuẩn Đài Loan | Lý do bổ sung |
|---|---|---|
| 服務員 / 服务员 | 店員 / 服務人員 | Gọi 服務員 nghe rất Đại lục; Đài dùng 不好意思 / 店員 |
| 買單 / 买单 | 結帳 | Tính tiền |
| 小票 | 明細 / 收據 | Phiếu chi tiết / biên lai (phân biệt với 統一發票) |
| 收銀台 / 收银台 | 結帳櫃檯 | Quầy thanh toán |
| 盒飯 / 盒饭 | 便當 | Cơm hộp |
| 夜宵 | 宵夜 | Ăn khuya |
| 米飯 / 米饭 | 白飯 | Cơm trắng |
| 西紅柿 / 西红柿 | 番茄 | Cà chua |
| 菠蘿 / 菠萝 | 鳳梨 | Dứa / thơm |
| 芝士 | 起司 | Phô mai |
| 黃油 / 黄油 | 奶油 | Bơ |
| 三文魚 / 三文鱼 | 鮭魚 | Cá hồi |
| 金槍魚 / 金枪鱼 | 鮪魚 | Cá ngừ |
| 牛油果 | 酪梨 | Quả bơ |
| 冰激凌 | 冰淇淋 | Kem |
| 包郵 / 包邮 | 免運 / 免運費 | Miễn phí vận chuyển |

### 3.5 Công việc, giấy tờ, ngân hàng & công nghệ (bổ sung)
| Từ cấm (Đại lục) | Từ chuẩn Đài Loan | Lý do bổ sung |
|---|---|---|
| 工資 / 工资 | 薪水 / 薪資 | Tiền lương |
| 社保 | 勞保 / 勞健保 | Bảo hiểm lao động Đài Loan |
| 五險一金 / 五险一金 | 勞健保 | Hệ thống BHXH Đại lục, không tồn tại ở Đài |
| 公積金 / 公积金 | 勞退 | Quỹ hưu trí lao động |
| 公安局 | 警察局 / 派出所 | Cơ quan công an/cảnh sát Đài Loan là 警察局 |
| 公安 | 警察 | Cảnh sát Đài Loan là 警察 |
| 暫住證 / 暂住证 | 居留證 | Thẻ cư trú ARC |
| 戶口本 / 户口本 | 戶口名簿 / 戶籍謄本 | Sổ hộ khẩu |
| 居委會 / 居委会 | 里長辦公室 / 管委會 | Tổ dân phố / ban quản trị |
| 取錢 / 取钱 | 領錢 | Rút tiền ATM |
| 取款機 / 取款机 | 提款機 / ATM | Máy rút tiền |
| 儲蓄卡 / 储蓄卡 | 金融卡 / 提款卡 | Thẻ ghi nợ / thẻ ATM |
| 充電寶 / 充电宝 | 行動電源 | Pin sạc dự phòng |
| 短信 | 簡訊 | Tin nhắn SMS |
| 話費 / 话费 | 電話費 | Cước điện thoại |
| 優盤 / 优盘 / U盤 / U盘 | 隨身碟 | USB |
| 筆記本電腦 / 笔记本电脑 | 筆電 / 筆記型電腦 | Laptop |
| 數碼 / 数码 | 數位 | Kỹ thuật số |
| 郵箱 / 邮箱 | 電子信箱 / Email | Ở Đài 郵箱 chỉ hòm thư vật lý |
| 博客 | 部落格 | Blog |
| 評論區 / 评论区 | 留言區 | Mục bình luận |

### 3.6 Giao tiếp & xã giao (bổ sung)
| Từ cấm (Đại lục) | Từ chuẩn Đài Loan | Lý do bổ sung |
|---|---|---|
| 早上好 | 早安 | Lời chào buổi sáng chuẩn Đài Loan |
| 哪兒 / 哪儿 | 哪裡 | Bỏ cuốn lưỡi 兒 |
| 這兒 / 这儿 | 這裡 | Bỏ cuốn lưỡi 兒 |
| 那兒 / 那儿 | 那裡 | Bỏ cuốn lưỡi 兒 |
| 一點兒 / 一点儿 | 一點 | Bỏ cuốn lưỡi 兒 |
| 一會兒 / 一会儿 | 一下 / 等一下 | Bỏ cuốn lưỡi 兒 |
| 沒事兒 / 没事儿 | 沒事 / 沒關係 | Bỏ cuốn lưỡi 兒 |
| 哥們 / 哥们 | 朋友 / 兄弟 | Từ lóng Bắc Kinh |

---

## 4. Thuật ngữ đặc thù Đài Loan khuyến khích sử dụng
- **Giao thông**: 悠遊卡 (EasyCard), 一卡通 (iPASS), 捷運 (MRT), 台鐵 (TRA), 高鐵 (HSR), YouBike, 公車, 客運, 計程車, 機車, 月台
- **Y tế**: 健保卡, 診所, 掛號, 領藥, 藥局, 急診, 轉診, OK繃, 打點滴
- **Giấy tờ & Lao động**: 居留證 (ARC), 身分證, 移民署, 勞動部, 1955專線, 勞健保, 薪水, 仲介
- **Nhà ở**: 房東, 租屋, 押金, 管理費, 管理員/管理室, 水電費, 電費單, 瓦斯, 冷氣, 垃圾車, 資源回收
- **Mua sắm & Ăn uống**: 便利商店/超商, 統一發票, 載具, 外送, 便當, 宵夜, 結帳, 儲值, 宅配, 金融卡, 提款機

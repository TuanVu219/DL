# Nguồn dữ liệu và kiểm tra giấy phép (Alo Đài)

> Tài liệu này ghi nhận kết quả kiểm tra **trực tiếp từ trang chính thức** (không dựa vào trí nhớ). Nguồn nào không xác minh trực tiếp được giấy phép sẽ được đánh dấu **CHƯA SỬ DỤNG**.

Ngày kiểm tra lần đầu: **2026-11-30**

---

## 1. Tatoeba (Văn bản câu và liên kết `vie–cmn`)
- **Trạng thái**: ĐÃ XÁC MINH — ĐƯỢC PHÉP SỬ DỤNG (chỉ văn bản, **KHÔNG** dùng audio)
- **URL chính thức đã đọc**:
  - `https://tatoeba.org/en/terms_of_use` (HTTP 200)
  - `https://tatoeba.org/en/downloads` (HTTP 200)
- **Giấy phép**: **CC BY 2.0 FR** (mặc định cho câu văn bản); một phần câu được phát hành theo **CC0 1.0**.
- **Trích đoạn điều khoản (từ trang chính thức)**:
  > *"Creative Commons Attribution 2.0 France license (CC-BY 2.0 FR) for the use of textual sentences. The BY mention implies a single restriction on the use, reuse, modification and distribution of the sentence: a condition of attribution. That is, using, reusing, modifying and distributing the sentence is only allowed if the name of the author is cited."* (`tatoeba.org/en/terms_of_use`)
  > *"These files are released under CC BY 2.0 FR. A part of our sentences are also available under CC0 1.0."* (`tatoeba.org/en/downloads`)
- **Ngày kiểm tra**: `2026-11-30`
- **Cách ghi công**: Lưu đầy đủ `sentence_id` (tiếng Việt và tiếng Trung), tên tác giả (`username`), giấy phép từng câu (`CC BY 2.0 FR` hoặc `CC0 1.0`), trường `derivedFrom` (nếu viết lại lịch sự từ câu gốc), và đường dẫn `https://tatoeba.org/en/sentences/show/<id>` trong `ATTRIBUTION.md` và `data/credits.json` (dùng trực tiếp cho màn hình "Ghi công" trong app). Tuyệt đối bỏ qua file audio.

---

## 2. CC-CEDICT (MDBG)
- **Trạng thái**: ĐÃ XÁC MINH — **CHỈ TRA CỨU NỘI BỘ, KHÔNG NHÚNG VÀO `phrases.json`**
- **URL chính thức đã đọc**:
  - `https://www.mdbg.net/chinese/dictionary?page=cc-cedict` (HTTP 200)
- **Giấy phép**: **Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)**
- **Trích đoạn điều khoản (từ trang chính thức)**:
  > *"This work is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License. It more or less means that you are allowed to use this data for both non-commercial and commercial purposes provided that you: mention where you got the data from (attribution) and that in case you improve / add to the data you will share these changes under the same license (share alike)."*
- **Ngày kiểm tra**: `2026-11-30`
- **Quy định dự án**: Do điều khoản **ShareAlike (CC BY-SA 4.0)**, **TUYỆT ĐỐI KHÔNG nhúng** dữ liệu CC-CEDICT vào `data/phrases.json`. Chỉ dùng để tra cứu nội bộ (đối chiếu nghĩa/đọc chữ); nếu cần nhúng phải xin xác nhận người dùng trước.

---

## 3. Mozilla Common Voice (`zh-TW`, chỉ phần văn bản câu)
- **Trạng thái**: ĐÃ XÁC MINH (từ kho mã nguồn chính thức trên GitHub) — CHƯA SỬ DỤNG TRONG GIAI ĐOẠN A
- **URL chính thức đã đọc**:
  - `https://commonvoice.mozilla.org/en/terms` (HTTP 200, trang SPA)
  - `https://raw.githubusercontent.com/common-voice/common-voice/main/README.md` (HTTP 200)
- **Giấy phép**: **CC0 1.0 Public Domain** (cho văn bản câu trong `/server/data` và bộ dữ liệu đóng góp; riêng mã nguồn web app dùng MPL 2.0).
- **Trích đoạn điều khoản (từ kho chính thức `common-voice/common-voice`)**:
  > *"The majority of our sentence text in `/server/data` comes directly from user submissions in our Sentence Collector or they are scraped from Wikipedia using our extractor tool, and are released under a CC0 public domain Creative Commons license."*
- **Ngày kiểm tra**: `2026-11-30`
- **Cách ghi công**: Ghi nhận nguồn Mozilla Common Voice (`zh-TW`, CC0 1.0) nếu dùng văn bản câu ở giai đoạn sau. Lưu ý kiểm tra riêng từng file câu trong `zh-TW` (không dùng các tệp ngoại lệ như Europarl).

---

## 4. Wikivoyage — Chinese Phrasebook
- **Trạng thái**: ĐÃ XÁC MINH — **CHỈ TRA CỨU NỘI BỘ, KHÔNG NHÚNG VÀO `phrases.json`**
- **URL chính thức đã đọc**:
  - `https://en.wikivoyage.org/wiki/Chinese_phrasebook` (HTTP 200)
  - `https://en.wikivoyage.org/wiki/Wikivoyage:Copyleft` (HTTP 200)
- **Giấy phép**: **Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)** (một phần lịch sử có thể mang CC BY-SA 3.0).
- **Trích đoạn điều khoản (từ trang chính thức)**:
  > *"All written contributions to this project are automatically licensed under the CC BY-SA 4.0 License... Consequently, all redistributed and derivative works of Wikivoyage text must also be licensed as CC-by-SA 4.0."*
- **Ngày kiểm tra**: `2026-11-30`
- **Quy định dự án**: Do điều khoản **ShareAlike (CC BY-SA 4.0)**, **TUYỆT ĐỐI KHÔNG nhúng** nội dung Wikivoyage vào `data/phrases.json`. Chỉ tham khảo nội bộ; nếu muốn nhúng phải xin xác nhận người dùng trước.

---

## 5. Nguồn chính thức Chính phủ Đài Loan (chỉ lấy SỰ KIỆN cho Giai đoạn E)

### 5.1 Nền tảng dữ liệu mở Đài Loan (`data.gov.tw`)
- **Trạng thái**: ĐÃ XÁC MINH
- **URL chính thức đã đọc**: `https://data.gov.tw/license` (HTTP 200)
- **Giấy phép**: **政府資料開放授權條款－第1版 (Open Government Data License, version 1.0 / OGDL-Taiwan-1.0)** — tương thích **CC BY 4.0**.
- **Trích đoạn điều khoản**:
  > *"(一)各機關所提供之開放資料，授權使用者不限目的、時間及地域、非專屬、不可撤回、免授權金進行利用... (二)使用者利用依本條款提供之開放資料，及後續之衍生物，應以符合附件所示「顯名聲明」要求之方式，明確標示原資料提供機關之相關聲明。"*
  > *"4.2. The License is compatible with the Creative Commons Attribution License 4.0 International."*
- **Ngày kiểm tra**: `2026-11-30`
- **Cách ghi công**: Ghi rõ tên cơ quan cung cấp dữ liệu, URL trang nguồn, ngày kiểm tra và tuyên bố OGDL-Taiwan-1.0.

### 5.2 Bộ Lao động Đài Loan (`mol.gov.tw` và `english.mol.gov.tw`)
- **Trạng thái**: ĐÃ XÁC MINH
- **URL chính thức đã đọc**:
  - `https://www.mol.gov.tw/2578/2584/3276/post` (HTTP 200)
  - `https://english.mol.gov.tw/21139/21145/57100/post` (HTTP 200)
- **Giấy phép**: **Open Government Data License, version 1.0 (OGDL-Taiwan-1.0)** (trừ logo cơ quan, nhãn hiệu, hoặc tác phẩm có ghi chú riêng cần xin phép).
- **Trích đoạn điều khoản**:
  > *"all of data and materials on the Ministry of Labor website, which are deemed as protected under copyrights and published publicly, are provided under 'Open Government Data License, version 1.0' in a free of charge, non-exclusive, and sublicensable method for the public... However, the attribution shall be provided in the further application."*
- **Ngày kiểm tra**: `2026-11-30`
- **Cách ghi công**: Ghi rõ nguồn Bộ Lao động Đài Loan (勞動部 / Ministry of Labor, Taiwan), URL chính xác của sự kiện và ngày kiểm tra.

### 5.3 Sở Di trú Đài Loan (`immigration.gov.tw`)
- **Trạng thái**: ĐÃ XÁC MINH
- **URL chính thức đã đọc**: `https://www.immigration.gov.tw/6614/6673/15856/` (HTTP 200)
- **Giấy phép**: **政府資料開放授權條款－第1版 (OGDL-Taiwan-1.0)**.
- **Trích đoạn điều khoản**:
  > *"內政部移民署網站上刊載之所有資料與素材，其得受著作權保護之範圍，採政府資料開放授權條款-第1版發布，以無償、非專屬、得由使用者再授權之方式提供公眾使用... 然使用時應註明出處。"*
- **Ngày kiểm tra**: `2026-11-30`
- **Cách ghi công**: Ghi rõ nguồn Sở Di trú Bộ Nội vụ Đài Loan (內政部移民署 / National Immigration Agency), URL và ngày kiểm tra.

### 5.4 Cơ quan Bảo hiểm Y tế Quốc gia Đài Loan (`nhi.gov.tw`)
- **Trạng thái**: **CẦN NGƯỜI XÁC MINH — KHÔNG SỬ DỤNG**
- **Các URL đã thử trực tiếp ngày `2026-11-30`**:
  - `https://www.nhi.gov.tw/` → **HTTP 403 Forbidden**
  - `https://www.nhi.gov.tw/en/` → **HTTP 403 Forbidden**
  - `https://english.nhi.gov.tw/` → **DNS không phân giải được (`Could not resolve host`)**
- **Ghi chú**: `https://data.gov.tw/` truy cập bình thường (HTTP 200, đã xác minh `OGDL-Taiwan-1.0`). Riêng các trang trực tiếp của `nhi.gov.tw` được đánh dấu **cần người xác minh**; KHÔNG sử dụng nguồn trung gian không chính thức.

### 5.5 Từ điển Quốc ngữ Bộ Giáo dục Đài Loan (`language.moe.gov.tw`, `dict.concised.moe.edu.tw`)
- **Trạng thái**: ĐÃ XÁC MINH — **CHỈ TRA CỨU NỘI BỘ, KHÔNG NHÚNG/BIÊN TẬP LẠI (CC BY-ND)**
- **URL chính thức đã đọc**:
  - `https://language.moe.gov.tw/001/Upload/Files/site_content/M0001/respub/index.html` (HTTP 200)
  - `https://dict.concised.moe.edu.tw/` (HTTP 200)
  - `https://raw.githubusercontent.com/g0v/moedict-data/master/README.md` (HTTP 200)
- **Giấy phép**: **創用CC-姓名標示-禁止改作 3.0 臺灣授權條款 (CC BY-ND 3.0 TW)**
- **Trích đoạn điều khoản (từ trang chính thức `language.moe.gov.tw`)**:
  > *"相關資料採「創用CC-姓名標示-禁止改作 3.0 臺灣授權條款」釋出。本授權條款允許使用者重製、散布、傳輸著作（包括商業性利用），但不得修改該著作，使用時必須遵照「使用說明」之內容要求。"*
- **Ngày kiểm tra**: `2026-11-30`
- **Quy định dự án**: Do điều khoản **禁止改作 (NoDerivatives)** và khác biệt giữa âm đọc văn viết cổ điển trong từ điển (`頭髮 tóu fǎ`) với khẩu ngữ Đài Loan thực tế (`tóu fà`, `這個 zhèi ge`), **KHÔNG nhúng dữ liệu từ điển MOE** và **KHÔNG tự quyết hàng loạt**; các từ có thanh nhẹ/âm đọc đặc thù Đài Loan được đánh dấu **"cần người Đài xác nhận"** trong `docs/pronunciation_rules.md` và file review.

### 5.6 Các trang chính thức đã kiểm chứng trực tiếp cho `data/emergency.json` (Ngày kiểm tra: `2026-11-30`)
- **Sở Cảnh sát Đài Loan (`npa.gov.tw`, `165.npa.gov.tw`)**:
  - `https://www.npa.gov.tw/ch/index` (HTTP 200 — xác minh `110報案`, `165 全民防騙`).
  - `https://165.npa.gov.tw/` (HTTP 200 — `內政部警政署 165 全民防騙網`; trang SPA không có giờ chi tiết trong HTML tĩnh nên trường giờ để `null`).
- **Sở Phòng cháy Chữa cháy Đài Loan (`nfa.gov.tw`)**:
  - `https://www.nfa.gov.tw/cht/index.php?code=list&ids=66` (HTTP 200 — xác minh nguyên văn `119` 24 giờ, `112` di động không cần SIM, hướng dẫn tiếng Trung/Anh bấm `0` chuyển `110`, bấm `9` chuyển `119`).
- **Bộ Lao động Đài Loan (`mol.gov.tw`)**:
  - `https://www.mol.gov.tw/` (HTTP 200 — xác minh `勞工諮詢申訴專線：1955`).
  - `https://1955.gov.tw/` → **HTTP 403 Cloudflare** (nên giờ phục vụ & danh sách ngôn ngữ để `null` chờ người xác minh trên trình duyệt).
- **Bộ Y tế và Phúc lợi — Cục Dịch vụ Bảo vệ (`dep.mohw.gov.tw`)**:
  - `https://dep.mohw.gov.tw/DOPS/lp-1303-105.html` (HTTP 200 — xác minh `113保護專線` thuộc phạm vi bạo lực gia đình, xâm hại/quấy rối tình dục, bảo vệ trẻ em).
  - `https://ecare.mohw.gov.tw/` → **ConnectTimeout** (nên giờ phục vụ & danh sách ngôn ngữ để `null`).
- **Sở Di trú Đài Loan (`immigration.gov.tw`)**:
  - `https://www.immigration.gov.tw/5385/` và `https://www.immigration.gov.tw/5475/` (HTTP 200 — xác minh `外來人士在臺生活諮詢服務熱線：國內 1990 國外 886-800-001990`).
  - `https://iff.immigration.gov.tw/` → **DNS không phân giải được** (nên danh sách ngôn ngữ của `1990` để `null`, **KHÔNG khẳng định có tiếng Việt** khi chưa đọc trực tiếp trang chi tiết).

- **Bộ Y tế và Phúc lợi — Tâm lý & Phúc lợi (`mohw.gov.tw`)**:
  - `https://www.mohw.gov.tw/cp-2626-19209-1.html` (HTTP 200, kiểm tra `2026-11-30`; trang gốc đăng `105-04-28`, cập nhật `111-04-21` — xác minh `1925` 24/7 miễn phí, `1995` 生命線, `1980` 張老師; không nêu ngoại ngữ nên `supportedLanguages=null`).
  - `https://mohw.gov.tw/cp-4250-50587-1.html` (HTTP 200, kiểm tra `2026-11-30`; trang thông báo cũ ngày `108-12-19` [2019-12-19] — xác minh `1925` miễn phí 24/7).
  - `https://1957.mohw.gov.tw/` → **ConnectTimeout** ngày `2026-11-30` (để `null` trong `data/emergency.json`).

---

## 6. Công cụ mã nguồn mở sử dụng trong pipeline

### 6.1 OpenCC (`opencc-python-reimplemented`, cấu hình `s2twp`)
- **Trạng thái**: ĐÃ XÁC MINH
- **URL chính thức đã đọc**: `https://raw.githubusercontent.com/BYVoid/OpenCC/master/LICENSE` (HTTP 200)
- **Giấy phép**: **Apache License 2.0**
- **Trích đoạn điều khoản**: *"Apache License, Version 2.0, January 2004"*
- **Ngày kiểm tra**: `2026-11-30`

### 6.2 pypinyin
- **Trạng thái**: ĐÃ XÁC MINH
- **URL chính thức đã đọc**: `https://raw.githubusercontent.com/mozillazg/python-pinyin/master/LICENSE.txt` (HTTP 200)
- **Giấy phép**: **MIT License**
- **Trích đoạn điều khoản**: *"The MIT License (MIT) — Permission is hereby granted, free of charge, to any person obtaining a copy of this software..."*
- **Ngày kiểm tra**: `2026-11-30`

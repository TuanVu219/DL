# Quy tắc Pinyin chuẩn, Đọc số và Phiên âm bồi kiểu Việt (`viRead`) — Alo Đài

> **Phiên bản khóa (`meta.viReadVersion`)**: **`1.0.0`** (đã khóa chuẩn v1).
> **Chính sách phiên bản**: Mọi thay đổi quy tắc sau khi khóa v1 bắt buộc phải tăng `VIREAD_VERSION` và chạy lại toàn bộ pipeline sinh `pinyin`, `pinyinSpoken`, `viRead`, `slotVariants`.

> **Thông báo hiển thị trong ứng dụng (`meta.pronunciationNotice`)**:
> *"Phiên âm chỉ gần đúng, nghe giọng đọc để chính xác hơn."*

> **Nguyên tắc kỹ thuật**: `pinyin`, `pinyinSpoken`, `viRead`, `viReadWarn` và `slotVariants` đều được sinh **100% bằng code xác định** (`scripts/number_reading.py`, `scripts/pinyin_gen.py`, `scripts/viread_gen.py`, `scripts/slot_render.py`), **KHÔNG** để LLM tự viết rời rạc. Mọi cặp `(phụ âm đầu + vần)` trong toàn bộ 415 âm tiết cơ bản tiếng Quan Thoại được kiểm chứng **đơn ánh tuyệt đối (0 xung đột)**.

---

## Phần I. Quy ước Hán ngữ Pinyin (`pinyin`) & Pinyin khẩu ngữ (`pinyinSpoken`)

### 1. Biến điệu `不` và `一` (CÓ ghi trong cả `pinyin` và `pinyinSpoken`)
- **`不` (nguyên thanh 4 `bù`)**:
  - Trước thanh 4 → **`bú`** (`不要 bú yào`, `不是 bú shì`, `不錯 bú cuò`, `不用 bú yòng`, `不會 bú huì`, `我不去 wǒ bú qù`).
  - Trước thanh 1, 2, 3 hoặc đứng riêng/cuối vế → giữ **`bù`** (`不高 bù gāo`, `不行 bù xíng`, `不好 bù hǎo`, `不 bù`). Ngoại lệ cố định: `對不起 duì bu qǐ`.
- **`一` (nguyên thanh 1 `yī`)**:
  - Trước thanh 4 → **`yí`** (`一個 yí gè`, `一下 yí xià`, `一樣 yí yàng`, `一輛 yí liàng`, `一定 yí dìng`).
  - Trước thanh 1, 2, 3 → **`yì`** (`一杯 yì bēi`, `一班 yì bān`, `一年 yì nián`, `一直 yì zhí`, `一點 yì diǎn`, `一起 yì qǐ`).
  - **GIỮ NGUYÊN `yī`** cho số thứ tự, ngày tháng, thứ, đếm số, đứng riêng/cuối vế: `第一 dì yī`, `一月 yī yuè`, `一號 yī hào`, `星期一 xīng qí yī`, `禮拜一 lǐ bài yī`, `週一 zhōu yī`, `初一 chū yī`, `統一發票 tǒng yī fā piào`, `一、二、三 yī, èr, sān`, `一 yī`.

### 2. Biến điệu thanh 3: tách rõ `pinyin` chuẩn và cách đọc thật (`pinyinSpoken` + `viRead`)
- **`pinyin`** (chính tả chuẩn): **KHÔNG** ghi biến điệu thanh 3 (`可以 Kě yǐ`, `老闆 Lǎo bǎn`, `五百 Wǔ bǎi`, `健保卡 Jiàn bǎo kǎ`).
- **`pinyinSpoken` (tùy chọn) & `viRead`** (phản ánh cách đọc thật):
  - **Chuỗi ĐÚNG 2 âm tiết thanh 3 liền nhau** (trong cùng một vế câu): âm tiết đầu đổi sang đọc như **thanh 2** (dấu sắc trong `viRead`):
    - `可以` → `Ké yǐ` / `khớ ỉ`
    - `老闆` → `Láo bǎn` / `láo pản`
    - `五百` → `Wú bǎi` / `ú pải`
    - `我想` → `Wó xiǎng` / `úa xiảng`
    - `哪裡` → `Ná lǐ` / `ná lỉ`
    - `管理費` → `Guán lǐ fèi` / `coán lỉ phầy`
    - `想請` → `Xiáng qǐng` / `xiáng ch'ỉnh`
    - `健保卡` → `Jiàn báo kǎ` / `chiền páo khả`
  - **Chuỗi từ 3 âm tiết thanh 3 trở lên liên tiếp** (ví dụ `我想把`, `而且有點`): **KHÔNG tự quyết nhịp biến điệu**, giữ nguyên thanh gốc và gắn cờ bắt buộc trong `viReadWarn` (`chuỗi ≥3 thanh 3 liên tiếp '...' (cần người duyệt xác nhận)`).

### 3. Quy ước đọc chữ số (`scripts/number_reading.py`)
Kể cả khi `zh` giữ chữ số Ả Rập cho dễ nhìn trên màn hình, `pinyin` và `viRead` vẫn sinh đầy đủ cách đọc:
- **Số điện thoại / đường dây nóng**: đọc từng chữ số, số **`1` đọc là `yāo` (`iao`)**, và **vẫn đi qua bước kiểm tra biến điệu & chuỗi ≥ 3 thanh 3 liền nhau**:
  - `119` → `yāo yāo jiǔ` (`iao iao chiểu`) — không có chuỗi thanh 3.
  - `1955` → `yāo jiǔ wǔ wǔ` (`iao chiểu ủ ủ`) — **có chuỗi 3 thanh 3 `九五五`**, giữ nguyên và **gắn cờ cho người duyệt**, không tự quyết.
  - `110` → `yāo yāo líng` (`iao iao lính`) — không có chuỗi thanh 3.
  - `112` → `yāo yāo èr` (`iao iao ờr`) — không có chuỗi thanh 3.
  - Số di động (`09xx-xxx-xxx`): cặp 2 chữ số thanh 3 liền nhau (`九五`, `五五`) áp dụng biến điệu chữ đầu sang thanh 2; chuỗi ≥ 3 chữ số thanh 3 liền nhau (`九五五`, `五九五`) giữ nguyên và gắn cờ cho người duyệt.
- **Câu có slot (`data/slots.json` + `scripts/slot_render.py`)**: biến điệu thanh 3 và `一`/`不` phụ thuộc trực tiếp âm tiết đứng trước và sau slot (ví dụ `開始 + 手 → kāi shí shǒu`, `開始 + 手指 → cờ ≥3 thanh 3 '始手指'`). Mọi tổ hợp slot được sinh `slotVariants` đầy đủ (`pinyin`, `pinyinSpoken`, `viRead`, `viReadWarn`) và chạy Taiwan lint bắt buộc.
- **Giá tiền & số lượng**: tự áp dụng `兩 (liǎng)` cho `2`, `200`, `2000` trước đơn vị tiền/lượng từ (`200元` → `liǎng bǎi yuán`, `2個` → `liǎng gè`, `500元` → `wǔ bǎi yuán`, `1杯` → `yì bēi`).
- **Ngày giờ**: năm đọc từng chữ số (`2026年` → `èr líng èr liù nián`), tháng/ngày giữ `1` là `yī` (`1月1號` → `yī yuè yī hào`), giờ dùng `兩點` cho `2點`, `8:30` → `bā diǎn sān shí fēn`, `2:05` → `liǎng diǎn líng wǔ fēn`.

### 4. Thanh nhẹ và cách đọc đặc thù Đài Loan (CẦN NGƯỜI ĐÀI XÁC NHẬN)
- Đã kiểm tra giấy phép Từ điển Quốc ngữ Bộ Giáo dục Đài Loan (`language.moe.gov.tw`: **CC BY-ND 3.0 TW**, không nhúng/biên tập lại). Do khác biệt giữa âm văn viết cổ điển trong từ điển (`頭髮 tóu fǎ`) và khẩu ngữ Đài Loan thực tế (`tóu fà`, `這個 zhèi ge`, `便宜 pián yi / pián yí`), pipeline **KHÔNG tự quyết hàng loạt** mà tự động gắn cờ **`cần người Đài xác nhận thanh nhẹ/âm Đài`** cho các từ sau:

| Từ | Cách đọc tạm dùng trong code | Phương án khác / lưu ý cần người Đài xác nhận |
|---|---|---|
| `便宜` | `pián yi` | `pián yí` (thanh 2 phổ biến ở Đài) |
| `這個` / `那個` | `zhè gè` / `nà gè` | Khẩu ngữ Đài thường đọc `zhèi ge` / `nèi ge` |
| `垃圾` | `lè sè` | Chuẩn Đài Loan (khác Đại lục `lājī`) |
| `頭髮` | `tóu fà` | Khẩu ngữ dùng `fà` (từ điển MOE ghi `fǎ`) |
| `星期` | `xīng qí` | Âm Đài `qí` (khác `qī`) |
| `舒服` | `shū fu` | Đôi khi đọc `shū fú` |
| `謝謝` | `xiè xie` | Thanh nhẹ `xie` hay thanh 4 `xiè` |
| `麻煩` | `má fan` | Thanh nhẹ `fan` hay thanh 2 `fán` |
| `不好意思` | `bù hǎo yì si` | Thanh nhẹ `si` |
| `知道` | `zhī dào` | Đài thường đọc rõ thanh 4 `dào` |
| `咳嗽` | `ké sòu` | Đài thường đọc rõ thanh 4 `sòu` |
| `東西`, `朋友`, `衣服`, `時候`, `關係`, `告訴`, `漂亮`, `認識`, `清楚`, `休息` | thanh nhẹ âm sau | Xác nhận giữ thanh nhẹ hay đọc rõ thanh theo khẩu ngữ Đài |

---

## Phần II. Bảng quy tắc phiên âm bồi kiểu Việt (`viRead`) — Đơn ánh 100%

### 1. Chú giải hiển thị trong app (`meta.legend`)
- **Dấu nháy đơn `'` sau phụ âm** (`p'`, `ch'`, `tr'`, `ts'`): **BẬT HƠI MẠNH** (đặt tay trước miệng thấy luồng hơi bật ra).
- **Thanh điệu**: Thanh 1 → **ngang** (`ma`), Thanh 2 → **sắc** (`má`), Thanh 3 → **hỏi** (`mả`), Thanh 4 → **huyền** (`mà`), Thanh nhẹ → **ngang** (`ma`, đọc nhẹ và ngắn).
- **Âm đặc biệt**: `sh` (uốn lưỡi nhẹ, khác `s`), `r` (nhẹ, không rung lưỡi), `uy` (tròn môi `ü`), `ơr` (cuốn lưỡi cuối âm `er`).

### 2. Bảng 21 phụ âm đầu (21 ký hiệu phân biệt hoàn toàn — 0 xung đột)

| Pinyin | `viRead` | Phân biệt & cách đọc |
|---|---|---|
| `b` | `p` | Không bật hơi (nhẹ) |
| `p` | `p'` | **Bật hơi mạnh** (khác `b→p` và khác `f→ph`) |
| `m` | `m` | Như "m" tiếng Việt |
| `f` | `ph` | Môi dưới chạm răng trên, đọc nhẹ |
| `d` | `t` | Không bật hơi |
| `t` | `th` | Bật hơi mạnh |
| `n` | `n` | Như "n" tiếng Việt |
| `l` | `l` | Như "l" tiếng Việt |
| `g` | `c` | Không bật hơi |
| `k` | `kh` | Bật hơi mạnh |
| `h` | `h` | Như "h" tiếng Việt |
| `j` | `ch` | Mặt lưỡi phẳng, không bật hơi |
| `q` | `ch'` | Mặt lưỡi phẳng + **bật hơi mạnh** |
| `x` | `x` | Mặt lưỡi phẳng, êm |
| `zh` | `tr` | Uốn lưỡi nhẹ, không bật hơi |
| `ch` | `tr'` | Uốn lưỡi nhẹ + **bật hơi mạnh** |
| `sh` | `sh` | Uốn lưỡi nhẹ (phân biệt với `s` phẳng lưỡi) |
| `r` | `r` | Nhẹ, không rung lưỡi mạnh |
| `z` | `ts` | Đầu lưỡi chạm răng, không bật hơi |
| `c` | `ts'` | Đầu lưỡi chạm răng + **bật hơi mạnh** |
| `s` | `s` | Đầu lưỡi chạm răng, nhẹ |
| `y`, `w` | *(rỗng)* | Chuyển thẳng sang vần tương ứng (`yī→i`, `wǒ→ủa`, `yuàn→uyền`) |

### 3. Bảng ánh xạ vần (đơn ánh hoàn toàn trên 415 âm tiết cơ bản)

| Nhóm | Pinyin | `viRead` | Ví dụ |
|---|---|---|---|
| Vần đơn | `a` | `a` | `mā` → `ma`, `bà` → `pà` |
| | `o` (sau `b/p/m/f`) / khác | `ua` / `ô` | `bō` → `pua`, `pó` → `p'úa`, `ō` → `ô` |
| | `e` | `ơ` | `chē` → `tr'ơ`, `hē` → `hơ`, `zhè` → `trờ` |
| | `er` | `ơr` | `èr` → `ờr`, `ér` → `ớr` (khác `e→ơ`) |
| | `i` (sau `zh/ch/sh/r/z/c/s`) | `ư` | `shǐ` → `shử`, `shì` → `shừ`, `sì` → `sừ` |
| | `i` (các âm đầu khác) | `i` | `nǐ` → `nỉ`, `jì` → `chì`, `yī` → `i` |
| | `u` (không phải sau `j/q/x/y`) | `u` | `bù` → `pù`, `zhù` → `trù`, `wǔ` → `ủ` |
| | `ü` (và `u` sau `j/q/x/y`) | `uy` | `qù` → `ch'uỳ`, `nǚ` → `nuỷ`, `yǔ` → `uỷ` |
| Nhóm `a/e/o` | `ai` | `ai` | `kāi` → `khai`, `zài` → `tsài` |
| | `ei` | `ây` | `bēi` → `pây`, `méi` → `mấy`, `gěi` → `cẩy` |
| | `ao` | `ao` | `hǎo` → `hảo`, `jiào` → `chiào` |
| | `ou` | `âu` | `zǒu` → `tsẩu`, `tóu` → `thấu` |
| | `an` | `an` | `kàn` → `khàn`, `sān` → `san` |
| | `en` | `ân` | `hěn` → `hẩn`, `wèn` → `uần`, `rén` → `rấn` |
| | `ang` | `ang` | `bāng` → `pang`, `fáng` → `pháng` |
| | `eng` | `âng` | `lěng` → `lẩng`, `chéng` → `tr'ấng` |
| | `ong` | `ung` | `tòng` → `thùng`, `cóng` → `ts'úng`, `dǒng` → `tủng` |
| Nhóm `i` | `ia` | `ia` | `jiā` → `chia`, `xià` → `xià` |
| | `ie` | `iê` | `xiè` → `xiề`, `jiě` → `chiể` |
| | `iao` | `iao` | `piào` → `p'iào`, `yāo` → `iao` |
| | `iu` / `you` | `iêu` / `iâu` | `jiù` → `chiều`, `yǒu` → `iẩu` |
| | `ian` | `iên` | `tiān` → `thiên`, `pián` → `p'iến`, `qián` → `ch'iến` |
| | `in` | `in` | `jīn` → `chin`, `xīn` → `xin` |
| | `iang` | `iang` | `xiǎng` → `xiảng`, `liǎng` → `liảng` |
| | `ing` | `inh` | `qǐng` → `ch'ỉnh`, `tīng` → `thinh` |
| | `iong` | `iung` | `xióng` → `xiúng`, `yòng` → `iùng` |
| Nhóm `u` | `ua` | `oa` | `guà` → `coà`, `huā` → `hoa`, `shuā` → `shoa` (khác `uo→ua`) |
| | `uo` | `ua` | `zuó` → `tsúa`, `duō` → `tua`, `shuō` → `shua`, `wǒ` → `ủa` |
| | `uai` | `oai` | `kuài` → `khoài`, `huài` → `hoài` |
| | `ui` (`uei`) | `uây` | `duì` → `tuầy`, `shuǐ` → `shuẩy`, `huì` → `huầy` |
| | `uan` | `oan` | `guān` → `coan`, `huàn` → `hoàn`, `wǎn` → `oản` |
| | `un` (`uen`) | `uân` | `zhǔn` → `truẩn`, `lún` → `luấn`, `chūn` → `tr'uân` |
| | `uang` | `oang` | `huáng` → `hoáng`, `chuáng` → `tr'oáng` |
| | `ueng` | `uâng` | `wēng` → `uâng` |
| Nhóm `ü` | `üe` | `uyê` | `yuè` → `uyề`, `xué` → `xuyế`, `jué` → `chuyế` |
| | `üan` | `uyên` | `yuàn` → `uyền`, `quán` → `ch'uyến`, `yuǎn` → `uyển` |
| | `ün` | `uyn` | `yùn` → `uỳn`, `xùn` → `xuỳn` |

## 8. Cấu hình đọc số `1` trong số điện thoại (`numberOneReading`) & ghi chú TTS
- Tham số `numberOneReading` nhận `"yao"` (mặc định) hoặc `"yi"`, lưu trong `meta.numberOneReading` của bộ dữ liệu.
- `pinyin`, `pinyinSpoken` và `viRead` cho các số điện thoại / đường dây nóng (`119`, `110`, `112`, `1955`, `09xx-...`) được tính tự động theo tham số này:
  - `"yao"` (mặc định): `119` → `yāo yāo jiǔ` / `iao iao chiểu`; `1955` → `yāo jiǔ wǔ wǔ` / `iao chiểu ủ ủ`.
  - `"yi"`: `119` → `yī yī jiǔ` / `i i chiểu`; `1955` → `yī jiǔ wǔ wǔ` / `i chiểu ủ ủ`.
- Mọi câu chứa `119`, `110`, `112`, `1955` đều tự động gắn cờ **"cần người Đài xác nhận"** trong `viReadWarn` và `reviewNotes` (vì thực tế tại Đài Loan nhiều người đọc `119/110` là `yī yī jiǔ / yī yī líng` hơn là `yāo`).
- **Lưu ý TTS (`zh-TW`)**: Giọng đọc `zh-TW` của trình duyệt/hệ điều hành tự đọc chữ số Ả Rập trong chuỗi `zh` theo bộ máy TTS trên thiết bị (có thể đọc `1` là `yī` hoặc `yāo`, không phụ thuộc `viRead`). **Cần thử nghiệm trực tiếp trên thiết bị thật (iOS/Android/Chrome)** để đảm bảo giọng đọc khớp kỳ vọng của người dùng.

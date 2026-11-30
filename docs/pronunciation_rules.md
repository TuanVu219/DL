# Quy tắc Pinyin chuẩn và Phiên âm bồi kiểu Việt (`viRead`) — Alo Đài

> **Thông báo hiển thị trong ứng dụng (`meta.pronunciationNotice`)**:
> *"Phiên âm chỉ gần đúng, nghe giọng đọc để chính xác hơn."*

> **Nguyên tắc kỹ thuật**: Cả `pinyin` và `viRead` đều được sinh **100% bằng code xác định** (`scripts/pinyin_gen.py` và `scripts/viread_gen.py`), **KHÔNG** để LLM tự viết rời rạc từng câu, đảm bảo nhất quán tuyệt đối. **Không tự ý thay đổi quy tắc sau khi đã chốt và sinh dữ liệu hàng loạt.**

---

## Phần I. Quy ước chính tả Hán ngữ Pinyin (`pinyin`)

### 1. Biến điệu `不` và `一` (CÓ ghi trong `pinyin`)
Áp dụng nhất quán bằng thuật toán trong `scripts/pinyin_gen.py`:

- **Chữ `不` (nguyên thanh 4 `bù`)**:
  - Đứng trước âm tiết **thanh 4** → đổi thành **`bú`** (ví dụ: `不要 bú yào`, `不是 bú shì`, `不錯 bú cuò`, `不用 bú yòng`, `不會 bú huì`, `我不去 wǒ bú qù`).
  - Đứng trước âm tiết **thanh 1, 2, 3** hoặc đứng riêng/cuối vế → giữ **`bù`** (ví dụ: `不高 bù gāo`, `不行 bù xíng`, `不好 bù hǎo`, `不 bù`).
  - Ngoại lệ thanh nhẹ cố định: `對不起 duì bu qǐ`.

- **Chữ `一` (nguyên thanh 1 `yī`)**:
  - Đứng trước âm tiết **thanh 4** → đổi thành **`yí`** (ví dụ: `一個 yí gè`, `一下 yí xià`, `一樣 yí yàng`, `一輛 yí liàng`, `一定 yí dìng`).
  - Đứng trước âm tiết **thanh 1, 2, 3** → đổi thành **`yì`** (ví dụ: `一杯 yì bēi`, `一班 yì bān`, `一年 yì nián`, `一直 yì zhí`, `一點 yì diǎn`, `一起 yì qǐ`).
  - **GIỮ NGUYÊN `yī`** trong các trường hợp số thứ tự, ngày tháng, thứ trong tuần, số đếm, số điện thoại/mã số, đứng riêng hoặc cuối vế:
    - Số thứ tự / cố định: `第一 dì yī`, `統一發票 tǒng yī fā piào`, `初一 chū yī`
    - Ngày tháng / thứ: `一月 yī yuè`, `一號 yī hào`, `星期一 xīng qí yī`, `禮拜一 lǐ bài yī`, `週一 zhōu yī`
    - Đếm số / đứng riêng: `一 yī`, `一、二、三 yī, èr, sān`, `一一九 yī yī jiǔ`

### 2. Biến điệu thanh 3 (KHÔNG ghi trong `pinyin`)
- Theo chuẩn chính tả Hán ngữ Pinyin, **KHÔNG** đổi dấu thanh 3 trong trường `pinyin` (ví dụ: `你好` viết `Nǐ hǎo`, `可以` viết `Kě yǐ`, `很冷` viết `Hěn lěng`).
- Khi hai âm tiết thanh 3 đứng liền nhau, hệ thống tự động gắn cảnh báo vào `viReadWarn`: `"biến điệu thanh 3 (hai thanh 3 liền nhau: chữ trước đọc gần thanh 2)"`.

### 3. Quy ước thanh nhẹ (khinh thanh — tone 5)
- **Trợ từ ngữ pháp & hậu tố**: `的 de`, `得 de` (bổ ngữ), `地 de`, `了 le` (trừ `了解 liǎo jiě`, `不得了 bù dé liǎo`), `嗎 ma`, `呢 ne`, `吧 ba`, `啊 a`, `過 guo`, `著 zhe`, `們 men`, hậu tố danh từ `子 zi` (`房子 fáng zi`, `鼻子 bí zi`, `肚子 dù zi`, `杯子 bēi zi`, `鞋子 xié zi`).
- **Từ song âm tiết phổ biến đọc thanh nhẹ ở âm sau**: `謝謝 xiè xie`, `便宜 pián yi`, `東西 dōng xi`, `朋友 péng you`, `意思 yì si`, `不好意思 bù hǎo yì si`, `麻煩 má fan`, `什麼 shén me`, `怎麼 zěn me`, `客氣 kè qi`, `喜歡 xǐ huan`, `地方 dì fang`, `衣服 yī fu`, `時候 shí hou`, `認識 rèn shi`, `告訴 gào su`, `清楚 qīng chu`, `舒服 shū fu`, `休息 xiū xi`, `先生 xiān sheng`, `小姐 xiǎo jie`, `漂亮 piào liang`, `關係 guān xi`.
- **Cách đọc chuẩn Đài Loan giữ nguyên trong từ điển ngoại lệ**: `垃圾 lè sè` (không đọc `lājī`), `頭髮 tóu fà` (âm `fà` thanh 4), `銀行 yín háng`, `星期 xīng qí`, `知道 zhī dào` (người Đài đọc rõ thanh 4 `dào`).

---

## Phần II. Bảng quy tắc phiên âm bồi kiểu Việt (`viRead`)

### 1. Quy ước định dạng
- Tách từng âm tiết bằng **khoảng trắng**, mỗi chữ Hán tương ứng đúng **1 âm tiết**, viết **chữ thường**.
- Giữ nguyên placeholder chỗ trống (ví dụ `{body_part}`) và số/ký hiệu thực tế (ví dụ `119`, `1955`, `atm`, `line`).
- Ký hiệu dấu nháy đơn **`'`** sau phụ âm đầu (`ch'`, `tr'`, `ts'`) báo hiệu **bật hơi mạnh** (đặt tay trước miệng thấy luồng hơi bật ra).

### 2. Bảng ánh xạ thanh điệu (cố định trên toàn bộ dữ liệu)

| Thanh Pinyin | Mô tả giọng đọc | Ánh xạ dấu tiếng Việt | Ví dụ |
|---|---|---|---|
| **Thanh 1** (`ā`) | Cao, đều, kéo ngang | **Thanh ngang** (không dấu) | `kāi` → `khai`, `tiān` → `thiên` |
| **Thanh 2** (`á`) | Đi lên từ trung lên cao | **Dấu sắc** (`á`) | `lái` → `lái`, `máng` → `máng` |
| **Thanh 3** (`ǎ`) | Trầm xuống rồi hơi nhấc lên | **Dấu hỏi** (`ả`) | `nǐ` → `nỉ`, `hǎo` → `hảo`, `wǒ` → `ủa` |
| **Thanh 4** (`à`) | Giáng dứt khoát từ cao xuống thấp | **Dấu huyền** (`à`) | `tòng` → `thùng`, `xiè` → `xiề`, `qù` → `ch'uỳ` |
| **Thanh nhẹ** (`a`) | Ngắn, nhẹ, không nhấn | **Thanh ngang** (không dấu, đọc lướt) | `xie` → `xiê`, `de` → `tơ`, `ma` → `ma` |

> *Lý do chọn **dấu huyền** cho thanh 4 (thay vì dấu nặng)*: dễ đọc liền mạch, không bị ngắt thanh hầu gắt như dấu nặng tiếng Việt; nhất quán với ví dụ chuẩn `tòng → thùng` trong đặc tả.

### 3. Bảng ánh xạ phụ âm đầu (21 phụ âm + âm đầu `y`/`w`)

| Pinyin | `viRead` | Cách đọc & cảnh báo (`viReadWarn`) |
|---|---|---|
| `b` | `p` | Không bật hơi (nhẹ hơn "p" bật hơi, gần giữa "b" và "p") |
| `p` | `ph` | Bật hơi mạnh |
| `m` | `m` | Như "m" tiếng Việt |
| `f` | `ph` | Môi dưới chạm răng trên, đọc nhẹ |
| `d` | `t` | Không bật hơi (như "t" tiếng Việt) |
| `t` | `th` | Bật hơi mạnh (như "th" tiếng Việt) |
| `n` | `n` | Như "n" tiếng Việt |
| `l` | `l` | Như "l" tiếng Việt |
| `g` | `c` (`k` trước `e/ê/i`) | Không bật hơi (như "c/k" tiếng Việt) |
| `k` | `kh` | Bật hơi mạnh (như "kh" tiếng Việt) |
| `h` | `h` | Như "h" tiếng Việt |
| `j` | `ch` | **Âm khó (`j/q/x`)**: mặt lưỡi phẳng, không bật hơi |
| `q` | `ch'` | **Âm khó (`j/q/x`)**: như `j` nhưng **bật hơi mạnh** |
| `x` | `x` | **Âm khó (`j/q/x`)**: mặt lưỡi phẳng, êm |
| `zh` | `tr` | **Âm khó (`zh/ch/sh`)**: uốn lưỡi nhẹ (giọng Đài thường nhẹ), không bật hơi |
| `ch` | `tr'` | **Âm khó (`zh/ch/sh`)**: uốn lưỡi nhẹ + **bật hơi mạnh** |
| `sh` | `s` | **Âm khó (`zh/ch/sh`)**: uốn lưỡi nhẹ (gần "s" nặng) |
| `r` | `r` | **Âm khó (`r`)**: đọc nhẹ, không rung lưỡi mạnh |
| `z` | `ts` | **Âm khó (`z/c`)**: đầu lưỡi chạm răng, không bật hơi (phân biệt với `j→ch`) |
| `c` | `ts'` | **Âm khó (`z/c`)**: đầu lưỡi chạm răng + **bật hơi mạnh** |
| `s` | `s` | Đầu lưỡi chạm răng, nhẹ |
| `y`, `w` | *(âm đầu rỗng)* | Chuyển sang vần tương ứng (`yī→i`, `wǒ→ủa`, `yuàn→uyền`) |

### 4. Bảng ánh xạ vần (Finals)

| Nhóm | Pinyin | `viRead` | Ví dụ |
|---|---|---|---|
| Vần đơn | `a` | `a` | `mā` → `ma`, `bà` → `pà` |
| | `o` (sau `b/p/m/f`) / khác | `ua` / `ô` | `bō` → `pua`, `wǒ` → `ủa` |
| | `e` | `ơ` | `chē` → `tr'ơ`, `hē` → `hơ`, `zhè` → `trờ` |
| | `i` (sau `zh/ch/sh/r/z/c/s`) | `ư` | `shǐ` → `sử`, `shì` → `sừ`, `sì` → `sừ` |
| | `i` (các âm đầu khác) | `i` | `nǐ` → `nỉ`, `jì` → `chì`, `yī` → `i` |
| | `u` (không phải sau `j/q/x/y`) | `u` | `bù` → `pù`, `zhù` → `trù`, `wǔ` → `ủ` |
| | `ü` (và `u` sau `j/q/x/y`) | `uy` | `qù` → `ch'uỳ`, `nǚ` → `nuỷ`, `yǔ` → `uỷ` |
| | `er` | `ơ` *(kèm warn)* | `èr` → `ờ` |
| Nhóm `a/e/o` | `ai` | `ai` | `kāi` → `khai`, `zài` → `tsài` |
| | `ei` | `ây` | `bēi` → `pây`, `méi` → `mấy`, `gěi` → `cẩy` |
| | `ao` | `ao` | `hǎo` → `hảo`, `jiào` → `chiào` |
| | `ou` | `âu` | `zǒu` → `tsẩu`, `tóu` → `thấu`, `dōu` → `tâu` |
| | `an` | `an` | `kàn` → `khàn`, `sān` → `san` |
| | `en` | `ân` | `hěn` → `hẩn`, `wèn` → `uần`, `rén` → `rấn` |
| | `ang` | `ang` | `bāng` → `pang`, `fáng` → `pháng` |
| | `eng` | `âng` | `lěng` → `lẩng`, `chéng` → `tr'ấng` |
| | `ong` | `ung` | `tòng` → `thùng`, `cóng` → `ts'úng`, `dǒng` → `tủng` |
| Nhóm `i` | `ia` | `ia` | `jiā` → `chia`, `xià` → `xià` |
| | `ie` | `iê` | `xiè` → `xiề`, `jiě` → `chiể`, `bié` → `piế` |
| | `iao` | `iao` | `piào` → `phiào`, `yào` → `iào` |
| | `iu` (`iou`) | `iêu` (`yǒu`→`iẩu`) | `jiù` → `chiều`, `liù` → `liều`, `yǒu` → `iẩu` |
| | `ian` | `iên` | `tiān` → `thiên`, `diǎn` → `tiển`, `qián` → `ch'iến` |
| | `in` | `in` | `jīn` → `chin`, `xīn` → `xin` |
| | `iang` | `iang` | `xiǎng` → `xiảng`, `liǎng` → `liảng` |
| | `ing` | `inh` | `qǐng` → `ch'ỉnh`, `tīng` → `thinh`, `bìng` → `pình` |
| | `iong` | `iung` | `xióng` → `xiúng`, `yòng` → `iùng` |
| Nhóm `u` | `ua` / `uo` | `ua` | `zuó` → `tsúa`, `duō` → `tua`, `shuō` → `sua` |
| | `uai` | `oai` | `kuài` → `khoài`, `huài` → `hoài` |
| | `ui` (`uei`) | `uây` | `duì` → `tuầy`, `shuǐ` → `suẩy`, `huì` → `huầy` |
| | `uan` | `oan` | `guān` → `coan`, `huàn` → `hoàn`, `wǎn` → `oản` |
| | `un` (`uen`) | `uân` | `zhǔn` → `truẩn`, `lún` → `luấn`, `chūn` → `tr'uân` |
| | `uang` | `oang` | `huáng` → `hoáng`, `chuáng` → `tr'oáng` |
| Nhóm `ü` | `üe` | `uyê` | `yuè` → `uyề`, `xué` → `xuyế`, `jué` → `chuyế` |
| | `üan` | `uyên` | `yuàn` → `uyền`, `quán` → `ch'uyến`, `yuǎn` → `uyển` |
| | `ün` | `uyn` | `yùn` → `uỳn`, `qún` → `ch'uýn` |

### 5. Danh sách cảnh báo tự động (`viReadWarn`)
1. `zh/ch/sh (uốn lưỡi nhẹ)`
2. `r (đọc nhẹ, không rung lưỡi)`
3. `j/q/x (mặt lưỡi phẳng, q bật hơi)`
4. `z/c (đầu lưỡi chạm răng, c bật hơi)`
5. `ü (tròn môi như 'uy')`
6. `er (cuốn lưỡi cuối âm)`
7. `biến điệu thanh 3 (hai thanh 3 liền nhau: chữ trước đọc gần thanh 2)`

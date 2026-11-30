# Ghi công nguồn dữ liệu (ATTRIBUTION)

> Tệp này (cùng `data/credits.json`) được sinh tự động bởi `scripts/generate_attribution.py` vào ngày **2026-11-30** từ `data/tatoeba_phase_a.json`.
> Chi tiết kiểm tra điều khoản giấy phép xem tại [`docs/sources.md`](docs/sources.md).

## 1. Nguồn dữ liệu mở đã sử dụng

### Tatoeba (`vie–cmn`, chỉ văn bản — không dùng audio)
- **Trang chính thức**: https://tatoeba.org/en/downloads
- **Giấy phép**: Creative Commons Attribution 2.0 France (**CC BY 2.0 FR**, https://creativecommons.org/licenses/by/2.0/fr/) và một phần **CC0 1.0**.
- **Số câu sử dụng / tham chiếu từ Tatoeba**: **24**
- **Tệp ghi công cho app**: `data/credits.json`

### Nguồn KHÔNG nhúng vào `phrases.json` (ShareAlike)
- **CC-CEDICT** (CC BY-SA 4.0) và **Wikivoyage** (CC BY-SA 4.0): chỉ tra cứu nội bộ, không nhúng vào dữ liệu phát hành.

## 2. Công cụ mã nguồn mở

- **OpenCC** (`opencc-python-reimplemented`, cấu hình `s2twp`): Apache License 2.0 — https://github.com/BYVoid/OpenCC
- **pypinyin**: MIT License — https://github.com/mozillazg/python-pinyin

## 3. Danh sách ghi công chi tiết từng câu Tatoeba

| Phrase ID | Loại nguồn | Tatoeba `vie` ID | Tatoeba `cmn` ID | Tác giả (`vie`; `cmn`) | Giấy phép | Phái sinh (`derivedFrom`) |
|---|---|---|---|---|---|---|
| `emg-001-001` | `tatoeba` | [9808227](https://tatoeba.org/en/sentences/show/9808227) | [333843](https://tatoeba.org/en/sentences/show/333843) | vie:dotheduyet1999; cmn:fucongcong | CC BY 2.0 FR | tatoeba:vie=9808227,cmn=333843 \| original_zh=叫救護車。 \| original_vi=Gọi xe cứu thương đi. |
| `emg-004-001` | `tatoeba` | [9917692](https://tatoeba.org/en/sentences/show/9917692) | [487711](https://tatoeba.org/en/sentences/show/487711) | vie:dotheduyet1999; cmn:fucongcong | CC BY 2.0 FR | tatoeba:vie=9917692,cmn=487711 \| original_zh=我的表被偷了。 \| original_vi=Đồng hồ của tôi bị trộm mất rồi. |
| `med-001-001` | `tatoeba` | [13841695](https://tatoeba.org/en/sentences/show/13841695) | [861132](https://tatoeba.org/en/sentences/show/861132) | vie:vexvine; cmn:Martha | CC BY 2.0 FR | tatoeba:vie=13841695,cmn=861132 \| original_zh=這附近有醫院嗎？ \| original_vi=Gần đây có bệnh viện không? |
| `med-001-002` | `tatoeba` | [13841671](https://tatoeba.org/en/sentences/show/13841671) | [5842654](https://tatoeba.org/en/sentences/show/5842654) | vie:vexvine; cmn:verdastelo9604 | CC BY 2.0 FR | tatoeba:vie=13841671,cmn=5842654 \| original_zh=我得去醫院。 \| original_vi=Tôi phải đi bệnh viện. |
| `med-003-001` | `tatoeba` | [3216478](https://tatoeba.org/en/sentences/show/3216478) | [343677](https://tatoeba.org/en/sentences/show/343677) | vie:trieuho; cmn:fucongcong | CC BY 2.0 FR | tatoeba:vie=3216478,cmn=343677 \| original_zh=我的鼻子沒辦法呼吸了。 \| original_vi=Tôi không thể thở bằng mũi. |
| `med-003-002` | `tatoeba` | [3526260](https://tatoeba.org/en/sentences/show/3526260) | [3526259](https://tatoeba.org/en/sentences/show/3526259) | vie:trieuho; cmn:trieuho | CC BY 2.0 FR | tatoeba:vie=3526260,cmn=3526259 \| original_zh=我太陽穴處疼極了。 \| original_vi=Tôi nhức thái dương quá. |
| `med-011-001` | `tatoeba` | [8991984](https://tatoeba.org/en/sentences/show/8991984) | [889606](https://tatoeba.org/en/sentences/show/889606) | vie:dotheduyet1999; cmn:Martha | CC BY 2.0 FR | tatoeba:vie=8991984,cmn=889606 \| original_zh=我最近一直睡眠不足。 \| original_vi=Dạo này tôi bị mất ngủ. |
| `hou-001-001` | `tatoeba` | [593009](https://tatoeba.org/en/sentences/show/593009) | [332881](https://tatoeba.org/en/sentences/show/332881) | vie:autuno; cmn:fucongcong | CC BY 2.0 FR | - |
| `hou-001-002` | `tatoeba` | [13841720](https://tatoeba.org/en/sentences/show/13841720) | [1944852](https://tatoeba.org/en/sentences/show/1944852) | vie:vexvine; cmn:bigfatpanda | CC BY 2.0 FR | - |
| `fod-001-001` | `tatoeba` | [510433](https://tatoeba.org/en/sentences/show/510433) | [334646](https://tatoeba.org/en/sentences/show/334646) | vie:autuno; cmn:fucongcong | CC BY 2.0 FR | - |
| `shp-001-001` | `tatoeba` | [9041129](https://tatoeba.org/en/sentences/show/9041129) | [4761402](https://tatoeba.org/en/sentences/show/4761402) | vie:Kenbi93; cmn:billt_estates | CC BY 2.0 FR | - |
| `shp-004-001` | `tatoeba` | [3537789](https://tatoeba.org/en/sentences/show/3537789) | [3537655](https://tatoeba.org/en/sentences/show/3537655) | vie:trieuho; cmn:trieuho | CC BY 2.0 FR | - |
| `edu-005-001` | `tatoeba` | [13841722](https://tatoeba.org/en/sentences/show/13841722) | [769640](https://tatoeba.org/en/sentences/show/769640) | vie:vexvine; cmn:Martha | CC BY 2.0 FR | - |
| `soc-001-001` | `tatoeba` | [5901](https://tatoeba.org/en/sentences/show/5901) | [75](https://tatoeba.org/en/sentences/show/75) | vie:khoaharp; cmn:fucongcong | CC BY 2.0 FR | - |
| `soc-002-001` | `tatoeba` | [3537801](https://tatoeba.org/en/sentences/show/3537801) | [3537632](https://tatoeba.org/en/sentences/show/3537632) | vie:trieuho; cmn:trieuho | CC BY 2.0 FR | - |
| `soc-002-002` | `tatoeba` | [3710653](https://tatoeba.org/en/sentences/show/3710653) | [3710652](https://tatoeba.org/en/sentences/show/3710652) | vie:trieuho; cmn:trieuho | CC BY 2.0 FR | - |
| `soc-003-001` | `tatoeba` | [5664](https://tatoeba.org/en/sentences/show/5664) | [4](https://tatoeba.org/en/sentences/show/4) | vie:TRANG; cmn:Martha | CC BY 2.0 FR | - |
| `soc-003-002` | `tatoeba` | [4936058](https://tatoeba.org/en/sentences/show/4936058) | [4933767](https://tatoeba.org/en/sentences/show/4933767) | vie:trieuho; cmn:egg0073 | CC BY 2.0 FR | - |
| `soc-004-001` | `tatoeba` | [510221](https://tatoeba.org/en/sentences/show/510221) | [397152](https://tatoeba.org/en/sentences/show/397152) | vie:autuno; cmn:fucongcong | CC BY 2.0 FR | - |
| `soc-004-002` | `tatoeba` | [658053](https://tatoeba.org/en/sentences/show/658053) | [916648](https://tatoeba.org/en/sentences/show/916648) | vie:Alta; cmn:Martha | CC BY 2.0 FR | - |
| `soc-005-001` | `tatoeba` | [5821](https://tatoeba.org/en/sentences/show/5821) | [73](https://tatoeba.org/en/sentences/show/73) | vie:khoaharp; cmn:nickyeow | CC BY 2.0 FR | - |
| `bty-001-001` | `tatoeba` | [9809952](https://tatoeba.org/en/sentences/show/9809952) | [1066752](https://tatoeba.org/en/sentences/show/1066752) | vie:dotheduyet1999; cmn:sysko | CC BY 2.0 FR | - |
| `trv-005-001` | `tatoeba` | [3344511](https://tatoeba.org/en/sentences/show/3344511) | [343752](https://tatoeba.org/en/sentences/show/343752) | vie:ngbaanh; cmn:fucongcong | CC BY 2.0 FR | - |
| `trv-005-002` | `tatoeba` | [13853119](https://tatoeba.org/en/sentences/show/13853119) | [8969845](https://tatoeba.org/en/sentences/show/8969845) | vie:vexvine; cmn:WilsonWong | CC BY 2.0 FR | - |

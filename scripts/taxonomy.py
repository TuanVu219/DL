"""Canonical 12-category / 99-subcategory taxonomy for Alo Dai."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SubCategory:
    code: str          # e.g. "1.1"
    index: int         # e.g. 1 -> formatted as 001 in phrase ID
    slug: str          # e.g. "goi-119-110"
    name_vi: str
    target_count: int
    default_urgency: str = "normal"      # "emergency" | "high" | "normal"
    default_disclaimer: str | None = None  # "medical" | "legal" | "labor" | None


@dataclass(frozen=True)
class Category:
    index: int
    prefix: str        # 3-letter ID prefix e.g. "emg", "med"
    slug: str          # e.g. "khan-cap", "kham-benh"
    name_vi: str
    target_count: int
    subs: tuple[SubCategory, ...]


TAXONOMY: tuple[Category, ...] = (
    Category(
        index=1,
        prefix="emg",
        slug="khan-cap",
        name_vi="Khẩn cấp",
        target_count=130,
        subs=(
            SubCategory("1.1", 1, "goi-119-110", "Gọi cấp cứu 119 / báo cảnh sát 110", 20, "emergency", None),
            SubCategory("1.2", 2, "tai-nan-bi-thuong", "Tai nạn giao thông, bị thương", 15, "emergency", "medical"),
            SubCategory("1.3", 3, "bi-lac-het-pin", "Bị lạc, không biết đường về, hết pin điện thoại", 12, "high", None),
            SubCategory("1.4", 4, "mat-giay-to-do", "Mất hộ chiếu/ARC/ví/điện thoại", 15, "high", "legal"),
            SubCategory("1.5", 5, "bi-quay-roi-xam-hai", "Bị quấy rối, bị theo dõi, bị xâm hại", 15, "emergency", "legal"),
            SubCategory("1.6", 6, "ep-lam-viec-giu-giay-to-1955", "Bị ép làm việc trái luật, giữ giấy tờ, không trả lương, bạo hành (1955)", 20, "emergency", "labor"),
            SubCategory("1.7", 7, "hoa-hoan-dong-dat-bao", "Hỏa hoạn, động đất, bão, mất điện", 12, "emergency", None),
            SubCategory("1.8", 8, "tru-an-van-phong-vn", "Cần nơi trú ẩn, liên lạc Văn phòng KT-VH Việt Nam tại Đài Bắc", 11, "high", "legal"),
        ),
    ),
    Category(
        index=2,
        prefix="med",
        slug="kham-benh",
        name_vi="Đi khám bệnh",
        target_count=190,
        subs=(
            SubCategory("2.1", 1, "dang-ky-kham-bhyt", "Đăng ký khám, thẻ BHYT, hỏi phí", 15, "normal", "medical"),
            SubCategory("2.2", 2, "chuyen-khoa", "Hỏi khoa nào, chuyên khoa", 12, "normal", "medical"),
            SubCategory("2.3", 3, "trieu-chung-bo-phan", "Mô tả triệu chứng theo bộ phận cơ thể", 35, "normal", "medical"),
            SubCategory("2.4", 4, "sot-ho-cam-di-ung", "Sốt, ho, cảm cúm, tiêu chảy, nôn, dị ứng", 20, "normal", "medical"),
            SubCategory("2.5", 5, "thoi-gian-muc-do-benh-nen", "Thời gian bị bệnh, mức độ đau, bệnh nền, thuốc đang dùng", 15, "normal", "medical"),
            SubCategory("2.6", 6, "phu-nu-thai-san", "Phụ nữ: kinh nguyệt, mang thai, khám thai, tránh thai", 20, "normal", "medical"),
            SubCategory("2.7", 7, "di-ung-thuoc-thuc-an", "Dị ứng thuốc/thức ăn", 10, "high", "medical"),
            SubCategory("2.8", 8, "hoi-bac-si", "Hỏi bác sĩ: xét nghiệm, mức độ, bao lâu khỏi, kiêng gì", 15, "normal", "medical"),
            SubCategory("2.9", 9, "nhan-thuoc-hieu-thuoc", "Nhận thuốc, cách uống, tác dụng phụ, hiệu thuốc", 20, "normal", "medical"),
            SubCategory("2.10", 10, "giay-kham-nhap-vien-thanh-toan", "Xin giấy chứng nhận khám bệnh/nghỉ, nhập viện, thanh toán", 12, "normal", "medical"),
            SubCategory("2.11", 11, "suc-khoe-tinh-than", "Sức khỏe tinh thần: stress, mất ngủ, cô đơn", 16, "normal", "medical"),
        ),
    ),
    Category(
        index=3,
        prefix="hou",
        slug="nha-o",
        name_vi="Nhà ở",
        target_count=110,
        subs=(
            SubCategory("3.1", 1, "tim-nha-xem-nha", "Tìm nhà, xem nhà, hỏi tiện ích", 15),
            SubCategory("3.2", 2, "gia-thue-coc-dien-nuoc", "Giá thuê, tiền cọc, phí quản lý, điện nước/net", 15),
            SubCategory("3.3", 3, "hop-dong-thue-tra-nha", "Hợp đồng thuê, thời hạn, ở ghép, trả nhà, trả cọc", 15, "normal", "legal"),
            SubCategory("3.4", 4, "bao-hu-hong", "Báo hư hỏng: điện, nước, máy lạnh, wifi, khóa, máy giặt", 25),
            SubCategory("3.5", 5, "quen-chia-khoa", "Quên chìa khóa, bị khóa ngoài", 8, "high"),
            SubCategory("3.6", 6, "hang-xom-rac-phan-loai", "Hàng xóm ồn, rác, phân loại rác, giờ thu rác", 12),
            SubCategory("3.7", 7, "goi-hang-quan-ly-thang-may", "Nhận gói hàng, bảo vệ/quản lý tòa nhà, thang máy", 10),
            SubCategory("3.8", 8, "chuyen-nha", "Chuyển nhà", 10),
        ),
    ),
    Category(
        index=4,
        prefix="wrk",
        slug="cong-viec",
        name_vi="Công việc",
        target_count=150,
        subs=(
            SubCategory("4.1", 1, "nhan-viec-phong-van", "Nhận việc, phỏng vấn, tự giới thiệu, hỏi lương, giờ làm", 15, "normal", "labor"),
            SubCategory("4.2", 2, "hop-dong-noi-quy", "Hợp đồng lao động, hiểu nội quy", 10, "normal", "labor"),
            SubCategory("4.3", 3, "xin-nghi-phep-nghi-om", "Xin nghỉ phép, nghỉ ốm, nghỉ việc riêng", 15, "normal", "labor"),
            SubCategory("4.4", 4, "bang-luong-khau-tru-ung-luong", "Hỏi bảng lương, khấu trừ, ứng lương, chuyển lương", 20, "normal", "labor"),
            SubCategory("4.5", 5, "tang-ca-doi-ca", "Tăng ca, đổi ca, ngày nghỉ, tiền làm thêm", 15, "normal", "labor"),
            SubCategory("4.6", 6, "tu-choi-viec-khac-hop-dong", "Từ chối việc quá sức, báo công việc khác hợp đồng", 15, "high", "labor"),
            SubCategory("4.7", 7, "tai-nan-lao-dong-bao-ho", "Tai nạn lao động, bảo hộ, bảo hiểm lao động", 15, "high", "labor"),
            SubCategory("4.8", 8, "giao-tiep-quan-ly-dong-nghiep", "Giao tiếp với quản lý, đồng nghiệp, nhờ giải thích lại", 20, "normal", "labor"),
            SubCategory("4.9", 9, "doi-chu-chuyen-viec-1955", "Đổi chủ, chuyển việc, hỏi quyền lợi (1955)", 10, "high", "labor"),
            SubCategory("4.10", 10, "nha-may-cong-truong-ho-ly", "Nhà máy, công trường, hộ lý chăm sóc người già", 15, "normal", "labor"),
        ),
    ),
    Category(
        index=5,
        prefix="trn",
        slug="giao-thong",
        name_vi="Giao thông",
        target_count=110,
        subs=(
            SubCategory("5.1", 1, "mrt-easycard", "MRT: mua vé, nạp EasyCard, đổi tuyến, tìm lối ra", 15),
            SubCategory("5.2", 2, "xe-buyt", "Xe buýt: hỏi tuyến, trạm, báo xuống", 15),
            SubCategory("5.3", 3, "youbike-xe-may", "YouBike, xe đạp, xe máy", 10),
            SubCategory("5.4", 4, "tau-tra-hsr", "Tàu TRA và HSR: mua vé, giờ, chỗ ngồi, đổi/hoàn vé", 20),
            SubCategory("5.5", 5, "taxi-uber", "Taxi, Uber, gọi xe", 12),
            SubCategory("5.6", 6, "hoi-duong", "Hỏi đường", 15),
            SubCategory("5.7", 7, "di-nham-quen-do", "Đi nhầm xe, bỏ quên đồ, hỏi trạm tiếp", 13),
            SubCategory("5.8", 8, "san-bay-nhap-canh", "Sân bay, nhập cảnh, hải quan", 10),
        ),
    ),
    Category(
        index=6,
        prefix="fod",
        slug="an-uong",
        name_vi="Ăn uống",
        target_count=120,
        subs=(
            SubCategory("6.1", 1, "goi-mon-menu", "Gọi món, hỏi menu, số người", 20),
            SubCategory("6.2", 2, "yeu-cau-duong-da-cay", "Yêu cầu: không cay, ít đường/đá, trà sữa", 20),
            SubCategory("6.3", 3, "an-chay-di-ung-ton-giao", "Ăn chay, không ăn thịt heo/bò, dị ứng, đạo", 15),
            SubCategory("6.4", 4, "nguyen-lieu-dac-san", "Hỏi nguyên liệu, món đặc sản", 12),
            SubCategory("6.5", 5, "tinh-tien-mang-ve", "Tính tiền, mang về, gói lại, chia hóa đơn", 12),
            SubCategory("6.6", 6, "giao-do-an", "Giao đồ ăn (Uber Eats/Foodpanda)", 10),
            SubCategory("6.7", 7, "phan-nan-mon-an", "Phàn nàn: món sai, thiếu, nguội, chờ lâu", 13),
            SubCategory("6.8", 8, "nau-an-cho-nguyen-lieu-viet", "Nấu ăn tại nhà, nguyên liệu Việt, chợ truyền thống", 18),
        ),
    ),
    Category(
        index=7,
        prefix="shp",
        slug="mua-sam",
        name_vi="Mua sắm",
        target_count=120,
        subs=(
            SubCategory("7.1", 1, "sieu-thi-hoi-gia", "Siêu thị, tìm hàng, hỏi giá", 15),
            SubCategory("7.2", 2, "cua-hang-tien-loi", "Cửa hàng tiện lợi: hâm nóng, túi, hóa đơn/載具, in, nạp tiền, gửi hàng", 25),
            SubCategory("7.3", 3, "cho-dem-mac-ca", "Chợ đêm, chợ truyền thống, mặc cả", 18),
            SubCategory("7.4", 4, "quan-ao-doi-tra", "Quần áo, cỡ, thử đồ, đổi trả", 15),
            SubCategory("7.5", 5, "dien-thoai-sim-data", "Điện thoại, SIM, nạp data, sửa máy", 20),
            SubCategory("7.6", 6, "do-dien-bao-hanh", "Mua đồ điện, hỏi bảo hành", 10),
            SubCategory("7.7", 7, "hoan-thue-hoa-don", "Hoàn thuế (退稅), hóa đơn", 17),
        ),
    ),
    Category(
        index=8,
        prefix="doc",
        slug="giay-to-ngan-hang",
        name_vi="Ngân hàng, bưu điện, giấy tờ",
        target_count=130,
        subs=(
            SubCategory("8.1", 1, "mo-tai-khoan-atm", "Mở tài khoản, thẻ ATM", 15),
            SubCategory("8.2", 2, "chuyen-tien-ve-vn", "Chuyển tiền về Việt Nam, phí, tỷ giá", 20),
            SubCategory("8.3", 3, "atm-rut-tien-nuot-the", "ATM: rút tiền, quên mã, nuốt thẻ", 12),
            SubCategory("8.4", 4, "gia-han-arc-so-di-tru", "Gia hạn ARC (居留證), Sở Di trú, đổi giấy tờ", 25, "normal", "legal"),
            SubCategory("8.5", 5, "bao-hiem-y-te-the", "Bảo hiểm y tế (健保), đóng phí, thẻ", 15, "normal", "legal"),
            SubCategory("8.6", 6, "buu-dien-gui-hang", "Bưu điện: gửi thư, bưu kiện về Việt Nam, nhận hàng", 18),
            SubCategory("8.7", 7, "dang-ky-dien-thoai-hoa-don", "Đăng ký điện thoại/đóng hóa đơn điện nước/gas", 13),
            SubCategory("8.8", 8, "ho-tich-uy-quyen-cong-chung", "Văn phòng hộ tịch, ủy quyền, công chứng", 12, "normal", "legal"),
        ),
    ),
    Category(
        index=9,
        prefix="edu",
        slug="truong-hoc",
        name_vi="Trường học và con cái",
        target_count=70,
        subs=(
            SubCategory("9.1", 1, "dang-ky-hoc-cho-con", "Đăng ký học cho con, hồ sơ", 12),
            SubCategory("9.2", 2, "giao-vien-hop-phu-huynh", "Nói chuyện với giáo viên, họp phụ huynh", 15),
            SubCategory("9.3", 3, "xin-nghi-con-om-don-con", "Xin nghỉ cho con, con bị ốm, đón con", 12),
            SubCategory("9.4", 4, "hoc-phi-bua-an-xe-dua-don", "Học phí, bữa ăn, xe đưa đón", 10),
            SubCategory("9.5", 5, "du-hoc-sinh", "Du học sinh: ký túc xá, đăng ký môn, giấy xác nhận, hỏi giáo sư", 21),
        ),
    ),
    Category(
        index=10,
        prefix="soc",
        slug="xa-giao",
        name_vi="Làm quen và xã giao",
        target_count=130,
        subs=(
            SubCategory("10.1", 1, "chao-hoi-gioi-thieu", "Chào hỏi theo giờ, tự giới thiệu, nghề nghiệp", 15),
            SubCategory("10.2", 2, "cam-on-xin-loi-nho-giup", "Cảm ơn, xin lỗi, nhờ giúp, xin phép", 20),
            SubCategory("10.3", 3, "cuu-nguy-giao-tiep", "Câu cứu nguy giao tiếp", 20),
            SubCategory("10.4", 4, "ket-ban-tu-choi-kheo", "Kết bạn, mời đi chơi, từ chối khéo", 15),
            SubCategory("10.5", 5, "van-hoa-dai-le-tet", "Văn hóa Đài: phép lịch sự, tặng quà, ăn cưới, lễ Tết", 20),
            SubCategory("10.6", 6, "goi-dien-nhan-line", "Gọi điện: nghe/gọi, để lại lời nhắn, nhắn Line", 20),
            SubCategory("10.7", 7, "gia-dinh-que-huong-cam-xuc", "Nói về gia đình, quê hương, cảm xúc", 20),
        ),
    ),
    Category(
        index=11,
        prefix="bty",
        slug="lam-dep",
        name_vi="Làm đẹp",
        target_count=50,
        subs=(
            SubCategory("11.1", 1, "tiem-toc", "Tiệm tóc: cắt, nhuộm, uốn, gội", 15),
            SubCategory("11.2", 2, "lam-mong-spa-massage", "Làm móng, spa, nối mi, massage", 15),
            SubCategory("11.3", 3, "my-pham-chong-nang", "Mua mỹ phẩm, dị ứng da, chống nắng", 10),
            SubCategory("11.4", 4, "phong-tap-boi-yoga", "Phòng tập, bơi, yoga", 10),
        ),
    ),
    Category(
        index=12,
        prefix="trv",
        slug="du-lich",
        name_vi="Du lịch và đi chơi",
        target_count=80,
        subs=(
            SubCategory("12.1", 1, "ve-tham-quan-gio-mo-cua", "Vé tham quan, giờ mở cửa, giá", 12),
            SubCategory("12.2", 2, "khach-san-homestay", "Khách sạn/homestay: check-in/out, đồ dùng, hỏng hóc", 18),
            SubCategory("12.3", 3, "chup-anh-diem-den", "Nhờ chụp ảnh, hỏi điểm đến", 10),
            SubCategory("12.4", 4, "mua-qua-gui-hanh-ly", "Mua quà, gửi hành lý", 10),
            SubCategory("12.5", 5, "thoi-tiet-suoi-nuoc-nong-nui", "Thời tiết, bão, suối nước nóng, núi", 10),
            SubCategory("12.6", 6, "le-hoi-cho-dem-su-kien", "Lễ hội, chợ đêm, sự kiện", 10),
            SubCategory("12.7", 7, "cong-dong-viet-tai-dai", "Hoạt động Việt kiều: chùa, chợ, nhà hàng Việt, nhà thờ", 10),
        ),
    ),
    Category(
        index=13,
        prefix="stu",
        slug="sinh-vien",
        name_vi="Sinh viên",
        target_count=28,
        subs=(
            SubCategory("7.1", 1, "thu-tuc-truong-hoc", "Thủ tục trường học: văn phòng SV quốc tế, thẻ SV, đăng ký/hủy môn, giấy xác nhận", 6),
            SubCategory("7.2", 2, "lop-hoc-giang-vien", "Lớp học & giảng viên: xin nghỉ, hỏi bài, gia hạn nộp bài, lịch thi, báo cáo nhóm", 6),
            SubCategory("7.3", 3, "thu-vien-tu-hoc", "Thư viện & tự học: mượn/trả/gia hạn sách, đặt phòng thảo luận, Wi-Fi, ổ cắm", 5),
            SubCategory("7.4", 4, "ky-tuc-xa-ban-cung-phong", "Ký túc xá & bạn cùng phòng: thẻ từ, giặt sấy, báo hỏng, trao đổi lịch sự", 6),
            SubCategory("7.5", 5, "doi-song-uu-dai-sv", "Đời sống & ưu đãi sinh viên: giảm giá thẻ SV, căng tin, câu lạc bộ, văn phòng phẩm", 5),
        ),
    ),
    Category(
        index=14,
        prefix="cvs",
        slug="cua-hang-tien-loi",
        name_vi="Cửa hàng tiện lợi",
        target_count=28,
        subs=(
            SubCategory("8.1", 1, "thu-ngan-thanh-toan", "Thu ngân & thanh toán: hâm nóng, mua túi, lưu 載具, hóa đơn 發票, tích điểm, thẻ/tiền mặt", 6),
            SubCategory("8.2", 2, "lay-gui-hang-online", "Lấy & gửi hàng online: 取貨, 3 số cuối SĐT (末三碼), kiểm giấy tờ, 取貨付款, gửi bưu kiện", 6),
            SubCategory("8.3", 3, "in-an-photo", "In ấn & photo: 列印, 影印, USB/PDF/mã in, khổ A4, in màu/đen trắng", 6),
            SubCategory("8.4", 4, "nap-the-hoa-don-dich-vu", "Nạp thẻ & dịch vụ: nạp 悠遊卡 (儲值), mua túi rác chuyên dụng Đài Bắc, đóng hóa đơn (繳費)", 5),
            SubCategory("8.5", 5, "do-an-nhanh-ca-phe", "Đồ ăn nhanh & cà phê: gọi cà phê/trà nóng/đá/ít đường, xin đũa/thìa/ống hút, chỗ ngồi", 5),
        ),
    ),
)

CATEGORY_BY_SLUG: dict[str, Category] = {c.slug: c for c in TAXONOMY}
SUB_BY_PAIR: dict[tuple[str, str], tuple[Category, SubCategory]] = {
    (c.slug, s.slug): (c, s) for c in TAXONOMY for s in c.subs
}

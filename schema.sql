-- =========================================================
-- CSDL Hệ thống Quản lý Nhà hàng & Khách sạn Paradis (SQLite)
-- Nhóm 4 - 261_71ISBC30203_0101
-- =========================================================
PRAGMA foreign_keys = ON;

CREATE TABLE NHANVIEN (
    MaNV         TEXT PRIMARY KEY,
    HoTen        TEXT NOT NULL,
    VaiTro       TEXT NOT NULL CHECK (VaiTro IN ('TiepTan','PhucVu','QuanLy','ThuQuy')),
    SDT          TEXT,
    TenDangNhap  TEXT NOT NULL UNIQUE,
    MatKhau      TEXT NOT NULL,             -- lưu dạng băm (hash)
    SoLanSai     INTEGER NOT NULL DEFAULT 0,
    TrangThai    TEXT NOT NULL DEFAULT 'Hoạt động' CHECK (TrangThai IN ('Hoạt động','Khóa'))
);

CREATE TABLE KHACHHANG (
    MaKH        INTEGER PRIMARY KEY AUTOINCREMENT,
    HoTen       TEXT NOT NULL,
    LoaiGiayTo  TEXT,                       -- CCCD / CMND / Hộ chiếu / Khác
    SoGiayTo    TEXT,
    SDT         TEXT NOT NULL,
    Email       TEXT,
    DiaChi      TEXT,
    QuocTich    TEXT DEFAULT 'Việt Nam'
);

CREATE TABLE LOAIPHONG (
    MaLoai   TEXT PRIMARY KEY,
    TenLoai  TEXT NOT NULL,
    Hang     TEXT NOT NULL CHECK (Hang IN ('Hạng sang','Bình dân')),
    SucChua  INTEGER NOT NULL CHECK (SucChua > 0),
    MoTa     TEXT
);

CREATE TABLE PHONG (
    MaPhong    TEXT PRIMARY KEY,           -- số phòng, vd 101
    MaLoai     TEXT NOT NULL REFERENCES LOAIPHONG(MaLoai),
    Tang       INTEGER NOT NULL,
    ViTri      TEXT,
    TienNghi   TEXT,
    GiaPhong   REAL NOT NULL CHECK (GiaPhong > 0),   -- giá biểu riêng / đêm
    TrangThai  TEXT NOT NULL DEFAULT 'Trống'
               CHECK (TrangThai IN ('Trống','Đang ở','Chờ kiểm tra','Bảo trì'))
);

CREATE TABLE PHIEUDATCHO (
    MaDC           INTEGER PRIMARY KEY AUTOINCREMENT,
    MaKH           INTEGER NOT NULL REFERENCES KHACHHANG(MaKH),
    MaNV           TEXT NOT NULL REFERENCES NHANVIEN(MaNV),
    NgayDat        TEXT NOT NULL,
    NgayDen        TEXT NOT NULL,
    NgayDi         TEXT NOT NULL,
    SoNguoi        INTEGER NOT NULL CHECK (SoNguoi > 0),
    Hang           TEXT NOT NULL,
    NguoiDatHo     TEXT,                   -- hướng dẫn viên du lịch đặt hộ (nếu có)
    YeuCauDacBiet  TEXT,
    TrangThai      TEXT NOT NULL DEFAULT 'Đã đặt'
                   CHECK (TrangThai IN ('Đã đặt','Đã nhận phòng','Đã hủy')),
    CHECK (NgayDi > NgayDen)
);

CREATE TABLE CT_DATCHO (
    MaDC     INTEGER NOT NULL REFERENCES PHIEUDATCHO(MaDC),
    MaPhong  TEXT NOT NULL REFERENCES PHONG(MaPhong),
    PRIMARY KEY (MaDC, MaPhong)
);

CREATE TABLE PHIEUDEN (
    MaPD           INTEGER PRIMARY KEY AUTOINCREMENT,
    MaKH           INTEGER NOT NULL REFERENCES KHACHHANG(MaKH),  -- người chịu trách nhiệm thanh toán
    MaDC           INTEGER REFERENCES PHIEUDATCHO(MaDC),         -- NULL nếu khách vãng lai
    MaNV           TEXT NOT NULL REFERENCES NHANVIEN(MaNV),
    NgayLap        TEXT NOT NULL,
    SoNguoi        INTEGER NOT NULL DEFAULT 1,
    LoaiGiayToGiu  TEXT NOT NULL,
    SoGiayToGiu    TEXT NOT NULL,
    DaTraGiayTo    INTEGER NOT NULL DEFAULT 0,
    TrangThai      TEXT NOT NULL DEFAULT 'Đang ở'
                   CHECK (TrangThai IN ('Đang ở','Chờ kiểm tra','Đã thanh toán'))
);

CREATE TABLE CT_PHIEUDEN (
    MaPD           INTEGER NOT NULL REFERENCES PHIEUDEN(MaPD),
    MaPhong        TEXT NOT NULL REFERENCES PHONG(MaPhong),
    NgayNhan       TEXT NOT NULL,
    NgayTraDuKien  TEXT NOT NULL,
    NgayTraThucTe  TEXT,
    DonGia         REAL NOT NULL,
    DaKiemTra      INTEGER NOT NULL DEFAULT 0,
    TinhTrang      TEXT,                  -- mô tả hư hao (nếu có)
    TienDenBu      REAL NOT NULL DEFAULT 0 CHECK (TienDenBu >= 0),
    MaNVKiemTra    TEXT REFERENCES NHANVIEN(MaNV),
    PRIMARY KEY (MaPD, MaPhong)
);

CREATE TABLE DICHVU (
    MaDV       TEXT PRIMARY KEY,
    TenDV      TEXT NOT NULL,
    DonViTinh  TEXT NOT NULL,
    DonGia     REAL NOT NULL CHECK (DonGia > 0)
);

CREATE TABLE BANGKEDV (
    MaBK     INTEGER PRIMARY KEY AUTOINCREMENT,   -- số thứ tự bảng kê
    MaPD     INTEGER NOT NULL UNIQUE REFERENCES PHIEUDEN(MaPD),
    MaKH     INTEGER NOT NULL REFERENCES KHACHHANG(MaKH),
    MaNV     TEXT NOT NULL REFERENCES NHANVIEN(MaNV),
    NgayLap  TEXT NOT NULL
);

CREATE TABLE CT_BANGKE (
    MaCTBK    INTEGER PRIMARY KEY AUTOINCREMENT,
    MaBK      INTEGER NOT NULL REFERENCES BANGKEDV(MaBK),
    MaDV      TEXT NOT NULL REFERENCES DICHVU(MaDV),
    ThoiDiem  TEXT NOT NULL,
    SoLuong   INTEGER NOT NULL CHECK (SoLuong > 0),
    DonGia    REAL NOT NULL,
    ThanhTien REAL NOT NULL
);

CREATE TABLE MONAN (
    MaMon           TEXT PRIMARY KEY,
    TenMon          TEXT NOT NULL,
    LoaiMon         TEXT,
    DonGiaThamKhao  REAL NOT NULL CHECK (DonGiaThamKhao > 0)
);

CREATE TABLE HOADONTIEC (
    MaHD            INTEGER PRIMARY KEY AUTOINCREMENT,   -- số thứ tự hóa đơn
    MaKH            INTEGER NOT NULL REFERENCES KHACHHANG(MaKH),
    MaNV            TEXT NOT NULL REFERENCES NHANVIEN(MaNV),
    NgayLap         TEXT NOT NULL,
    ThoiGianToChuc  TEXT NOT NULL,
    SoKhach         INTEGER NOT NULL CHECK (SoKhach > 0),
    YeuCauBaiTri    TEXT,                 -- thẩm mỹ, cách & thời gian bày trí
    TongTien        REAL NOT NULL DEFAULT 0,
    TrangThai       TEXT NOT NULL DEFAULT 'Chưa thanh toán'
                    CHECK (TrangThai IN ('Chưa thanh toán','Đã thanh toán')),
    DaGuiNhaHang    INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE CT_HOADONTIEC (
    MaHD     INTEGER NOT NULL REFERENCES HOADONTIEC(MaHD),
    MaMon    TEXT NOT NULL REFERENCES MONAN(MaMon),
    SoLuong  INTEGER NOT NULL CHECK (SoLuong > 0),
    DonGia   REAL NOT NULL CHECK (DonGia > 0),   -- đơn giá thỏa thuận
    GhiChu   TEXT,
    PRIMARY KEY (MaHD, MaMon)
);

CREATE TABLE CALAMVIEC (
    MaCa           INTEGER PRIMARY KEY AUTOINCREMENT,
    MaNV           TEXT NOT NULL REFERENCES NHANVIEN(MaNV),
    BatDau         TEXT NOT NULL,
    KetThuc        TEXT,
    TongTienMat    REAL NOT NULL DEFAULT 0,
    MaNVNhanCa     TEXT REFERENCES NHANVIEN(MaNV),
    GhiChuBanGiao  TEXT,
    TrangThai      TEXT NOT NULL DEFAULT 'Đang mở'
                   CHECK (TrangThai IN ('Đang mở','Đã kết ca','Đã nộp quỹ')),
    MaThuQuy       TEXT REFERENCES NHANVIEN(MaNV),
    ThoiGianNop    TEXT
);

CREATE TABLE PHIEUTHU (
    MaPT          INTEGER PRIMARY KEY AUTOINCREMENT,   -- số thứ tự phiếu thu
    MaKH          INTEGER NOT NULL REFERENCES KHACHHANG(MaKH),
    MaNV          TEXT NOT NULL REFERENCES NHANVIEN(MaNV),
    MaCa          INTEGER REFERENCES CALAMVIEC(MaCa),
    NgayThu       TEXT NOT NULL,
    LyDo          TEXT NOT NULL,
    TienPhong     REAL NOT NULL DEFAULT 0,
    TienDichVu    REAL NOT NULL DEFAULT 0,
    TienTiec      REAL NOT NULL DEFAULT 0,
    TienDenBu     REAL NOT NULL DEFAULT 0,
    TongTien      REAL NOT NULL CHECK (TongTien > 0),
    TienKhachDua  REAL NOT NULL
);

CREATE TABLE CT_PHIEUTHU (
    MaPT          INTEGER NOT NULL REFERENCES PHIEUTHU(MaPT),
    LoaiChungTu   TEXT NOT NULL CHECK (LoaiChungTu IN ('PD','BK','HD')),
    MaChungTu     INTEGER NOT NULL,
    SoTien        REAL NOT NULL,
    PRIMARY KEY (MaPT, LoaiChungTu, MaChungTu)
);

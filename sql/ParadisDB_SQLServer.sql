/* =====================================================================
   CSDL HỆ THỐNG QUẢN LÝ NHÀ HÀNG & KHÁCH SẠN PARADIS — SQL SERVER 2022
   Nhóm 4 – Lớp 261_71ISBC30203_0101

   Chuyển từ schema.sql (SQLite) theo đúng Bảng 8 (Lược đồ quan hệ) và
   Bảng 9 (Từ điển dữ liệu) trong báo cáo: 17 bảng, cùng tên cột, khóa chính,
   khóa ngoại, NOT NULL, giá trị mặc định, UNIQUE và CHECK.

   Ánh xạ kiểu dữ liệu SQLite -> SQL Server:
     TEXT (mã)            -> NVARCHAR(10)
     TEXT (chuỗi)         -> NVARCHAR(n)   (Unicode, lưu đúng tiếng Việt có dấu)
     TEXT (ngày)          -> DATE
     TEXT (ngày giờ)      -> DATETIME2(0)
     INTEGER              -> INT           (cột "Tự tăng" -> INT IDENTITY(1,1))
     INTEGER (cờ 0/1)     -> BIT           (DaTraGiayTo, DaKiemTra, DaGuiNhaHang)
     REAL (tiền)          -> DECIMAL(18,2)

   Cách chạy: mở file trong SSMS -> Execute (F5).
   Chạy lại file = xóa 17 bảng cũ, tạo lại bảng và dữ liệu mẫu.
   Tài khoản demo: tieptan1, tieptan2, phucvu1, thuquy, quanly — mật khẩu 123456
   ===================================================================== */
USE master;
GO
IF DB_ID(N'ParadisDB') IS NULL
    CREATE DATABASE ParadisDB COLLATE Vietnamese_100_CI_AS;
GO
USE ParadisDB;
GO

-- @@APP_RESET_FROM_HERE  (python app.py --reset chạy phần script từ dòng này trở xuống)
-- ---------------------------------------------------------------------
-- 1. Xóa bảng cũ (bảng con trước, bảng cha sau)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS CT_PHIEUTHU, PHIEUTHU, CALAMVIEC, CT_HOADONTIEC, HOADONTIEC, MONAN,
                     CT_BANGKE, BANGKEDV, DICHVU, CT_PHIEUDEN, PHIEUDEN, CT_DATCHO,
                     PHIEUDATCHO, PHONG, LOAIPHONG, KHACHHANG, NHANVIEN;
GO

-- ---------------------------------------------------------------------
-- 2. Tạo bảng
-- ---------------------------------------------------------------------

-- NHANVIEN: Nhân viên và tài khoản đăng nhập
CREATE TABLE NHANVIEN (
    MaNV        NVARCHAR(10)  NOT NULL CONSTRAINT PK_NHANVIEN PRIMARY KEY,
    HoTen       NVARCHAR(100) NOT NULL,
    VaiTro      NVARCHAR(10)  NOT NULL CONSTRAINT CK_NHANVIEN_VaiTro CHECK (VaiTro IN (N'TiepTan',N'PhucVu',N'QuanLy',N'ThuQuy')),
    SDT         NVARCHAR(15)  NULL,
    TenDangNhap NVARCHAR(50)  NOT NULL CONSTRAINT UQ_NHANVIEN_TenDangNhap UNIQUE,
    MatKhau     NVARCHAR(255) NOT NULL,
    SoLanSai    INT           NOT NULL CONSTRAINT DF_NHANVIEN_SoLanSai DEFAULT 0,
    TrangThai   NVARCHAR(20)  NOT NULL CONSTRAINT DF_NHANVIEN_TrangThai DEFAULT N'Hoạt động' CONSTRAINT CK_NHANVIEN_TrangThai CHECK (TrangThai IN (N'Hoạt động',N'Khóa'))
);

-- KHACHHANG: Hồ sơ khách hàng
CREATE TABLE KHACHHANG (
    MaKH       INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_KHACHHANG PRIMARY KEY,
    HoTen      NVARCHAR(100) NOT NULL,
    LoaiGiayTo NVARCHAR(20)  NULL,
    SoGiayTo   NVARCHAR(30)  NULL,
    SDT        NVARCHAR(15)  NOT NULL,
    Email      NVARCHAR(100) NULL,
    DiaChi     NVARCHAR(200) NULL,
    QuocTich   NVARCHAR(50)  NULL CONSTRAINT DF_KHACHHANG_QuocTich DEFAULT N'Việt Nam'
);

-- LOAIPHONG: Loại phòng / hạng phòng
CREATE TABLE LOAIPHONG (
    MaLoai  NVARCHAR(10)  NOT NULL CONSTRAINT PK_LOAIPHONG PRIMARY KEY,
    TenLoai NVARCHAR(100) NOT NULL,
    Hang    NVARCHAR(20)  NOT NULL CONSTRAINT CK_LOAIPHONG_Hang CHECK (Hang IN (N'Hạng sang',N'Bình dân')),
    SucChua INT           NOT NULL CONSTRAINT CK_LOAIPHONG_SucChua CHECK (SucChua > 0),
    MoTa    NVARCHAR(255) NULL
);

-- PHONG: Danh mục phòng và giá biểu
CREATE TABLE PHONG (
    MaPhong   NVARCHAR(10)  NOT NULL CONSTRAINT PK_PHONG PRIMARY KEY,
    MaLoai    NVARCHAR(10)  NOT NULL,
    Tang      INT           NOT NULL,
    ViTri     NVARCHAR(100) NULL,
    TienNghi  NVARCHAR(255) NULL,
    GiaPhong  DECIMAL(18,2) NOT NULL CONSTRAINT CK_PHONG_GiaPhong CHECK (GiaPhong > 0),
    TrangThai NVARCHAR(20)  NOT NULL CONSTRAINT DF_PHONG_TrangThai DEFAULT N'Trống' CONSTRAINT CK_PHONG_TrangThai CHECK (TrangThai IN (N'Trống',N'Đang ở',N'Chờ kiểm tra',N'Bảo trì')),
    CONSTRAINT FK_PHONG_MaLoai FOREIGN KEY (MaLoai) REFERENCES LOAIPHONG(MaLoai)
);

-- PHIEUDATCHO: Phiếu đặt chỗ trước
CREATE TABLE PHIEUDATCHO (
    MaDC          INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_PHIEUDATCHO PRIMARY KEY,
    MaKH          INT           NOT NULL,
    MaNV          NVARCHAR(10)  NOT NULL,
    NgayDat       DATE          NOT NULL,
    NgayDen       DATE          NOT NULL,
    NgayDi        DATE          NOT NULL,
    SoNguoi       INT           NOT NULL CONSTRAINT CK_PHIEUDATCHO_SoNguoi CHECK (SoNguoi > 0),
    Hang          NVARCHAR(20)  NOT NULL,
    NguoiDatHo    NVARCHAR(100) NULL,
    YeuCauDacBiet NVARCHAR(500) NULL,
    TrangThai     NVARCHAR(20)  NOT NULL CONSTRAINT DF_PHIEUDATCHO_TrangThai DEFAULT N'Đã đặt' CONSTRAINT CK_PHIEUDATCHO_TrangThai CHECK (TrangThai IN (N'Đã đặt',N'Đã nhận phòng',N'Đã hủy')),
    CONSTRAINT CK_PHIEUDATCHO_Ngay CHECK (NgayDi > NgayDen),
    CONSTRAINT FK_PHIEUDATCHO_MaKH FOREIGN KEY (MaKH) REFERENCES KHACHHANG(MaKH),
    CONSTRAINT FK_PHIEUDATCHO_MaNV FOREIGN KEY (MaNV) REFERENCES NHANVIEN(MaNV)
);

-- CT_DATCHO: Các phòng được giữ cho phiếu đặt chỗ
CREATE TABLE CT_DATCHO (
    MaDC    INT           NOT NULL,
    MaPhong NVARCHAR(10)  NOT NULL,
    CONSTRAINT PK_CT_DATCHO PRIMARY KEY (MaDC, MaPhong),
    CONSTRAINT FK_CT_DATCHO_MaDC FOREIGN KEY (MaDC) REFERENCES PHIEUDATCHO(MaDC),
    CONSTRAINT FK_CT_DATCHO_MaPhong FOREIGN KEY (MaPhong) REFERENCES PHONG(MaPhong)
);

-- PHIEUDEN: Phiếu đến (lưu trú)
CREATE TABLE PHIEUDEN (
    MaPD          INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_PHIEUDEN PRIMARY KEY,
    MaKH          INT           NOT NULL,
    MaDC          INT           NULL,
    MaNV          NVARCHAR(10)  NOT NULL,
    NgayLap       DATE          NOT NULL,
    SoNguoi       INT           NOT NULL CONSTRAINT DF_PHIEUDEN_SoNguoi DEFAULT 1,
    LoaiGiayToGiu NVARCHAR(20)  NOT NULL,
    SoGiayToGiu   NVARCHAR(30)  NOT NULL,
    DaTraGiayTo   BIT           NOT NULL CONSTRAINT DF_PHIEUDEN_DaTraGiayTo DEFAULT 0,
    TrangThai     NVARCHAR(20)  NOT NULL CONSTRAINT DF_PHIEUDEN_TrangThai DEFAULT N'Đang ở' CONSTRAINT CK_PHIEUDEN_TrangThai CHECK (TrangThai IN (N'Đang ở',N'Chờ kiểm tra',N'Đã thanh toán')),
    CONSTRAINT FK_PHIEUDEN_MaKH FOREIGN KEY (MaKH) REFERENCES KHACHHANG(MaKH),
    CONSTRAINT FK_PHIEUDEN_MaDC FOREIGN KEY (MaDC) REFERENCES PHIEUDATCHO(MaDC),
    CONSTRAINT FK_PHIEUDEN_MaNV FOREIGN KEY (MaNV) REFERENCES NHANVIEN(MaNV)
);

-- CT_PHIEUDEN: Chi tiết phòng của phiếu đến
CREATE TABLE CT_PHIEUDEN (
    MaPD          INT           NOT NULL,
    MaPhong       NVARCHAR(10)  NOT NULL,
    NgayNhan      DATE          NOT NULL,
    NgayTraDuKien DATE          NOT NULL,
    NgayTraThucTe DATE          NULL,
    DonGia        DECIMAL(18,2) NOT NULL,
    DaKiemTra     BIT           NOT NULL CONSTRAINT DF_CT_PHIEUDEN_DaKiemTra DEFAULT 0,
    TinhTrang     NVARCHAR(255) NULL,
    TienDenBu     DECIMAL(18,2) NOT NULL CONSTRAINT DF_CT_PHIEUDEN_TienDenBu DEFAULT 0 CONSTRAINT CK_CT_PHIEUDEN_TienDenBu CHECK (TienDenBu >= 0),
    MaNVKiemTra   NVARCHAR(10)  NULL,
    CONSTRAINT PK_CT_PHIEUDEN PRIMARY KEY (MaPD, MaPhong),
    CONSTRAINT FK_CT_PHIEUDEN_MaPD FOREIGN KEY (MaPD) REFERENCES PHIEUDEN(MaPD),
    CONSTRAINT FK_CT_PHIEUDEN_MaPhong FOREIGN KEY (MaPhong) REFERENCES PHONG(MaPhong),
    CONSTRAINT FK_CT_PHIEUDEN_MaNVKiemTra FOREIGN KEY (MaNVKiemTra) REFERENCES NHANVIEN(MaNV)
);

-- DICHVU: Danh mục dịch vụ
CREATE TABLE DICHVU (
    MaDV      NVARCHAR(10)  NOT NULL CONSTRAINT PK_DICHVU PRIMARY KEY,
    TenDV     NVARCHAR(100) NOT NULL,
    DonViTinh NVARCHAR(20)  NOT NULL,
    DonGia    DECIMAL(18,2) NOT NULL CONSTRAINT CK_DICHVU_DonGia CHECK (DonGia > 0)
);

-- BANGKEDV: Bảng kê dịch vụ
CREATE TABLE BANGKEDV (
    MaBK    INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_BANGKEDV PRIMARY KEY,
    MaPD    INT           NOT NULL CONSTRAINT UQ_BANGKEDV_MaPD UNIQUE,
    MaKH    INT           NOT NULL,
    MaNV    NVARCHAR(10)  NOT NULL,
    NgayLap DATE          NOT NULL,
    CONSTRAINT FK_BANGKEDV_MaPD FOREIGN KEY (MaPD) REFERENCES PHIEUDEN(MaPD),
    CONSTRAINT FK_BANGKEDV_MaKH FOREIGN KEY (MaKH) REFERENCES KHACHHANG(MaKH),
    CONSTRAINT FK_BANGKEDV_MaNV FOREIGN KEY (MaNV) REFERENCES NHANVIEN(MaNV)
);

-- CT_BANGKE: Chi tiết dịch vụ đã sử dụng
CREATE TABLE CT_BANGKE (
    MaCTBK    INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_CT_BANGKE PRIMARY KEY,
    MaBK      INT           NOT NULL,
    MaDV      NVARCHAR(10)  NOT NULL,
    ThoiDiem  DATETIME2(0)  NOT NULL,
    SoLuong   INT           NOT NULL CONSTRAINT CK_CT_BANGKE_SoLuong CHECK (SoLuong > 0),
    DonGia    DECIMAL(18,2) NOT NULL,
    ThanhTien DECIMAL(18,2) NOT NULL,
    CONSTRAINT FK_CT_BANGKE_MaBK FOREIGN KEY (MaBK) REFERENCES BANGKEDV(MaBK),
    CONSTRAINT FK_CT_BANGKE_MaDV FOREIGN KEY (MaDV) REFERENCES DICHVU(MaDV)
);

-- MONAN: Danh mục món ăn
CREATE TABLE MONAN (
    MaMon          NVARCHAR(10)  NOT NULL CONSTRAINT PK_MONAN PRIMARY KEY,
    TenMon         NVARCHAR(100) NOT NULL,
    LoaiMon        NVARCHAR(50)  NULL,
    DonGiaThamKhao DECIMAL(18,2) NOT NULL CONSTRAINT CK_MONAN_DonGiaThamKhao CHECK (DonGiaThamKhao > 0)
);

-- HOADONTIEC: Hóa đơn đặt tiệc
CREATE TABLE HOADONTIEC (
    MaHD           INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_HOADONTIEC PRIMARY KEY,
    MaKH           INT           NOT NULL,
    MaNV           NVARCHAR(10)  NOT NULL,
    NgayLap        DATE          NOT NULL,
    ThoiGianToChuc DATETIME2(0)  NOT NULL,
    SoKhach        INT           NOT NULL CONSTRAINT CK_HOADONTIEC_SoKhach CHECK (SoKhach > 0),
    YeuCauBaiTri   NVARCHAR(500) NULL,
    TongTien       DECIMAL(18,2) NOT NULL CONSTRAINT DF_HOADONTIEC_TongTien DEFAULT 0,
    TrangThai      NVARCHAR(20)  NOT NULL CONSTRAINT DF_HOADONTIEC_TrangThai DEFAULT N'Chưa thanh toán' CONSTRAINT CK_HOADONTIEC_TrangThai CHECK (TrangThai IN (N'Chưa thanh toán',N'Đã thanh toán')),
    DaGuiNhaHang   BIT           NOT NULL CONSTRAINT DF_HOADONTIEC_DaGuiNhaHang DEFAULT 1,
    CONSTRAINT FK_HOADONTIEC_MaKH FOREIGN KEY (MaKH) REFERENCES KHACHHANG(MaKH),
    CONSTRAINT FK_HOADONTIEC_MaNV FOREIGN KEY (MaNV) REFERENCES NHANVIEN(MaNV)
);

-- CT_HOADONTIEC: Chi tiết món của hóa đơn tiệc
CREATE TABLE CT_HOADONTIEC (
    MaHD    INT           NOT NULL,
    MaMon   NVARCHAR(10)  NOT NULL,
    SoLuong INT           NOT NULL CONSTRAINT CK_CT_HOADONTIEC_SoLuong CHECK (SoLuong > 0),
    DonGia  DECIMAL(18,2) NOT NULL CONSTRAINT CK_CT_HOADONTIEC_DonGia CHECK (DonGia > 0),
    GhiChu  NVARCHAR(255) NULL,
    CONSTRAINT PK_CT_HOADONTIEC PRIMARY KEY (MaHD, MaMon),
    CONSTRAINT FK_CT_HOADONTIEC_MaHD FOREIGN KEY (MaHD) REFERENCES HOADONTIEC(MaHD),
    CONSTRAINT FK_CT_HOADONTIEC_MaMon FOREIGN KEY (MaMon) REFERENCES MONAN(MaMon)
);

-- CALAMVIEC: Ca làm việc / giao ca
CREATE TABLE CALAMVIEC (
    MaCa          INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_CALAMVIEC PRIMARY KEY,
    MaNV          NVARCHAR(10)  NOT NULL,
    BatDau        DATETIME2(0)  NOT NULL,
    KetThuc       DATETIME2(0)  NULL,
    TongTienMat   DECIMAL(18,2) NOT NULL CONSTRAINT DF_CALAMVIEC_TongTienMat DEFAULT 0,
    MaNVNhanCa    NVARCHAR(10)  NULL,
    GhiChuBanGiao NVARCHAR(500) NULL,
    TrangThai     NVARCHAR(20)  NOT NULL CONSTRAINT DF_CALAMVIEC_TrangThai DEFAULT N'Đang mở' CONSTRAINT CK_CALAMVIEC_TrangThai CHECK (TrangThai IN (N'Đang mở',N'Đã kết ca',N'Đã nộp quỹ')),
    MaThuQuy      NVARCHAR(10)  NULL,
    ThoiGianNop   DATETIME2(0)  NULL,
    CONSTRAINT FK_CALAMVIEC_MaNV FOREIGN KEY (MaNV) REFERENCES NHANVIEN(MaNV),
    CONSTRAINT FK_CALAMVIEC_MaNVNhanCa FOREIGN KEY (MaNVNhanCa) REFERENCES NHANVIEN(MaNV),
    CONSTRAINT FK_CALAMVIEC_MaThuQuy FOREIGN KEY (MaThuQuy) REFERENCES NHANVIEN(MaNV)
);

-- PHIEUTHU: Phiếu thu
CREATE TABLE PHIEUTHU (
    MaPT         INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_PHIEUTHU PRIMARY KEY,
    MaKH         INT           NOT NULL,
    MaNV         NVARCHAR(10)  NOT NULL,
    MaCa         INT           NULL,
    NgayThu      DATETIME2(0)  NOT NULL,
    LyDo         NVARCHAR(500) NOT NULL,
    TienPhong    DECIMAL(18,2) NOT NULL CONSTRAINT DF_PHIEUTHU_TienPhong DEFAULT 0,
    TienDichVu   DECIMAL(18,2) NOT NULL CONSTRAINT DF_PHIEUTHU_TienDichVu DEFAULT 0,
    TienTiec     DECIMAL(18,2) NOT NULL CONSTRAINT DF_PHIEUTHU_TienTiec DEFAULT 0,
    TienDenBu    DECIMAL(18,2) NOT NULL CONSTRAINT DF_PHIEUTHU_TienDenBu DEFAULT 0,
    TongTien     DECIMAL(18,2) NOT NULL CONSTRAINT CK_PHIEUTHU_TongTien CHECK (TongTien > 0),
    TienKhachDua DECIMAL(18,2) NOT NULL,
    CONSTRAINT FK_PHIEUTHU_MaKH FOREIGN KEY (MaKH) REFERENCES KHACHHANG(MaKH),
    CONSTRAINT FK_PHIEUTHU_MaNV FOREIGN KEY (MaNV) REFERENCES NHANVIEN(MaNV),
    CONSTRAINT FK_PHIEUTHU_MaCa FOREIGN KEY (MaCa) REFERENCES CALAMVIEC(MaCa)
);

-- CT_PHIEUTHU: Chứng từ được thu trong phiếu thu
CREATE TABLE CT_PHIEUTHU (
    MaPT        INT           NOT NULL,
    LoaiChungTu NVARCHAR(2)   NOT NULL CONSTRAINT CK_CT_PHIEUTHU_LoaiChungTu CHECK (LoaiChungTu IN (N'PD',N'BK',N'HD')),
    MaChungTu   INT           NOT NULL,
    SoTien      DECIMAL(18,2) NOT NULL,
    CONSTRAINT PK_CT_PHIEUTHU PRIMARY KEY (MaPT, LoaiChungTu, MaChungTu),
    CONSTRAINT FK_CT_PHIEUTHU_MaPT FOREIGN KEY (MaPT) REFERENCES PHIEUTHU(MaPT)
);
GO

-- ---------------------------------------------------------------------
-- 3. Mô tả bảng/cột (MS_Description) lấy từ Bảng 8, Bảng 9 của báo cáo
--    -> xem trong SSMS: chuột phải cột > Properties > Extended Properties
-- ---------------------------------------------------------------------
EXEC sys.sp_addextendedproperty N'MS_Description', N'Nhân viên và tài khoản đăng nhập', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Họ và tên', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'HoTen';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Vai trò: TiepTan / PhucVu / QuanLy / ThuQuy', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'VaiTro';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số điện thoại (10 số)', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'SDT';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tên đăng nhập (duy nhất)', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'TenDangNhap';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mật khẩu đã băm', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'MatKhau';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số lần nhập sai mật khẩu liên tiếp', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'SoLanSai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Trạng thái', N'SCHEMA', N'dbo', N'TABLE', N'NHANVIEN', N'COLUMN', N'TrangThai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Hồ sơ khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'MaKH';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Họ và tên', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'HoTen';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Loại giấy tờ tùy thân', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'LoaiGiayTo';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số giấy tờ tùy thân', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'SoGiayTo';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số điện thoại (10 số)', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'SDT';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Email', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'Email';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Địa chỉ', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'DiaChi';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Quốc tịch', N'SCHEMA', N'dbo', N'TABLE', N'KHACHHANG', N'COLUMN', N'QuocTich';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Loại phòng / hạng phòng', N'SCHEMA', N'dbo', N'TABLE', N'LOAIPHONG';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã loại phòng', N'SCHEMA', N'dbo', N'TABLE', N'LOAIPHONG', N'COLUMN', N'MaLoai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tên loại phòng', N'SCHEMA', N'dbo', N'TABLE', N'LOAIPHONG', N'COLUMN', N'TenLoai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Hạng phòng: Hạng sang / Bình dân', N'SCHEMA', N'dbo', N'TABLE', N'LOAIPHONG', N'COLUMN', N'Hang';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số người tối đa', N'SCHEMA', N'dbo', N'TABLE', N'LOAIPHONG', N'COLUMN', N'SucChua';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mô tả', N'SCHEMA', N'dbo', N'TABLE', N'LOAIPHONG', N'COLUMN', N'MoTa';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Danh mục phòng và giá biểu', N'SCHEMA', N'dbo', N'TABLE', N'PHONG';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số phòng', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'MaPhong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã loại phòng', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'MaLoai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tầng', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'Tang';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Vị trí / hướng phòng', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'ViTri';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiện nghi bố trí trong phòng', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'TienNghi';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Giá biểu riêng / đêm (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'GiaPhong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Trạng thái', N'SCHEMA', N'dbo', N'TABLE', N'PHONG', N'COLUMN', N'TrangThai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Phiếu đặt chỗ trước', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã phiếu đặt chỗ', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'MaDC';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'MaKH';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày lập phiếu đặt chỗ', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'NgayDat';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày đến', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'NgayDen';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày đi', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'NgayDi';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số người', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'SoNguoi';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Hạng phòng: Hạng sang / Bình dân', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'Hang';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Hướng dẫn viên/người đặt hộ', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'NguoiDatHo';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Yêu cầu đặc biệt', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'YeuCauDacBiet';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Trạng thái', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDATCHO', N'COLUMN', N'TrangThai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Các phòng được giữ cho phiếu đặt chỗ', N'SCHEMA', N'dbo', N'TABLE', N'CT_DATCHO';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã phiếu đặt chỗ', N'SCHEMA', N'dbo', N'TABLE', N'CT_DATCHO', N'COLUMN', N'MaDC';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số phòng', N'SCHEMA', N'dbo', N'TABLE', N'CT_DATCHO', N'COLUMN', N'MaPhong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Phiếu đến (lưu trú)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã phiếu đến', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'MaPD';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'MaKH';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã phiếu đặt chỗ', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'MaDC';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày lập', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'NgayLap';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số người', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'SoNguoi';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Loại giấy tờ tạm giữ', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'LoaiGiayToGiu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số giấy tờ tạm giữ', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'SoGiayToGiu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đã trả giấy tờ (0/1)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'DaTraGiayTo';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Trạng thái', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUDEN', N'COLUMN', N'TrangThai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Chi tiết phòng của phiếu đến', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã phiếu đến', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'MaPD';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số phòng', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'MaPhong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày nhận phòng', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'NgayNhan';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày trả dự kiến', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'NgayTraDuKien';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày trả thực tế', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'NgayTraThucTe';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đơn giá (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'DonGia';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đã kiểm tra phòng (0/1)', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'DaKiemTra';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tình trạng / hư hao ghi nhận', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'TinhTrang';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiền đền bù (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'TienDenBu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Nhân viên phục vụ kiểm tra', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUDEN', N'COLUMN', N'MaNVKiemTra';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Danh mục dịch vụ', N'SCHEMA', N'dbo', N'TABLE', N'DICHVU';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã dịch vụ', N'SCHEMA', N'dbo', N'TABLE', N'DICHVU', N'COLUMN', N'MaDV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tên dịch vụ', N'SCHEMA', N'dbo', N'TABLE', N'DICHVU', N'COLUMN', N'TenDV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đơn vị tính', N'SCHEMA', N'dbo', N'TABLE', N'DICHVU', N'COLUMN', N'DonViTinh';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đơn giá (đ)', N'SCHEMA', N'dbo', N'TABLE', N'DICHVU', N'COLUMN', N'DonGia';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Bảng kê dịch vụ', N'SCHEMA', N'dbo', N'TABLE', N'BANGKEDV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số thứ tự bảng kê', N'SCHEMA', N'dbo', N'TABLE', N'BANGKEDV', N'COLUMN', N'MaBK';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã phiếu đến', N'SCHEMA', N'dbo', N'TABLE', N'BANGKEDV', N'COLUMN', N'MaPD';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'BANGKEDV', N'COLUMN', N'MaKH';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'BANGKEDV', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày lập', N'SCHEMA', N'dbo', N'TABLE', N'BANGKEDV', N'COLUMN', N'NgayLap';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Chi tiết dịch vụ đã sử dụng', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã dòng bảng kê', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'MaCTBK';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số thứ tự bảng kê', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'MaBK';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã dịch vụ', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'MaDV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thời điểm khách yêu cầu', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'ThoiDiem';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số lượng', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'SoLuong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đơn giá (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'DonGia';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thành tiền (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CT_BANGKE', N'COLUMN', N'ThanhTien';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Danh mục món ăn', N'SCHEMA', N'dbo', N'TABLE', N'MONAN';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã món', N'SCHEMA', N'dbo', N'TABLE', N'MONAN', N'COLUMN', N'MaMon';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tên món', N'SCHEMA', N'dbo', N'TABLE', N'MONAN', N'COLUMN', N'TenMon';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Loại món', N'SCHEMA', N'dbo', N'TABLE', N'MONAN', N'COLUMN', N'LoaiMon';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đơn giá tham khảo (đ)', N'SCHEMA', N'dbo', N'TABLE', N'MONAN', N'COLUMN', N'DonGiaThamKhao';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Hóa đơn đặt tiệc', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số thứ tự hóa đơn tiệc', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'MaHD';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'MaKH';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày lập', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'NgayLap';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thời gian tổ chức tiệc', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'ThoiGianToChuc';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số khách dự tiệc', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'SoKhach';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Yêu cầu thẩm mỹ, cách & thời gian bày trí', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'YeuCauBaiTri';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tổng tiền (đ)', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'TongTien';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Trạng thái', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'TrangThai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đã gửi bản sao nhà hàng (0/1)', N'SCHEMA', N'dbo', N'TABLE', N'HOADONTIEC', N'COLUMN', N'DaGuiNhaHang';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Chi tiết món của hóa đơn tiệc', N'SCHEMA', N'dbo', N'TABLE', N'CT_HOADONTIEC';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số thứ tự hóa đơn tiệc', N'SCHEMA', N'dbo', N'TABLE', N'CT_HOADONTIEC', N'COLUMN', N'MaHD';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã món', N'SCHEMA', N'dbo', N'TABLE', N'CT_HOADONTIEC', N'COLUMN', N'MaMon';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số lượng', N'SCHEMA', N'dbo', N'TABLE', N'CT_HOADONTIEC', N'COLUMN', N'SoLuong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Đơn giá (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CT_HOADONTIEC', N'COLUMN', N'DonGia';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ghi chú', N'SCHEMA', N'dbo', N'TABLE', N'CT_HOADONTIEC', N'COLUMN', N'GhiChu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ca làm việc / giao ca', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã ca làm việc', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'MaCa';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thời điểm bắt đầu ca', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'BatDau';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thời điểm kết ca', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'KetThuc';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tổng tiền mặt phải nộp (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'TongTienMat';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Nhân viên nhận ca', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'MaNVNhanCa';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Nội dung bàn giao, việc tồn đọng', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'GhiChuBanGiao';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Trạng thái', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'TrangThai';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thủ quỹ xác nhận', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'MaThuQuy';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Thời điểm nộp tiền', N'SCHEMA', N'dbo', N'TABLE', N'CALAMVIEC', N'COLUMN', N'ThoiGianNop';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Phiếu thu', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số thứ tự phiếu thu', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'MaPT';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã khách hàng', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'MaKH';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã nhân viên', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'MaNV';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã ca làm việc', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'MaCa';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Ngày giờ thu', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'NgayThu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Lý do thu (các chứng từ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'LyDo';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiền phòng (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'TienPhong';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiền dịch vụ (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'TienDichVu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiền tiệc (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'TienTiec';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiền đền bù (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'TienDenBu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tổng tiền (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'TongTien';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Tiền khách đưa (đ)', N'SCHEMA', N'dbo', N'TABLE', N'PHIEUTHU', N'COLUMN', N'TienKhachDua';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Chứng từ được thu trong phiếu thu', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUTHU';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số thứ tự phiếu thu', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUTHU', N'COLUMN', N'MaPT';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Loại chứng từ: PD / BK / HD', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUTHU', N'COLUMN', N'LoaiChungTu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Mã chứng từ được thu', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUTHU', N'COLUMN', N'MaChungTu';
EXEC sys.sp_addextendedproperty N'MS_Description', N'Số tiền (đ)', N'SCHEMA', N'dbo', N'TABLE', N'CT_PHIEUTHU', N'COLUMN', N'SoTien';
GO

-- ---------------------------------------------------------------------
-- 4. Dữ liệu mẫu (giống db.py của bản SQLite; ngày tính theo ngày chạy script)
-- ---------------------------------------------------------------------
SET NOCOUNT ON;
DECLARE @today DATE = CAST(GETDATE() AS DATE);
DECLARE @t0 DATETIME2(0) = CAST(@today AS DATETIME2(0));
DECLARE @pw NVARCHAR(255) = N'pbkdf2:sha256:600000$eWVplC7HlQ7GzNFn$222ac0b76b8e5c5a9472fe7b5406c7428e7b51b1edb8c7a102cd61f87ffd9c9a';   -- băm của '123456'

INSERT INTO NHANVIEN (MaNV, HoTen, VaiTro, SDT, TenDangNhap, MatKhau) VALUES
    (N'NV01', N'Nguyễn Thị Lan', N'TiepTan', N'0901234567', N'tieptan1', @pw),
    (N'NV02', N'Trần Văn Minh',  N'TiepTan', N'0902345678', N'tieptan2', @pw),
    (N'NV03', N'Lê Thị Hoa',     N'PhucVu',  N'0903456789', N'phucvu1',  @pw),
    (N'NV04', N'Phạm Quốc Bảo',  N'QuanLy',  N'0904567890', N'quanly',   @pw),
    (N'NV05', N'Võ Thị Thu',     N'ThuQuy',  N'0905678901', N'thuquy',   @pw);

INSERT INTO LOAIPHONG (MaLoai, TenLoai, Hang, SucChua, MoTa) VALUES
    (N'BD-DON', N'Bình dân - Phòng đơn', N'Bình dân',  2, N'1 giường đôi, quạt/máy lạnh'),
    (N'BD-DOI', N'Bình dân - Phòng đôi', N'Bình dân',  4, N'2 giường đôi'),
    (N'HS-DLX', N'Hạng sang - Deluxe',   N'Hạng sang', 2, N'Giường King, bồn tắm, view thành phố'),
    (N'HS-STE', N'Hạng sang - Suite',    N'Hạng sang', 4, N'Phòng khách riêng, bồn tắm, view biển');

INSERT INTO PHONG (MaPhong, MaLoai, Tang, ViTri, TienNghi, GiaPhong) VALUES
    (N'101', N'BD-DON', 1, N'Hướng sân vườn',  N'Máy lạnh, TV, Wi-Fi', 450000),
    (N'102', N'BD-DON', 1, N'Hướng hồ bơi',    N'Máy lạnh, TV, Wi-Fi', 450000),
    (N'103', N'BD-DON', 1, N'Hướng sân vườn',  N'Máy lạnh, TV, Wi-Fi', 450000),
    (N'104', N'BD-DON', 1, N'Hướng hồ bơi',    N'Máy lạnh, TV, Wi-Fi', 450000),
    (N'105', N'BD-DOI', 1, N'Hướng sân vườn',  N'Máy lạnh, TV, Wi-Fi', 650000),
    (N'106', N'BD-DOI', 1, N'Hướng hồ bơi',    N'Máy lạnh, TV, Wi-Fi', 650000),
    (N'201', N'HS-DLX', 2, N'Hướng biển',      N'Máy lạnh, Smart TV, Minibar, Bồn tắm', 1200000),
    (N'202', N'HS-DLX', 2, N'Hướng thành phố', N'Máy lạnh, Smart TV, Minibar, Bồn tắm', 1200000),
    (N'203', N'HS-DLX', 2, N'Hướng biển',      N'Máy lạnh, Smart TV, Minibar, Bồn tắm', 1200000),
    (N'204', N'HS-DLX', 2, N'Hướng thành phố', N'Máy lạnh, Smart TV, Minibar, Bồn tắm', 1200000),
    (N'205', N'HS-STE', 2, N'Hướng biển',      N'Máy lạnh, Smart TV, Minibar, Bồn tắm', 2200000),
    (N'206', N'HS-STE', 2, N'Hướng thành phố', N'Máy lạnh, Smart TV, Minibar, Bồn tắm', 2200000);

INSERT INTO DICHVU (MaDV, TenDV, DonViTinh, DonGia) VALUES
    (N'DV01', N'Giặt ủi',                  N'kg',    50000),
    (N'DV02', N'Gọi điện thoại đường dài', N'phút',  5000),
    (N'DV03', N'Karaoke',                  N'giờ',   200000),
    (N'DV04', N'Dọn phòng theo yêu cầu',   N'lần',   80000),
    (N'DV05', N'Tham quan thành phố',      N'người', 350000),
    (N'DV06', N'Ăn sáng tại phòng',        N'suất',  120000),
    (N'DV07', N'Sàn nhảy (vé vào cửa)',    N'vé',    150000);

INSERT INTO MONAN (MaMon, TenMon, LoaiMon, DonGiaThamKhao) VALUES
    (N'MA01', N'Gỏi ngó sen tôm thịt', N'Khai vị',     180000),
    (N'MA02', N'Súp cua',              N'Khai vị',     60000),
    (N'MA03', N'Gà nướng mật ong',     N'Món chính',   320000),
    (N'MA04', N'Bò lúc lắc',           N'Món chính',   280000),
    (N'MA05', N'Cá chẽm hấp xì dầu',   N'Món chính',   350000),
    (N'MA06', N'Lẩu hải sản',          N'Món chính',   550000),
    (N'MA07', N'Cơm chiên dương châu', N'Món chính',   150000),
    (N'MA08', N'Chè hạt sen',          N'Tráng miệng', 40000),
    (N'MA09', N'Trái cây thập cẩm',    N'Tráng miệng', 120000),
    (N'MA10', N'Bia (thùng 24 lon)',   N'Đồ uống',     420000);

INSERT INTO KHACHHANG (HoTen, LoaiGiayTo, SoGiayTo, SDT, Email, DiaChi, QuocTich) VALUES
    (N'Nguyễn Văn An',  N'CCCD',     N'079201001234', N'0912345678', N'an.nguyen@gmail.com', N'Q.1, TP.HCM', N'Việt Nam'),
    (N'Trần Thị Bích',  N'CCCD',     N'079301005678', N'0987654321', N'bich.tran@gmail.com', N'Q.3, TP.HCM', N'Việt Nam'),
    (N'John Smith',     N'Hộ chiếu', N'P1234567',     N'0934567890', N'john.smith@mail.com', N'London',      N'Anh'),
    (N'Lê Hoàng Cường', N'CCCD',     N'048099002233', N'0978111222', N'',                    N'Đà Nẵng',     N'Việt Nam');

-- Đặt chỗ: KH1 đến hôm nay (chờ nhận phòng), KH4 đặt cho tuần sau
INSERT INTO PHIEUDATCHO (MaKH, MaNV, NgayDat, NgayDen, NgayDi, SoNguoi, Hang, YeuCauDacBiet)
VALUES (1, N'NV01', DATEADD(DAY, -5, @today), @today, DATEADD(DAY, 3, @today), 2, N'Hạng sang', N'Phòng tầng cao, không hút thuốc');
INSERT INTO CT_DATCHO (MaDC, MaPhong) VALUES (1, N'201');
INSERT INTO PHIEUDATCHO (MaKH, MaNV, NgayDat, NgayDen, NgayDi, SoNguoi, Hang, NguoiDatHo)
VALUES (4, N'NV02', DATEADD(DAY, -1, @today), DATEADD(DAY, 7, @today), DATEADD(DAY, 9, @today), 6, N'Bình dân', N'HDV Saigontourist - Mr. Tùng');
INSERT INTO CT_DATCHO (MaDC, MaPhong) VALUES (2, N'105'), (2, N'106');

-- Đang lưu trú: KH2 phòng 101 & 102 (đoàn trả chung), KH3 phòng 203
INSERT INTO PHIEUDEN (MaKH, MaNV, NgayLap, SoNguoi, LoaiGiayToGiu, SoGiayToGiu)
VALUES (2, N'NV01', DATEADD(DAY, -2, @today), 3, N'CCCD', N'079301005678');
INSERT INTO CT_PHIEUDEN (MaPD, MaPhong, NgayNhan, NgayTraDuKien, DonGia) VALUES
    (1, N'101', DATEADD(DAY, -2, @today), DATEADD(DAY, 1, @today), 450000),
    (1, N'102', DATEADD(DAY, -2, @today), DATEADD(DAY, 1, @today), 450000);
INSERT INTO PHIEUDEN (MaKH, MaNV, NgayLap, SoNguoi, LoaiGiayToGiu, SoGiayToGiu)
VALUES (3, N'NV02', DATEADD(DAY, -3, @today), 1, N'Hộ chiếu', N'P1234567');
INSERT INTO CT_PHIEUDEN (MaPD, MaPhong, NgayNhan, NgayTraDuKien, DonGia)
VALUES (2, N'203', DATEADD(DAY, -3, @today), @today, 1200000);
UPDATE PHONG SET TrangThai = N'Đang ở'  WHERE MaPhong IN (N'101', N'102', N'203');
UPDATE PHONG SET TrangThai = N'Bảo trì' WHERE MaPhong = N'104';

-- Bảng kê dịch vụ
INSERT INTO BANGKEDV (MaPD, MaKH, MaNV, NgayLap) VALUES
    (1, 2, N'NV01', DATEADD(DAY, -2, @today)),
    (2, 3, N'NV02', DATEADD(DAY, -3, @today));
INSERT INTO CT_BANGKE (MaBK, MaDV, ThoiDiem, SoLuong, DonGia, ThanhTien) VALUES
    (1, N'DV01', DATEADD(HOUR, 9,  DATEADD(DAY, -1, @t0)), 3,  50000,  150000),
    (1, N'DV03', DATEADD(HOUR, 20, DATEADD(DAY, -1, @t0)), 2,  200000, 400000),
    (2, N'DV06', DATEADD(HOUR, 7,  DATEADD(DAY, -2, @t0)), 2,  120000, 240000),
    (2, N'DV05', DATEADD(HOUR, 8,  DATEADD(DAY, -1, @t0)), 1,  350000, 350000),
    (2, N'DV02', DATEADD(HOUR, 21, DATEADD(DAY, -1, @t0)), 15, 5000,   75000);

-- Hóa đơn tiệc chưa thanh toán của KH3 (2x180.000 + 2x320.000 + 10x40.000 = 1.400.000)
INSERT INTO HOADONTIEC (MaKH, MaNV, NgayLap, ThoiGianToChuc, SoKhach, YeuCauBaiTri, TongTien)
VALUES (3, N'NV02', DATEADD(DAY, -2, @today), DATEADD(HOUR, 19, DATEADD(DAY, -1, @t0)), 10,
        N'Bàn tròn, hoa hồng trắng, bày trí lúc 18h', 1400000);
INSERT INTO CT_HOADONTIEC (MaHD, MaMon, SoLuong, DonGia, GhiChu) VALUES
    (1, N'MA01', 2,  180000, N''),
    (1, N'MA03', 2,  320000, N'Ít cay'),
    (1, N'MA08', 10, 40000,  N'');

-- Ca làm việc đã kết của NV02 (chờ thủ quỹ) và lịch sử thu
INSERT INTO CALAMVIEC (MaNV, BatDau, KetThuc, TongTienMat, MaNVNhanCa, GhiChuBanGiao, TrangThai)
VALUES (N'NV02', DATEADD(HOUR, 13, DATEADD(DAY, -1, @t0)), DATEADD(HOUR, 18, DATEADD(DAY, -1, @t0)), 3600000,
        N'NV01', N'Phòng 203 dự kiến trả hôm nay; HĐ tiệc #1 chưa thu', N'Đã kết ca');
INSERT INTO KHACHHANG (HoTen, LoaiGiayTo, SoGiayTo, SDT, QuocTich)
VALUES (N'Đỗ Minh Tâm', N'CCCD', N'079088009999', N'0909888777', N'Việt Nam');
INSERT INTO PHIEUDEN (MaKH, MaNV, NgayLap, SoNguoi, LoaiGiayToGiu, SoGiayToGiu, DaTraGiayTo, TrangThai)
VALUES (5, N'NV02', DATEADD(DAY, -4, @today), 2, N'CCCD', N'079088009999', 1, N'Đã thanh toán');
INSERT INTO CT_PHIEUDEN (MaPD, MaPhong, NgayNhan, NgayTraDuKien, NgayTraThucTe, DonGia, DaKiemTra, TinhTrang, TienDenBu, MaNVKiemTra)
VALUES (3, N'202', DATEADD(DAY, -4, @today), DATEADD(DAY, -1, @today), DATEADD(DAY, -1, @today), 1200000, 1, N'Bình thường', 0, N'NV03');
INSERT INTO PHIEUTHU (MaKH, MaNV, MaCa, NgayThu, LyDo, TienPhong, TienDichVu, TongTien, TienKhachDua)
VALUES (5, N'NV02', 1, DATEADD(HOUR, 15, DATEADD(DAY, -1, @t0)), N'Thu tiền Phiếu đến #3', 3600000, 0, 3600000, 3600000);
INSERT INTO CT_PHIEUTHU (MaPT, LoaiChungTu, MaChungTu, SoTien) VALUES (1, N'PD', 3, 3600000);
GO

-- ---------------------------------------------------------------------
-- 5. Kiểm tra nhanh: số dòng mỗi bảng và số khóa ngoại (phải là 27)
-- ---------------------------------------------------------------------
SELECT t.name AS Bang, SUM(p.rows) AS SoDong
FROM sys.tables t JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
WHERE t.name <> 'sysdiagrams'
GROUP BY t.name ORDER BY t.name;
SELECT COUNT(*) AS SoKhoaNgoai FROM sys.foreign_keys;
GO

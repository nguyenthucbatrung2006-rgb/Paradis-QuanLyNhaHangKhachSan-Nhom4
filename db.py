# -*- coding: utf-8 -*-
"""Kết nối CSDL (SQL Server 2022 qua pyodbc, hoặc SQLite), khởi tạo bảng và dữ liệu mẫu.

Câu lệnh SQL trong app.py viết theo cú pháp T-SQL của SQL Server. Khi chạy bằng SQLite
(dùng cho kiểm thử tự động), lớp SqliteDB dịch vài cú pháp khác biệt sang SQLite.
"""
import decimal
import os
import re
import sqlite3
from datetime import date, datetime, timedelta

from flask import g, current_app
from werkzeug.security import generate_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
MSSQL_SCRIPT = os.path.join(BASE, "sql", "ParadisDB_SQLServer.sql")
RESET_MARKER = "-- @@APP_RESET_FROM_HERE"
PREFERRED_DRIVERS = ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server"]


# ------------------------------------------------------------------ cấu hình
def load_db_config():
    """Đọc db_config.py, cho phép ghi đè bằng biến môi trường PARADIS_<TÊN>."""
    import db_config as C
    keys = ["DB_ENGINE", "MSSQL_SERVER", "MSSQL_DATABASE", "MSSQL_DRIVER", "MSSQL_TRUSTED", "MSSQL_USER",
            "MSSQL_PASSWORD"]
    cfg = {k: os.environ.get("PARADIS_" + k, getattr(C, k, None)) for k in keys}
    if isinstance(cfg["MSSQL_TRUSTED"], str):
        cfg["MSSQL_TRUSTED"] = cfg["MSSQL_TRUSTED"].strip().lower() in ("1", "true", "yes")
    cfg["DB_ENGINE"] = (cfg["DB_ENGINE"] or "sqlite").lower()
    return cfg


def pick_driver(wanted):
    import pyodbc
    if wanted and wanted.lower() != "auto":
        return wanted
    installed = pyodbc.drivers()
    for d in PREFERRED_DRIVERS:
        if d in installed:
            return d
    raise RuntimeError("Chưa cài ODBC Driver 17/18 for SQL Server. Các driver đang có: %s" % installed)


def mssql_conn_str(cfg):
    parts = [f"DRIVER={{{pick_driver(cfg.get('MSSQL_DRIVER'))}}}",
             f"SERVER={cfg['MSSQL_SERVER']}",
             f"DATABASE={cfg['MSSQL_DATABASE']}"]
    if cfg.get("MSSQL_TRUSTED", True):
        parts.append("Trusted_Connection=yes")
    else:
        parts += [f"UID={cfg['MSSQL_USER']}", f"PWD={{{cfg['MSSQL_PASSWORD']}}}"]
    parts.append("TrustServerCertificate=yes")   # Driver 18 mặc định mã hóa; máy cá nhân dùng chứng chỉ tự ký
    return ";".join(parts)


# ------------------------------------------------------------------ SQLite
_N_PREFIX = re.compile(r"\bN'")
_WITHIN_GROUP = re.compile(r"\s+WITHIN\s+GROUP\s*\(\s*ORDER\s+BY\s+[^)]*\)", re.I)
_STRING_AGG = re.compile(r"\bSTRING_AGG\s*\(", re.I)
_CAST_DATE = re.compile(r"\bCAST\(\s*([\w.]+)\s+AS\s+DATE\s*\)", re.I)


def to_sqlite(sql):
    """Dịch các cú pháp T-SQL dùng trong app.py sang SQLite."""
    sql = _N_PREFIX.sub("'", sql)                      # N'chuỗi Unicode' -> 'chuỗi'
    sql = _WITHIN_GROUP.sub("", sql)                   # STRING_AGG(...) WITHIN GROUP (ORDER BY ...)
    sql = _STRING_AGG.sub("GROUP_CONCAT(", sql)        # STRING_AGG -> GROUP_CONCAT
    sql = _CAST_DATE.sub(r"substr(\1,1,10)", sql)      # CAST(cột AS DATE) -> 10 ký tự đầu 'YYYY-MM-DD'
    return sql


class SqliteDB:
    engine = "sqlite"

    def __init__(self, path):
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON")

    def execute(self, sql, params=()):
        return self.con.execute(to_sqlite(sql), params)

    def executemany(self, sql, seq):
        return self.con.executemany(to_sqlite(sql), seq)

    def commit(self):
        self.con.commit()

    def rollback(self):
        self.con.rollback()

    def close(self):
        self.con.close()


# ------------------------------------------------------------------ SQL Server
class Row(dict):
    """Một dòng kết quả: truy cập theo tên cột (r["HoTen"]) hoặc vị trí (r[0]), giống sqlite3.Row."""

    def __init__(self, cols, vals):
        super().__init__(zip(cols, vals))
        self._vals = vals

    def __getitem__(self, k):
        if isinstance(k, int):
            return self._vals[k]
        return dict.__getitem__(self, k)


def _to_py(v):
    """Đưa kiểu dữ liệu SQL Server về dạng chương trình đang dùng (giống bản SQLite)."""
    if isinstance(v, datetime):            # DATETIME2 -> 'YYYY-MM-DD HH:MM'
        return v.strftime("%Y-%m-%d %H:%M")
    if isinstance(v, date):                # DATE -> 'YYYY-MM-DD'
        return v.isoformat()
    if isinstance(v, decimal.Decimal):     # DECIMAL -> float
        return float(v)
    if isinstance(v, bool):                # BIT -> 0/1
        return int(v)
    return v


class MssqlCursor:
    """Kết quả truy vấn đã đọc hết vào bộ nhớ (tránh lỗi "Connection is busy" của SQL Server)."""

    def __init__(self, cur=None, lastrowid=None):
        self.lastrowid = lastrowid
        self._rows = []
        if cur is not None and cur.description:
            cols = [d[0] for d in cur.description]
            self._rows = [Row(cols, [_to_py(v) for v in r]) for r in cur.fetchall()]
        if cur is not None:
            cur.close()
        self._i = 0

    def fetchone(self):
        if self._i >= len(self._rows):
            return None
        self._i += 1
        return self._rows[self._i - 1]

    def fetchall(self):
        rest, self._i = self._rows[self._i:], len(self._rows)
        return rest

    def __iter__(self):
        return iter(self.fetchall())


class MssqlDB:
    engine = "mssql"

    def __init__(self, conn_str):
        import pyodbc
        self.con = pyodbc.connect(conn_str, autocommit=False)

    def _run(self, cur, sql, params):
        if params:
            cur.execute(sql, *params)
        else:
            cur.execute(sql)

    def execute(self, sql, params=()):
        cur = self.con.cursor()
        if re.match(r"\s*INSERT\b", sql, re.I):
            # lấy mã tự tăng vừa sinh (thay cho cursor.lastrowid của SQLite)
            self._run(cur, "SET NOCOUNT ON; " + sql + "; SELECT CAST(SCOPE_IDENTITY() AS INT);", params)
            while cur.description is None and cur.nextset():
                pass
            row = cur.fetchone() if cur.description else None
            cur.close()
            return MssqlCursor(None, row[0] if row else None)
        self._run(cur, sql, params)
        return MssqlCursor(cur)

    def executemany(self, sql, seq):
        seq = [tuple(p) for p in seq]
        if seq:
            cur = self.con.cursor()
            cur.executemany(sql, seq)
            cur.close()
        return MssqlCursor(None)

    def commit(self):
        self.con.commit()

    def rollback(self):
        self.con.rollback()

    def close(self):
        self.con.close()


# ------------------------------------------------------------------ dùng trong Flask
def get_db():
    if "db" not in g:
        cfg = current_app.config
        if cfg["DB_ENGINE"] == "mssql":
            if not cfg.get("MSSQL_CONN"):
                cfg["MSSQL_CONN"] = mssql_conn_str(cfg)
            g.db = MssqlDB(cfg["MSSQL_CONN"])
        else:
            g.db = SqliteDB(cfg["DATABASE"])
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ------------------------------------------------------------------ khởi tạo SQL Server
def split_batches(script):
    """Tách script T-SQL theo dòng GO (giống SSMS)."""
    batches, cur = [], []
    for line in script.splitlines():
        if re.fullmatch(r"\s*GO\s*", line, re.I):
            if "".join(cur).strip():
                batches.append("\n".join(cur))
            cur = []
        else:
            cur.append(line)
    if "".join(cur).strip():
        batches.append("\n".join(cur))
    return batches


def init_mssql(conn_str):
    """Xóa và tạo lại 17 bảng + dữ liệu mẫu trên SQL Server (CSDL ParadisDB phải có sẵn)."""
    import pyodbc
    with open(MSSQL_SCRIPT, encoding="utf-8-sig") as f:
        script = f.read()
    script = script[script.index(RESET_MARKER):]
    con = pyodbc.connect(conn_str, autocommit=True)
    cur = con.cursor()
    for batch in split_batches(script):
        cur.execute(batch)
        while cur.nextset():
            pass
    con.close()


def hint(err):
    """Gợi ý cách sửa cho các lỗi kết nối thường gặp."""
    e = err.lower()
    if "cannot open database" in e:
        return ("Chưa có CSDL ParadisDB (hoặc sai MSSQL_DATABASE). Mở sql/ParadisDB_SQLServer.sql trong SSMS "
                "và bấm Execute (F5).")
    if "login failed" in e:
        return ("Sai tài khoản. Nếu đăng nhập SSMS bằng Windows Authentication thì để MSSQL_TRUSTED = True; "
                "nếu dùng tài khoản sa thì đặt MSSQL_TRUSTED = False và điền MSSQL_USER/MSSQL_PASSWORD.")
    if "data source name not found" in e or "can't open lib" in e:
        return "Sai tên ODBC driver. Để MSSQL_DRIVER = \"auto\" hoặc cài Microsoft ODBC Driver 18 for SQL Server."
    if "certificate" in e or "ssl" in e:
        return "Lỗi chứng chỉ SSL: chuỗi kết nối đã có TrustServerCertificate=yes, hãy dùng ODBC Driver 17/18."
    if any(k in e for k in ("server was not found", "named pipes", "tcp provider", "login timeout",
                            "network-related", "08001")):
        return ("Không tìm thấy máy chủ. Chép đúng ô 'Server name' trong SSMS vào MSSQL_SERVER "
                "(vd \".\" hoặc \".\\SQLEXPRESS\") và kiểm tra dịch vụ SQL Server đang chạy "
                "(SQL Server Configuration Manager > SQL Server Services).")
    return "Xem README_SQLSERVER.md, mục Lỗi thường gặp."


def check_mssql(conn_str):
    """Thử kết nối, trả về (True, thông tin) hoặc (False, lời khuyên)."""
    try:
        import pyodbc
    except ImportError:
        return False, "Chưa cài thư viện pyodbc. Chạy: pip install -r requirements.txt"
    try:
        con = pyodbc.connect(conn_str, timeout=5)
        cur = con.cursor()
        ver = cur.execute("SELECT CAST(SERVERPROPERTY('ProductVersion') AS NVARCHAR(50)), DB_NAME()").fetchone()
        n = cur.execute("SELECT COUNT(*) FROM sys.tables WHERE name IN ('NHANVIEN','PHONG','PHIEUDEN')").fetchone()[0]
        con.close()
    except Exception as e:  # noqa: BLE001 - in lỗi gốc kèm gợi ý cho người dùng
        return False, f"Không kết nối được SQL Server: {e}\n=> Gợi ý: {hint(str(e))}"
    if n < 3:
        return False, (f"Đã kết nối {ver[1]} nhưng chưa có bảng. Hãy chạy sql/ParadisDB_SQLServer.sql trong SSMS "
                       "hoặc chạy: python app.py --reset")
    return True, f"SQL Server {ver[0]} — CSDL {ver[1]}"


# ------------------------------------------------------------------ khởi tạo SQLite (bản cũ, dùng cho kiểm thử)
def init_db(path, seed=True):
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    if seed:
        seed_data(con)
    con.commit()
    con.close()


def seed_data(con):
    today = date.today()
    d = lambda k: (today + timedelta(days=k)).isoformat()
    now = datetime.now().replace(microsecond=0)
    pw = generate_password_hash("123456")
    con.executemany(
        "INSERT INTO NHANVIEN(MaNV,HoTen,VaiTro,SDT,TenDangNhap,MatKhau) VALUES (?,?,?,?,?,?)",
        [
            ("NV01", "Nguyễn Thị Lan", "TiepTan", "0901234567", "tieptan1", pw),
            ("NV02", "Trần Văn Minh", "TiepTan", "0902345678", "tieptan2", pw),
            ("NV03", "Lê Thị Hoa", "PhucVu", "0903456789", "phucvu1", pw),
            ("NV04", "Phạm Quốc Bảo", "QuanLy", "0904567890", "quanly", pw),
            ("NV05", "Võ Thị Thu", "ThuQuy", "0905678901", "thuquy", pw),
        ],
    )
    con.executemany(
        "INSERT INTO LOAIPHONG VALUES (?,?,?,?,?)",
        [
            ("BD-DON", "Bình dân - Phòng đơn", "Bình dân", 2, "1 giường đôi, quạt/máy lạnh"),
            ("BD-DOI", "Bình dân - Phòng đôi", "Bình dân", 4, "2 giường đôi"),
            ("HS-DLX", "Hạng sang - Deluxe", "Hạng sang", 2, "Giường King, bồn tắm, view thành phố"),
            ("HS-STE", "Hạng sang - Suite", "Hạng sang", 4, "Phòng khách riêng, bồn tắm, view biển"),
        ],
    )
    rooms = []
    for i in range(1, 7):
        rooms.append((f"10{i}", "BD-DON" if i <= 4 else "BD-DOI", 1, "Hướng sân vườn" if i % 2 else "Hướng hồ bơi",
                      "Máy lạnh, TV, Wi-Fi", 450000 if i <= 4 else 650000))
    for i in range(1, 7):
        rooms.append((f"20{i}", "HS-DLX" if i <= 4 else "HS-STE", 2, "Hướng biển" if i % 2 else "Hướng thành phố",
                      "Máy lạnh, Smart TV, Minibar, Bồn tắm", 1200000 if i <= 4 else 2200000))
    con.executemany(
        "INSERT INTO PHONG(MaPhong,MaLoai,Tang,ViTri,TienNghi,GiaPhong) VALUES (?,?,?,?,?,?)", rooms)
    con.executemany(
        "INSERT INTO DICHVU VALUES (?,?,?,?)",
        [
            ("DV01", "Giặt ủi", "kg", 50000),
            ("DV02", "Gọi điện thoại đường dài", "phút", 5000),
            ("DV03", "Karaoke", "giờ", 200000),
            ("DV04", "Dọn phòng theo yêu cầu", "lần", 80000),
            ("DV05", "Tham quan thành phố", "người", 350000),
            ("DV06", "Ăn sáng tại phòng", "suất", 120000),
            ("DV07", "Sàn nhảy (vé vào cửa)", "vé", 150000),
        ],
    )
    con.executemany(
        "INSERT INTO MONAN VALUES (?,?,?,?)",
        [
            ("MA01", "Gỏi ngó sen tôm thịt", "Khai vị", 180000),
            ("MA02", "Súp cua", "Khai vị", 60000),
            ("MA03", "Gà nướng mật ong", "Món chính", 320000),
            ("MA04", "Bò lúc lắc", "Món chính", 280000),
            ("MA05", "Cá chẽm hấp xì dầu", "Món chính", 350000),
            ("MA06", "Lẩu hải sản", "Món chính", 550000),
            ("MA07", "Cơm chiên dương châu", "Món chính", 150000),
            ("MA08", "Chè hạt sen", "Tráng miệng", 40000),
            ("MA09", "Trái cây thập cẩm", "Tráng miệng", 120000),
            ("MA10", "Bia (thùng 24 lon)", "Đồ uống", 420000),
        ],
    )
    con.executemany(
        "INSERT INTO KHACHHANG(HoTen,LoaiGiayTo,SoGiayTo,SDT,Email,DiaChi,QuocTich) VALUES (?,?,?,?,?,?,?)",
        [
            ("Nguyễn Văn An", "CCCD", "079201001234", "0912345678", "an.nguyen@gmail.com", "Q.1, TP.HCM", "Việt Nam"),
            ("Trần Thị Bích", "CCCD", "079301005678", "0987654321", "bich.tran@gmail.com", "Q.3, TP.HCM", "Việt Nam"),
            ("John Smith", "Hộ chiếu", "P1234567", "0934567890", "john.smith@mail.com", "London", "Anh"),
            ("Lê Hoàng Cường", "CCCD", "048099002233", "0978111222", "", "Đà Nẵng", "Việt Nam"),
        ],
    )
    # Đặt chỗ: KH1 đến hôm nay (chờ nhận phòng), KH4 đặt cho tuần sau
    con.execute("INSERT INTO PHIEUDATCHO(MaKH,MaNV,NgayDat,NgayDen,NgayDi,SoNguoi,Hang,YeuCauDacBiet) VALUES (1,'NV01',?,?,?,2,'Hạng sang','Phòng tầng cao, không hút thuốc')",
                (d(-5), d(0), d(3)))
    con.execute("INSERT INTO CT_DATCHO VALUES (1,'201')")
    con.execute("INSERT INTO PHIEUDATCHO(MaKH,MaNV,NgayDat,NgayDen,NgayDi,SoNguoi,Hang,NguoiDatHo) VALUES (4,'NV02',?,?,?,6,'Bình dân','HDV Saigontourist - Mr. Tùng')",
                (d(-1), d(7), d(9)))
    con.executemany("INSERT INTO CT_DATCHO VALUES (2,?)", [("105",), ("106",)])
    # Đang lưu trú: KH2 phòng 101 & 102 (đoàn trả chung), KH3 phòng 203
    con.execute("INSERT INTO PHIEUDEN(MaKH,MaNV,NgayLap,SoNguoi,LoaiGiayToGiu,SoGiayToGiu) VALUES (2,'NV01',?,3,'CCCD','079301005678')", (d(-2),))
    con.executemany("INSERT INTO CT_PHIEUDEN(MaPD,MaPhong,NgayNhan,NgayTraDuKien,DonGia) VALUES (1,?,?,?,?)",
                    [("101", d(-2), d(1), 450000), ("102", d(-2), d(1), 450000)])
    con.execute("INSERT INTO PHIEUDEN(MaKH,MaNV,NgayLap,SoNguoi,LoaiGiayToGiu,SoGiayToGiu) VALUES (3,'NV02',?,1,'Hộ chiếu','P1234567')", (d(-3),))
    con.execute("INSERT INTO CT_PHIEUDEN(MaPD,MaPhong,NgayNhan,NgayTraDuKien,DonGia) VALUES (2,'203',?,?,1200000)", (d(-3), d(0)))
    con.execute("UPDATE PHONG SET TrangThai='Đang ở' WHERE MaPhong IN ('101','102','203')")
    con.execute("UPDATE PHONG SET TrangThai='Bảo trì' WHERE MaPhong='104'")
    # Bảng kê dịch vụ
    con.execute("INSERT INTO BANGKEDV(MaPD,MaKH,MaNV,NgayLap) VALUES (1,2,'NV01',?)", (d(-2),))
    con.execute("INSERT INTO BANGKEDV(MaPD,MaKH,MaNV,NgayLap) VALUES (2,3,'NV02',?)", (d(-3),))
    t = lambda k, h: (datetime.combine(today + timedelta(days=k), datetime.min.time()) + timedelta(hours=h)).strftime("%Y-%m-%d %H:%M")
    con.executemany("INSERT INTO CT_BANGKE(MaBK,MaDV,ThoiDiem,SoLuong,DonGia,ThanhTien) VALUES (?,?,?,?,?,?)", [
        (1, "DV01", t(-1, 9), 3, 50000, 150000),
        (1, "DV03", t(-1, 20), 2, 200000, 400000),
        (2, "DV06", t(-2, 7), 2, 120000, 240000),
        (2, "DV05", t(-1, 8), 1, 350000, 350000),
        (2, "DV02", t(-1, 21), 15, 5000, 75000),
    ])
    # Hóa đơn tiệc chưa thanh toán của KH3
    con.execute("INSERT INTO HOADONTIEC(MaKH,MaNV,NgayLap,ThoiGianToChuc,SoKhach,YeuCauBaiTri,TongTien) VALUES (3,'NV02',?,?,10,'Bàn tròn, hoa hồng trắng, bày trí lúc 18h',?)",
                (d(-2), t(-1, 19), 2*180000 + 2*320000 + 10*40000))
    con.executemany("INSERT INTO CT_HOADONTIEC VALUES (1,?,?,?,?)", [
        ("MA01", 2, 180000, ""), ("MA03", 2, 320000, "Ít cay"), ("MA08", 10, 40000, "")])
    # Ca làm việc đã kết của NV02 (chờ thủ quỹ), lịch sử thu
    con.execute("INSERT INTO CALAMVIEC(MaNV,BatDau,KetThuc,TongTienMat,MaNVNhanCa,GhiChuBanGiao,TrangThai) VALUES ('NV02',?,?,?, 'NV01','Phòng 203 dự kiến trả hôm nay; HĐ tiệc #1 chưa thu','Đã kết ca')",
                (t(-1, 13), t(-1, 18), 3600000))
    con.execute("INSERT INTO KHACHHANG(HoTen,LoaiGiayTo,SoGiayTo,SDT,QuocTich) VALUES ('Đỗ Minh Tâm','CCCD','079088009999','0909888777','Việt Nam')")
    con.execute("INSERT INTO PHIEUDEN(MaKH,MaNV,NgayLap,SoNguoi,LoaiGiayToGiu,SoGiayToGiu,DaTraGiayTo,TrangThai) VALUES (5,'NV02',?,2,'CCCD','079088009999',1,'Đã thanh toán')", (d(-4),))
    con.execute("INSERT INTO CT_PHIEUDEN VALUES (3,'202',?,?,?,1200000,1,'Bình thường',0,'NV03')", (d(-4), d(-1), d(-1)))
    con.execute("INSERT INTO PHIEUTHU(MaKH,MaNV,MaCa,NgayThu,LyDo,TienPhong,TienDichVu,TongTien,TienKhachDua) VALUES (5,'NV02',1,?,'Thu tiền Phiếu đến #3',3600000,0,3600000,3600000)", (t(-1, 15),))
    con.execute("INSERT INTO CT_PHIEUTHU VALUES (1,'PD',3,3600000)")

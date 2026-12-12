# -*- coding: utf-8 -*-
import os
import re
from datetime import date, datetime, timedelta
from functools import wraps

from flask import (Flask, flash, g, redirect, render_template, request,
                   session, url_for, abort)
from werkzeug.security import check_password_hash, generate_password_hash

from db import check_mssql, close_db, get_db, init_db, init_mssql, load_db_config, mssql_conn_str
from messages import msg

BASE = os.path.dirname(os.path.abspath(__file__))
ROLE_NAMES = {"TiepTan": "Nhân viên tiếp tân", "PhucVu": "Nhân viên phục vụ",
              "QuanLy": "Quản lý (Ban giám đốc)", "ThuQuy": "Thủ quỹ"}
GOI_Y_KS = "KS Hoa Mai (028 3822 1111), KS Sao Biển (028 3933 2222)"
PHONE_RE = re.compile(r"^0\d{9}$")
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
MAX_LOGIN_FAIL = 5
# danh sách phòng của từng phiếu đặt chỗ, ghép thành chuỗi "201, 202"
BOOKING_ROOMS = ("LEFT JOIN (SELECT MaDC, STRING_AGG(MaPhong, ', ') WITHIN GROUP (ORDER BY MaPhong) AS Phong "
                 "FROM CT_DATCHO GROUP BY MaDC) c ON c.MaDC=d.MaDC ")


def int_or(s, default=-1):
    """Chuỗi tìm kiếm -> số nguyên để so với cột mã INT (SQL Server không tự so chuỗi chữ với số)."""
    return int(s) if s.isdigit() and len(s) < 10 else default


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY="paradis-nhom4-dev",
                      DATABASE=os.path.join(BASE, "paradis.db"))
    app.config.update(load_db_config())                 # DB_ENGINE, MSSQL_* trong db_config.py
    if test_config:
        app.config.update(test_config)
    if app.config["DB_ENGINE"] == "sqlite" and not os.path.exists(app.config["DATABASE"]):
        init_db(app.config["DATABASE"])
    app.teardown_appcontext(close_db)
    register(app)
    return app


# ------------------------------------------------------------------ helpers
def today():
    return date.today()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def parse_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def flash_msg(code, **kw):
    c, cat, text = msg(code, **kw)
    flash(f"{text}|{c}", cat)


def money(v):
    return f"{int(round(v or 0)):,}".replace(",", ".") + " đ"


def login_required(*roles):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not g.user:
                return redirect(url_for("login", next=request.path))
            if roles and g.user["VaiTro"] not in roles and g.user["VaiTro"] != "QuanLy":
                flash_msg("MS.DN.005")
                return redirect(url_for("index"))
            return f(*a, **kw)
        return wrapper
    return deco


def open_shift(db, manv):
    return db.execute("SELECT * FROM CALAMVIEC WHERE MaNV=? AND TrangThai=N'Đang mở'", (manv,)).fetchone()


def find_or_create_customer(db, f):
    """Tìm khách theo SĐT (hoặc số giấy tờ); nếu chưa có thì tạo mới. BR.DC.002, BR.DC.004"""
    row = None
    if f.get("SoGiayTo"):
        row = db.execute("SELECT * FROM KHACHHANG WHERE SoGiayTo=?", (f["SoGiayTo"],)).fetchone()
    if not row:
        row = db.execute("SELECT * FROM KHACHHANG WHERE SDT=? AND HoTen=?", (f["SDT"], f["HoTen"])).fetchone()
    if row:
        db.execute("UPDATE KHACHHANG SET LoaiGiayTo=COALESCE(NULLIF(?,''),LoaiGiayTo), SoGiayTo=COALESCE(NULLIF(?,''),SoGiayTo),"
                   " Email=COALESCE(NULLIF(?,''),Email) WHERE MaKH=?",
                   (f.get("LoaiGiayTo", ""), f.get("SoGiayTo", ""), f.get("Email", ""), row["MaKH"]))
        return row["MaKH"]
    cur = db.execute("INSERT INTO KHACHHANG(HoTen,LoaiGiayTo,SoGiayTo,SDT,Email,DiaChi,QuocTich) VALUES (?,?,?,?,?,?,?)",
                     (f["HoTen"], f.get("LoaiGiayTo"), f.get("SoGiayTo"), f["SDT"], f.get("Email"),
                      f.get("DiaChi"), f.get("QuocTich") or "Việt Nam"))
    return cur.lastrowid


def available_rooms(db, d1, d2, hang=None, exclude_dc=None):
    """BR.DC.005 — Phòng trống trong [d1, d2): không bảo trì, không bị giữ bởi phiếu đặt chỗ
    'Đã đặt' giao khoảng thời gian, không có khách đang ở giao khoảng thời gian."""
    rows = db.execute("SELECT p.*, l.TenLoai, l.Hang, l.SucChua FROM PHONG p JOIN LOAIPHONG l ON p.MaLoai=l.MaLoai "
                      "WHERE p.TrangThai <> N'Bảo trì' ORDER BY p.MaPhong").fetchall()
    busy = set()
    for r in db.execute("SELECT c.MaPhong FROM CT_DATCHO c JOIN PHIEUDATCHO d ON c.MaDC=d.MaDC "
                        "WHERE d.TrangThai=N'Đã đặt' AND d.NgayDen < ? AND d.NgayDi > ? AND d.MaDC <> ?",
                        (d2.isoformat(), d1.isoformat(), exclude_dc or -1)):
        busy.add(r["MaPhong"])
    tomorrow = today() + timedelta(days=1)
    for r in db.execute("SELECT MaPhong, NgayNhan, NgayTraDuKien FROM CT_PHIEUDEN WHERE NgayTraThucTe IS NULL"):
        end = max(parse_date(r["NgayTraDuKien"]), tomorrow)  # khách ở quá hạn vẫn chiếm phòng
        if parse_date(r["NgayNhan"]) < d2 and end > d1:
            busy.add(r["MaPhong"])
    return [r for r in rows if r["MaPhong"] not in busy and (hang is None or r["Hang"] == hang)]


def compute_bill(db, mapd, ngay_tra=None):
    """BR.TT.001–BR.TT.003: Tổng phải thu = tiền phòng + bảng kê dịch vụ + hóa đơn tiệc chưa thanh toán + đền bù."""
    pd = db.execute("SELECT pd.*, k.HoTen, k.SDT FROM PHIEUDEN pd JOIN KHACHHANG k ON pd.MaKH=k.MaKH WHERE MaPD=?",
                    (mapd,)).fetchone()
    if not pd:
        abort(404)
    ngay_tra = ngay_tra or today()
    rooms = []
    tien_phong = den_bu = 0
    for r in db.execute("SELECT c.*, l.TenLoai FROM CT_PHIEUDEN c JOIN PHONG p ON c.MaPhong=p.MaPhong "
                        "JOIN LOAIPHONG l ON p.MaLoai=l.MaLoai WHERE MaPD=?", (mapd,)):
        tra = parse_date(r["NgayTraThucTe"]) if r["NgayTraThucTe"] else ngay_tra
        dem = max(1, (tra - parse_date(r["NgayNhan"])).days)   # BR.TT.001
        tt = dem * r["DonGia"]
        tien_phong += tt
        den_bu += r["TienDenBu"]
        rooms.append(dict(r) | {"SoDem": dem, "ThanhTien": tt})
    bk = db.execute("SELECT * FROM BANGKEDV WHERE MaPD=?", (mapd,)).fetchone()
    dv_lines = []
    if bk:
        dv_lines = db.execute("SELECT c.*, d.TenDV, d.DonViTinh FROM CT_BANGKE c JOIN DICHVU d ON c.MaDV=d.MaDV "
                              "WHERE MaBK=? ORDER BY ThoiDiem", (bk["MaBK"],)).fetchall()
    tien_dv = sum(l["ThanhTien"] for l in dv_lines)
    tiec = db.execute("SELECT * FROM HOADONTIEC WHERE MaKH=? AND TrangThai=N'Chưa thanh toán'", (pd["MaKH"],)).fetchall()
    tien_tiec = sum(h["TongTien"] for h in tiec)
    return dict(pd=pd, rooms=rooms, bk=bk, dv_lines=dv_lines, tiec=tiec, tien_phong=tien_phong, tien_dv=tien_dv,
                tien_tiec=tien_tiec, den_bu=den_bu, tong=tien_phong + tien_dv + tien_tiec + den_bu,
                chua_kiem_tra=[r["MaPhong"] for r in rooms if not r["DaKiemTra"]])


# ------------------------------------------------------------------ routes
def register(app):
    app.jinja_env.filters["money"] = money
    app.jinja_env.globals.update(ROLE_NAMES=ROLE_NAMES)

    @app.before_request
    def load_user():
        g.user = None
        if "manv" in session:
            g.user = get_db().execute("SELECT * FROM NHANVIEN WHERE MaNV=?", (session["manv"],)).fetchone()

    @app.context_processor
    def inject():
        shift = open_shift(get_db(), g.user["MaNV"]) if g.get("user") else None
        return {"current_shift": shift, "today": today().isoformat()}

    # ---------------- UC.001 Đăng nhập
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            u = request.form.get("username", "").strip()
            p = request.form.get("password", "")
            if not u or not p:
                flash_msg("MS.DN.002")
                return render_template("login.html", username=u)
            db = get_db()
            nv = db.execute("SELECT * FROM NHANVIEN WHERE TenDangNhap=?", (u,)).fetchone()
            if nv and nv["TrangThai"] == "Khóa":
                flash_msg("MS.DN.004")
                return render_template("login.html", username=u)
            if not nv or not check_password_hash(nv["MatKhau"], p):
                if nv:
                    n = nv["SoLanSai"] + 1
                    db.execute("UPDATE NHANVIEN SET SoLanSai=?, TrangThai=? WHERE MaNV=?",
                               (n, "Khóa" if n >= MAX_LOGIN_FAIL else "Hoạt động", nv["MaNV"]))
                    db.commit()
                    if n >= MAX_LOGIN_FAIL:
                        flash_msg("MS.DN.004")
                        return render_template("login.html", username=u)
                flash_msg("MS.DN.003")
                return render_template("login.html", username=u)
            db.execute("UPDATE NHANVIEN SET SoLanSai=0 WHERE MaNV=?", (nv["MaNV"],))
            if nv["VaiTro"] == "TiepTan" and not open_shift(db, nv["MaNV"]):   # BR.GC.001 tự mở ca
                db.execute("INSERT INTO CALAMVIEC(MaNV,BatDau) VALUES (?,?)", (nv["MaNV"], now_str()))
            db.commit()
            session.clear()
            session["manv"] = nv["MaNV"]
            flash_msg("MS.DN.001", name=nv["HoTen"])
            return redirect(request.args.get("next") or url_for("index"))
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        pending = session.get("_flashes", [])
        session.clear()
        if pending:
            session["_flashes"] = pending
        flash_msg("MS.DN.006")
        return redirect(url_for("login"))

    @app.route("/")
    @login_required()
    def index():
        db = get_db()
        rooms = db.execute("SELECT p.*, l.Hang, l.TenLoai FROM PHONG p JOIN LOAIPHONG l ON p.MaLoai=l.MaLoai ORDER BY MaPhong").fetchall()
        t = today().isoformat()
        stats = {
            "den_hom_nay": db.execute("SELECT COUNT(*) FROM PHIEUDATCHO WHERE NgayDen=? AND TrangThai=N'Đã đặt'", (t,)).fetchone()[0],
            "dang_o": db.execute("SELECT COUNT(*) FROM PHIEUDEN WHERE TrangThai<>N'Đã thanh toán'").fetchone()[0],
            "tra_hom_nay": db.execute("SELECT COUNT(DISTINCT MaPD) FROM CT_PHIEUDEN WHERE NgayTraThucTe IS NULL AND NgayTraDuKien<=?", (t,)).fetchone()[0],
            "cho_kiem_tra": db.execute("SELECT COUNT(*) FROM PHONG WHERE TrangThai=N'Chờ kiểm tra'").fetchone()[0],
            "trong": db.execute("SELECT COUNT(*) FROM PHONG WHERE TrangThai=N'Trống'").fetchone()[0],
        }
        return render_template("index.html", rooms=rooms, stats=stats)

    # ---------------- UC.002 / UC.003 Đặt chỗ
    @app.route("/datcho")
    @login_required("TiepTan")
    def datcho_list():
        q = request.args.get("q", "").strip()
        sql = ("SELECT d.*, k.HoTen, k.SDT, c.Phong FROM PHIEUDATCHO d "
               "JOIN KHACHHANG k ON d.MaKH=k.MaKH " + BOOKING_ROOMS)
        args = ()
        if q:
            sql += "WHERE k.HoTen LIKE ? OR k.SDT LIKE ? OR d.MaDC = ? "
            args = (f"%{q}%", f"%{q}%", int_or(q))
        sql += "ORDER BY d.MaDC DESC"   # BR.DC.009 phiếu mới nhất lên đầu
        return render_template("datcho_list.html", rows=get_db().execute(sql, args).fetchall(), q=q)

    def validate_booking(f, rooms_selected):
        req = ["HoTen", "SDT", "NgayDen", "NgayDi", "SoNguoi", "Hang"]
        if any(not f.get(k) for k in req):
            return ("MS.DC.002", {})
        if not PHONE_RE.match(f["SDT"]) or (f.get("Email") and not EMAIL_RE.match(f["Email"])):
            return ("MS.DC.010", {})
        d1, d2 = parse_date(f["NgayDen"]), parse_date(f["NgayDi"])
        if not d1 or not d2 or d1 < today() or d2 <= d1:
            return ("MS.DC.003", {})
        if not f["SoNguoi"].isdigit() or int(f["SoNguoi"]) <= 0:
            return ("MS.DC.002", {})
        return None

    @app.route("/datcho/moi", methods=["GET", "POST"])
    @app.route("/datcho/<int:madc>/sua", methods=["GET", "POST"])
    @login_required("TiepTan")
    def datcho_form(madc=None):
        db = get_db()
        booking = None
        if madc:
            booking = db.execute("SELECT d.*, k.HoTen, k.SDT, k.Email, k.LoaiGiayTo, k.SoGiayTo FROM PHIEUDATCHO d "
                                 "JOIN KHACHHANG k ON d.MaKH=k.MaKH WHERE MaDC=?", (madc,)).fetchone()
            if not booking:
                abort(404)
            if booking["TrangThai"] != "Đã đặt":       # BR.DC.008
                flash_msg("MS.DC.009")
                return redirect(url_for("datcho_list"))
        f = dict(request.form) if request.method == "POST" else (dict(booking) if booking else
             {"NgayDen": today().isoformat(), "NgayDi": (today() + timedelta(days=1)).isoformat(), "SoNguoi": "1", "Hang": "Bình dân"})
        selected = request.form.getlist("phong") if request.method == "POST" else (
            [r["MaPhong"] for r in db.execute("SELECT MaPhong FROM CT_DATCHO WHERE MaDC=?", (madc,))] if madc else [])
        avail = None
        err = None
        if request.method == "POST" or madc:
            err = validate_booking(f, selected) if request.method == "POST" else None
            d1, d2 = parse_date(f.get("NgayDen")), parse_date(f.get("NgayDi"))
            if d1 and d2 and d2 > d1:
                avail = available_rooms(db, d1, d2, f.get("Hang"), exclude_dc=madc)
        if request.method == "POST":
            action = request.form.get("action")
            if err:
                flash_msg(err[0], **err[1])
            elif not avail:
                flash_msg("MS.DC.004", hang=f["Hang"], goi_y=GOI_Y_KS)     # BR.DC.006
            elif action == "save":
                ok_ids = {r["MaPhong"] for r in avail}
                chosen = [p for p in selected if p in ok_ids]
                if not chosen:
                    flash_msg("MS.LT.008")
                else:
                    cap = sum(r["SucChua"] for r in avail if r["MaPhong"] in chosen)
                    if int(f["SoNguoi"]) > cap:                               # BR.DC.007
                        flash_msg("MS.DC.005", so_nguoi=f["SoNguoi"], n=len(chosen), suc_chua=cap)
                    else:
                        makh = find_or_create_customer(db, f)
                        vals = (makh, f["NgayDen"], f["NgayDi"], int(f["SoNguoi"]), f["Hang"],
                                f.get("NguoiDatHo"), f.get("YeuCauDacBiet"))
                        if madc:
                            db.execute("UPDATE PHIEUDATCHO SET MaKH=?,NgayDen=?,NgayDi=?,SoNguoi=?,Hang=?,NguoiDatHo=?,"
                                       "YeuCauDacBiet=? WHERE MaDC=?", vals + (madc,))
                            db.execute("DELETE FROM CT_DATCHO WHERE MaDC=?", (madc,))
                            new_id = madc
                        else:
                            cur = db.execute("INSERT INTO PHIEUDATCHO(MaKH,NgayDen,NgayDi,SoNguoi,Hang,NguoiDatHo,YeuCauDacBiet,"
                                             "MaNV,NgayDat) VALUES (?,?,?,?,?,?,?,?,?)",
                                             vals + (g.user["MaNV"], today().isoformat()))
                            new_id = cur.lastrowid
                        db.executemany("INSERT INTO CT_DATCHO VALUES (?,?)", [(new_id, p) for p in chosen])
                        db.commit()
                        if madc:
                            flash_msg("MS.DC.006", id=new_id)
                        else:
                            flash_msg("MS.DC.001", id=new_id, n=len(chosen))
                        return redirect(url_for("datcho_list"))
        return render_template("datcho_form.html", f=f, avail=avail, selected=selected, booking=booking)

    @app.route("/datcho/<int:madc>/huy", methods=["POST"])
    @login_required("TiepTan")
    def datcho_huy(madc):
        db = get_db()
        b = db.execute("SELECT * FROM PHIEUDATCHO WHERE MaDC=?", (madc,)).fetchone()
        if not b or b["TrangThai"] != "Đã đặt":
            flash_msg("MS.DC.009")
        else:
            db.execute("UPDATE PHIEUDATCHO SET TrangThai=N'Đã hủy' WHERE MaDC=?", (madc,))
            db.commit()
            flash_msg("MS.DC.008", id=madc)
        return redirect(url_for("datcho_list"))

    # ---------------- UC.004 Nhận phòng (lập phiếu đến)
    @app.route("/nhanphong")
    @login_required("TiepTan")
    def nhanphong():
        db = get_db()
        q = request.args.get("q", "").strip()
        found = None
        if q:
            found = db.execute("SELECT d.*, k.HoTen, k.SDT, c.Phong FROM PHIEUDATCHO d "
                               "JOIN KHACHHANG k ON d.MaKH=k.MaKH " + BOOKING_ROOMS +
                               "WHERE d.TrangThai=N'Đã đặt' AND (k.HoTen LIKE ? OR k.SDT=? OR d.MaDC=?) "
                               "ORDER BY d.MaDC",
                               (f"%{q}%", q, int_or(q))).fetchall()
            if not found:
                flash_msg("MS.LT.002")
        arrivals = db.execute("SELECT d.*, k.HoTen, k.SDT, c.Phong FROM PHIEUDATCHO d "
                              "JOIN KHACHHANG k ON d.MaKH=k.MaKH " + BOOKING_ROOMS +
                              "WHERE d.TrangThai=N'Đã đặt' AND d.NgayDen<=? ORDER BY d.NgayDen",
                              (today().isoformat(),)).fetchall()
        return render_template("nhanphong.html", q=q, found=found, arrivals=arrivals)

    @app.route("/nhanphong/datcho/<int:madc>", methods=["GET", "POST"])
    @app.route("/nhanphong/vanglai", methods=["GET", "POST"])
    @login_required("TiepTan")
    def checkin(madc=None):
        db = get_db()
        booking = None
        if madc:
            booking = db.execute("SELECT d.*, k.HoTen, k.SDT, k.Email, k.LoaiGiayTo, k.SoGiayTo, k.QuocTich FROM PHIEUDATCHO d "
                                 "JOIN KHACHHANG k ON d.MaKH=k.MaKH WHERE MaDC=? AND d.TrangThai=N'Đã đặt'", (madc,)).fetchone()
            if not booking:
                flash_msg("MS.LT.002")
                return redirect(url_for("nhanphong"))
        if request.method == "POST":
            f = dict(request.form)
        elif booking:
            f = dict(booking) | {"NgayDen": today().isoformat()}
        else:
            f = {"NgayDen": today().isoformat(), "NgayDi": (today() + timedelta(days=1)).isoformat(), "SoNguoi": "1",
                 "LoaiGiayTo": "CCCD"}
        f["NgayDen"] = today().isoformat()      # BR.LT.001 nhận phòng tại thời điểm hiện tại
        d2 = parse_date(f.get("NgayDi")) or today() + timedelta(days=1)
        if d2 <= today():
            d2 = today() + timedelta(days=1)
        avail = [r for r in available_rooms(db, today(), d2, exclude_dc=madc) if r["TrangThai"] == "Trống"]
        reserved = [r["MaPhong"] for r in db.execute("SELECT MaPhong FROM CT_DATCHO WHERE MaDC=?", (madc,))] if madc else []
        selected = request.form.getlist("phong") if request.method == "POST" else reserved
        if request.method == "POST" and request.form.get("action") == "save":
            if any(not f.get(k) for k in ("HoTen", "SDT", "NgayDi")):
                flash_msg("MS.DC.002")
            elif not PHONE_RE.match(f["SDT"]):
                flash_msg("MS.DC.010")
            elif not f.get("LoaiGiayTo") or not f.get("SoGiayTo"):           # BR.LT.003
                flash_msg("MS.LT.003")
            elif not selected:
                flash_msg("MS.LT.008")
            else:
                ok = {r["MaPhong"]: r for r in avail}
                bad = [p for p in selected if p not in ok]
                if bad:
                    flash_msg("MS.LT.004", phong=", ".join(bad))
                else:
                    makh = find_or_create_customer(db, f)
                    cur = db.execute("INSERT INTO PHIEUDEN(MaKH,MaDC,MaNV,NgayLap,SoNguoi,LoaiGiayToGiu,SoGiayToGiu) "
                                     "VALUES (?,?,?,?,?,?,?)",
                                     (makh, madc, g.user["MaNV"], today().isoformat(), int(f.get("SoNguoi") or 1),
                                      f["LoaiGiayTo"], f["SoGiayTo"]))
                    mapd = cur.lastrowid
                    for p in selected:
                        db.execute("INSERT INTO CT_PHIEUDEN(MaPD,MaPhong,NgayNhan,NgayTraDuKien,DonGia) VALUES (?,?,?,?,?)",
                                   (mapd, p, today().isoformat(), d2.isoformat(), ok[p]["GiaPhong"]))   # BR.LT.004
                        db.execute("UPDATE PHONG SET TrangThai=N'Đang ở' WHERE MaPhong=?", (p,))
                    db.execute("INSERT INTO BANGKEDV(MaPD,MaKH,MaNV,NgayLap) VALUES (?,?,?,?)",
                               (mapd, makh, g.user["MaNV"], today().isoformat()))           # BR.DV.001
                    if madc:
                        db.execute("UPDATE PHIEUDATCHO SET TrangThai=N'Đã nhận phòng' WHERE MaDC=?", (madc,))
                    db.commit()
                    flash_msg("MS.LT.001", id=mapd, phong=", ".join(selected))
                    return redirect(url_for("luutru_detail", mapd=mapd))
        return render_template("checkin.html", f=f, booking=booking, avail=avail, selected=selected, ngay_di=d2.isoformat())

    # ---------------- Theo dõi lưu trú (danh sách tạm trú)
    @app.route("/luutru")
    @login_required("TiepTan")
    def luutru():
        rows = get_db().execute(
            "SELECT pd.*, k.HoTen, k.SDT, k.QuocTich, c.Phong, c.NgayNhan, c.NgayTra "
            "FROM PHIEUDEN pd JOIN KHACHHANG k ON pd.MaKH=k.MaKH "
            "JOIN (SELECT MaPD, STRING_AGG(MaPhong, ', ') WITHIN GROUP (ORDER BY MaPhong) AS Phong, "
            "MIN(NgayNhan) AS NgayNhan, MAX(NgayTraDuKien) AS NgayTra FROM CT_PHIEUDEN GROUP BY MaPD) c "
            "ON c.MaPD=pd.MaPD WHERE pd.TrangThai<>N'Đã thanh toán' ORDER BY pd.MaPD").fetchall()
        return render_template("luutru.html", rows=rows)

    @app.route("/luutru/<int:mapd>")
    @login_required("TiepTan")
    def luutru_detail(mapd):
        db = get_db()
        bill = compute_bill(db, mapd)
        services = db.execute("SELECT * FROM DICHVU ORDER BY MaDV").fetchall()
        return render_template("luutru_detail.html", b=bill, services=services, now=datetime.now().strftime("%Y-%m-%dT%H:%M"))

    # ---------------- UC.005 Bảng kê dịch vụ
    @app.route("/luutru/<int:mapd>/dichvu", methods=["POST"])
    @login_required("TiepTan")
    def dichvu_add(mapd):
        db = get_db()
        pd = db.execute("SELECT * FROM PHIEUDEN WHERE MaPD=?", (mapd,)).fetchone()
        if not pd or pd["TrangThai"] == "Đã thanh toán":          # BR.DV.002
            flash_msg("MS.DV.002")
            return redirect(url_for("luutru"))
        sl = request.form.get("SoLuong", "")
        dv = db.execute("SELECT * FROM DICHVU WHERE MaDV=?", (request.form.get("MaDV"),)).fetchone()
        if not dv:
            flash_msg("MS.DC.002")
        elif not sl.isdigit() or int(sl) <= 0:                       # BR.DV.003
            flash_msg("MS.DV.003")
        else:
            bk = db.execute("SELECT * FROM BANGKEDV WHERE MaPD=?", (mapd,)).fetchone()
            if not bk:
                cur = db.execute("INSERT INTO BANGKEDV(MaPD,MaKH,MaNV,NgayLap) VALUES (?,?,?,?)",
                                 (mapd, pd["MaKH"], g.user["MaNV"], today().isoformat()))
                mabk = cur.lastrowid
            else:
                mabk = bk["MaBK"]
            thoi_diem = (request.form.get("ThoiDiem") or now_str()).replace("T", " ")
            db.execute("INSERT INTO CT_BANGKE(MaBK,MaDV,ThoiDiem,SoLuong,DonGia,ThanhTien) VALUES (?,?,?,?,?,?)",
                       (mabk, dv["MaDV"], thoi_diem, int(sl), dv["DonGia"], int(sl) * dv["DonGia"]))   # BR.DV.004
            db.commit()
            flash_msg("MS.DV.001", dv=dv["TenDV"], id=mabk)
        return redirect(url_for("luutru_detail", mapd=mapd))

    @app.route("/dichvu/xoa/<int:mact>", methods=["POST"])
    @login_required("TiepTan")
    def dichvu_del(mact):
        db = get_db()
        r = db.execute("SELECT b.MaPD FROM CT_BANGKE c JOIN BANGKEDV b ON c.MaBK=b.MaBK WHERE MaCTBK=?", (mact,)).fetchone()
        if r:
            db.execute("DELETE FROM CT_BANGKE WHERE MaCTBK=?", (mact,))
            db.commit()
            flash_msg("MS.DV.004")
            return redirect(url_for("luutru_detail", mapd=r["MaPD"]))
        abort(404)

    # ---------------- UC.006 Hóa đơn đặt tiệc
    @app.route("/tiec")
    @login_required("TiepTan", "PhucVu")
    def tiec_list():
        rows = get_db().execute("SELECT h.*, k.HoTen, k.SDT FROM HOADONTIEC h JOIN KHACHHANG k ON h.MaKH=k.MaKH "
                                "ORDER BY h.MaHD DESC").fetchall()
        return render_template("tiec_list.html", rows=rows)

    @app.route("/tiec/moi", methods=["GET", "POST"])
    @login_required("TiepTan")
    def tiec_form():
        db = get_db()
        dishes = db.execute("SELECT * FROM MONAN ORDER BY LoaiMon, MaMon").fetchall()
        customers = db.execute("SELECT * FROM KHACHHANG ORDER BY HoTen").fetchall()
        f = dict(request.form) if request.method == "POST" else {"MaKH": request.args.get("makh", "")}
        if request.method == "POST":
            lines = []
            bad = False
            for d in dishes:
                sl = request.form.get(f"sl_{d['MaMon']}", "").strip()
                gia = request.form.get(f"gia_{d['MaMon']}", "").strip()
                if sl and sl != "0":
                    try:
                        sl_i, gia_f = int(sl), float(gia)
                    except ValueError:
                        bad = True
                        continue
                    if sl_i <= 0 or gia_f <= 0:
                        bad = True
                    lines.append((d["MaMon"], sl_i, gia_f, request.form.get(f"gc_{d['MaMon']}", "")))
            tg = request.form.get("ThoiGianToChuc", "")
            try:
                tg_dt = datetime.strptime(tg, "%Y-%m-%dT%H:%M")
            except ValueError:
                tg_dt = None
            if not f.get("MaKH") or not tg_dt or not (f.get("SoKhach") or "").isdigit() or int(f["SoKhach"]) <= 0:
                flash_msg("MS.DT.006")
            elif tg_dt <= datetime.now():                                  # BR.DT.004
                flash_msg("MS.DT.004")
            elif bad:                                                      # BR.DT.003
                flash_msg("MS.DT.003")
            elif not lines:                                                # BR.DT.002
                flash_msg("MS.DT.002")
            else:
                tong = sum(sl * gia for _, sl, gia, _ in lines)
                cur = db.execute("INSERT INTO HOADONTIEC(MaKH,MaNV,NgayLap,ThoiGianToChuc,SoKhach,YeuCauBaiTri,TongTien) "
                                 "VALUES (?,?,?,?,?,?,?)",
                                 (int(f["MaKH"]), g.user["MaNV"], today().isoformat(), tg_dt.strftime("%Y-%m-%d %H:%M"),
                                  int(f["SoKhach"]), f.get("YeuCauBaiTri"), tong))
                mahd = cur.lastrowid
                db.executemany("INSERT INTO CT_HOADONTIEC VALUES (?,?,?,?,?)", [(mahd,) + l for l in lines])
                db.commit()
                flash_msg("MS.DT.001", id=mahd)
                return redirect(url_for("tiec_view", mahd=mahd))
        return render_template("tiec_form.html", f=f, dishes=dishes, customers=customers, form=request.form)

    @app.route("/tiec/<int:mahd>")
    @login_required("TiepTan", "PhucVu")
    def tiec_view(mahd):
        db = get_db()
        h = db.execute("SELECT h.*, k.HoTen, k.SDT, n.HoTen NV FROM HOADONTIEC h JOIN KHACHHANG k ON h.MaKH=k.MaKH "
                       "JOIN NHANVIEN n ON h.MaNV=n.MaNV WHERE MaHD=?", (mahd,)).fetchone()
        if not h:
            abort(404)
        lines = db.execute("SELECT c.*, m.TenMon, m.LoaiMon FROM CT_HOADONTIEC c JOIN MONAN m ON c.MaMon=m.MaMon WHERE MaHD=?",
                           (mahd,)).fetchall()
        return render_template("tiec_view.html", h=h, lines=lines)

    @app.route("/tiec/<int:mahd>/thanhtoan", methods=["POST"])
    @login_required("TiepTan")
    def tiec_pay(mahd):
        db = get_db()
        h = db.execute("SELECT * FROM HOADONTIEC WHERE MaHD=? AND TrangThai=N'Chưa thanh toán'", (mahd,)).fetchone()
        if not h:
            flash_msg("MS.TT.003")
            return redirect(url_for("tiec_list"))
        shift = open_shift(db, g.user["MaNV"])
        cur = db.execute("INSERT INTO PHIEUTHU(MaKH,MaNV,MaCa,NgayThu,LyDo,TienTiec,TongTien,TienKhachDua) VALUES (?,?,?,?,?,?,?,?)",
                         (h["MaKH"], g.user["MaNV"], shift["MaCa"] if shift else None, now_str(),
                          f"Thu tiền Hóa đơn tiệc #{mahd}", h["TongTien"], h["TongTien"], h["TongTien"]))
        mapt = cur.lastrowid
        db.execute("INSERT INTO CT_PHIEUTHU VALUES (?,?,?,?)", (mapt, "HD", mahd, h["TongTien"]))
        db.execute("UPDATE HOADONTIEC SET TrangThai=N'Đã thanh toán' WHERE MaHD=?", (mahd,))
        db.commit()
        flash_msg("MS.DT.005", id=mahd, pt=mapt)
        return redirect(url_for("phieuthu_view", mapt=mapt))

    # ---------------- UC.007 Trả phòng & kiểm tra phòng
    @app.route("/luutru/<int:mapd>/traphong", methods=["POST"])
    @login_required("TiepTan")
    def traphong(mapd):
        db = get_db()
        db.execute("UPDATE PHIEUDEN SET TrangThai=N'Chờ kiểm tra' WHERE MaPD=? AND TrangThai=N'Đang ở'", (mapd,))
        db.execute("UPDATE PHONG SET TrangThai=N'Chờ kiểm tra' WHERE MaPhong IN "
                   "(SELECT MaPhong FROM CT_PHIEUDEN WHERE MaPD=? AND DaKiemTra=0)", (mapd,))
        db.commit()
        flash_msg("MS.LT.007")
        return redirect(url_for("thanhtoan", mapd=mapd))

    @app.route("/kiemtra")
    @login_required("PhucVu")
    def kiemtra():
        rows = get_db().execute(
            "SELECT c.*, pd.MaKH, k.HoTen, l.TenLoai, p.TienNghi FROM CT_PHIEUDEN c JOIN PHIEUDEN pd ON c.MaPD=pd.MaPD "
            "JOIN KHACHHANG k ON pd.MaKH=k.MaKH JOIN PHONG p ON c.MaPhong=p.MaPhong JOIN LOAIPHONG l ON p.MaLoai=l.MaLoai "
            "WHERE pd.TrangThai=N'Chờ kiểm tra' AND c.DaKiemTra=0 ORDER BY c.MaPhong").fetchall()
        return render_template("kiemtra.html", rows=rows)

    @app.route("/kiemtra/<int:mapd>/<maphong>", methods=["POST"])
    @login_required("PhucVu")
    def kiemtra_save(mapd, maphong):
        db = get_db()
        tt = request.form.get("TinhTrang", "").strip()
        try:
            tien = float(request.form.get("TienDenBu") or 0)
        except ValueError:
            tien = -1
        if tien < 0 or (tien > 0 and not tt):                       # BR.LT.006
            flash_msg("MS.LT.006")
        else:
            db.execute("UPDATE CT_PHIEUDEN SET DaKiemTra=1, TinhTrang=?, TienDenBu=?, MaNVKiemTra=? WHERE MaPD=? AND MaPhong=?",
                       (tt or "Bình thường", tien, g.user["MaNV"], mapd, maphong))
            db.commit()
            flash_msg("MS.LT.005", phong=maphong)
        return redirect(url_for("kiemtra"))

    # ---------------- UC.008 Thanh toán & lập phiếu thu
    @app.route("/thanhtoan/<int:mapd>", methods=["GET", "POST"])
    @login_required("TiepTan")
    def thanhtoan(mapd):
        db = get_db()
        b = compute_bill(db, mapd)
        if b["pd"]["TrangThai"] == "Đã thanh toán":
            flash_msg("MS.TT.003")
            return redirect(url_for("luutru"))
        if request.method == "POST":
            if b["chua_kiem_tra"] or b["pd"]["TrangThai"] == "Đang ở":            # BR.TT.004
                flash_msg("MS.TT.002", phong=", ".join(b["chua_kiem_tra"]) or "của khách")
            elif b["tong"] <= 0:
                flash_msg("MS.TT.003")
            else:
                try:
                    dua = float(request.form.get("TienKhachDua") or 0)
                except ValueError:
                    dua = 0
                if dua < b["tong"]:                                                   # BR.TT.005
                    flash_msg("MS.TT.004", dua=money(dua), tong=money(b["tong"]))
                else:
                    shift = open_shift(db, g.user["MaNV"])
                    parts = [f"Phiếu đến #{mapd}"]
                    if b["bk"] and b["tien_dv"]:
                        parts.append(f"Bảng kê #{b['bk']['MaBK']}")
                    parts += [f"Hóa đơn tiệc #{h['MaHD']}" for h in b["tiec"]]
                    cur = db.execute(
                        "INSERT INTO PHIEUTHU(MaKH,MaNV,MaCa,NgayThu,LyDo,TienPhong,TienDichVu,TienTiec,TienDenBu,TongTien,TienKhachDua) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (b["pd"]["MaKH"], g.user["MaNV"], shift["MaCa"] if shift else None, now_str(),
                         "Thu tiền " + ", ".join(parts), b["tien_phong"], b["tien_dv"], b["tien_tiec"], b["den_bu"],
                         b["tong"], dua))
                    mapt = cur.lastrowid
                    db.execute("INSERT INTO CT_PHIEUTHU VALUES (?,?,?,?)", (mapt, "PD", mapd, b["tien_phong"] + b["den_bu"]))
                    if b["bk"] and b["tien_dv"]:
                        db.execute("INSERT INTO CT_PHIEUTHU VALUES (?,?,?,?)", (mapt, "BK", b["bk"]["MaBK"], b["tien_dv"]))
                    for h in b["tiec"]:
                        db.execute("INSERT INTO CT_PHIEUTHU VALUES (?,?,?,?)", (mapt, "HD", h["MaHD"], h["TongTien"]))
                        db.execute("UPDATE HOADONTIEC SET TrangThai=N'Đã thanh toán' WHERE MaHD=?", (h["MaHD"],))
                    db.execute("UPDATE CT_PHIEUDEN SET NgayTraThucTe=? WHERE MaPD=?", (today().isoformat(), mapd))
                    db.execute("UPDATE PHONG SET TrangThai=N'Trống' WHERE MaPhong IN (SELECT MaPhong FROM CT_PHIEUDEN WHERE MaPD=?)", (mapd,))
                    db.execute("UPDATE PHIEUDEN SET TrangThai=N'Đã thanh toán', DaTraGiayTo=1 WHERE MaPD=?", (mapd,))   # BR.TT.007
                    db.commit()
                    flash_msg("MS.TT.001", id=mapt, giay_to=f"{b['pd']['LoaiGiayToGiu']} {b['pd']['SoGiayToGiu']}")
                    return redirect(url_for("phieuthu_view", mapt=mapt))
        return render_template("thanhtoan.html", b=b)

    @app.route("/phieuthu/<int:mapt>")
    @login_required("TiepTan", "ThuQuy")
    def phieuthu_view(mapt):
        db = get_db()
        pt = db.execute("SELECT p.*, k.HoTen, k.SDT, n.HoTen NV FROM PHIEUTHU p JOIN KHACHHANG k ON p.MaKH=k.MaKH "
                        "JOIN NHANVIEN n ON p.MaNV=n.MaNV WHERE MaPT=?", (mapt,)).fetchone()
        if not pt:
            abort(404)
        ct = db.execute("SELECT * FROM CT_PHIEUTHU WHERE MaPT=? ORDER BY CASE LoaiChungTu WHEN 'PD' THEN 1 WHEN 'BK' THEN 2 ELSE 3 END", (mapt,)).fetchall()
        return render_template("phieuthu.html", pt=pt, ct=ct)

    # ---------------- UC.009 Giao ca & nộp tiền
    @app.route("/giaoca", methods=["GET", "POST"])
    @login_required("TiepTan")
    def giaoca():
        db = get_db()
        shift = open_shift(db, g.user["MaNV"])
        if not shift:
            flash_msg("MS.GC.004")
            return redirect(url_for("index"))
        receipts = db.execute("SELECT p.*, k.HoTen FROM PHIEUTHU p JOIN KHACHHANG k ON p.MaKH=k.MaKH WHERE MaCa=?",
                              (shift["MaCa"],)).fetchall()
        tong = sum(r["TongTien"] for r in receipts)                        # BR.GC.002
        pending = {
            "luutru": db.execute("SELECT COUNT(*) FROM PHIEUDEN WHERE TrangThai<>N'Đã thanh toán'").fetchone()[0],
            "tiec": db.execute("SELECT COUNT(*) FROM HOADONTIEC WHERE TrangThai=N'Chưa thanh toán'").fetchone()[0],
            "den": db.execute("SELECT COUNT(*) FROM PHIEUDATCHO WHERE TrangThai=N'Đã đặt' AND NgayDen<=?",
                              (today().isoformat(),)).fetchone()[0],
        }
        staff = db.execute("SELECT * FROM NHANVIEN WHERE VaiTro='TiepTan' AND MaNV<>?", (g.user["MaNV"],)).fetchall()
        if request.method == "POST":
            nhan = request.form.get("MaNVNhanCa")
            if not nhan:                                                       # BR.GC.003
                flash_msg("MS.GC.002")
            else:
                db.execute("UPDATE CALAMVIEC SET KetThuc=?, TongTienMat=?, MaNVNhanCa=?, GhiChuBanGiao=?, TrangThai=N'Đã kết ca' "
                           "WHERE MaCa=?", (now_str(), tong, nhan, request.form.get("GhiChu"), shift["MaCa"]))
                db.commit()
                flash_msg("MS.GC.001", id=shift["MaCa"], tien=money(tong))
                return redirect(url_for("logout"))
        return render_template("giaoca.html", shift=shift, receipts=receipts, tong=tong, pending=pending, staff=staff)

    @app.route("/thuquy", methods=["GET"])
    @login_required("ThuQuy")
    def thuquy():
        rows = get_db().execute("SELECT c.*, n.HoTen, m.HoTen NguoiNhan FROM CALAMVIEC c JOIN NHANVIEN n ON c.MaNV=n.MaNV "
                                "LEFT JOIN NHANVIEN m ON c.MaNVNhanCa=m.MaNV WHERE c.TrangThai<>N'Đang mở' "
                                "ORDER BY c.TrangThai, c.MaCa DESC").fetchall()
        return render_template("thuquy.html", rows=rows)

    @app.route("/thuquy/<int:maca>", methods=["POST"])
    @login_required("ThuQuy")
    def thuquy_confirm(maca):
        db = get_db()
        c = db.execute("SELECT * FROM CALAMVIEC WHERE MaCa=? AND TrangThai=N'Đã kết ca'", (maca,)).fetchone()
        if c:
            db.execute("UPDATE CALAMVIEC SET TrangThai=N'Đã nộp quỹ', MaThuQuy=?, ThoiGianNop=? WHERE MaCa=?",
                       (g.user["MaNV"], now_str(), maca))
            db.commit()
            flash_msg("MS.GC.003", id=maca, tien=money(c["TongTienMat"]))
        return redirect(url_for("thuquy"))

    # ---------------- UC.010 Quản lý danh mục (generic CRUD)
    CATALOG = {
        "phong": dict(title="Phòng", table="PHONG", key="MaPhong", order="MaPhong",
                      fields=[("MaPhong", "Số phòng", "text"), ("MaLoai", "Loại phòng", "loai"), ("Tang", "Tầng", "int"),
                              ("ViTri", "Vị trí", "text"), ("TienNghi", "Tiện nghi", "text"),
                              ("GiaPhong", "Giá/đêm", "money"), ("TrangThai", "Trạng thái", "trangthai")],
                      refs=[("CT_DATCHO", "MaPhong"), ("CT_PHIEUDEN", "MaPhong")]),
        "dichvu": dict(title="Dịch vụ", table="DICHVU", key="MaDV", order="MaDV",
                       fields=[("MaDV", "Mã DV", "text"), ("TenDV", "Tên dịch vụ", "text"),
                               ("DonViTinh", "Đơn vị tính", "text"), ("DonGia", "Đơn giá", "money")],
                       refs=[("CT_BANGKE", "MaDV")]),
        "monan": dict(title="Món ăn", table="MONAN", key="MaMon", order="LoaiMon, MaMon",
                      fields=[("MaMon", "Mã món", "text"), ("TenMon", "Tên món", "text"), ("LoaiMon", "Loại", "text"),
                              ("DonGiaThamKhao", "Đơn giá tham khảo", "money")],
                      refs=[("CT_HOADONTIEC", "MaMon")]),
        "nhanvien": dict(title="Nhân viên", table="NHANVIEN", key="MaNV", order="MaNV",
                         fields=[("MaNV", "Mã NV", "text"), ("HoTen", "Họ tên", "text"), ("VaiTro", "Vai trò", "role"),
                                 ("SDT", "SĐT", "text"), ("TenDangNhap", "Tên đăng nhập", "text"),
                                 ("TrangThai", "Trạng thái", "nvstatus")],
                         refs=[("PHIEUDATCHO", "MaNV"), ("PHIEUDEN", "MaNV"), ("PHIEUTHU", "MaNV"),
                               ("HOADONTIEC", "MaNV"), ("BANGKEDV", "MaNV"), ("CT_PHIEUDEN", "MaNVKiemTra"),
                               ("CALAMVIEC", "MaNV"), ("CALAMVIEC", "MaNVNhanCa"), ("CALAMVIEC", "MaThuQuy")]),
    }

    @app.route("/danhmuc/<loai>", methods=["GET", "POST"])
    @login_required("QuanLy")
    def danhmuc(loai):
        cfg = CATALOG.get(loai) or abort(404)
        db = get_db()
        edit_key = request.args.get("sua")
        edit = db.execute(f"SELECT * FROM {cfg['table']} WHERE {cfg['key']}=?", (edit_key,)).fetchone() if edit_key else None
        if request.method == "POST":
            action = request.form.get("action")
            key = request.form.get(cfg["key"], "").strip()
            if action == "delete":
                used = any(db.execute(f"SELECT COUNT(*) FROM {t} WHERE {c}=?", (key,)).fetchone()[0] > 0
                           for t, c in cfg["refs"])
                if used:                                                       # BR.DM.003
                    flash_msg("MS.DM.005")
                else:
                    db.execute(f"DELETE FROM {cfg['table']} WHERE {cfg['key']}=?", (key,))
                    db.commit()
                    flash_msg("MS.DM.003", doi_tuong=cfg["title"].lower())
                return redirect(url_for("danhmuc", loai=loai))
            vals = {}
            ok = True
            for name, _, typ in cfg["fields"]:
                v = request.form.get(name, "").strip()
                if typ in ("money", "int"):
                    try:
                        v = float(v) if typ == "money" else int(v)
                        ok = ok and v > 0                                      # BR.DM.002
                    except ValueError:
                        ok = False
                elif name in (cfg["key"], "TenDV", "TenMon", "HoTen", "TenDangNhap") and not v:
                    ok = False                                                 # BR.DM.001
                vals[name] = v
            if not ok:
                flash_msg("MS.DM.006")
                return render_template("danhmuc.html", cfg=cfg, loai=loai, rows=_rows(db, cfg), edit=vals,
                                       loais=db.execute("SELECT * FROM LOAIPHONG").fetchall(), is_new=(action == "add"))
            cols = list(vals)
            if action == "add":
                if db.execute(f"SELECT 1 FROM {cfg['table']} WHERE {cfg['key']}=?", (key,)).fetchone():
                    flash_msg("MS.DM.004", ma=key)                             # BR.DM.004
                    return render_template("danhmuc.html", cfg=cfg, loai=loai, rows=_rows(db, cfg), edit=vals,
                                           loais=db.execute("SELECT * FROM LOAIPHONG").fetchall(), is_new=True)
                if loai == "nhanvien":
                    cols.append("MatKhau")
                    vals["MatKhau"] = generate_password_hash("123456")
                db.execute(f"INSERT INTO {cfg['table']}({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                           [vals[c] for c in cols])
                flash_msg("MS.DM.001", doi_tuong=cfg["title"].lower())
            else:
                sets = ",".join(f"{c}=?" for c in cols if c != cfg["key"])
                extra = ", SoLanSai=0" if loai == "nhanvien" else ""
                db.execute(f"UPDATE {cfg['table']} SET {sets}{extra} WHERE {cfg['key']}=?",
                           [vals[c] for c in cols if c != cfg["key"]] + [key])
                flash_msg("MS.DM.002", doi_tuong=cfg["title"].lower())
            db.commit()
            return redirect(url_for("danhmuc", loai=loai))
        return render_template("danhmuc.html", cfg=cfg, loai=loai, rows=_rows(db, cfg), edit=edit,
                               loais=db.execute("SELECT * FROM LOAIPHONG").fetchall(), is_new=edit is None)

    def _rows(db, cfg):
        return db.execute(f"SELECT * FROM {cfg['table']} ORDER BY {cfg['order']}").fetchall()

    # ---------------- UC.011 Báo cáo thống kê
    @app.route("/baocao")
    @login_required("QuanLy")
    def baocao():
        db = get_db()
        tu = request.args.get("tu") or (today() - timedelta(days=30)).isoformat()
        den = request.args.get("den") or today().isoformat()
        if not parse_date(tu):
            tu = (today() - timedelta(days=30)).isoformat()
        if not parse_date(den):
            den = today().isoformat()
        if parse_date(tu) > parse_date(den):                                          # BR.BC.001
            flash_msg("MS.BC.001")
            tu, den = den, tu
        dt = db.execute("SELECT COUNT(*) AS n, COALESCE(SUM(TienPhong),0) AS phong, COALESCE(SUM(TienDichVu),0) AS dv, "
                        "COALESCE(SUM(TienTiec),0) AS tiec, COALESCE(SUM(TienDenBu),0) AS denbu, "
                        "COALESCE(SUM(TongTien),0) AS tong "
                        "FROM PHIEUTHU WHERE CAST(NgayThu AS DATE) BETWEEN ? AND ?", (tu, den)).fetchone()
        if dt["n"] == 0:
            flash_msg("MS.BC.002")
        theo_ngay = db.execute("SELECT CAST(NgayThu AS DATE) AS ngay, SUM(TongTien) AS tong FROM PHIEUTHU "
                               "WHERE CAST(NgayThu AS DATE) BETWEEN ? AND ? GROUP BY CAST(NgayThu AS DATE) "
                               "ORDER BY ngay", (tu, den)).fetchall()
        cong_suat = db.execute("SELECT l.Hang, COUNT(*) AS tong, "
                               "SUM(CASE WHEN p.TrangThai IN (N'Đang ở',N'Chờ kiểm tra') THEN 1 ELSE 0 END) AS dang_dung "
                               "FROM PHONG p JOIN LOAIPHONG l ON p.MaLoai=l.MaLoai GROUP BY l.Hang").fetchall()
        cong_no = db.execute("SELECT h.MaHD, k.HoTen, h.ThoiGianToChuc, h.TongTien FROM HOADONTIEC h JOIN KHACHHANG k "
                             "ON h.MaKH=k.MaKH WHERE h.TrangThai=N'Chưa thanh toán'").fetchall()
        dv_top = db.execute("SELECT d.TenDV, SUM(c.SoLuong) AS sl, SUM(c.ThanhTien) AS tien FROM CT_BANGKE c JOIN DICHVU d "
                            "ON c.MaDV=d.MaDV WHERE CAST(c.ThoiDiem AS DATE) BETWEEN ? AND ? GROUP BY d.MaDV, d.TenDV "
                            "ORDER BY tien DESC", (tu, den)).fetchall()
        return render_template("baocao.html", tu=tu, den=den, dt=dt, theo_ngay=theo_ngay, cong_suat=cong_suat,
                               cong_no=cong_no, dv_top=dv_top)


app = create_app()

if __name__ == "__main__":
    import sys
    first_run = os.environ.get("WERKZEUG_RUN_MAIN") != "true"   # chế độ debug khởi động 2 lần, chỉ kiểm tra 1 lần
    if app.config["DB_ENGINE"] == "mssql" and first_run:
        try:
            conn = mssql_conn_str(app.config)
        except (ImportError, RuntimeError) as e:
            sys.exit(f"LỖI - {e}\n=> Chạy: pip install -r requirements.txt và cài ODBC Driver 17/18 for SQL Server.")
        print("Kết nối:", conn.split(";PWD=")[0])
        if "--reset" in sys.argv:
            try:
                init_mssql(conn)
                print("Đã tạo lại 17 bảng và dữ liệu mẫu trên SQL Server.")
            except Exception as e:  # noqa: BLE001
                sys.exit(f"LỖI khi tạo lại dữ liệu: {e}")
        ok, info = check_mssql(conn)
        print(("OK - " if ok else "LỖI - ") + info)
        if not ok:
            sys.exit(1)
    elif app.config["DB_ENGINE"] == "sqlite" and "--reset" in sys.argv and first_run:
        init_db(app.config["DATABASE"])
        print("Đã khởi tạo lại CSDL mẫu (SQLite).")
    app.run(debug=True, port=5000)

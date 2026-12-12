# -*- coding: utf-8 -*-
"""Kịch bản kiểm thử (Test Cases) cho 3 luồng chính + chức năng cơ bản.
Chạy:  python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402
from db import init_db  # noqa: E402

D = lambda k: (date.today() + timedelta(days=k)).isoformat()


class Base(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(self.path)
        self.app = create_app({"DATABASE": self.path, "TESTING": True, "DB_ENGINE": "sqlite"})
        self.c = self.app.test_client()

    def tearDown(self):
        os.remove(self.path)

    def login(self, u="tieptan1", p="123456"):
        return self.c.post("/login", data={"username": u, "password": p}, follow_redirects=True)

    def text(self, r):
        return r.get_data(as_text=True)

    def q(self, sql, *a):
        import sqlite3
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        rows = con.execute(sql, a).fetchall()
        con.close()
        return rows


class TestDangNhap(Base):
    def test_TC01_dang_nhap_thanh_cong(self):
        self.assertIn("MS.DN.001", self.text(self.login()))

    def test_TC02_sai_mat_khau(self):
        self.assertIn("MS.DN.003", self.text(self.login(p="sai")))

    def test_TC03_khoa_sau_5_lan(self):
        for _ in range(5):
            r = self.login(p="sai")
        self.assertIn("MS.DN.004", self.text(r))
        self.assertIn("MS.DN.004", self.text(self.login()))   # đúng mật khẩu vẫn bị khóa

    def test_TC04_phan_quyen(self):
        self.login("phucvu1")
        r = self.c.get("/datcho", follow_redirects=True)
        self.assertIn("MS.DN.005", self.text(r))


class TestLuong1DatChoNhanPhong(Base):
    def form(self, **kw):
        f = dict(HoTen="Phạm Thị Dung", SDT="0911222333", Email="dung@gmail.com", NgayDen=D(1), NgayDi=D(3),
                 SoNguoi="2", Hang="Hạng sang", action="save", phong=["202"])
        f.update(kw)
        return f

    def test_TC05_lap_phieu_dat_cho(self):
        self.login()
        r = self.c.post("/datcho/moi", data=self.form(), follow_redirects=True)
        self.assertIn("MS.DC.001", self.text(r))
        self.assertEqual(len(self.q("SELECT * FROM CT_DATCHO WHERE MaPhong='202'")), 1)

    def test_TC06_thieu_thong_tin(self):
        self.login()
        self.assertIn("MS.DC.002", self.text(self.c.post("/datcho/moi", data=self.form(HoTen=""))))

    def test_TC07_ngay_khong_hop_le(self):
        self.login()
        self.assertIn("MS.DC.003", self.text(self.c.post("/datcho/moi", data=self.form(NgayDen=D(3), NgayDi=D(2)))))

    def test_TC08_sdt_sai_dinh_dang(self):
        self.login()
        self.assertIn("MS.DC.010", self.text(self.c.post("/datcho/moi", data=self.form(SDT="12345"))))

    def test_TC09_trung_lich_phong_da_giu(self):
        self.login()
        # phòng 201 đã được phiếu #1 giữ từ hôm nay đến +3 → không còn trong danh sách phòng trống
        r = self.c.post("/datcho/moi", data=self.form(NgayDen=D(0), NgayDi=D(2), phong=["201"]))
        self.assertIn("MS.LT.008", self.text(r))

    def test_TC10_vuot_suc_chua(self):
        self.login()
        r = self.c.post("/datcho/moi", data=self.form(SoNguoi="5"))
        self.assertIn("MS.DC.005", self.text(r))

    def test_TC11_huy_dat_cho(self):
        self.login()
        self.assertIn("MS.DC.008", self.text(self.c.post("/datcho/2/huy", follow_redirects=True)))
        self.assertIn("MS.DC.009", self.text(self.c.post("/datcho/2/huy", follow_redirects=True)))

    def test_TC12_nhan_phong_theo_dat_cho(self):
        self.login()
        r = self.c.post("/nhanphong/datcho/1", data=dict(HoTen="Nguyễn Văn An", SDT="0912345678", LoaiGiayTo="CCCD",
                        SoGiayTo="079201001234", NgayDi=D(3), SoNguoi="2", phong=["201"], action="save"),
                        follow_redirects=True)
        self.assertIn("MS.LT.001", self.text(r))
        self.assertEqual(self.q("SELECT TrangThai FROM PHONG WHERE MaPhong='201'")[0][0], "Đang ở")
        self.assertEqual(self.q("SELECT TrangThai FROM PHIEUDATCHO WHERE MaDC=1")[0][0], "Đã nhận phòng")

    def test_TC13_nhan_phong_thieu_giay_to(self):
        self.login()
        r = self.c.post("/nhanphong/vanglai", data=dict(HoTen="Khách A", SDT="0911000111", LoaiGiayTo="CCCD", SoGiayTo="",
                        NgayDi=D(1), phong=["103"], action="save"))
        self.assertIn("MS.LT.003", self.text(r))

    def test_TC14_tra_cuu_khong_co_dat_cho(self):
        self.login()
        self.assertIn("MS.LT.002", self.text(self.c.get("/nhanphong?q=KhongTonTai", follow_redirects=True)))


class TestLuong2DichVuTiec(Base):
    def test_TC15_them_dich_vu(self):
        self.login()
        r = self.c.post("/luutru/1/dichvu", data=dict(MaDV="DV01", SoLuong="2"), follow_redirects=True)
        self.assertIn("MS.DV.001", self.text(r))
        self.assertEqual(len(self.q("SELECT * FROM CT_BANGKE WHERE MaBK=1")), 3)

    def test_TC16_so_luong_khong_hop_le(self):
        self.login()
        self.assertIn("MS.DV.003", self.text(self.c.post("/luutru/1/dichvu", data=dict(MaDV="DV01", SoLuong="0"),
                                                         follow_redirects=True)))

    def test_TC17_lap_hoa_don_tiec(self):
        self.login()
        tg = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT18:00")
        r = self.c.post("/tiec/moi", data={"MaKH": "1", "ThoiGianToChuc": tg, "SoKhach": "20", "sl_MA06": "3",
                                           "gia_MA06": "500000", "sl_MA10": "2", "gia_MA10": "400000"},
                        follow_redirects=True)
        self.assertIn("MS.DT.001", self.text(r))
        self.assertEqual(self.q("SELECT TongTien FROM HOADONTIEC WHERE MaHD=2")[0][0], 2300000)

    def test_TC18_hoa_don_khong_co_mon(self):
        self.login()
        tg = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT18:00")
        self.assertIn("MS.DT.002", self.text(self.c.post("/tiec/moi", data={"MaKH": "1", "ThoiGianToChuc": tg, "SoKhach": "5"})))

    def test_TC19_thoi_gian_tiec_qua_khu(self):
        self.login()
        tg = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT18:00")
        self.assertIn("MS.DT.004", self.text(self.c.post("/tiec/moi", data={"MaKH": "1", "ThoiGianToChuc": tg, "SoKhach": "5",
                                                                           "sl_MA01": "1", "gia_MA01": "100000"})))


class TestLuong3TraPhongThanhToan(Base):
    def test_TC20_chua_kiem_tra_khong_thanh_toan(self):
        self.login()
        self.c.post("/luutru/2/traphong")
        r = self.c.post("/thanhtoan/2", data={"TienKhachDua": "99999999"})
        self.assertIn("MS.TT.002", self.text(r))

    def test_TC21_quy_trinh_tra_phong_day_du(self):
        self.login()
        self.c.post("/luutru/2/traphong")
        self.c.get("/logout")
        self.login("phucvu1")
        r = self.c.post("/kiemtra/2/203", data={"TinhTrang": "Vỡ 1 ly thủy tinh", "TienDenBu": "50000"}, follow_redirects=True)
        self.assertIn("MS.LT.005", self.text(r))
        self.c.get("/logout")
        self.login()
        # Tiền phòng 3 đêm × 1.200.000 + DV 665.000 + tiệc 1.400.000 + đền bù 50.000 = 5.715.000
        r = self.c.post("/thanhtoan/2", data={"TienKhachDua": "5000000"})
        self.assertIn("MS.TT.004", self.text(r))
        r = self.c.post("/thanhtoan/2", data={"TienKhachDua": "6000000"}, follow_redirects=True)
        self.assertIn("MS.TT.001", self.text(r))
        pt = self.q("SELECT * FROM PHIEUTHU ORDER BY MaPT DESC LIMIT 1")[0]
        self.assertEqual(pt["TongTien"], 5715000)
        self.assertEqual(self.q("SELECT TrangThai FROM PHONG WHERE MaPhong='203'")[0][0], "Trống")
        self.assertEqual(self.q("SELECT TrangThai FROM HOADONTIEC WHERE MaHD=1")[0][0], "Đã thanh toán")
        self.assertEqual(self.q("SELECT DaTraGiayTo FROM PHIEUDEN WHERE MaPD=2")[0][0], 1)

    def test_TC22_den_bu_khong_mo_ta(self):
        self.login()
        self.c.post("/luutru/2/traphong")
        self.c.get("/logout")
        self.login("phucvu1")
        self.assertIn("MS.LT.006", self.text(self.c.post("/kiemtra/2/203", data={"TinhTrang": "", "TienDenBu": "50000"},
                                                         follow_redirects=True)))

    def test_TC23_giao_ca_va_thu_quy(self):
        self.login()
        self.assertIn("MS.GC.002", self.text(self.c.post("/giaoca", data={})))
        r = self.c.post("/giaoca", data={"MaNVNhanCa": "NV02", "GhiChu": "OK"}, follow_redirects=True)
        self.assertIn("MS.GC.001", self.text(r))
        self.login("thuquy")
        r = self.c.post("/thuquy/1", follow_redirects=True)
        self.assertIn("MS.GC.003", self.text(r))


class TestDanhMucBaoCao(Base):
    def test_TC24_them_phong_trung_ma(self):
        self.login("quanly")
        r = self.c.post("/danhmuc/phong", data=dict(action="add", MaPhong="101", MaLoai="BD-DON", Tang="1",
                                                     GiaPhong="400000", TrangThai="Trống"))
        self.assertIn("MS.DM.004", self.text(r))

    def test_TC25_xoa_dich_vu_dang_dung(self):
        self.login("quanly")
        r = self.c.post("/danhmuc/dichvu", data=dict(action="delete", MaDV="DV01"), follow_redirects=True)
        self.assertIn("MS.DM.005", self.text(r))

    def test_TC26_bao_cao(self):
        self.login("quanly")
        r = self.c.get(f"/baocao?tu={D(-7)}&den={D(0)}")
        self.assertIn("3.600.000", self.text(r))


if __name__ == "__main__":
    unittest.main(verbosity=2)

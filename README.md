# Paradis – Hệ thống quản lý nhà hàng – khách sạn (Nhóm 4)

Web Python/Flask, dữ liệu lưu trên **SQL Server 2022** (CSDL `ParadisDB`, 17 bảng, 27 khóa ngoại).

## Cần cài trước

- SQL Server 2022 (Express hoặc Developer) và SQL Server Management Studio (SSMS)
- Python 3.10 trở lên
- Microsoft ODBC Driver 17 hoặc 18 for SQL Server (SQL Server 2022 thường đã có sẵn bản 17)

## Chạy chương trình

1. Mở SSMS, chọn **File → Open → File…**, mở `sql/ParadisDB_SQLServer.sql`, bấm **Execute** (F5).
   Script tạo CSDL `ParadisDB`, 17 bảng và dữ liệu mẫu. Chạy lại bao nhiêu lần cũng được.
2. Mở `db_config.py`, sửa `MSSQL_SERVER` cho giống ô **Server name** trong SSMS
   (ví dụ `"."`, `"localhost"` hoặc `r".\SQLEXPRESS"`).
   - Đăng nhập SSMS bằng Windows Authentication: để `MSSQL_TRUSTED = True`.
   - Đăng nhập bằng tài khoản `sa`: đặt `MSSQL_TRUSTED = False`, điền `MSSQL_USER` và `MSSQL_PASSWORD`.
3. Mở Terminal tại thư mục `paradis` (thư mục chứa file này), chạy:

```
pip install -r requirements.txt
python app.py
```

4. Màn hình in ra dòng `OK - ... CSDL ParadisDB` là kết nối thành công.
   Mở trình duyệt vào http://127.0.0.1:5000

Tạo lại dữ liệu mẫu (ngày của dữ liệu mẫu tính theo ngày chạy lệnh):

```
python app.py --reset
```

Dừng chương trình: bấm `Ctrl + C` trong Terminal.

## Tài khoản demo (mật khẩu đều là `123456`)

| Tài khoản | Vai trò |
|---|---|
| tieptan1, tieptan2 | Nhân viên tiếp tân |
| phucvu1 | Nhân viên phục vụ (kiểm tra phòng, xem phiếu tiệc) |
| thuquy | Thủ quỹ (nhận tiền cuối ca) |
| quanly | Quản lý (toàn quyền, danh mục, báo cáo) |

## Ba luồng nghiệp vụ chính

1. **Đặt chỗ → Nhận phòng:** lập phiếu đặt chỗ, kiểm tra phòng trống; nhận phòng theo phiếu đặt chỗ hoặc khách vãng lai, tạm giữ giấy tờ, lập phiếu đến.
2. **Dịch vụ và đặt tiệc:** ghi dịch vụ vào bảng kê của khách; lập hóa đơn tiệc với đơn giá thỏa thuận, in bản sao cho nhà hàng.
3. **Trả phòng → Thanh toán → Giao ca:** nhân viên phục vụ kiểm tra phòng, ghi đền bù; tiếp tân tổng hợp khoản phải thu, lập phiếu thu 2 liên, trả giấy tờ; kết ca và thủ quỹ xác nhận nhận tiền.

## Kiểm thử tự động

26 test case chạy trên một CSDL SQLite tạm, không cần SQL Server:

```
python -m unittest discover -s tests -v
```

## Cấu trúc thư mục

| Đường dẫn | Nội dung |
|---|---|
| `app.py` | Controller: các route Flask, phân quyền, nghiệp vụ (`available_rooms()`, `compute_bill()`) |
| `db.py`, `db_config.py` | Kết nối SQL Server qua pyodbc; cấu hình máy chủ |
| `messages.py` | Danh mục thông báo MS (khớp file Message List) |
| `sql/ParadisDB_SQLServer.sql` | Script T-SQL tạo CSDL và dữ liệu mẫu |
| `schema.sql` | Lược đồ SQLite dùng cho bộ kiểm thử |
| `templates/`, `static/` | Giao diện (Jinja2, CSS) |
| `tests/test_flows.py` | 26 test case |

## Lỗi thường gặp

| Thông báo | Cách sửa |
|---|---|
| `can't open file 'app.py'` / không thấy `requirements.txt` | Terminal chưa ở thư mục `paradis`: chạy `cd paradis` |
| `Cannot open database "ParadisDB"` | Chưa chạy script ở bước 1, hoặc gõ sai `MSSQL_DATABASE` |
| `Login failed for user ...` | Sai cách đăng nhập: xem lại `MSSQL_TRUSTED`, `MSSQL_USER`, `MSSQL_PASSWORD` |
| `server was not found` / `Login timeout expired` | Sai tên server hoặc dịch vụ SQL Server chưa chạy (SQL Server Configuration Manager → SQL Server Services) |
| `Data source name not found` | Cài Microsoft ODBC Driver 18 for SQL Server |
| `No module named 'pyodbc'` hoặc `'flask'` | Chạy `pip install -r requirements.txt` |

# -*- coding: utf-8 -*-
"""Cấu hình kết nối cơ sở dữ liệu của Paradis.

Sửa các giá trị bên dưới cho đúng máy của bạn rồi chạy:  python app.py
(Có thể ghi đè bằng biến môi trường cùng tên có tiền tố PARADIS_, vd PARADIS_MSSQL_SERVER)
"""

# "mssql"  = SQL Server 2022 (CSDL ParadisDB tạo bằng sql/ParadisDB_SQLServer.sql)
# "sqlite" = file paradis.db như bản cũ (không cần cài SQL Server)
DB_ENGINE = "mssql"

# Tên máy chủ: chép đúng ô "Server name" bạn dùng khi đăng nhập SSMS.
#   Bản Developer/Standard cài mặc định : "."  hoặc "localhost"
#   Bản Express                          : r".\SQLEXPRESS"
#   Instance có tên khác                 : r"TEN-MAY\TEN_INSTANCE"
MSSQL_SERVER = "."

MSSQL_DATABASE = "ParadisDB"

# Để "auto" thì chương trình tự chọn driver mới nhất đã cài
# ("ODBC Driver 18 for SQL Server" hoặc "ODBC Driver 17 for SQL Server").
MSSQL_DRIVER = "auto"

# True  = Windows Authentication (giống khi đăng nhập SSMS bằng tài khoản Windows)
# False = SQL Server Authentication, dùng MSSQL_USER / MSSQL_PASSWORD bên dưới
MSSQL_TRUSTED = True
MSSQL_USER = "sa"
MSSQL_PASSWORD = ""

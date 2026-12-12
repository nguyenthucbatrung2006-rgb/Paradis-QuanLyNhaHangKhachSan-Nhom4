# -*- coding: utf-8 -*-
"""Danh mục thông báo (Message List) của hệ thống Paradis.
Mỗi mã thông báo khớp với file Nhom4-MessageList-ver1.0.xlsx.
Cấu trúc: MÃ: (Loại, Mô tả ngắn, Nội dung tiếng Việt, Nội dung tiếng Anh)
"""

MODULES = [
    # (Mã module, Tên EN, Tên VI, Use case)
    ("DN", "Authentication", "Đăng nhập & Phân quyền", "UC.001"),
    ("DC", "Manage Reservation", "Quản lý đặt chỗ", "UC.002\nUC.003"),
    ("LT", "Manage Stay", "Quản lý lưu trú", "UC.004\nUC.007"),
    ("DV", "Manage Service", "Quản lý dịch vụ", "UC.005"),
    ("DT", "Manage Banquet", "Quản lý đặt tiệc", "UC.006"),
    ("TT", "Manage Payment", "Quản lý thanh toán", "UC.008"),
    ("GC", "Shift Handover", "Giao ca & Nộp tiền", "UC.009"),
    ("DM", "Manage Catalog", "Quản lý danh mục", "UC.010"),
    ("BC", "Report", "Báo cáo thống kê", "UC.011"),
]

MESSAGES = {
    # ---- Đăng nhập
    "MS.DN.001": ("Thông báo", "Đăng nhập thành công", "Đăng nhập thành công. Xin chào {name}!", "Login successful. Welcome {name}!"),
    "MS.DN.002": ("Lỗi", "Chưa nhập tên đăng nhập/mật khẩu", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.", "Please enter both username and password."),
    "MS.DN.003": ("Lỗi", "Sai thông tin đăng nhập", "Tên đăng nhập hoặc mật khẩu không đúng.", "Incorrect username or password."),
    "MS.DN.004": ("Lỗi", "Tài khoản bị khóa", "Tài khoản đã bị khóa do nhập sai mật khẩu 5 lần liên tiếp. Vui lòng liên hệ Quản lý.", "Account locked after 5 failed attempts. Please contact the manager."),
    "MS.DN.005": ("Lỗi", "Không đủ quyền truy cập", "Bạn không có quyền truy cập chức năng này.", "You do not have permission to access this function."),
    "MS.DN.006": ("Thông báo", "Đăng xuất", "Bạn đã đăng xuất khỏi hệ thống.", "You have been logged out."),
    # ---- Đặt chỗ
    "MS.DC.001": ("Thông báo", "Lập phiếu đặt chỗ thành công", "Lập phiếu đặt chỗ #{id} thành công. Đã giữ {n} phòng cho khách.", "Reservation #{id} created. {n} room(s) held."),
    "MS.DC.002": ("Lỗi", "Thông tin đặt chỗ chưa đầy đủ", "Thông tin nhập chưa đầy đủ. Vui lòng kiểm tra lại các trường bắt buộc (*).", "Required information is missing. Please check the fields marked (*)."),
    "MS.DC.003": ("Lỗi", "Ngày đến/ngày đi không hợp lệ", "Ngày đến phải từ hôm nay trở đi và ngày đi phải sau ngày đến.", "Arrival date must be today or later and departure must be after arrival."),
    "MS.DC.004": ("Lỗi", "Không còn phòng trống", "Không còn đủ phòng trống hạng \"{hang}\" trong thời gian đã chọn. Gợi ý khách liên hệ khách sạn khác: {goi_y}.", "Not enough \"{hang}\" rooms available. Suggested hotels: {goi_y}."),
    "MS.DC.005": ("Lỗi", "Vượt sức chứa", "Số người ({so_nguoi}) vượt quá sức chứa của {n} phòng đã chọn ({suc_chua} người).", "Number of guests exceeds the capacity of the selected rooms."),
    "MS.DC.006": ("Thông báo", "Cập nhật đặt chỗ thành công", "Cập nhật phiếu đặt chỗ #{id} thành công.", "Reservation #{id} updated."),
    "MS.DC.007": ("Khác", "Xác nhận hủy đặt chỗ", "Bạn có chắc chắn muốn hủy phiếu đặt chỗ này?", "Are you sure you want to cancel this reservation?"),
    "MS.DC.008": ("Thông báo", "Hủy đặt chỗ thành công", "Đã hủy phiếu đặt chỗ #{id}. Các phòng đã giữ được giải phóng.", "Reservation #{id} cancelled. Rooms released."),
    "MS.DC.009": ("Lỗi", "Không thể sửa/hủy", "Chỉ được điều chỉnh hoặc hủy phiếu đặt chỗ đang ở trạng thái \"Đã đặt\".", "Only reservations with status \"Booked\" can be modified or cancelled."),
    "MS.DC.010": ("Lỗi", "Sai định dạng", "Số điện thoại phải gồm 10 chữ số, bắt đầu bằng 0; email phải đúng định dạng.", "Phone must have 10 digits starting with 0; email must be valid."),
    # ---- Lưu trú
    "MS.LT.001": ("Thông báo", "Nhận phòng thành công", "Lập phiếu đến #{id} thành công. Giao chìa khóa phòng {phong} cho khách.", "Check-in #{id} completed. Hand over key(s) for room(s) {phong}."),
    "MS.LT.002": ("Lỗi", "Không tìm thấy đặt chỗ", "Không tìm thấy phiếu đặt chỗ hợp lệ với thông tin đã nhập. Vui lòng kiểm tra lại hoặc nhận phòng như khách vãng lai.", "No valid reservation found. Please re-check or proceed as walk-in."),
    "MS.LT.003": ("Lỗi", "Thiếu giấy tờ tạm giữ", "Vui lòng nhập loại và số giấy tờ tùy thân tạm giữ của khách.", "Please enter the type and number of the ID document kept."),
    "MS.LT.004": ("Lỗi", "Phòng không còn trống", "Phòng {phong} không còn trống. Vui lòng chọn phòng khác.", "Room {phong} is no longer available."),
    "MS.LT.005": ("Thông báo", "Ghi nhận kiểm tra phòng", "Đã ghi nhận kết quả kiểm tra phòng {phong}.", "Inspection result for room {phong} recorded."),
    "MS.LT.006": ("Lỗi", "Tiền đền bù không hợp lệ", "Tiền đền bù phải là số không âm; bắt buộc mô tả hư hại khi tiền đền bù > 0.", "Compensation must be non-negative; damage description is required when > 0."),
    "MS.LT.007": ("Thông báo", "Yêu cầu trả phòng", "Đã chuyển yêu cầu kiểm tra phòng xuống Bộ phận phục vụ.", "Room inspection request sent to housekeeping."),
    "MS.LT.008": ("Lỗi", "Chưa chọn phòng", "Vui lòng chọn ít nhất một phòng.", "Please select at least one room."),
    # ---- Dịch vụ
    "MS.DV.001": ("Thông báo", "Thêm dịch vụ thành công", "Đã ghi \"{dv}\" vào bảng kê #{id}.", "\"{dv}\" added to service list #{id}."),
    "MS.DV.002": ("Lỗi", "Khách không lưu trú", "Chỉ ghi nhận dịch vụ cho khách đang lưu trú.", "Services can only be recorded for staying guests."),
    "MS.DV.003": ("Lỗi", "Số lượng không hợp lệ", "Số lượng phải là số nguyên dương.", "Quantity must be a positive integer."),
    "MS.DV.004": ("Thông báo", "Xóa dòng dịch vụ", "Đã xóa dòng dịch vụ khỏi bảng kê.", "Service line removed."),
    # ---- Đặt tiệc
    "MS.DT.001": ("Thông báo", "Lập hóa đơn tiệc thành công", "Lập hóa đơn tiệc #{id} thành công. Đã gửi bản sao xuống Nhà hàng.", "Banquet invoice #{id} created and copy sent to the restaurant."),
    "MS.DT.002": ("Lỗi", "Hóa đơn chưa có món", "Hóa đơn tiệc phải có ít nhất một món.", "A banquet invoice must contain at least one dish."),
    "MS.DT.003": ("Lỗi", "Số lượng/đơn giá không hợp lệ", "Số lượng và đơn giá thỏa thuận phải lớn hơn 0.", "Quantity and agreed price must be greater than 0."),
    "MS.DT.004": ("Lỗi", "Thời gian tiệc không hợp lệ", "Thời gian tổ chức tiệc phải sau thời điểm hiện tại.", "Banquet time must be in the future."),
    "MS.DT.005": ("Thông báo", "Thanh toán hóa đơn tiệc", "Đã thanh toán hóa đơn tiệc #{id}, lập phiếu thu #{pt}.", "Banquet invoice #{id} paid, receipt #{pt} created."),
    "MS.DT.006": ("Lỗi", "Thông tin tiệc chưa đầy đủ", "Vui lòng chọn khách hàng, thời gian tổ chức và số khách.", "Please select customer, banquet time and number of guests."),
    # ---- Thanh toán
    "MS.TT.001": ("Thông báo", "Thanh toán thành công", "Thanh toán thành công. Đã lập phiếu thu #{id} (2 liên). Trả lại giấy tờ {giay_to} cho khách.", "Payment completed. Receipt #{id} (2 copies). Return ID {giay_to} to guest."),
    "MS.TT.002": ("Lỗi", "Phòng chưa kiểm tra", "Phòng {phong} chưa được Bộ phận phục vụ kiểm tra. Chưa thể thanh toán.", "Room {phong} has not been inspected yet."),
    "MS.TT.003": ("Lỗi", "Không có khoản phải thu", "Khách không có khoản nào cần thanh toán.", "There is nothing to pay."),
    "MS.TT.004": ("Lỗi", "Tiền khách đưa không đủ", "Số tiền khách đưa ({dua}) nhỏ hơn tổng phải thu ({tong}).", "Amount received is less than the total due."),
    # ---- Giao ca
    "MS.GC.001": ("Thông báo", "Kết ca thành công", "Kết ca #{id} thành công. Tổng tiền mặt cần nộp thủ quỹ: {tien}.", "Shift #{id} closed. Cash to hand over: {tien}."),
    "MS.GC.002": ("Lỗi", "Chưa chọn người nhận ca", "Vui lòng chọn nhân viên nhận ca.", "Please select the next-shift receptionist."),
    "MS.GC.003": ("Thông báo", "Thủ quỹ xác nhận", "Đã xác nhận nhận {tien} tiền mặt của ca #{id}.", "Cash {tien} for shift #{id} received."),
    "MS.GC.004": ("Lỗi", "Không có ca đang mở", "Bạn không có ca làm việc đang mở.", "You have no open shift."),
    # ---- Danh mục
    "MS.DM.001": ("Thông báo", "Thêm thành công", "Thêm {doi_tuong} thành công.", "{doi_tuong} added."),
    "MS.DM.002": ("Thông báo", "Cập nhật thành công", "Cập nhật {doi_tuong} thành công.", "{doi_tuong} updated."),
    "MS.DM.003": ("Thông báo", "Xóa thành công", "Xóa {doi_tuong} thành công.", "{doi_tuong} deleted."),
    "MS.DM.004": ("Lỗi", "Mã đã tồn tại", "Mã \"{ma}\" đã tồn tại. Vui lòng nhập mã khác.", "Code \"{ma}\" already exists."),
    "MS.DM.005": ("Lỗi", "Không thể xóa", "Không thể xóa vì dữ liệu đang được sử dụng trong chứng từ.", "Cannot delete: record is referenced by documents."),
    "MS.DM.006": ("Lỗi", "Dữ liệu không hợp lệ", "Thông tin chưa đầy đủ hoặc giá không hợp lệ (giá phải > 0).", "Missing information or invalid price (must be > 0)."),
    # ---- Báo cáo
    "MS.BC.001": ("Lỗi", "Khoảng ngày không hợp lệ", "\"Từ ngày\" phải nhỏ hơn hoặc bằng \"Đến ngày\".", "\"From\" date must be on or before \"To\" date."),
    "MS.BC.002": ("Thông báo", "Không có dữ liệu", "Không có dữ liệu trong khoảng thời gian đã chọn.", "No data in the selected period."),
}


def msg(code, **kw):
    """Trả về (code, category, text) để hiển thị."""
    typ, _, vi, _ = MESSAGES[code]
    try:
        text = vi.format(**kw)
    except (KeyError, IndexError):
        text = vi
    cat = "error" if typ == "Lỗi" else ("info" if typ == "Khác" else "success")
    return code, cat, text

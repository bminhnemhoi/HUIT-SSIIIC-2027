# Hợp đồng: điểm HTTP của đợt điểm danh (GĐ1)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Router `backend/src/cuunan/api/checkins.py`, gắn vào ứng dụng ở `backend/src/cuunan/api/main.py`. Vai lấy từ phân quyền của
F26; trước khi F26 xong, dùng cách truyền tác nhân hiện có của các điểm duyệt. Mọi thông báo lỗi bằng tiếng Việt có dấu.
Không điểm nào trả tên người, số điện thoại hay nguyên văn câu trả lời.

| Phương thức, đường dẫn | Vai được phép | Thân yêu cầu | Trả về | Lỗi |
|---|---|---|---|---|
| `POST /api/checkins` | `truc_xa`, `chi_huy` | `area`, `event_kind`, `deadline_minutes` | `CheckInRound` ở `nhap` (201) | 400 vùng không hợp lệ, loại sự kiện ngoài danh sách; 409 sổ hộ trống |
| `GET /api/checkins/{round_id}/preview` | `truc_xa`, `chi_huy` | — | `CheckInPreview` | 404 |
| `POST /api/checkins/{round_id}:approve` | `chi_huy` | — | `CheckInRound` ở `da_duyet`, số tin đã xếp hàng | 403 vai khác; 409 không còn ở `nhap`, không có người nhận nào; 422 luật chặn trả "hỏi người" hoặc "chặn" (kèm `reason_vi`) |
| `POST /api/checkins/{round_id}:cancel` | `chi_huy` | `reason` | `CheckInRound` ở `da_huy` | 403; 409 đã có tin `da_gui` |
| `POST /api/checkins/{round_id}:close` | `chi_huy` | — | `CheckInRound` ở `da_dong`, `close_reason = chi_huy_dong` | 403; 409 không ở `dang_cho` |
| `GET /api/checkins` | `truc_xa`, `chi_huy` | — | Danh sách đợt kèm sáu số đếm | — |
| `GET /api/checkins/{round_id}` | `truc_xa`, `chi_huy` | — | Đợt và sáu số đếm: `da_gui`, `chua_gui_duoc`, `on`, `can_giup`, `da_so_tan`, `chua_tra_loi` (tính cả `tra_loi_khac` riêng) | 404 |
| `GET /api/checkins/{round_id}/summary` | `truc_xa`, `chi_huy` | — | Bản tổng kết (spec AC-F32-22) | 409 đợt chưa đóng |
| `POST /api/checkins/{round_id}/simulator` | `truc_xa`, `chi_huy` | `seed`, `distribution` (tùy chọn) | Số câu trả lời đã lên lịch | 409 đợt có kênh thật; 409 đợt không ở `dang_cho` |

## Sự kiện trên luồng SSE hiện có

`checkin` với `{round_id, state, counts}` mỗi khi số đếm hoặc trạng thái đợt đổi; khung điểm danh của bàn trực (F12) nghe sự
kiện này (AC-F32-20).

## Sáu số đếm

`chua_tra_loi` gồm người nhận `da_gui` chưa có câu trả lời. `chua_gui_duoc` không tính vào `chua_tra_loi`. Tổng `da_gui` của
người nhận chia theo kết quả cộng `chua_gui_duoc` cộng số tin còn chờ gửi bằng số người nhận; giao diện hiện cả số chờ gửi khi
khác 0.

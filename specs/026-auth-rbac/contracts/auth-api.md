# Hợp đồng: đăng nhập và phân quyền (F26, GĐ1)

Mọi chuỗi trả về là tiếng Việt có dấu. Các điểm dưới đây chỉ có khi `auth_mode` là `login`; ở `demo`, danh tính vẫn lấy
từ `X-Actor-Id`, `X-Actor-Role` và các điểm `/api/auth/*` trả 404.

## `POST /api/auth/login` (công khai)

Thân: `LoginRequest` (data-model.md mục 3).

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 200 | đúng | `{"user_id", "role", "communes", "team_id", "expires_at"}` và đặt cookie `cuunan_phien` (`HttpOnly`, `SameSite=Lax`) |
| 400 | tài khoản có nhiều vai mà không chọn vai, hoặc chọn vai không có | `{"detail": "Vui lòng chọn vai cho phiên này"}` |
| 401 | sai mã người dùng hoặc mật khẩu | `{"detail": "Mã người dùng hoặc mật khẩu không đúng"}` (không nói sai phần nào) |
| 423 | đang bị khóa tạm | `{"detail": "Tài khoản tạm khóa tới <giờ>"}` |
| 403 | tài khoản demo khi vận hành thật | `{"detail": "Không dùng tài khoản demo khi vận hành với dữ liệu thật"}` |

## `POST /api/auth/logout`

Xóa cookie. Luôn trả 204. Bổ sung 19/12/2026 (T020): máy chủ còn thu hồi đúng phiên đó trong bộ nhớ tới giờ hết hạn của
nó, nên một bản sao cookie bị lộ cũng không dùng lại được sau khi đăng xuất. Danh sách thu hồi mất khi khởi động lại.
Bổ sung 31/12/2026: phiên gắn với mật khẩu lúc đăng nhập, nên đổi mật khẩu rồi khởi động lại thì mọi phiên cũ của tài
khoản đó hết dùng được.

## `GET /api/auth/me`

200 với `{"user_id", "display_name", "role", "communes", "team_id", "expires_at"}`; 401 khi chưa đăng nhập hoặc hết hạn
(`{"detail": "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại"}`).

## `POST /api/auth/reauth`

Cần phiên. Thân: `{"password": "...", "plan_id": "..."}`.

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 200 | đúng mật khẩu, vai là `chi_huy` | `{"reauth_token": "...", "expires_at": "..."}`; nhật ký có `AUTH:XAC_THUC_LAI` |
| 401 | sai mật khẩu (tính vào bộ đếm khóa tạm) | `{"detail": "Mật khẩu không đúng"}` |
| 403 | vai không phải `chi_huy` | thông báo từ chối chuẩn (dưới đây) |

`POST /api/dispatch/{plan_id}/decision` khi `auth_mode` là login đòi tiêu đề `X-Reauth-Token` khớp `plan_id`; thiếu, sai
hoặc hết hạn thì 403 `{"detail": "Cần xác thực lại trước khi duyệt điều động"}`.

## Thông báo từ chối chuẩn (mọi điểm vào có `require`)

| Mã | Khi nào | Thân |
|---|---|---|
| 401 | không có danh tính (thiếu tiêu đề ở `demo`, thiếu hoặc hết phiên ở `login`) | `{"detail": "..."}` |
| 403 | sai vai | `{"detail": "Cần vai Người chỉ huy để duyệt phương án điều động", "op": "plan.decide"}` |
| 403 | ngoài phạm vi đội hoặc xã | `{"detail": "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách", "op": "..."}` |

Luồng `GET /api/events` cũng theo bảng này lúc mở. Trong lúc luồng chạy, máy chủ hỏi lại phiên ở mỗi chu kỳ đọc và đóng
luồng khi phiên hết dùng được (đăng xuất, hết hạn); lần nối lại nhận 401. Trình duyệt mở luồng kèm cookie
(`withCredentials`). Bổ sung 24/12/2026 (F12 T059).

Thông báo không nêu dữ liệu của sự vụ, không nêu tên người khác, không nêu chi tiết nội bộ (tên hàm, vết lỗi).

## Điểm vào công khai

`GET /health`, `GET /api/meta`, `GET /api/reference/flood-zones`, `POST /api/messages`,
`POST /api/messages/audio` (F20, 24/12/2026), `GET /api/tickets/{code}`,
`POST /api/auth/login`, `GET /docs`, `GET /openapi.json`. `GET /api/tickets/{code}` chỉ trả mã phiếu, trạng thái hiển thị
cho người dân và giờ cập nhật; không số điện thoại, họ tên, tọa độ.

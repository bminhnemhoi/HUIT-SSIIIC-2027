# Hợp đồng HTTP: điểm nhận tin của F05

Khớp mã hiện có ở `backend/src/cuunan/api/main.py:138-143` và `backend/src/cuunan/api/schemas.py:13-27`. Sau mỗi thay đổi,
chạy `pnpm gen:api` trong `web/` để sinh lại kiểu TypeScript.

## 1. `POST /api/messages`: form người dân

### GĐ0 (thay đổi nhỏ, không phá client hiện có)

- Thêm header tùy chọn `Idempotency-Key` (chuỗi 8–128 ký tự). Có header thì cổng dùng cặp (`web`, khóa) để bỏ bản gửi
  lặp; lần gửi lặp trả **201** với đúng thân trả lời của lần đầu (cùng `msg_id`, cùng `ticket_code`).
- Thân yêu cầu và thân trả lời giữ nguyên `MessageIn`, `MessageOut`.

### GĐ1 (thay hợp đồng công khai)

Yêu cầu (`MessageIn`, sửa):

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `text` | chuỗi 1–10.000 ký tự | Rỗng hay chỉ khoảng trắng → 422 "Vui lòng nhập nội dung" |
| `channel` | `"web"`, tùy chọn | Giá trị khác → 422 "Form người dân chỉ gửi được qua kênh web" |
| `sender_kind` | `SenderKind`, tùy chọn | Mặc định `khong_ro` |
| `phone` | chuỗi ≤ 20, tùy chọn | Vào kho dữ liệu cá nhân |
| `location` | `ReportedLocation`, tùy chọn | `source` phải là `device` |
| `attachment_ids` | danh sách chuỗi, tùy chọn | Mã do `POST /api/attachments` trả; tối đa 10 (giới hạn ảnh của F21) |
| `received_at` | **bỏ** | Gửi kèm → 422 "Giờ nhận do hệ thống đặt" |

Trả lời **201**: `TicketReceiptOut` (`ticket_code`, `ack_vi`, `automated`). Không có `incident_id`, `priority`, `state`.

Lỗi:

| Mã | Khi nào | Thân |
|---|---|---|
| 422 | Kiểm tin thất bại | `{"detail": "<câu tiếng Việt>"}` |
| 503 | Không ghi được vào kho | `{"detail": "Hệ thống đang quá tải, vui lòng gọi 112."}` và **không** có mã phiếu |

Kiểm thử phải sửa theo: `backend/tests/test_api.py::test_post_message_and_ticket` (đang đọc `incident_id` và `priority`
từ trả lời), `web/e2e/smoke.spec.ts` (chỉ gửi `text`, vẫn qua), `web/src/lib/api/queries.ts`.

## 2. `POST /api/attachments` (mới), GĐ1

Tải một tệp (multipart) trước khi gửi tin. Trả `{"attachment_id": "<sha256>"}`. Tối đa 10 MB; loại tệp nhận diện theo nội
dung (ảnh JPEG, PNG, WebP, HEIC; âm thanh OGG, M4A, MP3). Sai loại → 415; quá cỡ → 413.

## 3. `POST /api/intake/calls` (mới), GĐ1: cán bộ trực nhập tay cuộc gọi

- Cần phiên đăng nhập vai `truc_xa` (F26). Không có phiên → 401; sai vai → 403.
- Yêu cầu: `text` (bắt buộc), `caller_phone` (tùy chọn), `sender_kind` (tùy chọn), `location` (tùy chọn, `source=device`
  không hợp lệ ở đây).
- Kênh luôn là `hotline`; tác nhân trong bản ghi `MSG:RECEIVED` là mã người dùng của cán bộ.
- Trả lời **201**: `{"ticket_code": "...", "msg_id": "..."}` để cán bộ đọc mã cho người gọi.

## 4. `GET /api/tickets/{code}`

Không đổi ở F05; nội dung trả lời thuộc F16. Ở GĐ1, khi biên nhận chưa trỏ tới sự vụ, trả trạng thái "Đã ghi nhận, đang xử
lý".

# Hợp đồng API: nhận tin thoại, nghe lại, xóa âm thanh (F20, GĐ1)

**Ngày**: 2026-12-10 | **Áp dụng**: GĐ1. GĐ0 không thêm hay đổi endpoint nào.

Vai lấy từ header `X-Actor-Id`, `X-Actor-Role` như mọi endpoint của bản demo (`backend/src/cuunan/api/deps.py:27-37`); GĐ1
thay bằng đăng nhập theo kế hoạch chung. Thông báo lỗi viết tiếng Việt có dấu.

## 1. `POST /api/messages/audio`

- **Vào** (`multipart/form-data`): `file` (âm thanh, bắt buộc), `sender_kind` (mặc định `khong_ro`), `phone` (tùy chọn, chỉ
  vào kho dữ liệu cá nhân), `received_at` (tùy chọn, có múi giờ).
- **Giới hạn**: ≤ 10 MB, ≤ 120 giây [Mục tiêu]; kiểu `audio/wav`, `audio/ogg`, `audio/mpeg`, `audio/mp4`, `audio/webm`.
- **Ra** `202`: `{"msg_id": "...", "incident_id": "...", "transcript_status": "dang_xu_ly" | "xong" | "giu_cho"}`. Tin được ghi
  nhận ngay (văn bản giữ chỗ nếu chưa phiên âm xong); bản phiên âm cập nhật qua sự kiện SSE `incident.upserted` như hiện nay.
  Bản phiên âm đến sau gắn vào đúng tin đã ghi nhận, không tạo tin thứ hai; cách trích xuất lại (một `EXTRACT` mới có lý do,
  không đổi mức theo độ tin cậy) do T021 chốt và kiểm.
- **Lỗi**: tệp quá cỡ hoặc sai kiểu vẫn được ghi nhận như tin không nhận dạng được (AC-F20-10), trả `202` với
  `transcript_status: "giu_cho"` và lý do; chỉ yêu cầu thiếu tệp mới trả `422`.
- **Nhật ký**: `MSG:RECEIVED` (`has_audio: true`), `TRANSCRIBE`, `EXTRACT`.

## 2. `GET /api/messages/{msg_id}/audio`

- **Vai**: `truc_xa`, `chi_huy`, trong xã của tài khoản. Vai khác: `403` với "Cần vai Cán bộ trực xã hoặc Người chỉ huy để
  nghe âm thanh gốc" và một `AUTH:TU_CHOI`. Thiếu danh tính: `401`, kể cả ở chế độ demo.
- **Vào**: `index` (tùy chọn, từ 0): một tin có thể mang nhiều tin thoại; số lượng ở `requests[].voice_count`.
- **Ra** `200`: byte âm thanh, đúng `Content-Type` lúc nhận, `Cache-Control: no-store`. Âm thanh đã xóa: `410` với
  "Âm thanh đã xóa theo hạn lưu". Tin không có tin thoại: `404`.
- Không ghi nhật ký cho mỗi lần nghe ở GĐ1 (ghi vào câu hỏi mở của F02 nếu cần nhật ký truy cập).

## 3. `POST /api/messages/{msg_id}/audio/purge`

- **Vai**: chỉ `quan_tri`; vai khác `403`.
- **Vào**: `{"reason": "het_han_luu" | "rut_dong_y" | "khac", "note": "..."}`; `note` bắt buộc khi `reason` là `khac`.
- **Ra** `200`: `{"msg_id": "...", "purged": true}`; gọi lần hai trả `200` với `purged: false` (không ghi bản ghi thứ hai).
- **Lỗi**: `409` khi lý do là `het_han_luu` mà âm thanh chưa quá hạn. Hạn là 30 ngày sau khi đóng sự vụ (Vai A duyệt
  23/12/2026); sự vụ còn mở thì chưa có hạn. Một bản ghi âm gửi ở nhiều tin chỉ có một bản trong kho, nên lấy hạn muộn nhất.
- **Nhật ký**: một `AUDIO_PURGED`; `note` đã che số điện thoại.

### 3.1 `GET /api/audio/overdue`

- **Vai**: chỉ `quan_tri`; vai khác `403`.
- **Ra** `200`: danh sách `{"msg_id", "incident_id", "due_at"}` của các tin còn giữ âm thanh quá hạn, quá lâu nhất đứng
  trước. Không có chữ của người dân.

## 4. Phần thêm của `GET /api/incidents/{incident_id}`

Mỗi phần tử `requests[]` (`backend/src/cuunan/service/views.py:50-67`) thêm `transcript` (dạng ở `transcript-format.md` mục
3) hoặc `null`, và `reread` (danh sách cờ, có thể rỗng). Sự vụ có cờ vị trí đang mở thêm `callback_questions`: bốn câu cố định
"Ai đang gặp nạn?", "Ở đâu, gần mốc nào?", "Mấy người?", "Nguy hiểm gì ngay lúc này?". Không thêm trường quyết định mức.

## 5. Phần thêm của `GET /health`

```json
{"asr": {"engine": "faster_whisper", "model_version": "...", "ready": true, "cache_entries": 12}}
```

`engine: "none"` khi chưa cấu hình; bàn trực hiện "Chưa bật nhận dạng giọng nói, tin thoại chờ người nghe".

## 6. Ánh xạ kịch bản chấp nhận

| Endpoint | Kịch bản |
|---|---|
| `POST /api/messages/audio` | AC-F20-01, AC-F20-08, AC-F20-10 |
| `GET /api/messages/{msg_id}/audio` | AC-F20-09, AC-F20-21 |
| `POST /api/messages/{msg_id}/audio/purge` | AC-F20-21 |
| `GET /api/audio/overdue` | AC-F20-21 |
| `GET /api/incidents/{incident_id}` | AC-F20-03, AC-F20-09, AC-F20-14, AC-F20-15 |
| `GET /health` | AC-F20-08 |

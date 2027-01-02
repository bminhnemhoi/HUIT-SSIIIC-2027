# Hợp đồng API: nhận tin thoại, nghe lại, xóa âm thanh (F20, GĐ1)

**Ngày**: 2026-12-10 | **Áp dụng**: GĐ1. GĐ0 không thêm hay đổi endpoint nào.

Vai lấy từ header `X-Actor-Id`, `X-Actor-Role` như mọi endpoint của bản demo (`backend/src/cuunan/api/deps.py:27-37`); GĐ1
thay bằng đăng nhập theo kế hoạch chung. Thông báo lỗi viết tiếng Việt có dấu.

## 1. `POST /api/messages/audio`

Điểm công khai như `POST /api/messages`: người dân không cần danh tính. Sửa ngày 24/12/2026 (Claude, Minh chưa rà): âm thanh là
thân yêu cầu thay cho `multipart/form-data`, vì `python-multipart` chưa có trong bộ phụ thuộc và một tệp thì không cần nó.

- **Vào**: thân yêu cầu là byte âm thanh, `Content-Type` là kiểu tệp (`audio/wav`, `audio/ogg`, `audio/mpeg`, `audio/mp4`,
  `audio/webm`, `audio/flac`, `audio/aac`, `audio/amr`). Kiểu thật đọc từ nội dung; nội dung không nhận ra thì theo kiểu khai
  (webm, mp4, flac nhận ra được dù khai sai hay không khai).
  Tiêu đề tùy chọn: `X-Sender-Kind` (mặc định `khong_ro`), `X-Sender-Phone` (chỉ vào kho dữ liệu cá nhân), `Idempotency-Key`
  (8 đến 128 ký tự, như `POST /api/messages`). Không nhận số điện thoại hay loại người gửi ở địa chỉ, vì nhật ký truy cập ghi
  địa chỉ. Không có `received_at`: giờ nhận là giờ của máy chủ.
- **Giới hạn**: máy nghe tệp ≤ 10 MB, ≤ 120 giây [Mục tiêu] (`asr_max_bytes`, `asr_max_seconds`); dài hơn thì âm thanh vẫn được giữ
  và chờ người nghe. Trên 40 MB [Mục tiêu] thì không giữ âm thanh, tin vẫn được ghi nhận.
- **Ra** `202`: `{"ticket_code": "...", "ack_vi": "...", "automated": true, "transcript_status": "dang_xu_ly" | "xong" |
  "giu_cho", "ask_text_vi": "..." | null}`. Không trả mã tin hay mã sự vụ, như tin chữ (F05). `giu_cho` là đã biết ngay rằng phải
  chờ người nghe (chưa bật nhận dạng, không giữ được âm thanh); khi đó `ask_text_vi` là mẫu `XIN_NHAN_CHU` đã duyệt, vì trang
  web không có đường gửi tin về sau. Tin được ghi nhận trước khi phiên âm; bản phiên âm gắn vào đúng tin đó, không tạo tin thứ
  hai, và bàn trực thấy nó khi sự vụ hiện ra qua sự kiện `incident.upserted`.
- **Lỗi**: tệp quá cỡ hoặc sai kiểu vẫn được ghi nhận (AC-F20-10). Đĩa đầy: tin vẫn được nhận, âm thanh ở trong bộ nhớ tới khi
  ghi được; tắt máy trước lúc đó thì mất âm thanh và tin mang lý do "Không nhận được tệp tin thoại". Trả `422` khi không có byte âm thanh nào ("Thiếu tệp âm thanh")
  hoặc tiêu đề tùy chọn sai dạng.
- **Nhật ký**: `MSG:RECEIVED` (`has_audio: true`), `TRANSCRIBE`, `EXTRACT`; không giữ được âm thanh thì thêm
  `MSG:ATTACHMENT_REJECTED` và không có `TRANSCRIBE`.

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
"Ai đang gặp nạn?", "Ở đâu, gần mốc nào?", "Mấy người?", "Nguy hiểm gì ngay lúc này?". Trường còn cờ mở có thêm một dấu trong `reread_marks` (băm giá trị
hiện tại và nội dung cờ), gửi lại khi xác nhận để không xác nhận nhầm giá trị vừa đổi. Không thêm trường quyết định mức.

## 5. Phần thêm của `GET /health`

```json
{"asr": {"engine": "faster_whisper", "model_version": "...", "ready": true, "cache_entries": 12, "reason": null, "note": null}}
```

`engine: "none"` khi chưa cấu hình. `ready: false` khi chưa cấu hình, thiếu gói, thiếu mô hình, mô hình không nạp được, hay đang
nghe một tin quá `asr_timeout_s` (300 giây [Mục tiêu]) mà chưa trả lời: tin đó và các tin sau chờ người nghe. `reason` cho người vận hành biết thiếu gì (không có đường dẫn trên máy chủ), `note` là câu bàn trực hiện: "Chưa bật nhận dạng giọng nói,
tin thoại chờ người nghe".

## 6. Ánh xạ kịch bản chấp nhận

| Endpoint | Kịch bản |
|---|---|
| `POST /api/messages/audio` | AC-F20-01, AC-F20-08, AC-F20-10 |
| `GET /api/messages/{msg_id}/audio` | AC-F20-09, AC-F20-21 |
| `POST /api/messages/{msg_id}/audio/purge` | AC-F20-21 |
| `GET /api/audio/overdue` | AC-F20-21 |
| `GET /api/incidents/{incident_id}` | AC-F20-03, AC-F20-09, AC-F20-14, AC-F20-15 |
| `GET /health` | AC-F20-08 |

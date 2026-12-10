# Hợp đồng: điểm nhận của các kênh thật (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Router `backend/src/cuunan/api/webhooks.py`, gắn vào ứng dụng ở `backend/src/cuunan/api/main.py`. Các điểm nhận của nhà cung cấp
không dùng phiên đăng nhập của F26: xác thực bằng chữ ký (research.md R-02). Kêu cứu không cần định danh.

## 1. `POST /api/webhooks/{channel}` — `channel ∈ {zalo_oa, sms_twoway}`

Thứ tự xử lý:

1. Kênh tắt trong cấu hình: trả 404, không đọc thân.
2. Đọc thân thô (tối đa 256 KB; lớn hơn trả 413).
3. `adapter.verify(headers, raw_body)`: chữ ký sai trả 401; mốc thời gian lệch quá ±5 phút trả 401. Cả hai ghi
   `CHANNEL:EVENT_REJECTED` và một `InboundEvent` với `verdict` tương ứng; không gọi cổng.
4. `adapter.parse(raw_body)` ra danh sách `ChannelUpdate`. Loại không biết: ghi `InboundEvent(kind="other")`, không tạo tin.
5. Với mỗi cập nhật: `accept` của F05 với khóa idempotency (kênh, mã tin của nhà cung cấp). Trùng: không tạo tin, trả kết quả cũ.
   `accept` gọi bộ định tuyến câu trả lời ngắn của F16 (F32 mở rộng cho điểm danh) trước khi đưa vào hàng; F30 không đọc câu trả lời.
   Tài khoản chính thức: cập nhật `ConversationWindow`.
6. Trả 200 với `{"ok": true}` sau khi bước 5 đã lưu, trong ≤ 2 giây `[Mục tiêu]`. Lỗi lưu (cơ sở dữ liệu không ghi được) trả 503 để
   nhà cung cấp gửi lại; không trả 200 khi chưa lưu.

Với `sms_twoway`, trước bước 5: cập nhật từ số đã đăng ký cho một đội và bắt đầu bằng `TT` chuyển cho bộ đọc của F29; phần SMS chia
nhiều phần giữ trong bộ ghép tới khi đủ hoặc quá 2 phút.

## 2. `POST /api/channels/miniapp/report`

Gọi từ ứng dụng nhỏ. Không cần đăng nhập. Giới hạn tốc độ theo thiết bị như trang tra cứu của F16.

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `location_token` | chuỗi, tùy chọn | Mã vị trí dùng một lần của nền tảng |
| `pin` | chuỗi, tùy chọn | Mã ghim trong đường dẫn của nút "Ghim vị trí" |
| `text` | chuỗi 0–2.000 ký tự | Mô tả; bắt buộc khi không có `pin` |
| `for_other` | đúng/sai | "Báo cho người khác" |
| `phone` | chuỗi, tùy chọn | Không bắt buộc |

| Trường hợp | Kết quả | Trả về |
|---|---|---|
| Có `pin` hợp lệ, chưa dùng, chưa hết hạn; mã vị trí giải được | Vị trí `source = pin` gắn vào sự vụ của phiếu; mã ghim đánh dấu đã dùng; `PIN:USED` `attached` | 200, mã phiếu cũ, "Đã ghim vị trí" |
| Có `pin` nhưng đã dùng hoặc hết hạn | Coi như yêu cầu mới (dòng dưới); `PIN:USED` `already_used` hoặc `expired` | 201, mã phiếu mới |
| Mã vị trí quá hạn hoặc nhà cung cấp không giải được | Không gắn vị trí; `PIN:USED` `token_failed` | 422 với `reason_vi` "Chưa lấy được vị trí, bạn bấm lấy lại hoặc mô tả địa chỉ" |
| Không có `pin` | Tin gốc mới kênh `zalo`, `source_ref = miniapp:<mã>`, kèm vị trí nếu giải được | 201, mã phiếu mới |

Bản giả lập: mã vị trí bắt đầu bằng `sim-` được giải bởi bộ giải giả lập ở máy chủ (tọa độ lấy từ `data/reference/channel_sim.json`);
mã khác trong chế độ mô phỏng trả 422.

## 3. `POST /api/channels/pin-links` (nội bộ)

Chỉ gọi trong tiến trình (không mở ra ngoài): bộ gửi biên nhận qua tài khoản chính thức xin một mã ghim cho (phiếu, khóa liên lạc).
Trả mã thô một lần để đưa vào đường dẫn; chỉ lưu băm.

## 4. Mã lỗi chung

Mọi thông báo lỗi trả cho người dân bằng tiếng Việt có dấu; điểm nhận của nhà cung cấp chỉ trả mã và chuỗi ngắn, không lộ lý do chi
tiết (tránh dò khóa).

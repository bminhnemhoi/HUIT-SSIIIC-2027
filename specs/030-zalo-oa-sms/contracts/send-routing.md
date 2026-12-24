# Hợp đồng: tuyến gửi, hàng gửi theo hạn mức và điểm cho bàn trực (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

## 1. Bộ chọn tuyến (`backend/src/cuunan/comms/routing.py`)

```python
def choose_route(item: OutboundItem, now: datetime) -> SendRoute: ...
```

Xét theo thứ tự research.md R-05. Mã lý do:

| Mã | Nghĩa |
|---|---|
| `IN_WINDOW` | Còn cửa sổ 48 giờ trên tài khoản chính thức |
| `ZBS_APPROVED` | Ngoài cửa sổ, mẫu ZBS đã duyệt khớp phiên bản, trong khung giờ |
| `ZBS_NOT_APPROVED` | Không có mẫu ZBS đã duyệt khớp phiên bản |
| `OUTSIDE_HOURS` | Ngoài khung giờ gửi mẫu |
| `CHANNEL_DOWN` | Kênh chính mất kết nối quá ngưỡng (chỉ áp với sự vụ P1) |
| `CHANNEL_OFF` | Kênh chính đã tắt trong cấu hình |
| `SMS_FAILED` | SMS lỗi hẳn, chuyển gọi lại |
| `NO_PHONE` | Không có số điện thoại, không có SMS hay gọi lại |

Mỗi lần chọn: một `SendRoute`, một `CHANNEL:ROUTE`. Tuyến `zbs` phải qua `self.policy.check(ProposedAction(action="GUI_TIN_DAN",
payload={..., "route": "zbs", "zbs_template_id": ..., "f16_version": ...}))`; luật tuyến ZBS (số do chủ F18 cấp) trả `CHAN` khi mẫu không
"đã duyệt", lệch phiên bản F16, thiếu tham số hoặc ngoài khung giờ; khi đó bộ chọn đi tiếp xuống tuyến sau.

## 2. Hàng gửi theo hạn mức (`backend/src/cuunan/comms/outbound.py`, mở rộng `OutboundWorker` của F16)

1. Lấy dòng `cho_gui` có `next_attempt_at ≤ bây giờ`, **sắp theo `priority_rank` hiện tại của sự vụ rồi `created_at`**, chỉ khi thùng
   thẻ của kênh còn thẻ.
2. Trước khi gửi: nếu có dòng mới hơn cùng (khóa liên lạc, sự vụ) thì dòng này thành `da_thay`, ghi `CHANNEL:SUPERSEDED`, không gửi.
3. `rate_limited`: đặt `next_attempt_at` theo `retry_after_s` hoặc lùi 5, 15, 30, 60 giây; không tăng `attempts`. `auth_failed`: báo
   sức khỏe kênh (mục 3), dòng giữ nguyên. Các kết quả khác theo hợp đồng hàng tin ra của F16.
4. Dòng `cho_khung_gio` được lấy đầu tiên khi khung giờ mở.
5. Không bao giờ xóa dòng vì quá giới hạn.

Hạn mức cấu hình theo kênh: `CUUNAN_CHANNEL_QUOTA_ZALO_OA_PER_MIN`, `CUUNAN_CHANNEL_QUOTA_SMS_PER_MIN`. Thời gian chờ ước tính cho một
dòng = số dòng đứng trước trong cùng kênh ÷ hạn mức mỗi phút.

Cập nhật 24/12 (Claude, Minh chưa rà), theo `backend/src/cuunan/comms/outbound.py` và `backend/src/cuunan/comms/send_rate.py`:

- **Chọn lại trước mỗi tin.** Tiến trình gửi của máy chủ (`OutboundWorker.drain`) giữ một dòng, gửi, rồi chọn lại, nên tin P1 vừa vào hàng
  không chờ hết đợt. Hạng: P1, chờ người duyệt, P2, P3, chưa xếp mức. Bản Postgres nhận bảng hạng qua tham số.
- **Hạn mức** đếm mọi lời gọi trong 60 giây gần nhất bằng đồng hồ chạy đều của máy. Chưa có biến cấu hình: hằng số `SEND_PER_MIN = 100`
  `[Mục tiêu]` cho mỗi kênh ở `intake/channels/runtime.py`.
- **`rate_limited`** là ngoại lệ `RateLimitedError` (kèm số giây chờ nếu kênh cho biết). Cả kênh dừng 5, 15, 30, 60 giây hoặc theo kênh, tối
  đa 300 giây `[Mục tiêu]`; `next_attempt_at` của dòng giữ nguyên để tin P1 vẫn đứng đầu khi kênh mở lại.
- **Bốn lần từ chối liền nhau cho cùng một tin**: có đường SMS thật thì đi SMS; không thì dòng đó lùi 60 giây sau khi kênh mở lại, vì giới hạn
  có thể chỉ của một cuộc trò chuyện. Tin không bị bỏ và không tốn lượt thử.
- **Tin của sự vụ P1 chờ quá 10 phút** `[Mục tiêu]` (hết hạn mức, mất mạng, kênh lỗi liên tiếp) hiện ở `GET /api/outbox/delivery` với trạng
  thái `chua_gui_duoc` và một `OUTBOX:FAILED` cho mỗi tin, để người trực gọi điện. Dòng mang cờ `overdue` nên vẫn được thử tiếp; gửi được thì
  thành `da_gui`. Tin của sự vụ khác vẫn ở `cho_gui`.
- **Bàn trực được biết** qua một `CHANNEL:HEALTH` khi kênh từ chối bốn lần liền và một bản ghi khi kênh nhận tin lại. Zalo Bot trả cùng
  mã 429 khi hết hạn mức tháng (F05 research.md Q1) và không kèm thời gian chờ, nên hệ thống không phân biệt được "quá nhanh" với "hết hạn
  mức tháng"; Telegram có kèm số giây chờ.
- **Tin bị thay** (`da_thay`) chỉ là tin trạng thái: đã xác minh, đã giao đội, đội đang tới (có hay không có số phút), phân công lại, đã an
  toàn. Mã phiếu, hướng dẫn an toàn và mọi câu hỏi không bao giờ bị thay. "Đã xác minh" nói ít hơn các câu kia nên không thay câu nào. Mới
  hơn tính theo thứ tự vào hàng. Tin mới đã hỏng hẳn hay ở kênh không có bộ nối thì tin cũ vẫn đi. `CHANNEL:SUPERSEDED` mang
  `old_item_id`, `new_item_id`.
- **Đồng hồ máy bị chỉnh lùi**: dòng còn phải chờ lâu hơn quãng đã hẹn thì thử ngay.

## 3. Sức khỏe kênh (`backend/src/cuunan/intake/channels/health.py`)

- Làm mới khóa truy cập khi còn 10% thời gian sống; lỗi thì `status = down`, ghi `CHANNEL:HEALTH`, phát sự kiện `channel.health`.
- `down` quá 5 phút `[Mục tiêu]`: bộ chọn tuyến bỏ qua kênh này cho sự vụ P1 (`CHANNEL_DOWN`); sự vụ khác vẫn chờ kênh trở lại trong
  30 phút rồi mới rơi về SMS.
- Một lần gửi thành công hoặc làm mới thành công đưa kênh về `ok`.

## 4. Điểm cho bàn trực (`backend/src/cuunan/api/channels.py`)

| Phương thức, đường dẫn | Ai gọi | Trả về | Lỗi |
|---|---|---|---|
| `GET /api/channels/health` | `truc_xa`, `chi_huy`, `quan_tri` | Danh sách `ChannelHealth`, độ dài hàng và thời gian chờ ước tính theo kênh | — |
| `POST /api/channels/{channel}:mode` | `quan_tri` | `ChannelHealth` sau khi đổi (`off`, `sim`, `real`) | 409 khi chuyển `real` mà báo cáo kiểm thử chưa đạt (kèm danh sách ca) |
| `POST /api/channels/{channel}:rotate-secret` | `quan_tri` | Hạn chuyển giao | 400 khi khóa mới rỗng; khóa không bao giờ có trong trả về |
| `GET /api/zbs/templates` | `truc_xa`, `chi_huy`, `quan_tri` | Danh mục mẫu ZBS kèm trạng thái, phiên bản, cảnh báo | — |
| `POST /api/zbs/templates/{f16_template_id}/{f16_version}:submitted` | `quan_tri` | Mẫu ở `submitted` | 409 khi không ở `draft` |
| `GET /api/outbox/waiting` | `truc_xa`, `chi_huy` | Dòng `cho_khung_gio` và danh sách gọi lại | — |

Sự kiện SSE: `channel.health`, `zbs.template`, `outbox.queue` (mỗi 10 giây khi hàng thay đổi).

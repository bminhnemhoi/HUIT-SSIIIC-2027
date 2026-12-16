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

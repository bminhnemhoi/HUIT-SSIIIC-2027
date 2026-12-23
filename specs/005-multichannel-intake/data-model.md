# Mô hình dữ liệu (Phase 1): F05 — Cổng tiếp nhận đa kênh

**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md) · **Nghiên cứu**: [research.md](./research.md)

Mọi mô hình kế thừa `Strict` (cấm trường lạ) như các hợp đồng ở `backend/src/cuunan/domain/models.py`. Ví dụ trong tệp này
là dữ liệu tổng hợp; số liên lạc dạng 0900000xxx.

## 1. Hợp đồng đã có mà F05 dùng (của F01)

| Hợp đồng | Trường F05 ghi | Thay đổi đề xuất | Cần ai đồng ý |
|---|---|---|---|
| `RawMessage` | `channel`, `received_at` (giờ máy chủ), `text` (đã che), `sender_kind`, `contact_ref`, `attachments`, `source_ref` | GĐ1: thêm `reported_location: ReportedLocation \| None` (mới); nâng giới hạn `text` từ 4.000 lên 10.000 ký tự (research.md Q3, Q4); thêm `simulated: bool = False` (24/12/2026, tin từ bộ nối giả lập, chờ chủ F01 duyệt) | Chủ F01 |
| `CitizenMessage` | `template_id="TIEP_NHAN"`, `ticket_code`, `channel`, `contact_ref`, `body_vi` | Không | — |
| `DecisionLogEntry` | bản ghi `MSG:RECEIVED` (đã có) | Thêm loại `MSG:DUPLICATE` (GĐ0), `MSG:TRUNCATED`, `MSG:FLAGGED_FLOOD` (GĐ1) vào danh mục bản ghi của F02 | Chủ F02 |

## 2. Hợp đồng mới

### 2.1 `IntakeReceipt` (mới), GĐ1

Biên nhận của một lần tiếp nhận. Đặt ở `backend/src/cuunan/intake/models.py`, không ở `domain/` của F01, vì đây là bàn giao
nội bộ của cổng.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `ticket_code` | chuỗi 6 ký tự | Bảng chữ cái không nhập nhằng đang dùng (`_TICKET_ALPHABET`); duy nhất trên toàn triển khai |
| `msg_id` | chuỗi | Trỏ tới đúng một `RawMessage`; mỗi tin đúng một biên nhận |
| `issued_at` | thời điểm có múi giờ | Giờ máy chủ; không sớm hơn `RawMessage.received_at` |
| `incident_id` | chuỗi hoặc rỗng | Rỗng cho tới khi bước gộp xong; sau đó luôn trỏ tới một sự vụ có thật |
| `is_primary` | bool | Đúng một biên nhận `is_primary=True` cho mỗi sự vụ: biên nhận của tin đến sớm nhất trong sự vụ |

Validator ngữ nghĩa: `issued_at >= received_at`; `incident_id` rỗng thì `is_primary=False`.

Vòng đời:

```text
lưu tin ──► CẤP (incident_id rỗng)
              │ bước gộp tạo sự vụ mới ──► TRỎ TỚI sự vụ mới, is_primary=True
              │ bước gộp vào sự vụ có sẵn ──► TRỎ TỚI sự vụ đó, is_primary=False
              ▼
        tách cụm (F09) ──► trỏ tới sự vụ chứa tin sau khi tách; tính lại is_primary của cả hai sự vụ
        gộp tay (F09)  ──► trỏ tới sự vụ đích; is_primary của sự vụ đích giữ theo tin đến sớm nhất
```

Mã phiếu không bao giờ bị cấp lại hay đổi giữa chừng. Khi một sự vụ bị gộp vào sự vụ khác, mọi biên nhận của nó trỏ sang sự
vụ đích; tra cứu mã cũ vẫn ra trạng thái đúng.

### 2.2 `ChannelUpdate` (mới), GĐ1

Dữ liệu một bộ nối kênh đưa vào cổng. Chỉ sống trong bộ nhớ của cổng; **chưa che số**, nên không được ghi xuống đĩa, nhật
ký hay hàng đợi.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `channel` | `Channel` | Một trong `zalo`, `telegram`, `sms` (bộ nối); `web` và `hotline` đi qua điểm nhận HTTP |
| `update_id` | chuỗi | Bắt buộc; là khóa idempotency cùng với `channel` |
| `text` | chuỗi | Có thể rỗng nếu có vị trí hoặc đính kèm |
| `pinned_location` | `ReportedLocation \| None` | Vị trí ghim từ ứng dụng nhắn tin |
| `attachments` | danh sách `AttachmentIn` | Tối đa 10 tệp mỗi tin (giới hạn ảnh của F21); mỗi tệp ≤ 10 MB; loại tệp nhận diện theo nội dung; tệp hỏng không làm mất tin |
| `sender_contact` | chuỗi hoặc rỗng | Số hoặc mã người dùng của kênh; đi thẳng vào kho dữ liệu cá nhân |
| `provider_time` | thời điểm hoặc rỗng | Giờ nhà cung cấp báo; chỉ lưu tham khảo, không thay giờ máy chủ |
| `unsupported` | bool | Kênh báo có tin nhưng không giao nội dung |
| `missing` | danh sách chuỗi | Nhãn của tệp kênh đã báo mà bộ nối không lấy được |

Validator: ít nhất một trong `text`, `pinned_location`, `attachments`, `unsupported`, `missing` có giá trị.

### 2.3 `ReportedLocation` (mới), GĐ1

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `lat` | số thực | [-90, 90] |
| `lon` | số thực | [-180, 180] |
| `accuracy_m` | số thực hoặc rỗng | > 0 khi có |
| `source` | enum | `pin` (ghim trên ứng dụng nhắn tin), `device` (nút "Gửi vị trí của tôi"). Tọa độ trong nội dung tin, kể cả đường dẫn bản đồ, do F08 đọc từ văn bản, không qua trường này |

F08 nhận `ReportedLocation` như tọa độ "người dân tự gửi"; độ chính xác lớn (ví dụ trên 500 m) thì F08 vẫn hỏi lại thôn,
xã.

### 2.4 `TicketReceiptOut` (mới), GĐ1

Trả lời của form công khai (thay `MessageOut` cho người dân). Chỉ có ba trường; không có mức ưu tiên, trạng thái nội bộ hay
mã sự vụ.

| Trường | Ví dụ |
|---|---|
| `ticket_code` | `"K7M2QX"` |
| `ack_vi` | `"Đã ghi nhận, chưa phải xác nhận cứu hộ. Mã theo dõi: K7M2QX. …"` |
| `automated` | `true` |

## 3. Bảng lưu trữ (GĐ1, `infra/db/schema.sql`)

| Bảng | Cột chính | Chỉ mục, ràng buộc |
|---|---|---|
| `intake_inbox` | `msg_id` (khóa chính), `received_at`, `process_rank` (0 thường, 1 nghi gửi lặp), `claimed_at`, `processed_at`, `attempts`, `last_error` | Chỉ mục một phần trên `(process_rank, received_at)` với `processed_at IS NULL` |
| `intake_receipt` | `ticket_code` (khóa chính), `msg_id` (duy nhất), `issued_at`, `incident_id`, `is_primary` | Chỉ mục duy nhất một phần `(incident_id) WHERE is_primary` |
| `intake_idempotency` | `channel`, `idem_key`, `msg_id`, `first_seen_at` | Khóa chính `(channel, idem_key)`; dọn dòng cũ hơn 7 ngày |
| `channel_cursor` | `channel` (khóa chính), `last_update_id`, `updated_at` | Ghi sau khi tin đã được lưu |

Tin gốc (`RawMessage`) lưu ở bảng tin của F01. Số thật nằm trong kho dữ liệu cá nhân, không có cột số nào trong bốn bảng trên.

## 4. Quan hệ

```text
ChannelUpdate ──(cổng: kiểm, idempotency, che số)──► RawMessage ──1:1──► IntakeReceipt ──n:1──► Incident
        │                                               │
        └── sender_contact ──► kho dữ liệu cá nhân ◄────┘ contact_ref (HMAC ở GĐ1)
RawMessage ──1:1──► intake_inbox (đến khi processed_at có giá trị)
```

## 5. Bản ghi nhật ký F05 sinh ra

| `action` | Khi nào | Payload (không có số thô) |
|---|---|---|
| `MSG:RECEIVED` | Lưu một tin mới | `msg_id`, `channel`, `source_ref`, `pii_masked` (số lượng), `ticket_code` (GĐ1) |
| `MSG:DUPLICATE` | Bỏ qua bản gửi lặp | `channel`, `idem_key_hash`, `first_msg_id` |
| `MSG:TRUNCATED` | Tin dài hơn giới hạn xử lý | `msg_id`, `stored_chars`, `processed_chars` |
| `MSG:ATTACHMENT_REJECTED` | Tệp của kênh không nhận được, tin vẫn lưu | `msg_id`, `channel`, `files` (nhãn) |
| `MSG:CHANNEL_ERROR` | Bộ nối lỗi ba lần liên tiếp | `channel`, `error_type`, `consecutive_failures`, `simulated` |
| `MSG:FLAGGED_FLOOD` | Tin vượt ngưỡng gửi lặp | `msg_id`, `window_s`, `count`, `life_signal` (bool) |

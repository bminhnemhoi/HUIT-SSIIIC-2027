# Mô hình dữ liệu (Phase 1): F16 — Phản hồi người dân

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mọi mô hình mới là Pydantic v2 kế thừa `Strict` (`backend/src/cuunan/domain/models.py`), đặt ở `backend/src/cuunan/comms/`
vì đây là bàn giao nội bộ của phần truyền thông, không phải hợp đồng của hiến pháp nguyên tắc II.

## 1. Hợp đồng đã có mà F16 dùng (của F01)

| Hợp đồng | Trường F16 đọc hoặc ghi | Ghi chú |
|---|---|---|
| `Incident` | `state`, `ticket_code`, `requests[].contact_ref`, `requests[].channel`, `last_update_at` | Chỉ đọc; đổi trạng thái qua `transition()` |
| `CitizenMessage` | `ticket_code`, `contact_ref`, `channel`, `template_id`, `body_vi`, `automated` | F16 tạo; GĐ1 thêm `template_version` (cần chủ F01 đồng ý, xem mục 6) |
| `ProposedAction` | `action = GUI_TIN_DAN`, `payload` | GĐ0 payload thêm `incident_state` và `template_slots` (F18-T023) |

## 2. Hợp đồng mới

### 2.1 `CitizenReplyIn` (mới), GĐ0 — thân yêu cầu của `POST /api/tickets/{code}/reply`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `kind` | `Literal["an_toan", "con_nguy_hiem"]` | Bắt buộc |

### 2.2 `CitizenReplyOut` (mới), GĐ0

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `ticket_code` | `str` | Mã đã chuẩn hóa (viết hoa, bỏ khoảng trắng) |
| `status_vi` | `str` | Trạng thái công khai sau khi xử lý |
| `message_vi` | `str` | Một trong các câu đã duyệt ở `REPLY_ACK` (mục 4) |
| `closed` | `bool` | `true` khi sự vụ vừa sang `RESOLVED` |

Không có trường nào khác (AC-F16-03 áp dụng cho cả câu trả lời này).

### 2.3 `CitizenReply` (mới), GĐ1 — câu trả lời đã nhận dạng

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `reply_id` | `str` | Duy nhất |
| `incident_id` | `str \| None` | `None` khi khóa có nhiều sự vụ mở (đang chờ chọn mã) |
| `contact_ref` | `str \| None` | Khóa liên lạc, không phải số thô |
| `ticket_code` | `str \| None` | Có khi trả lời qua trang tra cứu |
| `kind` | `Literal["an_toan", "con_nguy_hiem", "pin", "chon_ma"]` | |
| `battery_pct` | `int \| None` | 0–100; bắt buộc khi `kind = "pin"`, cấm với loại khác (validator) |
| `chosen_ticket` | `str \| None` | Bắt buộc khi `kind = "chon_ma"` |
| `channel` | `Channel` | |
| `received_at` | `datetime` | Có múi giờ (validator `_tz_aware` của F01) |

### 2.4 `MessageTemplate` (mới), GĐ1

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `id` | `str` | Chữ hoa, gạch dưới |
| `version` | `int` | ≥ 1, tăng mỗi lần đổi câu |
| `body_vi` | `str` | Có dấu; khe dạng `{ten}` |
| `sms` | `str` | Không dấu (validator: chỉ ký tự ASCII in được), gồm `{ticket}` và "112" |
| `slots` | `list[str]` | Bằng tập khe trong `body_vi` và trong `sms` (validator) |
| `allowed_states` | `list[IncidentState]` | Mẫu có khe `eta` chỉ được chứa `EN_ROUTE` (validator, cùng ý với POL-009) |
| `approved_by` | `str \| None` | `None` thì POL-002 trả `HOI_NGUOI` |
| `approved_on` | `date \| None` | Bắt buộc khi có `approved_by` |

Validator phụ: với giá trị khe dài nhất đã khai báo (mã phiếu 6 ký tự, `eta` 3 chữ số), `sms` sau khi điền ≤ 160 ký tự.

Cập nhật 19/12 (Claude, Minh chưa rà): làm ở `backend/src/cuunan/comms/templates.py` (`MessageTemplate`,
`load_catalogue`), tệp `data/reference/mau-tin-nguoi-dan.toml` (đọc theo `data_dir`, ảnh Docker là `/data`). Thêm so với
bảng trên: khe chỉ được là `ticket`, `eta`, `codes`; mẫu phải có `ticket` hoặc `codes`; `sms` phải đúng bằng `body_vi`
bỏ dấu kết bằng "Tin tu dong. Khan cap goi 112." (cách Vai A duyệt 19/12); khe dài nhất của `codes` là 5 mã phiếu; mã mẫu
lặp trong tệp thì từ chối. Cả 12 mẫu có `approved_by = "vai_a"`, `approved_on = 2026-12-19`, `version = 1`.

### 2.5 `LastSeen` (mới), GĐ1

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | `str` | Khóa chính |
| `at` | `datetime` | Có múi giờ |
| `battery_pct` | `int \| None` | 0–100 |
| `lat`, `lon` | `float \| None` | Cả hai cùng có hoặc cùng không (validator); trong hộp giới hạn Việt Nam |
| `source` | `Literal["tra_loi_pin", "ghim_vi_tri", "tin_moi"]` | |

Cập nhật 19/12 (Claude, Minh chưa rà): bản đang chạy (`backend/src/cuunan/comms/replies.py`) có `incident_id`, `at`,
`battery_pct` (int 0–100) và `source = "tra_loi_pin"`; chưa có `lat`, `lon` và hai nguồn còn lại. Kho lưu ở phần
`last_seen` (một dòng mỗi sự vụ, câu trả lời mới hơn ghi đè; bản SQLite giữ qua lần khởi động). Giao diện sự vụ có trường
chỉ đọc `last_seen = {at, battery_pct, low_battery, source}`; `low_battery` khi pin ≤ 20% `[Mục tiêu]`, tính lúc dựng.

### 2.6 `OutboundItem` (mới), GĐ1 — một dòng của hàng đợi tin ra

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `item_id` | `str` | |
| `idempotency_key` | `str` | Băm SHA-256 của (khóa liên lạc, mã sự vụ, mã mẫu, số thứ tự trạng thái); duy nhất |
| `message` | `CitizenMessage` | |
| `status` | `Literal["cho_gui", "dang_gui", "da_gui", "chua_gui_duoc", "da_thay"]` | `da_thay` thêm 24/12 (F30 T063): đã có tin trạng thái mới hơn cho cùng người báo và sự vụ, tin này không gửi nữa |
| `attempts` | `int` | 0–5 |
| `next_attempt_at` | `datetime` | |
| `fallback_used` | `bool` | Đã chuyển sang SMS |
| `refused` | `int` | Số lần liền nhau kênh bảo gửi chậm lại (thêm 24/12, F30 T062); không phải lượt hỏng |
| `superseded_by` | `str \| None` | `item_id` của tin đã thay tin này (thêm 24/12, F30 T063) |
| `queued_at` | `datetime` | Lúc vào hàng (thêm 24/12) |
| `overdue` | `bool` | `chua_gui_duoc` vì chờ quá lâu, chưa hết đường gửi: vẫn được thử tiếp (thêm 24/12) |
| `incident_id` | `str \| None` | Sự vụ của tin (thêm 19/12, để ghi `OUTBOX:FAILED` đúng sự vụ) |
| `sms` | `str \| None` | Bản không dấu ≤ 160 ký tự mà bộ nối SMS gửi (thêm 19/12, T040) |
| `simulated` | `bool` | Lượt gửi gần nhất qua bộ nối giả lập (thêm 19/12): bàn trực hiện nhãn "mô phỏng" |

## 3. Bảng lưu trữ (GĐ1, `infra/db/schema.sql`)

| Bảng | Cột chính | Chỉ mục |
|---|---|---|
| `citizen_outbox` | `item_id`, `idempotency_key`, `incident_id`, `contact_ref`, `channel`, `template_id`, `template_version`, `body`, `status`, `attempts`, `next_attempt_at` | Duy nhất `idempotency_key`; `(status, next_attempt_at)` cho tiến trình gửi |
| | Cập nhật 22/12 (T039): thêm `seq` (thứ tự vào hàng), `claimed_at` (giờ một tiến trình gửi giữ dòng), `fallback_used`, `simulated` và `item` (bản đầy đủ của dòng, nguồn khi đọc); cột nội dung tên là `body_vi`. Không khóa ngoại tới `incident` hay `pii.contact`, vì kho sự vụ và kho số lúc chạy còn ở SQLite | Duy nhất `idempotency_key`; `(status, next_attempt_at)` |
| `citizen_reply` | các trường của `CitizenReply` | `(contact_ref, received_at)` |
| `incident_last_seen` | các trường của `LastSeen` | Khóa chính `incident_id` |
| `reply_prompt` | `kind`, `incident_id`, `ticket_code`, `round_id` (`kind` và `round_id` của F32), `contact_ref`, `template_id`, `sent_at` | `(contact_ref, sent_at)`: biết hệ thống vừa hỏi ai, để định tuyến câu trả lời |

Không bảng nào chứa số điện thoại thô.

## 4. Câu trả lời trên trang tra cứu (`REPLY_ACK`, GĐ0)

| Khóa | Câu |
|---|---|
| `DA_GHI_AN_TOAN` | "Đã ghi nhận bạn an toàn. Cảm ơn bạn đã báo lại." |
| `DA_DUA_LAI_HANG_DOI` | "Đã ghi nhận bạn vẫn còn nguy hiểm. Yêu cầu đã được đưa lại vào hàng chờ cứu hộ. Khẩn cấp gọi 112." |
| `SE_GOI_LAI` | "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận." |
| `DANG_XU_LY` | "Đã ghi nhận. Cán bộ xã đang xử lý yêu cầu của bạn. Khẩn cấp gọi 112." |
| `DA_AN_TOAN_TRUOC` | "Đã ghi nhận bạn an toàn trước đó." |

Đặt cạnh `APPROVED_TEMPLATES` trong `backend/src/cuunan/comms/templates.py`; cùng quy trình duyệt.

## 5. Bản ghi nhật ký F16 sinh ra

| Hành động | Khi nào | Payload | Mới? |
|---|---|---|---|
| `OUTBOX` | Mỗi tin vào hộp thư đi | `template_id`; GĐ1 thêm `template_version`, `channel` | Đã có; `template_version` có từ 19/12 (T051) |
| `CITIZEN:REPLY` | Người dân trả lời theo mã phiếu | tác nhân `dan:<mã>`, `ack` (ví dụ `SE_GOI_LAI`); thêm 25/12: `follow_up_msg_id` khi câu thành tin mới, `msg_id` khi sự vụ chưa lập xong | Đã có |
| `STATE:STALE->RESOLVED` | Cán bộ trực gọi lại, xác nhận an toàn | tác nhân là cán bộ trực | Đã có (dạng chung) |
| `STATE:STALE->TRIAGED` | Người dân báo còn nguy hiểm | `reason = "người dân báo còn nguy hiểm"` | Đã có (dạng chung) |
| `CITIZEN:REPLY` | Mọi câu trả lời không đổi trạng thái | `kind`, `incident_state`; không ghi nguyên văn | Mới, đề nghị chủ F02 thêm vào danh mục |
| `OUTBOX:FAILED` | Hết lượt thử, không còn kênh dự phòng (GĐ1) | `template_id`, `attempts`, `channel` | Có từ 19/12 (T038) |

## 6. Thay đổi đề xuất cho hợp đồng của F01 (chờ chủ F01)

- `CitizenMessage.template_version: int | None = None` (GĐ1) để nhật ký và hộp thư đi biết bản câu chữ đã gửi. Mặc định
  `None` nên không phá mã hiện có.

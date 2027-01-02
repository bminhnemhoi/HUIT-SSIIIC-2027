# Mô hình dữ liệu (Data Model): F32 — Điểm danh an toàn do người kích hoạt

**Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Mọi hợp đồng là mô hình `Strict` của Pydantic v2 (không trường lạ, kiểu chặt), đặt ở `backend/src/cuunan/checkin/models.py`.
`CheckInMessage` dự kiến ở `comms/models.py`, nhưng gói `comms/` chưa có tệp mô hình nên cũng nằm ở `checkin/models.py`
(ghi chú cài đặt 18/12/2026, Claude, Minh chưa rà; xem plan.md mục Bố cục thật).

## 1. Hợp đồng đã có mà F32 dùng

| Hợp đồng | Chủ | F32 dùng thế nào |
|---|---|---|
| `Household`, `HouseholdStatus`, `HouseholdLink` | F38 | Đọc hộ trong vùng; ghi trạng thái qua `record_status`; gắn sự vụ với hộ (cách gắn mới `diem_danh`) |
| `ProposedAction` | F01 | `GUI_TIN_DAN` với `payload.kind = "diem_danh"`, `round_id`, `approver_id`, `approver_role` |
| `PolicyVerdict` | F01 | Kết quả luật cho từng tin |
| `CitizenMessage` | F01 | Không dùng cho tin điểm danh (bắt buộc mã phiếu); xem `CheckInMessage` |
| `OutboundItem` | F16 | `message` mở rộng thành `CitizenMessage \| CheckInMessage` |
| `IntakeItem`, `IntakeReceipt` | F05 | Câu trả lời đi vào cổng như mọi tin |

## 2. Hợp đồng mới

### 2.1 `AreaSpec`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `kind` | `Literal["polygon", "thon"]` | |
| `polygon` | `list[list[float]] \| None` | Bắt buộc khi `kind = polygon`; vòng kín, 4–500 điểm, mọi điểm trong hộp giới hạn Việt Nam |
| `thon` | `list[str] \| None` | Bắt buộc khi `kind = thon`; 1–50 tên, không trùng, mỗi tên có trong sổ hộ |

### 2.2 `CheckInRound`

```text
CheckInRoundState = nhap | da_duyet | dang_cho | da_dong | da_huy
EventKind         = mua_lu | bao | sat_lo | trieu_cuong | ngap
CloseReason       = het_han | chi_huy_dong
```

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `round_id` | `str` | Dạng `DD` + 6 ký tự trong bảng chữ cái mã phiếu (không 0, O, 1, I) |
| `commune_code` | `str` | Đợt chỉ nhắn hộ của xã này, kể cả khi tên thôn trùng với xã khác hay vùng vẽ lấn sang xã bên; chọn thôn của hai xã thì báo lỗi `CHECKIN:VUNG` |
| `area` | `AreaSpec` | Không đổi sau khi rời `nhap` (validator khi chuyển trạng thái) |
| `event_kind` | `EventKind` | Chỉ giá trị đã duyệt (AC-F32-10) |
| `template_id`, `template_version` | `str` | Mẫu `DIEM_DANH` trong bộ mẫu của F16 |
| `deadline_minutes` | `Literal[30, 60, 120]` | |
| `created_by` | `str` | Người soạn |
| `approved_by`, `approved_role` | `str \| None`, `Role \| None` | Bắt buộc từ `da_duyet`; `approved_role = chi_huy` (validator) |
| `state` | `CheckInRoundState` | |
| `created_at`, `approved_at`, `first_delivered_at`, `closed_at` | `datetime \| None` | Có múi giờ |
| `close_reason` | `CloseReason \| None` | Bắt buộc khi `da_dong` |
| `simulated` | `bool` | Đúng khi mọi người nhận ở kênh giả lập |
| `approval_hash`, `close_hash` | `str \| None` | Mã băm của bản ghi `CHECKIN:APPROVED` và `CHECKIN:CLOSED` (bản tổng kết, AC-F32-22) |

Vòng đời (một chiều): `nhap → da_duyet → dang_cho → da_dong`; `nhap → da_huy`; `da_duyet → da_huy` chỉ khi chưa tin nào
`da_gui`. Mọi chuyển trong `CheckInService` kiểm bảng `can_move(src, dst)` của `checkin/models.py`; hủy còn bị từ chối khi
một tin của đợt đang nằm ở bộ nối kênh. `simulated` chốt lúc duyệt: đúng khi đang phát lại, CAP là `Exercise` hay `Test`, hoặc
chưa có bộ nối thật cho kênh SMS.

### 2.3 `CheckInTarget`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `round_id`, `household_id` | `str` | Cặp duy nhất |
| `contact_ref` | `str` | Khóa liên lạc, không phải số thô |
| `send_status` | `Literal["cho_gui", "da_gui", "chua_gui_duoc", "da_huy"]` | Lấy từ dòng hàng đợi tin ra |
| `delivered_at` | `datetime \| None` | Lúc kênh nhận tin; câu trả lời gắn với tin gần nhất đã giao |
| `result` | `Literal["chua_tra_loi", "on", "can_giup", "da_so_tan", "tra_loi_khac"]` | Mặc định `chua_tra_loi` |
| `replied_at` | `datetime \| None` | |
| `late` | `bool` | Trả lời sau khi đợt đóng |
| `msg_id` | `str \| None` | Tin gốc của "Cần giúp" hoặc "trả lời khác" |

### 2.4 `CheckInReply`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `reply_id`, `round_id`, `household_id` | `str` | |
| `result` | `Literal["on", "can_giup", "da_so_tan", "tra_loi_khac"]` | |
| `channel` | `Channel` | |
| `at` | `datetime` | |
| `late`, `simulated` | `bool` | |
| `msg_id` | `str \| None` | Tin của cổng với "Cần giúp" và câu khác |

`late` đúng khi câu đến sau lúc đóng hoặc sau hạn. Không có trường nguyên văn; nguyên văn nằm trong kho tin của cổng (đã che), tra qua `msg_id` của người nhận.

### 2.5 `CheckInPreview`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `in_area` | `int` | Tổng số hộ trong vùng |
| `recipients` | `list[str]` | Mã hộ có liên hệ riêng |
| `shared_contact`, `no_contact`, `open_incident`, `other_round` | `list[str]` | Mã hộ theo loại bị loại |
| `body_vi`, `sms` | `str` | Đã điền khe |
| `deadline_minutes` | `int` | |

Validator: năm danh sách rời nhau và tổng độ dài bằng `in_area`.

### 2.6 `CheckInMessage` (ở `checkin/models.py`, xem đầu tệp)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `round_code` | `str` | Mã đợt |
| `contact_ref` | `str` | |
| `channel` | `Channel` | |
| `template_id`, `template_version` | `str` | |
| `body_vi` | `str` | ≤ 500 ký tự, có dòng tin tự động |
| `sms` | `str` | ASCII in được, ≤ 160 ký tự, có "112" |
| `automated` | `Literal[True]` | |

Bản SMS phải có câu "Tin tu dong. Khan cap goi 112." (`CHECKIN_SMS_FOOTER`), bản đầy đủ phải có dòng tin tự động `FOOTER`
của F16.

### 2.7 `OutboxItem`, `CheckInLink`, `ScheduledReply` (thêm khi cài đặt, 18/12/2026)

| Hợp đồng | Trường | Ghi chú |
|---|---|---|
| `OutboxItem` | `key`, `round_id`, `household_id`, `message`, `status`, `simulated`, `attempts`, `delivered_at` | Hàng đợi tin của đợt; `key = sha256(liên hệ \| đợt \| mẫu \| 0)` (R-03); 3 lần kênh từ chối thì `chua_gui_duoc`. Gửi ngoài khóa kho: tắt ngang giữa lúc kênh đã nhận và lúc ghi "đã gửi" thì lần chạy sau gửi lại đúng tin đó (ít nhất một lần, không bao giờ mất) |
| `CheckInLink` | `msg_id`, `household_id`, `round_id`, `incident_id` | Bảng `checkin_message_link` của R-05; `incident_id` điền sau bước gộp |
| `ScheduledReply` | `reply_id`, `round_id`, `contact_ref`, `text`, `due_at`, `done` | Câu trả lời giả đã lên lịch của bộ giả lập (US7); câu tổng hợp, không phải lời người thật |

## 3. Bảng lưu trữ (GĐ1, `infra/db/schema.sql`, khi F27 bật Postgres)

| Bảng | Cột chính | Chỉ mục |
|---|---|---|
| `checkin_round` | các trường của `CheckInRound`, `area` dạng JSONB | `(commune_code, state)` |
| `checkin_target` | các trường của `CheckInTarget` | Khóa chính `(round_id, household_id)`; `(contact_ref)` |
| `checkin_reply` | các trường của `CheckInReply` | `(round_id, household_id, at)` |
| `checkin_message_link` | `msg_id`, `household_id`, `round_id`, `incident_id` | Khóa chính `msg_id` |
| `checkin_outbox` | các trường của `OutboxItem`, `message` dạng JSONB | Khóa chính `key`; chỉ mục một phần trên tin `cho_gui` |
| `reply_prompt` (của F16) | thêm `kind`, `round_id`; mỗi dòng thuộc đúng một sự vụ (kèm `ticket_code`) hoặc một đợt | `(contact_ref, sent_at)`; duy nhất `(contact_ref, ticket_code)` và `(contact_ref, round_id)` |

Không bảng nào chứa số điện thoại thô hay tên người. Trước khi bật Postgres, các bảng là kho trong bộ nhớ cạnh
`backend/src/cuunan/store/memory.py`.

## 4. Gợi ý của hộ cho tin "Cần giúp" (`apply_household_hint`)

| Trường của `ExtractedRequest` | Điều kiện điền | Giá trị | Nguồn ghi kèm |
|---|---|---|---|
| `location` | độ phân giải `khong_ro` | nhà (độ phân giải nhà) hoặc tâm thôn | `so_ho` |
| `people_count` | rỗng | `members` của hộ | `so_ho` |
| `vulnerable` | luôn | hợp với cờ của hộ | `so_ho` cho phần thêm |
| các trường khác | — | không đổi | — |

Bằng chứng "hồ sơ hộ" (loại của F10, như F38) được gắn vào sự vụ để người duyệt thấy dữ kiện nào đến từ sổ hộ.

Cài đặt (18/12/2026): nguồn từng trường nằm ở `provenance` của bản ghi `EXTRACT` và của chi tiết sự vụ, giá trị `so_ho` (thêm
vào `Origin` của F07); trường `location` cũng ghi `so_ho` khi được điền. Vị trí: nhà có tọa độ thì `so_nha`, bán kính 30 m;
chỉ có tâm thôn thì `thon_to`, bán kính 1.000 m. Chưa gắn bằng chứng "hồ sơ hộ" riêng: loại đó còn chờ F01 (F38 Q3).
Hộ đã gắn với một sự vụ mở khác thì sự vụ mới nhận cờ "có thể trùng" loại `CUNG_HO` (AC-F32-13), người trực chọn gộp hay
tách; không tự gộp vì liên kết cũ có thể chỉ là gắn theo khoảng cách.

## 5. Mẫu tin `DIEM_DANH` (đề nghị Vai A duyệt, vào bộ mẫu của F16)

| Trường | Câu |
|---|---|
| `body_vi` | "Xã {xa} đang điểm danh an toàn vì {su_kien}. Trả lời 1 nếu Ổn, 2 nếu Cần giúp, 3 nếu Đã sơ tán. Hạn trả lời {han}." + dòng tin tự động |
| `sms` | "Xa {xa} diem danh an toan vi {su_kien}. Tra loi 1=On, 2=Can giup, 3=Da so tan. Han {han}. Tin tu dong. Khan cap goi 112." |
| Bản trong mã (18/12/2026) | `backend/src/cuunan/comms/templates.py`, `CHECKIN_TEMPLATES["DIEM_DANH"]` phiên bản `2026.12.18.1`: khe `{xa}` là tên đầy đủ ("Xã Hòa Thịnh"), `{han}` là số phút. Vai A duyệt nguyên văn ngày 19/12/2026 (`approved_by = "vai_a"`). Đổi câu chữ thì nâng phiên bản và để trống người duyệt: mọi đợt dừng ở bước duyệt với "Mẫu tin chưa được duyệt" cho tới khi duyệt lại (POL-002, AC-F32-10) |
| Khe `su_kien` | "mưa lũ", "bão", "sạt lở", "triều cường", "ngập" (bản SMS bỏ dấu) |

Bản SMS dài nhất khi điền khe dài nhất thử ở commit `3b461f6`: 148 ký tự (tên xã 24 ký tự, "trieu cuong", hạn dạng giờ và
ngày).

## 6. Bản ghi nhật ký F32 sinh ra (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Khi nào | Payload |
|---|---|---|
| `CHECKIN:DRAFT` | Lưu nháp | `round_id`, `area_kind`, `area_size` (số thôn hay số điểm, không tọa độ, không tên thôn), `event_kind`, `deadline_minutes`, `in_area` |
| `CHECKIN:APPROVED` | Người chỉ huy duyệt | `round_id`, `approver_id`, `approver_role`, `recipients`, `template_version` |
| `CHECKIN:SENT` | Tin đầu tiên `da_gui` | `round_id`, `simulated` (thời điểm là `at` của bản ghi) |
| `CHECKIN:REPLY` | Mỗi câu trả lời | `round_id`, `household_id`, `result`, `channel`, `late`, `simulated` |
| `CHECKIN:CLOSED` | Hết hạn hoặc đóng sớm | `round_id`, `close_reason`, sáu số đếm |
| `CHECKIN:CANCELLED` | Hủy | `round_id`, `actor_id`, `reason` (đã che) |
| `CHECKIN:SIMULATOR` | Bật bộ giả lập | `round_id`, `seed`, `households`, `replies` |

Đã vào danh mục của F02 (`specs/002-decision-ledger/data-model.md` mục 3, `backend/tests/test_ledger_catalogue.py`) ngày 18/12/2026.

Mỗi tin còn có `OUTBOX` của F16 và bản ghi luật chặn khi bị chặn. Không payload nào chứa tên, số thô hay nguyên văn câu trả lời.

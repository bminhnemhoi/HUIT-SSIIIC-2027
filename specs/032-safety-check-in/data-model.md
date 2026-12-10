# Mô hình dữ liệu (Data Model): F32 — Điểm danh an toàn do người kích hoạt

**Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Mọi hợp đồng là mô hình `Strict` của Pydantic v2 (không trường lạ, kiểu chặt), đặt ở `backend/src/cuunan/checkin/models.py`,
trừ `CheckInMessage` đặt ở `backend/src/cuunan/comms/models.py` cạnh các hợp đồng tin của F16.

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
| `commune_code` | `str` | |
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

Vòng đời (một chiều): `nhap → da_duyet → dang_cho → da_dong`; `nhap → da_huy`; `da_duyet → da_huy` chỉ khi chưa tin nào
`da_gui`. Hàm chuyển duy nhất `CheckInService._move(round, to, actor)` kiểm bảng này và ghi nhật ký.

### 2.3 `CheckInTarget`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `round_id`, `household_id` | `str` | Cặp duy nhất |
| `contact_ref` | `str` | Khóa liên lạc, không phải số thô |
| `send_status` | `Literal["cho_gui", "da_gui", "chua_gui_duoc", "da_huy"]` | Lấy từ dòng hàng đợi tin ra |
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

Không có trường nguyên văn; nguyên văn nằm trong kho tin của cổng (đã che), tra qua `msg_id` của người nhận.

### 2.5 `CheckInPreview`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `in_area` | `int` | Tổng số hộ trong vùng |
| `recipients` | `list[str]` | Mã hộ có liên hệ riêng |
| `shared_contact`, `no_contact`, `open_incident`, `other_round` | `list[str]` | Mã hộ theo loại bị loại |
| `body_vi`, `sms` | `str` | Đã điền khe |
| `deadline_minutes` | `int` | |

Validator: năm danh sách rời nhau và tổng độ dài bằng `in_area`.

### 2.6 `CheckInMessage` (ở `comms/models.py`)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `round_code` | `str` | Mã đợt |
| `contact_ref` | `str` | |
| `channel` | `Channel` | |
| `template_id`, `template_version` | `str` | |
| `body_vi` | `str` | ≤ 500 ký tự, có dòng tin tự động |
| `sms` | `str` | ASCII in được, ≤ 160 ký tự, có "112" |
| `automated` | `Literal[True]` | |

## 3. Bảng lưu trữ (GĐ1, `infra/db/schema.sql`, khi F27 bật Postgres)

| Bảng | Cột chính | Chỉ mục |
|---|---|---|
| `checkin_round` | các trường của `CheckInRound`, `area` dạng JSONB | `(commune_code, state)` |
| `checkin_target` | các trường của `CheckInTarget` | Khóa chính `(round_id, household_id)`; `(contact_ref)` |
| `checkin_reply` | các trường của `CheckInReply` | `(round_id, household_id, at)` |
| `checkin_message_link` | `msg_id`, `household_id`, `round_id` | Khóa chính `msg_id` |
| `reply_prompt` (của F16) | thêm `kind`, `round_id` | `(contact_ref, sent_at)` đã có |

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

## 5. Mẫu tin `DIEM_DANH` (đề nghị Vai A duyệt, vào bộ mẫu của F16)

| Trường | Câu |
|---|---|
| `body_vi` | "Xã {xa} đang điểm danh an toàn vì {su_kien}. Trả lời 1 nếu Ổn, 2 nếu Cần giúp, 3 nếu Đã sơ tán. Hạn trả lời {han}." + dòng tin tự động |
| `sms` | "Xa {xa} diem danh an toan vi {su_kien}. Tra loi 1=On, 2=Can giup, 3=Da so tan. Han {han}. Tin tu dong. Khan cap goi 112." |
| Khe `su_kien` | "mưa lũ", "bão", "sạt lở", "triều cường", "ngập" (bản SMS bỏ dấu) |

Bản SMS dài nhất khi điền khe dài nhất thử ở commit `3b461f6`: 148 ký tự (tên xã 24 ký tự, "trieu cuong", hạn dạng giờ và
ngày).

## 6. Bản ghi nhật ký F32 sinh ra (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Khi nào | Payload |
|---|---|---|
| `CHECKIN:DRAFT` | Lưu nháp | `round_id`, băm vùng, `event_kind`, `deadline_minutes` |
| `CHECKIN:APPROVED` | Người chỉ huy duyệt | `round_id`, `approver_id`, `approver_role`, `recipients`, `template_version` |
| `CHECKIN:SENT` | Tin đầu tiên `da_gui` | `round_id`, `first_delivered_at` |
| `CHECKIN:REPLY` | Mỗi câu trả lời | `round_id`, `household_id`, `result`, `channel`, `late`, `simulated` |
| `CHECKIN:CLOSED` | Hết hạn hoặc đóng sớm | `round_id`, `close_reason`, sáu số đếm |
| `CHECKIN:CANCELLED` | Hủy | `round_id`, `actor_id` |
| `CHECKIN:SIMULATOR` | Bật bộ giả lập | `round_id`, `seed` |

Mỗi tin còn có `OUTBOX` của F16 và bản ghi luật chặn khi bị chặn. Không payload nào chứa tên, số thô hay nguyên văn câu trả lời.

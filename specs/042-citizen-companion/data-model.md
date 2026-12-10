# Mô hình dữ liệu (Phase 1): F42 — Trợ lý đồng hành phía người dân

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mã mới nằm ở `backend/src/cuunan/companion/`. Bộ trả lời đồng hành chạy trong tiến trình `cuunan-api`, trong hàng việc riêng nhận sự kiện
`message.accepted` của cổng (research.md R-02). Trang công khai ở `web/src/app/(public)/dong-hanh/` và `web/src/app/(public)/nguoi-than/`; ứng
dụng tùy chọn ở `apps/companion/` (GĐ3). Mọi hợp đồng kế thừa `Strict` (`extra="forbid"`, đóng băng) như hợp đồng miền.

## 1. Hợp đồng đã có mà F42 dùng

| Hợp đồng | Của | F42 dùng thế nào |
|---|---|---|
| `RawMessage` | F05 | Tin đến; F42 đọc văn bản đã che, kênh, khóa liên lạc; thêm `composed_at`, `companion_life_sign` (mục 3) |
| `ChannelUpdate` | F05 | `update_id` làm mã chống trùng cho tin soạn khi mất sóng và tin chuyển tiếp |
| `Incident`, `IncidentState` | F01 | "Phiếu đang mở" = sự vụ chưa ở trạng thái kết thúc |
| `MessageTemplate`, `CitizenMessage`, `OutboundItem` | F16 | Mẫu đồng hành là `MessageTemplate` có khối `companion` (mục 2.1); câu trả lời đi qua hàng tin ra của F16 |
| `ReplyRouter`, `ParsedReply` | F16 | Chạy trước trợ lý; F42 thêm ba dạng `dong_y`, `huy_theo_doi`, `ds_theo_doi` (mục 3) |
| `LastSeen` | F16 | Bằng chứng từ người thân và thiết bị; F42 thêm nguồn và `household_id` (mục 3) |
| `Household`, `HouseholdStatus`, `HouseholdState` | F38 | Trạng thái cho người thân (research.md R-12); tín hiệu thiết bị ghi `mat_lien_lac` nguồn `thiet_bi` |
| `CheckInRound` | F32 | "Đợt đã kích hoạt" cho cảm biến; nút trả lời đợt trên trang đồng hành |
| `RuleFindings`, `analyse` | F07 (`extraction/rules.py:266`) | Bước kiểm dấu hiệu (research.md R-03) |
| `LIFE_RULES` | F11 (`triage/scoring.py:75-111`) | Qua hàm bọc `life_rules_hit` (mục 3) |
| `ProposedAction`, `PolicyVerdict` | F01, F18 | Mọi tin của F42 qua POL-002 và luật tin đồng hành |
| `DecisionLogEntry` | F02 | Các bản ghi ở mục 7 |

## 2. Hợp đồng mới (`backend/src/cuunan/companion/models.py`)

### 2.1 Khối `companion` của `MessageTemplate` và `TemplateApproval`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `kind` | `CompanionKind` | `huong_dan`, `y_te`, `nguy_hiem`, `chuyen_can_bo`, `trang_thai_nguoi_than`, `vong_nguoi_than` |
| `topic` | `str` | mã chủ đề, chữ thường, gạch dưới |
| `summary` | `str` | ≤ 120 ký tự; mô tả một dòng đưa cho mô hình chọn (không phải câu chữ gửi đi) |
| `match` | `tuple[str, ...]` | cụm từ không dấu, chữ thường; rỗng với `vong_nguoi_than`, `trang_thai_nguoi_than` |
| `hazards` | `frozenset[Literal["lu", "sat_lo", "bao", "chung"]]` | không rỗng |
| `source` | `str` | tên tài liệu công khai và mục; bắt buộc với `huong_dan`, `y_te` |
| `selectable` | `bool` | `True` thì bộ chọn (quy tắc, mô hình) được chọn; `False` với mẫu chỉ hệ thống gửi (`vong_nguoi_than`, `trang_thai_nguoi_than`) |
| `variant_of` | `str \| None` | mẫu y tế không số trỏ về mẫu có số |
| `review_until` | `date` | hạn duyệt; quá hạn thì không dùng được |
| `status` | `Literal["nhap", "da_duyet", "thu_hoi"]` | vòng đời ở mục 5.1 |

Validator của danh mục (`companion/catalog.py`):

- `y_te`: không chứa chữ trong danh sách cấm (research.md R-07); cần một `TemplateApproval` vai `y_te`.
- `trang_thai_nguoi_than`: khe chỉ thuộc `{gio, ma_ho_che}`.
- Mọi mẫu: thỏa validator của F16 (bản SMS không dấu ≤ 160 ký tự, có "112", nhãn tin tự động khi dựng).
- Mã mẫu đồng hành bắt đầu bằng `DONG_HANH_` hay `NT_`.

`TemplateApproval`: `template_id`, `version`, `approver_id`, `role` (`duyet_noi_dung` hay `y_te`), `at`. Mẫu `da_duyet` khi đủ duyệt cho
đúng `version`.

### 2.2 `CommuneTemplateSetting` và `CommuneCompanionConfig`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `commune_code` | `str` | mã xã mới (F08) |
| `template_id` | `str` | khóa `(commune_code, template_id)` |
| `enabled` | `bool` | mặc định `True` với mẫu `da_duyet` |
| `set_by`, `at` | `str`, `datetime` | |

`CommuneCompanionConfig`: `commune_code`, `health_station_phone: str | None` (kiểm định dạng số Việt Nam), `sms_intake_number: str | None`
(lấy từ cấu hình kênh của F30), `still_threshold_min: int` (mặc định 180), `quiet_hours: tuple[time, time] | None` (mặc định `None`).

### 2.3 `CompanionQuestion` và `CompanionSelection`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `question_id` | `str` | `cq-<message_id>` |
| `message_id` | `str` | tin gốc của cổng; duy nhất |
| `incident_id` | `str` | phiếu đang mở; khi nhiều phiếu, phiếu người dân chọn (mẫu `CHON_MA`) |
| `contact_ref` | `str` | khóa liên lạc dạng `pii://contact/<băm>` của kho dữ liệu cá nhân (`backend/src/cuunan/nlp/normalize.py:118-122`), không phải số thật |
| `channel` | `Channel` | |
| `text_masked` | `str` | văn bản đã che; không chứa chuỗi có dáng số điện thoại (validator) |
| `received_at` | `datetime` | |
| `life_check` | `Literal["nguy_hiem", "y_te", "khong"]` | kết quả bước kiểm dấu hiệu |
| `route` | `Literal["khop_mau", "y_te", "nguy_hiem", "hang_can_bo"]` | |
| `queue_reason` | `QueueReason \| None` | bắt buộc khi `route = hang_can_bo` |
| `template_id`, `template_version` | `str \| None`, `int \| None` | mẫu đã gửi (gồm cả "Cán bộ sẽ xem") |
| `selected_by` | `Literal["quy_tac", "mo_hinh", "can_bo", "he_thong"] \| None` | |
| `rule_score`, `rule_margin` | `float \| None` | |
| `llm_runs` | `tuple[CompanionSelection, ...]` | 0 hoặc 2 phần tử |
| `release_id` | `str \| None` | bản phát hành của F37 khi có |
| `answered_at` | `datetime \| None` | |

`CompanionSelection`: `order` (`goc` hay `dao`), `code: str` (validator: thuộc tập mã dùng được lúc chọn, hoặc `KHONG_KHOP`,
`NGHI_NGUY_HIEM`), `latency_ms`, `error: Literal["timeout", "schema", "ngoai_tap"] | None`.

`QueueReason`: `khong_khop`, `hai_luot_khac`, `dau_ra_hong`, `mo_hinh_loi`, `mau_khong_dung_duoc`, `vuot_gioi_han`, `nghi_nguy_hiem`,
`hoi_ve_ho_khac`.

### 2.4 `QuestionQueueItem`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `item_id` | `str` | |
| `contact_ref`, `incident_id` | `str` | |
| `question_ids` | `tuple[str, ...]` | ≥ 1; câu cùng `contact_ref` trong 10 phút từ câu đầu |
| `reasons` | `frozenset[QueueReason]` | |
| `flag_danger` | `bool` | `True` khi có `nghi_nguy_hiem` |
| `opened_at` | `datetime` | giờ câu đầu |
| `status` | `Literal["cho", "da_tra_loi_mau", "da_goi_lai"]` | mục 5.2 |
| `handled_by`, `handled_at` | `str \| None`, `datetime \| None` | bắt buộc khi khác `cho` |
| `reply_template_id` | `str \| None` | bắt buộc khi `da_tra_loi_mau` |
| `note_masked` | `str \| None` | ghi chú khi `da_goi_lai`, ≤ 200 ký tự, đã che |

Thứ tự hàng: `flag_danger` giảm dần, mức của sự vụ (P1, `CHO_NGUOI_DUYET`, P2, P3), `opened_at` tăng dần.

### 2.5 `RelativeVerification` và `RelativeSubscription`

`RelativeVerification`: `verification_id`, `relative_ref`, `code_hash` (băm mã 6 chữ số), `expires_at` (10 phút), `attempts` (≤ 5),
`verified_at`.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `subscription_id` | `str` | |
| `relative_ref` | `str` | người thân đã xác minh |
| `invitee_ref` | `str` | số của hộ đã mời |
| `household_id` | `str \| None` | gắn khi khóa liên lạc trùng một hộ trong sổ F38 |
| `invite_code_hash` | `str` | băm mã 4 chữ số; hạn 48 giờ |
| `consent_via` | `Literal["ho_tra_loi", "can_bo_ghi"] \| None` | |
| `recorded_by`, `approved_by`, `reason` | `str \| None` | bắt buộc khi `can_bo_ghi` (`truc_xa` ghi, `chi_huy` duyệt) |
| `episode_id` | `str \| None` | đợt của F38 khi đồng ý |
| `status` | `SubscriptionStatus` | mục 5.3 |
| `created_at`, `consented_at`, `expires_at`, `ended_at` | `datetime` | `expires_at` theo research.md R-11 |
| `last_sent_state`, `last_sent_at` | `str \| None`, `datetime \| None` | để gộp 30 phút |

Ràng buộc: tối đa 5 đăng ký `dang_theo_doi` mỗi `invitee_ref`; tối đa 3 lời mời `cho_dong_y` mỗi `invitee_ref` mỗi ngày; tối đa 5 đăng ký mới
mỗi `relative_ref` mỗi ngày `[Mục tiêu]`.

### 2.6 `CompanionDevice` và `DeviceSignal` (GĐ3)

`CompanionDevice`: `device_id` (ngẫu nhiên 128 bit), `public_key` (Ed25519, 32 byte, base64), `contact_ref`, `household_id | None`,
`consent_version`, `sensors_enabled: bool`, `status: Literal["dang_dung", "da_tat", "thu_hoi"]`, `enrolled_at`.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `signal_id` | `str` | do máy sinh; duy nhất |
| `device_id`, `episode_id` | `str` | đợt phải đang mở cho vùng của hộ lúc `at` |
| `kind` | `Literal["khong_tra_loi", "tra_loi_on", "tra_loi_can_giup", "bi_he_dieu_hanh_chan"]` | |
| `at`, `received_at` | `datetime` | `at` là giờ trên máy; `received_at` giờ máy chủ |
| `battery_pct` | `int \| None` | 0–100 |
| `signature` | `str` | Ed25519 trên `(signal_id, device_id, episode_id, kind, at, battery_pct)` dạng JSON chuẩn hóa |
| `effect` | `Literal["ghi_trang_thai", "chi_bang_chung", "gop"]` | kết quả xử lý (research.md R-18) |

### 2.7 `RelayEnvelope` (GĐ4)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `msg_id` | `str` | do máy gửi sinh; duy nhất ở máy chủ |
| `sender_device_id` | `str` | thiết bị đã đăng ký |
| `created_at` | `datetime` | giờ gốc |
| `sealed` | `bytes` | sealed box cho khóa công khai của máy chủ xã; ≤ 4 KB |
| `signature` | `bytes` | Ed25519 trên `(msg_id, created_at, sealed)` |
| `hops` | `int` | 0–5 |
| `expires_at` | `datetime` | `created_at` + 24 giờ |
| `carrier_id` | `str \| None` | mã máy mang khi tới máy chủ (máy của đội hay máy người dân) |
| `received_at` | `datetime \| None` | |
| `result` | `Literal["nhan", "trung", "sai_chu_ky", "khong_mo_duoc"] \| None` | |

### 2.8 `GuideBundle`

`GuideBundle`: `commune_code`, `version` (tăng dần), `sha256` (của JSON chuẩn hóa), `templates` (`[{id, version, body_vi, sms}]` của mẫu
`huong_dan` dùng được), `fallback_chain` (`[{step, label_vi, action, target}]`, `action` thuộc `sms`, `tel`, `huong_dan`), `relay_pk` (khóa công khai X25519
của máy chủ xã, chỉ khi `RELAY_ENABLED`, GĐ4), `published_at`, `published_by`.

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ các dòng ghi chủ khác)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| `RawMessage` | thêm `composed_at: datetime \| None` (giờ soạn trên máy), `companion_life_sign: bool = False` | F05 (Hiếu Nguyễn) |
| Cổng tiếp nhận | `update_id` cho kênh web; kênh `relay` (mới, GĐ4); phát `message.accepted` sau khi ghi | F05 (Hiếu Nguyễn) |
| `MessageTemplate` | khối `companion` (mục 2.1); bộ nạp đọc thêm `data/reference/companion/templates.yaml` | F16 (Hiếu Nguyễn) |
| Tin xác nhận | đường dẫn `/dong-hanh/<mã phiếu>?k=<khóa trang>`; khóa trang ngẫu nhiên 128 bit lưu băm theo phiếu | F16 (Hiếu Nguyễn) |
| `ParsedReply` | thêm `dong_y(code)`, `huy_theo_doi`, `ds_theo_doi` | F16 (Hiếu Nguyễn) |
| `LastSeen` | `source` thêm `nguoi_than`, `thiet_bi`; thêm `household_id: str \| None`, `contact_method` | F16 (Hiếu Nguyễn) |
| `StatusSource` | thêm `thiet_bi`; sổ hộ hiện `LastSeen` nguồn `nguoi_than` như bằng chứng | F38 (Hiếu Ngô) |
| Xếp mức | hàm `life_rules_hit(findings, incident) -> tuple[str, ...]` bọc `LIFE_RULES`, không đổi luật | F11 (Minh Ngô) |
| Luật chính sách | luật tin đồng hành mới (số do chủ F18 cấp), research.md R-10 | F18 (Minh Ngô) |
| Bảng quyền | vai `duyet_noi_dung`, `y_te`; thao tác `companion.*` (contracts/companion-api.md mục 3) | F26 (Hiếu Ngô) |
| `DecisionLogEntry` | các bản ghi ở mục 7 | F02 (Minh Ngô) |
| Đánh giá tác động | hai dòng mục đích (research.md R-21) | F28 (Luân) |
| Bộ hồi quy | `eval/cases/companion/`, chế độ `companion` của `eval/provider.py`, ba ngưỡng cứng trong `eval/grade.py` | F24 (Luân) |
| Bàn trực | màn hàng câu hỏi, ô đếm "câu hỏi chờ", cờ "trợ lý thấy dấu hiệu nguy hiểm" trên dòng tin | F12 (Tiến) |
| Ứng dụng hiện trường | nhận và mang `RelayEnvelope` (GĐ4) | F29 (Hiếu Ngô) |
| Diễn tập | trợ lý chỉ dùng bản giả lập kênh; vòng người thân và ứng dụng tắt ở `run_mode = drill` | F35 (Luân) |
| CSDL, CI | tệp di chuyển cho mục 4; `tools/check_licenses.py` quét `apps/companion/` | F27 (Hiếu Nguyễn) |

## 4. Bảng Postgres (F27 bật Postgres từ GĐ2)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `companion_template_approval` | các trường của `TemplateApproval` | Khóa `(template_id, version, role, approver_id)` |
| `commune_template_setting` | các trường của 2.2 | Khóa `(commune_code, template_id)` |
| `commune_companion_config` | các trường của `CommuneCompanionConfig` | Khóa `commune_code` |
| `companion_question` | các trường của 2.3 | Duy nhất `message_id`; chỉ mục `(contact_ref, received_at)` |
| `companion_queue_item` | các trường của 2.4 | Chỉ mục `(status, flag_danger, opened_at)` |
| `companion_rate` | `contact_ref`, `window_start`, `count` | Khóa `(contact_ref, window_start)`; cập nhật cùng giao dịch với câu trả lời |
| `relative_verification` | các trường của `RelativeVerification` | Xóa sau 24 giờ |
| `relative_subscription` | các trường của 2.5 | Chỉ mục `(invitee_ref, status)`, `(household_id, status)` |
| `companion_device` | các trường của `CompanionDevice` | Duy nhất `public_key` |
| `device_signal` | các trường của 2.6 | Duy nhất `signal_id`; xóa sau đợt cộng 30 ngày |
| `relay_envelope` | các trường của 2.7 | Duy nhất `msg_id`; xóa `sealed` 7 ngày sau `received_at` |
| `guide_bundle` | các trường của 2.8 | Khóa `(commune_code, version)` |

## 5. Vòng đời

### 5.1 Mẫu đồng hành

```text
(soạn) → nhap ──(đủ duyệt cho đúng version)──► da_duyet ──(thu hồi)──► thu_hoi
             ▲                                    │
             └────────(sửa câu chữ: version + 1)───┘   (quá review_until: vẫn da_duyet nhưng không dùng được tới khi duyệt lại)
"Dùng được" = da_duyet ∧ hôm nay ≤ review_until ∧ xã chưa tắt ∧ hazards giao với loại thiên tai của đợt (hoặc không có đợt).
```

### 5.2 Mục hàng câu hỏi

```text
(câu vào hàng) → cho ──(cán bộ chọn mẫu, POL-002 và luật tin đồng hành cho phép)──► da_tra_loi_mau
                  │──(cán bộ đánh dấu)──────────────────────────────────────────► da_goi_lai
                  └──(câu mới cùng người trong 10 phút)──► cho (thêm question_id)
Câu mới sau khi mục đã xử lý mở mục mới.
```

### 5.3 Đăng ký người thân

```text
(người thân đã xác minh nhập số) → cho_dong_y ──(DONG Y <mã> từ đúng số, hay cán bộ ghi và chỉ huy duyệt)──► dang_theo_doi
                                      └──(quá 48 giờ)──► het_han_loi_moi
dang_theo_doi ──(HUY THEO DOI từ hộ, hay người thân hủy)──► da_huy
dang_theo_doi ──(đợt kết thúc + 30 ngày, hay 30 ngày ngoài đợt)──► het_han
Chỉ dang_theo_doi nhận tin trạng thái. Mọi trạng thái cuối xóa sau 30 ngày.
```

### 5.4 Phong bì chuyển tiếp (trên máy trung chuyển)

```text
(nhận qua BLE, chữ ký đúng khóa công khai đi kèm) → giu ──(gặp máy có sóng hay máy của đội)──► da_chuyen
                                                    └──(quá expires_at, hops > 5, hay bộ nhớ đầy và là tin cũ nhất)──► da_xoa
```

## 6. Ánh xạ trạng thái cho người thân

Bảng ở research.md R-12, cài trong `companion/relatives.py` (`STATUS_TEMPLATE`), có kiểm thử bao đủ mọi giá trị của `HouseholdState` và mọi
trạng thái kết thúc của F01.

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không văn bản câu hỏi, không số liên lạc, không họ tên) | Khi nào |
|---|---|---|---|
| `COMPANION:ANSWERED` | `system` / `companion` | `question_id`, `incident_id`, `template_id`, `version`, `selected_by`, `release_id` | gửi câu trả lời |
| `COMPANION:LIFE_SIGN` | `system` / `companion` | `question_id`, `incident_id`, `rules_hit` | câu đi đường nguy hiểm |
| `COMPANION:QUEUED` | `system` / `companion` | `question_id`, `item_id`, `reason` | câu vào hàng |
| `COMPANION:LLM_REJECTED` | `system` / `companion` | `question_id`, `order`, `error` | đầu ra của mô hình bị validator từ chối |
| `COMPANION:OFFICER_ANSWERED` | `truc_xa` | `item_id`, `template_id`, `version` | cán bộ trả lời bằng mẫu |
| `COMPANION:CALLED_BACK` | `truc_xa` | `item_id` | cán bộ đánh dấu đã gọi lại |
| `COMPANION:TEMPLATE_APPROVED`, `COMPANION:TEMPLATE_REVOKED` | `duyet_noi_dung`, `y_te` | `template_id`, `version`, `role`, `reason` | duyệt, thu hồi |
| `COMPANION:COMMUNE_SETTING` | `chi_huy` | `commune_code`, `key`, `from`, `to` | bật hay tắt mẫu, đặt số, ngưỡng |
| `COMPANION:GUIDE_PUBLISHED` | `duyet_noi_dung` | `commune_code`, `version`, `sha256` | phát hành gói nội dung |
| `RELATIVE:INVITED` | `system` / `companion` | `subscription_id` | gửi lời mời |
| `RELATIVE:CONSENTED` | `system` / `companion` | `subscription_id`, `household_id` | hộ trả lời đồng ý |
| `RELATIVE:CONSENT_RECORDED` | `truc_xa` | `subscription_id`, `household_id`, `approved_by`, `reason` | cán bộ ghi đồng ý trực tiếp |
| `RELATIVE:REVOKED`, `RELATIVE:EXPIRED` | `system` / `companion` | `subscription_ids`, `by` (`ho`, `nguoi_than`, `het_han`) | hủy, hết hạn |
| `RELATIVE:UPDATE_SENT` | `system` / `companion` | `subscription_id`, `template_id` | gửi tin trạng thái |
| `RELATIVE:LAST_SEEN` | `system` / `companion` | `household_id`, `contact_method`, `has_battery` | người thân gửi "lần cuối thấy" |
| `DEVICE:ENROLLED`, `DEVICE:DISABLED` | `system` / `companion` | `device_id`, `consent_version` | đăng ký, tắt |
| `DEVICE:SIGNAL` | `system` / `companion` | `signal_id`, `device_id`, `episode_id`, `kind`, `effect` | nhận tín hiệu |
| `RELAY:RECEIVED`, `RELAY:REJECTED` | `system` / `companion` | `msg_id`, `carrier_id`, `hops`, `result` | nhận phong bì |

## 8. Cấu hình và tệp dữ liệu

| Khóa (`CUUNAN_` …) | Mặc định | Ghi chú |
|---|---|---|
| `COMPANION_ENABLED` | `false` | bật bộ trả lời đồng hành; ở `run_mode = drill` chỉ dùng bản giả lập kênh |
| `COMPANION_RULE_MIN_SCORE`, `COMPANION_RULE_MIN_MARGIN` | `0.5`, `0.2` | `[Mục tiêu]` (research.md R-04) |
| `COMPANION_LLM_TIMEOUT_S` | `4` | mỗi lượt `[Mục tiêu]` |
| `COMPANION_RATE_PER_HOUR` | `6` | `[Mục tiêu]` |
| `COMPANION_QUEUE_MERGE_MIN` | `10` | `[Mục tiêu]` |
| `COMPANION_REPLY_WINDOW_H` | `24` | cửa sổ của luật tin đồng hành `[Mục tiêu]` |
| `RELATIVES_ENABLED` | `false` | bật vòng người thân; chỉ bật khi dòng DPIA đã duyệt (research.md R-21) |
| `RELATIVES_DEBOUNCE_MIN`, `RELATIVES_MAX_PER_HOUSEHOLD`, `RELATIVES_EXPIRY_DAYS` | `30`, `5`, `30` | `[Mục tiêu]` |
| `DEVICE_SIGNALS_ENABLED` | `false` | GĐ3 |
| `RELAY_ENABLED`, `RELAY_SERVER_KEY_FILE` | `false`, rỗng | GĐ4; khóa X25519 riêng của máy chủ xã |

| Tệp | Nội dung |
|---|---|
| `data/reference/companion/templates.yaml` | danh mục mẫu đồng hành (nháp và đã duyệt; duyệt ghi trong CSDL) |
| `data/reference/companion/sources.md` | danh sách tài liệu nguồn, mục, ngày truy cập |
| `backend/src/cuunan/companion/prompts/select_v1.txt` | lời nhắc chọn mã (research.md R-05) |
| `backend/src/cuunan/companion/medical.py` | danh sách từ chủ đề y tế và danh sách chữ cấm trong mẫu y tế |
| `eval/cases/companion/*.yaml` | bộ ca đánh giá đồng hành (research.md R-20) |

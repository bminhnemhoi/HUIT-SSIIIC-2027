# Mô hình dữ liệu (Phase 1): F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Đối chiếu mã**: commit `f79e2cc`

F12 không thêm hợp đồng miền ở GĐ0. Bàn trực đọc `Incident` (vai trò `VerifiedIncident`), `TriageDecision`,
`EvidenceItem`, `ExtractedRequest`, `Team`, `DecisionLogEntry` qua các biểu diễn gọn ở
`backend/src/cuunan/service/views.py`. Mục này ghi các biểu diễn đó, trường mới, và hai hợp đồng GĐ1.

## 1. Dòng hàng đợi (`incident_view`, đã có)

Trả ở `GET /api/incidents` và trong sự kiện `incident.upserted`. Các trường hiện có (`views.py:13-45`):

| Trường | Kiểu | Nguồn | Ghi chú |
|---|---|---|---|
| `incident_id`, `ticket_code`, `state` | chuỗi | `Incident` | |
| `priority` | `P1`/`P2`/`P3`/`CHO_NGUOI_DUYET` hoặc rỗng | `TriageDecision.category` | rỗng là chưa xếp |
| `urgency`, `actionability`, `abstained`, `decided_by`, `rule_hits`, `rationale_vi` | | `TriageDecision` | |
| `credibility` | số 0–1 | `Incident.credibility` | không dùng để xếp (AC-F12-08) |
| `location` | đối tượng | `Location` | xem mục 3 |
| `people_count`, `vulnerable`, `hazards`, `water_trend` | | `Incident` | |
| `reports`, `independent_sources` | số nguyên | `Incident` | |
| `result_sources` | danh sách `live`/`cached`/`rules` | `ExtractedRequest.source` của các tin đã gộp | nhãn trung thực AG7 |
| `assigned_team_id`, `first_reported_at`, `last_update_at` | | `Incident` | |

Không có số điện thoại, không có `contact_ref`, không có văn bản tin.

## 2. Chi tiết sự vụ (`incident_view(detail=True)`)

Trả ở `GET /api/incidents/{id}`, gồm dòng hàng đợi cộng các trường dưới đây.

| Trường | Trạng thái | Ghi chú |
|---|---|---|
| `criteria` | đã có | tiêu chí của U |
| `evidence[]` | đã có | `EvidenceItem` đủ trường |
| `requests[]` | đã có | `report_id`, `channel`, `received_at`, `sender_kind`, `people_count`, `vulnerable`, `hazards`, `says_already_safe`, `missing_fields`, `extraction_confidence`, `source`, `model_version`, `has_contact` |
| `requests[].text` | **mới (GĐ0, T026)** | văn bản tin đã che số điện thoại, lấy từ `store.messages[report_id].text`; rỗng nếu tin không còn trong kho |
| `override_reason` | đã có | |
| `evidence_ids` | **mới (GĐ0, T026)** | `TriageDecision.evidence_ids`; giao diện đánh dấu "được trích trong lý do" |
| `ruleset_version`, `model_version` | **mới (GĐ0, T026)** | của chính quyết định; giao diện thôi lấy `ruleset_version` từ `/api/meta` ở bảng bằng chứng |
| `ledger[]`, `pending_review` | đã có (`main.py:166-171`) | |

Quy tắc: `text` chỉ có ở chi tiết; không bao giờ có chuỗi số điện thoại thô (kiểm ở
`test_detail_has_masked_original_text`).

## 3. Vị trí trong biểu diễn

| Trường | Trạng thái | Ghi chú |
|---|---|---|
| `lat`, `lon`, `resolution`, `confidence`, `commune`, `commune_code`, `province`, `old_admin` | đã có | |
| `uncertainty_m` | **mới (F08 T016, T017, GĐ0; F12 chỉ đọc)** | `so_nha`, `thon_to`, `xa` theo diện tích từng xã khi tọa độ là tâm xã; `toa_do` 50 (trong tin) hoặc 30 (người trực ghim); Plus Code nửa đường chéo ô, tối thiểu 15 m; `khong_ro` rỗng |

Ở GĐ0, giao diện tự suy cỡ vòng từ `resolution` (T034): mọi độ phân giải dưới `toa_do` có vòng 3 km (từ 15/12/2026 chỉ là dự phòng khi máy chủ không gửi uncertainty_m).

Khung cả nước là `VN_VIEW_BOUNDS`, kinh độ 100,5–119,5°, vĩ độ 5,5–24,2°, với `VN_MIN_ZOOM` 4,2; khung nhìn dừng ở đó.
Vùng chi tiết là `MAP_MAX_BOUNDS`, kinh độ 107,2–109,8°, vĩ độ 11,9–14,0° (tỉnh Đắk Lắk cộng lề); nền ngoại tuyến chỉ
cắt đúng khung này và chỉ hiện từ mức phóng 7. Khung nhìn mở đầu là `[[108.6, 12.6], [109.5, 13.8]]`
(`web/src/lib/config.ts`). Tọa độ ngoài vùng chi tiết không được vẽ (T038, GĐ1).

## 4. Khóa xếp hàng đợi (đã có)

`sort_key` (`backend/src/cuunan/triage/scoring.py:274-279`) cho cặp (hạng mức, `-urgency`):

| Mức | Hạng |
|---|---|
| P1 | 0 |
| `CHO_NGUOI_DUYET` | 1 |
| P2 | 2 |
| P3 | 3 |
| chưa xếp | 4 (U coi là 0) |

`queue()` dùng `sorted` (ổn định), nên cùng khóa thì giữ thứ tự tạo sự vụ. Độ tin cậy không có trong khóa.

## 5. Tình trạng hệ thống (`GET /health`)

| Trường | Trạng thái | Ghi chú |
|---|---|---|
| `status`, `version`, `mode`, `llm_provider`, `llm_cache_entries`, `incidents`, `teams`, `ledger_entries`, `ledger_valid`, `flood_layer`, `now` | đã có (`main.py:90-108`) | |
| `messages` | **mới (GĐ0, T018)** | `len(store.messages)`: mọi tin đã nhận từ đầu phiên chạy |
| `boot_id`, `last_seq` | **mới (GĐ1, T022)** | mã phiên máy chủ, số thứ tự sự kiện cuối |

Bộ đếm "N tin vào · M sự vụ (K đang mở)": N là `messages`; M là số dòng của `/api/incidents`; K là số dòng có
`state` không thuộc `RESOLVED`, `REJECTED`.

## 6. Sự kiện luồng (`GET /api/events`, SSE)

| Thành phần | Giá trị |
|---|---|
| `id` | số thứ tự, tăng ngặt trong một phiên chạy của máy chủ |
| `event` | `incident.upserted`, `plan.proposed`, `plan.decided`, `outbox`, `alert`, `replay`; `hello` (mới, GĐ1) |
| `data` | JSON; `incident.upserted` mang dòng hàng đợi; `alert` mang `{kind: "P1_QUA_HAN", incident_id}` |

Quy tắc mới:

- GĐ0 (T017): `events_since(since)` trả mọi sự kiện còn giữ khi `since > last_seq` (máy chủ đã khởi động lại).
- GĐ1 (T022): sự kiện đầu mỗi kết nối là `hello` với `{boot_id, last_seq}`; kết nối không có `since` bắt đầu từ
  `last_seq`.

Trạng thái phía giao diện:

- danh sách quá hạn chỉ giữ sự vụ có `priority = P1`, `assigned_team_id` rỗng và `state` không thuộc `ASSIGNED`,
  `EN_ROUTE`, `RESOLVED`, `REJECTED` (T021);
- khi luồng mở lại thì làm mới mọi truy vấn (T019).

## 7. Hợp đồng GĐ1 (mới)

### 7.1 `HouseholdStatus` (chờ quyết, #13 mục 6.1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `household_id` | chuỗi | duy nhất trong sổ |
| `commune_code` | chuỗi | mã xã mới |
| `in_flood_zone` | đúng/sai | tính từ lớp ngập đang dùng |
| `status` | `CHUA_RO`, `DA_SO_TAN`, `O_LAI_AN_TOAN`, `CAN_HO_TRO`, `MAT_LIEN_LAC`, `DA_KIEM_TRA` | |
| `status_source` | `nguoi_dan`, `can_bo`, `doi`, `he_thong` | `he_thong` chỉ được đặt `MAT_LIEN_LAC` khi hết hạn |
| `status_at` | thời điểm | theo đồng hồ hệ thống |
| `valid_until` | thời điểm hoặc rỗng | bắt buộc khi `O_LAI_AN_TOAN` (mặc định 6 giờ, mục tiêu) |
| `cannot_self_evacuate`, `lives_alone`, `single_storey` | đúng/sai | dữ liệu nhạy cảm; chỉ dùng để xếp hàng |
| `last_contact_at` | thời điểm hoặc rỗng | dùng cho "im lặng lâu nhất" |

Lớp kế thừa `Strict` (cấm trường lạ). Validator: `O_LAI_AN_TOAN` phải có `valid_until`. Hàng rà soát gồm hộ
`in_flood_zone` có trạng thái `CHUA_RO` hoặc `MAT_LIEN_LAC`, xếp theo `cannot_self_evacuate`, `lives_alone`,
`single_storey` rồi `last_contact_at` tăng dần (rỗng trước). Độ phủ là số hộ `in_flood_zone` có trạng thái khác
`CHUA_RO`, `MAT_LIEN_LAC`, chia số hộ `in_flood_zone`. Không hàm nào tạo `Incident` từ `HouseholdStatus`.

### 7.2 Thẻ chuyển giao: dùng `HandoverCard` của F14

F12 không có hợp đồng riêng. Thẻ là `HandoverCard` ở `backend/src/cuunan/dispatch/handover.py` (F14 data-model.md), đọc
bằng GET và ghi nhận bằng POST `/api/incidents/{id}/handover`.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | chuỗi | sự vụ có thật |
| `target`, `target_name_vi`, `call` | mã, tên, số gọi | nơi nhận bảng luật gợi ý theo `Hazard`, hoặc nơi đã ghi nhận; rỗng khi bảng không có nơi khớp |
| `targets` | danh sách nơi nhận | mọi nơi trong bảng đã duyệt `data/reference/handover_targets.json`: `115`, `114`, `113`, `UBND_XA` |
| `summary_vi` | chuỗi | vị trí, số người, mức, nguy hiểm, bằng chứng, độ tin cậy; bỏ mức và độ tin cậy với người chưa đánh giá độc lập |
| `handed_over_by`, `at` | chuỗi, thời điểm | rỗng ở thẻ gợi ý; chỉ tác nhân là người (`truc_xa`, `chi_huy`) |

Khi người bấm "Đã chuyển", nhật ký có một bản ghi `HANDOVER` (F02 data-model.md mục 3.1) với `target`, `handed_over_by`,
`role`, `table_version`, `suggested`, `note` đã che số. Khóa idempotency là (sự vụ, `target`): bấm lại cùng nơi nhận, kể cả
người khác bấm, thì trả lại thẻ đã ghi. Không đổi trạng thái hay mức sự vụ, và không thêm gì vào hộp thư đi.

F36 (GĐ2+) gọi trường này là `HandoffCard.chosen`; khi làm F36 thì đọc `target`. Bảng đã duyệt chưa có tổng đài 112 và
trạm y tế xã (trạm y tế xã nằm ở lời dặn của dòng 115); thêm dòng là việc của người duyệt bảng.

# Hợp đồng: thẻ chuyển giao trung lập `handoff/v1` (F36)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/interop/handoff.py`, `graph_handoff.py`; lược đồ `docs/lien-thong/handoff-v1.schema.json`

Hợp đồng do dự án đặt khi tổng đài 113 hợp nhất chưa công bố chuẩn kết nối (research.md R-01). Bản giả lập 113 và mọi đối tác nhận thẻ
dùng hợp đồng này; khi 113 công bố chuẩn, bộ nối thật của 113 chuyển đổi từ hợp đồng này.

**Bản chạy 24/12/2026**: thân thẻ chỉ có bảy khóa `incident_id`, `security_kind`, `priority`, `people_count`, `location`, `commune_name`,
`first_report_at`, theo quyết định phạm vi của Vai A (spec.md mục "Bản chạy 24/12/2026"). Lược đồ đang dùng là
`docs/lien-thong/handoff-v1.schema.json`, sinh từ mã bằng `uv run python -m cuunan.interop --schema`. Khóa chống trùng và mã băm đi bên ngoài thân
thẻ. Các mục dưới đây là hợp đồng đầy đủ, chưa làm: phần bì (`schema`, `handoff_id`, `sent_at`, `sender`, `callback`), gói, đường truyền, đồ thị.

## 1. Thân thẻ (`application/vnd.cuunan.handoff+json`)

Khóa bắt buộc luôn có; khóa tùy chọn chỉ có khi tên trường nằm trong `PartnerProfile.field_names` (data-model.md mục 6). Lược đồ JSON đặt
`additionalProperties: false`.

| Khóa | Bắt buộc | Kiểu | Ghi chú |
|---|---|---|---|
| `schema` | có | `"handoff/v1"` | |
| `handoff_id` | có | chuỗi | |
| `card_version` | có | số nguyên ≥ 1 | |
| `sent_at` | có | thời điểm có múi giờ | |
| `doc_status` | có | `Actual` \| `Exercise` | cùng trạng thái của gói; không có `Test` |
| `sender` | có | `{unit_id, unit_name, approved_role, approved_at}` | không họ tên người duyệt |
| `incident_id`, `ticket_code`, `commune_code`, `commune_name` | tùy chọn | chuỗi | |
| `priority`, `priority_rule_codes`, `state` | tùy chọn | chuỗi, danh sách mã | |
| `people_count` | tùy chọn | số nguyên hoặc `null` (chưa rõ) | |
| `hazards`, `vulnerable` | tùy chọn | danh sách mã | mã của F01 (`Hazard`, `Vulnerable`) |
| `water_trend`, `reporter_is_victim` | tùy chọn | | |
| `location` | tùy chọn | `{lat, lon, precision, uncertainty_m, resolution}` | đã làm tròn theo `location_precision_handoff` của hồ sơ |
| `verification_status`, `credibility`, `callback_latest` | tùy chọn | | |
| `first_report_at`, `updated_at` | tùy chọn | thời điểm | |
| `message_text_redacted` | tùy chọn | chuỗi ≤ 2.000 ký tự | số đã che |
| `contact_phone` | tùy chọn | chuỗi E.164 | chỉ khi `includes_contact`; lấy từ kho dữ liệu cá nhân lúc gửi |
| `callback` | có | `{status_url}` | `POST /interop/v1/handoffs/{handoff_id}/status` |

Ví dụ (đối tác mô phỏng có cơ sở `khan_cap_tinh_mang_suc_khoe`, nên `location_precision_handoff = chinh_xac`; hồ sơ không cho số liên lạc):

```json
{
  "schema": "handoff/v1", "handoff_id": "hf-20261210-7c1a", "card_version": 1,
  "sent_at": "2026-12-10T02:43:10+07:00", "doc_status": "Exercise",
  "sender": {"unit_id": "ban-truc.dien-tap", "unit_name": "Ban Chỉ huy PTDS xã Hòa Thịnh (mô phỏng)",
             "approved_role": "chi_huy", "approved_at": "2026-12-10T02:43:02+07:00"},
  "incident_id": "inc-0042", "commune_name": "Hòa Thịnh", "priority": "P1", "people_count": 2,
  "hazards": ["mac_ket"], "location": {"lat": 13.10417, "lon": 109.21836, "precision": "chinh_xac", "uncertainty_m": 30},
  "callback": {"status_url": "http://127.0.0.1:8000/interop/v1/handoffs/hf-20261210-7c1a/status"}
}
```

## 2. Gói và đường truyền

- Thẻ là một `PackageContent` loại `handoff` trong gói EDXL-DE `distributionKind = Request`, hạn dùng 1 giờ (contracts/edxl-mapping.md mục 3).
- Gửi `POST <delivery_url>` (HTTPS) với thân là gói, các tiêu đề `Idempotency-Key` (= `PartnerHandoff.idempotency_key`) và `Content-Digest`; từ đợt 2
  thêm `Signature-Input`, `Signature` ký bằng khóa vận chuyển (contracts/partner-adapters.md mục 3).

## 3. Trả lời của đối tác

| Mã | Thân | Bộ nối hiểu |
|---|---|---|
| 201 | `{"acceptance_code": "...", "received_at": "..."}` | xong; ghi `INTEROP:HANDOFF_SENT`, `INTEROP:HANDOFF_ACK` |
| 409 | `{"acceptance_code": "..."}` của lần nhận trước | xong với mã cũ (gửi lại do mất trả lời) |
| 400, 401, 403, 422 | khuôn lỗi của đối tác | thất bại hẳn, không thử lại; `that_bai`, `INTEROP:DELIVERY_FAILED` |
| 5xx, hết giờ 10 giây `[Mục tiêu]`, mất kết nối | — | thử lại lùi dần |

Mã tiếp nhận của bản giả lập: `MP-<loại>-<6 số>` (ví dụ `MP-113-000123`); bộ nối thật từ chối mã có tiền tố `MP-` (AC-F36-27).

## 4. Trạng thái gửi về

Đối tác gọi `callback.status_url` (contracts/partner-api.md mục 2) với `status` ∈ {`da_nhan`, `da_dieu_luc_luong`, `da_dong`, `tu_choi`} và
`note_code` trong danh sách đóng (`trung_ca`, `ngoai_tham_quyen`, `da_chuyen_don_vi_khac`, `khong_lien_lac_duoc`). Trạng thái chỉ đi tới:
`da_nhan` < `da_dieu_luc_luong` < `da_dong`; `tu_choi` đứng riêng. Mỗi lần nhận: lưu `PartnerHandoffStatus`, phát sự kiện `handoff.status`
cho bàn trực, ghi `INTEROP:HANDOFF_STATUS`. Không gọi hàm chuyển trạng thái của F01 (AC-F36-24).

## 5. Đồ thị gửi thẻ (`interop_handoff`)

```text
build ──► propose ──► interrupt() ──duyệt──► approve ──► enqueue
  │          │             └──từ chối──► reject (kết thúc)
  │          └── ProposedAction(GUI_DOI_TAC, direction=day, content_kind=handoff) → HOI_NGUOI; ghi INTEROP:HANDOFF_PROPOSED
  └── dựng thân thẻ từ thẻ của F12 và sự vụ, chiếu qua field_names; includes_contact = false
approve: người duyệt là chi_huy; đặt includes_contact theo ô đánh dấu (chỉ khi allow_contact) và sensitive_ack theo các ô đánh dấu trường nhạy cảm (vulnerable, message_text_redacted); kiểm lại luật → CHO_PHEP; ghi INTEROP:HANDOFF_APPROVED
enqueue: ghi InteropDelivery cùng giao dịch với bản duyệt
```

`interrupt()` nằm trong một nút riêng `await_approval`, giống `await_approval` của đồ thị điều động (`backend/src/cuunan/graph/pipelines.py`).
Các nút `approve` và `enqueue` chạy lại được sau khi tiến trình chết trước khi lưu điểm khôi phục: bản ghi nhật ký dùng khóa chống trùng
(`handoff_id:approved`), hộp thư đi dùng `INSERT … ON CONFLICT DO NOTHING` theo `(partner_id, idempotency_key)`. Chạy lại nút sau `interrupt()`
không gửi hai lần (hiến pháp nguyên tắc V).

Trạng thái đồ thị và checkpoint chỉ giữ `contact_ref` và `includes_contact`, không giữ số (kiểm thử đọc checkpoint tìm dáng số điện thoại).
Bộ nối gọi kho dữ liệu cá nhân trong `deliver()` để điền `contact_phone` vào bản gửi, rồi bỏ số khỏi bộ nhớ.

Bản lưu và băm: gói lưu ở `interop_package`, cùng mọi `sha256` được lưu hay ghi nhật ký (kể cả `INTEROP:PACKAGE_BUILT`), đều tính trên bản
KHÔNG có `contact_phone`. `sent_at`, `dateTimeSent`, `distributionID`, `dateTimeExpires` cố định lúc duyệt. `deliver()` chèn số vào đúng một
chỗ, cùng một cách ở mọi lần thử, nên các lần gửi lại giống nhau từng byte và `Content-Digest` không đổi khi `Idempotency-Key` giữ nguyên.
Thân có số và `Content-Digest` của nó không được lưu, không ghi nhật ký. Lý do: dải số di động chỉ cỡ 10^8 đến 10^9 giá trị, nên băm SHA-256 của
bản có số vẫn dò lại được số, còn nhật ký thì không xóa được.

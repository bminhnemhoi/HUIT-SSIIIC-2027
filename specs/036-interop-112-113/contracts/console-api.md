# Hợp đồng: điểm nội bộ cho bàn trực, chỉ huy, quản trị và định dạng nhập bản đồ (F36)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/interop/console_api.py` (gắn vào `cuunan-api`), `volunteer.py`

Mọi điểm dưới `/api/interop/*` của `cuunan-api`, đòi danh tính và thao tác theo bảng quyền (research.md R-08); từ chối thì 403 theo F26 và
`AUTH:TU_CHOI`. Không điểm nào nhận mã của đối tác.

## 1. Thẻ chuyển giao gửi đối tác

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `GET /api/interop/handoff-targets?incident_id=` | `incident.read` | Nơi nhận có hồ sơ `hieu_luc` và nhận `handoff`, mà mã `HandoffCard.chosen` của thẻ nằm trong `handoff_target_codes` của hồ sơ; kèm `simulated`, danh sách trường, `allow_contact`. Mã không ánh xạ được (ví dụ `UBND_XA`) thì danh sách rỗng và giao diện không hiện nút gửi điện tử |
| `POST /api/interop/handoffs/preview` | `interop.send.propose` | Thân `{incident_id, partner_id}` → thân thẻ `handoff/v1` sẽ gửi (không có `contact_phone`, chỉ ghi "sẽ có số liên lạc nếu người duyệt đánh dấu") và danh sách trường kèm nhãn |
| `POST /api/interop/handoffs` | `interop.send.propose` | Tạo `PartnerHandoff` ở `cho_duyet`, chạy đồ thị tới `interrupt()`; trả `handoff_id`; trùng khóa chống trùng thì trả thẻ đang có |
| `GET /api/interop/handoffs?state=cho_duyet` | `interop.send.approve` | Hàng chờ duyệt của chỉ huy |
| `POST /api/interop/handoffs/{id}/approve` | `interop.send.approve` | Thân `{include_contact: bool, sensitive_ack: list[str]}` (trường nhạy cảm người duyệt đánh dấu cho thẻ này); chạy tiếp đồ thị; 409 khi thẻ không ở `cho_duyet` hay hồ sơ đã đổi phiên bản |
| `POST /api/interop/handoffs/{id}/reject` | `interop.send.approve` | Thân `{reason}`; `tu_choi_duyet` |
| `GET /api/interop/handoffs/{id}` | `incident.read` | Thẻ, trạng thái gửi, mã tiếp nhận, `statuses`, `data_drift`, `simulated` |

Sự kiện cho bàn trực qua luồng sự kiện hiện có: `handoff.state`, `handoff.status` (chỉ mã, không thân thẻ).

**Bản chạy 24/12/2026** (`backend/src/cuunan/api/routes_interop.py`). Mọi điểm cần vai cán bộ trực hoặc người chỉ huy, trừ dòng cuối:

| Điểm | Kết quả |
|---|---|
| `GET /api/interop/handoff-targets` | Một nơi nhận, `kinds` (`code`, `label_vi`, `can_send`, `call`), `field_names`, `simulated` |
| `POST /api/interop/handoffs/preview` | Thân `{incident_id, kind, adapter?}` → `can_send`, `fields` (`name`, `label_vi`, `value_vi`), `body`, `hidden_fields`; không gửi được thì `refusal_vi` và `call` (113, 114, 115) |
| `POST /api/interop/handoffs` | Cùng thân. 202 thẻ mới ở `cho_duyet` kèm `action_id`; 200 thẻ cùng nội dung đã có; 409 kèm `call` khi việc không thuộc 113; 403 khi xin kết nối thật |
| `POST /api/policy/pending/{action_id}/decision` | Điểm duyệt sẵn có của F18, chỉ người chỉ huy. 409 khi dữ liệu sự vụ đã đổi hoặc sự vụ đã đóng |
| `GET /api/interop/handoffs?incident_id=`, `GET /api/interop/handoffs/{handoff_id}` | Thẻ, `state`, `state_vi`, `call_hint_vi`, `acceptance_code`, `statuses` (`status_vi`, `at`, `source_vi`), `data_drift`, `simulated` |
| `GET /api/interop/desk` | Chế độ của bàn mô phỏng và đúng những thẻ nó đã nhận |
| `PUT /api/interop/desk` | Thân `{mode}`; người chỉ huy hoặc quản trị, chỉ khi diễn tập |

Không có `/handoffs/{id}/approve` và `/reject`.

## 2. Báo cáo, CAP đã ký, gói, bản tổng quan

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `POST /api/interop/reports/{report_id}/sign-cap` | `report.release` (F26) | `SignedDocument` (contracts/cap-signing.md mục 2) |
| `GET /api/interop/documents/{doc_id}` | `report.release` | Tệp đã ký, `application/xml`, tên tệp có "thi-diem" hay "dien-tap" khi nhãn khóa khác `that` |
| `POST /api/interop/reports/{report_id}/package` | `report.release` | Dựng gói báo cáo (EDXL-SitRep và CAP đã ký); trả `DistributionPackage` hay lỗi lược đồ |
| `POST /api/interop/sends` | `interop.send.propose` | Thân `{content_kind, ref_id, partner_ids}` → đề xuất gửi, chờ duyệt |
| `POST /api/interop/sends/{id}/approve` | `interop.send.approve` | Luật và POL-006; ghi `INTEROP:SENT`; tạo `InteropDelivery` |
| `POST /api/interop/overviews/{overview_id}/package` | `interop.send.propose` (vai cấp tỉnh) | Gói bản tổng quan của F33 |

## 3. Quản trị đối tác và khóa

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `POST /api/interop/agreements` | `interop.partner.manage` | Lưu `DataSharingAgreement`; thiếu mục bắt buộc thì 422 kèm tên mục |
| `POST /api/interop/partners` | `interop.partner.manage` | Hồ sơ phiên bản 1 ở `cho_kich_hoat` |
| `POST /api/interop/partners/{id}/versions` | `interop.partner.manage` | Phiên bản mới; chỉ thu hẹp (data-model.md mục 2.1) thì có hiệu lực ngay, còn lại (đổi `delivery_url`, `adapter`, bật `allow_contact`, đổi `location_precision_pull` hay `location_precision_handoff` chính xác hơn, thêm phạm vi, trường, vùng) ở `cho_kich_hoat` |
| `POST /api/interop/partners/{id}/activate` | `interop.partner.activate` | 403 khi người kích hoạt là người nhập phiên bản |
| `POST /api/interop/partners/{id}/suspend`, `/resume`, `/revoke` | `interop.partner.revoke` | Có hiệu lực với mã đang dùng trong `REGISTRY_CACHE_S` |
| `POST /api/interop/partners/{id}/keys`, `DELETE …/keys/{kid}` | `interop.partner.manage`, `interop.partner.revoke` | Thêm khóa (ở `cho_kich_hoat`, chưa dùng được), thu hồi khóa đối tác |
| `POST /api/interop/partners/{id}/keys/{kid}/activate` | `interop.partner.activate` | Kích hoạt khóa; 403 khi người kích hoạt là người thêm khóa; ghi `INTEROP:PARTNER_KEY_ACTIVATED` |
| `POST /api/interop/signing-keys`, `/{key_id}/activate`, `/{key_id}/revoke` | `interop.key.manage`, `interop.key.activate` | Khóa ký của đơn vị |
| `GET /api/interop/calls?partner_id=&kid=&problem_code=&from=&to=` | `interop.calls.read` | Dòng sổ lời gọi |
| `POST /api/interop/calls/verify` | `interop.calls.read` | Kiểm chuỗi và đối chiếu neo |

## 4. Bản đồ tình nguyện

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `POST /api/interop/volunteer-sources`, `PUT …/{id}` | `interop.volunteer.source` | Hồ sơ nguồn; thiếu `terms` thì 422 |
| `POST /api/interop/volunteer-imports` | `interop.volunteer.import` | `multipart/form-data` với `source_id`, `file` (≤ 20 MB `[Mục tiêu]`); trả `VolunteerImport` đang chạy |
| `GET /api/interop/volunteer-imports/{id}` | `interop.volunteer.import` | Tiến độ và báo cáo nhập |

Định dạng tệp:

- CSV: UTF-8 có hoặc không BOM; dòng đầu là tên cột; dấu phân cách `,` `;` hoặc tab (đoán từ dòng đầu); cột lấy theo `ColumnMap`.
- GeoJSON: `FeatureCollection` theo RFC 7946; mỗi `Feature` có `geometry.type = "Point"`; tọa độ `[kinh độ, vĩ độ]`; thuộc tính lấy theo
  `ColumnMap` (tên thuộc tính thay cho tên cột). Hình khác điểm thì dòng bị từ chối `dong_hong`.
- Mỗi dòng nhận thành `IntakeItem(channel=ban_do_tinh_nguyen, sender_kind=tinh_nguyen, text=<các cột text ghép>, reported_location=<tọa độ
  hoặc địa chỉ>, phone=<cột phone nếu có>, source_time=<cột time nếu có>, source_ref=<tin cũ khi là bản sửa>,
  idempotency_key=<source_id>:<row_id hoặc SHA-256 của dòng đã chuẩn hóa>)`, gửi vào `accept()` của F05 theo đợt `INTEROP_VOLUNTEER_BATCH`
  dòng mỗi `INTEROP_VOLUNTEER_BATCH_S` giây. `received_at` luôn là giờ máy chủ lúc nhận, không lấy từ tệp; giờ của nguồn vào `source_time` và hiện trên
  thẻ bằng chứng. Dòng nhập hàng loạt có `process_rank = 2` (việc nhờ F05) nên tin trực tiếp luôn được xử lý trước. Dòng nằm ngoài
  `OperatingArea` bị từ chối `ngoai_dia_ban` trước khi vào `accept()`, để một bản đồ cấp vùng không làm ngập hàng "Cần người xem".
- Nhãn nguồn của tin: "Bản đồ tình nguyện: {tên nguồn} (độ tin cậy nguồn: {mức})".

# Mô hình dữ liệu (Data Model): F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-10

Hợp đồng mới là Pydantic v2 strict (`extra="forbid"`), thời gian có múi giờ. F03 không thêm trạng thái sự vụ; bảng chuyển
thuộc F01.

## 1. `NeedsReviewItem` (mới, GĐ1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `item_id` | `str` | Duy nhất |
| `msg_id` | `str` | Tin gốc đã che số |
| `incident_id` | `str \| None` | Có khi sự vụ đã dựng từ bộ quy tắc |
| `reason` | `Literal["sai_cau_truc", "sai_nghia", "het_thoi_gian", "loi_mo_hinh", "diem_luu_hong", "chua_bat_nhan_dang", "khong_nghe_ra", "tin_thoai_qua_lon", "khong_co_am_thanh"]` | Bốn lý do cuối là của tin thoại (F20 AC-F20-10), `attempts = 0` |
| `reason_vi` | `str` | Câu tiếng Việt ngắn, ví dụ "Mô hình trả sai cấu trúc 3 lần; đã dùng bộ quy tắc" |
| `attempts` | `int` | 0 đến 2; số lần thử lại đã làm |
| `priority_at_flag` | `str \| None` | Mức của sự vụ lúc thêm; `P1` thì sự vụ giữ chỗ ở hàng P1 |
| `status` | `Literal["mo", "da_chay_lai", "da_dong"]` | |
| `created_at` | `datetime` | |
| `replaced_by` | `str \| None` | `item_id` mới sau khi chạy lại (AC-F03-14) |
| `rerun_by` | `str \| None` | Mã người bấm chạy lại |

Validator: `reason = diem_luu_hong` thì `attempts = 0`; `status = da_chay_lai` thì bắt buộc `rerun_by`.

Mục sang `da_dong` khi người trực duyệt sự vụ, hoặc khi sự vụ đóng (`RESOLVED`, `REJECTED`). Máy chủ mô hình tắt không tạo mục:
khi đó mọi tin đều chạy bằng quy tắc. Sự vụ có mức do người đặt không bị đưa lại sang `REVIEW`, chỉ có mục.

Mỗi tin có tối đa một mục `mo`; thêm lần nữa thì cập nhật `attempts` và `reason`, không thêm mục.

## 2. Trạng thái đồ thị (giữ nguyên, chỉ mang mã)

| Đồ thị | Trạng thái (`graph/pipelines.py`) | Mã luồng |
|---|---|---|
| Tiếp nhận | `msg_id`, `source`, `incident_id`, `is_new`, `state` | `msg:<msg_id>` |
| Duyệt | `incident_id`, `resolution` | `review:<incident_id>` |
| Điều động | `thread`, `plan_id`, `has_assignments`, `decision` | `dispatch:<…>`, lưu ở phần `plan_threads` của kho bền |

Không trường nào chứa văn bản tin hay số điện thoại (CC-08); `resolution` và `decision` chỉ có mã người, vai, danh sách
mã sự vụ, ghi chú do người gõ.

## 3. Lưu bền GĐ1 (theo ADR-0005)

| Tệp | Nội dung | Ghi chú |
|---|---|---|
| `<state_dir>/checkpoints.sqlite` | Điểm lưu LangGraph (`SqliteSaver`) | Ba đồ thị dùng chung, phân biệt bằng mã luồng |
| `<state_dir>/store.sqlite` | Một bảng `state(part, key, doc)`, khóa chính `(part, key)` | `part` là tên phần ở bảng dưới; `doc` là JSON của hợp đồng; thứ tự thêm giữ theo `rowid`; `PRAGMA user_version` là phiên bản lược đồ |
| `<state_dir>/vault.sqlite` | Kho dữ liệu cá nhân (`pii://…` → số điện thoại, tọa độ của ảnh) và muối tự sinh | Tệp riêng, không mã hóa; lệnh đặt lại và làm mới dữ liệu demo xóa nó, không lưu trữ |
| `<state_dir>/ledger.sqlite3` | Nhật ký quyết định (`persist_ledger`, F02) | Bắt buộc bật khi `store_backend=sqlite` |

Các phần của `store.sqlite`:

| Phần | Nội dung |
|---|---|
| `messages`, `incidents`, `incident_requests`, `plans`, `teams`, `tickets`, `outbox`, `cards`, `reports`, `pending`, `needs_review`, `idempotency`, `alerts_sent`, `msg_to_incident`, `active_card_ids` | Các bảng của `MemoryStore`. `incident_requests` là `Incident.requests`, trường khai `exclude=True` nên không có trong JSON của sự vụ |
| `plan_threads`, `held_teams`, `provenance`, `model_only`, `human_set`, `citizen_safe_at`, `ingest_results`, `pending_docs`, `report_areas`, `cap_status_reasons`, `blind_records`, `image_*`, `households`, `household_*` | Trạng thái phiên nằm ngoài các bảng, do `service/durable.py` đăng ký |
| `session` | Mã phiên, chỗ nhật ký đã tới lúc ghi, giờ kịch bản, công tắc dừng tự động hóa, chế độ đánh giá độc lập, bản CAP gần nhất, phương án hỏng điểm lưu |

Suy lại từ kho, không lưu: bản trích xuất theo tin (`_requests`), bộ nhớ của bộ gộp trùng, `_review_open` (mọi sự vụ ở
`REVIEW`). Không lưu: lớp tuyến đường (`routes`, F23 R5), sự kiện SSE, vết chạy F19.

Quy tắc ghi: một lần giữ khóa kho là một giao dịch. Chống lặp của `_send` dùng khóa trên bản ghi `OUTBOX` của nhật ký
(F02-T045), không có bảng riêng.

## 4. Khóa chống lặp

| Tác dụng phụ | Khóa |
|---|---|
| Bản ghi của nút áp dụng | `"{thread_id}:{node}:{plan_id hoặc incident_id}"` (F02 research D12) |
| Giao đội | sự vụ không còn `PROPOSED` thì bỏ qua (đã có) + khóa bản ghi `PLAN:*` |
| Tin người dân | `"{thread_id}:{template_id}:{incident_id}"` |

## 5. Bản ghi nhật ký (F02)

| Hành động | Tác nhân | Payload | Khi nào |
|---|---|---|---|
| `EXTRACT` (đã có) | mô hình hoặc hệ thống | thêm `attempts` (GĐ1) | mỗi lần trích xuất |
| `EXTRACT:LOAI` (GĐ1) | hệ thống | `msg_id`, `reason`, `attempt` | mỗi lần validator loại một đầu ra |
| `NEEDS_REVIEW:THEM` (GĐ1) | hệ thống | `item_id`, `msg_id`, `reason`, `attempts`; sự vụ ở trường `incident_id` của bản ghi | thêm mục |
| `NEEDS_REVIEW:CHAY_LAI` (GĐ1) | người bấm | `item_id`, `msg_id`, `new_item_id`, `role`; sự vụ ở trường `incident_id` của bản ghi | chạy lại |
| `ALERT:P1_QUA_HAN` (đã có, F01) | hệ thống | theo F01 | tác vụ định kỳ |

| `STORE:KHOI_PHUC` (GĐ1) | hệ thống | mã phiên trước và sau, số đếm, `undone_from_seq`, `undone_entries`, `missing_entries`, `flagged_incidents` | mỗi lần dựng lại phiên từ kho bền |

Không bản ghi nào chứa văn bản tin; chỉ mã.

## 6. Khóa cấu hình mới (`backend/src/cuunan/config.py`)

| Khóa | Mặc định | Ghi chú |
|---|---|---|
| `checkpoint_backend` | `memory` | `sqlite` cho demo và thí điểm (GĐ1) |
| `store_backend` | `memory` | `sqlite` cho demo và thí điểm (GĐ1) |
| `tick_interval_s` | `30` | [Mục tiêu]; 0 thì tắt. Khóa có từ T015; tên dự kiến `periodic_check_seconds` không dùng |
| `extract_max_retries` | `2` | Theo tiêu chí gốc; F07-T041 đọc khóa này |

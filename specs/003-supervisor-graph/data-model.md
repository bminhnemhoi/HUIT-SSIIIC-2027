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
| `reason` | `Literal["sai_cau_truc", "sai_nghia", "het_thoi_gian", "loi_mo_hinh", "diem_luu_hong"]` | |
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
| Điều động | `thread`, `plan_id`, `has_assignments`, `decision` | `dispatch:<…>`, lưu cùng `DispatchPlan` ở GĐ1 |

Không trường nào chứa văn bản tin hay số điện thoại (CC-08); `resolution` và `decision` chỉ có mã người, vai, danh sách
mã sự vụ, ghi chú do người gõ.

## 3. Lưu bền GĐ1 (theo ADR-0005)

| Tệp | Nội dung | Ghi chú |
|---|---|---|
| `<state_dir>/checkpoints.sqlite` | Điểm lưu LangGraph (`SqliteSaver`) | Ba đồ thị dùng chung, phân biệt bằng mã luồng |
| `<state_dir>/store.sqlite` | Bảng `messages`, `incidents`, `plans`, `teams`, `tickets`, `outbox`, `needs_review`, `idempotency` | Mỗi dòng: cột khóa + cột `doc` là JSON của hợp đồng |
| `<state_dir>/vault.sqlite` | Kho dữ liệu cá nhân (`contact_ref` → số) | Tệp riêng; không vào bản sao lưu kịch bản hay tệp xuất |
| `<state_dir>/ledger.jsonl` | Nhật ký (đã có, `persist_ledger`) | Kho SQLite của nhật ký nếu F02 chuyển, theo F02 |

Bảng `plans` thêm cột `thread_id` để dựng lại `_plan_threads`. Bảng `idempotency(key TEXT PRIMARY KEY, at, result)` dùng
cho `_send` (R5); bản ghi nhật ký dùng khóa của F02-T045.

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

Không bản ghi nào chứa văn bản tin; chỉ mã.

## 6. Khóa cấu hình mới (`backend/src/cuunan/config.py`)

| Khóa | Mặc định | Ghi chú |
|---|---|---|
| `checkpoint_backend` | `memory` | `sqlite` cho demo và thí điểm (GĐ1) |
| `store_backend` | `memory` | `sqlite` cho demo và thí điểm (GĐ1) |
| `periodic_check_seconds` | `30` | [Mục tiêu]; 0 thì tắt |
| `extract_max_retries` | `2` | Theo tiêu chí gốc; F07-T041 đọc khóa này |

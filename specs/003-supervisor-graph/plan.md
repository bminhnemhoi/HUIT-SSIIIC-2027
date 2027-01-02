# Kế hoạch triển khai (Implementation Plan): F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

**Nhánh**: `spec/F03-supervisor-graph` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/003-supervisor-graph/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc II, III, V, VI,
VII); ADR-0001, ADR-0002, ADR-0005, ADR-0008; F07 phương án C và F07-T041, F07-T043 (PR #20); khóa chống lặp của nhật ký
F02 (PR #18, research D12, F02-T045); hợp đồng cổng tiếp nhận của F05 (PR #23); phép kiểm I4, I5 và kịch bản P1 thiếu đội của F01
(PR #17)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

Mã đã có ba đồ thị LangGraph do mã nối cạnh: tiếp nhận (trích xuất → gộp → xếp mức → báo nhận), duyệt sự vụ và điều
động, hai đồ thị sau dừng ở `interrupt()` trước mọi tác dụng phụ. Mỗi chuyển trạng thái có một bản ghi nhật ký. Đầu ra mô
hình sai thì rơi về bộ quy tắc, nhãn `rules`, lỗi ghi vào bản ghi `EXTRACT`. Thiếu: điểm lưu và kho chỉ ở bộ nhớ nên khởi
động lại là mất; chưa thử lại có giới hạn; chưa có hàng "Cần người xem" cho lỗi trích xuất; chưa có khóa chống lặp cho
nút chạy lại; tác vụ gọi I4, I5 chỉ chạy khi phát lại kịch bản.

GĐ0 không viết mã mới cho F03. Có bốn kiểm thử khóa: thứ tự bước, gộp tin không dấu, đầu ra sai không vào kho, quyết định
thứ hai bị từ chối. Thêm một kiểm thử tác vụ định kỳ, đối chiếu với mã ứng viên trên nhánh sửa lỗi GĐ0 (README của bộ
spec mục 4.2). Thời gian S1 đo trong buổi diễn tập rút mạng.

GĐ1 làm phần còn thiếu:

- điểm lưu SQLite của LangGraph (gói `langgraph-checkpoint-sqlite` đã có trong phụ thuộc) và bản SQLite của giao diện kho
  theo ADR-0005, dựng lại luồng đang chờ khi khởi động;
- khóa chống lặp cho nút áp dụng, dùng `append(…, idempotency_key)` của F02;
- thử lại tối đa 2 lần ở F07, supervisor đọc tín hiệu "cần người xem", hàng `NeedsReviewItem`, lọc, chạy lại;
- tác vụ định kỳ I4, I5 trong vòng đời ứng dụng, không bị luồng chờ duyệt chặn; điểm lưu hỏng thì vào hàng.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho màn "Cần người xem"

**Phụ thuộc chính (Primary Dependencies)**: LangGraph (`StateGraph`, `interrupt`, `Command`; đã có); `langgraph-checkpoint-sqlite`
(đã có, GĐ1 mới dùng); thư viện chuẩn `sqlite3`, `json`, `asyncio`; Pydantic v2 cho `NeedsReviewItem`; FastAPI (vòng đời
ứng dụng cho tác vụ định kỳ); Next.js + TanStack Query (đã có)

**Lưu trữ (Storage)**: GĐ0 như hiện tại (bộ nhớ; nhật ký ra `.state/ledger.jsonl` khi `persist_ledger`). GĐ1:
`<state_dir>/checkpoints.sqlite` cho điểm lưu; `<state_dir>/store.sqlite` cho tin gốc, sự vụ, phương án, đội, phiếu, hộp
thư đi, hàng "Cần người xem"; kho dữ liệu cá nhân ở tệp riêng `<state_dir>/vault.sqlite`. Bộ nhớ vẫn là mặc định cho kiểm
thử và trình phát lại

**Kiểm thử (Testing)**: pytest `backend/tests/`: `test_supervisor_flow.py`, `test_supervisor_graph.py`,
`test_supervisor_invalid_output.py`, `test_dispatch_resume.py`, `test_periodic_checks.py`, `test_s1_timing.py` (GĐ0);
`test_needs_review.py`, `test_needs_review_api.py`, `test_restart_resume.py`, bộ kiểm thử hợp đồng kho chung (GĐ1).
Playwright `web/e2e/needs-review.spec.ts` (mới, GĐ1). Mô hình giả trong kiểm thử; không gọi mô hình thật

**Nền tảng đích (Target Platform)**: laptop demo Windows 11 chạy OFFLINE; CI ubuntu-latest; GĐ1 thí điểm một xã trên một
máy chủ cục bộ

**Loại dự án (Project Type)**: ứng dụng web gồm backend `backend/src/cuunan/` và bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: 80 tin S1 xử lý hết trong 60 giây ở chế độ dùng kết quả lưu sẵn [Mục tiêu]
(AC-F03-04); ghi điểm lưu và kho SQLite thêm dưới 20 ms mỗi tin [Mục tiêu]; dựng lại bàn trực từ thư mục trạng thái dưới 5
giây với 500 sự vụ [Mục tiêu]; tác vụ định kỳ mỗi 30 giây [Mục tiêu]

**Ràng buộc (Constraints)**: không mô hình nào chọn bước kế tiếp (nguyên tắc III); chạy OFFLINE; điểm lưu và nhật ký không
chứa dữ liệu cá nhân thô (CC-08); GĐ0 chỉ thêm kiểm thử (đóng băng mã 16:00 11/12); không đổi bảng chuyển của F01; không
thêm phụ thuộc

**Quy mô/Phạm vi (Scale/Scope)**: S1 77 tin (spec ghi 80 theo tiêu chí gốc); thí điểm một xã, vài trăm tin mỗi đợt; một
tiến trình máy chủ

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/graph/pipelines.py:43-66` | Đồ thị tiếp nhận bốn nút, cạnh cố định | Điểm lưu `InMemorySaver` (dòng 66) |
| `backend/src/cuunan/graph/pipelines.py:75-98` | Đồ thị duyệt: `ask` gọi `interrupt()` (dòng 78), `apply` gọi `apply_review` | Điểm lưu bộ nhớ (dòng 98) |
| `backend/src/cuunan/graph/pipelines.py:101-129` | Đồ thị điều động: `propose`, cạnh điều kiện `route` đọc `has_assignments`, `await_approval` gọi `interrupt()` (dòng 111), `apply` | Điểm lưu bộ nhớ (dòng 129) |
| `backend/src/cuunan/service/center.py:146-158` | Dựng kho bộ nhớ, `_review_open`, `_plan_threads`, ba đồ thị | Mã luồng đang chờ chỉ nằm trong bộ nhớ của đối tượng |
| `backend/src/cuunan/service/center.py:203-248` | `ingest`: lưu tin đã che, ghi `MSG:RECEIVED`, gọi đồ thị tiếp nhận trong khóa kho (dòng 214, 238-240) | Giữ khóa suốt lời gọi mô hình; tách khóa là F07-T043 |
| `backend/src/cuunan/service/center.py:252-272` | `step_extract` ghi `EXTRACT` với `llm_error` | Chưa có tín hiệu "cần người xem" |
| `backend/src/cuunan/service/center.py:411-420` | `_open_review` mở luồng duyệt cho sự vụ `REVIEW` | Hàng duyệt GĐ0 dùng cho làm rõ 3 |
| `backend/src/cuunan/service/center.py:646-673` | `decide_plan`: POL-004 trước khi tiếp tục; quyết định thứ hai bị từ chối (dòng 653-654) | Thông báo kỹ thuật; chưa khóa chống lặp |
| `backend/src/cuunan/service/center.py:675-723` | `apply_plan_decision`: bỏ qua sự vụ không còn `PROPOSED` | Bảo vệ một phần khi chạy lại; tin người dân `_send` chưa có khóa |
| `backend/src/cuunan/service/center.py:757-780` | `tick`: I4, I5 | Chỉ trình phát lại gọi (`replay/runner.py:89`) |
| `backend/src/cuunan/extraction/service.py:130-135` | Validator chặn đầu ra sai thì dùng bộ quy tắc | Chưa thử lại |
| `backend/src/cuunan/extraction/service.py:190-191` | `LlmError` thì dùng bộ quy tắc | Chưa thử lại |
| `backend/src/cuunan/store/memory.py:25-36` | `MemoryStore` | ADR-0005 nói có giao diện kho, mã chỉ có bản bộ nhớ |
| `backend/src/cuunan/api/main.py:41-46` | Vòng đời ứng dụng dựng bàn trực và trình phát lại | Chưa có tác vụ định kỳ |
| `backend/src/cuunan/config.py:40-41` | `state_dir`, `persist_ledger` | Thêm `checkpoint_backend`, `store_backend` ở GĐ1 |
| `backend/tests/test_center_flow.py:125` | `test_ledger_has_one_entry_per_transition` | Đã khóa AC-F03-01 |
| `backend/tests/test_state_machine.py:44` | `test_illegal_transition_rejected` | Đã khóa AC-F03-06 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới: `langgraph-checkpoint-sqlite` đã có trong `backend/pyproject.toml`; kho SQLite dùng `sqlite3` của thư viện chuẩn | Dòng khai báo điểm lưu SQLite sửa theo F28 khi T016 gộp (T031) |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Giao đội chỉ sau `interrupt()` và POL-004: `backend/tests/test_center_flow.py::test_full_rescue_flow`; sau khởi động lại vẫn vậy: `backend/tests/test_restart_resume.py::test_resume_after_restart_side_effect_once` (T011) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Đầu ra sai không vào kho: `backend/tests/test_supervisor_invalid_output.py::test_invalid_llm_output_never_stored` (T003); `NeedsReviewItem` strict ở data-model.md mục 1 |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Cạnh do mã nối: `backend/tests/test_supervisor_graph.py::test_no_model_chooses_next_step` (T002); chuyển sai bị từ chối: `backend/tests/test_state_machine.py::test_illegal_transition_rejected` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Mô hình chỉ ở nút trích xuất; xếp mức và điều động ở nút do mã gọi: `backend/src/cuunan/graph/pipelines.py:43-66` và `backend/tests/test_supervisor_graph.py::test_intake_edges_fixed_order` (T002) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Khóa chống lặp ở nút áp dụng: `backend/tests/test_restart_resume.py::test_apply_rerun_is_idempotent` (T012); duyệt đồng thời: `backend/tests/test_dispatch_resume.py::test_concurrent_approvals_one_effective` (T013) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; chạy lại nút không thêm bản ghi (T012 dùng F02-T045) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Điểm lưu và kho là tệp cục bộ; nhãn `live`, `cached`, `rules` giữ nguyên: `backend/tests/test_supervisor_invalid_output.py` (T003); số đo S1 ghi [Đã đo: …] ở T025, các số khác gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Trạng thái đồ thị chỉ mang mã (`msg_id`, `incident_id`, `plan_id`), không văn bản tin; kho dữ liệu cá nhân ở tệp riêng (data-model.md mục 3); kiểm ở `backend/tests/test_restart_resume.py` (T011 quét tệp điểm lưu không có số điện thoại) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `backend/pyproject.toml` không đổi danh sách phụ thuộc (bảng trên) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thiết kế từ mã của repo và ADR-0005; khai báo AI ở T027 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận ở tasks.md có đủ 15 AC; mỗi story viết kiểm thử trước cài đặt |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Tin không dấu trong kịch bản: `backend/tests/test_supervisor_flow.py::test_unaccented_message_merges_into_existing` (T001); lý do trong hàng và thông báo 409 bằng tiếng Việt (T013, T006) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm phụ thuộc,
không đổi bảng chuyển của F01, không đưa văn bản tin vào trạng thái đồ thị hay điểm lưu.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/003-supervisor-graph/
├── spec.md          # /speckit-specify
├── plan.md          # tệp này
├── research.md      # Phase 0
├── data-model.md    # Phase 1
├── quickstart.md    # Phase 1
├── contracts/       # Phase 1
│   └── needs-review-api.md
├── checklists/
│   └── requirements.md
└── tasks.md         # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/graph/pipelines.py             chọn điểm lưu theo cấu hình (GĐ1)
backend/src/cuunan/store/base.py                  (mới, GĐ1) giao diện kho theo ADR-0005
backend/src/cuunan/store/sqlite.py                (mới, GĐ1) bản SQLite
backend/src/cuunan/store/memory.py                hàng "Cần người xem", theo giao diện
backend/src/cuunan/service/center.py              tín hiệu cần người xem, khóa chống lặp, dựng lại luồng chờ
backend/src/cuunan/api/main.py                    tác vụ định kỳ; /api/needs-review
backend/src/cuunan/config.py                      checkpoint_backend, store_backend, periodic_check_seconds
backend/tests/test_supervisor_*.py, test_dispatch_resume.py, test_periodic_checks.py, test_s1_timing.py,
  test_needs_review*.py, test_restart_resume.py, tests/store/test_store_contract.py   (mới)
web/src/components/console/needs-review-view.tsx  (mới, GĐ1)
web/e2e/needs-review.spec.ts                      (mới, GĐ1)
```

**Quyết định cấu trúc**: giữ ba đồ thị ở `graph/`; lưu bền đặt sau giao diện kho ở `store/` đúng ADR-0005, để mã nghiệp
vụ không biết kho là bộ nhớ hay SQLite.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: ba câu làm rõ và giả định mặc định.
- R2: việc GĐ0 và việc đã có chủ ở F01, F07, F02, F05.
- R3: hàng "Cần người xem" khác hàng duyệt `REVIEW` thế nào; sự vụ P1.
- R4: lưu bền: SQLite theo ADR-0005, quan hệ với lựa chọn Postgres của F05.
- R5: khóa chống lặp khi nút áp dụng chạy lại.
- R6: dựng lại luồng đang chờ sau khởi động; điểm lưu hỏng.
- R7: tác vụ định kỳ I4, I5.
- R8: đo thời gian S1.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `NeedsReviewItem`, lý do, trạng thái đồ thị (chỉ mã), bảng SQLite, khóa chống lặp, khóa cấu hình,
  bản ghi `NEEDS_REVIEW:*`, `EXTRACT:LOAI`.
- **contracts/**: `needs-review-api.md` gồm danh sách, lọc, chạy lại, mã lỗi; giao diện kho và hàm chọn điểm lưu.
- **quickstart.md**: GĐ0 chạy kiểm thử khóa và đo S1; GĐ1 khởi động lại giữa chừng, duyệt, kiểm hàng "Cần người xem".

---
description: "Danh sách việc của F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt"
---

# Tasks: F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

**Đầu vào (Input)**: `specs/003-supervisor-graph/` gồm spec.md, plan.md, research.md, data-model.md, contracts/

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.
Kiểm thử khóa hành vi đã có thì ghi rõ "xanh trên mã hiện tại".

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

## Định dạng dòng việc

Theo mẫu của dự án (`.specify/templates/overrides/tasks-template.md`): mã việc chữ T và ba chữ số, rồi
`[P?] [USn?] [GĐ0|GĐ1|GĐ2+] [Vai X] [~Nh] mô tả — đường dẫn — DoD: …`. Mỗi việc thuộc đúng một vai; người cụ thể do trưởng
nhóm (Vai A) phân sau.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: Không có việc chuẩn bị.

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: Không có việc nền tảng chung. Lưu bền (T016, T017) là nền của User Story 3 và 4 ở GĐ1.

---

## Phase 3: User Story 1 — Mỗi tin vào đi qua chuỗi bước cố định và để lại dấu vết [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khóa bằng kiểm thử thứ tự bước cố định và việc gộp tin không dấu; các AC còn lại đã có kiểm thử.

**Kiểm thử độc lập**: phát tin qua `ingest`, đọc trạng thái sự vụ và nhật ký.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T001 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F03-05: hai tin cùng một hộ trong cửa sổ gộp, tin sau viết không dấu "cuu voi nuoc len toi mai nha", tin sau gộp vào sự vụ có sẵn và nhật ký có một bản ghi gộp — backend/tests/test_supervisor_flow.py — DoD: test_unaccented_message_merges_into_existing chạy trên mã hiện tại; đỏ thì ghi vào mục Hiện trạng và chuyển phần sửa cho F09 — bằng chứng: backend/tests/test_supervisor_flow.py::test_unaccented_message_merges_into_existing xanh (PR #64, 83b8781)
- [x] T002 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử đồ thị tiếp nhận có đúng bốn nút theo thứ tự cố định, không cạnh điều kiện nào ở luồng tiếp nhận, và cạnh điều kiện duy nhất của luồng điều động đọc trường do mã đặt — backend/tests/test_supervisor_graph.py — DoD: test_intake_edges_fixed_order và test_no_model_chooses_next_step xanh trên mã hiện tại — bằng chứng: backend/tests/test_supervisor_graph.py::test_intake_edges_fixed_order và ::test_no_model_chooses_next_step xanh (PR #64, 98228f7)

### Cài đặt

Không có việc cài đặt: hành vi đã có, story này chỉ khóa bằng kiểm thử.

**Điểm dừng**: thứ tự bước và một bản ghi mỗi chuyển được khóa.

---

## Phase 4: User Story 2 — Đầu ra sai không bao giờ vào kho [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa việc đầu ra sai không vào kho; GĐ1 thử lại tối đa 2 lần, hàng "Cần người xem" có lý do và số lần
thử, ghi việc loại vào nhật ký (phương án C, làm rõ 1).

**Kiểm thử độc lập**: mô hình giả trả đầu ra sai ở mọi lần gọi.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T003 [P] [US2] [GĐ0] [Vai E] [~1h] Viết kiểm thử khóa: mô hình giả trả đầu ra sai cấu trúc ở mọi lần gọi, rồi đầu ra đúng cấu trúc nhưng sai nghĩa; sự vụ dựng từ bộ quy tắc với nhãn `rules`, bản ghi EXTRACT có `llm_error`, kho không có đối tượng nào mang trường của đầu ra sai — backend/tests/test_supervisor_invalid_output.py — DoD: test_invalid_llm_output_never_stored xanh trên mã hiện tại — bằng chứng: backend/tests/test_supervisor_invalid_output.py::test_invalid_llm_output_never_stored xanh (PR #64, 83b8781)
- [x] T004 [P] [US2] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử phương án C: sai ở mọi lần gọi thì đúng 3 lần gọi (1 lần đầu, 2 lần thử lại), rồi hàng "Cần người xem" có mục kèm lý do và `attempts = 2`; sự vụ chưa là P1 sang `REVIEW`; sự vụ P1 giữ ở hàng P1 kèm ghi chú — backend/tests/test_needs_review.py — DoD: test_two_retries_then_needs_review và test_p1_keeps_place_with_note đỏ — bằng chứng: backend/tests/test_needs_review.py::test_two_retries_then_needs_review, test_p1_keeps_place_with_note (xfail strict chờ T007; nhánh test/hieu-f03-gd1-needs-review, c2cca7f)
- [x] T005 [P] [US2] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F03-08: đầu ra sai nghĩa (tọa độ ngoài địa bàn, nhãn P1 không có luật tính mạng) bị loại và có bản ghi EXTRACT:LOAI nêu lý do — backend/tests/test_needs_review.py — DoD: test_semantic_rejection_logged đỏ — bằng chứng: backend/tests/test_needs_review.py::test_semantic_rejection_logged (xfail strict chờ T007; c2cca7f)
- [x] T006 [P] [US2] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F03-09 qua API: mục trong hàng có văn bản đã che, lý do, số lần thử — backend/tests/test_needs_review_api.py — DoD: test_list_shows_text_reason_attempts đỏ — bằng chứng: backend/tests/test_needs_review_api.py::test_list_shows_text_reason_attempts (xfail strict chờ T008; c2cca7f)

### Cài đặt

- [x] T007 [US2] [GĐ1] [Vai B] [~2h] Supervisor đọc tín hiệu "cần người xem" của F07 (F07-T041): thêm mục `NeedsReviewItem`, chuyển `TRIAGED → REVIEW` cho sự vụ chưa là P1, ghi chú cho P1, ghi NEEDS_REVIEW:THEM và EXTRACT:LOAI — backend/src/cuunan/service/center.py — DoD: T004, T005 xanh; test_ledger_has_one_entry_per_transition xanh — bằng chứng: backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T008 [US2] [GĐ1] [Vai B] [~1h] Thêm `GET /api/needs-review` theo contracts/needs-review-api.md — backend/src/cuunan/api/main.py — DoD: T006 xanh — bằng chứng: backend/tests/test_needs_review_api.py::test_list_shows_text_reason_attempts; xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 5: User Story 3 — Dừng chờ người duyệt, tắt máy, mở lại vẫn chạy tiếp một lần duy nhất [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa việc quyết định thứ hai bị từ chối và đưa tác vụ định kỳ I4, I5 vào bàn trực (mã ứng viên); GĐ1
lưu bền điểm lưu và kho bằng SQLite, khóa chống lặp, tiếp tục sau khởi động lại đúng một lần.

**Kiểm thử độc lập**: tạo phương án, dừng ở điểm chờ, dựng lại bàn trực trên cùng thư mục trạng thái, duyệt, đếm lệnh giao.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T009 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử khóa AC-F03-11: quyết định thứ hai cho cùng phương án bị từ chối, không có lệnh giao thứ hai, nhật ký có đúng một PLAN:DA_DUYET — backend/tests/test_dispatch_resume.py — DoD: test_second_decision_rejected_no_side_effect xanh trên mã hiện tại — bằng chứng: backend/tests/test_dispatch_resume.py::test_second_decision_rejected_no_side_effect xanh (PR #64, 98228f7)
- [x] T010 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F03-15: không phát lại, P1 chưa có đội quá hạn, tác vụ định kỳ của ứng dụng chạy và sinh đúng một cảnh báo quá hạn — backend/tests/test_periodic_checks.py — DoD: test_periodic_tick_without_replay đỏ cho tới T015 — bằng chứng: backend/tests/test_periodic_checks.py::test_periodic_tick_without_replay xanh trên mã hiện tại (PR #64, 83b8781)
- [x] T011 [P] [US3] [GĐ1] [Vai E] [~2h] Viết kiểm thử AC-F03-03: bàn trực dùng điểm lưu SQLite và kho SQLite trong thư mục tạm; đề xuất phương án, bỏ đối tượng bàn trực, dựng lại trên cùng thư mục, duyệt; đúng một lệnh giao mỗi sự vụ, phương án và sự vụ còn nguyên — backend/tests/test_restart_resume.py — DoD: test_resume_after_restart_side_effect_once đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: mở lại không nhận ra luồng phương án đang chờ duyệt, coi mọi phương án đang chờ là hỏng (ở service/durable.py) thì `tests/test_restart_resume.py::test_resume_after_restart_side_effect_once` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T012 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F03-10: chạy lại nút áp dụng sau khi tác dụng phụ đã xảy ra mà điểm lưu chưa ghi; không lệnh giao, không tin người dân nào bị sinh hai lần — backend/tests/test_restart_resume.py — DoD: test_apply_rerun_is_idempotent đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: mở lại không đối chiếu nhật ký với kho, không gỡ các bản ghi vượt trước lần ghi kho (ở service/durable.py) thì `tests/test_restart_resume.py::test_apply_rerun_is_idempotent` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T013 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử hai chỉ huy cùng duyệt một phương án từ hai luồng: một quyết định có hiệu lực, người sau nhận 409 "Phương án này đã có quyết định" — backend/tests/test_dispatch_resume.py — DoD: test_concurrent_approvals_one_effective đỏ — bằng chứng: backend/tests/test_dispatch_resume.py (PR #64, d0f19ce): test_concurrent_approvals_only_one_takes_effect xanh; test_concurrent_approvals_one_effective (qua API, theo hợp đồng 409) xfail strict chờ T018
- [x] T014 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử tác vụ định kỳ vẫn chạy khi một luồng điều động đang chờ duyệt, và điểm lưu hỏng thì sự vụ liên quan vào hàng "Cần người xem", không đoán trạng thái (FR-011) — backend/tests/test_restart_resume.py — DoD: test_periodic_tick_while_plan_waiting và test_corrupt_checkpoint_goes_to_needs_review đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: vòng tác vụ định kỳ không gọi tick (ở api/main.py) thì `tests/test_restart_resume.py::test_periodic_tick_while_plan_waiting` đỏ; sự vụ của luồng mất điểm lưu không vào hàng Cần người xem (ở service/durable.py) thì `tests/test_restart_resume.py::test_corrupt_checkpoint_goes_to_needs_review` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T015 [US3] [GĐ0] [Vai B] [~0.5h] Đối chiếu commit tác vụ định kỳ gọi tick khi không phát lại trên nhánh sửa lỗi GĐ0 (README của bộ spec mục 4.2, ghi theo F01-T025) với DoD — backend/src/cuunan/api/main.py — DoD: T010 xanh; trình phát lại vẫn gọi tick như cũ; chưa gộp trước đóng băng thì chuyển T010, T015 sang GĐ1 — bằng chứng: T010 xanh trên feat/khung-du-an: lifespan của backend/src/cuunan/api/main.py gọi tick theo chu kỳ, trình phát lại vẫn gọi tick (test_replay_runner_still_ticks_after_each_message, PR #64)
- [x] T016 [US3] [GĐ1] [Vai B] [~2h] Thêm hàm chọn điểm lưu theo cấu hình `checkpoint_backend` (`memory` mặc định cho kiểm thử và phát lại, `sqlite` cho demo và thí điểm) ở `<state_dir>/checkpoints.sqlite`; mã luồng đang chờ (`_plan_threads`, `_review_open`) dựng lại từ kho khi khởi động — backend/src/cuunan/graph/pipelines.py — DoD: phần điểm lưu của T011 xanh — bằng chứng: backend/src/cuunan/store/checkpoints.py; backend/tests/test_restart_resume.py::test_resume_after_restart_side_effect_once (de503b6); xanh trên CI của PR #150 (6047edb)
- [x] T017 [US3] [GĐ1] [Vai B] [~4h] Bản SQLite của giao diện kho theo ADR-0005 (tin gốc, sự vụ, phương án, đội, phiếu, hộp thư đi, hàng "Cần người xem"), mỗi dòng là JSON của hợp đồng; kho dữ liệu cá nhân ở tệp riêng; một bộ kiểm thử hợp đồng chung chạy trên bản bộ nhớ và bản SQLite — backend/src/cuunan/store/sqlite.py — DoD: T011 xanh; bộ kiểm thử hợp đồng chung xanh cho cả hai bản — bằng chứng: backend/src/cuunan/store/sqlite.py, store/vault.py; backend/tests/store/test_store_contract.py chạy trên cả hai bản (de503b6, 80de81c); xanh trên CI của PR #150 (6047edb)
- [x] T018 [US3] [GĐ1] [Vai B] [~2h] Nút áp dụng truyền khóa chống lặp dạng "{thread_id}:{node}:{plan_id hoặc incident_id}" cho nhật ký (F02-T045); `apply_plan_decision` và `_send` bỏ qua tác dụng phụ đã có khóa; quyết định thứ hai trả 409 tiếng Việt — backend/src/cuunan/service/center.py — DoD: T012, T013 xanh; cần F02-T045 — bằng chứng: backend/tests/test_restart_resume.py::test_apply_rerun_is_idempotent, backend/tests/test_dispatch_resume.py::test_concurrent_approvals_one_effective (de503b6); xanh trên CI của PR #150 (6047edb)
- [x] T019 [US3] [GĐ1] [Vai B] [~1h] Tác vụ định kỳ chạy trong vòng đời ứng dụng, giữ khóa kho ngắn, không chờ luồng đang dừng; điểm lưu không đọc được thì thêm mục "Cần người xem" với lý do `diem_luu_hong` — backend/src/cuunan/api/main.py — DoD: T014 xanh — bằng chứng: backend/tests/test_restart_resume.py::test_periodic_tick_while_plan_waiting, test_corrupt_checkpoint_goes_to_needs_review (de503b6); xanh trên CI của PR #150 (6047edb)

---

## Phase 6: User Story 4 — Hàng "Cần người xem" đầy đủ và thử lại có kiểm soát [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: lọc theo lý do, chạy lại một tin, nhật ký ghi ai bấm chạy lại.

**Kiểm thử độc lập**: tạo ba loại lỗi (sai cấu trúc, sai nghĩa, hết thời gian), lọc và chạy lại.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T020 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F03-13: ba tin ba loại lỗi, mỗi mục có đúng lý do, lọc theo lý do trả đúng tập — backend/tests/test_needs_review_api.py — DoD: test_filter_by_reason đỏ — bằng chứng: backend/tests/test_needs_review_api.py::test_filter_by_reason (xfail strict chờ T022; c2cca7f)
- [x] T021 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F03-14: chạy lại một mục thì kết quả mới thay mục cũ, nhật ký có NEEDS_REVIEW:CHAY_LAI mang mã người bấm — backend/tests/test_needs_review_api.py — DoD: test_rerun_replaces_entry_and_logs_actor đỏ — bằng chứng: backend/tests/test_needs_review_api.py::test_rerun_replaces_entry_and_logs_actor (xfail strict chờ T022; c2cca7f)

### Cài đặt

- [x] T022 [US4] [GĐ1] [Vai B] [~1.5h] Thêm lọc theo lý do và `POST /api/needs-review/{item_id}/rerun` (chạy lại luồng tiếp nhận với mã luồng mới, giữ tin gốc) — backend/src/cuunan/api/main.py — DoD: T020, T021 xanh — bằng chứng: backend/tests/test_needs_review_api.py::test_filter_by_reason, backend/tests/test_needs_review_api.py::test_rerun_replaces_entry_and_logs_actor; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T023 [US4] [GĐ1] [Vai D] [~2h] Màn "Cần người xem" trên bàn trực: danh sách, lý do, số lần thử, lọc, nút chạy lại — web/src/components/console/needs-review-view.tsx — DoD: kiểm thử trình duyệt ở T026 xanh — bằng chứng: `web/e2e/needs-review.spec.ts` (máy chủ thật, 02/01/2027, mô hình cục bộ giả)

---

## Phase 7: User Story 5 — Thời gian xử lý trọn kịch bản đủ nhanh cho demo [GĐ0] (Ưu tiên story: Trung bình)

**Mục tiêu**: đo thời gian S1 ở chế độ dùng kết quả lưu sẵn trên laptop demo, ghi số đo.

**Kiểm thử độc lập**: phát S1 với bộ đệm đã làm nóng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T024 [P] [US5] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử đo thời gian xử lý trọn S1 qua `ingest`, chỉ chạy khi có biến môi trường bật và bộ đệm đã làm nóng, in số giây và đánh dấu thất bại khi quá 60 giây — backend/tests/test_s1_timing.py — DoD: test_s1_cached_timing báo "bỏ qua" trong CI và in số giây trên laptop demo — bằng chứng: backend/tests/test_s1_timing.py::test_s1_cached_timing bỏ qua khi không đặt CUUNAN_TIMING=1; đo thử có biến: 77 tin, toàn bộ cached, 1,9 giây (PR #64, aada0b0). Số đo chính thức vẫn ghi ở T025

### Cài đặt

- [x] T025 [US5] [GĐ0] [Vai E] [~0.5h] Chạy T024 trong buổi diễn tập rút mạng (README của bộ spec mục 4.1 bước 10) sau khi F07-T010 làm nóng bộ đệm; ghi số đo vào dòng AC-F03-04 của mục Hiện trạng với nhãn [Đã đo: …] — specs/003-supervisor-graph/spec.md — DoD: dòng AC-F03-04 có số đo và ngày đo — **Đóng không đo** (Hiếu Ngô quyết 03/01/2027, theo đề nghị bỏ buổi rút mạng ở F12 T054): AC-F03-04 trên laptop demo vẫn là "chưa đo". Trên máy phát triển: 77 tin S1 trong 4,9 giây ở OFFLINE với bộ đệm đã làm nóng [Đã đo: 03/01/2027, `87f63ba7`] — bằng chứng: `backend/tests/test_s1_timing.py`, mục Hiện trạng của specs/003-supervisor-graph/spec.md

---

## Phase 8: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T026 [GĐ1] [Vai D] [~1.5h] Viết kiểm thử trình duyệt màn "Cần người xem": danh sách, lọc, chạy lại — web/e2e/needs-review.spec.ts — DoD: chạy với máy chủ thật ở OFFLINE; chặn mọi yêu cầu ra ngoài như smoke.spec.ts — bằng chứng: `web/e2e/needs-review.spec.ts` ca "danh sach, mo su vu va doc lai" (máy chủ thật, 02/01/2027, mô hình cục bộ giả)
- [x] T027 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI cho spec, plan và tasks của F03 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F03 ghi phần trợ lý AI soạn và vai đã rà soát — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F03 ở mục 2.1; dòng spec nháp nêu rõ plan và tasks soạn bằng Opus 5.5 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T028 [GĐ0] [Vai E] [~0.5h] Chạy phần GĐ0 của quickstart ở chế độ OFFLINE — specs/003-supervisor-graph/quickstart.md — DoD: bước 1 và 2 đạt — Cập nhật 24/12: bước 1 đạt; bước 2 chờ buổi diễn tập rút mạng — **Đóng không đo** (Hiếu Ngô quyết 03/01/2027, theo đề nghị bỏ buổi rút mạng ở F12 T054): bước 2 chỉ chạy trên máy phát triển, chưa chạy trên laptop demo — bằng chứng: quyết định ghi ở specs/003-supervisor-graph/quickstart.md bước 2; `backend/tests/test_s1_timing.py`
- [x] T029 [GĐ1] [Vai E] [~1h] Chạy phần GĐ1 của quickstart sau User Story 2, 3 và 4 — specs/003-supervisor-graph/quickstart.md — DoD: bước 3 đến 5 đạt — Cập nhật 24/12: bước 3, 4 đạt; bước 5 chờ tệp `web/e2e/needs-review.spec.ts` (Vai D). — Cập nhật 25/12 (Claude, Minh chưa rà): bước 5 đạt — bằng chứng: `web/e2e/needs-review.spec.ts`, hai ca với máy chủ thật ở OFFLINE và mô hình cục bộ giả
- [x] T030 [GĐ1] [Vai A] [~0.5h] Ghi các điểm vào mới của F03 vào bảng quyền của F26 (xem hàng: `truc_xa`, `chi_huy`, `quan_tri`; chạy lại: `truc_xa`, `chi_huy`) — backend/src/cuunan/auth/permissions.py — DoD: kiểm thử duyệt mọi điểm vào của F26 xanh — bằng chứng: backend/src/cuunan/auth/permissions.py:102; backend/tests/test_rbac_routes.py; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T031 [GĐ1] [Vai A] [~0.25h] Khi T016 gộp, báo chủ F28 đổi dòng khai báo điểm lưu SQLite cho khớp mã (F28-T001, F28-T002) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: kiểm thử đối chiếu khai báo của F28 xanh — bằng chứng: dòng langgraph-checkpoint-sqlite trong docs/KHAI-BAO-SU-DUNG-AI.md (7a43059), backend/tests/test_transparency_pack.py; xanh trên CI của PR #150 (6047edb)

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T001 · Vai E · ~1h · khóa gộp tin không dấu
- T002 · Vai E · ~0.5h · khóa thứ tự bước
- T003 · Vai E · ~1h · khóa đầu ra sai không vào kho
- T009 · Vai E · ~0.5h · khóa quyết định thứ hai
- T010 · Vai E · ~0.5h · kiểm thử tác vụ định kỳ
- T015 · Vai B · ~0.5h · đối chiếu mã ứng viên tác vụ định kỳ
- T024 · Vai E · ~0.5h · kiểm thử đo thời gian S1
- T025 · Vai E · ~0.5h · đo trong buổi diễn tập rút mạng
- T027 · Vai A · ~0.5h · khai báo AI
- T028 · Vai E · ~0.5h · quickstart OFFLINE phần GĐ0

### GĐ1 (13/12 → 07/01)

- T004 · Vai E · ~1.5h · kiểm thử thử lại và hàng
- T005 · Vai E · ~0.5h · kiểm thử loại sai nghĩa
- T006 · Vai E · ~0.5h · kiểm thử API hàng
- T007 · Vai B · ~2h · supervisor đọc tín hiệu cần người xem
- T008 · Vai B · ~1h · API hàng
- T011 · Vai E · ~2h · kiểm thử khởi động lại
- T012 · Vai E · ~1h · kiểm thử chạy lại nút áp dụng
- T013 · Vai E · ~1h · kiểm thử duyệt đồng thời
- T014 · Vai E · ~1h · kiểm thử tác vụ định kỳ, điểm lưu hỏng
- T016 · Vai B · ~2h · điểm lưu SQLite
- T017 · Vai B · ~4h · kho SQLite
- T018 · Vai B · ~2h · khóa chống lặp
- T019 · Vai B · ~1h · tác vụ định kỳ trong vòng đời ứng dụng
- T020 · Vai E · ~1h · kiểm thử lọc
- T021 · Vai E · ~1h · kiểm thử chạy lại
- T022 · Vai B · ~1.5h · lọc và chạy lại
- T023 · Vai D · ~2h · màn cần người xem
- T026 · Vai D · ~1.5h · kiểm thử trình duyệt
- T029 · Vai E · ~1h · quickstart phần GĐ1
- T030 · Vai A · ~0.5h · bảng quyền F26
- T031 · Vai A · ~0.25h · khai báo điểm lưu với F28

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F03-01 | `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; `backend/tests/test_supervisor_graph.py::test_intake_edges_fixed_order` | T002 |
| AC-F03-02 | `backend/tests/test_supervisor_invalid_output.py::test_invalid_llm_output_never_stored`; `backend/tests/test_needs_review.py::test_two_retries_then_needs_review` | T003, T004, T007 |
| AC-F03-03 | `backend/tests/test_restart_resume.py::test_resume_after_restart_side_effect_once` | T011, T016, T017 |
| AC-F03-04 | `backend/tests/test_s1_timing.py::test_s1_cached_timing` | T024, T025 |
| AC-F03-05 | `backend/tests/test_supervisor_flow.py::test_unaccented_message_merges_into_existing` | T001 |
| AC-F03-06 | `backend/tests/test_state_machine.py::test_illegal_transition_rejected` | — |
| AC-F03-07 | `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` | — |
| AC-F03-08 | `backend/tests/test_needs_review.py::test_semantic_rejection_logged` | T005, T007 |
| AC-F03-09 | `backend/tests/test_needs_review_api.py::test_list_shows_text_reason_attempts` | T006, T008 |
| AC-F03-10 | `backend/tests/test_restart_resume.py::test_apply_rerun_is_idempotent` | T012, T018 |
| AC-F03-11 | `backend/tests/test_dispatch_resume.py::test_second_decision_rejected_no_side_effect`; `backend/tests/test_dispatch_resume.py::test_concurrent_approvals_one_effective` | T009, T013, T018 |
| AC-F03-12 | `backend/tests/test_center_flow.py::test_full_rescue_flow`; `backend/tests/test_api.py::test_actions_need_identity_and_role` | — |
| AC-F03-13 | `backend/tests/test_needs_review_api.py::test_filter_by_reason`; `web/e2e/needs-review.spec.ts` | T020, T022, T023, T026 |
| AC-F03-14 | `backend/tests/test_needs_review_api.py::test_rerun_replaces_entry_and_logs_actor` | T021, T022 |
| AC-F03-15 | `backend/tests/test_periodic_checks.py::test_periodic_tick_without_replay`; `backend/tests/test_restart_resume.py::test_periodic_tick_while_plan_waiting` | T010, T015, T014, T019 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: không có việc.
- **User Story 1**: không phụ thuộc.
- **User Story 2**: T007 cần tín hiệu "cần người xem" và thử lại của F07 (F07-T041); gọi mô hình ngoài khóa kho là
  F07-T043, làm cùng chủ F03 nhưng thuộc gói F07.
- **User Story 3**: T015 cần mã ứng viên trên nhánh sửa lỗi GĐ0 (README của bộ spec mục 4.2). T016 trước T017; T018 cần
  F02-T045 (khóa chống lặp của nhật ký). Nếu F05 chốt Postgres cho hàng đợi tiếp nhận ở GĐ1, T016 và T017 thêm bản
  Postgres cùng giao diện (research.md R4); không đổi mã nghiệp vụ.
- **User Story 4**: cần User Story 2 và T017.
- **User Story 5**: T025 cần F07-T010 (làm nóng bộ đệm S1) và buổi diễn tập ở README mục 4.1 bước 10.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T001, T002, T003, T009, T010, T024 khác tệp hoặc khác hàm, chạy cùng lúc được.
GĐ1: T004, T005, T006 cùng lúc; T011, T012, T013, T014 cùng lúc; T020, T021 cùng lúc.
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: chỉ khối GĐ0 (kiểm thử khóa; T015 chỉ đối chiếu mã ứng viên, không viết mã mới; T025 đo).
2. Sau 12/12: lưu bền (T016, T017) và khóa chống lặp (T018) trước, vì User Story 3 và 4 cần; rồi hàng "Cần người xem" cùng
   F07-T041; sau cùng lọc, chạy lại và màn bàn trực.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Việc GĐ0 trễ hạn đóng băng thì đổi nhãn sang [GĐ1] và chuyển khối lịch, không để treo.
- Chạy `python tools/check_specs.py --strict specs/003-supervisor-graph` trước khi đẩy.

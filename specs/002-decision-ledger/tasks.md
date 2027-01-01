---
description: "Danh sách việc của F02, nhật ký quyết định chuỗi băm"
---

# Tasks: F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Đầu vào (Input)**: `specs/002-decision-ledger/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt. Việc đã xong được ghi lại với bằng chứng đối chiếu ở commit f79e2cc; việc đánh từ 11/12 (T021, T026) ghi bằng chứng ở feat/khung-du-an, merge commit ece166c.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

## Định dạng dòng việc

<!--
  MẪU TASKS CỦA DỰ ÁN (ghi đè mẫu lõi Spec Kit). Tự kiểm: python tools/check_specs.py specs/002-decision-ledger
-->

- Mã việc T + ba chữ số, duy nhất; `[P]` chạy song song được; `[USn]` chỉ trong phase của story; `[GĐ0]` hoặc `[GĐ1]`; `[Vai X]` theo báo cáo mục 13; `[~Nh]` không quá 4 giờ.
- Việc còn mở: `… — <đường dẫn> — DoD: …`. Việc xong: `… — <đường dẫn> — bằng chứng: …`.
- Phần tích hợp dịch vụ bản đồ (luật POL-007, cổng địa chỉ) đang làm — nhánh feat/goong-geo; tệp này không có việc làm lại phần đó.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: cấu hình và đồ dùng kiểm thử chung cho mọi story.

- [x] T001 [GĐ0] [Vai B] [~0.5h] Cờ cấu hình lưu nhật ký ra tệp trong thư mục trạng thái không commit — backend/src/cuunan/config.py — bằng chứng: backend/src/cuunan/config.py:40-41; infra/docker-compose.yml:20
- [x] T002 [GĐ0] [Vai E] [~0.5h] Thêm fixture dựng nhật ký N bản ghi trong tệp lưu và đăng ký dấu perf — backend/tests/conftest.py — DoD: fixture ledger_with(n, path) dùng được ở test_ledger.py, test_ledger_store.py và test_ledger_perf.py; dấu perf khai trong backend/pyproject.toml; uv run pytest -q không báo dấu lạ — Cập nhật 22/12 (Claude, Minh chưa rà): fixture `ledger_with(n, path)` ở `backend/tests/conftest.py`, dùng ở `test_ledger.py` và `test_ledger_store.py`; `test_ledger_perf.py` tự dựng nhật ký trên từng kho nên không cần fixture. Dấu `perf` khai trong `backend/pyproject.toml`; `addopts` có `--strict-markers` nên dấu lạ làm hỏng lần chạy — bằng chứng: `backend/tests/conftest.py` fixture `ledger_with`; `backend/pyproject.toml` mục `markers`

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: đổi hợp đồng `DecisionLogEntry` (thêm `approver_id`, `inputs_hash`) mà không làm đứt chuỗi đã ghi. Chặn User Story 2 và kho lưu bền của User Story 1.

- [x] T003 [GĐ0] [Vai B] [~0.5h] Viết kiểm thử băm cố định của một bản ghi mẫu và kiểm thử validator đòi approver_id — backend/tests/test_ledger.py — DoD: test_golden_hash_unchanged_when_new_fields_empty xanh trước và sau T004; test_entry_requires_approver_for_human_decisions đỏ trước T004 — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bản ghi quyết định của người không bắt buộc approver_id; băm giữ cả khóa tùy chọn rỗng (ở domain/models.py, ledger/ledger.py) thì `tests/test_ledger.py::test_entry_requires_approver_for_human_decisions`, `tests/test_ledger.py::test_golden_hash_unchanged_when_new_fields_empty` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T004 [GĐ0] [Vai B] [~1h] Thêm approver_id và inputs_hash vào DecisionLogEntry; dạng chuẩn hóa bỏ trường mới để trống; validator đòi approver_id trùng actor_id cho quyết định của người — backend/src/cuunan/domain/models.py — DoD: T003 xanh; mọi kiểm thử cũ xanh; uv run pyright src 0 lỗi; sửa kèm hàm băm ở backend/src/cuunan/ledger/ledger.py — bằng chứng: backend/tests/test_ledger.py::test_entry_requires_approver_for_human_decisions, backend/tests/test_ledger.py::test_golden_hash_unchanged_when_new_fields_empty; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T005 [P] [GĐ0] [Vai D] [~0.5h] Thêm approver_id và inputs_hash vào kiểu LedgerEntry của bàn trực — web/src/lib/api/types.ts — DoD: pnpm typecheck xanh — Cập nhật 23/12 (Claude, Minh chưa rà): hai trường có từ `9e9cf22`; CI chạy `pnpm typecheck` ở mỗi PR — bằng chứng: `web/src/lib/api/types.ts`

---

## Phase 3: User Story 1 — Nhật ký chỉ ghi thêm, tự phát hiện mọi lần sửa hoặc xóa [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: mọi can thiệp vào kho bị chặn hoặc bị phát hiện đúng số thứ tự; khởi động lại không mất chuỗi.

**Kiểm thử độc lập**: dựng 100 bản ghi tổng hợp trong kho, can thiệp thẳng vào kho, chạy phép kiểm chứng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [US1] [GĐ0] [Vai B] [~1h] Kiểm thử chuỗi nối đúng, phát hiện sửa và xóa bản ghi trong bộ nhớ — backend/tests/test_ledger.py — bằng chứng: backend/tests/test_ledger.py::test_chain_links_and_verifies, test_tampering_is_detected, test_deleting_an_entry_is_detected
- [x] T007 [US1] [GĐ0] [Vai B] [~0.5h] Kiểm thử nạp lại từ tệp và phát hiện sửa tệp — backend/tests/test_ledger.py — bằng chứng: backend/tests/test_ledger.py::test_persists_and_reloads, test_reload_detects_file_edit
- [x] T008 [US1] [GĐ0] [Vai B] [~0.5h] Kiểm thử số bản ghi bằng số chuyển trạng thái và chuỗi hợp lệ sau phát lại S1 — backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition; backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition; backend/tests/test_replay.py::test_s1_scenario_safety_bar
- [x] T009 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F02-01 và AC-F02-05 trên 100 bản ghi trong tệp lưu: sửa, xóa ở số thứ tự 50 và chèn bản ghi giả — backend/tests/test_ledger.py — DoD: test_verify_pinpoints_tampered_seq_50, test_verify_pinpoints_deleted_seq_50, test_verify_detects_inserted_entry, test_verify_rereads_persisted_file đỏ vì lỗi chưa mang thuộc tính seq và phép kiểm chứng chưa đọc lại tệp — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: phép kiểm chứng chỉ xét bản trong bộ nhớ, không đọc lại tệp lưu (ở ledger/ledger.py) thì `tests/test_ledger.py::test_verify_pinpoints_tampered_seq_50`, `tests/test_ledger.py::test_verify_pinpoints_deleted_seq_50`, `tests/test_ledger.py::test_verify_detects_inserted_entry`, `tests/test_ledger.py::test_verify_rereads_persisted_file` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T010 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F02-02 và AC-F02-06 cho kho lưu bền: sửa, xóa, nối sai đầu chuỗi bị từ chối; mở lại kho 30 bản ghi thì ghi tiếp số 30 — backend/tests/test_ledger_store.py (mới) — DoD: test_store_rejects_update, test_store_rejects_delete, test_store_rejects_broken_link, test_reopen_continues_chain đỏ vì chưa có kho — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: kho SQLite bỏ ba trigger chặn sửa, chặn xóa, chặn nối sai; mở lại kho nạp thiếu bản ghi cuối (ở ledger/ledger.py, ledger/store.py) thì `tests/test_ledger_store.py::test_store_rejects_update`, `tests/test_ledger_store.py::test_store_rejects_delete`, `tests/test_ledger_store.py::test_store_rejects_broken_link`, `tests/test_ledger_store.py::test_reopen_continues_chain` đỏ; chỉ bản SQLite, bản Postgres của cùng kiểm thử cần `CUUNAN_DB_URL` nên bỏ qua trên máy thử (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T011 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử đo AC-F02-04: 1.000 lần ghi liên tiếp, in trung vị và p95, khẳng định trung vị không quá 5 ms [Mục tiêu] — backend/tests/test_ledger_perf.py (mới) — DoD: test_append_median_under_5ms mang dấu perf, chạy trên kho lưu bền khi đã có và trên tệp khi chưa có; số đo trên laptop demo ghi vào quickstart.md kèm nhãn [Đã đo: …] — bằng chứng: backend/tests/test_ledger_perf.py::test_append_median_under_5ms (5b2d191); xanh trên CI của feat/khung-du-an ở 9a32c5b; số đo ở specs/002-decision-ledger/quickstart.md dòng 103-104

### Cài đặt

- [x] T012 [US1] [GĐ0] [Vai B] [~2h] Nhật ký chỉ ghi thêm nối chuỗi băm có verify(), đọc theo sự vụ, nạp lại từ tệp — backend/src/cuunan/ledger/ledger.py — bằng chứng: backend/tests/test_ledger.py::test_chain_links_and_verifies, test_persists_and_reloads
- [x] T013 [US1] [GĐ0] [Vai B] [~1h] API đọc và kiểm chứng nhật ký, cờ ledger_valid ở /health, nhật ký trong chi tiết sự vụ — backend/src/cuunan/api/main.py — bằng chứng: backend/tests/test_api.py::test_reports_and_ledger, test_health_and_meta
- [x] T014 [US1] [GĐ0] [Vai D] [~1h] Bảng 200 bản ghi gần nhất có nút kiểm tra chuỗi băm, cờ nhật ký trên thanh trạng thái, dòng thời gian nhật ký của sự vụ — web/src/components/console/reports-view.tsx — bằng chứng: web/src/components/app-header.tsx:132-142; web/src/components/console/incident-detail.tsx:334; web/e2e/smoke.spec.ts (tiêu đề "Nhật ký quyết định")
- [x] T015 [US1] [GĐ0] [Vai B] [~1h] Lỗi toàn vẹn mang số thứ tự và loại lỗi; phép kiểm chứng đọc lại tệp đã lưu; API kiểm chứng trả broken_seq và reason — backend/src/cuunan/ledger/ledger.py — DoD: T009 xanh; GET /api/ledger/verify trả valid false kèm broken_seq 50 khi tệp bị sửa ở số thứ tự 50, không cần khởi động lại — bằng chứng: backend/tests/test_ledger.py::test_verify_detects_inserted_entry, backend/tests/test_ledger.py::test_verify_pinpoints_deleted_seq_50, backend/tests/test_ledger.py::test_verify_pinpoints_tampered_seq_50, backend/tests/test_ledger.py::test_verify_rereads_persisted_file; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [ ] T016 [US1] [GĐ0] [Vai E] [~3h] Kho lưu bền một tệp cho nhật ký: bảng chỉ ghi thêm, trigger chặn sửa, xóa và nối sai đầu chuỗi; mở kho thì nạp và kiểm chứng trước khi nhận ghi — backend/src/cuunan/ledger/store.py (mới) — DoD: T010 xanh; DecisionLedger dùng kho này khi CUUNAN_PERSIST_LEDGER=true; tệp JSONL cũ vẫn đọc được; Vai B duyệt mã; chưa xanh lúc 12:00 11/12 thì đổi nhãn sang GĐ1 và giữ T015 làm phương án demo — Cập nhật 24/12 (Claude, Minh chưa rà): phần mã đủ DoD, thử làm hỏng 6 chỗ đều bị bắt; sửa thêm lỗi nhập JSONL cũ bị cắt giữa chừng làm mất các bản ghi cuối; còn mở vì chưa có ghi nhận Vai B duyệt mã — bằng chứng: backend/tests/test_ledger_store.py, backend/tests/test_demo_reset.py
- [x] T017 [US1] [GĐ0] [Vai E] [~0.5h] Bật lưu nhật ký bền cho cấu hình demo và ghi cách lưu trữ chuỗi cũ giữa hai buổi demo bằng lệnh đặt lại của F27 (T031, T032), không viết lệnh lưu trữ thứ hai — backend/env.example — DoD: env.example có CUUNAN_PERSIST_LEDGER=true kèm chú thích; mục "Làm mới chuỗi giữa hai buổi demo" của quickstart.md chạy được — Cập nhật 22/12 (Claude, Minh chưa rà): `backend/env.example` có `CUUNAN_PERSIST_LEDGER=true` kèm chú thích (kho, trigger, nhập tệp cũ) và ghi rằng làm mới dữ liệu demo cất chuỗi cũ vào `ledger-archive/`. Mục 7 của quickstart chạy được trên `887e007`: `truc_xa` 403, `chi_huy` 200, chuỗi mới một bản ghi `LEDGER:CHUOI_MOI` hợp lệ, chuỗi cũ nằm ở `ledger-archive/` — bằng chứng: specs/002-decision-ledger/quickstart.md mục "Lần chạy kiểm chứng ngày 22/12/2026"

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — Ghi rõ ai quyết định gì, không lộ dữ liệu cá nhân [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: bản ghi quyết định của người có người duyệt và băm đầu vào; nhật ký không chứa số điện thoại, tên hay tọa độ thô; thời điểm theo một đồng hồ.

**Kiểm thử độc lập**: chạy luồng tiếp nhận, đề xuất, duyệt trên dữ liệu tổng hợp rồi đọc các bản ghi quyết định.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T018 [US2] [GĐ0] [Vai B] [~0.5h] Kiểm thử số điện thoại trong tin người dân không lọt vào nhật ký — backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault
- [x] T019 [US2] [GĐ0] [Vai B] [~0.5h] Kiểm thử lần đổi mức của người và lần chặn của cổng chính sách đều được ghi nhật ký — backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward; backend/tests/policy/test_engine.py::test_non_allow_verdicts_are_logged_and_enforce_raises
- [x] T020 [P] [US2] [GĐ0] [Vai B] [~1h] Viết kiểm thử AC-F02-03 và AC-F02-08: bản ghi duyệt kế hoạch, giao đội và hạ P1 có approver_id, ruleset_version, inputs_hash trùng băm của bản đề xuất — backend/tests/test_ledger_decisions.py (mới) — DoD: test_dispatch_approval_entry_has_approver_and_inputs_hash, test_assigned_transition_has_approver, test_p1_override_entry_has_approver đỏ trước T024 và T025 — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: sổ không lưu approver_id, inputs_hash và hợp đồng bản ghi không đòi hai trường đó (ở domain/models.py, ledger/ledger.py) thì `tests/test_ledger_decisions.py::test_dispatch_approval_entry_has_approver_and_inputs_hash`, `tests/test_ledger_decisions.py::test_assigned_transition_has_approver`, `tests/test_ledger_decisions.py::test_p1_override_entry_has_approver` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T021 [P] [US2] [GĐ0] [Vai C] [~0.5h] Viết kiểm thử AC-F02-09 và AC-F02-10: lý do không dấu có số điện thoại và tên sau danh xưng được che; bản ghi ghim vị trí không có tọa độ thô — backend/tests/test_ledger_redaction.py (mới) — DoD: test_free_text_is_redacted_before_ledger, test_set_location_entry_has_no_raw_coordinates đỏ trước T026 và T027 — bằng chứng: backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger (backend/tests/test_ledger_redaction.py:20, đúng câu của AC-F02-09), backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates (backend/tests/test_ledger_redaction.py:128-137 ở d2cbf13, viết dạng xfail strict nên đã đỏ trước T027; ở 1914888 nằm ở :180, chạy thường, xanh từ 33c97af, PR #61 f77f49d), gộp ở #27 ece166c (commit f8cee52 của Luân); CI backend xanh ở đầu nhánh d2cbf13. Ca che chữ vào cùng commit f8cee52 với redact.py, nên không có bằng chứng ca này đỏ trước T026. Trước ngày 17/12 chưa đánh: vế tọa độ đạt; vế che chữ chờ Vai A chấp nhận vì kiểm thử che chữ vào cùng commit với mã, như F18 T022 và quy ước ở #40 (F01 T007, F12 T012). Vai A chấp nhận ngày 17/12 theo cách đánh khi cố ý làm hỏng mã thì kiểm thử đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: sổ không che chữ tự do; bản ghi đặt vị trí mang tọa độ thô (ở ledger/ledger.py, service/center.py) thì `tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger`, `tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T022 [P] [US2] [GĐ0] [Vai C] [~0.5h] Viết kiểm thử AC-F02-11: mọi bản ghi của một lần phát lại, kể cả bản ghi chặn của cổng chính sách, mang giờ kịch bản và không đi lùi — backend/tests/test_replay.py, backend/tests/policy/test_engine.py — DoD: kiểm thử đỏ khi một bản ghi lấy giờ máy. Viết lại theo Vai A chốt phương án (b) ngày 11/12/2026 (thiết kế đồng hồ, xem T029) — bằng chứng: `backend/tests/test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window` (commit 728ae85, gộp ở PR #61 f77f49d) và `backend/tests/policy/test_engine.py::test_logged_verdicts_use_the_engine_clock` (commit eaf2d2c, PR #46), cả hai trên feat/khung-du-an 1914888, CI backend xanh; khóa thêm trong `backend/tests/test_ledger_clock.py` (commit eb19ee5, PR #91, chưa gộp): `test_every_ledger_append_passes_system_time` đọc mã nguồn, đỏ khi một lời ghi nhật ký thiếu `at=` (thử bỏ `at=` ở engine.py làm đỏ), và `test_policy_block_uses_scenario_clock_after_set_clock`

### Cài đặt

- [x] T023 [US2] [GĐ0] [Vai B] [~1h] Ghi bản ghi đổi mức của người và bản ghi duyệt hoặc từ chối kế hoạch với tác nhân là người duyệt — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_full_rescue_flow, test_human_cannot_be_silently_overridden_downward
- [x] T024 [US2] [GĐ0] [Vai B] [~1h] Ghi approver_id và inputs_hash khi duyệt hoặc từ chối kế hoạch và khi đổi mức; bản ghi đề xuất kế hoạch mang inputs_hash của kế hoạch — backend/src/cuunan/service/center.py — DoD: test_dispatch_approval_entry_has_approver_and_inputs_hash và test_p1_override_entry_has_approver xanh; inputs_hash của bản duyệt trùng bản đề xuất — bằng chứng: backend/tests/test_ledger_decisions.py::test_dispatch_approval_entry_has_approver_and_inputs_hash (5fcea07), backend/tests/test_ledger_decisions.py::test_p1_override_entry_has_approver (5fcea07); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T025 [US2] [GĐ0] [Vai B] [~0.5h] Hàm chuyển trạng thái ghi approver_id khi tác nhân là người — backend/src/cuunan/domain/state_machine.py — DoD: test_assigned_transition_has_approver xanh; backend/tests/test_state_machine.py vẫn xanh — bằng chứng: backend/tests/test_ledger_decisions.py::test_assigned_transition_has_approver (5fcea07); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T026 [US2] [GĐ0] [Vai C] [~1h] Hàm che chữ tự do cho nhật ký (số di động, số máy bàn, tên sau danh xưng có dấu và không dấu; danh sách danh xưng lấy từ policy/pii_patterns.py nếu nhánh feat/goong-geo đã gộp), gọi trong append cho khóa reason và note, không bao giờ từ chối ghi — backend/src/cuunan/ledger/redact.py (mới) — DoD: test_free_text_is_redacted_before_ledger xanh, kể cả ca số máy bàn; mẫu số máy bàn đặt một lần cạnh _PHONE trong backend/src/cuunan/nlp/normalize.py để F05 và F06 dùng lại; backend/tests/test_center_flow.py vẫn xanh — bằng chứng: backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger (backend/tests/test_ledger_redaction.py:20), backend/tests/test_ledger_redaction.py::test_redact_free_text_cases (backend/tests/test_ledger_redaction.py:52-71, hai ca số máy bàn ở :55-56), ::test_invisible_characters_do_not_hide_a_phone_from_the_ledger (:43), ::test_redaction_error_never_blocks_the_write (:105), ::test_phone_in_center_flow_never_reaches_ledger (:118); redact_payload chạy trong append trước khi băm (backend/src/cuunan/ledger/ledger.py:96, backend/src/cuunan/ledger/redact.py:84-91); mẫu LANDLINE định nghĩa một lần ở backend/src/cuunan/nlp/normalize.py:279, cùng tệp với PHONE (:30), và cổng tiếp nhận dùng chung (:273), gộp ở #27 ece166c (commit f8cee52, e43415a, a69de34, ae1e2b9); CI backend xanh ở d2cbf13 nên backend/tests/test_center_flow.py xanh. Danh xưng vẫn là danh sách riêng trong redact.py vì feat/goong-geo chưa gộp, đúng điều kiện của DoD. Hai chỗ lệch với chữ của DoD: ca số máy bàn nằm ở test_redact_free_text_cases (kiểm hàm che, không đi qua append), không ở test_free_text_is_redacted_before_ledger; LANDLINE ở normalize.py:279, cùng tệp nhưng không cạnh PHONE (:30). Che tọa độ gõ vào chữ tự do ([TỌA ĐỘ]) thêm sau ở f839944 (PR #61), ngoài phạm vi việc này
- [x] T027 [US2] [GĐ0] [Vai C] [~0.5h] Bản ghi ghim vị trí chỉ ghi mức phân giải, mã xã và băm vị trí có muối lấy từ kho dữ liệu cá nhân — backend/src/cuunan/service/center.py — DoD: test_set_location_entry_has_no_raw_coordinates xanh — bằng chứng: backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates (test_ledger_redaction.py:180 ở 1914888, không còn xfail; đỏ trước dạng xfail strict từ T021); backend/src/cuunan/service/center.py:886-895 ở 1914888 ghi SET_LOCATION bằng {from, to, commune_code, loc_hash}, loc_hash lấy từ PiiVault.location_hash (backend/src/cuunan/nlp/normalize.py:254-260 ở 1914888); commit 33c97af, gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888. Lệch D7: băm là sha256(muối ‖ tọa độ) chứ chưa phải HMAC, và khi CUUNAN_LEDGER_SALT trống thì muối ngẫu nhiên theo phiên (research.md D7, T054)
- [x] T028 [P] [US2] [GĐ0] [Vai D] [~0.5h] Hiển thị bản ghi ghim vị trí bằng mức phân giải và mã xã thay cho tọa độ — web/src/lib/vocab.ts — DoD: pnpm lint và pnpm typecheck xanh; dòng "Ghim vị trí" không còn hiện tọa độ — bằng chứng: web/src/lib/vocab.ts:395-402 ở 1914888 (SET_LOCATION hiện "mức cũ → mức mới · mã xã", không tọa độ, không băm vị trí), web/test/ledger-vocab.test.mjs:64-70 ("ghim vị trí trong nhật ký không hiện tọa độ"); commit 66b2eb2, gộp ở PR #61 f77f49d; CI web (lint, typecheck, test, build) xanh ở f77f49d, c4fa129 và 1914888
- [x] T029 [US2] [GĐ0] [Vai B] [~0.5h] Mọi nơi ghi nhật ký truyền thời điểm theo đồng hồ chung của hệ thống (`at=self.now()`), cổng chính sách nhận `clock=self.now`; `DecisionLedger` không giữ đồng hồ riêng — backend/src/cuunan/service/center.py, backend/src/cuunan/policy/engine.py — DoD: T022 xanh; không lời ghi nào trong src/ thiếu `at=`. Viết lại theo Vai A chốt phương án (b) ngày 11/12/2026: thiết kế (b) đã có trong mã, nên không đổi `DecisionLedger` (research.md D8, cập nhật 11/12) — bằng chứng: PolicyEngine(…, clock=self.now) ở center.py (eaf2d2c); mọi lời ghi trong src/ đều có `at=` (kiểm bằng AST); `backend/tests/test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window` (commit 728ae85, gộp ở PR #61 f77f49d) và `backend/tests/policy/test_engine.py::test_logged_verdicts_use_the_engine_clock` (commit eaf2d2c, PR #46), cả hai trên feat/khung-du-an 1914888, CI backend xanh

**Điểm dừng**: User Story 2 chạy và kiểm thử được độc lập.

---

## Phase 5: User Story 3 — Xuất nhật ký, kiểm chứng độc lập và kiểm toán bất biến [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: giám khảo nhận tệp nhật ký đầy đủ và tự kiểm chứng; neo chống cắt đuôi; kiểm toán AG4, I1, I6 trên nhật ký.

**Kiểm thử độc lập**: xuất nhật ký sau một lần phát lại S1, sửa tệp, chạy công cụ kiểm chứng độc lập.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T030 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F02-12 và AC-F02-14: xuất đủ chuỗi kèm tóm tắt; vai không đủ quyền bị chặn; lần xuất và lần chặn đều có bản ghi — backend/tests/test_api.py — DoD: test_ledger_export_full_chain, test_ledger_export_requires_role đỏ vì chưa có endpoint — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: xuất nhật ký bỏ bản ghi đầu chuỗi và không kiểm vai ledger.export (ở ledger/ledger.py, service/center.py) thì `tests/test_api.py::test_ledger_export_full_chain`, `tests/test_api.py::test_ledger_export_requires_role` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T031 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F02-13 cho công cụ kiểm chứng độc lập: tệp sửa một ký tự ở số thứ tự 120 bị báo đúng vị trí; tệp nguyên cho cùng đầu chuỗi — backend/tests/test_verify_ledger_tool.py (mới) — DoD: test_tool_matches_ledger_verify (chuỗi mẫu có một bản ghi mang số thực nhỏ như 1e-05 trong nội dung), test_tool_pinpoints_seq_120 đỏ vì chưa có công cụ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: công cụ kiểm độc lập không sắp khóa khi băm (lệch dạng chuẩn hóa) (ở tools/verify_ledger.py) thì `tests/test_verify_ledger_tool.py::test_tool_matches_ledger_verify` đỏ; công cụ kiểm độc lập bỏ phép so băm (ở tools/verify_ledger.py) thì `tests/test_verify_ledger_tool.py::test_tool_pinpoints_seq_120` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T032 [P] [US3] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F02-15: báo cáo nhanh in neo; cắt đuôi hoặc viết lại chuỗi sau đó bị phát hiện khi đối chiếu — backend/tests/test_sitrep_anchor.py (mới) — DoD: test_sitrep_anchor_detects_tail_truncation, test_anchor_detects_full_rewrite đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: đối chiếu neo coi chuỗi ngắn là khớp và chỉ so số thứ tự, không so băm (ở reports/sitrep.py) thì `tests/test_sitrep_anchor.py::test_sitrep_anchor_detects_tail_truncation`, `tests/test_sitrep_anchor.py::test_anchor_detects_full_rewrite` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T033 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F02-16: kiểm toán AG4, I1, I6 trên nhật ký dựng tay và trên phát lại S1 — backend/tests/test_ledger_audit.py (mới) — DoD: test_audit_flags_system_p1_downgrade đỏ trước T038; test_s1_replay_has_no_invariant_violation đánh dấu xfail strict cho tới khi F11 sửa lỗi tự hạ P1 — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bộ kiểm toán không bắt lần hệ thống hạ P1; chuyển sang ASSIGNED không ghi người duyệt và hợp đồng bản ghi không đòi (ở domain/models.py, domain/state_machine.py, ledger/audit.py) thì `tests/test_ledger_audit.py::test_audit_flags_system_p1_downgrade`, `tests/test_ledger_audit.py::test_s1_replay_has_no_invariant_violation` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T034 [P] [US3] [GĐ1] [Vai D] [~1h] Viết kiểm thử giao diện: nút "Xuất nhật ký" tải tệp; đầu chuỗi trong tệp trùng đầu chuỗi đang hiện — web/e2e/ledger.spec.ts (mới) — DoD: chặn mọi yêu cầu ra Internet; đỏ vì chưa có nút — bằng chứng: `web/e2e/ledger.spec.ts` ca "xuat nhat ky: dau chuoi trong tep trung dau chuoi dang hien" (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T035 [US3] [GĐ1] [Vai B] [~2h] Endpoint xuất toàn bộ nhật ký dạng mỗi dòng một bản ghi kèm tóm tắt, qua cổng chính sách XUAT_BAO_CAO, ghi bản ghi xuất — backend/src/cuunan/api/main.py — DoD: T030 xanh; không giới hạn 5.000 bản ghi; trả theo luồng — bằng chứng: backend/tests/test_api.py::test_ledger_export_full_chain, backend/tests/test_api.py::test_ledger_export_requires_role; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T036 [US3] [GĐ1] [Vai E] [~2h] Công cụ kiểm chứng độc lập chỉ dùng thư viện chuẩn, đọc tệp xuất, tái lập dạng chuẩn hóa theo contracts/ledger-canonical-form.md — tools/verify_ledger.py (mới) — DoD: T031 xanh; chạy được bằng python không cần backend/.venv — bằng chứng: backend/tests/test_verify_ledger_tool.py::test_tool_matches_ledger_verify, backend/tests/test_verify_ledger_tool.py::test_tool_pinpoints_seq_120; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T037 [US3] [GĐ1] [Vai D] [~2h] Nút "Xuất nhật ký" (chỉ hiện với chi_huy và quan_tri) và đầu chuỗi đầy đủ, sao chép được — web/src/components/console/reports-view.tsx — DoD: T034 xanh; pnpm lint và pnpm typecheck xanh — bằng chứng: `web/e2e/ledger.spec.ts`, sáu ca, gồm vai không được xuất và chuỗi đứt (máy chủ thật, 02/01/2027)
- [x] T038 [US3] [GĐ1] [Vai E] [~1.5h] Hàm kiểm toán bất biến AG4, I1, I6 trên nhật ký; đưa số vi phạm vào báo cáo phát lại — backend/src/cuunan/ledger/audit.py (mới) — DoD: test_audit_flags_system_p1_downgrade xanh; cuunan-replay --json in ledger_violations — bằng chứng: backend/tests/test_ledger_audit.py::test_audit_flags_system_p1_downgrade (bfe46a4); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T039 [US3] [GĐ1] [Vai B] [~1h] Báo cáo nhanh in neo đầu chuỗi (số thứ tự, băm) và hàm đối chiếu neo với nhật ký — backend/src/cuunan/reports/sitrep.py — DoD: T032 xanh — bằng chứng: backend/tests/test_sitrep_anchor.py::test_anchor_detects_full_rewrite, backend/tests/test_sitrep_anchor.py::test_sitrep_anchor_detects_tail_truncation; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: User Story 3 chạy và kiểm thử được độc lập.

---

## Phase 6: User Story 4 — Kho thí điểm dùng chung vẫn chỉ ghi thêm [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: lược đồ thí điểm thật sự chặn sửa, xóa với tài khoản ứng dụng; ghi đồng thời không phân nhánh; nút chạy lại không ghi trùng.

**Kiểm thử độc lập**: dựng CSDL thí điểm trong CI, đăng nhập bằng tài khoản ứng dụng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T040 [P] [US4] [GĐ1] [Vai E] [~2h] Viết kiểm thử tích hợp AC-F02-17 và AC-F02-18 trên CSDL thí điểm bằng tài khoản ứng dụng — backend/tests/test_pilot_audit_log.py (mới) — DoD: test_app_role_cannot_update_or_delete, test_concurrent_writers_do_not_fork bỏ qua khi thiếu CUUNAN_DB_URL; đỏ trên lược đồ hiện tại vì khóa dòng ở trigger nối chuỗi cần quyền sửa — Cập nhật 22/12 (Claude, Minh chưa rà): không đỏ trước trong lịch sử (kiểm thử vào be900d7 cùng lúc với lược đồ đã sửa). Thử làm hỏng ngày 22/12 trên CSDL dựng từ ảnh `infra/db` (Docker trên máy, Vai A đồng ý), mỗi lượt sửa `infra/db/schema.sql` rồi dựng lại CSDL: (1) bỏ cả hai trigger chặn sửa, xóa, làm rỗng và lệnh REVOKE: `test_app_role_cannot_update_or_delete` đỏ; (2) bỏ trigger nối chuỗi: `test_app_role_cannot_update_or_delete` đỏ (nối sai băm và nhảy số được nhận); (3) bỏ cả khóa tư vấn và khóa chính của `seq`: `test_concurrent_writers_do_not_fork` đỏ. Bỏ riêng khóa tư vấn thì khóa chính vẫn chặn rẽ nhánh, nên hai lớp được phá cùng lúc — bằng chứng: `backend/tests/test_pilot_audit_log.py::test_app_role_cannot_update_or_delete`, `backend/tests/test_pilot_audit_log.py::test_concurrent_writers_do_not_fork`
- [x] T041 [P] [US4] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F02-19: nút áp dụng quyết định chạy lại sau khi đã ghi nhật ký không sinh bản ghi trùng — backend/tests/test_ledger_decisions.py — DoD: test_replayed_apply_node_does_not_duplicate_entry đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bỏ cả ba lớp chống lặp (tra khóa trước khi áp dụng, kiểm phương án còn DE_XUAT, khóa lúc ghi): nút áp dụng chạy lại ghi trùng (ở ledger/ledger.py, service/center.py) thì `tests/test_ledger_decisions.py::test_replayed_apply_node_does_not_duplicate_entry` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T042 [US4] [GĐ1] [Vai B] [~2h] Sửa trigger nối chuỗi (khóa tư vấn thay khóa dòng, SECURITY DEFINER với search_path cố định, tên bảng đủ schema); thêm cột approver_id, inputs_hash; vai trò đăng nhập riêng cho ứng dụng — infra/db/schema.sql — DoD: test_app_role_cannot_update_or_delete xanh; backend/tests/test_schema_sql.py vẫn xanh — bằng chứng: backend/tests/test_pilot_audit_log.py::test_app_role_cannot_update_or_delete (be900d7); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T043 [US4] [GĐ1] [Vai B] [~3h] Bộ chuyển kho nhật ký cho CSDL thí điểm sau giao diện repository, chạy cùng bộ kiểm thử với kho một tệp — backend/src/cuunan/store/ledger_pg.py (mới) — DoD: test_ledger_store.py tham số hóa trên cả hai kho và xanh; test_concurrent_writers_do_not_fork xanh; trình điều khiển pg8000 (BSD-3-Clause) nằm trong nhóm phụ thuộc tùy chọn pilot, qua tools/check_licenses.py và được ghi vào docs/KHAI-BAO-SU-DUNG-AI.md — bằng chứng: backend/tests/test_pilot_audit_log.py::test_concurrent_writers_do_not_fork (be900d7); xanh trên CI của feat/khung-du-an ở 9a32c5b; pg8000 khai ở docs/KHAI-BAO-SU-DUNG-AI.md, chạy ở job "kho nhật ký thí điểm (Postgres)" của CI
- [x] T044 [US4] [GĐ1] [Vai E] [~1h] Thêm dịch vụ CSDL thí điểm vào CI để chạy kiểm thử nhật ký thí điểm — .github/workflows/ci.yml — DoD: CI xanh, có bước chạy backend/tests/test_pilot_audit_log.py — Cập nhật 22/12 (Claude, Minh chưa rà): job `pilot-db` ("kho nhật ký thí điểm (Postgres)") dựng ảnh `infra/db`, nạp lược đồ, chạy `tests/test_pilot_audit_log.py` bằng tài khoản `cuunan_app_login` với `CUUNAN_REQUIRE_PILOT=1`; xanh trên CI của #200, #201, #202 — bằng chứng: .github/workflows/ci.yml job `pilot-db`
- [x] T045 [US4] [GĐ1] [Vai B] [~1.5h] Khóa chống lặp cho bản ghi sinh trong nút có thể chạy lại; ghi lại cùng khóa trả bản ghi cũ — backend/src/cuunan/ledger/ledger.py — DoD: T041 xanh — bằng chứng: backend/tests/test_ledger_decisions.py::test_replayed_apply_node_does_not_duplicate_entry; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: User Story 4 chạy và kiểm thử được độc lập.

---

## Phase 7: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T046 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI và phụ thuộc cho F02: ghi đúng kho nhật ký đang dùng và phần mã do AI hỗ trợ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F02; không khai kho hay checkpointer không dùng (phối hợp F03) — Cập nhật 22/12 (Claude, Minh chưa rà): câu "kho nhật ký đang dùng" ở dòng F02 của mục 2 sửa theo mã hiện tại (SQLite khi `CUUNAN_PERSIST_LEDGER=true`, bộ nhớ khi tắt, Postgres chỉ ở nhóm `pilot`, không có checkpointer riêng); thêm dòng PR #66 (T016, T017, T035, T036, T038, T039, T043, T045) và dòng đối chiếu lại 22/12; pg8000 đã có ở mục 4 — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2 và mục 4
- [x] T047 [GĐ0] [Vai A] [~0.5h] Cập nhật mục Quyết định của ADR-0008 theo mã và spec hiện tại: prev_hash nằm trong phần được băm (D1), dạng chuẩn hóa bỏ trường mới để trống (D2), kho GĐ0 là tệp ghi thêm còn kho có trigger theo T016, approver_id theo tập D5 và inputs_hash (D4), che chữ tự do và không ghi tọa độ thô (D6, D7), đồng hồ chung theo lựa chọn của Vai A cho T029, xoay chuỗi khi làm mới dữ liệu demo, neo đầu chuỗi trên báo cáo nhanh ở GĐ1, chuỗi riêng của F34, F35, F36 (D14) — docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md — DoD: mục Quyết định khớp specs/002-decision-ledger/data-model.md mục 1 đến 3.2 và research.md D1 đến D14; mục Hệ quả và Xác nhận tuân thủ không còn hứa trigger ở GĐ0 khi T016 chưa xong — Cập nhật 22/12 (Claude soạn, Minh chưa rà; phương án đã chọn không đổi): mục Quyết định viết lại theo D1 đến D14 và data-model mục 1 đến 3.2 (người duyệt và `inputs_hash`, kho SQLite có trigger, kho thí điểm với khóa tư vấn, khóa chống lặp, đồng hồ phương án b, che dữ liệu, xuất, công cụ kiểm chứng, neo, kiểm toán, danh mục GĐ2+); mục Hệ quả không còn hứa trigger ở GĐ0; mục Xác nhận tuân thủ trỏ tới kiểm thử đang có trên nhánh chung — bằng chứng: docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md (cập nhật 2026-12-22)
- [ ] T048 [GĐ0] [Vai E] [~0.5h] Chạy quickstart ở chế độ OFFLINE và ghi số đo thời gian ghi trung vị — specs/002-decision-ledger/quickstart.md — DoD: mọi lệnh mục GĐ0 của quickstart xanh khi tắt mạng; số đo có nhãn [Đã đo: …] — Ghi chú 22/12 (Claude): chạy lại trên `887e007` với HTTP ra ngoài bị chặn, mọi lệnh GĐ0 xanh, SQLite FULL đo được 0,876 ms; còn lần tắt mạng thật trên laptop demo nên chưa đánh dấu (quickstart.md, lần chạy 22/12)
- [x] T049 [GĐ1] [Vai C] [~0.5h] Rút gọn lý do gộp tin trong nhật ký, chỉ ghi loại khóa trùng chứ không ghi giá trị, sau khi Vai A quyết — backend/src/cuunan/service/center.py — DoD: test_merge_entry_has_no_household_key_values xanh; bàn trực vẫn giải thích được lý do gộp từ kho sự vụ — Cập nhật 24/12 (Claude, Minh chưa rà): theo phương án A của issue #203; câu đầy đủ ở `requests[].merge_reasons` của chi tiết sự vụ — bằng chứng: `backend/tests/test_dedup.py::test_merge_entry_has_no_household_key_values`, `backend/tests/test_e2e_slice.py::test_gd0_slice_log_keeps_reason_types_only`
- [ ] T050 [GĐ1] [Vai E] [~0.5h] Chạy lại quickstart OFFLINE với phần GĐ1 (xuất, kiểm chứng độc lập, kiểm toán) — specs/002-decision-ledger/quickstart.md — DoD: các lệnh mục GĐ1 của quickstart xanh khi tắt mạng — Ghi chú 22/12 (Claude): mục 8 xanh trên `887e007` (xuất, kiểm chứng độc lập, neo đúng và neo sai); còn lần tắt mạng thật trên laptop demo nên chưa đánh dấu (quickstart.md, lần chạy 22/12)
- [x] T051 [GĐ1] [Vai E] [~2h] Viết kiểm thử hợp đồng danh mục nhật ký: kiểm thử liệt kê mọi tiền tố đã giữ chỗ ở data-model.md mục 3.4 kèm tính năng chủ; hai tính năng không giữ tiền tố chồng nhau và không tiền tố nào khớp một hành động của mục 3 (dấu hai chấm là một phần của tiền tố); mọi action ghi ra trong một lần phát lại S1 và một lượt thao tác tay (đổi mức, gọi lại, ghim vị trí, duyệt kế hoạch, xuất CAP, làm mới dữ liệu demo) thuộc mục 3 hoặc khớp một tiền tố của mục 3.4 — backend/tests/test_ledger_catalogue.py (mới) — DoD: test_reserved_prefixes_match_data_model, test_reserved_prefixes_do_not_overlap, test_every_logged_action_is_catalogued xanh khi chạy OFFLINE; thêm hay bỏ một dòng ở mục 3.4 mà không sửa danh sách trong kiểm thử thì test_reserved_prefixes_match_data_model đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: mã ghi một hành động chưa có trong danh mục (đổi tên PRIORITY_OVERRIDE) (ở service/center.py) thì `tests/test_ledger_catalogue.py::test_every_logged_action_is_catalogued` đỏ; sổ tiền tố ở data-model mục 3.4 đổi tính năng chủ của một dòng mà danh sách trong kiểm thử không đổi (ở specs/002-decision-ledger/data-model.md) thì `tests/test_ledger_catalogue.py::test_reserved_prefixes_match_data_model` đỏ; giữ thêm tiền tố `PLAN:*` (cả ở data-model mục 3.4 lẫn bản sao trong kiểm thử), chồng tên PLAN:DA_DUYET của mục 3 (ở backend/tests/test_ledger_catalogue.py, specs/002-decision-ledger/data-model.md) thì `tests/test_ledger_catalogue.py::test_reserved_prefixes_do_not_overlap` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [ ] T052 [GĐ2+] [Vai B] [~1h] Viết kiểm thử băm cho hai trường release_id và locale_pack (data-model.md mục 3.5): bản ghi không có hai trường giữ đúng băm cố định của T003; bản ghi có từng trường kiểm chứng đúng bằng verify() và bằng công cụ kiểm chứng độc lập; chuỗi trộn bản ghi cũ và mới kiểm chứng đúng; giá trị None không được ghi ra tệp — backend/tests/test_ledger.py — DoD: test_golden_hash_unchanged_without_release_or_locale xanh trước và sau T053; test_chain_mixing_release_and_locale_entries_verifies, test_none_release_and_locale_are_not_written_to_file đỏ trước T053
- [ ] T053 [GĐ2+] [Vai B] [~1.5h] Thêm release_id và locale_pack vào DecisionLogEntry theo data-model.md mục 3.5: append nhận hai giá trị, bỏ khỏi dạng chuẩn hóa và khỏi tệp khi None, validator kiểm dạng short_id của locale_pack; làm trước hoặc trong cùng PR với F37-T019 và F43-T016 để hai việc đó chỉ còn phần gán giá trị — backend/src/cuunan/domain/models.py, backend/src/cuunan/ledger/ledger.py — DoD: T052 xanh; backend/tests/test_ledger.py và backend/tests/test_verify_ledger_tool.py vẫn xanh; uv run pyright src 0 lỗi; chủ F37 và chủ F43 đồng ý trên PR; chủ F01 duyệt hợp đồng ở F01-T066 (kiểm bản ghi không có hai trường vẫn dựng được)
- [ ] T054 [GĐ2+] [Vai B] [~1h] Hàm băm có khóa dùng chung cho quy tắc 3 của data-model.md mục 3.2: HMAC-SHA-256 với khóa CUUNAN_LEDGER_SALT, lấy 16 ký tự hex đầu, kèm tên loại định danh để hai loại không trùng nhau; ngoài demo và kiểm thử mà thiếu khóa thì từ chối khởi động; đổi PiiVault.location_hash (backend/src/cuunan/nlp/normalize.py, hiện là sha256(muối ‖ tọa độ) với muối ngẫu nhiên theo phiên khi CUUNAN_LEDGER_SALT trống, research.md D7) sang hàm này, loại định danh "vi_tri"; kiểm thử viết trước — backend/src/cuunan/ledger/keyed.py (mới), backend/tests/test_ledger_keyed.py (mới) — DoD: test_keyed_ref_is_stable_and_16_hex, test_keyed_ref_differs_from_plain_sha256, test_missing_key_refuses_ops_start đỏ trước khi có hàm rồi xanh; test_location_hash_uses_keyed_ref xanh và test_set_location_entry_has_no_raw_coordinates vẫn xanh; F29, F30, F33, F36, F42, F43 dùng hàm này thay vì tự viết HMAC
- [ ] T055 [GĐ2+] [Vai E] [~1.5h] Hàm kiểm dùng chung cho kiểm thử của các tính năng ghi bản ghi ở data-model.md mục 3.2: action khớp tiền tố của đúng tính năng gọi (mục 3.4); payload không có khóa at, approver_id, approved_by, locale_pack, và chỉ có release_id ở các bản ghi MODEL, DRIFT, FAIRNESS của F37 (bản phát hành được nói tới, mục 3.2); không chuỗi nào ngoài reason, note, resolution_note có dáng số điện thoại; khóa định danh đã băm mà tính năng khai báo là 16 ký tự hex — backend/tests/ledger_rules.py (mới), backend/tests/test_ledger_rules.py (mới) — DoD: test_rules_helper_flags_each_rule xanh, mỗi quy tắc có một bản ghi sai bị bắt; hàm dùng lại danh sách tiền tố của T051; báo cho chủ F29–F31, F33–F37, F42, F43 gọi hàm này trong kiểm thử bản ghi của gói mình
- [x] T056 [P] [GĐ1] [Vai D] [~0.5h] Viết kiểm thử trình duyệt cho cờ nhật ký trên thanh trạng thái (AC-F02-05, thêm khi đối chiếu lại 22/12/2026): máy chủ giả trả `ledger_valid: false` thì cờ chuyển sang lỗi — web/e2e/ledger.spec.ts — DoD: `ledger_valid` false thì cờ hiện "Nhật ký lỗi" và gợi ý trỏ sang Báo cáo; true thì hiện số bản ghi; đỏ khi bỏ nhánh `ledger_valid === false` ở web/src/components/shell/console-shell.tsx — Người soát độc lập xác nhận 30/12 (Claude, Minh chưa rà) — bằng chứng: web/e2e/ledger.spec.ts

---

## Lịch theo mốc

<!-- Thứ tự trong khối GĐ0 là thứ tự ưu tiên: làm từ trên xuống, cắt từ dưới lên (plan.md mục "Thứ tự làm và phương án cắt"). -->

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T029 · Vai B · ~0.5h · nhật ký dùng đồng hồ chung (bảng nhật ký trên demo không lẫn năm 2026 với giờ kịch bản)
- T022 · Vai C · ~0.5h · kiểm thử giờ kịch bản cho bản ghi chặn
- T003 · Vai B · ~0.5h · kiểm thử băm cố định và validator approver_id
- T004 · Vai B · ~1h · thêm approver_id, inputs_hash vào hợp đồng
- T005 · Vai D · ~0.5h · kiểu LedgerEntry của bàn trực
- T020 · Vai B · ~1h · kiểm thử bản ghi duyệt, giao đội, hạ P1
- T024 · Vai B · ~1h · ghi approver_id, inputs_hash ở điểm quyết định
- T025 · Vai B · ~0.5h · approver_id trong hàm chuyển trạng thái
- T021 · Vai C · ~0.5h · kiểm thử che chữ tự do và tọa độ
- T026 · Vai C · ~1h · hàm che chữ tự do cho nhật ký
- T027 · Vai C · ~0.5h · bỏ tọa độ thô khỏi bản ghi ghim vị trí
- T028 · Vai D · ~0.5h · hiển thị ghim vị trí không tọa độ
- T002 · Vai E · ~0.5h · fixture nhật ký N bản ghi, dấu perf
- T009 · Vai E · ~1h · kiểm thử vị trí 50 (sửa, xóa, chèn, đọc lại tệp)
- T015 · Vai B · ~1h · lỗi mang seq, kiểm chứng đọc lại tệp
- T011 · Vai E · ~0.5h · đo 1.000 lần ghi
- T017 · Vai E · ~0.5h · bật lưu nhật ký bền cho demo
- T010 · Vai E · ~1h · kiểm thử kho lưu bền (cắt trước nếu trễ)
- T016 · Vai E · ~3h · kho lưu bền có trigger (cắt trước nếu trễ, mốc 12:00 11/12)
- T046 · Vai A · ~0.5h · khai báo AI
- T047 · Vai A · ~0.5h · cập nhật ADR-0008
- T048 · Vai E · ~0.5h · quickstart OFFLINE

### GĐ1 (13/12 → 07/01)

- T030 · Vai E · ~1h · kiểm thử xuất nhật ký và quyền xuất
- T031 · Vai E · ~1h · kiểm thử công cụ kiểm chứng độc lập
- T032 · Vai E · ~0.5h · kiểm thử neo đầu chuỗi
- T033 · Vai E · ~1h · kiểm thử kiểm toán AG4, I1, I6
- T034 · Vai D · ~1h · kiểm thử giao diện nút xuất
- T035 · Vai B · ~2h · endpoint xuất qua cổng chính sách
- T036 · Vai E · ~2h · công cụ kiểm chứng độc lập
- T037 · Vai D · ~2h · nút "Xuất nhật ký"
- T038 · Vai E · ~1.5h · hàm kiểm toán bất biến
- T039 · Vai B · ~1h · neo đầu chuỗi trên báo cáo nhanh
- T040 · Vai E · ~2h · kiểm thử tích hợp CSDL thí điểm
- T041 · Vai B · ~1h · kiểm thử chống ghi trùng khi chạy lại
- T042 · Vai B · ~2h · sửa trigger và quyền ở lược đồ thí điểm
- T043 · Vai B · ~3h · bộ chuyển kho nhật ký thí điểm
- T044 · Vai E · ~1h · CSDL thí điểm trong CI
- T045 · Vai B · ~1.5h · khóa chống lặp
- T049 · Vai C · ~0.5h · rút gọn lý do gộp tin
- T050 · Vai E · ~0.5h · quickstart OFFLINE phần GĐ1
- T051 · Vai E · ~2h · kiểm thử hợp đồng danh mục: mọi tiền tố đã giữ chỗ
- T056 · Vai D · ~0.5h · kiểm thử cờ nhật ký trên thanh trạng thái

### GĐ2+ (sau Chung kết)

- T052 · Vai B · ~1h · kiểm thử băm cho release_id, locale_pack
- T053 · Vai B · ~1.5h · hai trường mới của DecisionLogEntry (trước việc gán giá trị của F37, F43)
- T054 · Vai B · ~1h · hàm băm có khóa dùng chung (quy tắc 3)
- T055 · Vai E · ~1.5h · hàm kiểm quy tắc chung cho bản ghi của gói khác

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F02-01 | `backend/tests/test_ledger.py::test_verify_pinpoints_tampered_seq_50` (sẽ viết); `backend/tests/test_ledger.py::test_tampering_is_detected` | T009, T015 |
| AC-F02-02 | `backend/tests/test_ledger_store.py::test_store_rejects_update`, `backend/tests/test_ledger_store.py::test_store_rejects_delete`; `backend/tests/test_schema_sql.py::test_ledger_is_append_only_in_sql` | T010, T016 |
| AC-F02-03 | `backend/tests/test_ledger_decisions.py::test_dispatch_approval_entry_has_approver_and_inputs_hash`, `backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger` (sẽ viết); `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` | T004, T020, T024, T025, T026 |
| AC-F02-04 | `backend/tests/test_ledger_perf.py::test_append_median_under_5ms` (sẽ viết) | T011 |
| AC-F02-05 | `backend/tests/test_ledger.py::test_verify_pinpoints_deleted_seq_50`, `backend/tests/test_ledger.py::test_verify_detects_inserted_entry` (sẽ viết); `backend/tests/test_ledger.py::test_deleting_an_entry_is_detected` | T009, T015 |
| AC-F02-06 | `backend/tests/test_ledger_store.py::test_reopen_continues_chain`; `backend/tests/test_ledger.py::test_persists_and_reloads` | T010, T016, T017 |
| AC-F02-07 | `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`; `backend/tests/test_replay.py::test_s1_scenario_safety_bar` | T008 |
| AC-F02-08 | `backend/tests/test_ledger_decisions.py::test_p1_override_entry_has_approver` (sẽ viết); `backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward`; `backend/tests/policy/test_engine.py::test_non_allow_verdicts_are_logged_and_enforce_raises` | T020, T024 |
| AC-F02-09 | `backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger` (sẽ viết) | T021, T026 |
| AC-F02-10 | `backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates` | T021, T027, T028 |
| AC-F02-11 | `backend/tests/test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window`; `backend/tests/policy/test_engine.py::test_logged_verdicts_use_the_engine_clock`; `backend/tests/test_ledger_clock.py::test_every_ledger_append_passes_system_time` (PR #91) | T022, T029 |
| AC-F02-12 | `backend/tests/test_api.py::test_ledger_export_full_chain` (sẽ viết); `web/e2e/ledger.spec.ts` (sẽ viết) | T030, T034, T035, T037 |
| AC-F02-13 | `backend/tests/test_verify_ledger_tool.py::test_tool_pinpoints_seq_120` (sẽ viết) | T031, T036 |
| AC-F02-14 | `backend/tests/test_api.py::test_ledger_export_requires_role` (sẽ viết) | T030, T035 |
| AC-F02-15 | `backend/tests/test_sitrep_anchor.py::test_sitrep_anchor_detects_tail_truncation` (sẽ viết) | T032, T039 |
| AC-F02-16 | `backend/tests/test_ledger_audit.py::test_audit_flags_system_p1_downgrade` (sẽ viết) | T033, T038 |
| AC-F02-17 | `backend/tests/test_pilot_audit_log.py::test_app_role_cannot_update_or_delete` (sẽ viết) | T040, T042 |
| AC-F02-18 | `backend/tests/test_pilot_audit_log.py::test_concurrent_writers_do_not_fork` (sẽ viết) | T040, T042, T043, T044 |
| AC-F02-19 | `backend/tests/test_ledger_decisions.py::test_replayed_apply_node_does_not_duplicate_entry` (sẽ viết) | T041, T045 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: T004 (đổi hợp đồng) chặn T020, T024, T025 và kho lưu bền T016 (bảng phải có cột mới). T003 viết trước T004. T002 chặn T009, T010, T011.
- **User Story 1**: T009 trước T015; T010 trước T016; T017 sau T016 (hoặc sau T015 nếu T016 bị cắt). Phụ thuộc F01 (hàm chuyển trạng thái đã ghi đúng một bản ghi).
- **User Story 2**: T020 trước T024 và T025; T021 trước T026 và T027; T022 trước T029. T028 sau T027. Phối hợp F13 (ô lý do), F18 (bản ghi chặn), F05 và F06 (bộ nhận dạng số điện thoại dùng chung).
- **User Story 3**: cần T004 (trường mới) và T015 (kết quả kiểm chứng có cấu trúc). T030 trước T035; T031 trước T036; T032 trước T039; T033 trước T038; T034 trước T037. AC-F02-16 chỉ đạt 0 vi phạm sau khi F11 sửa lỗi tự hạ P1.
- **User Story 4**: T040 trước T042 và T043; T044 sau T040; T041 trước T045. Phụ thuộc F03 (điểm khôi phục bền ở GĐ1) và F27 (CI).
- **Phase 7, danh mục**: T051 không chờ việc nào. T052 trước T053; T053 trước hoặc cùng PR với F37-T019 và F43-T016. T054 trước các việc ghi bản ghi có băm định danh của F29, F30, F33, F36, F42, F43. T055 dùng danh sách tiền tố của T051 và dạng băm của T054.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
Sau T004: T020 (Vai B), T021 và T022 (Vai C), T009 và T011 (Vai E), T005 và T028 (Vai D) khác tệp hoặc khác hàm kiểm thử, chạy cùng lúc được.
GĐ1: T030, T031, T032, T033 (Vai E) và T034 (Vai D) chạy song song; T040 và T041 chạy song song.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm khối "Trước 16:00 11/12" từ trên xuống, mỗi việc ≤ 4h, commit nhỏ. Nếu trễ, cắt từ dưới lên: T016 và T010 chuyển sang GĐ1 trước tiên (mốc kiểm 12:00 11/12); khi đó buổi demo dùng T015 (phép kiểm chứng đọc lại tệp) để trình diễn phát hiện sửa.
2. Sau 12/12: làm khối GĐ1 theo kế hoạch bốn tuần (báo cáo mục 10.2): tuần 1 xuất và kiểm chứng độc lập (T030 đến T037), tuần 2 kiểm toán và neo (T032, T033, T038, T039), tuần 3 kho thí điểm (T040 đến T045), tuần 4 T049, T050, T051.
3. GĐ2+: T052 đến T055 làm trước khi gói đầu tiên trong số F29–F31, F33–F37, F42, F43 bắt đầu ghi bản ghi của mình.
4. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Chạy `python tools/check_specs.py specs/002-decision-ledger` trước khi mở pull request.

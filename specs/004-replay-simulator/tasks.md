---
description: "Danh sách việc (tasks) của F04 — Trình phát lại kịch bản thảm họa"
---

# Tasks: F04 — Trình phát lại kịch bản thảm họa

**Đầu vào (Input)**: `specs/004-replay-simulator/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai ghi theo báo cáo mục 13;
người cụ thể do trưởng nhóm (Vai A) phân.

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- Mã việc tăng dần theo thứ tự trong tệp; không đánh lại số. Việc mới nối tiếp số lớn nhất (sau T054); T053 và T054 thêm ngày 24/12/2026.
- `[USn]` chỉ ghi trong phase của User Story n. `[GĐ0]` là việc phải xong trước 16:00 ngày 11/12/2026.
- Mỗi việc ≤ 4h, một vai, có DoD kiểm được. Việc xong ghi ` — bằng chứng: …` và cập nhật mục Hiện trạng của spec.

---

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: dữ liệu kịch bản S1 (đã có trước khi viết spec).

- [x] T001 [GĐ0] [Vai E] [~4h] Sinh kịch bản S1 Đông Đắk Lắk 77 tin có nhãn vàng và bảng dữ liệu bằng quy trình tạo kịch bản — data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl — bằng chứng: `python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11` cho "ĐẠT (0 lỗi, phân bố đạt)" ngày 10/12/2026

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: lõi trình phát đã chạy trong mã (đối chiếu ngày 10/12/2026). Không việc nào ở đây còn mở.

- [x] T002 [GĐ0] [Vai E] [~2h] Nạp kịch bản: đọc tệp tin, nhãn, mô tả; sắp theo độ lệch rồi mã tin — backend/src/cuunan/replay/scenario.py — bằng chứng: backend/tests/test_replay.py::test_s1_scenario_safety_bar
- [x] T003 [GĐ0] [Vai B] [~3h] Trình phát có tốc độ, đồng hồ theo kịch bản, gọi phép kiểm I4 và I5 sau mỗi tin — backend/src/cuunan/replay/runner.py — bằng chứng: backend/tests/test_replay.py::test_replay_and_evaluate_small_scenario
- [x] T004 [GĐ0] [Vai C] [~3h] Bộ chấm bản đầu (P1 recall và precision, gộp trùng theo cặp, xã, nhóm dễ tổn thương) và lệnh `cuunan-replay` — backend/src/cuunan/replay/evaluate.py — bằng chứng: backend/tests/test_replay.py::test_replay_and_evaluate_small_scenario
- [x] T005 [GĐ0] [Vai B] [~2h] Lệnh điều khiển phát lại qua API (xem, bắt đầu, dừng; 409 khi đang phát) và màn Diễn tập 60x, 600x, 2000x — backend/src/cuunan/api/main.py — bằng chứng: backend/tests/test_api.py::test_second_replay_start_is_a_conflict; web/src/components/console/replay-view.tsx

**Điểm kiểm**: nền tảng sẵn; các story GĐ0 dưới đây sửa lệch và thêm kiểm thử.

---

## Phase 3: User Story 1 — Phát kịch bản S1 như một kênh thật, đúng nhịp [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tin vào cổng đúng nhịp, mang kênh `replay`, văn bản nguyên văn, lỗi một tin không dừng lượt phát.

**Kiểm thử độc lập**: các kiểm thử dưới đây chạy bằng bộ quy tắc, không cần bàn trực, không cần mạng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [US1] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử AC-F04-01 và vế còn thiếu của AC-F04-07 với hàm chờ giả: phát S1 ở 60x, khẳng định 77 tin theo đúng thứ tự, giờ nhận của từng `RawMessage` bằng giờ gốc cộng độ lệch, thời gian chờ mỗi tin bằng độ lệch chia 60 — backend/tests/test_replay_runner.py — DoD: test_s1_order_and_schedule_at_60x_virtual_clock đỏ vì trình phát chưa nhận hàm chờ tiêm vào, xanh sau T011 — bằng chứng: backend/tests/test_replay_runner.py::test_s1_order_and_schedule_at_60x_virtual_clock, viết dạng xfail strict chờ T011 (hỏng đúng lý do: `ReplayRunner` chưa nhận `monotonic`, `wait`); hợp đồng đề xuất cho T011: `ReplayRunner(center, monotonic=…, wait=…)`, `wait(stop_event, giây) -> đã_dừng`; commit b833603, PR #115, chưa gộp
- [x] T007 [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F04-05 và AC-F04-06: kênh `replay`, mã tin kịch bản làm tham chiếu nguồn, chỉ có khóa liên lạc cho số 0900000123, đúng một bản ghi nhận tin, văn bản không dấu giữ nguyên từng ký tự — backend/tests/test_replay_runner.py — DoD: test_injected_messages_use_replay_channel_and_gate đỏ (kênh đang là zalo), test_field_text_is_injected_verbatim xanh ngay — bằng chứng: backend/tests/test_replay_runner.py::test_injected_messages_use_replay_channel_and_gate (xfail strict chờ T010: kênh vẫn là zalo), ::test_injected_messages_pass_the_intake_gate (xanh: tham chiếu nguồn là mã tin kịch bản, số 0900000123 chỉ còn là khóa, đúng một MSG:RECEIVED, nhật ký không có số thô), ::test_field_text_is_injected_verbatim (xanh); commit b833603, PR #115, chưa gộp
- [x] T008 [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F04-01 theo thời gian thực trên kịch bản nhỏ 5 tin cách nhau 60 giây ở 60x, đo độ trễ từng tin so với lịch — backend/tests/test_replay_runner.py — DoD: test_injection_lateness_under_one_second đỏ vì trạng thái chưa có độ trễ, xanh sau T011 với độ trễ lớn nhất ≤ 1 giây — bằng chứng: backend/tests/test_replay_runner.py::test_injection_lateness_under_one_second, viết dạng xfail strict chờ T011 (hỏng đúng lý do: trạng thái chưa có `max_lateness_s`); commit b833603, PR #115, chưa gộp
- [x] T009 [US1] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F04-08: kịch bản 3 tin, tin giữa dài 5000 ký tự; khẳng định lỗi có mã tin, tin thứ ba vẫn được tiêm, `errors` có một phần tử và lệnh `cuunan-replay` trả mã khác 0 — backend/tests/test_replay_runner.py — DoD: test_bad_message_is_logged_and_run_continues chạy và xanh trên mã hiện tại (khóa hành vi đã có) — bằng chứng: backend/tests/test_replay_runner.py::test_bad_message_is_logged_and_run_continues xanh (khóa hành vi đã có; `cuunan-replay` trả 1); commit 9457a2f, PR #115, chưa gộp

### Cài đặt

- [x] T010 [US1] [GĐ0] [Vai B] [~1h] Tiêm tin với kênh `replay`; giữ kênh gốc mô phỏng trong đối tượng tin kịch bản để bộ chấm và màn Diễn tập đọc — backend/src/cuunan/replay/scenario.py — DoD: T007 xanh; backend/tests/test_replay.py vẫn xanh; tin phản hồi của sự vụ phát lại mang kênh `replay` — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_replay_runner.py::test_injected_messages_use_replay_channel_and_gate` (xfail strict của T007 gỡ, xanh; cố ý trả kênh gốc thì đỏ); `ScenarioMessage.origin_channel` ở `backend/src/cuunan/replay/scenario.py`, phiếu gán nhãn `eval/label_sheet.py` đọc kênh gốc
- [x] T011 [US1] [GĐ0] [Vai B] [~1h] Nhận đồng hồ đơn điệu và hàm chờ làm tham số của trình phát (mặc định như cũ) và ghi độ trễ lớn nhất so với lịch vào trạng thái — backend/src/cuunan/replay/runner.py — DoD: T006 và T008 xanh; `GET /api/replay` có trường độ trễ lớn nhất — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_replay_runner.py::test_s1_order_and_schedule_at_60x_virtual_clock`, `backend/tests/test_replay_runner.py::test_injection_lateness_under_one_second` (xfail strict của T006, T008 gỡ, xanh; cố ý bỏ hàm chờ tiêm thì đỏ). Trường độ trễ theo contracts/replay-api.md là `max_lag_s` (đã có từ T041), kiểm thử T008 đổi tên trường cho khớp

**Điểm kiểm**: User Story 1 chạy độc lập; demo bước 1 hiển thị kênh "Phát lại".

---

## Phase 4: User Story 2 — Chạy không mạng, lặp lại được và an toàn khi bấm lại [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: hai lần phát cho cùng chuỗi tin; không bao giờ có hai lượt cùng tiêm; không phát trên kho đã dùng.

**Kiểm thử độc lập**: chặn kết nối mạng trong tiến trình kiểm thử; dựng cổng chậm bằng tin giả để thử dừng rồi bấm lại.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T012 [US2] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử AC-F04-02 và AC-F04-03: phát S1 hai lần trên hai trung tâm mới và so chuỗi `RawMessage` trừ mã tin; phát S1 khi mọi lệnh mở kết nối mạng bị chặn — backend/tests/test_replay_runner.py — DoD: test_two_runs_yield_identical_raw_messages và test_s1_replays_with_network_blocked xanh trên mã hiện tại (khóa tính tất định và OFFLINE) — bằng chứng: backend/tests/test_replay_runner.py::test_two_runs_yield_identical_raw_messages, ::test_s1_replays_with_network_blocked xanh (0 lần thử kết nối ra ngoài máy trong lượt S1); commit b833603, PR #115, chưa gộp
- [x] T013 [P] [US2] [GĐ0] [Vai B] [~1.5h] Viết kiểm thử AC-F04-10 và AC-F04-11: cổng chậm 6 giây mỗi tin, dừng rồi bắt đầu ngay; kho đã có lượt cũ; nhật ký có tin thử lúc 08:00 ngày 12/12/2026 — backend/tests/test_replay_runner.py — DoD: test_stop_then_start_never_runs_two_threads và test_start_refused_on_used_store_or_backward_clock đỏ trên mã hiện tại. Trước ngày 17/12 chưa đánh: kiểm thử vào cùng commit a590093 với mã nên chưa từng đỏ trước; như F18 T022 và quy ước ở #40 (F01 T007, F12 T012), Vai A quyết; ngày 17/12 Vai A chọn đánh khi cố ý làm hỏng mã thì kiểm thử đỏ. Kiểm thử có và xanh ở 1914888: test_replay_runner.py::test_stop_then_start_never_runs_two_threads (:43), ::test_start_refused_on_used_store_or_backward_clock (:93), gộp ở PR #61 f77f49d — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: coi lượt đang dừng (luồng còn xử lý nốt một tin) là đã xong, cho bắt đầu lượt mới (ở replay/runner.py) thì `tests/test_replay_runner.py::test_stop_then_start_never_runs_two_threads` đỏ; không từ chối phát lại khi bàn trực đã có tin (ở replay/runner.py) thì `tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock` đỏ; không từ chối phát lại khi nhật ký có bản ghi muộn hơn giờ gốc kịch bản (ở replay/runner.py) thì `tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T014 [US2] [GĐ0] [Vai B] [~3h] Sửa trình phát: cờ dừng riêng cho từng lượt, khóa quanh bắt đầu và dừng, từ chối khi luồng cũ còn sống, từ chối khi kho đã dùng hoặc giờ gốc sớm hơn bản ghi nhật ký mới nhất (lời từ chối tiếng Việt) — backend/src/cuunan/replay/runner.py — DoD: T013 xanh; backend/tests/test_api.py::test_second_replay_start_is_a_conflict vẫn xanh; `POST /api/replay/stop` báo `stopping` khi lượt chưa ngừng hẳn — bằng chứng: backend/tests/test_replay_runner.py::test_stop_then_start_never_runs_two_threads (test_replay_runner.py:43 ở 1914888), ::test_start_refused_on_used_store_or_backward_clock (:93), ::test_stop_answers_stopping_through_the_api (:66: POST /api/replay/stop trả stopping khi lượt chưa ngừng hẳn), backend/tests/test_api.py::test_second_replay_start_is_a_conflict (:148) vẫn xanh; cờ stopping ở backend/src/cuunan/replay/runner.py:39, :112; commit a590093, gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888. T013 chờ Vai A vì kiểm thử vào cùng commit
- [x] T015 [US2] [GĐ0] [Vai D] [~1h] Màn Diễn tập hiện lời từ chối 409 và trạng thái "chưa dừng xong"; thay dòng dặn "thêm tin vào kho hiện tại" bằng hướng dẫn chạy lệnh đặt lại phiên của F27 (T032) rồi phát lại — web/src/components/console/replay-view.tsx — DoD: `pnpm lint && pnpm typecheck` sạch; bấm bắt đầu lần hai trên máy demo thấy lời từ chối, kho không đổi — bằng chứng: `web/e2e/dien-tap.spec.ts` ca "phat lan hai bi tu choi, lam moi thi phat lai duoc" (máy chủ thật, 02/01/2027); `web/e2e/drill-console.spec.ts` ca "dung ma con xu ly not mot tin" (máy chủ giả, CI)

**Điểm kiểm**: ba lần phát liên tiếp (mỗi lần sau khi khởi động lại) không lỗi khi rút mạng.

---

## Phase 5: User Story 3 — Số đo từ phát lại trung thực về tập dữ liệu [GĐ0] (Ưu tiên story: Trung bình)

**Mục tiêu**: mọi bảng chỉ số tự ghi vai trò tập và trạng thái rà nhãn; S1 qua bộ kiểm ở mỗi lần tích hợp; lượt
phát S1 là thanh kiểm "hệ thống không tự hạ P1".

**Kiểm thử độc lập**: chạy `cuunan-replay --json` trên S1 và bộ kiểm kịch bản; quét nhật ký sau lượt phát.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T016 [P] [US3] [GĐ0] [Vai C] [~0.5h] Viết kiểm thử AC-F04-12: bảng chỉ số của S1 có `scenario`, vai trò tập "phat_trien", trạng thái rà nhãn "CHUA_RA_SOAT" và câu cảnh báo; kịch bản dựng tay không khai vai trò thì ra "phat_trien" — backend/tests/test_replay.py — DoD: test_report_states_dataset_role_and_label_review đỏ trên mã hiện tại — bằng chứng: backend/tests/test_replay.py::test_report_states_dataset_role_and_label_review, ::test_report_without_declared_role_counts_as_development_set, ::test_reviewed_held_out_report_has_no_warning_and_partial_states_are_named; đỏ ở da1e432 (KeyError), xanh ở 3b7f04b; PR #115, chưa gộp
- [x] T017 [US3] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F04-14: phát hết S1 bằng bộ quy tắc, quét bản ghi xếp mức và đổi mức; không sự vụ nào bị hệ thống đưa từ P1 xuống mức khác khi không có bản ghi đổi mức của người — backend/tests/test_replay.py — DoD: test_s1_replay_has_no_system_p1_downgrade chạy trong bộ kiểm thử; nếu còn đỏ thì gắn xfail strict kèm lý do trỏ tới lỗi xếp lại của F11, để tự báo khi F11 sửa xong — bằng chứng: backend/tests/test_replay.py::test_s1_replay_has_no_system_p1_downgrade xanh không cần xfail (lỗi xếp lại tự hạ P1 của F11 đã sửa trước 1914888); commit da1e432, PR #115, chưa gộp
- [x] T018 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F04-13 gọi bộ kiểm kịch bản trên thư mục S1 như một tiến trình con — backend/tests/test_scenario_files.py — DoD: test_s1_passes_scenario_checker xanh (khóa trạng thái ĐẠT hiện có) — bằng chứng: backend/tests/test_scenario_files.py::test_s1_passes_scenario_checker xanh ở 1914888 (khóa trạng thái ĐẠT của S1)

### Cài đặt

- [x] T019 [US3] [GĐ0] [Vai C] [~1h] Thêm `dataset_role` vào tệp mô tả S1 ("phat_trien"), mặc định khi thiếu, và đưa `scenario`, `dataset_role`, `label_review_status`, câu cảnh báo vào bảng chỉ số và bản in của `cuunan-replay` — backend/src/cuunan/replay/evaluate.py — DoD: T016 xanh; `cuunan-replay --json` in đủ bốn khóa — bằng chứng: backend/src/cuunan/replay/evaluate.py `dataset_header`; data/scenarios/S1-dong-dak-lak-2025-11/scenario.json khai `dataset_role: phat_trien`; `cuunan-replay --json` in `scenario`, `dataset_role`, `label_review_status`, `warning`; T016 xanh; commit 3b7f04b, 94124c7, PR #115, chưa gộp
- [x] T020 [US3] [GĐ0] [Vai E] [~0.5h] Thêm bước chạy bộ kiểm kịch bản cho mọi thư mục trong `data/scenarios/` vào luồng tích hợp — .github/workflows/ci.yml — DoD: luồng tích hợp có bước mới, chạy chỉ bằng thư viện chuẩn, trả mã khác 0 khi có lỗi — bằng chứng: .github/workflows/ci.yml bước 'Bộ kiểm kịch bản (mọi thư mục trong data/scenarios)' chạy data/tools/check_scenario.py bằng python3 (chỉ thư viện chuẩn), trả mã khác 0 khi có lỗi; commit ecfafdd, PR #115, chưa gộp

**Điểm kiểm**: slide Vòng Loại chỉ trích số kèm dòng "tập phát triển, nhãn chưa rà".

---

## Phase 6: User Story 4 — Bộ chấm so đầu ra với nhãn [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: bảng chỉ số đủ trường, chấm tại thời điểm tin đến, đếm ca thật bị hạ mức vì nghi giả.

**Kiểm thử độc lập**: kịch bản nhỏ dựng tay có đáp án biết trước cho từng chỉ số.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T021 [P] [US4] [GĐ1] [Vai C] [~2h] Viết kiểm thử AC-F04-04 trên kịch bản dựng tay 8 tin có đáp án: F1 cho nhóm dễ tổn thương, hiểm họa, số người, xu hướng nước, người báo là nạn nhân, xã mới; precision và recall gộp; tỷ lệ phân loại thiếu P1 — backend/tests/test_replay_eval.py — DoD: test_report_has_per_field_f1_and_p1_undertriage đỏ vì thiếu khóa — bằng chứng: backend/tests/test_replay_eval.py::test_field_f1_known_answers_on_eight_messages (tám tin, đáp án tính tay), ::test_report_has_per_field_f1_and_p1_undertriage; đỏ ở da1e432 (ImportError: thiếu `FIELDS`), xanh ở 3b7f04b; PR #115, chưa gộp
- [x] T022 [US4] [GĐ1] [Vai C] [~1.5h] Viết kiểm thử AC-F04-15: sự vụ P2 ở tin đầu, P1 sau tin thứ ba; nhãn chấm theo mức lúc tin đến — backend/tests/test_replay_eval.py — DoD: test_scoring_uses_priority_at_arrival đỏ trên mã hiện tại — bằng chứng: backend/tests/test_replay_eval.py::test_scoring_uses_priority_at_arrival (P2, P2 rồi P1 sau tin thứ ba; lúc tin đến 1.0, trạng thái cuối 0.333); đỏ ở da1e432, xanh ở 3b7f04b; PR #115, chưa gộp
- [x] T023 [US4] [GĐ1] [Vai C] [~1.5h] Viết kiểm thử AC-F04-16: ca thật bị xếp thấp hơn nhãn kèm cờ nghi ngờ được đếm và liệt kê mã tin; tin thiếu nhãn và tin không được tiêm được liệt kê — backend/tests/test_replay_eval.py — DoD: test_report_counts_true_cases_downgraded_as_suspected_false đỏ trên mã hiện tại — bằng chứng: backend/tests/test_replay_eval.py::test_report_counts_true_cases_downgraded_as_suspected_false, ::test_downgraded_as_suspect_rule; đỏ ở da1e432, xanh ở 3b7f04b; PR #115, chưa gộp

### Cài đặt

- [x] T024 [US4] [GĐ1] [Vai C] [~3h] Thêm F1 từng trường còn thiếu, khóa `p1_undertriage_rate` và khóa cách chấm vào bảng chỉ số — backend/src/cuunan/replay/evaluate.py — DoD: T021 xanh; khóa cũ giữ nguyên tên — bằng chứng: backend/src/cuunan/replay/evaluate.py `field_f1`, `priority_metrics` (`p1_undertriage_rate`); khóa cũ giữ nguyên tên; T021 xanh; commit 3b7f04b, PR #115, chưa gộp
- [x] T025 [US4] [GĐ1] [Vai C] [~3h] Chụp mức của sự vụ ngay sau từng tin (móc sau mỗi lần tiêm) và chấm theo ảnh chụp; giữ số theo trạng thái cuối để so — backend/src/cuunan/replay/evaluate.py — DoD: T022 xanh; bảng chỉ số ghi `scoring: "at_arrival"` — bằng chứng: backend/src/cuunan/replay/runner.py `Arrival`, `ReplayRunner.arrivals`, `_snapshot`; evaluate.py chấm theo ảnh chụp, ghi `scoring: "at_arrival"` và `final_state`; T022 xanh; commit 3b7f04b, 636f572, PR #115, chưa gộp
- [x] T026 [US4] [GĐ1] [Vai C] [~2h] Đếm ca thật bị hạ mức vì nghi giả, liệt kê mã tin; liệt kê tin thiếu nhãn hay không được tiêm — backend/src/cuunan/replay/evaluate.py — DoD: T023 xanh; F24 dùng được khóa mới (ghi ở contracts/replay-cli.md) — bằng chứng: backend/src/cuunan/replay/evaluate.py `downgraded_as_suspect`, `unlabeled_msg_ids`, `not_injected_msg_ids`; khóa mới ghi ở contracts/replay-cli.md; T023 xanh; commit 3b7f04b, PR #115, chưa gộp

---

## Phase 7: User Story 5 — Bộ kịch bản S1–S4 có nhãn đủ và tập giữ riêng [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: nhãn có mã hộ; S2 giữ riêng có tin sai cài sẵn, hai người gán nhãn, sổ đóng băng; tổng 300–1.000 tin.

**Đổi ngày 24/12/2026**: S2, S3, S4 trong kho khác sự kiện ghi ở bản 10/12/2026; tên và đường dẫn dưới đây theo kịch bản
có thật, bản cũ và lý do ở research.md R9. Nhãn của S1 đến S4 do AI gán, chưa có người thứ hai rà, chưa có kappa.

**Kiểm thử độc lập**: kiểm tệp kịch bản và sổ đóng băng, không cần hệ thống chạy.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T027 [P] [US5] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F04-17: mỗi nhãn có `household_id`; hai hộ cùng thôn khác mã; có ít nhất một số điện thoại báo cho từ hai hộ trở lên; tin chung có mã rỗng kèm ghi chú — backend/tests/test_scenario_files.py — DoD: test_labels_have_household_id đỏ trên S1 hiện tại — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm thử chạy trên S1 và S3, đỏ trước khi nhãn có trường; ca một số điện thoại báo cho hai hộ chưa kịch bản nào có nên để xfail strict chờ T053; S2, S4 đã đóng băng nên không có trường (T054) — cập nhật 31/12: ca xfail bỏ theo quyết định ở T053 — bằng chứng: backend/tests/test_scenario_files.py::test_labels_have_household_id
- [x] T028 [US5] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử AC-F04-18: S2 có vai trò "giu_rieng", có tin sai đủ bốn loại, có kappa, băm tệp tin và tệp nhãn khớp sổ đóng băng; bộ chấm từ chối khi băm lệch — backend/tests/test_scenario_files.py — DoD: test_s2_is_frozen_and_reviewed đỏ (S2 chưa có) — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm vai trò, sổ đóng băng và số tin sai của S2, S4 mà không in tin; loại tin sai và kappa chưa có nên là hai xfail strict chờ T031, T032 (tên cũ test_s2_is_frozen_and_reviewed bỏ vì nhãn chưa ai rà) — bằng chứng: backend/tests/test_scenario_files.py::test_held_out_scenarios_match_the_register, ::test_s2_has_false_messages, ::test_s2_labels_have_a_second_annotator_and_kappa (xfail strict; ca đủ bốn loại bỏ 31/12 theo quyết định ở T054); backend/tests/test_replay_frozen.py
- [x] T029 [US5] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F04-19: S1–S4 có mặt, tổng số tin trong khoảng mục tiêu, mỗi thư mục qua bộ kiểm với 0 lỗi — backend/tests/test_scenario_files.py — DoD: test_s1_to_s4_sizes_and_checker đỏ (S2–S4 chưa có) — Cập nhật 24/12 (Claude, Minh chưa rà): đếm được 77 + 109 + 120 + 108 = 414 tin, trong khoảng 300–1.000; bộ kiểm báo 0 lỗi ở cả bốn thư mục — bằng chứng: backend/tests/test_scenario_files.py::test_s1_to_s4_sizes_and_checker

### Cài đặt

- [x] T030 [US5] [GĐ1] [Vai E] [~3h] Thêm `household_id` vào nhãn S1 và vào bộ sinh, bộ kiểm kịch bản (thiếu trường thì báo lỗi); thêm vào S1 ca một số điện thoại báo cho nhiều hộ nếu chưa có — data/tools/check_scenario.py — DoD: T027 xanh trên S1; bộ kiểm S1 vẫn 0 lỗi — Cập nhật 24/12 (Claude, Minh chưa rà): mọi nhãn S1 (77) và S3 (120) có `household_id`, bộ kiểm báo lỗi khi thiếu, sai dạng, rỗng không lý do hay một sự vụ hai hộ; nhãn đã đóng băng thì cảnh báo kèm số đếm; ca một số điện thoại báo cho nhiều hộ tách sang T053 vì phải đổi tin của S1; mã hộ do AI gán, chưa có người rà — bằng chứng: backend/tests/test_scenario_files.py::test_labels_have_household_id, ::test_checker_reports_household_problems, ::test_frozen_labels_without_household_id_are_reported_not_hidden; data/tools/check_scenario.py `check_households`; thử làm hỏng 7 chỗ, cả 7 đều đỏ
- [x] T031 [US5] [GĐ1] [Vai E] [~4h] Sinh S2 lũ sau bão Yagi 9/2024 (kế hoạch 10/12 là Thái Nguyên 10/2025, xem research.md R9) theo quy trình tạo kịch bản, thêm tin sai có chủ đích (tin cũ, chia sẻ lại, nhắn đồng loạt, khai khống), vai trò "giu_rieng" — data/scenarios/S2-yagi-bac-bo-2024-09/messages.jsonl — DoD: bộ kiểm 0 lỗi; bảng dữ liệu ghi nguồn sự kiện và cách sinh; test_s2_has_the_four_kinds_of_false_message bỏ xfail và xanh — Cập nhật 24/12 (Claude, Minh chưa rà): đã có S2 (109 tin, 74 sự vụ, tập giữ riêng, bộ kiểm 0 lỗi). Việc còn mở vì nhãn chỉ đánh dấu 8 tin sai mà không ghi loại, và tìm máy không thấy tin nhắn đồng loạt nào (0 cặp gần giống nhau), nên không chứng minh được đủ bốn loại; tệp đã đóng băng nên chờ T054 — Cập nhật 31/12 (Claude, Minh chưa rà): DoD bỏ vế "đủ bốn loại" theo quyết định ở T054; nhãn S2 đánh dấu 8 tin sai mà không ghi loại, đây là giới hạn phải nói khi công bố số — bằng chứng: backend/tests/test_scenario_files.py::test_s1_to_s4_sizes_and_checker, ::test_s2_has_false_messages
- [ ] T032 [US5] [GĐ1] [Vai D] [~4h] Gán nhãn S2 lần hai độc lập (người thứ hai không xem nhãn lần một, không sinh S2 và không chỉnh quy tắc; Vai A giải bất đồng, theo câu hỏi 6 ở research.md của F24), tính Cohen's kappa cho mức khẩn và cụm trùng, giải bất đồng — data/scenarios/S2-yagi-bac-bo-2024-09/datasheet.md — DoD: kappa và cách giải bất đồng ghi trong bảng dữ liệu; trạng thái rà nhãn "DA_RA_SOAT"; test_s2_labels_have_a_second_annotator_and_kappa bỏ xfail và xanh — Cập nhật 24/12 (Claude, Minh chưa rà): chưa có người gán thứ hai và chưa có kappa; nhãn S1 đến S4 do AI gán. `scenario.json` nằm trong sổ đóng băng, nên khi đổi trạng thái rà nhãn hay ghi kappa phải thêm dòng mới vào sổ cùng lúc
- [x] T033 [US5] [GĐ1] [Vai C] [~2h] Sổ đóng băng ghi băm tệp tin và tệp nhãn của S2, S4 (bản trước đòi ghi trước lần chỉnh đầu tiên; xem research.md R9); bộ chấm từ chối chấm khi băm lệch — backend/src/cuunan/replay/evaluate.py — DoD: T028 xanh; sổ đóng băng có ngày ghi trước mọi commit chỉnh quy tắc sau đó — Cập nhật 24/12 (Claude, Minh chưa rà): sổ là `eval/FROZEN.md` do F24 lập ngày 24/12/2026 (d44a9a20), có tin và nhãn của S2, S4; `cuunan-replay` dừng với mã 2 trước khi phát và bộ chấm ném lỗi khi tệp khác sổ. Sổ ghi sau hai lần đo thăm dò và các lần chỉnh luật ngày 17–19/12, không phải trước; tệp S2, S4 không đổi từ lúc tạo — bằng chứng: backend/tests/test_replay_frozen.py; backend/src/cuunan/replay/frozen.py; backend/tests/test_eval_frozen.py; thử làm hỏng 6 chỗ, cả 6 đều đỏ
- [x] T034 [US5] [GĐ1] [Vai E] [~4h] Sinh S3 lũ miền Trung 10/2025 (kế hoạch 10/12 là bão Yagi 9/2024, xem research.md R9) có nhãn đủ (gồm mã hộ) theo quy trình tạo kịch bản — data/scenarios/S3-lu-mien-trung-2025-10/messages.jsonl — DoD: bộ kiểm 0 lỗi; trình phát chạy hết S3 khi không có mạng — Cập nhật 24/12 (Claude, Minh chưa rà): kịch bản có thật là lũ miền Trung 10/2025, 120 tin, vai trò hiệu chuẩn; nhãn có mã hộ từ T030, do AI gán, chưa có người thứ hai rà — bằng chứng: backend/tests/test_replay_runner.py::test_s3_replays_with_network_blocked; backend/tests/test_scenario_files.py::test_s1_to_s4_sizes_and_checker; backend/tests/test_scenario_files.py::test_labels_have_household_id
- [x] T035 [US5] [GĐ1] [Vai E] [~4h] Sinh S4 ngập Hà Nội 9/2025 (kế hoạch 10/12 là mưa lớn TP.HCM 9/2026, xem research.md R9) có nhãn đủ (gồm mã hộ) theo quy trình tạo kịch bản — data/scenarios/S4-ngap-ha-noi-2025-09/messages.jsonl — DoD: bộ kiểm 0 lỗi; T029 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): đã có S4 (108 tin, 71 sự vụ, tập giữ riêng, bộ kiểm 0 lỗi, T029 xanh). Việc còn mở vì nhãn chưa có mã hộ và tệp đã đóng băng (chờ T054); việc phát hết S4 khi không có mạng chỉ được cho thấy ở lần đo duy nhất theo `eval/PROTOCOL.md` mục 2.1 — Cập nhật 31/12 (Claude, Minh chưa rà): DoD bỏ vế "gồm mã hộ" theo quyết định ở T054; phát hết S4 khi không có mạng lấy bằng chứng từ lần đo duy nhất — bằng chứng: backend/tests/test_scenario_files.py::test_s1_to_s4_sizes_and_checker
- [x] T053 [US5] [GĐ1] [Vai E] [~2h] Thêm vào S1 và S3 ca một số điện thoại báo cho hai hộ khác nhau (tách từ T030; đếm ngày 24/12/2026: cả bốn kịch bản không có số nào như vậy) — data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl — DoD: test_one_phone_reports_for_two_households bỏ xfail và xanh; bộ kiểm 0 lỗi; bộ đệm mô hình của S1 đủ lại 77/77 hoặc theo số tin mới, các số đã công bố trên S1 được đo lại; Vai A đồng ý đổi tin của S1 trước khi làm — Vai A quyết 31/12/2026: không đổi tin của S1, S3 vì mọi số đã công bố trên hai tập đó phải đo lại. Ca một số điện thoại báo cho hai hộ kiểm ở mức bàn trực — bằng chứng: backend/tests/test_household_pairs.py::test_the_desk_keeps_two_houses_and_the_ledger_says_why_without_the_number (nhánh hai tin cùng một số)
- [x] T054 [US5] [GĐ1] [Vai A] [~0.5h] Quyết cách bù phần S2 và S4 còn thiếu so với spec: không nhãn nào có `household_id`, tin sai không ghi loại. Hai tập đã đóng băng nên không sửa tại chỗ; chọn giữ nguyên và ghi giới hạn khi công bố số, hoặc sinh bản 2 có dòng mới trong sổ đóng băng — eval/PROTOCOL.md — DoD: quyết định ghi vào mục 7 của `eval/PROTOCOL.md` kèm ngày; AC-F04-17, AC-F04-18 của spec sửa theo — Vai A quyết 31/12/2026: giữ nguyên S2, S4 và ghi giới hạn cạnh con số; đã ghi vào `eval/PROTOCOL.md` mục 7.2, AC-F04-17 và AC-F04-18 sửa theo — bằng chứng: eval/PROTOCOL.md mục 7.2

---

## Phase 8: User Story 6 — Điều khiển buổi diễn tập: tạm dừng, tua, phiên mới [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: tạm dừng, tua tới, đồng hồ chạy tiếp sau khi phát xong, phiên diễn tập mới, kiểm vai `quan_tri`.

**Kiểm thử độc lập**: điều khiển trình phát qua lệnh trên kịch bản nhỏ với hàm chờ giả.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T036 [P] [US6] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử AC-F04-20: tạm dừng 5 phút ở 60x rồi chạy tiếp; không tin nào tiêm trong lúc dừng, không trùng, không bỏ — backend/tests/test_replay_runner.py — DoD: test_pause_resume_no_duplicate_no_loss đỏ trên mã hiện tại — bằng chứng: đỏ trước ở 58f0ee7 (trình phát chưa có tạm dừng, tua, đồng hồ sau tin cuối, đo độ trễ), còn thử làm hỏng thêm; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: tạm dừng không giữ đồng hồ kịch bản đứng yên (ở replay/runner.py) thì `tests/test_replay_rehearsal.py::test_pause_resume_no_duplicate_no_loss` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T037 [US6] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử AC-F04-21: tua từ 21:00 ngày 19/11 tới 04:00 ngày 20/11; tin bị vượt được tiêm theo thứ tự; tua lùi bị từ chối — backend/tests/test_replay_runner.py — DoD: test_seek_forward_injects_skipped_messages_in_order đỏ trên mã hiện tại — bằng chứng: đỏ trước ở 58f0ee7 (trình phát chưa có tạm dừng, tua, đồng hồ sau tin cuối, đo độ trễ), còn thử làm hỏng thêm; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: tua bỏ qua các tin trước mốc thay vì tiêm (ở replay/runner.py) thì `tests/test_replay_rehearsal.py::test_seek_forward_injects_skipped_messages_in_order` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T038 [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F04-22: sau tin cuối lúc 05:20, 10 phút thời gian thực (đồng hồ giả) thì đồng hồ hệ thống chỉ 05:30 — backend/tests/test_replay_runner.py — DoD: test_clock_keeps_running_after_end đỏ trên mã hiện tại — bằng chứng: đỏ trước ở 58f0ee7 (trình phát chưa có tạm dừng, tua, đồng hồ sau tin cuối, đo độ trễ), còn thử làm hỏng thêm; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: đồng hồ dừng ở tin cuối (ở replay/runner.py) thì `tests/test_replay_rehearsal.py::test_clock_keeps_running_after_end` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T039 [P] [US6] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F04-23: vai `truc_xa` gọi bắt đầu, tạm dừng, tua, dừng thì bị từ chối và nhật ký có bản ghi từ chối — backend/tests/test_api.py — DoD: test_denied_control_is_logged xanh — bằng chứng: kiểm thử từ chối có trong PR #133 (`tests/test_replay_rehearsal_api.py::test_denied_control_is_logged`, vai `truc_xa` cho bắt đầu, tạm dừng, chạy tiếp, tua; nhật ký `REPLAY:TU_CHOI`). Vai A quyết 16/12: giữ `chi_huy` và `quan_tri`, không thu hẹp về riêng `quan_tri`; ca từ chối với `truc_xa` là đủ cho phần vai. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T040 [US6] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử AC-F04-24: mở phiên mới sau một lượt phát; nhật ký cũ còn kiểm chứng được, kho trống, số thứ tự sự kiện không về 0, bản ghi đầu ghi mã phiên cũ — backend/tests/test_replay_runner.py — DoD: test_new_session_archives_previous_ledger đỏ trên mã hiện tại — bằng chứng: làm ở PR #133 (`tests/test_replay_rehearsal.py::test_new_session_archives_previous_ledger`, commit đỏ 58f0ee7). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T041 [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F04-25: cổng giả chậm 5 giây mỗi tin ở 600x; không bỏ, không đảo; trạng thái có độ trễ lớn nhất và số tin trễ quá 1 giây — backend/tests/test_replay_runner.py — DoD: test_status_reports_max_lag_when_gate_is_slow đỏ trên mã hiện tại — bằng chứng: đỏ trước ở 58f0ee7 (trình phát chưa có tạm dừng, tua, đồng hồ sau tin cuối, đo độ trễ), còn thử làm hỏng thêm; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: không ghi độ trễ của tin so với lịch (ở replay/runner.py) thì `tests/test_replay_rehearsal.py::test_status_reports_max_lag_when_gate_is_slow` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T042 [P] [US6] [GĐ1] [Vai D] [~2h] Viết kiểm thử giao diện cho màn Diễn tập: bắt đầu, tạm dừng, chạy tiếp, tua, mở phiên mới (xác nhận hai bước), hiện lời từ chối — web/e2e/dien-tap.spec.ts — DoD: kiểm thử đỏ trên giao diện hiện tại, chạy trên máy không mạng — bằng chứng: `web/e2e/drill-console.spec.ts` (máy chủ giả, CI); `web/e2e/dien-tap.spec.ts` (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T043 [US6] [GĐ1] [Vai B] [~3h] Tạm dừng và chạy tiếp: lịch tính theo thời gian chạy thực, không theo mốc bắt đầu — backend/src/cuunan/replay/runner.py — DoD: T036 xanh; T006 vẫn xanh — bằng chứng: làm ở PR #133: lịch theo mốc (giờ kịch bản, thời điểm thực) đặt lại khi bắt đầu, chạy tiếp, tua; T036 xanh. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T044 [US6] [GĐ1] [Vai B] [~3h] Tua tới một mốc giờ kịch bản: tiêm ngay mọi tin trước mốc theo thứ tự rồi phát tiếp; từ chối tua lùi — backend/src/cuunan/replay/runner.py — DoD: T037 xanh — bằng chứng: làm ở PR #133: `ReplayRunner.seek` và `POST /api/replay/seek`, ghi `REPLAY:TUA` kèm số tin đã tiêm; T037 xanh. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T045 [US6] [GĐ1] [Vai B] [~1.5h] Sau tin cuối, đồng hồ hệ thống chạy tiếp 1x từ giờ kịch bản cuối — backend/src/cuunan/replay/runner.py — DoD: T038 xanh; tác vụ định kỳ của F03 thấy đồng hồ chạy — Cập nhật 16/12 (Minh): làm ở PR #133: phát hết thì đồng hồ chạy tiếp 1x từ giờ kịch bản cuối (dừng giữa chừng thì đồng hồ đứng như cũ); T038 xanh. Chưa kiểm riêng tác vụ định kỳ F03. — Cập nhật 18/12 (Claude, Minh chưa rà): thêm kiểm thử tác vụ định kỳ I4 của F03 dùng đồng hồ chạy tiếp sau tin cuối; kiểm bằng cố ý cho đồng hồ đứng yên sau tin cuối thì cả hai kiểm thử của AC-F04-22 chuyển đỏ — bằng chứng: backend/tests/test_replay_rehearsal.py::test_clock_keeps_running_after_end; backend/tests/test_replay_rehearsal.py::test_periodic_tick_sees_the_clock_after_the_end
- [x] T046 [US6] [GĐ1] [Vai B] [~2h] Lệnh điều khiển phát lại đòi vai `quan_tri` (F26) và chế độ diễn tập; ghi nhật ký lần từ chối — backend/src/cuunan/api/main.py — DoD: T039 xanh; test_second_replay_start_is_a_conflict sửa để gọi với vai `quan_tri` và vẫn xanh — Cập nhật 16/12 (Minh): một phần ở PR #133: `/api/replay/pause`, `/resume`, `/seek` theo cùng luật vai với `/start` (chỉ huy hoặc quản trị); lần từ chối ghi `REPLAY:TU_CHOI`. Vai A quyết 16/12: giữ `chi_huy` và `quan_tri` (spec AC-F04-23, FR-023 đã sửa theo). Còn lại: đòi chế độ diễn tập. — Cập nhật 18/12 (Claude, Minh chưa rà): phần đòi chế độ diễn tập làm ở PR #161 (kiểm thử đỏ trước ở ab60b83, mã ở cd1a331), đã gộp vào feat/khung-du-an (7cfe704). `test_second_replay_start_is_a_conflict` nay chạy với cả `chi_huy` và `quan_tri`; `REHEARSAL_ROLES` đọc dòng `replay.control` của ma trận quyền để chỉ có một nguồn; kiểm bằng cố ý bỏ `quan_tri` khỏi dòng đó thì ca `quan_tri` chuyển đỏ — bằng chứng: backend/tests/test_replay_rehearsal_api.py::test_control_outside_rehearsal_is_refused_and_logged; backend/tests/test_replay_rehearsal_api.py::test_stop_outside_rehearsal_is_never_refused; backend/tests/test_api.py::test_second_replay_start_is_a_conflict
- [x] T047 [US6] [GĐ1] [Vai B] [~4h] Mở phiên diễn tập mới: lưu trữ nhật ký cũ (băm đầu chuỗi), làm trống kho, giữ số thứ tự sự kiện — backend/src/cuunan/service/center.py — DoD: T040 xanh; kiểm chứng chuỗi nhật ký cũ trả hợp lệ — bằng chứng: phần còn thiếu làm ở PR #133: `LEDGER:CHUOI_MOI` ghi `previous_boot_id`; cất nhật ký, làm trống kho, giữ seq đã có qua `reset_demo`; T040 xanh. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T048 [US6] [GĐ1] [Vai B] [~1.5h] Đếm tin trễ quá 1 giây và đưa vào trạng thái và bảng chỉ số — backend/src/cuunan/replay/runner.py — DoD: T041 xanh — Cập nhật 16/12 (Minh): làm ở PR #133: `max_lag_s`, `late_count` (trễ quá `LATE_S` = 1 giây, [Mục tiêu]) trong trạng thái `/api/replay`; T041 xanh. Chưa đưa vào `cuunan-replay --json`. — Cập nhật 18/12 (Claude, Minh chưa rà): phần đưa vào `cuunan-replay --json` làm ở PR #161 (kiểm thử đỏ trước ở 99786be, mã ở 558138d), đã gộp vào feat/khung-du-an (7cfe704) — bằng chứng: backend/tests/test_replay_rehearsal.py::test_status_reports_max_lag_when_gate_is_slow; backend/tests/test_replay_runner.py::test_paced_cli_replay_reports_lag; backend/tests/test_replay_runner.py::test_unpaced_cli_replay_has_no_lag_block
- [x] T049 [US6] [GĐ1] [Vai D] [~4h] Màn Diễn tập: nút tạm dừng, chạy tiếp, tua, mở phiên mới; hiện độ trễ lớn nhất, vai trò tập và kênh gốc mô phỏng — web/src/components/console/replay-view.tsx — DoD: T042 xanh; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/dien-tap.spec.ts` ca "tam dung, chay tiep, tua va bao cao sau buoi" (máy chủ thật, 02/01/2027); `web/e2e/drill-console.spec.ts` (máy chủ giả, CI)

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T050 [GĐ0] [Vai A] [~0.5h] Ghi phần dùng AI cho F04 (bản nháp spec, kiểm thử viết có AI hỗ trợ); ghi rõ không thêm phụ thuộc mới — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F04 kèm ngày — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F04 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T051 [GĐ0] [Vai E] [~1h] Chạy quickstart ba lần liên tiếp khi rút mạng trên laptop demo (mỗi lần khởi động lại máy chủ), ghi độ trễ lớn nhất ở 60x và ở tốc độ trình diễn đã chốt — specs/004-replay-simulator/quickstart.md — DoD: ba lần không lỗi; số đo của cả hai tốc độ ghi vào quickstart với nhãn `[Đã đo: ngày, máy]`
- [x] T052 [GĐ1] [Vai A] [~0.5h] Ghi phần dùng AI khi sinh và gán nhãn S2–S4 và người gán nhãn thứ hai (theo vai) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: mỗi kịch bản mới có một dòng — Cập nhật 24/12 (Claude, Minh chưa rà): S2, S3, S4 mỗi kịch bản đã có một dòng ở mục 3, ghi nhãn do AI đề xuất và chưa rà soát. Chưa có người gán nhãn thứ hai để ghi; khi T032 xong thì thêm vào cùng dòng — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 3, ba dòng ngày 17/12/2026

---

## Lịch theo mốc

<!-- Mỗi việc CÒN MỞ phải có mặt đúng khối của giai đoạn nó. Dạng: "- T012 · Vai C · ~2h · <tóm tắt>". -->

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự làm theo rủi ro cho demo. Tổng ~18.5h chia cho năm vai (Vai E ~7h, Vai B ~6.5h, Vai C ~3.5h, Vai D ~1h,
Vai A ~0.5h). Đường cắt: nếu 10:00 ngày 11/12 chưa xong T014, chuyển T008 và T011 sang GĐ1 (đổi nhãn) và AC-F04-01
giữ "Một phần"; không cắt T010, T013, T014, T016, T019.

- T013 · Vai B · ~1.5h · kiểm thử dừng rồi bấm lại và kho đã dùng (đỏ)
- T014 · Vai B · ~3h · sửa trình phát: một lượt duy nhất, từ chối kho đã dùng hay đồng hồ lùi
- T010 · Vai B · ~1h · tiêm với kênh `replay`
- T015 · Vai D · ~1h · màn Diễn tập hiện lời từ chối
- T011 · Vai B · ~1h · hàm chờ tiêm được và độ trễ lớn nhất trong trạng thái
- T050 · Vai A · ~0.5h · khai báo AI cho F04
- T051 · Vai E · ~1h · quickstart ba lần khi rút mạng trên laptop demo

### GĐ1 (13/12 → 07/01)

Tuần 13–19/12: bộ chấm (US4), S2, S3, S4 (tạo ngày 17/12). Tuần 20–26/12: mã hộ, sổ đóng băng (US5). Tuần
27/12–02/01: gán nhãn lần hai và điều khiển diễn tập (US6). Tuần 03–07/01: giao diện và khai báo.

- T027 · Vai E · ~1h · kiểm thử mã hộ
- T028 · Vai E · ~1.5h · kiểm thử S2 đóng băng
- T029 · Vai E · ~1h · kiểm thử cỡ S1–S4
- T030 · Vai E · ~3h · mã hộ trong nhãn S1, bộ sinh và bộ kiểm
- T031 · Vai E · ~4h · S2 đủ bốn loại tin sai (chờ T054)
- T032 · Vai D · ~4h · gán nhãn S2 lần hai và kappa
- T033 · Vai C · ~2h · sổ đóng băng và từ chối khi băm lệch
- T034 · Vai E · ~4h · sinh S3 lũ miền Trung
- T035 · Vai E · ~4h · S4 ngập Hà Nội có mã hộ (chờ T054)
- T036 · Vai E · ~1.5h · kiểm thử tạm dừng và chạy tiếp
- T037 · Vai E · ~1.5h · kiểm thử tua tới
- T038 · Vai E · ~1h · kiểm thử đồng hồ chạy tiếp sau khi phát xong
- T039 · Vai B · ~1h · kiểm thử vai `quan_tri`
- T040 · Vai B · ~1.5h · kiểm thử phiên diễn tập mới
- T041 · Vai E · ~1h · kiểm thử cổng chậm
- T042 · Vai D · ~2h · kiểm thử giao diện màn Diễn tập
- T043 · Vai B · ~3h · tạm dừng và chạy tiếp
- T044 · Vai B · ~3h · tua tới
- T045 · Vai B · ~1.5h · đồng hồ chạy tiếp
- T046 · Vai B · ~2h · kiểm vai và chế độ diễn tập
- T047 · Vai B · ~4h · phiên diễn tập mới
- T048 · Vai B · ~1.5h · đếm tin trễ
- T049 · Vai D · ~4h · nút điều khiển trên màn Diễn tập
- T052 · Vai A · ~0.5h · khai báo AI cho S2–S4
- T053 · Vai E · ~2h · một số điện thoại báo cho hai hộ (chờ Vai A đồng ý đổi tin S1)
- T054 · Vai A · ~0.5h · quyết cách bù phần S2, S4 còn thiếu so với spec

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F04-01 | `backend/tests/test_replay_runner.py::test_s1_order_and_schedule_at_60x_virtual_clock`; `backend/tests/test_replay_runner.py::test_injection_lateness_under_one_second` | T006, T008, T011 |
| AC-F04-02 | `backend/tests/test_replay_runner.py::test_two_runs_yield_identical_raw_messages` | T012 |
| AC-F04-03 | `backend/tests/test_replay_runner.py::test_s1_replays_with_network_blocked`; `backend/tests/test_replay.py::test_s1_scenario_safety_bar` | T012 |
| AC-F04-04 | `backend/tests/test_replay_eval.py::test_report_has_per_field_f1_and_p1_undertriage`; `backend/tests/test_replay.py::test_replay_and_evaluate_small_scenario` | T021, T024 |
| AC-F04-05 | `backend/tests/test_replay_runner.py::test_injected_messages_use_replay_channel_and_gate` | T007, T010 |
| AC-F04-06 | `backend/tests/test_replay_runner.py::test_field_text_is_injected_verbatim` | T007 |
| AC-F04-07 | `backend/tests/test_replay.py::test_replay_and_evaluate_small_scenario`; `backend/tests/test_replay_runner.py::test_s1_order_and_schedule_at_60x_virtual_clock` | T003, T006 |
| AC-F04-08 | `backend/tests/test_replay_runner.py::test_bad_message_is_logged_and_run_continues` | T009 |
| AC-F04-09 | `backend/tests/test_api.py::test_second_replay_start_is_a_conflict` | T005 |
| AC-F04-10 | `backend/tests/test_replay_runner.py::test_stop_then_start_never_runs_two_threads` | T013, T014 |
| AC-F04-11 | `backend/tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock` | T013, T014, T015 |
| AC-F04-12 | `backend/tests/test_replay.py::test_report_states_dataset_role_and_label_review` | T016, T019 |
| AC-F04-13 | `backend/tests/test_scenario_files.py::test_s1_passes_scenario_checker` | T018, T020 |
| AC-F04-14 | `backend/tests/test_replay.py::test_s1_replay_has_no_system_p1_downgrade` | T017 |
| AC-F04-15 | `backend/tests/test_replay_eval.py::test_scoring_uses_priority_at_arrival` | T022, T025 |
| AC-F04-16 | `backend/tests/test_replay_eval.py::test_report_counts_true_cases_downgraded_as_suspected_false` | T023, T026 |
| AC-F04-17 | `backend/tests/test_scenario_files.py::test_labels_have_household_id`; `backend/tests/test_household_pairs.py::test_the_desk_keeps_two_houses_and_the_ledger_says_why_without_the_number` | T027, T030, T053, T054 |
| AC-F04-18 | `backend/tests/test_scenario_files.py::test_held_out_scenarios_match_the_register`; `backend/tests/test_replay_rehearsal_api.py::test_a_held_out_scenario_cannot_be_started`; `backend/tests/test_replay_frozen.py::test_scorer_refuses_when_a_held_out_file_differs_from_the_register`; `backend/tests/test_replay_frozen.py::test_command_stops_before_replaying_a_changed_held_out_set`; `backend/tests/test_scenario_files.py::test_s2_has_false_messages`; `backend/tests/test_scenario_files.py::test_s2_labels_have_a_second_annotator_and_kappa` (xfail strict) | T028, T031, T032, T033, T054 |
| AC-F04-19 | `backend/tests/test_scenario_files.py::test_s1_to_s4_sizes_and_checker`; `backend/tests/test_replay_runner.py::test_s1_replays_with_network_blocked`; `backend/tests/test_replay_runner.py::test_s3_replays_with_network_blocked` | T029, T031, T034, T035 |
| AC-F04-20 | `backend/tests/test_replay_rehearsal.py::test_pause_resume_no_duplicate_no_loss`; `web/e2e/dien-tap.spec.ts` | T036, T042, T043, T049 |
| AC-F04-21 | `backend/tests/test_replay_rehearsal.py::test_seek_forward_injects_skipped_messages_in_order` | T037, T044 |
| AC-F04-22 | `backend/tests/test_replay_rehearsal.py::test_clock_keeps_running_after_end` | T038, T045 |
| AC-F04-23 | `backend/tests/test_replay_rehearsal_api.py::test_denied_control_is_logged` | T039, T046 |
| AC-F04-24 | `backend/tests/test_replay_rehearsal.py::test_new_session_archives_previous_ledger`; `web/e2e/dien-tap.spec.ts` | T040, T042, T047, T049 |
| AC-F04-25 | `backend/tests/test_replay_rehearsal.py::test_status_reports_max_lag_when_gate_is_slow` | T041, T048 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: đã xong; không chặn việc nào.
- **User Story 1**: T010 đổi kênh có thể làm đổi lời dẫn demo (câu hỏi mở cho trưởng nhóm); T011 trước T006, T008 xanh.
- **User Story 2**: T014 sửa cùng tệp với T011 (`runner.py`), nên làm T014 trước rồi T011 để tránh xung đột; T015
  chờ T014 chốt lời từ chối.
- **User Story 3**: T017 phụ thuộc F11 (lỗi xếp lại tự hạ P1) để xanh; T019 không phụ thuộc gì.
- **User Story 4**: T025 cần móc sau mỗi lần tiêm ở trình phát; dùng chung với F24 (bộ khung đánh giá).
- **User Story 5**: thứ tự dự kiến ngày 10/12 (T031, T032, rồi T033 trước mọi lần chỉnh quy tắc) không được giữ: S2 và S4
  đã đo thăm dò hai lần ngày 17/12, luật được chỉnh sau đó, sổ đóng băng lập ngày 24/12, T032 chưa làm. Thứ tự đang dùng
  là `eval/PROTOCOL.md` mục 2.1: chốt luật, rồi đo mỗi tập giữ riêng đúng một lần. T031 và T035 chờ T054.
- **User Story 6**: T046 phụ thuộc F26 (PR #11) cho vai `quan_tri`; T047 phụ thuộc F02 (lưu trữ chuỗi nhật ký).
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng và cập nhật mục Hiện trạng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T013 (Vai B, test_replay_runner.py), T016 (Vai C, test_replay.py) và T018 (Vai E, test_scenario_files.py)
viết cùng lúc; các kiểm thử khác trong test_replay_runner.py (T007, T012, T006, T008, T009) nối tiếp nhau trong
cùng tệp nên không đánh [P]; T014 (Vai B, runner.py) song song với T019 (Vai C, evaluate.py) và T015 (Vai D,
replay-view.tsx).
GĐ1: T021 (Vai C, test_replay_eval.py), T027 (Vai E, test_scenario_files.py), T036 (Vai E, test_replay_runner.py),
T039 (Vai B, test_api.py) và T042 (Vai D, dien-tap.spec.ts) song song; các kiểm thử còn lại của cùng tệp nối tiếp.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự ở mục Lịch theo mốc, mỗi việc ≤ 4h, commit nhỏ.
2. Trước khi đóng băng: chạy quickstart (T051) trên laptop demo, khởi động lại máy chủ trước buổi demo.
3. Sau 12/12: làm khối GĐ1 theo bốn tuần ở trên. Tập giữ riêng S2, S4 đo đúng một lần sau lần chỉnh luật cuối
   (`eval/PROTOCOL.md` mục 2.1).
4. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất (sau T054).
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Kiểm thử T009, T012, T018 khóa hành vi đã có nên xanh ngay; đó là ngoại lệ có chủ đích của quy tắc "đỏ trước".
- `[P]` chỉ gắn cho một việc trong mỗi nhóm việc sửa cùng một tệp (mẫu: "[P] = khác tệp").
- Chạy `python tools/check_specs.py --strict specs/004-replay-simulator` trước khi mở pull request.

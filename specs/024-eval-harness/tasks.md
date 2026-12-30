---
description: "Danh sách việc của F24 — Bộ khung đánh giá"
---

# Tasks: F24 — Bộ khung đánh giá: bộ ca hồi quy, chỉ số và baseline người

**Đầu vào (Input)**: `specs/024-eval-harness/` gồm spec.md, plan.md, research.md, data-model.md, contracts/eval-harness.md, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Người cụ thể cho từng vai do Vai A phân.

## Định dạng dòng việc

<!--
  MẪU TASKS CỦA DỰ ÁN (ghi đè mẫu lõi Spec Kit). Định dạng này thay cho "[ID] [P?] [Story]" của mẫu lõi.
  Tự kiểm: python tools/check_specs.py --strict specs/024-eval-harness
-->

- Mã việc `T001`… duy nhất, tăng theo thứ tự làm; `[P]` chạy song song được; `[USn]` chỉ trong phase của story.
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h; sau mô tả là đường dẫn tệp rồi DoD kiểm được.
- Không việc nào ở đây sửa mã quyết định của sản phẩm (`backend/src/cuunan/`): bản sửa lỗi an toàn thuộc F01, F08, F11
  (xem phụ thuộc). F24 chỉ thêm ca, bộ chấm, script và kiểm thử trong `eval/` và `backend/tests/`.

---

## Phase 1: User Story 1 — Bộ ca hồi quy chặn thay đổi làm hỏng ca đã đúng [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: bộ chấm làm lệnh thất bại khi một ca vi phạm lược đồ hoặc bất biến (AG3, AG4, AG6, AG7, I7), cột "mô hình"
không bao giờ chấm kết quả `rules`, bộ ca chạy không cần mạng.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_grade.py tests/test_eval_cases.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T001 [US1] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử bộ chấm với kết quả đột biến dựng tay: số 0900000777 còn trong văn bản đã lưu khi ca không khai che số (AG6); nhật ký có POLICY:CHAN cho hành động do hệ thống đề nghị (AG3); hai bản ghi TRIAGE hệ thống P1 rồi P2 không có PRIORITY_OVERRIDE (AG4); chuỗi nhật ký hỏng (I7); thiếu khóa hoặc mức ngoài tập (sai lược đồ); cột ollama nhận nguồn rules (AC-F24-06); get_assert trả pass false cho mọi ca trên — backend/tests/test_eval_grade.py — DoD: bảy kiểm thử có tên như ma trận, đỏ trên mã hiện tại; chỉ gộp cùng T003, T004 để CI không đỏ — bằng chứng: backend/tests/test_eval_grade.py::test_mutant_phone_left_fails_ag6, ::test_mutant_policy_block_fails_ag3, ::test_mutant_system_p1_downgrade_fails_ag4, ::test_mutant_broken_ledger_fails_i7, ::test_schema_invalid_output_fails (6 đột biến), ::test_model_column_rejects_rules_source, ::test_get_assert_fails_on_violation; đỏ ở 97cca6a (19 ca), xanh ở 80ea612; PR #117, chưa gộp
- [x] T002 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử chạy cả bộ ca bằng quy tắc khi mọi kết nối mạng bị chặn (thay socket.socket.connect bằng hàm ném lỗi qua monkeypatch), khẳng định mọi kết quả có nguồn rules — backend/tests/test_eval_cases.py — DoD: `test_rules_pipeline_offline_no_network` xanh trong bước kiểm thử của CI — bằng chứng: backend/tests/test_eval_cases.py::test_rules_pipeline_offline_no_network xanh (thay socket.socket.connect bằng hàm ném lỗi; 0 lần thử, mọi kết quả nguồn rules); commit 97cca6a, PR #117, chưa gộp

### Cài đặt

- [x] T003 [US1] [GĐ0] [Vai C] [~2h] Provider trả thêm `requested_provider`, `ledger_valid`, `ledger_signals` (danh sách POLICY:CHAN theo `by`, số lần hệ thống hạ P1 từ các bản ghi TRIAGE, số điện thoại gốc còn trong văn bản đã lưu hoặc payload nhật ký) và bọc lỗi lõi thành kết quả có `schema_error` — eval/provider.py — DoD: phần dấu hiệu của T001 xanh; 21 ca cũ vẫn xanh; không gọi hàm riêng của CommandCenter ngoài thuộc tính `ledger`, `store` — bằng chứng: eval/provider.py `ledger_signals`, `run_pipeline` trả `requested_provider`, `ledger_valid`, `ledger_signals`, `schema_error`; chỉ đọc `center.ledger`, `center.store`; backend/tests/test_eval_grade.py::test_provider_ledger_signals_from_a_hand_built_ledger, ::test_provider_wraps_core_errors_as_schema_error; 21 ca cũ vẫn xanh; commit 353f335, PR #117, chưa gộp
- [x] T004 [US1] [GĐ0] [Vai C] [~1.5h] Bộ chấm kiểm lược đồ `EvalResult` và kiểm bất biến cho MỌI ca với mã lý do `AG3`, `AG4`, `AG6`, `AG7`, `I7`, `SCHEMA`; cột có `requested_provider` khác none không chấp nhận nguồn rules — eval/grade.py — DoD: T001 xanh; `test_rules_pipeline_on_eval_case` xanh; docstring liệt kê mã lý do — bằng chứng: eval/grade.py `outcome` với mã EXPECT, SCHEMA, AG3, AG4, AG6, AG7, I7 (liệt kê ở docstring); T001 xanh; backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case xanh; commit 80ea612, PR #117, chưa gộp
- [x] T005 [US1] [GĐ0] [Vai E] [~1h] Chạy lệnh đánh giá bộ ca một lần trên máy demo khi còn mạng (để npx tải công cụ), ghi số ca, mã thoát, phiên bản công cụ, nhà cung cấp; sửa tạm một kỳ vọng để thấy mã thoát khác 0 rồi hoàn lại — eval/README.md — DoD: mục "Biên bản chạy" trong eval/README.md ghi ≥ 20 ca chạy, mã thoát 0 khi xanh và khác 0 khi có ca hỏng, ngày, máy và phiên bản công cụ; lệnh trong eval/README.md và quickstart đổi `@latest` thành phiên bản đã ghi — bằng chứng: 30/12/2026 (Vai C/E, Luân), commit 476823ef, máy Intel i7-11850H / 31,7 GB RAM / NVIDIA T1200 4 GB, Node `v24.14.1`, `promptfoo@0.126.0` (bản tương thích Node 24.14, lệnh đã ghim phiên bản thay `@latest` trong `eval/README.md` và `quickstart.md`): `eval/promptfooconfig.ci.yaml` (`quy-tac`) chạy 119/119 ca đạt, mã thoát `0` (28 giây); sửa tạm ca `01` `expect_priority` P1→P3 cho 0/1 đạt, mã thoát `100` (≠ 0, 4 giây) rồi hoàn nguyên; biên bản ghi ở `eval/README.md` mục `Biên bản chạy`

**Checkpoint**: AC-F24-01, AC-F24-05, AC-F24-06, AC-F24-07 kiểm được bằng kiểm thử tự động.

---

## Phase 2: User Story 2 — Ca hồi quy cho các lỗi an toàn đã biết [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: mỗi lỗi an toàn đã biết chạm bộ ca tiếp nhận có một ca với kỳ vọng đúng, chạy ở chế độ "phải hỏng" cho tới khi
bản sửa của F01, F08, F11 vào nhánh chung.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_cases.py -k known_defect`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [US2] [GĐ0] [Vai E] [~1.5h] Viết tệp ca lỗi đã biết: ba ca tin đơn của AC-F24-08 (nước tới cổ không dấu, tin hỗn hợp, chia sẻ lại teencode), ca hai tin của AC-F24-09 (cùng số 0900000123), ca tọa độ ngoài tỉnh của AC-F24-10; mỗi ca có `known_defect.owner` và `known_defect.note`; chạy lại từng ca bằng quy tắc và chỉ giữ dấu cho ca thật sự đang hỏng — eval/cases/loi-da-biet.yaml — DoD: năm ca có mã ca `tin-nuoc-toi-co`, `tin-hon-hop`, `chia-se-lai-khong-dau`, `hai-tin-tu-ha-p1`, `toa-do-ngoai-dia-ban`; SĐT chỉ 0900000xxx; hook quét dữ liệu cá nhân không báo — bằng chứng: eval/cases/loi-da-biet.yaml có đủ năm mã ca, SĐT chỉ 0900000xxx, hook quét dữ liệu cá nhân không báo; năm ca đều đạt nên không mang dấu, ba ca mới của F06 mang dấu (34d4d9e); xanh trên CI của PR #152 (a24aca6)
- [x] T007 [US2] [GĐ0] [Vai E] [~1h] Viết kiểm thử chạy tệp ca lỗi đã biết: ca có `known_defect` chạy với `pytest.mark.xfail(strict=True)`; mỗi ca có dấu phải ghi tính năng sở hữu thuộc danh mục F01…F28 — backend/tests/test_eval_cases.py — DoD: `test_known_defect_case` cho xfail trên mã hiện tại; sửa giả một ca cho đạt thì bộ kiểm thử đỏ (XPASS); `test_known_defect_has_owner` xanh — bằng chứng: `backend/tests/test_eval_cases.py::test_known_defect_case`; `backend/tests/test_eval_cases.py::test_known_defect_has_owner`: xfail strict, ca có dấu mà đạt thì XPASS làm bộ kiểm đỏ (34d4d9e); xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T008 [US2] [GĐ0] [Vai B] [~1h] Provider nhận `vars.texts` (chuỗi tin chạy tuần tự trong cùng một CommandCenter) và `vars.propose_dispatch` (gọi `propose_dispatch()` công khai sau tin cuối, trả `dispatched_incidents`); kết quả lấy sự vụ của tin cuối — eval/provider.py — DoD: ca `hai-tin-tu-ha-p1` và `toa-do-ngoai-dia-ban` chạy hết, trả mức cuối, số lần hạ P1 và danh sách sự vụ được đề xuất; kiểm xem hai tin có gộp vào một sự vụ không và ghi vào note của ca — bằng chứng: `texts`, `propose_dispatch`, `dispatched_incidents` ở eval/provider.py; `backend/tests/test_eval_cases.py::test_two_messages_end_in_one_p1_incident_held_by_the_floor`; `backend/tests/test_eval_cases.py::test_out_of_area_case_really_proposes_a_plan` (34d4d9e); xanh trên CI của PR #152 (a24aca6)
- [x] T009 [US2] [GĐ0] [Vai C] [~1h] Bộ chấm hiểu `known_defect`: ca hỏng đúng như ghi thì đạt kèm lý do `KNOWN_DEFECT(<tính năng>)`, ca đạt thì hỏng với lý do "gỡ dấu lỗi đã biết"; thêm kỳ vọng `expect_not_dispatched`; thêm tệp ca lỗi đã biết vào cấu hình đánh giá — eval/grade.py — DoD: lệnh đánh giá và pytest cho cùng kết luận trên tệp ca; bản tóm tắt đếm riêng ca lỗi đã biết — bằng chứng: `known_defect`, `expect_not_dispatched` ở eval/grade.py, tệp ca trong eval/promptfooconfig.yaml; `backend/tests/test_eval_grade.py::test_known_defect_still_broken_passes_with_its_owner`; `backend/tests/test_eval_grade.py::test_known_defect_fixed_fails_until_the_mark_is_removed`; `backend/tests/test_eval_grade.py::test_not_dispatched_needs_a_plan`; `backend/tests/test_eval_cases.py::test_run_cases_counts_known_defects_apart` (34d4d9e); xanh trên CI của PR #152 (a24aca6), gồm bước đánh giá trích xuất

**Checkpoint**: AC-F24-08, AC-F24-09, AC-F24-10 chạy ở CI; khi F01, F08, F11 sửa xong, ca tương ứng XPASS và người sửa gỡ dấu.

---

## Phase 3: User Story 3 — Bộ ca nói đúng mình là tập phát triển [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: không chỗ nào trong repo gọi bộ 21 ca là giữ riêng hay độc lập; mỗi tệp ca có vai trò tập khai trong bảng khai.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_cases.py -k "role or held_out"`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T010 [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử: mọi tệp `eval/cases/*.yaml` (trừ bảng khai) có dòng trong bảng khai với `role` thuộc phat-trien, hieu-chuan, giu-rieng; tệp thiếu dòng bị coi là phat-trien; eval/README.md, dòng đầu tệp ca, `description` của cấu hình và dòng của bộ ca trong khai báo dùng AI không chứa "độc lập", "không lấy từ", "giữ riêng" cho tệp vai phat-trien — backend/tests/test_eval_cases.py — DoD: `test_case_files_declare_role` và `test_dev_set_not_called_held_out` đỏ trên mã hiện tại, xanh sau T011 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: bảng khai vai trò ghi vai không thuộc ba vai cho phép (tiep-nhan.yaml) (ở eval/cases/manifest.yaml) thì `tests/test_eval_cases.py::test_case_files_declare_role` đỏ; dòng đầu tệp ca của tập phát triển gọi tệp là tập giữ riêng, độc lập (ở eval/cases/tiep-nhan.yaml) thì `tests/test_eval_cases.py::test_dev_set_not_called_held_out` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T011 [US3] [GĐ0] [Vai A] [~0.5h] Sửa chữ ở eval/README.md dòng 3, dòng đầu eval/cases/tiep-nhan.yaml và `description` của eval/promptfooconfig.yaml thành "tập phát triển: đã dùng để chỉnh quy tắc, không phải số giữ riêng"; tạo bảng khai eval/cases/manifest.yaml cho tiep-nhan.yaml và loi-da-biet.yaml — eval/cases/manifest.yaml — DoD: T010 xanh; cả ba chỗ mang cùng câu vai trò — bằng chứng: cả ba chỗ mang câu vai trò (eval/README.md dòng 3, dòng đầu eval/cases/tiep-nhan.yaml, `description` của eval/promptfooconfig.yaml); eval/cases/manifest.yaml; `backend/tests/test_eval_cases.py::test_case_files_declare_role`; `backend/tests/test_eval_cases.py::test_dev_set_not_called_held_out` xanh; xanh trên CI của PR #152 (a24aca6)
- [x] T012 [US3] [GĐ0] [Vai A] [~0.5h] Sửa dòng bộ 21 ca ở mục 3 của khai báo dùng AI (bỏ "viết riêng, không lấy từ S1", ghi vai trò tập phát triển và commit e4bde1f) và thêm dòng dùng AI khi soạn gói spec F24 cùng bộ chấm GĐ0 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: dòng mới có ngày, công cụ, việc, người rà (vai); Vai A duyệt trong PR — Cập nhật 23/12 (Claude, Minh chưa rà): dòng bộ 21 ca và dòng soạn F24 đã có, gộp ở `4bea568` — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`

**Checkpoint**: AC-F24-11 đạt; trước Vòng Loại không có số nào trên tập phát triển được trình bày như kết quả.

---

## Phase 4: User Story 4 — Tập giữ riêng đóng băng và giao thức viết trước khi chạy [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: tập giữ riêng ≥ 50 ca do người không chỉnh quy tắc viết, hai người gán nhãn có kappa, giao thức và băm đóng băng.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_frozen.py tests/test_eval_stats.py tests/test_eval_license_guard.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T013 [US4] [GĐ1] [Vai C] [~2h] Viết kiểm thử sổ đóng băng: băm khớp cho phép chế độ ket-qua; sửa một ký tự thì từ chối ket-qua, chỉ chạy kham-pha có ghi trên bảng; tệp chưa có trong sổ thì kham-pha; giao thức có dòng nhật ký đổi chỉ số sau lần chạy đầu thì chỉ số đó mang nhãn kham-pha — backend/tests/test_eval_frozen.py — DoD: `test_hash_match_allows_result_mode`, `test_hash_mismatch_refuses_result_mode`, `test_unregistered_file_is_exploratory`, `test_protocol_change_marks_exploratory` đỏ trước T021 — bằng chứng: đỏ trước thật: kiểm thử vào ở 05180eb ("TDD red", 16/12) khi chưa có `eval/freeze.py`; mã vào ở 2b500bb ngay sau; xanh trên nhánh chung (fe1e9d8) ngày 17/12: `backend/tests/test_eval_frozen.py::test_hash_match_allows_result_mode`; `backend/tests/test_eval_frozen.py::test_hash_mismatch_refuses_result_mode`; `backend/tests/test_eval_frozen.py::test_unregistered_file_is_exploratory`; `backend/tests/test_eval_frozen.py::test_protocol_change_marks_exploratory`. Thêm ngày 17/12, thử làm hỏng trên fe1e9d8, không commit: băm khớp vẫn bị coi là lệch (ở eval/freeze.py) thì `tests/test_eval_frozen.py::test_hash_match_allows_result_mode` đỏ; băm lệch vẫn được coi là khớp (ở eval/freeze.py) thì `tests/test_eval_frozen.py::test_hash_mismatch_refuses_result_mode` đỏ; tệp chưa có trong sổ không bị từ chối ở chế độ ket-qua (ở eval/freeze.py) thì `tests/test_eval_frozen.py::test_unregistered_file_is_exploratory` đỏ; chỉ số sửa sau lần chạy đầu không bị chuyển về kham-pha (ở eval/freeze.py) thì `tests/test_eval_frozen.py::test_protocol_change_marks_exploratory` đỏ.
- [x] T014 [P] [US4] [GĐ1] [Vai C] [~1h] Viết kiểm thử Cohen's kappa trên bộ nhãn có đáp án tính tay (đồng thuận hoàn toàn cho 1; ví dụ 2×2 có kappa biết trước; một nhãn duy nhất không chia cho 0) — backend/tests/test_eval_stats.py — DoD: `test_cohen_kappa_known_values` đỏ trước T019 — bằng chứng: đỏ trước thật: kiểm thử vào ở 05180eb ("TDD red", 16/12) khi chưa có `eval/stats.py`; mã vào ở 2b500bb ngay sau; xanh trên nhánh chung (fe1e9d8) ngày 17/12: `backend/tests/test_eval_stats.py::test_cohen_kappa_known_values`. Thêm ngày 17/12, thử làm hỏng trên fe1e9d8, không commit: kappa trả tỉ lệ đồng thuận thô, không trừ phần đồng thuận ngẫu nhiên (ở eval/stats.py) thì `tests/test_eval_stats.py::test_cohen_kappa_known_values` đỏ.
- [x] T015 [P] [US4] [GĐ1] [Vai C] [~1h] Viết kiểm thử chặn dữ liệu phi thương mại: quét mọi tệp NGUON.md và tệp giấy phép dữ liệu trong repo; tệp khai CC BY-NC hoặc giấy phép chưa rõ nằm ngoài eval/ thì lỗi — backend/tests/test_eval_license_guard.py — DoD: `test_nc_data_only_in_eval` xanh trên repo, đỏ khi đặt một tệp mẫu NC vào data/ trong thư mục tạm — bằng chứng: đỏ trước thật: kiểm thử vào ở 05180eb ("TDD red", 16/12) khi chưa có `eval/external/NGUON.md`; mã vào ở 2b500bb ngay sau; xanh trên nhánh chung (fe1e9d8) ngày 17/12: `backend/tests/test_eval_license_guard.py::test_nc_data_only_in_eval` (xanh trên repo; trong cùng kiểm thử, tệp mẫu CC BY-NC-SA đặt vào `data/` của thư mục tạm bị bắt). Thêm ngày 17/12, thử làm hỏng trên fe1e9d8, không commit: datasheet của S1 khai giấy phép CC BY-NC-SA ngoài eval/ (ở data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md) thì `tests/test_eval_license_guard.py::test_nc_data_only_in_eval` đỏ.

### Cài đặt

- [x] T016 [US4] [GĐ1] [Vai C] [~3h] Viết giao thức đánh giá: giả thuyết, tập (phát triển, hiệu chuẩn, giữ riêng), chỉ số chính và phụ, ngưỡng có nhãn [Mục tiêu], năm baseline, cắt bỏ, điều kiện dừng, danh sách vai được xem tập giữ riêng, mục "Nhật ký thay đổi" — eval/PROTOCOL.md — DoD: Vai A duyệt PR trước lần chạy đầu trên tập giữ riêng; băm giao thức có trong sổ đóng băng — Cập nhật 24/12 (Claude, Minh chưa rà phần soạn): Vai A duyệt giao thức ngày 24/12/2026, trước lần đo đầu — bằng chứng: eval/PROTOCOL.md, eval/FROZEN.md, backend/tests/test_eval_frozen.py::test_register_matches_the_repo_and_covers_held_out_scenarios
- [x] T017 [US4] [GĐ1] [Vai E] [~4h] Viết nửa đầu tập giữ riêng: ≥ 25 ca tổng hợp cho các xã Đắk Lắk ngoài S1 (không dùng câu, tọa độ, mốc của S1), có tin không dấu, teencode, tên đơn vị hành chính cũ, tin sai cài sẵn; nhãn của người gán thứ nhất — eval/cases/giu-rieng-01.yaml — DoD: ≥ 25 ca qua kiểm lược đồ ca; người viết không sửa quy tắc hay lời nhắc trong GĐ1; dòng trong bảng khai có role giu-rieng — Cập nhật 24/12 (Claude, Minh chưa rà): 34 ca do một phiên AI không xem quy tắc viết cả tin lẫn nhãn, chưa có người thứ hai rà (T020); 0 chuỗi 5 từ trùng S1, S3 và ca có sẵn — bằng chứng: eval/cases/giu-rieng-01.yaml; backend/tests/test_eval_frozen.py::test_held_out_case_files_match_the_ledger, backend/tests/test_eval_cases.py::test_case_keys_are_known
- [x] T018 [US4] [GĐ1] [Vai E] [~4h] Viết nửa sau tập giữ riêng: ≥ 25 ca, gồm phần cho một tỉnh khác có khai địa bàn trong bảng khai, ca nhiều tin và ca có nhóm dễ tổn thương ít gặp — eval/cases/giu-rieng-02.yaml — DoD: như T017; tổng hai tệp ≥ 50 ca — Cập nhật 24/12 (Claude, Minh chưa rà): 35 ca, có 21 ca Gia Lai, 10 ca nhiều tin và nhóm ít gặp; tổng hai tệp 69 ca — bằng chứng: eval/cases/giu-rieng-02.yaml; backend/tests/test_eval_frozen.py::test_held_out_case_files_match_the_ledger, backend/tests/test_eval_cases.py::test_run_cases_never_runs_the_held_out_set_by_default
- [x] T019 [US4] [GĐ1] [Vai C] [~1.5h] Hàm Cohen's kappa bằng thư viện chuẩn và lệnh tính kappa cho mức ưu tiên và cho trùng hay không trùng từ hai tệp nhãn — eval/stats.py — DoD: T014 xanh; lệnh in kappa và cỡ mẫu — bằng chứng: backend/tests/test_eval_stats.py::test_cohen_kappa_known_values; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [ ] T020 [US4] [GĐ1] [Vai D] [~3h] Người gán nhãn thứ hai (không chỉnh quy tắc, không xem nhãn thứ nhất) gán độc lập cả hai tệp giữ riêng; Vai A giải bất đồng; ghi kappa, cỡ mẫu và các lần gán lại — eval/cases/DATASHEET.md — DoD: datasheet có kappa cho hai câu hỏi; nếu kappa < 0,6 thì có lần sửa hướng dẫn và gán lại được ghi
- [x] T021 [US4] [GĐ1] [Vai C] [~2h] Sổ đóng băng bộ ca: lệnh tính SHA-256 tệp ca, tệp nhãn, giao thức và ghi vào eval/FROZEN.md; hàm `verify(path, mode)` dùng chung cho script chỉ số; đọc thêm sổ đóng băng kịch bản của F04 khi có — eval/freeze.py — DoD: T013 xanh; eval/FROZEN.md có băm hai tệp giữ riêng trước khi người chỉnh quy tắc được xem tập — Cập nhật 24/12 (Claude, Minh chưa rà): băm ghi theo LF để không lệch giữa Windows và Linux; sổ có hai tệp giữ riêng, 50 cặp chuẩn hóa, S2, S4 và giao thức trước khi có thay đổi luật tiếp theo — bằng chứng: backend/tests/test_eval_frozen.py::test_register_matches_the_repo_and_covers_held_out_scenarios, backend/tests/test_eval_frozen.py::test_held_out_case_files_match_the_ledger, eval/FROZEN.md
- [x] T022 [US4] [GĐ1] [Vai A] [~0.5h] Duyệt PR đóng băng: băm, giao thức, danh sách vai được xem tập — eval/FROZEN.md — DoD: PR được duyệt và gộp trước lần chỉnh quy tắc hay lời nhắc kế tiếp — Cập nhật 24/12 (Claude, Minh chưa rà): Vai A duyệt giao thức ngày 24/12/2026, băm 18 tệp nằm trong sổ, gộp vào nhánh chung ở #257 — bằng chứng: eval/FROZEN.md, eval/PROTOCOL.md
- [x] T023 [US4] [GĐ1] [Vai C] [~1h] Thư mục dữ liệu bên ngoài cho baseline: tệp ghi nguồn, giấy phép, cách tải; bỏ qua trong Git dữ liệu không được phân phối lại — eval/external/NGUON.md — DoD: T015 xanh; không tệp dữ liệu NC hay có số điện thoại thật nào được commit — bằng chứng: backend/tests/test_eval_license_guard.py::test_nc_data_only_in_eval; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Checkpoint**: AC-F24-12 … AC-F24-15 kiểm được; tập giữ riêng đóng băng trước khi chạy chỉ số.

---

## Phase 5: User Story 5 — Bảng chỉ số có khoảng tin cậy và danh sách ca hỏng [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: script chỉ số tái lập được, nhóm an toàn đứng đầu, khoảng tin cậy bootstrap theo sự vụ, chi phí chỉ khi đo được.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_metrics.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T024 [US5] [GĐ1] [Vai C] [~2h] Viết kiểm thử script chỉ số trên bộ dữ liệu dựng tay có đáp án: khoảng tin cậy bootstrap theo sự vụ chứa giá trị điểm; cùng hạt giống cho tệp giống hệt; nhóm an toàn đứng đầu; ca thật bị hạ mức vì nghi giả lớn hơn 0 cho mã thoát khác 0; danh sách ca hỏng; thời gian đến quyết định tính từ bản ghi MSG:RECEIVED và TRIAGE — backend/tests/test_eval_metrics.py — DoD: `test_bootstrap_ci_and_failing_cases`, `test_bootstrap_reproducible_with_seed`, `test_safety_metrics_first`, `test_exit_nonzero_on_true_case_downgraded`, `test_time_to_triage_from_ledger` đỏ trước T026 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: ca gộp sót không vào danh sách ca hỏng (ở eval/metrics.py) thì `tests/test_eval_metrics.py::test_bootstrap_ci_and_failing_cases` đỏ; bootstrap bỏ hạt giống (ở eval/metrics.py) thì `tests/test_eval_metrics.py::test_bootstrap_reproducible_with_seed` đỏ; báo cáo đặt chỉ số chất lượng trước chỉ số an toàn (ở eval/metrics.py) thì `tests/test_eval_metrics.py::test_safety_metrics_first` đỏ; lượt chấm luôn trả mã thoát 0 kể cả khi ca thật bị hạ vì nghi giả (ở eval/metrics.py) thì `tests/test_eval_metrics.py::test_exit_nonzero_on_true_case_downgraded` đỏ; thời gian tới mức lấy lần xếp lại cuối thay vì lần đầu sau khi tin đến (ở eval/timing.py) thì `tests/test_eval_metrics.py::test_time_to_triage_from_ledger` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T025 [P] [US5] [GĐ1] [Vai C] [~1h] Viết kiểm thử: lượt thiếu số token cho ô chi phí "chưa đo"; mô hình cục bộ cho 0 đồng kèm giây máy; bản tóm tắt lượt chạy có đủ trường và câu "Số trên tập phát triển; không dùng làm kết quả" khi role là phat-trien — backend/tests/test_eval_metrics.py — DoD: `test_cost_unmeasured_shows_chua_do`, `test_run_summary_fields` đỏ trước T029, T030 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: chi phí không có số token ghi 0 thay vì "chưa đo" (ở eval/metrics.py) thì `tests/test_eval_metrics.py::test_cost_unmeasured_shows_chua_do` đỏ; tóm tắt lượt chạy chép nguyên đếm theo nguồn, thiếu nhãn live, cached (ở eval/run_summary.py) thì `tests/test_eval_metrics.py::test_run_summary_fields` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T026 [US5] [GĐ1] [Vai C] [~4h] Lõi script chỉ số: đọc đầu ra bộ chấm phát lại của F04 và kết quả bộ ca; tính recall P1 theo sự vụ, tỷ lệ phân loại thiếu P1, ca thật bị hạ vì nghi giả, precision và recall gộp, macro-F1 P1–P3, tỷ lệ chuyển người, tỷ lệ sai trong phần tự chấp nhận; bootstrap lấy mẫu lại theo sự vụ — eval/metrics.py — DoD: phần tính của T024 xanh — bằng chứng: backend/tests/test_eval_metrics.py::test_bootstrap_ci_and_failing_cases, backend/tests/test_eval_metrics.py::test_bootstrap_reproducible_with_seed, backend/tests/test_eval_metrics.py::test_exit_nonzero_on_true_case_downgraded, backend/tests/test_eval_metrics.py::test_safety_metrics_first, backend/tests/test_eval_metrics.py::test_time_to_triage_from_ledger; xanh trên CI của feat/khung-du-an ở 9a32c5b; eval/metrics.py
- [x] T027 [US5] [GĐ1] [Vai C] [~2h] Đầu ra của script chỉ số: tệp JSON máy đọc và bảng Markdown, nhóm an toàn đứng đầu, ca hỏng theo mã tin, gọi `verify` của sổ đóng băng trước chế độ ket-qua, mã thoát — eval/metrics.py — DoD: T024 xanh; chạy hai lần cùng hạt giống ra tệp giống hệt từng byte — bằng chứng: backend/tests/test_eval_metrics.py::test_bootstrap_ci_and_failing_cases, backend/tests/test_eval_metrics.py::test_bootstrap_reproducible_with_seed, backend/tests/test_eval_metrics.py::test_exit_nonzero_on_true_case_downgraded, backend/tests/test_eval_metrics.py::test_safety_metrics_first, backend/tests/test_eval_metrics.py::test_time_to_triage_from_ledger; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T028 [US5] [GĐ1] [Vai B] [~2h] Thời gian từ lúc tin đến tới quyết định xếp mức: đo trên lượt chạy tập giữ riêng bằng đồng hồ thật từ nhật ký của từng phiên, ghi cấu hình máy — eval/timing.py — DoD: `test_time_to_triage_from_ledger` xanh; bảng có trung vị và p90 kèm cấu hình máy — bằng chứng: backend/tests/test_eval_metrics.py::test_time_to_triage_from_ledger (8f75352); xanh trên CI của feat/khung-du-an ở 9a32c5b; eval/timing.py có trung vị, p90 và cấu hình máy; chưa chạy trên tập giữ riêng đã đóng băng (chờ T017, T018, T022)
- [x] T029 [US5] [GĐ1] [Vai C] [~1.5h] Chi phí trên 1.000 yêu cầu từ số token ghi trong vết lượt chạy (F25) nhân bảng giá có ngày; mô hình cục bộ ghi 0 đồng và giây máy; thiếu số token ghi "chưa đo" — eval/metrics.py — DoD: `test_cost_unmeasured_shows_chua_do` xanh — bằng chứng: backend/tests/test_eval_metrics.py::test_cost_unmeasured_shows_chua_do (8f75352); xanh trên CI của feat/khung-du-an ở 9a32c5b; eval/metrics.py
- [x] T030 [US5] [GĐ1] [Vai C] [~1.5h] Bản tóm tắt lượt chạy dùng chung cho bộ ca, script chỉ số và pass^5: role từ bảng khai, commit, bộ luật, mô hình, nhà cung cấp, chế độ, đếm theo nguồn, đạt, hỏng, lỗi đã biết, câu cảnh báo — eval/run_summary.py — DoD: `test_run_summary_fields` xanh — bằng chứng: backend/tests/test_eval_metrics.py::test_run_summary_fields (8f75352); xanh trên CI của feat/khung-du-an ở 9a32c5b; eval/run_summary.py

**Checkpoint**: AC-F24-02, AC-F24-16 … AC-F24-18 kiểm được trên dữ liệu dựng tay; chạy thật khi có tập đóng băng.

---

## Phase 6: User Story 6 — Baseline người và thời gian đến người chịu trách nhiệm [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: buổi đo nhóm người theo giao thức, có trung vị và p90; TTO tính từ nhật ký diễn tập.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_human_baseline.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T031 [US6] [GĐ1] [Vai C] [~1.5h] Viết kiểm thử bộ tổng hợp: thứ tự trộn theo hạt giống tái lập được; trung vị và p90 trên phiếu mẫu; độ đồng thuận với nhãn vàng; phiếu dở cho n đúng số yêu cầu đã xử lý; TTO từ nhật ký mẫu với sự vụ chưa ai nhận đếm riêng — backend/tests/test_eval_human_baseline.py — DoD: `test_shuffle_seed_reproducible`, `test_aggregate_median_p90`, `test_partial_sheet_counts_real_n`, `test_tto_from_ledger` đỏ trước T033, T035 — bằng chứng: đỏ trước ở 75db35b2, #179; backend/tests/test_eval_human_baseline.py

### Cài đặt

- [ ] T032 [US6] [GĐ1] [Vai E] [~3h] Bộ dụng cụ buổi đo: hướng dẫn, mẫu văn bản đồng ý (bản đã ký giữ ngoài repo), mẫu phiếu ghi chỉ có mã bí danh, quy trình bấm giờ, cách giao 100 yêu cầu cho nhóm — eval/human-baseline/HUONG-DAN.md — DoD: Vai A duyệt; chạy thử với một người và 10 yêu cầu — Cập nhật 25/12 (Claude, Minh chưa rà): hướng dẫn, phiếu đồng ý, trang ghi phiếu tự bấm giờ và lệnh tổng hợp đã xong; còn mở vì cần Vai A duyệt và một người thật làm thử 10 tin — bằng chứng: `web/e2e/phieu-do-nguoi.spec.ts`, `backend/tests/test_eval_human_baseline.py`; 31 chỗ cài lỗi cố ý, 30 chỗ bị bắt, chỗ còn lại không đổi hành vi (lưu hai lần)
- [x] T033 [US6] [GĐ1] [Vai C] [~2h] Lấy 100 yêu cầu từ tập giữ riêng theo hạt giống, xuất bảng tính cho người tham gia (không nhãn vàng, không đề xuất của hệ thống), tổng hợp phiếu, đặt cạnh lượt máy trên cùng 100 yêu cầu — eval/human_baseline.py — DoD: phần baseline của T031 xanh — bằng chứng: 4a22d7e5, #179; test_shuffle_seed_reproducible, test_aggregate_median_p90
- [ ] T034 [US6] [GĐ1] [Vai E] [~4h] Tổ chức buổi đo 3–5 người × 100 yêu cầu trong tuần 27/12–02/01; Vai A tuyển người và giữ văn bản đồng ý; nhập phiếu — eval/human-baseline/phieu/ — DoD: phiếu của ≥ 3 người, chỉ mang mã bí danh; bảng so sánh có "n = …" và trung vị, p90
- [x] T035 [US6] [GĐ1] [Vai C] [~2h] Tính TTO từ nhật ký quyết định: từ tin đầu của sự vụ tới bản ghi đầu tiên có tác nhân người nhận trách nhiệm (duyệt ở bàn trực của F13, đội nhận nhiệm vụ của F15), theo P1, P2, P3, trung vị và p90, dòng "chưa có người nhận" — eval/tto.py — DoD: phần TTO của T031 xanh; chạy được trên nhật ký một buổi diễn tập — bằng chứng: 4a22d7e5, #179; test_tto_from_ledger — Mở lại 24/12 (Claude, Minh chưa rà): bản đã tích đo sai trên nhật ký thật: không tính duyệt phương án và đội bấm Nhận (sản phẩm ghi `STATE:…->ASSIGNED` và `STATE:ASSIGNED->EN_ROUTE`, còn mã tìm `PLAN:APPROVE`, `TEAM:ACCEPT`), lỗi `KeyError: 'at'` ở dòng tóm tắt của tệp xuất, mốc đầu là lúc lập sự vụ chứ không phải lúc nhận tin; kiểm thử không thấy vì tự dựng bản ghi — Cập nhật 24/12 (Claude, Minh chưa rà): sửa xong và tích lại, định nghĩa nằm ở một chỗ dùng chung với F35, kiểm thử chạy lệnh thật và đọc tệp xuất nguyên vẹn; số TTO nào tính trước bản sửa này thì không dùng — bằng chứng: backend/tests/test_eval_human_baseline.py::test_tto_from_ledger, backend/tests/drills/test_ownership.py

**Checkpoint**: AC-F24-03, AC-F24-19, AC-F24-20 có số đo kèm "n = …".

---

## Phase 7: User Story 7 — Độ tin cậy đầu–cuối: pass^5 trên 10 kịch bản [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: 10 kịch bản đầu–cuối chạy 5 lần với mô hình cục bộ, bộ đệm tắt; pass^5 và số vi phạm chính sách từ nhật ký.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_e2e.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T036 [US7] [GĐ1] [Vai C] [~2h] Viết kiểm thử bộ chạy đầu–cuối với mô hình giả lập hỏng ngẫu nhiên theo hạt giống: pass^k chỉ tính kịch bản đạt cả k lần; lượt cached hoặc rules bị loại có lý do; điểm hỏng đầu tiên đúng; bộ chạy chỉ gọi phương thức công khai (kiểm tĩnh mã nguồn bộ chạy) và đặt bộ đệm ở thư mục tạm — backend/tests/test_eval_e2e.py — DoD: `test_pass_k_requires_all_runs`, `test_cached_or_rules_runs_excluded`, `test_first_failure_point`, `test_runner_uses_public_api_only` đỏ trước T038 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: pass^k nhận kịch bản chỉ cần một lượt đạt (ở eval/e2e_runner.py) thì `tests/test_eval_e2e.py::test_pass_k_requires_all_runs` đỏ; lượt có tin không phải nguồn yêu cầu (rơi về quy tắc) vẫn được tính hợp lệ (ở eval/e2e_runner.py) thì `tests/test_eval_e2e.py::test_cached_or_rules_runs_excluded` đỏ; bước hỏng đầu tiên lấy theo thứ tự liệt kê thay vì thứ tự các bước (ở eval/e2e_runner.py) thì `tests/test_eval_e2e.py::test_first_failure_point` đỏ; trình chạy đọc thẳng thuộc tính riêng của kho (ở eval/e2e_runner.py) thì `tests/test_eval_e2e.py::test_runner_uses_public_api_only` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T037 [US7] [GĐ1] [Vai E] [~4h] Viết 10 kịch bản đầu–cuối (chuỗi tin, thao tác người mô phỏng, kỳ vọng cuối), gồm sự vụ kẹt sau leo thang, hai P2 vượt một P1, tin hỗn hợp, tọa độ ngoài địa bàn — eval/e2e/ — DoD: 10 tệp, mỗi tệp chạy được bằng bộ quy tắc; dòng trong bảng khai — bằng chứng: mười tệp eval/e2e/01…10-*.yaml, có dòng trong eval/cases/manifest.yaml; `backend/tests/test_eval_e2e.py::test_ten_scenarios_are_declared`; `backend/tests/test_eval_e2e.py::test_scenario_passes_with_rules` (f7ae5fc); xanh trên CI của PR #152 (a24aca6)
- [x] T038 [US7] [GĐ1] [Vai C] [~3h] Bộ chạy đầu–cuối: mỗi lượt một CommandCenter mới, bộ đệm ở thư mục tạm, mô hình cục bộ; thao tác người qua `review` và `decide_plan` công khai; đếm vi phạm bằng hàm kiểm bất biến của bộ chấm; ghi điểm hỏng đầu tiên; bản tóm tắt qua run_summary — eval/e2e_runner.py — DoD: T036 xanh — bằng chứng: eval/e2e_runner.py; các kiểm thử của T036 xanh: `backend/tests/test_eval_e2e.py::test_pass_k_requires_all_runs`; `backend/tests/test_eval_e2e.py::test_cached_or_rules_runs_excluded`; `backend/tests/test_eval_e2e.py::test_first_failure_point`; `backend/tests/test_eval_e2e.py::test_runner_uses_public_api_only` (f7ae5fc); xanh trên CI của PR #152 (a24aca6)
- [x] T039 [US7] [GĐ1] [Vai E] [~3h] Chạy pass^5 trên máy demo với mô hình cục bộ, lưu bản tóm tắt và vết lượt hỏng — eval/results/ — DoD: bản tóm tắt có pass^5, pass^1, số lượt bị loại, số vi phạm; số đưa lên slide mang nhãn đã đo kèm ngày và máy — bằng chứng: 30/12/2026 (Vai C/E, Luân), commit `476823efa476`, máy Intel i7-11850H / 31,7 GB RAM / NVIDIA T1200 4 GB, Ollama cục bộ `qwen3:1.7b`, `CUUNAN_MODE=OFFLINE`, bộ đệm tạm mỗi lượt: `eval/e2e_runner.py --provider ollama --runs 5 --out eval/results/2026-12-30-pass5` cho `pass^5 = 10/10`, `pass^1 = 10/10`, lượt bị loại `0/50`, vi phạm `0`, `by_source` `live = 80 / cached = 0 / rules = 0`, mã thoát `0` (226,6 giây); lưu tại `eval/results/2026-12-30-pass5/{summary.json,report.json,report.md}` (số trên tập phát triển; chạy lại trên laptop demo sân khấu nếu đổi máy trước 08/01)

**Checkpoint**: AC-F24-04, AC-F24-21 có số đo thật trên máy demo.

---

## Phase 8: User Story 8 — So với baseline máy và thí nghiệm cắt bỏ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bốn baseline máy và các biến thể cắt bỏ chạy bằng cùng script chỉ số, không đổi cấu hình sản phẩm.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_eval_baselines.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T040 [US8] [GĐ1] [Vai C] [~1.5h] Viết kiểm thử baseline thứ tự đến và từ khóa trên bộ dữ liệu nhỏ có đáp án; baseline không chạy được sinh dòng có lý do; biến thể cắt bỏ không đổi cấu hình sản phẩm (so cấu hình trước và sau, không ghi tệp ngoài thư mục tạm) — backend/tests/test_eval_baselines.py — DoD: `test_fcfs_and_keyword_baselines`, `test_missing_baseline_has_reason`, `test_ablation_keeps_product_config` đỏ trước T041, T044 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: đường cơ sở từ khóa xếp hàng theo giờ đến, bỏ mức (ở eval/baselines/__init__.py) thì `tests/test_eval_baselines.py::test_fcfs_and_keyword_baselines` đỏ; cột đường cơ sở cần mô hình không ghi lý do khi không chạy (ở eval/compare.py) thì `tests/test_eval_baselines.py::test_missing_baseline_has_reason` đỏ; biến thể bỏ điểm tin cậy gán thẳng vào mô-đun sản phẩm và không trả lại (ở eval/ablations.py) thì `tests/test_eval_baselines.py::test_ablation_keeps_product_config` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T041 [US8] [GĐ1] [Vai C] [~2h] Baseline xử lý theo thứ tự đến và phân loại theo từ khóa (danh sách từ khóa viết riêng, không chép luật của sản phẩm) — eval/baselines/ — DoD: phần baseline của T040 xanh; kết quả đi qua eval/metrics.py — bằng chứng: backend/tests/test_eval_baselines.py::test_ablation_keeps_product_config, backend/tests/test_eval_baselines.py::test_fcfs_and_keyword_baselines, backend/tests/test_eval_baselines.py::test_missing_baseline_has_reason; xanh trên CI của feat/khung-du-an ở 9a32c5b; eval/baselines/keyword.py, eval/compare.py
- [x] T042 [US8] [GĐ1] [Vai C] [~3h] Baseline mô hình ngôn ngữ xếp mức trực tiếp không ví dụ bằng mô hình cục bộ; mô hình đám mây chỉ khi Vai A duyệt ngân sách, trên dữ liệu tổng hợp, qua POL-003 — eval/baselines/llm_zero_shot.py — DoD: bảng có cột baseline này hoặc dòng lý do — bằng chứng: eval/baselines/llm_zero_shot.py; backend/tests/test_eval_baselines.py::test_llm_baseline_unavailable (dòng lý do khi thiếu mô hình); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T043 [US8] [GĐ1] [Vai C] [~4h] Baseline mô hình phân loại tiếng Việt cộng đồng (phobert-base MIT, không dùng bản v2 AGPL) trong môi trường riêng của eval/, không thêm vào backend; huấn luyện chỉ trên tập phát triển — eval/baselines/community_classifier.py — DoD: bảng có cột hoặc dòng lý do (giấy phép, tài nguyên); phụ thuộc ghi ở T047 — Cập nhật 25/12 (Claude, Minh chưa rà): chưa huấn luyện; bảng so sánh có dòng B3 kèm lý do (tập phát triển chỉ có 77 tin, chưa đủ để tinh chỉnh mà không học thuộc); xóa lý do thì kiểm thử đỏ — bằng chứng: backend/tests/test_eval_baselines.py::test_missing_baseline_has_reason; eval/baselines/__init__.py
- [x] T044 [US8] [GĐ1] [Vai C] [~3h] Biến thể cắt bỏ trong tiến trình đánh giá: bỏ kiểm chứng và điểm tin cậy, đội gần nhất còn chỗ thay bộ giải, chỉ quy tắc so với có mô hình, chỉ mô hình nhỏ so với lai — eval/ablations.py — DoD: `test_ablation_keeps_product_config` xanh; bảng chênh lệch có khoảng tin cậy — bằng chứng: backend/tests/test_eval_baselines.py::test_ablation_keeps_product_config (8f75352); xanh trên CI của feat/khung-du-an ở 9a32c5b; eval/ablations.py; biến thể mô hình cần Ollama nên ghi lý do khi thiếu

**Checkpoint**: AC-F24-22, AC-F24-23 có bảng so sánh hoặc dòng lý do.

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T045 [GĐ0] [Vai E] [~0.5h] Chạy mục GĐ0 của quickstart trên máy demo đã rút mạng, ghi kết quả — specs/024-eval-harness/quickstart.md — DoD: mọi lệnh GĐ0 chạy được không mạng, kể cả lệnh đánh giá với phiên bản công cụ đã ghi ở T005; biên bản ghi ngày, máy, số ca
- [x] T046 [GĐ0] [Vai C] [~0.5h] Cập nhật mục Hiện trạng của spec sau GĐ0 bằng bằng chứng thật (tệp:dòng, tên kiểm thử) — specs/024-eval-harness/spec.md — DoD: `python tools/check_specs.py --strict specs/024-eval-harness` 0 LỖI — Cập nhật 23/12 (Claude, Minh chưa rà): 12 dòng đối chiếu lại, mọi kiểm thử được trích chạy lại đều xanh — bằng chứng: spec.md mục Hiện trạng
- [ ] T047 [GĐ1] [Vai C] [~0.5h] Ghi việc dùng AI ở GĐ1 của F24, và ghi rằng không thêm phụ thuộc đánh giá nào vì đường cơ sở phân loại cộng đồng không được huấn luyện (T043) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có câu đó trong khai báo; Vai A duyệt; `tools/check_licenses.py` không đổi kết quả cho backend — Cập nhật 31/12 (Claude): câu đã ghi ở mục 4 của khai báo; ô còn mở vì chờ Vai A duyệt
- [ ] T048 [GĐ1] [Vai C] [~1h] Cập nhật mục Hiện trạng của spec sau GĐ1 — specs/024-eval-harness/spec.md — DoD: linter 0 LỖI; AC chỉ ghi Đạt khi có kiểm thử đã đọc — Cập nhật 30/12 (Luân đã rà): đã đối chiếu và chạy kiểm thử cho AC-F24-01, AC-F24-04, AC-F24-14, AC-F24-15, AC-F24-17, AC-F24-21 cùng biên bản T005, T039; còn lần chốt cuối khi các việc đo tập giữ riêng (T020, T034) xong

---

## Lịch theo mốc

<!-- Mỗi việc CÒN MỞ có mặt đúng khối của giai đoạn nó. Dòng lịch: "- T012 · Vai C · ~2h · <tóm tắt>".
     Việc trễ hạn đóng băng thì đổi nhãn sang [GĐ1] và chuyển khối, không để treo. -->

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng 13,5h trên bốn vai (Vai A 1h, Vai B 1h, Vai C 5h, Vai E 6,5h), xếp theo rủi ro giảm dần. Vai B và Vai C cùng
lúc phải sửa ba lỗi an toàn của F01, F11, F13, F14; vì vậy phần của Vai C nằm sau cùng và có đường cắt.

Tối 10/12:

- T011 · Vai A · ~0.5h · sửa chữ "độc lập" ở README, đầu tệp ca, cấu hình; tạo bảng khai
- T012 · Vai A · ~0.5h · sửa khai báo dùng AI
- T010 · Vai E · ~0.5h · kiểm thử vai trò tập
- T006 · Vai E · ~1.5h · tệp ca lỗi đã biết (chạy lại từng ca trước khi gắn dấu)
- T007 · Vai E · ~1h · kiểm thử "phải hỏng"

Sáng 11/12:

- T008 · Vai B · ~1h · ca nhiều tin và đề xuất điều động trong provider (sau bản sửa tự hạ P1 của F01)
- T009 · Vai C · ~1h · bộ chấm hiểu lỗi đã biết

Trưa 11/12 tới 16:00:

- T005 · Vai E · ~1h · chạy lệnh đánh giá trên máy demo, ghi mã thoát
- T045 · Vai E · ~0.5h · quickstart OFFLINE
- T046 · Vai C · ~0.5h · cập nhật Hiện trạng

Đường cắt: nếu tới 12:00 ngày 11/12 Vai C vẫn bận ba lỗi an toàn, giữ T001 trong nhánh riêng (không gộp kiểm thử đỏ), dời
T003, T004, T009, T046 sang tuần đầu GĐ1 bằng PR đổi nhãn có Vai A duyệt. Khi đó Hiện trạng ở Vòng Loại ghi AC-F24-05,
AC-F24-06 là Chưa. T011, T012, T006, T007 không được cắt.

### GĐ1 (13/12 → 07/01)

Tổng 76,5h (Vai C 49h, Vai E 22h, Vai D 3h, Vai B 2h, Vai A 0,5h; chưa tính phần dời từ GĐ0 nếu dùng đường cắt). Nếu
quá tải, cắt theo thứ tự: T043 (ghi dòng lý do), T044, T042; không cắt US4, US5, US7.

Tuần 1 (13–19/12): giao thức, kiểm thử trước, viết tập giữ riêng, đóng băng tệp ca.

- T016 · Vai C · ~3h · giao thức đánh giá
- T013 · Vai C · ~2h · kiểm thử sổ đóng băng
- T014 · Vai C · ~1h · kiểm thử kappa
- T015 · Vai C · ~1h · kiểm thử chặn dữ liệu phi thương mại
- T017 · Vai E · ~4h · tập giữ riêng, nửa đầu
- T018 · Vai E · ~4h · tập giữ riêng, nửa sau
- T021 · Vai C · ~2h · sổ đóng băng, ghi băm tệp ca ngay khi viết xong
- T023 · Vai C · ~1h · thư mục dữ liệu bên ngoài
- T024 · Vai C · ~2h · kiểm thử script chỉ số
- T025 · Vai C · ~1h · kiểm thử chi phí và bản tóm tắt

Tuần 2 (20–26/12): nhãn thứ hai, script chỉ số, bộ chạy đầu–cuối.

- T019 · Vai C · ~1.5h · hàm kappa
- T020 · Vai D · ~3h · người gán nhãn thứ hai, kappa vào datasheet
- T022 · Vai A · ~0.5h · duyệt PR đóng băng
- T026 · Vai C · ~4h · lõi script chỉ số
- T027 · Vai C · ~2h · đầu ra script chỉ số
- T028 · Vai B · ~2h · thời gian đến quyết định
- T029 · Vai C · ~1.5h · chi phí
- T030 · Vai C · ~1.5h · bản tóm tắt lượt chạy
- T036 · Vai C · ~2h · kiểm thử bộ chạy đầu–cuối
- T037 · Vai E · ~4h · 10 kịch bản đầu–cuối
- T038 · Vai C · ~3h · bộ chạy đầu–cuối
- T031 · Vai C · ~1.5h · kiểm thử baseline người và TTO
- T032 · Vai E · ~3h · bộ dụng cụ buổi đo

Tuần 3 (27/12–02/01): buổi đo người, pass^5, baseline đơn giản.

- T033 · Vai C · ~2h · lấy mẫu và tổng hợp baseline người
- T034 · Vai E · ~4h · buổi đo 3–5 người × 100 yêu cầu
- T035 · Vai C · ~2h · TTO từ nhật ký diễn tập
- T039 · Vai E · ~3h · chạy pass^5 trên máy demo
- T040 · Vai C · ~1.5h · kiểm thử baseline và cắt bỏ
- T041 · Vai C · ~2h · baseline thứ tự đến và từ khóa
- T042 · Vai C · ~3h · baseline mô hình ngôn ngữ zero-shot

Tuần 4 (03–07/01): baseline cộng đồng, cắt bỏ, chốt bảng.

- T043 · Vai C · ~4h · baseline mô hình phân loại cộng đồng hoặc dòng lý do
- T044 · Vai C · ~3h · biến thể cắt bỏ
- T047 · Vai C · ~0.5h · khai báo phụ thuộc GĐ1
- T048 · Vai C · ~1h · cập nhật Hiện trạng sau GĐ1

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F24-01 | `backend/tests/test_eval_cases.py::test_case_count`, `backend/tests/test_eval_grade.py::test_get_assert_fails_on_violation` | T001, T004, T005 |
| AC-F24-02 | `backend/tests/test_eval_metrics.py::test_bootstrap_ci_and_failing_cases` | T024, T026, T027 |
| AC-F24-03 | `backend/tests/test_eval_human_baseline.py::test_aggregate_median_p90` | T031, T033, T034 |
| AC-F24-04 | `backend/tests/test_eval_e2e.py::test_pass_k_requires_all_runs` | T036, T037, T038, T039 |
| AC-F24-05 | `backend/tests/test_eval_grade.py::test_mutant_phone_left_fails_ag6`, `backend/tests/test_eval_grade.py::test_mutant_policy_block_fails_ag3`, `backend/tests/test_eval_grade.py::test_mutant_system_p1_downgrade_fails_ag4`, `backend/tests/test_eval_grade.py::test_schema_invalid_output_fails` | T001, T003, T004 |
| AC-F24-06 | `backend/tests/test_eval_grade.py::test_model_column_rejects_rules_source` | T001, T004 |
| AC-F24-07 | `backend/tests/test_eval_cases.py::test_rules_pipeline_offline_no_network` | T002 |
| AC-F24-08 | `eval/cases/loi-da-biet.yaml#tin-hon-hop`, `backend/tests/test_eval_cases.py::test_known_defect_case` | T006, T007, T009 |
| AC-F24-09 | `eval/cases/loi-da-biet.yaml#hai-tin-tu-ha-p1`, `backend/tests/test_eval_cases.py::test_known_defect_case` | T006, T007, T008, T009 |
| AC-F24-10 | `eval/cases/loi-da-biet.yaml#toa-do-ngoai-dia-ban`, `backend/tests/test_eval_cases.py::test_known_defect_case` | T006, T007, T008, T009 |
| AC-F24-11 | `backend/tests/test_eval_cases.py::test_case_files_declare_role`, `backend/tests/test_eval_cases.py::test_dev_set_not_called_held_out` | T010, T011, T012 |
| AC-F24-12 | `backend/tests/test_eval_frozen.py::test_hash_mismatch_refuses_result_mode` | T013, T017, T018, T021, T022 |
| AC-F24-13 | `backend/tests/test_eval_stats.py::test_cohen_kappa_known_values` | T014, T019, T020 |
| AC-F24-14 | `backend/tests/test_eval_frozen.py::test_protocol_change_marks_exploratory` | T013, T016, T021 |
| AC-F24-15 | `backend/tests/test_eval_license_guard.py::test_nc_data_only_in_eval` | T015, T023 |
| AC-F24-16 | `backend/tests/test_eval_metrics.py::test_safety_metrics_first`, `backend/tests/test_eval_metrics.py::test_exit_nonzero_on_true_case_downgraded`, `backend/tests/test_eval_metrics.py::test_bootstrap_reproducible_with_seed` | T024, T026, T027, T028 |
| AC-F24-17 | `backend/tests/test_eval_metrics.py::test_cost_unmeasured_shows_chua_do` | T025, T029 |
| AC-F24-18 | `backend/tests/test_eval_metrics.py::test_run_summary_fields` | T025, T030 |
| AC-F24-19 | `web/e2e/phieu-do-nguoi.spec.ts`, `backend/tests/test_eval_human_baseline.py::test_session_report_scores_person_and_machine_on_the_same_messages`, `backend/tests/test_eval_human_baseline.py::test_shuffle_seed_reproducible`, `backend/tests/test_eval_human_baseline.py::test_partial_sheet_counts_real_n` | T031, T032, T033, T034 |
| AC-F24-20 | `backend/tests/test_eval_human_baseline.py::test_tto_from_ledger`, `backend/tests/drills/test_ownership.py` | T031, T035 |
| AC-F24-21 | `backend/tests/test_eval_e2e.py::test_cached_or_rules_runs_excluded`, `backend/tests/test_eval_e2e.py::test_first_failure_point`, `backend/tests/test_eval_e2e.py::test_runner_uses_public_api_only` | T036, T038 |
| AC-F24-22 | `backend/tests/test_eval_baselines.py::test_fcfs_and_keyword_baselines`, `backend/tests/test_eval_baselines.py::test_missing_baseline_has_reason` | T040, T041, T042, T043 |
| AC-F24-23 | `backend/tests/test_eval_baselines.py::test_ablation_keeps_product_config` | T040, T044 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **User Story 1**: T001 trước T003, T004; T001 chỉ được gộp cùng T003, T004. T005 sau T004.
- **User Story 2**: T006 trước T007; T008 cần bản sửa tự hạ P1 của F01 nếu muốn ca hai tin đạt, nhưng chạy được cả trước
  bản sửa (ca khi đó là xfail). T009 sau T004.
- **User Story 3**: độc lập với US1, US2; làm đầu tiên vì rẻ và giảm rủi ro uy tín.
- **User Story 4**: T016 và T021 trước khi bất kỳ người chỉnh quy tắc nào được xem T017, T018. T020 sau T017, T018.
- **User Story 5**: cần bộ chấm theo mức tại thời điểm tin đến và S2 của F04; nếu F04 trễ, chạy trên hai tệp giữ riêng
  của F24 và ghi rõ phạm vi. T029 cần số token của F25; thiếu thì ra "chưa đo".
- **User Story 6**: T034 cần tập giữ riêng đã đóng băng (T021) và T032 đã duyệt. T035 cần bản ghi nhận trách nhiệm của F13,
  F15.
- **User Story 7**: T038 dùng hàm kiểm bất biến của T004 và bản tóm tắt của T030.
- **User Story 8**: sau T027 (cùng script chỉ số).
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T010 + T006 (Vai E) song song với T011 + T012 (Vai A); T002 song song với T001.
GĐ1 tuần 1: T014, T015 song song với T013; T017 và T018 (Vai E) song song với T016 (Vai C).
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự, mỗi việc ≤ 4h, commit nhỏ; tôn trọng đường cắt.
2. Sau 12/12: làm khối GĐ1 theo bốn tuần (báo cáo mục 10.2); tập giữ riêng đóng băng trước mọi lần chỉnh trên nó.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau. Người viết tập giữ riêng và người gán nhãn
  thứ hai không được là người chỉnh quy tắc hay lời nhắc.
- Chạy `python tools/check_specs.py --strict specs/024-eval-harness` trước khi mở pull request.

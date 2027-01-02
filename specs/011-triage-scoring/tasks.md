---
description: "Danh sách việc của F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối"
---

# Tasks: F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối

**Đầu vào (Input)**: `specs/011-triage-scoring/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải
đỏ trên mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và
giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt".
Việc đã có trong mã ở commit f79e2cc đánh `[x]` kèm bằng chứng là kiểm thử đã đọc.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chụp số đo trước khi đổi nhánh quyết định, để biết θ1 làm đổi gì. Dùng lại fixture `center`, `clock`,
`operator`, `commander` ở `backend/tests/conftest.py` và hàm `_inc` ở `backend/tests/test_triage.py`. Mọi tin trong kiểm
thử là tin tổng hợp; số liên lạc chỉ dạng 0900000xxx.

- [x] T001 [GĐ0] [Vai E] [~0.5h] Đo S1 và bộ ca tiếp nhận trên commit hiện hành trước khi bật θ1: p1_recall, incident_p1_recall, urgency_accuracy, abstained_rate — specs/011-triage-scoring/research.md — bằng chứng: dòng "Trước θ1" của bảng R-07 ghi commit 4c28710 và đủ bốn số (1,0; 1,0; 0,519; 0,143; bộ ca tiếp nhận 72 qua), đo bằng `cuunan-replay --json`, chỉ quy tắc, OFFLINE; nguồn mô tả PR #56, đo trên nhánh #56, chưa gộp

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: không có việc nền riêng. Hợp đồng `TriageDecision`, validator sàn P1 và hàm chuyển trung tâm thuộc F01
và đã có ở commit f79e2cc. Hàm giữ sàn P1 khi xếp lại do F01 làm, cổng POL-001 cho lần giữ sàn do F18 nối; F11 không
làm lại, chỉ kiểm lại ở T009.

**Điểm dừng**: các story dưới đây làm được ngay; riêng T015, T016 sửa cùng hàm `_retriage` với F01 và F18 nên gộp sau
phần của hai spec đó (xem "Phụ thuộc và thứ tự thực hiện").

---

## Phase 3: User Story 1 — Sàn P1 có lý do và công bằng giữa các cách viết [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: ca có dấu hiệu nguy hiểm tính mạng luôn P1 với đủ sáu tiêu chí và lý do; tin không dấu cho cùng U và
mức; C thấp không làm rơi P1; lần xếp lại không hạ P1.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_triage.py tests/test_center_flow.py -k "p1 or diacritics or credibility"`

### Kiểm thử (viết trước)

- [x] T002 [US1] [GĐ0] [Vai C] [~1h] Kiểm sàn P1 từ luật tính mạng và P1 giữ khi độ tin cậy C và độ tin cậy trích xuất đều thấp — backend/tests/test_triage.py — bằng chứng: backend/tests/test_triage.py::test_life_rules_set_p1_floor, backend/tests/test_triage.py::test_p1_floor_holds_even_with_low_confidence_and_credibility
- [x] T003 [US1] [GĐ0] [Vai B] [~0.5h] Kiểm ca tính mạng thiếu vị trí vẫn P1, vào NEED_INFO, nhận mẫu xác nhận rồi mẫu hỏi vị trí — backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1
- [x] T004 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm toàn luồng ở OFFLINE với tin tổng hợp "Nước lên tới mái rồi, trời tối không thấy đường, cả nhà 4 người trên nóc nhà ở thôn Phú Thứ, xã Hòa Đồng, có cháu bé 3 tháng tuổi": category P1, rule_hits có mã bắt đầu R_TINH_MANG_, criteria có đúng sáu khóa L, V, W, R, N, I và mỗi giá trị trong khoảng 0 đến 1 (khóa hành vi) — backend/tests/test_triage.py — DoD: test_newborn_roof_night_is_p1_with_six_criteria xanh — bằng chứng: backend/tests/test_triage.py::test_newborn_roof_night_is_p1_with_six_criteria (cb5ff43); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T005 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm công bằng: bốn cặp tin có dấu và không dấu (ca 01, 02, 03 của eval/cases/tiep-nhan.yaml và một tin nước đang lên có trẻ em), cùng đồng hồ kịch bản, cho cùng U, cùng category, cùng rule_hits; cặp nào lệch do trích xuất thì ghi lỗi cho F06, F07 và đánh dấu xfail có lý do, không bù trong F11 — backend/tests/test_triage.py — DoD: test_diacritics_do_not_change_urgency_or_category xanh, hoặc xfail có lý do trỏ tới lỗi trích xuất — bằng chứng: backend/tests/test_triage.py::test_diacritics_do_not_change_urgency_or_category (f199c78); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T006 [P] [US1] [GĐ0] [Vai C] [~0.5h] Kiểm P1 có C bằng 0,05: category P1, abstained false, lý do có cụm "xác minh song song" (đỏ) — backend/tests/test_triage.py — DoD: test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification đỏ trước T008 — bằng chứng: backend/tests/test_triage.py::test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification; kiểm thử vào cùng commit 3a33090 với mã; chạy lại trên mã của commit cha (3a33090^): đỏ; xanh trên `1914888`; PR #27, đã gộp `ece166c`

### Cài đặt

- [x] T007 [US1] [GĐ0] [Vai C] [~3h] Bảy luật tính mạng, sáu tiêu chí, công thức U, tính khả thi A tách khỏi U, lý do theo mẫu, thứ tự hàng đợi không dùng A — backend/src/cuunan/triage/scoring.py — bằng chứng: backend/tests/test_triage.py::test_weights_sum_to_one, backend/tests/test_triage.py::test_life_rules_have_unique_codes_with_prefix, backend/tests/test_triage.py::test_rationale_cites_formula_and_location_level, backend/tests/test_triage.py::test_waiting_time_raises_urgency
- [x] T008 [US1] [GĐ0] [Vai C] [~0.5h] Thêm hằng LOW_CREDIBILITY bằng 0,25 dùng chung cho nhánh từ chối và câu "Độ tin cậy thấp: giữ P1, xác minh song song (gọi lại, hỏi tổ trưởng)" khi P1 có C dưới ngưỡng; lý do vẫn tối đa 800 ký tự — backend/src/cuunan/triage/scoring.py — DoD: T006 xanh; test_triage.py và test_eval_cases.py vẫn xanh — bằng chứng: `LOW_CREDIBILITY = 0.25` ở backend/src/cuunan/triage/scoring.py; T006 xanh, lý do ≤ 800 ký tự; test_triage.py, test_eval_cases.py xanh trên `1914888`; commit 3a33090; PR #27, đã gộp `ece166c`
- [x] T009 [US1] [GĐ0] [Vai C] [~0.5h] Kiểm lại bản sửa giữ sàn P1 khi xếp lại của F01 và F18 sau khi gộp: chạy hai kiểm thử của hai spec đó, rà câu lý do tiếng Việt "hệ thống đề xuất hạ mức, chờ người quyết", cập nhật dòng AC-F11-06 ở mục Hiện trạng — specs/011-triage-scoring/spec.md — DoD: backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1 và backend/tests/test_center_flow.py::test_system_retriage_cannot_downgrade_p1 xanh; lúc 12:00 11/12 nếu phần của F01 (T022, T023 của specs/001-domain-state-machine) chưa gộp thì báo Vai A ngay để giao lại người làm theo đúng thiết kế ở specs/001-domain-state-machine/research.md mục R-05, vì lỗi này phải sửa trước giờ đóng băng; chỉ khi Vai A chấp nhận để lỗi lại thì dòng AC-F11-06 ghi "Chưa" kèm lý do và kịch bản demo tránh luồng xếp lại P1 — bằng chứng: backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1 và ::test_system_retriage_cannot_downgrade_p1 xanh trên `1914888`, lý do dùng `P1_HOLD_VI` (“hệ thống đề xuất hạ mức, chờ người quyết”); phần F01 T022, T023 gộp ở PR #46 (`756a361`) trước đóng băng; dòng AC-F11-06 ở ma trận đã ghi hiện trạng, đổi Đạt khi nhánh spec cập nhật lên `feat/khung-du-an`

**Điểm dừng**: User Story 1 chạy độc lập; các ca P1 của demo có lý do đủ sáu tiêu chí.

---

## Phase 4: User Story 2 — Ngưỡng từ chối: ca khẩn không có luật tính mạng chờ người [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: U ≥ θ1 không có luật tính mạng thì chờ người với gợi ý "xem xét P1"; θ1, θ2 là cấu hình, có trong nhật
ký và `/api/meta`; tin chia sẻ lại vẫn chờ người và không bị tự bác bỏ.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_triage.py tests/test_api.py tests/test_center_flow.py -k "theta or urgency or meta or reshare or review"`

### Kiểm thử (viết trước)

- [x] T010 [US2] [GĐ0] [Vai C] [~1h] Kiểm tin chia sẻ lại có dấu hiệu tính mạng vào hàng chờ, người duyệt quyết, hệ thống không bác bỏ được — backend/tests/test_triage.py, backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_triage.py::test_reshare_with_life_signal_goes_to_human_not_p1, backend/tests/test_center_flow.py::test_review_flow_human_decides, backend/tests/test_center_flow.py::test_review_reject_requires_human, backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case
- [x] T011 [P] [US2] [GĐ0] [Vai E] [~1h] Kiểm nhánh θ1: sự vụ dựng sẵn nước đang lên, 12 người, có trẻ em, C bằng 0,6, độ tin cậy trích xuất 0,8 cho U khoảng 65,5 thì CHO_NGUOI_DUYET, abstained, rule_hits có R_U_VUOT_NGUONG, lý do có "xem xét P1"; U đúng bằng θ1 cũng chờ người; nước đang lên không nhóm dễ tổn thương vẫn P2; ca toàn luồng với tin "nuoc dang len nhanh, nha 12 nguoi co 4 dua nho o thon My Xuan xa Hoa Thinh huyen Tay Hoa" vào REVIEW và có trong hàng chờ duyệt; sự vụ P2 đã ở PROPOSED nhận thêm tin làm U ≥ θ1 thì giữ trạng thái và không bị rút đội (đỏ) — backend/tests/test_triage.py, backend/tests/test_center_flow.py — DoD: test_high_urgency_without_life_rule_abstains và test_high_urgency_message_goes_to_review đỏ trước T015 — bằng chứng: gộp ở #56; backend/tests/test_triage.py::test_high_urgency_without_life_rule_abstains, backend/tests/test_center_flow.py::test_high_urgency_message_goes_to_review
- [x] T012 [P] [US2] [GĐ0] [Vai E] [~0.5h] Kiểm biên θ2 và ghi ngưỡng: sự vụ dựng sẵn có U ngay trên và ngay dưới θ2 cho P2 và P3; tin không dấu "nuoc len 4 tac, nha 3 nguoi o thon My Xuan xa Hoa Thinh huyen Tay Hoa" qua bộ điều phối cho U khoảng 48,5 nên P2 (U ≥ θ2), và cùng tin với θ2 đặt bằng 50 cho P3, bản ghi TRIAGE cuối có theta1, theta2 đúng cấu hình và model_version mcda-v3 (đỏ) — backend/tests/test_triage.py — DoD: test_theta2_boundary_and_thresholds_logged đỏ trước T015, T016 — bằng chứng: gộp ở #56; backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged
- [x] T013 [P] [US2] [GĐ0] [Vai E] [~0.5h] Kiểm /api/meta trả triage_thresholds gồm theta1, theta2, abstain_below_extraction_confidence và trả triage_model_version (đỏ) — backend/tests/test_api.py — DoD: test_meta_exposes_triage_thresholds đỏ trước T016 — bằng chứng: gộp ở #56; backend/tests/test_api.py::test_meta_exposes_triage_thresholds

### Cài đặt

- [x] T014 [US2] [GĐ0] [Vai C] [~1h] Các nhánh từ chối đang có: tin chia sẻ lại có dấu hiệu tính mạng, mâu thuẫn, độ tin cậy trích xuất thấp, C dưới 0,25; chuyển REVIEW và mở hàng chờ duyệt — backend/src/cuunan/triage/scoring.py, backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_triage.py::test_abstains_when_uncertain_without_life_signal, backend/tests/test_triage.py::test_reshare_with_life_signal_goes_to_human_not_p1, backend/tests/test_center_flow.py::test_review_flow_human_decides
- [x] T015 [US2] [GĐ0] [Vai C] [~1.5h] Thêm triage_theta1 bằng 65 và triage_theta2 bằng 40 vào cấu hình, kiểm 0 ≤ θ2 < θ1 ≤ 100 với thông báo tiếng Việt, ghi hai biến vào env.example; triage() nhận theta1, theta2, thay P2_MIN_U bằng theta2, thêm nhánh U ≥ θ1 sau nhánh tin đã an toàn và nhánh bất định, trước nhánh nhu yếu phẩm, mã R_U_VUOT_NGUONG, lý do "U cao nhưng không có luật tính mạng: xem xét P1"; đổi TRIAGE_MODEL_VERSION sang mcda-v3; _retriage truyền θ từ cấu hình — backend/src/cuunan/config.py, backend/src/cuunan/triage/scoring.py, backend/src/cuunan/service/center.py, backend/env.example — DoD: T011 và phần phân mức của T012 xanh; test_triage.py, test_center_flow.py, test_eval_cases.py, test_replay.py vẫn xanh; pyright 0 lỗi — bằng chứng: backend/tests/test_center_flow.py::test_high_urgency_message_goes_to_review, backend/tests/test_triage.py::test_high_urgency_without_life_rule_abstains, backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T016 [US2] [GĐ0] [Vai C] [~0.5h] Ghi theta1, theta2 vào dữ liệu kèm bản ghi TRIAGE; /api/meta thêm triage_thresholds và triage_model_version đọc từ cấu hình đang chạy — backend/src/cuunan/service/center.py, backend/src/cuunan/api/main.py — DoD: T012, T013 xanh; test_ledger.py và test_api.py vẫn xanh — bằng chứng: backend/tests/test_api.py::test_meta_exposes_triage_thresholds, backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T017 [US2] [GĐ0] [Vai E] [~1h] Đo lại S1 và bộ ca tiếp nhận sau T015 và ghi bảng R-07; recall P1 phải không đổi; nếu abstained_rate tăng hơn 0,10 thì báo Vai A trước khi gộp, kèm θ1 thay thế đề xuất — specs/011-triage-scoring/research.md — DoD: dòng "Sau θ1" có commit và đủ bốn số; test_s1_scenario_safety_bar xanh — bằng chứng: backend/tests/test_replay.py::test_s1_scenario_safety_bar (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b; bảng ở specs/011-triage-scoring/research.md dòng 118, đo ở 7a50496; đo lại bằng bộ luật mới là việc của F24

**Điểm dừng**: User Story 1 và 2 cùng chạy; đủ lát cắt GĐ0 của F11 cho demo Vòng Loại.

---

## Phase 5: User Story 3 — Lý do do mô hình viết phải trích bằng chứng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: lý do do mô hình viết chỉ là lời giải thích, luôn trích mã bằng chứng thật, sai thì thay bằng mẫu, không
bao giờ đổi mức; OFFLINE và DEGRADED không gọi mô hình.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_triage_rationale.py`

### Kiểm thử (viết trước)

- [x] T018 [P] [US3] [GĐ1] [Vai E] [~1.5h] Kiểm cổng lý do: đề xuất không trích mã, trích mã ngoài sự vụ, quá 800 ký tự, có dáng số 0900000123 đều bị thay bằng lý do theo mẫu nguồn rules và có bản ghi RATIONALE_FALLBACK; hai lý do hợp lệ khác nhau cho cùng category, U, rule_hits, abstained (đỏ) — backend/tests/test_triage_rationale.py (mới) — DoD: test_invalid_evidence_ids_fall_back_to_template, test_rationale_text_never_changes_category đỏ trước T021 — bằng chứng: đỏ trước ở 23550025, #186; backend/tests/test_triage_rationale.py
- [x] T019 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm ở OFFLINE và DEGRADED: nhà cung cấp mô hình giả đếm 0 lời gọi, lý do nguồn rules, mức và U giống hệt khi ONLINE với cùng dữ liệu (đỏ) — backend/tests/test_triage_rationale.py — DoD: test_offline_uses_template_rationale_with_rules_label đỏ trước T022 — bằng chứng: đỏ trước ở 23550025, #186; test_offline_uses_template_rationale_with_rules_label
- [x] T020 [P] [US3] [GĐ1] [Vai C] [~1h] Ca promptfoo cho bước viết lý do: ít nhất 5 ca tổng hợp (P1, chờ người, P2, P3, tin không dấu), chấm trích mã bằng chứng hợp lệ, không dáng số điện thoại, không đổi mức — eval/cases/ly-do.yaml (mới), eval/promptfooconfig.yaml — DoD: lệnh promptfoo ở quickstart.md bước 4 chạy được với nhà cung cấp cục bộ; kết quả có nhãn live hoặc cached — bằng chứng: 30/12/2026 (Vai C, Luân), commit 476823ef, máy Intel i7-11850H / 31,7 GB RAM / NVIDIA T1200 4 GB, Ollama cục bộ `qwen3:1.7b` (bộ đệm tạm): `npx promptfoo@0.126.0 eval -c eval/rationale.yaml -j 1 --no-cache` đạt 10/10 (5 quy tắc + 5 Ollama), mã thoát 0, 31 giây (2,0–5,8 giây/ca, không quá hạn 5 giây); ca 01 ra nhãn `live` bằng `qwen3:1.7b` (trích mã bằng chứng hợp lệ `ev-9f37899193`, không đổi P1 / U = 79,1), 4 ca còn lại chạy 2,0–2,6 giây và được cổng `gate_rationale` rơi về mẫu `rules` an toàn; `backend/tests/test_triage_rationale.py::test_rationale_eval_runs_the_model_path` xanh; biên bản ở `eval/README.md` và `quickstart.md`

### Cài đặt

- [x] T021 [US3] [GĐ1] [Vai C] [~2h] Cổng lý do thuần: hợp đồng TriageRationale có validator mã bằng chứng, độ dài, dáng số điện thoại; gate_rationale trả lý do theo mẫu khi sai và không bao giờ đổi quyết định; ghi RATIONALE_FALLBACK không chứa văn bản mô hình — backend/src/cuunan/triage/rationale.py (mới), backend/src/cuunan/service/center.py — DoD: T018 xanh; test_triage.py vẫn xanh — bằng chứng: a340f51f, #186; T018 xanh
- [x] T022 [US3] [GĐ1] [Vai C] [~3h] Bước viết lý do bằng mô hình chỉ ở ONLINE: đầu vào chỉ có trường đã trích, mã luật, sáu tiêu chí, mã và loại bằng chứng; gọi đám mây qua POL-003; chạy ngoài khóa kho sau khi quyết định đã ghi; bộ đệm theo băm đầu vào; quá 5 giây dùng mẫu; DEGRADED tắt bước này trước tiên; incident_view thêm rationale_source — backend/src/cuunan/triage/rationale.py, backend/src/cuunan/service/center.py, backend/src/cuunan/service/views.py — DoD: T019 xanh; T020 chạy được; backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline vẫn xanh — bằng chứng: a340f51f, #186; T019 xanh
- [x] T023 [US3] [GĐ1] [Vai D] [~1h] Nhãn nguồn cạnh lý do trên bảng chi tiết sự vụ (theo quy tắc, trực tiếp, lưu sẵn) bằng tiếng Việt — web/src/components/console/incident-detail.tsx — DoD: pnpm gen:api sinh lại kiểu; pnpm lint và pnpm typecheck sạch — bằng chứng: `web/e2e/detail-marks.spec.ts` ca "AC-F11-11: nhan nguon canh loi ly do" cho ba nguồn (máy chủ thật, 02/01/2027)

**Điểm dừng**: lý do có nhãn nguồn; mức không phụ thuộc lý do.

---

## Phase 6: User Story 4 — Từ chối có hiệu chuẩn trên tập giữ riêng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: ngưỡng chuyển cho người có hiệu chuẩn, báo cáo kèm tỷ lệ chuyển cho người; sàn P1 luôn đứng trước.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_triage_conformal.py`

### Kiểm thử (viết trước)

- [x] T024 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm tập dự đoán: ngưỡng giả lập cho tập hai mức thì CHO_NGUOI_DUYET với mã R_CONFORMAL_NHIEU_MUC; sự vụ có luật tính mạng vẫn P1 bất kể tập dự đoán; thiếu tệp ngưỡng thì giữ θ1, θ2 (đỏ) — backend/tests/test_triage_conformal.py (mới) — DoD: test_multi_label_prediction_set_abstains, test_life_rule_precedes_conformal đỏ trước T027, T028 — bằng chứng: đỏ trước ở 0b6d7153, #183; backend/tests/test_triage_conformal.py
- [x] T025 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm hiệu chuẩn: tách theo sự vụ, hai phần không chung sự vụ, báo cáo có tỷ lệ chuyển cho người, cỡ mẫu và khoảng tin cậy (đỏ) — backend/tests/test_triage_conformal.py — DoD: test_calibration_split_is_disjoint_and_reports_handoff_rate đỏ trước T027 — bằng chứng: đỏ trước ở 0b6d7153, #183; test_calibration_split_is_disjoint_and_reports_handoff_rate

### Cài đặt

- [x] T026 [US4] [GĐ1] [Vai C] [~1h] Viết giao thức hiệu chuẩn trước khi chạy: cách tách S2, mức sai cho phép, cấm chỉnh luật trên phần kiểm thử, cách báo cáo; Vai A duyệt — specs/011-triage-scoring/research.md — DoD: mục R-09 có giao thức kèm ngày và người duyệt — Vai A quyết 31/12/2026: hiệu chuẩn trên S3 chỉ để báo cáo, không bật trong hệ thống; giao thức R-09 sửa theo — bằng chứng: specs/011-triage-scoring/research.md R-09
- [x] T027 [US4] [GĐ1] [Vai C] [~3h] Hiệu chuẩn tách dấu trên S3 bằng thư viện chuẩn, xuất ConformalThresholds có phiên bản — backend/src/cuunan/triage/conformal.py, eval/conformal_report.py, eval/results/ — DoD: T025 xanh; không thêm phụ thuộc; tệp ngưỡng không nằm ở `data/reference/` vì không bật ở Chung kết (Vai A quyết 31/12/2026) — Cập nhật 31/12 (Claude, Minh chưa rà): chỉ 10 sự vụ để hiệu chuẩn, cần ít nhất 19 cho mức sai 5%, nên ngưỡng chỉ để báo cáo; số ở research R-09 — bằng chứng: eval/results/2027-01-02-conformal-s3.json; backend/tests/test_triage_conformal.py::test_the_report_uses_only_incidents_whose_level_comes_from_the_score, ::test_the_report_refuses
- [x] T028 [US4] [GĐ1] [Vai C] [~1.5h] Nối tập dự đoán vào triage() sau nhánh θ1, chỉ cho sự vụ không có luật tính mạng; /api/meta thêm conformal_version — backend/src/cuunan/triage/scoring.py, backend/src/cuunan/api/main.py — DoD: T024 xanh; test_triage.py và test_replay.py vẫn xanh — bằng chứng: 5bdd0204 (#183) chỉ thêm tham số vào triage(); 23/12 nối vào lõi điều phối và /api/meta: test_center_uses_calibrated_thresholds_when_the_file_exists, test_unusable_thresholds_keep_theta. Chưa có tệp ngưỡng nên hành vi hiện tại không đổi
- [x] T029 [US4] [GĐ1] [Vai E] [~2h] Áp ngưỡng của T027 lên đầu ra của lần đo duy nhất trên tập giữ riêng, ghi tỷ lệ sai trong phần tự chấp nhận và tỷ lệ chuyển cho người kèm cỡ mẫu; chỉ đổi nhãn [Mục tiêu] của SC-006 khi đã có số đo — specs/011-triage-scoring/research.md — DoD: bảng số đo có ngày, commit, cỡ mẫu — Hiện trạng 31/12: chờ lần đo duy nhất (`eval/measure_once.py`) — bằng chứng: specs/011-triage-scoring/research.md R-09 (commit a3017d8c, 193 sự vụ), eval/results/2027-01-02-conformal-giu-rieng.json

**Điểm dừng**: có ngưỡng hiệu chuẩn có phiên bản và báo cáo trung thực.

---

## Phase 7: User Story 5 — Phân tích độ nhạy trọng số [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: biết mức đổi bao nhiêu khi trọng số đổi; chứng minh sàn P1 không phụ thuộc trọng số.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_triage_sensitivity.py`

### Kiểm thử (viết trước)

- [x] T030 [US5] [GĐ1] [Vai E] [~1h] Kiểm đổi từng trọng số ±10% và ±20% rồi chuẩn hóa: tổng bằng 1, không sự vụ P1 nào mất P1, bảng có đủ các hướng đổi (đỏ) — backend/tests/test_triage_sensitivity.py (mới) — DoD: test_weight_perturbation_never_loses_p1 đỏ trước T031 — bằng chứng: đỏ trước ở 337f4920, #182; backend/tests/test_triage_sensitivity.py

### Cài đặt

- [x] T031 [US5] [GĐ1] [Vai C] [~3h] Công cụ độ nhạy trọng số chạy trên S1 (phát triển) và S3 (hiệu chuẩn), thêm phương án có yếu tố ban đêm trong tiêu chí tính mạng, xuất bảng — backend/src/cuunan/triage/sensitivity.py, eval/weight_sensitivity.py — DoD: T030 xanh; bảng kết quả ghi vào research.md mục R-10 — Cập nhật 31/12 (Claude, Minh chưa rà): S2 là tập giữ riêng nên đổi sang S3; đo trên `rules-2026.12.31.3`, không cấu hình nào mất P1; S3 đổi mức nhiều nhất 1 trong 107 sự vụ, S1 nhiều nhất 3 trong 59 — bằng chứng: backend/tests/test_triage_sensitivity.py::test_the_command_refuses_a_held_out_scenario; research.md R-10
- [x] T032 [US5] [GĐ1] [Vai E] [~1h] Chạy lại thanh an toàn S1 và công cụ độ nhạy sau khi F10 thay lớp ngập tổng hợp bằng lớp thật; ghi số luật tính mạng kích hoạt trước và sau — specs/011-triage-scoring/research.md — DoD: bảng trước, sau có commit; test_s1_scenario_safety_bar xanh, hoặc đã báo Vai A — Đo lại 02/01/2027 ở `06e1274b` (Claude, Minh chưa rà): không sự vụ nhãn P1 nào mất P1; S1-0024 (nhãn P2) từ P1 sang chờ người duyệt; 26 cấu hình trọng số đổi mức như nhau ở hai lớp — bằng chứng: specs/011-triage-scoring/research.md mục R-10, bảng "Trước và sau khi S1 dùng lớp ngập vệ tinh thật"; backend/tests/test_observed_flood_layer.py::test_s1_loses_no_p1_with_the_real_layer
- [x] T033 [US5] [GĐ1] [Vai A] [~1h] Chốt θ1, θ2 và trọng số trình bày ở Chung kết dựa trên T029, T031; cập nhật phần Hệ quả của ADR-0003 — docs/adr/0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md — DoD: ADR ghi giá trị, ngày, căn cứ; mục Giả định của spec cập nhật — Vai A quyết 31/12/2026: giữ θ1 = 65, θ2 = 40 và bộ trọng số đang chạy cho Chung kết; ADR-0003 và mục Giả định của spec ghi giá trị, ngày, căn cứ — bằng chứng: docs/adr/0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md, specs/011-triage-scoring/research.md R-10

**Điểm dừng**: có bảng độ nhạy để trình bày trước hội đồng.

---

## Phase 8: User Story 6 — Chấm lại theo thời gian chờ [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: sự vụ P2, P3 chờ lâu được nâng mức tự động, không bao giờ hạ, không đụng quyết định của người.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_center_flow.py -k tick`

### Kiểm thử (viết trước)

- [x] T034 [US6] [GĐ1] [Vai E] [~1h] Kiểm vòng kiểm tra định kỳ: P3 do hệ thống xếp chờ đủ lâu lên P2 kèm một bản ghi TRIAGE; mức không bao giờ hạ; mức do người đặt giữ nguyên; mức không đổi thì không ghi thêm bản ghi (đỏ) — backend/tests/test_center_flow.py — DoD: test_tick_rescores_waiting_time_only_upward đỏ trước T035. Cập nhật 11/12 (Minh): test_center_flow.py::test_tick_rescores_waiting_time_only_upward cùng hai ca không hạ mức và sang REVIEW qua transition(), đỏ ở ac64d8e; PR #103, đánh [x] khi gộp — bằng chứng: `backend/tests/test_center_flow.py::test_tick_rescores_waiting_time_only_upward`, `test_tick_rescoring_never_lowers_the_level`, `test_tick_rescoring_to_review_goes_through_the_state_machine`; đỏ ở ac64d8e, commit có trên feat/khung-du-an; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T035 [US6] [GĐ1] [Vai B] [~2h] Trong tick(), chấm lại sự vụ TRIAGED do hệ thống xếp, chỉ nhận mức cao hơn (hàm giữ sàn P1 của F01 và thứ tự P3, P2, CHO_NGUOI_DUYET), chỉ ghi bản ghi và chuyển REVIEW khi mức đổi, qua transition() — backend/src/cuunan/service/center.py — DoD: T034 xanh; test_tick_raises_p1_alert_and_stale và test_ledger_has_one_entry_per_transition vẫn xanh. Cập nhật 11/12 (Minh): làm ở PR #103 (a1a9e64): tick() gọi _rescore_waiting; T034 xanh, test_tick_raises_p1_alert_and_stale và test_ledger_has_one_entry_per_transition vẫn xanh; phát lại S1: sáu sự vụ P3 lên P2, urgency_accuracy 0,519 → 0,558, p1_recall không đổi; không gộp trước 12/12 vì số 0,519 trên slide; đánh [x] khi gộp. Cập nhật 12/12 (Minh): theo nhận xét của Luân trên #103, lần xếp mức lúc nhận tin và vòng chấm lại dùng chung `_score` và `_triage_payload` (6611c7b đỏ, b47afab xanh), nên θ1, θ2 của #56 chỉ cần truyền ở một chỗ, và dòng chấm lại có đủ `credibility_parts`; câu hỏi vượt θ1 do chờ lâu ghi ở research.md mục "Câu hỏi cho trưởng nhóm" số 4 — bằng chứng: `_rescore_waiting` trong tick() (a1a9e64, 6611c7b đỏ, b47afab xanh; cả ba có trên feat/khung-du-an); `backend/tests/test_center_flow.py::test_tick_rescoring_scores_and_logs_like_ingest`; kiểm thử cũ test_tick_raises_p1_alert_and_stale nay tách thành `test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued` và `test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen`; xanh trên CI của PR #152 (a24aca6)

**Điểm dừng**: không sự vụ nào bị bỏ quên vì không có tin mới.

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T036 [GĐ0] [Vai C] [~0.5h] Khai báo AI cho F11 GĐ0: bản nháp spec, plan, tasks và mã θ1 có AI hỗ trợ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F11 ghi công cụ, phần việc, người rà — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F11 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T037 [GĐ0] [Vai E] [~0.5h] Chạy quickstart.md bước 1, 2, 5 trên máy đủ bộ nhớ ở OFFLINE, sửa cột Hiện trạng của spec theo kết quả thật — specs/011-triage-scoring/quickstart.md — DoD: Hiện trạng ghi commit mới; python tools/check_specs.py --strict specs/011-triage-scoring báo 0 lỗi — Cập nhật 23/12 (Claude, Minh chưa rà): chạy lại sau khi khối θ1, θ2 đã gộp; bảng Hiện trạng đối chiếu lại; chạy trên máy phát triển — bằng chứng: quickstart.md mục Lần chạy kiểm chứng ngày 23/12/2026
- [x] T038 [GĐ1] [Vai C] [~0.5h] Khai báo AI cho phần GĐ1 của F11 (bước viết lý do, hiệu chuẩn, độ nhạy); nếu có thư viện ngoài thì ghi tên, giấy phép, lý do — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho phần GĐ1; tools/check_licenses.py sạch — Cập nhật 24/12 (Claude, Minh chưa rà): dòng khai báo có bước viết lý do, ngưỡng hiệu chuẩn và công cụ độ nhạy; phần này không thêm thư viện; tools/check_licenses.py python: 91 gói, 0 bị cấm — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2 (dòng F11 T020, T028, T031)

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự theo rủi ro cho buổi demo: lỗi an toàn trước, rồi tiêu chí nguyên văn của danh mục, rồi kiểm thử khóa hành vi.
Tổng 9h: Vai C khoảng 4h, Vai E khoảng 5h. Nếu thiếu người, cắt theo thứ tự T006 và T008 (P1 đã được giữ trong mã,
chỉ thiếu câu nhắc xác minh song song), rồi T005 (fairness ở mức trường đã có kiểm thử; mất lớp khóa ở mức U). Không
cắt T009, T011, T015, T012, T016, T017, T036. Nếu tới 12:00 11/12 bản sửa của F01 chưa gộp thì Vai A giao lại người làm (T009); không được để lỗi tự hạ P1 tới giờ đóng băng mà không có quyết định của Vai A.
Việc bị cắt đổi nhãn sang [GĐ1] và chuyển khối.

- T001 · Vai E · ~0.5h · đo S1 và bộ ca tiếp nhận trước θ1
- T011 · Vai E · ~1h · kiểm thử nhánh θ1, kể cả sự vụ đã đề xuất (đỏ)
- T012 · Vai E · ~0.5h · kiểm thử biên θ2 và ghi ngưỡng (đỏ)
- T013 · Vai E · ~0.5h · kiểm thử /api/meta có ngưỡng (đỏ)
- T015 · Vai C · ~1.5h · θ1, θ2 vào cấu hình, nhánh U ≥ θ1, mcda-v3
- T016 · Vai C · ~0.5h · ghi θ vào bản ghi TRIAGE và /api/meta
- T017 · Vai E · ~1h · đo lại sau θ1, báo Vai A nếu tỷ lệ chuyển cho người tăng mạnh
- T004 · Vai E · ~0.5h · kiểm thử ca mái nhà, ban đêm, trẻ sơ sinh (khóa hành vi)
- T005 · Vai E · ~0.5h · kiểm thử công bằng có dấu, không dấu ở mức U
- T036 · Vai C · ~0.5h · khai báo AI
- T037 · Vai E · ~0.5h · chạy quickstart OFFLINE và cập nhật Hiện trạng

### GĐ1 (13/12 → 07/01)

Tuần theo báo cáo mục 10.2; đóng băng mã Chung kết 05/01/2027. Không có việc nào bị chuyển từ GĐ0 sang khối này ở bản
nháp; việc bị cắt theo thứ tự ở trên sẽ thêm vào đầu tuần 1 kèm lý do.

- T018 · Vai E · ~1.5h · tuần 1: kiểm thử cổng lý do (đỏ)
- T019 · Vai E · ~0.5h · tuần 1: kiểm thử lý do ở OFFLINE và DEGRADED (đỏ)
- T021 · Vai C · ~2h · tuần 1: cổng lý do thuần và RATIONALE_FALLBACK
- T020 · Vai C · ~1h · tuần 1: ca promptfoo cho lý do
- T022 · Vai C · ~3h · tuần 2: bước viết lý do bằng mô hình, ngoài khóa kho, qua POL-003
- T023 · Vai D · ~1h · tuần 2: nhãn nguồn của lý do trên giao diện
- T034 · Vai E · ~1h · tuần 2: kiểm thử chấm lại theo thời gian chờ (đỏ)
- T035 · Vai B · ~2h · tuần 2: chấm lại trong vòng kiểm tra định kỳ
- T030 · Vai E · ~1h · tuần 2: kiểm thử độ nhạy trọng số (đỏ)
- T031 · Vai C · ~3h · tuần 3: công cụ độ nhạy trọng số
- T026 · Vai C · ~1h · tuần 2: giao thức hiệu chuẩn, Vai A duyệt
- T024 · Vai E · ~1h · tuần 3: kiểm thử tập dự đoán (đỏ)
- T025 · Vai E · ~1h · tuần 3: kiểm thử tách tập và báo cáo (đỏ)
- T027 · Vai C · ~3h · tuần 3: hiệu chuẩn tách dấu
- T028 · Vai C · ~1.5h · tuần 3: nối tập dự đoán vào triage()
- T029 · Vai E · ~2h · tuần 4: chạy trên phần kiểm thử đóng băng của S2 (chờ F24)
- T032 · Vai E · ~1h · tuần 4: chạy lại sau khi F10 có lớp ngập thật
- T033 · Vai A · ~1h · tuần 4: chốt θ1, θ2, trọng số; cập nhật ADR-0003
- T038 · Vai C · ~0.5h · tuần 4: khai báo AI phần GĐ1

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F11-01 | `backend/tests/test_triage.py::test_life_rules_set_p1_floor`, `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case` (ca 01) (đã có); `backend/tests/test_triage.py::test_newborn_roof_night_is_p1_with_six_criteria` (sẽ viết), `backend/tests/test_life_threat_stated.py::test_a_direct_statement_that_a_life_is_in_danger_is_p1_with_a_reason` (đã có) | T002, T004, T007 |
| AC-F11-02 | `backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings` (đã có, chỉ mức trường); `backend/tests/test_triage.py::test_diacritics_do_not_change_urgency_or_category` (sẽ viết) | T005 |
| AC-F11-03 | `backend/tests/test_triage.py::test_high_urgency_without_life_rule_abstains`, `backend/tests/test_center_flow.py::test_high_urgency_message_goes_to_review` (sẽ viết) | T011, T015 |
| AC-F11-04 | `backend/tests/test_triage_rationale.py::test_invalid_evidence_ids_fall_back_to_template` (sẽ viết); `eval/cases/ly-do.yaml` | T018, T020, T021 |
| AC-F11-05 | `backend/tests/test_triage.py::test_p1_floor_holds_even_with_low_confidence_and_credibility` (đã có); `backend/tests/test_triage.py::test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification` (sẽ viết) | T002, T006, T008 |
| AC-F11-06 | `backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1` (F01 viết), `backend/tests/test_center_flow.py::test_system_retriage_cannot_downgrade_p1` (F18 viết) | T009 |
| AC-F11-07 | `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` (đã có) | T003, T007 |
| AC-F11-08 | `backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged`, `backend/tests/test_api.py::test_meta_exposes_triage_thresholds` (sẽ viết) | T012, T013, T015, T016 |
| AC-F11-09 | `backend/tests/test_triage.py::test_reshare_with_life_signal_goes_to_human_not_p1`, `backend/tests/test_center_flow.py::test_review_flow_human_decides`, `backend/tests/test_center_flow.py::test_review_reject_requires_human`, `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case` (đã có) | T010, T014 |
| AC-F11-10 | `backend/tests/test_triage_rationale.py::test_rationale_text_never_changes_category` (sẽ viết) | T018, T021 |
| AC-F11-11 | `backend/tests/test_triage_rationale.py::test_offline_uses_template_rationale_with_rules_label` (sẽ viết) | T019, T022, T023 |
| AC-F11-12 | `backend/tests/test_triage_conformal.py::test_calibration_split_is_disjoint_and_reports_handoff_rate` (sẽ viết) | T025, T026, T027, T029 |
| AC-F11-13 | `backend/tests/test_triage_conformal.py::test_multi_label_prediction_set_abstains`, `backend/tests/test_triage_conformal.py::test_life_rule_precedes_conformal` (sẽ viết) | T024, T028 |
| AC-F11-14 | `backend/tests/test_triage_sensitivity.py::test_weight_perturbation_never_loses_p1` (sẽ viết) | T030, T031 |
| AC-F11-15 | `backend/tests/test_triage.py::test_waiting_time_raises_urgency` (đã có); `backend/tests/test_center_flow.py::test_tick_rescores_waiting_time_only_upward` (sẽ viết) | T034, T035 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phụ thuộc ngoài F11** (không làm trùng, chỉ chờ):
  - F01: hàm giữ sàn P1 khi xếp lại và sửa điểm gọi trong `_retriage` (F01 T022, T023; T009 của F11 chỉ kiểm lại;
    T015, T016 của F11 gộp sau để tránh xung đột ở cùng hàm; T035 của F11 dùng lại hàm giữ sàn).
  - F18: cổng POL-001 cho lần giữ sàn (F18 T011, T016; T009 của F11 kiểm lại); POL-003 cho bước viết lý do gọi đám
    mây (T022 của F11).
  - F10: lớp ngập thật thay lớp tổng hợp (T032).
  - F24: tập giữ riêng S2 (T029, T031).
  - F03 (PR #7): nút xếp mức trong đồ thị tiếp nhận gọi qua bộ điều phối; F11 không sửa đồ thị.
- **Trong F11**: T001 trước T015; T011, T012, T013 trước T015, T016; T015 trước T016, T017; T006 trước T008; trong mỗi
  phase GĐ1 kiểm thử trước cài đặt; T026 trước T027; T027 trước T028, T029; T029 và T031 trước T033; T021 trước T022.
- **Song song**: các việc có `[P]` trong cùng phase chỉ thêm hàm kiểm thử mới vào cùng tệp (thêm hàm, không sửa hàm của
  người khác).

## Ví dụ chạy song song (Parallel Example)

```text
Sáng 11/12: Vai E làm T001 rồi viết T011, T012, T013; Vai C làm T009 ngay khi phần của F01, F18 đã gộp.
Trưa 11/12: Vai C làm T015 rồi T016 khi T011, T012, T013 đã đỏ; Vai E viết T004, T005.
Chiều 11/12 (trước 16:00): Vai E làm T017, T037; Vai C làm T006, T008, T036.
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0: thêm θ1 làm cấu hình và nhánh chờ người, ghi ngưỡng vào nhật ký, khóa tiêu chí 1 và 2 bằng kiểm thử toàn luồng,
   kiểm lại bản sửa giữ sàn P1 của F01 và F18. Không đổi hợp đồng chung, không thêm phụ thuộc.
2. GĐ1 tuần 1–2: cổng lý do và bước viết lý do bằng mô hình (ONLINE), chấm lại theo thời gian chờ.
3. GĐ1 tuần 3–4: hiệu chuẩn có tập giữ riêng, độ nhạy trọng số, chốt ngưỡng và trọng số trình bày.

## Ghi chú (Notes)

- Bản nháp chuẩn bị sẵn cho Tiến (chủ F11 theo #2); Tiến sửa tự do, kể cả vai và giờ.
- Không có dòng nào trong tasks này sửa `docs/FEATURES.md`, `.specify/` hay `tools/`.
- Gợi ý địa chỉ và vị trí ứng viên ở ONLINE đang làm — nhánh feat/goong-geo; F11 không làm lại phần đó.
- Mọi tin, lý do, số điện thoại trong kiểm thử là dữ liệu tổng hợp (0900000xxx).

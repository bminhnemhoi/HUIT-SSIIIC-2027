---
description: "Danh sách việc của F06 — Chuẩn hóa văn bản tiếng Việt"
---

# Tasks: F06 — Chuẩn hóa văn bản tiếng Việt

**Đầu vào (Input)**: `specs/006-vi-text-normalise/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải đỏ trên
mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và giữ hành vi đó
khỏi bị phá khi sửa bộ chuẩn hóa.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Việc
đã có trong mã ở commit f79e2cc đánh `[x]` kèm bằng chứng là kiểm thử đã đọc.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi tin trong kiểm thử là tin tổng hợp; số liên lạc chỉ dạng 0900000xxx; số máy
  bàn trong kiểm thử được ghép từ chữ số tổng hợp ngay trong mã kiểm thử, không ghi số thật.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chụp số đo phát lại S1 trước khi đổi bộ chuẩn hóa, để chứng minh sửa GĐ0 không làm giảm recall P1.

- [x] T001 [GĐ0] [Vai E] [~0.5h] Chạy phát lại S1 trên commit hiện hành trước khi sửa, ghi p1_recall, incident_p1_recall, vulnerable_micro F1, dedup_pairwise F1 — specs/006-vi-text-normalise/research.md — DoD: dòng "Trước sửa GĐ0" của bảng R-08 có commit và đủ bốn số; chỉ dùng lệnh ở quickstart.md bước 2 — Cập nhật 23/12 (Claude, Minh chưa rà): đo bù trên đúng commit trước khi sửa (`f79e2cc`), dựng ở một bản sao riêng — bằng chứng: research.md R-08

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: không có việc nền riêng. Hợp đồng `RawMessage`, `ExtractedRequest` thuộc F01 và đã có. Hàm gấp chữ, giải
teencode và che số di động đã có (T005, T015). Cổng tiếp nhận gọi bước che thuộc F05 (đang làm, chủ spec Tiến).

---

## Phase 3: User Story 1 — Hiểu đúng tin thực địa: không dấu, teencode, số và tuổi viết tắt [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: câu ví dụ của tiêu chí 1, tuổi và tháng viết tắt, đơn vị sau số và số ghép bằng chữ cho đúng kết quả phân tích;
luật tính mạng của F11 có đủ dữ kiện cho "ong 80t" và "be 2th".

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_normalize.py tests/test_rules_extractor.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T002 [P] [US1] [GĐ0] [Vai C] [~1h] Viết kiểm thử dạng so khớp cho AC-F06-01, AC-F06-05, AC-F06-06: câu ví dụ nguyên văn cho "4 nguoi", "ba ngoai 80 tuoi", "nuoc len toi mai"; "80t", "80 t", "80tuoi" thành "80 tuoi", "2th" thành "2 thang"; "1,5 m" thành "1,5 met" và không còn "minh" hay "toi" (đỏ) — backend/tests/test_normalize.py — DoD: test_feature_example_sentence, test_age_and_month_abbreviations, test_units_after_numbers_are_not_teencode có trong tệp và đỏ trên mã hiện tại — bằng chứng: backend/tests/test_normalize.py::test_feature_example_sentence, ::test_age_and_month_abbreviations, ::test_units_after_numbers_are_not_teencode; kiểm thử vào cùng commit 77ddc72 với mã; chạy lại trên mã của commit cha (77ddc72^): đỏ cả ba (10 ca hỏng, chỉ ca “80 tuổi” có dấu xanh); xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T003 [P] [US1] [GĐ0] [Vai C] [~0.5h] Viết kiểm thử kết quả phân tích cho AC-F06-05: "nha co ong 80t, nuoc dang len nhanh" có nhóm người già và xu hướng đang lên; "be 2th, nuoc ngap toi giuong" có nhóm trẻ sơ sinh và không có trẻ em (đỏ) — backend/tests/test_rules_extractor.py — DoD: test_elderly_from_age_abbreviation và test_newborn_from_month_abbreviation đỏ trên mã hiện tại — bằng chứng: backend/tests/test_rules_extractor.py::test_elderly_from_age_abbreviation (3 ca), ::test_newborn_from_month_abbreviation; kiểm thử vào cùng commit 77ddc72 với mã; chạy lại trên mã của commit cha (77ddc72^): đỏ cả hai (4 ca hỏng); xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T004 [P] [US1] [GĐ0] [Vai C] [~0.5h] Viết kiểm thử AC-F06-07: "muoi hai nguoi" ra 12, "hai muoi nguoi" ra 20, "hai muoi mot nguoi" ra 21, "vai chuc nguoi" để trống, "ba nguoi" ra 3, "ba ngoai" không thành số (đỏ) — backend/tests/test_rules_extractor.py — DoD: test_compound_number_words_count đỏ trên mã hiện tại (đang ra 2 và 10); test_people_count vẫn xanh — bằng chứng: backend/tests/test_rules_extractor.py::test_compound_number_words_count; kiểm thử vào cùng commit 77ddc72 với mã; chạy lại trên mã của commit cha (77ddc72^): hỏng 3 ca 12, 20, 21; ba ca “vai chuc”, “ba nguoi”, “ba ngoai” xanh; test_people_count xanh; xanh trên `1914888`; PR #27, đã gộp `ece166c`

### Cài đặt

- [x] T005 [US1] [GĐ0] [Vai C] [~2h] Gấp chữ (bỏ dấu, đ thành d), bỏ dấu câu và giải teencode theo từ điển cho dạng so khớp — backend/src/cuunan/nlp/normalize.py — bằng chứng: backend/tests/test_normalize.py::test_teencode_expansion; backend/tests/test_normalize.py::test_fold_removes_marks_and_d; backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case
- [x] T006 [US1] [GĐ0] [Vai C] [~1h] Mọi luật trích xuất chạy trên dạng so khớp nên tin có dấu và không dấu cho cùng kết quả — backend/src/cuunan/extraction/rules.py — bằng chứng: backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings
- [x] T007 [US1] [GĐ0] [Vai C] [~0.5h] Đếm người từ số viết bằng chữ đơn (hai đến mười) đứng trước danh từ đếm — backend/src/cuunan/extraction/rules.py — bằng chứng: backend/tests/test_rules_extractor.py::test_people_count
- [x] T008 [US1] [GĐ0] [Vai C] [~1.5h] Thêm bước số và đơn vị chạy trước giải teencode: tách tuổi và tháng viết tắt sát số, đọc chữ đơn sau số là đơn vị (t là tuổi, m là mét, th là tháng), giữ dấu chấm hoặc phẩy giữa hai chữ số; thêm hằng NORMALISER_VERSION; bọc các bước mới để lỗi bất ngờ rơi về đường cũ (gấp chữ và giải teencode) và ghi cảnh báo — backend/src/cuunan/nlp/normalize.py — DoD: T002, T003 và test_normaliser_error_falls_back_to_fold xanh; "1m6" (cách viết của tin S1-0009) không bị tách thành "1 minh 6"; test_normalize.py, test_rules_extractor.py, test_eval_cases.py, test_dedup.py và test_s1_scenario_safety_bar vẫn xanh; ruff và pyright sạch — bằng chứng: backend/src/cuunan/nlp/normalize.py có bước số và đơn vị, `NORMALISER_VERSION`, rơi về đường cũ khi lỗi; T002, T003, test_normaliser_error_falls_back_to_fold, test_height_written_as_1m6_is_not_split xanh; test_normalize.py, test_rules_extractor.py, test_eval_cases.py, test_dedup.py, test_s1_scenario_safety_bar xanh trên `1914888` (566 kiểm thử, 0 hỏng); ruff, pyright sạch ở CI của `1914888`; commit 77ddc72; PR #27, đã gộp `ece166c`
- [x] T009 [US1] [GĐ0] [Vai C] [~1h] Đổi số ghép viết bằng chữ (mười một đến chín mươi chín, mốt, lăm, tư) thành chữ số khi đứng ngay trước danh từ đếm; ước lượng và chữ nhập nhằng giữ nguyên theo research.md R-05 — backend/src/cuunan/nlp/normalize.py — DoD: T004 xanh; test_people_count, test_vulnerable_groups, test_newborn_supersedes_child vẫn xanh — bằng chứng: backend/src/cuunan/nlp/normalize.py đổi số ghép bằng chữ; T004 xanh; test_people_count, test_vulnerable_groups, test_newborn_supersedes_child xanh trên `1914888`; commit 77ddc72; PR #27, đã gộp `ece166c`

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập; quickstart.md bước 3 cho mức P1 với luật người già khi nước đang lên.

---

## Phase 4: User Story 2 — Chạy ngoại tuyến, nhanh và chịu được nhiễu [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: chứng minh bằng kiểm thử rằng bộ chuẩn hóa không dùng mạng và nằm trong ngân sách thời gian; ở GĐ1 thêm khả năng
chịu ký tự vô hình và dấu tổ hợp.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_normalize.py -k offline` và
`uv run pytest -q tests/test_rules_extractor.py -k noisy`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T010 [P] [US2] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F06-03 (khóa hành vi): thay hàm tạo kết nối mạng bằng hàm ném lỗi, chuẩn hóa và phân tích mọi tin của S1 và 21 ca tiếp nhận, khẳng định thời gian của từng tin (kể cả tin chậm nhất) không quá 50 ms, bỏ qua nếu máy chưa có S1 như test_s1_scenario_safety_bar; thêm kiểm thử FR-005: giả lập bước số và đơn vị ném lỗi thì normalize_for_match vẫn trả dạng gấp và giải teencode, không ném (đỏ) — backend/tests/test_normalize.py — DoD: test_offline_normalise_each_message_under_50ms xanh trên mã hiện tại và sau T008, T009; test_normaliser_error_falls_back_to_fold đỏ trước T008 và xanh sau T008 — bằng chứng: backend/tests/test_normalize.py::test_offline_normalise_each_message_under_50ms xanh cả trên mã 77ddc72^ lẫn `1914888` (726fa88 lấy lượt nhanh nhất trong ba lượt đo); ::test_normaliser_error_falls_back_to_fold chạy lại trên mã của commit cha (77ddc72^): đỏ (AttributeError), xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T011 [P] [US2] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử AC-F06-09: cùng một tin viết dấu tổ hợp, có ký tự vô hình giữa chữ, có biểu tượng cảm xúc, toàn chữ in hoa cho cùng nhóm nguy hiểm, nhóm dễ tổn thương, xu hướng nước và số người như bản sạch, không ném lỗi (đỏ ở ca ký tự vô hình) — backend/tests/test_rules_extractor.py — DoD: test_noisy_input_gives_same_findings đỏ trên mã hiện tại — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: bỏ bước lọc ký tự vô hình (strip_invisible trả nguyên văn) (ở nlp/normalize.py) thì `tests/test_rules_extractor.py::test_noisy_input_gives_same_findings` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T012 [US2] [GĐ1] [Vai C] [~0.5h] Hàm to_nfc_clean (dạng tổ hợp sẵn, bỏ ký tự vô hình loại định dạng) gọi đầu tiên trong normalize_for_match và trong cổng tiếp nhận trước khi lưu; dời GĐ1 vì S1 không có tin dấu tổ hợp (bản quét 10/12) và ký tự vô hình chỉ gặp ở tin dán lại — backend/src/cuunan/nlp/normalize.py — DoD: T011 xanh; T010 vẫn xanh; văn bản gốc lưu chỉ khác bản gửi ở ký tự vô hình — bằng chứng: backend/tests/test_rules_extractor.py::test_noisy_input_gives_same_findings, backend/tests/test_normalize.py::test_normaliser_error_falls_back_to_fold, backend/tests/test_normalize.py::test_offline_normalise_each_message_under_50ms, backend/tests/test_replay.py::test_s1_scenario_safety_bar; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: kiểm thử ngoại tuyến chạy trong CI; User Story 2 phần GĐ1 không chặn demo.

---

## Phase 5: User Story 3 — Che số điện thoại trước khi tin vào luồng xử lý [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: số di động đã được che (giữ nguyên); thêm số máy bàn, chữ O thay số 0, số dính sau dấu chấm; không che nhầm tọa
độ và số lượng. Phần thêm dời GĐ1 (research.md R-06): S1 chỉ có số tổng hợp dạng di động, demo chạy OFFLINE và mặc định
không gọi mô hình bên ngoài, giờ của Vai C trước 16:00 11/12 dành cho User Story 1 và lỗi an toàn của F11, F14. Kéo T013,
T016 lên GĐ0 (đổi nhãn) chỉ khi T026 của specs/002-decision-ledger/tasks.md đã gộp mẫu số máy bàn và Vai C còn giờ.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_normalize.py -k "phone or landline or coordinates"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T013 [P] [US3] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử AC-F06-11: số máy bàn đầu 02 có 11 chữ số (liền và tách nhóm, ghép trong mã kiểm thử), "O900000123", "lh.0900000123" đều thành "[SĐT]" và kho trả lại số chuẩn (đỏ) — backend/tests/test_normalize.py — DoD: test_landline_letter_o_and_dotted_prefix_are_masked đỏ trên mã hiện tại — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: che SĐT bỏ mẫu số máy bàn (ở nlp/normalize.py) thì `tests/test_normalize.py::test_landline_letter_o_and_dotted_prefix_are_masked` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T014 [P] [US3] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử AC-F06-12 (khóa hành vi): tọa độ thập phân, tọa độ có phần thập phân dài, Plus Code, mã phiếu, tuổi, số người, mực nước không bị che — backend/tests/test_normalize.py — DoD: test_coordinates_plus_codes_and_quantities_are_not_phones xanh trên mã hiện tại và vẫn xanh sau T016 — bằng chứng: backend/tests/test_normalize.py::test_coordinates_plus_codes_and_quantities_are_not_phones (6c7f232); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T015 [US3] [GĐ0] [Vai C] [~1h] Che số di động ở các dạng liền, tách nhóm, có mã quốc gia; số thô vào kho dữ liệu cá nhân, cùng số cho cùng contact_ref; cổng tiếp nhận gọi trước khi lưu — backend/src/cuunan/nlp/normalize.py — bằng chứng: backend/tests/test_normalize.py::test_phone_redaction_formats; backend/tests/test_normalize.py::test_same_phone_same_ref_for_dedup; backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault
- [x] T016 [US3] [GĐ1] [Vai C] [~1h] Mở rộng mẫu số máy bàn LANDLINE mà F02 T026 đặt cạnh mẫu số di động (nếu T026 chưa gộp thì thêm mẫu ở đúng chỗ đó), đọc chữ O là 0 trong cụm có dáng số điện thoại, che số dính sau chữ viết tắt có dấu chấm; làm sau khi gộp nhánh tích hợp địa chỉ (đã đổi mẫu số di động) và dùng chung với T026 của specs/002-decision-ledger/tasks.md và POL-003 — backend/src/cuunan/nlp/normalize.py — DoD: T013 xanh; T014, test_phone_redaction_formats, test_raw_phone_never_stored_outside_vault xanh; chỉ một định nghĩa mẫu số máy bàn trong backend/src — bằng chứng: backend/tests/test_normalize.py::test_phone_redaction_formats (9cf4e27), backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b; một định nghĩa LANDLINE ở backend/src/cuunan/nlp/normalize.py, ledger/redact.py và extraction/image_models.py dùng lại

**Điểm dừng**: phần số di động đã chạy ở GĐ0; phần còn lại xong ở GĐ1.

---

## Phase 6: User Story 4 — Che tên người trước khi văn bản đi ra mô hình bên ngoài [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: không cụm danh xưng kèm tên riêng nào đi ra mô hình bên ngoài; cụm thân tộc giữ nguyên; văn bản lưu không đổi.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_normalize.py tests/test_extraction_service.py -k names`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T017 [P] [US4] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F06-13 cho hàm che tên: "bà Lan", "anh Tuấn", "chi H." thành "[TÊN]"; "bà ngoại", "bà con", "ông bà", "ba nguoi" giữ nguyên; gọi hai lần cho cùng kết quả (đỏ) — backend/tests/test_normalize.py — DoD: test_names_masked_only_in_external_payload đỏ (hàm chưa có) — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: mask_for_external trả văn bản chưa che tên (ở nlp/normalize.py) thì `tests/test_normalize.py::test_names_masked_only_in_external_payload` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T018 [P] [US4] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử: ở chế độ ONLINE, mô hình giả nhà cung cấp đám mây nhận văn bản không còn cụm danh xưng kèm tên; văn bản trong RawMessage không đổi (đỏ) — backend/tests/test_extraction_service.py — DoD: test_cloud_payload_has_no_names đỏ; test_cloud_llm_not_called_offline vẫn xanh — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: lời gọi mô hình đám mây gửi nguyên văn, không che tên (test_cloud_llm_not_called_offline vẫn xanh như DoD) (ở extraction/service.py) thì `tests/test_extraction_service.py::test_cloud_payload_has_no_names` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T019 [US4] [GĐ1] [Vai C] [~2h] Hàm mask_for_external dùng lại bộ nhận diện tên của nhánh tích hợp địa chỉ sau khi gộp (danh xưng, từ không phải tên, họ phổ biến), không viết bộ thứ hai — backend/src/cuunan/nlp/normalize.py — DoD: T017 xanh; kiểm thử của luật POL-007 ở nhánh đó vẫn xanh — bằng chứng: 6aefae2c, #178; backend/tests/test_normalize.py::test_names_masked_only_in_external_payload
- [x] T020 [US4] [GĐ1] [Vai C] [~1h] Gọi mask_for_external cho văn bản gửi tới nhà cung cấp không phải mô hình cục bộ, kể cả mô hình cục bộ mang hậu tố đám mây theo T039 của specs/018-policy-guardian/tasks.md, trước POL-003; khóa bộ đệm tính trên văn bản đã che (phối hợp chủ F07) — backend/src/cuunan/extraction/service.py — DoD: T018 xanh; test_cloud_llm_used_online_after_policy, test_live_then_cached xanh — bằng chứng: backend/tests/test_extraction_service.py::test_cloud_llm_used_online_after_policy (9cf4e27), backend/tests/test_extraction_service.py::test_live_then_cached (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b; backend/src/cuunan/extraction/service.py:366

**Điểm dừng**: lời gọi ra ngoài chỉ mang văn bản đã che số và tên.

---

## Phase 7: User Story 5 — Đo độ chính xác trên tập 50 cặp đóng băng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: một con số trung thực về độ chính xác cấp từ, đo trên tập không ai dùng để chỉnh, kèm ca sai.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_normalize_eval.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T021 [P] [US5] [GĐ1] [Vai C] [~1h] Viết kiểm thử bộ chấm trên ca tự dựng (thay một từ, thiếu từ, thừa từ, khớp hết), kiểm dừng khi băm tập khác README, kiểm báo cáo có phiên bản và danh sách ca sai (đỏ) — backend/tests/test_normalize_eval.py — DoD: test_word_accuracy_alignment, test_frozen_set_hash_checked, test_report_lists_failures_and_version đỏ (mô-đun chưa có) — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: độ đúng từ so từng vị trí thay vì căn chỉnh (ở nlp/evaluate.py) thì `tests/test_normalize_eval.py::test_word_accuracy_alignment` đỏ; không đối chiếu băm tập đã đóng băng (ở nlp/evaluate.py) thì `tests/test_normalize_eval.py::test_frozen_set_hash_checked` đỏ; báo cáo đo bỏ phiên bản bộ chuẩn hóa (ở nlp/evaluate.py) thì `tests/test_normalize_eval.py::test_report_lists_failures_and_version` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [ ] T022 [US5] [GĐ1] [Vai E] [~3h] Viết 50 cặp tổng hợp theo phân bố ở research.md R-03 và định dạng ở contracts/pair-set-format.md; Vai C không xem trước khi đóng băng — eval/normalise/cap-chuan-hoa.yaml — DoD: đủ 50 cặp, mỗi cặp có thẻ; hook quét dữ liệu cá nhân không báo; một người thứ hai rà nhãn — Ghi chú 24/12 (Claude, Minh chưa rà): đã đủ 50 cặp đúng định dạng (backend/tests/test_normalize_pairs.py::test_pair_set_follows_the_contract), còn thiếu người thứ hai rà nên để mở
- [x] T023 [US5] [GĐ1] [Vai E] [~0.5h] Đóng băng tập: ghi băm SHA-256, ngày, vai người viết, số cặp — eval/normalise/README.md — DoD: băm trong README khớp tệp; T021 đọc đúng khối này — Cập nhật 24/12 (Claude, Minh chưa rà): đã ghi băm theo nội dung LF; lệnh đo nhận khối này trên một tệp thử và dừng khi băm sai, chưa chạy trên tập thật — bằng chứng: backend/tests/test_normalize_pairs.py::test_pair_set_matches_the_frozen_hash_in_the_readme
- [x] T024 [US5] [GĐ1] [Vai C] [~2h] Bộ chấm độ chính xác cấp từ trên dạng so khớp (căn chỉnh chuỗi từ bằng thư viện chuẩn), độ đúng cụm từ khóa, lệnh dòng lệnh in báo cáo JSON — backend/src/cuunan/nlp/evaluate.py — DoD: T021 xanh; lệnh ở quickstart.md bước 4 chạy được — bằng chứng: backend/tests/test_normalize_eval.py::test_frozen_set_hash_checked, backend/tests/test_normalize_eval.py::test_report_lists_failures_and_version, backend/tests/test_normalize_eval.py::test_word_accuracy_alignment; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T025 [US5] [GĐ1] [Vai C] [~1h] Chạy đo trên tập đã đóng băng, chép con số, phiên bản, băm và ca sai vào báo cáo với nhãn "đo trên tập tổng hợp"; dưới 90% thì ghi đúng số, không sửa tập — eval/normalise/README.md — DoD: AC-F06-02 có số đo thật kèm [Đã đo: eval/normalise]; spec mục Hiện trạng cập nhật — bằng chứng: eval/normalise/README.md mục Số đo: 92,8% cấp từ, 18 cặp sai, eval/results/2027-01-02-do-mot-lan/cap-chuan-hoa.json

**Điểm dừng**: con số có thể đưa lên báo cáo Chung kết sau khi Vai A duyệt định nghĩa (research.md Q3).

---

## Phase 8: User Story 6 — Bản chuẩn hóa có cấu trúc đặt cạnh văn bản gốc [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: `NormalizedText` có cụm từ khóa có dấu, đoạn địa chỉ, dấu vân tay; chi tiết sự vụ trả văn bản gốc và bản chuẩn
hóa; nhật ký có phiên bản bộ chuẩn hóa.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_normalize.py tests/test_api.py tests/test_center_flow.py -k "normalis or keyword or address or fingerprint"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T026 [P] [US6] [GĐ1] [Vai C] [~1h] Viết kiểm thử hợp đồng NormalizedText: văn bản gốc khớp nguyên văn sau NFC, vị trí cụm nằm trong văn bản gốc và surface bằng đoạn cắt, dạng so khớp không có chữ có dấu, nguồn luôn rules, trường lạ bị từ chối (đỏ) — backend/tests/test_normalize.py — DoD: test_normalized_text_contract_validators đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: hợp đồng KeyPhrase nhận cụm khôi phục không khớp đoạn gốc (ở nlp/schema.py) thì `tests/test_normalize.py::test_normalized_text_contract_validators` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T027 [P] [US6] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F06-15: "ba bau 8 thang" thành "bà bầu 8 tháng", "nuoc len toi mai" thành "nước lên tới mái", "liet" thành "liệt"; "ba toi" giữ nguyên (đỏ) — backend/tests/test_normalize.py — DoD: test_keyword_restoration_with_ambiguity_guard đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: từ điển khôi phục thêm cụm nhập nhằng "ba toi" → "bà tôi" (ở nlp/keyphrases.py) thì `tests/test_normalize.py::test_keyword_restoration_with_ambiguity_guard` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T028 [P] [US6] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F06-16: tách "thon 3 xa hoa dong huyen tay hoa" có nhãn cấp thôn, xã, huyện và cờ tên cũ; không đổi sang tên mới; đoạn được truyền làm gợi ý cho bước vị trí (đỏ) — backend/tests/test_normalize.py — DoD: test_address_segment_keeps_old_admin_names đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: tách địa chỉ không nhận cấp "huyện" (ở nlp/address.py) thì `tests/test_normalize.py::test_address_segment_keeps_old_admin_names` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T029 [P] [US6] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử AC-F06-18: dấu vân tay bằng nhau khi chỉ khác dấu, hoa thường, khoảng trắng, dấu câu, teencode, số đã che; khác nhau khi khác số người hoặc khác tên thôn (đỏ) — backend/tests/test_normalize.py — DoD: test_fingerprint_same_text_variants đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: dấu vân tay băm văn bản chưa đưa về dạng so khớp (ở nlp/normalize.py) thì `tests/test_normalize.py::test_fingerprint_same_text_variants` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T030 [P] [US6] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F06-17: chi tiết sự vụ có text nguyên văn đã che và normalised có cụm có dấu nhãn rules, không có số thô; bản ghi EXTRACT có normaliser_version, số bản ghi không đổi (đỏ) — backend/tests/test_api.py — DoD: test_incident_detail_shows_original_and_normalised và test_extract_ledger_records_normaliser_version (ở backend/tests/test_center_flow.py) đỏ Cập nhật 16/12 (Minh): PR #123 (db8a8c3): test_extract_ledger_records_normaliser_version và test_incident_detail_shows_original_text đỏ; test_incident_detail_shows_original_and_normalised viết sẵn, xfail(strict) chờ T031. — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: bản ghi EXTRACT bỏ phiên bản bộ chuẩn hóa (ở service/center.py) thì `tests/test_center_flow.py::test_extract_ledger_records_normaliser_version` đỏ; chi tiết sự vụ không có khối văn bản đã chuẩn hóa (ở service/console_detail.py) thì `tests/test_api.py::test_incident_detail_shows_original_and_normalised` đỏ; chi tiết sự vụ không trả văn bản gốc của tin (ở service/console_detail.py) thì `tests/test_api.py::test_incident_detail_shows_original_text` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T031 [US6] [GĐ1] [Vai C] [~2h] Hợp đồng NormalizedText, KeyPhrase, AddressSegment kế thừa Strict, có validator theo data-model.md mục 3, và hàm normalise — backend/src/cuunan/nlp/schema.py — DoD: T026 xanh; pyright sạch — bằng chứng: backend/tests/test_normalize.py::test_normalized_text_contract_validators; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T032 [US6] [GĐ1] [Vai C] [~3h] Từ điển đóng cụm từ khóa có dấu (nguy hiểm, nhóm dễ tổn thương, số lượng, xu hướng nước, cấp hành chính) với luật ngữ cảnh cho chữ nhập nhằng — backend/src/cuunan/nlp/keyphrases.py — DoD: T027 xanh; không cụm nào được khôi phục khi fold của cụm có dấu khác dạng so khớp của đoạn gốc — bằng chứng: backend/tests/test_normalize.py::test_keyword_restoration_with_ambiguity_guard; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T033 [US6] [GĐ1] [Vai C] [~2h] Tách đoạn địa chỉ (số nhà, thôn, buôn, ấp, tổ, xã, phường, huyện, tỉnh) và truyền làm hint cho bước vị trí khi không có địa chỉ do mô hình tách (phối hợp F08) — backend/src/cuunan/nlp/address.py — DoD: T028 xanh; backend/tests/test_geo.py và test_eval_cases.py vẫn xanh — bằng chứng: backend/tests/test_normalize.py::test_address_segment_keeps_old_admin_names; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T034 [US6] [GĐ1] [Vai C] [~1h] Hàm fingerprint theo research.md R-07, xuất qua cuunan.nlp để F10 dùng — backend/src/cuunan/nlp/normalize.py — DoD: T029 xanh; F10 nhận được hàm (ghi ở specs/010 khi có) — bằng chứng: backend/tests/test_normalize.py::test_fingerprint_same_text_variants; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T035 [US6] [GĐ1] [Vai B] [~1.5h] Trả text và normalised trong requests[] của chi tiết sự vụ theo contracts/incident-detail-text.md; thêm normaliser_version vào payload EXTRACT trong service/center.py (phối hợp F12 vẽ giao diện) — backend/src/cuunan/service/views.py — DoD: T030 xanh; test_post_message_and_ticket và test_ledger_has_one_entry_per_transition vẫn xanh; pnpm gen:api chạy lại bởi Vai D Cập nhật 16/12 (Minh): phần không chờ T031 làm ở PR #123 (913b339): text đã che số trong requests[] của chi tiết, normaliser_version trong EXTRACT. Trường normalised chờ T031 (Vai C). — Cập nhật 24/12 (Claude, Minh chưa rà): trường `normalised` đã có sau T031; bỏ trường này thì kiểm thử đỏ; kiểu TypeScript đã sinh lại — bằng chứng: `backend/tests/test_api.py::test_incident_detail_shows_original_and_normalised`

**Điểm dừng**: cán bộ thấy văn bản gốc cạnh cụm đã hiểu; F08, F10 nhận đầu ra.

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T036 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI: dòng F06 (spec nháp soạn cùng AI, sửa bước số và đơn vị, số ghép bằng chữ ở GĐ0), ghi rõ không thêm phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F06 với ngày, phạm vi, người rà (theo vai) — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F06 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T037 [GĐ0] [Vai E] [~0.5h] Chạy quickstart OFFLINE sau T008, T009: kiểm thử F06, phát lại S1, so với số của T001 — specs/006-vi-text-normalise/quickstart.md — DoD: dòng "Sau sửa GĐ0" của bảng R-08 trong research.md có đủ bốn số và không số nào giảm; quickstart.md bước 3 cho mức P1 — Cập nhật 23/12 (Claude, Minh chưa rà): bốn số không giảm, tin ở bước 3 ra P1; chạy trên máy phát triển — bằng chứng: quickstart.md mục Lần chạy kiểm chứng; research.md R-08
- [x] T038 [GĐ1] [Vai C] [~0.5h] Cập nhật khai báo dùng AI cho phần GĐ1 (bộ chấm, từ điển cụm từ khóa, che tên, tập 50 cặp tổng hợp) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F06 GĐ1; không phụ thuộc mới — Cập nhật 24/12 (Claude, Minh chưa rà): có các dòng F06 GĐ1 và 50 cặp tổng hợp, không phụ thuộc mới — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng việc mở: Vai C ~5,5h, Vai E ~1h, Vai A ~0,5h. Thứ tự làm và thứ tự cắt: nếu trễ, cắt từ dưới lên (T009 cùng T004 sang
GĐ1 trước, rồi T010); không cắt T002, T003, T008 vì đó là lỗ hổng làm thiếu dữ kiện cho luật tính mạng của F11.

- T001 · Vai E · ~0.5h · chụp số phát lại S1 trước khi sửa
- T036 · Vai A · ~0.5h · khai báo AI
- T037 · Vai E · ~0.5h · quickstart OFFLINE, số phát lại sau sửa

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12): che số và tên, chịu nhiễu.

- T011 · Vai C · ~0.5h · kiểm thử nhiễu (đỏ)
- T012 · Vai C · ~0.5h · NFC và bỏ ký tự vô hình
- T013 · Vai C · ~0.5h · kiểm thử số máy bàn, chữ O, số sau dấu chấm (đỏ)
- T014 · Vai C · ~0.5h · kiểm thử không che nhầm tọa độ và số lượng
- T016 · Vai C · ~1h · mẫu số máy bàn dùng chung (sau khi gộp nhánh tích hợp địa chỉ)
- T017 · Vai C · ~1h · kiểm thử che tên (đỏ)
- T018 · Vai C · ~0.5h · kiểm thử văn bản gửi mô hình đám mây không có tên (đỏ)
- T019 · Vai C · ~2h · hàm che tên dùng lại bộ nhận diện có sẵn
- T020 · Vai C · ~1h · gọi che tên trong bước trích xuất

Tuần 2 (20–26/12): tập 50 cặp và bộ chấm.

- T021 · Vai C · ~1h · kiểm thử bộ chấm (đỏ)
- T022 · Vai E · ~3h · viết 50 cặp tổng hợp
- T023 · Vai E · ~0.5h · đóng băng tập
- T024 · Vai C · ~2h · bộ chấm và lệnh đo
- T025 · Vai C · ~1h · đo và ghi báo cáo

Tuần 3 (27/12–02/01): bản chuẩn hóa có cấu trúc.

- T026 · Vai C · ~1h · kiểm thử hợp đồng NormalizedText (đỏ)
- T027 · Vai C · ~1h · kiểm thử khôi phục dấu cụm từ khóa (đỏ)
- T028 · Vai C · ~1h · kiểm thử đoạn địa chỉ (đỏ)
- T029 · Vai C · ~0.5h · kiểm thử dấu vân tay (đỏ)
- T030 · Vai B · ~1h · kiểm thử chi tiết sự vụ và nhật ký (đỏ)
- T031 · Vai C · ~2h · hợp đồng NormalizedText và hàm normalise
- T032 · Vai C · ~3h · từ điển cụm từ khóa có dấu
- T033 · Vai C · ~2h · tách đoạn địa chỉ
- T034 · Vai C · ~1h · dấu vân tay
- T035 · Vai B · ~1.5h · chi tiết sự vụ và payload EXTRACT

Tuần 4 (03–07/01): khai báo và rà.

- T038 · Vai C · ~0.5h · khai báo AI phần GĐ1

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F06-01 | `backend/tests/test_normalize.py::test_feature_example_sentence` | T002, T008 |
| AC-F06-02 | `backend/tests/test_normalize_eval.py::test_word_accuracy_alignment`; `eval/normalise/cap-chuan-hoa.yaml` | T021, T022, T023, T024, T025 |
| AC-F06-03 | `backend/tests/test_normalize.py::test_offline_normalise_each_message_under_50ms` | T010 |
| AC-F06-04 | `backend/tests/test_normalize.py::test_teencode_expansion`; `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case` | T005 |
| AC-F06-05 | `backend/tests/test_normalize.py::test_age_and_month_abbreviations`; `backend/tests/test_rules_extractor.py::test_elderly_from_age_abbreviation`; `backend/tests/test_rules_extractor.py::test_newborn_from_month_abbreviation` | T002, T003, T008 |
| AC-F06-06 | `backend/tests/test_normalize.py::test_units_after_numbers_are_not_teencode` | T002, T008 |
| AC-F06-07 | `backend/tests/test_rules_extractor.py::test_compound_number_words_count`; `backend/tests/test_rules_extractor.py::test_people_count` | T004, T007, T009 |
| AC-F06-08 | `backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings` | T006 |
| AC-F06-09 | `backend/tests/test_rules_extractor.py::test_noisy_input_gives_same_findings`; `backend/tests/test_normalize.py::test_normaliser_error_falls_back_to_fold` | T010, T011, T012 |
| AC-F06-10 | `backend/tests/test_normalize.py::test_phone_redaction_formats`; `backend/tests/test_normalize.py::test_same_phone_same_ref_for_dedup`; `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` | T015 |
| AC-F06-11 | `backend/tests/test_normalize.py::test_landline_letter_o_and_dotted_prefix_are_masked` | T013, T016 |
| AC-F06-12 | `backend/tests/test_normalize.py::test_numbers_that_are_not_phones_are_kept`; `backend/tests/test_normalize.py::test_coordinates_plus_codes_and_quantities_are_not_phones` | T014, T016 |
| AC-F06-13 | `backend/tests/test_normalize.py::test_names_masked_only_in_external_payload`; `backend/tests/test_extraction_service.py::test_cloud_payload_has_no_names` | T017, T018, T019, T020 |
| AC-F06-14 | `backend/tests/test_normalize_eval.py::test_frozen_set_hash_checked`; `backend/tests/test_normalize_eval.py::test_report_lists_failures_and_version`; `backend/tests/test_normalize_pairs.py::test_pair_set_matches_the_frozen_hash_in_the_readme` | T021, T023, T024, T025 |
| AC-F06-15 | `backend/tests/test_normalize.py::test_keyword_restoration_with_ambiguity_guard` | T027, T032 |
| AC-F06-16 | `backend/tests/test_normalize.py::test_address_segment_keeps_old_admin_names` | T028, T033 |
| AC-F06-17 | `backend/tests/test_normalize.py::test_normalized_text_contract_validators`; `backend/tests/test_api.py::test_incident_detail_shows_original_and_normalised`; `backend/tests/test_center_flow.py::test_extract_ledger_records_normaliser_version` | T026, T030, T031, T035 |
| AC-F06-18 | `backend/tests/test_normalize.py::test_fingerprint_same_text_variants` | T029, T034 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1**: T001 trước T008 (cần số trước khi sửa).
- **User Story 1**: T002, T003 trước T008; T004 trước T009; T008 trước T009 (bước số chạy trước bước số bằng chữ). Không chờ
  tính năng khác. Kiểm lại cùng F11: luật `R_TINH_MANG_NGUOI_GIA_NUOC_LEN`, `R_TINH_MANG_TRE_SO_SINH_NUOC` nhận dữ kiện mới.
- **User Story 2**: T010 làm song song với US1; T011 trước T012.
- **User Story 3**: T013, T014 trước T016; T016 sau khi nhánh tích hợp địa chỉ gộp (nhánh đó đổi mẫu số di động) và phối
  hợp T026 của specs/002-decision-ledger/tasks.md (một định nghĩa mẫu số máy bàn). POL-003 mở rộng ở T038 của
  specs/018-policy-guardian/tasks.md dùng lại mẫu này.
- **User Story 4**: T017, T018 trước T019, T020; T019 sau khi gộp nhánh tích hợp địa chỉ (bộ nhận diện tên); T020 phối hợp
  chủ F07 (cùng tệp extraction/service.py).
- **User Story 5**: T021 trước T024; T022 trước T023; T023 trước T025; Vai C không đọc tập trước T023.
- **User Story 6**: T026–T030 trước T031–T035; T031 trước T032, T033, T035; T035 phối hợp F12 (giao diện) và F26 (quyền
  xem).
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T002 (tests/test_normalize.py), T003 và T004 (tests/test_rules_extractor.py), T010 (tests/test_normalize.py) viết cùng
lúc; T001 của Vai E chạy song song. Sau đó T008 rồi T009 (cùng tệp normalize.py, tuần tự).
GĐ1: T022 của Vai E song song với T011–T020 của Vai C; T030 của Vai B song song với T026–T029.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự ở trên, mỗi việc ≤ 4h, commit nhỏ.
2. Sau 12/12: làm khối GĐ1 theo bốn tuần ở trên (báo cáo mục 10.2).
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/006-vi-text-normalise` trước khi mở pull request.

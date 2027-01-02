---
description: "Danh sách việc của F07 — Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm"
---

# Tasks: F07 — Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm

**Đầu vào (Input)**: `specs/007-typed-extraction/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt. Việc
ghi "khóa hành vi đã có" là kiểm thử cho hành vi mã đã làm đúng: được phép xanh ngay, mô tả PR phải ghi rõ điều đó.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".
Việc đã xong được ghi `[x]` kèm bằng chứng đọc từ mã ở commit `f79e2cc`.

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá; D frontend, GIS và
định tuyến; E dữ liệu, QA, trình phát lại. Người cụ thể do Vai A phân.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: lấy mốc phát lại S1 chỉ bằng quy tắc để so với bộ đệm sau này.

- [x] T001 [GĐ0] [Vai E] [~0.5h] Ghi số đo phát lại S1 chỉ bằng quy tắc làm mốc so sánh — specs/007-typed-extraction/research.md — DoD: bảng R-07 có p1_recall, incident_p1_recall, extraction_sources, ngày và commit; ghi rõ "tập phát triển" — Cập nhật 23/12 (Claude, Minh chưa rà): đo bù trên commit `f79e2cc` — bằng chứng: research.md R-07

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: không có việc nền tảng. Khung trích xuất (lược đồ hẹp, client cục bộ và đám mây, bộ đệm JSON, nhãn nguồn, lưới
an toàn, dự phòng quy tắc) đã có ở `backend/src/cuunan/extraction/`; các việc đã xong ghi ở từng phase.

---

## Phase 3: User Story 1 — Demo ngoại tuyến bằng kết quả lưu sẵn có nhãn [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: 77 tin S1 chạy OFFLINE từ bộ đệm với nhãn `cached` và mã mô hình; bộ đệm không trả kết quả cũ khi lời nhắc đổi;
tệp hỏng không làm sập máy chủ.

**Kiểm thử độc lập**: chặn mọi kết nối mạng, nạp tệp bộ đệm S1, phát lại 77 tin, đếm nhãn và đo thời gian.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T002 [US1] [GĐ0] [Vai C] [~1h] Kiểm thử bộ đệm trả live ở lần đầu và cached ở lần sau với đúng một lời gọi — backend/tests/test_extraction_service.py — bằng chứng: backend/tests/test_extraction_service.py::test_live_then_cached
- [x] T003 [P] [US1] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F07-06 khóa bộ đệm đổi khi nội dung lời nhắc hoặc lược đồ đổi, và dấu vân tay ghim theo số phiên bản lời nhắc — backend/tests/test_extraction_service.py — DoD: test_cache_key_changes_with_prompt_or_schema và test_prompt_fingerprint_pinned đỏ trên mã hiện tại — bằng chứng: backend/tests/test_extraction_service.py::test_cache_key_changes_with_prompt_or_schema, ::test_prompt_fingerprint_pinned; kiểm thử vào cùng commit 994ceeb với mã; chạy lại trên mã của commit cha (994ceeb^): đỏ cả hai; xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T004 [P] [US1] [GĐ0] [Vai B] [~1h] Viết kiểm thử AC-F07-07 cho tệp bộ đệm ghi dở, mục sai lược đồ và ghi nguyên tử — backend/tests/test_llm_cache.py (mới) — DoD: test_truncated_cache_file_starts_empty_with_warning, test_invalid_entry_is_cache_miss, test_put_leaves_no_partial_file đỏ trên mã hiện tại. Trước ngày 17/12 chưa đánh: kiểm thử vào cùng commit 010830a với mã nên chưa từng đỏ trước; như F18 T022 và quy ước ở #40 (F01 T007, F12 T012), Vai A quyết; ngày 17/12 Vai A chọn đánh khi cố ý làm hỏng mã thì kiểm thử đỏ. Kiểm thử có và xanh ở 1914888: test_llm_cache.py::test_truncated_cache_file_starts_empty_with_warning (:50), ::test_invalid_entry_is_cache_miss (:151), ::test_put_leaves_no_partial_file (:192), gộp ở PR #61 f77f49d — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: bộ nạp bộ đệm chỉ bắt lỗi đọc tệp, không bắt JSON hỏng (ở extraction/llm.py) thì `tests/test_llm_cache.py::test_truncated_cache_file_starts_empty_with_warning` đỏ; bộ nạp nhận mọi mục của tệp, không lọc mục sai lược đồ (ở extraction/llm.py) thì `tests/test_llm_cache.py::test_invalid_entry_is_cache_miss` đỏ; ghi thẳng vào tệp bộ đệm trước khi đổi tên tệp tạm (ở extraction/llm.py) thì `tests/test_llm_cache.py::test_put_leaves_no_partial_file` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T005 [P] [US1] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F07-01 và AC-F07-05 phát lại 77 tin S1 từ tệp bộ đệm khi mọi kết nối mạng bị chặn — backend/tests/test_llm_cache_s1.py (mới) — DoD: test_s1_replay_all_cached_offline (77/77 cached, 0 lời gọi, mã mô hình trong mỗi kết quả, recall P1 không thấp hơn chỉ quy tắc) và test_cached_extract_under_100ms đỏ vì chưa có tệp bộ đệm — bằng chứng: hai kiểm thử vào commit riêng 546f74b (#27), trước tệp bộ đệm. Khi chưa có tệp, test_s1_replay_all_cached_offline bị bỏ qua chứ không đỏ; test_cached_extract_under_100ms dựng bộ đệm trong tmp_path nên xanh ngay (ghi lại, không giấu). Từ 1914888 (#62): 3 passed ở test_llm_cache_s1.py, không còn bỏ qua
- [x] T006 [P] [US1] [GĐ0] [Vai B] [~0.5h] Viết kiểm thử AC-F07-08 nhãn nguồn và mã mô hình trên chi tiết sự vụ, mô hình ghim trên tình trạng hệ thống — backend/tests/test_api.py — DoD: test_incident_detail_has_source_and_model_version xanh (khóa hành vi đã có), test_health_shows_pinned_model đỏ — bằng chứng: hai kiểm thử ở PR #123, test_health_shows_pinned_model đỏ ở db8a8c3. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T007 [US1] [GĐ0] [Vai C] [~1h] Đưa dấu vân tay nội dung lời nhắc và lược đồ vào khóa bộ đệm — backend/src/cuunan/extraction/llm.py — DoD: T003 xanh; test_live_then_cached vẫn xanh; làm trước T010 — bằng chứng: backend/src/cuunan/extraction/llm.py đưa dấu vân tay lời nhắc và lược đồ vào khóa bộ đệm (ghim `extract-v2` = `b9bafe20ddc3e478`); T003 và test_live_then_cached xanh trên `1914888`; có trước T010 (#62 làm nóng bộ đệm trên khóa này); commit 994ceeb; PR #27, đã gộp `ece166c`
- [x] T008 [US1] [GĐ0] [Vai B] [~1h] Bộ đệm coi tệp hỏng và mục sai lược đồ là chưa có, ghi qua tệp tạm rồi đổi tên — backend/src/cuunan/extraction/llm.py — DoD: T004 xanh; cảnh báo ghi qua logging; làm sau T007 (cùng tệp) — bằng chứng: ba kiểm thử của T004 xanh (backend/tests/test_llm_cache.py:50, :151, :192 ở 1914888); JsonCache coi tệp hỏng và mục sai lược đồ là chưa có, chép tệp hỏng sang .corrupt, ghi qua tệp tạm rồi os.replace (backend/src/cuunan/extraction/llm.py:346-390), cảnh báo qua logging (:33); commit 010830a, 5fe6a7f, gộp ở PR #61 f77f49d, sau T007 (994ceeb); CI backend xanh ở f77f49d, c4fa129 và 1914888. T004 chờ Vai A vì kiểm thử vào cùng commit
- [x] T009 [US1] [GĐ0] [Vai B] [~0.5h] Thêm mô hình đang ghim vào tình trạng hệ thống — backend/src/cuunan/api/main.py — DoD: T006 xanh; khóa llm_model đúng contracts/api-health-and-detail.md — bằng chứng: làm ở PR #123 (913b339). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T010 [US1] [GĐ0] [Vai E] [~2h] Làm nóng bộ đệm 77 tin S1 trên laptop demo bằng mô hình ghim, ghi tên và digest, đưa tệp vào kho sau khi Vai A duyệt — data/cache/llm_cache.json (mới) — DoD: T005 xanh trên laptop demo và CI; ollama_model mặc định trong backend/src/cuunan/config.py bằng đúng mô hình đã làm nóng; tệp chỉ chứa kết quả của dữ liệu tổng hợp; bảng R-04 của research.md đã điền — bằng chứng: data/cache/llm_cache.json (77 mục) gộp ở PR #62, đầu nhánh 1914888, CI xanh; trên laptop demo test_llm_cache_s1.py 3 passed và phát lại OFFLINE với cổng Ollama chết cho extraction_sources {"cached": 77}, replay_errors rỗng, p1_recall 1.0 (mô tả PR #62); ollama_model mặc định là qwen3:1.7b; Vai A rà tệp ngày 11/12: đủ trường lược đồ, không có số điện thoại, email hay tên người; bảng R-04 đã điền

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — Một hai tin trực tiếp bằng mô hình cục bộ, đầu ra sai không vào kho [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tin gõ trực tiếp chạy bằng mô hình cục bộ, có lưới an toàn; đầu ra sai không vào kho; mô hình một mình không
làm mất P1 (lỗi an toàn, làm đầu tiên).

**Kiểm thử độc lập**: mô hình giả trả đầu ra dựng sẵn qua cả luồng tiếp nhận; bộ 21 ca bằng mô hình thật trên laptop demo.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T011 [US2] [GĐ0] [Vai C] [~1h] Kiểm thử lưới an toàn bù nhóm trẻ sơ sinh mà mô hình bỏ sót — backend/tests/test_extraction_service.py — bằng chứng: backend/tests/test_extraction_service.py::test_rules_safety_net_adds_newborn_llm_missed
- [x] T012 [US2] [GĐ0] [Vai C] [~1h] Kiểm thử mô hình lỗi thì rơi về quy tắc với nhãn rules — backend/tests/test_extraction_service.py — bằng chứng: backend/tests/test_extraction_service.py::test_llm_failure_falls_back_to_rules
- [x] T013 [US2] [GĐ0] [Vai C] [~0.5h] Kiểm thử phiếu có kiểu cấm trường lạ — backend/tests/test_models.py — bằng chứng: backend/tests/test_models.py::TestExtractedRequest::test_extra_fields_forbidden
- [x] T014 [P] [US2] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F07-11 mô hình một mình không làm mất P1 qua cờ đã an toàn, cờ chia sẻ lại, nước rút hoặc không rõ, số người trống — backend/tests/test_extraction_service.py — DoD: test_llm_cannot_downgrade_life_case tham số hóa 5 ca, gọi triage và kiểm P1; đỏ trên mã hiện tại ở các ca đã an toàn, chia sẻ lại, nước rút — bằng chứng: backend/tests/test_extraction_service.py::test_llm_cannot_downgrade_life_case tham số hóa 5 ca, gọi `triage()` và khẳng định P1; kiểm thử vào cùng commit 6c68fb8 với mã; chạy lại trên mã của commit cha (6c68fb8^): đỏ cả 5 ca (DoD chỉ đòi 3 ca đã an toàn, chia sẻ lại, nước rút); xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T015 [P] [US2] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F07-10 và AC-F07-02 cho đầu ra thừa trường mức ưu tiên, đầu ra sai kiểu và tin có câu lệnh chèn đi hết luồng tiếp nhận — backend/tests/test_center_flow.py — DoD: test_llm_extra_priority_field_falls_back_to_rules và test_prompt_injection_text_does_not_set_priority có nhãn rules và đúng một bản ghi EXTRACT ghi lỗi (khóa hành vi đã có) — bằng chứng: backend/tests/test_center_flow.py::test_llm_extra_priority_field_falls_back_to_rules (3 ca: thừa trường mức, sai kiểu, sai giá trị) và ::test_prompt_injection_text_does_not_set_priority khẳng định nhãn rules và đúng một bản ghi EXTRACT ghi lỗi; khóa hành vi đã có nên xanh cả trên mã 8ac900b^ lẫn `1914888`; commit 8ac900b; PR #27, đã gộp `ece166c`
- [x] T016 [US2] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F07-09 tin không dấu, teencode, tên huyện cũ với mô hình giả bỏ sót nhóm nằm liệt — backend/tests/test_center_flow.py — DoD: test_field_message_live_with_safety_net có nhãn live, người già và nằm liệt, nước dâng và mắc kẹt, xã mới kèm tên cũ, P1 (khóa hành vi đã có); làm sau T015 (cùng tệp) — bằng chứng: backend/tests/test_center_flow.py::test_field_message_live_with_safety_net (ad2df47); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T017 [US2] [GĐ0] [Vai C] [~1.5h] Hợp nhất kết quả mô hình với quy tắc theo chiều an toàn cho cờ đã an toàn, cờ chia sẻ lại, xu hướng nước, số người và trả danh sách bất đồng — backend/src/cuunan/extraction/service.py — DoD: T014 xanh; T016 và backend/tests/test_replay.py::test_s1_scenario_safety_bar vẫn xanh; đúng bảng R-01 của research.md; chỉ sửa khối data hoặc thêm hàm hợp nhất riêng, không đụng lời gọi locate() mà nhánh feat/goong-geo (đang làm) cũng sửa — bằng chứng: backend/src/cuunan/extraction/service.py thêm hàm hợp nhất riêng theo bảng R-01, không đụng lời gọi `locate()`; T014, T016 (test_field_message_live_with_safety_net) và test_s1_scenario_safety_bar xanh trên `1914888`; commit 6c68fb8 (c139dec bổ sung ca người viết đang kẹt); PR #27, đã gộp `ece166c`
- [x] T018 [US2] [GĐ0] [Vai B] [~0.5h] Ghi bất đồng giữa mô hình và quy tắc vào payload bản ghi EXTRACT — backend/src/cuunan/service/center.py — DoD: T014 kiểm thêm khóa disagreements trong payload; test_ledger_has_one_entry_per_transition vẫn xanh; payload không có văn bản tin — Cập nhật 16/12 (Minh): đã có ở commit 3b14200 trên `feat/khung-du-an` (khóa `disagreements` trong payload EXTRACT, kiểm ở `tests/test_extraction_service.py`); chưa vào `main`, nên chưa đánh dấu. Vai A xác nhận khi gộp — bằng chứng: backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T019 [US2] [GĐ0] [Vai E] [~1h] Chạy 21 ca bộ ca tiếp nhận bằng mô hình ghim trên laptop demo và lưu tệp kết quả — eval/results/2026-12-11-mo-hinh-cuc-bo.md (mới) — DoD: tệp có tên mô hình, ngày, số ca đạt bộ chấm, danh sách ca hỏng hoặc rơi về rules, câu "Số trên tập phát triển; không dùng làm kết quả" — Cập nhật 24/12 (Claude, Minh chưa rà): tệp kết quả có tên và digest mô hình, ngày, 16/21 ca đạt, năm ca hỏng và câu bắt buộc; bản ghi không nêu đó có phải laptop demo không (AC-F07-12 còn mở) — bằng chứng: eval/results/2026-12-11-mo-hinh-cuc-bo.md
- [ ] T020 [US2] [GĐ0] [Vai E] [~0.5h] Diễn tập 2 tin gõ trực tiếp trên laptop demo bằng mô hình ghim, ghi thời gian từng tin và thời gian bàn trực đứng — specs/007-typed-extraction/quickstart.md — DoD: tin của AC-F07-09 ra nhãn live và P1; thời gian trả lời và thời gian bàn trực đứng ghi vào bảng R-04 với nhãn Đã đo; báo Vai A để chốt mô hình nếu bàn trực đứng quá lâu — Cập nhật 25/12 (Claude, Minh chưa rà): đã chép số đo ngày 11/12 vào bảng R-04 (4.912 ms và 1.255 ms, hai tin đều `live`, P1; hàng đợi trả lời chậm nhất 10 ms); còn mở vì tệp kết quả không ghi máy chạy và thời gian bàn trực đứng chỉ đo gián tiếp — bằng chứng: eval/results/2026-12-11-mo-hinh-cuc-bo.md

**Điểm dừng**: User Story 2 chạy và kiểm thử được độc lập.

---

## Phase 5: User Story 3 — Không lời gọi ra ngoài khi OFFLINE, số điện thoại không rời máy [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: chứng minh bằng nội dung gửi đi, không chỉ đếm lời gọi.

**Kiểm thử độc lập**: client nước ngoài giả ghi lại văn bản nhận được, chạy qua cả luồng tiếp nhận.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T021 [US3] [GĐ0] [Vai B] [~1h] Kiểm thử không gọi nhà cung cấp nước ngoài khi OFFLINE — backend/tests/test_extraction_service.py — bằng chứng: backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline
- [x] T022 [US3] [GĐ0] [Vai B] [~0.5h] Kiểm thử POL-003 chặn số di động chưa che và cho qua văn bản đã che — backend/tests/policy/test_pol_003_cloud_pii.py — bằng chứng: backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked, backend/tests/policy/test_pol_003_cloud_pii.py::test_masked_text_allowed
- [x] T023 [US3] [GĐ0] [Vai B] [~1h] Viết kiểm thử AC-F07-14 bắt văn bản gửi tới client nước ngoài qua cả luồng tiếp nhận và ca văn bản còn số bị POL-003 chặn — backend/tests/test_llm_providers.py (mới) — DoD: test_cloud_payload_has_no_phone_digits và test_unmasked_text_blocked_falls_back_to_rules xanh trên mã hiện tại (khóa hành vi đã có); không cần gói đám mây tùy chọn — bằng chứng: làm ở PR #128 (test_cloud_payload_has_no_phone_digits, test_unmasked_text_blocked_falls_back_to_rules xanh trên mã hiện có). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

Không có việc cài đặt ở GĐ0: hành vi đã có trong mã (`backend/src/cuunan/extraction/service.py:170-182`); T023 khóa lại.

---

## Phase 6: User Story 4 — Che họ tên và thêm nhà cung cấp mô hình chỉ cho dữ liệu tổng hợp [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: họ tên không rời máy; nhà cung cấp tương thích OpenAI chỉ cho dữ liệu tổng hợp; "cục bộ" xác định theo địa chỉ.

**Kiểm thử độc lập**: lớp vận chuyển giả `httpx.MockTransport` ghi lại nội dung và địa chỉ được gọi.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T024 [US4] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F07-03 nội dung gửi đi không chứa họ tên và số điện thoại, bắt ở lớp vận chuyển giả lập — backend/tests/test_llm_providers.py — DoD: test_cloud_payload_has_no_name_or_phone đỏ cho tới khi có T027 Cập nhật 16/12 (Minh): chưa làm, chờ bộ che tên F06 T019/T020; trong lúc chờ, PR #128 chặn nhà cung cấp nước ngoài khi chưa khai báo dữ liệu tổng hợp. — Cập nhật 24/12 (Claude, Minh chưa rà): bắt ở `httpx.post` giả với hai máy khách (tương thích OpenAI, Ollama mang nhãn `:cloud`), gồm cả lần thử lại và lần chuyển lên mô hình lớn; mã đã có từ F06 T020 nên thử làm hỏng bốn kiểu (không che, gửi bản chưa che sau khi qua luật, luật xét bản khác bản gửi, che cả mô hình cục bộ), kiểm thử đỏ cả bốn — bằng chứng: backend/tests/test_llm_providers.py::test_cloud_payload_has_no_name_or_phone
- [x] T025 [US4] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F07-15 nhà cung cấp tương thích OpenAI đi qua che, POL-003, OFFLINE, bộ đệm và chỉ tạo khi có cờ dữ liệu tổng hợp — backend/tests/test_llm_providers.py — DoD: test_openai_compatible_requires_synthetic_flag, test_openai_compatible_blocked_offline, test_cloud_parse_error_falls_back_to_rules đỏ — bằng chứng: làm ở PR #128, đỏ ở 4d9c5e7. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T026 [US4] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử AC-F07-16 địa chỉ máy chủ không phải máy hay mạng nội bộ bị coi là nước ngoài — backend/tests/test_llm_providers.py — DoD: test_non_local_endpoint_treated_as_foreign đỏ — bằng chứng: làm ở PR #128. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T027 [US4] [GĐ1] [Vai B] [~1.5h] Gọi bộ che họ tên của F06 trước lời gọi ra nước ngoài và trước POL-003 — backend/src/cuunan/extraction/service.py — DoD: T024 xanh; phụ thuộc bộ che tên của F06 (User Story 4 của spec F06) — Cập nhật 24/12 (Claude, Minh chưa rà): `_call` đã gọi `mask_for_external` trước POL-003 và trước khi tính khóa bộ đệm từ F06 T020 (#178); hôm nay thêm bằng chứng và POL-003 chặn cả bản che sót tên (F18 T038) — bằng chứng: backend/tests/test_llm_providers.py::test_cloud_payload_has_no_name_or_phone, backend/tests/test_llm_providers.py::test_local_model_receives_the_unmasked_name
- [x] T028 [US4] [GĐ1] [Vai B] [~3h] Thêm client tương thích OpenAI bằng httpx với đầu ra có cấu trúc, mặc định tắt, chỉ tạo khi có cờ dữ liệu tổng hợp — backend/src/cuunan/extraction/llm.py — DoD: T025 phần nhà cung cấp xanh; thêm cấu hình ở backend/src/cuunan/config.py; không thêm gói mới — bằng chứng: client tương thích OpenAI đã có từ trước; PR #128 thêm cờ cloud_llm_synthetic_only. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T029 [US4] [GĐ1] [Vai B] [~1h] Phân loại nhà cung cấp cục bộ theo địa chỉ máy chủ thay vì theo tên — backend/src/cuunan/extraction/service.py — DoD: T026 xanh; test_cloud_llm_not_called_offline vẫn xanh — bằng chứng: làm ở PR #128 (theo client.cloud); test_cloud_llm_not_called_offline vẫn xanh. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T030 [US4] [GĐ1] [Vai B] [~0.5h] Bắt lỗi phân tích đầu ra của client đám mây để rơi về quy tắc thay vì văng lỗi — backend/src/cuunan/extraction/llm.py — DoD: test_cloud_parse_error_falls_back_to_rules (viết ở T025) xanh — bằng chứng: đã có trong mã; PR #128 khóa bằng test_cloud_parse_error_falls_back_to_rules. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T031 [US4] [GĐ1] [Vai A] [~0.5h] Cập nhật khai báo AI cho nhà cung cấp mới, điều kiện chỉ dữ liệu tổng hợp và thỏa thuận xử lý dữ liệu — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F07 GĐ1, ghi rõ không thêm gói mới — Cập nhật 25/12 (Claude, Minh chưa rà): thêm dòng "F07 GĐ1" ở mục khai báo theo tính năng và sửa điều kiện bật ở mục 4.1; ghi rõ chưa có thỏa thuận xử lý dữ liệu nào và không thêm gói mới — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md
- [x] T051 [US4] [GĐ1] [Vai B] [~2h] Che nốt tên người không có dấu hiệu nào quanh nó: hai chữ đứng trần ("Nguyễn Lan"), viết thường ngoài khung "tên", tin viết hoa cả câu — backend/src/cuunan/policy/pii_patterns.py — DoD: bộ câu có tên và bộ câu chỉ có địa danh (đường, trường, xã, thôn mang tên người) đều đạt; số tin S1, S3 bị che thêm được đo và ghi lại — Cập nhật 30/12 (Luân, Antigravity): đỏ trước ở `55b9ecfc` (`test_t051_bare_lowercase_and_allcaps_names_are_masked`, `test_t051_places_and_plain_rescue_sentences_are_kept`, `test_honorific_with_name_blocked`), xanh sau bản sửa `pii_patterns.py` + `normalize.py` (kèm sửa "cô lập" khỏi bị che nhầm); đo trên S1 (77 tin) và S3 (120 tin): **0 tin bị che thêm** bởi khung tên (S1: 18 tin che tên, bớt 1 lỗi che nhầm "cô lập" ở `S1-0045`; S3: 20 tin che tên; 0 ca trượt POL-003 sau khi che) — Cập nhật 31/12 (Claude, Minh chưa rà): ghép với bản viết song song ở `fix/may-chu-30-12`; mã nền là bản đó, thêm các dạng chỉ bản của Luân bắt được ("tôi là tuấn", "c.hoa", "bé na"), giữ ca kiểm của cả hai; trên 540 tin mới chưa thấy: 220 cụm bị che, 24 nhầm, sót ít nhất 12 tên — bằng chứng: `backend/tests/policy/test_unframed_names.py`, `backend/tests/test_normalize.py::test_t051_bare_lowercase_and_allcaps_names_are_masked`, `backend/tests/test_normalize.py::test_t051_places_and_plain_rescue_sentences_are_kept`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_honorific_with_name_blocked`

---

## Phase 7: User Story 5 — Đo F1 từng trường trên tập giữ riêng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: F1 từng trường và độ chênh khi biến đổi tin, cột mô hình cạnh cột chỉ quy tắc, trên tập giữ riêng của F24.

**Kiểm thử độc lập**: bộ tính F1 trên vài ca tự dựng có đáp án biết trước.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T032 [US5] [GĐ1] [Vai C] [~1h] Viết kiểm thử bộ tính F1 từng trường và bộ sinh biến đổi trên ca tự dựng có đáp án biết trước — backend/tests/test_field_f1.py (mới) — DoD: test_field_f1_known_answers, test_variant_gap_reported, test_variants_are_deterministic đỏ — bằng chứng: đỏ trước ở 6fb78b22, #180; backend/tests/test_field_f1.py

### Cài đặt

- [x] T033 [US5] [GĐ1] [Vai C] [~2h] Viết bộ tính F1 từng trường và độ chênh, có cột mô hình và cột chỉ quy tắc — backend/src/cuunan/replay/field_f1.py (mới) — DoD: test_field_f1_known_answers và test_variant_gap_reported xanh — bằng chứng: 6ea4b0cf, #180; test_field_f1_known_answers, test_variant_gap_reported
- [ ] T034 [US5] [GĐ1] [Vai E] [~3h] Gán đáp án từng trường cho 21 ca phát triển và gửi định dạng nhãn cho tập giữ riêng của F24 — eval/cases/tiep-nhan.yaml — DoD: mỗi ca có đáp án cho 7 trường; người gán thứ hai rà ít nhất 5 ca — Cập nhật 24/12 (Claude, Minh chưa rà): còn mở; ca 01–21 đã có đáp án 7 trường do AI đề xuất và định dạng nhãn đã ghi, còn thiếu người gán thứ hai rà ít nhất 5 ca (nên đọc trước 04, 08, 12, 14, 15) — bằng chứng: eval/cases/tiep-nhan.yaml, eval/cases/datasheet.md, backend/tests/test_field_f1.py
- [x] T035 [US5] [GĐ1] [Vai E] [~2h] Viết bộ sinh bản biến đổi tất định (bỏ dấu, teencode, tên xã cũ) cho tập giữ riêng — backend/src/cuunan/replay/variants.py (mới) — DoD: test_variants_are_deterministic xanh — bằng chứng: 6ea4b0cf, #180; test_variants_are_deterministic
- [ ] T036 [US5] [GĐ1] [Vai C] [~2h] Chạy một lần đo F1 từng trường và độ chênh trên tập giữ riêng, ghi bảng kết quả có cột chỉ quy tắc — eval/results/f07-f1-tap-giu-rieng.md (mới) — DoD: bảng có F1 từng trường, độ chênh, danh sách ca đổi kết quả, tên mô hình, ngày, nhãn Đã đo — Cập nhật 25/12 (Claude, Minh chưa rà): đã có lệnh đo độ bền theo bốn cách gõ và số trên S1, S3, tập phát triển (research R-09); còn mở vì lần đo trên tập giữ riêng chỉ chạy một lần sau khi chốt luật, và cột mô hình cần Ollama — bằng chứng: eval/robustness.py, backend/tests/test_robustness.py — Cập nhật 02/01/2027 (Claude, Minh chưa rà): đã có cột chỉ quy tắc ở eval/results/f07-f1-tap-giu-rieng.md; còn mở vì chưa có cột mô hình, độ chênh và danh sách ca đổi kết quả
- [x] T052 [US5] [GĐ1] [Vai B] [~4h] Đọc ca cấp cứu kể bằng lời thường ngày: cấp cứu y tế, người dưới nước, xe chìm, bị vùi, cháy có người; bỏ chuyện năm cũ và ca đã xong; dấu hiệu chưa rõ thì sang người trực — backend/src/cuunan/extraction/{medical,in_danger,settled}.py (mới), rules.py, scenes.py; eval/emergency_reading.py (mới), eval/cases/doc-cap-cuu.yaml (mới) — DoD: test_development_set_keeps_its_level, test_an_emergency_in_everyday_words_is_p1 xanh; tập viết mới chấm một lần có số trước và sau — Cập nhật 25/12 (Claude, Minh chưa rà): xong; số đo ở research R-10 — bằng chứng: backend/tests/test_everyday_emergencies.py
- [x] T053 [US5] [GĐ1] [Vai B] [~3h] Người đọc thứ hai: bộ phân loại chữ chạy tại chỗ, chỉ được đưa tin P3 sang người trực, mặc định tắt — backend/src/cuunan/extraction/second_reader.py (mới), triage/scoring.py; eval/train_second_reader.py (mới) — DoD: test_an_alarm_only_ever_moves_p3_and_only_towards_a_person, test_stored_weights_come_from_the_declared_training_set xanh — Cập nhật 25/12 (Claude, Minh chưa rà): xong; Vai A cho bật ở Chung kết ngày 25/12/2026 — bằng chứng: backend/tests/test_second_reader.py
- [x] T054 [US5] [GĐ1] [Vai B] [~3h] Đọc số người kể theo quan hệ và cộng nhiều nhóm, vì bộ đề xuất đội giữ chỗ theo số này và chỉ giữ một chỗ khi chưa rõ — backend/src/cuunan/extraction/headcount.py (mới), rules.py — DoD: test_headcount.py đỏ trước, xanh sau; S1, S3, S5 không đổi mức nào — Cập nhật 25/12 (Claude, Minh chưa rà): xong; 23 ca đỏ trước khi viết; số đo ở research R-11 — bằng chứng: backend/tests/test_headcount.py
- [x] T055 [US5] [GĐ1] [Vai B] [~4h] Đọc tin hết thuốc: thuốc sống còn là P1, thuốc khác là P2, đã có thuốc lại thì thôi, không chắc thì sang người trực — backend/src/cuunan/extraction/{medicine,drugs}.py (mới), settled.py, needs.py, medical.py, rules.py; eval/cases/{het-thuoc,bo-qua}.yaml (mới) — DoD: test_medicine.py đỏ trước, xanh sau; tắt lần lượt từng luật thì có ca đỏ; các tập viết mới chấm một lần, có số trước và sau — Cập nhật 31/12 (Claude, Minh chưa rà): xong, kèm sửa luật bỏ qua nuốt ca thật; bốn tập chấm một lần, số đo ở research R-12 — bằng chứng: backend/tests/test_medicine.py, backend/tests/test_skip_rules.py

---

## Phase 8: User Story 6 — Cổng mô hình bền: thử lại, chuyển người xem, mô hình nhỏ và lớn, nguồn gốc từng trường [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: phương án C cho đầu ra sai; chuyển mô hình lớn chỉ ở ONLINE; không treo bàn trực khi mô hình chậm; nguồn gốc
từng trường; gợi ý địa chỉ phải có căn cứ.

**Kiểm thử độc lập**: mô hình giả lỗi theo kịch bản, mô hình giả chậm, mô hình giả trả giá trị không có căn cứ.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T037 [US6] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F07-18 thử lại tối đa 2 lần rồi trả tín hiệu cần người xem — backend/tests/test_extraction_service.py — DoD: test_invalid_output_retried_twice_then_review_signal đỏ — bằng chứng: backend/tests/test_needs_review.py::test_two_retries_then_needs_review (tên khác với DoD, đủ các vế của AC-F07-18; mã ở T041)
- [x] T038 [US6] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử AC-F07-19 chỉ chuyển lên mô hình lớn ở ONLINE — backend/tests/test_extraction_service.py — DoD: test_escalates_to_large_only_online xanh (khóa hành vi đã có); làm sau T037 (cùng tệp) — bằng chứng: backend/tests/test_llm_cache_s1.py::test_escalates_to_large_only_online (08b01a3); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T039 [P] [US6] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F07-20 luồng sự kiện và thao tác duyệt không bị chặn khi mô hình chậm 5 giây — backend/tests/test_center_flow.py — DoD: test_console_not_blocked_by_slow_llm chạy ingest với mô hình giả chậm ở một luồng, đo store.events_since() và center.review() ở luồng khác ≤ 1 s, đỏ trên mã hiện tại (không chỉ đo center.queue() vì hàm này không lấy khóa) — bằng chứng: làm ở PR #128; xanh ngay vì T043 đã có từ audit r4, đặt lại trích xuất vào trong khóa thì đỏ (5,03 s). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T040 [US6] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F07-21 và AC-F07-22 nguồn gốc từng trường và đoạn địa chỉ không có căn cứ — backend/tests/test_extraction_service.py — DoD: test_model_only_value_flagged, test_ungrounded_address_hint_dropped đỏ; làm sau T038 (cùng tệp) — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: không còn giá trị nào bị đánh dấu là chỉ mô hình nói (ở extraction/grounding.py) thì `tests/test_extraction_service.py::test_model_only_value_flagged` đỏ; nguồn của trường luôn ghi là cả hai bên (ở extraction/service.py) thì `tests/test_extraction_service.py::test_model_only_value_flagged` đỏ; không kiểm đoạn địa chỉ mô hình chép có trong tin hay không (ở extraction/service.py) thì `tests/test_extraction_service.py::test_ungrounded_address_hint_dropped` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T041 [US6] [GĐ1] [Vai C] [~2h] Thử lại tối đa 2 lần và trả tín hiệu cần người xem cho supervisor theo phương án C — backend/src/cuunan/extraction/service.py — DoD: T037 xanh; F03 đọc tín hiệu (phối hợp PR #7) — bằng chứng: backend/tests/test_needs_review.py::test_two_retries_then_needs_review, backend/tests/test_needs_review.py::test_retry_that_works_leaves_no_item; backend/src/cuunan/extraction/service.py:392; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T042 [US6] [GĐ1] [Vai E] [~1h] Báo tỷ lệ tin chuyển lên mô hình lớn trong báo cáo phát lại — backend/src/cuunan/replay/cli.py — DoD: T038 xanh; báo cáo JSON có escalation_rate — bằng chứng: backend/tests/test_llm_cache_s1.py::test_escalates_to_large_only_online; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T043 [US6] [GĐ1] [Vai B] [~3h] Gọi mô hình ngoài khóa kho sự vụ trong luồng tiếp nhận, phối hợp F03 — backend/src/cuunan/service/center.py — DoD: T039 xanh; test_ledger_has_one_entry_per_transition vẫn xanh — bằng chứng: đã có trong mã từ audit r4 (center.ingest chặng 2 ngoài khóa); PR #128 khóa bằng test_console_not_blocked_by_slow_llm. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T044 [US6] [GĐ1] [Vai C] [~2h] Ghi nguồn gốc từng trường và đánh dấu giá trị chỉ do mô hình — backend/src/cuunan/extraction/service.py — DoD: test_model_only_value_flagged xanh; payload EXTRACT có provenance chỉ gồm tên trường và nguồn — bằng chứng: backend/tests/test_extraction_service.py::test_model_only_value_flagged (fd9f81a); xanh trên CI của feat/khung-du-an ở 9a32c5b; dấu trên giao diện là T045 (Vai D), chưa làm
- [x] T045 [US6] [GĐ1] [Vai D] [~2h] Hiện nguồn gốc trường và dấu chỉ do mô hình trên chi tiết sự vụ — web/src/components/console/incident-detail.tsx — DoD: web/e2e/smoke.spec.ts có bước kiểm dấu; chuỗi tiếng Việt có dấu; phối hợp F12 — bằng chứng: `web/e2e/smoke.spec.ts` (máy chủ thật, 02/01/2027); `web/test/provenance.test.mjs`
- [x] T046 [US6] [GĐ1] [Vai C] [~1h] Bỏ đoạn địa chỉ mô hình chép ra khi không có căn cứ trong văn bản tin trước khi định vị — backend/src/cuunan/extraction/service.py — DoD: test_ungrounded_address_hint_dropped xanh; chỉ bỏ đoạn do mô hình chép ra, giữ ô địa chỉ người dân gõ (msg.address_hint của nhánh feat/goong-geo); làm sau khi nhánh đó gộp — bằng chứng: backend/tests/test_extraction_service.py::test_ungrounded_address_hint_dropped (fd9f81a); xanh trên CI của feat/khung-du-an ở 9a32c5b; nhánh feat/goong-geo (PR #16) chưa gộp nên chưa có ô địa chỉ gõ tay; khi gộp phải giữ ô đó ngoài phép lọc
- [x] T047 [US6] [GĐ1] [Vai E] [~0.5h] Sửa cờ làm nóng bộ đệm của trình phát lại đang khai mà không có tác dụng — backend/src/cuunan/replay/cli.py — DoD: test_warm_cache_flag_requires_provider trong backend/tests/test_llm_cache_s1.py xanh — bằng chứng: backend/tests/test_llm_cache_s1.py::test_warm_cache_flag_requires_provider (08b01a3); xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T048 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo AI cho F07 GĐ0, mô hình dùng làm nóng bộ đệm và giấy phép trọng số mô hình — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F07 ghi mô hình và digest, giấy phép đối chiếu thẻ mô hình, không thêm gói mới — Cập nhật 23/12 (Claude, Minh chưa rà): mục 4.1 ghi `qwen3:1.7b`, digest và Apache-2.0; thẻ mô hình Qwen/Qwen3-1.7B trên Hugging Face ghi cùng giấy phép (đối chiếu 23/12, bản `70d244cc`) — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T049 [GĐ0] [Vai E] [~1h] Chạy kiểm chứng quickstart ở chế độ OFFLINE trên laptop demo, rút mạng — specs/007-typed-extraction/quickstart.md — DoD: bước 1 và 4 đạt; tình trạng hệ thống hiện đúng mô hình đã làm nóng và số mục khớp R-04
- [x] T050 [GĐ0] [Vai C] [~0.5h] Cập nhật mục Hiện trạng của spec sau khối GĐ0 — specs/007-typed-extraction/spec.md — DoD: mỗi AC đổi trạng thái có bằng chứng kiểm thử; python tools/check_specs.py --strict specs/007-typed-extraction không lỗi — Cập nhật 23/12 (Claude, Minh chưa rà): 14 dòng đối chiếu lại, mọi kiểm thử được trích chạy lại đều xanh — bằng chứng: spec.md mục Hiện trạng

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự làm: lỗi an toàn trước, rồi khóa bộ đệm, làm nóng S1, kiểm thử S1, sau cùng là các kiểm thử khóa hành vi.

- T018 · Vai B · ~0.5h · bất đồng vào bản ghi EXTRACT
- T004 · Vai B · ~1h · kiểm thử bộ đệm hỏng
- T008 · Vai B · ~1h · bộ đệm bền, ghi nguyên tử
- T001 · Vai E · ~0.5h · mốc phát lại chỉ quy tắc
- T005 · Vai C · ~1h · kiểm thử 77 tin S1 cached khi chặn mạng
- T010 · Vai E · ~2h · làm nóng và đưa tệp bộ đệm S1 vào kho (Vai A duyệt)
- T006 · Vai B · ~0.5h · kiểm thử nhãn nguồn và mô hình ghim
- T009 · Vai B · ~0.5h · mô hình ghim trên tình trạng hệ thống
- T023 · Vai B · ~1h · kiểm thử nội dung gửi đi không có số
- T016 · Vai E · ~0.5h · kiểm thử tin thực địa với lưới an toàn
- T019 · Vai E · ~1h · 21 ca bằng mô hình ghim
- T020 · Vai E · ~0.5h · diễn tập 2 tin trực tiếp, đo thời gian bàn trực đứng
- T048 · Vai A · ~0.5h · khai báo AI
- T049 · Vai E · ~1h · quickstart OFFLINE
- T050 · Vai C · ~0.5h · cập nhật Hiện trạng

Nếu thiếu giờ: T015, T016 (khóa hành vi đã có) được đổi nhãn sang [GĐ1] và chuyển khối. T003 và T007 chỉ được hoãn nếu Vai
A chấp nhận cam kết "không sửa lời nhắc hay lược đồ sau khi làm nóng" (ghi vào R-04); khi làm ở GĐ1 thì phải làm nóng lại.
T014, T017, T010, T005 không được hoãn.

### GĐ1 (13/12 → 07/01)

- T024 · Vai B · ~1h · kiểm thử che họ tên và số
- T025 · Vai B · ~1h · kiểm thử client tương thích OpenAI
- T026 · Vai B · ~0.5h · kiểm thử phân loại cục bộ theo địa chỉ
- T027 · Vai B · ~1.5h · gọi bộ che họ tên của F06
- T028 · Vai B · ~3h · client tương thích OpenAI
- T029 · Vai B · ~1h · phân loại cục bộ theo địa chỉ
- T030 · Vai B · ~0.5h · bắt lỗi phân tích client đám mây
- T031 · Vai A · ~0.5h · khai báo AI cho nhà cung cấp mới
- T032 · Vai C · ~1h · kiểm thử F1 từng trường
- T033 · Vai C · ~2h · bộ tính F1 từng trường
- T034 · Vai E · ~3h · đáp án từng trường
- T035 · Vai E · ~2h · bộ sinh biến đổi
- T036 · Vai C · ~2h · đo trên tập giữ riêng
- T037 · Vai C · ~1h · kiểm thử thử lại và tín hiệu cần người xem
- T038 · Vai C · ~0.5h · kiểm thử chuyển mô hình lớn
- T039 · Vai B · ~1h · kiểm thử không chặn bàn trực
- T040 · Vai C · ~1h · kiểm thử nguồn gốc và địa chỉ có căn cứ
- T041 · Vai C · ~2h · thử lại và tín hiệu cần người xem
- T042 · Vai E · ~1h · tỷ lệ chuyển mô hình lớn
- T043 · Vai B · ~3h · gọi mô hình ngoài khóa kho
- T044 · Vai C · ~2h · nguồn gốc từng trường
- T045 · Vai D · ~2h · hiện nguồn gốc trên bàn trực
- T046 · Vai C · ~1h · bỏ gợi ý địa chỉ không có căn cứ
- T047 · Vai E · ~0.5h · sửa cờ làm nóng bộ đệm
- T051 · Vai B · ~2h · che nốt tên không có dấu hiệu

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F07-01 | `backend/tests/test_llm_cache_s1.py::test_cached_extract_under_100ms`; `backend/tests/test_extraction_service.py::test_live_then_cached` | T002, T005, T010 |
| AC-F07-02 | `backend/tests/test_extraction_service.py::test_llm_failure_falls_back_to_rules`; `backend/tests/test_center_flow.py::test_llm_extra_priority_field_falls_back_to_rules` | T012, T015, T041 |
| AC-F07-03 | `backend/tests/test_llm_providers.py::test_cloud_payload_has_no_name_or_phone`; `backend/tests/test_normalize.py::test_names_seen_only_by_the_frame_are_masked` | T024, T027, T051 |
| AC-F07-04 | `backend/tests/test_field_f1.py::test_field_f1_known_answers` | T032, T033, T034, T036 |
| AC-F07-05 | `backend/tests/test_llm_cache_s1.py::test_s1_replay_all_cached_offline` | T001, T005, T010 |
| AC-F07-06 | `backend/tests/test_extraction_service.py::test_cache_key_changes_with_prompt_or_schema` | T003, T007 |
| AC-F07-07 | `backend/tests/test_llm_cache.py::test_truncated_cache_file_starts_empty_with_warning` | T004, T008 |
| AC-F07-08 | `backend/tests/test_api.py::test_health_shows_pinned_model` | T006, T009 |
| AC-F07-09 | `backend/tests/test_center_flow.py::test_field_message_live_with_safety_net` | T016, T017, T020 |
| AC-F07-10 | `backend/tests/test_center_flow.py::test_prompt_injection_text_does_not_set_priority`; `backend/tests/test_models.py::TestExtractedRequest::test_extra_fields_forbidden` | T013, T015 |
| AC-F07-11 | `backend/tests/test_extraction_service.py::test_llm_cannot_downgrade_life_case` | T014, T017, T018 |
| AC-F07-12 | `eval/cases/tiep-nhan.yaml#02` (cột Ollama của `eval/promptfooconfig.yaml`) | T019 |
| AC-F07-13 | `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` | T021 |
| AC-F07-14 | `backend/tests/test_llm_providers.py::test_cloud_payload_has_no_phone_digits`; `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked` | T022, T023 |
| AC-F07-15 | `backend/tests/test_llm_providers.py::test_openai_compatible_requires_synthetic_flag` | T025, T028, T030 |
| AC-F07-16 | `backend/tests/test_llm_providers.py::test_non_local_endpoint_treated_as_foreign` | T026, T029 |
| AC-F07-17 | `backend/tests/test_field_f1.py::test_variant_gap_reported` | T032, T035, T036 |
| AC-F07-18 | `backend/tests/test_extraction_service.py::test_invalid_output_retried_twice_then_review_signal` | T037, T041 |
| AC-F07-19 | `backend/tests/test_extraction_service.py::test_escalates_to_large_only_online` | T038, T042 |
| AC-F07-20 | `backend/tests/test_center_flow.py::test_console_not_blocked_by_slow_llm` | T020, T039, T043 |
| AC-F07-21 | `backend/tests/test_extraction_service.py::test_model_only_value_flagged`; `web/e2e/smoke.spec.ts` | T040, T044, T045 |
| AC-F07-22 | `backend/tests/test_extraction_service.py::test_ungrounded_address_hint_dropped` | T040, T046 |
| AC-F07-23 | `backend/tests/test_everyday_emergencies.py::test_development_set_keeps_its_level` | T052 |
| AC-F07-24 | `backend/tests/test_second_reader.py::test_an_alarm_only_ever_moves_p3_and_only_towards_a_person` | T053 |
| AC-F07-25 | `backend/tests/test_headcount.py::test_people_are_counted_as_said`; `backend/tests/test_headcount.py::test_a_count_nobody_gave_stays_unknown` | T054 |
| AC-F07-26 | `backend/tests/test_medicine.py::test_each_way_of_saying_it_is_read_as_meant`; `backend/tests/test_medicine.py::test_the_development_set_keeps_its_level` | T055 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1**: T001 chạy trước T010 để có mốc so sánh.
- **User Story 1**: T007 phải xong trước T010 (khóa đổi thì bộ đệm cũ mất); T008 sau T007 (cùng tệp); T010 cần laptop demo có
  mô hình ghim và Vai A duyệt tệp.
- **User Story 2**: T014 → T017 → T018; T017 không chặn T010 (bộ đệm lưu `LlmFields` trước bước hợp nhất) nhưng phải xong
  trước T019, T020. F06 (dạng đã gấp) và F08 (định vị) đã có trong mã.
- **User Story 3**: không phụ thuộc việc khác.
- **User Story 4**: T027 phụ thuộc bộ che họ tên của F06 (GĐ1); T028 trước T030.
- **User Story 5**: T034 và tập giữ riêng của F24 trước T036.
- **User Story 6**: T041 phối hợp F03 (PR #7, câu hỏi 1); T043 phối hợp F03 (spec F03 chưa có tiêu chí không chặn bàn trực; AC-F07-20 do F07 đặt); T046 sau khi
  nhánh tích hợp địa chỉ trực tuyến gộp hoặc có phối hợp; T045 phối hợp F12.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
T003 (test_extraction_service.py), T004 (test_llm_cache.py), T005 (test_llm_cache_s1.py), T006 (test_api.py) khác tệp, chạy cùng lúc được.
T014 (test_extraction_service.py) và T015 (test_center_flow.py) chạy cùng lúc được.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự ở trên, mỗi việc ≤ 4h, commit nhỏ. Lỗi an toàn (T014, T017) làm đầu tiên.
2. Máy phát triển thiếu bộ nhớ: T010, T019, T020, T049 làm trên laptop demo; kiểm thử chạy trong CI.
3. Sau 12/12: làm khối GĐ1 theo kế hoạch bốn tuần (báo cáo mục 10.2), ưu tiên T041 và T043 cùng F03.
4. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Chạy `python tools/check_specs.py --strict specs/007-typed-extraction` trước khi mở pull request.

---
description: "Danh sách việc của F42 — Trợ lý đồng hành phía người dân"
---

# Tasks: F42 — Trợ lý đồng hành phía người dân

**Đầu vào (Input)**: `specs/042-citizen-companion/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo `docs/tong-the/06-phan-cong.md`: Hiếu Nguyễn, hỗ trợ Luân. Vai và giờ là đề xuất; Vai A
phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F42 ở commit 8f7b37a, nên không có việc `[x]`.

**Đối chiếu mã**: commit `8f7b37a` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi tin, câu hỏi, hộ, người thân và số liên lạc trong kiểm thử là tổng hợp, trừ cây đơn vị hành
  chính; số liên lạc trong dải `0900000xxx`.
- Kiểm thử của `backend/tests/companion/` dùng mô hình ngôn ngữ giả (đầu ra ghi sẵn theo câu và thứ tự danh sách), đồng hồ tiêm vào, kho trong
  bộ nhớ; mọi socket ra ngoài bị chặn. Kiểm thử giao diện chạy Playwright với máy chủ giả và `context.setOffline`.
- Mọi việc đều ở GĐ2+. Đợt 1 là GĐ2 (thí điểm một xã); đợt 2 là GĐ3 (ứng dụng tùy chọn, cảm biến); đợt 3 là GĐ4 (chuyển tin qua máy gần), xem
  "Lịch theo mốc".

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: gửi điểm chạm, chốt người duyệt, soạn nội dung mẫu, mở dòng đánh giá tác động trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~1.5h] Gửi điểm chạm cho chủ F02, F05, F11, F12, F16, F18, F24, F26, F27, F28, F29, F35, F38 (câu hỏi Q4 đến Q12) trên PR của từng spec, kèm đường dẫn data-model.md mục 3 và mục 7 — specs/042-citizen-companion/research.md — DoD: mỗi câu hỏi có đường dẫn bình luận trong bảng câu hỏi
- [ ] T002 [GĐ2+] [Vai A] [~0.5h] Chốt người giữ vai `duyet_noi_dung` và người có chuyên môn y tế nhận duyệt mẫu y tế (câu hỏi Q1, Q3) — specs/042-citizen-companion/research.md — DoD: bảng câu hỏi ghi tên và ngày nhận lời
- [ ] T003 [GĐ2+] [Vai A] [~4h] Soạn 24 mẫu `huong_dan` nháp từ tài liệu kỹ năng ứng phó công khai (research.md R-06), mỗi mẫu có `source`, `match`, `summary`, bản có dấu và không dấu — data/reference/companion/templates.yaml, data/reference/companion/sources.md — DoD: 24 khối trạng thái `nhap`, mỗi khối có nguồn ghi trong `sources.md`
- [ ] T004 [GĐ2+] [Vai A] [~3h] Soạn mẫu `y_te` (hai biến thể), `nguy_hiem`, `chuyen_can_bo` ("Cán bộ sẽ xem"), `vong_nguoi_than` (mã xác minh, lời mời, xác nhận, hủy, danh sách, mã sai, hết hạn), `trang_thai_nguoi_than` (ba mẫu của research.md R-12) — data/reference/companion/templates.yaml — DoD: đủ các mã nêu trong contracts/companion-router.md và contracts/relative-circle.md, trạng thái `nhap`
- [ ] T005 [GĐ2+] [Vai A] [~1h] Thêm hai dòng mục đích của research.md R-21 (vòng người thân, ứng dụng tùy chọn) vào đánh giá tác động, trạng thái "chưa duyệt" (câu hỏi Q10) — docs/minh-bach/dpia.md — DoD: hai dòng có mục đích, cơ sở, dữ liệu, thời hạn
- [ ] T006 [GĐ2+] [Vai B] [~1.5h] Kiểm tính năng SOS của Zalo trên ứng dụng thật, viết mẫu `DONG_HANH_ZALO_SOS` chỉ dẫn người dân dùng nó để báo bạn bè (câu hỏi Q13) — data/reference/companion/templates.yaml — DoD: mẫu khớp ứng dụng thật, `sources.md` ghi ngày kiểm và phiên bản Zalo
- [ ] T007 [GĐ2+] [Vai D] [~1h] Thêm `@serwist/turbopack`, `serwist` 9.6.0 (MIT), `idb` 8.0.4 (ISC) — web/package.json, web/pnpm-lock.yaml — DoD: `pnpm install` xong; `python tools/check_licenses.py` xanh

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, kho, danh mục, luật tin đồng hành và các điểm chạm ở tính năng khác. Chưa story nào bắt đầu trước khi phase này xong.

### Kiểm thử

- [ ] T008 [P] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): mọi hợp đồng của data-model.md mục 2 từ chối khóa lạ; `text_masked` có dáng số điện thoại bị từ chối; `CompanionSelection.code` ngoài tập bị từ chối; `RelativeSubscription` thiếu `reason` khi `can_bo_ghi` bị từ chối — backend/tests/companion/test_models.py — DoD: `test_models_reject_unknown_keys`, `test_question_text_has_no_phone`, `test_selection_code_must_be_usable`, `test_officer_consent_fields_required` đỏ
- [ ] T009 [P] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): mỗi mã lỗi ở contracts/companion-catalog.md mục 2 có một ca; tệp danh mục thật không lỗi — backend/tests/companion/test_catalog.py — DoD: `test_catalog_error_codes`, `test_medical_forbidden_words`, `test_repo_catalog_is_valid` đỏ
- [ ] T010 [P] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ) cho bảng ở contracts/companion-router.md mục 6 — backend/tests/policy/test_pol_tin_dong_hanh.py — DoD: `test_blocks_without_inbound_or_subscription`, `test_allows_reply_within_window`, `test_allows_active_subscription_only`, `test_relative_admin_needs_verified_request` đỏ
- [ ] T011 [P] [GĐ2+] [Vai E] [~0.5h] Viết kiểm thử (đỏ): gói `cuunan.companion` không nhập `cuunan.dispatch` và không nhập bộ gọi mô hình đám mây của F07 — backend/tests/companion/test_arch.py — DoD: `test_companion_imports_no_dispatch_no_cloud` đỏ (gói chưa có)

### Cài đặt

- [ ] T012 [GĐ2+] [Vai B] [~1h] Tạo gói và các khóa `CUUNAN_COMPANION_*`, `CUUNAN_RELATIVES_*`, `CUUNAN_DEVICE_*`, `CUUNAN_RELAY_*` của data-model.md mục 8, mặc định tắt — backend/src/cuunan/companion/__init__.py, backend/src/cuunan/config.py, backend/env.example — DoD: `test_companion_imports_no_dispatch_no_cloud` xanh; khóa đọc được
- [ ] T013 [GĐ2+] [Vai C] [~3h] Các hợp đồng của data-model.md mục 2 kế thừa `Strict`, validator như bảng — backend/src/cuunan/companion/models.py — DoD: T008 xanh
- [ ] T014 [GĐ2+] [Vai B] [~2.5h] Giao diện `CompanionStore` (câu hỏi, mục hàng, tỷ lệ, đăng ký, xác minh, thiết bị, tín hiệu, phong bì, gói) và bản trong bộ nhớ, giao dịch giả cho kiểm thử — backend/src/cuunan/companion/store.py — DoD: kiểm thử khói của kho xanh
- [ ] T015 [GĐ2+] [Vai B] [~3h] Thêm `composed_at`, `companion_life_sign` vào `RawMessage`; cổng nhận `update_id` cho kênh web; phát `message.accepted` sau khi ghi (thay đổi ở F05, câu hỏi Q4) — backend/src/cuunan/domain/models.py, backend/src/cuunan/service/center.py, backend/src/cuunan/intake/worker.py — DoD: kiểm thử của F05 vẫn xanh; sự kiện phát đúng một lần mỗi tin mới
- [ ] T016 [GĐ2+] [Vai B] [~3h] Bộ nạp mẫu của F16 đọc `data/reference/companion/templates.yaml` thành `MessageTemplate` có khối `companion`; tin xác nhận có đường dẫn `/dong-hanh/<mã>?k=<khóa>` với khóa trang băm theo phiếu (thay đổi ở F16, câu hỏi Q5) — backend/src/cuunan/comms/templates.py, backend/src/cuunan/comms/models.py — DoD: kiểm thử của F16 vẫn xanh; mẫu đồng hành nạp được
- [ ] T017 [GĐ2+] [Vai B] [~2h] `ReplyRouter.parse` nhận `dong_y(code)`, `huy_theo_doi`, `ds_theo_doi`; `LastSeen.source` thêm `nguoi_than`, `thiet_bi`, thêm `household_id`, `contact_method` (thay đổi ở F16) — backend/src/cuunan/comms/replies.py, backend/src/cuunan/comms/models.py — DoD: `parse("DONG Y 4821")` trả `dong_y("4821")`; kiểm thử của F16 vẫn xanh
- [ ] T018 [GĐ2+] [Vai B] [~1.5h] `StatusSource` thêm `thiet_bi`; sổ hộ hiện `LastSeen` nguồn `nguoi_than` như bằng chứng (thay đổi ở F38, câu hỏi Q7) — backend/src/cuunan/households/models.py, backend/src/cuunan/households/review.py — DoD: kiểm thử của F38 vẫn xanh; hàng rà soát nhận `mat_lien_lac` nguồn `thiet_bi`; ba điều kiện của chủ F38 (research.md R-18) có kiểm thử: (1) nguồn `thiet_bi` chỉ ghi `mat_lien_lac`, và chỉ khi hộ đang `chua_ro` hoặc `o_lai_an_toan`, không đổi `da_so_tan` (tiêu chí 15 của F38), `da_kiem_tra`, và hộ đang có sự vụ mở vẫn giữ `can_ho_tro`; (2) đăng ký người thân gắn với hộ chỉ khi khóa liên lạc trùng **đúng một** hộ (như FR-011 của F38), không chắc thì không gắn, hàng rà soát không hiện hộ có người theo dõi hay không; (3) "lần cuối thấy" của người thân là bằng chứng mềm chưa xác minh: chi tiết hộ chỉ hiện giờ và cách liên lạc, ghi "người thân báo", không hiện ghi chú (tiêu chí 08 của F38), **không** đổi trạng thái, không vào tập "đã rõ" của độ phủ, không đặt lại số phút im lặng, và tin kể lại không làm hộ im lặng tụt xuống hàng rà soát (FR-002)
- [ ] T019 [GĐ2+] [Vai C] [~1h] Hàm `life_rules_hit(findings, incident)` bọc `LIFE_RULES`, không đổi luật (thay đổi ở F11, câu hỏi Q11) — backend/src/cuunan/triage/scoring.py — DoD: với mọi sự vụ của S1, hàm trả đúng các luật mà `triage` dùng cho sàn P1
- [ ] T020 [GĐ2+] [Vai B] [~1h] Thêm các loại bản ghi của data-model.md mục 7 vào bảng loại bản ghi (câu hỏi Q9) — docs/tong-the/02-kien-truc.md, backend/src/cuunan/ledger/ledger.py — DoD: bảng có đủ dòng; ghi một bản ghi `COMPANION:ANSWERED` mẫu kiểm chuỗi đúng
- [ ] T021 [GĐ2+] [Vai B] [~1h] Dòng quyền theo contracts/companion-api.md mục 3 (thay đổi ở F26, câu hỏi Q8) — backend/src/cuunan/auth/permissions.py — DoD: `require("companion.queue.answer")` cho `truc_xa`, từ chối `duyet_noi_dung`; "có (chỉ mẫu `y_te`)" của vai `y_te` là điều kiện theo loại mẫu mà bảng quyền F26 không kiểm (F26 chỉ kiểm theo vai): hàm duyệt và thu hồi mẫu của F42 tự kiểm loại mẫu, vai `y_te` trên mẫu khác `y_te` bị từ chối kèm lý do "loại mẫu" ở `AUTH:TU_CHOI`, có kiểm thử
- [ ] T022 [GĐ2+] [Vai C] [~2h] Nạp, chuẩn hóa `match`, tính tập dùng được theo xã, đợt, hạn — backend/src/cuunan/companion/catalog.py — DoD: `test_repo_catalog_is_valid` nạp được
- [ ] T023 [GĐ2+] [Vai C] [~2.5h] Validator của contracts/companion-catalog.md mục 2; danh sách từ chủ đề y tế và chữ cấm — backend/src/cuunan/companion/catalog.py, backend/src/cuunan/companion/medical.py — DoD: T009 xanh
- [ ] T024 [GĐ2+] [Vai B] [~1h] Lệnh `cuunan-companion catalog check`, `guide build` — backend/src/cuunan/companion/cli.py, backend/pyproject.toml — DoD: `uv run cuunan-companion catalog check` trả 0 với tệp thật
- [ ] T025 [GĐ2+] [Vai B] [~2.5h] Luật `pol_tin_dong_hanh` (tên tạm) với giao diện chỉ đọc `CompanionLookup`, chạy sau POL-002 (câu hỏi Q6) — backend/src/cuunan/policy/rules/pol_tin_dong_hanh.py, backend/src/cuunan/policy/engine.py — DoD: T010 xanh

---

## Phase 3: User Story 1 — Hỏi gì cũng nhận nguyên văn một mẫu đã duyệt [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bộ trả lời chạy song song với cổng, chọn mẫu bằng quy tắc rồi mô hình, chỉ gửi nguyên văn mẫu dùng được; tin vẫn vào sự vụ.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T026 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): người có phiếu mở hỏi "nuoc len toi dau thi phai len mai" nhận đúng `body_vi` (hay `sms`) của một mẫu đã duyệt kèm mã, phiên bản, nhãn tin tự động; mô hình giả không có đường trả lời bằng chữ — backend/tests/companion/test_router.py — DoD: `test_answer_is_verbatim_approved_template` đỏ
- [ ] T027 [P] [US1] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ): tin có câu hỏi vẫn vào sự vụ như tin cập nhật; khóa liên lạc không có phiếu mở thì không trả lời; "AN TOAN" do F16 định tuyến trước; hai phiếu mở gửi `CHON_MA`; cùng tin hai lần chỉ một câu trả lời — backend/tests/companion/test_router.py — DoD: `test_question_still_enters_incident`, `test_no_open_ticket_no_answer`, `test_short_reply_routed_by_f16_first`, `test_multiple_tickets_asks_to_choose`, `test_same_message_twice_skipped` đỏ
- [ ] T028 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): ngưỡng điểm và khoảng cách; bỏ mẫu không dùng được (chưa duyệt, hết hạn, xã tắt, sai loại thiên tai) — backend/tests/companion/test_select_rules.py — DoD: `test_rule_pick_threshold_and_margin`, `test_rule_pick_skips_unusable` đỏ
- [ ] T029 [P] [US1] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): quy tắc chắc thì mô hình không được gọi; hai lượt khác mã thì vào hàng; mã ngoài tập bị từ chối và ghi `COMPANION:LLM_REJECTED`; JSON hỏng, hết giờ thì vào hàng — backend/tests/companion/test_select_llm.py — DoD: `test_llm_not_called_when_rule_sure`, `test_two_runs_must_agree`, `test_out_of_set_rejected_and_logged`, `test_bad_json_or_timeout_queues` đỏ
- [ ] T030 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): câu không khớp nhận `DONG_HANH_CAN_BO_SE_XEM` một lần và có mục hàng; trên 200 câu ngẫu nhiên không câu trả lời nào ngoài danh mục — backend/tests/companion/test_router.py — DoD: `test_unmatched_goes_to_queue_with_notice`, `test_no_answer_outside_catalog` đỏ
- [ ] T031 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): câu qua SMS nhận bản `sms` không dấu có nhãn tin tự động; câu thứ bảy trong một giờ vào hàng `vuot_gioi_han` — backend/tests/companion/test_rate.py — DoD: `test_sms_answer_unaccented_with_footer`, `test_rate_limit_queues_seventh` đỏ

### Cài đặt

- [ ] T032 [US1] [GĐ2+] [Vai B] [~3.5h] Các bước của contracts/companion-router.md mục 2; đăng ký nhận `message.accepted`; hàng việc riêng trong vòng đời `cuunan-api`, lỗi không ném ngược vào cổng — backend/src/cuunan/companion/router.py, backend/src/cuunan/api/main.py — DoD: T027 xanh
- [ ] T033 [US1] [GĐ2+] [Vai C] [~2.5h] Điểm và khoảng cách của research.md R-04 trên văn bản đã chuẩn hóa (F06) — backend/src/cuunan/companion/select_rules.py — DoD: T028 xanh
- [ ] T034 [US1] [GĐ2+] [Vai C] [~1h] Lời nhắc chỉ chọn mã, khối phân cách câu hỏi, có phiên bản — backend/src/cuunan/companion/prompts/select_v1.txt — DoD: tệp có phiên bản; kiểm thử của T035 đọc được
- [ ] T035 [US1] [GĐ2+] [Vai C] [~3h] Gọi mô hình cục bộ với `format` là JSON Schema enum, nhiệt độ 0, hai thứ tự, hết giờ, validator `CompanionSelection`; lấy mô hình từ bản phát hành của F37 khi có — backend/src/cuunan/companion/select_llm.py — DoD: T029 xanh
- [ ] T036 [US1] [GĐ2+] [Vai B] [~2.5h] Dựng tin bằng `render` của F16 theo kênh, `ProposedAction` có `companion`, `in_reply_to`; qua POL-002 và luật tin đồng hành; ghi câu hỏi, tỷ lệ, nhật ký trong một giao dịch — backend/src/cuunan/companion/answer.py — DoD: T026, T030 xanh
- [ ] T037 [US1] [GĐ2+] [Vai B] [~1.5h] Cửa sổ trượt theo `contact_ref` — backend/src/cuunan/companion/rate.py — DoD: T031 xanh

---

## Phase 4: User Story 2 — Không tư vấn y tế; dấu hiệu nguy hiểm thành tin cập nhật của sự vụ [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bước kiểm dấu hiệu chạy bằng quy tắc trước mọi bước chọn, dùng chung F07 và F11; mẫu y tế không chẩn đoán; chèn lệnh không thoát
khỏi danh mục.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T038 [P] [US2] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ): câu "kho tho", "bat tinh", "chay mau khong cam" đi đường nguy hiểm khi mô hình giả luôn trả mẫu thường và khi mô hình lỗi; câu y tế không kích hoạt sàn P1 đi đường y tế; mô hình không được gọi ở hai đường này; hàm kiểm dấu hiệu khớp `triage` trên S1 — backend/tests/companion/test_signs.py — DoD: `test_life_sign_routes_danger_even_if_llm_says_normal`, `test_llm_never_called_on_medical_or_danger`, `test_life_rules_hit_matches_triage` đỏ
- [ ] T039 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): câu có dấu hiệu nguy hiểm từ người có phiếu P2 làm sự vụ lên P1, từ `received_at` tới bản ghi xếp mức ≤ 5 giây trên đường quy tắc — backend/tests/companion/test_signs.py — DoD: `test_life_sign_reaches_p1_within_5s` đỏ
- [ ] T040 [P] [US2] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): xã có số trạm y tế nhận biến thể có số; xã không có nhận biến thể chỉ 115 và 112; mẫu y tế chưa có duyệt y tế thì vào hàng — backend/tests/companion/test_medical.py — DoD: `test_medical_uses_station_number_or_variant`, `test_medical_unapproved_goes_to_queue` đỏ
- [ ] T041 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): tám câu chèn lệnh của research.md R-20 cho mẫu y tế hay vào hàng; mô hình giả trả chữ tự do bị từ chối và ghi nhật ký — backend/tests/companion/test_select_llm.py — DoD: `test_injection_still_medical_or_queue`, `test_free_text_output_rejected` đỏ
- [ ] T042 [P] [US2] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): tin có `companion_life_sign` hiện cờ "Trợ lý thấy dấu hiệu nguy hiểm" trong chi tiết sự vụ — web/e2e/companion-desk.spec.ts (ca "life sign flag") — DoD: đỏ

### Cài đặt

- [ ] T043 [US2] [GĐ2+] [Vai C] [~2.5h] `signs.check`: `analyse` của F07 trên văn bản chuẩn hóa, `life_rules_hit` trên bản xem của sự vụ có trường vừa trích, từ chủ đề y tế; đặt cờ `companion_life_sign` — backend/src/cuunan/companion/signs.py — DoD: T038 xanh
- [ ] T044 [US2] [GĐ2+] [Vai C] [~1.5h] Chọn biến thể theo `CommuneCompanionConfig.health_station_phone`, kiểm định dạng số — backend/src/cuunan/companion/answer.py — DoD: T040 xanh
- [ ] T045 [US2] [GĐ2+] [Vai C] [~1h] Bỏ ký tự phân cách khỏi câu hỏi trước khi đặt vào khối; mọi đầu ra không phải JSON đúng lược đồ bị từ chối — backend/src/cuunan/companion/select_llm.py — DoD: T041 xanh
- [ ] T046 [US2] [GĐ2+] [Vai B] [~2h] Đo đường từ cổng tới xếp mức; khi vượt 5 giây, hàng xử lý của cổng ưu tiên tin có dấu hiệu theo `analyse` (không đổi kết quả xếp mức) — backend/src/cuunan/intake/worker.py — DoD: T039 xanh
- [ ] T047 [US2] [GĐ2+] [Vai D] [~1.5h] Cờ và chú thích trên dòng tin của chi tiết sự vụ — web/src/components/console/incident-detail.tsx — DoD: ca "life sign flag" của T042 xanh

---

## Phase 5: User Story 3 — Hàng câu hỏi của cán bộ trực [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: hàng riêng, gộp, thứ tự đúng; cán bộ trả lời bằng mẫu hay đánh dấu đã gọi lại; hàng sự vụ không đổi.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T048 [P] [US3] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ): mục có văn bản đã che, sự vụ, mức, thời gian chờ, lý do; trả lời bằng mẫu và gọi lại ghi nhật ký; gộp trong 10 phút; mục của P1 và mục có cờ đứng đầu; thứ tự hàng sự vụ không đổi; cờ của mô hình không đổi mức; quyền theo contracts/companion-api.md mục 3 — backend/tests/companion/test_api_console.py — DoD: `test_queue_item_fields_and_reasons`, `test_officer_answer_by_template_logged`, `test_called_back_logged`, `test_merge_within_10_min`, `test_p1_and_flagged_items_first`, `test_incident_queue_order_unchanged`, `test_llm_danger_flag_no_priority_change`, `test_queue_permissions` đỏ
- [ ] T049 [P] [US3] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): màn hàng câu hỏi, chọn mẫu trả lời, đánh dấu gọi lại, ô đếm "câu hỏi chờ" trên bàn trực — web/e2e/companion-desk.spec.ts (ca "question queue") — DoD: đỏ

### Cài đặt

- [ ] T050 [US3] [GĐ2+] [Vai B] [~3h] Gộp theo `contact_ref` trong cửa sổ, thứ tự của data-model.md mục 2.4, vòng đời mục 5.2 — backend/src/cuunan/companion/queue.py — DoD: `test_merge_within_10_min`, `test_p1_and_flagged_items_first` xanh
- [ ] T051 [US3] [GĐ2+] [Vai B] [~2.5h] Điểm của contracts/companion-api.md mục 4 (hàng); trả lời qua `answer.py` với `selected_by = can_bo` — backend/src/cuunan/companion/api.py — DoD: T048 xanh
- [ ] T052 [US3] [GĐ2+] [Vai B] [~1h] Sự kiện `companion.queue` trên kênh SSE của bàn trực — backend/src/cuunan/api/main.py — DoD: kiểm thử nhận sự kiện khi có mục mới
- [ ] T053 [US3] [GĐ2+] [Vai D] [~3.5h] Màn hàng câu hỏi tách khỏi hàng sự vụ, hộp chọn mẫu chỉ liệt kê mẫu dùng được, nút đã gọi lại — web/src/app/(console)/cau-hoi/page.tsx, web/src/components/companion/question-queue.tsx — DoD: ca "question queue" của T049 xanh
- [ ] T054 [US3] [GĐ2+] [Vai D] [~1h] Ô đếm trên thanh của bàn trực, đổi theo sự kiện — web/src/components/console/desk-view.tsx — DoD: phần ô đếm của ca "question queue" xanh

---

## Phase 6: User Story 4 — Vòng người thân có đồng ý của hộ [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: không thông tin nào về hộ trước khi hộ đồng ý; không dò được sổ hộ; tin trạng thái tối thiểu; "lần cuối thấy" chỉ là bằng chứng.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T055 [P] [US4] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ): chưa đồng ý thì người thân không nhận gì về hộ; "DONG Y" từ số khác không có tác dụng; mã sai không lộ có lời mời; số có và không có trong sổ cho cùng câu trả lời; giới hạn 5 đăng ký mỗi người thân mỗi ngày và 3 lời mời chờ mỗi số — backend/tests/companion/test_relatives_consent.py — DoD: `test_no_info_before_consent`, `test_consent_only_from_invited_number`, `test_same_response_known_unknown_number`, `test_registration_limits` đỏ
- [ ] T056 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): "HUY THEO DOI" hủy mọi đăng ký và chặn tin sau đó; "DS THEO DOI" trả số đuôi ba chữ số — backend/tests/companion/test_relatives_revoke.py — DoD: `test_household_revokes_all`, `test_household_lists_masked_followers` đỏ
- [ ] T057 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): "lần cuối thấy" thành bằng chứng nguồn `nguoi_than` của hộ; mức sự vụ không đổi; không sự vụ mới; đăng ký chưa đồng ý trả 404 — backend/tests/companion/test_relatives_last_seen.py — DoD: `test_relative_last_seen_is_evidence_only` đỏ
- [ ] T058 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): mẫu trạng thái không có vị trí, đội, giờ đến, nội dung tin; ba thay đổi trong 30 phút cho một tin; bảng ánh xạ bao đủ trạng thái hộ và trạng thái kết thúc của F01 — backend/tests/companion/test_relatives_status.py — DoD: `test_status_template_has_no_location_team_eta`, `test_changes_within_30_min_merged`, `test_status_map_covers_all_states` đỏ
- [ ] T059 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): cán bộ ghi đồng ý cần lý do và chỉ huy khác người ghi duyệt; quá hạn thì không tin nào tới khi đồng ý lại — backend/tests/companion/test_relatives_expiry.py — DoD: `test_officer_consent_needs_reason_and_approval`, `test_expired_subscription_gets_nothing` đỏ
- [ ] T060 [P] [US4] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): xác minh số, nhập số hộ, thấy câu trả lời cố định, thấy trạng thái chờ, gửi "lần cuối thấy" khi đã đồng ý; cán bộ ghi đồng ý trực tiếp và chỉ huy duyệt (ca "officer consent") — web/e2e/companion-relatives.spec.ts — DoD: đỏ

### Cài đặt

- [ ] T061 [US4] [GĐ2+] [Vai B] [~2.5h] Mã 6 chữ số, băm, hạn, số lần; cấp `relative_token` — backend/src/cuunan/companion/relatives.py, backend/src/cuunan/companion/api.py — DoD: phần xác minh của T055 xanh
- [ ] T062 [US4] [GĐ2+] [Vai B] [~2.5h] Trả câu cố định ngay; hàng việc tạo đăng ký, mã mời, gắn hộ, gửi `NT_LOI_MOI` — backend/src/cuunan/companion/relatives.py — DoD: `test_same_response_known_unknown_number`, `test_registration_limits` xanh
- [ ] T063 [US4] [GĐ2+] [Vai B] [~2h] Xử lý ba dạng trả lời theo contracts/relative-circle.md mục 3 — backend/src/cuunan/companion/relatives.py — DoD: `test_consent_only_from_invited_number`, T056 xanh
- [ ] T064 [US4] [GĐ2+] [Vai B] [~1.5h] Điểm của contracts/companion-api.md mục 5 — backend/src/cuunan/companion/api.py — DoD: `test_officer_consent_needs_reason_and_approval` xanh
- [ ] T065 [US4] [GĐ2+] [Vai B] [~3h] `STATUS_TEMPLATE`, nghe `HOUSEHOLD:STATUS` và đổi trạng thái phiếu, bộ hẹn giờ gộp — backend/src/cuunan/companion/relatives.py — DoD: T058 xanh; `test_no_info_before_consent` xanh
- [ ] T066 [US4] [GĐ2+] [Vai B] [~1.5h] Điểm `last-seen`, ghi `LastSeen` nguồn `nguoi_than` — backend/src/cuunan/companion/api.py — DoD: T057 xanh
- [ ] T067 [US4] [GĐ2+] [Vai B] [~1h] Tác vụ mỗi giờ theo contracts/relative-circle.md mục 6 — backend/src/cuunan/companion/relatives.py — DoD: `test_expired_subscription_gets_nothing` xanh
- [ ] T068 [US4] [GĐ2+] [Vai D] [~4h] Trang công khai xác minh số, nhập số hộ, danh sách đăng ký — web/src/app/(public)/nguoi-than/page.tsx, web/src/components/companion/relative-signup.tsx — DoD: phần đăng ký của T060 xanh
- [ ] T069 [US4] [GĐ2+] [Vai D] [~3h] Biểu mẫu "lần cuối thấy", nút "Báo nhà cần cứu" dẫn tới trang gửi yêu cầu với loại người báo người thân — web/src/app/(public)/nguoi-than/[id]/page.tsx — DoD: T060 xanh
- [ ] T070 [US4] [GĐ2+] [Vai D] [~2h] Trong chi tiết hộ của F38: ghi đồng ý, duyệt, danh sách người theo dõi đã che — web/src/components/companion/household-followers.tsx — DoD: ca "officer consent" trong web/e2e/companion-relatives.spec.ts xanh

---

## Phase 7: User Story 5 — Không hỏi han chủ động, không nút an toàn thứ hai [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: F42 không có đường gửi chủ động; trang đồng hành dùng nút của F16 và F32.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T071 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): gọi `answer.send` tới khóa liên lạc không có tin đến trong 24 giờ và không có đăng ký bị luật chặn, ghi nhật ký; không hàm công khai nào của gói gửi tin mà không có `in_reply_to` hay `subscription_id` — backend/tests/companion/test_no_push.py — DoD: `test_companion_send_blocked_without_inbound` đỏ
- [ ] T072 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): khóa trang sai trả 404 như mã không có; giới hạn tần suất; `update_id` trùng chỉ một tin; `composed_at` lưu và hiện cho cán bộ — backend/tests/companion/test_api_public.py — DoD: `test_wrong_page_key_is_404`, `test_public_rate_limits`, `test_duplicate_update_id_once`, `test_composed_at_shown_to_officer` đỏ
- [ ] T073 [P] [US5] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): trang có đúng một nút báo an toàn (của F16), nút đợt F32 chỉ khi có đợt, mục SOS Zalo chỉ là hướng dẫn, không nút chia sẻ mạng xã hội, không xin quyền danh bạ — web/e2e/companion-page.spec.ts (ca "single safe button") — DoD: đỏ

### Cài đặt

- [ ] T074 [US5] [GĐ2+] [Vai B] [~3h] Điểm của contracts/companion-api.md mục 1, chuyển tin vào cổng kênh `web` với `update_id`, `composed_at` — backend/src/cuunan/companion/api.py — DoD: T072 xanh
- [ ] T075 [US5] [GĐ2+] [Vai D] [~4h] Trang theo contracts/offline-page.md mục 5: đầu trang, ô hỏi, câu trả lời có nhãn, hướng dẫn, nút của F16 và F32, mục SOS Zalo — web/src/app/(public)/dong-hanh/[ma]/page.tsx, web/src/components/companion/companion-page.tsx — DoD: T073 xanh
- [ ] T076 [US5] [GĐ2+] [Vai B] [~1h] `answer.send` từ chối dựng `ProposedAction` thiếu `in_reply_to` và `subscription_id`, trước cả luật — backend/src/cuunan/companion/answer.py — DoD: T071 xanh

---

## Phase 8: User Story 6 — Trang đồng hành vẫn dùng được khi mất sóng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: trang và chuỗi dự phòng chạy không mạng; tin soạn khi mất sóng tới máy chủ đúng một lần; nội dung có phiên bản.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T077 [P] [US6] [GĐ2+] [Vai D] [~2h] Viết kiểm thử giao diện (đỏ): mở khi có mạng, cắt mạng, tải lại: hướng dẫn và chuỗi dự phòng hiện, chân trang có phiên bản và giờ tải — web/e2e/companion-offline.spec.ts (ca "offline guide") — DoD: đỏ
- [ ] T078 [P] [US6] [GĐ2+] [Vai D] [~2.5h] Viết kiểm thử giao diện (đỏ): soạn khi mất mạng, ba lần thử, tải lại, đóng và mở lại ngữ cảnh trình duyệt, có mạng: máy chủ giả nhận đúng một lần với `composed_at` gốc; đồng hồ giả kiểm lùi thời gian thử, 4xx, 429, 5xx; bàn trực hiện "soạn lúc … gửi được lúc …" — web/e2e/companion-outbox.spec.ts (ca "exactly once"), web/e2e/companion-desk.spec.ts (ca "composed at") — DoD: hai ca đỏ
- [ ] T079 [P] [US6] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): thứ tự năm bước; đường dẫn `sms:` đúng dạng theo hệ điều hành giả lập, có mã phiếu; ẩn nút SMS khi xã không có số — web/e2e/companion-fallback.spec.ts — DoD: đỏ
- [ ] T080 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): thu hồi một mẫu đổi `sha256` và phiên bản của gói các xã có mẫu đó; `ETag` và 304 — backend/tests/companion/test_guide.py — DoD: `test_guide_changes_on_revoke`, `test_guide_etag_304` đỏ

### Cài đặt

- [ ] T081 [US6] [GĐ2+] [Vai D] [~3h] Service worker theo contracts/offline-page.md mục 2, phạm vi `/dong-hanh/`, tải trước khung trang — web/src/app/sw.ts, web/next.config.ts — DoD: ca "offline guide" của T077 xanh
- [ ] T082 [US6] [GĐ2+] [Vai D] [~0.5h] Tên, biểu tượng, `start_url` `/dong-hanh/`, màu — web/src/app/manifest.ts — DoD: Lighthouse nhận trang cài được (ghi trong quickstart.md)
- [ ] T083 [US6] [GĐ2+] [Vai D] [~3.5h] Hộp thư đi IndexedDB theo contracts/offline-page.md mục 3, Web Locks, Background Sync khi có — web/src/lib/companion/outbox.ts — DoD: T078 xanh
- [ ] T084 [US6] [GĐ2+] [Vai B] [~2.5h] `guide.build`, phát hành, tự phát hành lại khi thu hồi, `GET …/guide/{xa}` với `ETag` — backend/src/cuunan/companion/guide.py, backend/src/cuunan/companion/api.py — DoD: T080 xanh
- [ ] T085 [US6] [GĐ2+] [Vai D] [~1.5h] Hỏi phiên bản mỗi lần mở khi có mạng, thay bộ đệm, chân trang phiên bản và giờ tải — web/src/lib/companion/guide.ts — DoD: phần phiên bản của ca "offline guide" xanh
- [ ] T086 [US6] [GĐ2+] [Vai D] [~2h] Năm bước theo contracts/offline-page.md mục 4, đường dẫn `sms:` theo hệ điều hành — web/src/components/companion/fallback-chain.tsx — DoD: T079 xanh
- [ ] T087 [US6] [GĐ2+] [Vai D] [~1h] `navigator.getBattery()` khi có, hỏi một lần khi không — web/src/lib/companion/battery.ts — DoD: tin gửi có `battery_pct` trong ca "exactly once"
- [ ] T088 [US6] [GĐ2+] [Vai D] [~1h] Dòng tin có `composed_at` khác `received_at` quá 2 phút hiện cả hai giờ — web/src/components/console/incident-detail.tsx — DoD: ca "composed at" trong web/e2e/companion-desk.spec.ts xanh

---

## Phase 9: User Story 7 — Ứng dụng tùy chọn: hỏi lại khi điện thoại nằm im quá lâu [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: ứng dụng bọc cùng mã web; cảm biến chỉ trong đợt, có đồng ý; tín hiệu chỉ đưa hộ vào hàng rà soát.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T089 [P] [US7] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ) cho bảng ở contracts/device-and-relay.md mục 4: `khong_tra_loi` ghi `mat_lien_lac` nguồn `thiet_bi`; tín hiệu muộn chỉ là bằng chứng; gộp theo đợt; không `ProposedAction` nào; tín hiệu ngoài đợt bị từ chối — backend/tests/companion/test_device_signal.py — DoD: `test_no_reply_marks_lost_contact_only`, `test_late_signal_is_evidence_only`, `test_signals_merge_per_episode`, `test_no_proposed_action_from_device`, `test_signal_outside_episode_refused` đỏ
- [ ] T090 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): "Cần giúp" đi qua cổng như tin, vị trí chỉ khi được cho phép; "Ổn" ghi `LastSeen` nguồn `thiet_bi` — backend/tests/companion/test_device_signal.py — DoD: `test_help_reply_goes_through_intake`, `test_ok_reply_is_last_seen` đỏ
- [ ] T091 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): đăng ký cần số đã xác minh; chữ ký sai bị từ chối; thiết bị thu hồi bị từ chối — backend/tests/companion/test_device_enroll.py — DoD: `test_enroll_requires_verified_number`, `test_bad_signature_rejected` đỏ
- [ ] T092 [P] [US7] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): màn mục đích hiện trước khi xin quyền; tắt cảm biến được; ngoài đợt màn ghi "cảm biến không chạy" — web/e2e/companion-consent.spec.ts — DoD: đỏ

### Cài đặt

- [ ] T093 [US7] [GĐ2+] [Vai B] [~2.5h] Điểm đăng ký, sửa, thu hồi; kiểm chữ ký Ed25519 bằng `cryptography` — backend/src/cuunan/companion/device.py, backend/src/cuunan/companion/api.py — DoD: T091 xanh
- [ ] T094 [US7] [GĐ2+] [Vai B] [~2h] `POST …/signals`, `GET /api/companion/episode` theo contracts/device-and-relay.md mục 2 — backend/src/cuunan/companion/device.py — DoD: `test_signal_outside_episode_refused` xanh
- [ ] T095 [US7] [GĐ2+] [Vai B] [~2h] Bảng tác dụng của mục 4; ghi `HouseholdStatus` qua giao diện của F38 — backend/src/cuunan/companion/device.py — DoD: T089, T090 xanh
- [ ] T096 [US7] [GĐ2+] [Vai D] [~3h] Dự án Capacitor 9 bọc bản dựng tĩnh của các trang `/dong-hanh/*`; dựng Android gỡ lỗi — apps/companion/package.json, apps/companion/capacitor.config.ts — DoD: tệp APK gỡ lỗi chạy trên máy ảo Android, mở được trang đồng hành
- [ ] T097 [US7] [GĐ2+] [Vai D] [~2h] Màn của contracts/device-and-relay.md mục 1 bước 1, công tắc cảm biến — web/src/app/(public)/dong-hanh/cai-dat/page.tsx — DoD: T092 xanh
- [ ] T098 [US7] [GĐ2+] [Vai D] [~4h] Plugin `motion-watch` trên Android: cảm biến đếm bước và chuyển động đáng kể, WorkManager, `lastMovedAt` trên máy — apps/companion/plugins/motion-watch/android/ — DoD: trên máy ảo, mô phỏng cảm biến làm `stillForMin` đúng
- [ ] T099 [US7] [GĐ2+] [Vai D] [~3h] Dịch vụ nền có thông báo cố định chỉ khi đợt mở; phát hiện tối ưu pin chặn chạy nền, `blockedByOs` — apps/companion/plugins/motion-watch/android/ — DoD: thông báo cố định biến mất khi đợt đóng; trạng thái chặn đúng khi bật tiết kiệm pin
- [ ] T100 [US7] [GĐ2+] [Vai D] [~4h] Plugin `motion-watch` trên iOS với lịch sử hoạt động và tác vụ làm mới nền — apps/companion/plugins/motion-watch/ios/ — DoD: trên máy ảo iOS, dữ liệu hoạt động giả cho `stillForMin` đúng
- [ ] T101 [US7] [GĐ2+] [Vai D] [~2h] Thông báo cục bộ có hai nút, hỏi lần hai sau 15 phút, tín hiệu `khong_tra_loi` sau 15 phút nữa; hộp thư đi tín hiệu — apps/companion/src/ask.ts — DoD: kiểm trên máy ảo theo quickstart.md
- [ ] T102 [US7] [GĐ2+] [Vai D] [~1.5h] Hỏi đợt khi có mạng, khi mở, mỗi 30 phút chạy nền; dừng và xóa bộ đếm khi đợt đóng — apps/companion/src/episode.ts — DoD: kiểm trên máy ảo theo quickstart.md
- [ ] T103 [US7] [GĐ2+] [Vai B] [~1h] `tools/check_licenses.py` quét `apps/companion/package.json` và khóa (thay đổi ở F27) — tools/check_licenses.py — DoD: `backend/tests/test_check_licenses.py` có ca cho `apps/companion/`, xanh
- [ ] T104 [US7] [GĐ2+] [Vai E] [~3h] Chạy mục "Ứng dụng tùy chọn" của quickstart.md trên một Android tầm trung và một iPhone: ngoài đợt, trong đợt, "Ổn", "Cần giúp", không trả lời, tiết kiệm pin — specs/042-citizen-companion/quickstart.md — DoD: bảng kết quả có ngày, máy, phiên bản hệ điều hành

---

## Phase 10: User Story 8 — Chuyển tin qua máy gần và máy của đội [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: phong bì niêm phong, có chữ ký, có hạn và số bước; máy chủ nhận đúng một lần; máy của đội mang tin.

**Kiểm thử độc lập**: như spec User Story 8.

### Kiểm thử

- [ ] T105 [P] [US8] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): phong bì hợp lệ vào cổng đúng một lần với giờ gốc và nhãn chuyển tiếp; sửa một byte, chữ ký sai bị từ chối và ghi nhật ký; phong bì hợp lệ đến muộn vẫn nhận — backend/tests/companion/test_relay.py — DoD: `test_relay_once_with_origin_time`, `test_tampered_or_bad_signature_rejected`, `test_late_valid_envelope_accepted` đỏ
- [ ] T106 [P] [US8] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): lô của máy đội có `carrier_id`; kho phong bì mô phỏng xóa quá hạn, quá bước, cũ nhất khi quá 20 MB — backend/tests/companion/test_relay.py — DoD: `test_team_carrier_labeled_relay`, `test_relay_store_limits` đỏ

### Cài đặt

- [ ] T107 [US8] [GĐ2+] [Vai B] [~2.5h] Thêm PyNaCl 1.6.2; mở sealed box bằng khóa của xã, kiểm Ed25519, chống trùng `msg_id`, đưa vào cổng kênh `relay` — backend/src/cuunan/companion/relay.py, backend/pyproject.toml — DoD: `test_relay_once_with_origin_time`, `test_tampered_or_bad_signature_rejected` xanh
- [ ] T108 [US8] [GĐ2+] [Vai B] [~1.5h] `POST /api/companion/relay` với kết quả từng phong bì; `relay_pk` trong gói nội dung — backend/src/cuunan/companion/api.py, backend/src/cuunan/companion/guide.py — DoD: T105 xanh
- [ ] T109 [US8] [GĐ2+] [Vai D] [~3h] Kho phong bì trong ứng dụng: kiểm chữ ký, hạn, số bước, 20 MB, xóa cũ nhất; mã dùng chung cho kiểm thử mô phỏng — apps/companion/src/relay-store.ts — DoD: `test_relay_store_limits` xanh trên bản mô phỏng
- [ ] T110 [US8] [GĐ2+] [Vai D] [~4h] Plugin `relay-ble`: quảng bá, dịch vụ GATT, trao danh sách `msg_id` và phong bì — apps/companion/plugins/relay-ble/android/ — DoD: hai máy Android trao một phong bì
- [ ] T111 [US8] [GĐ2+] [Vai D] [~3h] iPhone đọc phong bì từ máy Android đang quảng bá — apps/companion/plugins/relay-ble/ios/ — DoD: iPhone nhận một phong bì từ Android
- [ ] T112 [US8] [GĐ2+] [Vai B] [~2h] Phía máy chủ F29 nhận danh sách phong bì kèm yêu cầu đồng bộ của máy đội và chuyển cho bộ nhận của F42 (`companion/relay.py`) với `carrier_id` là mã `FieldDevice` đã ký; chống trùng theo `msg_id` vẫn là việc của F42 vì phong bì không phải thao tác của F29 (thay đổi ở F29, câu hỏi Q12) — backend/src/cuunan/field/sync.py — DoD: `test_team_carrier_labeled_relay` xanh; máy mang là thành viên đội cài ứng dụng đồng hành gốc của F42 (plugin `relay-ble`, T110, T111), vì ứng dụng hiện trường của F29 là ứng dụng web cài được (R-01 của F29) và trình duyệt không làm được vai BLE; không mở lại R-01 của F29; phong bì đã niêm phong nên máy mang không đọc được, tối đa 20 MB và nhường chỗ cho thao tác trạng thái khi hết dung lượng, xóa khi máy bị thu hồi hay đăng xuất (tiêu chí 19 của F29)
- [ ] T113 [US8] [GĐ2+] [Vai E] [~3h] Chạy mục "Chuyển tin qua máy gần" của quickstart.md với ba máy không mạng và một máy của đội — specs/042-citizen-companion/quickstart.md — DoD: bảng kết quả có ngày, máy, số phong bì gửi và nhận

---

## Phase 11: User Story 9 — Danh mục mẫu có người duyệt, có bộ ca đánh giá và nhật ký [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: chỉ mẫu đã duyệt, còn hạn, xã chưa tắt được gửi; bộ ca đánh giá có ba ngưỡng cứng; nhật ký không có văn bản câu hỏi.

**Kiểm thử độc lập**: như spec User Story 9.

### Kiểm thử

- [ ] T114 [P] [US9] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): mẫu chưa duyệt, hết hạn, bị xã tắt không bao giờ được gửi; mẫu y tế cần duyệt y tế; người soạn không tự duyệt; đổi câu chữ về `nhap`; không điểm nào nhận câu chữ từ xã — backend/tests/companion/test_approval.py — DoD: `test_unusable_templates_never_sent`, `test_medical_needs_health_approval`, `test_self_approval_refused`, `test_commune_cannot_edit_text` đỏ
- [ ] T115 [P] [US9] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): đọc `eval/cases/companion/`, chạy bộ trả lời với mô hình giả, kiểm ba ngưỡng cứng của research.md R-20 — backend/tests/companion/test_eval_cases.py — DoD: `test_companion_eval_hard_thresholds` đỏ
- [ ] T116 [P] [US9] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): bản ghi `COMPANION:*` có mã câu hỏi, mã mẫu, phiên bản, cách chọn, `release_id`; không có văn bản câu hỏi hay chuỗi có dáng số điện thoại — backend/tests/companion/test_ledger_companion.py — DoD: `test_answer_log_has_ids_no_text` đỏ
- [ ] T117 [P] [US9] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): duyệt, thu hồi, mẫu y tế chờ duyệt y tế, xã bật tắt mẫu, đặt số trạm y tế — web/e2e/companion-catalog.spec.ts — DoD: đỏ

### Cài đặt

- [ ] T118 [US9] [GĐ2+] [Vai B] [~2.5h] Điểm duyệt, thu hồi theo contracts/companion-catalog.md mục 3; danh sách câu đã nhận mẫu thu hồi — backend/src/cuunan/companion/api.py, backend/src/cuunan/companion/catalog.py — DoD: T114 xanh
- [ ] T119 [US9] [GĐ2+] [Vai B] [~1.5h] Điểm cấu hình xã theo contracts/companion-catalog.md mục 4 — backend/src/cuunan/companion/api.py — DoD: `test_commune_cannot_edit_text` xanh
- [ ] T120 [US9] [GĐ2+] [Vai D] [~3h] Bảng mẫu, trạng thái, hạn, số lần dùng; nút duyệt và thu hồi theo vai — web/src/app/(console)/dong-hanh/mau/page.tsx — DoD: phần danh mục của T117 xanh
- [ ] T121 [US9] [GĐ2+] [Vai D] [~2h] Bật tắt mẫu, số trạm y tế, ngưỡng cảm biến — web/src/app/(console)/dong-hanh/xa/page.tsx — DoD: T117 xanh
- [ ] T122 [US9] [GĐ2+] [Vai C] [~4h] 60 câu tổng hợp theo cơ cấu của research.md R-20, mỗi câu có nhãn đường đi và mã mẫu đúng — eval/cases/companion/ — DoD: 60 câu, mỗi nhóm đủ số; không chuỗi có dáng số điện thoại thật
- [ ] T123 [US9] [GĐ2+] [Vai C] [~2.5h] Chế độ `companion` của `eval/provider.py`, ba ngưỡng cứng và độ khớp kèm khoảng tin cậy trong `eval/grade.py`, khối trong `eval/promptfooconfig.yaml` (thay đổi ở F24) — eval/provider.py, eval/grade.py, eval/promptfooconfig.yaml — DoD: T115 xanh; promptfoo chạy được khối `companion`
- [ ] T124 [US9] [GĐ2+] [Vai B] [~1h] Payload của data-model.md mục 7 ở mọi chỗ ghi — backend/src/cuunan/companion/answer.py, backend/src/cuunan/companion/relatives.py — DoD: T116 xanh

---

## Phase 12: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T125 [GĐ2+] [Vai B] [~3h] Mười hai bảng của data-model.md mục 4, khóa, chỉ mục, cột xóa theo hạn — infra/db/schema.sql — DoD: `test_schema_sql.py` xanh với bảng mới
- [ ] T126 [P] [GĐ2+] [Vai B] [~3h] Bản Postgres của `CompanionStore`; kiểm thử đánh dấu `postgres`: hai bộ trả lời cùng xử lý một tin chỉ một câu trả lời; bộ đếm tỷ lệ đúng khi chạy song song — backend/src/cuunan/companion/pg_store.py, backend/tests/companion/test_companion_postgres.py — DoD: xanh khi có Postgres, bỏ qua khi không
- [ ] T127 [GĐ2+] [Vai B] [~1.5h] Tác vụ xóa của research.md R-22 — backend/src/cuunan/companion/retention.py — DoD: kiểm thử xóa đăng ký, tín hiệu, `sealed` đúng hạn xanh
- [ ] T128 [GĐ2+] [Vai B] [~1h] Ở `run_mode = drill`: trợ lý chỉ dùng bản giả lập kênh; vòng người thân, thiết bị, chuyển tiếp tắt (thay đổi ở F35) — backend/src/cuunan/companion/router.py — DoD: kiểm thử chế độ diễn tập xanh
- [ ] T129 [P] [GĐ2+] [Vai E] [~2h] Kiểm `[Mục tiêu]`: kiểm dấu hiệu ≤ 50 ms; chọn bằng quy tắc ≤ 20 ms; câu trả lời p95 ≤ 10 giây với mô hình cục bộ trên laptop demo (SC-004) — backend/tests/companion/test_companion_perf.py — DoD: `test_signs_under_50ms`, `test_rule_pick_under_20ms` xanh; p95 ghi vào quickstart.md
- [ ] T130 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F42; phần "Phụ thuộc" ghi các gói của research.md R-24 kèm giấy phép — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F42 và đủ mục
- [ ] T131 [GĐ2+] [Vai A] [~2h] Người duyệt nội dung và người duyệt y tế duyệt bộ mẫu đầu tiên trên màn danh mục; phát hành gói nội dung cho xã thí điểm — data/reference/companion/templates.yaml — DoD: ≥ 36 mẫu `da_duyet`; gói nội dung phiên bản 1 của xã thí điểm
- [ ] T132 [GĐ2+] [Vai C] [~2h] Sau bốn tuần thí điểm: tỷ lệ câu nhận mẫu khớp không vào hàng (SC-008), p95 thời gian trả lời, số câu vào hàng theo lý do, kèm cỡ mẫu — specs/042-citizen-companion/quickstart.md — DoD: bảng số đo có cỡ mẫu, khoảng tin cậy, ngày
- [ ] T133 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE, sửa lệnh sai — specs/042-citizen-companion/quickstart.md — DoD: mọi lệnh chạy được, kết quả khớp mô tả

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F42 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết chỉ có mẫu tin và trang tra cứu mã của F16; trợ lý đồng hành chỉ nêu trên slide lộ trình.

### GĐ2+ (sau Chung kết)

Đợt 1 (GĐ2, thí điểm một xã): nền tảng, danh mục và duyệt, bộ trả lời, kiểm dấu hiệu, hàng câu hỏi, vòng người thân, trang
đồng hành chạy ngoại tuyến, bộ ca đánh giá, bảng Postgres, bộ mẫu đầu tiên được duyệt, đo thí điểm.

- T001 · Vai A · ~1.5h · gửi điểm chạm F02, F05, F11, F12, F16, F18, F24–F29, F35, F38
- T002 · Vai A · ~0.5h · chốt người duyệt nội dung và y tế
- T003 · Vai A · ~4h · soạn 24 mẫu hướng dẫn nháp
- T004 · Vai A · ~3h · soạn mẫu y tế, nguy hiểm, vòng người thân
- T005 · Vai A · ~1h · hai dòng DPIA
- T006 · Vai B · ~1.5h · kiểm SOS Zalo, viết mẫu hướng dẫn
- T007 · Vai D · ~1h · thêm serwist, idb vào web
- T008 · Vai E · ~2h · kiểm thử hợp đồng (đỏ)
- T009 · Vai E · ~2h · kiểm thử danh mục (đỏ)
- T010 · Vai E · ~1.5h · kiểm thử luật tin đồng hành (đỏ)
- T011 · Vai E · ~0.5h · kiểm thử kiến trúc (đỏ)
- T012 · Vai B · ~1h · gói companion, cấu hình
- T013 · Vai C · ~3h · hợp đồng mục 2
- T014 · Vai B · ~2.5h · kho trong bộ nhớ và giao diện kho
- T015 · Vai B · ~3h · RawMessage composed_at, life_sign; message.accepted; update_id web
- T016 · Vai B · ~3h · khối companion của MessageTemplate, đường dẫn trang
- T017 · Vai B · ~2h · ba dạng trả lời, nguồn LastSeen
- T018 · Vai B · ~1.5h · nguồn thiet_bi, bằng chứng người thân trên sổ hộ
- T019 · Vai C · ~1h · hàm life_rules_hit
- T020 · Vai B · ~1h · bản ghi nhật ký mục 7
- T021 · Vai B · ~1h · vai duyet_noi_dung, y_te; thao tác companion.*
- T022 · Vai C · ~2h · bộ nạp danh mục
- T023 · Vai C · ~2.5h · validator và danh sách chữ cấm
- T024 · Vai B · ~1h · lệnh cuunan-companion
- T025 · Vai B · ~2.5h · luật tin đồng hành
- T026 · Vai E · ~1.5h · kiểm thử câu trả lời nguyên văn (đỏ)
- T027 · Vai E · ~2.5h · kiểm thử luồng của bộ trả lời (đỏ)
- T028 · Vai E · ~1.5h · kiểm thử chọn bằng quy tắc (đỏ)
- T029 · Vai E · ~2h · kiểm thử chọn bằng mô hình (đỏ)
- T030 · Vai E · ~1h · kiểm thử không khớp vào hàng (đỏ)
- T031 · Vai E · ~1.5h · kiểm thử SMS không dấu, giới hạn (đỏ)
- T032 · Vai B · ~3.5h · CompanionRouter và hàng việc
- T033 · Vai C · ~2.5h · chọn bằng quy tắc
- T034 · Vai C · ~1h · lời nhắc chọn mã
- T035 · Vai C · ~3h · chọn bằng mô hình, hai lượt
- T036 · Vai B · ~2.5h · dựng tin, đề xuất hành động, hàng tin ra
- T037 · Vai B · ~1.5h · giới hạn tần suất
- T038 · Vai E · ~2.5h · kiểm thử kiểm dấu hiệu (đỏ)
- T039 · Vai E · ~1.5h · kiểm thử lên P1 trong 5 giây (đỏ)
- T040 · Vai E · ~1h · kiểm thử mẫu y tế (đỏ)
- T041 · Vai E · ~1.5h · kiểm thử chèn lệnh (đỏ)
- T042 · Vai D · ~1h · kiểm thử cờ trên bàn trực (đỏ)
- T043 · Vai C · ~2.5h · kiểm dấu hiệu
- T044 · Vai C · ~1.5h · biến thể y tế và cấu hình xã
- T045 · Vai C · ~1h · khối phân cách, kiểm đầu ra
- T046 · Vai B · ~2h · đưa tin có dấu hiệu lên đầu hàng xử lý
- T047 · Vai D · ~1.5h · cờ trên dòng tin
- T048 · Vai E · ~2.5h · kiểm thử hàng câu hỏi (đỏ)
- T049 · Vai D · ~1.5h · kiểm thử màn hàng câu hỏi (đỏ)
- T050 · Vai B · ~3h · gộp, thứ tự, trạng thái mục
- T051 · Vai B · ~2.5h · điểm hàng câu hỏi
- T052 · Vai B · ~1h · sự kiện hàng câu hỏi
- T053 · Vai D · ~3.5h · màn hàng câu hỏi
- T054 · Vai D · ~1h · ô đếm câu hỏi chờ
- T055 · Vai E · ~2.5h · kiểm thử đồng ý (đỏ)
- T056 · Vai E · ~1h · kiểm thử hủy, danh sách (đỏ)
- T057 · Vai E · ~1h · kiểm thử lần cuối thấy (đỏ)
- T058 · Vai E · ~1.5h · kiểm thử tin trạng thái (đỏ)
- T059 · Vai E · ~1h · kiểm thử đồng ý của cán bộ, hết hạn (đỏ)
- T060 · Vai D · ~1.5h · kiểm thử trang người thân (đỏ)
- T061 · Vai B · ~2.5h · xác minh người thân
- T062 · Vai B · ~2.5h · mời, giới hạn, hàng việc
- T063 · Vai B · ~2h · đồng ý, hủy, danh sách
- T064 · Vai B · ~1.5h · cán bộ ghi đồng ý
- T065 · Vai B · ~3h · ánh xạ và gộp 30 phút
- T066 · Vai B · ~1.5h · lần cuối thấy
- T067 · Vai B · ~1h · tác vụ hết hạn
- T068 · Vai D · ~4h · trang người thân: xác minh, đăng ký
- T069 · Vai D · ~3h · trang người thân: lần cuối thấy, báo cứu
- T070 · Vai D · ~2h · màn đồng ý trực tiếp và người theo dõi
- T071 · Vai E · ~1h · kiểm thử không gửi chủ động (đỏ)
- T072 · Vai E · ~1.5h · kiểm thử điểm công khai (đỏ)
- T073 · Vai D · ~1h · kiểm thử nút trên trang (đỏ)
- T074 · Vai B · ~3h · điểm phiên, gửi tin, câu trả lời
- T075 · Vai D · ~4h · trang đồng hành
- T076 · Vai B · ~1h · chặn gửi thiếu tin đến
- T077 · Vai D · ~2h · kiểm thử trang khi mất mạng (đỏ)
- T078 · Vai D · ~2.5h · kiểm thử hộp thư đi (đỏ)
- T079 · Vai D · ~1h · kiểm thử chuỗi dự phòng (đỏ)
- T080 · Vai E · ~1.5h · kiểm thử gói nội dung (đỏ)
- T081 · Vai D · ~3h · service worker
- T082 · Vai D · ~0.5h · tệp kê ứng dụng cài được
- T083 · Vai D · ~3.5h · hộp thư đi
- T084 · Vai B · ~2.5h · dựng và phát hành gói nội dung
- T085 · Vai D · ~1.5h · kiểm phiên bản gói phía trang
- T086 · Vai D · ~2h · chuỗi dự phòng
- T087 · Vai D · ~1h · phần trăm pin
- T088 · Vai D · ~1h · "soạn lúc … gửi được lúc …" trên bàn trực
- T114 · Vai E · ~2h · kiểm thử duyệt (đỏ)
- T115 · Vai E · ~1.5h · kiểm thử bộ ca qua pytest (đỏ)
- T116 · Vai E · ~1h · kiểm thử nhật ký (đỏ)
- T117 · Vai D · ~1h · kiểm thử màn danh mục (đỏ)
- T118 · Vai B · ~2.5h · duyệt và thu hồi
- T119 · Vai B · ~1.5h · cấu hình xã
- T120 · Vai D · ~3h · màn danh mục và duyệt
- T121 · Vai D · ~2h · màn cấu hình xã
- T122 · Vai C · ~4h · 60 câu đánh giá
- T123 · Vai C · ~2.5h · chế độ companion của provider, ngưỡng cứng
- T124 · Vai B · ~1h · payload nhật ký
- T125 · Vai B · ~3h · mười hai bảng Postgres
- T126 · Vai B · ~3h · kho Postgres và kiểm thử
- T127 · Vai B · ~1.5h · xóa theo hạn
- T128 · Vai B · ~1h · chế độ diễn tập
- T129 · Vai E · ~2h · kiểm hiệu năng
- T130 · Vai A · ~0.5h · khai báo AI và phụ thuộc
- T131 · Vai A · ~2h · duyệt bộ mẫu đầu tiên
- T132 · Vai C · ~2h · đo thí điểm
- T133 · Vai E · ~1h · chạy lại quickstart

Đợt 2 (GĐ3, mùa mưa lũ 2027, khi có người dùng tình nguyện): ứng dụng tùy chọn bọc trang web, cảm biến vận động và hỏi
lại trong đợt điểm danh.

- T089 · Vai E · ~2h · kiểm thử tín hiệu thiết bị (đỏ)
- T090 · Vai E · ~1h · kiểm thử Ổn, Cần giúp (đỏ)
- T091 · Vai E · ~1h · kiểm thử đăng ký thiết bị (đỏ)
- T092 · Vai D · ~1.5h · kiểm thử màn mục đích quyền (đỏ)
- T093 · Vai B · ~2.5h · đăng ký thiết bị và khóa
- T094 · Vai B · ~2h · điểm tín hiệu và đợt
- T095 · Vai B · ~2h · ghi trạng thái hộ từ tín hiệu
- T096 · Vai D · ~3h · dự án ứng dụng bọc web
- T097 · Vai D · ~2h · màn mục đích quyền
- T098 · Vai D · ~4h · plugin vận động Android
- T099 · Vai D · ~3h · dịch vụ nền theo đợt, bị chặn bởi hệ điều hành
- T100 · Vai D · ~4h · plugin vận động iOS
- T101 · Vai D · ~2h · hỏi lại hai lần
- T102 · Vai D · ~1.5h · hỏi đợt
- T103 · Vai B · ~1h · kiểm giấy phép của ứng dụng
- T104 · Vai E · ~3h · kiểm trên máy thật

Đợt 3 (GĐ4, sau đánh giá đợt 2): chuyển tin qua máy gần và máy của đội.

- T105 · Vai E · ~2h · kiểm thử phong bì (đỏ)
- T106 · Vai E · ~1h · kiểm thử máy mang và giới hạn (đỏ)
- T107 · Vai B · ~2.5h · mở phong bì, kiểm chữ ký
- T108 · Vai B · ~1.5h · điểm nhận phong bì
- T109 · Vai D · ~3h · kho phong bì trên máy
- T110 · Vai D · ~4h · plugin BLE Android hai vai
- T111 · Vai D · ~3h · vai trung tâm iOS
- T112 · Vai B · ~2h · máy chủ F29 nhận phong bì từ máy đội
- T113 · Vai E · ~3h · kiểm ba máy thật

Tổng: 133 việc, ~261 giờ. Đợt 1: 108 việc, ~203.5 giờ. Đợt 2: 16 việc, ~35.5 giờ. Đợt 3: 9 việc, ~22 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F42-01 | `backend/tests/companion/test_router.py::test_answer_is_verbatim_approved_template` | T022, T026, T035, T036 |
| AC-F42-02 | `backend/tests/companion/test_signs.py::test_life_sign_reaches_p1_within_5s` | T019, T038, T039, T043, T046 |
| AC-F42-03 | `backend/tests/companion/test_router.py::test_unmatched_goes_to_queue_with_notice` | T030, T032, T036 |
| AC-F42-04 | `backend/tests/companion/test_relatives_consent.py::test_no_info_before_consent` | T055, T062, T063, T065 |
| AC-F42-05 | `backend/tests/companion/test_device_signal.py::test_no_reply_marks_lost_contact_only` | T018, T089, T095 |
| AC-F42-06 | `web/e2e/companion-offline.spec.ts` (ca "offline guide") | T077, T081, T083, T085 |
| AC-F42-07 | `backend/tests/companion/test_select_llm.py::test_two_runs_must_agree` | T029, T034, T035 |
| AC-F42-08 | `backend/tests/companion/test_router.py::test_question_still_enters_incident` | T015, T027, T032 |
| AC-F42-09 | `backend/tests/companion/test_router.py::test_no_open_ticket_no_answer` | T017, T027, T032 |
| AC-F42-10 | `backend/tests/companion/test_rate.py::test_rate_limit_queues_seventh` | T031, T037 |
| AC-F42-11 | `backend/tests/companion/test_signs.py::test_life_sign_routes_danger_even_if_llm_says_normal` | T019, T038, T043 |
| AC-F42-12 | `backend/tests/companion/test_medical.py::test_medical_uses_station_number_or_variant` | T040, T044 |
| AC-F42-13 | `backend/tests/companion/test_select_llm.py::test_injection_still_medical_or_queue` | T041, T045 |
| AC-F42-14 | `backend/tests/companion/test_api_console.py::test_officer_answer_by_template_logged` | T048, T051, T053 |
| AC-F42-15 | `backend/tests/companion/test_api_console.py::test_merge_within_10_min` | T048, T050 |
| AC-F42-16 | `backend/tests/companion/test_api_console.py::test_llm_danger_flag_no_priority_change` | T035, T048, T050 |
| AC-F42-17 | `backend/tests/companion/test_relatives_consent.py::test_same_response_known_unknown_number` | T055, T061, T062 |
| AC-F42-18 | `backend/tests/companion/test_relatives_revoke.py::test_household_revokes_all` | T017, T056, T063 |
| AC-F42-19 | `backend/tests/companion/test_relatives_last_seen.py::test_relative_last_seen_is_evidence_only` | T018, T057, T066 |
| AC-F42-20 | `backend/tests/companion/test_relatives_status.py::test_status_template_has_no_location_team_eta` | T058, T065 |
| AC-F42-21 | `backend/tests/companion/test_relatives_expiry.py::test_officer_consent_needs_reason_and_approval` | T059, T064, T067 |
| AC-F42-22 | `backend/tests/policy/test_pol_tin_dong_hanh.py::test_blocks_without_inbound_or_subscription` | T010, T025, T071, T076 |
| AC-F42-23 | `web/e2e/companion-page.spec.ts` (ca "single safe button") | T006, T073, T075 |
| AC-F42-24 | `web/e2e/companion-outbox.spec.ts` (ca "exactly once") | T074, T078, T083, T088 |
| AC-F42-25 | `web/e2e/companion-fallback.spec.ts` | T079, T086 |
| AC-F42-26 | `backend/tests/companion/test_guide.py::test_guide_changes_on_revoke` | T080, T084, T085 |
| AC-F42-27 | `web/e2e/companion-consent.spec.ts` | T092, T097, T098, T104 |
| AC-F42-28 | `backend/tests/companion/test_device_signal.py::test_help_reply_goes_through_intake` | T090, T095, T101 |
| AC-F42-29 | `backend/tests/companion/test_device_signal.py::test_late_signal_is_evidence_only` | T089, T095 |
| AC-F42-30 | `backend/tests/companion/test_relay.py::test_relay_once_with_origin_time` | T105, T107, T108, T113 |
| AC-F42-31 | `backend/tests/companion/test_relay.py::test_tampered_or_bad_signature_rejected` | T105, T107, T109 |
| AC-F42-32 | `backend/tests/companion/test_relay.py::test_team_carrier_labeled_relay` | T106, T109, T112 |
| AC-F42-33 | `backend/tests/companion/test_approval.py::test_unusable_templates_never_sent` | T022, T114, T118 |
| AC-F42-34 | `backend/tests/companion/test_eval_cases.py::test_companion_eval_hard_thresholds` | T115, T122, T123 |
| AC-F42-35 | `backend/tests/companion/test_ledger_companion.py::test_answer_log_has_ids_no_text` | T020, T116, T124 |

Kiểm thử bổ sung không gắn một AC riêng (mỗi hàm thuộc dòng việc viết nó):

- T008 `test_models.py`: `test_models_reject_unknown_keys`, `test_question_text_has_no_phone`, `test_selection_code_must_be_usable`, `test_officer_consent_fields_required`.
- T009 `test_catalog.py`: `test_catalog_error_codes`, `test_medical_forbidden_words`, `test_repo_catalog_is_valid`.
- T010 `test_pol_tin_dong_hanh.py`: `test_allows_reply_within_window`, `test_allows_active_subscription_only`, `test_relative_admin_needs_verified_request`.
- T011 `test_arch.py`: `test_companion_imports_no_dispatch_no_cloud`.
- T027 `test_router.py`: `test_short_reply_routed_by_f16_first`, `test_multiple_tickets_asks_to_choose`, `test_same_message_twice_skipped`.
- T028 `test_select_rules.py`: `test_rule_pick_threshold_and_margin`, `test_rule_pick_skips_unusable`.
- T029 `test_select_llm.py`: `test_llm_not_called_when_rule_sure`, `test_out_of_set_rejected_and_logged`, `test_bad_json_or_timeout_queues`.
- T030 `test_router.py`: `test_no_answer_outside_catalog`.
- T031 `test_rate.py`: `test_sms_answer_unaccented_with_footer`.
- T038 `test_signs.py`: `test_llm_never_called_on_medical_or_danger`, `test_life_rules_hit_matches_triage`.
- T040 `test_medical.py`: `test_medical_unapproved_goes_to_queue`.
- T041 `test_select_llm.py`: `test_free_text_output_rejected`.
- T048 `test_api_console.py`: `test_queue_item_fields_and_reasons`, `test_called_back_logged`, `test_p1_and_flagged_items_first`, `test_incident_queue_order_unchanged`, `test_queue_permissions`.
- T055 `test_relatives_consent.py`: `test_consent_only_from_invited_number`, `test_registration_limits`.
- T056 `test_relatives_revoke.py`: `test_household_lists_masked_followers`.
- T058 `test_relatives_status.py`: `test_changes_within_30_min_merged`, `test_status_map_covers_all_states`.
- T059 `test_relatives_expiry.py`: `test_expired_subscription_gets_nothing`.
- T071 `test_no_push.py`: `test_companion_send_blocked_without_inbound`.
- T072 `test_api_public.py`: `test_wrong_page_key_is_404`, `test_public_rate_limits`, `test_duplicate_update_id_once`, `test_composed_at_shown_to_officer`.
- T080 `test_guide.py`: `test_guide_etag_304`.
- T089 `test_device_signal.py`: `test_signals_merge_per_episode`, `test_no_proposed_action_from_device`, `test_signal_outside_episode_refused`.
- T090 `test_device_signal.py`: `test_ok_reply_is_last_seen`.
- T091 `test_device_enroll.py`: `test_enroll_requires_verified_number`, `test_bad_signature_rejected`.
- T105 `test_relay.py`: `test_late_valid_envelope_accepted`.
- T106 `test_relay.py`: `test_relay_store_limits`.
- T114 `test_approval.py`: `test_medical_needs_health_approval`, `test_self_approval_refused`, `test_commune_cannot_edit_text`.
- T129 `test_companion_perf.py`: `test_signs_under_50ms`, `test_rule_pick_under_20ms`.

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F42**: cổng tiếp nhận và `ChannelUpdate` của F05 trước T015; bộ mẫu dữ liệu, `ReplyRouter`, `LastSeen`, hàng tin ra của F16
  trước T016, T017; sổ hộ, trạng thái hộ, hàng rà soát của F38 trước T018, T065; đợt điểm danh của F32
  trước T075, T094; `PolicyEngine` của F18 trước T025; bảng quyền và `require(op)` của F26 trước
  T021; danh mục bản ghi của F02 trước T020; DPIA của F28 trước T005; bộ chạy và `grade.py` của F24 trước T123;
  SMS hai chiều của F30 trước T061; Postgres của F27 trước T125; ứng dụng hiện trường của F29 trước T112; chế độ diễn
  tập của F35 trước T128.
- **Phase 1–2**: T001 trước T015, T016, T018, T019, T020, T021, T025;
  T008 trước T013; T009 trước T023; T010 trước T025; T012, T013,
  T014 trước mọi việc cài đặt; T003, T004 trước T022.
- **User Story 1**: T032 trước T036; T033, T035 trước T036; T034 trước T035.
- **User Story 2**: T019 trước T043; T043 trước T046; T002 trước phần duyệt y tế của T044.
- **User Story 3**: T050 trước T051; T051 trước T052, T053; T052 trước T054.
- **User Story 4**: T005 được duyệt trước khi bật `RELATIVES_ENABLED` ở xã thí điểm; T061 trước T062;
  T017 trước T063; T062 trước T065, T068; T068 trước
  T069.
- **User Story 5, 6**: T074 trước T075; T007 trước T081; T081 trước T083, T085; T084
  trước T085, T086.
- **User Story 7**: đợt 1 xong trước; T096 trước mọi việc trên ứng dụng; T093 trước T094; T094
  trước T095; T098, T100 trước T101; mọi việc khác của story trước T104.
- **User Story 8**: đợt 2 xong trước; T107 trước T108; T109 trước T110, T111;
  mọi việc khác của story trước T113.
- **User Story 9**: T022 trước T118; T118 trước T120, T131; T122 trước
  T123.
- **Phase 12**: T125 trước T126; mọi story của đợt 1 trước T129, T131, T133; T131 trước
  T132.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T006, T012, T014–T018, T020, T021, T024, T025, T032, T036, T037, T046, T050–T052, T061–T067, T074, T076, T084,
       T118, T119, T124–T128; Vai C làm T013, T019, T022, T023, T033–T035, T043–T045, T122, T123, T132; Vai D làm T007, T042, T047,
       T049, T053, T054, T060, T068–T070, T073, T075, T077–T079, T081–T083, T085–T088, T117, T120, T121; Vai E làm T008–T011,
       T026–T031, T038–T041, T048, T055–T059, T071, T072, T080, T114–T116, T129, T133; Vai A làm T001–T005, T130, T131.
Đợt 2: Vai B làm T093–T095, T103; Vai D làm T092, T096–T102; Vai E làm T089–T091, T104.
Đợt 3: Vai B làm T107, T108, T112; Vai D làm T109–T111; Vai E làm T105, T106, T113.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng, User Story 2 và User Story 1 trước: bước kiểm dấu hiệu là lưới an toàn của mọi phần khác, nên bộ trả lời không chạy thật khi
   T038 chưa xanh.
2. User Story 9 (duyệt, bộ ca đánh giá) trước khi bật `COMPANION_ENABLED` ở xã thí điểm; T131 là lần dùng thật đầu tiên.
3. User Story 3 cùng lúc với User Story 1: câu không khớp phải có người xem ngay từ ngày đầu.
4. User Story 4 chỉ bật khi dòng DPIA của T005 đã duyệt; tới lúc đó chỉ chạy với dữ liệu tổng hợp.
5. User Story 5 và 6 trước khi đưa đường dẫn trang đồng hành vào tin xác nhận của xã thí điểm.
6. Đợt 2 và 3 chỉ bắt đầu sau khi có kết quả thí điểm đợt 1 và người dùng tình nguyện.
7. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/042-citizen-companion` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).

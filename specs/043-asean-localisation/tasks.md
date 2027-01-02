---
description: "Danh sách việc của F43 — Bản địa hóa cho ASEAN"
---

# Tasks: F43 — Bản địa hóa cho ASEAN

**Đầu vào (Input)**: `specs/043-asean-localisation/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo `docs/tong-the/06-phan-cong.md`: Tiến, hỗ trợ Luân. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F43 ở commit 8f7b37a, nên không có việc `[x]`.

**Đối chiếu mã**: commit `8f7b37a` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi tin, số liên lạc, đơn vị hành chính của gói thử và gói mô phỏng là tổng hợp; số liên lạc Việt Nam
  trong dải `0900000xxx`, số `+62` trong dải không cấp.
- Kiểm thử của `backend/tests/locale/` dùng gói thử `XA` (research.md R-23) hay gói `VN` sinh sẵn, đồng hồ tiêm vào, kho trong bộ nhớ, mô hình ngôn
  ngữ giả; mọi socket ra ngoài bị chặn bằng fixture `no_network` (contracts/data-transfer.md mục 5).
- Mọi việc đều ở GĐ2+. Đợt 1 là tách gói `VN` và khung đa ngôn ngữ; đợt 2 là kích hoạt, luật dữ liệu, số khẩn cấp, gói `ID` mô phỏng; đợt 3 là thí
  điểm với đối tác, xem "Lịch theo mốc".

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: gửi điểm chạm, chốt câu hỏi phạm vi, thêm phụ thuộc trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~1.5h] Gửi điểm chạm cho chủ F01, F02, F04, F06, F07, F08, F09, F11, F16, F17, F18, F24, F26, F28, F30, F35, F37 (câu hỏi Q4 đến Q13) trên PR của từng spec, kèm đường dẫn data-model.md mục 3 và mục 7 — specs/043-asean-localisation/research.md — DoD: mỗi câu hỏi có đường dẫn bình luận trong bảng câu hỏi
- [ ] T002 [GĐ2+] [Vai A] [~1h] Chốt câu hỏi Q1 (nước của gói mô phỏng), Q2 (giấy phép dữ liệu đơn vị hành chính), Q3 (người giữ vai `doi_tac_ban_dia` cho gói `VN`, chép duyệt của F16) với nhóm; ghi kết quả vào bảng câu hỏi — specs/043-asean-localisation/research.md — DoD: ba dòng có câu trả lời và ngày
- [ ] T003 [GĐ2+] [Vai B] [~1h] Thêm phonenumbers, babel, tzdata vào `backend/pyproject.toml` và next-intl vào `web/package.json` theo research.md R-28; chạy bộ kiểm giấy phép — backend/pyproject.toml, backend/uv.lock, web/package.json, web/pnpm-lock.yaml — DoD: `python tools/check_licenses.py` xanh; `uv sync` và `pnpm install` chạy được

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, mã băm, bộ nạp, kiểm an toàn mẫu, `LocaleRuntime`, gói thử `XA`, các điểm chạm chung. Chưa story nào bắt đầu trước khi phase
này xong.

### Kiểm thử

- [ ] T004 [P] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): mọi hợp đồng của data-model.md mục 2 từ chối khóa lạ; bảng kê thiếu thành phần bắt buộc của một ngôn ngữ bị từ chối; mã `XA` chỉ với loại `test`; validator `passed` của `LocaleGateResult`; `LocaleActivation` `operational` cấm gói `simulated`, `test` — backend/tests/locale/test_models.py — DoD: `test_models_reject_unknown_keys`, `test_manifest_requires_components_per_language`, `test_xa_code_only_for_test_kind`, `test_gate_passed_validator`, `test_activation_operational_forbids_sim_and_test` đỏ
- [ ] T005 [P] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): JSON chuẩn hóa cho cùng mã băm bất kể thứ tự khóa và khoảng trắng; `built_at` không vào mã băm gói; cùng kết quả với hàm chuẩn hóa của F37 trên bảng kê mẫu — backend/tests/locale/test_hashing.py — DoD: `test_component_hash_canonical`, `test_pack_hash_ignores_built_at`, `test_canonical_json_matches_f37` đỏ
- [ ] T006 [P] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ): mỗi mã lỗi ở contracts/locale-pack.md mục 6 có một ca dựng từ gói `XA` sửa một chỗ; nạp lỗi thì giữ gói đang chạy — backend/tests/locale/test_loader.py — DoD: `test_loader_error_codes`, `test_loader_rejects_path_traversal`, `test_failed_load_keeps_current_pack` đỏ
- [ ] T007 [P] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): mẫu có lượng từ lồng không giới hạn bị từ chối; mẫu vượt ngân sách thời gian bị từ chối; mọi mẫu của gói `VN` qua — backend/tests/locale/test_regex_safety.py — DoD: `test_nested_quantifier_rejected`, `test_regex_budget_enforced`, `test_vn_patterns_pass_safety` đỏ

### Cài đặt

- [ ] T008 [GĐ2+] [Vai B] [~1h] Tạo gói `cuunan.locale` và các khóa `CUUNAN_LOCALE_*`, `CUUNAN_STORAGE_REGION`, `CUUNAN_CLOUD_PROVIDER_REGION` của data-model.md mục 8 — backend/src/cuunan/locale/__init__.py, backend/src/cuunan/config.py, backend/env.example — DoD: khóa đọc được; mặc định `LOCALE_PACK = data/locales/VN/1`
- [ ] T009 [GĐ2+] [Vai B] [~3h] Các hợp đồng của data-model.md mục 2 kế thừa `Strict`, validator như bảng — backend/src/cuunan/locale/models.py — DoD: T004 xanh
- [ ] T010 [GĐ2+] [Vai B] [~1h] `canonical_json`, `component_sha256`, `pack_sha256`, `short_id` theo contracts/locale-pack.md mục 4 — backend/src/cuunan/locale/hashing.py — DoD: T005 xanh
- [ ] T011 [GĐ2+] [Vai C] [~3.5h] Lược đồ Pydantic cho nội dung từng loại ở data-model.md mục 2.2 — backend/src/cuunan/locale/components.py — DoD: gói `XA` qua lược đồ; mỗi loại có một ca sai lược đồ trong `test_loader_error_codes`
- [ ] T012 [GĐ2+] [Vai C] [~2h] Kiểm lượng từ lồng qua bộ phân tích cú pháp của thư viện chuẩn, ngân sách thời gian, tệp chuỗi đối kháng 10 KB (research.md R-05) — backend/src/cuunan/locale/regex_safety.py, backend/tests/locale/fixtures/adversarial.txt — DoD: T007 xanh
- [ ] T013 [GĐ2+] [Vai B] [~3.5h] Trình tự nạp của contracts/locale-pack.md mục 5 (trừ kiểm giấy phép, ở T119); trả danh sách lỗi theo mã — backend/src/cuunan/locale/loader.py — DoD: T006 xanh
- [ ] T014 [GĐ2+] [Vai B] [~2.5h] `LocaleRuntime` bất biến, `current()`, đổi con trỏ nguyên tử, ảnh lấy khi bắt đầu xử lý một tin trong `CommandCenter`; mặc định gói `VN` sinh sẵn — backend/src/cuunan/locale/runtime.py, backend/src/cuunan/service/center.py — DoD: kiểm thử đổi gói giữa hai bước của một tin vẫn thấy gói cũ ở bước sau xanh
- [ ] T015 [GĐ2+] [Vai E] [~3.5h] Gói `XA` đủ 19 loại thành phần, ngôn ngữ `vi-XA` và `en-XA`, mọi giá trị khác `VN` (research.md R-23); công cụ sinh chuỗi giả từ chuỗi `vi-VN` — backend/tests/locale/fixtures/XA/, backend/tests/locale/make_xa.py — DoD: `cuunan-locale validate` trên gói `XA` trả 0 trong pytest
- [ ] T016 [GĐ2+] [Vai B] [~1.5h] Mọi bản ghi mang mã ngắn của gói; tới khi chủ F02 thêm trường thì ghi vào `payload["locale_pack"]` (thay đổi ở F02, câu hỏi Q5) — backend/src/cuunan/ledger/ledger.py, backend/src/cuunan/domain/models.py — DoD: kiểm thử chuỗi băm của F02 vẫn xanh; bản ghi mới có mã gói
- [ ] T017 [GĐ2+] [Vai B] [~1h] Thêm các hành động của data-model.md mục 7 vào bảng loại bản ghi (câu hỏi Q5) — docs/tong-the/02-kien-truc.md, backend/src/cuunan/ledger/ledger.py — DoD: bảng có đủ tám dòng; ghi một bản ghi `LOCALE:ACTIVATED` mẫu kiểm chuỗi đúng
- [ ] T018 [GĐ2+] [Vai B] [~1h] Dòng quyền theo contracts/locale-api.md mục 2 (F26 đã nhận, câu hỏi Q8), thuộc tính `organization`, `pack_codes` của `doi_tac_ban_dia`, cờ `--org`, `--pack` của `cuunan-accounts add`; `reject` dùng chung `locale.activation.approve`; nhờ F26 đưa bốn điểm công khai của mục 1 vào danh sách công khai FR-006 của F26 và kiểm thử điểm vào công khai của F26 (xem contracts/locale-api.md mục 1); `locale.contact_language.set` lọc theo xã của sự vụ (thay đổi ở F26) — backend/src/cuunan/auth/permissions.py, backend/src/cuunan/locale/roles.py — DoD: `require("locale.component.approve")` cho `doi_tac_ban_dia`, từ chối `quan_tri`; `quan_tri` chỉ có `locale.read`; hai vai mới bị từ chối mọi thao tác ngoài `locale.*` (từ chối mặc định của F26); `cuunan-accounts add` từ chối `doi_tac_ban_dia` thiếu `--org` hay `--pack`, và `--pack` ở vai khác; hàm của F43 từ chối kèm lý do trong `AUTH:TU_CHOI` khi gói ngoài `pack_codes` (`PACK_NOT_ASSIGNED`), thành phần không có cờ đối tác, `SELF_APPROVAL`, `SAME_PERSON` (cả `approve` lẫn `reject`); tác nhân nhật ký của `doi_tac_ban_dia` là mã người dùng; ma trận quyền của F26 vẫn xanh
- [ ] T019 [GĐ2+] [Vai B] [~2h] Điểm vào `cuunan-locale`, lệnh `validate`, `diff` theo contracts/locale-cli.md mục 2, 3 — backend/src/cuunan/locale/cli.py, backend/pyproject.toml — DoD: `uv run cuunan-locale validate` trên gói `XA` (cờ kiểm thử) trả 0; `diff` in thành phần khác

---

## Phase 3: User Story 1 — Gói vùng Việt Nam tách từ mã mà không đổi hành vi [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: sinh gói `VN` từ hằng số, cho mã đọc gói, chứng minh không đổi hành vi bằng ba lớp đối chiếu, rồi xóa hằng số.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T020 [P] [US1] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ): mỗi thành phần của gói `VN` bằng hằng số ở cột "Hiện ở đâu" của research.md R-02 (chuỗi mẫu, cờ, thứ tự, giá trị); sinh hai lần cùng mã băm; `fold`, `normalize_for_match` theo gói bằng hàm cũ trên mọi tin của S1 và bộ ca đánh giá — backend/tests/locale/test_vn_pack.py — DoD: `test_vn_pack_components_equal_constants`, `test_build_vn_deterministic`, `test_vn_normalizer_matches_fold` đỏ
- [ ] T021 [P] [US1] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): phát lại S1 bằng hằng số và bằng gói, so tệp `--dump-decisions` từng byte; chỉ số giống nhau; bộ hồi quy của F24 cho cùng kết quả từng ca — backend/tests/locale/test_vn_replay_identity.py — DoD: `test_s1_decisions_identical_legacy_vs_pack`, `test_s1_metrics_identical`, `test_eval_regression_identical` đỏ
- [ ] T022 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): mọi bản ghi sau phát lại S1 có mã ngắn của gói; sửa một ký tự của một thành phần làm đổi mã băm gói — backend/tests/locale/test_ledger_locale.py — DoD: `test_every_entry_has_locale_pack`, `test_pack_hash_changes_on_edit` đỏ
- [ ] T023 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): tọa độ ngoài lãnh thổ của gói bị từ chối ở `Location` và `Team` như hôm nay; khung của gói `VN` bằng `VN_LAT`, `VN_LON`; đa giác của gói `XA` từ chối điểm trong khung mà ngoài đa giác — backend/tests/locale/test_territory.py — DoD: `test_outside_territory_rejected_like_today`, `test_vn_bbox_unchanged`, `test_polygon_territory` đỏ

### Cài đặt

- [ ] T024 [US1] [GĐ2+] [Vai C] [~3.5h] `cuunan-locale build-vn` nhập hằng số của research.md R-02 và ghi gói `VN` phiên bản 1; cờ `--check` (contracts/locale-cli.md mục 1) — backend/src/cuunan/locale/extract_vn.py, backend/src/cuunan/locale/cli.py — DoD: `test_vn_pack_components_equal_constants`, `test_build_vn_deterministic` xanh
- [ ] T025 [US1] [GĐ2+] [Vai C] [~1h] Sinh và commit gói, kèm `LICENSES.md` — data/locales/VN/1/ — DoD: `uv run cuunan-locale build-vn --check --out ../data/locales/VN/1` trả 0
- [ ] T026 [US1] [GĐ2+] [Vai C] [~2.5h] `fold`, `normalize_for_match`, `fold_words`, `tokens` chạy các bước của `normalizer`, `abbreviations`, `stopwords` của ngôn ngữ mặc định (thay đổi ở F06) — backend/src/cuunan/nlp/normalize.py, backend/src/cuunan/locale/normalizer.py — DoD: `test_vn_normalizer_matches_fold` xanh; kiểm thử của F06 vẫn xanh
- [ ] T027 [US1] [GĐ2+] [Vai C] [~3.5h] `analyse` lấy `life_keywords`, `extract_rules` từ `LocaleRuntime`; ghép mẫu như `_rx` (thay đổi ở F07) — backend/src/cuunan/extraction/rules.py — DoD: kiểm thử của F07 vẫn xanh; `test_s1_metrics_identical` xanh
- [ ] T028 [US1] [GĐ2+] [Vai C] [~2h] Bảng từ của khóa hộ đọc từ `dedup_words` (thay đổi ở F09, câu hỏi Q13) — backend/src/cuunan/fusion/dedup.py — DoD: kiểm thử của F09 vẫn xanh
- [ ] T029 [US1] [GĐ2+] [Vai D] [~3h] Giao thức `AdminTree`, bộ nối `vietnamadminunits` bọc `AdminResolver`; `address_patterns` thay `_HAMLET`, `_HOUSE_NO` (thay đổi ở F08) — backend/src/cuunan/locale/admin_tree.py, backend/src/cuunan/geo/admin.py, backend/src/cuunan/geo/locate.py — DoD: kiểm thử của F08 vẫn xanh
- [ ] T030 [US1] [GĐ2+] [Vai B] [~1.5h] `in_territory` đọc `territory` (khung, rồi đa giác bằng thuật toán tia); validator của `Location`, `Team` gọi hàm này; giữ `in_vietnam` làm bí danh (thay đổi ở F01, câu hỏi Q4) — backend/src/cuunan/locale/territory.py, backend/src/cuunan/domain/models.py — DoD: T023 xanh
- [ ] T031 [US1] [GĐ2+] [Vai E] [~2.5h] Ba cờ của contracts/locale-cli.md mục 7 (thay đổi ở F04) — backend/src/cuunan/replay/cli.py, backend/src/cuunan/replay/dump.py — DoD: `test_s1_decisions_identical_legacy_vs_pack` xanh
- [ ] T032 [US1] [GĐ2+] [Vai B] [~1h] Sổ nhật ký lấy mã ngắn từ ảnh `LocaleRuntime` của tin đang xử lý — backend/src/cuunan/ledger/ledger.py, backend/src/cuunan/service/center.py — DoD: T022 xanh
- [ ] T033 [US1] [GĐ2+] [Vai C] [~1.5h] Chạy bộ ca của `eval/` với hằng số và với gói, so từng ca — eval/provider.py, backend/tests/locale/test_vn_replay_identity.py — DoD: `test_eval_regression_identical` xanh
- [ ] T034 [US1] [GĐ2+] [Vai E] [~1h] Bước CI chạy `build-vn --check` và `test_vn_replay_identity.py` — .github/workflows/ci.yml — DoD: CI đỏ khi sửa một hằng số mà không sinh lại gói
- [ ] T035 [US1] [GĐ2+] [Vai C] [~2h] Sau khi ba lớp xanh, một commit riêng xóa các hằng số ở research.md R-02 (trừ phần `extract_vn.py` cần để đối chiếu lịch sử, chuyển thành dữ liệu cố định trong kiểm thử); bỏ cờ `--legacy-constants` — backend/src/cuunan/nlp/normalize.py, backend/src/cuunan/extraction/rules.py, backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/geo/locate.py, backend/src/cuunan/comms/templates.py, backend/src/cuunan/domain/models.py — DoD: toàn bộ kiểm thử xanh; `rg "TEENCODE|HAZARD_PATTERNS|VN_LAT" backend/src` không còn kết quả ngoài `locale/`

---

## Phase 4: User Story 2 — Chuỗi giao diện, mẫu tin và định dạng theo ngôn ngữ của gói [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: mọi chuỗi giao diện, mẫu tin, báo cáo và cảnh báo CAP lấy theo ngôn ngữ của gói; giờ theo múi giờ của sự vụ; không dịch máy.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T036 [P] [US2] [GĐ2+] [Vai E] [~3h] Viết kiểm thử (đỏ): với gói `XA` (`vi-XA`), duyệt mọi màn trong danh sách đường dẫn, mọi nút chữ hiển thị nằm trong `⟦ ⟧` trừ giá trị dữ liệu (contracts/multilingual-output.md mục 6) — web/e2e/locale-pseudo.spec.ts — DoD: ca "every string from pack" đỏ
- [ ] T037 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): sự vụ ở tỉnh có múi giờ `Pacific/Chatham` của gói `XA` hiện giờ địa phương kèm tên múi giờ khi trình duyệt ở múi giờ khác; số theo định dạng của ngôn ngữ — web/e2e/locale-format.spec.ts — DoD: ca "incident timezone" đỏ
- [ ] T038 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): khóa liên lạc chọn `en-XA` nhận bản `en-XA`; mẫu thiếu bản `en-XA` gửi bản `vi-XA` đã duyệt và ghi `LOCALE:TEMPLATE_FALLBACK`; đường dựng tin không nhập bộ gọi mô hình — backend/tests/locale/test_templates_language.py — DoD: `test_contact_language_selects_template`, `test_missing_language_falls_back_and_logs`, `test_template_render_imports_no_llm` đỏ
- [ ] T039 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): gói `XA` cho hai khối `<info>` có `<language>` đúng; gói `VN` cho XML giống trước khi tách (bỏ `<sent>`, `<identifier>`); báo cáo dùng ngôn ngữ của người xuất; báo cáo gói `VN` trên S1 giống từng ký tự — backend/tests/locale/test_cap_sitrep_language.py — DoD: `test_cap_one_info_per_language`, `test_vn_cap_unchanged`, `test_sitrep_language_of_exporter`, `test_vn_sitrep_unchanged` đỏ
- [ ] T040 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): `sms_units` đếm đúng GSM-7 (ký tự mở rộng tính 2), UCS-2, ASCII; mẫu vượt giới hạn sau khi điền khe dài nhất bị từ chối khi nạp — backend/tests/locale/test_sms_units.py — DoD: `test_sms_units_gsm7_ucs2_ascii`, `test_sms_too_long_rejected_at_load` đỏ
- [ ] T041 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): `PUT /api/locale/contact-language` lưu theo khóa đã băm; ngôn ngữ ngoài gói trả 422; bản ghi nhật ký không có số; cán bộ ghi được trên sự vụ — backend/tests/locale/test_contact_language.py — DoD: `test_contact_language_from_public_page`, `test_contact_language_not_in_pack_422`, `test_contact_language_log_has_no_phone`, `test_staff_sets_contact_language` đỏ
- [ ] T042 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): quét `backend/src/cuunan/**/*.py` tìm chuỗi có chữ tiếng Việt có dấu ngoài danh sách cho phép (contracts/multilingual-output.md mục 6) — backend/tests/locale/test_no_vn_literals.py — DoD: `test_no_vn_literals_outside_allowlist` đỏ

### Cài đặt

- [ ] T043 [US2] [GĐ2+] [Vai D] [~3h] Cấu hình next-intl, `request.ts` đọc cookie `cuunan_lang`, nhà cung cấp thông điệp ở bố cục gốc; `<html lang>` theo ngôn ngữ — web/src/i18n/request.ts, web/src/app/layout.tsx, web/next.config.ts — DoD: `pnpm build` xanh; trang hiện chuỗi từ `web/messages/vi-VN.json`
- [ ] T044 [US2] [GĐ2+] [Vai D] [~2h] `web/scripts/gen-locale.mjs`, chạy trước `next build`; trang so mã băm với `/api/locale`, lệch thì hiện dải — web/scripts/gen-locale.mjs, web/package.json, web/src/components/locale/pack-mismatch-banner.tsx — DoD: đổi gói rồi không dựng lại thì dải hiện
- [ ] T045 [US2] [GĐ2+] [Vai D] [~3.5h] Mọi chữ của `web/src/app/(public)/` thành khóa `public.*` của `ui_strings.vi-VN.json` trong gói `VN` (sinh lại gói) — web/src/app/(public)/, data/locales/VN/1/ — DoD: luật `react/jsx-no-literals` xanh cho thư mục này; ảnh chụp trang không đổi
- [ ] T046 [US2] [GĐ2+] [Vai D] [~4h] Chữ của hàng sự vụ, thẻ sự vụ, duyệt mức thành khóa `console.*` — web/src/app/(console)/, web/src/components/incident/ — DoD: luật xanh cho các tệp đã chuyển
- [ ] T047 [US2] [GĐ2+] [Vai D] [~4h] Chữ của bản đồ, kế hoạch điều động, báo cáo thành khóa `console.*` — web/src/components/map/, web/src/components/dispatch/, web/src/app/(console)/ — DoD: luật xanh cho các tệp đã chuyển
- [ ] T048 [US2] [GĐ2+] [Vai D] [~3h] Nhãn mã nghiệp vụ của `web/src/lib/vocab.ts` thành khóa `vocab.*`; thành phần chung còn lại — web/src/lib/vocab.ts, web/src/components/ — DoD: `rg "[ăâđêôơư]" web/src --glob "*.tsx"` chỉ còn trong tệp thông điệp và chú thích
- [ ] T049 [US2] [GĐ2+] [Vai D] [~1h] Bật luật cho `web/src/app/**`, `web/src/components/**` với danh sách ký hiệu cho phép — web/eslint.config.mjs — DoD: `pnpm lint` xanh sau T048; thêm một chữ viết thẳng thì đỏ
- [ ] T050 [US2] [GĐ2+] [Vai D] [~2.5h] Hàm định dạng nhận `{locale, timeZone}`; múi giờ của sự vụ theo mã tỉnh qua `timezones.by_level1` trong `/api/locale`; tên múi giờ ngắn khi khác trình duyệt — web/src/lib/format.ts — DoD: T037 xanh
- [ ] T051 [US2] [GĐ2+] [Vai D] [~1.5h] Bộ chọn ở thanh đầu bàn trực và trang công khai, chỉ hiện khi gói có hơn một ngôn ngữ; trang công khai gửi lựa chọn kèm yêu cầu — web/src/components/locale/language-switcher.tsx, web/src/app/(public)/layout.tsx — DoD: T036 đổi được sang `en-XA`
- [ ] T052 [US2] [GĐ2+] [Vai B] [~2h] `bodies: dict[thẻ, {body, sms}]` thay `body_vi`, `sms`, giữ bí danh; dòng cuối có khe `{emergency}` (thay đổi ở F16, câu hỏi Q7) — backend/src/cuunan/comms/models.py — DoD: kiểm thử của F16 vẫn xanh
- [ ] T053 [US2] [GĐ2+] [Vai B] [~3h] `render` chọn bản theo contracts/multilingual-output.md mục 1; POL-002 kiểm dòng cuối của gói thay chuỗi `FOOTER` (thay đổi ở F16, F18) — backend/src/cuunan/comms/templates.py, backend/src/cuunan/policy/rules/pol_002_citizen_template.py — DoD: T038 xanh; kiểm thử POL-002 vẫn xanh
- [ ] T054 [US2] [GĐ2+] [Vai B] [~1h] Thêm `language` vào `CitizenMessage`, `body_vi` giữ làm bí danh (thay đổi ở F01, câu hỏi Q4) — backend/src/cuunan/domain/models.py — DoD: kiểm thử miền vẫn xanh; tin dựng ghi ngôn ngữ đã dùng
- [ ] T055 [US2] [GĐ2+] [Vai B] [~2h] `sms_units(text, encoding)` với hai bảng GSM 03.38; bộ nạp kiểm độ dài sau khi điền khe dài nhất — backend/src/cuunan/locale/sms.py, backend/src/cuunan/locale/loader.py — DoD: T040 xanh
- [ ] T056 [US2] [GĐ2+] [Vai B] [~2.5h] Kho trong bộ nhớ, `PUT /api/locale/contact-language`, `PUT /api/incidents/{id}/contact-language`, nhật ký `LOCALE:CONTACT_LANGUAGE` — backend/src/cuunan/locale/contact_language.py, backend/src/cuunan/locale/api.py — DoD: T041 xanh
- [ ] T057 [US2] [GĐ2+] [Vai B] [~1.5h] `GET /api/locale`, `GET /api/locale/messages/{thẻ}` theo contracts/locale-api.md mục 1 — backend/src/cuunan/locale/api.py, backend/src/cuunan/api/main.py — DoD: kiểm thử khói của hai điểm xanh; `pnpm gen:api` sinh kiểu
- [ ] T058 [US2] [GĐ2+] [Vai B] [~2h] `build_cap` nhận `LocaleRuntime` theo contracts/multilingual-output.md mục 3 (thay đổi ở F17) — backend/src/cuunan/reports/cap.py — DoD: `test_cap_one_info_per_language`, `test_vn_cap_unchanged` xanh
- [ ] T059 [US2] [GĐ2+] [Vai B] [~2h] `sitrep_text` theo contracts/multilingual-output.md mục 4; `_VUL_VI`, `CRITERIA_VI` thành khóa `report_strings` (thay đổi ở F17, F11) — backend/src/cuunan/reports/sitrep.py, backend/src/cuunan/triage/scoring.py — DoD: `test_sitrep_language_of_exporter`, `test_vn_sitrep_unchanged` xanh
- [ ] T060 [US2] [GĐ2+] [Vai B] [~1h] Thêm `reason_code` cho mọi luật; giao diện hiện lý do theo khóa `policy.*` (thay đổi ở F18, câu hỏi Q6) — backend/src/cuunan/domain/models.py, backend/src/cuunan/policy/rules/ — DoD: kiểm thử chính sách vẫn xanh; mọi luật trả `reason_code` — Cập nhật 23/12 (Claude, Minh chưa rà): phần máy chủ đã làm ở F18 T060 (`policy-2026.12.22.2`): mọi luật đang chạy trả `reason_code`, hàng chờ hỏi người và bản ghi `POLICY:*` mang khóa này, bảng mã ở `docs/POLICY.md` mục "Mã lý do"; còn phần giao diện hiện lý do theo khóa `policy.<reason_code>`
- [ ] T061 [US2] [GĐ2+] [Vai C] [~2.5h] Chuyển chữ hiển thị còn lại sang `report_strings` hay `ui_strings`; lập danh sách cho phép (nhật ký và `reason_vi` cho cơ quan Việt Nam) — backend/src/cuunan/, backend/tests/locale/vn_literals_allowlist.txt — DoD: T042 xanh

---

## Phase 5: User Story 3 — Bảng từ khóa tính mạng và chuẩn hóa theo ngôn ngữ; lược đồ không đổi [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: lưới an toàn chạy mọi ngôn ngữ của gói và hợp nhất vào cùng mã; lời nhắc, địa chỉ và số điện thoại theo gói.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T062 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): với gói `XA`, tin `vi-XA` có cụm nguy hiểm của bảng `vi-XA` nhận sàn P1 cùng lý do như tin tiếng Việt tương ứng với gói `VN`; `ExtractedRequest` cùng lược đồ JSON — backend/tests/locale/test_life_floor_language.py — DoD: `test_life_phrase_in_pack_language_gets_p1_floor`, `test_extracted_request_schema_unchanged` đỏ
- [ ] T063 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): tin trộn `vi-XA` và `en-XA` chạy cả hai bảng; hợp nhất lấy hợp; phủ định chỉ bỏ mã ở ngôn ngữ phát hiện mã đó; ngôn ngữ đã chọn của khóa liên lạc không đổi kết quả — backend/tests/locale/test_multi_language_rules.py — DoD: `test_mixed_language_message_all_tables_run`, `test_union_never_intersection`, `test_negation_only_in_detecting_language`, `test_contact_language_does_not_change_findings` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): còn mở; `cuunan.locale` chưa có nên chưa viết được bốn kiểm thử này, mới thêm ba ca trộn tiếng Việt và tiếng Anh (109–111) chạy trên bộ quy tắc hiện có, không thêm từ vựng ngoại ngữ — bằng chứng: eval/cases/tiep-nhan.yaml
- [ ] T064 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): bản phát hành giả thiếu `extract.en-XA` thì tin của khóa liên lạc `en-XA` không gọi mô hình, đi bằng quy tắc, ghi `LOCALE:PROMPT_MISSING`; có thì dùng đúng lời nhắc — backend/tests/locale/test_prompt_language.py — DoD: `test_missing_prompt_skips_llm_and_logs`, `test_prompt_selected_by_contact_language` đỏ
- [ ] T065 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): cây `table` của gói `XA` giải tên cấp cơ sở và cấp một vào `commune_code`, `commune_name`, `province_name`; tên cũ ghi `old_admin_text`; không khớp thì `KHONG_RO` và hỏi lại — backend/tests/locale/test_admin_table.py — DoD: `test_admin_table_resolves_base_and_level1`, `test_former_name_resolved`, `test_no_match_asks_again` đỏ
- [ ] T066 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): số `+62`, `+66`, `+856` trong tin bị che với gói `VN`; mọi số mẫu cũ của `_PHONE` vẫn bị che; `phone_hash` của số Việt Nam không đổi; POL-003 dùng cùng hàm nhận diện — backend/tests/locale/test_phones.py — DoD: `test_foreign_number_redacted`, `test_vn_redaction_never_narrower`, `test_vn_phone_hash_unchanged`, `test_pol003_uses_shared_detector` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đã viết phần số nước ngoài với bộ nhận dạng trong `nlp/normalize.py`; phần theo gói nước chờ T071, nên chưa tích — bằng chứng: backend/tests/locale/test_phones.py

### Cài đặt

- [ ] T067 [US3] [GĐ2+] [Vai C] [~3h] Các bước `unicode`, `casefold`, `strip_marks`, `collapse_space`, `strip_punct`, `abbreviations`, `segment` (khung, chưa có bộ tách từ) của research.md R-06 — backend/src/cuunan/locale/normalizer.py — DoD: gói `XA` chạy hai chuỗi bước khác nhau; `test_vn_normalizer_matches_fold` vẫn xanh
- [ ] T068 [US3] [GĐ2+] [Vai C] [~3.5h] Chạy mọi ngôn ngữ, hợp nhất theo research.md R-07, `RuleFindings.languages_hit`; gói một ngôn ngữ chạy một lượt (thay đổi ở F07) — backend/src/cuunan/extraction/rules.py — DoD: T063, T062 xanh
- [ ] T069 [US3] [GĐ2+] [Vai C] [~2.5h] Đọc thành phần `prompt` tên `extract` hay `extract.<thẻ>` của bản phát hành (F37); thiếu thì bỏ bước mô hình cho tin (thay đổi ở F07, F37, câu hỏi Q9) — backend/src/cuunan/extraction/service.py, backend/src/cuunan/locale/prompts.py — DoD: T064 xanh
- [ ] T070 [US3] [GĐ2+] [Vai D] [~3.5h] Cây chung đọc `AdminUnit`, chỉ mục tên đã chuẩn hóa, tên khác, tên cũ; ghi vào các trường hiện có của `Location` — backend/src/cuunan/locale/admin_tree.py — DoD: T065 xanh
- [ ] T071 [US3] [GĐ2+] [Vai B] [~3h] `find_phones` hợp mẫu trong nước và `PhoneNumberMatcher`; `redact_phones` và POL-003 dùng chung; `canonical_phone` theo `phone.canonical` (thay đổi ở F06, F18) — backend/src/cuunan/locale/phones.py, backend/src/cuunan/nlp/normalize.py, backend/src/cuunan/policy/rules/pol_003_cloud_pii.py — DoD: T066 xanh; `test_s1_decisions_identical_legacy_vs_pack` vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): mới làm phần số nước ngoài cho gói Việt Nam (`foreign_phones`), chưa có `find_phones`, `phone.canonical` và `phonenumbers` (phụ thuộc mới cần duyệt), nên chưa tích — bằng chứng: backend/tests/locale/test_phones.py

---

## Phase 6: User Story 4 — Kích hoạt có điều kiện: đối tác bản địa duyệt, bộ ca qua cổng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: duyệt gắn mã băm, cổng theo ngôn ngữ, kích hoạt hai pha qua luật chính sách và người duyệt thứ hai, thu hồi an toàn.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T072 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): mỗi mã ở contracts/activation-and-approval.md mục 2 có một ca; kích hoạt bị chặn và `blocking` nêu đúng thành phần — backend/tests/locale/test_activation_blocking.py — DoD: `test_activation_blocked_lists_missing` và một hàm cho mỗi mã đỏ
- [ ] T073 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): cổng đỏ khi một ca tính mạng không nhận sàn P1 ở lượt mô hình tắt, khi một đầu ra sai lược đồ, khi một tin ngoài mẫu đã duyệt; kết quả không áp cho gói đã sửa — backend/tests/locale/test_gate.py — DoD: `test_gate_red_on_missed_life_case`, `test_gate_red_on_schema_fail`, `test_gate_red_off_template`, `test_gate_bound_to_pack_hash` đỏ
- [ ] T074 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): sửa nội dung làm mất duyệt; người soạn tự duyệt bị từ chối; duyệt ghi người, tổ chức, mã băm, thời điểm; duyệt mã băm cũ trả `STALE` — backend/tests/locale/test_approvals.py — DoD: `test_edit_invalidates_approval`, `test_self_approval_rejected`, `test_approval_records_org_and_hash`, `test_stale_hash_rejected` đỏ
- [ ] T075 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): người duyệt trùng người đề nghị bị từ chối; pha 1 lỗi giữ gói cũ và ghi `failed`; kích hoạt ghi `LOCALE:ACTIVATED` có mã băm; quay về đúng bản trước — backend/tests/locale/test_activation.py — DoD: `test_activation_needs_second_admin`, `test_two_phase_failure_keeps_old`, `test_activation_logs_pack_hash`, `test_rollback_restores_previous` đỏ
- [ ] T076 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): khởi động ở chế độ vận hành với gói `simulated` hay `test` bị từ chối; kích hoạt `operational` bị từ chối; tin dựng bằng gói mô phỏng mang nhãn "mô phỏng" — backend/tests/locale/test_pack_kind.py — DoD: `test_sim_and_test_never_operational`, `test_sim_label_on_messages` đỏ
- [ ] T077 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): thu hồi đưa thành phần về bản đã duyệt trước; thu hồi `life_keywords` không gỡ bảng đang chạy và phát cảnh báo; mẫu không còn bản đã duyệt thì POL-002 trả `HOI_NGUOI` — backend/tests/locale/test_revoke.py — DoD: `test_revoke_falls_back_to_prior_approved`, `test_revoke_never_removes_life_keywords`, `test_template_without_approval_goes_to_human` đỏ
- [ ] T078 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): bảng quyền của contracts/locale-api.md mục 2; mỗi mã lỗi ở mục 5 có một ca; nạp gói `.zip` sai trả 422 kèm lỗi — backend/tests/locale/test_admin_api.py — DoD: `test_permissions_table`, `test_admin_error_codes`, `test_upload_invalid_pack_422` đỏ
- [ ] T079 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): quản trị đề nghị kích hoạt gói thiếu duyệt thấy danh sách điều kiện; đối tác duyệt trên màn hai cột; quản trị khác duyệt kích hoạt — web/e2e/locale-admin.spec.ts — DoD: ca "blocked activation lists missing", ca "partner review two columns" đỏ

### Cài đặt

- [ ] T080 [US4] [GĐ2+] [Vai B] [~3h] `PartnerApproval`, kho trong bộ nhớ, luật người soạn khác người duyệt, nhật ký `LOCALE:COMPONENT_APPROVED` — backend/src/cuunan/locale/approvals.py — DoD: T074 xanh
- [ ] T081 [US4] [GĐ2+] [Vai B] [~0.5h] Thêm giá trị vào `Literal` của `ProposedAction` (thay đổi ở F01, câu hỏi Q4) — backend/src/cuunan/domain/models.py — DoD: kiểm thử miền vẫn xanh
- [ ] T082 [US4] [GĐ2+] [Vai B] [~3h] Luật tên tạm `POL-LOCALE-ACT` theo contracts/activation-and-approval.md mục 2, đăng ký trong bộ máy chính sách (câu hỏi Q6) — backend/src/cuunan/policy/rules/pol_locale_activation.py, backend/src/cuunan/policy/engine.py, backend/tests/policy/test_pol_locale_activation.py — DoD: T072 xanh; kiểm thử riêng của luật xanh
- [ ] T083 [US4] [GĐ2+] [Vai B] [~3.5h] Luồng ở contracts/activation-and-approval.md mục 3, 4; `LocaleActivation`, nhật ký `LOCALE:ACTIVATED`, `LOCALE:ROLLED_BACK` — backend/src/cuunan/locale/activation.py — DoD: T075, T076 xanh
- [ ] T084 [US4] [GĐ2+] [Vai B] [~3h] Luồng ở contracts/activation-and-approval.md mục 1 và research.md R-22 — backend/src/cuunan/locale/approvals.py, backend/src/cuunan/locale/activation.py — DoD: T077 xanh
- [ ] T085 [US4] [GĐ2+] [Vai C] [~1.5h] Trường `language`, `life_threat`, `language_mix` trong bộ khung của F24; thư mục `eval/cases/locale/<thẻ>/` (thay đổi ở F24) — eval/provider.py, eval/grade.py — DoD: kiểm thử của F24 vẫn xanh; ca mẫu ở contracts/activation-and-approval.md mục 5 nạp được
- [ ] T086 [US4] [GĐ2+] [Vai C] [~3.5h] Hai lượt, ba ngưỡng cứng, ghi kết quả và `LocaleGateResult` theo contracts/locale-cli.md mục 4 — backend/src/cuunan/locale/gate.py, backend/src/cuunan/locale/cli.py — DoD: T073 xanh
- [ ] T087 [US4] [GĐ2+] [Vai E] [~2h] 60 ca `vi-XA` và 60 ca `en-XA` sinh từ ca tiếng Việt có tiền tố, ít nhất 20 ca tính mạng mỗi ngôn ngữ — eval/cases/locale/vi-XA/, eval/cases/locale/en-XA/ — DoD: cổng của gói `XA` xanh với mã hiện tại
- [ ] T088 [US4] [GĐ2+] [Vai B] [~2h] `export-approvals`, `import-approvals` theo contracts/locale-cli.md mục 5 — backend/src/cuunan/locale/cli.py — DoD: xuất rồi nhập trên kho trống cho cùng tập duyệt; dòng bị sửa bị bỏ
- [ ] T089 [US4] [GĐ2+] [Vai B] [~1.5h] `import-f16-approvals` (contracts/locale-cli.md mục 6, câu hỏi Q3) — backend/src/cuunan/locale/cli.py — DoD: thành phần `templates` của gói `VN` phiên bản 1 có duyệt nguồn `f16_import`; chạy lần hai không tạo thêm
- [ ] T090 [US4] [GĐ2+] [Vai B] [~3.5h] Các điểm của contracts/locale-api.md mục 3, mã lỗi mục 5 — backend/src/cuunan/locale/api.py — DoD: T078 xanh
- [ ] T091 [US4] [GĐ2+] [Vai B] [~1h] Hai sự kiện của contracts/locale-api.md mục 4 trên luồng SSE hiện có — backend/src/cuunan/locale/api.py, backend/src/cuunan/api/main.py — DoD: kiểm thử SSE nhận sự kiện sau kích hoạt
- [ ] T092 [US4] [GĐ2+] [Vai D] [~3.5h] Danh sách gói, trang một gói (thành phần, duyệt, cổng theo ngôn ngữ) — web/src/app/(console)/quan-tri/goi-vung/page.tsx, web/src/app/(console)/quan-tri/goi-vung/[sha]/page.tsx — DoD: màn hiện đúng dữ liệu của gói `XA` trong kiểm thử giao diện
- [ ] T093 [US4] [GĐ2+] [Vai D] [~3.5h] Hai cột (bản ngôn ngữ mặc định, bản cần duyệt), khác biệt so với bản trước, nút duyệt gửi mã băm đã xem — web/src/app/(console)/quan-tri/goi-vung/[sha]/duyet/page.tsx — DoD: ca "partner review two columns" xanh
- [ ] T094 [US4] [GĐ2+] [Vai D] [~3h] Danh sách điều kiện còn thiếu thành dòng việc; duyệt, từ chối, quay về — web/src/app/(console)/quan-tri/goi-vung/[sha]/kich-hoat/page.tsx — DoD: ca "blocked activation lists missing" xanh
- [ ] T095 [US4] [GĐ2+] [Vai C] [~3h] Bộ chạy bóng của F37 nhận cặp (bản phát hành, gói): quy tắc, xếp mức, vị trí với gói ứng viên, ghi khác biệt, không tác dụng phụ (câu hỏi Q9) — backend/src/cuunan/locale/shadow.py — DoD: kiểm thử chạy bóng gói `XA` trên S1 ghi khác biệt, không có tin ra
- [ ] T096 [US4] [GĐ2+] [Vai D] [~1.5h] Dải ở đầu mọi màn khi gói `simulated` hay `run_mode == drill` (thay đổi ở F35, câu hỏi Q11) — web/src/components/locale/simulation-banner.tsx, web/src/app/layout.tsx — DoD: kiểm thử giao diện với gói mô phỏng thấy dải trên mọi màn của danh sách đường dẫn

---

## Phase 7: User Story 5 — Luật dữ liệu của nước sở tại chặn trước khi gửi [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: luật dữ liệu của gói chặn lời gọi mô hình ra nước ngoài trước khi gửi, kiểm lưu trong nước lúc khởi động, giữ hành vi gói `VN`.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T097 [P] [US5] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử (đỏ) với fixture `no_network`: luật `deny` và nhà cung cấp đám mây đã cấu hình thì không địa chỉ nào được thử kết nối; thiếu vùng coi như nước ngoài; bị chặn thì chạy mô hình cục bộ (khi có) hay quy tắc; nhật ký không có văn bản tin — backend/tests/locale/conftest.py, backend/tests/locale/test_data_transfer.py — DoD: `test_deny_blocks_before_send_no_socket`, `test_missing_region_treated_foreign`, `test_blocked_falls_back_local_or_rules`, `test_blocked_log_has_no_text` đỏ
- [ ] T098 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): `residency = required` và vùng lưu khác hay trống thì khởi động bị từ chối với thông báo nêu quy tắc; ở phòng diễn tập thì không kiểm — backend/tests/locale/test_residency.py — DoD: `test_residency_required_refuses_start`, `test_residency_skipped_in_drill` đỏ
- [ ] T099 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): với gói `VN` và nhà cung cấp giả lập bằng `httpx.MockTransport`, cùng tập tin được gửi và cùng văn bản đã che như trước khi tách — backend/tests/locale/test_vn_transfer.py — DoD: `test_vn_transfer_behaviour_unchanged` đỏ
- [ ] T100 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): thông báo theo ngôn ngữ đã chọn, ghi đúng cơ sở pháp lý, nơi lưu, quy tắc chuyển ra ngoài của gói; tóm tắt cho F28 khớp mục đang ghi của F28 với gói `VN` — backend/tests/locale/test_privacy_notice.py — DoD: `test_privacy_notice_language_and_rules`, `test_dpia_summary_matches_f28` đỏ

### Cài đặt

- [ ] T101 [US5] [GĐ2+] [Vai B] [~1.5h] Đọc `data_rules`, `data_rules_summary(runtime)` — backend/src/cuunan/locale/data_rules.py — DoD: gói `VN` và gói `XA` cho tóm tắt đúng
- [ ] T102 [US5] [GĐ2+] [Vai B] [~3h] Luật tên tạm `POL-DATA-XFER` theo contracts/data-transfer.md mục 2; `GOI_LLM_DAM_MAY` thêm `provider`, `region`, `step` (thay đổi ở F07, F18, câu hỏi Q6) — backend/src/cuunan/policy/rules/pol_data_transfer.py, backend/src/cuunan/policy/engine.py, backend/src/cuunan/extraction/service.py, backend/tests/policy/test_pol_data_transfer.py — DoD: kiểm thử riêng của luật xanh; `test_deny_blocks_before_send_no_socket` xanh
- [ ] T103 [US5] [GĐ2+] [Vai C] [~2.5h] Thứ tự ở contracts/data-transfer.md mục 3; lời gọi nâng mô hình dùng chung quyết định — backend/src/cuunan/extraction/service.py, backend/src/cuunan/locale/data_rules.py — DoD: T097, T099 xanh
- [ ] T104 [US5] [GĐ2+] [Vai B] [~1h] Kiểm ở vòng đời `cuunan-api` theo contracts/data-transfer.md mục 4 — backend/src/cuunan/api/main.py, backend/src/cuunan/locale/data_rules.py — DoD: T098 xanh
- [ ] T105 [US5] [GĐ2+] [Vai B] [~1h] `GET /api/locale/privacy-notice` — backend/src/cuunan/locale/api.py — DoD: `test_privacy_notice_language_and_rules` xanh
- [ ] T106 [US5] [GĐ2+] [Vai D] [~1.5h] Liên kết "Dữ liệu của bạn được xử lý thế nào" trên trang gửi yêu cầu, mở thông báo theo ngôn ngữ đang chọn — web/src/app/(public)/du-lieu/page.tsx — DoD: kiểm thử giao diện mở được thông báo bằng `en-XA`
- [ ] T107 [US5] [GĐ2+] [Vai B] [~1.5h] Đánh giá tác động và bộ hồ sơ minh bạch của F28 gọi `data_rules_summary` (thay đổi ở F28, câu hỏi Q10) — backend/src/cuunan/reports/transparency.py — DoD: `test_dpia_summary_matches_f28` xanh

---

## Phase 8: User Story 6 — Số khẩn cấp và kênh nhắn tin của nước sở tại [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: số khẩn cấp và kênh lấy từ gói; ở phòng diễn tập và gói mô phỏng nút gọi không bấm được; không còn giá trị Việt Nam viết cứng.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T108 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): với gói `XA`, tin gửi và `/api/locale` dùng số `0000` và kênh `telegram`; tin đến từ kênh không có trong gói bị từ chối; kênh có bộ nối `simulator` mang nhãn "mô phỏng" — backend/tests/locale/test_emergency_channels.py — DoD: `test_emergency_and_channels_from_pack`, `test_channel_not_in_pack_rejected`, `test_simulator_channel_labelled` đỏ
- [ ] T109 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): ở phòng diễn tập và gói mô phỏng, nút hiện số nhưng không có `href="tel:…"` và có nhãn "mô phỏng"; ở chế độ vận hành với gói `VN`, nút là `tel:112` — web/e2e/locale-call-button.spec.ts — DoD: ca "drill no tel link", ca "operational tel link" đỏ
- [ ] T110 [P] [US6] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): mẫu ở bất kỳ ngôn ngữ nào có dòng cuối thiếu nhãn tin tự động hay khe `{emergency}` bị từ chối khi nạp; tin dựng có số khẩn cấp chính của gói — backend/tests/locale/test_footer.py — DoD: `test_template_without_emergency_footer_rejected`, `test_footer_uses_pack_primary_number` đỏ
- [ ] T111 [P] [US6] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): kịch bản thử 10 tin với gói `XA`; tìm `112`, `+84`, `Asia/Ho_Chi_Minh`, `vi-VN` và 30 từ tiếng Việt thường gặp trong tin gửi, CAP, báo cáo, nhật ký, phản hồi API (research.md R-23) — backend/tests/locale/test_hardcode_sweep.py — DoD: `test_no_vn_values_with_xa_pack` đỏ

### Cài đặt

- [ ] T112 [US6] [GĐ2+] [Vai B] [~1.5h] Dòng cuối và `/api/locale` lấy số từ `emergency`; bộ nạp kiểm dòng cuối (contracts/multilingual-output.md mục 1) — backend/src/cuunan/comms/templates.py, backend/src/cuunan/locale/loader.py — DoD: T110 xanh
- [ ] T113 [US6] [GĐ2+] [Vai B] [~2.5h] Cổng tiếp nhận từ chối kênh không bật; loại bộ nối theo gói; nhãn "mô phỏng" cho bộ nối `simulator` (thay đổi ở F05) — backend/src/cuunan/service/center.py, backend/src/cuunan/locale/channels.py — DoD: T108 xanh
- [ ] T114 [US6] [GĐ2+] [Vai D] [~1.5h] Nút gọi lấy số từ `/api/locale`; không có liên kết `tel:` khi `drill` hay `simulated` — web/src/app/(public)/layout.tsx — DoD: T109 xanh
- [ ] T115 [US6] [GĐ2+] [Vai B] [~2h] Mẫu hỏi ngôn ngữ (mọi ngôn ngữ của gói trong một tin) và nhận trả lời số thứ tự, chỉ khi gói có nhiều ngôn ngữ; chạy ở bản giả lập kênh (thay đổi ở F30, câu hỏi Q12) — backend/src/cuunan/locale/bot_language.py — DoD: kiểm thử với gói `XA`: tin đầu nhận câu hỏi, trả lời "2" lưu `en-XA`
- [ ] T116 [US6] [GĐ2+] [Vai C] [~3h] Sửa mọi chỗ T111 tìm thấy — backend/src/cuunan/ — DoD: T111 xanh

---

## Phase 9: User Story 7 — Thí điểm ngoài Việt Nam với đối tác bản địa [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: mã cho giấy phép dữ liệu và chữ ký đối tác sẵn ở đợt 2; thí điểm thật ở đợt 3 khi có đối tác.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T117 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): tệp dữ liệu có giấy phép `CC-BY-NC-4.0` hay không rõ bị từ chối; tệp `MIT` có nguồn được nhận; `LICENSES.md` sinh đúng — backend/tests/locale/test_data_licenses.py — DoD: `test_partner_data_files_need_license`, `test_licenses_md_generated` đỏ
- [ ] T118 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): lần `operational` đầu của mã nước khác `VN` cần chữ ký `doi_tac_ban_dia`; chữ ký ghi tên tổ chức vào nhật ký; lần sau không cần — backend/tests/locale/test_partner_signature.py — DoD: `test_first_operational_needs_partner_signature`, `test_signature_logged_with_org` đỏ

### Cài đặt

- [ ] T119 [US7] [GĐ2+] [Vai B] [~2h] Bước 3 của contracts/locale-pack.md mục 5 dùng danh sách cho phép của `tools/check_licenses.py`; sinh `LICENSES.md` — backend/src/cuunan/locale/loader.py, backend/src/cuunan/locale/licenses.py — DoD: T117 xanh
- [ ] T120 [US7] [GĐ2+] [Vai B] [~2h] `POST /api/admin/locale/activations/{id}/sign`, kiểm ở pha duyệt — backend/src/cuunan/locale/activation.py, backend/src/cuunan/locale/api.py — DoD: T118 xanh
- [ ] T121 [US7] [GĐ2+] [Vai A] [~4h] Nhận cây đơn vị hành chính, bộ ca, người duyệt của đối tác; dựng gói bằng cùng công cụ; ghi nguồn, giấy phép — data/locales/<mã>/1/ — DoD: `cuunan-locale validate` trả 0; `LICENSES.md` đủ dòng
- [ ] T122 [US7] [GĐ2+] [Vai A] [~3h] Cùng tư vấn pháp lý của đối tác điền và duyệt `data_rules` — data/locales/<mã>/1/data_rules.json — DoD: `reviewed_by` ghi tên người và tổ chức; đối tác duyệt thành phần
- [ ] T123 [US7] [GĐ2+] [Vai C] [~3h] Chạy cổng cho từng ngôn ngữ; sửa bảng từ khóa cùng đối tác tới khi xanh — eval/cases/locale/<thẻ>/ — DoD: `LocaleGateResult` `passed` cho mọi ngôn ngữ
- [ ] T124 [US7] [GĐ2+] [Vai E] [~3h] Chạy phòng diễn tập với gói của đối tác (`CUUNAN_LOCALE_PACK`, `cuunan-drill serve` của F35), một buổi diễn tập trên bàn với đội của đối tác, ghi số đo kèm cỡ mẫu — specs/043-asean-localisation/quickstart.md — DoD: bảng số đo có cỡ mẫu, ngày (SC-008)
- [ ] T125 [US7] [GĐ2+] [Vai C] [~3h] Kích hoạt `shadow`, tổng hợp khác biệt sau một mùa, nộp cho người quyết định vận hành có giám sát — specs/043-asean-localisation/quickstart.md — DoD: báo cáo khác biệt có số tin, tỷ lệ, ví dụ đã che

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T126 [GĐ2+] [Vai C] [~4h] Gói `ID` `sim-1`: `normalizer`, `abbreviations`, `stopwords`, `extract_rules`, `life_keywords`, `dedup_words`, `address_patterns`, `formats` cho `id-ID`, ghi `authored_by` và "chưa có người bản ngữ duyệt" (câu hỏi Q1) — data/locales/ID/sim-1/ — DoD: `cuunan-locale validate --allow-kind simulated` trả 0
- [ ] T127 [GĐ2+] [Vai C] [~4h] `ui_strings`, `report_strings`, `templates` của `id-ID` (bản tin nhắn ngắn `gsm7`), mọi tin mang nhãn "mô phỏng" — data/locales/ID/sim-1/ — DoD: cùng tập khóa với `vi-VN`; mọi mẫu qua kiểm độ dài
- [ ] T128 [GĐ2+] [Vai B] [~2h] `territory`, `phone`, `emergency`, `channels` (`sms`, `web`, `telegram` bộ nối `simulator`), `timezones` (ba múi giờ), `cap`, `data_rules` (`deny`, `required`, ghi "mô phỏng, chưa tư vấn pháp lý") — data/locales/ID/sim-1/ — DoD: `validate` trả 0
- [ ] T129 [GĐ2+] [Vai D] [~3h] Cây `table` một tỉnh, bốn cấp; tổng hợp hay từ `cahyadsn/wilayah` sau câu hỏi Q2; ghi `data_files` — data/locales/ID/sim-1/admin_tree.units.json — DoD: `test_admin_table_resolves_base_and_level1` chạy được với gói `ID`
- [ ] T130 [GĐ2+] [Vai E] [~3.5h] `S-ID-sim-01` khoảng 40 tin tổng hợp theo khuôn `tao-kich-ban-phat-lai`, có viết tắt và trộn tiếng Anh, số `+62` hư cấu — data/scenarios/S-ID-sim-01/ — DoD: `python data/tools/check_scenario.py data/scenarios/S-ID-sim-01` xanh
- [ ] T131 [GĐ2+] [Vai C] [~4h] 60 ca tổng hợp, ít nhất 20 ca tính mạng, có viết tắt và trộn ngôn ngữ — eval/cases/locale/id-ID/ — DoD: cổng của gói `ID` chạy được; kết quả ghi vào quickstart.md
- [ ] T132 [GĐ2+] [Vai E] [~2h] Phát lại `S-ID-sim-01` bằng `cuunan-replay --locale-pack data/locales/ID/sim-1 --provider anthropic` với khóa giả (đếm lần chặn chuyển dữ liệu; phòng diễn tập từ chối cấu hình mô hình đám mây), rồi chạy cùng gói trong phòng diễn tập để chụp màn có dải "Mô phỏng"; ghi số đo — specs/043-asean-localisation/quickstart.md — DoD: số sự vụ, số P1, số tin gửi, số lần chặn chuyển dữ liệu ghi kèm ngày
- [ ] T133 [GĐ2+] [Vai B] [~3h] Sáu bảng của data-model.md mục 4, khóa, chỉ mục, cột xóa theo hạn — infra/db/schema.sql — DoD: `test_schema_sql.py` xanh với bảng mới
- [ ] T134 [P] [GĐ2+] [Vai B] [~3h] Bản Postgres cho duyệt, kết quả cổng, kích hoạt, ngôn ngữ liên lạc, quyết định chuyển dữ liệu; kiểm thử đánh dấu `postgres`: hai kích hoạt cùng lúc chỉ một `active` — backend/src/cuunan/locale/pg_store.py, backend/tests/locale/test_locale_postgres.py — DoD: xanh khi có Postgres, bỏ qua khi không
- [ ] T135 [P] [GĐ2+] [Vai E] [~2h] Phát lại S1 ba lần mỗi bản (hằng số, gói `VN`), so p95 thời gian xử lý một tin (SC-007); đo thời gian nạp gói — backend/tests/locale/test_locale_perf.py — DoD: `test_vn_pack_p95_within_5_percent` xanh; số đo ghi vào quickstart.md
- [ ] T136 [P] [GĐ2+] [Vai D] [~1.5h] Chụp các màn của F41 với `vi-XA` ở 390, 768, 1440 px; sửa chỗ tràn — web/e2e/locale-pseudo.spec.ts — DoD: không màn nào tràn chữ trong ảnh chụp
- [ ] T137 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F43 (gồm hỗ trợ soạn gói `ID` mô phỏng); phần "Phụ thuộc" ghi các gói của research.md R-28 kèm giấy phép — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F43 và đủ mục
- [ ] T138 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE, sửa lệnh sai — specs/043-asean-localisation/quickstart.md — DoD: mọi lệnh chạy được, kết quả khớp mô tả

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F43 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết chỉ nêu hướng ASEAN trên slide lộ trình (đề án mục 10.7).

### GĐ2+ (sau Chung kết)

Đợt 1 (sau Chung kết, ngoài mùa lũ): nền tảng, gói thử XA, tách gói VN có ba lớp đối chiếu, khung đa ngôn ngữ cho giao diện,
mẫu tin, báo cáo, CAP, lưới an toàn nhiều ngôn ngữ, số điện thoại, đo hiệu năng.

- T001 · Vai A · ~1.5h · gửi điểm chạm F01, F02, F04, F06–F09, F11, F16–F18, F24, F26, F28, F30, F35, F37
- T002 · Vai A · ~1h · chốt Q1–Q3
- T003 · Vai B · ~1h · phụ thuộc phonenumbers, babel, tzdata, next-intl
- T004 · Vai E · ~2h · kiểm thử hợp đồng (đỏ)
- T005 · Vai E · ~1h · kiểm thử mã băm (đỏ)
- T006 · Vai E · ~2.5h · kiểm thử bộ nạp (đỏ)
- T007 · Vai E · ~1.5h · kiểm thử an toàn mẫu (đỏ)
- T008 · Vai B · ~1h · gói locale, cấu hình
- T009 · Vai B · ~3h · hợp đồng mục 2
- T010 · Vai B · ~1h · JSON chuẩn hóa và mã băm
- T011 · Vai C · ~3.5h · lược đồ nội dung 19 loại thành phần
- T012 · Vai C · ~2h · kiểm an toàn mẫu và chuỗi đối kháng
- T013 · Vai B · ~3.5h · bộ nạp gói
- T014 · Vai B · ~2.5h · LocaleRuntime và ảnh theo tin
- T015 · Vai E · ~3.5h · gói thử XA, hai ngôn ngữ
- T016 · Vai B · ~1.5h · trường locale_pack của nhật ký
- T017 · Vai B · ~1h · tám hành động nhật ký mục 7
- T018 · Vai B · ~1h · vai quan_tri_trien_khai, doi_tac_ban_dia; thao tác locale.*
- T019 · Vai B · ~2h · lệnh cuunan-locale validate, diff
- T020 · Vai E · ~2.5h · kiểm thử gói VN bằng hằng số (đỏ)
- T021 · Vai E · ~2h · kiểm thử phát lại S1 trước và sau khi tách (đỏ)
- T022 · Vai E · ~1h · kiểm thử mã gói trên nhật ký (đỏ)
- T023 · Vai E · ~1h · kiểm thử lãnh thổ (đỏ)
- T024 · Vai C · ~3.5h · lệnh build-vn và --check
- T025 · Vai C · ~1h · gói VN phiên bản 1 trong repo
- T026 · Vai C · ~2.5h · nlp/normalize đọc gói
- T027 · Vai C · ~3.5h · extraction/rules đọc gói (một ngôn ngữ)
- T028 · Vai C · ~2h · fusion/dedup đọc dedup_words
- T029 · Vai D · ~3h · giao thức AdminTree, bộ nối vietnamadminunits
- T030 · Vai B · ~1.5h · in_territory
- T031 · Vai E · ~2.5h · cờ --locale-pack, --dump-decisions, --legacy-constants
- T032 · Vai B · ~1h · mã gói trên mọi bản ghi
- T033 · Vai C · ~1.5h · bộ hồi quy F24 trên hai bản
- T034 · Vai E · ~1h · CI chạy build-vn --check và so phát lại
- T035 · Vai C · ~2h · xóa hằng số khỏi mã
- T036 · Vai E · ~3h · kiểm thử giao diện ngôn ngữ thử (đỏ)
- T037 · Vai E · ~1.5h · kiểm thử giờ theo múi giờ sự vụ (đỏ)
- T038 · Vai E · ~2h · kiểm thử mẫu theo ngôn ngữ (đỏ)
- T039 · Vai E · ~2h · kiểm thử CAP và báo cáo (đỏ)
- T040 · Vai E · ~1.5h · kiểm thử độ dài tin nhắn ngắn (đỏ)
- T041 · Vai E · ~1.5h · kiểm thử ngôn ngữ của khóa liên lạc (đỏ)
- T042 · Vai E · ~2h · kiểm thử không còn chữ tiếng Việt viết cứng ở backend (đỏ)
- T043 · Vai D · ~3h · next-intl không định tuyến theo ngôn ngữ
- T044 · Vai D · ~2h · lệnh gen:locale, dải lệch mã băm
- T045 · Vai D · ~3.5h · chuyển chữ trang công khai vào thông điệp
- T046 · Vai D · ~4h · chuyển chữ bàn trực: hàng sự vụ, thẻ sự vụ
- T047 · Vai D · ~4h · chuyển chữ bàn trực: bản đồ, điều động, báo cáo
- T048 · Vai D · ~3h · vocab.ts và các thành phần chung
- T049 · Vai D · ~1h · luật react/jsx-no-literals
- T050 · Vai D · ~2.5h · định dạng theo ngôn ngữ và múi giờ sự vụ
- T051 · Vai D · ~1.5h · bộ chọn ngôn ngữ
- T052 · Vai B · ~2h · MessageTemplate.bodies theo ngôn ngữ
- T053 · Vai B · ~3h · dựng tin theo ngôn ngữ, rơi về ngôn ngữ mặc định
- T054 · Vai B · ~1h · CitizenMessage.language
- T055 · Vai B · ~2h · bảng GSM-7, đếm, validator khi nạp
- T056 · Vai B · ~2.5h · ContactLanguage: kho, API công khai, API cán bộ
- T057 · Vai B · ~1.5h · GET /api/locale và tệp thông điệp công khai
- T058 · Vai B · ~2h · CAP một khối mỗi ngôn ngữ
- T059 · Vai B · ~2h · báo cáo theo ngôn ngữ người xuất
- T060 · Vai B · ~1h · PolicyVerdict.reason_code
- T061 · Vai C · ~2.5h · dọn chữ tiếng Việt còn lại ở backend
- T062 · Vai E · ~1.5h · kiểm thử sàn P1 bằng ngôn ngữ của gói (đỏ)
- T063 · Vai E · ~2h · kiểm thử lưới an toàn nhiều ngôn ngữ (đỏ)
- T064 · Vai E · ~1.5h · kiểm thử lời nhắc theo ngôn ngữ (đỏ)
- T065 · Vai E · ~1.5h · kiểm thử cây đơn vị chung (đỏ)
- T066 · Vai E · ~2h · kiểm thử số điện thoại (đỏ)
- T067 · Vai C · ~3h · bộ bước chuẩn hóa cố định
- T068 · Vai C · ~3.5h · analyse nhiều ngôn ngữ, hợp nhất, languages_hit
- T069 · Vai C · ~2.5h · chọn lời nhắc theo ngôn ngữ
- T070 · Vai D · ~3.5h · bộ nối AdminTree loại table
- T071 · Vai B · ~3h · find_phones dùng chung, dạng chuẩn theo gói
- T135 · Vai E · ~2h · đo thời gian xử lý trước và sau khi tách
- T136 · Vai D · ~1.5h · ảnh chụp ngôn ngữ thử ở ba cỡ màn
- T137 · Vai A · ~0.5h · khai báo AI và phụ thuộc
- T138 · Vai E · ~1h · chạy lại quickstart

Đợt 2 (trước GĐ5): duyệt của đối tác, cổng theo ngôn ngữ, kích hoạt hai pha, luật dữ liệu, số khẩn cấp và kênh, gói Indonesia
mô phỏng chạy ở phòng diễn tập, bảng Postgres.

- T072 · Vai E · ~2h · kiểm thử điều kiện chặn kích hoạt (đỏ)
- T073 · Vai E · ~2h · kiểm thử cổng theo ngôn ngữ (đỏ)
- T074 · Vai E · ~1.5h · kiểm thử duyệt (đỏ)
- T075 · Vai E · ~2h · kiểm thử kích hoạt hai pha (đỏ)
- T076 · Vai E · ~1h · kiểm thử gói mô phỏng và gói thử (đỏ)
- T077 · Vai E · ~1.5h · kiểm thử thu hồi duyệt (đỏ)
- T078 · Vai E · ~2h · kiểm thử điểm quản trị và quyền (đỏ)
- T079 · Vai E · ~2h · kiểm thử màn quản trị gói vùng (đỏ)
- T080 · Vai B · ~3h · dịch vụ và kho duyệt
- T081 · Vai B · ~0.5h · hành động KICH_HOAT_GOI_VUNG
- T082 · Vai B · ~3h · luật kích hoạt gói vùng
- T083 · Vai B · ~3.5h · kích hoạt hai pha và quay về
- T084 · Vai B · ~3h · thu hồi duyệt
- T085 · Vai C · ~1.5h · định dạng ca theo ngôn ngữ
- T086 · Vai C · ~3.5h · lệnh cuunan-locale gate
- T087 · Vai E · ~2h · bộ ca của gói XA
- T088 · Vai B · ~2h · lệnh export, import duyệt
- T089 · Vai B · ~1.5h · chép duyệt của F16 cho gói VN
- T090 · Vai B · ~3.5h · điểm quản trị
- T091 · Vai B · ~1h · sự kiện locale.activated, approval_revoked
- T092 · Vai D · ~3.5h · màn danh sách và trang gói
- T093 · Vai D · ~3.5h · màn duyệt hai cột cho đối tác
- T094 · Vai D · ~3h · màn đề nghị, duyệt kích hoạt, quay về
- T095 · Vai C · ~3h · chạy bóng gói ứng viên
- T096 · Vai D · ~1.5h · dải "Mô phỏng" và cờ diễn tập
- T097 · Vai E · ~2.5h · kiểm thử chặn chuyển ra ngoài (đỏ)
- T098 · Vai E · ~1h · kiểm thử lưu trong nước (đỏ)
- T099 · Vai E · ~1h · kiểm thử gói VN giữ hành vi (đỏ)
- T100 · Vai E · ~1h · kiểm thử thông báo xử lý dữ liệu (đỏ)
- T101 · Vai B · ~1.5h · thành phần data_rules và tóm tắt
- T102 · Vai B · ~3h · luật chuyển dữ liệu, payload provider và region
- T103 · Vai C · ~2.5h · rơi về mô hình cục bộ, TransferDecision, nhật ký
- T104 · Vai B · ~1h · kiểm lưu trong nước khi khởi động
- T105 · Vai B · ~1h · điểm thông báo xử lý dữ liệu
- T106 · Vai D · ~1.5h · liên kết thông báo trên trang công khai
- T107 · Vai B · ~1.5h · F28 đọc data_rules
- T108 · Vai E · ~1.5h · kiểm thử số khẩn cấp và kênh (đỏ)
- T109 · Vai E · ~1.5h · kiểm thử nút gọi (đỏ)
- T110 · Vai E · ~1h · kiểm thử dòng cuối của mẫu (đỏ)
- T111 · Vai E · ~2h · kiểm thử quét giá trị viết cứng (đỏ)
- T112 · Vai B · ~1.5h · thành phần emergency
- T113 · Vai B · ~2.5h · thành phần channels, từ chối kênh ngoài gói
- T114 · Vai D · ~1.5h · nút gọi theo gói
- T115 · Vai B · ~2h · bot hỏi ngôn ngữ ở tin đầu
- T116 · Vai C · ~3h · sửa chỗ viết cứng còn lại
- T117 · Vai E · ~1h · kiểm thử giấy phép tệp dữ liệu (đỏ)
- T118 · Vai E · ~1h · kiểm thử chữ ký đối tác (đỏ)
- T119 · Vai B · ~2h · kiểm giấy phép tệp dữ liệu, LICENSES.md
- T120 · Vai B · ~2h · chữ ký đối tác cho lần vận hành đầu
- T126 · Vai C · ~4h · gói ID mô phỏng: bảng kê, thành phần ngôn ngữ
- T127 · Vai C · ~4h · gói ID mô phỏng: chuỗi, mẫu, báo cáo
- T128 · Vai B · ~2h · gói ID mô phỏng: thành phần theo nước
- T129 · Vai D · ~3h · gói ID mô phỏng: cây đơn vị hành chính
- T130 · Vai E · ~3.5h · kịch bản phát lại tiếng Indonesia
- T131 · Vai C · ~4h · bộ ca id-ID
- T132 · Vai E · ~2h · phát lại và chạy diễn tập với gói ID
- T133 · Vai B · ~3h · sáu bảng Postgres
- T134 · Vai B · ~3h · kho Postgres và kiểm thử

Đợt 3 (GĐ5, chỉ khi có đối tác ở nước sở tại và có tư vấn pháp lý): thí điểm.

- T121 · Vai A · ~4h · dựng gói từ dữ liệu của đối tác
- T122 · Vai A · ~3h · tư vấn pháp lý luật dữ liệu
- T123 · Vai C · ~3h · chạy cổng với bộ ca của đối tác
- T124 · Vai E · ~3h · diễn tập với đội của đối tác
- T125 · Vai C · ~3h · chạy bóng một mùa và báo cáo

Tổng: 138 việc, ~295 giờ. Đợt 1: 75 việc, ~154 giờ. Đợt 2: 58 việc, ~125 giờ. Đợt 3: 5 việc, ~16 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F43-01 | `backend/tests/locale/test_vn_replay_identity.py::test_s1_decisions_identical_legacy_vs_pack` | T021, T024, T026, T027, T031, T035 |
| AC-F43-02 | `web/e2e/locale-pseudo.spec.ts` (ca "every string from pack") | T036, T043, T044, T045, T046, T047, T048, T049 |
| AC-F43-03 | `backend/tests/locale/test_life_floor_language.py::test_life_phrase_in_pack_language_gets_p1_floor` | T015, T062, T067, T068 |
| AC-F43-04 | `backend/tests/locale/test_activation_blocking.py::test_activation_blocked_lists_missing` | T072, T081, T082, T090 |
| AC-F43-05 | `backend/tests/locale/test_data_transfer.py::test_deny_blocks_before_send_no_socket` | T097, T101, T102, T103 |
| AC-F43-06 | `backend/tests/locale/test_emergency_channels.py::test_emergency_and_channels_from_pack` | T108, T112, T113 |
| AC-F43-07 | `backend/tests/locale/test_vn_pack.py::test_vn_pack_components_equal_constants` | T020, T024, T025 |
| AC-F43-08 | `backend/tests/locale/test_ledger_locale.py::test_every_entry_has_locale_pack` | T010, T016, T022, T032 |
| AC-F43-09 | `backend/tests/locale/test_territory.py::test_outside_territory_rejected_like_today` | T023, T030 |
| AC-F43-10 | `web/e2e/locale-format.spec.ts` (ca "incident timezone") | T037, T050 |
| AC-F43-11 | `backend/tests/locale/test_templates_language.py::test_contact_language_selects_template` | T038, T052, T053, T054, T056 |
| AC-F43-12 | `backend/tests/locale/test_cap_sitrep_language.py::test_cap_one_info_per_language` | T039, T058, T059 |
| AC-F43-13 | `backend/tests/locale/test_sms_units.py::test_sms_too_long_rejected_at_load` | T040, T055 |
| AC-F43-14 | `backend/tests/locale/test_multi_language_rules.py::test_mixed_language_message_all_tables_run` | T063, T068 |
| AC-F43-15 | `backend/tests/locale/test_prompt_language.py::test_missing_prompt_skips_llm_and_logs` | T064, T069 |
| AC-F43-16 | `backend/tests/locale/test_admin_table.py::test_admin_table_resolves_base_and_level1` | T029, T065, T070 |
| AC-F43-17 | `backend/tests/locale/test_phones.py::test_foreign_number_redacted` | T066, T071 |
| AC-F43-18 | `backend/tests/locale/test_gate.py::test_gate_red_on_missed_life_case` | T073, T085, T086, T087 |
| AC-F43-19 | `backend/tests/locale/test_approvals.py::test_edit_invalidates_approval` | T074, T080 |
| AC-F43-20 | `backend/tests/locale/test_activation.py::test_activation_needs_second_admin` | T075, T082, T083 |
| AC-F43-21 | `backend/tests/locale/test_pack_kind.py::test_sim_and_test_never_operational` | T013, T076, T083, T096 |
| AC-F43-22 | `backend/tests/locale/test_revoke.py::test_revoke_never_removes_life_keywords` | T077, T084 |
| AC-F43-23 | `backend/tests/locale/test_residency.py::test_residency_required_refuses_start` | T098, T104 |
| AC-F43-24 | `backend/tests/locale/test_vn_transfer.py::test_vn_transfer_behaviour_unchanged` | T099, T102, T103 |
| AC-F43-25 | `backend/tests/locale/test_privacy_notice.py::test_privacy_notice_language_and_rules` | T100, T105, T106, T107 |
| AC-F43-26 | `web/e2e/locale-call-button.spec.ts` (ca "drill no tel link") | T096, T109, T114 |
| AC-F43-27 | `backend/tests/locale/test_footer.py::test_template_without_emergency_footer_rejected` | T053, T110, T112 |
| AC-F43-28 | `backend/tests/locale/test_data_licenses.py::test_partner_data_files_need_license` | T117, T119 |
| AC-F43-29 | `backend/tests/locale/test_partner_signature.py::test_first_operational_needs_partner_signature` | T118, T120, T124, T125 |

Kiểm thử bổ sung không gắn một AC riêng: `test_models_reject_unknown_keys`, `test_manifest_requires_components_per_language`,
`test_xa_code_only_for_test_kind`, `test_gate_passed_validator`, `test_activation_operational_forbids_sim_and_test` (T004);
`test_component_hash_canonical`, `test_pack_hash_ignores_built_at`, `test_canonical_json_matches_f37` (T005); `test_loader_error_codes`,
`test_loader_rejects_path_traversal`, `test_failed_load_keeps_current_pack` (T006); `test_nested_quantifier_rejected`,
`test_regex_budget_enforced`, `test_vn_patterns_pass_safety` (T007); `test_build_vn_deterministic`, `test_vn_normalizer_matches_fold`
(T020); `test_s1_metrics_identical`, `test_eval_regression_identical` (T021); `test_pack_hash_changes_on_edit` (T022);
`test_vn_bbox_unchanged`, `test_polygon_territory` (T023); `test_missing_language_falls_back_and_logs`,
`test_template_render_imports_no_llm` (T038); `test_vn_cap_unchanged`, `test_sitrep_language_of_exporter`, `test_vn_sitrep_unchanged`
(T039); `test_sms_units_gsm7_ucs2_ascii` (T040); `test_contact_language_from_public_page`, `test_contact_language_not_in_pack_422`,
`test_contact_language_log_has_no_phone`, `test_staff_sets_contact_language` (T041); `test_no_vn_literals_outside_allowlist` (T042);
`test_extracted_request_schema_unchanged` (T062); `test_union_never_intersection`, `test_negation_only_in_detecting_language`,
`test_contact_language_does_not_change_findings` (T063); `test_prompt_selected_by_contact_language` (T064); `test_former_name_resolved`,
`test_no_match_asks_again` (T065); `test_vn_redaction_never_narrower`, `test_vn_phone_hash_unchanged`, `test_pol003_uses_shared_detector`
(T066); `test_gate_red_on_schema_fail`, `test_gate_red_off_template`, `test_gate_bound_to_pack_hash` (T073); `test_self_approval_rejected`,
`test_approval_records_org_and_hash`, `test_stale_hash_rejected` (T074); `test_two_phase_failure_keeps_old`,
`test_activation_logs_pack_hash`, `test_rollback_restores_previous` (T075); `test_sim_label_on_messages` (T076);
`test_revoke_falls_back_to_prior_approved`, `test_template_without_approval_goes_to_human` (T077); `test_permissions_table`,
`test_admin_error_codes`, `test_upload_invalid_pack_422` (T078); `test_missing_region_treated_foreign`,
`test_blocked_falls_back_local_or_rules`, `test_blocked_log_has_no_text` (T097); `test_residency_skipped_in_drill` (T098);
`test_dpia_summary_matches_f28` (T100); `test_channel_not_in_pack_rejected`, `test_simulator_channel_labelled` (T108);
`test_footer_uses_pack_primary_number` (T110); `test_no_vn_values_with_xa_pack` (T111); `test_licenses_md_generated` (T117);
`test_signature_logged_with_org` (T118).

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F43**: bộ chạy và `grade.py` của F24 trước T085; `PolicyEngine` của F18 trước T082,
  T102; bảng quyền và `require(op)` của F26 trước T018; danh mục bản ghi của F02 trước T017; bộ mẫu dữ liệu của F16 trước
  T052; bảng kê bản phát hành và chạy bóng của F37 trước T069, T095; chế độ diễn tập của F35 trước T096;
  bộ hồ sơ minh bạch của F28 trước T107; bot của F30 trước T115; Postgres của F27 trước T133.
- **Phase 1–2**: T001 trước mọi việc có "thay đổi ở"; T003 trước T071, T043, T059; T004 trước
  T009; T005 trước T010; T006 trước T013; T007 trước T012; T008, T009, T010,
  T011, T013, T014 trước mọi việc cài đặt của các story; T015 trước mọi kiểm thử dùng gói `XA`.
- **User Story 1**: T024 trước T025; T025 trước T026, T027, T028,
  T029, T030; T031 trước T033, T034; T021, T020,
  T033 xanh trước T035; T035 trước T071 (research.md R-04 bước c).
- **User Story 2**: T043, T044 trước các việc `strings_*`; mọi việc `strings_*` trước T049; T052,
  T054 trước T053; T055 trước T053; T057 trước T050,
  T051; T060 trước T061.
- **User Story 3**: T067 trước T068; T029 trước T070.
- **User Story 4**: T080 trước T084, T082; T081, T082 trước T083;
  T085, T087 trước T086; T090 trước T092, T093, T094;
  T083 trước T095, T091.
- **User Story 5**: T101 trước T102, T104, T105, T107; T102 trước
  T103; T105 trước T106.
- **User Story 6**: T112 trước T114; mọi việc khác của đợt 1 trước T116.
- **User Story 7**: T119, T120 ở đợt 2; đợt 3 chỉ bắt đầu khi có đối tác: T121, T122 trước T123;
  T123 trước T124; T124 trước T125.
- **Phase 10**: T126, T127, T128, T129 trước T130, T131; mọi việc `id_*`
  khác trước T132; T133 trước T134; đợt 1 xong trước T135, T138.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T003, T008–T010, T013, T014, T016–T019, T030, T032, T052–T060, T071; Vai C làm T011, T012, T024–T028, T033, T035,
       T061, T067–T069; Vai D làm T029, T043–T051, T070, T136; Vai E làm T004–T007, T015, T020–T023, T031, T034, T036–T042,
       T062–T066, T135, T138; Vai A làm T001, T002, T137.
Đợt 2: Vai B làm T080–T084, T088–T091, T101, T102, T104, T105, T107, T112, T113, T115, T119, T120, T128, T133, T134; Vai C làm T085,
       T086, T095, T103, T116, T126, T127, T131; Vai D làm T092–T094, T096, T106, T114, T129; Vai E làm T072–T079, T087, T097–T100,
       T108–T111, T117, T118, T130, T132.
Đợt 3: Vai C làm T123, T125; Vai E làm T124; Vai A làm T121, T122.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 1 trước, và User Story 1 phải xong trọn (ba lớp đối chiếu xanh, hằng số đã xóa) trước khi story nào khác chạm
   `extraction/`, `nlp/`, `fusion/`: một thay đổi hành vi lẫn vào lúc tách gói thì không còn cách nào chứng minh "không đổi gì".
2. User Story 3 ngay sau: nới quy tắc che số điện thoại và lưới an toàn nhiều ngôn ngữ là hai thay đổi chạm an toàn, mỗi cái đo riêng trên S1.
3. User Story 2 song song với User Story 3 (phần lớn ở `web/`); việc chuyển chữ giao diện chia theo khu vực để nhiều người làm.
4. Đợt 2 bắt đầu bằng User Story 5 (luật dữ liệu) và User Story 4 (kích hoạt), rồi gói `ID` mô phỏng; gói mô phỏng chỉ chạy ở phòng diễn tập.
5. Đợt 3 chỉ khi có đối tác ở nước sở tại và có tư vấn pháp lý; không kích hoạt `operational` cho gói nào ngoài `VN` trước đó.
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/043-asean-localisation` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).

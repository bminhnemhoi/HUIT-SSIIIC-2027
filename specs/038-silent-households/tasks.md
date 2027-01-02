---
description: "Danh sách việc của F38 — Người không lên tiếng: sổ trạng thái hộ, hàng rà soát, bản đồ im lặng"
---

# Tasks: F38 — Người không lên tiếng: sổ trạng thái hộ, hàng rà soát, bản đồ im lặng

**Đầu vào (Input)**: `specs/038-silent-households/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F38 ở commit c100e01, nên không có việc `[x]`.

**Đối chiếu mã**: commit `c100e01` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi hộ trong kiểm thử là tổng hợp; số liên lạc chỉ dạng 0900000xxx.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: dữ liệu mẫu và các ngưỡng phải có trước mọi kiểm thử.

- [x] T001 [GĐ1] [Vai E] [~2h] Script sinh sổ hộ mẫu S1 và lớp số nhà theo ô, hạt giống cố định, theo research.md R-07; có các hộ dựng sẵn cho kịch bản ở #6 (cụ bà nằm liệt nhà một tầng, ông cụ sống một mình, nhà có trẻ sơ sinh) — data/tools/gen_households.py — DoD: chạy hai lần ra hai tệp giống hệt; `households.json`, `building_cells.json` nằm trong thư mục S1; hook dữ liệu cá nhân của repo không báo — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_silence.py::test_s1_building_layer_matches_grid (`data/tools/gen_households.py` sinh thêm `building_cells.json`: 3.273 ô, hạt giống riêng nên `households.json` không đổi; các hộ dựng sẵn ở #6 đã có từ F12 T045) — Cập nhật 24/12 (Claude, Minh chưa rà): sáu hộ của phường Hòa Hiệp (S1-HH-0085, 0088, 0092, 0094, 0095, 0096) nằm ngoài biển được dời lên đất của phường, mọi trường khác giữ nguyên; bỏ 66 ô số nhà ngoài biển, còn 3.208 ô — bằng chứng: backend/tests/test_scenario_files.py::test_s1_register_has_no_household_at_sea
- [ ] T002 [GĐ1] [Vai A] [~0.5h] Chốt câu hỏi Q1 (phương án A hay B), Q2 (hạn, bán kính, ngưỡng) và Q4 (loại lưới) ở research.md, ghi người chốt và ngày — specs/038-silent-households/research.md — DoD: ba câu có câu trả lời hoặc ghi rõ "giữ mặc định"

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng và kho sổ hộ dùng chung cho mọi story.

- [x] T003 [P] [GĐ1] [Vai E] [~1h] Viết kiểm thử hợp đồng: `Household` từ chối tọa độ ngoài Việt Nam, độ phân giải `nha` thiếu tọa độ, chuỗi trông như số điện thoại; `HouseholdStatus` bắt buộc hạn với `o_lai_an_toan`, cấm hạn với trạng thái khác, bắt buộc sự vụ với `can_ho_tro` (đỏ) — backend/tests/test_households_models.py — DoD: test_household_contracts_validate đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_models.py::test_household_contracts_validate; backend/tests/test_households_models.py::test_link_and_silence_cell_contracts
- [x] T004 [GĐ1] [Vai B] [~2h] Hợp đồng `Household`, `HouseholdState`, `StatusSource`, `HouseholdStatus`, `ReviewRow`, `Coverage`, `SilenceCell`, `HouseholdLink` — backend/src/cuunan/households/models.py — DoD: T003 xanh; pyright 0 lỗi — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_models.py::test_household_contracts_validate (hợp đồng ở `backend/src/cuunan/domain/households.py`, do F12 dựng, F38 thêm hộp Việt Nam, `Episode`, `HouseholdLink`, `SilenceCell`, `Coverage.label_vi`)
- [x] T005 [P] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử nạp sổ hộ S1: đủ số hộ, đợt mở, mọi hộ đọc ra `chua_ro` (đỏ) — backend/tests/test_households_registry.py — DoD: test_registry_loads_s1 đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_registry.py::test_registry_loads_s1
- [x] T006 [GĐ1] [Vai B] [~2h] Kho sổ hộ bản bộ nhớ: nạp tệp, đợt, chỉ mục lưới theo ô 200 m, nạp cùng kịch bản khi phát lại — backend/src/cuunan/households/registry.py — DoD: T005 xanh; `CommandCenter` có thuộc tính `households` — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_registry.py::test_registry_loads_s1; backend/tests/test_households_registry.py::test_grid_index_finds_households_within_radius; backend/tests/test_household_review.py::test_registry_loads_from_the_scenario_file (kho ở `backend/src/cuunan/service/households.py`)

---

## Phase 3: User Story 1 — Sổ trạng thái hộ, im lặng không phải an toàn [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: trạng thái mặc định "chưa rõ"; sự kiện trạng thái chỉ ghi thêm, có nguồn và nhật ký; không lộ danh tính.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_status.py tests/test_households_api.py -k "unknown or append or identity"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T007 [P] [US1] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F38-01 (đỏ): sổ hộ S1 với lớp ngập S1 và không tin nào, mọi hộ trong vùng ngập ở `chua_ro`, hàng rà soát chứa đủ các hộ đó, tập "đã rõ" rỗng — backend/tests/test_households_status.py — DoD: test_silent_household_is_unknown_not_safe đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_silent_household_is_unknown_not_safe (xanh ngay trên mã F12; cố ý cho hộ không sự kiện đọc ra 'ở lại, an toàn' thì đỏ)
- [x] T008 [P] [US1] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-07 (đỏ): ghi ba sự kiện cho một hộ, lịch sử giữ đủ ba theo thứ tự, mỗi sự kiện có nguồn, người ghi, thời điểm; nhật ký có ba bản ghi `HOUSEHOLD:STATUS` và chuỗi băm không đứt — backend/tests/test_households_status.py — DoD: test_status_event_append_only_and_logged đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_status_event_append_only_and_logged
- [x] T009 [P] [US1] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-08 (đỏ): trả lời của điểm hàng rà soát và điểm bản đồ hộ không có khóa nào ngoài danh sách cho phép, không có chuỗi trông như số điện thoại — backend/tests/test_households_api.py — DoD: test_household_views_hide_identity đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_household_views_hide_identity

### Cài đặt

- [x] T010 [US1] [GĐ1] [Vai B] [~2h] Sổ trạng thái: `record_status`, `current_state` áp hạn khi đọc, tập "đã rõ" — backend/src/cuunan/households/status.py — DoD: T007, phần sổ của T008 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_silent_household_is_unknown_not_safe; backend/tests/test_households_status.py::test_status_event_append_only_and_logged (`record_status`, `current_state`, tập 'đã rõ' ở `backend/src/cuunan/service/households.py`)
- [x] T011 [US1] [GĐ1] [Vai B] [~1h] Ghi `HOUSEHOLD:STATUS` vào nhật ký cho mọi sự kiện, qua `CommandCenter` để dùng chung khóa và đồng hồ — backend/src/cuunan/service/center.py — DoD: T008 xanh; test_ledger_has_one_entry_per_transition vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_status_event_append_only_and_logged (ghi qua `CommandCenter.ledger` cùng khóa kho và đồng hồ hệ thống)

**Điểm dừng**: User Story 1 kiểm được độc lập.

---

## Phase 4: User Story 2 — Hàng rà soát riêng, đúng thứ tự [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: hàng rà soát theo thứ tự #13 mục 6.1, tách khỏi hàng sự vụ, chỉ gợi ý.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_review.py tests/test_households_api.py -k review`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T012 [P] [US2] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-02 (đỏ): sau khi nạp sổ hộ, điểm hàng đợi sự vụ không có dòng nào của hộ, điểm hàng rà soát không có sự vụ nào — backend/tests/test_households_api.py — DoD: test_review_queue_separate_from_incidents đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_review_queue_separate_from_incidents (xanh ngay; cố ý cho điểm `/api/incidents` trả thêm dòng hộ thì đỏ)
- [x] T013 [P] [US2] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F38-09 (đỏ): bốn hộ A, B, C, D như kịch bản ra đúng thứ tự A, B, C, D; hai hộ bằng nhau xếp theo mã; mười lần tính cho cùng kết quả — backend/tests/test_households_review.py — DoD: test_review_order_matches_issue_13 đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_review.py::test_review_order_matches_issue_13 (xanh ngay; cố ý đảo hai khóa đầu của thứ tự thì đỏ)
- [x] T014 [P] [US2] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-10 (đỏ): mỗi dòng có lý do tiếng Việt, gợi ý `goi_xac_minh` khi có khóa liên lạc và `di_kiem_tra` khi không; tính hàng rà soát không thêm gì vào hộp thư đi hay danh sách đề xuất điều động — backend/tests/test_households_review.py — DoD: test_review_row_has_reason_and_suggestion_only đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_review.py::test_review_row_has_reason_and_suggestion_only (xanh ngay; cố ý luôn gợi ý 'đi kiểm tra' thì đỏ)

### Cài đặt

- [x] T015 [US2] [GĐ1] [Vai B] [~2h] Hàng rà soát: lọc hộ trong vùng ngập ở `chua_ro` hoặc `mat_lien_lac`, khóa xếp research.md R-02, lý do, gợi ý, phân trang — backend/src/cuunan/households/review.py — DoD: T013, T014 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_review.py::test_review_order_matches_issue_13; backend/tests/test_households_review.py::test_review_row_has_reason_and_suggestion_only
- [x] T016 [US2] [GĐ1] [Vai B] [~1.5h] Điểm `GET /api/households/review` và `GET /api/households/map` có kiểm vai, chỉ trả trường cho phép — backend/src/cuunan/api/households.py — DoD: T009, T012 xanh; `pnpm gen:api` sinh lại kiểu — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_household_views_hide_identity; backend/tests/test_households_api.py::test_review_queue_separate_from_incidents (kiểu TypeScript sinh lại ở `web/src/lib/api/schema.d.ts`)

**Điểm dừng**: User Story 2 kiểm được độc lập; F12 dựng được thẻ "Rà soát hộ" trên điểm này.

---

## Phase 5: User Story 3 — Đi kiểm tra một hộ qua cổng duyệt [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: sự vụ kiểm tra đi qua máy trạng thái, xếp bằng quy tắc của F11, điều đội cần người chỉ huy duyệt.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_check.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T017 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F38-03 (đỏ): cán bộ trực bấm kiểm tra một hộ; có đúng một sự vụ mới đi qua các bản ghi chuyển trạng thái, một bản ghi `HOUSEHOLD:CHECK_REQUESTED`; không có kế hoạch điều động nào ở trạng thái đã duyệt cho tới khi người chỉ huy duyệt; điểm HTTP trả `created: true` — backend/tests/test_households_check.py — DoD: test_check_incident_goes_through_gates đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_check_incident_goes_through_gates
- [x] T018 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-11 (đỏ): hộ có người nằm liệt, `mat_lien_lac`, trong vùng ngập; sự vụ kiểm tra có mức P1 với mã luật mất liên lạc trong lý do; sự vụ mang nhãn "kiểm tra hộ" và trỏ về hộ — backend/tests/test_households_check.py — DoD: test_check_incident_priority_from_rules đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_check_incident_priority_from_rules
- [x] T019 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-12 (đỏ): bấm kiểm tra lần hai khi sự vụ còn mở trả cùng mã sự vụ, `created: false` — backend/tests/test_households_check.py — DoD: test_second_check_reuses_open_incident đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_second_check_reuses_open_incident
- [x] T020 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-13 (đỏ): đội báo đã đưa ra an toàn thì hộ sang `da_kiem_tra` nguồn `doi_danh_dau`; đội báo không tiếp cận được thì hộ giữ `can_ho_tro` và sự vụ về hàng đợi; thêm (AC-F38-28): hộ đã `da_kiem_tra` từ nút trên thẻ của F15 cùng sự vụ thì khi sự vụ đóng không có sự kiện `HOUSEHOLD:STATUS` thứ hai — backend/tests/test_households_check.py — DoD: test_check_resolution_updates_household và test_close_after_card_mark_adds_no_second_event đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_check_resolution_updates_household, backend/tests/test_households_check.py::test_close_after_card_mark_adds_no_second_event
- [x] T054 [P] [US3] [GĐ1] [Vai E] [~1.5h] Kiểm thử AC-F38-26, AC-F38-27, AC-F38-28 (đỏ), đường ghi của F15 vào sổ hộ: (a) hộ H-0007 ghi qua `record_status` nguồn `doi_danh_dau` chỉ tạo đúng một sự kiện và một bản ghi `HOUSEHOLD:STATUS`, mã của F15 không import kho sổ hộ; (b) `doi_truong` đội T-03, cán bộ trực và người của thẻ thu hồi ghi cho hộ của sự vụ giao đội T-02 thì bị từ chối, sổ hộ không đổi, nhật ký có lý do; (c) đội trưởng T-02 ghi hai lần cùng thẻ chỉ có một sự kiện — backend/tests/test_households_card_check.py — DoD: test_card_mark_uses_record_status_only, test_only_assigned_team_leader_can_mark, test_repeat_mark_adds_no_second_event đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_card_check.py::test_card_mark_uses_record_status_only, backend/tests/test_households_card_check.py::test_only_assigned_team_leader_can_mark, backend/tests/test_households_card_check.py::test_repeat_mark_adds_no_second_event

### Cài đặt

- [x] T021 [US3] [GĐ1] [Vai B] [~3h] `create_check_incident` theo contracts/check-incident.md: tách nhánh tạo sự vụ mới của `step_fuse` thành hàm dùng chung, dựng yêu cầu từ hộ rồi gọi hàm đó (không qua gộp trùng), gắn bằng chứng hồ sơ hộ, liên kết `kiem_tra`, không gửi tin cho người dân; điểm `POST /api/households/{id}/check` — backend/src/cuunan/households/checks.py — DoD: T017, T018, T019 xanh; toàn bộ pytest xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_check_incident_goes_through_gates (mã ở `CommandCenter.create_check_incident`, `backend/src/cuunan/service/center.py`, để mô-đun sổ hộ không có đường tạo sự vụ; bằng chứng "hồ sơ hộ" riêng chờ T022 vì cần loại bằng chứng mới)
- [x] T022 [US3] [GĐ1] [Vai B] [~1h] Sau khi chủ F01 và chủ F10 đồng ý (research.md Q3): thêm kênh `ra_soat` và loại bằng chứng hồ sơ hộ, bỏ cách nhận diện tạm qua bảng liên kết — backend/src/cuunan/domain/enums.py — DoD: kiểm thử của F01, F10 vẫn xanh; T018 xanh với kênh mới — Cập nhật 22/12 (Claude, Minh chưa rà): xong nửa kênh. Chủ F01 đồng ý ngày 22/12/2026; `Channel.RA_SOAT` có ở lõi miền, `infra/db/schema.sql`, hai tệp kiểu của web và nhãn "Rà soát hộ" (f8d598b, đỏ trước ở 6bac08f); sự vụ kiểm tra hộ và khảo sát ô mang kênh này, không bao giờ được gửi tin. Bảng liên kết vẫn trỏ sự vụ về hộ (cần cho nhãn và lịch sử hộ). Còn lại: loại bằng chứng hồ sơ hộ, chờ chủ F10 trả lời #210 trước 24/12 — Cập nhật 24/12 (Claude, Minh chưa rà): nửa còn lại xong ở #252: loại bằng chứng `HO_SO_HO`, Vai A duyệt ngày 24/12/2026; đổi loại này thành tin báo độc lập thì kiểm thử đỏ — bằng chứng: `backend/tests/test_evidence.py::test_household_review_evidence_is_not_an_independent_report`
- [x] T023 [US3] [GĐ1] [Vai B] [~1.5h] Bộ nghe sau mỗi lần đổi trạng thái sự vụ: cập nhật hộ gắn kèm khi sự vụ đóng hoặc bị chặn; bỏ qua hộ đã `da_kiem_tra` cùng sự vụ (AC-F38-28) — backend/src/cuunan/households/sync.py — DoD: T020 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_check_resolution_updates_household (bộ nghe là `HouseholdService.on_incident_closed`, gọi từ `_walk` khi sự vụ sang `RESOLVED` hoặc `REJECTED`)
- [x] T055 [US3] [GĐ1] [Vai B] [~2h] `record_status` nhận nguồn `doi_danh_dau` từ F15: chỉ `doi_truong` của đội được giao sự vụ chứa hộ, khác thì từ chối và ghi lý do; không ghi lần hai khi sự kiện mới nhất đã là `da_kiem_tra` cùng sự vụ (contracts/check-incident.md mục "Hai đường cùng nguồn `doi_danh_dau`"); chờ F15-T028 gọi qua hàm này — backend/src/cuunan/households/status.py — DoD: T054 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_card_check.py::test_only_assigned_team_leader_can_mark, backend/tests/test_households_card_check.py::test_record_status_keys_team_check_by_household_and_incident (hàm `HouseholdService.mark_checked_by_team`; từ chối ghi `AUTH:TU_CHOI` lý do `pham_vi_doi`)

**Điểm dừng**: User Story 3 kiểm được độc lập.

---

## Phase 6: User Story 4 — Hạn hiệu lực và trạng thái theo sự vụ [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: an toàn hết hạn thành mất liên lạc; trạng thái hộ đi theo sự vụ gắn kèm; đã sơ tán giữ đến hết đợt.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_status.py tests/test_households_sync.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T024 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-04 (đỏ): hộ `o_lai_an_toan` lúc 18:00 hạn 6 giờ; tua đồng hồ tới 00:01 và chạy `tick`: có sự kiện `het_han`, hộ ở `mat_lien_lac` và vào hàng rà soát; đọc trước khi `tick` chạy cũng ra `mat_lien_lac` — backend/tests/test_households_status.py — DoD: test_safe_expires_to_lost_contact đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_safe_expires_to_lost_contact
- [x] T025 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F38-14 (đỏ): gắn sự vụ thì `can_ho_tro`; đóng do đội thì `da_kiem_tra`; đóng do gọi lại an toàn thì `o_lai_an_toan` có hạn mới; bác bỏ thì `chua_ro`, trừ hộ đã `da_kiem_tra` nguồn `doi_danh_dau` cùng sự vụ thì giữ nguyên, không sự kiện mới (AC-F38-29: H-0007 đã có dấu, H-0009 chưa, sự vụ bị bác bỏ, chỉ H-0009 về `chua_ro`); thêm (AC-F38-28): đóng sự vụ khi hộ đã `da_kiem_tra` từ thẻ của F15 cùng sự vụ thì hộ giữ `da_kiem_tra`, không có sự kiện thứ hai — backend/tests/test_households_sync.py — DoD: test_household_follows_linked_incident, test_close_keeps_card_checked_state và test_rejected_incident_keeps_card_checked_state đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_sync.py::test_household_follows_linked_incident, backend/tests/test_households_sync.py::test_close_keeps_card_checked_state, backend/tests/test_households_sync.py::test_rejected_incident_keeps_card_checked_state
- [x] T026 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-15 (đỏ): hộ `da_so_tan` không hết hạn sau 24 giờ; người chỉ huy đóng đợt thì đợt mới mọi hộ về `chua_ro`, lịch sử đợt cũ còn — backend/tests/test_households_status.py — DoD: test_evacuated_does_not_expire_in_episode đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_evacuated_does_not_expire_in_episode

### Cài đặt

- [x] T027 [US4] [GĐ1] [Vai B] [~1h] Hết hạn trong `tick`: ghi sự kiện `het_han` cho hộ quá hạn — backend/src/cuunan/service/center.py — DoD: T024 xanh; test_tick_raises_p1_alert_and_stale vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_status.py::test_safe_expires_to_lost_contact
- [x] T028 [US4] [GĐ1] [Vai B] [~1.5h] Ánh xạ cách đóng sự vụ sang trạng thái hộ (bác bỏ chỉ đưa về `chua_ro` hộ chưa có `da_kiem_tra` nguồn `doi_danh_dau` cùng sự vụ, AC-F38-29); đóng đợt và điểm `POST /api/households/episode:close` chỉ cho `chi_huy` — backend/src/cuunan/households/sync.py — DoD: T025, T026 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_sync.py::test_rejected_incident_keeps_card_checked_state, backend/tests/test_households_status.py::test_evacuated_does_not_expire_in_episode

**Điểm dừng**: User Story 4 kiểm được độc lập.

---

## Phase 7: User Story 5 — Độ phủ đứng cạnh thước đo chính [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: độ phủ đúng phép đếm, theo phiên bản lớp ngập, không bao giờ giả 0% hay 100%.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_coverage.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T029 [P] [US5] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-05 (đỏ): 100 hộ trong vùng ngập, 60 hộ ở các trạng thái đã rõ; kết quả 60, 100, 0,6 và thời điểm tính — backend/tests/test_households_coverage.py — DoD: test_coverage_counts_known_over_in_flood đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_coverage.py::test_coverage_counts_known_over_in_flood
- [x] T030 [P] [US5] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-16 (đỏ): mở rộng lớp ngập thì mẫu số tăng, hộ mới vào vùng ở `chua_ro`, tỉ lệ ≤ 1, phiên bản lớp ngập đổi — backend/tests/test_households_coverage.py — DoD: test_coverage_recomputes_on_flood_change đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_coverage.py::test_coverage_recomputes_on_flood_change
- [x] T031 [P] [US5] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-17 (đỏ): không nạp sổ hộ thì `has_registry` sai và `ratio` rỗng — backend/tests/test_households_coverage.py — DoD: test_coverage_without_registry đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_coverage.py::test_coverage_without_registry

### Cài đặt

- [x] T032 [US5] [GĐ1] [Vai B] [~1.5h] Tính độ phủ theo research.md R-06 và điểm `GET /api/households/coverage` — backend/src/cuunan/households/coverage.py — DoD: T029, T030, T031 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_coverage.py::test_coverage_counts_known_over_in_flood; backend/tests/test_households_coverage.py::test_coverage_recomputes_on_flood_change; backend/tests/test_households_coverage.py::test_coverage_without_registry

**Điểm dừng**: User Story 5 kiểm được độc lập; F12 dựng ô độ phủ trên điểm này.

---

## Phase 8: User Story 6 — Bản đồ im lặng hai tầng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: tầng vùng không cần sổ hộ; tầng hộ tô theo trạng thái; khảo sát vùng đi đúng đường sự vụ kiểm tra.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_silence.py tests/test_households_check.py -k survey` và
`cd web && pnpm test:e2e e2e/households.spec.ts` (khi API đang chạy)

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T033 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F38-06 (đỏ): một ô 35 nhà trong vùng ngập không có tin có vị trí trong 6 giờ được đánh dấu im lặng kèm số nhà và thời điểm; ô có một tin thì không; tính tầng vùng không tạo sự vụ hay tin nào — backend/tests/test_households_silence.py — DoD: test_silent_cell_flagged_no_action đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_silence.py::test_silent_cell_flagged_no_action
- [x] T034 [P] [US6] [GĐ1] [Vai D] [~1h] Kiểm thử trình duyệt AC-F38-18 (đỏ): chặn mạng ngoài; bật tầng hộ thì điểm có màu theo trạng thái; thu nhỏ cả xã thì có cụm nhưng hộ mất liên lạc có người không tự di chuyển được vẫn là điểm riêng; bật tầng vùng thì ô im lặng có nhãn "tổng hợp" — web/e2e/households.spec.ts — DoD: kiểm thử đỏ khi API chạy — bằng chứng: `web/e2e/households.spec.ts` ca "tang ho va vung im lang tren ban do" (máy chủ thật, 02/01/2027)
- [x] T035 [P] [US6] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-19 (đỏ): khảo sát một ô im lặng tạo sự vụ kiểm tra ở tâm ô với độ phân giải vùng, đi qua cùng các cổng như T017 — backend/tests/test_households_check.py — DoD: test_survey_cell_creates_area_check đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_check.py::test_survey_cell_creates_area_check

### Cài đặt

- [x] T036 [US6] [GĐ1] [Vai B] [~2h] Tầng vùng: lưới vuông 200 m, đếm tin có vị trí trong khung giờ, ngưỡng cấu hình; điểm `GET /api/silence-cells` và `POST /api/silence-cells/{cell_id}/check` — backend/src/cuunan/households/silence.py — DoD: T033, T035 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_silence.py::test_silent_cell_flagged_no_action, backend/tests/test_households_check.py::test_survey_cell_creates_area_check (mã ở `backend/src/cuunan/service/silence.py` và `CommandCenter.create_area_check`)
- [x] T037 [US6] [GĐ1] [Vai D] [~3h] Lớp "vùng im lặng" (ô tô gạch chéo theo hệ thiết kế F41) và "tầng hộ" (điểm theo trạng thái), nút bật tắt, chú giải, nhãn nguồn — web/src/components/map/silence-layers.tsx — DoD: phần hiển thị của T034 xanh — bằng chứng: `web/e2e/households.spec.ts` ca "tang ho va vung im lang tren ban do" (máy chủ thật, 02/01/2027)
- [x] T038 [US6] [GĐ1] [Vai D] [~1.5h] Gom cụm có ngoại lệ cho hộ mất liên lạc không tự di chuyển được; cửa sổ ô có nút "đề nghị khảo sát vùng" — web/src/components/map/silence-layers.tsx — DoD: T034 xanh; `pnpm lint && pnpm typecheck` sạch — Người soát độc lập xác nhận 30/12 (Claude, Minh chưa rà) — bằng chứng: web/src/components/map/silence-layers.ts, web/e2e/households.spec.ts, web/test/silence-layers.test.mjs

**Điểm dừng**: User Story 6 kiểm được độc lập.

---

## Phase 9: User Story 7 — Gắn sự vụ với hộ, không tự ghép khi không chắc [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: gắn tự động chỉ khi khớp đúng một hộ; còn lại người chọn; gỡ được và khôi phục.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_link.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T039 [P] [US7] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-20 (đỏ): sự vụ cách một hộ 40 m, hộ khác 300 m; sự vụ được gắn với hộ gần, hộ sang `can_ho_tro`, có `HOUSEHOLD:LINK` — backend/tests/test_households_link.py — DoD: test_link_single_household_within_radius đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_link.py::test_link_single_household_within_radius
- [x] T040 [P] [US7] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F38-21 (đỏ): sự vụ cách hai hộ 50 m và 70 m thì không gắn; điểm ứng viên trả hai hộ theo khoảng cách, tối đa 5; cán bộ chọn một hộ thì có `HOUSEHOLD:LINK` với cách gắn `nguoi_chon` — backend/tests/test_households_link.py — DoD: test_ambiguous_link_left_to_human đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_link.py::test_ambiguous_link_left_to_human
- [x] T041 [P] [US7] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-22 (đỏ): gỡ gắn thì hộ về trạng thái trước lần gắn, có `HOUSEHOLD:UNLINK` kèm lý do — backend/tests/test_households_link.py — DoD: test_unlink_restores_previous_state đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_link.py::test_unlink_restores_previous_state

### Cài đặt

- [x] T042 [US7] [GĐ1] [Vai B] [~2h] Gắn hộ theo research.md R-04 dùng chỉ mục lưới; gọi khi sự vụ mới có vị trí và khi cán bộ ghim lại vị trí — backend/src/cuunan/households/linking.py — DoD: T039 xanh; phần tự động của T040 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_link.py::test_link_single_household_within_radius, backend/tests/test_households_link.py::test_repin_links_household, backend/tests/test_households_link.py::test_manual_merge_moves_household_link (mã trong `backend/src/cuunan/service/households.py`)
- [x] T043 [US7] [GĐ1] [Vai B] [~1h] Điểm ứng viên, gắn tay, gỡ gắn — backend/src/cuunan/api/households.py — DoD: T040, T041 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_link.py::test_ambiguous_link_left_to_human, backend/tests/test_households_link.py::test_unlink_restores_previous_state (điểm ở `backend/src/cuunan/api/routes_households.py`)
- [x] T044 [US7] [GĐ1] [Vai D] [~1.5h] Hộp chọn hộ trong chi tiết sự vụ khi gắn không chắc, kèm khoảng cách (phối hợp chủ F12, F13) — web/src/components/console/incident-detail.tsx — DoD: kiểm thử giao diện chọn được hộ và thấy nhãn đã gắn; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/households.spec.ts` ca "chon ho cho su vu khi gan khong chac" (máy chủ thật, 02/01/2027)
- [x] T056 [US7] [GĐ1] [Vai B] [~1h] Gắn hộ tự động và ô im lặng xét sai số của tọa độ thay cho nhãn số nhà — backend/src/cuunan/service/households.py, backend/src/cuunan/service/silence.py — DoD: AC-F38-30 đỏ trước, xanh sau — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: backend/tests/test_households_link.py, backend/tests/test_households_silence.py

**Điểm dừng**: User Story 7 kiểm được độc lập.

---

## Phase 10: User Story 8 — Ghi tình trạng hộ từ tổ trưởng và điểm sơ tán [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: cán bộ ghi nhanh kết quả gọi điện của tổ trưởng và điểm danh ở điểm sơ tán; kiểm vai.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_households_api.py -k "team_leader or bulk or requires_role"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T045 [P] [US8] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-23 (đỏ): cán bộ trực ghi "tổ trưởng gọi được, ở lại an toàn"; hộ ở `o_lai_an_toan` nguồn `to_truong`, người ghi là cán bộ, hạn 6 giờ — backend/tests/test_households_api.py — DoD: test_record_status_from_team_leader đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_record_status_from_team_leader
- [x] T046 [P] [US8] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-24 (đỏ): danh sách 5 mã hộ, một mã không có; 4 hộ sang `da_so_tan` nguồn `diem_so_tan`, mã sai được trả trong `unknown_ids` — backend/tests/test_households_api.py — DoD: test_bulk_evacuation_reports_unknown_ids đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_bulk_evacuation_reports_unknown_ids
- [x] T047 [P] [US8] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F38-25 (đỏ): vai `doi_truong` hoặc không đăng nhập ghi trạng thái hộ bị từ chối với thông báo tiếng Việt, sổ hộ không đổi — backend/tests/test_households_api.py — DoD: test_status_write_requires_role đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_status_write_requires_role

### Cài đặt

- [x] T048 [US8] [GĐ1] [Vai B] [~1.5h] Điểm ghi trạng thái một hộ và theo danh sách; trả 409 khi ghi "ở lại, an toàn" cho hộ đang có sự vụ mở — backend/src/cuunan/api/households.py — DoD: T045, T046, T047 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_api.py::test_record_status_from_team_leader, backend/tests/test_households_api.py::test_bulk_evacuation_reports_unknown_ids, backend/tests/test_households_api.py::test_status_write_requires_role, backend/tests/test_households_api.py::test_safe_stay_conflicts_with_open_incident (điểm ở `backend/src/cuunan/api/routes_households.py`)
- [x] T049 [US8] [GĐ1] [Vai D] [~2h] Biểu mẫu ghi tình trạng hộ (một hộ, dán danh sách mã) trong thẻ rà soát của bàn trực (phối hợp chủ F12) — web/src/components/console/household-status-form.tsx — DoD: kiểm thử giao diện ghi được và thấy dòng rời hàng rà soát; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/households.spec.ts` ca "ghi tinh trang mot ho", "dan danh sach ma ho" (máy chủ thật, 02/01/2027)

**Điểm dừng**: User Story 8 kiểm được độc lập.

---

## Phase 11: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T050 [GĐ1] [Vai E] [~1h] Đo SC-005 trên 2.000 hộ và 500 ô tổng hợp: hàng rà soát, độ phủ, tầng vùng ≤ 1 giây trên laptop demo — backend/tests/test_households_perf.py — DoD: test_review_coverage_silence_under_1s xanh hoặc số đo thật ghi vào research.md kèm commit — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_perf.py::test_review_coverage_silence_under_1s (số đo ở research.md mục "Số đo")
- [x] T051 [GĐ1] [Vai E] [~1h] Kịch bản demo S1 có sổ hộ: phát lại, ghi thứ tự hàng rà soát và độ phủ theo mốc giờ, kiểm SC-006 — specs/038-silent-households/quickstart.md — DoD: bảng kết quả trong quickstart.md bước 4 có commit; số chưa đạt ghi rõ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_households_s1_replay.py::test_s1_lost_household_tops_review_before_any_report (bảng ở quickstart.md bước 4; SC-006 chưa đạt, ghi rõ)
- [x] T052 [GĐ1] [Vai A] [~1h] Ghi căn cứ xử lý cờ sức khỏe và hoàn cảnh của hộ cho giai đoạn dùng danh sách thật (câu hỏi Q5), vào danh sách câu hỏi mở của dự án — docs/tong-the/07-cau-hoi-mo.md — DoD: có mục F38 với điều kiện mở khóa — Cập nhật 24/12 (Claude, Minh chưa rà): đã có Q11 và mục F38 với năm điều kiện mở khóa; căn cứ pháp lý là đề xuất, chờ Vai A trả lời ở Q11 — bằng chứng: docs/tong-the/07-cau-hoi-mo.md
- [x] T053 [GĐ1] [Vai B] [~0.5h] Khai báo AI cho F38 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F38; không thêm phụ thuộc mới — Cập nhật 19/12 (Claude, Minh chưa rà): hai dòng F38 ngày 18/12/2026 (nhánh `feat/f38-so-ho`, `feat/f38-kiem-tra`), cả hai ghi "Không thêm phụ thuộc" — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: theo phương án A (mặc định của F12 và #13 mục 11), ngày 12/12 chỉ trình bày F38 trên slide. Nếu nhóm chọn
phương án B, Vai A thêm story [GĐ0] theo mục Giả định của spec.

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12): dữ liệu mẫu, hợp đồng, sổ trạng thái.

- T001 · Vai E · ~2h · sổ hộ mẫu S1
- T002 · Vai A · ~0.5h · chốt Q1, Q2, Q4
- T003 · Vai E · ~1h · kiểm thử hợp đồng (đỏ)
- T004 · Vai B · ~2h · hợp đồng
- T005 · Vai E · ~0.5h · kiểm thử nạp sổ (đỏ)
- T006 · Vai B · ~2h · kho sổ hộ
- T007 · Vai E · ~1h · kiểm thử im lặng không phải an toàn (đỏ)
- T008 · Vai E · ~0.5h · kiểm thử lịch sử và nhật ký (đỏ)
- T009 · Vai E · ~0.5h · kiểm thử không lộ danh tính (đỏ)
- T010 · Vai B · ~2h · sổ trạng thái
- T011 · Vai B · ~1h · nhật ký trạng thái hộ

Tuần 2 (20–26/12): hàng rà soát, sự vụ kiểm tra, hạn hiệu lực.

- T012 · Vai E · ~0.5h · kiểm thử tách hàng (đỏ)
- T013 · Vai E · ~1h · kiểm thử thứ tự (đỏ)
- T014 · Vai E · ~0.5h · kiểm thử chỉ gợi ý (đỏ)
- T015 · Vai B · ~2h · hàng rà soát
- T016 · Vai B · ~1.5h · điểm hàng rà soát, bản đồ hộ
- T017 · Vai E · ~1h · kiểm thử sự vụ kiểm tra qua cổng (đỏ)
- T018 · Vai E · ~0.5h · kiểm thử mức do quy tắc (đỏ)
- T019 · Vai E · ~0.5h · kiểm thử không tạo trùng (đỏ)
- T020 · Vai E · ~0.5h · kiểm thử đóng sự vụ kiểm tra (đỏ)
- T021 · Vai B · ~3h · sự vụ kiểm tra
- T023 · Vai B · ~1.5h · bộ nghe đổi trạng thái
- T054 · Vai E · ~1.5h · kiểm thử đường ghi của F15 (đỏ)
- T055 · Vai B · ~2h · `record_status` nhận nguồn `doi_danh_dau` từ F15
- T056 · Vai B · ~1h · gắn hộ và ô im lặng xét sai số của tọa độ
- T024 · Vai E · ~0.5h · kiểm thử hết hạn (đỏ)
- T025 · Vai E · ~1h · kiểm thử theo sự vụ (đỏ)
- T026 · Vai E · ~0.5h · kiểm thử đã sơ tán, đóng đợt (đỏ)
- T027 · Vai B · ~1h · hết hạn trong tick
- T028 · Vai B · ~1.5h · ánh xạ cách đóng, đóng đợt

Tuần 3 (27/12–02/01): độ phủ, bản đồ im lặng, gắn hộ.

- T022 · Vai B · ~1h · kênh rà soát, loại bằng chứng (sau khi chủ F01, F10 đồng ý)
- T029 · Vai E · ~0.5h · kiểm thử độ phủ (đỏ)
- T030 · Vai E · ~0.5h · kiểm thử vùng ngập đổi (đỏ)
- T031 · Vai E · ~0.5h · kiểm thử chưa có sổ (đỏ)
- T032 · Vai B · ~1.5h · độ phủ
- T033 · Vai E · ~1h · kiểm thử tầng vùng (đỏ)
- T034 · Vai D · ~1h · kiểm thử trình duyệt bản đồ im lặng (đỏ)
- T035 · Vai E · ~0.5h · kiểm thử khảo sát vùng (đỏ)
- T036 · Vai B · ~2h · tầng vùng
- T037 · Vai D · ~3h · hai lớp bản đồ
- T038 · Vai D · ~1.5h · gom cụm, khảo sát vùng
- T039 · Vai E · ~0.5h · kiểm thử gắn một hộ (đỏ)
- T040 · Vai E · ~1h · kiểm thử gắn không chắc (đỏ)
- T041 · Vai E · ~0.5h · kiểm thử gỡ gắn (đỏ)
- T042 · Vai B · ~2h · gắn hộ
- T043 · Vai B · ~1h · điểm gắn, gỡ

Tuần 4 (03–07/01): ghi từ tổ trưởng, điểm sơ tán, giao diện, đo.

- T044 · Vai D · ~1.5h · hộp chọn hộ
- T045 · Vai E · ~0.5h · kiểm thử ghi từ tổ trưởng (đỏ)
- T046 · Vai E · ~0.5h · kiểm thử điểm danh sơ tán (đỏ)
- T047 · Vai E · ~0.5h · kiểm thử kiểm vai (đỏ)
- T048 · Vai B · ~1.5h · điểm ghi trạng thái
- T049 · Vai D · ~2h · biểu mẫu ghi tình trạng hộ
- T050 · Vai E · ~1h · đo hiệu năng
- T051 · Vai E · ~1h · kịch bản demo S1
- T052 · Vai A · ~1h · căn cứ xử lý dữ liệu nhạy cảm
- T053 · Vai B · ~0.5h · khai báo AI

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F38-01 | `backend/tests/test_households_status.py::test_silent_household_is_unknown_not_safe` | T007, T010 |
| AC-F38-02 | `backend/tests/test_households_api.py::test_review_queue_separate_from_incidents` | T012, T016 |
| AC-F38-03 | `backend/tests/test_households_check.py::test_check_incident_goes_through_gates` | T017, T021 |
| AC-F38-04 | `backend/tests/test_households_status.py::test_safe_expires_to_lost_contact` | T024, T027 |
| AC-F38-05 | `backend/tests/test_households_coverage.py::test_coverage_counts_known_over_in_flood` | T029, T032 |
| AC-F38-06 | `backend/tests/test_households_silence.py::test_silent_cell_flagged_no_action` | T033, T036 |
| AC-F38-07 | `backend/tests/test_households_status.py::test_status_event_append_only_and_logged` | T008, T010, T011 |
| AC-F38-08 | `backend/tests/test_households_api.py::test_household_views_hide_identity` | T009, T016 |
| AC-F38-09 | `backend/tests/test_households_review.py::test_review_order_matches_issue_13` | T013, T015 |
| AC-F38-10 | `backend/tests/test_households_review.py::test_review_row_has_reason_and_suggestion_only` | T014, T015 |
| AC-F38-11 | `backend/tests/test_households_check.py::test_check_incident_priority_from_rules` | T018, T021, T022 |
| AC-F38-12 | `backend/tests/test_households_check.py::test_second_check_reuses_open_incident` | T019, T021 |
| AC-F38-13 | `backend/tests/test_households_check.py::test_check_resolution_updates_household` | T020, T023 |
| AC-F38-14 | `backend/tests/test_households_sync.py::test_household_follows_linked_incident` | T025, T028 |
| AC-F38-15 | `backend/tests/test_households_status.py::test_evacuated_does_not_expire_in_episode` | T026, T028 |
| AC-F38-16 | `backend/tests/test_households_coverage.py::test_coverage_recomputes_on_flood_change` | T030, T032 |
| AC-F38-17 | `backend/tests/test_households_coverage.py::test_coverage_without_registry` | T031, T032 |
| AC-F38-18 | `web/e2e/households.spec.ts` | T034, T037, T038 |
| AC-F38-19 | `backend/tests/test_households_check.py::test_survey_cell_creates_area_check` | T035, T036, T038 |
| AC-F38-20 | `backend/tests/test_households_link.py::test_link_single_household_within_radius` | T039, T042 |
| AC-F38-21 | `backend/tests/test_households_link.py::test_ambiguous_link_left_to_human` | T040, T042, T043, T044 |
| AC-F38-22 | `backend/tests/test_households_link.py::test_unlink_restores_previous_state` | T041, T043 |
| AC-F38-23 | `backend/tests/test_households_api.py::test_record_status_from_team_leader` | T045, T048, T049 |
| AC-F38-24 | `backend/tests/test_households_api.py::test_bulk_evacuation_reports_unknown_ids` | T046, T048, T049 |
| AC-F38-25 | `backend/tests/test_households_api.py::test_status_write_requires_role` | T047, T048 |
| AC-F38-26 | `backend/tests/test_households_card_check.py::test_card_mark_uses_record_status_only` | T054, T055 |
| AC-F38-27 | `backend/tests/test_households_card_check.py::test_only_assigned_team_leader_can_mark` | T054, T055 |
| AC-F38-28 | `backend/tests/test_households_card_check.py::test_repeat_mark_adds_no_second_event`, `backend/tests/test_households_check.py::test_close_after_card_mark_adds_no_second_event`, `backend/tests/test_households_sync.py::test_close_keeps_card_checked_state` | T020, T023, T025, T054, T055 |
| AC-F38-29 | `backend/tests/test_households_sync.py::test_rejected_incident_keeps_card_checked_state` | T025, T028 |
| AC-F38-30 | `backend/tests/test_households_link.py::test_a_household_near_a_point_that_is_not_the_house_is_left_alone`; `backend/tests/test_households_silence.py::test_a_message_placed_at_the_commune_centre_does_not_end_the_silence` | T056 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: T001 trước mọi kiểm thử dùng sổ hộ S1; T003 trước T004; T005 trước T006.
- **User Story 1**: cần T004, T006. T011 qua `CommandCenter` để dùng chung khóa và đồng hồ.
- **User Story 2**: cần User Story 1. T016 cần phân quyền theo vai của F26; F12 dựng thẻ "Rà soát hộ" trên điểm này.
- **User Story 3**: cần User Story 2; T021 phối hợp chủ F11 (bộ quy tắc nhận yêu cầu dựng từ hộ) và chủ F14 (điều động);
  T022 chờ câu trả lời Q3 của chủ F01 và chủ F10; T023 cần lời gọi sau mỗi lần đổi trạng thái (cùng chỗ với bộ thông báo
  của F16). T055 cần T010; F15-T028 gọi `record_status` sau khi T055 xong (F38 không sửa spec F15).
- **User Story 4**: cần T010, T023.
- **User Story 5**: cần T010; dùng lớp vùng ngập của F22 khi có, trước đó lớp tổng hợp S1.
- **User Story 6**: T036 cần T006 (chỉ mục lưới); T037 cần lớp bản đồ của F12 và token của F41.
- **User Story 7**: cần T006, T010; T044 phối hợp chủ F12, F13.
- **User Story 8**: cần T010; T049 phối hợp chủ F12.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.
- **Việc do spec khác làm trên F38** (không đếm lại ở đây): nguồn `thiet_bi`, gắn đăng ký người thân với hộ và "lần cuối thấy" nằm ở
  F42-T018 (làm rõ Q7 của F42); kiểm thử cũ của F38 phải vẫn xanh.

## Ví dụ chạy song song (Parallel Example)

```text
Tuần 1: T001 và T003, T005, T007–T009 của Vai E viết cùng lúc; T004 rồi T006, T010, T011 của Vai B.
Tuần 2: T012–T014, T017–T020, T024–T026, T054 của Vai E song song với T015, T016, T021, T023, T055 của Vai B.
Tuần 3: T034 của Vai D song song với T033, T035 của Vai E; T037, T038 của Vai D song song với T036, T042 của Vai B.
```

## Chiến lược triển khai (Implementation Strategy)

1. User Story 1 và 2 trước: có sổ hộ và hàng rà soát là có câu chuyện "im lặng không phải an toàn" cho Chung kết.
2. Tiếp User Story 3, 4, 5: hàng rà soát dẫn được tới hành động, có hạn hiệu lực và độ phủ.
3. Sau đó User Story 6, 7, 8.
4. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/038-silent-households` trước khi mở pull request.

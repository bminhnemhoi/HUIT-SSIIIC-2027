---
description: "Danh sách việc của F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ"
---

# Tasks: F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Đầu vào (Input)**: `specs/001-domain-state-machine/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt. Ngoại lệ ghi rõ ở DoD: ca khóa hồi quy cho hành vi đã đúng (T004, T024) xanh ngay khi viết.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026; các việc GĐ0 đối chiếu lại ngày 11/12/2026 ở `d2cbf13` (nhánh `feat/khung-du-an` sau PR #46, #27, #31, #28, #47; CI xanh ở cả năm PR và ở `d2cbf13`); đối chiếu lần nữa ngày 11/12/2026 ở `1914888` (sau PR #54, #61, #60, #62; CI xanh ở `f77f49d`, `c4fa129` và `1914888`), số dòng ở mốc này ghi kèm chữ "ở 1914888". Việc `[x]` là phần đã có trong mã đã gộp, bằng chứng đã đọc trực tiếp; kiểm thử dùng làm bằng chứng không mang dấu xfail hay skip.

## Định dạng dòng việc

<!--
  MẪU TASKS CỦA DỰ ÁN (ghi đè mẫu lõi Spec Kit). Định dạng này thay cho "[ID] [P?] [Story]" của mẫu lõi.
  Tự kiểm: python tools/check_specs.py specs/001-domain-state-machine
-->

- Mã việc `T` và ba chữ số, tăng dần theo thứ tự làm; `[P]` chạy song song được; `[USn]` chỉ trong phase của story.
- `[GĐ0]`, `[GĐ1]` hoặc `[GĐ2+]`; `[Vai X]` theo báo cáo mục 13 (A trưởng nhóm; B backend và điều phối; C AI/NLP và đánh giá; D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại); `[~Nh]` với N ≤ 4.
- Sau mô tả là ` — <đường dẫn tệp>` rồi ` — DoD: …`; việc xong ghi ` — bằng chứng: …`.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: Không có việc chuẩn bị. Môi trường `backend/` (uv, pytest) đã có; F01 không thêm phụ thuộc.

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: từ vựng và bảng chuyển mà mọi story dùng. Đã có trong mã.

- [x] T001 [GĐ0] [Vai B] [~2h] Từ vựng nghiệp vụ: 16 trạng thái, mức ưu tiên, loại tác nhân, vai trò, loại bằng chứng — backend/src/cuunan/domain/enums.py — bằng chứng: backend/tests/test_schema_sql.py::test_sql_enum_matches_domain
- [x] T002 [GĐ0] [Vai B] [~3h] Bảng 24 chuyển ALLOWED và hàm chuyển trung tâm kiểm I1, I2, I6 rồi ghi một bản ghi — backend/src/cuunan/domain/state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_every_state_has_rules_and_all_reachable_from_received

---

## Phase 3: User Story 1 — Chặn chuyển trạng thái sai và ghi đúng một bản ghi nhật ký [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: mọi đổi trạng thái đi qua hàm chuyển; chỉ người chỉ huy giao đội và đề nghị cấp trên; hệ thống chỉ cảnh báo khi P1 thiếu đội.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_state_machine.py tests/test_center_flow.py` ở chế độ OFFLINE.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T003 [US1] [GĐ0] [Vai E] [~2h] Kiểm thử I1, I2, I6, I7 trên hàm chuyển và trên luồng bàn trực — backend/tests/test_state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_i1_only_commander_assigns, ::test_i2_confirmed_requires_successful_callback, ::test_i6_only_humans_reject, ::test_i7_one_ledger_entry_per_transition; backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition
- [x] T004 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F01-01: TRIAGED sang ASSIGNED bị từ chối và độ dài nhật ký không đổi — backend/tests/test_state_machine.py — DoD: test_triaged_to_assigned_rejected_without_ledger_entry có trong tệp và xanh (khóa hồi quy, hành vi đã đúng ở state_machine.py:61-62) — bằng chứng: backend/tests/test_state_machine.py::test_triaged_to_assigned_rejected_without_ledger_entry (c93578a); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T005 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử tĩnh AC-F01-09 duyệt cây cú pháp mã nghiệp vụ, báo mọi phép gán thuộc tính state ngoài hàm chuyển — backend/tests/test_state_machine.py — DoD: test_no_direct_state_assignment_outside_state_machine đỏ và chỉ ra service/center.py:293 — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: mã nghiệp vụ tự gán `inc.state` ngoài hàm chuyển (thêm vào `_walk` của service/center.py) (ở service/center.py) thì `tests/test_state_machine.py::test_no_direct_state_assignment_outside_state_machine` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T006 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F01-10 phần hàm chuyển: hệ thống, mô hình, truc_xa vào ESCALATED bị từ chối; chi_huy được — backend/tests/test_state_machine.py — DoD: test_only_a_commander_escalates_and_only_a_human_closes_an_escalation (đã có trên feat/khung-du-an từ PR #46, thử hệ thống và truc_xa) có thêm ca tác nhân MODEL bị từ chối với mã I4 và xanh — bằng chứng: backend/tests/test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation (test_state_machine.py:131-139 ở 1914888: Actor(MODEL, "llm") và Actor(MODEL, "llm", Role.CHI_HUY) cùng hệ thống và truc_xa vào ESCALATED bị từ chối với match=r"^I4", nhật ký rỗng sau bốn lần từ chối; chi_huy vào được), commit 9f777dd, gộp ở PR #61 f77f49d; không xfail; CI backend xanh ở f77f49d, c4fa129 và 1914888. DoD là khóa hồi quy trên kiểm thử đã có nên không đòi đỏ trước
- [x] T007 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử luồng AC-F01-10: một đội, hai sự vụ P1 ở TRIAGED, đề xuất điều động; sự vụ thiếu đội ở lại TRIAGED, có đúng một bản ghi ALERT:P1_KHONG_DU_DOI, có một sự kiện alert loại P1_KHONG_DU_DOI, nhật ký không có STATE:TRIAGED->ESCALATED mang tác nhân hệ thống (phần đề xuất lại sau khi giải phóng đội thuộc F03, PR #7; không viết lại ở đây) — backend/tests/test_p1_no_team.py — bằng chứng: backend/tests/test_center_flow.py::test_p1_without_team_stays_triaged_with_one_alert (test_center_flow.py:542 ở d2cbf13; khẳng định đủ bốn ý: ở lại TRIAGED, một bản ghi ALERT:P1_KHONG_DU_DOI, một sự kiện alert loại P1_KHONG_DU_DOI, không có STATE:TRIAGED->ESCALATED mang tác nhân không phải người), viết dạng xfail strict ở 84cea8d (Luân) nên đã đỏ trước, bỏ xfail ở 4c28710 sau khi #46 gộp, gộp ở PR #31 6d3957b; thêm backend/tests/test_p1_no_team.py::test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free (test_p1_no_team.py:48) và ::test_system_never_escalates_on_its_own (test_p1_no_team.py:89), gộp ở PR #46 756a361; CI xanh ở PR #31 và ở d2cbf13. Điều kiện "Vai A chấp nhận" của DoD cũ (hai kiểm thử của test_p1_no_team.py không đỏ trước) không còn cần, vì kiểm thử mang tên ban đầu đã đỏ trước

### Cài đặt

- [x] T008 [US1] [GĐ0] [Vai B] [~0.5h] Sự vụ mới bắt đầu ở RECEIVED: đổi mặc định ở models.py:200, bỏ state=CLUSTERED ở fusion/dedup.py:236, xóa phép gán ở center.py:293 — backend/src/cuunan/service/center.py — DoD: T005 xanh; test_full_rescue_flow và test_ledger_has_one_entry_per_transition vẫn xanh — bằng chứng: backend/tests/test_center_flow.py::test_full_rescue_flow (9cf4e27), backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b; sự vụ mới ở RECEIVED, không còn phép gán trạng thái ngoài hàm chuyển
- [x] T009 [US1] [GĐ0] [Vai B] [~0.5h] Thêm điều kiện chỉ người chỉ huy vào ESCALATED trong check_invariants, thông điệp tiếng Việt có dấu bắt đầu bằng mã I4 — backend/src/cuunan/domain/state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation (tác nhân hệ thống và truc_xa bị từ chối với mã I4, chi_huy được; đây là kiểm thử của T006, còn thiếu ca MODEL); backend/tests/test_p1_no_team.py::test_system_never_escalates_on_its_own; mã ở state_machine.py:74-77, điều kiện người chỉ huy ở Actor.is_commander (state_machine.py:49-51), số dòng theo merge 756a361; commit 3689313, gộp vào feat/khung-du-an qua PR #46 (merge 756a361), CI xanh nên các ca cũ của test_state_machine.py xanh. DoD "T006 xanh" mới đạt một phần: kiểm thử chưa có ca tác nhân MODEL. Theo mã, MODEL bị chặn với mã I4 vì Actor.is_commander đòi kind là HUMAN (state_machine.py:49-51 ở 756a361), nhưng chưa có kiểm thử khẳng định; T006 còn mở cho đúng ca đó
- [x] T010 [US1] [GĐ0] [Vai B] [~1h] Sửa step_propose: bỏ lời gọi chuyển P1 thiếu đội sang ESCALATED, thay bằng một bản ghi ALERT:P1_KHONG_DU_DOI (tác nhân hệ thống dieu-dong, dữ liệu kèm plan_id và state) và một sự kiện alert cùng loại (kind, incident_id, plan_id, message_vi) cho mỗi P1 trong unassigned của mỗi phương án; cùng commit với T009 — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_p1_no_team.py::test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free (sự vụ ở lại TRIAGED, đúng một bản ghi ALERT:P1_KHONG_DU_DOI mang plan_id của phương án, đúng một sự kiện alert, được giao khi có đội rảnh; đây là kiểm thử của T007, T007 đã trỏ về tên này), backend/tests/test_p1_no_team.py::test_system_never_escalates_on_its_own (không có bản ghi nào vào ESCALATED); backend/tests/test_replay.py::test_s1_scenario_safety_bar (phát lại S1 không lỗi; mô tả PR #46 ghi replay_errors rỗng; ReplayRunner chỉ gọi ingest và tick, không gọi propose_dispatch, nên vế "0 sự vụ ESCALATED, 0 lỗi TransitionError" của DoD đúng hiển nhiên, không kiểm bước đề xuất); mã ở center.py:916-919 và :944-963 (merge 756a361); T009 và T010 cùng commit 3689313, tên cảnh báo đổi theo D2 ở commit 01fba90, gộp qua PR #46 (merge 756a361). Lệch bản đặc tả cũ: dữ liệu kèm là plan_id và state thay cho plan_id và priority, vì cảnh báo chỉ phát cho P1. DoD "T006 và T007 xanh" đạt trừ ca MODEL của T006 (xem T009)
- [x] T011 [US1] [GĐ0] [Vai D] [~0.5h] Bàn trực hiện thông báo nổi tối thiểu cho sự kiện alert loại P1_KHONG_DU_DOI kèm mã phiếu; phần hiển thị đầy đủ trong bảng điều động thuộc F14 — web/src/lib/events.tsx — DoD: pnpm lint và pnpm typecheck sạch; thông báo hiện khi phát lại S1. Đối chiếu 11/12 ở d2cbf13: mã đã gộp ở PR #47 (commit 31a0b5f): sự kiện alert có message_vi hiện thông báo kèm mã phiếu (web/src/lib/live-stream.ts:173-178), tiêu đề "P1 chưa có đội phù hợp" (web/src/lib/vocab.ts:252), toast.warning ở web/src/lib/events.tsx:44; CI web (lint, typecheck, build) xanh ở PR #47. Chưa đạt vế "thông báo hiện khi phát lại S1": trình phát lại chỉ gọi ingest và tick (backend/src/cuunan/replay/runner.py:168-171), không gọi bước đề xuất, nên cảnh báo P1_KHONG_DU_DOI không phát trong lượt phát lại. Vai A sửa vế này thành một lần kiểm tay (phát lại S1, rồi bấm đề xuất điều động khi thiếu đội) hoặc một kiểm thử Playwright, rồi đánh [x] — Người soát độc lập xác nhận 30/12 (Claude, Minh chưa rà): vế phát lại kiểm bằng ca bấm đề xuất sau khi phát S1 — bằng chứng: web/e2e/dispatch.spec.ts, web/test/live-stream.test.mjs

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — Hợp đồng dữ liệu có kiểm tra ngữ nghĩa và vùng hoạt động [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tọa độ ngoài địa bàn bị từ chối với lời hỏi lại; tin không bị mất mà thành sự vụ chờ hỏi lại vị trí.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_models.py tests/test_center_flow.py` ở chế độ OFFLINE.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T012 [US2] [GĐ0] [Vai E] [~1h] Kiểm thử hợp đồng TriageDecision, Location, ExtractedRequest, EvidenceItem — backend/tests/test_models.py — bằng chứng: backend/tests/test_models.py::TestTriageDecision::test_system_p1_requires_life_rule, ::TestTriageDecision::test_human_p1_without_rule_needs_reason, ::TestLocation::test_outside_vietnam_rejected, ::TestExtractedRequest::test_missing_location_and_contact_are_flagged
- [x] T013 [P] [US2] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F01-11 trên đúng tin không dấu của tiêu chí với vùng Đắk Lắk: ghim 21.0285, 105.8542 cho vị trí ngoài vùng, không dùng được và ExtractedRequest thiếu location; ghim 12.8896, 109.2570 cho vị trí trong vùng, dùng được (phần AC-F01-03 đã có ở test_models.py trên feat/khung-du-an, xem T016) — backend/tests/test_location_area.py — DoD: test_old_names_with_out_of_area_pin_asks_again có trong tệp và xanh (khóa hồi quy, hành vi đã có từ PR #46). Đối chiếu 11/12 ở d2cbf13: chưa có kiểm thử tên này. backend/tests/test_models.py::test_out_of_area_coordinates_flagged_with_ask_back (test_models.py:174; viết dạng xfail strict ở 84cea8d dưới tên test_out_of_area_coordinates_rejected_with_ask_back, đổi tên và bỏ xfail ở 4c28710, gộp ở PR #31 6d3957b) đã dùng đúng tin không dấu và hai ghim của tiêu chí, nhưng dựng khung vùng ngay trong kiểm thử (12,15–13,75 độ vĩ, 107,45–109,50 độ kinh) thay vì vùng Đắk Lắk dựng từ cấu hình. Cách đóng: đổi khung đó sang operating_area(["Đắk Lắk"]) rồi trỏ DoD về kiểm thử này (~0,25h) — Cập nhật 22/12 (Claude, Minh chưa rà): kiểm thử đúng tên của DoD đã có từ 6783a8e (11/12), đi qua `locate()` với địa bàn dựng từ cấu hình mặc định; chỉ chưa được đánh dấu. Không đỏ trước (khóa hồi quy, hành vi có từ PR #46); hai lượt cố ý phá đều đỏ: địa bàn gồm mọi tỉnh; `usable` bỏ qua `in_area`. Thêm: kiểm thử ở mức hợp đồng cũng bỏ khung tay, dùng `operating_area(["Đắk Lắk"])` (e2622d3) — bằng chứng: `backend/tests/test_location_area.py::test_old_names_with_out_of_area_pin_asks_again`; `backend/tests/test_models.py::test_out_of_area_coordinates_flagged_with_ask_back`
- [x] T014 [P] [US2] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F01-12: tin cuu voi nuoc len toi noc có ghim 10.7769, 106.7009 thành sự vụ NEED_INFO có mã phiếu, có HOI_VI_TRI, không có trong phương án điều động — backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_center_flow.py::test_out_of_area_pin_becomes_need_info (test_center_flow.py:561 ở d2cbf13, :666 ở c4fa129; đúng tin và ghim của tiêu chí: có mã phiếu, NEED_INFO, in_area sai, vị trí không dùng được, có HOI_VI_TRI, không nằm trong lệnh giao hay danh sách chưa có đội của phương án), viết dạng xfail strict ở 84cea8d nên đã đỏ trước, bỏ xfail ở 4c28710 sau khi #46 gộp, gộp ở PR #31 6d3957b; CI xanh ở PR #31 và ở d2cbf13. Theo D7 tọa độ được giữ kèm in_area sai để người trực thấy, không bị gạt. Bản đỏ trước ở 84cea8d khẳng định lat is None; khẳng định in_area sai và vị trí không dùng được thay vào ở 4c28710 theo D7, cùng lúc bỏ xfail, nên không có lần đỏ riêng

### Cài đặt

- [x] T015 [US2] [GĐ0] [Vai B] [~2h] Validator ngữ nghĩa của TriageDecision, Location, ExtractedRequest, EvidenceItem — backend/src/cuunan/domain/models.py — bằng chứng: backend/tests/test_models.py::TestTriageDecision::test_system_p1_requires_life_rule
- [x] T016 [US2] [GĐ0] [Vai B] [~1.5h] Một định nghĩa vùng hoạt động theo D7: giá trị OperatingArea dựng từ Settings.operating_provinces bằng hợp các khung bao huyện cũ của tỉnh mới (không có tham số operating_bbox, operating_buffer_km, không kiểm qua ngữ cảnh kiểm tra); Location mang in_area và uncertainty_m, Location.usable sai khi in_area là False; ExtractedRequest ghi thiếu location khi vị trí ngoài vùng — backend/src/cuunan/geo/area.py — bằng chứng: backend/tests/test_models.py::TestLocation::test_out_of_area_coordinates_are_not_usable, backend/tests/test_models.py::TestExtractedRequest::test_out_of_area_location_counts_as_missing (thay cho kiểm thử của T013 ở phần AC-F01-03); backend/tests/test_location_area.py::test_points_in_the_merged_province_are_in_area, ::test_points_in_other_provinces_are_out_of_area, ::test_no_place_we_ship_is_ever_called_out_of_area, ::test_area_is_unknown_when_no_operating_province; mã ở geo/area.py:47-61, domain/models.py:104-121 và :150-159, config.py:57 (merge 756a361); commit 761e9ac, 0022d70, gộp qua PR #46 (merge 756a361), CI xanh nên các ca cũ của test_models.py xanh. Trên feat/khung-du-an chỉ có một nguồn vùng; AdminResolver.operating_bbox() của feat/goong-geo phải gọi OperatingArea khi nhánh đó gộp (F08-T001)
- [x] T017 [US2] [GĐ0] [Vai B] [~0.5h] Ghim của người trực kiểm OperatingArea trước khi đổi gì; tọa độ ngoài vùng ném ValueError có cụm ngoài địa bàn, API trả 409 và sự vụ không đổi — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_location_area.py::test_operator_pin_outside_the_area_is_refused (sự vụ vẫn NEED_INFO, không nhận tọa độ), backend/tests/test_location_area.py::test_incident_views_carry_radius_and_area_verdict (API trả 409); backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info vẫn có và xanh; mã ở center.py:807-818, api/main.py:178-181 (merge 756a361); commit 0022d70, gộp qua PR #46 (merge 756a361). Lệch DoD cũ: ca ghim ngoài vùng nằm ở test_location_area.py thay vì test_center_flow.py
- [x] T018 [US2] [GĐ0] [Vai D] [~1h] Bản vá tối thiểu ở bước định vị (F08 sở hữu bước này): tin có ghim ngoài vùng mà còn tên xã trong địa bàn thì giải tiếp bằng tên xã (FR-010); từ PR #46 ghim được xét trước và giữ trong Location với in_area sai (D7), sự vụ vào NEED_INFO; đối chiếu nhánh feat/goong-geo trước khi gộp (nhánh đó không sửa locate.py nhưng sửa service/center.py) — backend/src/cuunan/geo/locate.py — DoD: T014 xanh; test_geo.py xanh; không lời gọi nào dựng Location trong locate.py ném lỗi ra ngoài — Cập nhật 22/12 (Claude, Minh chưa rà): đóng, không làm, theo quyết định Vai A duyệt ngày 22/12/2026: giữ hành vi của AC-F01-11 (sự vụ vào NEED_INFO, hỏi lại người dân, vị trí mang sẵn xã đã giải để người trực ghim tay), không sửa `geo/locate.py`; FR-010, ca biên, research, hợp đồng HTTP và spec F08 (FR-007, tiêu chí 10 và 11) sửa cho khớp. Kiểm thử mới chạy đúng hai tin của tiêu chí 10 và 11 ở spec F08 qua cả luồng và khóa hành vi được giữ; bốn lượt cố ý phá đều đỏ: đi tiếp theo tên xã khi ghim ngoài vùng; bỏ xã khi có ghim; chép tọa độ vào lý do; gạt ghim (trái D7) — bằng chứng: `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator`

**Điểm dừng**: User Story 2 chạy và kiểm thử được độc lập.

---

## Phase 5: User Story 3 — Giữ sàn P1: chỉ con người được hạ mức [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: lần xếp lại không bao giờ hạ P1 do hệ thống đặt; đề xuất hạ mức được ghi lại để người quyết.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_state_machine.py tests/test_center_flow.py tests/policy/test_pol_001_p1_downgrade.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T019 [US3] [GĐ0] [Vai E] [~1h] Kiểm thử luật POL-001 chặn hệ thống và mô hình hạ P1, cho người có lý do — backend/tests/policy/test_pol_001_p1_downgrade.py — bằng chứng: backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1, ::test_human_with_reason_may_downgrade; backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward
- [x] T050 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử khóa hồi quy AC-F01-15 phần nhật ký: người truc_xa hạ P1 xuống P2 kèm lý do, bản ghi PRIORITY_OVERRIDE có actor_kind là người, actor_id của người đó, from P1, to P2, reason và role khớp — backend/tests/test_center_flow.py — DoD: test_priority_override_ledger_records_actor_levels_reason có trong tệp và xanh (khóa hồi quy, hành vi đã đúng ở center.py:504-515) — bằng chứng: backend/tests/test_center_flow.py::test_priority_override_ledger_records_actor_levels_reason (5f3dce5); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T020 [P] [US3] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử đơn vị AC-F01-14 cho keep_p1_floor của lõi miền theo bảng ở data-model.md mục 2.4: chuyển các khẳng định của test_hold_p1_unit (đang gọi _hold_p1 của service/center.py) sang hàm của lõi miền; tái cấu trúc, không đổi hành vi — backend/tests/test_state_machine.py — DoD: test_keep_p1_floor_unit đỏ khi lõi miền chưa có keep_p1_floor — Cập nhật 22/12 (Claude, Minh chưa rà): đỏ trước ở 4aeaa19 (11/12, kiểm thử nhập `keep_p1_floor` từ lõi miền khi hàm chưa có), xanh sau bcd6f01 (T022); `test_hold_p1_unit` không còn — bằng chứng: `backend/tests/test_state_machine.py::test_keep_p1_floor_unit`
- [x] T021 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử luồng AC-F01-14: hai tin cùng số 0900000456 và cùng thôn My Xuan (để vẫn gộp khi F09 chỉ tự gộp tin cùng số và cùng hộ), tin sau nuoc dang rut roi nhung ca nha van con ket tren mai o thon My Xuan — backend/tests/test_center_flow.py — bằng chứng: backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1 (test_center_flow.py:465 ở d2cbf13; đúng hai tin của tiêu chí; mức giữ P1, trạng thái không đổi, lý do có "hệ thống đề xuất hạ mức, chờ người quyết", bản ghi TRIAGE cuối có p1_held, không có PRIORITY_OVERRIDE của tác nhân không phải người, đúng một POLICY:CHAN của POL-001), viết dạng xfail strict ở 84cea8d nên đã đỏ trước, bỏ xfail ở 4c28710 sau khi #46 gộp, gộp ở PR #31 6d3957b; CI xanh ở PR #31 và ở d2cbf13. Bản đỏ trước ở 84cea8d khẳng định kept_p1_floor; khẳng định p1_held và đúng một POLICY:CHAN của POL-001 thêm ở 4c28710 theo D1, cùng lúc bỏ xfail, nên không có lần đỏ riêng

### Cài đặt

- [x] T022 [US3] [GĐ1] [Vai B] [~1h] Tách _hold_p1 (service/center.py, dòng 226-246 ở d2cbf13) vào lõi miền thành hàm thuần keep_p1_floor, bản sao quyết định được kiểm lại bằng model_validate; _retriage gọi hàm mới; tái cấu trúc, không đổi hành vi — backend/src/cuunan/domain/state_machine.py — DoD: T020 xanh; test_retriage_never_lowers_system_p1, test_human_cannot_be_silently_overridden_downward và test_p1_floor.py vẫn xanh — bằng chứng: backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward (9cf4e27), backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1 (84cea8d); xanh trên CI của feat/khung-du-an ở 9a32c5b; keep_p1_floor ở backend/src/cuunan/domain/state_machine.py:209; kiểm thử đơn vị của T020 mang tên test_keep_p1_floor_unit
- [x] T023 [US3] [GĐ0] [Vai B] [~0.5h] _retriage gọi keep_p1_floor cho quyết định của hệ thống, ghi kept_p1_floor và proposed vào bản ghi TRIAGE (phối hợp F11) — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1 (test_center_flow.py:465), backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward (test_center_flow.py:163), backend/tests/test_p1_floor.py::test_spec_scenarios_keep_p1_and_state_with_one_pol001_block (test_p1_floor.py:256), kiểm thử gộp ở PR #31 6d3957b; mã ở center.py:541-586 (_retriage), :226-246 (_hold_p1), :598-612 (_block_system_downgrade), số dòng theo d2cbf13; commit 372766a, beb12b2, gộp ở PR #46 756a361; CI xanh ở PR #46, #31 và ở d2cbf13. Lệch mô tả (bản chốt D1): _retriage gọi _hold_p1, hàm thuần của tầng dịch vụ, cho mọi P1 cũ kể cả P1 do người đặt, và cho đề nghị hạ của hệ thống qua cổng (POL-001 chặn, một POLICY:CHAN); bản ghi TRIAGE mang p1_held: {"recomputed": mức tính lại} thay cho kept_p1_floor và proposed. Tách hàm vào lõi miền là T022 (GĐ1)

**Trạng thái 11/12**: nhánh `fix/gd0-an-toan` đã gộp (PR #46, merge `756a361`); kiểm thử của Vai E gộp ở PR #31 (merge
`6d3957b`). Mã giữ logic ở tầng dịch vụ (`_hold_p1`, `_block_system_downgrade` trong `center.py`), trạng thái sự vụ
không đổi, bản ghi TRIAGE mang `p1_held` thay cho `kept_p1_floor` và `proposed`. Theo quyết định ghi ở đây ngày 10/12:
T021 và T023 đã đánh dấu xong với bằng chứng ở `d2cbf13`; T020 và T022 (tách hàm thuần `keep_p1_floor` vào lõi miền)
chuyển sang GĐ1, là việc tái cấu trúc không đổi hành vi.

**Điểm dừng**: User Story 3 chạy và kiểm thử được độc lập.

---

## Phase 6: User Story 4 — Bất biến theo thời gian: P1 quá hạn và tin báo hộ cũ [GĐ0] (Ưu tiên story: Trung bình)

**Mục tiêu**: khóa hành vi I4 (đúng một cảnh báo) và I5 bằng kiểm thử; tham số T theo quyết định của trưởng nhóm.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_state_machine.py tests/test_center_flow.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T024 [US4] [GĐ0] [Vai E] [~1h] Kiểm thử p1_overdue, should_go_stale và vòng kiểm tra định kỳ — backend/tests/test_state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_i4_p1_overdue, ::test_i5_stale_only_for_relative_reports, ::test_i4_escalated_p1_is_still_without_a_team, ::test_i4_a_p1_a_human_rejected_is_not_overdue, ::test_i5_never_takes_a_p1_out_of_the_queue; backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued, ::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen (trên feat/khung-du-an, merge 756a361; hai kiểm thử này thay test_tick_raises_p1_alert_and_stale ở commit acac208, PR #46, khi P1 thôi tự sang STALE)
- [x] T025 [US4] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F01-16: gọi tick hai lần sau quá T phút chỉ có một bản ghi ALERT:P1_QUA_HAN; sự vụ ASSIGNED không có cảnh báo; T đọc từ Settings — backend/tests/test_center_flow.py — DoD: test_p1_overdue_alert_fires_once có trong tệp và xanh (khóa hồi quy cho center.py:764-765). Đối chiếu 11/12 ở d2cbf13: chưa có kiểm thử tên này. backend/tests/test_p1_no_team.py::test_escalated_p1_still_raises_the_overdue_alert (test_p1_no_team.py:113, gộp ở PR #46 756a361) đã khẳng định hai lần tick chỉ sinh một ALERT:P1_QUA_HAN và T đọc từ Settings, nhưng cho P1 ở ESCALATED; backend/tests/test_api.py::test_background_tick_raises_p1_overdue_alert_without_replay (test_api.py:213) khẳng định một cảnh báo qua vòng kiểm tra của API. Còn thiếu ca P1 ở TRIAGED và ca ASSIGNED không cảnh báo — bằng chứng: backend/tests/test_api.py::test_background_tick_raises_p1_overdue_alert_without_replay (5db4f4d), backend/tests/test_p1_no_team.py::test_escalated_p1_still_raises_the_overdue_alert (3689313), backend/tests/test_center_flow.py::test_p1_overdue_alert_fires_once (5f3dce5); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T026 [US4] [GĐ0] [Vai B] [~1h] Vòng kiểm tra định kỳ gọi p1_overdue và should_go_stale, chống cảnh báo lặp bằng alerts_sent — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued, ::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen (merge 756a361; thay test_tick_raises_p1_alert_and_stale ở commit acac208, PR #46)
- [x] T027 [US4] [GĐ1] [Vai B] [~0.5h] Đặt giá trị mặc định của T theo quyết định của Vai A (research.md R-07) — backend/src/cuunan/config.py — DoD: giá trị và ngày duyệt ghi ở research.md; kiểm thử không chứa số phút cứng — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: `backend/src/cuunan/config.py` `p1_escalation_minutes = 30`; specs/001-domain-state-machine/research.md R-07; kiểm thử đọc T từ `Settings`: `backend/tests/test_state_machine.py::test_i4_p1_overdue`, `backend/tests/test_center_flow.py`, `backend/tests/test_p1_no_team.py`

**Điểm dừng**: User Story 4 chạy và kiểm thử được độc lập.

---

## Phase 7: User Story 5 — Kiểm thử thuộc tính trên chuỗi chuyển ngẫu nhiên [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: 1.000 chuỗi chuyển ngẫu nhiên, hạt giống cố định, kiểm I1, I2, I6 và số bản ghi; không thêm phụ thuộc (research.md R-03).

**Kiểm thử độc lập**: `uv run pytest -q tests/test_state_machine_property.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T028 [US5] [GĐ1] [Vai E] [~2h] Viết bộ sinh chuỗi chuyển bằng random.Random với hạt giống từ CUUNAN_PROPERTY_SEED và kiểm thử AC-F01-04 với bộ kiểm bất biến độc lập — backend/tests/test_state_machine_property.py — DoD: test_random_walks_keep_invariants chạy 1.000 chuỗi; khi hỏng in hạt giống và chuỗi bước — bằng chứng: backend/tests/test_state_machine_property.py::test_random_walks_keep_invariants (c99b811); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T029 [US5] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F01-18 (phủ mọi chuyển và mọi dạng tác nhân) và AC-F01-20 (cùng hạt giống cho cùng kết quả, đo thời gian) — backend/tests/test_state_machine_property.py — DoD: test_random_walks_cover_all_transitions và test_random_walks_are_reproducible có trong tệp — bằng chứng: backend/tests/test_state_machine_property.py::test_random_walks_are_reproducible (c99b811), backend/tests/test_state_machine_property.py::test_random_walks_cover_all_transitions (c99b811); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T030 [US5] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F01-19: gỡ tạm kiểm tra I1 bằng monkeypatch thì bộ kiểm báo vi phạm — backend/tests/test_state_machine_property.py — DoD: test_property_check_detects_removed_guard xanh, chứng minh bộ kiểm không gọi lại check_invariants — bằng chứng: backend/tests/test_state_machine_property.py::test_property_check_detects_removed_guard (c99b811); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T031 [US5] [GĐ1] [Vai B] [~2h] Sửa các vi phạm mà kiểm thử thuộc tính tìm ra (nếu có) và giữ thời gian chạy trong ngưỡng — backend/src/cuunan/domain/state_machine.py — DoD: T028, T029 xanh trên CI; thời gian ≤ 10 giây [Mục tiêu] ghi vào mục Hiện trạng — Cập nhật 22/12 (Claude, Minh chưa rà): kiểm thử thuộc tính không tìm ra vi phạm nào để sửa, kể cả khi chạy thêm 20 hạt giống khác (`CUUNAN_PROPERTY_SEED` = 7919 × 1…20): 0/20 đỏ. 1.000 chuỗi chạy cả tệp trong 1,1 giây trên laptop dev (mốc ≤ 10 giây [Mục tiêu]); kiểm thử tự khẳng định mốc này — bằng chứng: `backend/tests/test_state_machine_property.py::test_random_walks_keep_invariants`, `backend/tests/test_state_machine_property.py::test_random_walks_are_reproducible`

**Điểm dừng**: User Story 5 chạy và kiểm thử được độc lập.

---

## Phase 8: User Story 6 — Siết máy trạng thái: lối ra khỏi leo thang, bảng tác nhân, khóa gán, ghi nguyên tử [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bộ chuyển cuối khỏi ESCALATED (D3), bảng tác nhân, khóa gán lúc chạy, ghi nhật ký nguyên tử; người chỉ huy có thao tác leo thang và trả về hàng chờ.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_state_machine.py tests/test_center_flow.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T032 [P] [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F01-21: người chỉ huy trả ESCALATED về TRIAGED, người đóng ESCALATED sang RESOLVED, hệ thống bị từ chối — backend/tests/test_state_machine.py — DoD: test_escalated_has_human_exits đỏ trên mã hiện tại — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bảng tác nhân cho hệ thống trả ESCALATED về TRIAGED (ở domain/state_machine.py) thì `tests/test_state_machine.py::test_escalated_has_human_exits` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T033 [P] [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử tham số hóa AC-F01-22 trên mọi cặp chuyển và bảy dạng tác nhân theo data-model.md mục 2.1 — backend/tests/test_state_machine.py — DoD: test_actor_matrix đỏ trên mã hiện tại — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bảng tác nhân cho hệ thống đóng ESCALATED sang RESOLVED (ở domain/state_machine.py) thì `tests/test_state_machine.py::test_actor_matrix` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T034 [P] [US6] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F01-23: gán thẳng incident.state ngoài hàm chuyển ném lỗi AG5 và trạng thái không đổi — backend/tests/test_state_machine.py — DoD: test_direct_state_assignment_raises đỏ trên mã hiện tại — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: Incident bỏ chốt chặn gán `state` ngoài transition() (ở domain/models.py) thì `tests/test_state_machine.py::test_direct_state_assignment_raises` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T035 [P] [US6] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F01-24 với kho nhật ký giả ném lỗi khi ghi — backend/tests/test_state_machine.py — DoD: test_failed_ledger_append_keeps_state đỏ trên mã hiện tại (state_machine.py:86 đổi trước dòng 89) — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: ghi nhật ký lỗi thì không trả sự vụ về trạng thái cũ (ở domain/state_machine.py) thì `tests/test_state_machine.py::test_failed_ledger_append_keeps_state` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T036 [US6] [GĐ1] [Vai B] [~1h] Chốt bộ chuyển khỏi ESCALATED theo D3: ESCALATED sang PROPOSED và ESCALATED sang RESOLVED đã có từ PR #46; thêm ESCALATED sang TRIAGED vào ALLOWED nếu Vai A duyệt — backend/src/cuunan/domain/state_machine.py — DoD: phần hàm chuyển của T032 xanh; test_every_state_has_rules_and_all_reachable_from_received xanh — Cập nhật 18/12 (Claude, Minh chưa rà): Vai A duyệt 18/12/2026 thêm `ESCALATED → TRIAGED` (người chỉ huy trả sự vụ về hàng chờ xã); dòng này đã có trong `ALLOWED` và `ALLOWED_ACTORS` (`_CMD`), bộ chuyển cuối là 27. Kiểm bằng cố ý gỡ `TRIAGED` khỏi đích của `ESCALATED` thì 7 kiểm thử chuyển đỏ (bảng tác nhân, ma trận tác nhân, lối ra của người, trả về hàng chờ ở dịch vụ và API) — bằng chứng: backend/tests/test_state_machine.py::test_escalated_has_human_exits; backend/tests/test_state_machine.py::test_every_state_has_rules_and_all_reachable_from_received; backend/tests/test_escalation.py::test_commander_escalates_and_returns_the_incident_to_the_commune_queue
- [x] T037 [US6] [GĐ1] [Vai B] [~1.5h] Thao tác escalate, return_to_queue, resolve_escalated của bộ điều phối, mỗi thao tác gọi transition một lần — backend/src/cuunan/service/center.py — DoD: T032 xanh; bản ghi mang mã và vai trò người làm — bằng chứng: backend/tests/test_state_machine.py::test_escalated_has_human_exits; xanh trên CI của feat/khung-du-an ở 9a32c5b; backend/src/cuunan/service/center.py:2013-2031, điểm cuối ở backend/src/cuunan/api/main.py:619,630,721
- [x] T038 [US6] [GĐ1] [Vai B] [~1h] Ba endpoint leo thang, trả về hàng chờ, đóng theo contracts/http-state-surface.md mục 3 — backend/src/cuunan/api/main.py — DoD: kiểm thử API trả 403 cho truc_xa ở endpoint leo thang; pnpm gen:api sinh lại kiểu — Cập nhật 18/12 (Claude, Minh chưa rà): ba endpoint `/escalate`, `/return-to-queue`, `/resolve` làm ở 35e51f9 sau kiểm thử đỏ ở a43f5ef; kiểu web sinh lại ở a2ce683; chờ T036 nên chưa đánh dấu — bằng chứng: backend/tests/test_escalation.py::test_escalate_endpoint_is_for_the_commander_only; backend/tests/test_escalation.py::test_escalation_endpoints_walk_the_incident
- [x] T039 [US6] [GĐ1] [Vai B] [~3h] Bảng ALLOWED_ACTORS cho mọi chuyển của ALLOWED và kiểm trong check_invariants — backend/src/cuunan/domain/state_machine.py — DoD: T033 xanh; toàn bộ test_center_flow.py xanh; kiểm thử cũ dùng SYSTEM cho chuyển chỉ dành cho người (ví dụ test_i2_confirmed_requires_successful_callback) được sửa sang tác nhân người — bằng chứng: backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b; ALLOWED_ACTORS ở backend/src/cuunan/domain/state_machine.py:51
- [x] T040 [US6] [GĐ1] [Vai B] [~2h] Khóa gán state của Incident lúc chạy, chỉ mở trong transition — backend/src/cuunan/domain/models.py — DoD: T034 xanh; nạp lại sự vụ từ kho vẫn chạy — bằng chứng: backend/tests/test_state_machine.py::test_direct_state_assignment_raises; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T041 [US6] [GĐ1] [Vai B] [~0.5h] Ghi nhật ký nguyên tử: khôi phục state và last_update_at khi ledger.append lỗi rồi ném lại — backend/src/cuunan/domain/state_machine.py — DoD: T035 xanh — bằng chứng: backend/tests/test_state_machine.py::test_failed_ledger_append_keeps_state; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T042 [US6] [GĐ1] [Vai B] [~0.5h] Cập nhật bảng chuyển theo bộ chuyển cuối của T036 (nhánh tích hợp đang ghi 26 dòng) và cột tác nhân trong tài liệu kiến trúc; đề nghị Vai A sửa danh mục tính năng — docs/kien-truc/README.md — DoD: số chuyển trong tài liệu khớp ALLOWED — Cập nhật 18/12 (Claude, Minh chưa rà): bảng "Danh sách chuyển hợp lệ" ghi 27 chuyển, khớp `ALLOWED_ACTORS` (3591c1b); kiểm bằng cố ý xóa dòng 27 thì kiểm thử khớp bảng chuyển đỏ. Danh mục tính năng (`docs/FEATURES.md`, F01) sửa "bảng 24 chuyển" thành 27, chờ Vai A rà — bằng chứng: backend/tests/test_architecture_doc.py::test_transition_table_matches_allowed_actors

**Điểm dừng**: User Story 6 chạy và kiểm thử được độc lập.

---

## Phase 9: User Story 7 — Đủ 15 hợp đồng, hợp đồng nào cũng có kiểm tra ngữ nghĩa [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: kiểm kê 15 hợp đồng; mỗi hợp đồng có kiểm tra ngữ nghĩa và ca sai nghĩa.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_models.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T043 [US7] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F01-25 kiểm kê 15 tên hợp đồng, cấm trường lạ và một ca sai nghĩa cho mỗi hợp đồng — backend/tests/test_models.py — DoD: test_contract_inventory đỏ ở các hợp đồng chưa có kiểm tra; SitRep và CAPAlert đánh dấu chờ F17 — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: gỡ hợp đồng CAPAlert khỏi domain/models.py; mã dùng hợp đồng này không nạp được nên kiểm thử đỏ ngay lúc nạp (ở domain/models.py) thì `tests/test_models.py::test_contract_inventory` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T044 [US7] [GĐ1] [Vai B] [~2h] Kiểm tra ngữ nghĩa cho Incident, ProposedAction, PolicyVerdict, DecisionLogEntry theo data-model.md mục 4 — backend/src/cuunan/domain/models.py — DoD: phần tương ứng của T043 xanh; toàn bộ kiểm thử xanh — bằng chứng: backend/tests/test_models.py::test_contract_inventory; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T045 [US7] [GĐ1] [Vai B] [~1h] Kiểm tra ngữ nghĩa cho Assignment, CitizenMessage — backend/src/cuunan/domain/models.py — DoD: T043 xanh trừ hai hợp đồng chờ F17 — bằng chứng: backend/tests/test_models.py::test_contract_inventory; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: User Story 7 chạy và kiểm thử được độc lập.

---

## Phase 10: User Story 8 — Mở rộng hợp đồng cho tiếp nhận đa kênh, chế độ vận hành và rà soát hộ [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: đổi hợp đồng theo yêu cầu của F05 (PR #23), F19 (PR #10), F38 (PR #25); phần đã có việc ở spec đề nghị thì F01 chỉ viết kiểm thử và duyệt.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_models.py tests/test_schema_sql.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T051 [P] [US8] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F01-26: RawMessage nhận văn bản 10.000 ký tự, từ chối 10.001; reported_location 12.8896, 109.2570, 25 m, nguồn pin được nhận; độ chính xác 0 m hay nguồn lạ bị từ chối; tin không có reported_location vẫn hợp lệ — backend/tests/test_models.py — DoD: test_raw_message_keeps_long_text_and_reported_location đỏ trên mã hiện tại — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: RawMessage hạ giới hạn văn bản xuống 5.000 ký tự (ở domain/models.py) thì `tests/test_models.py::test_raw_message_keeps_long_text_and_reported_location` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T052 [P] [US8] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F01-27, AC-F01-28: ProposedAction loại DOI_CHE_DO được nhận, loại lạ vẫn bị từ chối; RawMessage kênh ra_soat được nhận — backend/tests/test_models.py — DoD: test_proposed_action_accepts_mode_change và test_channel_has_household_review đỏ trên mã hiện tại; test_schema_sql.py vẫn đối chiếu kênh với lược đồ — Cập nhật 22/12 (Claude, Minh chưa rà): `test_channel_has_household_review` đỏ trước ở 6bac08f (Channel không có RA_SOAT), xanh sau f8d598b (Vai A đồng ý kênh ngày 22/12/2026, F38 câu Q3); kiểm thử đối chiếu cùng lúc lõi miền, lược đồ, hai tệp kiểu của web và nhãn tiếng Việt, bốn lượt cố ý phá (bỏ giá trị ở từng nơi) đều đỏ. `test_proposed_action_accepts_mode_change` không đỏ trước vì `DOI_CHE_DO` đã có từ F19; hai lượt cố ý phá đều đỏ (3ec4fb0) — bằng chứng: `backend/tests/test_models.py::test_channel_has_household_review`; `backend/tests/test_models.py::test_proposed_action_accepts_mode_change`

### Cài đặt

- [x] T053 [US8] [GĐ1] [Vai B] [~1h] Giới hạn RawMessage.text lên 10.000 ký tự; lớp ReportedLocation (lat, lon, accuracy_m lớn hơn 0, source pin hoặc device) đặt trong lõi miền và trường reported_location tùy chọn; cột reported_location của bảng report trong infra/db/schema.sql; trả lời F05 câu hỏi Q3, Q4 trên PR #23, đề nghị F05-T029 dùng lớp này thay vì định nghĩa lớp thứ hai — backend/src/cuunan/domain/models.py — DoD: T051 xanh; test_models.py và test_schema_sql.py xanh — bằng chứng: backend/tests/test_models.py::test_raw_message_keeps_long_text_and_reported_location; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [ ] T054 [US8] [GĐ1] [Vai B] [~0.5h] Duyệt phần từ vựng của F19-T012 (DOI_CHE_DO, cùng PR với POL-013), F38-T022 (kênh ra_soat) và loại hành động GOI_DICH_VU_BAN_DO của nhánh tích hợp bản đồ (PR #16, cùng thay đổi với POL-007), trả lời F38 câu hỏi Q3 trên PR #25; giá trị mới phải có trong infra/db/schema.sql và web/src/lib/vocab.ts trong cùng thay đổi — backend/src/cuunan/domain/enums.py — DoD: T052 xanh sau khi F19-T012 và F38-T022 gộp; test_schema_sql.py xanh; khi nhánh bản đồ gộp, test_every_action_type_has_a_rule của F18 xanh với GOI_DICH_VU_BAN_DO — Cập nhật 22/12 (Claude, Minh chưa rà): phần `ra_soat` xong (Minh đồng ý ngày 22/12/2026, f8d598b; câu trả lời Q3 ghi ở F38 research.md và PR #25). Phần máy kiểm của DoD đã xanh: T052, `test_schema_sql.py`, `test_every_action_type_has_a_rule` với `GOI_DICH_VU_BAN_DO`. `DOI_CHE_DO` và `GOI_DICH_VU_BAN_DO` là giá trị của `ProposedAction.action`, không phải enum lưu trữ nên không có trong lược đồ hay nhãn web. Còn lại: Minh (Vai B) tự đọc hai giá trị này rồi đánh dấu

**Điểm dừng**: User Story 8 chạy và kiểm thử được độc lập.

---

## Phase 11: User Story 9 — Máy trạng thái cho chỉ huy tỉnh và nút xã: tập vai I1, thu hồi lệnh giao, tác nhân và thời điểm gốc [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: theo yêu cầu của F33 (PR #37) và F34 (PR #38): `chi_huy_tinh` trong tập vai I1 nhưng không có quyền I4; chuyển thu hồi `ASSIGNED → TRIAGED` có lý do; thao tác ở tầng dịch vụ nhận tác nhân, thời điểm gốc và nơi ghi nhật ký.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_state_machine.py tests/test_center_flow.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T055 [P] [US9] [GĐ2+] [Vai E] [~1h] Viết kiểm thử AC-F01-29, AC-F01-30: chi_huy_tinh giao đội được, chi_huy_tinh không duyệt phương án thì sự vụ về TRIAGED với một bản ghi mang vai chi_huy_tinh, truc_tinh bị từ chối mã I1, chi_huy_tinh leo thang bị từ chối mã I4; chi_huy thu hồi có lý do thì về TRIAGED với một bản ghi, sự vụ hết đội, đội về sẵn sàng; hệ thống, truc_xa hay lý do rỗng bị từ chối mã I1, không bản ghi — backend/tests/test_state_machine.py — DoD: test_provincial_commander_assigns_but_cannot_escalate và test_commander_revokes_assignment_with_reason đỏ trên mã hiện tại — Cập nhật 24/12 (Claude, Minh chưa rà): đã có nửa thu hồi (test_commander_revokes_assignment_with_reason); còn nửa chi_huy_tinh, chờ vai này ở F33-T019 — bằng chứng: backend/tests/test_state_machine.py
- [ ] T056 [P] [US9] [GĐ2+] [Vai E] [~1h] Viết kiểm thử AC-F01-31: ghi kết quả gọi lại, đổi mức, ghim vị trí, duyệt phương án gọi với tác nhân tx-01, thời điểm 08:15 ngày 20/3/2027 và một nơi ghi đối chiếu riêng; mọi bản ghi mang đúng ba thứ đó và nằm ở nơi ghi riêng; gọi không truyền thì giữ hành vi cũ — backend/tests/test_center_flow.py — DoD: test_service_calls_keep_original_actor_and_time đỏ trên mã hiện tại

### Cài đặt

- [ ] T057 [US9] [GĐ2+] [Vai B] [~1h] Vị từ riêng cho tập vai I1 (người chi_huy hoặc chi_huy_tinh), dùng ở I1 và ở chuyển thu hồi; giữ vị từ is_commander cho I4; trả lời F33 câu hỏi Q4 trên PR #37, đề nghị F33-T051 dùng vị từ mới thay vì nới is_commander — backend/src/cuunan/domain/state_machine.py — DoD: phần chi_huy_tinh của T055 xanh sau khi F33-T019 thêm vai; test_only_a_commander_escalates_and_only_a_human_closes_an_escalation vẫn xanh
- [x] T058 [US9] [GĐ2+] [Vai B] [~1.5h] Duyệt F34-T062 theo data-model.md mục 2.1b (dòng ALLOWED, điều kiện I1 có lý do không rỗng, thông điệp mã I1); thêm hàm dịch vụ revoke_assignment() bỏ đội được giao và trả đội về sẵn sàng khi hết việc, phần F34-T062 không ghi; trả lời F34 câu hỏi Q6 (b) trên PR #38 — backend/src/cuunan/service/center.py — DoD: phần thu hồi của T055 xanh; số chuyển trong docs/kien-truc/README.md khớp ALLOWED — Cập nhật 24/12 (Claude, Minh chưa rà): đã có chuyển thu hồi, chỉ chi_huy, bắt buộc lý do; hàm dịch vụ nằm ở service/recall.py thay cho revoke_assignment() trong center.py — bằng chứng: backend/tests/test_state_machine.py::test_commander_revokes_assignment_with_reason, backend/tests/test_recall_and_silence.py, backend/tests/test_architecture_doc.py
- [ ] T059 [US9] [GĐ2+] [Vai B] [~3h] Thao tác ở tầng dịch vụ có ghi nhật ký nhận actor, at và nơi ghi nhật ký tùy chọn, truyền xuống transition() và mọi ledger.append(); trả lời F34 câu hỏi Q6 (a) trên PR #38 để F34-T037 bọc các hàm này — backend/src/cuunan/service/center.py — DoD: T056 xanh; toàn bộ kiểm thử cũ xanh

- [ ] T064 [US9] [GĐ2+] [Vai B] [~1h] Một tập vai I1 dùng chung cho hàm chuyển và POL-004 (#40 mục 4, F33 PR #37 câu hỏi Q4): hằng tập vai ở lõi miền (tên đề xuất ASSIGN_ROLES, gồm chi_huy và chi_huy_tinh) mà Actor.may_assign của T057 và điều kiện vai của POL-004 cùng đọc, thay cho phép so thẳng với chi_huy ở backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py:15; viết trước kiểm thử hợp đồng; phối hợp chủ F18 (F18-T057 viết kiểm thử POL-004, F18-T059 duyệt phần POL-004 của F33-T051) để POL-004 không giữ danh sách vai thứ hai — backend/src/cuunan/domain/state_machine.py — DoD: backend/tests/test_state_machine.py::test_i1_and_pol004_share_one_role_set xanh (chi_huy_tinh vào được ASSIGNED và được POL-004 CHO_PHEP với phương án đã duyệt; truc_tinh bị cả hai từ chối) sau T057 và F33-T019; backend/tests/policy/test_pol_004_dispatch_approval.py vẫn xanh
**Điểm dừng**: User Story 9 chạy và kiểm thử được độc lập.

---

## Phase 12: User Story 10 — Từ vựng cho tổng đài tự động, chỉ huy tỉnh, liên thông đối tác, diễn tập, phát hành mô hình và gói vùng [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: thêm giá trị từ vựng và trường hợp đồng theo yêu cầu của F29 (PR #34), F31 (PR #36), F33 (PR #37), F35 (PR #39), F36 (PR #44), F37 (PR #51), F42 (PR #52), F43 (PR #57); F01 viết kiểm thử trước và duyệt. Sổ đăng ký các thay đổi ở data-model.md mục 1.7. Loại hành động mới vào mã cùng PR với luật của nó (data-model.md mục 1.7).

**Kiểm thử độc lập**: `uv run pytest -q tests/test_models.py tests/test_state_machine.py tests/test_schema_sql.py`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T060 [P] [US10] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử AC-F01-32 đến AC-F01-35: mối nguy, hai kênh, loại bằng chứng mới được nhận và khớp lược đồ; năm loại hành động mới được nhận, loại lạ bị từ chối; GUI_DOI_TAC thiếu partner_id hay có khóa lạ bị từ chối; tác nhân partner bị từ chối ở mọi chuyển; nguồn drill bị từ chối ngoài chế độ diễn tập — backend/tests/test_models.py — DoD: test_gd2_vocabulary, test_partner_payload_is_closed, test_drill_source_only_in_drill_mode và test_state_machine.py::test_partner_actor_cannot_transition đỏ trên mã hiện tại

### Cài đặt

- [ ] T061 [US10] [GĐ2+] [Vai B] [~1h] Duyệt các loại hành động GUI_TIN_DOI, PHAT_CAU_THOAI, DUYET_DIEU_DONG_NGOAI_XA, XUAT_TONG_QUAN_QUOC_GIA, BAT_BAN_PHAT_HANH, QUAY_VE_BAN_PHAT_HANH: mỗi giá trị vào ProposedAction.action trong cùng PR với luật đầu tiên của nó (F29-T068 POL-014, F31-T053 POL-016, F33-T052 POL-017, F33-T099 POL-018, F37-T094 POL-020), không thêm trước; nhắn cách làm này trên PR #34, #36, #37, #51 — backend/src/cuunan/domain/models.py — DoD: phần loại hành động của T060 xanh sau khi các luật đó gộp; backend/tests/policy/test_rule_coverage.py của F18 (T008) vẫn xanh
- [ ] T062 [US10] [GĐ2+] [Vai B] [~1.5h] Duyệt phần từ vựng của F33-T019 (vai), F36-T020 (tác nhân partner, hai kênh, loại bằng chứng, GUI_DOI_TAC kèm kiểm dữ liệu kèm), F35-T084 (nguồn drill); bảng tác nhân của T039 không có dòng nào cho partner; trả lời F36 câu hỏi Q2 trên PR #44 (mối nguy của F31 tách sang T065) — backend/src/cuunan/domain/enums.py — DoD: T060 xanh sau khi các việc đó gộp; test_schema_sql.py xanh
- [ ] T063 [US10] [GĐ2+] [Vai B] [~0.5h] Cập nhật tài liệu kiến trúc cho GĐ2+: tập vai I1, chuyển thu hồi, loại tác nhân đối tác; đề nghị Vai A sửa danh mục tính năng — docs/kien-truc/README.md — DoD: số chuyển và tập vai trong tài liệu khớp mã — Cập nhật 24/12 (Claude, Minh chưa rà): đã có dòng 28 (thu hồi lệnh) trong bảng, sơ đồ và số chuyển; còn tập vai I1 và tác nhân đối tác, chờ T057 và T062 — bằng chứng: backend/tests/test_architecture_doc.py

- [ ] T065 [US10] [GĐ2+] [Vai B] [~0.5h] Mối nguy nguy_hiem_tinh_mang (người báo xác nhận có nguy hiểm tính mạng, chưa rõ loại) vào Hazard, enum hazard của infra/db/schema.sql và nhãn ở web/src/lib/vocab.ts trong cùng thay đổi; viết trước kiểm thử hợp đồng; trả lời F31 câu hỏi Q6 trên PR #36 và duyệt F31-T033. Việc này CHẶN F31: chưa có giá trị này thì không bật tổng đài tự động trên đường dây thật (#40 mục 4) — backend/src/cuunan/domain/enums.py — DoD: backend/tests/test_models.py::test_unspecified_life_threat_hazard_is_accepted xanh; backend/tests/test_schema_sql.py::test_sql_enum_matches_domain xanh
- [ ] T066 [US10] [GĐ2+] [Vai B] [~1.5h] Hợp đồng F37 (#51 câu hỏi Q1, Q3) và hai trường mới của DecisionLogEntry: khi action là BAT_BAN_PHAT_HANH hoặc QUAY_VE_BAN_PHAT_HANH, validator của ProposedAction đòi đủ ba khóa bên gọi release_id, site, reason, cho phép khóa bộ nạp của POL-020 có tên ở F18 data-model.md mục 1.1 và từ chối mọi khóa khác (F37-T018); TriageDecision.release_id và ExtractedRequest.release_id tùy chọn, mặc định None, đặt cạnh model_version (F37-T017); ba vai hoi_dong_mo_hinh, ky_su_ai, kiem_nhan vào Role và enum app_role, không có dòng nào trong bảng tác nhân (F37-T020; dòng quyền thêm vào backend/src/cuunan/auth/permissions.py đã có trên feat/khung-du-an); duyệt DecisionLogEntry.release_id và locale_pack do F02-T053 thêm cùng phần băm; hai loại hành động vào mã cùng PR với POL-020 (F37-T094) theo T061; viết trước kiểm thử hợp đồng; trả lời F37 câu hỏi Q1 trên PR #51 — backend/src/cuunan/domain/models.py — DoD: backend/tests/test_models.py::test_release_actions_have_closed_payload (thiếu site hay có khóa lạ thì từ chối, có khóa bộ nạp gate_verdict thì nhận), backend/tests/test_models.py::test_release_id_is_optional_on_triage_and_extraction, backend/tests/test_state_machine.py::test_model_governance_roles_cannot_transition, backend/tests/test_models.py::test_log_entry_release_id_is_optional và backend/tests/test_models.py::test_log_entry_locale_pack_is_optional xanh sau khi F37-T017, F37-T018, F37-T020 và F02-T053 gộp; test_ledger.py và test_schema_sql.py vẫn xanh
- [ ] T067 [US10] [GĐ2+] [Vai B] [~1.5h] Loại hành động KICH_HOAT_GOI_VUNG của F43 (#57 câu hỏi Q4) vào ProposedAction.action cùng PR với luật kích hoạt gói vùng POL-022 (F43-T082; giá trị hành động của F43-T081 gộp vào F43-T082), với dữ liệu kèm đóng theo data-model.md mục 1.8: đủ khóa bên gọi operation, activation_id, pack_sha256, mode, reason; khóa bộ nạp của POL-022 được phép; khóa khác bị từ chối; tác nhân chỉ human. Duyệt PolicyVerdict.reason_code do F18-T060 thêm (dạng ^[A-Z][A-Z0-9_]{2,63}$; POL-023 dùng nó và áp trên GOI_LLM_DAM_MAY có sẵn, không thêm loại hành động). Đề nghị F43 dùng POL-022, POL-023 thay cho tên tạm POL-LOCALE-ACT, POL-DATA-XFER, vì kiểm tra ngữ nghĩa của PolicyVerdict (T044, data-model.md mục 4) đòi rule_id dạng POL và ba chữ số; viết trước kiểm thử hợp đồng; trả lời F43 câu hỏi Q4, Q6 trên PR #57 — backend/src/cuunan/domain/models.py — DoD: backend/tests/test_models.py::test_region_pack_activation_is_an_action (thiếu pack_sha256, có khóa lạ hay tác nhân system thì từ chối) và backend/tests/test_models.py::test_policy_verdict_reason_code_is_optional xanh sau khi F18-T060 và F43-T082 gộp; test_every_action_type_has_a_rule của F18 vẫn xanh
- [ ] T068 [US10] [GĐ2+] [Vai B] [~1h] Kiểm lãnh thổ theo gói vùng (#57 câu hỏi Q4): duyệt F43-T030 thêm vào domain/models.py Territory, use_territory(t) (bộ nạp gói vùng gọi một lần lúc khởi động) và in_territory(lat, lon) đọc lãnh thổ đang dùng của tiến trình, mặc định khung Việt Nam; domain/ không import locale/; validator của Location và Team, backend/src/cuunan/geo/coords.py và backend/src/cuunan/geo/locate.py đổi sang in_territory; in_vietnam giữ làm bí danh hết GĐ2; với gói VN (khung 8,0–23,5 độ vĩ, 102,0–110,5 độ kinh, F43 research.md R-15) kết quả và thông điệp có "hỏi lại người dân" giữ như hiện nay; viết trước kiểm thử hợp đồng; trả lời F43 câu hỏi Q4 trên PR #57 — backend/src/cuunan/domain/models.py — DoD: backend/tests/test_models.py::test_in_vietnam_is_an_alias_of_in_territory xanh (cùng kết quả với tọa độ 12.8896, 109.2570 và 1.3521, 103.8198); backend/tests/test_models.py::test_domain_does_not_import_locale xanh; backend/tests/test_models.py::TestLocation::test_outside_vietnam_rejected vẫn xanh
- [ ] T069 [US10] [GĐ2+] [Vai B] [~0.5h] CitizenMessage thêm language (thẻ ngôn ngữ, mặc định vi-VN); body_vi giữ làm bí danh khi language là vi-VN (F43-T054, #57 câu hỏi Q4); kiểm tra ngữ nghĩa của CitizenMessage ở T045 áp cho mọi ngôn ngữ; viết trước kiểm thử hợp đồng; trả lời F43 câu hỏi Q4 trên PR #57 — backend/src/cuunan/domain/models.py — DoD: backend/tests/test_models.py::test_citizen_message_records_its_language xanh (không ghi ngôn ngữ thì là vi-VN; tin chỉ có body_vi vẫn dựng được)
- [ ] T070 [US10] [GĐ2+] [Vai B] [~0.5h] Hợp đồng cho F42 (#52, trả lời của chủ F01): RawMessage.composed_at: datetime | None = None, chỉ để hiển thị và đối chiếu (không thay received_at, không dùng để sắp thứ tự hay tính hạn I4, I5, không vào at của nhật ký); Channel.RELAY = "relay" vào enum của miền, enum channel của infra/db/schema.sql và nhãn ở web/src/lib/vocab.ts trong cùng thay đổi (dùng ở GĐ4); duyệt F42-T015; viết trước kiểm thử hợp đồng — backend/src/cuunan/domain/models.py — DoD: backend/tests/test_models.py::test_raw_message_composed_at_is_display_only và backend/tests/test_models.py::test_channel_has_relay xanh; backend/tests/test_schema_sql.py::test_sql_enum_matches_domain xanh
**Điểm dừng**: User Story 10 chạy và kiểm thử được độc lập.

---

## Phase 13: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T046 [GĐ0] [Vai A] [~0.5h] Ghi khai báo dùng AI cho phần spec và mã GĐ0 của F01; ghi không thêm phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F01 ngày 10/12 và 11/12 — Cập nhật 22/12 (Claude, Minh chưa rà): dòng F01 ngày 10/12 (spec, PR #17; kiểm thử Vai E, PR #31) và 11/12 (PR #61) đã có ở mục 1 và 2; dòng 22/12 ghi F01 không thêm phụ thuộc — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2 và bảng 2.1
- [x] T047 [GĐ0] [Vai E] [~0.5h] Chạy kiểm chứng quickstart các bước 1 đến 4 ở chế độ OFFLINE — specs/001-domain-state-machine/quickstart.md — DoD: mọi lệnh cho kết quả như mong đợi; chỉ số phát lại S1 ghi vào mục Hiện trạng — Cập nhật 22/12 (Claude, Minh chưa rà): chạy lại bước 1 đến 4 trên `3ec4fb0` (nhánh tích hợp `05550e8` cộng commit chỉ sửa kiểm thử) với HTTP ra ngoài bị chặn: mọi lệnh cho kết quả như mong đợi, toàn bộ 3.795 đạt, 0 hỏng; chỉ số phát lại S1 đã ghi vào mục Hiện trạng — bằng chứng: specs/001-domain-state-machine/quickstart.md mục "Lần chạy kiểm chứng ngày 22/12/2026"
- [x] T048 [GĐ0] [Vai B] [~0.5h] Cập nhật mục Hiện trạng của spec và đánh dấu việc xong kèm bằng chứng trước giờ đóng băng — specs/001-domain-state-machine/spec.md — DoD: python tools/check_specs.py specs/001-domain-state-machine không có lỗi — Cập nhật 22/12 (Claude, Minh chưa rà): mục Hiện trạng đối chiếu lại AC-F01-01 đến AC-F01-28 bằng tên kiểm thử ở `3ec4fb0`, 26 Đạt, AC-F01-10 Một phần (T011, Vai D), AC-F01-28 Chưa (chờ F38 Q3); `check_specs` 0 lỗi. Cùng ngày, sau khi Vai A đồng ý kênh `ra_soat`: AC-F01-28 Đạt, bảng đối chiếu lại ở f8d598b. Cần đối chiếu lại nếu mã đổi trước giờ đóng băng 05/01 — bằng chứng: specs/001-domain-state-machine/spec.md mục Hiện trạng
- [x] T049 [GĐ1] [Vai A] [~0.5h] Ghi khai báo dùng AI cho phần GĐ1 của F01 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F01 giai đoạn GĐ1 — Cập nhật 22/12 (Claude, Minh chưa rà): thêm dòng F01 GĐ1 (PR #66 và đợt gộp #137, các việc T020 đến T053 có AI đồng tác giả) và dòng đối chiếu lại 22/12 — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự ưu tiên khi thiếu giờ (cắt từ dưới lên, việc bị cắt đổi nhãn sang [GĐ1] và chuyển khối): P1 thiếu đội
(US1: T006, T011) → vùng hoạt động (US2: T013, T018) → gán thẳng trạng thái (T005, T008) → ca khóa hồi quy (T004,
T025, T050).

- T011 · Vai D · ~0.5h · thông báo nổi P1_KHONG_DU_DOI (mã đã gộp ở PR #47; còn sửa vế kiểm của DoD)
- T013 · Vai E · ~0.5h · kiểm thử tọa độ ngoài vùng với vùng Đắk Lắk từ cấu hình
- T018 · Vai D · ~1h · bước định vị giải tiếp bằng tên xã khi ghim ngoài vùng
- T005 · Vai E · ~0.5h · kiểm thử tĩnh gán thẳng trạng thái
- T008 · Vai B · ~0.5h · sự vụ mới bắt đầu ở RECEIVED
- T004 · Vai E · ~0.5h · kiểm thử TRIAGED sang ASSIGNED
- T025 · Vai E · ~0.5h · kiểm thử đúng một cảnh báo P1 quá hạn
- T050 · Vai E · ~0.5h · kiểm thử nội dung bản ghi hạ P1 của người
- T046 · Vai A · ~0.5h · khai báo AI
- T047 · Vai E · ~0.5h · quickstart OFFLINE
- T048 · Vai B · ~0.5h · cập nhật Hiện trạng

Tải theo vai: Vai B 1h, Vai E 3h, Vai D 1,5h, Vai A 0,5h; tổng 6h cho 11 việc (đếm lại ngày 11/12 ở `1914888`).
Đã xong và gộp: T009, T010, T016, T017 (PR #46, merge `756a361`); T007, T014, T021, T023 (mã ở PR #46, kiểm thử viết
đỏ trước ở PR #31, merge `6d3957b`); T006 (commit `9f777dd`, PR #61, merge `f77f49d`). Hai việc tách hàm giữ sàn P1 vào lõi miền chuyển sang khối GĐ1 (tái cấu trúc,
không đổi hành vi). Ba lỗi an toàn
đã có trong mã đã gộp: sàn P1 (T021, T023), P1 thiếu đội (T007, T009, T010), vùng hoạt động (T014, T016, T017). Phần
không được cắt là T006, đã gộp ở PR #61. Vai B còn việc GĐ0 ở F02, F03, F18 (cùng người): trưởng nhóm cân tải,
cắt theo thứ tự ưu tiên ở trên.

### GĐ1 (13/12 → 07/01)

- T027 · Vai B · ~0.5h · chốt giá trị T theo quyết định Vai A
- T020 · Vai E · ~0.5h · kiểm thử keep_p1_floor của lõi miền (tái cấu trúc, chuyển từ GĐ0 ngày 11/12)
- T022 · Vai B · ~1h · tách _hold_p1 vào lõi miền thành keep_p1_floor (tái cấu trúc, chuyển từ GĐ0 ngày 11/12)
- T028 · Vai E · ~2h · bộ sinh và kiểm thử thuộc tính
- T029 · Vai E · ~1h · kiểm thử phủ chuyển và tái lập
- T030 · Vai E · ~1h · kiểm thử bộ kiểm phát hiện kiểm tra bị gỡ
- T031 · Vai B · ~2h · sửa vi phạm tìm ra, giữ thời gian chạy
- T032 · Vai E · ~1h · kiểm thử lối ra khỏi ESCALATED
- T033 · Vai E · ~1h · kiểm thử bảng tác nhân
- T034 · Vai E · ~0.5h · kiểm thử khóa gán lúc chạy
- T035 · Vai E · ~0.5h · kiểm thử ghi nhật ký nguyên tử
- T036 · Vai B · ~1h · chốt bộ chuyển khỏi ESCALATED (D3)
- T037 · Vai B · ~1.5h · thao tác của bộ điều phối
- T038 · Vai B · ~1h · ba endpoint
- T039 · Vai B · ~3h · bảng ALLOWED_ACTORS
- T040 · Vai B · ~2h · khóa gán state lúc chạy
- T041 · Vai B · ~0.5h · ghi nhật ký nguyên tử
- T042 · Vai B · ~0.5h · tài liệu kiến trúc theo bộ chuyển cuối
- T043 · Vai E · ~1h · kiểm thử kiểm kê 15 hợp đồng
- T044 · Vai B · ~2h · kiểm tra ngữ nghĩa cho bốn hợp đồng
- T045 · Vai B · ~1h · kiểm tra ngữ nghĩa cho hai hợp đồng
- T051 · Vai E · ~1h · kiểm thử tin dài và vị trí tự gửi (F05)
- T052 · Vai E · ~0.5h · kiểm thử DOI_CHE_DO và kênh ra_soat (F19, F38)
- T053 · Vai B · ~1h · giới hạn văn bản và ReportedLocation
- T054 · Vai B · ~0.5h · duyệt từ vựng của F19-T012, F38-T022
- T049 · Vai A · ~0.5h · khai báo AI GĐ1

Tải theo vai: Vai B 17,5h, Vai E 10h, Vai A 0,5h; tổng 28h cho 26 việc. Thứ tự: tuần 1 US5 (T028 → T031) và T020 →
T022, tuần 2 US6 phần lõi (T032 → T036, T039, T041), tuần 3 khóa gán và endpoint (T037, T038, T040, T042), tuần 4 US7
và T027; US8 (T051 → T054) theo lịch gộp của F05, F19, F38, trước khi các spec đó gộp mã.

### GĐ2+ (sau Chung kết)

- T055 · Vai E · ~1h · kiểm thử chi_huy_tinh và thu hồi lệnh giao (F33, F34)
- T056 · Vai E · ~1h · kiểm thử tác nhân và thời điểm gốc (F34)
- T057 · Vai B · ~1h · vị từ riêng cho tập vai I1
- T058 · Vai B · ~1.5h · duyệt F34-T062, hàm revoke_assignment()
- T059 · Vai B · ~3h · tầng dịch vụ nhận actor, at, nơi ghi
- T060 · Vai E · ~1.5h · kiểm thử từ vựng GĐ2+
- T061 · Vai B · ~1h · duyệt loại hành động mới, mỗi loại vào cùng PR với luật của nó
- T062 · Vai B · ~1.5h · duyệt từ vựng của F31, F33, F35, F36
- T063 · Vai B · ~0.5h · tài liệu kiến trúc cho GĐ2+
- T064 · Vai B · ~1h · một tập vai I1 cho hàm chuyển và POL-004 (F33, F18)
- T065 · Vai B · ~0.5h · mối nguy nguy_hiem_tinh_mang, chặn bật tổng đài tự động trên đường dây thật (F31)
- T066 · Vai B · ~1.5h · dữ liệu kèm đóng của hai hành động phát hành, release_id trên quyết định và yêu cầu, ba vai mới (F37); duyệt hai trường mới của nhật ký (F02-T053)
- T067 · Vai B · ~1.5h · KICH_HOAT_GOI_VUNG có dữ liệu kèm đóng, cùng POL-022; duyệt reason_code của PolicyVerdict (F18-T060)
- T068 · Vai B · ~1h · in_territory, giữ in_vietnam làm bí danh (F43)
- T069 · Vai B · ~0.5h · ngôn ngữ của CitizenMessage (F43)
- T070 · Vai B · ~0.5h · composed_at của RawMessage, kênh relay (F42)

Tải theo vai: Vai B 15h, Vai E 3,5h; tổng 18,5h cho 16 việc. Thứ tự theo lịch của spec đề nghị: viết kiểm thử trước khi spec
đó bắt đầu việc tương ứng (F33-T051, F34-T037 và T062, F36-T020, F31-T033, F35-T084, F37-T018, F43-T030, F43-T054,
F43-T082, F42-T015). T065 làm trước tiên trong khối này: nó chặn F31 bật tổng đài tự động trên đường dây thật.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F01-01 | `backend/tests/test_state_machine.py::test_triaged_to_assigned_rejected_without_ledger_entry`; `backend/tests/test_state_machine.py::test_illegal_transition_rejected` | T004 |
| AC-F01-02 | `backend/tests/test_models.py::TestTriageDecision::test_system_p1_requires_life_rule` | T012 |
| AC-F01-03 | `backend/tests/test_models.py::TestExtractedRequest::test_out_of_area_location_counts_as_missing`; `backend/tests/test_models.py::TestLocation::test_out_of_area_coordinates_are_not_usable`; `backend/tests/test_models.py::TestExtractedRequest::test_missing_location_and_contact_are_flagged`; `backend/tests/test_location_area.py::test_operator_pin_outside_the_area_is_refused` | T016, T017 |
| AC-F01-04 | `backend/tests/test_state_machine_property.py::test_random_walks_keep_invariants` | T028 |
| AC-F01-05 | `backend/tests/test_state_machine.py::test_i1_only_commander_assigns` | T003 |
| AC-F01-06 | `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback` | T003 |
| AC-F01-07 | `backend/tests/test_state_machine.py::test_i6_only_humans_reject` | T003 |
| AC-F01-08 | `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` | T003 |
| AC-F01-09 | `backend/tests/test_state_machine.py::test_no_direct_state_assignment_outside_state_machine` | T005 |
| AC-F01-10 | `backend/tests/test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation`; `backend/tests/test_center_flow.py::test_p1_without_team_stays_triaged_with_one_alert`; `backend/tests/test_p1_no_team.py::test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free`; `backend/tests/test_p1_no_team.py::test_system_never_escalates_on_its_own` | T006, T007, T009, T010, T011 |
| AC-F01-11 | `backend/tests/test_location_area.py::test_old_names_with_out_of_area_pin_asks_again`; `backend/tests/test_models.py::test_out_of_area_coordinates_flagged_with_ask_back`; `backend/tests/test_location_area.py::test_gps_inside_and_outside_the_area` | T013, T016 |
| AC-F01-12 | `backend/tests/test_center_flow.py::test_out_of_area_pin_becomes_need_info` | T014 |
| AC-F01-13 | `backend/tests/test_models.py::TestTriageDecision::test_human_p1_without_rule_needs_reason` | T012 |
| AC-F01-14 | `backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1`; `backend/tests/test_p1_floor.py::test_spec_scenarios_keep_p1_and_state_with_one_pol001_block`; `backend/tests/test_state_machine.py::test_hold_p1_unit` (GĐ0, hàm của tầng dịch vụ); `backend/tests/test_state_machine.py::test_keep_p1_floor_unit` (GĐ1, sau khi tách vào lõi miền) | T020, T021, T022, T023 |
| AC-F01-15 | `backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1`; `backend/tests/policy/test_pol_001_p1_downgrade.py::test_human_with_reason_may_downgrade`; `backend/tests/test_center_flow.py::test_priority_override_ledger_records_actor_levels_reason` | T019, T050 |
| AC-F01-16 | `backend/tests/test_center_flow.py::test_p1_overdue_alert_fires_once`; `backend/tests/test_p1_no_team.py::test_escalated_p1_still_raises_the_overdue_alert`; `backend/tests/test_state_machine.py::test_i4_p1_overdue`; `backend/tests/test_state_machine.py::test_i4_escalated_p1_is_still_without_a_team`; `backend/tests/test_state_machine.py::test_i4_a_p1_a_human_rejected_is_not_overdue` | T025 |
| AC-F01-17 | `backend/tests/test_state_machine.py::test_i5_stale_only_for_relative_reports`; `backend/tests/test_state_machine.py::test_i5_never_takes_a_p1_out_of_the_queue`; `backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`; `backend/tests/test_center_flow.py::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen` | T024 |
| AC-F01-18 | `backend/tests/test_state_machine_property.py::test_random_walks_cover_all_transitions` | T029 |
| AC-F01-19 | `backend/tests/test_state_machine_property.py::test_property_check_detects_removed_guard` | T030 |
| AC-F01-20 | `backend/tests/test_state_machine_property.py::test_random_walks_are_reproducible` | T029 |
| AC-F01-21 | `backend/tests/test_state_machine.py::test_escalated_has_human_exits` | T032 |
| AC-F01-22 | `backend/tests/test_state_machine.py::test_actor_matrix` | T033 |
| AC-F01-23 | `backend/tests/test_state_machine.py::test_direct_state_assignment_raises` | T034 |
| AC-F01-24 | `backend/tests/test_state_machine.py::test_failed_ledger_append_keeps_state` | T035 |
| AC-F01-25 | `backend/tests/test_models.py::test_contract_inventory`; `backend/tests/test_models.py::TestExtractedRequest::test_extra_fields_forbidden` | T043 |
| AC-F01-26 | `backend/tests/test_models.py::test_raw_message_keeps_long_text_and_reported_location` | T051, T053 |
| AC-F01-27 | `backend/tests/test_models.py::test_proposed_action_accepts_mode_change` | T052, T054 |
| AC-F01-28 | `backend/tests/test_models.py::test_channel_has_household_review`; `backend/tests/test_schema_sql.py::test_sql_enum_matches_domain` | T052, T054 |
| AC-F01-29 | `backend/tests/test_state_machine.py::test_provincial_commander_assigns_but_cannot_escalate`; `backend/tests/test_state_machine.py::test_i1_and_pol004_share_one_role_set` | T055, T057, T064 |
| AC-F01-30 | `backend/tests/test_state_machine.py::test_commander_revokes_assignment_with_reason`; `backend/tests/test_recall_and_silence.py::test_recall_puts_the_case_back_in_the_queue_and_frees_the_team` | T055, T058 |
| AC-F01-31 | `backend/tests/test_center_flow.py::test_service_calls_keep_original_actor_and_time` | T056, T059 |
| AC-F01-32 | `backend/tests/test_models.py::test_unspecified_life_threat_hazard_is_accepted`; `backend/tests/test_models.py::test_gd2_vocabulary`; `backend/tests/test_schema_sql.py::test_sql_enum_matches_domain` | T060, T065 |
| AC-F01-33 | `backend/tests/test_models.py::test_gd2_vocabulary` | T060, T061 |
| AC-F01-34 | `backend/tests/test_state_machine.py::test_partner_actor_cannot_transition`; `backend/tests/test_models.py::test_partner_payload_is_closed` | T060, T062 |
| AC-F01-35 | `backend/tests/test_models.py::test_drill_source_only_in_drill_mode` | T060, T062 |
| AC-F01-36 | `backend/tests/test_models.py::test_release_actions_have_closed_payload`; `backend/tests/test_models.py::test_release_id_is_optional_on_triage_and_extraction`; `backend/tests/test_state_machine.py::test_model_governance_roles_cannot_transition`; `backend/tests/test_models.py::test_log_entry_release_id_is_optional`; `backend/tests/test_models.py::test_log_entry_locale_pack_is_optional` | T061, T066 |
| AC-F01-37 | `backend/tests/test_models.py::test_region_pack_activation_is_an_action`; `backend/tests/test_models.py::test_policy_verdict_reason_code_is_optional`; `backend/tests/test_models.py::test_in_vietnam_is_an_alias_of_in_territory`; `backend/tests/test_models.py::test_citizen_message_records_its_language` | T067, T068, T069 |
| AC-F01-38 | `backend/tests/test_models.py::test_raw_message_composed_at_is_display_only`; `backend/tests/test_models.py::test_channel_has_relay`; `backend/tests/test_schema_sql.py::test_sql_enum_matches_domain` | T070 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: không có việc mở; T001, T002 đã xong.
- **User Story 1**: không phụ thuộc story khác của F01. T009 và T010 vào cùng một commit. Tên loại cảnh báo `P1_KHONG_DU_DOI` được đề nghị cho F03 trong góp ý duyệt PR #7 (F03 dùng lại bản sửa này cho kiểm thử đề xuất lại). T011 cần T010. F14 làm phần hiển thị đầy đủ.
- **User Story 2**: T017 và T018 cần T016 (T016, T017 xong ở PR #46). T018 (đóng 22/12 theo quyết định Vai A, không sửa `geo/locate.py`) từng chạm `geo/locate.py` (F08); Vai D đối chiếu với nhánh feat/goong-geo trước khi gộp để tránh xung đột. Nhánh đó sửa `service/center.py` khá nhiều (đang làm), nên T008, T010, T017, T023 rebase lên nhánh đó nếu nhánh gộp trước.
- **User Story 3**: T021, T023 xong (mã ở PR #46, kiểm thử ở PR #31). T022 (GĐ1) cần T020; hai việc này chỉ dời hàm, không đổi hành vi, nên T021 và `test_p1_floor.py` phải xanh trước và sau. Phối hợp F11 (chủ: Tiến): spec F11 tham chiếu T023, không sửa `_retriage` lần thứ hai.
- **User Story 4**: T025 độc lập; T027 chờ quyết định của Vai A.
- **User Story 5**: cần US1 xong (điều kiện `ESCALATED`) để bộ kiểm độc lập không báo nhầm; T031 cần T028, T029.
- **User Story 6**: T036 cần Vai A duyệt bộ chuyển cuối (D3); T037 cần T036; T038 cần T037; T039 nên sau T036 để bảng có đủ dòng; T040 độc lập; T041 độc lập.
- **User Story 7**: T044, T045 cần T043; hai hợp đồng `SitRep`, `CAPAlert` chờ F17.
- **User Story 8**: T053 cần T051 và nên xong trước F05-T029, F05-T037; T054 cần T052 và việc F19-T012, F38-T022 của spec đề nghị. Không phụ thuộc US5–US7.
- **User Story 9**: T057 cần T055 và F33-T019 (vai mới); T064 cần T057 và đi cùng F18-T059 (cùng một thay đổi ở POL-004); T058 cần T055, F34-T062 và nên sau T036, T039 để bảng chuyển và bảng tác nhân đã chốt; T059 cần T056 và phải xong trước F34-T037.
- **User Story 10**: T061 cần T060 và các việc viết luật F29-T068, F31-T053, F33-T052, F33-T099, F37-T094; T062 cần T060 và các việc F33-T019, F35-T084, F36-T020; T065 đi cùng F31-T033 và phải gộp trước khi F31 bật tổng đài tự động trên đường dây thật; T066 đi cùng F37-T017, F37-T018, F37-T020, F02-T053 và T061; T067 đi cùng F18-T060 và F43-T082 (giá trị hành động của F43-T081 gộp vào F43-T082); T068 đi cùng F43-T030; T069 đi cùng F43-T054 và sau T045; T070 đi cùng F42-T015; T062 cần T039 (bảng tác nhân dạng danh sách cho phép) để tác nhân partner bị từ chối ở mọi chuyển; T063 sau T058 và T062.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
Sáng 11/12, ba người cùng lúc (T007, T009, T010, T014, T016, T017, T021, T023 đã xong):
  Vai E: T006 (test_state_machine.py), T013 (test_models.py), T050 (test_center_flow.py), rồi T005, T004, T025
  Vai B: T008 → T048
  Vai D: T018 (geo/locate.py; đóng 22/12, không làm), OperatingArea đã có từ PR #46; T011 (mã đã gộp ở PR #47, còn bằng chứng hiển thị)
GĐ1: T032, T033, T034, T035 khác hàm kiểm thử, viết song song; T040 và T041 chạm hai tệp khác nhau.
GĐ1, US8: T051 và T052 cùng tệp nhưng khác hàm, viết song song.
GĐ2+: T055, T056, T060 ở ba tệp kiểm thử khác nhau, viết song song.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm khối "Trước 16:00 11/12" theo thứ tự ở mục Lịch, mỗi việc ≤ 4h, commit nhỏ; cắt theo thứ tự ưu tiên đã ghi nếu thiếu giờ.
2. Sau 12/12: làm khối GĐ1 theo kế hoạch bốn tuần (báo cáo mục 10.2), bắt đầu bằng kiểm thử thuộc tính vì nó soi lỗi cho các việc còn lại.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.
4. Yêu cầu của spec khác (US8 ở GĐ1, US9 và US10 ở GĐ2+): viết kiểm thử của F01 trước khi spec đề nghị bắt đầu việc làm mã tương ứng; duyệt trên PR của spec đó, không làm lại việc của họ.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Chạy `python tools/check_specs.py specs/001-domain-state-machine` trước khi mở pull request.
- Không sửa phần gợi ý địa chỉ trực tuyến: đang làm — nhánh feat/goong-geo.

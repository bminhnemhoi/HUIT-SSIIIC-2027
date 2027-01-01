---
description: "Danh sách việc của F15 — Thẻ nhiệm vụ cho đội cứu hộ"
---

# Tasks: F15 — Thẻ nhiệm vụ cho đội cứu hộ

**Đầu vào (Input)**: `specs/015-team-task-cards/` gồm spec.md, plan.md, research.md, data-model.md, contracts/

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.
Kiểm thử khóa hành vi đã có thì ghi rõ "xanh trên mã hiện tại".

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

## Định dạng dòng việc

Theo mẫu của dự án (`.specify/templates/overrides/tasks-template.md`): mã việc chữ T và ba chữ số, rồi
`[P?] [USn?] [GĐ0|GĐ1|GĐ2+] [Vai X] [~Nh] mô tả — đường dẫn — DoD: …`. Mỗi việc thuộc đúng một vai; người cụ thể do trưởng
nhóm (Vai A) phân sau.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: Không có việc chuẩn bị.

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: Không có việc nền tảng chung. Hợp đồng thẻ `TaskCard` là nền của User Story 3, 5, 6 và nằm ở User Story 1.

---

## Phase 3: User Story 1 — Đội nhận đủ thông tin cần thiết trên một thẻ [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: thẻ là đối tượng riêng, sinh đúng một lần sau khi chỉ huy duyệt và cổng chính sách cho phép, đủ trường hoặc
ghi "chưa có", cập nhật khi sự vụ đổi.

**Kiểm thử độc lập**: duyệt một phương án có hai đội, đọc danh sách thẻ của từng đội.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T001 [P] [US1] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử tạo thẻ: phương án đã duyệt sinh đúng một thẻ cho mỗi cặp sự vụ và đội, đủ trường ở bảng "Trường của thẻ" hoặc ghi "chưa có"; phương án chưa duyệt hoặc bị chặn không sinh thẻ và nhật ký có bản ghi chặn — backend/tests/test_task_cards.py — DoD: test_card_created_once_after_approval và test_no_card_when_blocked đỏ vì chưa có thẻ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: duyệt phương án không tạo thẻ nhiệm vụ (ở service/center.py) thì `tests/test_task_cards.py::test_card_created_once_after_approval` đỏ; bỏ ba lớp chặn duyệt (POL-004 lúc duyệt, dòng `plan.decide` của bảng quyền, POL-004 kiểm lại từng sự vụ lúc áp dụng): người trực duyệt được và thẻ được tạo (ở service/center.py) thì `tests/test_task_cards.py::test_no_card_when_blocked` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T002 [P] [US1] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F15-05: chạy lại bước áp dụng phương án (tiếp tục đồ thị hai lần, phát lại) vẫn chỉ có một thẻ — backend/tests/test_task_card_idempotency.py — DoD: test_rerun_keeps_one_card đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: bỏ cả bốn lớp chống lặp (ba lớp của nút áp dụng và lớp bỏ qua sự vụ đã có thẻ): chạy lại áp dụng tạo thẻ thứ hai (ở ledger/ledger.py, service/center.py) thì `tests/test_task_card_idempotency.py::test_rerun_keeps_one_card` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T003 [P] [US1] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F15-06: đổi vị trí hoặc thêm người dễ tổn thương sau khi có thẻ thì thẻ tăng phiên bản và liệt kê trường vừa đổi — backend/tests/test_task_card_updates.py — DoD: test_card_shows_changed_fields đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: cập nhật thẻ không ghi CARD:CAP_NHAT (ở service/center.py) thì `tests/test_task_card_updates.py::test_card_shows_changed_fields` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T004 [US1] [GĐ1] [Vai B] [~2.5h] Tạo hợp đồng `TaskCard` và hàm dựng thẻ từ sự vụ, phân công, vị trí, kết quả xếp mức; Plus Code sinh bằng `geo/pluscode.encode` khi có tọa độ; trường thiếu ghi "chưa có" — backend/src/cuunan/cards/builder.py — DoD: phần dựng thẻ của T001 xanh; kiểm thử hợp đồng có ca thiếu tọa độ — bằng chứng: backend/tests/test_task_cards.py::test_card_created_once_after_approval, backend/tests/test_task_cards.py::test_no_card_when_blocked; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T005 [US1] [GĐ1] [Vai B] [~1.5h] Sinh thẻ trong `apply_plan_decision` ngay sau khi GIAO_NHIEM_VU được phép, khóa chống lặp băm từ phương án, sự vụ và đội; ghi CARD:TAO; phát sự kiện card.upserted — backend/src/cuunan/service/center.py — DoD: T001, T002 xanh — bằng chứng: backend/tests/test_task_cards.py::test_card_created_once_after_approval, backend/tests/test_task_cards.py::test_no_card_when_blocked, backend/tests/test_task_card_idempotency.py::test_rerun_keeps_one_card; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T006 [US1] [GĐ1] [Vai B] [~1h] Cập nhật thẻ khi sự vụ đổi vị trí, số người, nhóm dễ tổn thương; thu hồi thẻ khi phân công lại, ghi CARD:THU_HOI — backend/src/cuunan/cards/builder.py — DoD: T003 xanh — bằng chứng: backend/tests/test_task_card_updates.py::test_card_shows_changed_fields; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T007 [US1] [GĐ1] [Vai B] [~1h] Thêm `GET /api/teams/{team_id}/cards` theo contracts/task-card-api.md — backend/src/cuunan/api/main.py — DoD: T001 phần API xanh; điểm vào có dòng trong bảng quyền của F26 — bằng chứng: backend/tests/test_task_cards.py::test_card_created_once_after_approval, backend/tests/test_task_cards.py::test_no_card_when_blocked; xanh trên CI của feat/khung-du-an ở 9a32c5b — Cập nhật 23/12 (Claude, Minh chưa rà): đính chính, tới 23/12 điểm vào này chưa có trong mã dù đã đánh dấu (hai kiểm thử trích ở trên không gọi API); nay đã làm — bằng chứng: `backend/tests/test_team_cards_api.py::test_team_lists_its_own_active_cards`, `backend/tests/test_team_cards_api.py::test_other_team_is_refused_and_recorded`, `backend/tests/test_team_cards_api.py::test_revoked_card_is_only_a_notice` (đỏ trước)
- [x] T008 [US1] [GĐ1] [Vai D] [~2h] Trang hiện trường hiện đủ trường của thẻ, ghi "chưa có tọa độ" khi thiếu, đánh dấu phần vừa đổi — web/src/components/console/field-view.tsx — DoD: chuỗi tiếng Việt có dấu; kiểm thử trình duyệt ở T034 xanh — bằng chứng: `web/e2e/field-card.spec.ts`

**Điểm dừng**: thẻ có thật, một lần, cập nhật được.

---

## Phase 4: User Story 2 — Bốn nút cập nhật trạng thái hiện trường [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa ba nút đã có; GĐ1 thêm "Đã tới" và thông báo lỗi tiếng Việt khi bấm sai lúc.

**Kiểm thử độc lập**: với một sự vụ đã giao, bấm lần lượt từng nút qua API.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T009 [P] [US2] [GĐ0] [Vai E] [~1h] Viết kiểm thử khóa ba nút: Nhận sang EN_ROUTE; Đã đưa ra an toàn sang RESOLVED và đội về sẵn sàng; Không tiếp cận được kèm ghi chú sang BLOCKED rồi TRIAGED, bỏ đội được giao, đội về sẵn sàng, ghi chú có trong lý do của bản ghi chuyển trạng thái — backend/tests/test_team_buttons.py — DoD: test_accept_resolve_block_paths xanh trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #78 (test_accept_resolve_block_paths, 3 nhánh, xanh trên 1914888) — bằng chứng: backend/tests/test_team_buttons.py::test_accept_resolve_block_paths (118568e); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T010 [P] [US2] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F15-07: "Đã tới" chỉ hợp lệ ở EN_ROUTE, ghi `arrived_at` một lần và bản ghi TEAM:DA_TOI, không đổi trạng thái — backend/tests/test_team_arrived.py — DoD: test_arrived_records_time_without_state_change đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: báo "đã tới" không ghi giờ tới vào sự vụ (ở service/center.py) thì `tests/test_team_arrived.py::test_arrived_records_time_without_state_change` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T011 [P] [US2] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F15-10: bấm nút sai lúc trả 409 với thông báo tiếng Việt và dữ liệu không đổi; chạm đúp chỉ ghi một lần — backend/tests/test_team_button_errors.py — DoD: test_wrong_state_message_vi và test_double_tap_once đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: báo tiến độ trước khi Nhận trả câu chung chung (ở service/center.py) thì `tests/test_team_arrived.py::test_wrong_state_message_vi` đỏ; bấm đúp cùng mã thao tác không được nhận ra (ở service/center.py) thì `tests/test_team_arrived.py::test_double_tap_once` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T012 [US2] [GĐ1] [Vai B] [~1.5h] Thêm giá trị `da_toi` cho thao tác đội và trường `arrived_at` của sự vụ; sửa kiểm thử hợp đồng trong cùng thay đổi (nguyên tắc II) — backend/src/cuunan/service/center.py — DoD: T010 xanh; bảng chuyển của F01 không đổi — bằng chứng: backend/tests/test_team_arrived.py::test_arrived_records_time_without_state_change; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T013 [US2] [GĐ1] [Vai B] [~1h] Đổi lỗi chuyển trạng thái của thao tác đội thành thông báo tiếng Việt ngắn, nêu việc cần làm; bỏ qua lần bấm trùng trong cửa sổ ngắn — backend/src/cuunan/api/main.py — DoD: T011 xanh — bằng chứng: backend/tests/test_team_arrived.py::test_double_tap_once, backend/tests/test_team_arrived.py::test_wrong_state_message_vi; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T014 [US2] [GĐ1] [Vai D] [~1h] Thêm nút "Đã tới" trên trang hiện trường; bàn trực thấy giờ tới — web/src/components/console/field-view.tsx — DoD: kiểm thử trình duyệt ở T034 xanh — Cập nhật 23/12 (Claude, Minh chưa rà): nút và giờ tới đã có; T034 còn mở vì chưa kiểm nút "Xem số", danh sách hộ và nhãn "mô phỏng" — bằng chứng: `web/e2e/field-card.spec.ts`

---

## Phase 5: User Story 3 — Chỉ đội được giao mới thấy liên lạc của người dân [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa việc không ai ngoài bàn trực thấy số; GĐ1 đội được giao xem được số, mỗi lần xem có bản ghi, đội
khác và đội cũ không xem được.

**Kiểm thử độc lập**: giao sự vụ cho đội A, gọi API bằng đội trưởng đội B.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T015 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử khóa: danh sách, chi tiết sự vụ và danh sách nhiệm vụ của mọi đội không chứa số điện thoại hay địa chỉ thô, với mọi vai — backend/tests/test_contact_visibility.py — DoD: test_other_team_never_sees_contact xanh trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #78 (test_other_team_never_sees_contact, mọi vai; GĐ0 chưa có điểm nhiệm vụ riêng nên kiểm /api/teams và /api/dispatch/plans) — bằng chứng: backend/tests/test_contact_visibility.py::test_other_team_never_sees_contact (118568e); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T016 [P] [US3] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử xem số của đội được giao: đội trưởng đúng đội ở ASSIGNED hoặc EN_ROUTE xem được, có bản ghi CONTACT:XEM chỉ mang `contact_ref`; đội khác và đội cũ sau phân công lại bị từ chối (AC-F15-03, AC-F15-12) — backend/tests/test_contact_assigned_team.py — DoD: test_assigned_team_sees_contact và test_old_team_loses_contact đỏ — Cập nhật 23/12 (Claude, Minh chưa rà): kiểm thử đỏ trước khi có điểm vào; nhật ký mang `card_id`, `report_id` thay cho `contact_ref` (F02) — bằng chứng: `backend/tests/test_contact_assigned_team.py::test_assigned_team_sees_contact`, `backend/tests/test_contact_assigned_team.py::test_old_team_loses_contact`, `backend/tests/test_contact_assigned_team.py::test_other_team_cannot_see_contact`
- [x] T017 [P] [US3] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F15-11: đội trưởng đội B bấm Nhận cho việc của đội A bị 403 và nhật ký có AUTH:TU_CHOI — backend/tests/test_team_scope_buttons.py — DoD: test_other_team_leader_cannot_accept đỏ — Cập nhật 23/12 (Claude, Minh chưa rà): không đỏ trước, vì phạm vi đội đã có từ F26 T010; bỏ bước kiểm phạm vi trong `check_role` thì đỏ — bằng chứng: `backend/tests/test_team_scope_buttons.py::test_other_team_leader_cannot_accept`

### Cài đặt

- [x] T018 [US3] [GĐ1] [Vai B] [~2h] Thêm `GET /api/cards/{card_id}/contact` đọc kho liên lạc theo `contact_ref`, chỉ cho đội trưởng của đội đang được giao ở ASSIGNED hoặc EN_ROUTE, ghi CONTACT:XEM — backend/src/cuunan/api/main.py — DoD: T016 xanh — Cập nhật 23/12 (Claude, Minh chưa rà): điểm vào ở `backend/src/cuunan/api/routes_cards.py`, luật ở `CommandCenter.card_contact` — bằng chứng: `backend/tests/test_contact_assigned_team.py::test_assigned_team_sees_contact`, `backend/tests/test_contact_assigned_team.py::test_demo_identity_is_not_enough_for_a_team`, `backend/tests/test_contact_assigned_team.py::test_number_of_the_person_in_danger_comes_first`
- [x] T019 [US3] [GĐ1] [Vai B] [~1h] Thao tác đội dùng phạm vi đội của bảng quyền F26 thay `_TEAM_UPDATE_ROLES` — backend/src/cuunan/service/center.py — DoD: T017 xanh; cần F26-T003 và F26-T010 — Cập nhật 23/12 (Claude, Minh chưa rà): `_TEAM_UPDATE_ROLES` không còn trong mã, `team_update` xét dòng `team.update` và đội của tài khoản; danh sách hộ trên thẻ từng tin `team_id` người gọi gửi, đã sửa (đỏ trước) — bằng chứng: `backend/tests/test_team_scope_buttons.py::test_other_team_leader_cannot_accept`, `backend/tests/test_team_scope_buttons.py::test_other_team_leader_cannot_list_households_of_a_card`
- [x] T020 [US3] [GĐ1] [Vai D] [~1h] Thẻ có nút "Xem số" khi được phép; khi chưa có đăng nhập thì hiện "Gọi qua bàn trực" — web/src/components/console/field-view.tsx — DoD: kiểm thử trình duyệt ở T034 xanh — bằng chứng: `web/e2e/field-card.spec.ts`

---

## Phase 6: User Story 4 — Người dân không bị hứa giờ khi đội chưa lên đường [GĐ0] (Ưu tiên story: Trung bình)

**Mục tiêu**: tin lúc giao đội không nêu giờ đến; tin "đội đang trên đường" chỉ gửi sau khi đội bấm Nhận. Phần sửa mẫu và
luật do F18 làm ở GĐ0 (F18-T021, F18-T023); F15 khóa thời điểm gửi.

**Kiểm thử độc lập**: duyệt giao đội, đọc hộp thư đi; bấm Nhận, đọc lại.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T021 [P] [US4] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F15-15: sau khi đội bấm Nhận, hộp thư đi có đúng một tin DOI_DANG_DEN kết thúc bằng dòng tin tự động; trước khi bấm Nhận không có tin này — backend/tests/test_team_citizen_messages.py — DoD: test_on_the_way_only_after_accept xanh trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #78 (test_on_the_way_only_after_accept xanh trên 1914888) — bằng chứng: backend/tests/test_team_citizen_messages.py::test_on_the_way_only_after_accept (118568e); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T022 [US4] [GĐ0] [Vai E] [~0.5h] Sau khi F18-T023 gộp, chạy lại T021 và kiểm thử của F18-T021, ghi bằng chứng AC-F15-14 vào mục Hiện trạng — specs/015-team-task-cards/spec.md — DoD: dòng AC-F15-14 trỏ tới kiểm thử xanh của F18 — Cập nhật 23/12 (Claude, Minh chưa rà): dòng AC-F15-14 trỏ tới ba kiểm thử đang xanh — bằng chứng: `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_eta_before_en_route_blocked`; `backend/tests/test_team_citizen_messages.py::test_on_the_way_only_after_accept`

---

## Phase 7: User Story 5 — Thẻ gửi qua kênh nhắn tin thật [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: thẻ và bốn nút đi qua một cổng kênh của đội, có bản mô phỏng ghi "mô phỏng" (luật A5) và bộ chuyển đổi cho
kênh nhắn tin thật.

**Kiểm thử độc lập**: dùng bản mô phỏng kênh; không cần tài khoản nhắn tin thật.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T023 [P] [US5] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử kênh đội: bản mô phỏng nhận thẻ và câu trả lời bấm nút đi qua đúng luật của thao tác đội (AC-F15-16); kênh hỏng thì thẻ vẫn xem được ở trang hiện trường và bàn trực có cờ "đội chưa nhận qua kênh nhắn tin" (AC-F15-17) — backend/tests/test_team_channel.py — DoD: test_channel_replies_use_same_rules và test_channel_down_flags_console đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): 15 kiểm thử; cố ý làm hỏng từng luật thì kiểm thử tương ứng đỏ — bằng chứng: `backend/tests/test_team_channel.py::test_channel_replies_use_same_rules`; `backend/tests/test_team_channel.py::test_channel_down_flags_console`

### Cài đặt

- [x] T024 [US5] [GĐ1] [Vai B] [~2.5h] Tạo cổng `TeamChannel` và bản mô phỏng ghi "mô phỏng" trên giao diện — backend/src/cuunan/cards/channel.py — DoD: T023 xanh với bản mô phỏng — Cập nhật 24/12 (Claude, Minh chưa rà): máy chủ trả cờ `channel_simulated`; nhãn trên màn hình là T026 (Vai D) — bằng chứng: `backend/tests/test_team_channel.py::test_card_reaches_the_team_after_approval`
- [x] T025 [US5] [GĐ1] [Vai B] [~2h] Bộ chuyển đổi kênh nhắn tin thật dùng bộ kết nối của F05, mặc định tắt, chỉ ONLINE — backend/src/cuunan/cards/channel_adapter.py — DoD: T023 xanh với máy chủ giả của kênh; không gọi ra ngoài ở OFFLINE — Cập nhật 24/12 (Claude, Minh chưa rà): bot Telegram riêng của đội, tắt mặc định, chỉ gọi ra ngoài ở ONLINE; hai luật của T023 (nút cùng luật, kênh hỏng thì có cờ) chạy lại trên máy chủ Bot API giả; bỏ từng luật thì kiểm thử đỏ (6 lần thử); chưa thử với Telegram thật — bằng chứng: `backend/tests/test_team_channel_adapter.py::test_channel_replies_use_same_rules`, `::test_nothing_leaves_the_machine_unless_online`
- [x] T026 [US5] [GĐ1] [Vai D] [~1h] Bàn trực hiện cờ "đội chưa nhận qua kênh nhắn tin" và nhãn "mô phỏng" — web/src/components/console/field-view.tsx — DoD: kiểm thử trình duyệt ở T034 xanh — bằng chứng: `web/e2e/field-card.spec.ts`

---

## Phase 8: User Story 6 — Đội đánh dấu "đã kiểm tra" từng nhà [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: đội được giao đánh dấu từng hộ trong phạm vi nhiệm vụ; dấu ghi vào sổ trạng thái hộ của F38 với nguồn
`doi_danh_dau`.

**Kiểm thử độc lập**: sự vụ kiểm tra của F38 gắn hai hộ; đội đánh dấu một hộ.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T027 [P] [US6] [GĐ1] [Vai C] [~1.5h] Viết kiểm thử AC-F15-18 và AC-F15-19: đội được giao đánh dấu một hộ trong phạm vi thì sổ hộ có trạng thái `da_kiem_tra`, nguồn `doi_danh_dau`, mã người, giờ, sự vụ; hàng rà soát của F38 không còn hộ đó; đội khác bị 403 và có AUTH:TU_CHOI — backend/tests/test_card_household_check.py — DoD: test_team_marks_household_checked và test_other_team_cannot_mark đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_card_household_check.py::test_team_marks_household_checked, backend/tests/test_card_household_check.py::test_other_team_cannot_mark

### Cài đặt

- [x] T028 [US6] [GĐ1] [Vai C] [~2h] Thêm `POST /api/cards/{card_id}/households/{household_id}/checked`, gọi dịch vụ sổ hộ của F38 với nguồn `doi_danh_dau`; thẻ liệt kê hộ trong phạm vi nhiệm vụ theo liên kết hộ của F38 — backend/src/cuunan/cards/households.py — DoD: T027 xanh; nhật ký chỉ có mã hộ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_card_household_check.py::test_team_marks_household_checked (điểm ở `backend/src/cuunan/api/routes_households.py` gọi `CommandCenter.mark_household_from_card`; mã thẻ không nhập dịch vụ sổ hộ)
- [x] T029 [US6] [GĐ1] [Vai D] [~1.5h] Thẻ hiện danh sách hộ và nút "Đã kiểm tra" từng hộ — web/src/components/console/field-view.tsx — DoD: kiểm thử trình duyệt ở T034 xanh — bằng chứng: `web/e2e/field-card.spec.ts`

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T030 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI cho spec, plan và tasks của F15 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F15 ghi phần trợ lý AI soạn và vai đã rà soát — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F15; plan và tasks nêu ở dòng spec nháp — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T031 [GĐ0] [Vai E] [~0.5h] Chạy phần GĐ0 của quickstart ở chế độ OFFLINE — specs/015-team-task-cards/quickstart.md — DoD: bước 1 và 2 đạt. Cập nhật 11/12 (Hiếu Nguyễn): bước 1 đạt trên nhánh #78 (54 passed, 2 xfailed); bước 2 là thao tác tay trên giao diện khi rút mạng, chưa chạy. Cập nhật 30/12 (Claude, Hiếu chưa rà): bước 1 đạt lại (104 ca); luồng bước 2 đạt trên trình duyệt với máy chủ thật ở OFFLINE, mọi yêu cầu ra ngoài bị chặn (`web/e2e/field-card.spec.ts`); còn chờ một người làm lại khi rút mạng thật, nên chưa đánh dấu — Cập nhật 31/12: Hiếu xác nhận đã làm trên laptop demo (docs/HUIT-SSIIC-2026/xac-nhan-laptop-demo-31-12.md), chưa kèm số đo hay biên bản mà DoD đòi, nên để mở chờ bổ sung
- [x] T032 [GĐ1] [Vai E] [~1h] Chạy phần GĐ1 của quickstart sau User Story 1, 3 và 6 — specs/015-team-task-cards/quickstart.md — DoD: bước 3 đến 7 đạt — Cập nhật 30/12 (Claude, Hiếu chưa rà): đạt sau khi sửa một lỗi quyền của đội hỗ trợ và hai lỗi ở trang đội — bằng chứng: `docs/HUIT-SSIIC-2026/claude-2-ket-qua.md`, `backend/tests/test_team_scope_support.py`, `web/e2e/field-card.spec.ts`
- [x] T033 [GĐ1] [Vai A] [~0.5h] Ghi các điểm vào mới của F15 vào bảng quyền của F26 — backend/src/cuunan/auth/permissions.py — DoD: kiểm thử duyệt mọi điểm vào của F26 xanh — Cập nhật 23/12 (Claude, Minh chưa rà): `card.read`, `card.contact` và `household.mark_checked` có trong `PERMISSIONS` — bằng chứng: `backend/tests/test_rbac_routes.py::test_every_route_is_public_or_guarded`
- [x] T034 [GĐ1] [Vai D] [~2h] Viết kiểm thử trình duyệt trang hiện trường: đủ trường của thẻ, nút "Đã tới", nút "Xem số", danh sách hộ, nhãn "mô phỏng" — web/e2e/field-card.spec.ts — DoD: chạy với máy chủ thật ở OFFLINE; chặn mọi yêu cầu ra ngoài như smoke.spec.ts — bằng chứng: `web/e2e/field-card.spec.ts`
- [x] T035 [GĐ2+] [Vai E] [~0.5h] Viết kiểm thử: khi `run_mode == drill` thẻ lắp ra có dòng đầu "DIỄN TẬP: không phải tình hình thật", cả bản cho kênh nhắn tin; khi vận hành thật không có dòng này — backend/tests/test_task_cards.py — DoD: test_drill_banner_only_in_drill_room đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đỏ trước khi có mã, xanh sau; repo chưa có `run_mode` nên kiểm theo `rehearsal_mode` (dữ liệu tổng hợp và CAP không `Actual`) — bằng chứng: backend/tests/test_task_cards.py
- [x] T036 [GĐ2+] [Vai B] [~0.5h] Thêm dòng "DIỄN TẬP" ở bước lắp thẻ chung theo FR-014, đọc `run_mode` của F35 — backend/src/cuunan/cards/builder.py — DoD: T035 xanh; báo chủ F35 bỏ phần thẻ ở F35-T031 — Cập nhật 24/12 (Claude, Minh chưa rà): thẻ mang cờ `drill`, tin gửi đội trưởng qua kênh có dòng đầu; trang hiện trường đọc cờ này là việc của `web/`; đã ghi lời báo chủ F35 ở dòng F35-T031 — bằng chứng: backend/tests/test_task_cards.py, backend/tests/test_team_channel_adapter.py
- [x] T037 [US1] [GĐ1] [Vai B] [~1h] Thẻ và tin gửi đội nói rõ tọa độ là tâm xã hay điểm của thôn, kèm tên thôn tin nêu — backend/src/cuunan/cards/builder.py, backend/src/cuunan/cards/channel.py — DoD: AC-F15-20 — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: backend/tests/test_place_note.py

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T009 · Vai E · ~1h · khóa ba nút đã có
- T015 · Vai E · ~0.5h · khóa việc không ai thấy số
- T021 · Vai E · ~0.5h · khóa tin "đội đang trên đường"
- T022 · Vai E · ~0.5h · bằng chứng AC-F15-14 sau luật POL-009 của F18
- T030 · Vai A · ~0.5h · khai báo AI
- T031 · Vai E · ~0.5h · quickstart OFFLINE phần GĐ0

### GĐ1 (13/12 → 07/01)

- T001 · Vai B · ~1.5h · kiểm thử tạo thẻ
- T002 · Vai B · ~1h · kiểm thử chống lặp
- T003 · Vai C · ~1h · kiểm thử cập nhật thẻ
- T004 · Vai B · ~2.5h · hợp đồng và hàm dựng thẻ
- T005 · Vai B · ~1.5h · sinh thẻ khi duyệt
- T006 · Vai B · ~1h · cập nhật và thu hồi thẻ
- T007 · Vai B · ~1h · API danh sách thẻ
- T008 · Vai D · ~2h · trang hiện trường hiện thẻ
- T010 · Vai B · ~1h · kiểm thử "Đã tới"
- T011 · Vai B · ~1h · kiểm thử bấm sai lúc
- T012 · Vai B · ~1.5h · thao tác "Đã tới"
- T013 · Vai B · ~1h · thông báo tiếng Việt, chạm đúp
- T014 · Vai D · ~1h · nút "Đã tới"
- T016 · Vai B · ~1.5h · kiểm thử xem số
- T017 · Vai B · ~1h · kiểm thử phạm vi đội
- T018 · Vai B · ~2h · API xem số
- T019 · Vai B · ~1h · phạm vi đội qua bảng quyền
- T020 · Vai D · ~1h · nút "Xem số"
- T023 · Vai B · ~1.5h · kiểm thử kênh đội
- T024 · Vai B · ~2.5h · cổng kênh và bản mô phỏng
- T025 · Vai B · ~2h · bộ chuyển đổi kênh thật
- T026 · Vai D · ~1h · cờ trên bàn trực
- T027 · Vai C · ~1.5h · kiểm thử đánh dấu hộ
- T028 · Vai C · ~2h · đánh dấu hộ qua sổ hộ F38
- T029 · Vai D · ~1.5h · danh sách hộ trên thẻ
- T032 · Vai E · ~1h · quickstart phần GĐ1
- T033 · Vai A · ~0.5h · bảng quyền F26
- T034 · Vai D · ~2h · kiểm thử trình duyệt trang hiện trường

### GĐ2+ (sau Chung kết)

- T035 · Vai E · ~0.5h · kiểm thử dòng DIỄN TẬP trên thẻ
- T036 · Vai B · ~0.5h · dòng DIỄN TẬP ở bước lắp thẻ
- T037 · Vai B · ~1h · thẻ nói rõ điểm là tâm xã hay thôn

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F15-01 | `backend/tests/test_task_cards.py::test_card_created_once_after_approval` | T001, T004, T005 |
| AC-F15-02 | `backend/tests/test_team_buttons.py::test_accept_resolve_block_paths`; `backend/tests/test_center_flow.py::test_full_rescue_flow` | T009 |
| AC-F15-03 | `backend/tests/test_contact_visibility.py::test_other_team_never_sees_contact`; `backend/tests/test_contact_assigned_team.py::test_assigned_team_sees_contact` | T015, T016 |
| AC-F15-04 | `backend/tests/test_task_cards.py::test_no_card_when_blocked`; `backend/tests/test_center_flow.py::test_full_rescue_flow` | T001 |
| AC-F15-05 | `backend/tests/test_task_card_idempotency.py::test_rerun_keeps_one_card` | T002, T005 |
| AC-F15-06 | `backend/tests/test_task_card_updates.py::test_card_shows_changed_fields` | T003, T006 |
| AC-F15-07 | `backend/tests/test_team_arrived.py::test_arrived_records_time_without_state_change` | T010, T012 |
| AC-F15-08 | `backend/tests/test_center_flow.py::test_full_rescue_flow`; `backend/tests/test_team_buttons.py::test_accept_resolve_block_paths` | T009 |
| AC-F15-09 | `backend/tests/test_team_buttons.py::test_accept_resolve_block_paths` | T009 |
| AC-F15-10 | `backend/tests/test_team_arrived.py::test_wrong_state_message_vi` | T011, T013 |
| AC-F15-11 | `backend/tests/test_team_scope_buttons.py::test_other_team_leader_cannot_accept` | T017, T019 |
| AC-F15-12 | `backend/tests/test_contact_assigned_team.py::test_old_team_loses_contact` | T016, T018 |
| AC-F15-13 | `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` | T015 |
| AC-F15-14 | `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_eta_before_en_route_blocked` (F18-T021) | T022 |
| AC-F15-15 | `backend/tests/test_team_citizen_messages.py::test_on_the_way_only_after_accept` | T021 |
| AC-F15-16 | `backend/tests/test_team_channel.py::test_channel_replies_use_same_rules`; `backend/tests/test_team_channel_adapter.py::test_channel_replies_use_same_rules` (máy chủ Bot API giả) | T023, T024, T025 |
| AC-F15-17 | `backend/tests/test_team_channel.py::test_channel_down_flags_console` | T023, T024, T026 |
| AC-F15-18 | `backend/tests/test_card_household_check.py::test_team_marks_household_checked` | T027, T028 |
| AC-F15-19 | `backend/tests/test_card_household_check.py::test_other_team_cannot_mark` | T027, T028 |
| AC-F15-20 | `backend/tests/test_place_note.py::test_the_team_reads_what_the_point_is_and_which_hamlet_was_named` | T037 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: không có việc.
- **User Story 1**: T004 trước T005, T006; T007 sau T005.
- **User Story 2**: T009 không phụ thuộc. T012 thêm trường vào hợp đồng sự vụ, không thêm trạng thái (làm rõ 1), nên F01
  không đổi.
- **User Story 3**: T016 đến T020 cần đăng nhập và phạm vi đội của F26 (F26-T003, F26-T010, F26-T020); T018 cần User
  Story 1.
- **User Story 4**: phần sửa mẫu `DA_GIAO_DOI` và luật POL-009 do F18 làm (F18-T021, F18-T023); F16 giữ nội dung mẫu.
- **User Story 5**: cần User Story 1; T025 cần bộ kết nối kênh nhắn tin của F05.
- **User Story 6**: cần User Story 1 và dịch vụ sổ hộ của F38 (PR #25).
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T009, T015, T021 khác tệp, chạy cùng lúc được.
GĐ1: T001, T002, T003 cùng lúc; T010, T011 cùng lúc; T016, T017 cùng lúc.
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: chỉ khối GĐ0 (kiểm thử khóa, không đổi mã chạy demo).
2. Sau 12/12: User Story 1 trước (thẻ là nền), rồi User Story 2 phần GĐ1, User Story 3 khi F26 có đăng nhập, User Story 6
   khi sổ hộ của F38 có, User Story 5 cuối cùng.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Việc GĐ0 trễ hạn đóng băng thì đổi nhãn sang [GĐ1] và chuyển khối lịch, không để treo.
- Chạy `python tools/check_specs.py --strict specs/015-team-task-cards` trước khi đẩy.

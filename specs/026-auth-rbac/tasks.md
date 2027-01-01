---
description: "Danh sách việc của F26 — Xác thực và phân quyền theo vai trò"
---

# Tasks: F26 — Xác thực và phân quyền theo vai trò

**Đầu vào (Input)**: `specs/026-auth-rbac/` gồm spec.md, plan.md, research.md, data-model.md, contracts/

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

**Mục đích**: Không có việc nền tảng chung. Bảng quyền `PERMISSIONS` là nền của User Story 3 đến 5 và nằm ở User Story 1
(T003).

---

## Phase 3: User Story 1 — Chỉ đúng vai trò mới làm được việc có hậu quả [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa các ô đã đúng của ma trận; GĐ1 đưa cả ma trận vào một bảng quyền ở máy chủ, mọi ô có kiểm thử.

**Kiểm thử độc lập**: gọi thẳng API bằng từng vai, không qua giao diện.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T001 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử khóa các ô đang đúng của ma trận: duyệt hoặc từ chối phương án điều động với đủ bốn vai, cập nhật đội với `truc_xa` và `quan_tri` — backend/tests/test_rbac_matrix_gd0.py — DoD: test_enforced_cells_gd0 xanh trên mã hiện tại; ô hạ P1 và bác bỏ do F18-T012 kiểm — bằng chứng: backend/tests/test_rbac_matrix_gd0.py::test_enforced_cells_gd0 và ::test_team_update_cells_gd0 xanh (PR #64, e2b36ee)
- [x] T002 [P] [US1] [GĐ1] [Vai E] [~2h] Viết kiểm thử mọi ô của ma trận quyền trong spec: hàm `is_allowed` đúng từng ô; mỗi dòng gọi một điểm vào đại diện; ô từ chối trả 403 với thông báo tiếng Việt nêu vai cần có và có một bản ghi AUTH:TU_CHOI — backend/tests/test_rbac_matrix.py — DoD: test_every_cell và test_denial_message_names_roles đỏ vì chưa có bảng quyền — bằng chứng: backend/tests/test_rbac_matrix.py::test_every_cell (PR #92, 80ac7ed): ba thao tác đã có xanh, 16 thao tác chưa có là xfail strict chờ T003

### Cài đặt

- [x] T003 [US1] [GĐ1] [Vai B] [~2.5h] Tạo bảng quyền `PERMISSIONS` (thao tác sang tập vai và phạm vi), hàm `is_allowed` và phụ thuộc `require(op)` ghi AUTH:TU_CHOI rồi trả 403 tiếng Việt — backend/src/cuunan/auth/permissions.py — DoD: phần hàm của T002 xanh — bằng chứng: backend/src/cuunan/auth/permissions.py và backend/src/cuunan/api/deps.py::require (PR #138, 18688ec và sửa rà mã): đủ 19 thao tác, test_every_cell xanh hết (không còn xfail), test_require_rejects_an_unknown_operation_at_import_time và test_guarded_write_routes_need_identity_and_name_the_op_on_refusal xanh; ruff, pyright src, pytest toàn bộ xanh
- [x] T004 [US1] [GĐ1] [Vai B] [~2h] Gắn `require(op)` vào mọi thao tác ghi, bỏ `_TEAM_UPDATE_ROLES` trùng lặp, giữ POL-001, POL-004, POL-005 chạy sau lớp vai — backend/src/cuunan/api/main.py — DoD: T002 xanh hết; test_actions_need_identity_and_role vẫn xanh — bằng chứng: backend/src/cuunan/api/main.py (PR #138): 7 điểm ghi có require(op), test_every_write_route_is_guarded_by_require xanh (đỏ khi gỡ require khỏi /location, thử tay); test_actions_need_identity_and_role và các ca POL-001, POL-004, POL-005 vẫn xanh. Lệch có chủ ý: hạ P1, bác bỏ, duyệt điều động, cập nhật đội, gọi lại, ghim vị trí dùng enforce="service" để luật chính sách vẫn chạy trước (tiêu chí 08 của spec F13, tiêu chí 07 của spec F18) và sự vụ không có vẫn 404; check_role của dịch vụ là nơi từ chối. Không còn _TEAM_UPDATE_ROLES trong mã

**Điểm dừng**: GĐ0 có kiểm thử khóa; GĐ1 có một bảng quyền duy nhất.

---

## Phase 4: User Story 2 — Mọi thao tác ghi mang mã người, không phải `system` [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: chứng minh bằng kiểm thử rằng nhật ký phân biệt đúng người, hệ thống và mô hình.

**Kiểm thử độc lập**: chạy S1, làm mỗi thao tác của người một lần, rồi quét nhật ký.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T005 [P] [US2] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử quét nhật ký: phát S1, rồi làm mỗi thao tác của người một lần (duyệt sự vụ, đổi mức, gọi lại, ghim vị trí, đề xuất, duyệt phương án, cập nhật đội); bản ghi của thao tác người có `actor_kind` human và mã người; bước tự động mang system hoặc model — backend/tests/test_ledger_actors.py — DoD: test_human_actions_never_logged_as_system, test_automatic_steps_not_human, test_s1_scan_no_human_action_as_system xanh trên mã hiện tại, hoặc liệt kê bản ghi sai thành việc mới — bằng chứng: backend/tests/test_ledger_actors.py: ba kiểm thử tên trong DoD xanh trên mã hiện tại (PR #64, e2b36ee)

**Điểm dừng**: User Story 1 phần GĐ0 và User Story 2 là đủ phần F26 cho buổi demo 12/12.

---

## Phase 5: User Story 3 — Dữ liệu sự vụ và báo cáo chỉ dành cho người có danh tính [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: mọi điểm vào hoặc nằm trong danh sách công khai, hoặc đòi danh tính và vai; đội trưởng chỉ thấy việc của đội.

**Kiểm thử độc lập**: duyệt danh sách điểm vào của ứng dụng; gọi các điểm đọc không kèm danh tính.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [P] [US3] [GĐ1] [Vai B] [~1h] Viết kiểm thử duyệt mọi điểm vào của ứng dụng: điểm nào không nằm trong `PUBLIC_ROUTES` thì phải có phụ thuộc `require` — backend/tests/test_rbac_routes.py — DoD: test_every_route_is_public_or_guarded đỏ, liệt kê các điểm đọc chưa gắn — bằng chứng: backend/tests/test_rbac_routes.py::test_every_route_is_public_or_guarded (PR #92, 80ac7ed): xfail strict, liệt kê 22 trên 28 điểm vào chưa gắn require(op), chờ T003 và T009 — Cập nhật 19/12 (Claude, Minh chưa rà): bộ duyệt trước đây không thấy điểm vào của router con (FastAPI 0.166 giữ chúng dạng `_IncludedRouter` trong `app.routes`); từ 68ed288 duyệt qua `fastapi.routing.iter_route_contexts`. Gỡ `require` khỏi `POST /api/blind-assessment/mode` thì ca đỏ — bằng chứng: backend/tests/test_rbac_routes.py::test_every_write_route_is_guarded_by_require
- [x] T007 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử điểm vào công khai: gửi tin, tra cứu theo mã phiếu, tình trạng máy chủ dùng được không cần danh tính; tra cứu theo mã phiếu không trả số điện thoại, họ tên, tọa độ — backend/tests/test_rbac_public.py — DoD: test_ticket_lookup_has_no_personal_data xanh trên mã hiện tại; test_public_routes_listed đỏ vì chưa có `PUBLIC_ROUTES` — bằng chứng: backend/tests/test_rbac_public.py (PR #92, 80ac7ed): test_ticket_lookup_has_no_personal_data xanh; test_public_routes_listed xfail strict chờ T009
- [x] T008 [P] [US3] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F26-11: đội trưởng chỉ thấy sự vụ giao cho đội mình và chỉ thấy số liên lạc của các sự vụ đó — backend/tests/test_rbac_team_scope.py — DoD: test_team_leader_sees_only_own_team đỏ vì danh sách trả mọi sự vụ — Cập nhật 19/12 (Claude, Minh chưa rà): Vai B viết thay Vai C để T010 có kiểm thử đỏ trước (Luân đã rà 30/12, `test_rbac_team_scope.py` xanh); đỏ ở 7a12ffa (đội trưởng thấy và báo tiến độ cho sự vụ của đội khác). Giao diện sự vụ không mang số điện thoại (chỉ cờ `has_contact`), nên chặn chi tiết của đội khác là chặn cả vế số liên lạc — bằng chứng: backend/tests/test_rbac_team_scope.py::test_team_leader_sees_only_own_team, backend/tests/test_rbac_team_scope.py::test_team_leader_reports_progress_only_for_own_team

### Cài đặt

- [x] T009 [US3] [GĐ1] [Vai B] [~1.5h] Khai báo `PUBLIC_ROUTES` và gắn `require(op)` vào mọi điểm đọc (sự vụ, nhật ký, hộp thư đi, báo cáo, đội, hàng duyệt, phương án, trạng thái phát lại) — backend/src/cuunan/api/main.py — DoD: T006, T007 xanh; luồng sự kiện và phía giao diện làm ở F12-T059 — Cập nhật 19/12 (Claude, Minh chưa rà): `PUBLIC_ROUTES` ở `api/main.py`; mọi điểm đọc không công khai gắn `require(op, read=True)` (a153505): ở chế độ đăng nhập đòi phiên rồi kiểm vai, ghi AUTH:TU_CHOI khi sai vai; ở chế độ demo không kiểm (danh tính tự khai, giao diện đọc không kèm danh tính). Mỗi điểm dùng đúng thao tác mà lớp dịch vụ đã kiểm; thêm dòng `console.read` cho trạng thái chung của bàn trực. Đỏ trước ở fe05ecc. Kiểm bằng cách cố ý làm hỏng 5 chỗ (bỏ đòi phiên, bỏ kiểm vai, kiểm cả ở demo, gỡ khóa của /api/teams, gỡ khóa luồng sự kiện): cả 5 đỏ — bằng chứng: backend/tests/test_auth_read_guard.py::test_every_read_needs_a_session_in_login_mode, backend/tests/test_auth_read_guard.py::test_a_read_outside_the_role_is_refused_and_logged, backend/tests/test_auth_read_guard.py::test_demo_mode_reads_are_unchanged, backend/tests/test_rbac_routes.py::test_every_route_is_public_or_guarded, backend/tests/test_rbac_public.py::test_public_routes_listed
- [x] T010 [US3] [GĐ1] [Vai B] [~1.5h] Lọc danh sách và chi tiết sự vụ theo đội cho vai `doi_truong` — backend/src/cuunan/service/center.py — DoD: T008 xanh; khớp cách F15 hiện số liên lạc — Cập nhật 19/12 (Claude, Minh chưa rà): `auth/scope.py` (`UserScope.refuses`: đội chính hoặc đội hỗ trợ), `AuthService.scope_of`, `CommandCenter.check_scope` trong `check_role` (599e6f4). Làm ở lớp dịch vụ và phụ thuộc `require`, không chỉ ở `center.py` như dòng việc ghi, để mọi điểm vào cùng một luật. Cố ý làm hỏng (bỏ kiểm đội, bỏ kiểm phạm vi trong `check_role`, bỏ lọc danh sách): cả ba đỏ — bằng chứng: backend/tests/test_rbac_team_scope.py::test_team_leader_sees_only_own_team, backend/tests/test_rbac_team_scope.py::test_team_leader_reports_progress_only_for_own_team

**Điểm dừng**: không điểm vào nào lọt khỏi danh sách công khai mà không có kiểm quyền.

---

## Phase 6: User Story 4 — Vai trò `quan_tri` có việc rõ ràng, tách khỏi quyền chỉ huy [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: `quan_tri` làm việc vận hành theo làm rõ 2, không duyệt điều động, không hạ P1, không bác bỏ.

**Kiểm thử độc lập**: dùng danh tính quản trị gọi các thao tác trong ma trận.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T011 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F26-12 và AC-F26-13: `quan_tri` xem nhật ký, hộp thư đi, tạo nháp báo cáo, đổi chế độ theo F19 thì thành công và bản ghi mang mã người; duyệt điều động, hạ P1, bác bỏ thì bị từ chối — backend/tests/test_rbac_admin.py — DoD: test_admin_cannot_approve_downgrade_reject xanh sau F18-T017; test_admin_operations_logged_with_user_id đỏ — bằng chứng: `backend/tests/test_rbac_admin.py` (4 ca, ngày 19/12/2026). Dòng quyền đã có từ T003 nên kiểm thử xanh ngay; kiểm bằng cách cố ý làm hỏng mã: cho quản trị và đội trưởng duyệt ở bảng quyền và gỡ POL-001, 004, 005 thì ca từ chối đỏ; bỏ quyền lập nháp của quản trị thì ca thao tác đỏ. Hai ca đọc nhật ký và hộp thư đi không chứng minh phân quyền đọc (điểm đọc còn mở, việc của T009)
- [x] T012 [P] [US4] [GĐ1] [Vai D] [~1h] Viết kiểm thử trình duyệt AC-F26-14: ô chọn danh tính có "Quản trị viên", có dòng "Danh tính demo" — web/e2e/identity.spec.ts — DoD: đỏ vì giao diện chỉ có ba vai — bằng chứng: web/e2e/identity.spec.ts (2 bài) (chạy trên máy chủ thật 01/01/2027, Claude, Minh chưa rà)

### Cài đặt

- [x] T013 [US4] [GĐ1] [Vai B] [~1h] Thêm các dòng của `quan_tri` vào `PERMISSIONS` theo làm rõ 2 — backend/src/cuunan/auth/permissions.py — DoD: T011 xanh — bằng chứng: `backend/src/cuunan/auth/permissions.py` (`outbox.read`, `ledger.verify_export`, `ledger.export`, `report.draft`, `replay.control`, `mode.lower`, `mode.raise` có `quan_tri`; có từ T003); T011 xanh
- [x] T014 [US4] [GĐ1] [Vai D] [~0.5h] Thêm danh tính demo quản trị viên — web/src/lib/identity.ts — DoD: T012 xanh — bằng chứng: web/e2e/identity.spec.ts::quan tri vien trong danh tinh demo (chạy trên máy chủ thật 01/01/2027, Claude, Minh chưa rà)

---

## Phase 7: User Story 5 — Đăng nhập cơ bản và phạm vi theo xã [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: đăng nhập chạy OFFLINE, vai lấy từ tài khoản, phạm vi theo xã, xác thực lại khi duyệt điều động.

**Kiểm thử độc lập**: tệp tài khoản thử có hai xã; không cần mạng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T015 [P] [US5] [GĐ1] [Vai B] [~2h] Viết kiểm thử đăng nhập: vai lấy từ tài khoản, tiêu đề tự khai bị bỏ qua (AC-F26-15); phiên hết hạn bị từ chối (AC-F26-17); khóa tạm sau nhiều lần sai (AC-F26-18); mật khẩu lưu dạng băm có muối; tài khoản demo bị chặn khi vận hành thật (FR-009) — backend/tests/test_auth_login.py — DoD: các kiểm thử đỏ vì chưa có đăng nhập — Cập nhật 19/12 (Claude, Minh chưa rà): viết đỏ trước ở 50ec100 (lỗi nhập vì chưa có `cuunan.auth.accounts`), xanh ở b068cec. Kiểm bằng cách cố ý làm hỏng mã 13 chỗ (tin tiêu đề tự khai, bỏ kiểm chữ ký, bỏ kiểm hạn phiên, bỏ khóa tạm, bỏ thu hồi phiên khi đăng xuất, ghi mã không có thật vào nhật ký, nhận vai ngoài tài khoản, cho tài khoản demo khi vận hành thật, muối cố định, cho khởi động Actual với danh tính demo, bỏ xác thực lại, dùng lại mã, dùng mã cho phương án khác): cả 13 đỏ — bằng chứng: backend/tests/test_auth_login.py::test_role_comes_from_the_account_not_the_header, backend/tests/test_auth_login.py::test_an_expired_session_is_refused_and_nothing_is_logged_under_it, backend/tests/test_auth_login.py::test_repeated_failures_lock_the_account_and_are_logged, backend/tests/test_auth_login.py::test_password_is_stored_as_a_salted_hash, backend/tests/test_auth_login.py::test_a_demo_account_cannot_log_in_during_actual_operation
- [x] T016 [P] [US5] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F26-02: chỉ huy xã A mở sự vụ xã B bị 403; sự vụ chưa có mã xã hiện cho mọi người của địa bàn — backend/tests/test_auth_scope.py — DoD: test_commander_other_commune_denied đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở 7a12ffa (chỉ huy xã Hòa Thịnh mở và thao tác được sự vụ xã Sơn Thành, danh sách trả mọi xã); thêm ca điều động, hàng gọi lại, luồng sự kiện và mọi điểm vào có sự vụ trên đường dẫn — bằng chứng: backend/tests/test_auth_scope.py::test_commander_other_commune_denied, backend/tests/test_auth_scope.py::test_lists_show_own_communes_and_incidents_without_a_commune, backend/tests/test_auth_scope.py::test_every_incident_route_refuses_another_commune_first
- [x] T017 [P] [US5] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F26-16: duyệt điều động không có mã xác thực lại còn hạn thì 403; có thì thành công và nhật ký có AUTH:XAC_THUC_LAI — backend/tests/test_auth_reauth.py — DoD: test_dispatch_approval_requires_reauth đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): Vai B viết thay Vai C để T023 có kiểm thử đỏ trước (Luân đã rà 30/12, `test_auth_reauth.py` xanh); đỏ ở 50ec100, xanh ở b068cec; bỏ xác thực lại, dùng lại mã hay dùng mã cho phương án khác đều làm ca đỏ — bằng chứng: backend/tests/test_auth_reauth.py::test_dispatch_approval_requires_reauth, backend/tests/test_auth_reauth.py::test_a_reauth_token_is_single_use_and_bound_to_its_plan
- [x] T018 [P] [US5] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử trình duyệt đăng nhập: đăng nhập, phiên hết hạn hiện yêu cầu đăng nhập lại mà không mất nội dung đang gõ — web/e2e/login.spec.ts — DoD: đỏ vì chưa có trang đăng nhập — bằng chứng: web/e2e/login.spec.ts (8 bài) (chạy với máy chủ giả trên CI 01/01/2027, Claude, Minh chưa rà)

### Cài đặt

- [x] T019 [US5] [GĐ1] [Vai B] [~2.5h] Đọc tệp tài khoản cục bộ, băm mật khẩu bằng scrypt của thư viện chuẩn, lệnh dòng lệnh thêm tài khoản — backend/src/cuunan/auth/accounts.py — DoD: phần tài khoản của T015 xanh; tệp tài khoản không nằm trong kho mã — Cập nhật 19/12 (Claude, Minh chưa rà): tài khoản, băm scrypt có muối và lệnh `cuunan-account add` ở b068cec; tệp tài khoản mặc định ở backend/.state/ (có trong .gitignore). Lệnh không ghi nhật ký (kho SQLite chỉ một người ghi); máy chủ ghi `AUTH:TAI_KHOAN` lúc khởi động, xem data-model mục 2. Muối cố định làm ca đỏ — bằng chứng: backend/tests/test_auth_login.py::test_password_is_stored_as_a_salted_hash, backend/tests/test_auth_login.py::test_account_contract_rejects_a_team_leader_without_a_team, backend/tests/test_auth_login.py::test_the_account_command_writes_a_hash_and_the_server_logs_the_change_once
- [x] T020 [US5] [GĐ1] [Vai B] [~2.5h] Phiên ký bằng HMAC trong cookie, thời hạn, khóa tạm; `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`; `get_actor` đọc phiên khi `auth_mode` là login — backend/src/cuunan/auth/sessions.py — DoD: T015 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): phiên ký HMAC, hạn phiên, khóa tạm, thu hồi khi đăng xuất, bốn điểm `/api/auth/*` (404 ở demo), `get_actor` đọc phiên ở chế độ login (b068cec, 48d57e2). Kiểm bằng cách cố ý làm hỏng mã 13 chỗ (tin tiêu đề tự khai, bỏ kiểm chữ ký, bỏ kiểm hạn phiên, bỏ khóa tạm, bỏ thu hồi phiên khi đăng xuất, ghi mã không có thật vào nhật ký, nhận vai ngoài tài khoản, cho tài khoản demo khi vận hành thật, muối cố định, cho khởi động Actual với danh tính demo, bỏ xác thực lại, dùng lại mã, dùng mã cho phương án khác): cả 13 đỏ — bằng chứng: backend/tests/test_auth_login.py::test_headers_alone_are_not_an_identity_in_login_mode, backend/tests/test_auth_login.py::test_a_forged_cookie_is_refused, backend/tests/test_auth_login.py::test_logout_ends_the_session, backend/tests/test_auth_login.py::test_auth_routes_do_not_exist_in_demo_mode, backend/tests/test_auth_login.py::test_a_password_typed_into_the_user_field_never_reaches_the_ledger
- [x] T021 [US5] [GĐ1] [Vai B] [~1h] Chặn khởi động khi `cap_status` là Actual mà `auth_mode` còn demo — backend/src/cuunan/api/main.py — DoD: phần FR-009 của T015 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): `refuse_demo_identity_in_actual_operation` chạy đầu lifespan (b068cec); bỏ phép kiểm thì ca đỏ — bằng chứng: backend/tests/test_auth_login.py::test_the_server_refuses_to_start_with_demo_identity_during_actual_operation
- [x] T022 [US5] [GĐ1] [Vai B] [~1.5h] Lọc sự vụ theo xã phụ trách của người dùng — backend/src/cuunan/service/center.py — DoD: T016 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): phạm vi xã theo research R7, chỉ ở chế độ đăng nhập (data-model mục 8): mở hay thao tác ngoài xã thì 403 và `AUTH:TU_CHOI` lý do `pham_vi_xa`; danh sách sự vụ, hàng chờ duyệt, hàng gọi lại, cờ ảnh, hàng chờ người có thẩm quyền, luồng sự kiện, ảnh, đề xuất và duyệt điều động đều lọc. Không lọc có chủ ý: nhật ký, báo cáo nhanh và CAP, hộp thư đi, tin tiếp nhận lỗi. Sổ hộ (F38) và vòng điểm danh (F32) lọc theo xã từ 19/12 (`test_auth_scope_households.py`, `test_auth_scope_checkins.py`); ô im lặng không lọc vì không gắn xã. Cố ý làm hỏng 14 chỗ: cả 14 đỏ — bằng chứng: backend/tests/test_auth_scope.py::test_commander_other_commune_denied, backend/tests/test_auth_scope.py::test_dispatch_proposes_only_own_communes, backend/tests/test_auth_scope.py::test_a_plan_with_another_communes_incident_is_hidden_and_cannot_be_decided, backend/tests/test_auth_scope.py::test_event_stream_skips_other_communes
- [x] T023 [US5] [GĐ1] [Vai B] [~1.5h] `POST /api/auth/reauth` cấp mã xác thực lại gắn với một phương án; điểm duyệt phương án đòi mã đó khi `auth_mode` là login — backend/src/cuunan/auth/sessions.py — DoD: T017 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): `POST /api/auth/reauth` và tiêu đề `X-Reauth-Token` ở điểm duyệt phương án (b068cec); người không có quyền duyệt vẫn đi tới bộ điều phối để bị từ chối và ghi AUTH:TU_CHOI như cũ — bằng chứng: backend/tests/test_auth_reauth.py::test_dispatch_approval_requires_reauth, backend/tests/test_auth_reauth.py::test_a_reauth_token_is_single_use_and_bound_to_its_plan, backend/tests/test_auth_reauth.py::test_only_a_commander_can_reauthenticate
- [x] T024 [US5] [GĐ1] [Vai D] [~3h] Trang đăng nhập, xử lý phiên hết hạn, gửi cookie ở mọi yêu cầu và luồng sự kiện — web/src/app/dang-nhap/page.tsx — DoD: T018 xanh; F12-T059 dùng cùng phiên này — bằng chứng: web/e2e/login.spec.ts::het phien giua chung khong mat chu dang go (chạy với máy chủ giả trên CI 01/01/2027, Claude, Minh chưa rà)

---

## Phase 8: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T025 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI cho spec, plan và tasks của F26 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F26 ghi phần trợ lý AI soạn và vai đã rà soát — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F26; plan và tasks nêu ở dòng spec nháp — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T026 [GĐ0] [Vai E] [~0.5h] Chạy phần GĐ0 của quickstart ở chế độ OFFLINE — specs/026-auth-rbac/quickstart.md — DoD: bước 1 và 2 đạt — bằng chứng: quickstart.md bước 1 (test_rbac_matrix_gd0.py và test_api.py::test_actions_need_identity_and_role, 7 xanh) và bước 2 (test_ledger_actors.py, 4 xanh) chạy ở OFFLINE ngày 11/12/2026 trên nhánh test/hieu-gd0-backend (PR #64, af2ec6c)
- [x] T027 [GĐ1] [Vai E] [~1h] Chạy phần GĐ1 của quickstart sau User Story 5 — specs/026-auth-rbac/quickstart.md — DoD: bước 3 đến 6 đạt — bằng chứng: bước 3 đến 6 chạy qua trình duyệt với tài khoản thật: 4 trên 4 đạt, nhật ký 37 mục hợp lệ, tệp tài khoản không có mật khẩu chữ rõ (chạy trên máy chủ thật 01/01/2027, Claude, Minh chưa rà) — Cập nhật 19/12 (Claude, Minh chưa rà): đã chạy bước 3 đến 6 ở mức API trên máy chủ thật (uvicorn, chế độ đăng nhập, trạng thái riêng), chưa có giao diện. Đạt: tài khoản thêm bằng lệnh chỉ lưu mã băm; `/api/auth/me` bỏ qua tiêu đề `X-Actor-Role` tự khai; mở sự vụ xã B bằng tài khoản xã A trả 403 và ghi `AUTH:TU_CHOI` lý do `pham_vi_xa`; duyệt phương án không xác thực lại trả 403, có mã thì 200, dùng lại mã thì 403, nhật ký có `AUTH:XAC_THUC_LAI` rồi `PLAN:DA_DUYET`; sai 5 lần thì lần sau 423 và có `AUTH:KHOA_TAM`; `/api/ledger/verify` hợp lệ khi có phiên, 401 khi không. Chưa đạt phần giao diện (thanh trạng thái hiện mã người và vai, hộp nhập lại mật khẩu): chờ T024. Lệnh thêm tài khoản trong quickstart đã sửa theo lệnh thật (`cuunan-account`, `--user-id`, `--name`, `--by`).
- [ ] T028 [GĐ2+] [Vai B] [~0.5h] Viết kiểm thử vai `huan_luyen`: tài khoản và phiên mang vai này bị từ chối khi `run_mode` khác `drill`; ở phòng diễn tập tầng xác thực chỉ đọc tệp tài khoản theo `accounts_path` của lần chạy — backend/tests/test_auth_login.py — DoD: test_trainer_role_only_in_drill_room và test_drill_room_reads_own_account_file đỏ
- [ ] T029 [GĐ2+] [Vai B] [~1h] Thêm vai `huan_luyen` vào danh sách vai; kiểm `run_mode` của F35 khi nạp tài khoản và khi kiểm phiên — backend/src/cuunan/auth/sessions.py — DoD: T028 xanh; test_rbac_matrix vẫn xanh; cần F35 có `run_mode`

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T001 · Vai E · ~1h · khóa các ô đang đúng của ma trận
- T005 · Vai E · ~1.5h · quét tác nhân trong nhật ký
- T025 · Vai A · ~0.5h · khai báo AI
- T026 · Vai E · ~0.5h · quickstart OFFLINE phần GĐ0

### GĐ1 (13/12 → 07/01)

- T002 · Vai E · ~2h · kiểm thử mọi ô của ma trận
- T003 · Vai B · ~2.5h · bảng quyền và `require`
- T004 · Vai B · ~2h · gắn `require` vào thao tác ghi
- T006 · Vai B · ~1h · kiểm thử mọi điểm vào
- T007 · Vai E · ~1h · kiểm thử điểm công khai
- T008 · Vai C · ~1h · kiểm thử phạm vi đội
- T009 · Vai B · ~1.5h · gắn `require` vào điểm đọc
- T010 · Vai B · ~1.5h · lọc theo đội
- T011 · Vai E · ~1h · kiểm thử quản trị viên
- T012 · Vai D · ~1h · kiểm thử danh tính quản trị trên giao diện
- T013 · Vai B · ~1h · quyền của quản trị viên
- T014 · Vai D · ~0.5h · danh tính demo quản trị viên
- T015 · Vai B · ~2h · kiểm thử đăng nhập
- T016 · Vai B · ~1h · kiểm thử phạm vi xã
- T017 · Vai C · ~1h · kiểm thử xác thực lại
- T018 · Vai D · ~1.5h · kiểm thử trang đăng nhập
- T019 · Vai B · ~2.5h · tệp tài khoản
- T020 · Vai B · ~2.5h · phiên và điểm đăng nhập
- T021 · Vai B · ~1h · chặn tài khoản demo khi vận hành thật
- T022 · Vai B · ~1.5h · lọc theo xã
- T023 · Vai B · ~1.5h · xác thực lại khi duyệt
- T024 · Vai D · ~3h · trang đăng nhập
- T027 · Vai E · ~1h · quickstart phần GĐ1

### GĐ2+ (sau Chung kết)

- T028 · Vai B · ~0.5h · kiểm thử vai huan_luyen chỉ ở phòng diễn tập
- T029 · Vai B · ~1h · vai huan_luyen và kiểm run_mode

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F26-01 | `backend/tests/test_api.py::test_actions_need_identity_and_role`; `backend/tests/test_rbac_matrix_gd0.py::test_enforced_cells_gd0` | T001 |
| AC-F26-02 | `backend/tests/test_auth_scope.py::test_commander_other_commune_denied`; `backend/tests/test_auth_scope_reports.py::test_a_draft_and_its_cap_carry_only_own_communes` | T016, T022 |
| AC-F26-03 | `backend/tests/test_ledger_actors.py::test_human_actions_never_logged_as_system` | T005 |
| AC-F26-04 | `backend/tests/test_rbac_matrix.py::test_every_cell`; `backend/tests/test_rbac_matrix_gd0.py::test_enforced_cells_gd0` | T001, T002, T003, T004 |
| AC-F26-05 | `backend/tests/test_rbac_matrix.py::test_denial_message_names_roles` | T002, T003 |
| AC-F26-06 | `backend/tests/test_ledger_actors.py::test_automatic_steps_not_human` | T005 |
| AC-F26-07 | `backend/tests/test_ledger_actors.py::test_s1_scan_no_human_action_as_system` | T005 |
| AC-F26-08 | `backend/tests/test_rbac_routes.py::test_every_route_is_public_or_guarded` | T006, T009 |
| AC-F26-09 | `backend/tests/test_rbac_public.py::test_ticket_lookup_has_no_personal_data` | T007, T009 |
| AC-F26-10 | `backend/tests/test_replay_rehearsal_api.py::test_denied_control_is_logged` | T006 |
| AC-F26-11 | `backend/tests/test_rbac_team_scope.py::test_team_leader_sees_only_own_team` | T008, T010 |
| AC-F26-12 | `backend/tests/test_rbac_admin.py::test_admin_cannot_approve_downgrade_reject`; `backend/tests/policy/test_pol_001_p1_downgrade.py::test_only_operator_or_commander_may_downgrade` | T011 |
| AC-F26-13 | `backend/tests/test_rbac_admin.py::test_admin_operations_logged_with_user_id` | T011, T013 |
| AC-F26-14 | `web/e2e/identity.spec.ts` | T012, T014 |
| AC-F26-15 | `backend/tests/test_auth_login.py::test_role_comes_from_the_account_not_the_header` | T015, T020 |
| AC-F26-16 | `backend/tests/test_auth_reauth.py::test_dispatch_approval_requires_reauth` | T017, T023 |
| AC-F26-17 | `backend/tests/test_auth_login.py::test_an_expired_session_is_refused_and_nothing_is_logged_under_it`; `web/e2e/login.spec.ts` | T015, T018, T020, T024 |
| AC-F26-18 | `backend/tests/test_auth_login.py::test_repeated_failures_lock_the_account_and_are_logged` | T015, T020 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: không có việc.
- **User Story 1**: T001 không phụ thuộc. Ô hạ P1 và bác bỏ ở GĐ0 do F18 làm (F18-T012 kiểm thử, F18-T017 luật);
  F26 không làm lại. T003 trước T004.
- **User Story 2**: không phụ thuộc; dùng lại cách dựng S1 của `backend/tests/test_replay.py::test_s1_scenario_safety_bar`.
- **User Story 3**: cần T003. Điều khiển phát lại đòi `quan_tri` do F04 làm (F04-T039 kiểm thử, F04-T046 cài đặt); T006
  chỉ khẳng định điểm vào đó có trong bảng quyền. Luồng sự kiện và phía giao diện của điểm đọc do F12-T059 làm.
- **User Story 4**: cần T003. Quyền đổi chế độ lấy theo bảng quyền của F19 (POL-013), F26 chỉ ghi dòng vào `PERMISSIONS`.
- **User Story 5**: cần User Story 3. T019 trước T020; T020 trước T021, T022, T023; T024 sau T020.
- **Spec khác dùng bảng quyền**: F32, F38, F40 (và F19) thêm dòng của mình vào `PERMISSIONS` khi làm điểm vào; T006 bắt
  điểm vào nào quên thêm.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.
- **Việc do spec khác làm trên bảng quyền** (không đếm lại ở đây): vai và thao tác `learning.*` ở F37-T020, `companion.*` ở F42-T021,
  `locale.*` cùng thuộc tính `organization`, `pack_codes` và cờ `--org`, `--pack` ở F43-T018; chủ thể loại đối tác ở F36-T021.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T001 và T005 khác tệp, chạy cùng lúc được.
GĐ1: T006, T007, T008 cùng lúc; T015, T016, T017, T018 cùng lúc.
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: chỉ T001, T005 (kiểm thử khóa), T025, T026. Không đổi mã chạy demo.
2. Sau 12/12: User Story 1 phần GĐ1 trước (bảng quyền là nền), rồi User Story 3 và 4, cuối cùng User Story 5.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Việc GĐ0 trễ hạn đóng băng thì đổi nhãn sang [GĐ1] và chuyển khối lịch, không để treo.
- Chạy `python tools/check_specs.py --strict specs/026-auth-rbac` trước khi đẩy.

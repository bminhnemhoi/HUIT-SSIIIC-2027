---
description: "Danh sách việc của F14 — Đề xuất điều động và cổng phê duyệt"
---

# Tasks: F14 — Đề xuất điều động và cổng phê duyệt

**Đầu vào (Input)**: `specs/014-dispatch-proposal/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.
Kiểm thử ghi "khóa hành vi" là kiểm thử cho hành vi đã đúng trong mã: nó xanh ngay và có nhiệm vụ giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Đã xong" (việc đã có trong mã ở commit
f79e2cc) đứng đầu, rồi "### Kiểm thử" đứng trước "### Cài đặt".

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, không phụ thuộc việc chưa xong).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại. Người cụ thể do Vai A phân sau.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: Không có việc chuẩn bị riêng. Lưu ý trước khi sửa: phần tích hợp bản đồ trực tuyến (đang làm — nhánh
feat/goong-geo) có thể chạm `backend/src/cuunan/config.py` và thêm nguồn ma trận thời gian trực tuyến cho đội đường
bộ. F14 không làm lại phần đó. Ai gộp sau thì giữ cả hai cấu hình. Bản sửa bước đề xuất (thôi tự leo thang) do F01 làm
(việc T009 và T010 của F01, một commit); F03 kiểm phần đề xuất lại; F14 chỉ xác nhận và gắn lý do (T013), không viết lại.
Bản sửa "đội chỉ rảnh khi hết nhiệm vụ" (T012) chạm chỗ xử lý nút của đội mà F15 (PR #8) mô tả. Bản sửa đã gộp
ngày 10/12 (756a361, PR #46) trước khi báo chủ spec F15; lời báo là việc T046, còn mở.

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: bộ giải, luồng điều động có điểm dừng chờ duyệt, API và màn điều động, đã có ở commit f79e2cc; mọi
story dựa vào đây.

- [x] T001 [GĐ0] [Vai B] [~3h] Bộ giải lập phương án ở DE_XUAT trên thời gian di chuyển ước lượng, có dự phòng đội gần nhất còn chỗ — backend/src/cuunan/dispatch/solver.py — bằng chứng: backend/tests/test_dispatch.py::test_vroom_serves_all_when_capacity_allows; backend/tests/test_dispatch.py::test_greedy_never_double_books_a_team; backend/tests/test_dispatch.py::test_unlocated_or_low_priority_not_dispatched
- [x] T002 [GĐ0] [Vai B] [~2h] Luồng điều động đề xuất, dừng chờ duyệt rồi thực thi; kiểm quyền trước khi chạy tiếp — backend/src/cuunan/graph/pipelines.py — bằng chứng: backend/tests/test_center_flow.py::test_full_rescue_flow
- [x] T003 [GĐ0] [Vai B] [~1h] API đề xuất, xem và quyết định phương án, cần danh tính và vai trò — backend/src/cuunan/api/main.py — bằng chứng: backend/tests/test_api.py::test_actions_need_identity_and_role
- [x] T004 [GĐ0] [Vai D] [~3h] Màn điều động có bảng lệnh, chọn từng lệnh, nút duyệt và từ chối chỉ bật cho người chỉ huy — web/src/components/console/dispatch-view.tsx — bằng chứng: web/src/components/console/dispatch-view.tsx:266-310 (đọc mã; chưa có kiểm thử giao diện, T019 bổ sung)

**Điểm dừng**: nền tảng sẵn sàng; các story dưới đây làm song song được theo vai.

---

## Phase 3: User Story 1 — Đề xuất phương án, P1 luôn có đội trước [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khi thiếu đội, không P2 nào chiếm chỗ P1; sự vụ ngoài địa bàn không được giao đội; đội chỉ rảnh khi
hết nhiệm vụ; số người không bị cắt im lặng; mỗi sự vụ chưa có đội có lý do.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_dispatch.py tests/test_dispatch_area.py -q`.

### Đã xong (đối chiếu mã commit f79e2cc)

- [x] T005 [US1] [GĐ0] [Vai E] [~0.5h] Kiểm thử đội khan hiếm đi P1 trước với một P1 và một P2 — backend/tests/test_dispatch.py — bằng chứng: backend/tests/test_dispatch.py::test_scarce_team_goes_to_p1_first

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [P] [US1] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử AC-F14-05 (hai đến năm P2 gần hơn, một đội sức chứa 8), AC-F14-08 (P1 độ tin cậy thấp vẫn đi trước) và ca bấm giờ 10 sự vụ, 4 đội của AC-F14-01 — backend/tests/test_dispatch.py — DoD: test_many_p2_never_outweigh_one_p1 và test_ten_incidents_four_teams_p1_first_within_budget đỏ trên mã hiện tại; test_low_credibility_p1_still_first là kiểm thử khóa hành vi — bằng chứng: không đỏ trước; `backend/tests/test_dispatch.py::test_low_credibility_p1_still_first` là kiểm thử khóa hành vi theo DoD, xanh; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: bộ giải gộp tầng P1 và tầng P2 vào một lượt giải (ở dispatch/solver.py) thì `tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1`, `tests/test_dispatch.py::test_ten_incidents_four_teams_p1_first_within_budget` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T007 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F14-06 (Hà Nội 21.0285, 105.8542; ngoài 80 km), AC-F14-04 (mỗi sự vụ chưa có đội có đúng một lý do) và AC-F14-10 (60 người, đội chở 20) — backend/tests/test_dispatch_area.py (mới) — DoD: test_out_of_area_incident_never_assigned, test_beyond_reach_incident_never_assigned, test_p1_without_team_listed_with_reason, test_over_capacity_flagged_not_truncated đỏ trên mã hiện tại — bằng chứng: backend/tests/test_dispatch_area.py::test_out_of_area_incident_never_assigned (test_dispatch_area.py:54 ở 1914888), ::test_beyond_reach_incident_never_assigned (:70), ::test_p1_without_team_listed_with_reason (:119), ::test_over_capacity_flagged_not_truncated (:163); viết đỏ ở aed8ed5 ("failing tests", 10/12 23:54), trước mã d5acbd4, c431ac1; không xfail; gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888
- [x] T008 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử qua trung tâm điều phối cho AC-F14-07 (tin không dấu, tên huyện cũ, một đội chỉ đủ chỗ cho P1, hai P2 gần hơn) — backend/tests/test_center_flow.py — DoD: test_field_input_p1_gets_the_only_team (khẳng định cả lý do THIEU_DOI của hai P2 trong bản ghi PLAN:DE_XUAT) đỏ trên mã hiện tại; chỉ dùng số 0900000xxx; vế AC-F14-09 đã có kiểm thử ở test_team_busy.py (756a361, PR #46) nên không viết lại — bằng chứng: backend/tests/test_center_flow.py::test_field_input_p1_gets_the_only_team (test_center_flow.py:607 ở 1914888; khẳng định unassigned_reasons của hai P2 là THIEU_DOI trong bản ghi PLAN:DE_XUAT, :648-650); viết đỏ ở aed8ed5 trước mã; không xfail; gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888. PR #53 (cùng việc) còn mở, nay thừa

### Cài đặt

- [x] T009 [US1] [GĐ0] [Vai B] [~1.5h] Ưu tiên theo bậc trong bộ giải (P1 = 100, mọi P2 chia chung ngân sách ≤ 99 theo U), kiểm lại số P1 được giao so với lần giải chỉ P1, dự phòng tham lam xếp P1 trước — backend/src/cuunan/dispatch/solver.py — DoD: T006 xanh; test_scarce_team_goes_to_p1_first và test_greedy_never_double_books_a_team vẫn xanh; đã tra tài liệu hiện hành của bộ giải bằng context7 — Cập nhật 19/12 (Claude, Minh chưa rà): bộ giải xếp theo tầng (P1 giải trước với mọi đội rảnh, P2 giải sau trên phần đội còn lại) thay cho chia ngân sách điểm, vì VROOM cộng dồn `priority` nên hai P2 có thể thắng một P1. Tài liệu đối chiếu ngày 11/12/2026 ghi ở docstring đầu `solver.py`: context7 không có trong phiên, nên đã đọc trực tiếp docs/API.md của VROOM và docstring pyvroom 1.15.2. T006 và hai ca cũ xanh trên CI của PR #187 — bằng chứng: backend/src/cuunan/dispatch/solver.py; backend/tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1; backend/tests/test_dispatch.py::test_scarce_team_goes_to_p1_first; backend/tests/test_dispatch.py::test_greedy_never_double_books_a_team
- [x] T010 [US1] [GĐ0] [Vai B] [~1h] Chặn sự vụ ngoài vùng hoạt động và ngoài tầm với trước khi giải; ghi lý do cho mỗi sự vụ chưa có đội vào trường unassigned_reasons — backend/src/cuunan/dispatch/solver.py — DoD: test_out_of_area_incident_never_assigned, test_beyond_reach_incident_never_assigned, test_p1_without_team_listed_with_reason xanh; ngưỡng đọc từ cấu hình, dùng vùng hoạt động của F01 khi đã có — bằng chứng: ba kiểm thử của DoD xanh (test_dispatch_area.py:54, :70, :119 ở 1914888); ngưỡng tầm với đọc từ cấu hình dispatch_max_km = 80 km [Mục tiêu] (backend/src/cuunan/config.py:97), test_reach_threshold_comes_from_configuration (:102), test_center_reads_the_reach_threshold_from_settings (:219); unassigned_reasons ở backend/src/cuunan/dispatch/solver.py:147; commit d5acbd4, 8f670f9, 7096099, gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888
- [x] T011 [US1] [GĐ0] [Vai B] [~0.5h] Ghi số người thật và cảnh báo vượt sức chứa vào lệnh thay cho cắt bớt số người — backend/src/cuunan/dispatch/solver.py — DoD: test_over_capacity_flagged_not_truncated xanh — bằng chứng: backend/tests/test_dispatch_area.py::test_over_capacity_flagged_not_truncated (:163 ở 1914888) xanh; số người thật và cảnh báo "cần nhiều chuyến hoặc nhiều đội" ở backend/src/cuunan/dispatch/solver.py:117-126; commit c431ac1, 7096099, gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888
- [x] T012 [US1] [GĐ0] [Vai B] [~0.5h] Đội chỉ được trả về sẵn sàng khi không còn sự vụ ASSIGNED, EN_ROUTE hay BLOCKED giao cho đội (phần mã và kiểm thử; lời báo cho chủ spec F15 trên PR #8 tách sang T046) — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_team_busy.py::test_team_stays_busy_until_its_last_task_is_done, backend/tests/test_team_busy.py::test_unreachable_task_frees_the_team_only_when_nothing_else_is_assigned (thay cho test_team_with_open_task_not_reproposed mà DoD cũ ghi); backend/tests/test_center_flow.py::test_full_rescue_flow vẫn xanh; commit 20fa3e5, gộp vào feat/khung-du-an ở 756a361 (PR #46, CI xanh)
- [x] T013 [US1] [GĐ0] [Vai B] [~0.5h] Xác nhận bản sửa bước đề xuất của F01 (P1 chưa có đội ở lại TRIAGED, có cảnh báo thiếu đội) và ghi lý do chưa có đội vào bản ghi PLAN:DE_XUAT — backend/src/cuunan/service/center.py — DoD: test_p1_without_team_stays_triaged_with_one_alert của F01 (backend/tests/test_center_flow.py) xanh nếu F01 đã gộp; test_field_input_p1_gets_the_only_team xanh, kể cả vế lý do trong bản ghi PLAN:DE_XUAT — bằng chứng: test_center_flow.py::test_p1_without_team_stays_triaged_with_one_alert (:542 ở 1914888) và test_center_flow.py::test_field_input_p1_gets_the_only_team (:607, gồm vế lý do trong PLAN:DE_XUAT) xanh; bản ghi PLAN:DE_XUAT ghi unassigned_reasons ở backend/src/cuunan/service/center.py:975; gộp ở PR #61 f77f49d (merge 4bdc53f của nhánh code/gd0-dispatch); CI backend xanh ở f77f49d, c4fa129 và 1914888
- [x] T014 [US1] [GĐ0] [Vai D] [~1h] Màn điều động hiện đầy đủ cảnh báo thiếu đội (lý do chưa có đội, mã phiếu) và cảnh báo vượt sức chứa; bỏ câu nói sự vụ P1 đã được chuyển cấp trên — web/src/components/console/dispatch-view.tsx — DoD: kiểu ở web/src/lib/api/types.ts đã sinh lại bằng pnpm gen:api; pnpm typecheck sạch; bước 4 của quickstart thấy lý do "ngoài địa bàn, cần kiểm lại vị trí"; không còn câu "đã được chuyển" trong tệp — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/dispatch.spec.ts`: danh sách chưa có đội kèm lý do bằng lời, cảnh báo P1, câu vượt sức chứa; bỏ từng phần thì đúng ca đó đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit); câu "đã được chuyển" không còn trong tệp
- [x] T046 [US1] [GĐ0] [Vai B] [~0.25h] Báo chủ spec F15 trên PR #8: bản sửa của T012 đổi chỗ xử lý nút của đội, đội chỉ về sẵn sàng khi không còn sự vụ ASSIGNED, EN_ROUTE hay BLOCKED giao cho đội; tiêu chí "đội trở lại sẵn sàng" của F15 cần ghi rõ điều kiện này — specs/014-dispatch-proposal/tasks.md — DoD: bình luận đã gửi trên PR #8, nêu commit 20fa3e5 (gộp ở 756a361, PR #46) và hai kiểm thử của test_team_busy.py; dòng việc này ghi liên kết bình luận — bằng chứng: bình luận ngày 11/12/2026 trên PR #8: https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/pull/8#issuecomment-7619887631

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — Người chỉ huy duyệt từng lệnh trước khi giao đội [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khóa bằng kiểm thử các hành vi đã đúng (chặn khi chưa có người chỉ huy, không giao đội hai lần) và sửa
nhãn nguồn thời gian di chuyển cho trung thực.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_dispatch_approval.py -q`.

### Đã xong (đối chiếu mã commit f79e2cc)

- [x] T015 [US2] [GĐ0] [Vai B] [~1h] Chặn giao đội khi chưa có người chỉ huy duyệt (I1, POL-004); luồng vẫn đứng chờ sau lần bị chặn — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_full_rescue_flow; backend/tests/test_state_machine.py::test_i1_only_commander_assigns; backend/tests/policy/test_pol_004_dispatch_approval.py::test_operator_role_cannot_assign

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T016 [P] [US2] [GĐ0] [Vai E] [~1h] Viết kiểm thử khóa hành vi AC-F14-02 (sau lần bị chặn: hộp thư đi rỗng, đội vẫn sẵn sàng, không có STATE:PROPOSED->ASSIGNED), AC-F14-11 (gửi lặp quyết định) và nguồn thời gian trong bản ghi đề xuất của AC-F14-12 — backend/tests/test_dispatch_approval.py (mới) — DoD: test_blocked_approval_has_no_side_effect, test_plan_decided_twice_assigns_once, test_plan_records_estimated_travel_time_source xanh trên mã hiện tại — bằng chứng: backend/tests/test_dispatch_approval.py::test_blocked_approval_has_no_side_effect (9c9a283), backend/tests/test_dispatch_approval.py::test_plan_decided_twice_assigns_once (9c9a283), backend/tests/test_dispatch_approval.py::test_plan_records_estimated_travel_time_source (9c9a283); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T017 [US2] [GĐ0] [Vai D] [~0.5h] Sửa nhãn thời gian tới nơi thành "ước lượng theo đường chim bay, chưa tính đường ngập", đọc nguồn từ phương án — web/src/components/console/dispatch-view.tsx — DoD: grep "ma trận tính sẵn" trong web/src không còn kết quả; pnpm typecheck sạch; bước 5 của quickstart thấy nhãn mới — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/dispatch.spec.ts`; đổi câu thành "ma trận tính sẵn" thì ca nhãn đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit); `web/src` không còn cụm đó. Nhãn đọc nguồn từ phương án qua `etaBasisVi`

**Điểm dừng**: User Story 1 và 2 đủ cho luồng demo 12/12 (báo cáo mục 10.1).

---

## Phase 5: User Story 3 — Người chỉ huy sửa lệnh trước khi duyệt [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: người chỉ huy đổi đội của một lệnh rồi duyệt; đội đã giữ cho phương án khác không được dùng lại.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_dispatch_edit.py -q`; `cd web && pnpm test:e2e dispatch.spec.ts`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T018 [P] [US3] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử AC-F14-03 (đổi đội rồi duyệt, nhật ký có hai bản) và AC-F14-13 (đổi sang đội bận hoặc đang giữ bị từ chối; đội đang giữ không vào phương án mới) — backend/tests/test_dispatch_edit.py (mới) — DoD: test_commander_swaps_team_then_approves, test_swap_to_busy_or_reserved_team_rejected, test_reserved_team_not_reproposed đỏ. Cập nhật 11/12 (Minh): backend/tests/test_dispatch_edit.py, đỏ ở 27daa5f (10 ca đỏ, 2 ca đối chứng xanh); ba tên DoD đều có, thêm ca đổi về đúng đội đề xuất, ca tính lại thời gian của đội mới, ca đội bị giữ tính là bận (THIEU_DOI) và ca nhả đội khi quyết xong; PR #103, đánh [x] khi gộp — bằng chứng: `backend/tests/test_dispatch_edit.py`, đỏ ở 27daa5f, commit có trên feat/khung-du-an; xanh trên CI của PR #152 (a24aca6)
- [x] T019 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử giao diện màn điều động: nhãn nguồn thời gian (AC-F14-12), đổi đội rồi duyệt (AC-F14-03) — web/e2e/dispatch.spec.ts (mới) — DoD: ca nhãn xanh sau T017; ca đổi đội đỏ trước T022 — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/dispatch.spec.ts`, bốn ca chạy với máy chủ thật ở OFFLINE, mọi yêu cầu ra ngoài bị chặn. Ca đổi đội viết sau T022 nên không có lượt đỏ trước; làm hỏng ô chọn đội thì ca đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

### Cài đặt

- [x] T020 [US3] [GĐ1] [Vai B] [~2h] Thêm danh sách đổi đội vào quyết định phương án; kiểm đội có thật, sẵn sàng, chưa bị giữ; nhật ký ghi bản đề xuất và bản đã sửa — backend/src/cuunan/service/center.py — DoD: test_commander_swaps_team_then_approves, test_swap_to_busy_or_reserved_team_rejected xanh; hợp đồng contracts/dispatch-api.md khớp. Cập nhật 11/12 (Minh): làm ở PR #103 (e9bfdcc): PlanDecision.swaps, kiểm theo bước 4 của contracts/dispatch-api.md (409 kèm lý do tiếng Việt, không tác dụng phụ), PLAN:DA_DUYET ghi swaps {from, to} và lệnh đã sửa; test_commander_swaps_team_then_approves, test_swap_to_busy_or_reserved_team_rejected xanh — bằng chứng: backend/tests/test_dispatch_edit.py::test_commander_swaps_team_then_approves (27daa5f), backend/tests/test_dispatch_edit.py::test_swap_to_busy_or_reserved_team_rejected (27daa5f); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T021 [US3] [GĐ1] [Vai B] [~1.5h] Giữ chỗ đội cho phương án còn chờ duyệt; đội đã nằm trong phương án DE_XUAT không vào phương án mới — backend/src/cuunan/service/center.py — DoD: test_reserved_team_not_reproposed xanh. Cập nhật 11/12 (Minh): làm ở PR #103 (e9bfdcc): đội của mọi lệnh và đội giữ cho P1 chờ người xem lại trong phương án DE_XUAT còn chờ bị tính là bận ở lần đề xuất sau, nhả khi phương án được quyết; test_reserved_team_not_reproposed xanh — bằng chứng: backend/tests/test_dispatch_edit.py::test_reserved_team_not_reproposed (27daa5f); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T022 [US3] [GĐ1] [Vai D] [~3h] Màn điều động cho đổi đội từng lệnh (chỉ chọn trong đội sẵn sàng), hiện lỗi tiếng Việt khi bị từ chối — web/src/components/console/dispatch-view.tsx — DoD: ca đổi đội của web/e2e/dispatch.spec.ts xanh; pnpm gen:api đã chạy lại — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/src/components/console/team-swap.tsx`; `web/e2e/dispatch.spec.ts`, ca "doi doi roi duyet"

**Điểm dừng**: User Story 3 chạy và kiểm thử được độc lập.

---

## Phase 6: User Story 4 — Đúng kỹ năng, đủ chỗ, thời gian di chuyển theo đường [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bộ giải tôn trọng kỹ năng và sức chứa, tách hộ đông người thành nhiều lệnh, dùng bảng thời gian di chuyển
theo đường có phiên bản khi có.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_dispatch_skills.py tests/test_dispatch_matrix.py -q`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T023 [P] [US4] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử AC-F14-14 (ngập sâu cần ca nô, sạt lở cần đội sạt lở, thiếu kỹ năng có lý do) và AC-F14-15 (60 người tách cho đội 20, 12, 8; không lấy đội của P1 khác) — backend/tests/test_dispatch_skills.py (mới) — DoD: test_deep_water_needs_boat, test_landslide_needs_landslide_skill, test_large_household_split_across_teams đỏ. Cập nhật 12/12 (Minh, Vai B viết thay Vai E, mời rà): backend/tests/test_dispatch_skills.py đỏ ở 2eb7af6; có ba tên DoD về kỹ năng, chưa có test_large_household_split_across_teams (chờ T027); thêm ca nới ưu tiên, ca đội đủ kỹ năng đang bận, ca bảng chưa duyệt và ca bản nháp dùng đúng tên kỹ năng; PR #103, đánh [x] khi gộp — Cập nhật 18/12 (Claude, Minh chưa rà): đủ ba kiểm thử của DoD; `test_large_household_split_across_teams` viết đỏ trước (commit dbe05a1) rồi xanh cùng T027. — bằng chứng: backend/tests/test_dispatch_skills.py::test_deep_water_needs_boat; backend/tests/test_dispatch_skills.py::test_landslide_needs_landslide_skill; backend/tests/test_dispatch_skills.py::test_large_household_split_across_teams
- [x] T024 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F14-16 với một bảng thời gian tổng hợp ba điểm — backend/tests/test_dispatch_matrix.py (mới) — DoD: test_road_table_used_and_versioned và test_missing_point_falls_back_to_estimate đỏ. Cập nhật 12/12 (Minh, Vai B viết thay Vai E, mời rà): backend/tests/test_dispatch_matrix.py đỏ ở c47a6d6, đủ hai tên DoD; PR #103, đánh [x] khi gộp — bằng chứng: `backend/tests/test_dispatch_matrix.py`, đỏ ở c47a6d6, commit có trên feat/khung-du-an; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T025 [US4] [GĐ1] [Vai B] [~1h] Soạn bảng ánh xạ nguy hiểm và nhóm dễ tổn thương sang kỹ năng, phương tiện của đội để Vai A duyệt — data/reference/dispatch_skills.json (mới) — DoD: mỗi loại nguy hiểm trong enums có một dòng; Vai A duyệt trong pull request. Cập nhật 12/12 (Minh): bản nháp data/reference/dispatch_skills.json ở PR #103 (ad785e3); quy tắc theo tổ hợp nguy hiểm vì tin sạt lở có người kẹt được trích ra mac_ket cùng sat_lo, nên chỉ nuoc_dang đi cùng mac_ket mới đòi ca nô; approved_by còn trống nên bộ giải chạy như GĐ0 tới khi Vai A duyệt — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: `data/reference/dispatch_skills.json` (`approved_by` vai_a, `approved_on` 2026-12-19); `backend/tests/test_dispatch_skills.py::test_shipped_table_is_approved_and_uses_known_skills`
- [x] T026 [US4] [GĐ1] [Vai B] [~2h] Truyền kỹ năng cho đội và việc trong bộ giải theo bảng ánh xạ; lý do "thiếu đội đủ kỹ năng" — backend/src/cuunan/dispatch/skills.py (mới) — DoD: test_deep_water_needs_boat và test_landslide_needs_landslide_skill xanh. Cập nhật 12/12 (Minh): làm ở PR #103 (ad785e3): backend/src/cuunan/dispatch/skills.py, lý do THIEU_KY_NANG, ưu tiên sơ cấp cứu không bao giờ làm sự vụ mất đội (thử tắt bước nới thì kiểm thử đỏ); PLAN:DE_XUAT ghi skills_table; T023 phần kỹ năng xanh; đánh [x] khi gộp — bằng chứng: backend/src/cuunan/dispatch/skills.py (ad785e3, có trên feat/khung-du-an); `backend/tests/test_dispatch_skills.py`; xanh trên CI của PR #152 (a24aca6)
- [x] T027 [US4] [GĐ1] [Vai B] [~2h] Tách sự vụ vượt sức chứa thành nhiều lệnh sau khi mọi P1 đã có đội — backend/src/cuunan/dispatch/solver.py — DoD: test_large_household_split_across_teams xanh; T006 vẫn xanh. Cập nhật 12/12 (Minh): chưa làm, cần nhóm chốt thiết kế trước. Một sự vụ nhiều lệnh đụng tới Incident.assigned_team_id (một đội), luồng duyệt và đổi đội (khóa theo incident_id), luồng đội bấm Nhận/Đã an toàn (đội nào được báo, khi nào đội được nhả) và màn điều động của Vai D (hai dòng cùng một sự vụ). Đề xuất: giữ một lệnh chính cho máy trạng thái, các lệnh phụ ghi people_carried và đội hỗ trợ ở danh sách riêng; đổi đội cho sự vụ đã tách bị từ chối ở GĐ1; hỏi ở PR #103 — Cập nhật 18/12 (Claude, Minh chưa rà): Vai A duyệt 18/12/2026 "lệnh chính + đội hỗ trợ". Làm ở nhánh `feat/f14-doi-ho-tro`: `solver._support` chạy sau khi bộ giải giao xong (P1 có đội trước), `DispatchPlan.support_assignments`, `Assignment.people_carried`, `Incident.support_team_ids`; đội hỗ trợ được giữ, giao và nhả cùng lệnh chính; đổi đội cho sự vụ đã tách bị từ chối. Kiểm thử đỏ trước ở commit dbe05a1; hai lưới an toàn (đội để dành cho P1 thiếu đội, đội đã báo không tới được) đã kiểm bằng cố ý gỡ. — bằng chứng: backend/tests/test_dispatch_skills.py::test_large_household_split_across_teams; backend/tests/test_dispatch_split.py::test_approving_a_split_incident_sends_every_team; backend/tests/test_dispatch_split.py::test_swapping_the_team_of_a_split_incident_is_refused
- [x] T028 [US4] [GĐ1] [Vai D] [~3h] Dựng bảng thời gian di chuyển theo đường cho khu vực S1 từ dữ liệu đường mở bằng công cụ chạy một lần ngoài sản phẩm; lưu kèm phiên bản, nguồn và giấy phép dữ liệu — data/reference/travel_time/README.md (mới) — DoD: bảng phủ mọi căn cứ đội và mọi tọa độ trong nhãn S1; giấy phép dữ liệu ghi trong README và docs/KHAI-BAO-SU-DUNG-AI.md — bằng chứng: data/reference/travel_time/travel_times.json, data/tools/build_travel_times.py; backend/tests/test_road_data.py::test_the_travel_table_covers_s1_and_matches_the_road_files (Claude, Minh chưa rà)
- [x] T029 [US4] [GĐ1] [Vai B] [~2h] Nạp bảng thời gian theo đường trong bộ giải, ghi tên nguồn và phiên bản vào phương án, quay về ước lượng cho điểm thiếu — backend/src/cuunan/dispatch/matrix.py (mới) — DoD: T024 xanh; nhãn trên màn điều động đổi theo nguồn. Cập nhật 12/12 (Minh): làm ở PR #103 (b3d84fa): backend/src/cuunan/dispatch/matrix.py, DispatchPlan.travel_time_source, PLAN:DE_XUAT ghi travel_time_source, nhãn có +uoc-luong khi điểm hay phương tiện ngoài bảng; định dạng bảng ghi trong docstring để T028 theo hoặc sửa; chưa có bảng S1 nên phương án như cũ; T024 xanh; đánh [x] khi gộp — bằng chứng: backend/src/cuunan/dispatch/matrix.py (b3d84fa, có trên feat/khung-du-an); `backend/tests/test_dispatch_matrix.py`; xanh trên CI của PR #152 (a24aca6)

**Điểm dừng**: User Story 4 chạy và kiểm thử được độc lập.

---

## Phase 7: User Story 5 — Lời diễn giải phương án cho người chỉ huy [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: lời diễn giải tiếng Việt cho phương án, không bao giờ đổi được lệnh, có mẫu dự phòng.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_dispatch_explain.py -q`; ca promptfoo `eval/cases/dien-giai-dieu-dong.yaml`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T030 [P] [US5] [GĐ1] [Vai C] [~1.5h] Viết kiểm thử AC-F14-17 (lời diễn giải hỏng hoặc bịa mã không đổi lệnh, bị thay bằng mẫu) và AC-F14-18 (OFFLINE không có mô hình dùng mẫu nhãn rules), cùng ca lời nhắc gửi mô hình đám mây không chứa dữ liệu cá nhân — backend/tests/test_dispatch_explain.py (mới) — DoD: test_explanation_cannot_change_assignments, test_offline_uses_rules_template và test_cloud_prompt_has_no_pii đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đỏ trước khi có mã (chưa có mô-đun), sau đó 32 lời hỏng đều bị thay bằng mẫu — bằng chứng: `backend/tests/test_dispatch_explain.py`
- [x] T031 [P] [US5] [GĐ1] [Vai C] [~1h] Viết ca đánh giá lời diễn giải (trích đúng mã, không bịa đội, không chứa dữ liệu cá nhân) — eval/cases/dien-giai-dieu-dong.yaml (mới) — DoD: ít nhất 5 ca, gồm ca bia-doi — Cập nhật 24/12 (Claude, Minh chưa rà): 8 ca chạy trong pytest ở lượt không có mô hình, gồm ca bia-doi; cập nhật 30/12 (Luân, commit `476823ef`): chạy `eval/dispatch-explain.yaml` với `qwen3:1.7b` đạt 26/26 (13/13 lượt `quy-tac` và 13/13 lượt `ollama` đạt ràng buộc cứng; cả 13/13 lượt `qwen3:1.7b` bị cổng chặn lỗi `citation_mismatch` và rơi an toàn về văn mẫu `rules`, 0 lệnh bị đổi; biên bản ở `eval/README.md`) — bằng chứng: `eval/cases/dien-giai-dieu-dong.yaml`, `backend/tests/test_dispatch_explain.py`, `eval/README.md`

### Cài đặt

- [x] T032 [US5] [GĐ1] [Vai C] [~2h] Diễn giải theo mẫu và diễn giải bằng mô hình ngôn ngữ qua schema và kiểm nghĩa (chỉ trích mã có trong phương án), gắn nhãn nguồn; gọi mô hình ngoài khóa kho dữ liệu (đề xuất điều động hiện giữ khóa suốt lúc chạy luồng) — backend/src/cuunan/dispatch/explain.py (mới) — DoD: test_explanation_cannot_change_assignments xanh; ca T031 qua; lệnh đề xuất không giữ khóa kho trong lúc chờ mô hình — Cập nhật 24/12 (Claude, Minh chưa rà): câu theo mẫu có ngay cùng phương án; mô hình (nếu cấu hình) được hỏi sau khi nhả khóa kho — bằng chứng: `backend/src/cuunan/dispatch/explain.py`, `backend/tests/test_dispatch_explain.py`
- [x] T033 [US5] [GĐ1] [Vai C] [~1h] Che dữ liệu cá nhân và qua POL-003 trước khi gửi lời nhắc lên mô hình đám mây (bộ che hiện chưa bắt số cố định và họ tên, F06 và F18 sửa; lời nhắc chỉ dùng mã và nhãn nhóm); quá thời gian thì dùng mẫu — backend/src/cuunan/dispatch/explain.py — DoD: test_offline_uses_rules_template và test_cloud_prompt_has_no_pii xanh — Cập nhật 24/12 (Claude, Minh chưa rà): lời nhắc chỉ có mã, mức, số người, phút, lý do; OFFLINE không gọi mô hình ngoài máy, POL-003 chặn thì không gửi — bằng chứng: `backend/tests/test_dispatch_explain.py`
- [x] T034 [US5] [GĐ1] [Vai D] [~1h] Hiện lời diễn giải và nhãn nguồn bên cạnh bảng lệnh — web/src/components/console/dispatch-view.tsx — DoD: ca diễn giải của web/e2e/dispatch.spec.ts xanh — bằng chứng: `web/e2e/dispatch.spec.ts` ca diễn giải AC-F14-17 (máy chủ thật, 02/01/2027)

**Điểm dừng**: User Story 5 chạy và kiểm thử được độc lập.

---

## Phase 8: User Story 6 — Leo thang lên cấp trên và chuyển đúng nơi tiếp nhận [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: người chỉ huy leo thang (lệnh trả về hàng chờ thuộc F13); bàn trực có thẻ chuyển giao cho 115, 114, 113 mà hệ thống
không tự gọi.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_dispatch_escalation.py tests/test_dispatch_handover.py -q`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T035 [P] [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F14-19 (người chỉ huy leo thang; sự vụ được trả về hàng chờ có mặt ở lần đề xuất kế tiếp; hệ thống và trực xã bị chặn) — backend/tests/test_dispatch_escalation.py (mới) — DoD: test_commander_escalates_and_returned_incident_reproposed và test_system_cannot_escalate đỏ. Cập nhật 11/12 (Minh): hành vi đã có ở a43f5ef (F01 T038, chuỗi PR #82 → #91) với tên khác: test_escalation.py::test_commander_escalates_and_returns_the_incident_to_the_commune_queue (sự vụ trả về có mặt ở lần đề xuất kế tiếp), test_p1_no_team.py::test_system_never_escalates_on_its_own, test_escalation.py::test_only_the_commander_returns_an_escalation_to_the_queue (trực xã bị chặn); không viết trùng; đánh [x] khi #82 gộp — bằng chứng: hành vi dưới tên khác: `backend/tests/test_escalation.py::test_commander_escalates_and_returns_the_incident_to_the_commune_queue`, `backend/tests/test_escalation.py::test_only_the_commander_returns_an_escalation_to_the_queue`, `backend/tests/test_p1_no_team.py::test_system_never_escalates_on_its_own` (a43f5ef, có trên feat/khung-du-an); xanh trên CI của PR #152 (a24aca6)
- [x] T036 [P] [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F14-20 (thẻ chuyển giao đủ trường, không tự gọi, ghi nhật ký khi người bấm Đã chuyển) — backend/tests/test_dispatch_handover.py (mới) — DoD: test_handover_card_never_auto_calls đỏ. Cập nhật 11/12 (Minh): backend/tests/test_dispatch_handover.py, đỏ ở 2aae8f2 (9 ca); PR #103, đánh [x] khi gộp — bằng chứng: `backend/tests/test_dispatch_handover.py::test_handover_card_never_auto_calls`, đỏ ở 2aae8f2, commit có trên feat/khung-du-an; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T037 [US6] [GĐ1] [Vai B] [~1.5h] Thao tác Đề nghị cấp trên hỗ trợ cho người chỉ huy; bước đề xuất xét lại sự vụ do lệnh của F13 trả về hàng chờ — backend/src/cuunan/service/center.py — DoD: T035 xanh. Cập nhật 11/12 (Minh): thao tác leo thang và xét lại sự vụ trả về đã có ở a43f5ef (F01 T036–T038, POST /api/incidents/{id}/escalate và /return-to-queue); xem T035; đánh [x] khi #82 gộp — bằng chứng: POST /api/incidents/{id}/escalate và /return-to-queue (a43f5ef, có trên feat/khung-du-an); kiểm thử của T035 xanh; xanh trên CI của PR #152 (a24aca6)
- [x] T038 [US6] [GĐ1] [Vai A] [~1h] Duyệt bảng chuyển đúng nơi (115, 114, 113, UBND xã) theo issue #13 mục 6.5 — data/reference/handover_targets.json (mới) — DoD: bảng có loại nhu cầu, nơi nhận, số gọi tổng hợp; Vai A duyệt trong pull request. Cập nhật 11/12 (Minh): bản nháp data/reference/handover_targets.json ở PR #103 (426845a) theo issue #13 mục 6.5; approved_by còn trống nên tính năng tắt cho tới khi Vai A duyệt trong PR — Cập nhật 24/12 (Claude, Minh chưa rà): bảng đã có loại nhu cầu, nơi nhận, số gọi tổng hợp và ghi Vai A duyệt ngày 19/12/2026, thay cho câu "còn trống" ở trên — bằng chứng: data/reference/handover_targets.json (approved_by, approved_on)
- [x] T039 [US6] [GĐ1] [Vai B] [~2h] Gợi ý nơi tiếp nhận và lập thẻ chuyển giao; ghi nhật ký HANDOVER khi người bấm Đã chuyển — backend/src/cuunan/dispatch/handover.py (mới) — DoD: T036 xanh. Cập nhật 11/12 (Minh): làm ở PR #103 (426845a): backend/src/cuunan/dispatch/handover.py, GET/POST /api/incidents/{id}/handover (truc_xa, chi_huy); xem thẻ không gửi, không gọi, không ghi; bấm Đã chuyển ghi một HANDOVER; 114, 113 chỉ người chọn vì lược đồ trích xuất chưa có cháy, sập nhà, an ninh (R-04); T036 xanh — bằng chứng: backend/tests/test_dispatch_handover.py::test_handover_card_never_auto_calls; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T040 [US6] [GĐ1] [Vai D] [~3h] Nút leo thang và thẻ chuyển giao có nút gọi trên màn điều động — web/src/components/console/dispatch-view.tsx — DoD: ca leo thang và chuyển giao của web/e2e/dispatch.spec.ts xanh — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/dispatch.spec.ts`: gửi sai sự vụ thì bước leo thang đỏ, ghi sai nơi nhận thì bước chuyển giao đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

**Điểm dừng**: User Story 6 chạy và kiểm thử được độc lập.

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T041 [GĐ0] [Vai A] [~0.5h] Khai báo dùng AI cho phần sửa bộ giải, màn điều động và spec F14 của GĐ0 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F14, không thêm phụ thuộc mới — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F14 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T042 [GĐ0] [Vai E] [~0.5h] Chạy kiểm chứng quickstart ở chế độ OFFLINE và cập nhật mục Hiện trạng của spec — specs/014-dispatch-proposal/quickstart.md — DoD: các bước GĐ0 cho kết quả mong đợi; Hiện trạng ghi kiểm thử đã xanh — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: lần chạy ngày 25/12 trong quickstart.md, bước 3 tới 5 nay có phần màn hình
- [x] T043 [GĐ1] [Vai E] [~2h] Đo thời gian giải với 200 sự vụ và 50 đội tổng hợp, ghi số đo — backend/tests/test_dispatch_perf.py (mới) — DoD: số đo ghi vào plan.md; chỉ bỏ nhãn [Mục tiêu] khi đã đo — Cập nhật 24/12 (Claude, Minh chưa rà): đã đo; sau khi đổi bộ giải thì 200 sự vụ và 50 đội mất dưới 10 giây trên máy phát triển, chưa đo trên laptop demo nên nhãn [Mục tiêu] được giữ — bằng chứng: `specs/014-dispatch-proposal/plan.md` mục "Số đo thời gian giải", `backend/tests/test_dispatch_perf.py`
- [x] T044 [GĐ1] [Vai B] [~0.5h] Ghi chú vào ADR-0004 việc đổi sang ưu tiên theo bậc và nguồn thời gian di chuyển thực tế của GĐ0 — docs/adr/0004-vroom-cho-mvp-valhalla-ortools-sau.md — DoD: Vai A duyệt — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: docs/adr/0004-vroom-cho-mvp-valhalla-ortools-sau.md mục "Ghi chú triển khai", Vai A duyệt 19/12/2026
- [x] T045 [GĐ1] [Vai A] [~0.5h] Khai báo dùng AI và nguồn dữ liệu đường cho GĐ1 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho bảng thời gian và lời diễn giải — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng 13 việc còn mở, 10,75 giờ: Vai B 3,75h, Vai E 5h, Vai D 1,5h, Vai A 0,5h (T012 đã xong ngày 10/12; lời báo
trên PR #8 tách thành T046). Lỗi an toàn
làm trước: kiểm thử đỏ rồi sửa ưu tiên theo bậc, chặn ngoài địa bàn, cắt số người; sau đó mới đến kiểm thử khóa hành vi
và nhãn.

- T006 · Vai E · ~1.5h · kiểm thử nhiều P2 không thắng một P1, P1 tin cậy thấp, 10 sự vụ 4 đội
- T007 · Vai E · ~1h · kiểm thử ngoài địa bàn, ngoài tầm với, lý do chưa có đội, vượt sức chứa
- T008 · Vai E · ~1h · kiểm thử tin không dấu qua trung tâm, một đội cho P1 và hai P2
- T009 · Vai B · ~1.5h · ưu tiên theo bậc trong bộ giải (lỗi an toàn)
- T010 · Vai B · ~1h · chặn ngoài địa bàn và ngoài tầm với, lý do chưa có đội
- T011 · Vai B · ~0.5h · cảnh báo vượt sức chứa thay cho cắt im lặng
- T013 · Vai B · ~0.5h · xác nhận bản sửa thôi tự leo thang, ghi lý do vào nhật ký
- T046 · Vai B · ~0.25h · báo chủ spec F15 trên PR #8 về bản sửa đội rảnh của T012
- T016 · Vai E · ~1h · kiểm thử khóa hành vi chặn duyệt, gửi lặp, nguồn thời gian
- T014 · Vai D · ~1h · màn điều động hiện đầy đủ cảnh báo thiếu đội, lý do, vượt sức chứa
- T017 · Vai D · ~0.5h · sửa nhãn "ma trận tính sẵn"
- T041 · Vai A · ~0.5h · khai báo AI
- T042 · Vai E · ~0.5h · quickstart OFFLINE, cập nhật Hiện trạng

Nếu trễ, cắt phần gửi lặp của T016 (T012, mục cắt đầu tiên trước đây, đã xong).
Không cắt T006, T007, T009, T010, T017.

### GĐ1 (13/12 → 07/01)

Việc chuyển từ GĐ0 sang GĐ1 và lý do:
- User Story 3 (đổi đội trước khi duyệt, AC-F14-03, AC-F14-13): luồng demo 12/12 chỉ cần nút duyệt từng lệnh, đã có;
  đổi đội là bước 5 của luồng demo Chung kết. Giờ của Vai B và Vai D trước đóng băng dành cho lỗi an toàn.
- Kiểm thử giao diện màn điều động (T019): cần chạy máy chủ và trình duyệt; GĐ0 kiểm tay theo quickstart.
- Bảng thời gian theo đường (T028, T029): lúc chuyển chưa có dữ liệu đường đã dựng cho khu vực; GĐ0 chỉ sửa nhãn cho đúng.
  Cả hai việc đã xong ở GĐ1 (`data/reference/travel_time/README.md`).
- Đo 200 sự vụ và 50 đội (T043): mục tiêu của ADR-0004 dành cho Chung kết.

- T018 · Vai E · ~1.5h · kiểm thử đổi đội, đội bận, giữ chỗ đội
- T019 · Vai E · ~1h · kiểm thử giao diện màn điều động
- T020 · Vai B · ~2h · đổi đội trong quyết định phương án
- T021 · Vai B · ~1.5h · giữ chỗ đội giữa các phương án
- T022 · Vai D · ~3h · giao diện đổi đội
- T023 · Vai E · ~1.5h · kiểm thử kỹ năng và tách hộ đông người
- T024 · Vai E · ~1h · kiểm thử bảng thời gian theo đường
- T025 · Vai B · ~1h · bảng ánh xạ kỹ năng cho Vai A duyệt
- T026 · Vai B · ~2h · kỹ năng trong bộ giải
- T027 · Vai B · ~2h · tách sự vụ vượt sức chứa
- T028 · Vai D · ~3h · dựng bảng thời gian theo đường cho S1
- T029 · Vai B · ~2h · nạp bảng thời gian, ghi phiên bản
- T030 · Vai C · ~1.5h · kiểm thử lời diễn giải
- T031 · Vai C · ~1h · ca đánh giá lời diễn giải
- T032 · Vai C · ~2h · lời diễn giải theo mẫu và bằng mô hình
- T033 · Vai C · ~1h · che dữ liệu cá nhân, quá giờ dùng mẫu
- T034 · Vai D · ~1h · hiện lời diễn giải và nhãn nguồn
- T035 · Vai E · ~1h · kiểm thử leo thang và đề xuất lại
- T036 · Vai E · ~1h · kiểm thử thẻ chuyển giao
- T037 · Vai B · ~1.5h · thao tác leo thang, xét lại sự vụ trả về
- T038 · Vai A · ~1h · duyệt bảng chuyển đúng nơi
- T039 · Vai B · ~2h · thẻ chuyển giao và nhật ký
- T040 · Vai D · ~3h · giao diện leo thang và chuyển giao
- T043 · Vai E · ~2h · đo 200 sự vụ, 50 đội
- T044 · Vai B · ~0.5h · ghi chú ADR-0004
- T045 · Vai A · ~0.5h · khai báo AI GĐ1

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F14-01 | `backend/tests/test_dispatch.py::test_ten_incidents_four_teams_p1_first_within_budget`; `backend/tests/test_dispatch.py::test_vroom_serves_all_when_capacity_allows`; `backend/tests/test_dispatch_arrival.py::test_p1_orders_do_not_depend_on_p2` | T006, T009 |
| AC-F14-02 | `backend/tests/test_center_flow.py::test_full_rescue_flow`; `backend/tests/test_dispatch_approval.py::test_blocked_approval_has_no_side_effect` | T015, T016 |
| AC-F14-03 | `backend/tests/test_dispatch_edit.py::test_commander_swaps_team_then_approves`; `web/e2e/dispatch.spec.ts` | T018, T019, T020, T022 |
| AC-F14-04 | `backend/tests/test_dispatch_area.py::test_p1_without_team_listed_with_reason` | T007, T010, T013, T014 |
| AC-F14-05 | `backend/tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1` | T006, T009 |
| AC-F14-06 | `backend/tests/test_dispatch_area.py::test_out_of_area_incident_never_assigned`; `backend/tests/test_dispatch_area.py::test_beyond_reach_incident_never_assigned` | T007, T010 |
| AC-F14-07 | `backend/tests/test_center_flow.py::test_field_input_p1_gets_the_only_team` | T008, T009 |
| AC-F14-08 | `backend/tests/test_dispatch.py::test_low_credibility_p1_still_first` | T006 |
| AC-F14-09 | `test_team_busy.py::test_team_stays_busy_until_its_last_task_is_done`, `test_team_busy.py::test_unreachable_task_frees_the_team_only_when_nothing_else_is_assigned` (trên `feat/khung-du-an` từ 756a361); `backend/tests/test_center_flow.py::test_full_rescue_flow` (đội một việc vẫn rảnh lại) | T012 |
| AC-F14-10 | `backend/tests/test_dispatch_area.py::test_over_capacity_flagged_not_truncated` | T007, T011, T014 |
| AC-F14-11 | `backend/tests/test_dispatch_approval.py::test_plan_decided_twice_assigns_once` | T016 |
| AC-F14-12 | `backend/tests/test_dispatch_approval.py::test_plan_records_estimated_travel_time_source`; `web/e2e/dispatch.spec.ts` | T016, T017, T019 |
| AC-F14-13 | `backend/tests/test_dispatch_edit.py::test_swap_to_busy_or_reserved_team_rejected`; `backend/tests/test_dispatch_edit.py::test_reserved_team_not_reproposed` | T018, T021 |
| AC-F14-14 | `backend/tests/test_dispatch_skills.py::test_deep_water_needs_boat`; `backend/tests/test_dispatch_skills.py::test_landslide_needs_landslide_skill` | T023, T025, T026 |
| AC-F14-15 | `backend/tests/test_dispatch_skills.py::test_large_household_split_across_teams` | T023, T027 |
| AC-F14-16 | `backend/tests/test_dispatch_matrix.py::test_road_table_used_and_versioned`; `backend/tests/test_dispatch_matrix.py::test_missing_point_falls_back_to_estimate` | T024, T028, T029 |
| AC-F14-17 | `backend/tests/test_dispatch_explain.py::test_explanation_cannot_change_assignments`; `eval/cases/dien-giai-dieu-dong.yaml#bia-doi` | T030, T031, T032, T034 |
| AC-F14-18 | `backend/tests/test_dispatch_explain.py::test_offline_uses_rules_template` | T030, T033 |
| AC-F14-19 | `backend/tests/test_escalation.py::test_commander_escalates_and_returns_the_incident_to_the_commune_queue`; `web/e2e/dispatch.spec.ts` | T035, T037, T040 |
| AC-F14-20 | `backend/tests/test_dispatch_handover.py::test_handover_card_never_auto_calls` | T036, T038, T039, T040 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: đã xong ở commit f79e2cc.
- **User Story 1**: T009 cần T006 đỏ; T010, T011 cần T007 đỏ; T013 cần T008 đỏ. T012 đã xong
  (bằng chứng ở dòng việc); T046 sau T012. T013 chờ bản sửa bước đề xuất
  của F01 gộp trước hoặc cùng lúc; nếu chưa gộp thì T013 chỉ ghi lý do vào nhật ký. T010 dùng vùng hoạt
  động của F01 khi đã có, không thì chỉ dùng ngưỡng tầm với. T014 cần T010 và T011 (trường mới trong phương án).
- **User Story 2**: T016 không chờ ai; T017 độc lập với User Story 1 nhưng cùng tệp với T014, làm nối tiếp.
- **User Story 3**: T020 và T021 cần T018 đỏ; T022 cần T020 và T019. Tin "đã giao đội" sau khi đổi đội dùng câu chữ của
  F16 và luật không hứa giờ đến của F18.
- **User Story 4**: T026 cần T025 đã duyệt; T027 cần T009; T029 cần T028.
- **User Story 5**: T032 cần T030, T031; T033 dùng POL-003 của F18.
- **User Story 6**: T037 cần hai chuyển mới ra khỏi `ESCALATED` của F01 và lệnh trả về hàng chờ của F13 (GĐ1); T039 cần T038 đã duyệt.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
T006, T007, T008 và T016 khác tệp, chạy cùng lúc được (Vai E chia hai người nếu có).
Sau khi T006 và T007 đỏ: T009 (Vai B) và T017 (Vai D) chạy cùng lúc.
GĐ1: T023, T024, T030, T035, T036 khác tệp, chạy cùng lúc được.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự, mỗi việc ≤ 4h, commit nhỏ.
2. Sau 12/12: làm khối GĐ1 theo kế hoạch bốn tuần (báo cáo mục 10.2): tuần 1 User Story 3, tuần 2 User Story 4,
   tuần 3 User Story 5 và 6, tuần 4 đo và hoàn thiện.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Dữ liệu kiểm thử là dữ liệu tổng hợp: số 0900000xxx, thư điện tử @example.com.
- Chạy `python tools/check_specs.py --strict specs/014-dispatch-proposal` trước khi mở pull request.

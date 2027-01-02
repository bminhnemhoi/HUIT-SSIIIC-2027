---
description: "Danh sách việc của F13 — Duyệt, sửa và ghi đè của con người"
---

# Tasks: F13 — Duyệt, sửa và ghi đè của con người

**Đầu vào (Input)**: `specs/013-human-review-override/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải
đỏ trên mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và
giữ hành vi đó khỏi bị phá; kiểm thử ghi "(chờ F01)", "(chờ F02)" xanh khi bản sửa của spec đó vào nhánh.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt".
Việc đã có trong mã ở commit f79e2cc nằm ở Phase 2.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, không phụ thuộc việc chưa xong).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: không có việc chuẩn bị riêng. Kiểm thử mới của F13 gom vào `backend/tests/test_human_review.py` và
`web/e2e/human-review.spec.ts` để không đụng tệp kiểm thử của F01, F02, F18 đang sửa song song. Dùng lại các fixture
`center`, `operator`, `commander`, `team_lead`, `clock` ở `backend/tests/conftest.py` và các tin tổng hợp `MSG_A`,
`RESHARE`, `MSG_B` ở `backend/tests/test_center_flow.py`. Không làm lại phần gợi ý địa chỉ (đang làm — nhánh
feat/goong-geo).

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: các lệnh của người đã có ở commit f79e2cc; mọi story dựa vào đây.

- [x] T001 [GĐ0] [Vai B] [~2h] Lệnh đổi mức qua POL-001, ghi bản ghi đổi mức có mức cũ, mức mới, lý do, mã người và vai trò — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/policy/test_pol_001_p1_downgrade.py::test_human_with_reason_may_downgrade, backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward
- [x] T002 [GĐ0] [Vai B] [~2h] Luồng duyệt có điểm dừng chờ người, chỉ người được duyệt, bác bỏ qua POL-005 — backend/src/cuunan/graph/pipelines.py, backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_review_flow_human_decides, backend/tests/test_center_flow.py::test_review_reject_requires_human
- [x] T003 [GĐ0] [Vai B] [~1h] I6 ở hàm chuyển: tác nhân không phải người không vào được REJECTED — backend/src/cuunan/domain/state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_i6_only_humans_reject, backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case
- [x] T004 [GĐ0] [Vai B] [~1h] Ghi gọi lại thành bằng chứng có mã người gọi, xác nhận, đóng sự vụ an toàn kèm mẫu tin, "sai thông tin" đưa vào hàng chờ duyệt — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_callback_confirms_then_safe_resolves, backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback
- [x] T005 [GĐ0] [Vai B] [~1h] Ghim vị trí gỡ NEED_INFO và ghi bản ghi ghim mang mã người — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info
- [x] T006 [GĐ0] [Vai D] [~3h] Bảng thao tác bốn thẻ Duyệt, Gọi lại, Ghim vị trí, Đổi mức, gửi danh tính demo và hiện 403 chính sách bằng tiếng Việt — web/src/components/console/incident-actions.tsx — bằng chứng: web/src/components/console/incident-actions.tsx:65-119, web/src/lib/api/client.ts (describeError), backend/tests/test_api.py::test_actions_need_identity_and_role

**Điểm dừng**: nền tảng sẵn sàng; các story dưới đây làm song song được theo vai.

---

## Phase 3: User Story 1 — Đổi mức ưu tiên và hạ P1 có lý do [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: hạ P1 luôn có lý do, có mã người trong nhật ký; vai ngoài thẩm quyền không thấy thao tác; lý do không lọt
số điện thoại vào nhật ký; quyết định của người không bị lần xếp lại âm thầm hạ xuống.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k "downgrade or human_p or floor"`

### Kiểm thử (viết trước)

- [x] T007 [P] [US1] [GĐ0] [Vai E] [~1h] Kiểm hạ P1 ở mức lệnh và qua API: lý do rỗng hoặc toàn khoảng trắng bị từ chối (POL-001, 403 kèm mã luật, mức vẫn P1, không có bản ghi đổi mức); lý do không dấu được nhận, đúng một bản ghi đổi mức mang mã "truc-xa-b" và vai trò truc_xa (khóa hành vi) — backend/tests/test_human_review.py (mới), backend/tests/test_api.py — DoD: test_downgrade_p1_without_reason_is_refused, test_downgrade_p1_with_reason_logs_human_actor, test_priority_blank_reason_returns_policy_403 xanh — bằng chứng: backend/tests/test_human_review.py::test_downgrade_p1_without_reason_is_refused, backend/tests/test_human_review.py::test_downgrade_p1_with_reason_logs_human_actor, backend/tests/test_human_review.py::test_priority_blank_reason_returns_policy_403; commit 5ec3a2f, PR #109, chưa gộp
- [x] T008 [P] [US1] [GĐ0] [Vai D] [~0.5h] Kiểm giữ quyết định của người: P1 do người đặt giữ nguyên khi lần xếp lại cho mức thấp hơn; P2 do người đặt được nâng P1 kèm ghi chú "Nâng lên P1 do tin mới" khi tin mới có dấu hiệu tính mạng mới (khóa hành vi) — backend/tests/test_human_review.py — DoD: test_human_p1_kept_on_lower_retriage, test_human_p2_raised_with_note_on_new_life_sign xanh; không sửa test_human_cannot_be_silently_overridden_downward — bằng chứng: backend/tests/test_human_review.py::test_human_p1_kept_on_lower_retriage (backend/tests/test_human_review.py:77), backend/tests/test_human_review.py::test_human_p2_raised_with_note_on_new_life_sign (backend/tests/test_human_review.py:98), không xfail, xanh trong CI ở d2cbf13; thân test_center_flow.py::test_human_cannot_be_silently_overridden_downward giống hệt f79e2cc (commit a06847b chỉ sửa test_human_review.py); gộp ở #50 bf15af0, vào feat/khung-du-an qua #31 6d3957b
- [x] T009 [P] [US1] [GĐ0] [Vai D] [~0.5h] Kiểm phía người của sàn P1: sau tình huống giữ sàn của F01, lý do hiện "hệ thống đề xuất hạ mức, chờ người quyết"; người hạ có lý do tạo đúng một bản ghi đổi mức mang mã người; không có bản ghi hệ thống hạ P1 (chờ F01) — backend/tests/test_human_review.py — DoD: test_floor_hold_then_human_downgrade xanh khi hàm giữ sàn của F01 vào nhánh; nếu F01 trễ quá 16:00 11/12 thì đánh dấu xfail có lý do, không xóa — bằng chứng: backend/tests/test_human_review.py::test_floor_hold_then_human_downgrade (backend/tests/test_human_review.py:117), chạy thường, xanh trong CI ở d2cbf13; xfail bỏ ở merge commit 4c28710 sau khi câu giữ sàn P1_HOLD_VI của F01 vào nhánh (backend/src/cuunan/service/center.py:203, #46 756a361); gộp ở #50 bf15af0, vào feat/khung-du-an qua #31 6d3957b
- [x] T010 [P] [US1] [GĐ1] [Vai D] [~0.5h] Kiểm đầu–cuối: lý do hạ P1 có "0900000123" thì không bản ghi nhật ký nào chứa chuỗi đó (chờ F02) — backend/tests/test_human_review.py — DoD: test_reason_phone_not_in_ledger xanh sau khi hàm che chữ tự do của F02 vào nhánh — bằng chứng: backend/tests/test_human_review.py::test_reason_phone_not_in_ledger; commit 3af8c61, PR #109, chưa gộp
- [x] T011 [P] [US1] [GĐ0] [Vai D] [~1h] Kiểm giao diện: vai đội trưởng không thấy thẻ "Đổi mức", "Duyệt"; ô lý do có lời nhắc "Không ghi họ tên, số điện thoại"; lý do toàn khoảng trắng thì nút gửi bị tắt (đỏ) — web/e2e/human-review.spec.ts (mới) — DoD: bỏ qua có thông báo khi máy chủ không chạy (như smoke.spec.ts); xanh sau T013 khi máy chủ chạy — bằng chứng: web/e2e/human-review.spec.ts::"Đội trưởng chỉ xem: không có thẻ nào, vì máy chủ từ chối cả bốn thao tác", ::"Người trực thấy lời nhắc dữ liệu cá nhân; lý do toàn khoảng trắng thì không gửi được", ::"Người chỉ huy thấy thẻ Đổi mức"; beforeEach bỏ qua có thông báo khi máy chủ không chạy; commit 9cb2deb, PR #49, chưa gộp
- [x] T012 [P] [US1] [GĐ1] [Vai E] [~0.5h] Kiểm mức P2 do người đặt được giữ khi tin mới gộp vào không có dấu hiệu tính mạng mới (đỏ) — backend/tests/test_human_review.py — DoD: test_human_p2_kept_without_new_life_sign đỏ trên mã hiện tại, xanh sau T014 — bằng chứng: backend/tests/test_human_review.py::test_human_p2_kept_without_new_life_sign; commit bf82884, PR #109, chưa gộp; đỏ ở bản nền 2739e22

### Cài đặt

- [x] T013 [US1] [GĐ0] [Vai D] [~1h] Ẩn thẻ "Đổi mức" và "Duyệt" với vai ngoài truc_xa, chi_huy; thêm lời nhắc "Không ghi họ tên, số điện thoại" dưới ô lý do của "Đổi mức" và "Duyệt" — web/src/components/console/incident-actions.tsx — DoD: T011 xanh; pnpm lint và pnpm typecheck sạch; vai đội trưởng không thấy thẻ nào, vì máy chủ từ chối cả bốn thao tác (sửa 15/12/2026: quyền incident.review chỉ gồm truc_xa, chi_huy) — bằng chứng: web/e2e/human-review.spec.ts::"Đội trưởng chỉ xem: không có thẻ nào, vì máy chủ từ chối cả bốn thao tác"; backend/src/cuunan/auth/permissions.py:48 (incident.review = truc_xa, chi_huy), backend/src/cuunan/service/center.py:1169 (record_callback đòi incident.review), backend/src/cuunan/service/center.py:1226 (ghim vị trí đòi incident.review); commit 9cb2deb, PR #49, chưa gộp
- [x] T014 [US1] [GĐ1] [Vai B] [~2h] Lưu tập luật tính mạng lúc người quyết; lần xếp lại chỉ nâng mức của người lên P1 khi có luật tính mạng mới — backend/src/cuunan/service/center.py — DoD: T012 xanh; T008 và test_center_flow.py vẫn xanh; làm sau hàm giữ sàn P1 của F01 (cùng hàm _retriage) — bằng chứng: backend/tests/test_human_review.py::test_human_p2_kept_without_new_life_sign, backend/tests/test_human_review.py::test_human_p1_kept_on_lower_retriage, backend/tests/test_human_review.py::test_human_p2_raised_with_note_on_new_life_sign; commit bf82884, PR #109, chưa gộp

**Điểm dừng**: User Story 1 chạy được và kiểm được độc lập.

---

## Phase 4: User Story 2 — Duyệt hàng chờ và bác bỏ có lý do [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: lý do của người không bao giờ rỗng; ca đã bác bỏ mở lại khi có tin mâu thuẫn; ca đã xếp mức mà sai thông
tin vào được hàng chờ duyệt để bác bỏ.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k "review or rejected or wrong_info"`

### Kiểm thử (viết trước)

- [x] T015 [P] [US2] [GĐ0] [Vai E] [~0.5h] Kiểm lý do toàn khoảng trắng khi bác bỏ hoặc chọn mức bị từ chối và giữ mức "chờ người duyệt" bị từ chối, sự vụ vẫn ở REVIEW, vẫn trong hàng chờ, không có bản ghi mới; lệnh đổi sang đúng mức hiện tại bị từ chối (đỏ) — backend/tests/test_human_review.py — DoD: test_review_blank_reason_refused, test_set_same_priority_refused đỏ trước T018; test_review_keep_pending_level_refused xanh ngay — bằng chứng: backend/tests/test_human_review.py::test_review_blank_reason_refused, backend/tests/test_human_review.py::test_set_same_priority_refused, backend/tests/test_human_review.py::test_review_keep_pending_level_refused; commit 5ec3a2f, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T016 [P] [US2] [GĐ0] [Vai E] [~1h] Kiểm mở lại ca đã bác bỏ: bác bỏ ca chờ duyệt, gộp tin mới cùng hộ còn nguy hiểm thì về TRIAGED với bản ghi STATE:REJECTED->TRIAGED; tin báo "đã an toàn" thì vẫn REJECTED (khóa hành vi) — backend/tests/test_human_review.py — DoD: test_rejected_reopens_on_contradicting_message, test_rejected_stays_on_safe_message xanh; tin dùng số liên lạc tổng hợp 0900000xxx để chắc chắn được gộp — bằng chứng: backend/tests/test_human_review.py::test_rejected_reopens_on_contradicting_message, backend/tests/test_human_review.py::test_rejected_stays_on_safe_message; commit 5ec3a2f, PR #109, chưa gộp
- [x] T017 [P] [US2] [GĐ0] [Vai D] [~0.5h] Kiểm gọi lại "sai thông tin" đưa sự vụ TRIAGED vào hàng chờ duyệt với tác nhân là người, rồi bác bỏ được kèm lý do (khóa hành vi) — backend/tests/test_human_review.py — DoD: test_wrong_info_callback_moves_to_review_then_reject xanh — bằng chứng: backend/tests/test_human_review.py::test_wrong_info_callback_moves_to_review_then_reject; commit 5ec3a2f, PR #109, chưa gộp

### Cài đặt

- [x] T018 [US2] [GĐ0] [Vai B] [~0.5h] Kiểm lý do không rỗng sau khi cắt khoảng trắng trong review và set_priority, đặt sau lời gọi cổng để lý do hạ P1 vẫn trả 403 có mã POL-001; set_priority sang đúng mức hiện tại trả 409 — backend/src/cuunan/service/center.py — DoD: T015 xanh; T007 và test_center_flow.py vẫn xanh; không đổi lược đồ API — bằng chứng: backend/tests/test_human_review.py::test_review_blank_reason_refused, backend/tests/test_human_review.py::test_set_same_priority_refused, backend/tests/test_human_review.py::test_downgrade_p1_without_reason_is_refused; commit 5ec3a2f, PR #109, chưa gộp
- [x] T019 [US2] [GĐ1] [Vai D] [~0.5h] Ghi chú cạnh lựa chọn "Sai thông tin" ở thẻ Gọi lại: "sự vụ sẽ vào hàng chờ duyệt để bác bỏ" — web/src/components/console/incident-actions.tsx — DoD: web/e2e/human-review.spec.ts có ca kiểm ghi chú; lint, typecheck sạch — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/human-review.spec.ts`, ca "tin sai, sua thong tin, tra ve hang cho xa"; hiện ghi chú ở lựa chọn khác thì ca đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

**Điểm dừng**: User Story 2 chạy được và kiểm được độc lập.

---

## Phase 5: User Story 3 — Ghi kết quả gọi lại và ghim vị trí [GĐ0] (Ưu tiên story: Trung bình)

**Mục tiêu**: "không nghe máy không phải tin giả" được khóa bằng kiểm thử; ghim ngoài địa bàn có thông báo rõ.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k unreachable tests/test_center_flow.py -k "callback or pin"`

### Kiểm thử (viết trước)

- [x] T020 [P] [US3] [GĐ0] [Vai D] [~0.5h] Kiểm gọi lại "chưa liên lạc được" trên ca P1 chưa gọi lần nào: mức vẫn P1, độ tin cậy không giảm, trạng thái không đổi, không vào hàng chờ duyệt (khóa hành vi) — backend/tests/test_human_review.py — DoD: test_unreachable_callback_keeps_p1 xanh — bằng chứng: backend/tests/test_human_review.py::test_unreachable_callback_keeps_p1; commit 5ec3a2f, PR #109, chưa gộp
- [x] T021 [P] [US3] [GĐ1] [Vai D] [~0.5h] Kiểm giao diện ghim điểm 21.0285, 105.8542 khi địa bàn là Đắk Lắk: hiện "Điểm nằm ngoài địa bàn: chọn lại", điểm vẫn hiện, sự vụ không đổi — web/e2e/human-review.spec.ts — DoD: xanh khi kiểm tra vùng ở máy chủ của F01 đã vào nhánh — đã viết: web/e2e/human-review.spec.ts::"ghim ngoai dia ban" (:152), test.fail có lý do "chờ F13 T022: báo ghim ngoài địa bàn" (:187); phía máy chủ của F01 đã kiểm trước test.fail: POST /api/incidents/{id}/location trả 409 "Vị trí ngoài địa bàn", mức P1 và vị trí cũ không đổi; bỏ test.fail thì đỏ đúng chỗ ở :197 (chưa có câu "Điểm nằm ngoài địa bàn: chọn lại"); commit 473a089, PR #112, chưa gộp; còn test.fail chờ T022 — còn thiếu: xanh (ca đang test.fail chờ T022) — bằng chứng: 19/12/2026, web/e2e/human-review.spec.ts "ghim ngoai dia ban" xanh

### Cài đặt

- [x] T022 [US3] [GĐ1] [Vai D] [~0.5h] Thẻ Ghim vị trí: khi máy chủ trả 409 vì ngoài địa bàn thì hiện "Điểm nằm ngoài địa bàn: chọn lại" và giữ điểm đã chọn — web/src/components/console/incident-actions.tsx — DoD: T021 xanh; lint, typecheck sạch — bằng chứng: 19/12/2026, web/e2e/human-review.spec.ts "ghim ngoai dia ban" xanh

**Điểm dừng**: User Story 3 chạy được và kiểm được độc lập.

---

## Phase 6: User Story 4 — Sự vụ P1 thiếu đội không thành ngõ cụt [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: ca P1 chưa có đội vẫn trong tay người trực xã. Bản sửa nằm ở F01 (theo tasks của spec F01); phase này chỉ có kiểm thử phía người.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k without_team`

### Kiểm thử (viết trước)

- [x] T023 [US4] [GĐ0] [Vai E] [~0.5h] Kiểm một đội, hai ca P1: sau đề xuất, ca chưa có đội ở TRIAGED và đổi mức có lý do, ghi gọi lại, ghim vị trí trên ca đó đều chạy, mỗi lệnh một bản ghi mang mã người (đỏ, chờ F01) — backend/tests/test_human_review.py — DoD: test_p1_without_team_stays_actionable_by_human đỏ trên mã hiện tại, xanh khi bản sửa bước đề xuất của F01 vào nhánh; nếu bản sửa trễ quá 16:00 11/12 thì đánh dấu xfail có lý do, không xóa. Cập nhật 14/12: ca kiểm thử xanh ở PR #109 nhưng chưa chứng minh được đã đỏ trước bản sửa của F01; chờ người phụ trách quyết — bằng chứng: không chứng minh được đỏ trước bản sửa của F01 (ghi chú 14/12), nên áp quy tắc đánh dấu ngày 17/12; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: P1 chưa có đội bị đưa theo phương án sang PROPOSED (lỗi an toàn 2 cũ), người trực không thao tác được (ở service/center.py) thì `tests/test_human_review.py::test_p1_without_team_stays_actionable_by_human` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

**Điểm dừng**: User Story 4 kiểm được độc lập.

---

## Phase 7: User Story 5 — Đánh giá độc lập trước cho ca có thể là P1 [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: người chọn mức trước khi thấy máy; bất đồng được ghi và thống kê; độ tin cậy kèm độ chính xác nền đã đo.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k "blind or base_accuracy"` và `cd web && pnpm test:e2e blind-first`

### Kiểm thử (viết trước)

- [x] T024 [P] [US5] [GĐ1] [Vai E] [~2h] Kiểm khi bật đánh giá độc lập: danh sách, chi tiết, nhật ký trong chi tiết, sự kiện SSE và payload điểm dừng duyệt của ca có thể là P1 không chứa mức, điểm, lý do của máy trước khi người chọn mức (đỏ) — backend/tests/test_human_review.py — DoD: test_blind_view_hides_system_proposal, test_blind_stream_hides_system_proposal đỏ trước T027 — bằng chứng: backend/tests/test_human_review.py::test_blind_view_hides_system_proposal, backend/tests/test_human_review.py::test_blind_stream_hides_system_proposal; commit 91fa6b8, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T025 [P] [US5] [GĐ1] [Vai E] [~1.5h] Kiểm ghi mức độc lập, mức đề xuất, mức cuối; thống kê bất đồng có cỡ mẫu; thiếu tệp độ chính xác nền thì trả "chưa đo" (đỏ) — backend/tests/test_human_review.py — DoD: test_blind_assessment_logged_and_disagreement_counted, test_base_accuracy_absent_reports_unmeasured đỏ trước T028, T029 — bằng chứng: backend/tests/test_human_review.py::test_blind_assessment_logged_and_disagreement_counted, backend/tests/test_human_review.py::test_base_accuracy_absent_reports_unmeasured; commit 91fa6b8, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T026 [P] [US5] [GĐ1] [Vai E] [~1.5h] Kiểm giao diện: nhóm "Chờ bạn đánh giá" đứng đầu, chọn mức rồi mới hiện đề xuất, bất đồng được tô nổi, dòng độ chính xác nền hoặc "chưa đo" — web/e2e/blind-first.spec.ts (mới) — DoD: xanh sau T030, T031 — đã viết: web/e2e/blind-first.spec.ts::"danh gia doc lap" (:65), test.fail có lý do "chờ F13 T030, T031: giao diện đánh giá độc lập" (:89); phía máy chủ đã kiểm trước test.fail (GET /api/incidents với vai truc_xa trả blind_pending true, priority null), tắt chế độ trong afterEach; bỏ test.fail thì đỏ ở listbox "Danh sách sự vụ" không có "Chờ bạn đánh giá"; commit 473a089, PR #112, chưa gộp; còn test.fail chờ T030, T031 — bằng chứng: 19/12/2026, web/e2e/blind-first.spec.ts xanh trên backend thật, đã bỏ test.fail; commit ce60dac, nhánh feat/giao-dien-chung-ket, chưa gộp

### Cài đặt

- [x] T027 [US5] [GĐ1] [Vai B] [~3h] Hàm chọn ca có thể là P1 và che đề xuất ở incident_view, nhật ký chi tiết, SSE và payload interrupt() khi bật chế độ — backend/src/cuunan/service/blind.py (mới), backend/src/cuunan/service/views.py, backend/src/cuunan/graph/pipelines.py — DoD: T024 xanh; tắt chế độ thì đầu ra giống hệt hiện tại — bằng chứng: backend/tests/test_human_review.py::test_blind_view_hides_system_proposal, backend/tests/test_human_review.py::test_blind_stream_hides_system_proposal, backend/tests/test_human_review.py::test_blind_mode_off_output_unchanged; commit 91fa6b8, PR #109, chưa gộp
- [x] T028 [US5] [GĐ1] [Vai B] [~2h] Lệnh ghi mức độc lập và bản ghi BLIND_ASSESSMENT; điểm cuối thống kê bất đồng tổng hợp — backend/src/cuunan/api/main.py, backend/src/cuunan/service/blind.py — DoD: test_blind_assessment_logged_and_disagreement_counted xanh; pnpm gen:api sinh lại kiểu — bằng chứng: backend/tests/test_human_review.py::test_blind_assessment_logged_and_disagreement_counted; commit 91fa6b8, PR #109, chưa gộp
- [ ] T029 [US5] [GĐ1] [Vai C] [~2h] Xuất độ chính xác nền từ bộ đánh giá trên tập giữ riêng của F24 thành tệp có ngày đo và cỡ mẫu; máy chủ đọc tệp này — eval/results/base_accuracy.json (mới), backend/src/cuunan/service/blind.py — DoD: test_base_accuracy_absent_reports_unmeasured xanh; không dùng số đo trên S1 — Cập nhật 24/12 (Claude, Minh chưa rà): đã có lệnh xuất (eval/base_accuracy.py) và máy chủ chỉ nhận số của tập giữ riêng, đúng bộ luật và mô hình đang chạy; còn mở vì tệp số chỉ có sau lần đo một lần trên tập giữ riêng (eval/PROTOCOL.md mục 2.1), lần đó chưa chạy nên bàn trực đang ghi "chưa đo" — bằng chứng: backend/tests/test_base_accuracy.py — Cập nhật 02/01/2027 (Claude, Minh chưa rà): đã đo, nhưng lần đo chạm điều kiện dừng an toàn nên eval/base_accuracy.py từ chối xuất; bàn trực giữ "chưa đo". Không gỡ chốt này; cần lần đo đạt trên tập mới
- [x] T030 [US5] [GĐ1] [Vai D] [~4h] Giao diện đánh giá độc lập: nhóm đầu hàng đợi, chọn mức trước, hiện đề xuất sau, tô nổi bất đồng, bắt lý do khi giữ mức thấp hơn P1 của máy — web/src/components/console/blind-assessment.tsx (mới), web/src/components/console/queue.tsx — DoD: phần giao diện của T026 xanh; lint, typecheck sạch — bằng chứng: 19/12/2026, T026 xanh, lint 0 lỗi, typecheck sạch; commit ce60dac, nhánh feat/giao-dien-chung-ket, chưa gộp
- [x] T031 [US5] [GĐ1] [Vai D] [~1.5h] Màu độ tin cậy ba bậc và dòng "Độ chính xác nền trên tập đánh giá" hoặc "chưa đo" — web/src/components/console/incident-detail.tsx — DoD: phần độ chính xác nền của T026 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): máy chủ gửi thêm `base_accuracy.notice_vi`; màn hình phải hiện câu này cạnh con số (eval/PROTOCOL.md mục 2.1 điều 3) — Cập nhật 24/12 (Claude, Minh chưa rà): ba bậc luôn kèm chữ, dòng "chưa đo" hiện khi chưa có số; câu `notice_vi` cạnh con số chưa hiện, để cùng lúc đưa kết quả tập giữ riêng vào (Vai D) — bằng chứng: web/src/components/console/incident-detail.tsx, web/test/credibility.test.mjs, web/e2e/blind-first.spec.ts
- [x] T056 [US5] [GĐ1] [Vai B] [~2h] Bật, tắt đánh giá độc lập lúc đang chạy, chỉ áp cho sự vụ tạo sau khi bật — backend/src/cuunan/service/blind.py, backend/src/cuunan/api/routes_blind.py, backend/src/cuunan/auth/permissions.py — DoD: tests/test_blind_switch.py xanh; đầu ra khi chưa từng bật giống hệt trước — bằng chứng: backend/tests/test_blind_switch.py::test_incident_created_before_switch_stays_visible, backend/tests/test_blind_switch.py::test_mode_change_refused_for_other_roles, backend/tests/test_blind_switch.py::test_mode_never_on_output_unchanged (18 ca xanh, uv run pytest -q tests/test_blind_switch.py thoát 0); commit f730713, PR #109, chưa gộp; đỏ ở af4888f

**Điểm dừng**: User Story 5 chạy được và kiểm được độc lập.

---

## Phase 8: User Story 6 — Nút dừng toàn bộ tự động hóa [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: một thao tác dừng mọi đề xuất của máy mà không bỏ tin nào; chỉ người chỉ huy bật lại.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k "kill_switch or resumes"` và `cd web && pnpm test:e2e kill-switch`

### Kiểm thử (viết trước)

- [x] T032 [P] [US6] [GĐ1] [Vai E] [~2h] Kiểm dừng: nhà cung cấp mô hình giả đếm 0 lời gọi, không mức đề xuất, không phương án mới; tin vẫn lưu, có mã phiếu, che số điện thoại, nhận mẫu TIEP_NHAN, có cờ tính mạng theo quy tắc; có bản ghi dừng (đỏ) — backend/tests/test_human_review.py — DoD: test_kill_switch_stops_llm_and_proposals, test_kill_switch_keeps_intake đỏ trước T036 — bằng chứng: backend/tests/test_human_review.py::test_kill_switch_stops_llm_and_proposals, backend/tests/test_human_review.py::test_kill_switch_keeps_intake; commit 408e285, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T033 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm bật lại: truc_xa bị chặn; chi_huy bật lại có lý do; mức do người đặt lúc dừng được giữ; có bản ghi bật lại (đỏ) — backend/tests/test_human_review.py — DoD: test_only_commander_resumes_automation đỏ trước T037, T038 — bằng chứng: backend/tests/test_human_review.py::test_only_commander_resumes_automation; commit 408e285, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T034 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm giao diện: bấm dừng ở một bàn trực thì bàn trực thứ hai hiện "Tự động hóa: ĐÃ DỪNG" trong ≤ 5 giây — web/e2e/kill-switch.spec.ts (mới) — DoD: xanh sau T039 — đã viết: web/e2e/kill-switch.spec.ts::"nhan da dung o ban truc thu hai" (:67, test.fail có lý do "chờ F13 T039: nhãn trạng thái tự động hóa" :88) và ::"bam dung tren giao dien" (:97, test.fail có lý do "chờ F13 T039: nút dừng tự động hóa" :110), hai ngữ cảnh trình duyệt riêng, chặn mạng ngoài, bật lại tự động hóa bằng API trong beforeEach/afterEach; bỏ test.fail thì đỏ đúng chỗ (không có "Tự động hóa: ĐÃ DỪNG", không có nút "Dừng tự động hóa"); commit 473a089, PR #112, chưa gộp; còn test.fail chờ T039 — bằng chứng: 19/12/2026, web/e2e/kill-switch.spec.ts 2 ca xanh trên backend thật; commit ce60dac, nhánh feat/giao-dien-chung-ket, chưa gộp

### Cài đặt

- [x] T035 [US6] [GĐ1] [Vai A] [~0.5h] Chốt phạm vi nút dừng (giả định mặc định ở spec) và ghi quyết định vào mục Giả định — specs/013-human-review-override/spec.md — DoD: mục Giả định ghi "đã chốt ngày …" kèm phạm vi — bằng chứng: specs/013-human-review-override/spec.md mục Giả định, dòng "Phạm vi nút dừng (GĐ1), đã chốt ngày 11/12/2026 (Lâm Tiến, chủ F13, giao Claude chọn; Claude giữ giả định mặc định; Minh chưa xem lại):" kèm nguyên phạm vi; commit trong PR #113, chưa gộp
- [x] T036 [US6] [GĐ1] [Vai B] [~3h] Công tắc tự động hóa trong kho; ba điểm kiểm: trích xuất chỉ dùng quy tắc, xếp mức chỉ gắn cờ tính mạng, đề xuất điều động bỏ qua; bản ghi AUTOMATION_STOP — backend/src/cuunan/service/automation.py (mới), backend/src/cuunan/service/center.py — DoD: T032 xanh; S1 phát lại khi không dừng cho chỉ số như cũ — bằng chứng: backend/tests/test_human_review.py::test_kill_switch_stops_llm_and_proposals, backend/tests/test_human_review.py::test_kill_switch_keeps_intake, cuunan-replay --json giống hệt bản nền 2739e22; commit 408e285, PR #109, chưa gộp
- [x] T037 [US6] [GĐ1] [Vai B] [~1.5h] Điểm cuối dừng, bật lại, đọc trạng thái; luật chặn bật lại với vai ngoài chi_huy (mã luật do F18 cấp); sự kiện SSE automation — backend/src/cuunan/api/main.py — DoD: test_only_commander_resumes_automation xanh phần quyền — bằng chứng: backend/tests/test_human_review.py::test_only_commander_resumes_automation, backend/tests/test_human_review.py::test_automation_api; commit 408e285, PR #109, chưa gộp
- [x] T038 [US6] [GĐ1] [Vai B] [~1h] Khi bật lại, xếp lại các sự vụ tồn đọng mà không ghi đè mức do người đặt; bản ghi AUTOMATION_RESUME — backend/src/cuunan/service/automation.py — DoD: T033 xanh — bằng chứng: backend/tests/test_human_review.py::test_only_commander_resumes_automation, backend/tests/test_human_review.py::test_resume_keeps_human_decision_made_in_review; commit 408e285, PR #109, chưa gộp
- [x] T039 [US6] [GĐ1] [Vai D] [~2h] Nút "Dừng tự động hóa" có ô lý do, nhãn trạng thái ở thanh đầu, hàng đợi thủ công sắp theo giờ đến khi dừng — web/src/components/console/automation-switch.tsx (mới), web/src/components/console/desk-view.tsx — DoD: T034 xanh; lint, typecheck sạch — bằng chứng: 19/12/2026, web/e2e/kill-switch.spec.ts, needs-review.test.mjs xanh

**Điểm dừng**: User Story 6 chạy được và kiểm được độc lập.

---

## Phase 9: User Story 7 — Lối ra của người cho sự vụ đã đề nghị cấp trên hỗ trợ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: sự vụ `ESCALATED` về được hàng chờ xã hoặc đóng được. Hai chuyển trạng thái do F01 thêm.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k escalated`

### Kiểm thử (viết trước)

- [x] T040 [US7] [GĐ1] [Vai E] [~1h] Kiểm người chỉ huy trả ESCALATED về TRIAGED và ca có mặt ở lần đề xuất kế tiếp; gọi lại "đã an toàn" đóng ca; truc_xa và tác nhân hệ thống bị chặn (đỏ) — backend/tests/test_human_review.py — DoD: test_commander_returns_escalated_to_commune_queue, test_operator_cannot_return_escalated đỏ trước T041 — bằng chứng: backend/tests/test_human_review.py::test_commander_returns_escalated_to_commune_queue, backend/tests/test_human_review.py::test_operator_cannot_return_escalated; commit 11bc860, PR #109, chưa gộp; đỏ ở a43f5ef^; hành vi do F01 làm, đã có ở 2739e22

### Cài đặt

- [x] T041 [US7] [GĐ1] [Vai B] [~0.5h] Dùng thao tác trả về hàng chờ và đóng ESCALATED của F01 (T037, T038) cho AC-F13-24; chỉ bổ sung lý do bắt buộc nếu F01 chưa có, không viết lệnh thứ hai — backend/src/cuunan/service/center.py — DoD: T040 xanh trên mã của F01; center.py không có hàm trả về hàng chờ thứ hai — bằng chứng: backend/tests/test_human_review.py::test_commander_returns_escalated_to_commune_queue, backend/tests/test_human_review.py::test_operator_cannot_return_escalated; commit 11bc860, PR #109, chưa gộp
- [x] T042 [US7] [GĐ1] [Vai D] [~1h] Nút "Trả về hàng chờ xã" có ô lý do trên sự vụ ESCALATED, chỉ hiện với chi_huy — web/src/components/console/incident-actions.tsx — DoD: lint, typecheck sạch; kiểm tay theo quickstart.md bước 5 — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/human-review.spec.ts`, ca "tin sai, sua thong tin, tra ve hang cho xa": người chỉ huy trả về kèm lý do, cán bộ trực không thấy nút; mở nút cho cán bộ trực thì ca đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

**Điểm dừng**: User Story 7 chạy được và kiểm được độc lập.

---

## Phase 10: User Story 8 — Sửa trường, tách và gộp sự vụ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: người sửa được kết quả trích xuất và kết quả gộp trùng mà không mất tin gốc và không hạ P1.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k "edit_fields or split or merge"`

### Kiểm thử (viết trước)

- [x] T043 [P] [US8] [GĐ1] [Vai E] [~1.5h] Kiểm sửa số người và nhóm dễ tổn thương: xếp lại theo giá trị mới, tin gốc không đổi, bản ghi có giá trị cũ, mới, lý do, mã người; sự vụ P1 không bị hạ (đỏ) — backend/tests/test_human_review.py — DoD: test_edit_fields_logged_and_p1_kept đỏ trước T045 — bằng chứng: backend/tests/test_human_review.py::test_edit_fields_logged_and_p1_kept; commit cdbea87, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T044 [P] [US8] [GĐ1] [Vai E] [~1h] Kiểm AC-F13-26 và AC-F13-27 trên lệnh tách và gộp tay của F09 (T023, T029): tách ra mã phiếu mới và không tự gộp lại; gộp giữ mức cao hơn và mã phiếu cũ tra cứu ra sự vụ đích (đỏ) — backend/tests/test_human_review.py — DoD: test_split_creates_new_ticket_and_blocks_auto_remerge, test_merge_keeps_higher_priority_and_old_ticket đỏ trước T046, T047 Cập nhật 16/12 (Minh): Vai B viết thay ở PR #125 để T046, T047 có kiểm; mời Vai E rà. — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng mã. Bỏ con trỏ "đã gộp vào" thì ca gộp đỏ. Bỏ lệnh cấm gắn cờ lại cặp đã tách thì ca tách của T044 vẫn xanh, chỉ `test_split_border_pair_is_not_flagged_again` đỏ; ca này được ghi làm bằng chứng cho vế "không tự gộp lại". Bỏ sàn mức khi gộp thì ca gộp của T044 vẫn xanh, vì cả hai tin tự ra P1. Đã viết thêm `test_merge_keeps_a_manually_raised_priority` (gộp một sự vụ do người nâng lên P1); ca này đỏ khi bỏ sàn mức — bằng chứng: backend/tests/test_human_review.py::test_split_creates_new_ticket_and_blocks_auto_remerge; backend/tests/test_center_flow.py::test_split_border_pair_is_not_flagged_again; backend/tests/test_human_review.py::test_merge_keeps_higher_priority_and_old_ticket; backend/tests/test_human_review.py::test_merge_keeps_a_manually_raised_priority

### Cài đặt

- [x] T045 [US8] [GĐ1] [Vai B] [~3h] Lệnh sửa trường số người, nhóm dễ tổn thương, loại nguy hiểm trên sự vụ (không sửa tin gốc), bản ghi EDIT_FIELDS, xếp lại có giữ sàn P1 — backend/src/cuunan/service/center.py, backend/src/cuunan/api/main.py — DoD: T043 xanh — bằng chứng: backend/tests/test_human_review.py::test_edit_fields_logged_and_p1_kept; commit cdbea87, PR #109, chưa gộp
- [x] T046 [US8] [GĐ1] [Vai B] [~0.5h] Nối AC-F13-26 vào lệnh tách của F09 (T023, T024); chỉ bổ sung phần F13 còn thiếu, không viết lệnh tách thứ hai — backend/src/cuunan/service/center.py — DoD: test_split_creates_new_ticket_and_blocks_auto_remerge xanh; test_dedup.py vẫn xanh — bằng chứng: PR #125; lệnh tách của F09 đã đủ AC-F13-26, không thêm lệnh. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T047 [US8] [GĐ1] [Vai B] [~0.5h] Nối AC-F13-27 vào lệnh gộp tay của F09 (T029, T030) theo cách đóng sự vụ bị gộp mà F09 T028 chốt; không viết lệnh gộp thứ hai — backend/src/cuunan/service/center.py — DoD: test_merge_keeps_higher_priority_and_old_ticket xanh Cập nhật 16/12 (Minh): PR #125 thêm Incident.merged_into theo data-model F13; đường đóng theo R6, chờ F09 T028. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: `backend/tests/test_human_review.py::test_merge_keeps_higher_priority_and_old_ticket`; đường đóng theo F09 R6 đã xác nhận 19/12/2026
- [x] T048 [US8] [GĐ1] [Vai D] [~1.5h] Giao diện sửa trường có ô lý do và lời nhắc dữ liệu cá nhân; nút tách và nút gộp dùng của F09 (T025, T031), không làm nút thứ hai — web/src/components/console/incident-actions.tsx — DoD: lint, typecheck sạch; kiểm tay theo quickstart.md bước 5 — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/human-review.spec.ts`, ca "tin sai, sua thong tin, tra ve hang cho xa": sửa số người và nhóm dễ tổn thương, nhật ký đủ giá trị cũ, mới, lý do; bỏ một trường khỏi lời gọi thì ca đỏ. Tách và gộp: `web/e2e/final-rehearsal.spec.ts`, làm hỏng nút xác nhận của từng biểu mẫu thì ca đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

**Điểm dừng**: User Story 8 chạy được và kiểm được độc lập.

---

## Phase 11: User Story 9 — Nhãn có quản trị từ mỗi lần sửa của người [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: mỗi lần sửa của người xuất được thành một nhãn vận hành đã che, tách khỏi tập đóng băng.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_human_review.py -k labels`

### Kiểm thử (viết trước)

- [x] T049 [US9] [GĐ1] [Vai C] [~1h] Kiểm phát lại S1 có thao tác của người rồi xuất nhãn: mỗi lần sửa đúng một dòng, không có họ tên hay số điện thoại, có phiên bản; bộ đánh giá từ chối nạp vào tập đóng băng (đỏ) — backend/tests/test_human_review.py — DoD: test_override_labels_export_masked_and_not_frozen đỏ trước T050 — bằng chứng: backend/tests/test_human_review.py::test_override_labels_export_masked_and_not_frozen; commit b5a27c3, PR #109, chưa gộp; đỏ ở bản nền 2739e22

### Cài đặt

- [x] T050 [US9] [GĐ1] [Vai C] [~2h] Bộ xuất nhãn vận hành từ nhật ký (PRIORITY_OVERRIDE, STATE:REVIEW->REJECTED, EDIT_FIELDS, SPLIT, MERGE) gắn "nhãn vận hành, chưa rà" — backend/src/cuunan/replay/labels.py (mới) — DoD: T049 xanh — bằng chứng: backend/tests/test_human_review.py::test_override_labels_export_masked_and_not_frozen; commit b5a27c3, PR #109, chưa gộp

**Điểm dừng**: User Story 9 chạy được và kiểm được độc lập.

---

## Phase 12: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T051 [GĐ0] [Vai A] [~0.5h] Khai báo AI cho F13 GĐ0: bản nháp spec, plan, tasks và kiểm thử có AI hỗ trợ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F13 ghi công cụ, phần việc, người rà — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md:30; commit trong PR #113, chưa gộp
- [x] T052 [GĐ0] [Vai D] [~0.5h] Chạy quickstart.md bước 1–4 trên máy đủ bộ nhớ, sửa cột Hiện trạng của spec theo kết quả thật — specs/013-human-review-override/quickstart.md — DoD: Hiện trạng ghi commit mới; python tools/check_specs.py --strict specs/013-human-review-override báo 0 lỗi — bằng chứng: specs/013-human-review-override/spec.md mục Hiện trạng (15/12/2026, backend f730713, web 959ccdb), python tools/check_specs.py --strict specs/013-human-review-override 0 lỗi, quickstart bước 1–4 đạt (1829 passed, 20 skipped, 8 xfailed; replay JSON ledger_valid true, ledger_violations 0; ba curl trả 403/200/403; e2e human-review 4 passed); commit trong PR #113, chưa gộp
- [x] T053 [GĐ1] [Vai A] [~0.5h] Khai báo AI cho phần GĐ1 của F13 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho đánh giá độc lập, nút dừng, tách, gộp — Cập nhật 24/12 (Claude, Minh chưa rà): có dòng cho đánh giá độc lập, nút dừng, tách và gộp — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2
- [ ] T054 [GĐ1] [Vai C] [~1.5h] Buổi diễn tập đo SC-004…SC-007 với gợi ý sai cài sẵn; ghi số đo kèm cỡ mẫu, đổi [Mục tiêu] thành [Đã đo: …] khi có — specs/013-human-review-override/quickstart.md — DoD: bảng số đo có ngày, cỡ mẫu, người đo; không công bố số chưa đo
- [x] T055 [GĐ1] [Vai D] [~0.5h] Chạy lại quickstart.md đầy đủ trước đóng băng Chung kết và cập nhật Hiện trạng — specs/013-human-review-override/quickstart.md — DoD: mọi AC của GĐ1 có trạng thái kèm bằng chứng; linter 0 lỗi — bằng chứng: 02/01/2027 (Claude, Minh chưa rà): `specs/013-human-review-override/quickstart.md` mục "Lần chạy 02/01/2027", commit 0915a53c; mục Hiện trạng của spec đã đối chiếu lại, không còn AC "Chưa", AC-F13-20 "Một phần" chờ lần đo một lần. Máy phát triển không rút mạng
- [x] T057 [GĐ1] [Vai D] [~1h] Sửa màn đánh giá độc lập theo góp ý của bốn người thử (Tiến hỏi và ghi lại ngày 02/01/2027, PR #305): ghi nghĩa của từng mức dưới nút; ô lý do hiện ngay khi hai bên khác nhau; bấm giữ mức mà thiếu lý do thì nói thiếu gì, không khóa nút rồi im lặng; có lý do gợi sẵn, bấm là điền vào ô và vẫn phải bấm giữ mức; "Giữ mức của tôi" và "Theo máy" nặng ngang nhau; nói rõ người bấm là người chốt; đầu phiếu ghi "mức của máy, chưa chốt" — web/src/components/console/blind-assessment.tsx, web/src/components/console/incident-detail.tsx — DoD: ca trình duyệt trên máy chủ thật xanh; luật phải có lý do khi hạ P1 (POL-001) không đổi — bằng chứng: `web/e2e/blind-first.spec.ts`, 3/3 đạt trên máy chủ thật ngày 02/01/2027. Chưa thử lại với người thật (T054); câu chữ chờ Minh duyệt

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự theo rủi ro cho buổi demo: lỗi an toàn trước, rồi tiêu chí nguyên văn của danh mục, rồi kiểm thử khóa hành vi.
Tổng 8,5h trên bốn vai. Nếu thiếu người, cắt theo thứ tự T017, T008 (hành vi đã đúng trong mã, chỉ mất lớp khóa), rồi
T011 (khi đó T013 được kiểm tay theo quickstart.md bước 4). Không cắt T023, T015, T018, T013, T051. T009 và T023 không
cắt: nếu bản sửa của F01 trễ thì để xfail có lý do. Việc bị cắt đổi nhãn sang [GĐ1] và chuyển khối.

Khối này KHÔNG có sửa trường (số người, nhóm dễ tổn thương, loại nguy hiểm), tách và gộp, dù danh mục ghi "sửa" ở
GĐ0 và #13 mục 3 ghi "gộp, tách" ở GĐ0. Sáu việc của User Story 8 (~16,5h) đề xuất lùi sang GĐ1; đây là thu hẹp phạm vi GĐ0, chờ
Vai A duyệt. Muốn kéo lên thì cắt việc khác có cùng số giờ.

- T023 · Vai E · ~0.5h · kiểm thử P1 thiếu đội vẫn thao tác được (đỏ, chờ F01)
- T015 · Vai E · ~0.5h · kiểm thử lý do toàn khoảng trắng, giữ mức chờ duyệt, đổi trùng mức (đỏ)
- T018 · Vai B · ~0.5h · kiểm lý do ở lớp dịch vụ, chặn đổi trùng mức
- T007 · Vai E · ~1h · kiểm thử hạ P1 thiếu và có lý do qua lệnh và qua API (khóa hành vi)
- T011 · Vai D · ~1h · kiểm thử giao diện vai trò, lời nhắc, nút gửi (đỏ)
- T013 · Vai D · ~1h · ẩn "Đổi mức", "Duyệt" theo vai trò; lời nhắc trên ô lý do
- T016 · Vai E · ~1h · kiểm thử mở lại ca đã bác bỏ (khóa hành vi)
- T020 · Vai D · ~0.5h · kiểm thử "chưa liên lạc được" giữ P1 (khóa hành vi)
- T009 · Vai D · ~0.5h · kiểm thử phía người của sàn P1 (chờ F01)
- T008 · Vai D · ~0.5h · kiểm thử giữ quyết định của người (khóa hành vi)
- T017 · Vai D · ~0.5h · kiểm thử gọi lại "sai thông tin" rồi bác bỏ (khóa hành vi)
- T051 · Vai A · ~0.5h · khai báo AI
- T052 · Vai D · ~0.5h · chạy quickstart GĐ0 và cập nhật Hiện trạng

### GĐ1 (13/12 → 07/01)

Tuần theo báo cáo mục 10.2; đóng băng mã Chung kết 05/01/2027. Sáu việc đầu được chuyển từ GĐ0, kèm lý do:
T010 chờ hàm che chữ tự do của F02, và kiểm thử riêng của F02 đã khóa phần che; T012 và T014 sửa cùng hàm
`_retriage` với hàm giữ sàn P1 của F01, gộp hai thay đổi vào hàm đó ngay trước đóng băng là rủi ro, còn hành vi
hiện tại sai về phía an toàn (nâng lại P1, không hạ); T019 chỉ là ghi chú hướng dẫn, người demo nói được bằng lời;
T021 và T022 là phần hiển thị, vì thông báo 409 của máy chủ (F01) đã hiện qua hộp lỗi chung.

- T010 · Vai D · ~0.5h · tuần 1: kiểm thử số điện thoại trong lý do không vào nhật ký (chờ F02)
- T012 · Vai E · ~0.5h · tuần 1: kiểm thử giữ P2 của người khi không có dấu hiệu mới (đỏ)
- T014 · Vai B · ~2h · tuần 1: lưu tập luật tính mạng lúc người quyết
- T019 · Vai D · ~0.5h · tuần 1: ghi chú cạnh "Sai thông tin"
- T021 · Vai D · ~0.5h · tuần 1: kiểm thử giao diện ghim ngoài địa bàn
- T022 · Vai D · ~0.5h · tuần 1: thông báo ghim ngoài địa bàn, giữ điểm đã chọn
- T035 · Vai A · ~0.5h · tuần 1: chốt phạm vi nút dừng
- T032 · Vai E · ~2h · tuần 1: kiểm thử nút dừng (đỏ)
- T033 · Vai E · ~1h · tuần 1: kiểm thử bật lại chỉ người chỉ huy (đỏ)
- T036 · Vai B · ~3h · tuần 1: công tắc tự động hóa và ba điểm kiểm
- T037 · Vai B · ~1.5h · tuần 1: điểm cuối dừng, bật lại, luật quyền
- T038 · Vai B · ~1h · tuần 2: bật lại không ghi đè mức của người
- T039 · Vai D · ~2h · tuần 2: nút dừng và nhãn trạng thái
- T034 · Vai E · ~1h · tuần 2: kiểm thử giao diện nút dừng
- T024 · Vai E · ~2h · tuần 2: kiểm thử che đề xuất ở mọi đường ra (đỏ)
- T025 · Vai E · ~1.5h · tuần 2: kiểm thử mức độc lập, bất đồng, "chưa đo" (đỏ)
- T027 · Vai B · ~3h · tuần 2: chọn ca có thể là P1 và che đề xuất
- T028 · Vai B · ~2h · tuần 2: lệnh mức độc lập và thống kê bất đồng
- T056 · Vai B · ~2h · tuần 2: bật, tắt đánh giá độc lập lúc đang chạy, chỉ áp cho ca tạo sau khi bật
- T029 · Vai C · ~2h · tuần 2: độ chính xác nền từ tập giữ riêng của F24
- T030 · Vai D · ~4h · tuần 3: giao diện đánh giá độc lập
- T031 · Vai D · ~1.5h · tuần 3: màu độ tin cậy và độ chính xác nền
- T026 · Vai E · ~1.5h · tuần 3: kiểm thử giao diện đánh giá độc lập
- T040 · Vai E · ~1h · tuần 2: kiểm thử lối ra khỏi ESCALATED (đỏ, chờ hai chuyển của F01)
- T041 · Vai B · ~0.5h · tuần 2: nối lệnh trả về hàng chờ xã của F01
- T042 · Vai D · ~1h · tuần 3: nút trả về hàng chờ xã
- T043 · Vai E · ~1.5h · tuần 3: kiểm thử sửa trường (đỏ)
- T044 · Vai E · ~1h · tuần 3: kiểm thử tách, gộp trên lệnh của F09 (đỏ)
- T045 · Vai B · ~3h · tuần 3: lệnh sửa trường
- T046 · Vai B · ~0.5h · tuần 3: nối lệnh tách của F09
- T047 · Vai B · ~0.5h · tuần 4: nối lệnh gộp tay của F09
- T048 · Vai D · ~1.5h · tuần 4: giao diện sửa trường
- T049 · Vai C · ~1h · tuần 4: kiểm thử xuất nhãn vận hành (đỏ)
- T050 · Vai C · ~2h · tuần 4: bộ xuất nhãn vận hành
- T054 · Vai C · ~1.5h · tuần 4: diễn tập đo SC-004…SC-007
- T053 · Vai A · ~0.5h · tuần 4: khai báo AI phần GĐ1
- T055 · Vai D · ~0.5h · tuần 4: chạy lại quickstart và cập nhật Hiện trạng

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F13-01 | `backend/tests/test_human_review.py::test_downgrade_p1_without_reason_is_refused`, `backend/tests/test_human_review.py::test_downgrade_p1_with_reason_logs_human_actor` (sẽ viết); `backend/tests/policy/test_pol_001_p1_downgrade.py::test_edge_human_without_reason_blocked` (đã có, mức luật) | T001, T007 |
| AC-F13-02 | `backend/tests/test_state_machine.py::test_i6_only_humans_reject`; `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case` (đã có) | T003 |
| AC-F13-03 | `backend/tests/test_human_review.py::test_rejected_reopens_on_contradicting_message`, `backend/tests/test_human_review.py::test_rejected_stays_on_safe_message` (sẽ viết) | T016 |
| AC-F13-04 | `backend/tests/test_human_review.py::test_blind_view_hides_system_proposal`, `backend/tests/test_human_review.py::test_blind_assessment_logged_and_disagreement_counted` (sẽ viết); `web/e2e/blind-first.spec.ts` | T024, T025, T026, T028, T030 |
| AC-F13-05 | `backend/tests/test_api.py::test_priority_blank_reason_returns_policy_403`, `backend/tests/test_human_review.py::test_downgrade_p1_with_reason_logs_human_actor` (sẽ viết); `web/e2e/human-review.spec.ts` | T007, T011 |
| AC-F13-06 | `backend/tests/test_human_review.py::test_human_p1_kept_on_lower_retriage`, `backend/tests/test_human_review.py::test_human_p2_raised_with_note_on_new_life_sign` (trên `feat/khung-du-an` từ PR #50, `bf15af0`); `backend/tests/test_human_review.py::test_human_p2_kept_without_new_life_sign` (sẽ viết, T012) | T008, T012, T014 |
| AC-F13-07 | `backend/tests/test_human_review.py::test_floor_hold_then_human_downgrade` (trên `feat/khung-du-an` từ PR #50, `bf15af0`); `backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1` (mức luật, có từ f79e2cc) | T009 |
| AC-F13-08 | `web/e2e/human-review.spec.ts` (sẽ viết); phía máy chủ: `backend/tests/policy/test_pol_001_p1_downgrade.py::test_only_operator_or_commander_may_downgrade` (F18 viết) | T011, T013 |
| AC-F13-09 | `backend/tests/test_human_review.py::test_reason_phone_not_in_ledger` (sẽ viết, chờ F02); `web/e2e/human-review.spec.ts` | T010, T011, T013 |
| AC-F13-10 | `backend/tests/test_center_flow.py::test_review_flow_human_decides` (đã có) | T002 |
| AC-F13-11 | `backend/tests/test_human_review.py::test_review_blank_reason_refused`, `backend/tests/test_human_review.py::test_review_keep_pending_level_refused` (sẽ viết) | T015, T018 |
| AC-F13-12 | `backend/tests/test_human_review.py::test_wrong_info_callback_moves_to_review_then_reject` (sẽ viết); `web/e2e/human-review.spec.ts` (ghi chú, GĐ1) | T017, T019 |
| AC-F13-13 | `backend/tests/test_center_flow.py::test_callback_confirms_then_safe_resolves` (đã có) | T004 |
| AC-F13-14 | `backend/tests/test_human_review.py::test_unreachable_callback_keeps_p1` (sẽ viết) | T020 |
| AC-F13-15 | `backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info`, `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` (đã có) | T005 |
| AC-F13-16 | `web/e2e/human-review.spec.ts` (sẽ viết, chờ kiểm tra vùng của F01) | T021, T022 |
| AC-F13-17 | `backend/tests/test_human_review.py::test_p1_without_team_stays_actionable_by_human` (sẽ viết, chờ F01) | T023 |
| AC-F13-18 | `backend/tests/test_human_review.py::test_blind_view_hides_system_proposal`, `backend/tests/test_human_review.py::test_blind_stream_hides_system_proposal` (sẽ viết); `web/e2e/blind-first.spec.ts` | T024, T026, T027, T030 |
| AC-F13-19 | `backend/tests/test_human_review.py::test_blind_assessment_logged_and_disagreement_counted` (sẽ viết); `web/e2e/blind-first.spec.ts` | T025, T026, T028, T030 |
| AC-F13-20 | `backend/tests/test_human_review.py::test_base_accuracy_absent_reports_unmeasured`, `backend/tests/test_base_accuracy.py`; `web/e2e/blind-first.spec.ts` | T025, T026, T029, T031 |
| AC-F13-21 | `backend/tests/test_human_review.py::test_kill_switch_stops_llm_and_proposals` (sẽ viết); `web/e2e/kill-switch.spec.ts` | T032, T034, T036, T037, T039 |
| AC-F13-22 | `backend/tests/test_human_review.py::test_kill_switch_keeps_intake` (sẽ viết) | T032, T036, T039 |
| AC-F13-23 | `backend/tests/test_human_review.py::test_only_commander_resumes_automation` (sẽ viết) | T033, T035, T037, T038 |
| AC-F13-24 | `backend/tests/test_human_review.py::test_commander_returns_escalated_to_commune_queue`, `backend/tests/test_human_review.py::test_operator_cannot_return_escalated` (sẽ viết) | T040, T041, T042 |
| AC-F13-25 | `backend/tests/test_human_review.py::test_edit_fields_logged_and_p1_kept` (sẽ viết) | T043, T045, T048 |
| AC-F13-26 | `backend/tests/test_human_review.py::test_split_creates_new_ticket_and_blocks_auto_remerge` (sẽ viết) | T044, T046, T048 |
| AC-F13-27 | `backend/tests/test_human_review.py::test_merge_keeps_higher_priority_and_old_ticket` (sẽ viết) | T044, T047, T048 |
| AC-F13-28 | `backend/tests/test_human_review.py::test_override_labels_export_masked_and_not_frozen`; `backend/tests/test_label_export.py::test_export_writes_one_record_and_changes_nothing_else` | T049, T050 |
| AC-F13-29 | `backend/tests/test_blind_switch.py::test_incident_created_before_switch_stays_visible`, `backend/tests/test_blind_switch.py::test_incident_created_after_switch_is_masked_everywhere`, `backend/tests/test_blind_switch.py::test_mode_change_refused_for_other_roles`, `backend/tests/test_blind_switch.py::test_blank_or_invisible_reason_is_refused`, `backend/tests/test_blind_switch.py::test_commander_turns_mode_on_and_it_is_logged_and_announced`, `backend/tests/test_blind_switch.py::test_off_reveals_everything_and_keeps_records_and_stats` | T056 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 2** đã xong; mọi story dựa vào đó.
- **Phụ thuộc ngoài F13** (không làm trùng, chỉ chờ):
  - F01: hàm giữ sàn P1 khi xếp lại (T009 xanh sau đó; T014 làm sau đó); bỏ tự đẩy P1 thiếu đội sang `ESCALATED`
    (T023 xanh sau đó; F03 không nhận phần này); kiểm tra vùng hoạt động cho điểm ghim (T021, T022); hai chuyển ra khỏi
    `ESCALATED` ở GĐ1 (T040, T041).
  - F02: hàm che chữ tự do trước khi ghi nhật ký (T010).
  - F18: giới hạn vai trò của POL-001, POL-005 (phía máy chủ của AC-F13-08); mã luật cho nút dừng (T037).
  - F24: tập giữ riêng và kết quả đo (T029).
- **Trong F13**: T015 trước T018; T011 trước T013; T012 trước T014; trong mỗi phase GĐ1, kiểm thử trước cài đặt;
  T035 trước T036; T027 trước T030; T046 và T047 trước T048.
- **Song song**: các việc có `[P]` trong cùng phase khác tệp hoặc chỉ thêm hàm kiểm thử mới vào
  `backend/tests/test_human_review.py` (thêm hàm, không sửa hàm của người khác).

## Ví dụ chạy song song (Parallel Example)

```text
Sáng 11/12: Vai E viết T023, T015, T007 trong backend/tests/test_human_review.py;
            Vai B làm T018 ngay khi T015 đỏ; Vai D viết T011 rồi làm T013 ở web/.
Chiều 11/12 (trước 16:00): Vai E làm T016; Vai D làm T020, T009, T008, T017; Vai A làm T051.
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0: khóa hành vi đã đúng bằng kiểm thử, sửa ba chỗ hở nhỏ (lý do khoảng trắng, thẻ theo vai trò, lời nhắc), và
   viết sẵn kiểm thử phía người cho hai lỗi an toàn do F01 sửa để biết ngay khi bản sửa vào nhánh.
2. GĐ1 tuần 1–2: nút dừng trước (bằng chứng tuân thủ, ít phụ thuộc), rồi đánh giá độc lập (cần F24 cho độ chính xác
   nền; thiếu số đo thì vẫn chạy với "chưa đo").
3. GĐ1 tuần 3–4: lối ra khỏi `ESCALATED`, sửa trường, tách, gộp, nhãn vận hành, diễn tập đo.

## Ghi chú (Notes)

- Bản nháp do phiên của Minh chuẩn bị cho Tiến (chủ F13 theo #2); Tiến sửa tự do, kể cả vai và giờ.
- Không có dòng nào trong tasks này sửa `docs/FEATURES.md`, `.specify/` hay `tools/`.
- Mọi tin, lý do, số điện thoại trong kiểm thử là dữ liệu tổng hợp (0900000xxx).

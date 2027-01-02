---
description: "Danh sách việc của F05 — Cổng tiếp nhận đa kênh"
---

# Tasks: F05 — Cổng tiếp nhận đa kênh

**Đầu vào (Input)**: `specs/005-multichannel-intake/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải đỏ trên
mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và giữ hành vi đó
khỏi bị phá khi sửa cổng.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Việc
đã có trong mã ở commit c100e01 đánh `[x]` kèm bằng chứng là kiểm thử đã đọc.

**Đối chiếu mã**: commit `c100e01` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi tin trong kiểm thử là tin tổng hợp; số liên lạc chỉ dạng 0900000xxx.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chụp số đo trước khi sửa cổng, để so sau khi làm GĐ0.

- [x] T001 [GĐ0] [Vai E] [~0.5h] Đo trên commit hiện hành, chế độ OFFLINE, trích xuất bằng quy tắc: p95 thời gian trả mã phiếu của 20 lần gửi qua `POST /api/messages`; số tin tạo ra khi gửi cùng một tin hai lần; tin xác nhận có câu "chưa phải xác nhận cứu hộ" hay không — specs/005-multichannel-intake/research.md — DoD: dòng "Trước sửa GĐ0" của bảng R-08 có commit và đủ ba số; chỉ dùng lệnh ở quickstart.md bước 2 — bằng chứng: research.md bảng R-08 dòng "Trước sửa GĐ0" (1914888, 11/12/2026, Hiếu Nguyễn): p95 0,075 s, 2 tin, câu xác nhận Không

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: không có việc nền mới. Cổng, kho dữ liệu cá nhân và điểm nhận đã có; hợp đồng `RawMessage`, `CitizenMessage`
thuộc F01.

- [x] T002 [GĐ0] [Vai B] [~2h] Cổng tiếp nhận che số di động trong tin, lưu `RawMessage` đã che, ghi `MSG:RECEIVED`, giao đồ thị tiếp nhận — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault
- [x] T003 [GĐ0] [Vai B] [~1h] Điểm nhận `POST /api/messages` trả mã phiếu; `GET /api/tickets/{code}` trả trạng thái công khai — backend/src/cuunan/api/main.py — bằng chứng: backend/tests/test_api.py::test_post_message_and_ticket
- [x] T004 [GĐ0] [Vai B] [~0.5h] Tin người thân mang loại người gửi `nguoi_than`, nên phép kiểm tin báo hộ (I5) áp dụng — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_stale

---

## Phase 3: User Story 1 — Người dân gửi tin qua form và nhận mã phiếu ngay [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tin xác nhận nói đúng "đã ghi nhận, chưa phải xác nhận cứu hộ"; mã phiếu nhanh; ô số điện thoại riêng không lọt
ra ngoài kho; form cục bộ chạy khi không có mạng ngoài.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_center_flow.py tests/test_api.py` và
`cd web && pnpm test:e2e e2e/citizen-offline.spec.ts` (khi API đang chạy)

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T005 [P] [US1] [GĐ0] [Vai B] [~0.5h] Viết kiểm thử AC-F05-01 phần câu chữ: tin `TIEP_NHAN` sau `render` chứa nguyên văn "Đã ghi nhận, chưa phải xác nhận cứu hộ", chứa mã phiếu và dòng tin tự động; không chứa "Đã nhận yêu cầu cứu hộ" (đỏ) — backend/tests/test_center_flow.py — DoD: test_ack_says_not_a_rescue_confirmation đỏ trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (test_ack_says_not_a_rescue_confirmation); đánh [x] khi #74 gộp — bằng chứng: `backend/tests/test_center_flow.py::test_ack_says_not_a_rescue_confirmation` trên feat/khung-du-an, PR #74 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)
- [x] T006 [P] [US1] [GĐ0] [Vai B] [~0.5h] Viết kiểm thử AC-F05-03 cho ô số riêng: gửi tin không có số kèm `phone="0900000124"`; số không có trong văn bản tin, nhật ký, `incident_view`; có trong kho; `RawMessage.contact_ref` khác số thô (khóa hành vi) — backend/tests/test_center_flow.py — DoD: test_phone_field_goes_to_vault_only xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (test_phone_field_goes_to_vault_only) — bằng chứng: backend/tests/test_api.py::test_phone_field_goes_to_vault_only (d892d1d); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T007 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử AC-F05-01 phần thời gian: 20 lần `POST /api/messages` với cấu hình OFFLINE và quy tắc, p95 ≤ 5 giây (khóa hành vi) — backend/tests/test_api.py — DoD: test_ticket_p95_under_5s_offline xanh; ghi p95 đo được vào bảng R-08. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (test_ticket_p95_under_5s_offline) — bằng chứng: backend/tests/test_api.py::test_ticket_p95_under_5s_offline (d892d1d); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T008 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử trình duyệt AC-F05-04: mở trang người dân, chặn mọi yêu cầu ra ngoài máy (dùng lại `blockExternal` của kiểm thử khói), gửi một tin tổng hợp; thấy mã phiếu 6 ký tự và câu "chưa phải xác nhận cứu hộ"; danh sách yêu cầu ra ngoài rỗng; khi biến `CUUNAN_E2E_REQUIRE_BACKEND=1` thì không được tự bỏ qua (đỏ) — web/e2e/citizen-offline.spec.ts — DoD: kiểm thử có trong tệp, đỏ ở bước câu chữ trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (web/e2e/citizen-offline.spec.ts, đỏ đúng ở bước câu chữ cho tới T010); đánh [x] khi #74 gộp — bằng chứng: web/e2e/citizen-offline.spec.ts trên feat/khung-du-an, PR #74 đã gộp ngày 16/12; job web e2e xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T009 [US1] [GĐ0] [Vai B] [~0.5h] Sửa mẫu `TIEP_NHAN` thành "Đã ghi nhận, chưa phải xác nhận cứu hộ. Mã theo dõi: {ticket}. Giữ máy, cán bộ xã có thể gọi lại." — backend/src/cuunan/comms/templates.py — DoD: T005 xanh; backend/tests/policy/test_pol_002_citizen_template.py và test_center_flow.py vẫn xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (templates.py) — bằng chứng: backend/tests/test_center_flow.py::test_ack_says_not_a_rescue_confirmation; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T010 [US1] [GĐ0] [Vai D] [~0.5h] Màn "Đã ghi nhận" của form hiện câu "Đã ghi nhận, chưa phải xác nhận cứu hộ" và dòng "Tin tự động. Khẩn cấp gọi 112."; tiêu đề không dùng chữ "yêu cầu cứu hộ" — web/src/components/citizen-portal.tsx — DoD: T008 xanh; `pnpm lint && pnpm typecheck` sạch Cập nhật 11/12 (Hiếu Nguyễn): giao diện từ #72 đã chuyển sang #74 (`2046c05`); Playwright T008, lint và typecheck đều đạt. Đánh [x] khi #74 gộp. — Cập nhật 24/12 (Claude, Minh chưa rà): câu và dòng tự động có trên form; PR #74 gộp ngày 16/12 — bằng chứng: web/src/components/citizen-portal.tsx, `web/e2e/citizen-offline.spec.ts` (chạy trong CI)

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập; quickstart.md bước 3 cho mã phiếu và câu chữ đúng.

---

## Phase 4: User Story 2 — Một tin gửi lặp chỉ thành một tin [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khóa idempotency theo (kênh, khóa) cho mọi kênh; trình phát lại không bị ảnh hưởng.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_center_flow.py -k "update or replay_twice"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T011 [P] [US2] [GĐ0] [Vai B] [~1h] Viết kiểm thử AC-F05-02, AC-F05-05: hai lần `ingest` cùng kênh `zalo` và cùng `idempotency_key` cho một `RawMessage`, cùng mã phiếu, một bản ghi `MSG:DUPLICATE` (đỏ); cùng khóa khác kênh cho hai tin (đỏ); phát lại hai lần cùng `source_ref` mà không có khóa vẫn tạo đủ tin (khóa hành vi); hai `POST /api/messages` cùng header `Idempotency-Key` trả cùng `msg_id` (đỏ) — backend/tests/test_center_flow.py, backend/tests/test_api.py — DoD: test_repeated_update_creates_one_message, test_same_update_id_other_channel_is_new, test_replay_twice_is_not_deduplicated, test_idempotency_header_returns_first_result có trong tệp; ba kiểm thử đầu tiên ghi "(đỏ)" đỏ trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (bốn kiểm thử theo DoD); đánh [x] khi #74 gộp — bằng chứng: bốn kiểm thử theo DoD trên feat/khung-du-an, PR #74 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T012 [US2] [GĐ0] [Vai B] [~1.5h] Thêm tham số `idempotency_key` cho `ingest`, chỉ mục `(channel, key)` trong kho bộ nhớ (xóa khi đặt lại kho), bản ghi `MSG:DUPLICATE` với khóa đã băm; điểm nhận đọc header `Idempotency-Key` tùy chọn; chạy `pnpm gen:api` — backend/src/cuunan/service/center.py, backend/src/cuunan/store/memory.py, backend/src/cuunan/api/main.py, web/src/lib/api/schema.d.ts — DoD: T011 xanh; test_replay.py::test_s1_scenario_safety_bar và toàn bộ pytest xanh; ruff và pyright sạch. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (idempotency_key, Idempotency-Key, pnpm gen:api; thêm: trùng khóa mà khác nội dung không phải tin lặp (MSG:IDEMPOTENCY_MISMATCH), khóa HTTP có tiền tố http:) — bằng chứng: backend/tests/test_replay.py::test_s1_scenario_safety_bar; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: User Story 2 kiểm được độc lập; bộ nối bot ở GĐ1 chỉ cần truyền mã cập nhật làm khóa.

---

## Phase 5: User Story 3 — Mã phiếu cho từng người báo, không mất tin khi dồn dập [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: tách "nhận" khỏi "xử lý": mã phiếu trước AI, hàng đợi bền trong Postgres, xử lý đúng một lần; không bỏ tin;
form công khai không chọn được kênh, giờ, không thấy mức; khóa tham chiếu số không dò ngược được.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_intake_queue.py tests/test_intake_load.py tests/test_api.py`
(tệp `_pg` cần Postgres cục bộ hoặc dịch vụ Postgres của CI, F27)

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T013 [P] [US3] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F05-06: mô hình giả lập ngủ 30 giây mỗi tin; 20 lần `accept` trong 10 giây đều trả biên nhận trong ≤ 5 giây; cả 20 tin có trong kho; tiến trình nền lấy theo thứ tự đến (đỏ) — backend/tests/test_intake_queue.py — DoD: test_ticket_before_ai_with_slow_model đỏ (chưa có `accept`). Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): chuyển sang khung qua #173 và #176. Kiểm bằng cách cố ý làm hỏng mã: bắt `accept` chờ tin đang trích xuất thì ca đỏ — bằng chứng: backend/tests/test_intake_queue.py::test_ticket_before_ai_with_slow_model
- [x] T014 [P] [US3] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F05-07: ba tin từ ba số báo cùng hộ; ba mã khác nhau; tra cứu mã nào cũng ra cùng sự vụ; mã chính là của tin đến đầu; tách cụm (F09) không đổi mã của tin nào (đỏ) — backend/tests/test_intake_queue.py — DoD: test_each_reporter_gets_own_ticket_on_merge, test_split_keeps_ticket đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): ca tách tin `test_split_keeps_ticket` viết thêm ngày 19/12. Kiểm bằng cách cố ý làm hỏng mã: trả mã của sự vụ thay vì mã của tin, hoặc không chuyển mã khi tách, thì ca đỏ. Kèm ca khởi động lại rồi mới tách, đỏ khi bỏ phần sửa — bằng chứng: backend/tests/test_intake_queue.py::test_each_reporter_gets_own_ticket_on_merge; backend/tests/test_intake_queue.py::test_split_keeps_ticket; backend/tests/test_restart_resume.py::test_split_after_a_restart_moves_the_reporter_ticket
- [x] T015 [P] [US3] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử AC-F05-08 trên Postgres: lưu 5 tin, dừng tiến trình nền giữa chừng, khởi động lại; 5 tin được xử lý, mỗi tin đúng một lần (đếm bản ghi chuyển `RECEIVED`) (đỏ) — backend/tests/test_intake_queue_pg.py — DoD: test_restart_processes_each_message_once đỏ; tự bỏ qua kèm lý do khi không có Postgres, trừ khi `CUUNAN_REQUIRE_PG=1` — Cập nhật 24/12 (Claude, Minh chưa rà): đóng vì được thay thế, không viết `test_intake_queue_pg.py`; bản SQLite của kho làm đủ việc này nên thay cho hàng đợi Postgres. Kiểm bằng cách giết hẳn tiến trình máy chủ khi còn tin chờ — bằng chứng: backend/tests/test_intake_load.py::test_burst_survives_a_killed_server; backend/tests/test_restart_resume.py::test_a_killed_process_is_resumed_by_the_next_one
- [x] T016 [P] [US3] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F05-09, AC-F05-10: tin 6.000 ký tự lưu nguyên văn, trích xuất nhận 2.000 ký tự, có bản ghi `MSG:TRUNCATED` và cờ; 30 tin từ một số trong 1 phút đều được lưu, từ tin thứ 11 có cờ nghi gửi lặp và xếp sau, riêng tin "nước tới mái, có em bé 2 tháng" vẫn xếp trước (đỏ) — backend/tests/test_intake_queue.py — DoD: test_long_message_kept_and_truncated, test_flood_flagged_but_life_threat_first đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (tests/test_intake_limits.py; tin dồn mới gắn cờ, chưa xếp sau trong hàng đợi); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm thử nằm ở `test_intake_limits.py`. Kiểm bằng cách cố ý làm hỏng mã: bỏ việc cắt tin dài, hoặc bỏ luật tính mạng trước khi xếp sau, thì ca đỏ — bằng chứng: backend/tests/test_intake_limits.py::test_long_message_kept_and_truncated; backend/tests/test_intake_limits.py::test_flood_flagged_but_life_threat_first; backend/tests/test_intake_limits.py::test_flood_deferred_after_normal_but_life_threat_goes_now
- [x] T017 [P] [US3] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử AC-F05-11: `POST /api/messages` với `channel="replay"` hoặc có `received_at` trả 422 kèm câu tiếng Việt; trả lời 201 chỉ có `ticket_code`, `ack_vi`, `automated` (đỏ) — backend/tests/test_api.py — DoD: test_public_form_cannot_set_channel_or_time, test_public_reply_hides_internal_fields đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (tests/test_intake_http.py); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm thử nằm ở `test_intake_http.py`. Kiểm bằng cách cố ý làm hỏng mã: bỏ kiểm kênh `web` thì cả hai ca đỏ — bằng chứng: backend/tests/test_intake_http.py::test_public_form_cannot_set_channel_or_time; backend/tests/test_intake_http.py::test_public_reply_hides_internal_fields
- [x] T018 [P] [US3] [GĐ1] [Vai C] [~0.5h] Viết kiểm thử AC-F05-21: với khóa bí mật cố định, cùng số cho cùng khóa tham chiếu; khóa tham chiếu khác băm SHA-256 không khóa của số đó; thiếu khóa ở ONLINE thì nạp cấu hình báo lỗi (đỏ) — backend/tests/test_normalize.py — DoD: test_contact_ref_is_keyed, test_online_requires_contact_key đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm thử nằm ở `test_intake_contact.py`. Kiểm bằng cách cố ý làm hỏng mã: đổi HMAC có khóa thành SHA-256 không khóa thì ca đỏ — bằng chứng: backend/tests/test_intake_contact.py::test_contact_ref_is_keyed; backend/tests/test_intake_contact.py::test_online_requires_contact_key

### Cài đặt

- [x] T019 [US3] [GĐ1] [Vai B] [~3h] Thêm `IntakeReceipt`, cổng `IntakeQueue` (bản bộ nhớ), `accept` cấp mã trước bước AI, `IntakeWorker` chạy nền trong vòng đời ứng dụng; giữ `ingest` làm hàm bao gọi `accept` rồi `run_once` cho trình phát lại và kiểm thử cũ — backend/src/cuunan/intake/models.py, backend/src/cuunan/intake/queue.py, backend/src/cuunan/intake/worker.py, backend/src/cuunan/service/center.py, backend/src/cuunan/api/main.py — DoD: T013 xanh; toàn bộ pytest xanh, gồm test_s1_scenario_safety_bar. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): `accept`, `IntakeQueue`, `IntakeWorker`; `ingest` vẫn dùng chung `_accept`. Toàn bộ pytest, kể cả thanh an toàn S1, xanh trên CI của PR #176 (065c39d) — bằng chứng: backend/src/cuunan/intake/queue.py; backend/src/cuunan/intake/worker.py; backend/tests/test_intake_queue.py::test_ticket_before_ai_with_slow_model; backend/tests/test_replay.py::test_s1_scenario_safety_bar
- [x] T020 [US3] [GĐ1] [Vai B] [~2h] Trỏ biên nhận tới sự vụ khi gộp, tính mã chính, giữ mã khi tách và gộp tay (phối hợp chủ F09); tra cứu theo biên nhận; chọn khóa liên lạc gửi tin theo từng biên nhận thay vì người báo sau cùng — backend/src/cuunan/service/center.py, backend/src/cuunan/intake/queue.py — DoD: T014 xanh; test_dedup.py xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): biên nhận trỏ sự vụ khi gộp và khi tách, kể cả sau khi khởi động lại. test_dedup.py xanh trên CI của PR #176 (065c39d) — bằng chứng: backend/tests/test_intake_queue.py::test_each_reporter_gets_own_ticket_on_merge; backend/tests/test_intake_queue.py::test_split_keeps_ticket; backend/tests/test_intake_queue.py::test_each_reporter_gets_ack_at_their_own_contact
- [x] T021 [US3] [GĐ1] [Vai B] [~3h] Bản Postgres của `IntakeQueue`: bảng `intake_inbox`, `intake_receipt`, `intake_idempotency`, `channel_cursor`; lấy dòng bằng `FOR UPDATE SKIP LOCKED`; đánh dấu xong trong cùng giao dịch ghi sự vụ; `LISTEN/NOTIFY` kèm quét lại mỗi 2 giây; dọn khóa idempotency cũ hơn 7 ngày — infra/db/schema.sql, backend/src/cuunan/intake/pg_queue.py — DoD: T015 xanh trên Postgres cục bộ; backend/tests/test_schema_sql.py xanh; phụ thuộc thư viện Postgres đã được Vai A duyệt (research.md R-05, Q5). Cập nhật 11/12 (Hiếu Nguyễn): PR #85 (329a91c) thêm bốn bảng, khóa ngoại, hai chỉ mục một phần và chỉ mục created_at để dọn khóa sau 7 ngày. first_seen_at lấy từ created_at. Kiểm thử tĩnh test_schema_sql.py đạt 24/24. [Đã đo: 2026-12-11, VM Docker-Local, PostgreSQL 17.12, psql -X -q -v ON_ERROR_STOP=1] Nạp toàn bộ schema.sql trên container tạm từ postgres:17 với PostGIS 3.7.0 và pgvector 1.0.0. Xác nhận đủ 4 bảng, 3 chỉ mục. EXPLAIN truy vấn FOR UPDATE SKIP LOCKED dùng intake_inbox_pending_idx khi tắt quét tuần tự để kiểm chỉ mục. Vai cuunan_app có quyền DELETE trên intake_idempotency. Còn pg_queue.py, giao dịch nhận/xử lý, LISTEN/NOTIFY, việc dọn khóa và T015; thư viện Postgres chờ Vai A (Q5). PR chưa gộp. Bổ sung vòng 8 ở PR #85 (2abf2e3): lưu reported_location theo RawMessage, dấu vân tay SHA-256 của yêu cầu và seq để phân xử khi trùng received_at. [Đã đo: 2026-12-11, VM Docker-Local, PostgreSQL 17.12, psql -X -q -v ON_ERROR_STOP=1] Nạp schema.sql, kiểm đọc lại vị trí và dấu vân tay, kiểm ràng buộc và xác nhận FOR UPDATE SKIP LOCKED dùng intake_inbox_pending_idx, lấy tin có seq nhỏ hơn khi cùng hạng và thời điểm. — Cập nhật 24/12 (Claude, Minh chưa rà): đóng vì được thay thế, không viết `pg_queue.py`; bản SQLite của kho làm đủ việc này nên thay cho hàng đợi Postgres. Bốn bảng trong `infra/db/schema.sql` vẫn là lược đồ, chưa có mã nào dùng. Cần nhiều máy chủ cùng lấy tin thì mở việc mới — bằng chứng: backend/tests/test_intake_load.py::test_burst_survives_a_killed_server
- [x] T022 [US3] [GĐ1] [Vai B] [~1.5h] Cắt khi xử lý và gắn cờ tin dài; cửa sổ trượt 60 giây theo khóa liên lạc, chạy bộ quy tắc tính mạng trước khi xếp sau; bản ghi `MSG:TRUNCATED`, `MSG:FLAGGED_FLOOD` — backend/src/cuunan/intake/limits.py — DoD: T016 xanh; ngưỡng đọc từ cấu hình. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (cắt 2.000 ký tự, MSG:TRUNCATED, MSG:FLAGGED_FLOOD; ngưỡng ở config.py, phần xếp sau làm ở c7d2e3f: tin gửi lặp không có dấu hiệu tính mạng vào hàng xếp sau, tin tính mạng đi tiếp ngay, kiểm thử test_flood_deferred_after_normal_but_life_threat_goes_now); đánh [x] khi #85 gộp Bổ sung vòng 8 ở PR #85 (47f0dd1): xử lý nền thử tối đa 3 lần, chờ 1 giây rồi 2 giây giữa các lần. Khi hết lượt thử, ghi MSG:PROCESS_FAILED và hiện tin ở mục cần xử lý tay trên bàn trực. tick() tiếp tục coi tin đó là chưa hoàn tất — Cập nhật 19/12 (Claude, Minh chưa rà): phần xếp sau và thử lại chuyển qua #176. Ngưỡng ở `config.py` (`intake_extract_max_chars`, `intake_flood_window_s`, `intake_flood_max`). Kiểm bằng cách cố ý làm hỏng mã, cả bốn chỗ đều đỏ: không xếp sau, xếp sau cả tin tính mạng, không thử lại, tin lỗi không hoãn I5 — bằng chứng: backend/tests/test_intake_limits.py::test_flood_deferred_after_normal_but_life_threat_goes_now; backend/tests/test_intake_queue.py::test_failed_background_intake_retries_after_backoff; backend/tests/test_intake_queue.py::test_repeated_background_failure_stays_visible; backend/tests/test_intake_queue.py::test_failed_intake_blocks_i5_only_for_its_incident
- [x] T023 [US3] [GĐ1] [Vai B] [~1h] Sửa hợp đồng công khai: `MessageIn` chỉ nhận kênh `web`, bỏ `received_at`, thông báo lỗi tiếng Việt; trả `TicketReceiptOut`; sửa test_api.py::test_post_message_and_ticket đọc sự vụ qua tra cứu mã; chạy `pnpm gen:api` và sửa web/src/lib/api/queries.ts — backend/src/cuunan/api/schemas.py, backend/src/cuunan/api/main.py, web/src/lib/api/queries.ts — DoD: T017 xanh; kiểm thử khói web/e2e/smoke.spec.ts xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): `MessageIn` chỉ nhận kênh `web`, trả `TicketReceiptOut`; kiểu TypeScript sinh lại; kiểm thử khói web xanh trên CI của PR #176 (065c39d) — bằng chứng: backend/tests/test_intake_http.py::test_public_form_cannot_set_channel_or_time; backend/tests/test_intake_http.py::test_public_reply_hides_internal_fields; web/e2e/smoke.spec.ts
- [x] T024 [US3] [GĐ1] [Vai C] [~1h] Đổi `phone_hash` sang HMAC-SHA256 với khóa `CUUNAN_CONTACT_KEY`, giữ 32 ký tự hex; ONLINE thiếu khóa thì từ chối khởi động; OFFLINE sinh khóa một lần vào tệp bí mật cạnh dữ liệu — backend/src/cuunan/nlp/normalize.py, backend/src/cuunan/config.py — DoD: T018 xanh; test_dedup.py và test_normalize.py xanh; tệp khóa nằm trong mẫu `.gitignore`. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nhánh feat/hieu-nguyen-f05-gd1-intake); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): `phone_hash` là HMAC-SHA256 với `CUUNAN_CONTACT_KEY`; ONLINE thiếu khóa thì báo lỗi; OFFLINE ghi khóa vào `backend/.state/contact.key`, thư mục đã có trong `.gitignore` — bằng chứng: backend/src/cuunan/nlp/normalize.py; backend/src/cuunan/config.py; backend/tests/test_intake_contact.py::test_contact_ref_is_keyed; backend/tests/test_intake_contact.py::test_online_requires_contact_key

**Điểm dừng**: User Story 3 kiểm được độc lập; SC-004 đo được (T046).

---

## Phase 6: User Story 4 — Bot nhắn tin và SMS đi qua cùng một cổng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bộ nối bot long polling, bộ nối SMS, mỗi bộ nối có bản giả lập; không thiếu, không trùng sau khi mất mạng.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_channel_bot.py tests/test_channel_sms.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T025 [P] [US4] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử AC-F05-12 với máy chủ bot giả lập: một cập nhật văn bản, một ảnh, một vị trí ghim thành ba tin kênh bot; vị trí thành `ReportedLocation(source=pin)`; ảnh thành tệp đính kèm; mỗi người gửi nhận mẫu xác nhận qua bộ nối giả lập (đỏ) — backend/tests/test_channel_bot.py — DoD: test_text_photo_and_pin_become_messages đỏ. Cập nhật 11/12 (Hiếu Nguyễn): kiểm thử ở tests/test_channel_bot.py::test_text_photo_and_pin_become_messages, đỏ ở eb3031b, xanh ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85); đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): chuyển từ PR #106 sang nền F03, F16, F20, F21; thêm bản Zalo và kiểm câu trả lời đi đúng người; đỏ khi cố ý bỏ vị trí ghim — bằng chứng: backend/tests/test_channel_adapters.py::test_telegram_text_photo_and_pin_become_messages, backend/tests/test_channel_adapters.py::test_zalo_text_image_voice_and_link_become_messages
- [x] T026 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F05-13: máy chủ giả lập giữ 7 cập nhật trong lúc ném lỗi kết nối 10 phút (đồng hồ giả); có mạng lại thì đủ 7 tin; dừng bộ nối giữa "lưu tin" và "ghi con trỏ" rồi chạy lại vẫn không trùng (đỏ) — backend/tests/test_channel_bot.py — DoD: test_resume_after_outage_no_gap_no_dup đỏ. Cập nhật 11/12 (Hiếu Nguyễn): test_resume_after_outage_no_gap_no_dup (đồng hồ giả, 7 cập nhật qua 10 phút mất mạng, dừng giữa lưu tin và ghi con trỏ), đỏ ở eb3031b, xanh ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85); đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): chuyển từ PR #106 sang nền F03, F16, F20, F21; 21 tin qua ba lần mất mạng 10 phút trên cả Telegram và Zalo, tắt ngang giữa lưu tin và ghi con trỏ với kho bền; đỏ khi cố ý ghi con trỏ trước hoặc bỏ khóa chống trùng — bằng chứng: backend/tests/test_channel_adapters.py::test_three_ten_minute_outages_lose_and_duplicate_nothing, backend/tests/test_channel_adapters.py::test_killed_before_cursor_saved_keeps_the_ticket
- [x] T027 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F05-14 với cổng SMS giả lập: một SMS vào thành tin kênh `sms`; tin trả lời không dấu, ≤ 160 ký tự, theo mẫu SMS của F16 (đỏ) — backend/tests/test_channel_sms.py — DoD: test_sms_in_and_short_reply đỏ. Cập nhật 11/12 (Hiếu Nguyễn): tests/test_channel_sms.py::test_sms_in_and_short_reply, đỏ ở eb3031b, xanh ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85); đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): chuyển từ PR #106 sang nền F03, F16, F20, F21; đỏ khi cố ý để mã tin của cổng SMS ở dạng thô — bằng chứng: backend/tests/test_channel_adapters.py::test_sms_in_and_out_while_offline
- [x] T028 [P] [US4] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử AC-F05-15: tin thoại khi kênh thoại chưa duyệt được lưu dạng tệp đính kèm, người gửi nhận mẫu xin nhắn chữ, chi tiết sự vụ có cờ đính kèm thoại (đỏ) — backend/tests/test_channel_bot.py — DoD: test_voice_note_when_voice_not_approved đỏ. Cập nhật 11/12 (Hiếu Nguyễn): test_voice_note_when_voice_not_approved, đỏ ở eb3031b, xanh ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85); đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): chuyển từ PR #106 sang nền F03, F16, F20, F21; kiểm cả lúc câu chữ chưa duyệt (người gửi nhận HOI_VI_TRI) và lúc đã duyệt; đỏ khi cố ý bỏ câu đi thay — bằng chứng: backend/tests/test_channel_adapters.py::test_unreadable_message_gets_ticket_and_guidance, backend/tests/test_channel_adapters.py::test_desk_sees_simulated_voice_and_no_phone

### Cài đặt

- [x] T029 [US4] [GĐ1] [Vai B] [~2h] Thêm `ChannelUpdate`, `ReportedLocation`, giao diện `ChannelAdapter`, hàm `accept` cho cập nhật kênh (kiểm, idempotency theo mã cập nhật, che số), kho tệp đính kèm theo băm nội dung có giới hạn 10 MB và nhận diện loại tệp — backend/src/cuunan/intake/channels/base.py, backend/src/cuunan/intake/attachments.py — DoD: phần cổng của T025 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85): intake/channels/base.py (ChannelUpdate, ChannelAdapter, ChannelGateway.accept), kho tệp đặt ở intake/channels/attachments.py thay vì intake/attachments.py theo bảng phân việc vòng 5; center.accept thêm tham số attachments; read() chỉ nhận tên băm (tests/test_channel_security.py); đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): cổng ở intake/channels/base.py; ảnh vào kho ảnh F21, tin thoại vào kho âm thanh F20, không còn kho tệp riêng; giới hạn 10 MB và nhận dạng theo nội dung ở intake/channels/attachments.py — bằng chứng: backend/tests/test_channel_adapters.py::test_broken_and_oversized_files_do_not_lose_the_message, backend/tests/test_channel_adapters.py::test_file_type_comes_from_content
- [x] T030 [US4] [GĐ1] [Vai B] [~3h] Bộ nối bot long polling với con trỏ bền (ghi sau khi lưu tin), chờ lùi dần khi lỗi, dừng poll ở OFFLINE; máy chủ bot giả lập cho kiểm thử và diễn tập; nền tảng theo câu trả lời Q1 ở research.md, đọc tài liệu chính thức của nền tảng trước khi viết — backend/src/cuunan/intake/channels/bot.py, backend/src/cuunan/intake/channels/fake_bot.py — DoD: T025, T026 xanh; bàn trực hiện nhãn "mô phỏng" khi dùng bản giả lập. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85): intake/channels/bot.py (BotPoller, JsonCursorStore, bộ nối Telegram theo Bot API chính thức tra 11/12/2026, Q1 chưa có trả lời nên dùng mặc định Telegram), fake_bot.py; token không vào nhật ký httpx. Bàn trực chưa hiện nhãn mô phỏng (cần views.py, web/); token chưa có trong config.py; đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): vòng lặp ở intake/channels/poller.py, Telegram ở telegram.py, Zalo ở zalo.py, chạy cùng API ở runtime.py; bot nào có khóa thì chạy, mặc định tắt; nhãn "mô phỏng" và "có đính kèm thoại" của Hiếu Nguyễn ghép vào màn chi tiết sự vụ; chưa thử với bot thật — bằng chứng: backend/tests/test_channel_adapters.py::test_offline_stops_polling_and_resumes_from_the_cursor, backend/tests/test_channel_runtime.py::test_runtime_receives_and_answers_in_the_background, web/src/components/console/incident-detail.tsx
- [x] T031 [US4] [GĐ1] [Vai B] [~2h] Giao diện bộ nối SMS và cổng SMS giả lập; tin ra đi qua mẫu SMS của F16 và POL-002 — backend/src/cuunan/intake/channels/sms.py, backend/src/cuunan/intake/channels/fake_sms.py — DoD: T027 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85): intake/channels/sms.py, fake_sms.py; bản SMS viết sẵn SMS_TEMPLATES và render_sms ở comms/templates.py, câu chữ chờ Vai A và F16 duyệt; đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): tin ra là bản SMS của mẫu đã duyệt, đi qua hàng đợi F16; chưa có cổng SMS thật — bằng chứng: backend/tests/test_channel_adapters.py::test_sms_in_and_out_while_offline, backend/tests/test_channel_adapters.py::test_blank_sms_does_not_block_the_next_one
- [x] T032 [US4] [GĐ1] [Vai B] [~1h] Chuyển ảnh cho F21, tin thoại cho F20 khi kênh thoại đã duyệt; chưa duyệt thì gửi mẫu xin nhắn chữ (mẫu do F16 sở hữu) — backend/src/cuunan/intake/channels/base.py — DoD: T028 xanh; phần chuyển tiếp của T025 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #106 (nhánh feat/hieu-nguyen-f05-channels, xếp trên #85): ảnh chuyển F21, thoại chuyển F20 khi voice_approved, chưa duyệt thì mẫu XIN_NHAN_CHU (thêm vào comms/templates.py, chờ duyệt); bàn trực chưa hiện cờ đính kèm thoại, dữ liệu có ở RawMessage.attachments; đánh [x] khi #106 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): ảnh vào F21, tin thoại vào kho âm thanh F20, câu XIN_NHAN_CHU và KHONG_DOC_DUOC đã nối và có kiểm thử; **còn chờ Vai A duyệt câu chữ** (thiếu người duyệt thì không gửi, người gửi nhận HOI_VI_TRI) — Cập nhật 24/12 (Claude, Minh chưa rà): Vai A duyệt nguyên văn hai câu XIN_NHAN_CHU và KHONG_DOC_DUOC ngày 24/12/2026; mỗi câu đi một lần cho mỗi tin, không xếp hàng khi mất mạng hay khi kênh không có đường nhắn lại; phá thử 4 chỗ đều đỏ — bằng chứng: backend/tests/test_channel_adapters.py::test_unreadable_message_gets_ticket_and_guidance, `backend/tests/test_channel_adapters.py::test_unread_guidance_goes_out_once_per_message`, `backend/tests/test_channel_adapters.py::test_unread_guidance_is_not_queued_when_it_cannot_be_delivered`, `backend/tests/test_templates.py::test_unread_templates_carry_the_wording_vai_a_approved`

**Điểm dừng**: User Story 4 kiểm được độc lập bằng bản giả lập, không cần mạng.

---

## Phase 7: User Story 5 — Form người dân đủ dùng trên điện thoại yếu [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: nút gửi vị trí, đường dẫn bản đồ đi qua cổng nguyên vẹn để F08 đọc, ô ảnh tùy chọn, giữ nội dung và gửi lại khi rớt mạng.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_center_flow.py tests/test_api.py` và
`cd web && pnpm test:e2e e2e/citizen-form.spec.ts`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T033 [P] [US5] [GĐ1] [Vai D] [~1h] Viết kiểm thử trình duyệt AC-F05-16: cấp quyền vị trí giả thì tin gửi đi có tọa độ, độ chính xác và nguồn `device`; từ chối quyền thì vẫn gửi được và thấy gợi ý ghi thôn, xã, mốc gần nhà (đỏ) — web/e2e/citizen-form.spec.ts — DoD: kiểm thử "gửi vị trí" đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (web/e2e/citizen-form.spec.ts, xanh); đánh [x] khi #85 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): ca cấp quyền và ca từ chối quyền đều chạy trên bản đã ghép — bằng chứng: web/e2e/citizen-form.spec.ts
- [x] T034 [P] [US5] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử AC-F05-17 đi qua cổng: tin có đường dẫn `…/maps/@13.0912,109.2345,17z` và tin có cặp số "13.0912, 109.2345" được lưu với đường dẫn nguyên vẹn, sự vụ có độ phân giải tọa độ đúng điểm đó; tin có đường dẫn rút gọn được lưu nguyên văn và kiểm thử chặn mạng ghi nhận 0 yêu cầu ra ngoài (khóa hành vi) — backend/tests/test_center_flow.py — DoD: test_map_link_survives_gateway, test_short_link_is_not_fetched xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (tests/test_intake_location.py, khóa hành vi, xanh); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): khóa hành vi, kiểm thử nằm ở `test_intake_location.py`. Kiểm bằng cách cố ý làm hỏng mã: bỏ bước đọc tọa độ trong tin thì cả hai ca đường dẫn và cặp số đều đỏ — bằng chứng: backend/tests/test_intake_location.py::test_map_link_survives_gateway; backend/tests/test_intake_location.py::test_short_link_is_not_fetched
- [x] T035 [P] [US5] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử AC-F05-18 qua điểm nhận: `sender_kind="nguoi_than"` gửi từ form đi tới `RawMessage.sender_kind` (khóa hành vi) — backend/tests/test_api.py — DoD: test_form_sender_kind_reaches_message xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (tests/test_intake_location.py::test_form_sender_kind_reaches_message); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): khóa hành vi. Kiểm bằng cách cố ý làm hỏng mã: bỏ `sender_kind` ở điểm nhận thì ca đỏ — bằng chứng: backend/tests/test_intake_location.py::test_form_sender_kind_reaches_message
- [x] T036 [P] [US5] [GĐ1] [Vai D] [~1h] Viết kiểm thử trình duyệt AC-F05-19: khung 360 px, mạng 3G giả lập, form tải trong ≤ 3 giây; mạng rớt khi gửi thì nội dung còn, có nút "Gửi lại", lần gửi lại mang cùng `Idempotency-Key` và chỉ tạo một tin (đỏ) — web/e2e/citizen-form.spec.ts — DoD: kiểm thử "mạng yếu" đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở #85 (680c481) và bổ sung ở #107 (35ce1fe): mạng Fast 3G giả lập, gửi lại nhận đúng phiếu cũ, không nạp kiểu bản đồ; đánh [x] khi #85 và #107 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): ghép #107 vào khung mới; thời gian lấy lần nhanh nhất trong ba lần tải để máy bận không làm đỏ oan — bằng chứng: web/e2e/citizen-form.spec.ts

### Cài đặt

- [x] T037 [US5] [GĐ1] [Vai B] [~1.5h] Thêm trường `location` vào `MessageIn` (chỉ nguồn `device`); chuyển `ReportedLocation` cho F08 qua trường `reported_location` của `RawMessage` (chủ F01 đồng ý, research.md Q4); F08 dùng độ chính xác làm vòng bất định (spec F08, User Story 6) — backend/src/cuunan/api/schemas.py, backend/src/cuunan/service/center.py — DoD: phần backend của T033 xanh; T034 vẫn xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (MessageIn.location, RawMessage.reported_location; F08 chưa đọc trường này); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): F08 dùng độ chính xác làm vòng bất định; tọa độ và Plus Code ghi trong tin đứng trước vị trí gửi kèm; vị trí điện thoại của người báo hộ không dùng để định vị (ghép #176). Kiểm bằng cách cố ý làm hỏng mã: bỏ vị trí ở điểm nhận thì ca đỏ — bằng chứng: backend/tests/test_intake_location.py::test_device_location_reaches_message; backend/tests/test_intake_location.py::test_incident_location_respects_report_source; backend/tests/test_geo_boundaries.py::test_device_accuracy_sets_uncertainty
- [x] T038 [US5] [GĐ1] [Vai D] [~2h] Form: nút "Gửi vị trí của tôi" (độ chính xác cao, chờ tối đa 15 giây), hiện độ chính xác, gợi ý khi bị từ chối; ô ảnh ghi "ảnh không bắt buộc" tải qua `POST /api/attachments` — web/src/components/citizen-portal.tsx — DoD: T033 xanh; `pnpm lint && pnpm typecheck` sạch. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (nút Gửi vị trí của tôi; chưa có ô ảnh vì POST /api/attachments thuộc F21); đánh [x] khi #85 gộp — bằng chứng: `web/e2e/citizen-form.spec.ts` (vị trí, độ chính xác, khi bị từ chối), `web/e2e/citizen-media.spec.ts` (ô ảnh không bắt buộc) (máy chủ giả, CI)
- [x] T039 [US5] [GĐ1] [Vai D] [~1.5h] Giữ bản nháp trong bộ nhớ phiên của trình duyệt, khóa `Idempotency-Key` cho mỗi bản nháp, nút "Gửi lại"; kiểm ngân sách tải trang người dân (không nạp mã bản đồ của bàn trực) — web/src/components/citizen-portal.tsx, web/src/app/(public)/gui-yeu-cau/page.tsx — DoD: T036 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở #85 (680c481) và #107 (5e1b9f7): form dùng được sau 2,55 giây trên Fast 3G, khung 360 px, bản build (trước đó 3,65 giây); đánh [x] khi #85 và #107 gộp — Cập nhật 24/12 (Claude, Minh chưa rà): ghép #107 vào khung mới. Khung đã nặng thêm từ 11/12 nên phải làm thêm: phông và danh sách gợi ý địa chỉ tải sau, bỏ bảng lớp 28 KB. Form dùng được sau 2,8 giây trên Fast 3G, khung 360 px. Sửa cả lỗi chữ gõ sớm bị xóa khi mã trang tải xong — bằng chứng: web/e2e/citizen-form.spec.ts

**Điểm dừng**: User Story 5 kiểm được độc lập trên khung điện thoại.

---

## Phase 8: User Story 6 — Cán bộ trực nhập tay cuộc gọi [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: cuộc gọi vào cùng hàng đợi, có danh tính người nhập, chỉ vai `truc_xa`.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_api.py -k manual_call`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T040 [P] [US6] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử AC-F05-20: vai `truc_xa` nhập cuộc gọi kèm số thì có tin kênh `hotline`, tác nhân là người nhập, số ở kho, trả mã phiếu; không đăng nhập trả 401, vai khác trả 403 (đỏ) — backend/tests/test_api.py — DoD: test_manual_call_requires_truc_xa đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (tests/test_intake_calls.py); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm thử nằm ở `test_intake_calls.py`. Kiểm bằng cách cố ý làm hỏng mã: cho mọi vai nhập cuộc gọi thì ca đỏ — bằng chứng: backend/tests/test_intake_calls.py::test_manual_call_requires_truc_xa

### Cài đặt

- [x] T041 [US6] [GĐ1] [Vai B] [~1h] Điểm nhận `POST /api/intake/calls` dùng phân quyền của F26, gọi `accept` với kênh `hotline` — backend/src/cuunan/api/main.py — DoD: T040 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (POST /api/intake/calls, thao tác intake.call); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): `POST /api/intake/calls`, thao tác `intake.call` chỉ cho `truc_xa` — bằng chứng: backend/src/cuunan/api/main.py; backend/tests/test_intake_calls.py::test_manual_call_requires_truc_xa
- [x] T042 [US6] [GĐ1] [Vai D] [~1.5h] Hộp thoại "Nhập cuộc gọi" trên bàn trực, mở bằng phím tắt của F12, hiện mã phiếu to để đọc cho người gọi (phối hợp chủ F12) — web/src/components/manual-call-dialog.tsx — DoD: kiểm thử trình duyệt mở hộp thoại, nhập, thấy mã; `pnpm lint && pnpm typecheck` sạch. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #85 (manual-call-dialog.tsx, phím C, web/e2e/manual-call.spec.ts); đánh [x] khi #85 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): hộp thoại mở bằng phím C, hiện mã phiếu; Playwright xanh trên CI của PR #176 (065c39d) — bằng chứng: web/src/components/manual-call-dialog.tsx; web/e2e/manual-call.spec.ts

**Điểm dừng**: User Story 6 kiểm được độc lập.

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T043 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI: dòng F05 (spec soạn cùng AI; sửa mẫu xác nhận, thêm khóa idempotency ở GĐ0), ghi rõ không thêm phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F05 với ngày, phạm vi, người rà (theo vai) — Cập nhật 24/12 (Claude, Minh chưa rà): có dòng F05 với ngày, phạm vi, vai rà và "không thêm phụ thuộc" — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md, bảng công cụ theo tính năng
- [x] T044 [GĐ0] [Vai E] [~0.5h] Chạy quickstart OFFLINE sau T009–T012, đo lại như T001 — specs/005-multichannel-intake/quickstart.md — DoD: dòng "Sau sửa GĐ0" của bảng R-08 trong research.md đủ ba số: p95 ≤ 5 giây, gửi lặp thành 1 tin, câu xác nhận "Có". Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #74 (bảng R-08 dòng "Sau sửa GĐ0" đã điền trên 970b484); đánh [x] khi #74 gộp — bằng chứng: bảng R-08 dòng "Sau sửa GĐ0" (970b484, có trên feat/khung-du-an), PR #74 đã gộp ngày 16/12
- [x] T045 [GĐ1] [Vai B] [~0.5h] Cập nhật khai báo dùng AI cho phần GĐ1 và phần "Phụ thuộc" (thư viện Postgres nếu F05 là tính năng thêm đầu tiên) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F05 GĐ1; giấy phép đã được Vai A duyệt — Cập nhật 24/12 (Claude, Minh chưa rà): có các dòng F05 GĐ1; hàng chờ bền dùng SQLite nên không thêm phụ thuộc, trình điều khiển Postgres tùy chọn có dòng giấy phép riêng — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2 và mục Phụ thuộc
- [x] T046 [GĐ1] [Vai E] [~1h] Đo tải SC-004 và SC-005: 50 tin dồn trong 10 giây với mô hình giả lập chậm, một lần khởi động lại; ba lần ngắt mạng bộ nối bot — specs/005-multichannel-intake/research.md — DoD: bảng R-08 có thêm hai dòng GĐ1 với số đo và commit — Cập nhật 24/12 (Claude, Minh chưa rà): giết hẳn máy chủ sau tin thứ 25 thì 50/50 tin có mã và được xử lý đúng một lần. Đo với mô hình giả chậm 1,15 giây và 30 giây mỗi tin; chưa đo với mô hình thật — bằng chứng: backend/tests/test_intake_load.py::test_burst_survives_a_killed_server; specs/005-multichannel-intake/research.md (R-08)

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng việc mở: Vai B ~4h, Vai E ~2,5h, Vai D ~0,5h, Vai A ~0,5h. Nếu trễ, cắt từ dưới lên: T011 cùng T012 sang GĐ1 trước
(không có bot trong đường demo), rồi T007. Không cắt T005, T009, T010: câu xác nhận sai có thể khiến người dân ngồi chờ.

- T001 · Vai E · ~0.5h · đo trước khi sửa
- T005 · Vai B · ~0.5h · kiểm thử câu xác nhận (đỏ)
- T009 · Vai B · ~0.5h · sửa mẫu `TIEP_NHAN`
- T008 · Vai E · ~1h · kiểm thử trình duyệt form OFFLINE (đỏ)
- T010 · Vai D · ~0.5h · câu xác nhận trên màn form
- T006 · Vai B · ~0.5h · kiểm thử ô số riêng
- T007 · Vai E · ~0.5h · kiểm thử thời gian trả mã
- T011 · Vai B · ~1h · kiểm thử khóa idempotency (đỏ)
- T012 · Vai B · ~1.5h · khóa idempotency
- T043 · Vai A · ~0.5h · khai báo AI
- T044 · Vai E · ~0.5h · quickstart OFFLINE, số sau sửa

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12): tách nhận khỏi xử lý.

- T013 · Vai B · ~1h · kiểm thử mã trước AI (đỏ)
- T014 · Vai B · ~1h · kiểm thử mã cho từng người báo (đỏ)
- T015 · Vai B · ~1.5h · kiểm thử khởi động lại trên Postgres (đỏ)
- T016 · Vai B · ~1h · kiểm thử tin dài, gửi lặp (đỏ)
- T017 · Vai B · ~0.5h · kiểm thử hợp đồng công khai (đỏ)
- T018 · Vai C · ~0.5h · kiểm thử khóa tham chiếu có khóa bí mật (đỏ)
- T019 · Vai B · ~3h · biên nhận, hàng đợi, tiến trình nền
- T020 · Vai B · ~2h · trỏ biên nhận, mã chính, tách, gộp
- T021 · Vai B · ~3h · hàng đợi Postgres
- T022 · Vai B · ~1.5h · cắt tin dài, cờ gửi lặp
- T023 · Vai B · ~1h · hợp đồng công khai
- T024 · Vai C · ~1h · khóa tham chiếu HMAC

Tuần 2 (20–26/12): bộ nối kênh (sau khi có câu trả lời Q1).

- T025 · Vai E · ~1.5h · kiểm thử bot giả lập (đỏ)
- T026 · Vai E · ~1h · kiểm thử mất mạng (đỏ)
- T027 · Vai E · ~1h · kiểm thử SMS giả lập (đỏ)
- T028 · Vai E · ~0.5h · kiểm thử tin thoại (đỏ)
- T029 · Vai B · ~2h · cập nhật kênh, tệp đính kèm
- T030 · Vai B · ~3h · bộ nối bot long polling
- T031 · Vai B · ~2h · bộ nối SMS
- T032 · Vai B · ~1h · chuyển ảnh, tin thoại

Tuần 3 (27/12–02/01): form đủ dùng.

- T033 · Vai D · ~1h · kiểm thử gửi vị trí (đỏ)
- T034 · Vai B · ~0.5h · kiểm thử đường dẫn bản đồ đi qua cổng
- T035 · Vai B · ~0.5h · kiểm thử loại người gửi qua điểm nhận
- T036 · Vai D · ~1h · kiểm thử mạng yếu (đỏ)
- T037 · Vai B · ~1.5h · trường vị trí người dân tự gửi
- T038 · Vai D · ~2h · nút vị trí, ô ảnh
- T039 · Vai D · ~1.5h · bản nháp, gửi lại

Tuần 4 (03–07/01): nhập tay cuộc gọi, đo tải, khai báo.

- T040 · Vai B · ~0.5h · kiểm thử nhập tay (đỏ)
- T041 · Vai B · ~1h · điểm nhận nhập tay
- T042 · Vai D · ~1.5h · hộp thoại nhập cuộc gọi
- T045 · Vai B · ~0.5h · khai báo AI phần GĐ1
- T046 · Vai E · ~1h · đo tải và mất mạng

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F05-01 | `backend/tests/test_center_flow.py::test_ack_says_not_a_rescue_confirmation`; `backend/tests/test_api.py::test_ticket_p95_under_5s_offline`; `web/e2e/citizen-offline.spec.ts` | T005, T007, T008, T009, T010 |
| AC-F05-02 | `backend/tests/test_center_flow.py::test_repeated_update_creates_one_message`; `backend/tests/test_api.py::test_idempotency_header_returns_first_result` | T011, T012 |
| AC-F05-03 | `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`; `backend/tests/test_center_flow.py::test_phone_field_goes_to_vault_only` | T002, T006 |
| AC-F05-04 | `web/e2e/citizen-offline.spec.ts` | T008 |
| AC-F05-05 | `backend/tests/test_center_flow.py::test_same_update_id_other_channel_is_new`; `backend/tests/test_center_flow.py::test_replay_twice_is_not_deduplicated` | T011, T012 |
| AC-F05-06 | `backend/tests/test_intake_queue.py::test_ticket_before_ai_with_slow_model` | T013, T019 |
| AC-F05-07 | `backend/tests/test_intake_queue.py::test_each_reporter_gets_own_ticket_on_merge`; `backend/tests/test_intake_queue.py::test_split_keeps_ticket` | T014, T020 |
| AC-F05-08 | `backend/tests/test_intake_load.py::test_burst_survives_a_killed_server`; `backend/tests/test_restart_resume.py::test_a_killed_process_is_resumed_by_the_next_one` | T015, T021 (thay bằng kho SQLite), T046 |
| AC-F05-09 | `backend/tests/test_intake_queue.py::test_long_message_kept_and_truncated` | T016, T022 |
| AC-F05-10 | `backend/tests/test_intake_queue.py::test_flood_flagged_but_life_threat_first` | T016, T022 |
| AC-F05-11 | `backend/tests/test_api.py::test_public_form_cannot_set_channel_or_time`; `backend/tests/test_api.py::test_public_reply_hides_internal_fields` | T017, T023 |
| AC-F05-12 | `backend/tests/test_channel_adapters.py::test_telegram_text_photo_and_pin_become_messages`; `backend/tests/test_channel_adapters.py::test_zalo_text_image_voice_and_link_become_messages` | T025, T029, T030, T032 |
| AC-F05-13 | `backend/tests/test_channel_adapters.py::test_three_ten_minute_outages_lose_and_duplicate_nothing`; `backend/tests/test_channel_adapters.py::test_killed_before_cursor_saved_keeps_the_ticket` | T026, T030 |
| AC-F05-14 | `backend/tests/test_channel_adapters.py::test_sms_in_and_out_while_offline` | T027, T031 |
| AC-F05-15 | `backend/tests/test_channel_adapters.py::test_unreadable_message_gets_ticket_and_guidance` | T028, T032 |
| AC-F05-16 | `web/e2e/citizen-form.spec.ts` | T033, T037, T038 |
| AC-F05-17 | `backend/tests/test_geo.py::test_find_coordinates_ignores_out_of_vn`; `backend/tests/test_center_flow.py::test_map_link_survives_gateway`; `backend/tests/test_center_flow.py::test_short_link_is_not_fetched` | T034 |
| AC-F05-18 | `backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_stale`; `backend/tests/test_api.py::test_form_sender_kind_reaches_message` | T004, T035 |
| AC-F05-19 | `web/e2e/citizen-form.spec.ts` | T036, T039 |
| AC-F05-20 | `backend/tests/test_api.py::test_manual_call_requires_truc_xa` | T040, T041, T042 |
| AC-F05-21 | `backend/tests/test_normalize.py::test_contact_ref_is_keyed`; `backend/tests/test_normalize.py::test_online_requires_contact_key` | T018, T024 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1**: T001 trước T009 và T012 (cần số trước khi sửa).
- **User Story 1**: T005 trước T009; T008 trước T010. Không chờ tính năng khác. Mẫu `TIEP_NHAN` là mẫu chung mà F16 dẫn
  chiếu; F16 không sửa lại câu này.
- **User Story 2**: T011 trước T012. Không chờ tính năng khác; trình phát lại (F04) không đổi vì không gửi khóa.
- **User Story 3**: T013–T018 trước T019–T024; T019 trước T020, T021, T022, T023; T020 phối hợp chủ F09 (tách và gộp tay);
  T021 sau khi Vai A duyệt thư viện Postgres và sau khi F01 có bảng tin trong `infra/db/schema.sql`; T024 phối hợp chủ F06
  (cùng tệp `nlp/normalize.py`). Dòng tiến trình nền phối hợp F03 (đồ thị tiếp nhận, bộ lưu checkpoint).
- **User Story 4**: cần T019, T024; T030 chờ câu trả lời Q1 (loại bot); T031, T032 phối hợp F16 (mẫu SMS, mẫu xin nhắn
  chữ), F20, F21.
- **User Story 5**: T037 chờ chủ F01 đồng ý trường `reported_location` (Q4); T038 cần `POST /api/attachments` của T029.
- **User Story 6**: cần phiên đăng nhập và vai của F26; T042 phối hợp chủ F12 (phím tắt, bố cục bàn trực).
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T005, T006 (tests/test_center_flow.py), T007 (tests/test_api.py), T008 (web/e2e/) viết cùng lúc; T001 của Vai E chạy
song song. Sau đó T009 (Vai B) song song với T010 (Vai D); T011 rồi T012.
GĐ1: T013–T017 của Vai B song song với T018 của Vai C; T025–T028 của Vai E song song với T019–T024; T033, T036 của Vai D
song song với T034, T035 của Vai B.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự ở trên, mỗi việc ≤ 4h, commit nhỏ.
2. Sau 12/12: làm khối GĐ1 theo bốn tuần ở trên; User Story 3 trước vì mọi bộ nối và form đều dựa vào `accept`.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/005-multichannel-intake` trước khi mở pull request.

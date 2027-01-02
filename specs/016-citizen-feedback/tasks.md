---
description: "Danh sách việc của F16 — Phản hồi người dân: mã phiếu và trạng thái"
---

# Tasks: F16 — Phản hồi người dân: mã phiếu và trạng thái

**Đầu vào (Input)**: `specs/016-citizen-feedback/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải đỏ trên
mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và giữ hành vi đó
khỏi bị phá khi sửa.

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

**Mục đích**: chụp số đo trước khi sửa, để so sau khi làm GĐ0.

- [x] T001 [GĐ0] [Vai E] [~0.5h] Đo trên commit hiện hành, chế độ OFFLINE: cho một sự vụ đi qua duyệt giao đội và đội bấm "Nhận", đếm tin có số phút trước `EN_ROUTE`, có tin `DOI_DANG_DEN` hay không; thử đóng một sự vụ `STALE` từ phía người báo — specs/016-citizen-feedback/research.md — DoD: dòng "Trước sửa GĐ0" của bảng R-07 có commit và đủ ba ô; chỉ dùng lệnh ở quickstart.md bước 2 — bằng chứng: research.md bảng R-07 dòng "Trước sửa GĐ0 (T001…)" (1914888, 11/12/2026, Hiếu Nguyễn, đoạn đo ở quickstart bước 2 chạy nguyên văn): 1 tin có số phút, có DOI_DANG_DEN, người báo chưa đóng được phiếu STALE

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: không có việc nền mới. Mẫu tin đã duyệt, cổng chính sách POL-002, điểm tra cứu và phép kiểm I5 đã có.

- [x] T002 [GĐ0] [Vai B] [~1h] Kho mẫu tin đã duyệt; hàm điền khe từ chối khe lạ hoặc thiếu; mọi tin có dòng tin tự động và số 112 — backend/src/cuunan/comms/templates.py — bằng chứng: backend/tests/policy/test_pol_002_citizen_template.py::test_template_slots_enforced
- [x] T003 [GĐ0] [Vai B] [~1h] Mọi tin cho người dân đi qua POL-002 trước khi vào hộp thư đi; tin ngoài mẫu cần người — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/policy/test_pol_002_citizen_template.py::test_free_text_needs_human
- [x] T004 [GĐ0] [Vai B] [~0.5h] Điểm tra cứu mã phiếu trả trạng thái công khai tiếng Việt — backend/src/cuunan/api/main.py — bằng chứng: backend/tests/test_api.py::test_post_message_and_ticket
- [x] T005 [GĐ0] [Vai B] [~0.5h] Sự vụ báo hộ quá hạn sang `STALE`, trạng thái công khai thành "Cần xác nhận còn nguy hiểm không" — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_stale

---

## Phase 3: User Story 1 — Tin trạng thái đúng lúc, không hứa giờ đến [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tin "đội đang tới" có kiểm thử; mẫu "đã giao đội" không còn số phút; tin của sự vụ phát lại không đi ra kênh
thật.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_citizen_feedback.py tests/test_center_flow.py tests/policy/`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-01 (khóa hành vi): sau khi đội bấm "Nhận", hộp thư đi có đúng một tin `DOI_DANG_DEN` mang mã phiếu của sự vụ, có dòng tin tự động và "112"; bản ghi `OUTBOX` có giờ cách lần chuyển `EN_ROUTE` ≤ 60 giây trên đồng hồ giả — backend/tests/test_citizen_feedback.py — DoD: test_en_route_message_sent xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (test_en_route_message_sent xanh) — bằng chứng: backend/tests/test_citizen_feedback.py::test_en_route_message_sent (7117782); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T007 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-05 (đỏ): sau khi chỉ huy duyệt, tin `DA_GIAO_DOI` không có chữ "phút" và không có chữ số nào ngoài mã phiếu; câu trùng với câu đã chốt ở spec mục Clarifications — backend/tests/test_citizen_feedback.py — DoD: test_assigned_message_has_no_eta đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (xfail strict chờ #67); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_citizen_feedback.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)
- [x] T008 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-06 (đỏ): hàm `is_deliverable` trả sai với tin kênh `replay`, đúng với tin kênh `zalo` và `sms` — backend/tests/test_citizen_feedback.py — DoD: test_replay_messages_not_deliverable đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (đỏ trước T010, nay xanh); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_citizen_feedback.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T009 [US1] [GĐ0] [Vai B] [~0.5h] Thay câu chữ mẫu `DA_GIAO_DOI` bằng câu đã chốt ("Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại."); làm trong cùng pull request với việc POL-009 của F18 (F18 bỏ khe giờ đến, F16 đưa câu chữ) để không hai người sửa một dòng — backend/src/cuunan/comms/templates.py — DoD: T007 xanh; test_template_slots_enforced cập nhật sang mẫu khác có khe và xanh. Cập nhật 11/12 (Hiếu Nguyễn): PR #67 (F18 POL-009) đã có đúng câu đã chốt; F16 không sửa dòng này — bằng chứng: backend/tests/policy/test_pol_002_citizen_template.py::test_template_slots_enforced (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T010 [US1] [GĐ0] [Vai B] [~0.5h] Thêm hàm `is_deliverable(msg)`: sai với kênh `replay`; mọi bộ nối kênh sau này phải gọi hàm này trước khi gửi — backend/src/cuunan/comms/delivery.py — DoD: T008 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (comms/delivery.py) — bằng chứng: backend/tests/test_citizen_feedback.py::test_replay_messages_not_deliverable; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T011 [US1] [GĐ0] [Vai E] [~0.5h] Sau khi luật POL-009 của F18 gộp, chạy kiểm thử AC-F16-02 của F18 (`test_eta_before_en_route_blocked`, `test_no_eta_promise_before_en_route`) trên nhánh tích hợp và ghi kết quả vào dòng AC-F16-02 của mục Hiện trạng — specs/016-citizen-feedback/spec.md — DoD: hai kiểm thử xanh; dòng AC-F16-02 có bằng chứng — bằng chứng: trên nhánh chung (fe1e9d8) `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_eta_before_en_route_blocked` và `::test_no_eta_promise_before_en_route` xanh; dòng AC-F16-02 đã ghi

**Điểm dừng**: User Story 1 kiểm được độc lập; quickstart.md bước 2 cho 0 tin có số phút trước `EN_ROUTE`.

---

## Phase 4: User Story 2 — Tra cứu mã phiếu [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tra cứu chỉ trả ba trường công khai; chấp nhận mã viết thường và khoảng trắng; báo "không tìm thấy" bằng
tiếng Việt.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_api.py -k ticket`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T012 [P] [US2] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-03 (khóa hành vi): khóa của câu trả lời tra cứu đúng bằng `ticket_code`, `status_vi`, `updated_at`; không có `contact_ref`, `priority`, `location`, `team`, nội dung tin — backend/tests/test_api.py — DoD: test_ticket_reply_has_only_public_fields xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (xanh); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_api.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)
- [x] T013 [P] [US2] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-07 (đỏ): mã viết thường có khoảng trắng hai đầu ra đúng sự vụ; mã không có trả 404 với câu "Không tìm thấy mã này" — backend/tests/test_api.py — DoD: test_ticket_lookup_normalises_and_404_vi đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (đỏ trước T014, nay xanh); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_api.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T014 [US2] [GĐ0] [Vai B] [~0.5h] `ticket_status` cắt khoảng trắng trước khi viết hoa; điểm `GET /api/tickets/{code}` bắt lỗi không tìm thấy và trả câu tiếng Việt, các điểm khác giữ câu chung — backend/src/cuunan/api/main.py — DoD: T012, T013 xanh; test_unknown_incident_404 vẫn xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (404 "Không tìm thấy mã này") — bằng chứng: backend/tests/test_api.py::test_unknown_incident_404 (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: User Story 2 kiểm được độc lập.

---

## Phase 5: User Story 3 — Người báo trả lời "đã an toàn" để đóng phiếu [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: người giữ mã phiếu trả lời được từ trang tra cứu; chỉ sự vụ `STALE` mới đóng; mọi lần đóng có tác nhân và
nhật ký.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_citizen_feedback.py tests/test_api.py -k reply` và
`cd web && pnpm test:e2e e2e/citizen-reply.spec.ts` (khi API đang chạy)

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T015 [P] [US3] [GĐ0] [Vai E] [~1h] Kiểm thử AC-F16-04 và AC-F16-10 (đỏ): sự vụ báo hộ sang `STALE`, người báo trả lời `an_toan` theo mã phiếu thì sự vụ sang `RESOLVED`; nhật ký có bản ghi `STATE:STALE->RESOLVED` với tác nhân người, mã tác nhân `dan:<mã phiếu>`, lý do "người dân báo an toàn"; hộp thư đi có `XAC_NHAN_AN_TOAN`; chuỗi băm không đứt — backend/tests/test_citizen_feedback.py — DoD: test_citizen_safe_reply_closes_stale đỏ — bằng chứng: backend/tests/test_citizen_feedback.py::test_citizen_safe_reply_on_stale_waits_for_callback (tên và kỳ vọng đổi theo quyết định Vai A 16/12/2026: người dân báo, cán bộ trực đóng); PR #76, đã gộp
- [x] T016 [P] [US3] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-08 (đỏ): sự vụ `STALE`, người báo trả lời `con_nguy_hiem` thì sự vụ sang `TRIAGED` và có quyết định xếp ưu tiên mới — backend/tests/test_citizen_feedback.py — DoD: test_citizen_danger_reply_requeues_stale đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (xanh sau T020); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_citizen_feedback.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)
- [x] T017 [P] [US3] [GĐ0] [Vai E] [~0.5h] Kiểm thử AC-F16-09 (đỏ): sự vụ `ASSIGNED` nhận `an_toan` thì không đổi trạng thái, có bản ghi `CITIZEN:REPLY`, câu trả về là `SE_GOI_LAI`; mã không có thì ném lỗi không tìm thấy, không sự vụ nào đổi — backend/tests/test_citizen_feedback.py — DoD: test_safe_reply_never_closes_active_incident đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (xanh sau T020); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_citizen_feedback.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)
- [x] T018 [P] [US3] [GĐ0] [Vai E] [~0.5h] Kiểm thử hợp đồng điểm trả lời (đỏ): 200 trả đúng bốn trường `ticket_code`, `status_vi`, `message_vi`, `closed`; 404 câu tiếng Việt; 422 khi `kind` lạ; không cần header danh tính — backend/tests/test_api.py — DoD: test_reply_endpoint_contract đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (xanh sau T021); đánh [x] khi #76 gộp — bằng chứng: kiểm thử theo DoD trong `backend/tests/test_api.py` trên feat/khung-du-an, PR #76 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)
- [x] T019 [P] [US3] [GĐ0] [Vai D] [~1h] Kiểm thử trình duyệt (đỏ): chặn mọi yêu cầu ra ngoài máy; tra một mã có thật thì thấy hai nút "Tôi đã an toàn", "Tôi vẫn còn nguy hiểm"; bấm một nút thì vùng thông báo đọc được câu trả về của máy chủ — web/e2e/citizen-reply.spec.ts — DoD: kiểm thử đỏ khi API chạy. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #83 (web/e2e/citizen-reply.spec.ts, xanh với API OFFLINE; viết cùng lúc với giao diện, chưa có lượt đỏ riêng); đánh [x] khi #83 gộp — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/citizen-reply.spec.ts`, ba ca chạy với máy chủ thật ở OFFLINE; ca viết sau T022 nên không có lượt đỏ trước; bỏ câu trả về của máy chủ thì ca đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

### Cài đặt

- [x] T020 [US3] [GĐ0] [Vai B] [~1.5h] `CommandCenter.citizen_reply(code, kind)` theo bảng ở contracts/ticket-http.md mục 2; tác nhân `Actor(HUMAN, "dan:<mã>", role=None)`; chuyển trạng thái qua `_walk`; `STALE → TRIAGED` gọi xếp lại ưu tiên; thêm bộ câu `REPLY_ACK` — backend/src/cuunan/service/center.py — DoD: T015, T016, T017 xanh; test_tick_raises_p1_alert_and_stale vẫn xanh — bằng chứng: `citizen_reply` trong backend/src/cuunan/service/center.py; PR #76, sửa theo quyết định Vai A 16/12/2026 ở PR #137, đã gộp
- [x] T021 [US3] [GĐ0] [Vai B] [~0.5h] Điểm `POST /api/tickets/{code}/reply` với `CitizenReplyIn`, `CitizenReplyOut` — backend/src/cuunan/api/main.py — DoD: T018 xanh; `pnpm gen:api` sinh lại kiểu. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #76 (kèm pnpm gen:api) — bằng chứng: backend/tests/test_api.py::test_reply_endpoint_contract; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T022 [US3] [GĐ0] [Vai D] [~1.5h] Hai nút trả lời dưới kết quả tra cứu, cao ≥ 44 px, hiện `message_vi` trong vùng `aria-live`; khi lỗi mạng hiện câu có "112" — web/src/components/citizen-portal.tsx — DoD: T019 xanh; `pnpm lint && pnpm typecheck` sạch. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #83 (hai nút cao 48 px, vùng role=status, câu có 112 khi lỗi); đánh [x] khi #83 gộp — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/citizen-reply.spec.ts`; bỏ "112" khỏi câu báo lỗi thì ca mất mạng đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

**Điểm dừng**: User Story 3 kiểm được độc lập; quickstart.md bước 3 đóng được một phiếu `STALE` từ trang tra cứu.

---

## Phase 6: User Story 4 — Câu trả lời ngắn về đúng sự vụ, mỗi người báo nhận tin của mình [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: gom việc gửi tin về một bảng trạng thái; định tuyến câu trả lời ngắn không qua gộp trùng; tin cho từng người
báo; thêm tin "đã xác minh" và "đang phân công lại".

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_citizen_feedback.py tests/test_reply_router.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T023 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F16-11 (đỏ): ba người báo một sự vụ qua bot giả lập bằng ba khóa liên lạc; khi sự vụ sang `EN_ROUTE`, có ba tin, mỗi tin mang mã phiếu của người nhận — backend/tests/test_citizen_feedback.py — DoD: test_each_reporter_gets_own_message đỏ — Cập nhật 11/12 (Hiếu Nguyễn): `test_each_reporter_gets_own_message` ở #94, còn xfail chờ biên nhận F05 và nối notifier ở #97. PR chưa gộp. — bằng chứng: kiểm thử viết đỏ trước, gộp qua #94 (f482539), mang `xfail(strict=True)`; chạy `--runxfail` trên nhánh chung (fe1e9d8) ngày 17/12 thì `backend/tests/test_citizen_feedback.py::test_each_reporter_gets_own_message` đỏ vì chỉ có 1 tin thay vì 3 (`assert 1 == 3`); ô tính năng còn mở
- [x] T024 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F16-12 (đỏ): sau tin hỏi lại, "CON", "con nguy hiem", "AN TOAN", "an toan roi", "15%" từ cùng khóa được ghi là câu trả lời của sự vụ, không tạo sự vụ mới, không có bản ghi gộp trùng; câu "nuoc len toi mai roi" trả `NOT_A_REPLY` — backend/tests/test_reply_router.py — DoD: test_short_reply_routed_not_fused đỏ — Cập nhật 11/12 (Hiếu Nguyễn): các biến thể câu ngắn và tin mới ở #94. Định tuyến thành phần đạt ở #97, ca tích hợp còn xfail. PR chưa gộp. — bằng chứng: kiểm thử viết đỏ trước, gộp qua #94 (f482539), mang `xfail(strict=True)`; chạy `--runxfail` trên nhánh chung (fe1e9d8) ngày 17/12 thì `backend/tests/test_reply_router.py::test_short_reply_routed_not_fused` đỏ vì bộ điều phối chưa có `reply_router` (cả 5 câu ngắn); ô tính năng còn mở
- [x] T025 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-13 (đỏ): khóa có hai sự vụ mở gửi "AN TOAN" thì nhận mẫu `CHON_MA` có cả hai mã, không sự vụ nào đóng — backend/tests/test_reply_router.py — DoD: test_two_open_incidents_ask_to_choose đỏ — Cập nhật 11/12 (Hiếu Nguyễn): `test_two_open_incidents_ask_to_choose` ở #94. Luồng chọn mã thành phần đạt ở #97, ca tích hợp còn xfail. PR chưa gộp. — bằng chứng: kiểm thử viết đỏ trước, gộp qua #94 (f482539), mang `xfail(strict=True)`; chạy `--runxfail` trên nhánh chung (fe1e9d8) ngày 17/12 thì `backend/tests/test_reply_router.py::test_two_open_incidents_ask_to_choose` đỏ vì bộ điều phối chưa có `reply_router`; ô tính năng còn mở
- [x] T026 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-14 (đỏ): sự vụ `TRIAGED` nhận "an toan" qua bot thì không đóng, có bằng chứng "người dân báo đã an toàn" và nằm trong hàng chờ duyệt — backend/tests/test_reply_router.py — DoD: test_safe_reply_on_active_goes_to_review đỏ — Cập nhật 11/12 (Hiếu Nguyễn): `test_safe_reply_on_active_goes_to_review` ở #94, còn xfail chờ nối cổng F05 và hàng duyệt ở T033. PR chưa gộp. — bằng chứng: kiểm thử viết đỏ trước, gộp qua #94 (f482539), mang `xfail(strict=True)`; chạy `--runxfail` trên nhánh chung (fe1e9d8) ngày 17/12 thì `backend/tests/test_reply_router.py::test_safe_reply_on_active_goes_to_review` đỏ vì bộ điều phối chưa có `accept` của cổng F05 (hợp đồng `specs/005-multichannel-intake/contracts/intake-gateway.md`); ô tính năng còn mở
- [x] T027 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-15 và AC-F16-16 (đỏ): sang `CONFIRMED` sau gọi lại thành công thì có tin `DA_XAC_MINH`; sự vụ có ba nguồn mà chưa gọi lại thì không có; đội báo không tiếp cận được thì có tin `PHAN_CONG_LAI` không có số phút — backend/tests/test_citizen_feedback.py — DoD: test_confirmed_and_blocked_messages đỏ — Cập nhật 11/12 (Hiếu Nguyễn): hai ca xác minh và phân công lại ở #94 còn xfail chờ gọi notifier sau `_walk`. Ca có nhiều nguồn nhưng chưa gọi lại đã đạt. PR chưa gộp. — bằng chứng: kiểm thử viết đỏ trước, gộp qua #94 (f482539), mang `xfail(strict=True)`; #159 (67355f0) sửa hai lời gọi đã lệch với mã (`step_triage` nhận thêm `msg_id`, báo không tiếp cận phải có lý do); chạy `--runxfail` trên 67355f0 ngày 17/12 thì `backend/tests/test_citizen_feedback.py::test_confirmed_and_blocked_messages` đỏ ở cả hai biến thể vì chưa có tin `DA_XAC_MINH` và `PHAN_CONG_LAI`; ô tính năng còn mở
- [x] T028 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử (đỏ): một lần đổi trạng thái đi qua nhiều trạng thái trung gian chỉ sinh tin cho trạng thái cuối; gọi lại cùng một lần chuyển hai lần không sinh tin thứ hai — backend/tests/test_citizen_feedback.py — DoD: test_one_message_per_public_transition đỏ — Cập nhật 11/12 (Hiếu Nguyễn): ca chuyển trạng thái công khai ở #94 còn xfail chờ notifier vào bộ điều phối. Chống xếp trùng được kiểm ở thành phần #97. PR chưa gộp. — bằng chứng: kiểm thử viết đỏ trước, gộp qua #94 (f482539), mang `xfail(strict=True)`; chạy `--runxfail` trên nhánh chung (fe1e9d8) ngày 17/12 thì `backend/tests/test_citizen_feedback.py::test_one_message_per_public_transition` đỏ vì bộ điều phối chưa có `notifier`; ô tính năng còn mở

### Cài đặt

- [x] T029 [US4] [GĐ1] [Vai B] [~3h] `CitizenNotifier` với bảng `STATUS_TEMPLATES`, gọi sau mỗi `_walk`; bỏ các lời gọi gửi tin rải rác trong `center.py` — backend/src/cuunan/comms/notifier.py — DoD: T027, T028 xanh; test_full_rescue_flow xanh — Cập nhật 11/12 (Hiếu Nguyễn): #97 thêm `CitizenNotifier` và khóa chống xếp trùng theo lần chuyển. Còn nối sau `_walk` và bỏ gửi rải rác trong `center.py`. PR chưa gộp — Cập nhật 19/12 (Claude, Minh chưa rà): chuyển sang khung qua #174 (230de07). `_walk` gọi `CitizenNotifier` sau mỗi lần chuyển công khai; các lời gọi gửi rải rác (`XAC_NHAN_AN_TOAN`, `DA_GIAO_DOI`, `DOI_DANG_DEN`, `CON_NGUY_HIEM`) đã bỏ. Khóa chống gửi trùng nằm trên bản ghi `OUTBOX` của nhật ký bền. Kiểm bằng cách cố ý làm hỏng: bỏ khóa theo thread của nút áp dụng phương án thì ca chạy lại nút hai lần đỏ. test_full_rescue_flow xanh trên CI của #174 — bằng chứng: backend/src/cuunan/comms/notifier.py; backend/src/cuunan/service/center.py; backend/tests/test_citizen_feedback.py::test_confirmed_and_blocked_messages; backend/tests/test_citizen_feedback.py::test_one_message_per_public_transition; backend/tests/test_restart_resume.py::test_running_the_apply_node_twice_changes_nothing
- [x] T030 [US4] [GĐ1] [Vai B] [~1h] Thêm mẫu `DA_XAC_MINH`, `PHAN_CONG_LAI`, `DOI_DANG_DEN_ETA` (khe giờ đến, chữ "ước lượng", chỉ ở `EN_ROUTE`), `CHON_MA` — backend/src/cuunan/comms/templates.py — DoD: mỗi mẫu có kiểm thử điền khe; POL-009 cho phép `DOI_DANG_DEN_ETA` chỉ ở `EN_ROUTE` — Cập nhật 11/12 (Hiếu Nguyễn): #97 thêm bốn mẫu trong `feedback_templates.py`, kiểm khe ETA ở `EN_ROUTE`. Còn phê duyệt và nối POL-002/POL-009. PR chưa gộp — Cập nhật 19/12 (Claude, Minh chưa rà): bốn mẫu ở `comms/feedback_templates.py`. #97 không có kiểm thử thành phần, nên thêm ngày 19/12 (c1c9910): mỗi mẫu có ca điền khe; đường gửi thật gắn khe giờ đến để POL-009 chặn trước `EN_ROUTE`. Kiểm bằng cách cố ý làm hỏng, cả bốn đều đỏ: bỏ điều kiện `EN_ROUTE`, bỏ khe giờ đến ở đường gửi, bỏ kiểm hai mã khác nhau, thêm số phút vào mẫu phân công lại. Câu chữ bốn mẫu còn chờ Vai A duyệt (T056) — bằng chứng: backend/src/cuunan/comms/feedback_templates.py; backend/tests/test_feedback_templates.py::test_status_templates_fill_only_the_ticket; backend/tests/test_feedback_templates.py::test_eta_template_says_estimate_and_needs_en_route; backend/tests/test_feedback_templates.py::test_choose_template_lists_two_distinct_valid_codes; backend/tests/test_feedback_templates.py::test_eta_message_before_en_route_is_blocked_by_pol009
- [x] T031 [US4] [GĐ1] [Vai B] [~2h] Gửi tin cho từng người báo theo biên nhận của F05, mỗi tin mang mã của người đó — backend/src/cuunan/comms/notifier.py — DoD: T023 xanh — Cập nhật 11/12 (Hiếu Nguyễn): #97 tạo tin theo từng biên nhận và mã riêng. Còn nối nguồn biên nhận F05 và hộp thư đi của bộ điều phối. PR chưa gộp — Cập nhật 19/12 (Claude, Minh chưa rà): người nhận lấy từ biên nhận F05 của từng tin; mã phiếu của từng người báo được lấy lại từ `MSG:RECEIVED` sau khi khởi động lại. Kiểm bằng cách cố ý làm hỏng: bỏ phần lấy lại mã thì ca khởi động lại đỏ — bằng chứng: backend/tests/test_citizen_feedback.py::test_each_reporter_gets_own_message; backend/tests/test_restart_resume.py::test_reporters_keep_their_ticket_codes_after_a_restart
- [x] T032 [US4] [GĐ1] [Vai B] [~3h] `ReplyRouter`: nhận dạng bằng quy tắc, bảng `reply_prompt`, ghi `CitizenReply`, gửi `CHON_MA` khi nhiều sự vụ — backend/src/cuunan/comms/replies.py — DoD: T024, T025 xanh — Cập nhật 11/12 (Hiếu Nguyễn): #97 thêm `ReplyRouter`, lưu lần hỏi và câu trả lời trong bộ nhớ, xử lý chọn mã và ghi pin. Còn nối nguồn hỏi và cổng F05 ở T033. PR chưa gộp — Cập nhật 19/12 (Claude, Minh chưa rà): bản ghi trả lời lưu trong kho (`citizen_replies`, cả SQLite). `CHON_MA` chờ Vai A duyệt (T056) — bằng chứng: backend/src/cuunan/comms/replies.py; backend/tests/test_reply_router.py::test_short_reply_routed_not_fused; backend/tests/test_reply_router.py::test_two_open_incidents_ask_to_choose; backend/tests/test_reply_router.py::test_bot_reply_retry_returns_same_result
- [x] T033 [US4] [GĐ1] [Vai B] [~1.5h] Nối `ReplyRouter` vào hàm nhận của cổng F05 trước hàng đợi xử lý; câu "an toàn" tới sự vụ đang xử lý thêm bằng chứng và đưa vào hàng chờ duyệt của F13 — backend/src/cuunan/service/center.py — DoD: T026 xanh; kiểm thử của F05 vẫn xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #99 (nhánh feat/hieu-nguyen-f16-t033, xếp trên nhánh tích hợp nháp integ/hieu-nguyen-gd1 #98): ReplyRouter nối trước hàng đợi F05, CitizenNotifier sau lần chuyển trạng thái công khai; 12 ca xfail của #94 xanh; CI 4/4. Đánh [x] khi #76, #85, #94, #97, #99 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): theo quyết định 16/12 "Dân báo, người trực đóng": câu "an toàn" qua bot không tự đóng sự vụ mà dùng `note_citizen_safe` của F32, ghi bằng chứng, bật cờ gọi lại và đưa sự vụ đã xếp mức vào hàng duyệt. Kiểm thử F05 xanh trên CI của #174 — bằng chứng: backend/src/cuunan/service/center.py; backend/tests/test_reply_router.py::test_safe_reply_on_active_goes_to_review; backend/tests/test_reply_router.py::test_safe_reply_while_team_en_route_flags_a_callback; backend/tests/test_intake_http.py

**Điểm dừng**: User Story 4 kiểm được độc lập bằng bot giả lập.

---

## Phase 7: User Story 5 — Tin đi tới nơi dù kênh chập chờn, không gửi trùng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: hàng đợi tin ra bền, có thử lại và chống gửi trùng; bản tin SMS viết sẵn; rơi về SMS; bàn trực thấy tin chưa
gửi được.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_outbound_queue.py tests/test_templates.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T034 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F16-17 (đỏ): bộ nối giả lập lỗi tạm thời hai lần thì tin `DOI_DANG_DEN` tới nơi đúng một lần sau lần thử thứ ba; khóa chống gửi trùng chặn dòng thứ hai cùng khóa — backend/tests/test_outbound_queue.py — DoD: test_transient_failure_retried_once_delivered đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở b0de32a (chưa có hàng đợi), xanh ở 9b2d050 — bằng chứng: backend/tests/test_outbound_queue.py::test_transient_failure_retried_once_delivered, ::test_backoff_then_undelivered_after_five_attempts; cố ý làm hỏng dãy chờ, bỏ thử lại, bỏ khóa chống trùng, bỏ lọc trạng thái thì đỏ.
- [x] T035 [P] [US5] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-18 (đỏ): mọi mẫu, điền khe dài nhất, trường SMS chỉ có ký tự ASCII in được, ≤ 160 ký tự, có mã phiếu và "112" — backend/tests/test_templates.py — DoD: test_every_template_sms_fits_160_ascii đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở 5918e06 (chưa có bản SMS), xanh ở a1a4c26 — bằng chứng: backend/tests/test_templates.py::test_every_template_sms_fits_160_ascii (mã phiếu 6 ký tự, giờ đến 3 chữ số, 5 mã ở tin hỏi chọn mã); cố ý bỏ bước bỏ dấu thì đỏ.
- [x] T036 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F16-19 (đỏ): bộ nối mẫu tin nhà cung cấp trả "chưa duyệt" thì tin rơi về SMS khi có số; không có số thì dòng ở trạng thái `chua_gui_duoc` và có bản ghi `OUTBOX:FAILED` — backend/tests/test_outbound_queue.py — DoD: test_fallback_to_sms_then_undelivered đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở b0de32a, xanh ở 9b2d050 — bằng chứng: backend/tests/test_outbound_queue.py::test_fallback_to_sms_then_undelivered; cố ý tắt rơi về SMS, bỏ `OUTBOX:FAILED`, bỏ bản SMS trên dòng thì đỏ.
- [x] T037 [P] [US5] [GĐ1] [Vai B] [~1h] Kiểm thử Postgres (đỏ, cần dịch vụ Postgres): dừng tiến trình gửi giữa chừng rồi chạy lại, mỗi tin được gửi đúng một lần; tin được ghi trong cùng giao dịch với lần đổi trạng thái — backend/tests/test_outbound_queue_pg.py — DoD: test_outbox_survives_restart_pg đỏ — Cập nhật 22/12 (Claude, Minh chưa rà): đỏ ở c915825 (`ModuleNotFoundError: cuunan.comms.pg_outbound`), xanh sau c991418, chạy trên CSDL dựng từ ảnh `infra/db` trong Docker trên máy. Thêm ca giữ dòng nguyên tử và bỏ qua dòng đang khóa (2a0c1c6) sau khi một lượt cố ý phá sống sót. 9/9 lượt cố ý phá đều đỏ: không đánh dấu khi giữ, không lấy lại dòng quá hạn giữ, bỏ hạn giữ, bỏ giao dịch của `add_all`, bỏ khóa chống gửi trùng, `save` không đổi kênh, bỏ `SKIP LOCKED`, bỏ khóa dòng, cho ứng dụng quyền xóa. Phần "cùng giao dịch với lần đổi trạng thái" mới ở mức các tin của một lần chuyển (`add_all`), vì kho sự vụ còn ở SQLite — bằng chứng: `backend/tests/test_outbound_queue_pg.py::test_outbox_survives_restart_pg`, `backend/tests/test_outbound_queue_pg.py::test_a_claim_is_atomic_and_skips_locked_rows_pg`, `backend/tests/test_outbound_queue_pg.py::test_messages_of_one_transition_are_written_together_pg`

### Cài đặt

- [x] T038 [US5] [GĐ1] [Vai B] [~3h] `OutboundItem`, `OutboundWorker` bản bộ nhớ: lấy dòng, gọi bộ nối, thử lại có lùi, rơi về SMS, `chua_gui_duoc` — backend/src/cuunan/comms/outbound.py — DoD: T034, T036 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): `backend/src/cuunan/comms/outbound.py` (`MemoryOutbox`, `OutboundWorker`), gắn ở `CommandCenter._queue_outbound`, `outbound_worker`; dòng nằm trong kho dưới khóa kho nên kho SQLite giữ qua lần tắt máy — bằng chứng: T034, T036 xanh; backend/tests/test_outbound_queue.py::test_rows_survive_a_restart_and_a_half_sent_row_is_retried; 15 lần cố ý làm hỏng mã đều đỏ. Rơi về SMS đổi chính dòng sang kênh SMS thay vì thêm dòng (contracts/outbound-queue.md, ghi chú 19/12); tin phát lại không bao giờ đến hạn gửi (`is_deliverable`).
- [x] T039 [US5] [GĐ1] [Vai B] [~2h] Bản Postgres: bảng `citizen_outbox`, khóa hàng bỏ qua hàng đang khóa, ghi trong giao dịch đổi trạng thái — backend/src/cuunan/comms/pg_outbound.py — DoD: T037 xanh; bảng thêm vào infra/db/schema.sql — Cập nhật 22/12 (Claude, Minh chưa rà): `PgOutbox` cùng giao diện với `MemoryOutbox`, giữ dòng bằng `FOR UPDATE SKIP LOCKED` kèm hạn giữ `CLAIM_LEASE`; bảng `citizen_outbox` trong `infra/db/schema.sql`; job `pilot-db` của CI chạy thêm `tests/test_outbound_queue_pg.py`. Bộ kiểm thử thí điểm như CI chạy trên máy: 92 đạt — bằng chứng: T037 xanh; `backend/tests/test_outbound_queue_pg.py::test_retry_and_fallback_state_round_trips_pg`
- [x] T040 [US5] [GĐ1] [Vai B] [~1.5h] Viết trường SMS không dấu cho mọi mẫu (câu do Vai A duyệt ở T056); bộ nối SMS gửi trường này — backend/src/cuunan/comms/templates.py — DoD: T035 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): `sms_text` ở `backend/src/cuunan/comms/templates.py`: câu đã duyệt bỏ dấu, dòng tin tự động ngắn "Tin tu dong. Khan cap goi 112." (câu Vai A duyệt cho tin điểm danh 19/12); mỗi dòng hàng đợi mang bản này, bộ nối SMS gửi nó; tin hỏi chọn mã liệt kê tối đa 5 mã — bằng chứng: T035 xanh; backend/tests/test_outbound_queue.py::test_fallback_to_sms_then_undelivered kiểm bộ nối SMS nhận đúng bản không dấu. Câu SMS chờ Vai A duyệt ở T056.
- [x] T041 [US5] [GĐ1] [Vai B] [~1.5h] Giao diện bộ nối mẫu tin nhà cung cấp và bản giả lập có nhãn "mô phỏng" — backend/src/cuunan/comms/channels/fake_template.py — DoD: T036 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): `backend/src/cuunan/comms/channels/fake_template.py` (`FakeTemplateAdapter.send_template`, nhãn "mô phỏng"); `GET /api/outbox/delivery` cho bàn trực trạng thái gửi và cờ `simulated` — bằng chứng: T036 xanh; backend/tests/test_outbound_queue.py::test_desk_sees_delivery_status_without_contact_or_text.
- [x] T042 [US5] [GĐ1] [Vai D] [~1.5h] Hộp thư đi trên bàn trực có cột trạng thái gửi, lọc "chưa gửi được" (phối hợp chủ F12) — web/src/components/console/reports-view.tsx — DoD: kiểm thử giao diện đọc được nhãn trạng thái; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/outbox-delivery.spec.ts`

**Điểm dừng**: User Story 5 kiểm được độc lập bằng bản giả lập, không cần mạng.

---

## Phase 8: User Story 6 — Hướng dẫn trong lúc chờ, hỏi pin, "lần cuối thấy" [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: mẫu hướng dẫn đã duyệt; hỏi pin một lần; ghi "lần cuối thấy" mà không đổi mức ưu tiên.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_citizen_feedback.py tests/test_reply_router.py -k "guidance or battery"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T043 [P] [US6] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-20 (đỏ): sự vụ mới có dấu hiệu nguy hiểm tính mạng nhận `TIEP_NHAN` rồi `HUONG_DAN_CHO`; sự vụ không có dấu hiệu thì không nhận — backend/tests/test_citizen_feedback.py — DoD: test_wait_guidance_after_ack_for_life_threat đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở eb320bd (chưa có `HUONG_DAN_CHO`), xanh sau 29a25df; thêm ca không có dấu hiệu nguy hiểm thì không nhận (`test_no_wait_guidance_without_life_threat`) và ca người thân chỉ nhận hướng dẫn, không bị hỏi pin (`test_battery_question_goes_to_the_person_at_risk_only`) — bằng chứng: `backend/tests/test_citizen_feedback.py::test_wait_guidance_after_ack_for_life_threat`
- [x] T044 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F16-21 (đỏ): trả lời "15%" sau tin `HOI_PIN` thì sự vụ có `last_seen` với pin 15 và giờ nhận; giao diện sự vụ có cờ pin yếu; mức ưu tiên và điểm không đổi — backend/tests/test_reply_router.py — DoD: test_battery_reply_sets_last_seen_not_priority đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở eb320bd (`KeyError: 'last_seen'`), xanh sau 29a25df; kiểm cả sự kiện `incident.upserted` cho bàn trực, câu trả lời mới hơn ghi đè, đọc qua `GET /api/incidents/{id}`; cờ trên giao diện là T048 — bằng chứng: `backend/tests/test_reply_router.py::test_battery_reply_sets_last_seen_not_priority`, `test_battery_without_a_question_is_not_a_reply`
- [x] T045 [P] [US6] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-22 (đỏ): không trả lời câu hỏi pin, quá 10 phút trên đồng hồ giả, không có tin `HOI_PIN` thứ hai trong cùng sự vụ — backend/tests/test_citizen_feedback.py — DoD: test_battery_asked_at_most_once đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở eb320bd, xanh sau 29a25df; đồng hồ giả qua 11 phút, tin mới của cùng người vào cùng sự vụ chỉ kéo theo tin xác nhận — bằng chứng: `backend/tests/test_citizen_feedback.py::test_battery_asked_at_most_once`

### Cài đặt

- [x] T046 [US6] [GĐ1] [Vai B] [~1h] Mẫu `HUONG_DAN_CHO`, `HOI_PIN`; gửi sau tin xác nhận khi sự vụ có dấu hiệu nguy hiểm tính mạng; ghi `reply_prompt` — backend/src/cuunan/comms/notifier.py — DoD: T043, T045 xanh — Cập nhật 19/12 (Claude, Minh chưa rà): làm ở `CommandCenter._wait_guidance` (`backend/src/cuunan/service/center.py`), gọi sau tin xác nhận trong `step_notify`, không ở notifier.py: tin xác nhận gửi từ đây. Luật kích hoạt là có luật `R_TINH_MANG_*` trong quyết định xếp mức. Mỗi câu một lần mỗi sự vụ bằng khóa chống lặp trong nhật ký. `HOI_PIN` chỉ theo tin do chính người gặp nạn gửi qua kênh trả lời được và ghi `reply_prompt` (Vai A duyệt 22/12/2026) — bằng chứng: T043, T045 xanh ở 29a25df
- [x] T047 [US6] [GĐ1] [Vai B] [~2h] `LastSeen`, bảng `incident_last_seen`, trường chỉ đọc `last_seen` trong giao diện sự vụ — backend/src/cuunan/comms/models.py — DoD: T044 xanh; F11 không đọc bảng này — Cập nhật 19/12 (Claude, Minh chưa rà): `LastSeen` ở `backend/src/cuunan/comms/replies.py`; bảng `last_seen` của kho (SQLite giữ qua lần khởi động, một dòng mỗi sự vụ); `last_seen` chỉ đọc trong `incident_view` kèm `low_battery` khi pin ≤ 20%; xếp mức không đọc bảng này. Chưa có vị trí riêng trong `LastSeen` (nguồn `ghim_vi_tri`, `tin_moi`): vị trí sự vụ vẫn hiện như cũ. Khi làm, phát hiện và sửa lỗi kho SQLite không ghi được câu trả lời ngắn (PR #197) — bằng chứng: T044 xanh; `backend/tests/store/test_store_contract.py::test_last_seen_keeps_one_row_per_incident`
- [x] T048 [US6] [GĐ1] [Vai D] [~1h] Cờ "pin yếu" và dòng "lần cuối thấy" trong chi tiết sự vụ (phối hợp chủ F12) — web/src/components/console/incident-detail.tsx — DoD: kiểm thử giao diện đọc được cờ; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/detail-marks.spec.ts`

**Điểm dừng**: User Story 6 kiểm được độc lập.

---

## Phase 9: User Story 7 — Bộ mẫu tin có phiên bản và người duyệt, chặn dò mã [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: câu chữ là dữ liệu có phiên bản và người duyệt; mẫu chưa duyệt không đi; trang tra cứu chặn dò mã.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_templates.py tests/test_ticket_ratelimit.py -k "template or bruteforce"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T049 [P] [US7] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F16-23 (đỏ): bộ mẫu có một mẫu thiếu người duyệt thì cổng chính sách trả `HOI_NGUOI` và hộp thư đi không có tin; mẫu đã duyệt thì bản ghi `OUTBOX` có `template_id` và `template_version` — backend/tests/test_templates.py — DoD: test_unapproved_template_needs_human đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): đỏ ở ffa3232 (`ImportError: CATALOGUE`), xanh sau 7267469; thêm kiểm thử POL-002 theo phiên bản và người duyệt, và kiểm bộ nạp từ chối mẫu sai — bằng chứng: `backend/tests/test_templates.py::test_unapproved_template_needs_human`, `test_approved_template_logs_id_and_version`, `backend/tests/policy/test_pol_002_citizen_template.py::test_message_from_another_template_version_needs_human`; 9/9 lượt cố ý phá đều đỏ
- [x] T050 [P] [US7] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F16-24 (đỏ): 11 mã khác nhau trong một phút từ một địa chỉ thì lần thứ 11 trả 429 với câu có "112", điểm trả lời dùng chung giới hạn — backend/tests/test_api.py — DoD: test_ticket_bruteforce_locked đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #84 (tests/test_ticket_ratelimit.py, đỏ rồi xanh); đánh [x] khi #84 gộp — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: bộ giới hạn dò mã không khóa khi gặp mã khác nhau thứ 11 (ở api/ratelimit.py) thì `tests/test_ticket_ratelimit.py::test_ticket_bruteforce_locked` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T051 [US7] [GĐ1] [Vai B] [~2h] Tệp bộ mẫu `data/reference/mau-tin-nguoi-dan.toml` và bộ nạp kiểm bằng `MessageTemplate`; `APPROVED_TEMPLATES` đọc từ tệp — backend/src/cuunan/comms/templates.py — DoD: T049 phần nhật ký xanh; T035 vẫn xanh — Cập nhật 19/12 (Claude, Minh chưa rà): `data/reference/mau-tin-nguoi-dan.toml` (12 mẫu) và `load_catalogue` kiểm bằng `MessageTemplate`; bản SMS phải đúng là câu có dấu bỏ dấu, kết bằng dòng tin tự động; `APPROVED_TEMPLATES` dựng từ tệp. Bảng câu chữ trong `feedback_templates.py` bỏ, đọc từ bộ mẫu — bằng chứng: T049 phần nhật ký xanh; T035 (`test_every_template_sms_fits_160_ascii`) vẫn xanh
- [x] T052 [US7] [GĐ1] [Vai B] [~1h] POL-002 trả `HOI_NGUOI` cho mẫu thiếu người duyệt (phối hợp chủ F18) — backend/src/cuunan/policy/rules/pol_002_citizen_template.py — DoD: T049 xanh; kiểm thử POL-002 cũ vẫn xanh — Cập nhật 19/12 (Claude, Minh chưa rà): POL-002 trả `HOI_NGUOI` khi mẫu không có người duyệt hoặc tin mang phiên bản khác bản đã duyệt; nâng phiên bản bộ luật — bằng chứng: T049 xanh; kiểm thử POL-002 cũ vẫn xanh
- [x] T053 [US7] [GĐ1] [Vai B] [~1.5h] Giới hạn theo cửa sổ trượt, khóa là băm địa chỉ người gọi, cho tra cứu và trả lời — backend/src/cuunan/api/ratelimit.py — DoD: T050 xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #84 (api/ratelimit.py, cửa sổ trượt 60 giây, 10 mã khác nhau, khóa theo băm địa chỉ) — bằng chứng: backend/tests/test_ticket_ratelimit.py::test_ticket_bruteforce_locked; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: User Story 7 kiểm được độc lập.

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T054 [GĐ0] [Vai E] [~0.5h] Chạy quickstart.md ở chế độ OFFLINE sau khi xong GĐ0, điền dòng "Sau sửa GĐ0" của bảng R-07, cập nhật mục Hiện trạng của spec — specs/016-citizen-feedback/research.md — DoD: bảng đủ hai dòng; mọi việc GĐ0 đã tick có bằng chứng — Cập nhật 22/12 (Claude, Minh chưa rà): chạy đoạn đo ở quickstart.md bước 2, không sửa đoạn đo, trên `929f23f` ở chế độ OFFLINE: 0 tin có số phút trước `EN_ROUTE` (trước là 1), có `DOI_DANG_DEN`, người báo trả lời được. Mục Hiện trạng: AC-F16-01, 03, 05, 06, 07 sang Đạt; AC-F16-09 còn phần web (T019, T022 của Vai D) — bằng chứng: research.md bảng R-07 dòng T054; spec.md mục Hiện trạng
- [x] T055 [GĐ0] [Vai A] [~0.5h] Khai báo phần dùng AI khi viết spec và mã GĐ0 của F16 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F16 ngày 10–11/12/2026 — Cập nhật 22/12 (Claude, Minh chưa rà): sổ khai báo đã có các dòng F16 ngày 10–11/12/2026: gói spec F16 (PR #24, mục 1), câu xác nhận và tra cứu mã phiếu (Codex, 11/12), gỡ yêu cầu gọi lại của T033 (Codex, 11/12), dòng đối chiếu F16 ở mục 2.1. Ô "công cụ AI" của gói spec còn chờ chủ spec điền — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 1, mục 2 và mục 2.1
- [ ] T056 [GĐ1] [Vai A] [~1h] Duyệt câu chữ mọi mẫu mới (có dấu và SMS), danh sách từ khóa trả lời, ngưỡng pin; ghi người duyệt và ngày vào bộ mẫu — data/reference/mau-tin-nguoi-dan.toml — DoD: không mẫu nào thiếu người duyệt; Q2, Q5 ở research.md có câu trả lời — Cập nhật 19/12 (Claude, Minh chưa rà): Vai A đã duyệt ngày 19/12/2026 câu chữ 12 mẫu (10 mẫu đang chạy giữ nguyên chữ, bản 1; `HUONG_DAN_CHO`, `HOI_PIN` nguyên văn), cách làm bản SMS (câu có dấu bỏ dấu, kết bằng "Tin tu dong. Khan cap goi 112.") và ngưỡng pin 20%; đã ghi `approved_by = "vai_a"`, `approved_on = 2026-12-19` vào bộ mẫu. Còn Q5 (từ khóa phương ngữ) chờ Vai C, Luân — Cập nhật 31/12 (Claude): rà lại, 15 mẫu và `DIEM_DANH` đều có người duyệt; đề xuất từ khóa có số đo, câu `DA_GIAO_DOI` bản 2 và duyệt năm câu `REPLY_ACK` ở research.md R-13 — Cập nhật 02/01/2027: Vai A duyệt câu `DA_GIAO_DOI` bản 2 và năm câu `REPLY_ACK`; còn Q5 (từ khóa phương ngữ) chờ Vai C, Luân nên để mở — Cập nhật 02/01/2027 (Claude theo Luân, Minh chưa rà): Q5 đã có trả lời ở research.md R-14 và đã vào mã; còn Vai A duyệt danh sách từ khóa — bằng chứng: backend/tests/test_reply_keywords_q5.py
- [x] T057 [GĐ1] [Vai E] [~1h] Đo SC-004 trên bộ 30 câu trả lời ngắn tổng hợp và SC-005 với bộ nối giả lập lỗi 20%; ghi kết quả — specs/016-citizen-feedback/research.md — DoD: có bảng số đo kèm commit; số chưa đạt ghi rõ, không làm tròn lên — Cập nhật 22/12 (Claude, Minh chưa rà): đo trên mã `118ba91`. SC-004: 30/30 câu về đúng sự vụ hoặc được hỏi lại, 0 sự vụ mới. SC-005: 1.000/1.000 tin "đội đang tới" tới đúng một lần, với tỉ lệ lỗi thật 0,200. Thêm 8 dạng ngoài danh sách từ khóa cho Q5: 0/8 được hiểu là câu trả lời, 8/8 gộp đúng sự vụ, 0 sự vụ mới. 7/7 lượt cố ý phá làm kiểm thử đỏ — bằng chứng: research.md mục R-11; `backend/tests/test_f16_success_criteria.py`
- [x] T058 [GĐ1] [Vai B] [~0.5h] Khai báo AI phần GĐ1 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F16 GĐ1; không thêm phụ thuộc mới ngoài thư viện Postgres dùng chung với F05 — Cập nhật 22/12 (Claude, Minh chưa rà): sổ khai báo có các dòng F16 GĐ1 ngày 19/12 (US5 bản bộ nhớ, chuyển nhánh #99, US6 và US7) và 22/12 (đo SC, bản Postgres). Không thêm phụ thuộc: `pg8000` đã có ở nhóm `pilot` của kho nhật ký thí điểm; bộ mẫu đọc bằng `tomllib` của thư viện chuẩn — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2
- [x] T059 [GĐ1] [Vai B] [~2h] Câu "vẫn còn nguy hiểm" cho sự vụ đã đóng hay bị bác bỏ, và câu trả lời khi sự vụ chưa lập xong (AC-F16-25, AC-F16-26) — backend/src/cuunan/service/center.py, backend/tests/test_citizen_feedback.py — DoD: người dân không nhận câu "đang xử lý" khi bàn trực không thấy gì — Cập nhật 25/12 (Claude, Minh chưa rà): tìm ra khi chạy `web/e2e/citizen-reply.spec.ts` với máy chủ đang bận — bằng chứng: tám ca đỏ trước khi sửa (404, không có tin mới, cờ không gỡ), xanh sau; tám lượt chèn lỗi cố ý đều có ca đỏ
- [x] T060 [GĐ1] [Vai B] [~2h] Người dân bấm "vẫn còn nguy hiểm" khi sự vụ còn mở thì bàn trực được báo ngay, và lời báo ở lại trên hàng đợi, phiếu và danh sách gọi lại tới khi có người gặp được họ — backend/src/cuunan/service/citizen_danger.py, web/src/lib/queue-flag.ts, web/src/components/console/incident-detail.tsx — DoD: nhãn "đã an toàn" cũ không che được lời kêu cứu mới — Thêm 02/01 khi soát bản ghép (Claude, Minh chưa rà) — bằng chứng: backend/tests/test_citizen_danger.py, web/e2e/phieu-dang-mo.spec.ts

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng việc mở: Vai B ~3,5h, Vai E ~5h, Vai D ~2,5h, Vai A ~0,5h. Nếu trễ, cắt từ dưới lên: T019 cùng T022 (giữ điểm trả lời ở
máy chủ, demo bằng tài liệu API), rồi T013, T014. Không cắt T007, T009: tin hứa giờ đến khi đội chưa nhận lệnh có thể khiến
người dân rời chỗ trú.

- T001 · Vai E · ~0.5h · đo trước khi sửa
- T007 · Vai E · ~0.5h · kiểm thử tin "đã giao đội" không có số phút (đỏ)
- T009 · Vai B · ~0.5h · câu chữ `DA_GIAO_DOI` (cùng pull request với POL-009)
- T006 · Vai E · ~0.5h · kiểm thử tin "đội đang tới"
- T008 · Vai E · ~0.5h · kiểm thử tin phát lại không gửi ra ngoài (đỏ)
- T010 · Vai B · ~0.5h · hàm `is_deliverable`
- T015 · Vai E · ~1h · kiểm thử đóng phiếu `STALE` (đỏ)
- T016 · Vai E · ~0.5h · kiểm thử mở lại phiếu (đỏ)
- T017 · Vai E · ~0.5h · kiểm thử không đóng sự vụ đang xử lý (đỏ)
- T018 · Vai E · ~0.5h · kiểm thử hợp đồng điểm trả lời (đỏ)
- T020 · Vai B · ~1.5h · `citizen_reply`
- T021 · Vai B · ~0.5h · điểm trả lời
- T019 · Vai D · ~1h · kiểm thử trình duyệt hai nút (đỏ)
- T022 · Vai D · ~1.5h · hai nút trên trang tra cứu
- T012 · Vai E · ~0.5h · kiểm thử ba trường công khai
- T013 · Vai E · ~0.5h · kiểm thử mã viết thường, 404 tiếng Việt (đỏ)
- T014 · Vai B · ~0.5h · chuẩn hóa mã, câu 404
- T011 · Vai E · ~0.5h · xác nhận AC-F16-02 sau khi POL-009 gộp
- T054 · Vai E · ~0.5h · đo sau sửa
- T055 · Vai A · ~0.5h · khai báo AI

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12): gom việc gửi tin, mẫu mới.

- T027 · Vai E · ~0.5h · kiểm thử tin xác minh, phân công lại (đỏ)
- T028 · Vai E · ~0.5h · kiểm thử một tin mỗi lần đổi trạng thái (đỏ)
- T029 · Vai B · ~3h · `CitizenNotifier`
- T030 · Vai B · ~1h · mẫu mới

Tuần 2 (20–26/12): câu trả lời ngắn, tin cho từng người báo (sau khi F05 có biên nhận).

- T023 · Vai E · ~1h · kiểm thử tin cho từng người báo (đỏ)
- T024 · Vai E · ~1h · kiểm thử định tuyến câu trả lời (đỏ)
- T025 · Vai E · ~0.5h · kiểm thử hỏi chọn mã (đỏ)
- T026 · Vai E · ~0.5h · kiểm thử "an toàn" tới sự vụ đang xử lý (đỏ)
- T031 · Vai B · ~2h · gửi theo biên nhận
- T032 · Vai B · ~3h · `ReplyRouter`
- T033 · Vai B · ~1.5h · nối vào cổng F05

Tuần 3 (27/12–02/01): hàng đợi tin ra, SMS.

- T034 · Vai E · ~1h · kiểm thử thử lại (đỏ)
- T035 · Vai E · ~0.5h · kiểm thử SMS 160 ký tự (đỏ)
- T036 · Vai E · ~1h · kiểm thử rơi về SMS (đỏ)
- T037 · Vai B · ~1h · kiểm thử Postgres (đỏ)
- T038 · Vai B · ~3h · hàng đợi bản bộ nhớ
- T039 · Vai B · ~2h · hàng đợi Postgres
- T040 · Vai B · ~1.5h · trường SMS
- T041 · Vai B · ~1.5h · bộ nối mẫu tin giả lập
- T042 · Vai D · ~1.5h · trạng thái gửi trên bàn trực

Tuần 4 (03–07/01): hướng dẫn chờ, pin, bộ mẫu, chặn dò mã, đo.

- T043 · Vai E · ~0.5h · kiểm thử hướng dẫn chờ (đỏ)
- T044 · Vai E · ~1h · kiểm thử pin, lần cuối thấy (đỏ)
- T045 · Vai E · ~0.5h · kiểm thử hỏi pin một lần (đỏ)
- T046 · Vai B · ~1h · mẫu hướng dẫn, hỏi pin
- T047 · Vai B · ~2h · `LastSeen`
- T048 · Vai D · ~1h · cờ pin yếu trên bàn trực
- T049 · Vai E · ~1h · kiểm thử mẫu chưa duyệt (đỏ)
- T050 · Vai E · ~0.5h · kiểm thử chặn dò mã (đỏ)
- T051 · Vai B · ~2h · bộ mẫu dạng tệp
- T052 · Vai B · ~1h · POL-002 đọc người duyệt
- T053 · Vai B · ~1.5h · giới hạn tra cứu
- T056 · Vai A · ~1h · duyệt câu chữ
- T057 · Vai E · ~1h · đo SC-004, SC-005
- T058 · Vai B · ~0.5h · khai báo AI phần GĐ1
- T059 · Vai B · ~2h · trả lời cho sự vụ đã đóng, bị bác bỏ hay chưa lập xong

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F16-01 | `backend/tests/test_citizen_feedback.py::test_en_route_message_sent` | T006 |
| AC-F16-02 | `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_no_eta_promise_before_en_route`; `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_eta_before_en_route_blocked` (cả hai do F18 viết) | T009, T011 |
| AC-F16-03 | `backend/tests/test_api.py::test_ticket_reply_has_only_public_fields` | T012, T014 |
| AC-F16-04 | `backend/tests/test_citizen_feedback.py::test_citizen_safe_reply_on_stale_waits_for_callback` | T015, T020 |
| AC-F16-05 | `backend/tests/test_citizen_feedback.py::test_assigned_message_has_no_eta` | T007, T009 |
| AC-F16-06 | `backend/tests/test_citizen_feedback.py::test_replay_messages_not_deliverable` | T008, T010 |
| AC-F16-07 | `backend/tests/test_api.py::test_ticket_lookup_normalises_and_404_vi` | T013, T014 |
| AC-F16-08 | `backend/tests/test_citizen_feedback.py::test_citizen_danger_reply_requeues_stale` | T016, T020 |
| AC-F16-09 | `backend/tests/test_citizen_feedback.py::test_safe_reply_never_closes_active_incident`; `backend/tests/test_api.py::test_reply_endpoint_contract`; `web/e2e/citizen-reply.spec.ts` | T017, T018, T019, T020, T021, T022 |
| AC-F16-10 | `backend/tests/test_citizen_feedback.py::test_citizen_safe_reply_on_stale_waits_for_callback` | T015, T020 |
| AC-F16-11 | `backend/tests/test_citizen_feedback.py::test_each_reporter_gets_own_message` | T023, T031 |
| AC-F16-12 | `backend/tests/test_reply_router.py::test_short_reply_routed_not_fused` | T024, T032, T033 |
| AC-F16-13 | `backend/tests/test_reply_router.py::test_two_open_incidents_ask_to_choose` | T025, T032 |
| AC-F16-14 | `backend/tests/test_reply_router.py::test_safe_reply_on_active_goes_to_review` | T026, T033 |
| AC-F16-15 | `backend/tests/test_citizen_feedback.py::test_confirmed_and_blocked_messages` | T027, T029, T030 |
| AC-F16-16 | `backend/tests/test_citizen_feedback.py::test_confirmed_and_blocked_messages` | T027, T029, T030 |
| AC-F16-17 | `backend/tests/test_outbound_queue.py::test_transient_failure_retried_once_delivered`; `backend/tests/test_citizen_feedback.py::test_one_message_per_public_transition`; `backend/tests/test_outbound_queue_pg.py::test_outbox_survives_restart_pg` | T028, T034, T037, T038, T039 |
| AC-F16-18 | `backend/tests/test_templates.py::test_every_template_sms_fits_160_ascii` | T035, T040 |
| AC-F16-19 | `backend/tests/test_outbound_queue.py::test_fallback_to_sms_then_undelivered` | T036, T038, T041, T042 |
| AC-F16-20 | `backend/tests/test_citizen_feedback.py::test_wait_guidance_after_ack_for_life_threat` | T043, T046 |
| AC-F16-21 | `backend/tests/test_reply_router.py::test_battery_reply_sets_last_seen_not_priority` | T044, T047, T048 |
| AC-F16-22 | `backend/tests/test_citizen_feedback.py::test_battery_asked_at_most_once` | T045, T046 |
| AC-F16-23 | `backend/tests/test_templates.py::test_unapproved_template_needs_human` | T049, T051, T052 |
| AC-F16-24 | `backend/tests/test_ticket_ratelimit.py::test_ticket_bruteforce_locked` | T050, T053 |
| AC-F16-25 | `backend/tests/test_citizen_feedback.py::test_still_in_danger_after_closing_opens_a_new_incident` | T059 |
| AC-F16-26 | `backend/tests/test_citizen_feedback.py::test_reply_before_the_incident_exists_is_kept` | T059 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1**: T001 trước T009, T020 (cần số trước khi sửa).
- **User Story 1**: T007 trước T009; T008 trước T010. T009 làm cùng pull request với việc POL-009 của F18 (spec F18, PR #19):
  F18 bỏ khe giờ đến và thêm luật, F16 đưa câu chữ. T011 sau khi pull request đó gộp. AC-F16-06 cần trình phát lại tiêm tin
  với kênh `replay` (việc sửa kênh của F04, PR #20) để có tin phát lại thật mang kênh này; T008 kiểm hàm chặn độc lập.
- **User Story 2**: T012, T013 trước T014. Không chờ tính năng khác.
- **User Story 3**: T015–T018 trước T020, T021; T019 trước T022; T021 trước T022 (kiểu sinh lại). Đề nghị chủ F02 thêm bản ghi
  `CITIZEN:REPLY` vào danh mục (data-model.md mục 5).
- **User Story 4**: cần biên nhận từng lần tiếp nhận của F05 (F05 User Story 3) cho T031, T033; T029 trước T030, T031; T033
  phối hợp chủ F13 (hàng chờ duyệt) và chủ F05 (hàm nhận).
- **User Story 5**: T038 trước T039; T039 sau khi Vai A duyệt thư viện Postgres (dùng chung với F05); T041 phối hợp F30;
  T042 phối hợp chủ F12.
- **User Story 6**: cần T032 (`reply_prompt`); T047 phối hợp chủ F38 (sổ trạng thái hộ đọc `last_seen`); T048 phối hợp F12.
- **User Story 7**: T051 trước T052; T052 phối hợp chủ F18; T053 cần cấu hình proxy tin cậy của F27 trên bản công khai.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T006, T007, T008, T015, T016, T017 (tests/test_citizen_feedback.py), T012, T013, T018 (tests/test_api.py) do Vai E viết
cùng lúc; T019 của Vai D song song. Sau đó T009, T010, T020, T021, T014 của Vai B nối tiếp; T022 của Vai D song song với T020.
GĐ1: T027, T028, T023–T026 của Vai E song song với T029, T030 của Vai B; T034–T036 song song với T038; T042, T048 của Vai D
song song với phần backend.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự ở trên, mỗi việc ≤ 4h, commit nhỏ.
2. Sau 12/12: làm khối GĐ1 theo bốn tuần ở trên; User Story 4 trước vì mọi tin mới đều đi qua `CitizenNotifier`.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Câu chữ mẫu tin là cam kết với người dân: đổi câu phải qua Vai A, kể cả sửa lỗi chính tả.
- Chạy `python tools/check_specs.py --strict specs/016-citizen-feedback` trước khi mở pull request.

---
description: "Danh sách việc của F32 — Điểm danh an toàn do người kích hoạt"
---

# Tasks: F32 — Điểm danh an toàn do người kích hoạt

**Đầu vào (Input)**: `specs/032-safety-check-in/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F32 ở commit 3b461f6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `3b461f6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi hộ và liên hệ trong kiểm thử là tổng hợp; số liên lạc chỉ dạng 0900000xxx.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: các câu hỏi mở và dữ liệu tổng hợp phải có trước kiểm thử.

- [x] T001 [GĐ1] [Vai A] [~0.5h] Chốt câu hỏi Q1 (số luật), Q2 (thời hạn, cửa sổ trả lời muộn), Q3 (từ khóa, câu chữ mẫu `DIEM_DANH`) ở research.md, ghi người chốt và ngày — specs/032-safety-check-in/research.md — DoD: ba câu có câu trả lời hoặc ghi rõ "giữ mặc định" — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: specs/032-safety-check-in/research.md bảng câu hỏi (Q1 POL-012; Q2, Q3 giữ mặc định, câu chữ duyệt nguyên văn); `backend/tests/test_checkin_models.py::test_shipped_template_approved_by_vai_a`
- [x] T002 [GĐ1] [Vai E] [~1h] Danh sách câu "trả lời khác" tổng hợp (có dấu, không dấu, viết tắt) cho bộ giả lập, không có tên hay số thật — data/reference/checkin_sim_replies.json — DoD: ≥ 30 câu; hook dữ liệu cá nhân của repo không báo — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_simulator.py::test_sim_replies_are_synthetic` (32 câu tổng hợp, có dấu và không dấu)

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, vòng đời đợt, luật chặn, mẫu tin dùng chung cho mọi story.

- [x] T003 [P] [GĐ1] [Vai E] [~1h] Viết kiểm thử hợp đồng (đỏ): `AreaSpec` từ chối đa giác hở hoặc ngoài Việt Nam; `CheckInRound` từ `da_duyet` bắt buộc người duyệt vai `chi_huy`; `CheckInPreview` năm danh sách rời nhau; `CheckInMessage` bản SMS ASCII ≤ 160 ký tự có "112" khi điền khe dài nhất; và vòng đời đợt một chiều — backend/tests/test_checkin_models.py — DoD: test_checkin_contracts_validate, test_round_lifecycle_one_way đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_models.py::test_checkin_contracts_validate`, `backend/tests/test_checkin_models.py::test_round_lifecycle_one_way` (đỏ ở eb0f82f)
- [x] T004 [GĐ1] [Vai B] [~2h] Hợp đồng `AreaSpec`, `CheckInRound`, `CheckInTarget`, `CheckInReply`, `CheckInPreview`; `CheckInMessage` ở `comms/models.py` — backend/src/cuunan/checkin/models.py — DoD: phần hợp đồng của T003 xanh; pyright 0 lỗi — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_models.py::test_sms_fits_with_longest_slots`; `CheckInMessage` ở `checkin/models.py` (plan.md mục Bố cục thật); pyright 0 lỗi
- [x] T005 [P] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử luật (đỏ): `GUI_TIN_DAN` loại "điểm danh" thiếu người duyệt vai `chi_huy` thì `CHAN`; có người duyệt và đợt ở `da_duyet` thì `CHO_PHEP`; tin loại khác không bị luật này chạm — backend/tests/policy/test_pol_012_checkin_approval.py — DoD: test_checkin_needs_commander đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/policy/test_pol_012_checkin_approval.py::test_checkin_needs_commander` (đỏ ở eb0f82f)
- [x] T006 [GĐ1] [Vai B] [~1.5h] Luật "điểm danh cần người chỉ huy" với số chốt ở T001; thêm dòng vào sổ `docs/POLICY.md`, nâng phiên bản bộ luật một lần (phối hợp chủ F18) — backend/src/cuunan/policy/rules/pol_012_checkin_approval.py — DoD: T005 xanh; toàn bộ `tests/policy/` xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/policy/test_pol_012_checkin_approval.py::test_round_must_be_approved`; POL-012, `policy-2026.12.18.2`, dòng trong docs/POLICY.md
- [x] T007 [GĐ1] [Vai B] [~2h] `CheckInService` bản bộ nhớ: kho đợt, người nhận, câu trả lời, liên kết tin; hàm chuyển `_move` theo bảng vòng đời; ghi nhật ký qua `CommandCenter` để dùng chung khóa và đồng hồ — backend/src/cuunan/checkin/service.py — DoD: test_round_lifecycle_one_way xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_models.py::test_round_lifecycle_one_way`; mọi chuyển trong `CheckInService` kiểm `can_move`
- [x] T008 [GĐ1] [Vai B] [~1h] Mẫu `DIEM_DANH` hai dạng và danh sách loại sự kiện đã duyệt, vào bộ mẫu của F16 (tệp có phiên bản khi F16-T051 xong; trước đó vào kho mẫu hiện có) — backend/src/cuunan/comms/templates.py — DoD: phần SMS của T003 xanh; kiểm thử của POL-002 vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_models.py::test_sms_fits_with_longest_slots`; `backend/tests/policy/test_rule_coverage.py::test_every_rule_has_allow_and_block_case` vẫn xanh

---

## Phase 3: User Story 1 — Người chỉ huy kích hoạt, không bao giờ tự động [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: chỉ người chỉ huy duyệt gửi; bản xem trước đúng năm loại.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_rounds.py -k "activation or commander or preview"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T009 [P] [US1] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-01 (đỏ): đồng hồ giả chạy qua một cảnh báo mưa lớn và mười sự vụ mới, không đợt nào được tạo; sau đó mọi bản ghi `CHECKIN:APPROVED` trong nhật ký có người duyệt vai `chi_huy` — backend/tests/test_checkin_rounds.py — DoD: test_no_round_without_human_activation đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_no_round_without_commander`, `backend/tests/test_checkin_rounds.py::test_only_http_drafts_rounds` (đỏ ở eb0f82f)
- [x] T010 [P] [US1] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-05 (đỏ): cán bộ trực duyệt bị từ chối, hàng đợi tin ra rỗng; người chỉ huy duyệt thì đợt sang `da_duyet` và có một `CHECKIN:APPROVED` mang mã người duyệt, vai, số người nhận, phiên bản mẫu — backend/tests/test_checkin_rounds.py — DoD: test_only_commander_can_approve đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_only_commander_approves` (đỏ ở eb0f82f)
- [x] T011 [P] [US1] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-06 (đỏ): vùng có đủ năm loại hộ; bản xem trước đếm đúng từng loại, có bản đầy đủ và bản SMS, thời hạn; chỉ hộ liên hệ riêng nằm trong danh sách nhận — backend/tests/test_checkin_rounds.py — DoD: test_preview_counts_five_categories đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_preview_counts_five_kinds` (đỏ ở eb0f82f)

### Cài đặt

- [x] T012 [US1] [GĐ1] [Vai B] [~3h] `draft` và `preview` theo research.md R-02 và R-09: lọc hộ trong vùng bằng chỉ mục lưới của F38, xếp năm loại theo thứ tự, đếm liên hệ dùng chung — backend/src/cuunan/checkin/rounds.py — DoD: T011 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_preview_counts_five_kinds`, `backend/tests/test_checkin_rounds.py::test_preview_polygon_area`
- [x] T013 [US1] [GĐ1] [Vai B] [~3h] `approve` theo contracts/checkin-flow.md bước 1–4: kiểm vai, tính lại bản xem trước, gọi cổng chính sách cho từng tin, một giao dịch tạo người nhận, xếp tin, ghi `reply_prompt` loại điểm danh và `CHECKIN:APPROVED` — backend/src/cuunan/checkin/rounds.py — DoD: T009, T010 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_no_round_without_commander`, `backend/tests/test_checkin_rounds.py::test_only_commander_approves`
- [x] T014 [US1] [GĐ1] [Vai B] [~1.5h] Điểm `POST /api/checkins`, `GET /api/checkins/{round_id}/preview`, `POST /api/checkins/{round_id}:approve` theo contracts/checkin-api.md — backend/src/cuunan/api/checkins.py — DoD: kiểm thử gọi qua HTTP trong T010, T011 xanh; `pnpm gen:api` sinh lại kiểu — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_api.py::test_checkin_http_flow`, `backend/tests/test_checkin_api.py::test_checkin_http_errors`; `web/src/lib/api/schema.d.ts` sinh lại

**Điểm dừng**: User Story 1 kiểm được độc lập.

---

## Phase 4: User Story 2 — Đúng một tin cho mỗi hộ, qua mẫu đã duyệt và luật chặn [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: một tin mỗi hộ kể cả khi khởi động lại; loại đúng hộ; không ra kênh thật khi diễn tập.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_rounds.py -k "one_message or shared or excluded or replay or unapproved"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T015 [P] [US2] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-02 (đỏ): đợt 200 hộ mô phỏng; dừng tiến trình gửi sau 80 tin rồi chạy lại; mỗi liên hệ nhận đúng một tin, mọi tin có dòng tin tự động và có kết quả luật chặn trong nhật ký — backend/tests/test_checkin_rounds.py — DoD: test_one_message_per_household_through_policy đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_each_contact_gets_one_message` (đỏ ở eb0f82f)
- [x] T016 [P] [US2] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-07 (đỏ): ba hộ cùng liên hệ không nhận tin, có ở mục liên hệ dùng chung của bản tổng kết, sổ hộ không đổi — backend/tests/test_checkin_rounds.py — DoD: test_shared_contact_not_messaged đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_shared_contact_skipped` (đỏ ở eb0f82f)
- [x] T017 [P] [US2] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-08 (đỏ): hộ có sự vụ mở và hộ trong đợt khác chưa đóng không nhận tin của đợt mới — backend/tests/test_checkin_rounds.py — DoD: test_open_incident_and_other_round_excluded đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_open_incident_and_other_round_skipped` (đỏ ở eb0f82f)
- [x] T018 [P] [US2] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-09 (đỏ): đợt mở khi phát lại với một bộ nối thật được đăng ký; bộ nối thật nhận 0 tin; mọi tin mang nhãn "mô phỏng" — backend/tests/test_checkin_rounds.py — DoD: test_replay_round_never_reaches_real_adapter đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_replay_never_reaches_real_connector` (đỏ ở eb0f82f)
- [x] T019 [P] [US2] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-10 (đỏ): mẫu `DIEM_DANH` thiếu người duyệt thì duyệt đợt trả 422 "mẫu tin chưa được duyệt", hàng đợi rỗng; loại sự kiện ngoài danh sách thì lưu nháp bị từ chối — backend/tests/test_checkin_rounds.py — DoD: test_unapproved_template_or_event_kind_blocked đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_unapproved_template_blocks_round`, `backend/tests/test_checkin_rounds.py::test_draft_rejects_unknown_kind_and_empty_registry` (đỏ ở eb0f82f)

### Cài đặt

- [x] T020 [US2] [GĐ1] [Vai B] [~2h] Hàng đợi tin ra của F16 nhận `CheckInMessage`, khóa chống gửi trùng theo đợt, gọi `on_delivered` và `on_failed` của `CheckInService` (phối hợp F16-T038) — backend/src/cuunan/comms/outbound.py — DoD: T015 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_each_contact_gets_one_message`; hàng đợi riêng của đợt thay hàng đợi F16 (research.md Ghi chú cài đặt, R-03)
- [x] T021 [US2] [GĐ1] [Vai B] [~1h] Trước khi xếp tin: đợt phát lại hoặc diễn tập chỉ được dùng bộ nối giả lập; giữ hàm chặn tin phát lại của F16 làm lớp thứ hai (F16-T010) — backend/src/cuunan/checkin/rounds.py — DoD: T018 xanh; T016, T017, T019 xanh cùng T012, T013 — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_replay_never_reaches_real_connector`, `backend/tests/test_checkin_rounds.py::test_exercise_never_reaches_real_connector`; lớp chặn thứ hai của F16 không áp vì tin không qua hàng đợi F16

**Điểm dừng**: User Story 2 kiểm được độc lập.

---

## Phase 5: User Story 3 — "Cần giúp" thành tin gốc gắn với hộ [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: "Cần giúp" vào cổng trong 5 giây, mang gợi ý hộ, được gộp trùng và xếp bằng quy tắc; câu khác vào cổng như tin mới.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_replies.py -k "help or free_text or merges"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T022 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-03 (đỏ): trả lời "2" từ liên hệ một người nhận; tin có trong kho của cổng kèm biên nhận trong ≤ 5 giây trên đồng hồ thật, có liên kết tới hộ — backend/tests/test_checkin_replies.py — DoD: test_help_reply_enters_queue_within_5s đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_need_help_becomes_linked_message` (đỏ ở eb0f82f)
- [x] T023 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-11 (đỏ): hộ có tọa độ nhà, cờ người không tự di chuyển được, trong vùng ngập trả lời "2"; sự vụ có vị trí nguồn "sổ hộ", có cờ của hộ, mức P1 với mã luật trong lý do, được gắn với hộ, hộ sang `can_ho_tro` — backend/tests/test_checkin_replies.py — DoD: test_help_reply_uses_household_hint_and_rules đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_need_help_uses_household_facts` (đỏ ở eb0f82f)
- [x] T024 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-12 (đỏ): câu "nuoc vo nha roi, ong ba toi khong di duoc" đi vào cổng như tin mới, sổ hộ không có sự kiện do F32 ghi, người nhận có kết quả `tra_loi_khac` — backend/tests/test_checkin_replies.py — DoD: test_free_text_reply_goes_to_intake đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_free_text_reply_goes_to_intake` (đỏ ở eb0f82f)
- [x] T025 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-13 (đỏ): người thân đã báo một sự vụ về đúng hộ; hộ trả lời "2"; tin mới được gộp hoặc đưa người chọn theo quy tắc gộp trùng hiện hành, số sự vụ mở của hộ không tăng lặng lẽ — backend/tests/test_checkin_replies.py — DoD: test_help_reply_merges_with_relative_report đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_need_help_merges_with_relative_report` (đỏ ở eb0f82f)

### Cài đặt

- [x] T026 [US3] [GĐ1] [Vai B] [~3h] `parse_checkin_reply`, `CheckInService.route`; bảng `reply_prompt` thêm loại và mã đợt; định tuyến của F16 chọn câu hỏi gần nhất còn hiệu lực (phối hợp F16-T032) — backend/src/cuunan/checkin/replies.py — DoD: T022, T024 xanh; kiểm thử định tuyến của F16 vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_parse_checkin_reply`, `backend/tests/test_checkin_replies.py::test_need_help_becomes_linked_message`, `backend/tests/test_checkin_replies.py::test_reply_without_round_is_plain_message`; định tuyến ở `CheckInService.receive` (bộ định tuyến F16 chưa nối, research.md R-04)
- [x] T027 [US3] [GĐ1] [Vai B] [~2h] `apply_household_hint` theo data-model.md mục 4, gọi sau bước trích xuất khi tin có liên kết điểm danh; gắn bằng chứng "hồ sơ hộ" (phối hợp chủ F03, F07, F10) — backend/src/cuunan/checkin/hints.py — DoD: T023 xanh trừ phần gắn hộ; kiểm thử trích xuất của F07 vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_need_help_uses_household_facts`; chưa có bằng chứng loại "hồ sơ hộ" (chờ F01, F38 Q3), nguồn `so_ho` ghi ở `provenance`
- [x] T028 [US3] [GĐ1] [Vai B] [~1h] F38 gắn sự vụ với hộ theo liên kết điểm danh, cách gắn mới `diem_danh` (phối hợp F38-T042) — backend/src/cuunan/households/linking.py — DoD: T023, T025 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_need_help_uses_household_facts`, `backend/tests/test_checkin_replies.py::test_need_help_merges_with_relative_report`

**Điểm dừng**: User Story 3 kiểm được độc lập.

---

## Phase 6: User Story 4 — "Ổn" và "Đã sơ tán" cập nhật sổ hộ [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: ghi sổ hộ đúng trạng thái và nguồn; không đè "cần hỗ trợ"; câu sau thay câu trước.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_replies.py -k "ok_reply or evacuated or later_reply"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T029 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-14 (đỏ): "1" thì sổ hộ có "ở lại, an toàn" nguồn `dan_tra_loi` với hạn của F38; `CHECKIN:REPLY` không chứa nguyên văn — backend/tests/test_checkin_replies.py — DoD: test_ok_reply_records_safe_with_expiry đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_ok_reply_records_safe_stay` (đỏ ở eb0f82f)
- [x] T030 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-15 (đỏ): "3" thì sổ hộ có "đã sơ tán" nguồn `dan_tra_loi`, không có hạn — backend/tests/test_checkin_replies.py — DoD: test_evacuated_reply_records_evacuated đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_evacuated_reply_records_evacuated` (đỏ ở eb0f82f)
- [x] T031 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-16 (đỏ): hộ có sự vụ mở sau khi đợt gửi trả lời "1"; hộ giữ `can_ho_tro`; sự vụ có bằng chứng "người dân báo ổn qua điểm danh" và ở hàng chờ duyệt; không sự vụ nào đóng — backend/tests/test_checkin_replies.py — DoD: test_ok_reply_with_open_incident_goes_to_review đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_ok_reply_with_open_incident_goes_to_review` (đỏ ở eb0f82f)
- [x] T032 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-17 (đỏ): "1" rồi "2" sau mười phút; có tin gốc "Cần giúp"; hai `CHECKIN:REPLY`; bản tổng kết tính hộ ở "Cần giúp" — backend/tests/test_checkin_replies.py — DoD: test_later_reply_wins_all_logged đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_later_reply_wins` (đỏ ở eb0f82f)

### Cài đặt

- [x] T033 [US4] [GĐ1] [Vai B] [~2h] Nhánh `on`, `da_so_tan` gọi `record_status` của F38 (F38-T010); khi F38 từ chối vì hộ có sự vụ mở thì thêm bằng chứng và đưa vào hàng chờ duyệt như cách của F16 (F16-T033) — backend/src/cuunan/checkin/replies.py — DoD: T029, T030, T031 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_ok_reply_records_safe_stay`, `backend/tests/test_checkin_replies.py::test_evacuated_reply_records_evacuated`, `backend/tests/test_checkin_replies.py::test_ok_reply_with_open_incident_goes_to_review`
- [x] T034 [US4] [GĐ1] [Vai B] [~1h] Câu sau thay câu trước; `CHECKIN:REPLY` cho mỗi câu; cờ `late` khi đợt đã đóng dưới 24 giờ — backend/src/cuunan/checkin/replies.py — DoD: T032 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_replies.py::test_later_reply_wins`, `backend/tests/test_checkin_replies.py::test_late_reply_within_a_day`

**Điểm dừng**: User Story 4 kiểm được độc lập.

---

## Phase 7: User Story 5 — Im lặng không phải an toàn khi hết hạn [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: hết hạn không ghi gì cho hộ im lặng; thời hạn tính từ tin đầu tiên được giao.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_rounds.py -k "silence or silent or deadline"`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T035 [P] [US5] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-04 (đỏ): đợt 10 hộ, 6 trả lời; tua quá hạn; 4 hộ còn lại ở "chưa rõ", có trong hàng rà soát với lý do có "không trả lời điểm danh lúc"; 0 hộ an toàn vì im lặng — backend/tests/test_checkin_rounds.py — DoD: test_silence_is_not_safe_after_deadline đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_silence_is_not_safety` (đỏ ở eb0f82f)
- [x] T036 [P] [US5] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-18 (đỏ): hộ "đã sơ tán" từ trước không trả lời; sau hạn không có sự kiện sổ hộ mới do F32; bản tổng kết ghi "không trả lời" — backend/tests/test_checkin_rounds.py — DoD: test_no_status_written_for_silent_household đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_evacuated_silent_household_unchanged` (đỏ ở eb0f82f)
- [x] T037 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm thử AC-F32-19 (đỏ): chế độ OFFLINE và bộ nối thật; duyệt đợt; tin chờ gửi, đợt "chưa gửi", tua đồng hồ quá 60 phút đợt vẫn chưa đóng; giao tin đầu tiên lúc T thì hạn là T + 60 phút — backend/tests/test_checkin_rounds.py — DoD: test_deadline_starts_at_first_delivery đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_offline_deadline_waits_for_delivery` (đỏ ở eb0f82f)

### Cài đặt

- [x] T038 [US5] [GĐ1] [Vai B] [~1.5h] `on_delivered` đặt `first_delivered_at` và chuyển `dang_cho`; `close_due` trong `tick` đóng đợt hết hạn, không ghi sổ hộ cho người nhận chưa trả lời — backend/src/cuunan/checkin/service.py — DoD: T036, T037 xanh; test_tick_raises_p1_alert_and_stale vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_offline_deadline_waits_for_delivery`, `backend/tests/test_checkin_rounds.py::test_evacuated_silent_household_unchanged`; `backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`, `backend/tests/test_center_flow.py::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen` vẫn xanh
- [x] T039 [US5] [GĐ1] [Vai B] [~1h] Lý do dòng rà soát của F38 thêm "không trả lời điểm danh lúc HH:MM" khi hộ có người nhận `chua_tra_loi` ở đợt đã đóng (phối hợp F38-T015) — backend/src/cuunan/households/review.py — DoD: T035 xanh; kiểm thử hàng rà soát của F38 vẫn xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_silence_is_not_safety`; kiểm thử hàng rà soát của F38 vẫn xanh

**Điểm dừng**: User Story 5 kiểm được độc lập.

---

## Phase 8: User Story 6 — Theo dõi và đóng đợt trên bàn trực [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: sáu số đếm sống; chỉ người chỉ huy hủy hoặc đóng; bản tổng kết không lộ danh tính.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_api.py` và `cd web && pnpm test:e2e e2e/checkin-live.spec.ts`
(khi API đang chạy)

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T040 [P] [US6] [GĐ1] [Vai D] [~1h] Kiểm thử trình duyệt AC-F32-20 (đỏ): chặn mạng ngoài; mở đợt với bộ giả lập; khung điểm danh cập nhật sáu số trong ≤ 2 giây sau mỗi câu trả lời; tổng bằng số người nhận; nút duyệt không hiện với vai cán bộ trực — web/e2e/checkin-live.spec.ts — DoD: kiểm thử đỏ khi API chạy — bằng chứng: `web/e2e/checkin.spec.ts`, `web/e2e/checkin-live.spec.ts`
- [x] T041 [P] [US6] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-21 (đỏ): người chỉ huy hủy đợt chưa giao tin thì mọi tin chờ gửi bị hủy, 0 tin ra, có `CHECKIN:CANCELLED`; cán bộ trực hủy hay đóng đều nhận 403 — backend/tests/test_checkin_api.py — DoD: test_cancel_and_close_commander_only đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_cancel_and_close_rules` (đỏ ở eb0f82f)
- [x] T042 [P] [US6] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-22 (đỏ): bản tổng kết của đợt đã đóng có số theo kết quả, hộ "Cần giúp" kèm sự vụ, hộ không trả lời, mã băm bản ghi duyệt và đóng; không khóa nào ngoài danh sách cho phép, không chuỗi trông như số điện thoại — backend/tests/test_checkin_api.py — DoD: test_summary_has_no_identity đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_summary_after_close` (đỏ ở eb0f82f)

### Cài đặt

- [x] T043 [US6] [GĐ1] [Vai B] [~2h] Điểm hủy, đóng, danh sách, chi tiết, tổng kết; sự kiện `checkin` trên luồng SSE hiện có — backend/src/cuunan/api/checkins.py — DoD: T041, T042 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_rounds.py::test_cancel_and_close_rules`, `backend/tests/test_checkin_rounds.py::test_summary_after_close`, `backend/tests/test_checkin_api.py::test_checkin_http_flow`
- [x] T044 [US6] [GĐ1] [Vai D] [~3h] Khung điểm danh: soạn (chọn thôn hoặc vẽ vùng), bản xem trước năm loại, nút "Duyệt và gửi" chỉ cho người chỉ huy, sáu số đếm, nút đóng và hủy (phối hợp chủ F12, token của F41) — web/src/components/console/checkin-panel.tsx — DoD: phần số đếm và nút của T040 xanh; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/checkin.spec.ts`, `web/e2e/checkin-live.spec.ts`
- [x] T045 [US6] [GĐ1] [Vai D] [~2h] Vẽ vùng đa giác trên bản đồ bàn trực, đóng vòng, sửa đỉnh, xóa; xuất `AreaSpec` — web/src/components/map/area-draw.tsx — DoD: phần vẽ vùng của T040 xanh — bằng chứng: `web/e2e/checkin.spec.ts`, `web/e2e/checkin-live.spec.ts`

**Điểm dừng**: User Story 6 kiểm được độc lập.

---

## Phase 9: User Story 7 — Bộ giả lập trả lời cho diễn tập và Chung kết [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: câu trả lời giả tất định, có nhãn, đi đúng đường; không chạy với kênh thật.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_checkin_simulator.py`

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T046 [P] [US7] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-23 (đỏ): cùng hạt giống hai lần cho cùng tập và thứ tự câu trả lời; mọi câu đi qua cổng và có cờ `simulated` — backend/tests/test_checkin_simulator.py — DoD: test_simulator_deterministic_and_labelled đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_simulator.py::test_simulator_is_deterministic` (đỏ ở eb0f82f)
- [x] T047 [P] [US7] [GĐ1] [Vai E] [~0.5h] Kiểm thử AC-F32-24 (đỏ): đợt có một người nhận ở bộ nối thật; bật bộ giả lập trả 409, 0 câu giả — backend/tests/test_checkin_simulator.py — DoD: test_simulator_refuses_real_channel đỏ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_simulator.py::test_simulator_refuses_real_channel` (đỏ ở eb0f82f)

### Cài đặt

- [x] T048 [US7] [GĐ1] [Vai E] [~2h] `CheckInSimulator` theo contracts/checkin-flow.md và điểm `POST /api/checkins/{round_id}/simulator`; ghi `CHECKIN:SIMULATOR` — backend/src/cuunan/checkin/simulator.py — DoD: T046, T047 xanh — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_simulator.py::test_simulator_is_deterministic`, `backend/tests/test_checkin_simulator.py::test_simulator_refuses_real_channel`, `backend/tests/test_checkin_simulator.py::test_simulator_http`, `backend/tests/test_checkin_simulator.py::test_simulated_replies_respect_deadline`

**Điểm dừng**: User Story 7 kiểm được độc lập.

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T049 [GĐ1] [Vai E] [~1h] Đo SC-003 (phân vị 95 của "Cần giúp" vào hàng đợi) và SC-006 (bản xem trước 2.000 hộ) trên laptop demo — backend/tests/test_checkin_perf.py — DoD: test_checkin_latency_and_preview xanh hoặc số đo thật ghi vào research.md kèm commit — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_perf.py::test_checkin_latency_and_preview`; số đo ở research.md mục Số đo
- [x] T050 [GĐ1] [Vai E] [~1h] Phát lại S1 có sổ hộ và bộ giả lập; ghi độ phủ trước và sau 20 phút (SC-005) — specs/032-safety-check-in/quickstart.md — DoD: bảng kết quả trong quickstart.md bước 4 có commit; số chưa đạt ghi rõ — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_checkin_s1_replay.py::test_s1_checkin_raises_coverage`; bảng ở quickstart.md
- [x] T051 [GĐ1] [Vai B] [~1.5h] Bốn bảng của F32 và hai cột mới của `reply_prompt` khi F27 bật Postgres — infra/db/schema.sql — DoD: kiểm thử hợp đồng lược đồ của F32 xanh với Postgres trên CI (Vai A thu phạm vi ngày 02/01/2027; kho Postgres cho F32 thuộc bản thí điểm) — Cập nhật 18/12 (Claude, Minh chưa rà): đã thêm năm bảng (bốn bảng trên và `checkin_outbox`) vào infra/db/schema.sql mục 9b; chưa đánh dấu vì backend chưa có kho Postgres (F27) để chạy kiểm thử; hai cột `reply_prompt` chờ bảng của F16 — Cập nhật 31/12 (Claude, Minh chưa rà): thêm bảng `reply_prompt` có `kind`, `round_id`; siết ràng buộc `checkin_round` (vai duyệt trống từng lọt qua CHECK); `backend/tests/test_checkin_schema_pg.py` 30 ca, 17 ca đỏ trên lược đồ cũ, xanh trên lược đồ mới với Postgres 17 ở máy; đã thêm vào job `pilot-db`. phần lược đồ đã xanh trên CI: cả 9 job đạt, job `pilot-db` 130 đạt, 0 bỏ qua ([lượt 52897910106](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/actions/runs/52897910106), commit `351390d0`). Giới hạn: `store_backend` chỉ có `memory` và `sqlite`, nên bảy tệp kiểm thử còn lại của F32 chưa chạy với Postgres — bằng chứng: `backend/tests/test_checkin_schema_pg.py`, việc CI `pilot-db`
- [x] T052 [GĐ1] [Vai B] [~0.5h] Khai báo AI cho F32 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F32; không thêm phụ thuộc mới — Cập nhật 18/12 (Claude, Minh chưa rà) — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md, dòng F32 ngày 18/12/2026

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F32 thuộc GĐ1 theo quyết định ở #2.

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12): câu hỏi mở, hợp đồng, luật chặn. F32 bắt đầu sau khi F38 có sổ hộ (F38-T006) và F16 có hàng đợi tin ra
(F16-T038).

- T001 · Vai A · ~0.5h · chốt Q1, Q2, Q3
- T002 · Vai E · ~1h · câu trả lời tổng hợp
- T003 · Vai E · ~1h · kiểm thử hợp đồng (đỏ)
- T004 · Vai B · ~2h · hợp đồng
- T005 · Vai E · ~0.5h · kiểm thử luật (đỏ)
- T006 · Vai B · ~1.5h · luật chặn
- T007 · Vai B · ~2h · dịch vụ đợt
- T008 · Vai B · ~1h · mẫu tin

Tuần 2 (20–26/12): kích hoạt, gửi tin.

- T009 · Vai E · ~1h · kiểm thử không tự kích hoạt (đỏ)
- T010 · Vai E · ~0.5h · kiểm thử vai duyệt (đỏ)
- T011 · Vai E · ~1h · kiểm thử bản xem trước (đỏ)
- T012 · Vai B · ~3h · soạn, xem trước
- T013 · Vai B · ~3h · duyệt
- T014 · Vai B · ~1.5h · điểm HTTP soạn, duyệt
- T015 · Vai E · ~1h · kiểm thử một tin mỗi hộ (đỏ)
- T016 · Vai E · ~0.5h · kiểm thử liên hệ dùng chung (đỏ)
- T017 · Vai E · ~0.5h · kiểm thử loại hộ (đỏ)
- T018 · Vai E · ~0.5h · kiểm thử không ra kênh thật (đỏ)
- T019 · Vai E · ~0.5h · kiểm thử mẫu chưa duyệt (đỏ)
- T020 · Vai B · ~2h · hàng đợi tin ra
- T021 · Vai B · ~1h · chặn đợt diễn tập

Tuần 3 (27/12–02/01): câu trả lời, sổ hộ, hết hạn.

- T022 · Vai E · ~1h · kiểm thử "Cần giúp" 5 giây (đỏ)
- T023 · Vai E · ~1h · kiểm thử gợi ý hộ (đỏ)
- T024 · Vai E · ~0.5h · kiểm thử câu khác (đỏ)
- T025 · Vai E · ~1h · kiểm thử gộp trùng (đỏ)
- T026 · Vai B · ~3h · định tuyến câu trả lời
- T027 · Vai B · ~2h · gợi ý hộ
- T028 · Vai B · ~1h · gắn hộ
- T029 · Vai E · ~0.5h · kiểm thử "Ổn" (đỏ)
- T030 · Vai E · ~0.5h · kiểm thử "Đã sơ tán" (đỏ)
- T031 · Vai E · ~1h · kiểm thử hộ có sự vụ mở (đỏ)
- T032 · Vai E · ~0.5h · kiểm thử câu sau thay câu trước (đỏ)
- T033 · Vai B · ~2h · ghi sổ hộ
- T034 · Vai B · ~1h · câu sau, trả lời muộn
- T035 · Vai E · ~0.5h · kiểm thử im lặng (đỏ)
- T036 · Vai E · ~0.5h · kiểm thử không ghi cho hộ im lặng (đỏ)
- T037 · Vai E · ~1h · kiểm thử thời hạn (đỏ)
- T038 · Vai B · ~1.5h · hết hạn
- T039 · Vai B · ~1h · lý do dòng rà soát

Tuần 4 (03–07/01): bàn trực, bộ giả lập, đo.

- T040 · Vai D · ~1h · kiểm thử trình duyệt (đỏ)
- T041 · Vai E · ~0.5h · kiểm thử hủy, đóng (đỏ)
- T042 · Vai E · ~0.5h · kiểm thử bản tổng kết (đỏ)
- T043 · Vai B · ~2h · điểm hủy, đóng, tổng kết, SSE
- T044 · Vai D · ~3h · khung điểm danh
- T045 · Vai D · ~2h · vẽ vùng
- T046 · Vai E · ~0.5h · kiểm thử bộ giả lập tất định (đỏ)
- T047 · Vai E · ~0.5h · kiểm thử bộ giả lập từ chối kênh thật (đỏ)
- T048 · Vai E · ~2h · bộ giả lập
- T049 · Vai E · ~1h · đo hiệu năng
- T050 · Vai E · ~1h · phát lại S1
- T051 · Vai B · ~1.5h · bảng Postgres
- T052 · Vai B · ~0.5h · khai báo AI

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

Tên kiểm thử cập nhật theo mã ngày 18/12/2026 (Claude, Minh chưa rà).

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F32-01 | `backend/tests/test_checkin_rounds.py::test_no_round_without_commander` | T009, T013 |
| AC-F32-02 | `backend/tests/test_checkin_rounds.py::test_each_contact_gets_one_message` | T015, T020 |
| AC-F32-03 | `backend/tests/test_checkin_replies.py::test_need_help_becomes_linked_message` | T022, T026 |
| AC-F32-04 | `backend/tests/test_checkin_rounds.py::test_silence_is_not_safety` | T035, T038, T039 |
| AC-F32-05 | `backend/tests/test_checkin_rounds.py::test_only_commander_approves` | T010, T013, T014 |
| AC-F32-06 | `backend/tests/test_checkin_rounds.py::test_preview_counts_five_kinds` | T011, T012 |
| AC-F32-07 | `backend/tests/test_checkin_rounds.py::test_shared_contact_skipped` | T016, T012 |
| AC-F32-08 | `backend/tests/test_checkin_rounds.py::test_open_incident_and_other_round_skipped` | T017, T012 |
| AC-F32-09 | `backend/tests/test_checkin_rounds.py::test_replay_never_reaches_real_connector` | T018, T021 |
| AC-F32-10 | `backend/tests/test_checkin_rounds.py::test_unapproved_template_blocks_round` | T019, T006, T008, T013 |
| AC-F32-11 | `backend/tests/test_checkin_replies.py::test_need_help_uses_household_facts` | T023, T027, T028 |
| AC-F32-12 | `backend/tests/test_checkin_replies.py::test_free_text_reply_goes_to_intake` | T024, T026 |
| AC-F32-13 | `backend/tests/test_checkin_replies.py::test_need_help_merges_with_relative_report` | T025, T028 |
| AC-F32-14 | `backend/tests/test_checkin_replies.py::test_ok_reply_records_safe_stay` | T029, T033 |
| AC-F32-15 | `backend/tests/test_checkin_replies.py::test_evacuated_reply_records_evacuated` | T030, T033 |
| AC-F32-16 | `backend/tests/test_checkin_replies.py::test_ok_reply_with_open_incident_goes_to_review` | T031, T033 |
| AC-F32-17 | `backend/tests/test_checkin_replies.py::test_later_reply_wins` | T032, T034 |
| AC-F32-18 | `backend/tests/test_checkin_rounds.py::test_evacuated_silent_household_unchanged` | T036, T038 |
| AC-F32-19 | `backend/tests/test_checkin_rounds.py::test_offline_deadline_waits_for_delivery` | T037, T038 |
| AC-F32-20 | `web/e2e/checkin-live.spec.ts` | T040, T043, T044, T045 |
| AC-F32-21 | `backend/tests/test_checkin_rounds.py::test_cancel_and_close_rules` | T041, T043 |
| AC-F32-22 | `backend/tests/test_checkin_rounds.py::test_summary_after_close` | T042, T043 |
| AC-F32-23 | `backend/tests/test_checkin_simulator.py::test_simulator_is_deterministic` | T046, T048 |
| AC-F32-24 | `backend/tests/test_checkin_simulator.py::test_simulator_refuses_real_channel` | T047, T048 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F32**: sổ hộ và ghi trạng thái của F38 (F38-T006, F38-T010); hàng đợi tin ra và định tuyến câu trả lời của F16
  (F16-T038, F16-T032); cổng nhận tin của F05.
- **Phase 1–2**: T003 trước T004, T007; T005 trước T006; T008 cần T004.
- **User Story 1**: cần T004, T006, T007, T008; T014 cần phân quyền của F26 (trước đó dùng cách truyền tác nhân hiện có).
- **User Story 2**: T020 phối hợp chủ hàng đợi tin ra (F16-T038); T021 dùng hàm chặn của F16 (F16-T010).
- **User Story 3**: T026 phối hợp F16-T032; T027 cần đồng ý của chủ F03, F07 về điểm gọi sau trích xuất và chủ F10 về loại
  bằng chứng "hồ sơ hộ"; T028 phối hợp F38-T042.
- **User Story 4**: T033 dùng F38-T010 và cách đưa vào hàng chờ duyệt của F16-T033.
- **User Story 5**: T038 cần T020 (sự kiện đã giao); T039 phối hợp F38-T015.
- **User Story 6**: T044 cần khung bàn trực của F12 và token của F41; T045 dùng lớp bản đồ của F12.
- **User Story 7**: T048 cần bộ nối giả lập của F05.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Tuần 2: T009–T011 và T015–T019 của Vai E viết cùng lúc; Vai B làm T012, T013 rồi T020, T021.
Tuần 3: T022–T025, T029–T032, T035–T037 của Vai E song song với T026–T028, T033, T034, T038, T039 của Vai B.
Tuần 4: T040, T044, T045 của Vai D song song với T043 của Vai B và T046–T048 của Vai E.
```

## Chiến lược triển khai (Implementation Strategy)

1. User Story 1, 2 trước: có đợt điểm danh gửi đúng, có người duyệt.
2. Tiếp User Story 3, 4, 5: câu trả lời đi đúng chỗ, sổ hộ đúng, im lặng không thành an toàn.
3. Sau đó User Story 6, 7 cho bàn trực và demo Chung kết.
4. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/032-safety-check-in` trước khi mở pull request.

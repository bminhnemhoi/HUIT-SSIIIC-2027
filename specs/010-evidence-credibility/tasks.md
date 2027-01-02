---
description: "Danh sách việc của F10 — Sổ bằng chứng và điểm tin cậy"
---

# Tasks: F10 — Sổ bằng chứng và điểm tin cậy

**Đầu vào (Input)**: `specs/010-evidence-credibility/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ chỉ là đề xuất; Vai A phân
người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC.

- Kiểm thử ghi "(đỏ)" phải đỏ trên mã hiện tại trước khi cài đặt.
- Kiểm thử ghi "(khóa hành vi)" kiểm một hành vi đã đúng trong mã: nó xanh ngay và giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase. Trong mỗi phase, "### Kiểm thử" đứng trước
"### Cài đặt". Việc đã có trong mã ở commit f79e2cc được đánh `[x]`, kèm bằng chứng là kiểm thử đã đọc.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A là trưởng nhóm, sản phẩm, pháp lý; B là backend và điều phối; C là AI/NLP và đánh giá;
  D là frontend, GIS và định tuyến; E là dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chụp số đo trước khi đổi cách tính C, để AC-F10-06 có mốc so sánh. Kiểm thử dùng lại các fixture
`center`, `clock`, `operator` ở `backend/tests/conftest.py` và hàm `_inc` ở `backend/tests/test_triage.py`. Mọi tin
trong kiểm thử là tin tổng hợp; số liên lạc chỉ ở dạng 0900000xxx.

- [x] T001 [GĐ0] [Vai E] [~0.5h] Đo S1 trên commit hiện hành trước khi sửa: số sự vụ có bằng chứng vùng ngập từ lớp tổng hợp, C và mức của từng sự vụ, p1_recall; lưu bản chụp mức theo mã sự vụ làm mốc cho T005 — specs/010-evidence-credibility/research.md — DoD: bảng R-07 dòng "Trước" có commit, số sự vụ có bằng chứng vùng ngập trên tổng số, p1_recall; chỉ chạy lệnh ở quickstart.md bước 2 — bằng chứng: bảng R-07 dòng "Trước" (commit 7c22ea06, cha của 406298f8): 44/59 sự vụ có bằng chứng vùng ngập, 44/59 có khớp hiểm họa lớn hơn 0, p1_recall 1,0; 24 sự vụ P1; đo bằng `cuunan-replay --json` ở worktree riêng, chỉ bộ quy tắc

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hàm thuần lấy lần gọi lại có thông tin gần nhất và nhãn xác minh. Hàm này dùng chung cho hiển thị (US2)
và cho thành phần gọi lại của C (US3). Hàm nằm trong mô-đun của F10, không sửa hợp đồng chung của F01 trước giờ đóng
băng.

- [x] T002 [GĐ0] [Vai E] [~0.5h] Kiểm hàm nhãn xác minh: chưa gọi lại cho chua_xac_minh; xác nhận cho da_xac_minh; xác nhận rồi chưa liên lạc được vẫn da_xac_minh; xác nhận rồi sai thông tin cho goi_lai_bao_sai; đã an toàn cho da_an_toan (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_verification_status_uses_latest_informative_callback đỏ trước T003 — bằng chứng: `backend/tests/test_evidence.py::test_verification_status_uses_latest_informative_callback` (7 ca) xanh; kiểm bằng cách cố ý làm hỏng mã (22/12/2026): nhãn luôn là chưa xác minh thì 5 ca đỏ; để "chưa liên lạc được" thay lần xác nhận thì ca calls3 đỏ
- [x] T003 [GĐ0] [Vai C] [~1h] Thêm kiểu VerificationStatus, hàm latest_informative_callback và verification_status (bỏ qua kết quả chưa liên lạc được, xét theo thời điểm ghi), kèm nhãn tiếng Việt — backend/src/cuunan/fusion/evidence.py — DoD: T002 xanh; uv run pyright src 0 lỗi; không sửa backend/src/cuunan/domain/ — bằng chứng: backend/src/cuunan/fusion/evidence.py có `VerificationStatus`, `latest_informative_callback`, `verification_status`; T002 (backend/tests/test_evidence.py::test_verification_status_uses_latest_informative_callback) xanh trên `1914888`, tệp kiểm thử không nạp được trên mã f7a1ae6^; pyright 0 lỗi ở CI của `1914888`; không sửa domain/; commit f7a1ae6; PR #27, đã gộp `ece166c`

**Điểm dừng**: US2 và US3 dùng được hàm nhãn xác minh.

---

## Phase 3: User Story 1 — Bằng chứng vùng ngập trung thực khi lớp ngập chỉ là minh họa [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: bằng chứng từ lớp tổng hợp ghi nguồn tiếng Việt, có trọng số 0 và không cộng vào C; S1 không đổi mức P1.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_evidence.py tests/test_replay.py`

### Kiểm thử (viết trước)

- [x] T004 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm bằng chứng vùng ngập từ lớp tổng hợp với tin không dấu của AC-F10-05 và vùng Z-TEST-1 của conftest: nguồn tiếng Việt có cụm lớp ngập tổng hợp, minh họa; trọng số 0; thành phần khớp hiểm họa bằng 0 (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_synthetic_flood_zone_labelled_and_not_counted đỏ trước T006 — bằng chứng: `backend/tests/test_evidence.py::test_synthetic_flood_zone_labelled_and_not_counted` xanh; kiểm bằng cách cố ý làm hỏng mã (22/12/2026): bỏ cả hai lớp chặn (lọc `illustrative` và điều kiện trọng số dương ở `credibility`) thì đỏ; bỏ một lớp thì vẫn xanh
- [x] T005 [P] [US1] [GĐ0] [Vai E] [~1h] Kiểm phát lại S1: không sự vụ nào có khớp hiểm họa lớn hơn 0 nhờ lớp tổng hợp; không sự vụ P1 nào đổi mức so với bản chụp T001; mọi sự vụ đổi mức khác chỉ sang chờ người duyệt; p1_recall không giảm (đỏ) — backend/tests/test_replay.py — DoD: backend/tests/test_replay.py::test_s1_no_credit_from_synthetic_flood_layer đỏ trước T006, danh sách sự vụ đổi mức (nếu có) ghi vào research.md R-07 — bằng chứng: `backend/tests/test_replay.py::test_s1_no_credit_from_synthetic_flood_layer` và `::test_s1_synthetic_flood_layer_never_lowers_a_level_and_only_raises_to_p1` xanh; cùng phép bỏ hai lớp chặn làm ca đầu đỏ; đảo `_in_flood_zone` làm ca sau đỏ. Số đo: tại 406298f8 so với cha của nó không sự vụ nào đổi mức, p1_recall 1,0 không đổi (R-07)

### Cài đặt

- [x] T006 [US1] [GĐ0] [Vai C] [~1.5h] Đọc thuộc tính source_type của vùng ngập (thiếu thì coi là tổng hợp); bằng chứng vùng ngập ghi nguồn tiếng Việt và trọng số 0 cho lớp tổng hợp, 0,20 cho lớp quan trắc; khớp hiểm họa chỉ tính bằng chứng có trọng số dương; nguồn của bằng chứng nhất quán nội tại đổi sang lời nghiệp vụ — backend/src/cuunan/fusion/evidence.py, backend/src/cuunan/geo/coords.py — DoD: T004, T005 xanh; backend/tests/test_center_flow.py::test_full_rescue_flow, backend/tests/test_triage.py::test_flood_zone_evidence_counts_as_exposure_for_bedridden, backend/tests/test_replay.py::test_s1_scenario_safety_bar vẫn xanh; luật tính mạng ở triage/scoring.py không đổi — bằng chứng: backend/tests/test_triage.py::test_flood_zone_evidence_counts_as_exposure_for_bedridden (14179d1), backend/tests/test_center_flow.py::test_full_rescue_flow (9cf4e27), backend/tests/test_replay.py::test_s1_scenario_safety_bar (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: C trên màn hình demo không còn phần cộng từ dữ liệu đội tự vẽ.

---

## Phase 4: User Story 2 — Ca nguy hiểm tính mạng luôn ở hàng đợi và có nhãn xác minh [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: mọi sự vụ có nhãn xác minh trên hàng đợi và chi tiết; ca tính mạng giữ P1 với mọi C.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_api.py tests/test_triage.py -k "verif or credibility"`

### Kiểm thử (viết trước)

- [x] T007 [P] [US2] [GĐ0] [Vai B] [~0.5h] Kiểm hàng đợi qua giao diện lập trình: sự vụ P1 từ tin pin yếu của AC-F10-07, chưa gọi lại, có trường verification bằng chua_xac_minh và verification_vi bằng chưa xác minh, và nằm trong danh sách sự vụ (đỏ) — backend/tests/test_api.py — DoD: backend/tests/test_api.py::test_queue_marks_unverified_life_case đỏ trước T010 — Cập nhật 19/12 (Claude, Minh chưa rà): không có dấu vết đỏ trước T010 nên kiểm lại theo quy tắc ngày 17/12. Kiểm bằng cách cố ý làm hỏng mã: cho sự vụ chưa gọi lại mang nhãn đã xác minh thì ca đỏ; xanh trên CI của PR #176 (1cb4e04) — bằng chứng: backend/tests/test_api.py::test_queue_marks_unverified_life_case
- [x] T008 [P] [US2] [GĐ0] [Vai E] [~0.5h] Kiểm quét C bằng 0; 0,05; 0,24; 0,25; 0,5; 0,95 trên sự vụ có luật tính mạng: category P1, abstained sai, sort_key đứng trước một sự vụ P2 có C bằng 0,95 (khóa hành vi); không lặp câu xác minh song song của F11 T006 — backend/tests/test_triage.py — DoD: backend/tests/test_triage.py::test_life_case_stays_p1_for_any_credibility xanh với cả sáu giá trị — bằng chứng: backend/tests/test_triage.py::test_life_case_stays_p1_for_any_credibility (ba5512e); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T009 [P] [US2] [GĐ0] [Vai B] [~0.5h] Kiểm nhãn sau gọi lại: ghi xác nhận trên sự vụ đã xếp mức cho da_xac_minh, sau khi đề xuất điều động vẫn da_xac_minh; ghi sai thông tin sau đó cho goi_lai_bao_sai (đỏ) — backend/tests/test_api.py — DoD: backend/tests/test_api.py::test_verification_mark_after_confirmed_callback đỏ trước T010 — Cập nhật 19/12 (Claude, Minh chưa rà): Kiểm bằng cách cố ý làm hỏng mã: cho kết quả "sai thông tin" ra nhãn đã xác minh thì ca đỏ; xanh trên CI của PR #176 (1cb4e04) — bằng chứng: backend/tests/test_api.py::test_verification_mark_after_confirmed_callback

### Cài đặt

- [x] T010 [US2] [GĐ0] [Vai B] [~0.5h] Thêm trường verification và verification_vi vào incident_view, lấy từ hàm của T003; không đổi các trường đang có — backend/src/cuunan/service/views.py — DoD: T007, T009 xanh; backend/tests/test_api.py còn xanh — bằng chứng: backend/tests/test_api.py::test_queue_marks_unverified_life_case, backend/tests/test_api.py::test_verification_mark_after_confirmed_callback; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T011 [US2] [GĐ0] [Vai D] [~1.5h] Thêm VERIFICATION_VI vào bộ từ vựng, thêm trường vào kiểu IncidentView, hiện chip nhãn xác minh trên hàng đợi và chi tiết; chip chưa xác minh của ca P1 dùng tông cảnh báo — web/src/components/console/queue.tsx, web/src/components/console/incident-detail.tsx, web/src/lib/vocab.ts, web/src/lib/api/types.ts — DoD: pnpm typecheck và pnpm lint xanh; kiểm tay theo quickstart.md bước 4: ca pin yếu hiện P1 kèm chip chưa xác minh, sau gọi lại hiện đã xác minh bằng gọi lại — bằng chứng: `web/e2e/evidence.spec.ts` ca "ca P1 chua xac minh: goi lai roi nhan doi o hang doi va phieu" (máy chủ thật, 02/01/2027)

**Điểm dừng**: tiêu chí 4 của danh mục chứng minh được trên bàn trực ở OFFLINE.

---

## Phase 5: User Story 3 — Chỉ gọi lại thành công mới xác minh sự vụ [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: I2 giữ nguyên; lần chuyển `UNCONFIRMED → CONFIRMED` có kiểm thử qua lệnh ghi gọi lại; gọi lại trên sự vụ
đã xếp mức không bị từ chối; chưa liên lạc được không xóa xác nhận; lời nhắc trên bàn trực nói đúng việc hệ thống làm.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_state_machine.py tests/test_center_flow.py tests/test_evidence.py -k "callback or i2"`

### Kiểm thử (viết trước)

- [x] T012 [US3] [GĐ0] [Vai B] [~1h] Kiểm I2 ở hàm chuyển trung tâm: chưa có gọi lại thành công thì không vào CONFIRMED, có thì vào được — backend/tests/test_state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback
- [x] T013 [P] [US3] [GĐ0] [Vai B] [~1h] Kiểm gọi lại đến trước bước xếp mức: lưu tin, chạy step_extract và step_fuse (không xếp mức), ghi xác nhận; nhật ký có bản ghi CALLBACK và bản ghi chuyển UNCONFIRMED sang CONFIRMED có mã người gọi (khóa hành vi) — backend/tests/test_center_flow.py — DoD: backend/tests/test_center_flow.py::test_callback_before_triage_confirms xanh — bằng chứng: backend/tests/test_center_flow.py::test_callback_before_triage_confirms (ba5512e); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T014 [P] [US3] [GĐ0] [Vai B] [~0.5h] Kiểm gọi lại trên sự vụ đã xếp mức với tin người thân của AC-F10-09: C tăng 0,30 hoặc chạm 1; mức không hạ; đúng một bản ghi CALLBACK mang mã người gọi; không có TransitionError; verification bằng da_xac_minh (đỏ ở phần nhãn) — backend/tests/test_center_flow.py — DoD: backend/tests/test_center_flow.py::test_callback_on_triaged_marks_verified_without_transition đỏ trước T010 — Cập nhật 19/12 (Claude, Minh chưa rà): Kiểm bằng cách cố ý làm hỏng mã: cho kết quả "xác nhận" ra nhãn chưa xác minh thì ca này và ca của T009 cùng đỏ; xanh trên CI của PR #176 (1cb4e04) — bằng chứng: backend/tests/test_center_flow.py::test_callback_on_triaged_marks_verified_without_transition
- [x] T015 [P] [US3] [GĐ0] [Vai E] [~0.5h] Kiểm xác nhận rồi chưa liên lạc được: C không giảm, nhãn giữ; sau đó sai thông tin: nhãn đổi, C giảm 0,60 so với lúc xác nhận (từ cộng 0,30 sang trừ 0,30) trước khi giới hạn, category vẫn P1 (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_unreachable_after_confirmed_keeps_credibility đỏ trước T017 — bằng chứng: `backend/tests/test_evidence.py::test_unreachable_after_confirmed_keeps_credibility` xanh; kiểm bằng cách cố ý làm hỏng mã (22/12/2026): cho "chưa liên lạc được" thay lần xác nhận thì đỏ

### Cài đặt

- [x] T016 [US3] [GĐ0] [Vai B] [~1h] Chặn vào CONFIRMED khi chưa có bằng chứng gọi lại xác nhận ở hàm chuyển trung tâm; C không tham gia điều kiện — backend/src/cuunan/domain/state_machine.py — bằng chứng: backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback
- [x] T017 [US3] [GĐ0] [Vai C] [~0.5h] Thành phần gọi lại của credibility() dùng latest_informative_callback của T003 thay cho lần gọi cuối — backend/src/cuunan/fusion/evidence.py — DoD: T015 xanh; backend/tests/test_center_flow.py::test_callback_confirms_then_safe_resolves vẫn xanh — bằng chứng: `credibility()` dùng `latest_informative_callback`; T015 (test_unreachable_after_confirmed_keeps_credibility) và test_callback_confirms_then_safe_resolves xanh trên `1914888`; commit f7a1ae6; PR #27, đã gộp `ece166c`
- [x] T018 [US3] [GĐ0] [Vai D] [~0.5h] Sửa lời nhắc cạnh ô ghi kết quả gọi lại thành: Chỉ kết quả còn nguy hiểm mới đánh dấu sự vụ là đã xác minh bằng gọi lại — web/src/components/console/incident-actions.tsx — DoD: không còn cụm chuyển sự vụ sang Đã xác minh; pnpm typecheck xanh — bằng chứng: `web/e2e/evidence.spec.ts` ca "ca P1 chua xac minh: goi lai roi nhan doi o hang doi va phieu" (máy chủ thật, 02/01/2027)

**Điểm dừng**: tiêu chí 2 và 3 của danh mục có kiểm thử; gọi lại trong luồng thật cho nhãn đúng.

---

## Phase 6: User Story 4 — Tin chia sẻ lại không được đếm là nguồn độc lập [GĐ0] (Ưu tiên story: Trung bình)

**Mục tiêu**: tin chia sẻ lại không cộng vào số nguồn độc lập. Nếu thiếu giờ, phase này là phần đầu tiên chuyển sang
GĐ1.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_evidence.py tests/test_dedup.py`

### Kiểm thử (viết trước)

- [x] T019 [US4] [GĐ0] [Vai E] [~0.5h] Kiểm hai tin của AC-F10-11 từ hai số 0900000101 và 0900000102, tin sau có cờ chia sẻ lại: independent_sources bằng 1, bằng chứng tin báo của tin sau có cụm chia sẻ lại, C bằng C trước khi gộp; sự vụ mới tạo chỉ từ một tin chia sẻ lại có independent_sources bằng 0 (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_reshare_not_counted_as_independent_source đỏ trước T020 — bằng chứng: `backend/tests/test_evidence.py::test_reshare_not_counted_as_independent_source` xanh; kiểm bằng cách cố ý làm hỏng mã (22/12/2026): tính cả tin chia sẻ lại vào nguồn độc lập thì đỏ

### Cài đặt

- [x] T020 [US4] [GĐ0] [Vai C] [~0.5h] Thêm hàm count_independent_sources (bỏ tin is_reshare, khóa theo contact_ref hoặc report_id) và gọi hàm này ở dòng đếm nguồn của merge_into và khi new_incident tạo sự vụ; bằng chứng tin báo của tin chia sẻ lại ghi không tính là nguồn độc lập — backend/src/cuunan/fusion/evidence.py, backend/src/cuunan/fusion/dedup.py — DoD: T019 xanh; backend/tests/test_dedup.py::test_merge_keeps_best_location_and_union_of_groups vẫn xanh; không sửa hàm _score (của F09 T011, T013) — bằng chứng: `count_independent_sources` ở backend/src/cuunan/fusion/evidence.py, gọi trong `merge_into` và `new_incident` (dedup.py); T019 (test_reshare_not_counted_as_independent_source) và test_merge_keeps_best_location_and_union_of_groups xanh trên `1914888`; không sửa `_score`; commit f7a1ae6 (365db24 cho phép 0 nguồn ở CSDL); PR #27, đã gộp `ece166c`

**Điểm dừng**: hết khối GĐ0.

---

## Phase 7: User Story 5 — Đếm nguồn theo người quan sát gốc [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: đếm nguồn trực tiếp, gián tiếp; tin trùng chữ là một nguồn; nhãn đồng loạt không cộng điểm.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_evidence.py -k "source or burst or identical"`

### Kiểm thử (viết trước)

- [x] T021 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm ba người thân ba số chỉ đạt mức hai nguồn, nạn nhân nhắn thêm thì tính đủ; kiểm hai tin có dấu và không dấu cùng nội dung tính một nguồn, ghi lý do tin trùng chữ (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_relatives_only_capped_at_two_sources và backend/tests/test_evidence.py::test_identical_text_counts_once đỏ trước T023 — bằng chứng: backend/tests/test_sources.py::test_relatives_only_capped_at_two_sources, backend/tests/test_sources.py::test_identical_text_counts_once (đặt ở test_sources.py thay vì test_evidence.py) (24/12/2026, Claude cho Hiếu, chờ rà)
- [x] T022 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm 3 số mới cùng dấu vân tay trong 10 phút: nhãn đồng loạt, không cộng nguồn, mức không đổi, sự vụ vẫn ở hàng đợi; 2 số hoặc ngoài cửa sổ thì không gắn nhãn (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_burst_from_new_numbers_labelled_dong_loat đỏ trước T024 — bằng chứng: backend/tests/test_sources.py::test_burst_from_new_numbers_labelled_dong_loat, backend/tests/test_sources.py::test_no_burst_below_threshold_or_outside_window, backend/tests/test_sources.py::test_number_that_already_wrote_in_this_wave_is_not_new (24/12/2026, Claude cho Hiếu, chờ rà)

### Cài đặt

- [x] T023 [US5] [GĐ1] [Vai C] [~3h] Khóa người quan sát gốc từ contact_ref và dấu vân tay văn bản của F06 (F06 T034), phân loại nguồn trực tiếp, gián tiếp, không tính kèm lý do; giới hạn thành phần nguồn ở mức hai nguồn khi chỉ có nguồn gián tiếp — backend/src/cuunan/fusion/sources.py (mới) — DoD: T021 xanh; T019 vẫn xanh; bản ghi TRIAGE có số nguồn trực tiếp, gián tiếp — bằng chứng: backend/src/cuunan/fusion/sources.py (tally_sources, RELATIVE_ONLY_CAP); dòng TRIAGE có "sources"; dấu vân tay chỉ lấy cho tin từ 6 từ trở lên để tin ngắn kiểu "cứu với" không bị tính là một người (24/12/2026, Claude cho Hiếu, chờ rà)
- [x] T024 [US5] [GĐ1] [Vai C] [~2h] Nhãn đồng loạt: hai tham số cấu hình credibility_burst_min_numbers bằng 3 và credibility_burst_window_minutes bằng 10, cờ SourceFlag, một bản ghi nhật ký mỗi cờ — backend/src/cuunan/fusion/sources.py, backend/src/cuunan/config.py, backend/env.example — DoD: T022 xanh; cờ không có trường mức hay trạng thái — bằng chứng: backend/src/cuunan/service/center.py::_flag_sources, config credibility_burst_*; hành động SOURCE_FLAG trong danh mục sổ F02; backend/tests/test_sources.py::test_split_keeps_the_burst_label (24/12/2026, Claude cho Hiếu, chờ rà)
- [x] T052 [US5] [GĐ1] [Vai C] [~2h] Tin chép sửa vài chữ trong cùng sự vụ không thành nguồn mới: độ giống Broder trên các cặp từ liền nhau, chặn khi khác con số hay khác tên người — backend/src/cuunan/fusion/sources.py, backend/src/cuunan/service/center.py — DoD: backend/tests/test_sources.py xanh; phát lại S1, S3, S5 không đổi C, số nguồn hay mức của sự vụ nào (research.md R-11) — bằng chứng: backend/tests/test_sources.py::test_a_copy_with_a_few_words_changed_adds_no_source — Cập nhật 01/01/2027 (Claude, Minh chưa rà)
- [x] T025 [US5] [GĐ1] [Vai E] [~2h] Định nghĩa trường nhãn observer_id và source_kind (tùy chọn) cho tin kịch bản; bộ kiểm kịch bản chấp nhận trường; chuyển định nghĩa cho F04 và F24 để S2 có nhãn — data/tools/check_scenario.py — DoD: python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11 vẫn sạch; data-model.md mục 6 khớp với bộ kiểm — bằng chứng: data/tools/check_scenario.py::_check_source_labels; backend/tests/test_scenario_files.py::test_source_labels_are_optional_and_checked (24/12/2026, Claude cho Hiếu, chờ rà)

**Điểm dừng**: đo được SC-005, SC-006 khi S2 có nhãn.

---

## Phase 8: User Story 6 — Lớp ngập thật, dữ liệu mưa lưu sẵn và bằng chứng theo vị trí mới [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: tiêu chí 1 của danh mục với lớp EMSR848 lưu sẵn; bằng chứng mưa lưu sẵn; không kết luận ngoài vùng phủ;
bằng chứng vùng ngập theo vị trí mới.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_evidence.py tests/test_center_flow.py -k "flood or rain or coverage or pin"`

### Kiểm thử (viết trước)

- [x] T026 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm lớp quan trắc nhỏ trong thư mục tạm: điểm trong đa giác có bằng chứng vùng ngập ghi bản lưu, nguồn cấp, thời điểm ảnh; điểm ngoài vùng phủ không có bằng chứng vùng ngập hay bằng chứng phủ định (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_observed_flood_layer_evidence_names_cached_source và backend/tests/test_evidence.py::test_outside_layer_coverage_no_flood_evidence đỏ trước T031 Cập nhật 16/12 (Minh): Vai B viết thay ở PR #129 (đỏ ở 85ef286); Luân (Vai E) đã rà 30/12 (`test_evidence.py` xanh). — bằng chứng: `backend/tests/test_evidence.py::test_observed_flood_layer_evidence_names_cached_source`, `::test_outside_layer_coverage_no_flood_evidence` chạy đạt ngày 24/12/2026 và 30/12/2026
- [x] T027 [P] [US6] [GĐ1] [Vai E] [~0.5h] Kiểm bản lưu mưa nhỏ: vượt ngưỡng thì có bằng chứng mua ghi bản lưu và thời điểm lưu; bản lưu không phủ thời điểm nhận tin thì không có (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_cached_rain_evidence đỏ trước T033 — bằng chứng: `backend/tests/test_evidence.py::test_cached_rain_evidence`
- [x] T028 [P] [US6] [GĐ1] [Vai B] [~0.5h] Kiểm ghim vị trí ra ngoài vùng ngập: bằng chứng cũ đánh dấu đã thay, trọng số 0, P1 giữ; sự vụ thiếu vị trí ghim vào vùng ngập thì có bằng chứng mới (đỏ) — backend/tests/test_center_flow.py — DoD: backend/tests/test_center_flow.py::test_pin_location_refreshes_flood_evidence đỏ trước T034 — bằng chứng: ba kiểm thử ở PR #124, đỏ ở 36b5b8e (ghim ra ngoài vùng, ghim vào vùng, tin gộp có vị trí tốt hơn). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T029 [US6] [GĐ1] [Vai A] [~1h] Kiểm điều khoản dùng và câu ghi công của sản phẩm EMSR848 (chỉ sản phẩm từ ảnh vệ tinh mở ngày 20/11/2025) và của nguồn dữ liệu mưa; ghi kết luận — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng nguồn dữ liệu, giấy phép, câu ghi công; T030 và T032 chỉ bắt đầu sau dòng này — Vai A quyết 31/12/2026: dùng lớp vệ tinh EMSR848 ở Chung kết, tính làm bằng chứng và dùng để tránh đường ngập; dùng mưa Open-Meteo — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 4, hai dòng nguồn dữ liệu có giấy phép và câu ghi công (câu chữ do Claude soạn, Minh chưa rà)
- [x] T030 [US6] [GĐ1] [Vai E] [~4h] Công cụ chuyển sản phẩm EMSR848 thành lớp ngập lưu sẵn: cắt theo vùng S1, đơn giản hóa, thuộc tính source_type bằng quan_trac, nguồn cấp, thời điểm ảnh, câu ghi công, đa giác vùng phủ — data/tools/build_flood_layer.py (mới) — DoD: sinh lại được data/reference/flood_zones_emsr848.geojson (mới) từ tệp tải về; không cần mạng khi chạy hệ thống — Cập nhật 31/12 (Claude, Minh chưa rà) — bằng chứng: data/tools/build_flood_layer.py chạy hai lần ra cùng tệp từng byte; backend/tests/test_build_flood_layer.py; sáu vùng còn trên 500 đỉnh, lý do ở research R-05
- [x] T031 [US6] [GĐ1] [Vai B] [~2h] Bộ nạp lớp ngập đọc nguồn cấp, thời điểm ảnh, vùng phủ; cấu hình chọn tệp lớp; trang sức khỏe báo loại lớp; vị trí gần đúng chỉ ghi, không tính — backend/src/cuunan/geo/coords.py, backend/src/cuunan/fusion/evidence.py, backend/src/cuunan/config.py — DoD: T026 xanh; backend/tests/test_geo.py::test_flood_layer_point_in_polygon vẫn xanh — bằng chứng: làm ở PR #129; vùng không khai source_type giữ luật cũ chờ T006; hai kiểm thử cũ đổi sang vị trí tọa độ theo luật GĐ1. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T032 [US6] [GĐ1] [Vai E] [~3h] Công cụ lưu sẵn lượng mưa 6 giờ theo xã cho cửa sổ 19 đến 21/11/2025 — data/tools/cache_rainfall.py (mới) — DoD: sinh data/reference/rainfall_s1.json (mới) có nguồn cấp, thời điểm lưu, giấy phép — Cập nhật 31/12 (Claude, Minh chưa rà) — bằng chứng: data/reference/rainfall_s1.json; backend/tests/test_cache_rainfall.py
- [x] T033 [US6] [GĐ1] [Vai C] [~1.5h] Sinh bằng chứng mua khi lượng mưa 6 giờ vượt ngưỡng cấu hình; bằng chứng mưa góp vào thành phần khớp hiểm họa (không cộng dồn với vùng ngập) — backend/src/cuunan/fusion/evidence.py — DoD: T027 xanh — bằng chứng: backend/src/cuunan/fusion/rain.py; `backend/tests/test_evidence.py::test_cached_rain_evidence`; `backend/tests/test_evidence.py::test_center_keeps_rain_evidence_right_through_intake_and_pin`; mưa thật của S1 đã có từ 31/12/2026 (T032)
- [x] T034 [US6] [GĐ1] [Vai B] [~2h] set_location và lần gộp có vị trí tốt hơn dựng lại bằng chứng vùng ngập; bằng chứng cũ được thay bằng bản có trọng số 0 và ghi đã thay bởi vị trí ghim; một bản ghi nhật ký — backend/src/cuunan/service/center.py — DoD: T028 xanh; backend/tests/test_center_flow.py vẫn xanh Cập nhật 16/12 (Minh): làm ở PR #124 (8b2cf59), refresh_zone_evidence; bằng chứng cũ giữ với trường mới EvidenceItem.superseded_by (chờ chủ F01 duyệt), không thêm bản ghi nhật ký. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: chủ F01 duyệt `EvidenceItem.superseded_by` 19/12/2026; `backend/tests/test_center_flow.py::test_pin_location_refreshes_flood_evidence`, `backend/tests/test_center_flow.py::test_pin_into_flood_zone_adds_evidence`, `backend/tests/test_center_flow.py::test_merge_with_better_location_refreshes_flood_evidence`
- [x] T035 [US6] [GĐ1] [Vai C] [~1h] Phối hợp F11 T032: chạy lại thanh an toàn S1 với lớp EMSR848, ghi số đo trước, sau và các sự vụ đổi mức — specs/010-evidence-credibility/research.md — DoD: bảng R-07 có dòng "Lớp thật" và commit — Cập nhật 31/12 (Claude, Minh chưa rà) — bằng chứng: research R-07, dòng "Lớp thật" ở f296cd93; backend/tests/test_observed_flood_layer.py; backend/tests/test_replay.py::test_s1_scenario_safety_bar

**Điểm dừng**: tiêu chí 1 của danh mục đạt với dữ liệu thật lưu sẵn.

---

## Phase 9: User Story 7 — Thang xác minh, lịch sử nguồn và thứ tự gọi lại [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: gọi lại có bốn câu; xác nhận tại chỗ là nguồn trực tiếp nhưng không xác minh; cờ số từng báo sai; danh
sách cần gọi lại sắp theo C.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_api.py tests/test_center_flow.py tests/test_evidence.py -k "callback or on_site or false_history"`

### Kiểm thử (viết trước)

- [x] T036 [P] [US7] [GĐ1] [Vai B] [~1h] Kiểm lệnh ghi gọi lại có bốn câu trả lời: bắt buộc với xác nhận, sai thông tin; không bắt buộc với chưa liên lạc được; số điện thoại trong câu trả lời bị che trong nhật ký (đỏ) — backend/tests/test_api.py — DoD: backend/tests/test_api.py::test_callback_with_four_questions đỏ trước T040 — bằng chứng: test_callback_with_four_questions và test_callback_answers_optional_until_console_ships ở PR #122, đỏ ở 0541a29. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T037 [P] [US7] [GĐ1] [Vai B] [~0.5h] Kiểm xác nhận của người tại chỗ và báo cáo của đội: thêm một nguồn trực tiếp, verification vẫn chua_xac_minh, không vào CONFIRMED (đỏ) — backend/tests/test_evidence.py — DoD: backend/tests/test_evidence.py::test_on_site_confirmation_counts_direct_not_confirmed đỏ trước T042 Cập nhật 16/12 (Minh): test_on_site_confirmation_counts_direct_not_confirmed ở PR #122 (0541a29), phần người tại chỗ; phần báo cáo của đội chờ F15. — bằng chứng: `backend/tests/test_evidence.py::test_on_site_confirmation_counts_direct_not_confirmed`, `::test_team_report_counts_as_direct_source_not_confirmation` — Cập nhật 24/12 (Claude, Minh chưa rà): báo cáo của đội đã có kiểm thử cho cả hai đường (cán bộ ghi, đội bấm nút); bỏ loại `doi_hien_truong` khỏi nguồn trực tiếp thì ba kiểm thử đỏ — bằng chứng: `backend/tests/test_evidence.py::test_the_team_button_safe_is_a_field_report`
- [x] T038 [P] [US7] [GĐ1] [Vai B] [~0.5h] Kiểm số 0900000201 đã có kết quả sai thông tin rồi gửi tin của AC-F10-19: sự vụ có cờ số từng báo sai, mức không đổi, không REJECTED, tin không cộng nguồn (đỏ) — backend/tests/test_center_flow.py — DoD: backend/tests/test_center_flow.py::test_number_with_false_history_flagged_not_blocked đỏ trước T043 — bằng chứng: test_number_with_false_history_flagged_not_blocked viết ở PR #122, đặt xfail(strict) chờ T043 (Vai C). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T039 [P] [US7] [GĐ1] [Vai B] [~0.5h] Kiểm danh sách cần gọi lại: theo mức, rồi C tăng dần, rồi thời gian chờ giảm dần; sự vụ đã xác minh không có mặt; thứ tự của danh sách sự vụ chính không đổi (đỏ) — backend/tests/test_api.py — DoD: backend/tests/test_api.py::test_callback_queue_order đỏ trước T044 — bằng chứng: test_callback_queue_order ở PR #122 (0541a29); thứ tự mức theo sort_key của F11 (P1, CHO_NGUOI_DUYET, P2, P3). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T040 [US7] [GĐ1] [Vai B] [~2h] Thêm CallbackAnswers vào lệnh ghi gọi lại, lưu vào bằng chứng gọi lại, che số điện thoại bằng hàm che của F02 trước khi ghi nhật ký — backend/src/cuunan/api/schemas.py, backend/src/cuunan/service/center.py — DoD: T036 xanh — bằng chứng: làm ở PR #122 (9259157). 422 khi thiếu bốn câu nằm sau cấu hình CUUNAN_CALLBACK_ANSWERS_REQUIRED, mặc định tắt tới khi T041 có ô bốn câu. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T041 [US7] [GĐ1] [Vai D] [~3h] Ô ghi gọi lại có bốn câu cố định, ẩn bốn câu khi chọn chưa liên lạc được, hiện số lần gọi không được — web/src/components/console/incident-actions.tsx — DoD: pnpm typecheck xanh; kiểm tay theo quickstart.md bước 4 — bằng chứng: `web/e2e/evidence.spec.ts` ca "ca P1 chua xac minh: goi lai roi nhan doi o hang doi va phieu" (máy chủ thật, 02/01/2027); `web/test/callback.test.mjs`
- [x] T042 [US7] [GĐ1] [Vai B] [~2h] Thêm giá trị nguoi_tai_cho vào EvidenceType (chủ F01 duyệt) và bảng liệt kê ở lược đồ; lệnh ghi xác nhận tại chỗ; báo cáo hiện trường của đội (F15) sinh doi_hien_truong — backend/src/cuunan/domain/enums.py, infra/db/schema.sql, backend/src/cuunan/service/center.py — DoD: T037 xanh; backend/tests/test_schema_sql.py::test_sql_enum_matches_domain xanh Cập nhật 16/12 (Minh): làm ở PR #122 (9259157): EvidenceType.nguoi_tai_cho, enum SQL, POST /api/incidents/{id}/on-site; số nguồn giữ người tại chỗ khi gộp tin. Chờ chủ F01 duyệt giá trị enum; nhãn tiếng Việt ở vocab.ts là việc Vai D. — bằng chứng: `POST /api/incidents/{id}/on-site` với `doi_cuu_ho` sinh `doi_hien_truong` (cán bộ ghi, 24/12/2026); giá trị enum chờ chủ F01 duyệt ở PR; nút trên màn hình là việc Vai D — Cập nhật 24/12 (Claude, Minh chưa rà): nút "Đã đưa ra an toàn" của đội (F15) sinh `doi_hien_truong`; hai cán bộ ghi lời của cùng một đội chỉ tính một nguồn; ghi chú che số trước khi vào sổ — bằng chứng: `backend/tests/test_evidence.py::test_the_team_button_safe_is_a_field_report`, `::test_one_team_is_one_source_whoever_writes_it_down`, `::test_notes_of_the_desk_are_masked_in_the_evidence_book`
- [x] T043 [US7] [GĐ1] [Vai C] [~2h] Cờ số từng báo sai theo khóa liên lạc, chỉ trong đợt, chỉ người duyệt thấy, không cộng nguồn — backend/src/cuunan/fusion/sources.py, backend/src/cuunan/service/views.py — DoD: T038 xanh; backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case vẫn xanh — bằng chứng: backend/tests/test_center_flow.py::test_number_with_false_history_flagged_not_blocked, backend/tests/test_sources.py::test_false_history_flag_is_shown_to_the_desk_only; cờ TẮT mặc định (CUUNAN_CREDIBILITY_FALSE_REPORT_FLAG) tới khi Vai A rà căn cứ theo research.md R-09 (24/12/2026, Claude cho Hiếu, chờ rà)
- [x] T044 [US7] [GĐ1] [Vai B] [~1.5h] Điểm cuối GET /api/callback-queue (mới) cho truc_xa và chi_huy — backend/src/cuunan/api/main.py — DoD: T039 xanh; không đổi /api/incidents Cập nhật 16/12 (Minh): làm ở PR #122 (9259157), quyền callback_queue.view; flags luôn rỗng tới T043 — bằng chứng: backend/tests/test_api.py::test_callback_queue_order, backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case; xanh trên CI của feat/khung-du-an ở 9a32c5b; điểm cuối và quyền callback_queue.view; cờ số từng báo sai còn chờ T043
- [x] T045 [US7] [GĐ1] [Vai D] [~2h] Danh sách cần gọi lại trên bàn trực, mỗi dòng có mức, C, thời gian chờ, nhãn xác minh — web/src/components/console/callback-queue.tsx (mới) — DoD: pnpm typecheck xanh; kiểm tay theo quickstart.md bước 4 — bằng chứng: `web/e2e/evidence.spec.ts` ca "danh sach can goi lai: dung thu tu may chu, goi xong thi roi danh sach" (máy chủ thật, 02/01/2027)

**Điểm dừng**: thang xác minh và lịch sử nguồn chạy trên S2.

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T046 [GĐ0] [Vai A] [~0.5h] Khai báo AI cho F10 GĐ0: bản nháp spec, plan, tasks và mã sửa sổ bằng chứng có AI hỗ trợ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F10 ghi công cụ, phần việc, người rà — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F10 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T047 [GĐ0] [Vai E] [~0.5h] Chạy quickstart.md bước 1, 2, 4 trên máy đủ bộ nhớ ở OFFLINE; ghi số đo sau sửa vào research.md R-07; sửa cột Hiện trạng của spec theo kết quả thật — specs/010-evidence-credibility/quickstart.md — DoD: Hiện trạng ghi commit mới; python tools/check_specs.py --strict specs/010-evidence-credibility báo 0 lỗi — bằng chứng: chạy ngày 24/12/2026 ở `9937839b`; kết quả ở mục Hiện trạng và `research.md` R-07; chip trên màn hình còn chờ T011
- [x] T048 [GĐ1] [Vai B] [~1h] Công khai trọng số C và ngưỡng đồng loạt ở /api/meta, kèm kiểm thử test_meta_exposes_credibility_weights viết trước — backend/src/cuunan/api/main.py — DoD: backend/tests/test_api.py::test_meta_exposes_credibility_weights xanh Cập nhật 16/12 (Minh): trọng số C ở PR #122 (9259157). Ngưỡng đồng loạt chưa công bố vì chưa có bộ phát hiện đồng loạt trong mã. — bằng chứng: backend/tests/test_api.py::test_meta_exposes_credibility_weights (burst_threshold) (24/12/2026, Claude cho Hiếu, chờ rà)
- [x] T049 [GĐ1] [Vai B] [~0.5h] Kiểm ghi chú gọi lại có số điện thoại bị che trong nhật ký, sau khi phần che của F02 đã gộp — backend/tests/test_center_flow.py — DoD: backend/tests/test_center_flow.py::test_callback_note_masked_in_ledger xanh — bằng chứng: test_callback_note_masked_in_ledger ở PR #122, xanh nhờ phần che của F02. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T050 [GĐ1] [Vai D] [~3h] Kiểm thử đầu cuối: hàng đợi có chip chưa xác minh cho ca P1, ghi gọi lại, chip đổi sang đã xác minh bằng gọi lại, sổ bằng chứng ghi lớp tổng hợp — web/e2e/evidence.spec.ts (mới) — DoD: pnpm test:e2e xanh trên CI — bằng chứng: `web/e2e/evidence.spec.ts` (máy chủ giả, CI và máy chủ thật, 02/01/2027)
- [x] T051 [GĐ1] [Vai A] [~0.5h] Khai báo AI cho phần GĐ1 của F10 và ghi công nguồn dữ liệu ngập, mưa — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho phần GĐ1; tools/check_licenses.py sạch — Vai A quyết nguồn 31/12/2026 (T029); câu chữ do Claude soạn, Minh chưa rà — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md, dòng ngày 31/12/2026 và hai dòng nguồn ở mục 4; docs/minh-bach/ghi-cong.md, hai dòng EMSR848 và Open-Meteo của bàn trực; backend/tests/test_transparency_pack.py::test_attribution_sources_listed

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự theo rủi ro cho buổi demo: lỗi trình bày số minh họa như thật (US1) trước, rồi tiêu chí nguyên văn của danh mục
(US2, US3), rồi lỗi đếm nguồn (US4). Tổng 13,5h: Vai B 3h, Vai C 3,5h, Vai D 2h, Vai E 4,5h, Vai A 0,5h. Nếu thiếu
người, cắt theo thứ tự sau:

1. T019, T020: C bị đẩy lên bởi tin chia sẻ lại, nhưng không đổi mức.
2. T015, T017: lỗi chỉ xảy ra khi có lần gọi không được sau một lần xác nhận.
3. T013: lần chuyển đã đúng trong mã, chỉ thiếu khóa.

Không cắt T001, T004, T005, T006, T010, T011, T018. Việc bị cắt đổi nhãn sang [GĐ1] và chuyển khối.

- T001 · Vai E · ~0.5h · đo S1 trước khi sửa, chụp mức từng sự vụ
- T004 · Vai E · ~0.5h · kiểm thử bằng chứng vùng ngập tổng hợp (đỏ)
- T005 · Vai E · ~1h · kiểm thử phát lại S1 không cộng điểm từ lớp tổng hợp (đỏ)
- T006 · Vai C · ~1.5h · lớp tổng hợp có nguồn tiếng Việt, trọng số 0, không tính vào C
- T002 · Vai E · ~0.5h · kiểm thử hàm nhãn xác minh (đỏ)
- T007 · Vai B · ~0.5h · kiểm thử hàng đợi có nhãn chưa xác minh (đỏ)
- T009 · Vai B · ~0.5h · kiểm thử nhãn sau gọi lại (đỏ)
- T010 · Vai B · ~0.5h · trường verification trong incident_view
- T011 · Vai D · ~1.5h · chip nhãn xác minh trên hàng đợi và chi tiết
- T018 · Vai D · ~0.5h · sửa lời nhắc ô ghi gọi lại
- T014 · Vai B · ~0.5h · kiểm thử gọi lại trên sự vụ đã xếp mức
- T008 · Vai E · ~0.5h · kiểm thử quét C giữ P1 (khóa hành vi)
- T013 · Vai B · ~1h · kiểm thử gọi lại trước bước xếp mức (khóa hành vi)
- T015 · Vai E · ~0.5h · kiểm thử chưa liên lạc được không xóa xác nhận (đỏ)
- T019 · Vai E · ~0.5h · kiểm thử tin chia sẻ lại không là nguồn (đỏ)
- T046 · Vai A · ~0.5h · khai báo AI
- T047 · Vai E · ~0.5h · chạy quickstart OFFLINE và cập nhật Hiện trạng

### GĐ1 (13/12 → 07/01)

Tuần theo báo cáo mục 10.2; đóng băng mã Chung kết ngày 05/01/2027. Bản nháp không chuyển việc nào từ GĐ0 sang khối
này. Việc bị cắt theo thứ tự ở trên sẽ được thêm vào đầu tuần 1, kèm lý do.

- T029 · Vai A · ~1h · kiểm giấy phép và câu ghi công EMSR848, dữ liệu mưa (tuần 1)
- T026 · Vai E · ~1h · kiểm thử lớp quan trắc và vùng phủ (tuần 1)
- T027 · Vai E · ~0.5h · kiểm thử bằng chứng mưa (tuần 1)
- T028 · Vai B · ~0.5h · kiểm thử ghim vị trí dựng lại bằng chứng (tuần 1)
- T030 · Vai E · ~4h · công cụ chuyển EMSR848 thành lớp lưu sẵn (tuần 1)
- T031 · Vai B · ~2h · bộ nạp lớp có nguồn cấp, vùng phủ (tuần 1)
- T032 · Vai E · ~3h · công cụ lưu sẵn mưa 6 giờ (tuần 2)
- T033 · Vai C · ~1.5h · bằng chứng mưa (tuần 2)
- T034 · Vai B · ~2h · dựng lại bằng chứng vùng ngập khi vị trí đổi (tuần 2)
- T035 · Vai C · ~1h · chạy lại thanh an toàn S1 với lớp thật cùng F11 (tuần 2)
- T021 · Vai E · ~1h · kiểm thử người thân và tin trùng chữ (tuần 2)
- T022 · Vai E · ~1h · kiểm thử đồng loạt (tuần 2)
- T023 · Vai C · ~3h · khóa người quan sát gốc và phân loại nguồn (tuần 2)
- T024 · Vai C · ~2h · nhãn đồng loạt và cấu hình ngưỡng (tuần 3)
- T025 · Vai E · ~2h · trường nhãn người quan sát gốc cho S2 (tuần 2, trước khi F04 sinh S2)
- T036 · Vai B · ~1h · kiểm thử bốn câu gọi lại (tuần 3)
- T037 · Vai B · ~0.5h · kiểm thử xác nhận tại chỗ (tuần 3)
- T038 · Vai B · ~0.5h · kiểm thử số từng báo sai (tuần 3)
- T039 · Vai B · ~0.5h · kiểm thử danh sách cần gọi lại (tuần 3)
- T040 · Vai B · ~2h · bốn câu gọi lại trong lệnh ghi (tuần 3)
- T041 · Vai D · ~3h · ô ghi gọi lại có bốn câu (tuần 3)
- T042 · Vai B · ~2h · giá trị người tại chỗ và lệnh xác nhận tại chỗ (tuần 3)
- T043 · Vai C · ~2h · cờ số từng báo sai (tuần 3)
- T044 · Vai B · ~1.5h · điểm cuối danh sách cần gọi lại (tuần 4)
- T045 · Vai D · ~2h · danh sách cần gọi lại trên bàn trực (tuần 4)
- T048 · Vai B · ~1h · công khai trọng số C ở /api/meta (tuần 4)
- T049 · Vai B · ~0.5h · kiểm che ghi chú gọi lại sau F02 (tuần 4)
- T050 · Vai D · ~3h · kiểm thử đầu cuối nhãn xác minh (tuần 4)
- T051 · Vai A · ~0.5h · khai báo AI phần GĐ1 và ghi công dữ liệu (tuần 4)
- T052 · Vai C · ~2h · tin chép sửa vài chữ không thành nguồn mới (tuần 4)

Tổng GĐ1 47,5h.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F10-01 | `backend/tests/test_center_flow.py::test_full_rescue_flow` (đã có, lớp tổng hợp); `backend/tests/test_evidence.py::test_observed_flood_layer_evidence_names_cached_source` (đã có) | T026, T030, T031 |
| AC-F10-02 | `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback` (đã có) | T012, T016 |
| AC-F10-03 | `backend/tests/test_center_flow.py::test_callback_before_triage_confirms` (đã có) | T013 |
| AC-F10-04 | `backend/tests/test_triage.py::test_p1_floor_holds_even_with_low_confidence_and_credibility` (đã có); `backend/tests/test_api.py::test_queue_marks_unverified_life_case` (đã có); `web/e2e/evidence.spec.ts` (GĐ1) | T007, T010, T011, T050 |
| AC-F10-05 | `backend/tests/test_evidence.py::test_synthetic_flood_zone_labelled_and_not_counted` (đã có) | T004, T006 |
| AC-F10-06 | `backend/tests/test_replay.py::test_s1_no_credit_from_synthetic_flood_layer` (đã có); `backend/tests/test_replay.py::test_s1_scenario_safety_bar` (đã có) | T001, T005, T006 |
| AC-F10-07 | `backend/tests/test_triage.py::test_life_case_stays_p1_for_any_credibility` (đã có) | T008 |
| AC-F10-08 | `backend/tests/test_evidence.py::test_verification_status_uses_latest_informative_callback`, `backend/tests/test_api.py::test_verification_mark_after_confirmed_callback` (đã có) | T002, T003, T009, T010, T011 |
| AC-F10-09 | `backend/tests/test_center_flow.py::test_callback_on_triaged_marks_verified_without_transition` (đã có); `backend/tests/test_center_flow.py::test_callback_confirms_then_safe_resolves` (đã có) | T014, T010, T018 |
| AC-F10-10 | `backend/tests/test_evidence.py::test_unreachable_after_confirmed_keeps_credibility` (đã có) | T015, T017 |
| AC-F10-11 | `backend/tests/test_evidence.py::test_reshare_not_counted_as_independent_source` (đã có) | T019, T020 |
| AC-F10-12 | `backend/tests/test_sources.py::test_relatives_only_capped_at_two_sources` (đã có) | T021, T023, T025 |
| AC-F10-13 | `backend/tests/test_sources.py::test_identical_text_counts_once` (đã có) | T021, T023 |
| AC-F10-14 | `backend/tests/test_sources.py::test_burst_from_new_numbers_labelled_dong_loat` (đã có) | T022, T024 |
| AC-F10-15 | `backend/tests/test_evidence.py::test_cached_rain_evidence` (đã có) | T027, T032, T033 |
| AC-F10-16 | `backend/tests/test_evidence.py::test_outside_layer_coverage_no_flood_evidence` (đã có) | T026, T031 |
| AC-F10-17 | `backend/tests/test_api.py::test_callback_with_four_questions` (đã có) | T036, T040, T041 |
| AC-F10-18 | `backend/tests/test_evidence.py::test_on_site_confirmation_counts_direct_not_confirmed` (đã có) | T037, T042 |
| AC-F10-19 | `backend/tests/test_center_flow.py::test_number_with_false_history_flagged_not_blocked` (đã có) | T038, T043 |
| AC-F10-20 | `backend/tests/test_api.py::test_callback_queue_order` (đã có) | T039, T044, T045 |
| AC-F10-21 | `backend/tests/test_center_flow.py::test_pin_location_refreshes_flood_evidence` (đã có) | T028, T034 |
| AC-F10-22 | `backend/tests/test_sources.py::test_a_copy_with_a_few_words_changed_adds_no_source` (đã có) | T052 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phụ thuộc ngoài F10** (không làm trùng, chỉ chờ):
  - F09: T020 sửa dòng đếm nguồn trong `merge_into` và lời tạo sự vụ trong `new_incident` của `backend/src/cuunan/fusion/dedup.py`. F09 T011, T013 sửa hàm
    `_score` cùng tệp. Hai bên gộp lần lượt, bên sau rebase.
  - F01, F11: vế "category vẫn P1" của T015 và "P1 giữ" của T028 dựa vào bản sửa lỗi xếp lại tự hạ P1 (F01 viết, F11
    T009 kiểm, kịch bản số 6 của spec F11). Nếu bản sửa chưa gộp khi chạy T015 thì vế đó đỏ vì lỗi của F01, không phải của F10; ghi lại,
    không sửa `_retriage` trong F10.
  - F11: T032 của F11 chạy lại thanh an toàn sau khi có lớp thật (T035 của F10). T006 của F11 thêm câu "xác minh song
    song" cho P1 có C thấp; T008 của F10 không lặp lại kiểm thử đó.
  - F12: các việc về nhãn nguồn lớp ngập trên bản đồ trong tasks của F12 đang chờ F10. T006 của F10 cung cấp
    `source_type` và nguồn tiếng Việt cho các việc đó.
  - F01: duyệt giá trị `nguoi_tai_cho` (T042). Hàm nhãn xác minh nằm ngoài `domain/`, nên GĐ0 không cần F01 duyệt.
  - F02: hàm che chữ tự do (T040, T049).
  - F06: dấu vân tay văn bản (F06 T034) trước T023.
  - F04, F24: S2 có trường nhãn người quan sát gốc (sau T025) để đo SC-005, SC-006.
  - F15 (spec chính ở PR #8): báo cáo hiện trường của đội (T042).
  - F26 (spec chính ở PR #11): giới hạn vai được ghi gọi lại; F10 không làm lại.
  - Gợi ý địa chỉ và vị trí ứng viên ở ONLINE đang làm — nhánh feat/goong-geo; T034 áp dụng khi cán bộ chọn vị trí từ
    nhánh đó.
- **Trong F10**:
  - T001 trước T005, T006.
  - T002 trước T003; T003 trước T010, T017.
  - T004, T005 trước T006.
  - T007, T009 trước T010; T010 trước T011.
  - T015 trước T017; T019 trước T020.
  - Trong mỗi phase GĐ1, kiểm thử đi trước cài đặt.
  - T029 trước T030, T032; T030 trước T031, T035.
- **Song song**: các việc có `[P]` trong cùng phase chỉ thêm hàm kiểm thử mới vào cùng tệp (thêm hàm, không sửa hàm của
  người khác).

## Ví dụ chạy song song (Parallel Example)

```text
Sáng 11/12: Vai E làm T001 rồi viết T004, T005, T002; Vai B viết T007, T009, T014.
Trưa 11/12: Vai C làm T006 khi T004, T005 đã đỏ, rồi T003; Vai B làm T010 sau T003; Vai D làm T018.
Chiều 11/12 (trước 16:00): Vai D làm T011; Vai E viết T008, T015, T019; Vai C làm T017, T020; Vai B viết T013;
Vai A làm T046; Vai E làm T047 sau cùng.
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0: ghi rõ lớp tổng hợp và bỏ phần cộng điểm của nó; thêm nhãn xác minh tách khỏi trạng thái; sửa thành phần gọi
   lại; bỏ tin chia sẻ lại khỏi số nguồn. GĐ0 không đổi hợp đồng chung của F01, không thêm chuyển trạng thái, không thêm
   phụ thuộc.
2. GĐ1 tuần 1–2: lớp EMSR848 và bản lưu mưa (sau khi Vai A kiểm giấy phép), dựng lại bằng chứng khi vị trí đổi, chạy
   lại thanh an toàn cùng F11, khóa người quan sát gốc.
3. GĐ1 tuần 3–4: đồng loạt, thang xác minh, cờ số từng báo sai, danh sách cần gọi lại, kiểm thử đầu cuối.

## Ghi chú (Notes)

- Bản nháp chuẩn bị sẵn cho Tiến (chủ F10 theo #2). Tiến sửa tự do, kể cả vai và giờ.
- Không có dòng nào trong tasks này sửa `docs/FEATURES.md`, `.specify/` hay `tools/`.
- Mọi tin, ghi chú gọi lại và số điện thoại trong kiểm thử là dữ liệu tổng hợp (0900000xxx).

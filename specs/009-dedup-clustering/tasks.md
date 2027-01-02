# Tasks: F09 — Gộp trùng và gộp cụm sự vụ

**Đầu vào**: `specs/009-dedup-clustering/` gồm spec.md, plan.md, research.md, data-model.md, contracts/dedup-api.md, quickstart.md
**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026
**Kiểm thử**: bắt buộc (CC-11). Mỗi story có mục "Kiểm thử (viết trước)" đứng trước "Cài đặt"; kiểm thử phải đỏ trước khi cài đặt.

Định dạng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ ước lượng, rồi mô tả, đường dẫn và DoD (việc đã xong ghi bằng chứng thay cho DoD). `[P]` là làm song song được
(khác tệp, không phụ thuộc việc chưa xong). Vai theo `docs/FEATURES.md` mục 5.5: A trưởng nhóm, sản phẩm, pháp lý;
B backend và điều phối; C AI/NLP và đánh giá; D frontend; E dữ liệu, QA, trình phát lại.

Thứ tự làm GĐ0 đặt lỗi gộp nhầm trước (US2, US3), rồi cờ vùng biên (US4), kiểm thử hồi quy (US1), cuối cùng là
tách cụm (US5). Số thứ tự phase theo số story, không phải thứ tự làm; thứ tự làm nằm ở "Lịch theo mốc".

## Phase 1: Chuẩn bị (Setup)

- [x] T001 [GĐ0] [Vai E] [~0.5h] Đo lại mức nền gộp trên S1 bằng bộ quy tắc ở nhánh chung trước khi sửa, ghi precision, recall, F1 gộp, số sự vụ hệ thống và số sự vụ vàng — specs/009-dedup-clustering/research.md — DoD: bảng "Mức nền đã đo" có số đo lại kèm commit; chênh với 0,958, 0,59, 0,73 thì ghi lý do — Cập nhật 23/12 (Claude, Minh chưa rà): đo bù trên commit `f79e2cc`, trùng 0,958, 0,59 và 0,73 của phiên 10/12 — bằng chứng: research.md mục Mức nền đã đo

## Phase 2: Nền tảng (Foundational)

**Chặn**: US4 và US5 cần hợp đồng cờ và trường mới của sự vụ.

- [x] T002 [GĐ0] [Vai B] [~0.5h] Viết kiểm thử hợp đồng DuplicateCandidate (không trỏ chính sự vụ, điểm trong 0 tới 1, lý do không rỗng, mỗi sự vụ một cờ) và trường possible_duplicates, split_from của Incident có mặc định — backend/tests/test_models.py — DoD: kiểm thử mới chạy và đỏ trước khi có T003 — bằng chứng: TestDuplicateCandidate ở PR #125, đỏ ở 8622ced. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T003 [GĐ0] [Vai B] [~1h] Thêm DuplicateCandidate, Incident.possible_duplicates, Incident.split_from cùng validator theo data-model.md mục 1 — backend/src/cuunan/domain/models.py — DoD: T002 xanh; `uv run pyright src` 0 lỗi; các kiểm thử cũ của test_models.py và test_center_flow.py vẫn xanh Cập nhật 16/12 (Minh): làm ở PR #125 (e9a9760), kèm cột SQL; chờ chủ F01 duyệt hợp đồng mới. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: chủ F01 duyệt hợp đồng 19/12/2026; `backend/tests/test_models.py::TestDuplicateCandidate`

## Phase 3: User Story 1 — Gộp các tin về cùng một hộ thành một sự vụ [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khóa hồi quy cho phần gộp đã chạy, gồm ba người thân ba số, lý do gộp nêu khóa thôn với tin không dấu, mở lại sự vụ bị bác bỏ và giữ P1 khi gộp.

**Kiểm thử độc lập**: đưa tin vào lõi điều phối, đọc sự vụ, danh sách tin và nhật ký.

### Kiểm thử (viết trước)

- [x] T004 [US1] [GĐ0] [Vai C] [~1h] Viết test_unaccented_old_district_merge_names_hamlet: đưa đúng hai tin của AC-F09-05 qua lõi, khẳng định cùng sự vụ và lý do của bản ghi MERGE có khóa thôn Mỹ Xuân (kiểm thử có sẵn test_full_rescue_flow không kiểm lý do; lý do hiện chỉ có tuổi 85 vì khóa thôn của hai tin là thon my xuan và thon my xuan hoa) — backend/tests/test_center_flow.py — DoD: kiểm thử đỏ với mã hiện tại vì thiếu khóa thôn trong lý do, xanh sau T011 — bằng chứng: backend/tests/test_center_flow.py::test_unaccented_old_district_merge_names_hamlet; kiểm thử vào cùng commit 0768066 với mã; chạy lại trên mã của commit cha (0768066^): đỏ; xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T005 [P] [US1] [GĐ0] [Vai E] [~1h] Viết test_three_relatives_three_phones_one_incident: ba tin tổng hợp về nhà bà H. thôn Mỹ Xuân từ ba số 0900000101, 0900000102, 0900000103 trong 2 giờ, một tin không dấu (AC-F09-01) — backend/tests/test_center_flow.py — DoD: kiểm thử xanh; khẳng định một sự vụ, ba report_ids, hai bản ghi MERGE — bằng chứng: backend/tests/test_center_flow.py::test_three_relatives_three_phones_one_incident (ad2df47); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T006 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết test_merge_into_rejected_reopens_with_one_merge_record: người bác bỏ sự vụ, tin mới cùng hộ không nói đã an toàn được gộp vào (AC-F09-06) — backend/tests/test_center_flow.py — DoD: kiểm thử xanh; đúng một bản ghi REJECTED → TRIAGED và một bản ghi MERGE có msg_id, score, reasons; ledger.verify() đúng — bằng chứng: backend/tests/test_center_flow.py::test_merge_into_rejected_reopens_with_one_merge_record (ad2df47); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T007 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết test_merge_with_falling_water_keeps_p1: sự vụ P1 có người già nằm liệt, gộp tin "nuoc dang rut roi nhung van con ket tren mai" (AC-F09-07) — backend/tests/test_center_flow.py — DoD: kiểm thử có trong repo và khẳng định nhóm dễ tổn thương, loại nguy hiểm không mất; nếu nó đỏ chỉ vì mức P1 bị xếp lại tự hạ thì đánh dấu xfail strict kèm lý do trỏ T022, T023 của specs/001-domain-state-machine (bỏ xfail khi bản sửa đó vào); nếu xanh ngay thì giữ xanh, không đánh xfail — bằng chứng: kiểm thử khóa hành vi theo DoD (xanh ngay nên giữ xanh, không xfail): `backend/tests/test_center_flow.py::test_merge_with_falling_water_keeps_p1` xanh; phần "nhóm dễ tổn thương, loại nguy hiểm không mất" nằm ở `::test_merge_with_falling_water_keeps_vulnerable_and_hazards`; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: gộp tin thay nhóm dễ tổn thương và loại nguy hiểm của sự vụ bằng của tin mới (ở fusion/dedup.py) thì `tests/test_center_flow.py::test_merge_with_falling_water_keeps_vulnerable_and_hazards` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T008 [US1] [GĐ1] [Vai C] [~1h] Bản ghi MERGE ghi thêm nguồn quyết định (rules, live, cached) và các trường bị tin mới làm đổi (số người, xu hướng nước, nhóm dễ tổn thương) — backend/src/cuunan/service/center.py — DoD: thêm khẳng định payload vào test_merge_into_rejected_reopens_with_one_merge_record và kiểm thử xanh; FR-008 — bằng chứng: backend/tests/test_center_flow.py::test_merge_into_rejected_reopens_with_one_merge_record (ad2df47); xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm kiểm**: phần gộp đã chạy có kiểm thử hồi quy cho AC-F09-01, AC-F09-05, AC-F09-06, AC-F09-07.

## Phase 4: User Story 2 — Không gộp nhầm hai hộ khác nhau [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: sửa lỗi gộp nhầm hai hộ cùng thôn và hai thôn cùng xã đã tái hiện; precision gộp không giảm.

**Kiểm thử độc lập**: chấm cặp tin bằng bộ gộp; phát lại S1 bằng bộ quy tắc.

### Kiểm thử (viết trước)

- [x] T009 [P] [US2] [GĐ0] [Vai C] [~1h] Viết test_two_households_same_hamlet_not_merged, test_two_named_people_same_hamlet_flagged_not_merged (ông T. và anh K. thôn Mỹ Xuân), test_different_hamlets_same_commune_never_merge (thôn Phú Thứ và thôn Phước Mỹ, không cờ), test_hamlet_prefix_variants_still_match (thon My Xuan, Hoa Thinh và thôn Mỹ Xuân xã Hòa Thịnh) — backend/tests/test_dedup.py — DoD: bốn kiểm thử chạy; ba kiểm thử đầu đỏ với mã hiện tại; các kiểm thử cũ của tệp vẫn xanh — bằng chứng: backend/tests/test_dedup.py::test_two_households_same_hamlet_not_merged, ::test_two_named_people_same_hamlet_flagged_not_merged, ::test_different_hamlets_same_commune_never_merge, ::test_hamlet_prefix_variants_still_match; kiểm thử vào cùng commit 0768066 với mã; chạy lại trên mã của commit cha (0768066^): đỏ cả bốn (DoD đòi ba ca đầu; ca thứ tư cũng đỏ vì mã cũ không ghép thôn trùng tiền tố); xanh trên `1914888`; PR #27, đã gộp `ece166c`
- [x] T010 [P] [US2] [GĐ0] [Vai E] [~1h] Viết test_s1_dedup_precision_guard: phát lại S1 bằng bộ quy tắc, precision gộp ≥ 0,958, S1-0053, S1-0064, S1-0072, S1-0074 không bị gộp vào sự vụ của hộ khác, số sự vụ có cờ ≤ 15% (AC-F09-10) — backend/tests/test_replay.py — DoD: kiểm thử chạy trong `uv run pytest -q`; phần đếm cờ được bật sau T017 — bằng chứng: backend/tests/test_replay.py::test_s1_dedup_precision_guard (19760ac); xanh trên CI của feat/khung-du-an ở 9a32c5b; phần đếm cờ đã bật ở `backend/tests/test_replay.py::test_s1_flag_rate_within_target` nhưng CHƯA ĐẠT mục tiêu: 12/59 sự vụ mang cờ (20%, mục tiêu tối đa 15%), kiểm thử đánh dấu xfail có lý do; ô này chỉ xác nhận đã viết kiểm thử, phần chỉnh luật là T011, T013, T037 — Cập nhật 25/12 (Claude, Minh chưa rà): số đo ngày 24/12 của phần đếm cờ là 15/59 sự vụ (25%), vẫn chưa đạt mục tiêu 15%, kiểm thử vẫn đánh dấu xfail — bằng chứng: backend/tests/test_replay.py::test_s1_flag_rate_within_target

### Cài đặt

- [x] T011 [US2] [GĐ0] [Vai C] [~2h] Thêm luật mâu thuẫn khóa hộ theo research.md R2 và data-model.md mục 4: hai khóa thôn trùng tiền tố theo từ là một khóa chung (cộng điểm, nêu trong lý do), thôn khác tên và thôn số khác số là chặn cứng, khác người được nêu là mâu thuẫn mềm trả về ứng viên cờ loại KHAC_NGUOI với lý do nêu hai người — backend/src/cuunan/fusion/dedup.py — DoD: T004, T009 xanh; T010 xanh phần precision; test_dedup.py và test_center_flow.py cũ xanh; S1 không giảm precision — bằng chứng: backend/src/cuunan/fusion/dedup.py luật mâu thuẫn khóa hộ; T004, T009 và T010 (backend/tests/test_replay.py::test_s1_dedup_precision_guard) xanh trên `1914888`; precision gộp S1 0,958 không đổi; commit 0768066 (ec278ca, 5928b19, e41fc25 sửa sau rà soát); PR #27, đã gộp `ece166c`

**Điểm kiểm**: AC-F09-08, AC-F09-09, AC-F09-10 xanh; lỗi gộp nhầm đã tái hiện không còn.

## Phase 5: User Story 3 — Cùng một số liên lạc chưa chắc là cùng một hộ [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: cùng số chỉ tự gộp khi cùng hộ hoặc vị trí gần (issue #13 mục 6.2).

**Kiểm thử độc lập**: chấm tin của cùng một số với một, rồi hai sự vụ đang mở.

### Kiểm thử (viết trước)

- [x] T012 [US3] [GĐ0] [Vai C] [~1h] Viết test_same_contact_different_household_flagged, test_same_contact_no_shared_key_flagged (cùng số, cùng xã, tin trước chỉ nêu bà H., tin sau chỉ nêu thôn Phước Mỹ, không chung khóa nào), test_same_contact_update_merges_single_open, test_same_contact_two_open_incidents_flags_all; thay test_same_contact_always_merges bằng kiểm thử mới vì hành vi cũ trái issue #13 mục 6.2 — backend/tests/test_dedup.py — DoD: bốn kiểm thử mới đỏ với mã hiện tại; không còn kiểm thử khẳng định cùng số khác xã vẫn gộp — bằng chứng: backend/tests/test_dedup.py::test_same_contact_different_household_flagged, ::test_same_contact_no_shared_key_flagged, ::test_same_contact_update_merges_single_open, ::test_same_contact_two_open_incidents_flags_all, thay test_same_contact_always_merges; kiểm thử vào cùng commit 5872f42 với mã; chạy lại trên mã của commit cha (5872f42^): tệp không nạp được vì thiếu `FlagKind`, `MatchKind` (đỏ do lỗi nạp, không phải do khẳng định); không còn kiểm thử khẳng định cùng số khác xã vẫn gộp; xanh trên `1914888`; PR #27, đã gộp `ece166c`

### Cài đặt

- [x] T013 [US3] [GĐ0] [Vai C] [~1.5h] Đổi luật cùng số liên lạc theo research.md R3 và thứ tự xét ở data-model.md mục 2: bỏ điểm 1,0 vô điều kiện, chỉ gộp khi có bằng chứng dương (khóa hộ chung không mâu thuẫn, hoặc hai tọa độ chính xác trong bán kính) hoặc là tin cập nhật khi số đó có đúng một sự vụ còn mở; còn lại trả ứng viên cờ loại CUNG_SO_KHAC_HO, kể cả cặp khác xã — backend/src/cuunan/fusion/dedup.py — DoD: T012 xanh; test_full_rescue_flow vẫn xanh; T010 vẫn xanh — bằng chứng: backend/src/cuunan/fusion/dedup.py luật cùng số theo R3; T012, test_full_rescue_flow, test_s1_dedup_precision_guard xanh trên `1914888`; commit 5872f42; PR #27, đã gộp `ece166c`

**Điểm kiểm**: AC-F09-11, AC-F09-12, AC-F09-13 xanh.

## Phase 6: User Story 4 — Cặp ở vùng biên: không tự gộp, gắn cờ cho cán bộ trực [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: có vùng biên giữa ngưỡng cờ và ngưỡng gộp; mọi ứng viên cờ thành cờ "có thể trùng" hai chiều có
bản ghi nhật ký, hiện trên bàn trực, không đổi mức hay trạng thái.

**Kiểm thử độc lập**: chế độ OFFLINE, đưa một cặp vùng biên vào lõi, đọc hai sự vụ, cờ, nhật ký; mở bàn trực.

### Kiểm thử (viết trước)

- [x] T014 [P] [US4] [GĐ0] [Vai E] [~1h] Viết test_offline_border_pair_flagged_not_merged (CUUNAN_MODE OFFLINE, cặp có điểm giữa 0,35 và 0,55) và test_flag_visible_and_changes_nothing (mức, trạng thái, đội của hai sự vụ không đổi; đúng một bản ghi DEDUP_FLAG; cờ có mã phiếu của sự vụ kia trong chi tiết sự vụ) — backend/tests/test_center_flow.py — DoD: hai kiểm thử đỏ trước T016, T017 Cập nhật 16/12 (Minh): hai kiểm thử này hết xfail ở PR #125 (e9a9760), mời Vai E rà. — bằng chứng: đỏ trước ở 19760ac (`xfail(strict=True)`), hết xfail ở #125 (e9a9760); còn thử làm hỏng thêm; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: cặp vùng biên không được gắn cờ (ở fusion/dedup.py) thì `tests/test_center_flow.py::test_offline_border_pair_flagged_not_merged` đỏ; cờ có thể trùng chỉ ghi ở một phía (ở service/center.py) thì `tests/test_center_flow.py::test_flag_visible_and_changes_nothing` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T015 [P] [US4] [GĐ0] [Vai D] [~0.5h] Viết kịch bản Playwright: hàng đợi có nhãn "có thể trùng" kèm mã phiếu; chi tiết sự vụ liệt kê cờ với điểm và lý do — web/e2e/dedup.spec.ts — DoD: kịch bản chạy bằng `pnpm test:e2e` với dữ liệu phát lại S1 và đỏ trước T018 — bằng chứng: `web/e2e/dedup.spec.ts` ca "AC-F09-14: hang doi va phieu neu co the trung, ma phieu kia bam duoc" (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T016 [US4] [GĐ0] [Vai C] [~1h] Thêm ngưỡng cờ dedup_flag_threshold 0,35 và MatchDecision (GOP, CO, MOI) theo data-model.md mục 2; thêm biến CUUNAN_DEDUP_FLAG_THRESHOLD vào env.example — backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/config.py, backend/env.example — DoD: kiểm thử bộ gộp cho ba loại quyết định xanh; T009, T012 vẫn xanh — bằng chứng: `dedup_flag_threshold` 0,35 và `MatchKind` GOP, CO, MOI ở backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/config.py; `CUUNAN_DEDUP_FLAG_THRESHOLD=0.35` ở backend/env.example; test_borderline_score_is_flagged_not_merged (CO), test_low_score_is_new_without_flag (MOI), test_flag_threshold_must_be_below_merge_threshold và các ca GOP xanh; T009, T012 xanh trên `1914888`; commit 0768066 (906325d kiểm ngưỡng trong Settings); PR #27, đã gộp `ece166c`
- [x] T017 [US4] [GĐ0] [Vai B] [~1h] Trong step_fuse: quyết định CO thì tạo sự vụ mới, gắn DuplicateCandidate hai chiều, ghi đúng một bản ghi DEDUP_FLAG mỗi cặp; incident_view và hàng đợi trả possible_duplicates kèm mã phiếu — backend/src/cuunan/service/center.py, backend/src/cuunan/service/views.py — DoD: T014 xanh; T010 xanh cả phần đếm cờ; `uv run pytest -q` xanh Cập nhật 16/12 (Minh): làm ở PR #125 (7d09c28 đỏ, e9a9760). Tỉ lệ cờ S1 đo được 12/59 sự vụ (20%), trên mục tiêu 15% của AC-F09-10; test_s1_flag_rate_within_target giữ xfail kèm số đo. Cập nhật 24/12: tỉ lệ đã lên 42% từ 17/12, T053 đưa về 25% (15/59), vẫn trên mục tiêu. — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `backend/tests/test_center_flow.py::test_flag_visible_and_changes_nothing`, `backend/tests/test_center_flow.py::test_offline_border_pair_flagged_not_merged` xanh; phần đếm cờ của T010 đã bật nhưng tỉ lệ cờ vẫn trên mục tiêu, theo dõi ở AC-F09-10
- [x] T018 [US4] [GĐ0] [Vai D] [~1h] Hiện nhãn "có thể trùng" ở hàng đợi và mục cờ ở chi tiết sự vụ (mã phiếu sự vụ kia bấm được, điểm, lý do); thêm nhãn nhật ký DEDUP_FLAG; sinh lại kiểu bằng `pnpm gen:api` — web/src/components/console/incident-detail.tsx, web/src/components/console/queue.tsx, web/src/lib/vocab.ts — DoD: T015 xanh; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/dedup.spec.ts` ca "AC-F09-14: hang doi va phieu neu co the trung, ma phieu kia bam duoc" (máy chủ thật, 02/01/2027)

**Điểm kiểm**: AC-F09-04, AC-F09-14 xanh; cờ thấy được trên bàn trực ở chế độ OFFLINE.

## Phase 7: User Story 5 — Tách một tin khỏi cụm [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: cán bộ trực và người chỉ huy tách được một tin khỏi sự vụ, có lý do, có một bản ghi SPLIT, không hạ P1.

**Kiểm thử độc lập**: gộp hai tin, gọi lệnh tách bằng danh tính cán bộ trực, đọc hai sự vụ, hộp thư đi, nhật ký; thử
lại bằng danh tính đội trưởng.

### Kiểm thử (viết trước)

- [x] T019 [P] [US5] [GĐ0] [Vai B] [~1h] Viết test_split_moves_report_keeps_merge_history, test_split_keeps_p1_on_origin_and_sends_new_ticket, test_split_prevents_remerge_and_reflag, test_split_rejects_invalid_requests (thiếu lý do, sự vụ một tin, tách lặp, tin không thuộc sự vụ) — backend/tests/test_split.py — DoD: tệp mới chạy và đỏ trước T022, T023; mỗi kiểm thử kiểm đúng một bản ghi SPLIT và ledger.verify() Cập nhật 16/12 (Minh): bốn kiểm thử ở PR #125, đỏ ở db8f188. — bằng chứng: đỏ trước ở db8f188 (chưa có `split_report`), còn thử làm hỏng thêm; bốn kiểm thử nằm ở `backend/tests/test_center_flow.py`, không ở tệp test_split.py tác vụ nêu; ca "không gắn cờ lại" thêm ở #160 vì ca cũ không bắt được khi bỏ lệnh cấm; xanh trên nhánh chung (f31542d); thử làm hỏng ngày 17/12, không commit: sự vụ tách ra không ghi sự vụ gốc (ở service/center.py) thì `tests/test_center_flow.py::test_split_moves_report_keeps_merge_history` đỏ; người báo tin bị tách không nhận mã phiếu mới (ở service/center.py) thì `tests/test_center_flow.py::test_split_keeps_p1_on_origin_and_sends_new_ticket` đỏ; cho tách sự vụ chỉ có một tin (ở service/center.py) thì `tests/test_center_flow.py::test_split_rejects_invalid_requests` đỏ; tách xong không cấm gắn cờ lại cặp sự vụ (ở service/center.py) thì `tests/test_center_flow.py::test_split_border_pair_is_not_flagged_again` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T020 [P] [US5] [GĐ0] [Vai B] [~0.5h] Viết test_split_requires_desk_or_commander_role: 401 không danh tính, 403 doi_truong và quan_tri, 200 truc_xa và chi_huy — backend/tests/test_api.py — DoD: kiểm thử đỏ trước T024 — bằng chứng: ở PR #125, đỏ ở db8f188. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T021 [P] [US5] [GĐ0] [Vai D] [~0.5h] Thêm vào kịch bản Playwright bước bấm "Tách khỏi sự vụ", nhập lý do, thấy mã phiếu mới — web/e2e/dedup.spec.ts — DoD: kịch bản đỏ trước T025 — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: bước tách nằm trong `web/e2e/final-rehearsal.spec.ts` ("gop tay roi tach ra") thay cho tệp riêng `dedup.spec.ts`; làm hỏng nút xác nhận tách thì ca đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit)

### Cài đặt

- [x] T022 [US5] [GĐ0] [Vai C] [~1h] Giữ hồ sơ so khớp theo từng tin, dựng lại hồ sơ sự vụ sau khi bớt một tin, ghi cặp không gắn cờ lại theo data-model.md mục 5 — backend/src/cuunan/fusion/dedup.py — DoD: test_split_prevents_remerge_and_reflag xanh sau T023; test_dedup.py xanh — bằng chứng: backend/tests/test_center_flow.py::test_split_prevents_remerge_and_reflag (db8f188); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T023 [US5] [GĐ0] [Vai B] [~2.5h] Thêm CommandCenter.split_report theo research.md R5: kiểm vai trò truc_xa, chi_huy; dời tin sang sự vụ mới qua _walk; mã phiếu mới; tính lại sự vụ gốc không hạ P1, giữ vị trí khi đang điều động; xếp mức sự vụ mới; gửi TIEP_NHAN qua _send; một bản ghi SPLIT; phát sự kiện cho hai sự vụ — backend/src/cuunan/service/center.py — DoD: T019 xanh; `uv run pytest -q` xanh; pyright 0 lỗi — bằng chứng: làm ở PR #125 (7582283); dựng lại hồ sơ so khớp và cặp không gắn cờ lại ở mức tối thiểu, phần hồ sơ theo từng tin của T022 vẫn để Vai C. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T024 [US5] [GĐ0] [Vai B] [~0.5h] Thêm SplitIn và POST /api/incidents/{incident_id}/split theo contracts/dedup-api.md — backend/src/cuunan/api/main.py, backend/src/cuunan/api/schemas.py — DoD: T020 xanh; bước 4 của quickstart.md cho đúng 200, 409, 403, 401 — bằng chứng: làm ở PR #125 (7582283). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T025 [US5] [GĐ0] [Vai D] [~1h] Thêm nút "Tách khỏi sự vụ" ở từng tin trong mục "Tin đã gộp" (ẩn khi sự vụ chỉ có một tin), hộp nhập lý do, loại "split" cho useIncidentAction, nhãn nhật ký SPLIT — web/src/components/console/incident-detail.tsx, web/src/lib/api/queries.ts — DoD: T021 xanh; `pnpm lint && pnpm typecheck` sạch — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/src/components/console/split-form.tsx`, mở từ menu "Thao tác khác" thay vì nút ở từng tin; `web/e2e/final-rehearsal.spec.ts`

**Điểm kiểm**: AC-F09-03, AC-F09-15, AC-F09-16, AC-F09-17 xanh; khối GĐ0 xong.

## Phase 8: User Story 6 — Gộp tay hai sự vụ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: cán bộ trực gộp tay hai sự vụ có cờ, giữ mức cao nhất, mã phiếu cũ tra cứu được, tách lại được.

**Kiểm thử độc lập**: tạo hai sự vụ có cờ, gộp tay, đọc hai sự vụ, tra cứu mã phiếu cũ, nhật ký; tách lại.

### Kiểm thử (viết trước)

- [x] T026 [US6] [GĐ1] [Vai B] [~1h] Viết test_manual_merge_keeps_highest_priority_and_is_reversible và test_manual_merge_rejects_dispatching_or_wrong_role — backend/tests/test_merge_manual.py — DoD: tệp mới đỏ trước T029; kiểm đúng một bản ghi MANUAL_MERGE, chuyển REVIEW → REJECTED do người, tra cứu mã phiếu cũ — bằng chứng: tests/test_merge_manual.py ở PR #125, đỏ ở 83c5634. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T027 [P] [US6] [GĐ1] [Vai D] [~0.5h] Thêm vào kịch bản Playwright bước gộp tay từ nhãn "có thể trùng" — web/e2e/dedup.spec.ts — DoD: kịch bản đỏ trước T031 — bằng chứng: `web/e2e/dedup.spec.ts` ca "AC-F09-18: gop tay tu co, khong co ly do thi khong gop" (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T028 [US6] [GĐ1] [Vai A] [~0.5h] Chốt với chủ F01 và chủ F13 cách đóng sự vụ bị gộp tay (research.md R6 của F09 đi qua REVIEW rồi REJECTED; kịch bản 27 của F13 ở User Story 8 dùng trường đã gộp vào mà không chuyển trạng thái) và spec nào cài lệnh tách, gộp tay — specs/009-dedup-clustering/research.md — DoD: R6 ghi "đã xác nhận" kèm ngày và một phương án duy nhất; spec còn lại trỏ sang thay vì cài lại; data-model.md cập nhật nếu đổi — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: specs/009-dedup-clustering/research.md R6 "Đã xác nhận ngày 19/12/2026"; F13 trỏ sang F09 (specs/013-human-review-override/spec.md mục chốt tích hợp 10/12)
- [x] T029 [US6] [GĐ1] [Vai B] [~2.5h] Thêm CommandCenter.merge_incidents: kiểm vai trò, dời tin, nâng mức sự vụ giữ lại bằng mức cao nhất, đóng sự vụ bị gộp qua transition do người, chuyển mã phiếu cũ, một bản ghi MANUAL_MERGE — backend/src/cuunan/service/center.py — DoD: T026 xanh; `uv run pytest -q` xanh Cập nhật 16/12 (Minh): làm ở PR #125 (026684c) theo R6 (REVIEW rồi REJECTED); chờ T028 chốt. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: `backend/tests/test_merge_manual.py::test_manual_merge_keeps_highest_priority_and_is_reversible`, `backend/tests/test_merge_manual.py::test_manual_merge_rejects_dispatching_or_wrong_role`
- [x] T030 [US6] [GĐ1] [Vai B] [~0.5h] Thêm MergeIncidentsIn, POST /api/incidents/{incident_id}/merge và tra cứu mã phiếu cũ ở cổng người dân — backend/src/cuunan/api/main.py — DoD: kiểm thử API cho 200, 403, 409 xanh — bằng chứng: làm ở PR #125 (026684c); test_merge_api_codes cho 200, 401, 403, 409; mã phiếu cũ trả merged_into. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T031 [US6] [GĐ1] [Vai D] [~1h] Thêm nút "Gộp vào sự vụ này" ở mục cờ, hộp nhập lý do, loại "merge" cho useIncidentAction — web/src/components/console/incident-detail.tsx — DoD: T027 xanh; lint và typecheck sạch — bằng chứng: `web/e2e/dedup.spec.ts` ca "AC-F09-18: gop tay tu co, khong co ly do thi khong gop" (máy chủ thật, 02/01/2027)

## Phase 9: User Story 7 — Đo chất lượng gộp trên kịch bản giữ riêng [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: có số đo thật cho precision, recall gộp trên kịch bản không dùng để chỉnh luật.

**Kiểm thử độc lập**: chạy đánh giá trên S2; chạy bộ cặp có dấu và không dấu.

### Kiểm thử (viết trước)

- [x] T032 [US7] [GĐ1] [Vai C] [~0.5h] Gửi định dạng nhãn cụm (khóa hộ, mã cụm) và hướng dẫn gán nhãn cụm cho người gán S2 của F04 (F04 T031, T032); F09 không gán nhãn S2 riêng — data/scenarios/S2-thai-nguyen-2025-10/datasheet.md — DoD: datasheet S2 có mục hướng dẫn nhãn cụm; hệ số đồng thuận của F04 T032 có phần cụm trùng; datasheet ghi "không dùng để chỉnh luật" — Cập nhật 31/12 (Claude, Minh chưa rà): tập S2 là `S2-yagi-bac-bo-2024-09`, đã đóng băng nên không sửa datasheet; hướng dẫn trùng hay không ở `eval/HUONG-DAN-GAN-NHAN.md`, hệ số đồng thuận phần trùng do `eval/label_sheet.py` tính, luật cấm chỉnh theo S2 ở `eval/PROTOCOL.md` mục 2. Con số đồng thuận thật thuộc F04 T032 — bằng chứng: eval/HUONG-DAN-GAN-NHAN.md, eval/label_sheet.py, eval/PROTOCOL.md
- [x] T034 [P] [US7] [GĐ1] [Vai E] [~1h] Viết test_dedup_baselines_reported: báo cáo có chỉ số gộp theo cặp, tỉ lệ giảm hàng đợi, số cờ và hai cách làm cơ sở "không gộp", "chỉ gộp khi trùng số" — backend/tests/test_replay.py — DoD: kiểm thử đỏ trước T036 — bằng chứng: đỏ trước ở 984bc5b0, #184; backend/tests/test_replay.py::test_dedup_baselines_reported
- [x] T035 [P] [US7] [GĐ1] [Vai C] [~1h] Viết test_diacritics_invariance với 20 cặp tổng hợp, mỗi tin có bản có dấu và bản không dấu kèm teencode (AC-F09-20) — backend/tests/test_dedup.py — DoD: kiểm thử chạy; danh sách cặp lệch được ghi lại để T037 sửa — bằng chứng: đỏ trước ở b6e87cab, #181; backend/tests/test_dedup.py::test_diacritics_invariance

### Cài đặt

- [x] T036 [US7] [GĐ1] [Vai E] [~2h] Thêm hai cách làm cơ sở, tỉ lệ giảm hàng đợi và số cờ vào đánh giá; in nhãn đã đo kèm commit — backend/src/cuunan/replay/evaluate.py — DoD: T034 xanh; `uv run cuunan-replay --json` có khóa mới — bằng chứng: fd911ed8, #184; khóa `dedup_baselines`, `dedup_flag_count`, `queue_reduction_ratio` có trong `cuunan-replay --json`
- [x] T037 [US7] [GĐ1] [Vai C] [~2h] Sửa các lệch do dấu và teencode mà T035 tìm thấy (khóa hộ với tin dấu một phần, từ teencode) — backend/src/cuunan/fusion/dedup.py — DoD: T035 xanh; T009, T010 vẫn xanh — bằng chứng: 966dd65b, #181; T035 xanh
- [x] T038 [US7] [GĐ1] [Vai C] [~1h] Chạy đánh giá trên S2, ghi số đo vào research.md và SC-001, SC-002 của spec với nhãn đã đo kèm nguồn; giữ nhãn mục tiêu nếu chưa đạt — specs/009-dedup-clustering/research.md — DoD: số đo có nguồn và commit; không số nào thiếu nhãn — bằng chứng: specs/009-dedup-clustering/research.md R9 (S2 và S4, commit a3017d8c), eval/results/2027-01-02-do-mot-lan/README.md; SC-001, SC-002 không đạt nên giữ nhãn mục tiêu

## Phase 10: User Story 8 — So khớp theo nghĩa và phân xử cặp vùng biên [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: nâng recall mà không giảm precision; mô hình ngôn ngữ chỉ phân xử cặp biên có trích dẫn.

**Kiểm thử độc lập**: chạy bộ gộp với bộ nhúng giả lập và bộ phân xử giả lập.

### Kiểm thử (viết trước)

- [x] T039 [P] [US8] [GĐ1] [Vai C] [~1h] Viết test_semantic_pair_reaches_border với bộ nhúng giả lập cho "nước ngập tới nóc rồi" và "ngập hết mái, cả nhà leo lên nóc"; kiểm đường lui khi tắt bộ nhúng — backend/tests/test_dedup.py — DoD: kiểm thử đỏ trước T043 — bằng chứng: đỏ trước ở 38593062; backend/tests/test_dedup.py::test_semantic_pair_reaches_border, test_semantic_falls_back_to_characters_when_the_model_is_down
- [x] T040 [P] [US8] [GĐ1] [Vai C] [~1h] Viết test_valid_verdict_merges_with_model_actor, test_invalid_verdict_keeps_flag (sai cấu trúc, trích dẫn bịa, KHONG_CHAC, quá hạn), test_offline_never_calls_model, test_hard_veto_never_sent — backend/tests/test_adjudicate.py — DoD: tệp mới đỏ trước T044 — bằng chứng: đỏ trước ở 38593062; backend/tests/test_adjudicate.py
- [x] T041 [P] [US8] [GĐ1] [Vai C] [~1h] Viết ít nhất 6 ca promptfoo cho phân xử cặp biên (cùng hộ viết khác chữ, hai hộ cạnh nhau, trích dẫn bịa, tin không dấu) — eval/cases/gop-trung.yaml — DoD: lệnh promptfoo ở quickstart.md bước 7 chạy được bộ ca; ca dùng dữ liệu tổng hợp — bằng chứng: 8 cặp ở eval/cases/gop-trung.yaml, cấu hình riêng eval/dedup-pairs.yaml; lượt `gia-lap` 8/8 bằng promptfoo 0.126.0 ngày 23/12 (bản 0.128 cần Node từ 24.15); chạy trong pytest bằng test_pair_eval_cases_pass_the_gate_without_a_model
- [x] T042 [P] [US8] [GĐ1] [Vai E] [~1h] Viết test_blocking_2000_open_under_50ms: 2.000 sự vụ mở ở nhiều xã, một tin mới, đo thời gian và số sự vụ được so — backend/tests/test_dedup.py — DoD: kiểm thử đỏ trước T045; ngưỡng ghi là mục tiêu — bằng chứng: đỏ trước ở 38593062; 50 ms là [Mục tiêu]. Vai C viết thay; Luân (Vai E) đã rà 30/12 (`test_blocking_2000_open_under_50ms` xanh)

### Cài đặt

- [x] T043 [US8] [GĐ1] [Vai C] [~3h] Viết bộ so khớp theo nghĩa: vector nhúng cục bộ có bộ đệm theo mã băm văn bản đã che, độ giống chuỗi ký tự làm đường lui, công tắc tắt — backend/src/cuunan/fusion/semantic.py — DoD: T039 xanh; chạy OFFLINE; không thêm gói Python — bằng chứng: f0d639d4; tắt mặc định, mức nền chưa hiệu chuẩn (research R7). Chưa chạy với bge-m3 thật, mới có bộ nhúng giả lập
- [x] T044 [US8] [GĐ1] [Vai C] [~3h] Viết bộ phân xử: PairVerdict, kiểm trích dẫn, cổng theo chế độ, che dữ liệu cá nhân và POL-003 trước khi gọi mô hình đám mây, thời hạn, bản ghi MERGE với tác nhân MODEL — backend/src/cuunan/fusion/adjudicate.py — DoD: T040, T041 xanh; có công tắc cấu hình chuyển sang chỉ gợi ý (câu hỏi Q2 ở research.md); lời gọi mô hình không chạy khi đang giữ khóa kho (cùng cách F03, F07 tách lời gọi mô hình khỏi khóa), có kiểm thử với bộ phân xử giả lập chậm; mô hình đám mây chỉ bật khi bộ che dữ liệu cá nhân của F06 đã che được tên người và số máy bàn — bằng chứng: b7a32fec; công tắc `CUUNAN_DEDUP_ADJUDICATION` = tat | goi_y | gop, mặc định `tat` cho tới khi có số đo S2 và Vai A trả lời Q2 — Cập nhật 23/12 lần hai (Claude, Minh chưa rà): Vai A trả lời Q2 là chỉ gợi ý; chế độ `gop` và bản ghi MERGE tác nhân MODEL bị bỏ, công tắc còn `tat` | `goi_y` — bằng chứng: backend/tests/test_adjudicate.py::test_a_valid_same_household_verdict_only_suggests, ::test_the_merge_setting_no_longer_exists đỏ trước ở 92534c6
- [x] T045 [US8] [GĐ1] [Vai C] [~2h] Chia khối ứng viên theo xã, ô lưới quanh tọa độ và số liên lạc — backend/src/cuunan/fusion/dedup.py — DoD: T042 xanh; T010 vẫn xanh — bằng chứng: f0d639d4; T042 và test_s1_dedup_precision_guard xanh

## Phase 11: Hoàn thiện và việc xuyên suốt (Polish)

- [x] T046 [GĐ0] [Vai A] [~0.5h] Ghi lần dùng trợ lý AI cho spec, plan, tasks và mã của F09 ở GĐ0; xác nhận không thêm phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F09 ghi phạm vi trợ lý AI tham gia và người rà — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F09 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T047 [GĐ0] [Vai E] [~0.5h] Chạy quickstart.md bước 1 tới 5 ở chế độ OFFLINE trên laptop demo trước khi đóng băng mã — specs/009-dedup-clustering/quickstart.md — DoD: mọi lệnh cho kết quả đúng kỳ vọng ghi trong quickstart.md; lệch thì mở việc sửa
- [x] T048 [GĐ1] [Vai C] [~2h] Bản ghi MERGE và DEDUP_FLAG chỉ giữ loại khóa và mã băm của giá trị khóa; lý do đọc được chuyển sang chi tiết sự vụ theo từng tin; web đọc lý do từ chi tiết sự vụ (FR-023, CC-08) — backend/src/cuunan/service/center.py, web/src/lib/vocab.ts — DoD: kiểm thử khẳng định payload nhật ký không chứa tên thôn, chữ cái tên, tuổi; bàn trực vẫn hiện lý do — Cập nhật 24/12 (Claude, Minh chưa rà): không ghi mã băm, vì tên thôn trong một xã chỉ vài chục, thử hết là đoán ra; dòng thời gian hiện câu đầy đủ lấy từ chi tiết sự vụ — bằng chứng: `backend/tests/test_dedup.py::test_merge_entry_has_no_household_key_values`, `backend/tests/test_dedup.py::test_flag_entry_has_no_household_key_values`, `web/test/ledger-vocab.test.mjs`
- [x] T049 [GĐ1] [Vai B] [~1h] Tạo sự vụ mới ở trạng thái RECEIVED ngay khi khởi tạo thay vì gán thẳng sau đó (CC-03) — backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/service/center.py — DoD: không còn dòng gán thẳng state trong step_fuse; test_ledger_has_one_entry_per_transition xanh — bằng chứng: đã đúng trên mã hiện tại (new_incident sinh ở RECEIVED, step_fuse không gán thẳng state; test_ledger_has_one_entry_per_transition xanh). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T050 [GĐ1] [Vai B] [~2h] Lưu bền cờ, split_from và hồ sơ so khớp theo từng tin; dựng lại hồ sơ khi khởi động lại — backend/src/cuunan/store/ — DoD: kiểm thử khởi động lại giữ nguyên cờ và quyết định gộp Cập nhật 16/12 (Minh): chưa làm; kho sự vụ chưa có lớp lưu bền (chỉ nhật ký có ledger_pg), cần quyết định kiến trúc trước. — Cập nhật 24/12 (Claude, Minh chưa rà): kho SQLite của F03 đã giữ cờ và split_from, hồ sơ so khớp dựng lại từ tin khi mở lại (chỉ khi bật kho SQLite); mã có sẵn, thử làm hỏng 5 chỗ đều bị bắt sau khi thêm ô địa chỉ vào kiểm thử — bằng chứng: backend/tests/test_dedup_restart.py
- [x] T052 [US2] [GĐ1] [Vai C] [~3h] Chỉ so lời của người gửi khi gộp: bỏ nhãn máy ghi và câu bấm sẵn, đọc thêm ô địa chỉ, chưa rõ xã thì trùng tên thôn chỉ gắn cờ (AC-F09-24) — backend/src/cuunan/nlp/own_words.py, backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/service/center.py — DoD: backend/tests/test_own_words.py xanh; số đo S1 không kém đi — Cập nhật 24/12 (Claude, Minh chưa rà): 20 ca đỏ trước khi sửa — bằng chứng: backend/tests/test_own_words.py
- [x] T053 [US2] [GĐ1] [Vai C] [~2h] Không gộp hàng xóm và không gắn cờ chỉ vì điều nhà nào cũng có (cùng thôn, gần chợ, có người già); chốt tỉ lệ cờ S1 để không lặng lẽ tăng (AC-F09-25, AC-F09-10) — backend/src/cuunan/fusion/dedup.py — DoD: precision và recall gộp trên S1, S3 không giảm; không thêm tin trùng nào bị bỏ lỡ — bằng chứng: backend/tests/test_dedup.py::test_neighbours_with_different_stories_stay_two_incidents, backend/tests/test_replay.py::test_s1_flags_do_not_creep_up; đỏ ở 5a3907ac, xanh ở 7d8223bf
- [x] T054 [US2] [GĐ1] [Vai C] [~3h] Khóa số nhà và tên gọi trùng từ thường: khác số nhà hay khác người được nêu thì gắn cờ, kể cả khi một số điện thoại báo hai nhà (AC-F09-26) — backend/src/cuunan/fusion/house_number.py, backend/src/cuunan/fusion/named_people.py, backend/src/cuunan/fusion/dedup.py — DoD: S1, S3 không kém đi — Cập nhật 24/12 (Claude, Minh chưa rà): đo 27 xuống 0 trên 33 cặp cùng số nêu rõ hai nhà — bằng chứng: backend/tests/test_household_pairs.py, backend/tests/test_house_number.py, backend/tests/test_named_people.py
- [x] T057 [US2] [GĐ1] [Vai C] [~3h] Hai số khác nhau chỉ tự gộp khi có điều riêng của hộ, câu chữ giống nhau không tính (AC-F09-02, AC-F09-26), nối tiếp T053; tên thôn có chữ "Thành" ở cuối không bị cắt — backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/nlp/hamlet.py — DoD: bảng trước và sau ở research.md R2d — Cập nhật 24/12 (Claude, Minh chưa rà): 19 lần cố ý làm hỏng luật của T054 và T057 đều có kiểm thử đỏ — bằng chứng: backend/tests/test_household_pairs.py
- [ ] T055 [US2] [GĐ1] [Vai C] [~2h] Người thứ hai rà nhãn ba tệp cặp tin và viết thêm cặp mà không đọc luật, rồi chạy một lần — eval/cases/cap-ho.yaml, eval/cases/cap-ho-kiem.yaml, eval/cases/cap-ho-kiem-2.yaml — DoD: ghi người rà và số bất đồng vào datasheet; số đo vào research.md R2d
- [x] T056 [US2] [GĐ1] [Vai D] [~0.5h] Thêm nhãn tiếng Việt cho bốn mã lý do `cung_so_nha`, `cung_hem`, `khac_so_nha`, `khac_duong` — web/src/lib/vocab.ts — DoD: chi tiết bản ghi gộp và cờ không còn hiện mã thô — Cập nhật 25/12 (Claude, Minh chưa rà): bốn nhãn đã thêm; kiểm thử so từng mã của `fusion/reasons.py` với bảng nhãn, bỏ một nhãn thì đỏ — bằng chứng: `web/src/lib/vocab.ts`, `web/test/ledger-vocab.test.mjs`
- [x] T051 [GĐ1] [Vai A] [~0.5h] Khai báo mô hình nhúng và mô hình phân xử, giấy phép, nơi chạy, dữ liệu gửi đi — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: mục "Phụ thuộc và giấy phép" có bge-m3 (MIT) và mô hình phân xử kèm phiên bản — Cập nhật 31/12 (Claude, Minh chưa rà): cả hai mô hình đang tắt, `bge-m3` chưa tải nên chỉ có tên và cỡ, chưa có digest — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 4.1

## Phụ thuộc và thứ tự thực hiện

- Phase 2 (T002, T003) chặn T017 và T023; không chặn US2, US3 vì luật mâu thuẫn chỉ đổi bộ gộp.
- US2 (T011) và US3 (T013) đứng trước US4 (T016) vì cùng sửa `backend/src/cuunan/fusion/dedup.py`; làm nối tiếp
  để tránh xung đột.
- US5 cần T003 (trường `split_from`) và T022 (dựng lại hồ sơ) trước T023.
- T007 phụ thuộc bản sửa xếp lại mức của F11; không chặn các việc khác.
- GĐ1: T028 trước T029; T032 và việc gán nhãn S2 của F04 (T031, T032) trước T038; T043 trước T044 (phân xử dùng điểm theo nghĩa để chọn cặp biên).

## Cơ hội làm song song

- T009 (Vai C) và T010 (Vai E) cùng lúc; T002, T003 (Vai B) chạy song song với US2.
- T014 (Vai E), T015 (Vai D) cùng lúc với T013 (Vai C).
- T019, T020 (Vai B) và T021 (Vai D) viết cùng lúc với T016, T017.

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

**Tối 10/12: lỗi gộp nhầm và hợp đồng**

- T001 · Vai E · ~0.5h · đo lại mức nền gộp trên S1
- T010 · Vai E · ~1h · chặn hồi quy chỉ số gộp trên S1
- T002 · Vai B · ~0.5h · kiểm thử hợp đồng cờ
- T003 · Vai B · ~1h · hợp đồng cờ và trường mới của sự vụ
- T005 · Vai E · ~1h · kiểm thử ba người thân ba số
- T006 · Vai E · ~0.5h · kiểm thử mở lại sự vụ bị bác bỏ
- T007 · Vai E · ~0.5h · kiểm thử giữ P1 khi gộp

**Sáng 11/12 (tới 12:00): cùng số liên lạc và cờ vùng biên**

- T014 · Vai E · ~1h · kiểm thử cặp vùng biên ở OFFLINE
- T015 · Vai D · ~0.5h · kịch bản Playwright cho nhãn cờ
- T017 · Vai B · ~1h · cờ hai chiều trong luồng tiếp nhận
- T018 · Vai D · ~1h · nhãn "có thể trùng" trên bàn trực
- T019 · Vai B · ~1h · kiểm thử lệnh tách ở lõi
- T020 · Vai B · ~0.5h · kiểm thử phân quyền lệnh tách

**Chiều 11/12 (12:00 tới 16:00): tách cụm và chốt**

- T022 · Vai C · ~1h · hồ sơ so khớp theo từng tin
- T023 · Vai B · ~2.5h · lệnh tách ở lõi điều phối
- T024 · Vai B · ~0.5h · điểm cuối lệnh tách
- T021 · Vai D · ~0.5h · kịch bản Playwright cho nút tách
- T025 · Vai D · ~1h · nút tách trên bàn trực
- T046 · Vai A · ~0.5h · khai báo sử dụng AI
- T047 · Vai E · ~0.5h · chạy quickstart OFFLINE trên laptop demo

### GĐ1 (13/12 → 07/01)

**13/12 tới 20/12: gộp tay và nợ kỹ thuật**

- T028 · Vai A · ~0.5h · chốt cách đóng sự vụ bị gộp với chủ F01
- T026 · Vai B · ~1h · kiểm thử gộp tay
- T027 · Vai D · ~0.5h · kịch bản Playwright gộp tay
- T029 · Vai B · ~2.5h · lệnh gộp tay ở lõi
- T030 · Vai B · ~0.5h · điểm cuối gộp tay và tra cứu mã phiếu cũ
- T031 · Vai D · ~1h · nút gộp tay
- T008 · Vai C · ~1h · bản ghi MERGE có nguồn và trường bị đổi
- T048 · Vai C · ~2h · băm khóa hộ trong nhật ký
- T049 · Vai B · ~1h · tạo sự vụ ở RECEIVED

**20/12 tới 27/12: nhãn và đo**

- T032 · Vai C · ~0.5h · định dạng và hướng dẫn nhãn cụm cho người gán S2 của F04
- T034 · Vai E · ~1h · kiểm thử hai cách làm cơ sở
- T035 · Vai C · ~1h · kiểm thử công bằng có dấu, không dấu
- T036 · Vai E · ~2h · đánh giá có hai cách làm cơ sở
- T037 · Vai C · ~2h · sửa lệch do dấu và teencode

**27/12 tới 03/01: so khớp theo nghĩa và phân xử**

- T038 · Vai C · ~1h · đo trên S2, ghi số đã đo
- T039 · Vai C · ~1h · kiểm thử so khớp theo nghĩa
- T040 · Vai C · ~1h · kiểm thử phân xử
- T041 · Vai C · ~1h · bộ ca promptfoo gộp trùng
- T043 · Vai C · ~3h · bộ so khớp theo nghĩa cục bộ
- T044 · Vai C · ~3h · bộ phân xử cặp biên

**03/01 tới 07/01: hiệu năng, lưu bền, khai báo**

- T042 · Vai E · ~1h · kiểm thử 2.000 sự vụ mở
- T045 · Vai C · ~2h · chia khối ứng viên
- T050 · Vai B · ~2h · lưu bền cờ và hồ sơ so khớp
- T051 · Vai A · ~0.5h · khai báo mô hình nhúng và mô hình phân xử
- T055 · Vai C · ~2h · người thứ hai rà nhãn cặp tin và viết thêm cặp
- T056 · Vai D · ~0.5h · nhãn tiếng Việt cho bốn mã lý do mới

## Thứ tự cắt nếu trễ (GĐ0)

Mốc kiểm lúc 12:00 11/12:

1. Nếu cờ vùng biên (T017, T018) chưa xanh: dời phần web của lệnh tách (T021, T025) sang đầu GĐ1. Lệnh tách vẫn
   dùng được qua điểm cuối và trang tài liệu API trong buổi demo.
2. Nếu tới 14:00 lệnh tách ở lõi (T023) chưa xanh: dời cả US5 (T019, T020, T022, T023, T024) sang đầu GĐ1 và ghi
   AC-F09-03 là "Chưa" trong mục Hiện trạng. Cờ "có thể trùng" vẫn giữ an toàn vì không gộp khi nghi ngờ.
3. Không cắt US2, US3 (lỗi gộp nhầm), T004 và T046.
4. Ba lỗi an toàn phải sửa trước giờ đóng băng (F01 tự hạ P1 và `ESCALATED` cụt, F14 điểm ưu tiên của solver) đứng
   trước mọi việc Vai B của F09: nếu Vai B đang làm các lỗi đó thì T002, T003, T017 chuyển cho Vai C, còn US5 cắt
   theo bước 2.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F09-01 | `backend/tests/test_center_flow.py::test_three_relatives_three_phones_one_incident` | T005 |
| AC-F09-02 | `backend/tests/test_dedup.py::test_two_households_same_hamlet_not_merged`; `backend/tests/test_replay.py::test_dedup_baselines_reported`; `backend/tests/test_household_pairs.py::test_no_development_pair_of_two_households_is_merged_beyond_the_known_three` | T009, T011, T036, T038, T055, T057 |
| AC-F09-03 | `backend/tests/test_center_flow.py::test_split_moves_report_keeps_merge_history`; `web/e2e/dedup.spec.ts` | T019, T023, T024, T025 |
| AC-F09-04 | `backend/tests/test_center_flow.py::test_offline_border_pair_flagged_not_merged` | T014, T016, T017 |
| AC-F09-05 | `backend/tests/test_center_flow.py::test_unaccented_old_district_merge_names_hamlet`; `backend/tests/test_center_flow.py::test_full_rescue_flow`; `backend/tests/test_dedup.py::test_hamlet_prefix_variants_still_match` | T004, T011 |
| AC-F09-06 | `backend/tests/test_center_flow.py::test_merge_into_rejected_reopens_with_one_merge_record` | T006, T008 |
| AC-F09-07 | `backend/tests/test_center_flow.py::test_merge_with_falling_water_keeps_p1` | T007 |
| AC-F09-08 | `backend/tests/test_dedup.py::test_two_named_people_same_hamlet_flagged_not_merged` | T009, T011 |
| AC-F09-09 | `backend/tests/test_dedup.py::test_different_hamlets_same_commune_never_merge`; `backend/tests/test_dedup.py::test_hamlet_prefix_variants_still_match` | T009, T011 |
| AC-F09-10 | `backend/tests/test_replay.py::test_s1_dedup_precision_guard` | T010, T011 |
| AC-F09-11 | `backend/tests/test_dedup.py::test_same_contact_different_household_flagged`; `backend/tests/test_dedup.py::test_same_contact_no_shared_key_flagged` | T012, T013 |
| AC-F09-12 | `backend/tests/test_dedup.py::test_same_contact_update_merges_single_open` | T012, T013 |
| AC-F09-13 | `backend/tests/test_dedup.py::test_same_contact_two_open_incidents_flags_all` | T012, T013 |
| AC-F09-14 | `backend/tests/test_center_flow.py::test_flag_visible_and_changes_nothing`; `web/e2e/dedup.spec.ts` | T014, T015, T017, T018 |
| AC-F09-15 | `backend/tests/test_center_flow.py::test_split_keeps_p1_on_origin_and_sends_new_ticket` | T019, T023 |
| AC-F09-16 | `backend/tests/test_center_flow.py::test_split_prevents_remerge_and_reflag`; `backend/tests/test_center_flow.py::test_split_border_pair_is_not_flagged_again` | T019, T022, T023 |
| AC-F09-17 | `backend/tests/test_api.py::test_split_requires_desk_or_commander_role`; `backend/tests/test_center_flow.py::test_split_rejects_invalid_requests` | T019, T020, T024 |
| AC-F09-18 | `backend/tests/test_merge_manual.py::test_manual_merge_keeps_highest_priority_and_is_reversible`; `web/e2e/dedup.spec.ts` | T026, T027, T029, T030, T031 |
| AC-F09-19 | `backend/tests/test_replay.py::test_dedup_baselines_reported` | T032, T034, T036, T038 |
| AC-F09-20 | `backend/tests/test_dedup.py::test_diacritics_invariance` | T035, T037 |
| AC-F09-21 | `backend/tests/test_dedup.py::test_semantic_pair_reaches_border` | T039, T043 |
| AC-F09-22 | `backend/tests/test_adjudicate.py::test_invalid_verdict_keeps_flag`; `eval/cases/gop-trung.yaml` | T040, T041, T044 |
| AC-F09-24 | `backend/tests/test_own_words.py::test_same_words_from_two_hamlets_stay_two_incidents`; `backend/tests/test_own_words.py::test_unreadable_messages_from_two_senders_stay_apart`; `backend/tests/test_own_words.py::test_one_number_reporting_two_homes_is_flagged_not_merged` | T052 |
| AC-F09-25 | `backend/tests/test_dedup.py::test_neighbours_with_different_stories_stay_two_incidents`; `backend/tests/test_dedup.py::test_what_every_commune_has_never_merges_two_unlocated_homes` | T053 |
| AC-F09-26 | `backend/tests/test_household_pairs.py::test_two_house_numbers_are_flagged_with_the_reason_never_merged`; `backend/tests/test_household_pairs.py::test_two_named_neighbours_are_flagged_without_their_names`; `backend/tests/test_household_pairs.py::test_a_volunteer_reporting_two_house_numbers_gets_two_incidents`; `backend/tests/test_household_pairs.py::test_one_thing_a_neighbour_also_has_is_flagged_not_merged` | T054, T056, T057 |
| AC-F09-23 | `backend/tests/test_dedup.py::test_blocking_2000_open_under_50ms` | T042, T045 |

## Ghi chú (Notes)

- Bản nháp cho chủ spec dùng hoặc sửa; người nhận việc cụ thể do trưởng nhóm ghi.
- Khối GĐ0 còn 26 việc, khoảng 24 giờ công: Vai C 8,5h, Vai B 7h, Vai E 5h, Vai D 3h, Vai A 0,5h. Vai B và Vai D
  còn việc của F01, F02, F03, F12 nên thứ tự cắt ở trên là thật, không hình thức.
- Không làm trùng phần chuẩn hóa vị trí đang làm ở nhánh riêng của F08; F09 chỉ dùng mã xã và tọa độ mà F08 trả về.
- Trùng phạm vi với F13: đã chốt khi tích hợp ngày 10/12. Lệnh tách (T023, T024) và gộp tay (T029, T030) chỉ cài ở
  F09; `specs/013-human-review-override/tasks.md` T044, T046, T047, T048 nay chỉ nối và kiểm theo AC của F13. T028
  vẫn chốt cách đóng sự vụ bị gộp trước khi ai bắt đầu T029. Nhãn cụm S2 do F04 gán (F04 T031, T032), F09 chỉ gửi
  định dạng (T032). Không gộp dòng đếm nguồn độc lập của F10 (`backend/src/cuunan/fusion/dedup.py:217`).
- Commit nhỏ theo từng việc; không squash lịch sử.

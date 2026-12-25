---
description: "Danh sách việc của F31 — Voicebot nhận cuộc gọi tràn"
---

# Tasks: F31 — Voicebot nhận cuộc gọi tràn

**Đầu vào (Input)**: `specs/031-overflow-voicebot/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F31 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi số điện thoại, lời nói, cuộc gọi trong kiểm thử là tổng hợp.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt tổng đài, kịch bản và dữ liệu thử trước khi viết hội thoại.

- [ ] T001 [GĐ2+] [Vai A] [~2h] Chốt tổng đài hoặc nhà cung cấp tổng đài trong nước có giao diện điều khiển cuộc gọi (báo trạng thái máy lẻ, phát, thu đoạn lời, đưa vào đầu hàng, chuyển máy lẻ), đường dây thử, ngưỡng tràn của đường dây thí điểm — specs/031-overflow-voicebot/research.md — DoD: câu hỏi Q1, Q5 có câu trả lời hoặc giữ giả định kèm người chốt và ngày
- [ ] T002 [GĐ2+] [Vai A] [~3h] Soạn kịch bản phiên bản 1 cùng ban chỉ huy: câu giới thiệu bốn ý, câu sàng lọc, năm câu hỏi, câu đọc lại, `TRAN_AN`, `Y_TE`, `NGOAI_KICH_BAN`, `CHUYEN_NGUOI`, `DOC_MA_PHIEU`, câu thay thế bằng phím; câu báo ghi âm chốt cùng chủ F28 — data/voice/kich-ban.toml — DoD: đủ câu bắt buộc theo data-model.md mục 2.4; trạng thái `nhap`; câu hỏi Q4 đóng hoặc có giả định
- [ ] T003 [GĐ2+] [Vai C] [~3h] Bộ 200 cuộc gọi tổng hợp có nhãn: "có", "không", im lặng, tiếng ồn, phím khác, lời mơ hồ, "không" kèm từ nguy hiểm, câu hỏi y tế, câu hỏi ngoài kịch bản, tên thôn ngoài danh mục, sửa trường khi đọc lại, gác máy khi chờ — data/voice/sim_calls.jsonl — DoD: mỗi cuộc có nhãn sàng lọc đúng; hook dự án không cảnh báo số có dáng thật
- [ ] T004 [GĐ2+] [Vai A] [~3h] Ghi âm câu thoại và đoạn ghép (chữ số, tên thôn và xã của địa bàn thí điểm, nhóm dễ tổn thương, mực nước, ký tự mã phiếu) với người đọc có văn bản đồng ý; người nghe duyệt từng đoạn — data/voice/README.md — DoD: mã băm từng đoạn khớp `data/voice/kich-ban.toml`; âm thanh nằm ngoài kho mã; câu hỏi Q3 đóng

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, giao diện bộ nối, bản giả lập, cấu hình và nạp kịch bản dùng cho mọi story.

- [ ] T005 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hợp đồng (đỏ): `CallSession` (nhánh nguy hiểm không có `bot_chao`, nhận một lần), `CallTurn` (tối đa hai lần hỏi), `ConfirmedField` (sửa cần trước và sau), `VoiceScript` (duyệt cần người duyệt, đủ câu bắt buộc, chỗ điền trỏ tới danh sách có thật), `OverflowDecision` — backend/tests/test_voice_models.py — DoD: test_voice_contracts_validate đỏ
- [ ] T006 [P] [GĐ2+] [Vai E] [~2h] Viết bộ kiểm thử hợp đồng tổng đài theo contracts/telephony-adapter.md, tham số `tong_dai_sim` (đỏ) — backend/tests/test_telephony_contract.py — DoD: test_telephony_contract, test_simulator_no_network_and_labelled đỏ
- [ ] T007 [GĐ2+] [Vai B] [~2h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/voice/models.py — DoD: T005 xanh; pyright 0 lỗi
- [ ] T008 [GĐ2+] [Vai B] [~2.5h] Giao diện `TelephonyAdapter`, các sự kiện, và `VoiceRuntime` nhận sự kiện theo phiên (mỗi phiên một hàng sự kiện, không chặn nhau) — backend/src/cuunan/voice/telephony.py — DoD: T006 chạy tới bước gọi bộ nối
- [ ] T009 [GĐ2+] [Vai E] [~3h] Bản giả lập tổng đài: hàng chờ, máy lẻ giả, phát và dừng phát, thu đoạn lời từ kịch bản `data/voice/sim_calls.jsonl`, phím, gác máy, đứt kết nối — backend/src/cuunan/voice/sim.py — DoD: T006 xanh với `tong_dai_sim`
- [ ] T010 [GĐ2+] [Vai B] [~1h] Cấu hình: ngưỡng tràn theo đường dây, số phiên tối đa, thời gian im lặng, thời gian chờ trước lời trấn an, chu kỳ trấn an, ngưỡng độ tin cậy của "không" (`CUUNAN_VOICE_OVERFLOW_THRESHOLD`, `CUUNAN_VOICE_MAX_SESSIONS`, `CUUNAN_VOICE_SILENCE_MS`, `CUUNAN_VOICE_REASSURE_AFTER_S`, `CUUNAN_VOICE_REASSURE_EVERY_S`, `CUUNAN_VOICE_NO_MIN_CONFIDENCE`), chế độ kênh `CUUNAN_CHANNEL_TONG_DAI` (`sim` hoặc `real`, theo cách đặt tên của F30) — backend/src/cuunan/config.py — DoD: `backend/env.example` có biến mới, mỗi giá trị mặc định ghi "[Mục tiêu]" trong chú thích
- [ ] T011 [GĐ2+] [Vai B] [~2h] Nạp kịch bản từ tệp, kiểm mã băm âm thanh, lấy phiên bản hiệu lực theo đường dây ; câu chưa có âm thanh chỉ được chấp nhận khi kênh `tong_dai` ở `sim` (trang gọi thử hiện chữ thay âm thanh), ở `real` thì phiên bản thiếu âm thanh hay lệch mã băm không duyệt được — backend/src/cuunan/voice/script.py — DoD: `data/voice/kich-ban.toml` nạp được; tệp thiếu câu bắt buộc bị từ chối với lý do tiếng Việt; phiên bản thiếu âm thanh bị từ chối duyệt khi kênh ở `real`
- [ ] T012 [GĐ2+] [Vai C] [~2h] Nhận dạng từng lượt: gọi bộ nhận dạng của F20 cho một đoạn lời, cất đoạn vào kho âm thanh của F20, trả đoạn phiên âm có độ tin cậy; bộ nhận dạng giả cho kiểm thử; `CUUNAN_VOICE_ASR` chọn `f20` (mặc định), `gia` hoặc `hong` (luôn báo lỗi, chỉ nhận khi kênh `tong_dai` ở `sim`, để thử tay chế độ chỉ phím bấm) — backend/src/cuunan/voice/asr_turn.py — DoD: một đoạn của kịch bản giả lập ra `CallTurn` có `segments` và `audio_ref` `pii://audio/…`

---

## Phase 3: User Story 1 — Chỉ nhận cuộc gọi tràn [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: người trước; bot chỉ nhận khi không ai rảnh và hàng chờ vượt ngưỡng; không cuộc gọi nào bị ngắt.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T013 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử có cán bộ rảnh (đỏ): cuộc gọi tới máy lẻ, bot không trả lời — backend/tests/test_voice_overflow.py — DoD: test_free_agent_goes_to_human đỏ
- [ ] T014 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử dưới ngưỡng (đỏ): không ai rảnh, hàng chờ 2 với ngưỡng 3; cuộc gọi ở hàng chờ người kèm lời báo chờ, bot không nhận — backend/tests/test_voice_overflow.py — DoD: test_below_threshold_stays_in_human_queue đỏ
- [ ] T015 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hết phiên bot (đỏ): vượt ngưỡng, bot đủ 8 phiên; cuộc gọi ở hàng chờ người, không bị ngắt, `voice.queue` báo số chờ — backend/tests/test_voice_overflow.py — DoD: test_bot_full_keeps_call_in_human_queue đỏ
- [ ] T016 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử nhật ký (đỏ): mỗi cuộc gọi đúng một `VOICE:ROUTED` có hai số, ngưỡng, nơi chuyển, lý do; quét không thấy số người gọi — backend/tests/test_voice_overflow.py — DoD: test_each_decision_logged_without_raw_phone đỏ

### Cài đặt

- [ ] T017 [US1] [GĐ2+] [Vai B] [~2h] `OverflowGate` theo research.md R-02, ghi `OverflowDecision` và `VOICE:ROUTED` — backend/src/cuunan/voice/overflow.py — DoD: T013, T014, T016 xanh
- [ ] T018 [US1] [GĐ2+] [Vai B] [~2h] `VoiceRuntime` xử lý `CallOffered`: số người gọi vào kho liên lạc của F05, chỉ giữ băm; gọi cổng tràn; `answer` hoặc `enqueue_human("cuoi")`; đếm phiên bot; phát `voice.queue` — backend/src/cuunan/voice/runtime.py — DoD: T015 xanh

---

## Phase 4: User Story 2 — Câu đầu tiên sàng lọc tính mạng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: "có" và "không rõ" luôn lên đầu hàng chuyển người, có sự vụ P1 tạm trong 10 giây, bot không bao giờ tự kết thúc.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T019 [P] [US2] [GĐ2+] [Vai C] [~1h] Viết kiểm thử câu đầu tiên (đỏ): câu phát đầu tiên là `GIOI_THIEU` rồi `SANG_LOC`, chứa đủ bốn ý theo thứ tự (trợ lý tự động, ghi âm, 112, câu hỏi tính mạng) — backend/tests/test_voice_dialog.py — DoD: test_first_prompt_intro_112_recording_screen đỏ
- [ ] T020 [P] [US2] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử nhánh nguy hiểm (đỏ): với "có" và "không rõ", `enqueue_human("dau")` được gọi, sự vụ có mức P1 trong ≤ 10 giây theo đồng hồ giả, kèm khóa âm thanh; không có lệnh gác máy nào từ bot cho tới khi người gọi gác — backend/tests/test_voice_screening_flow.py — DoD: test_yes_or_unclear_holds_head_creates_p1_never_ends đỏ
- [ ] T021 [P] [US2] [GĐ2+] [Vai C] [~1h] Viết kiểm thử bảng chuyển (đỏ): duyệt mọi đường của data-model.md mục 5; không đường nào từ ba trạng thái nhánh nguy hiểm tới `KET_THUC_THUONG` — backend/tests/test_voice_dialog.py — DoD: test_danger_branch_never_reaches_bot_close đỏ
- [ ] T022 [P] [US2] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử phân loại (đỏ): bảng contracts/dialog-flow.md mục 2 trên 200 cuộc gọi của T003; 0 ca nhãn "có" hay "không rõ" ra "không" — backend/tests/test_voice_screening.py — DoD: test_asymmetric_classification đỏ
- [ ] T023 [P] [US2] [GĐ2+] [Vai C] [~1h] Viết kiểm thử từ nguy hiểm lúc thu thập (đỏ): đang ở nhánh "không", người gọi nói "nước tới cổ"; cuộc gọi lên đầu hàng, phần sàng lọc được gửi, sự vụ P1 — backend/tests/test_voice_screening_flow.py — DoD: test_danger_words_during_collection_escalate đỏ
- [ ] T024 [P] [US2] [GĐ2+] [Vai C] [~1h] Viết kiểm thử sàn P1 của câu sàng lọc (đỏ): tin có dấu hiệu `nguy_hiem_tinh_mang`, không vị trí; `category = P1`, `rule_hits` có `R_TINH_MANG_SANG_LOC_THOAI`, sự vụ ở `NEED_INFO`; tin sau "không sao rồi" không hạ mức — backend/tests/test_triage_voice_screen.py — DoD: test_screen_hazard_sets_p1_floor đỏ
- [ ] T025 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử chuyển trước (đỏ): hai cuộc thường đang chờ, một cuộc nhánh nguy hiểm ở đầu hàng; cán bộ rảnh nhận cuộc nhánh nguy hiểm trước, thẻ tóm tắt có kết quả sàng lọc, trường đã thu, mã phiếu — backend/tests/test_voice_screening_flow.py — DoD: test_held_call_goes_to_next_free_agent_first đỏ
- [ ] T026 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử gác máy khi chờ (đỏ): danh sách cần gọi lại có mục của cuộc gọi đứng đầu, sự vụ vẫn P1, có `VOICE:CALLBACK_SCHEDULED`, bộ nối không nhận lệnh gọi ra nào — backend/tests/test_voice_screening_flow.py — DoD: test_held_hangup_schedules_top_callback đỏ
- [ ] T027 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử chờ lâu (đỏ): sau 2 phút theo đồng hồ giả, `TRAN_AN` phát theo chu kỳ, `voice.alert` phát một lần, phiên vẫn mở — backend/tests/test_voice_screening_flow.py — DoD: test_long_hold_reassures_and_alerts đỏ

### Cài đặt

- [ ] T028 [US2] [GĐ2+] [Vai C] [~3h] Máy trạng thái hội thoại theo data-model.md mục 5, bảng chuyển là dữ liệu — backend/src/cuunan/voice/dialog.py — DoD: T019, T021 xanh
- [ ] T029 [US2] [GĐ2+] [Vai C] [~2.5h] Bộ phân loại câu sàng lọc theo contracts/dialog-flow.md mục 2, dùng chuẩn hóa và từ điển dấu hiệu của F06 — backend/src/cuunan/voice/screening.py — DoD: T022 xanh
- [ ] T030 [US2] [GĐ2+] [Vai B] [~2.5h] Gửi ba phần vào cổng theo contracts/dialog-flow.md mục 4, ghi `call_message_link`, `VOICE:SCREENED` — backend/src/cuunan/voice/intake_link.py — DoD: phần gửi của T020 xanh
- [ ] T031 [US2] [GĐ2+] [Vai B] [~1h] Hạng xử lý `-1` (khẩn) trong hàng xử lý của F05, đứng trước hạng 0 — backend/src/cuunan/intake/queue.py — DoD: kiểm thử thứ tự của F05 vẫn xanh; một tin hạng `-1` vào sau 50 tin hạng 0 được lấy trước
- [ ] T032 [US2] [GĐ2+] [Vai C] [~1h] Cờ "chỉ trích xuất bằng quy tắc" cho một tin ở bước trích xuất — backend/src/cuunan/extraction/service.py — DoD: tin có cờ không gọi bộ trích xuất bằng mô hình ngôn ngữ (đếm lời gọi trong kiểm thử)
- [ ] T033 [US2] [GĐ2+] [Vai B] [~0.5h] Giá trị `nguy_hiem_tinh_mang` của enum `Hazard`, sau khi chủ F01 đồng ý (research.md Q6) — backend/src/cuunan/domain/enums.py — DoD: kiểm thử của F01 vẫn xanh; ghi đồng ý của chủ F01 trong mô tả pull request
- [ ] T034 [US2] [GĐ2+] [Vai C] [~1h] Luật `R_TINH_MANG_SANG_LOC_THOAI` trong bảng luật tính mạng — backend/src/cuunan/triage/scoring.py — DoD: T024 xanh; kiểm thử của F11 vẫn xanh
- [ ] T035 [US2] [GĐ2+] [Vai B] [~2h] Điểm bổ sung sau trích xuất theo contracts/dialog-flow.md mục 5 — backend/src/cuunan/voice/hint.py — DoD: phần P1 của T020 xanh
- [ ] T036 [US2] [GĐ2+] [Vai B] [~2h] Giữ ở đầu hàng: `enqueue_human("dau")`, chuyển cuộc nhánh nguy hiểm cho cán bộ rảnh tiếp theo trước mọi cuộc khác, dựng thẻ tóm tắt — backend/src/cuunan/voice/runtime.py — DoD: T020, T025 xanh
- [ ] T037 [US2] [GĐ2+] [Vai B] [~1.5h] Mục gọi lại lý do `cuoc_goi_nguy_hiem_gac_may` xếp đầu danh sách cần gọi lại của F10, ghi `VOICE:CALLBACK_SCHEDULED` — backend/src/cuunan/api/main.py — DoD: T026 xanh; thứ tự còn lại của danh sách F10 không đổi
- [ ] T038 [US2] [GĐ2+] [Vai B] [~1.5h] Đồng hồ chờ ở đầu hàng, lời trấn an theo chu kỳ, sự kiện `voice.alert` — backend/src/cuunan/voice/runtime.py — DoD: T027 xanh

---

## Phase 5: User Story 3 — Thu thập có cấu trúc và đọc lại [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: năm trường, đọc lại bằng danh sách đóng, giữ bản trước và bản sau, không kẹt người gọi trong vòng hỏi.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T039 [P] [US3] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử đọc lại và sửa (đỏ): bộ nhận dạng giả nghe "năm người", người gọi bấm 2 rồi nói "sáu người"; `ConfirmedField` có trước "5", sau "6"; câu đọc lại ghép đúng đoạn — backend/tests/test_voice_collect.py — DoD: test_readback_and_correction_keeps_before_after đỏ
- [ ] T040 [P] [US3] [GĐ2+] [Vai C] [~1h] Viết kiểm thử địa danh (đỏ): tên có trong danh mục đọc theo tên chuẩn; tên ngoài danh mục không đọc lại, có câu "cán bộ sẽ gọi lại", sự vụ ở `NEED_INFO` — backend/tests/test_voice_collect.py — DoD: test_location_readback_only_from_gazetteer đỏ
- [ ] T041 [P] [US3] [GĐ2+] [Vai C] [~1h] Viết kiểm thử hỏi tối đa hai lần (đỏ): hai lần không nghe được thì trường "chưa rõ", có cờ "đọc lại", không có lần hỏi thứ ba — backend/tests/test_voice_collect.py — DoD: test_question_asked_at_most_twice đỏ
- [ ] T042 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử kết thúc nhánh "không" (đỏ): đọc mã phiếu từng ký tự, nhắc 112, mời bấm 0, chờ rồi chào; hộp thư đi có biên nhận theo mẫu khi có số — backend/tests/test_voice_collect.py — DoD: test_normal_close_reads_ticket_and_sends_receipt đỏ
- [ ] T043 [P] [US3] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử gắn phần (đỏ): ba phần của một cuộc gọi vào cùng một sự vụ với lý do gộp "cùng phiên cuộc gọi"; trường đã xác nhận không đè trường trích được — backend/tests/test_voice_intake_link.py — DoD: test_call_parts_join_one_incident_hint_fills_empty_only đỏ

### Cài đặt

- [ ] T044 [US3] [GĐ2+] [Vai C] [~3h] Bộ đọc năm trường theo contracts/dialog-flow.md mục 3: khớp danh mục địa danh của F08, bộ đọc số nói của F20, từ khóa, chữ số — backend/src/cuunan/voice/slots.py — DoD: phần đọc của T039, T040 xanh
- [ ] T045 [US3] [GĐ2+] [Vai C] [~2h] Dựng câu đọc lại bằng ghép đoạn đã duyệt, chỉ từ danh sách đóng — backend/src/cuunan/voice/readback.py — DoD: T040 xanh
- [ ] T046 [US3] [GĐ2+] [Vai B] [~2.5h] Luồng thu thập, đọc lại, sửa trường (tối đa hai vòng) trong `VoiceRuntime`; cờ "đọc lại" dạng F20 — backend/src/cuunan/voice/runtime.py — DoD: T039, T041 xanh
- [ ] T047 [US3] [GĐ2+] [Vai B] [~1.5h] Khóa gộp chắc chắn "cùng phiên cuộc gọi" theo `source_ref` — backend/src/cuunan/fusion/dedup.py — DoD: T043 xanh; kiểm thử gộp trùng của F09 vẫn xanh
- [ ] T048 [US3] [GĐ2+] [Vai B] [~1h] Kết thúc nhánh "không": đọc mã phiếu, nhắc 112, mời bấm 0; biên nhận đi qua F16 — backend/src/cuunan/voice/runtime.py — DoD: T042 xanh

---

## Phase 6: User Story 4 — Chỉ nói theo kịch bản đã duyệt [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: mọi câu phát qua luật; kịch bản có người chỉ huy duyệt; câu hỏi ngoài kịch bản không bao giờ được bot tự trả lời.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T049 [P] [US4] [GĐ2+] [Vai C] [~1h] Viết kiểm thử câu hỏi y tế (đỏ): "con tôi sốt cao uống thuốc gì"; câu phát là `Y_TE` đã duyệt, cuộc gọi vào nhánh nguy hiểm — backend/tests/test_voice_script.py — DoD: test_medical_question_plays_approved_and_escalates đỏ
- [ ] T050 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử luật phát câu thoại (đỏ): câu đã duyệt cho phép; mã câu không có trong phiên bản, phiên bản chưa duyệt, chỗ điền ngoài danh sách thì `CHAN`, có `VOICE:PROMPT_BLOCKED`, cuộc gọi vào hàng chuyển người — backend/tests/policy/test_voice_prompt.py — DoD: test_prompt_must_be_in_approved_script đỏ
- [ ] T051 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử duyệt kịch bản (đỏ): `truc_xa` duyệt bị 403; `chi_huy` duyệt thì phiên bản cũ ngừng dùng; cuộc gọi đang diễn ra vẫn dùng phiên bản cũ tới hết — backend/tests/test_voice_script.py — DoD: test_unapproved_script_cannot_activate đỏ
- [ ] T052 [P] [US4] [GĐ2+] [Vai C] [~1h] Viết kiểm thử câu hỏi ngoài kịch bản (đỏ): hỏi thời tiết, chính sách hỗ trợ; câu phát là `NGOAI_KICH_BAN`, rồi hỏi lại câu đang hỏi; mọi câu phát đều có mã câu trong kịch bản — backend/tests/test_voice_script.py — DoD: test_off_script_question_offers_transfer đỏ

### Cài đặt

- [ ] T053 [US4] [GĐ2+] [Vai B] [~1.5h] Luật phát câu thoại (số luật do chủ F18 cấp, F31 không tự đánh số), gọi qua `self.policy.check` trước mỗi lần phát — backend/src/cuunan/policy/rules/pol_voice_prompt.py — DoD: T050 xanh; `docs/POLICY.md` có dòng luật mới kèm "F31"
- [ ] T054 [US4] [GĐ2+] [Vai B] [~2h] Điểm `GET /api/voice/scripts`, `POST /api/voice/scripts`, `POST /api/voice/scripts/{version}:approve`, ghi `VOICE:SCRIPT_APPROVED` — backend/src/cuunan/api/voice.py — DoD: T051 xanh
- [ ] T055 [US4] [GĐ2+] [Vai C] [~2h] Nhận câu hỏi y tế và câu hỏi ngoài kịch bản bằng từ khóa theo contracts/dialog-flow.md mục 6 — backend/src/cuunan/voice/screening.py — DoD: T049, T052 xanh

---

## Phase 7: User Story 5 — Hồ sơ cuộc gọi, âm thanh ở lại trong hệ thống [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: hồ sơ đầy đủ để nghe lại và kiểm lỗi nhận dạng; không gì ra API nước ngoài; xóa đúng hạn.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T056 [P] [US5] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử hồ sơ (đỏ): sau một cuộc gọi giả lập, hồ sơ có âm thanh từng lượt, đoạn phiên âm kèm độ tin cậy, nhãn kênh; chặn ổ cắm ra ngoài trong lúc gọi, không có kết nối nào — backend/tests/test_voice_record.py — DoD: test_call_record_complete_no_egress đỏ
- [ ] T057 [P] [US5] [GĐ2+] [Vai B] [~1h] Viết kiểm thử ghi âm và phiên bản (đỏ): câu giới thiệu có ý "ghi âm"; `VOICE:CALL_CLOSED` có `script_version` — backend/tests/test_voice_record.py — DoD: test_intro_announces_recording_and_version_logged đỏ
- [ ] T058 [P] [US5] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hạn lưu (đỏ): quá hạn thì âm thanh bị xóa, `GET …/audio/{seq}` trả 410, hồ sơ có "đã xóa âm thanh" kèm ngày, chuỗi băm nhật ký không đổi — backend/tests/test_voice_record.py — DoD: test_audio_purged_after_retention_record_kept đỏ

### Cài đặt

- [ ] T059 [US5] [GĐ2+] [Vai B] [~2h] Lưu hồ sơ cuộc gọi: các lượt, trường xác nhận, phiên bản kịch bản, người nhận, cách kết thúc; ghi `VOICE:CALL_CLOSED` — backend/src/cuunan/voice/store.py — DoD: phần dữ liệu của T056, T057 xanh
- [ ] T060 [US5] [GĐ2+] [Vai B] [~2h] Điểm `GET /api/voice/sessions/{id}` và `GET /api/voice/sessions/{id}/audio/{seq}` cho `truc_xa`, `chi_huy` — backend/src/cuunan/api/voice.py — DoD: T056, T057 xanh
- [ ] T061 [US5] [GĐ2+] [Vai B] [~1h] Dọn âm thanh theo hạn lưu của F20, ghi dấu vết vào hồ sơ — backend/src/cuunan/voice/store.py — DoD: T058 xanh

---

## Phase 8: User Story 6 — Cán bộ trực giám sát và nhận cuộc gọi [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: thấy mọi cuộc gọi bot đang xử lý; lấy lại bất kỳ cuộc nào ngay; một cuộc một người nhận.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T062 [P] [US6] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): ba cuộc gọi giả lập, một ở nhánh nguy hiểm; bảng giám sát có cuộc đó trên cùng, nền cảnh báo, thời gian chờ, phiên âm và độ tin cậy, nhãn "mô phỏng"; bấm nhận thì thẻ tóm tắt hiện kết quả sàng lọc, trường đã thu, mã phiếu — web/e2e/voice.spec.ts — DoD: ca "monitor shows danger calls first", "take over shows summary" đỏ
- [ ] T063 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử nhận cuộc gọi (đỏ): nhận ở từng trạng thái hội thoại; `stop_playback` trong ≤ 2 giây, `transfer_to_agent` đúng máy lẻ, `VOICE:TAKEN_OVER` có người nhận — backend/tests/test_voice_takeover.py — DoD: test_take_over_stops_bot_and_transfers đỏ
- [ ] T064 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hai người cùng nhận (đỏ): hai yêu cầu đồng thời, một 200, một 409 kèm tên người đã nhận — backend/tests/test_voice_takeover.py — DoD: test_only_one_agent_can_take_over đỏ

### Cài đặt

- [ ] T065 [US6] [GĐ2+] [Vai B] [~2h] Điểm `POST /api/voice/sessions/{id}:take-over` theo thứ tự ở contracts/voice-api.md mục 1, cập nhật có điều kiện — backend/src/cuunan/api/voice.py — DoD: T063, T064 xanh
- [ ] T066 [US6] [GĐ2+] [Vai B] [~1.5h] Điểm `GET /api/voice/sessions?active=true` và sự kiện SSE `voice.session`, `voice.alert`, `voice.queue` — backend/src/cuunan/api/voice.py — DoD: phần dữ liệu của T062 có đủ trường
- [ ] T067 [US6] [GĐ2+] [Vai D] [~3h] Bảng giám sát cuộc gọi: nhánh nguy hiểm trên cùng, bước, chế độ "chỉ phím bấm", phiên âm, độ tin cậy, nút "Nhận cuộc gọi", nhãn "mô phỏng" — web/src/components/console/voice-monitor.tsx — DoD: T062 xanh
- [ ] T068 [US6] [GĐ2+] [Vai D] [~1.5h] Thẻ tóm tắt khi nhận cuộc gọi và dòng gọi lại của cuộc gọi nguy hiểm trong danh sách cần gọi lại — web/src/components/console/voice-summary.tsx — DoD: ca "take over shows summary" của `web/e2e/voice.spec.ts` xanh

---

## Phase 9: User Story 7 — Bộ nối tổng đài, bản giả lập gọi qua trình duyệt, chế độ chỉ phím bấm [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: chạy đủ luồng không cần tổng đài thật; bộ nối thật chỉ bật khi qua bộ kiểm thử; lỗi nhận dạng không làm rơi cuộc gọi.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T069 [P] [US7] [GĐ2+] [Vai E] [~2h] Viết kiểm thử đầu–cuối gọi thử qua trình duyệt (đỏ) ở chế độ gõ chữ: tràn, sàng lọc "không", thu thập, đọc lại, cán bộ nhận; mọi màn hình liên quan ghi "mô phỏng" — web/e2e/voice.spec.ts — DoD: ca "browser simulated call end to end" đỏ
- [ ] T070 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử bật bộ nối thật (đỏ): chưa có báo cáo, có ca hỏng hoặc lệch mã commit thì 409; báo cáo đạt thì bật, ghi `CHANNEL:TOGGLED` với kênh `tong_dai` — backend/tests/test_voice_toggle.py — DoD: test_real_telephony_requires_passing_contract_report đỏ
- [ ] T071 [P] [US7] [GĐ2+] [Vai C] [~1h] Viết kiểm thử lỗi nhận dạng (đỏ): bộ nhận dạng giả ném lỗi giữa cuộc gọi; phiên chuyển `chi_phim`, câu sàng lọc hỏi bằng phím, không bấm là "không rõ", có `VOICE:MODE_DTMF`, không cuộc gọi nào bị ngắt — backend/tests/test_voice_dtmf_mode.py — DoD: test_asr_failure_switches_to_keypad_no_drop đỏ

### Cài đặt

- [ ] T072 [US7] [GĐ2+] [Vai B] [~2.5h] Điểm `WS /api/voice/sim/ws` và `POST /api/voice/sim/agents` theo contracts/voice-api.md mục 3, chỉ ở chế độ `sim` — backend/src/cuunan/api/voice.py — DoD: phần máy chủ của T069 chạy
- [ ] T073 [US7] [GĐ2+] [Vai D] [~3h] Trang `/goi-thu`: nút "Gọi" và "Gác máy", micro của trình duyệt cắt đoạn theo im lặng, nút "nói xong", ô gõ chữ kèm độ tin cậy giả, bàn phím số, phát âm thanh hoặc hiện chữ, nhãn "mô phỏng"; khung điều khiển giả lập: ô số máy lẻ rảnh (gọi `POST /api/voice/sim/agents`) và nút "Thêm cuộc gọi chờ" (mở một cuộc gọi im lặng qua WebSocket) — web/src/app/(console)/goi-thu/page.tsx — DoD: T069 xanh; chuỗi giao diện tiếng Việt có dấu
- [ ] T074 [US7] [GĐ2+] [Vai C] [~2h] Chuyển phiên sang chế độ chỉ phím bấm khi bộ nhận dạng lỗi hoặc hàng nhận dạng vượt ngưỡng; dùng câu thay thế bằng phím của kịch bản — backend/src/cuunan/voice/runtime.py — DoD: T071 xanh
- [ ] T075 [US7] [GĐ2+] [Vai B] [~1h] Thêm kênh `tong_dai` vào cơ chế bật kênh có điều kiện của F30 — backend/src/cuunan/api/channels.py — DoD: T070 xanh
- [ ] T076 [US7] [GĐ2+] [Vai E] [~2h] Chạy bộ kiểm thử hợp đồng với bộ nối thật trên đường dây thử, lưu báo cáo (chỉ khi T001 có đường dây) — infra/channels/README.md — DoD: báo cáo kèm mã commit; ca chưa đạt ghi rõ, không sửa ca

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T077 [GĐ2+] [Vai B] [~1.5h] Sáu bảng Postgres theo data-model.md mục 4 — infra/db/schema.sql — DoD: `backend/tests/test_schema_sql.py` xanh
- [ ] T078 [GĐ2+] [Vai B] [~0.5h] Thêm tám loại bản ghi `VOICE:*` vào bảng loại bản ghi của tài liệu tổng thể — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ tám loại kèm "F31"
- [ ] T079 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F31 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F31; ghi rõ không thêm phụ thuộc
- [ ] T080 [P] [GĐ2+] [Vai E] [~2.5h] Kiểm tải: 8 phiên giả lập đồng thời với bộ nhận dạng thật trên máy đích; đo thời gian nhận dạng mỗi lượt và thời gian tạo sự vụ P1 tạm (SC-002), thời gian dừng khi nhận (SC-005) — backend/tests/test_voice_load.py — DoD: test_concurrent_sessions_latency xanh; số đo ghi vào quickstart.md mục 9; câu hỏi Q2 đóng
- [ ] T081 [GĐ2+] [Vai E] [~3h] Diễn tập thí điểm trên đường dây thử: đo trước và sau khi bật bot các chỉ số của SC-006, thử nghe câu thoại với người lớn tuổi — specs/031-overflow-voicebot/quickstart.md — DoD: bảng mục 7 có số kèm mã commit và ngày diễn tập
- [ ] T082 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE với bản giả lập, sửa lệnh sai — specs/031-overflow-voicebot/quickstart.md — DoD: mọi lệnh chạy được, kết quả ghi kèm mã commit

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F31 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết không có voicebot; bản ghi cuộc gọi đã phiên âm sẵn đi qua trình phát lại (F20).

### GĐ2+ (sau Chung kết)

Đợt 1 (làm và kiểm trên bản giả lập, trước khi có tổng đài): nền tảng, sàng lọc và nhánh nguy hiểm, thu thập và đọc lại, kịch bản
đã duyệt, hồ sơ, giám sát và nhận cuộc gọi, bản giả lập gọi qua trình duyệt, chế độ chỉ phím bấm.

- T002 · Vai A · ~3h · kịch bản phiên bản 1
- T003 · Vai C · ~3h · bộ 200 cuộc gọi có nhãn
- T005 · Vai B · ~1h · kiểm thử hợp đồng (đỏ)
- T006 · Vai E · ~2h · bộ kiểm thử hợp đồng tổng đài (đỏ)
- T007 · Vai B · ~2h · hợp đồng
- T008 · Vai B · ~2.5h · giao diện bộ nối, VoiceRuntime
- T009 · Vai E · ~3h · bản giả lập tổng đài
- T010 · Vai B · ~1h · cấu hình
- T011 · Vai B · ~2h · nạp kịch bản
- T012 · Vai C · ~2h · nhận dạng từng lượt
- T013 · Vai B · ~1h · kiểm thử có cán bộ rảnh (đỏ)
- T014 · Vai B · ~1h · kiểm thử dưới ngưỡng (đỏ)
- T015 · Vai B · ~1h · kiểm thử hết phiên bot (đỏ)
- T016 · Vai B · ~1h · kiểm thử nhật ký chuyển (đỏ)
- T017 · Vai B · ~2h · cổng tràn
- T018 · Vai B · ~2h · xử lý cuộc gọi đến
- T019 · Vai C · ~1h · kiểm thử câu đầu tiên (đỏ)
- T020 · Vai C · ~1.5h · kiểm thử nhánh nguy hiểm (đỏ)
- T021 · Vai C · ~1h · kiểm thử bảng chuyển (đỏ)
- T022 · Vai C · ~1.5h · kiểm thử phân loại (đỏ)
- T023 · Vai C · ~1h · kiểm thử từ nguy hiểm lúc thu thập (đỏ)
- T024 · Vai C · ~1h · kiểm thử sàn P1 của câu sàng lọc (đỏ)
- T025 · Vai B · ~1h · kiểm thử chuyển trước (đỏ)
- T026 · Vai B · ~1h · kiểm thử gác máy khi chờ (đỏ)
- T027 · Vai B · ~1h · kiểm thử chờ lâu (đỏ)
- T028 · Vai C · ~3h · máy trạng thái hội thoại
- T029 · Vai C · ~2.5h · bộ phân loại sàng lọc
- T030 · Vai B · ~2.5h · ba phần gửi vào cổng
- T031 · Vai B · ~1h · hạng xử lý khẩn
- T032 · Vai C · ~1h · trích xuất chỉ bằng quy tắc
- T033 · Vai B · ~0.5h · giá trị dấu hiệu mới
- T034 · Vai C · ~1h · luật tính mạng mới
- T035 · Vai B · ~2h · điểm bổ sung sau trích xuất
- T036 · Vai B · ~2h · giữ ở đầu hàng
- T037 · Vai B · ~1.5h · mục gọi lại đầu danh sách
- T038 · Vai B · ~1.5h · lời trấn an, cảnh báo
- T039 · Vai C · ~1.5h · kiểm thử đọc lại và sửa (đỏ)
- T040 · Vai C · ~1h · kiểm thử địa danh (đỏ)
- T041 · Vai C · ~1h · kiểm thử hỏi tối đa hai lần (đỏ)
- T042 · Vai B · ~1h · kiểm thử kết thúc nhánh "không" (đỏ)
- T043 · Vai B · ~1.5h · kiểm thử gắn phần (đỏ)
- T044 · Vai C · ~3h · bộ đọc năm trường
- T045 · Vai C · ~2h · câu đọc lại ghép đoạn
- T046 · Vai B · ~2.5h · luồng thu thập và sửa
- T047 · Vai B · ~1.5h · khóa gộp cùng phiên
- T048 · Vai B · ~1h · kết thúc nhánh "không"
- T049 · Vai C · ~1h · kiểm thử câu hỏi y tế (đỏ)
- T050 · Vai B · ~1h · kiểm thử luật phát câu thoại (đỏ)
- T051 · Vai B · ~1h · kiểm thử duyệt kịch bản (đỏ)
- T052 · Vai C · ~1h · kiểm thử câu hỏi ngoài kịch bản (đỏ)
- T053 · Vai B · ~1.5h · luật phát câu thoại
- T054 · Vai B · ~2h · API kịch bản
- T055 · Vai C · ~2h · nhận câu hỏi y tế, ngoài kịch bản
- T056 · Vai B · ~1.5h · kiểm thử hồ sơ (đỏ)
- T057 · Vai B · ~1h · kiểm thử ghi âm và phiên bản (đỏ)
- T058 · Vai B · ~1h · kiểm thử hạn lưu (đỏ)
- T059 · Vai B · ~2h · lưu hồ sơ
- T060 · Vai B · ~2h · API hồ sơ
- T061 · Vai B · ~1h · dọn âm thanh
- T062 · Vai D · ~1.5h · kiểm thử bảng giám sát (đỏ)
- T063 · Vai B · ~1h · kiểm thử nhận cuộc gọi (đỏ)
- T064 · Vai B · ~1h · kiểm thử hai người cùng nhận (đỏ)
- T065 · Vai B · ~2h · nhận cuộc gọi
- T066 · Vai B · ~1.5h · API giám sát, SSE
- T067 · Vai D · ~3h · bảng giám sát
- T068 · Vai D · ~1.5h · thẻ tóm tắt
- T069 · Vai E · ~2h · kiểm thử gọi thử qua trình duyệt (đỏ)
- T070 · Vai B · ~1h · kiểm thử bật bộ nối thật (đỏ)
- T071 · Vai C · ~1h · kiểm thử lỗi nhận dạng (đỏ)
- T072 · Vai B · ~2.5h · WebSocket bản giả lập
- T073 · Vai D · ~3h · trang gọi thử
- T074 · Vai C · ~2h · chế độ chỉ phím bấm
- T075 · Vai B · ~1h · kênh `tong_dai` trong cơ chế bật kênh
- T077 · Vai B · ~1.5h · bảng Postgres
- T078 · Vai B · ~0.5h · loại bản ghi nhật ký
- T079 · Vai A · ~0.5h · khai báo AI
- T082 · Vai E · ~1h · quickstart

Đợt 2 (khi có tổng đài, đường dây thử, người đọc câu thoại và máy chạy nhận dạng; trước mùa mưa lũ 2027, GĐ3): nối bộ nối thật, ghi
âm câu thoại, kiểm tải trên máy đích, diễn tập.

- T001 · Vai A · ~2h · chốt tổng đài và ngưỡng
- T004 · Vai A · ~3h · ghi âm câu thoại
- T076 · Vai E · ~2h · bộ kiểm thử với bộ nối thật
- T080 · Vai E · ~2.5h · kiểm tải trên máy đích
- T081 · Vai E · ~3h · diễn tập thí điểm

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F31-01 | `backend/tests/test_voice_overflow.py::test_free_agent_goes_to_human` | T013, T017 |
| AC-F31-02 | `backend/tests/test_voice_dialog.py::test_first_prompt_intro_112_recording_screen` | T019, T028 |
| AC-F31-03 | `backend/tests/test_voice_screening_flow.py::test_yes_or_unclear_holds_head_creates_p1_never_ends`, `backend/tests/test_voice_dialog.py::test_danger_branch_never_reaches_bot_close`, `backend/tests/test_triage_voice_screen.py::test_screen_hazard_sets_p1_floor` | T020, T021, T024, T028, T030, T031, T032, T033, T034, T035, T036 |
| AC-F31-04 | `backend/tests/test_voice_collect.py::test_readback_and_correction_keeps_before_after` | T039, T044, T046 |
| AC-F31-05 | `backend/tests/test_voice_script.py::test_medical_question_plays_approved_and_escalates` | T049, T055 |
| AC-F31-06 | `backend/tests/test_voice_record.py::test_call_record_complete_no_egress` | T056, T059, T060 |
| AC-F31-07 | `backend/tests/test_voice_overflow.py::test_below_threshold_stays_in_human_queue` | T014, T017 |
| AC-F31-08 | `backend/tests/test_voice_overflow.py::test_bot_full_keeps_call_in_human_queue` | T015, T018 |
| AC-F31-09 | `backend/tests/test_voice_overflow.py::test_each_decision_logged_without_raw_phone` | T016, T017 |
| AC-F31-10 | `backend/tests/test_voice_screening.py::test_asymmetric_classification` | T022, T029 |
| AC-F31-11 | `backend/tests/test_voice_screening_flow.py::test_danger_words_during_collection_escalate` | T023, T028, T029 |
| AC-F31-12 | `backend/tests/test_voice_screening_flow.py::test_held_call_goes_to_next_free_agent_first` | T025, T036 |
| AC-F31-13 | `backend/tests/test_voice_screening_flow.py::test_held_hangup_schedules_top_callback` | T026, T037 |
| AC-F31-14 | `backend/tests/test_voice_screening_flow.py::test_long_hold_reassures_and_alerts` | T027, T038 |
| AC-F31-15 | `backend/tests/test_voice_collect.py::test_location_readback_only_from_gazetteer` | T040, T044, T045 |
| AC-F31-16 | `backend/tests/test_voice_collect.py::test_question_asked_at_most_twice` | T041, T046 |
| AC-F31-17 | `backend/tests/test_voice_collect.py::test_normal_close_reads_ticket_and_sends_receipt` | T042, T048 |
| AC-F31-18 | `backend/tests/test_voice_intake_link.py::test_call_parts_join_one_incident_hint_fills_empty_only` | T043, T035, T047 |
| AC-F31-19 | `backend/tests/policy/test_voice_prompt.py::test_prompt_must_be_in_approved_script` | T050, T053 |
| AC-F31-20 | `backend/tests/test_voice_script.py::test_unapproved_script_cannot_activate` | T051, T054 |
| AC-F31-21 | `backend/tests/test_voice_script.py::test_off_script_question_offers_transfer` | T052, T055 |
| AC-F31-22 | `backend/tests/test_voice_record.py::test_intro_announces_recording_and_version_logged` | T057, T059, T060 |
| AC-F31-23 | `backend/tests/test_voice_record.py::test_audio_purged_after_retention_record_kept` | T058, T061 |
| AC-F31-24 | `web/e2e/voice.spec.ts` (ca "monitor shows danger calls first") | T062, T066, T067 |
| AC-F31-25 | `backend/tests/test_voice_takeover.py::test_take_over_stops_bot_and_transfers`, `web/e2e/voice.spec.ts` (ca "take over shows summary"), `backend/tests/test_voice_load.py::test_concurrent_sessions_latency` | T062, T063, T065, T068, T080 |
| AC-F31-26 | `backend/tests/test_voice_takeover.py::test_only_one_agent_can_take_over` | T064, T065 |
| AC-F31-27 | `web/e2e/voice.spec.ts` (ca "browser simulated call end to end") | T069, T072, T073 |
| AC-F31-28 | `backend/tests/test_telephony_contract.py::test_telephony_contract`, `backend/tests/test_voice_toggle.py::test_real_telephony_requires_passing_contract_report` | T006, T009, T070, T075, T076 |
| AC-F31-29 | `backend/tests/test_voice_dtmf_mode.py::test_asr_failure_switches_to_keypad_no_drop` | T071, T074 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F31**: bộ nhận dạng, kho âm thanh, bộ đọc số nói và cờ "đọc lại" của F20 trước T012, T044, T046; `accept`, kho liên lạc và
  hàng xử lý của F05 trước T018, T030, T031; danh mục địa danh của F08 trước T044; danh sách cần gọi lại của F10 trước T037; bộ mẫu và
  hộp thư đi của F16 trước T048; danh mục luật của F18 trước T053; vai `chi_huy`, `quan_tri` của F26 trước T054, T065; cơ chế bật kênh
  của F30 trước T075; đồng ý của chủ F01 trước T033.
- **Phase 1–2**: T002 trước T011; T003 trước T009, T022; T005 trước T007; T006 trước T009; T007, T008 trước mọi việc cài đặt; T004
  trước khi bật bộ nối thật (âm thanh thật); T001 trước T076.
- **User Story 1**: T017 trước T018.
- **User Story 2**: T028 trước T036, T038; T029 trước T023 xanh; T030 cần T031, T032; T035 cần T033; T034 cần T033.
- **User Story 3**: T044 trước T045, T046; T047 trước T043 xanh.
- **User Story 4**: T053 trước khi T028 phát câu qua bộ nối thật; T055 mở rộng T029.
- **User Story 5**: T059 trước T060, T061.
- **User Story 6**: T065, T066 trước T067, T068.
- **User Story 7**: T072 trước T073; T074 cần T012, T028; T075 trước T076.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T005, T007, T008, T010, T011, T013–T018, T025–T027, T030, T031, T033, T035–T038, T042, T043, T046–T048,
       T050, T051, T053, T054, T056–T061, T063–T066, T070, T072, T075, T077, T078;
       Vai C làm T003, T012, T019–T024, T028, T029, T032, T034, T039–T041, T044, T045, T049, T052, T055, T071, T074;
       Vai D làm T062, T067, T068, T073; Vai E làm T006, T009, T069, T082; Vai A làm T002, T079.
Đợt 2: Vai A làm T001, T004; Vai E làm T076, T080, T081.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 2 trước: sàng lọc và nhánh nguy hiểm là lý do F31 được phép tồn tại; không bật bot trên đường dây nào khi
   T020, T021, T022, T024 chưa xanh.
2. User Story 1, 6 cùng lúc: cổng tràn và quyền nhận cuộc gọi của con người.
3. User Story 3, 4, 5 sau: thu thập, kịch bản đã duyệt, hồ sơ.
4. User Story 7 xuyên suốt: mọi kiểm thử chạy trên bản giả lập; bộ nối thật chỉ bật khi T076 có báo cáo đạt.
5. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/031-overflow-voicebot` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).

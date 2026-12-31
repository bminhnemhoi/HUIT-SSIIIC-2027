---
description: "Danh sách việc của F20 — Đầu vào giọng nói tiếng Việt"
---

# Tasks: F20 — Đầu vào giọng nói tiếng Việt

**Đầu vào (Input)**: `specs/020-voice-intake/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải đỏ trên
mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và giữ hành vi đó
khỏi bị phá khi sửa; kiểm thử ghi "(xfail)" chờ bản sửa của tính năng khác.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Việc
đã có trong mã ở commit f79e2cc đánh `[x]` kèm bằng chứng đã đọc.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi tin, mọi ghi âm trong kiểm thử là tổng hợp; số liên lạc chỉ dạng 0900000xxx.
- Máy phát triển thiếu bộ nhớ: kiểm thử chạy trên CI hoặc laptop demo. Kiểm thử dùng bộ nhận dạng thật mang dấu
  `@pytest.mark.asr` và chỉ chạy trên laptop demo.

## Phase 1: Chuẩn bị (Setup)

- [x] T001 [GĐ0] [Vai E] [~1h] Tám bản ghi cuộc gọi tổng hợp trong S1, mỗi bản mở đầu bằng dòng "DỮ LIỆU TỔNG HỢP", có tag ban_ghi_tong_dai và được bộ kiểm kịch bản soát — data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl — bằng chứng: data/tools/check_scenario.py:337-340; data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md:92
- [x] T002 [GĐ0] [Vai B] [~0.5h] Kênh tổng đài trong miền, ánh xạ hotline_transcript từ kịch bản, nhãn "Tổng đài" trên bàn trực — backend/src/cuunan/domain/enums.py — bằng chứng: backend/src/cuunan/domain/enums.py:12; backend/src/cuunan/replay/scenario.py:13-20; web/src/lib/vocab.ts:110
- [x] T003 [GĐ0] [Vai C] [~0.5h] Ca bản ghi tổng đài người già, nước tới giường, mong P1 trong bộ ca tiếp nhận — eval/cases/tiep-nhan.yaml — bằng chứng: eval/cases/tiep-nhan.yaml:92-97; backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case

## Phase 2: Nền tảng (Foundational)

Không có việc nền tảng riêng: GĐ0 dùng cổng tiếp nhận, bộ quy tắc và trình phát lại đã có. Việc nền tảng của GĐ1 (hợp đồng
`Transcript`, bộ nhận dạng) nằm trong phase của User Story 2 vì chỉ story đó cần trước.

## Phase 3: User Story 1 — Bản ghi cuộc gọi đã phiên âm sẵn đi đúng luồng khi phát lại [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: 8 bản ghi cuộc gọi của S1 cho 8 phiếu đúng; chú thích không sinh loại nguy hiểm; cuộc gọi đến sau không hạ P1.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_voice_intake.py` trong `backend/`, OFFLINE, không mô hình ngôn ngữ.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T004 [P] [US1] [GĐ0] [Vai C] [~1h] Kiểm thử AC-F20-04 (khóa hành vi): tiêm riêng 8 bản ghi cuộc gọi của S1 vào một CommandCenter mới, OFFLINE, không mô hình ngôn ngữ, một lần với kênh tổng đài và một lần với kênh phát lại; mỗi msg_id có đúng một phiếu nhãn rules nằm trong một sự vụ, văn bản lưu còn "DỮ LIỆU TỔNG HỢP", số bản ghi MSG:RECEIVED và EXTRACT đều bằng 8 — backend/tests/test_voice_intake.py — DoD: `test_s1_call_transcripts_each_yield_one_request` xanh trên mã hiện tại với cả hai kênh — bằng chứng: backend/tests/test_voice_intake.py::test_s1_call_transcripts_each_yield_one_request xanh trên mã chưa sửa (7e33c73) với cả kênh tổng đài và kênh phát lại; commit 7e33c73, PR #81, chưa gộp
- [x] T005 [P] [US1] [GĐ0] [Vai C] [~0.5h] Kiểm thử AC-F20-05 (đỏ): S1-0008 và S1-0022 không có cap_cuu_y_te; S1-0008 vẫn có nước dâng và nằm liệt, S1-0022 vẫn có sạt lở, trẻ em, 6 người; cả hai vẫn có một luật tính mạng; văn bản lưu không đổi — backend/tests/test_voice_intake.py — DoD: `test_call_annotations_do_not_create_medical_emergency` đỏ trên mã hiện tại và đỏ đúng vì cap_cuu_y_te — bằng chứng: backend/tests/test_voice_intake.py::test_call_annotations_do_not_create_medical_emergency đỏ ở 7e33c73, đúng vì `cap_cuu_y_te` còn trong hazards; xanh ở ee1a8cb; PR #81, chưa gộp
- [x] T006 [P] [US1] [GĐ0] [Vai C] [~0.5h] Kiểm thử AC-F20-06 (khóa hành vi): S1-0043 giữ người già và P1; S1-0019, S1-0061 giữ cap_cuu_y_te và P1; với 75 tin khác S1-0008 và S1-0022, kết quả analyse giống hệt khi thay strip_call_annotations bằng hàm đồng nhất qua monkeypatch — backend/tests/test_voice_intake.py — DoD: `test_annotation_strip_changes_only_two_s1_messages` có phần S1-0043, S1-0019, S1-0061 xanh ngay; phần so 75 tin xanh sau T008 — bằng chứng: backend/tests/test_voice_intake.py::test_annotation_strip_changes_only_two_s1_messages: ở 7e33c73 phần S1-0043, S1-0019, S1-0061 qua, phần so 75 tin hỏng vì chưa có `strip_call_annotations`; xanh cả bài ở ee1a8cb; PR #81, chưa gộp
- [x] T007 [P] [US1] [GĐ0] [Vai C] [~0.5h] Kiểm thử AC-F20-07 (xfail): sự vụ P1 từ một bản ghi cuộc gọi tổng hợp không có chữ "ngắt" mà P1 dựa vào luật phụ thuộc mực nước (ví dụ "bà ngoại tui 82 tuổi ở một mình, nước lên tới giường rồi", có thôn và số 0900000412), sau đó gộp bản ghi "Dạ nước rút bớt rồi anh ơi, mà bà ngoại vẫn... (mất tín hiệu)" cùng thôn và cùng số (để vẫn gộp khi F09 chỉ tự gộp tin cùng số và cùng hộ hoặc gần); không dùng S1-0008 làm tin gốc vì trước T008 chữ "ngắt" tạo cấp cứu y tế giữ P1 và xfail(strict=True) sẽ báo XPASS; mức vẫn P1 và nhật ký có đề xuất hạ; đánh xfail(strict=True) trỏ tới bản sửa sàn P1 của F01 (hàm keep_p1_floor gọi trong _retriage, specs/001-domain-state-machine/tasks.md); kiểm trước rằng hai tin thật sự gộp — backend/tests/test_voice_intake.py — DoD: `test_later_call_transcript_never_lowers_p1` báo xfailed trên mã hiện tại cả trước và sau T008; bỏ xfail và xanh khi bản sửa của F01 vào — bằng chứng: backend/tests/test_voice_intake.py::test_later_call_transcript_never_lowers_p1 chạy không xfail và xanh cả ở 7e33c73 lẫn ee1a8cb, vì sàn P1 của F01 đã vào `feat/khung-du-an` (D1, PR #46) trước khi viết kiểm thử, nên vế "bỏ xfail và xanh khi bản sửa của F01 vào" đã đạt ngay; PR #81, chưa gộp

### Cài đặt

- [x] T008 [US1] [GĐ0] [Vai C] [~1h] Thêm strip_call_annotations theo danh sách đóng (contracts/transcript-format.md mục 2, NFC, không phân biệt hoa thường) và một dòng gọi ở đầu analyse; báo người đang sửa F06 về dòng đổi — backend/src/cuunan/extraction/transcript.py, backend/src/cuunan/extraction/rules.py — DoD: T005 và T006 xanh; `uv run pytest -q` xanh gồm thanh an toàn S1 và 21 ca; ruff và pyright 0 lỗi — bằng chứng: backend/src/cuunan/extraction/transcript.py `strip_call_annotations` theo danh sách đóng, gọi ở đầu `analyse`; T005, T006 và test_strip_call_annotations_closed_list xanh; CI của PR #81 xanh (ruff, pyright, pytest gồm thanh an toàn S1 và 21 ca, phát lại S1 không đổi số); commit ee1a8cb, PR #81, chưa gộp

**Điểm dừng**: User Story 1 xong và chạy độc lập; đủ cho buổi 12/12.

## Phase 4: User Story 2 — Phiên âm tin thoại ngay trên máy, giữ âm thanh gốc [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: tin thoại tổng hợp thành bản phiên âm có độ tin cậy và phiếu hợp lệ, OFFLINE, giữ âm thanh, nghe lại được.

**Kiểm thử độc lập**: kiểm thử với `FakeAsrEngine` trên CI; diễn tập T050 với bộ nhận dạng thật trên laptop demo đã rút mạng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T011 [US2] [GĐ1] [Vai C] [~2h] Viết FakeAsrEngine trong kiểm thử và kiểm thử AC-F20-01 (đỏ): âm thanh tổng hợp sinh trong kiểm thử (không có giọng người); ra Transcript có độ tin cậy từng đoạn, phiếu hợp lệ, âm thanh lấy lại được từ kho bằng khóa; trên laptop demo, kiểm thử `@pytest.mark.asr` dùng đoạn có consent_ref của T025 — backend/tests/test_voice_intake.py — DoD: `test_offline_voice_note_yields_transcript_and_request` đỏ vì chưa có ingest_audio — Cập nhật 24/12 (Claude, Minh chưa rà): bộ nhận dạng giả trong `backend/tests/asr_tools.py` (âm thanh là nốt nhạc, không có giọng người); tin thoại ra bản phiên âm có độ tin cậy từng đoạn, phiếu hợp lệ, âm thanh lấy lại được; phần `@pytest.mark.asr` trên laptop demo thuộc T019, T050 — bằng chứng: backend/tests/test_voice_intake.py::test_offline_voice_note_yields_transcript_and_request
- [x] T012 [P] [US2] [GĐ1] [Vai C] [~1h] Kiểm thử AC-F20-08 (đỏ): chặn mọi kết nối socket; cùng âm thanh xử lý hai lần ra live rồi cached, nội dung giống hệt; đúng một TRANSCRIBE mỗi lần, payload chỉ có mã băm và số; Transcript từ chối đoạn chồng nhau — backend/tests/test_asr.py — DoD: `test_offline_no_network_live_then_cached`, `test_one_transcribe_entry_hash_only`, `test_transcript_rejects_overlapping_segments` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): cùng âm thanh ra live rồi cached mà bộ nhận dạng chỉ chạy một lần, không lần kết nối nào ra ngoài máy; mỗi tin một `TRANSCRIBE` chỉ có mã băm và số đo; phá thử 9 chỗ của bộ nhận dạng: 8 chỗ đỏ ngay, chỗ thứ 9 (lộ đường dẫn trên máy chủ) đỏ sau khi sửa kiểm thử — bằng chứng: `backend/tests/test_asr.py::test_offline_no_network_live_then_cached`, `backend/tests/test_asr.py::test_one_transcribe_entry_hash_only`
- [x] T013 [P] [US2] [GĐ1] [Vai B] [~1h] Kiểm thử AC-F20-09 (đỏ): tải lên trả 202; nghe lại 200 với truc_xa, chi_huy, 403 có lý do với doi_truong, quan_tri; chi tiết sự vụ có transcript theo đoạn và nhãn nguồn — backend/tests/test_api_audio.py — DoD: `test_audio_playback_roles` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): phần nghe lại đã xanh ở `backend/tests/test_api_audio.py::test_audio_playback_roles`; còn phần tải lên và bản phiên âm — Cập nhật 24/12 (Claude, Minh chưa rà): tải lên trả 202 kèm mã phiếu; nghe lại 200 với truc_xa, chi_huy, 403 có lý do với doi_truong, quan_tri; chi tiết sự vụ có bản phiên âm theo đoạn, nhãn live rồi cached, không có khóa hay mã băm; đội không thấy lời người gọi — bằng chứng: `backend/tests/test_api_audio.py::test_audio_playback_roles`, `backend/tests/test_api_audio.py::test_upload_gives_a_ticket_then_a_transcript`, `backend/tests/test_api_audio.py::test_transcript_is_hidden_from_a_team_and_from_a_bare_reader`
- [x] T014 [P] [US2] [GĐ1] [Vai C] [~1h] Kiểm thử AC-F20-10 (đỏ): bộ nhận dạng giả trả rỗng, ném lỗi, tệp quá cỡ; tin vẫn ghi nhận với văn bản giữ chỗ, âm thanh còn trong kho, sự vụ vào hàng "Cần người xem"; không trả 4xx trừ khi thiếu tệp — backend/tests/test_voice_intake.py — DoD: `test_unrecognised_voice_note_is_kept_for_review` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): bảy cách không nghe ra (rỗng, chỉ tiếng mưa, lỗi, quá dài, quá cỡ, chưa bật, hỏng mô hình) đều giữ âm thanh, vào hàng "Cần người xem" với lý do riêng và chờ người, không bị xếp mức thấp; tệp không phải âm thanh hay quá trần vẫn có mã phiếu — bằng chứng: `backend/tests/test_voice_intake.py::test_unrecognised_voice_note_is_kept_for_review`, `backend/tests/test_api_audio.py::test_unusable_upload_is_still_recorded`, `backend/tests/test_api_audio.py::test_missing_audio_is_the_only_refusal`
- [x] T015 [P] [US2] [GĐ1] [Vai C] [~1h] Kiểm thử AC-F20-11 (đỏ): cùng bản phiên âm "nước lên tới cổ rồi" với độ tin cậy 0,95 và 0,3 cho cùng mức P1 và cùng luật tính mạng; bản 0,3 có cờ hazard và độ chắc của phiếu không lớn hơn 0,3 — backend/tests/test_voice_intake.py — DoD: `test_low_asr_confidence_keeps_life_rule_and_p1` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): 0,95 và 0,3 cho cùng P1, cùng luật tính mạng; bản 0,3 có cờ hazard, độ chắc không quá 0,3 và `EXTRACT` ghi `capped_by_transcript`; ca thường nghe không rõ chỉ có thể sang chờ người duyệt — bằng chứng: `backend/tests/test_voice_intake.py::test_low_asr_confidence_keeps_life_rule_and_p1`
- [x] T016 [P] [US2] [GĐ1] [Vai C] [~2h] Viết ca văn bản AC-F20-12 (tin miền Trung tên cũ, "tám mươi tuổi"), AC-F20-13 (S1-0030, S1-0046, biến thể đáp "Có, ông nhà tui bị thương chảy máu") và ca S1-0043 đã bỏ mô tả người nói (chỉ còn "cứu bà với", "chân bà yếu", mong người già và P1; bản sửa luật thuộc F07) cùng kiểm thử nạp tệp ca; đăng ký tệp vào bảng khai của F24 — eval/cases/ban-ghi-cuoc-goi.yaml, backend/tests/test_voice_intake.py — DoD: `test_call_transcript_cases` chạy mọi ca; ca S1-0030, S1-0046 và ca S1-0043 không mô tả người nói đỏ, ca S1-0043 báo cho người phụ trách F07; SĐT chỉ 0900000xxx — Cập nhật 24/12 (Claude, Minh chưa rà): mười ca chạy trọn luồng tiếp nhận; S1-0030, S1-0046 và S1-0043 bỏ mô tả đã xanh sẵn nhờ các luật thêm từ 17/12, các ca đáp gọn "Dạ có", "Chưa", "Dạ không" đỏ trước T020; ca tin thoại người già tự xưng "bà" đang hỏng, ghi `known_defect` chủ F07 — bằng chứng: eval/cases/ban-ghi-cuoc-goi.yaml, `backend/tests/test_voice_intake.py::test_call_transcript_cases`
- [x] T017 [P] [US2] [GĐ1] [Vai D] [~1h] Kiểm thử giao diện AC-F20-09 (đỏ): khối bản phiên âm theo đoạn, nhãn live hoặc cached, nút nghe với truc_xa, thông báo từ chối với doi_truong — web/e2e/voice-intake.spec.ts — DoD: `voice-intake.spec.ts` đỏ trên giao diện hiện tại — bằng chứng: `web/e2e/voice-intake.spec.ts`

### Cài đặt

- [x] T018 [US2] [GĐ1] [Vai C] [~2h] Thêm Transcript, TranscriptSegment, RereadFlag và validator theo data-model.md mục 2 — backend/src/cuunan/domain/models.py — DoD: `test_transcript_rejects_overlapping_segments` xanh; pyright 0 lỗi — Cập nhật 24/12 (Claude, Minh chưa rà): ba lớp có kiểm nghĩa; bản phiên âm không sửa được và đọc lại đúng từ JSON; phá thử 6 luật kiểm thì kiểm thử đỏ cả 6 — bằng chứng: backend/tests/test_asr.py::test_transcript_rejects_overlapping_segments, `backend/tests/test_asr.py::test_transcript_rejects_wrong_meaning`
- [ ] T019 [US2] [GĐ1] [Vai C] [~4h] Viết AsrEngine, FasterWhisperEngine (tham số ở research.md R5, nạp từ asr_model_dir, HF_HUB_OFFLINE), bộ đệm theo mã băm âm thanh; thêm extra asr vào pyproject — backend/src/cuunan/extraction/asr.py, backend/pyproject.toml — DoD: T012 xanh với bộ giả; kiểm thử `@pytest.mark.asr` ra bản phiên âm cho 3 đoạn trên laptop demo — Cập nhật 24/12 (Claude, Minh chưa rà): `AsrEngine`, `FasterWhisperEngine` và bộ đệm đã có, T012 xanh; `faster-whisper` chưa thêm vào phụ thuộc vì chờ rà giấy phép (T049), lượt chạy thật trên laptop chờ mô hình (T026) và đoạn ghi âm (T025) — Cập nhật 30/12 (Claude, chờ người rà): thêm `backend/tests/test_asr_real.py` (`@pytest.mark.asr`, mặc định bỏ qua); ca âm thanh tổng hợp đạt với gói thật và mô hình thử `tiny`, ca 3 đoạn tự chạy khi có bản ghi có đồng ý (T025) — Cập nhật 31/12 (Claude, chờ người rà): thêm extra `asr` (faster-whisper 1.2.1), loại `av` vì kèm mã GPL, tự giải mã ở `backend/src/cuunan/extraction/audio_decode.py`; đường chạy thật đạt với 7 dạng tệp tổng hợp. Còn mở vì DoD cần 3 đoạn có đồng ý (T025) trên laptop demo
- [x] T020 [US2] [GĐ1] [Vai C] [~2h] Đọc theo lượt lời TĐV và NG: câu hỏi của tổng đài viên chỉ tính khi người gọi xác nhận (research.md R10) — backend/src/cuunan/extraction/transcript.py — DoD: ca S1-0030, S1-0046 của T016 xanh; T005, T006 vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): câu hỏi có/không của tổng đài viên chỉ giữ khi người gọi xác nhận; trên 77 tin S1 chỉ đổi cờ kêu cứu của S1-0046 và S1-0061 (chữ "cấp cứu", "sơ cứu" của tổng đài viên); phá thử 5 chỗ đều đỏ — bằng chứng: backend/src/cuunan/extraction/transcript.py `read_turns`, `backend/tests/test_voice_intake.py::test_operator_question_counts_only_when_confirmed`, `backend/tests/test_voice_intake.py::test_good_news_in_a_question_needs_a_full_yes`
- [x] T021 [US2] [GĐ1] [Vai B] [~3h] Viết CommandCenter.ingest_audio: băm, cất âm thanh, nhận dạng ngoài store.lock, đổi số đọc bằng lời rồi che số, văn bản giữ chỗ, TRANSCRIBE; chặn trên độ chắc ở step_extract — backend/src/cuunan/service/center.py — DoD: T011, T014, T015 xanh; `backend/tests/test_center_flow.py` vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): phiên âm chạy ngoài khóa kho, ở làn riêng của hàng chờ nên không giữ tin chữ; phần chính nằm ở `backend/src/cuunan/service/voice.py`, `center.py` chỉ có lời gọi mỏng; `test_center_flow.py` 91 ca vẫn xanh; phá thử 12 chỗ đều đỏ — bằng chứng: backend/src/cuunan/service/voice.py `VoiceService.transcribe`, `backend/tests/test_voice_intake.py::test_slow_transcription_does_not_hold_back_a_written_message`, `backend/tests/test_voice_intake.py::test_voice_note_left_by_a_crash_is_transcribed_after_restart`
- [x] T022 [US2] [GĐ1] [Vai B] [~2h] Thêm POST /api/messages/audio, GET âm thanh có kiểm vai, phần asr của /health; thêm python-multipart — backend/src/cuunan/api/main.py — DoD: T013 xanh; `pnpm gen:api` sinh kiểu mới không lỗi — Cập nhật 24/12 (Claude, Minh chưa rà): điểm nghe lại đã có ở `backend/src/cuunan/api/routes_voice.py`; còn điểm tải lên và phần `asr` của `/health` — Cập nhật 24/12 (Claude, Minh chưa rà): âm thanh là thân yêu cầu thô nên không cần python-multipart; `/health` có phần `asr` nói thiếu gì, không lộ đường dẫn; còn mở vì chưa chạy `pnpm gen:api` (lượt này không đụng web), làm cùng T024 — bằng chứng: backend/src/cuunan/api/routes_voice.py `post_voice`, `backend/tests/test_api_audio.py::test_engine_missing_is_calm_and_keeps_the_note`, `backend/tests/test_api_audio.py::test_browser_recording_is_accepted_by_its_declared_type` — Cập nhật 24/12 (Claude, Minh chưa rà): kiểu TypeScript đã sinh lại, có `/api/messages/audio` — bằng chứng: web/src/lib/api/schema.d.ts, `backend/tests/test_api_audio.py::test_upload_gives_a_ticket_then_a_transcript`
- [x] T023 [US2] [GĐ1] [Vai B] [~1h] Thêm requests[].transcript và requests[].reread vào chi tiết sự vụ; MemoryStore.transcripts và reread_flags — backend/src/cuunan/service/views.py, backend/src/cuunan/store/memory.py — DoD: phần chi tiết sự vụ của T013 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): `requests[].transcript` và `requests[].reread` do `VoiceService.decorate` thêm, chỉ cho vai được đọc văn bản tin — bằng chứng: backend/src/cuunan/service/voice.py `decorate`, `backend/tests/test_api_audio.py::test_upload_gives_a_ticket_then_a_transcript`, `backend/tests/store/test_store_contract.py::test_transcript_and_reread_flags_survive`
- [x] T024 [US2] [GĐ1] [Vai D] [~3h] Khối bản phiên âm theo đoạn, nhãn nguồn, trình nghe tải âm thanh bằng header vai; chuỗi tiếng Việt có dấu trong vocab — web/src/components/console/incident-detail.tsx, web/src/lib/vocab.ts — DoD: T017 xanh; `pnpm lint && pnpm typecheck` 0 lỗi — bằng chứng: `web/e2e/voice-intake.spec.ts`
- [ ] T025 [US2] [GĐ1] [Vai E] [~2h] Viết 10 kịch bản tin thoại tổng hợp (giọng miền Trung, tên đơn vị cũ, số bằng chữ, tiếng mưa), ghi 3 đến 5 đoạn demo có đồng ý, để âm thanh ngoài kho mã, ghi mã băm — eval/asr/manifest.yaml — DoD: mỗi dòng demo có sha256 và consent_ref; không tệp âm thanh nào trong kho mã — Cập nhật 30/12 (Claude, chờ người rà): 10 kịch bản KB-01 đến KB-10 và mức tiếng mưa nằm trong `demo_scripts`; `eval/asr/mix_noise.py` trộn tiếng nền; `clips` còn trống vì chưa có người đọc và bản ký đồng ý
- [ ] T026 [US2] [GĐ1] [Vai C] [~2h] Chọn và ghim mô hình trên laptop demo, làm nóng bộ đệm cho đoạn demo, thêm asr_engine, asr_model_dir, asr_cache_path vào Settings và env.example — backend/src/cuunan/config.py — DoD: bước 1 đến 3 của diễn tập T050 đạt; `/health` hiện đúng model_version — Cập nhật 24/12 (Claude, Minh chưa rà): phần Settings và env.example đã xong; còn chọn mô hình và làm nóng bộ đệm trên máy thật — Cập nhật 30/12 (Claude, chờ người rà): thêm lệnh kiểm `python -m cuunan.ops.asr_check`; `/health` báo ngay khi thư mục mô hình thiếu tệp. Danh sách trọng số cần tải ở quickstart.md mục 2

**Điểm dừng**: User Story 2 chạy độc lập trên laptop demo đã rút mạng.

## Phase 5: User Story 3 — Cờ "đọc lại" cho trường quan trọng nghe không chắc [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: trường quan trọng nghe không chắc có cờ, hiện giá trị nghe được, gỡ cờ chỉ bằng thao tác của người.

**Kiểm thử độc lập**: bản phiên âm có độ tin cậy định sẵn và bản ghi văn bản S1, không cần bộ nhận dạng thật.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T027 [P] [US3] [GĐ1] [Vai C] [~1h] Kiểm thử AC-F20-03 và AC-F20-14 (đỏ): số người trong đoạn độ tin cậy thấp có cờ low_confidence; S1-0022 có cờ self_correction với heard 5 và 6, chosen 6; mức ưu tiên giống hệt khi không có cờ — backend/tests/test_reread.py — DoD: `test_low_confidence_people_count_is_flagged`, `test_self_correction_shows_both_values`, `test_flag_never_changes_priority` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đỏ khi chưa có `reread.py`; thêm ca cụm bị cắt giữa hai đoạn, năm cách tự sửa, hai số người khác nhau, tin gõ chữ không có cờ — bằng chứng: backend/tests/test_reread.py::test_low_confidence_people_count_is_flagged, `backend/tests/test_reread.py::test_self_correction_shows_both_values`, `backend/tests/test_reread.py::test_flag_never_changes_priority`
- [x] T028 [P] [US3] [GĐ1] [Vai C] [~1h] Kiểm thử AC-F20-15 (đỏ): S1-0026 có cờ vị trí noise_adjacent, không xã nào được đoán, sự vụ P1 và NEED_INFO, chi tiết sự vụ có 4 câu hỏi gọi lại — backend/tests/test_reread.py — DoD: `test_noisy_location_flagged_not_guessed` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đỏ khi chi tiết sự vụ chưa có cờ và câu hỏi; bốn câu hỏi gọi lại hiện khi cờ vị trí còn mở, vai không được đọc tin thì không thấy cờ — bằng chứng: backend/tests/test_reread.py::test_noisy_location_flagged_not_guessed
- [x] T029 [P] [US3] [GĐ1] [Vai B] [~1h] Kiểm thử AC-F20-16 (đỏ): xác nhận có lý do hoặc sửa qua thao tác sửa trường của F13 thì cờ đổi trạng thái, nhật ký có EDIT_FIELDS, bản phiên âm và âm thanh không đổi; sửa làm thấp mức sự vụ P1 bị POL-001 chặn khi thiếu lý do — backend/tests/test_reread.py — DoD: `test_reread_flag_cleared_only_by_human_edit` đỏ; ghi rõ phụ thuộc thao tác sửa trường của F13 — Cập nhật 24/12 (Claude, Minh chưa rà): xác nhận có lý do ghi `EDIT_FIELDS` với `from` bằng `to`; sửa trường hay ghim vị trí cũng gỡ cờ; thiếu lý do, sai vai hay không có cờ mở thì từ chối; bỏ nguy hiểm nghe nhầm không tự hạ P1; phá thử 6 chỗ đều đỏ — bằng chứng: `backend/tests/test_reread.py::test_reread_flag_cleared_only_by_human_edit`, `backend/tests/test_reread.py::test_removing_the_heard_danger_does_not_lower_p1`, `backend/tests/test_reread.py::test_a_field_without_an_open_flag_cannot_be_confirmed`
- [x] T030 [P] [US3] [GĐ1] [Vai D] [~1h] Kiểm thử giao diện AC-F20-03: chip "Đọc lại", hai giá trị "5 → 6 (người gọi tự sửa)", 4 câu hỏi gọi lại — web/e2e/voice-intake.spec.ts — DoD: phần chip của `voice-intake.spec.ts` đỏ — bằng chứng: `web/e2e/voice-intake.spec.ts`

### Cài đặt

- [x] T031 [US3] [GĐ1] [Vai C] [~3h] Viết luật gắn cờ theo data-model.md mục 2.3 cho bản phiên âm và bản ghi văn bản — backend/src/cuunan/extraction/reread.py — DoD: T027, T028 xanh; không có lời gọi nào từ triage tới reread — Cập nhật 24/12 (Claude, Minh chưa rà): bốn luật chạy cho bản phiên âm và bản ghi văn bản, cờ lưu ở `MemoryStore.reread_flags` và kho bền; gắn cờ lỗi không làm mất tin; `triage/` không nhắc tới cờ — bằng chứng: backend/src/cuunan/extraction/reread.py, `backend/tests/test_reread.py::test_triage_never_reads_flags`, `backend/tests/store/test_store_contract.py::test_transcript_and_reread_flags_survive`
- [x] T032 [US3] [GĐ1] [Vai B] [~2h] Nối cờ vào luồng tiếp nhận và chi tiết sự vụ; đổi trạng thái cờ khi có EDIT_FIELDS của F13; thêm callback_questions — backend/src/cuunan/service/center.py — DoD: T029 xanh khi thao tác của F13 đã có — Cập nhật 24/12 (Claude, Minh chưa rà): thêm `confirmed` vào thao tác sửa trường của F13; cờ đã xử lý giữ nguyên khi chạy lại tin — bằng chứng: backend/src/cuunan/service/fields.py `edit`, backend/src/cuunan/service/voice.py `settle_flags`, `backend/tests/test_reread.py::test_pinning_the_location_settles_its_flag`, `backend/tests/test_reread.py::test_settled_flags_survive_a_rerun`
- [x] T033 [US3] [GĐ1] [Vai D] [~2h] Chip "Đọc lại", giá trị nghe được, 4 câu hỏi gọi lại trên bàn trực — web/src/components/console/incident-detail.tsx — DoD: T030 xanh — Cập nhật 30/12 (Claude, chờ người rà): thêm phần xác nhận đúng giá trị vào form "Sửa thông tin", trước đó màn hình chỉ gỡ được cờ bằng cách sửa giá trị (AC-F20-16) — bằng chứng: `web/e2e/voice-intake.spec.ts`, `web/e2e/voice-reread.spec.ts`

**Điểm dừng**: User Story 3 chạy độc lập trên bản ghi văn bản S1.

## Phase 6: User Story 4 — Đo lỗi nhận dạng theo giọng Bắc, Trung, Nam [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: báo cáo WER theo giọng, lỗi trường quan trọng, khoảng tin cậy, trên tập có đồng ý đã đóng băng.

**Kiểm thử độc lập**: bộ tính chạy trên tập đồ chơi 6 đoạn trong kiểm thử.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T034 [P] [US4] [GĐ1] [Vai C] [~1.5h] Kiểm thử bộ tính (đỏ): tập đồ chơi 6 đoạn cho WER đúng số tính tay theo giọng, không có cột mục tiêu; đoạn thiếu đồng ý bị loại và được đếm; lệch mã băm thì từ chối; trùng người đọc giữa hai phần thì dừng; khoảng tin cậy và lỗi trường quan trọng tất định theo hạt giống — backend/tests/test_asr_eval.py — DoD: `test_wer_reported_per_accent_without_target`, `test_missing_consent_excluded_and_counted`, `test_hash_mismatch_refuses_result`, `test_critical_field_error_and_ci` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): sáu đoạn đồ chơi khớp số tính tay (Bắc 1/10, Trung 3/8, Nam 4/8); thêm ca bảng khai bị sửa sau khi đóng băng, phần kiểm chạy ngoài chế độ ra kết quả, số người nằm trong số khác; phá thử 9 chỗ của bộ tính thì kiểm thử đỏ cả 9 — bằng chứng: backend/tests/test_asr_eval.py::test_wer_reported_per_accent_without_target, `backend/tests/test_asr_eval.py::test_missing_consent_excluded_and_counted`, `backend/tests/test_asr_eval.py::test_hash_mismatch_refuses_result`, `backend/tests/test_asr_eval.py::test_critical_field_error_and_ci`

### Cài đặt

- [ ] T035 [US4] [GĐ1] [Vai A] [~2h] Soạn mẫu văn bản đồng ý (mục đích, phạm vi công bố, hạn lưu, cách rút đồng ý) và quy trình giữ bản ký ngoài kho mã — eval/asr/DONG-Y.md — DoD: Vai A duyệt qua PR; không có tên thật trong kho mã — Cập nhật 30/12 (Claude, chờ Vai A duyệt): đã có bản nháp `eval/asr/DONG-Y.md`; còn điền hạn lưu (T047), người liên hệ và quyết giới hạn tuổi
- [x] T036 [US4] [GĐ1] [Vai E] [~4h] Viết 30 kịch bản cuộc gọi tổng hợp có tên đơn vị cũ, số bằng chữ, người gọi tự sửa, từ chỉ nguy hiểm; đánh dấu trường quan trọng — eval/asr/manifest.yaml — DoD: 30 script_id, mỗi kịch bản có critical; SĐT chỉ 0900000xxx — Cập nhật 24/12 (Claude, Minh chưa rà): 30 kịch bản, mỗi giọng 10, mỗi bài 65 đến 79 từ; Claude viết, chờ người rà lời đọc trước khi ghi âm; `clips` còn trống — bằng chứng: eval/asr/manifest.yaml, `backend/tests/test_asr_eval.py::test_scripts_are_synthetic_and_complete`
- [ ] T037 [US4] [GĐ1] [Vai E] [~4h] Ghi âm giọng Bắc và giọng Nam, mỗi giọng ít nhất 3 người đọc có đồng ý, trộn tiếng mưa, gió, máy nổ cho một phần — eval/asr/manifest.yaml — DoD: ít nhất 34 dòng có sha256, consent_ref, noise, snr_db, split chia theo người đọc
- [ ] T038 [US4] [GĐ1] [Vai E] [~3h] Ghi âm giọng Trung, ít nhất 3 người đọc có đồng ý, trộn nhiễu cho một phần — eval/asr/manifest.yaml — DoD: tổng 50 đến 100 dòng; mỗi giọng ít nhất 16 đoạn
- [ ] T051 [US4] [GĐ1] [Vai E] [~4h] Chép chuẩn lượt một cho toàn tập — eval/asr/manifest.yaml — DoD: mọi dòng có reference lượt một
- [ ] T052 [US4] [GĐ1] [Vai C] [~4h] Chép chuẩn lượt hai độc lập, đối chiếu và thống nhất với lượt một, ghi số chỗ khác nhau — eval/asr/manifest.yaml — DoD: mọi dòng có reference đã thống nhất; tỉ lệ chỗ khác giữa hai lượt ghi trong KET-QUA
- [x] T039 [US4] [GĐ1] [Vai C] [~3h] Viết bộ tính theo research.md R9 và contracts/asr-eval-set.md mục 3 bằng thư viện chuẩn, chỉ đọc bảng khai bằng PyYAML đã có trong nhóm dev của backend — eval/asr/wer.py — DoD: T034 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): chỉ dùng thư viện chuẩn và PyYAML; không gọi mô hình, đọc bản nhận dạng ghi sẵn qua `--hyp`; chưa có số đo thật vì chưa có đoạn ghi âm — bằng chứng: eval/asr/wer.py, backend/tests/test_asr_eval.py
- [ ] T040 [US4] [GĐ1] [Vai C] [~3h] Chọn bộ nhận dạng và ngưỡng trên phần chon, đóng băng mã băm vào sổ của F24, chạy phần kiem đúng một lần, viết báo cáo — eval/asr/KET-QUA.md — DoD: bảng ba giọng có N, WER, lỗi trường quan trọng, khoảng tin cậy, 3 ca sai, dòng "chưa đại diện"; Vai A duyệt trước khi lên slide

**Điểm dừng**: User Story 4 có báo cáo đã duyệt.

## Phase 7: User Story 5 — Giọng nói là dữ liệu cá nhân [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: âm thanh chỉ ở kho dữ liệu cá nhân, nhật ký chỉ mã băm, số đọc bằng lời được che, xóa theo hạn có ghi lại.

**Kiểm thử độc lập**: bộ nhận dạng giả, bản phiên âm tổng hợp, máy khách mô hình đám mây giả bắt nội dung gửi đi.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T041 [P] [US5] [GĐ1] [Vai B] [~1h] Kiểm thử AC-F20-19 (đỏ): sau xử lý, nhật ký không có văn bản phiên âm hay byte âm thanh; kho âm thanh có bản ghi; chi tiết sự vụ không lộ khóa âm thanh; ở ONLINE với máy khách đám mây giả, nội dung gửi đi chỉ là bản phiên âm đã che và POL-003 được hỏi; tin không mang dấu tổng hợp thì không có lời gọi đám mây nào (FR-017) — backend/tests/test_voice_privacy.py — DoD: `test_audio_never_in_ledger_or_outbound` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): phần nhật ký và chi tiết sự vụ đã xanh; còn phần gửi ra mô hình đám mây, chờ bước phiên âm (T021) — Cập nhật 24/12 (Claude, Minh chưa rà): ONLINE với mô hình đám mây giả: chỉ bản phiên âm đã che số và tên đi ra, đúng văn bản POL-003 đã kiểm; dữ liệu không khai báo tổng hợp thì không có lời gọi nào ở bước trích xuất và bước phân xử cặp tin; văn bản giữ chỗ không gửi cho mô hình nào; phá thử 5 chỗ đều đỏ — bằng chứng: `backend/tests/test_voice_privacy.py::test_audio_never_in_ledger_or_outbound`, `backend/tests/test_voice_privacy.py::test_only_the_masked_transcript_may_leave_online`, `backend/tests/test_voice_privacy.py::test_real_voice_never_reaches_a_cloud_model`, `backend/tests/test_voice_privacy.py::test_real_voice_is_not_judged_by_a_cloud_model`
- [x] T042 [P] [US5] [GĐ1] [Vai C] [~0.5h] Kiểm thử AC-F20-20 (đỏ): "không chín không không không không không bốn năm sáu" thành 0900000456 trong kho và "[SĐT]" trong văn bản; "ba người", tọa độ, giờ không bị đổi — backend/tests/test_spoken_numbers.py — DoD: `test_spoken_phone_is_masked` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đỏ khi chưa có `spoken_numbers.py`; thêm ca đọc ngắt nhịp, lẫn chữ và số, mã nước, số máy bàn, số người đứng sát số điện thoại — bằng chứng: backend/tests/test_spoken_numbers.py::test_spoken_phone_is_masked
- [x] T043 [P] [US5] [GĐ1] [Vai B] [~1h] Kiểm thử AC-F20-21 (đỏ): quan_tri xóa có lý do thì âm thanh mất, đúng một AUDIO_PURGED, nghe lại trả 410, bản phiên âm còn; vai khác 403 — backend/tests/test_voice_privacy.py — DoD: `test_purge_requires_quan_tri_and_reason` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): thêm hai luật: xóa vì hết hạn lưu chỉ được khi đã quá 30 ngày sau khi đóng sự vụ, và bản ghi âm dùng chung với vụ còn mở thì giữ — bằng chứng: `backend/tests/test_voice_privacy.py::test_purge_requires_quan_tri_and_reason`, `backend/tests/test_voice_privacy.py::test_purge_survives_restart`

### Cài đặt

- [x] T044 [US5] [GĐ1] [Vai B] [~3h] Viết AudioVault (khóa pii://audio, hạn xóa) và thêm pii.audio, report.transcript vào lược đồ — backend/src/cuunan/store/audio.py, infra/db/schema.sql — DoD: T041 xanh; `backend/tests/test_schema_sql.py` xanh — Cập nhật 24/12 (Claude, Minh chưa rà): kho có bản bền trên đĩa, lược đồ đã có `pii.audio` và `report.transcript`; chờ T041 xanh trọn — Cập nhật 24/12 (Claude, Minh chưa rà): kho âm thanh, hạn xóa và lược đồ đã có; xóa âm thanh xóa luôn bản phiên âm chưa che trong bộ đệm; lệnh đặt lại demo xóa hẳn tin thoại thay vì cất vào kho lưu trữ — bằng chứng: backend/src/cuunan/store/audio.py, infra/db/schema.sql, `backend/tests/test_api_audio.py::test_purged_audio_is_marked_unavailable`, `backend/tests/test_reset_state.py::test_reset_deletes_the_phone_vault_and_archives_the_rest`
- [x] T045 [US5] [GĐ1] [Vai C] [~2h] Viết bước đổi dãy số đọc bằng lời thành chữ số, gọi ngay trước redact_phones trong ingest_audio; báo người phụ trách F06 — backend/src/cuunan/nlp/spoken_numbers.py — DoD: T042 xanh; `backend/tests/test_normalize.py` vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): đổi số đọc bằng lời ngay trước bước che, cả khi bộ nhận dạng cắt số làm nhiều đoạn; người trực vẫn gọi lại được qua khóa liên lạc; F06 đã có luật đổi số ở `spoken_numbers.py` — bằng chứng: `backend/tests/test_voice_intake.py::test_spoken_phone_is_masked_everywhere`, `backend/tests/test_spoken_numbers.py::test_spoken_phone_is_masked`
- [x] T046 [US5] [GĐ1] [Vai B] [~2h] Thêm POST purge chỉ cho quan_tri, bản ghi AUDIO_PURGED, danh sách âm thanh quá purge_after — backend/src/cuunan/api/main.py — DoD: T043 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): mã ở `backend/src/cuunan/service/voice.py` và `backend/src/cuunan/api/routes_voice.py`; danh sách quá hạn ở `GET /api/audio/overdue` — bằng chứng: `backend/tests/test_voice_privacy.py::test_overdue_counts_from_closing_not_from_receiving`, `backend/tests/test_voice_privacy.py::test_same_recording_in_an_open_incident_is_kept`
- [ ] T047 [US5] [GĐ1] [Vai A] [~1h] Quyết thời hạn lưu âm thanh và căn cứ xử lý cho tập đánh giá và cho bản demo — specs/020-voice-intake/research.md — DoD: mục R8 ghi quyết định, ngày và người quyết

**Điểm dừng**: User Story 5 xong; chạy lại T041 sau mọi thay đổi ở luồng tiếp nhận.

## Phase 8: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T009 [GĐ0] [Vai C] [~0.5h] Khai báo AI cho phần GĐ0 của F20 (spec nháp có AI hỗ trợ, hàm bỏ chú thích, kiểm thử) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: một dòng mới có ngày, phạm vi, người rà — Cập nhật 23/12 (Claude, Minh chưa rà): dòng F20 ở mục 2.1 nêu hàm bỏ chú thích và kiểm thử T004–T007 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T010 [GĐ0] [Vai E] [~0.5h] Chạy quickstart mục 1 trên laptop demo đã rút mạng — specs/020-voice-intake/quickstart.md — DoD: pytest xanh, cuunan-replay không lỗi và p1_recall không giảm, check_scenario không lỗi. Ghi mức của sự vụ S1-0046 theo kết quả phát lại và cảnh báo người điều khiển demo nếu tái hiện P1 giả. Cập nhật 11/12 (Hiếu Nguyễn), đã kiểm AC-F20-04 đến AC-F20-07 trên PR #81 (`ee1a8cb`): 7/7 ca F20 đạt, bộ kiểm backend đạt 1.133 ca và có 3 xfail sẵn. S1-0046 là P3 ở cả `1914888` và `ee1a8cb`. Xem [bằng chứng chạy](./quickstart.md#kết-quả-kiểm-chứng-ngày-11122026). Còn lượt diễn tập rút mạng thật. Cập nhật 30/12: chạy lại trên máy phát triển ở OFFLINE, máy vẫn nối mạng: backend 0 lỗi, `p1_recall` 1,0 không giảm, S1-0046 là P3. Vẫn chờ lượt rút mạng thật trên máy thi. Xem [kết quả](./quickstart.md#kết-quả-chạy-lại-ngày-30122026).
- [x] T048 [GĐ1] [Vai C] [~0.5h] Khai báo AI cho GĐ1: bộ nhận dạng, trọng số, giấy phép, cách dùng — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: mục "Phụ thuộc" có đủ các gói ở plan.md CC-09 — Cập nhật 31/12 (Claude, chờ người rà): mục 4 và 4.2 có đủ các gói và trọng số ứng viên ở CC-09, ghi rõ mục nào Vai A chưa duyệt; đổi theo quyết định T049 nếu cần — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md, backend/tests/test_khai_bao.py
- [ ] T049 [GĐ1] [Vai A] [~1h] Chạy kiểm giấy phép với extra asr; quyết các mục cần duyệt (`libx264`, `libx265` GPL và FFmpeg LGPL trong av, tqdm MPL) và ghi lý do — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: không gói bị cấm; các mục có quyết định của Vai A — Cập nhật 31/12 (Claude; **Vai A chưa quyết**): đã chạy kiểm trên mọi extra: 88 gói, 0 bị cấm. `av` bị loại nên không còn mục GPL; tqdm đã được Vai A duyệt 23/12. Còn ba việc cho Vai A: thư viện Intel và NVIDIA trong ctranslate2, FFmpeg LGPL chạy ngoài, ký 5 dòng ánh xạ và 1 ngoại lệ. Khuyến nghị và chứng cứ: `docs/HUIT-SSIIC-2026/claude-3-ket-qua.md` — Gói quyết định một trang cho Vai A (31/12, chưa duyệt): `docs/HUIT-SSIIC-2026/T049-goi-quyet-dinh.md`
- [ ] T050 [GĐ1] [Vai E] [~1h] Diễn tập quickstart mục 2 trên laptop demo đã rút mạng — specs/020-voice-intake/quickstart.md — DoD: đủ 6 bước đạt; ghi thời gian phiên âm đo được với nhãn [Đã đo: diễn tập T050]

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng việc mở: Vai C ~4h, Vai E ~0,5h (tổng ~4,5h). Thứ tự làm và thứ tự cắt: nếu trễ, cắt từ dưới lên (T007 sang GĐ1 trước,
rồi T006 chỉ giữ phần ba tin); không cắt T005 và T008 vì "cấp cứu y tế" sai sẽ hiện trên bảng bằng chứng của buổi 12/12.

- T009 · Vai C · ~0.5h · khai báo AI
- T010 · Vai E · ~0.5h · quickstart OFFLINE trên laptop demo

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12, theo báo cáo nâng cấp mục 10.2: ghi âm có đồng ý, luồng giọng nói):

- T035 · Vai A · ~2h · mẫu đồng ý
- T036 · Vai E · ~4h · 30 kịch bản cuộc gọi
- T037 · Vai E · ~4h · ghi giọng Bắc và Nam
- T038 · Vai E · ~3h · ghi giọng Trung
- T025 · Vai E · ~2h · đoạn demo có đồng ý
- T011 · Vai C · ~2h · kiểm thử luồng tin thoại (đỏ)
- T012 · Vai C · ~1h · kiểm thử OFFLINE, live rồi cached (đỏ)
- T014 · Vai C · ~1h · kiểm thử tin không nhận dạng được (đỏ)
- T015 · Vai C · ~1h · kiểm thử độ tin cậy thấp giữ P1 (đỏ)
- T018 · Vai C · ~2h · hợp đồng Transcript
- T019 · Vai C · ~4h · bộ nhận dạng và bộ đệm

Tuần 2 (20–26/12): nối vào hệ thống, cờ đọc lại, dữ liệu cá nhân.

- T013 · Vai B · ~1h · kiểm thử API nghe lại (đỏ)
- T041 · Vai B · ~1h · kiểm thử không lộ âm thanh (đỏ)
- T043 · Vai B · ~1h · kiểm thử xóa âm thanh (đỏ)
- T042 · Vai C · ~0.5h · kiểm thử số đọc bằng lời (đỏ)
- T044 · Vai B · ~3h · kho âm thanh và lược đồ
- T021 · Vai B · ~3h · ingest_audio
- T022 · Vai B · ~2h · API tải lên, nghe lại
- T023 · Vai B · ~1h · chi tiết sự vụ
- T046 · Vai B · ~2h · lệnh xóa
- T045 · Vai C · ~2h · đổi số đọc bằng lời
- T016 · Vai C · ~2h · ca văn bản bản ghi cuộc gọi, gồm ca S1-0043 không mô tả người nói
- T020 · Vai C · ~2h · đọc theo lượt lời
- T027 · Vai C · ~1h · kiểm thử cờ số người (đỏ)
- T028 · Vai C · ~1h · kiểm thử cờ vị trí (đỏ)
- T031 · Vai C · ~3h · luật gắn cờ
- T029 · Vai B · ~1h · kiểm thử gỡ cờ (đỏ)
- T032 · Vai B · ~2h · nối cờ và gỡ cờ
- T017 · Vai D · ~1h · kiểm thử giao diện bản phiên âm (đỏ)
- T030 · Vai D · ~1h · kiểm thử giao diện chip (đỏ)
- T024 · Vai D · ~3h · khối bản phiên âm và trình nghe
- T033 · Vai D · ~2h · chip "Đọc lại"
- T026 · Vai C · ~2h · ghim mô hình, làm nóng bộ đệm

Tuần 3 (27/12–2/1): đo.

- T051 · Vai E · ~4h · chép chuẩn lượt một
- T052 · Vai C · ~4h · chép chuẩn lượt hai và thống nhất
- T034 · Vai C · ~1.5h · kiểm thử bộ tính (đỏ)
- T039 · Vai C · ~3h · bộ tính WER
- T040 · Vai C · ~3h · chọn bộ nhận dạng, đóng băng, báo cáo
- T047 · Vai A · ~1h · thời hạn lưu và căn cứ xử lý

Tuần 4 (3–5/1, đóng băng mã 5/1):

- T048 · Vai C · ~0.5h · khai báo AI GĐ1
- T049 · Vai A · ~1h · giấy phép
- T050 · Vai E · ~1h · diễn tập OFFLINE

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F20-01 | `backend/tests/test_voice_intake.py::test_offline_voice_note_yields_transcript_and_request` | T011, T018, T019, T021 |
| AC-F20-02 | `backend/tests/test_asr_eval.py::test_wer_reported_per_accent_without_target` | T034, T036, T037, T038, T051, T052, T039, T040 |
| AC-F20-03 | `backend/tests/test_reread.py::test_low_confidence_people_count_is_flagged`; `web/e2e/voice-intake.spec.ts` | T027, T030, T031, T032, T033 |
| AC-F20-04 | `backend/tests/test_voice_intake.py::test_s1_call_transcripts_each_yield_one_request` | T004 |
| AC-F20-05 | `backend/tests/test_voice_intake.py::test_call_annotations_do_not_create_medical_emergency` | T005, T008 |
| AC-F20-06 | `backend/tests/test_voice_intake.py::test_annotation_strip_changes_only_two_s1_messages` | T006, T008 |
| AC-F20-07 | `backend/tests/test_voice_intake.py::test_later_call_transcript_never_lowers_p1` | T007 |
| AC-F20-08 | `backend/tests/test_asr.py::test_offline_no_network_live_then_cached` | T012, T019, T026 |
| AC-F20-09 | `backend/tests/test_api_audio.py::test_audio_playback_roles`; `web/e2e/voice-intake.spec.ts` | T013, T017, T022, T023, T024 |
| AC-F20-10 | `backend/tests/test_voice_intake.py::test_unrecognised_voice_note_is_kept_for_review` | T014, T021 |
| AC-F20-11 | `backend/tests/test_voice_intake.py::test_low_asr_confidence_keeps_life_rule_and_p1` | T015, T021 |
| AC-F20-12 | `eval/cases/ban-ghi-cuoc-goi.yaml#mien-trung-ten-cu`; `backend/tests/test_voice_intake.py::test_call_transcript_cases` | T016, T025 |
| AC-F20-13 | `eval/cases/ban-ghi-cuoc-goi.yaml#hoi-bi-thuong-dap-khong`; `backend/tests/test_voice_intake.py::test_call_transcript_cases` | T016, T020 |
| AC-F20-14 | `backend/tests/test_reread.py::test_self_correction_shows_both_values` | T027, T031, T033 |
| AC-F20-15 | `backend/tests/test_reread.py::test_noisy_location_flagged_not_guessed` | T028, T031, T033 |
| AC-F20-16 | `backend/tests/test_reread.py::test_reread_flag_cleared_only_by_human_edit` | T029, T032 |
| AC-F20-17 | `backend/tests/test_asr_eval.py::test_missing_consent_excluded_and_counted`; `backend/tests/test_asr_eval.py::test_hash_mismatch_refuses_result` | T034, T035, T040 |
| AC-F20-18 | `backend/tests/test_asr_eval.py::test_critical_field_error_and_ci` | T034, T039, T040 |
| AC-F20-19 | `backend/tests/test_voice_privacy.py::test_audio_never_in_ledger_or_outbound` | T041, T044 |
| AC-F20-20 | `backend/tests/test_spoken_numbers.py::test_spoken_phone_is_masked` | T042, T045 |
| AC-F20-21 | `backend/tests/test_voice_privacy.py::test_purge_requires_quan_tri_and_reason` | T043, T046 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- GĐ0: T004, T005, T006, T007 song song; T008 sau T005 và T006; T009, T010 cuối. T007 chỉ xanh khi bản sửa sàn P1 của F01 gộp; T010 so `p1_recall` trước và sau T008 vì T008 bỏ "cấp cứu y tế" giả đang giữ P1 cho sự vụ của S1-0008.
- GĐ1: T018 trước T019, T021; T019 trước T021, T026; T021 trước T022, T023, T032, T045; T031 trước T032; T044 trước T021 (kho
  âm thanh); T035 trước mọi buổi ghi âm (T025, T037, T038); T036 trước T037, T038; T051, T052 trước T040; T039 trước T040.
- Ngoài F20: T029, T032 chờ thao tác sửa trường của F13; T016 đăng ký tệp ca vào bảng khai do F24 tạo; T045 phối hợp với F06.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0, Vai C: viết T004, T005, T006, T007 trong cùng tệp kiểm thử (mỗi việc một hàm), rồi làm T008.
GĐ1 tuần 1: Vai E ghi âm (T037, T038) trong khi Vai C viết T011, T012, T018, T019.
GĐ1 tuần 2: Vai B làm T044, T021, T022 trong khi Vai C làm T031 và Vai D làm T024.
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0 chỉ làm User Story 1 (MVP cho 12/12): sửa lỗi gắn nhầm, khóa hành vi, kiểm thử hồi quy P1.
2. GĐ1 tuần 1 dựng luồng tin thoại với bộ nhận dạng giả trước, thật sau; ghi âm song song.
3. Cờ "đọc lại" và dữ liệu cá nhân ở tuần 2; đo WER ở tuần 3 khi bộ nhận dạng đã chốt; tuần 4 chỉ còn diễn tập và khai báo.

## Ghi chú (Notes)

- Không commit âm thanh, bản ký đồng ý hay bộ đệm phiên âm của dữ liệu thật vào kho mã.
- Mọi con số đo được (thời gian phiên âm, WER) chỉ ghi kèm nhãn [Đã đo: …] sau khi có kết quả thật; trước đó là [Mục tiêu].
- Bản sửa lỗi tự hạ P1 thuộc F01; F20 không sửa `backend/src/cuunan/service/center.py:322-366`.

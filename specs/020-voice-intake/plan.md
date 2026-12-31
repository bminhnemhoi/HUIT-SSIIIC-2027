# Kế hoạch triển khai (Implementation Plan): F20 — Đầu vào giọng nói tiếng Việt

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/020-voice-intake/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0007 (giấy phép,
`tools/check_licenses.py`); `docs/kien-truc/README.md` mục 2 (dòng `extraction/`); `AGENTS.md` mục 6 (dòng "Giọng nói
(Chung kết)")

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

## Tóm tắt (Summary)

GĐ0 không có âm thanh. 8 bản ghi cuộc gọi tổng hợp của S1 (`channel: hotline_transcript`) đã đi qua cổng tiếp nhận và bộ
quy tắc như tin chữ; việc của GĐ0 là (1) kiểm thử ghim luồng đó, (2) sửa lỗi chú thích của bản ghi làm bộ quy tắc gắn nhầm
"cấp cứu y tế" (chữ "ngắt" trong "(ngắt quãng)", "[Cuộc gọi bị ngắt …]" khớp mẫu `\b(ngat|bat tinh|co giat|lim)\b` ở
`backend/src/cuunan/extraction/rules.py:73`), bằng một hàm bỏ chú thích theo danh sách đóng trong tệp mới
`backend/src/cuunan/extraction/transcript.py`, gọi ở đầu `analyse`; (3) kiểm thử khóa hành vi cho các bản ghi còn lại và
75 tin chữ; (4) kiểm thử hồi quy lỗi tự hạ P1 qua đường bản ghi cuộc gọi (đánh `xfail(strict=True)` cho tới khi bản sửa
của F01 vào). Tổng việc GĐ0 khoảng 4,5 giờ, chủ yếu Vai C.

GĐ1 thêm bước nhận dạng giọng nói chạy cục bộ bằng faster-whisper (CTranslate2, int8 trên CPU), chọn giữa
whisper-large-v3-turbo (MIT) và PhoWhisper (BSD-3-Clause) bằng WER và lỗi trường quan trọng trên phần chọn của tập ghi
âm; hợp đồng `Transcript`, `TranscriptSegment`; `CommandCenter.ingest_audio` chạy nhận dạng ngoài khóa kho rồi gọi `ingest`
đã có; bản ghi nhật ký `TRANSCRIBE` chỉ chứa mã băm và số; kho âm thanh trong vùng PII có hạn xóa; cờ "đọc lại"; đổi dãy
số đọc bằng lời trước bước che số của F06; API tải lên và nghe lại; bộ tính WER theo giọng bằng thư viện chuẩn trong
`eval/asr/`. Mặc định `asr_engine="none"`: CI và máy thiếu bộ nhớ không tải mô hình; tin thoại khi đó vẫn được nhận với văn
bản giữ chỗ và vào hàng "Cần người xem".

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`, `eval/asr/`); TypeScript cho bàn trực `web/` (GĐ1:
khối bản phiên âm, chip "Đọc lại", trình nghe)

**Phụ thuộc chính (Primary Dependencies)**: GĐ0: chỉ thư viện chuẩn (`re`, `unicodedata`) và mã sẵn có. GĐ1: faster-whisper
(extra `asr`, kéo theo ctranslate2, onnxruntime, tokenizers, huggingface-hub, tqdm; `av` bị loại vì kèm mã GPL), numpy để giải mã
WAV, chương trình FFmpeg bản LGPL đặt ngoài (tùy chọn) để đọc tệp nén; Pydantic v2 cho `Transcript`; thư viện chuẩn (`hashlib`, `random`, `statistics`) cho bộ tính WER, đọc bảng khai bằng PyYAML đã có trong nhóm dev của `backend/pyproject.toml`, không thêm jiwer

**Lưu trữ (Storage)**: GĐ0: không đổi; bản ghi cuộc gọi là `RawMessage.text` trong `MemoryStore`
(`backend/src/cuunan/store/memory.py:25-36`). GĐ1: `MemoryStore.transcripts` (mới) theo `msg_id`; kho âm thanh
`AudioVault` (mới) tách khỏi kho sự vụ, khóa `pii://audio/<sha256[:16]>`; Postgres: bảng `pii.audio` (mới) cạnh
`pii.contact` (`infra/db/schema.sql:113-119`) và cột `report.transcript jsonb` (mới); bộ đệm phiên âm `JsonCache` riêng
(`asr_cache_path`), khóa `sha256(audio)|model|params_version`

**Kiểm thử (Testing)**: pytest `backend/tests/test_voice_intake.py` (mới), `backend/tests/test_asr.py` (mới),
`backend/tests/test_reread.py` (mới), `backend/tests/test_spoken_numbers.py` (mới), `backend/tests/test_voice_privacy.py`
(mới), `backend/tests/test_api_audio.py` (mới), `backend/tests/test_asr_eval.py` (mới); ca văn bản
`eval/cases/ban-ghi-cuoc-goi.yaml` (mới, GĐ1); Playwright `web/e2e/voice-intake.spec.ts` (mới, GĐ1). Mọi kiểm thử CI dùng
`FakeAsrEngine`; một kiểm thử đánh dấu `@pytest.mark.asr` chạy bộ nhận dạng thật, chỉ chạy trên laptop demo

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux, CPU; GPU nếu có thì dùng `float16`); CI
ubuntu-latest không tải trọng số mô hình

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` (F20 nằm ở `extraction/`, `nlp/`, `service/`,
`api/`) + bàn trực `web/` + bộ đánh giá `eval/asr/`

**Mục tiêu hiệu năng (Performance Goals)**: bỏ chú thích ≤ 1 ms mỗi tin trên S1 [Mục tiêu]; tin thoại 30 giây phiên âm xong
≤ 15 giây trên CPU laptop demo với int8, bộ nhớ đỉnh ≤ 3 GB [Mục tiêu]; lần hai cùng âm thanh trả `cached` ≤ 100 ms
[Mục tiêu]; cổng `POST /api/messages/audio` trả mã tin ngay, phiên âm chạy nền và không giữ `store.lock` [Mục tiêu]

**Ràng buộc (Constraints)**: OFFLINE mặc định (AG7), `HF_HUB_OFFLINE=1` khi chạy, mô hình nạp từ thư mục cục bộ; âm thanh
không rời máy ở mọi chế độ (AG6); nhật ký không chứa âm thanh hay văn bản (CC-08); độ tin cậy phiên âm không vào
`triage/scoring.py` (AG2, AG4); máy phát triển thiếu bộ nhớ nên không chạy mô hình thật trên đó

**Quy mô/Phạm vi (Scale/Scope)**: GĐ0: 8 bản ghi cuộc gọi trên 77 tin S1, 21 ca bộ ca tiếp nhận không đổi. GĐ1: tin thoại
≤ 120 giây, ≤ 10 MB [Mục tiêu]; tập đánh giá 50–100 đoạn, 3 giọng, chia phần chọn và phần kiểm theo người đọc; 10–15 ca văn
bản bản ghi cuộc gọi [Mục tiêu]

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/domain/enums.py:8-14` | `Channel`, có `HOTLINE` ("bản ghi/phiên âm cuộc gọi") và `REPLAY` | F04 đổi tin phát lại sang `REPLAY`; F20 không dựa vào kênh |
| `backend/src/cuunan/domain/models.py:60-77` | `RawMessage`; `attachments: list[str]` ở dòng 69 | GĐ1 dùng `attachments` để giữ khóa `pii://audio/…` |
| `backend/src/cuunan/domain/models.py:112-145` | `ExtractedRequest` có `extraction_confidence`, `source`, `model_version`, `missing_fields` | Không có độ tin cậy từng trường; GĐ1 chặn trên độ chắc bằng độ tin cậy phiên âm |
| `backend/src/cuunan/replay/scenario.py:13-20,29-35,73-82` | `CHANNEL_MAP`, `ScenarioMessage` (không có attachments) | Tin kịch bản không mang tệp; GĐ1 thêm `synthetic://audio/…` nếu trưởng nhóm duyệt |
| `backend/src/cuunan/replay/runner.py:82-87` | `_send` gọi `center.ingest` | Đường tiêm của 8 bản ghi |
| `backend/src/cuunan/service/center.py:203-249` | `ingest`: che số, lưu `RawMessage`, `MSG:RECEIVED`, gọi đồ thị tiếp nhận dưới `store.lock` | GĐ1 thêm `ingest_audio` gọi vào đây; nhận dạng chạy ngoài khóa |
| `backend/src/cuunan/service/center.py:252-272` | `step_extract`, bản ghi `EXTRACT` | Chỗ chặn trên độ chắc bằng độ tin cậy phiên âm (GĐ1) |
| `backend/src/cuunan/service/center.py:274-306` | `step_fuse`: không vị trí thì `NEED_INFO` | Giữ nguyên; cờ vị trí GĐ1 chỉ thêm thông tin |
| `backend/src/cuunan/service/center.py:322-366` | `_retriage` gán thẳng quyết định mới | Lỗi tự hạ P1; F01 sửa, F20 thêm kiểm thử hồi quy |
| `backend/src/cuunan/extraction/rules.py:66-74` | Mẫu `CAP_CUU_Y_TE` có `ngat` | Nguồn của lỗi gắn nhầm ở GĐ0 |
| `backend/src/cuunan/extraction/rules.py:223-226` | `_NEGATED` chỉ trong một cụm | Câu hỏi của tổng đài viên lọt qua (GĐ1 đọc theo lượt) |
| `backend/src/cuunan/extraction/rules.py:266-310` | `analyse`; `people_count = max(counts)` ở 288-293 | Một dòng gọi `strip_call_annotations` ở đầu hàm |
| `backend/src/cuunan/extraction/service.py:76-136,161-193` | `extract`, `_llm_fields`, khóa bộ đệm `(provider, model, text)` | Bản phiên âm đi vào đây như tin chữ; OFFLINE không gọi đám mây |
| `backend/src/cuunan/triage/scoring.py:75-111,190-268` | `LIFE_RULES`, `triage`, đường "chờ người duyệt" ở 218-235 | Không đổi; độ tin cậy phiên âm không vào đây |
| `backend/src/cuunan/nlp/normalize.py:14,107-139` | `_PHONE` chỉ chữ số; `PiiVault`, `redact_phones` | F06 sở hữu; F20 đổi số đọc bằng lời trước khi gọi |
| `backend/src/cuunan/service/views.py:50-67` | `requests[]` của chi tiết sự vụ | GĐ1 thêm `transcript` |
| `backend/src/cuunan/api/main.py:90-108,138-143,166-171` | `/health`, `POST /api/messages`, `GET /api/incidents/{id}` | GĐ1 thêm đường tải lên, nghe lại, xóa; `/health` thêm `asr` |
| `backend/src/cuunan/api/deps.py:27-37` | Vai lấy từ header (bản demo) | Kiểm vai cho nghe lại và xóa |
| `backend/src/cuunan/config.py:38,43,46,67` | `mode=OFFLINE`, `llm_cache_path`, `llm_provider=none`, ngưỡng 0,5 | Thêm `asr_engine`, `asr_model_dir`, `asr_cache_path`, `asr_reread_below` |
| `web/src/components/console/incident-detail.tsx:221-258` | Danh sách "Tin đã gộp" | GĐ1 thêm khối bản phiên âm, chip, trình nghe |
| `data/tools/check_scenario.py:72,268-275,337-340` | Kiểu tệp đính kèm có `audio`; tiền tố `synthetic://`; bản ghi tổng đài phải ghi "TỔNG HỢP" | Dùng lại cho kịch bản có tin thoại |
| `eval/cases/tiep-nhan.yaml:92-97` | Ca 16 bản ghi tổng đài | Không sửa (tập của F24) |

### Phụ thuộc mới và giấy phép (CC-09)

Tất cả là phụ thuộc GĐ1, nằm trong extra `asr` của `backend/pyproject.toml`. GĐ0 không thêm phụ thuộc. Rà lại 31/12/2026 bằng cách mở
từng bánh xe, không chỉ đọc thẻ gói; `tools/check_licenses.py` trên mọi extra: 88 gói, 0 bị cấm, 2 cần xem (certifi, tqdm, đã duyệt 23/12).

| Gói hoặc trọng số | Giấy phép | Dùng cho | Phân loại của `tools/check_licenses.py` |
|---|---|---|---|
| faster-whisper | MIT | Bộ nhận dạng chạy CTranslate2, có lọc khoảng lặng | ok |
| ctranslate2 | MIT; bánh xe Windows kèm `libiomp5md.dll`, oneMKL (Intel) và `cudnn64_9.dll` (NVIDIA cuDNN), giấy phép riêng | Chạy mô hình int8 trên CPU | công cụ báo ok vì chỉ đọc thẻ gói; **cần duyệt riêng, chờ Vai A** (T049) |
| ~~av (PyAV)~~ | Bánh xe kèm `libx264`, `libx265` (GPL) | **Không dùng.** Bị loại ở `exclude-dependencies`; `audio_decode.py` thay phần giải mã | không có trong tệp khóa |
| FFmpeg bản LGPL (chương trình riêng, tùy chọn) | LGPL-3.0 trở lên với bản dựng đã thử (BtbN n9.1 `lgpl-shared`) | Đọc aac, ogg, m4a, mp3, webm, flac, WAV nén; chạy ở tiến trình riêng, không nằm trong kho mã | ngoài phạm vi công cụ; **cần duyệt riêng, chờ Vai A** (T049). Mã từ chối bản có GPL hoặc nonfree |
| onnxruntime | MIT | Mô hình lọc khoảng lặng (Silero VAD, MIT) bên trong faster-whisper | ok |
| tokenizers, huggingface-hub | Apache-2.0 | Bộ tách từ; chỉ nạp từ thư mục cục bộ khi chạy | ok |
| tqdm | MPL-2.0 AND MIT | Phụ thuộc kéo theo, không dùng trực tiếp | cần duyệt riêng (MPL, không sửa mã); Vai A đã duyệt 23/12/2026 cho cả kho |
| numpy | BSD-3-Clause | Mảng âm thanh | ok (đã có gián tiếp) |
| Trọng số whisper-large-v3-turbo (bản đổi sang CTranslate2) | MIT | Ứng viên bộ nhận dạng | ok (không phải gói, ghi vào khai báo AI) |
| Trọng số PhoWhisper (small, medium hoặc large) | BSD-3-Clause | Ứng viên bộ nhận dạng tiếng Việt | ok; công cụ đổi định dạng chỉ dùng trên máy dev |

Loại khỏi danh sách ứng viên vì giấy phép phi thương mại hoặc không rõ (ghi chú phiên nghiên cứu ngày 10/12, kiểm lại thẻ
mô hình trước khi nhắc tới trên slide): ChunkFormer, Zipformer tiếng Việt bản cộng đồng, VietNote, wav2vec2 tiếng Việt 250 giờ.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.* Kết luận cho thiết kế trong plan này; các tệp và kiểm thử ghi
"(mới)" chưa tồn tại và được tạo bởi việc trong `specs/020-voice-intake/tasks.md`.

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F20 không gửi tin, không giao đội. Mã hiện tại vi phạm ở `_retriage` (`backend/src/cuunan/service/center.py:322-366` tự hạ P1); bản sửa thuộc F01 (hàm `keep_p1_floor` gọi trong `_retriage`, `specs/001-domain-state-machine/tasks.md`), F20 thêm T007. Hạ P1 chỉ là đề xuất chờ người (kiểm ở `backend/tests/test_voice_intake.py::test_later_call_transcript_never_lowers_p1` (mới)); xóa âm thanh chỉ `quan_tri` (`backend/tests/test_voice_privacy.py::test_purge_requires_quan_tri_and_reason` (mới)); gỡ cờ qua thao tác sửa trường của F13 |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `Transcript`, `TranscriptSegment` trong `backend/src/cuunan/domain/models.py` với validator thứ tự đoạn, độ tin cậy, nhãn nguồn (data-model.md mục 2); `backend/tests/test_asr.py::test_transcript_rejects_overlapping_segments` (mới) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F20 không tự chuyển trạng thái; `ingest_audio` gọi `ingest` đã có (`backend/src/cuunan/service/center.py:203-249`), đồ thị tiếp nhận lo chuyển trạng thái |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Độ tin cậy phiên âm không vào `backend/src/cuunan/triage/scoring.py`; `backend/tests/test_voice_intake.py::test_low_asr_confidence_keeps_life_rule_and_p1` (mới), `backend/tests/test_reread.py::test_flag_never_changes_priority` (mới) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | F20 không có tác dụng phụ ra ngoài hệ thống. Lời gọi mô hình đám mây với bản phiên âm đã che là của F07 (POL-003). Xóa âm thanh là việc nội bộ, kiểm vai và ghi nhật ký (CC-01, CC-06); bộ đệm theo mã băm âm thanh làm việc tải lại hai lần không sinh hai bản phiên âm khác nhau |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Một `TRANSCRIBE` mỗi lần phiên âm, một `EXTRACT` mỗi tin như hiện nay (`backend/src/cuunan/service/center.py:252-272`), một `AUDIO_PURGED` mỗi lần xóa; `backend/tests/test_voice_intake.py::test_s1_call_transcripts_each_yield_one_request` (mới), `backend/tests/test_asr.py::test_one_transcribe_entry_hash_only` (mới) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Nhận dạng cục bộ, `HF_HUB_OFFLINE=1`, nhãn `live` rồi `cached`; mọi ngưỡng và thời gian là [Mục tiêu]; `backend/tests/test_asr.py::test_offline_no_network_live_then_cached` (mới) chặn socket |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Âm thanh chỉ trong `AudioVault` (mới) và `pii.audio` (mới); nhật ký chỉ mã băm; số đọc bằng lời được che trước khi lưu. Lỗi đã biết ngoài F20: bước che (F06) và POL-003 (`backend/src/cuunan/policy/rules/pol_003_cloud_pii.py:12-13`) chưa bắt tên, địa chỉ, số máy bàn, nên FR-017 chặn gửi bản phiên âm không mang dấu tổng hợp ra mô hình nước ngoài (kiểm trong T041); `backend/tests/test_voice_privacy.py::test_audio_never_in_ledger_or_outbound` (mới), `backend/tests/test_spoken_numbers.py::test_spoken_phone_is_masked` (mới) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `av` (kèm `libx264`, `libx265`, GPL) bị loại khỏi tệp khóa; `backend/tests/test_audio_decode.py::test_av_is_kept_out_of_the_dependency_tree`. Còn hai mục cần duyệt riêng, chờ Vai A ở T049: thư viện Intel và NVIDIA trong bánh xe ctranslate2, FFmpeg bản LGPL chạy ngoài. Đề xuất chưa ký nằm ở `docs/minh-bach/giay-phep-anh-xa.json`; chưa ký thì bước kiểm giấy phép của CI còn đỏ |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Kịch bản ghi âm do đội viết mới, tổng hợp; khai báo AI ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T009 cho GĐ0, T048 cho mô hình nhận dạng ở GĐ1) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Mỗi phase của `specs/020-voice-intake/tasks.md` có "Kiểm thử (viết trước)" trước "Cài đặt"; ma trận AC → kiểm thử phủ 21 kịch bản; kiểm thử GĐ0 ở `backend/tests/test_voice_intake.py` (mới) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Chuỗi mới ("Đọc lại", "Âm thanh đã xóa theo hạn lưu", văn bản giữ chỗ) có dấu trong `web/src/lib/vocab.ts`; đầu vào thực địa: tên đơn vị cũ (AC-F20-05, AC-F20-12), số đọc bằng chữ (AC-F20-12, AC-F20-20), người gọi tự sửa (AC-F20-14), giọng miền Trung có tiếng mưa (tập ghi âm) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm tác dụng phụ ra
ngoài; các mục cần duyệt riêng của CC-09 chuyển cho Vai A (T049).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/020-voice-intake/
├── spec.md                       # đặc tả, 21 kịch bản chấp nhận
├── plan.md                       # tệp này
├── research.md                   # Phase 0: các quyết định R1–R10
├── data-model.md                 # Phase 1: Transcript, TranscriptSegment, RereadFlag, bản ghi nhật ký
├── quickstart.md                 # Phase 1: lệnh kiểm chứng GĐ0 và GĐ1
├── contracts/
│   ├── transcript-format.md      # dạng bản ghi cuộc gọi tổng hợp (GĐ0) và Transcript (GĐ1)
│   ├── voice-intake-api.md       # tải lên, nghe lại, xóa; chi tiết sự vụ; /health
│   └── asr-eval-set.md           # bảng khai tập ghi âm, bản ghi đồng ý, báo cáo WER
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
# GĐ0
backend/src/cuunan/extraction/transcript.py     # (mới) strip_call_annotations: danh sách đóng chú thích
backend/src/cuunan/extraction/rules.py           # một dòng: analyse() gọi strip_call_annotations
backend/tests/test_voice_intake.py               # (mới) AC-F20-04 … AC-F20-07

# GĐ1
backend/src/cuunan/domain/models.py              # Transcript, TranscriptSegment, RereadFlag (mới)
backend/src/cuunan/extraction/asr.py             # (mới) AsrEngine, FasterWhisperEngine, FakeAsrEngine, bộ đệm
backend/src/cuunan/extraction/transcript.py      # thêm đọc theo lượt lời (TĐV/NG)
backend/src/cuunan/extraction/reread.py          # (mới) luật gắn cờ "đọc lại"
backend/src/cuunan/nlp/spoken_numbers.py         # (mới) dãy số đọc bằng lời → chữ số, trước redact_phones
backend/src/cuunan/store/audio.py                # (mới) AudioVault: khóa pii://audio/…, hạn xóa
backend/src/cuunan/store/memory.py               # thêm transcripts
backend/src/cuunan/service/center.py             # ingest_audio, chặn trên độ chắc, TRANSCRIBE, AUDIO_PURGED
backend/src/cuunan/service/views.py              # requests[].transcript
backend/src/cuunan/api/main.py                   # POST /api/messages/audio, GET và purge âm thanh, /health.asr
backend/src/cuunan/config.py                     # asr_engine, asr_model_dir, asr_cache_path, asr_reread_below
backend/pyproject.toml                           # extra asr, python-multipart
infra/db/schema.sql                              # pii.audio, report.transcript
backend/tests/test_asr.py, test_reread.py, test_spoken_numbers.py, test_voice_privacy.py, test_api_audio.py, test_asr_eval.py   # (mới)
eval/cases/ban-ghi-cuoc-goi.yaml                 # (mới) ca văn bản đọc theo lượt, tên cũ, số bằng chữ
eval/asr/manifest.yaml, eval/asr/DONG-Y.md, eval/asr/wer.py, eval/asr/KET-QUA.md   # (mới) tập ghi âm và báo cáo
web/src/components/console/incident-detail.tsx  # khối bản phiên âm, chip "Đọc lại", trình nghe
web/src/lib/vocab.ts                             # chuỗi tiếng Việt mới
web/e2e/voice-intake.spec.ts                     # (mới)
```

**Quyết định cấu trúc**: bước nhận dạng là một bước "Intake giọng nói" nằm trước bộ trích xuất, nên đặt ở `extraction/` như
`docs/kien-truc/README.md` mục 2 và danh mục F20 ghi. Hàm bỏ chú thích ở tệp riêng `extraction/transcript.py` để không đụng
`nlp/normalize.py` mà F06 đang sửa trong GĐ0. Kho âm thanh ở `store/` cạnh kho sự vụ nhưng là đối tượng riêng, để quyền đọc
âm thanh tách khỏi quyền đọc sự vụ. Bộ tính WER ở `eval/asr/` vì là công cụ đánh giá, không phải mã sản phẩm.

## Theo dõi độ phức tạp (Complexity Tracking)

Không có cổng VI PHẠM. Hai mục giấy phép "cần duyệt riêng" của CC-09 không phải vi phạm theo ADR-0007; chúng được theo dõi ở
T049 và ở câu hỏi gửi trưởng nhóm.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

Các câu hỏi đã giải ở `research.md`:

- R1 Phạm vi GĐ0: chỉ bản ghi đã phiên âm sẵn, không âm thanh.
- R2 Bỏ chú thích theo danh sách đóng; vì sao không bỏ lời tổng đài viên ở GĐ0 (số đọc thử trên S1).
- R3 Chọn bộ nhận dạng: faster-whisper với whisper-large-v3-turbo hoặc PhoWhisper; tiêu chí chọn trên phần chọn.
- R4 Độ tin cậy: lấy từ xác suất từng từ, chưa hiệu chuẩn; chỉ dùng để gắn cờ và chặn trên.
- R5 Chống "bịa" câu: lọc khoảng lặng, không điều kiện theo câu trước, ngưỡng không-lời và tỉ lệ nén.
- R6 Bộ đệm theo mã băm âm thanh, nhãn `live` và `cached`.
- R7 Số đọc bằng lời và ranh giới với F06.
- R8 Kho âm thanh, hạn xóa, quyền nghe.
- R9 Thiết kế tập ghi âm, đồng ý, đóng băng, cách tính WER và khoảng tin cậy.
- R10 Đọc theo lượt lời ở GĐ1.

Sau phase này không còn điểm cần làm rõ trong spec và plan; năm câu hỏi thuộc quyền trưởng nhóm có mặc định ghi ở research.md
mục "Câu hỏi gửi trưởng nhóm".

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `Transcript`, `TranscriptSegment`, `RereadFlag` (mới) và validator; thay đổi ở `RawMessage.attachments`,
  `ExtractedRequest.extraction_confidence` (chặn trên); `MemoryStore.transcripts`; bản ghi nhật ký `TRANSCRIBE`,
  `AUDIO_PURGED`; bảng `pii.audio`; bảng khai tập ghi âm.
- **contracts/**: `transcript-format.md` (dạng văn bản bản ghi cuộc gọi tổng hợp đang dùng ở S1, danh sách đóng chú thích,
  JSON của `Transcript`); `voice-intake-api.md` (`POST /api/messages/audio`, `GET /api/messages/{msg_id}/audio`,
  `POST /api/messages/{msg_id}/audio/purge`, phần thêm của `GET /api/incidents/{incident_id}` và `/health`);
  `asr-eval-set.md` (bảng khai, bản ghi đồng ý, báo cáo).
- **quickstart.md**: lệnh kiểm chứng GĐ0 (pytest, phát lại S1, kiểm kịch bản, kiểm spec) và diễn tập GĐ1 đã rút mạng.

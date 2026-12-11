# Kế hoạch triển khai (Implementation Plan): F21 — Đầu vào hình ảnh

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/021-image-intake/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết ưu tiên), ADR-0006 (offline-first), ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2, 3; báo cáo dự án mục 4.4, 5, 7.3, 7.5, câu hỏi hội đồng số 5; issue #13 mục 6.2, 6.3, 8, 9

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F21 chưa có dòng mã nào. Ở commit `f79e2cc` chỉ có ba thứ:

- giá trị `EvidenceType.ANH` (`backend/src/cuunan/domain/enums.py:94`);
- trường `RawMessage.attachments` mà không nơi nào ghi (`backend/src/cuunan/domain/models.py:69`);
- bảng `media` trong lược đồ GĐ1 (`infra/db/schema.sql:188-196`).

F21 không có phạm vi GĐ0 (`docs/FEATURES.md` mục 2). Khối GĐ0 chỉ gồm khai báo AI cho bản nháp và một kiểm thử khóa
hành vi hiện tại: tệp ảnh giữ chỗ của S1 bị bỏ qua, tin chia sẻ lại vẫn ở hàng đợi.

GĐ1 dựng một đường đi riêng cho ảnh, tách hẳn khỏi đường đi của văn bản:

1. **Nhận ảnh**: `POST /api/messages` nhận thêm ảnh dạng base64 trong JSON (tối đa 10 ảnh, 3 ảnh đầu được mô tả). Kho ảnh `store/media.py` (mới)
   giải mã ảnh, kiểm định dạng và cỡ, xóa EXIF, tách GPS vào `PiiVault`, giữ `DateTimeOriginal`, tính sha256 và dấu
   vân tay ảnh. Việc này chạy trước khi lấy khóa kho. `RawMessage.attachments` chỉ chứa mã ảnh.
2. **Xử lý văn bản**: như hiện nay, không chờ ảnh.
3. **Hàng việc ảnh**: `service/images.py` (mới) chạy một luồng nền. Luồng này gọi mô hình đọc ảnh cục bộ
   (`extraction/vision.py`, mới) **ngoài** `store.lock`, giới hạn 60 giây, thử lại tối đa 2 lần. Kết quả được đệm theo
   sha256 + mô hình + phiên bản câu lệnh.
4. **Ghi kết quả**: luồng nền lấy khóa trong thời gian ngắn để thêm `EvidenceItem` loại `anh` có `weight = 0`, chạy các
   kiểm tra tất định (`fusion/image_checks.py`, mới) và ghi `ImageFlag`. Mỗi sự kiện ghi đúng một bản ghi nhật ký. Bước
   này không gọi `transition()` và không gọi `_retriage`.
5. **Chặn đường ra ngoài**: luật POL-003 được mở rộng để chặn mọi `GOI_LLM_DAM_MAY` mang ảnh.
6. **Bàn trực**: chi tiết sự vụ có khối "Ảnh"; có điểm cuối ghi kết luận cờ.
7. **Đánh giá**: bộ ảnh phát triển, tập giữ riêng niêm phong và `eval/image_eval.py` (mới).

F21 chỉ thêm một phụ thuộc mã: Pillow (MIT-CMU). Dấu vân tay ảnh viết bằng Python thuần trên ảnh xám 32×32 do Pillow
thu nhỏ, không dùng numpy trực tiếp và không dùng thư viện băm ảnh ngoài (research.md R-03).

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript cho khối "Ảnh" ở bàn trực và ô chọn ảnh ở form người dân (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (`ImageAttachment`, `ImageObservation`, `ImageFlag`, `VisionFields`); FastAPI (`/api/messages` thêm ảnh; `/api/media/{image_id}`, `/api/image-flags`, `/api/image-flags/{flag_id}/review` mới); httpx gọi Ollama `/api/chat` với `images` và `format` = JSON Schema; Pillow (mới, MIT-CMU) đọc ảnh, xóa EXIF, thu nhỏ; LangGraph 1.3 không đổi (F21 không thêm nút vào đồ thị tiếp nhận; luồng nền nằm ngoài đồ thị, xem research.md R-05); Next.js + shadcn/ui cho khối "Ảnh"

**Lưu trữ (Storage)**: GĐ1 ở bản bộ nhớ: tệp ảnh đã xóa EXIF đặt ở `CUUNAN_MEDIA_DIR` (mặc định `backend/.data/media/`, không commit), đặt tên theo sha256; bản ghi ảnh, quan sát, cờ nằm trong kho `store/memory.py`. Khi chuyển sang Postgres (GĐ1 của F01), dùng bảng `media` có sẵn ở `infra/db/schema.sql:188-196` và hai bảng mới `image_observation`, `image_flag`. Bộ đệm mô tả ảnh là tệp JSON riêng `CUUNAN_VISION_CACHE` cạnh bộ đệm văn bản

**Kiểm thử (Testing)**: pytest `backend/tests/test_image_models.py`, `test_image_media.py`, `test_image_hash.py`, `test_image_intake.py`, `test_image_checks.py`, `test_image_offline.py`, `test_image_eval.py`, `test_image_placeholders.py` (đều mới); thêm hàm vào `backend/tests/test_api.py`, `backend/tests/test_replay.py`, `backend/tests/policy/test_pol_003_cloud_pii.py`; promptfoo `eval/cases/image.yaml` (mới, ca `mo-ta-anh-mai-nha`); Playwright `web/e2e/image-evidence.spec.ts` (mới). Kiểm thử đơn vị dùng `FakeVisionClient`, không cần mô hình thật

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (`CUUNAN_MODE=OFFLINE`), Ollama cục bộ có mô hình đọc ảnh `gemma4:e4b` (đặt bằng `CUUNAN_VISION_MODEL`, tách khỏi `CUUNAN_OLLAMA_MODEL` của văn bản); CI ubuntu-latest không có mô hình, dùng bộ mô tả giả

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực và form người dân ở `web/`

**Mục tiêu hiệu năng (Performance Goals)**: nhận và xóa EXIF một ảnh 10 MB ≤ 300 ms [Mục tiêu]; tính dấu vân tay ≤ 50 ms mỗi ảnh [Mục tiêu]; so dấu vân tay với 10.000 ảnh đã thấy ≤ 100 ms bằng quét tuyến tính [Mục tiêu]; mô tả một ảnh bằng mô hình cục bộ ≤ 60 s trên laptop demo [Mục tiêu], đo ở T003; `GET /api/incidents` trả lời ≤ 1 s trong lúc mô tả ảnh [Mục tiêu]

**Ràng buộc (Constraints)**: ảnh không rời máy ở mọi chế độ (AG6); chạy OFFLINE (AG7); bước ảnh không đổi mức, trạng thái, C, số nguồn (AG2, AG4, AG5, I2, I3, I6); đầu ra mô hình qua validator trước khi ghi (AG1); không giữ `store.lock` khi gọi mô hình (lỗi đã biết ở `backend/src/cuunan/service/center.py:214-249` thuộc F03, F07); máy dev thiếu bộ nhớ, nên mô hình văn bản và mô hình ảnh không chạy cùng lúc (research.md R-01); không sửa `_retriage` (F11), `merge_into` (F09, F10), đồ thị tiếp nhận (F03); hợp đồng mới ở `domain/` cần chủ F01 duyệt, nên đặt tạm trong `extraction/image_models.py`

**Quy mô/Phạm vi (Scale/Scope)**: S1 có 2 tệp giữ chỗ (1 ảnh, 1 video), không có nội dung; bộ ảnh phát triển khoảng 40 ảnh [Mục tiêu]; tập giữ riêng ít nhất 60 ảnh [Mục tiêu]; 6 trường quan sát, 9 loại cờ, 4 loại bản ghi nhật ký; tối đa 10 ảnh nhận và 3 ảnh được mô tả mỗi tin [Mục tiêu]

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/domain/enums.py:88-96` | `EvidenceType`, có `ANH = "anh"` ở dòng 94 | Dùng lại, không thêm giá trị |
| `backend/src/cuunan/domain/models.py:60-77` | `RawMessage`, trường `attachments: list[str]` ở dòng 69 | Không nơi nào ghi; GĐ1 ghi mã ảnh |
| `backend/src/cuunan/domain/models.py:148-161` | `EvidenceItem` có `weight` (-1..1) và validator gọi lại | Thêm validator "loại ảnh thì weight = 0" cần chủ F01 duyệt; tạm kiểm ở `service/images.py` |
| `backend/src/cuunan/domain/models.py:194-227` | `Incident` (evidence, credibility, independent_sources) | F21 chỉ thêm vào `evidence` |
| `backend/src/cuunan/domain/state_machine.py:66-68` | Kiểm I2 trong `transition()` | Không đọc bằng chứng ảnh; F21 không gọi `transition()` |
| `backend/src/cuunan/fusion/evidence.py:81-108` | `credibility()` | Chỉ đọc 4 loại bằng chứng, không có `anh`; ảnh trọng số 0 không đổi C |
| `backend/src/cuunan/fusion/dedup.py:201-221` | `merge_into`; dòng 217 đếm nguồn theo `contact_ref` | Thuộc F09, F10; F21 báo khóa người quan sát gốc qua hàm của F10 (T024) |
| `backend/src/cuunan/service/center.py:203-250` | `ingest`: che số, dựng `RawMessage` (không có attachments), chạy đồ thị tiếp nhận trong `store.lock` | Lỗi giữ khóa khi gọi mô hình (F03, F07); F21 thêm tham số `images` và xếp việc ảnh sau khi khóa nhả |
| `backend/src/cuunan/service/center.py:322-366` | `_retriage` | Lỗi tự hạ P1 ở 328-342 (F11); F21 không gọi |
| `backend/src/cuunan/service/center.py:411-420` | `_open_review`, `pending_reviews` | Hàng duyệt của trạng thái `REVIEW`; F21 không dùng cho cờ ảnh |
| `backend/src/cuunan/service/views.py:10-69` | `incident_view` | Thêm `images` (mã ảnh, quan sát, cờ) ở chế độ chi tiết |
| `backend/src/cuunan/api/schemas.py:13-18` | `MessageIn` chỉ có chữ | Thêm `images: list[ImageIn]` (mới) |
| `backend/src/cuunan/api/main.py:138-143` | `POST /api/messages` | Truyền ảnh vào `ingest` |
| `backend/src/cuunan/api/deps.py` | `get_actor` theo header `X-Actor-Id`, `X-Actor-Role` | Điểm cuối ảnh và cờ kiểm vai `truc_xa`, `chi_huy` tại chỗ cho tới khi F26 thay |
| `backend/src/cuunan/extraction/llm.py:68-96` | `OllamaClient` chỉ gửi chữ tới `/api/chat` | Mẫu cho `OllamaVisionClient` (mới) |
| `backend/src/cuunan/extraction/llm.py:134-162` | `JsonCache` khóa theo chữ | Tách hàm khóa; thêm khóa theo sha256 ảnh |
| `backend/src/cuunan/extraction/service.py:161-193` | `_llm_fields`: OFFLINE không gọi đám mây (170-172), kiểm POL-003 trước khi gọi (173-181) | Mẫu cho luồng ảnh; ảnh không bao giờ có nhánh đám mây |
| `backend/src/cuunan/policy/rules/pol_003_cloud_pii.py:16-26` | POL-003 chỉ kiểm chữ (số điện thoại, email) | Mở rộng: payload có `images` hoặc `image_ids` thì CHAN |
| `backend/src/cuunan/nlp/normalize.py:107-121` | `PiiVault.store()` trả `pii://contact/<hash>` | Thêm loại `pii://geo/<hash>` cho GPS trong ảnh |
| `backend/src/cuunan/config.py:19-52` | `OperatingMode`, `ollama_model`, `llm_timeout_s` | Thêm `vision_model`, `vision_timeout_s`, `media_dir`, `vision_cache`, `max_images` |
| `backend/src/cuunan/replay/scenario.py:29-35`, `72-81` | `ScenarioMessage` không có attachments | GĐ1 đọc attachments; đường dẫn `synthetic://` không có tệp thì bỏ qua (T040) |
| `infra/db/schema.sql:36-38`, `188-213` | Kiểu `evidence_type` có `anh`; bảng `media`, `evidence` | Thêm `phash`, `captured_at` vào `media`; bảng `image_observation`, `image_flag` (T041) |
| `web/src/lib/vocab.ts:128` | Nhãn "Ảnh" cho loại bằng chứng | Thêm nhãn mức nước, loại cờ, kết luận |
| `web/src/components/console/incident-detail.tsx:198-217` | Sổ bằng chứng ở chi tiết | Thêm khối "Ảnh" |
| `web/src/components/citizen-portal.tsx` | Form người dân | Ô chọn ảnh tùy chọn (phối hợp F05) |
| `data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl:50`, `:62` | Tệp giữ chỗ `synthetic://S1/media/…` | Không có nội dung; khóa hành vi ở T002 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| Pillow | ≥ 11 (chốt ở T004) | MIT-CMU | Đọc JPEG, PNG, WebP; xóa EXIF; đọc `DateTimeOriginal`, GPS; thu nhỏ ảnh cho dấu vân tay và cho mô hình. `tools/check_licenses.py` xếp MIT-CMU là `ok` | T004, T042 |
| (mô hình) `gemma4:e4b` qua Ollama; dự phòng `gemma4:e2b` | theo thẻ mô hình khi kéo về | Apache-2.0 theo báo cáo dự án mục 7.3; Vai A đối chiếu lại thẻ mô hình (research.md R-01) | Mô hình đọc ảnh cục bộ; không phải phụ thuộc mã, nhưng khai ở thẻ mô hình (F28). Không dùng mô hình đọc ảnh tiếng Việt có giấy phép phi thương mại (báo cáo mục 7.5) | T006, T042 |
| — | — | — | Không dùng `imagehash` (BSD-2, kéo numpy, scipy, PyWavelets), `imagededup` (Apache-2.0, kéo tensorflow), `python-multipart` (ảnh gửi base64 trong JSON). Bộ ảnh mở có ràng buộc phi thương mại chỉ được nằm trong `eval/` | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F21 không tạo hành động có hậu quả. Bác bỏ sau khi xem ảnh đi qua F13 và POL-005 (`backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case`, `backend/tests/test_center_flow.py::test_review_reject_requires_human`). Cờ ảnh không đổi mức hay trạng thái: `backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state` (T014), `backend/tests/test_image_checks.py::test_s1_0062_style_reshare_image_not_rejected` (T020) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `ImageAttachment`, `ImageObservation`, `ImageFlag`, `VisionFields` (mới) có validator ở data-model.md mục 2–5, kiểm bằng `backend/tests/test_image_models.py` (T007). Đầu ra mô hình sai thì thử lại tối đa 2 lần rồi vào "Cần người xem": `backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review` (T015) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F21 không thêm và không gọi chuyển trạng thái nào. Tin kèm ảnh đi đúng đường của văn bản (`backend/src/cuunan/service/center.py:203-250`). Kiểm "không có chuyển nào do ảnh": `backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state` (T014) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Mô hình chỉ mô tả ảnh; bản quan sát không vào `triage/scoring.py` và không gọi `_retriage`. Cùng mức khi có và không có ảnh: `backend/tests/test_image_intake.py::test_unaccented_text_with_image_same_triage_as_text_only` (T013). Dấu hiệu tính mạng trong ảnh chỉ là cờ: `backend/tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review` (T014) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | F21 không gửi tin, không giao đội, không xuất báo cáo, không gọi dịch vụ ngoài. Mô hình đọc ảnh chạy trên máy. Đường duy nhất có thể đi ra ngoài là đề nghị gọi mô hình đám mây mang ảnh; F21 không tạo đề nghị đó, và POL-003 mở rộng chặn nó (T026, T027). Xử lý ảnh lặp lại theo sha256 nên không tạo bằng chứng trùng (T018) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Bốn loại bản ghi `IMAGE:RECEIVED`, `IMAGE:DESCRIBED`, `IMAGE:FLAG`, `IMAGE:FLAG_REVIEWED`, mỗi sự kiện một bản ghi qua `ledger.append` (`backend/src/cuunan/ledger/ledger.py:61`). Kiểm bằng `backend/tests/test_api.py::test_flag_review_requires_role_and_logs_once` (T030) và `backend/tests/test_replay.py::test_image_flags_never_downgrade_life_cases` (chuỗi băm hợp lệ, T037) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Mô hình ảnh chỉ là Ollama cục bộ; bản quan sát mang `live` hoặc `cached`, cờ từ luật mang `rules`. Kiểm bằng `backend/tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked` và `::test_model_timeout_does_not_block_text_or_console` (T025). Mọi chỉ tiêu trong spec gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Không có client đám mây cho ảnh; POL-003 chặn đề nghị mang ảnh: `backend/tests/policy/test_pol_003_cloud_pii.py::test_cloud_call_with_image_blocked` (T026). Mô hình Ollama hậu tố `:cloud` hiện lọt qua chặn OFFLINE và POL-003 (`backend/src/cuunan/extraction/service.py:170`); với ảnh, cấu hình như vậy bị từ chối: `backend/tests/test_image_offline.py::test_cloud_suffixed_vision_model_rejected` (T026, T029). EXIF bị xóa, GPS vào `PiiVault`: `backend/tests/test_image_media.py::test_gps_metadata_moved_to_vault_as_suggestion` (T009). Nhật ký chỉ có mã và mã băm (data-model.md mục 6) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Chỉ thêm Pillow (MIT-CMU), CI chạy `tools/check_licenses.py`; giấy phép mô hình và bộ ảnh do Vai A kiểm (T006); ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` (T004, T042) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Không thuật ngữ cấm (bộ kiểm `tools/check_specs.py`); khai báo bản nháp và mã ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T001, T042) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/021-image-intake/tasks.md`; mỗi phase đặt "Kiểm thử" trước "Cài đặt"; F21 dùng LLM nên có ca promptfoo `eval/cases/image.yaml#mo-ta-anh-mai-nha` (T016) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F21-04, AC-F21-07, AC-F21-11 dùng tin không dấu, viết tắt, tên huyện cũ ("Tay Hoa"). Lý do cờ và nhãn quan sát tiếng Việt có dấu, kiểm bằng `backend/tests/test_image_models.py::test_flag_reason_is_accented_vietnamese` (T007) và `web/e2e/image-evidence.spec.ts` (T031) |

**Kiểm lại sau Phase 1**: 10/12/2026, giữ nguyên kết luận. Thiết kế Phase 1:

- không thêm chuyển trạng thái;
- không đổi `credibility()` hay luật xếp mức;
- đặt ba hợp đồng mới trong `extraction/image_models.py`, chờ chủ F01 chuyển vào `domain/`;
- chỉ thêm một phụ thuộc mã có giấy phép được phép.

Rủi ro còn lại nằm ở R-01: máy demo có thể không đủ bộ nhớ cho mô hình đọc ảnh. Khi đó F21 vẫn chạy phần tất định,
còn mọi ảnh vào "Cần người xem"; không cổng nào đổi kết luận.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/021-image-intake/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0
├── data-model.md      # Phase 1
├── quickstart.md      # Phase 1
├── contracts/
│   ├── image-api.md        # /api/messages (ảnh), /api/media, /api/image-flags, bản ghi nhật ký IMAGE:*
│   └── vision-output.md    # VisionFields: JSON Schema gửi mô hình, validator, thử lại, khóa bộ đệm
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/extraction/image_models.py   # (mới) ImageAttachment, ImageObservation, ImageFlag, VisionFields, kiểu liệt kê
backend/src/cuunan/extraction/vision.py         # (mới) VisionClient, OllamaVisionClient, FakeVisionClient, describe() có thử lại
backend/src/cuunan/extraction/llm.py            # sửa: tách hàm khóa bộ đệm; khóa theo sha256 ảnh
backend/src/cuunan/store/media.py               # (mới) MediaStore: giải mã, kiểm cỡ, xóa EXIF, GPS → PiiVault, sha256
backend/src/cuunan/fusion/image_hash.py         # (mới) dấu vân tay 64 bit (DCT trên ảnh xám 32×32), khoảng cách Hamming
backend/src/cuunan/fusion/image_checks.py       # (mới) ảnh trùng, thời điểm chụp, đối chiếu lời kể, dấu hiệu tính mạng
backend/src/cuunan/service/images.py            # (mới) ImageWorker: hàng việc nền, ghi bằng chứng, cờ, nhật ký
backend/src/cuunan/service/center.py            # sửa: ingest nhận images, xếp việc ảnh sau khi nhả khóa
backend/src/cuunan/service/views.py             # sửa: khối images ở chi tiết sự vụ
backend/src/cuunan/api/schemas.py               # sửa: ImageIn (mới), MessageIn.images, FlagReviewIn (mới)
backend/src/cuunan/api/main.py                  # sửa: /api/media/{image_id}, /api/image-flags, /api/image-flags/{flag_id}/review
backend/src/cuunan/policy/rules/pol_003_cloud_pii.py   # sửa: CHAN khi payload mang ảnh
backend/src/cuunan/nlp/normalize.py             # sửa: PiiVault lưu tọa độ GPS (pii://geo/…)
backend/src/cuunan/config.py                    # sửa: vision_model, vision_timeout_s, media_dir, vision_cache, max_images
backend/src/cuunan/replay/scenario.py           # sửa ở cuối GĐ1: đọc attachments có tệp thật
backend/pyproject.toml                          # sửa: thêm pillow
infra/db/schema.sql                             # sửa: media.phash, media.captured_at; bảng image_observation, image_flag
backend/tests/test_image_*.py                   # (mới) 8 tệp kiểm thử
backend/tests/test_api.py, test_replay.py, policy/test_pol_003_cloud_pii.py   # sửa: thêm hàm kiểm thử
data/media/dev/                                 # (mới) bộ ảnh phát triển, datasheet.md, labels.jsonl
eval/images/heldout/README.md                   # (mới) cách niêm phong; ảnh không commit nếu chưa có văn bản đồng ý
eval/image_eval.py                              # (mới) độ chính xác từng trường, độ chính xác và độ nhạy ảnh trùng, khoảng tin cậy Wilson
eval/cases/image.yaml                           # (mới) ca promptfoo cho mô tả ảnh
web/src/components/console/image-evidence.tsx   # (mới) khối "Ảnh"
web/src/components/console/incident-detail.tsx  # sửa: gắn khối "Ảnh"
web/src/components/citizen-portal.tsx           # sửa: ô chọn ảnh tùy chọn (phối hợp F05)
web/src/lib/vocab.ts                            # sửa: nhãn mức nước, loại cờ, kết luận
web/e2e/image-evidence.spec.ts                  # (mới)
```

**Quyết định cấu trúc**: theo bảng mô-đun ở `docs/kien-truc/README.md`:

- mô tả ảnh là trích xuất, nên nằm trong `extraction/`;
- dấu vân tay và các kiểm tra là đối chứng, nên nằm trong `fusion/`;
- kho ảnh nằm trong `store/`;
- hàng việc nền nằm trong `service/`.

Ba hợp đồng mới đặt tạm trong `extraction/image_models.py`, vì `domain/` thuộc F01. Khi chủ F01 duyệt, chúng chuyển
sang `domain/models.py` mà không đổi trường.

Luồng nền nằm ngoài đồ thị tiếp nhận vì hai lẽ. Thứ nhất, đồ thị chạy trong `store.lock`, và mô tả ảnh không được chặn
khóa. Thứ hai, ảnh không đổi trạng thái, nên không cần nút hay `interrupt()` (research.md R-05).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01: mô hình đọc ảnh cục bộ: lựa chọn, bộ nhớ, thời gian, đầu ra có cấu trúc, phương án khi máy không chạy nổi.
- R-02: tập trường quan sát và bậc mức nước; vì sao không ước lượng độ sâu bằng số ở GĐ1.
- R-03: dấu vân tay ảnh: cách tính, ngưỡng, độ bền với nén lại, cắt, chèn chữ; vì sao không dùng thư viện ngoài.
- R-04: cách nhận ảnh ở cổng tiếp nhận: base64 trong JSON hay multipart; giới hạn số ảnh và cỡ.
- R-05: luồng nền ngoài khóa kho, thay vì thêm nút vào đồ thị tiếp nhận.
- R-06: EXIF, GPS, thời điểm chụp; ảnh qua Zalo thường đã mất siêu dữ liệu.
- R-07: bảng luật đối chiếu ảnh với lời kể và luật dấu hiệu tính mạng trong ảnh.
- R-08: nguồn ảnh cho bộ phát triển và tập giữ riêng; giấy phép; văn bản đồng ý.
- R-09: vì sao không dùng máy dò ảnh do AI tạo, tìm ảnh ngược trên mạng hay đối chiếu thời tiết ở GĐ1.
- R-10: ảnh và điểm tin cậy C, số nguồn độc lập (phối hợp F10).
- Sau phase này không còn điểm cần làm rõ trong spec và plan. Các điểm thuộc quyền trưởng nhóm được ghi ở research.md,
  mục "Câu hỏi cho trưởng nhóm", kèm giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**:
  - `ImageAttachment`, `ImageObservation`, `ImageFlag`, `VisionFields` (mới), cùng các kiểu liệt kê `WaterLevel`,
    `RepostSign`, `ImageFlagKind`, `FlagConclusion`;
  - cách dựng `EvidenceItem` loại `anh` từ bản quan sát;
  - bản ghi nhật ký `IMAGE:*`;
  - bảng lược đồ GĐ1.
- **contracts/**:
  - `image-api.md`: `POST /api/messages` có ảnh, `GET /api/media/{image_id}`, `GET /api/image-flags`,
    `POST /api/image-flags/{flag_id}/review`, khối `images` trong chi tiết sự vụ, bản ghi nhật ký;
  - `vision-output.md`: JSON Schema gửi mô hình, câu lệnh, validator ngữ nghĩa, thử lại, khóa bộ đệm, nhãn nguồn.
- **quickstart.md**: lệnh kiểm chứng ở chế độ OFFLINE lấy từ `AGENTS.md` mục 8, kèm kết quả mong đợi.
- Phần đang làm ở nhánh khác: gợi ý địa chỉ và vị trí ứng viên trực tuyến chỉ có ở ONLINE, đang làm — nhánh
  feat/goong-geo. Đây là "nhánh tích hợp địa chỉ trực tuyến" mà spec nhắc tới. F21 không dùng phần đó và không gửi vị
  trí trong ảnh tới nó. Vị trí trong ảnh chỉ là gợi ý ở kho dữ liệu cá nhân, theo đúng mẫu "người trực chọn" của nhánh
  đó.

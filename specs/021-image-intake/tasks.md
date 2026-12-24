---
description: "Danh sách việc của F21 — Đầu vào hình ảnh"
---

# Tasks: F21 — Đầu vào hình ảnh

**Đầu vào (Input)**: `specs/021-image-intake/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ chỉ là đề xuất; Vai A phân
người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC.

- Kiểm thử ghi "(đỏ)" phải đỏ trên mã hiện tại trước khi cài đặt.
- Kiểm thử ghi "(khóa hành vi)" kiểm một hành vi đã đúng trong mã: nó xanh ngay và giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase. Trong mỗi phase, "### Kiểm thử" đứng trước
"### Cài đặt". Ở commit f79e2cc chưa có mã xử lý ảnh, nên không việc nào được đánh `[x]`.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A là trưởng nhóm, sản phẩm, pháp lý; B là backend và điều phối; C là AI/NLP và đánh giá;
  D là frontend, GIS và định tuyến; E là dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.
- Kiểm thử dùng các fixture `center`, `clock`, `operator` ở `backend/tests/conftest.py`, cùng `FakeVisionClient`
  (contracts/vision-output.md). Ảnh trong kiểm thử đơn vị được vẽ bằng Pillow ngay trong kiểm thử (hình khối, chữ), không
  cần bộ ảnh. Mọi tin trong kiểm thử là tin tổng hợp; số liên lạc chỉ ở dạng 0900000xxx.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: ở GĐ0, khai báo AI cho bản nháp và khóa hành vi hiện tại với tệp ảnh giữ chỗ của S1. Ở GĐ1, đo mô hình
đọc ảnh trên máy demo, thêm Pillow, dựng bộ ảnh phát triển và kiểm giấy phép trước khi viết mã.

- [x] T001 [GĐ0] [Vai A] [~0.5h] Khai báo AI cho bản nháp spec, plan, tasks của F21: công cụ, phần việc, người rà; ghi rõ F21 chưa có mã ở GĐ0 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng ngày 10/12 hoặc 11/12 cho F21 — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F21 ở mục 2.1, ghi không có mã ở GĐ0 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T002 [GĐ0] [Vai E] [~1h] Kiểm bộ đọc kịch bản bỏ qua hai tệp giữ chỗ synthetic://S1/media/… (tin S1-0050, S1-0062); sau khi phát lại S1, hai sự vụ đó không ở REJECTED và vẫn nằm trong hàng đợi hoặc hàng duyệt của người (khóa hành vi) — backend/tests/test_image_placeholders.py (mới) — DoD: backend/tests/test_image_placeholders.py::test_s1_media_placeholders_ignored_and_reshares_stay_in_queue xanh trên mã hiện tại; nếu đỏ thì ghi lỗi cho F04 hoặc F11, không sửa mã trong F21 — Cập nhật 23/12 (Claude, Minh chưa rà): khóa hành vi, xanh ngay như DoD — bằng chứng: `backend/tests/test_image_placeholders.py::test_s1_media_placeholders_ignored_and_reshares_stay_in_queue`
- [ ] T003 [GĐ1] [Vai C] [~3h] Đo mô hình đọc ảnh cục bộ trên laptop demo: bộ nhớ đỉnh, thời gian trung vị mỗi ảnh, tỷ lệ JSON hợp lệ lần đầu với 10 ảnh của bộ phát triển, cho gemma4:e4b và gemma4:e2b; thử chạy cùng mô hình văn bản — specs/021-image-intake/research.md — DoD: bảng R-01 có số đo, commit và cấu hình máy; chọn mô hình hoặc ghi "không chạy nổi" kèm hệ quả cho buổi Chung kết
- [x] T004 [GĐ1] [Vai B] [~1h] Thêm pillow vào dependencies, khóa phiên bản, ghi tên, giấy phép MIT-CMU và lý do vào phần Phụ thuộc của khai báo AI — backend/pyproject.toml — DoD: uv sync chạy được; python tools/check_licenses.py xếp Pillow là ok; docs/KHAI-BAO-SU-DUNG-AI.md có dòng Pillow Cập nhật 16/12 (Minh): làm ở PR #130 (Pillow 13.0.0, check_licenses xếp ok); chờ Minh duyệt phụ thuộc. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: Minh duyệt phụ thuộc Pillow 13.0.0 (MIT-CMU) 19/12/2026; `backend/pyproject.toml`; docs/KHAI-BAO-SU-DUNG-AI.md phần Phụ thuộc
- [ ] T005 [GĐ1] [Vai E] [~4h] Dựng bộ ảnh phát triển khoảng 40 ảnh: ảnh dàn dựng có văn bản đồng ý và ảnh do AI tạo có nhãn ảnh tổng hợp; nhãn 6 trường quan sát theo data-model.md mục 3; datasheet ghi nguồn, công cụ, người đồng ý, giới hạn — data/media/dev/ (mới) — DoD: data/media/dev/datasheet.md và labels.jsonl có đủ dòng; không ảnh nào là ảnh thật của nạn nhân; hook cảnh báo dữ liệu cá nhân không báo
- [ ] T006 [GĐ1] [Vai A] [~2h] Rà văn bản đồng ý của ảnh dàn dựng, điều khoản của công cụ tạo ảnh, giấy phép thẻ mô hình đọc ảnh, giấy phép FloodNet; chốt câu hỏi 2, 3 ở research.md — data/media/dev/datasheet.md — DoD: datasheet có dòng "Vai A đã rà" kèm ngày; research.md ghi kết luận câu hỏi 2, 3

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng có kiểu, kho ảnh xóa EXIF và dấu vân tay ảnh. Mọi story dùng ba phần này. Hợp đồng đặt tạm ngoài
`domain/` để không chờ chủ F01.

<<<<<<< HEAD
- [x] T007 [P] [GĐ1] [Vai C] [~2h] Kiểm hợp đồng: ImageAttachment từ chối exif_stripped sai và stored_ref có ://; VisionFields từ chối people_visible bằng 0 kèm on_roof có; ImageObservation từ chối source rules; ImageFlag không có trường mức hay trạng thái và lý do có dấu tiếng Việt (đỏ) — backend/tests/test_image_models.py (mới) — DoD: backend/tests/test_image_models.py::test_flag_reason_is_accented_vietnamese và test_observation_rejects_zero_people_on_roof đỏ trước T008 — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm thử viết trước ở 19ab176c, mã ở 5ddbbc79; thử làm hỏng năm luật (EXIF, stored_ref có ://, không người mà trên mái, nguồn rules, lý do không dấu), cả năm đều đỏ — bằng chứng: `backend/tests/test_image_models.py` Phá thử 25/12 (Claude, Minh chưa rà): cố ý bỏ từng điều kiện (xóa EXIF, tên tệp có ://, 0 người mà có người trên mái, nguồn rules, trường mức trong cờ, lý do không dấu) thì `backend/tests/test_image_models.py` đỏ cả 6 lần.
- [x] T008 [GĐ1] [Vai C] [~3h] Viết các kiểu liệt kê, ImageAttachment, VisionFields, ImageObservation, ImageFlag kèm validator ngữ nghĩa và mẫu lý do theo data-model.md mục 1–5 — backend/src/cuunan/extraction/image_models.py (mới) — DoD: T007 xanh; uv run pyright src 0 lỗi; không sửa backend/src/cuunan/domain/ — bằng chứng: backend/tests/test_image_models.py::test_flag_reason_is_accented_vietnamese, backend/tests/test_image_models.py::test_observation_rejects_zero_people_on_roof; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T009 [P] [GĐ1] [Vai B] [~2h] Kiểm kho ảnh: ảnh có EXIF GPS và DateTimeOriginal được lưu không còn EXIF, GPS vào kho dữ liệu cá nhân dạng pii://geo/, thời điểm chụp được giữ; ảnh hỏng được giữ và có cờ; ảnh quá cỡ không được mô tả (đỏ) — backend/tests/test_image_media.py (mới) — DoD: backend/tests/test_image_media.py::test_gps_metadata_moved_to_vault_as_suggestion và test_corrupt_image_kept_and_flagged đỏ trước T010 — bằng chứng: làm ở PR #130, đỏ ở 8503164 (12 ca). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T010 [GĐ1] [Vai B] [~4h] Viết MediaStore: giải mã base64, kiểm định dạng và cỡ, áp xoay, xóa EXIF và ICC, tính sha256, chống trùng tệp, lưu theo sha256 trong CUUNAN_MEDIA_DIR; thêm PiiVault.store_geo và các khóa cấu hình — backend/src/cuunan/store/media.py (mới), backend/src/cuunan/nlp/normalize.py, backend/src/cuunan/config.py — DoD: T009 xanh; tệp lưu mở lại bằng Pillow không có EXIF Cập nhật 16/12 (Minh): làm ở PR #130 (MediaStore trả StoredImage cùng tên trường với ImageAttachment; chờ T008 của Vai C để dựng hợp đồng chính thức). — Cập nhật 24/12 (Claude, Minh chưa rà): đủ các bước của DoD, `service/images.py` đã dựng `ImageAttachment` từ `StoredImage`; thử giữ EXIF, giữ ICC, bỏ vị trí, bỏ xoay đều đỏ — bằng chứng: `backend/src/cuunan/store/media.py`, `backend/tests/test_image_media.py`
=======
- [x] T007 [P] [GĐ1] [Vai C] [~2h] Kiểm hợp đồng: ImageAttachment từ chối exif_stripped sai và stored_ref có ://; VisionFields từ chối people_visible bằng 0 kèm on_roof có; ImageObservation từ chối source rules; ImageFlag không có trường mức hay trạng thái và lý do có dấu tiếng Việt (đỏ) — backend/tests/test_image_models.py (mới) — DoD: backend/tests/test_image_models.py::test_flag_reason_is_accented_vietnamese và test_observation_rejects_zero_people_on_roof đỏ trước T008 — bằng chứng: `backend/tests/test_image_models.py::test_flag_reason_is_accented_vietnamese`, `::test_observation_rejects_zero_people_on_roof` đạt ngày 25/12/2026
- [x] T008 [GĐ1] [Vai C] [~3h] Viết các kiểu liệt kê, ImageAttachment, VisionFields, ImageObservation, ImageFlag kèm validator ngữ nghĩa và mẫu lý do theo data-model.md mục 1–5 — backend/src/cuunan/extraction/image_models.py (mới) — DoD: T007 xanh; uv run pyright src 0 lỗi; không sửa backend/src/cuunan/domain/ — bằng chứng: backend/tests/test_image_models.py::test_flag_reason_is_accented_vietnamese, backend/tests/test_image_models.py::test_observation_rejects_zero_people_on_roof; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T009 [P] [GĐ1] [Vai B] [~2h] Kiểm kho ảnh: ảnh có EXIF GPS và DateTimeOriginal được lưu không còn EXIF, GPS vào kho dữ liệu cá nhân dạng pii://geo/, thời điểm chụp được giữ; ảnh hỏng được giữ và có cờ; ảnh quá cỡ không được mô tả (đỏ) — backend/tests/test_image_media.py (mới) — DoD: backend/tests/test_image_media.py::test_gps_metadata_moved_to_vault_as_suggestion và test_corrupt_image_kept_and_flagged đỏ trước T010 — bằng chứng: làm ở PR #130, đỏ ở 8503164 (12 ca). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T010 [GĐ1] [Vai B] [~4h] Viết MediaStore: giải mã base64, kiểm định dạng và cỡ, áp xoay, xóa EXIF và ICC, tính sha256, chống trùng tệp, lưu theo sha256 trong CUUNAN_MEDIA_DIR; thêm PiiVault.store_geo và các khóa cấu hình — backend/src/cuunan/store/media.py (mới), backend/src/cuunan/nlp/normalize.py, backend/src/cuunan/config.py — DoD: T009 xanh; tệp lưu mở lại bằng Pillow không có EXIF Cập nhật 16/12 (Minh): làm ở PR #130 (MediaStore trả StoredImage cùng tên trường với ImageAttachment; chờ T008 của Vai C để dựng hợp đồng chính thức). — bằng chứng: `backend/src/cuunan/store/media.py`; `backend/tests/test_image_media.py` đạt ngày 25/12/2026, gồm kiểm tra tệp lưu không còn EXIF và ICC
>>>>>>> 31326bb51cbb28431d41b704629e43c6fc89e03e
- [x] T011 [P] [GĐ1] [Vai C] [~2h] Kiểm dấu vân tay: ảnh vẽ sẵn và các biến thể nén lại chất lượng 60, đổi cỡ 50%, cắt 10% mỗi cạnh, chèn một dòng chữ cho khoảng cách không quá 10; hai ảnh khác nhau cho khoảng cách trên 10 (đỏ) — backend/tests/test_image_hash.py (mới) — DoD: backend/tests/test_image_hash.py::test_phash_robust_to_recompress_and_crop đỏ trước T012 — bằng chứng: `backend/tests/test_image_hash.py::test_phash_robust_to_recompress_and_crop`; `backend/tests/test_image_hash.py::test_different_images_are_far_apart`
- [x] T012 [GĐ1] [Vai C] [~3h] Viết dấu vân tay 64 bit: ảnh xám 32×32 qua Pillow, DCT-II bằng Python thuần, khối 8×8 tần số thấp, so trung vị; hàm khoảng cách Hamming và tìm ảnh gần nhất — backend/src/cuunan/fusion/image_hash.py (mới) — DoD: T011 xanh; mỗi ảnh tính dưới 50 ms trên máy dev; không import numpy — bằng chứng: backend/tests/test_image_hash.py::test_phash_robust_to_recompress_and_crop; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: có thể nhận, lưu, băm ảnh và dựng hợp đồng; chưa có mô tả.

---

## Phase 3: User Story 1 — Ảnh kèm tin thành bằng chứng quan sát [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: ảnh được mô tả thành bản quan sát, ghi một bằng chứng trọng số 0; mức, trạng thái, C, số nguồn không đổi.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_image_intake.py`

### Kiểm thử (viết trước)

<<<<<<< HEAD
- [x] T013 [P] [US1] [GĐ1] [Vai C] [~2.5h] Kiểm ảnh mái nhà sinh một bằng chứng loại anh có trọng số 0, trạng thái xác minh không đổi; tin không dấu của AC-F21-04 kèm ảnh cho cùng mức và cùng mã luật như tin không ảnh, C và số nguồn không đổi; tin chỉ có ảnh đi NEED_INFO và bản quan sát không điền vào tin đã trích (đỏ) — backend/tests/test_image_intake.py (mới) — DoD: backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged, test_unaccented_text_with_image_same_triage_as_text_only, test_image_only_message_needs_info_without_backfill đỏ trước T018, T019 — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm thử viết trước ở fc6f5e70, mã ở 186d373a; thử cho ảnh trọng số 0,4, cộng C, thêm một nguồn, điền số người từ ảnh, cả bốn đều đỏ — bằng chứng: `backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged`, `backend/tests/test_image_intake.py::test_unaccented_text_with_image_same_triage_as_text_only`, `backend/tests/test_image_intake.py::test_image_only_message_needs_info_without_backfill` Phá thử 25/12 (Claude, Minh chưa rà): cố ý đặt trọng số 0,5, điền số người từ ảnh, thêm mã luật từ ảnh thì từng kiểm thử tương ứng đỏ.
- [x] T014 [P] [US1] [GĐ1] [Vai C] [~2h] Kiểm ảnh gắn vào sự vụ P1 (kể cả ảnh bị cờ đăng lại) không sinh bản ghi TRIAGE hay chuyển trạng thái nào, với _retriage và transition bị thay bằng hàm ném lỗi chỉ trong lúc ImageWorker chạy (sau khi phần văn bản đã xong, để lỗi tự hạ P1 của F11 trên đường văn bản không làm nhiễu kiểm thử); ảnh có ba người trên mái cho tin không nêu người mắc kẹt sinh cờ dấu hiệu tính mạng đứng đầu danh sách cờ, mức không đổi (đỏ) — backend/tests/test_image_intake.py — DoD: backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state và test_life_signal_only_in_image_flags_top_of_review đỏ trước T018 — bằng chứng: đỏ trước ở fc6f5e7 nhưng chỉ ở mức nạp (chưa có `service/images.py`), nên vẫn thử làm hỏng; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: gắn bằng chứng ảnh xong thì xếp mức lại sự vụ (ở service/images.py) thì `tests/test_image_intake.py::test_image_never_changes_priority_or_state` đỏ; cờ ảnh xếp ngược thứ tự, cờ dấu hiệu tính mạng không đứng đầu (ở extraction/image_models.py) thì `tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review` đỏ; luật IMG-L1 không bao giờ gắn cờ dấu hiệu tính mạng trong ảnh (ở fusion/image_checks.py) thì `tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T015 [P] [US1] [GĐ1] [Vai C] [~1.5h] Kiểm bộ mô tả giả trả lần lượt JSON sai, bản quan sát mâu thuẫn, rồi JSON sai: đúng 3 lần gọi, không bản quan sát nào được ghi, có cờ chưa mô tả được ảnh, sự vụ vẫn được xếp mức từ văn bản (đỏ) — backend/tests/test_image_intake.py — DoD: backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review đỏ trước T017 — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm thử viết trước ở fc6f5e70 dùng ngoại lệ dựng sẵn; thêm kiểm thử với chữ thô mô hình trả về (chữ thường, JSON tự mâu thuẫn, JSON cụt) qua máy khách cục bộ; thử nhận JSON hỏng, gọi bốn lần, bỏ cờ đều đỏ — bằng chứng: `backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review`, `backend/tests/test_image_intake.py::test_raw_broken_json_three_times_records_no_observation` Phá thử 25/12 (Claude, Minh chưa rà): cố ý chỉ gọi mô hình một lần thì kiểm thử đỏ.
- [ ] T016 [P] [US1] [GĐ1] [Vai C] [~3h] Thêm ca promptfoo mô tả ảnh mái nhà và nhánh đọc ảnh trong provider; khẳng định theo contracts/vision-output.md mục "Ca promptfoo" — eval/cases/image.yaml (mới), eval/provider.py — DoD: eval/cases/image.yaml#mo-ta-anh-mai-nha chạy được với mô hình cục bộ; ca bị bỏ qua có lý do khi không có mô hình — Cập nhật 24/12 (Claude, Minh chưa rà): phần máy xong: tệp ca, nhánh `run_image` trong provider, bộ chấm `grade_image`, bỏ qua kèm lý do khi không có mô hình hoặc chưa có tệp ảnh (`backend/tests/test_image_eval.py`). Chưa đánh dấu vì DoD đòi chạy với mô hình cục bộ, mà ca `mo-ta-anh-mai-nha` cần ảnh có hai người trên mái của T005
=======
- [x] T013 [P] [US1] [GĐ1] [Vai C] [~2.5h] Kiểm ảnh mái nhà sinh một bằng chứng loại anh có trọng số 0, trạng thái xác minh không đổi; tin không dấu của AC-F21-04 kèm ảnh cho cùng mức và cùng mã luật như tin không ảnh, C và số nguồn không đổi; tin chỉ có ảnh đi NEED_INFO và bản quan sát không điền vào tin đã trích (đỏ) — backend/tests/test_image_intake.py (mới) — DoD: backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged, test_unaccented_text_with_image_same_triage_as_text_only, test_image_only_message_needs_info_without_backfill đỏ trước T018, T019 — bằng chứng: ba kiểm thử nêu ở DoD có trong `backend/tests/test_image_intake.py`, đạt ngày 25/12/2026
- [x] T014 [P] [US1] [GĐ1] [Vai C] [~2h] Kiểm ảnh gắn vào sự vụ P1 (kể cả ảnh bị cờ đăng lại) không sinh bản ghi TRIAGE hay chuyển trạng thái nào, với _retriage và transition bị thay bằng hàm ném lỗi chỉ trong lúc ImageWorker chạy (sau khi phần văn bản đã xong, để lỗi tự hạ P1 của F11 trên đường văn bản không làm nhiễu kiểm thử); ảnh có ba người trên mái cho tin không nêu người mắc kẹt sinh cờ dấu hiệu tính mạng đứng đầu danh sách cờ, mức không đổi (đỏ) — backend/tests/test_image_intake.py — DoD: backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state và test_life_signal_only_in_image_flags_top_of_review đỏ trước T018 — bằng chứng: đỏ trước ở fc6f5e7 nhưng chỉ ở mức nạp (chưa có `service/images.py`), nên vẫn thử làm hỏng; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: gắn bằng chứng ảnh xong thì xếp mức lại sự vụ (ở service/images.py) thì `tests/test_image_intake.py::test_image_never_changes_priority_or_state` đỏ; cờ ảnh xếp ngược thứ tự, cờ dấu hiệu tính mạng không đứng đầu (ở extraction/image_models.py) thì `tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review` đỏ; luật IMG-L1 không bao giờ gắn cờ dấu hiệu tính mạng trong ảnh (ở fusion/image_checks.py) thì `tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T015 [P] [US1] [GĐ1] [Vai C] [~1.5h] Kiểm bộ mô tả giả trả lần lượt JSON sai, bản quan sát mâu thuẫn, rồi JSON sai: đúng 3 lần gọi, không bản quan sát nào được ghi, có cờ chưa mô tả được ảnh, sự vụ vẫn được xếp mức từ văn bản (đỏ) — backend/tests/test_image_intake.py — DoD: backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review đỏ trước T017 — bằng chứng: `backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review` đạt ngày 25/12/2026
- [ ] T016 [P] [US1] [GĐ1] [Vai C] [~3h] Thêm ca promptfoo mô tả ảnh mái nhà và nhánh đọc ảnh trong provider; khẳng định theo contracts/vision-output.md mục "Ca promptfoo" — eval/cases/image.yaml (mới), eval/provider.py — DoD: eval/cases/image.yaml#mo-ta-anh-mai-nha chạy được với mô hình cục bộ; ca bị bỏ qua có lý do khi không có mô hình
>>>>>>> 31326bb51cbb28431d41b704629e43c6fc89e03e

### Cài đặt

- [x] T017 [US1] [GĐ1] [Vai C] [~4h] Viết VisionClient, OllamaVisionClient gửi images và format JSON Schema tới /api/chat, FakeVisionClient, describe_image với validator ngữ nghĩa và tối đa 2 lần thử lại, thu nhỏ ảnh trước khi gửi, câu lệnh tiếng Việt có VISION_PROMPT_VERSION — backend/src/cuunan/extraction/vision.py (mới) — DoD: T015 xanh; không có lớp client đám mây nào cho ảnh — bằng chứng: backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T018 [US1] [GĐ1] [Vai B] [~4h] Viết ImageWorker ở chế độ đồng bộ: mô tả ảnh, dựng EvidenceItem loại anh trọng số 0 theo data-model.md mục 6, luật dấu hiệu tính mạng IMG-L1, ghi IMAGE:RECEIVED, IMAGE:DESCRIBED, IMAGE:FLAG; không gọi transition, _walk, _retriage, _open_review — backend/src/cuunan/service/images.py (mới), backend/src/cuunan/fusion/image_checks.py (mới) — DoD: T013, T014 xanh; backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition vẫn xanh — bằng chứng: làm ở PR #132 (186d373); kèm kiểm thử T013, T014 viết thay Vai C. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T019 [US1] [GĐ1] [Vai B] [~3h] Thêm ImageIn, MessageIn.images (text được rỗng khi có ảnh), MessageOut.image_ids; ingest lưu ảnh trước khi lấy khóa, ghi RawMessage.attachments và xếp việc ảnh sau khi nhả khóa — backend/src/cuunan/api/schemas.py, backend/src/cuunan/api/main.py, backend/src/cuunan/service/center.py — DoD: T013 xanh; backend/tests/test_api.py::test_post_message_and_ticket và backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault vẫn xanh — bằng chứng: làm ở PR #132 (186d373 phần lõi, 0ca42a3 phần API). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

**Điểm dừng**: một tin kèm ảnh có bản quan sát trong sổ bằng chứng; có thể demo bằng bộ mô tả giả.

---

## Phase 4: User Story 2 — Phát hiện ảnh đăng lại, ảnh trùng và ảnh không khớp [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: cờ có lý do cho ảnh đăng lại, ảnh trùng, ảnh chụp trước sự vụ, ảnh không khớp lời kể; không tự gộp, không
thêm nguồn, không loại tin.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_image_checks.py tests/test_image_hash.py`

### Kiểm thử (viết trước)

- [x] T020 [P] [US2] [GĐ1] [Vai C] [~2h] Kiểm ảnh trùng dấu vân tay với ảnh của sự vụ cũ hơn 24 giờ có cờ có thể là ảnh đăng lại và sự vụ vẫn ở hàng đợi; tin mẫu hình S1-0062 kèm ảnh có khung chụp màn hình có cờ, không vào REJECTED, giữ mã luật tính mạng nếu đã kích hoạt (đỏ) — backend/tests/test_image_checks.py (mới) — DoD: backend/tests/test_image_checks.py::test_repost_older_than_24h_flagged_and_kept_in_queue và test_s1_0062_style_reshare_image_not_rejected đỏ trước T022 — bằng chứng: `backend/tests/test_image_checks.py::test_repost_older_than_24h_flagged_and_kept_in_queue`; `backend/tests/test_image_checks.py::test_s1_0062_style_reshare_image_not_rejected`
- [x] T021 [P] [US2] [GĐ1] [Vai C] [~2.5h] Kiểm cùng ảnh từ số 0900000101 và 0900000102 ở hai thôn trong 30 phút không gộp sự vụ và có liên kết ở cả hai; trong cùng sự vụ thì không tăng số nguồn; ảnh chụp tháng 10 năm 2023 có cờ chụp trước sự vụ, ảnh không có thời điểm chụp thì không; lời kể ngập tới mái mà ảnh không thấy nước có cờ không khớp (đỏ) — backend/tests/test_image_checks.py — DoD: backend/tests/test_image_checks.py::test_same_image_two_hamlets_not_merged_not_extra_source, test_capture_time_before_event_flagged, test_image_contradicting_text_flagged đỏ trước T022, T023 — bằng chứng: `backend/tests/test_image_checks.py::test_same_image_two_hamlets_not_merged_not_extra_source`; `backend/tests/test_image_checks.py::test_capture_time_before_event_flagged`; `backend/tests/test_image_checks.py::test_image_contradicting_text_flagged`

### Cài đặt

- [x] T022 [US2] [GĐ1] [Vai C] [~3h] Tra ảnh trùng bằng quét tuyến tính dấu vân tay; cờ co_the_dang_lai khi sự vụ kia có tin đầu tiên cũ hơn 24 giờ; liên kết trung_anh_su_vu_khac trong 24 giờ; cờ từ repost_signs của mô hình ghi rõ nguồn; ảnh trùng sha256 trong cùng sự vụ không sinh gì — backend/src/cuunan/fusion/image_checks.py — DoD: T020 xanh; vế "không gộp" của T021 xanh; backend/tests/test_dedup.py vẫn xanh — bằng chứng: backend/src/cuunan/fusion/image_checks.py; `backend/tests/test_image_checks.py::test_repost_older_than_24h_flagged_and_kept_in_queue`
- [x] T023 [US2] [GĐ1] [Vai C] [~3h] Kiểm thời điểm chụp (UTC+7, sau thời điểm nhận quá 10 phút thì không hợp lệ, trước tin đầu tiên quá 24 giờ thì cờ); bảng luật đối chiếu IMG-R1, IMG-R2, IMG-R3 theo research.md R-07, công khai ở /api/meta — backend/src/cuunan/fusion/image_checks.py, backend/src/cuunan/api/main.py — DoD: test_capture_time_before_event_flagged và test_image_contradicting_text_flagged xanh — bằng chứng: backend/tests/test_image_checks.py::test_capture_time_before_event_flagged (9bbf62b), backend/tests/test_image_checks.py::test_image_contradicting_text_flagged (9bbf62b); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T024 [US2] [GĐ1] [Vai C] [~2h] Viết image_origin_key cho bộ đếm nguồn của F10 (tin mang ảnh trùng với ảnh của tin sớm hơn trả mã tin sớm nhất); phối hợp chủ F10 khi gộp khóa người quan sát gốc; không sửa dòng đếm nguồn ở dedup.py — backend/src/cuunan/fusion/image_checks.py — DoD: backend/tests/test_image_checks.py::test_same_image_two_hamlets_not_merged_not_extra_source xanh cả vế cùng sự vụ — bằng chứng: `backend/tests/test_image_checks.py::test_forwarded_image_in_one_incident_is_not_a_second_source`; `backend/tests/test_image_checks.py::test_featureless_images_do_not_merge_two_observers`; `backend/tests/test_image_checks.py::test_similar_looking_scenes_stay_two_sources`; `backend/tests/test_image_checks.py::test_forwarded_picture_after_restart_is_not_a_new_source`; đếm nguồn chỉ nhận cùng tệp, hoặc ảnh đủ chi tiết có dấu vân tay cách ≤ 6 bit và so từng ô ảnh thu nhỏ khớp (ngưỡng [Mục tiêu], mới đo trên ảnh dựng)

**Điểm dừng**: ảnh cũ và ảnh trùng hiện thành cờ; chưa có giao diện.

---

## Phase 5: User Story 3 — Xử lý ảnh khi mất mạng và không gửi ảnh ra ngoài [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: ảnh chỉ dùng mô hình cục bộ; luật chính sách chặn đề nghị gửi ảnh ra mô hình đám mây; mô hình chậm không
chặn bàn trực.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_image_offline.py tests/policy/test_pol_003_cloud_pii.py`

### Kiểm thử (viết trước)

- [x] T025 [P] [US3] [GĐ1] [Vai B] [~3h] Kiểm với ổ cắm mạng bị chặn trừ 127.0.0.1: ảnh được mô tả bằng máy chủ mô hình giả cục bộ; với vision_timeout_s = 1 và bộ mô tả giả chậm 5 giây, tin vẫn có mã phiếu ngay, GET /api/incidents trả lời dưới 1 giây, ảnh hết thời gian thì có cờ chưa mô tả được ảnh (đỏ) — backend/tests/test_image_offline.py (mới) — DoD: backend/tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked và test_model_timeout_does_not_block_text_or_console đỏ trước T028 — bằng chứng: làm ở PR #132 (05f92d4); kiểm thử viết sau mã, không đỏ trước. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T026 [P] [US3] [GĐ1] [Vai B] [~2h] Kiểm POL-003 chặn GOI_LLM_DAM_MAY có images hoặc data:image/; ở ONLINE có cấu hình mô hình đám mây cho văn bản, xử lý ảnh không có lệnh mạng nào ra ngoài máy; cấu hình mô hình ảnh có tên mang hậu tố đám mây (:cloud, -cloud) bị từ chối lúc khởi động (đỏ) — backend/tests/policy/test_pol_003_cloud_pii.py, backend/tests/test_image_offline.py — DoD: backend/tests/policy/test_pol_003_cloud_pii.py::test_cloud_call_with_image_blocked, backend/tests/test_image_offline.py::test_image_never_sent_to_cloud_online và backend/tests/test_image_offline.py::test_cloud_suffixed_vision_model_rejected đỏ trước T027, T029 — bằng chứng: phần luật (test_cloud_call_with_image_blocked) ở PR #130; hai ca test_image_offline.py chờ T017, T028; phần còn lại làm ở PR #132 (05f92d4). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T027 [US3] [GĐ1] [Vai B] [~2h] Mở rộng POL-003 cho ảnh, tăng POLICY_VERSION, cập nhật mô tả luật trong tài liệu chính sách; phối hợp chủ F18 — backend/src/cuunan/policy/rules/pol_003_cloud_pii.py, docs/POLICY.md — DoD: T026 xanh; backend/tests/policy/test_pol_003_cloud_pii.py::test_masked_text_allowed vẫn xanh Cập nhật 16/12 (Minh): làm ở PR #130, policy-2026.12.16.1; chờ chủ F18 rà. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: chủ F18 duyệt 19/12/2026; `backend/tests/policy/test_pol_003_cloud_pii.py::test_cloud_call_with_image_blocked`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_masked_text_allowed`
- [x] T028 [US3] [GĐ1] [Vai B] [~4h] Chạy ImageWorker bằng một luồng nền và hàng đợi; gọi mô hình không giữ store.lock, chỉ lấy khóa khi ghi; giới hạn vision_timeout_s; phát sự kiện image và image_flag; khi khởi động, xếp lại ảnh chưa có quan sát hay cờ; giữ chế độ đồng bộ cho phát lại — backend/src/cuunan/service/images.py — DoD: T025 xanh; không kiểm thử cũ nào đỏ Cập nhật 16/12 (Minh): làm ở PR #132 (186d373 luồng nền, 0ca42a3 API dùng luồng nền); chưa xếp lại khi khởi động vì kho GĐ1 còn trong bộ nhớ — bằng chứng: backend/tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked, backend/tests/test_image_offline.py::test_model_timeout_does_not_block_text_or_console; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T029 [US3] [GĐ1] [Vai C] [~2h] Khóa bộ đệm mô tả ảnh theo sha256, mô hình, VISION_PROMPT_VERSION; lần sau mang nhãn cached; chỉ đệm quan sát hợp lệ; validator cấu hình từ chối địa chỉ mô hình ảnh ngoài danh sách máy cục bộ (localhost, host.docker.internal, dịch vụ ollama của compose) và tên mô hình ảnh mang hậu tố đám mây; không làm lại phần văn bản do F18 sửa — backend/src/cuunan/extraction/llm.py, backend/src/cuunan/extraction/vision.py, backend/src/cuunan/config.py — DoD: test_image_described_by_local_model_with_network_blocked kiểm cả lần thứ hai mang nhãn cached và xanh; backend/tests/test_image_offline.py::test_cloud_suffixed_vision_model_rejected xanh; backend/tests/test_extraction_service.py::test_live_then_cached vẫn xanh — bằng chứng: backend/tests/test_image_offline.py::test_cloud_suffixed_vision_model_rejected (5f69490), backend/tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked (05f92d4), backend/tests/test_extraction_service.py::test_live_then_cached (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: F21 chạy được ở OFFLINE trên laptop demo; ảnh không có đường ra ngoài.

---

## Phase 6: User Story 4 — Cán bộ trực xem ảnh, bản quan sát và kết luận về cờ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: khối "Ảnh" trên bàn trực, điểm cuối xem ảnh và ghi kết luận cờ có kiểm vai; vị trí trong ảnh chỉ là gợi
ý.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_api.py` và `cd web && pnpm test:e2e`

### Kiểm thử (viết trước)

- [x] T030 [P] [US4] [GĐ1] [Vai B] [~3h] Kiểm gửi tin kèm ảnh qua API rồi mở chi tiết: có images với quan sát, câu Mô tả do máy tạo, có thể sai, nhãn nguồn, cờ, geo_hint_vi; trang tra cứu mã phiếu không có ảnh; GET /api/media cần vai truc_xa hoặc chi_huy; ghi kết luận cờ cho đúng một bản ghi IMAGE:FLAG_REVIEWED, mức, trạng thái, C không đổi, doi_truong nhận 403, thiếu tiêu đề nhận 401 (đỏ) — backend/tests/test_api.py — DoD: backend/tests/test_api.py::test_image_upload_and_detail_view và test_flag_review_requires_role_and_logs_once đỏ trước T032 — bằng chứng: làm ở PR #132 (839185d đỏ). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [ ] T031 [P] [US4] [GĐ1] [Vai D] [~3h] Kiểm thử đầu cuối: gửi tin kèm ảnh trên form, mở chi tiết trên bàn trực, thấy khối Ảnh, nhãn tiếng Việt có dấu, câu cảnh báo, cờ, ghi kết luận cờ — web/e2e/image-evidence.spec.ts (mới) — DoD: kiểm thử đỏ trước T033, xanh sau T033, T034

### Cài đặt

- [x] T032 [US4] [GĐ1] [Vai B] [~4h] Thêm GET /api/media/{image_id}, GET /api/image-flags, POST /api/image-flags/{flag_id}/review theo contracts/image-api.md; kiểm vai tại chỗ cho tới khi F26 thay; khối images trong incident_view chi tiết, image_count và open_image_flags trong danh sách; che số điện thoại trong ghi chú — backend/src/cuunan/api/main.py, backend/src/cuunan/api/schemas.py, backend/src/cuunan/service/views.py — DoD: T030 xanh; backend/tests/test_api.py::test_actions_need_identity_and_role vẫn xanh — bằng chứng: làm ở PR #132 (0ca42a3). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [ ] T033 [US4] [GĐ1] [Vai D] [~4h] Viết khối Ảnh trong chi tiết sự vụ: ảnh, bản quan sát, câu Mô tả do máy tạo, có thể sai, nhãn nguồn và chế độ, cờ kèm lý do, nút ghi kết luận; thêm nhãn mức nước, loại cờ, kết luận vào từ vựng; chạy pnpm gen:api — web/src/components/console/image-evidence.tsx (mới), web/src/components/console/incident-detail.tsx, web/src/lib/vocab.ts — DoD: pnpm lint, pnpm typecheck xanh; T031 xanh phần bàn trực
- [ ] T034 [US4] [GĐ1] [Vai D] [~3h] Thêm ô chọn ảnh tùy chọn trên form người dân (tối đa 3 ảnh, chặn ảnh quá cỡ ở phía người dùng, câu ảnh không bắt buộc); phối hợp chủ F05 — web/src/components/citizen-portal.tsx — DoD: T031 xanh phần form; gửi tin không ảnh vẫn chạy như cũ
- [x] T035 [US4] [GĐ1] [Vai B] [~2h] Đưa dòng vị trí ghi trong ảnh vào chi tiết sự vụ dưới dạng gợi ý, không trả tọa độ, không gọi set_location; chỉ truc_xa và chi_huy xem được tọa độ qua kho dữ liệu cá nhân — backend/src/cuunan/service/views.py — DoD: backend/tests/test_image_media.py::test_gps_metadata_moved_to_vault_as_suggestion xanh cả vế không tự đặt vị trí — bằng chứng: làm ở PR #132 (0ca42a3): geo_hint_vi không kèm tọa độ, không gọi set_location. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

**Điểm dừng**: cán bộ trực xem và kết luận được cờ ảnh; demo được trọn US1–US4.

---

## Phase 7: User Story 5 — Đo chất lượng mô tả ảnh và an toàn trên tập giữ riêng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bảng kết quả trên tập giữ riêng có khoảng tin cậy và chỉ số an toàn; phát lại đầu–cuối có ảnh.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_image_eval.py tests/test_replay.py`

### Kiểm thử (viết trước)

- [x] T036 [P] [US5] [GĐ1] [Vai C] [~2h] Kiểm lệnh đánh giá trên 6 ảnh dựng tay có đáp án: độ chính xác từng trường, độ chính xác và độ nhạy ảnh trùng có khoảng tin cậy Wilson 95%, nhãn tập giữ riêng chỉ khi mã băm khớp tệp niêm phong, danh sách ca hỏng (đỏ) — backend/tests/test_image_eval.py (mới) — DoD: backend/tests/test_image_eval.py::test_report_has_ci_and_heldout_label đỏ trước T039 — Cập nhật 24/12 (Claude, Minh chưa rà): viết và chạy đỏ trước khi có lệnh; 6 hình vẽ có 1 ảnh trùng tìm ra, 1 bỏ sót, 1 báo nhầm, khoảng Wilson tính tay; thử làm hỏng bảy chỗ (nhãn giữ riêng, băm ảnh, mẫu số, nhóm ảnh trùng, đo lần hai, khoảng tin cậy, mô hình không trả lời) đều đỏ — bằng chứng: `backend/tests/test_image_eval.py::test_report_has_ci_and_heldout_label`
- [x] T037 [P] [US5] [GĐ1] [Vai E] [~2h] Kiểm phát lại kịch bản có ảnh: ca tính mạng kèm ảnh đăng lại, ảnh không khớp, ảnh chụp trước sự vụ; không ca tính mạng nào bị hạ mức hay vào REJECTED do ảnh; chuỗi nhật ký hợp lệ (đỏ) — backend/tests/test_replay.py — DoD: backend/tests/test_replay.py::test_image_flags_never_downgrade_life_cases đỏ trước T040; backend/tests/test_replay.py::test_s1_scenario_safety_bar vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm thử so hai lượt phát, một có ảnh và một bỏ hết ảnh, trên 7 tin P1 trong đó 6 tin kèm ảnh; mô tả ảnh lấy từ nhãn viết sẵn, không gọi mô hình; thử cho ảnh đẩy ca vào REJECTED, bỏ ảnh khi phát, bỏ đếm ca mất, ca bị loại, ca bị hạ, cả năm đều đỏ — bằng chứng: `backend/tests/test_replay.py::test_image_flags_never_downgrade_life_cases`, `backend/tests/test_replay.py::test_life_case_lost_or_lowered_with_an_image_is_counted`, `backend/tests/test_replay.py::test_s1_scenario_safety_bar`

### Cài đặt

- [ ] T038 [US5] [GĐ1] [Vai E] [~4h] Dựng tập giữ riêng ít nhất 60 ảnh, người dựng khác bộ phát triển, có biến thể đăng lại; nhãn theo data-model.md; niêm phong bằng SHA256SUMS commit trước lần chạy đầu; ảnh có người chỉ commit khi có văn bản đồng ý — eval/images/heldout/README.md (mới) — DoD: SHA256SUMS và labels.jsonl đã commit; Vai A xác nhận đồng ý; không dùng tập này để chỉnh câu lệnh — Cập nhật 24/12 (Claude, Minh chưa rà): định dạng tệp nhãn mà `eval/image_eval.py` đọc: mỗi dòng `file`, `sha256`, `fields`, `duplicate_of`, như `data/scenarios/S5-anh-kem-tin-2025-11/image_labels.jsonl`. Đóng băng bằng `eval/freeze.py --add` tệp nhãn vào `eval/FROZEN.md`: nhãn giữ sha256 của từng ảnh nên không cần thêm SHA256SUMS
- [ ] T039 [US5] [GĐ1] [Vai C] [~4h] Viết lệnh đánh giá: chạy mô tả ảnh và dấu vân tay trên tập, tính độ chính xác từng trường, độ chính xác và độ nhạy ảnh trùng, khoảng tin cậy Wilson 95%, ghi bảng Markdown có nhãn tập giữ riêng, commit, phiên bản câu lệnh — eval/image_eval.py (mới) — DoD: T036 xanh; bảng chạy thật ghi vào docs của F24 sau khi Vai A duyệt — Cập nhật 24/12 (Claude, Minh chưa rà): lệnh `eval/image_eval.py` xong và T036 xanh. Chưa đánh dấu vì DoD còn bảng chạy thật: cần tập giữ riêng của T038, mô hình đọc ảnh trên máy và Vai A duyệt
- [x] T040 [US5] [GĐ1] [Vai E] [~3h] Cho bộ đọc kịch bản đọc attachments: đường dẫn có tệp thật thì chuyển thành ảnh, synthetic:// không có tệp thì bỏ qua như cũ; thêm kịch bản phát lại nhỏ có ảnh của bộ phát triển; chỉ số life_cases_downgraded_or_rejected_by_image trong cuunan-replay --json — backend/src/cuunan/replay/scenario.py, backend/src/cuunan/replay/runner.py, data/media/dev/replay-anh.jsonl (mới) — DoD: T037 xanh; backend/tests/test_image_placeholders.py::test_s1_media_placeholders_ignored_and_reshares_stay_in_queue vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): kịch bản có ảnh đặt ở `data/scenarios/S5-anh-kem-tin-2025-11/` thay cho `data/media/dev/replay-anh.jsonl` để dùng chung bộ kiểm và lệnh phát lại; là tập phát triển, ảnh vẽ bằng mã; chỉ số của S1 và S3 trước và sau thay đổi giống nhau — bằng chứng: `backend/src/cuunan/replay/attachments.py`, `backend/src/cuunan/replay/image_report.py`, `backend/tests/test_replay.py`, `backend/tests/test_scenario_files.py`, `backend/tests/test_image_placeholders.py`

**Điểm dừng**: có số đo công bố được cho buổi Chung kết, kèm khoảng tin cậy và nhãn tập giữ riêng.

---

## Phase 8: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T041 [GĐ1] [Vai B] [~2h] Thêm cột phash, captured_at, geo_ref, position vào bảng media; thêm bảng image_observation, image_flag theo data-model.md mục 9; phối hợp chủ F01 — infra/db/schema.sql — DoD: backend/tests/test_schema_sql.py xanh; không đổi kiểu evidence_type Cập nhật 16/12 (Minh): làm ở PR #130 (df71c3e); giá trị viết bằng CHECK trên text, chưa thành ENUM vì chờ T008; chờ chủ F01 rà. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: chủ F01 duyệt 19/12/2026; `infra/db/schema.sql` bảng `image_observation`, `image_flag`, cột `phash` của `media`; `backend/tests/test_schema_sql.py`
- [ ] T042 [GĐ1] [Vai A] [~1h] Khai báo AI cho mã F21, mô hình đọc ảnh và công cụ tạo ảnh tổng hợp; ghi mô hình đọc ảnh vào thẻ mô hình của gói minh bạch (F28) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho phần GĐ1 của F21; python tools/check_licenses.py sạch
- [ ] T043 [GĐ1] [Vai E] [~1.5h] Chạy quickstart.md bước 1, 2, 3, 5 trên máy đủ bộ nhớ ở OFFLINE; đo SC-001 trên bộ ảnh phát triển; sửa cột Hiện trạng của spec theo kết quả thật — specs/021-image-intake/quickstart.md — DoD: Hiện trạng ghi commit mới; python tools/check_specs.py --strict specs/021-image-intake báo 0 lỗi

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

F21 không có phạm vi GĐ0 (`docs/FEATURES.md` mục 2), nên khối này chỉ có 2 việc, tổng 1,5h: Vai A 0,5h, Vai E 1h. Cả
hai cắt được mà không ảnh hưởng buổi demo; nếu cắt thì đổi nhãn sang [GĐ1] và chuyển khối. Ba lỗi an toàn chạm tới ảnh
không thuộc F21 và không được sửa trong F21:

- bước xếp lại tự hạ P1: F01, F11;
- giữ khóa kho lúc gọi mô hình: F03, F07;
- đếm nguồn theo số điện thoại: F10.

Buổi demo 12/12 không nhắc tới mô tả ảnh (AG8).

- T001 · Vai A · ~0.5h · khai báo AI cho bản nháp F21
- T002 · Vai E · ~1h · kiểm thử tệp ảnh giữ chỗ của S1 bị bỏ qua, tin chia sẻ lại vẫn ở hàng đợi (khóa hành vi)

### GĐ1 (13/12 → 07/01)

Tuần theo báo cáo mục 10.2; đóng băng mã Chung kết ngày 05/01/2027. Tổng GĐ1 112h: Vai A 3h, Vai B 36h, Vai C 48,5h,
Vai D 10h, Vai E 14,5h. Con số này vượt cỡ M của danh mục (câu hỏi số 4 ở research.md). Nếu không đổi cỡ, cắt theo thứ tự:

1. T038, T039, T036: tập giữ riêng và bảng đo. Giữ T037, T040 vì đó là chỉ số an toàn.
2. T034: ô chọn ảnh trên form; ảnh chỉ vào qua bot của F05.
3. T035 và phần ghi kết luận của T032, T033: bàn trực chỉ hiện cờ.

Không cắt T013, T014, T015, T017, T018, T019, T025, T026, T027, T028.

- T003 · Vai C · ~3h · đo mô hình đọc ảnh trên laptop demo (tuần 1)
- T004 · Vai B · ~1h · thêm Pillow, kiểm giấy phép (tuần 1)
- T005 · Vai E · ~4h · bộ ảnh phát triển và datasheet (tuần 1)
- T006 · Vai A · ~2h · rà đồng ý, giấy phép mô hình và dữ liệu (tuần 1)
- T007 · Vai C · ~2h · kiểm thử hợp đồng ảnh (đỏ) (tuần 1)
- T008 · Vai C · ~3h · hợp đồng ảnh và validator (tuần 1)
- T009 · Vai B · ~2h · kiểm thử kho ảnh (đỏ) (tuần 1)
- T010 · Vai B · ~4h · kho ảnh xóa EXIF, GPS vào kho dữ liệu cá nhân (tuần 1)
- T011 · Vai C · ~2h · kiểm thử dấu vân tay (đỏ) (tuần 1)
- T012 · Vai C · ~3h · dấu vân tay 64 bit (tuần 1)
- T013 · Vai C · ~2.5h · kiểm thử bằng chứng ảnh, mức không đổi, tin chỉ có ảnh (đỏ) (tuần 2)
- T014 · Vai C · ~2h · kiểm thử ảnh không đổi mức, cờ dấu hiệu tính mạng (đỏ) (tuần 2)
- T015 · Vai C · ~1.5h · kiểm thử thử lại tối đa 2 lần (đỏ) (tuần 2)
- T016 · Vai C · ~3h · ca promptfoo mô tả ảnh (tuần 2)
- T017 · Vai C · ~4h · client mô hình đọc ảnh, validator, thử lại (tuần 2)
- T018 · Vai B · ~4h · ImageWorker đồng bộ, bằng chứng, nhật ký (tuần 2)
- T019 · Vai B · ~3h · cổng tiếp nhận nhận ảnh (tuần 2)
- T020 · Vai C · ~2h · kiểm thử ảnh đăng lại (đỏ) (tuần 2)
- T021 · Vai C · ~2.5h · kiểm thử ảnh trùng, thời điểm chụp, không khớp (đỏ) (tuần 2)
- T022 · Vai C · ~3h · tra ảnh trùng, cờ đăng lại, liên kết (tuần 3)
- T023 · Vai C · ~3h · thời điểm chụp, bảng luật đối chiếu (tuần 3)
- T024 · Vai C · ~2h · khóa người quan sát gốc cho F10 (tuần 3)
- T025 · Vai B · ~3h · kiểm thử mất mạng, mô hình chậm (đỏ) (tuần 2)
- T026 · Vai B · ~2h · kiểm thử chặn gửi ảnh ra mô hình đám mây, từ chối mô hình ảnh hậu tố đám mây (đỏ) (tuần 2)
- T027 · Vai B · ~2h · mở rộng POL-003 cho ảnh (tuần 2)
- T028 · Vai B · ~4h · luồng nền ngoài khóa kho (tuần 3)
- T029 · Vai C · ~2h · bộ đệm theo sha256, nhãn cached (tuần 3)
- T030 · Vai B · ~3h · kiểm thử API ảnh và kết luận cờ (đỏ) (tuần 3)
- T031 · Vai D · ~3h · kiểm thử đầu cuối khối Ảnh (tuần 3)
- T032 · Vai B · ~4h · điểm cuối ảnh, cờ, kết luận (tuần 3)
- T033 · Vai D · ~4h · khối Ảnh trên bàn trực (tuần 3)
- T034 · Vai D · ~3h · ô chọn ảnh trên form người dân (tuần 4)
- T035 · Vai B · ~2h · gợi ý vị trí trong ảnh (tuần 4)
- T036 · Vai C · ~2h · kiểm thử lệnh đánh giá (đỏ) (tuần 3)
- T037 · Vai E · ~2h · kiểm thử phát lại có ảnh (đỏ) (tuần 3)
- T038 · Vai E · ~4h · tập giữ riêng niêm phong (tuần 3)
- T039 · Vai C · ~4h · lệnh đánh giá có khoảng tin cậy (tuần 4)
- T040 · Vai E · ~3h · bộ đọc kịch bản đọc ảnh, kịch bản phát lại có ảnh (tuần 4)
- T041 · Vai B · ~2h · lược đồ bảng ảnh, quan sát, cờ (tuần 4)
- T042 · Vai A · ~1h · khai báo AI phần GĐ1, thẻ mô hình (tuần 4)
- T043 · Vai E · ~1.5h · chạy quickstart, đo SC-001, cập nhật Hiện trạng (tuần 4)

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F21-01 | `backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged`, `backend/tests/test_image_intake.py::test_image_only_message_needs_info_without_backfill`, `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback` | T013, T018 |
| AC-F21-02 | `backend/tests/test_image_checks.py::test_repost_older_than_24h_flagged_and_kept_in_queue`, `backend/tests/test_image_hash.py::test_phash_robust_to_recompress_and_crop` | T011, T012, T020, T022 |
| AC-F21-03 | `backend/tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked` | T025, T028, T029 |
| AC-F21-04 | `backend/tests/test_image_intake.py::test_unaccented_text_with_image_same_triage_as_text_only`, `backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged`, `backend/tests/test_image_eval.py::test_image_case_goes_through_the_intake_pipeline`; `eval/cases/image.yaml#mo-ta-anh-mai-nha` (chờ ảnh T005) | T013, T016, T019 |
| AC-F21-05 | `backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state` | T014, T018 |
| AC-F21-06 | `backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review`, `backend/tests/test_image_intake.py::test_raw_broken_json_three_times_records_no_observation` | T015, T017 |
| AC-F21-07 | `backend/tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review` | T014, T018 |
| AC-F21-08 | `backend/tests/test_image_checks.py::test_s1_0062_style_reshare_image_not_rejected`, `backend/tests/test_image_placeholders.py::test_s1_media_placeholders_ignored_and_reshares_stay_in_queue` (khóa hành vi) | T002, T020, T022 |
| AC-F21-09 | `backend/tests/test_image_checks.py::test_same_image_two_hamlets_not_merged_not_extra_source`, `backend/tests/test_image_checks.py::test_forwarded_image_in_one_incident_is_not_a_second_source` | T021, T022, T024 |
| AC-F21-10 | `backend/tests/test_image_checks.py::test_capture_time_before_event_flagged` | T021, T023 |
| AC-F21-11 | `backend/tests/test_image_checks.py::test_image_contradicting_text_flagged` | T021, T023 |
| AC-F21-12 | `backend/tests/policy/test_pol_003_cloud_pii.py::test_cloud_call_with_image_blocked`, `backend/tests/test_image_offline.py::test_image_never_sent_to_cloud_online`, `backend/tests/test_image_offline.py::test_cloud_suffixed_vision_model_rejected` | T026, T027, T029 |
| AC-F21-13 | `backend/tests/test_image_offline.py::test_model_timeout_does_not_block_text_or_console` | T025, T028 |
| AC-F21-14 | `backend/tests/test_api.py::test_image_upload_and_detail_view`; `web/e2e/image-evidence.spec.ts` (sẽ viết) | T030, T031, T032, T033 |
| AC-F21-15 | `backend/tests/test_api.py::test_flag_review_requires_role_and_logs_once` | T030, T032 |
| AC-F21-16 | `backend/tests/test_image_media.py::test_gps_metadata_moved_to_vault_as_suggestion`, `backend/tests/test_image_intake.py::test_place_written_in_the_image_is_only_a_hint` | T009, T010, T035 |
| AC-F21-17 | `backend/tests/test_image_eval.py::test_report_has_ci_and_heldout_label`, `backend/tests/test_image_eval.py::test_changed_labels_or_picture_stop_before_any_number`, `backend/tests/test_image_eval.py::test_held_out_set_is_measured_once_per_prompt_version` | T036, T038, T039 |
| AC-F21-18 | `backend/tests/test_replay.py::test_image_flags_never_downgrade_life_cases`, `backend/tests/test_replay.py::test_life_case_lost_or_lowered_with_an_image_is_counted` | T037, T040 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phụ thuộc ngoài F21** (không làm trùng, chỉ chờ hoặc phối hợp):
  - F01: duyệt ba hợp đồng mới trước khi chuyển vào `domain/`; validator "bằng chứng loại ảnh có trọng số 0"; lược đồ
    (T041). Bản sửa lỗi xếp lại tự hạ P1 (F01, F11) không chặn F21, vì F21 không gọi `_retriage` (T014 kiểm điều này).
  - F03: hàng "Cần người xem" chung (tiêu chí GĐ1 về hàng này trong spec F03). Chưa có thì F21 dùng `/api/image-flags`
    làm hàng tạm (T032). Lỗi giữ khóa kho lúc gọi mô hình do F03, F07 sửa; T028 không phụ thuộc bản sửa đó.
  - F05 (đang làm, chưa lên GitHub): bot nhận ảnh và ô chọn ảnh trên form (T034 phối hợp).
  - F07: dùng chung `JsonCache` (T029 tách hàm khóa, không đổi khóa văn bản).
  - F09: trùng ảnh không là căn cứ tự gộp; T022 không sửa `fusion/dedup.py`.
  - F10: khóa người quan sát gốc (GĐ1 của F10) nhận `image_origin_key` (T024).
  - F18: duyệt phần mở rộng POL-003 (T027).
  - F24: chỉ số "số ca bị hạ mức oan" và nơi công bố bảng đo (T039).
  - F26 (spec chính ở PR #11): đăng nhập và phân quyền thay phần kiểm vai tại chỗ (T032).
  - F15 (spec chính ở PR #8): không gửi ảnh trong thẻ nhiệm vụ.
  - Gợi ý địa chỉ và vị trí ứng viên ở ONLINE đang làm — nhánh feat/goong-geo. F21 không gửi vị trí trong ảnh tới nhánh
    đó; T035 chỉ hiện gợi ý.
- **Trong F21**:
  - T003 trước T017 (chọn mô hình); T004 trước T010, T012; T005 trước T016; T006 trước T005 được commit.
  - T007 trước T008; T009 trước T010; T011 trước T012.
  - T008, T010, T012 trước mọi việc của Phase 3–7.
  - T013, T014, T015 trước T017, T018, T019; T017 trước T018.
  - T020, T021 trước T022, T023; T022 trước T024.
  - T025, T026 trước T027, T028; T018 trước T028.
  - T030 trước T032, T035; T031 trước T033, T034.
  - T036, T037 trước T038, T039, T040; T038 trước T039 chạy thật.
- **Song song**: các việc có `[P]` trong cùng phase chỉ thêm hàm kiểm thử mới vào cùng tệp (thêm hàm, không sửa hàm của
  người khác).

## Ví dụ chạy song song (Parallel Example)

```text
11/12 (trước 16:00): Vai A làm T001; Vai E làm T002.
Tuần 1 GĐ1: Vai C làm T003 rồi T007, T011; Vai B làm T004 rồi T009; Vai E làm T005; Vai A làm T006.
Tuần 2 GĐ1: Vai C viết T013, T014, T015 rồi làm T017; Vai B làm T018, T019 rồi viết T025, T026.
Tuần 3 GĐ1: Vai C làm T022, T023, T024, T029; Vai B làm T028, T032; Vai D làm T031, T033; Vai E làm T037, T038.
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0: không viết mã ảnh. Khai báo bản nháp và khóa hành vi với tệp giữ chỗ của S1.
2. GĐ1 tuần 1: đo mô hình trên máy demo trước mọi mã (T003). Nếu không chạy nổi, vẫn làm phần tất định và báo trưởng
   nhóm ngay.
3. GĐ1 tuần 2: US1 với bộ mô tả giả, rồi US3 (luật chặn, luồng nền). Mốc này đã demo được an toàn ở OFFLINE.
4. GĐ1 tuần 3: US2 và US4.
5. GĐ1 tuần 4: US5 và lược đồ. Đóng băng 05/01/2027.

## Ghi chú (Notes)

- Bản nháp chuẩn bị sẵn cho chủ spec (theo #2); chủ spec sửa tự do, kể cả vai và giờ.
- Không có dòng nào trong tasks này sửa `docs/FEATURES.md`, `.specify/` hay `tools/`.
- Mọi tin, ảnh và số điện thoại trong kiểm thử là dữ liệu tổng hợp (0900000xxx) hoặc ảnh dàn dựng có văn bản đồng ý.

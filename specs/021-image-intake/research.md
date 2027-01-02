# Nghiên cứu (Phase 0): F21 — Đầu vào hình ảnh

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi kết luận ở đây dựa trên việc đọc mã, kiểm thử và tài liệu trong repo. Máy soạn bản nháp thiếu bộ nhớ, nên không
chạy bộ kiểm thử và không chạy mô hình đọc ảnh. Mọi con số về thời gian và bộ nhớ là `[Mục tiêu]` hoặc lấy từ báo cáo
dự án; chưa có số đo của đội.

## R-01. Mô hình đọc ảnh cục bộ

- **Hiện trạng**:
  - `OllamaClient` chỉ gửi chữ tới `/api/chat` (`backend/src/cuunan/extraction/llm.py:68-96`).
  - Máy dev dùng `qwen3:1.7b` (`backend/src/cuunan/config.py:48`). Mô hình này không đọc được ảnh.
  - Báo cáo dự án mục 7.2 chọn `gemma4:e4b` cho cả văn bản và ảnh (tải về 6,6–9,5 GB), dùng `gemma4:e2b` nếu thiếu RAM.
  - Mục 7.3 dùng mô hình này để mô tả ảnh thành JSON {mực nước, số người nhìn thấy, trên mái/có thuyền, hư hại, khả năng
    là ảnh đăng lại}.
  - Báo cáo ghi giấy phép Apache cho Gemma 4.
- **Phương án**:
  1. Gửi ảnh tới mô hình đám mây ở ONLINE. Bị loại: trái AG6, xem Clarifications của spec.
  2. Bộ phân loại nhỏ tinh chỉnh trên FloodNet (báo cáo mục 7.3, cột "nâng cấp"). Để GĐ2+, vì cần dữ liệu có nhãn và thời
     gian huấn luyện.
  3. Mô hình đọc ảnh tiếng Việt có giấy phép phi thương mại. Bị loại theo báo cáo mục 7.5 và ADR-0007.
  4. **Chọn**: `gemma4:e4b` qua Ollama, `/api/chat` với `images: [base64]`, `format` = JSON Schema của `VisionFields`,
     `temperature` 0, `think` false. Dự phòng `gemma4:e2b`. Tên mô hình đặt bằng `CUUNAN_VISION_MODEL`, tách khỏi mô
     hình văn bản.
- **Rủi ro**:
  - Laptop demo có thể không đủ RAM để giữ cả mô hình văn bản và mô hình ảnh. Nếu một mô hình dùng chung cho cả hai, chỉ
    cần một bản trong bộ nhớ.
  - Đọc một ảnh trên CPU có thể vượt 60 giây.
- **Việc đo (T003)**: trên laptop demo, đo bộ nhớ đỉnh, thời gian mô tả 10 ảnh của bộ phát triển, tỷ lệ JSON hợp lệ ngay
  lần đầu, và độ ổn định khi chạy song song với mô hình văn bản. Kết quả ghi vào bảng dưới, kèm commit.

| Mô hình | Bộ nhớ đỉnh | Thời gian trung vị mỗi ảnh | JSON hợp lệ lần đầu | Ghi chú |
|---|---|---|---|---|
| `gemma4:e4b` | chưa đo | chưa đo | chưa đo | T003 |
| `gemma4:e2b` | chưa đo | chưa đo | chưa đo | T003 |

- **Nếu không chạy nổi**: F21 vẫn chạy phần tất định: nhận ảnh, xóa EXIF, dấu vân tay, ảnh trùng, thời điểm chụp. Mọi
  ảnh vào "Cần người xem" với lý do "chưa mô tả được ảnh". Ở buổi Chung kết, khi đó không được nói là có mô tả ảnh (AG8).

## R-02. Trường quan sát và bậc mức nước

- **Chọn**: 6 trường có kiểu, bám báo cáo mục 7.3:
  - `water_level` (bậc);
  - `people_visible` (0–50 hoặc không rõ);
  - `on_roof`, `boat_visible`, `structural_damage` (có / không / không rõ);
  - `repost_signs` (tập cố định).
  Thêm `scene_vi` (câu mô tả ≤ 300 ký tự) và `confidence`.
- **Bậc mức nước**: `khong_thay_nuoc`, `duoi_dau_goi`, `ngang_hong`, `ngang_nguc_tro_len`, `ngap_toi_mai`, `khong_ro`.
  Bậc lấy theo phần cơ thể người hoặc phần nhà, vì người dân và cán bộ cũng tả theo cách đó. Không đổi ra mét.
- **Vì sao không ước lượng độ sâu bằng số ở GĐ1**:
  - `docs/FEATURES.md` mục 2 xếp "Ước lượng mực nước" vào GĐ2+.
  - `docs/DE-AN-SAN-PHAM.md` mục M2 xếp "ước lượng mực nước từ ảnh làm bằng chứng phụ" vào mức Thí điểm.
  - Một số đo độ sâu dễ bị đọc như kết quả đo thật (AG8).
- **Không vào xếp mức**: bậc mức nước không đi vào `triage/scoring.py` (AG2). Luật dấu hiệu tính mạng trong ảnh chỉ sinh
  cờ (R-07).

## R-03. Dấu vân tay ảnh

- **Hiện trạng**: không có mã. Báo cáo mục 7.3 nêu băm cảm nhận qua `imagededup` (Apache-2.0).
- **Phương án**:
  1. `imagededup`. Bị loại, vì kéo theo tensorflow: quá nặng cho laptop demo và cho CI.
  2. `imagehash` (BSD-2). Giấy phép ổn, nhưng kéo numpy, scipy và PyWavelets làm phụ thuộc trực tiếp. Chỉ cần một hàm.
  3. **Chọn**: tự viết pHash 64 bit trong `backend/src/cuunan/fusion/image_hash.py`:
     - Pillow chuyển ảnh sang ảnh xám 32×32;
     - DCT-II hai chiều viết bằng Python thuần, khoảng 65.000 phép nhân mỗi ảnh;
     - lấy khối 8×8 tần số thấp, bỏ thành phần một chiều;
     - so từng hệ số với trung vị để ra 64 bit.
     Lưu dạng số nguyên 64 bit. numpy đã có trong `backend/uv.lock` qua phụ thuộc bắc cầu, nhưng không được dùng trực
     tiếp khi chưa khai báo.
- **Ngưỡng**: Hamming ≤ 10 trên 64 bit `[Mục tiêu]` là trùng. Ngưỡng được chỉnh trên bộ ảnh phát triển (T005), không chỉnh
  trên tập giữ riêng.
- **Biến đổi phải chịu được** (T011): nén lại JPEG chất lượng 60, đổi cỡ 50%, cắt 10% mỗi cạnh, chèn một dòng chữ, khung
  chụp màn hình.
- **Không chịu được** (ghi vào danh sách ca hỏng): lật gương, xoay quá 10 độ, ghép nhiều ảnh thành một. Có thể thêm băm
  ảnh lật ở GĐ2+.
- **Tra cứu**: quét tuyến tính mọi dấu vân tay đã thấy. Với 10.000 ảnh, khoảng 10.000 phép XOR và đếm bit, đủ nhanh.
  Cây BK để GĐ2+.
- **Hai loại "trùng"**:
  - trùng sha256 là cùng một tệp, chỉ giữ một bản ghi;
  - trùng dấu vân tay là cùng một ảnh đã qua biến đổi, sinh cờ hoặc liên kết theo AC-F21-02, AC-F21-09.

## R-04. Cách nhận ảnh ở cổng tiếp nhận

- **Hiện trạng**: `MessageIn` chỉ có chữ (`backend/src/cuunan/api/schemas.py:13-18`). `backend/pyproject.toml` không có
  `python-multipart`.
- **Chọn**: base64 trong JSON, trường `images: list[ImageIn]`, mỗi phần tử có `mime` và `data_b64`. Lý do:
  - không thêm phụ thuộc;
  - form web gửi một yêu cầu JSON như hiện nay;
  - bot Zalo của F05 tải ảnh về rồi chuyển tiếp cùng định dạng.
  Base64 làm cỡ tăng khoảng 33%; giới hạn thân yêu cầu 40 MB `[Mục tiêu]`.
- **Giới hạn**: nhận tối đa 10 ảnh mỗi tin, mô tả 3 ảnh đầu, mỗi ảnh ≤ 10 MB sau giải mã `[Mục tiêu]` (khớp FR-001 của
  spec). Form người dân chỉ cho chọn tối đa 3 ảnh và thu nhỏ ảnh trước khi gửi, nên thường ở dưới giới hạn thân yêu cầu. Chỉ nhận JPEG, PNG, WebP. HEIC để GĐ2+:
  cần thêm phụ thuộc đọc HEIC, và phải kiểm giấy phép.
  - Ảnh vượt giới hạn hoặc không đọc được vẫn được giữ làm tệp đính kèm, có cờ; tin không bị từ chối (FR-001).
  - Ảnh thứ tư trở đi được lưu nhưng không mô tả.
  - Thân yêu cầu vượt 40 MB `[Mục tiêu]` thì cổng trả 413; form người dân khi đó tự gửi lại phần chữ không kèm ảnh, để
    lời kêu cứu không bị mất (FR-001).
- **Ảnh chỉ có ở kho trên máy**: `GET /api/media/{image_id}` trả ảnh đã xóa EXIF, chỉ cho `truc_xa` và `chi_huy`.

## R-05. Luồng nền ngoài khóa kho

- **Hiện trạng**: `ingest` giữ `self.store.lock` trong suốt lúc chạy đồ thị tiếp nhận, kể cả lúc gọi mô hình văn bản
  (`backend/src/cuunan/service/center.py:214-249`). Đây là lỗi đã biết của F03, F07.
- **Phương án**:
  1. Thêm nút "mô tả ảnh" vào đồ thị tiếp nhận. Bị loại: chặn khóa tới 60 giây cho mỗi ảnh, và phải sửa đồ thị của F03.
  2. Gọi mô hình ngay trong yêu cầu HTTP, trước khi lấy khóa. Bị loại: người dân chờ tới 3 phút mới nhận mã phiếu.
  3. **Chọn**: `ImageWorker` trong `backend/src/cuunan/service/images.py`, gồm một luồng nền và một `queue.Queue`.
- **Cách chạy**:
  1. `ingest` lưu ảnh (chưa lấy khóa), chạy đồ thị văn bản như cũ, rồi sau khi nhả khóa xếp `(image_id, incident_id)`
     vào hàng.
  2. Luồng nền đọc tệp, gọi mô hình không giữ khóa, kiểm validator, thử lại tối đa 2 lần.
  3. Luồng nền lấy khóa trong thời gian ngắn để ghi bằng chứng, cờ và nhật ký, phát sự kiện `image` cho luồng SSE.
- **Một luồng**: máy demo chỉ chạy được một mô hình mỗi lúc. Hai luồng chỉ làm tăng bộ nhớ, không tăng tốc độ.
- **Khởi động lại**: ở bản bộ nhớ, khởi động lại thì mất mọi thứ, kể cả sự vụ. Khi có Postgres (GĐ1 của F01), lúc khởi
  động, ảnh có `received_at` mà chưa có quan sát hay cờ "chưa mô tả được ảnh" được xếp lại vào hàng (FR-019).
- **Không đổi trạng thái**: luồng nền không gọi `transition()`, `_walk`, `_retriage`, `_open_review`. Kiểm bằng
  `backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state`, dùng một `CommandCenter` có
  `_retriage` bị thay bằng hàm ném lỗi.
- **Phát lại**: khi phát lại kịch bản, `ImageWorker` có chế độ chạy đồng bộ (`sync=True`), để kết quả lặp lại được.

## R-06. EXIF, GPS và thời điểm chụp

- **Xóa EXIF**: Pillow mở ảnh, áp xoay theo thẻ Orientation, rồi lưu lại không kèm `exif` và `icc_profile`. Tệp được đặt
  tên theo sha256 của bản đã xóa. `exif_stripped = True` là điều kiện của validator trước mọi bước AI.
- **Thẻ EXIF hỏng, ảnh hỏng, kho ảnh không ghi được** (31/12/2026): tin vẫn được nhận. EXIF không đọc được thì bỏ giờ chụp
  và GPS, giữ hình; hình không giải mã hay không lưu được thì thành tệp đính kèm có cờ `dinh_dang_khong_doc_duoc`.
- **GPS**: đọc `GPSInfo`, đổi ra độ thập phân, lưu vào `PiiVault` dạng `pii://geo/<hash>`, gắn với mã ảnh. Bàn trực chỉ
  hiện dòng "vị trí ghi trong ảnh — gợi ý, cần hỏi lại" kèm nút xem (chỉ `truc_xa`, `chi_huy`). Hệ thống không gọi
  `set_location`; cán bộ tự ghim nếu muốn.
- **Thời điểm chụp**: `DateTimeOriginal` không có múi giờ, nên coi là giờ Việt Nam (UTC+7).
  - Sau `received_at` quá 10 phút: coi là "không hợp lệ" (đồng hồ máy sai).
  - Trước `first_reported_at` của sự vụ quá 24 giờ: sinh cờ (AC-F21-10).
- **Thực tế kênh**: Zalo, Messenger và nhiều ứng dụng nén lại ảnh và xóa EXIF. Phần lớn ảnh thật sẽ không có GPS hay
  thời điểm chụp. F21 coi chúng là tín hiệu thêm, không dựa vào. Bản quan sát ghi "không rõ thời điểm chụp".

## R-07. Luật đối chiếu ảnh với lời kể và dấu hiệu tính mạng trong ảnh

Bảng luật cố định, công khai trong `backend/src/cuunan/fusion/image_checks.py` và ở `/api/meta`. Mỗi luật sinh cờ
nhãn `rules`. Không luật nào đổi mức.

| Mã | Lời kể (từ `ExtractedRequest` và chữ đã chuẩn hóa) | Bản quan sát | Cờ |
|---|---|---|---|
| IMG-R1 | có "ngập tới mái", "tới nóc", hoặc hiểm họa ngập sâu | `khong_thay_nuoc` | `khong_khop_loi_ke` |
| IMG-R2 | có số người ≥ 2 | `people_visible` = 0 và `confidence` ≥ 0,7 | `khong_khop_loi_ke` |
| IMG-R3 | — | hai ảnh cùng tin, một `khong_thay_nuoc`, một `ngap_toi_mai` | `anh_cung_tin_khong_khop` |
| IMG-L1 | chưa luật tính mạng nào kích hoạt | `on_roof` = có, hoặc `water_level` ∈ {`ngang_nguc_tro_len`, `ngap_toi_mai`} và `people_visible` ≥ 1 | `dau_hieu_tinh_mang_trong_anh` |

- Ngưỡng `confidence` 0,7 là `[Mục tiêu]`, chỉnh trên bộ phát triển.
- Luật thiên về báo nhiều: ảnh không khớp chỉ là cờ, nên báo nhầm rẻ hơn bỏ sót.
- Cờ IMG-L1 đứng đầu danh sách cờ mở. Nó không gọi `_retriage`, vì lỗi tự hạ P1 chưa sửa (F11). Ngay cả khi lỗi đó đã
  sửa, mức vẫn do người quyết (câu hỏi số 1 cho trưởng nhóm).

## R-08. Nguồn ảnh cho bộ phát triển và tập giữ riêng

- **Không dùng** ảnh thật của nạn nhân lấy từ mạng xã hội hay báo chí: vướng dữ liệu cá nhân và bản quyền.
- **Bộ phát triển** (`data/media/dev/`, khoảng 40 ảnh `[Mục tiêu]`), gồm:
  - ảnh dàn dựng do thành viên đội chụp, có văn bản đồng ý (sân, đường ngập sau mưa; mô hình nhà; người ngồi trên mái
    thấp với biện pháp an toàn);
  - ảnh do mô hình tạo ảnh sinh, có nhãn "ảnh tổng hợp" trong datasheet, ghi công cụ và điều khoản dùng;
  - biến thể đăng lại sinh bằng script: nén lại, cắt, chèn chữ, khung chụp màn hình.
- **Tập giữ riêng** (`eval/images/heldout/`, ít nhất 60 ảnh `[Mục tiêu]`): cùng nguồn, người dựng khác. Niêm phong bằng
  tệp `SHA256SUMS` commit trước lần chạy đầu. Ảnh có người chỉ commit khi có văn bản đồng ý; nếu không, giữ ngoài repo và
  chỉ commit mã băm.
- **FloodNet** (CDLA-Permissive-1.0, báo cáo mục 7.3): ảnh UAV sau bão Harvey, góc nhìn khác hẳn ảnh điện thoại. Chỉ
  dùng trong `eval/` làm ca phụ cho mức nước nếu Vai A đồng ý; không dùng để chỉnh câu lệnh.
- **Bộ có giấy phép phi thương mại** (CrisisMMD, MEDIC): chỉ trong `eval/` (AGENTS.md mục 5). F21 không cần đến.

## R-09. Những thứ không làm ở GĐ1

- **Máy dò ảnh do AI tạo**: báo cáo mục 9.7 (bảng rủi ro) và mục 12, câu hỏi hội đồng số 5: máy dò nội dung AI chỉ đạt AUROC
  0,402–0,517 trên tin thảm họa. Một cờ "ảnh do AI tạo" sai sẽ làm cán bộ bỏ qua ca thật. Spec F10 FR-019 cũng cấm dùng
  máy dò làm thành phần của C.
- **Tìm ảnh ngược trên mạng**: phải gửi ảnh ra dịch vụ ngoài, trái AG6.
- **Đối chiếu thời tiết**: ảnh trời nắng khi bản lưu mưa của xã báo mưa lớn. Tín hiệu yếu (nước lũ có thể dâng sau khi
  tạnh mưa), lại phụ thuộc bản lưu mưa GĐ1 của F10. Để GĐ2+.
- **Video**: báo cáo mục 4.4 ghi "Ảnh/video" chung một dòng. F21 chỉ làm ảnh; video giữ làm tệp đính kèm. Tách khung
  hình cần ffmpeg (LGPL hoặc GPL tùy bản dựng), phải kiểm giấy phép riêng.
- **Ghi chú về giai đoạn**: báo cáo mục 4.4 xếp "kiểm tra tái sử dụng ảnh" vào cột "Sau cuộc thi". `docs/FEATURES.md`
  mục 3 lại đưa ảnh trùng sau 24 giờ vào tiêu chí GĐ1 của F21. Spec theo danh mục, vì danh mục là nguồn phân việc.

## R-10. Ảnh, điểm tin cậy C và số nguồn độc lập

- `credibility()` chỉ đọc `VUNG_NGAP`, `NHAT_QUAN_NOI_TAI`, `GOI_LAI`, `MAU_THUAN`
  (`backend/src/cuunan/fusion/evidence.py:81-108`). Bằng chứng `anh` không đổi C, kể cả khi `weight` khác 0. F21 vẫn
  đặt `weight = 0` để thể hiện ý định và để chặn thay đổi về sau (SC-006).
- Số nguồn đếm theo `contact_ref` (`backend/src/cuunan/fusion/dedup.py:217`). F21 không sửa dòng này. GĐ1 của F10 thêm
  khóa người quan sát gốc (spec F10, `fusion/sources.py`). F21 cung cấp hàm `image_origin_key(report)`: nếu tin mang ảnh
  trùng dấu vân tay với ảnh của tin sớm hơn, trả mã tin sớm nhất. F10 dùng hàm này khi dựng khóa (T024). Chưa có F10
  GĐ1 thì F21 không đụng đếm nguồn; ảnh vẫn không làm tăng số nguồn, vì ảnh không tạo tin mới.
- Có cho ảnh đã được người xem kết luận "đúng hiện trường" đóng góp vào C hay không là câu hỏi cho chủ F10 và trưởng
  nhóm. Mặc định là không.

## Câu hỏi cho trưởng nhóm (kèm giả định mặc định)

1. **Ảnh có dấu hiệu tính mạng mà văn bản không nêu có được tự nâng mức (chỉ chiều lên) không?** Mặc định: không; chỉ
   cờ đứng đầu danh sách (AC-F21-07). Lý do: ảnh có thể là ảnh cũ. Mô tả F21 trong danh mục ghi "chỉ gắn cờ".
2. **Nguồn ảnh thử nghiệm.** Mặc định: ảnh dàn dựng có văn bản đồng ý, cùng ảnh do AI tạo có nhãn "ảnh tổng hợp".
   Không dùng ảnh thật của nạn nhân. FloodNet chỉ nằm trong `eval/`.
3. **Giữ GPS trong ảnh làm gợi ý trong kho dữ liệu cá nhân, hay xóa hẳn.** Mặc định: giữ làm gợi ý, không tự áp dụng.
   Vai A kiểm căn cứ xử lý dữ liệu vị trí nhạy cảm trong tình huống khẩn cấp (issue #13 mục 6.3).
4. **Cỡ việc.** Tổng giờ GĐ1 ở tasks.md (112h) vượt cỡ M (2–3 ngày-người) ở danh mục. Mặc định: giữ phạm vi và đổi cỡ
   sang L. Nếu không đổi cỡ, cắt theo thứ tự: US5 phần tập giữ riêng (giữ chỉ số an toàn), rồi ô chọn ảnh trên form
   (ảnh chỉ vào qua bot), rồi kết luận cờ (chỉ hiện cờ).
5. **Luật chính sách cho ảnh.** Mặc định: mở rộng POL-003 (thêm điều kiện "payload mang ảnh"), không thêm mã luật mới,
   vì POL-007 đang dùng ở nhánh tích hợp địa chỉ. Chủ F18 duyệt.
6. **Ô chọn ảnh trên form người dân** (chủ F05). Mặc định: tùy chọn, tối đa 3 ảnh, có câu "Ảnh giúp đội cứu hộ hình
   dung hiện trường; không bắt buộc".
7. **Đối chiếu thời tiết.** Mô tả F21 ở danh mục có nêu; spec để sang GĐ2+ (R-09). Mặc định: để GĐ2+; trưởng nhóm xác
   nhận vì đây là thu hẹp so với mô tả của danh mục, dù không tiêu chí nào bị bỏ.

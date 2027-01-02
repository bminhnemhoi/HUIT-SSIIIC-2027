# Nghiên cứu (Phase 0): F21 — Đầu vào hình ảnh

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi kết luận ở đây dựa trên việc đọc mã, kiểm thử và tài liệu trong repo. Máy soạn bản nháp thiếu bộ nhớ, nên không
chạy bộ kiểm thử và không chạy mô hình đọc ảnh. Mọi con số về thời gian và bộ nhớ là `[Mục tiêu]` hoặc lấy từ báo cáo
dự án; chưa có số đo của đội. Riêng R-01 có số đo từ 02/01/2027.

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

- **Kết quả đo (T003, 02/01/2027)**, `eval/image_timing.py` và `eval/image_eval.py` ở commit `91ef2f5e`, câu lệnh
  `vision-2027.01.02.1`, mỗi cấu hình đo một lượt.
  - Máy đo là laptop của Hiếu Ngô, **không phải laptop demo**: i5-12450HX, 27,8 GB RAM, RTX 3050 Laptop 6 GB, Windows 11, Ollama
    0.40.26, cắm điện. Laptop demo phải đo lại trước khi bật.
  - Ảnh là bộ phát triển `data/media/dev/`: ảnh dựng 3D, đã dùng để chỉnh câu lệnh. Số dưới đây **không phải** kết quả của tập giữ
    riêng và không nói độ chính xác ngoài hiện trường.

| Mô hình | Bộ nhớ đỉnh | Thời gian trung vị mỗi ảnh | JSON hợp lệ lần đầu | Ghi chú |
|---|---|---|---|---|
| `gemma4:e4b` | card 4,5 GB thêm vào; RAM cam kết thêm 9,6 GB | 4,8 giây, lâu nhất 5,1; ảnh đầu 16,8 giây vì nạp mô hình | 10/10 | Chọn |
| `gemma4:e4b`, xen mỗi ảnh một lượt `qwen3:1.7b` | như trên | 19,3 giây, lâu nhất 19,5; mỗi lượt văn bản 10,8 giây | 10/10 | Card 6 GB không giữ được cả hai, Ollama gỡ và nạp lại ở mỗi lượt |
| `gemma4:e4b`, phần đọc ảnh chạy bằng CPU | không đo | khoảng 22 giây (6 ảnh, đọc từ nhật ký Ollama) | 6/6 | Xảy ra khi card chưa kịp trả bộ nhớ của mô hình trước: nhật ký ghi `disabling multimodal projector offload` |
| `gemma4:e2b` | card 3,0 GB; RAM cam kết thêm 6,9 GB | 3,6 giây, lâu nhất 4,0; ảnh đầu 18,5 giây | 10/10 | Dự phòng khi máy thiếu bộ nhớ |

| Đúng trên 40 ảnh (khoảng Wilson 95%) | `gemma4:e4b`, câu lệnh cũ | `gemma4:e4b` | `gemma4:e2b` |
|---|---|---|---|
| Mức nước (6 bậc) | 9 | 23 · 57,5% (42,2–71,5) | 16 · 40,0% (26,3–55,4) |
| Số người thấy được, đúng chính xác | 19 | 34 · 85,0% (70,9–92,9) | 24 · 60,0% (44,6–73,7) |
| Có người trên mái | 31 | 38 · 95,0% (83,5–98,6) | 39 · 97,5% (87,1–99,6) |
| Có thuyền | 33 | 38 · 95,0% (83,5–98,6) | 6 · 15,0% (7,1–29,1) |
| Hư hại công trình | 3 | 36 · 90,0% (76,9–96,0) | 3 · 7,5% (2,6–19,9) |
| Dấu hiệu đăng lại, đúng cả tập | 19 | 36 · 90,0% (76,9–96,0) | 34 · 85,0% (70,9–92,9) |
| Cờ `IMG-L1`: độ nhạy | 11/16 | 9/16 · 56,2% (33,2–76,9) | 14/16 · 87,5% (64,0–96,5) |
| Cờ `IMG-L1`: độ chính xác | 11/19 | 9/9 · 100,0% (70,1–100,0) | 14/21 · 66,7% (45,4–82,8) |

- **SC-001 trên bộ phát triển**: 40/40 ảnh có bản quan sát hợp lệ ngay lần đầu, mỗi ảnh khoảng 5 giây. Ở hai tình huống chậm trong bảng,
  một ảnh vẫn dưới 23 giây. Lần nạp đầu lúc máy đang bận việc khác từng mất hơn 90 giây, nên phải nạp sẵn mô hình trước giờ trình bày.
- **Chọn `gemma4:e4b`**, dự phòng `gemma4:e2b` khi máy thiếu bộ nhớ. `gemma4:e2b` đáp "không rõ" về thuyền và hư hại ở gần như mọi ảnh
  (34 và 37 ca sai đều là "không rõ"), đếm người kém hơn, nhưng vẫn nhận ra người trên mái. Cờ tính mạng của nó sót ít hơn vì nó hay
  đọc nước thành ngang ngực, nên cũng báo thừa nhiều hơn.
- **Hệ quả cho buổi Chung kết**: trên card 6 GB chỉ bật một trong hai mô hình. Bật mô hình ảnh thì để `CUUNAN_LLM_PROVIDER=none` (mặc
  định), nếu không mỗi tin chữ chờ thêm khoảng 10 giây.
- **Năm điều học được khi đo**, mỗi điều đổi một chỗ trong cách gọi mô hình:
  1. *Nhãn không dấu làm mô hình mù.* Với mã `co`, `khong`, `khong_ro`, mô hình chọn `khong_ro` cho gần hết các ảnh: mức nước 9/40,
     hư hại 3/40. Đổi sang "có", "không", "không rõ" thì hư hại lên 20/20 ở lượt thử. Số người thiếu còn bị điền rỗng lặng lẽ, trái
     hợp đồng; nay thiếu trường là lỗi.
  2. *Hỏi "có … không" thì mô hình dễ đáp "có".* Với nhãn tiếng Anh, 7/20 câu trả lời nói có người trên mái trong khi đếm được 0
     người. Đây là thói quen đã được đo ở mô hình ngôn ngữ thị giác (Li và cộng sự 2023). Hỏi bằng **số người** trên mái thì hết.
  3. *Ảnh bị thu quá nhỏ.* Ollama ép mỗi ảnh còn khoảng 280 ô nhìn và không có tham số để tăng. Gửi thêm bốn phần phóng to: trên 20
     ảnh thử, số người từ 16 lên 18, thuyền từ 9 lên 17, hư hại từ 11 lên 16.
  4. *Mô hình không chọn được bậc mức nước.* Trên 32 cảnh gốc: hỏi số mét đúng 8, hỏi phần trăm cửa bị ngập đúng 7. Trên 20 ảnh thử,
     hỏi thẳng bậc đúng 3–6. Hỏi có/không về vật mốc trong một lượt riêng rồi để mã suy ra bậc: 23/40; hỏi gộp các câu đó với người và
     thuyền chỉ được 13/40. So với vật mốc có cỡ biết trước là cách của các nghiên cứu ước lượng
     độ sâu từ ảnh (Chaudhary 2019, Akinboyewa 2024).
  5. *Lần nạp đầu làm hỏng cả ba lần thử.* Ollama hủy việc nạp khi bên gọi bỏ giữa chừng. Lúc máy bận, nạp mất hơn 60 giây, nên ảnh
     đầu tiên luôn hỏng. Nay nạp trước, tính giờ sau.
- **Giới hạn còn lại**:
  - Mức nước chỉ tin được ở ba tình trạng: đất khô, nước chạm tường, chỉ còn mái. Tính theo ba tình trạng đó thì đúng 34/40; 5 ca lệch
    là mô hình để "không rõ", 1 ca nói sai. Mô hình không phân biệt được gối, hông và ngực: hỏi cách nào nó cũng đáp bệ cửa sổ còn
    trên mặt nước.
  - Ảnh đông người hay bị đếm dư (7 thay vì 4 ở `th-06`), vì mô hình thấy họ cả ở toàn cảnh lẫn phần phóng to.
  - Kết quả dao động nhẹ giữa hai lần nạp mô hình dù `temperature` bằng 0: `th-03` lúc được lúc không.
  - Cách hỏi được chọn vì tốt nhất trên chính 40 ảnh này, nên số trong bảng cao hơn số sẽ gặp trên ảnh mới.
  - Một kiểu mái tôn dựng hình bị nhận nhầm là sàn gỗ. Chưa biết ảnh chụp thật có bị như vậy không.
- **Cờ tính mạng bỏ sót 7/16, cần chủ spec quyết.** Năm ca sót là nước ngang ngực mà mô hình đọc thành ngang hông; hai ca là mái tôn
  bị nhận nhầm. Tính lại trên cùng bản đo, nếu đổi điều kiện mức nước của `IMG-L1` (R-07) và giữ nguyên phần còn lại:

  | Mức nước làm `IMG-L1` báo khi thấy ít nhất một người | Độ nhạy | Độ chính xác |
  |---|---|---|
  | ngang ngực trở lên, ngập tới mái (luật hiện tại) | 9/16 | 9/9 |
  | thêm ngang hông | 14/16 | 14/20 |
  | thêm ngang hông và không rõ | 16/16 | 16/24 |

  R-07 đã nêu nguyên tắc báo nhầm rẻ hơn bỏ sót, và cờ chỉ nhắc người xem ảnh chứ không đổi mức. Luật **chưa đổi** ở đây vì thuộc
  quyền chủ spec; số này lấy từ bộ phát triển nên phải kiểm lại trên tập giữ riêng.
- **Nguồn**: Li và cộng sự 2023, *Evaluating Object Hallucination in Large Vision-Language Models*,
  <https://doi.org/10.18653/v1/2023.emnlp-main.20>. Chaudhary và cộng sự 2019, ước lượng mực nước từ ảnh bằng vật mốc,
  <https://doi.org/10.5194/isprs-annals-iv-2-w5-5-2019>. Akinboyewa và cộng sự 2024, ước lượng độ sâu ngập bằng mô hình ngôn ngữ thị
  giác, <https://doi.org/10.1007/s43762-024-00123-3>. Liu và cộng sự 2025, tổng quan,
  <https://doi.org/10.1007/s13753-025-00639-0>.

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
- **Ảnh nằm trong ảnh chụp màn hình** (02/01/2027): ảnh chụp màn hình điện thoại có thêm dải chữ và nền một màu quanh ảnh gốc, nên
  dấu vân tay của cả khung lệch 26 bit so với ảnh gốc. `fingerprints` cắt phần nền một màu quanh ảnh rồi lấy thêm một dấu vân tay
  của phần còn lại (`_photo_area`). Trên 8 bản đăng lại của bộ phát triển: nhận ra 8/8, trước đó 6/8. Hai cặp báo nhầm là hai cảnh
  dựng cùng một căn nhà.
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
| IMG-K1 (thêm 02/01/2027, chờ chủ spec xác nhận) | — | không dùng bản quan sát: tệp ảnh nằm trong khung nền trơn có mép thẳng, và mô hình chưa nói dấu hiệu đăng lại nào | `co_the_dang_lai` |

- **Vì sao có IMG-K1**: mô hình bỏ sót cả hai ảnh chụp màn hình của bộ phát triển, và buổi chạy tay quickstart bước 5 mục 4 không ra
  cờ (AC-F21-08). Khung nền trơn là dấu hiệu tính được, nên luật báo được cả khi mô hình tắt.
- **Cẩn thận với ảnh thật của người kẹt trong đêm**: chỉ xét "hàng trên cùng và dưới cùng trơn" thì ảnh soi đèn pin và ảnh cháy sáng cũng
  bị coi là khung. Luật đòi thêm mép sắc: qua mép, ít nhất 50% `[Mục tiêu]` điểm ảnh của hàng cùng lúc thôi là màu nền, ở cả mép trên
  lẫn mép dưới. Đo trên ảnh biến đổi từ 32 cảnh gốc của bộ phát triển: bắt 256/256 ảnh đặt trong trang nền trắng, xám, đen; nhầm
  0/576 ảnh soi đèn pin, cháy sáng, thiếu sáng (cao nhất 32%). Chưa thử trên ảnh điện thoại thật.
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

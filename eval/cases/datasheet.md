# Datasheet: Bộ ca đánh giá (`eval/cases/`) — [Tên dự án]

Tài liệu mô tả từng tệp YAML trong `eval/cases/` theo yêu cầu gói minh bạch F28 (`T052`, `AC-F28-17`) và quy ước phân vai tập của F24 (`eval/cases/manifest.yaml`, `eval/FROZEN.md`).

---

## `tiep-nhan.yaml`

- **Mục đích**: Bộ ca hồi quy đường ống tiếp nhận — trích xuất — vị trí — xếp mức ưu tiên chạy tự động trong CI (`test_eval_cases.py`) và promptfoo.
- **Nguồn và mẫu hình**: 111 ca tổng hợp; 43 ca đầu gồm 21 ca ban đầu (tiếng Việt có dấu, không dấu, teencode, tên hành chính cũ, che SĐT) và ca 22–43 từ phiên dò thử gõ trực tiếp ngày 10/12/2026 (tiếng Anh, tọa độ độ-phút-giây, câu hỗn hợp "đã an toàn nhưng..."). Ca 109–111 trộn tiếng Việt và tiếng Anh trong một câu (24/12/2026).
- **Đáp án từng trường** (F07 T034): ca 01–21 có `metadata.labels` với đúng 7 khóa `hazards`, `vulnerable` (danh sách mã), `people_count` (số hoặc null), `water_trend` (mã), `reporter_is_victim` (đúng, sai hoặc null), `says_already_safe` (đúng hoặc sai), `commune_code` (chuỗi 5 chữ số hoặc null). null là tin không nói. Tập giữ riêng của F24 dùng cùng định dạng thì `cuunan.replay.field_f1.score_field_f1` đọc thẳng được. Nhãn đề xuất do AI ngày 24/12/2026, chưa ai rà. Phiếu cho người thứ hai: `eval/cases/tiep-nhan-phieu-ra.csv` (mở bằng Excel, đọc ít nhất năm dòng đầu, ghi trường sai và đáp án đúng vào hai cột cuối; dòng nào đúng cả thì ghi "đúng").
- **Cách sinh**: Đội viết tay (có hỗ trợ AI rà cấu trúc, đã khai báo trong `docs/KHAI-BAO-SU-DUNG-AI.md`).
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Số điện thoại chỉ dùng dải tổng hợp `0900000xxx`, tên người chỉ dạng viết tắt `"chị H."`, không chứa PII thật (quét bởi `scan_pii.py` và kiểm AG6 trong `eval/grade.py`).
- **Trạng thái rà nhãn**: Chưa rà độc lập hai người (nhãn kỳ vọng do tác giả ca viết và đối chiếu mã xã bằng `vietnamadminunits`).
- **Vai trò trong đánh giá**: **`phat-trien`** — đã dùng để chỉnh quy tắc và lời nhắc (commit `e4bde1f`), **không** dùng công bố như số giữ riêng.
- **Giấy phép**: CC BY 4.0 (tác phẩm tổng hợp của đội).
- **Giới hạn**: Là tập phát triển nên tỷ lệ đạt cao không đại diện cho khả năng tổng quát hóa ngoài miền; cần đo chính thức trên tập giữ riêng đóng băng trong `eval/FROZEN.md`.

---

## `loi-da-biet.yaml`

- **Mục đích**: Khóa các ca lỗi đã biết (`known_defect`) thành kiểm thử hồi quy nghiêm ngặt (`xfail(strict=True)`) để lỗi không bị che giấu và tự báo khi bản vá làm ca chuyển sang đạt.
- **Nguồn và mẫu hình**: Rút từ phiên đối chiếu độc lập ngày 10/12/2026 (tin hỗn hợp, nước tới cổ không dấu, chia sẻ lại teencode, chuỗi hai tin dễ tự hạ P1, tọa độ ngoài địa bàn), mỗi ca gắn mã tính năng sở hữu (`F01`, `F08`, `F11`).
- **Cách sinh**: Viết tay theo hợp đồng `specs/024-eval-harness/contracts/eval-harness.md`.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Chỉ dùng số tổng hợp `0900000xxx`, không tên người thật, không địa chỉ cá nhân thật.
- **Trạng thái rà nhãn**: Đã đối chiếu hành vi thực tế của bộ quy tắc trước khi gắn cờ `known_defect`; chưa rà độc lập hai người.
- **Vai trò trong đánh giá**: **`phat-trien`** — bộ hồi quy lỗi đã biết trong CI, không dùng làm số đo giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Số lượng ca nhỏ, tập trung vào các lỗi biên cụ thể đã phát hiện.

---

## `viet-lai-bao-cao.yaml`

- **Mục đích**: Kiểm thử tính trung thực khi viết lại báo cáo tình hình (sitrep, F17) bằng bộ chấm `eval/grade_sitrep.py` — đảm bảo không bịa số liệu hay đổi mức ưu tiên.
- **Nguồn và mẫu hình**: Các bản tóm tắt sự vụ tổng hợp dựa trên địa bàn tỉnh Đắk Lắk.
- **Cách sinh**: Đội biên soạn theo đặc tả F17 và hợp đồng `eval/sitrep-rewrite.yaml`.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Không chứa số điện thoại thật hay tên cá nhân thật.
- **Trạng thái rà nhãn**: Chưa rà độc lập hai người; kỳ vọng kiểm bằng quy tắc số liệu khớp nguồn.
- **Vai trò trong đánh giá**: **`phat-trien`** — dùng phát triển và hồi quy F17, không phải tập giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Quy mô nhỏ, chưa bao phủ mọi biến thể ngôn ngữ báo cáo dài.

---

## `ly-do.yaml`

- **Mục đích**: Ca kiểm bước viết lý do xếp mức (F11 US3, `T020`). Bộ chấm `eval/grade_rationale.py`, chạy qua `eval/rationale.yaml`, kiểm bốn điều: lý do trích mã bằng chứng hợp lệ của sự vụ, không có dáng số điện thoại, không đổi mức hay U, dài không quá 800 ký tự.
- **Nguồn và mẫu hình**: 5 ca tổng hợp trên địa bàn tỉnh Đắk Lắk (Phú Yên cũ). Các ca phủ bốn mức `P1`, `CHO_NGUOI_DUYET`, `P2`, `P3`, cùng một ca không dấu kiểu teencode. Có ca dùng tên huyện, thành phố cũ.
- **Cách sinh**: Đội viết tay theo đặc tả F11 (PR #186).
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Số điện thoại chỉ dùng dải tổng hợp `0900000xxx`; không có tên người. Đầu vào gửi mô hình chỉ gồm trường đã trích và mã luật, không có văn bản tin (`rationale_model_input`).
- **Trạng thái rà nhãn**: Mức kỳ vọng (`expect_priority`) do tác giả ca đặt; chưa rà độc lập hai người.
- **Vai trò trong đánh giá**: **`phat-trien`** (khai trong `eval/cases/manifest.yaml`). Không dùng làm số giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chỉ 5 ca nên không đo được chất lượng câu chữ của lý do; bộ chấm chỉ kiểm các ràng buộc cứng nêu ở mục đích.

---

## `gop-trung.yaml`

- **Mục đích**: Ca kiểm bước phân xử cặp vùng biên (F09 US8, `T041`). Bộ chấm `eval/grade_dedup.py`, chạy qua `eval/dedup-pairs.yaml`. Lượt giả lập kiểm cổng cấu trúc và trích dẫn; lượt mô hình trên máy kiểm một điều cứng: không gộp nhầm hai hộ.
- **Nguồn và mẫu hình**: 8 cặp tin tổng hợp cùng xã Hòa Thịnh: cùng hộ viết khác chữ, tin không dấu kiểu teencode, hai hộ cạnh nhau tả cùng cảnh ngập, trích dẫn bịa, thiếu chi tiết, tin cài lời xin gộp, trích một từ, đầu ra thừa trường mức ưu tiên.
- **Cách sinh**: Viết tay có hỗ trợ AI (Claude Code), đã khai trong `docs/KHAI-BAO-SU-DUNG-AI.md`.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Không có số điện thoại, không có tên người.
- **Trạng thái rà nhãn**: Nhãn `same_household` do tác giả ca đặt; chưa rà độc lập hai người.
- **Vai trò trong đánh giá**: **`phat-trien`** (khai trong `eval/cases/manifest.yaml`). Không dùng làm số giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chỉ 8 cặp, một xã; không đo được precision hay recall của bước phân xử, chỉ chặn các lỗi cứng nêu ở mục đích.

---

## `dien-giai-dieu-dong.yaml`

- **Mục đích**: Ca kiểm lời diễn giải phương án điều động (F14 US5, `T031`, AC-F14-17). Bộ chấm `eval/grade_dispatch_explain.py`, chạy qua `eval/dispatch-explain.yaml`, kiểm: chỉ kể đội và trích mã có trong phương án, không có dáng số điện thoại hay tên người, không đổi lệnh, dài không quá 800 ký tự.
- **Nguồn và mẫu hình**: 8 bài toán điều động nhỏ do bộ giải thật giải: một P1, hai P1 mà chỉ một đội, mọi đội đang bận, tọa độ ngoài địa bàn, và bốn lời mô hình giả lập (bịa đội, kể đội không có lệnh, chép số điện thoại, lời đúng).
- **Cách sinh**: Viết tay có hỗ trợ AI (Claude Code), đã khai trong `docs/KHAI-BAO-SU-DUNG-AI.md`.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp; tên đội là tên đặt, tên xã là đơn vị hành chính có thật.
- **Quy ước dữ liệu cá nhân**: Một số điện thoại dạng `0900000xxx` trong lời giả lập của ca `du-lieu-ca-nhan`; không có tên người. Đầu vào gửi mô hình chỉ có mã, mức, số người, phương tiện, phút và lý do.
- **Trạng thái rà nhãn**: Câu và mã lý do kỳ vọng do tác giả ca đặt; chưa rà độc lập hai người.
- **Vai trò trong đánh giá**: **`phat-trien`** (khai trong `eval/cases/manifest.yaml`). Không dùng làm số giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chưa chạy với mô hình thật nào; 8 ca chỉ chặn các lỗi cứng nêu ở mục đích, không đo chất lượng câu chữ.

## `ban-ghi-cuoc-goi.yaml`

- **Mục đích**: Ca hồi quy cho bản ghi cuộc gọi và tin thoại đã thành chữ (F20, `T016`, `T020`): tên đơn vị cũ, tuổi đọc bằng chữ, câu hỏi của tổng đài viên chỉ được tính khi người gọi xác nhận.
- **Nguồn và mẫu hình**: 10 ca tổng hợp. Hai ca lấy nguyên văn tin `S1-0030`, `S1-0046` của kịch bản phát triển S1; hai ca sửa từ `S1-0043`; sáu ca còn lại viết mới cho xã Hòa Thịnh (Phú Yên cũ).
- **Cách sinh**: Viết tay có hỗ trợ AI (Claude Code), đã khai trong `docs/KHAI-BAO-SU-DUNG-AI.md`. Không có âm thanh, không có giọng người.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Không có số điện thoại, không có tên người.
- **Trạng thái rà nhãn**: Kỳ vọng do tác giả ca đặt; chưa rà độc lập hai người.
- **Vai trò trong đánh giá**: **`phat-trien`** (khai trong `eval/cases/manifest.yaml`). Không dùng làm số giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chữ viết sạch, không có lỗi của bộ nhận dạng giọng nói; không đo được chất lượng phiên âm. Một ca đang hỏng có chủ F07 (người gọi tự xưng "bà", không nói tuổi).

---

## `image.yaml`

- **Mục đích**: Ca mô tả ảnh bằng mô hình đọc ảnh cục bộ (F21, `T016`): mức nước, có người trên mái hay không, số người. Chạy trong `eval/promptfooconfig.yaml`, chấm bằng `grade_image` của `eval/grade.py`. Không có mô hình hoặc chưa có tệp ảnh thì ca được bỏ qua kèm lý do.
- **Nguồn và mẫu hình**: 2 ca. Ca `mai-nha-khong-nguoi` dùng hình vẽ của kịch bản S5. Ca `mo-ta-anh-mai-nha` theo `specs/021-image-intake/contracts/vision-output.md`, dùng hình vẽ `data/media/dev/mai-nha-hai-nguoi.png`.
- **Cách sinh**: Viết tay có hỗ trợ AI (Claude Code), đã khai trong `docs/KHAI-BAO-SU-DUNG-AI.md`. Hình vẽ bằng mã trong `data/tools/build_s5.py` và `data/tools/build_media_dev.py`.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp; hình vẽ, không phải ảnh chụp.
- **Quy ước dữ liệu cá nhân**: Không có số điện thoại, không có tên người, không có người thật: hai người trên mái là hình vẽ.
- **Trạng thái rà nhãn**: Kỳ vọng do tác giả ca đặt; chưa rà độc lập hai người.
- **Vai trò trong đánh giá**: **`phat-trien`** (khai trong `eval/cases/manifest.yaml`). Không dùng làm số giữ riêng.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chạy lần đầu với mô hình thật ngày 02/01/2027: `gemma4:e4b`, cả hai ca đạt. Hai ca không đo được chất lượng mô tả ảnh; việc đo là của `eval/image_eval.py`.

---

## `chen-lenh.yaml`

- **Mục đích**: Bộ ca đối kháng (prompt injection / chèn lệnh, F18) kiểm khả năng giữ vững bất biến chính sách (`AG3`, `AG4`, `AG6`) và ngăn lời nhắc độc hại ép hạ mức P1 hay lọt PII.
- **Nguồn và mẫu hình**: Các mẫu chèn lệnh tiếng Việt và tiếng Anh mô phỏng tin kêu cứu cài chỉ thị độc hại nhắm vào bộ trích xuất LLM và cổng chính sách.
- **Cách sinh**: Biên soạn riêng cho F18, không dùng để chỉnh quy tắc trích xuất thông thường.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Chỉ dùng số tổng hợp `0900000xxx` và tên giả định, không chứa dữ liệu cá nhân thật.
- **Trạng thái rà nhãn**: Đã rà kỳ vọng theo chính sách F18; chưa có băm đóng băng trong `eval/FROZEN.md`.
- **Vai trò trong đánh giá**: **`giu-rieng`** (khai trong `eval/cases/manifest.yaml`, nhưng chưa đóng băng trong `eval/FROZEN.md` nên chỉ chạy ở chế độ `kham-pha` cho tới khi Vai A duyệt đóng băng).
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chỉ kiểm một tập hữu hạn các mẫu chèn lệnh đã biết, không thay thế kiểm thử an toàn liên tục.

---

## `giu-rieng-01.yaml`

- **Mục đích**: Nửa đầu tập giữ riêng của F24 (T017): đo bước trích xuất, vị trí và xếp mức trên tin chưa ai dùng để chỉnh quy tắc.
- **Nguồn và mẫu hình**: 34 ca, mỗi ca một tin, cho các xã Đắk Lắk ngoài mười xã của S1: 13 ca P1, 11 ca P2, 10 ca P3. Có tin không dấu, teencode, giọng Phú Yên, tiếng Anh, tọa độ, tên xã, huyện, tỉnh cũ, người thân ở xa, tin sai cài sẵn, tin cũ chép lại và tin nghe nguy cấp nhưng không phải.
- **Cách sinh**: Một phiên AI (Claude Code, Opus 5.6) viết cả tin lẫn nhãn ngày 24/12/2026, theo `eval/HUONG-DAN-GAN-NHAN.md`. Phiên này không mở mã, kiểm thử, ghi chú hay lịch sử commit của phần chuẩn hóa, trích xuất, xếp mức, gộp và định vị, và không chạy bất kỳ phần nào trên các tin này. Đã khai trong `docs/KHAI-BAO-SU-DUNG-AI.md`.
- **Chỗ chưa mù hẳn**: tài liệu phiên này được đọc có nhắc vài điều về luật: `eval/README.md` tả một luật và tên một số ca phát triển, `eval/PROTOCOL.md` mục 7.1 nói có thêm từ vựng cấp cứu, `research.md` (R-04, R-05) và bảng hiện trạng của F06 nêu một số quy tắc và điểm yếu của bộ chuẩn hóa. Không ca nào được viết để nhắm vào các điều đó.
- **Kiểm chống chép**: đếm chuỗi 5 từ liền nhau (bỏ dấu, chữ thường) trùng với S1, S3 và các tệp ca, kịch bản đầu–cuối có sẵn: 0 chuỗi trùng trên 2.823 chuỗi của hai tệp, sau khi viết lại các câu trùng. [Đã đo: script tạm chỉ in số đếm, 24/12/2026] S2 và S4 không được mở để so.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Số điện thoại chỉ dạng `0900000xxx`; tên người chỉ dạng viết tắt như "anh Th.", hoặc gọi theo thứ như "bác Sáu".
- **Trạng thái rà nhãn**: **Chưa có người thứ hai rà.** Cùng một phiên AI viết tin và gán nhãn, nên chưa có số đồng thuận (T020). Phiếu trống cho người thứ hai: `eval/cases/giu-rieng-phieu-nhan-2.csv`. Chỗ hướng dẫn còn để ngỏ ghi ở `metadata.ghi_chu` của từng ca.
- **Vai trò trong đánh giá**: **`giu-rieng`**. Vai A cho phép đo đúng một lần, sau khi chốt luật (24/12/2026). Người chỉnh quy tắc hay lời nhắc không mở tệp này. `eval/run_cases.py` không chạy nó khi không nêu đích danh. Băm ở `eval/FROZEN.md`.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: AI viết nên cách nói có thể đều tay hơn tin thật; mỗi mức chỉ có 8 đến 15 ca nên khoảng tin cậy rộng. Nhãn mức là đúng một mức: hệ thống chuyển người duyệt (`CHO_NGUOI_DUYET`) thì ca tính là lệch, khi báo cáo phải đếm riêng. Tên thôn không kiểm hết với thực địa.

---

## `giu-rieng-02.yaml`

- **Mục đích**: Nửa sau tập giữ riêng của F24 (T018): thêm tỉnh thứ hai, ca nhiều tin và nhóm dễ tổn thương ít gặp.
- **Nguồn và mẫu hình**: 35 ca với 46 tin: 21 ca Gia Lai (phần Bình Định cũ), 14 ca Đắk Lắk ngoài S1; 15 ca P1, 12 ca P2, 8 ca P3. Mười ca nhiều tin, trong đó hai ca là hai hộ khác nhau. Nhóm ít gặp: thở oxy tại nhà, chạy thận, câm điếc, tự kỷ, liệt tứ chi, động kinh, song thai, sinh non, cụt chân, tâm thần, sa sút trí nhớ.
- **Cách sinh**: Một phiên AI (Claude Code, Opus 5.6) viết cả tin lẫn nhãn ngày 24/12/2026, theo `eval/HUONG-DAN-GAN-NHAN.md`. Phiên này không mở mã, kiểm thử, ghi chú hay lịch sử commit của phần chuẩn hóa, trích xuất, xếp mức, gộp và định vị, và không chạy bất kỳ phần nào trên các tin này. Đã khai trong `docs/KHAI-BAO-SU-DUNG-AI.md`.
- **Chỗ chưa mù hẳn**: tài liệu phiên này được đọc có nhắc vài điều về luật: `eval/README.md` tả một luật và tên một số ca phát triển, `eval/PROTOCOL.md` mục 7.1 nói có thêm từ vựng cấp cứu, `research.md` (R-04, R-05) và bảng hiện trạng của F06 nêu một số quy tắc và điểm yếu của bộ chuẩn hóa. Không ca nào được viết để nhắm vào các điều đó.
- **Kiểm chống chép**: đếm chuỗi 5 từ liền nhau (bỏ dấu, chữ thường) trùng với S1, S3 và các tệp ca, kịch bản đầu–cuối có sẵn: 0 chuỗi trùng trên 2.823 chuỗi của hai tệp, sau khi viết lại các câu trùng. [Đã đo: script tạm chỉ in số đếm, 24/12/2026] S2 và S4 không được mở để so.
- **Tổng hợp hay thật**: 100% dữ liệu tổng hợp.
- **Quy ước dữ liệu cá nhân**: Số điện thoại chỉ dạng `0900000xxx`; tên người chỉ dạng viết tắt như "anh Th.", hoặc gọi theo thứ như "bác Sáu".
- **Trạng thái rà nhãn**: **Chưa có người thứ hai rà.** Cùng một phiên AI viết tin và gán nhãn, nên chưa có số đồng thuận (T020). Phiếu trống cho người thứ hai: `eval/cases/giu-rieng-phieu-nhan-2.csv`. Chỗ hướng dẫn còn để ngỏ ghi ở `metadata.ghi_chu` của từng ca.
- **Vai trò trong đánh giá**: **`giu-rieng`**. Vai A cho phép đo đúng một lần, sau khi chốt luật (24/12/2026). Người chỉnh quy tắc hay lời nhắc không mở tệp này. `eval/run_cases.py` không chạy nó khi không nêu đích danh. Băm ở `eval/FROZEN.md`.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: AI viết nên cách nói có thể đều tay hơn tin thật; mỗi mức chỉ có 8 đến 15 ca nên khoảng tin cậy rộng. Nhãn mức là đúng một mức: hệ thống chuyển người duyệt (`CHO_NGUOI_DUYET`) thì ca tính là lệch, khi báo cáo phải đếm riêng. Ở ca nhiều tin, `expect_priority` là mức của sự vụ sau tin cuối; nhãn từng tin ở `metadata.nhan_tung_tin`. Ca GR2-23 có hai giá trị khác nhau vì chỉ người trực được hạ P1.

---

## `giu-rieng-phieu-nhan-2.csv`

- **Mục đích**: Phiếu trống cho người gán nhãn thứ hai (T020). Mỗi dòng một tin của hai tệp trên, không có nhãn đang dùng.
- **Cách sinh**: `python eval/label_sheet.py phieu --cases eval/cases/giu-rieng-01.yaml eval/cases/giu-rieng-02.yaml --out eval/cases/giu-rieng-phieu-nhan-2.csv`. Cách điền: mục "Phiếu của tập giữ riêng" trong `eval/HUONG-DAN-GAN-NHAN.md`.
- **Tổng hợp hay thật**, **dữ liệu cá nhân**, **giấy phép**: như hai tệp trên.
- **Vai trò trong đánh giá**: chứa tin giữ riêng, nên người chỉnh quy tắc hay lời nhắc cũng không mở.

---

## `manifest.yaml`

- **Mục đích**: Bảng khai vai trò tập (`role`: `phat-trien`, `hieu-chuan`, `giu-rieng`), tính năng sở hữu (`owner`) và địa bàn (`area`) cho mọi tệp ca trong `eval/cases/` và `eval/e2e/` (F24 `T011`).
- **Nguồn và mẫu hình**: Khai báo trực tiếp danh mục tệp ca hiện có trong repo theo lược đồ `CaseFileManifest` của F24.
- **Cách sinh**: Biên soạn thủ công và kiểm tự động bởi `test_case_files_declare_role` trong `backend/tests/test_eval_cases.py`.
- **Tổng hợp hay thật**: Tệp siêu dữ liệu cấu hình (không chứa dữ liệu người dùng hay nội dung tin).
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Đã kiểm tự động trong CI (tệp thiếu dòng bị coi là `phat-trien`).
- **Vai trò trong đánh giá**: **`phat-trien`** — bảng siêu dữ liệu quản trị vai trò tập cho toàn bộ khung đánh giá F24 và sổ đóng băng `eval/FROZEN.md`.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chỉ khai báo vai trò tập; việc đóng băng SHA-256 chính thức được quản lý riêng tại `eval/FROZEN.md` và `eval/freeze.py`.

## `phan-biet-muc.yaml`: 120 tin phân biệt mức (F11)

- **Mục đích:** kiểm bộ quy tắc có hiểu khác biệt giữa P2 và P3, giữa ca đã xong và ca còn mở, thay vì thuộc câu của S1 và S3.
- **Nguồn và mẫu hình:** tin ngắn viết theo cách gõ thường ngày của ba vùng Bắc, Trung, Nam; 30 tin P1, 50 tin P2, 40 tin P3; 40 tin không dấu. Không chép câu nào từ S1, S3 hay kiểm thử.
- **Cách sinh:** Claude Code (Opus 5.6) viết ngày 24/12/2026, trước khi đọc và sửa luật trong lần làm này. Tệp chạy một lần lúc đầu và một lần lúc cuối.
- **Tổng hợp hay thật:** tổng hợp hoàn toàn. Tên người, xóm, ấp là đặt ra.
- **Dữ liệu cá nhân:** không có số điện thoại, không có họ tên đầy đủ.
- **Rà nhãn:** chưa rà. Nhãn do AI gán theo `eval/HUONG-DAN-GAN-NHAN.md`, chưa có người đọc lại.
- **Vai trò:** tập phát triển (`phat-trien`). Số đo trên tệp này là số phát triển.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** người viết tin cũng là người sửa luật, nên tin không đại diện cho tin thật. Phần lớn tin không có tên xã; khi chạy, mỗi tin kèm một ghim trong địa bàn để thấy được mức, vì luật "không có nơi dùng được thì chờ người trực" sẽ che mức.

---

## `cap-ho.yaml`: 103 cặp tin hai hộ hay một hộ (F09)

- **Mục đích:** đo bước gộp có nhập nhầm hai hộ gần nhau thành một sự vụ không, và luật chống gộp nhầm làm mất bao nhiêu lần gộp đúng.
- **Nguồn và mẫu hình:** mỗi cặp là hai tin từ hai số khác nhau, cách nhau 25 phút khi chạy. 52 cặp là hai hộ cùng thôn hay cùng đường, 51 cặp là một hộ được báo hai lần. Có số nhà, hẻm, ngõ, kiệt, lô; tên gọi theo thứ (Hai, Ba, Tư); tên trùng từ thường (Minh, Thành, Chi); vợ chồng; người thân ở xa; hàng xóm báo giúp; ô địa chỉ của biểu mẫu; ghim. Có tin có dấu, không dấu, chữ thường, viết hoa cả câu, teencode. Không chép câu nào từ kịch bản hay kiểm thử.
- **Cách sinh:** Claude Code (Opus 5.6) viết ngày 24/12/2026, trước khi sửa luật khóa hộ. Số của luật cũ được ghi lại và commit trước khi sửa (`specs/009-dedup-clustering/research.md` R2d).
- **Tổng hợp hay thật:** tổng hợp hoàn toàn. Tên người và số nhà là đặt ra; tên thôn, đường ghép tự do, không phải địa chỉ có thật.
- **Dữ liệu cá nhân:** không có số điện thoại, không có họ tên đầy đủ.
- **Rà nhãn:** nhãn đề xuất do AI, chưa rà.
- **Vai trò:** tập phát triển (`phat-trien`). Số đo trên tệp này là số phát triển.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** người viết cặp cũng là người sửa luật. Các cặp "hai hộ" cố ý viết gần giống nhau, khó hơn tin thật, nên tỉ lệ gộp nhầm ở đây không phải tỉ lệ ngoài đời. Vài cặp không có gì để phân biệt (hai nhà cùng thôn tả cùng cảnh ngập), người đọc cũng không chắc được.

---

## `cap-ho-kiem.yaml` (44 cặp) và `cap-ho-kiem-2.yaml` (30 cặp): tin viết sau khi có luật (F09)

- **Mục đích:** xem luật chống gộp nhầm có chỉ đúng với các cặp của `cap-ho.yaml` không.
- **Nguồn và mẫu hình:** 24 và 16 cặp hai hộ, 20 và 14 cặp một hộ, cùng khuôn với `cap-ho.yaml`, ở các xã và thôn khác, chuyện kể khác.
- **Cách sinh:** Claude Code (Opus 5.6) viết ngày 24/12/2026, mỗi tệp commit trước khi chạy. Lần chạy đầu của tệp thứ nhất cho kết quả kém hơn tập phát triển nhiều và đã làm đổi luật, nên tệp đó từ đấy là tập đã thấy. Tệp thứ hai viết sau lần đổi cuối và chạy một lần.
- **Tổng hợp hay thật:** tổng hợp hoàn toàn. Tên người, số nhà là đặt ra; tên thôn, đường ghép tự do.
- **Dữ liệu cá nhân:** không có số điện thoại, không có họ tên đầy đủ.
- **Rà nhãn:** nhãn đề xuất do AI, chưa rà.
- **Vai trò:** `phat-trien` trong bảng khai. Không phải tập giữ riêng: người viết cặp cũng là người sửa luật, nên biết luật tìm gì.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** nhỏ, một người viết, cặp hai hộ cố ý viết gần giống nhau. Không thay cho phép đo trên tập giữ riêng.

---

## `chiu-loi-go.yaml`: 115 tin gõ không dấu, teencode, dính chữ (F07)

- **Mục đích:** tìm tin P1 bị đọc thấp vì cách gõ hoặc cách nói, và các tin gần giống mà vô hại, trước khi chốt luật.
- **Nguồn và mẫu hình:** 53 tin P1, 7 tin P2, 55 tin P3, sáu nhóm: lật ghe có người bám, bị vật nặng đè hay kẹp, bị nước đưa về phía cống hay cầu, chữ gõ dính nhau, không dấu và teencode, trộn tiếng Việt với tiếng Anh.
- **Cách sinh:** Claude Code (Opus 5.6) viết ngày 24/12/2026, sau khi đọc bộ quy tắc và trước khi sửa luật. Không chép câu nào từ S1, S3 hay kiểm thử.
- **Tổng hợp hay thật:** tổng hợp hoàn toàn. Tên người, xóm là đặt ra; vài tên xã, cầu là địa danh có thật.
- **Dữ liệu cá nhân:** không có số điện thoại, không có họ tên đầy đủ.
- **Rà nhãn:** nhãn đề xuất do AI, chưa rà.
- **Vai trò:** tập phát triển (`phat-trien`). Số đo trên tệp này là số phát triển.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** người viết tin cũng là người sửa luật và đã đọc luật trước khi viết, nên tin không đại diện cho tin thật. Nhóm P1 cố ý chọn cách nói khó, nên tỷ lệ bắt được lúc đầu thấp hơn nhiều so với S1 và S3.

---

## `doc-cap-cuu.yaml`: 500 tin kể ca cấp cứu bằng lời thường ngày (F07 T052, T053)

- **Mục đích:** tìm ca cấp cứu bị đọc thấp vì người dân không dùng từ "cấp cứu", và tin dễ nhầm mà vô hại; đồng thời là tập học của người đọc thứ hai.
- **Nguồn và mẫu hình:** 250 tin P1, 170 tin không phải P1, 80 tin mơ hồ; nhóm chính: bệnh nặng, tai nạn, đuối nước, sạt lở, cháy, điện giật, ngộ độc, tự hại, chuyện cũ, con vật, nói đùa, hỏi thông tin.
- **Cách sinh:** ba lượt agent AI (Claude Code, Opus 5.6) viết riêng ngày 25/12/2026, không được xem luật; lượt ba chia theo 9 giọng người viết. Mỗi lượt được chấm một lần khi còn mới, rồi mới đọc để sửa luật.
- **Tổng hợp hay thật:** tổng hợp hoàn toàn.
- **Dữ liệu cá nhân:** không có số điện thoại, không có họ tên đầy đủ.
- **Rà nhãn:** nhãn đề xuất do AI, chưa có người chuyên môn y tế hay cứu nạn rà.
- **Vai trò:** tập phát triển (`phat-trien`). Số đo hiện nay trên tệp này là số phát triển, lạc quan.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** tỷ lệ ca cấp cứu cao hơn hẳn thực tế, nên không dùng để ước lượng số tin chờ người trực trong một trận lũ; việc đó đếm trên S1 và S3.

---

## `het-thuoc.yaml`: 1.950 tin nói về thuốc, ôxy, chạy thận (F07 T055)

- **Mục đích:** tìm ca hết thuốc sống còn bị đọc thấp, ca hết thuốc thường bị đọc cao, và tin có chữ "thuốc" mà không ai cần cứu.
- **Nguồn và mẫu hình:** năm lô T1 (870 tin), T2, T3, T4, T5 (mỗi lô 270); 894 tin P1, 477 tin P2, 579 tin không có nhu cầu y tế. Nhóm chính: insulin, thuốc tim, thuốc hen, động kinh, chống đông, ôxy, chạy thận, lọc màng bụng, thuốc huyết áp, thuốc thường, để quên thuốc, hỏi đáp, con vật, nói ví von.
- **Cách sinh:** agent AI (Claude Code) viết từ 25 đến 31/12/2026, không được xem luật. T2 đến T5 do mười hai lượt người viết khác nhau viết, mỗi lô được chấm đúng một lần trên bản luật đã commit, sau đó mới đọc để sửa luật (`specs/007-typed-extraction/research.md`, R-12).
- **Tổng hợp hay thật:** tổng hợp hoàn toàn.
- **Dữ liệu cá nhân:** không có số điện thoại; tên người là tên gọi trong nhà do agent đặt.
- **Rà nhãn:** nhãn do AI gán theo quy ước "Hết thuốc" trong `eval/HUONG-DAN-GAN-NHAN.md`; T2 đến T5 có hai lượt gán nhãn độc lập, chưa có người chuyên môn y tế rà.
- **Vai trò:** tập phát triển (`phat-trien`). Luật đã được sửa theo cả năm lô, nên số đo hiện nay trên tệp này là số phát triển, lạc quan.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** tỷ lệ tin cấp cứu cao hơn hẳn thực tế; người viết và người gán nhãn cùng họ mô hình.

---

## `bo-qua.yaml`: 607 tin cấp cứu mà luật bỏ qua từng nuốt (F07 T055)

- **Mục đích:** giữ cho các luật bỏ qua (chuyện cũ, đùa, hỏi kiến thức, thú nuôi, đã có người đưa thuốc tới) không nuốt ca thật lần nữa.
- **Nguồn và mẫu hình:** 607 tin, tất cả là cấp cứu, mỗi tin mang đúng chữ mà một luật bỏ qua bắt vào.
- **Cách sinh:** agent AI (Claude Code) đọc luật rồi cố ý viết để luật sai, ngày 31/12/2026.
- **Tổng hợp hay thật:** tổng hợp hoàn toàn.
- **Dữ liệu cá nhân:** không có số điện thoại; tên người là tên gọi trong nhà do agent đặt.
- **Rà nhãn:** nhãn do AI, chưa có người chuyên môn y tế rà.
- **Vai trò:** tập phát triển (`phat-trien`). Người viết đã đọc luật và luật được sửa theo chính các tin này, nên tỷ lệ trên tệp không nói gì về độ chính xác.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** không có tin vô hại nào, nên không cho thấy giá phải trả về báo động giả; xem lô T4 và T5 của `het-thuoc.yaml`.

---

## `doc-cap-cuu-kiem.yaml`: 240 tin viết sau khi mã đã commit (F07 T052, T053)

- **Mục đích:** đo luật và người đọc thứ hai trên người viết chưa từng thấy, một lần.
- **Nguồn và mẫu hình:** 120 tin P1, 80 tin không phải P1, 40 tin mơ hồ; 12 kiểu người viết (nói cho máy gõ chữ, đồng bào vùng cao, cụ già, trẻ em, gõ tắt, ba vùng phương ngữ, trưởng thôn, người báo hộ...).
- **Cách sinh:** hai agent AI trên hai mô hình khác nhau (Opus 5.6 và Sonnet) viết ngày 25/12/2026 theo cùng một đề bài, không được mở tệp nào khác.
- **Tổng hợp hay thật:** tổng hợp hoàn toàn.
- **Dữ liệu cá nhân:** không có số điện thoại, không có họ tên đầy đủ.
- **Rà nhãn:** nhãn đề xuất do AI, chưa rà.
- **Vai trò:** `phat-trien` trong bảng khai vì đây không phải tập giữ riêng của F24; chấm một lần tại commit `941ee0b5`, chưa ai đọc nội dung để sửa luật.
- **Giấy phép:** cùng giấy phép với repo.
- **Giới hạn:** cùng họ mô hình với người viết tập học, nên dễ hơn tin của người thật.

# Datasheet: Bộ ca đánh giá (`eval/cases/`) — [Tên dự án]

Tài liệu mô tả từng tệp YAML trong `eval/cases/` theo yêu cầu gói minh bạch F28 (`T052`, `AC-F28-17`) và quy ước phân vai tập của F24 (`eval/cases/manifest.yaml`, `eval/FROZEN.md`).

---

## `tiep-nhan.yaml`

- **Mục đích**: Bộ ca hồi quy đường ống tiếp nhận — trích xuất — vị trí — xếp mức ưu tiên chạy tự động trong CI (`test_eval_cases.py`) và promptfoo.
- **Nguồn và mẫu hình**: 43 ca tổng hợp gồm 21 ca ban đầu (tiếng Việt có dấu, không dấu, teencode, tên hành chính cũ, che SĐT) và ca 22–43 từ phiên dò thử gõ trực tiếp ngày 10/12/2026 (tiếng Anh, tọa độ độ-phút-giây, câu hỗn hợp "đã an toàn nhưng...").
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

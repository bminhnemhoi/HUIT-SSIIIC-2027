# Phiếu chờ duyệt: F16 T056, F20 T035 và T047, F25 T001, F32 T051

Soạn ngày 31/12/2026 trên nhánh `hieuhcod0904/kairos-claude-2`. **Vai A duyệt ngày 02/01/2027: T035, T047, T056 b, T056 c, F32 T051, đều theo đề xuất.** Còn chờ: T001 (bộ slide đã chiếu 12/12), T056 a (từ khóa, chờ Luân). Người duyệt trả lời ở issue #42; sau đó
mới ghi quyết định, ngày và vai vào tệp tương ứng rồi đánh dấu việc.

| Mã | Cần quyết | Đề xuất | Ai quyết | Chi tiết |
|---|---|---|---|---|
| T001 | Bộ slide và lời thoại nào đã dùng ngày 12/12 | xác nhận một trong ba bộ ở mục 1; cả ba đều đạt | Vai A | mục 1 |
| T035 | Nội dung `DONG-Y.md`, người chịu trách nhiệm, hạn trả lời khi rút đồng ý | duyệt bản 31/12; 3 ngày; chỉ mời người đủ 18 tuổi | Vai A | `eval/asr/DONG-Y.md` |
| T047 | Hạn xóa âm thanh tập đánh giá, đoạn trình diễn, bản ký | 07/02/2027; 10/01/2027; 09/03/2027 | Vai A | `specs/020-voice-intake/research.md` R8 |
| T056 a | Thêm từ khóa trả lời | danh sách ở R-13 | Vai C, Luân; Vai A duyệt | `specs/016-citizen-feedback/research.md` R-13 |
| T056 b | Câu `DA_GIAO_DOI` | bản 2, bỏ "Ở nơi cao" | Vai A | như trên |
| T056 c | Năm câu `REPLY_ACK` chưa ghi người duyệt | duyệt nguyên văn | Vai A | như trên |
| F32 T051 | DoD ghi "kiểm thử của F32 xanh khi chạy với Postgres", nhưng backend chưa có kho Postgres cho F32 | thu DoD về hợp đồng lược đồ (đã xanh trên CI) và tách kho Postgres thành việc của bản thí điểm | Minh | `specs/032-safety-check-in/tasks.md` T051 |

T035 và T047 phải xong trước buổi ghi âm đầu tiên. Hạn 30 ngày cho tin thoại của người dân đã được Vai A duyệt ngày 23/12/2026, không cần
quyết lại.

## 1. Biên bản rà lời thoại và slide Vòng Loại (F25 T001)

Tìm trong toàn bộ chữ và ghi chú người nói: "vết", "quan sát", "Langfuse", "telemetry", "OpenTelemetry", "token", "chi phí", "đồng", "USD".

| Tài liệu | Bản rà | Truy vết từng yêu cầu | Chi phí |
|---|---|---|---|
| `trinh-bay/SlideVongLoai_DT38.pptx`, `trinh-bay/kich-ban-noi.md` | nhánh này | không nhắc | "Chi phí [Mục tiêu]"; lời nói "Chi phí là ước tính" |
| `slides/vong-loai/index.html`, `kich-ban-noi.md` | `docs/slide-kairos`, `36da1702` | không nhắc | "Chi phí ước tính", nhãn "Mục tiêu"; lời nói "Chi phí là ước tính" |
| `11-slide-va-kich-ban.md` | `docs/luan-slide-vong-loai`, `480678d8` | không nhắc | "[Mục tiêu]"; lời nói "là ước tính" |
| `bao-cao/BaoCao_VongLoai_DT38.docx` | nhánh này | "vết xử lý và chi phí (F25)" nằm ở lộ trình 27/12/2026–02/01/2027 | "chi phí ước tính [Mục tiêu]" |

**Kết quả: 0 câu nói truy vết đã chạy, 0 câu nói chi phí là số đo thật.** Câu "mọi quyết định vào nhật ký chuỗi băm" nói về nhật ký quyết
định (F02), không phải truy vết của F25.

Giới hạn:

- Bản đã điền tên và bản chiếu ngày 12/12 lưu ngoài Git nên chưa rà được. Vai A xác nhận bản đó thuộc bộ nào và có sửa chữ gì không.
- `docs/DE-AN-SAN-PHAM.md` mục Stack xếp "Langfuse, OpenTelemetry" vào giai đoạn "MVP", còn `docs/FEATURES.md` xếp F25 vào GĐ1. Đây không phải
  slide hay lời thoại; đề xuất Vai A sửa thành "Chung kết" nếu nộp lại đề án.

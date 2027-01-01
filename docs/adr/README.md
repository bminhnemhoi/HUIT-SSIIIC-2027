# Hồ sơ quyết định kiến trúc (ADR)

Thư mục này ghi lại các quyết định kiến trúc có tác động dài hạn của [Tên dự án], theo định dạng
MADR (Markdown Architectural Decision Records, `https://adr.github.io/madr/`), viết bằng tiếng Việt.
Mỗi ADR nêu bối cảnh, các phương án đã xem xét, quyết định, hệ quả, cách xác nhận tuân thủ và bằng chứng.
Bằng chứng dùng lại nguồn đã trích trong `reports/Nâng cấp Aegis cho SSIIC 2026.md` và
`docs/DE-AN-SAN-PHAM.md`; nhãn `[S]` nghĩa là nguồn mới thấy qua trích đoạn, chưa đối chiếu trang gốc.

ADR phải khớp với hiến pháp `.specify/memory/constitution.md`. Khi một ADR cần làm trái hiến pháp, sửa
hiến pháp trước theo quy trình quản trị của nó.

## Danh mục

| Số | Tiêu đề | Trạng thái | Ngày | Nguyên tắc hiến pháp |
|---|---|---|---|---|
| [0001](0001-supervisor-tat-dinh-ban-giao-co-kieu.md) | Dùng supervisor tất định và bàn giao có kiểu thay vì bầy tác tử tự do | Chấp nhận | 2026-12-09 | II, III |
| [0002](0002-langgraph-lam-khung-dieu-phoi.md) | LangGraph 1.3 làm khung điều phối | Chấp nhận | 2026-12-09 | III, V |
| [0003](0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md) | LLM không quyết định ưu tiên hay điều động: quy tắc, MCDA và solver | Chấp nhận | 2026-12-09 | I, IV |
| [0004](0004-vroom-cho-mvp-valhalla-ortools-sau.md) | VROOM cho MVP; Valhalla và OR-Tools sau | Chấp nhận | 2026-12-09 | IV, VII |
| [0005](0005-luu-tru-repository-sqlite-postgres.md) | Lưu trữ: giao diện repository; bộ nhớ và SQLite cho demo; Postgres, PostGIS, pgvector cho thí điểm | Chấp nhận | 2026-12-09 | VI, VII, IX |
| [0006](0006-offline-first-ollama-pmtiles-cache.md) | Offline-first với Ollama, PMTiles và bộ đệm có nhãn `cached`/`live` | Chấp nhận | 2026-12-09 | VII, VIII |
| [0007](0007-chinh-sach-giay-phep.md) | Chính sách giấy phép: không AGPL, GPL hay NC trong sản phẩm | Chấp nhận | 2026-12-09 | IX, X |
| [0008](0008-nhat-ky-quyet-dinh-chuoi-bam.md) | Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm | Chấp nhận | 2026-12-09 (cập nhật 2026-12-11) | I, VI |
| [0009](0009-cong-dich-vu-ban-do-goong-tuy-chon.md) | Cổng dịch vụ bản đồ; Goong REST V2 là nguồn trực tuyến tùy chọn | Đề xuất | 2026-12-10 | V, VI, VII, VIII, IX |
| [0010](0010-bo-dinh-tuyen-trong-tien-trinh.md) | Tìm đường ngay trong máy chủ, trên mạng đường OpenStreetMap dựng sẵn | Đề xuất | 2026-12-31 | IV, VII, IX |

## Cách thêm một ADR

1. Chép cấu trúc của một ADR sẵn có, đặt số kế tiếp bốn chữ số và tên tệp tiếng Việt không dấu,
   kebab-case, ví dụ `0009-ten-quyet-dinh.md`.
2. Trạng thái bắt đầu là `Đề xuất`. Sau khi trưởng nhóm và ít nhất một thành viên khác duyệt trong pull
   request, đổi thành `Chấp nhận`.
3. Không sửa quyết định của ADR đã chấp nhận. Muốn đổi quyết định, viết ADR mới và đổi trạng thái ADR cũ
   thành `Bị thay thế bởi ADR-xxxx`. Từ 11/12/2026 được sửa phần mô tả cho khớp mã hiện có (phần nào đã có, phần
   nào là việc còn mở, tên kiểm thử) khi phương án đã chọn không đổi: thêm dòng `Cập nhật` ghi ngày và lý do ở đầu
   ADR, ghi ngày cập nhật vào bảng danh mục, và trưởng nhóm cùng ít nhất một thành viên khác duyệt trong pull
   request. Bản trước xem trong lịch sử Git.
4. Thêm một dòng vào bảng danh mục ở trên. Nếu ADR kéo theo phụ thuộc mới, ghi phụ thuộc vào
   `docs/KHAI-BAO-SU-DUNG-AI.md`.

## Cấu trúc mỗi ADR

- **Bối cảnh và vấn đề**: tình huống và câu hỏi cần quyết.
- **Yếu tố quyết định**: tiêu chí dùng để so phương án.
- **Các phương án đã xem xét**.
- **Quyết định**: phương án chọn và lý do.
- **Hệ quả**: tích cực, tiêu cực, rủi ro còn lại.
- **Xác nhận tuân thủ**: kiểm thử, rà soát hoặc chỉ số cho biết quyết định đang được tôn trọng.
- **Ưu và nhược điểm của các phương án**.
- **Bằng chứng và tham khảo**.

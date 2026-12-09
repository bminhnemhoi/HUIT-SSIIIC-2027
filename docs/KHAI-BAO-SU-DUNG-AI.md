# Khai báo sử dụng công cụ AI và phụ thuộc

Thể lệ HUIT SSIIC 2026 (Điều 2.4) yêu cầu tuân thủ quy định về **tỷ lệ trùng lặp** và **việc sử dụng công cụ AI hỗ trợ**. BTC cũng có quyền kiểm tra mã nguồn và dữ liệu (Điều 6). File này ghi lại trung thực việc dùng AI để đội trả lời được ngay khi được hỏi.

**Cách ghi:** mỗi lần dùng AI đáng kể thì thêm một dòng vào bảng phù hợp. Đáng kể nghĩa là AI sinh mã, nội dung, dữ liệu hoặc nghiên cứu.

## 1. Nghiên cứu và tài liệu

| Ngày | Công cụ AI | Việc AI làm | Đầu ra | Người rà soát | Ghi chú |
|---|---|---|---|---|---|
| 08/12/2026 | Trợ lý AI (agent) | Trích xuất 3 PDF thể lệ/thông báo, tóm tắt, crawl web công khai | `docs/HUIT-SSIIC-2026/*` | Hiếu | Nội dung quy định lấy nguyên văn từ thể lệ Final |
| 09/12/2026 | Claude Code (Opus 5.5, Fable 5.2) với 6 agent nghiên cứu song song | Khảo sát Aegis gốc và các dự án thi; bối cảnh Việt Nam; sản phẩm quốc tế; mã nguồn mở; paper; dữ liệu, API và chi phí | `research_notes/Nâng cấp Aegis cho SSIIC 2026/01–06` | *(điền tên)* | Mỗi dữ kiện có URL. Nhãn [S] hoặc snippet nghĩa là chưa mở trang gốc |
| 09/12/2026 | Claude Code (Opus 5.5) | Tổng hợp bản mô tả dự án từ 6 ghi chú | `reports/Nâng cấp Aegis cho SSIIC 2026.md` | *(điền tên)* | Phải kiểm 20 mục ở mục 14.2 trước khi đưa lên slide |
| 09/12/2026 | Claude Code (Opus 5.5) | Tạo bộ khung làm việc cho AI coding agent: `AGENTS.md`, `CLAUDE.md`, hook, skill, cấu hình pre-commit | `.claude/`, `AGENTS.md`, `CLAUDE.md`, `.pre-commit-config.yaml` | *(điền tên)* | Hook đã được kiểm thử |
| 09/12/2026 | Claude Code (Opus 5.5) | Khởi tạo GitHub Spec Kit v1.4.9; soạn hiến pháp dự án, danh mục tính năng F01–F37 để chia spec, 8 ADR và tổng quan kiến trúc, rút từ đề án và bản mô tả | `.specify/`, `.claude/skills/speckit-*`, `docs/FEATURES.md`, `docs/adr/`, `docs/kien-truc/README.md` | *(điền tên)* | Sơ đồ Mermaid đã kiểm bằng mermaid-cli; con số chưa đo gắn nhãn [Mục tiêu]; trưởng nhóm duyệt từng spec trước khi giao việc |

## 2. Mã nguồn

| Ngày | Công cụ AI | Phần mã (đường dẫn) | Mức độ (gợi ý / viết nháp / viết chính) | Người rà soát | Kiểm thử đi kèm |
|---|---|---|---|---|---|
| | | | | | |

## 3. Dữ liệu

| Ngày | Công cụ AI | Kịch bản / tập dữ liệu | Dữ liệu là tổng hợp? | Ai gán hoặc rà nhãn | Ghi chú |
|---|---|---|---|---|---|
| | | | | | |

## 4. Phụ thuộc và giấy phép

Chính sách: không dùng phụ thuộc AGPL, GPL hay phi thương mại trong `app/` và `web/` (xem `AGENTS.md` mục 5).

| Phụ thuộc | Phiên bản | Giấy phép | Dùng ở đâu | Lý do chọn |
|---|---|---|---|---|
| GitHub Spec Kit (`specify-cli`) | 1.4.9 | MIT | Công cụ phát triển: `.specify/`, `.claude/skills/speckit-*`; không đi vào sản phẩm | Quy trình spec → plan → tasks có cổng kiểm tra hiến pháp |

## 5. Công trình tham khảo (không sao chép mã)

| Công trình | Quan hệ với dự án |
|---|---|
| Aegis: Autonomous Multi-Agent Crisis Command (Devpost, giải Nhì Gemini 3 Hackathon) | Nguồn cảm hứng ý tưởng ban đầu. **Không dùng** mã, giao diện, dữ liệu hay thuật ngữ riêng. Mã gốc không có giấy phép |
| S-AegisFortis (Phenikaa) | Dự án khác cùng lĩnh vực, chỉ dùng để so sánh |
| thongtincuuho.org, Cứu hộ miền Trung (2020) | Bài học về quy trình tình nguyện và các vấn đề còn hở |
| PetaBencana / CogniCity, SOCDA, Spectee | Mẫu hình chatbot tiếp nhận có cấu trúc và cách xác minh |

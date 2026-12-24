# 05. Lộ trình và danh mục đủ tính năng

## 1. Sáu giai đoạn (lấy từ đề án mục 11)

| GĐ | Mốc | Mục tiêu | Điều kiện xong |
|---|---|---|---|
| **GĐ0** | Vòng Loại 12/12/2026 (đóng băng mã 16:00 11/12) | Lát cắt dọc chạy đầu–cuối trên kịch bản S1 | Chạy đầu–cuối 3 lần liên tiếp không lỗi, chạy được khi rút mạng (F27 AC-03) |
| **GĐ1** | Chung kết 08/01/2027 | Nguyên mẫu đủ tính năng, có số đo trên kịch bản giữ riêng, bốn kịch bản S1–S4 | Mọi story `[GĐ1]` đạt; bảng chỉ số và so sánh với nhóm người làm thủ công; gói minh bạch |
| **GĐ2** | Quý I–II/2027 | Thí điểm chế độ bóng ở một phường TP.HCM và một xã Đắk Lắk | Chạy song song cách làm cũ 4–8 tuần, không dùng để quyết định thật |
| **GĐ3** | Mùa lũ 2027 | Vận hành có giám sát ở một tỉnh, trực 24/7 | Hồ sơ DPIA và tự phân loại AI được chấp thuận; diễn tập đạt |
| **GĐ4** | 2028 | Ba đến năm tỉnh; liên thông tổng đài 113 | Nối được 113 theo chuẩn họ công bố |
| **GĐ5** | 2029 | Mở cho các nước ASEAN chịu lũ | Bản địa hóa ngôn ngữ, đơn vị hành chính, kênh nhắn tin |

**Luật "xong Spec Kit là xong sản phẩm".** Mọi tính năng, kể cả GĐ2+, đều có spec và task. Phần phụ thuộc bên
ngoài được làm theo luật kết nối kèm bản giả lập (`02-kien-truc.md` mục 8), nên khi mọi task đã xong thì sản phẩm
chạy đủ mọi luồng theo idea. Các giai đoạn sau chỉ còn: cắm kết nối thật, việc ngoài mã (thư hợp tác, hồ sơ pháp
lý, đào tạo) và cải tiến (tính năng mới đánh số từ F44).

## 2. Danh mục đủ tính năng

Ký hiệu cột GĐ: số đầu là giai đoạn bắt đầu; "0–1" nghĩa là có phần ở cả GĐ0 và GĐ1.

### M1 Cổng công dân

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F05 | Tiếp nhận đa kênh: form web, bot, SMS theo mẫu, nút "Gửi vị trí của tôi" | 0–1 | Nút gửi vị trí thuộc lựa chọn B của #6 |
| F16 | Phản hồi người dân: mã phiếu, trạng thái, hỏi pin, hướng dẫn chờ theo mẫu | 0–1 | Không hứa giờ đến khi đội chưa lên đường |
| F20 | Đầu vào giọng nói, voicebot mô phỏng chạy trên laptop | 0–1 | GĐ0 một đoạn phiên âm sẵn |
| F21 | Đầu vào hình ảnh, cờ "cần người xem" | 1 | Không bao giờ tự loại yêu cầu |
| F30 | Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều | 2 | Kết nối kèm giả lập |
| F31 | Voicebot nhận cuộc gọi tràn | 3 | Kết nối tổng đài kèm giả lập |
| F32 | Điểm danh an toàn do người có thẩm quyền kích hoạt | 1 | Kéo lên từ GĐ2+ |
| F42 | Trợ lý đồng hành phía người dân | 2 | Hỏi đáp theo mẫu đã duyệt, không tư vấn y tế |

### M2 Lõi trí tuệ

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F01 | Lõi miền: hợp đồng dữ liệu, máy trạng thái 16 trạng thái, bất biến | 0 | Sửa lỗi P1 kẹt sau `ESCALATED` |
| F03 | Supervisor: đồ thị tất định có điểm lưu và điểm chờ người | 0–1 | Bản tham khảo của Hiếu Ngô (PR #7) |
| F06 | Chuẩn hóa tiếng Việt | 0–1 | |
| F07 | Trích xuất có kiểu, cổng mô hình tương thích OpenAI | 0–1 | |
| F08 | Vị trí: địa danh cũ sang mới, Plus Code, đa giác xã | 0–1 | Chặn tọa độ ngoài địa bàn |
| F09 | Gộp trùng | 0–1 | Chỉ tự gộp khi trùng số **và** cùng hộ hoặc vị trí gần |
| F10 | Sổ bằng chứng, điểm tin cậy, đếm nguồn theo người quan sát gốc | 0–1 | |
| F11 | Xếp ưu tiên có lý do, sàn P1, từ chối | 0–1 | Sửa lỗi tự hạ P1 |
| F14 | Đề xuất điều động và cổng phê duyệt | 0–1 | Sửa lỗi hai P2 chiếm chỗ một P1 |
| F19 | Ba chế độ vận hành | 0–1 | |
| F22 | Lớp nguy cơ theo xã | 0–1 | GĐ0 lớp tĩnh |
| F23 | Tìm đường tránh vùng ngập | 1 | |
| F34 | Máy trạm tại xã: chạy độc lập, đồng bộ, xung đột đưa cho người | 2 | Hiếu Ngô đánh giá trước |
| F37 | Vòng học có quản trị | 2 | |

### M3 Bàn điều hành

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F12 | Bàn trực xã | 0–1 | Ô độ phủ, thẻ chuyển giao ở GĐ1 |
| F13 | Duyệt, sửa, ghi đè, gộp, tách | 0–1 | |
| F33 | Trung tâm điều hành tỉnh | 2 | Bản mô phỏng ba xã có thể trình diễn ở GĐ1 nếu kịp |
| F38 | Người không lên tiếng: sổ trạng thái hộ, hàng rà soát, bản đồ im lặng hai tầng | 1 | Gộp F39 (thẻ nhà mẫu) và đề xuất ở issue #6 |
| F39 | (Đã gộp vào F38) | — | Giữ ID để truy vết |
| F40 | Sa bàn 3D nước dâng | 1 | Nhãn "mô phỏng ước tính" |

### M4 Hiện trường

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F15 | Thẻ nhiệm vụ, bốn nút, dấu "đã kiểm tra" từng nhà | 0–1 | Bản tham khảo của Hiếu Ngô (PR #8) |
| F29 | Ứng dụng hiện trường chạy khi không có mạng | 2 | |

### M5 Dữ liệu và mô phỏng

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F04 | Trình phát lại S1–S4 | 0–1 | |
| F24 | Đánh giá: kịch bản giữ riêng, so với người, đo độ phủ | 0–1 | |
| F35 | Diễn tập có chấm điểm | 2 | |

### M6 Liên thông

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F17 | Báo cáo tình hình và CAP, in mã băm gốc | 0 | Bản tham khảo của Hiếu Ngô (PR #9) |
| F36 | Liên thông 112/113, EDXL, CAP ký số | 4 | Kết nối kèm giả lập |
| F43 | Bản địa hóa cho ASEAN | 5 | Ngôn ngữ, đơn vị hành chính, kênh |

### M7 Lớp tin cậy

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F02 | Nhật ký chuỗi băm | 0–1 | |
| F18 | Luật chặn | 0–1 | |
| F25 | Theo dõi và truy vết | 1 | |
| F26 | Xác thực và phân quyền | 0–1 | Bản tham khảo của Hiếu Ngô (PR #11) |
| F27 | Đóng gói, triển khai, CI | 0–1 | |
| F28 | Minh bạch và tuân thủ | 1 | |

### Nền chung

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F41 | Hệ thiết kế và `DESIGN.md` | 1 | Tiến chủ trì |

## 3. Thứ tự viết spec

| Lượt | Nội dung | Mốc |
|---|---|---|
| 0 | Thư mục `docs/tong-the/`, cập nhật `docs/FEATURES.md`, nháp PR sửa hiến pháp | 10/12 (xong) |
| 1 | Gói đầy đủ của F01, F02, F18 (PR #17–#19) và 18 gói ở PR #20 (F04, F06–F14, F20–F25, F27, F28), do Minh viết và rà độc lập, là bản chính; Tiến rà chéo với bản F09, F11–F14 của mình và bổ sung chỗ thiếu thành commit trên PR #20. Spec F03, F15, F17, F19, F26 ở PR #7–#11 (Hiếu Ngô) | 10/12 (xong) |
| 1, phần còn lại | F05, F16 (Tiến viết); plan và tasks của F03, F15, F17, F19, F26 sau khi duyệt spec | F05, F16 trước 12/12; còn lại tuần 13–19/12 |
| 2 | Spec GĐ1 mới: F32, F38, F40, F41 | 13/12 → 20/12 |
| 3 | Spec GĐ2+: F29–F31, F33–F37, F42, F43 | Đặc tả đã có trong `specs/`; chưa việc nào trong `tasks.md` được đánh dấu xong (24/12/2026) |
| Mỗi lượt | `plan.md`, `tasks.md`, `/speckit-analyze` chéo các spec | Theo lượt |

## 4. "Xong 100%" nghĩa là gì

1. Mọi task trong mọi `tasks.md` đã đánh dấu xong.
2. Mọi kịch bản `AC-Fxx-NN` có kiểm thử, và kiểm thử qua.
3. Phát lại S1–S4 đạt các chỉ số an toàn: Recall P1, ca thật bị hạ oan bằng 0, vi phạm chính sách bằng 0.
4. Mọi kết nối ra bên ngoài có bản giả lập ghi nhãn "mô phỏng" và kiểm thử hợp đồng.
5. Chạy được khi không có mạng trên laptop; có bản công khai trên máy chủ.
6. Có đủ gói minh bạch và tuân thủ (F28).

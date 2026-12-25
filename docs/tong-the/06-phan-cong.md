# 06. Phân công

Bảng này là đề xuất của Tiến (tổng tham mưu), dựa trên sở trường từng người và phần việc đã có; trưởng nhóm
duyệt cùng PR thêm thư mục này. Năm người **hỗ trợ chéo** phần của nhau: ai nhận phụ một task của người khác thì
ghi tên mình vào dòng task đó và báo người phụ trách trên issue hoặc PR.

## 1. Thành viên và vai

| Người | GitHub | Vai trong nhóm | Vai Spec Kit (`docs/FEATURES.md` mục 5.5) | Sở trường |
|---|---|---|---|---|
| Minh Ngô | @bminhnemhoi | Trưởng nhóm, duyệt và gộp PR, thuyết trình | Vai A, Vai B | Backend, duyệt, cải tiến |
| Tiến | @Towfienes | Tổng tham mưu: Spec Kit, chia việc, thiết kế | Vai A, Vai D | Frontend, `DESIGN.md`, nghiên cứu giao diện |
| Hiếu Ngô (Yuto) | @yuutosolonely | Hỗ trợ Tiến; đầu mối BTC | Vai D, Vai B | Backend kiểm duyệt, 3D, trang 3D |
| Hiếu Nguyễn | @hieuhcod0904 | Bot, kênh, triển khai | Vai B, Vai E | Bot, vận hành máy chủ |
| Luân | @luan0217091310-gif | AI và dữ liệu, đánh giá, pháp lý, thuyết trình | Vai C, Vai E | Đa năng |

Vai Spec Kit: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá; D frontend, GIS
và định tuyến; E dữ liệu, QA, trình phát lại, triển khai.

Thân spec chỉ ghi Vai A–E, không ghi tên người (`specs/README.md` mục 1.2). Bảng trên là đề xuất để trưởng nhóm
điền mục 7 "Vai và người" của `specs/README.md`.

## 2. Người phụ trách từng tính năng

"Phụ trách" là người nhận phần lớn task và chịu trách nhiệm tính năng chạy đúng. "Hỗ trợ" là người nhận phụ khi
cần. Đây khác "Chủ spec" ở `specs/README.md` mục 2, tức người viết và giữ tài liệu spec (nhiều spec do Tiến giữ
nhưng người khác triển khai).

| ID | Tính năng | Vai | Phụ trách | Hỗ trợ |
|---|---|---|---|---|
| F01 | Lõi miền, máy trạng thái | B | Minh Ngô | Hiếu Ngô |
| F02 | Nhật ký chuỗi băm | B | Minh Ngô | Hiếu Ngô |
| F03 | Supervisor | B | Hiếu Ngô | Minh Ngô |
| F04 | Trình phát lại | E | Luân | Hiếu Nguyễn |
| F05 | Tiếp nhận đa kênh | B | Hiếu Nguyễn | Minh Ngô |
| F06 | Chuẩn hóa tiếng Việt | C | Luân | Hiếu Nguyễn |
| F07 | Trích xuất có kiểu | C | Luân | Minh Ngô |
| F08 | Vị trí cũ sang mới | D | Luân | Hiếu Ngô |
| F09 | Gộp trùng | C | Luân | Minh Ngô |
| F10 | Sổ bằng chứng | C | Hiếu Ngô | Luân |
| F11 | Xếp ưu tiên | C | Minh Ngô | Luân |
| F12 | Bàn trực xã | D | Tiến | Hiếu Ngô |
| F13 | Duyệt, ghi đè | D | Tiến | Minh Ngô |
| F14 | Đề xuất điều động | B | Minh Ngô | Hiếu Nguyễn |
| F15 | Thẻ nhiệm vụ | B | Hiếu Nguyễn | Hiếu Ngô |
| F16 | Phản hồi người dân | B | Hiếu Nguyễn | Luân |
| F17 | Báo cáo, CAP | B | Minh Ngô | Luân |
| F18 | Luật chặn | B | Minh Ngô | Hiếu Ngô |
| F19 | Chế độ vận hành | B | Hiếu Ngô | Hiếu Nguyễn |
| F20 | Giọng nói | C | Hiếu Nguyễn | Luân |
| F21 | Hình ảnh | C | Hiếu Ngô | Luân |
| F22 | Lớp nguy cơ | E | Luân | Hiếu Ngô |
| F23 | Tìm đường tránh ngập | D | Minh Ngô | Hiếu Ngô |
| F24 | Đánh giá | C | Luân | Tiến |
| F25 | Theo dõi, truy vết | B | Hiếu Nguyễn | Minh Ngô |
| F26 | Xác thực, phân quyền | B | Hiếu Ngô | Hiếu Nguyễn |
| F27 | Triển khai, CI | E | Hiếu Nguyễn | Hiếu Ngô |
| F28 | Minh bạch, tuân thủ | A | Luân | Minh Ngô |
| F29 | Ứng dụng hiện trường | D | Hiếu Ngô | Hiếu Nguyễn |
| F30 | Zalo OA | B | Hiếu Nguyễn | Luân |
| F31 | Voicebot | C | Hiếu Nguyễn | Luân |
| F32 | Điểm danh an toàn | B | Hiếu Nguyễn | Tiến |
| F33 | Trung tâm tỉnh | D | Tiến | Hiếu Ngô |
| F34 | Máy trạm tại xã | B | Hiếu Ngô | Hiếu Nguyễn |
| F35 | Diễn tập | E | Luân | Tiến |
| F36 | Liên thông 112/113 | B | Minh Ngô | Hiếu Nguyễn |
| F37 | Vòng học có quản trị | C | Minh Ngô | Luân |
| F38 | Người không lên tiếng | D | Hiếu Ngô | Tiến |
| F40 | Sa bàn 3D nước dâng | D | Hiếu Ngô | Tiến |
| F41 | Hệ thiết kế | D | Tiến | Hiếu Ngô |
| F42 | Trợ lý đồng hành | C | Hiếu Nguyễn | Luân |
| F43 | Bản địa hóa ASEAN | A | Tiến | Luân |

Tổng số tính năng phụ trách: Minh Ngô 9, Tiến 5 (cộng toàn bộ Spec Kit), Hiếu Ngô 10,
Hiếu Nguyễn 10, Luân 9.

## 3. Việc trước giờ đóng băng mã (16:00 11/12/2026)

Bảng việc chính thức là `specs/README.md` mục 4 do trưởng nhóm điều phối: đường găng theo thứ tự, việc đã có mã ứng
viên trên hai nhánh `fix/gd0-an-toan` và `fix/gd0-ban-do-demo`, và việc theo từng vai (bắt buộc, nếu còn giờ, dời
sang tuần 13–19/12). Thư mục này không nhân đôi bảng đó. Ba điểm cần nhớ:

- Ba lỗi an toàn (P1 bị tự hạ, P1 kẹt ở `ESCALATED`, hai P2 chiếm chỗ một P1) luôn đi trước mọi việc khác; mã sửa
  đã có trên `fix/gd0-an-toan`, việc còn lại là kiểm thử và gộp theo các quyết định D1–D4.
- Sổ hộ và hàng rà soát (đề xuất #6, F38) **không** làm trước giờ đóng băng: F12 User Story 5 xếp chúng ở GĐ1 và chờ
  nhóm chốt #13 mục 11. Nếu nhóm chọn đưa lên demo, chỉ nói ở slide.
- F05 và F16 là hai spec GĐ0 còn thiếu; Tiến viết trước 12/12 để các spec đang dựa vào chúng (F04, F07, F12, F14,
  F18, F20, F21) đổi giả định thành tham chiếu thật.

## 4. Hồ sơ Vòng Loại

| Việc | Người |
|---|---|
| Slide 8–10 trang, kịch bản nói 7–10 phút, thuyết trình và vấn đáp ngày 12/12 | Minh Ngô, Luân (đổi ngày 11/12) |
| Báo cáo ngắn | Minh Ngô (#45, #48) |
| Video demo dự phòng 2–3 phút | Hiếu Ngô |
| Email hỏi BTC: hạn nộp, mẫu báo cáo, phiếu chấm, thời lượng mỗi đội | Hiếu Ngô |
| Kiểm số liệu có nhãn `[S]` trước khi lên slide | Luân |

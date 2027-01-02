# 05. Lộ trình và danh mục đủ tính năng

Cập nhật trạng thái ngày 25/12/2026 (Claude, Minh chưa rà). Số việc và tiêu chí từng tính năng nằm ở mục 5.

## 1. Sáu giai đoạn (lấy từ đề án mục 11)

| GĐ | Mốc | Mục tiêu | Điều kiện xong |
|---|---|---|---|
| **GĐ0** | Vòng Loại 12/12/2026 (đóng băng mã 16:00 11/12) | Lát cắt dọc chạy đầu–cuối trên kịch bản S1 | Chạy đầu–cuối 3 lần liên tiếp không lỗi, chạy được khi rút mạng (F27 AC-03) |
| **GĐ1** | Chung kết 08/01/2027 | Nguyên mẫu đủ tính năng, có số đo trên kịch bản giữ riêng, bốn kịch bản S1–S4 | Mọi story `[GĐ1]` đạt; bảng chỉ số và so sánh với nhóm người làm thủ công; gói minh bạch |
| **GĐ2** | Quý I–II/2027 | Thí điểm chế độ bóng ở một phường TP.HCM và một xã Đắk Lắk | Chạy song song cách làm cũ 4–8 tuần, không dùng để quyết định thật |
| **GĐ3** | Mùa lũ 2027 | Vận hành có giám sát ở một tỉnh, trực 24/7 | Hồ sơ DPIA và tự phân loại AI được chấp thuận; diễn tập đạt |
| **GĐ4** | 2028 | Ba đến năm tỉnh; liên thông tổng đài 113 | Nối được 113 theo chuẩn họ công bố |
| **GĐ5** | 2029 | Mở cho các nước ASEAN chịu lũ | Bản địa hóa ngôn ngữ, đơn vị hành chính, kênh nhắn tin |

**Đang ở đâu (25/12/2026).** Vòng Loại đã qua; dự án đang ở GĐ1, đóng băng mã ngày 05/01/2027. Điều kiện xong của GĐ1
còn thiếu ba việc, cả ba cần người làm:

- Ba lượt chạy liên tiếp trên laptop demo đã rút mạng (F27 T033). Kiểm thử tự động ba lượt đã đạt:
  `backend/tests/test_e2e_slice.py::test_gd0_slice_three_consecutive_runs`.
- Nhãn hai kịch bản giữ riêng cần người thứ hai rà. Đã đo một lần ngày 02/01/2027, không đạt ngưỡng an toàn: `eval/results/2027-01-02-do-mot-lan.md`.
- Buổi đo so sánh với nhóm người làm thủ công (F24 T034, tuần 27/12–02/01).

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
| F30 | Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều | 2 | Đã có SMS hai chiều và hàng gửi theo hạn mức trên bản giả lập; chưa nối Zalo hay nhà mạng thật |
| F31 | Voicebot nhận cuộc gọi tràn | 3 | Chưa làm, mới có đặc tả |
| F32 | Điểm danh an toàn do người có thẩm quyền kích hoạt | 1 | Kéo lên từ GĐ2+ |
| F42 | Trợ lý đồng hành phía người dân | 2 | Chưa làm, mới có đặc tả. Hỏi đáp theo mẫu đã duyệt, không tư vấn y tế |

### M2 Lõi trí tuệ

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F01 | Lõi miền: hợp đồng dữ liệu, máy trạng thái 16 trạng thái, bất biến | 0 | Sửa lỗi P1 kẹt sau `ESCALATED` |
| F03 | Supervisor: đồ thị tất định có điểm lưu và điểm chờ người | 0–1 | Bản tham khảo của Hiếu Ngô (PR #7) |
| F06 | Chuẩn hóa tiếng Việt | 0–1 | |
| F07 | Trích xuất có kiểu, cổng mô hình tương thích OpenAI | 0–1 | |
| F08 | Vị trí: địa danh cũ sang mới, Plus Code, đa giác xã | 0–1 | Chặn tọa độ ngoài địa bàn |
| F09 | Gộp trùng | 0–1 | Chỉ tự gộp khi đủ căn cứ là cùng một hộ; khác số điện thoại mà chỉ chung thôn thì gắn cờ để người quyết |
| F10 | Sổ bằng chứng, điểm tin cậy, đếm nguồn theo người quan sát gốc | 0–1 | |
| F11 | Xếp ưu tiên có lý do, sàn P1, từ chối | 0–1 | Sửa lỗi tự hạ P1 |
| F14 | Đề xuất điều động và cổng phê duyệt | 0–1 | Sửa lỗi hai P2 chiếm chỗ một P1 |
| F19 | Ba chế độ vận hành | 0–1 | |
| F22 | Lớp nguy cơ theo xã | 0–1 | GĐ0 lớp tĩnh |
| F23 | Tìm đường tránh vùng ngập | 1 | |
| F34 | Máy trạm tại xã: chạy độc lập, đồng bộ, xung đột đưa cho người | 2 | Đã kiểm chạy rút mạng 72 giờ (tăng tốc) trên một máy; đồng bộ hai chiều giữa các máy chưa làm |
| F37 | Vòng học có quản trị | 2 | Đã có xuất nhãn sửa của cán bộ; phần huấn luyện và duyệt bản mới chưa làm |

### M3 Bàn điều hành

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F12 | Bàn trực xã | 0–1 | Ô độ phủ, thẻ chuyển giao ở GĐ1 |
| F13 | Duyệt, sửa, ghi đè, gộp, tách | 0–1 | |
| F33 | Trung tâm điều hành tỉnh | 2 | Đã có API tổng quan chỉ đọc theo từng xã và luật nhận quá tải; trang `/tinh` trên web dùng số mô phỏng, chưa nối API |
| F38 | Người không lên tiếng: sổ trạng thái hộ, hàng rà soát, bản đồ im lặng hai tầng | 1 | Gộp F39 (thẻ nhà mẫu) và đề xuất ở issue #6 |
| F39 | (Đã gộp vào F38) | — | Giữ ID để truy vết |
| F40 | Sa bàn 3D nước dâng | 1 | Nhãn "mô phỏng ước tính". Đã có các màn 3D trên web (`/toan-canh`, `/toan-canh/ca-nuoc`); chưa đối chiếu với `tasks.md` của F40 |

### M4 Hiện trường

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F15 | Thẻ nhiệm vụ, bốn nút, dấu "đã kiểm tra" từng nhà | 0–1 | Bản tham khảo của Hiếu Ngô (PR #8) |
| F29 | Ứng dụng hiện trường chạy khi không có mạng | 2 | Ứng dụng cài trên máy chưa làm, mới có đặc tả; phần thu hồi lệnh có lý do đã có ở máy chủ |

### M5 Dữ liệu và mô phỏng

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F04 | Trình phát lại S1–S4 | 0–1 | |
| F24 | Đánh giá: kịch bản giữ riêng, so với người, đo độ phủ | 0–1 | |
| F35 | Diễn tập có chấm điểm | 2 | Đã có phần chấm và báo cáo sau diễn tập; phần dựng buổi và huấn luyện viên chưa làm |

### M6 Liên thông

| ID | Tính năng | GĐ | Ghi chú |
|---|---|---|---|
| F17 | Báo cáo tình hình và CAP, in mã băm gốc | 0 | Bản tham khảo của Hiếu Ngô (PR #9) |
| F36 | Liên thông 112/113, EDXL, CAP ký số | 4 | Đã có bàn 113 mô phỏng nhận thẻ sau khi chỉ huy duyệt; chưa nối tổng đài thật, chưa ký số CAP |
| F43 | Bản địa hóa cho ASEAN | 5 | Chưa làm, mới có đặc tả (gồm gói tiếng Indonesia) |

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
| 1, phần còn lại | F05, F16 (Tiến viết); plan và tasks của F03, F15, F17, F19, F26 sau khi duyệt spec | Xong: cả bảy gói có đủ `spec.md`, `plan.md`, `tasks.md` |
| 2 | Spec GĐ1 mới: F32, F38, F40, F41 | Xong: cả bốn gói có trong `specs/` |
| 3 | Spec GĐ2+: F29–F31, F33–F37, F42, F43 | Đặc tả đã có trong `specs/`. Đến 25/12/2026: F30, F33, F34, F35, F36, F37 có một phần nhỏ chạy trên bản giả lập; F29, F31, F42, F43 chưa có việc nào xong |
| Mỗi lượt | `plan.md`, `tasks.md`, `/speckit-analyze` chéo các spec | Theo lượt |

## 4. "Xong 100%" nghĩa là gì

1. Mọi task trong mọi `tasks.md` đã đánh dấu xong.
2. Mọi kịch bản `AC-Fxx-NN` có kiểm thử, và kiểm thử qua.
3. Phát lại S1–S4 đạt các chỉ số an toàn: Recall P1, ca thật bị hạ oan bằng 0, vi phạm chính sách bằng 0.
4. Mọi kết nối ra bên ngoài có bản giả lập ghi nhãn "mô phỏng" và kiểm thử hợp đồng.
5. Chạy được khi không có mạng trên laptop; có bản công khai trên máy chủ.
6. Có đủ gói minh bạch và tuân thủ (F28).

## 5. Trạng thái ngày 25/12/2026

Đếm bằng máy ở commit b697d646 từ `specs/*/tasks.md` (ô đã đánh dấu trên tổng số ô) và bảng trạng thái tiêu chí nghiệm thu
trong `specs/*/spec.md`. Đọc bảng này cần nhớ hai điều:

- Ô còn mở không có nghĩa là tính năng chưa chạy. Nhiều ô mở là việc cần người: chạy trên laptop demo, bấm thử trình duyệt,
  duyệt hồ sơ.
- Bảng trạng thái của F13 và F41 còn dòng chưa đối chiếu lại với mã, nên có thể thấp hơn thực tế.

| Nhóm | Việc xong | Đạt | Một phần | Chưa |
|---|---|---|---|---|
| GĐ0–GĐ1 (32 gói) | 1186/1559 | 465 | 163 | 95 |
| GĐ2 trở đi (10 gói) | 38/1144 | 6 | 36 | 279 |

| ID | Việc xong | Đạt | Một phần | Chưa |
|---|---|---|---|---|
| F01 | 53/70 | 28 | 1 | 9 |
| F02 | 46/56 | 16 | 3 | 0 |
| F03 | 26/31 | 12 | 2 | 1 |
| F04 | 45/54 | 21 | 4 | 0 |
| F05 | 45/46 | 21 | 0 | 0 |
| F06 | 36/38 | 14 | 3 | 1 |
| F07 | 45/51 | 14 | 8 | 0 |
| F08 | 43/49 | 27 | 6 | 1 |
| F09 | 44/56 | 18 | 6 | 2 |
| F10 | 41/51 | 13 | 8 | 0 |
| F11 | 30/38 | 12 | 3 | 0 |
| F12 | 49/64 | 11 | 12 | 0 |
| F13 | 50/56 | 9 | 11 | 9 |
| F14 | 37/46 | 11 | 9 | 0 |
| F15 | 29/36 | 17 | 2 | 0 |
| F16 | 53/58 | 21 | 3 | 0 |
| F17 | 30/35 | 14 | 2 | 1 |
| F18 | 55/62 | 17 | 3 | 2 |
| F19 | 22/32 | 14 | 2 | 2 |
| F20 | 34/52 | 13 | 8 | 0 |
| F21 | 32/43 | 11 | 7 | 0 |
| F22 | 18/29 | 14 | 3 | 7 |
| F23 | 31/44 | 8 | 7 | 0 |
| F24 | 40/48 | 10 | 13 | 0 |
| F25 | 25/29 | 15 | 2 | 0 |
| F26 | 22/29 | 15 | 2 | 1 |
| F27 | 32/39 | 10 | 7 | 3 |
| F28 | 43/49 | 16 | 4 | 0 |
| F29 | 0/68 | 0 | 4 | 22 |
| F30 | 15/78 | 3 | 5 | 20 |
| F31 | 0/82 | 0 | 0 | 29 |
| F32 | 48/52 | 21 | 3 | 0 |
| F33 | 2/108 | 0 | 3 | 28 |
| F34 | 2/122 | 0 | 2 | 30 |
| F35 | 12/128 | 3 | 3 | 28 |
| F36 | 5/151 | 0 | 11 | 28 |
| F37 | 2/136 | 0 | 3 | 35 |
| F38 | 49/55 | 22 | 7 | 0 |
| F40 | 0/75 | 0 | 0 | 35 |
| F41 | 33/86 | 0 | 12 | 21 |
| F42 | 0/133 | 0 | 0 | 35 |
| F43 | 0/138 | 0 | 5 | 24 |

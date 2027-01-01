# MỞ ĐẦU

## 1. Giới thiệu

Theo số liệu nêu tại một diễn đàn tháng 8/2025, thiên tai ở Việt Nam gây thiệt hại trung bình nhiều năm khoảng 240 người chết và mất tích, 30.000 tỷ đồng mỗi năm [1]. Năm 2025 cao hơn nhiều: 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [2]. Năm 2026, tính đến ngày 29/11, có 75 người chết và mất tích, thiệt hại khoảng 4.468 tỷ đồng [3]. Thiệt hại dao động mạnh giữa các năm, nhưng mỗi đợt lũ lớn lặp lại một điểm nghẽn: lời cầu cứu đến nhiều hơn khả năng đọc, xác minh và giao việc của bộ máy tại chỗ.

Trong đợt lũ ở phía đông tỉnh Đắk Lắk tháng 11/2025, hàng trăm người để lại lời cầu cứu kèm số điện thoại dưới trang mạng xã hội của Công an tỉnh, và công an tỉnh phải đăng số di động của từng cán bộ theo địa bàn [4]. Cũng đợt này, gần 1,2 triệu khách hàng mất điện, 552 trạm thu phát sóng di động (BTS) bị gián đoạn, 75 trên 301 xã, phường mất mạng truyền số liệu chuyên dùng [5]. Vì vậy, công cụ cho bàn trực xã phải chạy được cả khi mất mạng.

Trong bão Harvey (Mỹ, 2017), gần 40% bài đăng xin cứu trên Twitter thiếu thông tin cần thiết như địa chỉ hay nhu cầu đặc biệt [6]. Ở Việt Nam, tháng 10/2025 một bản đồ cứu hộ tình nguyện có gần 3.000 người dùng trong chưa đầy 24 giờ; chính nhóm làm nêu rằng dữ liệu cộng đồng có thể sai, trùng, lỗi thời và chưa được nối với tổng đài 112 hay ban chỉ huy địa phương [7]. Cái thiếu không phải kênh nhận tin mà là lớp xử lý giữa lời cầu cứu và mệnh lệnh: gộp tin trùng, kiểm chứng, xếp ưu tiên có lý do và giao việc cho người chịu trách nhiệm.

Từ ngày 01/07/2025 cả nước còn 3.321 đơn vị hành chính cấp xã, giảm gần 67% [8]; từ ngày 23/08/2025, Chủ tịch Ủy ban nhân dân (UBND) xã là Trưởng Ban Chỉ huy Phòng thủ dân sự (PTDS) cấp xã [9]. Xã nay rộng hơn, trong khi người dân vẫn viết tên xã, huyện cũ [4]. Luật Trí tuệ nhân tạo số 134/2025/QH15 xác định trí tuệ nhân tạo (AI) không thay thẩm quyền quyết định của con người trong cơ quan nhà nước [10]. Tổng đài 112 đã được xác lập là số tiếp nhận thông tin sự cố, thiên tai trên toàn quốc [11], còn tổng đài 113 hợp nhất đang được xây dựng [12].

Từ các lý do trên, nhóm chọn đề tài "{{TEN_DE_TAI}}" và xây dựng {{TEN_SAN_PHAM}}, một trợ lý hỗ trợ ra quyết định cho bàn trực của Ban Chỉ huy PTDS cấp xã. Mỗi tin cầu cứu được tách số điện thoại, trích xuất, đổi địa danh cũ sang mới, gộp trùng, xếp mức ưu tiên kèm lý do, rồi chờ người duyệt trước khi điều động; mọi bước được ghi nhật ký. AI và bộ giải đề xuất, con người quyết định. Sản phẩm bổ sung cho tổng đài 112 và 113, không thay thế các tổng đài này. Kết quả chính của bản Chung kết gồm:

- Bàn trực xã chạy trọn chuỗi từ tin cầu cứu tới lệnh điều động có người chỉ huy duyệt, trên một máy tính xách tay ở chế độ ngoại tuyến. Trong lượt chạy ngày 02/01/2027, trình duyệt gửi 852 yêu cầu, không yêu cầu nào ra ngoài máy.
- Trên kịch bản tổng hợp S1 gồm 77 tin (số trong mẫu): không bỏ sót tin mức ưu tiên 1 (P1) nào (22/22). So với bản Vòng Loại, độ chính xác (precision) P1 theo tin tăng từ 0,55 lên 0,667 và độ đúng mức tăng từ 0,519 lên 0,675.
- Trên 240 tin viết mới theo lời kể thường ngày, chấm đúng một lần, tỷ lệ ca cấp cứu bị bỏ sót giảm từ 36,7% xuống 8,3%.
- Mọi hành động có hệ quả đi qua 15 luật chính sách dạng mã. Nhật ký chuỗi băm có công cụ kiểm độc lập, và báo cáo nhanh in kèm băm của mục cuối để phát hiện việc cắt đuôi.
- 9.372 ca kiểm thử máy chủ và 988 ca kiểm thử web đều đạt; lượt chạy mô phỏng 72 giờ ngoại tuyến nhận 879 tin, không mất tin nào.
- Giới hạn chính: dữ liệu là tổng hợp, nhãn chưa có người rà độc lập, tập giữ riêng đã đóng băng nhưng chưa chấm, và chưa có cán bộ xã nào dùng thử.

## 2. Mục tiêu đề tài

Mục tiêu tổng quát là xây dựng và kiểm chứng một bàn trực xã chạy được khi không có mạng, rút ngắn thời gian từ lúc tin cầu cứu đến tới lúc có người chịu trách nhiệm, mà quyền quyết định vẫn thuộc về con người. Sáu mục tiêu cụ thể đều có thước đo.

1. **M1, tiếp nhận.** Nhận tin qua cổng web, qua cán bộ trực nhập hộ và qua trình phát lại; tách số điện thoại ngay khi nhận; trả mã theo dõi. Thước đo: mọi tin hợp lệ có mã theo dõi; văn bản chuyển cho các bước xử lý không còn số điện thoại.
2. **M2, xử lý thông minh.** Trích xuất trường thông tin có kiểu, đổi địa danh cũ sang mới, gộp trùng có lý do, xếp mức ưu tiên có giải thích. Thước đo: trên kịch bản phát lại tổng hợp S1, không bỏ sót tin P1 nào, và precision gộp trùng theo cặp từ 0,95 trở lên [Mục tiêu].
3. **M3, điều động có người duyệt.** Bộ giải đề xuất phương án điều động, người chỉ huy duyệt từng lệnh; chỉ con người được hạ mức P1. Thước đo: kiểm thử tự động cho thấy không thể giao nhiệm vụ khi người chỉ huy chưa duyệt.
4. **M4, giải trình.** Mọi hành động có hệ quả đi qua cổng luật chính sách dạng mã (policy-as-code); mỗi lần chuyển trạng thái sự vụ ghi đúng một mục vào nhật ký quyết định chuỗi băm. Thước đo: không vi phạm luật chính sách nào; chuỗi nhật ký hợp lệ sau mỗi lượt phát lại [Mục tiêu].
5. **M5, hoạt động ngoại tuyến.** Toàn bộ lượt trình diễn chạy ở chế độ OFFLINE (ngoại tuyến hoàn toàn) trên một máy. Thước đo: không có kết nối nào ra ngoài máy trong lượt trình diễn [Mục tiêu].
6. **M6, trung thực về số đo.** Công bố số đo kèm điều kiện đo và giới hạn; đo trên dữ liệu chưa dùng để chỉnh quy tắc. Thước đo: mọi số đo đều ghi rõ đo trên dữ liệu nào; có bốn kịch bản S1–S4 với khoảng 300 tin, và tập ca giữ riêng ít nhất 50 ca do người gán nhãn độc lập [Mục tiêu].

Mục 4.4.8 (Bảng 4.7) đối chiếu kết quả với từng mục tiêu.

## 3. Đối tượng và phạm vi đề tài

### Đối tượng nghiên cứu

Đối tượng nghiên cứu là quy trình tiếp nhận và xử lý tin cầu cứu ở cấp xã trong mùa mưa lũ, với tin văn bản tiếng Việt có dấu hoặc không dấu, có viết tắt, nhắc địa danh trước hoặc sau sắp xếp năm 2025. Người sử dụng trực tiếp là cán bộ trực xã, người chỉ huy (Trưởng ban, Phó Trưởng ban Chỉ huy PTDS cấp xã) và đội trưởng đội cứu hộ; người hưởng lợi là người dân và người thân gửi tin báo hộ.

### Phạm vi

- **Đã chạy trong bản Chung kết:** một bàn trực xã trên một máy tính xách tay ở chế độ OFFLINE, lưu dữ liệu xuống đĩa; kênh vào là cổng web, cán bộ trực nhập hộ và trình phát lại; trích xuất bằng bộ quy tắc cùng một bộ soát thống kê nhỏ; điều động, màn của đội, báo cáo nhanh, điểm danh an toàn. Kịch bản chính S1 gồm 77 tin ở 11 xã, phường, thị trấn cũ phía đông tỉnh Đắk Lắk, dựng theo đợt lũ 19–21/11/2025.
- **Đã có mã, mới chạy với máy chủ giả lập hoặc tự kiểm:** kênh Zalo, Telegram, tin nhắn ngắn (SMS); bàn 113; đăng nhập và phân quyền theo xã (trình diễn không bật); giọng nói, hình ảnh và mô hình ngôn ngữ lớn (LLM) chạy cục bộ; cơ sở dữ liệu PostgreSQL cho thí điểm.
- **Chưa làm:** nối thật với nhà mạng, Zalo hay tổng đài 112, 113; đồng bộ nhiều xã lên tỉnh; ứng dụng hiện trường ngoại tuyến cho đội.
- **Không làm (chủ ý):** không thay thế tổng đài 112, 113; không giao nhiệm vụ khi chưa có người duyệt; không tự thu thập tin từ mạng xã hội; không dùng dữ liệu cá nhân thật.

Mười một đơn vị cũ trong S1 nay thuộc nhiều xã, phường mới; bản trình diễn đặt chúng trên một bàn trực, tương ứng với một xã mới rộng hoặc khi cấp tỉnh tiếp quản (mục 3.9.2). Các đội của tỉnh và lực lượng vũ trang trong danh sách đội là dữ liệu minh họa; khi thí điểm, mỗi bàn trực xã chỉ thấy sự vụ của xã mình và sự vụ chưa rõ xã (tính năng F26).

## 4. Cấu trúc báo cáo

Chương 1 khảo sát người dùng, hiện trạng, giải pháp và nghiên cứu liên quan. Chương 2 phân tích yêu cầu, quy trình và thuật toán. Chương 3 trình bày thiết kế. Chương 4 mô tả phần đã cài đặt, kiểm thử và số đo. Kết luận nêu hạn chế, lộ trình và mô hình triển khai. Trong báo cáo, "bản Vòng Loại" là bản trình diễn ngày 12/12/2026 và "bản Chung kết" là mã ngày 02/01/2027. Bảng MĐ.1 chỉ ra mục ứng với năm tiêu chí của thể lệ.

Bảng MĐ.1: Ánh xạ năm tiêu chí đánh giá sang các mục của báo cáo

| Tiêu chí | Nội dung | Mục chính trong báo cáo | Mục bổ trợ |
|---|---|---|---|
| 1 | Phân tích bài toán và tính cấp thiết | Mở đầu 1; 1.1 (Bảng 1.1); 1.2 | Mở đầu 2, 3; 2.1 |
| 2 | Tính thông minh và đổi mới sáng tạo | 1.5 (Bảng 1.3); 2.8 (Bảng 2.6) | 3.5; 3.6; 4.4.2–4.4.4 |
| 3 | Chất lượng kỹ thuật và mức độ hoàn thiện sản phẩm | Chương 3; 4.3; 4.4 | Chương 2; Bảng 4.7 |
| 4 | Tính khả thi, giá trị ứng dụng và định hướng phát triển | 3.9; Kết luận 3 và 4 | 1.1; 4.4.5 |
| 5 | Báo cáo, thuyết trình, demo và vấn đáp | Toàn bộ báo cáo; 4.5 | 4.4 (điều kiện đo); 4.6 |

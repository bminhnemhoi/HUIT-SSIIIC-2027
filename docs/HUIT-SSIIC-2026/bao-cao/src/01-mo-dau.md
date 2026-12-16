# MỞ ĐẦU

## 1. Giới thiệu

Theo số liệu nêu tại một diễn đàn tháng 8/2025, thiên tai ở Việt Nam gây thiệt hại trung bình nhiều năm khoảng 240 người chết và mất tích, 30.000 tỷ đồng mỗi năm [1]. Năm 2025 cao hơn nhiều: 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [2]. Năm 2026, tính đến ngày 29/11, có 75 người chết và mất tích, thiệt hại khoảng 4.468 tỷ đồng [3]. Thiệt hại dao động mạnh giữa các năm, nhưng mỗi đợt lũ lớn lặp lại một điểm nghẽn: lời cầu cứu đến nhiều hơn khả năng đọc, xác minh và giao việc của bộ máy tại chỗ.

Trong đợt lũ ở phía đông tỉnh Đắk Lắk tháng 11/2025, hàng trăm người để lại lời cầu cứu kèm số điện thoại dưới trang mạng xã hội của Công an tỉnh, và công an tỉnh phải đăng số di động của từng cán bộ theo địa bàn [4]. Cũng đợt này, gần 1,2 triệu khách hàng mất điện, 552 trạm thu phát sóng di động (BTS) bị gián đoạn, 75 trên 301 xã, phường mất mạng truyền số liệu chuyên dùng [5]. Vì vậy, công cụ cho bàn trực xã phải chạy được cả khi mất mạng.

Trong bão Harvey (Mỹ, 2017), gần 40% bài đăng xin cứu trên Twitter thiếu thông tin cần thiết như địa chỉ hay nhu cầu đặc biệt [6]. Ở Việt Nam, tháng 10/2025 một bản đồ cứu hộ tình nguyện có gần 3.000 người dùng trong chưa đầy 24 giờ; chính nhóm làm nêu rằng dữ liệu cộng đồng có thể sai, trùng, lỗi thời và chưa được nối với tổng đài 112 hay ban chỉ huy địa phương [7]. Cái thiếu không phải kênh nhận tin mà là lớp xử lý giữa lời cầu cứu và mệnh lệnh: gộp tin trùng, kiểm chứng, xếp ưu tiên có lý do và giao việc cho người chịu trách nhiệm.

Từ ngày 01/07/2025 cả nước còn 3.321 đơn vị hành chính cấp xã, giảm gần 67% [8]; từ ngày 23/08/2025, Chủ tịch Ủy ban nhân dân (UBND) xã là Trưởng Ban Chỉ huy Phòng thủ dân sự (PTDS) cấp xã [9]. Xã nay rộng hơn, trong khi người dân vẫn viết tên xã, huyện cũ [4]. Luật Trí tuệ nhân tạo số 134/2025/QH15 xác định trí tuệ nhân tạo (AI) không thay thẩm quyền quyết định của con người trong cơ quan nhà nước [10]. Tổng đài 112 đã được xác lập là số tiếp nhận thông tin sự cố, thiên tai trên toàn quốc [11], còn tổng đài 113 hợp nhất đang được xây dựng [12].

Từ các lý do trên, nhóm chọn đề tài "{{TEN_DE_TAI}}" và xây dựng {{TEN_SAN_PHAM}}, một trợ lý hỗ trợ ra quyết định cho bàn trực của Ban Chỉ huy PTDS cấp xã. Mỗi tin cầu cứu được tách số điện thoại, trích xuất, đổi địa danh cũ sang mới, gộp trùng, xếp mức ưu tiên kèm lý do, rồi chờ người duyệt trước khi điều động; mọi bước được ghi nhật ký. AI và bộ giải đề xuất, con người quyết định. Sản phẩm bổ sung cho tổng đài 112 và 113, không thay thế các tổng đài này. Kết quả chính ở Vòng Loại gồm:

- Bàn trực xã chạy trọn chuỗi từ tin cầu cứu tới lệnh điều động có người chỉ huy duyệt, ở chế độ ngoại tuyến trên một máy tính xách tay (0 kết nối ra ngoài qua 698 yêu cầu HTTP).
- Trên kịch bản tổng hợp S1 gồm 77 tin (số trong mẫu): không bỏ sót tin mức ưu tiên 1 (P1) nào (22/22), độ chính xác (precision) gộp trùng 0,958, độ đúng xã mới 0,955.
- Mọi hành động có hệ quả đi qua bảy luật chính sách dạng mã; mỗi chuyển trạng thái ghi một mục nhật ký chuỗi băm (568 mục sau phát lại S1, chuỗi hợp lệ).
- 721 ca kiểm thử máy chủ và 142 ca kiểm thử web đều đạt; đợt thử đối kháng 139 tin tìm ra 14 vấn đề, đã sửa 12.
- Giới hạn chính: số đo là số trong mẫu trên dữ liệu tổng hợp, chưa có người dùng thật; tập giữ riêng và diễn tập cùng cán bộ là việc của giai đoạn 1 (GĐ1).

## 2. Mục tiêu đề tài

Mục tiêu tổng quát là xây dựng và kiểm chứng một bàn trực xã chạy được khi không có mạng, rút ngắn thời gian từ lúc tin cầu cứu đến tới lúc có người chịu trách nhiệm, mà quyền quyết định vẫn thuộc về con người. Sáu mục tiêu cụ thể đều có thước đo.

1. **M1, tiếp nhận.** Nhận tin qua cổng web và trình phát lại; tách số điện thoại ngay khi nhận; trả mã theo dõi. Thước đo: mọi tin hợp lệ có mã theo dõi; văn bản chuyển cho các bước xử lý không còn số điện thoại.
2. **M2, xử lý thông minh.** Trích xuất trường thông tin có kiểu, đổi địa danh cũ sang mới, gộp trùng có lý do, xếp mức ưu tiên có giải thích. Thước đo: trên kịch bản phát lại tổng hợp S1, không bỏ sót tin P1 nào, và precision gộp trùng theo cặp từ 0,95 trở lên [Mục tiêu].
3. **M3, điều động có người duyệt.** Bộ giải đề xuất phương án điều động, người chỉ huy duyệt từng lệnh; chỉ con người được hạ mức P1. Thước đo: kiểm thử tự động cho thấy không thể giao nhiệm vụ khi người chỉ huy chưa duyệt.
4. **M4, giải trình.** Mọi hành động có hệ quả đi qua cổng luật chính sách dạng mã (policy-as-code); mỗi lần chuyển trạng thái sự vụ ghi đúng một mục vào nhật ký quyết định chuỗi băm. Thước đo: không vi phạm luật chính sách nào; chuỗi nhật ký hợp lệ sau mỗi lượt phát lại [Mục tiêu].
5. **M5, hoạt động ngoại tuyến.** Toàn bộ lượt trình diễn chạy ở chế độ OFFLINE (ngoại tuyến hoàn toàn) trên một máy. Thước đo: không có kết nối nào ra ngoài máy trong lượt trình diễn [Mục tiêu].
6. **M6, trung thực về số đo.** Công bố số đo kèm điều kiện đo và giới hạn; lập kế hoạch đo trên dữ liệu chưa dùng để chỉnh quy tắc. Thước đo: mọi số đo đều ghi rõ đo trên dữ liệu nào; có thêm kịch bản S2 khoảng 75 tin, tổng S1–S4 khoảng 300 tin, và tập ca giữ riêng ít nhất 50 ca do người gán nhãn độc lập [Mục tiêu].

Mục 4.4.6 (Bảng 4.5) đối chiếu kết quả với từng mục tiêu.

## 3. Đối tượng và phạm vi đề tài

### Đối tượng nghiên cứu

Đối tượng nghiên cứu là quy trình tiếp nhận và xử lý tin cầu cứu ở cấp xã trong mùa mưa lũ, với tin văn bản tiếng Việt có dấu hoặc không dấu, có viết tắt, nhắc địa danh trước hoặc sau sắp xếp năm 2025. Người sử dụng trực tiếp là cán bộ trực xã, người chỉ huy (Trưởng ban, Phó Trưởng ban Chỉ huy PTDS cấp xã) và đội trưởng đội cứu hộ; người hưởng lợi là người dân và người thân gửi tin báo hộ.

### Phạm vi

- **Đã làm ở Vòng Loại (giai đoạn 0, GĐ0):** một bàn trực xã chạy trên một máy tính xách tay ở chế độ OFFLINE; kênh vào là cổng web và trình phát lại; kịch bản tổng hợp S1 gồm 77 tin ở 11 xã, phường, thị trấn cũ phía đông tỉnh Đắk Lắk, dựng theo đợt lũ 19–21/11/2025; trích xuất bằng bộ quy tắc, còn mô hình ngôn ngữ lớn (LLM) chạy cục bộ là tùy chọn.
- **Đã thiết kế, chưa cài đặt:** kênh Zalo, tin nhắn ngắn (SMS), bản ghi tổng đài và giọng nói; cơ sở dữ liệu PostgreSQL; đăng nhập và phân quyền theo xã; định tuyến theo đường thật và tránh vùng ngập.
- **Không làm (chủ ý):** không thay thế tổng đài 112, 113; không giao nhiệm vụ khi chưa có người duyệt; không tự thu thập tin từ mạng xã hội; không dùng dữ liệu cá nhân thật.

Mười một đơn vị cũ trong S1 nay thuộc nhiều xã, phường mới; bản trình diễn đặt chúng trên một bàn trực, tương ứng với một xã mới rộng hoặc khi cấp tỉnh tiếp quản (mục 3.9.2). Các đội của tỉnh và lực lượng vũ trang trong danh sách đội là dữ liệu minh họa; khi thí điểm, mỗi bàn trực xã chỉ thấy sự vụ của xã mình (tính năng F26).

## 4. Cấu trúc báo cáo

Chương 1 khảo sát người dùng, hiện trạng, giải pháp và nghiên cứu liên quan. Chương 2 phân tích yêu cầu, quy trình và thuật toán. Chương 3 trình bày thiết kế. Chương 4 mô tả phần đã cài đặt, kiểm thử và số đo. Kết luận nêu hạn chế, lộ trình và mô hình triển khai. Bảng MĐ.1 chỉ ra mục ứng với từng tiêu chí con của phiếu chấm Vòng Loại.

Bảng MĐ.1: Ánh xạ tiêu chí chấm Vòng Loại sang các mục của báo cáo

| Tiêu chí | Nội dung được chấm | Mục chính trong báo cáo | Mục bổ trợ |
|---|---|---|---|
| 1.1 | Bài toán, nhu cầu người sử dụng, tính cấp thiết | Mở đầu 1; 1.1 (Bảng 1.1); 1.2.2; 1.2.3 | 2.1 |
| 1.2 | Hiện trạng, mục tiêu, phạm vi | 1.2; Mở đầu 2 và 3 | 1.5; 4.4.6 |
| 2.1 | Tính thông minh của giải pháp | 2.8 (Bảng 2.6, 2.8); 3.2; 4.4.2; 4.4.3 | 4.3 |
| 2.2 | Tính mới, khác biệt, sáng tạo | 1.3; 1.5 (Bảng 1.3) | 3.5; 3.6 |
| 3.1 | Phân tích, thiết kế, kiến trúc, công nghệ | Chương 2; 3.1–3.4 | 3.7; 3.9 |
| 3.2 | Hoàn thiện chức năng, giao diện, ổn định, bảo mật | 4.3; 4.4; 3.5; 3.6; 3.8 | 2.4; Bảng 4.5 |
| 4.1 | Khả năng triển khai thực tế, giá trị ứng dụng | 3.9; Kết luận 4 (mô hình triển khai, chi phí) | 1.1; 4.4.2 |
| 4.2 | Khả năng hoàn thiện, mở rộng, định hướng phát triển | Kết luận 3 và 4 (lộ trình, thí điểm) | 3.9; 4.2 |
| 5.1 | Chất lượng báo cáo, thuyết trình, demo | Toàn bộ báo cáo; 4.5 | Các danh mục |
| 5.2 | Vấn đáp, làm chủ sản phẩm | 4.4 (điều kiện đo); 4.6; Kết luận 3 | Bảng 3.1 (lý do chọn công nghệ) |

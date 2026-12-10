# KẾT LUẬN

## 1. Kết quả đạt được

Nhóm đã xây dựng và chạy được {{TEN_SAN_PHAM}}, một bàn trực cho Ban Chỉ huy Phòng thủ dân sự cấp xã, ở chế độ OFFLINE trên một máy tính xách tay. Bản cài đặt đi trọn chuỗi từ tin cầu cứu tới lệnh điều động đã được người chỉ huy duyệt, mỗi quyết định để lại một mục nhật ký kiểm chứng được. Phần đã chạy gồm sáu màn hình, ba đồ thị điều phối, bảy luật chính sách dạng mã, máy trạng thái 16 trạng thái với bảy bất biến; 721 ca kiểm thử máy chủ và 142 ca kiểm thử web đều đạt.

Năm điểm khác biệt nêu ở mục 1.5 đều đã có mã chạy và kiểm thử: sàn P1 tất định với từ chối tự quyết; gộp trùng giải thích được; giải địa danh cũ – mới; cổng luật chính sách cùng nhật ký chuỗi băm SHA-256; chế độ OFFLINE được kiểm chứng bằng kiểm toán kết nối có đối chứng dương. Đợt thử đối kháng nội bộ với 139 tin tìm ra 14 vấn đề; nhóm đã sửa 12, gồm cả 9 vấn đề về an toàn.

## 2. Đánh giá kết quả

Theo Bảng 4.5, ba mục tiêu M1, M3 và M5 đạt theo đúng phép đo đã đặt; M4 đạt theo kiểm thử từng luật, nhưng bộ phát lại chưa đếm vi phạm theo từng luật; M2 đạt trên S1 (trong mẫu) nhưng chưa được kiểm trên tin chưa thấy; M6 mới đạt một phần vì kịch bản S2 và tập giữ riêng là việc của GĐ1.

Hai chỉ số thấp có nguyên nhân rõ. Độ đúng mức 0,519 thấp vì trong 37 tin lệch mức có 18 tin bị xếp thừa lên P1 do sàn P1, 11 tin chuyển người duyệt bị tính là sai, và 8 tin lệch giữa P2 với P3. Recall gộp trùng 0,59 thấp vì thiết kế chấp nhận hai thẻ cho một hộ hơn là gộp nhầm hai hộ. Cả hai là đánh đổi có chủ ý theo hướng an toàn nhưng làm tăng việc của người trực; hiệu chuẩn trên tập giữ riêng ở GĐ1 sẽ cho biết giảm được bao nhiêu mà không bỏ sót P1.

## 3. Hạn chế

Hạn chế lớn nhất nằm ở đánh giá: mọi số đo là số trong mẫu trên một kịch bản tổng hợp 77 tin, nhãn chưa có người rà độc lập, bộ quy tắc được chỉnh trên chính S1, và một số mẫu số nhỏ. Nhóm chưa đo trích xuất bằng LLM, chưa đo tải, chưa có đường chuẩn người làm tay và chưa phỏng vấn cán bộ xã; quy trình hiện nay ở Chương 1 dựng lại từ văn bản và báo chí.

Về chức năng, danh tính ở GĐ0 chỉ là tiêu đề demo và lệnh diễn tập còn chạy khi không có danh tính; chưa có đăng nhập và phạm vi theo xã. Dữ liệu sự vụ nằm trong bộ nhớ, khởi động lại máy chủ thì mất. ETA ước tính bằng đường chim bay × 1,4, chưa theo đường thật và chưa tránh vùng ngập. Màn hiện trường là mô phỏng, tin phản hồi người dân mới nằm trong hộp thư đi, người chỉ huy chưa sửa được từng lệnh. Nhật ký chưa phát hiện việc cắt phần đuôi cho tới khi băm của mục mới nhất được neo ra ngoài; chế độ OFFLINE mới được chứng minh bằng kiểm toán kết nối, chưa bằng phép thử rút dây mạng thật.

## 4. Hướng phát triển

Hướng phát triển gồm ba bước có cổng kiểm riêng: hoàn thiện và đo trước Chung kết, thí điểm có kiểm soát, rồi mở rộng khi đã có bằng chứng.

### Lộ trình đến Chung kết

Bảng KL.1 chia bốn tuần của GĐ1 (13/12/2026–07/01/2027, trước Chung kết dự kiến ngày 08/01/2027) thành việc bắt buộc và việc có thể cắt. Kế hoạch dựa trên bộ đặc tả theo Spec Kit [54] (mục 4.2). Việc trọng tâm là kịch bản S2 và tập ca giữ riêng do người khác vai với người sinh gán nhãn, đóng băng trước mọi lần chỉnh quy tắc [Mục tiêu].

Bảng KL.1: Lộ trình đến Chung kết [Mục tiêu]

| Tuần | Việc bắt buộc | Việc nên làm, có thể cắt | Cổng cuối tuần |
|---|---|---|---|
| 13–19/12/2026 | Gộp các nhánh mã; duyệt đặc tả F03, F15, F17, F19, F26; phân quyền cơ bản (F26); lệnh leo thang lên cấp trên (F01); sinh S2 (F04) | Chọn nguồn ranh giới xã (F08); dựng thử định tuyến cục bộ (F23) | CI xanh sau khi gộp; S2 sinh xong |
| 20–26/12/2026 | Gán nhãn S2 lần hai và đóng băng; hiệu chuẩn xếp mức chỉ trên phần hiệu chuẩn của S2 (F11) | Điểm nguy cơ theo xã (F22); kỹ năng, sức chứa đội (F14); đánh giá độc lập trước khi xem gợi ý (F13); chuyển chế độ tự động (F19) | S2 đóng băng, có hệ số đồng thuận kappa |
| 27/12/2026–02/01/2027 | Đường chuẩn người làm tay trên tập giữ riêng (F24) | Thẻ mô hình, nháp DPIA (F28); vết xử lý và chi phí (F25); có thể cắt: tránh vùng ngập (F23), giọng nói (F20), ảnh (F21) | Số đo trên tập giữ riêng chạy được đầu–cuối |
| 03–07/01/2027 | Chạy tập đóng băng một lần; diễn tập ba lượt rút dây mạng; đóng băng mã ngày 05/01 | Gói ngoại tuyến cho máy dự phòng (F27) | Bài trình bày chỉ dùng số đo từ tập đóng băng |

Việc GĐ1 đã có danh sách việc được ước lượng khoảng 960 giờ, chưa tính bảy tính năng chưa có danh sách việc, trong khi sức của năm thành viên khoảng 520–780 giờ [Mục tiêu]. Vì vậy nhóm đã xếp sẵn thứ tự cắt: đầu vào hình ảnh (F21), tuyến tránh ngập (F23), giọng nói (F20), rồi thu hẹp F28, F04 (giữ S2) và F25. Dời hẳn ba tính năng đầu (khoảng 280 giờ) đưa phần đã ước lượng về khoảng 680 giờ [Mục tiêu], nằm trong khoảng sức người nhưng chưa kể bảy tính năng nói trên; nếu sức người ở mức thấp thì cắt tiếp theo thứ tự trên. Kịch bản S2 và lượt đo trên tập đóng băng không nằm trong danh sách cắt.

### Thí điểm có kiểm soát

Sau cuộc thi, hệ thống chỉ vào vận hành thật qua các bước có điều kiện chuyển đăng ký trước [Mục tiêu]. Quý I–II/2027 không phải mùa lũ, nên GĐ2 bắt đầu bằng diễn tập trên bàn cùng cán bộ và đội trưởng thật, và phát lại tin lưu trữ của các đợt lũ trước ở chế độ bóng: hệ thống chạy song song, chỉ đề xuất, không ai làm theo. Từ khoảng tháng 5/2027, chế độ bóng chạy trực tiếp tại một phường hay ngập của TP. Hồ Chí Minh trong mùa mưa; nhóm đo thời gian đến người chịu trách nhiệm và tỷ lệ xếp thiếu P1. GĐ3 dùng có người duyệt tại một xã phía đông Đắk Lắk trong mùa lũ miền Trung (tháng 9–12/2027), chỉ khi chế độ bóng không có vi phạm chính sách, tỷ lệ xếp thiếu P1 không quá 5%, đã có DPIA và kiểm thử xâm nhập không còn lỗ hổng nghiêm trọng; không đạt thì tiếp tục chế độ bóng. Sau đó mới tính tới nhiều tỉnh và liên thông với tổng đài 113.

### Mô hình triển khai, người dùng và chi phí

Người dùng trực tiếp là Ban Chỉ huy PTDS cấp xã; theo [8], cả nước có 3.321 xã sau sắp xếp. Bảng KL.2 tóm tắt mô hình triển khai và chi phí theo đề án sản phẩm của nhóm. Đơn giá mô hình lấy từ bảng giá công khai [55, 56] với tỷ giá giả định 26.000 đồng/USD. Giá một tin SMS [57] cao hơn chi phí AI ước tính mỗi yêu cầu, nên khoản biến động lớn nhất là tỷ lệ tin gửi bằng SMS thay vì tài khoản chính thức Zalo (Zalo OA) [58]. Người chi trả trong bảng là giả định, chưa được cơ quan nào xác nhận; nhóm chưa có khách hàng. Giả thuyết cần kiểm là đơn vị sử dụng trả cho vận hành, đào tạo và tuân thủ, không chỉ cho phần mềm.

Bảng KL.2: Mô hình triển khai và chi phí ước tính [Mục tiêu]

| Hạng mục | Thiết kế hoặc ước tính | Người chi trả (giả định) | Nguồn |
|---|---|---|---|
| Hình thức triển khai | Dịch vụ phần mềm cho cơ quan nhà nước trên hạ tầng trong nước, phân vùng theo tỉnh; tỉnh có yêu cầu thì cài tại trung tâm dữ liệu của tỉnh | Ngân sách tỉnh hoặc nhiệm vụ khoa học và công nghệ | Đề án sản phẩm; Hình 3.6 |
| Thiết bị nút biên mỗi xã | Máy mini hoặc máy tính xách tay, bộ lưu điện, router 4G, thiết bị vệ tinh tùy chọn; chưa ước tính giá, sẽ báo giá ở GĐ2 | Ngân sách xã hoặc tỉnh | Mục 3.9.2 |
| Chi phí AI mỗi yêu cầu | Khoảng 160 đồng với cấu hình lai, khoảng 15% yêu cầu chuyển lên mô hình lớn; chế độ chỉ bộ quy tắc không tốn phí gọi mô hình | Gộp trong chi phí vận hành của tỉnh | [55, 56] |
| Tin SMS dự phòng | 650–900 đồng một tin | Như trên | [57] |
| Zalo OA | Gói trả phí khoảng 6 triệu đồng một năm; tin trả lời trong 48 giờ không tính phí từng tin | Như trên | [58] |
| Một năm thí điểm một tỉnh | 80–140 triệu đồng cho hạ tầng và AI, cấu hình lai: 11 tháng nhàn rỗi (5–10 triệu đồng mỗi tháng) cộng 1 tháng cao điểm 25.000 yêu cầu (23–28 triệu đồng); chưa gồm nhân sự, kiểm thử xâm nhập, thiết bị nút biên | Ngân sách tỉnh hoặc nhiệm vụ khoa học và công nghệ | Đề án sản phẩm |
| Đối chiếu ngân sách | TP. Hồ Chí Minh dự kiến chi gần 664 tỷ đồng cho phòng, chống thiên tai năm 2026, phần lớn cho cứu trợ và phục hồi | — | [59] |

### Pháp lý và đạo đức

Trước thí điểm, nhóm sẽ lập DPIA theo Luật Bảo vệ dữ liệu cá nhân và Nghị định 356/2025/NĐ-CP [37, 38], ký thỏa thuận xử lý dữ liệu với cơ quan sử dụng, và đặt dữ liệu thật trong nước (mục 3.8.2). Theo Luật Trí tuệ nhân tạo [39], nhóm sẽ tự phân loại rủi ro và lập kế hoạch tuân thủ như với hệ thống rủi ro cao. Mọi lần người ghi đè đề xuất của hệ thống được ghi lại để rà thiên lệch (F28). Đề xuất của hệ thống không được dùng để ra lệnh khi chưa có người có thẩm quyền duyệt.

# KẾT LUẬN

## 1. Kết quả đạt được

Nhóm đã xây dựng và chạy được {{TEN_SAN_PHAM}}, một bàn trực cho Ban Chỉ huy Phòng thủ dân sự cấp xã, ở chế độ OFFLINE trên một máy tính xách tay. Hệ thống đi trọn chuỗi từ tin cầu cứu tới lệnh điều động đã được người chỉ huy duyệt và đội trưởng bấm nhận; mỗi quyết định để lại một mục nhật ký kiểm chứng được. Dữ liệu nằm trên đĩa, tắt ngang máy rồi mở lại vẫn làm tiếp được. Có 15 luật chính sách dạng mã chạy ở máy chủ, và chỉ con người giao được nhiệm vụ hoặc hạ được mức P1.

So với bản Vòng Loại, ba thay đổi có ý nghĩa nhất là:

- Hệ thống nhận ra nhiều ca cấp cứu viết bằng lời thường ngày hơn: trên 240 tin viết mới, số ca bị bỏ sót giảm từ 44 xuống 10 trên 120.
- Lỗi gộp nhầm hai hộ kể cùng một cảnh gần như hết: từ 42 xuống 3 trên 52 cặp ở tập phát triển, và từ 14 xuống 0 trên 16 cặp ở tập mới.
- Trên kịch bản S1, tin xếp thừa lên P1 giảm từ 18 xuống 10 mà vẫn không bỏ sót tin P1 nào.

Các số này đo trên dữ liệu tổng hợp do AI hỗ trợ viết; điều kiện đo và khoảng tin cậy nằm ở mục 4.4.

## 2. Đánh giá kết quả

Theo Bảng 4.8, M3 và M4 đạt theo phép đo đã đặt. M1 đạt với cổng web, nhập hộ và phát lại; các kênh nhắn tin mới chạy với máy chủ giả lập. M5 đạt theo kiểm tra kết nối nhưng chưa có biên bản rút dây mạng thật. M2 mới đạt trong mẫu: trên tập giữ riêng, hệ thống xếp P1 ngay 19/22 và 11/19 sự vụ P1, dưới mục tiêu 95% (mục 4.4.8). M6 đạt một phần: tập giữ riêng đã chấm đúng một lần và công bố, nhưng nhãn chưa có người thứ hai rà.

Hai chỉ số còn thấp có nguyên nhân rõ. Độ đúng mức là 0,675 vì 10 tin bị xếp thừa lên P1, 14 tin được chuyển cho người duyệt và bị tính là sai, và 1 tin P3 được xếp P2. Recall gộp trùng là 0,59 vì thiết kế chấp nhận hai thẻ cho một hộ hơn là nhập hai hộ làm một. Cả hai là đánh đổi có chủ ý theo hướng an toàn, và cái giá là người trực phải đọc nhiều hơn.

## 3. Hạn chế

Hạn chế lớn nhất là quy tắc chưa đọc tốt tin lạ: kết quả trên tập giữ riêng không đạt ngưỡng an toàn. Hạn chế thứ hai nằm ở đánh giá. Mọi số đo đều trên dữ liệu tổng hợp; tin và nhãn do AI sinh, chưa có người làm cứu hộ rà. Người thật trong cơn hoảng loạn viết khác mô hình, nên tỷ lệ bỏ sót trên tin thật nhiều khả năng cao hơn 8,3%. Nhóm chưa có đường chuẩn người làm tay để so sánh, chưa phỏng vấn cán bộ xã và chưa có ai ngoài nhóm dùng thử; quy trình hiện nay ở Chương 1 dựng lại từ văn bản và báo chí.

Về chức năng, hệ thống chưa nối thật với Zalo, nhà mạng hay tổng đài 112, 113; tin trả lời người dân mới nằm trong hộp thư đi. Vị trí thường chỉ biết tới xã, nên ảnh vệ tinh chưa giúp tăng độ tin cậy cho sự vụ nào của S1. Thời gian đi của xe lấy từ bảng đường tính sẵn và chưa tránh vùng ngập; của ca nô là ước tính theo đường chim bay. Màn của đội cần kết nối tới bàn trực. Đồng bộ nhiều xã lên tỉnh chưa có. Trọng số và ngưỡng xếp mức do nhóm đặt, chưa hiệu chỉnh cùng cán bộ.

Về vận hành, hệ thống chưa được thử tải với nhiều bàn trực cùng lúc, và xử lý chậm dần khi kho lớn lên. Việc cắt phần đuôi nhật ký chỉ bị phát hiện khi có người giữ báo cáo nhanh đã in băm của dòng cuối. Chưa có bên ngoài nào kiểm thử xâm nhập.

## 4. Hướng phát triển

Hướng phát triển gồm ba bước có cổng kiểm riêng: khép các việc còn mở trước Chung kết, thí điểm có kiểm soát, rồi mở rộng khi đã có bằng chứng.

### Việc đã làm và còn lại trước Chung kết

Ở báo cáo Vòng Loại, nhóm đã nêu kế hoạch cho bốn tuần trước Chung kết, dự kiến ngày 08/01/2027. Bảng KL.1 đối chiếu kế hoạch đó với tình trạng ngày 02/01/2027, kể cả các việc chưa xong.

Bảng KL.1: Đối chiếu kế hoạch với tình trạng ngày 02/01/2027

| Việc đã hứa | Tình trạng | Còn lại |
|---|---|---|
| Phân quyền (F26), ba chế độ vận hành (F19), lệnh leo thang lên cấp trên (F01) | Xong; đăng nhập theo tài khoản không bật khi trình diễn | — |
| Kịch bản S2, S4 và tập ca giữ riêng | Đã chấm một lần ngày 02/01/2027, không đạt ngưỡng an toàn | Người thứ hai rà nhãn; sửa quy tắc sau Chung kết và đo trên tập mới |
| Đường chuẩn người làm tay (F24) | Chưa đo | Cần người ngoài nhóm tham gia |
| Kỹ năng và sức chứa của đội (F14) | Xong | — |
| Điểm nguy cơ theo xã (F22), tuyến tránh ngập (F23) | Đã có mã, không bật khi trình diễn | Đo tác động trước khi bật |
| Giọng nói (F20), hình ảnh (F21) | Có đường xử lý trên máy | Đo với dữ liệu thật đã có đồng ý |
| Thẻ mô hình, DPIA, tự phân loại AI (F28) | Có bản nháp | Người phụ trách và chuyên gia pháp lý duyệt |
| Gói cài ngoại tuyến cho máy dự phòng (F27) | Dựng được, mở được trong môi trường giả lập đã ngắt mạng | Thử trên máy thứ hai thật |
| Ba lượt diễn tập rút dây mạng, đóng băng mã | Chưa làm | Đóng băng ngày 05/01, diễn tập trước ngày thi [Mục tiêu] |

Việc quan trọng nhất còn lại là có người rà nhãn tập giữ riêng, rồi sửa khâu đọc tin sau Chung kết và đo lại trên một tập mới mà người sửa chưa thấy.

### Thí điểm có kiểm soát

Sau cuộc thi, hệ thống chỉ vào vận hành thật qua các bước có điều kiện chuyển đăng ký trước [Mục tiêu]. Quý I–II/2027 không phải mùa lũ, nên bước đầu là diễn tập trên bàn cùng cán bộ và đội trưởng thật, và phát lại tin lưu trữ của các đợt lũ trước ở chế độ bóng: hệ thống chạy song song, chỉ đề xuất, không ai làm theo. Từ khoảng tháng 5/2027, chế độ bóng chạy trực tiếp tại một phường hay ngập của TP. Hồ Chí Minh trong mùa mưa; nhóm đo thời gian đến người chịu trách nhiệm và tỷ lệ xếp thiếu P1. Bước tiếp theo là dùng thật, có người duyệt, tại một xã phía đông Đắk Lắk trong mùa lũ miền Trung (tháng 9–12/2027), chỉ khi chế độ bóng không có vi phạm chính sách, tỷ lệ xếp thiếu P1 không quá 5%, DPIA đã được duyệt và kiểm thử xâm nhập không còn lỗ hổng nghiêm trọng; không đạt thì tiếp tục chế độ bóng. Sau đó mới tính tới nhiều tỉnh và liên thông với tổng đài 113.

### Mô hình triển khai, người dùng và chi phí

Người dùng trực tiếp là Ban Chỉ huy PTDS cấp xã; theo [8], cả nước có 3.321 xã sau sắp xếp. Bảng KL.2 tóm tắt mô hình triển khai và chi phí theo đề án sản phẩm của nhóm. Đơn giá mô hình lấy từ bảng giá công khai [55, 56] với tỷ giá giả định 26.000 đồng/USD. Giá một tin SMS [57] cao hơn chi phí AI ước tính mỗi yêu cầu, nên khoản biến động lớn nhất là tỷ lệ tin gửi bằng SMS thay vì tài khoản chính thức Zalo (Zalo OA) [58]. Người chi trả trong bảng là giả định, chưa được cơ quan nào xác nhận; nhóm chưa có khách hàng. Giả thuyết cần kiểm là đơn vị sử dụng trả cho vận hành, đào tạo và tuân thủ, không chỉ cho phần mềm.

Bảng KL.2: Mô hình triển khai và chi phí ước tính [Mục tiêu]

| Hạng mục | Thiết kế hoặc ước tính | Người chi trả (giả định) | Nguồn |
|---|---|---|---|
| Hình thức triển khai | Dịch vụ phần mềm cho cơ quan nhà nước trên hạ tầng trong nước, phân vùng theo tỉnh; tỉnh có yêu cầu thì cài tại trung tâm dữ liệu của tỉnh | Ngân sách tỉnh hoặc nhiệm vụ khoa học và công nghệ | Đề án sản phẩm; Hình 3.6 |
| Thiết bị nút biên mỗi xã | Máy mini hoặc máy tính xách tay, bộ lưu điện, router 4G, thiết bị vệ tinh tùy chọn; chưa ước tính giá, sẽ báo giá khi thí điểm | Ngân sách xã hoặc tỉnh | Mục 3.9.2 |
| Chi phí AI mỗi yêu cầu | Khoảng 160 đồng với cấu hình lai, khoảng 15% yêu cầu chuyển lên mô hình lớn; chế độ chỉ bộ quy tắc không tốn phí gọi mô hình | Gộp trong chi phí vận hành của tỉnh | [55, 56] |
| Tin SMS dự phòng | 650–900 đồng một tin | Như trên | [57] |
| Zalo OA | Gói trả phí khoảng 6 triệu đồng một năm; tin trả lời trong 48 giờ không tính phí từng tin | Như trên | [58] |
| Một năm thí điểm một tỉnh | 80–140 triệu đồng cho hạ tầng và AI, cấu hình lai: 11 tháng nhàn rỗi (5–10 triệu đồng mỗi tháng) cộng 1 tháng cao điểm 25.000 yêu cầu (23–28 triệu đồng); chưa gồm nhân sự, kiểm thử xâm nhập, thiết bị nút biên | Ngân sách tỉnh hoặc nhiệm vụ khoa học và công nghệ | Đề án sản phẩm |
| Đối chiếu ngân sách | TP. Hồ Chí Minh dự kiến chi gần 664 tỷ đồng cho phòng, chống thiên tai năm 2026, phần lớn cho cứu trợ và phục hồi | — | [59] |

### Pháp lý và đạo đức

Nhóm đã có bản nháp DPIA. Trước thí điểm, bản này phải được duyệt theo Luật Bảo vệ dữ liệu cá nhân và Nghị định 356/2025/NĐ-CP [37, 38], ký thỏa thuận xử lý dữ liệu với cơ quan sử dụng, và đặt dữ liệu thật trong nước (mục 3.8.2). Theo Luật Trí tuệ nhân tạo [39], nhóm đã soạn bản nháp tự phân loại rủi ro và chuẩn bị tuân thủ như với hệ thống rủi ro cao; kết luận này chưa có chuyên gia pháp lý xem. Mọi lần người ghi đè đề xuất của hệ thống được ghi lại để rà thiên lệch (F28). Đề xuất của hệ thống không được dùng để ra lệnh khi chưa có người có thẩm quyền duyệt.

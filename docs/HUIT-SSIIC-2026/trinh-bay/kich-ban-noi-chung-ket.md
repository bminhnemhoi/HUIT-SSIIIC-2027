Bản nháp do trợ lý AI soạn từ báo cáo Chung kết (`bao-cao/src/`), runbook (`../11-runbook-chung-ket.md`) và bộ hỏi–đáp (`../10-hoi-dap-van-dap.md`); đội rà soát và tập trước 08/01/2027.

# Kịch bản nói Chung kết HUIT SSIIC 2026 · Đội DT38

- Slide: `SlideChungKet_DT38.pptx`, dựng bằng `python build_slides_chung_ket.py` trong thư mục này. Lời của từng slide dưới đây được chép vào ghi chú (notes) của slide tương ứng: sửa lời ở tệp này rồi chạy lại.
- Thời lượng cho phép: 7–10 phút trình bày kèm demo, sau đó 3–5 phút hỏi đáp. Kịch bản này dài **9:20** [Mục tiêu], gồm **4:00 demo**. Chưa ai bấm giờ thật.
- Người nói dưới đây là **đề xuất**, giữ như Vòng Loại: {{SV1}} nói slide 1, 2, 9, 10 và điều phối hỏi đáp; {{SV4}} nói slide 3 tới 8. Người thao tác chỉ bấm theo runbook mục 5.
- Số đo viết dạng `KHOA` trong ngoặc nhọn kép lấy từ bảng `DO` ở đầu `build_slides_chung_ket.py`.
- Slide phụ lục 1–4 chỉ mở khi được hỏi. Trên PowerPoint: gõ số trang rồi Enter (11, 12, 13, 14).

## Bảng thời gian

| Slide | Nội dung | Người nói | Thời lượng | Mốc kết thúc |
|---|---|---|---|---|
| 1 | Mở đầu | {{SV1}} | 0:20 | 0:20 |
| 2 | Bài toán | {{SV1}} | 0:50 | 1:10 |
| 3 | Giải pháp | {{SV4}} | 0:45 | 1:55 |
| 4 | Kiến trúc và công nghệ | {{SV4}} | 0:40 | 2:35 |
| 5 | Demo trực tiếp | {{SV4}} nói, Người thao tác bấm | 4:00 | 6:35 |
| 6 | Chức năng làm thêm | {{SV4}} | 0:25 | 7:00 |
| 7 | Kết quả chính | {{SV4}} | 0:45 | 7:45 |
| 8 | Các phép đo khác | {{SV4}} | 0:30 | 8:15 |
| 9 | Định hướng | {{SV1}} | 0:45 | 9:00 |
| 10 | Kết | {{SV1}} | 0:20 | 9:20 |

**Khi trễ giờ.** Xong demo mà đồng hồ đã quá 7:00 thì bỏ slide 6, và ở slide 8 chỉ nói câu về tập giữ riêng. Slide 7 không bỏ. Demo hỏng quá 30 giây thì chuyển video dự phòng (runbook mục 7).

## Slide 1 · Mở đầu (0:00–0:20)

**Người nói:** {{SV1}} · **Thời lượng:** 0:20

> Kính thưa thầy cô, nhóm DT38 xin trình bày Kairos.

> Kairos là bàn trực cho Ban Chỉ huy Phòng thủ dân sự cấp xã trong mùa lũ. Máy đọc tin kêu cứu, xếp mức, đề xuất đội. Người chỉ huy duyệt từng lệnh.

## Slide 2 · Bài toán (0:20–1:10)

**Người nói:** {{SV1}} · **Thời lượng:** 0:50

> Đây là năm tin trong hai mươi hai giờ. Chúng kể về cùng một nhà: hai mẹ con trên mái nhà ở Hòa Thịnh.

> Tin thứ tư báo hai mẹ con đã được cứu. Gần năm giờ sau, một người khác vẫn chia sẻ lại lời kêu cứu. Nếu bàn trực đọc từng tin, họ sẽ gửi ca nô tới một ngôi nhà trống, trong khi nhà khác đang chờ.

> Trong đợt lũ tháng 11 năm 2025, nhiều xã còn mất cả điện lẫn mạng. Vậy nên bài toán không phải là thêm một kênh nhận tin. Cái thiếu là lớp xử lý giữa lời kêu cứu và mệnh lệnh.

Năm tin này là dữ liệu tổng hợp, viết theo các lời kêu cứu đăng báo. Nếu được hỏi máy xử lý năm tin ra sao: gộp bốn tin thành một sự vụ, ghi tin thứ năm là chia sẻ lại nên không tính là nguồn độc lập; tin báo đã cứu tách thành phiếu riêng chờ người gọi xác nhận. Máy chưa nối phiếu đó về sự vụ kia, người trực phải gộp tay.

## Slide 3 · Giải pháp (1:10–1:55)

**Người nói:** {{SV4}} · **Thời lượng:** 0:45

> Thầy cô xem một tin đi qua hệ thống. Tin gõ không dấu, dùng tên xã cũ.

> Máy hiểu ra bốn người, có trẻ sơ sinh, đang mắc kẹt ở xã Hòa Mỹ. Luật tính mạng đặt mức P1 và ghi rõ lý do. Bộ giải chọn đội theo phương tiện, sức chở và giờ tới.

> Ô màu chàm là phần của con người. Chưa có người chỉ huy duyệt thì chưa đội nào có lệnh. Không chắc thì máy hỏi người, không đoán. Và chỉ con người hạ được P1.

## Slide 4 · Kiến trúc và công nghệ (1:55–2:35)

**Người nói:** {{SV4}} · **Thời lượng:** 0:40

> Toàn bộ chạy trên một laptop, kể cả bản đồ. Máy chủ viết bằng Python, FastAPI và LangGraph. Giao diện dùng Next.js và MapLibre.

> Hai điểm dừng chờ người nằm ngay trong đồ thị điều phối. Mười lăm luật chính sách chặn ở máy chủ, nên giao diện có sai thì cũng không ai vượt quyền được.

> Mô hình ngôn ngữ là tùy chọn. Hôm nay nhóm không bật.

## Slide 5 · Demo trực tiếp (2:35–6:35)

**Người nói:** {{SV4}} nói, Người thao tác bấm · **Thời lượng:** 4:00

> Xin mời thầy cô xem trực tiếp. Lát nữa nhóm xin một thầy cô đọc giúp một tin cầu cứu, không dấu hay tên xã cũ đều được. Xin đừng dùng tên hay số điện thoại thật.

Bảy bước, lời nói và cách lui của từng bước ở runbook mục 5. Câu chốt của bốn điều trên slide:

- Bước 3: "Không dấu, tên xã cũ, vẫn ra đúng xã mới. Mức nào cũng có lý do."
- Bước 4: "Bốn người báo cùng một nhà, bàn trực thấy một sự vụ. Không chắc cùng nhà thì máy chỉ gắn cờ."
- Bước 5: "Máy chỉ đề xuất. Thiếu đội thì nói thẳng là thiếu."
- Bước 7: "Mọi quyết định của máy và người nằm trong một chuỗi. Sửa một dòng là phát hiện được."

Chỉ nói "máy này đã rút mạng" khi đã rút dây và tắt Wi-Fi thật (runbook mục 3). Chưa rút thì nói "chế độ Offline, không yêu cầu nào ra khỏi máy".

## Slide 6 · Phần làm thêm sau Vòng Loại (6:35–7:00)

**Người nói:** {{SV4}} · **Thời lượng:** 0:25

> Sau Vòng Loại, nhóm làm tiếp phần sau khi giao lệnh. Đội im lặng thì bàn trực được nhắc, và chỉ huy thu hồi được lệnh. Việc an ninh chuyển sang bàn 113, hiện là bản mô phỏng. Hết buổi diễn tập, máy tự liệt kê chỗ mình sai.

## Slide 7 · Kết quả chính (7:00–7:45)

**Người nói:** {{SV4}} · **Thời lượng:** 0:45

> Con số nhóm quan tâm nhất là số ca cấp cứu bị bỏ sót. Trên một trăm hai mươi tin cấp cứu viết theo lời kể thường ngày, tỷ lệ này giảm từ ba mươi bảy phần trăm xuống tám phần trăm.

> Mười ca vẫn lọt. Cái giá phải trả là người trực đọc nhiều hơn.

> Các tin này do AI viết và nhãn chưa có người rà. Trên tin thật, nhóm nghĩ tỷ lệ bỏ sót sẽ cao hơn con số này.

## Slide 8 · Các phép đo khác (7:45–8:15)

**Người nói:** {{SV4}} · **Thời lượng:** 0:30

> Lỗi gộp nhầm hai nhà, trên tập mới, từ mười bốn trên mười sáu cặp còn không cặp nào. Chạy bảy mươi hai giờ mô phỏng không mạng, không mất tin nào.

> Tập giữ riêng thì không đạt. Chấm đúng một lần, máy xếp P1 ngay {{GIU_RIENG}}; mục tiêu là chín mươi lăm phần trăm. Hai sự vụ vẫn bị xếp thấp, nên người trực phải đọc mọi tin. Nhãn do AI gán, chưa có người thứ hai rà.

Giám khảo hỏi thêm về tập giữ riêng: trả lời theo câu 49 của bộ hỏi đáp, nói cả cột chỉ quy tắc và việc đã chạm điều kiện dừng an toàn. Không nói số này mà bỏ câu về nhãn.

## Slide 9 · Định hướng (8:15–9:00)

**Người nói:** {{SV1}} · **Thời lượng:** 0:45

> Nhóm chưa có tin thật và chưa có cán bộ xã nào dùng thử. Vì vậy đường đi tiếp có ba bước.

> Trước mùa lũ, diễn tập trên bàn cùng cán bộ thật. Sang mùa mưa, chạy bóng tại một phường ở Thành phố Hồ Chí Minh: máy đề xuất, không ai làm theo, chỉ để đo. Đạt ngưỡng mới dùng thật tại một xã ở Đắk Lắk.

> Nhóm ước tính một tỉnh tốn tám mươi tới một trăm bốn mươi triệu đồng một năm cho hạ tầng và AI, chưa gồm nhân sự.

## Slide 10 · Kết (9:00–9:20)

**Người nói:** {{SV1}} · **Thời lượng:** 0:20

> Ai cần cứu trước, đội nào đang đi, vì sao quyết như vậy. Kairos giúp bàn trực xã trả lời ba câu đó, kể cả khi mất mạng.

> Nhóm xin cảm ơn thầy cô và xin nghe câu hỏi.

## Slide 11 · Phụ lục 1: kết quả đầy đủ trên S1

Mở khi được hỏi "độ chính xác bao nhiêu". Câu mở: "Đây là số trong mẫu: nhóm sửa quy tắc khi nhìn chính tập này, nên nó cho thấy hệ thống chạy trọn chuỗi, không phải độ chính xác ngoài thực địa."

Đúng mức chỉ 0,675 vì 10 tin bị xếp thừa lên P1, 14 tin chuyển người duyệt (chỉ số tính là sai) và 1 tin P3 xếp thành P2.

## Slide 12 · Phụ lục 2: cách tính mức ưu tiên

Mở khi được hỏi "AI ở chỗ nào" hoặc "vì sao tin này là P1". Câu mở: "Luật tính mạng đi trước, điểm đi sau. Phần học máy là bộ soát thống kê, nó chỉ được chuyển tin cho người đọc, không được đặt mức."

## Slide 13 · Phụ lục 3: ai được làm gì

Mở khi được hỏi về an toàn, phân quyền, dữ liệu cá nhân. Phần mã luật nằm ở `backend/src/cuunan/policy/`. Demo chạy chế độ đổi vai để đi nhanh; đăng nhập theo tài khoản đã có nhưng không bật hôm nay.

## Slide 14 · Phụ lục 4: giới hạn đã biết

Mở khi được hỏi "còn yếu chỗ nào". Nói hai dòng đầu, rồi hỏi thầy cô muốn nghe thêm dòng nào.

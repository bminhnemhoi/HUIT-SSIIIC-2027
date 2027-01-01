# CHƯƠNG 1: KHẢO SÁT HIỆN TRẠNG VÀ GIẢI PHÁP LIÊN QUAN

## 1.1 Mục tiêu hệ thống

Mục này nêu mục tiêu của hệ thống theo góc nhìn người dùng. Nhóm chưa phỏng vấn người dùng thật; Bảng 1.1 tổng hợp nhu cầu và khó khăn của từng nhóm người dùng từ pháp luật và báo chí, kèm nguồn. Bộ câu hỏi phỏng vấn đã soạn nhưng đến ngày 02/01/2027 chưa phỏng vấn được ai; đây là việc đầu tiên của thí điểm.

Bảng 1.1: Người dùng, nhu cầu và khó khăn hiện tại

| Người dùng | Cần hệ thống làm gì | Khó khăn hiện tại | Dẫn chứng |
|---|---|---|---|
| Cán bộ trực xã | Đưa ra danh sách sự vụ đã gộp trùng, đã xếp mức kèm lý do; cho biết sự vụ nào đã có người nhận | Đọc từng bình luận, từng tin rồi chép tay; tin trùng, tin thiếu vị trí, tin dùng tên xã cũ | [1, 4, 13] |
| Người chỉ huy (Trưởng ban, Phó Trưởng ban Chỉ huy PTDS cấp xã) | Trình phương án điều động kèm căn cứ của từng lệnh để duyệt nhanh; lập báo cáo nhanh cho cấp trên | Điều lực lượng bằng điện thoại, không có nơi chung ghi ai đã nhận việc gì; báo cáo nhanh khó bảo đảm chính xác, kịp thời | [1, 4, 9] |
| Đội trưởng đội cứu hộ | Nhận nhiệm vụ có vị trí, số người, mối nguy và lý do | Vị trí mơ hồ; đến nơi thì hộ đã an toàn | [13] |
| Người dân, người thân ở xa | Biết tin đã được nhận và đang ở trạng thái nào | Gọi không được thì gửi lại qua nhiều kênh; không biết đã có ai nhận | [4, 14] |

Từ Bảng 1.1, hệ thống phải đạt bốn điều: hàng đợi sự vụ đã gộp và xếp mức có lý do; phương án điều động có căn cứ để người chỉ huy duyệt; mã theo dõi cho người gửi tin; chạy được khi mất mạng mà không thêm việc nhập liệu cho bàn trực.

Chỉ số định hướng là thời gian đến người chịu trách nhiệm, định nghĩa trên nhật ký quyết định: từ thời điểm của tin sớm nhất trong một sự vụ đến mục nhật ký đầu tiên do một người có vai trò ghi trên sự vụ đó (duyệt, ghi kết quả gọi lại, đổi mức hoặc giao đội). Chỉ số này đo đúng thất bại hay gặp nhất, khi người gửi không biết đã có ai nhận tin, và nằm trong tầm kiểm soát của phần mềm. Báo cáo sau diễn tập tính được chỉ số này từ nhật ký, nhưng giá trị khi phát lại không có ý nghĩa vận hành, vì 77 tin của 35 giờ được gửi trong khoảng một phút. Mục tiêu khi thí điểm là trung vị không quá 10 phút và phân vị 90 không quá 30 phút với sự vụ P1 [Mục tiêu]. Hai chỉ số bảo vệ là tỷ lệ xếp thiếu P1 không quá 5% [Mục tiêu] và số vi phạm luật chính sách bằng 0 [Mục tiêu].

## 1.2 Hiện trạng

Nhóm chưa khảo sát thực địa; phần này dựng lại từ văn bản pháp luật và báo chí, có ghi nguồn cho từng nhận định.

### 1.2.1 Hiện trạng tổ chức

Cơ sở pháp lý của công tác phòng thủ dân sự là Luật Phòng thủ dân sự số 18/2023/QH15, có hiệu lực từ 01/07/2024 [15]. Theo [16], Thủ tướng giao thành lập Ban Chỉ huy PTDS các cấp theo Quyết định 1899/QĐ-TTg, thay các ban chỉ huy phòng, chống thiên tai và tìm kiếm cứu nạn trước đây. Nghị định 200/2025/NĐ-CP, có hiệu lực từ 23/08/2025, quy định Chủ tịch UBND xã làm Trưởng Ban Chỉ huy PTDS cấp xã; các Phó Trưởng ban gồm một Phó Chủ tịch, chỉ huy trưởng quân sự xã và trưởng công an xã; ban chỉ huy lực lượng tại chỗ, truyền cảnh báo và phân phát hàng cứu trợ [9]. Như vậy, cấp xã có một người chịu trách nhiệm rõ ràng.

Theo [8], sau sắp xếp cả nước còn 3.321 đơn vị hành chính cấp xã, giảm gần 67% so với trước ngày 01/07/2025, nên mỗi xã rộng hơn trước. Một diễn đàn tháng 8/2025 ghi nhận nhiều khó khăn ở cơ sở: cán bộ xã nhiều nơi không chuyên trách và thiếu kinh nghiệm; chưa có quy chế phối hợp khi sự cố trải trên nhiều xã; báo cáo nhanh thiệt hại khó bảo đảm chính xác và kịp thời [1].

Ở kênh chính thức, tổng đài 112 do Bộ Quốc phòng vận hành tiếp nhận miễn phí thông tin sự cố, thiên tai trên toàn quốc; tin tới 112 được báo lên chỉ huy quân sự cấp tỉnh rồi chuyển tới cơ quan chủ trì và Ban Chỉ huy PTDS cùng cấp [11]. Đề án hợp nhất các đầu số 114, 115 vào tổng đài 113 do Bộ Công an chủ trì, dự kiến khai trương trong quý III/2027; tổng đài 112 không thuộc đề án này [12]. Lời cầu cứu trên mạng xã hội, trong nhóm chat hay gọi thẳng cho cán bộ không đi vào hàng đợi chung nào, trong khi cấp xã là nơi điều được lực lượng tại chỗ nhanh nhất.

### 1.2.2 Quy trình tiếp nhận và xử lý tin cầu cứu hiện nay

Hình 1.1 mô tả quy trình năm bước ở cấp xã trong một đợt lũ lớn. Quy trình được dựng lại từ các bài báo về những đợt lũ năm 2020 và năm 2025, không phải từ quan sát trực tiếp tại một bàn trực xã.

![Hình 1.1: Quy trình tiếp nhận và xử lý tin cầu cứu ở cấp xã hiện nay và các điểm nghẽn](../hinh/h1-1-quy-trinh-hien-nay.png)

1. **Gửi tin.** Người dân hoặc người thân ở xa gửi lời cầu cứu qua nhiều kênh cùng lúc: gọi di động của cán bộ, bình luận dưới trang của cơ quan, đăng vào nhóm Zalo, gửi tọa độ lên bản đồ tình nguyện; gọi không được thì gửi lại qua kênh khác [4, 14].
2. **Ghi chép thủ công.** Người tiếp nhận đọc từng tin rồi chép vào sổ, bảng tính hoặc nhóm chat. Ở các trang tình nguyện, người làm quét mạng xã hội và nhập tay từng trường hợp [13]; nhóm suy ra bàn trực xã làm tương tự, chưa kiểm chứng tại chỗ.
3. **Gọi lại xác minh.** Người tiếp nhận gọi lại để hỏi vị trí, số người và tình trạng. Trong lũ năm 2020, trang Cứu hộ miền Trung với hơn 2.500 tình nguyện viên gọi xác minh được gần 700 trong hơn 2.000 hộ đã ghi nhận trong 10 ngày [13].
4. **Điều lực lượng.** Cán bộ trực báo người chỉ huy; người chỉ huy điều lực lượng tại chỗ bằng điện thoại [4].
5. **Tổng hợp báo cáo.** Cán bộ xã tổng hợp tình hình gửi cấp trên; báo cáo nhanh thiệt hại ở cơ sở được ghi nhận là khó bảo đảm chính xác và kịp thời [1].

Các điểm nghẽn được đánh dấu đỏ trong Hình 1.1. Ở bước 1, cùng một hộ được báo nhiều lần, bởi người trong hộ và người thân ở xa; bản đồ tình nguyện đã phải thêm chức năng gửi tọa độ hộ người thân [14]. Ở bước 2, nhiều tin thiếu vị trí hoặc dùng tên xã, huyện cũ. Ở bước 3, tin cũ vẫn được chia sẻ sau khi hộ đã an toàn: hơn 60% yêu cầu mà Cứu hộ miền Trung ghi nhận sau đó được xác nhận đã an toàn [13]. Ở bước 4 và 5, không có nơi chung ghi ai đã nhận sự vụ nào và vì sao; người gửi cũng không biết đã có ai nhận tin.

### 1.2.3 Năm kiểu thất bại trong xử lý tin cầu cứu

Nhóm gom các điểm nghẽn thành năm kiểu thất bại, trình bày ở Bảng 1.2. Mỗi kiểu thất bại sinh ra một nhóm yêu cầu; mã yêu cầu ở cột cuối được dùng lại trong Bảng 2.3 và Bảng 2.4 để lần được từ vấn đề tới chức năng.

Bảng 1.2: Năm kiểu thất bại trong xử lý tin cầu cứu và yêu cầu rút ra

| Kiểu thất bại | Biểu hiện | Dẫn chứng | Yêu cầu với hệ thống |
|---|---|---|---|
| 1. Thiếu thông tin | Tin thiếu địa chỉ, số người, nhu cầu đặc biệt; dùng địa danh trước sắp xếp | Gần 40% bài xin cứu thiếu thông tin cần thiết trong bão Harvey [6] | Trích xuất trường có kiểu; giải địa danh cũ – mới; thiếu vị trí thì gắn cờ, hỏi lại (CN03, CN04) |
| 2. Trùng lặp và lỗi thời | Một hộ được nhiều người báo; bài cũ được chia sẻ lại sau khi hộ đã an toàn | Hơn 60% yêu cầu sau đó đã an toàn [13] | Gộp trùng có lý do, giữ tin gốc; gắn cờ tin cũ (CN05, CN06) |
| 3. Chưa kiểm chứng | Tin sai về mưa lũ lan trên mạng xã hội | 52 tài khoản đăng tin sai về mưa lũ miền Trung bị xử lý [17] | Sổ bằng chứng; chỉ gọi lại thành công mới là đã xác minh (CN06) |
| 4. Không có người chịu trách nhiệm | Lời cầu cứu nằm dưới bình luận, không vào hàng đợi; người gửi không biết đã có ai nhận | Hàng trăm lời cầu cứu dưới trang của Công an tỉnh [4] | Hàng đợi sự vụ có trạng thái; người duyệt có vai trò; mã theo dõi; nhật ký (CN01, CN08, CN09, CN13) |
| 5. Hạ tầng sập đúng lúc cần | Mất điện, mất sóng di động, mất mạng chuyên dùng | 552 trạm BTS gián đoạn, 75/301 xã mất mạng chuyên dùng [5] | Chạy đầy đủ ở chế độ OFFLINE trên một máy (PCN06) |

Các kiểu thất bại đan vào nhau: bài đăng cũ được chia sẻ lại vừa là tin trùng vừa chưa được kiểm chứng lại; hai tin về cùng một hộ có thể viết theo tên xã cũ và tên xã mới, làm gộp trùng khó hơn. Gọi lại là cách kiểm chứng đáng tin cậy nhất hiện có (mục 1.4 nêu lý do không dùng máy dò nội dung). Kiểu thứ năm đặt ra yêu cầu xuyên suốt: bản đồ, bảng đơn vị hành chính, bộ quy tắc và nhật ký phải nằm trên máy của xã.

## 1.3 Khảo sát các giải pháp hiện có

### 1.3.1 Giải pháp trong nước

Tổng đài 112 là kênh chính thức tiếp nhận thông tin sự cố, thiên tai trên toàn quốc [11]; tổng đài 113 hợp nhất sẽ gom các đầu số 113, 114 và 115 [12]. Thành phố Hồ Chí Minh dự kiến xây dựng Trung tâm 113 trong giai đoạn 2027–2028, có hỗ trợ AI, định vị người gọi theo thời gian thực và bản đồ số [18]. Theo các nguồn đã đọc, tổng đài nhận cuộc gọi và tin nhắn gửi tới số của mình; nhóm không tìm thấy mô tả nào về việc gom lời cầu cứu trên mạng xã hội hay gộp trùng giữa các kênh.

Ngày 21/11/2025, Zalo ra mắt bản đồ cứu hộ khẩn cấp: yêu cầu cứu hộ hiện thành chấm đỏ, người cứu bấm "Đánh dấu đã hỗ trợ" thì chấm chuyển xanh [19]. Nền tảng tình nguyện thongtincuuho.org được dựng trong một đêm tháng 10/2025: hệ thống quét các nhóm cộng đồng, dùng AI trích địa chỉ, số điện thoại, tình trạng, loại tin trùng, rồi hiện bản đồ sắp theo mức khẩn [7]; đến tháng 11/2025, nền tảng có biểu mẫu gửi tọa độ và chia sẻ dữ liệu với Mặt trận Tổ quốc và lực lượng quân sự các tỉnh [14]. Trước đó, trong lũ năm 2020, trang Cứu hộ miền Trung tổ chức tình nguyện viên nhập tin và gọi điện xác minh [13]. Các giải pháp này được triển khai nhanh và có nhiều người dùng; giới hạn do chính người làm nêu là dữ liệu có thể sai, trùng, lỗi thời và chưa nối với tổng đài 112 hay ban chỉ huy địa phương [7].

Spectee, một dịch vụ AI của Nhật Bản, được giới thiệu tại Việt Nam năm 2026. Theo công bố của nhà cung cấp, dịch vụ khai thác dữ liệu mạng xã hội để cảnh báo thiên tai, và một thử nghiệm ở Gia Lai dự báo được 80% vùng ngập khoảng 30 giờ trước đỉnh lũ [20]. Đây là lớp phát hiện và cảnh báo, không phải lớp tiếp nhận và điều phối yêu cầu cứu nạn ở cấp xã. Các bản đồ và dịch vụ trên có thể là nguồn tin đầu vào cho {{TEN_SAN_PHAM}}, không phải đối tượng cần thay thế.

### 1.3.2 Giải pháp quốc tế

Ở châu Á, PetaBencana.id (Indonesia) chạy trên nền mã mở CogniCity: khi người dùng mạng xã hội nhắc tới ngập, chương trình tự động gửi đường dẫn tới một báo cáo ngắn có cấu trúc gồm vị trí ghim trên bản đồ, độ sâu nước và ảnh [21]. Cơ quan quản lý thiên tai Indonesia dùng bản đồ này làm "ý kiến thứ hai" bên cạnh dữ liệu cảm biến [21]. SOCDA (Nhật Bản) là chatbot thiên tai trên ứng dụng nhắn tin LINE, trò chuyện đồng thời với nhiều người bị ảnh hưởng để thu thông tin thiệt hại và hỗ trợ sơ tán; hệ thống đã được dùng trong trận động đất ngoài khơi Fukushima tháng 2/2021 [22]. Bài học chung là hỏi người dân vài câu có cấu trúc.

Ở Mỹ, theo nhà cung cấp Prepared, tổng đài 911 thành phố Baltimore dùng trợ lý AI để phiên âm, tóm tắt và dịch cuộc gọi; tỷ lệ cuộc gọi được kiểm tra chất lượng tăng từ khoảng 30% lên 100%, còn người nhận cuộc gọi vẫn chọn quy trình và xác nhận địa chỉ [23]. Báo cáo năm 2025 của Cơ quan Quản lý Thông tin và Viễn thông Quốc gia Hoa Kỳ ghi nhận lượng cuộc gọi phải xử lý giảm nhưng chưa có số đo thời gian tiết kiệm [24].

Ushahidi là nền tảng mã nguồn mở để gom và lập bản đồ báo cáo trong khủng hoảng; mã nguồn dùng giấy phép AGPL-3.0 [25], nên nhóm chỉ tham khảo mô hình nghiệp vụ, không dùng mã. Theo [26], giao thức cảnh báo chung (CAP) phiên bản 1.2 tương ứng khuyến nghị X.1303 của Liên minh Viễn thông Quốc tế; {{TEN_SAN_PHAM}} xuất báo cáo theo CAP 1.2 để hệ thống cấp trên đọc được. Các giải pháp quốc tế trên đều để con người quyết định. Tuy vậy, chúng không được thiết kế cho tin tiếng Việt viết không dấu, dùng địa danh cũ, không gắn với cấu trúc chỉ huy cấp xã của Việt Nam, và các nguồn đã đọc không mô tả chế độ hoạt động khi mất mạng.

### 1.3.3 Dự án cuộc thi và nguồn cảm hứng

Ý tưởng ban đầu của nhóm bắt nguồn từ một bài dự thi đạt giải Nhì Gemini 3 Hackathon do Google DeepMind tổ chức từ 17/12/2025 đến 09/02/2026 [27]. Bài dự thi là một bảng điều hành khủng hoảng trình diễn: năm thành phần LLM xử lý một kịch bản cố định gồm 11 sự kiện dựng sẵn ở nước ngoài, trong bối cảnh tổng đài 911 [27].

{{TEN_SAN_PHAM}} khác bài dự thi đó ở người dùng, cách ra quyết định và cách vận hành. Sản phẩm dành cho bàn trực Ban Chỉ huy PTDS cấp xã, nhận tin tiếng Việt do người dùng gõ, kể cả tin không dấu và địa danh cũ. Mức ưu tiên do quy tắc và công thức đặt, LLM không xếp mức. Mọi hành động có hệ quả đều chờ người có thẩm quyền và qua cổng luật chính sách. Kiểm chứng dựa vào cuộc gọi lại; quyết định ghi vào nhật ký chuỗi băm SHA-256; sản phẩm chạy OFFLINE và có kiểm thử tự động. Nhóm không dùng lại mã, giao diện, dữ liệu, tên thành phần hay thuật ngữ của bài dự thi đó; điều này được ghi trong tệp khai báo sử dụng AI (mục 4.6).

## 1.4 Các công trình nghiên cứu liên quan

Trong một thử nghiệm ngẫu nhiên có đối chứng về nhận diện ngừng tim qua cuộc gọi cấp cứu, mô hình học máy có độ nhạy cao hơn điều phối viên (85,0% so với 77,5%) nhưng độ đặc hiệu thấp hơn (97,4% so với 99,6%) và giá trị dự báo dương chỉ 17,8% so với 55,8%; khi dùng làm cảnh báo, mô hình không cải thiện có ý nghĩa thống kê tỷ lệ nhận diện của điều phối viên [28]. Bài học là cảnh báo nhiều mà ít đúng sẽ bị người dùng bỏ qua, nên độ chính xác và cách giải thích quan trọng ngang độ nhạy. Với LLM, một mô hình thương mại áp quy trình phân loại đơn giản và điều trị nhanh (START) trên bệnh nhân mô phỏng chỉ đúng 63,9%, phân loại thừa 32,9%, và kết quả dao động từ 46,7% đến 71,8% tùy cách viết lời nhắc [29]. Vì vậy LLM không đặt mức ưu tiên cuối cùng trong sản phẩm.

Trên bộ đánh giá DORA về tác tử LLM trong điều hành thảm họa, tác tử tốt nhất đạt 53,74% so với 80,48% của lộ trình chuẩn, và khoảng cách tăng từ khoảng 7% ở tác vụ hai, ba bước lên khoảng 56% ở tác vụ từ 11 bước [30]. Phân tích 1.642 vết chạy của các hệ nhiều tác tử LLM xếp lỗi vào ba nhóm: thiết kế hệ thống (khoảng 44%), lệch nhau giữa các tác tử (khoảng 32%) và kiểm chứng kết quả (khoảng 24%) [31]. Hai kết quả này dẫn nhóm tới chuỗi xử lý ngắn, điều phối bằng máy trạng thái tất định và kiểm chứng tập trung.

El Fekih Zguir và cộng sự tách mức "khẩn" với mức "hành động được", vì không phải tin khẩn nào cũng đủ vị trí và liên lạc để điều đội [32]; sản phẩm vì thế tính riêng điểm khả thi hành động. Các máy dò văn bản do AI sinh chỉ đạt diện tích dưới đường cong ROC (AUROC) từ 0,402 đến 0,517 trên văn bản thảm họa [33]; nhóm không dựa vào máy dò mà dựa vào gọi lại. AgentSpec cưỡng chế luật lúc chạy, bên ngoài mô hình, bằng các hành động như dừng hoặc hỏi người dùng [34]; đây là cơ sở của cổng luật chính sách. Với tiếng Việt, tài nguyên công khai gần nhất nhóm tìm được là bộ 1.492 bình luận được gán nhãn tự động "cầu cứu" hoặc "không cầu cứu" [35]. Nhóm chưa tìm thấy bộ dữ liệu điều phối cứu nạn tiếng Việt do người gán nhãn, nên tự sinh các kịch bản tổng hợp S1–S5 và nêu rõ giới hạn.

## 1.5 So sánh và khoảng trống

Bảng 1.3 so sánh {{TEN_SAN_PHAM}} với các giải pháp đã khảo sát theo tám tiêu chí. Ô "KCB" (không công bố) nghĩa là nguồn nhóm đọc không nói tới năng lực đó; nhóm không suy ra là "Không". Bài dự thi ở mục 1.3.3 không có trong bảng vì khác bối cảnh (tổng đài 911 ở nước ngoài) và chỉ là bản trình diễn; khác biệt đã nêu ở mục 1.3.3.

Bảng 1.3: So sánh các giải pháp liên quan

| Giải pháp | Nhận tin | Gộp trùng, kiểm chứng | Ưu tiên có lý do | Người duyệt điều động | Nối chỉ huy chính thức | Nhật ký giải trình | Chạy khi mất mạng | Đã vận hành |
|---|---|---|---|---|---|---|---|---|
| Tổng đài 112, 113 [11, 12, 18] | Có | KCB | KCB | Có | Có | KCB | KCB | Có |
| Bản đồ cứu hộ Zalo [19] | Có | KCB | KCB | Một phần | KCB | KCB | KCB | Có |
| Nền tảng tình nguyện [7, 13, 14] | Có | Một phần | Một phần | Một phần | Không | KCB | KCB | Có |
| PetaBencana [21], SOCDA [22] | Có | KCB | KCB | Không | Một phần | KCB | KCB | Có |
| Ushahidi [25] | Có | KCB | KCB | KCB | KCB | KCB | KCB | KCB |
| Spectee [20] | Một phần | KCB | KCB | Không | KCB | KCB | KCB | Thử nghiệm |
| Trợ lý AI tổng đài 911 [23, 24] | Có | KCB | Không | Có | Có | Một phần | KCB | Có |
| {{TEN_SAN_PHAM}} | Một phần | Có | Có | Có | Một phần | Có | Có | Chưa |

Về các ô "Một phần": bản đồ Zalo để người cứu tự đánh dấu "đã hỗ trợ", không có người duyệt chung; nền tảng tình nguyện loại tin trùng và sắp theo mức khẩn nhưng chưa nối với ban chỉ huy [7]; PetaBencana được dùng làm ý kiến tham khảo [21]; Spectee giám sát mạng xã hội, không nhận yêu cầu cứu; trợ lý 911 giúp kiểm tra chất lượng mọi cuộc gọi [23]. Với {{TEN_SAN_PHAM}}, kênh vào chạy thật là cổng web và cán bộ trực nhập hộ (bộ nối Zalo, Telegram, SMS mới chạy với máy chủ giả lập), nối chỉ huy mới ở mức xuất báo cáo CAP 1.2 và một bàn 113 mô phỏng, và sản phẩm chưa có người dùng thật.

Kênh nhận tin đã có nhiều. Khoảng trống nằm ở lớp điều hành giữa lời cầu cứu thô và mệnh lệnh: gộp trùng giữa các kênh, kiểm chứng, theo dõi người chịu trách nhiệm và bàn giao vào chuỗi chỉ huy chính thức. Bối cảnh Việt Nam thêm hai điều kiện: địa danh đổi sau sắp xếp năm 2025 và mất mạng diện rộng khi lũ lớn. {{TEN_SAN_PHAM}} nhắm vào lớp đó với năm điểm khác biệt:

1. **Sàn P1 tất định và từ chối tự quyết:** một luật tính mạng khớp là đủ xếp P1, chỉ con người được hạ mức, tin bất định hay mâu thuẫn chuyển cho người duyệt. Một bộ soát thống kê đọc lại các tin P3 và chỉ được làm một việc: chuyển tin đáng ngờ cho người.
2. **Gộp trùng giải thích được:** mỗi lần gộp có lý do đọc được và giữ tin gốc; chỉ chung số điện thoại hay chung thôn thì gắn cờ chứ không tự gộp; người trực gộp và tách được.
3. **Giải địa danh cũ – mới:** tên xã, huyện, tỉnh trước ngày 01/07/2025 được đổi sang đơn vị mới kèm mức chính xác của vị trí.
4. **Cổng luật chính sách và nhật ký chuỗi băm:** mọi hành động có hệ quả được kiểm theo luật trước khi chạy; sửa, xóa một mục hay cắt đuôi chuỗi bị phát hiện khi đối chiếu với băm in trên báo cáo.
5. **Chạy OFFLINE trên một máy:** bản đồ, bảng đơn vị hành chính, bộ quy tắc đều nằm trên máy.

Từng thành phần không mới; điểm mới là cách ghép chúng cho bàn trực cấp xã Việt Nam, với con người giữ mọi quyết định có hệ quả.

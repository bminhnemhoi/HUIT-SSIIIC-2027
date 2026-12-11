Bản viết lại từ kịch bản nói của nhánh `docs/ho-so-vong-loai` (`docs/HUIT-SSIIC-2026/trinh-bay/kich-ban-noi.md`) cho bộ slide Kairos. Giữ nguyên số đo, nguồn và thứ tự 10 slide; lời nói gọn lại để khớp chữ trên slide. Ghi chú (notes) trong `out/Kairos-DT38-VongLoai.pptx` lấy từ các dòng `>` của file này.

# Kịch bản nói Vòng Loại · Kairos · Đội DT38

- Thời lượng: 7–10 phút trình bày và demo, sau đó 3–5 phút hỏi đáp. Bài dài khoảng **9:15**, trong đó **2:00 demo trực tiếp**.
- Hai người nói. **Người A** nói slide 1–3 và 8–10, điều phối hỏi đáp. **Người B** nói slide 4–7. **Người demo** ngồi ở laptop, chỉ bấm trong phần demo. Chỉ có hai người lên bục thì người A làm Người demo ở slide 6.
- Số đo lấy từ CI trên commit `c4fa129` (`feat/khung-du-an`), ngày 11/12/2026. Gộp thêm mã trước giờ thi thì đo lại và sửa slide 7, 9.

## Bảng thời gian

| Slide | Nội dung | Người nói | Thời lượng | Mốc kết thúc |
|---|---|---|---|---|
| 1 | Mở đầu | A | 0:25 | 0:25 |
| 2 | Bài toán | A | 0:55 | 1:20 |
| 3 | Hiện trạng, khoảng trống | A | 0:55 | 2:15 |
| 4 | Giải pháp | B | 1:05 | 3:20 |
| 5 | Kiến trúc và an toàn | B | 0:55 | 4:15 |
| 6 | Demo trực tiếp | B nói, Người demo bấm | 2:00 | 6:15 |
| 7 | Kết quả đo | B | 1:05 | 7:20 |
| 8 | Triển khai thực tế | A | 0:55 | 8:15 |
| 9 | Lộ trình | A | 0:40 | 8:55 |
| 10 | Kết luận | A | 0:20 | 9:15 |

**Khi trễ giờ.** Hết demo mà đồng hồ đã quá 6:35, hoặc đã phải chiếu video dự phòng, thì ở slide 7, 8 và 9 chỉ nói câu đầu và câu cuối, vẫn giữ câu nối giữa hai người. Câu đầu slide 7 ("số trong mẫu") không được bỏ.

## Slide 1 · Mở đầu (0:00–0:25)

**Người nói:** A

> Kính chào Hội đồng. Chúng em là đội DT38, đề tài {{TEN_DE_TAI}}.
> Kairos là bàn trực có AI hỗ trợ cho Ban Chỉ huy Phòng thủ dân sự cấp xã. Kairos gom lời kêu cứu, gộp trùng, xếp ưu tiên và đề xuất điều động.
> AI đề xuất, người chỉ huy quyết định. Kairos bổ sung cho tổng đài 112 và 113, không thay thế hai tổng đài này.

**Chuyển tiếp:** "Vì sao cấp xã cần một bàn trực như vậy?"

## Slide 2 · Bài toán (0:25–1:20)

**Người nói:** A

> Năm 2025, thiên tai làm 484 người chết và mất tích, thiệt hại hơn 104 nghìn tỷ đồng.
> Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm người để lại lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh. Có người ngồi trên mái nhà 16 tiếng. Cùng lúc đó, 75 trên 301 xã, phường mất mạng chuyên dùng.
> Người chịu trách nhiệm là Ban Chỉ huy Phòng thủ dân sự cấp xã, do Chủ tịch UBND xã làm trưởng ban. Hôm nay bàn trực đọc từng bình luận, gọi từng số. Người thân ở xa báo hộ, nên một hộ bị báo nhiều lần.
> Từ 1/7/2025 cả nước còn 3.321 đơn vị cấp xã. Mỗi xã rộng hơn, mà người dân vẫn viết tên xã cũ.
> Kênh nhận tin đã có đủ. Chỗ tắc là khâu xử lý tin.

**Chuyển tiếp:** "Hôm nay khâu đó làm thế nào, và công cụ đang có làm được tới đâu?"

## Slide 3 · Hiện trạng và khoảng trống (1:20–2:15)

**Người nói:** A

> Bên trái là cách làm hôm nay và khi có Kairos. Cột hôm nay dựng lại từ báo chí, đội chưa khảo sát thực địa, nên chỉ so định tính.
> Bên phải là các giải pháp đang có; dấu gạch là nguồn không công bố. Chưa công cụ nào làm đủ gộp trùng, kiểm chứng, theo dõi người nhận và bàn giao vào chuỗi chỉ huy. Bản của đội gộp trùng có lý do; phần kiểm chứng mới làm một phần, qua gọi lại.
> Mục tiêu khi thí điểm, chưa đo: sự vụ P1 có người nhận trong trung vị 10 phút, xếp thiếu P1 không quá 5%, không vi phạm luật chính sách nào.
> Phạm vi hôm nay là lũ ở một tỉnh, Đắk Lắk. Tin vào qua cổng web và trình phát lại; Zalo và SMS mới là thiết kế.
> Từng thành phần đều đã có ở nơi khác. Điểm mới của đội là cách ghép chúng cho bàn trực xã.

**Chuyển tiếp (A → B):** "Cách ghép đó là một đường ống sáu bước. Phần này xin mời bạn {{TEN_NGUOI_B}}."

## Slide 4 · Giải pháp (2:15–3:20)

**Người nói:** B

> AI được đặt ở chỗ con người chậm nhất: đọc và gom tin. Mỗi tin đi qua sáu bước, nhãn nhỏ trên mỗi bước là loại việc AI làm.
> AI che số điện thoại ngay khi nhận, đọc tin tiếng Việt viết tự do, kể cả không dấu, teencode và tên xã trước sắp xếp năm 2025, rồi gộp các tin cùng một hộ kèm lý do đọc được.
> AI không tự quyết mức và không tự phân đội. Chỉ cần một luật tính mạng khớp là P1; trong cùng mức, xếp theo điểm khẩn cấp sáu tiêu chí, trọng số còn minh họa. Đội không để mô hình ngôn ngữ xếp mức, vì một nghiên cứu năm 2024 cho thấy LLM áp phân loại START chỉ đúng 63,9%. Đường LLM đã có trong mã nhưng chưa đo, nên hôm nay không bật.
> Tin bất định thì chuyển cho cán bộ trực. Máy luôn dừng ở hai chỗ: cán bộ trực duyệt mức, người chỉ huy duyệt từng lệnh.

**Chuyển tiếp:** "Để máy chỉ đề xuất mà không tự làm, an toàn phải được viết thành mã."

## Slide 5 · Kiến trúc và an toàn (3:20–4:15)

**Người nói:** B

> Tin vào từ trình phát lại và cổng người dân; Zalo, SMS, tổng đài làm ở GĐ1. Backend viết bằng Python và FastAPI. Ba đồ thị LangGraph điều phối các bước trên một máy trạng thái 16 trạng thái.
> Bảy luật chính sách kiểm mọi hành động có hệ quả, kết quả là cho phép, hỏi người, hoặc chặn. Ví dụ POL-001: chỉ người mới hạ được P1, phải ghi lý do. POL-004: chỉ người chỉ huy được giao nhiệm vụ.
> Mọi quyết định vào nhật ký chỉ ghi thêm, nối chuỗi băm. Sửa một dòng giữa chuỗi thì phép kiểm báo gãy.
> Toàn bộ chạy trên một máy, kể cả nền bản đồ, vì lúc lũ mạng thường mất trước tiên. Lần chạy thử 10/12 ghi 0 kết nối ra ngoài máy qua 698 yêu cầu API.
> Giới hạn hôm nay: chưa có đăng nhập. Vai trò chọn trên giao diện, backend kiểm quyền theo vai trò đó. Đăng nhập làm ở GĐ1.

**Ghi chú cho người nói:** nhật ký phát hiện sửa hay xóa một dòng ở giữa chuỗi. Cắt đuôi chuỗi thì chưa phát hiện được, vì băm cuối chưa neo ra ngoài (hỏi đáp câu 16); bị hỏi thì nói đúng như vậy. Lần chạy thử 10/12 máy vẫn nối mạng, chỉ đặt chế độ OFFLINE. Chưa làm runbook mục 2.4 thì không nói "đã rút mạng".

**Chuyển tiếp:** "Bây giờ mời Hội đồng xem sản phẩm chạy thật." (Người demo chuyển màn chiếu sang laptop.)

## Slide 6 · Demo trực tiếp (4:15–6:15)

**Người nói:** B nói, Người demo bấm, theo runbook mục 4.2

**Trước giờ:** Người demo làm đủ runbook mục 4.1: vai trò Người chỉ huy, Làm mới dữ liệu demo, kịch bản `S1-dong-dak-lak-2025-11`, tốc độ 2000×, bốn tab Bàn trực, Diễn tập, Điều động, Báo cáo, một cửa sổ hẹp Cổng người dân, thanh trạng thái ghi Offline.

> [Mở demo] Kairos đang chạy trên một laptop, chế độ OFFLINE, chỉ bằng bộ quy tắc, không gọi mô hình ngôn ngữ. Toàn bộ dữ liệu là tổng hợp.
> [0:00–0:10 · Diễn tập · bấm Bắt đầu phát] Đây là 77 tin kêu cứu tổng hợp, dựng theo diễn biến lũ Đông Đắk Lắk 19–21/11/2025. Phát nhanh 2000 lần, 36 giờ còn khoảng một phút.
> [0:10–0:45 · Bàn trực · hàng đợi tự đầy, mở một sự vụ P1] Mỗi tin được trích xuất, gộp trùng rồi xếp mức. P1 chỉ do luật tính mạng đặt; đây là các luật đã khớp. Nhãn rules nghĩa là kết quả đến từ bộ quy tắc. Vòng nét đứt trên bản đồ là sai số vị trí: tin chỉ nêu tên xã thì vòng to cỡ xã.
> [0:45–1:15 · Cổng người dân, rồi Bàn trực] Xin mời thầy cô đọc một tin cầu cứu, bạn demo sẽ gõ đúng từng chữ. Viết không dấu hay dùng tên xã cũ đều được, xin đừng dùng tên thật hay số điện thoại thật. (Người demo gõ, bấm Gửi, màn hình hiện mã phiếu; quay về Bàn trực, mở sự vụ mới.) Tin của thầy cô đi cùng đường xử lý với 77 tin vừa phát. Mức ưu tiên có kèm lý do, người trực duyệt hoặc sửa.
> [1:15–1:45 · Điều động · bấm Đề xuất phương án, rồi duyệt] Bộ giải phân công P1 trước P2. Thời gian đến là ước lượng đường chim bay nhân 1,4, chỉ để tham khảo. Máy chỉ đề xuất; chỉ người chỉ huy được duyệt, vai trò khác bấm sẽ bị luật POL-004 chặn.
> [1:45–2:00 · Báo cáo · bấm Kiểm tra chuỗi] Mọi quyết định, của máy hay của người, đều vào nhật ký chỉ ghi thêm, nối chuỗi băm. Sửa một dòng giữa chuỗi thì chuỗi báo gãy.

**Thầy cô không đọc tin nào:** Người demo gõ tin mẫu không dấu, dùng tên xã cũ: `nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi`, rồi chỉ dòng "tên cũ" trên phiếu sự vụ.

**Demo hỏng.** Thử phục hồi tối đa 30 giây theo runbook mục 6. Quá 30 giây thì mở `demo-du-phong-12-12.webm`, tua tới 00:06, và nói:

> [Chuyển sang video] Máy demo đang trục trặc. Để giữ đúng thời gian của Hội đồng, đội chuyển sang video dự phòng dài 2 phút, quay tự động ngày 10/12 trên cùng đường demo, cũng OFFLINE và chỉ bộ quy tắc. Video quay trước khi đội làm lại giao diện, nên màn hình trông khác, còn luồng xử lý giống hệt.

**Chuyển tiếp:** (chuyển màn chiếu về slide) "Vừa rồi là chạy thử. Còn đây là số đo, kèm điều kiện đo."

## Slide 7 · Kết quả đo (6:15–7:20)

**Người nói:** B

> Số đo trên kịch bản S1: 77 tin tổng hợp, OFFLINE, chỉ bộ quy tắc. Đây là số trong mẫu, nhãn do AI đề xuất, chưa có người rà độc lập, và quy tắc được chỉnh trên chính tập này.
> Recall P1 bằng 1,0 trên 22 tin P1 thuộc 14 sự vụ, tức trên S1 không sót P1 nào. Đổi lại hệ thống báo dư: precision P1 theo tin là 0,55, theo sự vụ là 0,667. Đội chọn như vậy vì sót một người là lỗi không sửa được.
> Đúng mức 0,519, tính cả ca chờ người là sai; 11 trên 77 tin được chuyển cho người duyệt. Gộp trùng ít gộp nhầm, đúng 23 trên 24 cặp, nhưng mới tìm được 23 trên 39 cặp. Đây là việc ưu tiên tiếp theo.
> 1.125 kiểm thử backend và 148 kiểm thử web đạt. Đợt dò 139 tin tìm ra 9 lỗi an toàn, đội đã sửa cả 9; đây là kiểm hồi quy.
> Đội chưa so với cách làm tay, việc đó đo ở GĐ1.

**Ghi chú cho người nói:** bị hỏi về 3 ca xfail thì nói đó là kiểm thử viết trước cho việc chưa làm (cờ "có thể trùng" của gộp trùng, F09), đánh `strict` nên làm xong sẽ phải bỏ dấu. Đợt dò 139 tin tìm ra tổng cộng 14 vấn đề (9 an toàn, 1 gây khó xử, 4 nhỏ), đã sửa 12, gồm cả 9 vấn đề an toàn (hỏi đáp câu 39). Tối 11/12 đã rút mạng thật theo runbook mục 2.4 và đạt thì được nói thêm "tối 11/12 đội đã rút mạng thật và demo vẫn chạy". Chưa làm thì không nói.

**Chuyển tiếp (B → A):** "Từ bản chạy trên một laptop tới một xã thật cần những gì, xin mời bạn {{TEN_NGUOI_A}}."

## Slide 8 · Triển khai thực tế (7:20–8:15)

**Người nói:** A

> Theo thiết kế, Kairos có ba chế độ: có mạng, mạng yếu và OFFLINE. Bản demo chạy OFFLINE, là nguyên mẫu của máy trực đặt ở xã, có bộ lưu điện và router 4G. Đồng bộ xã với tỉnh mới là thiết kế.
> Chi phí là ước tính: khoảng 160 đồng mỗi yêu cầu với cấu hình lai có LLM, 80 đến 140 triệu đồng một năm khi thí điểm ở một tỉnh, chưa gồm nhân sự, thiết bị và kiểm thử xâm nhập.
> Luật Trí tuệ nhân tạo không cho AI thay thẩm quyền quyết định, nên máy chỉ đề xuất. Luật Bảo vệ dữ liệu cá nhân cho xử lý dữ liệu để cứu người khi cấp bách, nhưng buộc đánh giá tác động; đội sẽ lập DPIA trước thí điểm.
> Đội chưa có đơn vị sử dụng và chưa phỏng vấn cán bộ xã; việc này nằm trong GĐ1.

**Chuyển tiếp:** "Vì vậy lộ trình của đội có cổng kiểm ở từng bước."

## Slide 9 · Lộ trình (8:15–8:55)

**Người nói:** A

> GĐ0 là bản hôm nay, từ GĐ1 trở đi là mục tiêu. GĐ1 kéo tới Chung kết ngày 8/1/2027: tập giữ riêng S2 hơn 300 tin do hai người gán nhãn, đăng nhập và phân quyền, đo cách làm tay, đo LLM cục bộ so với bộ quy tắc. Ảnh góc phải là bản đồ toàn quốc đội đang dựng cho Chung kết, dữ liệu còn mô phỏng.
> GĐ2 chạy bóng song song quy trình thật ở hai nơi, máy chỉ đề xuất. GĐ3 mới dùng có người duyệt trong mùa lũ 2027, và dừng ngay nếu có sự cố nghiêm trọng.
> Việc GĐ1 ước lượng nhiều hơn sức đội, nên đội đã xếp sẵn thứ tự cắt. Cả 28 tính năng lõi đã có đặc tả, kế hoạch và danh sách việc, đang chờ gộp.

**Chuyển tiếp:** "Xin tóm lại ba điều."

## Slide 10 · Kết luận (8:55–9:15)

**Người nói:** A

> Kairos chạy đầu–cuối OFFLINE, từ tin cầu cứu tới lệnh đã duyệt. Máy đề xuất, người quyết định, và mọi quyết định đều có nhật ký. Đội công bố số đo kèm đúng điều kiện đo.
> Đội DT38 xin cảm ơn Hội đồng, và xin mời thầy cô đặt câu hỏi.

**Sau đó:** Người demo để sẵn Bàn trực ở vai trò Người chỉ huy để trả lời bằng màn hình thật: đổi sang Cán bộ trực xã rồi bấm duyệt để thấy POL-004 chặn, tin ngoài tỉnh, tải CAP 1.2.

## Nhắc khi hỏi đáp

- Câu hỏi và bằng chứng: `docs/HUIT-SSIIC-2026/10-hoi-dap-van-dap.md` (nhánh `docs/ho-so-vong-loai`). Đọc lại mục "Không nói" trước giờ thi.
- Người A nhắc lại câu hỏi trong một câu rồi mời người trả lời. A trả lời câu về bài toán, người dùng, pháp lý, chi phí, kiến trúc và nhật ký. B trả lời câu về AI, số đo, demo và kiểm thử.
- Số nào cũng đi kèm điều kiện đo: số phát lại luôn kèm "S1, trong mẫu"; precision P1 nói đủ "theo tin 0,55, theo sự vụ 0,667"; số kiểm thử kèm "commit c4fa129, đo 11/12"; chi phí và lộ trình từ GĐ1 trở đi là mục tiêu.
- Không biết thì nói "Phần này đội chưa làm" hoặc "Đội chưa đo", rồi nói phần gần nhất đã có và giai đoạn sẽ làm.

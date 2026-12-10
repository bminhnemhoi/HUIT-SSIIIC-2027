Bản nháp do trợ lý AI soạn từ `09-bao-cao-ngan.md`, `10-hoi-dap-van-dap.md`, báo cáo đầy đủ (`bao-cao/src/`) và runbook demo (`08-runbook-demo.md`); đội rà soát và tập trước 12/12.

# Kịch bản nói Vòng Loại HUIT SSIIC 2026 · Đội DT38

- Slide: `SlideVongLoai_DT38.pptx`, dựng lại bằng `python build_slides.py` trong thư mục này. Lời nói của từng slide
  dưới đây được chép nguyên vào ghi chú (notes) của slide tương ứng: sửa lời ở tệp này rồi chạy lại script.
- Trước khi in hay chiếu, thay các token: `{{TEN_DE_TAI}}`, `{{TEN_SAN_PHAM}}`, `{{SV1}}`…`{{SV5}}`, `{{GVHD}}`,
  `{{LINK_REPO}}`.
- Thời lượng cho phép: 7–10 phút trình bày và demo, sau đó 3–5 phút hỏi đáp. Kịch bản này dài **9:20**, gồm
  **2:00 demo trực tiếp**.
- Hai vai, không ghi tên:
  - **Người trình bày** đứng cạnh màn chiếu, nói toàn bài, mời giám khảo đọc một tin để Người demo gõ.
  - **Người demo** ngồi ở laptop demo: chuyển màn chiếu, chỉ bấm trong phần demo, giữ đồng hồ 30 giây và video dự
    phòng. Nếu đội có thêm người, một người trực máy theo dõi hai cửa sổ terminal như runbook mục 1.

## Bảng thời gian

| Slide | Nội dung | Người nói | Thời lượng | Mốc kết thúc |
|---|---|---|---|---|
| 1 | Mở đầu, mã đội | Người trình bày | 0:20 | 0:20 |
| 2 | Bài toán | Người trình bày | 1:00 | 1:20 |
| 3 | Hiện trạng, mục tiêu, khoảng trống | Người trình bày | 1:00 | 2:20 |
| 4 | Giải pháp | Người trình bày | 1:10 | 3:30 |
| 5 | Kiến trúc và an toàn | Người trình bày | 1:00 | 4:30 |
| 6 | Demo trực tiếp | Người trình bày nói, Người demo bấm | 2:00 | 6:30 |
| 7 | Kết quả đo | Người trình bày | 1:00 | 7:30 |
| 8 | Triển khai thực tế | Người trình bày | 0:50 | 8:20 |
| 9 | Lộ trình | Người trình bày | 0:40 | 9:00 |
| 10 | Kết luận, cảm ơn | Người trình bày | 0:20 | 9:20 |

**Khi trễ giờ.** Hết demo mà đồng hồ đã quá 6:50, hoặc đã phải chuyển sang video dự phòng (luật này áp dụng
tự động), thì ở slide 7, 8, 9 chỉ nói câu đầu và câu cuối của mỗi slide; tổng vẫn dưới 10:00. Không bỏ câu
"số trong mẫu" ở slide 7. Tập trọn 9:20 với đồng hồ bấm giờ ít nhất hai lần trước 12/12, trong đó có một lần
giả lập demo hỏng để tập chuyển sang video.

## Slide 1 · Mở đầu (0:00–0:20)

**Người nói:** Người trình bày · **Thời lượng:** 0:20

> Kính chào Hội đồng. Chúng em là đội DT38, đề tài {{TEN_DE_TAI}}.
> {{TEN_SAN_PHAM}} là bàn trực có AI hỗ trợ cho Ban Chỉ huy Phòng thủ dân sự cấp xã: gom, gộp trùng, xếp ưu tiên và đề xuất điều động yêu cầu cứu nạn.
> AI đề xuất, người chỉ huy quyết định; sản phẩm bổ sung, không thay thế tổng đài 112 và 113.

**Chuyển tiếp:** "Vì sao cấp xã cần một bàn trực như vậy?"

## Slide 2 · Bài toán (0:20–1:20)

**Người nói:** Người trình bày · **Thời lượng:** 1:00

> Năm 2025, thiên tai làm 484 người chết và mất tích, thiệt hại hơn 104 nghìn tỷ đồng.
> Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm người để lại lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh; có người ngồi trên mái nhà 16 tiếng. Cùng lúc, 552 trạm BTS gián đoạn, 75 trên 301 xã, phường mất mạng chuyên dùng.
> Người chịu trách nhiệm ở cơ sở là Ban Chỉ huy Phòng thủ dân sự cấp xã; trưởng ban là Chủ tịch UBND xã, theo Nghị định 200 năm 2025.
> Hôm nay bàn trực đọc từng bình luận, gọi từng số; người thân ở xa báo hộ nên một hộ bị báo nhiều lần.
> Từ 1/7/2025 cả nước còn 3.321 đơn vị cấp xã: mỗi xã rộng hơn, mà người dân vẫn viết tên xã cũ.
> Chỗ tắc không nằm ở kênh nhận tin, mà ở khâu xử lý tin.

**Chuyển tiếp:** "Hiện nay khâu xử lý đó diễn ra thế nào, và các công cụ đang có làm được tới đâu?"

## Slide 3 · Hiện trạng và khoảng trống (1:20–2:20)

**Người nói:** Người trình bày · **Thời lượng:** 1:00

> Bên trái là quy trình hôm nay, đội dựng lại từ báo chí, chưa khảo sát thực địa. Bước nào cũng nghẽn: tin trùng, tin thiếu vị trí, tin cũ đã an toàn vẫn lan, và không ai biết ai đã nhận sự vụ nào.
> Mục tiêu khi thí điểm, hiện là mục tiêu chưa đo: sự vụ P1 có người nhận trong trung vị 10 phút, xếp thiếu P1 không quá 5%, không vi phạm luật chính sách nào.
> Bên phải là các giải pháp đang có. Dấu gạch là nguồn không công bố, không suy ra là không có. Chưa công cụ nào làm đủ gộp trùng, kiểm chứng, theo dõi người nhận và bàn giao vào chuỗi chỉ huy. Bản của đội gộp trùng có lý do, còn kiểm chứng mới làm một phần qua gọi lại.
> Phạm vi hôm nay: lũ, một tỉnh Đắk Lắk, tin vào qua cổng web và trình phát lại; Zalo, SMS mới là thiết kế.
> Từng thành phần không mới; điểm mới là cách ghép chúng cho bàn trực xã.

**Chuyển tiếp:** "Cách ghép đó là một đường ống sáu bước."

## Slide 4 · Giải pháp (2:10–3:20)

**Người nói:** Người trình bày · **Thời lượng:** 1:10

> Mỗi tin đi qua sáu bước; nhãn dưới mỗi bước là loại việc AI làm. Một: tự động nhận tin và che số điện thoại ngay, số thật cất vào kho riêng.
> Hai: xử lý ngôn ngữ tiếng Việt bằng bộ quy tắc, hiểu tin không dấu và teencode; mô hình ngôn ngữ là tùy chọn và chỉ được điền trường qua schema.
> Ba: đổi tên xã trước sắp xếp năm 2025 sang xã mới, kể cả tin không dấu, kèm vòng sai số vị trí.
> Bốn: gộp trùng có lý do đọc được; đội chấp nhận sót một cặp hơn là gộp nhầm hai hộ.
> Năm: khuyến nghị mức. Chỉ cần một luật tính mạng khớp là P1; trong cùng mức thì xếp theo điểm U sáu tiêu chí, trọng số còn minh họa; tin bất định chuyển cho người duyệt.
> Sáu: tối ưu phân công bằng bộ giải VROOM, P1 trước P2, mỗi lệnh có ETA kèm cách tính.
> Máy dừng ở hai chỗ để chờ người quyết định: cán bộ trực duyệt mức, người chỉ huy duyệt từng lệnh. Đội không để mô hình ngôn ngữ xếp mức, vì một nghiên cứu năm 2024 cho thấy khi áp phân loại START, LLM chỉ đúng 63,9%. Đường LLM đã có trong mã nhưng chưa đo, nên hôm nay không bật.
> Mọi hành động có hệ quả đi qua cổng chính sách, mọi quyết định vào nhật ký.

**Chuyển tiếp:** "Để máy chỉ đề xuất mà không tự làm, an toàn phải được viết thành mã."

## Slide 5 · Kiến trúc và an toàn (3:30–4:30)

**Người nói:** Người trình bày · **Thời lượng:** 1:00

> Sơ đồ đọc từ trên xuống. Tin vào từ trình phát lại và cổng người dân; Zalo, SMS, tổng đài là GĐ1. Backend viết bằng Python, FastAPI; ba đồ thị LangGraph điều phối các bước, trên một máy trạng thái 16 trạng thái. Bàn trực dùng Next.js và MapLibre, nền bản đồ lưu ngay trên máy; số điện thoại nằm ở kho riêng.
> Bảy luật chính sách kiểm mọi hành động có hệ quả, ra một trong ba kết luận: cho phép, hỏi người, hoặc chặn. Ví dụ POL-001: chỉ người mới hạ được P1, và phải ghi lý do. POL-004: chỉ người chỉ huy được giao nhiệm vụ.
> Mọi quyết định vào nhật ký chỉ ghi thêm, nối chuỗi băm SHA-256: sửa một dòng giữa chuỗi là phép kiểm báo gãy.
> Số điện thoại bị che ngay ở cổng vào; POL-003 chặn gửi số chưa che lên mô hình đám mây.
> Ở chế độ OFFLINE, kiểm toán socket ghi 0 kết nối ra ngoài máy qua 698 yêu cầu API.
> Giới hạn: bản hôm nay chưa có đăng nhập; quyền vẫn được kiểm ở backend theo bốn vai trò. Đăng nhập làm ở GĐ1.

**Ghi chú cho người nói:** nhật ký phát hiện sửa hay xóa một dòng ở giữa chuỗi; cắt đuôi chuỗi thì chưa phát hiện
được vì băm cuối chưa neo ra ngoài (hỏi đáp câu 16). Bị hỏi thì nói đúng như vậy.

**Chuyển tiếp:** "Bây giờ mời Hội đồng xem sản phẩm chạy thật." (Người demo chuyển màn chiếu sang laptop.)

## Slide 6 · Demo trực tiếp (4:30–6:30)

**Người nói:** Người trình bày nói, Người demo bấm · **Thời lượng:** 2:00, theo runbook mục 4.2

**Trước giờ (không tính giờ):** Người demo làm đủ runbook mục 4.1: vai trò Người chỉ huy, Làm mới dữ liệu demo,
kịch bản `S1-dong-dak-lak-2025-11`, tốc độ 2000×, bốn tab Bàn trực, Diễn tập, Điều động, Báo cáo, cửa sổ hẹp
Cổng người dân, thanh trạng thái ghi OFFLINE.

> [Mở demo] Sản phẩm chạy trên một laptop, OFFLINE, chỉ bằng bộ quy tắc, không gọi mô hình ngôn ngữ. Toàn bộ dữ liệu là tổng hợp.
> [0:00–0:10 · Diễn tập · Người demo bấm Bắt đầu phát] Đây là 77 tin kêu cứu tổng hợp, dựng theo diễn biến lũ Đông Đắk Lắk 19–21/11/2025. Phát nhanh 2000 lần, 36 giờ còn khoảng một phút.
> [0:10–0:45 · Bàn trực · hàng đợi tự đầy, Người demo mở một sự vụ P1] Mỗi tin được trích xuất, gộp trùng rồi xếp mức. P1 chỉ do luật tính mạng đặt; đây là các luật đã khớp. Nhãn rules nghĩa là kết quả từ bộ quy tắc. Vòng nét đứt là sai số vị trí thật: tin chỉ nêu xã thì vòng to cỡ xã.
> [0:45–1:15 · Cổng người dân, rồi Bàn trực] Xin mời thầy cô đọc một tin cầu cứu, bạn demo sẽ gõ đúng từng chữ; viết không dấu hay dùng tên xã cũ đều được. Xin đừng dùng tên thật hay số điện thoại thật. (Người demo gõ, bấm Gửi yêu cầu, màn hình hiện mã theo dõi; quay về Bàn trực, mở sự vụ mới.) Tin của thầy cô đi cùng đường xử lý với 77 tin vừa phát. Mức ưu tiên kèm lý do; người trực duyệt hoặc sửa.
> [1:15–1:45 · Điều động · Người demo bấm Đề xuất phương án, rồi Phê duyệt] Bộ giải phân công P1 trước P2. ETA là ước lượng đường chim bay nhân 1,4, chỉ để tham khảo. Máy chỉ đề xuất; chỉ người chỉ huy được phê duyệt, vai trò khác bấm sẽ bị luật POL-004 chặn.
> [1:45–2:00 · Báo cáo · Người demo bấm Kiểm tra chuỗi băm] Mọi quyết định, của máy hay của người, đều vào nhật ký chỉ ghi thêm, nối chuỗi băm. Sửa một dòng giữa chuỗi là chuỗi báo gãy.

**Mặc định Người demo gõ** tin giám khảo đọc: giám khảo không phải rời chỗ, khung 30 giây đủ dùng. Giám khảo muốn
tự gõ thì mời làm trong phần hỏi đáp. **Nếu giám khảo không đọc tin nào:** Người demo gõ tin mẫu không dấu dùng tên xã cũ
`nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi`, rồi chỉ dòng "Tên cũ người dân
dùng" trên Bàn trực. Gợi ý tin khác và cách nói khi máy xếp lạ: runbook mục 4.3.

**Nếu demo hỏng.** Người demo thử phục hồi tối đa 30 giây theo runbook mục 6 (khởi động lại backend, hoặc Diễn tập →
Dừng → Làm mới dữ liệu demo). Quá 30 giây: Người demo mở `demo-du-phong-12-12.webm` (video không tiếng) và **tua tới 00:06**, chỗ bắt đầu phát
lại, để phần chiếu còn khoảng 2:01; Người trình bày nói:

> [Chuyển sang video] Máy demo đang trục trặc. Để giữ đúng thời gian của Hội đồng, đội chuyển sang video dự phòng dài 2 phút 07 giây, quay tự động ngày 10/12 trên cùng đường demo, cũng OFFLINE và chỉ bộ quy tắc. Nếu máy chạy lại, đội xin mời thầy cô tự gõ tin trong phần hỏi đáp.

Nói kèm video theo mốc trong `demo-assets/video/README.txt`: 00:06 phát 77 tin · 00:10 Bàn trực, P1 lên đầu · 00:43
sự vụ P1, luật đã khớp · 00:56 Cổng người dân, tin không dấu tên xã cũ · 01:01 ra P1 ở xã mới Hòa Mỹ · 01:07 tin ngoài
địa bàn chờ người duyệt · 01:17 Điều động, chỉ huy phê duyệt 23 lệnh · 01:30 hết đội thì phương án không có lệnh ·
01:40 Hiện trường · 01:50 Báo cáo, CAP 1.2, chuỗi băm hợp lệ. Trường hợp xấu nhất (30 giây thử phục hồi và 2:01
video) vượt khung demo khoảng 31 giây: luật "Khi trễ giờ" tự áp dụng cho slide 7, 8, 9.

**Tên trên màn demo.** Đầu trang web và ảnh chụp trên slide hiện `[Tên dự án]` và dòng "Danh tính demo — GĐ1 thay
bằng đăng nhập". Khi đội chốt tên, đặt cùng tên ở đầu trang web và chụp lại hai ảnh trên slide 6 ngay sau một lần
Làm mới và phát S1 sạch. Ảnh hiện tại ghi "1/60 sự vụ" và "P1 25" vì chụp sau vài tin thử thêm, trong khi slide 7
ghi 59 sự vụ. Bị hỏi thì nói: "Tên sản phẩm chưa chốt nên giao diện để chỗ trống; ảnh chụp sau khi đội gửi thêm tin
thử, nên số sự vụ nhiều hơn 59 của lần phát S1 sạch."

**Chuyển tiếp:** (Người demo chuyển màn chiếu về slide.) "Vừa rồi là chạy thử; còn đây là số đo, kèm điều kiện đo."

## Slide 7 · Kết quả đo (6:30–7:30)

**Người nói:** Người trình bày · **Thời lượng:** 1:00

> Số đo trên kịch bản S1: 77 tin tổng hợp, chạy OFFLINE, chỉ bộ quy tắc. Đội nói trước: đây là số trong mẫu. Nhãn do AI đề xuất, chưa có người rà độc lập, và quy tắc được chỉnh trên chính tập này.
> Recall P1 bằng 1,0, nhưng mẫu nhỏ: 22 tin P1 thuộc 14 sự vụ, nên chỉ nói được là trên S1 không sót P1 nào. Đổi lại, precision P1 chỉ 0,55: hệ thống báo dư P1, thà thừa còn hơn sót. Đúng mức 0,519, tức 40 trên 77 tin, tính cả ca chờ người là sai. 11 trên 77 tin được chuyển cho người duyệt vì bất định.
> Gộp trùng ít gộp nhầm, 23 trên 24 cặp đúng, nhưng chỉ tìm được 23 trên 39 cặp nên còn sót nhiều.
> Bên phải: 721 kiểm thử backend, 142 kiểm thử web và 2 kiểm thử đầu–cuối đạt ở lần kiểm tích hợp cuối ngày 10/12. Đội dò thử 139 tin tổng hợp do trợ lý AI viết, gửi qua API, tìm ra 9 lỗi an toàn và đã sửa cả 9; đây là kiểm hồi quy, không phải số đo độ chính xác.
> Đội chưa so với làm tay; đường chuẩn người làm tay sẽ đo ở GĐ1.

**Ghi chú cho người nói:** đợt dò 139 tin tìm ra tổng cộng 14 vấn đề (9 an toàn, 1 gây khó xử, 4 nhỏ), đã sửa 12,
gồm cả 9 vấn đề an toàn; còn 4 tin lệch cấp vị trí (thôn hay xã) và 1 tin dài 2.223 ký tự bị từ chối vì quá giới
hạn 2.000 ký tự (hỏi đáp câu 39). Nếu tối 11/12 đội đã thử rút mạng thật theo runbook mục 2.4 và đạt, được nói thêm một câu
"tối 11/12 đội đã rút mạng thật và demo vẫn chạy". Chưa làm thì không nói.

**Chuyển tiếp:** "Từ bản chạy trên một laptop tới một xã thật cần những gì?"

## Slide 8 · Triển khai thực tế (7:30–8:20)

**Người nói:** Người trình bày · **Thời lượng:** 0:50

> Theo thiết kế, hệ thống có ba chế độ: có mạng, mạng yếu và OFFLINE; bản demo hôm nay chạy OFFLINE và là nguyên mẫu của nút biên cấp xã: máy mini hoặc laptop, bộ lưu điện, router 4G. Máy chủ đặt trong nước theo tỉnh, gửi cấp trên bằng CAP 1.2; đồng bộ xã với tỉnh mới là thiết kế.
> Chi phí là ước tính: khoảng 160 đồng mỗi yêu cầu với cấu hình lai có LLM, và 80 đến 140 triệu đồng cho một năm thí điểm ở một tỉnh, chưa gồm nhân sự, thiết bị nút biên và kiểm thử xâm nhập.
> Về pháp lý, Luật Bảo vệ dữ liệu cá nhân 91/2025 cho xử lý không cần đồng ý để bảo vệ tính mạng khi cấp bách, nhưng buộc có quy trình và đánh giá rủi ro; đội sẽ lập DPIA trước thí điểm.
> Đội chưa có đơn vị sử dụng và chưa phỏng vấn cán bộ xã; việc này nằm trong GĐ1.

**Chuyển tiếp:** "Vì vậy lộ trình của đội có cổng kiểm ở từng bước."

## Slide 9 · Lộ trình (8:20–9:00)

**Người nói:** Người trình bày · **Thời lượng:** 0:40

> GĐ0 là bản hôm nay. GĐ1, tới Chung kết ngày 8/1/2027: tập giữ riêng S2 trên 300 tin, hai người gán nhãn, đóng băng trước khi chỉnh quy tắc; thêm đăng nhập và phân quyền; đo đường chuẩn người làm tay; đo LLM cục bộ so với bộ quy tắc.
> GĐ2 chạy bóng song song quy trình thật ở hai nơi, chỉ đề xuất. GĐ3 mới dùng có người duyệt trong mùa lũ 2027, và dừng nếu có sự cố nghiêm trọng.
> Việc GĐ1 ước lượng khoảng 961 giờ, sức đội 520 đến 780 giờ, nên đội đã xếp sẵn thứ tự cắt: ảnh trước, rồi tuyến tránh ngập, rồi giọng nói. 21 trên 28 tính năng đã có đặc tả, kế hoạch và danh sách việc.

**Chuyển tiếp:** "Xin tóm lại ba điều."

## Slide 10 · Kết luận và cảm ơn (9:00–9:20)

**Người nói:** Người trình bày · **Thời lượng:** 0:20

> Tóm lại: {{TEN_SAN_PHAM}} chạy đầu–cuối OFFLINE, từ tin cầu cứu tới lệnh đã duyệt. Máy đề xuất, người quyết định, mọi quyết định có nhật ký. Và đội công bố số đo kèm đúng điều kiện đo.
> Đội DT38 xin cảm ơn Hội đồng, và xin mời Hội đồng đặt câu hỏi.

**Chuyển tiếp:** Người demo để sẵn Bàn trực trên laptop (vai trò Người chỉ huy) để trả lời bằng màn hình thật: chặn
POL-004 khi đổi sang vai trò Cán bộ trực xã, tin ngoài tỉnh, tải CAP 1.2 (Bảng 4.4 của báo cáo, bước 6 và 7).

## Nhắc khi hỏi đáp

- Câu hỏi và bằng chứng: `../10-hoi-dap-van-dap.md`. Đọc lại mục "Không nói" trước giờ thi.
- Mọi con số phải kèm điều kiện đo: số phát lại luôn kèm "S1, trong mẫu"; số kiểm thử luôn kèm "lần kiểm tích hợp
  cuối 10/12"; chi phí, lộ trình GĐ1 trở đi là [Mục tiêu].
- Không biết thì nói "Phần này đội chưa làm" hoặc "Đội chưa đo", rồi nói phần gần nhất đã có và giai đoạn sẽ làm.

Bản nháp do trợ lý AI soạn từ `09-bao-cao-ngan.md`, `10-hoi-dap-van-dap.md`, báo cáo đầy đủ (`bao-cao/src/`), runbook demo (`08-runbook-demo.md`) và bản nháp slide ở PR #59; đội rà soát và tập trước 12/12.

# Kịch bản nói Vòng Loại HUIT SSIIC 2026 · Đội DT38

- Slide: `SlideVongLoai_DT38.pptx`, dựng lại bằng `python build_slides.py` trong thư mục này. Lời nói của từng slide
  dưới đây được chép vào ghi chú (notes) của slide tương ứng: sửa lời ở tệp này rồi chạy lại script.
- Token tên (`TEN_DE_TAI`, `TEN_SAN_PHAM`, `SV1`…`SV5`, `GVHD`, `LINK_REPO`, viết trong cặp ngoặc nhọn kép) chỉ
  điền trên bản ngoài Git, bằng `build_slides.py --config` (`../HO-SO-NOP.md` mục 3.2). `SV1_GOI`, `SV4_GOI` là tên
  gọi (chữ cuối của họ tên), script tự tách từ `SV1`, `SV4`.
- Số đo có thể đổi sau khi chốt mã (`KT_BACKEND_DAT`, `DUNG_MUC`, `COMMIT`…, cũng trong ngoặc nhọn kép) lấy từ bảng
  `DO` ở đầu `build_slides.py`. Chỉ sửa ở đó: script điền vào slide, ghi chú slide và bản kịch bản đã điền.
- Thời lượng cho phép: 7–10 phút trình bày và demo, sau đó 3–5 phút hỏi đáp. Kịch bản này dài **9:15**, gồm
  **2:00 demo trực tiếp** và hai lần đổi người nói.
- Vai (#40: nhóm trưởng `SV1` và một bạn cùng trình bày). Thứ tự token khớp bìa báo cáo, để bản điền ra đúng tên:
  - **{{SV1}}** nói slide 1–3 và 8–10 (vì sao, đưa vào dùng thế nào), điều phối vấn đáp.
  - **{{SV4}}** nói slide 4–7 (làm thế nào, demo, số đo).
  - **Người demo** (runbook gọi là Người thao tác; đội chốt người, `phan-vai.md` mục 2) ngồi ở laptop demo: chuyển
    màn chiếu, chỉ bấm trong phần demo. Nếu chỉ hai người lên bục thì {{SV1}} làm Người demo ở slide 6 và trở lại
    bục trong lúc {{SV4}} nói slide 7.

## Trước khi chiếu: phải chốt hoặc điền

| Việc | Ai | Cách làm |
|---|---|---|
| Gộp #56 (θ1) trước 16:00 hay không | {{SV1}} | Gộp thì ba số ở slide 7 đổi. PR #59 ghi trước (chưa kiểm): chuyển người 0,143 → 0,169 (13/77), đúng mức 0,519 → 0,494 (38/77), nhật ký 568 → 570 dòng. Số thật lấy ở dòng dưới |
| Số đo trên commit chốt | {{SV4}} | Lấy số pytest, `pnpm test` và `replay-s1.json` từ CI của commit chốt (máy đủ RAM thì chạy `pytest -q` và `cuunan-replay --provider none --json`), sửa `DO` ở đầu `build_slides.py`, chạy lại script. Đang dùng: commit `{{COMMIT}}`, đo {{NGAY_DO}}: {{KT_BACKEND_DAT}} kiểm thử backend đạt, {{KT_BACKEND_XFAIL}} xfail, {{KT_WEB_DAT}} kiểm thử web đạt; đúng mức {{DUNG_MUC}}, chuyển người {{CHUYEN_NGUOI_DEM}}, nhật ký {{NHAT_KY_DONG}} dòng |
| Tên sản phẩm trên đầu trang web demo | Người demo | #60 đã gộp: build web demo với `NEXT_PUBLIC_TEN_SAN_PHAM=<tên đã chốt>` (đặt trong lệnh build, không commit), mở lại và kiểm đầu trang. Không build lại thì đầu trang hiện `[Tên dự án]`: dùng câu ở mục "Tên trên màn demo" (slide 6) |
| Rút mạng thật (runbook mục 2.4) | Người demo, người trực máy | Đạt thì được nói câu ở ghi chú slide 7. Chưa thử thì không nói |
| Kiểm toán socket (698 yêu cầu) trên commit chốt | {{SV4}} | Chạy lại thì sửa số và ngày ở slide 5 và 7. Không chạy thì giữ nhãn "chạy thử 10/12" |
| Người demo, người giữ giờ và video | Cả đội | `phan-vai.md` mục 2 |
| Điền tên, dựng bản nộp, xuất PDF | {{SV1}} | `../HO-SO-NOP.md` mục 3.2 |

## Bảng thời gian

| Slide | Nội dung | Người nói | Thời lượng | Mốc kết thúc |
|---|---|---|---|---|
| 1 | Mở đầu, mã đội | {{SV1}} | 0:25 | 0:25 |
| 2 | Bài toán | {{SV1}} | 0:55 | 1:20 |
| 3 | Hiện trạng, mục tiêu, khoảng trống; nối sang {{SV4}} | {{SV1}} | 0:55 | 2:15 |
| 4 | Giải pháp: AI làm, không làm, không chắc thì hỏi người | {{SV4}} | 1:05 | 3:20 |
| 5 | Kiến trúc và an toàn | {{SV4}} | 0:55 | 4:15 |
| 6 | Demo trực tiếp | {{SV4}} nói, Người demo bấm | 2:00 | 6:15 |
| 7 | Kết quả đo; nối sang {{SV1}} | {{SV4}} | 1:05 | 7:20 |
| 8 | Triển khai thực tế | {{SV1}} | 0:55 | 8:15 |
| 9 | Lộ trình | {{SV1}} | 0:40 | 8:55 |
| 10 | Kết luận, cảm ơn | {{SV1}} | 0:20 | 9:15 |

{{SV1}} nói 4:10, {{SV4}} nói 5:05 (gồm 2:00 demo). Thời lượng từng slide là ước lượng theo số âm tiết, ở tốc độ
khoảng 175 âm tiết mỗi phút: lời ngoài demo, kể cả câu chuyển tiếp, có khoảng 1.290 âm tiết (số đọc thành nhiều âm
tiết chỉ tính một). Nói 170 âm tiết mỗi phút thì cả bài khoảng 9:35, nói 210 thì khoảng 8:10. Chưa bấm giờ thật: lần
tập đầu ghi thời gian từng slide vào bảng này; quá 9:30 thì cắt bớt ở slide 4 và 7.

**Khi trễ giờ.** Hết demo mà đồng hồ đã quá 6:35, hoặc đã phải chuyển sang video dự phòng (luật này áp dụng
tự động), thì ở slide 7 ({{SV4}}), 8 và 9 ({{SV1}}) chỉ nói câu đầu và câu cuối của mỗi slide, vẫn nói câu nối
giữa hai người; tổng vẫn dưới 10:00. Câu đầu của slide 7 là câu "số trong mẫu", không bỏ. Cả hai người tập trọn bài
với đồng hồ bấm giờ ít nhất hai lần trước 12/12, trong đó có một lần giả lập demo hỏng để tập chuyển sang video.

## Slide 1 · Mở đầu (0:00–0:25)

**Người nói:** {{SV1}} · **Thời lượng:** 0:25

> Kính chào Hội đồng. Chúng em là đội DT38, đề tài {{TEN_DE_TAI}}.
> {{TEN_SAN_PHAM}} là bàn trực có AI hỗ trợ cho Ban Chỉ huy Phòng thủ dân sự cấp xã: gom, gộp trùng, xếp ưu tiên và đề xuất điều động yêu cầu cứu nạn.
> AI đề xuất, người chỉ huy quyết định; sản phẩm bổ sung, không thay thế tổng đài 112 và 113.

**Chuyển tiếp:** "Vì sao cấp xã cần một bàn trực như vậy?"

## Slide 2 · Bài toán (0:25–1:20)

**Người nói:** {{SV1}} · **Thời lượng:** 0:55

> Năm 2025, thiên tai làm 484 người chết và mất tích, thiệt hại hơn 104 nghìn tỷ đồng.
> Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm người để lại lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh; có người ngồi trên mái nhà 16 tiếng. Cùng lúc, 75 trên 301 xã, phường mất mạng chuyên dùng.
> Người chịu trách nhiệm là Ban Chỉ huy Phòng thủ dân sự cấp xã, do Chủ tịch UBND xã làm trưởng ban.
> Hôm nay bàn trực đọc từng bình luận, gọi từng số; người thân ở xa báo hộ nên một hộ bị báo nhiều lần.
> Từ 1/7/2025 cả nước còn 3.321 đơn vị cấp xã: mỗi xã rộng hơn, mà người dân vẫn viết tên xã cũ.
> Chỗ tắc không nằm ở kênh nhận tin, mà ở khâu xử lý tin.

**Chuyển tiếp:** "Hôm nay khâu đó làm thế nào, và công cụ đang có làm được tới đâu?"

## Slide 3 · Hiện trạng và khoảng trống (1:20–2:15)

**Người nói:** {{SV1}} · **Thời lượng:** 0:55

> Bên trái: hôm nay và khi có {{TEN_SAN_PHAM}}. Cột hôm nay dựng lại từ báo chí, chưa khảo sát thực địa, nên chỉ so định tính.
> Mục tiêu khi thí điểm, chưa đo: sự vụ P1 có người nhận trong trung vị 10 phút, xếp thiếu P1 không quá 5%, không vi phạm luật chính sách nào.
> Bên phải là các giải pháp đang có; dấu gạch là nguồn không công bố. Chưa công cụ nào làm đủ gộp trùng, kiểm chứng, theo dõi người nhận và bàn giao vào chuỗi chỉ huy. Bản của đội gộp trùng có lý do; kiểm chứng mới làm một phần, qua gọi lại.
> Phạm vi hôm nay: lũ, một tỉnh Đắk Lắk; tin vào qua cổng web và trình phát lại, còn Zalo, SMS mới là thiết kế.
> Từng thành phần không mới; điểm mới là cách ghép chúng cho bàn trực xã.

**Chuyển tiếp ({{SV1_GOI}} → {{SV4_GOI}}):** "Cách ghép đó là một đường ống sáu bước. Phần này xin mời bạn {{SV4_GOI}}."

## Slide 4 · Giải pháp (2:15–3:20)

**Người nói:** {{SV4}} · **Thời lượng:** 1:05

> Phần AI đặt ở chỗ con người chậm nhất: đọc và gom tin. Mỗi tin đi qua sáu bước; nhãn dưới mỗi bước là loại việc AI làm.
> AI làm: che số điện thoại ngay khi nhận; đọc tin tiếng Việt tự do, kể cả không dấu, teencode, tên xã trước sắp xếp năm 2025; gộp các tin cùng một hộ, kèm lý do đọc được.
> AI không làm: không tự quyết mức, không tự phân đội. Chỉ cần một luật tính mạng khớp là P1; trong cùng mức, xếp theo điểm U sáu tiêu chí, trọng số còn minh họa. Không để mô hình ngôn ngữ xếp mức, vì một nghiên cứu năm 2024 cho thấy LLM áp phân loại START chỉ đúng 63,9%. Đường LLM đã có trong mã nhưng chưa đo, nên hôm nay không bật.
> Không chắc thì hỏi người: tin bất định chuyển cho cán bộ trực. Máy luôn dừng ở hai chỗ: cán bộ trực duyệt mức, người chỉ huy duyệt từng lệnh.

**Chuyển tiếp:** "Để máy chỉ đề xuất mà không tự làm, an toàn phải được viết thành mã."

## Slide 5 · Kiến trúc và an toàn (3:20–4:15)

**Người nói:** {{SV4}} · **Thời lượng:** 0:55

> Tin vào từ trình phát lại và cổng người dân; Zalo, SMS, tổng đài là GĐ1. Backend Python, FastAPI; ba đồ thị LangGraph điều phối các bước trên một máy trạng thái 16 trạng thái.
> Bảy luật chính sách kiểm mọi hành động có hệ quả: cho phép, hỏi người, hoặc chặn. POL-001: chỉ người mới hạ được P1, phải ghi lý do. POL-004: chỉ người chỉ huy được giao nhiệm vụ.
> Mọi quyết định vào nhật ký chỉ ghi thêm, nối chuỗi băm: sửa một dòng giữa chuỗi là phép kiểm báo gãy.
> Toàn bộ chạy trên một máy, kể cả nền bản đồ, vì lúc lũ mạng thường mất trước tiên: lần chạy thử 10/12 ghi 0 kết nối ra ngoài máy qua 698 yêu cầu API.
> Giới hạn: bản hôm nay chưa có đăng nhập; vai trò chọn trên giao diện, backend kiểm quyền theo vai trò đó. Đăng nhập làm ở GĐ1.

**Ghi chú cho người nói:** nhật ký phát hiện sửa hay xóa một dòng ở giữa chuỗi; cắt đuôi chuỗi thì chưa phát hiện
được vì băm cuối chưa neo ra ngoài (hỏi đáp câu 16). Bị hỏi thì nói đúng như vậy. Lần chạy thử 10/12 máy vẫn nối
mạng, chỉ đặt chế độ OFFLINE; không nói "đã rút mạng" khi chưa làm runbook mục 2.4.

**Chuyển tiếp:** "Bây giờ mời Hội đồng xem sản phẩm chạy thật." (Người demo chuyển màn chiếu sang laptop.)

## Slide 6 · Demo trực tiếp (4:15–6:15)

**Người nói:** {{SV4}} nói, Người demo bấm · **Thời lượng:** 2:00, theo runbook mục 4.2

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
lại, để phần chiếu còn khoảng 2:01; {{SV4}} nói:

> [Chuyển sang video] Máy demo đang trục trặc. Để giữ đúng thời gian của Hội đồng, đội chuyển sang video dự phòng dài 2 phút 07 giây, quay tự động ngày 10/12 trên cùng đường demo, cũng OFFLINE và chỉ bộ quy tắc. Nếu máy chạy lại, đội xin mời thầy cô tự gõ tin trong phần hỏi đáp.

Nói kèm video theo mốc trong `demo-assets/video/README.txt`: 00:06 phát 77 tin · 00:10 Bàn trực, P1 lên đầu · 00:43
sự vụ P1, luật đã khớp · 00:56 Cổng người dân, tin không dấu tên xã cũ · 01:01 ra P1 ở xã mới Hòa Mỹ · 01:07 tin ngoài
địa bàn chờ người duyệt · 01:17 Điều động, chỉ huy phê duyệt 23 lệnh · 01:30 hết đội thì phương án không có lệnh ·
01:40 Hiện trường · 01:50 Báo cáo, CAP 1.2, chuỗi băm hợp lệ. Trường hợp xấu nhất (30 giây thử phục hồi và 2:01
video) vượt khung demo khoảng 31 giây: luật "Khi trễ giờ" tự áp dụng cho slide 7 ({{SV4}}), 8 và 9 ({{SV1}}).

**Tên trên màn demo.** Hai ảnh trên slide 6 là vùng cắt (chi tiết một sự vụ P1, khung Điều động), không có đầu
trang. Đầu trang web demo hiện tên sản phẩm chỉ khi web được build với `NEXT_PUBLIC_TEN_SAN_PHAM` (#60); build không có
biến này thì hiện `[Tên dự án]`. Video dự phòng quay ngày 10/12, trước #60, nên đầu trang trong video là `[Tên dự án]`
và dòng "Danh tính demo — GĐ1 thay bằng đăng nhập". Bị hỏi thì nói: "Video quay trước khi đội đặt tên lên giao diện;
tên được đặt lúc build, mã vẫn giữ chỗ trống."

**Chuyển tiếp:** (Người demo chuyển màn chiếu về slide.) "Vừa rồi là chạy thử; còn đây là số đo, kèm điều kiện đo."

## Slide 7 · Kết quả đo (6:15–7:20)

**Người nói:** {{SV4}} · **Thời lượng:** 1:05

> Số đo trên kịch bản S1, 77 tin tổng hợp, OFFLINE, chỉ bộ quy tắc, và đây là số trong mẫu: nhãn do AI đề xuất, chưa có người rà độc lập, quy tắc được chỉnh trên chính tập này.
> Recall P1 bằng 1,0 trên 22 tin P1 thuộc 14 sự vụ: trên S1 không sót P1 nào. Đổi lại hệ thống báo dư: precision P1 theo tin 0,55, theo sự vụ 0,667. Đó là lựa chọn có chủ ý, vì sót một người là lỗi không sửa được.
> Đúng mức {{DUNG_MUC}}, tính cả ca chờ người là sai; {{CHUYEN_NGUOI_DEM}} tin được chuyển cho người duyệt. Gộp trùng ít gộp nhầm, 23 trên 24 cặp đúng, nhưng chỉ tìm được 23 trên 39 cặp; đây là việc ưu tiên tiếp theo.
> Bên phải: {{KT_BACKEND_DAT}} kiểm thử backend và {{KT_WEB_DAT}} kiểm thử web đạt. Đợt dò 139 tin tìm ra 9 lỗi an toàn, đã sửa cả 9; đây là kiểm hồi quy.
> Đội chưa so với làm tay; việc đó đo ở GĐ1.

**Ghi chú cho người nói:** bị hỏi về {{KT_BACKEND_XFAIL}} ca xfail thì nói: đó là kiểm thử viết trước cho việc chưa
làm (cờ "có thể trùng" của gộp trùng, F09), đánh `strict` nên khi làm xong sẽ phải bỏ dấu. Đợt dò 139 tin tìm ra
tổng cộng 14 vấn đề (9 an toàn, 1 gây khó xử, 4 nhỏ), đã sửa 12, gồm cả 9 vấn đề an toàn; còn 4 tin lệch cấp vị trí
(thôn hay xã) và 1 tin dài 2.223 ký tự bị từ chối vì quá giới hạn 2.000 ký tự (hỏi đáp câu 39). Nếu tối 11/12 đội đã
thử rút mạng thật theo runbook mục 2.4 và đạt, được nói thêm một câu "tối 11/12 đội đã rút mạng thật và demo vẫn
chạy". Chưa làm thì không nói.

**Chuyển tiếp ({{SV4_GOI}} → {{SV1_GOI}}):** "Từ bản chạy trên một laptop tới một xã thật cần những gì, xin mời bạn {{SV1_GOI}}."

## Slide 8 · Triển khai thực tế (7:20–8:15)

**Người nói:** {{SV1}} · **Thời lượng:** 0:55

> Theo thiết kế có ba chế độ: có mạng, mạng yếu, OFFLINE. Bản demo chạy OFFLINE, là nguyên mẫu của nút biên cấp xã có bộ lưu điện và router 4G. Đồng bộ xã với tỉnh mới là thiết kế.
> Chi phí là ước tính: khoảng 160 đồng mỗi yêu cầu với cấu hình lai có LLM, 80 đến 140 triệu đồng một năm thí điểm ở một tỉnh, chưa gồm nhân sự, thiết bị nút biên và kiểm thử xâm nhập.
> Về pháp lý, Luật Trí tuệ nhân tạo không cho AI thay thẩm quyền quyết định, nên máy chỉ đề xuất. Luật Bảo vệ dữ liệu cá nhân cho xử lý dữ liệu để cứu người khi cấp bách, nhưng buộc đánh giá tác động; đội sẽ lập DPIA trước thí điểm.
> Đội chưa có đơn vị sử dụng và chưa phỏng vấn cán bộ xã; việc này nằm trong GĐ1.

**Chuyển tiếp:** "Vì vậy lộ trình của đội có cổng kiểm ở từng bước."

## Slide 9 · Lộ trình (8:15–8:55)

**Người nói:** {{SV1}} · **Thời lượng:** 0:40

> GĐ0 là bản hôm nay; từ GĐ1 trở đi là mục tiêu. GĐ1, tới Chung kết 8/1/2027: tập giữ riêng S2 trên 300 tin, hai người gán nhãn; đăng nhập và phân quyền; đo đường chuẩn người làm tay; đo LLM cục bộ so với bộ quy tắc.
> GĐ2 chạy bóng song song quy trình thật ở hai nơi, chỉ đề xuất. GĐ3 mới dùng có người duyệt trong mùa lũ 2027, và dừng nếu có sự cố nghiêm trọng.
> Việc GĐ1 ước lượng nhiều hơn sức đội, nên đội đã xếp sẵn thứ tự cắt. Cả 28 tính năng lõi đã có đặc tả, kế hoạch và danh sách việc, đang chờ gộp.

**Chuyển tiếp:** "Xin tóm lại ba điều."

## Slide 10 · Kết luận và cảm ơn (8:55–9:15)

**Người nói:** {{SV1}} · **Thời lượng:** 0:20

> Tóm lại: {{TEN_SAN_PHAM}} chạy đầu–cuối OFFLINE, từ tin cầu cứu tới lệnh đã duyệt. Máy đề xuất, người quyết định, mọi quyết định có nhật ký. Và đội công bố số đo kèm đúng điều kiện đo.
> Đội DT38 xin cảm ơn Hội đồng, và xin mời Hội đồng đặt câu hỏi.

**Chuyển tiếp:** Người demo để sẵn Bàn trực trên laptop (vai trò Người chỉ huy) để trả lời bằng màn hình thật: chặn
POL-004 khi đổi sang vai trò Cán bộ trực xã, tin ngoài tỉnh, tải CAP 1.2 (Bảng 4.4 của báo cáo, bước 6 và 7).

## Nhắc khi hỏi đáp

- Câu hỏi và bằng chứng: `../10-hoi-dap-van-dap.md`. Đọc lại mục "Không nói" trước giờ thi.
- {{SV1}} nhắc lại câu hỏi trong một câu rồi mời người trả lời theo bảng `phan-vai.md` mục 3.6: {{SV1}} trả lời câu
  về bài toán, người dùng, pháp lý, chi phí, kiến trúc và nhật ký; {{SV4}} trả lời câu về AI, số đo, demo, kiểm thử.
- Mọi con số phải kèm điều kiện đo: số phát lại luôn kèm "S1, trong mẫu"; precision P1 luôn nói đủ "theo tin 0,55,
  theo sự vụ 0,667"; số kiểm thử luôn kèm "trên commit {{COMMIT}}, đo {{NGAY_DO}}"; chi phí, lộ trình GĐ1 trở đi
  là [Mục tiêu].
- Không biết thì nói "Phần này đội chưa làm" hoặc "Đội chưa đo", rồi nói phần gần nhất đã có và giai đoạn sẽ làm.

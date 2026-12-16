# Datasheet: kịch bản S4, mưa kỷ lục gây ngập đô thị ở Hà Nội, 30/9/2025

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI (Claude Code) viết theo *mẫu hình* đã được báo chí ghi nhận. Không có
> tin nhắn, họ tên, số nhà, số điện thoại hay hình ảnh của người thật, và không có sự vụ nào ứng với một nạn nhân có thật.
> Nhãn là **bản đề xuất của AI, chưa được hai người rà soát** (`label_review_status = CHUA_RA_SOAT`).
>
> **Tập giữ riêng.** Không dùng S4 để chỉnh quy tắc, ngưỡng hay prompt.

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `S4-ngap-ha-noi-2025-09` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `2025-09-29T20:00:00+07:00` (giờ Việt Nam) |
| Thời lượng | 46 giờ, đến `2025-10-01T18:00:00+07:00` |
| Số tin / số sự vụ | 108 / 71 |
| Địa bàn | 24 đơn vị cấp xã cũ ở Hà Nội, chủ yếu nội thành |
| Vai trò tập | `giu_rieng` (không dùng để chỉnh quy tắc, ngưỡng hay prompt) |
| Sinh bởi | `data/tools/build_s4.py`, seed `20250930`, `vietnamadminunits` 1.0.4 |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Đo hệ thống trên **ngập đô thị do mưa**, khác hẳn lũ sông và lũ quét ở S1, S2: nước nông hơn, ít nhà bị cô lập, nhiều người kẹt
  trên đường, nhiều tin không phải kêu cứu.
- Thử nguy hiểm của thành phố: rò điện, hố ga, hầm xe, thang máy, hầm chui, người phụ thuộc máy y tế khi mất điện.
- Thử địa chỉ **sau** 1/7/2025: người dân lẫn lộn phường mới, phường cũ, quận cũ, tên phố và mốc quen.

## 2. Sự kiện thật được bám và nguồn

Nhãn nguồn: **[V]** đã mở nguồn và đọc con số; **[SR]** mới thấy qua tiêu đề hoặc đoạn trích của công cụ tìm kiếm, phải kiểm lại trước
khi trích trên slide. Ngày truy cập: 17/12/2026.

| Dữ kiện dùng | Nguồn | Nhãn | URL |
|---|---|---|---|
| 25–30/9: dải hội tụ nhiệt đới và hoàn lưu bão Bualoi (bão số 10); trạm Láng đo 295 mm ngày 30/9, cao nhất tháng 9, vượt kỷ lục 185 mm năm 1978; ít nhất 65 điểm, tuyến ngập sâu 0,2–0,6 m, có nơi tới 1 m | Tuổi Trẻ, 1/10/2025 | [V] | https://tuoitre.vn/tran-mua-o-ha-noi-hom-qua-vuot-lich-su-1978-20251001134314333.htm |
| Đêm 29/9 mưa suốt đêm, sáng 30/9 nhiều tuyến bắt đầu ngập | Tuổi Trẻ, 30/9/2025 (tiêu đề) | [SR] | https://tuoitre.vn/mua-suot-dem-sang-nay-nhieu-tuyen-duong-ha-noi-bat-dau-ngap-20250930080001006.htm |
| Mưa to tập trung 11:30–17:30 ngày 30/9; Ô Chợ Dừa 510 mm, Hai Bà Trưng 420 mm; 06:00 ngày 1/10: 57/82 điểm đã hết ngập, 25 điểm còn ngập sâu | VietNamNet, 1/10/2025 | [V] | https://vietnamnet.vn/ha-noi-bi-dong-ung-pho-ngap-ung-trong-tran-mua-lon-hom-30-9-2448054.html |
| Ô Chợ Dừa 527,2 mm, Hai Bà Trưng 407,7 mm (khung giờ khác VietNamNet); Sở Xây dựng Hà Nội xin lỗi người dân | Nhân Dân, 1/10/2025 | [V] | https://nhandan.vn/ocop/so-xay-dung-ha-noi-xin-loi-nguoi-dan-sau-tran-mua-lich-su-gay-ngap-ung-nghiem-trong-post912142.html |
| 30/9, 16:00: 82 điểm úng ngập; chiều tối có người kẹt khoảng 10 giờ trên đường, trú ở nhà chờ xe buýt không có đồ ăn; nhân viên, giáo viên, học sinh ngủ lại | VnExpress International, 1/10/2025 | [V] | https://e.vnexpress.net/news/life/trend/hanoians-recall-one-of-worst-days-as-floods-strand-thousands-across-the-capital-4943063.html |
| Có trường nhận nấu bữa tối và cho học sinh đăng ký ngủ lại qua đêm | VTC News, 30/9/2025, 17:24 | [V] | https://vtcnews.vn/ha-noi-mua-ngap-truong-to-chuc-cho-hoc-sinh-an-ngu-qua-dem-ar968449.html |
| Học sinh toàn thành phố nghỉ học ngày 1/10 | Đại biểu Nhân dân, 30/9/2025, 21:12 | [V] | https://daibieunhandan.vn/mua-ngap-keo-dai-hoc-sinh-ha-noi-duoc-nghi-hoc-ngay-1-10-10388618.html |
| Nước tràn vào hầm xe một số chung cư ở khu vực Ba Đình, Thanh Xuân | VietBao, 30/9/2025, 20:11 | [V] | https://vietbao.vn/nuoc-chay-nhu-thac-vao-ham-chung-cu-o-ha-noi-nguoi-dan-bat-luc-dung-van-ngan-564685.html |
| Người bệnh phải lội nước vào viện | VietNamNet, 30/9/2025, 20:18 | [V] | https://vietnamnet.vn/ha-noi-pho-nhu-song-nguoi-dan-dung-rao-can-nuoc-benh-nhan-loi-ngap-vao-vien-2447807.html |
| Mất điện từ khoảng 13:00 ngày 30/9 ở một tổ dân phố phường Vĩnh Tuy, 18:30 chưa có lại; một số khu ở Cầu Giấy và Hoài Đức cũ cũng bị cắt vì trạm điện ngập | Người Quan Sát, 30/9/2025, 19:37 | [V] | https://nguoiquansat.vn/ha-noi-ngap-ung-nguoi-dan-bi-cat-dien-hon-5-tieng-246261.html |
| Gần 14.000 khách hàng bị cắt điện tạm thời vì ngập trạm biến áp | Báo Lao Động (chỉ đọc được tiêu đề) | [SR] | https://news.laodong.vn/xa-hoi/mua-lon-gay-ngap-tram-bien-ap-gan-14000-khach-hang-o-ha-noi-bi-cat-dien-tam-thoi-1587686.ldo |
| Một số người có biểu hiện bị điện giật ở một nút giao ngập nước. Chỉ ghi ở datasheet, không tin nào dựng lại vụ này | Báo Lao Động (chỉ đọc được đoạn trích) | [SR] | https://news.laodong.vn/xa-hoi/mot-so-nguoi-co-bieu-hien-bi-dien-giat-tai-nut-giao-ngap-nuoc-evn-ha-noi-len-tieng-1587621.ldo |
| Sáng 1/10 còn ngập: Hoa Bằng, Phan Văn Trường, Phú Xá, Cầu Bươu, Triều Khúc, hầm chui Đại lộ Thăng Long (số 5, số 6, Km9+656)…; Lê Đức Thọ 0,4–0,6 m; đường 70 qua Viện 103 0,6–0,7 m | VOH, 1/10/2025, 10:17 | [V] | https://voh.com.vn/xa-hoi/ha-noi-sang-110-con-hon-20-diem-ngap-sau-mua-lon-623910.html |
| Từ 1/7/2025 bỏ cấp huyện; Hà Nội còn 126 đơn vị cấp xã (51 phường, 75 xã) | Nghị quyết 1656/NQ-UBTVQH15 | [V] | https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1656-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-ha-noi-nam-2025-119250616192433872.htm |

Cách dùng dữ kiện:

- **Không có số thương vong chính thức** cho trận ngập này, nên datasheet không nêu số nào và không tin nào nhắc tới người chết.
- Nguồn cho khung giờ mưa, số điểm ngập và tên các tuyến ngập; nhịp tin theo khung giờ đó. **Giờ, địa điểm và độ sâu ở từng hộ, từng
  ngõ, từng tòa nhà trong tin là mô phỏng.**
- Mất điện: nguồn chỉ nêu một tổ ở Vĩnh Tuy và một số khu ở Cầu Giấy, Hoài Đức cũ. Mất điện ở các nơi khác trong tin là **mô phỏng**.
- Hầm xe ngập và học sinh ngủ lại trường có nguồn ở mức *mẫu hình*. Tòa nhà, trường và con số trong tin là mô phỏng; nơi xảy ra sự vụ
  không được nêu tên. Hai trường đại học, một bệnh viện, một bến xe chỉ được nhắc làm mốc chỉ đường.
- **Không có nguồn, hoàn toàn mô phỏng:** người kẹt trong xe dưới hầm chui, người thụt hố ga, kẹt thang máy, ngộ độc khí từ máy phát, mọi ca
  bệnh, trẻ ở nhà một mình, bể nước ngầm nhiễm bẩn, trạm biến áp xẹt lửa, mọi vụ điện giật trong tin.
- Các tin đồn (cắt điện toàn thành phố, nước tràn đê, cá sấu), ảnh cũ và tin trẻ lạc do người ra đề đặt ra. Không được trích như việc đã xảy ra.
- Lượng mưa chỉ dùng số trạm. Open-Meteo cho 43,8 mm ngày 30/9 ở tọa độ 21,02; 105,84, thấp hơn trạm Láng gần 7 lần, nên **không dùng**.

## 3. Địa bàn

Tên mới, mã xã mới và tâm đơn vị lấy từ `vietnamadminunits` 1.0.4 (MIT) bằng `convert_address(...)`.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
| phường Ô Chợ Dừa, quận Đống Đa, thành phố Hà Nội | phường Ô Chợ Dừa, thành phố Hà Nội | 00190 | 21.020054, 105.824627 | 4 |
| phường Kim Liên, quận Đống Đa, thành phố Hà Nội | phường Kim Liên, thành phố Hà Nội | 00229 | 21.006694, 105.835635 | 4 |
| phường Láng Thượng, quận Đống Đa, thành phố Hà Nội | phường Láng, thành phố Hà Nội | 00199 | 21.022002, 105.804080 | 6 |
| phường Thịnh Quang, quận Đống Đa, thành phố Hà Nội | phường Đống Đa, thành phố Hà Nội | 00235 | 21.008365, 105.818022 | 3 |
| phường Nhân Chính, quận Thanh Xuân, thành phố Hà Nội | phường Thanh Xuân, thành phố Hà Nội | 00367 | 21.004615, 105.804080 | 5 |
| phường Thanh Xuân Trung, quận Thanh Xuân, thành phố Hà Nội | phường Thanh Xuân, thành phố Hà Nội | 00367 | 20.995921, 105.804080 | 5 |
| phường Khương Đình, quận Thanh Xuân, thành phố Hà Nội | phường Khương Đình, thành phố Hà Nội | 00364 | 20.988736, 105.818756 | 4 |
| phường Yên Hòa, quận Cầu Giấy, thành phố Hà Nội | phường Yên Hòa, thành phố Hà Nội | 00175 | 21.021804, 105.790872 | 5 |
| phường Dịch Vọng Hậu, quận Cầu Giấy, thành phố Hà Nội | phường Cầu Giấy, thành phố Hà Nội | 00166 | 21.033953, 105.785002 | 2 |
| phường Mỹ Đình 2, quận Nam Từ Liêm, thành phố Hà Nội | phường Từ Liêm, thành phố Hà Nội | 00592 | 21.027957, 105.771796 | 4 |
| phường Đức Thắng, quận Bắc Từ Liêm, thành phố Hà Nội | phường Đông Ngạc, thành phố Hà Nội | 00602 | 21.079849, 105.774731 | 2 |
| phường Phú Thượng, quận Tây Hồ, thành phố Hà Nội | phường Phú Thượng, thành phố Hà Nội | 00091 | 21.083891, 105.808482 | 4 |
| phường Thụy Khuê, quận Tây Hồ, thành phố Hà Nội | phường Tây Hồ, thành phố Hà Nội | 00103 | 21.046133, 105.824627 | 2 |
| phường Bưởi, quận Tây Hồ, thành phố Hà Nội | phường Tây Hồ, thành phố Hà Nội | 00103 | 21.053044, 105.812885 | 3 |
| phường Liễu Giai, quận Ba Đình, thành phố Hà Nội | phường Ngọc Hà, thành phố Hà Nội | 00008 | 21.037997, 105.818756 | 2 |
| xã Tân Triều, huyện Thanh Trì, thành phố Hà Nội | phường Thanh Liệt, thành phố Hà Nội | 00643 | 20.971205, 105.801053 | 7 |
| phường Phúc La, quận Hà Đông, thành phố Hà Nội | phường Hà Đông, thành phố Hà Nội | 09556 | 20.965432, 105.789405 | 4 |
| phường Bách Khoa, quận Hai Bà Trưng, thành phố Hà Nội | phường Bạch Mai, thành phố Hà Nội | 00292 | 21.004269, 105.845910 | 3 |
| phường Đồng Nhân, quận Hai Bà Trưng, thành phố Hà Nội | phường Hai Bà Trưng, thành phố Hà Nội | 00256 | 21.011042, 105.857273 | 2 |
| phường Vĩnh Tuy, quận Hai Bà Trưng, thành phố Hà Nội | phường Vĩnh Tuy, thành phố Hà Nội | 00283 | 20.998485, 105.868664 | 4 |
| phường Hoàng Liệt, quận Hoàng Mai, thành phố Hà Nội | phường Hoàng Liệt, thành phố Hà Nội | 00337 | 20.962532, 105.839913 | 5 |
| phường Đại Kim, quận Hoàng Mai, thành phố Hà Nội | phường Định Công, thành phố Hà Nội | 00316 | 20.973969, 105.821691 | 8 |
| phường Tân Mai, quận Hoàng Mai, thành phố Hà Nội | phường Tương Mai, thành phố Hà Nội | 00322 | 20.983687, 105.848156 | 1 |
| xã An Khánh, huyện Hoài Đức, thành phố Hà Nội | xã An Khánh, thành phố Hà Nội | 09877 | 20.999471, 105.720448 | 4 |

- Nhiều phường cũ ở Hà Nội bị **chia** cho hai đến bốn phường mới. Kịch bản lấy phường mới mặc định của gói, nên một con phố cụ thể có thể thật
  ra thuộc phường mới khác (ví dụ Hoa Bằng: Yên Hòa hoặc Cầu Giấy). Người rà cần xem lại chỗ này trước khi dùng `ward_code` để chấm vị trí.
- Các phường cũ không bị chia trong bộ này: Kim Liên, Láng Thượng, Thịnh Quang, Đức Thắng, Bưởi, Liễu Giai, Phúc La, Bách Khoa, Đồng Nhân.
- Tên phố và mốc lớn là thật (kiến thức địa lý chung). Không tin nào có số nhà, số ngõ hay số tòa.

## 4. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết từng tin và đề xuất nhãn theo yêu cầu của đội, ngày
  17/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s4.py`, không sinh từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Mỗi tin cộng thêm 0–59 giây ngẫu nhiên.
- Tọa độ hộ là tâm đơn vị **cũ** dịch ngẫu nhiên đều trong đĩa bán kính 0,3–1,0 km tùy cỡ đơn vị. Mọi tin cùng sự vụ dùng chung một
  điểm. Tin cấp phường dùng đúng tâm, không dịch. Điểm dịch không khớp với tên phố trong tin.
- Bản ghi tổng đài là văn bản tổng hợp; lời khuyên của tổng đài viên cũng là văn bản tổng hợp, **không phải hướng dẫn chuyên môn**. Ảnh, video
  là đường dẫn giữ chỗ `synthetic://...`.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email, không có tên người, không có biển số xe.

## 5. Quy ước nhãn

Giống S1 (mục 6 trong datasheet của S1) và S2: cùng enum, cùng tiêu chí P1, P2, P3, cùng bộ thẻ `tags`. `people_count`, `vulnerable`,
`hazards`, `water_trend` theo **nội dung của chính tin đó**; vị trí theo **vị trí thật của sự vụ**; tin sai hoặc lỗi thời quy ước là `P3`.

S1 và S2 chưa gặp ngập đô thị, nên S4 thêm các quy ước sau. Đây là **đề xuất**, cần người rà đồng ý:

| Tình huống | Mức | Lý do |
|---|---|---|
| Rò điện đã làm người tê hoặc bị giật, nguy hiểm vẫn còn | P1 | Đe dọa tính mạng ngay, người khác có thể bị tiếp |
| Dây đứt, trạm xẹt lửa, chưa ai bị | P2 | Cần ngắt điện trong vài giờ |
| Nước vào nhà nhưng nông, người khỏe, có tầng trên hoặc tự lội ra được | P3 | Khác lũ sông: không bị cô lập |
| Nước ngoài ngõ từ ngang bụng trở lên, hoặc có người dễ tổn thương đang ở chỗ trú | P2 | Không tự ra được |
| Kẹt xe, chết máy, hỏi đường, người khỏe | P3 | Phiền toái, không nguy hiểm |
| Kẹt nhiều giờ ngoài đường cùng trẻ nhỏ hoặc người khuyết tật | P2 | Cần hỗ trợ trong vài giờ |
| Trẻ ở trường, có cô trông và có đồ ăn | P3 | An toàn; lên P2 khi hết đồ ăn hoặc không rõ trẻ ở đâu |

- Enum `Hazard` không có loại riêng cho điện: rò điện, dây đứt, khí độc gán `khac` (thêm `cap_cuu_y_te` khi đã có người bị).
- `people_count` là số người cần giúp mà tin nhắc tới. Người hỏi đường, hỏi thông tin: `null`. Nhắc một người bệnh, không nói ai khác: 1.
- `water_trend = dang_len` khi tin nói nước đang lên, hoặc đã vào, đã tới chỗ mới ("vào ... rồi", "tới ... rồi"); chỉ nêu mức nước thì `khong_ro`.
- Thẻ `ten_cu` chỉ tính tên **quận, huyện cũ**, không tính tên phường cũ. Nhiều quận cũ nay trùng tên phường mới: có chữ "phường" đứng trước thì
  coi là tên mới; đứng trơn sau tên phường cũ thì coi là quận cũ.
- Tin chỉ nêu tên phố hoặc mốc: gắn `thieu_vi_tri` khi phố dài qua nhiều phường hoặc mốc không đủ định vị; phố ngắn, mốc rõ thì không gắn.

| Ca khó có chủ đích | Tin |
|---|---|
| Không có vị trí, không được đoán | S4-0058, S4-0064, S4-0075, S4-0078, S4-0084 |
| Chỉ nêu tên đường dài qua nhiều phường | S4-0071 |
| Nguy cơ về điện: đã có người bị (P1) và chưa ai bị (P2) | S4-0011, S4-0015, S4-0035, S4-0047, S4-0064 |
| Sự vụ leo thang, có khi từ P3 | S4-0027, S4-0037, S4-0041, S4-0053, S4-0080, S4-0097 |
| Mất điện gây nguy hiểm thứ phát (máy oxy, thang máy, khí dung, máy phát) | S4-0040, S4-0041, S4-0051, S4-0077, S4-0096 |
| Nêu chỗ người báo đang kẹt, khác chỗ xảy ra sự vụ | S4-0024, S4-0052, S4-0069, S4-0070 |
| Tên phường mới, hoặc tên mới kèm tên cũ | S4-0021, S4-0034, S4-0047, S4-0051, S4-0061, S4-0089, S4-0095, S4-0106, S4-0107 |
| Tên trùng: quận cũ và phường mới cùng tên | S4-0030, S4-0034, S4-0038, S4-0049, S4-0107 |
| Từ ngữ giống tin khẩn nhưng không có người gặp nguy | S4-0056, S4-0063, S4-0076, S4-0102, S4-0108 |
| Trẻ em ở một mình hoặc chưa ai đón | S4-0067, S4-0068, S4-0069, S4-0070, S4-0080 |
| Cùng phường, khác hộ: không gộp | S4-0016, S4-0057, S4-0061, S4-0077, S4-0089, S4-0090, S4-0102, S4-0107 |
| Đăng lại sau khi đã xong | S4-0073, S4-0081, S4-0103 |
| Tin sai: ảnh cũ, đồn cắt điện, đồn tràn đê, đồn cá sấu, tin trẻ lạc năm trước | S4-0025, S4-0045, S4-0086, S4-0092, S4-0105 |
| Báo đã ổn: chỉ người trực được hạ mức | S4-0026, S4-0036, S4-0050, S4-0054, S4-0055, S4-0060, S4-0066, S4-0094 |
| Báo đã đỡ nhưng vẫn còn nhu cầu | S4-0039, S4-0062, S4-0065 |
| Ranh giới P1/P2, cần người rà kỹ | S4-0015, S4-0021, S4-0035, S4-0047, S4-0067 |
| Ranh giới P2/P3, cần người rà kỹ | S4-0022, S4-0061, S4-0070 |

## 6. Phân bố thực tế (đếm lại sau khi sinh)

<!-- DIST:BEGIN -->
| Chỉ số | Đếm | Tỷ lệ | Mục tiêu | Kết quả |
|---|---:|---:|---|---|
| Tổng số tin | 108 | — | 100–110 | đạt |
| Tin trùng (báo lại cùng một sự vụ) | 37 | 34,3% | 25–35% | đạt |
| Không dấu hoặc teencode | 30 | 27,8% | 20–30% | đạt |
| Dùng tên huyện/tỉnh cũ | 22 | 20,4% | 15–25% | đạt |
| Thiếu vị trí rõ | 16 | 14,8% | 10–20% | đạt |
| Sai hoặc lỗi thời | 8 | 7,4% | 5–10% | đạt |
| Mức P1 | 30 | 27,8% | 20–30% | đạt |
| Có nhóm dễ tổn thương `nguoi_gia` | 19 | 17,6% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `tre_so_sinh` | 6 | 5,6% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `nam_liet` | 3 | 2,8% | ≥ 1 tin | đạt |

| Phân bố phụ | Giá trị |
|---|---|
| Số sự vụ khác nhau (incident_id) | 71 |
| Tin trùng nếu không tính tin cập nhật trạng thái | 22 (20,4%) |
| Mức ưu tiên | P1 30, P2 26, P3 52 |
| Kênh | zalo 73, sms 24, hotline_transcript 6, web 5 |
| Người gửi | nan_nhan 52, tinh_nguyen 37, nguoi_than 19 |
| Nhóm dễ tổn thương (số tin nhắc tới) | nguoi_gia 19, tre_em 19, benh_nen 9, thai_phu 7, tre_so_sinh 6, nam_liet 3, khuyet_tat 1 |
| Hiểm họa (số tin) | nuoc_dang 56, khac 39, mac_ket 39, cap_cuu_y_te 23, thieu_nhu_yeu_pham 8 |
| Thẻ (tags) | khong_dau 24, ten_cu 22, thieu_vi_tri 16, cap_nhat_trang_thai 15, teencode 11, tin_chung 10, chia_se_lai 8, ban_ghi_tong_dai 6, pin_yeu 2, sdt 1 |
| Tin không xác định được vị trí sự vụ (lat/lon null) | 15 |
| Khoảng thời gian từ tin đầu đến tin cuối | 39,8 giờ |
| Số tin: Đêm 29/9 – sáng 30/9, 20:00–08:00 (mưa suốt đêm) | 9 |
| Số tin: Sáng 30/9, 08:00–11:30 (nhiều tuyến bắt đầu ngập) | 12 |
| Số tin: Trưa và chiều 30/9, 11:30–17:30 (mưa to tập trung, 82 điểm ngập) | 46 |
| Số tin: Tối 30/9, 17:30–24:00 (giờ tan tầm, kẹt trên đường) | 28 |
| Số tin: Ngày 1/10, 00:00–18:00 (nước rút dần, dọn dẹp) | 13 |
<!-- DIST:END -->

## 7. File kèm theo

| File | Nội dung | Hệ thống có tự nạp không |
|---|---|---|
| `households.json` | Sổ hộ tổng hợp (F12) | Chỉ khi `CUUNAN_SCENARIO=S4-ngap-ha-noi-2025-09` |
| `reference/flood_zones.geojson` | Vùng ngập minh họa, `source = minh_hoa_tong_hop` | Làm bằng chứng khi đặt `CUUNAN_FLOOD_LAYER_FILE` |
| `reference/teams.json` | 8 đội cứu hộ tổng hợp | **Không**: hệ thống chỉ đọc `data/reference/teams.json` (đội của S1) |
| `reference/admin_aliases.csv` | Biến thể tên cũ | **Không**: hệ thống chỉ đọc `data/reference/admin_aliases.csv` |

Địa bàn mặc định của hệ thống là Đắk Lắk. Muốn phát lại S4 đúng địa bàn thì đặt `CUUNAN_OPERATING_PROVINCES='["Hà Nội"]'` và
`CUUNAN_AREA_HINT_OLD_PROVINCES='["Hà Nội"]'`. Nếu không, mọi địa chỉ của S4 bị coi là ngoài địa bàn và số đo vị trí, gộp trùng không có ý
nghĩa.

`CUUNAN_FLOOD_LAYER_FILE` trong `suggested_env` là đường dẫn tính từ gốc repo. Hệ thống hiểu đường dẫn tương đối theo **thư mục đang
chạy**, nên khi chạy trong `backend/` phải đổi sang đường dẫn tuyệt đối (hoặc thêm `../`).

## 8. Giới hạn

- 108 tin, 71 sự vụ: đủ để thử, chưa đủ để kết luận thống kê.
- Cùng một AI viết tin và gán nhãn; chưa có người gán độc lập, chưa có Cohen's kappa. Giọng Hà Nội chỉ gần đúng.
- Các tỷ lệ phân bố là mục tiêu thiết kế của skill, không phải đo từ dữ liệu thật. Tỷ lệ P1 ở đây gần như chắc chắn **cao hơn thực tế** của một
  trận ngập đô thị, nơi đa số tin là kẹt xe và hỏi đường.
- Một số nhãn lỗi thời dựa vào điều người ra đề biết mà luồng tin không có (ghi trong `notes`).
- Vùng ngập là đa giác minh họa. Không tìm thấy Copernicus EMS, Charter hay UNOSAT cho trận ngập này; EMSR844 là đợt sau (8/10/2025).
- Điểm dịch chưa được kiểm tra rơi vào mặt đường, mặt hồ hay sang phường bên.
- Mức an toàn điện, sơ cứu và quy ước ở mục 5 chưa có người làm chuyên môn (điện lực, y tế) xem.

## 9. Rà soát nhãn (việc của con người)

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả 108 tin.
2. Tính Cohen's kappa, thống nhất các ca lệch, rồi mới đổi `label_review_status` thành `DA_RA_SOAT`.
3. Ghi hash của `messages.jsonl` và `labels.jsonl` vào `eval/FROZEN.md` **trước** khi chỉnh quy tắc hay prompt.

### Nhật ký dùng tập giữ riêng

| Ngày | Ai chạy, bản nào | Mục đích | Việc đã làm sau khi thấy số |
|---|---|---|---|
| 17/12/2026 | Claude Code, bản chỉ quy tắc tại commit `b2df38e`, địa bàn S4, vùng ngập S4 | Một lần duy nhất, chỉ để chứng minh kịch bản phát lại được từ đầu tới cuối | Không sửa tin, nhãn, quy tắc hay ngưỡng. `p1_recall` 0,33 (10/30), `p1_precision` 0,526, `urgency_accuracy` 0,343. Nhãn chưa rà nên **không** dùng các số này làm kết quả |

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên, mã và tọa độ
đơn vị hành chính lấy từ `vietnamadminunits` 1.0.4 (MIT). Bài báo ở mục 2 thuộc bản quyền của tòa soạn: chỉ trích dữ kiện kèm nguồn, không
chép câu chữ hay ảnh. Văn bản pháp luật chỉ trích dữ kiện.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s4.py          # sinh lại toàn bộ
backend/.venv/Scripts/python.exe data/tools/build_s4.py --check  # bộ kiểm của S1 với địa bàn của S4
```

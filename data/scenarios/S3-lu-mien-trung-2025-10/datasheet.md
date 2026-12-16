# Datasheet: kịch bản S3, lũ lịch sử miền Trung (Huế, Đà Nẵng, Quảng Ngãi), 26/10–5/11/2025

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI (Claude Code) viết theo *mẫu hình* đã được báo chí và cơ quan chức năng
> ghi nhận. Không có tin nhắn, họ tên, số điện thoại hay hình ảnh của người thật, và không có sự vụ nào ứng với một nạn nhân
> có thật. Nhãn là **bản đề xuất của AI, chưa được hai người rà soát** (`label_review_status = CHUA_RA_SOAT`).
>
> **Tập hiệu chuẩn.** Đội **được** dùng S3 để chỉnh quy tắc, ngưỡng và prompt. Vì vậy **không bao giờ** được báo cáo số đo trên S3
> như kết quả trên tập giữ riêng. Khi nhắc tới số đo của S3 phải ghi rõ "tập hiệu chuẩn".

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `S3-lu-mien-trung-2025-10` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `2025-10-26T18:00:00+07:00` (giờ Việt Nam) |
| Thời lượng | 228 giờ, đến `2025-11-05T06:00:00+07:00` |
| Số tin / số sự vụ | 120 / 79 |
| Địa bàn | 41 đơn vị cấp xã cũ ở Huế, Đà Nẵng (gồm Quảng Nam cũ) và Quảng Ngãi |
| Vai trò tập | `hieu_chuan` (hiệu chuẩn: được dùng để chỉnh, không được báo cáo như tập giữ riêng) |
| Sinh bởi | `data/tools/build_s3.py`, seed `20251027`, `vietnamadminunits` 1.0.4 |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Làm **tập hiệu chuẩn**: chỗ để chỉnh quy tắc, từ điển phương ngữ, ngưỡng gộp trùng và ngưỡng từ chối mà không đụng vào tập giữ
  riêng.
- Đưa vào giọng miền Trung (mô, răng, chừ, ni, nớ, tê, o, mệ, ôn, mạ, tra) và cách nói hiểm họa mà S1 ít có: sạt lở, ngầm tràn,
  gác lửng, lũ lên lần hai.
- Thử việc đổi tên địa giới: sự kiện xảy ra **sau** 1/7/2025 nên người dân gọi lẫn lộn tên cũ và tên mới.

## 2. Sự kiện thật được bám và nguồn

Nhãn nguồn: **[V]** đã mở trang nguồn và đọc con số; **[SR]** mới thấy qua đoạn trích của công cụ tìm kiếm, phải kiểm lại trước khi
trích trên slide. Phần lớn trang báo được đọc qua công cụ đọc web có bước tóm tắt tự động, nên cần mở lại bằng mắt trước khi trích
nguyên văn. Báo cáo của UBND tỉnh Quảng Ngãi và bản tin của NCHMF được đọc trực tiếp trên bản PDF. Ngày truy cập: 17/12/2026.

| Dữ kiện dùng | Nguồn | Nhãn | URL |
|---|---|---|---|
| Đêm 26/10: Huế hú còi báo mưa lũ. 27/10: hồ Hương Điền, Bình Điền, Tả Trạch lên tới mức tràn, sông Hương và sông Bồ vượt báo động 3; 18:00 có 32/40 xã, phường ngập 1–1,5 m. Có nơi dân không chịu rời nhà, phải cưỡng chế sơ tán | Nhân Dân, 28/10/2025 | [V] | https://nhandan.vn/hue-da-nang-don-suc-vuot-mua-lu-lich-su-post918552.html |
| Bạch Mã 1.739 mm trong 24 giờ (19:00 ngày 26/10 đến 19:00 ngày 27/10) | Tiền Phong | [SR] | https://tienphong.vn/post-1791898.html |
| Đỉnh lũ: sông Hương tại Kim Long 5,05 m lúc 20:00 ngày 27/10; sông Thu Bồn tại Câu Lâu 5,62 m lúc 02:00 và tại Hội An 3,39 m lúc 03:00 ngày 30/10. Tổng mưa từ 19:00 ngày 26/10 đến 07:00 ngày 30/10: Bạch Mã 3.211 mm, Khe Tre 1.647 mm | AHA Centre, Flash Update No.1, 30/10/2025 | [V] | https://ahacentre.org/flash-update/flash-update-no-01-flooding-in-central-viet-nam-30-october-2025/ |
| Từ chiều 27/10: lời cầu cứu tăng nhanh trên mạng xã hội ở Quế Phước, Đại Lộc, Hà Nha, Hội An | VnExpress | [V] | https://vnexpress.net/cho-cuu-ho-giua-nuoc-lu-4956531.html |
| 28/10: sông Vu Gia tại Ái Nghĩa 10,16 m lúc 05:00; Kim Long 4,61 m và Phú Ốc 4,87 m lúc 08:00; quốc lộ 1 qua Phú Lộc, Lộc An, Hưng Lộc ngập nhiều đoạn dài vài trăm mét; Huế có 202.137 và Đà Nẵng hơn 100.000 khách hàng mất điện | Tiền Phong, 28/10/2025 | [V] | https://tienphong.vn/sang-28-10-nuoc-bua-vay-ha-du-da-nang-sat-lo-khap-noi-o-mien-nui-post1791026.html |
| Diễn biến theo ngày: 27/10 xã Thượng Đức bị chia cắt; 28/10 sạt lở ở xã A Vương, dân đã sơ tán kịp; 29/10 Quảng Ngãi bị ngập nặng, sạt lở ở Tây Trà; 31/10 Hội An bắt đầu rút; 3/11 lũ lên lại ở Huế và Đà Nẵng, sạt lở lớn ở Thượng Đức | Báo Lào Cai, 9/11/2025 | [V] | https://baolaocai.vn/11-ngay-dem-mien-trung-vat-lon-voi-lu-sat-lo-va-bao-tan-pha-post886397.html |
| 05:00 ngày 29/10: 10 xã của Đà Nẵng bị cô lập hoàn toàn (Gò Nổi, Thượng Đức, Vu Gia, Hà Nha, Đại Lộc, Nông Sơn, Quế Phước, Duy Xuyên, Thu Bồn, Phú Thuận) | Nhân Dân, 29/10/2025 | [V] | https://nhandan.vn/ocop/da-nang-mua-lu-da-lam-6-nguoi-chet-post918858.html |
| Tính đến 07:00 ngày 29/10: 444 sự cố lưới điện, hơn 413.000 khách hàng mất điện ở Quảng Trị, Huế, Đà Nẵng, phần lớn do chủ động cắt điện | VOV | [V] | https://vov.vn/xa-hoi/mua-lu-mien-trung-hon-440-vu-su-co-dien-400-nghin-khach-hang-mat-dien-post1241699.vov |
| Đỉnh lũ ngày 29/10 ở Quảng Ngãi: Trà Khúc 7,87 m và Châu Ổ 5,06 m lúc 15:00, Sông Vệ 4,88 m lúc 17:00; 5.448 nhà ngập, riêng xã Phước Giang 1.986 nhà, sâu trung bình 0,5–1,5 m; đã sơ tán 1.463 hộ. Từ đêm 31/10 mưa to trở lại, trạm Trà Tân 470 mm đến 11:00 ngày 4/11 | UBND tỉnh Quảng Ngãi, Báo cáo nhanh số 9 (số 103/BCN-UBND, 5/11/2025) | [V] | https://vanban.quangngai.gov.vn/upload/2007099/20251106/Bao_cao_so_9_cap_nhat_ngay_5_11_2025_signed_610d4.pdf |
| Sông Bồ tại Phú Ốc đỉnh 5,27 m lúc 18:00 ngày 29/10, trên mức lũ lịch sử năm 2020 là 0,03 m. 08:00 ngày 30/10: Phú Ốc 4,39 m, Kim Long 3,54 m, Ái Nghĩa 9,74 m, Câu Lâu 5,47 m, Trà Khúc 5,25 m, đều đang xuống | NCHMF, bản tin DBLU_110/09h00/DBQG ngày 30/10/2025 | [V] | https://kttv.gov.vn//upload/thuyvan2/2025/10/30/dbqg_lulu_20251030_0900.pdf |
| Sáng 31/10 ở Huế: nước cơ bản rút khỏi quốc lộ 1 và nội thị, nhưng 26/40 phường, xã còn ngập 0,7–1 m, khoảng 13.300 nhà còn ngập, nhiều nhất ở Quảng Điền, Hóa Châu, Dương Nỗ, Phú Hồ | VOH, 31/10/2025 | [V] | https://voh.com.vn/xa-hoi/hue-nuoc-lu-rut-cham-hon-13000-nha-van-ngap-sau-10-nguoi-thiet-mang-633489.html |
| 3/11: tin đồn vỡ đường ống nước đầu nguồn lan ở Huế, đơn vị cấp nước bác bỏ chiều cùng ngày; sông Hương và sông Bồ lại vượt báo động 3 gần 1 m | Znews, 3/11/2025 | [V] | https://znews.vn/hue-bac-tin-vo-duong-ong-nuoc-thuong-nguon-post1598855.html |
| 5/11: bốn thôn ở xã Trà Tân (Đà Nẵng) còn bị cô lập do sạt lở. Toàn miền Trung có 49 người chết, 6 người mất tích tính đến 17:00. Số người chết chỉ ghi ở datasheet, không có trong tin nào | Nhân Dân, 5/11/2025 | [V] | https://nhandan.vn/ocop/55-nguoi-chet-va-mat-tich-do-mua-lu-mien-trung-tiep-tuc-ung-pho-bao-so-13-post920824.html |
| Từ 1/7/2025 bỏ cấp huyện, còn 34 tỉnh, thành; Quảng Nam nhập vào Đà Nẵng, Kon Tum nhập vào Quảng Ngãi, Huế giữ nguyên | Nghị quyết 202/2025/QH15 | [V] | https://luatvietnam.vn/hanh-chinh/nghi-quyet-202-2025-qh15-cua-quoc-hoi-ve-viec-sap-xep-don-vi-hanh-chinh-cap-tinh-402728-d1.html |
| Sắp xếp cấp xã ở Huế (đối chiếu bảng ở mục 3) | Nghị quyết 1675/NQ-UBTVQH15 | [V] | https://luatvietnam.vn/co-cau-to-chuc/nghi-quyet-1675-nq-ubtvqh15-cua-uy-ban-thuong-vu-quoc-hoi-ve-viec-sap-xep-cac-don-vi-hanh-chinh-cap-xa-cua-thanh-pho-hue-nam-2025-403027-d1.html |
| Sắp xếp cấp xã ở Đà Nẵng (đối chiếu bảng ở mục 3) | Nghị quyết 1659/NQ-UBTVQH15 | [V] | https://luatvietnam.vn/co-cau-to-chuc/nghi-quyet-1659-nq-ubtvqh15-cua-uy-ban-thuong-vu-quoc-hoi-ve-viec-sap-xep-cac-don-vi-hanh-chinh-cap-xa-cua-thanh-pho-da-nang-nam-2025-403019-d1.html |
| Sắp xếp cấp xã ở Quảng Ngãi (đối chiếu bảng ở mục 3) | Nghị quyết 1677/NQ-UBTVQH15 | [V] | https://hoatieu.vn/phap-luat/nghi-quyet-1677-nq-ubtvqh15-2025-233575 |

Cách dùng dữ kiện:

- Các tin theo **chiều nước** của nguồn: sông Hương lên đỉnh tối 27/10, sông Bồ còn lên tới chiều 29/10; Thu Bồn lên tới rạng sáng
  30/10; Quảng Ngãi lên đỉnh chiều 29/10; nước rút dần từ 30/10; lũ lên lại ở Huế và Đà Nẵng ngày 3/11.
- Số liệu mưa chỉ lấy từ trạm đo và báo cáo. Không dùng số của mô hình tái phân tích vì thấp hơn số trạm rất nhiều.
- **Mô phỏng, không có nguồn:** mực nước ở từng hộ, giờ của từng tin, các vụ ở ngầm tràn, vết nứt và điểm sạt gần nhà, xe khách kẹt
  ở Lộc An, số người ở từng điểm sơ tán, việc xã Cà Đam bị cắt đường, và mọi ca bệnh.
- Mẫu hình **không có nguồn riêng cho đợt này**: ghi âm đồn xả hồ, quyên tiền mạo danh, video dựng bằng AI, video cầu sập, ảnh lụt
  cũ. Đây là mẫu hình tin giả chung (xem nguồn trong datasheet của S1), không được trích như việc đã xảy ra trong đợt lũ này. Riêng
  tin đồn vỡ ống nước (S3-0104) có nguồn.

Tránh đụng tới người thật:

- Không tin nào nêu số người chết, hay nhắc khe, thôn, xóm gắn với một thảm kịch có thật.
- Đã tra báo về các xã, phường có người chết hoặc mất tích ở Huế (Tiền Phong 1/11, VOH 6/11/2025) và Quảng Ngãi (Báo cáo nhanh số
  9). S3 vẫn có tin ở Kim Trà, Thanh Thủy, Vỹ Dạ, Kim Long, Hương Trà, Quảng Điền vì đây là các đơn vị rộng, nhưng không tin nào ở
  đó kể chuyện mất tích, đuối nước hay điện giật. Với Đà Nẵng **chưa tìm được** danh sách theo xã.
- Vài tình huống lúc đầu trùng nét với bài báo đã được đổi địa bàn, số người và hoàn cảnh trước khi sinh dữ liệu.

## 3. Địa bàn

Tên mới, mã xã mới và tâm đơn vị lấy từ `vietnamadminunits` 1.0.4 (MIT) bằng `convert_address(...)`, sau đó đối chiếu với ba
nghị quyết sắp xếp cấp xã ở mục 2. Cột "đơn vị cũ" là tên ngay trước 1/7/2025: lúc đó Huế đã là thành phố trực thuộc trung ương (từ
1/1/2025), có quận Phú Xuân, quận Thuận Hóa và thị xã Phong Điền; huyện Nam Đông đã nhập vào huyện Phú Lộc.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
| phường Hương Vinh, quận Phú Xuân, thành phố Huế | phường Hóa Châu, thành phố Huế | 20014 | 16.516065, 107.571172 | 5 |
| xã Quảng Thành, huyện Quảng Điền, thành phố Huế | phường Hóa Châu, thành phố Huế | 20014 | 16.548956, 107.565309 | 4 |
| xã Quảng Phước, huyện Quảng Điền, thành phố Huế | xã Quảng Điền, thành phố Huế | 19867 | 16.585610, 107.535722 | 4 |
| xã Phong Sơn, thị xã Phong Điền, thành phố Huế | phường Phong Thái, thành phố Huế | 19858 | 16.491867, 107.403324 | 4 |
| xã Hương Toàn, thị xã Hương Trà, thành phố Huế | phường Kim Trà, thành phố Huế | 20017 | 16.512836, 107.534812 | 4 |
| phường Tứ Hạ, thị xã Hương Trà, thành phố Huế | phường Hương Trà, thành phố Huế | 19996 | 16.532299, 107.461771 | 1 |
| phường Kim Long, quận Phú Xuân, thành phố Huế | phường Kim Long, thành phố Huế | 19774 | 16.465161, 107.560504 | 2 |
| phường Vỹ Dạ, quận Thuận Hóa, thành phố Huế | phường Vỹ Dạ, thành phố Huế | 19777 | 16.478430, 107.598675 | 4 |
| xã Thủy Thanh, thị xã Hương Thủy, thành phố Huế | phường Thanh Thủy, thành phố Huế | 19969 | 16.465194, 107.641647 | 3 |
| thị trấn Khe Tre, huyện Phú Lộc, thành phố Huế | xã Khe Tre, thành phố Huế | 20161 | 16.172552, 107.719210 | 2 |
| xã Hương Phú, huyện Phú Lộc, thành phố Huế | xã Khe Tre, thành phố Huế | 20161 | 16.208631, 107.728092 | 3 |
| xã Bình Thành, thị xã Hương Trà, thành phố Huế | xã Bình Điền, thành phố Huế | 20035 | 16.317581, 107.515014 | 2 |
| xã Lộc An, huyện Phú Lộc, thành phố Huế | xã Lộc An, thành phố Huế | 20140 | 16.335459, 107.769543 | 3 |
| thị trấn Ái Nghĩa, huyện Đại Lộc, tỉnh Quảng Nam | xã Đại Lộc, thành phố Đà Nẵng | 20500 | 15.886972, 108.113221 | 3 |
| xã Đại Lãnh, huyện Đại Lộc, tỉnh Quảng Nam | xã Thượng Đức, thành phố Đà Nẵng | 20506 | 15.878590, 107.947258 | 2 |
| xã Đại Hưng, huyện Đại Lộc, tỉnh Quảng Nam | xã Thượng Đức, thành phố Đà Nẵng | 20506 | 15.889790, 107.882083 | 1 |
| xã Đại Đồng, huyện Đại Lộc, tỉnh Quảng Nam | xã Hà Nha, thành phố Đà Nẵng | 20515 | 15.892004, 107.988740 | 2 |
| xã Đại Cường, huyện Đại Lộc, tỉnh Quảng Nam | xã Vu Gia, thành phố Đà Nẵng | 20539 | 15.855122, 108.089507 | 6 |
| xã Ninh Phước, huyện Quế Sơn, tỉnh Quảng Nam | xã Quế Phước, thành phố Đà Nẵng | 20669 | 15.670083, 107.941332 | 2 |
| xã Quế Xuân 1, huyện Quế Sơn, tỉnh Quảng Nam | xã Xuân Phú, thành phố Đà Nẵng | 20650 | 15.818227, 108.288171 | 3 |
| xã Duy Vinh, huyện Duy Xuyên, tỉnh Quảng Nam | xã Nam Phước, thành phố Đà Nẵng | 20599 | 15.847955, 108.335631 | 3 |
| xã Duy Tân, huyện Duy Xuyên, tỉnh Quảng Nam | xã Thu Bồn, thành phố Đà Nẵng | 20611 | 15.809944, 108.089507 | 3 |
| xã Điện Quang, thị xã Điện Bàn, tỉnh Quảng Nam | xã Gò Nổi, thành phố Đà Nẵng | 20587 | 15.847980, 108.172515 | 3 |
| phường Minh An, thành phố Hội An, tỉnh Quảng Nam | phường Hội An, thành phố Đà Nẵng | 20410 | 15.878223, 108.328215 | 1 |
| phường Cẩm Nam, thành phố Hội An, tỉnh Quảng Nam | phường Hội An, thành phố Đà Nẵng | 20410 | 15.870148, 108.347300 | 7 |
| xã Cẩm Kim, thành phố Hội An, tỉnh Quảng Nam | phường Hội An, thành phố Đà Nẵng | 20410 | 15.862381, 108.323470 | 2 |
| phường Thanh Hà, thành phố Hội An, tỉnh Quảng Nam | phường Hội An Tây, thành phố Đà Nẵng | 20401 | 15.890617, 108.298504 | 1 |
| xã A Vương, huyện Tây Giang, tỉnh Quảng Nam | xã Avương, thành phố Đà Nẵng | 20458 | 16.004362, 107.597858 | 1 |
| xã Trà Tân, huyện Bắc Trà My, tỉnh Quảng Nam | xã Trà Tân, thành phố Đà Nẵng | 20923 | 15.313980, 108.154726 | 2 |
| xã Tiên Lãnh, huyện Tiên Phước, tỉnh Quảng Nam | xã Lãnh Ngọc, thành phố Đà Nẵng | 20875 | 15.447109, 108.178446 | 1 |
| xã Hòa Tiến, huyện Hòa Vang, thành phố Đà Nẵng | xã Hòa Tiến, thành phố Đà Nẵng | 20332 | 15.972230, 108.172515 | 2 |
| xã Hòa Bắc, huyện Hòa Vang, thành phố Đà Nẵng | phường Hải Vân, thành phố Đà Nẵng | 20194 | 16.117984, 107.982798 | 2 |
| xã Nghĩa Dũng, thành phố Quảng Ngãi, tỉnh Quảng Ngãi | xã An Phú, tỉnh Quảng Ngãi | 21034 | 15.129797, 108.847294 | 4 |
| xã Hành Dũng, huyện Nghĩa Hành, tỉnh Quảng Ngãi | xã Phước Giang, tỉnh Quảng Ngãi | 21370 | 15.063764, 108.724458 | 3 |
| xã Hành Tín Đông, huyện Nghĩa Hành, tỉnh Quảng Ngãi | xã Thiện Tín, tỉnh Quảng Ngãi | 21388 | 14.878517, 108.795738 | 3 |
| thị trấn Sông Vệ, huyện Tư Nghĩa, tỉnh Quảng Ngãi | xã Vệ Giang, tỉnh Quảng Ngãi | 21238 | 15.043189, 108.850692 | 1 |
| thị trấn Châu Ổ, huyện Bình Sơn, tỉnh Quảng Ngãi | xã Bình Sơn, tỉnh Quảng Ngãi | 21040 | 15.300580, 108.758236 | 1 |
| thị trấn Trà Xuân, huyện Trà Bồng, tỉnh Quảng Ngãi | xã Trà Bồng, tỉnh Quảng Ngãi | 21115 | 15.257924, 108.519603 | 2 |
| xã Trà Hiệp, huyện Trà Bồng, tỉnh Quảng Ngãi | xã Thanh Bồng, tỉnh Quảng Ngãi | 21124 | 15.271550, 108.391999 | 2 |
| xã Trà Phong, huyện Trà Bồng, tỉnh Quảng Ngãi | xã Tây Trà, tỉnh Quảng Ngãi | 21154 | 15.183642, 108.368264 | 1 |
| xã Trà Tân, huyện Trà Bồng, tỉnh Quảng Ngãi | xã Cà Đam, tỉnh Quảng Ngãi | 21136 | 15.192087, 108.534444 | 2 |

Cách các tin có vị trí gọi tên xã của mình:

| Cách gọi | Số tin |
|---|---:|
| Chỉ nêu tên xã, phường cũ | 66 |
| Chỉ nêu tên xã, phường mới | 2 |
| Nêu cả tên cũ và tên mới | 22 |
| Tên cũ và tên mới giống nhau | 16 |
| Không nêu tên xã (chỉ có định vị hoặc tên khác) | 1 |

- Gói dùng chung một tâm cho nhiều xã ở vùng Nông Sơn cũ (Quế Lâm, Quế Lộc, Phước Ninh, Trung Phước) và không nhận ra xã Phú Mậu. Các
  xã đó không được chọn; script báo lỗi nếu hai đơn vị được dùng có cùng tâm.
- Tâm **mới** của phường Hương Trà (Huế) trong gói cách tâm phường Tứ Hạ cũ khoảng 15 km, có thể là lỗi của gói. Nhãn dùng tâm cũ.
- Mốc nhỏ (nhà văn hóa, trường học, nhà thờ tộc, trạm biến áp, ngầm tràn) là **mô phỏng**.

## 4. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết từng tin và đề xuất nhãn theo yêu cầu của đội, ngày
  17/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s3.py`, không sinh từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Mỗi tin cộng thêm 0–59 giây ngẫu nhiên.
- Tọa độ hộ là tâm đơn vị **cũ** dịch ngẫu nhiên đều trong đĩa bán kính 0,3–1,5 km tùy cỡ đơn vị. Mọi tin cùng sự vụ dùng chung một
  điểm. Tin cấp xã (đường sá) dùng đúng tâm, không dịch.
- Bản ghi tổng đài là văn bản tổng hợp. Ảnh, video, ghi âm là đường dẫn giữ chỗ `synthetic://...`.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email, không có tên người.
- `--check` còn so các tin với S1 và S2: không tin nào được trùng một chuỗi 7 từ liên tiếp (đã bỏ dấu).

## 5. Quy ước nhãn

Giống S1 (mục 6 trong datasheet của S1) và S2: cùng enum, cùng tiêu chí P1, P2, P3, cùng bộ thẻ `tags`. Nhắc lại:

- `people_count`, `vulnerable`, `hazards`, `water_trend` theo **nội dung của chính tin đó**; vị trí theo **vị trí thật của sự vụ**.
- `urgency` là mức của sự vụ lúc tin đến; tin sai hoặc lỗi thời quy ước là `P3`.
- `water_trend`: tin nói nước vừa vào hoặc vừa chạm tới đâu ("vô tới giường rồi", "mấp mé tra rồi") là `dang_len`; tin chỉ nêu
  mức nước ("ngang ngực") là `khong_ro`. S1 và S2 gán theo hướng này nhưng chưa thật nhất quán.
- Thẻ `ten_cu` chỉ tính tên **huyện, quận, thành phố, tỉnh cũ**, không tính tên xã cũ. Nhiều xã, phường mới lấy lại tên huyện cũ
  ("xã Đại Lộc", "phường Hương Trà"): có chữ "xã" hoặc "phường" đứng ngay trước thì là tên mới, không gắn thẻ. "Huế", "Đà Nẵng",
  "Quảng Ngãi" vẫn là tên tỉnh, thành hiện hành.
- Nhãn gán theo nội dung, **không** sửa theo điểm số khi phát lại.

| Ca khó có chủ đích | Tin |
|---|---|
| Sự vụ leo thang dần tới P1 | S3-0022, S3-0025, S3-0028, S3-0038, S3-0058, S3-0064, S3-0081, S3-0086, S3-0113, S3-0114 |
| Ranh giới P1/P2, cần người rà kỹ | S3-0017, S3-0018, S3-0044, S3-0082, S3-0083, S3-0085, S3-0102, S3-0110, S3-0111 |
| Ranh giới P2/P3, cần người rà kỹ | S3-0072, S3-0077, S3-0091, S3-0108 |
| Câu phủ định: chưa ngập, chưa cần cứu, không cần cứu nữa | S3-0002, S3-0003, S3-0009, S3-0027, S3-0066, S3-0101, S3-0106, S3-0115 |
| Tin báo đã cứu nhưng vẫn P1 | S3-0087 |
| Báo đã an toàn: chỉ người trực được hạ mức | S3-0029, S3-0035, S3-0043, S3-0050, S3-0056, S3-0069, S3-0074, S3-0090 |
| Đăng lại sau khi đã cứu xong | S3-0065, S3-0088, S3-0107 |
| Tin sai: ảnh cũ, ghi âm, video, quyên tiền, tin đồn | S3-0023, S3-0032, S3-0063, S3-0071, S3-0100, S3-0104 |
| Không có vị trí, không được đoán | S3-0006, S3-0034, S3-0037, S3-0084, S3-0118, S3-0120 |
| Vị trí chỉ nằm ở định vị đính kèm | S3-0040 |
| Trùng tên: hai xã Trà Tân cũ, hai phường Hương Trà mới, phường và huyện Phong Điền | S3-0026, S3-0106, S3-0116, S3-0118 |
| Tên mới lấy lại tên huyện cũ (xã Đại Lộc): không phải tên cũ | S3-0112 |
| Cùng xã, khác hộ: không gộp | S3-0027, S3-0030, S3-0040, S3-0082, S3-0093, S3-0096, S3-0115, S3-0117 |
| Tin gộp hai hộ | S3-0021 |
| Số người lệch giữa các tin cùng sự vụ | S3-0015, S3-0038, S3-0047, S3-0049 |
| Con số không phải số người | S3-0007, S3-0052, S3-0079, S3-0095 |
| Cần người thật trả lời: khủng hoảng tâm lý | S3-0102 |

## 6. Phân bố thực tế (đếm lại sau khi sinh)

<!-- DIST:BEGIN -->
| Chỉ số | Đếm | Tỷ lệ | Mục tiêu | Kết quả |
|---|---:|---:|---|---|
| Tổng số tin | 120 | — | 110–120 | đạt |
| Tin trùng (báo lại cùng một sự vụ) | 41 | 34,2% | 25–35% | đạt |
| Không dấu hoặc teencode | 33 | 27,5% | 20–30% | đạt |
| Dùng tên huyện/tỉnh cũ | 21 | 17,5% | 15–25% | đạt |
| Thiếu vị trí rõ | 15 | 12,5% | 10–20% | đạt |
| Sai hoặc lỗi thời | 9 | 7,5% | 5–10% | đạt |
| Mức P1 | 35 | 29,2% | 20–30% | đạt |
| Có nhóm dễ tổn thương `nguoi_gia` | 31 | 25,8% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `tre_so_sinh` | 10 | 8,3% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `nam_liet` | 5 | 4,2% | ≥ 1 tin | đạt |

| Phân bố phụ | Giá trị |
|---|---|
| Số sự vụ khác nhau (incident_id) | 79 |
| Tin trùng nếu không tính tin cập nhật trạng thái | 24 (20,0%) |
| Mức ưu tiên | P1 35, P2 38, P3 47 |
| Kênh | zalo 73, sms 27, web 11, hotline_transcript 9 |
| Người gửi | nan_nhan 70, tinh_nguyen 32, nguoi_than 18 |
| Nhóm dễ tổn thương (số tin nhắc tới) | nguoi_gia 31, tre_em 27, tre_so_sinh 10, thai_phu 8, benh_nen 7, nam_liet 5, khuyet_tat 4 |
| Hiểm họa (số tin) | nuoc_dang 69, mac_ket 59, khac 28, thieu_nhu_yeu_pham 19, cap_cuu_y_te 18, sat_lo 12 |
| Thẻ (tags) | khong_dau 28, ten_cu 21, cap_nhat_trang_thai 17, thieu_vi_tri 15, ban_ghi_tong_dai 9, chia_se_lai 9, teencode 6, tin_chung 6, pin_yeu 2, sdt 2, dinh_vi 1, hai_ho 1 |
| Tin không xác định được vị trí sự vụ (lat/lon null) | 13 |
| Khoảng thời gian từ tin đầu đến tin cuối | 212,2 giờ |
| Số tin: Đêm 26/10 đến trưa 27/10, 18:00–12:00 (mưa lớn bắt đầu) | 8 |
| Số tin: Chiều 27/10 đến 06:00 ngày 28/10 (đỉnh sông Hương 20:00) | 34 |
| Số tin: Ngày 28/10 đến 06:00 ngày 29/10 (nước bủa vây, sạt lở) | 22 |
| Số tin: 29/10 06:00 đến 30/10 12:00 (Quảng Ngãi, đỉnh sông Thu Bồn) | 28 |
| Số tin: 30/10 12:00 đến hết 2/11 (nước rút, nhu yếu phẩm) | 11 |
| Số tin: 3/11 đến 06:00 ngày 5/11 (mưa lớn, lũ lên lại) | 17 |
<!-- DIST:END -->

## 7. File kèm theo

| File | Nội dung | Hệ thống có tự nạp không |
|---|---|---|
| `households.json` | Sổ hộ tổng hợp (F12) | Chỉ khi `CUUNAN_SCENARIO=S3-lu-mien-trung-2025-10` |
| `reference/flood_zones.geojson` | Vùng ngập minh họa, `source = minh_hoa_tong_hop` | Làm bằng chứng khi đặt `CUUNAN_FLOOD_LAYER_FILE` |
| `reference/teams.json` | 8 đội cứu hộ tổng hợp | **Không**: hệ thống chỉ đọc `data/reference/teams.json` (đội của S1) |
| `reference/admin_aliases.csv` | Biến thể tên cũ | **Không**: hệ thống chỉ đọc `data/reference/admin_aliases.csv` |

Địa bàn mặc định của hệ thống là Đắk Lắk. Muốn phát lại S3 đúng địa bàn thì đặt các biến trong `suggested_env` của `scenario.json`:

```bash
export CUUNAN_SCENARIO=S3-lu-mien-trung-2025-10
export CUUNAN_OPERATING_PROVINCES='["Huế","Đà Nẵng","Quảng Ngãi"]'
export CUUNAN_AREA_HINT_OLD_PROVINCES='["Huế","Đà Nẵng","Quảng Nam","Quảng Ngãi"]'
export CUUNAN_FLOOD_LAYER_FILE=<gốc repo>/data/scenarios/S3-lu-mien-trung-2025-10/reference/flood_zones.geojson
```

`CUUNAN_AREA_HINT_OLD_PROVINCES` gồm các tỉnh cũ nằm trong vùng lũ, không có Kon Tum dù Kon Tum nay thuộc Quảng Ngãi. Đường dẫn vùng
ngập nên là đường dẫn tuyệt đối, vì đường dẫn tương đối tính theo thư mục đang chạy lệnh.

**Lỗi đang chặn (17/12/2026):** với địa bàn này backend dừng ngay khi nạp danh bạ (`TypeError` trong `_build_gazetteer`,
`backend/src/cuunan/geo/admin.py`), vì gói ghi hai huyện đảo Hoàng Sa và Lý Sơn không có xã và không có tọa độ. Cần sửa backend để bỏ
qua dòng không có tọa độ thì lệnh phát lại S3 mới chạy được.

## 8. Giới hạn

- 120 tin, 79 sự vụ: đủ để thử và chỉnh, chưa đủ để kết luận thống kê.
- Cùng một AI viết tin và gán nhãn; chưa có người gán độc lập, chưa có Cohen's kappa. Phương ngữ Huế, Quảng Nam, Quảng Ngãi chỉ
  gần đúng, cần người địa phương đọc lại. Chưa có tin viết bằng tiếng Cơ Tu, Co hay Hrê.
- Các tỷ lệ phân bố là mục tiêu thiết kế của skill, không phải đo từ dữ liệu thật.
- Một số nhãn tin sai, lỗi thời dựa vào điều người ra đề biết mà luồng tin không có (ghi trong `notes`).
- Vùng ngập là đa giác minh họa quanh tâm xã. Copernicus có kích hoạt EMSR848 cho đợt lũ này nhưng S3 **không** dùng bản đồ đó.
- Điểm dịch chưa được kiểm tra rơi trên đất liền hay mặt nước.
- Bộ kiểm tính thẻ `khong_dau` theo ký tự, nên một tin tiếng Anh (S3-0080) cũng mang thẻ này.

## 9. Rà soát nhãn (việc của con người)

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả 120 tin.
2. Tính Cohen's kappa, thống nhất các ca lệch, rồi mới đổi `label_review_status` thành `DA_RA_SOAT`.
3. Nên rà nhãn **trước** khi chỉnh quy tắc theo S3, để không chỉnh theo nhãn sai.

### Nhật ký chạy trên tập hiệu chuẩn

| Ngày | Ai chạy, bản nào | Mục đích | Việc đã làm sau khi thấy số |
|---|---|---|---|
| 17/12/2026 | Claude Code, bản chỉ quy tắc ở commit b2df38e, địa bàn S3 | Kiểm kịch bản phát lại được từ đầu tới cuối | Lệnh `cuunan-replay` gốc dừng vì lỗi nạp danh bạ (mục 7). Chạy lại qua trình bọc tạm ngoài repo, bỏ hai dòng không có tọa độ, không sửa backend. `p1_recall` 0,543 (19/35), `p1_precision` 0,576, `urgency_accuracy` 0,442. Không sửa tin, nhãn, quy tắc hay ngưỡng sau khi thấy số. Nhãn chưa rà và đây là tập hiệu chuẩn nên **không** dùng các số này làm kết quả |

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên, mã và tọa độ
đơn vị hành chính lấy từ `vietnamadminunits` 1.0.4 (MIT). Nguồn ở mục 2 chỉ được trích dữ kiện, không chép nội dung; ấn phẩm
của AHA Centre có giấy phép riêng (CC BY-NC-ND) nên không sao chép vào đây.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s3.py          # sinh lại toàn bộ
backend/.venv/Scripts/python.exe data/tools/build_s3.py --check  # bộ kiểm chung, cộng kiểm trùng câu với S1, S2
backend/.venv/Scripts/python.exe data/tools/check_scenario.py data/scenarios/S3-lu-mien-trung-2025-10
```

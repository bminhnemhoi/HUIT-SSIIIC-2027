# Datasheet: kịch bản S1, Đông Đắk Lắk (vùng Phú Yên cũ), lũ 19–21/11/2025

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI viết theo *mẫu hình* báo chí đã đưa tin. Không có tin nhắn, họ tên, số điện thoại, đường dẫn mạng xã hội hay hình ảnh của người thật. Nhãn vàng là **bản đề xuất của AI, chưa được con người rà soát** (`label_review_status = CHUA_RA_SOAT` trong `scenario.json`).

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `S1-dong-dak-lak-2025-11` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `2025-11-19T18:00:00+07:00` (giờ Việt Nam) |
| Thời lượng | 36 giờ, đến `2025-11-21T06:00:00+07:00` |
| Số tin / số sự vụ | 77 / 52 |
| Địa bàn | 11 xã, phường, thị trấn cũ của tỉnh Phú Yên, nay thuộc tỉnh Đắk Lắk |
| Sinh bởi | `data/tools/build_s1.py`, seed `20251119`, `vietnamadminunits` 1.0.4 |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Làm luồng tin cho **trình phát lại** trong demo Vòng Loại 12/12/2026: tin đổ về theo đúng nhịp thời gian, có lúc dồn dập ban đêm.
- Làm **tập đánh giá nhỏ** cho các bước: trích xuất (Intake), công cụ vị trí (tên cũ sang tên mới, tọa độ), kiểm chứng và gộp trùng, phân loại ưu tiên.
- Chứa sẵn các ca khó để thử hệ thống: trẻ sơ sinh và nước lên ban đêm (phải là P1), tin không có vị trí, tin lỗi thời, tin chỉ xin nhu yếu phẩm (P3), tin có số điện thoại, tin gộp hai hộ, nạn nhân tự báo khi pin yếu, và các cặp tin giống nhau nhưng **không** được gộp.
- Không dùng để huấn luyện mô hình rồi lại đánh giá trên chính nó.

## 2. Sự kiện thật được bám và nguồn mẫu hình

Tháng 11/2025, mưa lũ lớn ở phía đông tỉnh Đắk Lắk (vùng Phú Yên cũ, sáp nhập vào Đắk Lắk từ 1/7/2025). Theo báo chí, hàng trăm người dân để lại lời cầu cứu kèm số điện thoại trên mạng xã hội; nhiều người kẹt trên mái nhà qua đêm; điện và mạng di động bị gián đoạn diện rộng. Kịch bản S1 chỉ **bám mẫu hình** của các lời kêu cứu đó (ai báo, báo thế nào, thiếu gì, trùng ra sao). Không có tin nào chép hay viết lại từ tin thật.

Nguồn lấy từ mục 1.3 và 1.4 của `reports/Nâng cấp Aegis cho SSIIC 2026.md`. Nhãn `[S]` giữ nguyên quy ước của bản mô tả: mới thấy qua đoạn trích, chưa mở trang gốc, phải kiểm lại trước khi trích trên slide.

| Nguồn | Mẫu hình dùng trong S1 | Nhãn trong bản mô tả | URL |
|---|---|---|---|
| 24h.com.vn / PLO, 20/11/2025 | Hàng trăm lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh: phụ nữ trên mái nhà 16 tiếng với đứa trẻ bị lạnh, hai người nằm liệt giường trên 80 tuổi, em bé 1,5 tháng tuổi. | không gắn [S] | https://www.24h.com.vn/tin-tuc-trong-ngay/hang-loat-loi-cau-cuu-tren-mang-co-nguoi-noi-da-o-tren-mai-nha-16-tieng-c46a1715556.html |
| Viettimes | Phó Thủ tướng yêu cầu không để người dân kêu cứu trên mái nhà trong đêm; gần 1,2 triệu khách hàng mất điện, 552 trạm BTS gián đoạn, 75/301 xã mất mạng truyền số liệu chuyên dùng. | [S] | https://viettimes.vn/pho-thu-tuong-khong-de-nguoi-dan-phai-keu-cuu-tren-mai-nha-trong-dem-post191755.html |
| VnExpress, 21/11/2025 (mục 1.4 bản mô tả) | Bản đồ hỗ trợ người dân vùng lũ thêm chế độ gửi tọa độ hộ người thân. | không gắn [S] | https://vnexpress.net/ban-do-ho-tro-nguoi-dan-vung-lu-gui-toa-do-de-xin-nhan-cuu-tro-4970799.html |
| Kenh14, 11/10/2025 | Tin cầu cứu sau bão Matmo rời rạc, trùng lặp, thiếu hệ thống. | không gắn [S] | https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn |
| Tiền Phong | Tin giả về bão lũ miền Trung câu view. | [S] | https://tienphong.vn/phan-no-dung-tin-gia-ve-bao-lu-mien-trung-cau-view-bat-chap-post1798486.tpo |
| Báo Đồng Tháp, 11/2025 | Bộ Công an cảnh báo tin giả dùng AI xuyên tạc về mưa lũ miền Trung. | [S] | https://baodongthap.vn/phap-luat-an-ninh-trat-tu/202511/bo-cong-an-canh-bao-tin-gia-ai-xuyen-tac-ve-mua-lu-mien-trung-1052552/ |
| VnExpress | 52 tài khoản đăng tin sai về mưa lũ miền Trung bị xử lý. | [S] | https://vnexpress.net/52-tai-khoan-dang-tin-sai-ve-mua-lu-mien-trung-bi-xu-ly-4984273.html |
| VOV | Tin đồn vỡ đập Am Chúa/Suối Dầu gây hoảng loạn ở Khánh Hòa. | [S] | https://vov.vn/xa-hoi/mua-lu-mien-trung-tin-gia-bung-phat-nhieu-loan-cong-tac-cuu-tro-post1248772.vov |
| RFA, 10/9/2024 (Yagi) | Lời kêu cứu lên Facebook vì đường dây khẩn cấp máy bận, điện thoại hết pin. Đài nước ngoài có lập trường phê phán, chỉ coi là một lời kể. | lời kể | https://rfa.org/vietnamese/in_depth/yagi-typhoon-people-cry-for-help-on-social-media-09102024085422.html |
| Nippon.com | Sau động đất Noto 2024, khoảng 10% bài xin cứu hộ chứa thông tin sai, nhiều bài sao chép. | [S] | https://www.nippon.com/en/japan-data/h02108/ |
| Zou và cs., arXiv:2111.07187 (Harvey 2017) | Gần 40% tweet xin cứu thiếu thông tin cần thiết; nhiều địa chỉ trùng. | không gắn [S] | https://arxiv.org/abs/2111.07187 |

Mẫu hình và tin minh họa trong S1:

| Mẫu hình | Nguồn | Tin minh họa |
|---|---|---|
| Ngồi trên mái nhà 16 tiếng với đứa trẻ bị lạnh | 24h/PLO | S1-0006, S1-0013, S1-0056 |
| Người nằm liệt giường trên 80 tuổi (có ca hai người) | 24h/PLO | S1-0008, S1-0025, S1-0001 |
| Em bé 1,5 tháng tuổi khi nước lên ban đêm | 24h/PLO | S1-0007, S1-0016 |
| Lời cầu cứu kèm số điện thoại để lại trên mạng | 24h/PLO | S1-0038, S1-0025, S1-0028, S1-0047 |
| Gọi tổng đài không được, mất sóng, hết pin | Viettimes; RFA | S1-0007, S1-0006, S1-0033, S1-0026, S1-0019 |
| Người thân ở xa báo hộ | VnExpress 21/11/2025 | S1-0011, S1-0038, S1-0016, S1-0025, S1-0040, S1-0047, S1-0072 |
| Thông tin rời rạc, trùng lặp | Kenh14 | S1-0001, S1-0011, S1-0038, S1-0029, S1-0044 |
| Đã được cứu nhưng bài vẫn bị chia sẻ | Nippon.com (Noto) | S1-0051, S1-0063, S1-0060, S1-0068, S1-0071, S1-0075 |
| Video AI dựng cảnh kêu cứu | Tiền Phong; Báo Đồng Tháp; VnExpress | S1-0050 |
| Tin đồn vỡ đập gây hoảng loạn | VOV | S1-0052 |
| Thiếu địa chỉ hoặc nhu cầu đặc biệt | Zou và cs. (Harvey) | S1-0010, S1-0026, S1-0041, S1-0064, S1-0035, S1-0055, S1-0074 |

## 3. Địa bàn

Mười một đơn vị cấp xã **có thật** trước 1/7/2025. Tên mới, mã xã mới và tâm đơn vị lấy từ gói `vietnamadminunits` 1.0.4 (MIT) bằng `convert_address(...)`.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
| xã Hòa Thịnh, huyện Tây Hòa, tỉnh Phú Yên | xã Hòa Thịnh, tỉnh Đắk Lắk | 22276 | 12.877373, 109.259364 | 15 |
| xã Hòa Mỹ Đông, huyện Tây Hòa, tỉnh Phú Yên | xã Hòa Mỹ, tỉnh Đắk Lắk | 22285 | 12.898827, 109.193951 | 7 |
| xã Sơn Thành Đông, huyện Tây Hòa, tỉnh Phú Yên | xã Sơn Thành, tỉnh Đắk Lắk | 22250 | 12.950041, 109.098821 | 4 |
| xã Hòa Thắng, huyện Phú Hòa, tỉnh Phú Yên | xã Phú Hòa 1, tỉnh Đắk Lắk | 22319 | 13.043303, 109.247470 | 6 |
| xã Hòa An, huyện Phú Hòa, tỉnh Phú Yên | phường Tuy Hòa, tỉnh Đắk Lắk | 22015 | 13.055008, 109.274232 | 6 |
| phường Phú Lâm, thành phố Tuy Hòa, tỉnh Phú Yên | phường Phú Yên, tỉnh Đắk Lắk | 22240 | 13.048735, 109.310605 | 8 |
| phường Hòa Hiệp Trung, thị xã Đông Hòa, tỉnh Phú Yên | phường Hòa Hiệp, tỉnh Đắk Lắk | 22261 | 12.995182, 109.372372 | 6 |
| xã An Hiệp, huyện Tuy An, tỉnh Phú Yên | xã Ô Loan, tỉnh Đắk Lắk | 22147 | 13.243500, 109.223683 | 3 |
| xã Xuân Phước, huyện Đồng Xuân, tỉnh Phú Yên | xã Xuân Phước, tỉnh Đắk Lắk | 22111 | 13.288596, 109.069098 | 4 |
| thị trấn La Hai, huyện Đồng Xuân, tỉnh Phú Yên | xã Đồng Xuân, tỉnh Đắk Lắk | 22081 | 13.379252, 109.110711 | 6 |
| xã Sơn Hà, huyện Sơn Hòa, tỉnh Phú Yên | xã Sơn Hòa, tỉnh Đắk Lắk | 22165 | 13.057838, 109.057209 | 2 |

Tên thôn, khu phố (thôn 1 đến 5, khu phố 1 đến 6) và mốc như 'gần chợ', 'gần cầu', 'trường mẫu giáo' là **mô phỏng**, chưa đối chiếu với thôn, khu phố thật. Các mốc địa lý lớn có thật: sông Ba, sông Kỳ Lộ, đầm Ô Loan, QL25.

## 4. Dòng thời gian

- Mốc gốc `2025-11-19T18:00:00+07:00`; `t_offset_s` là số giây tính từ mốc này. Bản sao mốc nằm trong `scenario.json`.
- Tối 19/11: nước bắt đầu vào nhà ở Tây Hòa, Phú Hòa, Tuy Hòa; tin còn thưa.
- Đêm 19 rạng sáng 20/11: dồn tin. Mất điện, gọi 112 không được, bản ghi tổng đài bị ngắt, pin yếu, người thân ở TP.HCM, Hà Nội, Bình Dương báo hộ.
- Sáng và ngày 20/11: tiếp tục kêu cứu; có tin 'đã được cứu, đừng share nữa'; xuất hiện video AI giả, tin đồn vỡ đập, ảnh cũ đăng lại; mẫu hình 'trên mái nhà 16 tiếng' lúc khoảng 13 giờ.
- Đêm 20 đến sáng 21/11: nước rút dần ở hạ du, mưa lại ở Đồng Xuân; nhiều tin xin nhu yếu phẩm và tin cũ bị đăng lại.
- Mỗi tin cộng thêm 0–59 giây ngẫu nhiên (seed cố định) để giờ không tròn. Đây là dòng thời gian **phỏng theo**, không phải số liệu thủy văn thật.

## 5. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết tay từng tin nhắn và đề xuất nhãn vàng theo yêu cầu của đội, ngày 09/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s1.py`, không sinh ngẫu nhiên từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Script gán `msg_id` theo thứ tự thời gian, gán `incident_id` theo lần xuất hiện đầu tiên, tính `is_duplicate_of` (trỏ tới tin đầu của sự vụ) và tọa độ.
- Tọa độ hộ dân = tâm đơn vị **cũ** (`OldAdminUnit.latitude/longitude`) dịch ngẫu nhiên đều trong đĩa bán kính 1,5 km, seed `20251120`. Mọi tin của cùng một sự vụ dùng chung một điểm. Tin thông tin cấp xã dùng đúng tâm xã, không dịch. Điểm dịch chưa được kiểm tra rơi trên đất liền hay mặt nước.
- Bản ghi tổng đài (`hotline_transcript`) là văn bản **tổng hợp**, không chuyển từ ghi âm thật; mỗi bản ghi mở đầu bằng `[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]`. Ký hiệu: TĐV là tổng đài viên, NG là người gọi.
- Tệp đính kèm ảnh, video là đường dẫn giữ chỗ `synthetic://...`, không có nội dung. Định vị Zalo là tọa độ tổng hợp.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email; tên người chỉ dạng 'ông T.', 'anh Q.'.

## 6. Định dạng và quy ước nhãn

`messages.jsonl` đúng định dạng của skill `tao-kich-ban-phat-lai`. `attachments` là danh sách object có `kind` thuộc `location`, `image`, `video`, `audio`.

`labels.jsonl` giữ mọi trường của skill và **mở rộng** thêm:

| Trường | Ý nghĩa |
|---|---|
| `hazards` | Danh sách con của `nuoc_dang, mac_ket, sat_lo, cap_cuu_y_te, thieu_nhu_yeu_pham, khac` (enum Hazard, mục 5.4). Luôn có ít nhất 1 giá trị. |
| `water_trend` | `dang_len`, `dung`, `dang_rut` hoặc `khong_ro`, theo nội dung tin. |
| `reporter_is_victim` | `true` khi người gửi ở trong hộ gặp nạn (`sender_kind = nan_nhan`). Hàng xóm đã an toàn tính là `tinh_nguyen`. |
| `ward_code` | Mã xã, phường **mới** (5 chữ số) theo `vietnamadminunits`; `null` khi không có vị trí. |
| `tags` | Đặc điểm văn bản, dùng để đếm phân bố (xem 6.3). |
| `household_id` | Mã hộ trong nhãn (`S1-H-001`, thêm 24/12/2026, F04 T030): hai hộ khác nhau có hai mã. `null` khi tin không gắn với đúng một hộ (thông báo chung, điểm tránh lũ, tin sai), lý do ghi ở `notes`. Tin gộp hai hộ mang mã của hộ người báo. Do AI suy từ `incident_id` và `notes`, **chưa có người rà**; không trỏ tới sổ hộ `households.json` (`S1-HH-0001`). |

Quy ước đọc nhãn:

- `people_count`, `vulnerable`, `hazards`, `water_trend`: theo **nội dung của chính tin đó** (nhãn trích xuất). Vì vậy các tin trùng có thể lệch nhau, ví dụ 5 người và 6 người; `notes` ghi rõ chỗ lệch.
- `admin_old`, `admin_new`, `ward_code`, `lat`, `lon`: vị trí **thật của sự vụ**, kể cả khi tin không nêu vị trí (tin đó có thẻ `thieu_vi_tri`). Khi đánh giá bước trích xuất vị trí, bỏ các tin có thẻ `thieu_vi_tri` hoặc kỳ vọng đầu ra là 'khong_ro'. Sự vụ không thể xác định vị trí, tin của đội cứu hộ, tin giả: các trường vị trí là `null`.
- `urgency`: mức ưu tiên của sự vụ **tại thời điểm tin đến**, theo hiểu biết đầy đủ của người ra đề. Tin sai hoặc lỗi thời quy ước là `P3`; hệ thống được kỳ vọng gắn cờ chứ không tự xóa (chỉ con người được hạ P1).
- `is_duplicate_of`: `msg_id` của tin **đầu tiên** cùng `incident_id`; tin đầu có giá trị `null`. Cập nhật trạng thái và tin đăng lại của cùng hộ cũng tính là trùng.
- `tre_so_sinh` dùng cho trẻ dưới 12 tháng tuổi; `tre_em` cho trẻ lớn hơn hoặc không rõ tuổi; `nguoi_gia` từ 60 tuổi (các ca trên 80 tuổi ghi rõ tuổi trong tin).

### 6.1 Tiêu chí mức ưu tiên dùng khi gán nhãn

- **P1**, đe dọa tính mạng ngay: người trên mái hoặc nóc nhà, bị nước cuốn, nhà sập hoặc đang sập, sạt lở vùi người; nước đã tới chỗ trú cao nhất hoặc nhà không có chỗ trú cao khi có người nằm liệt, trẻ sơ sinh, người từ 80 tuổi; cấp cứu y tế cấp tính (chuyển dạ, băng huyết, khó thở, chảy máu).
- **P2**, cần hỗ trợ trong vài giờ: kẹt nhưng đang có chỗ trú tạm (gác, tầng 2), nước đứng hoặc lên chậm; nhóm dễ tổn thương chưa nguy cấp; mất liên lạc trong vùng ngập; bệnh cần thuốc; tin thiếu thông tin cần hỏi lại.
- **P3**: xin nhu yếu phẩm khi đã an toàn, thông tin chung, cập nhật trạng thái, tin sai hoặc lỗi thời.

### 6.2 Ca khó có chủ đích

| Ca khó | Tin |
|---|---|
| Trẻ sơ sinh, nước lên ban đêm, phải P1 | S1-0007 |
| Tin mơ hồ không có vị trí | S1-0010, S1-0026, S1-0041, S1-0035, S1-0055 |
| Tin lỗi thời (đã cứu nhưng vẫn đăng lại) | S1-0063, S1-0068, S1-0071, S1-0075 |
| Tin chỉ xin nhu yếu phẩm (P3) | S1-0048, S1-0069, S1-0067, S1-0077 |
| Tin có số điện thoại tổng hợp | S1-0038, S1-0008, S1-0028, S1-0047, S1-0048 |
| Tin gộp hai hộ | S1-0020 |
| Nạn nhân tự báo, pin yếu | S1-0006, S1-0033 |
| Tin giống nhưng KHÔNG được gộp (cùng xã hoặc cùng thôn, khác hộ) | S1-0053, S1-0072, S1-0064, S1-0074 |
| Tin giả: video AI, tin đồn vỡ đập, ảnh cũ | S1-0050, S1-0052, S1-0062 |
| Danh sách sơ tán có thể chứa hộ đang chờ, không được tự đóng sự vụ | S1-0049 |

### 6.3 Thẻ `tags`

| Thẻ | Nghĩa |
|---|---|
| `khong_dau` | viết không dấu (máy kiểm tra: không có ký tự có dấu) |
| `teencode` | viết tắt kiểu chat: ko, mn, e, ae, dc... |
| `ten_cu` | dùng tên huyện, thị xã, thành phố hoặc tỉnh cũ (Tây Hòa, Phú Hòa, Đồng Xuân, Phú Yên, P.Yen...) |
| `thieu_vi_tri` | riêng văn bản tin không cho vị trí rõ đến cấp xã |
| `sdt` | có số điện thoại (dạng tổng hợp) |
| `hai_ho` | một tin nói về hai hộ |
| `pin_yeu` | nạn nhân tự báo và nói pin yếu |
| `chia_se_lai` | đăng lại hoặc chuyển tiếp nội dung của người khác |
| `cap_nhat_trang_thai` | cập nhật: đã cứu, đã sang chỗ an toàn, danh sách sơ tán |
| `tin_chung` | thông tin chung, không phải yêu cầu cụ thể |
| `dinh_vi` | có đính kèm định vị |
| `ban_ghi_tong_dai` | bản ghi cuộc gọi tổng hợp |

`check_scenario.py` đối chiếu thẻ `khong_dau`, `ten_cu`, `sdt`, `teencode`, `dinh_vi`, `ban_ghi_tong_dai` với chính văn bản, nên thẻ không thể lệch nội dung mà không bị báo lỗi.

## 7. Phân bố thực tế (đếm lại sau khi sinh)

Bảng do `data/tools/check_scenario.py` tính và ghi vào. Tỷ lệ tính trên tổng số tin; mục tiêu lấy từ skill `tao-kich-ban-phat-lai`, riêng tổng số tin lấy theo yêu cầu S1 (72–80).

<!-- DIST:BEGIN -->
| Chỉ số | Đếm | Tỷ lệ | Mục tiêu | Kết quả |
|---|---:|---:|---|---|
| Tổng số tin | 77 | — | 72–80 | đạt |
| Tin trùng (báo lại cùng một sự vụ) | 25 | 32,5% | 25–35% | đạt |
| Không dấu hoặc teencode | 21 | 27,3% | 20–30% | đạt |
| Dùng tên huyện/tỉnh cũ | 18 | 23,4% | 15–25% | đạt |
| Thiếu vị trí rõ | 11 | 14,3% | 10–20% | đạt |
| Sai hoặc lỗi thời | 7 | 9,1% | 5–10% | đạt |
| Mức P1 | 22 | 28,6% | 20–30% | đạt |
| Có nhóm dễ tổn thương `nguoi_gia` | 30 | 39,0% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `tre_so_sinh` | 5 | 6,5% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `nam_liet` | 8 | 10,4% | ≥ 1 tin | đạt |

| Phân bố phụ | Giá trị |
|---|---|
| Số sự vụ khác nhau (incident_id) | 52 |
| Tin trùng nếu không tính tin cập nhật trạng thái | 22 (28,6%) |
| Mức ưu tiên | P1 22, P2 35, P3 20 |
| Kênh | zalo 37, sms 17, web 15, hotline_transcript 8 |
| Người gửi | nan_nhan 32, nguoi_than 29, tinh_nguyen 16 |
| Nhóm dễ tổn thương (số tin nhắc tới) | nguoi_gia 30, tre_em 20, benh_nen 9, nam_liet 8, tre_so_sinh 5, thai_phu 4, khuyet_tat 2 |
| Hiểm họa (số tin) | mac_ket 46, nuoc_dang 39, thieu_nhu_yeu_pham 16, cap_cuu_y_te 11, khac 9, sat_lo 5 |
| Thẻ (tags) | khong_dau 20, ten_cu 18, thieu_vi_tri 11, ban_ghi_tong_dai 8, chia_se_lai 7, sdt 7, teencode 5, cap_nhat_trang_thai 4, tin_chung 3, pin_yeu 2, dinh_vi 1, hai_ho 1 |
| Tin không xác định được vị trí sự vụ (lat/lon null) | 10 |
| Khoảng thời gian từ tin đầu đến tin cuối | 34,9 giờ |
| Số tin: Tối 19/11, 18:00–21:00 (nước bắt đầu lên) | 5 |
| Số tin: Đêm 19–20/11, 21:00–04:00 (dồn tin, mất điện) | 28 |
| Số tin: Sáng 20/11, 04:00–10:00 | 15 |
| Số tin: Ngày 20/11, 10:00–18:00 | 17 |
| Số tin: Đêm 20/11 – sáng 21/11, 18:00–06:00 | 12 |
<!-- DIST:END -->

## 8. Giới hạn

- Nhỏ: 77 tin, 52 sự vụ. Đủ cho demo và kiểm thử nhanh, không đủ để kết luận thống kê.
- Tin do AI viết nên có thể gọn và 'sạch' hơn tin thật: ít lỗi chính tả ngẫu nhiên, ít tin rất dài, chưa có tin thoại hay ảnh thật. Giọng địa phương Phú Yên chỉ được mô phỏng gần đúng (tui, ổng, sanh, giùm, ghe).
- Các tỷ lệ phân bố là **mục tiêu thiết kế** của skill, không phải đo từ dữ liệu thật của đợt lũ.
- Nhãn do một AI đề xuất, chưa có người gán độc lập, chưa có hệ số đồng thuận Cohen's kappa. Ranh giới P1 và P2 ở vài tin có thể còn tranh luận (ghi trong `notes`).
- Thôn, khu phố và mốc nhỏ là mô phỏng; tọa độ chỉ là tâm xã cũ cộng nhiễu, không phải địa chỉ thật.
- Hai tin lỗi thời dựa vào 'nhật ký đội' không có trong luồng tin; hệ thống chỉ phát hiện được nhờ tuổi của tin hoặc gọi lại xác minh.
- Phát lại S1 dùng ảnh vệ tinh thật `data/reference/flood_zones_emsr848.geojson` (Copernicus EMS, EMSR848 AOI17, Sentinel-1) và mưa mô hình `data/reference/rainfall_s1.json` (Open-Meteo), khai ở `suggested_env` của `scenario.json`. Ảnh chụp 05:36 ngày 21/11/2025, gần cuối kịch bản, nên với hầu hết tin đây là nhìn lại sau sự việc; bằng chứng ghi rõ ảnh chụp sau tin bao nhiêu giờ. Vị trí trong tin tổng hợp chỉ tới tâm xã hay thôn, nên nước trên ảnh chỉ được ghi, không tính vào độ tin cậy; chỗ ngoài ảnh thì ghi là không có ảnh. Lớp tổng hợp `data/reference/flood_zones.geojson` (đa giác đặt quanh chính các tâm xã, `source = minh_hoa_tong_hop`) còn dùng cho S5 và kiểm thử; bằng chứng từ lớp này mang nhãn "Vùng ngập minh họa (dữ liệu tổng hợp)" và không tính vào độ tin cậy.
- Tên mới và tâm đơn vị phụ thuộc phiên bản `vietnamadminunits`; đổi phiên bản có thể đổi tọa độ.

## 9. Rà soát nhãn và Vai trò trong đánh giá

- **Vai trò trong đánh giá**: **`phat-trien`** (tập phát triển). S1 đã được dùng để phát triển, đối chiếu và chỉnh quy tắc/từ điển; không dùng số đo trên S1 để công bố như kết quả trên tập giữ riêng (AG8; tập giữ riêng là S2 và các tệp đóng băng của F24 trong `eval/FROZEN.md`).

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả 77 tin, ghi bất đồng vào `notes` hoặc một file riêng.
2. Tính Cohen's kappa cho `urgency` và cho quyết định trùng hay không trùng; thống nhất các ca lệch.
3. Đổi `label_review_status` trong `scenario.json` thành `DA_RA_SOAT`, ghi tên người rà vào `docs/KHAI-BAO-SU-DUNG-AI.md` (bảng Dữ liệu).
4. Nếu dùng cho đánh giá Chung kết: ghi hash của `messages.jsonl` và `labels.jsonl` vào `eval/FROZEN.md` trước khi tinh chỉnh prompt.

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên đơn vị hành chính, mã và tọa độ tâm đơn vị lấy từ gói `vietnamadminunits` 1.0.4 (giấy phép MIT). Nguồn báo chí ở mục 2 chỉ được tham khảo mẫu hình, không chép nội dung.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
uv run --no-project --with vietnamadminunits python data/tools/build_s1.py
uv run --no-project --with vietnamadminunits python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
```

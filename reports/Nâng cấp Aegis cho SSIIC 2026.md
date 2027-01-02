# Đưa trợ lý AI điều phối cứu nạn về cấp xã

*Mô tả dự án **[Tên dự án]** dự thi HUIT SSIIC 2026 (Khoa CNTT, Trường ĐH Công Thương TP.HCM). Báo cáo tổng hợp từ sáu ghi chú nghiên cứu 01–06 trong thư mục "Nâng cấp Aegis cho SSIIC 2026"; lập ngày 09/12/2026.*

*Quy ước đọc:* **[S]** = số liệu hoặc sự kiện chỉ thấy trong trích đoạn kết quả tìm kiếm hoặc nguồn thứ cấp, chưa mở trang gốc, phải xác minh trước khi đưa lên slide (danh sách đầy đủ ở mục 14.2). **[NCC]** = số liệu do nhà cung cấp tự công bố, chưa có đánh giá độc lập. **[Mục tiêu]** = chỉ tiêu đội tự đặt, *chưa phải kết quả đo*. Mọi con số chi phí là ước tính từ giả định nêu rõ (tỷ giá giả định 26.000 đ/USD). Giấy phép phần mềm ghi theo kiểm tra trên GitHub/Hugging Face ngày 9/12/2026; đây không phải tư vấn pháp lý.

## 0. Tóm tắt điều hành: nâng cấp là thu hẹp, không phải thêm agent

Cách nâng cấp đúng cho ý tưởng "Aegis: Autonomous Multi-Agent Crisis Command" không phải là thêm agent hay giữ chữ "tự trị", mà là thu hẹp nó thành **một trợ lý hỗ trợ ra quyết định có con người phê duyệt**, đặt đúng vào khoảng trống mà các đợt lũ 2024–2025 ở Việt Nam đã phơi bày: lớp nằm giữa hàng trăm lời kêu cứu rời rạc trên Zalo, Facebook, điện thoại và chuỗi chỉ huy chính thức. Năm 2025 thiên tai làm **484 người chết và mất tích, thiệt hại 104.733 tỷ đồng** ([Tiền Phong, 1/4/2026](https://tienphong.vn/xay-dung-phao-dai-vung-chac-trong-phong-chong-thien-tai-post1832293.tpo)); trong lũ tháng 11/2025 ở Đắk Lắk người dân viết "từ chiều giờ đang gọi cứu hộ không được", còn công an tỉnh phải đăng danh sách số di động của từng cán bộ theo địa bàn ([24h/Pháp Luật TP.HCM, 20/11/2025](https://www.24h.com.vn/tin-tuc-trong-ngay/hang-loat-loi-cau-cuu-tren-mang-co-nguoi-noi-da-o-tren-mai-nha-16-tieng-c46a1715556.html)). Bản đồ cứu hộ tình nguyện ra đời chỉ sau vài giờ, nhưng chính người xây dựng thừa nhận dữ liệu **trùng lặp, lỗi thời, chưa xác minh và không nối được với 112 hay ban chỉ huy địa phương** ([Kenh14, 11/10/2025](https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn)). Bằng chứng quốc tế chỉ cùng một hướng: thử nghiệm ngẫu nhiên duy nhất về AI hỗ trợ cuộc gọi cấp cứu cho thấy mô hình nhạy hơn điều phối viên nhưng **không cải thiện kết quả**, vì phần lớn cảnh báo là báo động giả và con người bỏ qua chúng ([Blomberg và cs., JAMA Netw Open 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7788469)); tác tử AI tốt nhất chỉ đạt **53,74% so với 80,48%** của lộ trình chuẩn trên nhiệm vụ điều hành thảm họa ([DORA, NeurIPS 2026](https://arxiv.org/html/2605.11633v2)). Vì vậy [Tên dự án] dùng một quy trình có supervisor, bàn giao giữa các bước bằng đối tượng có kiểu (schema), một trạm xác minh trung tâm dựa trên đối chứng thay vì máy dò nội dung AI, chấm ưu tiên bằng quy tắc và đa tiêu chí minh bạch, để solver tối ưu quyết định phân công và lộ trình, và ghi mọi quyết định vào nhật ký chỉ ghi thêm. Đóng góp kiểm chứng được của đội là **bộ dữ liệu yêu cầu cứu nạn tiếng Việt có nhãn** cùng **trình phát lại thảm họa** để đo thời gian phân loại, mức giảm trùng lặp và độ chính xác vị trí so với nhóm người làm thủ công. Với cấu hình lai (mô hình nhỏ xử lý tất cả, mô hình lớn cho khoảng 15% ca khó), chi phí AI ước tính **khoảng 6 USD cho 1.000 yêu cầu, tức khoảng 160 đồng mỗi yêu cầu**, thấp hơn giá một tin SMS thương hiệu (650–900 đồng) ([Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing); [AMIS MISA](https://amis.misa.vn/?p=72850) [S]).

**Câu định vị một dòng:** *[Tên dự án] là trợ lý AI giúp Ban Chỉ huy Phòng thủ dân sự cấp xã và các đội cứu hộ gom, gộp trùng, kiểm chứng, xếp ưu tiên và điều phối yêu cầu cứu nạn từ Zalo, SMS, web và tổng đài — AI đề xuất, người chỉ huy quyết định — bổ sung chứ không thay thế tổng đài 112 và tổng đài 113 hợp nhất.*

Ba quyết định định hình toàn bộ hồ sơ. Thứ nhất, **tính nguyên gốc**: sản phẩm có tên mới, mã nguồn, dữ liệu, phân tích bài toán và thiết kế của đội; Aegis gốc (giải Nhì Gemini 3 Hackathon, mã nguồn không có giấy phép) chỉ được trích dẫn như công trình liên quan (mục 3.5). Thứ hai, **demo không phụ thuộc mạng hội trường**: trình phát lại thảm họa dùng dữ liệu tổng hợp bám theo dòng thời gian thật (Yagi 9/2024, lũ 10–11/2025, mưa TP.HCM 9/2026), bản đồ nền cục bộ, mô hình cục bộ và phản hồi đã lưu, có nhãn "cached/live" để trung thực. Thứ ba, **con người trong vòng quyết định là bắt buộc chứ không phải tùy chọn**: Luật Trí tuệ nhân tạo 134/2025/QH15 (hiệu lực 1/3/2026) quy định AI không được thay thế thẩm quyền quyết định của con người trong cơ quan nhà nước và cấm cản trở cơ chế giám sát của con người ([Báo Lâm Đồng, 12/2/2026](https://baolamdong.vn/nhung-noi-dung-dang-chu-y-cua-luat-tri-tue-nhan-tao-424169.html)), và một hệ thống xếp ưu tiên cứu nạn nhiều khả năng thuộc nhóm rủi ro cao.

## 1. Bài toán: người dân kêu cứu được, nhưng không ai gom kịp

### 1.1 Hai năm thiên tai nặng nhất liên tiếp, năm 2026 yên hơn nhưng không phải lý do để chủ quan

Lập luận về tính cấp thiết phải dựa trên 2024–2025 và trên mức trung bình dài hạn, không dựa trên 2026. Năm 2024 (có bão Yagi) ghi nhận **514 người chết và mất tích, thiệt hại khoảng 88.748 tỷ đồng** ([VOV](https://vov.vn/kinh-te/nam-2024-thien-tai-khoc-liet-cuc-doan-gay-thiet-hai-vo-cung-nang-ne-post1187035.vov) [S]); riêng Yagi làm 318 người chết, thiệt hại khoảng 3,3 tỷ USD ([VietNamNet](https://vietnamnet.vn/en/typhoon-yagi-killed-318-people-damage-reaches-3-3-billion-2327374.html) [S]). Năm 2025, số liệu chốt đến 31/12/2025 là **484 người chết và mất tích, 811 người bị thương, 104.733 tỷ đồng** ([Tiền Phong, 1/4/2026](https://tienphong.vn/xay-dung-phao-dai-vung-chac-trong-phong-chong-thien-tai-post1832293.tpo)); chuỗi lũ miền Trung 16/10–6/12/2025 có ít nhất 219 người chết và mất tích và lượng mưa 24 giờ kỷ lục 1.739,6 mm tại Bạch Mã ([Wikipedia, nguồn cấp ba trích Tuổi Trẻ, Nhân Dân, Thanh Niên](https://en.wikipedia.org/wiki/2025_Central_Vietnam_floods)). Mức nền dài hạn là khoảng **240 người chết và mất tích, 30.000 tỷ đồng mỗi năm** ([Tiền Phong, 12/8/2025](https://tienphong.vn/thien-tai-bao-lu-chinh-quyen-2-cap-can-go-nut-that-ung-pho-tu-co-so-post1768500.tpo)), tương đương 1–1,5% GDP giai đoạn 2006–2025 ([Thời báo Tài chính](https://thoibaotaichinhvietnam.vn/giai-doan-2006-2025-trung-binh-moi-nam-thien-tai-gay-thiet-hai-kinh-te-tuong-duong-1-15-gdp-187555.html) [S]).

Năm 2026 thì khác: tính đến 29/11/2026 có **75 người chết và mất tích, thiệt hại khoảng 4.468 tỷ đồng**, thấp nhất kể từ khi có thống kê ([Sức khỏe & Đời sống, 30/11/2026](https://suckhoedoisong.vn/mua-lon-o-trung-bo-ket-thuc-thiet-hai-do-thien-tai-tu-dau-nam-giam-manh-169261130180436942.htm)). Một bài thi viết rằng "2026 là năm thảm họa" sẽ sai và dễ bị giám khảo bắt lỗi. Cách nói trung thực là: hai trong ba năm tệ nhất hai thập kỷ là 2024 và 2025; 2026 yên hơn, và chính cơ quan chức năng cảnh báo không được chủ quan. Số liệu thường lệch giữa các ngày chốt và giữa Cục Thống kê với Bộ Nông nghiệp và Môi trường (ví dụ số 10 tháng 2026 của Cục Thống kê là 85 người, cao hơn số 11 tháng của Bộ là 75), nên mọi con số trên slide phải ghi "tính đến ngày".

| Năm | Chết/mất tích | Thiệt hại (tỷ đồng) | Nguồn | Độ tin cậy |
|---|---|---|---|---|
| 2020 | 356 | > 35.181 | [VietnamPlus](https://www.vietnamplus.vn/nhin-lai-nam-2020-mot-nam-thien-tai-khoc-liet-va-di-thuong-post683097.vnp) | [S] |
| 2021 | 108 | — | [SK&ĐS, 30/11/2026](https://suckhoedoisong.vn/mua-lon-o-trung-bo-ket-thuc-thiet-hai-do-thien-tai-tu-dau-nam-giam-manh-169261130180436942.htm) | đã đọc |
| 2022 | 175 | ~19.500 | [Báo Lào Cai](https://baolaocai.vn/thiet-hai-175-nguoi-va-gan-19500-ty-dong-do-thien-tai-trong-nam-2022-post367504.html) | [S] |
| 2024 | 514 | ~88.748 | [VOV](https://vov.vn/kinh-te/nam-2024-thien-tai-khoc-liet-cuc-doan-gay-thiet-hai-vo-cung-nang-ne-post1187035.vov) | [S] |
| 2025 | 484 | 104.733 | [Tiền Phong, 1/4/2026](https://tienphong.vn/xay-dung-phao-dai-vung-chac-trong-phong-chong-thien-tai-post1832293.tpo) | đã đọc |
| 2026 (đến 29/11) | 75 | ~4.468 | [SK&ĐS, 30/11/2026](https://suckhoedoisong.vn/mua-lon-o-trung-bo-ket-thuc-thiet-hai-do-thien-tai-tu-dau-nam-giam-manh-169261130180436942.htm) | đã đọc |

### 1.2 Móc nối TP.HCM: nguy cơ mãn tính, và tổng đài 115 đã chạm trần trong một đợt mưa

Ở TP.HCM, hiểm họa là mãn tính (triều cường cộng mưa lớn, năm nào cũng có, đỉnh ngày càng cao) chứ không phải thảm họa nhiều thương vong, nên câu chuyện mở đầu tốt nhất cho giám khảo TP.HCM là tải của tổng đài. Trong đợt mưa kéo dài **14–22/9/2026, Trung tâm Cấp cứu 115 TP.HCM nhận 15.684 cuộc gọi**, trung bình hơn 1.740 cuộc mỗi ngày (cao hơn khoảng 16% so với bình thường), điều 1.242 lượt xe; **ngày 19/9/2026 lần đầu vượt 2.000 cuộc (2.003 cuộc), mức kỷ lục**, và trung tâm phải kêu gọi người dân nói ngắn để giải phóng đường dây ([Tiền Phong, 25/9/2026](https://tienphong.vn/mua-lon-keo-dai-cap-cuu-115-tphcm-chay-may-post1879445.tpo)). Ngày thường 115 nhận khoảng 1.500 cuộc, trong đó khoảng 80% không phải cấp cứu ([Tiền Phong](https://tienphong.vn/80-cuoc-goi-den-tong-dai-115-khong-dung-muc-dich-post1843518.tpo) [S]). Đỉnh triều tháng 11/2025 đạt 1,88 m, vượt kỷ lục ở một số trạm ([Tuổi Trẻ, 13/11/2025](https://tuoitre.vn/bao-dong-trieu-cuong-o-tp-hcm-ngay-cang-cao-dinh-trieu-co-noi-1-88m-20251113160913034.htm) [S]); chín tháng đầu 2026 có hai lần triều vượt báo động III ([VietnamPlus](https://www.vietnamplus.vn/thanh-pho-ho-chi-minh-truoc-nguy-co-ngap-keo-dai-cuoi-nam-do-trieu-cuong-post1144251.vnp) [S]). Sau sáp nhập, TP.HCM có 168 phường, xã và đặc khu Côn Đảo ([VietnamPlus, 18/6/2026](https://www.vietnamplus.vn/tp-ho-chi-minh-du-kien-chi-gan-664-ty-dong-cho-phong-chong-thien-tai-post1117180.vnp)) — tức 168 ban chỉ huy cấp xã là người dùng tiềm năng ngay tại thành phố đăng cai cuộc thi. Thông điệp: chỉ một đợt mưa tăng 16% tải đã đẩy 115 lên kỷ lục; một trận lũ lớn khiến yêu cầu cứu nạn tăng nhiều lần sẽ không thể xử lý bằng tay.

### 1.3 Bằng chứng quá tải thông tin: kêu cứu tràn mạng xã hội, trùng lặp, không ai trả lời

Mẫu hình lặp lại qua mọi đợt lớn. Trong Yagi đêm 9–10/9/2024, lời kêu cứu được đăng lên trang Facebook vì đường dây khẩn cấp "máy bận", điện thoại hết pin, nhiều xã ở Lục Yên mất điện và mạng ([RFA, 10/9/2024](https://rfa.org/vietnamese/in_depth/yagi-typhoon-people-cry-for-help-on-social-media-09102024085422.html); RFA là đài nước ngoài có lập trường phê phán, chỉ nên coi là một lời kể); 9.235 trạm BTS mất liên lạc ([Báo Đầu tư](https://baodautu.vn/chinh-phu-bao-cao-quoc-hoi-tinh-hinh-thiet-hai-va-khac-phuc-hau-qua-bao-yagi-d228038.html) [S]). Lũ sau bão Matmo tại Thái Nguyên ngày 7/10/2025 khiến mạng xã hội đầy tin cầu cứu nhưng thông tin "rời rạc, trùng lặp, thiếu hệ thống", gây khó cho việc ưu tiên ([Kenh14, 11/10/2025](https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn)). Tháng 11/2025 ở phía đông Đắk Lắk (vùng Phú Yên cũ), **hàng trăm người dân để lại lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh**: một phụ nữ ngồi trên mái nhà 16 tiếng với đứa trẻ bị lạnh, hai người nằm liệt giường trên 80 tuổi, một em bé 1,5 tháng tuổi ([24h/PLO, 20/11/2025](https://www.24h.com.vn/tin-tuc-trong-ngay/hang-loat-loi-cau-cuu-tren-mang-co-nguoi-noi-da-o-tren-mai-nha-16-tieng-c46a1715556.html)). Phó Thủ tướng yêu cầu "tuyệt đối không để người dân phải kêu cứu trên mái nhà trong đêm" ([Viettimes](https://viettimes.vn/pho-thu-tuong-khong-de-nguoi-dan-phai-keu-cuu-tren-mai-nha-trong-dem-post191755.html) [S]). Cùng đợt đó, gần 1,2 triệu khách hàng mất điện, 552 trạm BTS gián đoạn và 75/301 xã mất mạng truyền số liệu chuyên dùng ([Viettimes](https://viettimes.vn/pho-thu-tuong-khong-de-nguoi-dan-phai-keu-cuu-tren-mai-nha-trong-dem-post191755.html) [S]).

Kênh thông tin còn bị nhiễu bởi tin giả. Trong Yagi, cơ quan quản lý yêu cầu Facebook gỡ 36 bài và TikTok gỡ 51 tài khoản giả mạo ([VnExpress International](https://e.vnexpress.net/news/news/fake-news-online-scams-spread-during-typhoon-yagi-4792554.html) [S]); tháng 11/2025, video AI dựng cảnh người mắc kẹt "kêu cứu" thu hút hàng triệu lượt xem và Bộ Công an phải cảnh báo ([Tiền Phong](https://tienphong.vn/phan-no-dung-tin-gia-ve-bao-lu-mien-trung-cau-view-bat-chap-post1798486.tpo) [S]; [Báo Đồng Tháp](https://baodongthap.vn/phap-luat-an-ninh-trat-tu/202511/bo-cong-an-canh-bao-tin-gia-ai-xuyen-tac-ve-mua-lu-mien-trung-1052552/) [S]), 52 tài khoản bị xử lý ([VnExpress](https://vnexpress.net/52-tai-khoan-dang-tin-sai-ve-mua-lu-mien-trung-bi-xu-ly-4984273.html) [S]), tin đồn "vỡ đập Am Chúa/Suối Dầu" gây hoảng loạn ở Khánh Hòa ([VOV](https://vov.vn/xa-hoi/mua-lu-mien-trung-tin-gia-bung-phat-nhieu-loan-cong-tac-cuu-tro-post1248772.vov) [S]). Nhật Bản đo được mức độ: sau động đất Noto 1/1/2024, khoảng **10% bài đăng xin cứu hộ (104 bài) chứa thông tin sai**, nhiều bài sao chép qua nhiều tài khoản, và có đội cứu hộ được điều đi nhưng không tìm thấy ai ([Nippon.com](https://www.nippon.com/en/japan-data/h02108/) [S]; [Sách trắng MIC 2024](https://www.soumu.go.jp/johotsusintokei/whitepaper/eng/WP2024/pdf/01-chap2_sec1.pdf) [S]).

Bão Harvey (Houston, 2017) cho số đo rõ nhất về ba kiểu thất bại mà [Tên dự án] phải giải quyết. Tổng đài 911 vốn xử lý khoảng 8.000 cuộc mỗi ngày đã nhận **hơn 56.000 cuộc trong 15 giờ**, đẩy người dân lên mạng xã hội; gần **40% tweet xin cứu thiếu thông tin cần thiết** (địa chỉ, nhu cầu đặc biệt); trong 1.667 tweet có địa chỉ đầy đủ chỉ có 1.031 địa chỉ khác nhau, còn 824 sau khi khử trùng và loại sai mã bưu chính ([Zou và cs., arXiv:2111.07187](https://arxiv.org/abs/2111.07187)); và người xin cứu **không biết yêu cầu của mình có ai nhận chưa** ([khảo sát người dùng Houston, Int. J. Digital Earth 2020](https://doaj.org/article/729e5d0ce6da462d925e2878396238eb) [S]). Thiếu thông tin, trùng lặp và không có phản hồi chính là ba điểm thiết kế cốt lõi của sản phẩm.

### 1.4 Ai chịu thiệt và vì sao xử lý thủ công không theo kịp

Người chịu thiệt trực tiếp là nạn nhân bị cô lập ban đêm, đặc biệt người già (14,2 triệu người từ 60 tuổi trở lên năm 2024, [Cục Thống kê/UNFPA](https://nso.gov.vn/wp-content/uploads/2025/12/VIE-Du-bao-DS_fs_final-1.pdf) [S]), trẻ nhỏ, người bệnh và người không có điện thoại thông minh. Vì nạn nhân mất điện và mất sóng, phần lớn yêu cầu đến **gián tiếp qua người thân ở xa**; các công cụ tình nguyện đã phải thêm chế độ "gửi tọa độ hộ người thân" ([VnExpress, 21/11/2025](https://vnexpress.net/ban-do-ho-tro-nguoi-dan-vung-lu-gui-toa-do-de-xin-nhan-cuu-tro-4970799.html)). Báo hộ là nguồn sinh ra yêu cầu trùng và yêu cầu đã lỗi thời. Người chịu thiệt gián tiếp là cán bộ cấp xã: sau ngày 1/7/2025 cả nước còn 3.321 đơn vị cấp xã ([VnEconomy](https://vneconomy.vn/sau-sap-xep-ca-nuoc-co-3-321-don-vi-hanh-chinh-cap-xa-giam-gan-67-don-vi.htm) [S]), xã rộng hơn, quyền hạn trước đây của huyện chuyển về xã, nhưng cán bộ không chuyên trách, thiếu kinh nghiệm, không có quy chế phối hợp giữa các xã khi sự cố vượt ranh giới, và báo cáo nhanh thiệt hại khó chính xác, kịp thời ([Tiền Phong, 12/8/2025](https://tienphong.vn/thien-tai-bao-lu-chinh-quyen-2-cap-can-go-nut-that-ung-pho-tu-co-so-post1768500.tpo)). Cuối cùng là đội cứu hộ tình nguyện như Đội cứu hộ khẩn cấp Đồng Xuân (Đắk Lắk), lập sau lũ 11/2025, từ 4 lên 18 thành viên với 4 ca nô, nhận yêu cầu qua bài Facebook của đội trưởng và một số điện thoại ([Tuổi Trẻ, 23/9/2026](https://tuoitre.vn/chuyen-chua-biet-ve-doi-cuu-ho-khan-cap-tu-lap-nghe-co-nguoi-gap-nan-la-phi-di-cuu-100260923162302431.htm)).

Một phép tính thô cho thấy vì sao cần máy hỗ trợ. Một nghiên cứu do NFPA tài trợ ở Mỹ ghi nhận thời gian xử lý cuộc gọi khẩn cấp trung bình 1 phút 18 giây ([NFPA Journal, 2023](https://nxtbook.com/nxtbooks/nfpa/journal_2023fall/index.php?startid=33) [S]). Nếu áp dụng cho 20.000 yêu cầu/ngày trong một đợt lũ lớn, cần khoảng 433 giờ công mỗi ngày, tương đương khoảng 54 ca 8 giờ làm việc liên tục — trước cả khi khử trùng lặp. Đây là ước tính minh họa từ số liệu nước ngoài; đội phải thay bằng **baseline người do chính đội đo** (mục 8).

## 2. Hệ thống hiện có phủ cảnh báo và tổng đài, còn trống lớp "gom – kiểm chứng – bàn giao"

### 2.1 Người dùng và các bên liên quan

Người ra quyết định là **Ban Chỉ huy Phòng thủ dân sự cấp xã**: theo Nghị định 200/2025/NĐ-CP (hiệu lực 23/8/2025), trưởng ban là Chủ tịch UBND xã, phó ban thường trực là một Phó Chủ tịch, ba phó ban còn lại là Chỉ huy trưởng quân sự xã, Trưởng công an xã và Trưởng phòng Kinh tế (cơ quan tham mưu phòng chống thiên tai); nhiệm vụ gồm chỉ huy lực lượng tại chỗ, đề xuất cấp độ phòng thủ dân sự cấp 1, chuyển tiếp cảnh báo, tiếp nhận và phân phối cứu trợ ([Luật sư Việt Nam, 11/7/2025](https://lsvn.vn/chu-tich-ubnd-xa-se-dong-thoi-la-truong-ban-ban-chi-huy-phong-thu-dan-su-tu-23-8-a160291.html)). Vì đội ngũ nhỏ và không chuyên, giao diện chính phải được thiết kế cho **bàn trực xã** (vài người, điện thoại và Zalo, ít đào tạo), không phải cho phòng điều hành cấp tỉnh.

| Nhóm | Vai trò với [Tên dự án] | Nhu cầu chính | Giai đoạn |
|---|---|---|---|
| Người dân, người thân báo hộ | Gửi yêu cầu qua kênh quen thuộc, không cài app mới | Được ghi nhận, biết trạng thái, không phải gửi lại nhiều lần | MVP (mô phỏng), thí điểm |
| Đội cứu hộ tình nguyện và lực lượng xung kích | Nhận thẻ nhiệm vụ, báo trạng thái | Vị trí chính xác, số người, nguy hiểm, đường đi khả thi | MVP (mô phỏng), thí điểm |
| Bàn trực Ban Chỉ huy PTDS cấp xã | **Người dùng chính**, duyệt hàng đợi và lệnh điều động | Hàng đợi đã gộp, đã kiểm chứng, có lý do, có trạng thái; báo cáo nhanh | MVP |
| Ban Chỉ huy PTDS tỉnh, bàn 112 tại Bộ Chỉ huy quân sự tỉnh | Bức tranh liên xã, leo thang | Tổng hợp nhiều xã, xuất dữ liệu chuẩn | Sau cuộc thi |
| Trung tâm 113 (Công an tỉnh, từ 2027) | Tích hợp hai chiều | Giao diện dữ liệu chuẩn, bảo mật | Lộ trình |
| Zalo, nhà mạng, MTTQ/Đoàn Thanh niên | Kênh, hạ tầng, nguồn lực tình nguyện | Hợp tác, dữ liệu sạch | Lộ trình |

### 2.2 Hệ thống hiện có làm được gì và chưa làm gì

| Hệ thống | Đơn vị | Đã làm | Chưa thấy bằng chứng làm | Hàm ý cho [Tên dự án] |
|---|---|---|---|---|
| Tổng đài **112** | Bộ Quốc phòng; bàn trực tại Văn phòng Ban Chỉ đạo PTDS quốc gia và Bộ CHQS tỉnh | Tiếp nhận sự cố, thiên tai, tìm kiếm cứu nạn toàn quốc, miễn phí; nhà mạng phải bảo đảm thoại, SMS, đa phương tiện tới 112; dữ liệu phải bảo mật, chỉ lưu khi cần ([Báo Lào Cai, 16/9/2025](https://baolaocai.vn/van-hanh-tong-dai-112-tiep-nhan-thong-tin-khan-cap-tren-toan-quoc-post882172.html)) | Gom tin mạng xã hội, gộp trùng đa kênh; ngày 1/4/2026 Thủ tướng còn giao tiếp tục đưa 112 vào vận hành ([Tiền Phong](https://tienphong.vn/xay-dung-phao-dai-vung-chac-trong-phong-chong-thien-tai-post1832293.tpo)) | Là đích chuyển tiếp; xuất dữ liệu theo chuẩn để bàn 112 dùng |
| **113 hợp nhất** (gộp 114, 115) | Bộ Công an | Đề án duyệt theo QĐ 1166/QĐ-TTg (29/6/2026), dự kiến khai trương quý III/2027; TP.HCM có QĐ 7292/QĐ-UBND, trung tâm 113 chính thức 2027–2028, có AI hỗ trợ, định vị người gọi, bản đồ số ([Tuổi Trẻ, 17/4/2026](https://tuoitre.vn/113-se-thanh-tong-dai-chung-cho-cap-cuu-cuu-hoa-cuu-nan-toan-quoc-202604171813556.htm); [Đại biểu Nhân dân, 3/11/2026](https://daibieunhandan.vn/tp-ho-chi-minh-tich-hop-tong-dai-khan-cap-113-114-115-thanh-tong-dai-113-10441635.html)) | 112 không nằm trong đề án gộp; hai "trục" song song | **Cửa sổ tích hợp cụ thể** cho thí điểm TP.HCM; [Tên dự án] làm lớp tiền xử lý, không cạnh tranh |
| App **Báo cháy 114** | Bộ Công an | Báo cháy kèm ảnh, video, xác thực VNeID, từ 1/2026 ([Đại biểu Nhân dân](https://daibieunhandan.vn/ra-mat-trung-tam-thong-tin-chi-huy-ket-noi-he-thong-truyen-tin-bao-su-co-phong-chay-chua-chay-ung-dung-bao-chay-114-10403854.html) [S]) | Ngoài phạm vi lũ lụt | Tham khảo luồng xác thực |
| **VNDMS** | Trung tâm Chính sách và Kỹ thuật PCTT | Hệ thống giám sát thiên tai quốc gia ([dmc.gov.vn, 15/1/2026](https://dmc.gov.vn/bai-viet/gioi-thieu-he-thong-giam-sat-thien-tai-viet-nam-vndms-voi-doan-cong-tac-cua-asean-timor-lester-va-trung-tam-aha-cd14508-32.html?lang=vi-VN)) | Không thấy chức năng tiếp nhận yêu cầu cứu nạn của dân | Nguồn lớp nguy cơ, nếu có thỏa thuận dữ liệu |
| App **Hướng dẫn phòng, chống thiên tai** | Cục Quản lý đê điều và PCTT | Hướng dẫn, phản ánh thiên tai, dự báo, liên kết VNDMS ([Tiền Phong, 15/8/2026](https://tienphong.vn/ra-mat-ung-dung-huong-dan-phong-chong-thien-tai-post1868101.html)) | Không có SOS hay điều phối | Bổ sung, không trùng |
| **Zalo**: kênh cảnh báo và bản đồ SOS | Zalo + cơ quan PCTT | Khoảng 1 tỷ tin cảnh báo trong 5 năm; bản đồ SOS (21/11/2025) chấm đỏ chuyển xanh khi bấm "Đã hỗ trợ"; trong Yagi khoảng 36.400 người liên hệ khẩn cấp qua Zalo SOS ([Người Đô Thị, 21/11/2025](https://nguoidothi.net.vn/zalo-ra-mat-ban-do-cuu-ho-khan-cap-cho-nguoi-dan-vung-lu-50725.html)) | Không thấy gộp trùng, kiểm chứng, xếp hạng ưu tiên, bàn giao cho ban chỉ huy | Kênh vào và kênh phản hồi chính; đối tác chứ không đối thủ |
| Bản đồ tình nguyện **thongtincuuho.org** | Nhóm kỹ sư tình nguyện | Dựng trong khoảng 4 giờ đêm 7/10/2025; gần 3.000 người dùng trong chưa đầy 24 giờ; AI trích địa chỉ, SĐT, tình trạng, khử trùng; bản đồ nhiệt theo mức khẩn ([Kenh14, 11/10/2025](https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn)); sau có form công khai, "điểm nóng/điểm lạnh", chia sẻ dữ liệu với MTTQ và quân đội tỉnh ([VnExpress, 21/11/2025](https://vnexpress.net/ban-do-ho-tro-nguoi-dan-vung-lu-gui-toa-do-de-xin-nhan-cuu-tro-4970799.html)) | Nhóm tự nêu: dữ liệu có thể sai, trùng, lỗi thời; chưa nối 112 hay ban chỉ huy; SĐT và địa chỉ là dữ liệu nhạy cảm cần chính sách lưu và xóa ([Kenh14](https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn)) | Chính danh sách hạn chế này là đặc tả của [Tên dự án] |
| "Giám sát thiên tai TP.HCM" | Sở Nông nghiệp và Môi trường TP.HCM | Phần mềm, CSDL và app, dự kiến vận hành 9/2026 ([Znews/VOV, 18/6/2026](https://znews.vn/tphcm-du-kien-su-dung-phan-mem-giam-sat-thien-tai-tu-thang-92026-post1660740.html)) | Chưa xác nhận đã vận hành, chưa rõ tính năng | Cần khảo sát trước thí điểm |
| IOC tỉnh, thành | Các tỉnh, Viettel, VNPT | 38 IOC tỉnh, 21 IOC đô thị (số cũ) [S]; bị phê bình là chủ yếu "dashboard" hiển thị, ít AI, dữ liệu "ốc đảo", thiếu chuẩn API chung ([VnEconomy, 7/5/2026](https://vneconomy.vn/smart-city-asia-2026-pha-bo-oc-dao-du-lieu-kien-tao-do-thi-thong-minh-ben-vung.htm)) | Xử lý yêu cầu cứu nạn có cấu trúc | Tránh làm "thêm một dashboard"; nhấn vào chuẩn dữ liệu mở |

### 2.3 Khoảng trống: không phải thiếu bản đồ, mà thiếu lớp giữa lời kêu cứu và mệnh lệnh

Trong sáu tuần cuối năm 2025 đã xuất hiện ít nhất ba bản đồ cứu hộ, một trong số đó do Zalo với hơn 80 triệu người dùng đứng sau. Khoảng trống thật là **lớp nằm giữa lời cầu cứu thô và mệnh lệnh**: gộp trùng xuyên kênh, kiểm chứng, theo dõi trạng thái không bị mất khi chuyển tiếp, và bàn giao vào chuỗi chính thức (Ban Chỉ huy PTDS xã, 112). Việc công an tỉnh phải đăng số điện thoại cá nhân của cán bộ trong đỉnh lũ cho thấy kênh chính thức không có cơ chế tiếp nhận co giãn. Đồng thời, ngày 1/12/2025 Thứ trưởng Bộ Khoa học và Công nghệ cảnh báo dữ liệu sai lệch từ bản đồ cứu hộ "tự phát" có thể gây nguy hiểm cho công tác cứu nạn ([Nông nghiệp và Môi trường](https://nongnghiepmoitruong.vn/sai-lech-tu-ban-do-cuu-ho-tu-phat-co-the-gay-nguy-hiem-d787554.html) [S]). Hai thực tế này cùng chỉ một định vị: [Tên dự án] **không phải một bản đồ tự phát nữa**, mà là công cụ của chính ban chỉ huy, có kiểm chứng và nhật ký, cung cấp dữ liệu cho 112/113 thay vì cạnh tranh với chúng. Một ràng buộc pháp lý thực tế cũng đã lộ ra: người sáng lập thongtincuuho.org cho biết "vì hạn chế về luật mạng xã hội nên mình không thể cho người dùng đăng tin trực tiếp lên website" ([Kenh14/VTC, 8/10/2025](https://kenh14.vn/hai-ban-tre-lap-website-tong-hop-hang-nghin-loi-keu-cuu-giua-mua-lu-215251008202358433.chn)), nên thiết kế kênh của sản phẩm phải dựa trên kênh mà người dân chủ động nhắn đến (mục 5.7), không dựa trên cào dữ liệu.

## 3. Thế giới đã thống nhất một phân công: AI ghi, tóm tắt, gắn cờ; con người quyết

### 3.1 Bài học lớn nhất: mô hình giỏi hơn chưa chắc đội người–máy giỏi hơn

Ở Mỹ, thị trường AI cho 911 đã hợp nhất quanh vài nền tảng: Axon mua Prepared (hoàn tất 1/10/2025) và công bố mua Carbyne ở mức định giá 625 triệu USD ([Police1, 18/11/2025](https://www.police1.com/police-products/police-technology/software/rms/axon-to-acquire-carbyne-uniting-cloud-infrastructure-and-ai-to-redefine-the-911-experience)). Các chức năng đã triển khai rộng đều hẹp: phiên âm trực tiếp, dịch, tóm tắt, chấm điểm chất lượng (QA), và trợ lý giọng nói cho đường dây **không khẩn cấp**. Ở Baltimore (khoảng 4.000 cuộc 911 mỗi ngày), Prepared nâng độ phủ QA từ khoảng 30% lên 100% cuộc gọi, nhưng **người nhận cuộc gọi vẫn chọn quy trình và xác nhận địa chỉ** ([Prepared, case study 27/1/2025](https://prepared911.com/case-studies/baltimore-911-call-processing-assistive-ai) [NCC]). Motorola tuyên bố AI của họ "luôn chỉ tư vấn, không được lập trình để thực hiện hành động có hệ quả" ([Motorola VESTA 911 Assist](https://www.motorolasolutions.com/content/dam/msi/docs/products/command-center-software/case-studies/vesta-911-assist-brochure.pdf) [S][NCC]); Hexagon viết "người dùng luôn nắm quyền, không quyết định hay phản ứng nào được tự động hóa" ([Hexagon Smart Advisor](https://hexagon.com/products/hxgn-oncall-dispatch-smart-advisor) [S][NCC]). Kết quả do cơ quan công quyền báo cáo cũng khiêm tốn và đo được: Jefferson County (Colorado) để AI xử lý tới 40% cuộc gọi đường dây hành chính, Monterey County giảm trung bình 36% ([NTIA, 17/11/2025](https://www.ntia.gov/other-publication/2025/ai-driven-transformation-9-1-1-operations); [CISA, 3/2025](https://cisa.gov/sites/default/files/2025-03/25_0328_s-n_ai-implemen-ecc_infographic_508C.pdf)). New Orleans chỉ dùng AI phân luồng trong một trường hợp rất hẹp — cuộc gọi trong bán kính 200 m quanh một vụ va chạm đã được báo, khi điều phối viên đang bận ([Northeastern Global News, 10/8/2026](https://news.northeastern.edu/2026/08/10/ai-answering-911-calls/)).

Bằng chứng mạnh nhất là thử nghiệm ngẫu nhiên có đối chứng của Corti tại Copenhagen (2018–2019): mô hình xử lý 169.049 cuộc gọi, nhạy hơn điều phối viên trong nhận diện ngừng tim ngoài bệnh viện (**85,0% so với 77,5%**) nhưng **giá trị dự báo dương chỉ 17,8% so với 55,8%**; khi có cảnh báo AI, điều phối viên nhận diện 93,1% so với 90,5% khi không có — **khác biệt không có ý nghĩa thống kê** (P = 0,15) — vì họ không tin và không làm theo cảnh báo có độ chính xác thấp ([Blomberg và cs., JAMA Network Open 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7788469)). Bài học cho [Tên dự án]: độ chính xác (precision), cách giải thích và thiết kế cảnh báo quan trọng ngang độ nhạy; một tác tử "xác minh và ưu tiên" chạy theo recall mà làm phiền người chỉ huy bằng báo động giả sẽ bị bỏ qua. Các rủi ro khác được nêu rõ: AI gộp nhầm hai sự cố khác nhau thành một, bỏ sót tín hiệu ngầm, khó với giọng địa phương ([Northeastern](https://news.northeastern.edu/2026/08/10/ai-answering-911-calls/)); NTIA ghi nhận rào cản là thiếu chuẩn quốc gia và khóa chặt nhà cung cấp, và **không có số đo thời gian tiết kiệm được** ([NTIA](https://www.ntia.gov/other-publication/2025/ai-driven-transformation-9-1-1-operations)).

### 3.2 Châu Á cho mẫu hình phù hợp hơn với Việt Nam

Mẫu hình châu Á chuyển giao tốt hơn trợ lý tổng đài Mỹ. **PetaBencana (Indonesia)** dùng bot nghe từ khóa "banjir" (lũ), trả lời và gửi đường dẫn tới một biểu mẫu ngắn có ghim bản đồ, độ sâu nước và ảnh; cơ quan cứu hộ Jakarta dùng từ khoảng 2015, BNPB tích hợp và gọi đây là "ý kiến thứ hai" bên cạnh cảm biến, đồng thời cảnh báo một báo cáo giả có thể kéo theo một chuyến trực thăng tốn kém; nền tảng mã nguồn mở CogniCity được cho là đã dùng ở Philippines, **Việt Nam** và Hồng Kông ([Rest of World, 2021](https://restofworld.org/2021/hi-im-disaster-bot/)). **SOCDA (Nhật Bản)** là chatbot thảm họa trên LINE do NIED, Weathernews và NICT phát triển, hội thoại đồng thời với nhiều người để thu báo cáo thiệt hại ([NICT](https://www.nict.go.jp/resil/topics/2023/SCODA002.pdf) [S]). **Spectee Pro** thu bài mạng xã hội, camera, dữ liệu thời tiết, cho AI lọc rồi **đội người kiểm chứng 24/7**, khoảng một phút từ lúc đăng đến lúc phát tin đã kiểm chứng, hơn 1.100 hợp đồng ([Chính phủ Nhật, KIZUNA, 3/2025](https://www.japan.go.jp/kizuna/2025/03/next-gen_disaster_tech.html) [NCC]); Spectee đã ra mắt tại Việt Nam tháng 7/2026 và trình bày tại Đà Nẵng ngày 4/12/2026, với tuyên bố dự báo đúng 80% vùng ngập khoảng 30 giờ trước đỉnh lũ ở Gia Lai — số do công ty trình bày, chưa có đánh giá độc lập ([Tiền Phong](https://tienphong.vn/ung-dung-ai-khai-thac-du-lieu-mang-xa-hoi-de-canh-bao-thien-tai-post1900084.tpo)). **Seoul** thí điểm AI tiếp nhận 119 khi quá tải: hệ thống 720 đường dây, bot xử lý tới 240 báo cáo đang chờ, nhân viên giám sát thời gian thực ([Asia Economy, 23/7/2025](https://www.asiae.co.kr/en/article/2025072309570305126) [S]). **Singapore** thử mô hình hiểu tiếng Singlish (khoảng 90% chính xác) cho SCDF, tự điền tên, tuổi, vị trí, sự cố và gợi ý câu hỏi, có người trong vòng ([SingHealth/Straits Times, 11/2024](https://www.singhealth.com.sg/news/patient-care/ai-masters-singlish-in-key-breakthrough-to-serve-healthcare-and-patients-needs)). **Ấn Độ** vận hành SACHET dựa trên chuẩn CAP ([C-DOT](https://cdot.in/cdotweb/assets/docs/products/dms/cap.pdf) [S]). **Trung Quốc** có mô hình "Jiu'an" dựa trên DeepSeek làm "bộ não" chỉ huy khẩn cấp, không công bố số đo độ chính xác ([China Daily, 16/10/2025](https://www.chinadaily.com.cn/a/202510/16/WS68f0ccf2a310f735438b5681.html)).

Kinh nghiệm cộng đồng nhân đạo hội tụ ở một điểm: phân loại dễ tự động hóa, **kiểm chứng thì không**. Ushahidi ở Haiti 2010 dùng "kiểm chứng bằng tổng hợp" — tìm nhiều nguồn độc lập mô tả cùng sự việc ở cùng nơi — và thừa nhận khó tự động hóa hoàn toàn ([Columbia Journalism Review](https://www.cjr.org/behind_the_news/the_challenge_of_verifying_cro.php) [S]).

**Bảng 3.1 — Bản đồ giải pháp quốc tế theo chức năng**

| Chức năng | Hệ thống tiêu biểu | Mức trưởng thành / bằng chứng |
|---|---|---|
| Phiên âm, dịch, tóm tắt cuộc gọi | Prepared, Carbyne (Axon), RapidSOS HARMONY, Motorola Assist | Triển khai rộng ở Mỹ; kết quả do nhà cung cấp hoặc cơ quan tự báo cáo |
| Trợ lý giọng nói cho đường dây không khẩn cấp, xử lý tràn | Aurelian, Hyper, Charleston County, Seoul 119 | Đã vận hành; giảm 36–40% cuộc gọi hành chính theo NTIA/CISA |
| Hỗ trợ quyết định trong cuộc gọi | Corti (ngừng tim), trợ lý 995 Singapore (thử nghiệm) | RCT duy nhất: không cải thiện có ý nghĩa |
| AI tình huống bên CAD | Hexagon Smart Advisor, Motorola Assist, 119 thế hệ mới Hàn Quốc (kế hoạch) | Chỉ có tuyên bố nhà cung cấp |
| Giám sát mạng xã hội + kiểm chứng | Spectee Pro, FASTALERT, NICT DISAANA/D-SUMM, AIDR | Thương mại hóa ở Nhật; AI lọc + người kiểm chứng |
| Chatbot thu báo cáo có cấu trúc | PetaBencana (CogniCity), SOCDA trên LINE, EMIC LINE Đài Loan | Đã vận hành; ít đánh giá chính thức |
| Bản đồ tình nguyện | Ushahidi, MicroMappers, Project Agos, CrowdSource Rescue | Có sức bật lớn; kiểm chứng là điểm yếu |
| Hạ tầng cảnh báo | SACHET (CAP), cell broadcast | Quy mô quốc gia |
| Mô hình dự báo, đánh giá thiệt hại | Google Flood Hub, WFP–Google SKAI | Lõi mô hình có bình duyệt (Flood Hub); SKAI mã nguồn mở |
| "Bộ não" LLM quốc gia | Jiu'an (Trung Quốc), trợ lý LLM của NCDR (Đài Loan) | Chính phủ tự báo cáo, không có số đo |

*Nguồn tổng hợp: ghi chú 03; các URL chính đã dẫn trong mục 3.1–3.2.*

**Bảng 3.2 — Theo quốc gia và mô hình vận hành**

| Quốc gia/khu vực | Chủ thể chính | Mô hình |
|---|---|---|
| Mỹ | Axon, RapidSOS, Motorola, Hexagon, Aurelian | SaaS bán cho khoảng 6.000 trung tâm; chưa có quy định riêng cho AI trong 911 |
| EU/Đan Mạch | Corti, EENA, Đạo luật AI | Dẫn dắt bởi nghiên cứu; phân loại cuộc gọi khẩn cấp và ưu tiên điều động là **rủi ro cao** (Phụ lục III, điểm 5(d)), nghĩa vụ áp dụng từ 2/12/2027 ([Annex III](https://artificialintelligenceact.eu/annex/3/); [Orrick, 7/2026](https://www.orrick.com/en/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes)) |
| Nhật Bản | NIED, NICT, Spectee, LINE/Weathernews | R&D nhà nước + dịch vụ giám sát thương mại |
| Hàn Quốc | Cục Cứu hỏa quốc gia, Seoul | AI tiếp nhận do nhà nước dẫn dắt |
| Singapore | SCDF, AI Singapore | Mô hình ngôn ngữ địa phương do nhà nước tài trợ, đang thử nghiệm |
| Indonesia | PetaBencana, BNPB | Phi lợi nhuận, mã nguồn mở, tích hợp với nhà nước |
| Ấn Độ | NDMA, C-DOT | Trung tâm cảnh báo quốc gia dựa trên CAP |
| Trung Quốc | Bộ Quản lý khẩn cấp | LLM nhà nước cho chỉ huy |

### 3.3 Mười một mẫu thiết kế chuyển giao được, và cách [Tên dự án] áp dụng

| # | Mẫu thiết kế | Bằng chứng | Áp dụng trong [Tên dự án] |
|---|---|---|---|
| 1 | Con người xác nhận mọi hành động có hệ quả | Motorola, Hexagon; Điều 14 Đạo luật AI EU ([Art. 14](https://artificialintelligenceact.eu/article/14/)) | Không lệnh điều động, không tin nhắn đại chúng nào rời hệ thống khi chưa có người duyệt có tên |
| 2 | Hỏi theo kịch bản thay vì đoán từ văn bản tự do | PetaBencana, SOCDA; Harvey: gần 40% yêu cầu thiếu thông tin | Bot hỏi 3–4 câu cố định: ở đâu (ghim/tọa độ), bao nhiêu người, ai dễ tổn thương, nước tới đâu |
| 3 | Gộp cụm theo vị trí và nội dung, gộp phải thấy được và đảo ngược được | Harvey 1.667 → 824 vị trí; cảnh báo gộp nhầm của Northeastern | Gộp theo khối không gian–thời gian + tương đồng văn bản + SĐT băm; nút "tách cụm" |
| 4 | Kiểm chứng bằng tổng hợp + độ tin nguồn + người kiểm chứng | Ushahidi, Spectee, Noto 10% tin giả | Sổ bằng chứng; chỉ gọi lại thành công mới được gắn "đã xác minh" |
| 5 | Hiển thị độ tin cậy, tối ưu cả precision | Corti RCT | Mỗi đề xuất có điểm tin cậy, lý do, bằng chứng; đo PPV của cờ ưu tiên |
| 6 | Bắt đầu từ phần rủi ro thấp, leo thang khi có dấu hiệu khẩn cấp | Jeffcom 40%, Aurelian, Seoul | Tự động chỉ ở trích xuất, gộp trùng, soạn thảo; mọi tín hiệu nguy hiểm tính mạng lên đầu hàng đợi người duyệt |
| 7 | Nhận dạng giọng nói tiếng địa phương, giữ âm thanh gốc làm hồ sơ | Singapore; ASR có thể "bịa" câu ([Careless Whisper](https://arxiv.org/abs/2402.08021) [S]) | Bản phiên âm luôn đi kèm đoạn âm thanh gốc và độ tin cậy; trường quan trọng phải đọc lại xác nhận |
| 8 | Đầu ra theo chuẩn CAP, mã vị trí mở | CAP = ITU-T X.1303 ([ITU](https://www.itu.int/en/ITU-D/Emergency-Telecommunications/Pages/Common-Alerting-Protocol-and-Call-to-Action.aspx) [S]); what3words có hồ sơ định vị sai ([The Register](https://www.theregister.com/2023/09/01/what3words_geolocation_criticism/) [S]) | Xuất CAP 1.2 XML; tọa độ + Plus Code; không phụ thuộc HXL (OCHA ngừng hỗ trợ 31/1/2026, [HDX](https://centre.humdata.org/retiring-hxl-services/) [S]) |
| 9 | Khép vòng với người xin cứu | Harvey: người xin cứu không biết có ai nhận | Mã phiếu + trạng thái qua Zalo/SMS; người dân báo "đã an toàn" để đóng phiếu |
| 10 | QA tự động và nhật ký mọi đề xuất AI và mọi lần người ghi đè | Baltimore 30% → 100% QA; nghĩa vụ ghi log của EU; khuyến nghị CISA | Nhật ký quyết định chỉ ghi thêm; báo cáo tỷ lệ chấp nhận/ghi đè |
| 11 | Dùng kênh có sẵn và mã nguồn mở, tránh lệ thuộc một nền tảng | PetaBencana mất chương trình hỗ trợ của Twitter | Nhiều kênh vào (Zalo, SMS, web, tổng đài); lõi chạy được không cần dịch vụ ngoài |

Hai cảnh báo về chuẩn: thang phân loại thương vong START/SALT dễ mã hóa nhưng có độ chính xác hạn chế (trên bệnh nhân cấp cứu người lớn, SALT đúng 52% và START 36%, với tỷ lệ phân loại thiếu không chấp nhận được, [McKee và cs., 2020](https://informahealthcare.com/doi/abs/10.1080/10903127.2019.1641579) [S]), nên nếu dùng phải gắn nhãn "tạm thời, chờ người xác nhận". Mức giá tham chiếu ở Mỹ là khoảng **40.000–350.000 USD mỗi trung tâm mỗi năm** (ví dụ Colorado Springs 170.000 USD/năm, [Colorado Politics, 23/9/2026](https://www.coloradopolitics.com/2026/09/23/ai-chatbot-begins-answering-colorado-springs-non-emergency-calls/) [S]; Onondaga 350.000 USD năm 2026, [Central Current](https://centralcurrent.org/onondaga-county-begins-using-ai-to-translate-transcribe-and-summarize-911-calls/) [S]) — đây là đối chiếu cho định vị chi phí thấp, không phải bằng chứng rằng hệ thống rẻ hơn sẽ được chấp nhận.

### 3.4 Dự án thi tương tự: người đoạt giải có kênh thật, dữ liệu riêng hoặc phần cứng

"Bảng điều khiển khủng hoảng đa tác tử" giờ là thể loại rất phổ biến: ngày 9/12/2026, tìm "disaster multi-agent" trên Devpost cho 1.618 kết quả, "emergency response agent" 1.268 ([Devpost search](https://devpost.com/software/search?query=disaster+multi-agent)). Những dự án thắng giải thường có một kênh đầu-cuối thật, dữ liệu hoặc mô hình riêng, nguồn dữ liệu chính thức trực tiếp, hoặc phần cứng; còn "có người duyệt", "hiển thị lập luận" và "điều phối đa tác tử" đã trở thành tính năng nền, không còn là điểm khác biệt.

| Dự án | Cuộc thi, giải | Làm gì | Bài học cho đội |
|---|---|---|---|
| **Aegis: Autonomous Multi-Agent Crisis Command** | Gemini 3 Hackathon (Google DeepMind, 17/12/2025–9/2/2026), **giải Nhì 20.000 USD** trong khoảng 4.500 bài ([Devpost](https://devpost.com/software/aegis-autonomous-multi-agent-crisis-command); [Gemini 3 Hackathon](https://gemini3.devpost.com/)) | 5 tác tử Gemini 3 (Coordinator, Triage, Surveillance, Logistics, Reporter) trên Next.js; 11 sự kiện kịch bản cố định ở Mỹ, Hàn, Ấn; không CSDL, không kiểm thử, "chữ ký" là HMAC cắt 16 ký tự với khóa mặc định; repo **không có giấy phép** ([GitHub](https://github.com/iamdanishm/aegis); [seed_data.json](https://github.com/iamdanishm/aegis/blob/master/src/seed/seed_data.json); [gemini-client.ts](https://github.com/iamdanishm/aegis/blob/master/src/lib/gemini-client.ts)) | Thắng nhờ trải nghiệm lập luận và trình diễn mô hình trong cuộc thi của chính hãng mô hình; "hàng nghìn tín hiệu" chỉ là lời kể, chưa được chứng minh |
| **Dispatch AI** | UC Berkeley AI Hackathon 2024, Grand Prize ([Devpost](https://devpost.com/software/dispatch-ai)) | Copilot cho điều phối viên 911: gọi thật qua Twilio, Mistral-7B tinh chỉnh trên 518 bản ghi; "điều phối viên là thẩm quyền cuối cùng" | Kênh thật + dữ liệu riêng + người quyết |
| **FirstWaveAI** | United Hacks V6, Moonshot Prize ([Devpost](https://devpost.com/software/firstwaveai)) | 6 tác tử LangGraph, triage P1–P4, có giám sát người | Đa tác tử là nền, không phải điểm cộng tự thân |
| **Crisis-Net** | HackUSF 2026, giải tài trợ ([Devpost](https://devpost.com/software/crisis-net)) | Tác tử lấy cảnh báo chính thức NWS/FEMA, có CSDL | Dữ liệu chính thức trực tiếp |
| **HOUND** | Nhiều giải, có 1st Place Overall ([Devpost](https://devpost.com/software/hound-hbuxap)) | Định vị người mắc kẹt bằng tín hiệu Wi-Fi, rover, drone | Phần cứng tạo khác biệt |
| **MySelamat** | Great Malaysia AI Hackathon 2025, giải Nhất khối sinh viên ([The Star](https://www.thestar.com.my/news/education/2025/11/02/apu-wins-with-life-saving-ai)) | SOS lũ, dữ liệu cộng đồng, chỉ đường có tính rủi ro, kiểm chứng cộng đồng; **không công bố số đo** | Bối cảnh Đông Nam Á gần Việt Nam; thiếu số đo là điểm đội có thể vượt |
| **Lifeline Relay**, **Lifeline AI**, **CrisisRoom** | Các hackathon 2026, không thấy nhãn giải ([Lifeline Relay](https://devpost.com/software/lifeline-relay-multi-agent-disaster-intelligence); [Lifeline AI](https://devpost.com/software/lifeline-ai-xwh4oi); [CrisisRoom](https://devpost.com/software/crisisroom)) | Gộp báo cáo thành cụm, phân xử khi cảm biến và người dân mâu thuẫn; CrisisRoom ghi nhận prompt "đôi khi ngụ ý cảnh báo *đã được gửi*" dù chưa gửi | Lỗi "nói là đã làm" là lý do cần policy-as-code và trạng thái do hệ thống ghi, không do LLM kể |
| **S-AegisFortis** (ĐH Phenikaa) | AIoT Developer InnoWorks 2026, **giải Nhì** (85 dự án, 32 trường) ([Tiền Phong](https://tienphong.vn/sinh-vien-phat-trien-ai-ho-tro-cuu-ho-linh-cuu-hoa-post1894407.tpo)) | AI nhiều lớp trong AIoT hỗ trợ chỉ huy, bảo vệ lính cứu hỏa; chưa công bố số đo | Cùng lĩnh vực, cùng chữ "Aegis" — lý do không dùng tên này |
| **thongtincuuho.org**, **Cứu hộ miền Trung** | Không phải cuộc thi; được vinh danh "AI vì cộng đồng" 17/10/2025 ([Thanh Niên](https://thanhnien.vn/ban-do-cuu-ho-vung-lu-duoc-ton-vinh-sang-kien-truyen-thong-ai-vi-cong-dong-185251017173947128.htm)) | Bản đồ cộng đồng; Cứu hộ miền Trung có hơn 2.500 tình nguyện viên, xác minh gần 700 trong hơn 2.000 hộ trong 10 ngày bằng gọi điện ([VietTimes](https://viettimes.vn/thuc-xuyen-dem-lam-web-cuu-ho-mien-trung-post139816.html); kho mã [Cuuhomientrung](https://github.com/Cuuhomientrung/cuuhomientrung) cho thấy đây là dự án cho lũ miền Trung **2020**, Django, không giấy phép) | **Kiểm chứng là nút cổ chai**: hàng trăm người gọi điện thủ công |

Ở Việt Nam chưa tìm thấy dự án sinh viên đoạt giải nào là hệ thống điều phối cứu nạn đa tác tử LLM; tài nguyên gần nhất là bộ 1.492 bình luận Facebook gán nhãn yếu "cầu cứu/không" ([Hugging Face](https://huggingface.co/datasets/dat201204/vietnamese-caucu-comments)) và bộ phân loại PhoBERT tự báo cáo F1 lớp cầu cứu 0,805, recall 0,909 ([Hugging Face](https://huggingface.co/dat201204/phobert-vi-caucu-classifier)). Gần như mọi dự án quốc tế nêu trên nhắm bối cảnh 911 Mỹ và không dự án nào xử lý tiếng Việt hay cấu trúc phòng thủ dân sự Việt Nam. Trên GitHub, các kho "đa tác tử LLM cho ứng phó thảm họa" đều ở mức hackathon (0–7 sao, ví dụ [ReliefNet](https://github.com/0xhaz/ReliefNet), [SwiftAid](https://github.com/mvnsneha/SwiftAid)); các nền tảng trưởng thành thì hoặc dùng giấy phép copyleft (Ushahidi AGPL-3.0, [GitHub](https://github.com/ushahidi/platform)) hoặc đã ngừng phát triển (CogniCity của PetaBencana, commit cuối 2019, [GitHub](https://github.com/urbanriskmap/cognicity-server)). Mã của thongtincuuho.org không công khai ([VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html)). Không có hệ thống tham chiếu để "nâng cấp" — đội phải tự viết phần điều phối, và điều đó cũng là bằng chứng nguyên gốc.

### 3.5 Tính nguyên gốc và tuân thủ: khác Aegis và khác S-AegisFortis ở đâu

Aegis gốc là sản phẩm **đã đoạt giải** (giải Nhì, công bố khoảng tháng 4/2026, [Gemini 3 Hackathon updates](https://gemini3.devpost.com/updates)) của **một người khác** (Danish Mansoori; toàn bộ 49 commit của "iamdanishm"), mã nguồn công khai nhưng **không có tệp giấy phép** và `package.json` đặt `"private": true` ([GitHub](https://github.com/iamdanishm/aegis)); theo thể lệ hackathon, bài dự thi vẫn là sở hữu trí tuệ của người dự thi ([Gemini 3 rules](https://gemini3.devpost.com/rules)). Thể lệ HUIT SSIIC 2026 cấm sản phẩm đã đoạt giải ở cuộc thi cùng cấp hoặc cao hơn, cấm đạo văn và cho phép BTC kiểm tra mã nguồn và dữ liệu. Vì Aegis là kết quả tìm kiếm hàng đầu theo tên, sự giống nhau rất dễ bị phát hiện. Lập trường của đội vì vậy rõ ràng: (1) **không sao chép bất kỳ dòng mã, tài sản giao diện, kịch bản dữ liệu, tên tác tử hay thuật ngữ riêng** nào của Aegis ("Protocol Zero", "Spotlight Protocol", "Civilian-to-Command"); (2) sản phẩm mang **tên mới** — không chứa chữ "Aegis", vì tên này đã bị dùng bởi ít nhất bốn dự án Devpost khác về khẩn cấp, nhiều sản phẩm thương mại và chính S-AegisFortis cùng lĩnh vực ([Devpost AEGIS HackUSF](https://devpost.com/software/aegis-autonomous-emergency-guidance-intervention-system); [Tiền Phong](https://tienphong.vn/sinh-vien-phat-trien-ai-ho-tro-cuu-ho-linh-cuu-hoa-post1894407.tpo)); (3) trích dẫn Aegis trung thực trong phần "công trình liên quan" như một nguồn cảm hứng ban đầu; (4) lưu lịch sử Git từ ngày đầu và khai báo việc dùng công cụ AI hỗ trợ lập trình theo đúng quy định của BTC; (5) **gửi email hỏi BTC** xác nhận rằng một sản phẩm mới, mã mới, lấy cảm hứng từ ý tưởng của một dự án hackathon quốc tế, không vi phạm điều khoản "đã đoạt giải" — điều mà tài liệu không tự giải quyết được.

| Khía cạnh | Aegis (Gemini 3 Hackathon) | S-AegisFortis (Phenikaa) | **[Tên dự án]** |
|---|---|---|---|
| Bài toán | "Ngăn 911 sụp đổ" khi hàng nghìn tín hiệu đổ về | An toàn lính cứu hỏa, hỗ trợ chỉ huy chữa cháy | Lớp gom–kiểm chứng–ưu tiên–bàn giao yêu cầu cứu nạn thiên tai cho Ban Chỉ huy PTDS cấp xã |
| Người dùng | "Commander" chung chung, bối cảnh Mỹ | Chỉ huy chữa cháy | Bàn trực xã, đội cứu hộ, người dân; khớp cơ cấu NĐ 200/2025 |
| Vai trò AI | "Autonomous", 5 tác tử LLM trò chuyện qua hub | AI nhiều lớp trên AIoT | Trợ lý hỗ trợ quyết định; quy trình có kiểu, quyết định sống còn do quy tắc, solver và con người |
| Đầu vào | 11 sự kiện kịch bản, tiếng Anh | Cảm biến IoT | Zalo, SMS, web, bản ghi tổng đài tiếng Việt; không dấu, teencode, địa danh cũ–mới |
| Kiểm chứng | Google Search grounding | Không rõ | Sổ bằng chứng, đối chiếu mưa/lũ/vệ tinh, gộp trùng, gọi lại xác nhận |
| Điều động | LLM Logistics gợi ý | Không rõ | Solver (VROOM, OR-Tools) trên đồ thị đường có cấm đường ngập |
| Dữ liệu, đánh giá | Không có số đo | Chưa công bố số đo | Bộ dữ liệu có nhãn, baseline người, chỉ số công bố |
| Lưu trữ, nhật ký | Không CSDL; HMAC khóa mặc định | — | CSDL, nhật ký quyết định chỉ ghi thêm, phân quyền |
| Pháp lý | Không đề cập | — | Ánh xạ Luật AI 134/2025, Luật BVDLCN 91/2025, NĐ 356/2025 |

## 4. Giải pháp: biến hàng trăm lời kêu cứu thành một hàng đợi sự vụ đã gộp, đã kiểm chứng, có trạng thái

### 4.1 Vì sao bỏ chữ "Autonomous"

Bỏ chữ "tự trị" không phải là khiêm tốn cho an toàn; đó là kết luận của bằng chứng. **Năng lực tác tử còn xa mức tin cậy cần cho quyết định sống còn**: trên DORA (515 nhiệm vụ do chuyên gia soạn, 45 thảm họa thật, 108 công cụ MCP), tác tử tốt nhất đạt 53,74% độ chính xác cuối so với 80,48% của lộ trình chuẩn; khoảng cách tăng từ khoảng 7% ở chuỗi 2–3 bước lên khoảng 56% ở chuỗi từ 11 bước; 56,3% lỗi là lỗi ghép nối chuỗi xử lý, trong đó 38,5% là nối công cụ sau vào sai đầu ra của công cụ trước ([DORA, arXiv:2605.11633](https://arxiv.org/html/2605.11633v2)). **Hệ đa tác tử hỏng chủ yếu do thiết kế và kiểm chứng**: phân loại MAST trên 1.642 vết thực thi cho thấy khoảng 44% lỗi thuộc thiết kế hệ thống, 32% do lệch pha giữa các tác tử, 24% do kiểm chứng; kiểm chứng sai hoặc thiếu chiếm 17,3% các lỗi; các tác giả kết luận chỉ kiểm tra cuối chuỗi ở mức thấp là không đủ ([Cemri và cs., NeurIPS 2025](https://arxiv.org/html/2503.13657v3)). **Thêm người vào vòng không tự động làm hệ an toàn**: RCT Corti cho thấy con người bỏ qua cảnh báo có precision thấp ([JAMA Netw Open 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7788469)); ngược lại, một RCT (bản tiền ấn phẩm) trên 44 bác sĩ đã được đào tạo AI cho thấy khi gặp gợi ý sai của LLM, độ chính xác chẩn đoán giảm 11,6 điểm phần trăm (84,9% → 73,3%) — tức thiên lệch tự động hóa (automation bias) có thật theo cả hai chiều ([medRxiv 2025](https://www.medrxiv.org/content/10.1101/2025.08.23.25334280.full.pdf) [S, chưa đối chiếu bài gốc]). Một thí nghiệm khác đo được LLM có lúc "ngụ ý cảnh báo đã được gửi" dù chưa gửi ([CrisisRoom](https://devpost.com/software/crisisroom)). Cuối cùng, **pháp luật Việt Nam yêu cầu**: khi cơ quan nhà nước dùng AI, AI không được thay thế thẩm quyền quyết định của con người, người quyết định chịu trách nhiệm cuối cùng, và cản trở cơ chế giám sát, can thiệp của con người là hành vi bị cấm ([Báo Lâm Đồng, 12/2/2026](https://baolamdong.vn/nhung-noi-dung-dang-chu-y-cua-luat-tri-tue-nhan-tao-424169.html)). Từ đó, [Tên dự án] tự định vị là **copilot hỗ trợ ra quyết định**: AI gom, cấu trúc, gộp, kiểm chứng sơ bộ, đề xuất và soạn thảo; con người phân loại cuối, phê duyệt điều động và chịu trách nhiệm — và thiết kế giao diện để chống cả hai kiểu thất bại của vòng người–máy (mục 6.4).

### 4.2 Giá trị cốt lõi

Với **bàn trực xã**, giá trị là chuyển từ "đọc từng bình luận, gọi từng số" sang **một hàng đợi sự vụ**: mỗi sự vụ là một hộ hoặc một điểm nguy hiểm đã được gộp từ nhiều tin nhắn, kèm số người, nhóm dễ tổn thương, vị trí theo cả tên xã mới và tên cũ, điểm tin cậy với bằng chứng, mức ưu tiên với lý do, đề xuất đội gần nhất có thể tới được, và trạng thái theo thời gian. Với **đội cứu hộ**, giá trị là thẻ nhiệm vụ rõ ràng thay vì một bài đăng Facebook. Với **người dân**, giá trị là được trả lời: một mã phiếu và cập nhật trạng thái, để không phải đăng lại khắp nơi — chính hành vi đăng lại sinh ra trùng lặp. Với **cấp trên**, giá trị là báo cáo tình hình soạn sẵn theo chuẩn, xuất được cho 112 và (sau này) 113. Đội **không** hứa "giảm thời gian cứu nạn X phút": giới chuyên môn quốc tế gần như không có số đo độc lập về thời gian tiết kiệm ([NTIA](https://www.ntia.gov/other-publication/2025/ai-driven-transformation-9-1-1-operations)), nên sản phẩm chỉ công bố các chỉ số tự đo được trên bộ phát lại (mục 8).

### 4.3 Hành trình người dùng

**Người dân hoặc người thân báo hộ.** Bà Hoa ở thành phố nhắn vào Zalo của Ban Chỉ huy xã (hoặc web form, SMS): "me toi o thon 3 xa X huyen Dong Xuan Phu Yen, nuoc len toi mai roi, co ba ngoai 85 tuoi" (không dấu, dùng tên huyện và tỉnh cũ trước sáp nhập). Hệ thống nhận tin (không cần cài app), bot hỏi ngắn theo kịch bản cố định những trường còn thiếu: ghim vị trí hoặc dán link Google Maps, số người, có người già/trẻ nhỏ/người bệnh không, số điện thoại của người tại chỗ, nước đang lên hay đứng. Bà nhận ngay **mã phiếu** và câu "Yêu cầu đã được ghi nhận, chưa phải xác nhận cứu hộ"; sau đó nhận cập nhật "đã xác minh", "đội X đang tới", và được hỏi "người nhà đã an toàn chưa?" để đóng phiếu. Tin nhắn do AI soạn được ghi rõ là tự động, theo yêu cầu minh bạch của Luật AI. Mọi phản hồi gửi trong cửa sổ 48 giờ miễn phí của Zalo OA ([zalo.solutions](https://zalo.solutions/oa/pricing)).

**Đội cứu hộ tình nguyện.** Đội trưởng nhận **thẻ nhiệm vụ** trên Zalo: tọa độ + Plus Code + địa chỉ mới và cũ, số người, nhóm dễ tổn thương, nguy hiểm đã biết, phương tiện đề xuất (ca nô hay đường bộ), lộ trình tránh vùng ngập (ảnh tĩnh + link mở bản đồ), số điện thoại liên hệ (chỉ hiện cho đội được giao). Bốn nút: "Nhận", "Đã tới", "Đã đưa ra an toàn", "Không tìm thấy/không tiếp cận được". Mỗi lần bấm cập nhật trạng thái sự vụ và tự động báo cho người dân.

**Bàn trực Ban Chỉ huy PTDS xã.** Màn hình chia ba vùng: hàng đợi sự vụ xếp theo ưu tiên (P1/P2/P3/"chờ người duyệt"), bản đồ (vùng ngập, sự vụ, đội), và bảng bằng chứng của sự vụ đang chọn (các tin gốc, bằng chứng thời tiết/lũ, lịch sử gọi lại, lý do điểm). Với ca nguy hiểm tính mạng, người trực **chọn mức ưu tiên của mình trước** rồi mới thấy đề xuất của AI; chỗ bất đồng được tô màu. Người trực bấm "Gọi lại xác minh" (hệ thống mở cuộc gọi và ghi kết quả), "Duyệt", "Sửa", "Tách cụm" hoặc "Gộp". Khi có nhiều sự vụ và nhiều đội, bấm "Đề xuất phân công": solver trả về phương án, người trực duyệt từng lệnh. Cuối ca, bấm "Báo cáo nhanh" để có bản tình hình tiếng Việt và tệp CAP XML.

### 4.4 Tính năng xếp hạng theo giai đoạn

| Tính năng | Vòng Loại 12/12/2026 (MVP) | Chung kết 08/01/2027 | Sau cuộc thi |
|---|---|---|---|
| Trình phát lại thảm họa (tin nhắn tổng hợp bám dòng thời gian thật) | 1 kịch bản (~60–80 tin) | 3 kịch bản (Bắc, Trung, TP.HCM), 300–1.000 tin có nhãn | Bộ công khai, có thẻ dữ liệu |
| Trích xuất có kiểu từ văn bản tiếng Việt (có dấu, không dấu, teencode) | Có (kết quả lưu sẵn + 1–2 tin chạy trực tiếp) | Có, đo F1 từng trường | Tinh chỉnh mô hình nhỏ |
| Chuẩn hóa địa chỉ cũ → mới, geocode, Plus Code | Bảng ánh xạ cho tỉnh demo | Toàn tỉnh demo + đo độ chính xác | Toàn quốc |
| Gộp trùng, gộp cụm | Có, quy tắc + tương đồng | Có, đo precision/recall gộp | Học từ dữ liệu thí điểm |
| Chấm ưu tiên quy tắc + đa tiêu chí, có lý do | Có | Có + ngưỡng từ chối (conformal) + phân tích độ nhạy trọng số | Trọng số AHP với chuyên gia |
| Sổ bằng chứng và điểm tin cậy | Đơn giản (số nguồn độc lập, vùng ngập) | Thêm thời tiết/lũ, gọi lại, lịch sử nguồn | Thêm vệ tinh, camera theo thỏa thuận |
| Giao diện bàn trực (hàng đợi, bản đồ, bằng chứng, duyệt/ghi đè) | Có | Có + "đánh giá độc lập trước" cho ca P1 | Theo phản hồi người dùng thật |
| Phân công và lộ trình | Phân công bằng VROOM (pyvroom) trên ma trận thời gian ước lượng (đường chim bay ×1,4), chưa tính đường ngập; lộ trình tránh vùng ngập dời sang GĐ1 [Mục tiêu] (ghi chú 11/12/2026, F23 T003) | VROOM phân công theo ưu tiên, kỹ năng, sức chứa; Valhalla `exclude_polygons` tránh đa giác ngập; đường bộ/ca nô | Mục tiêu rủi ro đuôi (CVaR), tái tối ưu cuốn chiếu |
| Phản hồi người dân (mã phiếu, trạng thái) | Qua bot Telegram/Zalo Bot chạy long polling | Thêm mẫu ZBS, SMS dự phòng | Zalo OA chính thức |
| Báo cáo tình hình tiếng Việt + CAP 1.2 XML | Có | Có, đối chiếu mẫu báo cáo nhanh | Kết nối 112/113 |
| Đầu vào giọng nói | 1 đoạn ghi âm phiên âm sẵn, phát lại được | faster-whisper (whisper-large-v3-turbo) hoặc PhoWhisper cục bộ, đo WER theo giọng Bắc–Trung–Nam | Tổng đài thật (Stringee) |
| Ảnh/video | Không | Mô tả ảnh + kiểm tra khớp văn bản, gắn cờ "cần người xem" | Kiểm tra tái sử dụng ảnh |
| Lớp "nơi sắp xấu đi" | Lớp tĩnh minh họa | Điểm nguy cơ theo xã từ Open-Meteo/Flood Hub/GFM (dữ liệu lưu sẵn) | Dự báo trực tiếp |
| Chế độ ONLINE/DEGRADED/OFFLINE | OFFLINE chạy được | Chuyển tự động, diễn tập rút mạng | Ứng dụng hiện trường đồng bộ khi có mạng |
| Policy-as-code + nhật ký quyết định | 3–4 quy tắc cứng + log | Bộ quy tắc đầy đủ + kiểm chứng mô hình trạng thái | Hồ sơ tuân thủ Luật AI |

## 5. Kiến trúc: quy trình có giám sát, bàn giao có kiểu, một trạm kiểm chứng trung tâm

### 5.1 Sơ đồ tổng thể

```mermaid
flowchart LR
  subgraph KENH["Kênh tiếp nhận"]
    Z["Zalo OA / Zalo Bot"]
    W["Web form / PWA<br/>(ghim GPS)"]
    S["SMS qua 4G<br/>(nhà cung cấp SMS)"]
    H["Bản ghi tổng đài<br/>(âm thanh + phiên âm)"]
    R["Trình phát lại thảm họa<br/>(demo, đánh giá)"]
  end
  Z --> GW
  W --> GW
  S --> GW
  H --> GW
  R --> GW
  GW["Cổng tiếp nhận<br/>webhook / long polling<br/>lưu bản gốc, tách PII"] --> EV[("Kho sự kiện<br/>+ hàng đợi")]
  EV --> SUP{{"Supervisor<br/>máy trạng thái có checkpoint"}}
  SUP --> INTAKE["Intake<br/>chuẩn hóa tiếng Việt, ASR,<br/>trích xuất → ExtractedRequest"]
  INTAKE --> LOC["Công cụ vị trí<br/>tên cũ→mới, geocode, Plus Code"]
  LOC --> VD["Kiểm chứng & Gộp trùng<br/>gộp cụm, sổ bằng chứng<br/>→ VerifiedIncident"]
  FC["Dữ liệu dự báo/quan trắc<br/>Open-Meteo, Flood Hub, GFM"] --> VD
  FC --> RISK["Điểm nguy cơ xấu đi<br/>theo xã"]
  VD --> TR["Triage<br/>quy tắc + đa tiêu chí<br/>+ ngưỡng từ chối → TriageDecision"]
  RISK --> TR
  TR --> UI["Bàn trực xã<br/>duyệt / sửa / gọi lại / tách-gộp"]
  UI -->|"yêu cầu phân công"| DP["Dispatch<br/>LLM diễn giải → solver quyết<br/>→ DispatchPlan (DE_XUAT)"]
  DP --> UI
  UI -->|"người chỉ huy duyệt"| OUT["Thẻ nhiệm vụ cho đội"]
  UI --> FB["Phản hồi người dân<br/>mã phiếu + trạng thái"]
  UI --> REP["Báo cáo<br/>sitrep tiếng Việt + CAP 1.2"]
  POL["Policy-as-code"] -.-> TR
  POL -.-> DP
  POL -.-> FB
  POL -.-> OUT
  SUP -.-> LOG[("Nhật ký quyết định<br/>chỉ ghi thêm")]
  UI -.-> LOG
```

Các mũi tên nét liền là luồng dữ liệu chính; nét đứt là kiểm tra chính sách và ghi nhật ký. Chỉ có ba cổng rời hệ thống (thẻ nhiệm vụ, phản hồi người dân, báo cáo), và cả ba đều đi qua người duyệt hoặc mẫu tin đã duyệt sẵn cộng bộ lọc chính sách.

### 5.2 Vì sao chọn supervisor + bàn giao có kiểu, không chọn "bầy tác tử" tự trò chuyện

Bằng chứng 2025–2026 nhất quán. Nghiên cứu có kiểm soát lớn nhất về kiến trúc tác tử (260 cấu hình, 6 bộ đánh giá, 3 họ LLM, 5 kiến trúc) cho thấy hệ đa tác tử chỉ có lợi trên việc **chia nhỏ và song song được** (tới +80,8%) và có hại trên **lập kế hoạch tuần tự** (tới −70,0%); kiến trúc không có kiểm chứng tập trung lan truyền lỗi nhiều hơn ([Kim và cs., arXiv:2512.08296 v3](https://arxiv.org/abs/2512.08296)). Anthropic báo cáo mẫu orchestrator–worker vượt tác tử đơn 90,2% trên đánh giá nghiên cứu nội bộ nhưng tốn khoảng **15 lần token** so với chat, không hợp với việc cần chia sẻ ngữ cảnh chặt, và khuyến nghị checkpoint, truy vết mọi bước, kết hợp sự linh hoạt của mô hình với rào chắn tất định ([Anthropic Engineering, 13/6/2025](https://www.anthropic.com/engineering/multi-agent-research-system)). MAST cho thấy lỗi chủ yếu nằm ở thiết kế và kiểm chứng ([Cemri và cs.](https://arxiv.org/html/2503.13657v3)); DORA cho thấy nút thắt là nối công cụ và tham số chứ không phải khung lập kế hoạch ([DORA](https://arxiv.org/html/2605.11633v2)); DisasterBench còn thấy lập luận trung gian dài dòng có thể phá vỡ yêu cầu đầu ra có cấu trúc ([arXiv:2605.27957](https://arxiv.org/abs/2605.27957)). Còn "tranh luận đa tác tử" không vượt ổn định được chain-of-thought hay self-consistency ([Zhang và cs., arXiv:2502.08788](https://arxiv.org/abs/2502.08788) [S]).

Từ đó thiết kế có năm nguyên tắc. (1) **Supervisor là máy trạng thái tất định**, không phải một LLM "quản lý": nó biết sự vụ đang ở trạng thái nào và bước kế tiếp được phép là gì. (2) **Chỉ phần song song được mới chia cho nhiều worker**: trích xuất từng tin, đối chứng từng nguồn, tóm tắt từng khu vực. (3) **Quyết định tuần tự, gắn chặt nhau** (xếp hạng, phân công, lộ trình) đặt ở một chỗ — quy tắc và solver — chứ không để các tác tử thương lượng. (4) **Kiểm chứng là một trạm riêng với bằng chứng độc lập**, không phải một "tác tử phê bình" đọc lại cùng văn bản. (5) Mọi bàn giao là **đối tượng có kiểu**, được xác thực schema và ngữ nghĩa; đối tượng không hợp lệ bị từ chối hoặc thử lại có giới hạn. Kho sự vụ dùng chung (CSDL + nhật ký sự kiện, ghi qua schema) đóng vai "bảng đen" theo nghĩa kỹ thuật; đây là suy luận thiết kế phù hợp với kết quả "kiểm chứng tập trung", chưa phải kết quả đo. Công cụ dữ liệu (thời tiết, bản đồ/định tuyến, CSDL sự vụ) được bọc thành một máy chủ **MCP** — giao thức gọi công cụ đã được dùng ở quy mô nghiên cứu trong DORA, và từ đặc tả 2026-07-28 đã chuyển sang không trạng thái ([MCP changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)); giao thức tác tử–tác tử A2A (bản ổn định v1.0) chỉ cần khi phải liên thông với hệ thống của tổ chức khác, nên để ở lộ trình ([A2A](https://github.com/a2aproject/A2A); [khảo sát giao thức, arXiv:2505.02279](https://arxiv.org/abs/2505.02279) [S]). **Hiện thực**: supervisor là một `StateGraph` của LangGraph 1.3 với các cạnh điều kiện tất định; `interrupt()` dừng trước bước điều động để người duyệt hoặc sửa; trạng thái lưu qua checkpointer (SQLite cho MVP, Postgres sau đó); mỗi nút trả về một mô hình Pydantic ([LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)). Đội không dùng thư viện `langgraph-supervisor-py` vì đã bị lưu trữ ([repo](https://github.com/langchain-ai/langgraph-supervisor-py)). Pydantic AI — có sẵn xác thực đầu ra kèm tự hỏi lại, thực thi bền vững, duyệt công cụ có người ([Pydantic AI docs](https://pydantic.dev/docs/ai/overview/)) — là phương án tương đương, nhưng chỉ chọn một khung (chi tiết ở mục 7.2).

### 5.3 Vai trò từng thành phần

| Thành phần | Đầu vào → đầu ra | Công cụ | Ai/cái gì quyết định | Quyền ghi đè |
|---|---|---|---|---|
| **Supervisor** | Sự kiện → bước kế tiếp | Máy trạng thái, hàng đợi, checkpoint | Mã tất định | Quản trị viên |
| **Intake** (đa phương thức) | Tin thô (văn bản/âm thanh/ảnh) → `ExtractedRequest` | LLM trích xuất có ràng buộc schema (kiêm khôi phục dấu, teencode); faster-whisper hoặc PhoWhisper cho giọng nói; Gemma 4 E4B cho ảnh | LLM trích xuất; validator chặn | Bàn trực sửa trường |
| **Công cụ vị trí** | Văn bản địa chỉ, ghim, link → `Location` | `vietnamadminunits` (ánh xạ 63→34 tỉnh), đa giác xã từ vietnamese-provinces-database, bộ đệm geocode, Plus Code | Tất định; LLM chỉ gợi ý khi mơ hồ | Bàn trực kéo ghim |
| **Kiểm chứng & Gộp trùng** | Nhiều `ExtractedRequest` → `VerifiedIncident` (cụm + sổ bằng chứng + điểm tin cậy) | Khối không gian–thời gian, nhúng bge-m3 + pgvector, MinHash, pHash ảnh, SĐT băm, Open-Meteo, đa giác ngập, gọi lại | Quy tắc + điểm; LLM chỉ phân xử cặp biên | Bàn trực tách/gộp, ghi kết quả gọi lại |
| **Triage** | `VerifiedIncident` + điểm nguy cơ xã → `TriageDecision` | Bộ quy tắc, điểm đa tiêu chí công khai, ngưỡng từ chối hiệu chuẩn | Quy tắc + công thức; LLM chỉ viết lý do có trích bằng chứng | Bàn trực; hạ P1 chỉ do người |
| **Dispatch** | Sự vụ đã duyệt + đội + lớp đường ngập → `DispatchPlan` (DE_XUAT) | VROOM (ưu tiên 0–100, kỹ năng, sức chứa, cửa sổ thời gian) trên ma trận OSRM; sau đó Valhalla `exclude_polygons` tránh ngập, OR-Tools cho ràng buộc tùy biến | Solver; LLM chỉ dịch chỉ thị của người thành tham số và giải thích | Người chỉ huy duyệt từng lệnh |
| **Báo cáo** | Dữ liệu CSDL → sitrep tiếng Việt + CAP XML | Mẫu báo cáo; LLM soạn văn từ số liệu đã có | Số liệu điền từ CSDL, không do LLM tự đếm | Người chỉ huy ký duyệt |
| **Phản hồi người dân** | Thay đổi trạng thái → tin nhắn | Mẫu tin đã duyệt; Zalo/SMS | Mẫu tất định | Bàn trực |
| **Dự báo "nơi sắp xấu đi"** | Dữ liệu mưa/lũ/ngập → điểm nguy cơ theo xã | Open-Meteo, Google Flood Forecasting API, GFM | Công thức minh bạch | Bàn trực thấy, không tự kích hoạt |
| **Policy-as-code** | Mọi hành động sắp thực hiện → cho phép/chặn/hỏi người | Bộ quy tắc phiên bản hóa | Tất định | Chỉ thay qua quy trình phát hành |

### 5.4 Schema bàn giao: ví dụ Pydantic và JSON

Các đoạn dưới đây là thiết kế đề xuất (chưa phải mã đã chạy), minh họa nguyên tắc "đúng cấu trúc chưa đủ, phải đúng nghĩa": ràng buộc schema giúp đầu ra hợp lệ về cấu trúc gần như 100% nhưng không bảo đảm đúng ngữ nghĩa ([Chavan, arXiv:2609.23742](https://arxiv.org/abs/2609.23742)), nên mỗi kiểu mang thêm validator ngữ nghĩa.

```python
# schemas.py — bàn giao giữa các bước (Pydantic v2). Thiết kế đề xuất.
from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, model_validator

from geo import (
    in_operating_area,
)  # kiểm tra điểm nằm trong đa giác địa bàn (PostGIS/shapely)


class Channel(str, Enum):
    ZALO = "zalo"
    SMS = "sms"
    WEB = "web"
    HOTLINE = "hotline"
    REPLAY = "replay"


class Hazard(str, Enum):
    NUOC_DANG = "nuoc_dang"
    MAC_KET = "mac_ket"
    SAT_LO = "sat_lo"
    CAP_CUU_Y_TE = "cap_cuu_y_te"
    THIEU_NHU_YEU_PHAM = "thieu_nhu_yeu_pham"
    KHAC = "khac"


Vulnerable = Literal[
    "tre_so_sinh",
    "tre_em",
    "nguoi_gia",
    "thai_phu",
    "khuyet_tat",
    "benh_nen",
    "nam_liet",
]


class Location(BaseModel):
    raw_text: str  # nguyên văn người dân viết
    lat: float | None = None
    lon: float | None = None
    plus_code: str | None = None
    commune_code: str | None = None  # mã đơn vị cấp xã sau 1/7/2025
    old_admin_text: str | None = None  # tên xã/huyện/tỉnh cũ nếu người dân dùng
    resolution: Literal["toa_do", "so_nha", "thon_to", "xa", "khong_ro"]
    confidence: float = Field(ge=0, le=1)


class ExtractedRequest(BaseModel):
    report_id: UUID
    channel: Channel
    received_at: datetime
    reporter_is_victim: bool | None  # người báo có phải người gặp nạn?
    people_count: int | None = Field(default=None, ge=1, le=500)
    vulnerable: list[Vulnerable] = []
    hazards: list[Hazard] = Field(min_length=1)
    water_trend: Literal["dang_len", "dung", "dang_rut", "khong_ro"] = "khong_ro"
    contact_ref: str | None = None  # khóa tới kho PII; KHÔNG chứa SĐT thô
    location: Location
    missing_fields: list[str] = []  # trường bot phải hỏi lại
    extraction_confidence: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def semantic_checks(self):
        loc = self.location
        if (loc.lat is None) != (loc.lon is None):
            raise ValueError("lat và lon phải cùng có hoặc cùng không")
        if loc.lat is not None and not in_operating_area(loc.lat, loc.lon):
            raise ValueError("tọa độ ngoài địa bàn: hỏi lại người dân, không tự đoán")
        if loc.resolution == "khong_ro" and "location" not in self.missing_fields:
            self.missing_fields.append("location")
        return self


class TriageDecision(BaseModel):
    incident_id: UUID
    urgency: float = Field(ge=0, le=100)  # điểm đa tiêu chí, công thức công khai
    credibility: float = Field(ge=0, le=1)  # từ sổ bằng chứng
    actionability: float = Field(ge=0, le=1)  # có vị trí dùng được + liên lạc được?
    criteria: dict[str, float]  # giá trị chuẩn hóa từng tiêu chí
    category: Literal["P1", "P2", "P3", "CHO_NGUOI_DUYET"]
    abstained: bool  # bất định vượt ngưỡng → người duyệt
    rule_hits: list[str]  # ví dụ ["R_TINH_MANG_NUOC_DANG_DEM"]
    rationale_vi: str = Field(max_length=600)  # LLM viết, phải trích evidence_ids
    evidence_ids: list[UUID] = Field(min_length=1)
    ruleset_version: str
    model_version: str

    @model_validator(mode="after")
    def p1_requires_life_rule(self):
        if self.category == "P1" and not any(
            r.startswith("R_TINH_MANG") for r in self.rule_hits
        ):
            raise ValueError(
                "P1 phải có ít nhất một quy tắc nguy hiểm tính mạng kích hoạt"
            )
        return self


class Assignment(BaseModel):
    incident_id: UUID
    team_id: UUID
    mode: Literal["duong_bo", "ca_no"]
    eta_minutes: float = Field(gt=0)
    route_ref: str  # GeoJSON lộ trình đã tránh cạnh ngập


class DispatchPlan(BaseModel):
    plan_id: UUID
    solver: Literal[
        "vroom", "ortools"
    ]  # VROOM cho MVP, OR-Tools cho ràng buộc tùy biến
    objective: Literal["thoi_gian_co_trong_so_uu_tien", "cvar95_thoi_gian"]
    closures_snapshot: str  # phiên bản lớp đường ngập đã dùng
    assignments: list[Assignment]
    unassigned: list[UUID]  # sự vụ chưa có đội → cảnh báo leo thang
    status: Literal["DE_XUAT"] = "DE_XUAT"  # chỉ người duyệt mới chuyển sang DA_DUYET
```

Một đầu ra trích xuất mẫu từ tin nhắn ở mục 4.3 (dữ liệu tổng hợp):

```json
{
  "report_id": "1b6f2c1e-0000-4000-8000-000000000042",
  "channel": "zalo",
  "received_at": "2025-11-20T21:14:05+07:00",
  "reporter_is_victim": false,
  "people_count": 4,
  "vulnerable": ["nguoi_gia"],
  "hazards": ["nuoc_dang", "mac_ket"],
  "water_trend": "dang_len",
  "contact_ref": "pii://contact/8842",
  "location": {
    "raw_text": "thon 3 xa X huyen Dong Xuan Phu Yen",
    "lat": null, "lon": null, "plus_code": null,
    "commune_code": "<mã xã mới tra từ bảng ánh xạ>",
    "old_admin_text": "xã X, huyện Đồng Xuân, tỉnh Phú Yên (trước 1/7/2025)",
    "resolution": "thon_to",
    "confidence": 0.62
  },
  "missing_fields": ["location.pin", "contact_tai_cho"],
  "extraction_confidence": 0.81
}
```

Và một mục sổ bằng chứng của sự vụ đã gộp từ ba tin:

```json
{
  "incident_id": "inc-0017",
  "report_ids": ["rep-0042", "rep-0051", "rep-0077"],
  "independent_sources": 2,
  "evidence": [
    {"id": "ev-1", "type": "bao_cao_doc_lap", "detail": "2 số điện thoại khác nhau; 1 tin là bài chia sẻ lại nên không tính"},
    {"id": "ev-2", "type": "vung_ngap", "detail": "điểm nằm trong đa giác ngập đã lưu", "source": "Copernicus EMS EMSR848 (bản lưu)"},
    {"id": "ev-3", "type": "mua", "detail": "lượng mưa 6 giờ qua vượt ngưỡng cấu hình", "source": "Open-Meteo (bản lưu)"},
    {"id": "ev-4", "type": "goi_lai", "result": "chua_lien_lac_duoc", "at": "2025-11-20T21:32:00+07:00"}
  ],
  "credibility": 0.71,
  "status": "UNCONFIRMED"
}
```

Bộ quy tắc policy-as-code (phiên bản hóa, chạy ngoài mô hình, theo tinh thần AgentSpec — ngôn ngữ quy tắc kích hoạt–điều kiện–hành động chạy lúc thực thi, [arXiv:2503.18666](https://arxiv.org/abs/2503.18666)) có ít nhất các luật cứng sau: không lệnh điều động nào rời hệ thống khi thiếu `approver_id` của một người có vai trò chỉ huy; mức P1 chỉ được hạ bởi người, kèm lý do; trạng thái `CONFIRMED` chỉ được đặt khi có bằng chứng loại `goi_lai` thành công; không định tuyến khi sự vụ chưa qua bước kiểm chứng (kể cả kết quả "chưa xác minh"); mọi tin nhắn gửi người dân phải dùng mẫu đã duyệt và có nhãn "tin tự động"; không bao giờ tự loại bỏ một yêu cầu có dấu hiệu nguy hiểm tính mạng chỉ vì điểm tin cậy thấp.

### 5.5 Vòng đời sự vụ và các bất biến kiểm chứng được

```mermaid
stateDiagram-v2
  state "Đã tiếp nhận" as RECEIVED
  state "Đã chuẩn hóa" as NORMALISED
  state "Thiếu thông tin - đang hỏi lại" as NEED_INFO
  state "Đã gộp cụm" as CLUSTERED
  state "Chưa xác minh (vẫn hiển thị)" as UNCONFIRMED
  state "Đã xác minh (gọi lại)" as CONFIRMED
  state "Đã xếp ưu tiên" as TRIAGED
  state "Chờ người duyệt" as REVIEW
  state "Đề xuất điều động" as PROPOSED
  state "Đã giao đội" as ASSIGNED
  state "Đang tiếp cận" as EN_ROUTE
  state "Đã an toàn - đóng" as RESOLVED
  state "Quá hạn - cần xác nhận lại" as STALE
  [*] --> RECEIVED
  RECEIVED --> NORMALISED
  NORMALISED --> NEED_INFO: thiếu vị trí hoặc liên lạc
  NEED_INFO --> NORMALISED: người dân bổ sung
  NORMALISED --> CLUSTERED
  CLUSTERED --> UNCONFIRMED
  UNCONFIRMED --> CONFIRMED: gọi lại thành công
  UNCONFIRMED --> TRIAGED
  CONFIRMED --> TRIAGED
  TRIAGED --> REVIEW: bất định vượt ngưỡng
  REVIEW --> TRIAGED: người duyệt quyết
  TRIAGED --> PROPOSED: solver đề xuất
  PROPOSED --> ASSIGNED: chỉ huy phê duyệt
  ASSIGNED --> EN_ROUTE: đội bấm Nhận
  EN_ROUTE --> RESOLVED: đội báo đã an toàn
  TRIAGED --> STALE: quá thời hạn không cập nhật
  STALE --> TRIAGED: xác nhận còn nguy hiểm
  STALE --> RESOLVED: người dân báo an toàn
  RESOLVED --> [*]
```

Các bất biến của máy trạng thái là thứ có thể kiểm tra tự động và, ở mức nâng cao, kiểm chứng mô hình bằng TLA+ hoặc NuSMV — hướng mà giới nghiên cứu coi là khả thi khi máy trạng thái nhỏ và rõ ([Ramani và cs., arXiv:2510.03469](https://arxiv.org/abs/2510.03469) [S]): "không bao giờ `ASSIGNED` khi chưa qua `PROPOSED` có người duyệt", "không bao giờ `CONFIRMED` mà không có bằng chứng gọi lại", "mọi sự vụ P1 cuối cùng phải `ASSIGNED` hoặc được leo thang trong T phút", "sự vụ do người thân báo phải qua `STALE` nếu sau X giờ không có xác nhận mới". Trường `reporter_is_victim` và thời điểm xác nhận cuối là lý do hệ thống biết khi nào yêu cầu đã cũ — vấn đề mà nhóm Cứu hộ miền Trung gặp khi hơn 60% yêu cầu sau đó được xác nhận đã an toàn ([VietTimes](https://viettimes.vn/thuc-xuyen-dem-lam-web-cuu-ho-mien-trung-post139816.html)).

### 5.6 Mô hình dữ liệu chính

```mermaid
erDiagram
  REPORTER ||--o{ REPORT : "gửi"
  REPORT }o--|| INCIDENT : "được gộp vào"
  REPORT ||--o{ MEDIA : "đính kèm"
  INCIDENT ||--o{ EVIDENCE : "có bằng chứng"
  INCIDENT ||--o{ TRIAGE_DECISION : "được chấm"
  INCIDENT ||--o{ ASSIGNMENT : "được giao"
  TEAM ||--o{ ASSIGNMENT : "nhận"
  ASSIGNMENT ||--o{ STATUS_UPDATE : "cập nhật"
  INCIDENT ||--o{ NOTIFICATION : "phản hồi dân"
  INCIDENT }o--|| ADMIN_UNIT : "thuộc xã"
  ADMIN_UNIT ||--o{ ADMIN_ALIAS : "có tên cũ"
  ADMIN_UNIT ||--o{ HAZARD_SNAPSHOT : "lớp nguy cơ"
  APP_USER ||--o{ AUDIT_LOG : "thực hiện"
  INCIDENT ||--o{ AUDIT_LOG : "được ghi"
  REPORT {
    uuid id PK
    string channel
    datetime received_at
    text raw_text
    string pii_ref
    json extracted
    float extraction_confidence
  }
  REPORTER {
    uuid id PK
    string phone_hash
    bool is_victim
    int trust_history
  }
  INCIDENT {
    uuid id PK
    string state
    geometry point
    string commune_code FK
    int people_count
    string vulnerable_flags
    float credibility
    datetime last_confirmed_at
  }
  EVIDENCE {
    uuid id PK
    uuid incident_id FK
    string type
    string source
    json detail
  }
  TRIAGE_DECISION {
    uuid id PK
    uuid incident_id FK
    string category
    float urgency
    bool abstained
    string ruleset_version
    string model_version
  }
  TEAM {
    uuid id PK
    string name
    string mode
    int capacity
    geometry position
  }
  ASSIGNMENT {
    uuid id PK
    uuid incident_id FK
    uuid team_id FK
    uuid approver_id FK
    string route_ref
  }
  ADMIN_UNIT {
    string commune_code PK
    string name_new
    string province_new
    geometry boundary
  }
  ADMIN_ALIAS {
    string alias_text
    string old_district
    string old_province
    string commune_code FK
  }
  AUDIT_LOG {
    bigint seq PK
    datetime at
    string actor
    string action
    json payload
    string prev_hash
  }
```

Ba lựa chọn mô hình dữ liệu đáng nói trước giám khảo. **Tách `REPORT` và `INCIDENT`**: mỗi tin nhắn giữ nguyên làm hồ sơ gốc, sự vụ là cụm có thể tách–gộp lại mà không mất dấu; số tin trong cụm vừa là tín hiệu tin cậy vừa là tín hiệu mức độ. **Bảng `ADMIN_ALIAS`**: người dân sẽ còn viết tên huyện và tỉnh cũ nhiều năm (tháng 11/2025 nạn nhân vẫn ghi "Phú Yên" dù đã nhập vào Đắk Lắk, [24h/PLO](https://www.24h.com.vn/tin-tuc-trong-ngay/hang-loat-loi-cau-cuu-tren-mang-co-nguoi-noi-da-o-tren-mai-nha-16-tieng-c46a1715556.html)); bảng ánh xạ được nạp từ cơ sở dữ liệu đơn vị hành chính mã nguồn mở theo dõi các đơn vị mới ([vietnamese-provinces-database](https://github.com/ThangLeQuoc/vietnamese-provinces-database/releases)). **`AUDIT_LOG` dạng chuỗi băm** (mỗi bản ghi chứa băm của bản ghi trước): khác với "chữ ký" HMAC cắt ngắn dùng khóa mặc định của Aegis, nhật ký này cho phép phát hiện sửa xóa, ghi đầu vào, phiên bản mô hình và bộ quy tắc, kết quả solver và người duyệt.

### 5.7 Kênh tích hợp: chủ động nhận tin, không cào dữ liệu

| Kênh | Cách tích hợp | Chi phí tham khảo | Dùng cho | Ràng buộc |
|---|---|---|---|---|
| **Zalo Official Account** | Webhook nhận tin (văn bản; ảnh/âm thanh/vị trí theo tài liệu bên thứ ba), API gửi tin | Gói Tăng trưởng 1,4 triệu đ/6 tháng hoặc 2,5 triệu đ/năm (100 yêu cầu/phút); Toàn diện 6 triệu đ/năm (2.000 yêu cầu/phút); trả lời trong 48 giờ miễn phí ([zalo.solutions](https://zalo.solutions/oa/pricing)) | Kênh sản xuất khi thí điểm | Từ 1/6/2026 Open API chỉ có ở gói trả phí; OA phải xác thực; gửi API chỉ trong 7 ngày sau tương tác ([QUASA, 12/11/2026](https://quasa.io/vi/media/chon-goi-zalo-oa-the-nao-khi-api-chi-mo-tu-tang-truong)) |
| **Mẫu tin ZBS** (trước là ZNS) | Gửi chủ động theo SĐT/UID bằng mẫu đã duyệt | 200 đ/tin (chưa VAT) cho loại thường ([zalo.solutions/zns](https://zalo.solutions/zns/pricing)) | Báo trạng thái ngoài cửa sổ 48 giờ | Mẫu phải được Zalo duyệt trước mùa bão (thường mất vài ngày) |
| **Zalo Bot Platform** | API kiểu Telegram, `getUpdates` long polling, không cần URL công khai ([tài liệu, bản sao Context7](https://context7.com/websites/bot_zaloplatforms/llms.txt?tokens=10000)) | Chưa thấy công bố | **Demo tại hội trường** qua 4G | Không liệt kê sự kiện vị trí → nhận ghim qua link web |
| **Telegram bot** | Long polling | Miễn phí (cần kiểm tra lại giới hạn) | Dự phòng demo | Ít người Việt lớn tuổi dùng |
| **Web form / PWA** | Form có nút lấy GPS, dán link Google Maps, gửi hộ người thân | Hạ tầng web | Demo, thí điểm | Cần mạng di động |
| **SMS qua 4G** | Nhà cung cấp SMS (API có ước tính giá trước khi gửi) | SMS thương hiệu khoảng 650–900 đ/tin ([AMIS MISA](https://amis.misa.vn/?p=72850) [S]) | Dự phòng cho người không dùng Zalo | 2G đã tắt toàn quốc từ 15/9/2026, máy chỉ 2G không còn nhắn/gọi được ([VietnamPlus](https://www.vietnamplus.vn/nha-mang-se-chinh-thuc-tat-song-2g-tren-toan-quoc-tu-0-gio-ngay-169-post1136201.vnp) [S]) |
| **Tổng đài/ghi âm** | Bản ghi cuộc gọi → PhoWhisper → Intake | Stringee gói miễn phí 1.500 phút, 4 cuộc đồng thời ([Stringee](https://stringee.com/en/pricing-call)) | Lộ trình; demo bằng ghi âm có đồng ý | Không có ghi âm 112/114/115 công khai |
| **Trang Facebook của chính đơn vị** | Bình luận dưới bài của trang, Messenger (cửa sổ 24 giờ) | — | Theo mẫu thongtincuuho.org | Đọc trang người khác cần App Review; Meta cấm thu thập tự động ngoài API ([Meta](https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection)) |
| **Xuất cho 112/113** | CAP 1.2 XML + JSON | — | Lộ trình | Cần quy định kết nối, chưa tìm thấy |

### 5.8 Thiết kế chống mất mạng

Lũ lụt cắt điện và mạng đúng lúc cần hệ thống nhất, nên khả năng chịu lỗi là yêu cầu chức năng chứ không phải tính năng phụ. Hệ thống có ba chế độ sau một công tắc: **ONLINE** (mô hình đám mây + API trực tiếp), **DEGRADED** (mô hình đám mây qua 4G, bản đồ cục bộ, dữ liệu môi trường lưu sẵn) và **OFFLINE** (Gemma 4 E4B qua Ollama cho văn bản và ảnh, faster-whisper hoặc PhoWhisper cho giọng nói, bộ đệm). Bản đồ nền là tệp PMTiles cắt theo khung tỉnh, phục vụ từ máy cục bộ, vì tệp PMTiles đặt trên mạng vẫn cần yêu cầu HTTP range ([Protomaps](https://docs.protomaps.com/guide/getting-started)). Geocode và lộ trình cho mọi địa chỉ kịch bản được tính sẵn; phản hồi mô hình được đệm theo băm của prompt và đầu vào, hiển thị nhãn "cached/live". Theo ước tính blog, một mô hình 8B lượng tử Q4 dùng khoảng 6 GB RAM và chạy 8–15 token/giây trên CPU laptop ([PromptQuorum](https://www.promptquorum.com/prompt-bites/best-local-llm-16gb-ram-laptop) [S]), tức một lần trích xuất 300 token mất 20–40 giây, nên demo chỉ chạy trực tiếp cục bộ một hai tin, phần còn lại dùng kết quả đã lưu. Thẻ mô hình Gemma 4 không nhắc tiếng Việt và hỗ trợ âm thanh của gemma4 qua Ollama chưa rõ ([HF](https://huggingface.co/google/gemma-4-E4B-it); [Ollama](https://ollama.com/library/gemma4)), nên giọng nói ngoại tuyến đi qua faster-whisper và chất lượng tiếng Việt của mô hình cục bộ phải đo trên tập của đội. Ở thực địa, ứng dụng hiện trường xếp hàng thao tác khi mất sóng và đồng bộ khi có lại; người dân không có Zalo dùng SMS qua 4G hoặc gọi 112 như bình thường.

### 5.9 Bảo mật và quyền riêng tư

Tin cầu cứu chứa họ tên, số điện thoại, địa chỉ nhà và tình trạng sức khỏe — dữ liệu cá nhân mà bộ dữ liệu cộng đồng duy nhất cũng cảnh báo là có trong văn bản ([Hugging Face](https://huggingface.co/datasets/dat201204/vietnamese-caucu-comments)). Thiết kế: (a) **kho PII tách riêng**, mã hóa, chỉ bàn trực và đội được giao thấy số điện thoại; các bước AI chỉ nhận `contact_ref`; (b) **che PII trước khi gọi API mô hình nước ngoài**, và có đường chạy mô hình cục bộ cho đơn vị không cho chuyển dữ liệu ra nước ngoài (API Claude chỉ có tùy chọn lưu trú dữ liệu ở Mỹ, không có vùng Việt Nam, [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)); (c) **lưu trữ tại Việt Nam** cho dữ liệu gốc; nhật ký hệ thống giữ tối thiểu 12 tháng theo hướng của Nghị định 53/2022 ([văn bản](https://vbpl.vn/TW/Lists/vbpq/Attachments/180306/53.2022.ND.CP.doc) [S]) nhưng dùng mã định danh giả; (d) **chính sách lưu giữ** — PII xóa sau một thời hạn kể từ khi đóng sự vụ (thời hạn cụ thể chờ tư vấn pháp lý), phù hợp tinh thần "chỉ lưu khi cần" của quy chế 112 ([Báo Lào Cai](https://baolaocai.vn/van-hanh-tong-dai-112-tiep-nhan-thong-tin-khan-cap-tren-toan-quoc-post882172.html)); (e) **kênh tiếp nhận khiếu nại** và kiểm tra tuân thủ định kỳ — chính là "cơ chế giám sát" mà Điều 19 khoản 2 Luật Bảo vệ dữ liệu cá nhân đòi hỏi khi xử lý không cần đồng ý trong tình huống khẩn cấp ([Luật sư Việt Nam, 28/12/2025](https://lsvn.vn/cac-truong-hop-xu-ly-du-lieu-ca-nhan-khong-can-su-dong-y-cua-chu-the-tu-01-01-2026-a167690.html)); (f) **chống chèn lệnh (prompt injection)**: văn bản người dân luôn là dữ liệu, không là chỉ thị; LLM không có công cụ gửi tin hay ra lệnh trực tiếp, chỉ trả về đối tượng có kiểu để mã tất định xử lý; (g) phân quyền theo vai trò, xác thực hai lớp cho tài khoản chỉ huy, và kế hoạch đối phó giả mạo bằng AI (deepfake, giả danh) theo khuyến nghị của CISA cho trung tâm khẩn cấp ([CISA](https://cisa.gov/sites/default/files/2025-03/25_0328_s-n_ai-implemen-ecc_infographic_508C.pdf)).

## 6. Smart & Innovation: cái mới nằm ở dữ liệu tiếng Việt, chuỗi quyết định kiểm chứng được và số đo công khai

### 6.1 Cái gì thật sự mới so với công trình trước

Đa tác tử, vết lập luận, nút "người duyệt" và bản đồ tối kiểu chiến thuật **không còn là điểm khác biệt** — chúng có trong hầu hết dự án 2026 đã khảo sát (mục 3.4). Điểm mới của [Tên dự án] nằm ở tám chỗ mà cả dự án hackathon lẫn công cụ tình nguyện Việt Nam đều chưa có bằng chứng làm được:

| # | Điểm mới | Dự án hackathon (Aegis và tương tự) | Công cụ tình nguyện Việt Nam | [Tên dự án] |
|---|---|---|---|---|
| 1 | Đầu vào tiếng Việt thực tế: không dấu, teencode, phương ngữ, tên đơn vị hành chính cũ–mới | Không xử lý tiếng Việt | Trích xuất AI, chưa công bố độ chính xác | Bộ chuẩn hóa + bảng ánh xạ cũ→mới, **đo riêng** trên biến thể không dấu/teencode |
| 2 | Gộp trùng xuyên kênh có thể tách–gộp lại, phân biệt người báo và nạn nhân, hạn xác nhận lại | Gộp cụm (Lifeline AI), không đo | Có khử trùng, không công bố tỷ lệ | Đo precision gộp (gộp nhầm là nguy hiểm) và tỷ lệ giảm hàng đợi |
| 3 | Kiểm chứng bằng sổ bằng chứng, chỉ gọi lại mới được "xác minh" | Google Search grounding | Gọi điện thủ công hàng trăm người | Tự động gom bằng chứng, người chỉ gọi những ca cần thiết |
| 4 | Ưu tiên minh bạch: quy tắc + đa tiêu chí công khai trọng số, có ngưỡng từ chối | LLM tự xếp | Bản đồ nhiệt theo mức khẩn | Công thức công khai, phân tích độ nhạy, đo phân loại thiếu/thừa |
| 5 | Solver quyết phân công và lộ trình tránh đường ngập | LLM "Logistics" gợi ý | Không có | VROOM/OR-Tools, ràng buộc cứng, kiểm thử ràng buộc |
| 6 | Khép vòng với người xin cứu | Không có | Zalo SOS đổi màu điểm khi "đã hỗ trợ" | Mã phiếu, trạng thái, xác nhận an toàn để đóng phiếu |
| 7 | Đánh giá có số đo trên bộ dữ liệu có nhãn + baseline người | Không có số đo | Không có số đo | Bộ dữ liệu tiếng Việt có nhãn, trình phát lại, chỉ số công bố (mục 8) |
| 8 | Tuân thủ ngay từ thiết kế theo luật Việt Nam | Không đề cập | Nhóm tự nêu lo ngại dữ liệu cá nhân | Ánh xạ Luật AI 134/2025, Luật BVDLCN 91/2025, nhật ký, phân quyền |

### 6.2 Chuỗi quyết định sáu tầng

Thay vì một LLM "suy nghĩ và quyết định", mỗi quyết định đi qua sáu tầng, và chỉ tầng đầu dùng mô hình ngôn ngữ để tạo nội dung:

| Tầng | Làm gì | Công nghệ | Căn cứ |
|---|---|---|---|
| **L0** Trích xuất có kiểu | LLM điền schema (ai, ở đâu, bao nhiêu người, nguy hiểm gì) | Constrained decoding + validator ngữ nghĩa | Ràng buộc schema đưa tính hợp lệ cấu trúc lên 100% nhưng không bảo đảm đúng nghĩa ([Chavan, 2026](https://arxiv.org/abs/2609.23742)) |
| **L1** Quy tắc tất định | Xếp loại từ các trường đã trích, không từ văn bản tự do | Bộ quy tắc + điểm đa tiêu chí | LLM áp START chỉ đúng 63,9%, phân loại thừa 32,9%, dao động 25 điểm theo prompt ([Franc và cs., JMIR 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11474136)) |
| **L2** Solver tối ưu | Phân công, lộ trình dưới ràng buộc cứng | VROOM/OR-Tools; LLM chỉ dịch chỉ thị thành tham số | Chỉ kiểm tra giá trị hàm mục tiêu sẽ bỏ sót ràng buộc sai; "constraint injection" bắt được ràng buộc bị thêm hoặc bị thiếu ([VRPCoder, Findings EMNLP 2026](https://arxiv.org/abs/2606.04816)) |
| **L3** Lá chắn chính sách | Chặn hành động vi phạm luật cứng | Policy-as-code chạy ngoài mô hình | AgentSpec ngăn hơn 90% thực thi không an toàn với chi phí mili-giây ([ICSE 2026](https://arxiv.org/abs/2503.18666)); Agent-C đạt 100% tuân thủ chính sách trên bộ đánh giá ([arXiv:2512.23738](https://arxiv.org/abs/2512.23738)) |
| **L4** Người phê duyệt | Duyệt/sửa với bằng chứng và độ tin cậy hiển thị | Giao diện chống thiên lệch tự động hóa | Điều 14 Đạo luật AI EU ([Art. 14](https://artificialintelligenceact.eu/article/14/)); Luật AI Việt Nam |
| **L5** Nhật ký quyết định | Ghi đầu vào, phiên bản mô hình/quy tắc, kết quả solver, người duyệt | Chuỗi băm chỉ ghi thêm | Nghĩa vụ ghi log với AI rủi ro cao ở EU; QA 100% của Baltimore |

### 6.3 Công thức ưu tiên và điểm tin cậy, công khai cho người kiểm tra

Hai bộ chấm minh bạch thay cho "LLM xếp hạng". **Điểm khẩn cấp** U (0–100) là tổng có trọng số của sáu tiêu chí đã chuẩn hóa về 0–1: nguy hiểm tính mạng tức thời (nước dâng nhanh, ban đêm, mắc kẹt trên mái, cấp cứu y tế) 0,30; nhóm dễ tổn thương (trẻ sơ sinh, người già, người nằm liệt, thai phụ, bệnh nền) 0,20; thời gian chờ kể từ yêu cầu đầu tiên hoặc lần liên lạc cuối 0,15; nguy cơ xấu đi của xã theo dự báo 0,15; số người (thang log) 0,10; mức cô lập, khó tiếp cận 0,10. Đây là **trọng số khởi điểm để minh họa**; ở giai đoạn thí điểm sẽ xác định bằng AHP với cán bộ ban chỉ huy và đội cứu hộ, xếp hạng bằng điểm cộng có trọng số hoặc TOPSIS — hướng phổ biến trong quản lý rủi ro ngập đô thị ([tổng quan phạm vi MCDM, IJSPM 2025](https://journals.vilniustech.lt/index.php/IJSPM/article/view/25478) [S]) — và công bố kèm phân tích độ nhạy. Quy tắc nguy hiểm tính mạng (`R_TINH_MANG_*`) đặt **sàn P1** bất kể điểm, trừ khi sự vụ đã bị bác bỏ bởi người. **Tính khả thi hành động** A (có vị trí dùng được và liên lạc được không) tách khỏi tính khẩn: một tin khẩn nhưng thiếu vị trí không bị đẩy xuống đáy cũng không chiếm đầu hàng đợi điều động, mà kích hoạt vòng hỏi lại — phân biệt "khẩn" và "hành động được" là kết luận của nghiên cứu về yêu cầu trên mạng xã hội ([El Fekih Zguir và cs., ISCRAM 2025](https://arxiv.org/abs/2504.16144)).

**Điểm tin cậy** C (0–1) tính từ sổ bằng chứng: số nguồn độc lập sau khi gộp (số điện thoại, tài khoản khác nhau, không tính bài chia sẻ lại); mức nhất quán với dữ liệu nguy hiểm (điểm có nằm trong hoặc gần vùng ngập quan trắc/dự báo, mưa và mực nước vài giờ qua); nhất quán nội tại (địa chỉ giải được, thời điểm hợp lý, số liên lạc được); lịch sử nguồn; và **gọi lại xác nhận**, bước duy nhất được phép đặt trạng thái "đã xác minh". Hệ thống **không dựa vào máy dò nội dung AI**: trên 12.000 văn bản thảm họa, 14 cấu hình máy dò văn bản AI có AUROC chỉ 0,402–0,517 và recall tốt nhất 3,6% ở ngưỡng báo động giả thấp ([CrisisFake, arXiv:2609.35821](https://arxiv.org/abs/2609.35821)); trên 17.886 video khủng hoảng, không họ máy dò nào khái quát hóa ổn định ([RA-Bench, arXiv:2608.14391](https://arxiv.org/abs/2608.14391)). Vì vậy ảnh/video chỉ được gắn cờ "cần người xem" khi có dấu hiệu tái sử dụng hoặc không khớp với văn bản, thời tiết, thời gian — **không bao giờ tự loại một yêu cầu** vì máy dò nghi ngờ; yêu cầu nguy hiểm tính mạng nhưng chưa xác minh vẫn hiện, gắn nhãn "chưa xác minh".

Hai kiểm tra công bằng đi kèm: ưu tiên phân loại thừa hơn phân loại thiếu với ca nguy hiểm tính mạng chưa chắc, nhưng báo cáo cả hai tỷ lệ; và kiểm tra điểm ưu tiên không tương quan với chất lượng câu chữ, việc có dấu hay không, hay độ phân giải vị trí — nếu không, người viết vụng ở xã xa sẽ bị đẩy xuống một cách có hệ thống; trích xuất vị trí bằng LLM được ghi nhận là thừa hưởng thiên lệch địa lý và kinh tế–xã hội ([Cafferata và cs., arXiv:2602.08872](https://arxiv.org/abs/2602.08872)).

### 6.4 Thiết kế cho bất định và cho sự giám sát của con người

**Từ chối có hiệu chuẩn.** Ngưỡng chuyển sang "chờ người duyệt" được hiệu chuẩn bằng phương pháp conformal trên một tập có nhãn tách riêng, sao cho trong các nhãn "khẩn/đã đủ tin cậy" được tự động chấp nhận, tỷ lệ sai không vượt một mức đặt trước (ví dụ 5%) [Mục tiêu]; các phương pháp từ chối conformal cho LLM có bảo đảm lý thuyết về tỷ lệ ảo giác ([Yadkori và cs., arXiv:2405.01563](https://arxiv.org/abs/2405.01563) [S]; [Mohri & Hashimoto, ICML 2024](https://proceedings.mlr.press/v235/mohri24a.html) [S]). Bảo đảm chỉ đúng khi dữ liệu mới "giống" dữ liệu hiệu chuẩn; một loại thảm họa mới sẽ phá vỡ nó — đội nói rõ điều này và luôn báo cáo **tỷ lệ chuyển cho người** cạnh độ chính xác.

**Chống thiên lệch tự động hóa.** Bằng chứng cho thấy vòng người–máy có thể hỏng theo cả hai chiều: con người bỏ qua cảnh báo có precision thấp (Corti), hoặc làm theo gợi ý sai (giảm 14 điểm phần trăm chẩn đoán đúng, [medRxiv 2025](https://www.medrxiv.org/content/10.1101/2025.08.23.25334280.full.pdf) [S, chưa đối chiếu bài gốc]); một RCT khác cho thấy "cú hích" gồm thông tin độ chính xác nền và tín hiệu tin cậy mã màu theo từng ca cải thiện 7,6 điểm phần trăm ([medRxiv 2026](https://www.medrxiv.org/content/10.64898/2026.06.01.26354596) [S]). Thiết kế tương ứng: với ca có thể là P1, người trực **chọn mức của mình trước** rồi mới thấy đề xuất AI; độ tin cậy hiển thị bằng màu cùng độ chính xác nền của mô hình trên bộ đánh giá; chỗ người và máy bất đồng được tô nổi; mọi lần ghi đè được ghi và thống kê; có nút dừng toàn bộ tự động hóa — khớp danh sách của Điều 14 Đạo luật AI EU (hiểu giới hạn, ý thức thiên lệch tự động hóa, diễn giải, ghi đè, dừng) ([Art. 14](https://artificialintelligenceact.eu/article/14/)). Đội **không** nói "có người trong vòng nên an toàn"; đội đo điều đó (mục 8).

### 6.5 Mô-đun "nơi sắp xấu đi": nguyên lý world model, dữ liệu dự báo thật

Yêu cầu dùng "mô hình quyết định kiểu JEPA" được hiểu trung thực như sau. JEPA là kiến trúc học biểu diễn và world model, lập kế hoạch bằng cách dự đoán trạng thái tiềm ẩn tương lai; V-JEPA 2 đạt 65–80% gắp–đặt vật cho robot zero-shot sau 62 giờ video robot, nhưng mọi kết quả lập kế hoạch đã công bố đều là thao tác ngắn hạn trên bàn hoặc điều hướng theo ảnh đích, và các tác giả nêu giới hạn về sai số tích lũy khi kéo dài tầm nhìn ([Assran và cs., arXiv:2506.09985](https://arxiv.org/html/2506.09985v1)); không tìm thấy công trình nào áp dụng JEPA cho cứu nạn hay điều động. [Tên dự án] vì vậy chỉ **mượn nguyên lý** "dự đoán trạng thái kế tiếp rồi lập kế hoạch dựa trên dự đoán", hiện thực bằng dữ liệu dự báo của chuyên ngành: Open-Meteo (miễn phí phi thương mại, 10.000 lượt/ngày, giấy phép CC BY 4.0, có Flood API, [Open-Meteo](https://open-meteo.com/en/pricing)); Google Flood Forecasting API (miễn phí, CC BY 4.0, cần đăng ký danh sách chờ, [Google](https://developers.google.com/flood-forecasting)); mô hình lũ quét đô thị của Google dự báo tới 24 giờ trên lưới 20×20 km, được đối chiếu với mốc cảnh báo lũ quét của NWS Mỹ (recall 22%, precision 44% theo cùng thước đo) ([Google Research, 12/3/2026](https://research.google/blog/protecting-cities-with-ai-driven-flash-flood-forecasting/)); bản đồ ngập Sentinel-1 của Copernicus GFM có sau khoảng 8 giờ ([GloFAS GFM](https://global-flood.emergency.copernicus.eu/technical-information/glofas-gfm)) dùng để đối chứng chứ không để kích hoạt; bản tin thủy văn NCHMF dạng PDF nhập tay trong demo ([ví dụ bản tin](https://kttv.gov.vn//upload/thuyvan2/2025/11/23/dbqg_lqsl_20251123_1720.pdf) [S]). Điểm nguy cơ theo xã = xác suất vượt ngưỡng mưa/lũ × mức phơi nhiễm × (1 + số sự vụ đang mở); điểm này nâng tiêu chí "nguy cơ xấu đi" trong U, gợi ý bố trí trước đội và đề xuất tin cảnh báo mẫu — luôn do người bấm gửi. Với triều cường TP.HCM, chưa tìm thấy nguồn đo triều đọc được bằng máy, nên demo nhập tay từ bản tin chính thức. Một thí nghiệm nghiên cứu tùy chọn (gắn nhãn "thử nghiệm") có thể huấn luyện bộ dự đoán tiềm ẩn nhỏ kiểu JEPA trên lưới mưa–sự vụ lịch sử và so với baseline "giữ nguyên" và gradient boosting; đội không nạp trọng số V-JEPA 2 rồi tuyên bố "hiểu thảm họa".

### 6.6 Từ khóa người dùng nêu và thực chất sản phẩm

| Từ khóa | [Tên dự án] thực sự làm gì | Bằng chứng, căn cứ |
|---|---|---|
| **Agentic AI** | Các bước có công cụ và có giới hạn: Intake gọi bộ chuẩn hóa, ASR, tra địa chỉ; Kiểm chứng gọi dữ liệu thời tiết/lũ, tìm trùng, ghi kết quả gọi lại; mỗi bước trả về đối tượng có kiểu, không chuỗi tự trị dài | DORA: tác tử tốt nhất 53,74% so với 80,48%, khoảng cách tới 56% ở chuỗi ≥11 bước ([arXiv:2605.11633](https://arxiv.org/html/2605.11633v2)) |
| **Orchestrator AI** | Supervisor là máy trạng thái tất định có checkpoint (LangGraph `StateGraph` + `interrupt()`); chỉ phần song song mới chia worker; kiểm chứng tập trung; quyết định tuần tự giao cho quy tắc và solver | Kim và cs.: +80,8% đến −70% tùy cấu trúc việc ([arXiv:2512.08296](https://arxiv.org/abs/2512.08296)); MAST ([arXiv:2503.13657](https://arxiv.org/html/2503.13657v3)); Anthropic ([2025](https://www.anthropic.com/engineering/multi-agent-research-system)) |
| **AGI** | **Không tuyên bố.** Dùng mô hình frontier có giới hạn đo được, trong quy trình có người giám sát | METR (20/11/2026): tầm nhiệm vụ 50% khoảng 39–40 giờ với khoảng tin cậy rất rộng, và cảnh báo tác tử có "phán đoán kém hơn chuyên gia" ở việc thiếu phản hồi rõ ([METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/)); tuyên bố "kỷ nguyên AGI" bị giới đánh giá phản bác ([Information Age, 7/9/2026](https://ia.acs.org.au/article/2026/openai-says-the-agi-era-is-here-experts-disagree.html)); theo một định nghĩa đo lường, GPT-5 đạt 57% ([Hendrycks và cs.](https://arxiv.org/abs/2510.18212)) |
| **Paper mới nhất** | Thiết kế dựa trên các công trình 2025–2026: DORA (NeurIPS 2026), MAST (NeurIPS 2025), Kim và cs. (2025–2026), AgentSpec (ICSE 2026), Agent-C, VRPCoder (Findings EMNLP 2026), CrisisFake, RA-Bench, conformal abstention | Danh mục ở mục 14 |
| **Mô hình quyết định kiểu JEPA** | Không dùng JEPA để quyết định. Mô-đun "nơi sắp xấu đi" theo nguyên lý world model, ăn dữ liệu dự báo thật; thí nghiệm latent nhỏ là tùy chọn, gắn nhãn thử nghiệm | V-JEPA 2 mới lập kế hoạch thao tác robot ngắn hạn ([arXiv:2506.09985](https://arxiv.org/html/2506.09985v1)); dự báo lũ quét 24 giờ ([Google](https://research.google/blog/protecting-cities-with-ai-driven-flash-flood-forecasting/)) |
| **Quyết định type-safe** | Đầu ra ràng buộc schema + validator ngữ nghĩa + policy-as-code + solver quyết định dưới ràng buộc cứng + nhật ký quyết định chuỗi băm | Chavan 2026 (schema ≠ ngữ nghĩa); AgentSpec; Agent-C; VRPCoder |
| **Đa phương thức (văn bản, âm thanh, video)** | Văn bản là trục chính; âm thanh qua ASR (giữ bản gốc); ảnh/video được mô tả và kiểm tra khớp, gắn cờ cho người xem; không hứa "AI nghe-nhìn trực tiếp" | Tương tác streaming thời gian thực còn yếu: tốt nhất 0,368, theo dõi liên tục 0,052 ([OmniInteract](https://arxiv.org/abs/2605.26485)); ASR có thể "bịa" câu ([Careless Whisper](https://arxiv.org/abs/2402.08021) [S]) |

## 7. Công nghệ: mã nguồn mở giấy phép dễ dãi, một khung điều phối, chạy được khi mất mạng

Mọi kho mã và mô hình trong mục này đã được kiểm tra qua API GitHub và Hugging Face ngày 9/12/2026: giấy phép SPDX, ngày commit cuối, bản phát hành. Nguồn trích là chính URL của kho. Kết luận chung có hai vế:

- **Đủ thành phần.** Có đủ thành phần mã nguồn mở giấy phép dễ dãi (MIT, Apache-2.0, BSD, PostgreSQL License) để dựng toàn bộ hệ thống.
- **Không có gì để kế thừa ở phần điều phối.** Không có hệ thống điều phối cứu nạn đa tác tử mã nguồn mở nào đủ tin cậy để dựa vào. Các kho "multi-agent LLM disaster response" trên GitHub đều ở mức hackathon, từ 0 đến 7 sao, ví dụ [ReliefNet](https://github.com/0xhaz/ReliefNet) với 3 commit và [OpenSOS](https://github.com/yijie-04/OpenSOS-Emergency-Response-AI-Agent) từ 2023.

Hệ quả là phần điều phối do đội tự viết. Đó vừa là khối lượng công việc, vừa là bằng chứng nguyên gốc.

### 7.1 Ba quy tắc chọn công nghệ

1. **Giấy phép.**
   - Trong thư mục mã ứng dụng (`backend/` và `web/`) chỉ dùng phụ thuộc MIT, Apache, BSD hoặc PostgreSQL License.
   - Thành phần GPL như PostGIS và Nominatim chỉ chạy như phần mở rộng hoặc dịch vụ riêng, không sửa. Đây là suy luận chung về giấy phép, không phải tư vấn pháp lý.
   - Không đưa thành phần AGPL hay giấy phép phi thương mại (NC) vào sản phẩm. Dữ liệu NC chỉ nằm trong `eval/`.
2. **Chỉ một khung điều phối**, không hai.
3. **Mỗi thành phần đám mây có phương án cục bộ** cho chế độ OFFLINE, và mọi phiên bản (thư viện, mã mô hình) đều được ghim.

### 7.2 Lõi điều phối và hạ tầng

| Lớp | MVP 12/12 | 08/01 và sau | Giấy phép | Nguồn, ghi chú |
|---|---|---|---|---|
| Điều phối | **LangGraph 1.3**: một `StateGraph` gồm intake → chuẩn hóa → kiểm chứng/gộp → triage → điều động → báo cáo. Supervisor là các cạnh điều kiện tất định. `interrupt()` đặt trước bước điều động để người duyệt hoặc sửa. Checkpointer SQLite | Checkpointer Postgres. Temporal hoặc DBOS chỉ khi có luồng kéo dài nhiều ngày hoặc cần thử lại bảo đảm cho SMS/Zalo | MIT (LangGraph, Temporal, DBOS) | 46,0k sao, bản 1.3.0 ngày 8/12/2026 ([langgraph](https://github.com/langchain-ai/langgraph)). Khi tiếp tục sau `interrupt()`, nút chạy lại từ đầu, nên tác dụng phụ (gửi tin, giao lệnh) phải đặt sau `interrupt()` và có khóa idempotency ([LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)). Thư viện `langgraph-supervisor-py` đã bị lưu trữ; LangChain khuyên dựng supervisor trực tiếp ([repo](https://github.com/langchain-ai/langgraph-supervisor-py)) |
| Đầu ra có kiểu | Pydantic v2 cho mọi đầu ra của nút; structured output của nhà cung cấp hoặc instructor (MIT) | Giữ nguyên | MIT | Pydantic AI (MIT, bản 2.80.0, có 10 backend thực thi bền vững) là phương án thay thế có kiểu mạnh nhất, nhưng không dùng song song với LangGraph ([pydantic-ai](https://github.com/pydantic/pydantic-ai); [durable execution](https://pydantic.dev/docs/ai/integrations/durable_execution/overview/); [instructor](https://github.com/567-labs/instructor)) |
| Giao thức công cụ | Một máy chủ FastMCP "crisis-tools" bọc geocode, định tuyến, CSDL và thời tiết. Dùng chung cho tác tử của sản phẩm và cho tác tử lập trình khi kiểm thử | Giữ nguyên | Apache-2.0 (FastMCP 4.2.7) | Đặc tả MCP 2026-07-28 bỏ phiên, chuyển sang không trạng thái, và đánh dấu lỗi thời Sampling, Roots, Logging. Máy chủ mới không nên dựa vào các phần này ([MCP changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog); [fastmcp](https://github.com/PrefectHQ/fastmcp)) |
| Tác tử ↔ giao diện | SSE (sse-starlette) đẩy trạng thái lên bảng điều khiển | AG-UI qua CopilotKit nếu cần luồng sự kiện có kiểu và ngắt HITL ngay trên giao diện | BSD-3; MIT | Phân lớp: MCP cho tác tử↔công cụ, A2A cho tác tử↔tác tử, AG-UI cho tác tử↔người dùng ([AG-UI docs](https://docs.ag-ui.com/introduction)). A2A v1.0 chỉ nằm trong lộ trình liên thông với cơ quan khác ([A2A](https://github.com/a2aproject/A2A)) |
| Backend | FastAPI 0.166.0, khung `full-stack-fastapi-template` | Giữ nguyên | MIT | ([fastapi](https://github.com/fastapi/fastapi); [template](https://github.com/fastapi/full-stack-fastapi-template)) |
| CSDL, hàng đợi | Một container Postgres có PostGIS và pgvector; bảng outbox hoặc `LISTEN/NOTIFY` thay cho broker | NATS JetStream hoặc Valkey Streams khi cần chịu tải và áp lực ngược | PostgreSQL License (pgvector); GPL-2.0 (PostGIS, dùng nguyên bản như phần mở rộng); Apache (NATS); BSD-3 (Valkey) | Redis 8 có ba giấy phép RSALv2/SSPLv1/AGPLv3 nên tránh ([Redis LICENSE](https://github.com/redis/redis/blob/unstable/LICENSE.txt); [pgvector](https://github.com/pgvector/pgvector/blob/master/LICENSE); [valkey](https://github.com/valkey-io/valkey); [nats-server](https://github.com/nats-io/nats-server)) |
| LLM đám mây (cấu hình lai) | Mô hình nhỏ cho mọi bước: Gemini 2.5 Flash-Lite 0,10/0,40 USD mỗi triệu token (có gói miễn phí) hoặc Claude Haiku 5.5 0,10/0,50 | Thêm mô hình lớn cho khoảng 15% ca khó, ví dụ Claude Sonnet 5.5 2/10 hoặc Opus 5.5 4/20 | Điều khoản dịch vụ | ([Gemini pricing](https://aistudio.google.com/docs/pricing); [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)). Giữ một lớp trừu tượng để đổi nhà cung cấp |
| LLM/VLM cục bộ | Ollama + `gemma4:e4b`: văn bản và ảnh, gọi hàm gốc, ngữ cảnh 128K, tải về 6,6–9,5 GB. Dùng `gemma4:e2b` nếu thiếu RAM | Gemma-4-12B hoặc Qwen3.5-9B phục vụ bằng vLLM trên một GPU 24 GB (suy luận, chưa đo) | MIT (Ollama); Apache-2.0 (Gemma 4, Qwen3.5, vLLM) | ([gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it); [Ollama gemma4](https://ollama.com/library/gemma4); [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B); [vLLM](https://github.com/vllm-project/vllm)). Thẻ mô hình Gemma 4 không nhắc tiếng Việt, và chưa có đánh giá công khai nào của Gemma 4 hay Qwen3.5 trên tiếng Việt, nên phải đo trên tập của đội |
| Quan sát | Langfuse tự host bằng Docker Compose. Trình chiếu trực tiếp vết (trace) của một yêu cầu đi qua các bước | Giữ nguyên; Logfire hoặc OpenLLMetry là phương án khác | MIT, trừ thư mục `ee/` | ([Langfuse LICENSE](https://github.com/langfuse/langfuse/blob/main/LICENSE)). Arize Phoenix dùng Elastic License 2.0 ([LICENSE](https://github.com/Arize-ai/phoenix/blob/main/LICENSE)) |
| Đánh giá, kiểm thử | pytest; promptfoo với khoảng 50 ca tiếng Việt, chạy trước mỗi lần demo; bộ chấm của trình phát lại; pass^k | DeepEval hoặc promptfoo trong CI; Playwright cho kiểm thử giao diện đầu–cuối | MIT (promptfoo); Apache (DeepEval) | ([promptfoo](https://github.com/promptfoo/promptfoo); [deepeval](https://github.com/confident-ai/deepeval)); pass^k theo [τ-bench](https://arxiv.org/abs/2406.12045) [S] |
| An toàn nội dung | Quy tắc cứng: văn bản người dân là dữ liệu, không bao giờ là chỉ thị | Qwen3Guard-Gen-4B (119 ngôn ngữ, phân loại cả prompt lẫn phản hồi) cho văn bản công khai, kèm bước che PII trước khi ghi log | Apache-2.0 | ([Qwen3Guard-Gen-4B](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B)). Chưa mô hình guardrail nào được kiểm độ chính xác trên tiếng Việt |

### 7.3 Ngôn ngữ, giọng nói và hình ảnh tiếng Việt

| Lớp | MVP 12/12 | 08/01 và sau | Giấy phép | Nguồn, ghi chú |
|---|---|---|---|---|
| Giọng nói (ASR) | faster-whisper + `whisper-large-v3-turbo` (int8 trên CPU) hoặc PhoWhisper-medium. LLM thêm dấu câu, dấu thanh và trích trường | So sánh gipformer-68M (ONNX, chạy CPU/di động), Qwen3-ASR-0.6B (streaming chỉ qua vLLM) và PhoWhisper-large. Dữ liệu so sánh: 50–100 bản ghi của đội có tiếng mưa, máy nổ, giọng Trung/Nam, cộng bộ VietAudio (9 bộ công khai, khoảng 211 giờ) | MIT (faster-whisper, turbo, gipformer); BSD-3 (PhoWhisper); Apache (Qwen3-ASR) | WER của PhoWhisper-large: VIVOS 4,67; Common Voice 8,14; VLSP Task-1 13,75 ([HF](https://huggingface.co/vinai/PhoWhisper-large); [arXiv:2406.02555](https://arxiv.org/pdf/2406.02555)). gipformer tự công bố WER tốt nhất trên nhiều miền [NCC] ([repo](https://github.com/ggroup-ai-lab/gipformer)). Qwen3-ASR không công bố WER tiếng Việt ([HF](https://huggingface.co/Qwen/Qwen3-ASR-1.7B)). Bảng xếp hạng VietAudio không hiển thị được, nên chưa có so sánh đối đầu ([dataset](https://huggingface.co/datasets/VietAudio-team/Vietnamese-asr-leaderboard)) |
| Phân loại, NER, khôi phục dấu, teencode | LLM zero-shot với JSON schema | Tinh chỉnh phobert-base hoặc phobert-large bằng nhãn của đội, hoặc gắn đầu tuyến tính lên nhúng bge-m3 | MIT (phobert-base/large) | **phobert-base-v2 dùng AGPL-3.0, không dùng** ([PhoBERT README](https://github.com/VinAIResearch/PhoBERT)). Baseline: bộ phân loại "cầu cứu" cộng đồng (Apache-2.0 theo card, [HF](https://huggingface.co/dat201204/phobert-vi-caucu-classifier)). Dự phòng khôi phục dấu ngoại tuyến: `vietnamese-accent-marker-xlm-roberta` (Apache, [HF](https://huggingface.co/peterhung/vietnamese-accent-marker-xlm-roberta)) hoặc vndiacritics (MIT; tự công bố 96%, chưa ai dùng; [repo](https://github.com/dmoreq/vndiacritics)). Tách từ: underthesea (Apache, [repo](https://github.com/undertheseanlp/underthesea)) |
| Nhúng, gộp trùng | bge-m3 hoặc AITeamVN/Vietnamese_Embedding (bge-m3 tinh chỉnh trên khoảng 300k bộ ba tiếng Việt) + pgvector, chỉ so trong khối N mét × T giờ. MinHash (datasketch) bắt bản sao chép; pHash (imagededup) bắt ảnh trùng | Thêm AITeamVN/Vietnamese_Reranker để phân xử cặp ở biên | MIT (bge-m3, datasketch); Apache (AITeamVN, imagededup) | ([bge-m3](https://huggingface.co/BAAI/bge-m3); [Vietnamese_Embedding](https://huggingface.co/AITeamVN/Vietnamese_Embedding); [Reranker](https://huggingface.co/AITeamVN/Vietnamese_Reranker); [datasketch](https://github.com/ekzhu/datasketch); [imagededup](https://github.com/idealo/imagededup)). Chưa trích được điểm VN-MTEB của các mô hình này |
| Ảnh hiện trường | `gemma4:e4b` mô tả ảnh thành JSON {mực nước, số người nhìn thấy, trên mái/có thuyền, hư hại, khả năng là ảnh đăng lại} | Bộ phân loại nhỏ tinh chỉnh trên FloodNet và ảnh của đội | Apache (Gemma 4); CDLA-Permissive-1.0 (FloodNet) | FloodNet gồm 2.343 ảnh UAV sau bão Harvey, 10 lớp, trong đó có nhà ngập và đường ngập ([README](https://github.com/BinaLab/FloodNet-Supervised_v1.0)). Ultralytics YOLO dùng AGPL, cần giấy phép thương mại nếu đóng mã ([ultralytics](https://github.com/ultralytics/ultralytics)) |
| Văn bản chính thức | — | Docling hoặc MarkItDown đọc bản tin PDF để đưa vào sitrep | MIT | ([docling](https://github.com/docling-project/docling); [markitdown](https://github.com/microsoft/markitdown)) |

**Không cần một LLM riêng cho tiếng Việt.** Các mô hình chuyên tiếng Việt đều phát hành từ 2024 đến đầu 2025 ([Vistral](https://huggingface.co/Viet-Mistral/Vistral-7B-Chat); [Sailor2](https://huggingface.co/sail/Sailor2-8B-Chat); [PhoGPT](https://huggingface.co/vinai/PhoGPT-4B-Chat)). Từ đó đã có các mô hình mở giấy phép Apache mới hơn như Qwen3.5 (2/2026) và Gemma 4.

Tuy nhiên, bảng xếp hạng VMLU công khai chỉ là ảnh chụp đầu năm 2024 ([VMLU](https://github.com/ZaloAI-Jaist/VMLU) [S]). Không có thước đo hiện hành nào cho các mô hình mới trên tiếng Việt. Vì vậy chất lượng tiếng Việt phải tự đo, và đó là thêm một lý do để bộ đánh giá ở mục 8 trở thành đóng góp chính.

### 7.4 Địa chỉ, bản đồ và định tuyến

| Lớp | MVP 12/12 | 08/01 và sau | Giấy phép | Nguồn, ghi chú |
|---|---|---|---|---|
| Đơn vị hành chính, địa chỉ | Ba bước: (1) LLM trích đoạn địa chỉ; (2) `vietnamadminunits.parse_address()`/`convert_address()` chuẩn hóa về sơ đồ 34 tỉnh, cấp xã, giữ cả tên cũ; (3) khớp vào đa giác xã của thanglequoc/vietnamese-provinces-database | Geocoder Photon tự host trên OSM. Geocoder thương mại (Goong, VietMap, TrackAsia) làm dự phòng khi ONLINE | MIT (hai thư viện); Apache (Photon) | vietnamadminunits có dữ liệu 63 và 34 tỉnh, bảng ánh xạ 63→34, phát hành trên PyPI ([README](https://github.com/tranngocminhhieu/vietnamadminunits)). CSDL thanglequoc bản 5.2.0 (21/9/2026) có 34 tỉnh và xã/phường kèm GIS GeoJSON, căn cứ QĐ 19/2025/QĐ-TTg ([README](https://github.com/thanglequoc/vietnamese-provinces-database)). dvhcvn dùng GPL và có từ trước sáp nhập, không dùng ([dvhcvn](https://github.com/daohoangson/dvhcvn)). Nominatim dùng GPL-3.0; máy chủ công cộng giới hạn 1 yêu cầu/giây ([OSMF](https://operations.osmfoundation.org/policies/nominatim/)) |
| Thời gian di chuyển | OSRM trong Docker với bản trích Việt Nam của Geofabrik, xuất ra ma trận thời gian | Valhalla: tuyến, vùng đẳng thời và `exclude_polygons` khi gửi yêu cầu (đa giác ngập do người vẽ hoặc suy ra từ báo cáo) | BSD-2 (OSRM); MIT (Valhalla) | OSRM chỉ loại được các lớp đường định nghĩa lúc tiền xử lý, không loại được đa giác ngập tùy ý ([OSRM http.md](https://github.com/Project-OSRM/osrm-backend/blob/master/docs/http.md)). Vì vậy MVP dùng PostGIS kiểm tra tuyến có cắt đa giác ngập không, nếu có thì định tuyến lại qua điểm trung gian (hoặc tính sẵn). `exclude_polygons` của Valhalla được xác nhận qua mã nguồn, chưa đối chiếu tài liệu ([worker.cc](https://github.com/valhalla/valhalla/blob/master/src/loki/worker.cc)). GraphHopper (Apache) làm được tương tự qua `areas` của custom model ([docs](https://github.com/graphhopper/graphhopper/blob/master/docs/core/custom-models.md)). openrouteservice có `avoid_polygons` nhưng dùng GPL-3.0 |
| Phân công | VROOM qua pyvroom: `priority` = điểm triage 0–100; `skills` = {ca nô, y tế, xe tải}; `capacity` = số chỗ; `time_windows` cho "khẩn trong 2 giờ" | Giữ VROOM. Dùng OR-Tools khi cần ràng buộc tùy biến, như công bằng giữa các xã hay tái tối ưu mà giữ nguyên lệnh đã giao | BSD-2 (VROOM, pyvroom); Apache-2.0 (OR-Tools 9.15) | ([VROOM API.md](https://github.com/VROOM-Project/vroom/blob/master/docs/API.md); [pyvroom](https://github.com/VROOM-Project/pyvroom); [or-tools](https://github.com/google/or-tools)). Ca nô không đi theo đồ thị đường, nên tính chi phí bằng đường chim bay hoặc lưới H3 (Apache, [h3](https://github.com/uber/h3)) |
| Bản đồ | MapLibre GL JS + deck.gl; nền PMTiles cắt cho Việt Nam từ Protomaps, phục vụ cùng nguồn với ứng dụng; gộp theo ô H3 cho bản đồ nhiệt | Martin phục vụ lớp PostGIS; PWA ngoại tuyến bằng Serwist | BSD-3 (MapLibre, PMTiles, mã basemaps); MIT (deck.gl, Serwist); Apache (Martin); dữ liệu OSM theo ODbL | ([maplibre-gl-js](https://github.com/maplibre/maplibre-gl-js); [deck.gl](https://github.com/visgl/deck.gl); [PMTiles LICENSE](https://github.com/protomaps/PMTiles/blob/main/LICENSE); [martin](https://github.com/maplibre/martin); [serwist](https://github.com/serwist/serwist)) |
| Giao diện | Next.js + shadcn/ui, khung `next-shadcn-dashboard-starter` | Giữ nguyên | MIT | ([starter](https://github.com/Kiranism/next-shadcn-dashboard-starter); [shadcn/ui](https://github.com/shadcn-ui/ui)) |
| Dữ liệu môi trường | Open-Meteo, Google Flood Forecasting API, lớp Copernicus EMS lưu sẵn | Thêm GFM, UNOSAT | CC BY 4.0 (Open-Meteo, Google Flood); CC BY-SA (UNOSAT) | Xem mục 6.5 |
| Kênh, chuẩn đầu ra | Zalo Bot Platform/Telegram (long polling); CAP 1.2, GeoJSON, Plus Code | Zalo OA + ZBS, SMS, Stringee | Thương mại; chuẩn mở | Xem mục 5.7 ([ITU](https://www.itu.int/en/ITU-D/Emergency-Telecommunications/Pages/Common-Alerting-Protocol-and-Call-to-Action.aspx) [S]) |

**Chưa ai đo độ phủ OSM ở Việt Nam.** Không tìm thấy con số về mức đầy đủ của mạng đường bộ riêng cho Việt Nam; con số toàn cầu được ước khoảng 83% ([OSM Wiki](https://wiki.openstreetmap.org/wiki/Global_OSM_Road_Network_Coverage) [S]). Vì vậy demo chỉ dùng khu vực đội đã kiểm tra bằng mắt là có đủ đường, và thời gian di chuyển được trình bày là ước tính.

### 7.5 Những thứ không dùng, và vì sao

| Thành phần | Vấn đề | Thay bằng |
|---|---|---|
| phobert-base-v2 | AGPL-3.0 | phobert-base hoặc phobert-large (MIT) |
| Ushahidi, HOT Field-TM, KoboToolbox, CogniCity, QCRI AIDR | AGPL/GPL; CogniCity commit cuối năm 2019, AIDR năm 2018 | Chỉ đọc để học mô hình dữ liệu và quy trình, không sao chép mã ([ushahidi/platform](https://github.com/ushahidi/platform); [cognicity-server](https://github.com/urbanriskmap/cognicity-server); [AIDR](https://github.com/qcri-social/AIDR)) |
| Cuuhomientrung (lũ miền Trung 2020) | Không có giấy phép, tức giữ mọi quyền | Chỉ học chuỗi trạng thái kiểm chứng (đã báo → đã gọi xác minh → đã giao → đã cứu/đóng, kèm cờ "đã cứu, ngừng chia sẻ") và ghi là công trình trước ([README](https://github.com/Cuuhomientrung/cuuhomientrung)) |
| ChunkFormer, hynt Zipformer, trọng số VietNote, wav2vec2-vi 250h, Vintern | Giấy phép phi thương mại (CC BY-NC…) | PhoWhisper, whisper turbo, gipformer, Qwen3-ASR; Gemma 4 hoặc Qwen3.5 cho ảnh ([chunkformer](https://huggingface.co/khanhld/chunkformer-large-vie); [Vintern](https://huggingface.co/5CD-AI/Vintern-1B-v3_5)) |
| CrisisMMD, HumAID, CrisisBench, MEDIC, ViLexNorm | CC BY-NC-SA 4.0 | Chỉ dùng trong `eval/`: đánh giá, ví dụ few-shot, mượn hệ nhãn ([CrisisMMD](https://huggingface.co/datasets/QCRI/CrisisMMD); [ViLexNorm](https://aclanthology.org/2024.eacl-long.85)) |
| VnCoreNLP, dvhcvn, openrouteservice | GPL-3.0 | underthesea; vietnamadminunits + thanglequoc; Valhalla hoặc GraphHopper ([VnCoreNLP](https://github.com/vncorenlp/VnCoreNLP); [ORS](https://github.com/GIScience/openrouteservice)) |
| Redis 8 | RSALv2/SSPLv1/AGPLv3 | Valkey (BSD-3) hoặc NATS (Apache) |
| Arize Phoenix; Restate | Elastic License 2.0; Business Source License 1.1 | Langfuse hoặc Opik; checkpointer LangGraph, Temporal hoặc DBOS ([Restate LICENSE](https://github.com/restatedev/restate/blob/main/LICENSE)) |
| Ultralytics YOLO | AGPL-3.0 | VLM zero-shot cộng bộ phân loại tự huấn luyện |
| langgraph-supervisor-py, AutoGen | Đã lưu trữ (archived) | Supervisor viết thẳng trong LangGraph ([autogen](https://github.com/microsoft/autogen)) |
| Llama Guard 4 | Giấy phép riêng của Meta | Qwen3Guard (Apache) ([Llama-Guard-4](https://huggingface.co/meta-llama/Llama-Guard-4-12B)) |

Bảng này nên vào phụ lục báo cáo nộp BTC: nó trả lời trước câu hỏi "có vi phạm giấy phép không" khi BTC kiểm tra mã nguồn.

### 7.6 Giá và phiên bản mô hình giữa hai vòng thi

Hai ngày thi cách nhau bốn tuần, và giá mô hình thay đổi ngay trong khoảng đó:

- **Gemini tăng giá.** Gemini 3.8/3.6 Flash **tăng giá gấp đôi từ 1/1/2027**, từ 0,75/3,75 lên 1,50/7,50 USD mỗi triệu token ([Gemini pricing](https://aistudio.google.com/docs/pricing)).
- **Gemini 4 Argon ngừng.** Mô hình này ngừng và chuyển hướng sang Carbon sau 15/12/2026 (cùng nguồn).
- **Hệ quả.** Slide chi phí cho Chung kết phải dùng giá 2027, và mã mô hình phải được khóa phiên bản.
- **Token tiếng Việt.** Bộ tách từ mới của Claude sinh nhiều hơn khoảng 30% token cho cùng văn bản ([Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)). Tiếng Việt vốn đã tốn token, nên ước tính 2–3 token mỗi từ.

### 7.7 Bộ khung phát triển với tác tử AI lập trình

Thể lệ yêu cầu tuân thủ quy định về dùng công cụ AI và cho phép BTC kiểm tra mã nguồn. Vì vậy quy trình phát triển phải minh bạch đến mức trình bày được cho giám khảo. Bộ khung dưới đây dựng trong khoảng hai giờ của ngày đầu tiên.

1. **`CLAUDE.md`, liên kết sang `AGENTS.md`.** AGENTS.md là định dạng mở (MIT) và là một dự án sáng lập của Agentic AI Foundation ([agents.md](https://github.com/agentsmd/agents.md); [Linux Foundation](https://linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation)). Tệp gồm:
   - sơ đồ kiến trúc và bản đồ thư mục;
   - lệnh chạy, kiểm thử, lint chính xác;
   - chính sách giấy phép: "không phụ thuộc AGPL/GPL/NC trong `backend/` và `web/`; dữ liệu NC chỉ trong `eval/`";
   - các bất biến: không đầu ra LLM nào rời hệ thống khi chưa qua schema; không gửi PII ra API nước ngoài; không bỏ qua máy trạng thái; tác dụng phụ đặt sau `interrupt()`;
   - quy tắc chữ trên giao diện tiếng Việt;
   - "không đụng `.env`";
   - định nghĩa hoàn thành cho từng tính năng.
2. **Plugin chính thức** từ `anthropics/claude-plugins-official` (Apache-2.0, [repo](https://github.com/anthropics/claude-plugins-official)). Lệnh cài từng plugin chưa được kiểm.
   - context7: tác tử đọc tài liệu hiện hành của LangGraph, FastAPI, MapLibre, VROOM thay vì dựa vào trí nhớ đã cũ ([context7](https://github.com/upstash/context7)).
   - playwright: kiểm thử giao diện đầu–cuối và chụp màn hình cho slide.
   - pyright-lsp, typescript-lsp, code-review, security-guidance, frontend-design.
   - serena (tùy chọn): ứng dụng dùng GPL, chấp nhận được vì chỉ là công cụ phát triển.
3. **Hook.**
   - PostToolUse khớp `Edit|Write` → chạy `ruff format && ruff check --fix` cho Python, hoặc prettier/eslint cho TypeScript.
   - PreToolUse chặn sửa `.env*`, `*.pem` và lockfile (thoát mã 2). Tài liệu lưu ý lệnh shell có thể vượt qua hook, nên phải thêm luật `permissions.deny` như `Edit(/.env)` và bật sandbox ([hooks guide](https://code.claude.com/docs/en/hooks-guide)).
   - Stop → chạy bộ kiểm thử nhanh.
   - pre-commit gitleaks quét bí mật ([gitleaks](https://github.com/gitleaks/gitleaks)).
   - Hai hook riêng của dự án: quét số điện thoại và PII trong tệp dữ liệu; chặn gọi mạng trong bộ kiểm thử OFFLINE.
4. **Máy chủ MCP cho dự án.**
   - Máy chủ FastMCP "crisis-tools" của chính sản phẩm.
   - Postgres MCP Pro ở chế độ chỉ đọc ([postgres-mcp](https://github.com/crystaldba/postgres-mcp)).
   - Một máy chủ MCP cho OSM để kiểm nhanh geocode khi phát triển, ví dụ [cyanheads](https://github.com/cyanheads/openstreetmap-mcp-server) hoặc [ni-c](https://github.com/ni-c/osm-mcp). Chưa máy chủ nào được kiểm thử.
5. **Phát triển theo đặc tả (spec-driven)** với GitHub Spec Kit (MIT, [spec-kit](https://github.com/github/spec-kit)).
   - Cài: `uv tool install specify-cli`, rồi `specify init <project> --integration <agent>`. Đã thấy lệnh `/speckit-constitution` và `/speckit-specify`; lệnh plan/tasks cần đối chiếu README.
   - **Cho 12/12:** một "hiến pháp" và một bộ spec/plan/tasks cho lát cắt dọc đầu–cuối: tin Zalo/web → triage → bản đồ → duyệt điều động.
   - **Cho 08/01:** mỗi tính năng một spec (giọng nói, gộp trùng, định tuyến VROOM, sitrep). Chạy các phiên song song trong git worktree; mỗi phiên phải qua cổng promptfoo, pytest và Playwright.
   - OpenSpec (MIT) là phương án nhẹ hơn ([OpenSpec](https://github.com/Fission-AI/OpenSpec)).
   - Không dùng khung lớn như SuperClaude, ruflo hay BMAD: chi phí quy trình của chúng quá lớn cho ba ngày.
   - Đặc tả cũng chính là tài liệu nộp cho BTC.
6. **Skill riêng của dự án** cho việc lặp lại:
   - tạo kịch bản phát lại mới;
   - thêm một luật chính sách kèm kiểm thử;
   - cập nhật bảng ánh xạ hành chính.

   Repo Aegis cũng có các skill như `generate-scenario` và `demo-playback` ([GitHub](https://github.com/iamdanishm/aegis)), cho thấy đây là thực hành phổ biến; đội tự viết skill của mình. Có thể dùng skill-creator để dựng khung ([anthropics/skills](https://github.com/anthropics/skills)).
7. **Rà soát độc lập** bằng Claude Code Security Review Action trên mỗi pull request ([security-review](https://github.com/anthropics/claude-code-security-review)).

**Vệ sinh công cụ.** Plugin và skill của bên thứ ba chạy mã trên máy của đội, nên phải ghim phiên bản và đọc trước khi cài. Danh sách awesome-claude-code có giấy phép phi thương mại CC BY-NC-ND, nên chỉ dẫn liên kết, không chép nội dung ([LICENSE](https://github.com/hesreallyhim/awesome-claude-code/blob/main/LICENSE)).

**Nguyên tắc kỹ thuật** lấy từ hệ đa tác tử thực tế áp dụng nguyên vẹn ([Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)):

- có khoảng 20 ca kiểm thử ngay từ đầu;
- truy vết mọi bước;
- đánh giá trạng thái cuối thay vì từng bước.

**Kiểm thử, đặc tả và nhật ký mới là thứ phân biệt.** Bản đồ thongtincuuho.org được dựng trong khoảng 4 giờ bằng "vibe coding" ([Kenh14](https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn)). Tốc độ đó là có thật, nhưng thứ làm nên một sản phẩm dự thi chuyên nghiệp là kiểm thử, đặc tả và nhật ký.

**Khai báo dùng AI.** Đội lưu trong repo một bảng ghi công cụ AI nào đã dùng cho phần nào và ai đã rà soát, để trả lời ngay khi BTC hỏi. Thông tin cá nhân của đội (SĐT, email, MSSV) không được lên repo công khai, theo quy ước `.gitignore` sẵn có của thư mục dự án.

## 8. Dữ liệu và đánh giá: bộ dữ liệu cầu cứu tiếng Việt có nhãn là đóng góp thật

### 8.1 Kế hoạch dữ liệu

Không tìm thấy bộ dữ liệu công khai có nhãn về yêu cầu cứu nạn tiếng Việt cho Yagi 2024 hay lũ 10–11/2025; các bản đồ tình nguyện không công bố dữ liệu xuất. Rà soát kho dữ liệu cho cùng kết luận: không có kho tin kêu cứu tiếng Việt nào do người gán nhãn với quy mô đáng kể — chỉ có một bộ bình luận gán nhãn máy và 100 tweet bão Molave 2020 ([Mendeley](https://data.mendeley.com/datasets/t6r2fj8mgr/2)); các kho chuẩn của ngành (CrisisMMD, HumAID, CrisisBench, MEDIC) đều theo CC BY-NC-SA 4.0, chỉ dùng để mượn hệ nhãn và đánh giá, không để huấn luyện mô hình thương mại ([CrisisMMD](https://huggingface.co/datasets/QCRI/CrisisMMD); [CrisisBench](https://github.com/firojalam/crisis_datasets_benchmarks)). Tin thật chứa họ tên, số điện thoại, địa chỉ nhà của người gặp nạn và thuộc phạm vi Luật Bảo vệ dữ liệu cá nhân (hiệu lực 1/1/2026), còn điều khoản Meta cấm thu thập tự động ([Meta](https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection)). Cách làm đúng là **dữ liệu tổng hợp nhưng bám thực tế**: dòng thời gian, địa danh, phạm vi ngập và mức độ lấy từ nguồn chính thức và Copernicus; văn bản yêu cầu do đội viết hoặc diễn đạt lại theo phong cách đã được báo chí mô tả.

| Kịch bản | Dòng thời gian thật | Lớp không gian | Dùng cho |
|---|---|---|---|
| S1 — Đông Đắk Lắk (vùng Phú Yên cũ), 19–21/11/2025 | Tối 20/11/2025: 41 người chết, 9 mất tích, hơn 52.000 nhà ngập ([VnExpress, 21/11/2025](https://vnexpress.net/ban-do-ho-tro-nguoi-dan-vung-lu-gui-toa-do-de-xin-nhan-cuu-tro-4970799.html)); hàng nghìn lời cầu cứu còn tồn sáng 20/11 ([VTC News](https://vtcnews.vn/truc-tiep-nguy-cap-mua-van-roi-nuoc-van-dang-nhieu-noi-khong-con-thay-mai-nha-ar988361.html) [S]) | Copernicus EMSR848, 38 bản đồ ([Copernicus](https://mapping.emergency.copernicus.eu/news/flood-in-central-viet-nam-emsr848/)) | **Demo 12/12** + đánh giá |
| S2 — Thái Nguyên, 7–9/10/2025 | Lũ sau bão Matmo; người dân gửi tọa độ GPS xin cứu ([Tuổi Trẻ News](https://news.tuoitre.vn/vietnams-thai-nguyen-floods-break-historic-records-stranded-residents-send-gps-coordinates-to-seek-rescue-103251008111424188.htm) [S]) | Copernicus EMSR844 ([Copernicus](https://mapping.emergency.copernicus.eu/news/flood-in-viet-nam-emsr844/)) | Đánh giá (giọng Bắc) |
| S3 — Yagi, Yên Bái/Lào Cai, 9–10/9/2024 | "Máy bận", mất điện, mất sóng | Copernicus EMSR754 ([Copernicus](https://mapping.emergency.copernicus.eu/activations/EMSR754)) | Đánh giá khái quát |
| S4 — TP.HCM mưa + triều, mô phỏng theo 14–22/9/2026 | 115 lập kỷ lục 2.003 cuộc ngày 19/9/2026 ([Tiền Phong](https://tienphong.vn/mua-lon-keo-dai-cap-cuu-115-tphcm-chay-may-post1879445.tpo)) | Vùng ngập giả định theo điểm ngập thường xuyên | Chung kết, câu chuyện địa phương |

Mỗi kịch bản là một tệp JSONL các sự kiện {thời điểm tương đối, kênh, văn bản hoặc tham chiếu âm thanh/ảnh, vị trí thật, mức khẩn thật, mã hộ, mã cụm trùng} cộng một tệp môi trường {thời điểm, lớp, giá trị}; đồng hồ chạy từ 1x đến 600x, bộ tiêm đẩy sự kiện vào đúng cổng tiếp nhận, bộ chấm so đầu ra với nhãn (thiết kế theo ghi chú 06, mục 8). Văn bản phải cố ý chứa: người trên mái nhà, người già và trẻ nhỏ, hết pin, ghim GPS, người thân báo hộ từ thành phố khác, cùng một hộ do ba người thân báo, bài đăng lại đã cũ, địa chỉ mơ hồ dùng tên huyện/tỉnh cũ, không dấu, teencode, yêu cầu nhu yếu phẩm không khẩn, tin không liên quan, và vài yêu cầu bịa (thôn không tồn tại). Tỷ lệ khẩn nên thực tế: trong một bộ tweet Harvey/Sandy chỉ khoảng 7% là khẩn ([NSF PAR](https://par.nsf.gov/servlets/purl/10207869) [S]); kịch bản demo có thể có tỷ lệ khẩn cao hơn nhưng phải nói rõ. Quy mô: 60–80 tin cho 12/12; 300–1.000 tin có nhãn cho 08/01. Nhãn gồm: loại (cầu cứu / cứu trợ nhu yếu phẩm / thông tin / không liên quan / bịa), mức khẩn P1–P3, tính khả thi hành động, số người, nhóm dễ tổn thương, đoạn văn bản vị trí + tọa độ chuẩn + mã xã mới, mã cụm trùng, người báo có phải nạn nhân. Hệ nhãn được ánh xạ sang nhãn nhân đạo của CrisisMMD (ví dụ affected_individuals, injured_or_dead_people, rescue_volunteering_or_donation_effort) để so sánh được với tài liệu quốc tế. **Hai người gán nhãn độc lập**, báo cáo hệ số Cohen's kappa và có bước phân xử. Giọng nói: thành viên và tình nguyện viên (giọng Bắc, Trung, Nam) đọc kịch bản cuộc gọi có **văn bản đồng ý**, trộn thêm tiếng mưa, gió, động cơ. Ảnh: chỉ dùng ảnh tự chụp hoặc giấy phép Creative Commons cho phần trình chiếu; mô-đun ảnh được đánh giá thêm trên FloodNet (CDLA-Permissive, [README](https://github.com/BinaLab/FloodNet-Supervised_v1.0)). Bộ 1.492 bình luận cộng đồng ([HF](https://huggingface.co/datasets/dat201204/vietnamese-caucu-comments)) có giấy phép "other" và chứa số điện thoại thật, nên chỉ dùng nội bộ làm baseline sau khi kiểm tra giấy phép, không phân phối lại. ViLexNorm (10.467 cặp chuẩn hóa bình luận Facebook/TikTok, CC BY-NC-SA) chỉ dùng để đo riêng bước chuẩn hóa teencode ([ACL Anthology](https://aclanthology.org/2024.eacl-long.85)). Kèm theo bộ dữ liệu là một **thẻ dữ liệu (datasheet)** mô tả nguồn gốc, quy trình ẩn danh và giới hạn.

### 8.2 Chỉ số, baseline và mục tiêu

| Chỉ số | Định nghĩa, cách đo | Baseline so sánh | Mục tiêu 08/01 **[Mục tiêu, chưa phải kết quả]** |
|---|---|---|---|
| Thời gian đến phiếu sự vụ có cấu trúc (time-to-triage) | Từ lúc tin đến tới khi có `TriageDecision`; trung vị và p90 trên trình phát lại | Nhóm 3–5 người xử lý thủ công 100 yêu cầu bằng bảng tính + bản đồ, có bấm giờ | Trung vị máy ≤ 30 giây/yêu cầu ở chế độ ONLINE; báo cáo tỷ lệ so với baseline người đo được |
| Mức giảm trùng lặp | Số tin vào so với số sự vụ ra trên tập có nhãn cụm; **precision gộp** (gộp nhầm hai hộ là nguy hiểm) và recall gộp | Không gộp (FCFS); gộp theo trùng SĐT | Precision gộp ≥ 0,95; recall gộp ≥ 0,80 |
| Nhận diện yêu cầu cầu cứu | Recall và precision lớp cầu cứu; macro-F1 các loại | Từ khóa; PhoBERT cộng đồng (tự báo cáo recall 0,909, precision 0,723); LLM frontier zero-shot; phobert-base/large (MIT) tinh chỉnh trên nhãn của đội | Recall ≥ 0,90 với precision ≥ 0,70 |
| Phân loại ưu tiên | Macro-F1 P1–P3; **tỷ lệ phân loại thiếu P1** và phân loại thừa | FCFS; LLM xếp trực tiếp | Phân loại thiếu P1 ≤ 5%; macro-F1 ≥ 0,75 |
| Độ chính xác vị trí | % gán đúng xã mới; sai số mét (trung vị) với tin có chi tiết thôn/số nhà; % ánh xạ đúng tên cũ→mới | Geocode trực tuyến thô không qua bảng ánh xạ | ≥ 85% đúng xã; ánh xạ cũ→mới ≥ 95% trên danh sách kiểm thử |
| Trích xuất trường | F1 từng trường (số người, nhóm dễ tổn thương, nguy hiểm, liên lạc) | LLM không ràng buộc schema | F1 trung bình ≥ 0,85 |
| Bền vững với văn bản không dấu/teencode | Chênh lệch F1 giữa bản gốc và bản biến đổi của cùng tập kiểm thử | — | Giảm ≤ 5 điểm |
| % chuyển cho người | Tỷ lệ từ chối (abstention) và tỷ lệ sai trong phần tự động chấp nhận | — | 15–30% chuyển người; sai trong phần tự động ≤ 5% |
| Độ tin cậy đầu–cuối | pass^5 trên 10 kịch bản đầu–cuối; phân tích điểm hỏng đầu tiên | Tác tử đơn một prompt | pass^5 ≥ 0,9; **vi phạm chính sách = 0** |
| Chi phí | USD trên 1.000 yêu cầu từ log `usage` thật | Cấu hình toàn frontier | ≤ 10 USD/1.000 yêu cầu (cấu hình lai) |
| ASR | WER theo giọng Bắc/Trung/Nam trên ghi âm của đội | PhoWhisper, whisper-large-v3-turbo; 08/01 thêm gipformer-68M, Qwen3-ASR-0.6B | Đo và công bố (không đặt mục tiêu) |
| Định tuyến | Phân bố thời gian tiếp cận (trung bình, p95) dưới các kịch bản đường ngập lấy mẫu | Gán đội gần nhất; FCFS | Báo cáo cải thiện p95 so với "đội gần nhất" |

Lựa chọn baseline có căn cứ: trên phân loại tweet nhân đạo, LLM zero-shot tốt nhất (GPT-4o, macro-F1 0,762) **không vượt** RoBERTa tinh chỉnh (0,78), và mọi mô hình kém hơn trên sự kiện ở nước không nói tiếng Anh ([Imran và cs., arXiv:2412.10413](https://arxiv.org/html/2412.10413v1)); tinh chỉnh LoRA Llama 3.1 8B tăng 37,79 điểm so với zero-shot ([Han và cs., arXiv:2602.12284](https://arxiv.org/abs/2602.12284)). Vì vậy bảng kết quả phải so cả mô hình nhỏ tinh chỉnh lẫn LLM lớn, không mặc định LLM lớn thắng.

### 8.3 Quy trình thí nghiệm

Viết **giao thức trước khi chạy** và lưu trong repo (giả thuyết, tập dữ liệu, chỉ số, cách chia, điều kiện dừng), mọi thay đổi ghi nhật ký. Chia tập thành phát triển / hiệu chuẩn (cho ngưỡng conformal) / kiểm thử đóng băng; không ai được xem tập kiểm thử khi chỉnh prompt. **Baseline người**: 3–5 tình nguyện viên (sinh viên, nếu được thì có một cán bộ hoặc đội cứu hộ) xử lý 100 yêu cầu phát lại bằng bảng tính và bản đồ, bấm giờ; cùng 100 yêu cầu chạy qua hệ thống; báo cáo trung vị, p90 thời gian, mức đồng thuận về ưu tiên, sai số vị trí, số cụm tìm được — trình bày là "baseline đội tự đo, n = …", không mượn số nước ngoài. **Thí nghiệm cắt bỏ**: bỏ trạm kiểm chứng; bỏ solver (gán đội gần nhất); tác tử đơn so với quy trình supervisor; chỉ mô hình nhỏ so với lai. **Độ tin cậy**: chạy mỗi kịch bản đầu–cuối 5 lần (pass^5) vì một lần thành công đánh giá quá cao độ tin cậy ([τ-bench](https://arxiv.org/abs/2406.12045) [S]); phân loại lỗi theo "điểm hỏng đầu tiên" như DisasterBench ([arXiv:2605.27957](https://arxiv.org/abs/2605.27957)). Khoảng tin cậy bằng bootstrap. Bộ hồi quy promptfoo khoảng 50 ca tiếng Việt chạy trước mỗi lần demo và trong CI, để một thay đổi prompt không âm thầm làm hỏng ca đã đúng. **Nghiên cứu nhỏ về thiên lệch tự động hóa** (mục tiêu kéo dài cho 08/01): tình nguyện viên duyệt hàng đợi có và không có AI, trong đó cài vài gợi ý sai cố ý, đo tỷ lệ bị dẫn sai — thứ mà hầu hết dự án không dám đo.

## 9. Khả thi: chi phí thấp, chi phí cố định lớn hơn chi phí AI, và rủi ro pháp lý lớn nhất là danh mục "rủi ro cao"

### 9.1 Chi phí trên 1.000 yêu cầu

Mọi con số dưới đây là **ước tính của đội**, tính từ đơn giá công khai cộng các giả định sau. Chúng phải được thay bằng số đo `usage` thật từ 100 yêu cầu mẫu trước Chung kết.

**Cơ cấu yêu cầu (trên mỗi 1.000):**

- 600 tin văn bản;
- 250 cuộc ghi âm, trung bình 45 giây;
- 150 tin kèm một ảnh.

**Token cho mỗi yêu cầu,** cộng qua bốn bước (trích xuất, kiểm chứng, ưu tiên/gộp, báo cáo/phản hồi):

- khoảng 7.500 token đầu vào, trong đó 4.500 là phần tĩnh có thể cache;
- khoảng 900 token đầu ra.

**Giả định chung:** tỷ giá 26.000 đ/USD; không tính thử lại.

**Đơn giá dùng để tính:**

- mô hình lớn 4/20 USD mỗi triệu token (Claude Opus 5.5, Gemini 4 Carbon);
- mô hình nhỏ 0,10/0,40–0,50 (Gemini 2.5 Flash-Lite, Claude Haiku 5.5, gpt-6-luna);
- STT đám mây khoảng 0,006 USD/phút;
- FPT.AI 700 đ/phút ở gói 2.000 phút.

Nguồn đơn giá: [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing), [Gemini pricing](https://aistudio.google.com/docs/pricing), [OpenAI pricing](https://developers.openai.com/api/docs/pricing), [QUASA về FPT.AI](https://quasa.io/vi/media/fptai-hay-google-speech-to-text-tieng-viet-can-do-bang-wer) [S].

| Cấu hình | Cách tính (USD) | USD/1.000 yêu cầu | Đồng/yêu cầu |
|---|---|---|---|
| A. Toàn mô hình lớn 4/20, không cache | 7,5×4 + 0,9×20 + STT 1,1 | ≈ 49 | ≈ 1.280 |
| A. Như trên, có cache (trường hợp tốt nhất) | 12 + 0,9 + 18 + 1,1 | ≈ 32 | ≈ 830 |
| A. Như trên, "thinking" nhân đôi đầu ra | 30 + 36 + 1,1 | ≈ 67 | ≈ 1.740 |
| A. Tầng cao nhất 8/40 | 60 + 36 + 1,1 | ≈ 97 | ≈ 2.520 |
| **B. Lai**: mô hình nhỏ cho mọi bước, 15% yêu cầu được mô hình 4/20 kiểm lại, STT đám mây | (0,75 + 0,45) + (2,70 + 1,20) + 1,1 | **≈ 6,2** (5–10 nếu có thinking/thử lại) | **≈ 160** |
| B. Lai, STT bằng PhoWhisper/faster-whisper cục bộ | 1,20 + 3,90 | ≈ 5,1 | ≈ 130 |
| B. Lai, STT bằng FPT.AI | 1,20 + 3,90 + 5,0 | ≈ 10,1 | ≈ 265 |
| C. Cục bộ hoàn toàn | Không phí API | 0 (chi phí biên) | Chỉ tiền điện; chi phí GPU cố định ở mục 9.2 |

**Khi đã dùng cấu hình lai, AI không còn là khoản chi lớn nhất.** Chi phí biến đổi không phải AI, tính trên 1.000 yêu cầu với 2 tin gửi đi mỗi yêu cầu:

- **Tin nhắn.** Gửi qua Zalo OA trong cửa sổ 48 giờ thì miễn phí. Nếu 20% người dân cần SMS dự phòng: 400 SMS × khoảng 800 đ ≈ 320.000 đ (≈ 12 USD). Nếu mọi tin chủ động đều qua mẫu ZBS 200 đ: ≈ 400.000 đ (≈ 15 USD) chưa VAT ([Zalo OA pricing](https://zalo.solutions/oa/pricing); [ZNS pricing](https://zalo.solutions/zns/pricing); [AMIS MISA](https://amis.misa.vn/?p=72850) [S]).
- **Bản đồ.** Dùng Goong trả theo lượt (1 geocode xuôi, 1 ngược, 2 lần định tuyến/ma trận) thì tối đa ≈ 10 USD ([Goong](https://goong.io/pricing-plans/)). Con số này gần 0 nếu cache và tự host OSRM/Valhalla (mục 7.4).
- **Đòn bẩy lớn nhất của tổng chi phí là tỷ lệ SMS.** Câu nói cho phần thuyết trình: xử lý AI theo cấu hình lai tốn khoảng **130–270 đồng mỗi yêu cầu cứu nạn, ít hơn giá một tin SMS thương hiệu (650–900 đồng)**.
- **Giới hạn của cache.** Cache prompt chỉ áp dụng khi tiền tố đủ dài theo từng mô hình. Vì vậy dòng "có cache" là trường hợp tốt nhất.

### 9.2 Chi phí theo tháng: tháng nhàn rỗi và tháng cao điểm (một tỉnh thí điểm)

Giả định:

- **Tháng cao điểm:** 5 ngày, mỗi ngày 5.000–20.000 yêu cầu, tổng 25.000–100.000 yêu cầu.
- **Tháng nhàn rỗi:** dưới khoảng 1.000 yêu cầu.

Nguồn chi phí cố định:

- VM tại Viettel IDC loại 2 vCPU/4 GB từ 614.000 đ/tháng; GPU RTX 4090/5090 thuê 14,4–18,1 triệu đ/tháng. Cả hai lấy từ một bài so sánh do nhà cung cấp GreenNode viết ([GreenNode](https://greennode.ai/blog/cloud-server-bang-gia-thue) [NCC]).
- Zalo OA gói Toàn diện 6 triệu đ/năm ([Zalo OA pricing](https://zalo.solutions/oa/pricing)).
- Stringee Standard 660 USD/năm ([Stringee](https://stringee.com/en/pricing-call)).

| Khoản | Tháng nhàn rỗi | Cao điểm 25.000 yêu cầu | Cao điểm 100.000 yêu cầu |
|---|---|---|---|
| Lớp AI, cấu hình B (≈ 6,2 USD/1.000) | < 10 USD | ≈ 4,0 triệu đ | ≈ 16,1 triệu đ |
| Lớp AI, cấu hình A (49–97 USD/1.000) | < 100 USD | 32–63 triệu đ | 127–252 triệu đ |
| Tin nhắn (20% SMS, 2 tin/yêu cầu) | Không đáng kể | ≈ 8 triệu đ | ≈ 32 triệu đ |
| Bản đồ (Goong trả theo lượt; gần 0 nếu tự host) | 0 | ≈ 6,5 triệu đ | 23–26 triệu đ |
| Máy chủ trong nước (2–3 VM) | 3–8 triệu đ | 3–8 triệu đ | 3–8 triệu đ |
| Zalo OA + nền tảng thoại | ≈ 1,9 triệu đ | ≈ 1,9 triệu đ + cước nhà mạng | ≈ 1,9 triệu đ + cước nhà mạng |
| **Tổng, cấu hình lai B** | **≈ 5–10 triệu đ** | **≈ 23–28 triệu đ** | **≈ 76–84 triệu đ** |
| Tổng, toàn mô hình lớn A | ≈ 5–12 triệu đ | ≈ 51–87 triệu đ | ≈ 187–320 triệu đ |

**Chi phí một năm thí điểm, cấu hình lai, khoảng 80–140 triệu đồng.** Đây là phép cộng của đội: 11 tháng nhàn rỗi cộng 1 tháng cao điểm 25.000 yêu cầu. Con số **không gồm** nhân sự trực, kỹ sư vận hành và chi phí đánh giá an toàn hệ thống hay kiểm thử xâm nhập.

**Ngưỡng của cấu hình C (cục bộ hoàn toàn).** 20.000 yêu cầu/ngày × 900 token đầu ra tương đương khoảng 210 token/giây liên tục, cao hơn nhiều lần ở giờ đỉnh. Một GPU phổ thông không gánh nổi nếu không gộp lô (batching). Vì vậy cấu hình cục bộ là **đường dự phòng và đường bảo mật**, không phải đường chính trong mùa lũ, trừ khi thuê 2–4 GPU.

### 9.3 Triển khai tại Việt Nam và lưu trú dữ liệu

Bản chất dữ liệu là họ tên, số điện thoại, vị trí nhà và tình trạng sức khỏe của người gặp nạn. Cộng với hướng đi của pháp luật, câu trả lời đáng tin với khách hàng nhà nước là: **lưu và xử lý tại Việt Nam; chỉ gửi văn bản đã che danh tính ra API mô hình nước ngoài, hoặc dùng mô hình cục bộ.**

Căn cứ pháp lý:

- **Nghị định 53/2022** (hiệu lực 1/10/2022) yêu cầu lưu tại Việt Nam thông tin cá nhân và dữ liệu do người dùng tại Việt Nam tạo ra, và giữ nhật ký hệ thống tối thiểu 12 tháng ([văn bản](https://vbpl.vn/TW/Lists/vbpq/Attachments/180306/53.2022.ND.CP.doc); [VietTimes](https://viettimes.vn/nhung-loai-du-lieu-nao-phai-duoc-luu-tru-tai-viet-nam-post159713.html) [S]).
- **Luật An ninh mạng 116/2025/QH15** thông qua 10/12/2025, hiệu lực 1/7/2026, hợp nhất quy định an ninh mạng và an toàn thông tin ([EY](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/luat-an-ninh-mang-2025-cua-viet-nam-cac-diem-chinh-va-yeu-cau-tuan-thu); [Allen & Gledhill](https://www.allenandgledhill.com/sg/publication/articles/32083/s-new-cybersecurity-law-to-come-into-effect-1-july-2026)). Một trang pháp lý thứ cấp nói luật yêu cầu máy chủ chứa dữ liệu gốc phải đặt tại Việt Nam ([Luật Minh Khuê](https://luatminhkhue.vn/van-ban/luat-an-ninh-mang-nam-2025.aspx) [S]).
- **Chưa xác nhận:** Nghị định 53/2022 và Nghị định 85/2016 có còn giữ nguyên sau khi luật mới có hiệu lực hay không.
- **API Claude** chỉ có tùy chọn lưu trú suy luận tại Mỹ ([Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)).

**Cách triển khai.** Docker Compose trên 2–3 VM của một nhà cung cấp trong nước hoặc trung tâm dữ liệu của tỉnh, gồm:

- API và worker LangGraph;
- Postgres có PostGIS và pgvector, kiêm checkpointer;
- Langfuse;
- máy chủ tile phục vụ PMTiles;
- máy GPU tùy chọn cho STT và mô hình cục bộ.

**Hồ sơ an toàn thông tin.** Theo thông lệ, khách hàng nhà nước sẽ đòi hồ sơ đề xuất cấp độ an toàn hệ thống thông tin, và một hệ thống giữ dữ liệu khẩn cấp của công dân nhiều khả năng ở cấp độ 3. Đây là hiểu biết nền, chưa đối chiếu với nghị định hướng dẫn luật 2025, nên ghi là giả định.

### 9.4 Ai trả tiền: mô hình kinh doanh và nguồn tài trợ

**Người dùng dễ tiếp cận nhất không phải người trả tiền.** Các đội tình nguyện dễ tiếp cận nhất: hơn 10 đội "SOS" tự lập tham gia lũ miền Trung ([Báo Văn Hóa](https://baovanhoa.vn/doi-song/dua-cong-nghe-drone-vao-cuu-ho-179986.html) [S]). Đội cứu hộ khẩn cấp Đồng Xuân (Đắk Lắk) tăng từ 4 lên 18 thành viên, có 4 ca nô, nhận yêu cầu qua bài Facebook của trưởng nhóm và một số điện thoại ([Tuổi Trẻ, 23/9/2026](https://tuoitre.vn/chuyen-chua-biet-ve-doi-cuu-ho-khan-cap-tu-lap-nghe-co-nguoi-gap-nan-la-phi-di-cuu-100260923162302431.htm)). Nhưng các đội này không trả tiền.

**Tiền nằm ở quỹ tỉnh, và phần mềm chỉ là một dòng nhỏ.** Ví dụ TP.HCM năm 2026 ([VietnamPlus, 18/6/2026](https://www.vietnamplus.vn/tp-ho-chi-minh-du-kien-chi-gan-664-ty-dong-cho-phong-chong-thien-tai-post1117180.vnp)):

- Quỹ phòng, chống thiên tai dự kiến chi gần **664 tỷ** trên nguồn thu khoảng 310 tỷ;
- trong đó ứng phó 50 tỷ, cứu trợ và phục hồi hơn 513 tỷ;
- đến 15/6/2026 mới giải ngân khoảng 36,32 tỷ.

Tỉnh nhỏ hơn có quỹ vài chục tỷ, ví dụ Đồng Nai thu 62,1 tỷ năm 2025 ([Đại biểu Nhân dân](https://daibieunhandan.vn/phat-huy-vai-tro-chien-luoc-trong-phong-chong-thien-tai-10417199.html) [S]). Phần lớn quỹ đi vào cứu trợ và giải ngân chậm, nên chu kỳ bán hàng sẽ dài.

Các đường đi phù hợp với một sản phẩm sinh viên, theo thứ tự khả thi:

1. **Lõi miễn phí cho đội tình nguyện và thử nghiệm không thu phí** ở cấp xã hoặc Sở, để có dữ liệu và lời chứng thực.
2. **Nhiệm vụ khoa học công nghệ cấp tỉnh** dùng ngân sách theo Nghị quyết 57-NQ/TW, quy định tối thiểu 3% chi ngân sách hằng năm cho khoa học, công nghệ, đổi mới sáng tạo và chuyển đổi số ([Tạp chí Công Thương](https://tapchicongthuong.vn/bo-chinh-tri-ra-nghi-quyet-thuc-day-phat-trien-khoa-hoc--cong-nghe-va-chuyen-doi-so-131599.htm) [S]).
3. **Cơ chế thử nghiệm có kiểm soát (sandbox)** theo Luật Trí tuệ nhân tạo, cùng Quỹ Phát triển AI quốc gia và "phiếu AI" cho đơn vị ứng dụng ([VnEconomy](https://vneconomy.vn/luat-tri-tue-nhan-tao-se-co-hieu-luc-tu-ngay-132026.htm)). Sandbox theo Luật Công nghiệp công nghệ số 71/2025 cũng là một lựa chọn ([Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Cong-nghiep-cong-nghe-so-2025-so-71-2025-QH15-621341.aspx) [S]).
4. **Trở thành mô-đun của nhà tích hợp lớn** thay vì bán trực tiếp. Viettel đã làm hơn 40 trung tâm điều hành thông minh ([Báo Đầu tư](https://baodautu.vn/bi-quyet-xay-dung-trung-tam-do-thi-thong-minh-cua-viettel-solutions-d226187.html) [S]); Zalo là kênh cảnh báo theo thỏa thuận 2026–2028.
5. **Đồng hành CSR với nhà mạng.** Viettel, VNPT và MobiFone đã cứu mạng, cho roaming liên mạng và tặng data trong lũ 11/2025 ([Đại biểu Nhân dân](https://daibieunhandan.vn/viettel-dong-hanh-voi-nguoi-dan-vung-thien-tai-10396776.html) [S]). Đây là giả thuyết hợp tác, chưa có cam kết.

**Hội Chữ thập đỏ chỉ là đối tượng có thể hợp tác, chưa có thỏa thuận.** Không tìm thấy nguồn nào về hệ thống thông tin hay vai trò điều phối yêu cầu cứu nạn của Hội Chữ thập đỏ, nên hồ sơ không nêu đơn vị này như khách hàng, nhà tài trợ hay đối tác đã xác định. Hồ sơ chỉ đề xuất mời Hội làm cố vấn hoặc đối tác thí điểm, chưa liên hệ.

**Quy mô thị trường nên trình bày bằng số đếm, không bằng tiền.**

- **Số đếm:** 3.321 ban chỉ huy cấp xã, 34 ban chỉ huy cấp tỉnh, và từ 2027 thêm 34 trung tâm 113 cấp tỉnh ([VnEconomy](https://vneconomy.vn/sau-sap-xep-ca-nuoc-co-3-321-don-vi-hanh-chinh-cap-xa-giam-gan-67-don-vi.htm) [S]).
- **Số tiền tham khảo:** phần mềm an toàn công cộng châu Á–Thái Bình Dương ước 3,69 tỷ USD (2022) lên 7,71 tỷ USD (2030) theo The Insight Partners ([MarketResearch.com](https://marketresearch.com/TIP-Knowledge-Services-v4095/Asia-Pacific-Public-Safety-Software-38436397) [S]). Các báo cáo thương mại lệch nhau đến một bậc độ lớn, nên chỉ nêu như số tham khảo.
- **Giá:** không có điểm giá công khai nào cho phần mềm tương đương mua bởi tỉnh. Mọi mức giá đội đưa ra phải ghi là giả định. Mức Mỹ 40.000–350.000 USD/trung tâm/năm ở mục 3.3 chỉ để đối chiếu.

### 9.5 Lộ trình thí điểm: một phường TP.HCM và một xã miền Trung

**Địa điểm 1: một phường/xã hay ngập của TP.HCM**, dưới Ban Chỉ huy PTDS thành phố. Lý do chọn:

- gần đội và gần HUIT;
- nguy cơ mãn tính do triều cường cộng mưa;
- thành phố đang tự đầu tư phần mềm: "Giám sát thiên tai TP.HCM" dự kiến dùng từ 9/2026 ([Znews/VOV](https://znews.vn/tphcm-du-kien-su-dung-phan-mem-giam-sat-thien-tai-tu-thang-92026-post1660740.html)), và tổng đài 113 hợp nhất có AI và định vị người gọi giai đoạn 2026–2028 ([Đại biểu Nhân dân](https://daibieunhandan.vn/tp-ho-chi-minh-tich-hop-tong-dai-khan-cap-113-114-115-thanh-tong-dai-113-10441635.html)).

Ở đây [Tên dự án] phải định vị là lớp gom và kiểm chứng xuất dữ liệu sang các hệ thống đó, không phải hệ thống song song.

**Địa điểm 2: một xã ở phía đông Đắk Lắk (vùng Phú Yên cũ)**, nơi chịu nặng nhất tháng 11/2025 và có đội tình nguyện có tổ chức. Phương án thay thế là Huế hoặc Đà Nẵng (lũ lặp lại năm 2025), hoặc Hà Tĩnh, nơi đã có văn hóa thí điểm cảnh báo sớm số ([dmc.gov.vn](https://dmc.gov.vn/news-detail/survey-and-evaluate-the-scaling-up-of-digital-transformation-application-models-in-community-based-early-warning-and-disaster-response--cd14596-32.html?lang=en-US) [S]).

**Ba giai đoạn, mỗi giai đoạn có điều kiện dừng:**

1. **Diễn tập trên bàn.** Dùng trình phát lại với cán bộ và trưởng đội thật. Thu nhận xét và bổ sung luật chính sách.
2. **Chế độ bóng (shadow mode).** Hệ thống chạy song song, không ảnh hưởng quyết định. Đo mức khớp giữa đề xuất AI và quyết định của người, tỷ lệ phân loại thiếu P1 và gánh nặng thêm cho bàn trực.
3. **Vận hành có người duyệt trong một mùa mưa lũ.**

Tiêu chí chuyển giai đoạn được đăng ký trước:

- vi phạm chính sách = 0;
- phân loại thiếu P1 dưới ngưỡng mục tiêu ở mục 8.2;
- người dùng không báo tăng tải.

Nếu không đạt, quay lại giai đoạn trước. Bộ Khoa học và Công nghệ đã cảnh báo bản đồ cứu hộ tự phát với dữ liệu chưa kiểm chứng có thể làm lệch hướng cứu nạn ([Nông nghiệp và Môi trường](https://nongnghiepmoitruong.vn/sai-lech-tu-ban-do-cuu-ho-tu-phat-co-the-gay-nguy-hiem-d787554.html) [S]). Vì vậy **không bao giờ đưa hệ thống vào vận hành thật mà bỏ qua chế độ bóng.**

### 9.6 Pháp lý: kế hoạch như thể sản phẩm thuộc nhóm rủi ro cao

| Văn bản | Nội dung liên quan | Hệ quả cho [Tên dự án] | Độ chắc chắn |
|---|---|---|---|
| **Luật Trí tuệ nhân tạo 134/2025/QH15** (hiệu lực 1/3/2026) | Ba mức rủi ro. Nhà cung cấp tự phân loại trước khi đưa vào sử dụng, lưu hồ sơ, thông báo cơ quan có thẩm quyền với mức trung bình và cao. Hệ thống rủi ro cao phải đánh giá sự phù hợp trước khi dùng. Khi cơ quan nhà nước dùng AI, AI không được thay thế thẩm quyền quyết định và người quyết định chịu trách nhiệm cuối cùng. Cấm cản trở cơ chế giám sát, can thiệp của con người. Người dùng phải biết mình đang tương tác với AI ([Báo Lâm Đồng](https://baolamdong.vn/nhung-noi-dung-dang-chu-y-cua-luat-tri-tue-nhan-tao-424169.html); [VnEconomy](https://vneconomy.vn/luat-tri-tue-nhan-tao-se-co-hieu-luc-tu-ngay-132026.htm)) | Hồ sơ tự phân loại; nhãn "Bạn đang nhắn với trợ lý AI" trên mọi kênh; nút duyệt của người cho mọi lệnh điều động; nhật ký; quy trình xử lý sự cố | Đọc qua báo chí; toàn văn trên [Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Tri-tue-nhan-tao-2025-so-134-2025-QH15-679013.aspx) |
| **NĐ 142/2026/NĐ-CP và QĐ 33/2026/QĐ-TTg** (danh mục rủi ro cao, hiệu lực 15/8/2026) | Hệ thống là rủi ro cao nếu có thể gây hại đáng kể tới "tính mạng, sức khỏe, quyền và lợi ích hợp pháp" và không thuộc trường hợp loại trừ. Phải bảo đảm "sự giám sát, kiểm soát và khả năng can thiệp của con người". Hệ thống ra mắt trong 6 tháng sau 15/8/2026 phải tuân thủ trước 1/3/2027 ([Thư viện Nhà đất](https://thuviennhadat.vn/vbpl/nghi-dinh-142-2026-nd-cp-huong-dan-luat-tri-tue-nhan-tao-696080.html) [S]) | Xếp ưu tiên cứu nạn ảnh hưởng tính mạng nên **lập kế hoạch như rủi ro cao**: đánh giá sự phù hợp trước khi vận hành thật; mốc làm việc là 1/3/2027 | **Thấp**: đọc qua bản tóm tắt. Phụ lục ngành (ứng phó khẩn cấp có trong danh mục không) và trường hợp loại trừ **chưa xác minh — việc cần kiểm tra quan trọng nhất** |
| Chế tài Luật AI | Tiêu đề một bài báo ngụ ý mức phạt tới 2 tỷ đồng ([Vietcetera](https://vietcetera.com/vn/luat-ai-co-hieu-luc-can-biet-gi-de-tranh-boc-hoi-2-ty)) | Không đưa con số lên slide khi chưa đối chiếu | Chưa xác minh |
| **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 + NĐ 356/2025/NĐ-CP** (hiệu lực 1/1/2026; thay NĐ 13/2023) | Điều 19 khoản 1 cho phép xử lý không cần đồng ý "để bảo vệ tính mạng, sức khỏe… trong trường hợp cấp bách" và "để giải quyết tình trạng khẩn cấp". Khoản 2 buộc có cơ chế giám sát: quy trình, phân công trách nhiệm, biện pháp bảo vệ, đánh giá rủi ro định kỳ, kiểm tra tuân thủ, kênh khiếu nại ([Luật sư Việt Nam](https://lsvn.vn/cac-truong-hop-xu-ly-du-lieu-ca-nhan-khong-can-su-dong-y-cua-chu-the-tu-01-01-2026-a167690.html)). NĐ 356 ban hành mẫu hồ sơ đánh giá tác động xử lý và hồ sơ chuyển dữ liệu ra nước ngoài; Điều 41 cho doanh nghiệp nhỏ và khởi nghiệp gia hạn 5 năm cho một số nghĩa vụ ([PwC](https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html) [S]). Chế tài theo NĐ 330/2026 từ 19/8/2026 ([LuatVietnam](https://luatvietnam.vn/legal-updates/the-latest-law-on-personal-data-protection-and-the-guiding-documents-892-106778-article.html)); một bình luận nói mức phạt tới 5% doanh thu ([VCCI](https://www.vcci.com.vn/tin-tuc/luat-bao-ve-du-lieu-ca-nhan-luu-y-ve-hanh-lang-phap-ly-moi-cho-doanh-nghiep) [S]) | Tiếp nhận SĐT, vị trí, sức khỏe trong lúc khẩn cấp là hợp pháp, nhưng **không** bao gồm lưu giữ vô thời hạn hay tái sử dụng. Sản phẩm cần chính sách lưu giữ và xóa, phân quyền, kênh khiếu nại, hồ sơ đánh giá tác động (DPIA). Né chuyển dữ liệu ra nước ngoài bằng che PII và mô hình cục bộ, vì như thế đơn giản hơn lập hồ sơ chuyển | Điều 19 đọc qua trang luật sư; thời hạn báo vi phạm (72 giờ hay được nhắc) và việc ân hạn có loại trừ dữ liệu nhạy cảm hay không **chưa xác minh** |
| **Luật An ninh mạng 116/2025** + NĐ 53/2022 | Mục 9.3 | Lưu trú trong nước; nhật ký ≥ 12 tháng | Một phần [S] |
| **Luật Phòng thủ dân sự 18/2023/QH15** (hiệu lực 1/7/2024, sửa bởi Luật 98/2025) và **NĐ 200/2025/NĐ-CP** (hiệu lực 23/8/2025) | Điều 3 khoản 7: hành động nhân đạo, công bằng, minh bạch, ưu tiên nhóm dễ tổn thương ([Bộ Tư pháp](https://vbpl.moj.gov.vn/TW/Lists/vbpq/Attachments/167216/18.2023.QH15.doc); [văn bản hợp nhất](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/9/132-vbhn-vpqh.signed.pdf) [S]). Chủ tịch UBND xã là Trưởng Ban Chỉ huy PTDS xã ([Luật sư Việt Nam](https://lsvn.vn/chu-tich-ubnd-xa-se-dong-thoi-la-truong-ban-ban-chi-huy-phong-thu-dan-su-tu-23-8-a160291.html)) | Trọng số "nhóm dễ tổn thương" trong công thức ưu tiên có căn cứ pháp lý. Người dùng quyết định là Ban Chỉ huy xã | Nguồn chính thức cho luật; điều khoản qua bản tóm tắt |
| Quy chế 112 | Bảo mật dữ liệu cuộc gọi, tin nhắn; chỉ lưu khi cần ([Báo Lào Cai](https://baolaocai.vn/van-hanh-tong-dai-112-tiep-nhan-thong-tin-khan-cap-tren-toan-quoc-post882172.html)) | Thời hạn xóa PII sau khi đóng sự vụ | Báo chí |
| Điều khoản Meta; luật mạng xã hội | Cấm thu thập tự động ([Meta](https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection)) | Chỉ nhận tin chủ động qua kênh của chính đơn vị; không cào dữ liệu | Nguồn gốc |
| Chế tài tin giả trong thiên tai | Phạt cá nhân 5–10 triệu đ ([VnExpress International](https://e.vnexpress.net/news/news/fake-news-online-scams-spread-during-typhoon-yagi-4792554.html) [S]) | Sitrep và tin phản hồi chỉ dùng dữ liệu đã kiểm chứng, có nhãn trạng thái | [S] |

Các nghĩa vụ pháp lý trở thành **sản phẩm bàn giao**, không phải lời hứa:

- hồ sơ tự phân loại AI;
- bản nháp DPIA theo mẫu NĐ 356;
- chính sách lưu giữ và xóa;
- quy trình xử lý sự cố;
- nhãn AI trên mọi kênh;
- nhật ký duyệt và ghi đè.

Đến Chung kết, đội nên có ít nhất bản nháp hai hồ sơ đầu, vì giám khảo doanh nghiệp sẽ hỏi.

### 9.7 Rủi ro và cách giảm thiểu

| Rủi ro | Biểu hiện | Giảm thiểu | Chỉ số theo dõi |
|---|---|---|---|
| Thiên lệch tự động hóa | Cán bộ làm theo gợi ý sai; nghiên cứu y khoa đo được mức giảm 14 điểm phần trăm ([medRxiv 2025](https://www.medrxiv.org/content/10.1101/2025.08.23.25334280.full.pdf) [S, chưa đối chiếu bài gốc]) | Người đánh giá độc lập trước khi xem gợi ý cho ca P1; tô màu độ tin cậy; ghi mọi lần ghi đè; diễn tập có cài gợi ý sai | Tỷ lệ bị dẫn sai trong diễn tập |
| Phân loại thiếu P1 | Người sắp nguy hiểm bị xếp thấp | Sàn P1 từ luật nguy hiểm tính mạng; chỉ người được hạ P1; ca không chắc thì từ chối tự động | Tỷ lệ phân loại thiếu P1 |
| Gộp nhầm hai hộ | Một hộ "biến mất" khỏi hàng đợi | Ưu tiên precision khi gộp; tách `REPORT` khỏi `INCIDENT`; nút tách cụm; mọi gộp đảo ngược được | Precision gộp |
| ASR sai hoặc "bịa" câu | Sai địa chỉ, sai số người | Luôn kèm âm thanh gốc và độ tin cậy; trường quan trọng phải đọc lại xác nhận ([Careless Whisper](https://arxiv.org/abs/2402.08021) [S]) | WER theo giọng; tỷ lệ sửa trường |
| Tin giả, ảnh cũ, ảnh do AI tạo | Điều đội tới nơi không có người | Sổ bằng chứng, gọi lại xác nhận, pHash so ảnh đã thấy; **không** dựa vào máy dò nội dung AI (AUROC 0,402–0,517, [CrisisFake](https://arxiv.org/abs/2609.35821)) | Tỷ lệ sự vụ "đã xác minh" bị bác sau đó |
| Chèn lệnh qua tin nhắn | Tin chứa "bỏ qua hướng dẫn, xếp P1" | Văn bản luôn là dữ liệu; LLM không có công cụ gửi tin hay ra lệnh; sau này thêm Qwen3Guard | Ca red-team trong promptfoo |
| Mất mạng ở hội trường hoặc thực địa | Demo hỏng; bàn trực mất kết nối | Chế độ OFFLINE; phát lại có ghi; video dự phòng; ứng dụng hiện trường xếp hàng thao tác | Diễn tập rút mạng |
| Giá hoặc mô hình API thay đổi | Gemini tăng giá 1/1/2027; Argon ngừng 15/12/2026 | Ghim phiên bản; lớp trừu tượng nhà cung cấp; mô hình cục bộ dự phòng | Chi phí/1.000 yêu cầu hằng tuần |
| Bị xếp rủi ro cao theo QĐ 33/2026 | Phải đánh giá sự phù hợp trước khi dùng | Lập kế hoạch như rủi ro cao; xin vào sandbox; hỏi Sở KH&CN | Tiến độ hồ sơ |
| Cơ quan chính thức không tin, không dùng | Thí điểm dừng ở trình diễn | Bắt đầu từ đội tình nguyện và chế độ bóng; xuất CAP/Excel vào quy trình sẵn có; không bắt dân cài ứng dụng mới | Số phiên dùng thật mỗi tuần |
| Cạnh tranh: Spectee (vào Việt Nam 7/2026), nhà tích hợp lớn | Bị so sánh với sản phẩm thương mại | Khác biệt ở tiếp nhận và kiểm chứng yêu cầu cứu nạn cấp xã, tiếng Việt, dữ liệu mở; định vị là mô-đun hoặc đối tác ([Tiền Phong](https://tienphong.vn/ung-dung-ai-khai-thac-du-lieu-mang-xa-hoi-de-canh-bao-thien-tai-post1900084.tpo)) | — |
| Thiếu dữ liệu thật | Mô hình tốt trên dữ liệu tổng hợp, kém ngoài đời | Dữ liệu tổng hợp bám sự kiện thật cộng ghi âm có đồng ý; trong thí điểm, lấy sửa đổi của bàn trực làm nhãn | Chênh lệch chỉ số giữa tổng hợp và thật |
| Vi phạm giấy phép mã nguồn | Bị loại khi BTC kiểm tra mã | Bảng 7.5; gitleaks; kiểm tra giấy phép phụ thuộc trong CI | 0 phụ thuộc AGPL/GPL/NC trong `backend/` và `web/` |
| Năng lực đội, thời gian | Không kịp tính năng | Lát cắt dọc trước; danh sách cắt giảm định sẵn (mục 10.1) | Tính năng chạy được theo ngày |

## 10. Kế hoạch: một lát cắt dọc cho 12/12, đo đạc thật cho 08/01

### 10.1 Ba ngày đến Vòng Loại (tối thứ Tư 9/12 đến sáng thứ Bảy 12/12/2026)

**Nguyên tắc: một lát cắt dọc chạy đầu–cuối trên một kịch bản, không phải năm tính năng chạy dở.** Demo Vòng Loại chỉ gồm những gì dưới đây; mọi thứ khác nói là "kế hoạch đến Chung kết".

| # | Thành phần demo 12/12 | Mức hoàn thiện | Ghi chú trung thực khi trình bày |
|---|---|---|---|
| 1 | Trình phát lại kịch bản S1 (Đông Đắk Lắk 19–21/11/2025), 60–80 tin có nhãn, đồng hồ 60x | Chạy thật | "Dữ liệu tổng hợp bám dòng thời gian thật" |
| 2 | Trích xuất có kiểu → `ExtractedRequest`; tin không dấu/teencode; tên huyện/tỉnh cũ | Kết quả lưu sẵn cho mọi tin, 1–2 tin chạy trực tiếp | Nhãn "cached/live" hiển thị trên giao diện |
| 3 | Chuẩn hóa địa chỉ cũ→mới bằng `vietnamadminunits`, hiển thị cả hai | Chạy thật, ngoại tuyến | — |
| 4 | Gộp trùng: khối không gian–thời gian + nhúng + SĐT băm; ví dụ ba người thân báo cùng một hộ | Chạy thật | Ngưỡng đặt tay, chưa hiệu chuẩn |
| 5 | Chấm ưu tiên: quy tắc + công thức đa tiêu chí + sàn P1, lý do có trích bằng chứng | Chạy thật | Trọng số ban đầu minh họa (mục 6.3) |
| 6 | Bàn trực: hàng đợi, bản đồ MapLibre + PMTiles cục bộ, lớp vùng ngập minh họa tổng hợp (`data/reference/flood_zones.geojson`, `minh_hoa_tong_hop`; chưa tải EMSR848), panel bằng chứng | Chạy thật | Vùng ngập là dữ liệu tổng hợp, không cộng vào độ tin cậy |
| 7 | Điều động: VROOM đề xuất trên ma trận thời gian ước lượng (đường chim bay × 1,4 chia tốc độ giả định); nút duyệt (LangGraph `interrupt()`); thẻ nhiệm vụ | Chạy thật | Tuyến tránh ngập tính sẵn: **dời sang GĐ1** (F23), là [Mục tiêu] Chung kết. Bản 12/12 chưa có ma trận đường thật và chưa tránh vùng ngập |
| 8 | Kênh sống: bot Telegram hoặc Zalo Bot chạy long polling qua điểm phát 4G; giám khảo nhắn một tin | Ngoài cam kết trên sân khấu | Demo chạy OFFLINE, mặc định tin gõ vào form web cục bộ; bot để sang GĐ1 |
| 9 | Sitrep tiếng Việt + xuất CAP 1.2 XML | Chạy thật | Số liệu điền từ CSDL |
| 10 | Công tắc OFFLINE: rút mạng, chạy `gemma4:e4b` qua Ollama cho một tin | Ngoài cam kết trên sân khấu | Demo OFFLINE chỉ dùng bộ quy tắc, không gọi mô hình; mô hình cục bộ để sang GĐ1 |
| 11 | Nhật ký quyết định chỉ ghi thêm (băm nối chuỗi) | Chạy thật | — |
| 12 | Video dự phòng 3 phút | Quay chiều thứ Sáu | — |

**Không có trong demo 12/12:** giọng nói trực tiếp (chỉ một đoạn đã phiên âm), ảnh, hiệu chuẩn conformal, baseline người, Valhalla. **Danh sách cắt giảm định sẵn** nếu trễ, theo thứ tự cắt:

1. Kênh sống: thay bằng form web.
2. VROOM: thay bằng luật "đội gần nhất còn chỗ" theo đường chim bay.
3. CAP XML: chỉ còn sitrep văn bản.
4. LLM cục bộ trực tiếp: chỉ còn kết quả lưu sẵn có nhãn.

**Không bao giờ cắt:** gộp trùng, ưu tiên có lý do, nút duyệt của người, nhật ký và bản đồ. Đây là năm thứ chứng minh luận điểm.

| Thời gian | Trưởng nhóm / thuyết trình | Backend / điều phối | AI / dữ liệu | Frontend / bản đồ |
|---|---|---|---|---|
| Tối T4 9/12 | Chốt tên sản phẩm thay "[Tên dự án]"; email hỏi BTC về tính nguyên gốc (mục 3.5); dàn ý báo cáo ngắn | Repo, CLAUDE.md/AGENTS.md, hook, gitleaks; Spec Kit: hiến pháp + spec lát cắt dọc; schema Pydantic | Viết 60–80 tin S1 + nhãn; tải EMSR848, `vietnamadminunits`, CSDL tỉnh/xã | Khung Next.js + shadcn; cắt PMTiles tỉnh demo; MapLibre chạy cục bộ |
| T5 10/12 | Viết báo cáo ngắn mục 1–3; slide khung | `StateGraph` LangGraph: intake → chuẩn hóa → gộp → ưu tiên; Postgres/PostGIS; nhật ký | Prompt trích xuất + bộ đệm; công thức ưu tiên + sàn P1; ngưỡng gộp; 20 ca promptfoo | Hàng đợi, panel bằng chứng, lớp ngập; SSE từ backend |
| Sáng T6 11/12 | Slide kiến trúc, chi phí, pháp lý | Bước điều động VROOM + `interrupt()`; sitrep + CAP; công tắc OFFLINE | Bot Telegram/Zalo long polling; tin giám khảo; kiểm tra Ollama | Nút duyệt/ghi đè; thẻ nhiệm vụ; nhãn cached/live |
| Chiều T6 11/12 | **16:00 đóng băng mã.** Tập pitch 3 lần có bấm giờ; hoàn thiện báo cáo ngắn | Sửa lỗi; chạy promptfoo + pytest | Quay video dự phòng | Thử trên điểm phát 4G, màn chiếu độ phân giải thấp |
| Sáng T7 12/12 | Có mặt sớm, thử máy chiếu và mạng | Bật chế độ OFFLINE sẵn | Mang bản sao repo + video trên USB | — |

**Báo cáo ngắn cho Vòng Loại** (gợi ý 6–8 trang):

1. Bài toán và số liệu (mục 1).
2. Người dùng, khoảng trống, định vị một câu (mục 2).
3. Giải pháp và lý do bỏ "tự trị" (mục 4.1–4.2).
4. Kiến trúc: sơ đồ 5.1 và chuỗi quyết định 6.2.
5. Những gì demo đã chạy được. Chỉ mô tả chức năng; **không** nêu số đo hiệu năng khi chưa có tập kiểm thử đóng băng.
6. Khả thi: chi phí 9.1, pháp lý 9.6.
7. Kế hoạch đến Chung kết, cùng chỉ số và mục tiêu, ghi rõ [Mục tiêu].
8. Công trình liên quan (Aegis, S-AegisFortis, thongtincuuho, Cuuhomientrung) và khai báo dùng công cụ AI.

**Dàn ý thuyết trình khoảng 5 phút:**

| Thời gian | Nội dung | Bằng chứng trên slide |
|---|---|---|
| 0:00–0:40 | Mở bằng câu của người dân Đắk Lắk 20/11/2025 "từ chiều giờ đang gọi cứu hộ không được"; công an tỉnh đăng số di động từng cán bộ | Ảnh chụp bài báo; 484 người chết/mất tích năm 2025 |
| 0:40–1:20 | Bản đồ tình nguyện ra đời trong vài giờ nhưng trùng lặp, lỗi thời, chưa xác minh, không nối được với 112/ban chỉ huy | Trích người sáng lập; cảnh báo của Bộ KH&CN |
| 1:20–1:50 | Câu định vị; "AI đề xuất, người chỉ huy quyết định" | Một slide |
| 1:50–3:50 | **Demo**: phát lại → cụm trùng → ưu tiên có lý do → bản đồ → duyệt điều động → sitrep/CAP; giám khảo nhắn một tin; rút mạng | Màn hình thật |
| 3:50–4:30 | Vì sao tin được: bàn giao có kiểu, solver quyết, nhật ký; khớp Luật AI; khoảng 160 đ/yêu cầu | Sơ đồ 6.2; bảng 9.1 |
| 4:30–5:00 | Đến Chung kết: 300–1.000 tin có nhãn, baseline người, thí điểm hai địa phương | Bảng chỉ số với nhãn [Mục tiêu] |

### 10.2 Bốn tuần đến Chung kết (13/12/2026 đến 08/01/2027)

| Tuần | Việc chính | Đầu ra kiểm tra được |
|---|---|---|
| 1 (13–19/12) | Mở rộng dữ liệu lên 300+ tin cho S1–S4; hai người gán nhãn độc lập + kappa; ghi âm có đồng ý (Bắc/Trung/Nam); đóng băng tập kiểm thử; pipeline giọng nói (faster-whisper/PhoWhisper); mô-đun ảnh `gemma4:e4b` | Tập dữ liệu + datasheet; kappa; WER sơ bộ |
| 2 (20–26/12) | Trạm kiểm chứng đầy đủ (Open-Meteo, đa giác ngập, trạng thái gọi lại); từ chối conformal hiệu chuẩn trên tập hiệu chuẩn; tránh ngập bằng Valhalla `exclude_polygons` hoặc dự phòng PostGIS; VROOM với kỹ năng, sức chứa; Langfuse | Bảng ngưỡng; ca kiểm thử ràng buộc định tuyến |
| 3 (27/12–2/1) | **Buổi baseline người**: 3–5 tình nguyện viên × 100 yêu cầu; chạy đánh giá đầy đủ, cắt bỏ, pass^5; log `usage` thật và **cập nhật giá 1/1/2027**; phỏng vấn 2–3 người thực hành (cán bộ xã, trưởng đội cứu hộ); bản nháp hồ sơ tự phân loại AI và DPIA | Bảng kết quả có khoảng tin cậy; trích phỏng vấn; bảng chi phí đo thật |
| 4 (3–7/1) | Đóng băng mã 5/1; báo cáo cuối; tập 5 lần với hỏi–đáp giả (mục 12); video dự phòng mới; rà soát thể lệ về tỷ lệ trùng lặp văn bản và khai báo AI | Bản nộp cuối; kịch bản thuyết trình |

**Kịch bản thuyết trình Chung kết (7–10 phút, rồi 3–5 phút hỏi–đáp):**

| Thời gian | Phần | Nội dung chính |
|---|---|---|
| 0:00–1:00 | Bài toán | Số liệu 2024–2025; câu chuyện Đắk Lắk; 115 TP.HCM nhận kỷ lục 2.003 cuộc ngày 19/9/2026 — móc nối với giám khảo tại TP.HCM |
| 1:00–2:00 | Người dùng và khoảng trống | Ban Chỉ huy PTDS xã theo NĐ 200/2025; đội tình nguyện; hệ thống hiện có làm được gì, thiếu gì |
| 2:00–3:00 | Giải pháp và vì sao không "tự trị" | RCT Corti; DORA 53,74% so với 80,48%; Luật AI 134/2025 |
| 3:00–4:00 | Kiến trúc | Sơ đồ 5.1; supervisor tất định; trạm kiểm chứng; solver quyết; nhật ký; công nghệ mã nguồn mở |
| 4:00–7:00 | **Demo trực tiếp** | Luồng 9 bước bên dưới |
| 7:00–8:30 | Kết quả | Bộ dữ liệu; chỉ số đo thật so với baseline (FCFS, từ khóa, PhoBERT, LLM zero-shot, nhóm người); cắt bỏ; **các ca hỏng**, nói thẳng |
| 8:30–9:30 | Khả thi | Chi phí/1.000 yêu cầu và theo tháng; lưu trú dữ liệu; pháp lý; lộ trình thí điểm |
| 9:30–10:00 | Định hướng | Lộ trình 6–12 tháng; lời mời hợp tác thí điểm |

**Luồng demo trực tiếp Chung kết** (3 phút; có video dự phòng cho từng bước):

1. Bật phát lại S1 ở 60x: hàng đợi đầy dần, bộ đếm "tin vào / sự vụ" cho thấy mức giảm trùng lặp.
2. Giám khảo nhắn một tin không dấu qua bot. Tin hiện lên kèm các trường đã trích và địa chỉ cũ→mới.
3. Mở một cụm: ba người thân báo cùng một hộ đã được gộp. Sổ bằng chứng gồm lượng mưa, đa giác ngập Copernicus và trạng thái gọi lại.
4. Ưu tiên: một ca P1 có lý do trích bằng chứng. Một ca bị từ chối tự động nằm ở hàng "Cần người xem".
5. Điều động: VROOM đề xuất, tuyến tránh đa giác ngập. Người chỉ huy sửa một lệnh rồi duyệt. Nhật ký ghi dòng mới có mã băm.
6. Tin phản hồi theo mẫu gửi lại người dân, kèm mã phiếu.
7. Sitrep và CAP XML.
8. Rút mạng: hệ thống tiếp tục ở chế độ OFFLINE với mô hình cục bộ, nhãn "cached/live" hiển thị rõ.
9. Mở vết Langfuse của một yêu cầu để thấy từng bước, từng lần gọi mô hình và chi phí.

### 10.3 Lộ trình 6–12 tháng sau cuộc thi

| Mốc | Việc | Điều kiện |
|---|---|---|
| 1–2/2027 | Công bố mã nguồn với giấy phép đội chọn; công bố bộ dữ liệu tổng hợp + ghi âm có đồng ý kèm datasheet; viết bài báo về bộ dữ liệu và phương pháp đánh giá | Không chứa PII thật |
| Trước 1/3/2027 | Hồ sơ tự phân loại AI, DPIA, chính sách lưu giữ; tìm hiểu đường vào sandbox | Nếu thí điểm với cơ quan nhà nước |
| 3–6/2027 | Diễn tập trên bàn rồi chế độ bóng với một phường TP.HCM và một đội cứu hộ ở Đắk Lắk; thu sửa đổi của bàn trực làm nhãn; tinh chỉnh phobert-base/large | Có thư đồng ý hợp tác |
| 6–9/2027 | Xin duyệt trước mẫu ZBS; Zalo OA chính thức; ứng dụng hiện trường đồng bộ khi có mạng; trước mùa mưa lũ miền Trung, chạy thử có người duyệt | Chế độ bóng đạt tiêu chí chuyển giai đoạn |
| 9–12/2027 | Vận hành có người duyệt trong mùa lũ; đánh giá công khai; đề xuất nhiệm vụ KH&CN cấp tỉnh; trao đổi xuất CAP sang trung tâm 113 hợp nhất của TP.HCM (2026–2028); A2A chỉ khi cơ quan khác có tác tử cần liên thông | Kết quả thí điểm |

## 11. Ánh xạ năm nhóm tiêu chí chấm điểm sang bằng chứng

| Nhóm tiêu chí | Giám khảo sẽ tìm | Bằng chứng của đội | Mục | Có ở 12/12? | Có ở 08/01? |
|---|---|---|---|---|---|
| (1) Phân tích bài toán & tính cấp thiết | Số liệu thật, người dùng thật, khoảng trống rõ | 484 người chết/mất tích 2025; Đắk Lắk 11/2025; 115 TP.HCM 2.003 cuộc; bảng hệ thống hiện có; khoảng trống "lớp giữa"; phỏng vấn người thực hành | 1, 2 | Có (trừ phỏng vấn) | Có + trích phỏng vấn |
| (2) Smart & Innovation | Cái mới thật, không phải từ khóa | Chuỗi quyết định sáu tầng; trạm kiểm chứng bằng chứng độc lập; xử lý tiếng Việt không dấu/teencode/địa danh cũ–mới; từ chối có hiệu chuẩn; bảng từ khóa→thực chất; bộ dữ liệu tiếng Việt đầu tiên cho bài toán này | 6, 8 | Một phần | Có, kèm số đo |
| (3) Chất lượng kỹ thuật & mức hoàn thiện | Chạy thật, kiến trúc đúng, kiểm thử | Demo đầu–cuối; schema Pydantic; máy trạng thái có bất biến; nhật ký băm; promptfoo + pytest; vết Langfuse; chạy ngoại tuyến | 5, 7, 10 | Lát cắt dọc | Đầy đủ + pass^5 |
| (4) Khả thi, giá trị ứng dụng & định hướng | Ai dùng, ai trả, có hợp pháp, đi tiếp thế nào | Chi phí/1.000 yêu cầu và theo tháng; lưu trú trong nước; bảng pháp lý; mô hình tài trợ; lộ trình thí điểm có điều kiện dừng; rủi ro | 9, 10.3 | Có (ước tính) | Có (chi phí đo thật, hồ sơ nháp) |
| (5) Báo cáo, thuyết trình, demo & vấn đáp | Rõ ràng, trung thực, trả lời chắc | Báo cáo theo dàn ý 10.1; demo có phương án dự phòng; 15 câu hỏi khó đã chuẩn bị; ghi nhãn cached/live, [Mục tiêu], [S] | 10, 12 | Có | Có |

## 12. Mười lăm câu hỏi khó và cách trả lời

**1. "Đây có phải là chép Aegis không?"**
Không. Aegis được trích dẫn như công trình liên quan.

- Bài toán khác: lớp gom–kiểm chứng–bàn giao cho Ban Chỉ huy PTDS cấp xã Việt Nam, không phải "ngăn 911 sụp đổ".
- Kiến trúc khác: supervisor tất định, solver quyết, trạm kiểm chứng; không phải năm tác tử LLM trò chuyện.
- Dữ liệu tiếng Việt và mã do đội viết từ ngày đầu, có lịch sử Git.
- Repo Aegis không có giấy phép, nên về pháp lý cũng không thể sao chép.
- Đội đã chủ động hỏi BTC bằng email (việc phải làm trước 12/12, xem mục 3.5).

**2. "Sao không để AI tự quyết cho nhanh?"**
Vì bằng chứng cho thấy không nhanh hơn ở chỗ quan trọng:

- tác tử tốt nhất đạt 53,74% so với 80,48% của lộ trình chuẩn trên nhiệm vụ điều hành thảm họa ([DORA](https://arxiv.org/html/2605.11633v2));
- RCT duy nhất về AI hỗ trợ cuộc gọi cấp cứu không cải thiện kết quả ([JAMA Netw Open](https://pmc.ncbi.nlm.nih.gov/articles/PMC7788469)).

Phần tốn thời gian là đọc, gộp và xác minh, và những phần đó đã được tự động hóa. Người chỉ duyệt lệnh điều động. Luật AI cũng không cho AI thay thẩm quyền quyết định trong cơ quan nhà nước.

**3. "Nếu AI xếp sai và có người chết, ai chịu trách nhiệm? Xử lý SĐT, vị trí không cần đồng ý có hợp pháp không?"**
Về trách nhiệm: theo Luật AI, người quyết định chịu trách nhiệm cuối cùng; nhà cung cấp chịu nghĩa vụ quản lý rủi ro và xử lý sự cố. Thiết kế giảm rủi ro bằng bốn lớp:

- sàn P1 từ luật nguy hiểm tính mạng;
- chỉ người được hạ P1;
- ca không chắc thì chuyển người;
- nhật ký ghi ai quyết, dựa trên bằng chứng gì.

Về dữ liệu: Điều 19 khoản 1 Luật BVDLCN cho phép xử lý để bảo vệ tính mạng trong trường hợp cấp bách, kèm nghĩa vụ giám sát ở khoản 2. Đội đáp ứng bằng chính sách lưu giữ và xóa, phân quyền, kênh khiếu nại và lưu trú trong nước (mục 9.6).

**4. "Dữ liệu demo lấy từ đâu, có phải bịa không?"**
Là dữ liệu tổng hợp và được nói rõ như vậy.

- Dòng thời gian, địa danh và vùng ngập lấy từ báo chính thống và Copernicus EMSR848.
- Văn bản do đội viết theo các phong cách đã được báo chí mô tả.
- Hai người gán nhãn độc lập, có hệ số kappa.

Lý do không dùng tin thật: không có bộ tin kêu cứu tiếng Việt nào do người gán nhãn được công bố, và tin thật chứa PII.

**5. "Chống tin giả, ảnh cũ, deepfake thế nào?"**
Bằng đối chứng, không bằng máy dò: máy dò văn bản AI chỉ đạt AUROC 0,402–0,517 trên tin thảm họa ([CrisisFake](https://arxiv.org/abs/2609.35821)). Sổ bằng chứng gồm:

- số nguồn độc lập;
- khớp với vùng ngập và lượng mưa;
- pHash so với ảnh đã thấy;
- gọi lại xác nhận.

Chỉ gọi lại thành công mới được gắn nhãn "đã xác minh".

**6. "Mất mạng, mất điện thì sao?"**

- Hệ thống có ba chế độ; ở chế độ OFFLINE dùng mô hình cục bộ, bản đồ PMTiles và bộ đệm.
- Ứng dụng hiện trường xếp hàng thao tác và đồng bộ khi có mạng lại.
- Người dân không có dữ liệu di động dùng SMS qua 4G hoặc gọi 112. 2G đã tắt từ 15/9/2026, nên không còn dựa vào 2G.

**7. "Tại sao lại cần đa tác tử? Một LLM là đủ."**
Đồng ý một phần: sản phẩm không dùng "bầy tác tử".

- Chỉ phần song song được (trích xuất từng tin, đối chứng từng nguồn) mới chia cho nhiều worker.
- Quyết định gắn chặt nhau đặt ở quy tắc và solver.
- Hiệu quả đa tác tử dao động từ +80,8% đến −70% tùy cấu trúc công việc ([Kim và cs.](https://arxiv.org/abs/2512.08296)), và lỗi chủ yếu nằm ở thiết kế và kiểm chứng ([MAST](https://arxiv.org/html/2503.13657v3)).

Bảng đánh giá có thí nghiệm cắt bỏ "tác tử đơn so với quy trình supervisor".

**8. "Chi phí vận hành thật là bao nhiêu?"**
Với cấu hình lai:

- khoảng 6 USD cho 1.000 yêu cầu, tức khoảng 160 đ/yêu cầu;
- một tỉnh thí điểm tốn khoảng 5–10 triệu đ trong tháng nhàn rỗi và 23–28 triệu đ trong tháng 25.000 yêu cầu;
- khoảng 80–140 triệu đ/năm, chưa gồm nhân sự.

Khoản lớn nhất là SMS và máy chủ cố định, không phải AI. Các con số là ước tính; đến Chung kết sẽ thay bằng số đo `usage` thật.

**9. "Ai trả tiền?"**
Đội tình nguyện dùng miễn phí. Nguồn tiền tiềm năng:

- quỹ phòng, chống thiên tai cấp tỉnh (TP.HCM dự kiến chi gần 664 tỷ năm 2026);
- nhiệm vụ KH&CN theo Nghị quyết 57;
- sandbox và Quỹ AI theo Luật AI;
- trở thành mô-đun trong giải pháp của nhà tích hợp.

Đội không tuyên bố đã có khách hàng.

**10. "Khác gì bản đồ SOS của Zalo hay thongtincuuho.org?"**
Những bản đồ đó là kênh tiếp nhận và hiển thị. [Tên dự án] là lớp nằm sau chúng: gộp trùng xuyên kênh, kiểm chứng, theo dõi trạng thái, bàn giao vào chuỗi chỉ huy. Bộ KH&CN đã cảnh báo đúng điểm yếu dữ liệu chưa xác minh của bản đồ tự phát. Sản phẩm có thể nhận dữ liệu xuất từ các bản đồ đó như một nguồn tin, thay vì cạnh tranh.

**11. "Độ chính xác bao nhiêu?"**

- Ở Vòng Loại, đội không công bố con số, vì chưa có tập kiểm thử đóng băng.
- Ở Chung kết, đội báo cáo trên tập kiểm thử đóng băng, có khoảng tin cậy, so với năm baseline gồm cả nhóm người làm thủ công.
- Mọi mục tiêu đều ghi [Mục tiêu]. Các ca hỏng được trình bày, không giấu.

**12. "Gộp nhầm hai nhà thì một nhà bị bỏ rơi?"**
Thiết kế theo bốn nguyên tắc:

- ưu tiên precision khi gộp (mục tiêu ≥ 0,95);
- mỗi tin gốc được giữ nguyên trong `REPORT`;
- mọi lần gộp đều đảo ngược được bằng nút tách cụm;
- tin của nạn nhân không bao giờ bị xóa, chỉ được gắn vào cụm.

**13. "Người già không dùng smartphone thì sao?"**
Không bắt ai cài ứng dụng.

- Có kênh SMS, gọi điện (giọng nói) và người thân báo hộ; mô hình dữ liệu tách "người báo" khỏi "nạn nhân".
- Năm 2025, 68,6% người từ 60 tuổi trở lên dùng internet ([Cục Thống kê](https://www.nso.gov.vn/wp-content/uploads/2026/07/Thong-cao-bao-chi-ksms2025.pdf) [S]). Phần còn lại vẫn cần kênh thoại và cộng đồng, nên 112 và cán bộ thôn vẫn là đường chính.

**14. "Hệ thống có phải AGI? Có dùng JEPA?"**
Không.

- Đây là AI hẹp, kiểm chứng được, dùng cho một quy trình cụ thể.
- JEPA và "world model" chỉ là hướng nghiên cứu. Thứ đang chạy là mô-đun "nơi sắp xấu đi", dùng dữ liệu dự báo thật (Open-Meteo, Google Flood Forecasting, GFM).

Bảng từ khóa→thực chất ở mục 6.6 trả lời từng thuật ngữ.

**15. "Đội dùng AI viết code bao nhiêu? Có vi phạm thể lệ không?"**
Việc dùng AI được ghi lại và đặt dưới kiểm soát của đội:

- Có dùng tác tử AI lập trình, và đã khai báo trong repo: công cụ nào, phần nào, ai rà soát.
- Đặc tả, schema, luật chính sách, bộ kiểm thử và dữ liệu do đội viết và chịu trách nhiệm.
- Lịch sử Git từ ngày đầu.
- Mỗi thành viên giải thích được mô-đun mình phụ trách.
- Hook và CI chặn bí mật và phụ thuộc vi phạm giấy phép.

## 13. Phân vai cho đội 2–5 người và danh sách kiểm tra

| Vai | Trách nhiệm | Kỹ năng cần |
|---|---|---|
| A. Trưởng nhóm, sản phẩm, thuyết trình, pháp lý | Phạm vi, kế hoạch, báo cáo, slide, pitch, email BTC, hồ sơ pháp lý, phỏng vấn người thực hành | Viết, nói, đọc văn bản pháp luật |
| B. Backend và điều phối | LangGraph, FastAPI, Postgres/PostGIS, máy trạng thái, policy-as-code, nhật ký băm, bot kênh | Python, SQL |
| C. AI/NLP và đánh giá | Schema, prompt, trích xuất, gộp trùng, công thức ưu tiên, conformal, promptfoo, chỉ số, baseline | Python, ML cơ bản, thống kê |
| D. Frontend, GIS và định tuyến | Next.js, MapLibre/PMTiles, OSRM/VROOM/Valhalla, giao diện duyệt/ghi đè | TypeScript, GIS cơ bản |
| E. Dữ liệu, QA, trình phát lại | Viết và gán nhãn kịch bản, trình phát lại, kiểm thử đầu–cuối, video dự phòng, vận hành demo | Tỉ mỉ, viết tiếng Việt tự nhiên nhiều phong cách |

**Cách gộp vai theo số người:**

| Số người | Cách gộp |
|---|---|
| 5 người | Mỗi người một vai |
| 4 người | A; B; C+E; D |
| 3 người | A+E; B+C; D |
| 2 người | A+C+E; B+D |

Dù đội ít người, người gán nhãn thứ hai cho bộ dữ liệu phải là người khác người gán nhãn thứ nhất. Có thể nhờ bạn ngoài đội và ghi công.

**Danh sách kiểm tra trước 12/12/2026**

- [ ] Chốt tên sản phẩm (không chứa "Aegis"), thay mọi chỗ "[Tên dự án]"
- [ ] Đã gửi email hỏi BTC về tính nguyên gốc; lưu phản hồi
- [ ] Repo có lịch sử Git từ ngày đầu, CLAUDE.md/AGENTS.md, hook, gitleaks; không có SĐT/email/MSSV của đội trong repo công khai
- [ ] Bảng khai báo dùng công cụ AI trong repo
- [ ] Kịch bản S1 60–80 tin có nhãn; không chứa PII thật
- [ ] Lát cắt dọc chạy đầu–cuối 3 lần liên tiếp không lỗi
- [ ] Chế độ OFFLINE chạy được khi rút mạng; nhãn cached/live hiển thị
- [ ] Bot kênh sống thử qua điểm phát 4G; có form web dự phòng
- [ ] Video dự phòng 3 phút trên máy và USB
- [ ] Báo cáo ngắn, slide, pitch tập ≥ 3 lần có bấm giờ (≤ 5 phút)
- [ ] Mọi con số trên slide có nguồn; số [S] đã kiểm hoặc bỏ; mục tiêu ghi [Mục tiêu]

**Danh sách kiểm tra trước 08/01/2027**

- [ ] 300–1.000 tin có nhãn, hai người gán nhãn, kappa báo cáo; datasheet
- [ ] Tập kiểm thử đóng băng; giao thức thí nghiệm lưu trong repo trước khi chạy
- [ ] Baseline người đã đo (n, trung vị, p90); năm baseline máy; cắt bỏ; pass^5; khoảng tin cậy bootstrap
- [ ] Chi phí đo từ `usage` thật; giá cập nhật theo 1/1/2027; mã mô hình ghim phiên bản
- [ ] Bảng giấy phép phụ thuộc (mục 7.5) không còn AGPL/GPL/NC trong `backend/` và `web/`
- [ ] Bản nháp hồ sơ tự phân loại AI và DPIA; chính sách lưu giữ
- [ ] Ít nhất 2 phỏng vấn người thực hành, có đồng ý trích dẫn
- [ ] Kịch bản 7–10 phút + luồng demo 9 bước tập ≥ 5 lần; hỏi–đáp giả 15 câu
- [ ] Các mục [S] quan trọng trong 14.2 đã đối chiếu nguồn gốc, đặc biệt phụ lục QĐ 33/2026

## Kết luận

**Nâng cấp Aegis không phải là thêm tác tử, mà là đổi câu hỏi.** Câu hỏi của Aegis là "AI có thể tự chỉ huy khủng hoảng không". Ở Việt Nam năm 2026, câu hỏi đúng là "ai gom, gộp, xác minh và bàn giao hàng trăm lời kêu cứu rời rạc cho ban chỉ huy xã trong vài giờ đầu". Các đợt lũ 2024–2025 cho thấy khoảng trống nằm đúng ở lớp đó: bản đồ có trong vài giờ, tổng đài có sẵn, nhưng không có lớp giữa có kiểm chứng và có trạng thái.

**Một thiết kế trả lời được cả ba nhóm câu hỏi của giám khảo.** Thiết kế đó gồm: bàn giao có kiểu, trạm kiểm chứng bằng chứng độc lập, solver quyết phân công, người duyệt và nhật ký chỉ ghi thêm. Nó trả lời đồng thời:

- câu hỏi kỹ thuật: vì sao hệ đa tác tử hay hỏng;
- câu hỏi pháp lý: Luật AI không cho AI thay thẩm quyền quyết định;
- câu hỏi nguyên gốc: khác Aegis ở đâu.

**Chi phí AI không phải rào cản.** Khoảng 160 đồng mỗi yêu cầu, rẻ hơn một tin SMS. Rào cản thật là niềm tin của cơ quan chính thức và việc phân loại rủi ro cao theo QĐ 33/2026, mà phụ lục ngành của quyết định này vẫn cần đọc tận gốc.

**Đóng góp bền nhất mà đội làm được trong bốn tuần là đo đạc.** Đó là bộ dữ liệu cầu cứu tiếng Việt có nhãn, trình phát lại bám sự kiện thật, và so sánh với một nhóm người làm thủ công. Thứ này chưa ai công bố, và nó biến các tuyên bố thành bằng chứng.

## 14. Tài liệu tham khảo và các dữ kiện cần xác minh

### 14.1 Tài liệu tham khảo

Danh sách đánh số mọi nguồn được trích trong báo cáo, xếp theo mục nơi nguồn xuất hiện lần đầu. Với kho mã và mô hình, thông tin giấy phép, sao và phiên bản được kiểm qua API GitHub/Hugging Face ngày 9/12/2026. Các nguồn mang nhãn [S] hoặc [NCC] trong văn bản được liệt kê lại theo chủ đề ở mục 14.2.

**Nguồn trích lần đầu ở mục 0**

1. Tiền Phong, 1/4/2026 — <https://tienphong.vn/xay-dung-phao-dai-vung-chac-trong-phong-chong-thien-tai-post1832293.tpo>
2. 24h/Pháp Luật TP.HCM, 20/11/2025 — <https://www.24h.com.vn/tin-tuc-trong-ngay/hang-loat-loi-cau-cuu-tren-mang-co-nguoi-noi-da-o-tren-mai-nha-16-tieng-c46a1715556.html>
3. Kenh14, 11/10/2025 — <https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn>
4. Blomberg và cs., JAMA Netw Open 2021 — <https://pmc.ncbi.nlm.nih.gov/articles/PMC7788469>
5. DORA, NeurIPS 2026 — <https://arxiv.org/html/2605.11633v2>
6. Claude pricing — <https://platform.claude.com/docs/en/about-claude/pricing>
7. AMIS MISA — <https://amis.misa.vn/?p=72850>
8. Báo Lâm Đồng, 12/2/2026 — <https://baolamdong.vn/nhung-noi-dung-dang-chu-y-cua-luat-tri-tue-nhan-tao-424169.html>

**Nguồn trích lần đầu ở mục 1**

9. VOV (vov.vn) — <https://vov.vn/kinh-te/nam-2024-thien-tai-khoc-liet-cuc-doan-gay-thiet-hai-vo-cung-nang-ne-post1187035.vov>
10. VietNamNet — <https://vietnamnet.vn/en/typhoon-yagi-killed-318-people-damage-reaches-3-3-billion-2327374.html>
11. Wikipedia, nguồn cấp ba trích Tuổi Trẻ, Nhân Dân, Thanh Niên — <https://en.wikipedia.org/wiki/2025_Central_Vietnam_floods>
12. Tiền Phong, 12/8/2025 — <https://tienphong.vn/thien-tai-bao-lu-chinh-quyen-2-cap-can-go-nut-that-ung-pho-tu-co-so-post1768500.tpo>
13. Thời báo Tài chính — <https://thoibaotaichinhvietnam.vn/giai-doan-2006-2025-trung-binh-moi-nam-thien-tai-gay-thiet-hai-kinh-te-tuong-duong-1-15-gdp-187555.html>
14. Sức khỏe & Đời sống, 30/11/2026 — <https://suckhoedoisong.vn/mua-lon-o-trung-bo-ket-thuc-thiet-hai-do-thien-tai-tu-dau-nam-giam-manh-169261130180436942.htm>
15. VietnamPlus — <https://www.vietnamplus.vn/nhin-lai-nam-2020-mot-nam-thien-tai-khoc-liet-va-di-thuong-post683097.vnp>
16. Báo Lào Cai — <https://baolaocai.vn/thiet-hai-175-nguoi-va-gan-19500-ty-dong-do-thien-tai-trong-nam-2022-post367504.html>
17. Tiền Phong, 25/9/2026 — <https://tienphong.vn/mua-lon-keo-dai-cap-cuu-115-tphcm-chay-may-post1879445.tpo>
18. Tiền Phong — <https://tienphong.vn/80-cuoc-goi-den-tong-dai-115-khong-dung-muc-dich-post1843518.tpo>
19. Tuổi Trẻ, 13/11/2025 — <https://tuoitre.vn/bao-dong-trieu-cuong-o-tp-hcm-ngay-cang-cao-dinh-trieu-co-noi-1-88m-20251113160913034.htm>
20. VietnamPlus — <https://www.vietnamplus.vn/thanh-pho-ho-chi-minh-truoc-nguy-co-ngap-keo-dai-cuoi-nam-do-trieu-cuong-post1144251.vnp>
21. VietnamPlus, 18/6/2026 — <https://www.vietnamplus.vn/tp-ho-chi-minh-du-kien-chi-gan-664-ty-dong-cho-phong-chong-thien-tai-post1117180.vnp>
22. RFA, 10/9/2024 — <https://rfa.org/vietnamese/in_depth/yagi-typhoon-people-cry-for-help-on-social-media-09102024085422.html>
23. Báo Đầu tư — <https://baodautu.vn/chinh-phu-bao-cao-quoc-hoi-tinh-hinh-thiet-hai-va-khac-phuc-hau-qua-bao-yagi-d228038.html>
24. Viettimes — <https://viettimes.vn/pho-thu-tuong-khong-de-nguoi-dan-phai-keu-cuu-tren-mai-nha-trong-dem-post191755.html>
25. VnExpress International — <https://e.vnexpress.net/news/news/fake-news-online-scams-spread-during-typhoon-yagi-4792554.html>
26. Tiền Phong — <https://tienphong.vn/phan-no-dung-tin-gia-ve-bao-lu-mien-trung-cau-view-bat-chap-post1798486.tpo>
27. Báo Đồng Tháp — <https://baodongthap.vn/phap-luat-an-ninh-trat-tu/202511/bo-cong-an-canh-bao-tin-gia-ai-xuyen-tac-ve-mua-lu-mien-trung-1052552/>
28. VnExpress — <https://vnexpress.net/52-tai-khoan-dang-tin-sai-ve-mua-lu-mien-trung-bi-xu-ly-4984273.html>
29. VOV (vov.vn) — <https://vov.vn/xa-hoi/mua-lu-mien-trung-tin-gia-bung-phat-nhieu-loan-cong-tac-cuu-tro-post1248772.vov>
30. Nippon.com — <https://www.nippon.com/en/japan-data/h02108/>
31. Sách trắng MIC 2024 — <https://www.soumu.go.jp/johotsusintokei/whitepaper/eng/WP2024/pdf/01-chap2_sec1.pdf>
32. Zou và cs., arXiv:2111.07187 — <https://arxiv.org/abs/2111.07187>
33. khảo sát người dùng Houston, Int. J. Digital Earth 2020 — <https://doaj.org/article/729e5d0ce6da462d925e2878396238eb>
34. Cục Thống kê/UNFPA — <https://nso.gov.vn/wp-content/uploads/2025/12/VIE-Du-bao-DS_fs_final-1.pdf>
35. VnExpress, 21/11/2025 — <https://vnexpress.net/ban-do-ho-tro-nguoi-dan-vung-lu-gui-toa-do-de-xin-nhan-cuu-tro-4970799.html>
36. VnEconomy — <https://vneconomy.vn/sau-sap-xep-ca-nuoc-co-3-321-don-vi-hanh-chinh-cap-xa-giam-gan-67-don-vi.htm>
37. Tuổi Trẻ, 23/9/2026 — <https://tuoitre.vn/chuyen-chua-biet-ve-doi-cuu-ho-khan-cap-tu-lap-nghe-co-nguoi-gap-nan-la-phi-di-cuu-100260923162302431.htm>
38. NFPA Journal, 2023 — <https://nxtbook.com/nxtbooks/nfpa/journal_2023fall/index.php?startid=33>

**Nguồn trích lần đầu ở mục 2**

39. Luật sư Việt Nam, 11/7/2025 — <https://lsvn.vn/chu-tich-ubnd-xa-se-dong-thoi-la-truong-ban-ban-chi-huy-phong-thu-dan-su-tu-23-8-a160291.html>
40. Báo Lào Cai, 16/9/2025 — <https://baolaocai.vn/van-hanh-tong-dai-112-tiep-nhan-thong-tin-khan-cap-tren-toan-quoc-post882172.html>
41. Tuổi Trẻ, 17/4/2026 — <https://tuoitre.vn/113-se-thanh-tong-dai-chung-cho-cap-cuu-cuu-hoa-cuu-nan-toan-quoc-202604171813556.htm>
42. Đại biểu Nhân dân, 3/11/2026 — <https://daibieunhandan.vn/tp-ho-chi-minh-tich-hop-tong-dai-khan-cap-113-114-115-thanh-tong-dai-113-10441635.html>
43. Đại biểu Nhân dân — <https://daibieunhandan.vn/ra-mat-trung-tam-thong-tin-chi-huy-ket-noi-he-thong-truyen-tin-bao-su-co-phong-chay-chua-chay-ung-dung-bao-chay-114-10403854.html>
44. dmc.gov.vn, 15/1/2026 — <https://dmc.gov.vn/bai-viet/gioi-thieu-he-thong-giam-sat-thien-tai-viet-nam-vndms-voi-doan-cong-tac-cua-asean-timor-lester-va-trung-tam-aha-cd14508-32.html?lang=vi-VN>
45. Tiền Phong, 15/8/2026 — <https://tienphong.vn/ra-mat-ung-dung-huong-dan-phong-chong-thien-tai-post1868101.html>
46. Người Đô Thị, 21/11/2025 — <https://nguoidothi.net.vn/zalo-ra-mat-ban-do-cuu-ho-khan-cap-cho-nguoi-dan-vung-lu-50725.html>
47. Znews/VOV, 18/6/2026 — <https://znews.vn/tphcm-du-kien-su-dung-phan-mem-giam-sat-thien-tai-tu-thang-92026-post1660740.html>
48. VnEconomy, 7/5/2026 — <https://vneconomy.vn/smart-city-asia-2026-pha-bo-oc-dao-du-lieu-kien-tao-do-thi-thong-minh-ben-vung.htm>
49. Nông nghiệp và Môi trường — <https://nongnghiepmoitruong.vn/sai-lech-tu-ban-do-cuu-ho-tu-phat-co-the-gay-nguy-hiem-d787554.html>
50. Kenh14/VTC, 8/10/2025 — <https://kenh14.vn/hai-ban-tre-lap-website-tong-hop-hang-nghin-loi-keu-cuu-giua-mua-lu-215251008202358433.chn>

**Nguồn trích lần đầu ở mục 3**

51. Police1, 18/11/2025 — <https://www.police1.com/police-products/police-technology/software/rms/axon-to-acquire-carbyne-uniting-cloud-infrastructure-and-ai-to-redefine-the-911-experience>
52. Prepared, case study 27/1/2025 — <https://prepared911.com/case-studies/baltimore-911-call-processing-assistive-ai>
53. Motorola VESTA 911 Assist — <https://www.motorolasolutions.com/content/dam/msi/docs/products/command-center-software/case-studies/vesta-911-assist-brochure.pdf>
54. Hexagon Smart Advisor — <https://hexagon.com/products/hxgn-oncall-dispatch-smart-advisor>
55. NTIA, 17/11/2025 — <https://www.ntia.gov/other-publication/2025/ai-driven-transformation-9-1-1-operations>
56. CISA, 3/2025 — <https://cisa.gov/sites/default/files/2025-03/25_0328_s-n_ai-implemen-ecc_infographic_508C.pdf>
57. Northeastern Global News, 10/8/2026 — <https://news.northeastern.edu/2026/08/10/ai-answering-911-calls/>
58. Rest of World, 2021 — <https://restofworld.org/2021/hi-im-disaster-bot/>
59. NICT — <https://www.nict.go.jp/resil/topics/2023/SCODA002.pdf>
60. Chính phủ Nhật, KIZUNA, 3/2025 — <https://www.japan.go.jp/kizuna/2025/03/next-gen_disaster_tech.html>
61. Tiền Phong — <https://tienphong.vn/ung-dung-ai-khai-thac-du-lieu-mang-xa-hoi-de-canh-bao-thien-tai-post1900084.tpo>
62. Asia Economy, 23/7/2025 — <https://www.asiae.co.kr/en/article/2025072309570305126>
63. SingHealth/Straits Times, 11/2024 — <https://www.singhealth.com.sg/news/patient-care/ai-masters-singlish-in-key-breakthrough-to-serve-healthcare-and-patients-needs>
64. C-DOT — <https://cdot.in/cdotweb/assets/docs/products/dms/cap.pdf>
65. China Daily, 16/10/2025 — <https://www.chinadaily.com.cn/a/202510/16/WS68f0ccf2a310f735438b5681.html>
66. Columbia Journalism Review — <https://www.cjr.org/behind_the_news/the_challenge_of_verifying_cro.php>
67. Annex III — <https://artificialintelligenceact.eu/annex/3/>
68. Orrick, 7/2026 — <https://www.orrick.com/en/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes>
69. Art. 14 — <https://artificialintelligenceact.eu/article/14/>
70. Careless Whisper — <https://arxiv.org/abs/2402.08021>
71. ITU (itu.int) — <https://www.itu.int/en/ITU-D/Emergency-Telecommunications/Pages/Common-Alerting-Protocol-and-Call-to-Action.aspx>
72. The Register — <https://www.theregister.com/2023/09/01/what3words_geolocation_criticism/>
73. HDX (centre.humdata.org) — <https://centre.humdata.org/retiring-hxl-services/>
74. McKee và cs., 2020 — <https://informahealthcare.com/doi/abs/10.1080/10903127.2019.1641579>
75. Colorado Politics, 23/9/2026 — <https://www.coloradopolitics.com/2026/09/23/ai-chatbot-begins-answering-colorado-springs-non-emergency-calls/>
76. Central Current — <https://centralcurrent.org/onondaga-county-begins-using-ai-to-translate-transcribe-and-summarize-911-calls/>
77. Devpost search — <https://devpost.com/software/search?query=disaster+multi-agent>
78. Devpost — <https://devpost.com/software/aegis-autonomous-multi-agent-crisis-command>
79. Gemini 3 Hackathon — <https://gemini3.devpost.com/>
80. GitHub iamdanishm/aegis — <https://github.com/iamdanishm/aegis>
81. seed_data.json — <https://github.com/iamdanishm/aegis/blob/master/src/seed/seed_data.json>
82. gemini-client.ts — <https://github.com/iamdanishm/aegis/blob/master/src/lib/gemini-client.ts>
83. Devpost — <https://devpost.com/software/dispatch-ai>
84. Devpost — <https://devpost.com/software/firstwaveai>
85. Devpost — <https://devpost.com/software/crisis-net>
86. Devpost — <https://devpost.com/software/hound-hbuxap>
87. The Star — <https://www.thestar.com.my/news/education/2025/11/02/apu-wins-with-life-saving-ai>
88. Lifeline Relay — <https://devpost.com/software/lifeline-relay-multi-agent-disaster-intelligence>
89. Lifeline AI — <https://devpost.com/software/lifeline-ai-xwh4oi>
90. CrisisRoom — <https://devpost.com/software/crisisroom>
91. Tiền Phong — <https://tienphong.vn/sinh-vien-phat-trien-ai-ho-tro-cuu-ho-linh-cuu-hoa-post1894407.tpo>
92. Thanh Niên — <https://thanhnien.vn/ban-do-cuu-ho-vung-lu-duoc-ton-vinh-sang-kien-truyen-thong-ai-vi-cong-dong-185251017173947128.htm>
93. VietTimes — <https://viettimes.vn/thuc-xuyen-dem-lam-web-cuu-ho-mien-trung-post139816.html>
94. Cuuhomientrung — <https://github.com/Cuuhomientrung/cuuhomientrung>
95. Hugging Face datasets dat201204/vietnamese-caucu-comments — <https://huggingface.co/datasets/dat201204/vietnamese-caucu-comments>
96. Hugging Face dat201204/phobert-vi-caucu-classifier — <https://huggingface.co/dat201204/phobert-vi-caucu-classifier>
97. ReliefNet — <https://github.com/0xhaz/ReliefNet>
98. SwiftAid — <https://github.com/mvnsneha/SwiftAid>
99. GitHub ushahidi/platform — <https://github.com/ushahidi/platform>
100. GitHub urbanriskmap/cognicity-server — <https://github.com/urbanriskmap/cognicity-server>
101. VnExpress International — <https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html>
102. Gemini 3 Hackathon updates — <https://gemini3.devpost.com/updates>
103. Gemini 3 rules — <https://gemini3.devpost.com/rules>
104. Devpost AEGIS HackUSF — <https://devpost.com/software/aegis-autonomous-emergency-guidance-intervention-system>

**Nguồn trích lần đầu ở mục 4**

105. Cemri và cs., NeurIPS 2025 — <https://arxiv.org/html/2503.13657v3>
106. medRxiv 2025 — <https://www.medrxiv.org/content/10.1101/2025.08.23.25334280.full.pdf>
107. zalo.solutions — <https://zalo.solutions/oa/pricing>

**Nguồn trích lần đầu ở mục 5**

108. Kim và cs., arXiv:2512.08296 v3 — <https://arxiv.org/abs/2512.08296>
109. Anthropic Engineering, 13/6/2025 — <https://www.anthropic.com/engineering/multi-agent-research-system>
110. arXiv:2605.27957 — <https://arxiv.org/abs/2605.27957>
111. Zhang và cs., arXiv:2502.08788 — <https://arxiv.org/abs/2502.08788>
112. MCP changelog — <https://modelcontextprotocol.io/specification/2026-07-28/changelog>
113. GitHub a2aproject/A2A — <https://github.com/a2aproject/A2A>
114. khảo sát giao thức, arXiv:2505.02279 — <https://arxiv.org/abs/2505.02279>
115. LangGraph interrupts — <https://docs.langchain.com/oss/python/langgraph/interrupts>
116. GitHub langchain-ai/langgraph-supervisor-py — <https://github.com/langchain-ai/langgraph-supervisor-py>
117. Pydantic AI docs — <https://pydantic.dev/docs/ai/overview/>
118. Chavan, arXiv:2609.23742 — <https://arxiv.org/abs/2609.23742>
119. arXiv:2503.18666 — <https://arxiv.org/abs/2503.18666>
120. Ramani và cs., arXiv:2510.03469 — <https://arxiv.org/abs/2510.03469>
121. vietnamese-provinces-database — <https://github.com/ThangLeQuoc/vietnamese-provinces-database/releases>
122. QUASA, 12/11/2026 — <https://quasa.io/vi/media/chon-goi-zalo-oa-the-nao-khi-api-chi-mo-tu-tang-truong>
123. zalo.solutions/zns — <https://zalo.solutions/zns/pricing>
124. tài liệu, bản sao Context7 — <https://context7.com/websites/bot_zaloplatforms/llms.txt?tokens=10000>
125. VietnamPlus — <https://www.vietnamplus.vn/nha-mang-se-chinh-thuc-tat-song-2g-tren-toan-quoc-tu-0-gio-ngay-169-post1136201.vnp>
126. Stringee — <https://stringee.com/en/pricing-call>
127. Meta — <https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection>
128. Protomaps — <https://docs.protomaps.com/guide/getting-started>
129. PromptQuorum — <https://www.promptquorum.com/prompt-bites/best-local-llm-16gb-ram-laptop>
130. Hugging Face google/gemma-4-E4B-it — <https://huggingface.co/google/gemma-4-E4B-it>
131. Ollama — <https://ollama.com/library/gemma4>
132. văn bản (vbpl.vn) — <https://vbpl.vn/TW/Lists/vbpq/Attachments/180306/53.2022.ND.CP.doc>
133. Luật sư Việt Nam, 28/12/2025 — <https://lsvn.vn/cac-truong-hop-xu-ly-du-lieu-ca-nhan-khong-can-su-dong-y-cua-chu-the-tu-01-01-2026-a167690.html>

**Nguồn trích lần đầu ở mục 6**

134. Franc và cs., JMIR 2024 — <https://pmc.ncbi.nlm.nih.gov/articles/PMC11474136>
135. VRPCoder, Findings EMNLP 2026 — <https://arxiv.org/abs/2606.04816>
136. arXiv:2512.23738 — <https://arxiv.org/abs/2512.23738>
137. tổng quan phạm vi MCDM, IJSPM 2025 — <https://journals.vilniustech.lt/index.php/IJSPM/article/view/25478>
138. El Fekih Zguir và cs., ISCRAM 2025 — <https://arxiv.org/abs/2504.16144>
139. CrisisFake, arXiv:2609.35821 — <https://arxiv.org/abs/2609.35821>
140. RA-Bench, arXiv:2608.14391 — <https://arxiv.org/abs/2608.14391>
141. Cafferata và cs., arXiv:2602.08872 — <https://arxiv.org/abs/2602.08872>
142. Yadkori và cs., arXiv:2405.01563 — <https://arxiv.org/abs/2405.01563>
143. Mohri & Hashimoto, ICML 2024 — <https://proceedings.mlr.press/v235/mohri24a.html>
144. medRxiv 2026 — <https://www.medrxiv.org/content/10.64898/2026.06.01.26354596>
145. Assran và cs., arXiv:2506.09985 — <https://arxiv.org/html/2506.09985v1>
146. Open-Meteo — <https://open-meteo.com/en/pricing>
147. Google — <https://developers.google.com/flood-forecasting>
148. Google Research, 12/3/2026 — <https://research.google/blog/protecting-cities-with-ai-driven-flash-flood-forecasting/>
149. GloFAS GFM — <https://global-flood.emergency.copernicus.eu/technical-information/glofas-gfm>
150. ví dụ bản tin — <https://kttv.gov.vn//upload/thuyvan2/2025/11/23/dbqg_lqsl_20251123_1720.pdf>
151. METR — <https://metr.org/blog/2026-11-20-q4-2026-capability-update/>
152. Information Age, 7/9/2026 — <https://ia.acs.org.au/article/2026/openai-says-the-agi-era-is-here-experts-disagree.html>
153. Hendrycks và cs. — <https://arxiv.org/abs/2510.18212>
154. OmniInteract — <https://arxiv.org/abs/2605.26485>

**Nguồn trích lần đầu ở mục 7**

155. OpenSOS — <https://github.com/yijie-04/OpenSOS-Emergency-Response-AI-Agent>
156. langgraph — <https://github.com/langchain-ai/langgraph>
157. pydantic-ai — <https://github.com/pydantic/pydantic-ai>
158. durable execution — <https://pydantic.dev/docs/ai/integrations/durable_execution/overview/>
159. instructor — <https://github.com/567-labs/instructor>
160. fastmcp — <https://github.com/PrefectHQ/fastmcp>
161. AG-UI docs — <https://docs.ag-ui.com/introduction>
162. fastapi — <https://github.com/fastapi/fastapi>
163. GitHub fastapi/full-stack-fastapi-template — <https://github.com/fastapi/full-stack-fastapi-template>
164. Redis LICENSE — <https://github.com/redis/redis/blob/unstable/LICENSE.txt>
165. pgvector — <https://github.com/pgvector/pgvector/blob/master/LICENSE>
166. valkey — <https://github.com/valkey-io/valkey>
167. nats-server — <https://github.com/nats-io/nats-server>
168. Gemini pricing — <https://aistudio.google.com/docs/pricing>
169. Qwen3.5-9B — <https://huggingface.co/Qwen/Qwen3.5-9B>
170. vLLM — <https://github.com/vllm-project/vllm>
171. Langfuse LICENSE — <https://github.com/langfuse/langfuse/blob/main/LICENSE>
172. GitHub Arize-ai/phoenix (LICENSE) — <https://github.com/Arize-ai/phoenix/blob/main/LICENSE>
173. promptfoo — <https://github.com/promptfoo/promptfoo>
174. deepeval — <https://github.com/confident-ai/deepeval>
175. τ-bench — <https://arxiv.org/abs/2406.12045>
176. Qwen3Guard-Gen-4B — <https://huggingface.co/Qwen/Qwen3Guard-Gen-4B>
177. Hugging Face vinai/PhoWhisper-large — <https://huggingface.co/vinai/PhoWhisper-large>
178. arXiv:2406.02555 — <https://arxiv.org/pdf/2406.02555>
179. GitHub ggroup-ai-lab/gipformer — <https://github.com/ggroup-ai-lab/gipformer>
180. Hugging Face Qwen/Qwen3-ASR-1.7B — <https://huggingface.co/Qwen/Qwen3-ASR-1.7B>
181. Hugging Face datasets VietAudio-team/Vietnamese-asr-leaderboard — <https://huggingface.co/datasets/VietAudio-team/Vietnamese-asr-leaderboard>
182. PhoBERT README — <https://github.com/VinAIResearch/PhoBERT>
183. Hugging Face peterhung/vietnamese-accent-marker-xlm-roberta — <https://huggingface.co/peterhung/vietnamese-accent-marker-xlm-roberta>
184. GitHub dmoreq/vndiacritics — <https://github.com/dmoreq/vndiacritics>
185. GitHub undertheseanlp/underthesea — <https://github.com/undertheseanlp/underthesea>
186. bge-m3 — <https://huggingface.co/BAAI/bge-m3>
187. Vietnamese_Embedding — <https://huggingface.co/AITeamVN/Vietnamese_Embedding>
188. Reranker — <https://huggingface.co/AITeamVN/Vietnamese_Reranker>
189. datasketch — <https://github.com/ekzhu/datasketch>
190. imagededup — <https://github.com/idealo/imagededup>
191. GitHub BinaLab/FloodNet-Supervised_v1.0 (FloodNet-Supervised_v1.0) — <https://github.com/BinaLab/FloodNet-Supervised_v1.0>
192. ultralytics — <https://github.com/ultralytics/ultralytics>
193. GitHub docling-project/docling — <https://github.com/docling-project/docling>
194. GitHub microsoft/markitdown — <https://github.com/microsoft/markitdown>
195. Vistral — <https://huggingface.co/Viet-Mistral/Vistral-7B-Chat>
196. Sailor2 — <https://huggingface.co/sail/Sailor2-8B-Chat>
197. PhoGPT — <https://huggingface.co/vinai/PhoGPT-4B-Chat>
198. VMLU — <https://github.com/ZaloAI-Jaist/VMLU>
199. GitHub tranngocminhhieu/vietnamadminunits (vietnamadminunits) — <https://github.com/tranngocminhhieu/vietnamadminunits>
200. GitHub thanglequoc/vietnamese-provinces-database (vietnamese-provinces-database) — <https://github.com/thanglequoc/vietnamese-provinces-database>
201. dvhcvn — <https://github.com/daohoangson/dvhcvn>
202. OSMF — <https://operations.osmfoundation.org/policies/nominatim/>
203. OSRM http.md — <https://github.com/Project-OSRM/osrm-backend/blob/master/docs/http.md>
204. GitHub valhalla/valhalla (worker.cc) — <https://github.com/valhalla/valhalla/blob/master/src/loki/worker.cc>
205. GitHub graphhopper/graphhopper — <https://github.com/graphhopper/graphhopper/blob/master/docs/core/custom-models.md>
206. VROOM API.md — <https://github.com/VROOM-Project/vroom/blob/master/docs/API.md>
207. pyvroom — <https://github.com/VROOM-Project/pyvroom>
208. or-tools — <https://github.com/google/or-tools>
209. GitHub uber/h3 — <https://github.com/uber/h3>
210. maplibre-gl-js — <https://github.com/maplibre/maplibre-gl-js>
211. deck.gl — <https://github.com/visgl/deck.gl>
212. PMTiles LICENSE — <https://github.com/protomaps/PMTiles/blob/main/LICENSE>
213. martin — <https://github.com/maplibre/martin>
214. serwist — <https://github.com/serwist/serwist>
215. GitHub Kiranism/next-shadcn-dashboard-starter — <https://github.com/Kiranism/next-shadcn-dashboard-starter>
216. shadcn/ui — <https://github.com/shadcn-ui/ui>
217. OSM Wiki — <https://wiki.openstreetmap.org/wiki/Global_OSM_Road_Network_Coverage>
218. AIDR — <https://github.com/qcri-social/AIDR>
219. chunkformer — <https://huggingface.co/khanhld/chunkformer-large-vie>
220. Vintern — <https://huggingface.co/5CD-AI/Vintern-1B-v3_5>
221. CrisisMMD — <https://huggingface.co/datasets/QCRI/CrisisMMD>
222. ViLexNorm — <https://aclanthology.org/2024.eacl-long.85>
223. VnCoreNLP — <https://github.com/vncorenlp/VnCoreNLP>
224. GitHub GIScience/openrouteservice — <https://github.com/GIScience/openrouteservice>
225. Restate LICENSE — <https://github.com/restatedev/restate/blob/main/LICENSE>
226. autogen — <https://github.com/microsoft/autogen>
227. Llama-Guard-4 — <https://huggingface.co/meta-llama/Llama-Guard-4-12B>
228. agents.md — <https://github.com/agentsmd/agents.md>
229. Linux Foundation — <https://linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation>
230. GitHub anthropics/claude-plugins-official — <https://github.com/anthropics/claude-plugins-official>
231. context7 — <https://github.com/upstash/context7>
232. hooks guide — <https://code.claude.com/docs/en/hooks-guide>
233. gitleaks — <https://github.com/gitleaks/gitleaks>
234. postgres-mcp — <https://github.com/crystaldba/postgres-mcp>
235. cyanheads — <https://github.com/cyanheads/openstreetmap-mcp-server>
236. ni-c — <https://github.com/ni-c/osm-mcp>
237. spec-kit — <https://github.com/github/spec-kit>
238. OpenSpec — <https://github.com/Fission-AI/OpenSpec>
239. anthropics/skills — <https://github.com/anthropics/skills>
240. GitHub anthropics/claude-code-security-review — <https://github.com/anthropics/claude-code-security-review>
241. GitHub hesreallyhim/awesome-claude-code (LICENSE) — <https://github.com/hesreallyhim/awesome-claude-code/blob/main/LICENSE>

**Nguồn trích lần đầu ở mục 8**

242. Mendeley — <https://data.mendeley.com/datasets/t6r2fj8mgr/2>
243. CrisisBench — <https://github.com/firojalam/crisis_datasets_benchmarks>
244. VTC News — <https://vtcnews.vn/truc-tiep-nguy-cap-mua-van-roi-nuoc-van-dang-nhieu-noi-khong-con-thay-mai-nha-ar988361.html>
245. Copernicus — <https://mapping.emergency.copernicus.eu/news/flood-in-central-viet-nam-emsr848/>
246. Tuổi Trẻ News — <https://news.tuoitre.vn/vietnams-thai-nguyen-floods-break-historic-records-stranded-residents-send-gps-coordinates-to-seek-rescue-103251008111424188.htm>
247. Copernicus — <https://mapping.emergency.copernicus.eu/news/flood-in-viet-nam-emsr844/>
248. Copernicus — <https://mapping.emergency.copernicus.eu/activations/EMSR754>
249. NSF PAR — <https://par.nsf.gov/servlets/purl/10207869>
250. Imran và cs., arXiv:2412.10413 — <https://arxiv.org/html/2412.10413v1>
251. Han và cs., arXiv:2602.12284 — <https://arxiv.org/abs/2602.12284>

**Nguồn trích lần đầu ở mục 9**

252. OpenAI pricing — <https://developers.openai.com/api/docs/pricing>
253. QUASA về FPT.AI — <https://quasa.io/vi/media/fptai-hay-google-speech-to-text-tieng-viet-can-do-bang-wer>
254. Goong — <https://goong.io/pricing-plans/>
255. GreenNode — <https://greennode.ai/blog/cloud-server-bang-gia-thue>
256. VietTimes — <https://viettimes.vn/nhung-loai-du-lieu-nao-phai-duoc-luu-tru-tai-viet-nam-post159713.html>
257. EY (ey.com) — <https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/luat-an-ninh-mang-2025-cua-viet-nam-cac-diem-chinh-va-yeu-cau-tuan-thu>
258. Allen & Gledhill — <https://www.allenandgledhill.com/sg/publication/articles/32083/s-new-cybersecurity-law-to-come-into-effect-1-july-2026>
259. Luật Minh Khuê — <https://luatminhkhue.vn/van-ban/luat-an-ninh-mang-nam-2025.aspx>
260. Báo Văn Hóa — <https://baovanhoa.vn/doi-song/dua-cong-nghe-drone-vao-cuu-ho-179986.html>
261. Đại biểu Nhân dân — <https://daibieunhandan.vn/phat-huy-vai-tro-chien-luoc-trong-phong-chong-thien-tai-10417199.html>
262. Tạp chí Công Thương — <https://tapchicongthuong.vn/bo-chinh-tri-ra-nghi-quyet-thuc-day-phat-trien-khoa-hoc--cong-nghe-va-chuyen-doi-so-131599.htm>
263. VnEconomy — <https://vneconomy.vn/luat-tri-tue-nhan-tao-se-co-hieu-luc-tu-ngay-132026.htm>
264. Thư viện Pháp luật — <https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Cong-nghiep-cong-nghe-so-2025-so-71-2025-QH15-621341.aspx>
265. Báo Đầu tư — <https://baodautu.vn/bi-quyet-xay-dung-trung-tam-do-thi-thong-minh-cua-viettel-solutions-d226187.html>
266. Đại biểu Nhân dân — <https://daibieunhandan.vn/viettel-dong-hanh-voi-nguoi-dan-vung-thien-tai-10396776.html>
267. MarketResearch.com — <https://marketresearch.com/TIP-Knowledge-Services-v4095/Asia-Pacific-Public-Safety-Software-38436397>
268. dmc.gov.vn — <https://dmc.gov.vn/news-detail/survey-and-evaluate-the-scaling-up-of-digital-transformation-application-models-in-community-based-early-warning-and-disaster-response--cd14596-32.html?lang=en-US>
269. Thư viện Pháp luật — <https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Tri-tue-nhan-tao-2025-so-134-2025-QH15-679013.aspx>
270. Thư viện Nhà đất — <https://thuviennhadat.vn/vbpl/nghi-dinh-142-2026-nd-cp-huong-dan-luat-tri-tue-nhan-tao-696080.html>
271. Vietcetera — <https://vietcetera.com/vn/luat-ai-co-hieu-luc-can-biet-gi-de-tranh-boc-hoi-2-ty>
272. PwC (pwc.com) — <https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html>
273. LuatVietnam — <https://luatvietnam.vn/legal-updates/the-latest-law-on-personal-data-protection-and-the-guiding-documents-892-106778-article.html>
274. VCCI — <https://www.vcci.com.vn/tin-tuc/luat-bao-ve-du-lieu-ca-nhan-luu-y-ve-hanh-lang-phap-ly-moi-cho-doanh-nghiep>
275. Bộ Tư pháp — <https://vbpl.moj.gov.vn/TW/Lists/vbpq/Attachments/167216/18.2023.QH15.doc>
276. văn bản hợp nhất — <https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/9/132-vbhn-vpqh.signed.pdf>

**Nguồn trích lần đầu ở mục 12**

277. Cục Thống kê — <https://www.nso.gov.vn/wp-content/uploads/2026/07/Thong-cao-bao-chi-ksms2025.pdf>

### 14.2 Dữ kiện cần xác minh trước khi đưa lên slide

Mọi chỗ gắn [S] trong văn bản là thông tin lấy từ trích đoạn tìm kiếm hoặc nguồn thứ cấp. Chỗ gắn [NCC] là số do nhà cung cấp tự công bố. Bảng dưới gom chúng theo chủ đề, kèm các điểm bất định khác phát hiện trong quá trình tổng hợp. Thứ tự ưu tiên kiểm tra là thứ tự trong bảng.

| # | Dữ kiện | Mục | Vì sao chưa chắc | Cách kiểm |
|---|---|---|---|---|
| 1 | **Phụ lục ngành của QĐ 33/2026/QĐ-TTg** (ứng phó khẩn cấp có trong danh mục rủi ro cao không), trường hợp loại trừ ở Điều 8 khoản 2 NĐ 142/2026, mốc tuân thủ 1/3/2027 | 0, 9.6 | Chỉ đọc qua một bản tóm tắt (Thư viện Nhà đất) | Đọc văn bản gốc trên Công báo hoặc Thư viện Pháp luật; hỏi Sở KH&CN |
| 2 | Ngày của đợt 115 TP.HCM "14–22/9" (15.684 cuộc; kỷ lục 2.003 cuộc ngày 19/9) | 1.2, 8.1, 10.2 | Hai ghi chú nghiên cứu ghi năm khác nhau (2025 và 2026). Báo cáo dùng 2026 theo bài Tiền Phong đăng 25/9/2026 | Mở bài gốc, xem ngày đăng và ngày sự kiện |
| 3 | Chế tài Luật AI "tới 2 tỷ đồng" | 9.6 | Chỉ có trong tiêu đề một bài Vietcetera | Đọc toàn văn Luật 134/2025/QH15 và nghị định xử phạt |
| 4 | Luật BVDLCN: thời hạn thông báo vi phạm (thường nhắc 72 giờ), ân hạn 5 năm cho khởi nghiệp (có loại trừ dữ liệu nhạy cảm không), mức phạt 5% doanh thu, câu chữ Điều 19 | 5.9, 9.6 | Qua trang luật sư, PwC, VCCI (thứ cấp) | Đọc toàn văn Luật 91/2025/QH15, NĐ 356/2025, NĐ 330/2026 |
| 5 | NĐ 53/2022 và NĐ 85/2016 sau khi Luật An ninh mạng 116/2025 có hiệu lực; yêu cầu "máy chủ chứa dữ liệu gốc đặt tại Việt Nam"; mức hồ sơ cấp độ 3 | 5.9, 9.3 | Trích đoạn tìm kiếm; trang pháp lý thứ cấp; hiểu biết nền | Văn bản gốc và nghị định hướng dẫn mới |
| 6 | Các điểm pháp lý khác gắn [S]: Luật PTDS Điều 3 khoản 7 (qua bản tóm tắt); Nghị quyết 57 "≥ 3% ngân sách"; sandbox của Luật Công nghiệp công nghệ số 71/2025; phạt tin giả 5–10 triệu đ | 9.4, 9.6 | Thứ cấp | Văn bản gốc |
| 7 | Số liệu thiệt hại thiên tai 2020–2024 gắn [S]; chuỗi lũ miền Trung 16/10–6/12/2025 (≥ 219 người chết/mất tích, 1.739,6 mm tại Bạch Mã) lấy từ Wikipedia, nguồn cấp ba | 1.1 | Nguồn thứ cấp/cấp ba | Báo cáo chính thức của Ban Chỉ đạo/Cục Quản lý đê điều và PCTT, hoặc các báo Wikipedia trích |
| 8 | Bằng chứng quá tải gắn [S]: tồn đọng lời cầu cứu sáng 20/11/2025 (VTC News); số trạm BTS mất sóng (Báo Đầu tư, Viettimes); các vụ tin giả và tin do AI tạo trong lũ 2025 (Tiền Phong, Bộ Công an, VnExpress, VOV); Thái Nguyên gửi GPS (Tuổi Trẻ News) | 1.3, 8.1 | Trích đoạn tìm kiếm | Mở bài gốc |
| 9 | Cảnh báo ngày 1/12/2025 của lãnh đạo Bộ KH&CN về bản đồ cứu hộ tự phát | 2.3, 9.5 | Chỉ thấy qua tóm tắt tìm kiếm | Mở bài Nông nghiệp và Môi trường |
| 10 | Số liệu quốc tế gắn [S]: Noto ~10% tin giả (Nippon.com, Sách trắng MIC); nghiên cứu người dùng Houston; NFPA 1 phút 18 giây; SOCDA; Seoul 119; SACHET; Ushahidi/CJR; START/SALT (McKee); giá Colorado Springs và Onondaga | 1.3, 1.4, 3 | Trích đoạn tìm kiếm | Mở nguồn gốc |
| 11 | Tuyên bố nhà cung cấp [NCC]: Motorola/Hexagon; Spectee (~1 phút, > 1.100 hợp đồng, dự báo đúng 80% vùng ngập ~30 giờ trước đỉnh ở Gia Lai); gipformer "WER tốt nhất"; bảng giá VM/GPU do GreenNode viết | 3.1, 3.2, 7.3, 9.2 | Không có đánh giá độc lập | Chỉ nêu kèm chữ "theo nhà cung cấp" |
| 12 | Kết quả nghiên cứu gắn [S]: thiên lệch tự động hóa −14 điểm và "cú hích" +7,6 điểm (hai bản tiền ấn phẩm medRxiv); tranh luận đa tác tử (Zhang và cs.); khảo sát giao thức tác tử; kiểm chứng mô hình TLA+ (Ramani và cs.); từ chối conformal (Yadkori và cs.); tổng quan MCDM; pass^k (τ-bench); Careless Whisper; tỷ lệ khẩn ~7% (NSF PAR) | 4–8 | Đọc qua tóm tắt; một số là tiền ấn phẩm chưa bình duyệt | Đọc abstract/bài gốc; ghi "tiền ấn phẩm" trên slide |
| 13 | Chuẩn và hệ sinh thái: CAP = ITU-T X.1303 (ITU); OCHA ngừng HXL 31/1/2026; hồ sơ định vị sai của what3words | 3.3, 7.4 | Trích đoạn | Trang ITU, HDX |
| 14 | Giá và phiên bản mô hình: Gemini tăng giá từ 1/1/2027; Gemini 4 Argon ngừng 15/12/2026; bộ tách từ Claude +30% token; SMS 650–900 đ (AMIS MISA); FPT.AI 700 đ/phút (QUASA); **tỷ giá 26.000 đ/USD là giả định**; **số token mỗi yêu cầu là ước tính**, chưa đo | 0, 7.6, 9.1, 9.2 | Giá thay đổi; giả định của đội | Kiểm trang giá ngày nộp; đo `usage` thật trên 100 yêu cầu |
| 15 | Thị trường và khách hàng: 3.321 xã (VnEconomy); phần mềm an toàn công cộng APAC 3,69→7,71 tỷ USD (The Insight Partners); Viettel > 40 IOC và 38/21 IOC (số cũ); CSR nhà mạng lũ 11/2025; quỹ Đồng Nai 62,1 tỷ; thí điểm Hà Tĩnh; > 10 đội SOS | 2.2, 9.4, 9.5 | Trích đoạn; báo cáo thị trường lệch nhau một bậc độ lớn | Nêu là "tham khảo"; ưu tiên số đếm |
| 16 | Viễn thông và dân số: 2G tắt từ 15/9/2026; 68,6% người ≥ 60 tuổi dùng internet (2025); 14,2 triệu người ≥ 60 tuổi; đỉnh triều 1,88 m và hai lần vượt báo động III năm 2026 | 1.2, 5.7, 12 | Trích đoạn | Thông cáo Cục Thống kê, bài gốc |
| 17 | Kỹ thuật chưa kiểm thử: `exclude_polygons` của Valhalla (xác nhận qua mã, chưa qua tài liệu); hỗ trợ âm thanh của gemma4 trên Ollama; chất lượng tiếng Việt của Gemma 4/Qwen3.5 (chưa có đánh giá công khai); độ phủ OSM Việt Nam (chỉ có ước tính toàn cầu ~83%); VMLU chỉ có ảnh chụp 2024; tốc độ 8–15 token/giây của mô hình 8B Q4 (blog PromptQuorum); lệnh plan/tasks của Spec Kit; lệnh cài plugin; các máy chủ MCP cho OSM | 5.8, 7 | Ghi chú nghiên cứu nêu rõ là chưa kiểm hoặc chỉ là tóm tắt | Tự đo trong tuần 1–2 |
| 18 | Năm của "Cứu hộ miền Trung" trong bài VietTimes | 3.4 | Bài không ghi rõ năm; kho mã Cuuhomientrung cho thấy là lũ 2020 | Kiểm ngày đăng bài |
| 19 | CogniCity "được cho là đã dùng ở Việt Nam" | 3.2 | Chỉ có trong một bài Rest of World 2021; không tìm thấy nguồn Việt Nam | Không nêu trên slide nếu chưa có nguồn thứ hai |
| 20 | Ví dụ bản tin dự báo thủy văn PDF của Trung tâm KTTV quốc gia; số liệu kịch bản Copernicus (EMSR754/844/848) | 6.5, 8.1 | Bản tin là ví dụ trích đoạn | Tải lại bản tin và lớp Copernicus khi dựng kịch bản |

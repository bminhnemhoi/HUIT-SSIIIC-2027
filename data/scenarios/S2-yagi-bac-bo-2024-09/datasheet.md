# Datasheet: kịch bản S2, lũ sau bão Yagi ở miền Bắc, 9–11/9/2024

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI (Claude Code) viết theo *mẫu hình* đã được báo chí và báo cáo nhân đạo
> ghi nhận. Không có tin nhắn, họ tên, số điện thoại hay hình ảnh của người thật, và không có sự vụ nào ứng với một nạn nhân
> có thật. Nhãn là **bản đề xuất của AI, chưa được hai người rà soát** (`label_review_status = CHUA_RA_SOAT`).
>
> **Tập giữ riêng.** Không dùng S2 để chỉnh quy tắc, ngưỡng hay prompt.

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `S2-yagi-bac-bo-2024-09` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `2024-09-09T06:00:00+07:00` (giờ Việt Nam) |
| Thời lượng | 64 giờ, đến `2024-09-11T22:00:00+07:00` |
| Số tin / số sự vụ | 109 / 74 |
| Địa bàn | 21 đơn vị cấp xã cũ ở Yên Bái, Lào Cai và Hà Nội |
| Vai trò tập | `giu_rieng` (không dùng để chỉnh quy tắc, ngưỡng hay prompt) |
| Sinh bởi | `data/tools/build_s2.py`, seed `20240910`, `vietnamadminunits` 1.0.4 |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Đo hệ thống trên một sự kiện, một vùng và một giọng nói khác S1 (S1 đã dùng để chỉnh quy tắc).
- Thử các ca khó: sự vụ leo thang, mất liên lạc, không có vị trí, tin chép lại, tên xã trùng giữa hai tỉnh.

## 2. Sự kiện thật được bám và nguồn

Nhãn nguồn theo ghi chú nghiên cứu ngày 17/12/2026: **[V]** đã mở nguồn và đọc con số; **[SR]** mới thấy qua đoạn trích của công
cụ tìm kiếm, phải kiểm lại trước khi trích trên slide.

| Dữ kiện dùng | Nguồn | Nhãn | URL |
|---|---|---|---|
| 7/9/2024: bão Yagi đổ bộ Quảng Ninh – Hải Phòng; 8/9 suy yếu thành áp thấp, miền Bắc tiếp tục mưa | UN RCO/OCHA, Situation Update No.1 (tính đến 9/9/2024) | [V] | https://vietnam.un.org/en/download/168552/278354 |
| 9/9, 06:00: thủy điện Thác Bà mở cửa xả mặt thứ ba | Báo Lào Cai (Yên Bái cũ) | [SR] | https://baolaocai.vn/22/328466/Thuy-dien-Thac-Ba-xa-mat-thu-3-tong-luu-luong-nuoc-xa-xuong-ha-du-2260-ms.aspx |
| Sáng 10/9: lũ quét ở xã Phúc Khánh, huyện Bảo Yên; đường bị chia cắt, mất liên lạc | Báo Lào Cai, 10/9/2024 | [V] | https://baolaocai.vn/lu-quet-kinh-hoang-tai-xa-phuc-khanh-bao-yen-post389941.html |
| 67 người thiệt mạng ở Làng Nủ (con số chốt). Chỉ ghi ở datasheet, không có trong tin nào | Báo Lào Cai, 10/9/2026 | [V] | https://baolaocai.vn/lang-nu-tuong-niem-67-nan-nhan-sau-2-nam-tran-lu-quet-kinh-hoang-post909082.html |
| 10/9, 17:00: đỉnh lũ sông Thao tại trạm Yên Bái 35,73 m, trên báo động 3 là 3,73 m, vượt mốc 34,42 m năm 1968 | NCHMF, bản tin TVHV-35/DBQG ngày 11/9/2024 | [V] | https://kttv.gov.vn//upload/thuyvan2/2024/9/11/dbqg_tvhv_20240911_1500.pdf |
| 11/9: sông Hồng tại Long Biên 11,10 m lúc 11:00, 11,22 m lúc 15:00 và 17:00 (ngừng lên); Yên Bái 33,43 m lúc 13:00 | Tuổi Trẻ, 11/9/2024 | [V] | https://tuoitre.vn/nuoc-song-hong-tai-ha-noi-dat-11-22m-lu-co-xu-huong-chung-lai-20240911173559339.htm |
| 11/9: Hà Nội sơ tán hàng nghìn dân ven sông Hồng, có phường Hồng Hà (Hoàn Kiếm); hơn 3.300 hộ (15.700 người) ở Sóc Sơn bị nước sông Cầu, sông Cà Lồ cô lập | UN RCO/OCHA, Situation Update No.2 (tính đến 12/9/2024) | [V] | https://vietnam.un.org/sites/default/files/2024-09/Situation%20Report%20Number%202%20-%20Typhoon%20Yagi%20%28Dated%2012%20September%202024%29.pdf |
| Nhu cầu ưu tiên: lương thực, nước uống, chăn, đồ vệ sinh; nhiều nơi ở Lào Cai thiếu nước sạch và điện | UN, Situation Report No.4 (tính đến 18/9/2024) | [V] | https://vietnam.un.org/en/download/168992/278956 |
| Yên Bái nhập vào tỉnh Lào Cai; Hà Nội không đổi; bỏ cấp huyện từ 1/7/2025 | Nghị quyết 202/2025/QH15 | [V] | https://luatvietnam.vn/hanh-chinh/nghi-quyet-202-2025-qh15-cua-quoc-hoi-ve-viec-sap-xep-don-vi-hanh-chinh-cap-tinh-402728-d1.html |
| Việt Tiến và Phúc Khánh cũ thành xã Phúc Khánh; phường Hồng Hà, Nguyễn Thái Học, Yên Ninh cũ vào phường Yên Bái | Nghị quyết 1673/NQ-UBTVQH15 | [V] | https://luatvietnam.vn/hanh-chinh/nghi-quyet-1673-nq-ubtvqh15-2025-sap-xep-don-vi-hanh-chinh-cap-xa-tinh-lao-cai-403033-d1.html |

Cách dùng dữ kiện:

- Nguồn cho đỉnh lũ ở Yên Bái (17:00 ngày 10/9) và mực nước đã thấp hơn lúc 13:00 ngày 11/9; các tin theo chiều nước này. Việc
  nước vào nhà dần từ ngày 9/9, mực nước ở từng hộ, mất điện và mất nước sạch ở từng phường là **mô phỏng**, không có nguồn.
- Tên sông Chảy, sông Cầu, sông Cà Lồ và vị trí của chúng là kiến thức địa lý chung.
- Tin lũ quét, sạt lở, mất sóng ở vùng Bảo Yên cũ dồn vào sáng 10/9. Nguồn chỉ nói "sáng 10/9"; **giờ cụ thể của từng tin là
  mô phỏng**.
- Tin ở Hà Nội và Sóc Sơn nằm trong tối 10/9 và ngày 11/9. Nguồn chỉ xác nhận ở cấp phường Hồng Hà (Hoàn Kiếm) và huyện Sóc Sơn;
  các xã, phường cụ thể do người ra đề chọn.
- Làng Nủ là thảm kịch có thật. Không tin nào nhắc tên thôn này, không tin nào nêu số người chết. Ở xã Phúc Khánh chỉ có tin hỏi
  thăm người thân, báo đường và xin nhu yếu phẩm.

Mẫu hình **không có nguồn riêng cho đợt Yagi**: video dựng bằng AI, tin đồn vỡ đập, tin đồn bão mới, ảnh cũ đăng lại. Đây là mẫu
hình tin giả chung (xem nguồn trong datasheet của S1), không được trích như việc đã xảy ra trong bão Yagi.

## 3. Địa bàn

Tên mới, mã xã mới và tâm đơn vị lấy từ `vietnamadminunits` 1.0.4 (MIT) bằng `convert_address(...)`.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
| phường Hồng Hà, thành phố Yên Bái, tỉnh Yên Bái | phường Yên Bái, tỉnh Lào Cai | 04252 | 21.697692, 104.876110 | 12 |
| phường Nguyễn Thái Học, thành phố Yên Bái, tỉnh Yên Bái | phường Yên Bái, tỉnh Lào Cai | 04252 | 21.710686, 104.877368 | 5 |
| phường Yên Ninh, thành phố Yên Bái, tỉnh Yên Bái | phường Yên Bái, tỉnh Lào Cai | 04252 | 21.707133, 104.872048 | 5 |
| phường Hợp Minh, thành phố Yên Bái, tỉnh Yên Bái | phường Âu Lâu, tỉnh Lào Cai | 04543 | 21.685803, 104.862975 | 4 |
| xã Giới Phiên, thành phố Yên Bái, tỉnh Yên Bái | phường Âu Lâu, tỉnh Lào Cai | 04543 | 21.692131, 104.889247 | 5 |
| xã Âu Lâu, thành phố Yên Bái, tỉnh Yên Bái | phường Âu Lâu, tỉnh Lào Cai | 04543 | 21.701050, 104.838262 | 5 |
| thị trấn Cổ Phúc, huyện Trấn Yên, tỉnh Yên Bái | xã Trấn Yên, tỉnh Lào Cai | 04498 | 21.762505, 104.819197 | 8 |
| xã Báo Đáp, huyện Trấn Yên, tỉnh Yên Bái | xã Trấn Yên, tỉnh Lào Cai | 04498 | 21.822292, 104.769596 | 4 |
| thị trấn Mậu A, huyện Văn Yên, tỉnh Yên Bái | xã Mậu A, tỉnh Lào Cai | 04375 | 21.878379, 104.696683 | 6 |
| xã Yên Hợp, huyện Văn Yên, tỉnh Yên Bái | xã Xuân Ái, tỉnh Lào Cai | 04441 | 21.851925, 104.699599 | 3 |
| thị trấn Phố Ràng, huyện Bảo Yên, tỉnh Lào Cai | xã Bảo Yên, tỉnh Lào Cai | 02947 | 22.244578, 104.478153 | 2 |
| xã Phúc Khánh, huyện Bảo Yên, tỉnh Lào Cai | xã Phúc Khánh, tỉnh Lào Cai | 02998 | 22.115439, 104.553874 | 5 |
| xã Việt Tiến, huyện Bảo Yên, tỉnh Lào Cai | xã Phúc Khánh, tỉnh Lào Cai | 02998 | 22.197742, 104.593206 | 4 |
| xã Xuân Thượng, huyện Bảo Yên, tỉnh Lào Cai | xã Bảo Yên, tỉnh Lào Cai | 02947 | 22.234004, 104.530572 | 5 |
| xã Bảo Hà, huyện Bảo Yên, tỉnh Lào Cai | xã Bảo Hà, tỉnh Lào Cai | 02989 | 22.202114, 104.367553 | 4 |
| phường Phúc Tân, quận Hoàn Kiếm, thành phố Hà Nội | phường Hồng Hà, thành phố Hà Nội | 00097 | 21.037267, 105.856919 | 3 |
| phường Chương Dương, quận Hoàn Kiếm, thành phố Hà Nội | phường Hồng Hà, thành phố Hà Nội | 00097 | 21.026540, 105.862160 | 3 |
| xã Trung Giã, huyện Sóc Sơn, thành phố Hà Nội | xã Trung Giã, thành phố Hà Nội | 00385 | 21.315340, 105.873068 | 4 |
| xã Tân Hưng, huyện Sóc Sơn, thành phố Hà Nội | xã Đa Phúc, thành phố Hà Nội | 00430 | 21.295125, 105.902432 | 3 |
| xã Việt Long, huyện Sóc Sơn, thành phố Hà Nội | xã Đa Phúc, thành phố Hà Nội | 00430 | 21.247070, 105.920053 | 2 |
| xã Xuân Giang, huyện Sóc Sơn, thành phố Hà Nội | xã Đa Phúc, thành phố Hà Nội | 00430 | 21.249332, 105.896559 | 1 |

- Số thôn, tổ dân phố và mốc nhỏ (nhà văn hóa, trường học, cống, bến đò) là **mô phỏng**.
- Gói không có phường Hồng Hà cũ của quận Hoàn Kiếm; kịch bản dùng phường Phúc Tân và Chương Dương, cả hai nay thuộc phường
  Hồng Hà mới.

## 4. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết từng tin và đề xuất nhãn theo yêu cầu của đội, ngày
  17/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s2.py`, không sinh từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Mỗi tin cộng thêm 0–59 giây ngẫu nhiên.
- Tọa độ hộ là tâm đơn vị **cũ** dịch ngẫu nhiên đều trong đĩa bán kính 0,4–1,5 km tùy cỡ đơn vị (S1 dùng chung 1,5 km; phường nội
  thành ở đây nhỏ hơn nhiều). Mọi tin cùng sự vụ dùng chung một điểm. Tin cấp xã dùng đúng tâm, không dịch.
- Bản ghi tổng đài là văn bản tổng hợp. Ảnh, video là đường dẫn giữ chỗ `synthetic://...`.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email, không có tên người.

## 5. Quy ước nhãn

Giống S1 (mục 6 trong datasheet của S1): cùng enum, cùng tiêu chí P1, P2, P3, cùng bộ thẻ `tags`. Nhắc lại ba điểm:

- `people_count`, `vulnerable`, `hazards`, `water_trend` theo **nội dung của chính tin đó**; vị trí theo **vị trí thật của sự vụ**.
- `urgency` là mức của sự vụ lúc tin đến; tin sai hoặc lỗi thời quy ước là `P3`.
- Thẻ `ten_cu` chỉ tính tên **huyện, quận, thành phố, tỉnh cũ**, không tính tên xã cũ. Sự kiện xảy ra trước 1/7/2025 nên người dân
  thật khi đó đều dùng tên cũ; tỷ lệ 15–25% là mục tiêu thiết kế của skill, không phải đo từ thực tế.

| Ca khó có chủ đích | Tin |
|---|---|
| Trẻ sơ sinh, nước lên ban đêm, phải P1 | S2-0015, S2-0022 |
| Người nằm liệt trên 80 tuổi | S2-0014, S2-0018, S2-0075 |
| Sự vụ leo thang từ P2 lên P1 | S2-0012, S2-0017, S2-0030, S2-0032, S2-0051, S2-0063 |
| Không có vị trí, không được đoán | S2-0011, S2-0021, S2-0031, S2-0033, S2-0044, S2-0073, S2-0097 |
| Tên trùng: phường Hồng Hà có ở Yên Bái cũ và là phường mới ở Hà Nội | S2-0002, S2-0014, S2-0053 |
| Cùng xã, khác hộ: không gộp | S2-0016, S2-0040, S2-0045, S2-0052, S2-0054, S2-0085, S2-0099 |
| Tin gộp hai hộ | S2-0023 |
| Tin chép lại sau khi đã cứu | S2-0067, S2-0095, S2-0105 |
| Tin sai: ảnh cũ, video AI, đồn vỡ đập, đồn bão mới | S2-0046, S2-0050, S2-0056, S2-0092, S2-0109 |
| Báo đã an toàn: chỉ người trực được hạ mức | S2-0049, S2-0061, S2-0065, S2-0074, S2-0088, S2-0089 |
| Ranh giới P1/P2, cần người rà kỹ | S2-0052, S2-0075, S2-0078 |

## 6. Phân bố thực tế (đếm lại sau khi sinh)

<!-- DIST:BEGIN -->
| Chỉ số | Đếm | Tỷ lệ | Mục tiêu | Kết quả |
|---|---:|---:|---|---|
| Tổng số tin | 109 | — | 100–120 | đạt |
| Tin trùng (báo lại cùng một sự vụ) | 35 | 32,1% | 25–35% | đạt |
| Không dấu hoặc teencode | 26 | 23,9% | 20–30% | đạt |
| Dùng tên huyện/tỉnh cũ | 23 | 21,1% | 15–25% | đạt |
| Thiếu vị trí rõ | 16 | 14,7% | 10–20% | đạt |
| Sai hoặc lỗi thời | 8 | 7,3% | 5–10% | đạt |
| Mức P1 | 31 | 28,4% | 20–30% | đạt |
| Có nhóm dễ tổn thương `nguoi_gia` | 34 | 31,2% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `tre_so_sinh` | 9 | 8,3% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `nam_liet` | 5 | 4,6% | ≥ 1 tin | đạt |

| Phân bố phụ | Giá trị |
|---|---|
| Số sự vụ khác nhau (incident_id) | 74 |
| Tin trùng nếu không tính tin cập nhật trạng thái | 24 (22,0%) |
| Mức ưu tiên | P1 31, P2 41, P3 37 |
| Kênh | zalo 69, sms 25, web 8, hotline_transcript 7 |
| Người gửi | nan_nhan 52, nguoi_than 33, tinh_nguyen 24 |
| Nhóm dễ tổn thương (số tin nhắc tới) | nguoi_gia 34, tre_em 21, tre_so_sinh 9, benh_nen 8, nam_liet 5, thai_phu 5, khuyet_tat 4 |
| Hiểm họa (số tin) | mac_ket 60, nuoc_dang 60, khac 19, thieu_nhu_yeu_pham 18, cap_cuu_y_te 17, sat_lo 9 |
| Thẻ (tags) | khong_dau 25, ten_cu 23, thieu_vi_tri 16, cap_nhat_trang_thai 12, chia_se_lai 8, ban_ghi_tong_dai 7, teencode 7, tin_chung 7, sdt 4, pin_yeu 3, dinh_vi 1, hai_ho 1 |
| Tin không xác định được vị trí sự vụ (lat/lon null) | 16 |
| Khoảng thời gian từ tin đầu đến tin cuối | 59,7 giờ |
| Số tin: Ngày 9/9, 06:00–18:00 (nước sông bắt đầu lên) | 11 |
| Số tin: Đêm 9–10/9, 18:00–05:00 (nước lên nhanh, mất điện) | 22 |
| Số tin: Sáng 10/9, 05:00–12:00 (lũ quét, sạt lở ở vùng Bảo Yên cũ) | 19 |
| Số tin: Chiều và tối 10/9, 12:00–24:00 (đỉnh lũ sông Thao 17:00) | 25 |
| Số tin: Ngày 11/9, 00:00–22:00 (Yên Bái rút, Hà Nội sơ tán) | 32 |
<!-- DIST:END -->

## 7. File kèm theo

| File | Nội dung | Hệ thống có tự nạp không |
|---|---|---|
| `households.json` | Sổ hộ tổng hợp (F12) | Chỉ khi `CUUNAN_SCENARIO=S2-yagi-bac-bo-2024-09` |
| `reference/flood_zones.geojson` | Vùng ngập minh họa, `source = minh_hoa_tong_hop` | Làm bằng chứng khi đặt `CUUNAN_FLOOD_LAYER_FILE` |
| `reference/teams.json` | 8 đội cứu hộ tổng hợp | **Không**: hệ thống chỉ đọc `data/reference/teams.json` (đội của S1) |
| `reference/admin_aliases.csv` | Biến thể tên cũ | **Không**: hệ thống chỉ đọc `data/reference/admin_aliases.csv` |

Địa bàn mặc định của hệ thống là Đắk Lắk. Muốn phát lại S2 đúng địa bàn thì đặt
`CUUNAN_OPERATING_PROVINCES='["Lào Cai","Hà Nội"]'` và `CUUNAN_AREA_HINT_OLD_PROVINCES='["Yên Bái"]'`. Nếu không, mọi địa chỉ của
S2 bị coi là ngoài địa bàn và số đo vị trí, gộp trùng không có ý nghĩa.

## 8. Giới hạn

- 109 tin, 74 sự vụ: đủ để thử, chưa đủ để kết luận thống kê.
- Cùng một AI viết tin và gán nhãn; chưa có người gán độc lập, chưa có Cohen's kappa. Giọng miền Bắc và miền núi chỉ gần đúng, chưa
  có tin viết bằng tiếng dân tộc thiểu số.
- Các tỷ lệ phân bố là mục tiêu thiết kế của skill, không phải đo từ dữ liệu thật.
- Một số nhãn lỗi thời dựa vào điều người ra đề biết mà luồng tin không có (ghi trong `notes`).
- Vùng ngập là đa giác minh họa. Copernicus EMSR754 (bão Yagi) không có vùng bản đồ cho Lào Cai, Yên Bái.
- Điểm dịch chưa được kiểm tra rơi trên đất liền hay mặt nước.

## 9. Rà soát nhãn (việc của con người)

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả 109 tin.
2. Tính Cohen's kappa, thống nhất các ca lệch, rồi mới đổi `label_review_status` thành `DA_RA_SOAT`.
3. Ghi hash của `messages.jsonl` và `labels.jsonl` vào `eval/FROZEN.md` **trước** khi chỉnh quy tắc hay prompt.

### Nhật ký dùng tập giữ riêng

| Ngày | Ai chạy, bản nào | Mục đích | Việc đã làm sau khi thấy số |
|---|---|---|---|
| 17/12/2026 | Claude Code, bản chỉ quy tắc sau PR #137, địa bàn S2 | Kiểm kịch bản phát lại được từ đầu tới cuối | Không sửa tin, nhãn, quy tắc hay ngưỡng. `p1_recall` 0,71 (22/31), `p1_precision` 0,524, `urgency_accuracy` 0,44. Nhãn chưa rà nên **không** dùng các số này làm kết quả |

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên, mã và tọa độ
đơn vị hành chính lấy từ `vietnamadminunits` 1.0.4 (MIT). Nguồn ở mục 2 chỉ được trích dữ kiện, không chép nội dung.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s2.py          # sinh lại toàn bộ
backend/.venv/Scripts/python.exe data/tools/build_s2.py --check  # bộ kiểm của S1 với địa bàn của S2
```

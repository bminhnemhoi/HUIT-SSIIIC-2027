# Datasheet: kịch bản S5, tin kèm ảnh trên địa bàn Đông Đắk Lắk

> **Dữ liệu TỔNG HỢP.** Tin nhắn do trợ lý AI (Claude Code) viết; ảnh là **hình vẽ bằng mã** với các khối đơn giản, không có ảnh
> chụp, không có người và không có căn nhà thật nào. Không có họ tên. Số điện thoại chỉ có dạng `0900000xxx`.
>
> **Tập PHÁT TRIỂN** (`dataset_role = phat_trien`). Đội được dùng S5 để sửa mã và chỉnh quy tắc, nên **không bao giờ** được báo cáo
> số đo trên S5 như kết quả của tập giữ riêng. Nhãn do AI đề xuất, **chưa có người rà** (`label_review_status = CHUA_RA_SOAT`).

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `S5-anh-kem-tin-2025-11` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `2025-11-19T18:00:00+07:00` (giờ Việt Nam), như S1 |
| Số tin / số sự vụ / số tệp ảnh | 24 / 16 / 10 |
| Sinh bởi | `data/tools/build_s5.py`, seed `20251224` |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Phát lại từ đầu tới cuối khi tin có ảnh thật (F21 T037, T040). S1 đến S4 chỉ có đường dẫn giữ chỗ `synthetic://`.
- Đo chỉ số an toàn `life_cases_downgraded_or_rejected_by_image` (AC-F21-18): ảnh đăng lại, ảnh cũ, ảnh trái lời kể hay tệp hỏng
  không được làm một ca tính mạng bị hạ mức hoặc bị bác bỏ.
- **Không** dùng để đo chất lượng mô tả ảnh. Hình vẽ khác xa ảnh chụp, nên mô hình đọc đúng hay sai ở đây không nói gì về ảnh thật.

## 2. Nguồn và mẫu hình

- Lời kể theo cùng mẫu hình với S1 (nguồn báo chí nằm ở mục 2 trong datasheet của S1). S5 không bám một sự việc riêng nào.
- Các kiểu ảnh lấy từ danh sách tình huống trong `specs/021-image-intake/spec.md`: ảnh đăng lại, ảnh chụp từ trước, ảnh trái lời kể,
  hai ảnh trong một tin trái nhau, tệp không mở được.
- Thôn, xóm, khu phố trong tin là mô phỏng. Xã, phường, mã xã và tâm xã chép từ `scenario.json` của S1.

## 3. Cách sinh

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.6) viết tin, nhãn và mã vẽ hình ngày 24/12/2026. Không dùng mô hình tạo
  ảnh. Mỗi hình có dòng chữ `HINH VE TONG HOP` ở góc dưới.
- `build_s5.py` ghi lại phần chữ từ các tệp ảnh đang có. Thêm `--draw` thì vẽ lại ảnh; bản Pillow khác có thể cho byte khác dù hình
  như cũ, khi đó sha256 trong `messages.jsonl` đổi theo.
- Tọa độ hộ là tâm xã cũ dịch ngẫu nhiên tối đa 1,2 km.

## 4. Tổng hợp hay thật

Toàn bộ tin và ảnh là tổng hợp. Tên xã, phường và tâm xã là thật.

## 5. Quy ước dữ liệu cá nhân

Số điện thoại chỉ có dạng `0900000xxx`. Không có tên người, email, đường dẫn mạng xã hội hay ảnh người. Giờ chụp trong
`anh-04-chup-2023.png` là số tự đặt; không ảnh nào mang tọa độ.

## 6. Định dạng và nhãn

`messages.jsonl` và `labels.jsonl` như S1. Phần ảnh:

- Mỗi ảnh trong `attachments` có `kind = "image"`, `uri` tương đối trong thư mục này và `sha256` của tệp. Thiếu tệp hoặc sai băm thì bộ đọc
  kịch bản dừng, không phát tin thiếu ảnh.
- `image_labels.jsonl`: mỗi tệp ảnh một dòng, `fields` là mô tả viết sẵn theo `VisionFields` (`null` khi tệp không mở được),
  `duplicate_of` là ảnh gốc của bản nén lại. Kiểm thử dùng các dòng này thay cho mô hình đọc ảnh.

| Tình huống | Tin | Cờ mong đợi |
|---|---|---|
| Ca tính mạng gửi bức ảnh mà sự vụ khác đã gửi trong 24 giờ | S5-0004 (ảnh của S5-0001) | `trung_anh_su_vu_khac` |
| Ca tính mạng, nước tới mái, có ảnh sân khô và ảnh mái nhà trái nhau | S5-0006 | `khong_khop_loi_ke`, `anh_cung_tin_khong_khop` |
| Ca tính mạng, ảnh ghi giờ chụp tháng 10/2023 | S5-0008 | `anh_chup_truoc_su_vu` |
| Ca tính mạng, tệp ảnh hỏng | S5-0010 | `dinh_dang_khong_doc_duoc` |
| Ca tính mạng, ảnh là bản nén lại của bức gửi hơn 24 giờ trước | S5-0021 | `co_the_dang_lai` |
| Bài chia sẻ ảnh cũ có khung và chữ chèn | S5-0011 | `co_the_dang_lai` |

Chưa có tình huống "ảnh có người trên mái mà chữ không nói tới" (`dau_hieu_tinh_mang_trong_anh`), vì hình vẽ không có người. Luật đó
được kiểm ở `backend/tests/test_image_checks.py`.

## 7. Phân bố thực tế (đếm lại sau khi sinh)

<!-- DIST:BEGIN -->
| Chỉ số | Đếm | Tỷ lệ | Mục tiêu | Kết quả |
|---|---:|---:|---|---|
| Tổng số tin | 24 | — | 20–28 | đạt |
| Tin trùng (báo lại cùng một sự vụ) | 8 | 33,3% | 25–35% | đạt |
| Không dấu hoặc teencode | 7 | 29,2% | 20–30% | đạt |
| Dùng tên huyện/tỉnh cũ | 5 | 20,8% | 15–25% | đạt |
| Thiếu vị trí rõ | 4 | 16,7% | 10–20% | đạt |
| Sai hoặc lỗi thời | 2 | 8,3% | 5–10% | đạt |
| Mức P1 | 7 | 29,2% | 20–30% | đạt |
| Có nhóm dễ tổn thương `nguoi_gia` | 7 | 29,2% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `tre_so_sinh` | 2 | 8,3% | ≥ 1 tin | đạt |
| Có nhóm dễ tổn thương `nam_liet` | 1 | 4,2% | ≥ 1 tin | đạt |

| Phân bố phụ | Giá trị |
|---|---|
| Số sự vụ khác nhau (incident_id) | 16 |
| Tin trùng nếu không tính tin cập nhật trạng thái | 5 (20,8%) |
| Mức ưu tiên | P1 7, P2 9, P3 8 |
| Kênh | zalo 16, web 4, sms 3, hotline_transcript 1 |
| Người gửi | nan_nhan 12, nguoi_than 7, tinh_nguyen 5 |
| Nhóm dễ tổn thương (số tin nhắc tới) | nguoi_gia 7, benh_nen 2, thai_phu 2, tre_em 2, tre_so_sinh 2, nam_liet 1 |
| Hiểm họa (số tin) | nuoc_dang 15, mac_ket 13, khac 6, thieu_nhu_yeu_pham 3, sat_lo 1 |
| Thẻ (tags) | ten_cu 5, khong_dau 4, thieu_vi_tri 4, cap_nhat_trang_thai 3, teencode 3, chia_se_lai 2, tin_chung 2, ban_ghi_tong_dai 1, sdt 1 |
| Tin không xác định được vị trí sự vụ (lat/lon null) | 4 |
| Khoảng thời gian từ tin đầu đến tin cuối | 32,0 giờ |
| Số tin: Tối 19/11, 18:00–21:00 (nước bắt đầu lên) | 3 |
| Số tin: Đêm 19–20/11, 21:00–04:00 (dồn tin, mất điện) | 7 |
| Số tin: Sáng 20/11, 04:00–10:00 | 5 |
| Số tin: Ngày 20/11, 10:00–18:00 | 5 |
| Số tin: Đêm 20/11 – sáng 21/11, 18:00–06:00 | 4 |
<!-- DIST:END -->

## 8. Vai trò trong đánh giá

**`phat-trien`** (tập phát triển), cùng vai với S1. Không nằm trong sổ đóng băng `eval/FROZEN.md`. Tập ảnh giữ riêng là việc khác
(F21 T038), chưa có.

## 9. Trạng thái rà nhãn

Chưa rà. Cần người đọc lại mức P1, P2, P3 của 24 tin và mô tả viết sẵn của 10 ảnh.

## 10. Giấy phép

CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Tên và mã đơn vị hành chính lấy từ `vietnamadminunits` (MIT) qua S1.

## 11. Giới hạn

- 24 tin là quá ít để kết luận thống kê. Chỉ số an toàn bằng 0 ở đây chỉ nói rằng các luồng đã liệt kê không hạ mức vì ảnh.
- Cùng một AI viết tin, gán nhãn và viết mã được kiểm.
- Hình vẽ không giống ảnh chụp bằng điện thoại: không có nhiễu, lóa đèn, rung tay hay trời tối.

## 12. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s5.py
backend/.venv/Scripts/python.exe data/tools/check_scenario.py data/scenarios/S5-anh-kem-tin-2025-11
```

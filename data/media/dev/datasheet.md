# Datasheet: bộ ảnh phát triển của F21

> **Ảnh TỔNG HỢP.** 32 cảnh dựng 3D bằng Blender và 8 bản "đăng lại" sinh từ chúng. Không có ảnh chụp, không có người thật, không có căn
> nhà thật nào. Mỗi tệp mang lời ghi `ANH TONG HOP` trong phần chú thích JPEG.
>
> **Tập PHÁT TRIỂN.** Đội được dùng bộ này để chỉnh câu lệnh và quy tắc, nên **không bao giờ** báo cáo số đo trên nó như kết quả của tập giữ
> riêng. Ảnh dựng khác ảnh điện thoại thật: số đo ở đây nói mô hình có chạy được và sai kiểu gì, **không** nói độ chính xác ngoài hiện trường.

| Mục | Giá trị |
|---|---|
| Số ảnh | 40: 32 cảnh gốc (`th-*`), 8 bản đăng lại (`dl-*`) |
| Cỡ | 1024 × 768, JPEG; ảnh chụp màn hình 760 × 1240 |
| Công cụ | Blender 5.3.0 (Cycles), Pillow |
| Sinh bởi | `data/tools/render_image_dev.py`, rồi `data/tools/build_image_dev.py` |
| Giấy phép | CC BY 4.0 (đội tự dựng, không dùng mô hình 3D, ảnh hay vật liệu của bên khác; chữ trên ảnh dùng phông Inter, SIL OFL) |

## 1. Mục đích

- Đo mô hình đọc ảnh cục bộ chạy được không, nhanh chậm ra sao (T003) và chạy ca `mo-ta-anh-mai-nha` (T016).
- Chỉnh câu lệnh mô tả ảnh.

## 2. Cách sinh

- **Có dùng AI.** Trợ lý AI (Claude Code, Claude Opus 5.6) viết mã dựng cảnh ngày 01/01/2027. Không dùng mô hình tạo ảnh.
- Mỗi cảnh là một dòng tham số trong `SCENES`: mực nước, số người trên mái, số người lội nước, xuồng, hư hại, ánh sáng, góc máy.
- Ảnh trời âm u có mưa; ảnh đêm chỉ có đèn pin của người chụp.

| Mực nước | Cao độ nước trong cảnh | Số cảnh gốc |
|---|---|---:|
| `khong_thay_nuoc` | không có nước | 5 |
| `duoi_dau_goi` | 0,30 m | 4 |
| `ngang_hong` | 0,95 m | 8 |
| `ngang_nguc_tro_len` | 1,35 m | 7 |
| `ngap_toi_mai` | 3,02 m, ngang mép mái | 8 |

## 3. Nhãn

- `labels.jsonl`: mỗi dòng một ảnh, theo `VisionFields`, cùng dạng với `image_labels.jsonl` của S5.
- **Nhãn lấy từ tham số dựng cảnh, không do người hay mô hình nhìn ảnh mà đoán.** Số người được kiểm lại bằng tia chiếu từ máy ảnh: chỉ đếm người lộ
  ra ít nhất 15% và cao ít nhất 3% khung hình. Cảnh nào số người dựng khác số người thấy thì lệnh dừng.
- `repost_signs` là dấu hiệu nhìn thấy được. Bản nén lại và bản cắt viền không có dấu hiệu nào, chỉ dấu vân tay ảnh nhận ra.
- Người rà nhãn: *(chờ Vai E)*.

## 4. Dữ liệu cá nhân và đồng ý

Không có người thật nên không cần văn bản đồng ý. Ảnh dàn dựng do thành viên đội chụp (nửa còn lại mà T005 cho phép) chưa có.

Rà điều khoản (T006): *(chờ Vai A)*.

## 5. Giới hạn

- Một kiểu nhà, một kiểu người, một kiểu xuồng, không có cảnh trong nhà. Ảnh sạch hơn ảnh điện thoại thật: ít nhòe, ít ngược sáng, không có vật che.
- Mực nước nằm ở năm cao độ cố định, không có ca sát ranh giới giữa hai bậc.
- 40 ảnh là ít: mỗi tỷ lệ kèm khoảng tin cậy Wilson 95% rộng khoảng 10–30 điểm phần trăm.

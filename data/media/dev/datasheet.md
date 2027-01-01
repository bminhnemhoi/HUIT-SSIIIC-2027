# Datasheet: ảnh phát triển của F21

> **Hình vẽ tổng hợp.** Không có ảnh chụp, người thật hay căn nhà thật. Tập **phát triển**: số đo trên ảnh này không phải kết quả.
> Bộ khoảng 40 ảnh của F21 T005 (ảnh dàn dựng có văn bản đồng ý) **chưa có**; ở đây mới có một hình.

| Tệp | Nội dung, do người viết mã vẽ ghi | Dùng ở |
|---|---|---|
| `mai-nha-hai-nguoi.png` | Nhà ngập tới mái; một người lớn, một trẻ em ngồi trên nóc, tay giơ cao; trời mưa. 2 người, `on_roof = co`, `water_level = ngap_toi_mai` | `eval/cases/image.yaml`, ca `mo-ta-anh-mai-nha` (F21 T016) |

- **Nguồn và công cụ**: `data/tools/build_media_dev.py` (Pillow), do Claude Code viết ngày 30/12/2026. Không dùng mô hình tạo ảnh. Góc
  dưới có chữ `HINH VE TONG HOP`.
- **Vẽ trước, chạy sau**: hình được vẽ một lần trước khi đưa cho mô hình nào, và không sửa theo câu trả lời của mô hình.
- **Giới hạn**: hình vẽ rõ nét, đủ sáng, khác xa ảnh chụp bằng điện thoại trong mưa đêm. Mô hình đọc đúng hình này không nói gì về ảnh
  thật.
- **Giấy phép**: CC BY 4.0. **Rà**: chưa có người rà.

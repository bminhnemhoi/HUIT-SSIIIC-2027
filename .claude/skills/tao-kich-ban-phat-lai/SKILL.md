---
name: tao-kich-ban-phat-lai
description: Tạo một kịch bản phát lại thảm họa gồm các tin kêu cứu TỔNG HỢP bằng tiếng Việt có gán nhãn, bám theo dòng thời gian của một sự kiện thật (ví dụ lũ Đông Đắk Lắk 19–21/11/2025, bão Yagi 9/2024, mưa TP.HCM 9/2026), dùng cho trình phát lại demo và tập đánh giá. Dùng khi cần "tạo kịch bản", "thêm tin demo", "sinh dữ liệu phát lại", "mở rộng tập kiểm thử tin cầu cứu".
---

# Tạo kịch bản phát lại thảm họa

Kịch bản là trục của demo và của phần đánh giá: thể lệ cho phép BTC kiểm tra dữ liệu, nên dữ liệu phải **tổng hợp, trung thực về nguồn gốc, và có nhãn rõ**.

## Đầu vào cần hỏi (nếu người dùng chưa nói)

1. Sự kiện và khung thời gian thật để bám, ví dụ `S1 = Đông Đắk Lắk 19–21/11/2025`.
2. Khu vực: các xã hoặc phường sau sáp nhập 01/07/2025, kèm tên cũ (huyện, tỉnh cũ) mà người dân hay dùng.
3. Số tin, mặc định 60–80 cho Vòng Loại và 300+ cho Chung kết.

## Quy tắc bắt buộc

- **Không dùng tin thật của người thật.** Chỉ được lấy *mẫu hình* từ báo chí; nguồn mẫu hình ghi vào `datasheet.md` của kịch bản.
- **Không chứa PII thật.**
  - Số điện thoại chỉ dùng dạng `0900000xxx`, vì hook `scan_pii.py` sẽ chặn mọi số khác.
  - Tên người là tên phổ biến kèm chữ cái đầu, ví dụ "chị H.".
  - Email chỉ dùng `@example.com`.
- **Phân bố phải giống thực tế:**
  - khoảng 25–35% tin là trùng, tức báo hộ nhiều lần cho cùng một hộ, thường từ người thân ở xa;
  - 20–30% tin không dấu hoặc teencode;
  - 15–25% tin dùng tên huyện, tỉnh **cũ**;
  - 10–20% tin thiếu vị trí rõ;
  - khoảng 5–10% tin sai hoặc lỗi thời, ví dụ người đã được cứu;
  - có nhóm dễ tổn thương: người già trên 80 tuổi, trẻ sơ sinh, người bệnh nằm liệt giường.
- **Thời gian tin bám dòng thời gian thật** của sự kiện: lúc nước lên, đêm, thời điểm mất sóng.

## Định dạng đầu ra

Tạo thư mục `data/scenarios/<ma_kich_ban>/` gồm ba file.

`messages.jsonl` chứa mỗi dòng một tin:

```json
{"msg_id": "S1-0001", "t_offset_s": 0, "channel": "zalo|sms|web|hotline_transcript", "sender_kind": "nan_nhan|nguoi_than|tinh_nguyen", "text": "...", "attachments": []}
```

`labels.jsonl` chứa nhãn vàng, khóa theo `msg_id`:

```json
{"msg_id": "S1-0001", "incident_id": "S1-I-012", "is_duplicate_of": null, "urgency": "P1|P2|P3", "people_count": 4, "vulnerable": ["nguoi_gia", "tre_so_sinh"], "admin_old": "xã ..., huyện ..., tỉnh Phú Yên", "admin_new": "xã ..., tỉnh Đắk Lắk", "lat": 0.0, "lon": 0.0, "is_false_or_stale": false, "notes": "..."}
```

`datasheet.md` gồm:
- mục đích của kịch bản;
- sự kiện thật được bám và nguồn báo chí;
- cách sinh dữ liệu, kể cả việc có dùng AI hay không;
- phân bố nhãn thực tế, đếm lại sau khi sinh;
- giới hạn;
- giấy phép, mặc định CC BY 4.0 cho dữ liệu tổng hợp của đội.

## Sau khi tạo

1. Chạy script đếm phân bố và đối chiếu với các tỷ lệ ở trên. Nếu lệch quá 5 điểm phần trăm thì sinh lại phần thiếu.
2. Thêm một dòng vào `docs/KHAI-BAO-SU-DUNG-AI.md`: công cụ AI nào sinh kịch bản, ai đã rà soát nhãn.
3. Nếu kịch bản dùng cho đánh giá Chung kết: hai người gán nhãn độc lập, tính Cohen's kappa, rồi **đóng băng** bằng cách ghi hash vào `eval/FROZEN.md` trước khi tinh chỉnh prompt.

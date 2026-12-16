# Hợp đồng định dạng: thư mục kịch bản phát lại

**Tính năng**: F04 | **Đối chiếu mã**: commit `f79e2cc` (`backend/src/cuunan/replay/scenario.py`,
`data/tools/check_scenario.py`, `data/scenarios/S1-dong-dak-lak-2025-11/`)

```text
data/scenarios/<mã kịch bản>/
├── scenario.json     # tệp mô tả (data-model.md mục 1)
├── messages.jsonl    # mỗi dòng một tin kịch bản (data-model.md mục 2)
├── labels.jsonl      # mỗi dòng một nhãn vàng (data-model.md mục 3)
└── datasheet.md      # nguồn sự kiện, cách sinh, giới hạn, trạng thái rà nhãn, giấy phép CC BY 4.0
```

Tên thư mục: `S<n>-<địa bàn>-<yyyy>-<mm>`, ví dụ `S1-dong-dak-lak-2025-11`; GĐ1 dự kiến
`S2-thai-nguyen-2025-10`, `S3-yagi-2024-09`, `S4-tp-hcm-2026-09`.

## Ví dụ một dòng `messages.jsonl` (tổng hợp)

```json
{"msg_id": "S1-0099", "t_offset_s": 2400, "channel": "zalo", "sender_kind": "nguoi_than",
 "text": "nha ba ngoai e o thon my xuan xa hoa thinh huyen tay hoa phu yen, nuoc len toi mai r ko ai toi, sdt 0900000123",
 "attachments": []}
```

## Luật bộ kiểm (`data/tools/check_scenario.py`)

- JSON hợp lệ từng dòng; `msg_id` duy nhất; `t_offset_s` số nguyên ≥ 0; văn bản khác rỗng.
- Mỗi tin có đúng một nhãn; giá trị nhãn thuộc tập đã định của miền.
- Số điện thoại chỉ dạng 0900000xxx; email chỉ miền `example.com`; tên người chỉ là cách gọi kèm chữ cái đầu.
- Phân bố mức khẩn và kênh nằm trong mục tiêu của quy trình tạo kịch bản.
- GĐ1 (T030): `household_id` có mặt trong mọi nhãn; `dataset_role` hợp lệ; tập `giu_rieng` có `kappa` và có dòng
  trong `data/scenarios/frozen.json`.

Bộ kiểm chỉ dùng thư viện chuẩn, chạy được khi không có mạng và không cần cài phụ thuộc của `backend/`.

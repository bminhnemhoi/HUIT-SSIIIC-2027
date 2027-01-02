# Hợp đồng định dạng: thư mục kịch bản phát lại

**Tính năng**: F04 | **Đối chiếu mã**: commit `f79e2cc` (`backend/src/cuunan/replay/scenario.py`,
`data/tools/check_scenario.py`, `data/scenarios/S1-dong-dak-lak-2025-11/`)

```text
data/scenarios/<mã kịch bản>/
├── scenario.json     # tệp mô tả (data-model.md mục 1)
├── messages.jsonl    # mỗi dòng một tin kịch bản (data-model.md mục 2)
├── labels.jsonl      # mỗi dòng một nhãn vàng (data-model.md mục 3)
├── datasheet.md      # nguồn sự kiện, cách sinh, giới hạn, trạng thái rà nhãn, giấy phép CC BY 4.0
└── images/           # tùy chọn (F21 T040): tệp ảnh mà attachments trỏ tới
```

Tên thư mục: `S<n>-<địa bàn>-<yyyy>-<mm>`, ví dụ `S1-dong-dak-lak-2025-11`. Ba thư mục còn lại
(tạo ngày 17/12/2026): `S2-yagi-bac-bo-2024-09`, `S3-lu-mien-trung-2025-10`, `S4-ngap-ha-noi-2025-09`. Bản 10/12/2026 dự
kiến `S2-thai-nguyen-2025-10`, `S3-yagi-2024-09`, `S4-tp-hcm-2026-09` (research.md R9). Ngoài bốn kịch bản này có
`S5-anh-kem-tin-2025-11` (24/12/2026), tập phát triển nhỏ có ảnh của F21.

## Ví dụ một dòng `messages.jsonl` (tổng hợp)

```json
{"msg_id": "S1-0099", "t_offset_s": 2400, "channel": "zalo", "sender_kind": "nguoi_than",
 "text": "nha ba ngoai e o thon my xuan xa hoa thinh huyen tay hoa phu yen, nuoc len toi mai r ko ai toi, sdt 0900000123",
 "attachments": []}
```

## Tệp ảnh đính kèm (F21 T040)

```json
{"kind": "image", "uri": "images/anh-01-mai-nha.png", "sha256": "<64 ký tự hex>", "synthetic_note": "Hình vẽ bằng mã."}
```

- `uri` tương đối, nằm trong thư mục kịch bản. Thiếu tệp, sai `sha256` hoặc trỏ ra ngoài thì bộ đọc báo lỗi và không phát kịch bản.
- `synthetic://…` là đường dẫn giữ chỗ: không có tệp, bộ đọc bỏ qua. Định vị, video và ghi âm cũng được bỏ qua.
- Kịch bản có ảnh thì `cuunan-replay --json` thêm `image_flags` và `life_cases_downgraded_or_rejected_by_image`. Kịch bản không có
  ảnh giữ nguyên các khóa cũ.

## Luật bộ kiểm (`data/tools/check_scenario.py`)

- JSON hợp lệ từng dòng; `msg_id` duy nhất; `t_offset_s` số nguyên ≥ 0; văn bản khác rỗng.
- Mỗi tin có đúng một nhãn; giá trị nhãn thuộc tập đã định của miền.
- Số điện thoại chỉ dạng 0900000xxx; email chỉ miền `example.com`; tên người chỉ là cách gọi kèm chữ cái đầu.
- Phân bố mức khẩn và kênh nằm trong mục tiêu của quy trình tạo kịch bản.
- GĐ1 (T030): `household_id` có mặt trong mọi nhãn, dạng `S1-H-001` hoặc `null` kèm lý do ở `notes`; mọi nhãn của một
  `incident_id` có cùng mã hộ. Thiếu trường là lỗi. Riêng tệp nhãn đã có trong sổ đóng băng `eval/FROZEN.md` (đúng băm) thì
  bộ kiểm chỉ cảnh báo kèm số nhãn còn thiếu, vì tệp không sửa được nữa.
- Bộ kiểm không kiểm `kappa` (chưa kịch bản nào có) và không kiểm sổ đóng băng thay cho bộ chấm: việc khớp sổ do
  `cuunan-replay` và `eval/freeze.py` kiểm.

Bộ kiểm chỉ dùng thư viện chuẩn, chạy được khi không có mạng và không cần cài phụ thuộc của `backend/`.

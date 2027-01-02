# Phiên bản bộ quy tắc, mô hình và bộ luật

> Sinh bằng `uv run --project backend python tools/transparency_pack.py versions --ledger <tệp>`; không sửa tay. Chỉ đọc các trường phiên bản của nhật ký và khóa `policy_version` của tải trọng; không đọc ghi chú, lý do hay tọa độ.

- Nhật ký đã đọc: `backend/.state/ledger.sqlite3`, 654 bản ghi.
- Băm bản ghi cuối: `282e07de823e6b0bb5d606e1610ddd36aded1775d6f7c4929690a60cb55ee091`.
- Chuỗi băm: nguyên vẹn (kiểm bằng `cuunan.ledger.ledger.verify_lines`).
- `policy_version` chỉ vào nhật ký khi phán quyết khác CHO_PHEP; phiên bản không thấy trong nhật ký ghi nhãn riêng để không hiểu nhầm là chưa dùng.

| Loại | Giá trị | Số bản ghi | Đầu | Cuối | Nguồn |
|---|---|---|---|---|---|
| bo-luat | policy-2026.12.22.2 | 97 | 2025-11-19T18:25:55+07:00 | 2025-11-21T05:20:51+07:00 | nhật ký |
| bo-quy-tac | rules-2026.12.17.2 | 654 | 2025-11-19T18:25:55+07:00 | 2026-12-22T18:25:32.220906Z | nhật ký |
| mo-hinh | extract-v2 | 0 |  |  | khai trong mã, chưa thấy trong nhật ký (`PROMPT_VERSION`) |
| mo-hinh | mcda-v5 | 86 | 2025-11-19T18:25:55+07:00 | 2025-11-21T05:20:51+07:00 | nhật ký |
| mo-hinh | rules-extractor-v1+vi-norm-2026.12.11 | 77 | 2025-11-19T18:25:55+07:00 | 2025-11-21T05:20:51+07:00 | nhật ký |

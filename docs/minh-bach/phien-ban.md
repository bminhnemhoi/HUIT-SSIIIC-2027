# Phiên bản bộ quy tắc, mô hình và bộ luật

> Sinh bằng `uv run --project backend python tools/transparency_pack.py versions --ledger <tệp>`; không sửa tay. Chỉ đọc các trường phiên bản của nhật ký và khóa `policy_version` của tải trọng; không đọc ghi chú, lý do hay tọa độ.

- Chưa có nhật ký lưu bền: bảng chỉ có các phiên bản khai trong mã.
- `policy_version` chỉ vào nhật ký khi phán quyết khác CHO_PHEP; phiên bản không thấy trong nhật ký ghi nhãn riêng để không hiểu nhầm là chưa dùng.

| Loại | Giá trị | Số bản ghi | Đầu | Cuối | Nguồn |
|---|---|---|---|---|---|
| bo-luat | policy-2026.12.11.7 | 0 |  |  | khai trong mã, chưa thấy trong nhật ký (`POLICY_VERSION`) |
| bo-quy-tac | rules-2026.12.11 | 0 |  |  | khai trong mã, chưa thấy trong nhật ký (`RULESET_VERSION`) |
| mo-hinh | extract-v2 | 0 |  |  | khai trong mã, chưa thấy trong nhật ký (`PROMPT_VERSION`) |
| mo-hinh | mcda-v2 | 0 |  |  | khai trong mã, chưa thấy trong nhật ký (`TRIAGE_MODEL_VERSION`) |
| mo-hinh | rules-extractor-v1+vi-norm-2026.12.11 | 0 |  |  | khai trong mã, chưa thấy trong nhật ký (`RULES_VERSION`) |

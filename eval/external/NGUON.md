# Dữ liệu bên ngoài phục vụ baseline đánh giá (F24 T023)

> **Quy tắc bắt buộc (AGENTS.md mục 5, ADR-0007)**: Dữ liệu mang giấy phép phi thương mại (`CC BY-NC*`) hoặc chưa cho phép phân phối lại **chỉ được lưu cục bộ trong `eval/external/`** để chạy đánh giá/baseline; **tuyệt đối không** đưa vào `backend/`, `web/` hay `data/`, và **không commit** các tệp dữ liệu gốc hay dữ liệu chứa số điện thoại thật lên Git (đã chặn bởi `eval/external/.gitignore` và kiểm tự động trong `backend/tests/test_eval_license_guard.py`).

## Danh mục nguồn tham chiếu cho baseline

| Bộ dữ liệu | Nguồn công bố | Giấy phép | Phạm vi sử dụng | Cách tải |
|---|---|---|---|---|
| **CrisisMMD** | Alam et al., ICWSM 2018 (QCRI) | CC BY-NC-SA 4.0 (phi thương mại) | Chỉ tham khảo phân loại mức độ khẩn cấp trong `eval/` | Tải trực tiếp từ cổng CrisisNLP về `eval/external/crisismmd/` |
| **HumAID** | Alam et al., ICWSM 2021 (QCRI) | CC BY-NC-SA 4.0 (phi thương mại) | Chỉ tham khảo kiểm tra chéo ngoài miền trong `eval/` | Tải trực tiếp từ cổng CrisisNLP về `eval/external/humaid/` |
| **CrisisBench** | Alam et al., ICWSM 2021 | CC BY-NC-SA 4.0 (phi thương mại) | Chỉ tham khảo trong `eval/` | Tải trực tiếp từ cổng CrisisNLP về `eval/external/crisisbench/` |
| **MEDIC** | Alam et al., WACV 2023 | CC BY-NC-SA 4.0 (phi thương mại) | Chỉ tham khảo trong `eval/` | Tải trực tiếp từ cổng CrisisNLP về `eval/external/medic/` |

## Lưu ý cho baseline tiếng Việt (B3 — `phobert-base`)
- Chỉ dùng `vinai/phobert-base` (**MIT**) hoặc `vinai/phobert-large` (**MIT**) chạy trong môi trường ảo tách biệt phục vụ đánh giá.
- **KHÔNG** dùng `vinai/phobert-base-v2` (AGPL-3.0, bị cấm theo ADR-0007).
- Bộ dữ liệu mạng xã hội tiếng Việt có chứa số điện thoại thật hoặc giấy phép chưa rõ **không được** đưa vào repo.

# eval/: bộ ca đánh giá pipeline tiếp nhận

Mỗi ca là một tin kêu cứu **tổng hợp** kèm kỳ vọng. Kỳ vọng gồm mức ưu tiên, nhóm dễ tổn thương, loại nguy hiểm, mã xã mới, độ phân giải vị trí, cờ "mất liên lạc", "tin chia sẻ lại", "đã an toàn", và việc che số điện thoại. Vai trò của bộ ca: **tập phát triển: đã dùng để chỉnh quy tắc, không phải số giữ riêng.** Lần chạy đầu của 21 ca đầu tiên có 2 ca hỏng, và quy tắc được sửa (`e4bde1f`) trước khi bộ ca vào repo. Ca 22–71 là tin dò thử: mỗi ca từng ra kết quả sai rồi quy tắc được sửa theo, trừ các ca chốt chặn. Vì vậy kết quả trên bộ ca này chỉ cho biết lỗi đã sửa không tái phát, không phải số đo hiệu năng. Tập giữ riêng, do người không chỉnh quy tắc viết, là việc của F24 ở GĐ1. Vai trò từng tệp ca ghi ở `cases/manifest.yaml`.

| File | Vai trò |
|---|---|
| `cases/tiep-nhan.yaml` | 71 ca, tập phát triển; mỗi ca có `vars.text` và các khóa `expect_*`. Ca 22–43 là tin dò thử gõ trực tiếp ngày 10/12/2026: tiếng Anh, tọa độ độ-phút-giây, "đã an toàn nhưng...", lời kêu cứu kèm tên xã. Ca 44–71 thêm sau vòng rà soát an toàn cùng ngày (`ba615f3`..`26b8087`): đuối nước, nhà sập, bị cuốn, nước sâu, chữ gần giống "cứu" |
| `cases/manifest.yaml` | Bảng khai vai trò của từng tệp ca: `phat-trien`, `hieu-chuan` hoặc `giu-rieng`. Tệp không có dòng thì coi là `phat-trien` |
| `provider.py` | Chạy **toàn bộ** pipeline tiếp nhận cho một tin: trích xuất, vị trí, gộp, xếp mức. Mỗi ca chạy trong một trung tâm mới |
| `grade.py` | Chấm kết quả theo `expect_*`. Dùng chung cho promptfoo (`get_assert`) và pytest (`grade`) |
| `promptfooconfig.yaml` | So hai nhà cung cấp trên cùng bộ ca: chỉ quy tắc và Ollama cục bộ |

## Chạy

```bash
# CI và máy dev: chỉ quy tắc, không LLM (backend/tests/test_eval_cases.py)
cd backend && uv run pytest -q tests/test_eval_cases.py

# promptfoo, ở gốc repo (Ollama phải đang chạy nếu giữ provider ollama)
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@latest eval -c eval/promptfooconfig.yaml   # Windows
PROMPTFOO_PYTHON=backend/.venv/bin/python npx promptfoo@latest eval -c eval/promptfooconfig.yaml           # Linux/macOS
npx promptfoo@latest view
```

## Thêm ca

1. Viết tin bằng dữ liệu tổng hợp: SĐT chỉ dạng `0900000xxx`, tên dạng "chị H.". Hook `scan_pii.py` chặn mọi số khác.
2. Lấy mã xã kỳ vọng từ `vietnamadminunits` (mã **mới** sau 01/07/2025), không đoán.
3. Ghi kỳ vọng tối thiểu cần kiểm. Ví dụ `expect_not_priority: P1` cho tin chỉ xin nhu yếu phẩm, thay vì ép một mức cụ thể.
4. Chạy pytest ở trên. Một ca mới thất bại nghĩa là đã tìm được lỗi; sửa mã, **không sửa kỳ vọng cho khớp**, trừ khi kỳ vọng sai.

Dữ liệu CC BY-NC-SA (CrisisMMD, HumAID…) nếu dùng thì chỉ được nằm trong `eval/` (AGENTS.md mục 5).

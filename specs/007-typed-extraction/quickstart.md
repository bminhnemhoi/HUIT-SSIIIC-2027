# Hướng dẫn nhanh (Quickstart): kiểm chứng F07 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi lệnh lấy từ `AGENTS.md` mục 8. Mặc định hệ thống là OFFLINE, `CUUNAN_LLM_PROVIDER=none` (chỉ quy tắc). Trên Windows đặt
`PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt. Máy phát triển thiếu bộ nhớ: các bước 3–5 chạy trên laptop demo
(hoặc máy có cùng mô hình), không chạy trên máy phát triển.

## 1. Kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_extraction_service.py tests/test_llm_cache.py tests/test_llm_cache_s1.py tests/test_llm_providers.py tests/test_center_flow.py tests/test_api.py tests/test_models.py tests/policy
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong khối GĐ0: `test_llm_cannot_downgrade_life_case`, `test_cache_key_changes_with_prompt_or_schema`,
`test_truncated_cache_file_starts_empty_with_warning`, `test_s1_replay_all_cached_offline`, `test_cached_extract_under_100ms`,
`test_health_shows_pinned_model`, `test_cloud_payload_has_no_phone_digits` xanh; `test_s1_scenario_safety_bar` vẫn xanh.
CI không có Ollama: mọi kiểm thử dùng mô hình giả hoặc tệp `data/cache/llm_cache.json`.

## 2. Mốc chỉ quy tắc (trong `backend/`, T001)

```bash
uv run cuunan-replay --json               # phát lại S1, in chỉ số (chỉ quy tắc, không LLM)
```

Ghi `p1_recall`, `incident_p1_recall`, `extraction_sources` vào bảng R-07 của `research.md`. S1 là tập phát triển.

## 3. Làm nóng bộ đệm S1 trên laptop demo (T010, sau T007)

Kéo mô hình chính theo ADR-0006 về laptop demo (bản dự phòng nếu thiếu bộ nhớ), rồi trong `backend/`:

```bash
CUUNAN_OLLAMA_MODEL=gemma4:e4b uv run cuunan-replay --provider ollama    # phát lại với LLM cục bộ; mỗi tin live được ghi vào bộ đệm
```

Ghi tên mô hình, digest (từ danh sách mô hình của Ollama), số mục `llm_cache_entries` vào bảng R-04 của `research.md`. Vai A
rà tệp `data/cache/llm_cache.json` (chỉ dữ liệu tổng hợp) trước khi đưa vào kho.

## 4. Kiểm tra trước demo, rút mạng (T049)

```bash
CUUNAN_OLLAMA_MODEL=gemma4:e4b uv run cuunan-replay --provider ollama --json
```

Mong đợi: `extraction_sources` chỉ có `cached` với 77 tin [Mục tiêu]; `p1_recall` không thấp hơn mốc ở bước 2.

```bash
CUUNAN_LLM_PROVIDER=ollama CUUNAN_OLLAMA_MODEL=gemma4:e4b uv run cuunan-api    # API ở http://127.0.0.1:8000 (/docs, /health)
```

Mở `http://127.0.0.1:8000/health`: `mode` là `OFFLINE`, `llm_provider` là `ollama`, `llm_model` đúng mô hình đã làm nóng
(sau T009), `llm_cache_entries` khớp R-04. Lệch mô hình thì dừng và làm nóng lại, không trình diễn với bộ đệm sai.

Diễn tập 2 tin gõ trực tiếp (T020): gửi tin của AC-F07-09 qua form người dân của bàn trực (`web/`, `pnpm dev`); mong đợi
nhãn `live`, người già và nằm liệt, P1; ghi thời gian vào R-04 với nhãn Đã đo. Trong lúc mô hình trả lời, cả bàn trực đứng
(khóa kho sự vụ, xem R-08): ghi cả thời gian đứng, không phát lại S1 cùng lúc, và báo trưởng nhóm nếu quá lâu để chọn mô
hình nhỏ hơn. Nếu `/health` báo `llm_provider` là `none` thì bộ đệm không được hỏi và mọi tin ra `rules`: dừng, sửa cấu hình.

## 5. Bộ 21 ca bằng mô hình cục bộ (ở gốc repo, T019)

```bash
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml
```

Lệnh tải promptfoo qua mạng ở lần đầu: chạy khi còn mạng, trước buổi demo. Cột `ollama (cuc bo)` phải có 21/21 ca nhãn
`live` [Mục tiêu]; ghi kết quả vào `eval/results/2026-12-11-mo-hinh-cuc-bo.md` kèm câu "Số trên tập phát triển; không dùng
làm kết quả".

## 6. Kiểm cấu trúc spec (ở gốc repo)

```bash
PYTHONIOENCODING=utf-8 python tools/check_specs.py --strict specs/007-typed-extraction   # kiểm gói F07 như gói đầy đủ: mọi luật là lỗi
```

## Lần đo trực tiếp hai tin qua API ngày 30/12/2026 (bước 4 / T020)

Cách chạy: commit `476823ef`, máy phát triển Intel i7-11850H / 31,7 GB RAM / NVIDIA T1200 4 GB (Windows 11, chưa rút cáp mạng vật lý), máy chủ `uvicorn` cục bộ với `CUUNAN_MODE=OFFLINE`, `CUUNAN_LLM_PROVIDER=ollama`, `CUUNAN_OLLAMA_MODEL=qwen3:1.7b`, bộ đệm rỗng ở thư mục tạm. Gửi 2 tin qua `POST /api/messages` đồng thời chạy luồng đọc `GET /api/incidents` mỗi 50 ms để đo trực tiếp thời gian phản hồi bàn trực:

| Tin | Biên nhận (`POST`) | Xong toàn luồng | Mức / Trạng thái / Nguồn | Hàng đợi song song (`GET /api/incidents`) |
|---|---|---|---|---|
| AC-F07-09 (không dấu, teencode, huyện cũ) | 23,7 ms | 3.948,4 ms | `P1` / `TRIAGED` / `live` (`qwen3:1.7b`) | 55 lượt, trung vị 19,1 ms, tối đa 89,5 ms, 0 lỗi |
| Tin có dấu (trẻ sơ sinh trên mái) | 69,4 ms | 3.410,6 ms | `P1` / `TRIAGED` / `live` (`qwen3:1.7b`) | 47 lượt, trung vị 20,4 ms, tối đa 142,5 ms, 0 lỗi |

`/api/ledger/verify`: hợp lệ (`20` bản ghi); `/health` sau khi gửi: `llm_cache_entries: 2`. Diễn tập rút mạng vật lý trên laptop thi sân khấu vẫn giữ ở T020/T049.

# Hướng dẫn nhanh (Quickstart): kiểm chứng F11 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi lệnh lấy từ `AGENTS.md` mục 8. Không cần mạng, không cần mô hình ngôn ngữ (`CUUNAN_LLM_PROVIDER=none` là mặc định).
Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Cài và chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_triage.py tests/test_center_flow.py tests/test_api.py tests/test_eval_cases.py tests/policy
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các task GĐ0:

- `test_newborn_roof_night_is_p1_with_six_criteria`, `test_diacritics_do_not_change_urgency_or_category`,
  `test_high_urgency_without_life_rule_abstains`, `test_theta2_boundary_and_thresholds_logged`,
  `test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification` (trong `tests/test_triage.py`) và
  `test_meta_exposes_triage_thresholds` (trong `tests/test_api.py`), `test_high_urgency_message_goes_to_review` (trong
  `tests/test_center_flow.py`) đều xanh.
- Kiểm thử giữ sàn P1 khi xếp lại của F01 và F18 xanh (T009).
- `test_s1_scenario_safety_bar` vẫn xanh (recall P1 không đổi).

## 2. Phát lại S1 và đo trước, sau (trong `backend/`)

```bash
uv run cuunan-replay --json               # phát lại S1, in chỉ số (chỉ quy tắc, không LLM)
```

Ghi `p1_recall`, `incident_p1_recall`, `urgency_accuracy`, `abstained_rate` vào bảng R-07 của `research.md` (T001 trước khi
bật θ1, T017 sau khi bật). S1 là tập phát triển: số này để kiểm hồi quy, không trình bày như kết quả.

Đổi ngưỡng để thử (sau T015):

```bash
CUUNAN_TRIAGE_THETA1=60 uv run cuunan-replay --json
```

## 3. Xem trên bàn trực (tùy chọn)

```bash
uv run cuunan-api                         # API ở http://127.0.0.1:8000 (/docs, /health)
```

- `GET http://127.0.0.1:8000/api/meta`: có `urgency_weights`, `criteria_vi` và (sau T016) `triage_thresholds`,
  `triage_model_version`.
- `POST /api/messages` với thân `{"text": "nuoc dang len nhanh, nha 12 nguoi co 4 dua nho o thon My Xuan xa Hoa Thinh huyen Tay Hoa", "channel": "web"}`
  rồi `GET /api/incidents`: sau T015 sự vụ có `priority = CHO_NGUOI_DUYET`, `state = REVIEW`, lý do có "xem xét P1".
- Web (trong `web/`, cần API đang chạy): `pnpm install && pnpm dev`, mở http://localhost:3000.

## 4. Bộ ca promptfoo (ở gốc repo)

```bash
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@latest eval -c eval/promptfooconfig.yaml
```

GĐ1 thêm `eval/cases/ly-do.yaml` cho bước viết lý do (T020).

## 5. Kiểm cấu trúc spec (ở gốc repo)

```bash
python tools/check_specs.py --strict specs/011-triage-scoring
```

Mong đợi: 0 LỖI.

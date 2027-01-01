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
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml
```

GĐ1 thêm `eval/cases/ly-do.yaml` cho bước viết lý do (T020).

## 5. Kiểm cấu trúc spec (ở gốc repo)

```bash
python tools/check_specs.py --strict specs/011-triage-scoring
```

Mong đợi: 0 LỖI.

## Lần chạy kiểm chứng ngày 11/12/2026 (T037)

Cách chạy: nhánh `feat/f01-regression-locks` ở commit `b3096ef` (PR #91, chưa gộp; xếp chồng trên nhánh tích hợp), `CUUNAN_MODE=OFFLINE`, `UV_OFFLINE=1`, mọi yêu cầu HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9`. Không rút cáp mạng thật. Thư mục trạng thái là thư mục tạm.

| Bước | Kết quả |
|---|---|
| 1 | Bộ lệnh đầu: 316 đạt, 7 xfail. Đã xanh: `test_newborn_roof_night_is_p1_with_six_criteria`, `test_diacritics_do_not_change_urgency_or_category` (T005, `f199c78`: bốn cặp có dấu và không dấu trùng U, mức và luật trúng), `test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification`, `test_retriage_never_lowers_system_p1`, `test_system_retriage_cannot_downgrade_p1` (T009), `test_s1_scenario_safety_bar`. **Chưa có trên nhánh này**: `test_high_urgency_without_life_rule_abstains`, `test_theta2_boundary_and_thresholds_logged`, `test_meta_exposes_triage_thresholds`, `test_high_urgency_message_goes_to_review`. Bốn kiểm thử này thuộc khối θ1, θ2 (T011–T016), nằm ở nhánh `feat/luan-f11-theta` (PR #56), chưa gộp. Toàn bộ: 1.654 đạt, 0 hỏng; ruff sạch; pyright `src` 0 lỗi |
| 2 | Phát lại S1, trước θ1: `p1_recall` 1,0; `incident_p1_recall` 1,0; `urgency_accuracy` 0,519; `abstained_rate` 0,143 (77 tin, 59 sự vụ). Dòng "Sau θ1" của R-07 (T017) chờ PR #56 |
| 5 | `check_specs --strict` không lỗi |

Còn mở: khối θ1, θ2 (T011–T017) chờ PR #56; khai báo AI (T036).

## Lần chạy kiểm chứng ngày 23/12/2026 (T037)

Mã ở commit `6815f6e` (đã có khối θ1, θ2), `CUUNAN_MODE=OFFLINE`, chỉ quy tắc, trên máy phát triển (không rút cáp mạng).

| Bước | Kết quả |
|---|---|
| 1 | Bộ lệnh đầu của F06 và F11 chạy chung: 921 đạt, 4 xfail, 0 hỏng |
| 2 | Phát lại S1: `p1_recall` 1,0; `incident_p1_recall` 1,0; `urgency_accuracy` 0,545; `abstained_rate` 0,169 |
| 3 | `/api/meta` có `triage_thresholds` (65, 40) và `triage_model_version` `mcda-v10`; tin 12 người ra `CHO_NGUOI_DUYET`, `REVIEW`, lý do có "xem xét P1" |
| 5 | `check_specs --strict` không lỗi |

## Lần chạy bộ ca lý do bằng mô hình cục bộ ngày 30/12/2026 (T020)

Cách chạy: commit `476823ef`, máy phát triển Intel i7-11850H / 31,7 GB RAM / NVIDIA T1200 4 GB (Windows 11, Node `v24.14.1`), Ollama cục bộ `qwen3:1.7b`, `CUUNAN_LLM_CACHE_PATH` đặt ra tệp tạm.

| Bước | Kết quả |
|---|---|
| 4 (`eval/rationale.yaml`) | `npx promptfoo@0.126.0 eval -c eval/rationale.yaml -j 1 --no-cache`: 10/10 đạt (5 quy tắc + 5 Ollama), mã thoát `0`, 31 giây (2,0–5,8 giây/ca, không quá hạn 5 giây). Ca `01` (P1 trẻ sơ sinh mắc kẹt nước dâng) ra nhãn `live` với `qwen3:1.7b` (trích mã bằng chứng hợp lệ `ev-9f37899193`, giữ nguyên P1 và U = 79,1); ca `02`–`05` chạy 2,0–2,6 giây và được cổng `gate_rationale` rơi về mẫu `rules` an toàn khi đầu ra mô hình chưa đạt bộ kiểm |

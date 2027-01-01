# Quickstart: kiểm chứng F24 — Bộ khung đánh giá

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Lệnh lấy từ `AGENTS.md` mục 8 và `eval/README.md`. Trên Windows đặt `PYTHONIOENCODING=utf-8` cho lệnh in tiếng Việt.
Phần GĐ0 phải chạy được khi đã rút mạng (trừ bước 2 lần đầu, cần mạng để `npx` tải promptfoo). Phiên bản
ghim là `promptfoo@0.127.0`, cùng số với CI: `@latest` buộc `npx` tra registry mỗi lần chạy nên có thể hỏng khi rút
mạng; T045 kiểm điều này trên máy demo.

## GĐ0 (trước 16:00 11/12/2026)

### 1. Bộ ca bằng quy tắc, không mạng, không mô hình (cổng chặn của CI)

Trước khi làm các việc GĐ0 chỉ có `tests/test_eval_cases.py`; `tests/test_eval_grade.py` có sau T001.

```bash
cd backend
uv run pytest -q tests/test_eval_cases.py tests/test_eval_grade.py
```

Mong đợi: mọi ca của `eval/cases/tiep-nhan.yaml` đạt (≥ 20 ca, AC-F24-01); kiểm thử đột biến của bộ chấm đạt (AC-F24-05,
AC-F24-06); `test_rules_pipeline_offline_no_network` đạt (AC-F24-07); ca của `eval/cases/loi-da-biet.yaml` hiện là
`xfailed` cho tới khi F01, F08, F11 sửa xong (AC-F24-08 … AC-F24-10); `test_case_files_declare_role` và
`test_dev_set_not_called_held_out` đạt (AC-F24-11). Một ca `XPASS` nghĩa là lỗi đã được sửa: gỡ dấu `known_defect`.

### 2. Lệnh đánh giá bộ ca (chạy tay trên máy demo)

```bash
# ở gốc repo; Ollama phải đang chạy nếu giữ provider ollama
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml   # Windows
PROMPTFOO_PYTHON=backend/.venv/bin/python npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml           # Linux/macOS
echo $?
```

Mong đợi: cột `quy-tac` đạt hết; cột `ollama` đạt hoặc hỏng với lý do rõ; nếu Ollama tắt, mọi ca của cột `ollama` không
có sẵn trong bộ đệm hỏng với lý do `AG7: kết quả là rules…` (AC-F24-06) và mã thoát khác 0; ca trùng bộ đệm mang nhãn
`cached` và được đếm riêng. Ghi số ca, mã thoát, phiên bản promptfoo vào mục
"Biên bản chạy" của `eval/README.md` (T005).

### 3. Phát lại S1 (đối chứng, chỉ quy tắc)

```bash
cd backend
uv run cuunan-replay --json
```

Mong đợi: in chỉ số S1 kèm `ledger_valid: true`. Đây là số trên tập phát triển: không đưa lên slide như kết quả (AG8).

### 4. Linter của gói spec

```bash
PYTHONIOENCODING=utf-8 python tools/check_specs.py --strict specs/024-eval-harness
```

Mong đợi: `0 lỗi`.

## GĐ1 (13/12/2026 → 07/01/2027, lệnh dự kiến, có sau các việc tương ứng)

```bash
cd backend
uv run pytest -q tests/test_eval_frozen.py tests/test_eval_stats.py tests/test_eval_license_guard.py \
  tests/test_eval_metrics.py tests/test_eval_human_baseline.py tests/test_eval_e2e.py tests/test_eval_baselines.py
uv run python ../eval/freeze.py --check                                   # sau T021
uv run cuunan-replay --json > ../eval/results/replay.json                 # đầu ra bộ chấm của F04
uv run python ../eval/metrics.py --mode ket-qua --replay ../eval/results/replay.json --seed 2026 --out ../eval/results/ketqua   # sau T027
uv run python ../eval/e2e_runner.py --runs 5 --provider ollama --out ../eval/results/pass5                                     # sau T038
```

Mong đợi: `freeze.py --check` mã thoát 0; `metrics.py` in bảng với nhóm an toàn đứng đầu và khoảng tin cậy 95%, mã thoát
0 khi không có ca thật bị hạ vì nghi giả; chạy lại cùng `--seed` cho tệp giống hệt; `e2e_runner.py` in pass^5, pass^1, số
lượt bị loại và số vi phạm.

## Biên bản chạy

| Ngày | Máy | Lệnh | Kết quả | Người chạy (vai) |
|---|---|---|---|---|
| 30/12/2026 | Intel i7-11850H, 31,7 GB RAM, NVIDIA T1200 4 GB, Windows 11 (Node `v24.14.1`, commit `476823ef`; máy phát triển, chưa rút cáp mạng) | T005: `npx promptfoo@0.126.0 eval -c eval/promptfooconfig.ci.yaml --no-cache` (`quy-tac`) + thử làm hỏng ca `01`; T039: `eval/e2e_runner.py --provider ollama --runs 5 --out eval/results/2026-12-30-pass5` (`qwen3:1.7b`, `OFFLINE`) | T005: 119/119 đạt mã thoát `0`, ca làm hỏng tạm mã thoát `100` (hoàn nguyên sạch). T039: `pass^5 = 10/10`, `pass^1 = 10/10`, `0/50` lượt bị loại, `0` vi phạm, `80/80` lượt `live` (tập phát triển) | Vai C/E (Luân) |
| — | Laptop demo (đã rút mạng) | Toàn bộ mục GĐ0 (bước 1–4) | Chưa chạy (T045) | Vai E |

# Hướng dẫn kiểm nhanh (Quickstart): F09 — Gộp trùng và gộp cụm sự vụ

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md)

Mọi bước chạy OFFLINE, không cần mạng và không cần mô hình ngôn ngữ (GĐ0 chỉ dùng quy tắc). Trên Windows, đặt
`PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Cài và kiểm tĩnh (trong `backend/`)

```bash
uv sync
uv run ruff check --fix . && uv run ruff format .
uv run pyright src
```

Kỳ vọng: ruff sạch, pyright 0 lỗi.

## 2. Kiểm thử theo story (trong `backend/`)

```bash
# US1, US2, US3, US4: bộ gộp và luồng tiếp nhận
uv run pytest -q tests/test_dedup.py tests/test_center_flow.py
# US2: chặn hồi quy chỉ số gộp trên S1
uv run pytest -q tests/test_replay.py
# US5: tách cụm ở lõi và phân quyền ở API
uv run pytest -q tests/test_center_flow.py tests/test_api.py
# Hợp đồng mới
uv run pytest -q tests/test_models.py
# Toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run pytest -q
```

Kỳ vọng sau khối GĐ0: mọi kiểm thử xanh. Riêng kiểm thử giữ P1 khi gộp (AC-F09-07) có thể đang đánh dấu chờ bản
sửa giữ sàn P1 khi xếp lại của F01 (`specs/001-domain-state-machine/tasks.md` T022, T023), và sẽ xanh khi bản sửa
đó vào nhánh chung.

## 3. Phát lại S1 và đọc chỉ số gộp (trong `backend/`)

```bash
uv run cuunan-replay --json
```

Đọc khóa `dedup_pairwise` (precision, recall, F1), `duplicate_handling` (tin trùng đã gộp, đã gắn cờ, trôi mất), `incidents_system` và `incidents_gold`. Mức trước khi sửa là
precision 0,958, recall 0,59, F1 0,73 (research.md). Sau GĐ0, precision không được thấp hơn 0,958.

## 4. Thử lệnh tách bằng ba danh tính (trong `backend/`)

```bash
CUUNAN_MODE=OFFLINE uv run cuunan-api
```

Ở cửa sổ khác, sau khi phát lại hoặc gửi hai tin cùng hộ, lấy một sự vụ có từ hai tin trở lên ở
`http://127.0.0.1:8000/docs` rồi gọi:

```bash
# Cán bộ trực: 200, có sự vụ mới và mã phiếu mới
curl -s -X POST http://127.0.0.1:8000/api/incidents/<incident_id>/split \
  -H "Content-Type: application/json" -H "X-Actor-Id: truc-01" -H "X-Actor-Role: truc_xa" \
  -d '{"report_id": "<report_id>", "reason": "Gọi lại: khác hộ"}'
# Gọi lại đúng lệnh trên: 409 vì tin không còn ở sự vụ đó
# Đội trưởng: 403
curl -s -X POST http://127.0.0.1:8000/api/incidents/<incident_id>/split \
  -H "Content-Type: application/json" -H "X-Actor-Id: doi-01" -H "X-Actor-Role: doi_truong" \
  -d '{"report_id": "<report_id>", "reason": "thử"}'
# Không danh tính: 401
curl -s -X POST http://127.0.0.1:8000/api/incidents/<incident_id>/split \
  -H "Content-Type: application/json" -d '{"report_id": "<report_id>", "reason": "thử"}'
```

Mở `GET /api/incidents/<incident_id>`: khóa `ledger` có một bản ghi `SPLIT`, các bản ghi `MERGE` cũ vẫn còn.

## 5. Bàn trực (trong `web/`, cần API đang chạy)

```bash
pnpm install && pnpm dev
pnpm lint && pnpm typecheck
pnpm test:e2e
```

Kiểm bằng mắt: hàng đợi có nhãn "có thể trùng" kèm mã phiếu của sự vụ kia; chi tiết sự vụ có nút "Tách khỏi sự
vụ" ở từng tin trong mục "Tin đã gộp".

## 6. Kiểm cấu trúc spec (ở gốc repo)

```bash
PYTHONIOENCODING=utf-8 python tools/check_specs.py --strict specs/009-dedup-clustering
```

Kỳ vọng: 0 lỗi.

## 7. GĐ1: bộ ca promptfoo cho phân xử cặp biên (ở gốc repo)

```bash
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/dedup-pairs.yaml
```

Thêm `--filter-providers gia-lap` để chỉ kiểm cổng cấu trúc và trích dẫn, không cần Ollama. Lượt `ollama` chấm mô hình trên
máy: gộp nhầm hai hộ là hỏng, giữ cờ là đạt. Trên Linux/macOS, `PROMPTFOO_PYTHON` là `backend/.venv/bin/python`.

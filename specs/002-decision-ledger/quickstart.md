# Quickstart: kiểm chứng F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md)

Mọi lệnh chạy OFFLINE: tắt Wi-Fi trước khi chạy để chứng minh AG7. Lệnh viết cho Git Bash trên Windows; trên
Linux và macOS thì bỏ `PYTHONIOENCODING=utf-8`. Mỗi bước ghi rõ nó chạy được **ngay** (mã ở commit `f79e2cc`)
hay cần việc nào trong `tasks.md`.

## 0. Chuẩn bị

```bash
cd backend
uv sync                      # một lần, khi còn mạng
export PYTHONIOENCODING=utf-8
```

## 1. Kiểm thử nhật ký (GĐ0)

```bash
uv run pytest -q tests/test_ledger.py tests/test_state_machine.py tests/test_center_flow.py   # ngay
uv run pytest -q tests/test_ledger_store.py tests/test_ledger_decisions.py \
  tests/test_ledger_redaction.py tests/test_ledger_clock.py                               # sau T010, T020–T022
```

Mong đợi: tất cả xanh. Các kiểm thử mới phải **đỏ** trước khi làm việc cài đặt tương ứng (CC-11).

## 2. Phát lại S1 và xem chuỗi (ngay)

```bash
uv run cuunan-replay --json | python -c "import json,sys; d=json.load(sys.stdin); print(d['ledger_entries'], d['ledger_valid'])"
```

Mong đợi: vài trăm bản ghi và `True`. Sau T038 (GĐ1), kết quả có thêm `ledger_violations`.

## 3. Trình diễn phát hiện sửa ở số thứ tự 50

Bước này chạy được ngay, phát hiện khi nạp lại. Sau T015, phép kiểm phát hiện được mà không cần khởi động lại.

```bash
export CUUNAN_PERSIST_LEDGER=true
uv run cuunan-replay --json > /dev/null          # ghi .state/ledger.jsonl

# Giả lập người sửa thẳng vào kho: đổi actor_id của bản ghi seq 50.
uv run python - <<'PY'
import json, pathlib
p = pathlib.Path(".state/ledger.jsonl")
lines = p.read_text(encoding="utf-8").splitlines()
e = json.loads(lines[50]); e["actor_id"] = "sua-trai-phep"
lines[50] = json.dumps(e, ensure_ascii=False)
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY

uv run python -c "from pathlib import Path; from cuunan.ledger import DecisionLedger; DecisionLedger(Path('.state/ledger.jsonl'))"
```

Mong đợi: `LedgerIntegrityError: chuỗi băm đứt tại dòng 50 (…)`. Sau T015, thông báo nói "số thứ tự 50" và lỗi
mang `broken_seq=50`.

Với kho SQLite (sau T016): `UPDATE decision_log …` hoặc `DELETE FROM decision_log …` bị từ chối với thông báo
"chỉ ghi thêm". Muốn trình diễn phát hiện thì phải `DROP TRIGGER decision_log_no_update` trước khi sửa.

## 4. API và bàn trực

```bash
uv run cuunan-api &                                   # http://127.0.0.1:8000
curl -s http://127.0.0.1:8000/api/ledger/verify       # ngay: {"valid": true, "entries": …, "head": "…"}
curl -s "http://127.0.0.1:8000/api/ledger?limit=5"    # ngay: 5 bản ghi cuối
```

Trên bàn trực (`web/`, `pnpm dev`), mục **Báo cáo → Nhật ký quyết định**:

- bấm "Kiểm tra chuỗi băm" thì đầu chuỗi hiện ra;
- thanh trạng thái hiện "Nhật ký hợp lệ";
- sau bước 3 (khi T015 đã xong), thanh trạng thái chuyển sang "Nhật ký: chuỗi băm lỗi".

## 5. Kiểm che dữ liệu cá nhân và người duyệt (sau T024–T027)

```bash
uv run pytest -q tests/test_ledger_decisions.py tests/test_ledger_redaction.py tests/test_ledger_clock.py
```

Mong đợi: lý do "goi lai 0900 000 123 gap ba Lan …" vào nhật ký thành "goi lai [SĐT] gap ba [TÊN] …". Bản ghi
`PLAN:DA_DUYET` có `approver_id` và `inputs_hash` trùng bản ghi `PLAN:DE_XUAT`. Bản ghi `SET_LOCATION` không có
`lat`, `lon`. Bản ghi `POLICY:*` mang giờ kịch bản ngày 19/11/2025.

## 6. Đo thời gian ghi (sau T011)

```bash
uv run pytest -q -m perf tests/test_ledger_perf.py -s
```

Ghi trung vị và p95 vào bảng dưới, kèm cấu hình máy. Chưa đo thì giữ nhãn [Mục tiêu].

| Kho | Chế độ đồng bộ | Trung vị | p95 | Máy |
|---|---|---|---|---|
| SQLite | NORMAL | chưa đo (mốc ≤ 5 ms [Mục tiêu]) | chưa đo | laptop demo |
| SQLite | FULL | chưa đo | chưa đo | laptop demo |

## 7. Làm mới chuỗi giữa hai buổi demo

Không xóa nhật ký. Khi máy chủ đang chạy, dùng nút "Làm mới dữ liệu demo" trên bàn trực hoặc lệnh dưới (có từ
PR #46, luật POL-011, `data-model.md` mục 3.1). Lệnh cất chuỗi cũ vào `.state/ledger-archive/` và mở chuỗi mới
bằng `LEDGER:CHUOI_MOI`:

```bash
curl -s -X POST -H "X-Actor-Id: cb-chihuy-01" -H "X-Actor-Role: chi_huy" \
  http://127.0.0.1:8000/api/demo/reset                     # vai khác nhận 403; tệp đang bị mở thì 409
```

Không chuyển tay tệp nhật ký khi máy chủ đang chạy: chuỗi trong bộ nhớ vẫn ghi tiếp vào đường dẫn cũ với số thứ
tự cũ, nên lần khởi động sau báo chuỗi đứt.

Nếu máy chủ từ chối khởi động vì chuỗi đứt (FR-005), thông báo nêu số thứ tự đứt. Khi máy chủ đã dừng, lưu trữ
tệp bằng tay để giữ bằng chứng, rồi khởi động lại:

```bash
mkdir -p .state/luu-tru
mv .state/ledger.jsonl ".state/luu-tru/ledger-$(date +%Y%m%d-%H%M).jsonl"     # GĐ0 khi dùng JSONL
mv .state/ledger.sqlite3 ".state/luu-tru/ledger-$(date +%Y%m%d-%H%M).sqlite3"  # sau T016
```

## 8. GĐ1: xuất và kiểm chứng độc lập (sau T035, T036)

```bash
curl -s -H "X-Actor-Id: cb-chihuy-01" -H "X-Actor-Role: chi_huy" \
  "http://127.0.0.1:8000/api/ledger/export?audience=ben_ngoai" -o nhat-ky.jsonl
python ../tools/verify_ledger.py nhat-ky.jsonl                 # không cần backend/.venv
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Actor-Id: cb-truc-01" -H "X-Actor-Role: truc_xa" \
  "http://127.0.0.1:8000/api/ledger/export?audience=ben_ngoai"  # mong đợi 403
```

Mong đợi:

- công cụ in `hợp lệ · N bản ghi · đầu chuỗi …`, với đầu chuỗi trùng chip đầu chuỗi trên bàn trực;
- sửa một ký tự ở bản ghi `seq` 120 thì công cụ in `chuỗi đứt tại seq 120`;
- `--anchor` với neo in trên báo cáo nhanh cho kết quả `ok`.

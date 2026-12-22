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

Từ T016 kho mặc định là `.state/ledger.sqlite3` (bảng `decision_log`, cột `entry_json` là bản ghi đã băm), nên
bước này sửa trong SQLite. Tệp `.state/ledger.jsonl` cũ chỉ còn được đọc một lần để chuyển sang kho mới.

```bash
export CUUNAN_PERSIST_LEDGER=true
uv run cuunan-replay --json > /dev/null          # ghi .state/ledger.sqlite3

# Giả lập người sửa thẳng vào kho: đổi actor_id của bản ghi seq 50.
uv run python - <<'PY'
import json, sqlite3
c = sqlite3.connect(".state/ledger.sqlite3")
e = json.loads(c.execute("SELECT entry_json FROM decision_log WHERE seq = 50").fetchone()[0])
e["actor_id"] = "sua-trai-phep"
sua = json.dumps(e, ensure_ascii=False)
try:
    c.execute("UPDATE decision_log SET entry_json = ? WHERE seq = 50", (sua,))
except sqlite3.DatabaseError as exc:
    print("bị chặn:", exc)
c.execute("DROP TRIGGER decision_log_no_update")   # kẻ sửa phải gỡ trigger trước
c.execute("UPDATE decision_log SET entry_json = ? WHERE seq = 50", (sua,))
c.commit()
PY

uv run python -c "from pathlib import Path; from cuunan.ledger import DecisionLedger; DecisionLedger(Path('.state/ledger.sqlite3'))"
```

Mong đợi: lần sửa đầu in `bị chặn: decision_log là chỉ ghi thêm: không được sửa`; `DELETE FROM decision_log …`
cũng bị từ chối. Lệnh cuối báo `LedgerIntegrityError: chuỗi băm đứt tại số thứ tự 50 (…)`; lỗi mang `seq=50` và
`reason`.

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
| SQLite | NORMAL | 0,096 ms [Đã đo: 11/12/2026, 1.000 lần ghi] (mốc ≤ 5 ms [Mục tiêu]) | 0,172 ms | laptop dev, Intel Core i5-12450HX, 16 GB RAM, SSD, Windows 11 |
| JSONL (kho cũ, để so) | — | 0,183 ms [Đã đo: cùng lần] | 0,314 ms | như trên |
| SQLite | FULL | 0,876 ms [Đã đo: 22/12/2026, 1.000 lần ghi, laptop dev như trên] (mốc ≤ 5 ms [Mục tiêu]) | 1,432 ms | laptop dev như trên; laptop demo chưa đo |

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

## Lần chạy kiểm chứng ngày 11/12/2026 (T048, T050)

Cách chạy: nhánh `feat/f01-regression-locks` ở commit `b4f1d3f` (PR #91, chưa gộp; xếp chồng trên nhánh tích hợp), `CUUNAN_MODE=OFFLINE`, `UV_OFFLINE=1`, mọi yêu cầu HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9` (chỉ chừa `127.0.0.1`, `localhost`). Không rút cáp mạng thật: AG7 trên laptop demo vẫn cần thử tắt Wi-Fi một lần trước Vòng Loại. Thư mục trạng thái là thư mục tạm, không đụng `backend/.state` hay `.env`.

| Mục | Kết quả |
|---|---|
| 1 | `test_ledger.py`, `test_state_machine.py`, `test_center_flow.py`: 287 đạt, 2 xfail (chờ F09). `test_ledger_store.py`, `test_ledger_decisions.py`, `test_ledger_redaction.py`: 62 đạt, 11 bỏ qua (ca Postgres, cần CSDL thí điểm; đã chạy 73/73 trên Postgres thật ở job CI `pilot-db`). `test_ledger_clock.py` **chưa có** (T022 chờ Vai A chọn cách làm T029) |
| 2 | `568 True`; `ledger_violations` = 0 |
| 3 | Bản mới ở trên: UPDATE và DELETE bị trigger chặn; sau khi gỡ trigger, nạp lại báo `chuỗi băm đứt tại số thứ tự 50 (OUTBOX: nội dung khác băm)`. Bản cũ của mục này (JSONL, `broken_seq`) không còn khớp mã |
| 4 | `/api/ledger/verify` 200 `valid: true`; `/api/ledger?limit=5` 200. Phần giao diện chưa thử (cần Vai D) |
| 5 | Xem mục 1; phần đồng hồ chưa có kiểm thử riêng, nhưng mọi bản ghi `POLICY:*` của lần chạy mục 8 mang giờ kịch bản 21/11/2025 |
| 6 | Đã ghi vào bảng trên |
| 7 | `/api/demo/reset`: `truc_xa` 403; `chi_huy` 200; chuỗi mới có đúng một bản ghi `LEDGER:CHUOI_MOI`, `valid: true`; chuỗi cũ nằm ở `ledger-archive/` (cả `.sqlite3` và `.jsonl`) |
| 8 | Phát lại S1 qua API, đề xuất 23 lệnh, chỉ huy duyệt, một đội nhận: `valid: true`, 642 bản ghi. Xuất `audience=ben_ngoai`: `chi_huy` 200, `truc_xa` 403. `python -I tools/verify_ledger.py` in `hợp lệ · 651 bản ghi · đầu chuỗi 26ca0ed1…`, trùng `hash` của dòng cuối trong tệp (đầu chuỗi trên API đi tiếp vì lần xuất tự ghi một bản ghi). Sửa một ký tự ở `seq` 120: `chuỗi đứt tại seq 120 (hash_mismatch)`, mã thoát 1. `--anchor 325:4f553abd…` hợp lệ; `GET /api/ledger/anchor?seq=325&hash=…` trả `status: ok` |

Còn mở: mục 4 và mục 8 phần giao diện (T034, T037, Vai D); mục 5 phần đồng hồ (T022, T029); SQLite `FULL` chưa đo.

## Lần chạy kiểm chứng ngày 22/12/2026 (T048, T050, T017)

Cách chạy: nhánh tích hợp `feat/khung-du-an` ở commit `887e007`, các điều kiện khác như lần 11/12 (`CUUNAN_MODE=OFFLINE`,
`UV_OFFLINE=1`, HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9`, thư mục trạng thái tạm). Vẫn **không** tắt mạng thật,
nên chưa đủ điều kiện "khi tắt mạng" của T048, T050: còn một lần chạy tắt Wi-Fi trên laptop demo. Người chạy: Claude,
Minh chưa rà.

| Mục | Kết quả |
|---|---|
| 1 | `test_ledger.py`, `test_state_machine.py`, `test_center_flow.py`: 323 đạt, 1 xfail. `test_ledger_store.py`, `test_ledger_decisions.py`, `test_ledger_redaction.py`, `test_ledger_clock.py`: 66 đạt, 14 bỏ qua (ca Postgres; cùng ngày chạy trên CSDL dựng từ ảnh `infra/db`: bộ thí điểm như job `pilot-db` 92 đạt). `test_ledger_clock.py` đã có |
| 2 | `654 True`; `ledger_violations` = 0 |
| 3 | UPDATE bị chặn (`decision_log là chỉ ghi thêm: không được sửa`), DELETE bị chặn (`… không được xóa`). Sau khi gỡ trigger và sửa, nạp lại báo `chuỗi băm đứt tại số thứ tự 50 (EXTRACT: nội dung khác băm)` |
| 4 | `/api/ledger/verify` 200 `valid: true`; `/api/ledger?limit=5` 200. Phần giao diện chưa thử (Vai D) |
| 5 | Xem mục 1 |
| 6 | Đã ghi vào bảng trên, gồm SQLite `FULL` lần đầu |
| 7 | `/api/demo/reset`: `truc_xa` 403; `chi_huy` 200; chuỗi mới có đúng một bản ghi `LEDGER:CHUOI_MOI`, `valid: true`; chuỗi cũ ở `ledger-archive/` (cả `.sqlite3` và `.jsonl`) |
| 8 | Phát lại S1 qua API (77/77 tin), đề xuất 20 lệnh, chỉ huy duyệt (200): `valid: true`, 754 bản ghi. Xuất `audience=ben_ngoai`: `chi_huy` 200, `truc_xa` 403. `python -I tools/verify_ledger.py` in `hợp lệ · 754 bản ghi`; sửa một ký tự ở `seq` 120: `chuỗi đứt tại seq 120 (hash_mismatch)`, mã thoát 1. Lần phát lại thứ hai: `--anchor 324:5f8eb24c…` mã thoát 0, neo sai một ký tự in `nhật ký không khớp neo #324 (mismatch)`, mã thoát 1; `GET /api/ledger/anchor` trả `ok` và `mismatch` tương ứng |

Còn mở: một lần chạy tắt mạng thật trên laptop demo (T048, T050; AG7); mục 4 và 8 phần giao diện (Vai D); SQLite
`FULL` trên laptop demo.

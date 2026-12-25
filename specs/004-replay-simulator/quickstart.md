# Quickstart: kiểm chứng F04 ở chế độ OFFLINE

**Tính năng**: F04 — Trình phát lại kịch bản thảm họa | **Ngày**: 2026-12-10

Lệnh lấy từ `AGENTS.md` mục 8. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy script in tiếng Việt. Giữ
`CUUNAN_PERSIST_LEDGER` ở mặc định (tắt) để khởi động lại máy chủ cho ra phiên sạch (xem `research.md` R4).

## 0. Chuẩn bị (một lần, khi còn mạng)

```bash
cd backend
uv sync
```

Nếu demo dùng mô hình cục bộ: làm nóng bộ đệm khi còn mạng hoặc khi Ollama đã có mô hình:

```bash
uv run cuunan-replay --provider ollama
```

Mong đợi: lệnh chạy hết S1; `llm_cache_entries` tăng; `extraction_sources` có `live` ở lần đầu, `cached` ở lần sau.

## 1. Rút mạng, rồi kiểm dữ liệu kịch bản (gốc repo)

```bash
python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
```

Mong đợi: "Kết quả kiểm tra: ĐẠT (0 lỗi, phân bố đạt)", mã thoát 0 (đã chạy lại ngày 10/12/2026).

## 2. Kiểm thử và thanh an toàn (trong `backend/`)

```bash
uv run pytest -q
uv run cuunan-replay --json
```

Mong đợi:

- `pytest` xanh, gồm `backend/tests/test_replay.py::test_s1_scenario_safety_bar`; sau GĐ0 có thêm
  `backend/tests/test_replay_runner.py` và `backend/tests/test_scenario_files.py`;
  `test_s1_replay_has_no_system_p1_downgrade` có thể báo `xfail` cho tới khi F11 sửa lỗi xếp lại.
- `cuunan-replay --json`: `messages` = 77, `replay_errors` rỗng, `ledger_valid` = `true`, mã thoát 0; sau T019 có
  `dataset_role` = `phat_trien`, `label_review_status` = `CHUA_RA_SOAT` và câu `warning`.

## 3. Phát theo nhịp qua bàn trực (đo độ trễ ở 60x)

```bash
uv run cuunan-api
```

Ở cửa sổ khác (web, cần API đang chạy):

```bash
cd web
pnpm dev
```

Mở `http://localhost:3000`, vào màn Diễn tập, chọn 60x, bấm bắt đầu. Hoặc gọi API trực tiếp (10 tin đầu, khoảng 5,5
phút ở 60x):

```bash
curl -s -X POST http://127.0.0.1:8000/api/replay/start -H "Content-Type: application/json" -d "{\"speed\": 60, \"limit\": 10}"
curl -s http://127.0.0.1:8000/api/replay
```

Mong đợi:

- Tin hiện trên bàn trực với kênh "Phát lại" (sau T010), giờ theo đêm 19/11/2025.
- Sau T011: `max_lag_s` ≤ 1 `[Mục tiêu]`. Ghi số đo vào bảng dưới với nhãn `[Đã đo: ngày, máy]` (T051).
- Bấm bắt đầu lần hai: lời từ chối "đang phát lại một kịch bản khác"; sau khi phát xong, bấm lại: lời từ chối "Kho đã
  có dữ liệu, phát lại sẽ làm đồng hồ lùi. Khởi động lại máy chủ để diễn tập sạch" (sau T014, T015).

## 4. Ba lần liên tiếp (điều kiện qua GĐ0)

Lặp mục 3 ba lần, mỗi lần dừng `cuunan-api` rồi chạy lại, máy vẫn rút mạng. Mỗi lần: `errors` rỗng, số tin bằng
`total`, nhãn chế độ `OFFLINE` hiển thị trên bàn trực.

| Lần | Ngày, máy | Tốc độ | Tin tiêm | Lỗi | `max_lag_s` |
|---|---|---|---|---|---|
| 1 | (điền khi chạy T051) | 60x | | | |
| 2 | | 60x | | | |
| 3 | | 60x | | | |
| 4 | | tốc độ trình diễn | | | |

## 5. Kiểm giao diện và spec

```bash
cd web
pnpm test:e2e
```

```bash
python tools/check_specs.py --strict specs/004-replay-simulator
```

Mong đợi: Playwright xanh (GĐ1 thêm `web/e2e/dien-tap.spec.ts`); `check_specs` báo 0 lỗi.

## Quy trình demo 12/12 (đề xuất, chờ trưởng nhóm xác nhận)

1. Khởi động lại `cuunan-api` ngay trước phần trình bày; không gửi tin thử qua form trước khi phát.
2. Phát S1 ở tốc độ trình diễn đã chốt (mặc định đề xuất 600x: khoảng 57 tin trong khung demo 2 phút; ở 60x chỉ
   có 3 tin), xem câu hỏi mở số 2 ở mục Giả định của spec.
3. Tin trực tiếp của giám khảo gửi sau khi đã bắt đầu phát; tin đó nhận giờ của đồng hồ kịch bản.
4. Muốn phát lại từ đầu: bấm "Làm mới dữ liệu demo". Khởi động lại `cuunan-api` chỉ cho phiên sạch khi
   `CUUNAN_STORE_BACKEND=memory` và `CUUNAN_PERSIST_LEDGER=false`.

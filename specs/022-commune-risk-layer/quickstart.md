# Quickstart: F22 — Lớp dự báo nguy cơ theo xã

Lệnh lấy nguyên từ `AGENTS.md` mục 8. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy script in tiếng Việt.
Máy ít bộ nhớ: chạy riêng tệp kiểm thử của F22 thay vì cả bộ.

## 1. Kiểm spec

Ở gốc repo:

```bash
python tools/check_specs.py --strict specs/022-commune-risk-layer
```

## 2. Kiểm thử backend

Trong `backend/`:

```bash
uv sync
uv run pytest -q tests/test_commune_risk.py      # riêng F22
uv run pytest -q                                 # toàn bộ, gồm thanh an toàn trên S1
uv run ruff check --fix . && uv run ruff format .
uv run pyright src
```

Kết quả mong đợi: các kiểm thử ghi "(đỏ)" ở `tasks.md` đỏ trước khi cài đặt và xanh sau; pyright 0 lỗi.

## 3. Phát lại S1 ở OFFLINE, có và không có lớp

Trong `backend/`:

```bash
CUUNAN_MODE=OFFLINE uv run --no-sync cuunan-replay --provider none --json
```

GĐ0: chạy hai lần, lần hai sau khi tạm đổi tên `data/reference/commune_risk_static.json`; U, mức và số bản ghi nhật ký
phải giống hệt (AC-F22-05).

GĐ1: ở gốc repo, chạy lệnh dưới (khoảng nửa phút) rồi ghi số vào bảng R-12 của `research.md`. Lệnh phát lại S1 khi tắt lớp,
khi bật lớp và khi mọi xã ở mức cao nhất; thoát mã 1 nếu lớp phá SC-003, SC-004 hay SC-005. Nó chỉ chạy trên S1.

```bash
backend/.venv/Scripts/python.exe -X utf8 eval/commune_risk_effect.py
```

## 4. Tính sẵn lớp (GĐ1)

Ở gốc repo. Hiện chỉ có bảng mưa do đội dựng; lệnh ghi `data/reference/commune_risk_s1_tong_hop.json`:

```bash
python data/tools/build_commune_risk.py --rain data/reference/rainfall_s1_tong_hop.json
```

Khi F10 đã có `data/reference/rainfall_s1.json` thì lệnh ghi `data/reference/commune_risk_s1.json`, tệp mà hệ thống tự nạp:

```bash
python data/tools/build_commune_risk.py --rain data/reference/rainfall_s1.json
python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
```

Công cụ chỉ dùng thư viện chuẩn và không gọi mạng. Muốn bàn trực dùng lớp dựng (để xem cửa sổ chi tiết của lớp đã tính) thì đặt
`CUUNAN_COMMUNE_RISK_FILE=data/reference/commune_risk_s1_tong_hop.json` trước khi chạy `cuunan-api`; không đặt thì bàn trực hiện
lớp minh họa.

## 5. Mở bàn trực và kiểm tay

Terminal 1, trong `backend/`:

```bash
uv run cuunan-api
```

Terminal 2, trong `web/`:

```bash
pnpm install && pnpm dev
# điểm đọc /api/reference/commune-risk trả GeoJSON thô: kiểu viết tay ở src/lib/api/types.ts, không cần pnpm gen:api
```

Kiểm tay ở `http://localhost:3000` sau khi rút mạng:

1. Lớp nguy cơ hiện dưới chấm sự vụ, chú giải ghi "minh họa · dữ liệu tổng hợp, không phải dự báo", nhãn `cached`.
2. Bấm Xã Hòa Thịnh: tên mới, tên cũ, mức, phiên bản, thời điểm dữ liệu, `cached`.
3. Tắt lớp rồi bật lại: hàng đợi không đổi.
4. Không có màu xanh lá, không có chữ "an toàn".
5. Đổi tệp lớp thành một xã điểm 1,4 rồi khởi động lại API: bàn trực ghi "Lớp nguy cơ không dùng được: …", phần còn lại
   chạy bình thường.

## 6. Kiểm thử trình duyệt và kiểm web

Trong `web/`, khi API đang chạy:

```bash
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e
```

`web/e2e/commune-risk.spec.ts` chặn mọi yêu cầu ra ngoài máy và thất bại nếu trang gọi ra Internet.

## 7. Trước khi gộp

Ở gốc repo:

```bash
pre-commit run --all-files
python tools/check_specs.py --strict
```

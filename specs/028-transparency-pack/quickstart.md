# Hướng dẫn kiểm chứng nhanh (Quickstart): F28 — Gói minh bạch và tuân thủ

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Lệnh lấy theo `AGENTS.md` mục 8 và `.github/workflows/ci.yml` (job `licenses`). Trên Windows đặt `PYTHONIOENCODING=utf-8`.
Các bước 3–5 cần mã GĐ1 (`tools/transparency_pack.py`, mới); ở commit f79e2cc chỉ chạy được bước 1, 2 và 6.

## 1. Kiểm thử backend (gồm kiểm thử của gói)

```bash
cd backend
uv sync --extra cloud            # cần nhóm cloud để đọc giấy phép của anthropic, jiter, docstring-parser
uv run pytest -q
uv run pytest -q tests/test_khai_bao.py tests/test_transparency_pack.py tests/test_check_licenses.py
uv run ruff check --fix . && uv run ruff format .
uv run pyright src
```

Kỳ vọng: mọi kiểm thử xanh; `tests/test_khai_bao.py` đỏ trên khai báo cũ, xanh sau T002 (GĐ0).

## 2. Kiểm giấy phép như CI (có sẵn)

```bash
# ở gốc repo
uv sync --project backend --all-extras
uv export --project backend --no-dev --all-extras --frozen --no-hashes --no-emit-project > /tmp/req.txt
uv run --project backend python tools/check_licenses.py python --only /tmp/req.txt
cd web && pnpm licenses list --prod --json | python3 ../tools/check_licenses.py node
```

Kỳ vọng: 0 gói cấm. Lệnh như job "giấy phép phụ thuộc" của CI: cài và xuất cả nhóm tùy chọn (cloud, pilot).

## 3. Sinh bảng phụ thuộc khi chặn mạng (GĐ1)

```bash
cd web && pnpm licenses list --json > ../backend/.state/node-licenses.json && cd ..
# ngắt mạng (tắt Wi-Fi) rồi chạy:
uv run --project backend python tools/transparency_pack.py deps --node-licenses backend/.state/node-licenses.json
git diff --stat docs/minh-bach/
uv run --project backend python tools/transparency_pack.py deps --node-licenses backend/.state/node-licenses.json
git diff --stat docs/minh-bach/   # lần hai không đổi byte nào (SC-004)
```

## 4. Sinh bảng phiên bản từ một lượt phát lại S1 (GĐ1)

```bash
cd backend
CUUNAN_PERSIST_LEDGER=true uv run cuunan-replay --json
cd ..
# từ F02 T016 nhật ký lưu bền là kho SQLite; lệnh chỉ đọc, kho đang mở thì đọc cả tệp -wal
uv run --project backend python tools/transparency_pack.py versions --ledger backend/.state/ledger.sqlite3
grep -c "0900000" docs/minh-bach/phien-ban.md   # kỳ vọng 0: không chép tải trọng
```

## 5. Chạy mọi bước kiểm của gói (GĐ1)

```bash
uv run --project backend python tools/transparency_pack.py check --node-licenses backend/.state/node-licenses.json
```

Kỳ vọng: mã thoát 0. Thiếu `--node-licenses` thì mọi gói Node mất nguồn giấy phép và lệnh báo bảng lệch (mã 5). Đỏ thì đọc dòng lỗi theo `contracts/transparency-pack-cli.md`.

Đo ngày 23/12/2026 (Claude, trên máy phát triển của Vai A, Windows 11). Socket bị chặn trong tiến trình Python, không
tắt mạng cả máy.

- `build`: 1,16 giây và 1,13 giây, hai lần cho ba tệp giống nhau từng byte.
- `deps`: 0,18 đến 0,23 giây.
- `versions` trên kho 654 bản ghi của một lượt phát lại S1: 0,76 giây.
- Bước 2: 79 gói Python và 344 gói Node của nhóm sản phẩm, 0 bị cấm, 4 cần xem (certifi, tqdm, gsap, @gsap/react).
- Sau khi Vai A duyệt mọi ánh xạ và ngoại lệ (T018): `deps` thoát 0, hai lần cho cùng byte; `check` thoát 0.

Chạy lại ngày 23/12/2026 cho T070 (Claude), trên `becbe71` (nhánh `feat/khung-du-an` sau #216, #217, #218); socket vẫn bị
chặn trong tiến trình Python:

- Bước 1: bộ kiểm thử backend 3926 passed, 28 skipped, 12 xfailed trong 416 giây (trên `861513c`, cùng cây mã với
  `becbe71`); `pyright src` 0 lỗi.
- Bước 2: job "giấy phép phụ thuộc (ADR-0007)" của CI đạt trên PR #218.
- Bước 3: `deps` thoát 0 trong 0,17 và 0,18 giây; hai lần cho cùng byte; bảng đã cam kết không đổi.
- Bước 4: phát lại S1 vào một thư mục trạng thái riêng (`CUUNAN_STATE_DIR=.state/t070`), rồi `versions` thoát 0 trong
  0,81 giây trên 654 bản ghi; không có chuỗi `0900000`. Phiên bản và số bản ghi trùng bảng đã cam kết; chỉ đường dẫn
  tệp, băm bản ghi cuối và giờ máy khác, nên giữ `phien-ban.md` đã cam kết.
- Bước 5: `check` thoát 0 trong 1,65 giây. `build` (gồm `deps`, `versions`, `check`) thoát 0 trong 1,87 và 1,90 giây,
  hai lần cho ba tệp giống nhau từng byte (SC-004, mục tiêu ≤ 60 giây).
- Bước 6: `check_specs.py --strict specs/028-transparency-pack` không lỗi.

## 6. Kiểm cấu trúc spec

```bash
python tools/check_specs.py --strict specs/028-transparency-pack
```

## 7. Rà tay trước khi nộp gói (Vai A)

- Đọc `docs/minh-bach/README.md`: mỗi phần có trạng thái "có", "bản nháp" hay "chưa có" khớp thực tế.
- Đọc mục "Rủi ro mở" của DPIA: mọi rủi ro "đóng" có kiểm thử xanh.
- Đối chiếu mọi văn bản pháp luật có mức chắc chắn; văn bản thứ cấp không được viết như đã đọc bản gốc.
- Ghi biên bản rà (ngày, vai, phần đã rà) vào cuối `docs/minh-bach/README.md`.

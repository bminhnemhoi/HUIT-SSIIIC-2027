# Hướng dẫn nhanh (Quickstart): kiểm chứng F40 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F40). Kiểm thử máy chủ dùng mô hình độ
cao tổng hợp 64 × 64 ô dựng ngay trong kiểm thử, nên không cần tải dữ liệu thật, không cần mạng, không cần mô hình ngôn ngữ
(`mode=OFFLINE`, `llm_provider=none`). Chỉ bước dựng dữ liệu thật (mục 3) cần mạng một lần. Trên Windows đặt
`PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt. F40 cần sổ hộ mẫu S1 của F38 (xem quickstart của F38).

## 1. Chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_sandbox_models.py tests/test_sandbox_engine.py tests/test_sandbox_baseline.py \
  tests/test_sandbox_api.py tests/test_sandbox_watch.py tests/test_sandbox_review.py tests/test_sandbox_isolation.py
uv sync --extra sandbox-build             # chỉ khi chạy kiểm thử của script dựng
uv run pytest -q tests/test_sandbox_build.py
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ1:

- Các kiểm thử máy chủ trong ma trận AC → kiểm thử của tasks.md xanh.
- `tests/test_sandbox_isolation.py` xanh từ ngày đầu và giữ xanh: không mô-đun nào của đường quyết định nhập `cuunan.sandbox`.
- Kiểm thử đã có vẫn xanh: `tests/test_replay.py::test_s1_scenario_safety_bar` và mọi kiểm thử của F38.

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `3b461f6` (10/12/2026): chưa có gói `cuunan.sandbox`, chưa có dữ liệu sa bàn, numpy chỉ có gián
tiếp. Sau khi xong T004, T013 và T015, ba dòng phải in giá trị khác.

```bash
uv run python - <<'PY'
import importlib.util
from pathlib import Path
print("gói sandbox:", importlib.util.find_spec("cuunan.sandbox"))
print("có dữ liệu sa bàn:", Path("../data/sandbox/build/manifest.json").exists())
print("numpy khai báo trực tiếp:", "numpy" in Path("pyproject.toml").read_text(encoding="utf-8"))
PY
```

## 3. Dựng hoặc tải dữ liệu sa bàn (một lần, cần mạng)

Cách A — tự dựng (máy dev, khoảng 8 GB RAM trống):

```bash
cd backend && uv sync --extra sandbox-build && cd ..
backend/.venv/Scripts/python.exe data/tools/sandbox/fetch_dem.py      # Linux/macOS: backend/.venv/bin/python
backend/.venv/Scripts/python.exe data/tools/sandbox/build.py
backend/.venv/Scripts/python.exe data/tools/sandbox/tiles.py
```

Cách B — tải gói đã dựng từ bản phát hành của đội (laptop demo):

```bash
python data/tools/sandbox/fetch.py         # đối chiếu data/sandbox/CHECKSUMS.txt rồi chép vào web/public/sandbox/
```

Ghi lại ở đây khi chạy T012, T013: thời gian dựng, tổng dung lượng, mã commit.

| Bước | Thời gian | Dung lượng | Máy | Commit |
|---|---|---|---|---|
| (điền khi chạy T012, T013) | | | | |

## 4. Thử tay sa bàn (máy không có mạng)

1. Chạy API (`cd backend && uv run cuunan-api`) và web (`cd web && pnpm dev`); tắt Wi-Fi hoặc chặn mạng ngoài.
2. Đăng nhập vai cán bộ trực, bấm "Sa bàn" trên thanh trên. Địa hình 3D và mặt nước ở mực nền hiện; dòng mực nền ghi phiên bản
   lớp vùng ngập và chỉ số trùng khớp; góc bản đồ có câu ghi nguồn của dữ liệu độ cao.
3. Kéo thanh lên +50 cm: mặt nước dâng, nhà đổi màu, bảng số đổi trong ≤ 1 giây, mỗi số có khoảng sai số và nhãn "mô phỏng
   ước tính". Không có nút "đưa các hộ này vào rà soát".
4. Bấm một nhà: thẻ chỉ có mã hộ, thôn, cờ, trạng thái, lớp độ sâu. Đổi phóng đại ×2: hình đổi, số giữ nguyên, nhãn phóng đại
   hiện.
5. Đổi sang vai người chỉ huy, bấm "đưa các hộ này vào rà soát": bản xem trước đếm hộ sẽ thêm, bỏ qua, đã ở hàng rà soát. Xác
   nhận. Thẻ "Rà soát hộ" của bàn trực có các dòng "theo mô phỏng +50 cm" sau các dòng vùng ngập; ô độ phủ không đổi; hàng đợi
   sự vụ, hộp thư đi và đề xuất điều động không có gì mới; trang Nhật ký có `SANDBOX:WATCH_CREATED`.
6. Bật giảm chuyển động trong hệ điều hành rồi mở lại: sa bàn mở ở 2D, số giống 3D. Dùng bàn phím: mũi tên ±10 cm, Page
   Up/Page Down ±50 cm, Home/End tới hai đầu.

## 5. Kết quả đo trên laptop demo (T059)

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`) và cấu hình máy. Ngưỡng nào chưa đạt thì ghi rõ, không sửa số.

| Phép đo | Ngưỡng `[Mục tiêu]` | Kết quả | Máy (CPU, GPU, RAM, trình duyệt) | Commit |
|---|---|---|---|---|
| Khung/giây trung vị khi xoay, zoom 30 giây | ≥ 45 | (điền khi chạy T059) | | |
| Khung/giây trung vị khi kéo thanh 10 giây | ≥ 45 | | | |
| Mở sa bàn tới khi đủ lớp và bảng số | ≤ 3 giây | | | |
| Bảng số tính lại sau khi đổi mực, phân vị 95 | ≤ 1 giây | | | |
| Dữ liệu sa bàn trên máy | ≤ 80 MB | | | |
| Chỉ số trùng khớp của mực nền (lớp S1 tổng hợp) | ghi số, không có ngưỡng đạt | | | |
| Tỉ lệ tương phản màu nhà trên nền địa hình (T075) | ≥ 3:1 | | | |

## 6. Chạy lại từ máy sạch (T074)

Làm lại mục 1, 3 (cách B) và 4 trên một máy chưa cài dự án, chặn mạng sau khi tải gói. Ghi kết quả từng bước và mã commit vào
bảng dưới.

| Bước | Kết quả | Commit |
|---|---|---|
| (điền khi chạy T074) | | |

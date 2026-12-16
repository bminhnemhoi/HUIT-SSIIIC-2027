# Hướng dẫn nhanh (Quickstart): kiểm chứng F32 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` về các tệp của F32). Không cần mạng, không cần mô hình ngôn ngữ:
mặc định `mode=OFFLINE`, `llm_provider=none`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.
F32 cần sổ hộ mẫu S1 của F38 (`python data/tools/gen_households.py`, xem quickstart của F38).

## 1. Chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_checkin_models.py tests/test_checkin_rounds.py tests/test_checkin_replies.py \
  tests/test_checkin_api.py tests/test_checkin_simulator.py tests/policy/
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ1:

- 23 kiểm thử backend trong ma trận AC → kiểm thử của tasks.md xanh; `web/e2e/checkin.spec.ts` xanh khi API chạy.
- Kiểm thử đã có vẫn xanh: `tests/policy/test_pol_002_citizen_template.py`,
  `tests/test_center_flow.py::test_tick_raises_p1_alert_and_stale`, `tests/test_replay.py::test_s1_scenario_safety_bar`.

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `3b461f6` (10/12/2026): kho mẫu chưa có `DIEM_DANH`, chưa có gói `cuunan.checkin`. Sau khi xong
T004 và T008, hai dòng phải in giá trị khác.

```bash
uv run python - <<'PY'
import importlib.util
from cuunan.comms.templates import APPROVED_TEMPLATES
print("có mẫu DIEM_DANH:", "DIEM_DANH" in APPROVED_TEMPLATES)
print("gói checkin:", importlib.util.find_spec("cuunan.checkin"))
PY
```

## 3. Thử tay một đợt với bộ giả lập (máy không có mạng)

1. Chạy API (`uv run cuunan-api`) và web (`cd web && pnpm dev`); tắt Wi-Fi hoặc chặn mạng ngoài.
2. Đăng nhập vai cán bộ trực, mở khung "Điểm danh", chọn ba thôn ven sông của S1, loại "mưa lũ", hạn 60 phút. Bản xem trước
   hiện năm loại hộ và nội dung tin hai dạng. Nút "Duyệt và gửi" không hiện.
3. Đổi sang vai người chỉ huy, bấm "Duyệt và gửi". Hộp thư đi có tin `DIEM_DANH` với nhãn "mô phỏng"; trang Nhật ký có
   `CHECKIN:APPROVED`.
4. Bấm "Chạy bộ giả lập trả lời" với hạt giống 42; tua đồng hồ phát lại. Sáu số đếm thay đổi; ô độ phủ của F38 tăng; hàng đợi
   sự vụ có sự vụ mới từ các hộ trả lời "2", sự vụ của hộ có người không tự di chuyển được ở P1.
5. Tua quá hạn: đợt đóng; hàng rà soát còn các hộ không trả lời với lý do "không trả lời điểm danh lúc …"; bản tổng kết không
   có tên hay số điện thoại.

## 4. Kết quả phát lại S1 (T050)

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`). Bước nào chưa đạt thì ghi rõ, không sửa số.

| Mốc | Độ phủ | Ổn | Cần giúp | Đã sơ tán | Chưa trả lời | Ghi chú |
|---|---|---|---|---|---|---|
| (điền khi chạy T050) | | | | | | |

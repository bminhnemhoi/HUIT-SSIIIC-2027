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

- 23 kiểm thử backend trong ma trận AC → kiểm thử của tasks.md xanh; `web/e2e/checkin-live.spec.ts` xanh khi API chạy.
- Kiểm thử đã có vẫn xanh: `tests/policy/test_pol_002_citizen_template.py`,
  `tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`, `tests/test_replay.py::test_s1_scenario_safety_bar`.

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

Đo 18/12/2026 (Claude, Minh chưa rà) trên mã commit 8b91df3 bằng
`uv run pytest -q -s tests/test_checkin_s1_replay.py` (trong `backend/`): phát lại S1 tới +3 giờ, mở một đợt cho mọi thôn có
trong sổ hộ, loại "mưa lũ", hạn 60 phút, người chỉ huy duyệt, bộ giả lập hạt giống 2026, chỉ bộ quy tắc. Bản xem trước: 132 hộ
trong vùng, 88 nhận tin, 44 không có liên hệ (sổ hộ mẫu cố ý có hộ thiếu số), 0 dùng chung liên hệ, 0 đang có sự vụ mở, 0 trong
đợt khác.

| Mốc | Độ phủ | Hàng rà soát | Ổn | Cần giúp | Đã sơ tán | Trả lời khác | Chưa trả lời | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| 0 phút (mở đợt) | 37% (34/92) | 58 | 0 | 0 | 0 | 0 | 88 | 88 tin giao ngay qua bộ nối giả lập |
| 5 phút | 40% (37/92) | 55 | 13 | 1 | 6 | 2 | 66 | |
| 10 phút | 49% (45/92) | 47 | 25 | 2 | 10 | 5 | 46 | |
| 20 phút | 66% (61/92) | 31 | 43 | 4 | 19 | 8 | 14 | SC-005 đạt: độ phủ 34/92 → 61/92 hộ trong vùng ngập |

Độ phủ chỉ tính hộ trong vùng ngập (92/132), nên không tăng bằng số câu "Ổn" và "Đã sơ tán": hộ ngoài vùng ngập trả lời vẫn
được ghi tình trạng nhưng không làm đổi tử số. 14 hộ im lặng vẫn ở "chưa trả lời" (SC-004). Đây là số của bộ giả lập với phân
bố cố định (research.md R-08), không phải số đo trên người thật.

Đo lại 02/01/2027 (Claude, Minh chưa rà) cùng lệnh, sau khi S1 chuyển sang ảnh vệ tinh thật EMSR848 (F10 T035). Số hộ trong vùng
ngập còn 24/132, thêm 30 hộ ngoài ảnh; ở Hòa Thịnh không hộ nào nằm trong nước nên đợt được mở ở xã 22015, xã có nhiều hộ trong nước
nhất: 12 hộ, 8 nhận tin, 4 không có liên hệ.

| Mốc | Độ phủ | Hàng rà soát (gồm hộ ngoài ảnh) | Ổn | Cần giúp | Đã sơ tán | Trả lời khác | Chưa trả lời |
|---|---|---|---|---|---|---|---|
| 0 phút (mở đợt) | 46% (11/24) | 32 | 0 | 0 | 0 | 0 | 8 |
| 5 phút | 46% (11/24) | 32 | 0 | 0 | 1 | 0 | 7 |
| 10 phút | 50% (12/24) | 32 | 1 | 0 | 1 | 0 | 6 |
| 20 phút | 58% (14/24) | 31 | 4 | 1 | 1 | 1 | 1 |

SC-005 vẫn đạt nhưng với mẫu nhỏ: độ phủ 11/24 → 14/24 hộ. Không so trực tiếp với bảng 18/12 vì lớp ngập và vùng mở đợt đều khác.

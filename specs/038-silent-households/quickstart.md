# Hướng dẫn nhanh (Quickstart): kiểm chứng F38 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` về các tệp của F38). Không cần mạng, không cần mô hình ngôn ngữ:
mặc định `mode=OFFLINE`, `llm_provider=none`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Sinh sổ hộ mẫu S1 (ở gốc repo)

```bash
python data/tools/gen_households.py           # T001: ghi households.json và building_cells.json vào thư mục S1
python data/tools/gen_households.py           # chạy lần hai: hai tệp phải giống hệt (hạt giống cố định)
git diff --stat data/scenarios/S1-dong-dak-lak-2025-11/
python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
```

Mong đợi: lần chạy thứ hai không làm `git diff` đổi; hook dữ liệu cá nhân của repo không báo; hai tệp mang thuộc tính
`"nguon": "tong_hop"`.

## 2. Chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_households_models.py tests/test_households_registry.py tests/test_households_status.py \
  tests/test_households_review.py tests/test_households_check.py tests/test_households_sync.py \
  tests/test_households_coverage.py tests/test_households_silence.py tests/test_households_link.py \
  tests/test_households_api.py
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ1:

- 25 kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`,
  `tests/test_center_flow.py::test_tick_raises_p1_alert_and_stale`, `tests/test_replay.py::test_s1_scenario_safety_bar`.

## 3. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `c100e01` (10/12/2026): lớp vùng ngập S1 có 10 vùng, chưa có gói `cuunan.households`. Sau
khi xong T006, dòng cuối phải in một đối tượng khác `None`.

```bash
uv run python - <<'PY'
import importlib.util
from pathlib import Path
from cuunan.geo.coords import FloodLayer
flood = FloodLayer.load(Path("../data/reference/flood_zones.geojson"))
print("lớp vùng ngập:", flood.version)
print("gói households:", importlib.util.find_spec("cuunan.households"))
PY
```

## 4. Phát lại S1 có sổ hộ (T051)

1. Chạy API (`uv run cuunan-api`) và web (`cd web && pnpm dev`); tắt Wi-Fi hoặc chặn mạng ngoài.
2. Mở bàn trực, bật phát lại S1. Trước khi có tin đầu tiên, mở thẻ "Rà soát hộ" (giao diện của F12): các hộ dựng sẵn ở #6
   (cụ bà nằm liệt nhà một tầng, ông cụ sống một mình) đứng đầu với lý do bằng tiếng Việt.
3. Ô độ phủ hiện "x/y hộ đã rõ" với y là số hộ trong vùng ngập; chưa ai báo gì thì x bằng 0, không phải "100% an toàn".
4. Bấm "Đi kiểm tra" ở dòng đầu: có một sự vụ "kiểm tra hộ" mới trong hàng đợi sự vụ, mức P1 với lý do mất liên lạc; bấm lần
   hai không tạo thêm sự vụ.
5. Đề xuất điều động, người chỉ huy duyệt, đội báo đã đưa ra an toàn: hộ rời hàng rà soát, độ phủ tăng một.
6. Ghi "tổ trưởng gọi được, ở lại an toàn" cho một hộ khác; tua đồng hồ phát lại quá 6 giờ: hộ đó quay lại hàng rà soát ở
   "mất liên lạc".
7. Bật lớp "vùng im lặng": ô đông nhà trong vùng ngập chưa có tin được tô gạch chéo, có nhãn "tổng hợp".

Ghi kết quả vào bảng dưới cùng mã commit (`git rev-parse --short HEAD`). Bước nào chưa đạt thì ghi rõ, không sửa số.

Kết quả 18/12/2026, commit dde81ce (Claude, Minh chưa rà). Chạy bằng mã, không qua giao diện: bàn trực dựng từ dữ liệu
thật của repo, đồng hồ đặt theo giờ kịch bản như trình phát lại, 77 tin S1, chỉ bộ quy tắc, không mạng
(`uv run pytest -q tests/test_households_s1_replay.py -s`). Bước 1 đến 7 trên giao diện chưa chạy (giao diện F38 là việc
của Vai D).

| Mốc giờ phát lại | Hộ đứng đầu hàng rà soát | Độ phủ | Ghi chú |
|---|---|---|---|
| +0 giờ | S1-HH-0001 · chua_ro · Người không tự di chuyển được · nhà một tầng · im lặng 2 giờ | 50% (46/92 hộ trong vùng ngập đã rõ tình trạng) | 46 hộ trong hàng |
| +1 giờ | S1-HH-0001 · chua_ro · Người không tự di chuyển được · nhà một tầng · im lặng 3 giờ | 50% (46/92 hộ trong vùng ngập đã rõ tình trạng) | 46 hộ trong hàng |
| +3 giờ | S1-HH-0001 · chua_ro · Người không tự di chuyển được · nhà một tầng · im lặng 5 giờ | 37% (34/92 hộ trong vùng ngập đã rõ tình trạng) | 58 hộ trong hàng |
| +6 giờ | S1-HH-0001 · chua_ro · Người không tự di chuyển được · nhà một tầng · im lặng 8 giờ | 25% (23/92 hộ trong vùng ngập đã rõ tình trạng) | 69 hộ trong hàng |
| +12 giờ | S1-HH-0001 · chua_ro · Người không tự di chuyển được · nhà một tầng · im lặng 14 giờ | 25% (23/92 hộ trong vùng ngập đã rõ tình trạng) | 69 hộ trong hàng |
| +24 giờ | S1-HH-0001 · chua_ro · Người không tự di chuyển được · nhà một tầng · im lặng 26 giờ | 25% (23/92 hộ trong vùng ngập đã rõ tình trạng) | 69 hộ trong hàng |

Chạy lại 02/01/2027 cùng lệnh (Claude, Minh chưa rà), sau khi S1 chuyển sang ảnh vệ tinh thật EMSR848 (F10 T035). Mẫu số còn 24 hộ;
30 hộ ngoài ảnh không vào độ phủ nhưng đứng cuối hàng rà soát.

| Mốc giờ phát lại | Hộ đứng đầu hàng rà soát | Độ phủ | Số hộ trong hàng |
|---|---|---|---|
| +0 giờ | S1-HH-0046 · chua_ro · Nhà một tầng · chưa từng liên lạc được | 50% (12/24) | 26 |
| +1 giờ | S1-HH-0046 · chua_ro · Nhà một tầng · chưa từng liên lạc được | 50% (12/24) | 26 |
| +3 giờ | S1-HH-0081 · mat_lien_lac · Người già sống một mình · nhà một tầng · im lặng 7 giờ 33 phút | 46% (11/24) | 32 |
| +6 giờ | S1-HH-0081 · mat_lien_lac · Người già sống một mình · nhà một tầng · im lặng 10 giờ 33 phút | 29% (7/24) | 42 |
| +12 giờ | S1-HH-0081 · mat_lien_lac · Người già sống một mình · nhà một tầng · im lặng 16 giờ 33 phút | 29% (7/24) | 42 |
| +24 giờ | S1-HH-0081 · mat_lien_lac · Người già sống một mình · nhà một tầng · im lặng 28 giờ 33 phút | 29% (7/24) | 42 |

Nhận xét về bảng 18/12:

- Độ phủ giảm từ 50% xuống 25% trong 6 giờ đầu vì các hộ "ở lại, an toàn" trước mốc gốc hết hạn và sang "mất liên lạc";
  tin S1 không có điểm ghim, nên không sự vụ nào tự gắn với hộ (gắn cần vị trí đến nhà hoặc tọa độ).
- **SC-006 chưa đạt.** S1-HH-0013 (người không tự di chuyển được) sang "mất liên lạc" lúc +2 giờ 54 phút, nhưng thứ tự R-02
  xếp cờ trước trạng thái nên S1-HH-0001 "chưa rõ" (có thêm cờ nhà một tầng) luôn đứng trên. Ca kiểm thử SC-006 giữ ở dạng
  `xfail` chặt cho tới khi Vai A chọn cách xử lý (research.md Q6).

## 5. Đo hiệu năng (T050)

```bash
uv run pytest -q tests/test_households_perf.py -s
```

Kiểm thử in thời gian tính hàng rà soát, độ phủ và tầng vùng cho 2.000 hộ và 500 ô; ghi số đo thật vào research.md kèm mã
commit. Ngưỡng 1 giây là `[Mục tiêu]`.

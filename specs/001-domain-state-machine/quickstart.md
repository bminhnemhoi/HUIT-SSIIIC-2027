# Kiểm chứng nhanh (Quickstart): F01 — Lõi miền

**Plan**: [plan.md](./plan.md) | **Việc**: T047 trong [tasks.md](./tasks.md)

Mọi bước chạy ở chế độ OFFLINE, không cần mạng, không cần LLM. Dữ liệu là dữ liệu tổng hợp. Trên Windows đặt
`PYTHONIOENCODING=utf-8` trước các lệnh in tiếng Việt.

## 0. Chuẩn bị

```bash
cd backend
uv sync
export CUUNAN_MODE=OFFLINE          # PowerShell: $env:CUUNAN_MODE = "OFFLINE"
```

## 1. Máy trạng thái và bất biến (US1, US4)

```bash
uv run pytest -q tests/test_state_machine.py
```

Mong đợi: mọi ca xanh, gồm `test_triaged_to_assigned_rejected_without_ledger_entry`,
`test_only_commander_escalates`, `test_no_direct_state_assignment_outside_state_machine`, `test_hold_p1_unit`
(sau khi xong khối GĐ0 của tasks.md; từ GĐ1 là `test_keep_p1_floor_unit`, T020). Trước khi sửa mã, ca AG5 phải đỏ
và chỉ ra phép gán ở `service/center.py` (dòng 293 ở `f79e2cc`, dòng 512 ở `d2cbf13`).

## 2. Hợp đồng và vùng hoạt động (US2)

```bash
uv run pytest -q tests/test_models.py
```

Mong đợi: `test_out_of_area_coordinates_flagged_with_ask_back` xanh: ghim 21.0285, 105.8542 được giữ kèm kết quả
ngoài địa bàn, không dùng được để điều đội và yêu cầu ghi thiếu `location` (hỏi lại người dân; theo D7 hợp đồng không
từ chối tọa độ ngoài địa bàn); ghim 12.8896, 109.2570 trong địa bàn và dùng được; tọa độ ngoài lãnh thổ Việt Nam bị từ
chối với thông điệp có "hỏi lại người dân". Các ca cũ của `TestLocation`, `TestExtractedRequest`, `TestTriageDecision`
vẫn xanh.

## 3. Luồng bàn trực (US1, US2, US3, US4)

```bash
uv run pytest -q tests/test_center_flow.py tests/policy/test_pol_001_p1_downgrade.py
```

Mong đợi:

- `test_out_of_area_pin_becomes_need_info`: tin "cuu voi nuoc len toi noc, ghim 10.7769, 106.7009" có mã phiếu,
  sự vụ ở `NEED_INFO`, hộp thư đi có mẫu `HOI_VI_TRI`, phương án điều động không chứa sự vụ này.
- `test_retriage_never_lowers_system_p1`: sau tin thứ hai cùng số 0900000456, mức vẫn P1, trạng thái không đổi, bản
  ghi `TRIAGE` cuối có `p1_held`, có đúng một `POLICY:CHAN` của POL-001, không có `PRIORITY_OVERRIDE` mang tác nhân
  hệ thống.
- `test_p1_without_team_stays_triaged_with_one_alert`: P1 không có đội ở lại `TRIAGED`, có đúng một bản ghi
  `ALERT:P1_KHONG_DU_DOI`, không có `STATE:TRIAGED->ESCALATED` mang tác nhân hệ thống.
- `test_priority_override_ledger_records_actor_levels_reason`: bản ghi `PRIORITY_OVERRIDE` mang mã người, vai trò,
  mức cũ P1, mức mới P2 và lý do.
- `test_p1_overdue_alert_fires_once`: gọi `tick()` hai lần sau quá T phút chỉ sinh một bản ghi `ALERT:P1_QUA_HAN`.

## 4. Hồi quy toàn bộ và phát lại S1

```bash
uv run pytest -q
uv run cuunan-replay --json
```

Mong đợi: toàn bộ kiểm thử xanh; chỉ số phát lại S1 không xấu đi so với lần chạy trước khi sửa (đặc biệt số P1
được đề xuất điều đội và số cảnh báo). Số sự vụ ở `ESCALATED` bằng 0 vì hệ thống không còn tự leo thang. Ghi kết
quả vào mục Hiện trạng của spec (T048).

## 5. Kiểm thử thuộc tính (GĐ1, US5)

```bash
uv run pytest -q tests/test_state_machine_property.py
CUUNAN_PROPERTY_SEED=20261210 uv run pytest -q tests/test_state_machine_property.py   # tái lập một hạt giống
```

Mong đợi: 1.000 chuỗi không vi phạm I1, I2, I6; số bản ghi bằng số chuyển thành công; chạy xong ≤ 10 giây
[Mục tiêu]; hai lần chạy cùng hạt giống cho cùng kết quả.

## 6. Kiểm cấu trúc spec (ở gốc repo)

```bash
python tools/check_specs.py specs/001-domain-state-machine
```

Mong đợi: dòng cuối "check_specs: đã kiểm 1 thư mục spec, không có lỗi."

## Lần chạy kiểm chứng ngày 11/12/2026 (T047)

Cách chạy: nhánh `feat/f01-regression-locks` ở commit `b4f1d3f` (PR #91, chưa gộp; xếp chồng trên nhánh tích hợp), `CUUNAN_MODE=OFFLINE`, `UV_OFFLINE=1`, mọi yêu cầu HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9` (chỉ chừa `127.0.0.1`, `localhost`). Không rút cáp mạng thật: AG7 trên laptop demo vẫn cần thử tắt Wi-Fi một lần trước Vòng Loại. Thư mục trạng thái là thư mục tạm, không đụng `backend/.state` hay `.env`.

| Bước | Kết quả |
|---|---|
| 1 | `test_state_machine.py`: 211 đạt. Bốn ca có tên ở bước 1 đều đạt; `test_hold_p1_unit` đã đổi thành `test_keep_p1_floor_unit` (T020) |
| 2 | `test_out_of_area_coordinates_flagged_with_ask_back` đạt, cùng các ca `TestLocation`, `TestExtractedRequest`, `TestTriageDecision` (19 ca) |
| 3 | Năm ca có tên đều đạt |
| 4 | Toàn bộ: 1.654 đạt, 14 bỏ qua (13 ca cần CSDL Postgres thí điểm, 1 ca chờ spec F02 gộp), 8 xfail (chờ F09 và việc khác), 0 hỏng, 270 giây. Phát lại S1 (`--json`, chỉ quy tắc): 77 tin, 59 sự vụ (52 theo nhãn), `p1_recall` 1,0, `incident_p1_recall` 1,0, `p1_precision` 0,55, nhật ký 568 bản ghi hợp lệ, 0 vi phạm. Phát lại qua API rồi đề xuất điều đội: 0 bản ghi chuyển vào `ESCALATED`, 0 lần hệ thống hạ P1, 24 cảnh báo `ALERT:P1_QUA_HAN` (giờ kịch bản chạy nhanh), 0 `ALERT:P1_KHONG_DU_DOI` vì 7 sự vụ thiếu đội đều là P2 |
| 5 | 4 đạt trong 1,0 giây [Đã đo: laptop dev, Intel Core i5-12450HX, 16 GB RAM, SSD, Windows 11]; chạy lại với `CUUNAN_PROPERTY_SEED=20261210` cũng đạt |
| 6 | `check_specs` không lỗi |

Ruff sạch; pyright `src`: 0 lỗi.

## Lần chạy kiểm chứng ngày 22/12/2026 (T047)

Cách chạy: nhánh `feat/f01-dong-viec` ở `3ec4fb0` (nhánh tích hợp `05550e8` cộng ba commit chỉ sửa kiểm thử),
`CUUNAN_MODE=OFFLINE`, `UV_OFFLINE=1`, HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9`, thư mục trạng thái tạm. Vẫn
không tắt mạng thật (AG7 trên laptop demo). Người chạy: Claude, Minh chưa rà.

| Bước | Kết quả |
|---|---|
| 1 | `test_state_machine.py`: 211 đạt; bốn ca có tên đều đạt, gồm `test_keep_p1_floor_unit` |
| 2 | `test_models.py`: 80 đạt; `test_out_of_area_coordinates_flagged_with_ask_back` nay dùng địa bàn Đắk Lắk dựng từ danh bạ |
| 3 | `test_center_flow.py` và `policy/test_pol_001_p1_downgrade.py`: 94 đạt, 1 xfail (chờ F10 T043); năm ca có tên đều có và đạt |
| 4 | Toàn bộ: 3.795 đạt, 28 bỏ qua (ca cần CSDL Postgres thí điểm và ca đo riêng), 12 xfail, 0 hỏng, 447 giây trên laptop dev. Phát lại S1 (`--json`, chỉ quy tắc): 77 tin, 59 sự vụ (52 theo nhãn), `p1_recall` 1,0, `incident_p1_recall` 1,0, `p1_precision` 0,629, `incident_p1_precision` 0,667, `urgency_accuracy` 0,545, nhật ký 654 bản ghi hợp lệ, 0 vi phạm, tỉ lệ leo thang 0. S1 là tập phát triển, nhãn chưa rà (`CHUA_RA_SOAT`) |
| 5 | Xem T031: 1.000 chuỗi, cả tệp 1,1 giây; thêm 20 hạt giống khác không đỏ |


# Hợp đồng: mô phỏng what-if (F33)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/province/whatif/`

## 1. Yêu cầu

`POST /api/province/whatif` với `WhatIfQuestion` (data-model.md mục 2.9):

| `kind` | Tham số | Kiểm tra |
|---|---|---|
| `doi_rut` | `team_ids` | Mỗi đội có trong phạm vi (đội của tỉnh, hoặc đội của xã thuộc tỉnh) |
| `muc_nuoc` | `water_delta_m` | Trong −1,0..+2,0; tỉnh có dữ liệu độ cao của F40, nếu không thì 409 kèm lý do |
| `dong_tuyen` | `closure_geojson` | Đa giác hợp lệ nằm trong ranh tỉnh; bộ định tuyến tránh vùng của F23 đang chạy, nếu không thì 409 kèm lý do |

## 2. Các bước

1. Chụp ảnh: bản sao sâu của sự vụ đang mở thuộc tỉnh, đội trong phạm vi, lớp đường bị cắt, lớp ngập; tính `snapshot_hash` (SHA-256
   của dạng chuẩn hóa: sắp theo mã, bỏ trường thời gian hiển thị).
2. Phương án gốc: gọi hàm thuần của bộ giải F14 trên ảnh chụp chưa đổi.
3. Đổi đầu vào theo `kind`:
   - `doi_rut`: bỏ các đội khỏi tập đội.
   - `muc_nuoc`: lấy vùng ngập ở mực nước hiện tại cộng `water_delta_m` bằng phép tính của F40; đoạn đường nằm trong vùng ngập mới thêm
     vào lớp đường bị cắt; sự vụ nằm trong vùng ngập mới được đánh dấu "bị ảnh hưởng thêm" (chỉ trong kết quả).
   - `dong_tuyen`: gửi `closure_geojson` cho bộ định tuyến của F23 để có ma trận thời gian mới.
4. Phương án mô phỏng: gọi cùng hàm thuần trên ảnh chụp đã đổi; kết quả là `SimulatedPlan`.
5. Tính `WhatIfMetrics` cho cả hai phương án; lưu `WhatIfRun`; phát `province.whatif`.

Chạy ở tiến trình nền, hạn 60 giây `[Mục tiêu]` (`CUUNAN_PROVINCE_WHATIF_TIMEOUT_S`); quá hạn thì `het_gio`, không trả kết quả dở.
`DELETE` hủy lần chạy đang chạy.

## 3. Chỉ số

| Chỉ số | Định nghĩa |
|---|---|
| `p1_unassigned` | Số sự vụ P1 trong ảnh chụp không có trong `assignments` |
| `p1_eta_median_min`, `p1_eta_max_min` | Trung vị và lớn nhất của `eta_minutes` của các P1 được giao; `None` khi không P1 nào được giao |
| `unreachable_incident_ids` | Sự vụ không có đường tới từ bất kỳ đội nào trong ma trận |
| `teams_used` | Số đội có ít nhất một lệnh |

## 4. Bảo đảm cô lập

- Ảnh chụp là bản sao; bộ giải là hàm thuần nhận danh sách và trả phương án, không có tham chiếu tới kho.
- Không ghi nhật ký quyết định, không thêm hộp thư đi, không phát sự kiện sự vụ, không tạo `DispatchPlan`.
- `SimulatedPlan` không có `plan_id`, `status`, `approver_id`; điểm duyệt của F14 chỉ nhận `plan_id` của `DispatchPlan`, nên mã của lần
  chạy what-if gửi tới đó trả 404.
- Kiểm thử cô lập so trước và sau: mã băm trạng thái thật, độ dài nhật ký quyết định, số tin trong hộp thư đi, số phương án, số sự kiện
  sự vụ đã phát.
- Khi trạng thái thật đổi sau lúc chụp (mã băm hiện tại khác `snapshot_hash`), `GET` trả `stale=True`; giao diện ghi "đã cũ" kèm thời
  điểm chụp.

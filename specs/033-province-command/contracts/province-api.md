# Hợp đồng: API của trung tâm tỉnh (F33)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/api/province.py`

Mọi điểm đi qua `ScopeResolver` (contracts/tenancy-scope.md). Vai ở cột "Ai gọi" là vai được phép; vai khác nhận 403.

## 1. Điểm HTTP

| Phương thức, đường dẫn | Ai gọi | Trả về | Lỗi |
|---|---|---|---|
| `GET /api/province/overview` | `truc_tinh`, `chi_huy_tinh` | Số sự vụ mở theo mức và trạng thái; danh sách xã kèm kết nối, quá tải, tiếp quản; tóm tắt nguồn lực; cờ "mô phỏng" | — |
| `GET /api/province/heatmap?res=7` | `truc_tinh`, `chi_huy_tinh` | GeoJSON các `HeatCell` kèm `unlocated` | 422 khi `res` khác 7, 8 |
| `GET /api/province/communes` | `truc_tinh`, `chi_huy_tinh` | Mỗi xã: `CommuneLinkStatus`, `OverloadStatus`, tiếp quản hiệu lực | — |
| `GET /api/province/cross-commune` | `truc_tinh`, `chi_huy_tinh` | Sự vụ liên xã kèm các xã liên quan và xã sở hữu | — |
| `GET /api/province/unassigned-commune` | `truc_tinh`, `chi_huy_tinh` | Sự vụ chưa rõ xã kèm xã ứng viên | — |
| `POST /api/province/incidents/{incident_id}:set-owner` | `truc_tinh`, `chi_huy_tinh` | Sự vụ sau khi gán; ghi `PROVINCE:OWNER_SET` | 409 khi xã không thuộc tỉnh hoặc không trong danh sách ứng viên, hoặc sự vụ đã có xã |
| `GET /api/province/resources` | `truc_tinh`, `chi_huy_tinh` | Đội của tỉnh chi tiết; đội của xã theo tổng trạng thái, chi tiết với xã bị tiếp quản | — |
| `GET /api/province/support-requests?status=` | `truc_tinh`, `chi_huy_tinh` | Đề nghị xếp theo mức hiện tại của sự vụ rồi thời điểm gửi | — |
| `POST /api/province/support-requests/{request_id}:ack` | `truc_tinh`, `chi_huy_tinh` | Đề nghị ở `tinh_da_nhan`; ghi `PROVINCE:SUPPORT_ACK` | 409 khi không ở `cho` |
| `POST /api/province/support-requests/{request_id}:return` | `chi_huy_tinh` | Đề nghị ở `tinh_tra_lai`; ghi `PROVINCE:SUPPORT_RETURNED` | 422 khi lý do dưới 10 ký tự; 409 khi đã ở trạng thái cuối |
| `POST /api/province/dispatch/propose` | `truc_tinh`, `chi_huy_tinh` | Phương án `DE_XUAT` của F14 (R-08); duyệt bằng `POST /api/dispatch/{plan_id}/decision` của F14 | 409 khi không có sự vụ nào đủ điều kiện |
| `POST /api/province/communes/{commune_code}:takeover` | `chi_huy_tinh` | `Takeover` hiệu lực; ghi `PROVINCE:TAKEOVER_STARTED` | 409 khi xã không ở `mat_ket_noi` hoặc đã có tiếp quản (kèm tên người đã bấm); 422 khi lý do dưới 10 ký tự |
| `POST /api/takeovers/{takeover_id}:end` | `chi_huy` của xã đó (khi xã ở `ket_noi`), `chi_huy_tinh` | `Takeover` đã kết thúc; ghi `PROVINCE:TAKEOVER_ENDED` | 409 khi chỉ huy xã bấm lúc xã chưa có kết nối, hoặc tiếp quản đã kết thúc |
| `POST /api/province/whatif` | `truc_tinh`, `chi_huy_tinh` | 202 kèm `run_id` (contracts/whatif.md) | 409 khi `dong_tuyen` mà bộ định tuyến tránh vùng không chạy; 422 khi tham số sai |
| `GET /api/province/whatif/{run_id}` | `truc_tinh`, `chi_huy_tinh` | `WhatIfRun` | — |
| `DELETE /api/province/whatif/{run_id}` | người đã chạy, `chi_huy_tinh` | `WhatIfRun` ở `da_huy` | 409 khi đã xong |
| `POST /api/province/handovers` | `truc_tinh`, `chi_huy_tinh` | `ShiftHandover` mới | — |
| `POST /api/province/handovers/{handover_id}:ack` | `truc_tinh`, `chi_huy_tinh` khác người soạn | Bản đã xác nhận; ghi `PROVINCE:SHIFT_HANDOVER` | 409 khi người soạn tự xác nhận hoặc đã xác nhận |
| `POST /api/province/national-overview` | `truc_tinh`, `chi_huy_tinh` | Bản xem trước `NationalOverview` (chưa xuất) | — |
| `POST /api/province/national-overview/{overview_id}:export` | `chi_huy_tinh` | Bản đã xuất, đường tải JSON và CSV; ghi `PROVINCE:NATIONAL_EXPORTED` | 422 kèm tên trường khi luật xuất tổng quan chặn |
| `GET /api/national/overviews/{overview_id}` | `tong_hop_quoc_gia`, `chi_huy_tinh` của tỉnh đó | Tệp đã xuất | 403 khi chưa xuất |
| `POST /api/province/session-unit` | mọi vai có nhiều đơn vị | Phiên với đơn vị hiệu lực mới; ghi `PROVINCE:UNIT_SWITCHED` | 403 khi đơn vị không thuộc `unit_codes` |
| `POST /api/province/sim/communes/{commune_code}:link` | `quan_tri` (chỉ chế độ `sim`) | Trạng thái nhịp mô phỏng của xã (`{"up": false}` tắt nhịp) | 409 khi `CUUNAN_COMMUNE_LINK` không là `sim` |

### Đang chạy từ 24/12/2026: `GET /api/province/overview` (bản rút gọn, chỉ đọc)

Mã ở `backend/src/cuunan/api/routes_communes.py` và `backend/src/cuunan/province/`. Dùng quyền sẵn có `report.view` (cán bộ trực, chỉ huy,
quản trị); chưa có vai tỉnh. Đây là số đếm của **một** bàn trực, chia theo xã của sự vụ, không phải số các xã gửi về.

| Trường | Ý nghĩa |
|---|---|
| `at`, `area_vi` | Giờ đếm; các xã được đếm |
| `source_vi`, `simulated`, `simulated_vi` | Câu nói rõ nguồn số; cờ và câu "dữ liệu tổng hợp hoặc phát lại". Màn hình phải hiện cả hai |
| `overload_rule` | `min_p1_unassigned` 3, `min_ratio` 0,5 `[Mục tiêu]`, `text_vi` |
| `communes[]` | Mỗi xã của địa bàn một hàng, kể cả xã có 0 ca. Xã quá tải xếp trước, rồi tới số P1 chưa có đội |
| `unknown` | Hàng "Chưa rõ xã", `commune_code` và `overload` là `null` |
| `totals` | Tổng các hàng ở trên, bằng `numbers` của `/api/reports/sitrep` cùng lúc |

Mỗi hàng: `commune_code`, `commune_name`, `open`, `by_priority` (`P1`, `P2`, `P3`, `CHO_NGUOI_DUYET`), `not_rated`, `level_hidden`, `p1_unassigned`
(gồm ca đã đề nghị cấp trên hỗ trợ), `p1_escalated`, `overload` (`overloaded`, `p1_unassigned`, `p1_open`, `ratio`, `text_vi`).
`level_hidden` khác 0 chỉ khi bật đánh giá độc lập và người xem chưa chốt mức ca đó.

Tài khoản theo xã chỉ có hàng của các xã mình; tổng chỉ cộng các hàng đó. Sự vụ có vị trí mâu thuẫn mà xã nằm ngoài tài khoản thì vào hàng
"Chưa rõ xã". Không có mã sự vụ, mã phiếu, tọa độ hay chữ của tin.

## 2. Thứ tự xử lý

- **Tiếp quản**: kiểm vai và phạm vi → đọc `CommuneLinkStatus` → cập nhật có điều kiện (duy nhất một tiếp quản hiệu lực mỗi xã) → ghi
  nhật ký → phát `province.takeover` → đóng các kết nối SSE có phạm vi bị ảnh hưởng.
- **Duyệt phương án của tỉnh** (điểm của F14): kiểm vai → luật phạm vi điều động → POL-004 → điểm dừng duyệt tiếp tục → chuyển
  `ESCALATED → ASSIGNED` (hoặc `PROPOSED → ASSIGNED` với sự vụ của xã bị tiếp quản) → đề nghị liên quan sang `da_dieu_doi` → phát
  `support.status` tới bàn trực xã.
- **Xuất tổng quan**: kiểm vai → dựng lại từ bản xem trước (cùng `overview_id`) → luật xuất tổng quan → ghi tệp → ghi nhật ký.

## 3. Sự kiện SSE

| Sự kiện | Khi nào | Dữ liệu | Ai nhận |
|---|---|---|---|
| `province.overload` | Xã được đánh dấu hoặc bỏ dấu quá tải | `OverloadStatus` | Vai tỉnh của tỉnh đó |
| `province.link` | Trạng thái kết nối của xã đổi | `CommuneLinkStatus` | Vai tỉnh của tỉnh đó |
| `province.takeover` | Tiếp quản bắt đầu hoặc kết thúc | `Takeover` | Vai tỉnh và vai xã của xã đó |
| `province.support` | Đề nghị mới hoặc đổi trạng thái | `SupportRequest` | Vai tỉnh |
| `province.support_alert` | Đề nghị chưa nhận quá 5 phút `[Mục tiêu]` | `request_id`, `incident_id`, thời gian chờ | Vai tỉnh |
| `support.status` | Đề nghị của xã đổi trạng thái | `request_id`, `incident_id`, `status`, lý do trả lại | Vai xã của xã đó |
| `province.heatmap` | Gộp mỗi 2 giây `[Mục tiêu]` khi có thay đổi | Danh sách ô đổi | Vai tỉnh |
| `province.takeover_stale` | Xã đã ở `ket_noi` quá 15 phút `[Mục tiêu]` mà tiếp quản còn hiệu lực | `takeover_id`, `commune_code`, thời điểm có kết nối lại | Vai tỉnh của tỉnh đó |
| `province.handover_reminder` | Bản bàn giao chưa xác nhận quá 15 phút `[Mục tiêu]` | `handover_id` | Vai tỉnh |
| `province.whatif` | Lần chạy đổi trạng thái | `run_id`, `status` | Người chạy |

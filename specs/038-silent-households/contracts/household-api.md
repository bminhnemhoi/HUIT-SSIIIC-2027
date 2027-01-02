# Hợp đồng HTTP: sổ hộ, hàng rà soát, độ phủ, tầng vùng

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Mọi điểm cần đăng nhập với vai `truc_xa` hoặc `chi_huy` (F26); không điểm nào công khai. Chạy OFFLINE.

| Phương thức, đường dẫn | Vai | Thân yêu cầu | Trả về | AC |
|---|---|---|---|---|
| `GET /api/households/review?page=&size=` | `truc_xa`, `chi_huy` | — | `{rows: ReviewRow[], total, computed_at}` theo thứ tự research.md R-02 | AC-F38-02, AC-F38-09, AC-F38-10 |
| `GET /api/households/coverage` | `truc_xa`, `chi_huy` | — | `Coverage` | AC-F38-05, AC-F38-16, AC-F38-17 |
| `GET /api/households/map` | `truc_xa`, `chi_huy` | — | GeoJSON điểm hộ trong vùng ngập và hộ ngoài ảnh vệ tinh: `household_id`, `thon`, `members`, `state`, `cannot_self_move`, `location_resolution`, `outside_image` (chưa biết có ngập) | AC-F38-18 |
| `GET /api/silence-cells` | `truc_xa`, `chi_huy` | — | GeoJSON ô: các trường `SilenceCell` | AC-F38-06 |
| `POST /api/households/{id}/status` | `truc_xa`, `chi_huy` | `{state, source, note}` | `HouseholdStatus` | AC-F38-23, AC-F38-25 |
| `POST /api/households/status:bulk` | `truc_xa`, `chi_huy` | `{household_ids[], state: "da_so_tan", source: "diem_so_tan"}` | `{updated[], unknown_ids[]}` | AC-F38-24 |
| `POST /api/households/{id}/check` | `truc_xa`, `chi_huy` | `{note}` | `{incident_id, created: bool}` | AC-F38-03, AC-F38-12 |
| `POST /api/silence-cells/{cell_id}/check` | `truc_xa`, `chi_huy` | `{note}` | `{incident_id, created: bool}` | AC-F38-19 |
| `GET /api/incidents/{id}/household-candidates` | `truc_xa`, `chi_huy` | — | tối đa 5 hộ gần nhất: `household_id`, `thon`, `distance_m` | AC-F38-21 |
| `POST /api/incidents/{id}/household-link` | `truc_xa`, `chi_huy` | `{household_id}` | `HouseholdLink` | AC-F38-21 |
| `DELETE /api/incidents/{id}/household-link/{household_id}` | `truc_xa`, `chi_huy` | `{reason}` | `{restored_state}` | AC-F38-22 |
| `POST /api/households/episode:close` | `chi_huy` | `{note}` | `{episode_id}` | AC-F38-15 |

Lỗi: 401 chưa đăng nhập; 403 sai vai (thông báo tiếng Việt); 404 mã hộ, mã ô hoặc sự vụ không có; 409 khi đặt trạng thái
không hợp lệ (ví dụ `o_lai_an_toan` cho hộ đang có sự vụ mở: trả cảnh báo mâu thuẫn, không ghi).

## Đường ghi của `doi_truong` qua F15

Các điểm trong bảng trên chỉ nhận `truc_xa` và `chi_huy`; `doi_truong` bị từ chối khi gọi thẳng vào chúng (AC-F38-25). Riêng
việc ghi "đã kiểm tra" từng nhà có một đường thứ hai, do F15 giữ ở `POST /api/cards/{card_id}/households/{household_id}/checked`
(task-card-api.md mục 4 của F15). Đường này không thêm điểm HTTP nào vào F38; F15 gọi `record_status` của dịch vụ sổ hộ với
`state = da_kiem_tra`, `source = doi_danh_dau`, `actor_id` là mã đội trưởng, `incident_id` là sự vụ của thẻ (AC-F38-26). Ba ràng buộc:

1. F15 chỉ gọi `record_status` qua giao diện công khai của dịch vụ sổ hộ; không ghi hay sửa sổ, kho hay nhật ký của F38 trực tiếp
   (AC-F38-26).
2. Chỉ `doi_truong` của đúng đội được giao sự vụ chứa hộ đó ghi được. Vai khác, đội khác hoặc người của thẻ đã thu hồi bị từ chối:
   sổ hộ không đổi, nhật ký ghi lý do (sai vai hoặc sai đội), thông báo tiếng Việt (AC-F38-27). `record_status` tự kiểm điều này
   với nguồn `doi_danh_dau`, không chỉ dựa vào kiểm tra của F15. `chi_huy` không đi đường này, vì đã ghi được qua điểm của F38.
3. Ghi lặp "đã kiểm tra" cho cùng hộ và cùng thẻ không tạo sự kiện thứ hai; trả trạng thái hiện tại (AC-F38-28; quy tắc ở
   contracts/check-incident.md mục "Hai đường cùng nguồn `doi_danh_dau`").

Dòng quyền cho `doi_truong` ghi qua đường này là việc nhờ F26; F38 không sửa spec F26.

Mọi trả lời không chứa tên người hay số điện thoại (AC-F38-08).

# Hợp đồng HTTP: sổ hộ, hàng rà soát, độ phủ, tầng vùng

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Mọi điểm cần đăng nhập với vai `truc_xa` hoặc `chi_huy` (F26); không điểm nào công khai. Chạy OFFLINE.

| Phương thức, đường dẫn | Vai | Thân yêu cầu | Trả về | AC |
|---|---|---|---|---|
| `GET /api/households/review?page=&size=` | `truc_xa`, `chi_huy` | — | `{rows: ReviewRow[], total, computed_at}` theo thứ tự research.md R-02 | AC-F38-02, AC-F38-09, AC-F38-10 |
| `GET /api/households/coverage` | `truc_xa`, `chi_huy` | — | `Coverage` | AC-F38-05, AC-F38-16, AC-F38-17 |
| `GET /api/households/map` | `truc_xa`, `chi_huy` | — | GeoJSON điểm hộ trong vùng ngập: `household_id`, `state`, `cannot_self_move`, `location_resolution` | AC-F38-18 |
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

Mọi trả lời không chứa tên người hay số điện thoại (AC-F38-08).

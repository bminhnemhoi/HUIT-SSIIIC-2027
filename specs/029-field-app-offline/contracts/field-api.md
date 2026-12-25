# Hợp đồng: điểm HTTP của ứng dụng hiện trường (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Router `backend/src/cuunan/api/field.py`, gắn vào ứng dụng ở `backend/src/cuunan/api/main.py`. Vai lấy từ phân quyền của F26.
Các điểm của máy đội xác thực bằng chữ ký của máy đã đăng ký (research.md R-06) cộng phiên của F26 khi còn hiệu lực; thao tác
trong lô được kiểm chữ ký từng cái. Mọi thông báo lỗi bằng tiếng Việt có dấu. Không điểm nào trả số liên lạc cho máy không được
giao sự vụ.

| Phương thức, đường dẫn | Ai gọi | Thân yêu cầu | Trả về | Lỗi |
|---|---|---|---|---|
| `POST /api/field/devices` | `chi_huy`, `quan_tri` (đăng ký máy cho thành viên) | `team_id`, `member_id`, `public_key` | `FieldDevice` (201) | 400 khóa không hợp lệ; 409 thành viên đã có máy hoạt động (phải thu hồi trước) |
| `POST /api/field/devices/{device_id}:revoke` | `chi_huy`, `quan_tri` | `reason` | `FieldDevice` ở `revoked` | 404; 409 đã thu hồi |
| `POST /api/field/devices/{device_id}/location-sharing` | máy của chính thành viên | `enabled` | `FieldDevice` | 401 chữ ký sai; 403 máy đã thu hồi |
| `GET /api/field/cards` | máy đội | — | Thẻ nhiệm vụ của đội (trường liên lạc chỉ có với sự vụ đang giao cho đội) | 401; 403 máy đã thu hồi (kèm `wipe_all = true`) |
| `POST /api/field/sync` | máy đội | Mục 3 của data-model.md | Kết quả từng thao tác, thẻ mới, danh sách `purge`, `wipe_all`, `server_now` | 401 chữ ký lô sai; 403 máy đã thu hồi; thao tác lỗi từng cái nằm trong `results`, không làm hỏng cả lô |
| `POST /api/field/photos` | máy đội | `photo_id`, `incident_id`, `taken_at_device`, `lat`, `lon`, tệp ảnh | `EvidenceItem` (201) hoặc kết quả cũ khi `photo_id` đã thấy | 413 quá giới hạn; 409 sự vụ không còn giao cho đội; 403 máy đã thu hồi |
| `POST /api/field/track` | máy đội | Danh sách `TeamTrackPoint` | Số điểm đã nhận | 409 chưa bật chia sẻ vị trí hoặc không có nhiệm vụ đang tới hay đã tới (điểm bị bỏ, không lưu) |
| `GET /api/field/conflicts` | `truc_xa`, `chi_huy` | — | Các `FieldConflict` đang mở kèm hai phía | — |
| `POST /api/field/conflicts/{conflict_id}:resolve` | `truc_xa`, `chi_huy` | `decision` (`apply` \| `ignore` \| `evidence`), `reason` | `FieldConflict` đã xử lý; với `apply` kèm trạng thái sự vụ mới | 403 vai khác; 409 đã xử lý; 422 `apply` không còn hợp lệ (kèm `reason_vi`) |
| `GET /api/field/silence` | `truc_xa`, `chi_huy` | — | Các `TeamSilenceAlert` chưa đóng | — |
| `POST /api/field/silence/{alert_id}:checked` | `truc_xa`, `chi_huy` | `result`, `note` | `TeamSilenceAlert` đã đóng | 409 đã đóng |
| `GET /api/field/teams/{team_id}/track` | `truc_xa`, `chi_huy` | `since` | Vệt vị trí của đội trong nhiệm vụ hiện tại | 403 vai khác |

## Phần đã chạy trước ứng dụng (24/12/2026)

Bản nhỏ của nhắc im lặng đã có ở bàn trực, theo quyết định của Vai A ngày 24/12/2026; hợp đồng ở
`specs/001-domain-state-machine/contracts/http-state-surface.md` mục 5. Khi làm T033, hai điểm `/api/field/silence` ở trên
đọc và ghi cùng dữ liệu đó (`backend/src/cuunan/service/team_contact.py`), không giữ danh sách thứ hai.

Lần bấm của đội đã bị rút lệnh được giữ lại (`late_reports` của sự vụ) và lần bấm gửi lại được trả lời như cũ sau khi máy chủ
khởi động lại (`backend/src/cuunan/service/team_presses.py`, cùng hợp đồng, mục 6). Khi làm T024, mục xung đột thay cho
`late_reports`.

## Sự kiện trên luồng SSE hiện có

- `field.conflict` với `{conflict_id, incident_id, team_id}` khi có mục xung đột mới hoặc vừa được xử lý.
- `team.silent` với `{alert_id, team_id, incident_id, minutes}` khi có nhắc mới; `team.silent_checked` khi đóng.
- `team.track` với `{team_id, lat, lon, measured_at}` tối đa một lần mỗi 30 giây mỗi đội, cho lớp vệt trên bản đồ của F12.

## Thứ tự xử lý một lô đồng bộ

1. Kiểm chữ ký lô và trạng thái máy; máy đã thu hồi thì trả 403 kèm `wipe_all = true`, không xử lý thao tác nào.
2. Tính độ lệch đồng hồ (research.md R-04).
3. Với từng thao tác theo `seq`: đã thấy `action_id` thì trả kết quả cũ; chưa thấy thì kiểm chữ ký, kiểm quyền tại giờ bấm, phân
   loại theo research.md R-05, áp hoặc tạo mục xung đột, ghi `FIELD:ACTION` (và `FIELD:CONFLICT` khi cần).
4. Tính danh sách `purge` cho các thẻ máy đang giữ (`known_cards`) và thẻ mới.
5. Ghi `last_sync_at`.

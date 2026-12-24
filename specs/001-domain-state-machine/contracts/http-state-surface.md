# Hợp đồng: bề mặt HTTP và SSE chịu ảnh hưởng của F01

**Plan**: [../plan.md](../plan.md)

F01 không sở hữu endpoint nào ở GĐ0; mục này ghi những gì bên ngoài nhìn thấy khi lõi miền đổi hành vi, để
F12, F13, F14 và kiểm thử đầu–cuối (Playwright) không bị bất ngờ.

## 1. Mã lỗi (có sẵn, không đổi)

Ánh xạ ở `backend/src/cuunan/api/main.py:66-86`:

| Lỗi trong lõi miền | HTTP | Thân trả về |
|---|---|---|
| `TransitionError` (là `ValueError`), lỗi kiểm tra Pydantic (`ValidationError` là `ValueError`) | 409 | `{"detail": "<thông điệp tiếng Việt>"}` |
| `PermissionError`, `PolicyViolationError` | 403 | `{"detail": …}`; lỗi chính sách thêm `verdict`, `rules` |
| không tìm thấy sự vụ | 404 | văn bản "không tìm thấy: …" |

## 2. Thay đổi hành vi ở GĐ0

| Điểm | Trước | Sau |
|---|---|---|
| `POST /api/incidents/{incident_id}/location` với tọa độ ngoài vùng hoạt động | 200, sự vụ nhận tọa độ | 409, `detail` có "ngoài địa bàn"; sự vụ không đổi (có từ PR #46) |
| `POST /api/messages` có ghim ngoài vùng | sự vụ có tọa độ sai, có thể được đề xuất điều đội | 201, có mã phiếu; sự vụ ở `NEED_INFO`; `location.in_area` là `false`, tọa độ giữ để người trực xác minh nhưng không vào phương án nào; người dân nhận mẫu `HOI_VI_TRI` (có từ PR #46; tin còn tên xã trong địa bàn cũng vào `NEED_INFO`, vị trí mang sẵn xã để người trực ghim tay: Vai A duyệt 22/12/2026, T018 đóng) |
| `POST /api/dispatch/propose` khi P1 không có đội | sự vụ chuyển `ESCALATED` (tác nhân hệ thống) | sự vụ ở lại `TRIAGED`, nằm trong `unassigned` của phương án; phát SSE `alert` |
| Tin mới làm xếp lại sự vụ P1 do hệ thống xếp | mức có thể tụt xuống P2, P3 | mức giữ P1; `rationale_vi` ghi đề xuất hạ mức |

Sự kiện SSE mới trên kênh `GET /api/events`:

```text
event: alert
data: {"kind": "P1_KHONG_DU_DOI", "incident_id": "inc_…", "plan_id": "plan_…", "message_vi": "…"}
```

Đã có từ PR #46 (merge `756a361`): `message_vi` nói rõ GĐ0 chưa có lệnh đề nghị cấp trên trong hệ thống, người chỉ huy
đề nghị qua kênh chỉ huy. Loại `P1_QUA_HAN` (có sẵn) giữ nguyên. `web/src/lib/events.tsx` (112-128) thêm nhánh cho loại mới: thông báo
nổi tối thiểu "P1 chưa có đội xã phù hợp" kèm mã phiếu (T011); phần hiển thị đầy đủ trong bảng điều động thuộc F14.

## 3. Endpoint mới ở GĐ1 (F14 làm giao diện)

| Phương thức, đường dẫn | Vai trò | Thân yêu cầu | Chuyển | Lỗi |
|---|---|---|---|---|
| `POST /api/incidents/{incident_id}/escalate` | `chi_huy` | `{"reason": str}` (bắt buộc) | `TRIAGED → ESCALATED` | 403 nếu không phải chỉ huy; 409 nếu sai trạng thái |
| `POST /api/incidents/{incident_id}/return-to-queue` | `chi_huy` | `{"reason": str}` | `ESCALATED → TRIAGED` | như trên |
| `POST /api/incidents/{incident_id}/resolve` | người (mọi vai trò) | `{"reason": str}` | `ESCALATED → RESOLVED` | 409 nếu sai trạng thái |
| `POST /api/incidents/{incident_id}/recall` | `chi_huy` | `{"reason": str, "team_id": str \| null}` | `ASSIGNED → TRIAGED` | xem mục 4 |

Mỗi endpoint gọi một phương thức của `CommandCenter` (`escalate()`, `return_to_queue()`, `resolve_escalated()`),
phương thức này gọi `transition()`; endpoint không tự đổi trạng thái. Kiểu TypeScript sinh lại bằng
`pnpm gen:api`.

## 4. Thu hồi lệnh giao đội (T058, 24/12/2026)

`POST /api/incidents/{incident_id}/recall`, vai `chi_huy`, thân `{"reason": "…", "team_id": "…"}`.

- `reason`: bắt buộc, tối đa 500 ký tự. `team_id`: đội màn hình đang hiện, nên gửi kèm; bỏ trống thì không kiểm.
- 200: chi tiết sự vụ như `GET /api/incidents/{incident_id}`: `state` là `TRIAGED`, mức giữ nguyên, `assigned_team_id` rỗng.
- 403 `{"detail", "op": "incident.recall"}`: không phải người chỉ huy. 404: không có sự vụ. 422: thiếu trường `reason`.
- 409 `{"detail"}`: lý do trống; đội đã bấm "Nhận" (câu lỗi chỉ sang nút "Không tiếp cận được" của thẻ); sự vụ không còn lệnh
  chờ nhận; hoặc sự vụ đã sang đội khác so với `team_id`.
- Sự kiện: `incident.upserted` của sự vụ và `card.revoked` `{"card_id", "team_id", "reason": "chỉ huy thu hồi lệnh"}`. Lý do người
  chỉ huy gõ chỉ nằm trong nhật ký, không gửi cho đội hay người dân.
- Người báo từng nhận "đã giao đội" nhận một tin `PHAN_CONG_LAI` (mẫu đã duyệt).

Nút trên web: chỉ hiện với `chi_huy` khi `state` là `ASSIGNED`; mở ô nhập lý do, khóa nút khi ô trống, rồi hỏi lại một lần.

## 5. Đội im lặng và kết quả gọi đội (F29 AC-F29-03, AC-F29-15; 24/12/2026)

Máy chỉ báo, không đổi trạng thái, đội hay lệnh. Mỗi lệnh một lần báo ở mỗi mốc; đội có tin rồi im lặng tiếp thì báo lại.

- Sự kiện `alert`: `{"kind": "DOI_IM_LANG", "incident_id", "team_id", "alert_id", "message_vi"}`, sau đó một `incident.upserted`.
- Mỗi sự vụ (`GET /api/incidents`, `GET /api/incidents/{incident_id}`, `incident.upserted`) có thêm hai trường:
  - `team_silence`: `null`, hoặc `{"alert_id", "team_id", "stage", "silent_since", "raised_at", "checked_at", "check_result"}`;
    `stage` là `chua_nhan` (chưa bấm "Nhận") hoặc `dang_lam` (đã nhận mà không có tin). Còn sau khi tải lại trang.
  - `teams_held_off`: mã các đội vừa bị thu hồi lệnh của sự vụ này, chưa được máy đề xuất lại cho tới khi có tin của đội.
    Người chỉ huy vẫn tự đổi sang đội đó được.
- `POST /api/teams/{team_id}/contact`, vai `truc_xa` hoặc `chi_huy`, thân `{"result": "lien_lac_duoc" | "khong_lien_lac_duoc"}`.
  - 200: `{"team_id", "result", "checked_at", "alerts_closed", "incidents_held_off"}`. Gọi được: đóng lần báo và đội lại được đề
    xuất. Không gọi được: lần báo còn mở kèm `check_result`, không báo lại.
  - 403 `{"detail", "op": "team.contact"}`: sai vai, hoặc đội chỉ dính sự vụ của xã khác (chế độ đăng nhập); 404: không có đội;
    422: `result` lạ.

Trên web: nhãn "Đội im lặng" ở sự vụ khi `team_silence` khác `null`, hai nút "Đã liên lạc được" và "Gọi chưa được", cạnh nút
"Thu hồi lệnh" (mục 4) với người chỉ huy khi `stage` là `chua_nhan`.

## 6. Nút bấm muộn của đội đã bị rút lệnh (F29 AC-F29-02; 24/12/2026)

`POST /api/teams/{team_id}/status`, và nút trong ứng dụng nhắn tin, khi lệnh của đội cho sự vụ đó đã bị rút:

- Sự vụ, đội và lệnh không đổi. "Đã an toàn" bấm muộn không bao giờ đóng sự vụ.
- Đội nhận 409 `{"code": "TEAM:BAO_MUON", "message_vi"}`, không kèm số liệu của sự vụ. Bấm lại đúng nút đó: cùng câu trả lời,
  không ghi thêm.
- Nhật ký có một `TEAM:BAO_MUON`. Sự kiện `alert`: `{"kind": "DOI_BAO_MUON", "incident_id", "team_id", "message_vi"}`, sau đó một
  `incident.upserted`.
- Sự vụ có thêm `late_report_count` (mọi danh sách) và `late_reports` (chi tiết): mảng
  `{"report_id", "card_id", "team_id", "actor_id", "status", "at", "note"}`, cũ trước. `note` đã che số điện thoại và xóa theo hạn
  lưu của sự vụ.
- Đội vừa bấm là đội còn liên lạc được, nên hết bị giữ lại khi đề xuất. Riêng "Không tiếp cận được" thì lần đề xuất sau ưu
  tiên đội khác.

Trên web: chi tiết sự vụ có mục "Đội cũ báo muộn" khi `late_reports` khác rỗng, và nhãn ở danh sách khi `late_report_count` lớn
hơn 0. Bàn trực gọi đội rồi tự quyết; không có nút áp lần bấm muộn vào sự vụ.

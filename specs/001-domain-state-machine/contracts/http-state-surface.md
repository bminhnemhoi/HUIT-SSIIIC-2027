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

## 3. Endpoint mới ở GĐ1 (đề xuất, F14 làm giao diện)

| Phương thức, đường dẫn | Vai trò | Thân yêu cầu | Chuyển | Lỗi |
|---|---|---|---|---|
| `POST /api/incidents/{incident_id}/escalate` | `chi_huy` | `{"reason": str}` (bắt buộc) | `TRIAGED → ESCALATED` | 403 nếu không phải chỉ huy; 409 nếu sai trạng thái |
| `POST /api/incidents/{incident_id}/return-to-queue` | `chi_huy` | `{"reason": str}` | `ESCALATED → TRIAGED` | như trên |
| `POST /api/incidents/{incident_id}/resolve` | người (mọi vai trò) | `{"reason": str}` | `ESCALATED → RESOLVED` | 409 nếu sai trạng thái |

Mỗi endpoint gọi một phương thức của `CommandCenter` (`escalate()`, `return_to_queue()`, `resolve_escalated()`),
phương thức này gọi `transition()`; endpoint không tự đổi trạng thái. Kiểu TypeScript sinh lại bằng
`pnpm gen:api`.

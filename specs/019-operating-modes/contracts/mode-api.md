# Hợp đồng: API chế độ vận hành (F19, GĐ1)

Mọi chuỗi trả về là tiếng Việt có dấu. Danh tính người gọi lấy từ `X-Actor-Id`, `X-Actor-Role` ở bản demo (`get_actor`,
`backend/src/cuunan/api/deps.py`); khi F26 có đăng nhập thì lấy từ phiên đăng nhập, hợp đồng này không đổi.

## `GET /api/mode`

Không cần danh tính (mọi màn hình đều hiện nhãn chế độ).

```json
{
  "mode": "OFFLINE",
  "mode_note": "",
  "changed_at": "2025-11-19T07:00:00+07:00",
  "changed_by": "system:khoi-dong",
  "kind": "khoi_dong",
  "reason": "chế độ cấu hình khi khởi động",
  "upgrade_suggested": false,
  "allowed": {"ha": ["truc_xa", "chi_huy", "quan_tri"], "nang": ["chi_huy", "quan_tri"]}
}
```

`allowed` cho giao diện biết hiện công tắc với vai nào; quyền thật vẫn do POL-013 quyết ở `POST`.

## `POST /api/mode`

Cần `X-Actor-Id`, `X-Actor-Role`. Thân là `ModeChangeRequest` (data-model.md mục 2):

```json
{"from_mode": "OFFLINE", "to_mode": "ONLINE", "reason": "Mạng hội trường đã ổn định, chỉ huy cho dùng mô hình đám mây"}
```

| Mã | Khi nào | Thân trả về | Bản ghi nhật ký |
|---|---|---|---|
| 200 | đổi thành công | như `GET /api/mode` | `MODE:DOI` |
| 200 | `to_mode` trùng chế độ hiện tại | như `GET /api/mode` | không có |
| 401 | thiếu danh tính | `{"detail": "thiếu X-Actor-Id / X-Actor-Role (bản demo)"}` | không có |
| 403 | POL-013 không cho phép | `{"detail": "<lời từ chối của luật>"}` | `POLICY:CHAN` (do cổng chính sách ghi) |
| 409 | `from_mode` khác chế độ hiện tại | `{"detail": "Chế độ đã được đổi sang <mode> trước lệnh này", "mode": "<mode>"}` | `MODE:XUNG_DOT` |
| 422 | thân sai hợp đồng (lý do quá ngắn, chế độ lạ) | lỗi kiểm tra của FastAPI | không có |

## Sự kiện `mode.changed` trên `GET /api/events`

```text
event: mode.changed
data: {"mode": "ONLINE", "from_mode": "OFFLINE", "changed_at": "…", "changed_by": "human:cb-chihuy-01:chi_huy",
       "kind": "tay", "reason": "…", "mode_note": ""}
```

Phát một lần cho mỗi lần đổi thành công, cả tay lẫn tự động.

## Sự kiện `mode.suggestion` trên `GET /api/events` (User Story 4, thêm khi cài đặt T020)

```text
event: mode.suggestion
data: {"upgrade_suggested": true, "mode": "OFFLINE"}
```

Phát mỗi khi cờ `upgrade_suggested` lật: bật khi bộ theo dõi đã hạ về OFFLINE và mọi lời dò từ lần lỗi cuối tới nay
đều thành công trong `mode_upgrade_stable_min` phút; tắt khi một lời dò lại lỗi trước khi người bấm nâng. Một lần đổi
chế độ bất kỳ tự tắt cờ, và sự kiện `mode.changed` của lần đổi đó là đủ, không có thêm `mode.suggestion`. Sự kiện không
đổi chế độ và không ghi nhật ký; người chỉ huy hoặc quản trị vẫn phải gửi `POST /api/mode` để nâng.

## Trường mới ở `GET /health`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `mode` | str | đã có; từ GĐ1 đọc `ModeState` thay `Settings.mode` |
| `mode_note` | str | mới; rỗng, hoặc "không có mô hình đám mây" khi ONLINE hay DEGRADED mà không có máy khách đám mây |
| `mode_changed_at` | str | mới; giờ đổi gần nhất |

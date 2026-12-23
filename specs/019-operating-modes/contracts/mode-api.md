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
  "simulated_outage": false,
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

## `POST /api/mode/simulate-outage` (User Story 4, T022)

Công tắc diễn tập mất mạng. Cần danh tính có quyền `mode.raise` (chỉ huy, quản trị): người bật giữ được hệ thống ở
OFFLINE nên phải là người nâng lại được. Thân: `{"on": true}` hoặc `{"on": false}`.

Khi bật, nhịp dò của bộ theo dõi kết nối coi như lỗi và không gọi ra ngoài, nên sau `mode_probe_failures` nhịp (mặc
định 3 nhịp, 15 giây một nhịp) hệ thống tự hạ OFFLINE đúng đường của AC-F19-03; lý do của `MODE:DOI` ghi "(mô phỏng
diễn tập)" và `mode_note` ghi "đang mô phỏng mất mạng (diễn tập)". Không đặt `CUUNAN_MODE_PROBE_URL` vẫn dùng được.
Tắt công tắc không nâng chế độ: người chỉ huy hoặc quản trị vẫn nâng bằng `POST /api/mode`. Làm mới dữ liệu demo tắt
công tắc; khởi động lại máy chủ cũng vậy.

| Mã | Khi nào | Bản ghi nhật ký |
|---|---|---|
| 200 | bật hoặc tắt; thân trả về như `GET /api/mode` | `MODE:MO_PHONG` (`on`), chỉ khi trạng thái đổi |
| 403 | vai không có quyền `mode.raise` | `AUTH:TU_CHOI` |
| 409 | không ở chế độ diễn tập (`CUUNAN_DATA_SYNTHETIC=false` hoặc `CUUNAN_CAP_STATUS=Actual`) | không có |

```sh
curl -X POST http://127.0.0.1:8000/api/mode/simulate-outage \
  -H "Content-Type: application/json" -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy" \
  -d '{"on": true}'
```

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
| `mode_note` | str | mới; rỗng, "không có mô hình đám mây" khi ONLINE hay DEGRADED mà không có máy khách đám mây, "đang mô phỏng mất mạng (diễn tập)" khi công tắc diễn tập bật; hai ghi chú nối bằng "; " |
| `mode_changed_at` | str | mới; giờ đổi gần nhất |

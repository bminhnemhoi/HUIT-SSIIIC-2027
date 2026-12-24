# Hợp đồng API: điều khiển phát lại

**Tính năng**: F04 | **Đối chiếu mã**: commit `f79e2cc` (`backend/src/cuunan/api/main.py:273-292`,
`backend/src/cuunan/api/schemas.py:52-55`)

Mọi lời báo cho người dùng là tiếng Việt có dấu. Mã lỗi theo HTTP; thân lỗi là `{"detail": "<lời báo>"}` như
`HTTPException` hiện có.

## GĐ0

### `GET /api/replay` (có)

Trả trạng thái lượt phát (`ReplayStatus`, xem `data-model.md` mục 4) cộng `available` (danh sách kịch bản phát được;
từ 24/12 không có tập giữ riêng).

```json
{"scenario_id": "S1-dong-dak-lak-2025-11", "running": true, "stopping": false, "sent": 12, "total": 77,
 "speed": 60.0, "scenario_time": "2025-11-19T22:41:10+07:00", "max_lag_s": 0.03, "errors": [],
 "available": ["S1-dong-dak-lak-2025-11"]}
```

`stopping` và `max_lag_s` là trường mới (T014, T011). Giá trị trong ví dụ là định dạng, không phải số đo.

### `POST /api/replay/start` (có, đổi hành vi từ chối)

Thân: `ReplayIn` — `scenario` (chuỗi hoặc `null` = kịch bản mặc định), `speed` (0 < speed ≤ 100.000, mặc định 600),
`limit` (≥ 1 hoặc `null`).

| Tình huống | Mã | `detail` |
|---|---|---|
| Bắt đầu được | 200 | (trả `ReplayStatus`) |
| Đang phát một lượt khác | 409 | "đang phát lại một kịch bản khác" (có) |
| Lượt cũ đã được yêu cầu dừng nhưng chưa ngừng hẳn | 409 | "Lượt phát cũ chưa dừng xong, thử lại sau vài giây" (mới, T014) |
| Kho đã có tin của lượt trước, hoặc nhật ký có bản ghi muộn hơn giờ gốc của kịch bản | 409 | "Kho đã có dữ liệu, phát lại sẽ làm đồng hồ lùi. Khởi động lại máy chủ để diễn tập sạch" (mới, T014) |
| Kịch bản không có trong danh mục | 404 | "Không có kịch bản này; danh sách kịch bản có ở GET /api/replay" |
| Kịch bản thuộc tập giữ riêng (`dataset_role` là `giu_rieng`, hoặc có tên trong `eval/FROZEN.md`) | 403 | "Kịch bản này thuộc tập giữ riêng, để dành cho một lần đo. Hãy chọn kịch bản khác"; xét trước khi đọc tin, ghi `REPLAY:TU_CHOI` |
| Kịch bản hỏng | 422 | "Kịch bản … bị hỏng, không đọc được"; chưa tin nào được tiêm |

Sau T014, kho bị từ chối không đổi: không tin nào được tiêm, không bản ghi nhật ký nào được thêm.

### `POST /api/replay/stop` (có, đổi hành vi)

Đặt cờ dừng của lượt hiện tại, chờ tối đa 5 giây. Trả `ReplayStatus`: `running=false` khi luồng đã ngừng;
`running=true, stopping=true` khi chưa (màn Diễn tập hiện "chưa dừng xong").

## GĐ1 (mới)

Mọi lệnh dưới đây và cả `start` đòi vai `chi_huy` hoặc `quan_tri` (Vai A chốt 16/12/2026) và chế độ diễn tập; từ chối
thì trả 403 và ghi một bản ghi `REPLAY:TU_CHOI` với `payload` = `{command, role, reason}` (AC-F04-23). `reason` là
`sai_vai`, `khong_phai_dien_tap` hoặc `tap_giu_rieng` (chỉ với `start`), xét theo thứ tự đó.

Chế độ diễn tập (`CommandCenter.rehearsal_mode`, cập nhật 17/12): dữ liệu trong kho là tổng hợp
(`CUUNAN_DATA_SYNTHETIC`, hoặc đã nạp một kịch bản phát lại) **và** `CUUNAN_CAP_STATUS` không phải `Actual`. Một trong
hai tự khai là vận hành thật thì không phải diễn tập, như POL-011 với lệnh làm mới dữ liệu.

`stop` không bao giờ bị từ chối, vì dừng là hướng an toàn. Ngoài chế độ diễn tập cũng không có lượt phát nào đang chạy
để dừng.

| Lệnh | Thân | Kết quả |
|---|---|---|
| `POST /api/replay/pause` | — | `paused=true`; không tin nào được tiêm; đồng hồ kịch bản đứng |
| `POST /api/replay/resume` | — | phát tiếp với khoảng cách còn lại |
| `POST /api/replay/seek` | `SeekIn` (mới): `to` thời điểm ISO 8601 có múi giờ | tiêm ngay mọi tin trước `to` theo thứ tự rồi phát tiếp; `to` sớm hơn giờ kịch bản hiện tại thì 409 "Không tua lùi được; mở phiên diễn tập mới" |
| `POST /api/replay/session` | `{"confirm": true}` | phiên mới: lưu trữ nhật ký cũ, kho trống, `_seq` giữ nguyên; trả `session_id` mới và băm đầu chuỗi cũ |

Sự kiện SSE `replay` (có): `{"event": "start" | "end", …ReplayStatus}`; GĐ1 thêm `"pause"`, `"resume"`, `"seek"`,
`"session"`.

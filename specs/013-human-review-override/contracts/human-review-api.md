# Hợp đồng API: lệnh của người (F13)

**Ngày**: 2026-12-10 | **Mã nguồn**: `backend/src/cuunan/api/main.py`, `backend/src/cuunan/api/schemas.py`,
`backend/src/cuunan/api/deps.py` | **Đối chiếu**: commit `f79e2cc`

Mọi lệnh ghi cần hai đầu mục danh tính demo (GĐ0; F26 thay bằng đăng nhập ở GĐ1):

| Đầu mục | Giá trị | Lỗi |
|---|---|---|
| `X-Actor-Id` | mã người, tối đa 64 ký tự (ví dụ `truc-xa-b`) | thiếu: 401 "thiếu X-Actor-Id / X-Actor-Role (bản demo)" |
| `X-Actor-Role` | `truc_xa`, `chi_huy`, `doi_truong`, `quan_tri` | sai: 400 "vai trò không hợp lệ: …" |

Mã lỗi dùng chung (bộ xử lý ở `main.py`):

| Mã | Khi nào | Thân |
|---|---|---|
| 403 | lá chắn chính sách chặn | `{"detail": "...", "verdict": "CHAN", "rules": ["POL-001: Hạ mức P1 phải ghi lý do"]}` |
| 403 | tác nhân không được phép (không phải người) | `{"detail": "chỉ con người được duyệt"}` |
| 404 | không có sự vụ | văn bản "không tìm thấy: <mã>" |
| 409 | trạng thái không cho phép, lý do rỗng sau khi cắt khoảng trắng (từ T018), đổi sang đúng mức hiện tại (từ T018) | `{"detail": "<thông báo tiếng Việt>"}` |
| 422 | lược đồ sai (ví dụ lý do ngắn hơn 3 ký tự) | thân lỗi mặc định của khung API |

## GĐ0 (đã có)

### `POST /api/incidents/{incident_id}/review`

Thân (`ReviewDecision`): `{"action": "giu_muc" | "doi_muc" | "bac_bo", "priority": "P1" | "P2" | "P3" | null, "reason": "..."}`

- Chỉ khi sự vụ ở `REVIEW` và trong hàng chờ; nếu không: 409 "sự vụ không ở hàng chờ duyệt".
- `giu_muc` khi mức hiện tại là `CHO_NGUOI_DUYET`, hoặc `doi_muc` thiếu mức: 409 "người duyệt phải chọn P1, P2 hoặc P3".
- Hạ P1: POL-001. Bác bỏ: POL-005, rồi I6 ở `transition()`.
- 200: chi tiết sự vụ sau khi áp quyết định (`incident_view(detail=True)`).

### `POST /api/incidents/{incident_id}/priority`

Thân (`PriorityIn`): `{"priority": "P1" | "P2" | "P3", "reason": "..."}` (lý do 3–500 ký tự)

- Hạ P1 với lý do toàn khoảng trắng: 403 kèm `POL-001` (AC-F13-05). Mức `CHO_NGUOI_DUYET`: 409.
- 200: chi tiết sự vụ; nhật ký có đúng một `PRIORITY_OVERRIDE`.

### `POST /api/incidents/{incident_id}/callback`

Thân (`CallbackIn`): `{"result": "xac_nhan" | "da_an_toan" | "chua_lien_lac_duoc" | "sai_thong_tin", "note": "..."}`

- 200: chi tiết sự vụ. Tác dụng theo kết quả: xem `data-model.md` mục 1.

### `POST /api/incidents/{incident_id}/location`

Thân (`LocationIn`): `{"lat": 8.0–23.5, "lon": 102.0–110.5, "note": "..."}`

- Ngoài khung Việt Nam: 422. Ngoài vùng hoạt động (sau khi F01 thêm kiểm tra vùng): 409; giao diện hiện "Điểm nằm
  ngoài địa bàn: chọn lại" và giữ điểm đã chọn (AC-F13-16).

### `GET /api/reviews`

Trả danh sách mã sự vụ đang chờ duyệt. Chi tiết sự vụ (`GET /api/incidents/{incident_id}`) có thêm `pending_review`
và `ledger`.

## GĐ1 (mới)

| Phương thức và đường dẫn | Thân | Vai trò | Kết quả | Kịch bản |
|---|---|---|---|---|
| `POST /api/incidents/{incident_id}/blind-assessment` | `{"priority": "P2"}` (P1, P2 hoặc P3) | `truc_xa`, `chi_huy` | 200: chi tiết có đề xuất của máy (lúc này mới hiện); bản ghi `BLIND_ASSESSMENT` | AC-F13-04, AC-F13-18 |
| `POST /api/incidents/{incident_id}/blind-assessment/final` | `{"keep": "own", "reason": "..."}` (own hoặc system) | người đã đánh giá | 200; bản ghi `BLIND_REVEAL`; giữ mức thấp hơn P1 của máy thì qua POL-001 | AC-F13-19 |
| `GET /api/blind-assessment/mode` | — | mọi vai (không cần danh tính) | 200: `{"on": …, "since": …, "changed_by_role": …, "source": …}`, trong đó `source` là `cau_hinh`, `cong_tac` hoặc null | AC-F13-29 |
| `POST /api/blind-assessment/mode` | `{"on": true, "reason": "..."}` | chỉ `chi_huy` (vai khác: 403, mã thao tác `blind.mode`, đúng một `AUTH:TU_CHOI`) | 200: trạng thái như GET; bản ghi `BLIND_MODE_ON` hoặc `BLIND_MODE_OFF`; 409 khi thiếu lý do hoặc khi tắt mà cấu hình `CUUNAN_BLIND_ASSESSMENT` đang bật | AC-F13-29 |
| `GET /api/stats/disagreement` | — | `chi_huy`, `quan_tri` | `{"n": …, "agree": …, "rate": …, "human_lower": …, "human_higher": …}`; không có cột theo người | AC-F13-04 |
| `GET /api/automation` | — | mọi vai | `{"state": "DA_DUNG", "since": …, "changed_by_role": …}` (DANG_CHAY hoặc DA_DUNG) | AC-F13-21 |
| `POST /api/automation/stop` | `{"reason": "..."}` | `truc_xa`, `chi_huy` | 200; bản ghi `AUTOMATION_STOP`; sự kiện SSE `automation` | AC-F13-21, AC-F13-22 |
| `POST /api/automation/resume` | `{"reason": "..."}` | chỉ `chi_huy` (vai khác: 403 kèm mã luật do F18 cấp) | 200; bản ghi `AUTOMATION_RESUME` | AC-F13-23 |
| `POST /api/incidents/{incident_id}/escalation/return` | `{"reason": "..."}` | chỉ `chi_huy` | 200; `STATE:ESCALATED->TRIAGED` | AC-F13-24 |
| `PATCH /api/incidents/{incident_id}/fields` | `{"people_count"?: n, "vulnerable"?: [...], "hazards"?: [...], "confirmed"?: ["people_count" \| "location" \| "age" \| "hazard" \| "vulnerable"], "confirmed_marks"?: {trường: dấu}, "reason": "..."}` | `truc_xa`, `chi_huy` | 200; bản ghi `EDIT_FIELDS`; xếp lại có giữ sàn P1. `confirmed` (F20, 24/12/2026): trường có cờ "đọc lại" mà người trực đã đọc lại với người gọi và thấy đúng; không có cờ mở thì 409. Mỗi trường ở `confirmed` phải kèm dấu `reread_marks` của chi tiết sự vụ lúc đọc lại (30/12/2026); thiếu hoặc lệch thì 409 | AC-F13-25, AC-F20-16 |
| `POST /api/incidents/{incident_id}/split` | `{"request_ids": [...], "reason": "..."}` | `truc_xa`, `chi_huy` | 200: `{"source": …, "new": …}`; bản ghi `SPLIT` | AC-F13-26 |
| `POST /api/incidents/{incident_id}/merge` | `{"into": "<mã sự vụ>", "reason": "..."}` | `truc_xa`, `chi_huy` | 200: sự vụ đích; bản ghi `MERGE`; 409 nếu sự vụ nguồn đã có phương án điều động | AC-F13-27 |

## Sự kiện SSE (`GET /api/events`)

- `incident`: như hiện tại; khi bật đánh giá độc lập, sự kiện của ca có thể là P1 không mang mức, điểm, lý do của
  máy cho tới khi người đó gửi mức độc lập (AC-F13-18).
- `automation` (GĐ1, mới): `{"state": …, "since": …}`; bàn trực đổi nhãn "Tự động hóa: …" trong ≤ 5 giây [Mục tiêu].
- `blind_mode` (GĐ1, mới): `{"on": …, "since": …}`; mỗi lần bật hoặc tắt một sự kiện, không kèm lý do (AC-F13-29).

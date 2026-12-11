# Hợp đồng API: F09 — Gộp trùng và gộp cụm sự vụ

**Ngày**: 2026-12-10 | **Plan**: [../plan.md](../plan.md) | **Đối chiếu mã**: commit `f79e2cc`

Theo mẫu các lệnh của người đã có ở `backend/src/cuunan/api/main.py` (`/review`, `/priority`, `/callback`,
`/location`): danh tính lấy từ tiêu đề `X-Actor-Id` và `X-Actor-Role` (`backend/src/cuunan/api/deps.py`), lỗi
nghiệp vụ ánh xạ sẵn. Mọi ví dụ là dữ liệu tổng hợp.

## Mã lỗi dùng chung

| Mã | Khi nào | Nguồn |
|---|---|---|
| 400 | `X-Actor-Role` không phải vai trò hợp lệ | `deps.py` (đã có) |
| 401 | Thiếu `X-Actor-Id` hoặc `X-Actor-Role` | `deps.py` (đã có) |
| 403 | Vai trò không phải `truc_xa` hoặc `chi_huy` (`PermissionError`); luật chính sách chặn (`PolicyViolationError`) | Ánh xạ đã có |
| 404 | Không có sự vụ (`NotFoundError`) | Ánh xạ đã có |
| 409 | Vi phạm nghiệp vụ (`ValueError`): tin không thuộc sự vụ, sự vụ chỉ có một tin, gộp sự vụ đang điều động | Ánh xạ đã có |
| 422 | Thân lệnh sai hợp đồng (thiếu lý do, lý do quá ngắn) | Kiểm hợp đồng của khung API |

## POST `/api/incidents/{incident_id}/split` (GĐ0)

Tách một tin khỏi sự vụ `incident_id` sang sự vụ mới.

Thân (`SplitIn`):

```json
{ "report_id": "S1-0031", "reason": "Gọi lại: đây là nhà bên cạnh, khác hộ" }
```

Trả về 200:

```json
{
  "origin": { "incident_id": "inc-1a2b3c4d5e", "ticket_code": "K7QH2M", "report_count": 2, "priority": "P1" },
  "new": { "incident_id": "inc-7f8e9d0c1b", "ticket_code": "P4WX8N", "state": "TRIAGED", "priority": "P2" },
  "warnings": ["Vị trí sự vụ gốc giữ nguyên vì đang điều động"]
}
```

- `warnings` rỗng khi sự vụ gốc chưa vào quá trình điều động.
- Sau khi trả về, lõi phát sự kiện cập nhật cho cả hai sự vụ qua luồng sự kiện hiện có.
- Hàng chờ nhận sự vụ mới như mọi sự vụ khác.
- Tin "đã nhận yêu cầu" với mã phiếu mới đi qua `_send` (mẫu đã duyệt, POL-002) khi tin có liên lạc.

Lỗi riêng:

| Trường hợp | Mã |
|---|---|
| `report_id` không thuộc sự vụ (kể cả đã bị tách trước đó) | 409 |
| Sự vụ chỉ có một tin | 409 |
| Vai trò `doi_truong` hoặc `quan_tri` | 403 |
| Thiếu danh tính | 401 |
| Thiếu `reason` hoặc `reason` ngắn hơn 3 ký tự | 422 |

## POST `/api/incidents/{incident_id}/merge` (GĐ1)

Gộp tay sự vụ `absorb_incident_id` vào sự vụ `incident_id` (sự vụ giữ lại).

Thân (`MergeIncidentsIn`):

```json
{ "absorb_incident_id": "inc-2c3d4e5f6a", "reason": "Đã gọi lại người báo: cùng nhà bà H." }
```

Trả về 200:

```json
{
  "kept": { "incident_id": "inc-1a2b3c4d5e", "ticket_code": "K7QH2M", "report_count": 4, "priority": "P1" },
  "absorbed": { "incident_id": "inc-2c3d4e5f6a", "ticket_code": "R2TB6C", "state": "REJECTED" }
}
```

Lỗi riêng:

| Trường hợp | Mã |
|---|---|
| Hai sự vụ trùng nhau | 409 |
| Sự vụ bị gộp không ở `TRIAGED` hoặc `REVIEW` (ví dụ đang điều động) | 409 |
| Vai trò khác `truc_xa`, `chi_huy` | 403 |

Tra cứu mã phiếu cũ (`R2TB6C`) ở cổng người dân trả trạng thái của sự vụ giữ lại kèm câu "đã gộp vào K7QH2M".

## Trường mới trong chi tiết sự vụ và hàng đợi (GĐ0)

`GET /api/incidents/{incident_id}` và từng dòng của `GET /api/incidents` thêm:

```json
{
  "possible_duplicates": [
    {
      "incident_id": "inc-9b8a7c6d5e",
      "ticket_code": "M3YD9F",
      "score": 0.62,
      "kind": "KHAC_NGUOI",
      "reasons": ["cùng thôn Mỹ Xuân", "khác người được nêu: ông T., anh K."],
      "msg_id": "S1-0040",
      "flagged_at": "2025-11-19T21:40:00+07:00"
    }
  ],
  "split_from": null
}
```

Hàng đợi chỉ cần số cờ và mã phiếu đầu tiên để hiện nhãn "có thể trùng"; chi tiết sự vụ hiện đủ danh sách. Nhật
ký của sự vụ (khóa `ledger` đã có) có thêm các bản ghi `DEDUP_FLAG`, `SPLIT`, `MANUAL_MERGE`.

## Phía web

- `useIncidentAction` ở `web/src/lib/api/queries.ts` thêm loại `"split"` (GĐ0) và `"merge"` (GĐ1).
- Kiểu được sinh lại bằng `pnpm gen:api`.
- Nhãn nhật ký mới thêm vào `web/src/lib/vocab.ts`: "Gắn cờ có thể trùng", "Tách tin khỏi sự vụ", "Gộp tay hai
  sự vụ".

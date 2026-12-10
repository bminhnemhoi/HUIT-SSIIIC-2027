# Hợp đồng API: F12 — Bàn trực xã

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mô hình dữ liệu**: [../data-model.md](../data-model.md)
**Mã nguồn**: `backend/src/cuunan/api/main.py` (commit `f79e2cc`); kiểu ở web sinh bằng `pnpm gen:api`

Mọi điểm đọc dưới đây không đòi danh tính ở GĐ0: máy demo chạy cục bộ, CORS chỉ cho `http://localhost:3000`
(`main.py:56-61`). Việc có đòi danh tính hay không chờ F26 (T059). Không điểm đọc nào trả số điện thoại thô hay
`contact_ref`.

## 1. Điểm đọc GĐ0 đã có, F12 dùng

| Phương thức, đường dẫn | Dòng | Trả về | F12 dùng cho |
|---|---|---|---|
| `GET /health` | 90-108 | tình trạng hệ thống (data-model.md mục 5) | nhãn chế độ, tình trạng nhật ký, bộ đếm |
| `GET /api/meta` | 111-126 | `ruleset_version`, `policy_version`, trọng số U, mô tả tiêu chí | bảng tiêu chí |
| `GET /api/reference/flood-zones` | 129-134 | GeoJSON vùng ngập (`data/reference/flood_zones.geojson`) | lớp ngập |
| `GET /api/incidents` | 152-163 | danh sách dòng hàng đợi, đã xếp theo `sort_key` | hàng đợi, bản đồ |
| `GET /api/incidents/{incident_id}` | 166-171 | chi tiết sự vụ, `ledger[]`, `pending_review`; 404 nếu không có | bảng bằng chứng |
| `GET /api/reviews` | 194-196 | sự vụ đang chờ duyệt | chip "chờ duyệt" |
| `GET /api/teams` | 200-202 | đội | lớp đội |
| `GET /api/ledger` | 226-239 | nhật ký | dòng thời gian |
| `GET /api/events?since={n}` | 295-309 | luồng SSE, `ping` 15 giây | cập nhật trực tiếp |

## 2. Thay đổi GĐ0

### 2.1 `GET /health` thêm `messages` (T018)

```json
{
  "status": "ok",
  "mode": "OFFLINE",
  "incidents": 2,
  "messages": 3,
  "ledger_valid": true,
  "now": "2025-11-19T21:05:00+07:00"
}
```

`messages` là số tin trong kho từ đầu phiên chạy, kể cả tin đã gộp. Kiểm ở
`backend/tests/test_operator_console.py::test_health_counts_messages_and_incidents`.

### 2.2 `GET /api/incidents/{incident_id}` thêm trường (T026)

```json
{
  "incident_id": "inc-…",
  "ticket_code": "TEST01",
  "priority": "P1",
  "evidence": [{"evidence_id": "ev-1", "type": "bao_cao_doc_lap", "source": "kênh zalo", "weight": 0.2}],
  "evidence_ids": ["ev-1", "ev-2"],
  "ruleset_version": "…",
  "model_version": "…",
  "requests": [
    {
      "report_id": "msg-…",
      "channel": "zalo",
      "source": "rules",
      "has_contact": true,
      "text": "Cuu voi nuoc len toi mai roi, nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, co ba 85 tuoi nam liet. SDT [SĐT]"
    }
  ]
}
```

Bất biến của phản hồi: không chuỗi nào khớp số điện thoại thô; `text` chỉ có ở điểm đọc này. Kiểm ở
`test_detail_has_masked_original_text` và `test_detail_marks_cited_evidence`.

### 2.3 `GET /api/events` khi máy chủ đã khởi động lại (T017)

- Yêu cầu: `since` lớn hơn số thứ tự cuối của kho.
- Hiện tại: không trả gì cho tới khi kho có sự kiện số lớn hơn `since`.
- Sau sửa: trả mọi sự kiện còn giữ, từ số nhỏ nhất. Giao diện làm mới mọi truy vấn khi luồng mở lại (T019).
- Kiểm ở `test_events_since_beyond_last_seq_restarts`.

Loại sự kiện không đổi: `incident.upserted` (dữ liệu là dòng hàng đợi), `plan.proposed`, `plan.decided`, `outbox`,
`alert` (`{"kind": "P1_QUA_HAN", "incident_id": "…"}`), `replay`.

## 3. Thay đổi GĐ1

| Phương thức, đường dẫn | Việc | Trả về hoặc nhận | Lỗi |
|---|---|---|---|
| `GET /api/events` thêm sự kiện `hello` | T022 | `{"boot_id": "…", "last_seq": 412}` là sự kiện đầu mỗi kết nối; kết nối không có `since` bắt đầu từ `last_seq` | |
| `GET /health` thêm `boot_id`, `last_seq` | T022 | như trên | |
| `GET /api/incidents` và chi tiết: `location.uncertainty_m` | F08 T016, T017 (F12 chỉ đọc, T029) | số mét hoặc rỗng | |
| `GET /api/reference/communes` (mới) | T041 | `[{"commune_code": "…", "name": "…", "province": "…", "old_names": ["Hòa Thịnh", "…"]}]` | |
| `GET /api/households/review` (mới, chờ quyết) | T047 | hàng rà soát đã xếp (data-model.md mục 7.1) | |
| `GET /api/households/coverage` (mới, chờ quyết) | T047 | `{"known": 31, "in_flood_zone": 40}` | |
| `POST /api/households/{household_id}/check-request` (mới, chờ quyết) | T047 | tạo đề nghị cử người kiểm tra chờ `chi_huy` | 401 khi thiếu danh tính; 403 kèm mã luật POL-004 khi vai trò không đủ |
| `GET /api/incidents/{incident_id}/handoff` (mới) | T051 | `{"suggested": ["TRAM_Y_TE_XA", "CAP_CUU_115"]}` | 404 |
| `POST /api/incidents/{incident_id}/handoff` (mới) | T051 | nhận `{"chosen": "TRAM_Y_TE_XA"}` kèm danh tính; ghi `HANDOFF:GHI_NHAN`; lặp lại cùng khóa thì không ghi thêm | 401 khi thiếu `X-Actor-Id`, `X-Actor-Role` (`backend/src/cuunan/api/deps.py`); 403 khi vai trò không phải `truc_xa`, `chi_huy`; 422 khi nơi nhận ngoài danh mục |

Gợi ý địa chỉ và vị trí ứng viên (`/api/incidents/{id}/location-candidates`) đang làm — nhánh feat/goong-geo. F12
chỉ hiển thị nhãn sau khi nhánh đó vào (T057), không định nghĩa lại điểm cuối này.

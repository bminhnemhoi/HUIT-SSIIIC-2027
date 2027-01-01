# Hợp đồng API: mức ưu tiên trên bàn trực (F11)

**Ngày**: 2026-12-10 | **Mã nguồn**: `backend/src/cuunan/api/main.py`, `backend/src/cuunan/service/views.py`,
`backend/src/cuunan/service/center.py` | **Đối chiếu**: commit `f79e2cc`

F11 không có điểm cuối riêng; kết quả chấm đi ra qua các điểm cuối đọc của bàn trực và qua bản ghi nhật ký. Lệnh ghi
(duyệt, đổi mức) thuộc F13 (`specs/013-human-review-override/contracts/human-review-api.md`).

## GĐ0 (đã có)

### `GET /api/meta`

Trả từ vựng cho giao diện. Phần của F11:

| Khóa | Kiểu | Ví dụ |
|---|---|---|
| `ruleset_version` | chuỗi | `rules-2027.01.02.3` |
| `priorities` | danh sách | `["P1", "P2", "P3", "CHO_NGUOI_DUYET"]` |
| `urgency_weights` | đối tượng | `{"L": 0.3, "V": 0.2, "W": 0.15, "R": 0.15, "N": 0.1, "I": 0.1}` |
| `criteria_vi` | đối tượng | tên tiếng Việt của sáu tiêu chí |

### `GET /api/incidents?state=&priority=`

Hàng đợi của bàn trực, sắp theo `sort_key`: P1, rồi `CHO_NGUOI_DUYET`, rồi P2, rồi P3; trong cùng mức U giảm dần. Mỗi
phần tử là `incident_view` gồm: `priority`, `urgency`, `credibility`, `actionability`, `abstained`, `decided_by`, `rule_hits`,
`rationale_vi`, `state`, `location.resolution`, `result_sources` (nguồn của bước trích xuất). Không có số điện thoại.

### `GET /api/incidents/{incident_id}`

Như trên, thêm `criteria` (sáu khóa), `evidence`, `requests` (mỗi tin: `extraction_confidence`, `source`, `has_contact`,
không có số), `override_reason`, `ledger` (các bản ghi của sự vụ), `pending_review`. 404 khi không có sự vụ.

### `GET /api/reviews`

Danh sách mã sự vụ đang chờ người duyệt (sự vụ `REVIEW` do từ chối tự quyết).

### Sự kiện SSE `incident.upserted`

Thân là `incident_view` sau mỗi lần chấm hay đổi trạng thái.

### Bản ghi nhật ký `TRIAGE`

```json
{
  "action": "TRIAGE",
  "actor_kind": "system",
  "actor_id": "triage",
  "model_version": "mcda-v2",
  "payload": {
    "category": "P2",
    "urgency": 48.0,
    "credibility": 0.55,
    "credibility_parts": {"...": 0.0},
    "rule_hits": [],
    "abstained": false,
    "decided_by": "system"
  }
}
```

## GĐ0 (thay đổi đề xuất, T013, T016)

### `GET /api/meta` thêm hai khóa (mới)

| Khóa | Kiểu | Ví dụ |
|---|---|---|
| `triage_thresholds` | đối tượng | `{"theta1": 65.0, "theta2": 40.0, "abstain_below_extraction_confidence": 0.5}` |
| `triage_model_version` | chuỗi | `mcda-v10` |
| `second_reader` | chuỗi hoặc `null` | `second-reader-1` khi người đọc thứ hai đang bật (F07 T053), `null` khi tắt (mặc định) |

Giá trị đọc từ cấu hình đang chạy, không viết cứng. Kiểm bằng `backend/tests/test_api.py::test_meta_exposes_triage_thresholds`.

### Bản ghi `TRIAGE` thêm hai trường dữ liệu kèm (mới)

`payload.theta1`, `payload.theta2` (số thực), `model_version = "mcda-v10"`. Sự vụ từ chối vì U vượt ngưỡng có
`payload.rule_hits = ["R_U_VUOT_NGUONG"]`, `payload.category = "CHO_NGUOI_DUYET"`, `payload.abstained = true`, tiếp theo là
bản ghi đổi trạng thái `TRIAGED` sang `REVIEW`. Kiểm bằng `backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged`.

## GĐ1 (mới)

- `incident_view` thêm `rationale_source` (`live`, `cached` hoặc `rules`) và `rationale_model_version`; giao diện hiện nhãn
  cạnh lý do (T022, T023).
- Bản ghi nhật ký `RATIONALE_FALLBACK` (mới): `payload = {"reason": "evidence_ids_invalid" | "schema" | "timeout" |
  "mode_offline", "model_version": "..."}`; không chứa văn bản do mô hình viết.
- `GET /api/meta` thêm `conformal_version` (T028): phiên bản ngưỡng hiệu chuẩn đang dùng, `null` khi thiếu tệp, tệp hỏng hoặc
  tệp tính cho θ1, θ2 khác cấu hình đang chạy. Khi có, bản ghi `TRIAGE` mang thêm `payload.conformal_version`.

# Hợp đồng: tình trạng hệ thống, chi tiết sự vụ, bản ghi `EXTRACT`

**Tệp**: `backend/src/cuunan/api/main.py`, `backend/src/cuunan/service/views.py`, `backend/src/cuunan/service/center.py`

## `GET /health`

Đã có: `status`, `version`, `mode`, `llm_provider`, `llm_cache_entries`, `incidents`, `teams`, `ledger_entries`,
`ledger_valid`, `flood_layer`, `now`.

Thêm (T009):

| Khóa | Kiểu | Ví dụ | Ghi chú |
|---|---|---|---|
| `llm_model` | str hoặc null | `"gemma4:e4b"` | `model_for(large=False)` của client đang dùng; null khi `llm_provider = none` |

## `GET /api/incidents/{incident_id}`

Đã có ở mức sự vụ: `result_sources` (danh sách nhãn nguồn). Đã có ở mỗi phần tử `requests[]`: `source`, `model_version`,
`extraction_confidence`, `missing_fields`. GĐ1 thêm `provenance` (danh sách `{field, origin, model_only}`) cho mỗi phần tử
(T044, đã có; hiển thị ở T045). Ở mức sự vụ, cả danh sách lẫn chi tiết có `model_only`: các giá trị đang hiện mà chỉ mô hình
nêu, tin không có căn cứ và người trực chưa tự đặt, dạng `["vulnerable:tre_so_sinh"]`; rỗng khi không có.

## Bản ghi nhật ký `EXTRACT`

`actor_kind` là `MODEL` khi nguồn khác `rules`, ngược lại `SYSTEM`; `actor_id = "intake"`; `model_version` là mã mô hình
hoặc phiên bản bộ quy tắc. Payload: xem `data-model.md` mục 7. Không chứa văn bản tin.

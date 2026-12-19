# Hợp đồng HTTP: sa bàn nước dâng

Mọi điểm nằm dưới `/api/sandbox/`, thuộc router mới `backend/src/cuunan/api/sandbox.py`. Kiểm vai theo F26. Không điểm nào gọi
ra Internet. Lỗi dùng chung dạng lỗi của API hiện có.

| Điểm | Vai | Thân yêu cầu | Trả về | Kịch bản |
|---|---|---|---|---|
| `GET /api/sandbox/meta` | `truc_xa`, `chi_huy` | — | `{dataset: SandboxDataset, baseline: StageBaseline, delta_range_cm: [-100, 300], step_cm: 10, roof_risk_depth_cm: 150, fit_threshold: 0.5}` | AC-F40-07, AC-F40-08, AC-F40-12, AC-F40-30 |
| `GET /api/sandbox/households` | `truc_xa`, `chi_huy` | — | GeoJSON điểm: `household_id`, `thon`, `hand_cm`, `method`, `state`, `vulnerable_any`, `cannot_self_move`, `single_storey`, `location_resolution`; sắp theo `hand_cm` tăng dần | AC-F40-09, AC-F40-10, AC-F40-31 |
| `GET /api/sandbox/curves` | `truc_xa`, `chi_huy` | — | `{stage_abs_cm: int[], area_km2: float[], roofs_est: float[]}` theo bước 10 cm từ 0 tới mực nền + 300 + u | AC-F40-01, AC-F40-14 |
| `GET /api/sandbox/stage?delta_cm=` | `truc_xa`, `chi_huy` | — | `FloodStageResult` | AC-F40-02, AC-F40-11, AC-F40-35 |
| `POST /api/sandbox/watch:preview` | `chi_huy` | `{delta_cm}` | `WatchPreview` | AC-F40-17 |
| `POST /api/sandbox/watch` | `chi_huy` | `{delta_cm, preview_token}` | `SimulatedWatch` (201); 409 khi `preview_token` không khớp lần tính lại | AC-F40-05, AC-F40-19 |
| `GET /api/sandbox/watch` | `truc_xa`, `chi_huy` | — | `SimulatedWatch \| null` (bản đang hiệu lực của xã) | AC-F40-19, AC-F40-32 |
| `DELETE /api/sandbox/watch` | `chi_huy` | — | 204 | AC-F40-19 |

## Quy tắc chung

- `delta_cm` ngoài khoảng hoặc không phải bội 10: 422.
- Khi chưa có dữ liệu sa bàn trên máy: mọi điểm trả 503 với mã `sandbox_data_missing` và câu hướng dẫn chạy script dựng; bàn
  trực không bị ảnh hưởng (spec mục Trường hợp biên).
- `truc_xa` gọi `POST`/`DELETE` của danh sách theo dõi: 403, không ghi gì (AC-F40-16).
- Kết quả tính chỉ phụ thuộc dữ liệu sa bàn, sổ hộ, trạng thái hộ và mực nền; cùng đầu vào cho cùng kết quả (để kiểm thử đầu–cuối
  so được giao diện với `GET /api/sandbox/stage`).
- Không điểm nào của F40 được gọi từ đường xếp ưu tiên, gộp trùng, kiểm chứng hay điều động (AC-F40-15; kiểm bằng phép kiểm phụ
  thuộc nhập khẩu ở T030).

## Thay đổi ở API của F38 (chi tiết ở `review-queue-extension.md`)

- `GET /api/households/review` trả thêm dòng `basis = mo_phong` sau các dòng `vung_ngap`.
- `GET /api/households/coverage` không đổi.
- `POST /api/households/episode:close` làm danh sách theo dõi hiện hành hết hiệu lực với lý do `dong_dot`.

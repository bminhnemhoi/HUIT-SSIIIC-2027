# Kế hoạch triển khai (Implementation Plan): F23 — Định tuyến tránh đa giác ngập

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/023-flood-aware-routing/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0004 (VROOM cho MVP, Valhalla sau), ADR-0006 (offline trước), ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 4 và 7; spec F14 `specs/014-dispatch-proposal/`; issue #13 mục 6.3, 6.5, 9; báo cáo dự án mục 7.4, 10.1, 10.2, 13

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec). Nhánh feat/goong-geo (chưa gộp) chỉ được đọc để tránh làm trùng.

<!--
  Plan của F23 theo mẫu dự án. Plan được dùng tên công nghệ và đường dẫn mã thật.
  Bản nháp cho chủ spec (xem spec.md). Tự kiểm: python tools/check_specs.py --strict specs/023-flood-aware-routing
-->

## Tóm tắt (Summary)

F23 thay thời gian di chuyển "đường chim bay × 1,4" của đội đường bộ bằng thời gian trên tuyến thật tránh đa giác
ngập, và ghi phiên bản lớp chặn đã dùng vào `DispatchPlan.closures_snapshot`. Ca nô tính theo mặt nước. Phân công
vẫn do bộ giải của F14 quyết; F23 chỉ cung cấp ma trận thời gian, hình học tuyến và cờ cảnh báo.

**GĐ0 (trước 16:00 11/12)** không có tuyến tránh ngập. Có ba việc, tổng 1,5 giờ:

- T001: khai báo AI cho bản nháp.
- T002: kiểm thử khóa rằng phương án và nhật ký nói "chưa tính vùng ngập". Kiểm thử phải còn đúng khi cổng ma trận
  của nhánh feat/goong-geo được gộp, vì nhánh đó viết lại chuỗi ghi chú.
- T003: Vai A sửa lời trình bày "tuyến tránh ngập tính sẵn" (báo cáo dự án mục 10.1 dòng 7, kịch bản demo).

**GĐ1** cách làm (chi tiết ở research.md):

- Dịch vụ Valhalla cục bộ (profile `routing` trong `infra/docker-compose.yml`), gọi qua HTTP bằng `httpx` đã có, với
  `exclude_polygons` là lớp chặn đường.
- Lớp chặn đường mới `backend/src/cuunan/geo/closures.py` có mã nội dung (thay `name:count` ở `coords.py:90`), phép
  giao đoạn–đa giác độc lập để kiểm lại mọi tuyến, và điểm tiếp cận ở mép vùng ngập.
- Cắm vào cổng `RoutingMatrix` của nhánh feat/goong-geo bằng hai nguồn mới: `FloodAwareMatrix` cho đội đường bộ,
  `WaterMatrix` cho ca nô. Không viết cổng thứ hai.
- Hình học tuyến nằm trong kho tuyến; `Assignment.route_ref` chỉ là mã tham chiếu; nhật ký có mã tuyến và băm.
- Vùng chặn do người vẽ qua `POST /api/closures`, có bản ghi `CLOSURE:THEM` / `CLOSURE:GO`.
- Dự phòng khi bộ định tuyến vắng: ước lượng đường chim bay cộng cờ "đường thẳng cắt vùng ngập", nhãn rõ.
- Lệnh so sánh với luật "đội gần nhất", đo cả hai phương án trên tuyến tránh ngập (research.md R9).
- Kiểm thử chạy trên bộ định tuyến giả lập dạng lưới (thư viện chuẩn), nên CI không cần dịch vụ thật; kiểm thử với
  dịch vụ thật tự bỏ qua khi dịch vụ vắng.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho lớp tuyến và công cụ vẽ vùng chặn

**Phụ thuộc chính (Primary Dependencies)**: `httpx` (đã có) gọi Valhalla; pyvroom (đã có, bộ giải của F14); FastAPI, Pydantic v2; MapLibre GL ở `web/` (đã có) vẽ tuyến; dịch vụ Valhalla chạy như container riêng trong `infra/`, không phải gói của `backend/` hay `web/`; không thêm phụ thuộc mới vào `backend/` hay `web/`

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/memory.py` thêm `routes` (kho tuyến) và `closure_layer` (lớp chặn hiện hành); vùng chặn do người vẽ lưu kèm lớp chặn; ô định tuyến dựng sẵn ở `infra/routing/tiles/` (mới, bị `.gitignore` loại); đa giác kiểm thử ở `data/reference/closures/` (mới); vùng chặn do người vẽ ghi thêm vào `backend/.state/closures.jsonl` (mới, cùng thư mục với `ledger.jsonl`) để còn sau khởi động lại (FR-019, T042); kho lưu bền chung (ADR-0005) không thuộc F23

**Kiểm thử (Testing)**: pytest `backend/tests/test_routing_honesty.py` (mới, GĐ0); GĐ1: `backend/tests/test_closures.py`, `backend/tests/test_flood_routing.py`, `backend/tests/test_closures_api.py`, `backend/tests/test_routes_api.py`, `backend/tests/test_routing_fallback.py`, `backend/tests/test_routing_report.py`, `backend/tests/test_routing_engine_live.py`, `backend/tests/test_routing_perf.py` (đều mới), bộ định tuyến giả lập `backend/tests/fakes/grid_router.py` (mới); Playwright `web/e2e/routes.spec.ts` (mới); không có ca promptfoo vì F23 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows, Docker Desktop cho dịch vụ định tuyến); CI ubuntu-latest không có dịch vụ định tuyến

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/` + dịch vụ định tuyến trong `infra/`

**Mục tiêu hiệu năng (Performance Goals)**: phương án có tuyến cho khoảng 60 sự vụ và 8 đội ≤ 10 giây trên laptop demo `[Mục tiêu]` (ở máy phát triển, i5-12450HX, ba lần chạy: hỏi 180 tuyến 1,01–1,02 giây và giải 0,64–0,80 giây, bộ định tuyến giả lập trễ 0,02 giây, tuyến 300 điểm, mười vùng chặn `[Đã đo: 24/12/2026, commit 8e7ff9e9, pytest -s tests/test_routing_perf.py]`; chưa đo với dịch vụ thật); mỗi lượt gọi bộ định tuyến ≤ 2 giây, quá thì dự phòng `[Mục tiêu]`; bộ nhớ của dịch vụ định tuyến ≤ 1 GB khi chạy `[Mục tiêu]`

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7) và không gửi tọa độ sự vụ ra ngoài để tính tuyến (AG6); ngoài ra:
- tuyến và thời gian tất định, không LLM (AG2);
- mọi tuyến bộ định tuyến trả về được kiểm lại bằng phép giao hình học độc lập trước khi nhận (FR-001);
- gọi bộ định tuyến ngoài `store.lock` (`propose_dispatch` giữ khóa ở `center.py:603`), theo mẫu `PrefetchedMatrix` của nhánh feat/goong-geo;
- nhật ký không chứa tọa độ (hiến pháp nguyên tắc VI);
- không đụng phần đang làm — nhánh feat/goong-geo (cổng `RoutingMatrix`, `GoongMatrix`, POL-007, `test_dispatch_baseline.py`); F23 dựng sau khi nhánh đó gộp;
- không làm lại phần của F14 (nhãn nguồn thời gian, bảng thời gian lưu sẵn, kỹ năng, sức chứa, lý do chưa có đội);
- tra tài liệu hiện hành của Valhalla (`exclude_polygons`, `sources_to_targets`) và MapLibre bằng context7 trước khi viết mã (CLAUDE.md).

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 (44/59 sự vụ nằm trong vùng ngập tổng hợp theo issue #13 mục 6.3); ngoài ra:
- 8 đội tổng hợp ở `data/reference/teams.json` (5 ca nô, 3 đường bộ);
- 10 đa giác vùng ngập tổng hợp ở `data/reference/flood_zones.geojson`;
- dữ liệu đường cắt theo khung `108.6,12.6,109.5,13.8` của nền bản đồ (`web/scripts/fetch-tiles.mjs:32`);
- ít nhất 10 kịch bản đường ngập mẫu cho báo cáo so sánh `[Mục tiêu]`.

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/dispatch/solver.py` | `SPEED_KMH`, `DETOUR`, `MATRIX_NOTE` (22-25); `_travel_s` (29-31); `plan_dispatch` (51-67); một ma trận cho mỗi phương tiện (80-86); `_solve_greedy` (134-162) | Mọi phương tiện, kể cả ca nô, dùng đường chim bay × 1,4; `closures_snapshot` gán bằng hằng ghi chú ma trận (61, 130, 161); không gán `route_ref` |
| `backend/src/cuunan/domain/models.py` | `Team` (233-249), `Assignment` (251-256), `DispatchPlan` (259-283) | Chú thích `route_ref` (256) ghi "GeoJSON lộ trình", nếu làm theo thì tọa độ vào nhật ký; `closures_snapshot` mặc định `"none"` (266) |
| `backend/src/cuunan/geo/coords.py` | `haversine_m` (25-29), `_in_polygon` (32-44), `FloodZone` (47-55), `FloodLayer` (58-93) | Chỉ có điểm trong đa giác, chưa có giao đoạn–đa giác; phiên bản là `name:count` (90) |
| `backend/src/cuunan/service/center.py` | Nạp lớp ngập lúc khởi động (141); `propose_dispatch` (601-610) giữ `store.lock`; `step_propose` (612-644), bản ghi `PLAN:DE_XUAT` (626-639) | Nhật ký ghi nguyên lệnh (635) và chuỗi ghi chú ma trận ở trường `matrix` (637); P1 chưa có đội tự sang `ESCALATED` (618-622), lỗi đã biết do F01/F13 sửa ở GĐ0, F23 GĐ1 dựa vào bản sửa đó (T017) |
| `backend/src/cuunan/graph/pipelines.py` | Đồ thị điều động: đề xuất → `interrupt()` → thực thi (101-111) | Không đổi; tuyến đi kèm phương án qua điểm dừng chờ duyệt có sẵn |
| `backend/src/cuunan/api/main.py` | Lớp ngập `GET /api/reference/flood-zones` (129-132); điều động (205-217); SSE `/api/events` (295-309) | Thêm điểm cuối lớp chặn, tuyến, trạng thái bộ định tuyến (contracts/routing-api.md) |
| `backend/src/cuunan/api/deps.py` | Danh tính demo `X-Actor-Id`, `X-Actor-Role` (28-42) | Dùng lại cho thao tác vẽ và gỡ vùng chặn |
| `backend/src/cuunan/config.py` | `Settings` tiền tố `CUUNAN_` (33-38) | Thêm `router`, `router_url`, `router_timeout_s`, `closure_tolerance_m`, `boat_speed_kmh` |
| `web/src/components/map/incident-map.tsx` | Lớp vùng ngập (156-171) | Chưa có lớp tuyến, chưa có công cụ vẽ |
| `web/src/components/console/dispatch-view.tsx` | Bảng lệnh; nhãn nguồn thời gian (192) | Nhãn "ma trận tính sẵn" do F14 sửa ở GĐ0 (không làm lại ở đây) |
| `web/src/lib/api/types.ts` | Kiểu `Assignment`, `DispatchPlan` (175-193) | Sinh lại bằng `pnpm gen:api` |
| `infra/docker-compose.yml` | Dịch vụ `api`, `web`, `ollama`, `db` | Chưa có dịch vụ định tuyến |
| `data/reference/flood_zones.geojson` | 10 đa giác tổng hợp quanh tâm xã | Không dùng làm bằng chứng định tuyến (issue #13 mục 6.3) |

Trên nhánh feat/goong-geo (chưa gộp, chỉ đọc): `backend/src/cuunan/geo/matrix.py` có cổng `RoutingMatrix` (`durations_s(points, mode, *, rows, cols)`), `HaversineMatrix`, `GoongMatrix` (chỉ đội đường bộ, ONLINE, POL-007), `PrefetchedMatrix`, `closures_text()` (nối bằng ` · `, kết thúc bằng "chưa tính vùng ngập") và `matrix_needs()`. ADR-0009 trên nhánh đó ghi Goong không tránh được đa giác, nên F23 vẫn cần bộ định tuyến riêng.

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới vào `backend/` hay `web/` ở GĐ0 và GĐ1 | — |

Ngoài sản phẩm (không vào `backend/` hay `web/`, nên `tools/check_licenses.py` không đổi):

| Thành phần | Giấy phép | Dùng ở đâu | Khai báo |
|---|---|---|---|
| Dịch vụ Valhalla (ảnh container chính thức) | MIT | `infra/docker-compose.yml`, profile `routing`; gọi qua HTTP | T040 |
| Dữ liệu OpenStreetMap (bản trích Việt Nam của Geofabrik) | ODbL-1.0 | Ô định tuyến dựng ở `infra/routing/tiles/`; ghi công OSM đã có trên bàn trực (F12) | T040 |

Bị loại vì giấy phép: openrouteservice (GPL-3.0, có `avoid_polygons`), theo ADR-0007.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Tuyến chỉ nằm trong phương án `DE_XUAT`; tới đội qua thẻ nhiệm vụ (F15) sau khi `chi_huy` duyệt: `backend/tests/policy/test_pol_004_dispatch_approval.py::test_operator_role_cannot_assign`. Vùng chặn chỉ do người có vai trò `truc_xa` hoặc `chi_huy` vẽ: `backend/tests/test_closures_api.py::test_team_role_cannot_draw_closure` (T021); hệ thống chỉ gợi ý, không có đường mã tự thêm vùng chặn |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `ClosurePolygon`, `ClosureLayer` (mới) và trường mới của `Assignment`, `DispatchPlan` có validator ở data-model.md mục 1–4: `backend/tests/test_closures.py::test_invalid_polygon_rejected` (T007); `backend/tests/test_flood_routing.py::test_assignment_route_fields_validated` (T009) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | KHÔNG ÁP DỤNG | F23 không đổi trạng thái sự vụ và không gọi `transition()`; các chuyển `TRIAGED → PROPOSED → ASSIGNED` do F14 thực hiện qua hàm chuyển trung tâm (F01). Lớp chặn có phiên bản riêng, không phải trạng thái sự vụ |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Tuyến do bộ định tuyến tất định, phân công do bộ giải của F14; không LLM: `backend/tests/test_flood_routing.py::test_routes_deterministic_without_llm` (T012). Không tới được không hạ mức: `backend/tests/test_flood_routing.py::test_unreachable_p1_stays_p1_with_reason` (T011) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | F23 không có tác dụng phụ ra ngoài; tuyến đi theo phương án qua `interrupt()` và POL-004 có sẵn: `backend/tests/test_center_flow.py::test_full_rescue_flow`. Điểm cuối tuyến chỉ cho bàn trực: `backend/tests/test_routes_api.py::test_routes_endpoint_needs_desk_role` (T022). Thêm vùng chặn là thao tác nội bộ; gửi lại cùng đa giác cho cùng `content_hash` nên không sinh phiên bản thừa: `backend/tests/test_closures_api.py::test_same_closure_twice_is_one_version` (T021) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Một bản ghi `CLOSURE:THEM` cho mỗi lần thêm: `backend/tests/test_closures_api.py::test_drawn_closure_new_version_one_ledger_entry` (T021); vùng chặn còn sau khởi động lại: `backend/tests/test_closures_api.py::test_drawn_closures_survive_restart` (T042); `PLAN:DE_XUAT` mang `route_ref` và `geometry_hash`, không tọa độ: `backend/tests/test_routes_api.py::test_ledger_has_route_ref_not_coordinates` (T022) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | GĐ0 nói thật: `backend/tests/test_routing_honesty.py::test_plan_without_flood_routing_says_so` (T002). Bộ định tuyến và dữ liệu đường cục bộ; vắng thì dự phòng có nhãn: `backend/tests/test_routing_fallback.py::test_router_down_falls_back_with_crossing_flag` (T029). Ngưỡng 10 giây, 2 giây, 5 m, 1 GB, tốc độ đều có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Tính tuyến không gọi ra ngoài; nguồn trực tuyến cho đội đường bộ bị tắt khi có lớp chặn: `backend/tests/test_routing_fallback.py::test_online_matrix_not_used_when_closures_present` (T030); nhật ký không tọa độ (T022); lý do vùng chặn chỉ ở kho lớp chặn nội bộ, không ra API đọc (`GET /api/reference/closures` không trả `reason`), nhật ký chỉ có băm (T024). Bộ che hiện có (`redact_phones` ở `backend/src/cuunan/nlp/normalize.py:131`) chỉ bắt số di động, chưa bắt số máy bàn và tên người (khoảng trống của F06, F18), nên ĐẠT dựa vào việc lý do không ra ngoài và không vào nhật ký, không dựa vào bộ che |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm gói vào `backend/` hay `web/`; `tools/check_licenses.py` không đổi; dịch vụ Valhalla (MIT) và dữ liệu OSM (ODbL) chạy ngoài sản phẩm, khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T040) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Tên, mô tả, thuật ngữ trong spec, plan, tasks là của đội; khai báo dùng AI ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T001 GĐ0, T040 GĐ1) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận 15 kịch bản trong `specs/023-flood-aware-routing/tasks.md`; mọi việc cài đặt đứng sau kiểm thử đỏ; F23 không dùng LLM nên không cần ca promptfoo; kịch bản đường ngập mẫu ở `eval/routing/kich-ban-duong-ngap.yaml` (T036) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F23-08 dùng tin không dấu với tên huyện và tỉnh cũ: `backend/tests/test_flood_routing.py::test_field_input_location_routed_at_hamlet_resolution` (T012); nhãn tuyến và cờ trên `web/src/components/console/dispatch-view.tsx` viết có dấu (T026) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. data-model.md thêm hai hợp đồng (`ClosurePolygon`,
`ClosureLayer`) và trường có giá trị mặc định cho `Assignment`, `DispatchPlan`; contracts/ thêm điểm cuối đọc và hai
thao tác nội bộ có danh tính, vai trò và nhật ký. Không mở đường tác dụng phụ mới ra ngoài hệ thống.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/023-flood-aware-routing/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── routing-api.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/geo/closures.py               # (mới, GĐ1) ClosurePolygon, ClosureLayer, mã nội dung, giao hình học, điểm tiếp cận
backend/src/cuunan/geo/valhalla.py               # (mới, GĐ1) gọi /route với exclude_polygons, thời hạn, giải mã polyline6
backend/src/cuunan/geo/matrix.py                 # từ nhánh feat/goong-geo; GĐ1 thêm FloodAwareMatrix, WaterMatrix
backend/src/cuunan/dispatch/routes.py            # (mới, GĐ1) RouteGeometry, kho tuyến
backend/src/cuunan/dispatch/solver.py            # GĐ1: chọn nguồn thời gian theo phương tiện, gán route_ref, closures_snapshot
backend/src/cuunan/domain/models.py              # GĐ1: trường mới của Assignment, DispatchPlan; hợp đồng lớp chặn
backend/src/cuunan/service/center.py             # GĐ1: thêm và gỡ vùng chặn, nhật ký CLOSURE:*, gọi bộ định tuyến ngoài khóa, nạp lại vùng chặn lúc khởi động
backend/.state/closures.jsonl                     # (mới, GĐ1, không commit) vùng chặn do người vẽ, còn sau khởi động lại
backend/src/cuunan/api/main.py                   # GĐ1: điểm cuối lớp chặn, tuyến, trạng thái bộ định tuyến
backend/src/cuunan/config.py                     # GĐ1: CUUNAN_ROUTER, CUUNAN_ROUTER_URL, …
backend/src/cuunan/replay/routing_compare.py     # (mới, GĐ1) lệnh cuunan-routing-compare
backend/pyproject.toml                           # GĐ1: thêm script cuunan-routing-compare
backend/tests/test_routing_honesty.py            # (mới, GĐ0)
backend/tests/fakes/grid_router.py               # (mới, GĐ1) bộ định tuyến giả lập dạng lưới
backend/tests/test_closures.py                   # (mới, GĐ1)
backend/tests/test_flood_routing.py              # (mới, GĐ1)
backend/tests/test_closures_api.py               # (mới, GĐ1)
backend/tests/test_routes_api.py                 # (mới, GĐ1)
backend/tests/test_routing_fallback.py           # (mới, GĐ1)
backend/tests/test_routing_report.py             # (mới, GĐ1)
backend/tests/test_routing_engine_live.py        # (mới, GĐ1) tự bỏ qua khi dịch vụ vắng
backend/tests/test_routing_perf.py               # (mới, GĐ1)
web/src/components/map/incident-map.tsx          # GĐ1: lớp tuyến
web/src/components/map/closure-draw.tsx          # (mới, GĐ1) công cụ vẽ vùng chặn
web/src/components/console/dispatch-view.tsx     # GĐ1: nhãn nguồn tuyến, phiên bản lớp chặn, cờ, báo "nên đề xuất lại"
web/src/lib/api/types.ts                         # sinh lại bằng pnpm gen:api
web/e2e/routes.spec.ts                           # (mới, GĐ1)
infra/docker-compose.yml                         # GĐ1: dịch vụ routing (profile routing)
infra/routing/build-tiles.sh                     # (mới, GĐ1) cắt dữ liệu đường và dựng ô định tuyến
data/reference/closures/                         # (mới, GĐ1) đa giác kiểm thử tổng hợp cho định tuyến
eval/routing/kich-ban-duong-ngap.yaml            # (mới, GĐ1) ≥ 10 kịch bản đường ngập mẫu
```

**Quyết định cấu trúc**: phép hình học và lời gọi bộ định tuyến nằm ở `backend/src/cuunan/geo/` (mô-đun M2 dùng chung
tầng địa lý); kho tuyến nằm cạnh bộ giải ở `backend/src/cuunan/dispatch/`. `CommandCenter` chỉ điều phối: chụp dữ
liệu dưới khóa, gọi bộ định tuyến ngoài khóa, ghi nhật ký. Dịch vụ định tuyến là container riêng trong `infra/`,
không nhúng vào `backend/`.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

Độ phức tạp vận hành (không phải vi phạm cổng): thêm một dịch vụ chạy cạnh API ở laptop demo. Giảm bằng profile riêng
(mặc định tắt), dự phòng có nhãn khi dịch vụ vắng (User Story 5), và tuyến tính sẵn cho kịch bản Chung kết nếu laptop
thiếu bộ nhớ (câu hỏi gửi trưởng nhóm số 2 ở `checklists/requirements.md`).

## Phase 0: Nghiên cứu (research.md)

Mười hai quyết định, ghi ở research.md theo dạng Quyết định / Lý do / Phương án đã cân nhắc:

1. Bộ định tuyến tránh đa giác: Valhalla `exclude_polygons` (R1).
2. Ma trận thời gian có tránh đa giác: thử ma trận, nếu không được thì tính từng cặp bộ giải cần (R2).
3. Sự vụ hoặc căn cứ nằm trong vùng bị loại: điểm tiếp cận tự tính (R3).
4. `closures_snapshot` là `layer_id@content_hash` (R4).
5. Hình học tuyến ngoài nhật ký (R5).
6. Phép giao hình học bằng thư viện chuẩn, dùng để kiểm lại và để dự phòng (R6).
7. Ca nô theo đường chim bay, chưa dùng lưới ô lục giác (R7).
8. Nguồn thời gian trực tuyến bị tắt cho đội đường bộ khi có lớp chặn (R8).
9. Phương pháp so sánh với luật "đội gần nhất" (R9).
10. Dữ liệu đường và dựng ô định tuyến (R10).
11. Không giữ khóa kho khi gọi bộ định tuyến (R11).
12. Phạm vi GĐ0 (R12).

Ba điểm cần đo ở spike T004 trước khi viết mã GĐ1: ma trận có tôn trọng `exclude_polygons` không; phản hồi khi điểm
đầu hoặc cuối nằm trong vùng bị loại; bộ nhớ và thời gian dựng ô cho khung tỉnh. Đây là việc đo, không phải điểm cần
làm rõ phạm vi. Câu hỏi chỉ nhóm quyết được nằm ở `checklists/requirements.md`, mục Ghi chú.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `ClosurePolygon`, `ClosureLayer` (mới) cùng mã nội dung và validator; trường mới của `Assignment`
  (`route_source`, `access_point_only`, `crosses_closure`) và `DispatchPlan` (`closures_changed`, `fallback_pairs`);
  nghĩa mới của `route_ref` và `closures_snapshot`; `RouteGeometry` trong kho tuyến; bản ghi `CLOSURE:THEM`,
  `CLOSURE:GO`; biến cấu hình `CUUNAN_ROUTER*`.
- **contracts/**: `contracts/routing-api.md`: `GET /api/routing/status`, `GET /api/reference/closures`,
  `POST /api/closures`, `DELETE /api/closures/{closure_id}`, `GET /api/dispatch/{plan_id}/routes`, trường mới ở hai
  điểm cuối điều động có sẵn, sự kiện SSE `closures.changed`, và cách backend gọi dịch vụ định tuyến.
- **quickstart.md**: lệnh kiểm chứng GĐ0 (kiểm thử nói thật, đề xuất qua API) và GĐ1 (dựng ô, kiểm thử với bộ định
  tuyến giả lập, kiểm thử với dịch vụ thật, đầu–cuối OFFLINE, báo cáo so sánh), lấy từ `AGENTS.md` mục 8.

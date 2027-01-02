---
description: "Danh sách việc của F23 — Định tuyến tránh đa giác ngập"
---

# Tasks: F23 — Định tuyến tránh đa giác ngập

**Đầu vào (Input)**: `specs/023-flood-aware-routing/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.
Kiểm thử ghi "khóa hành vi" là kiểm thử cho hành vi đã đúng trong mã: nó xanh ngay và có nhiệm vụ giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt".
Ở commit f79e2cc chưa có việc nào của F23 đã xong, nên không có mục "Đã xong".

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, không phụ thuộc việc chưa xong).
- Vai theo báo cáo dự án mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại. Người cụ thể do Vai A phân sau.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: ghi khai báo AI cho bản nháp. Lưu ý trước khi sửa mã ở GĐ1: cổng ma trận thời gian di chuyển và nguồn
thời gian trực tuyến cho đội đường bộ là phần đang làm — nhánh feat/goong-geo. F23 không làm lại; mọi việc GĐ1 chạm
`backend/src/cuunan/geo/matrix.py` chờ nhánh đó gộp. Nhãn "ma trận tính sẵn" ở màn điều động do F14 sửa ở GĐ0.

- [x] T001 [GĐ0] [Vai A] [~0.5h] Khai báo dùng AI cho bản nháp spec, plan và tasks của F23 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F23 ghi công cụ AI, phạm vi và người rà; không thêm phụ thuộc mới — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F23 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`

---

## Phase 2: User Story 1 — Không trình bày tuyến tránh ngập khi chưa có [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: phương án, nhật ký và lời trình bày ở Vòng Loại không nói tuyến đã tránh vùng ngập.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_routing_honesty.py -q`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T002 [P] [US1] [GĐ0] [Vai E] [~0.5h] Kiểm thử khóa hành vi: phương án và bản ghi PLAN:DE_XUAT có closures_snapshot nói chưa tính vùng ngập, không chứa mã dạng lớp@băm; chấp nhận cả chuỗi hiện tại "chua co OSRM/vung ngap" lẫn "chưa tính vùng ngập" của nhánh tích hợp — backend/tests/test_routing_honesty.py (mới) — DoD: test_plan_without_flood_routing_says_so xanh trên commit hiện tại và vẫn xanh khi chạy trên nhánh feat/goong-geo; dùng dữ liệu tổng hợp; không lặp vế nguồn thời gian mà test_plan_records_estimated_travel_time_source của F14 (T016 của F14) đã kiểm, chỉ kiểm vế không mang mã lớp chặn — bằng chứng: backend/tests/test_dispatch_approval.py::test_plan_records_estimated_travel_time_source (9c9a283), backend/tests/test_routing_honesty.py::test_plan_without_flood_routing_says_so (b3096ef); xanh trên CI của feat/khung-du-an ở 9a32c5b

### Cài đặt

- [x] T003 [US1] [GĐ0] [Vai A] [~0.5h] Sửa lời "tuyến tránh ngập tính sẵn" trong kịch bản demo (issue #1), slide và báo cáo ngắn thành mục tiêu Chung kết có nhãn [Mục tiêu]; thêm ghi chú "dời sang GĐ1" cho báo cáo dự án mục 10.1 dòng 7 — reports/ (báo cáo dự án mục 10.1) — DoD: không tài liệu trình bày nào nói tuyến đã tránh vùng ngập; Vai A tự duyệt và ghi vào issue #1 — Vai A tự duyệt và ghi vào issue #1 ngày 11/12/2026 (commit 5014de44, 36096f1) — bằng chứng: backend/tests/test_routing_honesty.py::test_plan_without_flood_routing_says_so

**Điểm dừng**: hết phần GĐ0 của F23. Không có mã sản phẩm nào đổi trước giờ đóng băng.

---

## Phase 3: Nền tảng (Foundational)

**Mục đích**: đo những điều chưa chắc của bộ định tuyến, dựng dịch vụ cục bộ, bộ định tuyến giả lập cho kiểm thử và
lớp chặn đường. Mọi story GĐ1 dựa vào đây. Bắt đầu sau 12/12 và sau khi nhánh feat/goong-geo gộp.

- [ ] T004 [GĐ1] [Vai D] [~3h] Spike: dựng thử ô định tuyến cho khung 108.6,12.6,109.5,13.8; kiểm exclude_polygons với /route và /sources_to_targets; ghi phản hồi khi điểm đầu hoặc cuối nằm trong vùng bị loại; đo bộ nhớ và thời gian dựng — specs/023-flood-aware-routing/research.md — DoD: R2, R3, R10 có số đo ghi [Đã đo: ngày, phiên bản]; nếu exclude_polygons không dùng được thì ghi phương án GraphHopper và báo Vai A
- [ ] T005 [GĐ1] [Vai D] [~3h] Script cắt dữ liệu đường và dựng ô định tuyến; dịch vụ routing trong compose, profile routing, mặc định tắt; tiles bị .gitignore loại — infra/routing/build-tiles.sh (mới) — DoD: `docker compose -f infra/docker-compose.yml --profile routing up -d` chạy OFFLINE sau lần dựng đầu; /status trả lời; infra/docker-compose.yml có dịch vụ mới
- [x] T006 [P] [GĐ1] [Vai B] [~2h] Bộ định tuyến giả lập dạng lưới bằng thư viện chuẩn (Dijkstra trên lưới tổng hợp, bỏ cạnh cắt đa giác bị loại, có chế độ chậm và chế độ lỗi); thêm biến CUUNAN_ROUTER, CUUNAN_ROUTER_URL, CUUNAN_ROUTER_TIMEOUT_S, CUUNAN_CLOSURE_TOLERANCE_M, CUUNAN_BOAT_SPEED_KMH — backend/tests/fakes/grid_router.py (mới) — DoD: dùng được từ conftest; backend/src/cuunan/config.py và backend/env.example có biến mới, mặc định CUUNAN_ROUTER=none giữ hành vi GĐ0 — Cập nhật 19/12 (Claude, Minh chưa rà): bộ định tuyến giả lập dùng được trong kiểm thử: `test_grid_router.py`, `test_flood_routing.py`, `test_routes_api.py` (nhập trực tiếp, conftest chưa có fixture riêng). Năm biến có trong `config.py` và `backend/env.example`; mặc định `router` là `none` — bằng chứng: backend/tests/fakes/grid_router.py; backend/tests/test_grid_router.py::test_route_avoids_excluded_polygon; backend/src/cuunan/config.py
- [x] T007 [P] [GĐ1] [Vai E] [~1.5h] Kiểm thử lớp chặn: sửa một đỉnh thì mã nội dung đổi; đa giác không khép, tự cắt, đảo kinh vĩ, ngoài tỉnh bị từ chối và lớp giữ phiên bản cũ; giao đoạn với đa giác và chạm mép trong dung sai được tính là giao — backend/tests/test_closures.py (mới) — DoD: test_content_hash_changes_on_vertex_edit, test_invalid_polygon_rejected, test_segment_crossing_detected_with_edge_tolerance đỏ trước T008 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: băm nội dung lớp chặn bỏ tọa độ các đỉnh (ở domain/models.py) thì `tests/test_closures.py::test_content_hash_changes_on_vertex_edit` đỏ; đa giác không khép kín vẫn được nhận (ở domain/models.py) thì `tests/test_closures.py::test_invalid_polygon_rejected` đỏ; kiểm cắt vùng chặn bỏ phép đo khoảng cách tới mép (chỉ xét điểm nằm trong) (ở geo/closures.py) thì `tests/test_closures.py::test_segment_crossing_detected_with_edge_tolerance` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T008 [GĐ1] [Vai B] [~4h] Lớp chặn đường: ClosurePolygon, ClosureLayer, mã nội dung sha256 trên dữ liệu chuẩn hóa, crosses, containing, access_point; nạp từ lớp vùng ngập và vùng do người vẽ — backend/src/cuunan/geo/closures.py (mới) — DoD: T007 xanh; hợp đồng theo data-model.md mục 1–2; không thêm phụ thuộc — bằng chứng: backend/tests/test_closures.py::test_content_hash_changes_on_vertex_edit, backend/tests/test_closures.py::test_invalid_polygon_rejected, backend/tests/test_closures.py::test_segment_crossing_detected_with_edge_tolerance; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: nền tảng sẵn sàng; User Story 2 đến 6 làm song song được theo vai.

---

## Phase 4: User Story 2 — Tuyến đường bộ tránh vùng ngập [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: mỗi lệnh đường bộ có tuyến không giao vùng ngập, thời gian tính trên tuyến đó, phương án ghi phiên bản
lớp chặn; sự vụ trong vùng ngập có điểm tiếp cận; không tới được thì nói rõ, không lấp bằng ước lượng.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_flood_routing.py tests/test_closures.py -q` (bộ định tuyến giả lập).

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T009 [P] [US2] [GĐ1] [Vai E] [~1.5h] Kiểm thử tuyến ngắn nhất cắt đa giác thì tuyến trả về không giao đa giác (kiểm bằng ClosureLayer.crosses, không tin bộ định tuyến); validator trường tuyến của Assignment — backend/tests/test_flood_routing.py (mới) — DoD: test_route_avoids_flood_polygon và test_assignment_route_fields_validated đỏ trước T013 đến T016 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: không chuyển vùng ngập cho bộ định tuyến và nhận cả tuyến cắt vùng chặn (ở dispatch/flood.py) thì `tests/test_flood_routing.py::test_route_avoids_flood_polygon` đỏ; lệnh tránh ngập không cần mã tham chiếu tới kho tuyến (ở domain/models.py) thì `tests/test_flood_routing.py::test_assignment_route_fields_validated` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T010 [P] [US2] [GĐ1] [Vai E] [~1h] Kiểm thử đổi lớp chặn rồi giải lại thì closures_snapshot ghi phiên bản mới; phương án cũ giữ phiên bản cũ — backend/tests/test_flood_routing.py — DoD: test_resolve_records_new_closures_snapshot đỏ trước T015 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: phương án ghi dòng ghi chú ma trận thay cho phiên bản lớp chặn đã dùng (ở dispatch/solver.py) thì `tests/test_flood_routing.py::test_resolve_records_new_closures_snapshot` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T011 [P] [US2] [GĐ1] [Vai E] [~2h] Kiểm thử sự vụ trong vùng ngập dừng ở mép kèm ghi chú chặng đường thủy; P1 mà mọi đường bộ bị chặn và không ca nô sẵn sàng thì không có lệnh đường bộ, nằm trong danh sách chưa có đội với lý do "không đội nào tới được", vẫn P1, không cặp nào dùng ước lượng — backend/tests/test_flood_routing.py — DoD: test_incident_inside_polygon_stops_at_edge và test_unreachable_p1_stays_p1_with_reason đỏ trước T017 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: sự vụ trong vùng ngập không bị đánh dấu chỉ tới điểm tiếp cận (ở dispatch/flood.py) thì `tests/test_flood_routing.py::test_incident_inside_polygon_stops_at_edge` đỏ; cặp không tới được bằng đường bộ (căn cứ ngập, bộ định tuyến báo không có tuyến) được đưa về ước lượng đường thẳng (ở dispatch/flood.py) thì `tests/test_flood_routing.py::test_unreachable_p1_stays_p1_with_reason` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T012 [P] [US2] [GĐ1] [Vai E] [~1.5h] Kiểm thử tin thực địa không dấu "nuoc ngap toi mai roi, nha o thon Phu Thu xa Hoa Thinh huyen Tay Hoa Phu Yen, 5 nguoi ket" đã định vị mức thôn: tuyến tới tọa độ đã giải, nhãn độ phân giải đúng, không giao đa giác; giải hai lần cho cùng tuyến, cùng thời gian, cùng closures_snapshot và không gọi LLM — backend/tests/test_flood_routing.py — DoD: test_field_input_location_routed_at_hamlet_resolution và test_routes_deterministic_without_llm đỏ trước T015; dữ liệu tổng hợp — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: sự vụ chỉ rõ tới thôn, tổ bị loại khỏi điều động (ở dispatch/solver.py) thì `tests/test_flood_routing.py::test_field_input_location_routed_at_hamlet_resolution` đỏ; băm hình học tuyến mang thêm thời điểm tính (mất tính tất định) (ở dispatch/routes.py) thì `tests/test_flood_routing.py::test_routes_deterministic_without_llm` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [ ] T013 [US2] [GĐ1] [Vai D] [~3h] Lời gọi dịch vụ định tuyến: /route với exclude_polygons từ lớp chặn, thời hạn theo cấu hình, giải mã polyline6, lỗi và quá hạn thành ngoại lệ có kiểu — backend/src/cuunan/geo/valhalla.py (mới) — DoD: kiểm thử với bộ định tuyến giả lập xanh; không gọi địa chỉ ngoài CUUNAN_ROUTER_URL; tra tài liệu hiện hành bằng context7 trước khi viết
- [x] T014 [US2] [GĐ1] [Vai D] [~4h] Nguồn thời gian FloodAwareMatrix trên cổng RoutingMatrix: chỉ tính các ô bộ giải cần, chụp dữ liệu dưới store.lock rồi gọi ngoài khóa, kiểm lại mọi tuyến bằng ClosureLayer.crosses trước khi nhận — backend/src/cuunan/geo/matrix.py — DoD: T009 xanh; không có lời gọi mạng trong lúc giữ store.lock — Cập nhật 24/12 (Claude, Minh chưa rà): nguồn thời gian nằm ở dispatch/flood.py, không ở geo/matrix.py như tên tệp trong việc này; mọi tuyến được kiểm lại bằng crosses(), không gọi bộ định tuyến khi giữ khóa kho — bằng chứng: backend/tests/test_flood_routing.py::test_route_avoids_flood_polygon; backend/tests/test_routes_api.py::test_router_is_never_called_under_store_lock
- [x] T015 [US2] [GĐ1] [Vai B] [~4h] Bộ giải chọn nguồn thời gian theo phương tiện, gán route_ref là mã tham chiếu, route_source và closures_snapshot dạng layer_id@content_hash; lưu hình học vào kho tuyến — backend/src/cuunan/dispatch/solver.py — DoD: T010, T012 xanh; backend/src/cuunan/dispatch/routes.py (mới) có RouteGeometry và kho tuyến; bài hồi quy S1 của nhánh tích hợp vẫn xanh khi CUUNAN_ROUTER=none — bằng chứng: backend/tests/test_flood_routing.py::test_field_input_location_routed_at_hamlet_resolution, backend/tests/test_flood_routing.py::test_resolve_records_new_closures_snapshot, backend/tests/test_flood_routing.py::test_routes_deterministic_without_llm; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T016 [US2] [GĐ1] [Vai B] [~3h] Hợp đồng: trường mới của Assignment và DispatchPlan có giá trị mặc định và validator; sửa chú thích route_ref; PLAN:DE_XUAT ghi closures_snapshot, route_ref, route_source, geometry_hash và không ghi tọa độ — backend/src/cuunan/domain/models.py — DoD: test_assignment_route_fields_validated xanh; backend/src/cuunan/service/center.py ghi nhật ký theo data-model.md mục 6; `pnpm gen:api` sinh lại web/src/lib/api/types.ts — bằng chứng: backend/tests/test_flood_routing.py::test_assignment_route_fields_validated (43493df); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T017 [US2] [GĐ1] [Vai B] [~3h] Điểm tiếp cận và không tới được: access_point_only, thời gian chỉ tính chặng đường bộ; cặp không có tuyến đánh dấu không tới được, không thay bằng ước lượng; lý do "không đội nào tới được" thêm vào bảng lý do chưa có đội của F14 — backend/src/cuunan/dispatch/solver.py — DoD: T011 xanh; P1 không đội tới được sinh cảnh báo thiếu đội của F14 và ở lại TRIAGED (dựa vào bản sửa GĐ0 của F01 thôi tự sang ESCALATED; chưa gộp thì báo Vai A, không tự sửa center.py) — bằng chứng: backend/tests/test_flood_routing.py::test_incident_inside_polygon_stops_at_edge, backend/tests/test_flood_routing.py::test_unreachable_p1_stays_p1_with_reason; xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 5: User Story 3 — Ca nô tính theo mặt nước [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: đội ca nô tính theo đường chim bay trên mặt nước, không phụ thuộc lớp chặn đường bộ.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_flood_routing.py -q -k boat`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T018 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm thử chi phí ca nô bằng đường chim bay ở tốc độ ca nô, không gọi bộ định tuyến đường bộ, route_source mat_nuoc — backend/tests/test_flood_routing.py — DoD: test_boat_cost_is_straight_line_not_road_graph đỏ trước T020 — Cập nhật 24/12 (Claude, Minh chưa rà): thời gian ca nô tỷ lệ với khoảng cách thẳng, bộ định tuyến đường bộ không được gọi lần nào; hệ số 1,4 giữ (quyết định 31/12, T020) nên nhãn tuyến nói rõ hệ số; không đỏ trước, thử cho ca nô hỏi bộ định tuyến và thử bỏ hệ số khỏi nhãn thì kiểm thử đỏ — bằng chứng: backend/tests/test_flood_routing.py::test_boat_cost_is_straight_line_not_road_graph
- [x] T019 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm thử thêm vùng chặn cắt đường bộ ngắn nhất thì thời gian đội đường bộ đổi (hoặc không tới được), thời gian ca nô giữ nguyên — backend/tests/test_flood_routing.py — DoD: test_road_closure_changes_road_eta_not_boat đỏ trước T020 — Cập nhật 24/12 (Claude, Minh chưa rà): thêm vùng chặn thì đội xe đi lâu hơn hoặc không tới được, ca nô giữ nguyên thời gian; không đỏ trước, thử không chuyển vùng chặn cho bộ định tuyến và thử bỏ phép cấm cặp không tới được thì kiểm thử đỏ — bằng chứng: backend/tests/test_flood_routing.py::test_road_closure_changes_road_eta_not_boat

### Cài đặt

- [x] T020 [US3] [GĐ1] [Vai D] [~2h] Nguồn thời gian WaterMatrix cho ca nô: đường chim bay, CUUNAN_BOAT_SPEED_KMH, không hệ số đường vòng, hình học là đoạn thẳng — backend/src/cuunan/geo/matrix.py — DoD: T018, T019 xanh; việc bỏ hệ số 1,4 cho ca nô được chủ spec F14 đồng ý trước khi gộp (research.md R7) — Vai A quyết 31/12/2026: giữ hệ số 1,4 cho ca nô, vì ca nô phải vòng tránh nhà, cây, dòng xiết; vế "không hệ số đường vòng" của câu việc bỏ. Nhãn tuyến nói rõ hệ số — bằng chứng: backend/tests/test_flood_routing.py::test_boat_cost_is_straight_line_not_road_graph

---

## Phase 6: User Story 4 — Vùng chặn đường do người vẽ và tuyến trên bản đồ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: người trực vẽ và gỡ được vùng chặn, có nhật ký; người chỉ huy thấy tuyến trên bản đồ trước khi duyệt;
nhật ký không chứa tọa độ.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_closures_api.py tests/test_routes_api.py -q`; `cd web && pnpm test:e2e`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T021 [P] [US4] [GĐ1] [Vai E] [~2h] Kiểm thử thêm vùng chặn: phiên bản mới và đúng một bản ghi CLOSURE:THEM có băm lý do; phương án đang chờ chỉ bị gắn cờ, không tính lại; vai trò đội bị chặn; gửi lại cùng đa giác không sinh phiên bản thừa; gỡ vùng ngập lưu sẵn bị từ chối — backend/tests/test_closures_api.py (mới) — DoD: test_drawn_closure_new_version_one_ledger_entry, test_pending_plan_flagged_not_recomputed, test_team_role_cannot_draw_closure, test_same_closure_twice_is_one_version đỏ trước T024 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: thêm vùng chặn không ghi nhật ký CLOSURE:THEM (ở service/center.py) thì `tests/test_closures_api.py::test_drawn_closure_new_version_one_ledger_entry` đỏ; đổi lớp chặn không đánh dấu phương án đang chờ duyệt (ở service/center.py) thì `tests/test_closures_api.py::test_pending_plan_flagged_not_recomputed` đỏ; cùng đa giác vẽ lần hai không được nhận ra là bản đã có (ở service/center.py) thì `tests/test_closures_api.py::test_same_closure_twice_is_one_version` đỏ; thêm vùng chặn bỏ kiểm vai (ở service/center.py) thì `tests/test_closures_api.py::test_team_role_cannot_draw_closure` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T042 [P] [US4] [GĐ1] [Vai E] [~0.5h] Kiểm thử vùng chặn do người vẽ còn sau khi dựng lại CommandCenter trên cùng thư mục trạng thái; tệp hỏng thì màn điều động báo chưa khôi phục và closures_snapshot ghi phiên bản thực dùng — backend/tests/test_closures_api.py — DoD: test_drawn_closures_survive_restart đỏ trước T043 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: khởi động không phát lại tệp vùng chặn do người vẽ (ở service/center.py) thì `tests/test_closures_api.py::test_drawn_closures_survive_restart` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T022 [P] [US4] [GĐ1] [Vai E] [~1.5h] Kiểm thử nhật ký chỉ có mã tuyến và băm, không tọa độ; điểm cuối tuyến chỉ cho truc_xa và chi_huy; trước khi duyệt không có tuyến nào trong thẻ nhiệm vụ của đội — backend/tests/test_routes_api.py (mới) — DoD: test_ledger_has_route_ref_not_coordinates, test_routes_endpoint_needs_desk_role, test_no_route_reaches_team_before_approval đỏ trước T025 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: nhật ký PLAN:DE_XUAT ghi tọa độ tuyến thay cho băm hình học (ở service/center.py) thì `tests/test_routes_api.py::test_ledger_has_route_ref_not_coordinates` đỏ; kho tuyến bỏ kiểm vai (ở service/center.py) thì `tests/test_routes_api.py::test_routes_endpoint_needs_desk_role`, `tests/test_routes_api.py::test_no_route_reaches_team_before_approval` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T023 [US4] [GĐ1] [Vai D] [~2h] Kiểm thử giao diện: tuyến đường bộ nét liền, ca nô nét đứt, nhãn nguồn và phiên bản lớp chặn; vẽ vùng chặn làm hiện "lớp chặn đường đã đổi sau khi lập phương án, nên đề xuất lại" — web/e2e/routes.spec.ts (mới) — DoD: chạy được bằng `pnpm test:e2e` với API cục bộ và bộ định tuyến giả lập; đỏ trước T026, T027 — bằng chứng: `web/e2e/routes.spec.ts` (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T024 [US4] [GĐ1] [Vai B] [~4h] Thêm và gỡ vùng chặn: POST /api/closures, DELETE /api/closures/{closure_id}, GET /api/reference/closures; lý do qua bộ che dữ liệu cá nhân; CLOSURE:THEM và CLOSURE:GO; gắn closures_changed cho phương án DE_XUAT; sự kiện SSE closures.changed — backend/src/cuunan/api/main.py — DoD: T021 xanh; backend/src/cuunan/service/center.py giữ store.lock khi đổi lớp chặn; khớp contracts/routing-api.md mục 2–4 — bằng chứng: backend/tests/test_closures_api.py::test_drawn_closure_new_version_one_ledger_entry, backend/tests/test_closures_api.py::test_pending_plan_flagged_not_recomputed, backend/tests/test_closures_api.py::test_same_closure_twice_is_one_version, backend/tests/test_closures_api.py::test_team_role_cannot_draw_closure; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T043 [US4] [GĐ1] [Vai B] [~1.5h] Ghi vùng chặn do người vẽ vào tệp trạng thái theo kiểu chỉ nối thêm, nạp lại lúc khởi động; nạp lỗi thì đặt cờ chưa khôi phục — backend/src/cuunan/service/center.py — DoD: T042 xanh; tệp nằm trong backend/.state/ (đã bị .gitignore loại); lý do trong tệp là bản đã che — bằng chứng: backend/tests/test_closures_api.py::test_drawn_closures_survive_restart; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T025 [US4] [GĐ1] [Vai B] [~2h] Điểm cuối GET /api/dispatch/{plan_id}/routes và GET /api/routing/status từ kho tuyến; kiểm vai trò — backend/src/cuunan/api/main.py — DoD: T022 xanh; khớp contracts/routing-api.md mục 1 và 5 — bằng chứng: backend/tests/test_routes_api.py::test_ledger_has_route_ref_not_coordinates, backend/tests/test_routes_api.py::test_no_route_reaches_team_before_approval, backend/tests/test_routes_api.py::test_routes_endpoint_needs_desk_role; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T026 [US4] [GĐ1] [Vai D] [~4h] Lớp tuyến trên bản đồ (đường bộ nét liền, ca nô nét đứt, cờ cắt vùng ngập) và nhãn nguồn tuyến, phiên bản lớp chặn, ghi chú chặng đường thủy trên màn điều động — web/src/components/map/incident-map.tsx — DoD: phần tuyến của T023 xanh; web/src/components/console/dispatch-view.tsx viết nhãn tiếng Việt có dấu; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/routes.spec.ts` ca "tuyen cua phuong an" (máy chủ thật, 02/01/2027, tuyến giả lập)
- [x] T027 [US4] [GĐ1] [Vai D] [~4h] Công cụ vẽ vùng chặn đường trên bản đồ, bắt buộc lý do, chỉ hiện cho truc_xa và chi_huy; báo "nên đề xuất lại" khi lớp chặn đổi — web/src/components/map/closure-draw.tsx (mới) — DoD: phần vẽ của T023 xanh; chạy OFFLINE — bằng chứng: `web/e2e/routes.spec.ts` ca "ve vung chan", "khong dung chuot", "vai khong duoc ve" (máy chủ thật, 02/01/2027)
- [x] T028 [US4] [GĐ1] [Vai D] [~2h] Khi đội báo "Không tiếp cận được" (F15), màn điều động gợi ý người trực vẽ vùng chặn quanh vị trí đội báo; không tự thêm — web/src/components/console/dispatch-view.tsx — DoD: gợi ý hiện, lớp chặn không đổi cho tới khi người lưu; kiểm tay theo quickstart B4 — bằng chứng: `web/e2e/orders.spec.ts` ca "doi bao khong tiep can duoc: goi y ve vung chan, khong tu them" (máy chủ thật, 02/01/2027)

---

## Phase 7: User Story 5 — Dự phòng khi bộ định tuyến vắng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: mất bộ định tuyến không làm mất phương án; nguồn trực tuyến không được dùng như thể nó tránh ngập.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_routing_fallback.py -q`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T029 [P] [US5] [GĐ1] [Vai E] [~1.5h] Kiểm thử bộ định tuyến quá hạn hoặc lỗi: phương án vẫn ra bằng ước lượng, cờ crosses_closure cho lệnh có đường thẳng cắt lớp chặn, closures_snapshot bắt đầu bằng "chưa áp dụng vùng ngập" kèm lý do, fallback_pairs đúng — backend/tests/test_routing_fallback.py (mới) — DoD: test_router_down_falls_back_with_crossing_flag đỏ trước T031 — bằng chứng: không đỏ trước; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: lệnh ước lượng khi bộ định tuyến vắng không mang cờ cắt vùng chặn (ở dispatch/flood.py) thì `tests/test_routing_fallback.py::test_router_down_falls_back_with_crossing_flag` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T030 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm thử bật nguồn thời gian trực tuyến mà lớp chặn có đa giác trong vùng hoạt động thì đội đường bộ không dùng nguồn đó; lớp chặn rỗng thì dùng và nhãn ghi "chưa tính vùng ngập" — backend/tests/test_routing_fallback.py — DoD: test_online_matrix_not_used_when_closures_present đỏ trước T032; không có lời gọi mạng thật (giả lập nguồn trực tuyến) — Cập nhật 18/12 (Claude, Minh chưa rà): đỏ trước ở 3d48ffc (Goong vẫn được gọi khi có vùng ngập tổng hợp trong địa bàn); thêm ca vùng chặn vẽ sau khi khởi động và ca đa giác ngoài địa bàn; kiểm thử Goong cũ của `test_center_routing.py` nay chạy trên lớp chặn rỗng — bằng chứng: backend/tests/test_routing_fallback.py::test_online_matrix_not_used_when_closures_present; backend/tests/test_routing_fallback.py::test_online_matrix_used_when_closures_empty; backend/tests/test_routing_fallback.py::test_only_polygons_in_the_operating_area_block_the_online_source

### Cài đặt

- [x] T031 [US5] [GĐ1] [Vai B] [~3h] Dự phòng: quá hạn hoặc lỗi thì ước lượng đường chim bay, gắn crosses_closure bằng phép giao, đặt closures_snapshot và fallback_pairs; nhãn "ước lượng, chưa tránh vùng ngập" trên màn điều động — backend/src/cuunan/dispatch/solver.py — DoD: T029 xanh; web/src/components/console/dispatch-view.tsx hiện nhãn và cờ — Cập nhật 18/12 (Claude, Minh chưa rà): phần backend đã có (T029 xanh, dispatch/flood.py); phần màn điều động làm ngày 18/12: mỗi lệnh ghi nguồn tuyến (tránh ngập, dừng ở mép, mặt nước, ước lượng) và cờ "đường thẳng cắt vùng ngập, kiểm với đội"; câu chung ghi lý do chưa áp dụng vùng ngập, số cặp phải ước lượng và lớp chặn đã đổi (`web/src/lib/plans.ts`, `web/test/route-notes.test.mjs`) — bằng chứng: backend/tests/test_routing_fallback.py::test_router_down_falls_back_with_crossing_flag; backend/tests/test_routing_fallback.py::test_router_error_falls_back_too
- [x] T032 [US5] [GĐ1] [Vai B] [~1.5h] Chọn nguồn thời gian: không chọn nguồn trực tuyến cho đội đường bộ khi lớp chặn có đa giác giao vùng hoạt động — backend/src/cuunan/geo/matrix.py — DoD: T030 xanh; không sửa luật POL-007 của nhánh tích hợp — Cập nhật 18/12 (Claude, Minh chưa rà): `geo/matrix.py` thêm `closures_block_online` (khung bao đa giác giao khung địa bàn; không có dữ liệu địa bàn thì chặn) và `GoongMatrix.prefetch(blocked_reason=...)`; `CommandCenter._prefetch_matrix` chụp lớp chặn cùng bài toán. Không đổi luật POL-007 — bằng chứng: backend/tests/test_routing_fallback.py::test_online_matrix_not_used_when_closures_present; backend/tests/test_routing_fallback.py::test_closure_drawn_later_also_stops_the_online_source

---

## Phase 8: User Story 6 — So sánh với luật "đội gần nhất" [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bảng số đo trên cùng kịch bản cho hội đồng Chung kết, cả ca tốt lẫn ca hỏng.

**Kiểm thử độc lập**: `cd backend && uv run pytest tests/test_routing_report.py -q`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T033 [P] [US6] [GĐ1] [Vai C] [~1.5h] Kiểm thử báo cáo có p95 thời gian tiếp cận của cả hai phương án, cả hai đo trên tuyến tránh ngập của đúng đội được chọn — backend/tests/test_routing_report.py (mới) — DoD: test_report_has_p95_for_both_policies đỏ trước T035; chạy trên bộ định tuyến giả lập — Cập nhật 24/12 (Claude, Minh chưa rà): báo cáo có p95 của cả hai phương án, đo trên tuyến tránh ngập của đúng đội được chọn — bằng chứng: backend/tests/test_routing_report.py::test_report_has_p95_for_both_policies
- [x] T034 [P] [US6] [GĐ1] [Vai C] [~1h] Kiểm thử báo cáo ghi nguồn và phiên bản mạng đường và lớp vùng ngập (ghi rõ dữ liệu tổng hợp), số sự vụ không tới được mỗi phương án, danh sách ca chậm hơn, nhãn [Mục tiêu] cho số chưa đo trên tập giữ riêng — backend/tests/test_routing_report.py — DoD: test_report_states_sources_unreachable_and_labels đỏ trước T035 — Cập nhật 24/12 (Claude, Minh chưa rà): báo cáo ghi nguồn, phiên bản, số sự vụ không tới được, ca chậm hơn và nhãn — bằng chứng: backend/tests/test_routing_report.py::test_report_states_sources_unreachable_and_labels

### Cài đặt

- [x] T035 [US6] [GĐ1] [Vai C] [~4h] Lệnh cuunan-routing-compare: chạy bộ giải có tuyến tránh ngập và luật đội gần nhất theo đường chim bay trên từng kịch bản, đo cả hai trên tuyến tránh ngập, tính p95, số không tới được, khoảng tin cậy bootstrap nếu đủ ca; xuất bảng Markdown — backend/src/cuunan/replay/routing_compare.py (mới) — DoD: T033, T034 xanh; backend/pyproject.toml có script mới; phương pháp theo research.md R9 — Cập nhật 24/12 (Claude, Minh chưa rà): lệnh chạy được trên 53 kịch bản tổng hợp; số chính p95 chưa kết luận được — bằng chứng: eval/routing/BAO-CAO.md
- [x] T036 [US6] [GĐ1] [Vai E] [~3h] Ít nhất 10 kịch bản đường ngập mẫu tổng hợp (đội, sự vụ, đa giác riêng cho định tuyến, có ca P1 không tới được và ca sự vụ trong vùng ngập) — eval/routing/kich-ban-duong-ngap.yaml (mới) — DoD: data/reference/closures/ (mới) có đa giác tổng hợp ghi nguồn; không dùng lớp vùng ngập S1 làm bằng chứng; qua hook kiểm số điện thoại và email — Cập nhật 24/12 (Claude, Minh chưa rà): 53 kịch bản tổng hợp (13 dựng tay, 40 rút ngẫu nhiên), đa giác riêng ghi nguồn, không lấy từ S1 — bằng chứng: backend/tests/test_routing_report.py::test_scenario_file_covers_the_required_situations

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T037 [P] [GĐ1] [Vai E] [~2h] Kiểm thử với dịch vụ định tuyến thật trên ô đã dựng: tuyến tránh một đa giác tổng hợp, kiểm lại bằng phép giao; tự bỏ qua khi dịch vụ vắng — backend/tests/test_routing_engine_live.py (mới) — DoD: xanh trên laptop demo khi bật profile routing; bỏ qua (không đỏ) trên CI — Cập nhật 24/12 (Claude, Minh chưa rà): đã viết và tự bỏ qua khi vắng dịch vụ; chưa chạy lần nào với dịch vụ thật nên chưa đánh dấu xong — bằng chứng: backend/tests/test_routing_engine_live.py
- [x] T038 [P] [GĐ1] [Vai B] [~2h] Đo thời gian lập phương án có tuyến cho khoảng 60 sự vụ và 8 đội, bộ định tuyến giả lập có độ trễ — backend/tests/test_routing_perf.py (mới) — DoD: số đo ghi vào plan.md; chỉ bỏ nhãn [Mục tiêu] của SC-003 khi đã đo trên laptop demo — Cập nhật 24/12 (Claude, Minh chưa rà): đo ở máy phát triển, ghi vào plan.md; SC-003 giữ nhãn [Mục tiêu] tới khi đo trên laptop demo — bằng chứng: backend/tests/test_routing_perf.py
- [ ] T039 [GĐ1] [Vai D] [~0.5h] Ghi chú vào ADR-0004: tuyến tránh ngập tính sẵn dời từ GĐ0 sang GĐ1; kết quả spike exclude_polygons; ca nô theo đường chim bay — docs/adr/0004-vroom-cho-mvp-valhalla-ortools-sau.md — DoD: Vai A duyệt
- [x] T040 [GĐ1] [Vai A] [~0.5h] Khai báo dùng AI cho phần mã GĐ1 của F23 và nguồn ngoài sản phẩm (dịch vụ Valhalla MIT, dữ liệu OSM ODbL) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho mã định tuyến, dịch vụ và dữ liệu đường kèm giấy phép — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T041 [GĐ1] [Vai E] [~1h] Chạy kiểm chứng quickstart phần B ở chế độ OFFLINE và cập nhật mục Hiện trạng của spec — specs/023-flood-aware-routing/quickstart.md — DoD: các bước B cho kết quả mong đợi; Hiện trạng ghi kiểm thử đã xanh và số đo có [Đã đo: …] — Cập nhật 24/12 (Claude, Minh chưa rà): đã chạy B2, B3 (bỏ qua vì vắng dịch vụ) và B6 trên máy phát triển, cập nhật Hiện trạng; còn B1, B4, B5 trên laptop demo với dịch vụ thật và rút mạng — bằng chứng: specs/023-flood-aware-routing/quickstart.md
- [x] T044 [GĐ1] [Vai B] [~2h] Bộ giải trả cùng một phương án khi có hai phương án cùng tổng chi phí (thêm ngày 24/12, thấy khi chạy T035; chung với F14 FR-002) — backend/src/cuunan/dispatch/solver.py — DoD: giải 40 lần kịch bản R14, R22, R25, R28, R34 của eval/routing/kich-ban-duong-ngap.yaml ra cùng đội; kiểm thử đỏ trước khi sửa — Cập nhật 24/12 (Claude, Minh chưa rà): giải 40 lần mỗi kịch bản ra đúng một phương án; cùng phép thử trên bộ giải cũ (b6561bab) ra hai phương án ở R14 và R22 — bằng chứng: `backend/tests/test_dispatch_arrival.py::test_scenarios_that_used_to_flip_give_one_plan`

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng 3 việc, 1,5 giờ: Vai A 1h, Vai E 0,5h. Không việc nào đổi mã sản phẩm; Vai D không có việc F23 trước đóng băng
để dành giờ cho nền bản đồ (F12).

- T002 · Vai E · ~0.5h · kiểm thử khóa: phương án và nhật ký nói chưa tính vùng ngập
- T003 · Vai A · ~0.5h · sửa lời "tuyến tránh ngập tính sẵn" trong kịch bản demo, slide, báo cáo
- T001 · Vai A · ~0.5h · khai báo AI cho bản nháp

Không cắt T002 và T003: đây là phần AG8 của F23 cho Vòng Loại.

### GĐ1 (13/12 → 07/01)

Việc chuyển từ GĐ0 sang GĐ1 và lý do:
- Tuyến tránh ngập tính sẵn cho S1 (ADR-0004, báo cáo dự án mục 10.1 dòng 7): không có dữ liệu đường đã dựng, không có
  bộ định tuyến, lớp vùng ngập là dữ liệu tổng hợp quanh tâm xã nên "tránh" không mang nghĩa thật. Giờ của Vai D trước
  đóng băng dành cho nền bản đồ.

Tổng 41 việc, 88,5 giờ: Vai B 32h, Vai D 27,5h, Vai E 22h, Vai C 6,5h, Vai A 0,5h. Ước lượng này khoảng 11,1
ngày-người, vượt cỡ L (4–6) của danh mục; trưởng nhóm quyết (câu hỏi số 1 ở `checklists/requirements.md`).
Theo báo cáo dự án mục 10.2, tuần 2 (20–26/12) là tuần định tuyến tránh ngập.

Tuần 1 (13–19/12), nền tảng:
- T004 · Vai D · ~3h · spike: exclude_polygons, điểm trong vùng bị loại, bộ nhớ
- T005 · Vai D · ~3h · dựng ô định tuyến, dịch vụ routing trong compose
- T006 · Vai B · ~2h · bộ định tuyến giả lập, biến cấu hình
- T007 · Vai E · ~1.5h · kiểm thử lớp chặn, mã nội dung, phép giao
- T008 · Vai B · ~4h · lớp chặn đường, điểm tiếp cận

Tuần 2 (20–26/12), User Story 2 và 3:
- T009 · Vai E · ~1.5h · kiểm thử tuyến không giao đa giác
- T010 · Vai E · ~1h · kiểm thử phiên bản mới khi giải lại
- T011 · Vai E · ~2h · kiểm thử điểm tiếp cận, P1 không tới được
- T012 · Vai E · ~1.5h · kiểm thử tin thực địa, tính tất định
- T013 · Vai D · ~3h · lời gọi dịch vụ định tuyến
- T014 · Vai D · ~4h · FloodAwareMatrix ngoài khóa, kiểm lại bằng phép giao
- T015 · Vai B · ~4h · bộ giải gán route_ref và closures_snapshot, kho tuyến
- T016 · Vai B · ~3h · hợp đồng, nhật ký không tọa độ
- T017 · Vai B · ~3h · điểm tiếp cận, không tới được
- T018 · Vai E · ~1h · kiểm thử chi phí ca nô
- T019 · Vai E · ~1h · kiểm thử vùng chặn không đổi thời gian ca nô
- T020 · Vai D · ~2h · WaterMatrix cho ca nô

Tuần 3 (27/12–02/01), User Story 4, 5 và 6:
- T021 · Vai E · ~2h · kiểm thử thêm và gỡ vùng chặn
- T022 · Vai E · ~1.5h · kiểm thử nhật ký, quyền xem tuyến
- T023 · Vai D · ~2h · kiểm thử giao diện tuyến và vùng chặn
- T024 · Vai B · ~4h · API vùng chặn, nhật ký CLOSURE
- T042 · Vai E · ~0.5h · kiểm thử vùng chặn còn sau khởi động lại
- T043 · Vai B · ~1.5h · lưu và nạp lại vùng chặn do người vẽ
- T025 · Vai B · ~2h · API tuyến, trạng thái bộ định tuyến
- T026 · Vai D · ~4h · lớp tuyến và nhãn trên màn điều động
- T027 · Vai D · ~4h · công cụ vẽ vùng chặn
- T028 · Vai D · ~2h · gợi ý vẽ vùng chặn từ báo cáo của đội
- T029 · Vai E · ~1.5h · kiểm thử dự phòng có cờ
- T030 · Vai E · ~1h · kiểm thử không dùng nguồn trực tuyến khi có lớp chặn
- T031 · Vai B · ~3h · dự phòng có cờ và nhãn
- T032 · Vai B · ~1.5h · chọn nguồn thời gian theo lớp chặn
- T033 · Vai C · ~1.5h · kiểm thử p95 hai phương án
- T034 · Vai C · ~1h · kiểm thử nguồn, ca hỏng, nhãn
- T035 · Vai C · ~4h · lệnh so sánh
- T036 · Vai E · ~3h · 10 kịch bản đường ngập mẫu

Tuần 4 (03–07/01), đo và hoàn thiện:
- T037 · Vai E · ~2h · kiểm thử với dịch vụ thật
- T038 · Vai B · ~2h · đo thời gian lập phương án
- T039 · Vai D · ~0.5h · ghi chú ADR-0004
- T040 · Vai A · ~0.5h · khai báo AI GĐ1
- T041 · Vai E · ~1h · quickstart OFFLINE, cập nhật Hiện trạng
- T044 · Vai B · ~2h · bộ giải trả cùng phương án khi chi phí bằng nhau

Nếu trễ, cắt theo thứ tự: T028 (gợi ý từ nút của đội), rồi T027 (vẽ trên bản đồ; vùng chặn vẫn thêm được qua API),
rồi T038 (giữ nhãn [Mục tiêu] cho SC-003). Không cắt T009, T011, T015, T017, T029, T033, T042, T043: đó là phần an toàn và phần
số đo trước hội đồng. Nếu spike T004 cho thấy dịch vụ không chạy nổi trên laptop demo, giữ toàn bộ logic với bộ định
tuyến giả lập và dùng tuyến tính sẵn có nhãn `cached` cho kịch bản Chung kết.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F23-01 | `backend/tests/test_flood_routing.py::test_route_avoids_flood_polygon`; `backend/tests/test_closures.py::test_segment_crossing_detected_with_edge_tolerance` | T007, T008, T009, T013, T014 |
| AC-F23-02 | `backend/tests/test_closures.py::test_content_hash_changes_on_vertex_edit`; `backend/tests/test_flood_routing.py::test_resolve_records_new_closures_snapshot` | T007, T008, T010, T015 |
| AC-F23-03 | `backend/tests/test_flood_routing.py::test_boat_cost_is_straight_line_not_road_graph` | T018, T020 |
| AC-F23-04 | `backend/tests/test_routing_report.py::test_report_has_p95_for_both_policies` | T033, T035, T036 |
| AC-F23-05 | `backend/tests/test_routing_honesty.py::test_plan_without_flood_routing_says_so` | T002, T003 |
| AC-F23-06 | `backend/tests/test_flood_routing.py::test_incident_inside_polygon_stops_at_edge` | T008, T011, T017 |
| AC-F23-07 | `backend/tests/test_flood_routing.py::test_unreachable_p1_stays_p1_with_reason` | T011, T017 |
| AC-F23-08 | `backend/tests/test_flood_routing.py::test_field_input_location_routed_at_hamlet_resolution` | T012, T015 |
| AC-F23-09 | `backend/tests/test_flood_routing.py::test_routes_deterministic_without_llm`; `backend/tests/test_dispatch_arrival.py::test_scenarios_that_used_to_flip_give_one_plan` | T012, T015, T044 |
| AC-F23-10 | `backend/tests/test_flood_routing.py::test_road_closure_changes_road_eta_not_boat` | T019, T020 |
| AC-F23-11 | `backend/tests/test_closures_api.py::test_drawn_closure_new_version_one_ledger_entry`; `backend/tests/test_closures_api.py::test_pending_plan_flagged_not_recomputed`; `backend/tests/test_closures_api.py::test_drawn_closures_survive_restart`; `web/e2e/routes.spec.ts` | T021, T023, T024, T027, T028, T042, T043 |
| AC-F23-12 | `backend/tests/test_routes_api.py::test_ledger_has_route_ref_not_coordinates`; `backend/tests/test_routes_api.py::test_no_route_reaches_team_before_approval`; `web/e2e/routes.spec.ts` | T022, T023, T025, T026 |
| AC-F23-13 | `backend/tests/test_routing_fallback.py::test_router_down_falls_back_with_crossing_flag` | T029, T031 |
| AC-F23-14 | `backend/tests/test_routing_fallback.py::test_online_matrix_not_used_when_closures_present` | T030, T032 |
| AC-F23-15 | `backend/tests/test_routing_report.py::test_report_states_sources_unreachable_and_labels` | T034, T035, T036 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2 (GĐ0)**: không chờ ai. T002 viết sao cho chạy được cả trên commit hiện tại lẫn trên nhánh feat/goong-geo.
- **Phase 3**: chờ nhánh feat/goong-geo gộp (cổng `RoutingMatrix`). T005 cần T004; T008 cần T007 đỏ; T006 độc lập.
- **User Story 2**: cần T006, T008. T013 cần T004 (đã biết `exclude_polygons` dùng được thế nào); T014 cần T013;
  T015 cần T014 và trường `travel_time_source` của F14 (GĐ1); T016 cùng lúc với T015 (khác tệp); T017 cần T015. Lý do "không đội nào tới được" dùng bảng lý do
  chưa có đội của F14; nếu F14 chưa gộp phần đó thì F23 thêm lý do vào cùng chỗ, không làm bảng thứ hai.
- **User Story 3**: T020 cần T008 và cổng ma trận; độc lập với T013.
- **User Story 4**: T024 cần T008; T043 cần T024; T025 cần T015; T026 cần T025; T027 cần T024; T028 dùng trạng thái
  "Không tiếp cận được" của F15 (bản chính ở PR #8).
- **User Story 5**: T031 cần T014; T032 cần cổng ma trận của nhánh tích hợp.
- **User Story 6**: T035 cần T015, T020; T036 độc lập.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T002 (Vai E) và T003 (Vai A) cùng lúc.
Tuần 1: T004 (Vai D), T006 (Vai B) và T007 (Vai E) khác tệp, chạy cùng lúc.
Tuần 2: T009–T012 (Vai E) cùng lúc với T013 (Vai D); T018, T019 cùng lúc với T015.
Tuần 3: T021, T022, T029, T030 (Vai E) và T033, T034 (Vai C) khác tệp, chạy cùng lúc.
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: làm T002, T003, T001; không đổi mã sản phẩm.
2. Sau 12/12: chờ nhánh feat/goong-geo gộp, làm spike T004 trước mọi việc khác của GĐ1; nếu spike thất bại thì báo Vai A
   trước khi viết mã.
3. Làm theo tuần như khối GĐ1 ở trên: tuần 1 nền tảng, tuần 2 tuyến đường bộ và ca nô, tuần 3 vùng chặn, giao diện,
   dự phòng, so sánh, tuần 4 đo và hoàn thiện.
4. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Dữ liệu kiểm thử là dữ liệu tổng hợp: số 0900000xxx, thư điện tử @example.com; đa giác định tuyến tách khỏi lớp vùng
  ngập S1.
- Chạy `python tools/check_specs.py --strict specs/023-flood-aware-routing` trước khi mở pull request.

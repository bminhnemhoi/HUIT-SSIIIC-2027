---
description: "Danh sách việc của F33 — Trung tâm điều hành tỉnh"
---

# Tasks: F33 — Trung tâm điều hành tỉnh

**Đầu vào (Input)**: `specs/033-province-command/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F33 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi xã, đội, tài khoản và sự vụ trong kiểm thử là tổng hợp, trừ cây đơn vị hành chính.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt dữ kiện của tỉnh thí điểm, dựng cây đơn vị và bản mô phỏng trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~2h] Lấy danh sách đội của tỉnh thí điểm (loại, sức chứa, nơi đóng quân, ai điều) và ngưỡng quá tải từ Ban Chỉ huy PTDS tỉnh — data/reference/province_teams.json — DoD: câu hỏi Q1, Q6 có câu trả lời hoặc giữ giả định kèm người chốt và ngày
- [ ] T002 [GĐ2+] [Vai A] [~2h] Chốt quy chế tiếp quản (ai là chỉ huy tỉnh, lý do nào chấp nhận, báo xã bằng kênh nào) và các trường văn phòng thường trực cần trong bản tổng quan — specs/033-province-command/research.md — DoD: câu hỏi Q2, Q5 có câu trả lời; quy chế có người ký và ngày
- [ ] T003 [GĐ2+] [Vai E] [~2.5h] Script sinh cây đơn vị quốc gia → tỉnh → xã của tỉnh thí điểm từ cùng nguồn đơn vị hành chính của F08, kèm bảng ánh xạ mã cũ sang mã mới — data/tools/build_org_units.py — DoD: `data/reference/org_units.csv` sinh lại được; mọi `commune_code` của kịch bản S1 có trong cây
- [ ] T004 [GĐ2+] [Vai E] [~3h] Bản mô phỏng: tài khoản bàn trực và nhịp mô phỏng cho ba xã của S1 thuộc huyện Tây Hòa cũ (Hòa Thịnh 22276, Hòa Mỹ 22285, Sơn Thành 22250; tám xã còn lại của S1 vẫn hiện trên màn tỉnh từ tin phát lại), một tỉnh tổng hợp thứ hai có hai xã, đội tổng hợp của tỉnh (ca nô, xe, đội chuyên nghiệp), tài khoản demo cho mỗi vai, kịch bản kết nối `link_scenario.json`, `README.md` ghi "mô phỏng" — data/province_sim/ — DoD: hook dự án không cảnh báo số hay thư có dáng thật; mỗi vai của contracts/tenancy-scope.md có ít nhất một tài khoản ở mỗi tỉnh
- [x] T005 [GĐ2+] [Vai A] [~1h] Danh sách trường cấm của bản tổng quan quốc gia (số điện thoại, tên người, địa chỉ, tọa độ, mã sự vụ, mã phiếu, văn bản tin, …) — data/reference/national_forbidden_fields.txt — DoD: đủ nhóm của research.md R-14, mỗi dòng một khóa — Cập nhật 24/12 (Claude, Minh chưa rà): đủ bảy nhóm, khóa lấy theo tên trường trong mã; bản tổng quan theo xã đã được kiểm bằng danh sách này — bằng chứng: data/reference/national_forbidden_fields.txt, backend/tests/test_province_overview.py::test_overview_has_no_id_ticket_coordinate_or_text

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, cây đơn vị, cấu hình và nạp bản mô phỏng dùng cho mọi story.

- [ ] T006 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử hợp đồng (đỏ): `OrgUnit` (cấp cha), `UserScope` (vai × cấp mã, đơn vị hiệu lực thuộc danh sách), `TeamOwnership`, `CommuneLinkStatus`, `SupportRequest` (trường bắt buộc theo trạng thái), `Takeover`, `OverloadStatus`, `HeatCell`, `WhatIfQuestion` (đúng một nhóm tham số), `SimulatedPlan` (không có `plan_id`), `ShiftHandover` (thứ tự mục, người nhận khác người soạn), `NationalOverview` (`extra="forbid"`) — backend/tests/test_province_models.py — DoD: test_province_contracts_validate đỏ
- [ ] T007 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử cây đơn vị (đỏ): mở rộng mã tỉnh thành tập mã xã, tra tỉnh của một xã, ánh xạ mã cũ sang mã mới theo phiên bản cây, từ chối xã có cha không phải tỉnh — backend/tests/test_org_tree.py — DoD: test_org_tree_expand_and_alias đỏ
- [ ] T008 [GĐ2+] [Vai B] [~2.5h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/province/models.py — DoD: T006 xanh; pyright 0 lỗi — Cập nhật 24/12 (Claude, Minh chưa rà): mới có `CommuneCounts`, `OverloadStatus`, `ProvinceOverview` cho bản tổng quan chỉ đọc; các hợp đồng ghi (đề nghị, tiếp quản, giao ca, what-if) chưa làm
- [ ] T009 [GĐ2+] [Vai B] [~2h] Nạp cây đơn vị từ `data/reference/org_units.csv` và bản mô phỏng, tra cha, mở rộng tỉnh, ánh xạ mã — backend/src/cuunan/province/org_tree.py — DoD: T007 xanh
- [ ] T010 [GĐ2+] [Vai B] [~1h] Cấu hình: nguồn nhịp và chu kỳ (`CUUNAN_COMMUNE_LINK` `sim` hoặc `edge`, `CUUNAN_PROVINCE_BEAT_S`), ngưỡng quá tải (`CUUNAN_PROVINCE_OVERLOAD_MIN_P1`, `CUUNAN_PROVINCE_OVERLOAD_RATIO`, `CUUNAN_PROVINCE_OVERLOAD_RELEASE_S`), thời gian cảnh báo (`CUUNAN_PROVINCE_SUPPORT_ALERT_S`, `CUUNAN_PROVINCE_TAKEOVER_STALE_S`, `CUUNAN_PROVINCE_HANDOVER_REMIND_S`), hạn what-if (`CUUNAN_PROVINCE_WHATIF_TIMEOUT_S`), khóa băm của bản ghi từ chối (`CUUNAN_SCOPE_HMAC_KEY`), bật bản mô phỏng (`CUUNAN_PROVINCE_SIM`) — backend/src/cuunan/config.py — DoD: `backend/env.example` có biến mới, mỗi giá trị mặc định ghi "[Mục tiêu]" trong chú thích — Cập nhật 24/12 (Claude, Minh chưa rà): ngưỡng quá tải đang là hằng số ghi `[Mục tiêu]` ở `backend/src/cuunan/province/overview.py`; chưa vào cấu hình
- [ ] T011 [GĐ2+] [Vai E] [~2h] Nạp bản mô phỏng vào `CommandCenter` khi `CUUNAN_PROVINCE_SIM=1`: cây đơn vị, đội và quyền sở hữu đội (đội của S1 thuộc xã, đội tổng hợp thuộc tỉnh), tài khoản demo; `GET /api/meta` báo "mô phỏng" — backend/src/cuunan/province/sim.py — DoD: `uv run cuunan-api` với biến bật nạp đủ ba xã, hai tỉnh, đội của tỉnh; không mở kết nối mạng ra ngoài

---

## Phase 3: User Story 1 — Mỗi cấp chỉ thấy đúng địa bàn của mình [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: mọi điểm đọc lọc theo phạm vi lấy từ tài khoản; từ chối đồng nhất, có nhật ký; tỉnh không ghi vào bàn trực xã.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T012 [P] [US1] [GĐ2+] [Vai E] [~3h] Viết kiểm thử ma trận phạm vi (đỏ): mọi điểm đọc của contracts/tenancy-scope.md mục 3 × mọi vai × trong và ngoài phạm vi, trên bản mô phỏng hai tỉnh; so với bảng mong đợi sinh từ hợp đồng — backend/tests/test_province_scope_matrix.py — DoD: test_scope_matrix_read đỏ
- [ ] T013 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử từ chối đồng nhất (đỏ): mã có thật ngoài phạm vi và mã không tồn tại cùng trả 403 với cùng thân; `ACCESS:CROSS_SCOPE_DENIED` có người dùng, vai, phạm vi, loại dữ liệu, băm HMAC; quét bản ghi không thấy dữ liệu sự vụ — backend/tests/test_province_scope.py — DoD: test_denial_identical_and_logged_without_incident_data đỏ
- [ ] T014 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử thao tác ghi (đỏ): `truc_tinh`, `chi_huy_tinh` gọi duyệt, sửa mức, gọi lại, sửa vị trí, duyệt điều đội của xã không bị tiếp quản thì 403 kèm thông báo tiếng Việt; đọc vẫn 200 — backend/tests/test_province_scope.py — DoD: test_province_cannot_write_commune_desk đỏ
- [ ] T015 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử tự khai phạm vi (đỏ): tiêu đề, tham số truy vấn hay thân yêu cầu mang mã tỉnh hoặc xã khác không đổi được phạm vi; kết quả như khi không gửi — backend/tests/test_province_scope.py — DoD: test_scope_from_account_only đỏ
- [ ] T016 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử tài khoản quốc gia (đỏ): `tong_hop_quoc_gia` gọi mọi điểm đọc sự vụ, đội, bản đồ nhiệt, SSE thì 403; tải bản tổng quan đã xuất thì 200, chưa xuất thì 403 — backend/tests/test_province_scope.py — DoD: test_national_account_only_downloads_exports đỏ
- [ ] T017 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử sự kiện trực tiếp (đỏ): hai kết nối SSE của hai tỉnh; sự kiện của xã thuộc tỉnh A không tới kết nối của tỉnh B; đổi phạm vi thì máy chủ đóng kết nối — backend/tests/test_province_scope.py — DoD: test_sse_events_filtered_by_scope đỏ
- [ ] T018 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử đổi đơn vị hiệu lực (đỏ): cán bộ được giao hai tỉnh đổi phiên sang tỉnh thứ hai, màn tỉnh chỉ còn tỉnh đó, `PROVINCE:UNIT_SWITCHED` được ghi; đơn vị ngoài danh sách được giao thì 403 — backend/tests/test_province_scope.py — DoD: test_session_unit_switch_logged đỏ

### Cài đặt

- [ ] T019 [US1] [GĐ2+] [Vai B] [~1.5h] Thêm `TRUC_TINH`, `CHI_HUY_TINH`, `TONG_HOP_QUOC_GIA` vào `Role` và các dòng quyền của contracts/tenancy-scope.md mục 4 vào bảng quyền của F26, sau khi chủ F26 đồng ý (câu hỏi Q3) — backend/src/cuunan/domain/enums.py — DoD: Q3 đóng; kiểm thử ma trận quyền của F26 xanh với dòng mới
- [ ] T020 [US1] [GĐ2+] [Vai B] [~3h] `ScopeResolver`, `scope_filter`, `require_in_scope` theo research.md R-02: phạm vi chỉ từ tài khoản, mở rộng tỉnh thành xã, tiếp quản hiệu lực; một thân 403 chung — backend/src/cuunan/province/scope.py — DoD: T015 xanh; T013 xanh phần mã trả về
- [ ] T021 [US1] [GĐ2+] [Vai B] [~1h] Ghi `ACCESS:CROSS_SCOPE_DENIED` với băm HMAC của mã bị đọc bằng `CUUNAN_SCOPE_HMAC_KEY`, không kèm dữ liệu sự vụ — backend/src/cuunan/province/scope.py — DoD: T013 xanh
- [ ] T022 [US1] [GĐ2+] [Vai B] [~3h] Áp lọc phạm vi vào mọi điểm đọc hiện có (sự vụ, hàng duyệt, đội, phương án, nhật ký, hộp thư đi, báo cáo) — backend/src/cuunan/api/main.py — DoD: T012 xanh với các điểm đã có ở dace1a6 — Cập nhật 24/12 (Claude, Minh chưa rà): lọc theo xã của tài khoản đã có từ F26 (`backend/src/cuunan/auth/scope.py`, `backend/tests/test_auth_scope.py`) và bản tổng quan dùng cùng bộ lọc; ma trận hai tỉnh của T012 chưa có nên chưa đạt DoD
- [ ] T023 [US1] [GĐ2+] [Vai B] [~2h] Kiểm quyền ghi theo vai và tiếp quản: thao tác của bàn trực xã chỉ cho vai tỉnh khi xã bị tiếp quản; tài khoản quốc gia chỉ tới điểm tải bản tổng quan — backend/src/cuunan/province/authz.py — DoD: T014, T016 xanh (trừ phần tải bản tổng quan, xanh ở T100)
- [ ] T024 [US1] [GĐ2+] [Vai B] [~1.5h] Lọc sự kiện SSE theo phạm vi của kết nối; đóng kết nối khi phạm vi hay tiếp quản đổi — backend/src/cuunan/api/main.py — DoD: T017 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): luồng sự kiện đã lọc theo xã (`backend/tests/test_auth_scope.py::test_event_stream_skips_other_communes`); chưa có vai tỉnh và tiếp quản nên chưa kiểm được phần đóng kết nối
- [ ] T025 [US1] [GĐ2+] [Vai B] [~1h] Điểm `POST /api/province/session-unit` theo contracts/province-api.md — backend/src/cuunan/api/province.py — DoD: T018 xanh

---

## Phase 4: User Story 2 — Bức tranh tác chiến chung của cả tỉnh [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bản đồ nhiệt, xã quá tải có ngưỡng thả, sự vụ liên xã, hàng chưa rõ xã, bảng nguồn lực.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [x] T026 [P] [US2] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử quy tắc quá tải (đỏ): bảng ca 3/7 không, 3/5 có, 2/2 không (dưới số tối thiểu), P1 đã leo thang tính là chưa có đội; đánh dấu trong ≤ 30 giây theo đồng hồ giả sau khi sự vụ đổi — backend/tests/test_province_overload.py — DoD: test_overload_rule_and_latency đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): số tính lại ở mỗi lần đọc, nên dấu đổi ngay ở lần đọc sau khi sự vụ đổi; độ trễ trên màn còn thêm chu kỳ hỏi lại của màn đó; đã thử làm sai mã và đỏ — bằng chứng: backend/tests/test_province_overload.py::test_overload_rule, backend/tests/test_province_overload.py::test_overload_rule_and_latency
- [ ] T027 [P] [US2] [GĐ2+] [Vai C] [~1h] Viết kiểm thử ngưỡng thả (đỏ): số liệu xuống dưới ngưỡng 4 phút rồi lên lại thì dấu giữ; dưới ngưỡng liên tục 5 phút thì bỏ; mỗi lần đổi dấu đúng một `PROVINCE:OVERLOAD_FLAG` kèm số P1 chưa có đội, số P1 đang mở, ngưỡng — backend/tests/test_province_overload.py — DoD: test_overload_release_hysteresis_logged đỏ
- [ ] T028 [P] [US2] [GĐ2+] [Vai D] [~1h] Viết kiểm thử bản đồ nhiệt (đỏ): tổng mọi ô bằng số sự vụ mở có tọa độ của tỉnh; sự vụ chưa có tọa độ đếm ở `unlocated`; độ phân giải 7 và 8; sự vụ của tỉnh khác không tính — backend/tests/test_province_heatmap.py — DoD: test_heatmap_counts_sum_and_unlocated đỏ
- [ ] T029 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử liên xã (đỏ): sự vụ có tin gốc mang xã ứng viên của hai xã nằm trong danh sách liên xã kèm tên hai xã, vẫn thuộc xã của vị trí — backend/tests/test_province_picture.py — DoD: test_cross_commune_listed_owner_by_location đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): chưa làm: danh sách liên xã phải nêu từng sự vụ, còn bản tổng quan này chỉ có số đếm
- [ ] T030 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử gán xã sở hữu (đỏ): sự vụ chỉ rõ tới tỉnh nằm ở hàng chưa rõ xã; chọn xã trong danh sách ứng viên thì sự vụ hiện ở bàn trực xã đó, `PROVINCE:OWNER_SET` có người chọn và các xã ứng viên; chọn xã ngoài tỉnh hay ngoài danh sách thì 409 — backend/tests/test_province_picture.py — DoD: test_set_owner_from_candidates_only đỏ
- [ ] T031 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử bảng nguồn lực (đỏ): đội của tỉnh có loại, trạng thái, vị trí, việc đang làm; đội của xã chỉ có tổng theo trạng thái, trừ xã đang bị tiếp quản thì có từng đội — backend/tests/test_province_picture.py — DoD: test_resources_province_detail_commune_aggregate đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): chưa làm: đội chưa có đơn vị sở hữu; bản tổng quan cố ý không nêu số đội đang bận, vì tài khoản một xã sẽ suy ra xã khác đang có ca
- [ ] T032 [P] [US2] [GĐ2+] [Vai D] [~2h] Viết kiểm thử đầu–cuối màn tỉnh (đỏ): đăng nhập `chi_huy_tinh` demo, mở `/tinh`, thấy bản đồ ô, xã quá tải có viền, hàng chưa rõ xã, bảng nguồn lực, nhãn "mô phỏng"; phát lại S1 làm một xã chuyển sang quá tải — web/e2e/province.spec.ts — DoD: ca "province picture" đỏ

### Cài đặt

- [ ] T033 [US2] [GĐ2+] [Vai C] [~2.5h] `OverloadTracker` theo research.md R-05: tính lại khi sự vụ của xã đổi trạng thái hay mức, đồng hồ quét 10 giây cho ngưỡng thả, ghi nhật ký, phát `province.overload` — backend/src/cuunan/province/overload.py — DoD: T026, T027 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): phần tính dấu và con số đã có ở `backend/src/cuunan/province/overview.py`; còn ngưỡng thả 5 phút, bản ghi `PROVINCE:OVERLOAD_FLAG` và sự kiện `province.overload`
- [ ] T034 [US2] [GĐ2+] [Vai D] [~0.5h] Thêm `h3` 4.5.1 (Apache-2.0) vào phụ thuộc của backend — backend/pyproject.toml — DoD: `python tools/check_licenses.py` xanh; `uv.lock` cập nhật
- [ ] T035 [US2] [GĐ2+] [Vai D] [~2h] Gom sự vụ mở có tọa độ theo ô lục giác sau khi lọc phạm vi, trả GeoJSON kèm `unlocated` — backend/src/cuunan/province/heatmap.py — DoD: T028 xanh
- [ ] T036 [US2] [GĐ2+] [Vai B] [~1.5h] Bước định vị trả mã tỉnh và danh sách xã ứng viên khi vị trí chỉ rõ tới tỉnh hay tên huyện cũ (thay đổi của F08, cùng chủ spec) — backend/src/cuunan/geo/locate.py — DoD: "Tây Hòa" trả các xã mới thuộc huyện cũ; `backend/tests/test_geo.py` xanh
- [ ] T037 [US2] [GĐ2+] [Vai B] [~2h] Danh sách liên xã, hàng chưa rõ xã, gán xã sở hữu có ghi nhật ký — backend/src/cuunan/province/picture.py — DoD: T029, T030 xanh
- [ ] T038 [US2] [GĐ2+] [Vai B] [~1.5h] Bảng nguồn lực từ `TeamOwnership` và trạng thái đội — backend/src/cuunan/province/picture.py — DoD: T031 xanh
- [ ] T039 [US2] [GĐ2+] [Vai B] [~2h] Điểm `overview`, `heatmap`, `communes`, `cross-commune`, `unassigned-commune`, `set-owner`, `resources` theo contracts/province-api.md — backend/src/cuunan/api/province.py — DoD: phần máy chủ của T032 chạy; `/docs` có nhóm điểm của tỉnh — Cập nhật 24/12 (Claude, Minh chưa rà): có `GET /api/province/overview` ở `backend/src/cuunan/api/routes_communes.py` (backend/tests/test_province_overview.py); sáu điểm còn lại chưa có
- [ ] T040 [US2] [GĐ2+] [Vai B] [~1h] Gộp sự kiện của màn tỉnh mỗi 2 giây (`province.heatmap`) và phát `province.overload`, `province.link` theo phạm vi — backend/src/cuunan/province/events.py — DoD: 50 sự vụ đổi trong 2 giây sinh đúng một `province.heatmap`
- [ ] T041 [US2] [GĐ2+] [Vai D] [~3h] Trang `/tinh` và layout riêng của màn tỉnh: bản đồ tỉnh, lớp ô, lớp xã có viền quá tải và trạng thái kết nối, từng sự vụ chỉ hiện khi phóng tới cấp xã, nhãn "mô phỏng" — web/src/app/(province)/tinh/page.tsx — DoD: T032 xanh phần bản đồ; dùng màu mức và thành phần bản đồ của F41
- [ ] T042 [US2] [GĐ2+] [Vai D] [~2.5h] Bảng bên: hàng chưa rõ xã có nút chọn xã, danh sách liên xã, bảng nguồn lực — web/src/components/province/side-panels.tsx — DoD: T032 xanh; chuỗi giao diện tiếng Việt có dấu

---

## Phase 5: User Story 3 — Xã đề nghị hỗ trợ, tỉnh điều đội của tỉnh [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: mỗi lần leo thang có một đề nghị ở hàng của tỉnh; tỉnh điều đội qua cùng bộ giải và cổng duyệt; bàn trực xã thấy trạng thái.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T043 [P] [US3] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử luồng đầy đủ (đỏ): chỉ huy xã leo thang một P1 → đề nghị `cho`; `truc_tinh` nhận → `tinh_da_nhan`, bàn trực xã nhận `support.status`; đề xuất của tỉnh là `DispatchPlan` ở `DE_XUAT` chỉ có đội của tỉnh; `chi_huy_tinh` duyệt qua điểm duyệt của F14 → sự vụ `ASSIGNED`, đề nghị `da_dieu_doi`, bản ghi điều động có `approver_id` — backend/tests/test_province_support.py — DoD: test_escalation_to_province_dispatch_through_same_gate đỏ
- [ ] T044 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử cảnh báo và thứ tự (đỏ): đề nghị chưa nhận quá 5 phút theo đồng hồ giả sinh `province.support_alert` đúng một lần; đề nghị cho P1 đứng trước đề nghị cho P2 gửi sớm hơn — backend/tests/test_province_support.py — DoD: test_unacked_alert_once_and_p1_first đỏ
- [ ] T045 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử trả lại (đỏ): `chi_huy_tinh` trả lại kèm lý do; bàn trực xã thấy "tỉnh trả lại" kèm lý do; sự vụ vẫn `ESCALATED`; lý do dưới 10 ký tự thì 422; `truc_tinh` trả lại thì 403 — backend/tests/test_province_support.py — DoD: test_return_keeps_escalated_commune_sees_reason đỏ
- [ ] T046 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử luật phạm vi điều động (đỏ): phương án dùng đội của tỉnh, `truc_tinh` hoặc `chi_huy` của xã duyệt thì bị chặn; `chi_huy_tinh` của tỉnh khác bị chặn; `chi_huy_tinh` đúng tỉnh được; đội của xã không có tiếp quản bị chặn; mức P1 không đổi — backend/tests/policy/test_dispatch_scope.py — DoD: test_only_province_commander_approves_province_team đỏ
- [ ] T047 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử xã rút lại (đỏ): đề nghị ở `cho` hoặc `tinh_da_nhan`, chỉ huy xã trả sự vụ về hàng chờ xã → đề nghị `xa_rut_lai`, phương án của tỉnh đang chờ bị hủy, duyệt phương án đó thì 409 — backend/tests/test_province_support.py — DoD: test_commune_withdraw_cancels_pending_province_plan đỏ
- [ ] T048 [P] [US3] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử đầu–cuối (đỏ): leo thang ở bàn trực xã, nhận và duyệt ở màn tỉnh, bàn trực xã hiện "tỉnh đã nhận" rồi "đã giao đội" — web/e2e/province.spec.ts — DoD: ca "support request round trip" đỏ

### Cài đặt

- [ ] T049 [US3] [GĐ2+] [Vai B] [~2h] Vòng đời `SupportRequest` theo data-model.md mục 5, một đề nghị mở mỗi sự vụ — backend/src/cuunan/province/support.py — DoD: chuyển sai trạng thái ném lỗi; T045 xanh phần trạng thái
- [ ] T050 [US3] [GĐ2+] [Vai B] [~1h] Móc vào điểm leo thang của F14 (tạo đề nghị cùng giao dịch) và lệnh trả về hàng chờ xã của F13 (đóng đề nghị, hủy phương án của tỉnh đang chờ) — backend/src/cuunan/service/center.py — DoD: T047 xanh; T043 chạy tới bước nhận
- [ ] T051 [US3] [GĐ2+] [Vai B] [~0.5h] Thêm `chi_huy_tinh` vào tập vai chỉ huy của I1 (`backend/src/cuunan/domain/state_machine.py:49`) và POL-004 (`pol_004_dispatch_approval.py:15`), sau khi chủ F01, F18 đồng ý (câu hỏi Q4) — backend/src/cuunan/domain/state_machine.py — DoD: Q4 đóng; `test_state_machine.py`, `tests/policy/test_pol_004_dispatch_approval.py` xanh
- [ ] T052 [US3] [GĐ2+] [Vai B] [~1.5h] Luật phạm vi điều động (số luật do chủ F18 cấp, F33 không tự đánh số) theo research.md R-08, gọi qua `self.policy.check` trước khi duyệt — backend/src/cuunan/policy/rules/pol_dispatch_scope.py — DoD: T046 xanh; `docs/POLICY.md` có dòng luật mới kèm "F33"
- [ ] T053 [US3] [GĐ2+] [Vai B] [~2.5h] Đề xuất của tỉnh: gọi hàm thuần của bộ giải F14 với sự vụ có đề nghị ở `tinh_da_nhan` và đội của tỉnh đang rảnh (cộng sự vụ và đội của xã bị tiếp quản), tạo `DispatchPlan` ở `DE_XUAT` qua đồ thị điều động — backend/src/cuunan/province/dispatch.py — DoD: T043 xanh
- [ ] T054 [US3] [GĐ2+] [Vai B] [~1h] Cảnh báo đề nghị chưa nhận, xếp hàng theo mức hiện tại rồi thời điểm gửi, phát `province.support` và `support.status` — backend/src/cuunan/province/support.py — DoD: T044 xanh
- [ ] T055 [US3] [GĐ2+] [Vai B] [~1.5h] Điểm `support-requests`, `:ack`, `:return`, `dispatch/propose` theo contracts/province-api.md — backend/src/cuunan/api/province.py — DoD: T045 xanh; phần máy chủ của T048 chạy
- [ ] T056 [US3] [GĐ2+] [Vai D] [~2.5h] Hàng đề nghị ở màn tỉnh: nút "Tỉnh đã nhận", "Trả lại" (ô lý do), "Đề xuất đội của tỉnh", mở duyệt phương án của F14; cảnh báo chưa nhận — web/src/components/province/support-queue.tsx — DoD: phần màn tỉnh của T048 chạy; nút duyệt chỉ hiện với `chi_huy_tinh`
- [ ] T057 [US3] [GĐ2+] [Vai D] [~1.5h] Trạng thái đề nghị hỗ trợ ở chi tiết sự vụ của bàn trực xã: "đang chờ tỉnh", "tỉnh đã nhận", "tỉnh trả lại" kèm lý do, "đã giao đội của tỉnh" (thay đổi của F12) — web/src/components/console/incident-detail.tsx — DoD: T048 xanh

---

## Phase 6: User Story 4 — Tiếp quản khi xã mất kết nối [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: theo dõi kết nối theo luật ba nhịp; tỉnh chỉ giao đội của xã sau tiếp quản có lý do; tiếp quản không tự kết thúc; xung đột cho người.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T058 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết bộ kiểm thử hợp đồng nhịp kết nối theo contracts/commune-link.md mục 3, tham số `commune_link_sim` (đỏ) — backend/tests/test_commune_link_contract.py — DoD: test_commune_link_contract, test_sim_link_no_network_and_labelled đỏ
- [ ] T059 [P] [US4] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử cổng tiếp quản (đỏ): xã mất kết nối, `truc_tinh` giao đội của xã thì 403 "cần chỉ huy tỉnh tiếp quản"; `chi_huy_tinh` tiếp quản kèm lý do; giao lại thì được; `PROVINCE:TAKEOVER_STARTED` và `PROVINCE:TAKEOVER_ENDED` có `approver_id` — backend/tests/test_province_takeover.py — DoD: test_takeover_gate_and_ledger đỏ
- [ ] T060 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử từ chối tiếp quản (đỏ): xã ở `ket_noi` hoặc `chap_chon` thì 409 "xã đang có kết nối"; nhịp lỡ 1, đúng 1 lặp mười lần không đưa xã sang `mat_ket_noi` — backend/tests/test_province_takeover.py — DoD: test_takeover_refused_unless_disconnected đỏ
- [ ] T061 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hai chỉ huy cùng bấm (đỏ): hai yêu cầu đồng thời, đúng một thành công, yêu cầu kia 409 kèm tên người đã tiếp quản — backend/tests/test_province_takeover.py — DoD: test_concurrent_takeover_one_wins đỏ
- [ ] T062 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử không tự kết thúc (đỏ): xã có kết nối lại, tiếp quản vẫn hiệu lực; chỉ huy xã bấm nhận lại quyền khi xã chưa có kết nối thì 409, khi có kết nối thì được; chỉ huy tỉnh trả quyền được; quá 15 phút sau khi có kết nối mà còn tiếp quản thì có `province.takeover_stale` — backend/tests/test_province_takeover.py — DoD: test_takeover_never_auto_ends đỏ
- [ ] T063 [P] [US4] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử thao tác trong tiếp quản (đỏ): `truc_tinh` duyệt, sửa mức, gọi lại; `chi_huy_tinh` duyệt điều đội của xã; hạ P1 theo luật của F13; mọi bản ghi có người tỉnh và `takeover_id`; sự vụ của xã khác vẫn bị chặn — backend/tests/test_province_takeover.py — DoD: test_takeover_allows_desk_actions_with_takeover_id đỏ
- [ ] T064 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử xung đột (đỏ): tỉnh giao đội X trong lúc tiếp quản, nút biên giả gửi lên lệnh giao cùng đội X trùng giờ; trường hợp vào hàng xung đột (bản giả của giao diện F34), cả hai lệnh giữ nguyên, không bên nào bị hủy tự động — backend/tests/test_province_takeover.py — DoD: test_takeover_assignment_conflict_goes_to_queue đỏ
- [ ] T065 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử bật nhịp thật (đỏ): `CUUNAN_COMMUNE_LINK=edge` mà chưa có báo cáo, có ca hỏng hoặc lệch mã commit thì máy chủ không khởi động nguồn `edge` và báo lý do — backend/tests/test_commune_link_toggle.py — DoD: test_edge_link_requires_passing_report đỏ
- [ ] T066 [P] [US4] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử đầu–cuối (đỏ): tắt nhịp của một xã qua điểm mô phỏng, màn tỉnh hiện "mất kết nối từ …", tiếp quản kèm lý do, bật lại nhịp, bàn trực xã hiện dải "Tỉnh đang tiếp quản từ …" và nút "Nhận lại quyền" — web/e2e/province.spec.ts — DoD: ca "takeover and hand back" đỏ

### Cài đặt

- [ ] T067 [US4] [GĐ2+] [Vai E] [~2h] Nguồn nhịp mô phỏng: phát nhịp theo `data/province_sim/link_scenario.json`, bật tắt từng xã, `source="sim"` — backend/src/cuunan/province/link_sim.py — DoD: T058 xanh với `commune_link_sim`
- [ ] T068 [US4] [GĐ2+] [Vai B] [~2.5h] `LinkTracker` theo contracts/commune-link.md mục 2: đồng hồ máy chủ, bỏ nhịp gửi lại và nhịp của xã lạ, cập nhật `CommuneLinkStatus`, phát `province.link` — backend/src/cuunan/province/link.py — DoD: T058 xanh; T060 xanh phần trạng thái kết nối
- [ ] T069 [US4] [GĐ2+] [Vai B] [~2.5h] Tiếp quản: bắt đầu bằng cập nhật có điều kiện (một tiếp quản hiệu lực mỗi xã), kết thúc theo vai và trạng thái kết nối, ghi nhật ký, phát `province.takeover`, đóng kết nối SSE bị ảnh hưởng — backend/src/cuunan/province/takeover.py — DoD: T059, T060, T061 xanh; T062 xanh trừ cảnh báo quá hạn
- [ ] T070 [US4] [GĐ2+] [Vai B] [~2h] Trong tiếp quản, coi `truc_tinh` như `truc_xa` và `chi_huy_tinh` như `chi_huy` cho riêng sự vụ và đội của xã đó; thêm `takeover_id` vào payload các bản ghi của F13, F14 — backend/src/cuunan/province/authz.py — DoD: T063 xanh
- [ ] T071 [US4] [GĐ2+] [Vai B] [~1.5h] Sự kiện giao đội do tỉnh tạo mang `takeover_id` và nguồn `tinh`; khi lệnh giao từ nút biên trùng đội và trùng giờ thì đưa vào hàng xung đột qua giao diện của F34 — backend/src/cuunan/province/conflicts.py — DoD: T064 xanh
- [ ] T072 [US4] [GĐ2+] [Vai B] [~1.5h] Điểm `:takeover`, `takeovers/{takeover_id}:end`, `sim/communes/{commune_code}:link` theo contracts/province-api.md — backend/src/cuunan/api/province.py — DoD: phần máy chủ của T066 chạy; điểm mô phỏng trả 409 khi nguồn là `edge`
- [ ] T073 [US4] [GĐ2+] [Vai B] [~1h] Chỉ nhận nguồn `edge` khi báo cáo bộ kiểm thử hợp đồng đạt mọi ca và trùng mã commit đang chạy, cùng cách bật kênh có điều kiện của F30 — backend/src/cuunan/province/link.py — DoD: T065 xanh
- [ ] T074 [US4] [GĐ2+] [Vai B] [~1h] Cảnh báo tiếp quản còn hiệu lực quá 15 phút sau khi xã có kết nối lại (`province.takeover_stale`) — backend/src/cuunan/province/takeover.py — DoD: T062 xanh
- [ ] T075 [US4] [GĐ2+] [Vai D] [~2h] Bảng xã ở màn tỉnh: trạng thái kết nối và nhịp cuối, nút "Tiếp quản" (ô lý do, chỉ `chi_huy_tinh`, chỉ khi mất kết nối), nút "Trả quyền", cảnh báo quá hạn — web/src/components/province/commune-panel.tsx — DoD: phần màn tỉnh của T066 chạy
- [ ] T076 [US4] [GĐ2+] [Vai D] [~1.5h] Dải "Tỉnh đang tiếp quản từ …" và nút "Nhận lại quyền" ở bàn trực xã (thay đổi của F12) — web/src/components/console/takeover-banner.tsx — DoD: T066 xanh; nút chỉ hiện với `chi_huy` của xã đó
- [ ] T077 [US4] [GĐ2+] [Vai E] [~2h] Chạy bộ kiểm thử hợp đồng với nhịp thật của nút biên trên môi trường thử, lưu báo cáo (chỉ khi F34 có nút biên) — infra/edge/README.md — DoD: báo cáo `infra/edge/commune-link-contract.json` kèm mã commit; ca chưa đạt ghi rõ, không sửa ca

---

## Phase 7: User Story 5 — Mô phỏng what-if trên bản sao trạng thái [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: ba loại câu hỏi chạy trên ảnh chụp, trả bảng so sánh, ghi "mô phỏng", không đổi gì thật.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T078 [P] [US5] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử cô lập (đỏ): với mỗi loại câu hỏi, so trước và sau mã băm trạng thái thật, độ dài nhật ký quyết định, số tin trong hộp thư đi, số phương án, số sự kiện sự vụ đã phát; mọi kết quả có `simulated=True` — backend/tests/test_province_whatif.py — DoD: test_whatif_changes_nothing_real đỏ
- [ ] T079 [P] [US5] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử chỉ số (đỏ): ảnh chụp dựng sẵn có đáp án tính tay cho "đội rút", "mực nước +0,5 m" (phép tính của F40 trên lưới nhỏ) và "đóng tuyến" (bộ định tuyến giả trả ma trận định sẵn); bảng trước và sau khớp đáp án — backend/tests/test_province_whatif.py — DoD: test_whatif_metrics_before_after đỏ
- [ ] T080 [P] [US5] [GĐ2+] [Vai C] [~1h] Viết kiểm thử đóng tuyến khi bộ định tuyến không chạy (đỏ): yêu cầu `dong_tuyen` trả 409 kèm lý do; `GET /api/province/overview` báo loại câu hỏi này đang tắt; không có kết quả ước đoán — backend/tests/test_province_whatif.py — DoD: test_closure_disabled_without_router đỏ
- [ ] T081 [P] [US5] [GĐ2+] [Vai C] [~1h] Viết kiểm thử không duyệt được và đã cũ (đỏ): gửi `run_id` tới điểm duyệt của F14 thì 404; `SimulatedPlan` không có `plan_id`; sau một thay đổi thật, `GET` trả `stale=True` kèm thời điểm chụp — backend/tests/test_province_whatif.py — DoD: test_simulated_plan_not_approvable_and_stale đỏ
- [ ] T082 [P] [US5] [GĐ2+] [Vai C] [~1h] Viết kiểm thử hạn và hủy (đỏ): bộ giải giả chạy lâu hơn hạn thì lần chạy `het_gio`, không có chỉ số dở; `DELETE` khi đang chạy thì `da_huy` — backend/tests/test_province_whatif.py — DoD: test_whatif_timeout_and_cancel đỏ
- [ ] T083 [P] [US5] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử đầu–cuối (đỏ): chạy "đội rút" từ màn tỉnh, bảng so sánh hiện nhãn "mô phỏng", không có nút duyệt; hàng sự vụ và phương án không đổi — web/e2e/province.spec.ts — DoD: ca "what-if is simulation only" đỏ

### Cài đặt

- [ ] T084 [US5] [GĐ2+] [Vai C] [~2h] Ảnh chụp: bản sao sâu sự vụ đang mở, đội, lớp đường bị cắt, lớp ngập; mã băm SHA-256 của dạng chuẩn hóa — backend/src/cuunan/province/whatif/snapshot.py — DoD: hai ảnh chụp của cùng trạng thái có cùng mã băm; đổi một sự vụ thì khác
- [ ] T085 [US5] [GĐ2+] [Vai C] [~2.5h] Ba bộ đổi đầu vào theo contracts/whatif.md mục 2: bỏ đội; vùng ngập ở mực nước mới bằng phép tính của F40 và đường bị cắt thêm; vùng đóng gửi bộ định tuyến của F23 — backend/src/cuunan/province/whatif/scenarios.py — DoD: T080 xanh
- [ ] T086 [US5] [GĐ2+] [Vai C] [~1.5h] Chỉ số theo contracts/whatif.md mục 3 cho phương án gốc và phương án mô phỏng — backend/src/cuunan/province/whatif/metrics.py — DoD: T079 xanh
- [ ] T087 [US5] [GĐ2+] [Vai B] [~2h] Chạy nền có hạn, hủy được, lưu `WhatIfRun` ở nhật ký chạy riêng, tính `stale`, phát `province.whatif` cho người chạy — backend/src/cuunan/province/whatif/runner.py — DoD: T078, T081, T082 xanh
- [ ] T088 [US5] [GĐ2+] [Vai B] [~1h] Điểm `POST`, `GET`, `DELETE /api/province/whatif` theo contracts/province-api.md — backend/src/cuunan/api/province.py — DoD: phần máy chủ của T083 chạy
- [ ] T089 [US5] [GĐ2+] [Vai D] [~3h] Bảng what-if: chọn loại, chọn đội, thanh mực nước, vẽ vùng đóng trên bản đồ, bảng so sánh trước và sau, nhãn "mô phỏng", dòng "đã cũ" kèm thời điểm chụp, loại câu hỏi bị tắt kèm lý do — web/src/components/province/whatif-panel.tsx — DoD: T083 xanh

---

## Phase 8: User Story 6 — Bàn giao ca soạn từ dữ liệu [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: bản bàn giao theo thứ tự cố định, số liệu khớp một thời điểm, xác nhận có mã băm.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T090 [P] [US6] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử soạn bàn giao (đỏ): trạng thái có đủ bảy loại việc; các mục đúng thứ tự `tiep_quan`, `de_nghi_chua_nhan`, `p1_qua_han`, `xa_qua_tai`, `xa_mat_ket_noi`, `xung_dot`, `nguon_luc`; mỗi con số khớp truy vấn cùng thời điểm; không có trường văn bản tự do — backend/tests/test_province_handover.py — DoD: test_handover_sections_ordered_and_match_queries đỏ
- [ ] T091 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử xác nhận nhận ca (đỏ): người nhận khác người soạn bấm xác nhận, `PROVINCE:SHIFT_HANDOVER` có người giao, người nhận, thời điểm, `content_hash`; người soạn tự xác nhận thì 409; chưa ai nhận sau 15 phút theo đồng hồ giả thì có `province.handover_reminder` — backend/tests/test_province_handover.py — DoD: test_handover_ack_logged_and_reminder đỏ

### Cài đặt

- [ ] T092 [US6] [GĐ2+] [Vai B] [~2h] Soạn bản bàn giao trong một giao dịch chỉ đọc theo research.md R-13, tính `content_hash` — backend/src/cuunan/province/handover.py — DoD: T090 xanh
- [ ] T093 [US6] [GĐ2+] [Vai B] [~1h] Điểm `handovers`, `:ack` và nhắc chưa nhận theo contracts/province-api.md — backend/src/cuunan/api/province.py — DoD: T091 xanh
- [ ] T094 [US6] [GĐ2+] [Vai D] [~2h] Trang bàn giao ca: nút "Soạn bàn giao", bảy mục theo thứ tự, nút "Đã nhận ca" — web/src/components/province/handover-view.tsx — DoD: hiện đủ bảy mục theo thứ tự trên dữ liệu mô phỏng; chuỗi giao diện tiếng Việt có dấu

---

## Phase 9: User Story 7 — Bản tổng quan quốc gia không có dữ liệu cá nhân [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: bản tổng quan cấu trúc cố định, chỉ số đếm, qua duyệt của chỉ huy tỉnh và luật xuất trước khi rời tỉnh.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T095 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử trường cấm (đỏ): tệp JSON và CSV đã xuất không có khóa nào trong `data/reference/national_forbidden_fields.txt`; bản dựng từ dữ liệu mô phỏng có `simulated=True` — backend/tests/test_province_national.py — DoD: test_export_has_no_forbidden_fields đỏ
- [ ] T096 [P] [US7] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử luật xuất tổng quan (đỏ): tên xã bị chèn dáng số điện thoại, thư điện tử, mã phiếu hay cặp tọa độ thì luật chặn kèm tên trường và nhật ký ghi kết quả của luật; `truc_tinh` duyệt xuất thì bị chặn — backend/tests/policy/test_national_export.py — DoD: test_value_scan_blocks_with_field_name đỏ
- [ ] T097 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử trường lạ (đỏ): dữ liệu nguồn có thêm trường `ghi_chu` và trường mới không có trong mô hình; bản tổng quan không có hai trường đó; không có mã sự vụ, mã phiếu, tọa độ hay văn bản tự do — backend/tests/test_province_national.py — DoD: test_unknown_source_field_never_exported đỏ

### Cài đặt

- [ ] T098 [US7] [GĐ2+] [Vai B] [~2h] Dựng `NationalOverview` chỉ từ số đếm theo xã và tỉnh (mô hình danh sách cho phép) — backend/src/cuunan/province/national.py — DoD: T097 xanh
- [ ] T099 [US7] [GĐ2+] [Vai B] [~1.5h] Luật xuất tổng quan (số luật do chủ F18 cấp, F33 không tự đánh số): danh sách trường cấm và quét giá trị bằng bộ nhận dạng dữ liệu cá nhân của `backend/src/cuunan/nlp/` — backend/src/cuunan/policy/rules/pol_national_export.py — DoD: T096 xanh; `docs/POLICY.md` có dòng luật mới kèm "F33"
- [ ] T100 [US7] [GĐ2+] [Vai B] [~1.5h] Điểm `national-overview`, `:export`, `GET /api/national/overviews/{overview_id}`: xuất JSON và CSV, ghi `PROVINCE:NATIONAL_EXPORTED`, chỉ bản đã xuất tải được — backend/src/cuunan/api/province.py — DoD: T095 xanh; T016 xanh phần tải bản tổng quan
- [ ] T101 [US7] [GĐ2+] [Vai D] [~2h] Màn tổng quan quốc gia: bản xem trước, nút "Duyệt xuất" chỉ cho `chi_huy_tinh`, lý do bị chặn kèm tên trường, nhãn "mô phỏng" — web/src/components/province/national-view.tsx — DoD: lần bị chặn hiện tên trường; chuỗi giao diện tiếng Việt có dấu

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T102 [GĐ2+] [Vai B] [~2h] Mười một bảng Postgres, cột `admin_unit.province_code` và chính sách hàng theo data-model.md mục 4 và contracts/tenancy-scope.md mục 6 — infra/db/schema.sql — DoD: `backend/tests/test_schema_sql.py` xanh
- [ ] T103 [P] [GĐ2+] [Vai B] [~2h] Kiểm thử chính sách hàng trên Postgres (đánh dấu `postgres`): truy vấn viết tay không điều kiện vẫn chỉ trả dòng trong phạm vi đặt cho giao dịch; vai hệ thống thấy hết — backend/tests/test_province_rls.py — DoD: test_rls_hides_out_of_scope_rows xanh trên Postgres của `infra/docker-compose.yml`
- [ ] T104 [GĐ2+] [Vai B] [~0.5h] Thêm mười loại bản ghi của data-model.md mục 7 vào bảng loại bản ghi của tài liệu tổng thể — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ mười loại kèm "F33"
- [ ] T105 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F33 và phụ thuộc `h3` (Apache-2.0, lý do) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F33 và dòng phụ thuộc
- [ ] T106 [P] [GĐ2+] [Vai E] [~2.5h] Kiểm tải trên máy dev với bản mô phỏng phóng to (100 xã, 5.000 sự vụ mở): thời gian trả `overview` và `heatmap`, thời gian vẽ xong màn tỉnh (SC-006), phân vị 95 thời gian đánh dấu quá tải (SC-001) — backend/tests/test_province_load.py — DoD: test_province_overview_100_communes_5000_incidents xanh; số đo ghi vào quickstart.md mục 8 kèm cấu hình máy
- [ ] T107 [GĐ2+] [Vai E] [~3h] Diễn tập thí điểm với ban chỉ huy tỉnh: đo các khoảng thời gian của SC-007, đo lại SC-006 trên máy của trung tâm tỉnh — specs/033-province-command/quickstart.md — DoD: bảng mục 8 có số kèm mã commit và ngày diễn tập
- [ ] T108 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE với bản mô phỏng, sửa lệnh sai — specs/033-province-command/quickstart.md — DoD: mọi lệnh chạy được, kết quả ghi kèm mã commit

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F33 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết không có màn tỉnh; bàn trực Chung kết chỉ có lọc nhiều xã (F12).

### GĐ2+ (sau Chung kết)

Đợt 1 (làm và kiểm trên bản mô phỏng ba xã, hai tỉnh, trước khi có tỉnh thật và nút biên): nền tảng, phạm vi, bức tranh
chung, đề nghị hỗ trợ, tiếp quản trên nhịp mô phỏng, what-if, bàn giao ca, bản tổng quan quốc gia, bảng Postgres, kiểm tải.

- T003 · Vai E · ~2.5h · cây đơn vị hành chính
- T004 · Vai E · ~3h · bản mô phỏng ba xã, hai tỉnh
- T005 · Vai A · ~1h · danh sách trường cấm
- T006 · Vai B · ~1.5h · kiểm thử hợp đồng (đỏ)
- T007 · Vai B · ~1h · kiểm thử cây đơn vị (đỏ)
- T008 · Vai B · ~2.5h · hợp đồng
- T009 · Vai B · ~2h · nạp cây đơn vị
- T010 · Vai B · ~1h · cấu hình
- T011 · Vai E · ~2h · nạp bản mô phỏng
- T012 · Vai E · ~3h · kiểm thử ma trận phạm vi (đỏ)
- T013 · Vai E · ~1h · kiểm thử từ chối đồng nhất (đỏ)
- T014 · Vai E · ~1h · kiểm thử thao tác ghi của xã (đỏ)
- T015 · Vai E · ~1h · kiểm thử tự khai phạm vi (đỏ)
- T016 · Vai E · ~1h · kiểm thử tài khoản quốc gia (đỏ)
- T017 · Vai E · ~1h · kiểm thử sự kiện trực tiếp (đỏ)
- T018 · Vai E · ~1h · kiểm thử đổi đơn vị hiệu lực (đỏ)
- T019 · Vai B · ~1.5h · vai tỉnh và quốc gia trong bảng quyền
- T020 · Vai B · ~3h · ScopeResolver
- T021 · Vai B · ~1h · bản ghi từ chối đọc
- T022 · Vai B · ~3h · lọc phạm vi các điểm đọc
- T023 · Vai B · ~2h · kiểm quyền ghi
- T024 · Vai B · ~1.5h · lọc sự kiện SSE
- T025 · Vai B · ~1h · đổi đơn vị hiệu lực
- T026 · Vai C · ~1.5h · kiểm thử quy tắc quá tải (đỏ)
- T027 · Vai C · ~1h · kiểm thử ngưỡng thả (đỏ)
- T028 · Vai D · ~1h · kiểm thử bản đồ nhiệt (đỏ)
- T029 · Vai B · ~1h · kiểm thử liên xã (đỏ)
- T030 · Vai B · ~1h · kiểm thử gán xã sở hữu (đỏ)
- T031 · Vai B · ~1h · kiểm thử bảng nguồn lực (đỏ)
- T032 · Vai D · ~2h · kiểm thử đầu–cuối màn tỉnh (đỏ)
- T033 · Vai C · ~2.5h · theo dõi quá tải
- T034 · Vai D · ~0.5h · thêm gói h3
- T035 · Vai D · ~2h · gom ô bản đồ nhiệt
- T036 · Vai B · ~1.5h · mã tỉnh, xã ứng viên (F08)
- T037 · Vai B · ~2h · liên xã, chưa rõ xã
- T038 · Vai B · ~1.5h · bảng nguồn lực
- T039 · Vai B · ~2h · API bức tranh chung
- T040 · Vai B · ~1h · gộp sự kiện màn tỉnh
- T041 · Vai D · ~3h · trang /tinh và bản đồ
- T042 · Vai D · ~2.5h · bảng bên
- T043 · Vai B · ~1.5h · kiểm thử luồng đề nghị hỗ trợ (đỏ)
- T044 · Vai B · ~1h · kiểm thử cảnh báo, thứ tự (đỏ)
- T045 · Vai B · ~1h · kiểm thử trả lại (đỏ)
- T046 · Vai B · ~1h · kiểm thử luật phạm vi điều động (đỏ)
- T047 · Vai B · ~1h · kiểm thử xã rút lại (đỏ)
- T048 · Vai D · ~1.5h · kiểm thử đầu–cuối đề nghị hỗ trợ (đỏ)
- T049 · Vai B · ~2h · vòng đời đề nghị hỗ trợ
- T050 · Vai B · ~1h · móc leo thang, trả về hàng chờ
- T051 · Vai B · ~0.5h · chỉ huy tỉnh trong I1, POL-004
- T052 · Vai B · ~1.5h · luật phạm vi điều động
- T053 · Vai B · ~2.5h · đề xuất của tỉnh
- T054 · Vai B · ~1h · cảnh báo, sự kiện đề nghị
- T055 · Vai B · ~1.5h · API đề nghị hỗ trợ
- T056 · Vai D · ~2.5h · hàng đề nghị ở màn tỉnh
- T057 · Vai D · ~1.5h · trạng thái đề nghị ở bàn trực xã
- T058 · Vai E · ~2h · bộ kiểm thử hợp đồng nhịp (đỏ)
- T059 · Vai B · ~1.5h · kiểm thử cổng tiếp quản (đỏ)
- T060 · Vai B · ~1h · kiểm thử từ chối tiếp quản (đỏ)
- T061 · Vai B · ~1h · kiểm thử hai chỉ huy cùng bấm (đỏ)
- T062 · Vai B · ~1h · kiểm thử không tự kết thúc (đỏ)
- T063 · Vai B · ~1.5h · kiểm thử thao tác trong tiếp quản (đỏ)
- T064 · Vai B · ~1h · kiểm thử xung đột (đỏ)
- T065 · Vai B · ~1h · kiểm thử bật nhịp thật (đỏ)
- T066 · Vai D · ~1.5h · kiểm thử đầu–cuối tiếp quản (đỏ)
- T067 · Vai E · ~2h · nguồn nhịp mô phỏng
- T068 · Vai B · ~2.5h · theo dõi kết nối
- T069 · Vai B · ~2.5h · tiếp quản
- T070 · Vai B · ~2h · quyền trong tiếp quản
- T071 · Vai B · ~1.5h · sự kiện giao đội, hàng xung đột
- T072 · Vai B · ~1.5h · API tiếp quản
- T073 · Vai B · ~1h · bật nhịp thật có điều kiện
- T074 · Vai B · ~1h · cảnh báo tiếp quản quá hạn
- T075 · Vai D · ~2h · bảng xã ở màn tỉnh
- T076 · Vai D · ~1.5h · dải tiếp quản ở bàn trực xã
- T078 · Vai C · ~1.5h · kiểm thử cô lập what-if (đỏ)
- T079 · Vai C · ~1.5h · kiểm thử chỉ số what-if (đỏ)
- T080 · Vai C · ~1h · kiểm thử đóng tuyến bị tắt (đỏ)
- T081 · Vai C · ~1h · kiểm thử không duyệt được, đã cũ (đỏ)
- T082 · Vai C · ~1h · kiểm thử hạn và hủy (đỏ)
- T083 · Vai D · ~1.5h · kiểm thử đầu–cuối what-if (đỏ)
- T084 · Vai C · ~2h · ảnh chụp trạng thái
- T085 · Vai C · ~2.5h · ba bộ đổi đầu vào
- T086 · Vai C · ~1.5h · chỉ số what-if
- T087 · Vai B · ~2h · chạy nền what-if
- T088 · Vai B · ~1h · API what-if
- T089 · Vai D · ~3h · bảng what-if
- T090 · Vai B · ~1.5h · kiểm thử soạn bàn giao (đỏ)
- T091 · Vai B · ~1h · kiểm thử xác nhận nhận ca (đỏ)
- T092 · Vai B · ~2h · soạn bàn giao
- T093 · Vai B · ~1h · API bàn giao
- T094 · Vai D · ~2h · trang bàn giao ca
- T095 · Vai B · ~1h · kiểm thử trường cấm (đỏ)
- T096 · Vai B · ~1.5h · kiểm thử luật xuất tổng quan (đỏ)
- T097 · Vai B · ~1h · kiểm thử trường lạ (đỏ)
- T098 · Vai B · ~2h · dựng bản tổng quan
- T099 · Vai B · ~1.5h · luật xuất tổng quan
- T100 · Vai B · ~1.5h · API xuất tổng quan
- T101 · Vai D · ~2h · màn tổng quan quốc gia
- T102 · Vai B · ~2h · bảng Postgres, chính sách hàng
- T103 · Vai B · ~2h · kiểm thử chính sách hàng
- T104 · Vai B · ~0.5h · loại bản ghi nhật ký
- T105 · Vai A · ~0.5h · khai báo AI
- T106 · Vai E · ~2.5h · kiểm tải
- T108 · Vai E · ~1h · quickstart

Đợt 2 (khi có tỉnh thí điểm, quy chế tiếp quản đã ký và nút biên F34; mùa mưa lũ 2027, GĐ3): đội thật của tỉnh, quy chế,
nhịp thật, diễn tập.

- T001 · Vai A · ~2h · danh sách đội của tỉnh, ngưỡng quá tải
- T002 · Vai A · ~2h · quy chế tiếp quản, trường bản tổng quan
- T077 · Vai E · ~2h · bộ kiểm thử với nhịp thật
- T107 · Vai E · ~3h · diễn tập thí điểm

Tổng: 108 việc, ~170.5 giờ. Đợt 1: 104 việc, ~161.5 giờ. Đợt 2: 4 việc, ~9 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F33-01 | `backend/tests/test_province_scope_matrix.py::test_scope_matrix_read`, `backend/tests/test_province_scope.py::test_sse_events_filtered_by_scope`; đã có: `backend/tests/test_province_overview.py::test_a_two_commune_account_sees_only_its_two` | T012, T017, T020, T022, T024 |
| AC-F33-02 | `backend/tests/test_province_overload.py::test_overload_rule_and_latency`, `web/e2e/province.spec.ts` (ca "province picture"), `backend/tests/test_province_load.py::test_province_overview_100_communes_5000_incidents` | T026, T032, T033, T040, T041, T106 |
| AC-F33-03 | `backend/tests/test_province_takeover.py::test_takeover_gate_and_ledger`, `backend/tests/test_province_takeover.py::test_concurrent_takeover_one_wins` | T059, T061, T069, T072 |
| AC-F33-04 | `backend/tests/test_province_support.py::test_escalation_to_province_dispatch_through_same_gate`, `web/e2e/province.spec.ts` (ca "support request round trip") | T043, T048, T049, T050, T051, T053, T055, T056, T057 |
| AC-F33-05 | `backend/tests/test_province_whatif.py::test_whatif_changes_nothing_real`, `web/e2e/province.spec.ts` (ca "what-if is simulation only") | T078, T083, T084, T087, T089 |
| AC-F33-06 | `backend/tests/test_province_national.py::test_export_has_no_forbidden_fields` | T005, T095, T100 |
| AC-F33-07 | `backend/tests/test_province_scope.py::test_denial_identical_and_logged_without_incident_data` | T013, T020, T021 |
| AC-F33-08 | `backend/tests/test_province_scope.py::test_province_cannot_write_commune_desk` | T014, T023 |
| AC-F33-09 | `backend/tests/test_province_scope.py::test_scope_from_account_only`, `backend/tests/test_province_scope.py::test_session_unit_switch_logged` | T015, T018, T019, T020, T025 |
| AC-F33-10 | `backend/tests/test_province_scope.py::test_national_account_only_downloads_exports` | T016, T023, T100 |
| AC-F33-11 | `backend/tests/test_province_heatmap.py::test_heatmap_counts_sum_and_unlocated`, `web/e2e/province.spec.ts` (ca "province picture") | T028, T032, T034, T035, T041 |
| AC-F33-12 | `backend/tests/test_province_overload.py::test_overload_release_hysteresis_logged` | T027, T033 |
| AC-F33-13 | `backend/tests/test_province_picture.py::test_cross_commune_listed_owner_by_location` | T029, T037, T042 |
| AC-F33-14 | `backend/tests/test_province_picture.py::test_set_owner_from_candidates_only`; đã có: `backend/tests/test_province_overview.py::test_every_commune_has_a_row_and_the_unknown_ones_have_their_own` | T030, T036, T037, T039 |
| AC-F33-15 | `backend/tests/test_province_picture.py::test_resources_province_detail_commune_aggregate` | T031, T038, T042 |
| AC-F33-16 | `backend/tests/test_province_support.py::test_unacked_alert_once_and_p1_first` | T044, T054 |
| AC-F33-17 | `backend/tests/test_province_support.py::test_return_keeps_escalated_commune_sees_reason` | T045, T049, T055, T057 |
| AC-F33-18 | `backend/tests/policy/test_dispatch_scope.py::test_only_province_commander_approves_province_team` | T046, T051, T052 |
| AC-F33-19 | `backend/tests/test_province_support.py::test_commune_withdraw_cancels_pending_province_plan` | T047, T050 |
| AC-F33-20 | `backend/tests/test_province_takeover.py::test_takeover_refused_unless_disconnected` | T060, T068, T069 |
| AC-F33-21 | `backend/tests/test_province_takeover.py::test_takeover_never_auto_ends`, `web/e2e/province.spec.ts` (ca "takeover and hand back") | T062, T066, T069, T074, T075, T076 |
| AC-F33-22 | `backend/tests/test_province_takeover.py::test_takeover_allows_desk_actions_with_takeover_id` | T063, T070 |
| AC-F33-23 | `backend/tests/test_province_takeover.py::test_takeover_assignment_conflict_goes_to_queue` | T064, T071 |
| AC-F33-24 | `backend/tests/test_commune_link_contract.py::test_commune_link_contract`, `backend/tests/test_commune_link_contract.py::test_sim_link_no_network_and_labelled`, `backend/tests/test_commune_link_toggle.py::test_edge_link_requires_passing_report`, `web/e2e/province.spec.ts` (ca "takeover and hand back") | T058, T065, T066, T067, T068, T073, T077 |
| AC-F33-25 | `backend/tests/test_province_whatif.py::test_whatif_metrics_before_after`, `backend/tests/test_province_whatif.py::test_whatif_timeout_and_cancel` | T079, T082, T085, T086, T087, T088 |
| AC-F33-26 | `backend/tests/test_province_whatif.py::test_closure_disabled_without_router` | T080, T085 |
| AC-F33-27 | `backend/tests/test_province_whatif.py::test_simulated_plan_not_approvable_and_stale`, `web/e2e/province.spec.ts` (ca "what-if is simulation only") | T081, T083, T087, T089 |
| AC-F33-28 | `backend/tests/test_province_handover.py::test_handover_sections_ordered_and_match_queries` | T090, T092, T094 |
| AC-F33-29 | `backend/tests/test_province_handover.py::test_handover_ack_logged_and_reminder` | T091, T093 |
| AC-F33-30 | `backend/tests/policy/test_national_export.py::test_value_scan_blocks_with_field_name` | T096, T099, T101 |
| AC-F33-31 | `backend/tests/test_province_national.py::test_unknown_source_field_never_exported` | T097, T098 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F33**: tài khoản, phiên và bảng quyền của F26 trước T019, T020; bộ giải dạng hàm thuần, điểm leo thang và điểm duyệt của
  F14 trước T050, T053, T085; lệnh trả về hàng chờ xã của F13 trước T050; danh mục địa danh của F08 trước T036; danh mục luật của F18
  trước T052, T099; đồng ý của chủ F01, F18 trước T051; bộ định tuyến tránh vùng của F23 trước phần `dong_tuyen` của T085; phép tính mực
  nước của F40 trước phần `muc_nuoc` của T085; cơ chế bật kênh có điều kiện của F30 trước T073; giao diện hàng xung đột của F34 trước
  T071 (bản giả trong kiểm thử tới khi F34 có); thành phần bản đồ và màu mức của F41 trước T041.
- **Phase 1–2**: T003 trước T009; T004 trước T011, T012, T067; T005 trước T095; T006 trước T008; T007 trước T009; T008, T009, T010,
  T011 trước mọi việc cài đặt; T001, T002 trước khi bật màn tỉnh trên tỉnh thật.
- **User Story 1**: T019 trước T020; T020 trước T021, T022, T023, T024, T025.
- **User Story 2**: T034 trước T035; T036 trước T037; T037, T038 trước T039; T039, T040 trước T041, T042.
- **User Story 3**: T049 trước T050, T054; T051, T052 trước T053; T053, T054 trước T055; T055 trước T056, T057.
- **User Story 4**: T067 trước T068; T068 trước T069, T073; T069 trước T070, T071, T072, T074; T072 trước T075, T076; T073 trước T077.
- **User Story 5**: T084 trước T085, T086; T085, T086 trước T087; T087 trước T088; T088 trước T089.
- **User Story 6**: T092 trước T093; T093 trước T094.
- **User Story 7**: T098, T099 trước T100; T100 trước T101.
- **Phase 10**: T102 trước T103; mọi story trước T106, T108; T106 trước T107.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T006–T010, T019–T025, T029–T031, T036–T040, T043–T047, T049–T055, T059–T065, T068–T074, T087, T088, T090–T093,
       T095–T100, T102–T104; Vai C làm T026, T027, T033, T078–T082, T084–T086; Vai D làm T028, T032, T034, T035, T041, T042,
       T048, T056, T057, T066, T075, T076, T083, T089, T094, T101; Vai E làm T003, T004, T011–T018, T058, T067, T106, T108;
       Vai A làm T005, T105.
Đợt 2: Vai E làm T077, T107; Vai A làm T001, T002.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 1 trước: không bật màn tỉnh, kể cả trên bản mô phỏng có tài khoản demo, khi T012, T013, T014 chưa xanh.
2. User Story 2 và 4 cùng lúc: bức tranh chung và trạng thái kết nối là hai thứ màn tỉnh cần ngay khi mở.
3. User Story 3 sau khi T051 có đồng ý của chủ F01, F18: chưa có thì màn tỉnh chỉ xem, không duyệt.
4. User Story 5, 6, 7 sau: what-if, bàn giao ca, bản tổng quan quốc gia.
5. Nhịp thật của nút biên chỉ bật khi T077 có báo cáo đạt; trước đó mọi kiểm thử và diễn tập chạy trên bản mô phỏng.
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/033-province-command` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).

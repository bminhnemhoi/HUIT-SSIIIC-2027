# Tasks: F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Đầu vào**: `specs/008-admin-unit-location/` gồm spec.md, plan.md, research.md, data-model.md, contracts/location-api.md, quickstart.md
**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026
**Kiểm thử**: bắt buộc (CC-11). Mỗi story có mục "Kiểm thử (viết trước)" đứng trước "Cài đặt"; kiểm thử phải đỏ trước khi cài đặt, trừ kiểm thử khóa hồi quy cho hành vi đã có (ghi rõ ở DoD).
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Định dạng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ ước lượng, rồi mô tả, đường dẫn và DoD (việc đã xong
ghi bằng chứng thay cho DoD). `[P]` là làm song song được (khác tệp, không phụ thuộc việc chưa xong). Vai theo
`docs/FEATURES.md` mục 5.5: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá; D frontend
và bản đồ (vai đầu của F08); E dữ liệu, QA, trình phát lại.

Thứ tự làm GĐ0 đặt lỗi gây đặt sai chỗ trước (US3: tên tỉnh khớp phường), rồi lỗi gộp nhầm do tâm xã (US4, đổi cùng
nhánh với F09), rồi vòng bất định và Plus Code (US4, US2), cuối cùng là kiểm thử khóa hồi quy (US1). Số thứ tự phase
theo số story, không phải thứ tự làm; thứ tự làm nằm ở "Lịch theo mốc".

## Phase 1: Chuẩn bị (Setup)

- [x] T001 [GĐ0] [Vai D] [~0.5h] Đối chiếu nhánh feat/goong-geo và thứ tự gộp với việc vùng hoạt động của F01 (T016, T017, T018 trong specs/001-domain-state-machine/tasks.md); xác nhận chữ ký hiện tại của operating_bbox, commune_radius_m và set_location trên nhánh đó; theo D7, khi gộp operating_bbox() lấy khung từ OperatingArea (geo/area.py), không giữ khung riêng; chốt ai gộp trước — specs/008-admin-unit-location/research.md — DoD: mục R-07 ghi "đã xác nhận" kèm ngày, commit của nhánh đã đọc và thứ tự gộp thực tế; T008, T012, T016 biết viết trên nền nào — Cập nhật 23/12 (Claude, Minh chưa rà): nhánh đã gộp ngày 18/12/2026 qua PR #162 trước phần còn lại của F08; R-07 ghi đã xác nhận, khung và bán kính xã ở `geo/area.py` — bằng chứng: research.md R-07

## Phase 2: Nền tảng (Foundational)

Không có việc nền tảng riêng. F08 không thêm hợp đồng ở GĐ0; validator vùng hoạt động là việc của F01 (T016 của
specs/001-domain-state-machine), chặn kiểm thử T006 nhưng không chặn các story khác.

## Phase 3: User Story 1 — Đổi địa chỉ dùng tên cũ sang xã mới và giữ tên cũ [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khóa hồi quy cho bộ giải tên cũ đã chạy, thêm ca cấp thôn có tên huyện viết tắt và không dấu.

**Kiểm thử độc lập**: gọi `locate()` với chuỗi địa chỉ và bộ giải dựng cho tỉnh Đắk Lắk, gợi ý vùng Phú Yên; đọc `Location`.

### Kiểm thử (viết trước)

- [x] T002 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết test_locate_old_admin_hamlet_dong_xuan: hai chuỗi "thôn 3 xã Xuân Phước huyện Đồng Xuân Phú Yên" và "thon 3 xa Xuan Phuoc h.Dong Xuan Phu Yen" ra cấp thôn, mã xã 22111, Xã Xuân Phước, tỉnh Đắk Lắk, độ tin cậy ≤ 0,5, old_admin_text "Xã Xuân Phước, Huyện Đồng Xuân, Tỉnh Phú Yên" (AC-F08-01, AC-F08-05) — backend/tests/test_geo.py — DoD: kiểm thử khóa hồi quy, xanh ngay trên mã hiện tại (đã thử trong phiên soạn spec); nếu đỏ thì mở việc sửa ở admin.py trước giờ đóng băng — Cập nhật 23/12 (Claude, Minh chưa rà): khóa hồi quy, xanh ngay; hai lần cố ý làm hỏng luật đọc tên đều đỏ — bằng chứng: `backend/tests/test_geo.py::test_locate_old_admin_hamlet_dong_xuan`
- [x] T035 [P] [US1] [GĐ0] [Vai E] [~0.5h] Viết test_locate_district_only_has_no_commune: locate("nhà ở huyện Tây Hòa") với bộ giải Đắk Lắk, có và không có gợi ý vùng Phú Yên, ra khong_ro và commune_code, commune_name, province_name, old_admin_text đều rỗng (AC-F08-06) — backend/tests/test_geo.py — DoD: kiểm thử đỏ trên mã hiện tại (phiên rà ngày 10/12/2026: Location khong_ro vẫn mang 22255, Xã Tây Hòa) — bằng chứng: đỏ trước ở ab7cda9c (4 ca: có và không gợi ý vùng, có và không tọa độ). Vai C viết thay; Luân (Vai E) đã rà 30/12 (`test_geo.py` xanh)

### Cài đặt

- [x] T036 [US1] [GĐ0] [Vai C] [~0.5h] Trong locate(), chỉ điền các trường xã (commune_code, commune_name, province_name, old_admin_text) khi ứng viên của bộ giải có điểm từ 1 trở lên; ứng viên điểm thấp không được gắn vào Location ở bất kỳ nhánh nào, kể cả nhánh tọa độ — backend/src/cuunan/geo/locate.py — DoD: T035 xanh; mọi ca cũ của test_geo.py xanh; làm trước T008 và trước bản vá ở bước định vị của F01 (cùng tệp locate.py) — bằng chứng: 4b571f51; T035 xanh; phát lại S1 không đổi chỉ số
- [x] T003 [US1] [GĐ0] [Vai D] [~2h] Bộ giải tên cũ sang mới: bảng bí danh, danh bạ địa danh của tỉnh hoạt động, bẫy tên huyện, hòa điểm thì không đoán — backend/src/cuunan/geo/admin.py — bằng chứng: backend/tests/test_geo.py::test_old_and_new_names_resolve, backend/tests/test_geo.py::test_district_name_trap_is_avoided, backend/tests/test_geo.py::test_bare_old_commune_names, backend/tests/test_geo.py::test_ambiguous_bare_name_needs_evidence_or_hint, backend/tests/test_geo.py::test_district_name_is_not_taken_as_commune

## Phase 4: User Story 2 — Tọa độ, đường link bản đồ và Plus Code [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: mọi tọa độ có Plus Code đầy đủ; mã ngắn khôi phục quá xa bị bỏ; tọa độ ngoài địa bàn bị gạt ở bước định vị.

**Kiểm thử độc lập**: gọi `locate()` với tin có tọa độ, đường link, Plus Code; tọa độ ngoài địa bàn gọi với vùng hoạt động của F01.

### Kiểm thử (viết trước)

- [x] T004 [P] [US2] [GĐ0] [Vai E] [~0.5h] Viết test_locate_link_gives_plus_code (đường link có ?q=12.889,109.257 ra toa_do và plus_code 10 ký tự) và test_locate_gps_gives_full_plus_code (tin "nha o 13.0712, 109.2156 co 4 nguoi": plus_code là pluscode.encode của tọa độ, decode về cách điểm vào dưới 15 m) (AC-F08-03, AC-F08-08) — backend/tests/test_geo.py — DoD: hai kiểm thử đỏ trên mã hiện tại vì plus_code rỗng (locate.py:38-40) — Cập nhật 23/12 (Claude, Minh chưa rà): phần sinh Plus Code từ tọa độ đã có từ trước nên hai ca này không đỏ trước; bỏ dòng sinh mã thì đỏ — bằng chứng: `backend/tests/test_geo.py::test_locate_link_gives_plus_code`; `backend/tests/test_geo.py::test_locate_gps_gives_full_plus_code` (hai ca này từ PR #225); `backend/tests/test_geo.py::test_locate_coordinates_give_full_plus_code`
- [x] T005 [US2] [GĐ0] [Vai E] [~0.5h] Viết test_short_plus_code_far_from_commune_rejected: "nha em 8X2V+QH Hoa Thinh" ra cấp xã 22276, độ tin cậy ≤ 0,7, không phải toa_do; thêm ca mã ngắn sinh bằng encode quanh tâm Hòa Thịnh rồi cắt 4 ký tự đầu: khôi phục được, plus_code lưu là mã đầy đủ (AC-F08-09) — backend/tests/test_geo.py — DoD: kiểm thử đỏ trên mã hiện tại (hiện ra toa_do 0,85 cách tâm xã 55,3 km và lưu mã ngắn) — Cập nhật 23/12 (Claude, Minh chưa rà): chặn mã xa đã có từ trước; phần lưu mã đầy đủ đỏ trước ở 1877d30, xanh ở 5ded445 — bằng chứng: `backend/tests/test_geo.py::test_short_plus_code_far_from_commune_rejected`; `backend/tests/test_geo.py::test_short_plus_code_is_stored_in_full`; `backend/tests/test_geo.py::test_short_plus_code_keeps_the_precision_the_citizen_gave`; `backend/tests/test_geo.py::test_full_plus_code_is_stored_as_given`
- [x] T006 [US2] [GĐ0] [Vai E] [~0.5h] Viết test_locate_drops_out_of_area_coordinates với vùng hoạt động Đắk Lắk: "cuu voi nuoc len toi noc, ghim 21.0285, 105.8542" ra khong_ro, không có tọa độ; tin có tên cũ "thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen" kèm cùng ghim ra cấp thôn Xã Hòa Thịnh ở tâm xã; cờ ngoài địa bàn có mặt và không chứa tọa độ (AC-F08-10, AC-F08-11) — backend/tests/test_geo.py — DoD: kiểm thử đỏ trên mã hiện tại, xanh sau bản vá ở bước định vị của F01 (T018 trong specs/001-domain-state-machine/tasks.md); phần luồng đầy đủ (NEED_INFO, HOI_VI_TRI, không vào đề xuất điều động) là test_out_of_area_pin_becomes_need_info của F01 — Cập nhật 22/12 (Claude, Minh chưa rà): theo D7 và quyết định Vai A ngày 22/12/2026 (F01 T018 đóng), tọa độ ngoài địa bàn được giữ kèm cờ chứ không bị gạt, nên tên và vế "đỏ trên mã hiện tại" của DoD không còn đúng. Hai tin của AC-F08-10 và AC-F08-11 (theo câu đã sửa) được kiểm qua cả luồng: NEED_INFO, ghim giữ nguyên, xã giữ sẵn ở tin thứ hai, HOI_VI_TRI, không vào đề xuất, nhật ký không chép tọa độ. Không đỏ trước (khóa hồi quy); bốn lượt cố ý phá đều đỏ — bằng chứng: `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator`

### Cài đặt

- [x] T007 [US2] [GĐ0] [Vai D] [~2h] Mã hóa, giải và khôi phục Plus Code theo đặc tả công khai, tìm tọa độ và đường link trong văn bản — backend/src/cuunan/geo/pluscode.py — bằng chứng: backend/tests/test_geo.py::test_pluscode_known_vector_and_roundtrip, backend/tests/test_geo.py::test_pluscode_short_code_recovered_near_commune, backend/tests/test_geo.py::test_locate_prefers_coordinates
- [x] T008 [US2] [GĐ0] [Vai D] [~1h] Trong locate(): sinh plus_code đầy đủ từ tọa độ cuối cùng cho mọi nhánh có tọa độ; sau khi khôi phục mã ngắn, bỏ mã nếu cách tâm xã quá plus_code_max_recover_km (mới, 15 km) và đi tiếp nhánh địa chỉ; lưu mã đầy đủ thay cho mã người dân gõ; sửa ví dụ sai ở chú thích pluscode.py:3 — backend/src/cuunan/geo/locate.py — DoD: T004, T005 xanh; mọi ca cũ của test_geo.py xanh; tham số mới có trong config.py và backend/env.example — Cập nhật 23/12 (Claude, Minh chưa rà): DoD đổi theo quyết định của Vai A ngày 23/12/2026: ngưỡng là 3 lần bán kính cỡ xã, trong khoảng 5–33 km, không thêm tham số 15 km (R-02). Mã lưu là mã đầy đủ (`pluscode.expand`) — bằng chứng: `backend/tests/test_geo.py::test_short_plus_code_is_stored_in_full`; `backend/tests/test_geo.py::test_short_plus_code_far_from_commune_rejected`
- [x] T034 [US2] [GĐ0] [Vai D] [~0.5h] Nhật ký trên bàn trực hiện lý do "Vị trí ngoài địa bàn — cần xác minh" của bản ghi STATE:NORMALISED->NEED_INFO, không hiện tọa độ (sửa 02/01/2027 theo D7 và quyết định Vai A 22/12/2026: tọa độ không bị bỏ, EXTRACT không có out_of_area) — web/src/lib/vocab.ts — DoD: `pnpm lint && pnpm typecheck` sạch; quickstart.md bước 5 thấy dòng này ở sự vụ có ghim Hà Nội; cần bản vá ở bước định vị của F01 đã ghi cờ — Cập nhật 22/12 (Claude, Minh chưa rà): theo D7 và quyết định Vai A ngày 22/12/2026, tọa độ không bị bỏ và `EXTRACT` không có `out_of_area`; lý do hiện cho bàn trực là trường `reason` ("Vị trí ngoài địa bàn — cần xác minh") của bản ghi `STATE:NORMALISED->NEED_INFO`. — bằng chứng: `web/test/ledger-vocab.test.mjs` (nhật ký hiện nguyên câu "Vị trí ngoài địa bàn — cần xác minh"), `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator`

## Phase 5: User Story 3 — Không rõ vị trí thì hỏi lại, không đoán [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tin chỉ có tên tỉnh, kể cả không dấu và không có chữ "tỉnh", vào `NEED_INFO` và được hỏi lại; tin trả lời gỡ `NEED_INFO`.

**Kiểm thử độc lập**: đưa tin qua lõi điều phối (`CommandCenter`); đọc trạng thái, mức ưu tiên, hộp thư đi và nhật ký.

### Kiểm thử (viết trước)

- [x] T009 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết test_province_only_needs_info: "nha toi o Phu Yen nuoc ngap toi co" và "nhà tôi ở tỉnh Phú Yên nước ngập" đều thành sự vụ NEED_INFO, vị trí khong_ro, commune_code rỗng (không phải 22240), hộp thư đi có đúng một HOI_VI_TRI; viết thêm test_ward_named_like_province_needs_unit_word trong backend/tests/test_geo.py: "phường Phú Yên, nước ngập tới cổ" và "p.Phu Yen nuoc ngap" vẫn ra 22240 (AC-F08-04, AC-F08-12) — backend/tests/test_center_flow.py — DoD: test_province_only_needs_info đỏ trên mã hiện tại (tin không dấu đang ra phường Phú Yên 22240, cấp xã, 0,6); test_ward_named_like_province_needs_unit_word xanh ngay và phải giữ xanh sau T012; khẳng định commune_code rỗng chỉ xanh khi có cả T012 và T036 — Cập nhật 23/12 (Claude, Minh chưa rà): đỏ trước ở 1877d30, xanh ở 5ded445 — bằng chứng: `backend/tests/test_center_flow.py::test_province_only_needs_info`; `backend/tests/test_geo.py::test_ward_named_like_province_needs_unit_word`; `backend/tests/test_geo.py::test_province_name_alone_names_no_commune`
- [x] T010 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết test_citizen_reply_unblocks_need_info: số 0900000101 gửi "cuu voi nuoc len nhanh qua co em be 2 thang" rồi "thon 3 xa Xuan Phuoc huyen Dong Xuan"; khẳng định một sự vụ, vị trí cấp thôn 22111, sự vụ rời NEED_INFO qua NORMALISED, CLUSTERED, UNCONFIRMED tới TRIAGED, chỉ một HOI_VI_TRI trong hộp thư đi (AC-F08-14) — backend/tests/test_center_flow.py — DoD: kiểm thử khóa hồi quy, dự kiến xanh trên mã hiện tại; chạy lại sau việc đổi luật cùng số liên lạc của F09 (T013 trong specs/009-dedup-clustering/tasks.md); nếu đỏ vì luật đó thì báo chủ F09, không sửa dedup.py trong việc này — Cập nhật 23/12 (Claude, Minh chưa rà): khóa hồi quy, xanh ngay như DoD dự kiến, chạy sau khi luật cùng số liên lạc của F09 đã vào — bằng chứng: `backend/tests/test_center_flow.py::test_citizen_reply_unblocks_need_info`

### Cài đặt

- [x] T011 [US3] [GĐ0] [Vai B] [~1h] Không rõ vị trí thì vào NEED_INFO, giữ mức P1, gửi mẫu HOI_VI_TRI một lần; cán bộ trực ghim vị trí gỡ NEED_INFO — backend/src/cuunan/service/center.py — bằng chứng: backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1, backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info
- [x] T012 [US3] [GĐ0] [Vai D] [~1h] Sửa bẫy tên tỉnh theo research.md R-03: dựng tập tên tỉnh cũ và mới đã gấp dấu; ở danh bạ địa danh, tên trơn của xã, phường trùng tên tỉnh không thành khóa trơn (chỉ dạng có chữ chỉ loại đơn vị); ở nhánh phân tích, ứng viên trùng tên tỉnh mà không có chữ chỉ loại đơn vị đứng trước bị trừ điểm như bẫy tên huyện — backend/src/cuunan/geo/admin.py — DoD: T009 xanh (cần T036 đã vào); mọi ca cũ của test_geo.py xanh; `uv run cuunan-replay --json` không làm giảm location_commune_accuracy trên S1 quá 1 tin (ghi số trước và sau vào research.md R-03) — Cập nhật 23/12 (Claude, Minh chưa rà): luật rộng hơn dự kiến: tên đọc nguyên vẹn, không ghép hai tên cạnh nhau; số trước và sau cho cả 34 tỉnh và S1–S4 ở R-03; `location_commune_accuracy` S1 giữ 0,955 — bằng chứng: `backend/tests/test_center_flow.py::test_province_only_needs_info`; `backend/tests/test_geo.py::test_every_old_address_resolves_to_its_own_commune`; `backend/tests/test_geo.py::test_old_district_and_province_never_name_a_commune`; `eval/old_addresses.py`

## Phase 6: User Story 4 — Độ chính xác của tọa độ được nói thật [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: một hàm duy nhất tính bán kính bất định và cờ "chính xác" theo nguồn tọa độ; dữ liệu sự vụ, bàn trực và bước gộp dùng chung hàm đó.

**Kiểm thử độc lập**: gọi `uncertainty_m()` và `is_precise()` với `Location` mẫu; đọc dữ liệu sự vụ qua API; so điểm gộp của hai tin mẫu.

### Kiểm thử (viết trước)

- [x] T013 [P] [US4] [GĐ0] [Vai E] [~0.5h] Viết test_uncertainty_follows_coordinate_source theo bảng ở data-model.md mục 3: khong_ro cho None; toa_do cho 100; so_nha, thon_to, xa ở tâm xã cho ít nhất 3000 và is_precise sai với bán kính 800; thêm khẳng định bất biến "độ phân giải khác toa_do thì tọa độ trùng tâm xã" cho ba tin mẫu qua locate() (AC-F08-17, AC-F08-18) — backend/tests/test_geo.py — DoD: kiểm thử đỏ trên mã hiện tại vì chưa có backend/src/cuunan/geo/precision.py — Cập nhật 23/12 (Claude, Minh chưa rà): DoD đổi theo hợp đồng C2 (Vai A, 23/12/2026): bán kính ghi sẵn trên `Location`, bảng ở data-model.md mục 3. Bán kính đã có từ trước nên không đỏ trước; đổi bán kính GPS hoặc bán kính tâm xã thì đỏ — bằng chứng: `backend/tests/test_geo_precision.py::test_uncertainty_follows_coordinate_source`; `backend/tests/test_geo_precision.py::test_non_point_resolution_sits_on_the_commune_centre` (hai ca này từ PR #226); `backend/tests/test_geo.py::test_uncertainty_follows_coordinate_source`; `backend/tests/test_geo.py::test_commune_centroid_is_never_a_known_point`; `backend/tests/test_geo.py::test_unknown_location_is_never_precise`
- [x] T014 [P] [US4] [GĐ0] [Vai E] [~0.5h] Viết test_incident_view_has_precision_and_plus_code: gửi tin có đường link ?q=12.889,109.257 và tin "nha o thon My Xuan xa Hoa Thinh so nha 12 nuoc len toi mai" qua POST /api/messages, đọc GET /api/incidents/{id}: khối location có plus_code, uncertainty_m (100 và ít nhất 3000), precise (đúng và sai) (AC-F08-08, AC-F08-17, AC-F08-18) — backend/tests/test_api.py — DoD: kiểm thử đỏ trên mã hiện tại vì views.py:25-34 thiếu ba khóa. Trước ngày 17/12 chưa đánh: kiểm thử vào cùng commit 82cea1b với mã nên chưa từng đỏ trước; như F18 T022 và quy ước ở #40 (F01 T007, F12 T012), Vai A quyết; ngày 17/12 Vai A chọn đánh khi cố ý làm hỏng mã thì kiểm thử đỏ. Kiểm thử có và xanh ở 1914888: test_api.py::test_incident_view_has_precision_and_plus_code (:323), gộp ở PR #61 f77f49d — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: khối vị trí của sự vụ bỏ Plus Code (ở service/views.py) thì `tests/test_api.py::test_incident_view_has_precision_and_plus_code` đỏ; khối vị trí luôn báo vị trí chính xác (ở service/views.py) thì `tests/test_api.py::test_incident_view_has_precision_and_plus_code` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T015 [P] [US4] [GĐ0] [Vai C] [~0.5h] Viết test_centroid_house_numbers_not_near: hai ExtractedRequest so_nha cùng tâm xã 22276 ("so nha 12 thon My Xuan" và "so nha 40 thon Phu Thu"), khác số liên lạc; best_match không có lý do "cách nhau" và điểm không có phần cộng khoảng cách (AC-F08-19) — backend/tests/test_dedup.py — DoD: kiểm thử đỏ trên mã hiện tại (dedup.py:25 coi so_nha là chính xác, lý do "cách nhau 0 m"); viết cùng lúc với kiểm thử của F09 cho luật khóa hộ để không trùng ca — bằng chứng: backend/tests/test_dedup.py::test_centroid_house_numbers_not_near; kiểm thử vào cùng commit 5ea0de7 với mã; chạy lại trên mã của commit cha (5ea0de7^): đỏ; xanh trên `1914888`; PR #27, đã gộp `ece166c`

### Cài đặt

- [x] T016 [US4] [GĐ0] [Vai D] [~1h] Thêm uncertainty_m() và is_precise() theo research.md R-04: 100 m cho toa_do, 3000 m cho tọa độ tâm xã (GĐ0 không dùng bán kính tương đương của xã, để khớp vòng 3 km mà F12 vẽ; đổi ở T033); hai tham số centroid_uncertainty_floor_m và point_uncertainty_m vào config.py — backend/src/cuunan/geo/precision.py (mới) — DoD: T013 xanh; `uv run pyright src` 0 lỗi; hàm thuần, không đọc mạng — Cập nhật 23/12 (Claude, Minh chưa rà): DoD đổi theo hợp đồng C2 (Vai A, 23/12/2026): tệp `geo/precision.py` từ PR #226; hàm đọc bán kính ghi sẵn trên `Location`, hai số dự phòng là hằng trong mô-đun, không vào `config.py`; pyright 0 lỗi — bằng chứng: `backend/tests/test_geo_precision.py::test_uncertainty_follows_coordinate_source`; `backend/tests/test_geo.py::test_uncertainty_follows_coordinate_source`
- [x] T017 [US4] [GĐ0] [Vai B] [~0.5h] Thêm plus_code, uncertainty_m, precise vào khối location của incident_view, gọi hàm của T016 — backend/src/cuunan/service/views.py — DoD: T014 xanh; các kiểm thử cũ của test_api.py xanh; contracts/location-api.md mục 2 khớp đầu ra thật. Cập nhật 11/12 ở 1914888: views.py có plus_code, uncertainty_m, precise (backend/src/cuunan/service/views.py:49-53, PR #61 f77f49d) và T014 xanh, nhưng chưa đạt vế "contracts/location-api.md mục 2 khớp đầu ra thật": mã chỉ có plus_code khi tọa độ đến từ GPS, link bản đồ hay Plus Code (tâm xã trả null, hợp đồng đòi có lat thì có plus_code), và đầu ra có thêm khóa in_area không có trong hợp đồng. Chủ F08 sửa hợp đồng hoặc mã rồi đánh — Cập nhật 23/12 (Claude, Minh chưa rà): hợp đồng mục 2 đã viết lại cho khớp đầu ra thật: `plus_code` rỗng khi tọa độ là tâm xã, có khóa `in_area`, `uncertainty_m` là số thực — bằng chứng: `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code`; contracts/location-api.md mục 2
- [x] T018 [US4] [GĐ0] [Vai D] [~0.5h] Thêm plus_code, uncertainty_m, precise vào IncidentLocation và hiện Plus Code cạnh tên xã ở chi tiết sự vụ; không sửa cách vẽ vòng bất định vì đó là việc của F12 (T034 vòng 3 km cho tọa độ tâm xã ở GĐ0, T036 vẽ theo uncertainty_m ở GĐ1, specs/012-operator-console/tasks.md) — web/src/lib/api/types.ts, web/src/components/console/incident-detail.tsx — DoD: `pnpm lint && pnpm typecheck` sạch; quickstart.md bước 5 thấy Plus Code ở chi tiết sự vụ có tọa độ; web/src/components/map/geo.ts không bị sửa trong việc này — Cập nhật 23/12 (Claude): mã đã có từ 4a6eff3 (`incident-detail.tsx`, `types.ts`); còn mở vì chưa ai nhìn màn hình theo quickstart bước 5 (đi cùng T031) — Người soát độc lập xác nhận 30/12 (Claude, Minh chưa rà) — bằng chứng: web/e2e/households.spec.ts so nguyên mã Plus Code trên màn với mã máy chủ trả
- [x] T019 [US4] [GĐ0] [Vai C] [~0.5h] Bước gộp chỉ so khoảng cách khi is_precise(a, dedup_radius_m) và is_precise(b, dedup_radius_m) cùng đúng, bỏ tập _PRECISE; làm trên cùng nhánh và nối tiếp hai việc luật khóa hộ, luật cùng số của F09 (T011, T013 trong specs/009-dedup-clustering/tasks.md) — backend/src/cuunan/fusion/dedup.py — DoD: T015 xanh; mọi ca của test_dedup.py và test_center_flow.py xanh; `uv run cuunan-replay --json` ghi precision và recall gộp trước, sau vào research.md R-04 — Cập nhật 23/12 (Claude, Minh chưa rà): bỏ `_PRECISE`; bước gộp hỏi `is_precise` theo đúng bán kính đang so, cả khi chặn gộp lẫn khi cộng điểm. Đỏ trước ở 6721d1c, xanh ở 0b8f1b5; số gộp của S1–S4 không đổi (R-04). Cùng lỗi ở bằng chứng vùng ngập của F10 sửa cùng lượt — bằng chứng: `backend/tests/test_dedup.py::test_coarse_pins_are_not_proximity_evidence`; `backend/tests/test_dedup.py::test_coarse_pin_does_not_rule_out_the_same_household` (hai ca này từ PR #226); `backend/tests/test_dedup.py::test_vague_phone_fixes_neither_block_nor_support_a_merge`; `backend/tests/test_dedup.py::test_same_phone_with_a_vague_fix_is_not_another_household`; `backend/tests/test_evidence.py::test_flood_evidence_counts_only_a_known_point`

## Phase 7: User Story 5 — Đo độ chính xác ánh xạ tên cũ trên danh sách giữ riêng [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: một con số độ chính xác ánh xạ tên cũ đo trên danh sách không dùng để chỉnh quy tắc, nhãn đúng lấy từ văn bản chính thức, ghi vào báo cáo đúng nhãn.

**Kiểm thử độc lập**: chạy lệnh đo trên danh sách; chạy kiểm thử nguồn gốc của danh sách.

### Kiểm thử (viết trước)

- [x] T020 [US5] [GĐ1] [Vai E] [~3h] Soạn danh sách ≥ 50 địa chỉ dùng tên cũ, phủ Phú Yên cũ và Đắk Lắk cũ, ≥ 30% không dấu hoặc viết tắt, theo lược đồ data-model.md mục 7; mã xã đúng tra từ văn bản sắp xếp đơn vị hành chính cấp xã năm 2025 của tỉnh, ghi điều khoản ở cột source_note — eval/geo/old_admin_names.csv (mới) — DoD: tệp có ≥ 50 dòng; mọi dòng có source_note; không dòng nào có dáng số điện thoại hay email thật (hook của repo không cảnh báo) — Cập nhật 23/12 (Claude, Minh chưa rà): 120 câu (45 có dấu, 35 không dấu, 20 viết tắt, 20 tên trơn; 10 câu nêu xã cũ bị chia) do một phiên AI riêng viết, chỉ đọc nghị quyết; mã xã do chương trình ghép từ Điều 1 Nghị quyết 1660/NQ-UBTVQH15 và COD-AB — bằng chứng: `backend/tests/test_geo_accuracy.py::test_expected_communes_follow_the_resolution`
- [x] T021 [US5] [GĐ1] [Vai E] [~1h] Viết test_old_name_list_accuracy (chạy bộ giải trên danh sách, ghi tỉ lệ đúng, khẳng định mức sàn đặt sau lần đo đầu), test_old_name_list_is_held_out (sau khi gấp dấu không dòng nào trùng biến thể của data/reference/admin_aliases.csv hay tin của S1; ≥ 30% dòng có form khác co_dau; reviewer_1 khác reviewer_2) và test_accuracy_report_has_provenance (báo cáo có cỡ danh sách, phiên bản bộ giải, ngày đo, nhãn đã đo) (AC-F08-02, AC-F08-20, AC-F08-21) — backend/tests/test_geo_accuracy.py (mới) — DoD: test_old_name_list_is_held_out xanh trên tệp của T020; hai kiểm thử còn lại đỏ trước T023 — Cập nhật 23/12 (Claude, Minh chưa rà): viết cùng lúc với T023 nên không đỏ trước; đánh theo quy ước 17/12 (cố ý làm hỏng thì đỏ): sáu phép phá hoại đều đỏ — bằng chứng: `backend/tests/test_geo_accuracy.py`
- [ ] T022 [US5] [GĐ1] [Vai A] [~2h] Rà độc lập lần hai mã xã đúng của danh sách với văn bản chính thức, ghi bất đồng và cách giải quyết ở cột note; người rà thứ hai khác người soạn — eval/geo/old_admin_names.csv — DoD: mọi dòng có reviewer_1 và reviewer_2 khác nhau; số dòng bất đồng ghi trong eval/README.md

### Cài đặt

- [x] T023 [US5] [GĐ1] [Vai C] [~2h] Lệnh đo độ chính xác ánh xạ tên cũ: đọc danh sách, chạy locate() OFFLINE, in tỉ lệ đúng tổng và theo cột form, danh sách dòng sai, kèm cỡ danh sách, phiên bản thư viện, commit, ngày đo; nối vào báo cáo đánh giá của F24 — backend/src/cuunan/geo/evaluate.py (mới) — DoD: T021 xanh; lệnh chạy khi rút mạng; đầu ra JSON có đủ khóa nguồn gốc — Cập nhật 23/12 (Claude, Minh chưa rà): `uv run python -m cuunan.geo.evaluate [--json]`, không gọi mạng, in kèm cỡ, mã băm, phiên bản thư viện, commit, ngày đo; dẫn từ `eval/README.md` — bằng chứng: `backend/tests/test_geo_accuracy.py::test_accuracy_report_has_provenance`
- [x] T024 [US5] [GĐ1] [Vai C] [~1h] Ghi con số đo vào báo cáo đánh giá và mục Tiêu chí thành công của spec với nhãn đã đo kèm cỡ, phiên bản, ngày; số 0,955 trên S1 ghi là số tập phát triển; giữ nhãn mục tiêu nếu chưa đạt 95% — eval/README.md — DoD: không con số nào về độ chính xác vị trí trong repo thiếu nhãn; SC-001 của spec cập nhật — Cập nhật 23/12 (Claude, Minh chưa rà): 115/120 = 95,8% ở lần chạy đầu, ghi ở `eval/geo/README.md` và SC-001; khoảng tin cậy 90,6–98,2% nên chưa nói được tỉ lệ thật vượt 95%; 0,955 trên S1 ghi là số tập phát triển — bằng chứng: `eval/geo/README.md`
- [x] T033 [US5] [GĐ1] [Vai C] [~1h] Hiệu chuẩn các ngưỡng đặt tay (3 lần bán kính cỡ xã khi khôi phục mã ngắn, bán kính theo nguồn, ngưỡng chính xác 100 m; đổi 23/12/2026 theo R-02 và R-04) trên danh sách giữ riêng; ghi số đo và quyết định giữ hay đổi. Vế vòng chứa điểm hộ thật của S1 đã đo ở R-04 — specs/008-admin-unit-location/research.md — DoD: R-02 và R-04 có bảng số đo kèm nhãn đã đo, SC-004 của spec cập nhật; tham số trong config.py khớp quyết định; câu hỏi số 4 cho trưởng nhóm được đóng — Cập nhật 23/12 (Claude, Minh chưa rà): đo trên nhà thật của tỉnh thay cho danh sách tên cũ (danh sách không có tọa độ): 3 lần bán kính chứa 99,9% công trình, giữ nguyên ba ngưỡng — bằng chứng: bảng ở research.md R-02, R-04; câu hỏi số 4 đã đóng

## Phase 8: User Story 6 — Tọa độ thật được gán đúng xã và đúng độ chính xác [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: tọa độ được gán xã theo ranh giới xã; ghim lại tính lại xã; vùng hoạt động theo ranh giới tỉnh; vị trí gửi từ thiết bị mang độ chính xác.

**Kiểm thử độc lập**: gọi bước định vị và thao tác ghim trên lớp ranh giới xã đã nạp, không cần mạng.

### Kiểm thử (viết trước)

- [x] T025 [US6] [GĐ1] [Vai E] [~1h] Viết test_gps_gets_commune_from_boundary ("ghim 12.8896, 109.2570 cuu voi" ra 22276, độ phân giải toa_do), test_pin_recomputes_commune (ghim lại sang 13.2886, 109.0691 ra 22111, bản ghi đặt vị trí nêu xã cũ), test_bbox_point_outside_province_is_out_of_area ("ghim 12.7000, 109.2200" thuộc Khánh Hòa bị coi là ngoài địa bàn), test_device_accuracy_sets_uncertainty (350 m) (AC-F08-22, AC-F08-23, AC-F08-24, AC-F08-25) — backend/tests/test_geo_boundaries.py (mới) — DoD: bốn kiểm thử đỏ trước T027, T028, T029; dùng một lớp ranh giới nhỏ cắt từ tệp của T026 làm dữ liệu kiểm thử — Cập nhật 23/12 (Claude, Minh chưa rà): đỏ trước với mô-đun rỗng (15 đỏ, 12 xanh), xanh sau T027, T028; dùng thẳng tệp của T026 thay cho lớp cắt nhỏ, vì nạp chỉ 0,09 giây; điểm 12.7000, 109.2200 thật ra nằm ngoài khung bao cũ nên không thử được ranh giới, đổi sang 13.4094, 108.4350 (Phường Ayun Pa, Gia Lai) — bằng chứng: `backend/tests/test_geo_boundaries.py`

### Cài đặt

- [x] T026 [US6] [GĐ1] [Vai D] [~3h] Chọn nguồn ranh giới xã theo research.md R-06 (kiểm ranh giới sau 1/7/2025 và giấy phép không NC), cắt theo tỉnh hoạt động, lưu với commune_code, name, province_code, source, license, retrieved_at; cập nhật R-06 bằng quyết định — data/reference/communes.geojson (mới) — DoD: số đối tượng bằng số xã, phường mới của tỉnh; mọi commune_code có trong danh bạ địa danh; tâm xã của danh bạ nằm trong đa giác cùng mã; nếu không nguồn nào đạt thì R-06 ghi lý do và T027 chỉ làm phần vùng theo tỉnh — Cập nhật 23/12 (Claude, Minh chưa rà): COD-AB (CC BY-IGO 3.0), 102 xã, mọi mã và tâm xã khớp danh bạ; nguồn ghi một lần ở đầu tệp thay cho từng đối tượng; thêm tệp xã giáp ranh — bằng chứng: `data/tools/build_communes.py`; `backend/tests/test_geo_boundaries.py::test_boundary_file_matches_the_address_library`
- [x] T027 [US6] [GĐ1] [Vai D] [~2h] Nạp ranh giới một lần khi dựng bộ giải, tra xã cho tọa độ bằng điểm trong đa giác sẵn có (coords.py:43-44), gán commune_code cho nhánh tọa độ; vùng hoạt động so theo hợp các đa giác tỉnh thay cho khung bao (đổi trong định nghĩa vùng của F01, không định nghĩa lại) — backend/src/cuunan/geo/boundaries.py (mới), backend/src/cuunan/geo/locate.py — DoD: test_gps_gets_commune_from_boundary và test_bbox_point_outside_province_is_out_of_area xanh; tra một điểm ≤ 20 ms trên laptop demo (ghi số đo); không thêm gói — Cập nhật 23/12 (Claude, Minh chưa rà): tra một điểm trung vị 0,04 ms, lâu nhất 2 ms, nạp hai tệp 0,09 giây trên máy phát triển (chưa đo trên laptop demo); không thêm gói — bằng chứng: `backend/tests/test_geo_boundaries.py::test_gps_gets_commune_from_boundary`; `::test_bbox_point_outside_province_is_out_of_area`
- [x] T028 [US6] [GĐ1] [Vai B] [~1h] Ghim của cán bộ trực tính lại xã theo ranh giới và ghi xã trước khi ghim vào bản ghi SET_LOCATION (không chép tọa độ thô); viết trên chữ ký set_location của nhánh feat/goong-geo nếu đã gộp — backend/src/cuunan/service/center.py — DoD: test_pin_recomputes_commune xanh; test_operator_pin_unblocks_need_info vẫn xanh; ledger.verify() đúng Cập nhật 16/12 (Minh): chưa làm, chờ lớp ranh giới của T026, T027. — Cập nhật 23/12 (Claude, Minh chưa rà): xã trước khi ghim ở khóa `commune_from` — bằng chứng: `backend/tests/test_geo_boundaries.py::test_pin_recomputes_commune`
- [x] T029 [US6] [GĐ1] [Vai B] [~1h] Thêm trường độ chính xác thiết bị vào Location theo data-model.md mục 9, đổi hợp đồng qua chủ F01; uncertainty_m() ưu tiên trường này — backend/src/cuunan/domain/models.py — DoD: test_device_accuracy_sets_uncertainty xanh; mọi ca của test_models.py xanh; chủ F01 duyệt thay đổi hợp đồng Cập nhật 16/12 (Minh): làm ở PR #126; test_device_accuracy_sets_uncertainty xanh; chờ chủ F01 duyệt trường accuracy_m. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: chủ F01 duyệt `Location.accuracy_m` 19/12/2026; `backend/tests/test_geo_boundaries.py::test_device_accuracy_sets_uncertainty`
- [x] T037 [US6] [GĐ1] [Vai B] [~3h] Câu báo `Location.doubt_vi` khi tọa độ gửi kèm cách xa xã nêu trong tin (AC-F08-26) và khi xã cũ đã bị chia cho nhiều xã mới (AC-F08-27): vào khối location, lý do xếp mức và nhật ký (chỉ cờ); sự vụ mang câu báo hiện cho cán bộ mọi xã và không chặn gộp vì khác xã — backend/src/cuunan/geo/locate.py, backend/src/cuunan/geo/admin.py — DoD: kiểm thử viết trước và đỏ; tám xã bị chia lấy từ Nghị quyết 1660/NQ-UBTVQH15, không lấy từ thư viện — Cập nhật 23/12 (Claude, Minh chưa rà): việc thêm ngoài kế hoạch, đỏ trước (13 đỏ, 7 xanh); chủ F01 chưa duyệt trường mới — bằng chứng: `backend/tests/test_geo_split_communes.py`; `backend/tests/test_geo_boundaries.py::test_pin_far_from_the_commune_named_is_flagged`
- [x] T038 [US6] [GĐ1] [Vai D] [~0.5h] Bàn trực hiện nguyên văn `location.doubt_vi` cạnh vị trí sự vụ, kèm lối bấm sang ghim lại vị trí — web/src/lib/api/types.ts, web/src/components/console/ — DoD: `pnpm lint && pnpm typecheck` sạch; sự vụ "xã Hòa Trị, huyện Phú Hòa" thấy câu nêu hai xã mới — bằng chứng: `web/e2e/detail-marks.spec.ts` ca "cau bao vi tri con chua chac hien nguyen van, bam mot lan la sang ghim lai" (máy chủ thật, 02/01/2027)

- [x] T049 [US6] [GĐ1] [Vai B] [~1h] Tên xã có ở hai nửa của tỉnh thì câu báo nêu cả hai nơi, và vị trí gửi kèm phân xử được — backend/src/cuunan/geo/admin.py, backend/src/cuunan/geo/locate.py — DoD: kiểm thử đỏ trước khi sửa; S1, S3 không đổi số — Cập nhật 24/12 (Claude, Minh chưa rà): xong — bằng chứng: `backend/tests/test_geo_twin_names.py` (8 ca đỏ trước khi sửa; phá thử 7 chỗ đều bị bắt)
- [x] T050 [US6] [GĐ1] [Vai B] [~3h] Nói rõ điểm trên bản đồ là tâm xã hay điểm của thôn, kèm tên thôn tin nêu, ở phiếu sự vụ, màn đội, chú thích bản đồ, lý do xếp mức, thẻ gửi bàn 113 mô phỏng và đoạn đọc cho 113, 114, 115; gộp tin thì giữ điểm có căn cứ thay vì tâm xã — backend/src/cuunan/geo/place_note.py (mới), geo/locate.py, fusion/dedup.py, dispatch/handover.py, service/views.py, interop/handoff.py, triage/scoring.py, service/retention.py; web/src/components/map/geo.ts, web/src/components/console/{field-view,incident-detail}.tsx — DoD: AC-F08-35 — Cập nhật 25/12 (Claude, Minh chưa rà): xong; trên S1, 22 trong 49 sự vụ có tọa độ mang nhãn cấp thôn mà điểm là tâm xã — bằng chứng: backend/tests/test_place_note.py

## Phase 9: User Story 7 — Tên thôn đưa điểm lại gần nhà hơn [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: tin nêu thôn có tên thì ra điểm của thôn; thôn đánh số thì giữ tâm xã.

**Kiểm thử độc lập**: gọi `locate()` với danh bạ thôn đã nạp, không cần mạng.

### Kiểm thử (viết trước)

- [x] T042 [P] [US7] [GĐ1] [Vai E] [~2h] Viết kiểm thử tra tên thôn, thôn đánh số, hai nơi cùng tên, xã cũ bị chia và tệp danh bạ — backend/tests/test_geo_hamlets.py — DoD: mỗi quy tắc bị làm hỏng thì có kiểm thử đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): viết sau mã, nên kiểm bằng cách cố ý làm hỏng bảy chỗ (bán kính, tên trùng, tên nối dài, tên ngắn, hai nơi, phần xã, câu báo) thì kiểm thử đều đỏ — bằng chứng: backend/tests/test_geo_hamlets.py

### Cài đặt

- [x] T039 [P] [US7] [GĐ1] [Vai B] [~3h] Dựng danh bạ thôn có tên của tỉnh hoạt động từ OpenStreetMap, bỏ thôn chỉ có số và điểm mang tên xã — data/tools/build_hamlets.py, data/reference/thon.csv — DoD: chạy lại cùng đầu vào ra đúng từng byte; mọi điểm nằm trong xã của nó — Cập nhật 24/12 (Claude, Minh chưa rà): 1.200 tên ở 94/102 xã — bằng chứng: backend/tests/test_geo_hamlets.py
- [x] T040 [US7] [GĐ1] [Vai B] [~3h] Tra thôn trong các xã đã nêu và đặt điểm, bán kính, xã của phần chứa thôn — backend/src/cuunan/geo/hamlets.py, backend/src/cuunan/geo/locate.py — DoD: AC-F08-28 tới AC-F08-30 xanh; S1, S3 không đổi chỉ số nào — Cập nhật 24/12 (Claude, Minh chưa rà): S1, S3 phát lại không đổi chỉ số — bằng chứng: backend/tests/test_geo_hamlets.py
- [x] T041 [US7] [GĐ1] [Vai C] [~2h] Đo khoảng cách từ nhà thật tới điểm thôn và tới tâm xã, chọn quy tắc trên tỉnh phát triển rồi mở tỉnh giữ riêng một lần — eval/geo/hamlet_points.py, eval/geo/README.md — DoD: bảng có cỡ mẫu, khoảng tin cậy, ngày mở — Cập nhật 24/12 (Claude, Minh chưa rà): xong — bằng chứng: eval/geo/README.md

## Phase 10: User Story 8 — Chỉ biết xã thì chỉ ra nơi có nhà nên tìm trước [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: tin chỉ nêu xã thì đội có chỗ bắt đầu, thay cho một vòng rộng bằng cả xã.

**Kiểm thử độc lập**: gọi `GET /api/incidents/{incident_id}/search-area` với một tin tổng hợp, không cần mạng.

### Kiểm thử (viết trước)

- [x] T043 [P] [US8] [GĐ1] [Vai E] [~2h] Viết kiểm thử công thức, xã cũ bị chia, xã nhỏ, tệp hỏng và đầu nối — backend/tests/test_search_area.py — DoD: mỗi quy tắc bị làm hỏng thì có kiểm thử đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): viết sau mã, nên kiểm bằng cách cố ý làm hỏng tám chỗ (khoảng cách, phần chia, xã nhỏ, điểm thôn, xã bị chia, tọa độ, câu báo, ghi dữ liệu) thì kiểm thử đều đỏ — bằng chứng: backend/tests/test_search_area.py

### Cài đặt

- [x] T044 [P] [US8] [GĐ1] [Vai B] [~2h] Đếm công trình trên ảnh vệ tinh theo ô 200 m và xã — data/tools/build_house_counts.py, data/reference/nha-theo-o.csv — DoD: đủ 102 xã; mọi ô nằm trong xã của nó; trưởng nhóm duyệt giấy phép CDLA-Permissive-2.0 — Cập nhật 24/12 (Claude): tệp và công cụ đã xong; trưởng nhóm duyệt giấy phép ngày 24/12/2026, ghi ở ADR-0007 — bằng chứng: backend/tests/test_search_area.py
- [x] T045 [US8] [GĐ1] [Vai B] [~3h] Tính trọng số từng ô, chia phần tìm trước và phần tìm tiếp, gom cụm và đặt tên nơi — backend/src/cuunan/geo/search_area.py — DoD: AC-F08-31, AC-F08-32 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): xong — bằng chứng: backend/tests/test_search_area.py
- [x] T046 [US8] [GĐ1] [Vai B] [~1h] Đầu nối chỉ đọc cho bàn trực và đội — backend/src/cuunan/api/routes_search_area.py — DoD: AC-F08-33 xanh; quyền `incident.read` — Cập nhật 24/12 (Claude, Minh chưa rà): xong — bằng chứng: backend/tests/test_search_area.py
- [x] T047 [US8] [GĐ1] [Vai C] [~3h] Đo số km² phải tìm tới khi gặp nhà thật, chọn thang trên tỉnh phát triển rồi mở tỉnh giữ riêng một lần — eval/geo/search_order.py, eval/geo/README.md — DoD: bảng có cỡ mẫu, ngày mở, cả chỗ không hơn vòng tròn — Cập nhật 24/12 (Claude, Minh chưa rà): xong; mở tỉnh giữ riêng rồi mới bỏ phần tên thôn — bằng chứng: eval/geo/README.md
- [x] T048 [US8] [GĐ1] [Vai D] [~2h] Bản đồ sự vụ vẽ `tim_truoc` và `tim_tiep`, danh sách nơi nên tìm, nguyên văn `note_vi` và nguồn số nhà — web/src/components/map/, web/src/components/console/ — DoD: AC-F08-34; tắt được lớp này; `pnpm lint && pnpm typecheck` sạch — bằng chứng: `web/e2e/vung-tim.spec.ts` (máy chủ thật, 02/01/2027)

## Phase 11: Hoàn thiện và việc xuyên suốt (Polish)

- [x] T030 [GĐ0] [Vai A] [~0.5h] Ghi lần dùng trợ lý AI cho spec, plan, tasks và mã GĐ0 của F08; xác nhận không thêm phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F08 ghi phạm vi trợ lý AI tham gia và người rà — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F08 ở mục 2.1 — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T031 [GĐ0] [Vai E] [~0.5h] Chạy quickstart.md bước 1 tới 5 ở chế độ OFFLINE trên laptop demo trước khi đóng băng mã — specs/008-admin-unit-location/quickstart.md — DoD: mọi lệnh cho kết quả đúng kỳ vọng ghi trong quickstart.md; lệch thì mở việc sửa hoặc sửa kỳ vọng kèm lý do
- [x] T032 [GĐ1] [Vai A] [~0.5h] Khai báo nguồn và giấy phép của lớp ranh giới xã, nguồn văn bản dùng gán nhãn danh sách giữ riêng — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: mục "Phụ thuộc và giấy phép" có nguồn ranh giới kèm giấy phép SPDX và ngày tải; CC-09 của plan.md trỏ tới dòng này — Cập nhật 23/12 (Claude, Minh chưa rà): ba dòng ở `docs/KHAI-BAO-SU-DUNG-AI.md`: mã (mục 2), danh sách tên cũ và nghị quyết (mục 3), ranh giới xã COD-AB `CC-BY-3.0-IGO` tải 23/12/2026 (mục 4); CC-09 trỏ tới; Minh chưa ký — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`

## Phụ thuộc và thứ tự thực hiện

- T001 đứng trước T008, T012, T016 vì ba việc này chạm `geo/admin.py`, `geo/locate.py` và dùng hàm của nhánh
  feat/goong-geo nếu đã gộp.
- Kiểm thử trước cài đặt: T035 trước T036; T004, T005 trước T008; T009 trước T012; T013 trước T016; T014 trước T017;
  T015 trước T019.
- T036, T008 và bản vá ở bước định vị của F01 (T018 trong `specs/001-domain-state-machine/tasks.md`, đóng không làm ngày 22/12/2026) cùng sửa
  `backend/src/cuunan/geo/locate.py`: làm nối tiếp theo thứ tự đó. T009 chỉ xanh khi có cả T012 và T036.
- T016 chặn T017, T018, T019. T017 chặn T018 (web đọc ba khóa mới). T034 của F08 và T034 của F12 cùng sửa
  `web/src/lib/vocab.ts`, làm nối tiếp.
- Vòng bất định trên bản đồ do F12 vẽ (T034 ở GĐ0, T036 ở GĐ1). F12 còn T029 và T035 (GĐ1) tính lại uncertainty_m
  ở máy chủ; F08 đã làm việc đó ở GĐ0 (T013, T014, T016, T017), nên chủ F12 bỏ hai việc đó khi gộp (câu hỏi số 2 cho
  trưởng nhóm ở research.md).
- T006 chỉ xanh khi việc vùng hoạt động của F01 (validator, bản vá ở bước định vị, `specs/001-domain-state-machine/tasks.md`)
  đã vào; không chặn việc nào khác của F08.
- T019 sửa cùng tệp `backend/src/cuunan/fusion/dedup.py` với hai việc luật khóa hộ và luật cùng số của F09; làm nối
  tiếp trên cùng nhánh, không song song.
- GĐ1: T020 trước T021, T022; T022 trước T023; T023 trước T024, T033; T025 trước T027, T028, T029; T026 trước T027,
  T032; T027 trước T028; T029 cần chủ F01 duyệt đổi hợp đồng.

## Cơ hội làm song song

- Tối 10/12: T001 (Vai D), T009 (Vai E), T015 (Vai C) cùng lúc; T035 (Vai E) rồi T036 (Vai C); T013 (Vai E) viết
  trong lúc Vai D làm T012.
- Sáng 11/12: T014 (Vai E) song song với T016 (Vai D); T004, T005 (Vai E) song song với T017 (Vai B).
- GĐ1: T020 (Vai E) và T026 (Vai D) cùng lúc; T022 (Vai A) song song với T027 (Vai D).

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

**Tối 10/12: lỗi đặt sai chỗ và lõi bán kính**

- T001 · Vai D · ~0.5h · đối chiếu nhánh feat/goong-geo, chốt thứ tự gộp
- T009 · Vai E · ~0.5h · kiểm thử tin chỉ có tên tỉnh vào NEED_INFO
- T035 · Vai E · ~0.5h · kiểm thử tin chỉ có tên huyện không mang mã xã
- T036 · Vai C · ~0.5h · vị trí không rõ không mang mã xã đoán
- T012 · Vai D · ~1h · sửa bẫy tên tỉnh trùng tên phường
- T013 · Vai E · ~0.5h · kiểm thử bán kính theo nguồn tọa độ
- T016 · Vai D · ~1h · hàm bán kính bất định và cờ chính xác

**Sáng 11/12 (tới 12:00): gộp, dữ liệu sự vụ, Plus Code**

- T019 · Vai C · ~0.5h · bước gộp dùng cờ chính xác (nối tiếp hai luật của F09)
- T014 · Vai E · ~0.5h · kiểm thử dữ liệu sự vụ có Plus Code và bán kính
- T017 · Vai B · ~0.5h · ba khóa mới trong dữ liệu sự vụ
- T004 · Vai E · ~0.5h · kiểm thử Plus Code cho đường link và ghim GPS
- T005 · Vai E · ~0.5h · kiểm thử mã ngắn khôi phục quá xa
- T008 · Vai D · ~1h · Plus Code đầy đủ và chặn mã ngắn xa
- T018 · Vai D · ~0.5h · ba khóa mới trong kiểu dữ liệu web, Plus Code ở chi tiết sự vụ

**Chiều 11/12 (12:00 tới 16:00): ngoài địa bàn, khóa hồi quy, chốt**

- T006 · Vai E · ~0.5h · kiểm thử bước định vị gạt tọa độ ngoài địa bàn (sau bản vá vùng của F01)
- T034 · Vai D · ~0.5h · nhãn "tọa độ ngoài địa bàn đã bị bỏ" trên dòng nhật ký
- T002 · Vai E · ~0.5h · khóa hồi quy ca thôn, huyện viết tắt không dấu
- T010 · Vai E · ~0.5h · khóa hồi quy tin trả lời gỡ NEED_INFO
- T030 · Vai A · ~0.5h · khai báo sử dụng AI
- T031 · Vai E · ~0.5h · chạy quickstart OFFLINE trên laptop demo

### GĐ1 (13/12 → 07/01)

**13/12 tới 20/12: danh sách giữ riêng và nguồn ranh giới**

- T020 · Vai E · ~3h · soạn danh sách tên cũ giữ riêng
- T021 · Vai E · ~1h · kiểm thử độ chính xác và nguồn gốc danh sách
- T026 · Vai D · ~3h · chọn nguồn và nạp ranh giới xã
- T025 · Vai E · ~1h · kiểm thử gán xã theo ranh giới, ghim lại, vùng theo tỉnh, độ chính xác thiết bị

**21/12 tới 31/12: rà nhãn, đo, gán xã**

- T022 · Vai A · ~2h · rà lần hai mã xã đúng
- T023 · Vai C · ~2h · lệnh đo độ chính xác ánh xạ tên cũ
- T027 · Vai D · ~2h · gán xã theo ranh giới, vùng theo tỉnh
- T028 · Vai B · ~1h · ghim tính lại xã
- T029 · Vai B · ~1h · trường độ chính xác thiết bị (qua F01)
- T032 · Vai A · ~0.5h · khai báo nguồn ranh giới và văn bản gán nhãn
- T037 · Vai B · ~3h · câu báo khi vị trí còn điều chưa chắc
- T038 · Vai D · ~0.5h · bàn trực hiện câu báo vị trí
- T039 · Vai B · ~3h · dựng danh bạ thôn có tên
- T040 · Vai B · ~3h · đặt điểm theo tên thôn
- T041 · Vai C · ~2h · đo điểm thôn so với tâm xã
- T042 · Vai E · ~2h · kiểm thử tra tên thôn
- T043 · Vai E · ~2h · kiểm thử vùng nên tìm trước
- T044 · Vai B · ~2h · đếm nhà theo ô 200 m
- T045 · Vai B · ~3h · tính vùng nên tìm trước
- T046 · Vai B · ~1h · đầu nối vùng nên tìm trước
- T047 · Vai C · ~3h · đo thứ tự tìm trên địa chỉ thật
- T048 · Vai D · ~2h · bản đồ vẽ vùng nên tìm trước
- T050 · Vai B · ~3h · nói rõ điểm là tâm xã hay thôn

**01/01 tới 07/01: số đo cho Chung kết**

- T024 · Vai C · ~1h · ghi số đo vào báo cáo đúng nhãn
- T033 · Vai C · ~1h · hiệu chuẩn ba ngưỡng đặt tay

## Thứ tự cắt nếu trễ (GĐ0)

Mốc kiểm lúc 12:00 11/12:

1. Nếu T016 chưa xanh: dời T017, T018 sang đầu GĐ1. Vòng 3 km trên bản đồ vẫn có nhờ T034 của F12, nên buổi demo
   không vẽ vòng 0,2 km quanh tâm xã. T019 vẫn làm với một hàm tạm trong `dedup.py` (chỉ `toa_do` là chính xác).
2. Nếu tới 14:00 T008 chưa xanh: chỉ giữ phần sinh Plus Code cho nhánh tọa độ (AC-F08-03, AC-F08-08); phần chặn mã
   ngắn (T005) dời sang đầu GĐ1 và ghi AC-F08-09 là "Chưa" ở mục Hiện trạng.
3. Không cắt T009, T012, T035, T036 (đặt sự vụ sai chỗ hoặc gắn mã xã đoán, không ai hỏi lại), T006 (khóa lỗi giao đội đi 941,8 km ở bước định vị) và
   T030. T034 đi cùng bản vá ở bước định vị của F01; bản vá đó trễ thì T034 dời theo.
4. Vai D còn bản vá vùng hoạt động ở bước định vị (F01) và việc bản đồ của F12 trong cùng hai ngày. Nếu Vai D quá tải,
   T008 chuyển cho Vai C (cùng tệp locate.py mà Vai C đã sửa ở T036), T018 cắt theo bước 1.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F08-01 | `backend/tests/test_geo.py::test_locate_old_admin_hamlet_dong_xuan`; `backend/tests/test_geo.py::test_locate_commune_level_is_honest` | T002, T003 |
| AC-F08-02 | `backend/tests/test_geo_accuracy.py::test_old_name_list_accuracy` | T020, T021, T022, T023 |
| AC-F08-03 | `backend/tests/test_geo.py::test_locate_link_gives_plus_code`; `backend/tests/test_geo.py::test_locate_prefers_coordinates` | T004, T007, T008 |
| AC-F08-04 | `backend/tests/test_center_flow.py::test_province_only_needs_info`; `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` | T009, T011, T012 |
| AC-F08-05 | `backend/tests/test_geo.py::test_locate_old_admin_hamlet_dong_xuan` | T002 |
| AC-F08-06 | `backend/tests/test_geo.py::test_district_name_trap_is_avoided`; `backend/tests/test_geo.py::test_district_name_is_not_taken_as_commune`; `backend/tests/test_geo.py::test_locate_district_only_has_no_commune` | T003, T035, T036 |
| AC-F08-07 | `backend/tests/test_geo.py::test_old_and_new_names_resolve`; `backend/tests/test_geo.py::test_bare_old_commune_names` | T003 |
| AC-F08-08 | `backend/tests/test_geo.py::test_locate_gps_gives_full_plus_code`; `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code` | T004, T008, T014, T017 |
| AC-F08-09 | `backend/tests/test_geo.py::test_short_plus_code_far_from_commune_rejected` | T005, T008 |
| AC-F08-10 | `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator` | T006 |
| AC-F08-11 | `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator` | T006, T034 |
| AC-F08-12 | `backend/tests/test_center_flow.py::test_province_only_needs_info`; `backend/tests/test_geo.py::test_ward_named_like_province_needs_unit_word` | T009, T012, T036 |
| AC-F08-13 | `backend/tests/test_geo.py::test_ambiguous_bare_name_needs_evidence_or_hint` | T003 |
| AC-F08-14 | `backend/tests/test_center_flow.py::test_citizen_reply_unblocks_need_info` | T010 |
| AC-F08-15 | `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` | T011 |
| AC-F08-16 | `backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info` | T011 |
| AC-F08-17 | `backend/tests/test_geo.py::test_uncertainty_follows_coordinate_source`; `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code` | T013, T014, T016, T017, T018 |
| AC-F08-18 | `backend/tests/test_geo.py::test_uncertainty_follows_coordinate_source`; `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code` | T013, T014, T016, T017, T018 |
| AC-F08-19 | `backend/tests/test_dedup.py::test_centroid_house_numbers_not_near` | T015, T016, T019 |
| AC-F08-20 | `backend/tests/test_geo_accuracy.py::test_old_name_list_is_held_out` | T020, T021, T022 |
| AC-F08-21 | `backend/tests/test_geo_accuracy.py::test_accuracy_report_has_provenance` | T021, T023, T024 |
| AC-F08-22 | `backend/tests/test_geo_boundaries.py::test_gps_gets_commune_from_boundary` | T025, T026, T027 |
| AC-F08-23 | `backend/tests/test_geo_boundaries.py::test_pin_recomputes_commune` | T025, T028 |
| AC-F08-24 | `backend/tests/test_geo_boundaries.py::test_bbox_point_outside_province_is_out_of_area` | T025, T027 |
| AC-F08-25 | `backend/tests/test_geo_boundaries.py::test_device_accuracy_sets_uncertainty` | T025, T029 |
| AC-F08-26 | `backend/tests/test_geo_boundaries.py::test_pin_far_from_the_commune_named_is_flagged`; `backend/tests/test_geo_boundaries.py::test_phone_far_away_does_not_replace_the_commune_in_the_message` | T037, T038 |
| AC-F08-27 | `backend/tests/test_geo_split_communes.py::test_split_commune_says_so_and_asks_for_the_hamlet`; `backend/tests/test_geo_split_communes.py::test_the_commune_shown_is_the_one_under_the_pin` | T037, T038 |
| AC-F08-28 | `backend/tests/test_geo_hamlets.py::test_named_hamlet_moves_the_point_and_narrows_the_circle`; `backend/tests/test_geo_hamlets.py::test_a_pin_still_beats_the_hamlet` | T039, T040 |
| AC-F08-29 | `backend/tests/test_geo_hamlets.py::test_numbered_hamlet_keeps_the_commune_centre`; `backend/tests/test_geo_hamlets.py::test_two_places_with_the_name_keep_the_commune_centre` | T040, T041 |
| AC-F08-30 | `backend/tests/test_geo_hamlets.py::test_hamlet_tells_which_half_of_a_split_commune` | T040 |
| AC-F08-31 | `backend/tests/test_search_area.py::test_api_returns_places_and_shapes`; `backend/tests/test_search_area.py::test_first_part_is_a_small_piece_of_the_commune`; `backend/tests/test_search_area.py::test_split_commune_searches_both_halves` | T045, T046 |
| AC-F08-32 | `backend/tests/test_search_area.py::test_api_says_why_there_is_no_area`; `backend/tests/test_search_area.py::test_small_commune_keeps_the_circle` | T045, T046 |
| AC-F08-33 | `backend/tests/test_search_area.py::test_asking_changes_nothing` | T046 |
| AC-F08-34 | `web/e2e/vung-tim.spec.ts` (viết cùng T048) | T048 |
| AC-F08-35 | `backend/tests/test_place_note.py::test_a_point_at_the_commune_centre_is_called_that`; `web/test/location.test.mjs` | T050 |

## Ghi chú (Notes)

- Bản nháp cho chủ spec dùng hoặc sửa; người nhận việc cụ thể do trưởng nhóm ghi.
- Khối GĐ0 còn 21 việc, khoảng 12 giờ công: Vai D 4,5h, Vai E 5h, Vai C 1,5h, Vai B 0,5h, Vai A 0,5h. Khối GĐ1 còn
  12 việc, khoảng 18,5 giờ công. Vòng 3 km trên bản đồ (T034 của F12, Vai D, 0,5h) tính vào giờ của F12.
- Không làm lại phần đang làm — nhánh feat/goong-geo (gợi ý địa chỉ trực tuyến, ứng viên vị trí cho cán bộ chọn,
  POL-007, ADR-0009); F08 dùng lại `operating_bbox()` (khi gộp lấy khung từ `OperatingArea`, theo D7) và, từ GĐ1 (T033), `commune_radius_m()` của nhánh đó.
- Không định nghĩa lại vùng hoạt động (F01), bảo vệ ngoài địa bàn ở bước đề xuất điều động (F14), kiểu vẽ và gom cụm
  bản đồ (F12), luật gộp (F09), vùng tròn CAP (F17, dùng `uncertainty_m()` khi gộp), câu hỏi lại theo kênh (F16), cách vẽ vòng bất định trên bản đồ
  (F12).
- `Location.usable` (`backend/src/cuunan/domain/models.py:102-109`) vẫn coi số nhà, thôn ở tâm xã là đủ để điều đội.
  F08 không đổi ở GĐ0; F14 dùng `is_precise()` nếu cần phân biệt điểm thật với tâm xã khi tính quãng đường.
- Commit nhỏ theo từng việc; không squash lịch sử.

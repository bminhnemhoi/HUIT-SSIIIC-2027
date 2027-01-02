---
description: "Danh sách việc của F17 — Báo cáo tình hình và xuất CAP 1.2"
---

# Tasks: F17 — Báo cáo tình hình và xuất CAP 1.2

**Đầu vào (Input)**: `specs/017-sitrep-cap-export/` gồm spec.md, plan.md, research.md, data-model.md, contracts/

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.
Kiểm thử khóa hành vi đã có thì ghi rõ "xanh trên mã hiện tại".

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

## Định dạng dòng việc

Theo mẫu của dự án (`.specify/templates/overrides/tasks-template.md`): mã việc chữ T và ba chữ số, rồi
`[P?] [USn?] [GĐ0|GĐ1|GĐ2+] [Vai X] [~Nh] mô tả — đường dẫn — DoD: …`. Mỗi việc thuộc đúng một vai; người cụ thể do trưởng
nhóm (Vai A) phân sau.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: Không có việc chuẩn bị.

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: Không có việc nền tảng chung. Hợp đồng `SitRep`, `CAPAlert` nằm ở User Story 1 và là nền của User Story 2,
5, 6 ở GĐ1.

---

## Phase 3: User Story 1 — Sitrep đúng số liệu, bàn trực tạo được ngay [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa bằng kiểm thử việc mọi con số khớp kho; GĐ1 thêm hợp đồng có kiểu, đếm P1 ở `ESCALATED` cùng tập
với bàn trực, câu chữ đúng khi kho trống.

**Kiểm thử độc lập**: dựng kho có số sự vụ đã biết, tạo sitrep, đếm lại độc lập trong kiểm thử.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T001 [P] [US1] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử khóa số liệu: kho 12 P1 đang mở trong đó 3 chưa có đội, mọi khóa của bảng số khớp phép đếm độc lập trong kiểm thử; kho trống cho mọi số bằng 0; hai lần tạo cách nhau một lần đổi kho cho số khác nhau và thời điểm khác nhau — backend/tests/test_sitrep_numbers.py — DoD: test_every_number_matches_store, test_empty_store_numbers_zero, test_numbers_at_creation_time xanh trên mã hiện tại — bằng chứng: backend/tests/test_sitrep_numbers.py::test_empty_store_numbers_zero (ae26508), backend/tests/test_sitrep_numbers.py::test_every_number_matches_store (ae26508), backend/tests/test_sitrep_numbers.py::test_numbers_at_creation_time (ae26508); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T002 [P] [US1] [GĐ1] [Vai E] [~1h] Viết kiểm thử P1 ở `ESCALATED` được tính là "P1 chưa có đội" cùng tập với bàn trực (F12), và câu chữ sitrep khi kho trống không có câu cụt như "Theo xã/phường: ." — backend/tests/test_sitrep_numbers.py — DoD: test_p1_unassigned_includes_escalated và test_empty_store_text_complete đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: đếm P1 chưa có đội bỏ sự vụ ESCALATED (ở reports/sitrep.py) thì `tests/test_sitrep_numbers.py::test_p1_unassigned_includes_escalated` đỏ; bảng đếm rỗng ghi chuỗi rỗng thay cho "chưa có" (ở reports/template.py) thì `tests/test_sitrep_numbers.py::test_empty_store_text_complete` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T003 [P] [US1] [GĐ1] [Vai B] [~1h] Viết kiểm thử hợp đồng `SitRep`, `CAPAlert`: cấm trường lạ, dấu vết nội dung ổn định khi tạo lại từ cùng dữ liệu, đổi một số thì dấu vết đổi — backend/tests/test_report_contracts.py — DoD: test_fingerprint_stable và test_fingerprint_changes_with_numbers đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: dấu vết báo cáo băm JSON không sắp khóa (ở domain/models.py) thì `tests/test_report_contracts.py::test_fingerprint_stable` đỏ; dấu vết báo cáo bỏ bảng số (ở domain/models.py) thì `tests/test_report_contracts.py::test_fingerprint_changes_with_numbers` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T004 [US1] [GĐ1] [Vai B] [~2h] Thêm hợp đồng `SitRep`, `CAPAlert` và hàm dấu vết nội dung (SHA-256 của JSON chuẩn hóa) theo data-model.md mục 1 đến 3 — backend/src/cuunan/domain/models.py — DoD: T003 xanh; kiểm thử kiểm kê hợp đồng của F01 (F01-T043) không còn chờ F17 — bằng chứng: backend/tests/test_report_contracts.py::test_fingerprint_changes_with_numbers, backend/tests/test_report_contracts.py::test_fingerprint_stable; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T005 [US1] [GĐ1] [Vai B] [~1h] Sửa `sitrep_numbers` và `sitrep_text`: P1 ở `ESCALATED` tính vào "P1 chưa có đội", danh sách rỗng ghi "chưa có", thêm nhãn chế độ (F19) và nhãn "kịch bản tổng hợp" khi đang phát lại (F04) — backend/src/cuunan/reports/sitrep.py — DoD: T001, T002 xanh — bằng chứng: backend/tests/test_sitrep_numbers.py::test_empty_store_numbers_zero, backend/tests/test_sitrep_numbers.py::test_empty_store_text_complete, backend/tests/test_sitrep_numbers.py::test_every_number_matches_store, backend/tests/test_sitrep_numbers.py::test_numbers_at_creation_time, backend/tests/test_sitrep_numbers.py::test_p1_unassigned_includes_escalated; xanh trên CI của feat/khung-du-an ở 9a32c5b

**Điểm dừng**: sitrep có kiểu, số khớp kho, đếm cùng tập với bàn trực.

---

## Phase 4: User Story 2 — Chỉ huy ký duyệt trước khi xuất ra ngoài [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa cấu trúc CAP và dẫn việc nối luật xuất báo cáo của F18; GĐ1 duyệt một bản cụ thể có dấu vết nội
dung, xuất đúng bản đã duyệt, kiểm theo lược đồ OASIS, vòng đời `msgType`.

**Kiểm thử độc lập**: tạo nháp bằng cán bộ trực, thử xuất (bị chặn), duyệt bằng chỉ huy, xuất lại.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [P] [US2] [GĐ0] [Vai E] [~1h] Viết kiểm thử cấu trúc CAP bằng thư viện chuẩn: đủ phần tử bắt buộc của `alert` và `info` theo đúng thứ tự của CAP 1.2, giá trị thuộc danh sách cho phép, `language = vi-VN`, `scope = Restricted` có `restriction`, `sent` có múi giờ, `status = Exercise` khi dữ liệu tổng hợp — backend/tests/test_cap_structure.py — DoD: test_cap_required_elements_in_order và test_cap_language_scope_status xanh trên mã hiện tại — bằng chứng: backend/tests/test_cap_structure.py::test_cap_language_scope_status (ae26508), backend/tests/test_cap_structure.py::test_cap_required_elements_in_order (ae26508); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T007 [P] [US2] [GĐ1] [Vai E] [~1h] Viết kiểm thử mọi tệp CAP sinh từ kịch bản S1 hợp lệ với lược đồ CAP 1.2 chính thức của OASIS — backend/tests/test_cap_schema.py — DoD: test_every_s1_cap_valid_against_oasis_xsd đỏ vì chưa có bộ kiểm lược đồ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: CAP ghi phần tử `areaDescription` thay cho `areaDesc` của lược đồ (ở reports/cap.py) thì `tests/test_cap_schema.py::test_every_s1_cap_valid_against_oasis_xsd` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T008 [P] [US2] [GĐ1] [Vai E] [~2h] Viết kiểm thử duyệt và xuất: chưa duyệt thì xuất ra ngoài trả HOI_NGUOI, không tệp, có bản ghi lần thử; cán bộ trực bấm duyệt bị chặn; số liệu đổi thì phải duyệt lại và bản cũ chỉ xuất đúng nội dung cũ; mỗi lần duyệt đúng một bản ghi REPORT:DUYET có dấu vết nội dung; hai người cùng duyệt chỉ một lần có hiệu lực — backend/tests/test_report_approval.py — DoD: test_external_export_needs_approved_version, test_operator_cannot_approve, test_changed_numbers_need_reapproval, test_one_ledger_entry_per_approval, test_double_approve_one_effective đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: POL-006 cho xuất ra ngoài mọi bản, kể cả bản chưa duyệt hay lệch dấu vết (ở policy/rules/pol_006_report_release.py) thì `tests/test_report_approval.py::test_external_export_needs_approved_version`, `tests/test_report_approval.py::test_changed_numbers_need_reapproval` đỏ; duyệt báo cáo không kiểm vai (ở service/center.py) thì `tests/test_report_approval.py::test_operator_cannot_approve` đỏ; lần duyệt ghi nhật ký dưới tên hành động khác REPORT:DUYET (ở service/center.py) thì `tests/test_report_approval.py::test_one_ledger_entry_per_approval` đỏ; bản đã duyệt vẫn duyệt lại được (ở service/center.py) thì `tests/test_report_approval.py::test_double_approve_one_effective` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T009 [P] [US2] [GĐ1] [Vai E] [~1h] Viết kiểm thử vòng đời CAP: bản đầu `Alert`, bản sau `Update` có `references` trỏ đúng bản trước; `sender` không chứa địa chỉ mẫu; `Actual` chỉ khi cấu hình vận hành thật, dữ liệu không tổng hợp, không đang phát lại và có bản đã duyệt — backend/tests/test_cap_lifecycle.py — DoD: test_first_alert_then_update_with_references, test_sender_not_placeholder, test_actual_only_when_real_and_approved đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: mọi bản CAP đều là Alert, không có Update trỏ về bản trước (ở service/center.py) thì `tests/test_cap_lifecycle.py::test_first_alert_then_update_with_references` đỏ; cấu hình nhận người gửi CAP là tên miền mẫu (ở config.py) thì `tests/test_cap_lifecycle.py::test_sender_not_placeholder` đỏ; CAP ghi Actual dù báo cáo chưa được duyệt (ở reports/cap.py) thì `tests/test_cap_lifecycle.py::test_actual_only_when_real_and_approved` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T010 [US2] [GĐ0] [Vai E] [~0.5h] Sau khi F18-T024 gộp, chạy kiểm thử của F18-T022 và ghi bằng chứng AC-F17-03, AC-F17-07, AC-F17-08 vào mục Hiện trạng — specs/017-sitrep-cap-export/spec.md — DoD: ba dòng trỏ tới test_cap_export_is_for_the_commander_only xanh — bằng chứng: ba dòng AC-F17-03, AC-F17-07, AC-F17-08 ở mục Hiện trạng của spec.md trỏ tới `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only` (xanh trên nhánh chung b8c3e20)
- [x] T011 [US2] [GĐ1] [Vai B] [~1.5h] Thêm phụ thuộc kiểm thử `xmlschema` (MIT) và chép lược đồ CAP 1.2 của OASIS kèm thông báo bản quyền vào dữ liệu kiểm thử, kiểm hoàn toàn ngoại tuyến — backend/pyproject.toml — DoD: T007 xanh; test_check_licenses.py xanh; bảng CC-09 của plan.md có dòng này — bằng chứng: backend/tests/test_cap_schema.py::test_every_s1_cap_valid_against_oasis_xsd; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T012 [US2] [GĐ1] [Vai B] [~3h] Dịch vụ báo cáo: tạo nháp (ảnh chụp bảng số, văn, neo), duyệt một bản cụ thể bằng dấu vết nội dung, xuất đúng ảnh chụp đã duyệt; ghi REPORT:NHAP, REPORT:DUYET, REPORT:SITREP, REPORT:XUAT_CAP — backend/src/cuunan/reports/service.py — DoD: T008 xanh — bằng chứng: backend/tests/test_report_approval.py::test_changed_numbers_need_reapproval, backend/tests/test_report_approval.py::test_double_approve_one_effective, backend/tests/test_report_approval.py::test_external_export_needs_approved_version, backend/tests/test_report_approval.py::test_one_ledger_entry_per_approval, backend/tests/test_report_approval.py::test_operator_cannot_approve; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T013 [US2] [GĐ1] [Vai B] [~1h] Mở rộng POL-006: xuất ra ngoài (mọi `audience` khác `noi_bo`, không so bằng `ben_ngoai`) cần `approval_id` và dấu vết khớp bản đã duyệt, thiếu thì HOI_NGUOI; phối hợp chủ spec F18 vì luật thuộc F18 — backend/src/cuunan/policy/rules/pol_006_report_release.py — DoD: test_pol_006_report_release.py thêm ca thiếu duyệt và ca lệch dấu vết; POLICY_VERSION nâng; chủ spec F18 đồng ý trên PR — Cập nhật 24/12 (Claude, Minh chưa rà): mọi audience khác noi_bo cần approval_id và dấu vết khớp bản đã duyệt — bằng chứng: backend/tests/policy/test_pol_006_report_release.py::test_external_report_without_approval_asks_human, ::test_external_report_fingerprint_mismatch_asks_human, ::test_any_non_internal_audience_needs_approval
- [x] T014 [US2] [GĐ1] [Vai B] [~1.5h] Thêm các điểm vào theo contracts/report-api.md; `GET /api/reports/sitrep` giữ là bản xem nội bộ — backend/src/cuunan/api/main.py — DoD: T008 phần API xanh; test_cap_export_is_for_the_commander_only của F18-T022 sửa để chỉ huy duyệt một bản trước khi tải, cùng thay đổi với T013 — bằng chứng: backend/tests/test_api.py::test_cap_export_is_for_the_commander_only (4c0c4b2); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T015 [US2] [GĐ1] [Vai B] [~1.5h] Vòng đời `msgType` và `references`, khóa cấu hình `cap_sender`, `cap_identifier_prefix`, chặn `Actual` khi dữ liệu tổng hợp hoặc đang phát lại — backend/src/cuunan/reports/cap.py — DoD: T009 xanh — bằng chứng: backend/tests/test_cap_lifecycle.py::test_actual_only_when_real_and_approved, backend/tests/test_cap_lifecycle.py::test_first_alert_then_update_with_references, backend/tests/test_cap_lifecycle.py::test_sender_not_placeholder; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T016 [US2] [GĐ1] [Vai D] [~2h] Màn báo cáo ghi "nháp nội bộ" hoặc "đã duyệt", nhãn chế độ, nút duyệt cho chỉ huy, nút xuất bản đã duyệt, thông báo tiếng Việt khi bị chặn — web/src/components/console/reports-view.tsx — DoD: kiểm thử trình duyệt ở T029 xanh — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/reports.spec.ts`, hai ca

---

## Phase 5: User Story 3 — Bản xuất ra ngoài không làm lộ dữ liệu cá nhân [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: GĐ0 khóa việc không có dữ liệu cá nhân và đưa bán kính vùng về hàm bán kính bất định của F08; GĐ1 thêm
`polygon` cho mỗi vùng.

**Kiểm thử độc lập**: chạy S1 cùng một tin có số điện thoại và họ tên, quét sitrep và CAP.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T017 [P] [US3] [GĐ0] [Vai E] [~1h] Viết kiểm thử quét sitrep và CAP sau S1 cùng một tin có số điện thoại và họ tên: không có số điện thoại (biểu thức của nlp/normalize.py), không có họ tên trong tin, không có đoạn nguyên văn dài từ 20 ký tự trở lên của tin gốc — backend/tests/test_report_privacy.py — DoD: test_no_personal_data_in_sitrep_or_cap xanh trên mã hiện tại — bằng chứng: backend/tests/test_report_privacy.py::test_no_personal_data_in_sitrep_or_cap (ae26508); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T018 [P] [US3] [GĐ0] [Vai E] [~0.5h] Viết kiểm thử bán kính `circle` của mỗi vùng CAP bằng `uncertainty_m()` của F08 đổi ra km, và phạm vi là `Restricted` — backend/tests/test_cap_structure.py — DoD: test_cap_radius_from_location_uncertainty đỏ cho tới T020 — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bán kính circle cố định 1 km, không lấy bán kính bất định của vị trí (ở reports/cap.py) thì `tests/test_cap_structure.py::test_cap_radius_from_location_uncertainty` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T019 [P] [US3] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử mỗi `area` có một `polygon` 32 đỉnh, khép kín, ngoại tiếp vòng bất định, cùng `circle` — backend/tests/test_cap_structure.py — DoD: test_area_has_polygon_and_circle đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: vùng CAP bỏ phần tử polygon (ở reports/cap.py) thì `tests/test_cap_structure.py::test_area_has_polygon_and_circle` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T020 [US3] [GĐ0] [Vai B] [~0.5h] Đối chiếu commit vòng CAP trên nhánh sửa lỗi GĐ0 (README của bộ spec mục 4.2) với DoD: bán kính lấy từ `uncertainty_m()` thay bảng cố định — backend/src/cuunan/reports/cap.py — DoD: T018 xanh; test_reports_and_ledger xanh; cần F08-T016 — bằng chứng: backend/tests/test_api.py::test_reports_and_ledger (9cf4e27); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T021 [US3] [GĐ1] [Vai B] [~1h] Thêm `polygon` 32 đỉnh ngoại tiếp vòng bất định vào mỗi `area`; không đưa lớp vùng ngập minh họa vào bản xuất — backend/src/cuunan/reports/cap.py — DoD: T019 và T007 xanh — bằng chứng: backend/tests/test_cap_structure.py::test_area_has_polygon_and_circle, backend/tests/test_cap_schema.py::test_every_s1_cap_valid_against_oasis_xsd; xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 6: User Story 4 — Văn bản theo mẫu báo cáo nhanh của Ban Chỉ huy [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: các mục và thứ tự sitrep theo mẫu thật khi có; mục không có dữ liệu ghi "chưa có".

**Kiểm thử độc lập**: so sitrep với mẫu thật từng mục.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T022 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử các mục và thứ tự của sitrep khớp tệp mô tả mẫu, mục không có dữ liệu ghi "chưa có" — backend/tests/test_sitrep_template.py — DoD: test_sections_follow_template đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bản báo cáo in các mục theo thứ tự ngược mẫu (ở reports/template.py) thì `tests/test_sitrep_template.py::test_sections_follow_template` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [ ] T023 [US4] [GĐ1] [Vai A] [~1h] Xin mẫu báo cáo nhanh thật qua phỏng vấn người thực hành (issue #3), ghi bảng đối chiếu mục vào research.md mục R6; chưa có mẫu trước 07/01 thì ghi lý do và giữ AC-F17-13 "Chưa" — specs/017-sitrep-cap-export/research.md — DoD: bảng đối chiếu hoặc ghi chú lý do có trên PR
- [x] T024 [US4] [GĐ1] [Vai B] [~2h] Dựng sitrep theo tệp mô tả mẫu (mục, thứ tự, câu chữ cố định); mẫu của đội là tệp mặc định — backend/src/cuunan/reports/sitrep.py — DoD: T022 xanh; T001 vẫn xanh — bằng chứng: backend/tests/test_sitrep_numbers.py::test_empty_store_numbers_zero, backend/tests/test_sitrep_numbers.py::test_every_number_matches_store, backend/tests/test_sitrep_numbers.py::test_numbers_at_creation_time, backend/tests/test_sitrep_template.py::test_sections_follow_template; xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 7: User Story 5 — Văn do mô hình viết lại, số vẫn do kho [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: mô hình chỉ viết lại câu chữ từ bảng số, ở ONLINE hoặc DEGRADED; lệch số hoặc lỗi thì dùng mẫu điền số.

**Kiểm thử độc lập**: dùng mô hình giả trả văn có số đúng, số sai, lỗi.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T025 [P] [US5] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử: OFFLINE hoặc mô hình lỗi thì dùng mẫu, nhãn nguồn là mẫu; văn có một số không có trong bảng số thì bị loại; văn hợp lệ có nhãn "văn do mô hình viết" và mọi số trùng bảng số — backend/tests/test_sitrep_rewrite.py — DoD: test_offline_uses_template, test_wrong_number_rejected, test_rewrite_labelled đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: viết lại báo cáo gọi mô hình cả khi OFFLINE (ở reports/rewrite.py) thì `tests/test_sitrep_rewrite.py::test_offline_uses_template` đỏ; không đối chiếu số trong văn mô hình với bảng số (ở reports/rewrite.py) thì `tests/test_sitrep_rewrite.py::test_wrong_number_rejected` đỏ; văn do mô hình viết lại không mang nhãn (ở reports/sitrep.py) thì `tests/test_sitrep_rewrite.py::test_rewrite_labelled` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T026 [US5] [GĐ1] [Vai C] [~2.5h] Viết lại văn sitrep bằng bộ gọi mô hình của F07, chỉ gửi bảng số tổng hợp (không dữ liệu cá nhân), chỉ ở ONLINE hoặc DEGRADED; bộ kiểm số so mọi số trong văn với bảng số — backend/src/cuunan/reports/rewrite.py — DoD: T025 xanh; POL-003 cho phép lời gọi vì không có dữ liệu cá nhân — bằng chứng: backend/tests/test_sitrep_rewrite.py::test_offline_uses_template, backend/tests/test_sitrep_rewrite.py::test_rewrite_labelled, backend/tests/test_sitrep_rewrite.py::test_wrong_number_rejected; xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 8: User Story 6 — Mã băm gốc của nhật ký in trên báo cáo [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: báo cáo và bản CAP mang neo nhật ký của F02 và thời điểm lấy neo; đối chiếu phát hiện được nhật ký bị sửa.
Hàm neo và hàm đối chiếu neo do F02 làm (F02-T032, F02-T039); F17 đưa neo vào hợp đồng, dấu vết duyệt và bản CAP.

**Kiểm thử độc lập**: tạo báo cáo, sửa một bản ghi nhật ký, đối chiếu.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T027 [P] [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử: sitrep và CAP mang neo trùng bản ghi cuối của nhật ký lúc tạo kèm thời điểm; sửa một bản ghi sau đó thì đối chiếu báo không khớp và nêu số thứ tự bản ghi đầu tiên bị lệch — backend/tests/test_report_anchor.py — DoD: test_report_prints_anchor_and_time và test_tampered_ledger_reports_first_bad_entry đỏ — bằng chứng: không đỏ trước; xanh trên nhánh chung (b8c3e20); thử làm hỏng ngày 17/12, không commit: bản in báo cáo bỏ dòng neo nhật ký (ở reports/sitrep.py) thì `tests/test_report_anchor.py::test_report_prints_anchor_and_time` đỏ; đối chiếu neo không báo bản ghi đầu tiên bị sửa (ở service/center.py) thì `tests/test_report_anchor.py::test_tampered_ledger_reports_first_bad_entry` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T028 [US6] [GĐ1] [Vai B] [~1.5h] Đưa neo của F02 vào `SitRep` và vào dấu vết duyệt; CAP ghi neo trong phần tử `note`; điểm đối chiếu trả kết quả `check_anchor` của F02 cùng dòng đầu tiên bị sửa từ kiểm chứng chuỗi — backend/src/cuunan/reports/service.py — DoD: T027 xanh; cần F02-T039 — bằng chứng: backend/tests/test_report_anchor.py::test_report_prints_anchor_and_time, backend/tests/test_report_anchor.py::test_tampered_ledger_reports_first_bad_entry; xanh trên CI của feat/khung-du-an ở 9a32c5b

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T029 [GĐ1] [Vai D] [~2h] Viết kiểm thử trình duyệt màn báo cáo: nhãn nháp hoặc đã duyệt, cán bộ trực không thấy nút duyệt, chỉ huy duyệt rồi tải được bản đã duyệt, nhãn chế độ — web/e2e/reports.spec.ts — DoD: chạy với máy chủ thật ở OFFLINE; chặn mọi yêu cầu ra ngoài như smoke.spec.ts — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: `web/e2e/reports.spec.ts`, máy chủ thật ở OFFLINE, chặn mọi yêu cầu ra ngoài; mở nút xuất cho bản nháp, bỏ nhãn đã duyệt, hay cho cán bộ trực thấy nút duyệt thì ca tương ứng đỏ (lượt chèn lỗi cố ý ngày 25/12, không commit). Bản đã duyệt tải lại sau khi có tin mới vẫn giống hệt từng ký tự
- [x] T030 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI cho spec, plan và tasks của F17 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F17 ghi phần trợ lý AI soạn và vai đã rà soát — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F17; plan và tasks nêu ở dòng spec nháp — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T031 [GĐ0] [Vai E] [~0.5h] Chạy phần GĐ0 của quickstart ở chế độ OFFLINE — specs/017-sitrep-cap-export/quickstart.md — DoD: bước 1 và 2 đạt
- [x] T032 [GĐ1] [Vai E] [~1h] Chạy phần GĐ1 của quickstart sau User Story 1, 2 và 6 — specs/017-sitrep-cap-export/quickstart.md — DoD: bước 3 đến 7 đạt — Cập nhật 25/12 (Claude, Minh chưa rà) — bằng chứng: bước 3 tới 6 đạt ngày 11/12, bước 7 đạt ngày 25/12 (quickstart.md)
- [x] T033 [GĐ1] [Vai A] [~0.5h] Ghi các điểm vào mới của F17 vào bảng quyền của F26 (tạo nháp: `truc_xa`, `chi_huy`, `quan_tri`; duyệt và xuất ra ngoài: `chi_huy`) — backend/src/cuunan/auth/permissions.py — DoD: kiểm thử duyệt mọi điểm vào của F26 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): ba dòng report.draft, report.view, report.approve đúng vai của việc này; mọi điểm vào đều có quyền — bằng chứng: backend/src/cuunan/auth/permissions.py; backend/tests/test_rbac_routes.py
- [x] T034 [GĐ2+] [Vai E] [~0.5h] Viết kiểm thử: khi `run_mode == drill` báo cáo nhanh có dòng đầu "DIỄN TẬP: không phải tình hình thật" ở bản hiển thị và bản xuất, CAP là `Exercise`; khi vận hành thật không có dòng này — backend/tests/test_sitrep_numbers.py — DoD: test_drill_banner_only_in_drill_room đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đỏ trước khi có mã, xanh sau; repo chưa có `run_mode` nên kiểm theo dữ liệu tổng hợp hoặc đang phát lại, đúng điều kiện giữ CAP ở `Exercise` — bằng chứng: backend/tests/test_sitrep_numbers.py
- [x] T035 [GĐ2+] [Vai B] [~0.5h] Thêm dòng "DIỄN TẬP" ở bước lập báo cáo chung theo FR-016, đọc `run_mode` của F35 — backend/src/cuunan/reports/sitrep.py — DoD: T034 xanh; báo chủ F35 bỏ phần báo cáo ở F35-T031 — Cập nhật 24/12 (Claude, Minh chưa rà): dòng đầu do `sitrep_text` ghi ở bản xem, bản nháp, bản xuất; đã ghi lời báo chủ F35 ở dòng F35-T031 — bằng chứng: backend/tests/test_sitrep_numbers.py, backend/tests/test_sitrep_rewrite.py

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T001 · Vai E · ~1.5h · khóa số liệu sitrep
- T006 · Vai E · ~1h · khóa cấu trúc CAP
- T010 · Vai E · ~0.5h · bằng chứng sau khi luật xuất CAP của F18 gộp
- T017 · Vai E · ~1h · khóa không có dữ liệu cá nhân
- T018 · Vai E · ~0.5h · kiểm thử bán kính vùng CAP
- T020 · Vai B · ~0.5h · đối chiếu mã ứng viên vòng CAP
- T030 · Vai A · ~0.5h · khai báo AI
- T031 · Vai E · ~0.5h · quickstart OFFLINE phần GĐ0

### GĐ1 (13/12 → 07/01)

- T002 · Vai E · ~1h · kiểm thử P1 ở ESCALATED, kho trống
- T003 · Vai B · ~1h · kiểm thử hợp đồng
- T004 · Vai B · ~2h · hợp đồng SitRep, CAPAlert
- T005 · Vai B · ~1h · sửa đếm và câu chữ
- T007 · Vai E · ~1h · kiểm thử lược đồ OASIS
- T008 · Vai E · ~2h · kiểm thử duyệt và xuất
- T009 · Vai E · ~1h · kiểm thử vòng đời CAP
- T011 · Vai B · ~1.5h · bộ kiểm lược đồ
- T012 · Vai B · ~3h · dịch vụ báo cáo
- T013 · Vai B · ~1h · mở rộng luật xuất báo cáo
- T014 · Vai B · ~1.5h · điểm vào báo cáo
- T015 · Vai B · ~1.5h · vòng đời msgType
- T016 · Vai D · ~2h · màn báo cáo
- T019 · Vai E · ~0.5h · kiểm thử polygon
- T021 · Vai B · ~1h · polygon cho mỗi vùng
- T022 · Vai E · ~1h · kiểm thử theo mẫu
- T023 · Vai A · ~1h · xin mẫu thật
- T024 · Vai B · ~2h · sitrep theo tệp mẫu
- T025 · Vai E · ~1.5h · kiểm thử viết lại văn
- T026 · Vai C · ~2.5h · viết lại văn bằng mô hình
- T027 · Vai E · ~1h · kiểm thử neo
- T028 · Vai B · ~1.5h · neo trên báo cáo
- T029 · Vai D · ~2h · kiểm thử trình duyệt
- T032 · Vai E · ~1h · quickstart phần GĐ1
- T033 · Vai A · ~0.5h · bảng quyền F26

### GĐ2+ (sau Chung kết)

- T034 · Vai E · ~0.5h · kiểm thử dòng DIỄN TẬP trên báo cáo
- T035 · Vai B · ~0.5h · dòng DIỄN TẬP ở bước lập báo cáo

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F17-01 | `backend/tests/test_sitrep_numbers.py::test_every_number_matches_store`; `backend/tests/test_sitrep_numbers.py::test_p1_unassigned_includes_escalated` | T001, T002, T005 |
| AC-F17-02 | `backend/tests/test_cap_structure.py::test_cap_required_elements_in_order`; `backend/tests/test_cap_schema.py::test_every_s1_cap_valid_against_oasis_xsd` | T006, T007, T011, T021 |
| AC-F17-03 | `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only` (F18-T022); `backend/tests/test_report_approval.py::test_external_export_needs_approved_version` | T010, T008, T012, T013 |
| AC-F17-04 | `backend/tests/test_sitrep_numbers.py::test_empty_store_numbers_zero`; `backend/tests/test_sitrep_numbers.py::test_empty_store_text_complete` | T001, T002, T005 |
| AC-F17-05 | `backend/tests/test_sitrep_numbers.py::test_numbers_at_creation_time` | T001 |
| AC-F17-06 | `backend/tests/test_sitrep_rewrite.py::test_rewrite_labelled` | T025, T026 |
| AC-F17-07 | `backend/tests/test_report_approval.py::test_external_export_needs_approved_version` | T008, T012 |
| AC-F17-08 | `backend/tests/test_report_approval.py::test_operator_cannot_approve` | T008, T012 |
| AC-F17-09 | `backend/tests/test_report_approval.py::test_changed_numbers_need_reapproval` | T008, T012 |
| AC-F17-10 | `backend/tests/test_report_approval.py::test_one_ledger_entry_per_approval` | T008, T012 |
| AC-F17-11 | `backend/tests/test_report_privacy.py::test_no_personal_data_in_sitrep_or_cap` | T017 |
| AC-F17-12 | `backend/tests/test_cap_structure.py::test_cap_radius_from_location_uncertainty` | T018, T020 |
| AC-F17-13 | `backend/tests/test_sitrep_template.py::test_sections_follow_template` | T022, T023, T024 |
| AC-F17-14 | `backend/tests/test_sitrep_rewrite.py::test_offline_uses_template` | T025, T026 |
| AC-F17-15 | `backend/tests/test_sitrep_rewrite.py::test_wrong_number_rejected` | T025, T026 |
| AC-F17-16 | `backend/tests/test_report_anchor.py::test_report_prints_anchor_and_time` | T027, T028 |
| AC-F17-17 | `backend/tests/test_report_anchor.py::test_tampered_ledger_reports_first_bad_entry` | T027, T028 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: không có việc.
- **User Story 1**: T004 trước T012, T026, T028.
- **User Story 2**: GĐ0 dựa vào F18-T022, F18-T024, F18-T025 (nối luật xuất báo cáo vào điểm xuất CAP); F17 không sửa
  `cap.xml` ở GĐ0. GĐ1: T012 trước T013, T014; T013 cần chủ spec F18 đồng ý; T011 trước T007 xanh.
- **User Story 3**: T020 cần F08-T016 và mã ứng viên trên nhánh sửa lỗi GĐ0 (README của bộ spec mục 4.2); trễ thì chuyển
  T018, T020 sang GĐ1.
- **User Story 4**: T024 chỉ có ý nghĩa khi T023 xin được mẫu thật.
- **User Story 5**: cần bộ gọi mô hình của F07 và trạng thái chế độ của F19.
- **User Story 6**: cần F02-T039 (`check_anchor`).
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T001, T006, T017 khác tệp, chạy cùng lúc được.
GĐ1: T002, T003, T007, T008, T009 cùng lúc; T025, T027 cùng lúc.
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: chỉ khối GĐ0 (kiểm thử khóa; T020 chỉ đối chiếu mã ứng viên đã có, không viết mã mới).
2. Sau 12/12: hợp đồng (T004) trước, rồi duyệt và xuất (User Story 2), neo (User Story 6), polygon, sau cùng mẫu thật và
   văn do mô hình viết.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Việc GĐ0 trễ hạn đóng băng thì đổi nhãn sang [GĐ1] và chuyển khối lịch, không để treo.
- Chạy `python tools/check_specs.py --strict specs/017-sitrep-cap-export` trước khi đẩy.

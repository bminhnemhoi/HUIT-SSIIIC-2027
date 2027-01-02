---
description: "Danh sách việc của F22 — Lớp dự báo nguy cơ theo xã"
---

# Tasks: F22 — Lớp dự báo nguy cơ theo xã

**Đầu vào (Input)**: `specs/022-commune-risk-layer/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC. Kiểm thử ghi "(đỏ)" phải
đỏ trên mã hiện tại trước khi cài đặt; kiểm thử ghi "(khóa hành vi)" là cho hành vi đã đúng trong mã, xanh ngay, và
giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt".
Ở commit f79e2cc chưa có mã nào của F22 nên không có việc `[x]`.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi dữ liệu trong kiểm thử là tổng hợp; số liên lạc chỉ dạng 0900000xxx.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt có làm lớp minh họa cho buổi demo hay không, trước khi ai bỏ giờ vào bản đồ.

- [x] T001 [GĐ0] [Vai A] [~0.5h] Chốt cổng phạm vi GĐ0 lúc 12:00 ngày 11/12: xem khối bản đồ GĐ0 của F12 (nền ngoại tuyến, móc kiểm thử, khóa khung nhìn, gom cụm, vòng bất định) đã xong chưa; xong thì giao T004 tới T009, chưa xong thì đổi nhãn User Story 1, T004 tới T009 và T027 sang GĐ1; khi cắt, T002 và T003 cũng chuyển sang tuần 1 của GĐ1 trừ khi Vai B đã xong phần sửa ba lỗi an toàn và còn giờ, vì không gì ở GĐ0 dùng tới hợp đồng này — specs/022-commune-risk-layer/research.md — DoD: dòng "Quyết định của Vai A" ở R-01 có giờ, kết luận và vai quyết; nếu cắt thì spec.md và tasks.md đã đổi nhãn và bộ kiểm --strict vẫn 0 lỗi — Cập nhật 23/12 (Claude, Minh chưa rà): Vai A cắt User Story 1 khỏi demo 12/12, ghi bù ngày 23/12; nhãn đã đổi ở spec.md và tasks.md — bằng chứng: research.md R-01

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng lớp nguy cơ dùng chung cho cả bốn story. Làm ở GĐ0 kể cả khi User Story 1 bị cắt, vì nhỏ và không
chạm bản đồ. Phối hợp với chủ F01 (người giữ `models.py`) trước khi gộp.

- [x] T002 [GĐ0] [Vai E] [~1h] Viết kiểm thử hợp đồng (đỏ): test_snapshot_rejects_score_outside_unit_interval (điểm 1,4), test_snapshot_rejects_commune_outside_province (mã xã không có trong bảng đơn vị hành chính của tỉnh hoạt động), test_snapshot_requires_version_and_data_time (thiếu phiên bản, thời điểm không múi giờ, valid_from sau valid_to) — backend/tests/test_commune_risk.py (mới) — DoD: ba kiểm thử đỏ trên f79e2cc vì chưa có hợp đồng; chỉ dùng dữ liệu tổng hợp Cập nhật 16/12 (Minh): Vai B viết thay ở PR #127 (tests/test_commune_risk.py, đỏ ở 6adf72e); Luân (Vai E) đã rà 30/12. — bằng chứng: đỏ trước ở 6adf72e nhưng chỉ ở mức nạp (chưa có `geo/risk_layer.py`), nên vẫn thử làm hỏng; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: bộ nạp bỏ kiểm điểm trong [0, 1] (ở geo/risk_layer.py) thì `tests/test_commune_risk.py::test_snapshot_rejects_score_outside_unit_interval` đỏ; bộ nạp bỏ kiểm mã xã thuộc tỉnh hoạt động (ở geo/risk_layer.py) thì `tests/test_commune_risk.py::test_snapshot_rejects_commune_outside_province` đỏ; bộ nạp bỏ kiểm trường bắt buộc, và lời từ chối của lược đồ không nêu tên trường (ở geo/risk_layer.py) thì `tests/test_commune_risk.py::test_snapshot_requires_version_and_data_time` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T003 [GĐ0] [Vai B] [~1h] Thêm hợp đồng CommuneRiskEntry và CommuneRiskSnapshot theo data-model.md mục 1, 2, kế thừa Strict, dùng Score01, validator kiểu lớp và mã xã không trùng — backend/src/cuunan/domain/models.py — DoD: T002 xanh trừ phần kiểm tỉnh (làm ở T007); uv run pyright src 0 lỗi; không sửa hợp đồng nào đang có; backend/tests/test_models.py vẫn xanh Cập nhật 16/12 (Minh): làm ở PR #127; chờ chủ F01 duyệt hợp đồng. — Cập nhật 19/12 (Minh duyệt; Claude ghi) — bằng chứng: chủ F01 duyệt hợp đồng 19/12/2026; `backend/tests/test_commune_risk.py::test_snapshot_rejects_duplicate_codes_and_reversed_validity`, `backend/tests/test_commune_risk.py::test_snapshot_rejects_score_outside_unit_interval`

---

## Phase 3: User Story 1 — Lớp nguy cơ minh họa trên bản đồ khi mất mạng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: lớp tĩnh minh họa cho 11 xã của S1 hiện ở OFFLINE, nhãn `cached`, chú giải "minh họa", không ảnh hưởng xếp
mức. Cắt được theo T001.

**Kiểm thử độc lập**: `web/e2e/commune-risk.spec.ts` ở OFFLINE với mạng ngoài bị chặn; phát lại S1 có và không có tệp lớp.

### Kiểm thử (viết trước)

- [x] T004 [P] [US1] [GĐ1] [Vai E] [~1h] Viết kiểm thử backend (đỏ): test_static_layer_served_as_cached_illustration (điểm đọc trả 11 xã, kind minh_hoa, source_label cached, version, data_time), test_invalid_snapshot_is_rejected_not_crashing (tệp có điểm 1,4 thì status tu_choi, features rỗng, reason_vi có mã xã, các điểm đọc khác vẫn 200), test_static_layer_never_touches_triage (cùng bộ tin tổng hợp chạy hai lần có và không có tệp lớp: U, category, sáu tiêu chí, số bản ghi nhật ký giống hệt) — backend/tests/test_commune_risk.py — DoD: ba kiểm thử đỏ trên f79e2cc; dùng fixture client, center, data_dir của conftest.py, ghi tệp lớp vào data_dir/reference Cập nhật 16/12 (Minh): Vai B viết thay ở PR #127; Luân (Vai E) đã rà 30/12. — Cập nhật 23/12 (Claude, Minh chưa rà): hai kiểm thử đầu đỏ trước ở `6adf72e`. Kiểm thử thứ ba viết sau mã nên không đỏ trước; cho lớp minh họa được chấm, hoặc được ghi nhật ký, thì đỏ — bằng chứng: `backend/tests/test_commune_risk.py::test_static_layer_served_as_cached_illustration`; `backend/tests/test_commune_risk.py::test_invalid_snapshot_is_rejected_not_crashing`; `backend/tests/test_commune_risk.py::test_static_layer_never_touches_triage`
- [x] T005 [P] [US1] [GĐ1] [Vai E] [~1h] Viết kiểm thử trình duyệt (đỏ): ở OFFLINE mở bàn trực, đọc bản đồ qua móc kiểm thử của F12, thấy nguồn và lớp nguy cơ nằm trước lớp sự vụ đầu tiên (hiện là inc-points; sau T033, T034 của F12 là lớp cụm và vòng bất định), chú giải có chữ "minh họa" và "không phải dự báo", bấm Xã Hòa Thịnh thấy tên mới, tên cũ, phiên bản, thời điểm và cached, không có chữ "an toàn", bật tắt lớp không gửi yêu cầu ghi nào, 0 yêu cầu ra ngoài máy — web/e2e/commune-risk.spec.ts (mới) — DoD: dùng lại cách chặn mạng của web/e2e/smoke.spec.ts; bỏ qua có lý do khi API không chạy; đỏ trên f79e2cc — bằng chứng: `web/e2e/commune-risk.spec.ts` (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T006 [P] [US1] [GĐ1] [Vai E] [~1h] Tạo tệp lớp minh họa cho 11 xã của S1 từ tâm xã mới và tên cũ trong admin_aliases.csv, kind minh_hoa, nguồn "tổng hợp của đội", giấy phép CC-BY-4.0, câu ghi công "Dữ liệu tổng hợp cho demo, không phải dự báo", thời điểm và khoảng hiệu lực theo cửa sổ S1 — data/reference/commune_risk_static.json (mới) — DoD: tệp qua hợp đồng của T003; mức minh họa có ghi chú cách đặt trong research.md; không có số liên lạc hay tên người Cập nhật 16/12 (Minh): PR #127 thêm data/reference/commune_risk_static.json và data/tools/build_commune_risk_static.py (mức tổng hợp đặt tay); Luân (Vai E) đã rà 30/12. — Cập nhật 23/12 (Claude, Minh chưa rà): ghi chú cách đặt mức ở research.md R-01 — bằng chứng: `backend/tests/test_commune_risk.py::test_static_file_is_a_valid_illustration`
- [x] T007 [US1] [GĐ1] [Vai B] [~1h] Bộ nạp có kiểm (kiểm mã xã thuộc tỉnh hoạt động theo bảng đơn vị hành chính, tính content_hash, trả ok, tu_choi hoặc khong_co) và điểm đọc GET /api/reference/commune-risk theo contracts/commune-risk-api.md; không import gì từ triage — backend/src/cuunan/geo/risk_layer.py (mới), backend/src/cuunan/api/main.py — DoD: T002 và T004 xanh; backend/tests/test_api.py::test_flood_zones_and_clock vẫn xanh; uv run pyright src 0 lỗi; kiểm mã xã theo danh bạ địa danh của tỉnh hoạt động trong bộ giải tên (không chỉ 11 xã của admin_aliases.csv) — bằng chứng: làm ở PR #127. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T008 [US1] [GĐ1] [Vai D] [~2h] Lớp trên bản đồ: hook useCommuneRisk theo khuôn useFloodZones, nguồn và lớp vòng tròn tại tâm xã chèn trước lớp incidents, thang một sắc độ cam không có xanh lá, cửa sổ chi tiết dựng bằng textContent có tên mới, tên cũ, mức, phiên bản, thời điểm và nhãn cached — web/src/components/map/risk-layer.ts (mới), web/src/components/map/incident-map.tsx, web/src/lib/api/queries.ts, web/src/lib/api/types.ts — DoD: kiểu của điểm đọc viết tay ở types.ts theo khuôn FloodZoneProps vì điểm đọc trả GeoJSON thô, không có trong OpenAPI; phần hiển thị của T005 xanh; pnpm lint && pnpm typecheck && pnpm build qua; không có nhãn chữ trên bản đồ — bằng chứng: `web/e2e/commune-risk.spec.ts` ca "lop nguy co minh hoa" (máy chủ thật, 02/01/2027)
- [x] T009 [US1] [GĐ1] [Vai D] [~1h] Chú giải "Lớp nguy cơ minh họa · dữ liệu tổng hợp, không phải dự báo", nút bật tắt mặc định bật, dòng báo "Lớp nguy cơ không dùng được: lý do" khi status tu_choi; chuỗi tiếng Việt đặt ở vocab — web/src/components/map/incident-map.tsx, web/src/components/console/desk-view.tsx, web/src/lib/vocab.ts — DoD: T005 xanh toàn bộ; bật tắt lớp không gọi điểm đọc ghi nào — bằng chứng: `web/e2e/commune-risk.spec.ts` ca "lop nguy co minh hoa", "lop bi tu choi" (máy chủ thật, 02/01/2027)

**Điểm kiểm**: User Story 1 chạy được một mình ở OFFLINE; xếp mức không đổi.

---

## Phase 4: User Story 2 — Tính điểm nguy cơ theo xã từ dữ liệu lưu sẵn [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: công cụ tính sẵn p, e theo xã; hàm tính điểm với n đếm lúc chấm; bản ghi nạp lớp.

**Kiểm thử độc lập**: chạy công cụ trên bảng mưa của F10, kiểm tệp ra; khởi động với tệp đó, kiểm nhật ký.

### Kiểm thử (viết trước)

- [x] T010 [P] [US2] [GĐ1] [Vai E] [~2h] Viết kiểm thử (đỏ): test_every_s1_commune_scored_with_version_and_time, test_formula_clips_and_keeps_components (p 0,6, e 0,5, n 2 ra 0,9; n 3 ra thô 1,2, điểm 1,0, capped), test_uncovered_commune_is_no_data_not_zero, test_open_count_excludes_closed_and_reshare (bốn sự vụ ra n bằng 1), test_snapshot_load_writes_one_ledger_entry (một bản ghi RISK_SNAPSHOT_LOADED, verify đúng, khởi động lại thêm đúng một), test_p_kind_marked_approx_without_ensemble — backend/tests/test_commune_risk.py — DoD: sáu kiểm thử đỏ trước T013, T014 Cập nhật 16/12 (Minh): phần hàm (công thức, no_data, đếm n) Vai B viết thay ở PR #127; ca toàn S1 chờ lớp đã tính của T013. — Cập nhật 24/12 (Claude, Minh chưa rà): đủ sáu ca; mỗi ca đều đã thử bằng cách cố ý làm hỏng mã và đều đỏ — bằng chứng: `backend/tests/test_commune_risk.py::test_every_s1_commune_scored_with_version_and_time`, `backend/tests/test_commune_risk.py::test_formula_clips_and_keeps_components`, `backend/tests/test_commune_risk.py::test_uncovered_commune_is_no_data_not_zero`, `backend/tests/test_commune_risk.py::test_resolved_rejected_and_reshare_leave_one_open_case`, `backend/tests/test_commune_risk.py::test_snapshot_load_writes_one_ledger_entry`, `backend/tests/test_commune_risk.py::test_p_kind_marked_approx_without_ensemble`

### Cài đặt

- [x] T011 [US2] [GĐ1] [Vai A] [~1h] Dùng lại kết luận giấy phép của T029 trong specs/010-evidence-credibility/tasks.md (không kiểm lại), chép câu ghi công nguyên văn vào lớp; quyết câu hỏi mở về danh sách chờ của nguồn dự báo lũ — specs/022-commune-risk-layer/research.md — DoD: bảng R-09 dẫn tới dòng kết luận của F10, có câu ghi công và kết luận dùng hay không nguồn dự báo lũ — bằng chứng: `specs/022-commune-risk-layer/research.md` R-09; `docs/minh-bach/ghi-cong.md`
- [x] T012 [P] [US2] [GĐ1] [Vai E] [~1.5h] Bảng phơi nhiễm tổng hợp theo xã cho tỉnh hoạt động, cột commune_code, e, basis, synthetic bằng 1 — data/reference/commune_exposure_s1.csv (mới) — DoD: có dòng cho cả 11 xã của S1 trong admin_aliases.csv, mọi mã xã thuộc tỉnh hoạt động; e trong [0, 1]; mỗi dòng có basis; không dùng lớp ngập tổng hợp để đặt e — Cập nhật 24/12 (Claude, Minh chưa rà): 11 xã của S1, mức là giả định của đội, không dùng lớp ngập tổng hợp hay số tin của S1 — bằng chứng: `data/reference/commune_exposure_s1.csv`; `backend/tests/test_commune_risk.py::test_exposure_table_is_synthetic_and_covers_s1`
- [x] T013 [US2] [GĐ1] [Vai E] [~3h] Công cụ tính sẵn: đọc bảng mưa của F10 và bảng phơi nhiễm, tính p kiểu xap_xi theo R-04 (hoặc tap_du_bao khi nguồn có tập), đánh no_data cho xã thiếu dữ liệu, ghi tệp lớp kind da_tinh có version, source, license, attribution, data_time, valid_from, valid_to — data/tools/build_commune_risk.py (mới), data/reference/commune_risk_s1.json (mới) — DoD: chỉ thư viện chuẩn, không gọi mạng; tệp ra qua hợp đồng của T003; test_every_s1_commune_scored_with_version_and_time, test_uncovered_commune_is_no_data_not_zero, test_p_kind_marked_approx_without_ensemble xanh; chạy hai lần ra cùng băm — Cập nhật 24/12 (Claude, Minh chưa rà): công cụ chạy được với mưa dựng và nhận mưa thật cùng dạng tệp F10; tệp ra từ mưa dựng là `commune_risk_s1_tong_hop.json`, không tự nạp, còn `commune_risk_s1.json` chờ mưa thật (T029, T032 của F10) — bằng chứng: `data/tools/build_commune_risk.py`; `backend/tests/test_commune_risk.py::test_every_s1_commune_scored_with_version_and_time`, `backend/tests/test_commune_risk.py::test_uncovered_commune_in_built_layer_is_no_data`, `backend/tests/test_commune_risk.py::test_p_kind_marked_approx_without_ensemble`, `backend/tests/test_commune_risk.py::test_made_up_rain_never_lands_on_the_default_path`
- [x] T014 [US2] [GĐ1] [Vai B] [~2h] Hợp đồng CommuneRiskScore, hàm count_open và score_for theo contracts/commune-risk-function.md; bộ điều phối nạp lớp đã tính lúc khởi tạo và ghi một bản ghi RISK_SNAPSHOT_LOADED (hoặc RISK_SNAPSHOT_REJECTED), không chấm lại sự vụ nào — backend/src/cuunan/domain/models.py, backend/src/cuunan/triage/commune_risk.py (mới), backend/src/cuunan/service/center.py — DoD: test_formula_clips_and_keeps_components, test_open_count_excludes_closed_and_reshare, test_snapshot_load_writes_one_ledger_entry xanh; backend/tests/test_center_flow.py vẫn xanh Cập nhật 16/12 (Minh): làm ở PR #127; n đếm cả sự vụ đang chấm, ghi ở PR để Minh quyết — bằng chứng: backend/tests/test_commune_risk.py::test_formula_clips_and_keeps_components (6adf72e), backend/tests/test_commune_risk.py::test_open_count_excludes_closed_and_reshare (6adf72e), backend/tests/test_commune_risk.py::test_snapshot_load_writes_one_ledger_entry (6adf72e); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T015 [US2] [GĐ1] [Vai B] [~1h] Điểm đọc trả thêm p, p_kind, e, n đếm lúc gọi, raw, score, capped, band, in_validity với lớp đã tính; cấu hình commune_risk_file rơi về tệp minh họa khi thiếu; source_label luôn cached — backend/src/cuunan/api/main.py, backend/src/cuunan/config.py — DoD: test_static_layer_served_as_cached_illustration vẫn xanh; kiểu viết tay ở web/src/lib/api/types.ts đã thêm trường mới; uv run pyright src 0 lỗi — bằng chứng: làm ở PR #127. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

**Điểm kiểm**: mỗi xã của S1 có điểm hoặc "chưa có dữ liệu"; nhật ký có bản ghi nạp lớp.

---

## Phase 5: User Story 3 — Điểm xã nâng tiêu chí "nguy cơ xấu đi", không tự kích hoạt gì [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: R = max(R theo xu hướng nước, điểm xã) khi lớp hợp lệ và còn hạn; không gì khác đổi.

**Kiểm thử độc lập**: chấm cùng sự vụ ở cùng thời điểm với lớp khác nhau; phát lại S1 bật và tắt lớp.

### Kiểm thử (viết trước)

- [x] T016 [P] [US3] [GĐ1] [Vai C] [~2h] Viết kiểm thử mức hàm chấm (đỏ): test_worsening_is_max_of_trend_and_commune_score (nước đang rút với điểm 0,8 ra R 0,8 và U tăng 10,5; nước đang lên với điểm 0,2 giữ R 1,0), test_risk_rise_changes_only_worsening_criterion (cùng now, chỉ khóa R của criteria đổi), test_risk_drop_never_lowers_p1 (P1 do luật tính mạng giữ P1 khi điểm từ 0,9 xuống 0,1), test_risk_never_touches_credibility_or_evidence, test_expired_snapshot_falls_back_to_water_trend (đồng hồ 12/12/2026), test_risk_can_lift_p3_to_p2_with_reason (U 35 lên 47, P3 thành P2, lý do nêu điểm xã, không đề xuất nào sinh ra) — backend/tests/test_commune_risk.py — DoD: sáu kiểm thử đỏ trước T018; so U với dung sai 0,1 vì U làm tròn một chữ số; dùng hàm _inc của backend/tests/test_triage.py hoặc bản sao cục bộ Cập nhật 16/12 (Minh): bốn ca chính (max, ngoài hạn, không hạ P1, không đổi C và bằng chứng) Vai B viết thay ở PR #127; Luân (Vai C) đã rà 30/12. — bằng chứng: cập nhật 23/12, đủ sáu ca; hai ca mới backend/tests/test_commune_risk.py::test_risk_rise_changes_only_worsening_criterion, backend/tests/test_commune_risk.py::test_risk_can_lift_p3_to_p2_with_reason, và backend/tests/test_commune_risk.py::test_risk_never_touches_credibility_or_evidence tách riêng. Mã (T018) có trước nên không đỏ trước; đánh theo quy ước ngày 17/12 của Vai A: cố ý làm hỏng mã thì đỏ
- [x] T017 [P] [US3] [GĐ1] [Vai E] [~2h] Viết kiểm thử toàn luồng (đỏ): test_risk_change_triggers_no_action (đổi lớp rồi gửi tin mới cho sự vụ trong xã: số đề nghị hành động, kế hoạch điều động, tin gửi đi không đổi, không bản ghi nào ngoài TRIAGE và chuyển trạng thái thường), test_field_text_without_diacritics_gets_same_boost (tin "nha bi ngap, o xa Hoa Thinh, huyen Tay Hoa, Phu Yen, co 4 nguoi, chua ai toi" và bản có dấu ra mã 22276, cùng R 0,8, cùng U), test_triage_ledger_records_risk_source (risk_snapshot, commune_score, r_source có trong bản ghi; không có contact_ref hay văn bản tin), test_risk_boost_never_lets_p2_outrank_p1 (một đội chở 6 người, một P1 có 6 người, hai P2 mỗi ca 3 người gần hơn có U 60 thì đội đến P1) — backend/tests/test_commune_risk.py — DoD: bốn kiểm thử đỏ trước T019; kiểm thử điều động chỉ xanh khi phần chia tầng P1 của F14 đã gộp, ghi rõ trong thân kiểm thử Cập nhật 16/12 (Minh): test_risk_change_triggers_no_action ở PR #127; Luân (Vai E) đã rà 30/12. Cập nhật 23/12: đủ bốn ca, thêm backend/tests/test_commune_risk.py::test_field_text_without_diacritics_gets_same_boost và backend/tests/test_commune_risk.py::test_risk_boost_never_lets_p2_outrank_p1. Chưa đánh vì câu ví dụ đã cũ: "ngập tới ngực" nay được hiểu là nước đang lên nên R là 1,0, không phải 0,8; chủ F22 sửa ví dụ ở AC-F22-15 rồi đánh — Cập nhật 24/12 (Claude, Minh chưa rà): đủ bốn ca; ca "không tự kích hoạt" nay đổi lớp thật rồi khởi động lại, mức lên P2 mà không có đề nghị, phương án, thẻ, tin hay bản ghi nào thêm; ví dụ cũ ở AC-F22-15 đã sửa. Cố ý làm hỏng mã thì đỏ — bằng chứng: `backend/tests/test_commune_risk.py::test_risk_change_triggers_no_action`, `backend/tests/test_commune_risk.py::test_field_text_without_diacritics_gets_same_boost`, `backend/tests/test_commune_risk.py::test_triage_ledger_records_risk_source`, `backend/tests/test_commune_risk.py::test_risk_boost_never_lets_p2_outrank_p1`

### Cài đặt

- [x] T018 [US3] [GĐ1] [Vai C] [~2h] Thêm tham số commune_risk tùy chọn cho triage, R bằng max khi in_validity, câu lý do theo mẫu có điểm xã, phiên bản và thời điểm dữ liệu, câu "lớp nguy cơ ngoài thời hạn, không dùng" khi hết hạn, hậu tố phiên bản mô hình phối hợp với F11 — backend/src/cuunan/triage/scoring.py — DoD: T016 xanh; mọi kiểm thử của backend/tests/test_triage.py xanh không sửa; lý do ≤ 800 ký tự và nêu điểm xã khi điểm xã làm đổi mức Cập nhật 16/12 (Minh): Vai B làm ở PR #127 vì T019 cần; mời Vai C rà. — bằng chứng: cập nhật 23/12, T016 xanh; lý do ≤ 800 ký tự, nêu điểm xã, phiên bản và thời điểm dữ liệu khi điểm xã làm đổi mức (backend/tests/test_commune_risk.py::test_risk_can_lift_p3_to_p2_with_reason). Luân đã rà 30/12 (đối chiếu `scoring.py`, `commune_risk.py` và chạy `test_risk_can_lift_p3_to_p2_with_reason` xanh)
- [x] T019 [US3] [GĐ1] [Vai B] [~1.5h] Nối vào _retriage: khi cờ commune_risk_in_triage bật và sự vụ có commune_code thì đếm n, gọi score_for, truyền vào triage, thêm risk_snapshot, commune_score, r_source vào bản ghi TRIAGE; cờ mặc định tắt cho tới khi phần chia tầng P1 của F14 đã gộp — backend/src/cuunan/service/center.py, backend/src/cuunan/config.py — DoD: T017 xanh (kiểm thử điều động xanh sau khi F14 gộp); backend/tests/test_center_flow.py và backend/tests/test_replay.py::test_s1_scenario_safety_bar vẫn xanh — bằng chứng: làm ở PR #127, cờ mặc định tắt; S1 khi tắt không đổi (p1_recall 1,0; urgency_accuracy 0,558). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T020 [US3] [GĐ1] [Vai C] [~1h] Đo S1 trước và sau theo quickstart.md bước 3: recall P1 theo sự vụ, số ca P3 lên P2, số ca vào hàng chờ duyệt, chênh U lớn nhất, số hành động đề xuất thêm — specs/022-commune-risk-layer/research.md — DoD: bảng R-12 có commit và đủ số; recall P1 không giảm, chênh U ≤ 15; nếu không đạt thì báo Vai A trước khi bật cờ cho buổi Chung kết — Cập nhật 24/12 (Claude, Minh chưa rà): đo ở commit 2958f532, chỉ S1 (tập phát triển, mưa là số dựng): recall P1 giữ 1,0, U tăng nhiều nhất 13,6 điểm, 0 hành động thêm; nhưng đúng mức lúc tin đến giảm từ 0,584 xuống 0,571 và thêm 3 ca chờ người duyệt, nên cờ giữ tắt và chờ Vai A quyết trước Chung kết — bằng chứng: specs/022-commune-risk-layer/research.md (R-12), eval/commune_risk_effect.py, backend/tests/test_commune_risk_effect.py

**Điểm kiểm**: điểm xã chỉ đổi R; không P1 nào bị hạ; không hành động nào sinh thêm.

---

## Phase 6: User Story 4 — Lớp nguy cơ đã tính trên bản đồ, đủ thành phần và nhãn [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: lớp đã tính hiện đủ thành phần, nhãn thời hạn, ghi công; tô đa giác khi có ranh giới của F08.

**Kiểm thử độc lập**: kiểm thử trình duyệt ở ONLINE và OFFLINE với mạng ngoài bị chặn; có và không có tệp ranh giới.

### Kiểm thử (viết trước)

- [x] T021 [P] [US4] [GĐ1] [Vai E] [~1.5h] Mở rộng kiểm thử trình duyệt (đỏ): cửa sổ chi tiết có p và kiểu p, e, n, giá trị thô, điểm, phiên bản, thời điểm, ghi công và cached; xã n bằng 0 có đúng câu nhắc "chưa có tin báo không có nghĩa là an toàn" của AC-F22-20; đồng hồ ngoài hạn thì lớp mờ và có chữ "ngoài thời hạn"; ở ONLINE vẫn 0 yêu cầu ra ngoài máy — web/e2e/commune-risk.spec.ts — DoD: bốn ca đỏ trước T023 — bằng chứng: `web/e2e/commune-risk.spec.ts` (máy chủ thật, 02/01/2027)
- [x] T022 [P] [US4] [GĐ1] [Vai E] [~1h] Viết kiểm thử backend (đỏ): test_layer_uses_polygons_when_boundaries_present (có tệp ranh giới thì geometry da_giac, không có thì tam_xa), test_online_mode_reads_cached_file_only (mode ONLINE vẫn source_label cached, không mở kết nối mạng) — backend/tests/test_commune_risk.py — DoD: hai kiểm thử đỏ trước T024 Cập nhật 16/12 (Minh): hai ca ở PR #127; Luân (Vai E) đã rà 30/12. — bằng chứng: đỏ trước ở 6adf72e nhưng chỉ ở mức nạp (chưa có `geo/risk_layer.py`), nên vẫn thử làm hỏng; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: lớp luôn báo hình học tâm xã (ở geo/risk_layer.py) thì `tests/test_commune_risk.py::test_layer_uses_polygons_when_boundaries_present` đỏ; lớp đọc ở chế độ ONLINE gắn nhãn live (ở geo/risk_layer.py) thì `tests/test_commune_risk.py::test_online_mode_reads_cached_file_only` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T023 [US4] [GĐ1] [Vai D] [~3h] Cửa sổ chi tiết lớp đã tính, bậc chua_co_du_lieu viền xám đứt, độ mờ khi ngoài hạn, câu n bằng 0, ghi công, số dấu phẩy thập phân — web/src/components/map/risk-layer.ts, web/src/lib/vocab.ts — DoD: T021 xanh; pnpm lint && pnpm typecheck && pnpm build qua — bằng chứng: `web/e2e/commune-risk.spec.ts` ca "lop da tinh", "xa chua co tin bao", "ngoai thoi han" (máy chủ thật, 02/01/2027)
- [x] T024 [US4] [GĐ1] [Vai B] [~1h] Ghép lớp với ranh giới xã của F08 theo commune_code khi tệp ranh giới có mặt, trả đa giác; không có thì tâm xã — backend/src/cuunan/geo/risk_layer.py, backend/src/cuunan/api/main.py — DoD: test_layer_uses_polygons_when_boundaries_present và test_online_mode_reads_cached_file_only xanh; không đoán xã theo tâm gần nhất Cập nhật 16/12 (Minh): làm ở PR #127; đọc data/reference/communes.geojson khi F08 T026 có tệp — bằng chứng: backend/tests/test_commune_risk.py::test_layer_uses_polygons_when_boundaries_present (6adf72e), backend/tests/test_commune_risk.py::test_online_mode_reads_cached_file_only (6adf72e); xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T025 [US4] [GĐ1] [Vai D] [~1.5h] Vẽ đa giác tô theo bậc khi layer.geometry là da_giac, vẫn nằm dưới lớp sự vụ; chú giải "vị trí theo tâm xã" khi là tam_xa — web/src/components/map/risk-layer.ts, web/src/components/map/incident-map.tsx — DoD: ca đa giác của T021 xanh khi có tệp ranh giới; không che chấm sự vụ — bằng chứng: `web/e2e/commune-risk.spec.ts` ca "lop da tinh", "chua co ranh gioi xa" (máy chủ thật, 02/01/2027)

**Điểm kiểm**: người chỉ huy đọc được vì sao một xã có điểm đó, ở mọi chế độ, không cần mạng.

---

## Phase 7: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T026 [GĐ0] [Vai A] [~0.5h] Ghi dòng khai báo dùng AI cho bản nháp spec F22 và cho mã GĐ0 của lớp minh họa (công cụ, phần việc, người rà) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng ở mục 1 cho spec và mục 2 cho mã; người rà soát đã điền tên
- [ ] T027 [GĐ1] [Vai E] [~0.5h] Chạy quickstart.md bước 3 và bước 5 trên máy demo sau khi rút mạng, ghi kết quả — specs/022-commune-risk-layer/quickstart.md — DoD: ghi chú cuối quickstart có ngày, commit, kết quả năm bước kiểm tay; U và số bản ghi giống hệt khi có và không có tệp lớp
- [x] T028 [GĐ1] [Vai A] [~0.5h] Cập nhật khai báo dùng AI cho công cụ tính sẵn, phần chấm và lớp đã tính; ghi dữ liệu mới và giấy phép ở phần phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho data/tools/build_commune_risk.py, triage/commune_risk.py, risk-layer.ts và hai tệp dữ liệu mới — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [ ] T029 [GĐ1] [Vai E] [~1h] Tập rút mạng với lớp đã tính trước buổi đóng băng mã Chung kết: phát lại S1 ở OFFLINE, mở bàn trực, kiểm nhãn, thời hạn, ghi công, kiểm cờ commune_risk_in_triage đúng như Vai A quyết — specs/022-commune-risk-layer/quickstart.md — DoD: ghi chú có ngày, commit, kết quả; 0 yêu cầu ra ngoài máy

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Tổng 3h: Vai A 1h, Vai B 1h, Vai E 1h. Vai A cắt User Story 1 khỏi demo 12/12 (ghi bù 23/12/2026, research.md R-01), nên
mọi việc của story này và lượt chạy quickstart nằm ở khối GĐ1.

- T001 · Vai A · ~0,5h · cổng phạm vi lúc 12:00 ngày 11/12
- T002 · Vai E · ~1h · kiểm thử hợp đồng (đỏ)
- T003 · Vai B · ~1h · hợp đồng lớp nguy cơ
- T026 · Vai A · ~0,5h · khai báo dùng AI

### GĐ1 (13/12 → 07/01)

Tổng 36h. Tuần 1 (13–19/12): T004, T006, T007 (đã xong ở PR #127), T010, T011, T012. Trước 05/01: T005, T008, T009
(Vai D nhận cả ba, Vai A quyết 23/12/2026), rồi T027. Tuần 2 (20–26/12, sau khi F10 có bảng mưa): T013, T014, T015. Tuần 3
(27/12–02/01): T016, T017, T018, T019, T020. Tuần 4 (03–07/01, trước đóng băng mã Chung kết ngày 05/01): T021 tới T025,
T028, T029. Cắt khi thiếu người: T024, T025 trước (giữ tâm xã), rồi T020.

- T004 · Vai E · ~1h · kiểm thử điểm đọc và "không chạm xếp mức" (đỏ)
- T005 · Vai E · ~1h · kiểm thử trình duyệt OFFLINE (đỏ)
- T006 · Vai E · ~1h · tệp lớp minh họa 11 xã
- T007 · Vai B · ~1h · bộ nạp có kiểm và điểm đọc
- T008 · Vai D · ~2h · lớp tâm xã và cửa sổ chi tiết
- T009 · Vai D · ~1h · chú giải, nút bật tắt, dòng báo lỗi
- T027 · Vai E · ~0,5h · chạy quickstart sau khi rút mạng
- T010 · Vai E · ~2h · kiểm thử tính điểm (đỏ)
- T011 · Vai A · ~1h · giấy phép và ghi công
- T012 · Vai E · ~1,5h · bảng phơi nhiễm tổng hợp
- T013 · Vai E · ~3h · công cụ tính sẵn
- T014 · Vai B · ~2h · score_for, đếm n, bản ghi nạp lớp
- T015 · Vai B · ~1h · điểm đọc lớp đã tính, cấu hình
- T016 · Vai C · ~2h · kiểm thử mức hàm chấm (đỏ)
- T017 · Vai E · ~2h · kiểm thử toàn luồng (đỏ)
- T018 · Vai C · ~2h · R bằng max, lý do, phiên bản
- T019 · Vai B · ~1,5h · nối vào _retriage, cờ cấu hình
- T020 · Vai C · ~1h · đo S1 trước và sau
- T021 · Vai E · ~1,5h · kiểm thử trình duyệt GĐ1 (đỏ)
- T022 · Vai E · ~1h · kiểm thử đa giác và ONLINE (đỏ)
- T023 · Vai D · ~3h · cửa sổ chi tiết lớp đã tính
- T024 · Vai B · ~1h · ghép ranh giới xã
- T025 · Vai D · ~1,5h · vẽ đa giác
- T028 · Vai A · ~0,5h · khai báo dùng AI GĐ1
- T029 · Vai E · ~1h · tập rút mạng

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F22-01 | `backend/tests/test_commune_risk.py::test_every_s1_commune_scored_with_version_and_time` (đã có) | T010, T012, T013, T014 |
| AC-F22-02 | `backend/tests/test_commune_risk.py::test_risk_rise_changes_only_worsening_criterion`, `backend/tests/test_commune_risk.py::test_risk_change_triggers_no_action` (đã có) | T016, T017, T018, T019 |
| AC-F22-03 | `web/e2e/commune-risk.spec.ts` (ca OFFLINE, nhãn cached), `backend/tests/test_commune_risk.py::test_static_layer_served_as_cached_illustration` (đã có) | T004, T005, T006, T007, T008 |
| AC-F22-04 | `web/e2e/commune-risk.spec.ts` (ca chú giải, cửa sổ chi tiết, không xanh lá) (sẽ viết) | T005, T008, T009 |
| AC-F22-05 | `backend/tests/test_commune_risk.py::test_static_layer_never_touches_triage` (đã có) | T004, T007 |
| AC-F22-06 | `backend/tests/test_commune_risk.py::test_snapshot_rejects_score_outside_unit_interval`, `backend/tests/test_commune_risk.py::test_snapshot_rejects_commune_outside_province`, `backend/tests/test_commune_risk.py::test_snapshot_requires_version_and_data_time`, `backend/tests/test_commune_risk.py::test_invalid_snapshot_is_rejected_not_crashing` (đã có) | T002, T003, T004, T007, T009 |
| AC-F22-07 | `backend/tests/test_commune_risk.py::test_formula_clips_and_keeps_components` (đã có) | T010, T014 |
| AC-F22-08 | `backend/tests/test_commune_risk.py::test_uncovered_commune_is_no_data_not_zero`, `backend/tests/test_commune_risk.py::test_uncovered_commune_in_built_layer_is_no_data`, `backend/tests/test_commune_risk.py::test_no_data_commune_scores_by_water_trend` (đã có) | T010, T013, T014 |
| AC-F22-09 | `backend/tests/test_commune_risk.py::test_open_count_excludes_closed_and_reshare`, `backend/tests/test_commune_risk.py::test_resolved_rejected_and_reshare_leave_one_open_case` (đã có) | T010, T014 |
| AC-F22-10 | `backend/tests/test_commune_risk.py::test_snapshot_load_writes_one_ledger_entry` (đã có) | T010, T014 |
| AC-F22-11 | `backend/tests/test_commune_risk.py::test_p_kind_marked_approx_without_ensemble` (đã có); `web/e2e/commune-risk.spec.ts` (ca cửa sổ chi tiết) (sẽ viết) | T010, T013, T021, T023 |
| AC-F22-12 | `backend/tests/test_commune_risk.py::test_risk_drop_never_lowers_p1` (đã có); `backend/tests/test_triage.py::test_life_rules_set_p1_floor` (đã có) | T016, T018 |
| AC-F22-13 | `backend/tests/test_commune_risk.py::test_worsening_is_max_of_trend_and_commune_score` (đã có) | T016, T018 |
| AC-F22-14 | `backend/tests/test_commune_risk.py::test_risk_never_touches_credibility_or_evidence` (đã có) | T016, T018 |
| AC-F22-15 | `backend/tests/test_commune_risk.py::test_field_text_without_diacritics_gets_same_boost` (đã có); `backend/tests/test_geo.py::test_bare_old_commune_names` (đã có) | T017, T019 |
| AC-F22-16 | `backend/tests/test_commune_risk.py::test_expired_snapshot_falls_back_to_water_trend` (đã có) | T016, T018 |
| AC-F22-17 | `backend/tests/test_commune_risk.py::test_risk_boost_never_lets_p2_outrank_p1` (đã có); `backend/tests/test_dispatch.py::test_scarce_team_goes_to_p1_first` (đã có) | T017, T019 |
| AC-F22-18 | `backend/tests/test_commune_risk.py::test_triage_ledger_records_risk_source` (đã có) | T017, T019 |
| AC-F22-19 | `web/e2e/commune-risk.spec.ts` (ca cửa sổ chi tiết đủ thành phần) (sẽ viết) | T021, T023 |
| AC-F22-20 | `web/e2e/commune-risk.spec.ts` (ca xã chưa có tin) (sẽ viết) | T021, T023 |
| AC-F22-21 | `web/e2e/commune-risk.spec.ts` (ca ngoài thời hạn) (sẽ viết) | T021, T023 |
| AC-F22-22 | `backend/tests/test_commune_risk.py::test_layer_uses_polygons_when_boundaries_present` (đã có) | T022, T024, T025 |
| AC-F22-23 | `backend/tests/test_commune_risk.py::test_online_mode_reads_cached_file_only`, `web/e2e/commune-risk.spec.ts` (ca ONLINE) (sẽ viết) | T015, T021, T022 |
| AC-F22-24 | `backend/tests/test_commune_risk.py::test_risk_can_lift_p3_to_p2_with_reason` (đã có) | T016, T018 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- Phase 1 (cổng phạm vi) trước mọi việc bản đồ của GĐ0. Phase 2 (hợp đồng) chặn mọi story.
- User Story 1 phụ thuộc khối bản đồ GĐ0 của F12 (nền, móc kiểm thử, khóa khung nhìn, gom cụm, vòng bất định).
- User Story 2 phụ thuộc bảng mưa lưu sẵn của F10 cho T013; T010, T011, T012 làm trước được.
- User Story 3 phụ thuộc User Story 2 (điểm xã) và phần chia tầng P1 trong bộ giải của F14 (để bật cờ); phần giữ sàn P1
  khi xếp lại của F01.
- User Story 4 phụ thuộc User Story 2; T024, T025 phụ thuộc ranh giới xã của F08.
- Trong mỗi story: kiểm thử (đỏ) trước, hợp đồng và hàm trước điểm đọc, điểm đọc trước giao diện.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ1, sau T003:  T004 (Vai E, backend) ‖ T005 (trình duyệt) ‖ T006 (Vai E, dữ liệu)
GĐ1, tuần 1:     T010 (Vai E) ‖ T011 (Vai A) ‖ T012 (Vai E)
GĐ1, tuần 3:     T016 (Vai C) ‖ T017 (Vai E), rồi T018 (Vai C) ‖ T019 (Vai B)
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0: hợp đồng (T002, T003) chắc chắn làm; lớp minh họa (T004–T009) chỉ khi T001 nói "làm". Mục tiêu là một lớp trung
   thực, không phải một dự báo.
2. GĐ1: tính điểm (US2) trước, rồi nối vào chấm (US3) với cờ tắt mặc định, đo S1 (T020), Vai A quyết bật cờ cho Chung kết;
   bản đồ đủ thành phần (US4) cuối.
3. Mỗi điểm kiểm là một trạng thái demo được: GĐ0 có lớp minh họa; GĐ1 có lớp đã tính trên bản đồ dù cờ chấm còn tắt.

## Ghi chú (Notes)

- Tổng ước lượng khoảng 39h, lớn hơn cỡ M của danh mục; xem plan.md "Theo dõi độ phức tạp".
- Không sửa lại lỗi tự hạ P1 khi xếp lại (F01) hay lỗi nhiều P2 vượt một P1 trong bộ giải (F14); F22 chỉ kiểm lại.
- Tích hợp địa chỉ trực tuyến đang làm ở nhánh khác; F22 không lặp lại.
- Không chạy cả bộ kiểm thử trên máy ít bộ nhớ; chạy riêng `backend/tests/test_commune_risk.py`.

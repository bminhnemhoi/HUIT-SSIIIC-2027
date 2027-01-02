---
description: "Danh sách việc của F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE"
---

# Tasks: F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

**Đầu vào (Input)**: `specs/019-operating-modes/` gồm spec.md, plan.md, research.md, data-model.md, contracts/

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.
Kiểm thử khóa hành vi đã có thì ghi rõ "xanh trên mã hiện tại".

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

## Định dạng dòng việc

Theo mẫu của dự án (`.specify/templates/overrides/tasks-template.md`):
mã việc chữ T và ba chữ số, rồi `[P?] [USn?] [GĐ0|GĐ1|GĐ2+] [Vai X] [~Nh] mô tả — đường dẫn — DoD: …`. Mỗi việc thuộc đúng một vai;
người cụ thể do trưởng nhóm (Vai A) phân sau.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: Không có việc chuẩn bị. Bộ đệm 77 tin S1 do F07-T010 làm nóng; F19 không làm lại.

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: Không có việc nền tảng chung. Trạng thái chế độ lúc chạy (`ModeState`) chỉ cần cho các story GĐ1 nên
nằm ở User Story 3; User Story 4, 5, 6 phụ thuộc story đó.

---

## Phase 3: User Story 1 — Bàn trực chạy hết kịch bản khi rút mạng [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: khóa bằng kiểm thử việc S1 chạy hết ở OFFLINE mà không mở kết nối nào ra ngoài, và việc tin không mất
khi mô hình đám mây hỏng giữa chừng.

**Kiểm thử độc lập**: chạy hai tệp kiểm thử dưới đây; không cần mạng, không cần mô hình.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T001 [P] [US1] [GĐ0] [Vai E] [~1.5h] Viết fixture chặn kết nối ra ngoài bằng thư viện chuẩn (thay `socket.socket.connect`, chỉ cho địa chỉ loopback) và kiểm thử phát S1 đầu cuối ở OFFLINE dưới fixture đó, đếm lần thử kết nối và nhãn nguồn của mọi bản ghi EXTRACT — backend/tests/test_mode_offline_s1.py — DoD: test_s1_offline_no_network và test_offline_opens_no_external_connection xanh trên mã hiện tại; 0 lần thử kết nối ngoài loopback; 100% bản ghi EXTRACT có `source` thuộc live, cached, rules — bằng chứng: backend/tests/test_mode_offline_s1.py::test_s1_offline_no_network và ::test_offline_opens_no_external_connection xanh (PR #64, 83b8781)
- [x] T002 [P] [US1] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F19-05: ở ONLINE, máy khách đám mây giả ném LlmError từ tin thứ ba trở đi; mọi tin vẫn thành sự vụ, nhãn rules, bản ghi EXTRACT có `llm_error` — backend/tests/test_mode_cloud_failure.py — DoD: test_cloud_failure_mid_run_keeps_message xanh trên mã hiện tại; số sự vụ cộng số tin đã gộp bằng số tin gửi — bằng chứng: backend/tests/test_mode_cloud_failure.py::test_cloud_failure_mid_run_keeps_message xanh (PR #64, 83b8781)

**Điểm dừng**: User Story 1 kiểm được độc lập; nếu T001 hoặc T002 đỏ thì lỗi được ghi thành việc mới trước khi đóng băng.

---

## Phase 4: User Story 2 — Tin chưa có trong bộ đệm vẫn xử lý được khi OFFLINE [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: tin giám khảo nhắn thử ở OFFLINE được xử lý bằng mô hình cục bộ (nhãn `live`) hoặc bộ quy tắc (nhãn
`rules`), không bao giờ bị bỏ; có số đo thật trên laptop demo.

**Kiểm thử độc lập**: T003 chạy trong CI; T004 chỉ chạy khi máy có trình chạy mô hình cục bộ.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T003 [P] [US2] [GĐ0] [Vai C] [~1h] Viết kiểm thử AC-F19-13: tin không dấu "cuu voi nuoc len toi mai nha" và một tin dùng tên xã cũ trước 1/7/2025, OFFLINE, bộ đệm rỗng, máy khách cục bộ giả ném LlmError; tin vào hàng đợi với nhãn rules — backend/tests/test_mode_unaccented.py — DoD: test_unaccented_old_commune_offline_not_dropped xanh trên mã hiện tại hoặc chỉ ra chỗ làm mất tin — bằng chứng: backend/tests/test_mode_unaccented.py::test_unaccented_old_commune_offline_not_dropped xanh (PR #64, 83b8781)
- [x] T004 [P] [US2] [GĐ0] [Vai E] [~1h] Viết kiểm thử AC-F19-02 tự bỏ qua khi không gọi được trình chạy mô hình cục bộ: OFFLINE, nhà cung cấp cục bộ, một tin chưa có trong bộ đệm; kết quả nhãn live, ghi thời gian trích xuất — backend/tests/test_mode_local_model.py — DoD: test_uncached_offline_uses_local_model bị bỏ qua trong CI, chạy được trên laptop demo và in số giây — bằng chứng: backend/tests/test_mode_local_model.py (PR #64, af2ec6c); bỏ qua khi không có Ollama; ngày 11/12/2026 chạy với Ollama 0.40.21 và qwen3:1.7b trên máy dev RTX 3050 6GB: nguồn live, 1,8 giây khi mô hình đã nạp (lần nạp đầu 41 giây)

### Cài đặt

- [x] T005 [US2] [GĐ0] [Vai E] [~0.5h] Chạy T004 trên laptop demo với mô hình ghim theo D5, trong buổi diễn tập rút mạng (README mục 4.1 bước 10), rồi ghi số đo vào mục Hiện trạng — specs/019-operating-modes/spec.md — DoD: dòng AC-F19-02 có số giây, tên mô hình, cấu hình máy; quá 60 giây thì ghi áp dụng câu làm rõ 3 — **Đóng không đo** (Hiếu Ngô quyết 03/01/2027, theo đề nghị bỏ buổi rút mạng ở F12 T054): bản demo không bật mô hình nào nên AC-F19-02 vẫn là "chưa đo", không được nêu là đã đạt — bằng chứng: quyết định ghi ở specs/019-operating-modes/quickstart.md bước 3; mục Hiện trạng của specs/019-operating-modes/spec.md

**Điểm dừng**: User Story 1 và 2 xong là đủ phần F19 cho buổi demo 12/12.

---

## Phase 5: User Story 3 — Người có thẩm quyền đổi chế độ bằng công tắc tay [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: đổi chế độ lúc đang chạy, không khởi động lại; quyền theo hướng đổi (POL-013, số đã được F18 xác nhận); đúng một bản ghi
nhật ký mỗi lần đổi; nhãn trên mọi màn hình cập nhật ngay.

**Kiểm thử độc lập**: gọi `POST /api/mode` bằng các vai khác nhau rồi đọc `/api/ledger` và luồng sự kiện.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [P] [US3] [GĐ1] [Vai B] [~1h] Viết kiểm thử trạng thái chế độ: đọc giá trị, đổi kiểu so rồi đặt theo `from_mode`, hai luồng đổi cùng lúc chỉ một luồng thắng — backend/tests/test_mode_state.py — DoD: đỏ vì chưa có backend/src/cuunan/modes/state.py — Cập nhật 19/12 (Claude, Minh chưa rà): Kiểm bằng cách cố ý làm hỏng mã: bỏ bước so `from_mode` trong khóa thì cả ca so rồi đặt và ca hai luồng cùng đổi đều đỏ; xanh trên CI của PR #176 (1cb4e04) — bằng chứng: backend/tests/test_mode_state.py::test_state_starts_from_the_configured_mode_and_compare_and_set_is_atomic; backend/tests/test_mode_state.py::test_concurrent_switches_exactly_one_wins
- [x] T007 [P] [US3] [GĐ1] [Vai C] [~1h] Viết kiểm thử luật POL-013 theo bảng quyền ở data-model.md mục 4, gồm thiếu lý do và tác nhân hệ thống nâng chế độ — backend/tests/policy/test_pol_013_mode_change.py — DoD: test_role_direction_matrix đỏ vì chưa có luật — bằng chứng: backend/tests/policy/test_pol_013_mode_change.py (38 ca xfail strict chờ T012, T013; PR #93, 64c4798)
- [x] T008 [P] [US3] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử API đổi chế độ: chi_huy đổi được, đúng một bản ghi MODE:DOI và một sự kiện mode.changed; truc_xa nâng lên ONLINE nhận 403 và có POLICY:CHAN; hai lệnh cùng `from_mode` cho một 200 và một 409 kèm MODE:XUNG_DOT; dựng lại ứng dụng thì về chế độ cấu hình — backend/tests/test_mode_api.py — DoD: test_commander_switch_logs_one_entry, test_concurrent_switch_one_wins, test_restart_returns_to_configured_mode đỏ vì chưa có endpoint — bằng chứng: backend/tests/test_mode_api.py (15 ca xfail strict chờ T011 đến T016; PR #93, 64c4798)
- [x] T009 [P] [US3] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F19-08: đổi sang OFFLINE khi còn tin đã nhận nhưng chưa trích xuất; các tin đó đi đường của OFFLINE, không mất, tin đã xong không bị xử lý lại — backend/tests/test_mode_inflight.py — DoD: test_switch_to_offline_keeps_pending đỏ vì dịch vụ trích xuất còn đọc chế độ từ cấu hình — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: dịch vụ trích xuất đọc chế độ từ cấu hình thay vì chế độ đang chạy (ở service/center.py) thì `tests/test_mode_inflight.py::test_switch_to_offline_keeps_pending` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T010 [P] [US3] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử trình duyệt: công tắc chỉ hiện với vai được đổi, nhãn chế độ đổi trong 2 giây sau khi đổi, nhãn nguồn live, cached, rules hiện bằng chữ — web/e2e/mode-switch.spec.ts — DoD: đỏ vì chưa có công tắc; chặn mọi yêu cầu ra ngoài như smoke.spec.ts — bằng chứng: `web/e2e/mode-switch.spec.ts` (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T011 [US3] [GĐ1] [Vai B] [~2h] Tạo `ModeState` có khóa và nối vào CommandCenter; dịch vụ trích xuất đọc `ModeState` thay `Settings.mode` ở mỗi tin — backend/src/cuunan/modes/state.py — DoD: T006, T009 xanh; test_cloud_llm_not_called_offline và test_live_then_cached vẫn xanh — bằng chứng: backend/src/cuunan/modes/state.py (b24197e của #151, gộp qua #153); `backend/tests/test_mode_state.py::test_extraction_reads_the_runtime_mode_per_message`, `backend/tests/test_mode_inflight.py::test_switch_to_offline_keeps_pending`; test_cloud_llm_not_called_offline, test_live_then_cached vẫn xanh; xanh trên CI của PR #153 (28d45b3)
- [x] T012 [US3] [GĐ1] [Vai B] [~1h] Thêm loại hành động DOI_CHE_DO vào `ProposedAction.action` và cập nhật kiểm thử hợp đồng cùng mọi bên tiêu thụ trong cùng thay đổi (nguyên tắc II) — backend/src/cuunan/domain/models.py — DoD: kiểm thử hợp đồng xanh; bảng loại hành động của F18 có dòng DOI_CHE_DO — bằng chứng: `DOI_CHE_DO` trong `ProposedAction.action`; dòng POL-013 `DOI_CHE_DO` ở bảng mã luật của specs/018-policy-guardian/spec.md; các kiểm thử hợp đồng (ledger catalogue, rule coverage) xanh; xanh trên CI của PR #153 (28d45b3)
- [x] T013 [US3] [GĐ1] [Vai C] [~1.5h] Viết luật POL-013 và đăng ký vào `RULES`, tăng `POLICY_VERSION` — backend/src/cuunan/policy/rules/pol_013_mode_change.py — DoD: T007 xanh; các kiểm thử luật khác vẫn xanh — bằng chứng: backend/src/cuunan/policy/rules/pol_013_mode_change.py, `policy-2026.12.17.1`; `backend/tests/policy/test_pol_013_mode_change.py::test_direction_matrix` (T007) và tests/policy xanh; xanh trên CI của PR #153 (28d45b3)
- [x] T014 [US3] [GĐ1] [Vai C] [~0.5h] Ghi dòng POL-013 vào sổ luật; số đã được F18 xác nhận trong bảng mã luật của spec F18 (PR #19), không trùng F32 và nhánh bản đồ — docs/POLICY.md — DoD: sổ có dòng POL-013 với căn cứ AG3 và AG6; số luật đổi thì sửa cả spec, plan, tasks của F19 — bằng chứng: dòng POL-013 trong docs/POLICY.md, mục bảng luật và mục sổ mã luật, có căn cứ AG3 và AG6; số luật không đổi
- [x] T015 [US3] [GĐ1] [Vai B] [~2h] Thêm `GET /api/mode` và `POST /api/mode` theo contracts/mode-api.md, ghi MODE:DOI hoặc MODE:XUNG_DOT, phát sự kiện mode.changed — backend/src/cuunan/api/main.py — DoD: T008 xanh trừ phần khởi động — bằng chứng: `GET /api/mode`, `POST /api/mode` ở backend/src/cuunan/api/main.py; kiểm thử của T008 trong `backend/tests/test_mode_api.py` xanh; xanh trên CI của PR #153 (28d45b3)
- [x] T016 [US3] [GĐ1] [Vai B] [~1h] Ghi MODE:KHOI_DONG khi khởi động, thêm khóa `mode` vào payload EXTRACT, thêm `mode_note` vào /health; sửa các kiểm thử đang đếm số bản ghi — backend/src/cuunan/service/center.py — DoD: T008 xanh hết; toàn bộ kiểm thử backend xanh — bằng chứng: `MODE:KHOI_DONG`, khóa `mode` của `EXTRACT`, `mode_note` ở /health; `backend/tests/test_mode_state.py::test_startup_writes_exactly_one_startup_entry_and_a_restart_returns_to_config`; toàn bộ kiểm thử backend xanh trên CI của PR #153 (28d45b3)
- [x] T017 [US3] [GĐ1] [Vai D] [~2h] Công tắc chế độ có hộp xác nhận và ô lý do, chỉ hiện với vai được đổi, nghe sự kiện mode.changed — web/src/components/mode-switch.tsx — DoD: T010 xanh; chuỗi giao diện tiếng Việt có dấu — bằng chứng: `web/e2e/mode-switch.spec.ts` (máy chủ thật, 02/01/2027)

**Điểm dừng**: đổi chế độ bằng tay chạy đủ, có nhật ký, có quyền.

---

## Phase 6: User Story 4 — Tự chuyển chế độ khi mất kết nối [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: ba lần dò kết nối thất bại liên tiếp thì tự hạ về OFFLINE; không tự nâng; đề nghị nâng sau khoảng ổn
định và cần người xác nhận.

**Kiểm thử độc lập**: hàm dò giả và đồng hồ giả; không cần mạng thật.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T018 [P] [US4] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử bộ theo dõi kết nối với hàm dò giả và đồng hồ giả: ba lần lỗi liên tiếp thì hạ về OFFLINE kèm MODE:DOI của tác nhân hệ thống; lúc được lúc mất thì không đổi liên tục; không bao giờ tự nâng; đề nghị nâng chỉ sau khoảng ổn định; sau khi tự hạ vẫn dò tiếp, người chọn OFFLINE thì không dò — backend/tests/test_mode_monitor.py — DoD: test_three_failures_downgrade_to_offline, test_flapping_no_oscillation_no_auto_upgrade và test_probe_continues_only_after_auto_offline đỏ vì chưa có bộ theo dõi — bằng chứng: `backend/tests/test_mode_monitor.py::test_three_failures_downgrade_to_offline`; `backend/tests/test_mode_monitor.py::test_flapping_no_oscillation_no_auto_upgrade`; `backend/tests/test_mode_monitor.py::test_probe_continues_only_after_auto_offline` đỏ trước ở 2c7782d (chưa có mô-đun), xanh sau 5d5a2f1; gộp qua #155 (7c536d9), CI xanh. Thêm ngày 17/12, thử làm hỏng trên fe1e9d8, không commit: cần bốn lần lỗi mới hạ chế độ (ở backend/src/cuunan/modes/monitor.py) thì `tests/test_mode_monitor.py::test_three_failures_downgrade_to_offline` đỏ; đề nghị nâng bật ngay khi dò được, không chờ khoảng ổn định (ở backend/src/cuunan/modes/monitor.py) thì `tests/test_mode_monitor.py::test_flapping_no_oscillation_no_auto_upgrade` đỏ; đã tự hạ về OFFLINE thì thôi dò (ở backend/src/cuunan/modes/monitor.py) thì `tests/test_mode_monitor.py::test_probe_continues_only_after_auto_offline` đỏ.
- [x] T019 [P] [US4] [GĐ1] [Vai D] [~1h] Viết kiểm thử trình duyệt AC-F19-15: sau khi tự hạ, thanh trạng thái hiện chế độ, lý do và giờ đổi — web/e2e/mode-auto.spec.ts — DoD: đỏ vì thanh trạng thái chưa hiện lý do — bằng chứng: `web/e2e/mode-auto.spec.ts` (máy chủ thật, 02/01/2027)

### Cài đặt

- [x] T020 [US4] [GĐ1] [Vai B] [~3h] Viết bộ theo dõi kết nối: dò định kỳ bằng thư viện HTTP đã có khi chế độ khác OFFLINE hoặc khi chính bộ theo dõi đã hạ về OFFLINE (research R7), hạ chế độ qua cùng đường POL-013 với tác nhân mode-monitor, tham số trong cấu hình — backend/src/cuunan/modes/monitor.py — DoD: T018 xanh; không có lời dò nào khi người chọn OFFLINE — bằng chứng: backend/src/cuunan/modes/monitor.py (5d5a2f1); T018 xanh; `backend/tests/test_mode_monitor.py::test_no_monitor_without_a_probe_address`; `backend/tests/test_mode_monitor.py::test_http_probe_carries_no_data`; không đặt `CUUNAN_MODE_PROBE_URL` thì không dò; gộp qua #155 (7c536d9)
- [x] T021 [US4] [GĐ1] [Vai D] [~1.5h] Thanh trạng thái hiện lý do và giờ đổi chế độ, hiện nút nâng lại chế độ khi có đề nghị — web/src/components/app-header.tsx — DoD: T019 xanh — bằng chứng: `web/e2e/mode-auto.spec.ts` (máy chủ thật, 02/01/2027)
- [x] T022 [US4] [GĐ1] [Vai E] [~1h] Thêm bản mô phỏng mất mạng cho diễn tập: hàm dò giả bật tắt từ màn Diễn tập, giao diện ghi "mô phỏng" (luật A5) — backend/src/cuunan/api/main.py — DoD: diễn tập rút mạng chạy được không cần rút cáp; nhãn "mô phỏng" hiện khi bật Cập nhật 24/12: phần backend xong (`backend/tests/test_mode_simulation.py`; `POST /api/mode/simulate-outage`; nhãn "mô phỏng" ở dòng "Lưu ý" của thanh điều khiển chế độ). Còn lại cho Vai D: nút trên màn Diễn tập, nhãn "mô phỏng" ngay trên thanh trạng thái (đọc `simulated_outage`), tên bản ghi `MODE:MO_PHONG` ở màn Nhật ký — bằng chứng: `web/e2e/mode-auto.spec.ts` (máy chủ thật, 02/01/2027); `backend/tests/test_mode_simulation.py`

---

## Phase 7: User Story 5 — DEGRADED có hành vi rõ ràng [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: ở DEGRADED, tin ngắn đi mô hình đám mây nhỏ, tin dài đi mô hình cục bộ, không leo mô hình lớn.

**Kiểm thử độc lập**: máy khách đám mây giả và máy khách cục bộ giả đếm lời gọi.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T023 [P] [US5] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F19-16: ở DEGRADED, tin không dài hơn ngưỡng gọi máy khách đám mây nhỏ, tin dài hơn gọi máy khách cục bộ, không có máy khách cục bộ thì rules; không leo mô hình lớn; nhãn nguồn đúng — backend/tests/test_mode_degraded.py — DoD: test_degraded_routes_by_length đỏ vì DEGRADED chưa phân đường — Cập nhật 18/12 (Claude, Minh chưa rà): đỏ trước ở 4c76b18 (`CommandCenter` chưa có `local_client`); thêm ca máy khách cục bộ chạy ở máy khác, ca ngưỡng tính trên văn bản đã che, ca ONLINE và OFFLINE giữ như cũ; kiểm bằng cố ý bỏ so ngưỡng thì ba ca phân đường đỏ — bằng chứng: backend/tests/test_mode_degraded.py::test_degraded_routes_by_length; backend/tests/test_mode_degraded.py::test_degraded_long_message_without_local_model_uses_rules

### Cài đặt

- [x] T024 [US5] [GĐ1] [Vai C] [~2.5h] Tạo hai máy khách (đám mây và cục bộ) và phân đường theo độ dài ở DEGRADED, giữ nguyên POL-003 và bộ đệm — backend/src/cuunan/extraction/service.py — DoD: T023 xanh; các kiểm thử trích xuất cũ xanh; nhà cung cấp tương thích của PR #28 được coi là đám mây — Cập nhật 18/12 (Claude, Minh chưa rà): `ExtractionService._route` (tất định, đo trên văn bản đã che); máy khách cục bộ thứ hai `make_degraded_local_client` từ `CUUNAN_DEGRADED_LOCAL_MODEL` ở `ollama_url`, xét cục bộ lúc dùng; POL-003 và bộ đệm giữ nguyên; bản ghi EXTRACT có khóa `route` (`dam_may_nho`, `cuc_bo`, `quy_tac`) chỉ ở DEGRADED — bằng chứng: backend/tests/test_mode_degraded.py::test_a_local_client_that_runs_remotely_is_not_local; backend/tests/test_mode_degraded.py::test_online_ignores_length_and_may_escalate
- [x] T025 [US5] [GĐ1] [Vai E] [~2h] Đo phân bố độ dài tin của S1 và S2, chọn ngưỡng, ghi số đo và lý do vào mục R6 — specs/019-operating-modes/research.md — DoD: ngưỡng có số đo; cấu hình `degraded_cloud_max_chars` dùng đúng số đó — Cập nhật 18/12 (Claude, Minh chưa rà): đo trên S1 đến S4 (414 tin tổng hợp), bảng và lý do ở research.md R6; giữ 280 vì cả 29 tin dài hơn 280 ký tự đều là bản ghi tổng đài; `degraded_cloud_max_chars` mặc định 280 — bằng chứng: specs/019-operating-modes/research.md

---

## Phase 8: User Story 6 — Dịch vụ bên thứ ba chỉ chạy ở ONLINE [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: gợi ý địa chỉ và thời gian di chuyển của bên thứ ba chỉ gọi ở ONLINE khi đã bật; công tắc lúc chạy có
hiệu lực với dịch vụ này.

**Kiểm thử độc lập**: máy khách bản đồ giả đếm lời gọi ở ba chế độ. Làm sau khi gộp `feat/goong-geo` (D8).

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T026 [P] [US6] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử AC-F19-17 và AC-F19-18: đếm lời gọi máy khách bản đồ giả; DEGRADED với cờ mặc định và OFFLINE cho 0 lời gọi; ONLINE khi chưa bật dịch vụ cho 0 lời gọi; gợi ý chỉ là ứng viên; đổi chế độ lúc chạy có hiệu lực ngay — backend/tests/test_mode_geo_gate.py — DoD: test_no_geo_call_outside_online và test_online_geo_disabled_by_default viết xong; phần đổi lúc chạy đỏ — bằng chứng: `backend/tests/test_mode_geo_gate.py` (7 ca, ngày 19/12/2026). Mã cổng đã có từ khi gộp `feat/goong-geo` (#16) nên kiểm thử xanh ngay; kiểm bằng cách cố ý làm hỏng mã: đọc chế độ cấu hình thay chế độ lúc chạy thì 2 ca đỏ; bỏ chặn chế độ ở cả `GeoService.configured()` lẫn POL-007 thì 5 ca đỏ; bỏ điều kiện `geo_provider=goong` ở cả hai lớp thì `test_online_geo_disabled_by_default` đỏ (bỏ một lớp thì lớp kia vẫn giữ)

### Cài đặt

- [x] T027 [US6] [GĐ1] [Vai D] [~1h] Cổng cấu hình dịch vụ bản đồ đọc `ModeState` thay `Settings.mode` — backend/src/cuunan/geo/service.py — DoD: T026 xanh; cờ `geo_live_in_degraded` giữ mặc định tắt — bằng chứng: `backend/src/cuunan/service/center.py` truyền `mode=lambda: self.mode` cho `build_geo_service` (đã có từ #16); `geo_live_in_degraded` mặc định tắt; T026 xanh

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T028 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI cho spec, plan và tasks của F19 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F19 ghi phần trợ lý AI soạn và vai đã rà soát — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng F19; plan và tasks nêu ở dòng spec nháp — bằng chứng: `docs/KHAI-BAO-SU-DUNG-AI.md`
- [x] T029 [GĐ0] [Vai E] [~0.5h] Chạy phần GĐ0 của quickstart ở chế độ OFFLINE trong buổi diễn tập rút mạng — specs/019-operating-modes/quickstart.md — DoD: bước 1 đến 3 đạt; kết quả ghi vào mục Hiện trạng — **Đóng không đo** (Hiếu Ngô quyết 03/01/2027, theo đề nghị bỏ buổi rút mạng ở F12 T054): bước 1 và tệp đầu của bước 2 xanh trên máy phát triển [Đã đo: 03/01/2027, `87f63ba7`]; tệp sau của bước 2 và bước 3 chưa chạy trên laptop demo — bằng chứng: `backend/tests/test_mode_offline_s1.py`, `backend/tests/test_mode_cloud_failure.py`, `backend/tests/test_mode_unaccented.py`
- [x] T030 [GĐ1] [Vai E] [~1h] Chạy phần GĐ1 của quickstart sau khi User Story 3 và 4 xong — specs/019-operating-modes/quickstart.md — DoD: bước 4 đến 7 đạt; chuỗi nhật ký hợp lệ sau mọi lần đổi chế độ — Cập nhật 24/12: bước 4 đến 7 đạt ở mức API; còn phần màn hình (nhãn trong 2 giây, công tắc mô phỏng là việc Vai D). — bằng chứng: phần màn hình: `web/e2e/mode-switch.spec.ts`, `web/e2e/mode-auto.spec.ts` (máy chủ thật, 02/01/2027); phần API đã ghi ở trên
- [ ] T031 [GĐ2+] [Vai B] [~0.5h] Viết kiểm thử dòng `drill-script` của POL-013: ở phòng diễn tập được hạ và giữ chế độ, nâng bị chặn; ngoài phòng diễn tập mọi hướng bị chặn — backend/tests/policy/test_pol_013_mode_change.py — DoD: test_drill_script_only_in_drill_room đỏ
- [ ] T032 [GĐ2+] [Vai B] [~0.5h] Thêm hai dòng `drill-script` vào POL-013 theo data-model.md mục 4, đọc `run_mode` của F35 — backend/src/cuunan/policy/rules/pol_013_mode_change.py — DoD: T031 xanh; test_role_direction_matrix vẫn xanh; cần F35 có `run_mode`

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T001 · Vai E · ~1.5h · S1 ở OFFLINE dưới fixture chặn mạng
- T002 · Vai E · ~1h · mô hình đám mây hỏng giữa lượt, tin không mất
- T003 · Vai C · ~1h · tin không dấu, tên xã cũ ở OFFLINE
- T004 · Vai E · ~1h · kiểm thử mô hình cục bộ trên laptop demo
- T005 · Vai E · ~0.5h · đo trong buổi diễn tập rút mạng
- T028 · Vai A · ~0.5h · khai báo AI
- T029 · Vai E · ~0.5h · quickstart OFFLINE phần GĐ0

### GĐ1 (13/12 → 07/01)

- T006 · Vai B · ~1h · kiểm thử ModeState
- T007 · Vai C · ~1h · kiểm thử POL-013
- T008 · Vai B · ~1.5h · kiểm thử API đổi chế độ
- T009 · Vai C · ~1h · kiểm thử tin đang chờ khi đổi chế độ
- T010 · Vai D · ~1.5h · kiểm thử trình duyệt công tắc
- T011 · Vai B · ~2h · ModeState
- T012 · Vai B · ~1h · loại hành động DOI_CHE_DO
- T013 · Vai C · ~1.5h · luật POL-013
- T014 · Vai C · ~0.5h · sổ luật
- T015 · Vai B · ~2h · API đổi chế độ
- T016 · Vai B · ~1h · bản ghi khởi động, khóa mode trong EXTRACT
- T017 · Vai D · ~2h · công tắc trên giao diện
- T018 · Vai B · ~1.5h · kiểm thử bộ theo dõi kết nối
- T019 · Vai D · ~1h · kiểm thử trình duyệt tự hạ
- T020 · Vai B · ~3h · bộ theo dõi kết nối
- T021 · Vai D · ~1.5h · thanh trạng thái hiện lý do
- T022 · Vai E · ~1h · mô phỏng mất mạng
- T023 · Vai C · ~1h · kiểm thử DEGRADED
- T024 · Vai C · ~2.5h · phân đường DEGRADED
- T025 · Vai E · ~2h · đo và chọn ngưỡng độ dài
- T026 · Vai D · ~1.5h · kiểm thử cổng dịch vụ bản đồ
- T027 · Vai D · ~1h · cổng dịch vụ bản đồ đọc ModeState
- T030 · Vai E · ~1h · quickstart phần GĐ1

### GĐ2+ (sau Chung kết)

- T031 · Vai B · ~0.5h · kiểm thử tác nhân drill-script của POL-013
- T032 · Vai B · ~0.5h · dòng drill-script trong POL-013

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F19-01 | `backend/tests/test_mode_offline_s1.py::test_s1_offline_no_network` | T001 |
| AC-F19-02 | `backend/tests/test_mode_local_model.py::test_uncached_offline_uses_local_model` | T004, T005 |
| AC-F19-03 | `backend/tests/test_mode_monitor.py::test_three_failures_downgrade_to_offline` | T018, T020 |
| AC-F19-04 | `backend/tests/test_mode_offline_s1.py::test_offline_opens_no_external_connection`; `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` | T001 |
| AC-F19-05 | `backend/tests/test_mode_cloud_failure.py::test_cloud_failure_mid_run_keeps_message` | T002 |
| AC-F19-06 | `backend/tests/test_mode_api.py::test_commander_switch_logs_one_entry`; `web/e2e/mode-switch.spec.ts` | T008, T010, T015, T017 |
| AC-F19-07 | `backend/tests/policy/test_pol_013_mode_change.py::test_role_direction_matrix` | T007, T013 |
| AC-F19-08 | `backend/tests/test_mode_inflight.py::test_switch_to_offline_keeps_pending` | T009, T011 |
| AC-F19-09 | `backend/tests/test_mode_api.py::test_concurrent_switch_one_wins`; `backend/tests/test_mode_state.py` | T006, T008 |
| AC-F19-10 | `backend/tests/test_api.py::test_health_and_meta`; `backend/tests/test_mode_api.py::test_restart_returns_to_configured_mode` | T008, T016 |
| AC-F19-11 | `backend/tests/test_extraction_service.py::test_llm_failure_falls_back_to_rules` | T003 |
| AC-F19-12 | `backend/tests/test_extraction_service.py::test_live_then_cached` | T004 |
| AC-F19-13 | `backend/tests/test_mode_unaccented.py::test_unaccented_old_commune_offline_not_dropped` | T003 |
| AC-F19-14 | `backend/tests/test_mode_monitor.py::test_flapping_no_oscillation_no_auto_upgrade`; `backend/tests/test_mode_monitor.py::test_probe_continues_only_after_auto_offline` | T018, T020 |
| AC-F19-15 | `web/e2e/mode-auto.spec.ts` | T019, T021 |
| AC-F19-16 | `backend/tests/test_mode_degraded.py::test_degraded_routes_by_length` | T023, T024 |
| AC-F19-17 | `backend/tests/test_mode_geo_gate.py::test_no_geo_call_outside_online` | T026, T027 |
| AC-F19-18 | `backend/tests/test_mode_geo_gate.py::test_online_geo_disabled_by_default` | T026, T027 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: không có việc.
- **User Story 1**: không phụ thuộc. Dùng lại cách dựng S1 của `backend/tests/test_replay.py::test_s1_scenario_safety_bar`.
- **User Story 2**: T004 và T005 cần mô hình ghim theo D5 và bộ đệm đã làm nóng (F07-T007 trước F07-T010). T005 gộp vào
  buổi diễn tập rút mạng duy nhất của Vai E (README mục 4.1 bước 10).
- **User Story 3**: T011 trước T015, T016; T012 trước T013; T013 trước T015. Quyền đổi dựa trên vai đang có ở GĐ0 (tiêu
  đề `X-Actor-Role`); khi F26 có đăng nhập thật thì đổi nguồn vai, luật POL-013 không đổi. Lý do trong bản ghi MODE:DOI
  đi qua bộ che chữ tự do của F02 (F02 plan, `append()`).
- **User Story 4, 5, 6**: cần T011 (ModeState). User Story 5 cần nhà cung cấp cục bộ chạy được; User Story 6 cần gộp
  nhánh `feat/goong-geo` (PR #16) trước.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
GĐ0: T001, T002, T003, T004 khác tệp, chạy cùng lúc được.
GĐ1: T006, T007, T008, T009, T010 khác tệp; sau đó T011 và T012 song song, rồi T013, T015, T016, T017.
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: chỉ làm khối GĐ0. Đây là kiểm thử khóa hành vi đã có và số đo, không đổi mã chạy demo.
2. Sau 12/12: User Story 3 trước (nền cho 4, 5, 6), rồi User Story 4; User Story 5 khi có số đo độ dài; User Story 6
   khi nhánh bản đồ đã gộp.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Việc GĐ0 trễ hạn đóng băng thì đổi nhãn sang [GĐ1] và chuyển khối lịch, không để treo.
- Chạy `python tools/check_specs.py --strict specs/019-operating-modes` trước khi đẩy.

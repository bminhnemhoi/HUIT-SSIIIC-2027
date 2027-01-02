# Kế hoạch triển khai (Implementation Plan): F33 — Trung tâm điều hành tỉnh

**Nhánh**: `spec/F33-province-command` | **Ngày**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/033-province-command/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first), ADR-0007
(giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M3), mục 4.3 (A7), mục 4.4 (quy tắc đồng bộ và xung đột), luồng 1 và luồng 3; luật
"mỗi kết nối ra ngoài phải có bản giả lập" ở `docs/tong-the/02-kien-truc.md` mục 8 (PR #22); spec F01 (PR #17), F02 (PR #18), F18 (PR
#19), F26 (PR #11), F19 (PR #10), F08, F09, F11, F12, F13, F14, F23 (PR #20), F05 (PR #23), F40 (PR #30), F41 (PR #33), F30 (PR #35)

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F33 thêm gói `backend/src/cuunan/province/` và màn tỉnh `/tinh` trên `web/`, chạy trên cùng kho sự vụ, máy trạng thái, bộ giải và nhật ký
với bàn trực xã. Có năm phần:

1. **Phạm vi đa thuê bao**: cây đơn vị quốc gia → tỉnh → xã có phiên bản; ba vai mới của F26 (`truc_tinh`, `chi_huy_tinh`,
   `tong_hop_quoc_gia`); một `ScopeResolver` lấy phạm vi từ tài khoản, lọc mọi điểm đọc và sự kiện trực tiếp, trả một thân 403 chung cho
   mọi lần đọc ngoài phạm vi và ghi `ACCESS:CROSS_SCOPE_DENIED` không kèm dữ liệu sự vụ; chính sách hàng trên Postgres khi F27 bật
   Postgres.
2. **Bức tranh chung**: bản đồ nhiệt ô lục giác tính ở máy chủ; `OverloadTracker` theo quy tắc cố định có ngưỡng thả; danh sách liên
   xã; hàng "chưa rõ xã" với xã ứng viên do bước định vị của F08 trả; bảng nguồn lực từ quyền sở hữu đội.
3. **Đề nghị hỗ trợ**: mỗi lần chỉ huy xã leo thang (F14) sinh một `SupportRequest`; tỉnh nhận, trả lại hay điều đội; đề xuất của tỉnh
   gọi cùng hàm thuần của bộ giải F14 và đi qua cùng điểm dừng duyệt; luật phạm vi điều động mới (số do chủ F18 cấp) chặn người duyệt
   sai cấp hay sai tỉnh.
4. **Kết nối và tiếp quản**: `CommuneLinkSource` (nhịp của nút biên F34 hoặc bản mô phỏng) và `LinkTracker` theo luật ba nhịp của F19;
   tiếp quản chỉ do chỉ huy tỉnh bắt đầu khi xã mất kết nối, không tự kết thúc; trong lúc tiếp quản, vai tỉnh làm việc của bàn trực xã
   với sự vụ của xã đó, mỗi bản ghi mang `takeover_id`; xung đột giao đội vào hàng xung đột của F34.
5. **What-if, bàn giao ca, tổng quan quốc gia**: what-if chạy hàm thuần của bộ giải trên ảnh chụp bất biến, trả `SimulatedPlan` không
   có trường duyệt; bàn giao ca soạn từ một giao dịch chỉ đọc, xác nhận có mã băm; bản tổng quan quốc gia là mô hình danh sách cho phép,
   qua luật xuất tổng quan mới (trường cấm và quét giá trị) sau khi chỉ huy tỉnh duyệt.

F33 không dùng mô hình ngôn ngữ, không thêm trạng thái sự vụ, không viết bộ giải mới. Tổng: 108 việc, cả 108 ở GĐ2+, khoảng 170,5 giờ;
đợt 1 (làm trên bản mô phỏng ba xã, hai tỉnh, trước khi có tỉnh thật và nút biên) 104 việc khoảng 161,5 giờ, đợt 2 (khi có tỉnh thí
điểm, quy chế tiếp quản đã ký và nút biên F34) 4 việc khoảng 9 giờ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, `sse-starlette` đã có; `h3` 4.5.1 (Apache-2.0, mới) cho ô lục giác;
bộ giải `plan_dispatch` của F14 (`backend/src/cuunan/dispatch/solver.py:51`, `pyvroom` đã có ở `backend/pyproject.toml:18`); cây đơn vị
sinh từ `vietnamadminunits` đã có (`backend/pyproject.toml:17`); bộ định tuyến tránh vùng của F23 và phép tính mực nước của F40 cho
what-if; bộ nhận dạng dữ liệu cá nhân của `backend/src/cuunan/nlp/` cho luật xuất tổng quan. `web/` không thêm gói: bản đồ dùng
`maplibre-gl` đã có (`web/src/components/map/incident-map.tsx:5`) và thành phần của F41; TanStack Query (đã có) cho các bảng

**Lưu trữ (Storage)**: kho trong bộ nhớ ở bản mô phỏng; mười một bảng Postgres, cột `admin_unit.province_code` và chính sách hàng khi F27
bật Postgres (data-model.md mục 4). Lần chạy what-if lưu ở bảng riêng, không vào nhật ký quyết định. Bản tổng quan đã xuất lưu kèm kết
quả của luật

**Kiểm thử (Testing)**: pytest `backend/tests/test_province_models.py`, `test_org_tree.py`, `test_province_scope_matrix.py`,
`test_province_scope.py`, `test_province_overload.py`, `test_province_heatmap.py`, `test_province_picture.py`,
`test_province_support.py`, `test_commune_link_contract.py`, `test_commune_link_toggle.py`, `test_province_takeover.py`,
`test_province_whatif.py`, `test_province_handover.py`, `test_province_national.py`, `test_province_rls.py` (đánh dấu `postgres`),
`test_province_load.py`, `backend/tests/policy/test_dispatch_scope.py`, `backend/tests/policy/test_national_export.py` (đều mới);
Playwright `web/e2e/province.spec.ts` (mới); hồi quy `test_state_machine.py`, `tests/policy/test_pol_004_dispatch_approval.py`,
`test_geo.py`, `test_api.py`, `test_schema_sql.py`, kiểm thử của F13, F14, F26, `web/e2e/smoke.spec.ts`. Bộ kiểm thử hợp đồng nhịp với
nút biên thật đánh dấu `real`, không chạy trong CI thường. Không cần ca promptfoo: F33 không gọi mô hình ngôn ngữ

**Nền tảng đích (Target Platform)**: máy chủ của hệ thống chung ở tỉnh; màn tỉnh trên máy của trung tâm điều hành tỉnh (màn hình lớn và
laptop); tài khoản cấp quốc gia chỉ tải tệp

**Loại dự án (Project Type)**: ứng dụng web: gói mới `backend/src/cuunan/province/`, router mới `backend/src/cuunan/api/province.py`, sửa
nhỏ ở mã của F01, F08, F12, F13, F14, F18, F26; nhóm trang `(province)` trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: đánh dấu quá tải ≤ 30 giây sau khi dữ liệu đổi, phân vị 95 [Mục tiêu]; màn tỉnh vẽ xong
với 100 xã và 5.000 sự vụ mở ≤ 3 giây [Mục tiêu]; sự kiện màn tỉnh gộp mỗi 2 giây [Mục tiêu]; nhịp kết nối mỗi 30 giây, mất kết nối
sau 3 nhịp lỡ [Mục tiêu]; what-if xong trong 60 giây [Mục tiêu]

**Ràng buộc (Constraints)**: phạm vi chỉ từ tài khoản, đọc ngoài phạm vi trả một thân chung (AG6); tỉnh không xếp lại mức, quá tải do
quy tắc, phương án do bộ giải (AG2); lệnh điều đội của tỉnh sau cổng duyệt, xuất tổng quan sau duyệt và luật (AG3); tỉnh không hạ P1
ngoài tiếp quản (AG4); mọi chuyển trạng thái qua máy trạng thái, what-if không chạm trạng thái thật (AG5); bản mô phỏng, what-if và
bản tổng quan từ dữ liệu mô phỏng ghi "mô phỏng", ngưỡng gắn [Mục tiêu] (AG8); tiếp quản không bao giờ tự bắt đầu hay tự kết thúc;
hệ thống không tự chọn bên thắng khi xung đột

**Quy mô/Phạm vi (Scale/Scope)**: một tỉnh thí điểm khoảng 100 xã; một đêm lũ đến 5.000 sự vụ mở [Mục tiêu]; vài cán bộ tỉnh trực
đồng thời; bản mô phỏng ba xã của S1 và một tỉnh tổng hợp thứ hai có hai xã

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/api/main.py:152` | `GET /api/incidents` | Không lọc phạm vi; mọi điểm đọc cần `scope_filter` (T022) |
| `backend/src/cuunan/api/main.py:295` | `GET /api/events` (SSE) | Gửi mọi sự kiện cho mọi kết nối; lọc theo phạm vi (T024) |
| `backend/src/cuunan/api/deps.py:27-37` | Danh tính từ tiêu đề do người gọi tự khai | F26 thay bằng phiên ở GĐ1; F33 chỉ đọc phạm vi từ phiên (T020) |
| `backend/src/cuunan/domain/enums.py:124-128` | `Role` có bốn vai | Thêm ba vai sau khi chủ F26 đồng ý (research.md Q3, T019) |
| `backend/src/cuunan/domain/state_machine.py:49` | Kiểm "người chỉ huy" cho I1 chỉ nhận `chi_huy` | Nhận thêm `chi_huy_tinh` sau khi chủ F01 đồng ý (Q4, T051) |
| `backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py:15` | POL-004 chỉ nhận `chi_huy` | Nhận thêm `chi_huy_tinh`; phạm vi do luật mới kiểm (T051, T052) |
| `backend/src/cuunan/domain/models.py:85` | `Location.commune_code` | Khóa xã sở hữu sự vụ cho phạm vi, quá tải, bản đồ nhiệt |
| `backend/src/cuunan/domain/models.py:87` | `Location.province_name` dạng chữ | Không đủ để lọc; thêm mã tỉnh và xã ứng viên ở bước định vị (T036) |
| `backend/src/cuunan/domain/models.py:233-241` | `Team` không có đơn vị sở hữu | Giữ nguyên `Team`; sở hữu ở `TeamOwnership` (T008, T011) |
| `backend/src/cuunan/geo/locate.py:22` | `locate()` của F08 | Trả thêm mã tỉnh và danh sách xã ứng viên khi chỉ rõ tới tỉnh (T036) |
| `backend/src/cuunan/dispatch/solver.py:51` | `plan_dispatch(incidents, teams, now)` là hàm thuần | Đề xuất của tỉnh (T053) và what-if (T085) gọi thẳng, không bộ giải mới |
| `backend/src/cuunan/service/center.py:601` | `propose_dispatch` qua đồ thị điều động | Đề xuất của tỉnh tạo `DispatchPlan` qua cùng đường (T053) |
| `backend/src/cuunan/service/center.py:621` | Hệ thống tự đưa P1 thiếu đội sang `ESCALATED` | F01 sửa ở GĐ0 để chỉ chỉ huy xã leo thang (F14); F33 móc vào điểm leo thang của F14 (T050) |
| `backend/src/cuunan/policy/engine.py:64` | `check(ProposedAction)` | Hai luật mới gọi qua đây (T052, T099) |
| `backend/src/cuunan/config.py:33-35` | `Settings` với tiền tố `CUUNAN_` | Thêm nguồn nhịp, ngưỡng, thời gian cảnh báo, hạn what-if, khóa băm (T010) |
| `infra/db/schema.sql:51-58` | Bảng `admin_unit` không có mã tỉnh | Thêm `province_code` (T102) |
| `infra/db/schema.sql:89-95` | `app_user` chỉ có một mã xã | Thay bằng `user_scope` nhiều đơn vị, giữ cột cũ tới khi F26 chuyển xong (T102) |
| `web/src/lib/identity.ts:14-18` | Ba danh tính demo của bàn trực xã | Màn tỉnh dùng tài khoản demo của bản mô phỏng (T004, T011) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| `h3` | 4.5.1 | Apache-2.0 | `backend/` | Gom sự vụ theo ô lục giác ở máy chủ (research.md R-04); không có gói đã có nào làm được |

`web/` không thêm gói (research.md R-16). Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` ở T105; `tools/check_licenses.py` kiểm ở T034.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Lệnh điều đội của tỉnh chỉ do `chi_huy_tinh` duyệt (`backend/tests/policy/test_dispatch_scope.py::test_only_province_commander_approves_province_team`, T046); tiếp quản và trả quyền chỉ do người bấm, kèm lý do (`backend/tests/test_province_takeover.py::test_takeover_gate_and_ledger`, T059; `test_takeover_never_auto_ends`, T062); xuất tổng quan sau duyệt của chỉ huy tỉnh (`backend/tests/policy/test_national_export.py::test_value_scan_blocks_with_field_name`, T096) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Mười một hợp đồng mới có validator (data-model.md mục 2) ở `backend/src/cuunan/province/models.py`; `backend/tests/test_province_models.py::test_province_contracts_validate` (T006); `NationalOverview` cấm trường lạ (`backend/tests/test_province_national.py::test_unknown_source_field_never_exported`, T097) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F33 không thêm chuyển trạng thái: `ESCALATED → ASSIGNED` và `PROPOSED → ASSIGNED` trong tiếp quản đi qua điểm duyệt của F14 (`backend/tests/test_province_support.py::test_escalation_to_province_dispatch_through_same_gate`, T043); tỉnh trả lại đề nghị không đổi trạng thái sự vụ (`test_return_keeps_escalated_commune_sees_reason`, T045) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Quá tải do quy tắc cố định (`backend/tests/test_province_overload.py::test_overload_rule_and_latency`, T026); phương án của tỉnh và what-if do hàm thuần `plan_dispatch` (T043, T079); tỉnh không xếp lại mức; F33 không gọi mô hình ngôn ngữ |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Duyệt điều đội của tỉnh qua luật phạm vi điều động và POL-004, sau điểm dừng duyệt của đồ thị điều động (T046, T052, T053); xuất tổng quan qua luật xuất tổng quan (T096, T099); what-if không có tác dụng phụ (`backend/tests/test_province_whatif.py::test_whatif_changes_nothing_real`, T078); tiếp quản là cập nhật có điều kiện, bấm hai lần không sinh hai tiếp quản (`test_concurrent_takeover_one_wins`, T061) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mười loại bản ghi mới (data-model.md mục 7); mỗi lần đổi dấu quá tải đúng một bản ghi (`backend/tests/test_province_overload.py::test_overload_release_hysteresis_logged`, T027); thao tác trong tiếp quản mang `takeover_id` (`backend/tests/test_province_takeover.py::test_takeover_allows_desk_actions_with_takeover_id`, T063); what-if không ghi nhật ký quyết định (T078) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Bản mô phỏng ba xã, hai tỉnh không mở kết nối ra ngoài, ghi "mô phỏng" (`backend/tests/test_commune_link_contract.py::test_sim_link_no_network_and_labelled`, T058; `web/e2e/province.spec.ts` ca "province picture", T032); what-if luôn `simulated=True` (T078); câu hỏi "đóng tuyến" tắt khi không có bộ định tuyến (`test_closure_disabled_without_router`, T080); mọi ngưỡng gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Bản ghi từ chối chỉ có băm HMAC, không dữ liệu sự vụ (`backend/tests/test_province_scope.py::test_denial_identical_and_logged_without_incident_data`, T013); bản tổng quan quốc gia không có trường cấm (`backend/tests/test_province_national.py::test_export_has_no_forbidden_fields`, T095) và qua quét giá trị (T096); không gọi API nước ngoài |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Một gói mới `h3` Apache-2.0 (bảng trên, research.md R-16); `tools/check_licenses.py` trong CI (T034) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Công trình tham khảo không có màn tỉnh, phạm vi đa thuê bao hay tiếp quản; cây đơn vị từ dữ liệu hành chính MIT (T003), bản mô phỏng do đội viết (T004); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T105) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/033-province-command/tasks.md` phủ 31/31 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Màn tỉnh, bàn giao ca và thông báo từ chối tiếng Việt có dấu (`backend/tests/test_province_scope.py::test_province_cannot_write_commune_desk`, T014); tên huyện cũ sau sắp xếp hành chính ("Tây Hòa") vào hàng chưa rõ xã với xã ứng viên (`backend/tests/test_province_picture.py::test_set_owner_from_candidates_only`, T030, T036); phát lại kịch bản S1 trên bản mô phỏng (T032) |

**Kiểm lại sau Phase 1**: 11/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: phạm vi chỉ có một chỗ quyết (`ScopeResolver`)
và một bộ kiểm thử ma trận sinh từ hợp đồng, nên một điểm đọc mới quên lọc sẽ làm kiểm thử đỏ (T012, T020); tỉnh không có đường thứ hai
để giao đội: đề xuất và duyệt của tỉnh đi qua cùng hàm thuần của bộ giải và cùng điểm duyệt của F14, cộng một luật phạm vi (T052,
T053); kết quả what-if là một kiểu khác `DispatchPlan`, không có trường duyệt, nên việc "duyệt nhầm phương án mô phỏng" không biểu diễn
được (T081).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/033-province-command/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-16, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, thay đổi ở hợp đồng khác, bảng Postgres, vòng đời, nhật ký, tệp dữ liệu
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE trên bản mô phỏng và bảng kết quả đo
├── contracts/
│   ├── tenancy-scope.md   # nguồn phạm vi, hành vi từ chối, điểm đọc × vai, thao tác ghi × vai, SSE, chính sách hàng
│   ├── province-api.md    # điểm HTTP của màn tỉnh, thứ tự xử lý, sự kiện SSE
│   ├── commune-link.md    # giao diện nhịp, trình theo dõi ba nhịp, bộ kiểm thử hợp đồng, báo cáo của nhịp thật
│   └── whatif.md          # câu hỏi, các bước, chỉ số, bảo đảm cô lập
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/province/models.py           # (mới) mười một hợp đồng
backend/src/cuunan/province/org_tree.py         # (mới) cây đơn vị, mở rộng tỉnh, ánh xạ mã
backend/src/cuunan/province/sim.py              # (mới) nạp bản mô phỏng ba xã, hai tỉnh
backend/src/cuunan/province/scope.py            # (mới) ScopeResolver, scope_filter, require_in_scope, bản ghi từ chối
backend/src/cuunan/province/authz.py            # (mới) kiểm quyền ghi theo vai và tiếp quản
backend/src/cuunan/province/overload.py         # (mới) OverloadTracker
backend/src/cuunan/province/heatmap.py          # (mới) gom ô lục giác
backend/src/cuunan/province/picture.py          # (mới) liên xã, chưa rõ xã, nguồn lực
backend/src/cuunan/province/events.py           # (mới) gộp sự kiện màn tỉnh
backend/src/cuunan/province/support.py          # (mới) vòng đời đề nghị hỗ trợ, cảnh báo
backend/src/cuunan/province/dispatch.py         # (mới) đề xuất của tỉnh qua bộ giải F14
backend/src/cuunan/province/link.py             # (mới) LinkTracker, bật nguồn edge có điều kiện
backend/src/cuunan/province/link_sim.py         # (mới) nguồn nhịp mô phỏng
backend/src/cuunan/province/takeover.py         # (mới) tiếp quản, cảnh báo quá hạn
backend/src/cuunan/province/conflicts.py        # (mới) sự kiện giao đội của tỉnh, hàng xung đột qua giao diện F34
backend/src/cuunan/province/whatif/             # (mới) snapshot.py, scenarios.py, metrics.py, runner.py
backend/src/cuunan/province/handover.py         # (mới) soạn bàn giao ca
backend/src/cuunan/province/national.py         # (mới) bản tổng quan quốc gia
backend/src/cuunan/policy/rules/pol_dispatch_scope.py   # (mới) luật phạm vi điều động, số do chủ F18 cấp
backend/src/cuunan/policy/rules/pol_national_export.py  # (mới) luật xuất tổng quan, số do chủ F18 cấp
backend/src/cuunan/api/province.py              # (mới) điểm của màn tỉnh, tiếp quản, what-if, bàn giao, tổng quan
backend/src/cuunan/api/main.py                  # lọc phạm vi các điểm đọc và SSE
backend/src/cuunan/domain/enums.py              # ba vai mới (F26)
backend/src/cuunan/domain/state_machine.py      # `chi_huy_tinh` trong tập vai chỉ huy (F01)
backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py  # `chi_huy_tinh` (F18)
backend/src/cuunan/geo/locate.py                # mã tỉnh, xã ứng viên (F08)
backend/src/cuunan/service/center.py            # móc leo thang (F14) và trả về hàng chờ (F13)
backend/src/cuunan/config.py                    # nguồn nhịp, ngưỡng, thời gian của màn tỉnh
backend/pyproject.toml                          # `h3`
infra/db/schema.sql                             # mười một bảng, `admin_unit.province_code`, chính sách hàng
infra/edge/README.md                            # báo cáo kiểm thử hợp đồng của nhịp thật
data/tools/build_org_units.py, data/reference/org_units.csv, data/reference/national_forbidden_fields.txt   # (mới)
data/reference/province_teams.json, data/province_sim/   # (mới)
web/src/app/(province)/layout.tsx, web/src/app/(province)/tinh/page.tsx   # (mới) màn tỉnh
web/src/components/province/                    # (mới) side-panels, support-queue, commune-panel, whatif-panel, handover-view, national-view
web/src/components/console/incident-detail.tsx  # trạng thái đề nghị hỗ trợ (F12)
web/src/components/console/takeover-banner.tsx  # (mới) dải tiếp quản ở bàn trực xã (F12)
web/e2e/province.spec.ts                        # (mới)
```

**Quyết định cấu trúc**: gói `province/` riêng vì màn tỉnh có thực thể và vòng đời riêng (đề nghị hỗ trợ, tiếp quản, what-if), nhưng
không có kho, máy trạng thái hay bộ giải thứ hai: mọi thao tác đổi sự vụ đi qua mã của F01, F13, F14. Nhóm trang `(province)` có layout
riêng để màn tỉnh không thừa hưởng điều hướng của bàn trực xã. Mỗi chỗ sửa vào mã của F01, F08, F12, F13, F14, F18, F26 là một việc
riêng có DoD "kiểm thử của tính năng đó vẫn xanh" (data-model.md mục 3); riêng vai mới chờ chủ F26, tập vai chỉ huy chờ chủ F01 và F18.
Đường dẫn khớp danh mục (`docs/FEATURES.md` mục 3).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Cây hành chính quốc gia → tỉnh → xã có phiên bản, sinh từ cùng nguồn của F08.
- R-02 Lọc phạm vi hai lớp (một `ScopeResolver` và chính sách hàng), từ chối đồng nhất.
- R-03 Ba vai riêng cho tỉnh và cấp quốc gia trong bảng quyền của F26.
- R-04 Bản đồ nhiệt ô lục giác tính ở máy chủ.
- R-05 Quy tắc quá tải có số tối thiểu và ngưỡng thả.
- R-06 Sự vụ liên xã theo tin gốc; hàng chưa rõ xã với xã ứng viên, người chọn.
- R-07 Đề nghị hỗ trợ sinh từ thao tác leo thang của chỉ huy xã.
- R-08 Tỉnh điều đội bằng bộ giải và cổng duyệt của F14, cộng luật phạm vi điều động.
- R-09 Trạng thái kết nối của xã theo luật ba nhịp, nguồn thật hoặc mô phỏng.
- R-10 Tiếp quản: một tiếp quản hiệu lực mỗi xã, không tự kết thúc.
- R-11 Xung đột khi xã có kết nối lại vào hàng xung đột của F34.
- R-12 What-if trên ảnh chụp bất biến, kết quả là một kiểu không duyệt được.
- R-13 Bàn giao ca soạn từ một ảnh chụp đọc, xác nhận có mã băm.
- R-14 Bản tổng quan quốc gia: danh sách cho phép, trường cấm, quét giá trị.
- R-15 Hiệu năng màn tỉnh: tính ở máy chủ, gộp sự kiện, vẽ theo mức phóng.
- R-16 Giấy phép: một gói mới `h3` (Apache-2.0).
- Bảy câu hỏi chờ trả lời (đội của tỉnh, quy chế tiếp quản, vai mới của F26, tập vai chỉ huy của F01 và F18, trường bản tổng quan,
  ngưỡng quá tải, nhịp và hàng xung đột của F34), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F33 dùng; mười một hợp đồng mới có validator; mười thay đổi ở hợp đồng của tính năng khác (vai
  và bảng quyền, I1, POL-004, điểm leo thang, lệnh trả về, bàn trực xã, bước định vị, nhịp và hợp nhất của nút biên, danh mục luật, danh
  mục bản ghi); mười một bảng Postgres và chính sách hàng; vòng đời đề nghị hỗ trợ; trạng thái kết nối và vòng đời tiếp quản; mười bản
  ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục); bốn nhóm tệp dữ liệu.
- **contracts/**: `tenancy-scope.md` (nguồn phạm vi, từ chối, ma trận đọc và ghi theo vai, SSE, chính sách hàng), `province-api.md` (điểm
  HTTP, thứ tự xử lý, sự kiện SSE), `commune-link.md` (giao diện nhịp, trình theo dõi, bộ kiểm thử hợp đồng, bật nhịp thật),
  `whatif.md` (câu hỏi, các bước, chỉ số, bảo đảm cô lập).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F33 ở OFFLINE, thử tay trên bản mô phỏng (đọc ngoài phạm vi, xã quá
  tải, gán xã sở hữu, đề nghị hỗ trợ, tiếp quản và trả quyền, what-if, bàn giao ca, xuất tổng quan bị chặn), và bảng kết quả đo.

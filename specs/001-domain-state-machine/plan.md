# Kế hoạch triển khai (Implementation Plan): F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/001-domain-state-machine/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0001 (`docs/adr/0001-supervisor-tat-dinh-ban-giao-co-kieu.md`), ADR-0003 (`docs/adr/0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md`), ADR-0007 (`docs/adr/0007-chinh-sach-giay-phep.md`), ADR-0008 (`docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md`); `docs/kien-truc/README.md` mục 5 và 6

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; mã `backend/src/` không đổi từ commit này tới đầu nhánh `docs/speckit-specs`)

<!--
  Plan của F01, viết theo mẫu .specify/templates/overrides/plan-template.md. Plan được dùng tên công nghệ và
  đường dẫn mã thật. Tự kiểm: python tools/check_specs.py specs/001-domain-state-machine
-->

## Tóm tắt (Summary)

Phần lớn F01 đã có trong mã: 16 trạng thái, bảng 24 chuyển `ALLOWED`, hàm `transition()` kiểm I1, I2, I6 rồi
ghi một bản ghi, các hàm `p1_overdue()` và `should_go_stale()`, 13/15 hợp đồng Pydantic v2 có gốc `Strict`
cấm trường lạ. 7/25 kịch bản chấp nhận đạt, 7 đạt một phần, 11 chưa có (spec, mục Hiện trạng; AC-F01-15 hạ
từ Đạt xuống Một phần khi phản biện ngày 10/12/2026 vì kiểm thử chưa khẳng định nội dung bản ghi hạ P1).

GĐ0 (trước 16:00 11/12) chỉ làm bốn việc nhỏ, có kiểm thử viết trước, theo thứ tự rủi ro demo giảm dần:
(1) giữ sàn P1 khi xếp lại bằng hàm thuần `keep_p1_floor()` trong `domain/state_machine.py`, gọi ở
`CommandCenter._retriage()` (bản đã gộp ở PR #46 đặt hàm thuần ở tầng dịch vụ, `_hold_p1`, và cho đề nghị hạ của
hệ thống đi qua POL-001; tách vào lõi miền là T022, GĐ1); (2) chặn ở `check_invariants()` để chỉ người chỉ huy vào được `ESCALATED`, và sửa
`step_propose()` để thôi tự leo thang mà ghi cảnh báo `ALERT:P1_KHONG_DU_DOI`, hai thay đổi trong một commit
(F01 làm trọn; spec F03 chính, PR #7, không nhận phần này);
(3) kiểm tra vùng hoạt động: giá trị `OperatingArea` (mới) đọc từ `Settings`, kiểm ở validator của
`Location` và `ExtractedRequest` qua ngữ cảnh kiểm tra của Pydantic, bước định vị gạt tọa độ ngoài vùng và
hỏi lại; (4) sự vụ mới bắt đầu ở `RECEIVED`, bỏ phép gán thẳng `inc.state = S.RECEIVED`, thêm kiểm thử tĩnh
chặn gán thẳng. GĐ1 thêm kiểm thử thuộc tính (thư viện chuẩn `random`, hạt giống cố định), bảng
`ALLOWED_ACTORS`, hai chuyển ra khỏi `ESCALATED`, khóa gán trạng thái lúc chạy, ghi nhật ký nguyên tử và đủ
kiểm tra ngữ nghĩa cho 15 hợp đồng.

**Cập nhật tối 10/12 (sau khi PR #46 gộp, merge `756a361`)**: việc (2) đã xong (T009, T010). Việc (3) đã xong ở phần
lõi miền (T016, T017) theo D7 với thiết kế khác: một `OperatingArea` ở `geo/area.py` dựng từ `operating_provinces`,
`Location` mang `in_area` thay vì ném lỗi, không dùng ngữ cảnh kiểm tra (research.md R-02, data-model.md mục 1.1–1.3). Theo D3, bảng chuyển trên
nhánh tích hợp có 26 chuyển ngay ở GĐ0 (`ESCALATED → PROPOSED`, `ESCALATED → RESOLVED`); T036 chốt bộ chuyển cuối ở GĐ1.
Đối chiếu lại ở `756a361`: 8/25 kịch bản cũ đạt, 10 đạt một phần, 7 chưa có. Yêu cầu đổi hợp đồng của spec khác thành
ba story mới: User Story 8 [GĐ1] cho F05 (PR #23), F19 (PR #10), F38 (PR #25); User Story 9 và 10 [GĐ2+] cho F29 (PR #34),
F31 (PR #36), F33 (PR #37), F34 (PR #38), F35 (PR #39), F36 (PR #44), F37 (PR #51), F42 (PR #52), F43 (PR #57); 13 kịch bản mới
AC-F01-26 đến AC-F01-38 đều chưa có (research.md R-11, R-12, R-13; sổ đăng ký ở data-model.md mục 1.7). Việc làm mã đã có ở spec đề nghị thì để ở đó, F01 viết kiểm thử trước và duyệt.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`). Giao diện chỉ đổi một chỗ nhỏ ở `web/src/lib/events.tsx` (TypeScript) để hiện cảnh báo thiếu đội

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (hợp đồng, `ValidationInfo.context`), pydantic-settings (`Settings`), thư viện chuẩn (`random`, `ast`, `dataclasses`); FastAPI + SSE chỉ dùng lại cơ chế hiện có để trả lỗi 409 và phát sự kiện `alert`

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/` (GĐ0); nhật ký `backend/src/cuunan/ledger/` (chuỗi băm, ADR-0008). Bảng chuyển không lưu trong cơ sở dữ liệu; enum trạng thái khớp `infra/db/schema.sql` (kiểm bởi `backend/tests/test_schema_sql.py::test_sql_enum_matches_domain`)

**Kiểm thử (Testing)**: pytest `backend/tests/` (`test_state_machine.py`, `test_models.py`, `test_center_flow.py`, `test_state_machine_property.py` (mới, GĐ1)); không dùng promptfoo vì tính năng không gọi LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (`CUUNAN_MODE=OFFLINE`, giá trị mặc định ở `backend/src/cuunan/config.py:38`); CI ubuntu-latest (`.github/workflows/ci.yml`)

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`; F01 nằm trọn trong `backend/src/cuunan/domain/` cộng các điểm gọi ở `service/center.py`, `fusion/dedup.py`, `geo/locate.py`

**Mục tiêu hiệu năng (Performance Goals)**: kiểm thử thuộc tính 1.000 chuỗi chạy ≤ 10 giây trên CI [Mục tiêu]; kiểm tra vùng hoạt động là so khung bao, chi phí không đáng kể so với trích xuất (không đặt mục tiêu riêng)

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); không gửi dữ liệu cá nhân ra ngoài (AG6); không thêm phụ thuộc (hypothesis là MPL-2.0, cần duyệt riêng theo ADR-0007); không đổi bảng chuyển trước giờ đóng băng 16:00 11/12; không sửa phần đang làm — nhánh feat/goong-geo (gợi ý địa chỉ trực tuyến, luật POL-007, `geo/` phía trực tuyến, khung bao địa bàn `AdminResolver.operating_bbox()`); nhánh này cũng sửa `service/center.py`, nên các việc GĐ0 chạm tệp này rebase lên nhánh nếu nhánh gộp trước

**Quy mô/Phạm vi (Scale/Scope)**: 16 trạng thái, 26 chuyển từ GĐ0 (D3; trước PR #46 là 24), 27 ở GĐ1 sau T036 (Vai A duyệt 18/12/2026) và GĐ2+ thêm chuyển thu hồi `ASSIGNED → TRIAGED`, 4 vai trò (GĐ2+ thêm 3 vai của F33), 3 loại tác nhân (GĐ2+ thêm loại đối tác của F36), 15 hợp đồng (GĐ1 thêm hợp đồng con `ReportedLocation`); kịch bản S1 (77 tin) dùng để phát lại kiểm hồi quy; một tỉnh hoạt động (Đắk Lắk sau sắp xếp)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/domain/enums.py` | từ vựng: `IncidentState`, `Priority`, `ActorKind`, `Role`, `EvidenceType`, `CallbackResult` | đủ; khớp lược đồ SQL |
| `backend/src/cuunan/domain/state_machine.py` | `ALLOWED` (19-36), `Actor`, `check_invariants()` (59-71), `transition()` (74-97), `p1_overdue()` (103-109), `should_go_stale()` (112-117) | đổi trạng thái ở dòng 86 trước khi ghi ở dòng 89 (không nguyên tử); chưa kiểm tác nhân cho `ESCALATED`; không có lối ra khỏi `ESCALATED` ngoài `ASSIGNED` |
| `backend/src/cuunan/domain/models.py` | 13 hợp đồng; `Strict` (51-54); validator `Location` (92-100), `ExtractedRequest` (134-142), `EvidenceItem` (157-161), `TriageDecision` (182-191); `Incident` (194-227) | `Incident.state` mặc định `CLUSTERED` (dòng 200); chỉ so khung lãnh thổ Việt Nam (36-48); thiếu `SitRep`, `CAPAlert` (F17); `Assignment`, `CitizenMessage`, `ProposedAction`, `PolicyVerdict`, `DecisionLogEntry`, `Incident` chưa có kiểm tra ngữ nghĩa |
| `backend/src/cuunan/service/center.py` | `_walk()` (198-200) gọi `transition()`; `_retriage()` (322-342); `_check_priority_change()` (458-474) gọi POL-001; `step_propose()` (612-623); `tick()` (757-780) | gán thẳng `inc.state = S.RECEIVED` ở dòng 293; `_retriage()` thay quyết định P1 của hệ thống bằng mức thấp hơn; `step_propose()` tự chuyển P1 thiếu đội sang `ESCALATED` (618-622; nơi duy nhất trong mã dẫn vào `ESCALATED`) |
| `backend/src/cuunan/fusion/dedup.py` | `new_incident()` (224-237) | tạo sự vụ ở `CLUSTERED` (dòng 236) rồi bị gán lại ở `center.py:293` |
| `backend/src/cuunan/geo/locate.py` | `locate()`: tọa độ trong tin thành `TOA_DO`, độ tin cậy 0,9 (38-40) | không so với địa bàn; phần gợi ý trực tuyến đang làm — nhánh feat/goong-geo |
| `backend/src/cuunan/config.py` | `operating_provinces` (55), `p1_escalation_minutes = 30` (68), `stale_after_hours = 6.0` (69) | chưa có khung tọa độ vùng hoạt động; T = 30 khác mặc định 10 phút của tài liệu kiến trúc (research.md R-07) |
| `backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py` | POL-001 chặn tác nhân không phải người hạ P1 (13-27) | chỉ được gọi ở thao tác của người, không ở `_retriage()` |
| `backend/src/cuunan/api/main.py` | `ValueError` (gồm `TransitionError`, lỗi kiểm tra Pydantic) → 409 (82-86); `PermissionError`, `PolicyViolationError` → 403 (69-79) | không cần đổi ở GĐ0; GĐ1 thêm ba endpoint (contracts/http-state-surface.md) |
| `web/src/lib/events.tsx` | xử lý sự kiện SSE `alert` loại `P1_QUA_HAN` (112-128) | chưa hiện loại `P1_KHONG_DU_DOI` |
| `backend/tests/test_state_machine.py`, `backend/tests/test_models.py`, `backend/tests/test_center_flow.py`, `backend/tests/policy/test_pol_001_p1_downgrade.py` | kiểm thử hiện có (xem spec, mục Hiện trạng) | chưa có ca `TRIAGED → ASSIGNED`, chưa đếm "đúng một cảnh báo", chưa có kiểm thử thuộc tính |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới; kiểm thử thuộc tính dùng `random` của thư viện chuẩn thay cho hypothesis (MPL-2.0, cần trưởng nhóm duyệt riêng theo ADR-0007) | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Giao đội chỉ qua người chỉ huy (`backend/src/cuunan/domain/state_machine.py:63-65`, `backend/tests/test_state_machine.py::test_i1_only_commander_assigns`); vào `ESCALATED` chỉ người chỉ huy (T009, xong ở PR #46: `backend/tests/test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation`); hạ P1 chỉ người (T022, T023, `backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1`). Mã hiện tại vi phạm ở `center.py:618-622` và `center.py:322-342`; T009, T010 đã sửa vị trí thứ nhất (PR #46, merge `756a361`; `backend/tests/test_p1_no_team.py::test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free`), T022, T023 sửa vị trí thứ hai trong GĐ0 |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Validator hiện có ở `backend/src/cuunan/domain/models.py:92-100`, `:134-142`, `:182-191`; thêm kiểm tra vùng hoạt động (T016, xong ở PR #46: `backend/tests/test_models.py::TestExtractedRequest::test_out_of_area_location_counts_as_missing`); GĐ1 đủ 15 hợp đồng (T043, T044, T045, `backend/tests/test_models.py::test_contract_inventory`) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Mọi bước đi qua `_walk()` (`backend/src/cuunan/service/center.py:198-200`) trừ phép gán ở `center.py:293`; T008 bỏ phép gán, T005 thêm `backend/tests/test_state_machine.py::test_no_direct_state_assignment_outside_state_machine`; GĐ1 khóa lúc chạy (T040, `backend/tests/test_state_machine.py::test_direct_state_assignment_raises`) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F01 không gọi LLM; `keep_p1_floor()` là hàm tất định; tác nhân `MODEL` không vào được `ASSIGNED`, `REJECTED`, `ESCALATED` (GĐ0) và không chuyển được gì (GĐ1, `backend/tests/test_state_machine.py::test_actor_matrix`) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | F01 không thêm tác dụng phụ ra ngoài. Cảnh báo thiếu đội là sự kiện nội bộ cho bàn trực. Tin hỏi lại vị trí ở AC-F01-12 dùng lại mẫu đã duyệt `HOI_VI_TRI` qua đường gửi hiện có `CommandCenter._send()` (`center.py:377`), đã đi qua cổng chính sách; đường này thuộc F05, F16, F18 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `transition()` ghi đúng một bản ghi (`backend/src/cuunan/domain/state_machine.py:84-96`, `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`); giữ sàn P1 ghi trong bản ghi `TRIAGE` sẵn có, không thêm bản ghi; cảnh báo thiếu đội ghi một bản ghi `ALERT:P1_KHONG_DU_DOI` (T010); GĐ1 ghi nguyên tử (T041, `backend/tests/test_state_machine.py::test_failed_ledger_append_keeps_state`) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Lõi miền không cần mạng; vùng hoạt động đọc từ `backend/src/cuunan/config.py`; mọi kiểm thử chạy ở `CUUNAN_MODE=OFFLINE` (`specs/001-domain-state-machine/quickstart.md`); số chưa đo trong spec đều có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Không thêm trường cá nhân; theo D7 tọa độ ngoài vùng được giữ trong `Location` của sự vụ như mọi tọa độ khác (đã có trước F01), chỉ thêm cờ `in_area` và bán kính; ghim ngoài vùng của người trực bị từ chối trước khi ghi nhật ký; bản ghi `SET_LOCATION` còn chép tọa độ thô là việc của F02 (F02-T027); kiểm thử hiện có `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` vẫn phải xanh |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py` không đổi kết quả; hypothesis (MPL-2.0) không dùng |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thuật ngữ và mã của đội; dữ liệu kiểm thử tổng hợp (số 0900000xxx); T046 ghi khai báo vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | 35/35 AC có dòng trong ma trận của `specs/001-domain-state-machine/tasks.md`; mỗi story có mục kiểm thử đứng trước cài đặt; kiểm thử thuộc tính (mức NÊN của nguyên tắc XI) làm ở GĐ1 như danh mục tính năng (`backend/tests/test_state_machine_property.py`, mới) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Thông điệp lỗi tiếng Việt có dấu nêu mã bất biến (`backend/src/cuunan/domain/state_machine.py:61-71`); AC-F01-11, AC-F01-12, AC-F01-14 dùng tin không dấu, tên huyện và tỉnh cũ, ghim sai (`backend/tests/test_center_flow.py::test_out_of_area_pin_becomes_need_info`) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm tác dụng phụ, không thêm phụ thuộc, không thêm trường dữ liệu cá nhân; ba lỗi của mã hiện tại (CC-01, CC-03) có việc sửa trong khối GĐ0 của tasks.md.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/001-domain-state-machine/
├── spec.md                        # đặc tả, 10 story, 38 kịch bản chấp nhận
├── plan.md                        # tệp này
├── research.md                    # Phase 0: quyết định R-01 … R-10
├── data-model.md                  # Phase 1: hợp đồng, bảng chuyển, bảng tác nhân
├── quickstart.md                  # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── domain-api.md              # API Python của lõi miền
│   └── http-state-surface.md      # bề mặt HTTP và SSE chịu ảnh hưởng
├── checklists/
│   └── requirements.md            # tự rà chất lượng spec
└── tasks.md                       # danh sách việc, lịch, ma trận AC → kiểm thử
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/domain/state_machine.py     # GĐ0: điều kiện ESCALATED; GĐ1: keep_p1_floor() tách từ _hold_p1 (T022), bộ chuyển cuối, ALLOWED_ACTORS, ghi nguyên tử
backend/src/cuunan/domain/models.py            # GĐ0: Location.in_area, ExtractedRequest thiếu location khi ngoài vùng (PR #46); Incident bắt đầu ở RECEIVED
                                               # GĐ1: khóa gán state, validator cho 6 hợp đồng còn thiếu
backend/src/cuunan/geo/area.py                 # GĐ0: OperatingArea dựng từ operating_provinces của config.py (D7, PR #46)
backend/src/cuunan/service/center.py           # GĐ0: bỏ gán thẳng (293), _retriage() giữ P1 qua _hold_p1 và POL-001 (PR #46), set_location() truyền vùng; step_propose() thôi tự leo thang (T010)
                                               # GĐ1: escalate(), return_to_queue(), resolve_escalated()
backend/src/cuunan/fusion/dedup.py             # GĐ0: new_incident() tạo ở RECEIVED
backend/src/cuunan/geo/locate.py               # GĐ0: ghim ngoài vùng mang in_area sai (PR #46); T018: giải tiếp bằng tên xã (phối hợp nhánh feat/goong-geo)
backend/src/cuunan/api/main.py                 # GĐ1: ba endpoint leo thang, trả về hàng chờ, đóng
web/src/lib/events.tsx                         # GĐ0: thông báo nổi tối thiểu P1_KHONG_DU_DOI (hiển thị đầy đủ thuộc F14)
backend/tests/test_state_machine.py            # GĐ0, GĐ1: ca mới
backend/tests/test_models.py                   # GĐ0, GĐ1: ca mới
backend/tests/test_center_flow.py              # GĐ0: ca mới
backend/tests/test_state_machine_property.py   # GĐ1 (mới)
docs/kien-truc/README.md                       # GĐ1: bảng chuyển theo bộ chuyển cuối của T036, sau khi Vai A duyệt
```

**Quyết định cấu trúc**: Mọi quy tắc của F01 nằm ở `domain/` vì đây là tầng gốc không phụ thuộc tầng nào khác
(`docs/kien-truc/README.md` mục 2): `keep_p1_floor()` và `OperatingArea` là hàm và giá trị thuần, kiểm thử
được không cần `CommandCenter`. `service/center.py` chỉ gọi chúng ở đúng điểm (xếp lại, đề xuất, đặt vị trí).
`geo/locate.py` dùng `OperatingArea` của `domain/` chứ không ngược lại, nên không tạo vòng phụ thuộc.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

Ghi chú (không phải vi phạm): nguyên tắc XI khuyến nghị (mức NÊN) kiểm thử thuộc tính cho máy trạng thái;
plan làm việc này ở GĐ1 (US5) đúng như danh mục tính năng. Vai A xác nhận khi duyệt plan.

## Phase 0: Nghiên cứu (research.md)

- R-01 Bảng chuyển tĩnh và một hàm chuyển trung tâm (giữ ADR-0001).
- R-02 Một `OperatingArea` dựng từ tỉnh hoạt động (hợp khung bao huyện cũ, không biên đệm); `Location` mang `in_area` thay vì ném lỗi (D7, PR #46; bản 10/12 sáng dùng ngữ cảnh kiểm tra và biên 10 km, đã thay).
- R-03 Kiểm thử thuộc tính bằng `random` của thư viện chuẩn, hạt giống cố định, không dùng hypothesis.
- R-04 Chỉ người chỉ huy vào `ESCALATED`; hệ thống phát cảnh báo `P1_KHONG_DU_DOI`; F01 sửa cả `step_propose()`.
- R-05 Giữ sàn P1 khi xếp lại bằng `keep_p1_floor()`; không đổi trạng thái.
- R-06 Sự vụ mới bắt đầu ở `RECEIVED`; không ghi bản ghi đổi trạng thái lúc tạo.
- R-07 Giá trị mặc định của T (I4): giữ 30 phút ở GĐ0, chờ trưởng nhóm chốt cho GĐ1.
- R-08 Chặn gán thẳng trạng thái: kiểm thử tĩnh bằng `ast` ở GĐ0, khóa lúc chạy ở GĐ1.
- R-09 Bảng tác nhân được phép cho mọi chuyển của `ALLOWED` (GĐ1).
- R-10 Đường đóng sự vụ khi gọi lại báo đã an toàn: giữ nguyên ở GĐ0, ghi câu hỏi mở.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; hai câu hỏi cho trưởng nhóm (R-07, R-10) đã có giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `OperatingArea` (mới), thay đổi ở `Location`, `ExtractedRequest`, `Incident`, `Settings`; bảng 26 chuyển kèm tác nhân được phép; kiểm kê 15 hợp đồng và kiểm tra ngữ nghĩa còn thiếu; dữ liệu kèm của các bản ghi nhật ký mới.
- **contracts/**: `domain-api.md` cho các hàm Python của lõi miền mà tính năng khác gọi (`transition()`, `check_invariants()`, `keep_p1_floor()`, `OperatingArea`, `p1_overdue()`, `should_go_stale()`); `http-state-surface.md` cho mã lỗi HTTP, sự kiện SSE `alert` và ba endpoint GĐ1.
- **quickstart.md**: lệnh pytest chọn lọc ở chế độ OFFLINE, phát lại S1, kiểm cấu trúc spec; kết quả mong đợi cho từng bước.

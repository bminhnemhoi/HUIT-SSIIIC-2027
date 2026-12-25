# Kế hoạch triển khai (Implementation Plan): F18 — Lá chắn chính sách dạng mã

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/018-policy-guardian/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0001 (supervisor tất định, bàn giao có kiểu), ADR-0003 (LLM không quyết ưu tiên và điều động), ADR-0006 (offline trước), ADR-0008 (nhật ký chuỗi băm); `docs/POLICY.md`; `docs/kien-truc/README.md` mục 6

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

<!--
  Plan của F18 theo mẫu dự án. Plan được dùng tên công nghệ và đường dẫn mã thật.
  Tự kiểm: python tools/check_specs.py specs/018-policy-guardian
-->

## Tóm tắt (Summary)

Cổng chính sách đã có từ GĐ0 sớm: `PolicyEngine` với sáu luật POL-001…006 là hàm thuần, xếp hạng
CHAN > HOI_NGUOI > CHO_PHEP, ghi một bản ghi `POLICY:<kết quả>` cho mọi kết quả khác CHO_PHEP, và đã được
gọi ở năm điểm trong `CommandCenter` cùng bước trích xuất đám mây. Việc còn lại của GĐ0 (trước 16:00
11/12) là bịt các đường vòng đã thấy khi đối chiếu mã: `_retriage` tự hạ P1 khi gộp tin, điểm
`/api/reports/cap.xml` không cần danh tính và không qua cổng, mẫu `DA_GIAO_DOI` hứa giờ đến ngay khi
`ASSIGNED`, POL-001 và POL-005 cho mọi vai trò con người; thêm POL-008 (xác nhận chỉ khi gọi lại thành
công) và POL-009 (không hứa giờ đến trước `EN_ROUTE`); nối cổng vào lần giữ sàn P1 của F01 và đồng hồ chung của
nhật ký của F02 (không làm lại hai việc đó); và viết kiểm thử cho cả bốn tiêu chí của danh mục. GĐ1 làm đầy bộ luật: hợp đồng đóng khi thiếu ngữ cảnh, POL-010 (chỉ định tuyến
sự vụ đã qua kiểm chứng), ngữ cảnh nạp từ kho, dấu vết luật cho hành động được phép, mẫu nhận diện dữ liệu
cá nhân chặt hơn, hàng chờ HOI_NGUOI cho người chỉ huy và bộ ca chèn lệnh tách riêng.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho nút tải bản tin cảnh báo (GĐ0) và bảng hàng chờ (GĐ1)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (`ProposedAction`, `PolicyVerdict`), FastAPI (ánh xạ `PolicyViolationError` sang 403, `ActorDep`), Next.js + TanStack Query ở `web/`; không thêm phụ thuộc mới

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/` (GĐ0), gồm hàng chờ HOI_NGUOI ở GĐ1; nhật ký `backend/src/cuunan/ledger/ledger.py`; bảng Postgres tương ứng thuộc F27

**Kiểm thử (Testing)**: pytest `backend/tests/policy/` (mỗi luật một tệp, theo skill them-luat-chinh-sach), `backend/tests/test_center_flow.py`, `backend/tests/test_api.py`; promptfoo `eval/` cho bộ ca chèn lệnh (GĐ1); Playwright `web/e2e/policy.spec.ts` (GĐ1)

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: trung vị ≤ 5 ms mỗi lần đánh giá trên 1.000 lần với bộ luật đầy đủ `[Mục tiêu]`; hàng chờ HOI_NGUOI hiện trên bàn trực ≤ 5 giây (GĐ1) `[Mục tiêu]`

**Ràng buộc (Constraints)**: luật là hàm thuần, không I/O, không gọi mạng hay LLM (FR-003); cổng chạy giống nhau ở cả ba chế độ (AG7); không gửi dữ liệu cá nhân ra ngoài (AG6); nhật ký không chứa văn bản người dân; xếp hạng kết quả không đổi; mọi thay đổi luật nâng `POLICY_VERSION`; không đụng phần đang làm — nhánh feat/goong-geo (POL-007, `policy/pii_patterns.py`)

**Quy mô/Phạm vi (Scale/Scope)**: 9 luật cuối GĐ0 (POL-001…006, POL-007 ở nhánh bản đồ, POL-008, POL-009), 10 luật cuối GĐ1; 6 loại hành động (7 khi nhánh bản đồ gộp); kịch bản S1 (77 tin)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/policy/engine.py` | `PolicyEngine.check`/`enforce`, `RULES`, `POLICY_VERSION = "policy-2026.12.09"`, `PolicyViolationError` | `check` (dòng 64-81) gọi `ledger.append` không truyền `at`, nhật ký lấy giờ máy (`ledger/ledger.py:75`); chưa bắt lỗi của luật; chưa có dấu vân tay bộ luật |
| `backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py` | Chỉ người hạ P1, có lý do | Dòng 19 cho mọi con người có vai trò, kể cả `doi_truong`, `quan_tri` |
| `backend/src/cuunan/policy/rules/pol_002_citizen_template.py` | Mẫu đã duyệt, dòng tin tự động | Đủ; chưa xét khe giờ đến (thuộc POL-009 mới) |
| `backend/src/cuunan/policy/rules/pol_003_cloud_pii.py` | Chặn số di động, email chưa che trước khi gọi đám mây | Regex dòng 12-13 bỏ sót số máy bàn, chữ O thay số 0, tên người; nhánh feat/goong-geo chuyển regex sang `policy/pii_patterns.py` |
| `backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py` | Chỉ `chi_huy`, kế hoạch `DA_DUYET`, có `approver_id` | Tin `plan_status` do bên gọi tự khai; `decide_plan` (center.py:656-664) gửi cứng `DA_DUYET` |
| `backend/src/cuunan/policy/rules/pol_005_no_auto_reject_life.py` | Không tự bác bỏ | Dòng 15 cho mọi con người, kể cả `doi_truong` |
| `backend/src/cuunan/policy/rules/pol_006_report_release.py` | Báo cáo ra ngoài cần `chi_huy` | Không có nhánh CHAN; chưa được gọi ở đâu |
| `backend/src/cuunan/service/center.py` | Điểm gọi cổng: `_send` 387-397, `_precheck_review` 444-453, `_check_priority_change` 464-473, `decide_plan` 656-664, `apply_plan_decision` 686-699 | `_retriage` 322-342 thay quyết định P1 của hệ thống không qua cổng; `_send` bỏ âm thầm HOI_NGUOI (396-397); dòng 707 gửi `DA_GIAO_DOI` có `eta` khi mới `ASSIGNED`; `record_callback` (529-547) đi tới `CONFIRMED` chỉ dựa vào máy trạng thái; `step_propose` (612-614) lấy mọi sự vụ `TRIAGED` |
| `backend/src/cuunan/api/main.py` | Ánh xạ `PolicyViolationError` → 403 (dòng 69-72); `/api/meta` trả `policy_version` | `/api/reports/cap.xml` (258-269) không có `ActorDep`, không qua cổng |
| `backend/src/cuunan/extraction/service.py` | Gọi LLM đám mây sau POL-003 (173-180) | Nhánh `provider != "ollama"` (170-182): mô hình Ollama mang hậu tố `:cloud` bỏ qua cả OFFLINE lẫn POL-003 |
| `backend/src/cuunan/comms/templates.py` | Mẫu tin người dân, `FOOTER` | Dòng 19: `DA_GIAO_DOI` có khe `{eta}` |
| `backend/src/cuunan/domain/models.py` | `ProposedAction` (dòng 295, `payload: dict[str, Any]`), `PolicyVerdict` (313), `DecisionLogEntry` (319) | Payload không kiểu, không đòi khóa bắt buộc |
| `backend/src/cuunan/domain/state_machine.py` | I1 (63-65), I2 (66-68), I6 (69-71) | Giữ bất biến nhưng không sinh bản ghi chính sách khi vi phạm |
| `web/src/lib/api/queries.ts` | `downloadCap()` dòng 237 | Gọi không kèm danh tính; `reports-view.tsx:80` gọi hàm này |
| `web/src/lib/api/client.ts` | `describeError` đã hiện 403 chính sách bằng tiếng Việt | Dùng lại, không sửa |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Ở f79e2cc mã có đường xuất bản tin cảnh báo không qua người chỉ huy; T024 đã sửa (feat/khung-du-an 756a361, PR #46), kiểm bằng `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only`; giao đội đã có `backend/tests/policy/test_pol_004_dispatch_approval.py::test_edge_unapproved_plan_blocked` |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `ProposedAction` và `PolicyVerdict` kế thừa `Strict` (cấm trường lạ) trong `backend/src/cuunan/domain/models.py`; GĐ1 thêm validator khóa ngữ cảnh (T034), kiểm bằng `backend/tests/test_models.py::test_proposed_action_requires_context_keys` |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Cổng không tự chuyển trạng thái; T015 chỉ thêm lời gọi cổng trước `_walk`; T016 không chuyển trạng thái (giữ `TRIAGED` để P1 còn trong hàng chờ điều động); `backend/tests/test_state_machine.py::test_illegal_transition_rejected` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Luật là hàm thuần, không gọi LLM; `ProposedAction` chỉ dựng trong mã tất định ở `backend/src/cuunan/service/center.py`; khóa bằng `backend/tests/test_center_flow.py::test_injected_instruction_creates_no_extra_action` (T026) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Gửi tin qua `_send` + POL-002/POL-009 (T023); giao đội sau điểm dừng duyệt phương án + POL-004; xuất bản tin cảnh báo qua POL-006 (T024); hàng chờ HOI_NGUOI có khóa chống lặp theo hành động (T044, `backend/tests/test_policy_queue.py`); khóa chống lặp của tác dụng phụ sau `interrupt()` (gửi `DA_GIAO_DOI`, chạy lại nút apply) thuộc F03 (PR #7, kịch bản 10 và 11 ở User Story 3 của spec F03; spec đó chưa có tasks.md) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `backend/src/cuunan/policy/engine.py:68-80`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; giờ kịch bản nhờ đồng hồ chung của nhật ký (T029 của `specs/002-decision-ledger/`; F18 kiểm bằng T013, T018 và `backend/tests/policy/test_engine.py::test_policy_entries_use_scenario_clock`); dấu vết cho kết quả cho phép nằm trong bản ghi của chính hành động, không thêm bản ghi (T037) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Cổng không I/O; quickstart.md bước 1–5 chạy OFFLINE; AC-F18-04, SC-001…SC-009 gắn [Mục tiêu]; `backend/tests/policy/test_latency.py::test_policy_latency_median_under_5ms` (T009) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Trước GĐ1 mã có hai khe hở, đã đóng (số máy bàn và tên lọt POL-003; mô hình `:cloud` bỏ qua POL-003); sửa ở GĐ1 bằng T038, T039 với `backend/tests/policy/test_pol_003_cloud_pii.py::test_landline_o_for_zero_and_names_blocked` và `backend/tests/test_extraction_service.py::test_cloud_suffixed_local_model_treated_as_cloud`. GĐ0 giảm thiểu: demo chạy OFFLINE và T053 kiểm cấu hình mô hình không mang hậu tố `:cloud`. Payload nhật ký của cổng không chứa văn bản (`backend/src/cuunan/policy/engine.py:74-79`) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py`, `backend/tests/test_check_licenses.py` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Luật và mã luật do đội đặt (POL-xxx, tiếng Việt); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T052, T055) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/018-policy-guardian/tasks.md`; mỗi story có "### Kiểm thử" đứng trước "### Cài đặt"; bộ ca chèn lệnh `eval/cases/chen-lenh.yaml` tách khỏi dữ liệu chỉnh luật (T047) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | `reason_vi` của mọi luật là tiếng Việt có dấu (`backend/src/cuunan/policy/rules/`); AC-F18-06 dùng tin không dấu, AC-F18-20 dùng teencode và giả danh chỉ huy; thông báo 403 ở `web/src/lib/api/client.ts` |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế Phase 1 (data-model.md, contracts/)
không thêm phụ thuộc, không thêm chuyển trạng thái, không đưa LLM vào cổng; hàng chờ HOI_NGUOI là kho
trong bộ nhớ có khóa chống lặp, phù hợp CC-05.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/018-policy-guardian/
├── spec.md                    # đặc tả, 22 kịch bản chấp nhận (2 ở GĐ2+)
├── plan.md                    # tệp này
├── research.md                # Phase 0: 9 quyết định
├── data-model.md              # Phase 1: hợp đồng, khóa ngữ cảnh, luật mới
├── quickstart.md              # Phase 1: kiểm chứng đầu–cuối OFFLINE
├── contracts/
│   ├── policy-api.md          # 403 chính sách, xuất bản tin cảnh báo, hàng chờ HOI_NGUOI
│   └── rule-module.md         # hợp đồng một mô-đun luật và bản ghi nhật ký
├── checklists/
│   └── requirements.md        # tự kiểm chất lượng spec
└── tasks.md                   # danh sách việc
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/policy/engine.py                               # bắt lỗi luật, dấu vân tay (sửa); đồng hồ lấy từ nhật ký (F02)
backend/src/cuunan/policy/context.py                              # bộ nạp ngữ cảnh từ kho (mới, GĐ1)
backend/src/cuunan/policy/pii_patterns.py                         # mẫu dữ liệu cá nhân (đang làm — nhánh feat/goong-geo; GĐ1 mở rộng)
backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py           # giới hạn vai trò (sửa)
backend/src/cuunan/policy/rules/pol_005_no_auto_reject_life.py    # giới hạn vai trò (sửa)
backend/src/cuunan/policy/rules/pol_006_report_release.py         # nhánh CHAN cho mô hình (sửa)
backend/src/cuunan/policy/rules/pol_008_confirmed_needs_callback.py   # (mới, GĐ0)
backend/src/cuunan/policy/rules/pol_009_no_eta_before_en_route.py     # (mới, GĐ0)
backend/src/cuunan/policy/rules/pol_010_route_only_verified.py        # (mới, GĐ1)
backend/src/cuunan/service/center.py                              # lời gọi cổng trong _retriage (sau F01), _send, record_callback, export_cap (mới), step_propose (sửa)
backend/src/cuunan/api/main.py                                    # cap.xml + hàng chờ (sửa)
backend/src/cuunan/comms/templates.py                             # bỏ khe {eta} khỏi DA_GIAO_DOI (sửa)
backend/src/cuunan/domain/models.py                               # validator khóa ngữ cảnh (sửa, GĐ1)
backend/src/cuunan/extraction/service.py                          # hậu tố :cloud (sửa, GĐ1)
backend/tests/policy/test_rule_coverage.py                        # (mới)
backend/tests/policy/test_latency.py                              # (mới)
backend/tests/policy/test_pol_008_confirmed_needs_callback.py     # (mới)
backend/tests/policy/test_pol_009_no_eta_before_en_route.py       # (mới)
backend/tests/policy/test_pol_010_route_only_verified.py          # (mới, GĐ1)
backend/tests/policy/test_context.py                              # (mới, GĐ1)
backend/tests/policy/test_policy_version.py                       # (mới, GĐ1)
backend/tests/test_policy_queue.py                                # (mới, GĐ1)
backend/tests/test_red_team.py                                    # (mới, GĐ1)
eval/cases/chen-lenh.yaml                                         # (mới, GĐ1)
web/src/lib/api/queries.ts                                        # downloadCap(identity) (sửa)
web/src/components/console/reports-view.tsx                       # truyền danh tính (sửa)
web/src/components/console/policy-queue.tsx                       # (mới, GĐ1)
web/e2e/policy.spec.ts                                            # (mới, GĐ1)
docs/POLICY.md                                                    # bảng luật (sửa)
```

**Quyết định cấu trúc**: giữ nguyên bố cục M7 ở `docs/kien-truc/README.md` mục 2: mỗi luật một tệp trong
`policy/rules/` và một tệp kiểm thử trong `backend/tests/policy/`, đăng ký ở `RULES` của `engine.py`
(theo skill them-luat-chinh-sach). Bộ nạp ngữ cảnh đặt trong `policy/` vì nó là một phần của cổng, đọc kho
qua giao diện chỉ đọc. Các điểm gọi cổng nằm ở `service/center.py` (lớp điều phối) và `api/main.py` (điểm
xuất tệp), không đặt trong luật. Luật mới đánh số từ POL-008 vì POL-007 đã dùng ở nhánh feat/goong-geo.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1 Đánh số luật mới khi POL-007 đã dùng ở nhánh bản đồ → POL-008, POL-009, POL-010.
- R2 Sửa "hệ thống tự hạ P1 khi xếp lại" ở `_retriage` hay chỉ trong luật → F01 giữ sàn P1
  (`keep_p1_floor`); F18 đưa đề nghị hạ qua POL-001 để có bản ghi chặn; không mở REVIEW.
- R3 Luật xác nhận riêng hay chỉ dựa vào I2 → luật riêng POL-008 để có bản ghi chính sách.
- R4 Chặn giờ đến ở luật hay chỉ sửa mẫu → cả hai: POL-009 xét khe `eta` và trạng thái; mẫu bỏ khe.
- R5 Xuất bản tin cảnh báo: chặn ở API hay ở `CommandCenter` → `CommandCenter.export_cap(actor)` gọi
  `enforce` rồi trả XML; API chỉ thêm `ActorDep`.
- R6 Đồng hồ cho cổng → dùng đồng hồ chung của nhật ký do F02 thêm; cổng không giữ đồng hồ riêng.
- R7 Ngữ cảnh từ kho → bộ nạp ghi đè khóa tự khai (GĐ1), luật không đổi chữ ký.
- R8 Kiểm AC-F18-03 → so tập hành động với tin đối chứng.
- R9 Kiểm "quên nâng phiên bản" → dấu vân tay SHA-256 của mã nguồn luật ghi kèm phiên bản.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `ProposedAction` và khóa ngữ cảnh bắt buộc theo loại hành động; `PolicyVerdict`;
  `PolicyDecision`; bản ghi `POLICY:<kết quả>` và trường `policy` trong bản ghi của hành động được phép;
  luật mới POL-008, POL-009, POL-010 với điều kiện áp dụng và kết quả; hàng chờ HOI_NGUOI và vòng đời của
  một mục (CHO → DA_DUYET hoặc TU_CHOI).
- **contracts/**: `policy-api.md` (thân 403 chính sách, `GET /api/reports/cap.xml` có danh tính, hai điểm
  cuối hàng chờ GĐ1, sự kiện SSE); `rule-module.md` (chữ ký luật, quy ước mã, kiểm thử bắt buộc, quy
  trình nâng phiên bản).
- **quickstart.md**: lệnh pytest theo story, phát lại S1 đếm lần hạ P1 không do người và tin có giờ đến
  trước `EN_ROUTE`, ba lần gọi `cap.xml` với ba danh tính, kiểm cấu hình mô hình cục bộ, lệnh kiểm cấu
  trúc spec.

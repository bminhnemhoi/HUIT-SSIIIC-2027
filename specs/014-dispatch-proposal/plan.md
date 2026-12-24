# Kế hoạch triển khai (Implementation Plan): F14 — Đề xuất điều động và cổng phê duyệt

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/014-dispatch-proposal/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0001 (supervisor tất định), ADR-0003 (LLM không quyết ưu tiên và điều động), ADR-0004 (VROOM cho MVP, Valhalla và OR-Tools sau), ADR-0006 (offline trước); `docs/kien-truc/README.md` mục 5 và 6; issue #13 mục 5, 6.2, 6.5

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

<!--
  Plan của F14 theo mẫu dự án. Plan được dùng tên công nghệ và đường dẫn mã thật.
  Bản nháp cho chủ spec (xem spec.md). Tự kiểm: python tools/check_specs.py --strict specs/014-dispatch-proposal
-->

## Tóm tắt (Summary)

Phần lớn F14 đã chạy ở commit f79e2cc. `plan_dispatch` dựng bài toán pyvroom trên thời gian di chuyển ước lượng
(đường chim bay × 1,4 ÷ tốc độ phương tiện) và rơi về luật tham lam khi lỗi. Đồ thị điều động LangGraph đi
propose → `interrupt()` → apply. `CommandCenter.decide_plan` kiểm POL-004 trước khi tiếp tục đồ thị, và giao diện
có nút duyệt từng lệnh chỉ bật cho `chi_huy`.

Việc của GĐ0 (trước 16:00 11/12) là sửa năm lỗi đã thấy khi đọc mã:
- điểm ưu tiên cộng dồn làm hai P2 thắng một P1 (`solver.py:46-48`);
- không chặn tọa độ ngoài địa bàn;
- đội được trả về sẵn sàng khi còn việc (`center.py:751-752`);
- số người bị cắt im lặng (`solver.py:94`);
- nhãn "ma trận tính sẵn" sai sự thật (`dispatch-view.tsx:192`).

GĐ0 cũng xác nhận bản sửa thôi tự leo thang (F01 làm, một commit; F03 kiểm phần đề xuất lại) và viết kiểm thử khóa hành vi cho cổng
duyệt.

GĐ1 thêm:
- đổi đội trước khi duyệt và giữ chỗ đội;
- kỹ năng, tách hộ đông người, bảng thời gian theo đường có phiên bản;
- lời diễn giải có kiểm tra;
- thao tác leo thang (lệnh trả về hàng chờ thuộc F13) và thẻ chuyển giao.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho màn điều động

**Phụ thuộc chính (Primary Dependencies)**: pyvroom (đã có, bộ giải), LangGraph 1.3 (`StateGraph`, `interrupt()`, đồ thị điều động), FastAPI (ánh xạ `ValueError` → 409, `PolicyViolationError` → 403), Pydantic v2 (`DispatchPlan`, `Assignment`), Next.js + TanStack Query ở `web/`; không thêm phụ thuộc mới

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/memory.py` (`plans`, `teams`, `incidents`) ở GĐ0; nhật ký `backend/src/cuunan/ledger/`; bảng thời gian theo đường ở `data/reference/travel_time/` (mới, GĐ1); bảng Postgres thuộc F27; lưu bền điểm dừng thuộc F03

**Kiểm thử (Testing)**: pytest `backend/tests/test_dispatch.py`, `backend/tests/test_dispatch_area.py` (mới), `backend/tests/test_center_flow.py`, `backend/tests/test_dispatch_approval.py` (mới); GĐ1 thêm năm tệp kiểm thử điều động, Playwright `web/e2e/dispatch.spec.ts` (mới) và promptfoo `eval/cases/dien-giai-dieu-dong.yaml` (mới)

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: phương án cho 10 sự vụ và 4 đội ≤ 10 giây `[Mục tiêu]`; 200 sự vụ và 50 đội ≤ 10 giây ở GĐ1 `[Mục tiêu]`, đo ngày 24/12/2026 trên máy phát triển thì đạt, chưa đo trên laptop demo (mục "Số đo thời gian giải"); cảnh báo thiếu đội tới bàn trực ≤ 2 giây sau khi lập phương án `[Mục tiêu]`

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7) và không gửi dữ liệu cá nhân ra ngoài (AG6); ngoài ra:
- bộ giải và bảng thời gian chạy cục bộ;
- phân công chỉ do bộ giải quyết (AG2);
- tác dụng phụ chỉ sau `interrupt()` và POL-004 (AG3);
- tra tài liệu hiện hành của pyvroom và LangGraph bằng context7 trước khi sửa (CLAUDE.md);
- GĐ1: gọi LLM diễn giải ngoài `store.lock` (`propose_dispatch` giữ khóa lúc chạy đồ thị; bộ giải đã chạy trước đó, ngoài khóa), để bàn trực không đứng chờ mô hình (T032);
- không đụng phần đang làm — nhánh feat/goong-geo (ma trận thời gian trực tuyến cho đội đường bộ, cấu hình dịch vụ bản đồ).

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 (77 tin; nhãn có hộ 25, 40, 47 và 60 người); ngoài ra:
- 8 đội tổng hợp ở `data/reference/teams.json` (ca nô 6–12 chỗ, đường bộ 4–20 chỗ);
- một tỉnh hoạt động (Đắk Lắk);
- GĐ1 đo ở 200 sự vụ, 50 đội tổng hợp.

### Số đo thời gian giải (T043)

Đo ngày 24/12/2026 trên máy phát triển (Intel Core i5-12450HX, RAM 15,7 GB, Windows 11). Dữ liệu tổng hợp sinh bằng hạt cố
định, có bảng kỹ năng đã duyệt, thời gian di chuyển ước lượng, không hỏi mô hình. Máy đang chạy việc khác trong lúc đo, nên số
dao động và không phải số của máy rảnh. Vì vậy mã cũ và mã mới được đo **lần lượt trên từng cảnh, trong cùng một buổi**.

Riêng bộ giải, chạy trong `backend/`: `python ../eval/arrival_compare.py --timing 8`, và
`--timing 10 --size 60x15`. Mã cũ ở commit b6561bab, mã mới ở commit d243ea9f.

| Cỡ | Số cảnh | Mã cũ: trung vị | Mã cũ: lâu nhất | Mã mới: trung vị | Mã mới: lâu nhất |
|---|---|---|---|---|---|
| 200 sự vụ, 50 đội | 8 | 11,48 s | 14,54 s | 1,81 s | 2,13 s |
| 60 sự vụ, 15 đội | 10 | 0,70 s | 0,82 s | 0,90 s | 1,21 s |

Cả lệnh "Đề xuất phương án" ở 200 sự vụ, 50 đội, chỉ mã mới: `CUUNAN_PERF_RUNS=5 pytest -s tests/test_dispatch_perf.py`.

| Đo gì | Số cảnh | Trung vị | Lâu nhất | Quá 10 giây |
|---|---|---|---|---|
| Cả lệnh đề xuất | 5 | 2,70 s | 2,94 s | 0/5 |
| Như trên, có 5 P1 chờ người xem lại | 5 | 3,70 s | 3,75 s | 0/5 |

- Lần đo trước, cũng ngày 24/12 với mã ở commit `0ca3fd60`: cả lệnh đề xuất trung vị 11,03 s, lâu nhất 19,40 s; có 5 P1 chờ người
  xem lại là 22,59 s và 25,96 s. Hai lần đo khác buổi nên chỉ để tham khảo, không trừ thẳng cho nhau.
- **Ở 60 sự vụ, 15 đội, mục tiêu dưới 1 giây [Mục tiêu] đạt ở trung vị, không đạt ở cảnh lâu nhất** của lượt đo trên, khi máy đang
  dùng hết CPU cho việc khác. Lượt đo ngay trước đó, cùng mã: trung vị 0,69 s, lâu nhất 0,86 s. Bản ở commit cdeb59f9 nhanh hơn
  (0,15 s và 0,19 s) nhưng tìm ít hơn và để sót P1 (research.md, quyết định 6, nhật ký phần rà độc lập).
- **Ca xấu nhất.** Mười sáu bài 200 sự vụ, 50 đội cố ý làm khó (mọi đội tới được mọi sự vụ, U và quãng đường bằng nhau, mọi điểm trùng
  nhau, không có số người, đội một chỗ, đội rất rộng chỗ): lâu nhất 3,89 s (200 P1 cùng U, ít điểm khác nhau, không có số người).
- Bản ở commit cdeb59f9 không có trần: cũng những bài đó mất 9,6 tới 45,5 s, giữ tới 2,1 triệu nhóm trong bộ nhớ. Trần 5.000 bước
  không có tác dụng vì mỗi bước tính quá nhiều nhóm. Một cảnh 8,89 s từng ghi là chưa rõ nguyên nhân nhiều khả năng do VROOM ở mức
  1: riêng nó mất tới 5,8 s trên bài đông, 12,9 s khi máy bận. Ở mức 0 là tối đa 1,0 s.
- **Vì sao nhanh hơn.** VROOM chỉ cần cho phương án khởi đầu nên chạy một lần mỗi bậc thay vì tới ba, ở `exploration_level=0`
  thay vì 5; phần còn lại là bước sửa của `dispatch/arrival.py`, bị chặn bằng số nhóm được tính giá (`MAX_WORK`, bậc P2 một nửa).
  Lần giải để giữ đội cho P1 chờ người xem lại chỉ giải các P1.
- **Khóa kho.** Bộ giải chạy ngoài khóa kho trên bản chụp (`dispatch/proposal.py`), nên tin mới không phải chờ. Lúc lưu, trong khóa,
  bài toán được chụp lại và so; khác thì giải lại trong khóa trên số liệu mới. Khi đó tin mới phải chờ một lần giải.
- Mức `exploration_level` trước đây ghi là việc cần Vai A quyết. Nay đổi cùng cách giải mới, **chờ Vai A xác nhận**.
- Chưa đo trên laptop demo.

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/dispatch/solver.py` | `eligible` (34-43), `_priority` (46-48), `plan_dispatch` (51-67), `_solve_vroom` (70-131), `_solve_greedy` (134-162), `MATRIX_NOTE` (25) | Điểm P2 = U cộng dồn thắng P1; không chặn ngoài địa bàn; `people = min(...)` cắt im lặng (94); `max_tasks=3` (90); chưa truyền kỹ năng; thời gian là ước lượng, không phải ma trận tính sẵn |
| `backend/src/cuunan/dispatch/arrival.py`, `backend/src/cuunan/dispatch/proposal.py` | Bước sửa phương án theo giờ tới nơi; bài toán chụp để giải ngoài khóa kho và phép so lúc lưu (24/12/2026) | research.md, quyết định 6 |
| `backend/src/cuunan/graph/pipelines.py` | `build_dispatch_graph` (101-129): propose → await_approval (`interrupt()`) → apply | Bộ lưu điểm dừng `InMemorySaver` (129): thuộc F03 |
| `backend/src/cuunan/service/center.py` | `PlanDecision` (86-88), `step_propose` (612-644), `decide_plan` (646-673), `apply_plan_decision` (675-723), `team_update` (726-754) | 618-622 hệ thống tự đưa P1 sang `ESCALATED` (F01 sửa ở GĐ0); tắt luôn cảnh báo I4 vì `p1_overdue` bỏ qua `ESCALATED` (`state_machine.py:107`); 707 gửi `DA_GIAO_DOI` kèm giờ đến (F18, F16 sửa); 751-752 trả đội về sẵn sàng sau một việc; quyết định chưa có đổi đội |
| `backend/src/cuunan/domain/models.py` | `Team` (233), `Assignment` (251-256), `DispatchPlan` (259-280) | Chưa có lý do cho sự vụ chưa có đội; chú thích dòng 268 còn ghi "chưa có đội → leo thang" |
| `backend/src/cuunan/domain/state_machine.py` | `ALLOWED` (19-36), I1 (63-65) | `ESCALATED` chỉ ra `ASSIGNED` (32); hai chuyển ra mới do F01 thêm ở GĐ1 |
| `backend/src/cuunan/config.py` | `operating_provinces` (55), `p1_escalation_minutes` (68) | Chưa có khung vùng hoạt động (F01 thêm `OperatingArea` trong `geo/area.py`, có từ PR #46) và ngưỡng tầm với (F14 thêm) |
| `backend/src/cuunan/api/main.py` | Ba đường dẫn điều động (205-217); 403 cho chính sách (69-72); 409 cho `ValueError` (82-86) | Đủ cho GĐ0; GĐ1 thêm trường đổi đội và thao tác leo thang |
| `backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py` | POL-004: chỉ `chi_huy`, kế hoạch `DA_DUYET`, có `approver_id` | Dùng lại, không sửa (F18 sở hữu) |
| `web/src/components/console/dispatch-view.tsx` | Bảng lệnh, danh sách chưa có đội (266-293), nút duyệt và từ chối (305-310) | 192 ghi "ma trận tính sẵn"; 271 nói P1 "đã được chuyển" cấp trên |
| `web/src/lib/api/types.ts` | Kiểu `DispatchPlan`, `Assignment` | Sinh lại bằng `pnpm gen:api` sau khi thêm trường |
| `data/reference/teams.json` | 8 đội tổng hợp có kỹ năng, sức chứa, căn cứ | Đội lớn nhất chở 20 người |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới vào `backend/` hay `web/` ở GĐ0 và GĐ1 | — |

Bảng thời gian theo đường của GĐ1 (T028) dựng bằng một công cụ chạy một lần ngoài sản phẩm, trên dữ liệu đường mở.
Công cụ và giấy phép dữ liệu được ghi trong `data/reference/travel_time/README.md` và khai báo ở T045. Công cụ
không vào `backend/` hay `web/`, nên `tools/check_licenses.py` không đổi (xem research.md, quyết định 5).

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Giao đội cần `chi_huy` sau `interrupt()`: `backend/tests/test_center_flow.py::test_full_rescue_flow`; GĐ0 thêm khóa "không tác dụng phụ sau lần bị chặn" (T016) `backend/tests/test_dispatch_approval.py::test_blocked_approval_has_no_side_effect`; chuyển giao GĐ1 do người bấm, hệ thống không tự gọi: `backend/tests/test_dispatch_handover.py::test_handover_card_never_auto_calls` |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `DispatchPlan` kế thừa `Strict`, validator người duyệt: `backend/tests/test_models.py::test_dispatch_plan_needs_approver_once_decided`. Mã hiện tại chưa gạt tọa độ ngoài địa bàn (nguyên tắc II); T010 sửa ở GĐ0, kiểm bằng `backend/tests/test_dispatch_area.py::test_out_of_area_incident_never_assigned`; validator "mỗi sự vụ chưa có đội có đúng một lý do" ở `backend/src/cuunan/domain/models.py` (T010) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | `step_propose` và `apply_plan_decision` dùng `_walk` qua máy trạng thái; I1: `backend/tests/test_state_machine.py::test_i1_only_commander_assigns`. Mã hiện tại cho hệ thống tự vào `ESCALATED` (`center.py:618-622`), trái phần làm rõ; F01 sửa ở GĐ0, F14 xác nhận ở T013. GĐ1: `backend/tests/test_dispatch_escalation.py::test_system_cannot_escalate` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Bộ giải quyết, không có LLM ở GĐ0. Lỗi điểm ưu tiên làm P2 thắng P1 (`solver.py:46-48`) T009 sửa ở GĐ0, kiểm bằng `backend/tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1`; GĐ1 lời diễn giải không đổi được lệnh: `backend/tests/test_dispatch_explain.py::test_explanation_cannot_change_assignments` |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | POL-004 kiểm trước khi tiếp tục đồ thị (`center.py:655-664`) và cho từng sự vụ (`center.py:686-699`); gửi lặp bị chặn bằng trạng thái kế hoạch (`center.py:653-654`) và bỏ qua sự vụ không còn `PROPOSED` (`center.py:683-684`); khóa bằng `backend/tests/test_dispatch_approval.py::test_plan_decided_twice_assigns_once` (T016). Lưu bền điểm dừng thuộc F03 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `STATE:*` ghi đúng một bản ghi mỗi chuyển (kiểm thử hiện có chỉ phủ chặng tiếp nhận: `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`); `PLAN:DE_XUAT`, `PLAN:DA_DUYET` ghi một lần mỗi quyết định, khóa bằng `backend/tests/test_dispatch_approval.py::test_plan_decided_twice_assigns_once` (T016); T013 thêm lý do chưa có đội vào `PLAN:DE_XUAT`; T020 ghi bản đề xuất và bản đã sửa, kiểm bằng `backend/tests/test_dispatch_edit.py::test_commander_swaps_team_then_approves` |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Bộ giải chạy cục bộ: `backend/tests/test_api.py::test_health_and_meta` (chế độ OFFLINE). Nhãn "ma trận tính sẵn" sai sự thật (`dispatch-view.tsx:192`) T017 sửa ở GĐ0; nguồn thời gian ghi trong phương án: `backend/tests/test_dispatch_approval.py::test_plan_records_estimated_travel_time_source`. Ngưỡng 10 giây, 80 km, 2 giây đều có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Phương án chứa mã sự vụ, mã đội và lời diễn giải (tên xã, số người, không có định danh); nhật ký không ghi lời diễn giải. Lời nhắc gửi mô hình chỉ có mã, mức, số người, phút, lý do và qua POL-003 (T033, `backend/src/cuunan/dispatch/explain.py`), kiểm bằng `backend/tests/test_dispatch_explain.py::test_cloud_prompt_has_no_pii` |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py` không đổi; công cụ dựng bảng thời gian GĐ1 chạy ngoài sản phẩm, giấy phép ghi ở `data/reference/travel_time/README.md` (T028, T045) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Tên, mô tả và thuật ngữ trong spec, plan, tasks là của đội; khai báo dùng AI ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T041 GĐ0, T045 GĐ1) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận 20 kịch bản trong `specs/014-dispatch-proposal/tasks.md`; mọi việc cài đặt đứng sau kiểm thử đỏ; tính năng dùng LLM ở GĐ1 có ca promptfoo `eval/cases/dien-giai-dieu-dong.yaml` (T031) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F14-07 dùng tin không dấu, teencode, tên huyện và tỉnh cũ: `backend/tests/test_center_flow.py::test_field_input_p1_gets_the_only_team`; nhãn và lý do trên `web/src/components/console/dispatch-view.tsx` viết có dấu (T014, T017); lời hứa giờ đến trước `EN_ROUTE` do F18 và F16 sửa |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ chỉ thêm trường
vào `DispatchPlan` và `Assignment` và một trường vào quyết định phương án (GĐ1), không mở đường tác dụng phụ mới.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/014-dispatch-proposal/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── dispatch-api.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/dispatch/solver.py            # GĐ0: ưu tiên theo bậc, chặn ngoài địa bàn, lý do, cảnh báo sức chứa
backend/src/cuunan/dispatch/skills.py            # (mới, GĐ1) ánh xạ nguy hiểm → kỹ năng
backend/src/cuunan/dispatch/matrix.py            # (mới, GĐ1) nạp bảng thời gian theo đường, quay về ước lượng
backend/src/cuunan/dispatch/explain.py           # (mới, GĐ1) lời diễn giải theo mẫu và bằng LLM
backend/src/cuunan/dispatch/handover.py          # (mới, GĐ1) thẻ chuyển giao
backend/src/cuunan/domain/models.py              # thêm trường cho DispatchPlan, Assignment
backend/src/cuunan/config.py                     # thêm dispatch_max_km
backend/src/cuunan/service/center.py             # GĐ0: trả đội về sẵn sàng đúng lúc, lý do vào nhật ký; GĐ1: đổi đội, giữ chỗ, leo thang
backend/tests/test_dispatch.py
backend/tests/test_dispatch_area.py              # (mới)
backend/tests/test_dispatch_approval.py          # (mới)
backend/tests/test_center_flow.py
backend/tests/test_dispatch_edit.py              # (mới, GĐ1)
backend/tests/test_dispatch_skills.py            # (mới, GĐ1)
backend/tests/test_dispatch_matrix.py            # (mới, GĐ1)
backend/tests/test_dispatch_explain.py           # (mới, GĐ1)
backend/tests/test_dispatch_escalation.py        # (mới, GĐ1)
backend/tests/test_dispatch_handover.py          # (mới, GĐ1)
backend/tests/test_dispatch_perf.py              # (mới, GĐ1)
web/src/components/console/dispatch-view.tsx
web/src/lib/api/types.ts                         # sinh lại bằng pnpm gen:api
web/e2e/dispatch.spec.ts                         # (mới, GĐ1)
data/reference/dispatch_skills.json              # (mới, GĐ1)
data/reference/handover_targets.json             # (mới, GĐ1)
data/reference/travel_time/                      # (mới, GĐ1)
eval/cases/dien-giai-dieu-dong.yaml              # (mới, GĐ1)
```

**Quyết định cấu trúc**: mọi logic điều động nằm trong `backend/src/cuunan/dispatch/` (mô-đun M2 theo
`docs/kien-truc/README.md` mục 2). `CommandCenter` chỉ điều phối bước và trạng thái đội. Bảng tham chiếu cần Vai A
duyệt nằm ở `data/reference/` để duyệt bằng pull request, không nằm trong mã.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

Năm quyết định, ghi ở research.md theo dạng Quyết định / Lý do / Phương án đã cân nhắc:

1. Cách mã hóa thứ tự bậc P1 > P2 cho bộ giải.
2. Chặn ngoài địa bàn: vùng hoạt động của F01 và ngưỡng tầm với.
3. Sức chứa: cảnh báo ở GĐ0, tách lệnh ở GĐ1.
4. Khi nào đội rảnh lại.
5. Nguồn thời gian di chuyển: nhãn trung thực ở GĐ0, bảng theo đường có phiên bản ở GĐ1, ma trận trực tuyến là
   tùy chọn của nhánh khác.

Sau phase này không còn điểm cần làm rõ trong spec và plan. Các câu hỏi chỉ đội quyết được nằm ở mục "Câu hỏi mở"
của research.md, mỗi câu có giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: trường mới của `DispatchPlan` (`unassigned_reasons` ở GĐ0, `travel_time_source` ở GĐ1) và `Assignment`
  (`people_total`, `capacity_warning`); `PlanDecision.swaps` (GĐ1); `PlanExplanation`, `HandoverCard` (GĐ1);
  validator ngữ nghĩa; chuyển trạng thái điều động.
- **contracts/**: `contracts/dispatch-api.md`, gồm ba đường dẫn hiện có của `backend/src/cuunan/api/main.py` và
  hai thao tác GĐ1 (leo thang, chuyển giao).
- **quickstart.md**: lệnh kiểm chứng ở chế độ OFFLINE, gồm kiểm thử và các bước tay trên bàn trực, cùng kết quả
  mong đợi.

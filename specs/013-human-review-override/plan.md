# Kế hoạch triển khai (Implementation Plan): F13 — Duyệt, sửa và ghi đè của con người

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/013-human-review-override/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, V, VI, VIII, XII); ADR-0001 (supervisor tất định, bàn giao có kiểu), ADR-0003 (LLM không quyết ưu tiên); `docs/kien-truc/README.md` mục 5 và 6; spec F01, F02, F18 trên cùng nhánh (để không làm trùng)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

<!--
  Plan của F13 theo mẫu dự án. Plan được dùng tên công nghệ và đường dẫn mã thật.
  Tự kiểm: python tools/check_specs.py --strict specs/013-human-review-override
-->

## Tóm tắt (Summary)

Phần lớn thao tác GĐ0 của F13 đã có trong mã: `CommandCenter.set_priority` đi qua POL-001 và ghi
`PRIORITY_OVERRIDE`; `CommandCenter.review` là điểm dừng `interrupt()` của đồ thị duyệt, chỉ nhận tác nhân
là người, bác bỏ qua POL-005; `record_callback` và `set_location` ghi bằng chứng, nhật ký và đưa sự vụ đi
tiếp; bàn trực có bốn thẻ Duyệt, Gọi lại, Ghim vị trí, Đổi mức. Việc GĐ0 (trước 16:00 11/12) vì vậy chủ yếu
là kiểm thử khóa hành vi cho các tiêu chí của danh mục và bịt ba chỗ hở nhỏ: lý do toàn khoảng trắng (kiểm ở
lớp dịch vụ, sau lời gọi cổng để lý do hạ P1 vẫn trả 403 có mã luật), thẻ Đổi mức và Duyệt hiện cho mọi vai
trò, ô lý do chưa nhắc không ghi dữ liệu cá nhân. Hai lỗi an toàn chạm F13 (hệ thống tự hạ P1 khi xếp lại;
P1 thiếu đội kẹt ở `ESCALATED`) do F01 sửa ở GĐ0 (theo tasks của spec F01; spec F03 ở PR #7 không nhận phần này); F13 viết kiểm thử phía người dùng cho cả hai.

GĐ1 thêm đánh giá độc lập trước (che đề xuất của máy ở mọi đường ra tới bàn trực cho ca có thể là P1, ghi
mức độc lập, tô nổi bất đồng, thống kê tổng hợp), độ chính xác nền lấy từ F24, nút dừng tự động hóa với hàng
đợi thủ công, lệnh trả sự vụ `ESCALATED` về hàng chờ xã, sửa trường, tách, gộp, và xuất nhãn vận hành.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho bảng thao tác của bàn trực

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (`ReviewDecision`, `TriageDecision`, `ProposedAction`), LangGraph (đồ thị duyệt có `interrupt()`, đã có), FastAPI (`ActorDep`, ánh xạ lỗi 403/409); Next.js + TanStack Query + shadcn/ui ở `web/`; không thêm phụ thuộc mới

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/memory.py` (GĐ0); công tắc tự động hóa và đánh giá độc lập ở GĐ1 nằm trong kho cùng sự vụ; nhật ký `backend/src/cuunan/ledger/`; bảng Postgres tương ứng thuộc F27

**Kiểm thử (Testing)**: pytest `backend/tests/test_human_review.py` (mới), `backend/tests/test_api.py`, `backend/tests/test_center_flow.py`; Playwright `web/e2e/human-review.spec.ts` (mới, GĐ0), `web/e2e/blind-first.spec.ts` và `web/e2e/kill-switch.spec.ts` (GĐ1)

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: mỗi lệnh của người trả kết quả ≤ 300 ms trên laptop demo với S1 `[Mục tiêu]`; nhãn "Tự động hóa: ĐÃ DỪNG" hiện trên mọi bàn trực ≤ 5 giây `[Mục tiêu]`

**Ràng buộc (Constraints)**: không gọi LLM ở bất kỳ lệnh nào của F13; mọi đổi trạng thái qua `_walk` → `transition()` (AG5); mọi đổi mức của người qua `_check_priority_change` (POL-001); chạy giống nhau ở ba chế độ (AG7); không đưa lý do người gõ ra mô hình ở nước ngoài (AG6)

**Quy mô/Phạm vi (Scale/Scope)**: 4 lệnh của người ở GĐ0 (đổi mức, duyệt, gọi lại, ghim), thêm 8 lệnh ở GĐ1; 28 kịch bản chấp nhận; kịch bản S1 (77 tin)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/service/center.py` | `ReviewDecision` (80-83), `_after_new_info` (308-315), `_retriage` (322-366), `_open_review` (411-417), `review` (422-440), `_precheck_review` (442-456), `_check_priority_change` (458-474), `apply_review` (476-489), `_human_priority` (491-516), `set_priority` (518-526), `record_callback` (529-568), `set_location` (570-598), `step_propose` (612-644) | Lý do chỉ kiểm độ dài ≥ 3 nên "   " lọt (80-83); `_retriage` gán thẳng quyết định hệ thống (342, F01 sửa); `step_propose` tự đẩy P1 thiếu đội sang `ESCALATED` (618-622, F01 sửa); `set_priority` cho đổi sang đúng mức hiện tại |
| `backend/src/cuunan/graph/pipelines.py` | Đồ thị duyệt `ask` → `apply` với `interrupt()` (75-98) | Payload của `interrupt()` có mức và lý do của máy: phải che khi bật đánh giá độc lập (GĐ1) |
| `backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py` | Chỉ người có vai trò hạ P1, lý do không rỗng sau khi cắt khoảng trắng | Cho mọi vai trò (F18 giới hạn còn `truc_xa`, `chi_huy`) |
| `backend/src/cuunan/policy/rules/pol_005_no_auto_reject_life.py` | Chỉ người bác bỏ | Không xét lý do; cho mọi vai trò (F18 giới hạn) |
| `backend/src/cuunan/domain/state_machine.py` | `ALLOWED` (19-36), I6 (69-71), `transition()` ghi một bản ghi (74-97) | `ESCALATED` chỉ ra `ASSIGNED` (32); F01 thêm hai chuyển ra ở GĐ1 |
| `backend/src/cuunan/service/views.py` | `incident_view` (mức, điểm, lý do của máy, 17-24; chi tiết 47-68) | Điểm che đề xuất cho đánh giá độc lập (GĐ1) |
| `backend/src/cuunan/api/main.py` | Lệnh `/review` (174-176), `/priority` (179-181), `/callback` (184-186), `/location` (189-191), `/api/reviews` (194-196); chi tiết sự vụ kèm nhật ký (166-171) | Chi tiết trả cả bản ghi `TRIAGE` có mức của máy: phải lọc khi bật đánh giá độc lập |
| `backend/src/cuunan/api/schemas.py` | `PriorityIn` (30-32), `CallbackIn` (35-37), `LocationIn` (40-43, khung Việt Nam) | Không đổi ở GĐ0: kiểm khoảng trắng đặt ở lớp dịch vụ để giữ 403 có mã luật |
| `backend/src/cuunan/fusion/evidence.py` | `credibility` (81-108): gọi lại "chưa liên lạc được" trung tính (87-91) | Chỉ xét cuộc gọi gần nhất (F10) |
| `backend/src/cuunan/triage/scoring.py` | Luật tính mạng xét trên mọi tin chưa báo an toàn (`_active_view` 114-127), sàn P1 (226-227) | Làm mức của người bị nâng lại P1 ở mọi tin gộp sau (GĐ1 sửa ở `_retriage`) |
| `web/src/components/console/incident-actions.tsx` | Bốn thẻ (82-97), `CallbackForm` (121-172), `LocationForm` (178-247), `PriorityForm` (249-316), `ReviewForm` (318-398) | Thẻ không lọc theo vai trò; ô lý do chưa có lời nhắc; `inVietnam` (174-176) chỉ chặn ngoài lãnh thổ |
| `web/src/lib/identity.ts` | Vai trò demo `truc_xa`, `chi_huy`, `doi_truong` (14-18) | Dùng để lọc thẻ theo vai trò |
| `web/src/lib/api/client.ts` | `describeError` hiện 403 chính sách và 409 bằng tiếng Việt | Dùng lại cho thông báo ghim ngoài địa bàn |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Mọi thao tác của F13 là lệnh của người có vai trò; bác bỏ đi qua điểm dừng của đồ thị duyệt (`backend/src/cuunan/graph/pipelines.py`); đóng sự vụ "đã an toàn" gửi mẫu `XAC_NHAN_AN_TOAN` đã duyệt; `backend/tests/test_center_flow.py::test_review_flow_human_decides`. Giới hạn đã biết: GĐ0 dùng danh tính demo do giao diện gửi (F26 thay ở GĐ1). Đánh giá độc lập và nút dừng mà nguyên tắc I đòi từ GĐ1 nằm ở User Story 5 và 6 |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `TriageDecision._semantic` đòi lý do cho quyết định của người (`backend/src/cuunan/domain/models.py`); mã hiện tại cho lý do toàn khoảng trắng lọt, T018 sửa ở GĐ0 và `backend/tests/test_human_review.py::test_review_blank_reason_refused` khóa lại; hợp đồng GĐ1 (`BlindAssessment`, `AutomationSwitch`, `OverrideLabel`) kế thừa `Strict` (data-model.md) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F13 chỉ đổi trạng thái qua `_walk` → `transition()` (`backend/src/cuunan/domain/state_machine.py`); không thêm chuyển mới (bác bỏ ngoài hàng chờ dùng đường gọi lại "sai thông tin" đã có); tách, gộp ở GĐ1 không gán thẳng trạng thái (research.md R6); `backend/tests/test_state_machine.py::test_illegal_transition_rejected` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F13 không gọi LLM; mức cuối là của người hoặc của quy tắc (`backend/src/cuunan/service/center.py` `_human_priority`); nút dừng GĐ1 còn chặn cả lời gọi trích xuất bằng LLM; `backend/tests/test_center_flow.py::test_review_flow_human_decides` |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Hạ P1 qua POL-001, bác bỏ qua POL-005 sau `interrupt()`, tin xác nhận an toàn qua `_send` (POL-002) trong `backend/src/cuunan/service/center.py`; lần duyệt thứ hai bị từ chối "không ở hàng chờ duyệt"; lệnh đổi sang đúng mức hiện tại bị từ chối từ T018; lệnh dừng khi đã dừng là không thao tác (GĐ1); `backend/tests/test_center_flow.py::test_review_reject_requires_human` |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `PRIORITY_OVERRIDE`, `CALLBACK`, `SET_LOCATION`, `STATE:*` mỗi quyết định một bản ghi; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`, `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; T007 khẳng định đúng một bản ghi đổi mức mang mã người |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Không lệnh nào cần mạng; quickstart.md bước 1–4 chạy OFFLINE; SC-001…SC-007 gắn [Mục tiêu]; độ chính xác nền ghi "chưa đo" khi thiếu số đo (AC-F13-20); `backend/tests/test_center_flow.py` chạy không cần mạng |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Lý do không gửi tới mô hình nào. Mã hiện tại ghi lý do nguyên văn vào nhật ký (`backend/src/cuunan/service/center.py:504-515`); che chữ tự do trước khi ghi do F02 làm ở GĐ0, F13 thêm lời nhắc trên ô lý do (T013) và kiểm đầu–cuối `backend/tests/test_human_review.py::test_reason_phone_not_in_ledger` (T010) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py`, `backend/tests/test_check_licenses.py` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Tên thao tác, nhãn và luật do đội đặt bằng tiếng Việt; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T051, T053) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/013-human-review-override/tasks.md`; mỗi phase có "### Kiểm thử (viết trước)" trước "### Cài đặt"; kiểm thử phía người cho hai lỗi do F01 sửa được viết trước khi bản sửa vào nhánh |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Nhãn và thông báo trong `web/src/components/console/incident-actions.tsx` là tiếng Việt có dấu; AC-F13-05 dùng lý do không dấu và tên đơn vị hành chính cũ, AC-F13-12 dùng teencode, AC-F13-13 và AC-F13-22 dùng tin không dấu |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế Phase 1 không thêm phụ thuộc, không thêm
chuyển trạng thái ngoài hai chuyển GĐ1 của F01, không đưa LLM vào lệnh nào của người; ba hợp đồng mới đều đóng
(cấm trường lạ) và có validator.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/013-human-review-override/
├── spec.md                    # đặc tả, 28 kịch bản chấp nhận
├── plan.md                    # tệp này
├── research.md                # Phase 0: 8 quyết định
├── data-model.md              # Phase 1: lệnh của người, hợp đồng GĐ1, bản ghi nhật ký
├── quickstart.md              # Phase 1: kiểm chứng đầu–cuối OFFLINE
├── contracts/
│   └── human-review-api.md    # điểm cuối GĐ0 (đã có) và GĐ1 (mới), mã lỗi, sự kiện
├── checklists/
│   └── requirements.md        # tự kiểm chất lượng spec
└── tasks.md                   # danh sách việc
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/service/center.py             # kiểm lý do khoảng trắng, chặn đổi trùng mức (GĐ0); _retriage giữ mức người (GĐ1); lệnh GĐ1
backend/src/cuunan/service/views.py              # che đề xuất cho ca có thể là P1 (GĐ1)
backend/src/cuunan/service/blind.py              # chọn ca có thể là P1, thống kê bất đồng (mới, GĐ1)
backend/src/cuunan/service/automation.py         # công tắc tự động hóa (mới, GĐ1)
backend/src/cuunan/graph/pipelines.py            # payload interrupt() che đề xuất (GĐ1)
backend/src/cuunan/api/main.py                   # điểm cuối GĐ1
backend/src/cuunan/api/schemas.py                # thân lệnh GĐ1
backend/src/cuunan/domain/models.py              # BlindAssessment, AutomationSwitch, OverrideLabel (GĐ1)
backend/src/cuunan/fusion/dedup.py               # cặp đã tách không tự gộp lại (GĐ1)
backend/src/cuunan/replay/labels.py              # xuất nhãn vận hành (mới, GĐ1)
backend/tests/test_human_review.py               # kiểm thử F13 (mới, GĐ0)
backend/tests/test_api.py                        # 403 có mã luật khi hạ P1 thiếu lý do (GĐ0)
web/src/components/console/incident-actions.tsx  # lọc thẻ theo vai trò, lời nhắc, gợi ý "sai thông tin", ghim ngoài địa bàn
web/src/components/console/blind-assessment.tsx  # (mới, GĐ1)
web/src/components/console/automation-switch.tsx # (mới, GĐ1)
web/src/components/console/incident-detail.tsx   # màu độ tin cậy và độ chính xác nền (GĐ1)
web/e2e/human-review.spec.ts                     # (mới, GĐ0)
web/e2e/blind-first.spec.ts                      # (mới, GĐ1)
web/e2e/kill-switch.spec.ts                      # (mới, GĐ1)
```

**Quyết định cấu trúc**: lệnh của người nằm ở `CommandCenter` (lớp điều phối), không ở API, để đồ thị, trình
phát lại và kiểm thử gọi cùng một đường. Kiểm thử của F13 gom vào một tệp mới `test_human_review.py` để không
đụng các tệp kiểm thử F01, F02, F18 đang sửa song song. Logic GĐ1 có trạng thái riêng (đánh giá độc lập, công
tắc) tách thành mô-đun nhỏ trong `service/` để `center.py` (806 dòng) không phình thêm.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1 Bác bỏ sự vụ đã xếp mức → dùng đường gọi lại "sai thông tin" đã có (`TRIAGED` → `REVIEW`), không thêm lệnh.
- R2 Kiểm lý do toàn khoảng trắng ở đâu → lớp dịch vụ, sau lời gọi cổng; không sửa lược đồ API.
- R3 Lọc thao tác theo vai trò → giao diện ẩn thẻ; máy chủ chặn bằng POL-001, POL-005 sau giới hạn vai trò của F18.
- R4 Giữ mức của người khi có tin mới → GĐ0 giữ hành vi hiện tại; GĐ1 lưu tập luật tính mạng lúc người quyết.
- R5 Che đề xuất khi đánh giá độc lập → che ở mọi đường ra (danh sách, chi tiết, nhật ký, SSE, payload duyệt).
- R6 Gộp sự vụ mà không thêm trạng thái → trường `merged_into` (mới) và lọc ở mọi chỗ đọc sự vụ mở.
- R7 Phạm vi nút dừng → công tắc trong kho, ba điểm kiểm (trích xuất, xếp mức, đề xuất).
- R8 Độ chính xác nền → đọc tệp kết quả của F24 trên tập giữ riêng; thiếu thì "chưa đo".
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các câu hỏi chờ trưởng nhóm có giả định mặc
  định ghi ở spec mục "Giả định".

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: lệnh của người và bản ghi nhật ký mỗi lệnh sinh ra; quy tắc lý do; hợp đồng GĐ1
  `BlindAssessment`, `AutomationSwitch`, `OverrideLabel`, trường `merged_into` và `split_from` của sự vụ; tập
  "ca có thể là P1".
- **contracts/**: `human-review-api.md` (bốn điểm cuối GĐ0 đã có cùng mã lỗi; điểm cuối GĐ1 cho đánh giá độc
  lập, thống kê bất đồng, công tắc tự động hóa, trả về hàng chờ xã, sửa trường, tách, gộp; sự kiện SSE).
- **quickstart.md**: lệnh pytest theo story, phát lại S1, kiểm qua API bằng ba vai trò, Playwright, lệnh kiểm
  cấu trúc spec.

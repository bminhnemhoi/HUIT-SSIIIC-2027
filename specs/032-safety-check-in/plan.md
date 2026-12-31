# Kế hoạch triển khai (Implementation Plan): F32 — Điểm danh an toàn do người kích hoạt

**Nhánh**: `spec/F32-safety-check-in` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/032-safety-check-in/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2; luật "mỗi kết nối ra ngoài phải có bản giả lập" ở
`docs/tong-the/02-kien-truc.md` (PR #22); spec F38 (PR #25), F16 (PR #24), F05 (PR #23), F18 (PR #19)

**Đối chiếu mã**: commit `3b461f6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F32 thêm gói `backend/src/cuunan/checkin/`: dịch vụ đợt điểm danh (soạn, xem trước, duyệt, hủy, đóng, hết hạn), định tuyến câu
trả lời điểm danh, gợi ý của hộ cho tin "Cần giúp", và bộ giả lập trả lời. Tin đi qua hàng đợi tin ra của F16 (mở rộng nhận
`CheckInMessage`), câu trả lời đi vào qua cổng của F05 và định tuyến của F16 (mở rộng theo loại câu hỏi), trạng thái hộ ghi
vào sổ của F38. Một luật mới của F18 chặn mọi tin điểm danh thiếu người duyệt vai `chi_huy`. Điểm HTTP ở
`backend/src/cuunan/api/checkins.py`; khung điểm danh ở `web/src/components/console/checkin-panel.tsx`. Toàn bộ ở GĐ1
(52 việc, khoảng 61 giờ). Không bước nào của F32 dùng mô hình ngôn ngữ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI và Pydantic v2 (đã có); thư viện chuẩn `random` (bộ giả lập có hạt giống), `hashlib`, `unicodedata`, `re`; kiểm điểm trong đa giác dùng lại `backend/src/cuunan/geo/coords.py`; MapLibre GL đã có trong `web/` cho vẽ vùng. Không thêm phụ thuộc

**Lưu trữ (Storage)**: GĐ1 kho trong bộ nhớ cạnh `backend/src/cuunan/store/memory.py`; khi F27 bật Postgres thêm bốn bảng
`checkin_round`, `checkin_target`, `checkin_reply`, `checkin_message_link` và hai cột của `reply_prompt` (data-model.md mục 3)

**Kiểm thử (Testing)**: pytest `backend/tests/test_checkin_models.py`, `test_checkin_rounds.py`, `test_checkin_replies.py`,
`test_checkin_api.py`, `test_checkin_simulator.py`, `test_checkin_perf.py`, `tests/policy/test_pol_012_checkin_approval.py`
(đều mới); Playwright `web/e2e/checkin-live.spec.ts` (mới); hồi quy `backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`,
`backend/tests/policy/test_pol_002_citizen_template.py`, `backend/tests/test_replay.py::test_s1_scenario_safety_bar`. Không cần ca
promptfoo vì F32 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux); VPS bản công khai (Linux, Docker Compose)

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/checkin/` (mới) + khung điểm danh trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: "Cần giúp" vào hàng đợi ≤ 5 giây ở phân vị 95 [Mục tiêu]; bản xem trước 2.000 hộ ≤ 1 giây [Mục tiêu]; số đếm trên bàn trực cập nhật ≤ 2 giây sau câu trả lời [Mục tiêu]

**Ràng buộc (Constraints)**: không đường tự kích hoạt (AG3); mọi tin qua mẫu đã duyệt và luật chặn; không ghi sổ hộ cho hộ im
lặng; "Cần giúp" đi qua cổng như mọi tin (I7, AG2); không số thô, không nguyên văn trong nhật ký (AG6); diễn tập chạy đủ trên
máy cục bộ (AG7); không đổi hợp đồng `ProposedAction`, `RawMessage` của F01 (research.md R-01, R-05)

**Quy mô/Phạm vi (Scale/Scope)**: một xã; một đợt vài chục đến vài trăm hộ; đo hiệu năng trên 2.000 hộ tổng hợp

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/comms/templates.py:14-23` | Kho mẫu đã duyệt, dòng tin tự động | Thêm mẫu `DIEM_DANH` hai dạng (T008) |
| `backend/src/cuunan/policy/rules/pol_002_citizen_template.py:13-28` | Luật mẫu đã duyệt cho `GUI_TIN_DAN` | Tự áp dụng cho tin điểm danh; luật mới ở T006 |
| `backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py` | Luật duyệt điều động bắt buộc người duyệt | Mẫu để viết luật "điểm danh cần người chỉ huy" (T006) |
| `backend/src/cuunan/domain/models.py:295-310` | `ProposedAction` với `GUI_TIN_DAN` | Dùng lại với `payload.kind = "diem_danh"` |
| `backend/src/cuunan/service/center.py:757-780` | `tick` | Thêm `close_due` (T038) |
| `backend/src/cuunan/service/center.py:252-272` | `step_extract` | Điểm gọi `apply_household_hint` sau trích xuất (T027) |
| `backend/src/cuunan/triage/scoring.py:106-110` | Luật mất liên lạc với người khó tự sơ tán | Xếp P1 cho "Cần giúp" của hộ có cờ (T023) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc; bộ giả lập và nhận dạng dùng thư viện chuẩn | Không cần |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Chỉ `chi_huy` duyệt gửi (`backend/tests/test_checkin_rounds.py::test_only_commander_approves`, T010); không đường tự kích hoạt (`backend/tests/test_checkin_rounds.py::test_no_round_without_commander`, `backend/tests/test_checkin_rounds.py::test_only_http_drafts_rounds`, T009); tin theo mẫu đã duyệt |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `AreaSpec`, `CheckInRound`, `CheckInTarget`, `CheckInReply`, `CheckInPreview`, `CheckInMessage` có validator (data-model.md mục 2) ở `backend/src/cuunan/checkin/models.py`; `backend/tests/test_checkin_models.py::test_checkin_contracts_validate` (T003) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F32 không chuyển trạng thái sự vụ trực tiếp; "Cần giúp" đi qua cổng và đồ thị tiếp nhận như mọi tin (`backend/tests/test_checkin_replies.py::test_need_help_uses_household_facts`, T023); vòng đời đợt một chiều theo bảng `can_move` (`backend/tests/test_checkin_models.py::test_round_lifecycle_one_way`) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F32 không dùng LLM; mức của sự vụ "Cần giúp" do bộ quy tắc của F11 (T023); gợi ý hộ chỉ điền trường trống, không đặt mức (data-model.md mục 4) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Mỗi tin qua luật mới và POL-002 (`backend/tests/policy/test_pol_012_checkin_approval.py::test_checkin_needs_commander`, T005); gửi sau bước người chỉ huy duyệt; khóa chống gửi trùng theo đợt (`backend/tests/test_checkin_rounds.py::test_each_contact_gets_one_message`, T015) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `CHECKIN:*` mỗi việc một bản ghi (data-model.md mục 6); `backend/tests/test_checkin_replies.py::test_later_reply_wins` (T032) kiểm mỗi câu trả lời một bản ghi |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Soạn, duyệt, bộ giả lập chạy trên máy; kênh thật chờ mạng, thời hạn chưa chạy (`backend/tests/test_checkin_rounds.py::test_offline_deadline_waits_for_delivery`, T037); nhãn "mô phỏng" (`web/e2e/checkin-live.spec.ts`, T040); mọi ngưỡng có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Chỉ khóa liên lạc trong đợt và nhật ký; `CHECKIN:REPLY` không có nguyên văn; bản tổng kết không lộ danh tính (`backend/tests/test_checkin_rounds.py::test_summary_after_close`, T042) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Mã, câu chữ mẫu và câu trả lời tổng hợp do đội viết; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T052) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/032-safety-check-in/tasks.md` phủ 24/24 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Tin và thông báo lỗi tiếng Việt có dấu; bản SMS không dấu theo giới hạn kênh (`backend/tests/test_checkin_models.py::test_checkin_contracts_validate`, T003); câu trả lời không dấu, viết tắt trong T002, T024 |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế dùng lại `GUI_TIN_DAN` và bảng liên kết tin–hộ nên không
đổi hợp đồng của F01; mọi đường ra đi qua hàng đợi tin ra của F16 và luật chặn; mọi bộ nối có bản giả lập.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/032-safety-check-in/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-09, câu hỏi chờ trả lời Q1–Q5
├── data-model.md      # Phase 1: hợp đồng mới, bảng Postgres, gợi ý hộ, mẫu tin, bản ghi nhật ký
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── checkin-api.md         # điểm HTTP, vai được phép, sự kiện SSE, sáu số đếm
│   └── checkin-flow.md        # dịch vụ đợt, định tuyến câu trả lời, hết hạn, bộ giả lập
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/checkin/__init__.py         # (mới)
backend/src/cuunan/checkin/models.py           # (mới) AreaSpec, CheckInRound, CheckInTarget, CheckInReply, CheckInPreview
backend/src/cuunan/checkin/service.py          # (mới) CheckInService: kho, _move, on_delivered, close_due
backend/src/cuunan/checkin/rounds.py           # (mới) draft, preview, approve, cancel, close
backend/src/cuunan/checkin/replies.py          # (mới) parse_checkin_reply, route
backend/src/cuunan/checkin/hints.py            # (mới) apply_household_hint
backend/src/cuunan/checkin/simulator.py        # (mới) CheckInSimulator
backend/src/cuunan/comms/models.py             # CheckInMessage (tệp của F16)
backend/src/cuunan/comms/outbound.py           # nhận CheckInMessage, gọi on_delivered/on_failed (tệp của F16)
backend/src/cuunan/comms/replies.py            # câu hỏi gần nhất theo loại (tệp của F16)
backend/src/cuunan/comms/templates.py          # mẫu DIEM_DANH
backend/src/cuunan/policy/rules/pol_012_checkin_approval.py  # (mới) số chốt theo docs/POLICY.md
backend/src/cuunan/households/linking.py       # cách gắn diem_danh (tệp của F38)
backend/src/cuunan/households/review.py        # lý do "không trả lời điểm danh" (tệp của F38)
backend/src/cuunan/service/center.py           # CheckInService trong CommandCenter, close_due trong tick, gọi hint sau trích xuất
backend/src/cuunan/api/checkins.py             # (mới) router
infra/db/schema.sql                            # bốn bảng F32, hai cột reply_prompt
data/reference/checkin_sim_replies.json        # (mới) câu trả lời tổng hợp cho bộ giả lập
web/src/components/console/checkin-panel.tsx   # (mới) khung điểm danh
web/src/components/map/area-draw.tsx           # (mới) vẽ vùng
web/e2e/checkin-live.spec.ts                        # (mới)
```

**Bố cục thật (18/12/2026, Claude, Minh chưa rà)**: khác cây trên ở các điểm sau, hành vi giữ nguyên.

- `checkin/service.py` gộp phần dự kiến cho `rounds.py` và `hints.py` (soạn, xem trước, duyệt, gửi, hủy, đóng, tổng kết,
  `apply_household_hint`, `link_incident`); `checkin/replies.py` chỉ có `parse_checkin_reply`, định tuyến nằm ở
  `CheckInService.receive`. Thêm `checkin/connectors.py` (giao thức bộ nối kênh và bộ nối giả lập).
- `CheckInMessage` đặt ở `checkin/models.py`: `comms/` chưa có `models.py`, `outbound.py` hay `replies.py`. Hàng đợi tin ra
  của F16 hiện chỉ là danh sách `store.outbox` không thử lại, nên F32 có hàng đợi riêng của đợt (`OutboxItem`, khóa chống gửi
  trùng của R-03, thử lại 3 lần rồi "chưa gửi được"); mỗi tin vẫn có một `OUTBOX` mang dấu vết của cổng chính sách.
- Định tuyến câu trả lời: bộ định tuyến của F16 (`ReplyRouter`) chưa nối vào `CommandCenter` (PR #99 còn nháp), nên bộ nối
  kênh gọi `CommandCenter.receive(text, channel, at, contact_ref=...)`. Khi PR #99 vào, hai bên phải thống nhất "câu hỏi gần
  nhất" của một liên hệ (research.md R-04).
- Mã F38 nằm ở `service/households.py` (không có thư mục `households/`): thêm `open_incident`, `open_incidents` và lý do
  "không trả lời điểm danh lúc HH:MM" ở `review_queue`. Cách gắn `diem_danh` đã có trong `LinkMethod` của F38.
- Điểm nối với `service/center.py`: `ingest` nhận `contact_ref` và `on_stored`; `_record_extraction` gọi
  `apply_household_hint` trước khi ghi `EXTRACT`; `step_fuse` gắn hộ theo `diem_danh` và cờ "cùng hộ" (`CUNG_HO`, AC-F32-13);
  `tick` gọi `CheckInService.tick` ngoài khóa kho; `note_citizen_safe` cho AC-F32-16.
- R-09: không cần chỉ mục lưới; vòng lặp thẳng trên 2.000 hộ mất 2 ms (research.md mục Số đo).

**Quyết định cấu trúc**: gói riêng `checkin/` vì đợt điểm danh có vòng đời riêng và một người nhận trọn được. Những chỗ chạm
tệp của tính năng khác (hàng đợi tin ra và định tuyến của F16, gắn hộ và hàng rà soát của F38, điểm sau trích xuất của F03 và
F07) đều là điểm nối nhỏ có việc riêng trong tasks.md và ghi người phối hợp.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Không tự kích hoạt: ba lớp (không mã tạo đợt tự động, kiểm vai, luật chặn cho từng tin).
- R-02 Danh sách nhận tin: năm loại, chỉ liên hệ riêng nhận tin.
- R-03 Gửi qua hàng đợi tin ra của F16 với hợp đồng `CheckInMessage`.
- R-04 Định tuyến theo câu hỏi gần nhất; câu không khớp vào cổng như tin mới.
- R-05 "Cần giúp" vào cổng kèm gợi ý hộ qua bảng liên kết, không đổi `RawMessage`.
- R-06 Ghi sổ hộ qua `record_status` của F38; hộ có sự vụ mở vào hàng chờ duyệt.
- R-07 Thời hạn tính từ tin đầu tiên được giao.
- R-08 Bộ giả lập trả lời tất định, có nhãn, từ chối kênh thật.
- R-09 Hiệu năng bản xem trước bằng chỉ mục lưới của F38.
- Câu hỏi chờ trả lời Q1–Q5, mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F32 dùng; sáu hợp đồng mới có validator; bốn bảng Postgres; bảng gợi ý hộ; mẫu
  `DIEM_DANH` hai dạng; bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục).
- **contracts/**: `checkin-api.md` (điểm HTTP, vai, mã lỗi, sự kiện SSE, sáu số đếm), `checkin-flow.md` (giao diện dịch vụ,
  thứ tự duyệt, bảng định tuyến câu trả lời, hết hạn, bộ giả lập).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F32 ở OFFLINE và thử tay một đợt với bộ giả lập.

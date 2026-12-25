# Kế hoạch triển khai (Implementation Plan): F05 — Cổng tiếp nhận đa kênh

**Nhánh**: `spec/F05-multichannel-intake` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/005-multichannel-intake/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2 (dòng `service/`, `api/`); luật "mỗi kết nối ra ngoài phải có bản
giả lập" ở `docs/tong-the/02-kien-truc.md` (PR #22); issue #13

**Đối chiếu mã**: commit `c100e01` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; `backend/` và `web/` giống
commit `f79e2cc` mà các spec ở PR #20 đối chiếu)

## Tóm tắt (Summary)

F05 sở hữu cổng tiếp nhận: `CommandCenter.ingest` ở `backend/src/cuunan/service/center.py`, điểm nhận `POST /api/messages`
ở `backend/src/cuunan/api/main.py` và form `web/src/components/citizen-portal.tsx`. GĐ0 (khoảng 7,5 giờ, phần lớn Vai B và
Vai E) sửa mẫu tin xác nhận cho đúng "chưa phải xác nhận cứu hộ", thêm khóa idempotency theo (kênh, khóa) tách khỏi
`source_ref` để trình phát lại không bị ảnh hưởng, và thêm kiểm thử cho ô số riêng, thời gian trả mã và form chạy khi chặn
mạng ngoài. GĐ1 tách "nhận" khỏi "xử lý": hàm `accept` cấp biên nhận trước bước AI, hộp thư vào trong Postgres với `SKIP
LOCKED` và đánh dấu xong trong cùng giao dịch ghi sự vụ, nên không mất tin và không xử lý hai lần; thêm bộ nối bot long
polling và bộ nối SMS (mỗi bộ nối có bản giả lập), form có nút vị trí và gửi lại,
nhập tay cuộc gọi cho cán bộ trực, và khóa tham chiếu số điện thoại dạng HMAC. Không có bước nào của cổng gọi mô hình ngôn
ngữ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI và Pydantic v2 (đã có); LangGraph (đã có, đồ thị tiếp nhận của F03); GĐ1 thêm thư viện Postgres dùng chung với F01, F03 (mặc định psycopg 3, cần Vai A duyệt giấy phép LGPL, research.md R-05); thư viện chuẩn `hmac`, `hashlib`, `re`, `asyncio`; phía web dùng `navigator.geolocation` và `crypto.randomUUID` có sẵn trong trình duyệt

**Lưu trữ (Storage)**: GĐ0 kho trong bộ nhớ `backend/src/cuunan/store/memory.py` (thêm chỉ mục idempotency). GĐ1 Postgres: bảng `intake_inbox`, `intake_receipt`, `intake_idempotency`, `channel_cursor` trong `infra/db/schema.sql` (data-model.md mục 3); tệp đính kèm cục bộ theo băm nội dung `data/runtime/attachments/`

**Kiểm thử (Testing)**: pytest `backend/tests/test_center_flow.py`, `backend/tests/test_api.py`, `backend/tests/test_normalize.py`, `backend/tests/test_intake_queue.py` (mới), `backend/tests/test_intake_queue_pg.py` (mới, cần Postgres), `backend/tests/test_channel_bot.py` (mới), `backend/tests/test_channel_sms.py` (mới); Playwright `web/e2e/citizen-offline.spec.ts` (mới), `web/e2e/citizen-form.spec.ts` (mới); hồi quy `backend/tests/test_replay.py::test_s1_scenario_safety_bar`, `backend/tests/policy/test_pol_002_citizen_template.py`. Không cần ca promptfoo vì F05 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux); VPS bản công khai (Linux, Docker Compose); CI ubuntu-latest có dịch vụ Postgres (F27)

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` (F05 ở `service/`, `api/`, `intake/` mới) + form người dân và hộp thoại nhập tay trong `web/`

**Mục tiêu hiệu năng (Performance Goals)**: trả mã phiếu p95 ≤ 5 giây [Mục tiêu] ở mọi chế độ (GĐ1 vì mã cấp trước AI); 50 tin trong 10 giây không mất tin nào [Mục tiêu]; trang người dân tải ≤ 3 giây trên mạng 3G giả lập, khung 360 px [Mục tiêu]

**Ràng buộc (Constraints)**: không gọi mô hình trong cổng (AG2 gián tiếp, AG7); không số điện thoại thô ngoài kho dữ liệu cá nhân (AG6); chạy OFFLINE với form, nhập tay và phát lại (AG7); không bao giờ trả mã phiếu cho tin chưa lưu; không phá kết quả phát lại S1; không đổi hợp đồng của F01 khi chủ F01 chưa đồng ý (research.md Q3, Q4)

**Quy mô/Phạm vi (Scale/Scope)**: một xã: S1 77 tin trong 3 ngày; mục tiêu chịu 50 tin trong 10 giây; tin dài tối đa 10.000 ký tự lưu, 2.000 ký tự xử lý; tệp đính kèm ≤ 10 MB

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/service/center.py:203-240` | `ingest`: che số, lưu `RawMessage`, `MSG:RECEIVED`, gọi đồ thị tiếp nhận | Chưa có khóa idempotency; gọi đồ thị (có thể gọi mô hình) ngay trong lời gọi của điểm nhận |
| `backend/src/cuunan/service/center.py:292-296` | Cấp mã phiếu khi tạo sự vụ | Mã cấp sau trích xuất và gộp; tin gộp vào sự vụ có sẵn nhận mã của sự vụ |
| `backend/src/cuunan/service/center.py:192-196` | `_new_ticket` | Bảng chữ cái không nhập nhằng, kiểm trùng; dùng lại |
| `backend/src/cuunan/service/center.py:377-385` | `_send` chọn khóa liên lạc của người báo sau cùng | Người báo trước không nhận tin trạng thái; GĐ1 gửi theo từng biên nhận (T020) |
| `backend/src/cuunan/comms/templates.py:13-16` | `FOOTER`, mẫu `TIEP_NHAN` | Câu "Đã nhận yêu cầu cứu hộ" dễ hiểu nhầm là đã có người nhận việc (T009) |
| `backend/src/cuunan/api/schemas.py:13-27` | `MessageIn`, `MessageOut` | Người gửi tự chọn `channel`, `received_at`; trả lời có `priority`, `incident_id` (GĐ1, T023) |
| `backend/src/cuunan/api/main.py:138-143` | `POST /api/messages` | Chưa đọc header `Idempotency-Key` (T012) |
| `backend/src/cuunan/nlp/normalize.py:102-104` | `phone_hash` | SHA-256 không khóa, dò ngược được (research.md R-06; F06 sở hữu tệp) |
| `backend/src/cuunan/replay/runner.py:85-88` | Trình phát lại gọi `ingest` với `source_ref` là mã tin kịch bản | Lý do khóa idempotency phải tách khỏi `source_ref` |
| `backend/src/cuunan/domain/models.py:60-70` | `RawMessage` (F01) | Giới hạn văn bản 4.000; chưa có trường tọa độ người dân tự gửi |
| `web/src/components/citizen-portal.tsx:40-58` | Form gửi tin, màn "Đã ghi nhận" | Gửi kênh `web` cố định; chưa có câu "chưa phải xác nhận cứu hộ"; chưa có nút vị trí, gửi lại |
| `web/e2e/smoke.spec.ts:18,25-44` | Chặn yêu cầu ra ngoài, gửi một tin | Tự bỏ qua khi không có backend; không kiểm mã phiếu trên form |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| psycopg (GĐ1, chỉ khi F01 hoặc F03 chưa thêm) | 3.x | LGPL-3.0-only | Hàng đợi Postgres dùng chung thư viện với bộ lưu checkpoint của LangGraph; nhóm "cần duyệt riêng" của `tools/check_licenses.py`, Vai A duyệt (research.md R-05) | Chưa (T045) |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Hành động ra ngoài duy nhất của cổng là tin xác nhận, dùng mẫu đã duyệt `TIEP_NHAN` qua POL-002 (`backend/tests/policy/test_pol_002_citizen_template.py`); nhập tay cuộc gọi do chính cán bộ có danh tính làm (T040) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | GĐ0 giữ `RawMessage` (validator múi giờ đã có). GĐ1: `IntakeReceipt`, `ChannelUpdate`, `ReportedLocation`, `TicketReceiptOut` là mô hình `Strict` có validator (data-model.md mục 2) ở `backend/src/cuunan/intake/models.py`; kiểm ở T013, T025, T034 |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Cổng không chuyển trạng thái; tiến trình nền gọi đồ thị tiếp nhận của F03, đồ thị đi qua `transition()`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` giữ xanh |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Cổng không dùng LLM. Bước xếp sau tin nghi gửi lặp dùng bộ quy tắc tính mạng (F11), không phải mô hình, và không đổi mức ưu tiên của sự vụ; kiểm ở `backend/tests/test_intake_queue.py::test_flood_flagged_but_life_threat_first` (T016, T022) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Tin xác nhận là mẫu đã duyệt qua POL-002 (không cần `interrupt()` theo AG3); khóa idempotency cho tin vào kiểm ở `backend/tests/test_center_flow.py::test_repeated_update_creates_one_message` (T011, T012); tin ra của bộ nối đi qua hàng đợi tin ra của F16 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Một bản ghi cho mỗi tin nhận (`MSG:RECEIVED`) hoặc bỏ qua (`MSG:DUPLICATE`); GĐ1 thêm `MSG:TRUNCATED`, `MSG:FLAGGED_FLOOD` (data-model.md mục 5), đề nghị chủ F02 thêm vào danh mục; kiểm ở T011, T016 |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Form, nhập tay, phát lại chạy OFFLINE; kiểm bằng `web/e2e/citizen-offline.spec.ts` (T008) chặn mạng ngoài; bộ nối giả lập mang nhãn "mô phỏng" (T030); mọi ngưỡng trong spec có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Số tách vào kho trước khi lưu (`backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`, thêm T006 cho ô số riêng); `ChannelUpdate` chưa che không được ghi xuống đĩa; khóa tham chiếu HMAC ở GĐ1 (T018, T024); tệp đính kèm không gửi ra ngoài |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | GĐ0 không thêm phụ thuộc. GĐ1 có thể thêm psycopg 3 (LGPL, nhóm "cần duyệt riêng", không thuộc nhóm cấm), chờ Vai A duyệt; `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Mã và tin kiểm thử do đội viết, tổng hợp; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T043, T045) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/005-multichannel-intake/tasks.md` phủ 21/21 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Thông báo lỗi và câu xác nhận tiếng Việt có dấu; tin SMS trả lời không dấu theo giới hạn kênh (F16); kiểm ở `backend/tests/test_center_flow.py::test_ack_says_not_a_rescue_confirmation` (T005) và `backend/tests/test_api.py::test_public_form_cannot_set_channel_or_time` (T017); kiểm thử dùng tin không dấu và tên huyện cũ |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế thêm bốn bảng Postgres không chứa số thô; không thêm
đường ra ngoài ngoài các bộ nối kênh, và mọi bộ nối có bản giả lập.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/005-multichannel-intake/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-10, câu hỏi chờ trả lời, bảng số đo trước và sau
├── data-model.md      # Phase 1: IntakeReceipt, ChannelUpdate, ReportedLocation, TicketReceiptOut, bảng Postgres
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── intake-http.md         # POST /api/messages (GĐ0, GĐ1), POST /api/attachments, POST /api/intake/calls
│   ├── intake-gateway.md      # ingest (GĐ0), accept và IntakeWorker (GĐ1)
│   └── channel-adapter.md     # giao diện bộ nối kênh và bản giả lập (GĐ1)
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/service/center.py           # GĐ0: idempotency trong ingest; GĐ1: ingest bao accept + run_once
backend/src/cuunan/store/memory.py             # GĐ0: chỉ mục (kênh, khóa)
backend/src/cuunan/comms/templates.py          # GĐ0: câu chữ TIEP_NHAN
backend/src/cuunan/api/main.py                 # GĐ0: header Idempotency-Key; GĐ1: TicketReceiptOut, attachments, intake/calls
backend/src/cuunan/api/schemas.py              # GĐ1: MessageIn công khai, TicketReceiptOut
backend/src/cuunan/intake/__init__.py          # (mới, GĐ1)
backend/src/cuunan/intake/models.py            # (mới, GĐ1) IntakeReceipt, ChannelUpdate, ReportedLocation, IntakeItem
backend/src/cuunan/intake/queue.py             # (mới, GĐ1) cổng IntakeQueue, bản bộ nhớ
backend/src/cuunan/intake/pg_queue.py          # (không làm, 24/12/2026) kho SQLite thay cho bản Postgres
backend/src/cuunan/intake/worker.py            # (mới, GĐ1) IntakeWorker
backend/src/cuunan/intake/limits.py            # (mới, GĐ1) cắt tin dài, cờ gửi lặp
backend/src/cuunan/intake/attachments.py       # (mới, GĐ1) kho tệp đính kèm theo băm nội dung
backend/src/cuunan/intake/channels/base.py     # (mới, GĐ1) ChannelAdapter, vòng lặp bộ nối
backend/src/cuunan/intake/channels/bot.py      # (mới, GĐ1) bộ nối bot long polling
backend/src/cuunan/intake/channels/fake_bot.py # (mới, GĐ1) máy chủ bot giả lập
backend/src/cuunan/intake/channels/sms.py      # (mới, GĐ1) giao diện bộ nối SMS
backend/src/cuunan/intake/channels/fake_sms.py # (mới, GĐ1) cổng SMS giả lập
backend/src/cuunan/nlp/normalize.py            # GĐ1: phone_hash dạng HMAC (phối hợp F06)
backend/src/cuunan/config.py                   # GĐ1: CUUNAN_CONTACT_KEY, ngưỡng gửi lặp
infra/db/schema.sql                            # GĐ1: bốn bảng của cổng
web/src/components/citizen-portal.tsx          # GĐ0: câu xác nhận; GĐ1: vị trí, ảnh, bản nháp, gửi lại
web/src/components/manual-call-dialog.tsx      # (mới, GĐ1) nhập tay cuộc gọi
web/e2e/citizen-offline.spec.ts                # (mới, GĐ0)
web/e2e/citizen-form.spec.ts                   # (mới, GĐ1)
```

**Quyết định cấu trúc**: phần GĐ0 sửa tại chỗ (`service/center.py`, `store/memory.py`, `comms/templates.py`, `api/`) để ít
đụng tệp của người khác trước giờ đóng băng. GĐ1 gom mọi thứ của cổng vào gói mới `intake/`, vì `service/center.py` đã dài
và đang được nhiều tính năng cùng sửa. Hợp đồng mới đặt ở `intake/models.py` chứ không ở `domain/models.py` của F01, vì
đây là bàn giao nội bộ của cổng, không phải một trong các hợp đồng của hiến pháp nguyên tắc II. Riêng trường
`reported_location` của `RawMessage` phải nằm ở `domain/` vì F08 đọc nó (cần chủ F01 đồng ý). Bộ nối kênh đặt dưới
`intake/channels/`, mỗi nền tảng một tệp, bản giả lập cạnh bản thật.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Mã phiếu thuộc tin hay sự vụ (biên nhận cho từng lần tiếp nhận ở GĐ1).
- R-02 Khóa idempotency (cặp kênh và khóa, tách khỏi `source_ref`; lý do trình phát lại).
- R-03 Hàng đợi bền, xử lý đúng một lần (hộp thư vào trong Postgres, `SKIP LOCKED`, đánh dấu trong cùng giao dịch; vì sao
  không dùng NATS).
- R-04 Bộ nối bot (long polling, con trỏ ghi sau khi lưu; nền tảng chờ Q1).
- R-05 Thư viện Postgres và giấy phép.
- R-06 Khóa tham chiếu số điện thoại (phát hiện băm không khóa dò ngược được; HMAC).
- R-07 Không bỏ tin khi quá tải, quá dài, gửi lặp.
- R-08 Bảng số đo trước và sau GĐ0 (T001, T044).
- R-09 Đường dẫn bản đồ trong nội dung tin (F08 đã đọc; F05 không viết bộ đọc thứ hai).
- R-10 Tệp đính kèm.
- Câu hỏi chờ trả lời Q1–Q6, mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng mới `IntakeReceipt`, `ChannelUpdate`, `ReportedLocation`, `TicketReceiptOut` với validator và
  vòng đời biên nhận; bốn bảng Postgres; bản ghi nhật ký mới; thay đổi đề xuất cho `RawMessage` (chờ chủ F01).
- **contracts/**: `intake-http.md` (điểm nhận công khai, tải tệp, nhập tay; mã lỗi), `intake-gateway.md` (`ingest` GĐ0,
  `accept` và `IntakeWorker` GĐ1), `channel-adapter.md` (giao diện bộ nối, vòng lặp con trỏ, bản giả lập).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F05, đo trước và sau ở OFFLINE, thử tay form khi chặn mạng.

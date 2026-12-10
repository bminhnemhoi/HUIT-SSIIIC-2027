# Kế hoạch triển khai (Implementation Plan): F16 — Phản hồi người dân: mã phiếu và trạng thái

**Nhánh**: `spec/F16-citizen-feedback` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/016-citizen-feedback/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2 (dòng `comms/`, `service/`, `api/`); luật "mỗi kết nối ra ngoài phải
có bản giả lập" ở `docs/tong-the/02-kien-truc.md` (PR #22); spec F18 (PR #19) cho POL-009; spec F05 (PR #23) cho biên nhận và
bộ nối kênh

**Đối chiếu mã**: commit `c100e01` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F16 sở hữu phần tin gửi người dân sau tin xác nhận: kho mẫu `backend/src/cuunan/comms/templates.py`, hàm gửi `_send` và các
chỗ gọi nó trong `backend/src/cuunan/service/center.py`, điểm tra cứu `GET /api/tickets/{code}` và trang tra cứu trong
`web/src/components/citizen-portal.tsx`. GĐ0 (khoảng 11,5 giờ, phần lớn Vai E viết kiểm thử và Vai B sửa) bỏ số phút khỏi
mẫu "đã giao đội" cùng lúc với luật POL-009 của F18, thêm hàm chặn tin phát lại ra kênh thật, chuẩn hóa tra cứu, và thêm
đường để người báo trả lời "an toàn" hoặc "còn nguy hiểm" theo mã phiếu: chỉ sự vụ `STALE` mới đóng hoặc mở lại, tác nhân là
người dân, có nhật ký. GĐ1 gom việc gửi tin về một bảng trạng thái, định tuyến câu trả lời ngắn trước bước gộp trùng, gửi
tin cho từng người báo, thêm hàng đợi tin ra bền trong Postgres có thử lại và rơi về SMS, mẫu hướng dẫn chờ, câu hỏi pin,
"lần cuối thấy", bộ mẫu tin dạng tệp có phiên bản và người duyệt, và giới hạn tra cứu. Không bước nào của F16 dùng mô hình
ngôn ngữ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI và Pydantic v2 (đã có); thư viện chuẩn `tomllib`, `hashlib`, `unicodedata`, `re`; GĐ1 dùng chung thư viện Postgres với F05 (research.md R-05 của F05, chờ Vai A duyệt giấy phép); phía web dùng TanStack Query đã có trong `web/`

**Lưu trữ (Storage)**: GĐ0 kho trong bộ nhớ `backend/src/cuunan/store/memory.py` (hộp thư đi, chỉ mục mã phiếu đã có). GĐ1 Postgres: bảng `citizen_outbox`, `citizen_reply`, `incident_last_seen`, `reply_prompt` trong `infra/db/schema.sql` (data-model.md mục 3); bộ mẫu `data/reference/mau-tin-nguoi-dan.toml`

**Kiểm thử (Testing)**: pytest `backend/tests/test_citizen_feedback.py` (mới), `backend/tests/test_api.py`, `backend/tests/test_reply_router.py` (mới), `backend/tests/test_outbound_queue.py` (mới), `backend/tests/test_outbound_queue_pg.py` (mới, cần Postgres), `backend/tests/test_templates.py` (mới); Playwright `web/e2e/citizen-reply.spec.ts` (mới); hồi quy `backend/tests/test_center_flow.py::test_full_rescue_flow`, `backend/tests/policy/test_pol_002_citizen_template.py`, `backend/tests/test_replay.py::test_s1_scenario_safety_bar`. Không cần ca promptfoo vì F16 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux); VPS bản công khai (Linux, Docker Compose); CI ubuntu-latest có dịch vụ Postgres (F27)

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` (F16 ở `comms/`, `service/`, `api/`) + trang tra cứu và hộp thư đi trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: tin trạng thái vào hộp thư đi ≤ 60 giây sau lần đổi trạng thái [Mục tiêu]; tra cứu p95 ≤ 300 ms trên laptop demo [Mục tiêu]; tiến trình gửi xử lý ≥ 20 tin mỗi giây với bộ nối giả lập [Mục tiêu]

**Ràng buộc (Constraints)**: chỉ mẫu đã duyệt qua POL-002 (AG3); không giờ đến trước `EN_ROUTE` (POL-009); không số điện thoại thô trong hộp thư đi, hàng đợi hay nhật ký (AG6); tra cứu và trả lời chạy OFFLINE (AG7); tin phát lại không ra kênh thật; không đổi hợp đồng của F01 khi chủ F01 chưa đồng ý (data-model.md mục 6); không sửa `transition()` của F01

**Quy mô/Phạm vi (Scale/Scope)**: một xã; S1 77 tin, vài chục sự vụ, mỗi sự vụ tối đa 6 tin trạng thái cho mỗi người báo; 14 mẫu tin ở GĐ1

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/comms/templates.py:14-23` | `FOOTER`, `APPROVED_TEMPLATES` | `DA_GIAO_DOI` có khe `{eta}` (T009); chưa có mẫu xác minh, phân công lại (T030); câu chữ là hằng trong mã (T051) |
| `backend/src/cuunan/comms/templates.py:30-43` | `render` kiểm khe | Dùng lại; GĐ1 thêm trường SMS và phiên bản |
| `backend/src/cuunan/service/center.py:377-408` | `_send`: chọn khóa liên lạc, kênh, qua POL-002, vào hộp thư đi, ghi `OUTBOX` | Chỉ người báo sau cùng nhận tin (T031); payload chưa có trạng thái sự vụ (F18-T023) |
| `backend/src/cuunan/service/center.py:707` | Gửi `DA_GIAO_DOI` kèm giờ đến khi chỉ huy duyệt | Lỗi hứa giờ đến (T009 cùng F18) |
| `backend/src/cuunan/service/center.py:742-748` | Đội bấm "Nhận" gửi `DOI_DANG_DEN`; "không tiếp cận được" không gửi gì | Thiếu tin phân công lại (T029, T030) |
| `backend/src/cuunan/service/center.py:529-562` | `record_callback`: gọi lại báo an toàn thì đóng và gửi `XAC_NHAN_AN_TOAN` | Đường của cán bộ; người dân chưa có đường riêng (T020) |
| `backend/src/cuunan/service/center.py:776-779` | `tick`: sang `STALE` thì gửi `CON_NGUY_HIEM` | Dùng lại; câu trả lời "CON" chưa đi đâu (T032) |
| `backend/src/cuunan/service/center.py:308-315` | `_after_new_info`: tin mới tới sự vụ `STALE` đưa về `TRIAGED` trừ khi tin nói đã an toàn | Câu "đã an toàn" không đóng được phiếu (T020) |
| `backend/src/cuunan/service/center.py:786-795` | `ticket_status` | Viết hoa nhưng chưa cắt khoảng trắng (T014) |
| `backend/src/cuunan/service/center.py:57-75` | `PUBLIC_STATUS_VI` | Dùng lại |
| `backend/src/cuunan/api/main.py:146-148` | `GET /api/tickets/{code}` | 404 dùng câu chung (T014) |
| `web/src/components/citizen-portal.tsx:195-236` | Ô tra cứu, kết quả, thông báo lỗi | Chưa có nút trả lời (T022) |
| `web/src/components/console/reports-view.tsx:142-145` | Hộp thư đi trên bàn trực | Chưa có trạng thái gửi (T042) |
| `backend/src/cuunan/replay/runner.py:86-88` | Trình phát lại gọi `ingest` với kênh của kịch bản | Tin phản hồi của sự vụ phát lại mang kênh gốc; F04 sửa kênh, F16 thêm hàm chặn (T010) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | GĐ0 không thêm phụ thuộc. GĐ1 dùng thư viện Postgres mà F05 thêm (không thêm lần hai); `tomllib` là thư viện chuẩn | Không cần |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Mọi tin là mẫu đã duyệt qua POL-002 (`backend/tests/policy/test_pol_002_citizen_template.py`); đóng phiếu do chính người báo làm và chỉ ở `STALE` (T015, T017); GĐ1 mẫu thiếu người duyệt bị chặn (T049) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `CitizenReplyIn`, `CitizenReplyOut`, `CitizenReply`, `MessageTemplate`, `LastSeen`, `OutboundItem` là mô hình `Strict` có validator (data-model.md mục 2) ở `backend/src/cuunan/comms/models.py`; kiểm ở T018, T035, T044, T049 |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | `citizen_reply` chuyển bằng `_walk`, gọi `transition()`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` giữ xanh; T015 kiểm bản ghi chuyển |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F16 không dùng LLM; `STALE → TRIAGED` gọi bộ xếp ưu tiên của F11 (T016); "lần cuối thấy" không đổi ưu tiên (`backend/tests/test_reply_router.py::test_battery_reply_sets_last_seen_not_priority`, T044) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Tin là mẫu đã duyệt qua POL-002 và POL-009 (không cần `interrupt()` theo AG3); GĐ1 khóa chống gửi trùng trong `citizen_outbox` (`backend/tests/test_outbound_queue.py::test_transient_failure_retried_once_delivered`, T034); tin phát lại bị chặn bởi `is_deliverable` (T008) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Một `OUTBOX` mỗi tin; một bản ghi chuyển mỗi lần đóng hoặc mở lại phiếu; `CITIZEN:REPLY` cho câu trả lời không đổi trạng thái (data-model.md mục 5); T015 kiểm chuỗi băm |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Tra cứu và trả lời chạy trên máy cục bộ; kiểm bằng `web/e2e/citizen-reply.spec.ts` (T019) chặn mạng ngoài; bộ nối giả lập mang nhãn "mô phỏng" (T041); mọi ngưỡng có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Hộp thư đi và hàng đợi chỉ mang khóa liên lạc; `CITIZEN:REPLY` không ghi nguyên văn; tra cứu chỉ ba trường (`backend/tests/test_api.py::test_ticket_reply_has_only_public_fields`, T012); giới hạn tra cứu dùng băm địa chỉ (T053) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Mã, câu chữ và tin kiểm thử do đội viết, tổng hợp; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T055, T058) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/016-citizen-feedback/tasks.md` phủ 24/24 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Câu trả lời và thông báo tiếng Việt có dấu; bản SMS không dấu theo giới hạn kênh (`backend/tests/test_templates.py::test_every_template_sms_fits_160_ascii`, T035); câu trả lời ngắn không dấu, viết tắt trong T024 |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế thêm bốn bảng Postgres không chứa số thô; mọi đường ra
ngoài đi qua bộ nối kênh của F05 và hàm `is_deliverable`; mọi bộ nối có bản giả lập.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/016-citizen-feedback/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-10, câu hỏi chờ trả lời, bảng số đo trước và sau
├── data-model.md      # Phase 1: hợp đồng mới, bảng Postgres, câu trả lời trang tra cứu, bản ghi nhật ký
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── ticket-http.md         # GET /api/tickets/{code}, POST /api/tickets/{code}/reply
│   ├── reply-router.md        # định tuyến câu trả lời ngắn (GĐ1)
│   └── outbound-queue.md      # thông báo theo trạng thái, hàng đợi tin ra, bộ nối mẫu tin (GĐ1)
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/comms/templates.py          # GĐ0: câu DA_GIAO_DOI, REPLY_ACK; GĐ1: mẫu mới, trường SMS, nạp từ tệp
backend/src/cuunan/comms/delivery.py           # (mới, GĐ0) is_deliverable
backend/src/cuunan/comms/models.py             # (mới, GĐ0) CitizenReplyIn/Out; GĐ1 CitizenReply, MessageTemplate, LastSeen, OutboundItem
backend/src/cuunan/comms/notifier.py           # (mới, GĐ1) CitizenNotifier, STATUS_TEMPLATES
backend/src/cuunan/comms/replies.py            # (mới, GĐ1) ReplyRouter
backend/src/cuunan/comms/outbound.py           # (mới, GĐ1) OutboundWorker bản bộ nhớ
backend/src/cuunan/comms/pg_outbound.py        # (mới, GĐ1) bản Postgres
backend/src/cuunan/comms/channels/fake_template.py  # (mới, GĐ1) bộ nối mẫu tin giả lập
backend/src/cuunan/service/center.py           # GĐ0: citizen_reply, ticket_status; GĐ1: notifier sau _walk, ReplyRouter trong accept
backend/src/cuunan/api/main.py                 # GĐ0: POST /api/tickets/{code}/reply, câu 404
backend/src/cuunan/api/ratelimit.py            # (mới, GĐ1)
infra/db/schema.sql                            # GĐ1: bốn bảng của F16
data/reference/mau-tin-nguoi-dan.toml          # (mới, GĐ1) bộ mẫu có phiên bản
web/src/components/citizen-portal.tsx          # GĐ0: hai nút trả lời
web/src/components/console/reports-view.tsx    # GĐ1: trạng thái gửi
web/src/components/console/incident-detail.tsx # GĐ1: cờ pin yếu, lần cuối thấy
web/e2e/citizen-reply.spec.ts                  # (mới, GĐ0)
```

**Quyết định cấu trúc**: GĐ0 sửa tại chỗ trong `comms/templates.py`, `service/center.py`, `api/main.py` để ít đụng tệp
người khác trước giờ đóng băng; chỉ thêm hai tệp nhỏ mới (`comms/delivery.py`, `comms/models.py`). GĐ1 gom logic gửi tin vào
`comms/` (thông báo, định tuyến, hàng đợi), để `service/center.py` chỉ còn một lời gọi sau mỗi lần đổi trạng thái. Hợp đồng
mới ở `comms/models.py` chứ không ở `domain/models.py` của F01, vì đây là bàn giao nội bộ của phần truyền thông.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Gửi tin theo từng chỗ hay theo bảng trạng thái (GĐ1 gom về `STATUS_TEMPLATES`, gọi sau `_walk`).
- R-02 Không hứa giờ đến trước khi đội lên đường (câu chữ ở F16, luật ở F18, một pull request).
- R-03 Người dân trả lời "đã an toàn" ở GĐ0 (điểm trả lời theo mã phiếu; tác nhân người không vai; rủi ro đoán mã).
- R-04 Định tuyến câu trả lời ngắn (quy tắc, trước hàng đợi xử lý của F05, hỏi chọn mã khi nhiều sự vụ).
- R-05 Hàng đợi tin ra (Postgres, khóa chống gửi trùng, thử lại có lùi, rơi về SMS).
- R-06 Bản tin SMS viết sẵn, không cắt tự động.
- R-07 Bảng số đo trước và sau GĐ0 (T001, T054).
- R-08 "Lần cuối thấy" ở bảng riêng, không đổi hợp đồng F01.
- R-09 Bộ mẫu tin dạng tệp có phiên bản và người duyệt.
- R-10 Chặn dò mã phiếu.
- Câu hỏi chờ trả lời Q1–Q5, mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng mới với validator; bốn bảng Postgres; bộ câu `REPLY_ACK`; bản ghi nhật ký mới; một thay đổi đề
  xuất cho `CitizenMessage` (chờ chủ F01).
- **contracts/**: `ticket-http.md` (tra cứu, trả lời, mã lỗi, bảng xử lý theo trạng thái), `reply-router.md` (giao diện và
  quy tắc định tuyến), `outbound-queue.md` (bảng thông báo theo trạng thái, tiến trình gửi, bộ nối mẫu tin).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F16, đo trước và sau ở OFFLINE, thử tay trang tra cứu.

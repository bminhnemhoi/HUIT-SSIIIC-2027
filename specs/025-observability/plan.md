# Kế hoạch triển khai (Implementation Plan): F25 — Quan sát và truy vết

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/025-observability/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006, ADR-0007;
`docs/kien-truc/README.md` mục 2 và 7; `specs/024-eval-harness/research.md` (R12); `specs/027-deploy-ci/research.md` (R8)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F25 thêm truy vết theo từng tin cho ba đồ thị LangGraph (`intake`, `review`, `dispatch`) và cho từng lần gọi mô hình
của bước trích xuất, kèm số token và chi phí, để xem trong Langfuse tự cài đặt (hoặc một công cụ xem nhẹ nhận OTLP). Mã sản
phẩm chỉ gọi API OpenTelemetry; SDK và bộ gửi OTLP qua HTTP là nhóm phụ thuộc tùy chọn `obs`; mặc định tắt (no-op). Ba lớp an
toàn: danh sách thuộc tính cho phép cộng bộ lọc số điện thoại và email ngay khi ghi (AG6); kiểm đích gửi vết lúc khởi động,
OFFLINE chỉ máy cục bộ (AG6, AG7); bộ gửi nền có giới hạn, nuốt mọi lỗi, cảnh báo một lần (nguyên tắc VII). Số token đọc từ
phản hồi của Ollama và Anthropic (và nhà cung cấp tương thích OpenAI của F07 ở GĐ1); chi phí = token × bảng giá có ngày
trong `data/reference/llm_pricing.json`; thiếu thì "chưa đo" (AG8). Một bộ đếm trong tiến trình gom bảng `llm_usage` cho
kết quả `cuunan-replay --json`, nguồn chi phí của F24.

Đã có trong mã: che số di động ở cổng tiếp nhận; bản ghi nhật ký `EXTRACT` có `source`, `model_version`, `llm_error`,
`escalated`; `/health` có chế độ và nhà cung cấp mô hình. Chưa có: mọi phần truy vết, đọc số token, bảng giá, trạng thái
truy vết, bảng dùng mô hình. F25 chỉ có phạm vi GĐ1; khối GĐ0 chỉ có một việc rà lời thoại demo (AG8).

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); không đổi `web/`

**Phụ thuộc chính (Primary Dependencies)**: `opentelemetry-api` (đã có, gián tiếp, 1.46.1 trong `backend/uv.lock`);
`opentelemetry-sdk` và `opentelemetry-exporter-otlp-proto-http` (mới, nhóm tùy chọn `obs`); LangGraph 1.3 (bọc nút đã có);
httpx (máy khách Ollama đã có); anthropic (nhóm `cloud`, đã có); FastAPI (`/health`); Pydantic v2 (cấu hình, bảng giá,
trạng thái truy vết). Dịch vụ truy vết chạy ngoài tiến trình: Langfuse tự cài đặt (MIT trừ `ee/`) qua hồ sơ quan sát của
F27, hoặc công cụ xem nhẹ nhận OTLP (research R2)

**Lưu trữ (Storage)**: không thêm kho trong tiến trình; vết nằm ở dịch vụ truy vết (ngoài tiến trình, mặc định cùng máy);
bảng giá là tệp tĩnh `data/reference/llm_pricing.json` (mới); bảng dùng mô hình chỉ ở bộ nhớ và trong kết quả JSON của lượt
phát lại

**Kiểm thử (Testing)**: pytest `backend/tests/` với bộ nhận vết trong bộ nhớ (`InMemorySpanExporter` của SDK) qua đồ gá
T004; máy khách mô hình giả báo số token; cổng cục bộ không có dịch vụ và một máy chủ giả treo cho ca lỗi gửi. CI hiện chỉ
chạy `uv sync --frozen` (không cài nhóm tùy chọn), nên `opentelemetry-sdk` phải có thêm trong nhóm `dev` để kiểm thử F25
chạy thật trên CI thay vì bị bỏ qua; ca "chưa cài SDK" kiểm bằng cách giả lập thiếu mô-đun (T005). Không cần
promptfoo: F25 không đổi prompt hay mô hình. Không cần Playwright: không đổi giao diện

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Chung kết 08/01/2027); CI ubuntu-latest (truy vết tắt)

**Loại dự án (Project Type)**: ứng dụng web; F25 chỉ chạm backend `backend/src/cuunan/` và dữ liệu tham chiếu `data/reference/`

**Mục tiêu hiệu năng (Performance Goals)**: bật truy vết làm thời gian xử lý trung vị mỗi tin của S1 tăng ≤ 5% [Mục tiêu]; tắt tiến trình xong ≤ 5 giây khi dịch vụ truy vết treo [Mục tiêu]; thời gian chờ mỗi lô gửi 2 giây [Mục tiêu]

**Ràng buộc (Constraints)**: không dữ liệu cá nhân trong vết (AG6, nguyên tắc VIII); chỉ gửi tới máy cục bộ hoặc danh sách
cho phép, OFFLINE chỉ máy cục bộ (AG6, AG7); không đổi kết quả nghiệp vụ hay nhật ký quyết định (AG2, I7); mặc định tắt;
không phụ thuộc AGPL, GPL, SSPL, Elastic, NC (nguyên tắc IX); không dựa vào trí nhớ cho API của LangGraph, OpenTelemetry,
Langfuse, Ollama: tra tài liệu hiện hành (T002, `CLAUDE.md`)

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 (77 tin) phát lại 1x–600x; khoảng 6 đoạn cho mỗi tin của luồng tiếp nhận,
cộng 0–2 đoạn gọi mô hình. Ước lượng việc: 34 giờ ở GĐ1 và 0,5 giờ ở GĐ0, vượt cỡ S (≤ 1 ngày-người) của
`docs/FEATURES.md` mục 2; phần cắt được ghi ở research R8 (Q2) và tasks.md

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/graph/pipelines.py:43-129` | ba đồ thị, tên nút ổn định | chỗ bọc `traced_node` (T009, T013) |
| `backend/src/cuunan/service/center.py:203-250` | `ingest`: che số, ghi `MSG:RECEIVED`, gọi đồ thị tiếp nhận | giữ khóa kho cả lúc gọi mô hình (lỗi đã biết F03, F07); chỗ mở gốc vết, đo chờ khóa (T009) |
| `backend/src/cuunan/service/center.py:252-272` | `step_extract`, bản ghi `EXTRACT` | không đổi; vết không thay nhật ký |
| `backend/src/cuunan/extraction/service.py:161-193` | `_llm_fields`: bộ đệm, POL-003, gọi nhỏ rồi lớn | chỗ mở đoạn "Tra bộ đệm", "Gọi mô hình" (T010) |
| `backend/src/cuunan/extraction/llm.py:81-95` | `OllamaClient.extract` | bỏ qua `prompt_eval_count`, `eval_count` (T011) |
| `backend/src/cuunan/extraction/llm.py:115-131` | `AnthropicClient.extract` | bỏ qua `usage`; `max_retries=2` ẩn lần thử lại (T011) |
| `backend/src/cuunan/nlp/normalize.py:14` | mẫu số di động của bộ che | không nhận số máy bàn (lỗi đã biết F06, F18); F25 tự lọc (T015) |
| `backend/src/cuunan/config.py:33-76` | `Settings` | thêm `trace_*`, `llm_pricing_path` (T005) |
| `backend/src/cuunan/api/main.py:41-46`, `backend/src/cuunan/api/main.py:90-108` | `lifespan`, `/health` | dựng và tắt truy vết; khối `tracing` (T021, T022) |
| `backend/src/cuunan/replay/cli.py:41-45` | kết quả `--json` | thêm `llm_usage`, tắt truy vết cuối lệnh (T024) |
| `backend/env.example` | mẫu biến | thêm `CUUNAN_TRACE_*` (T025) |
| `infra/docker-compose.yml` | dịch vụ api, web, ollama, db | chưa có dịch vụ truy vết; hồ sơ quan sát thuộc F27 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| `opentelemetry-sdk` | cùng dòng với `opentelemetry-api` 1.46.1 đã khóa; tra lại ở T002 | Apache-2.0 | dựng `TracerProvider`, `BatchSpanProcessor`, bộ nhận trong bộ nhớ cho kiểm thử; nhóm tùy chọn `obs` | Chưa — T026 |
| `opentelemetry-exporter-otlp-proto-http` | cùng dòng, tra lại ở T002 | Apache-2.0 (phụ thuộc kéo theo như protobuf, requests phải qua `tools/check_licenses.py`) | gửi OTLP qua HTTP tới dịch vụ truy vết; nhóm tùy chọn `obs` | Chưa — T026 |
| Langfuse (dịch vụ, không phải gói mã) | bản tự cài đặt hiện hành, tra ở T002 | MIT, trừ thư mục `ee/` | công cụ xem vết chính; chạy ngoài tiến trình, đóng gói ở F27 | Chưa — T026 |
| Thành phần phụ trợ của Langfuse | tra ở T002 | Postgres: PostgreSQL; ClickHouse: Apache-2.0; Valkey: BSD-3-Clause; kho S3 thay MinIO: phải chọn bản Apache-2.0 hoặc MIT | thay MinIO (AGPL) và Redis 8 theo ADR-0007 | Chưa — T026, đóng gói ở F27 |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | KHÔNG ÁP DỤNG | F25 không giao đội, không gửi tin, không xuất báo cáo, không đổi mức hay trạng thái. Chọn đích gửi vết là cấu hình do quản trị viên đặt, thêm máy ngoài máy cục bộ cần Vai A duyệt; kiểm lúc khởi động ở T020 (xem CC-08) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Không thêm bàn giao giữa các bước; số token (`LlmUsage`), bảng giá và trạng thái truy vết có kiểu và validator (token ≥ 0, giá có ngày, trạng thái chi phí khớp số) — `backend/src/cuunan/obs/usage.py` (mới), `backend/tests/test_obs_cost.py::test_price_table_requires_as_of_and_source` (T007) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Đoạn vết chỉ bọc nút đã có, không gọi thẳng bước, không gán trạng thái — `backend/src/cuunan/graph/pipelines.py`; `backend/tests/test_obs_replay.py::test_s1_same_outcome_with_and_without_tracing` (T018) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Truy vết không đọc hay sửa đầu ra mô hình, không đổi mức hay phân công — `backend/tests/test_obs_replay.py::test_s1_same_outcome_with_and_without_tracing` (T018), `backend/tests/test_obs_tracing.py::test_model_error_span_records_class_only` (T006) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | F25 không có tác dụng phụ tới người dân, đội hay cơ quan ngoài; gửi vết chỉ tới máy cục bộ hoặc danh sách cho phép, kiểm lúc khởi động (research R3 nêu vì sao không qua cổng chính sách ở GĐ1). Nút chạy lại sau `interrupt()` chỉ thêm đoạn có cờ chạy lại, không gửi gì hai lần |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Truy vết không ghi bản ghi nhật ký nào; số và dãy hành động nhật ký bằng nhau khi bật và tắt — `backend/tests/test_obs_replay.py::test_s1_same_outcome_with_and_without_tracing` (T018) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Mặc định tắt; OFFLINE không mở kết nối, bật thì chỉ máy cục bộ; nhãn `live`, `cached`, `rules` và chế độ trên đoạn; chi phí thiếu là "chưa đo" — `backend/tests/test_obs_export.py::test_offline_disabled_opens_no_socket` (T017), `backend/tests/test_obs_tracing.py::test_cached_and_rules_traces` (T006) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Danh sách khóa cho phép, bộ lọc số di động, máy bàn, email, khóa liên hệ; đích chỉ máy cục bộ hoặc danh sách cho phép — `backend/src/cuunan/obs/scrub.py` (mới, T015), `backend/tests/test_obs_privacy.py::test_trace_scrubs_all_phone_forms_email_contact_ref` (T014), `backend/tests/test_obs_export.py::test_disallowed_endpoint_sends_nothing_one_warning` (T017) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Hai gói mới Apache-2.0, nhóm tùy chọn; dịch vụ truy vết chạy riêng; MinIO và Redis 8 được thay (F27 đóng gói) — `tools/check_licenses.py`, `docs/KHAI-BAO-SU-DUNG-AI.md` (T026) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Không thuật ngữ cấm trong gói spec (kiểm bằng `tools/check_specs.py`); khai báo AI và phụ thuộc ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T026) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận 17 AC → kiểm thử ở `specs/025-observability/tasks.md`; mỗi phase story đặt kiểm thử trước cài đặt; không đổi prompt nên không cần ca promptfoo mới; chạy OFFLINE ở quickstart (T027) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Tên đoạn và cảnh báo tiếng Việt có dấu; tin không dấu, viết tắt, tên xã và huyện cũ ở AC-F25-04 — `backend/tests/test_obs_tracing.py::test_field_message_trace_local_model_cost_zero` (T006) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm bàn giao,
không thêm tác dụng phụ, không ghi nhật ký quyết định. Lưu ý không phải cổng: ước lượng vượt cỡ S, đã đưa vào research R8
(Q2) cho trưởng nhóm.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/025-observability/
├── spec.md                         # /speckit-specify + /speckit-clarify
├── plan.md                         # tệp này
├── research.md                     # Phase 0 (R1–R10, câu hỏi mở ở R8)
├── data-model.md                   # Phase 1: cây vết, danh sách thuộc tính cho phép, bảng giá, trạng thái truy vết
├── quickstart.md                   # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── trace-export.md             # vết gửi tới dịch vụ truy vết (OTLP)
│   ├── health-tracing.md           # khối tracing của GET /health
│   ├── llm-pricing.schema.json     # bảng giá có ngày
│   └── replay-llm-usage.schema.json  # khóa llm_usage của cuunan-replay --json
├── checklists/requirements.md
└── tasks.md                        # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/obs/__init__.py          (mới) xuất traced_node, model_call, report_usage, set_attrs, tracing_status
backend/src/cuunan/obs/tracing.py           (mới) dựng TracerProvider khi bật; no-op khi tắt; kiểm đích; danh sách khóa
backend/src/cuunan/obs/scrub.py             (mới) bộ lọc số điện thoại, email, khóa liên hệ
backend/src/cuunan/obs/export.py            (mới) GuardedExporter: cảnh báo một lần, đếm đoạn bỏ
backend/src/cuunan/obs/pricing.py           (mới) đọc và kiểm bảng giá, tính chi phí
backend/src/cuunan/obs/usage.py             (mới) LlmUsage, bộ đếm theo lượt chạy
backend/src/cuunan/config.py                thêm trace_enabled, trace_endpoint, trace_allowed_hosts, trace_headers, llm_pricing_path
backend/src/cuunan/graph/pipelines.py       bọc nút bằng traced_node
backend/src/cuunan/service/center.py        gốc vết trong ingest, đo chờ khóa
backend/src/cuunan/extraction/service.py    đoạn tra bộ đệm, gọi mô hình, lỗi
backend/src/cuunan/extraction/llm.py        báo số token từ phản hồi
backend/src/cuunan/api/main.py              dựng và tắt truy vết trong lifespan; khối tracing ở /health
backend/src/cuunan/replay/cli.py            llm_usage trong --json; tắt truy vết cuối lệnh
backend/pyproject.toml                      nhóm tùy chọn obs; opentelemetry-sdk thêm vào nhóm dev cho kiểm thử
backend/env.example                         CUUNAN_TRACE_*
data/reference/llm_pricing.json             (mới) bảng giá có ngày
backend/tests/conftest.py                   đồ gá span_sink, hàm quét dữ liệu cá nhân
backend/tests/test_obs_tracing.py           (mới)
backend/tests/test_obs_cost.py              (mới)
backend/tests/test_obs_privacy.py           (mới)
backend/tests/test_obs_export.py            (mới)
backend/tests/test_obs_replay.py            (mới)
backend/tests/test_api.py                   thêm test_health_reports_tracing_state
docs/kien-truc/README.md                    thêm dòng obs/ ở bản đồ mô-đun (T029)
```

**Quyết định cấu trúc**: `docs/kien-truc/README.md` mục 2 ghi F25 ở dòng `graph/`, nhưng truy vết cần cả ở `service/`,
`extraction/`, `api/`, `replay/`. Gói `obs/` là gói lá giống `logging`: chỉ nhập thư viện chuẩn, OpenTelemetry (tùy chọn)
và `cuunan.config`; không nhập `domain/` hay bước nào, nên không tạo vòng phụ thuộc và không phá quy tắc "chỉ `graph/` nối
các bước". `graph/pipelines.py` vẫn là nơi duy nhất bọc nút. Hồ sơ dịch vụ truy vết ở `infra/` thuộc F27.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1 chuẩn mở thay cho SDK riêng của một dịch vụ; R2 dịch vụ truy vết, công cụ xem nhẹ, thay thành phần có giấy phép cấm;
  R3 đích gửi vết và danh sách cho phép; R4 danh sách thuộc tính cho phép và bộ lọc; R5 số token và chi phí; R6 gửi nền,
  lỗi gửi, tắt máy; R7 bọc nút, điểm dừng, luồng; R8 câu hỏi mở cho trưởng nhóm kèm giả định; R9 cách đo chi phí truy vết;
  R10 kết quả đối chiếu hội tụ.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; bốn câu hỏi ở R8 chỉ đội trả lời được và đã có giả định mặc
  định. Ba điểm phải tra tài liệu hiện hành trước khi viết mã (T002): tên lớp ngoại lệ điểm dừng và cách chạy nút của
  LangGraph; trường số token của API Ollama; tên logger và cơ chế thử lại của bộ gửi OTLP.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: cây vết của ba luồng; 33 khóa thuộc tính cho phép kèm kiểu và ví dụ tổng hợp; danh sách không bao giờ
  ghi; `LlmUsage` và validator; mẫu của bộ lọc; bảng giá; `TracingStatus`; biến cấu hình; chuyển trạng thái của truy vết.
- **contracts/**: `trace-export.md` (OTLP qua HTTP, tài nguyên, năm bất biến của hợp đồng); `health-tracing.md` (khối
  `tracing` của `/health`); `llm-pricing.schema.json`; `replay-llm-usage.schema.json` (đầu vào của F24).
- **quickstart.md**: kiểm thử tự động không cần dịch vụ; OFFLINE tắt truy vết (không đổi gì); OFFLINE bật tới máy cục bộ với
  tin thực địa; dịch vụ tắt hoặc treo; đích không hợp lệ; bảng ghi số đo cho SC-001 … SC-006.

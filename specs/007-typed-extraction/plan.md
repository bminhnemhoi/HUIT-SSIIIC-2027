# Kế hoạch triển khai (Implementation Plan): F07 — Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

**Đầu vào**: `specs/007-typed-extraction/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (policy-as-code), ADR-0006 (mô hình cục bộ và bộ đệm cho demo OFFLINE); `docs/kien-truc/README.md` mục 2, 6, 7; báo cáo mục 5.3, 5.8, 5.9, 7.3, 8.2; issue #13 mục 5, 6.2, 8, 10

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

<!--
  Plan ĐƯỢC dùng tên công nghệ và đường dẫn mã thật. Tự kiểm: python tools/check_specs.py --strict specs/007-typed-extraction
-->

## Tóm tắt (Summary)

F07 biến `RawMessage` (đã che số điện thoại ở cổng tiếp nhận) thành `ExtractedRequest` qua `ExtractionService.extract`:
bộ quy tắc `extraction/rules.py` luôn chạy; mô hình (Ollama cục bộ hoặc Anthropic đám mây) điền lược đồ hẹp `LlmFields`
(`extra="forbid"`); kết quả mô hình được hợp nhất với lưới an toàn rồi qua validator của `ExtractedRequest`; bộ đệm JSON
theo khóa sha256 cho phép demo OFFLINE với nhãn `cached`. Phần lớn khung đã có trong mã ở commit `f79e2cc` (xem bảng dưới).

Khối GĐ0 (trước 16:00 11/12) có ba việc chính: (1) sửa lỗi an toàn AC-F07-11, hợp nhất theo chiều an toàn để mô hình một
mình không làm mất P1 qua `says_already_safe`, `is_reshare`, `water_trend`, `people_count`; (2) đưa dấu vân tay lời nhắc và
lược đồ vào khóa bộ đệm, làm bộ đệm chịu tệp hỏng, rồi làm nóng và đưa tệp bộ đệm 77 tin S1 vào kho bằng đúng mô hình ghim
trên laptop demo; (3) khóa bằng kiểm thử các hành vi đã có (đầu ra sai rơi về quy tắc, OFFLINE không gọi đám mây, nội dung
gửi đi không có số điện thoại). Khối GĐ1: che họ tên (gọi bộ che của F06), nhà cung cấp tương thích OpenAI chỉ cho dữ liệu
tổng hợp, phân loại cục bộ theo địa chỉ máy chủ, thử lại tối đa 2 lần rồi tín hiệu "cần người xem" (phương án C, cùng F03),
gọi mô hình ngoài `store.lock`, nguồn gốc từng trường, gợi ý địa chỉ phải có căn cứ, và F1 từng trường trên tập giữ riêng.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) chỉ cho hiển thị nguồn gốc trường ở GĐ1 (phối hợp F12)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (`LlmFields`, `ExtractedRequest`); httpx 0.29.0 (BSD-3, `OllamaClient`, client tương thích OpenAI ở GĐ1); anthropic 2.18.0 (Apache-2.0, extra `cloud`, tùy chọn); LangGraph 1.3 (đồ thị tiếp nhận của F03 gọi bước trích xuất); FastAPI (`/health`, chi tiết sự vụ). Máy chủ Ollama chạy ngoài tiến trình: mô hình chính `gemma4:e4b`, dự phòng `gemma4:e2b` theo ADR-0006; máy phát triển hiện có `qwen3:1.7b` (`backend/src/cuunan/config.py:48`)

**Lưu trữ (Storage)**: bộ đệm JSON `data/cache/llm_cache.json` (`JsonCache`, đường dẫn mặc định `config.py:43`; tệp S1 đưa vào kho ở T010); bộ đệm của dữ liệu thật đặt qua `CUUNAN_LLM_CACHE_PATH` vào `backend/.state/` (đã nằm trong `.gitignore`); nhật ký chuỗi băm của F02 cho bản ghi `EXTRACT`; kho bộ nhớ `backend/src/cuunan/store/` (GĐ0)

**Kiểm thử (Testing)**: pytest `backend/tests/` với mô hình giả (`FakeLlm` ở `backend/tests/test_extraction_service.py`) và lớp vận chuyển giả `httpx.MockTransport`; promptfoo `eval/promptfooconfig.yaml` cột `ollama (cuc bo)` chạy trên laptop demo; Playwright `web/e2e/smoke.spec.ts` (chặn yêu cầu ra ngoài) cho phần hiển thị GĐ1

**Nền tảng đích (Target Platform)**: laptop demo Windows chạy OFFLINE với Ollama cục bộ; CI ubuntu-latest chạy `uv sync --frozen` (không có extra `cloud`, không có Ollama, nên mọi kiểm thử CI dùng mô hình giả hoặc tệp bộ đệm)

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: một lần trích xuất trúng bộ đệm ≤ 100 ms [Mục tiêu]; 77/77 tin S1 `cached` khi phát lại OFFLINE [Mục tiêu]; đọc hàng đợi ≤ 1 s khi mô hình mất 5 s (GĐ1) [Mục tiêu]; tỷ lệ chuyển lên mô hình lớn khoảng 15% ở ONLINE [Mục tiêu]. Tham khảo: ADR-0006 ghi 20–40 s mỗi tin cho mô hình chính trên CPU laptop; phiên rà soát 10/12 (ngoài kho mã) thấy khoảng 4,7 s `live` và 2 ms `cached` với `qwen3:1.7b`, chưa lặp lại

**Ràng buộc (Constraints)**: ở GĐ0 mỗi tin `live` làm cả API đứng trong suốt lời gọi mô hình (xem bảng mã hiện có, dòng `center.py`); chạy OFFLINE (AG7); không gửi dữ liệu cá nhân ra ngoài (AG6); mô hình không quyết định mức (AG2, AG4); máy phát triển thiếu bộ nhớ nên làm nóng bộ đệm, chạy bộ ca bằng mô hình thật và diễn tập trên laptop demo; không thêm gói mới; khóa bộ đệm phải ổn định giữa các máy (che số bằng hằng `[SĐT]`, `backend/src/cuunan/nlp/normalize.py:131-139`)

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 77 tin (`data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl`); 21 ca `eval/cases/tiep-nhan.yaml`; 1–2 tin trực tiếp ở buổi 12/12; GĐ1 thêm tập giữ riêng của F24 (cỡ do F24 quyết) và bản biến đổi của tập đó

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/extraction/llm.py` | `PROMPT_VERSION`, `SYSTEM_PROMPT`, `LlmFields`, `OllamaClient`, `AnthropicClient`, `JsonCache` | Khóa bộ đệm chỉ có số phiên bản lời nhắc, không có nội dung lời nhắc và lược đồ (T007); `JsonCache` đọc tệp không bắt lỗi, `get()` không bắt lỗi lược đồ, `put()` ghi đè cả tệp không nguyên tử (T008); `AnthropicClient` chỉ bắt `APIStatusError`, `APIConnectionError` (T030); `OllamaClient.model_for` trả cùng một mô hình cho nhỏ và lớn |
| `backend/src/cuunan/extraction/service.py` | `ExtractionService.extract`, `_merge_safety_net`, `_llm_fields`, `_rules_only` | Hợp nhất chưa theo chiều an toàn: `says_already_safe`, `water_trend`, `people_count` lấy của mô hình, `is_reshare` lấy OR (T017); bộ đệm được hỏi trước kiểm tra chế độ (đúng ý: kết quả lưu sẵn dùng ở OFFLINE), nhưng chỉ khi có client (dòng 162-164): `llm_provider=none` thì không bao giờ trả `cached`; "cục bộ" xác định theo tên `ollama` (T029); lỗi mô hình rơi thẳng về quy tắc, không thử lại (T041). Nhánh `feat/goong-geo` (đang làm, chưa gộp) cũng sửa tệp này quanh lời gọi `locate()` (thêm `_locate_text`, `msg.address_hint`): T017 chỉ sửa khối `data` hoặc thêm hàm hợp nhất riêng để tránh xung đột; T046 làm sau khi nhánh đó gộp |
| `backend/src/cuunan/extraction/rules.py` | `analyse()` → `RuleFindings` (lưới an toàn, đường dự phòng) | Không đổi; đọc dạng đã gấp của F06 |
| `backend/src/cuunan/config.py` | `mode=OFFLINE`, `llm_provider=none`, `ollama_model`, `llm_cache_path`, `escalate_below_confidence=0.6`, `llm_timeout_s=60` | Tệp bộ đệm mặc định chưa có trong kho (T010); `ollama_model` mặc định `qwen3:1.7b` phải đổi sang mô hình đã làm nóng ở T010; GĐ1 thêm cờ chỉ dữ liệu tổng hợp và URL nhà cung cấp (T028). Nhánh `feat/goong-geo` cũng sửa tệp này (khối cấu hình địa lý) |
| `backend/src/cuunan/service/center.py` | `make_llm_client`, luồng tiếp nhận, `step_extract` ghi `EXTRACT` | `with self.store.lock:` (dòng 214) bao cả `intake_graph.invoke` (dòng 238) nên giữ khóa khi gọi mô hình. `center.queue()` không lấy khóa, nhưng luồng SSE `/api/events` gọi `store.events_since()` (lấy khóa, `backend/src/cuunan/store/memory.py:45-47`) ngay trong vòng lặp sự kiện (`backend/src/cuunan/api/main.py:295-307`), nên trong lúc gọi mô hình cả API đứng khi bàn trực đang mở; các thao tác ghi (`review`, `decide_plan`…) cũng chờ khóa. GĐ0: đo và chấp nhận ở T020; GĐ1: T043 cùng F03. Payload `EXTRACT` chưa có bất đồng (T018) |
| `backend/src/cuunan/policy/rules/pol_003_cloud_pii.py` | POL-003 chặn số di động và email chưa che | Chưa chặn họ tên (F06, F18 ở GĐ1) |
| `backend/src/cuunan/geo/locate.py` | `locate(text, resolver, hint)` | Gợi ý địa chỉ của mô hình được giải trước và thắng nếu điểm ≥ 2; gợi ý bịa có thể dời sự vụ (T046) |
| `backend/src/cuunan/api/main.py` | `/health` có `mode`, `llm_provider`, `llm_cache_entries` | Thiếu mô hình ghim (T009) |
| `backend/src/cuunan/service/views.py` | `result_sources`; `source`, `model_version` mỗi tin | Đã có |
| `web/src/components/console/incident-detail.tsx`, `web/src/components/console/marks.tsx` | `SourceLabel`, hiện `model_version` | Đã có; nguồn gốc trường ở GĐ1 (T045) |
| `backend/src/cuunan/replay/cli.py` | `--provider`, `--warm-cache` | Cờ `--warm-cache` khai nhưng không dùng; bộ đệm vẫn được ghi ở mọi lời gọi `live` (T047) |
| `eval/promptfooconfig.yaml`, `eval/provider.py`, `eval/grade.py` | Cột quy tắc và cột Ollama; chấm đạt/không | Chưa có F1 từng trường (T033) |
| `backend/tests/test_extraction_service.py` | `FakeLlm`; 5 kiểm thử | Thêm T003, T014, T037, T038, T040 |

Liên quan nhưng không thuộc F07: phần tra địa chỉ trực tuyến (Goong) đang làm — nhánh `feat/goong-geo`. Việc T046 đổi cách
truyền `hint` vào `locate()` nên làm sau khi nhánh đó gộp, hoặc phối hợp với người làm nhánh đó; F07 không sửa `geo/`.

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm gói mới. Client tương thích OpenAI ở GĐ1 viết bằng httpx đã có. Trọng số `gemma4:e4b`, `gemma4:e2b`, `qwen3:1.7b` không phải gói mã; báo cáo mục 7.3 ghi Apache-2.0, cần đối chiếu thẻ mô hình khi khai báo (T048) | httpx, anthropic đã có ở mục 4 |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F07 không gửi tin, không giao việc, không đổi mức. Lời gọi ra mô hình nước ngoài: `quan_tri` bật cấu hình, POL-003 kiểm từng lời gọi (`backend/src/cuunan/extraction/service.py:173-182`); tệp bộ đệm S1 vào kho sau khi Vai A duyệt (T010). Kiểm thử: `backend/tests/test_llm_providers.py::test_unmasked_text_blocked_falls_back_to_rules` (mới, T023) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `LlmFields` cấm trường lạ, rồi `ExtractedRequest` có validator; sai thì về quy tắc (GĐ0), thử lại tối đa 2 lần rồi tín hiệu "cần người xem" (GĐ1). `backend/tests/test_models.py::TestExtractedRequest::test_extra_fields_forbidden`; `backend/tests/test_center_flow.py::test_llm_extra_priority_field_falls_back_to_rules` (T015); `backend/tests/test_extraction_service.py::test_invalid_output_retried_twice_then_review_signal` (T037) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F07 không tự chuyển trạng thái; bước trích xuất chỉ chạy trong đồ thị tiếp nhận của F03 và trả kết quả để supervisor chuyển. `backend/src/cuunan/service/center.py:252-272`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Lược đồ mô hình không có mức hay đội. Mã hiện tại cho mô hình một mình làm mất P1 qua cờ và xu hướng nước; plan sửa ở GĐ0 (T017, hợp nhất theo chiều an toàn). `backend/tests/test_extraction_service.py::test_llm_cannot_downgrade_life_case` (T014) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Đầu ra duy nhất ra ngoài là lời gọi mô hình nước ngoài: đi qua POL-003 trước; không phải tác dụng phụ tới người dân hay đội nên không cần `interrupt()`; bộ đệm theo khóa làm lời gọi lặp cho cùng kết quả. `backend/tests/test_extraction_service.py::test_cloud_llm_used_online_after_policy`; `backend/tests/test_llm_providers.py::test_cloud_payload_has_no_phone_digits` (T023) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Đúng một bản ghi `EXTRACT` mỗi tin, payload không có văn bản tin (`backend/src/cuunan/service/center.py:252-272`); GĐ0 thêm bất đồng (T018), GĐ1 thêm số lần thử và nguồn gốc. `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | OFFLINE dùng bộ đệm S1, mô hình cục bộ, quy tắc; nhãn `live`, `cached`, `rules` mỗi tin. `backend/tests/test_llm_cache_s1.py::test_s1_replay_all_cached_offline` (mới, T005); `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline`; mọi con số trong spec có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Che số ở cổng tiếp nhận rồi POL-003 (GĐ0); che họ tên bằng bộ che của F06 (GĐ1, T027); bộ đệm của dữ liệu thật không vào kho mã. `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`; `backend/tests/test_llm_providers.py::test_cloud_payload_has_no_name_or_phone` (T024) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm gói; httpx BSD-3, anthropic Apache-2.0 đã khai. `docs/KHAI-BAO-SU-DUNG-AI.md`; `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Lời nhắc, lược đồ, bộ quy tắc do đội viết; dữ liệu S1 và 21 ca là tổng hợp. Khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T048 cho GĐ0, T031 cho GĐ1) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Mỗi AC có một dòng ở ma trận của `specs/007-typed-extraction/tasks.md`, kiểm thử viết trước cài đặt; tính năng dùng LLM có ca promptfoo ở `eval/cases/tiep-nhan.yaml` (cột Ollama, T019) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Ca kiểm thử dùng tin không dấu, teencode, tên huyện cũ (AC-F07-09, AC-F07-11, AC-F07-18, AC-F07-22); lời nhắc tiếng Việt có dấu; lý do lỗi tiếng Việt. `eval/cases/tiep-nhan.yaml`; `backend/tests/test_center_flow.py::test_field_message_live_with_safety_net` (T016) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm tác dụng phụ
mới; trường mới (`disagreements`, `FieldProvenance`, tín hiệu "cần người xem") chỉ chứa mã, không chứa văn bản tin.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/007-typed-extraction/
├── spec.md                       # đặc tả (bản nháp cho chủ spec)
├── plan.md                       # tệp này
├── research.md                   # Phase 0
├── data-model.md                 # Phase 1
├── quickstart.md                 # Phase 1
├── contracts/
│   ├── extraction-service.md     # ExtractionService.extract, quy tắc hợp nhất
│   ├── llm-client.md             # giao diện LlmClient, OFFLINE, POL-003, thử lại
│   ├── cache-format.md           # khóa và định dạng tệp bộ đệm
│   └── api-health-and-detail.md  # /health, chi tiết sự vụ, payload EXTRACT
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/extraction/llm.py            # dấu vân tay khóa (T007), bộ đệm bền (T008), client tương thích OpenAI (T028), bắt lỗi phân tích (T030)
backend/src/cuunan/extraction/service.py        # hợp nhất chiều an toàn (T017), che tên (T027), phân loại cục bộ (T029), thử lại (T041), nguồn gốc (T044), địa chỉ có căn cứ (T046)
backend/src/cuunan/service/center.py            # bất đồng trong EXTRACT (T018), gọi mô hình ngoài khóa (T043, cùng F03)
backend/src/cuunan/api/main.py                  # mô hình ghim trên /health (T009)
backend/src/cuunan/config.py                    # mô hình mặc định bằng mô hình đã làm nóng (T010); cờ chỉ dữ liệu tổng hợp, URL nhà cung cấp (T028)
backend/src/cuunan/replay/cli.py                # tỷ lệ chuyển mô hình lớn (T042), cờ làm nóng (T047)
backend/src/cuunan/replay/field_f1.py           # (mới) F1 từng trường và độ chênh (T033)
backend/src/cuunan/replay/variants.py           # (mới) bản biến đổi tất định của tập giữ riêng (T035)
data/cache/llm_cache.json                       # (mới) bộ đệm 77 tin S1 (T010)
backend/tests/test_extraction_service.py        # T003, T014, T037, T038, T040
backend/tests/test_llm_cache.py                 # (mới) T004
backend/tests/test_llm_cache_s1.py              # (mới) T005
backend/tests/test_llm_providers.py             # (mới) T023, T024, T025, T026
backend/tests/test_field_f1.py                  # (mới) T032
backend/tests/test_center_flow.py               # T015, T016, T039
backend/tests/test_api.py                       # T006
eval/results/2026-12-11-mo-hinh-cuc-bo.md       # (mới) T019
eval/results/f07-f1-tap-giu-rieng.md            # (mới) T036
web/src/components/console/incident-detail.tsx  # nguồn gốc trường (T045, phối hợp F12)
```

**Quyết định cấu trúc**: giữ toàn bộ logic trích xuất trong `backend/src/cuunan/extraction/` đúng dòng `extraction/` của
`docs/kien-truc/README.md` mục 2; phép tính F1 đặt cạnh `replay/evaluate.py` vì dùng chung cách nạp kịch bản và chạy bằng
pytest trong CI (không cần promptfoo); không tạo mô-đun mới cho cổng mô hình ở GĐ0 vì `llm.py` đã đủ nhỏ.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Quy tắc hợp nhất theo chiều an toàn cho từng trường (thứ tự nguy hiểm của `WaterTrend`; cờ làm giảm mức lấy AND).
- R-02 Thành phần của khóa bộ đệm và dấu vân tay lời nhắc; cách để kiểm thử báo đỏ khi quên nâng `PROMPT_VERSION`.
- R-03 Bộ đệm bền: đọc lỗi coi là rỗng, mục sai coi là trượt, ghi qua tệp tạm rồi `os.replace`.
- R-04 Mô hình ghim cho laptop demo, cách ghi tên và digest; quy trình làm nóng S1.
- R-05 Chính sách khi đầu ra sai (phương án C, cùng câu hỏi 1 của F03).
- R-06 Nhà cung cấp tương thích OpenAI và điều kiện "chỉ dữ liệu tổng hợp"; phân loại cục bộ theo địa chỉ máy chủ.
- R-07 Mốc so sánh phát lại S1 chỉ bằng quy tắc (T001).
- R-08 Gọi mô hình ngoài `store.lock` (phối hợp F03).
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các câu hỏi cho trưởng nhóm đã có giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `RawMessage` (vào), `LlmFields` (lược đồ mô hình điền), `ExtractedRequest` (ra), bản ghi bộ đệm, payload
  `EXTRACT`, `ExtractionOutcome` mở rộng (`disagreements`, `needs_review`, `attempts`), `FieldProvenance` (mới, GĐ1); bảng
  hợp nhất từng trường.
- **contracts/**: `extraction-service.md` (hàm `extract`), `llm-client.md` (giao diện client, OFFLINE, POL-003, thử lại),
  `cache-format.md` (khóa và tệp), `api-health-and-detail.md` (`GET /health`, `GET /api/incidents/{id}`, payload `EXTRACT`),
  khớp `backend/src/cuunan/api/main.py`.
- **quickstart.md**: lệnh lấy từ `AGENTS.md` mục 8; kiểm OFFLINE trên laptop demo, làm nóng S1, chạy bộ ca bằng mô hình ghim.

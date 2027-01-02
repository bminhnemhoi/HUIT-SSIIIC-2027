---
description: "Danh sách việc của F25 — Quan sát và truy vết (bản nháp cho Tiến)"
---

# Tasks: F25 — Quan sát và truy vết

**Đầu vào (Input)**: `specs/025-observability/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".
F25 chỉ có phạm vi GĐ1 (`docs/FEATURES.md` mục 2), nên mọi story là [GĐ1]; khối GĐ0 chỉ có T001.

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- Mã việc: chữ `T` và ba chữ số, duy nhất, tăng dần theo thứ tự làm; không đánh lại số.
- `[P]`: chạy song song được (khác tệp, không phụ thuộc việc chưa xong).
- `[USn]`: bắt buộc cho việc trong phase của User Story n.
- `[Vai X]`: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá; D frontend, GIS và định
  tuyến; E dữ liệu, QA, trình phát lại. Không ghi tên người.
- `[~Nh]`: ước lượng giờ, N > 0 và N ≤ 4.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chặn việc trình bày truy vết như đã có ở Vòng Loại; tra tài liệu hiện hành và đo máy demo trước khi viết mã.

- [ ] T001 [GĐ0] [Vai A] [~0.5h] Rà lời thoại demo Vòng Loại và slide để không câu nào nói vết theo từng yêu cầu hay chi phí đo thật đã có; nếu nhắc thì ghi rõ là việc của Chung kết (AG8) — specs/025-observability/spec.md — DoD: lời thoại và slide nộp 12/12 không có câu khẳng định truy vết đã chạy; Vai A xác nhận khi duyệt bản slide nộp — Cập nhật 31/12 (Claude): đã rà ba bộ slide và lời thoại Vòng Loại cùng báo cáo, không câu nào nói truy vết hay chi phí đo thật đã có; biên bản ở docs/HUIT-SSIIC-2026/claude-2-phieu-duyet.md mục 1. Còn Vai A xác nhận bộ slide đã dùng ngày 12/12
- [x] T002 [GĐ1] [Vai B] [~1h] Tra tài liệu hiện hành bằng context7 và trang chính thức cho ba điểm còn mở ở research: lớp ngoại lệ điểm dừng và cách chạy nút của LangGraph, trường số token của API Ollama, logger và cơ chế thử lại của bộ gửi OTLP; chốt phiên bản và giấy phép hai gói mới và thành phần thay MinIO, Redis 8 rồi chuyển cho việc hồ sơ quan sát của F27 — specs/025-observability/research.md — DoD: R2, R5, R6, R7 có ngày tra và đường dẫn mới; không còn chữ "phải tra" trong research.md. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #88: R2 (Langfuse tự cài, thành phần thay MinIO, Redis 8, phiên bản và giấy phép), R5 (prompt_eval_count, eval_count của Ollama /api/chat), R6 (logger và thử lại của bộ gửi OTLP 1.46.1), R7 (điểm dừng và chạy nút LangGraph) đều có ngày tra 10–11/12/2026 và đường dẫn; research.md không còn chữ "phải tra". Đánh [x] khi #88 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): đối chiếu trên `feat/khung-du-an` ngày 19/12: R2, R5, R6, R7 đều có ngày tra (10–11/12/2026) và đường dẫn; research.md không còn chữ "phải tra" — bằng chứng: specs/025-observability/research.md (mục R2, R5, R6, R7)
- [ ] T003 [GĐ1] [Vai E] [~1h] Đo bộ nhớ và CPU của máy demo khi chạy dịch vụ truy vết cùng mô hình cục bộ và API; nếu không đủ thì thử công cụ xem nhẹ — specs/025-observability/research.md — DoD: bảng số đo có nhãn [Đã đo: ngày, máy]; trả lời được câu Q3 ở R8 — Cập nhật 11/12 (Hiếu Nguyễn): chưa có số CPU/RAM cùng API, Ollama và trình xem; cách đo và điều kiện chạy lại ghi ở research.md mục R8.. Cập nhật 11/12 (Hiếu Nguyễn): đã đo ngày 11/12 trên VM 2 vCPU, 3,8 GiB: Langfuse v4 cùng Ollama và API làm cạn RAM (còn 31 MiB), 17/20 vết tới; Jaeger chạy gộp 13 MiB, 20/20 vết; bảng ở research.md R8; còn đo lại trên laptop demo — Cập nhật 30/12 (Claude, Hiếu chưa rà): đã đo Langfuse, Jaeger, Ollama và API trên máy Windows 16 GiB, bảng ở research.md R8; đề xuất Jaeger; còn chờ xác nhận máy này là laptop demo — Cập nhật 31/12: Hiếu xác nhận đã làm trên laptop demo (docs/HUIT-SSIIC-2026/xac-nhan-laptop-demo-31-12.md), chưa kèm số đo hay biên bản mà DoD đòi, nên để mở chờ bổ sung

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: đồ gá kiểm thử và khung mô-đun truy vết mà cả bốn story dùng. Không story nào bắt đầu trước khi xong phase này.

- [x] T004 [GĐ1] [Vai B] [~1h] Đồ gá kiểm thử: fixture span_sink bật truy vết với bộ nhận trong bộ nhớ và trả danh sách đoạn đã đóng; hàm quét mọi thuộc tính của mọi đoạn tìm dãy có dáng số điện thoại, email, khóa liên hệ; máy khách mô hình giả báo số token cố định — backend/tests/conftest.py — DoD: fixture dùng được ở mọi tệp kiểm thử F25; hàm quét có kiểm thử tự kiểm với ba chuỗi bẩn và một chuỗi sạch. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #101 (tests/obs_scan.py, đồ gá span_sink trong conftest.py, tests/test_obs_scan.py tự kiểm ba chuỗi bẩn và một chuỗi sạch). Chưa có máy khách mô hình giả báo số token, chờ T006, T007; đánh [x] khi #101 gộp và phần token xong — Cập nhật 19/12 (Claude, Minh chưa rà): đồ gá vào khung qua #173 (a55d5e4). Máy khách mô hình giả báo token cố định là `_fake_ollama` (412 và 96 token) và `FakeCloud`. Kiểm bằng cách cố ý làm hỏng: cho `find_private` trả rỗng thì kiểm thử tự kiểm đỏ — bằng chứng: backend/tests/obs_scan.py; backend/tests/conftest.py (`span_sink`); backend/tests/test_obs_scan.py::test_scan_finds_dirty_strings; backend/tests/test_obs_scan.py::test_scan_passes_clean_string; backend/tests/test_obs_scan.py::test_span_sink_collects_closed_spans_without_private_values
- [x] T005 [GĐ1] [Vai B] [~2h] Khung gói obs: cấu hình trace_enabled, trace_endpoint, trace_allowed_hosts, trace_headers, llm_pricing_path; chế độ no-op mặc định; API nội bộ traced_node, model_call, report_usage, set_attrs với danh sách khóa cho phép; nhóm phụ thuộc tùy chọn obs — backend/src/cuunan/obs/tracing.py (mới) — DoD: backend/tests/test_obs_tracing.py::test_tracing_disabled_by_default_is_noop viết trước, đỏ rồi xanh; opentelemetry-sdk có trong nhóm dev của backend/pyproject.toml để CI (uv sync --frozen) chạy kiểm thử F25 thay vì bỏ qua; không cài nhóm obs vẫn import được (kiểm bằng giả lập thiếu mô-đun); ruff và pyright sạch. Cập nhật 11/12 (Hiếu Nguyễn): kiểm thử khóa hành vi ở #101 (cb5578b, tests/test_obs_tracing.py): tắt mặc định không mở kết nối, thiếu nhóm obs thì thieu_goi, khóa ngoài danh sách bị bỏ; mã có từ trước nên xanh ngay, không có lượt đỏ — Cập nhật 19/12 (Claude, Minh chưa rà): mã có trước kiểm thử nên kiểm bằng cách cố ý làm hỏng: bỏ nhánh tắt mặc định thì ca no-op đỏ, bỏ chặn khóa ngoài danh sách thì ca danh sách cho phép đỏ. opentelemetry-sdk có trong nhóm `dev` của backend/pyproject.toml; thiếu nhóm obs vẫn chạy (giả lập thiếu mô-đun) — bằng chứng: backend/src/cuunan/obs/tracing.py; backend/tests/test_obs_tracing.py::test_tracing_disabled_by_default_is_noop; backend/tests/test_obs_tracing.py::test_missing_obs_group_still_runs; backend/tests/test_obs_tracing.py::test_set_attrs_drops_keys_outside_allowlist

---

## Phase 3: User Story 1 — Xem vết đầu–cuối của một tin, kèm token và chi phí [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: mỗi tin có một vết đủ bước, mỗi lần gọi mô hình có token và chi phí đo thật, luồng duyệt và điều động có đoạn
cho từng nút.

**Kiểm thử độc lập**: chạy tin qua `CommandCenter` với fixture span_sink và máy khách mô hình giả; không cần dịch vụ truy vết.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T006 [P] [US1] [GĐ1] [Vai B] [~2h] Viết kiểm thử AC-F25-01, AC-F25-04, AC-F25-05, AC-F25-08: gốc và bốn đoạn theo thứ tự; tin thực địa không dấu tên cũ với mô hình cục bộ giả có token và chi phí 0; bộ đệm trúng và chỉ quy tắc; lỗi mô hình chỉ ghi loại lỗi; hai tin chạy đồng thời không lẫn đoạn — backend/tests/test_obs_tracing.py (mới) — DoD: test_intake_trace_has_root_and_four_nodes, test_field_message_trace_local_model_cost_zero, test_cached_and_rules_traces, test_model_error_span_records_class_only đỏ trên mã hiện tại. Cập nhật 11/12 (Hiếu Nguyễn): phần bộ đệm, chỉ quy tắc, lỗi mô hình và mô hình cục bộ giả có token, chi phí 0 có ở tests/test_obs_extraction.py (PR #101); còn thứ tự bốn đoạn và AC-F25-01 đầy đủ — Cập nhật 19/12 (Claude, Minh chưa rà): tên kiểm thử khác DoD, đối chiếu ở bằng chứng. Ý "hai tin chạy đồng thời không lẫn đoạn" thêm ngày 19/12; kiểm bằng cách cho đoạn con dùng một gốc chung thì đỏ. Các ca có từ trước kiểm bằng cách cố ý làm hỏng, ca tương ứng đỏ: bỏ bọc nút Xếp mức, bỏ đọc token Ollama, bỏ nhãn nguồn, thêm `record_exception` — bằng chứng: backend/tests/test_obs_intake.py::test_intake_trace_has_root_and_four_nodes; backend/tests/test_obs_extraction.py::test_root_and_four_steps_in_order; backend/tests/test_obs_extraction.py::test_local_model_call_has_tokens_and_zero_cost; backend/tests/test_obs_extraction.py::test_cache_hit_has_lookup_span_and_no_model_call; backend/tests/test_obs_extraction.py::test_rules_only_has_no_model_spans; backend/tests/test_obs_extraction.py::test_model_error_span_has_only_error_type; backend/tests/test_obs_intake.py::test_two_messages_at_once_keep_separate_traces
- [x] T007 [P] [US1] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F25-06, AC-F25-07: lên mô hình lớn có hai đoạn và tổng chi phí; thiếu token hoặc thiếu giá thì chưa đo và gốc chưa đủ; bảng giá thiếu ngày hay nguồn bị từ chối — backend/tests/test_obs_cost.py (mới) — DoD: test_escalation_two_model_spans_cost_sum, test_missing_usage_or_price_is_chua_do, test_price_table_requires_as_of_and_source đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #102 (tests/test_obs_cost.py: test_escalation_two_model_spans_cost_sum, test_missing_usage_or_price_is_chua_do, test_price_table_requires_as_of_and_source); tổng ở gốc kiểm bằng summarize trên các lần gọi của tin, chưa nối vào đoạn gốc ở service/center.py; đánh [x] khi #102 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): tổng ở gốc nối ngày 19/12 (e68c63f): kiểm thử viết trước, đỏ trên mã cũ. Ba ca có từ trước kiểm bằng cách cố ý làm hỏng, đều đỏ: mô hình cục bộ không còn chi phí 0, bỏ điều kiện thiếu token, cho bảng giá thiếu ngày hay nguồn — bằng chứng: backend/tests/test_obs_cost.py::test_escalation_two_model_spans_cost_sum; backend/tests/test_obs_cost.py::test_missing_usage_or_price_is_chua_do; backend/tests/test_obs_cost.py::test_price_table_requires_as_of_and_source; backend/tests/test_obs_cost.py::test_root_total_is_sum_of_model_spans; backend/tests/test_obs_cost.py::test_root_total_is_chua_du_with_count_of_unmeasured_calls
- [x] T008 [P] [US1] [GĐ1] [Vai B] [~1h] Viết kiểm thử AC-F25-09: sự vụ P1 qua luồng duyệt và điều động có đoạn từng nút, cờ dừng chờ người, cờ chạy lại sau điểm dừng, thời gian chờ, chỉ vai người quyết; không có lý do hay mã người dùng trong vết — backend/tests/test_obs_tracing.py — DoD: test_review_dispatch_traces_mark_resume_and_role_only đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #101 (574c81b): tests/test_obs_flows.py, duyệt và điều động dừng rồi chạy lại, chỉ có decider_role, không có lý do, ghi chú, mã người dùng; đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng: bỏ cờ chạy lại sau điểm dừng hoặc bỏ vai người quyết thì ca luồng duyệt đỏ. Mốc chờ người riêng từng bàn trực (2001de3) có thêm kiểm thử — bằng chứng: backend/tests/test_obs_flows.py::test_review_flow_pause_then_rerun; backend/tests/test_obs_flows.py::test_dispatch_flow_pause_then_rerun; backend/tests/test_obs_flows.py::test_pause_marks_are_per_desk_and_cleared_on_demo_reset; backend/tests/test_obs_flows.py::test_flows_untraced_when_tracing_off

### Cài đặt

- [x] T009 [US1] [GĐ1] [Vai B] [~2h] Mở gốc vết trong ingest (mã tin, kênh, chế độ, giờ kịch bản, thời gian chờ khóa kho; sau khi chạy thêm mã sự vụ, gộp hay mới, trạng thái, mức) và bọc bốn nút tiếp nhận bằng traced_node — backend/src/cuunan/service/center.py, backend/src/cuunan/graph/pipelines.py — DoD: phần cây đoạn của T006 xanh; test_center_flow.py vẫn xanh — Cập nhật Đợt 3: gốc tại CommandCenter._process_intake dùng chung cho ingest và worker sau biên nhận, bao cả hai lần chạy đồ thị. test_intake_trace_has_root_and_four_nodes đạt ở cả hai đường. PR #100, chưa gộp — Cập nhật 19/12 (Claude, Minh chưa rà): gốc ở `CommandCenter._process_intake`, dùng chung cho `ingest` và tiến trình sau biên nhận; gốc mang thêm tổng chi phí của tin từ 19/12. test_center_flow.py xanh trên CI của #173 — bằng chứng: backend/src/cuunan/service/center.py; backend/tests/test_obs_intake.py::test_intake_trace_has_root_and_four_nodes; backend/tests/test_obs_cost.py::test_root_without_model_call_costs_zero
- [x] T010 [US1] [GĐ1] [Vai B] [~2h] Đoạn Tra bộ đệm và Gọi mô hình trong dịch vụ trích xuất, nhãn nguồn live, cached, rules, đoạn lỗi chỉ ghi error.type — backend/src/cuunan/extraction/service.py — DoD: phần bộ đệm, quy tắc và lỗi của T006 xanh; test_extraction_service.py vẫn xanh với FakeLlm cũ. Cập nhật 11/12 (Hiếu Nguyễn): extraction/service.py ghi cuunan.source trên Trích xuất, đoạn Tra bộ đệm khi trúng, đoạn Gọi mô hình quanh mỗi lần gọi, đoạn lỗi chỉ có error.type; kiểm thử tests/test_obs_extraction.py; làm ở PR #101 (24373b0); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng: bỏ nhãn nguồn thì bốn ca trích xuất đỏ; bỏ nhãn `cached` của đoạn Tra bộ đệm thì ca bộ đệm đỏ (kiểm thử thêm phép kiểm ngày 19/12, 88bc4e3) — bằng chứng: backend/src/cuunan/extraction/service.py; backend/tests/test_obs_extraction.py::test_cache_hit_has_lookup_span_and_no_model_call; backend/tests/test_obs_extraction.py::test_rules_only_has_no_model_spans; backend/tests/test_obs_extraction.py::test_model_error_span_has_only_error_type
- [x] T011 [US1] [GĐ1] [Vai B] [~1.5h] Đọc số token từ phản hồi của mô hình cục bộ và mô hình đám mây rồi báo qua report_usage; ghi cờ không đo được lần thử lại bên trong; nhà cung cấp tương thích OpenAI của F07 báo cùng cách khi được thêm — backend/src/cuunan/extraction/llm.py — DoD: phần token của T006 và T007 xanh; giao diện LlmClient không đổi. Cập nhật 11/12 (Hiếu Nguyễn): OllamaClient đọc prompt_eval_count, eval_count; AnthropicClient đọc usage; mô hình đám mây ghi inner_retries khong_do_duoc. Máy khách tương thích OpenAI chưa có trên nhánh này; làm ở PR #101 (24373b0); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): Ollama đọc `prompt_eval_count`, `eval_count`; Anthropic đọc `usage`; máy khách tương thích OpenAI đọc `prompt_tokens`, `completion_tokens` (f6bfdc5). Kiểm bằng cách cố ý làm hỏng: bỏ đọc token Ollama thì ca token đỏ — bằng chứng: backend/src/cuunan/extraction/llm.py; backend/tests/test_obs_extraction.py::test_local_model_call_has_tokens_and_zero_cost; backend/tests/test_obs_extraction.py::test_missing_tokens_left_unmeasured
- [x] T012 [US1] [GĐ1] [Vai C] [~1h] Bảng giá có ngày và hàm tính chi phí: mô hình cục bộ 0 kèm mo_hinh_cuc_bo, thiếu token hoặc giá là chua_do, tổng ở gốc là chua_du khi còn lần chưa đo — data/reference/llm_pricing.json (mới), backend/src/cuunan/obs/pricing.py (mới) — DoD: T007 xanh; bảng giá qua lược đồ contracts/llm-pricing.schema.json. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #102: data/reference/llm_pricing.json (ba mô hình anthropic trong cấu hình, trang giá chính thức tra 2026-12-11), obs/pricing.py, llm_pricing_path; Haiku 5.5 giá bậc nên lời nhắc trên 100.000 token là chua_do; gốc chua_du kèm calls_unmeasured còn chờ nối ở center.py; đánh [x] khi #102 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): gốc ghi `chua_du` kèm số lần gọi chưa có chi phí từ 19/12 (e68c63f) — bằng chứng: data/reference/llm_pricing.json; backend/src/cuunan/obs/pricing.py; backend/tests/test_obs_cost.py::test_repo_price_table_is_valid_and_dated; backend/tests/test_obs_cost.py::test_root_total_is_chua_du_with_count_of_unmeasured_calls
- [x] T013 [US1] [GĐ1] [Vai B] [~1.5h] Bọc nút luồng duyệt và luồng điều động; bắt ngoại lệ điểm dừng để đóng đoạn với cờ dừng chờ người; ghi chạy lại và thời gian chờ theo thread; chỉ đọc khóa vai của quyết định — backend/src/cuunan/graph/pipelines.py — DoD: T008 xanh; test_review_flow_human_decides và test_full_rescue_flow vẫn xanh. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #101 (574c81b): backend/src/cuunan/obs/flows.py bọc nút đồ thị trong graph/pipelines.py, gốc Duyệt sự vụ và Điều động trong service/center.py; đánh [x] khi #100, #101 gộp. Cập nhật 11/12 (Hiếu Nguyễn): sửa sau rà soát 11/12: mốc chờ người nằm trong Tracing của từng bàn trực và được xóa khi làm mới demo (2001de3) — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng như T008. test_review_flow_human_decides và test_full_rescue_flow xanh trên CI của #173 — bằng chứng: backend/src/cuunan/obs/flows.py; backend/tests/test_obs_flows.py::test_review_flow_pause_then_rerun; backend/tests/test_obs_flows.py::test_dispatch_flow_pause_then_rerun

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — Vết không mang dữ liệu cá nhân và không rời khỏi máy được phép [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: không dạng số điện thoại, email, khóa liên hệ, nội dung tin hay địa chỉ nào vào được vết.

**Kiểm thử độc lập**: gửi bộ tin tổng hợp chứa số ở nhiều dạng và phát lại S1 với fixture span_sink, quét mọi thuộc tính.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T014 [P] [US2] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử AC-F25-02, AC-F25-10, AC-F25-11: số 0900000123 không có trong vết; các dạng 0900 000 123, +84 900 000 125, email @example.com, số máy bàn 11 chữ số đầu 02 dựng trong kiểm thử, khóa liên hệ đều không có; trên S1 mọi khóa thuộc danh sách cho phép và bộ đếm thuộc tính bị bỏ bằng 0 — backend/tests/test_obs_privacy.py (mới) — DoD: test_trace_has_no_phone_number, test_trace_scrubs_all_phone_forms_email_contact_ref, test_s1_trace_attributes_allowlisted đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #101 (295a0d7): tests/test_obs_privacy.py có test_trace_has_no_phone_number, test_trace_scrubs_all_phone_forms_email_contact_ref, test_s1_trace_attributes_allowlisted (S1 đầy đủ, dropped_attrs bằng 0) và ca che từng dạng; đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng: bỏ thay thế trong bộ lọc thì 7 ca đỏ. Riêng `test_trace_has_no_phone_number` vẫn xanh vì số di động đã được che ở cổng tiếp nhận, đó là lớp bảo vệ thứ hai — bằng chứng: backend/tests/test_obs_privacy.py::test_trace_has_no_phone_number; backend/tests/test_obs_privacy.py::test_trace_scrubs_all_phone_forms_email_contact_ref; backend/tests/test_obs_privacy.py::test_s1_trace_attributes_allowlisted; backend/tests/test_obs_privacy.py::test_scrub_masks_each_form

### Cài đặt

- [x] T015 [US2] [GĐ1] [Vai B] [~2h] Bộ lọc giá trị chuỗi (di động, máy bàn, có hoặc không mã quốc gia, dãy từ 9 chữ số, email, chuỗi pii://) và chặn khóa ngoài danh sách cho phép trong set_attrs — backend/src/cuunan/obs/scrub.py (mới) — DoD: T014 xanh; không gọi record_exception ở đâu trong gói obs. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #101 (295a0d7): backend/src/cuunan/obs/scrub.py, set_attrs dùng scrub_attr; gói obs không gọi record_exception; đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): gói obs không gọi `record_exception` (đoạn mở với `record_exception=False`) — bằng chứng: backend/src/cuunan/obs/scrub.py; backend/tests/test_obs_privacy.py::test_trace_scrubs_all_phone_forms_email_contact_ref
- [x] T016 [US2] [GĐ1] [Vai E] [~0.5h] Phát lại S1 với mô hình cục bộ và truy vết bật tới máy cục bộ, quét toàn bộ vết bằng hàm quét của T004 — specs/025-observability/quickstart.md — DoD: số dãy tìm thấy ghi vào bảng mục 6 của quickstart với nhãn [Đã đo: ngày, lệnh]; bằng 0 thì SC-002 đạt — Cập nhật 11/12 (Hiếu Nguyễn): chưa đo SC-002; chờ T004 và lượt S1 thật với mô hình, luồng xuất vết cục bộ.. Cập nhật 11/12 (Hiếu Nguyễn): đo ngày 11/12: 0 dãy dữ liệu cá nhân trên 390 đoạn, 1.014 thuộc tính của 77 tin S1 và tin AC-F25-04, ghi ở quickstart mục 6 dòng SC-002. Chưa phủ đoạn Gọi mô hình (chờ T006) — Cập nhật 19/12 (Claude, Minh chưa rà): đoạn Gọi mô hình đã có (T006, T010) nhưng chưa đo lại SC-002 với mô hình cục bộ thật: máy Claude đang chỉ còn khoảng 1,3 GB RAM trống. Cần một lượt S1 với Ollama, các tin không lấy từ bộ đệm, rồi quét bằng `scan_spans` — Cập nhật 30/12 (Claude, Hiếu chưa rà): đạt, S1 và tin AC-F25-04 với `qwen3:1.7b` thật, không dùng bộ đệm: 0 dãy trên 504 đoạn, 78 đoạn Gọi mô hình; quickstart mục 6 dòng SC-002 — bằng chứng: `backend/tests/obs_loopback.py`, `backend/tests/test_obs_loopback.py`, quickstart mục 6 dòng SC-002

**Điểm dừng**: User Story 2 chạy và kiểm thử được độc lập.

---

## Phase 5: User Story 3 — Truy vết tắt, hỏng hay chậm không làm hỏng xử lý tin [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: mặc định tắt; đích không hợp lệ thì không gửi; dịch vụ tắt, treo hay đầy thì xử lý tin như cũ và chỉ một cảnh báo.

**Kiểm thử độc lập**: phát lại S1 với đích là cổng không có dịch vụ, cổng treo, đích ngoài danh sách; so kết quả bật và tắt.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T017 [P] [US3] [GĐ1] [Vai B] [~1.5h] Viết kiểm thử AC-F25-03, AC-F25-12, AC-F25-14, AC-F25-15: dịch vụ không chạy thì không lỗi và đúng một cảnh báo; đích ngoài danh sách thì không mở kết nối và một cảnh báo; OFFLINE tắt thì không mở socket nào (chặn socket trong kiểm thử); OFFLINE với đích cục bộ thì vẫn ghi; dịch vụ treo thì thời gian xử lý trong ngưỡng nới cho CI và tắt máy trong hạn — backend/tests/test_obs_export.py (mới) — DoD: test_trace_service_down_pipeline_ok_one_warning, test_disallowed_endpoint_sends_nothing_one_warning, test_offline_disabled_opens_no_socket, test_offline_local_endpoint_allowed, test_hung_trace_service_bounded_overhead_and_shutdown đỏ. Cập nhật 11/12 (Hiếu Nguyễn): tests/test_obs_export.py: dịch vụ tắt, đích ngoài danh sách, OFFLINE không mở socket, OFFLINE đích cục bộ vẫn ghi, dịch vụ treo; làm ở PR #101 (nhánh feat/hieu-nguyen-f25-export, xếp trên #100); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): tên kiểm thử khác DoD, đối chiếu ở bằng chứng. Kiểm bằng cách cố ý làm hỏng, đều đỏ: cho mọi đích qua thì ca đích ngoài danh sách đỏ; cảnh báo mỗi lần gửi lỗi thì ca gửi lại được đỏ (ca dịch vụ tắt chỉ có một lô nên không phân biệt được) — bằng chứng: backend/tests/test_obs_export.py::test_trace_service_down_pipeline_ok_one_warning; backend/tests/test_obs_export.py::test_disallowed_endpoint_no_connection_one_warning; backend/tests/test_obs_export.py::test_offline_tracing_off_opens_no_socket; backend/tests/test_obs_export.py::test_local_collector_receives_traces_offline; backend/tests/test_obs_export.py::test_hung_service_does_not_slow_intake_and_shutdown_is_bounded; backend/tests/test_obs_export.py::test_guarded_exporter_recovers_with_one_info_line
- [x] T018 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử AC-F25-13: phát lại S1 hai lần trên cùng đồng hồ kịch bản, bật và tắt truy vết; so mức, trạng thái theo mã tin trong kịch bản, dãy hành động và số bản ghi nhật ký — backend/tests/test_obs_replay.py (mới) — DoD: test_s1_same_outcome_with_and_without_tracing chạy được; đỏ khi cố ý cho truy vết ghi một bản ghi nhật ký — Cập nhật 11/12 (Hiếu Nguyễn): test_s1_same_outcome_with_and_without_tracing đã có, xfail khi thiếu cấu hình T005. test_replay_comparison_rejects_one_extra_trace_ledger_entry xác nhận phát hiện một bản ghi thừa. PR #95, chưa gộp. — Cập nhật Đợt 3: trên PR #100, ca bật/tắt S1 chạy đạt với đủ 77 gốc, kết quả và nhật ký giống nhau. PR #100, chưa gộp — Cập nhật 19/12 (Claude, Minh chưa rà): ca bật và tắt S1 chạy trên CI của #173. Ca "một bản ghi thừa" chứng minh phép so bắt được truy vết ghi vào nhật ký — bằng chứng: backend/tests/test_obs_replay.py::test_s1_same_outcome_with_and_without_tracing; backend/tests/test_obs_replay.py::test_replay_comparison_rejects_one_extra_trace_ledger_entry
- [x] T019 [P] [US3] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử AC-F25-16: khối tracing ở /health cho ba trạng thái tắt, đang gửi, mất kết nối; không có chuỗi khóa thử trong phản hồi — backend/tests/test_api.py — DoD: test_health_reports_tracing_state đỏ; test_health_and_meta vẫn xanh. Cập nhật 11/12 (Hiếu Nguyễn): test_health_reports_tracing_state; làm ở PR #101 (nhánh feat/hieu-nguyen-f25-export, xếp trên #100); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm thử ở test_obs_export.py thay vì test_api.py. Kiểm bằng cách cố ý làm hỏng: bỏ khối tracing thì đỏ — bằng chứng: backend/tests/test_obs_export.py::test_health_reports_tracing_state

### Cài đặt

- [x] T020 [US3] [GĐ1] [Vai B] [~1.5h] Kiểm đích lúc khởi động không tra DNS: máy cục bộ, hoặc ở ONLINE và DEGRADED tên máy khớp danh sách cho phép; OFFLINE chỉ máy cục bộ; đích khác thì không dựng bộ gửi, trạng thái tu_choi_dich, một cảnh báo; thiếu nhóm obs thì thieu_goi — backend/src/cuunan/obs/tracing.py — DoD: phần đích và OFFLINE của T017 xanh. Cập nhật 11/12 (Hiếu Nguyễn): đích không hợp lệ thì không dựng bộ gửi, trạng thái tu_choi_dich, một cảnh báo; thiếu nhóm obs thì thieu_goi; làm ở PR #101 (nhánh feat/hieu-nguyen-f25-export, xếp trên #100); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng: cho mọi tên máy qua thì ca đích ngoài danh sách và ca OFFLINE từ chối máy ngoài đều đỏ — bằng chứng: backend/src/cuunan/obs/tracing.py; backend/tests/test_obs_export.py::test_disallowed_endpoint_no_connection_one_warning; backend/tests/test_obs_export.py::test_offline_refuses_allowed_remote_host; backend/tests/test_obs_intake.py::test_offline_rejects_external_trace_endpoint
- [x] T021 [US3] [GĐ1] [Vai B] [~2h] GuardedExporter: gửi nền theo lô có hàng đợi giới hạn, thời gian chờ ngắn, nuốt mọi lỗi, cảnh báo một lần và một dòng thông tin khi gửi lại được, đếm đoạn bỏ, hạ mức nhật ký của bộ gửi gốc; dựng và tắt có hạn giờ trong lifespan của API và cuối lệnh phát lại — backend/src/cuunan/obs/export.py (mới) — DoD: phần dịch vụ tắt và treo của T017 xanh; T018 xanh. Cập nhật 11/12 (Hiếu Nguyễn): obs/export.py GuardedExporter, chỉ coi 2xx là gửi được, tắt máy tối đa 5 giây; làm ở PR #101 (nhánh feat/hieu-nguyen-f25-export, xếp trên #100); đánh [x] khi #100, #101 gộp. Cập nhật 11/12 (Hiếu Nguyễn): sửa sau rà soát 11/12: bộ gửi chỉ gửi header khai trong CUUNAN_TRACE_HEADERS, bỏ header OTEL_EXPORTER_OTLP_* của tiến trình (6100f6c); đoạn vết bị đích từ chối trong phản hồi 2xx (partial_success.rejected_spans) được cộng vào dropped_spans (0ef7ce2) — Cập nhật 19/12 (Claude, Minh chưa rà): thêm bản sửa sau rà soát của #101 (6100f6c, 0ef7ce2). Kiểm bằng cách cố ý làm hỏng: coi mọi phản hồi là gửi được thì ca chuyển hướng đỏ; cảnh báo mỗi lần thì ca gửi lại được đỏ — bằng chứng: backend/src/cuunan/obs/export.py; backend/tests/test_obs_export.py::test_redirect_counts_as_lost_not_sending; backend/tests/test_obs_export.py::test_env_otlp_headers_never_sent; backend/tests/test_obs_export.py::test_partial_success_rejected_spans_are_counted; backend/tests/test_obs_export.py::test_guarded_exporter_recovers_with_one_info_line
- [x] T022 [US3] [GĐ1] [Vai B] [~0.5h] Thêm khối tracing vào /health theo contracts/health-tracing.md — backend/src/cuunan/api/main.py — DoD: T019 xanh. Cập nhật 11/12 (Hiếu Nguyễn): khối tracing ở /health; làm ở PR #101 (nhánh feat/hieu-nguyen-f25-export, xếp trên #100); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): khối tracing ở /health — bằng chứng: backend/src/cuunan/api/main.py; backend/tests/test_obs_export.py::test_health_reports_tracing_state

**Điểm dừng**: User Story 3 chạy và kiểm thử được độc lập.

---

## Phase 6: User Story 4 — Tổng hợp token và chi phí theo lượt chạy cho bộ đánh giá [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: kết quả `cuunan-replay --json` có bảng `llm_usage` đo thật, có cả khi dịch vụ truy vết tắt; F24 đọc bảng này.

**Kiểm thử độc lập**: phát lại kịch bản nhỏ với máy khách mô hình giả báo token cố định, đọc khóa `llm_usage`.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T023 [US4] [GĐ1] [Vai C] [~1h] Viết kiểm thử AC-F25-17: bảng theo nhà cung cấp và mô hình có số lần gọi, chưa đo, lỗi, tổng token, chi phí, ngày bảng giá, số tin bộ đệm và chỉ quy tắc; khớp contracts/replay-llm-usage.schema.json; truy vết tắt vẫn có số — backend/tests/test_obs_replay.py — DoD: test_replay_json_has_llm_usage_table đỏ. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #102, kiểm thử ở tests/test_obs_usage.py::test_replay_json_has_llm_usage_table (theo bảng phân việc vòng 4) thay vì test_obs_replay.py; đánh [x] khi #102 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): kiểm bằng cách cố ý làm hỏng: bộ đếm không ghi lần gọi thì ca bảng llm_usage đỏ — bằng chứng: backend/tests/test_obs_usage.py::test_replay_json_has_llm_usage_table; backend/tests/test_obs_usage.py::test_replay_without_model_counts_rules_only

### Cài đặt

- [x] T024 [US4] [GĐ1] [Vai C] [~1.5h] Bộ đếm LlmUsage trong tiến trình theo lượt chạy và khóa llm_usage trong kết quả phát lại dạng máy đọc — backend/src/cuunan/obs/usage.py (mới), backend/src/cuunan/replay/cli.py — DoD: T023 xanh; báo người làm F24 dùng khóa này cho việc chi phí trên 1.000 yêu cầu. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #102 (UsageCounter, counting() trong obs/usage.py; khóa llm_usage trong replay/cli.py); cần báo người làm F24 dùng khóa này; đánh [x] khi #102 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): thay cho việc báo người làm F24, nối luôn F24 đọc khóa này (0a8d286): `eval/metrics.py` tính chi phí trên 1.000 yêu cầu từ `llm_usage`, kiểm thử viết trước và đỏ trên mã cũ — bằng chứng: backend/src/cuunan/obs/usage.py; backend/src/cuunan/replay/cli.py; backend/tests/test_obs_usage.py::test_replay_json_has_llm_usage_table; backend/tests/test_eval_metrics.py::test_cost_reads_the_llm_usage_table_of_the_run

**Điểm dừng**: User Story 4 chạy và kiểm thử được độc lập.

---

## Phase 7: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T025 [GĐ1] [Vai B] [~0.5h] Thêm biến CUUNAN_TRACE_ENABLED, CUUNAN_TRACE_ENDPOINT, CUUNAN_TRACE_ALLOWED_HOSTS, CUUNAN_LLM_PRICING_PATH vào mẫu cấu hình, mặc định tắt; CUUNAN_TRACE_HEADERS chỉ ở dạng chú thích không có giá trị — backend/env.example — DoD: không có khóa thật; pre-commit (gitleaks) sạch. Cập nhật 11/12 (Hiếu Nguyễn): backend/env.example thêm CUUNAN_TRACE_ENABLED=false, CUUNAN_TRACE_ENDPOINT, CUUNAN_TRACE_ALLOWED_HOSTS; CUUNAN_TRACE_HEADERS và CUUNAN_LLM_PRICING_PATH chỉ ở dạng chú thích; làm ở PR #101 (24373b0); đánh [x] khi #100, #101 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): không có khóa thật; gitleaks xanh trên CI của #173 — bằng chứng: backend/env.example
- [x] T026 [GĐ1] [Vai A] [~0.5h] Khai báo dùng AI cho F25 và ghi hai gói mới, dịch vụ truy vết và thành phần phụ trợ kèm phiên bản, SPDX, lý do — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho F25 ở mục 2 và mục 4; tools/check_licenses.py không báo gói cấm — Cập nhật 24/12 (Claude, Minh chưa rà): dòng F25 ở mục 2.1, hai gói OpenTelemetry, Langfuse và bốn dịch vụ đi kèm ở mục 4; tools/check_licenses.py chạy ngày 24/12 kể cả nhóm obs: 73 gói, 0 bị cấm, 2 cần xem — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md
- [x] T027 [GĐ1] [Vai E] [~1h] Chạy quickstart ở chế độ OFFLINE: tắt truy vết, bật tới máy cục bộ, dịch vụ tắt, đích không hợp lệ; đo SC-001, SC-003, SC-004 — specs/025-observability/quickstart.md — DoD: bảng mục 6 có số [Đã đo: ngày, máy, lệnh] hoặc ghi rõ chưa đạt kèm lý do — Cập nhật 11/12 (Hiếu Nguyễn): đã đo nền OFFLINE 77 tin, trung vị 18,33 ms/tin, nhật ký hợp lệ; chưa đo hai cấu hình bật và trạng thái đầu gửi. Xem quickstart mục 6.. Cập nhật 11/12 (Hiếu Nguyễn): đo lại ngày 11/12 tại cf1ba57 (PR #101): SC-003 và SC-004 năm cấu hình ghi ở quickstart mục 6; trung vị 15,14 ms tắt, 15,19 ms bộ nhận cục bộ giả, chênh lớn nhất 1,17 ms; chưa có số với Langfuse thật (T003) và SC-005 chờ bảng llm_usage — Cập nhật 24/12 (Claude, Minh chưa rà): bảng mục 6 có số đo SC-001, SC-003, SC-004 kèm ngày, máy, lệnh; đo với bộ nhận cục bộ giả, chưa đo với Langfuse thật (T003) — bằng chứng: specs/025-observability/quickstart.md mục 6
- [ ] T028 [GĐ1] [Vai E] [~1h] Diễn tập bước 9 demo Chung kết: giám khảo giả gửi tin, người điều khiển mở vết của tin đó; ghi thời gian cho SC-006; nếu máy không chạy nổi dịch vụ truy vết thì dùng công cụ xem nhẹ hoặc quay video có nhãn ghi hình trước — specs/025-observability/quickstart.md — DoD: biên bản diễn tập có thời gian đo và công cụ đã dùng — Cập nhật 11/12 (Hiếu Nguyễn): biên bản cần lượt diễn tập với người thử, tin tổng hợp và vết tương ứng. Các trường đo và điều kiện dùng video ghi ở quickstart mục 6. — Cập nhật 30/12 (Claude, Hiếu chưa rà): vết mở được sau 2 tới 6 giây (tự động), có video và ảnh dự phòng với mô hình thật; còn chờ diễn tập có người — Cập nhật 31/12: Hiếu xác nhận đã làm trên laptop demo (docs/HUIT-SSIIC-2026/xac-nhan-laptop-demo-31-12.md), chưa kèm số đo hay biên bản mà DoD đòi, nên để mở chờ bổ sung
- [x] T029 [GĐ1] [Vai B] [~0.5h] Cập nhật mục Hiện trạng của spec, ma trận dưới đây và bản đồ mô-đun có dòng obs — specs/025-observability/spec.md, docs/kien-truc/README.md — DoD: mỗi AC đã làm có bằng chứng là kiểm thử đang tồn tại; python tools/check_specs.py --strict specs/025-observability báo 0 lỗi — Cập nhật 19/12 (Claude, Minh chưa rà): mục Hiện trạng đối chiếu lại; ma trận ghi 15 AC đạt và 2 AC một phần (AC-F25-01 chờ mở vết trên công cụ xem thật, AC-F25-15 trung vị tăng 7,7% so với [Mục tiêu] 5%); bản đồ mô-đun có dòng `obs/`. check_specs --strict specs/025-observability: 0 lỗi — bằng chứng: specs/025-observability/spec.md; docs/kien-truc/README.md

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

F25 không có phạm vi GĐ0 (`docs/FEATURES.md` mục 2), nên khối này chỉ có một việc 0,5 giờ của Vai A để giữ AG8 ở Vòng
Loại. Không viết mã truy vết trước giờ đóng băng. Ba lỗi an toàn phải sửa trước 16:00 11/12 không thuộc F25 và không được
sửa ở đây: bước xếp lại tự hạ P1 (F11); P1 kẹt sau `ESCALATED` (F01, F13); hai P2 chiếm chỗ một P1 trong bộ giải điều động
(F14). Lỗi giữ khóa kho khi gọi mô hình thuộc F03, F07; lỗi che thiếu số máy bàn và họ tên thuộc F06, F18.

- T001 · Vai A · ~0.5h · rà lời thoại và slide Vòng Loại, không nói truy vết đã có

### GĐ1 (13/12 → 07/01)

Theo kế hoạch bốn tuần ở báo cáo mô tả dự án mục 10.2: tuần 2 (20–26/12) làm T002–T022; tuần 3 (27/12–2/1) làm T023,
T024 cùng việc đo chi phí thật và cập nhật bảng giá; tuần 4 (3–7/1) diễn tập T028 trước giờ đóng băng mã 5/1.

- T002 · Vai B · ~1h · tra tài liệu hiện hành, chốt phiên bản và giấy phép
- T003 · Vai E · ~1h · đo bộ nhớ máy demo với dịch vụ truy vết
- T004 · Vai B · ~1h · đồ gá span_sink và hàm quét
- T005 · Vai B · ~2h · khung gói obs, no-op mặc định
- T006 · Vai B · ~2h · kiểm thử cây vết, tin thực địa, bộ đệm, lỗi
- T007 · Vai C · ~1h · kiểm thử token và chi phí
- T008 · Vai B · ~1h · kiểm thử luồng duyệt và điều động
- T009 · Vai B · ~2h · gốc vết trong ingest, bọc nút tiếp nhận
- T010 · Vai B · ~2h · đoạn bộ đệm, gọi mô hình, lỗi
- T011 · Vai B · ~1.5h · đọc số token từ phản hồi
- T012 · Vai C · ~1h · bảng giá và hàm chi phí
- T013 · Vai B · ~1.5h · bọc nút duyệt và điều động
- T014 · Vai B · ~1.5h · kiểm thử dữ liệu cá nhân trong vết
- T015 · Vai B · ~2h · bộ lọc và danh sách khóa cho phép
- T016 · Vai E · ~0.5h · quét vết S1, đo SC-002
- T017 · Vai B · ~1.5h · kiểm thử đích, OFFLINE, dịch vụ tắt và treo
- T018 · Vai E · ~1h · kiểm thử S1 bật và tắt truy vết cho cùng kết quả
- T019 · Vai B · ~0.5h · kiểm thử khối tracing ở /health
- T020 · Vai B · ~1.5h · kiểm đích lúc khởi động
- T021 · Vai B · ~2h · GuardedExporter, cảnh báo một lần
- T022 · Vai B · ~0.5h · khối tracing ở /health
- T023 · Vai C · ~1h · kiểm thử bảng llm_usage
- T024 · Vai C · ~1.5h · bộ đếm và llm_usage trong phát lại
- T025 · Vai B · ~0.5h · biến mẫu trong env.example
- T026 · Vai A · ~0.5h · khai báo AI và phụ thuộc
- T027 · Vai E · ~1h · chạy quickstart OFFLINE, đo SC
- T028 · Vai E · ~1h · diễn tập bước 9 demo Chung kết
- T029 · Vai B · ~0.5h · cập nhật Hiện trạng, ma trận, bản đồ mô-đun

Tổng GĐ1: 34 giờ (Vai B 24,5; Vai C 4,5; Vai E 4,5; Vai A 0,5), vượt cỡ S (≤ 1 ngày-người) của `docs/FEATURES.md` mục 2.
Nếu trưởng nhóm giữ cỡ S hoặc thiếu người, cắt theo thứ tự (research R8, Q2): US4 (T023, T024; F24 ghi "chưa đo"); luồng
duyệt và điều động (T008, T013); trạng thái ở điểm sức khỏe (T019, T022). Phần còn lại khoảng 28 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F25-01 | `backend/tests/test_obs_tracing.py::test_intake_trace_has_root_and_four_nodes` (sẽ viết) | T006, T009, T010 |
| AC-F25-02 | `backend/tests/test_obs_privacy.py::test_trace_has_no_phone_number` (sẽ viết); nền đã có: `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` | T014, T015 |
| AC-F25-03 | `backend/tests/test_obs_export.py::test_trace_service_down_pipeline_ok_one_warning` (sẽ viết) | T017, T021 |
| AC-F25-04 | `backend/tests/test_obs_tracing.py::test_field_message_trace_local_model_cost_zero` (sẽ viết) | T006, T009, T010, T011, T012 |
| AC-F25-05 | `backend/tests/test_obs_tracing.py::test_cached_and_rules_traces` (sẽ viết) | T006, T010 |
| AC-F25-06 | `backend/tests/test_obs_cost.py::test_escalation_two_model_spans_cost_sum` (sẽ viết) | T007, T011, T012 |
| AC-F25-07 | `backend/tests/test_obs_cost.py::test_missing_usage_or_price_is_chua_do` (sẽ viết) | T007, T012 |
| AC-F25-08 | `backend/tests/test_obs_tracing.py::test_model_error_span_records_class_only` (sẽ viết); nền đã có: `backend/tests/test_extraction_service.py::test_llm_failure_falls_back_to_rules` | T006, T010 |
| AC-F25-09 | `backend/tests/test_obs_tracing.py::test_review_dispatch_traces_mark_resume_and_role_only` (sẽ viết) | T008, T013 |
| AC-F25-10 | `backend/tests/test_obs_privacy.py::test_trace_scrubs_all_phone_forms_email_contact_ref` (sẽ viết) | T014, T015 |
| AC-F25-11 | `backend/tests/test_obs_privacy.py::test_s1_trace_attributes_allowlisted` (sẽ viết) | T014, T015, T016 |
| AC-F25-12 | `backend/tests/test_obs_export.py::test_disallowed_endpoint_sends_nothing_one_warning` (sẽ viết) | T017, T020 |
| AC-F25-13 | `backend/tests/test_obs_replay.py::test_s1_same_outcome_with_and_without_tracing` (sẽ viết) | T018, T009 |
| AC-F25-14 | `backend/tests/test_obs_export.py::test_offline_disabled_opens_no_socket`, `backend/tests/test_obs_export.py::test_offline_local_endpoint_allowed` (sẽ viết) | T017, T020 |
| AC-F25-15 | `backend/tests/test_obs_export.py::test_hung_trace_service_bounded_overhead_and_shutdown` (sẽ viết) | T017, T021 |
| AC-F25-16 | `backend/tests/test_api.py::test_health_reports_tracing_state` (sẽ viết); nền đã có: `backend/tests/test_api.py::test_health_and_meta` | T019, T022 |
| AC-F25-17 | `backend/tests/test_obs_replay.py::test_replay_json_has_llm_usage_table` (sẽ viết) | T023, T024 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: T002 trước mọi việc viết mã (tra tài liệu); T004, T005 chặn mọi story. T003 song song với T004, T005.
- **User Story 1**: cần F07 giữ vị trí gọi mô hình ở `ExtractionService._llm_fields` và F03 giữ tên nút; nếu F03 (PR #7) đổi
  cách dựng đồ thị (bộ lưu điểm kiểm bền), T009 và T013 bọc lại theo tên nút mới. Nhà cung cấp tương thích OpenAI của F07
  (GĐ1) báo token theo T011.
- **User Story 2**: cần T005 (set_attrs). Không phụ thuộc bộ che của F06, F18.
- **User Story 3**: cần T005; T021 cần T020. T018 cần T009 và T010 để có vết thật khi bật.
- **User Story 4**: cần T011, T012. Việc chi phí của F24 cần T024; dịch vụ truy vết trong gói demo là việc hồ sơ quan sát
  của F27, cần kết quả T002.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
Sau T005: T006 (test_obs_tracing.py), T007 (test_obs_cost.py), T014 (test_obs_privacy.py), T017 (test_obs_export.py)
khác tệp, chạy cùng lúc được. T012 (bảng giá, Vai C) song song với T009, T010 (Vai B).
```

## Chiến lược triển khai (Implementation Strategy)

1. Trước 16:00 11/12: chỉ T001. Không đụng mã.
2. Tuần 2 của GĐ1: T002 → T005, rồi US1 (MVP: vết thấy được trên một tin), US2 (an toàn dữ liệu) trước khi bật truy vết
   với dữ liệu nào, US3 (không làm hỏng xử lý tin).
3. Tuần 3: US4 cùng việc đo chi phí thật của F24; cập nhật bảng giá sau 1/1/2027.
4. Tuần 4: T027, T028, T029 trước đóng băng mã 5/1.
5. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Đối chiếu hội tụ (speckit-converge) ngày 10/12/2026: mọi khoảng trống giữa spec, plan và mã đã có việc ở trên (research
  R10), nên không nối thêm phase "Convergence".
- Chạy `python tools/check_specs.py --strict specs/025-observability` trước khi mở pull request.

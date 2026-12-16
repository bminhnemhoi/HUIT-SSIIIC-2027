# Hợp đồng: vết gửi tới dịch vụ truy vết (F25)

Đây là giao diện ra ngoài duy nhất của F25: những gì dịch vụ truy vết tự cài đặt nhận được.

## Giao thức

- OTLP qua HTTP (protobuf), một yêu cầu `POST` cho mỗi lô, tới `CUUNAN_TRACE_ENDPOINT` + `/v1/traces`.
  Với Langfuse, cấu hình URL gốc kết thúc bằng `/api/public/otel`. Công cụ xem nhẹ nhận ở cổng OTLP HTTP của
  nó. F25 nối `/v1/traces` vào URL gốc rồi truyền URL đầy đủ cho bộ gửi. Khi nhận địa chỉ qua tham số
  `endpoint`, OpenTelemetry 1.46.1 dùng nguyên văn. T017 kiểm đường dẫn cuối trên yêu cầu loopback.
  Tra ngày 11/12/2026: [đích OTLP Langfuse](https://langfuse.com/integrations/native/opentelemetry#opentelemetry-endpoint),
  [bộ gửi OTLP/HTTP](https://github.com/open-telemetry/opentelemetry-python/blob/v1.46.1/exporter/opentelemetry-exporter-otlp-proto-http/src/opentelemetry/exporter/otlp/proto/http/trace_exporter/__init__.py).
- Tiêu đề xác thực lấy nguyên từ `CUUNAN_TRACE_HEADERS` (bí mật, chỉ ở `backend/.env`).
- Gửi nền theo lô, hàng đợi tối đa 2.048 đoạn, thời gian chờ mỗi lô 2 giây `[Mục tiêu]` (research R6).
- Chỉ gửi khi đích qua kiểm tra lúc khởi động (research R3): máy cục bộ; hoặc ở ONLINE, DEGRADED, máy có tên trong
  `CUUNAN_TRACE_ALLOWED_HOSTS`. OFFLINE chỉ máy cục bộ.

## Tài nguyên (resource) của tiến trình

| Thuộc tính | Giá trị |
|---|---|
| `service.name` | `cuunan-api` hoặc `cuunan-replay` |
| `service.version` | `cuunan.__version__` |
| `cuunan.ruleset_version` | `cuunan.RULESET_VERSION` |
| `cuunan.policy_version` | `cuunan.policy.POLICY_VERSION` |

Không có tên máy, tên người dùng hệ điều hành hay đường dẫn thư mục nhà.

## Đoạn

Cây đoạn và danh sách thuộc tính cho phép ở `data-model.md` mục 1 và 2. Tóm tắt các bất biến của hợp đồng:

1. Mỗi tin của luồng tiếp nhận: đúng một gốc "Tiếp nhận tin", bốn con theo thứ tự `extract`, `fuse`, `triage`, `notify`.
2. Mỗi lần gọi mô hình: một đoạn "Gọi mô hình" con của "Trích xuất", có `gen_ai.system`, `gen_ai.request.model`,
   `cuunan.cost_status`; có `gen_ai.usage.*` khi đo được; có `gen_ai.usage.cost` khi `cost_status` là `do_duoc` hoặc
   `mo_hinh_cuc_bo`.
3. Đoạn lỗi: trạng thái `ERROR`, thuộc tính `error.type`; không có sự kiện `exception` (không gọi `record_exception`).
4. Không khóa nào ngoài danh sách cho phép; không giá trị chuỗi nào khớp mẫu ở `data-model.md` mục 4.
5. Thời điểm và thời lượng đoạn theo đồng hồ thật; giờ kịch bản ở `cuunan.scenario_time`.

## Kiểm thử hợp đồng

- `backend/tests/test_obs_tracing.py::test_intake_trace_has_root_and_four_nodes` (T006)
- `backend/tests/test_obs_privacy.py::test_s1_trace_attributes_allowlisted` (T014)
- `backend/tests/test_obs_export.py::test_disallowed_endpoint_sends_nothing_one_warning` (T017)

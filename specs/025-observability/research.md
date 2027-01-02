# Nghiên cứu (Phase 0): F25 — Quan sát và truy vết

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Mỗi mục ghi theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Phần dựa trên tài liệu bên ngoài ghi ngày tra và
đường dẫn. Việc T002 đã đối chiếu lại phiên bản, giấy phép và hành vi ở R2, R5, R6, R7 bằng trang chính thức ngày
11/12/2026; khi nâng phiên bản thì tra lại trước khi viết mã (`CLAUDE.md`).
Không có số đo nào trong tệp này: mọi ngưỡng là `[Mục tiêu]`.

## R1. Ghi vết theo chuẩn mở, không gắn mã với một dịch vụ

- **Quyết định**: mã sản phẩm chỉ gọi API của OpenTelemetry (gói `opentelemetry-api`, đã có trong `backend/uv.lock` dưới
  dạng phụ thuộc gián tiếp, phiên bản 1.46.1). SDK (`opentelemetry-sdk`) và bộ gửi OTLP qua HTTP
  (`opentelemetry-exporter-otlp-proto-http`) là nhóm phụ thuộc tùy chọn `obs` trong `backend/pyproject.toml`; không cài
  nhóm này thì mô-đun truy vết chạy ở chế độ không làm gì (no-op) và không lỗi. T002 chốt cả hai gói ở bản **1.46.1**,
  cùng bản với API trong lockfile. Cả hai có SPDX **Apache-2.0** và hỗ trợ Python 3.12–3.13 (tra ngày 11/12/2026:
  [SDK](https://pypi.org/project/opentelemetry-sdk/1.46.1/),
  [bộ gửi HTTP/protobuf](https://pypi.org/project/opentelemetry-exporter-otlp-proto-http/1.46.1/)).
  Không dùng SDK riêng của Langfuse, không
  dùng bộ ghi tự động của LangGraph hay LangChain (callback handler).
- **Lý do**: (1) đổi dịch vụ truy vết (Langfuse, công cụ nhẹ hơn ở R2, hay dịch vụ trong nước sau này) không phải sửa mã;
  (2) bộ ghi tự động của khung đồ thị ghi cả trạng thái và đầu vào, đầu ra của nút, tức là có thể ghi lý do do cán bộ nhập
  và cụm địa chỉ, trái với danh sách thuộc tính cho phép (R4); (3) API của OpenTelemetry khi chưa cấu hình SDK là no-op
  theo thiết kế, đúng yêu cầu "mặc định tắt".
- **Phương án đã cân nhắc**: SDK Python của Langfuse (giấy phép MIT, dựng trên OpenTelemetry, thêm một phụ thuộc và gắn
  mã với một nhà cung cấp); callback của LangChain cho Langfuse (ghi nội dung tự động, loại); chỉ ghi tệp JSONL tự viết
  (không có công cụ xem cho demo, loại).

## R2. Dịch vụ truy vết và công cụ xem vết

- **Quyết định**: dịch vụ chính là Langfuse tự cài đặt (theo `AGENTS.md` mục 6, ADR-0007 và báo cáo mô tả dự án mục 7:
  "Arize Phoenix → Langfuse"). Langfuse nhận OTLP qua HTTP (JSON hoặc protobuf, chưa nhận gRPC) ở đường dẫn
  `/api/public/otel` (tra ngày 10/12/2026: <https://langfuse.com/integrations/native/opentelemetry>). Phương án nhẹ cho máy
  demo: một công cụ xem vết nhận OTLP, chạy một tiến trình, giấy phép Apache-2.0 (ứng viên: Jaeger bản chạy gộp), chỉ dùng
  nếu T003 cho thấy máy demo không chạy nổi Langfuse cùng mô hình cục bộ.
- **Lý do**: theo trang tự cài đặt (tra ngày 10/12/2026: <https://langfuse.com/self-hosting> và
  <https://langfuse.com/self-hosting/deployment/docker-compose>), Langfuse cần Postgres, ClickHouse, Redis hoặc Valkey và
  kho đối tượng kiểu S3; tệp compose mẫu dùng MinIO (AGPL) và Redis; máy chạy nên có ít nhất 4 nhân, 16 GiB bộ nhớ, 100 GiB
  đĩa. Máy demo còn chạy mô hình cục bộ, nên cần phương án nhẹ. Vì mã chỉ phát OTLP (R1), đổi công cụ xem chỉ là đổi địa
  chỉ đích.
- **Đường dẫn OTLP** (tra ngày 11/12/2026): khi truyền đích trực tiếp vào bộ gửi dành cho vết, dùng đường dẫn
  đầy đủ `/api/public/otel/v1/traces`. Với Langfuse v4, đối chiếu cấu hình xác thực và gửi
  `x-langfuse-ingestion-version: 4` để vết xuất hiện theo thời gian thực. Dùng cổng host khác nếu bàn trực
  đang chiếm cổng 3000. [Tài liệu OTLP của Langfuse](https://langfuse.com/integrations/native/opentelemetry#opentelemetry-endpoint).
- **Thay thành phần có giấy phép cấm** (ADR-0007, đóng gói thuộc F27): dùng **Valkey từ bản 8** (BSD-3-Clause)
  và **SeaweedFS** (Apache-2.0) cho cache/hàng đợi và kho S3. Langfuse hỗ trợ chính thức cả hai. Đặt Valkey ở chế
  độ `maxmemory-policy=noeviction`. Với SeaweedFS, tạo bucket trước, cấu hình tệp định danh và bật
  `FORCE_PATH_STYLE` cho sự kiện, media và xuất theo lô. F27 ghim ảnh và chạy thử nhận một lô OTLP, rồi đọc lại
  vết sau khi khởi động lại. T002 xác nhận tài liệu. Gói Compose của dự án còn chờ chạy thử.
  ClickHouse (Apache-2.0) và Postgres (PostgreSQL License) chạy như dịch vụ riêng.
  Tra ngày 11/12/2026: [cache Langfuse](https://langfuse.com/self-hosting/deployment/infrastructure/cache),
  [kho S3 Langfuse](https://langfuse.com/self-hosting/deployment/infrastructure/blobstorage#seaweedfs),
  [giấy phép Valkey](https://github.com/valkey-io/valkey/blob/unstable/COPYING),
  [giấy phép SeaweedFS](https://github.com/seaweedfs/seaweedfs/blob/master/LICENSE).
- **Phương án đã cân nhắc**: Arize Phoenix (Elastic License 2.0, cấm theo ADR-0007); Opik (báo cáo mô tả dự án mục 7.5 nêu
  là phương án khác; chưa tra giấy phép hiện hành, để GĐ2); dịch vụ truy vết thuê bao ở nước ngoài (loại theo AG6 và
  Clarifications câu 1).

## R3. Đích gửi vết và danh sách cho phép

- **Quyết định**: cấu hình mới trong `backend/src/cuunan/config.py`: `trace_enabled: bool = False`,
  `trace_endpoint: str = "http://127.0.0.1:3000/api/public/otel"`, `trace_allowed_hosts: list[str] = []`,
  `trace_headers: SecretStr | None = None` (tiêu đề xác thực, chỉ đặt trong `.env`, không bao giờ ghi ra nhật ký hay
  `/health`). Lúc khởi động, mô-đun truy vết phân tích máy của `trace_endpoint` **không tra DNS**:
  - máy cục bộ = `localhost`, `127.0.0.0/8`, `::1`;
  - ở OFFLINE chỉ chấp nhận máy cục bộ;
  - ở ONLINE và DEGRADED chấp nhận máy cục bộ hoặc tên máy khớp đúng một mục của `trace_allowed_hosts`;
  - đích khác: không dựng bộ gửi, không mở kết nối, ghi đúng một cảnh báo, trạng thái truy vết là `tu_choi_dich`.
- **Lý do**: AG6, hiến pháp nguyên tắc VIII; thêm một máy ngoài máy cục bộ là chuyển dữ liệu cho bên khác, cần Vai A duyệt
  (Clarifications câu 1). Không tra DNS để kiểm thử OFFLINE không mở kết nối nào và để tên máy không bị đánh tráo.
- **Phương án đã cân nhắc**: biểu diễn việc gửi vết thành `ProposedAction` qua cổng chính sách (F18). Loại cho GĐ1: kiểm
  từng lô vết qua cổng chính sách tốn công và mỗi verdict khác "cho phép" sẽ ghi vào nhật ký quyết định, làm vết xen vào
  nhật ký (trái AC-F25-13). Nếu GĐ2 cho vết rời máy, F18 thêm một luật kiểm cấu hình lúc khởi động.

## R4. Danh sách thuộc tính cho phép và bộ lọc

- **Quyết định**: mọi thuộc tính đi qua một hàm duy nhất `obs.set_attrs(span, **attrs)`:
  - khóa phải thuộc `ALLOWED_KEYS` (danh sách ở `data-model.md`); khóa khác bị bỏ và tăng bộ đếm `obs.dropped_attrs`
    (kiểm thử khẳng định bằng 0 trên S1);
  - giá trị chuỗi qua `obs/scrub.py`: thay mọi dãy có dáng số điện thoại (di động `0|+84|84` + đầu 3, 5, 7, 8, 9 + 8 chữ
    số; máy bàn `02` + 9 chữ số; có dấu cách, chấm, gạch nối giữa các nhóm), mọi dãy từ 9 chữ số liền trở lên, mọi email và
    mọi chuỗi bắt đầu bằng `pii://` bằng `[đã che]`;
  - lỗi chỉ ghi `error.type` (tên lớp ngoại lệ, ví dụ `TimeoutException`) và trạng thái lỗi của đoạn; KHÔNG gọi
    `record_exception` (thông điệp và vết ngăn xếp có thể chứa đầu ra mô hình, xem lỗi kiểm schema).
- **Lý do**: bộ che ở cổng tiếp nhận (`backend/src/cuunan/nlp/normalize.py:14`) chỉ nhận số di động; khóa liên hệ là băm
  SHA-256 cắt 16 ký tự không muối của số (`backend/src/cuunan/nlp/normalize.py:102-104`), đoán ngược được bằng thử hết
  dải số. Danh sách cho phép chặn từ gốc; bộ lọc là lớp phòng thủ thứ hai.
- **Phương án đã cân nhắc**: bộ xử lý đoạn ở bước gửi để lọc lại (đoạn đã đóng là bất biến trong SDK, phải dựng lại đối
  tượng; để làm lớp thứ ba nếu kiểm thử cho thấy cần); dùng bộ che của F06 (chưa có số máy bàn và họ tên, loại).

## R5. Số token và chi phí

- **Quyết định**:
  - Mỗi lần gọi mô hình chạy trong `with obs.model_call(provider, model, large=...) as call:` đặt ở
    `ExtractionService._llm_fields` (`backend/src/cuunan/extraction/service.py:161-193`). Máy khách mô hình báo số token qua
    `obs.report_usage(input_tokens, output_tokens)` (biến ngữ cảnh), nên giao diện `LlmClient` và `FakeLlm` trong kiểm thử
    không đổi; máy khách chưa báo thì token là "chưa đo".
  - Mô hình cục bộ: đọc `prompt_eval_count` và `eval_count` trong phản hồi `/api/chat` không stream (đối chiếu 11/12/2026 với
    [Ollama POST /api/chat](https://docs.ollama.com/api/chat)). Mô hình đám mây: đọc `usage.input_tokens`, `usage.output_tokens` của phản hồi `messages.parse`.
    Nhà cung cấp tương thích OpenAI mà F07 thêm ở GĐ1: `usage.prompt_tokens`, `usage.completion_tokens`.
  - Chi phí = token × giá trong `data/reference/llm_pricing.json` (mới; mỗi mục có nhà cung cấp, mô hình, giá USD trên một
    triệu token vào và ra, ngày `as_of`, đường dẫn nguồn). Nhà cung cấp cục bộ (`ollama`) luôn 0 kèm trạng thái
    `mo_hinh_cuc_bo`. Thiếu token hoặc thiếu giá: trạng thái `chua_do`, không có số.
  - Thuộc tính gửi đi theo quy ước GenAI của OpenTelemetry mà Langfuse đọc được: `gen_ai.system`, `gen_ai.request.model`,
    `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cost` (Langfuse ánh xạ `gen_ai.usage.cost`
    thành khóa `total` của chi phí, theo trang tra ngày 10/12/2026); thêm `cuunan.cost_status` và `cuunan.price_as_of`.
    Đặt chi phí tường minh để Langfuse không tự suy chi phí từ bảng giá riêng của nó.
- **Lý do**: AG8; khớp quyết định R12 của F24 (chi phí chỉ từ token đo được × bảng giá có ngày). Bảng giá đặt ở `data/`
  vì mã sản phẩm không được phụ thuộc `eval/` (nơi chứa dữ liệu NC theo ADR-0007); xem câu hỏi Q1 ở R8.
- **Phương án đã cân nhắc**: đổi `LlmClient.extract` trả thêm số token (phá giao diện của F07 và mọi kiểm thử dùng
  `FakeLlm`); ước lượng token từ độ dài văn bản (trái AG8, loại); để Langfuse tự tính chi phí (không có khi dùng công cụ
  xem nhẹ, và F24 cần số khi dịch vụ truy vết tắt).
- **Biết trước**: máy khách đám mây đặt `max_retries=2` (`backend/src/cuunan/extraction/llm.py:109`); thư viện tự thử lại
  bên trong, chỉ phản hồi cuối có số token. Đoạn ghi `cuunan.inner_retries = "khong_do_duoc"`.

## R6. Gửi nền, lỗi gửi và tắt máy

- **Quyết định**: dùng `BatchSpanProcessor` của SDK với hàng đợi giới hạn (2.048 đoạn), lô 512, chu kỳ 2 giây, thời gian chờ
  gửi 2 giây `[Mục tiêu]`. Bọc bộ gửi OTLP trong `GuardedExporter` (`obs/export.py`, mới):
  - bắt mọi ngoại lệ và kết quả "thất bại", không bao giờ ném lên;
  - lần thất bại đầu tiên: ghi đúng một `WARNING` ("không gửi được vết tới dịch vụ truy vết; xử lý tin vẫn chạy bình
    thường") và đặt trạng thái `mat_ket_noi` kèm thời điểm;
  - khi gửi lại được: một dòng `INFO`, trạng thái `dang_gui`;
  - đếm số đoạn bị bỏ (lô gửi lỗi + hàng đợi đầy);
  - Bản 1.46.1 dùng logger `opentelemetry.exporter.otlp.proto.http.trace_exporter` cho lỗi và cảnh báo của bộ
    gửi. Bộ gửi dùng chung một ngân sách thời gian cho gửi và thử lại. Lỗi kết nối và một số mã HTTP tạm thời có
    thể được thử lại, với backoff có jitter hoặc `Retry-After` trong thời gian còn lại. Chỉ phát thông báo do
    `GuardedExporter` quản lý. Kiểm thử riêng phản hồi 3xx: transport gốc không đi theo chuyển hướng, nhưng bộ gửi
    coi cả 2xx và 3xx là thành công. Chạy thử ngày 11/12/2026 với bộ nhận HTTP cục bộ trả 307: bộ nhận
    chỉ thấy một POST vào đường dẫn đã cấu hình, nhưng bộ gửi trả `SUCCESS`. Trạng thái `/health` chỉ báo
    gửi được khi nhận 2xx.
    Tra ngày 11/12/2026: [logger bộ gửi](https://github.com/open-telemetry/opentelemetry-python/blob/v1.46.1/exporter/opentelemetry-exporter-otlp-proto-http/src/opentelemetry/exporter/otlp/proto/http/trace_exporter/__init__.py),
    [ngân sách thử lại](https://github.com/open-telemetry/opentelemetry-python/blob/v1.46.1/exporter/opentelemetry-exporter-otlp-common/src/opentelemetry/exporter/otlp/common/http.py),
    [transport mặc định](https://github.com/open-telemetry/opentelemetry-python/blob/v1.46.1/exporter/opentelemetry-exporter-http-transport/src/opentelemetry/exporter/http/transport/_urllib3.py).
  Tắt máy: `force_flush` rồi `shutdown` với tổng thời gian ≤ 5 giây `[Mục tiêu]`, gọi trong `lifespan` của API và cuối
  `cuunan-replay`.
- **Lý do**: AC-F25-03, AC-F25-15; hiến pháp nguyên tắc VII (chậm được, không bỏ tin). Bộ xử lý đồng bộ
  (`SimpleSpanProcessor`) gửi ngay trên luồng xử lý tin, nên dịch vụ treo sẽ chặn tin.
- **Phương án đã cân nhắc**: tự viết hàng đợi và luồng gửi (lặp lại SDK); gửi vào tệp rồi đồng bộ sau (thêm một kho chứa
  dữ liệu vận hành, để GĐ2 nếu cần).

## R7. Bọc nút đồ thị, điểm dừng và luồng

- **Quyết định**:
  - `obs.traced_node(code, name_vi)` bọc hàm nút khi đăng ký trong `backend/src/cuunan/graph/pipelines.py` (tên mã nút
    giữ nguyên: `extract`, `fuse`, `triage`, `notify`, `ask`, `apply`, `propose`, `await_approval`).
  - Gốc vết của luồng tiếp nhận mở trong `CommandCenter.ingest` (`backend/src/cuunan/service/center.py:203-250`) quanh lời gọi
    `intake_graph.invoke`, ghi `cuunan.msg_id`, `cuunan.channel`, `cuunan.mode`, `cuunan.lock_wait_ms` (thời gian chờ khóa kho
    đo quanh `with self.store.lock`), `cuunan.scenario_time` (giờ của đồng hồ hệ thống, khác đồng hồ thật khi phát lại), sau
    khi chạy thì thêm `cuunan.incident_id`, `cuunan.is_new`, `cuunan.state`, `cuunan.priority`.
  - Điểm dừng: khi nút gọi điểm dừng, khung đồ thị ném một ngoại lệ đặc biệt; `traced_node` bắt đúng loại đó, đóng đoạn
    với trạng thái OK và `cuunan.paused_for_human = true`, ghi thời điểm vào một bảng nhỏ theo `thread_id`, rồi ném lại. Lần
    chạy lại của cùng nút trên cùng `thread_id` ghi `cuunan.rerun_after_pause = true` và `cuunan.human_wait_s`. Vai người
    quyết lấy từ `resolution` hay `decision` của trạng thái nhưng chỉ đọc khóa vai, không đọc `reason` hay `note`.
  - LangGraph **1.3.0** ném `langgraph.errors.GraphInterrupt` khi `interrupt()` chưa có giá trị tiếp tục.
    Bọc nút để ghi cờ rồi ném lại đúng ngoại lệ. Khi tiếp tục bằng `Command(resume=...)` trên cùng `thread_id`,
    khung chạy lại nút từ đầu. `BackgroundExecutor.submit()` chép `ContextVar` bằng `copy_context()` rồi chạy
    tác vụ trong ngữ cảnh đó trên luồng của executor. Chạy thử ngày 11/12/2026 bằng bản từ lockfile:
    một đồ thị một nút nhận đúng `ContextVar` trong hai lệnh `invoke` đồng thời, và một đồ thị có lưu điểm kiểm
    dừng rồi tiếp tục trên cùng `thread_id`. Trong ca một nút, hàm chạy ngay trên luồng gọi. T006 vẫn cần kiểm
    vết cha–con ở luồng tiếp nhận thực tế.
    Tra ngày 11/12/2026: [điểm dừng](https://docs.langchain.com/oss/python/langgraph/interrupts),
    [mã nguồn interrupt](https://github.com/langchain-ai/langgraph/blob/1.3.0/libs/langgraph/langgraph/types.py),
    [executor](https://github.com/langchain-ai/langgraph/blob/1.3.0/libs/langgraph/langgraph/pregel/_executor.py).
- **Lý do**: AC-F25-01, AC-F25-09; F03 có thể đổi bộ lưu điểm kiểm (checkpointer) nhưng tên nút là giao diện ổn định.
- **Phương án đã cân nhắc**: dò sự kiện chạy của khung đồ thị (stream events) để dựng vết sau khi chạy (mất thời lượng
  thật của nút, khó gắn lần gọi mô hình vào đúng nút).

## R8. Câu hỏi mở cho trưởng nhóm (giả định mặc định đang dùng)

| Mã | Câu hỏi | Người quyết | Giả định mặc định |
|---|---|---|---|
| Q1 | Bảng giá chung đặt ở đâu: `data/reference/llm_pricing.json` (sản phẩm đọc được) hay `eval/pricing.yaml` như R12 của F24? | Tiến (chủ F24, F25) | `data/reference/llm_pricing.json`; F24 đọc cùng tệp, không giữ bảng thứ hai |
| Q2 | Phạm vi đặc tả ước khoảng 34 giờ ở GĐ1, vượt cỡ S (≤ 1 ngày-người) của `docs/FEATURES.md` mục 2. Giữ đủ hay cắt? | Minh và Tiến | Giữ phần lõi (khoảng 28 giờ, gồm US1–US3 trừ hai mục cắt dưới); cắt trước, theo thứ tự: US4 (F24 ghi "chưa đo"), AC-F25-09 (luồng duyệt, điều động), AC-F25-16 (trạng thái ở điểm sức khỏe); đề nghị sửa cỡ F25 thành M ở `docs/FEATURES.md` |
| Q3 | Máy demo Chung kết có chạy nổi dịch vụ truy vết đầy đủ cùng mô hình cục bộ không; nếu không thì dùng công cụ xem nhẹ hay video? | Cả nhóm, sau số đo T003 | Đo ở T003; không đủ thì dùng công cụ xem nhẹ (R2), vẫn không được thì video có nhãn "ghi hình trước". **Đã chốt 11/12/2026:** Langfuse trên máy từ 8 GiB, đo lại T003 trên máy đó; Jaeger làm phương án dự phòng |
| Q4 | Có cho vết rời máy demo (máy chủ trong nước) ở GĐ1 không? | Vai A | Không ở GĐ1; danh sách cho phép để trống |

**T003, 11/12/2026:** [Đã đo: 11/12/2026, VM VirtualBox `Docker-Local` 2 vCPU, 3,8 GiB RAM, không swap; API chạy trên máy dev Windows x64 tại PR #101 `cf1ba57`, nối vào VM qua đường hầm SSH; Ollama 0.40.21 với `qwen3:1.7b`; bộ đệm LLM rỗng để mọi tin gọi mô hình thật; 20 tin đầu của S1, OFFLINE; lấy mẫu `docker stats` và `free -m` mỗi 2–3 giây.]

| Lượt | RAM VM dùng (đỉnh) | RAM còn trống (thấp nhất) | Trình xem: RAM, CPU đỉnh | Ollama: RAM, CPU đỉnh | Vết tới trình xem | Tin xử lý |
|---|---|---|---|---|---|---|
| Chờ, chỉ Langfuse v4 (7 container) | 2,6 GiB | 1,2 GiB | web 766 MiB, ClickHouse 585 MiB, worker 462 MiB, còn lại khoảng 150 MiB | chưa nạp mô hình, 402 MiB | không áp dụng | không áp dụng |
| Langfuse v4 + Ollama + API | 3.865 MiB | 31 MiB | web 1,16 GiB và 103%; ClickHouse 701 MiB; worker 461 MiB | 979 MiB, 85% | 17/20 (3 lô bị Langfuse trả 500 "stream is not readable" khi VM cạn RAM, đoạn bị bỏ có đếm) | 20/20, 0 lỗi, nhật ký hợp lệ |
| Jaeger (bản chạy gộp, `jaegertracing/jaeger:latest`) + Ollama + API | 2.719 MiB | 1.177 MiB | 13 MiB, 0,2% | 1,99 GiB, 207% | 20/20 (120 đoạn), 0 đoạn bị bỏ | 20/20, 0 lỗi, nhật ký hợp lệ |

Trả lời Q3 trên cấu hình đã đo: máy 4 GiB không chạy nổi Langfuse đầy đủ cùng mô hình cục bộ. RAM cạn tới 31 MiB, trình xem làm rơi 3/20 vết, Ollama bị ép còn khoảng 1 GiB. Jaeger chạy gộp chỉ tốn 13 MiB, giữ đủ vết. Đề xuất cho máy demo Chung kết: dùng Jaeger. Chỉ dùng Langfuse khi máy demo có từ 8 GiB RAM trở lên, và phải đo lại trên chính máy đó. Số đo này lấy trên VM, chưa phải laptop demo. Trưởng nhóm quyết ở Q3.

**Quyết định Q3, 11/12/2026 (Hiếu Nguyễn):** demo Chung kết chạy Langfuse đầy đủ trên máy từ 8 GiB RAM trở lên. Trước Chung kết phải đo lại T003 trên chính máy đó, với cùng kịch bản và cùng mô hình. Nếu số đo vẫn cạn RAM hoặc rơi vết thì dùng Jaeger. Máy 4 GiB không dùng Langfuse.

**T003, 30/12/2026:** [Đã đo: 30/12/2026, máy Windows 16 GiB, i5-12500H, RTX 3050 4 GiB; Ollama 0.40.26 với `qwen3:1.7b` trên GPU; 20 tin qua `POST /api/messages`, OFFLINE, bộ đệm rỗng; `uv run python -m tests.obs_loopback api`]

| Lượt | RAM trống của máy: đầu, thấp nhất | Trình xem: RAM | Ollama: RAM, VRAM | API: RAM | Vết tới | Tin tới vết, trung vị |
|---|---|---|---|---|---|---|
| Langfuse 4.97.0 (VM 4 GiB) + Ollama + API | 1.510, 82 MiB | VM 2.482 MiB | 985, 1.999 MiB | 187 MiB | 20/20 | 4,0 giây |
| Jaeger 2.23.0 (bản Windows) + Ollama + API | 7.837, 7.353 MiB | 66 MiB | 854, 2.001 MiB | 187 MiB | 20/20 | 2,0 giây |

Máy đang chạy cả các phiên làm việc khác và hai lượt không cùng tải nền. Langfuse không rơi vết nhưng RAM cạn, nên theo quyết định Q3 ở trên thì đề xuất Jaeger. Chưa xác nhận máy này là laptop demo. Chi tiết ở `docs/HUIT-SSIIC-2026/claude-4-ket-qua.md`.

## R9. Đo chi phí của truy vết

- **Quyết định**: so thời gian xử lý trung vị mỗi tin khi phát lại S1 (77 tin, chỉ quy tắc) giữa ba cấu hình: tắt; bật với
  bộ nhận vết trong bộ nhớ; bật với đích là một cổng treo (nhận kết nối, không trả lời). Ngưỡng tăng ≤ 5% `[Mục tiêu]`.
  Kiểm thử T017 dùng ngưỡng nới hơn để không chập chờn trên CI; số đo thật ghi ở quickstart (T027) với nhãn
  `[Đã đo: ngày, máy, lệnh]`.
- **Lý do**: AC-F25-15, SC-004; AG8.

## R10. Đối chiếu hội tụ (speckit-converge) ngày 10/12/2026

Đọc mã theo phạm vi của plan (đồ thị, trung tâm điều phối, dịch vụ trích xuất, máy khách mô hình, cấu hình, API, trình
phát lại). Kết quả: toàn bộ phạm vi F25 là `missing` (chưa có truy vết nào); ba chỗ `partial` đã ghi ở mục Hiện trạng
của spec (che số di động ở cổng tiếp nhận; bản ghi nhật ký `EXTRACT` có lỗi mô hình; điểm sức khỏe chưa có trạng thái truy
vết); không có chỗ `contradicts` hay `unrequested`. Mọi khoảng trống đã có việc trong tasks.md, nên không nối thêm phase
"Convergence".

# ADR-0002: LangGraph 1.3 làm khung điều phối

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Trưởng nhóm; Backend/điều phối
- **Liên quan:** hiến pháp nguyên tắc III, V; ADR-0001, ADR-0005; báo cáo mục 5.2, 7.2; ghi chú nghiên cứu 04

## Bối cảnh và vấn đề

ADR-0001 chọn supervisor tất định và bàn giao có kiểu. Cần một khung hiện thực: đồ thị có cạnh điều kiện,
điểm dừng chờ người (human-in-the-loop) bền vững qua khởi động lại, lưu trạng thái, chạy được với mô hình
đám mây lẫn Ollama cục bộ, trong Python 3.12 cùng FastAPI. Hiến pháp yêu cầu **chỉ một khung điều phối**.

## Yếu tố quyết định

- Có `interrupt()` và tiếp tục sau dừng với checkpointer bền vững (SQLite cho demo, Postgres về sau).
- Cạnh điều kiện viết bằng mã, không bắt buộc LLM chọn bước.
- Giấy phép dễ dãi; được bảo trì tích cực; bản ổn định.
- Không khóa vào một nhà cung cấp mô hình hay một đám mây.
- Đội học nhanh được trong vài ngày; tài liệu tra được qua context7.

## Các phương án đã xem xét

1. **LangGraph 1.3** (`StateGraph`, `interrupt()`, `Command(resume=...)`, checkpointer SQLite và Postgres).
2. **Pydantic AI** (xác thực đầu ra có tự hỏi lại, thực thi bền vững qua nhiều backend, duyệt công cụ có người).
3. **Google ADK 2.x** (workflow tuần tự, vòng lặp, song song, đồ thị; xác nhận công cụ; đánh giá; A2A).
4. **OpenAI Agents SDK** (`needs_approval`, `RunState` tuần tự hóa được).
5. Khác: CrewAI, Microsoft Agent Framework, tự viết máy trạng thái thuần không dùng khung.

## Quyết định

Chọn **LangGraph 1.3**, chỉ dùng phần lõi:

- Một `StateGraph` trong `cuunan.graph`; supervisor là các cạnh điều kiện tất định. **Không** dùng
  `langgraph-supervisor-py` (đã bị lưu trữ; LangChain khuyên dựng supervisor trực tiếp).
- Mỗi nút trả về một mô hình Pydantic thuộc 15 hợp đồng dữ liệu; mọi chuyển trạng thái sự vụ gọi
  `cuunan.domain.state_machine.transition()`.
- `interrupt()` đặt trước bước điều động; tác dụng phụ (gửi thẻ, gửi tin, xuất báo cáo) đặt **sau**
  `interrupt()` và có khóa idempotency, vì khi tiếp tục, nút chạy lại từ đầu.
- Checkpointer SQLite cho GĐ0 và GĐ1; Postgres cho thí điểm. `thread_id` gắn với sự vụ.
- Temporal hoặc DBOS chỉ được xem xét khi có luồng kéo dài nhiều ngày hoặc cần thử lại bảo đảm cho kênh
  SMS/Zalo; khi đó viết ADR mới.

## Hệ quả

**Tích cực**

- Có sẵn human-in-the-loop bền vững, đúng điểm nhấn của sản phẩm.
- Đồ thị là mã Python thuần, dễ kiểm thử từng nút; chạy được với Ollama khi OFFLINE.
- Giấy phép MIT; cộng đồng lớn; tài liệu hiện hành.

**Tiêu cực và rủi ro**

- Nút chạy lại sau `interrupt()`: mọi tác dụng phụ phải idempotent; đây là lỗi dễ mắc nhất, phải có kiểm thử.
- Phụ thuộc hệ sinh thái LangChain; phải ghim phiên bản `langgraph` và `langgraph-checkpoint-sqlite`.
- Schema phản hồi `interrupt()` có kiểu cần `langgraph>=1.2.12`; kiểm khi nâng cấp.

## Xác nhận tuân thủ

- Chỉ một khung điều phối trong `backend/pyproject.toml`; rà phụ thuộc mỗi pull request.
- Kiểm thử: tắt tiến trình khi đang dừng ở `interrupt()`, khởi động lại, tiếp tục; tác dụng phụ xảy ra đúng
  một lần.
- Kiểm thử: không nút nào gọi trực tiếp nút khác ngoài đồ thị.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| LangGraph 1.3 | `interrupt()` + checkpointer bền vững; MIT; bản 1.3.0 ngày 8/12/2026, khoảng 46.000 sao | Nút chạy lại sau tiếp tục; phụ thuộc hệ LangChain |
| Pydantic AI | Kiểu mạnh nhất, tự hỏi lại khi xác thực hỏng, 10 backend thực thi bền vững; MIT | Mô hình "tác tử gọi công cụ" là trung tâm; đồ thị tất định và HITL nhiều bước phải tự ghép |
| Google ADK 2.x | Đầy đủ nhất: workflow, xác nhận công cụ, đánh giá, A2A; Apache-2.0 | Nghiêng về Google Cloud; đồ thị mới có từ ADK 2.0 |
| OpenAI Agents SDK | HITL qua `needs_approval`, trạng thái chạy tuần tự hóa được; MIT | Vẫn ở 0.x; xoay quanh OpenAI; tài liệu cảnh báo snapshot không được xác thực |
| CrewAI | Phổ biến | Trừu tượng nhập vai kém tất định cho logic điều động |
| Microsoft Agent Framework | Kế thừa Semantic Kernel và AutoGen | Mạnh nhất ở .NET/Azure |
| Tự viết thuần | Không phụ thuộc | Phải tự làm checkpoint, tiếp tục, truy vết |

## Bằng chứng và tham khảo

- [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) (MIT, bản 1.3.0 ngày 8/12/2026).
- [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts): nút chạy lại từ đầu khi
  tiếp tục; tác dụng phụ không idempotent phải đặt sau `interrupt()`.
- [langgraph-supervisor-py](https://github.com/langchain-ai/langgraph-supervisor-py): đã lưu trữ.
- [Pydantic AI](https://pydantic.dev/docs/ai/overview/); [pydantic-ai](https://github.com/pydantic/pydantic-ai);
  [durable execution](https://pydantic.dev/docs/ai/integrations/durable_execution/overview/).
- [google/adk-python](https://github.com/google/adk-python) (Apache-2.0); [adk.dev](https://adk.dev/).
- [openai/openai-agents-python](https://github.com/openai/openai-agents-python) (MIT, 0.x);
  [Agents SDK HITL](https://openai.github.io/openai-agents-python/human_in_the_loop/).
- [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI); [microsoft/agent-framework](https://github.com/microsoft/agent-framework);
  [microsoft/autogen](https://github.com/microsoft/autogen) (đã lưu trữ).
- Ghi chú nghiên cứu `research_notes/Nâng cấp Aegis cho SSIIC 2026/04_ma_nguon_mo_va_cong_cu.md`, mục 1.

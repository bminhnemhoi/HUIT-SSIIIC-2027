# backend: lõi xử lý `cuunan`

Python 3.12 · FastAPI · LangGraph 1.3 · Pydantic v2 · VROOM · vietnamadminunits

> Nguyên tắc: **AI đề xuất – con người quyết định – hệ thống chứng minh.** Hãy đọc `../AGENTS.md` trước khi sửa mã.

## Chạy nhanh

```bash
cd backend
uv sync                      # tạo .venv và cài phụ thuộc (gồm nhóm dev)
uv run pytest                # toàn bộ kiểm thử, không cần mạng hay LLM
uv run cuunan-replay --scenario S1-dong-dak-lak-2025-11 --limit 20   # chạy pipeline trên kịch bản
uv run cuunan-api            # API tại http://127.0.0.1:8000, tài liệu tại /docs
```

Biến môi trường dùng tiền tố `CUUNAN_`. Mẫu đầy đủ có chú thích nằm ở `env.example`: sao chép thành `backend/.env` rồi sửa. Mặc định `CUUNAN_MODE=OFFLINE` và `CUUNAN_LLM_PROVIDER=none`: hệ thống chạy hoàn toàn bằng quy tắc, không gọi mạng. Muốn dùng LLM cục bộ: `CUUNAN_LLM_PROVIDER=ollama`, `CUUNAN_OLLAMA_MODEL=gemma4:e4b`. Muốn dùng API tương thích OpenAI (đám mây, chỉ ở `CUUNAN_MODE=ONLINE`): `CUUNAN_LLM_PROVIDER=openai`, đặt `CUUNAN_OPENAI_API_KEY` và `CUUNAN_OPENAI_MODEL_SMALL` trong `backend/.env`.

## Bản đồ mã

| Gói | Tầng | Vai trò |
|---|---|---|
| `domain/` | — | Từ vựng (`enums`), hợp đồng dữ liệu (`models`), máy trạng thái 16 trạng thái + bất biến I1–I7 (`state_machine`) |
| `nlp/` | L0 | Chuẩn hóa tiếng Việt: bỏ dấu để so khớp, teencode, tách SĐT sang kho PII |
| `geo/` | L0 | Địa chỉ cũ → mới (63 → 34 tỉnh) bằng `vietnamadminunits`, khoảng cách, đa giác ngập |
| `extraction/` | L0 | Trích xuất có kiểu: bộ quy tắc (offline) và LLM (Ollama, Anthropic, tương thích OpenAI) có bộ đệm, nhãn `cached`/`live` |
| `fusion/` | L1 | Gộp trùng theo không gian–thời gian–văn bản–SĐT băm; sổ bằng chứng; điểm tin cậy C |
| `triage/` | L1 | Điểm khẩn cấp U, sàn P1 `R_TINH_MANG_*`, từ chối tự quyết khi bất định |
| `dispatch/` | L2 | VROOM (pyvroom), dự phòng greedy; kế hoạch luôn ở trạng thái `DE_XUAT` |
| `policy/` | L3 | Policy-as-code: mọi `ProposedAction` sắp ra ngoài đều phải qua đây |
| `ledger/` | L5 | Nhật ký quyết định chuỗi băm chỉ ghi thêm |
| `reports/` | — | Sitrep tiếng Việt + CAP 1.2 XML |
| `graph/` | — | Supervisor = LangGraph `StateGraph` tất định với `interrupt()` trước điều động |
| `store/` | — | Repository (bộ nhớ) — giao diện để thay bằng Postgres/PostGIS (ADR-0005) |
| `replay/` | — | Trình phát lại thảm họa đọc `data/scenarios/*` |
| `api/` | — | FastAPI + SSE cho bàn điều hành |

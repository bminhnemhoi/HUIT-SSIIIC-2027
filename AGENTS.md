# AGENTS.md: hướng dẫn cho AI coding agent làm việc trong repo này

> Đọc file này trước mọi việc. Nó áp dụng cho Claude Code (qua `CLAUDE.md`) và mọi agent hỗ trợ chuẩn AGENTS.md.

## 1. Dự án là gì

**[Tên dự án]** là trợ lý AI hỗ trợ ra quyết định cho **Ban Chỉ huy Phòng thủ dân sự cấp xã** và các đội cứu hộ. Hệ thống gom, gộp trùng, kiểm chứng, xếp ưu tiên và điều phối yêu cầu cứu nạn đến từ Zalo, SMS, web và tổng đài. **AI đề xuất, người chỉ huy quyết định.** Hệ thống bổ sung cho tổng đài 112 và tổng đài 113 hợp nhất, không thay thế chúng.

- Cuộc thi: HUIT SSIIC 2026. Vòng Loại diễn ra **12/12/2026**, Chung kết dự kiến **08/01/2027**. Thể lệ và bối cảnh cuộc thi: `docs/HUIT-SSIIC-2026/00-CONTEXT.md`.
- Bản mô tả dự án đầy đủ là nguồn sự thật cho thiết kế: `reports/Nâng cấp Aegis cho SSIIC 2026.md`.
  - Kiến trúc: mục 5.
  - Schema: mục 5.4.
  - Phạm vi demo 12/12: mục 10.1.
- Ghi chú nghiên cứu gốc nằm ở `research_notes/Nâng cấp Aegis cho SSIIC 2026/`, gồm 01 đến 06.
- Tên sản phẩm là **Kairos** (đề xuất trong #198, Vai A duyệt ngày 22/12/2026; trùng tên đề tài đã đăng ký). Tài liệu cũ còn ghi `[Tên dự án]` thì hiểu là Kairos; mã, giao diện và chữ gửi ra ngoài dùng Kairos. Không tự đặt tên khác.

## 2. Quy tắc bắt buộc về tính nguyên gốc

Dự án tham khảo **ý tưởng** của "Aegis: Autonomous Multi-Agent Crisis Command". Đó là một dự án đã đoạt giải Nhì Gemini 3 Hackathon, là tác phẩm của người khác, và mã nguồn không có giấy phép. Thể lệ HUIT SSIIC cấm sản phẩm đã đoạt giải và cấm đạo văn; BTC có quyền kiểm tra mã nguồn.

- **KHÔNG** sao chép, dịch hay viết lại sát mã, giao diện, kịch bản dữ liệu, tên agent hoặc thuật ngữ riêng từ `github.com/iamdanishm/aegis`. Các thuật ngữ riêng cần tránh gồm "Protocol Zero", "Spotlight Protocol" và "Civilian-to-Command".
- **KHÔNG** dùng chữ "Aegis" trong tên sản phẩm, tên module hay giao diện.
- Mọi mã trong repo do đội viết, có thể với sự hỗ trợ của AI. Mỗi lần dùng AI đáng kể phải ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md`.

## 3. Kiến trúc tóm tắt (chi tiết ở mục 5 của bản mô tả)

```
Kênh (Zalo Bot / web form / SMS / bản ghi tổng đài / trình phát lại)
  → Cổng tiếp nhận (lưu bản gốc, tách PII) → kho sự kiện
  → Supervisor = máy trạng thái TẤT ĐỊNH (LangGraph StateGraph + checkpoint)
      → Intake (LLM trích xuất theo schema → ExtractedRequest)
      → Công cụ vị trí (vietnamadminunits: tên đơn vị hành chính cũ → mới, geocode, Plus Code)
      → Kiểm chứng & Gộp trùng (quy tắc + tương đồng + bằng chứng thời tiết/ngập → VerifiedIncident)
      → Triage (quy tắc + điểm đa tiêu chí + sàn P1 + ngưỡng từ chối → TriageDecision)
      → [interrupt()] Bàn trực xã duyệt / sửa
      → Dispatch (solver VROOM quyết định, LLM chỉ diễn giải → DispatchPlan ở trạng thái DE_XUAT)
      → [interrupt()] người chỉ huy duyệt từng lệnh
  → Thẻ nhiệm vụ / phản hồi người dân / sitrep + CAP 1.2 XML
  → Nhật ký quyết định chỉ ghi thêm (băm nối chuỗi)
```

## 4. Bất biến không được phá

1. **Không đầu ra LLM nào rời hệ thống hoặc ghi vào CSDL khi chưa qua schema Pydantic và validator ngữ nghĩa.** Đầu ra không hợp lệ thì thử lại có giới hạn, sau đó chuyển sang hàng "Cần người xem".
2. **LLM không quyết định ưu tiên cuối cùng hay phân công.** Ưu tiên do quy tắc và công thức đa tiêu chí quyết; phân công do solver. LLM chỉ trích xuất, phân xử ca biên và viết lý do có trích bằng chứng.
3. **Mọi tác dụng phụ ra bên ngoài** (gửi tin, giao nhiệm vụ, xuất báo cáo) phải đặt **sau** `interrupt()` hoặc dùng mẫu tin đã duyệt sẵn, và phải đi qua policy-as-code.
4. **Chỉ con người được hạ mức P1.** Mọi lần ghi đè đều ghi vào nhật ký.
5. **Không bỏ qua máy trạng thái.** Không gọi thẳng một bước khi chưa qua supervisor.
6. **Không gửi PII thật** (số điện thoại, tên, địa chỉ của người dân) **ra API nước ngoài.** Phải tách hoặc che PII trước khi gọi LLM đám mây. Dữ liệu demo là dữ liệu tổng hợp.
7. **Demo phải chạy OFFLINE**, không cần mạng hội trường. Mọi kết quả lưu sẵn phải có nhãn `cached` hoặc `live` hiển thị trên giao diện.
8. **Không trình bày mục tiêu như kết quả.** Con số chưa đo thì gắn nhãn `[Mục tiêu]`.

## 5. Chính sách giấy phép

- **Trong `backend/` và `web/`:** không thêm phụ thuộc AGPL, GPL, SSPL, Elastic hoặc phi thương mại (NC). CI chặn tự động bằng `tools/check_licenses.py` (ADR-0007). Ví dụ cụ thể:
  - Dùng phobert-base hoặc phobert-large (MIT), không dùng phobert-base-v2 (AGPL).
  - Không dùng Ultralytics YOLO (AGPL), OpenRouteService (GPL-3.0) hay Ushahidi (AGPL).
  - Không dùng Redis 8 (có AGPL) hay Arize Phoenix (Elastic License 2.0).
- **Dữ liệu CC BY-NC-SA** (CrisisMMD, HumAID, CrisisBench, MEDIC) chỉ được nằm trong `eval/`, không đưa vào sản phẩm.
- Khi thêm một phụ thuộc mới, ghi tên, giấy phép và lý do vào phần "Phụ thuộc" của `docs/KHAI-BAO-SU-DUNG-AI.md`. Bảng danh sách không dùng nằm ở mục 7.5 của bản mô tả.

## 6. Stack đã chọn cho MVP 12/12 (mục 7 của bản mô tả)

| Lớp | Công cụ |
|---|---|
| Điều phối | LangGraph 1.3 (`StateGraph`, `interrupt()`, checkpointer SQLite, sau đó Postgres) |
| Schema | Pydantic v2 |
| Backend | Python 3.12, FastAPI, SSE |
| Cơ sở dữ liệu | Postgres + PostGIS + pgvector; SQLite chấp nhận được cho bản demo nhanh |
| Frontend | Next.js + shadcn/ui |
| Bản đồ | MapLibre GL + PMTiles cục bộ |
| Địa chỉ | `vietnamadminunits` (MIT) + `thanglequoc/vietnamese-provinces-database` (MIT) |
| Bản đồ trực tuyến (tùy chọn) | Goong REST API V2 sau cổng `geo/`: thôn/xóm, địa giới cũ → mới, ma trận ô tô cho đội đường bộ. Chỉ khi `CUUNAN_MODE=ONLINE` và đã bật; mặc định tắt. Là dịch vụ, không thêm thư viện, gọi bằng `httpx` (ADR-0009) |
| Định tuyến | VROOM (pyvroom) trên ma trận OSRM tính sẵn; Valhalla `exclude_polygons` để dành cho Chung kết |
| LLM offline | Ollama `gemma4:e4b` (máy dev hiện dùng `qwen3:1.7b`, đổi bằng `CUUNAN_OLLAMA_MODEL`) |
| LLM online | Mô hình nhỏ chạy trước, khoảng 15% ca khó chuyển lên mô hình lớn |
| Nhúng | bge-m3 |
| Giọng nói (Chung kết) | faster-whisper (whisper-large-v3-turbo) hoặc PhoWhisper |
| Kiểm thử | pytest + promptfoo (khoảng 20 ca từ ngày đầu) + Playwright |
| Truy vết | Langfuse |

## 7. Thư mục

```
backend/                  Python 3.12, quản lý bằng uv (pyproject.toml, uv.lock)
  src/cuunan/
    domain/               enum, model Pydantic, máy trạng thái 16 trạng thái (bất biến I1–I7)
    nlp/                  chuẩn hóa tiếng Việt, bỏ dấu, teencode, che PII
    extraction/           trích xuất: quy tắc (luôn có) + LLM theo schema (Ollama / đám mây) + bộ đệm
    geo/                  giải địa chỉ cũ → mới (vietnamadminunits + gazetteer), Plus Code, tọa độ
      online/             máy khách Goong REST V2 (tùy chọn); lỗi và log không bao giờ chứa khóa
      service.py          GeoService: danh bạ cục bộ + bộ đệm + Goong sau cổng chế độ, hạn mức, ngắt mạch, POL-007
      cache.py            bộ đệm kết quả lúc chạy (backend/.state/geo_cache.json, không commit)
      matrix.py           ma trận thời gian di chuyển: đường chim bay (mặc định) hoặc Goong cho đội đường bộ
    fusion/               gộp trùng minh bạch (khóa hộ, khoảng cách, thời gian, văn bản)
    triage/               luật tính mạng (sàn P1) + điểm đa tiêu chí + từ chối → người duyệt
    dispatch/             đề xuất phân công bằng VROOM (pyvroom); fallback tham lam
    policy/               policy-as-code POL-001…011, POL-013 và POL-024 (rules/ + engine.py; sổ mã luật ở docs/POLICY.md)
    modes/                chế độ vận hành lúc chạy (ModeState, ModeService đổi chế độ qua POL-013)
    ledger/               nhật ký quyết định chuỗi băm SHA-256
    graph/                3 đồ thị LangGraph: tiếp nhận, duyệt, điều động (interrupt())
    service/              CommandCenter: điều phối các bước, nạp đội và vùng ngập
    store/                kho trong bộ nhớ (GĐ0); Postgres ở GĐ1 theo infra/db/schema.sql
    comms/, reports/      mẫu tin đã duyệt cho người dân; sitrep + CAP 1.2
    api/                  FastAPI + SSE (cuunan-api)
    replay/               trình phát lại kịch bản và đo chỉ số (cuunan-replay)
  tests/                  pytest; tests/policy/ cho từng luật
  env.example             mẫu biến môi trường CUUNAN_*
web/                      Next.js + shadcn/ui + MapLibre (bàn trực xã)
data/                     kịch bản tổng hợp (scenarios/S1-…), dữ liệu tham chiếu (reference/), script sinh (tools/)
eval/                     promptfoo: provider.py, grade.py, cases/ (dùng chung với pytest)
infra/                    docker-compose (profile web, ollama, pilot), schema Postgres/PostGIS/pgvector
tools/                    script tiện ích của repo (check_licenses.py)
docs/                     FEATURES.md, adr/, kien-truc/, POLICY.md, khai báo AI, thể lệ
.specify/                 Spec Kit: hiến pháp dự án, mẫu; specs/NNN-…/ sinh ra khi chạy /speckit-specify
.github/                  CI, mẫu issue/PR, CODEOWNERS, Dependabot
reports/, research_notes/ bản mô tả dự án và nghiên cứu (chỉ đọc, sửa có chủ đích)
```

## 8. Lệnh

Backend (chạy trong `backend/`):

```bash
uv sync                                   # cài phụ thuộc (thêm --extra cloud nếu dùng LLM đám mây)
uv run pytest -q                          # toàn bộ kiểm thử, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # kiểu, phải 0 lỗi
uv run cuunan-replay --json               # phát lại S1, in chỉ số (chỉ quy tắc, không LLM)
uv run cuunan-replay --provider ollama    # phát lại với LLM cục bộ
uv run cuunan-api                         # API ở http://127.0.0.1:8000 (/docs, /health)
uv run cuunan-geo-check                   # kiểm khóa Goong bằng 2 lượt gọi thật (--matrix: 3); không in khóa
```

Web (chạy trong `web/`, cần API đang chạy):

```bash
pnpm install && pnpm dev                  # http://localhost:3000
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e                             # Playwright
pnpm gen:api                              # sinh lại kiểu TypeScript từ OpenAPI của backend
```

Toàn repo (chạy ở gốc):

```bash
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml
python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
python tools/check_specs.py                # kiểm cấu trúc specs/ (docs/FEATURES.md mục 5); thư mục nháp (chỉ có spec.md) chỉ báo lỗi ở luật cứng, còn lại là cảnh báo
python tools/check_specs.py --strict       # kiểm mọi thư mục như gói đầy đủ (spec, plan, tasks): mọi luật là lỗi
docker compose -f infra/docker-compose.yml --profile web up --build
pre-commit run --all-files                # gitleaks + ruff
```

Trên Windows, đặt `PYTHONIOENCODING=utf-8` khi chạy script in tiếng Việt. Trên Linux/macOS, `PROMPTFOO_PYTHON` là `backend/.venv/bin/python`.

## 9. Quy ước

- **Ngôn ngữ:**
  - Giao diện và tài liệu viết bằng tiếng Việt có dấu.
  - Mã, tên biến và commit message viết bằng tiếng Anh.
  - Trạng thái nghiệp vụ có thể giữ mã tiếng Việt không dấu, ví dụ `DE_XUAT`, `DA_DUYET`.
- **Không đụng** `.env*`, khóa bí mật hay các file PII bị `.gitignore` loại trừ (`metadata.txt`, email gốc của BTC, email nội bộ).
- **Commit nhỏ, thường xuyên.** Lịch sử Git là bằng chứng tính nguyên gốc. Không squash toàn bộ lịch sử.
- **Định nghĩa hoàn thành một tính năng:**
  - có schema;
  - có kiểm thử pytest;
  - có ít nhất một ca promptfoo nếu tính năng dùng LLM;
  - có ghi nhật ký quyết định nếu tính năng ra quyết định;
  - chạy được ở chế độ OFFLINE;
  - đã cập nhật `docs/KHAI-BAO-SU-DUNG-AI.md`.

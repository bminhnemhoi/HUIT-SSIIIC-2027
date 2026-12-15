# Khai báo sử dụng công cụ AI và phụ thuộc

Thể lệ HUIT SSIIC 2026 (Điều 2.4) yêu cầu tuân thủ quy định về **tỷ lệ trùng lặp** và **việc sử dụng công cụ AI hỗ trợ**. BTC cũng có quyền kiểm tra mã nguồn và dữ liệu (Điều 6). File này ghi lại trung thực việc dùng AI để đội trả lời được ngay khi được hỏi.

**Cách ghi:** mỗi lần dùng AI đáng kể thì thêm một dòng vào bảng phù hợp. Đáng kể nghĩa là AI sinh mã, nội dung, dữ liệu hoặc nghiên cứu.

## 1. Nghiên cứu và tài liệu

| Ngày | Công cụ AI | Việc AI làm | Đầu ra | Người rà soát | Ghi chú |
|---|---|---|---|---|---|
| 08/12/2026 | Trợ lý AI (agent) | Trích xuất 3 PDF thể lệ/thông báo, tóm tắt, crawl web công khai | `docs/HUIT-SSIIC-2026/*` | Hiếu | Nội dung quy định lấy nguyên văn từ thể lệ Final |
| 09/12/2026 | Claude Code (Opus 5.5, Fable 5.2) với 6 agent nghiên cứu song song | Khảo sát Aegis gốc và các dự án thi; bối cảnh Việt Nam; sản phẩm quốc tế; mã nguồn mở; paper; dữ liệu, API và chi phí | `research_notes/Nâng cấp Aegis cho SSIIC 2026/01–06` | *(điền tên)* | Mỗi dữ kiện có URL. Nhãn [S] hoặc snippet nghĩa là chưa mở trang gốc |
| 09/12/2026 | Claude Code (Opus 5.5) | Tổng hợp bản mô tả dự án từ 6 ghi chú | `reports/Nâng cấp Aegis cho SSIIC 2026.md` | *(điền tên)* | Phải kiểm 20 mục ở mục 14.2 trước khi đưa lên slide |
| 09/12/2026 | Claude Code (Opus 5.5) | Tạo bộ khung làm việc cho AI coding agent: `AGENTS.md`, `CLAUDE.md`, hook, skill, cấu hình pre-commit | `.claude/`, `AGENTS.md`, `CLAUDE.md`, `.pre-commit-config.yaml` | *(điền tên)* | Hook đã được kiểm thử |
| 09/12/2026 | Claude Code (Opus 5.5) | Khởi tạo GitHub Spec Kit v1.4.9; soạn hiến pháp dự án, danh mục tính năng F01–F37 để chia spec, 8 ADR và tổng quan kiến trúc, rút từ đề án và bản mô tả | `.specify/`, `.claude/skills/speckit-*`, `docs/FEATURES.md`, `docs/adr/`, `docs/kien-truc/README.md` | *(điền tên)* | Sơ đồ Mermaid đã kiểm bằng mermaid-cli; con số chưa đo gắn nhãn [Mục tiêu]; trưởng nhóm duyệt từng spec trước khi giao việc |
| 15/12/2026 | Claude Code (agent deepseek-v4.1-flash) | Đánh dấu việc đã xong của F12, F13 kèm bằng chứng; ghi hợp đồng API, AC-F13-29 và FR-026 cho nút bật/tắt đánh giá độc lập (F13 T056) | `specs/012-operator-console/{tasks.md,quickstart.md}`, `specs/013-human-review-override/{tasks.md,spec.md,contracts/human-review-api.md}` | *(điền tên)* | Chỉ sửa spec; bằng chứng lấy từ lần chạy của người điều phối ngày 15/12/2026 và lần chạy lại của người rà |
| 15/12/2026 | Claude Code (agent deepseek-v4.1-flash) | Đánh dấu F12 T016, T019, T021, T023, T055 kèm bằng chứng; chạy lại quickstart.md bước 5 bằng script Playwright với máy chủ thật (3 lượt, 0,5–0,8 giây) | `specs/012-operator-console/{tasks.md,spec.md}` | Chỉ sửa spec và tài liệu, không sửa mã | *(điền tên)* | `python tools/check_specs.py` 0 lỗi; script Playwright đo nối lại 3 lượt; 221 ca kiểm thử script của web xanh |
| 15/12/2026 | Claude (điều phối) + DeepSeek V4.1 Flash qua deeprelay (worker) | Đánh dấu việc F12, F13 kèm bằng chứng; chuyển T049–T052 sang lệnh chuyển giao của F14; chạy `pytest -q tests/test_dispatch_handover.py` (9 ca) và quickstart F13 bước 1–4 trên mã PR #109; khai báo AI cho F12, F13 | `specs/012-operator-console/{tasks.md,spec.md}`, `specs/013-human-review-override/{tasks.md,spec.md,quickstart.md}`, `docs/KHAI-BAO-SU-DUNG-AI.md` | Chỉ sửa spec và tài liệu, không sửa mã | Tiến (giao quyền cho Claude rà) | `tools/check_specs.py --strict` 0 lỗi; F14 handover 9/9 ca xanh; quickstart F13 bước 1–4 đạt |

## 2. Mã nguồn

| Ngày | Công cụ AI | Phần mã (đường dẫn) | Mức độ (gợi ý / viết nháp / viết chính) | Người rà soát | Kiểm thử đi kèm |
|---|---|---|---|---|---|
| 09–10/12/2026 | Claude Code (Opus 5.5) | `backend/`: domain, máy trạng thái, trích xuất quy tắc + LLM, giải địa chỉ, gộp trùng, xếp mức, VROOM, policy, ledger, LangGraph, FastAPI, trình phát lại | Viết chính, theo đề án và tra tài liệu hiện hành | *(điền tên)* | 227 ca pytest (gồm thanh an toàn trên S1 và 21 ca eval), pyright 0 lỗi |
| 10/12/2026 | Claude Code (Opus 5.5, agent riêng) | `web/`: bàn trực xã, duyệt điều động, hiện trường, báo cáo, phát lại, cổng gửi yêu cầu; bản đồ ngoại tuyến | Viết chính, hướng thiết kế suy ra từ đề án | *(điền tên)* | `pnpm lint`, `pnpm typecheck`, `pnpm build`, 2 ca Playwright (thất bại nếu trang gọi ra ngoài máy) |
| 10/12/2026 | Claude Code (Opus 5.5) | `infra/` (schema Postgres/PostGIS/pgvector, Docker, compose), `.github/` (CI, mẫu), `tools/check_licenses.py`, `eval/` | Viết chính | *(điền tên)* | `test_schema_sql.py` (cú pháp qua pglast, đồng bộ enum), `test_check_licenses.py`, `test_eval_cases.py`. Schema **chưa chạy thử** trên Postgres thật |
| 10/12/2026 | Claude Code (Opus 5.5) | `tools/check_specs.py` (bộ kiểm cấu trúc spec), `.specify/templates/overrides/` (mẫu spec, plan, tasks, checklist tiếng Việt), quy ước chia spec ở `docs/FEATURES.md` mục 5, bước CI "Kiểm tra cấu trúc spec" | Viết chính | *(điền tên)* | `backend/tests/test_check_specs.py` (spec hợp lệ thì qua, mỗi mã luật có ít nhất một ca hỏng; hai giai đoạn "nháp"/"đầy đủ" và cờ `--strict`); actionlint cho CI; đã chạy thử script Spec Kit trên bản sao để xác nhận mẫu ghi đè được dùng; chạy linter trên nhánh của PR #7–#12: 0 lỗi ở chế độ mặc định |
| 14/12/2026 | Claude Code (DeepSeek V4.1 Flash, worker Orca) | `specs/012-operator-console/`: sửa T032, AC-F12-12, FR-010 theo quyết định bản đồ mở cả nước của Lâm Tiến | Hỗ trợ | *(điền tên)* | `tools/check_specs.py` |
| 15/12/2026 | Claude (điều phối) + DeepSeek V4.1 Flash qua deeprelay (worker) | Khai báo F12 GĐ0 do worker viết (PR #49, #109, #112, chưa gộp): luồng sự kiện, /health, chi tiết sự vụ đã che, bàn trực ba vùng, bản đồ ngoại tuyến, nhãn quá hạn | `backend/src/cuunan/api/main.py` (luồng sự kiện, /health, chi tiết), `backend/src/cuunan/service/views.py`, `web/src/components/console/` (desk-view, queue, incident-detail), `web/src/components/map/incident-map.tsx`, `web/src/lib/events.tsx`, `web/src/lib/overdue.ts` | Viết chính | Tiến (giao quyền cho Claude rà) | `backend/tests/test_operator_console.py`; `web/e2e/smoke.spec.ts`; `web/e2e/operator-console.spec.ts`; `web/test/overdue.test.mjs` |
| 15/12/2026 | Claude (điều phối) + DeepSeek V4.1 Flash qua deeprelay (worker) | Khai báo F12 GĐ1 do worker viết (PR #109, #112, chưa gộp): mã phiên máy chủ và sự kiện chào, sắp hàng đợi ngay khi nhận sự kiện, danh mục xã, gom cụm và vòng bất định theo `uncertainty_m` | `backend/src/cuunan/store/memory.py` (mã phiên, sự kiện chào), `backend/src/cuunan/api/main.py` (danh mục xã), `web/src/lib/live-stream.ts`, `web/src/lib/api/incident-cache.ts`, `web/src/components/map/incident-layers.ts`, `web/src/components/map/geo.ts` | Viết chính | Tiến (giao quyền cho Claude rà) | `backend/tests/test_operator_console_gd1.py`; `web/e2e/operator-console-mock.spec.ts`; `web/test/stream.test.mjs`; `web/test/map-clusters.test.mjs` |
| 15/12/2026 | Claude (điều phối) + DeepSeek V4.1 Flash qua deeprelay (worker) | Khai báo F13 GĐ0 do worker viết (PR #49, #109, chưa gộp): lý do bắt buộc khi hạ P1, duyệt và bác bỏ, giữ mức của người, gọi lại và ghim vị trí, thẻ thao tác theo vai trò | `backend/src/cuunan/service/center.py`, `backend/src/cuunan/auth/permissions.py`, `web/src/components/console/incident-actions.tsx` | Viết chính | Tiến (giao quyền cho Claude rà) | `backend/tests/test_human_review.py`; `backend/tests/test_api.py`; `web/e2e/human-review.spec.ts` |
| 15/12/2026 | Claude (điều phối) + DeepSeek V4.1 Flash qua deeprelay (worker) | Khai báo F13 GĐ1 phần đã có do worker viết (PR #109, chưa gộp): đánh giá độc lập và công tắc bật tắt, nút dừng tự động hóa, sửa trường, lối ra `ESCALATED`, nhãn vận hành; tách và gộp thuộc F09, chưa làm | `backend/src/cuunan/service/blind.py`, `backend/src/cuunan/api/routes_blind.py`, `backend/src/cuunan/service/automation.py`, `backend/src/cuunan/service/center.py`, `backend/src/cuunan/replay/labels.py` | Viết chính | Tiến (giao quyền cho Claude rà) | `backend/tests/test_human_review.py`; `backend/tests/test_blind_switch.py` |

## 3. Dữ liệu

| Ngày | Công cụ AI | Kịch bản / tập dữ liệu | Dữ liệu là tổng hợp? | Ai gán hoặc rà nhãn | Ghi chú |
|---|---|---|---|---|---|
| 09/12/2026 | Claude Code (Opus 5.5) | `data/scenarios/S1-dong-dak-lak-2025-11/`: 77 tin, 52 sự vụ; `data/reference/` (8 đội, 10 vùng ngập, 77 bí danh địa danh) | Có. Mẫu hình từ báo chí, nguồn ghi ở `datasheet.md`; SĐT dạng 0900000xxx | Nhãn do AI đề xuất, **chưa rà soát** (`CHUA_RA_SOAT`). Cần hai người rà độc lập | S1 đã dùng để chỉnh quy tắc nên không dùng để báo cáo số đo cuối; cần kịch bản S2 giữ riêng |
| 10/12/2026 | Claude Code (Opus 5.5) | `eval/cases/tiep-nhan.yaml`: 21 ca tiếp nhận | Có, viết riêng, không lấy từ S1 | Kỳ vọng do AI đề xuất; *(điền tên người rà)* | Mã xã kỳ vọng lấy từ `vietnamadminunits` 1.0.4 |

## 4. Phụ thuộc và giấy phép

Chính sách: không dùng phụ thuộc AGPL, GPL, SSPL, Elastic hay phi thương mại trong `backend/` và `web/` (xem `AGENTS.md` mục 5, ADR-0007). CI kiểm tự động bằng `tools/check_licenses.py`. Lần chạy 10/12/2026 với 64 gói Python của sản phẩm: 0 gói bị cấm, 2 gói cần xem vì dùng MPL-2.0 (certifi, tqdm). Cả hai là phụ thuộc gián tiếp, được dùng nguyên bản, không sửa.

| Phụ thuộc | Phiên bản | Giấy phép | Dùng ở đâu | Lý do chọn |
|---|---|---|---|---|
| GitHub Spec Kit (`specify-cli`) | 1.4.9 | MIT | Công cụ phát triển: `.specify/`, `.claude/skills/speckit-*`; không đi vào sản phẩm | Quy trình spec → plan → tasks có cổng kiểm tra hiến pháp |
| langgraph, langgraph-checkpoint-sqlite | 1.3.0, 3.1.3 | MIT | `backend/src/cuunan/graph/` | Đồ thị trạng thái tất định với `interrupt()` và checkpoint (ADR) |
| fastapi | 0.166.0 | MIT | `backend/src/cuunan/api/` | API có OpenAPI để web sinh kiểu tự động |
| uvicorn | 0.56.0 | BSD-3-Clause | Máy chủ ASGI | Đi kèm FastAPI |
| sse-starlette | 3.7.1 | BSD-3-Clause | Đẩy sự kiện thời gian thực cho bàn trực | SSE đơn giản hơn WebSocket, đi qua proxy dễ |
| pydantic, pydantic-settings | 2.14.4, 2.16.4 | MIT | Schema mọi dữ liệu, cấu hình `CUUNAN_*` | Bất biến 1: đầu ra LLM phải qua schema |
| httpx | 0.29.0 | BSD-3-Clause | Gọi Ollama | Có timeout, có client đồng bộ |
| vietnamadminunits | 1.0.4 | MIT | `backend/src/cuunan/geo/admin.py` | Đổi địa chỉ cũ (63 tỉnh) sang mới (34 tỉnh), mã xã, tâm xã |
| pyvroom | 1.15.2 | BSD-2-Clause | `backend/src/cuunan/dispatch/solver.py` | Bộ giải định tuyến/phân công VROOM |
| anthropic (tùy chọn, `--extra cloud`) | 2.18.0 | MIT | `backend/src/cuunan/extraction/llm.py` | LLM đám mây cho chế độ ONLINE; văn bản đã che SĐT (POL-003) |
| pytest, pytest-cov, ruff, pyright, pyyaml | 9.2, 7.1, 0.17, 1.1.414, 6.0 | MIT | Chỉ phát triển (`dev`) | Kiểm thử, lint, kiểu, đọc ca eval |
| promptfoo (qua `npx`) | mới nhất | MIT | Chỉ đánh giá (`eval/`) | Chạy cùng bộ ca với nhiều nhà cung cấp LLM |
| next, react, react-dom | 16.5.1, 19.3.1 | MIT | `web/` | Khung giao diện, build `standalone` cho Docker |
| tailwindcss, tw-animate-css, shadcn, radix-ui, cn | 4.3, 1.4, 4.24, 1.8, 0.5 | MIT | `web/` | Thành phần giao diện truy cập được |
| class-variance-authority | 0.7 | Apache-2.0 | `web/` | Biến thể thành phần |
| lucide-react | 1.89 | ISC | `web/` | Biểu tượng |
| sonner | 2.0 | MIT | `web/` | Thông báo |
| @tanstack/react-query | 5.108 | MIT | `web/` | Truy vấn, bộ đệm, làm mới theo SSE |
| maplibre-gl | 6.21 | BSD-3-Clause | `web/` | Bản đồ |
| pmtiles, @protomaps/basemaps | 4.5, 5.7 | BSD-3-Clause | `web/` | Nền bản đồ ngoại tuyến (dữ liệu © OpenStreetMap, ODbL, có ghi công trên bản đồ) |
| @fontsource/be-vietnam-pro | 5.3 | OFL-1.1 | `web/` | Phông tiếng Việt đóng gói cục bộ, không tải từ mạng |
| openapi-typescript, @playwright/test, typescript, eslint (dev) | 7.13, 1.65, 5.9, 10 | MIT / Apache-2.0 | Chỉ phát triển | Sinh kiểu từ OpenAPI, kiểm thử khói, kiểm tra mã |
| PostgreSQL 17, PostGIS 3.5, pgvector | ảnh Docker | PostgreSQL License, GPL-2.0 (PostGIS), PostgreSQL License | `infra/db/` (profile pilot), dịch vụ riêng | PostGIS chạy như một **dịch vụ tách biệt**, mã của đội không liên kết hay phân phối mã PostGIS; cần xác nhận lại trước khi phát hành |

## 5. Công trình tham khảo (không sao chép mã)

| Công trình | Quan hệ với dự án |
|---|---|
| Aegis: Autonomous Multi-Agent Crisis Command (Devpost, giải Nhì Gemini 3 Hackathon) | Nguồn cảm hứng ý tưởng ban đầu. **Không dùng** mã, giao diện, dữ liệu hay thuật ngữ riêng. Mã gốc không có giấy phép |
| S-AegisFortis (Phenikaa) | Dự án khác cùng lĩnh vực, chỉ dùng để so sánh |
| thongtincuuho.org, Cứu hộ miền Trung (2020) | Bài học về quy trình tình nguyện và các vấn đề còn hở |
| PetaBencana / CogniCity, SOCDA, Spectee | Mẫu hình chatbot tiếp nhận có cấu trúc và cách xác minh |

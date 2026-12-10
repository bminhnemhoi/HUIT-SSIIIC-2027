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
| 10/12/2026 | Claude Code (Sonnet 5.5) | Soạn nháp 5 spec (F03, F15, F17, F19, F26) bằng `/speckit-specify`; đọc mã trên `feat/khung-du-an` (`f79e2cc`), chạy lại kiểm thử và gọi thử các điểm vào liên quan để viết phần "Hiện trạng"; chạy bộ kiểm tra riêng của đội (không tên công nghệ, thuật ngữ cấm, mục bắt buộc) | `specs/003-supervisor-graph/`, `specs/015-team-task-cards/`, `specs/017-sitrep-cap-export/`, `specs/019-operating-modes/`, `specs/026-auth-rbac/` (PR #7 đến #11) | *(chờ duyệt ở PR #7 đến #11)* | Chưa có plan, tasks hay mã; chỉ tiêu số gắn nhãn [Mục tiêu]; phần "Hiện trạng" cần người duyệt đối chiếu lại với mã |

## 2. Mã nguồn

| Ngày | Công cụ AI | Phần mã (đường dẫn) | Mức độ (gợi ý / viết nháp / viết chính) | Người rà soát | Kiểm thử đi kèm |
|---|---|---|---|---|---|
| 09–10/12/2026 | Claude Code (Opus 5.5) | `backend/`: domain, máy trạng thái, trích xuất quy tắc + LLM, giải địa chỉ, gộp trùng, xếp mức, VROOM, policy, ledger, LangGraph, FastAPI, trình phát lại | Viết chính, theo đề án và tra tài liệu hiện hành | *(điền tên)* | 227 ca pytest (gồm thanh an toàn trên S1 và 21 ca eval), pyright 0 lỗi |
| 10/12/2026 | Claude Code (Opus 5.5) | `backend/`: sửa các lỗi tìm được khi dò thử 139 tin gõ trực tiếp. Từ vựng quy tắc (đuối nước, người bị nước cuốn, nhà sập, nước tới ngực/cổ, bà bầu đau bụng, "85t", tiếng Anh), vế sau "nhưng" (`partly_safe`), lời kêu cứu tới người duyệt (`asks_for_help`, `R_KEU_CUU`), bỏ ký tự vô hình, tọa độ độ-phút-giây và dấu phẩy thập phân, gộp trùng (ô SĐT rác, khác xã, tin "cứu với", khác tên chủ hộ, tên đơn vị hành chính), lỗi 422 tiếng Việt; phương án không có lệnh `KHONG_CO_LENH` (hợp đồng C7) | Viết chính; mỗi lỗi có kiểm thử viết trước và đã thấy thất bại | *(điền tên)* | 528 ca pytest, pyright 0 lỗi; phát lại S1 OFFLINE: `p1_recall` 1,0, sổ nhật ký hợp lệ. Lời kêu cứu không rõ nguy hiểm đưa 2 tin S1 (S1-0041, S1-0075) sang người duyệt: `abstained_rate` 0,104 → 0,13, `urgency_accuracy` 0,532 → 0,519 (S1-0075 nhãn P3), nhật ký 565 → 567 dòng |
| 10/12/2026 | Claude Code (Opus 5.5) | `backend/`: sửa quy tắc sau vòng rà soát an toàn (commit `ba615f3`..`ba994d9`): tin "đã an toàn" mà vẫn nêu nguy hiểm tính mạng không còn tự về P3; nước sâu ("đầu gối", "cổ chân", "đầu ngõ" không phải nước tới cổ); đuối nước ("đuối nước" khác "dưới nước", bỏ gia súc chết đuối); "bị cuốn", "mất tích" phải có người; nhà sập đọc trên chữ có dấu (không nhầm "đổ bê tông", "sắp hết"); rơi xuống nước, bị cuốn trôi, bị đè, lời kêu cứu trơn; "cựu", "cửu", "cừu", "cưu" không phải "cứu"; ô SĐT dạng 0084... hay số nước ngoài; ca eval 44–71. Chặn mạng ở OFFLINE: tắt geocoder ArcGIS mà `vietnamadminunits` gọi khi xã cũ bị chia (`geo/admin.py`), tắt vết chạy LangSmith khi OFFLINE (`graph/pipelines.py`), bộ chặn kết nối ra ngoài máy cho cả phiên pytest (`tests/netguard.py`, `tests/test_offline_network.py`); bỏ ký tự vô hình trước khi che SĐT (cổng tiếp nhận, POL-003). Sau vòng rà soát chốt: bỏ cả ký tự máy bỏ qua khi hiển thị mà không thuộc Cf (U+FE0F, U+034F, ký tự lấp chỗ tiếng Hàn…), nhận U+2800 và U+20E3 (số gõ bằng emoji phím số) làm dấu ngăn trong SĐT; OFFLINE xóa biến vết chạy v1 `LANGCHAIN_TRACING`, `LANGCHAIN_HANDLER`; bộ chặn mạng thêm móc kiểm toán PEP 578 và vòng lặp asyncio Proactor, báo cả lần thử ngoài khoảng chạy của kiểm thử | Viết chính; có kiểm thử cho từng lỗi. Phần chặn mạng và ký tự vô hình (cả các sửa sau rà soát chốt): kiểm thử viết trước, đã thấy thất bại | *(điền tên)* | 710 ca pytest, tất cả chạy với bộ chặn mạng; ruff, pyright 0 lỗi. Phát lại S1 OFFLINE (`--provider none`): không chỉ số nào đổi so với lần tích hợp trước (`p1_recall` 1,0, `incident_p1_recall` 1,0, `abstained_rate` 0,143, `urgency_accuracy` 0,519, nhật ký 568 dòng). Lần gọi ArcGIS (`geocode.arcgis.com`) khi phát lại: 3 trước khi sửa, 0 sau khi sửa |
| 10/12/2026 | Claude Code (Opus 5.5, agent riêng) | `web/`: bàn trực xã, duyệt điều động, hiện trường, báo cáo, phát lại, cổng gửi yêu cầu; bản đồ ngoại tuyến | Viết chính, hướng thiết kế suy ra từ đề án | *(điền tên)* | `pnpm lint`, `pnpm typecheck`, `pnpm build`, 2 ca Playwright (thất bại nếu trang gọi ra ngoài máy) |
| 10/12/2026 | Claude Code (Opus 5.5) | `infra/` (schema Postgres/PostGIS/pgvector, Docker, compose), `.github/` (CI, mẫu), `tools/check_licenses.py`, `eval/` | Viết chính | *(điền tên)* | `test_schema_sql.py` (cú pháp qua pglast, đồng bộ enum), `test_check_licenses.py`, `test_eval_cases.py`. Schema **chưa chạy thử** trên Postgres thật |

## 3. Dữ liệu

| Ngày | Công cụ AI | Kịch bản / tập dữ liệu | Dữ liệu là tổng hợp? | Ai gán hoặc rà nhãn | Ghi chú |
|---|---|---|---|---|---|
| 09/12/2026 | Claude Code (Opus 5.5) | `data/scenarios/S1-dong-dak-lak-2025-11/`: 77 tin, 52 sự vụ; `data/reference/` (8 đội, 10 vùng ngập, 77 bí danh địa danh) | Có. Mẫu hình từ báo chí, nguồn ghi ở `datasheet.md`; SĐT dạng 0900000xxx | Nhãn do AI đề xuất, **chưa rà soát** (`CHUA_RA_SOAT`). Cần hai người rà độc lập | S1 đã dùng để chỉnh quy tắc nên không dùng để báo cáo số đo cuối; cần kịch bản S2 giữ riêng |
| 10/12/2026 | Claude Code (Opus 5.5) | `eval/cases/tiep-nhan.yaml`: 21 ca tiếp nhận | Có, viết riêng, không lấy từ S1 | Kỳ vọng do AI đề xuất; *(điền tên người rà)* | Mã xã kỳ vọng lấy từ `vietnamadminunits` 1.0.4 |
| 10/12/2026 | Claude Code (Opus 5.5) | `eval/cases/tiep-nhan.yaml`: thêm ca 22–43, lấy từ tin dò thử gõ trực tiếp | Có, viết riêng; SĐT dạng 0900000xxx | Kỳ vọng do AI đề xuất; *(điền tên người rà)* | Ca 41–43 là chốt chặn: tin đã an toàn thật, và "không gấp lắm" không phải lời kêu cứu |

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

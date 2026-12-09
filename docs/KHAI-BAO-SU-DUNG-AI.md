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
| 10/12/2026 | Claude Code (Opus 5.5) với agent nghiên cứu | Khảo sát Goong (REST API V2, giá, hạn mức, điều khoản), các lựa chọn khác (Vietmap, TrackAsia, Nominatim, Photon) và pháp lý (Luật 91/2025/QH15, NĐ 356/2025/NĐ-CP); gọi thử Goong REST V2 bằng khóa của đội để ghi lại dạng phản hồi và hạn mức; viết ADR và tài liệu cấu hình | `docs/adr/0009-cong-dich-vu-ban-do-goong-tuy-chon.md`; cập nhật `docs/POLICY.md`, `AGENTS.md`, `backend/README.md`, `backend/env.example`, `docs/FEATURES.md` | *(điền tên)* | Nguồn đọc ngày 10/12/2026, có URL. Văn bản luật đọc từ trang tổng hợp, chưa đối chiếu Công báo. Điểm chưa kiểm chứng được đánh dấu trong ADR |

## 2. Mã nguồn

| Ngày | Công cụ AI | Phần mã (đường dẫn) | Mức độ (gợi ý / viết nháp / viết chính) | Người rà soát | Kiểm thử đi kèm |
|---|---|---|---|---|---|
| 09–10/12/2026 | Claude Code (Opus 5.5) | `backend/`: domain, máy trạng thái, trích xuất quy tắc + LLM, giải địa chỉ, gộp trùng, xếp mức, VROOM, policy, ledger, LangGraph, FastAPI, trình phát lại | Viết chính, theo đề án và tra tài liệu hiện hành | *(điền tên)* | 227 ca pytest (gồm thanh an toàn trên S1 và 21 ca eval), pyright 0 lỗi |
| 10/12/2026 | Claude Code (Opus 5.5, agent riêng) | `web/`: bàn trực xã, duyệt điều động, hiện trường, báo cáo, phát lại, cổng gửi yêu cầu; bản đồ ngoại tuyến | Viết chính, hướng thiết kế suy ra từ đề án | *(điền tên)* | `pnpm lint`, `pnpm typecheck`, `pnpm build`, 2 ca Playwright (thất bại nếu trang gọi ra ngoài máy) |
| 10/12/2026 | Claude Code (Opus 5.5) | `infra/` (schema Postgres/PostGIS/pgvector, Docker, compose), `.github/` (CI, mẫu), `tools/check_licenses.py`, `eval/` | Viết chính | *(điền tên)* | `test_schema_sql.py` (cú pháp qua pglast, đồng bộ enum), `test_check_licenses.py`, `test_eval_cases.py`. Schema **chưa chạy thử** trên Postgres thật |
| 10/12/2026 | Claude Code (Opus 5.5) | Dịch vụ bản đồ trực tuyến tùy chọn: `backend/src/cuunan/geo/` (cổng `ports.py`, adapter `online/goong.py`, `cache.py`, `service.py`, `matrix.py`, lệnh `cli.py`), `policy/` (POL-007, `pii_patterns.py`), `api/` (`/api/geo/*`, ứng viên vị trí), `service/center.py`, `dispatch/solver.py` (cổng ma trận), `.gitleaks.toml` | Viết chính, theo tài liệu Goong REST V2 và dạng phản hồi đã đo | *(điền tên)* | 115 ca pytest mới (tổng 344), chạy với `httpx.MockTransport` và khóa giả, không gọi Goong thật; kế hoạch S1 với cấu hình mặc định giống hệt trước khi tách cổng ma trận; pyright 0 lỗi |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/` phần địa chỉ: chip “Địa chỉ” trên thanh trạng thái, ô địa chỉ có gợi ý ở cổng người dân (`address-combobox.tsx`), “Tìm vị trí chi tiết” trong tab Ghim vị trí (`location-finder.tsx`), nguồn thời gian di chuyển ở Điều động (`travel-source.ts`), kiểu API sinh lại | Viết chính, theo hợp đồng API của backend | *(điền tên)* | `pnpm lint`, `pnpm typecheck`, `pnpm build`, 4 ca Playwright với backend OFFLINE (chặn mọi yêu cầu ra ngoài máy); ảnh chụp 390×844 và 1440×900 đã xem lại, kể cả với máy chủ Goong giả cục bộ và khóa giả |
| 10/12/2026 | Claude Code (Opus 5.5) | Sửa theo phản biện bảo mật và đúng đắn của phần Goong: tách thẻ thôn/xóm không mang tên người (`geo/service.py`), POL-007 chặn cả họ tên đầy đủ và tọa độ gõ vào truy vấn (`policy/`), máy khách Goong chịu được phản hồi hỏng (`geo/online/goong.py`), giữ chỗ hạn mức nguyên tử và không dùng lại hạn mức của hôm qua, bộ đệm ghi ngoài khóa (`geo/cache.py`), gọi Goong trực tiếp cần danh tính người trực và `POST …/location-candidates` ghi tên người yêu cầu (`api/`, `web/`), `.gitleaks.toml` | Viết chính, theo từng phát hiện của vòng phản biện; tự kiểm lại từng phát hiện trước khi sửa | *(điền tên)* | Mỗi lỗi có ca pytest hồi quy (tổng 443 ca, chạy với `httpx.MockTransport` và khóa giả); chỉ số `cuunan-replay` S1 giống hệt bản trước; 4 ca Playwright với backend OFFLINE; gitleaks quét các commit mới không thấy rò rỉ |

## 3. Dữ liệu

| Ngày | Công cụ AI | Kịch bản / tập dữ liệu | Dữ liệu là tổng hợp? | Ai gán hoặc rà nhãn | Ghi chú |
|---|---|---|---|---|---|
| 09/12/2026 | Claude Code (Opus 5.5) | `data/scenarios/S1-dong-dak-lak-2025-11/`: 77 tin, 52 sự vụ; `data/reference/` (8 đội, 10 vùng ngập, 77 bí danh địa danh) | Có. Mẫu hình từ báo chí, nguồn ghi ở `datasheet.md`; SĐT dạng 0900000xxx | Nhãn do AI đề xuất, **chưa rà soát** (`CHUA_RA_SOAT`). Cần hai người rà độc lập | S1 đã dùng để chỉnh quy tắc nên không dùng để báo cáo số đo cuối; cần kịch bản S2 giữ riêng |
| 10/12/2026 | Claude Code (Opus 5.5) | `eval/cases/tiep-nhan.yaml`: 21 ca tiếp nhận | Có, viết riêng, không lấy từ S1 | Kỳ vọng do AI đề xuất; *(điền tên người rà)* | Mã xã kỳ vọng lấy từ `vietnamadminunits` 1.0.4 |
| 10/12/2026 | Claude Code (Opus 5.5) | `backend/tests/goong_fixtures.py`: phản hồi Goong REST V2 dựng tay cho kiểm thử | Có. Tên đơn vị hành chính công khai, mã địa điểm giả, khóa giả `test-goong-key-not-real-…`. Một tọa độ tâm xã Hòa Thịnh (12,968; 109,244) trùng với phản hồi mẫu đã đo | Không có nhãn | Kết quả Goong lúc chạy chỉ nằm trong `backend/.state/geo_cache.json` (bị `.gitignore` loại trừ, hạn 24 giờ). Không đưa dữ liệu Goong vào `data/` cho tới khi Goong đồng ý bằng văn bản (ADR-0009) |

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
| httpx | 0.29.0 | BSD-3-Clause | Gọi Ollama và Goong REST V2 | Có timeout, có client đồng bộ |
| Goong REST API V2 (dịch vụ trực tuyến, không phải thư viện) | V2, `rsapi.goong.io` | Dịch vụ thương mại của Công ty CP Công nghệ và Dịch vụ IMAP. Điều khoản công khai là EULA cho phần mềm dẫn đường, không có điều khoản cho API, bộ đệm hay dùng ngoại tuyến (đọc 10/12/2026) | `backend/src/cuunan/geo/online/goong.py`; chỉ khi `CUUNAN_GEO_PROVIDER=goong`, có khóa và `CUUNAN_MODE=ONLINE`; mặc định tắt | Thôn/xóm kèm địa giới cũ và mới, thời gian đi ô tô cho đội đường bộ. Không thêm gói Python hay npm. `tools/check_licenses.py` không kiểm được dịch vụ, nên điều khoản được duyệt tay ở ADR-0009. Phải hỏi Goong bằng văn bản trước khi tải trước dữ liệu và trước khi dùng dữ liệu thật |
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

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
| 10/12/2026 | Claude Code (Opus 5.5) | Viết runbook demo Vòng Loại: việc tối trước, lệnh khởi động bằng uv và pnpm, đường demo 2 phút, phương án điện thoại qua LAN, xử lý sự cố, giới hạn cần nói, dự phòng | `docs/HUIT-SSIIC-2026/08-runbook-demo.md` | *(điền tên)* | Bảng tin giám khảo được thử bằng bộ quy tắc trên hai nhánh ngày 10/12/2026. Đường demo **chưa được diễn tập bấm giờ**: đội điền bảng ở mục 4.4 |
| 10/12/2026 | Claude Code (Opus 5.5) | Soạn báo cáo ngắn và bộ hỏi–đáp vấn đáp Vòng Loại từ tài liệu trong repo và số đo tích hợp ngày 10/12; sửa báo cáo theo một lượt kiểm chứng dữ kiện đối chiếu mã và tài liệu; chép vào repo 5 ảnh màn hình do agent chụp bằng Playwright ngày 10/12 | `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md`, `docs/HUIT-SSIIC-2026/10-hoi-dap-van-dap.md`, `docs/HUIT-SSIIC-2026/hinh/` | *(điền tên)* | Số đo là số trong mẫu trên S1 (`CHUA_RA_SOAT`), không phải độ chính xác thực địa; ảnh chụp trước các sửa cuối ngày 10/12, cần chụp lại lúc chốt mã |

## 2. Mã nguồn

| Ngày | Công cụ AI | Phần mã (đường dẫn) | Mức độ (gợi ý / viết nháp / viết chính) | Người rà soát | Kiểm thử đi kèm |
|---|---|---|---|---|---|
| 09–10/12/2026 | Claude Code (Opus 5.5) | `backend/`: domain, máy trạng thái, trích xuất quy tắc + LLM, giải địa chỉ, gộp trùng, xếp mức, VROOM, policy, ledger, LangGraph, FastAPI, trình phát lại | Viết chính, theo đề án và tra tài liệu hiện hành | *(điền tên)* | 227 ca pytest (gồm thanh an toàn trên S1 và 21 ca eval), pyright 0 lỗi |
| 10/12/2026 | Claude Code (Opus 5.5, agent riêng) | `web/`: bàn trực xã, duyệt điều động, hiện trường, báo cáo, phát lại, cổng gửi yêu cầu; bản đồ ngoại tuyến | Viết chính, hướng thiết kế suy ra từ đề án | *(điền tên)* | `pnpm lint`, `pnpm typecheck`, `pnpm build`, 2 ca Playwright (thất bại nếu trang gọi ra ngoài máy) |
| 10/12/2026 | Claude Code (Opus 5.5) | `infra/` (schema Postgres/PostGIS/pgvector, Docker, compose), `.github/` (CI, mẫu), `tools/check_licenses.py`, `eval/` | Viết chính | *(điền tên)* | `test_schema_sql.py` (cú pháp qua pglast, đồng bộ enum), `test_check_licenses.py`, `test_eval_cases.py`. Schema **chưa chạy thử** trên Postgres thật |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/`: khóa bản đồ trong tỉnh Đắk Lắk (`maxBounds`, `minZoom`), tách kiểu nền ra `basemap.ts` (nhãn tiếng Việt, ghi công OSM/Protomaps), sửa `scripts/fetch-tiles.mjs` (cắt toàn tỉnh, tải phông/sprite dạng tar.gz), kiểm thử đơn vị `node --test` | Viết chính | *(điền tên)* | `pnpm test` (11 ca), `pnpm lint`, `pnpm typecheck`; đã chạy thật script tải nền và xem bản đồ bằng Chromium không mạng ngoài |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/src/components/map/`: gom cụm sự vụ trùng hoặc gần tọa độ (nguồn GeoJSON `cluster`, dấu nhóm vẽ bằng canvas có số đếm và màu mức cao nhất), danh sách sự vụ tại một điểm (`spot-list.tsx`), nhãn chữ “P1” và viền tối cho dấu, vòng chọn tách nguồn, gộp vòng bất định trùng tâm | Viết chính | *(điền tên)* | `pnpm test` (28 ca, trong đó 17 ca gom cụm chạy biểu thức bằng bộ đánh giá style-spec của MapLibre), `pnpm lint`, `pnpm typecheck`. đã dựng các lớp MapLibre bằng Chromium headless với 49 sự vụ tổng hợp trên 15 điểm (nhóm, ảnh nhóm, nhãn P1, bấm nhóm ra danh sách hay phóng to), phát hiện và sửa vòng chọn che nhãn P1. **Chưa chạy trong ứng dụng Next**: danh sách React và tiêu điểm bàn phím chưa xem bằng trình duyệt (máy ít RAM, không chạy máy chủ web) |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/`: phía giao diện của hợp đồng C2 (vòng sai số theo `location.uncertainty_m`, nhãn “Ngoài địa bàn — cần xác minh” theo `location.in_area`, đọc trường mới qua `src/lib/api/guards.ts`, giữ cách cũ khi backend chưa gửi); sửa câu “ma trận tính sẵn” ở màn Điều động thành cách tính thật (đường chim bay × 1,4, tốc độ giả định) | Viết chính | *(điền tên)* | `pnpm test` (45 ca, trong đó 17 ca mới; một ca đọc `solver.py` để câu chữ không lệch với backend), `pnpm lint`, `pnpm typecheck`. **Chưa xem bằng trình duyệt** và chưa chạy với backend có hợp đồng C2 (nhánh backend chưa xong lúc viết) |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/`: phía giao diện của hợp đồng C1 (luồng SSE nhận `stream.hello`/`stream.reset`, nối lại từ 0 khi backend khởi động lại, đọc lại mọi truy vấn sau khi mất luồng; `src/lib/stream.ts`, `src/lib/live-stream.ts`), C3 (tải CAP gửi kèm danh tính, chỉ người chỉ huy, có lý do hiện cạnh nút) và C4 (nút “Làm mới dữ liệu demo” ở Diễn tập); sửa cờ “P1 quá hạn chưa có đội” không bao giờ được gỡ (`src/lib/overdue.ts`); hộp thoại xác nhận Radix AlertDialog cho “Đã an toàn” và cho làm mới dữ liệu demo | Viết chính | *(điền tên)* | `pnpm test` (75 ca, trong đó 30 ca mới: con trỏ luồng, luồng với EventSource và đồng hồ giả, cờ quá hạn, lệnh CAP và làm mới với fetch giả), `pnpm lint`, `pnpm typecheck`. Đã chạy `src/lib/live-stream.ts` với EventSource thật của Node trên một backend SSE giả theo C1 (làm mới demo, khởi động lại hai kiểu, mạng chập): đạt cả 7 kiểm tra. **Chưa xem bằng trình duyệt** và chưa chạy với backend có C1, C3, C4 (nhánh backend chưa xong lúc viết) |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/`: phía giao diện của hợp đồng C7 (phương án không có lệnh `KHONG_CO_LENH` vào lịch sử thay vì danh sách chờ duyệt, nhãn trạng thái, danh sách sự vụ chưa có đội và lời cảnh báo P1, không có nút quyết; `src/lib/plans.ts`); chú giải bản đồ thu gọn được (nút “Chú giải” có `aria-expanded`, mặc định theo chiều cao khung bản đồ, nhớ lựa chọn trong phiên, luôn nằm trên dòng ghi công; `map-legend.tsx`, `legend-state.ts`); sửa nhãn tốc độ phát lại “lần thời gian thực”; cập nhật `web/README.md` và runbook | Viết chính | *(điền tên)* | `pnpm test` (116 ca, thêm `plans.test.mjs` và `map-legend.test.mjs`), `pnpm lint`, `pnpm typecheck`. **Chưa xem trên trình duyệt** và chưa chạy với backend có C7 |
| 10/12/2026 | Claude Code (Opus 5.5) | `infra/`, `backend/Dockerfile`, `web/Dockerfile`: compose không còn đòi `CUUNAN_DB_PASSWORD` khi không bật profile `pilot` (mật khẩu được kiểm bằng `infra/db/require-password.sh` lúc CSDL khởi động); thư mục bộ đệm LLM trong ảnh API thuộc người dùng `app`; dịch vụ web gắn nền bản đồ ngoại tuyến, chỉ đọc | Viết chính | *(điền tên)* | `backend/tests/test_infra.py` (11 ca, gồm chạy `sh` với script chặn và `docker compose config -q` với tệp môi trường rỗng cho 3 tổ hợp profile). **Chưa build hay chạy ảnh nào** vì Docker daemon không bật |
| 10/12/2026 | Claude Code (Opus 5.5) | `web/`: thứ tự phương án điều động khi trùng giờ lập sau phát lại (mới nhất trước; phương án không có lệnh mới nhất mở sẵn chi tiết và được nêu ở khối đầu màn; `src/lib/plans.ts`), lời báo “Đã phê duyệt N lệnh” không còn mất khi thẻ phương án bị gỡ trước lúc có phản hồi (báo theo `mutateAsync`), dòng bằng chứng ghi kênh và loại người báo bằng nhãn tiếng Việt thay cho mã (`src/lib/vocab.ts`); sau vòng rà soát chốt: nhật ký quyết định ghi tên kênh (nhận tin) và nhóm dễ tổn thương (lý do gộp tin) bằng nhãn, dòng bằng chứng gọi lại không có ghi chú không lặp lại nhãn kết quả của thẻ bên cạnh; cập nhật runbook (bảng tin giám khảo thử lại trên backend nhánh an toàn, kiểm tiến trình API không có kết nối ra ngoài máy, tên video dự phòng). Ngoài repo: script Playwright tự chụp 24 ảnh màn hình và quay video dự phòng `demo-du-phong-12-12.webm` theo đường demo, backend OFFLINE, chỉ bộ quy tắc | Viết chính | *(điền tên)* | `pnpm test` (142 ca, trong đó 18 ca mới, ca của vòng rà soát chốt viết trước và đã thấy thất bại; ca lời báo chạy `MutationObserver` thật của TanStack Query), `pnpm lint`, `pnpm typecheck`. Bảng tin giám khảo được chạy qua backend trong tiến trình (TestClient, OFFLINE, không mô hình), trên dữ liệu trống và sau khi phát hết S1. Lúc chụp và quay, trang không gửi yêu cầu nào ra ngoài máy. Ảnh và video có **trước** các sửa web ở dòng này, cần chụp lại lúc chốt mã; các sửa này **chưa xem trên trình duyệt** |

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
| go-pmtiles (CLI `pmtiles`) | 1.31.2 | BSD-3-Clause | Công cụ chạy tay `web/scripts/fetch-tiles.mjs`; cài ngoài repo, không đi vào sản phẩm | Cắt nền bản đồ theo khung tỉnh từ bản dựng Protomaps |
| Dữ liệu nền Protomaps Basemap (OSM), phông Noto Sans, sprite basemaps-assets | bản dựng 08/12/2026 | ODbL (dữ liệu OSM), OFL-1.1 (phông, kèm `fonts/OFL.txt`), MIT (sprite, từ tangrams/icons; văn bản giấy phép trong `web/scripts/licenses/`, được chép vào `basemaps-assets/sprites/LICENSE.md`) | `web/public/tiles/`, `web/public/basemaps-assets/` (tải về, không commit) | Bản đồ chạy offline; ghi công OSM hiện trên bản đồ |
| PostgreSQL 17, PostGIS 3.5, pgvector | ảnh Docker | PostgreSQL License, GPL-2.0 (PostGIS), PostgreSQL License | `infra/db/` (profile pilot), dịch vụ riêng | PostGIS chạy như một **dịch vụ tách biệt**, mã của đội không liên kết hay phân phối mã PostGIS; cần xác nhận lại trước khi phát hành |

## 5. Công trình tham khảo (không sao chép mã)

| Công trình | Quan hệ với dự án |
|---|---|
| Aegis: Autonomous Multi-Agent Crisis Command (Devpost, giải Nhì Gemini 3 Hackathon) | Nguồn cảm hứng ý tưởng ban đầu. **Không dùng** mã, giao diện, dữ liệu hay thuật ngữ riêng. Mã gốc không có giấy phép |
| S-AegisFortis (Phenikaa) | Dự án khác cùng lĩnh vực, chỉ dùng để so sánh |
| thongtincuuho.org, Cứu hộ miền Trung (2020) | Bài học về quy trình tình nguyện và các vấn đề còn hở |
| PetaBencana / CogniCity, SOCDA, Spectee | Mẫu hình chatbot tiếp nhận có cấu trúc và cách xác minh |

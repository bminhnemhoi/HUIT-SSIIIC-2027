# Hạ tầng

| File | Vai trò |
|---|---|
| `docker-compose.yml` | Chạy API, web (profile `web`), Ollama (profile `ollama`, ảnh ghim SHA-256). Không đòi biến bí mật nào |
| `docker-compose.pilot.yml` | Postgres thí điểm GĐ1 (profile `pilot`), tệp riêng vì đòi `CUUNAN_DB_PASSWORD` |
| `docker-compose.observability.yml` | Langfuse tự lưu trữ (profile `observability`), chạy riêng khỏi bàn trực |
| `offline/demo.env` | Cấu hình gói demo ngoại tuyến, không bí mật: OFFLINE, bộ quy tắc và người đọc thứ hai, không mô hình ngôn ngữ, `COMPOSE_PROFILES=web` |
| `../backend/Dockerfile` | Ảnh API: Python 3.12 + uv, chạy bằng người dùng không phải root, có healthcheck |
| `db/Dockerfile` | PostgreSQL 17 + pgvector (ảnh `pgvector/pgvector:pg17`) + PostGIS 3 từ kho PGDG |
| `db/require-password.sh` | Chặn CSDL thí điểm khởi động khi chưa đặt mật khẩu, rồi chuyển cho entrypoint gốc của postgres |
| `db/schema.sql` | Lược đồ CSDL giai đoạn thí điểm, khớp `backend/src/cuunan/domain/` |

## Chạy

```bash
# từ thư mục gốc repo
docker compose -f infra/docker-compose.yml up --build                  # chỉ API, cổng 127.0.0.1:8000
docker compose -f infra/docker-compose.yml --profile web up --build     # thêm bàn trực web, cổng 3000
docker compose --env-file infra/offline/demo.env -f infra/docker-compose.yml up -d     # gói demo: API + web, OFFLINE, không mô hình ngôn ngữ
docker compose -f infra/docker-compose.yml config -q                    # chỉ kiểm cú pháp, không cần Docker daemon
# CSDL thí điểm (GĐ1): đặt CUUNAN_DB_PASSWORD trong infra/.env trước, thiếu thì lệnh dừng và nêu tên biến
docker compose -f infra/docker-compose.yml -f infra/docker-compose.pilot.yml --profile pilot up -d db
```

**Bản demo 12/12 không dùng Docker** mà chạy bằng `uv` và `pnpm` theo `docs/HUIT-SSIIC-2026/08-runbook-demo.md`.

**Không dùng `docker compose down -v`, `docker volume rm` hay `docker system prune --volumes`.** Các lệnh này xóa vùng
lưu `api-state` (nhật ký quyết định, bộ đệm LLM), `ollama` (mô hình đã kéo) và `pgdata` (CSDL thí điểm). Dừng dịch
vụ thì dùng `docker compose ... down` (không `-v`); làm sạch dữ liệu demo giữa hai lượt thì bấm "Làm mới dữ liệu demo"
(`POST /api/demo/reset`): nhật ký cũ được cất nguyên vẹn, không bị xóa.

Máy mới chưa có `infra/.env` vẫn chạy được mọi lệnh trên, trừ lệnh có tệp thí điểm. `backend/tests/test_infra.py` và
`backend/tests/test_infra_config.py` chạy `config` với tệp môi trường rỗng (bỏ qua nếu máy không có `docker compose`) và
kiểm các điểm bên dưới: bộ đệm LLM, nền bản đồ cho web, mật khẩu CSDL thí điểm, ảnh ghim thẻ, cổng chỉ mở trên
127.0.0.1, `offline/demo.env` không bí mật. Các kiểm thử này chỉ đọc tệp, chạy `sh` và `docker compose config`; **chưa
build hay chạy ảnh nào** trên máy dựng khung vì Docker daemon không bật.

- **LLM cục bộ:** mặc định API gọi Ollama chạy trực tiếp trên máy demo (`host.docker.internal:11434`) để dùng GPU. Muốn chạy Ollama trong container thì thêm `--profile ollama` và đặt `CUUNAN_LLM_PROVIDER=ollama`, `CUUNAN_OLLAMA_URL=http://ollama:11434` (`offline/demo.env` đặt sẵn địa chỉ này, không bật mô hình). Ảnh `ollama/ollama` ghim SHA-256 của thẻ `0.40.21`. Khi đổi phiên bản, cập nhật mã băm, kéo lại mô hình và làm nóng lại bộ đệm.
- **Không có LLM** (`CUUNAN_LLM_PROVIDER=none`, mặc định): hệ thống dùng bộ trích xuất quy tắc. Mọi kết quả trên giao diện mang nhãn `rules`.
- **Đường đi của xe:** `CUUNAN_ROUTER=none` (mặc định, cả trong `offline/demo.env`) chưa tránh vùng ngập. `CUUNAN_ROUTER=local` tìm đường tránh vùng ngập ngay trong API trên `data/reference/road_graph/`, không thêm dịch vụ, tốn thêm khoảng 260 MB bộ nhớ (ADR-0010). Thiếu tệp mạng đường thì API vẫn chạy, ước lượng như cũ và nói rõ ở `GET /health` cùng nhãn của phương án.
- **Bộ đệm LLM trong ảnh API:** kết quả mới ghi vào `CUUNAN_LLM_CACHE_PATH=/state/cache/llm_cache.json`, nằm trong vùng lưu `api-state` nên còn sau khi tạo lại container. Bộ đệm đã làm nóng (`data/cache/llm_cache.json`) được chép vào ảnh lúc build và nạp làm **hạt chỉ đọc** từ `CUUNAN_LLM_CACHE_SEED_PATH=/data/cache/llm_cache.json`; `/data` thuộc root, không bao giờ bị ghi. Tệp bộ đệm hỏng hay mục sai lược đồ được coi là chưa có, kèm một cảnh báo; không ghi được bộ đệm thì tin vẫn được nhận (201) và kết quả dùng từ bộ nhớ.
- **Nền bản đồ cho web:** ảnh web không chứa nền bản đồ (`web/.dockerignore`). Dịch vụ `web` gắn `web/public/tiles` và `web/public/basemaps-assets` của máy chủ vào `/app/public/`, chỉ đọc. Tạo hai thư mục này trước bằng `node scripts/fetch-tiles.mjs --run --assets` (xem `web/README.md`); thiếu thì bản đồ dùng nền giấy có lưới. Thêm tệp khi dịch vụ đang chạy thì phải khởi động lại `web`. Kiểm: `GET http://127.0.0.1:3000/basemap-status` trả `{"tiles":true,"labels":true}`.
- **CSDL thí điểm:** nằm ở `docker-compose.pilot.yml`, cần đặt `CUUNAN_DB_PASSWORD` trong `infra/.env`. File này đã bị `.gitignore` chặn, không commit. Tệp thí điểm dùng `${CUUNAN_DB_PASSWORD:?…}`: chỉ lệnh có thêm tệp này mới đòi mật khẩu, và dừng với lời nhắc tiếng Việt nêu đúng tên biến. `docker-compose.yml` không được có biến bắt buộc nào, vì compose nội suy cả file trước khi lọc profile. `db/require-password.sh` kiểm lần nữa khi container khởi động. Bản demo 12/12 **không** cần CSDL vì chạy bộ nhớ trong (ADR-0005).

## Hồ sơ quan sát (GĐ1)

Tạo tệp môi trường cục bộ với các biến dưới đây và nạp bằng `--env-file`.
Lưu cả tệp môi trường và tệp định danh S3 ở ngoài repo.

| Biến | Giá trị cần đặt |
|---|---|
| `CUUNAN_OBS_DB_PASSWORD` | Mật khẩu ngẫu nhiên dạng hex để dùng trong URL PostgreSQL |
| `CUUNAN_OBS_CLICKHOUSE_PASSWORD`, `CUUNAN_OBS_VALKEY_PASSWORD` | Hai mật khẩu ngẫu nhiên riêng |
| `CUUNAN_OBS_AUTH_SECRET`, `CUUNAN_OBS_SALT` | Hai chuỗi ngẫu nhiên riêng |
| `CUUNAN_OBS_ENCRYPTION_KEY` | 32 byte ngẫu nhiên biểu diễn bằng 64 ký tự hex |
| `CUUNAN_OBS_S3_ACCESS_KEY`, `CUUNAN_OBS_S3_SECRET_KEY` | Thông tin xác thực riêng cho bucket truy vết |
| `CUUNAN_OBS_S3_CONFIG` | Đường dẫn tuyệt đối đến tệp JSON định danh SeaweedFS mà người dùng trong container đọc được |
| `CUUNAN_OBS_INIT_ORG_ID`, `CUUNAN_OBS_INIT_PROJECT_ID`, `CUUNAN_OBS_INIT_PUBLIC_KEY`, `CUUNAN_OBS_INIT_SECRET_KEY`, `CUUNAN_OBS_INIT_USER_EMAIL`, `CUUNAN_OBS_INIT_USER_PASSWORD` (tùy chọn, kèm `..._ORG_NAME`, `..._PROJECT_NAME`, `..._USER_NAME`) | Tạo sẵn tổ chức, dự án, cặp khóa truy vết và tài khoản quản trị ở lần chạy đầu. Khóa công khai bắt đầu bằng `pk-lf-`, khóa bí mật bằng `sk-lf-`. Để trống thì tạo khóa trong giao diện |

Tạo tệp JSON theo mẫu chính thức với cặp khóa S3 ở trên. Khởi động SeaweedFS trước,
rồi tạo bucket `langfuse` một lần qua AWS CLI đã được cấp cặp khóa đó.
[Cấu hình SeaweedFS trong Langfuse](https://langfuse.com/self-hosting/deployment/infrastructure/blobstorage#seaweedfs-example-configuration)

```bash
docker compose --env-file "$OBS_ENV_FILE" -f infra/docker-compose.observability.yml --profile observability up -d obs-seaweedfs
aws --endpoint-url http://127.0.0.1:8333 --region us-east-1 s3 mb s3://langfuse
docker compose --env-file "$OBS_ENV_FILE" -f infra/docker-compose.observability.yml --profile observability up -d
curl --fail http://127.0.0.1:3035/api/public/health
```

Mở `http://127.0.0.1:3035`. PostgreSQL, ClickHouse và Valkey chỉ phục vụ trong mạng Compose.
Nếu chưa đặt các biến `CUUNAN_OBS_INIT_*`, tạo dự án và khóa truy vết trong giao diện. Vết gửi đến `http://127.0.0.1:3035/api/public/otel/v1/traces`.
Phía API đặt `CUUNAN_TRACE_ENABLED=true`, `CUUNAN_TRACE_ENDPOINT` như trên và `CUUNAN_TRACE_HEADERS=Authorization=Basic <base64 của pk:sk>` trong `backend/.env`.
Không đặt dòng này vào tệp được commit.
[Tích hợp OTLP của Langfuse](https://langfuse.com/integrations/native/opentelemetry#opentelemetry-endpoint)

## CI và bước bắt buộc

`.github/required-checks.txt` liệt kê tên hiển thị của bảy job trong `.github/workflows/ci.yml` phải xanh trước khi gộp vào
`feat/khung-du-an` và `main` (F27 AC-F27-09). `.github/ruleset-bao-ve-nhanh.json` là quy tắc tương ứng để quản trị kho nhập vào
GitHub. `backend/tests/test_infra_config.py` kiểm hai tệp khớp nhau và khớp tên job. Hai tệp này không tự bật gì; cách nhập và
kiểm ở `specs/027-deploy-ci/quickstart.md` mục 6.

## Lược đồ CSDL

- Mỗi enum trong `schema.sql` được `backend/tests/test_schema_sql.py` đối chiếu với `domain/enums.py`. Đổi một bên mà quên bên kia thì kiểm thử báo lỗi.
- Các bất biến được giữ ở cả tầng CSDL, phòng thủ nhiều lớp:
  - **I1, chỉ người chỉ huy giao việc:** trigger `enforce_assignment_approved` chặn chuyển sang `ASSIGNED` khi chưa có phân công đã duyệt.
  - **I7, mỗi chuyển trạng thái một dòng nhật ký:** `audit_log` chỉ cho ghi thêm, có trigger chặn `UPDATE`, `DELETE`, `TRUNCATE` và kiểm nối chuỗi băm.
  - **Hệ thống chỉ được xếp P1 khi có quy tắc tính mạng:** ràng buộc `triage_system_p1_has_life_rule`.
- PII nằm trong schema `pii`. Chỉ vai trò `cuunan_pii` đọc được. Số điện thoại được mã hóa bằng `pgp_sym_encrypt`, khóa do ứng dụng giữ, và mỗi dòng có hạn xóa `purge_after` (Luật Bảo vệ dữ liệu cá nhân 91/2025).
- Cú pháp đã kiểm bằng `pglast` (bộ phân tích của PostgreSQL), cho kết quả 68 câu lệnh hợp lệ. **Chưa chạy thử trên Postgres thật** vì Docker Desktop chưa bật trên máy dựng khung.

## Giấy phép thành phần hạ tầng

| Thành phần | Giấy phép | Ghi chú |
|---|---|---|
| PostgreSQL | PostgreSQL License | |
| PostGIS | GPL-2.0-or-later | Dịch vụ CSDL tách rời, mã sản phẩm không liên kết vào. Xem ADR-0007 |
| pgvector | PostgreSQL License | |
| Ollama | MIT | |

Ảnh được ghim bằng SHA-256 trong Dockerfile và Compose. Giấy phép dưới đây áp dụng cho
thành phần chính. Các gói hệ điều hành có giấy phép đi kèm riêng trong ảnh.

| Ảnh | Giấy phép thành phần chính | Nguồn |
|---|---|---|
| `docker/dockerfile:1.7` và `docker/dockerfile:1` | Apache-2.0 | [BuildKit](https://github.com/moby/buildkit/blob/master/LICENSE) |
| `python:3.12-slim` | PSF-2.0 | [Python 3.12](https://docs.python.org/3.12/license.html) |
| `ghcr.io/astral-sh/uv:0.10` | MIT OR Apache-2.0 | [uv](https://github.com/astral-sh/uv#license) |
| `node:24-slim` | MIT | [Node.js](https://github.com/nodejs/node/blob/main/LICENSE) |
| `pgvector/pgvector:pg17` | PostgreSQL; PostGIS 3 cài thêm từ kho PGDG là GPL-2.0-or-later (dịch vụ CSDL riêng, không liên kết vào mã backend) | [PostgreSQL](https://www.postgresql.org/about/licence/), [pgvector](https://github.com/pgvector/pgvector/blob/master/LICENSE), [PostGIS](https://postgis.net/docs/manual-3.5/postgis_installation.html) |
| `ollama/ollama:0.40.21` | MIT | [Ollama](https://github.com/ollama/ollama/blob/main/LICENSE) |
| `langfuse/langfuse:4.97.0` | MIT cho lõi, giấy phép riêng cho Enterprise | [Langfuse 4.97.0](https://github.com/langfuse/langfuse/blob/v4.97.0/LICENSE) |
| `langfuse/langfuse-worker:4.97.0` | MIT cho lõi, giấy phép riêng cho Enterprise | [Langfuse 4.97.0](https://github.com/langfuse/langfuse/blob/v4.97.0/LICENSE) |
| `postgres:17` | PostgreSQL | [PostgreSQL](https://www.postgresql.org/about/licence/) |
| `clickhouse/clickhouse-server:26.3.62.3` | Apache-2.0 | [ClickHouse](https://github.com/ClickHouse/ClickHouse/blob/master/LICENSE) |
| `valkey/valkey:8.1.13` | BSD-3-Clause | [Valkey](https://github.com/valkey-io/valkey/blob/8.1.13/COPYING) |
| `chrislusf/seaweedfs:4.57` | Apache-2.0 | [SeaweedFS](https://github.com/seaweedfs/seaweedfs/blob/4.57/LICENSE) |

### Bảng duyệt (F27 T045)

Đánh giá ngày 31/12/2026 theo ADR-0007, đối chiếu tệp giấy phép ở kho gốc của từng thành phần. Vai A duyệt cả bảng ngày 02/01/2027.
Đổi phiên bản ảnh thì phải soát lại dòng đó. Đây không phải tư vấn pháp lý.

| Ảnh | Nhóm ADR-0007 | Dùng ở đâu | Điều cần biết | Duyệt |
|---|---|---|---|---|
| `docker/dockerfile:1.7` | Cho phép | Lúc dựng ảnh | Không nằm trong ảnh phát hành | Vai A, 02/01/2027 |
| `docker/dockerfile:1` | Cho phép | Lúc dựng ảnh | Không nằm trong ảnh phát hành | Vai A, 02/01/2027 |
| `python:3.12-slim` | Cho phép | Ảnh `api`, có trong gói USB | Nền Debian, xem lưu ý 1 | Vai A, 02/01/2027 |
| `ghcr.io/astral-sh/uv:0.10` | Cho phép | Chép `uv`, `uvx` vào ảnh `api` | Chọn nhánh MIT | Vai A, 02/01/2027 |
| `node:24-slim` | Cho phép | Ảnh `web`, có trong gói USB | Nền Debian, xem lưu ý 1 | Vai A, 02/01/2027 |
| `pgvector/pgvector:pg17` | Ngoại lệ GPL | Chỉ CSDL thí điểm, không có trong gói USB | PostGIS cài thêm là GPL-2.0-or-later, xem lưu ý 2 | Vai A, 02/01/2027 |
| `ollama/ollama:0.40.21` | Cho phép | Tùy chọn; gói Chung kết chỉ dùng bộ quy tắc nên không kèm | Dịch vụ riêng | Vai A, 02/01/2027 |
| `langfuse/langfuse:4.97.0` | Cần duyệt riêng | Chỉ hồ sơ quan sát, mặc định tắt, không có trong gói USB | Lõi MIT, các thư mục `ee/` theo giấy phép thương mại, xem lưu ý 3 | Vai A, 02/01/2027 |
| `langfuse/langfuse-worker:4.97.0` | Cần duyệt riêng | Như dòng trên | Như dòng trên | Vai A, 02/01/2027 |
| `postgres:17` | Cho phép | Chỉ hồ sơ quan sát | | Vai A, 02/01/2027 |
| `clickhouse/clickhouse-server:26.3.62.3` | Cho phép | Chỉ hồ sơ quan sát | | Vai A, 02/01/2027 |
| `valkey/valkey:8.1.13` | Cho phép | Chỉ hồ sơ quan sát | Thay Redis 8 (có AGPL) | Vai A, 02/01/2027 |
| `chrislusf/seaweedfs:4.57` | Cho phép | Chỉ hồ sơ quan sát | Thay MinIO (AGPL) | Vai A, 02/01/2027 |

Không thấy thành phần nhóm cấm nhúng vào mã sản phẩm. Trong ảnh `api` dựng ngày 30/12 không có PostGIS hay trình điều khiển
PostgreSQL. Ba điều Vai A đã quyết ngày 02/01/2027, theo đề xuất:

1. **Gói hệ điều hành trong ảnh `api` và `web`.** Tệp bản quyền của 77/87 gói (`api`) và 80/88 gói (`web`) có nhắc GPL, vì đó là
   nền Debian. Mã của đội không nhúng các gói này. Nhưng đưa gói USB cho người ngoài đội là phân phối lại chúng. Quyết định: chấp nhận
   cho máy của đội; trước khi giao ảnh cho đơn vị thí điểm thì kèm danh sách gói và nơi lấy mã nguồn.
2. **PostGIS.** Quyết định: giữ ngoại lệ đã ghi trong ADR-0007, vì PostGIS chạy nguyên bản trong dịch vụ CSDL riêng. Bản PostGIS không
   ghim: ảnh dựng ngày 30/12 có 3.7.1.
3. **Langfuse.** Quyết định: chấp nhận cho máy phát triển, không đặt khóa Enterprise (tệp Compose hiện không có biến này) và không đưa vào
   gói phát hành.

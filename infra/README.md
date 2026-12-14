# Hạ tầng

| File | Vai trò |
|---|---|
| `docker-compose.yml` | Chạy API, web (profile `web`), Ollama (profile `ollama`, ảnh ghim thẻ). Không đòi biến bí mật nào |
| `docker-compose.pilot.yml` | Postgres thí điểm GĐ1 (profile `pilot`), tệp riêng vì đòi `CUUNAN_DB_PASSWORD` |
| `offline/demo.env` | Cấu hình gói demo ngoại tuyến, không bí mật: OFFLINE, Ollama trong vùng chứa, `COMPOSE_PROFILES=web,ollama` |
| `../backend/Dockerfile` | Ảnh API: Python 3.12 + uv, chạy bằng người dùng không phải root, có healthcheck |
| `db/Dockerfile` | PostgreSQL 17 + pgvector (ảnh `pgvector/pgvector:pg17`) + PostGIS 3 từ kho PGDG |
| `db/require-password.sh` | Chặn CSDL thí điểm khởi động khi chưa đặt mật khẩu, rồi chuyển cho entrypoint gốc của postgres |
| `db/schema.sql` | Lược đồ CSDL giai đoạn thí điểm, khớp `backend/src/cuunan/domain/` |

## Chạy

```bash
# từ thư mục gốc repo
docker compose -f infra/docker-compose.yml up --build                  # chỉ API, cổng 127.0.0.1:8000
docker compose -f infra/docker-compose.yml --profile web up --build     # thêm bàn trực web, cổng 3000
docker compose --env-file infra/offline/demo.env -f infra/docker-compose.yml up -d     # gói demo: API + web + Ollama, OFFLINE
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

- **LLM cục bộ:** mặc định API gọi Ollama chạy trực tiếp trên máy demo (`host.docker.internal:11434`) để dùng GPU. Muốn chạy Ollama trong container thì thêm `--profile ollama` và đặt `CUUNAN_OLLAMA_URL=http://ollama:11434` (`offline/demo.env` đặt sẵn cả hai). Ảnh `ollama/ollama` ghim thẻ `0.40.21` theo bản Ollama đang cài trên máy dev; ảnh đó chưa được kéo thử, người dựng gói đối chiếu thẻ khi kéo. Đổi bản thì kéo lại mô hình và làm nóng lại bộ đệm.
- **Không có LLM** (`CUUNAN_LLM_PROVIDER=none`, mặc định): hệ thống dùng bộ trích xuất quy tắc. Mọi kết quả trên giao diện mang nhãn `rules`.
- **Bộ đệm LLM trong ảnh API:** kết quả mới ghi vào `CUUNAN_LLM_CACHE_PATH=/state/cache/llm_cache.json`, nằm trong vùng lưu `api-state` nên còn sau khi tạo lại container. Bộ đệm đã làm nóng (`data/cache/llm_cache.json`) được chép vào ảnh lúc build và nạp làm **hạt chỉ đọc** từ `CUUNAN_LLM_CACHE_SEED_PATH=/data/cache/llm_cache.json`; `/data` thuộc root, không bao giờ bị ghi. Tệp bộ đệm hỏng hay mục sai lược đồ được coi là chưa có, kèm một cảnh báo; không ghi được bộ đệm thì tin vẫn được nhận (201) và kết quả dùng từ bộ nhớ.
- **Nền bản đồ cho web:** ảnh web không chứa nền bản đồ (`web/.dockerignore`). Dịch vụ `web` gắn `web/public/tiles` và `web/public/basemaps-assets` của máy chủ vào `/app/public/`, chỉ đọc. Tạo hai thư mục này trước bằng `node scripts/fetch-tiles.mjs --run --assets` (xem `web/README.md`); thiếu thì bản đồ dùng nền giấy có lưới. Thêm tệp khi dịch vụ đang chạy thì phải khởi động lại `web`. Kiểm: `GET http://127.0.0.1:3000/basemap-status` trả `{"tiles":true,"labels":true}`.
- **CSDL thí điểm:** nằm ở `docker-compose.pilot.yml`, cần đặt `CUUNAN_DB_PASSWORD` trong `infra/.env`. File này đã bị `.gitignore` chặn, không commit. Tệp thí điểm dùng `${CUUNAN_DB_PASSWORD:?…}`: chỉ lệnh có thêm tệp này mới đòi mật khẩu, và dừng với lời nhắc tiếng Việt nêu đúng tên biến. `docker-compose.yml` không được có biến bắt buộc nào, vì compose nội suy cả file trước khi lọc profile. `db/require-password.sh` kiểm lần nữa khi container khởi động. Bản demo 12/12 **không** cần CSDL vì chạy bộ nhớ trong (ADR-0005).

## CI và bước bắt buộc

`.github/required-checks.txt` liệt kê tên hiển thị của bốn job trong `.github/workflows/ci.yml` phải xanh trước khi gộp vào
`feat/khung-du-an` (F27 AC-F27-09); `backend/tests/test_infra_config.py::test_required_checks_match_ci_jobs` kiểm danh sách
khớp tên job. Tệp này không tự bật gì: bảo vệ nhánh do quản trị kho cài. Kiểm bảo vệ đang bật:

```bash
gh api repos/bminhnemhoi/HUIT-SSIIIC-2027/branches/feat%2Fkhung-du-an/protection --jq '.required_status_checks.contexts'
```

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
| PostGIS | GPL-2.0 | Dịch vụ CSDL tách rời, mã sản phẩm không liên kết vào. Xem ADR-0007 |
| pgvector | PostgreSQL License | |
| Ollama | MIT | |

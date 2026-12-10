# Hạ tầng

| File | Vai trò |
|---|---|
| `docker-compose.yml` | Chạy API, web (profile `web`), Ollama (profile `ollama`), Postgres thí điểm (profile `pilot`) |
| `../backend/Dockerfile` | Ảnh API: Python 3.12 + uv, chạy bằng người dùng không phải root, có healthcheck |
| `db/Dockerfile` | PostgreSQL 17 + PostGIS 3.5 + pgvector |
| `db/require-password.sh` | Chặn CSDL thí điểm khởi động khi chưa đặt mật khẩu, rồi chuyển cho entrypoint gốc của postgres |
| `db/schema.sql` | Lược đồ CSDL giai đoạn thí điểm, khớp `backend/src/cuunan/domain/` |

## Chạy

```bash
# từ thư mục gốc repo
docker compose -f infra/docker-compose.yml up --build                  # chỉ API, cổng 127.0.0.1:8000
docker compose -f infra/docker-compose.yml --profile web up --build     # thêm bàn trực web, cổng 3000
docker compose -f infra/docker-compose.yml config -q                    # chỉ kiểm cú pháp, không cần Docker daemon
```

**Bản demo 12/12 không dùng Docker** mà chạy bằng `uv` và `pnpm` theo `docs/HUIT-SSIIC-2026/08-runbook-demo.md`.

Máy mới chưa có `infra/.env` vẫn chạy được mọi lệnh trên. `backend/tests/test_infra.py` chạy `config -q` với tệp
môi trường rỗng (bỏ qua nếu máy không có `docker compose`) và kiểm thêm ba điểm bên dưới: bộ đệm LLM, nền bản đồ
cho web và mật khẩu CSDL thí điểm. Các kiểm thử này chỉ đọc tệp, chạy `sh` và `docker compose config`; **chưa
build hay chạy ảnh nào** trên máy dựng khung vì Docker daemon không bật.

- **LLM cục bộ:** mặc định API gọi Ollama chạy trực tiếp trên máy demo (`host.docker.internal:11434`) để dùng GPU. Muốn chạy Ollama trong container thì thêm `--profile ollama` và đặt `CUUNAN_OLLAMA_URL=http://ollama:11434`.
- **Không có LLM** (`CUUNAN_LLM_PROVIDER=none`, mặc định): hệ thống dùng bộ trích xuất quy tắc. Mọi kết quả trên giao diện mang nhãn `rules`.
- **Bộ đệm LLM trong ảnh API:** `CUUNAN_LLM_CACHE_PATH=/data/cache/llm_cache.json`. Phần còn lại của `/data` thuộc root và chỉ đọc, riêng `/data/cache` thuộc người dùng `app`, nên lưu kết quả mô hình không lỗi quyền. Bộ đệm đã làm nóng (`data/cache/llm_cache.json`) được chép vào ảnh lúc build; kết quả mới ghi vào lớp container và mất khi tạo lại container.
- **Nền bản đồ cho web:** ảnh web không chứa nền bản đồ (`web/.dockerignore`). Dịch vụ `web` gắn `web/public/tiles` và `web/public/basemaps-assets` của máy chủ vào `/app/public/`, chỉ đọc. Tạo hai thư mục này trước bằng `node scripts/fetch-tiles.mjs --run --assets` (xem `web/README.md`); thiếu thì bản đồ dùng nền giấy có lưới. Thêm tệp khi dịch vụ đang chạy thì phải khởi động lại `web`. Kiểm: `GET http://127.0.0.1:3000/basemap-status` trả `{"tiles":true,"labels":true}`.
- **CSDL thí điểm:** cần đặt `CUUNAN_DB_PASSWORD` trong `infra/.env`. File này đã bị `.gitignore` chặn, không commit. Mật khẩu chỉ bị kiểm khi dịch vụ `db` thật sự khởi động (`db/require-password.sh`: thiếu thì dừng với thông báo tiếng Việt). Không dùng `${CUUNAN_DB_PASSWORD:?}` trong compose, vì compose nội suy cả file trước khi lọc profile, nên thiếu biến sẽ làm hỏng cả những lệnh không bật `pilot`. Bản demo 12/12 **không** cần CSDL vì chạy bộ nhớ trong (ADR-0005).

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

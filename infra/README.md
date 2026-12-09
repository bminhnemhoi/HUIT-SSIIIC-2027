# Hạ tầng

| File | Vai trò |
|---|---|
| `docker-compose.yml` | Chạy API, web (profile `web`), Ollama (profile `ollama`), Postgres thí điểm (profile `pilot`) |
| `../backend/Dockerfile` | Ảnh API: Python 3.12 + uv, chạy bằng người dùng không phải root, có healthcheck |
| `db/Dockerfile` | PostgreSQL 17 + PostGIS 3.5 + pgvector |
| `db/schema.sql` | Lược đồ CSDL giai đoạn thí điểm, khớp `backend/src/cuunan/domain/` |

## Chạy

```bash
# từ thư mục gốc repo
docker compose -f infra/docker-compose.yml up --build                  # chỉ API, cổng 127.0.0.1:8000
docker compose -f infra/docker-compose.yml --profile web up --build     # thêm bàn trực web, cổng 3000
```

- **LLM cục bộ:** mặc định API gọi Ollama chạy trực tiếp trên máy demo (`host.docker.internal:11434`) để dùng GPU. Muốn chạy Ollama trong container thì thêm `--profile ollama` và đặt `CUUNAN_OLLAMA_URL=http://ollama:11434`.
- **Không có LLM** (`CUUNAN_LLM_PROVIDER=none`, mặc định): hệ thống dùng bộ trích xuất quy tắc. Mọi kết quả trên giao diện mang nhãn `rules`.
- **CSDL thí điểm:** cần đặt `CUUNAN_DB_PASSWORD` trong `infra/.env`. File này đã bị `.gitignore` chặn, không commit. Bản demo 12/12 **không** cần CSDL vì chạy bộ nhớ trong (ADR-0005).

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

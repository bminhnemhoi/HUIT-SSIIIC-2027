#!/bin/sh
# Chặn khởi động CSDL thí điểm khi chưa đặt mật khẩu, rồi chuyển cho entrypoint gốc của ảnh postgres.
# Lớp thứ hai: infra/docker-compose.pilot.yml đã đòi CUUNAN_DB_PASSWORD ngay khi đọc tệp; ở đây kiểm lần nữa lúc
# container khởi động (chạy ảnh trực tiếp, hoặc biến bị đặt rỗng qua POSTGRES_PASSWORD). docker-compose.yml mặc định
# không được có biến bắt buộc: compose nội suy cả file trước khi lọc profile, nên lệnh demo sẽ hỏng.
set -eu

if [ -z "${POSTGRES_PASSWORD:-}" ] && [ -z "${POSTGRES_PASSWORD_FILE:-}" ]; then
  echo "Thiếu CUUNAN_DB_PASSWORD: đặt mật khẩu trong infra/.env (không commit) rồi chạy lại với --profile pilot." >&2
  exit 1
fi

exec docker-entrypoint.sh "$@"

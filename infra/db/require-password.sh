#!/bin/sh
# Chặn khởi động CSDL thí điểm khi chưa đặt mật khẩu, rồi chuyển cho entrypoint gốc của ảnh postgres.
# Kiểm ở đây chứ không bằng ${CUUNAN_DB_PASSWORD:?} trong docker-compose.yml: compose nội suy cả file
# trước khi lọc profile, nên biến bắt buộc ở đó làm hỏng cả những lệnh không bật profile pilot.
set -eu

if [ -z "${POSTGRES_PASSWORD:-}" ] && [ -z "${POSTGRES_PASSWORD_FILE:-}" ]; then
  echo "Thiếu CUUNAN_DB_PASSWORD: đặt mật khẩu trong infra/.env (không commit) rồi chạy lại với --profile pilot." >&2
  exit 1
fi

exec docker-entrypoint.sh "$@"

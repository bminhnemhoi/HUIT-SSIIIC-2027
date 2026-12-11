#!/usr/bin/env bash
# Đặt lại phiên demo giữa hai lượt (F27 T032, AC-F27-11). Hợp đồng: specs/027-deploy-ci/contracts/cli-offline-bundle.md.
#
#   infra/offline/reset.sh          # hỏi lại, phải gõ DAT-LAI
#   infra/offline/reset.sh --yes    # không hỏi (diễn tập có kịch bản)
#
# Dừng api, chuyển NGUYÊN VẸN mọi tệp phiên trong vùng lưu api-state vào /state/archive/<thời điểm>/ (giữ bộ đệm), rồi
# khởi động lại api và chờ /health. Không xóa gì: tệp này không được chứa lệnh xóa vùng lưu hay dọn ảnh của Docker
# (backend/tests/test_reset_state.py kiểm). Mã thoát: 0 xong, 1 lỗi, 2 thiếu xác nhận hoặc sai tham số.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE=(docker compose -f "$ROOT/infra/docker-compose.yml" --env-file "$ROOT/infra/offline/demo.env")
# Gói ngoại tuyến: dùng thẻ ảnh ollama đã nạp, không tìm digest trên Internet (compose.offline.yml).
[ -f "$ROOT/infra/offline/compose.offline.yml" ] && COMPOSE=(docker compose -f "$ROOT/infra/docker-compose.yml" -f "$ROOT/infra/offline/compose.offline.yml" --env-file "$ROOT/infra/offline/demo.env")
WAIT_S=600

case "${1:-}" in
  --yes) ;;
  "")
    read -r -p "Lệnh này lưu trữ toàn bộ phiên demo hiện tại và mở phiên mới. Gõ DAT-LAI để xác nhận: " answer || true
    if [[ "${answer:-}" != "DAT-LAI" ]]; then
      echo "Chưa xác nhận. Không đổi gì."
      exit 2
    fi
    ;;
  *)
    echo "Cách dùng: infra/offline/reset.sh [--yes]" >&2
    exit 2
    ;;
esac

if ! docker info >/dev/null 2>&1; then
  echo "Trình chạy vùng chứa chưa bật. Mở Docker Desktop rồi chạy lại." >&2
  exit 1
fi

echo "Dừng api..."
"${COMPOSE[@]}" stop api
echo "Lưu trữ phiên..."
"${COMPOSE[@]}" run --rm --no-deps api python -m cuunan.ops.reset --state-dir /state --yes
echo "Khởi động lại api..."
"${COMPOSE[@]}" up -d --no-build --pull never api

start=$(date +%s)
while true; do
  body="$(curl -fsS -m 3 http://127.0.0.1:8000/health 2>/dev/null || true)"
  if [[ "$body" == *'"status":"ok"'* && "$body" == *'"ledger_valid":true'* && "$body" == *'"mode":"OFFLINE"'* ]]; then
    echo "SẴN SÀNG sau $(( $(date +%s) - start )) giây: phiên mới, nhật ký rỗng."
    exit 0
  fi
  if (( $(date +%s) - start > WAIT_S )); then
    echo "Quá 10 phút chưa sẵn sàng: /health chưa có status=ok, ledger_valid=true, mode=OFFLINE." >&2
    exit 1
  fi
  sleep 2
done

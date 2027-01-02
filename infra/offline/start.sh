#!/usr/bin/env bash
# F27 T015: khởi động gói demo trên máy demo, KHÔNG cần Internet. Hợp đồng: specs/027-deploy-ci/contracts/cli-offline-bundle.md
# Không gửi tin nào vào phiên (FR-006). Không xóa vùng lưu.
set -uo pipefail
export PYTHONIOENCODING=utf-8

BUNDLE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --bundle) BUNDLE="${2:-}"; shift 2 ;;
    -h | --help) echo "Cách dùng: start.sh [--bundle <thư mục gói>]"; exit 0 ;;
    *) echo "Tham số không hợp lệ: $1"; exit 2 ;;
  esac
done
[ -n "$BUNDLE" ] || BUNDLE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$BUNDLE" || { echo "Không mở được thư mục gói $BUNDLE"; exit 2; }
T0=$(date +%s)
fail() { echo "$1"; exit 1; }
COMPOSE=(docker compose -f infra/docker-compose.yml -f infra/offline/compose.offline.yml --env-file infra/offline/demo.env)
# Chỉ nhận Python đã chạy thử được: python3 trên Windows mới cài có thể chỉ là lối tắt Microsoft Store, in "Python was not
# found" rồi thoát. Lệnh kiểm gói cần từ 3.12.
PY=""
for p in python3 python; do
  [ "$("$p" -c 'import sys; print(sys.version_info >= (3, 12))' 2> /dev/null | tr -d '\r')" != "True" ] || { PY="$p"; break; }
done
# Mặc định là bộ quy tắc và người đọc thứ hai, không mô hình ngôn ngữ (demo.env). Trình diễn mô hình riêng: CUUNAN_LLM_PROVIDER=ollama bash infra/offline/start.sh
PROVIDER="${CUUNAN_LLM_PROVIDER:-$(sed -n 's/^CUUNAN_LLM_PROVIDER=//p' infra/offline/demo.env | tr -d '\r' | head -1)}"
WITH_MODEL=0
[ "$PROVIDER" = "ollama" ] && WITH_MODEL=1
if [ "$WITH_MODEL" -eq 1 ] && [ ! -f images/ollama.tar ]; then
  fail "Gói này chỉ có bộ quy tắc, không có mô hình. Bỏ biến CUUNAN_LLM_PROVIDER rồi chạy lại."
fi

# Bước 1
docker info > /dev/null 2>&1 || fail "Trình chạy vùng chứa chưa bật. Mở Docker Desktop rồi chạy lại."

# Bước 2: toàn vẹn gói. Máy không có Python dùng được thì đối chiếu SHA256SUMS.
damaged() { fail "Gói hỏng: $1. Chép lại từ USB."; }
for f in manifest.json SHA256SUMS; do [ -f "$f" ] || damaged "$f"; done
if [ -n "$PY" ] && [ -f tools/check_offline_bundle.py ]; then
  OUT="$("$PY" tools/check_offline_bundle.py . 2>&1 | tr -d '\r')" || damaged "$OUT"
else
  command -v sha256sum > /dev/null || fail "Máy không có Python 3.12 lẫn sha256sum nên không kiểm được gói."
  # Danh sách bị cắt cụt vẫn khớp hết các dòng còn lại, nên tệp quyết định phải có tên trong đó.
  for f in manifest.json infra/docker-compose.yml infra/offline/*.* images/*.tar models/*.tar; do
    [ ! -f "$f" ] || grep -qE "^[0-9a-f]{64} [ *]$f"$'\r?$' SHA256SUMS || damaged "$f"
  done
  BAD="$(sha256sum -c --quiet --strict SHA256SUMS 2> /dev/null)" || damaged "$(f="${BAD%%:*}"; echo "${f:-SHA256SUMS}")"
fi

# Bước 3: chỗ trống
NEED_KB=$(($(du -sk images models 2> /dev/null | awk '{s+=$1} END {print s+0}') * 2))
FREE_KB=$(df -Pk . | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge "$NEED_KB" ] || fail "Thiếu $(((NEED_KB - FREE_KB) / 1048576 + 1)) GB trên ổ đĩa."

# Bước 4: cổng (cổng 11434 của ollama chỉ cần khi trình diễn mô hình)
PORTS=(8000 3000)
[ "$WITH_MODEL" -eq 1 ] && PORTS+=(11434)
for p in "${PORTS[@]}"; do
  if (exec 3<> "/dev/tcp/127.0.0.1/$p") 2> /dev/null; then fail "Cổng $p đang bận."; fi
done

# Bước 5: nạp ảnh còn thiếu hoặc khác bản trong gói. Ghim: mã ảnh sau khi nạp phải khớp trường pinned trong manifest.json.
# Đọc bằng grep để không phụ thuộc Python; trong mỗi mục, build-bundle.sh ghi "path" trước "pinned".
pin_of() { grep -oE '"(path|pinned)": *"[^"]*"' manifest.json | grep -A1 -F "\"$1\"" | sed -n 's/^"pinned": *"\(.*\)"$/\1/p'; }
image_id() { docker image inspect -f '{{.Id}}' "$1" 2> /dev/null | tr -d '\r'; }
IMAGES=(cuunan-api cuunan-web)
[ "$WITH_MODEL" -eq 1 ] && IMAGES+=(ollama)
for name in "${IMAGES[@]}"; do [ -n "$(pin_of "images/$name.tar")" ] || damaged "manifest.json thiếu mã ghim của images/$name.tar"; done
for name in "${IMAGES[@]}"; do
  tar="images/$name.tar"
  pin="$(pin_of "$tar")"
  case "$name" in
    ollama) ref="$(sed -n 's/.*image: *\(ollama\/ollama[^ ]*\).*/\1/p' infra/offline/compose.offline.yml | tr -d '\r' | head -1)" ;;
    *) ref="$name:latest" ;;
  esac
  [ "$(image_id "$ref")" != "$pin" ] || continue
  echo "Nạp ảnh $name"
  docker load -q -i "$tar" > /dev/null || fail "Không nạp được $tar."
  id="$(image_id "$ref")"
  [ "$id" = "$pin" ] || fail "Ảnh $ref không khớp bảng kê (có ${id:-không có ảnh}, cần $pin). Xem mục Lỗi mã ghim trong infra/offline/README.md."
done
PROFILES="web"
if [ "$WITH_MODEL" -eq 1 ]; then
  PROFILES="web,ollama"
  if [ -f models/ollama-models.tar ]; then
    EMPTY="$(COMPOSE_PROFILES=ollama "${COMPOSE[@]}" run --rm --no-deps --entrypoint sh ollama -c 'ls -A /root/.ollama | head -1' 2> /dev/null)"
    if [ -z "$EMPTY" ]; then
      echo "Nạp mô hình vào vùng lưu ollama"
      COMPOSE_PROFILES=ollama "${COMPOSE[@]}" create --pull never ollama > /dev/null || fail "Không tạo được vùng chứa ollama."
      CID="$(COMPOSE_PROFILES=ollama "${COMPOSE[@]}" ps -aq ollama | head -1)"
      docker cp - "$CID":/root/.ollama < models/ollama-models.tar > /dev/null || fail "Không nạp được models/ollama-models.tar."
    fi
  fi
fi

# Bước 6
COMPOSE_PROFILES="$PROFILES" "${COMPOSE[@]}" up -d --no-build --pull never || fail "Không khởi động được các dịch vụ."

# Bước 7: chờ tối đa 600 giây
api_ok() { curl -fsS --max-time 3 http://127.0.0.1:8000/health 2> /dev/null | grep -q '"status":"ok"' \
  && curl -fsS --max-time 3 http://127.0.0.1:8000/health | grep -q '"ledger_valid":true' \
  && curl -fsS --max-time 3 http://127.0.0.1:8000/health | grep -q '"mode":"OFFLINE"'; }
web_ok() { curl -fsS --max-time 3 http://127.0.0.1:3000/basemap-status 2> /dev/null | grep -q '"tiles":true' \
  && curl -fsS --max-time 3 http://127.0.0.1:3000/basemap-status | grep -q '"labels":true'; }
while :; do
  A=0; W=0
  api_ok && A=1
  web_ok && W=1
  [ "$A" -eq 1 ] && [ "$W" -eq 1 ] && break
  if [ $(($(date +%s) - T0)) -ge 600 ]; then
    MISS=""
    [ "$A" -eq 1 ] || MISS="/health"
    [ "$W" -eq 1 ] || MISS="${MISS:+$MISS, }/basemap-status"
    fail "Quá 10 phút chưa sẵn sàng: $MISS."
  fi
  sleep 3
done
S=$(($(date +%s) - T0))
printf 'SẴN SÀNG sau %02d:%02d. Mở http://127.0.0.1:3000\n' $((S / 60)) $((S % 60))

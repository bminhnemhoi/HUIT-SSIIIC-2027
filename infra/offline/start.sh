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
PY="$(command -v python3 || command -v python || true)"
# Mặc định chỉ bộ quy tắc (demo.env). Trình diễn mô hình riêng: CUUNAN_LLM_PROVIDER=ollama bash infra/offline/start.sh
PROVIDER="${CUUNAN_LLM_PROVIDER:-$(sed -n 's/^CUUNAN_LLM_PROVIDER=//p' infra/offline/demo.env | tr -d '\r' | head -1)}"
WITH_MODEL=0
[ "$PROVIDER" = "ollama" ] && WITH_MODEL=1
if [ "$WITH_MODEL" -eq 1 ] && [ ! -f images/ollama.tar ]; then
  fail "Gói này chỉ có bộ quy tắc, không có mô hình. Bỏ biến CUUNAN_LLM_PROVIDER rồi chạy lại."
fi

# Bước 1
docker info > /dev/null 2>&1 || fail "Trình chạy vùng chứa chưa bật. Mở Docker Desktop rồi chạy lại."

# Bước 2: toàn vẹn gói
if [ -n "$PY" ] && [ -f tools/check_offline_bundle.py ] && [ -f manifest.json ]; then
  OUT="$("$PY" tools/check_offline_bundle.py . 2>&1)" || fail "Gói hỏng: $OUT. Chép lại từ USB."
else
  BAD="$(sha256sum -c SHA256SUMS --quiet 2>&1 | head -1 | cut -d: -f1)"
  [ -z "$BAD" ] || fail "Gói hỏng: $BAD. Chép lại từ USB."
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

# Bước 5: nạp ảnh còn thiếu và mô hình
for tar in images/*.tar; do
  [ -f "$tar" ] || continue
  name="$(basename "$tar" .tar)"
  [ "$name" != "ollama" ] || [ "$WITH_MODEL" -eq 1 ] || continue
  case "$name" in
    ollama) ref="$(sed -n 's/.*image: *\(ollama\/ollama[^ ]*\).*/\1/p' infra/offline/compose.offline.yml | head -1)" ;;
    *) ref="$name:latest" ;;
  esac
  docker image inspect "$ref" > /dev/null 2>&1 || { echo "Nạp ảnh $name"; docker load -q -i "$tar" > /dev/null || fail "Không nạp được $tar."; }
done
# Ghim: ID ảnh đã nạp phải khớp trường pinned trong manifest.json
if [ -n "$PY" ] && [ -f manifest.json ]; then
  while IFS=' ' read -r tarname pin; do
    [ "$tarname" != "ollama" ] || [ "$WITH_MODEL" -eq 1 ] || continue
    case "$tarname" in ollama) ref="ollama/ollama:0.40.21" ;; *) ref="$tarname:latest" ;; esac
    id="$(docker image inspect -f '{{.Id}}' "$ref" 2> /dev/null)"
    [ "$id" = "$pin" ] || fail "Ảnh $ref không khớp bảng kê (có $id, cần $pin). Xóa ảnh đó rồi chạy lại."
  done < <("$PY" -c "import json;[print(i['path'].split('/')[-1][:-4], i['pinned']) for i in json.load(open('manifest.json',encoding='utf-8'))['items'] if i['kind']=='image']")
fi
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

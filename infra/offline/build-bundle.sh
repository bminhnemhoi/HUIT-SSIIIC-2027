#!/usr/bin/env bash
# F27 T015: dựng gói demo ngoại tuyến trên máy chuẩn bị (có Internet). Hợp đồng: specs/027-deploy-ci/contracts/cli-offline-bundle.md
# Mã thoát: 0 xong, 1 lỗi phát hiện được, 2 sai tham số.
set -euo pipefail
export PYTHONIOENCODING=utf-8

OLLAMA_IMAGE="ollama/ollama:0.40.21@sha256:8079c3b9ed3c128e1eb2f5f59157f5ad895b7050eb8a9fcd4c06f496b282c3fd"
# Thẻ thường cho gói: docker load không giữ digest (xem compose.offline.yml).
OLLAMA_TAG="ollama/ollama:0.40.21"
OUT=""
MODEL="qwen3:1.7b"
RULES_ONLY=0
SKIP_WARM=0

usage() { echo "Cách dùng: build-bundle.sh --out <thư mục> [--model qwen3:1.7b] [--rules-only] [--skip-warm]"; }
while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT="${2:-}"; shift 2 ;;
    --model) MODEL="${2:-}"; shift 2 ;;
    --rules-only) RULES_ONLY=1; shift ;;
    --skip-warm) SKIP_WARM=1; shift ;;
    -h | --help) usage; exit 0 ;;
    *) echo "Tham số không hợp lệ: $1"; usage; exit 2 ;;
  esac
done
[ -n "$OUT" ] || { usage; exit 2; }

# Chạy thử trước khi nhận: python3 trên Windows mới cài có thể chỉ là lối tắt Microsoft Store. Lệnh kiểm gói cần từ 3.12.
PY=""
for p in python3 python; do
  [ "$("$p" -c 'import sys; print(sys.version_info >= (3, 12))' 2> /dev/null | tr -d '\r')" != "True" ] || { PY="$p"; break; }
done
[ -n "$PY" ] || { echo "Cần Python 3.12 trở lên để ghi manifest.json và kiểm gói."; exit 1; }

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO"
COMPOSE=(docker compose -f infra/docker-compose.yml --env-file infra/offline/demo.env)
fail() { echo "$1"; exit 1; }

# Bước 1: điều kiện đầu vào
docker info > /dev/null 2>&1 || fail "Trình chạy vùng chứa chưa bật. Mở Docker Desktop rồi chạy lại."
[ -f web/public/tiles/vn-dak-lak.pmtiles ] || fail "Thiếu web/public/tiles/vn-dak-lak.pmtiles. Chạy 'node scripts/fetch-tiles.mjs --run --assets' trong web/ (việc tải nền của F12) rồi chạy lại."
[ -d web/public/basemaps-assets/fonts ] && [ -n "$(ls -A web/public/basemaps-assets/fonts)" ] || fail "Thiếu web/public/basemaps-assets/fonts/. Chạy việc tải nền của F12 rồi chạy lại."
[ ! -e "$OUT/manifest.json" ] || fail "Thư mục $OUT đã có gói. Chọn thư mục trống."

COMMIT="$(git rev-parse --short=12 HEAD)"
mkdir -p "$OUT/images" "$OUT/models" "$OUT/tiles" "$OUT/infra/offline" "$OUT/data/scenarios" "$OUT/data/cache"
OUT="$(cd "$OUT" && pwd)"

# Bước 2: dựng ảnh
echo "[2/7] Dựng ảnh api và web (commit $COMMIT)"
"${COMPOSE[@]}" build api web

PROMPT_VERSION="$(sed -n 's/^PROMPT_VERSION *= *"\(.*\)"/\1/p' backend/src/cuunan/extraction/llm.py | head -1)"
export COMPOSE_PROFILES=web,ollama
if [ "$RULES_ONLY" -eq 0 ]; then
  # Bước 3: ảnh ollama và mô hình
  echo "[3/7] Kéo ảnh ollama và mô hình $MODEL"
  docker pull "$OLLAMA_IMAGE"
  "${COMPOSE[@]}" up -d ollama
  "${COMPOSE[@]}" exec -T ollama ollama pull "$MODEL"
  if [ "$SKIP_WARM" -eq 0 ]; then
    # Bước 4: làm nóng bộ đệm bằng chính ảnh api, qua ollama trong mạng compose
    echo "[4/7] Làm nóng bộ đệm trích xuất bằng $MODEL"
    # Không gắn thư mục máy chủ (Docker có thể chạy ở máy khác): lấy bộ đệm ra bằng docker cp.
    "${COMPOSE[@]}" run --no-deps --name cuunan-warm \
      -e CUUNAN_LLM_PROVIDER=ollama -e CUUNAN_OLLAMA_URL=http://ollama:11434 -e CUUNAN_OLLAMA_MODEL="$MODEL" \
      -e CUUNAN_LLM_CACHE_PATH=/tmp/llm_cache.json \
      --entrypoint cuunan-replay api --provider ollama --json > /dev/null
    docker cp cuunan-warm:/tmp/llm_cache.json data/cache/llm_cache.json
    docker rm cuunan-warm > /dev/null
  fi
  [ -s data/cache/llm_cache.json ] || fail "Bộ đệm rỗng (data/cache/llm_cache.json). Làm nóng lại hoặc dùng --rules-only."
  "${COMPOSE[@]}" build api
fi

# Bước 5: lưu ảnh và vùng lưu mô hình
echo "[5/7] Lưu ảnh vào $OUT/images"
# Gắn thẻ commit SAU lần dựng cuối (bước 4 dựng lại api), để thẻ commit và latest trỏ cùng một ảnh.
docker tag cuunan-api:latest "cuunan-api:$COMMIT"
docker tag cuunan-web:latest "cuunan-web:$COMMIT"
docker save -o "$OUT/images/cuunan-api.tar" "cuunan-api:$COMMIT" cuunan-api:latest
docker save -o "$OUT/images/cuunan-web.tar" "cuunan-web:$COMMIT" cuunan-web:latest
if [ "$RULES_ONLY" -eq 0 ]; then
  docker tag "$OLLAMA_IMAGE" "$OLLAMA_TAG"
  docker save -o "$OUT/images/ollama.tar" "$OLLAMA_TAG"
  # docker cp xuất thư mục dạng tar qua máy khách, nên chạy được cả khi Docker ở máy khác.
  docker cp "$("${COMPOSE[@]}" ps -q ollama)":/root/.ollama/. - > "$OUT/models/ollama-models.tar"
  "${COMPOSE[@]}" stop ollama > /dev/null
  cp data/cache/llm_cache.json "$OUT/data/cache/llm_cache.json"
fi

# Bước 6: nền, danh sách cho phép, BUNDLE.txt, manifest.json, SHA256SUMS
echo "[6/7] Chép nền, cấu hình và ghi manifest.json"
cp web/public/tiles/vn-dak-lak.pmtiles "$OUT/tiles/"
mkdir -p "$OUT/web/public/basemaps-assets"
cp -r web/public/basemaps-assets/. "$OUT/web/public/basemaps-assets/"
mkdir -p "$OUT/web/public/tiles"
mv "$OUT/tiles/vn-dak-lak.pmtiles" "$OUT/web/public/tiles/"
rmdir "$OUT/tiles"
cp infra/docker-compose.yml "$OUT/infra/"
cp infra/offline/demo.env infra/offline/compose.offline.yml infra/offline/start.sh infra/offline/reset.sh "$OUT/infra/offline/"
cp -r data/scenarios/S1-dong-dak-lak-2025-11 "$OUT/data/scenarios/"
mkdir -p "$OUT/tools" && cp tools/check_offline_bundle.py "$OUT/tools/"

{
  echo "Gói demo ngoại tuyến Cứu nạn"
  echo "Commit: $COMMIT"
  echo "Chế độ: $([ "$RULES_ONLY" -eq 1 ] && echo 'chỉ bộ quy tắc (không có mô hình)' || echo "có mô hình $MODEL")"
  echo "Mô hình: $([ "$RULES_ONLY" -eq 1 ] && echo '-' || echo "$MODEL")"
  echo "PROMPT_VERSION: $PROMPT_VERSION"
  echo "Thẻ ảnh: cuunan-api:$COMMIT, cuunan-web:$COMMIT"
  echo "Dựng lúc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$OUT/BUNDLE.txt"

ROOT="$OUT" RULES_ONLY="$RULES_ONLY" MODEL="$MODEL" PROMPT_VERSION="$PROMPT_VERSION" COMMIT="$COMMIT" \
  API_ID="$(docker image inspect -f '{{.Id}}' "cuunan-api:$COMMIT")" WEB_ID="$(docker image inspect -f '{{.Id}}' "cuunan-web:$COMMIT")" \
  OLLAMA_ID="$(docker image inspect -f '{{.Id}}' "$OLLAMA_IMAGE" 2> /dev/null || true)" \
  "$PY" - << 'PYEOF'
import hashlib, json, os, pathlib
from datetime import datetime, timezone

root = pathlib.Path(os.environ["ROOT"])
rules_only = os.environ["RULES_ONLY"] == "1"
items = []

def add(path, name, kind, **extra):
    p = root / path
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    items.append({"path": path, "name": name, "kind": kind, "bytes": p.stat().st_size, "sha256": h, **extra})

add("images/cuunan-api.tar", "cuunan-api", "image", pinned=os.environ["API_ID"], license="Mã nguồn dự án")
add("images/cuunan-web.tar", "cuunan-web", "image", pinned=os.environ["WEB_ID"], license="Mã nguồn dự án")
add("web/public/tiles/vn-dak-lak.pmtiles", "nền vn-dak-lak", "tiles")
for f in sorted((root / "web/public/basemaps-assets").rglob("*")):
    if f.is_file():
        add(f.relative_to(root).as_posix(), f.name, "fonts")
for f in sorted((root / "data/scenarios").rglob("*")):
    if f.is_file():
        add(f.relative_to(root).as_posix(), f.name, "scenario")
for f in ("infra/docker-compose.yml", "infra/offline/demo.env", "infra/offline/compose.offline.yml", "BUNDLE.txt"):
    add(f, pathlib.Path(f).name, "config")
for f in ("infra/offline/start.sh", "infra/offline/reset.sh", "tools/check_offline_bundle.py"):
    add(f, pathlib.Path(f).name, "script")
manifest = {
    "bundle_version": 1,
    "rules_only": rules_only,
    "source_commit": os.environ["COMMIT"],
    "created_at": datetime.now(timezone.utc).isoformat(),
    "items": items,
}
if not rules_only:
    add("images/ollama.tar", "ollama", "image", pinned=os.environ["OLLAMA_ID"], license="MIT")
    add("models/ollama-models.tar", os.environ["MODEL"], "model", license="Apache-2.0")
    add("data/cache/llm_cache.json", "bộ đệm trích xuất", "llm_cache")
    manifest["llm"] = {"model": os.environ["MODEL"], "prompt_version": os.environ["PROMPT_VERSION"]}
(root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PYEOF


"$PY" "$REPO/tools/check_offline_bundle.py" "$OUT" || fail "Gói vừa dựng không qua kiểm tra. Xem thông điệp ở trên."
(cd "$OUT" && find . -type f ! -name SHA256SUMS | sed 's#^\./##' | LC_ALL=C sort | xargs -d '\n' sha256sum > SHA256SUMS)

# Bước 7
COUNT="$(find "$OUT" -type f | wc -l | tr -d ' ')"
SIZE_KB="$(du -sk "$OUT" | cut -f1)"
echo "GÓI: $OUT, $("$PY" -c "print(round($SIZE_KB/1048576,2))" | tr -d '\r') GB, $COUNT tệp"

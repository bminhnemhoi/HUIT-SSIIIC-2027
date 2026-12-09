#!/usr/bin/env bash
# Chạy một hook Python bằng trình thông dịch Python 3 có sẵn (macOS/Linux: python3, Windows: python).
# Dùng: bash .claude/hooks/run.sh <ten_hook>.py
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for PY in python3 python; do
  if command -v "$PY" >/dev/null 2>&1 && "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    exec "$PY" "$DIR/$1"
  fi
done
echo "[hook] Không tìm thấy Python 3 — bỏ qua $1" >&2
exit 0

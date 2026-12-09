"""PostToolUse hook: tự định dạng và lint file vừa sửa.

- .py  → ruff format + ruff check --fix (nếu có ruff). Lỗi còn lại được báo lại cho agent (mã 2).
- .ts/.tsx/.js/.jsx/.css → prettier của web/ (chỉ khi đã `npm install` trong web/, không tải gì từ mạng).
Không có công cụ thì im lặng bỏ qua.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    raw = (data.get("tool_input") or {}).get("file_path") or ""
    if not raw:
        return 0
    file = Path(raw)
    if not file.exists():
        return 0
    project = Path(data.get("cwd") or ".")

    if file.suffix == ".py":
        ruff = shutil.which("ruff")
        if not ruff:
            return 0
        run([ruff, "format", str(file)], project)
        result = run([ruff, "check", "--fix", str(file)], project)
        if result.returncode != 0:
            print(f"ruff còn lỗi trong {file.name}:\n{result.stdout[-3000:]}", file=sys.stderr)
            return 2
        return 0

    if file.suffix in {".ts", ".tsx", ".js", ".jsx", ".css"}:
        for parent in file.resolve().parents:
            prettier = parent / "node_modules" / ".bin" / ("prettier.cmd" if sys.platform == "win32" else "prettier")
            if prettier.exists():
                run([str(prettier), "--write", str(file)], parent)
                break
    return 0


if __name__ == "__main__":
    sys.exit(main())

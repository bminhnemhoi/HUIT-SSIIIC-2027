"""Mọi lệnh ``python -m cuunan…`` in được tiếng Việt khi đầu ra bị chuyển vào tệp trên Windows.

Windows dùng cp1252 cho đầu ra không phải màn hình; cp1252 không có "ế", "ộ", nên lệnh sập ngay dòng đầu, kể cả lệnh đặt
lại phiên demo mà người thao tác gọi lúc đang cần gấp.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
MODULES = sorted(
    ".".join(path.relative_to(SRC).with_suffix("").parts).removesuffix(".__main__")
    for path in (SRC / "cuunan").rglob("*.py")
    if '__name__ == "__main__"' in path.read_text(encoding="utf-8") or path.name == "__main__.py"
)


def test_help_of_every_command_survives_a_cp1252_pipe():
    assert "cuunan.ops.reset" in MODULES
    assert "cuunan.interop" in MODULES
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    running = {
        name: subprocess.Popen(
            [sys.executable, "-m", name, "--help"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        for name in MODULES
    }
    broken = {}
    for name, process in running.items():
        out, err = process.communicate(timeout=120)
        if process.returncode or b"usage" not in out:
            broken[name] = err.decode("utf-8", "replace").strip().splitlines()[-1:]
            continue
        out.decode("utf-8")  # chữ đúng bảng mã, không phải dấu hỏi
    assert broken == {}

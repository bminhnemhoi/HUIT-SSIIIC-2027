"""Tải các ô độ cao của ``data/sandbox/sources.toml`` về máy và đối chiếu mã kiểm (F40 T002). Cần mạng một lần.

    backend/.venv/Scripts/python.exe data/tools/sandbox/fetch_dem.py --raw <thư mục>

Ô đã có và đúng mã kiểm thì bỏ qua. Ô sai mã kiểm bị xóa, script dừng với mã 1: bộ dựng không bao giờ đọc ô lạ.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import DEFAULT_RAW, SOURCES, load_config


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    source = load_config(SOURCES).source
    args.raw.mkdir(parents=True, exist_ok=True)
    for name, digest in source["tiles"].items():
        path = args.raw / f"{name}.tif"
        if path.exists() and sha256(path) == digest:
            print(f"đã có {path.name}")
            continue
        url = source["url"].format(name=name)
        print(f"tải {url}")
        part = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as r, part.open("wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        if (got := sha256(part)) != digest:
            part.unlink()
            print(f"{path.name}: mã kiểm {got} không khớp sources.toml", file=sys.stderr)
            return 1
        part.replace(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

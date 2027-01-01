"""Chép gói sa bàn đã dựng về đúng chỗ, sau khi đối chiếu từng tệp với ``data/sandbox/CHECKSUMS.txt`` (F40 T054, T063).

    python data/tools/sandbox/fetch.py --from <thư mục hoặc địa chỉ https chứa gói>

Chỉ dùng thư viện chuẩn. Một tệp lệch mã kiểm thì dừng với mã 1 và không chép tệp nào.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHECKSUMS = ROOT / "data" / "sandbox" / "CHECKSUMS.txt"
SERVER_OUT = ROOT / "data" / "sandbox" / "build"
WEB_OUT = ROOT / "web" / "public" / "sandbox"
BRIEF = (
    "version",
    "bbox",
    "source_name",
    "attribution",
    "disclaimer",
    "resolution_m",
    "vertical_error_cm",
)


def read(base: str, name: str) -> bytes:
    if base.startswith("https://"):
        with urllib.request.urlopen(f"{base.rstrip('/')}/{name}", timeout=60) as r:
            return r.read()
    return (Path(base) / name).read_bytes()


def install(base: str, checksums: Path, server_out: Path, web_out: Path) -> list[str]:
    """Tải và kiểm hết rồi mới ghi. Trả tên các tệp đã chép; lệch mã kiểm thì ``SystemExit``."""
    want = {
        name: digest for digest, name in (line.split() for line in checksums.read_text("utf-8").splitlines())
    }
    manifest = json.loads(read(base, "manifest.json"))
    if manifest["files"] != want:
        raise SystemExit("manifest.json không cùng bản dựng với CHECKSUMS.txt: chưa chép tệp nào")
    got = {name: read(base, name) for name in want}
    if bad := sorted(n for n, data in got.items() if hashlib.sha256(data).hexdigest() != want[n]):
        raise SystemExit(f"mã kiểm không khớp: {', '.join(bad)}; chưa chép tệp nào")
    text = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    brief = json.dumps({k: manifest[k] for k in BRIEF}, ensure_ascii=False, indent=1) + "\n"
    for folder in (server_out, web_out):
        folder.mkdir(parents=True, exist_ok=True)
    for name, data in got.items():
        ((web_out if name.endswith(".pmtiles") else server_out) / name).write_bytes(data)
    (server_out / "manifest.json").write_text(text, encoding="utf-8", newline="\n")
    (web_out / "manifest.json").write_text(brief, encoding="utf-8", newline="\n")
    return sorted(got)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from", dest="base", required=True)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    print("đã chép:", ", ".join(install(args.base, CHECKSUMS, SERVER_OUT, WEB_OUT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

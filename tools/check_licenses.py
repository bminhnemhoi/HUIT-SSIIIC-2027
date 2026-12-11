"""Kiểm giấy phép phụ thuộc SẢN PHẨM theo ADR-0007 — thoát mã 1 khi gặp giấy phép bị cấm.

Bị cấm (nhúng vào mã): AGPL, GPL, SSPL, BUSL/BSL, Elastic, RSAL, Commons Clause, mọi NC/ND.
Cần duyệt riêng (chỉ cảnh báo): LGPL, MPL, EPL, và gói không khai báo giấy phép.
Biểu thức "A OR B" được chấp nhận nếu có ít nhất một nhánh hợp lệ (ta chọn nhánh đó).

Cách dùng (từ gốc repo):
  uv export --project backend --no-dev --frozen --no-hashes --no-emit-project > /tmp/req.txt
  uv run --project backend python tools/check_licenses.py python --only /tmp/req.txt
  pnpm --dir web licenses list --prod --json | python tools/check_licenses.py node
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from importlib import metadata
from pathlib import Path

FORBIDDEN = re.compile(
    r"\b(A?GPL|GNU (Affero )?General Public|SSPL|Server Side Public|BUSL|Business Source|Elastic|"
    r"RSAL|Commons Clause|NonCommercial|Non-Commercial|NC|ND)\b",
    re.IGNORECASE,
)
# Các mã và tên giấy phép dễ dãi thường gặp trong SPDX và metadata gói.
PERMISSIVE = re.compile(
    r"(?:MIT(?: License)?|BSD(?:-[234]-Clause(?:-[A-Za-z-]+)?| License)?|"
    r"Apache(?:-2\.0| Software License| License(?:,? Version 2\.0)?)|"
    r"ISC(?: License(?: \(ISCL\))?)?|BSL-1\.0|Boost Software License(?: 1\.0)?|"
    r"0BSD|CC0-1\.0|Unlicense|The Unlicense \(Unlicense\)|PSF-2\.0|"
    r"Python Software Foundation License|Python-2\.0|Zlib|BlueOak-1\.0\.0)",
    re.IGNORECASE,
)
# Ngoại lệ đã duyệt: tên gói → lý do (ghi cả vào docs/KHAI-BAO-SU-DUNG-AI.md)
EXCEPTIONS: dict[str, str] = {}


def classify(expr: str) -> str:
    """'ok' | 'review' | 'forbidden' | 'unknown' cho một chuỗi giấy phép/biểu thức SPDX."""
    if not expr.strip() or expr.strip().upper() in {"UNKNOWN", "NONE"}:
        return "unknown"
    branches = re.split(r"\s+OR\s+|\s*/\s*|\s*\|\s*", expr.strip().strip("()"), flags=re.IGNORECASE)
    verdicts = []
    for b in branches:
        if FORBIDDEN.search(b):
            verdicts.append("forbidden")
        else:
            terms = re.split(r"\s+AND\s+", b, flags=re.IGNORECASE)
            verdicts.append("ok" if all(PERMISSIVE.fullmatch(t.strip(" ()")) for t in terms) else "review")
    for v in ("ok", "review"):
        if v in verdicts:
            return v
    return "forbidden"


def _python_license(dist: metadata.Distribution) -> str:
    md = dist.metadata
    if md.get("License-Expression"):
        return str(md["License-Expression"])
    classifiers = [
        c.split("::")[-1].strip() for c in md.get_all("Classifier") or [] if c.startswith("License ::")
    ]
    if classifiers:
        return " OR ".join(classifiers)
    raw = (md.get("License") or "").strip().splitlines()
    return raw[0][:80] if raw else ""


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def python_rows(only: Path | None) -> list[tuple[str, str]]:
    wanted: set[str] | None = None
    if only is not None:
        wanted = {
            _norm(line.split("==")[0].split("[")[0].strip())
            for line in only.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith(("#", "-"))
        }
    rows = []
    for dist in metadata.distributions():
        name = dist.metadata.get("Name") or "?"
        if wanted is not None and _norm(name) not in wanted:
            continue
        rows.append((f"{name}=={dist.version}", _python_license(dist)))
    return sorted(set(rows))


def node_rows(stdin: str) -> list[tuple[str, str]]:
    data = json.loads(stdin or "{}")
    rows = []
    for lic, pkgs in data.items():
        for p in pkgs:
            for v in p.get("versions") or [p.get("version", "?")]:
                rows.append((f"{p.get('name')}@{v}", lic))
    return sorted(rows)


def main() -> int:
    if isinstance(sys.stdout, __import__("io").TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ecosystem", choices=["python", "node"])
    ap.add_argument(
        "--only",
        type=Path,
        help="danh sách requirements (uv export) để chỉ xét phụ thuộc sản phẩm",
    )
    args = ap.parse_args()
    rows = python_rows(args.only) if args.ecosystem == "python" else node_rows(sys.stdin.read())
    bad = review = 0
    for pkg, lic in rows:
        verdict = classify(lic)
        name = re.split(r"==|@(?=[^@]*$)", pkg)[0]
        if verdict == "forbidden" and name in EXCEPTIONS:
            verdict = "review"
        if verdict == "forbidden":
            bad += 1
            print(f"CẤM     {pkg:45s} {lic}")
        elif verdict in {"review", "unknown"}:
            review += 1
            print(f"CẦN XEM {pkg:45s} {lic or '(không khai báo)'}")
    print(f"{len(rows)} gói {args.ecosystem}: {bad} bị cấm, {review} cần xem.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

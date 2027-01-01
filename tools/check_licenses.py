"""Kiểm giấy phép phụ thuộc SẢN PHẨM theo ADR-0007 — thoát mã 1 khi gặp giấy phép bị cấm.

Bị cấm (nhúng vào mã): AGPL, GPL, SSPL, BUSL (Business Source), Elastic, RSAL, Commons Clause, mọi NC/ND.
Cần duyệt riêng (chỉ cảnh báo): LGPL, MPL, EPL, gói không khai báo giấy phép, và gói chỉ có văn bản giấy phép tự do
không nhận ra giấy phép nào (không đoán). BSL-1.0 là Boost Software License (cho phép), khác BUSL.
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
    r"\b(A?GPL(?:v\d)?|GNU (Affero )?General Public|SSPL|Server Side Public|BUSL|Business Source|Elastic|"
    r"RSAL|Commons Clause|NonCommercial|Non-Commercial|NC|ND)\b",
    re.IGNORECASE,
)
NEEDS_REVIEW = re.compile(
    r"\b(LGPL(?:v\d)?|Lesser General Public|MPL|Mozilla Public|EPL|Eclipse Public)\b",
    re.IGNORECASE,
)
# Giấy phép cho phép đã biết (mã SPDX hoặc nhãn PyPI). Nhánh không khớp mẫu nào ở cả ba danh sách là văn bản tự do:
# xếp "cần xem" để người đọc văn bản, không coi là được phép (F27 T052).
KNOWN_OK = re.compile(
    r"\b(MIT|0BSD|BSD|Apache|ISC|PSF|Python Software Foundation|Python-2\.0|Zlib|CC0|CC-BY-\d|Creative Commons "
    r"Attribution|BlueOak|OFL|SIL Open Font|Unlicense|BSL-1\.0|Boost Software|Public Domain|HPND|Historical Permission|"
    r"X11|WTFPL|Unicode|Artistic|CC-PDDC)\b",
    re.IGNORECASE,
)
# Ngoại lệ đã duyệt: tên gói → lý do (ghi cả vào docs/KHAI-BAO-SU-DUNG-AI.md)
EXCEPTIONS: dict[str, str] = {}
# Gói kèm sẵn thư viện nhị phân có giấy phép chặt hơn giấy phép ghi trong siêu dữ liệu, nên phải nêu tay (F20 T049).
# av: mở bánh xe Windows bản 12.3 đến 19.1 ngày 31/12/2026, bản nào cũng có libx264 và libx265 mà libavcodec gọi tới.
BUNDLED: dict[str, str] = {"av": "GPL-2.0-or-later (libx264, libx265 kèm trong bánh xe)"}


def classify(expr: str) -> str:
    """'ok' | 'review' | 'forbidden' | 'unknown' cho một chuỗi giấy phép/biểu thức SPDX."""
    if not expr.strip() or expr.strip().upper() in {"UNKNOWN", "NONE"}:
        return "unknown"
    # Chỉ "OR" viết hoa là phép chọn của SPDX; "or later" trong nhãn PyPI ("GPL v2 or later") là tên giấy phép.
    branches = re.split(r"\s+OR\s+|\s*/\s*|\s*\|\s*", expr.strip().strip("()"))
    verdicts = []
    for b in branches:
        if FORBIDDEN.search(b):
            verdicts.append("forbidden")
        elif NEEDS_REVIEW.search(b) or not KNOWN_OK.search(b):
            verdicts.append("review")
        else:
            terms = re.split(r"\s+AND\s+", b, flags=re.IGNORECASE)
            # AND: mọi thành phần đều phải là giấy phép cho phép đã biết (F27 #89)
            verdicts.append("ok" if all(KNOWN_OK.search(t) for t in terms) else "review")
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
        parts = (_python_license(dist), BUNDLED.get(_norm(name), ""))
        rows.append((f"{name}=={dist.version}", " AND ".join(p for p in parts if p)))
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

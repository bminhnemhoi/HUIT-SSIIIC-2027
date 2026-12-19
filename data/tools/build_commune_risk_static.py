"""Sinh lớp nguy cơ MINH HỌA cho 11 xã của S1 (F22 T006): data/reference/commune_risk_static.json.

Tâm xã mới và tên cũ lấy từ data/reference/admin_aliases.csv. Mức (``level``) là số tổng hợp đặt tay cho demo, KHÔNG phải
dự báo: xã vùng trũng Tây Hòa, Đông Hòa mà S1 có nhiều tin ngập đặt cao, xã trung du thấp. Lớp minh họa không bao giờ
được dùng để chấm (contracts/commune-risk-function.md mục 3).

Chạy ở gốc kho: ``python data/tools/build_commune_risk_static.py``
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALIASES = ROOT / "data" / "reference" / "admin_aliases.csv"
OUT = ROOT / "data" / "reference" / "commune_risk_static.json"

# Mức minh họa theo mã xã mới (tổng hợp, không phải số đo)
LEVELS = {
    "22276": 0.8,  # Xã Hòa Thịnh (Tây Hòa)
    "22285": 0.7,  # Xã Hòa Mỹ (Tây Hòa)
    "22261": 0.7,  # Phường Hòa Hiệp (Đông Hòa, ven biển)
    "22250": 0.5,  # Xã Sơn Thành (Tây Hòa)
    "22319": 0.5,  # Xã Phú Hòa 1
    "22015": 0.4,  # Phường Tuy Hòa
    "22240": 0.4,  # Phường Phú Yên
    "22147": 0.3,  # Xã Ô Loan
    "22111": 0.2,  # Xã Xuân Phước
    "22081": 0.2,  # Xã Đồng Xuân
    "22165": 0.1,  # Xã Sơn Hòa
}
_LOWER = ("Huyện ", "Thị xã ", "Thành phố ")


def _district(name: str) -> str:
    for p in _LOWER:
        if name.startswith(p):
            return p.lower() + name[len(p) :]
    return name


def build() -> dict:
    communes: dict[str, dict] = {}
    with ALIASES.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = communes.setdefault(
                r["ward_code"],
                {
                    "commune_code": r["ward_code"],
                    "commune_name": r["new_ward"],
                    "old_names": set(),
                    "lat": float(r["new_lat"]),
                    "lon": float(r["new_lon"]),
                },
            )
            c["old_names"].add(f"{r['old_ward']}, {_district(r['old_district'])}")
    missing = set(communes) ^ set(LEVELS)
    if missing:
        raise SystemExit(f"bảng mức minh họa và admin_aliases.csv lệch nhau: {sorted(missing)}")
    entries = [
        {**c, "old_names": sorted(c["old_names"]), "level": LEVELS[code]}
        for code, c in sorted(communes.items())
    ]
    return {
        "version": "minh-hoa-s1-2026.12.16",
        "kind": "minh_hoa",
        "source": "tổng hợp của đội",
        "license": "CC-BY-4.0",
        "attribution": "Dữ liệu tổng hợp cho demo, không phải dự báo",
        "data_time": "2025-11-19T18:00:00+07:00",
        "valid_from": "2025-11-19T18:00:00+07:00",
        "valid_to": "2025-11-21T06:00:00+07:00",
        "province": "Đắk Lắk",
        "entries": entries,
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"đã ghi {OUT.relative_to(ROOT)}")

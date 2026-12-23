"""Dựng lớp ranh giới xã cho tỉnh hoạt động (F08 T026) từ bộ COD-AB Việt Nam.

Nguồn: Humanitarian Data Exchange, bộ ``cod-ab-vnm`` (https://data.humdata.org/dataset/cod-ab-vnm), giấy phép CC BY-IGO 3.0,
dữ liệu gốc của Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam, đơn vị sau sắp xếp 01/7/2025, bản ngày 18/02/2026. Tải bản
GeoJSON, giải nén, rồi chạy (đọc từng dòng, không nạp cả nước vào bộ nhớ):

    cd backend && uv run --with shapely python ../data/tools/build_communes.py <vnm_admin2.geojson>

Kết quả, cùng một đầu vào thì giống hệt nhau:

* ``data/reference/communes.geojson``: các xã, phường của tỉnh hoạt động, đơn giản hóa 60 m;
* ``data/reference/communes-giap-ranh.geojson``: các xã của tỉnh khác nằm quanh địa bàn, 200 m, để biết một điểm ngoài tỉnh
  thuộc xã nào và phân biệt đất tỉnh khác với mặt biển.

Hai xã cạnh nhau dùng chung một đường ranh sau khi đơn giản hóa (``coverage_simplify``): không hở, không đè lên nhau.
Công cụ dừng với mã thoát 1 nếu số xã, mã xã hay tâm xã không khớp danh bạ địa chỉ của hệ thống. Bộ dữ liệu gốc xếp hai quần
đảo Hoàng Sa, Trường Sa ngoài các tỉnh của Việt Nam; công cụ chỉ lấy tỉnh hoạt động và các xã đất liền quanh nó, nên phần đó
không vào sản phẩm.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Iterator
from pathlib import Path

import shapely
from cuunan.geo.admin import _clean, _vau_rows
from cuunan.geo.area import operating_area
from shapely.geometry import box, mapping, shape

REFERENCE = Path(__file__).resolve().parents[1] / "reference"
M_PER_DEG = 111_320.0
OWN_TOLERANCE_M = 60.0
AROUND_TOLERANCE_M = 200.0
HEADER = {
    "source": "COD-AB Việt Nam (cod-ab-vnm), OCHA HDX; gốc: Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam",
    "url": "https://data.humdata.org/dataset/cod-ab-vnm",
    "license": "CC-BY-3.0-IGO",
    "source_date": "2026-02-18",
}


def features(path: Path) -> Iterator[dict]:
    """Tệp gốc ghi mỗi đối tượng một dòng."""
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip().rstrip(",")
            if line.startswith("{") and '"type":"Feature"' in line[:40].replace(" ", ""):
                yield json.loads(line)


def short_province(name: str) -> str:
    return _clean(name).removeprefix("tinh ").removeprefix("thanh pho ").removeprefix("tp ")


def library_units() -> dict[tuple[str, str], dict]:
    """(tỉnh, xã) đã gấp → dòng của danh bạ mà bộ giải địa chỉ dùng."""
    rows = _vau_rows(
        "SELECT ward, wardShort, wardCode, province, provinceShort, provinceCode, wardLat, wardLon FROM admin_units"
    )
    return {(_clean(r["provinceShort"]), _clean(r["wardShort"] or "")): r for r in rows}


def layer(
    found: list[dict], units: dict[tuple[str, str], dict], tolerance_m: float, grid: float
) -> list[dict]:
    geoms = shapely.coverage_simplify([shape(f["geometry"]) for f in found], tolerance_m / M_PER_DEG)
    geoms = shapely.set_precision(geoms, grid, mode="pointwise")
    out = []
    for f, geom in zip(found, geoms, strict=True):
        p = f["properties"]
        unit = units.get((short_province(p["adm1_name"]), _clean(p["adm2_name"])))
        if unit is None or not geom.is_valid:
            sys.exit(f"không khớp danh bạ hoặc đa giác hỏng: {p['adm2_name']}, {p['adm1_name']}")
        properties = {
            "commune_code": str(unit["wardCode"]),
            "name": unit["ward"],
            "province": unit["province"],
            "province_code": str(unit["provinceCode"]),
            "area_km2": round(float(p["area_sqkm"]), 2),
        }
        centre = shapely.Point(float(unit["wardLon"]), float(unit["wardLat"]))
        out.append(
            {"properties": properties, "geometry": mapping(geom), "centre_inside": geom.contains(centre)}
        )
    return sorted(out, key=lambda x: x["properties"]["commune_code"])


def write(path: Path, items: list[dict], tolerance_m: float, source_sha256: str, retrieved_at: str) -> None:
    head = {
        "type": "FeatureCollection",
        **HEADER,
        "retrieved_at": retrieved_at,
        "source_sha256": source_sha256,
        "simplify_m": tolerance_m,
    }
    compact = {"ensure_ascii": False, "separators": (",", ":")}
    lines = ",\n".join(
        json.dumps({"type": "Feature", "properties": x["properties"], "geometry": x["geometry"]}, **compact)
        for x in items
    )
    text = json.dumps(head, ensure_ascii=False)[:-1] + ', "features": [\n' + lines + "\n]}\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{path.name}: {len(items)} xã, {path.stat().st_size // 1024} KB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, help="vnm_admin2.geojson của bộ cod-ab-vnm")
    parser.add_argument(
        "--province", action="append", help="tỉnh hoạt động, mặc định Đắk Lắk; ghi nhiều lần được"
    )
    parser.add_argument("--retrieved-at", required=True, help="ngày tải, dạng 2026-12-23")
    args = parser.parse_args()
    provinces = {short_province(p) for p in args.province or ["Đắk Lắk"]}
    zone = shapely.union_all([box(b[1], b[0], b[3], b[2]) for b in operating_area(provinces).boxes])
    own, around = [], []
    for f in features(args.source):
        if short_province(f["properties"]["adm1_name"]) in provinces:
            own.append(f)
        elif shape(f["geometry"]).intersects(zone):
            around.append(f)

    units = library_units()
    expected = {str(r["wardCode"]) for (p, _), r in units.items() if p in provinces and r["ward"]}
    items = layer(own, units, OWN_TOLERANCE_M, 1e-5)
    codes = [x["properties"]["commune_code"] for x in items]
    if len(codes) != len(set(codes)) or set(codes) != expected:
        sys.exit(f"số xã không khớp danh bạ: {len(codes)} đa giác, {len(expected)} xã")
    if stray := [x["properties"]["name"] for x in items if not x["centre_inside"]]:
        sys.exit(f"tâm xã của danh bạ nằm ngoài đa giác cùng mã: {stray}")

    digest = hashlib.sha256(args.source.read_bytes()).hexdigest()
    write(REFERENCE / "communes.geojson", items, OWN_TOLERANCE_M, digest, args.retrieved_at)
    write(
        REFERENCE / "communes-giap-ranh.geojson",
        layer(around, units, AROUND_TOLERANCE_M, 1e-4),
        AROUND_TOLERANCE_M,
        digest,
        args.retrieved_at,
    )


if __name__ == "__main__":
    main()

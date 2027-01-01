"""Dựng lớp ngập quan trắc của S1 từ sản phẩm Copernicus EMSR848, AOI17 Tuy Hòa (F10 T030, research.md R-05).

Nguồn: gói ``AOI17_DEL_PRODUCT.zip`` của kích hoạt EMSR848 (https://mapping.emergency.copernicus.eu/activations/EMSR848/),
sản phẩm phân định ngập đầu tiên, lấy từ ảnh Sentinel-1. Công cụ đọc thẳng trong tệp zip, không giải nén, không gọi mạng:

    cd backend && uv run python ../data/tools/build_flood_layer.py <AOI17_DEL_PRODUCT.zip>

Ra ``data/reference/flood_zones_emsr848.geojson``; cùng đầu vào thì cùng tệp từng byte. Công cụ dừng với mã thoát 1 khi:

* ảnh sau sự kiện không phải Sentinel-1 hay Sentinel-2 (hai gói theo dõi MONIT01, MONIT02 dùng ảnh thương mại, đội không dùng);
* vùng ngập không do quan sát ảnh mà ra (``modelledEvent``, ``floodDepth`` là mô hình, không phải quan trắc);
* thời điểm ảnh không ghi rõ là giờ UTC.

Sông hồ thường ngày: trong gói không có lớp thủy văn nào để trừ. Chính nơi cấp đã trừ: bảng tổng hợp và bản đồ của sản phẩm
ghi vùng ngập là "water observed in the most recent satellite imagery, excluding permanent water". Công cụ không trừ thêm.

Ảnh radar hay sót nước trong khu dân cư và dưới tán cây (ghi trên bản đồ của sản phẩm), nên điểm trong vùng phủ mà ngoài mọi
đa giác vẫn có thể đang ngập. Hệ thống không được đọc đó là "không ngập".
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import shapely
from shapely.geometry import Polygon, box, mapping, shape
from shapely.geometry.base import BaseGeometry

OUT = Path(__file__).resolve().parents[1] / "reference" / "flood_zones_emsr848.geojson"
# Khung địa bàn S1, cùng số với BBOX của check_scenario.py: (tây, nam, đông, bắc)
S1_FRAME = (108.6, 12.6, 109.6, 13.9)
OPEN_SENSORS = ("Sentinel-1", "Sentinel-2")
PRODUCT = re.compile(r"^(?:.*/)?(EMSR\d+)_AOI(\d+)_(\w+?)_observedEventA_v(\d+)\.json$")
MAX_MEMBER = 200_000_000  # tệp tải về là dữ liệu không tin cậy: không bung tệp quá lớn vào bộ nhớ

RMSE_M = 40.0  # sai số vị trí nơi cấp công bố (siêu dữ liệu của observedEventA)
MIN_HOLE_M2 = 2500.0  # đơn vị nhỏ nhất nơi cấp vẽ (MMU): lỗ nhỏ hơn mức này là nhiễu điểm ảnh
TOLERANCE_M = 20.0  # đơn giản hóa bằng nửa sai số vị trí của chính sản phẩm
GRID_DEG = 1e-5  # tọa độ ghi 5 chữ số thập phân, khoảng 1,1 m
M_LAT, M_LON = 110_574.0, 111_320.0  # như cuunan.domain.planar

TERMS_URL = "https://mapping.emergency.copernicus.eu/terms-and-conditions/"


class SourceError(ValueError):
    """Gói tải về không phải sản phẩm được phép dùng, hoặc khác dạng đã biết."""


def _read(zf: zipfile.ZipFile, name: str) -> bytes:
    info = zf.getinfo(name)
    if info.file_size > MAX_MEMBER:
        raise SourceError(f"{name} lớn bất thường ({info.file_size} byte)")
    return zf.read(info)


def dbf_rows(raw: bytes) -> list[dict[str, str]]:
    """Bảng dBASE nhỏ kèm shapefile (chỉ trường chữ)."""
    count, header, size = struct.unpack("<IHH", raw[4:12])
    fields, at = [], 32
    while raw[at] != 0x0D:
        fields.append((raw[at : at + 11].split(b"\0")[0].decode("ascii"), raw[at + 16]))
        at += 32
    rows = []
    for i in range(count):
        pos, row = header + i * size + 1, {}
        for name, length in fields:
            row[name] = raw[pos : pos + length].decode("utf-8", "replace").strip()
            pos += length
        rows.append(row)
    return rows


def image_of(features: list[dict[str, Any]], sources: list[dict[str, str]]) -> tuple[str, datetime]:
    """(cảm biến, thời điểm ảnh UTC) của vùng ngập; ``SourceError`` khi không phải ảnh mở hay không phải quan sát."""
    ids = {str(f["properties"].get("dmg_src_id")) for f in features}
    if any("model" in str(f["properties"].get("det_method", "")).lower() for f in features):
        raise SourceError("vùng ngập lấy từ mô hình, không phải quan sát ảnh")
    rows = [r for r in sources if r.get("src_id") in ids]
    if len(ids) != 1 or len(rows) != 1:
        raise SourceError(f"vùng ngập phải từ đúng một ảnh, thấy mã nguồn {sorted(ids)}")
    sensor, day, clock = rows[0]["source_nam"], rows[0]["src_date"], rows[0]["source_tm"]
    if sensor not in OPEN_SENSORS:
        raise SourceError(f"ảnh {sensor} không phải ảnh mở của Copernicus: đội không dùng")
    if rows[0].get("eventphase") != "Post-event":
        raise SourceError(f"ảnh {sensor} không phải ảnh sau khi xảy ra sự kiện")
    if not re.fullmatch(r"T\d\d:\d\d:\d\dZ", clock):
        raise SourceError(f"thời điểm ảnh {clock!r} không ghi rõ giờ UTC")
    return sensor, datetime.strptime(day + clock, "%d/%m/%YT%H:%M:%SZ").replace(tzinfo=UTC)


def _polygons(geom: BaseGeometry) -> list[Polygon]:
    return [g for g in shapely.get_parts(geom) if g.geom_type == "Polygon" and not g.is_empty]


def _scale(geom: BaseGeometry, kx: float, ky: float) -> BaseGeometry:
    return shapely.transform(geom, lambda c: c * [kx, ky])


def simplify_zones(zones: list[Polygon], tolerance_m: float, kx: float, ky: float) -> list[Polygon]:
    """Đơn giản hóa từng đa giác trong tọa độ mét, giữ mọi lỗ từ ``MIN_HOLE_M2`` trở lên, làm tròn mà vẫn hợp lệ."""
    out: list[Polygon] = []
    for zone in zones:
        flat = _scale(zone, kx, ky)
        kept = Polygon(flat.exterior, [h for h in flat.interiors if Polygon(h).area >= MIN_HOLE_M2])
        slim = shapely.simplify(kept, tolerance_m, preserve_topology=True)
        out += _polygons(shapely.set_precision(_scale(slim, 1 / kx, 1 / ky), GRID_DEG))
    return [shapely.normalize(p) for p in out]


def error_report(before: list[Polygon], after: list[Polygon], kx: float, ky: float) -> dict[str, float]:
    """Đơn giản hóa làm sai bao nhiêu: mét (khoảng lệch lớn nhất của đường bờ) và phần trăm diện tích."""
    a = shapely.union_all([_scale(p, kx, ky) for p in before])
    b = shapely.union_all([_scale(p, kx, ky) for p in after])
    kept = [
        ring
        for p in (_scale(p, kx, ky) for p in before)
        for ring in [p.exterior, *(h for h in p.interiors if Polygon(h).area >= MIN_HOLE_M2)]
    ]
    shore = b.boundary
    shapely.prepare(shore)
    points = shapely.points(shapely.get_coordinates(kept))
    return {
        "max_shift_m": round(float(shapely.distance(points, shore).max()), 1),
        "area_km2_source": round(a.area / 1e6, 2),
        "area_km2": round(b.area / 1e6, 2),
        "area_disagree_pct": round(100 * a.symmetric_difference(b).area / a.area, 2),
    }


def _ring(coords: Any) -> list[list[float]]:
    return [[round(x, 5), round(y, 5)] for x, y in coords]


def build(raw_zip: Path, *, frame: tuple[float, float, float, float] = S1_FRAME) -> dict[str, Any]:
    with zipfile.ZipFile(raw_zip) as zf:
        found = [m for n in zf.namelist() if (m := PRODUCT.match(n))]
        if len(found) != 1:
            raise SourceError("không thấy đúng một lớp observedEventA trong gói")
        emsr, aoi, kind, version = found[0].groups()
        if "MONIT" in kind:
            raise SourceError(f"{kind} là sản phẩm theo dõi từ ảnh thương mại: đội không dùng")
        stem = found[0][0].removesuffix(f"observedEventA_v{version}.json")
        wet = json.loads(_read(zf, found[0][0]))["features"]
        area = json.loads(_read(zf, f"{stem}areaOfInterestA_v{version}.json"))["features"]
        sensor, taken = image_of(wet, dbf_rows(_read(zf, f"{stem}source_v{version}.dbf")))

    coverage = shapely.intersection(shapely.union_all([shape(f["geometry"]) for f in area]), box(*frame))
    lat0 = (coverage.bounds[1] + coverage.bounds[3]) / 2
    kx, ky = M_LON * math.cos(math.radians(lat0)), M_LAT
    source = [
        p for f in wet for g in _polygons(shape(f["geometry"])) for p in _polygons(g.intersection(coverage))
    ]
    zones = simplify_zones(source, TOLERANCE_M, kx, ky)
    if not zones or not all(z.is_valid for z in zones):
        raise SourceError("đa giác ngập rỗng hoặc hỏng sau khi đơn giản hóa")
    zones.sort(key=lambda p: (-round(p.area, 12), p.bounds))
    attribution = (
        f"Copernicus Emergency Management Service (© Liên minh châu Âu, {taken.year}), {emsr} AOI{aoi},"
        " đã cắt và đơn giản hóa"
    )
    props = {
        "source": f"copernicus_{emsr}_aoi{aoi}_{sensor}".lower().replace("-", ""),
        "source_type": "quan_trac",
        "provider": f"Copernicus EMS {emsr}, {sensor}",
        "captured_at": taken.isoformat(),
        "attribution": attribution,
    }
    return {
        "type": "FeatureCollection",
        "name": f"{emsr} AOI{aoi} flood extent, {sensor}, {taken:%Y-%m-%dT%H:%MZ}",
        "description": "Vùng nước quan sát được trên ảnh vệ tinh, không gồm sông hồ thường ngày. Chỉ để tham khảo, nơi cấp"
        " không bảo đảm. Ảnh radar hay sót nước trong khu dân cư và dưới tán cây: ngoài các vùng này không có nghĩa là"
        " không ngập. Ngoài vùng phủ là không có ảnh.",
        "source_url": f"https://mapping.emergency.copernicus.eu/activations/{emsr}/",
        "terms_url": TERMS_URL,
        "attribution": attribution,
        "generated_by": "data/tools/build_flood_layer.py",
        "source_sha256": hashlib.sha256(raw_zip.read_bytes()).hexdigest(),
        "position_rmse_m": RMSE_M,
        "simplify": {
            "tolerance_m": TOLERANCE_M,
            "min_hole_m2": MIN_HOLE_M2,
            **error_report(source, zones, kx, ky),
        },
        "coverage": {
            "type": "Polygon",
            "coordinates": [_ring(shapely.normalize(coverage).exterior.coords)],
        },
        "features": [
            {
                "type": "Feature",
                "properties": {"zone_id": f"{emsr}-{aoi}-{i:03d}", **props},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [_ring(r) for r in mapping(p)["coordinates"]],
                },
            }
            for i, p in enumerate(zones, start=1)
        ],
    }


def write(layer: dict[str, Any], out: Path) -> None:
    """Mỗi vùng một dòng: tệp nhỏ mà ``git diff`` vẫn đọc được."""
    head = {k: v for k, v in layer.items() if k != "features"}
    lines = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in layer["features"])
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "features": [\n' + lines + "\n ]\n}\n"
    out.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Dựng lớp ngập quan trắc của S1 từ gói EMSR848 AOI17")
    ap.add_argument("zip", type=Path)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    try:
        layer = build(args.zip)
    except (SourceError, KeyError, zipfile.BadZipFile) as exc:
        print(f"Không dựng được lớp ngập: {exc}", file=sys.stderr)
        return 1
    write(layer, args.out)
    counts = [sum(len(r) for r in f["geometry"]["coordinates"]) for f in layer["features"]]
    print(
        f"{args.out.name}: {len(counts)} vùng, {sum(counts)} đỉnh, vùng nhiều nhất {max(counts)} đỉnh,"
        f" {sum(c > 500 for c in counts)} vùng trên 500 đỉnh, {args.out.stat().st_size // 1024} KB"
    )
    print(f"ảnh {layer['features'][0]['properties']['captured_at']}, {layer['simplify']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Lớp biển và sông hồ cho màn 3D Đông Hòa: ảnh hai kênh (đỏ: biển, lục: sông, hồ, ao).

Dùng để không trồng cây, phủ cỏ trên mặt nước và để vẽ mặt biển. Kèm bien-xa.png: chỉ có biển, thô hơn nhưng rộng 140 km,
để nhìn xa mặt biển chạy tới chân trời theo đúng đường bờ. Nguồn: Overture Maps, chủ đề base (ODbL).
Chạy: python -X utf8 data/tools/build_bien_song_3d.py <water.parquet, tọa độ EPSG:3857>
Cần duckdb (kèm spatial), shapely, numpy, pillow; không thuộc phụ thuộc của backend.
"""

import json
import math
import sys
from pathlib import Path

import duckdb
import numpy as np
import shapely
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/dong-hoa"
FINE = 2  # vẽ to gấp đôi rồi thu lại cho mép bờ mịn

meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
lon, lat = meta["origin"]
R = 6378137.0
K = math.cos(math.radians(lat))
OX, OY = R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

c = duckdb.connect()
c.execute("install spatial; load spatial; set memory_limit='1500MB'; set threads=2")


def water(left: float, top: float, side: int, size: int) -> tuple[Image.Image, Image.Image]:
    """Biển và sông hồ trong khung vuông `side` mét, ảnh `size` điểm mỗi cạnh."""
    w, s = OX + left / K, OY + (top - side) / K
    e, n = w + side / K, OY + top / K
    env = f"ST_MakeEnvelope({w},{s},{e},{n})"
    rows = c.execute(
        f"select class, ST_AsWKB(geometry) from '{Path(sys.argv[1]).as_posix()}' where ST_Intersects_Extent(geometry, {env})"
    ).fetchall()
    big = size * FINE
    box = shapely.box(w, s, e, n)
    masks = {True: Image.new("L", (big, big)), False: Image.new("L", (big, big))}

    def px(ring) -> list[tuple[float, float]]:
        a = np.asarray(ring.coords)
        x = ((a[:, 0] - OX) * K - left) / side * big
        y = (top - (a[:, 1] - OY) * K) / side * big
        return list(zip(x.tolist(), y.tolist(), strict=True))

    for kind, wkb in rows:
        shape = shapely.make_valid(shapely.from_wkb(bytes(wkb))).intersection(box)
        for poly in (p for p in shapely.get_parts(shape) if p.geom_type == "Polygon"):
            # Vẽ từng mảng riêng rồi gộp, để lỗ (đảo) của mảng này không xóa mảng khác.
            one = Image.new("L", (big, big))
            draw = ImageDraw.Draw(one)
            draw.polygon(px(poly.exterior), fill=255)
            for hole in poly.interiors:
                draw.polygon(px(hole), fill=0)
            masks[kind == "ocean"].paste(255, mask=one)
    return tuple(masks[k].resize((size, size), Image.Resampling.BOX) for k in (True, False))


near = (meta["extent"][0], 20_000, 40_000)
far = (-68_000, 70_000, 140_000)
sea, fresh = water(*near, 3072)
Image.merge("RGB", (sea, fresh, Image.new("L", sea.size))).save(OUT / "bien-song.png", optimize=True)
wide, _ = water(*far, 1024)
wide.save(OUT / "bien-xa.png", optimize=True)
meta["sea"] = {"box": [round(near[0], 2), near[1], near[2]], "far": list(far)}
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(
    "biển",
    round(np.asarray(sea).mean() / 255, 3),
    "sông hồ",
    round(np.asarray(fresh).mean() / 255, 4),
    "biển xa",
    round(np.asarray(wide).mean() / 255, 3),
)

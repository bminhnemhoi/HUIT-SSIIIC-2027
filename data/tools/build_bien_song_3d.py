"""Lớp biển và sông hồ cho màn 3D Đông Hòa: ảnh hai kênh (đỏ: biển, lục: sông, hồ, ao).

Dùng để không trồng cây, phủ cỏ trên mặt nước và để vẽ mặt biển. Nguồn: Overture Maps, chủ đề base (ODbL).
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
SIZE = 3072  # điểm ảnh mỗi cạnh
FINE = 2  # vẽ to gấp đôi rồi thu lại cho mép bờ mịn
SIDE_M = 40_000

meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
lon, lat = meta["origin"]
R = 6378137.0
K = math.cos(math.radians(lat))
OX, OY = R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
left, top = meta["extent"][0], SIDE_M / 2

c = duckdb.connect()
c.execute("install spatial; load spatial; set memory_limit='1500MB'; set threads=2")
w, s = OX + left / K, OY + (top - SIDE_M) / K
env = f"ST_MakeEnvelope({w},{s},{w + SIDE_M / K},{OY + top / K})"
rows = c.execute(
    f"select class, ST_AsWKB(geometry) from '{Path(sys.argv[1]).as_posix()}' where ST_Intersects_Extent(geometry, {env})"
).fetchall()

big = SIZE * FINE
box = shapely.box(w, s, w + SIDE_M / K, OY + top / K)
masks = {True: Image.new("L", (big, big)), False: Image.new("L", (big, big))}


def px(ring) -> list[tuple[float, float]]:
    a = np.asarray(ring.coords)
    x = ((a[:, 0] - OX) * K - left) / SIDE_M * big
    y = (top - (a[:, 1] - OY) * K) / SIDE_M * big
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

sea, fresh = (masks[k].resize((SIZE, SIZE), Image.Resampling.BOX) for k in (True, False))
Image.merge("RGB", (sea, fresh, Image.new("L", (SIZE, SIZE)))).save(OUT / "bien-song.png", optimize=True)
meta["sea"] = {"box": [round(left, 2), round(top, 2), SIDE_M]}
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("biển", round(np.asarray(sea).mean() / 255, 3), "sông hồ", round(np.asarray(fresh).mean() / 255, 4))

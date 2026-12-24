"""Hằng số và hàm dùng chung cho bộ ô 3D cả nước."""
import math
import os
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("KAIROS_GEO", "C:/Users/Towfienes/kairos-geo"))
SRC, OUT = ROOT / "src", ROOT / "out"
RELEASE = "2026-12-16.0"
# Khung tải (tây, nam, đông, bắc): đất liền và đảo ven bờ; Hoàng Sa; Trường Sa.
BOXES = [(102.1, 8.3, 109.6, 23.45), (111.0, 15.6, 113.0, 17.2), (109.6, 6.8, 117.9, 11.6)]
# Vành ngoài biên giới phía tây và bắc, chỉ dùng cho địa hình mức thấp: nhìn xa từ Lai Châu, Cao Bằng không lộ mép dữ liệu.
RIM = [(100.1, 17.1, 102.15, 24.9), (102.1, 23.4, 109.9, 24.9)]
R = 6378137.0
HALF = math.pi * R


def merc(lon, lat):
    return np.radians(lon) * R, np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) * R


def lonlat(x, y):
    return np.degrees(np.asarray(x) / R), np.degrees(2 * np.arctan(np.exp(np.asarray(y) / R)) - np.pi / 2)


def tile_range(box, z):
    """(x đầu, y đầu, x cuối, y cuối) của khung lon/lat ở mức z."""
    size = 2 * HALF / 2**z
    x0, y0 = merc(box[0], box[1])
    x1, y1 = merc(box[2], box[3])
    return int((x0 + HALF) // size), int((HALF - y1) // size), int((x1 + HALF) // size), int((HALF - y0) // size)


class TileStore:
    """Gom ô vào tệp tạm rồi ghi PMTiles xếp theo mã ô (clustered), để máy chủ tĩnh phục vụ bằng HTTP Range."""

    def __init__(self, path):
        self.path, self.tmp, self.index = Path(path), Path(str(path) + ".tmp"), []
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.f = self.tmp.open("wb")

    def add(self, z, x, y, data):
        from pmtiles.tile import zxy_to_tileid

        self.index.append((zxy_to_tileid(z, x, y), self.f.tell(), len(data)))
        self.f.write(data)

    def close(self, tile_type, compression, box, zmin, zmax, metadata):
        from pmtiles.writer import Writer

        self.f.close()
        self.index.sort()
        part = Path(str(self.path) + ".part")
        with self.tmp.open("rb") as src, part.open("wb") as dst:
            w = Writer(dst)
            for tid, off, n in self.index:
                src.seek(off)
                w.write_tile(tid, src.read(n))
            e7 = [round(v * 1e7) for v in box]
            w.finalize({"tile_type": tile_type, "tile_compression": compression, "min_zoom": zmin, "max_zoom": zmax,
                        "min_lon_e7": e7[0], "min_lat_e7": e7[1], "max_lon_e7": e7[2], "max_lat_e7": e7[3], "center_zoom": zmin,
                        "center_lon_e7": (e7[0] + e7[2]) // 2, "center_lat_e7": (e7[1] + e7[3]) // 2}, metadata)
        part.replace(self.path)
        self.tmp.unlink()
        sizes = np.array([n for _, _, n in self.index])
        print(f"{self.path.name}: {len(sizes)} ô, {self.path.stat().st_size / 1e6:.1f} MB, ô lớn nhất {sizes.max() / 1024:.0f} KB, trung vị {np.median(sizes) / 1024:.2f} KB", flush=True)


def vn_tiles(z, buffer_m=0):
    """Ô mức z chạm Việt Nam (đất liền và đảo theo ranh giới tỉnh, nới buffer_m mét). Trả hai mảng: ô chạm, ô nằm trọn trong một tỉnh."""
    import geopandas as gpd
    import shapely

    cache = SRC / "stage" / f"vn_tiles_{z}_{buffer_m}.npz"
    if cache.exists():
        d = np.load(cache)
        return d["touch"], d["inside"]
    size = 2 * HALF / 2**z
    touch, inside = [], []
    for g in gpd.read_parquet(SRC / "stage" / "provinces.parquet").geometry:
        for p in shapely.get_parts(g):
            if buffer_m:
                p = p.simplify(buffer_m / 20).buffer(buffer_m)
            shapely.prepare(p)
            x0, y0, x1, y1 = p.bounds
            tx, ty = np.meshgrid(np.arange(int((x0 + HALF) // size), int((x1 + HALF) // size) + 1),
                                 np.arange(int((HALF - y1) // size), int((HALF - y0) // size) + 1))
            tx, ty = tx.ravel(), ty.ravel()
            b = shapely.box(tx * size - HALF, HALF - (ty + 1) * size, (tx + 1) * size - HALF, HALF - ty * size)
            hit = shapely.intersects(p, b)
            full = hit & shapely.contains_properly(p, b)
            touch.append(np.c_[tx, ty][hit])
            inside.append(np.c_[tx, ty][full])
    touch, inside = np.unique(np.concatenate(touch), axis=0), np.unique(np.concatenate(inside), axis=0)
    np.savez(cache, touch=touch, inside=inside)
    return touch, inside


def region_box(name):
    """Khung lon/lat của một vùng: 'ca-nuoc' hoặc danh sách mã tỉnh nối bằng dấu phẩy, ví dụ '66' là Đắk Lắk."""
    import geopandas as gpd

    if name == "ca-nuoc":
        return min(b[0] for b in BOXES), min(b[1] for b in BOXES), max(b[2] for b in BOXES), max(b[3] for b in BOXES)
    g = gpd.read_parquet(SRC / "stage" / "provinces_ll.parquet")
    return tuple(float(v) for v in g[g.code.isin(name.split(","))].total_bounds)

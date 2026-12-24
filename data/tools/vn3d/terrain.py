"""Địa hình: src/dem/*.tif (Copernicus GLO-30) -> terrain.pmtiles, ô terrarium PNG 256 px, z5-z12, độ cao thật (không phóng, không làm trơn).

  python terrain.py [vùng] [thư mục ra]
cao = R*256 + G + B/256 - 32768 (m), bước 1/16 m. z12 lấy mẫu song tuyến từ nguồn 30 m; mức thấp hơn là trung bình 2x2 của mức trên.
Biển và nơi GLO-30 không có tệp: 0. GLO-30 là mô hình BỀ MẶT (gồm tán cây, mái nhà), cao độ theo EGM2008.
"""
import io
import sys
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from common import BOXES, HALF, OUT, SRC, TileStore, lonlat, region_box, tile_range
from PIL import Image

ZMIN, ZMAX, ROOT_Z = 5, 12, 8
SEA = set((SRC / "dem" / "khong-co.txt").read_text().split()) if (SRC / "dem" / "khong-co.txt").exists() else set()
cache, lock, KEEP = OrderedDict(), threading.Lock(), 14


def cell(lat, lon):
    """Mảng 3600x3600 của ô (hàng 0 ở vĩ độ lat+1, cột 0 ở kinh độ lon), None nếu là biển."""
    with lock:
        if (lat, lon) in cache:
            cache.move_to_end((lat, lon))
            return cache[lat, lon]
        p, a = SRC / "dem" / f"N{lat:02d}E{lon:03d}.tif", None
        if p.exists():
            with rasterio.open(p) as d:
                assert d.shape == (3600, 3600) and abs(d.transform.c - (lon - 1 / 7200)) < 1e-6 and abs(d.transform.f - (lat + 1 + 1 / 7200)) < 1e-6
                a = d.read(1)
        elif p.stem not in SEA:
            raise SystemExit(f"thiếu {p.name}: chạy fetch_dem.py cho xong (chỉ ô có trong khong-co.txt mới được coi là biển)")
        cache[lat, lon] = a
        while len(cache) > KEEP:
            cache.popitem(last=False)
        return a


def grid(rows, cols):
    """Đọc cửa sổ chữ nhật trên lưới giây cung toàn cục: hàng = (90 - vĩ độ)*3600, cột = kinh độ*3600."""
    out = np.zeros((len(rows), len(cols)), "f4")
    rc, cc = rows // 3600, cols // 3600
    for r in np.unique(rc):
        for c in np.unique(cc):
            a = cell(89 - int(r), int(c))
            if a is not None:
                ir, ic = np.flatnonzero(rc == r), np.flatnonzero(cc == c)
                out[np.ix_(ir, ic)] = a[np.ix_(rows[ir] % 3600, cols[ic] % 3600)]
    return out


def sample(lon, lat):
    """Song tuyến trên lưới tách được: lon (cột), lat (hàng)."""
    c, r = np.asarray(lon) * 3600, (90 - np.asarray(lat)) * 3600
    c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
    rows, cols = np.arange(r0.min(), r0.max() + 2), np.arange(c0.min(), c0.max() + 2)
    g = grid(rows, cols)
    fr, fc = (r - r0)[:, None], (c - c0)[None, :]
    i, j = r0 - rows[0], c0 - cols[0]
    return (g[np.ix_(i, j)] * (1 - fr) * (1 - fc) + g[np.ix_(i, j + 1)] * (1 - fr) * fc + g[np.ix_(i + 1, j)] * fr * (1 - fc) + g[np.ix_(i + 1, j + 1)] * fr * fc)


def encode(v):
    q = np.round((v.astype("f8") + 32768) * 16).astype("u4")
    b = io.BytesIO()
    Image.fromarray(np.dstack([q >> 12, (q >> 4) & 255, (q & 15) << 4]).astype("u1")).save(b, "PNG", compress_level=8)
    return b.getvalue()


ZERO = encode(np.zeros((256, 256), "f4"))


def tile_lonlat(z, x, y):
    """Kinh độ các cột, vĩ độ các hàng: tâm điểm ảnh của ô."""
    size = 2 * HALF / 2**z
    u = (np.arange(256) + 0.5) / 256 * size
    return lonlat(-HALF + x * size + u, HALF - y * size - u)


def half(a):
    return a.reshape(256, 2, 256, 2).mean((1, 3))


def sub(z, x, y, want, out):
    """Dựng ô và mọi ô con trong want; trả mảng độ cao (None nếu toàn biển)."""
    if (z, x, y) not in want:
        return None
    if z == ZMAX:
        v = sample(*tile_lonlat(z, x, y))
        v = v if v.any() else None
    else:
        v = join([sub(z + 1, 2 * x + i, 2 * y + j, want, out) for j in (0, 1) for i in (0, 1)])
    out.append((z, x, y, ZERO if v is None else encode(v)))
    return v


def join(k):
    if all(a is None for a in k):
        return None
    k = [np.zeros((256, 256), "f4") if a is None else a for a in k]
    return half(np.block([[k[0], k[1]], [k[2], k[3]]]))


def main(region, out):
    from pmtiles.tile import Compression, TileType

    box = region_box(region)
    want = set()
    for b in BOXES if region == "ca-nuoc" else [box]:
        x0, y0, x1, y1 = tile_range(b, ZMAX)
        want |= {(ZMAX, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    for z in range(ZMAX, ZMIN, -1):
        want |= {(z - 1, x >> 1, y >> 1) for q, x, y in want if q == z}
    store, top = TileStore(out / "terrain.pmtiles"), {}
    roots = sorted((k for k in want if k[0] == ROOT_Z), key=lambda k: (k[2], k[1]))

    def run(k):
        o = []
        return k, sub(*k, want, o), o

    with ThreadPoolExecutor(4) as ex:
        for i in range(0, len(roots), 8):  # từng nhóm nhỏ để không giữ quá nhiều ô trong bộ nhớ
            for k, v, o in ex.map(run, roots[i : i + 8]):
                top[k] = v
                for t in o:
                    store.add(*t)
            print("  gốc z8", min(i + 8, len(roots)), "/", len(roots), flush=True)
    for z in range(ROOT_Z - 1, ZMIN - 1, -1):
        for k in [k for k in want if k[0] == z]:
            top[k] = join([top.get((z + 1, 2 * k[1] + i, 2 * k[2] + j)) for j in (0, 1) for i in (0, 1)])
            store.add(*k, ZERO if top[k] is None else encode(top[k]))
    store.close(TileType.PNG, Compression.NONE, box, ZMIN, ZMAX, {
        "name": "Địa hình", "encoding": "terrarium", "tileSize": 256, "exaggeration": 1,
        "attribution": "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"})


if __name__ == "__main__":
    a = sys.argv[1:] + ["ca-nuoc"][len(sys.argv) - 1 :]
    main(a[0], Path(a[1]) if len(a) > 1 else OUT)

"""Vách núi đá vôi: độ cao dốc hơn trong các vùng của da_voi.py -> vach-3.pmtiles, ô terrarium PNG 256 px, chỉ z13 và z14.

  python vach.py [thư mục ra] [tây,nam,đông,bắc]     có khung thì chỉ dựng phần chạm khung để thử. Hai tiến trình con (đổi bằng biến VACH_PROCS), mỗi cái dưới 700 MB

Số đo 30 m vuốt tròn vách đá. Ở đây mỗi điểm được so với chỗ thấp nhất và cao nhất quanh nó (ba lượt, vòng hẹp dần) rồi đổi độ cao theo CURVE: phần trên của ngọn
giữ đúng độ dốc của số đo nên đỉnh vẫn nhọn hay tròn như cũ, lưng chừng dốc nhất, chân thoải ra. Vách dốc thêm là do lưng chừng và chân thu vào, không phải do đỉnh nở
thành mặt bàn. Quanh nhà và đường giữ nguyên số đo. Đây là hình minh họa.
Ngoài vùng, và ở rìa ô, giá trị trùng với terrain.pmtiles z12 nội suy song tuyến, đúng phép mà web dùng cho ô không có trong tệp này (sharp-dem.ts).
"""
import gzip
import io
import os
import sys
import time
from collections import OrderedDict
from multiprocessing import Pool
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import shapely
import terrain
from common import HALF, OUT, SRC, TileStore, lonlat
from PIL import Image
from pmtiles.reader import MmapSource, Reader
from pmtiles.tile import Compression, TileType
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy.ndimage import (
    distance_transform_edt,
    gaussian_filter,
    label,
    map_coordinates,
    maximum_filter,
    minimum_filter,
)
from terrain import grid, half

Z, BASE, BLOCK = 14, 12, 11
PX = 2 * HALF / 2**Z / 256  # mét Mercator một điểm
PAD = 128
# Mỗi lượt: bán kính (m thật); chênh cao quanh điểm, dưới mức đầu không đổi, trên mức sau đổi hết.
PASSES = ((120, (35, 90)), (70, (30, 70)), (45, (30, 60)))
FEATHER = 350  # m, mép vùng tan dần vào trong
CLEAR = (16, 110)  # m, quanh nhà và tim đường


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def disc(r):
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    return x * x + y * y <= r * r


def curve(foot=0.2, top=1.04):
    """Độ cao mới theo độ cao cũ, cả hai 0-1. Độ dốc nhân với `foot` ở chân, `top` (không dưới 1) ở phần tư trên cùng; ở giữa vừa đủ để hai đầu đứng yên."""
    x = np.linspace(0, 1, 513)
    rise, fall = ramp(x, 0.15, 0.4), ramp(x, 0.5, 0.75)
    ends = foot * (1 - rise) + top * fall
    g = ends + (1 - ends.mean()) / (rise - fall).mean() * (rise - fall)
    y = np.r_[0, np.cumsum(g[1:] + g[:-1])]
    return x, y / y[-1]


CURVE = curve()


def around(z, r, pick):
    """Thấp nhất hoặc cao nhất trong hình tròn bán kính r: ghép từ vài hình tròn nhỏ cho nhanh."""
    s = z
    for k in np.diff(np.linspace(0, r, -(-r // 4) + 1).round().astype(int)):
        s = pick(s, footprint=disc(k))
    return gaussian_filter(s, r * 0.7)


def steepen(z, real):
    """z: độ cao đã nội suy mịn; real: số mét thật một điểm."""
    for reach, relief in PASSES:
        r = max(round(reach / real), 3)
        lo, hi = np.minimum(around(z, r, minimum_filter), z), np.maximum(around(z, r, maximum_filter), z)
        rise = np.maximum(hi - lo, 0.01)
        z = z + (lo + rise * np.interp((z - lo) / rise, *CURVE) - z) * ramp(rise, *relief)
    return z


def slope(z, real):
    gy, gx = np.gradient(z, real)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def crowns(z, src, inside, real):
    """Từng ngọn cao trên 60 m: diện tích 20% cao nhất, phần dưới 10 độ trong đó, độ dốc lưng chừng (bách phân vị 75). Trả về theo số đo và theo tệp."""
    q, out, at = round(250 / real), [], []
    near, sl = disc(q), (slope(src, real), slope(z, real))
    for i, j in np.argwhere((src == maximum_filter(src, 2 * round(200 / real) + 1)) & (inside > 0)):
        if min(i, j) < q or i >= z.shape[0] - q or j >= z.shape[1] - q or src[i, j] - src[i - q : i + q + 1, j - q : j + q + 1][near].min() < 60:
            continue
        w, row = np.s_[i - q : i + q + 1, j - q : j + q + 1], []
        for h, d in zip((src, z), sl, strict=True):
            low, top = h[w][near].min(), h[i, j]
            k = label((h[w] >= top - 0.2 * (top - low)) & near)[0]
            crown, flank = k == k[q, q], near & (h[w] > low + 0.3 * (top - low)) & (h[w] < low + 0.7 * (top - low))
            row += [crown.sum(), (d[w][crown] < 10).sum(), np.percentile(d[w][flank], 75) if flank.any() else 0]
        out.append(row)
        at.append((i, j))
    return np.array(out, "f8").reshape(-1, 6), np.array(at, int).reshape(-1, 2)


def spare_flat(v, plain, src, inside, real):
    """Ngọn nào sau khi pha quanh đường, nhà mà phần trên phẳng hơn số đo thì trả cả ngọn về `plain`, tan dần ra xung quanh."""
    for _ in range(4):
        h, at = crowns(v, src, inside, real)
        worse = at[h[:, 4] / h[:, 3] > h[:, 1] / h[:, 0] + 0.015]
        if not len(worse):
            break
        spot = np.ones(v.shape, "u1")
        spot[tuple(worse.T)] = 0
        v = plain + (v - plain) * ramp(distance_transform_edt(spot) * real, 260, 460)
    return v


def encode(v):
    """Như terrain.py nhưng bước 1/8 m: đủ mịn, tệp nhỏ hơn."""
    q = np.round((v.astype("f8") + 32768) * 8).astype("u4") * 2
    b = io.BytesIO()
    Image.fromarray(np.dstack([q >> 12, (q >> 4) & 255, (q & 15) << 4]).astype("u1")).save(b, "PNG", compress_level=9)
    return b.getvalue()


class Base:
    """Độ cao terrain.pmtiles z12, nội suy song tuyến qua cả mép ô."""

    def __init__(self, r):
        self.r, self.kept = r, OrderedDict()

    def tile(self, x, y):
        if (x, y) not in self.kept:
            b = self.r.get(BASE, x, y)
            a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), "f4") if b else None
            self.kept[x, y] = np.zeros((256, 256), "f4") if a is None else a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
            while len(self.kept) > 60:
                self.kept.popitem(last=False)
        return self.kept[x, y]

    def at(self, cols, rows):
        """cols, rows: chỉ số điểm ảnh z14 toàn cục."""
        k = 2 ** (Z - BASE)
        c, r = (cols + 0.5) / k - 0.5, (rows + 0.5) / k - 0.5
        c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
        x0, x1, y0, y1 = c0[0] // 256, (c0[-1] + 1) // 256, r0[0] // 256, (r0[-1] + 1) // 256
        g = np.block([[self.tile(x, y) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
        i, j, fr, fc = r0 - y0 * 256, c0 - x0 * 256, (r - r0)[:, None], (c - c0)[None, :]
        return (g[np.ix_(i, j)] * (1 - fc) + g[np.ix_(i, j + 1)] * fc) * (1 - fr) + (g[np.ix_(i + 1, j)] * (1 - fc) + g[np.ix_(i + 1, j + 1)] * fc) * fr


def smooth_source(lon, lat):
    """Nguồn 30 m nội suy bậc ba, không để lộ từng ô vuông 30 m."""
    c, r = lon * 3600, (90 - lat) * 3600
    rows, cols = np.arange(int(r.min()) - 4, int(r.max()) + 6), np.arange(int(c.min()) - 4, int(c.max()) + 6)
    return map_coordinates(grid(rows, cols), np.meshgrid(r - rows[0], c - cols[0], indexing="ij"), order=3, mode="nearest").astype("f4")


def house_spots(r, bx, by):
    out = []
    n = 2 ** (Z - BLOCK)
    for x in range(bx * n - 1, bx * n + n + 1):
        for y in range(by * n - 1, by * n + n + 1):
            b = r.get(Z, x, y)
            if b:
                b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
                m = int(np.frombuffer(b, "<u4", 1)[0])
                v = np.frombuffer(b, "<u2", 4 * m, 4).reshape(4, m).astype("f8")
                out.append(np.c_[(x + v[0] / 65536) * 256, (y + v[1] / 65536) * 256])
    return np.concatenate(out) if out else np.zeros((0, 2))


def reader(name):
    with (OUT / f"{name}.pmtiles").open("rb") as f:
        return Reader(MmapSource(f))  # bản ánh xạ bộ nhớ vẫn dùng được sau khi đóng tệp


def roads_in(zone):
    """Đường quanh vùng. Đọc qua duckdb có chặn bộ nhớ: nạp cả nước bằng geopandas tốn hơn 4 GB."""
    c = duckdb.connect()
    c.execute("install spatial; load spatial; set memory_limit='350MB'; set threads=2")
    file = (SRC / "stage" / "roads.parquet").as_posix()
    parts = [shapely.box(*p.bounds).buffer(600, join_style="mitre").bounds for p in shapely.get_parts(zone.buffer(500))]
    hit = " or ".join(f"ST_Intersects_Extent(geometry, ST_MakeEnvelope({','.join(map(str, p))}))" for p in parts)
    return np.array([shapely.from_wkb(bytes(r[0])) for r in c.execute(f"select ST_AsWKB(geometry) from '{file}' where {hit}").fetchall()], dtype=object)


def setup(zone, roads):
    """Đồ dùng riêng của mỗi tiến trình con."""
    global ctx
    terrain.KEEP = 4  # khối kề nhau dùng chung ô nguồn, giữ nhiều hơn chỉ tốn bộ nhớ (52 MB một ô)
    shapely.prepare(zone)
    ctx = zone, roads, shapely.STRtree(roads), Base(reader("terrain")), reader("houses")


def bake(block):
    """Dựng một ô z11: trả các ô z13, z14 đã nén và mẫu độ lệch so với số đo."""
    (bx, by), (zone, roads, tree, base, homes) = block, ctx
    n, tiles = 256 * 2 ** (Z - BLOCK), []
    cols, rows = np.arange(bx * n - PAD, (bx + 1) * n + PAD), np.arange(by * n - PAD, (by + 1) * n + PAD)
    west, north = cols[0] * PX - HALF, HALF - rows[0] * PX
    at, shape = Affine(PX, 0, west, 0, -PX, north), (len(rows), len(cols))
    inside = rasterize([zone.intersection(shapely.box(west, north - shape[0] * PX, west + shape[1] * PX, north))], shape, transform=at, dtype="u1")
    lon, lat = lonlat((cols + 0.5) * PX - HALF, HALF - (rows + 0.5) * PX)
    real = PX * np.cos(np.radians(lat.mean()))
    plain, src = base.at(cols, rows), smooth_source(lon, lat)
    # Ngoài khối này vùng còn kéo dài, nên mép khối không được coi là mép vùng.
    zone_w = ramp(distance_transform_edt(np.pad(inside, 1, mode="edge"))[1:-1, 1:-1] * real, 0, FEATHER) if not inside.all() else 1.0
    spots = np.zeros(shape, "u1")
    near = roads[tree.query(shapely.box(west, north - shape[0] * PX, west + shape[1] * PX, north))]
    if len(near):
        rasterize(near, out=spots, transform=at, all_touched=True)
    h = (house_spots(homes, bx, by) - [cols[0], rows[0]]).astype(int)
    h = h[(h >= 0).all(1) & (h[:, 0] < shape[1]) & (h[:, 1] < shape[0])]
    spots[h[:, 1], h[:, 0]] = 1
    clear = ramp(distance_transform_edt(spots == 0) * real, *CLEAR) if spots.any() else 1.0
    sharp = src + (steepen(src, real) - src) * clear
    # Biển và hồ phẳng ở nguồn: giữ phẳng.
    soft = zone_w * (src > 0.05)
    v = spare_flat(plain + (sharp - plain) * soft, plain + (src - plain) * soft, src, inside, real)
    cut = slice(PAD, -PAD)
    moved = np.abs(v - plain)[cut, cut][inside[cut, cut] > 0][::97]
    v, touched = v[cut, cut], inside[cut, cut]
    m = n // 256
    for j in range(0, m, 2):
        for i in range(0, m, 2):
            sl = np.s_[j * 256 : (j + 2) * 256, i * 256 : (i + 2) * 256]
            if not touched[sl].any():
                continue
            tiles.append((Z - 1, (bx * m + i) // 2, (by * m + j) // 2, encode(half(v[sl]))))
            for q in (0, 1):
                for p in (0, 1):
                    tiles.append((Z, bx * m + i + p, by * m + j + q, encode(v[sl][q * 256 : (q + 1) * 256, p * 256 : (p + 1) * 256])))
    return tiles, moved


def main(out, box=None):
    zone = gpd.read_parquet(SRC / "da-voi" / "vung-2.parquet").to_crs(3857).geometry.union_all()
    if box:
        zone = zone.intersection(gpd.GeoSeries([shapely.box(*box)], crs=4326).to_crs(3857)[0])
    shapely.prepare(zone)
    size = 2 * HALF / 2**BLOCK
    b = zone.bounds
    blocks = [(x, y) for y in range(int((HALF - b[3]) // size), int((HALF - b[1]) // size) + 1) for x in range(int((b[0] + HALF) // size), int((b[2] + HALF) // size) + 1)
              if zone.intersects(shapely.box(x * size - HALF, HALF - (y + 1) * size, (x + 1) * size - HALF, HALF - y * size))]
    store, moved, t0 = TileStore(out / "vach-3.pmtiles"), [], time.time()
    with Pool(int(os.environ.get("VACH_PROCS", 2)), setup, (zone, roads_in(zone))) as pool:
        for k, (tiles, d) in enumerate(pool.imap(bake, blocks, 4)):
            for t in tiles:
                store.add(*t)
            moved.append(d)
            if k % 10 == 9 or k == len(blocks) - 1:
                print(f"  khối {k + 1}/{len(blocks)}, {time.time() - t0:.0f} giây", flush=True)
    d = np.concatenate(moved)
    p50, p90, p99 = np.percentile(d, [50, 90, 99])
    print(f"đổi độ cao trong vùng (m): trung vị {p50:.1f}, 90% {p90:.1f}, 99% {p99:.1f}, lớn nhất {d.max():.1f}")
    w, s = lonlat(b[0], b[1])
    e, t = lonlat(b[2], b[3])
    store.close(TileType.PNG, Compression.NONE, [float(a) for a in (w, s, e, t)], Z - 1, Z, {
        "name": "Vách núi đá vôi (minh họa)", "encoding": "terrarium", "tileSize": 256,
        "attribution": "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. "
                       "Vùng đá vôi: © OpenStreetMap contributors (ODbL)"})


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT, [float(a) for a in sys.argv[2].split(",")] if len(sys.argv) > 2 else None)

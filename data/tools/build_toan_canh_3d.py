"""Dựng dữ liệu màn Toàn cảnh 3D (Đông Hòa, Đắk Lắk) vào web/public/geo3d/dong-hoa.

Chạy (cần mạng để uv tải thư viện, dữ liệu nguồn tải sẵn trong --src):
  uv run --no-project --with geopandas,scipy,pillow,networkx,pyogrio python data/tools/build_toan_canh_3d.py --src <thư mục>

--src gồm: overture.geojson (nhà), roads.geojson (đường), dem.npy (Copernicus GLO-30, EPSG:3857), s2.jpg (Sentinel-2),
ems_DEL_PRODUCT|DEL_MONIT01|DEL_MONIT02 (độ sâu ngập EMSR848 AOI17, các ngày 20, 22, 26/11/2025).
Nguồn, giấy phép và giới hạn: web/public/geo3d/NOTICE.md.
"""
import argparse, json, math, shutil, warnings
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, gaussian_filter, map_coordinates
from shapely import affinity
from shapely.geometry import LineString, Point

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--out", default="web/public/geo3d/dong-hoa")
a = ap.parse_args()
SRC, OUT = Path(a.src), Path(a.out)
OUT.mkdir(parents=True, exist_ok=True)

B = (109.20, 12.85, 109.42, 13.12)  # khung DEM và ảnh nền
W = (109.25, 12.90, 109.41, 13.07)  # khung nhà và nước
EX = 1.3  # phóng cao địa hình, khớp PROVINCE3D.exaggeration trong web
CLASSES = {"Below 0.50": 1, "0.50 to 1.00": 2, "1.00 to 2.00": 3, "2.00 to 4.00": 4, "Above 4.00": 5}
MID = np.array([0, 0.3, 0.75, 1.5, 3.0, 4.5])  # độ sâu vẽ cho mỗi lớp (m)
PRODUCTS = ["DEL_PRODUCT", "DEL_MONIT01", "DEL_MONIT02"]

# Hệ mét cục bộ: Web Mercator chia tỉ lệ tại gốc, đúng hệ mà lớp three.js dùng.
O = ((W[0] + W[2]) / 2, (W[1] + W[3]) / 2)
K = math.cos(math.radians(O[1]))
R = 6378137.0
mx = lambda lo: np.radians(lo) * R
my = lambda la: np.log(np.tan(np.pi / 4 + np.radians(la) / 2)) * R
OX, OY = mx(O[0]), my(O[1])
to_local = lambda g: affinity.affine_transform(g, [K, 0, 0, K, -OX * K, -OY * K])
local = lambda df: gpd.GeoSeries([to_local(g) for g in df.to_crs(3857).geometry], index=df.index)

x0, x1 = (mx(W[0]) - OX) * K, (mx(W[2]) - OX) * K
y0, y1 = (my(W[1]) - OY) * K, (my(W[3]) - OY) * K
NX = 2048
NY = round(NX * (y1 - y0) / (x1 - x0))
px = (x1 - x0) / NX

# 1. Nước: vẽ từng lớp độ sâu lên lưới khoảng 8 m rồi làm mềm bậc thang.
floods, depth = [], []
for p in PRODUCTS:
    f = gpd.read_file(SRC / f"ems_{p}/EMSR848_AOI17_{p}_floodDepthA_v1.shp", bbox=W)
    f["c"] = f["value"].map(CLASSES)
    f["geometry"] = f.buffer(0)
    f = f[~f.is_empty]
    floods.append(f[["c", "geometry"]])
    im = Image.new("F", (NX, NY), 0)
    dr = ImageDraw.Draw(im)
    for c, g in sorted(zip(f["c"], local(f)), key=lambda t: t[0]):
        for poly in getattr(g, "geoms", [g]):
            q = lambda ring: [((x - x0) / px, (y1 - y) / px) for x, y in ring.coords]
            # Lỗ trong đa giác: chỉ vẽ phần trong, lỗ giữ giá trị của lớp đã vẽ trước đó.
            m = Image.new("1", im.size, 0) if poly.interiors else None
            if m is None:
                dr.polygon(q(poly.exterior), fill=float(MID[c]))
            else:
                xs, ys = zip(*q(poly.exterior))
                bx = (max(int(min(xs)) - 1, 0), max(int(min(ys)) - 1, 0), min(int(max(xs)) + 2, NX), min(int(max(ys)) + 2, NY))
                if bx[2] <= bx[0] or bx[3] <= bx[1]:
                    continue
                m = Image.new("1", (bx[2] - bx[0], bx[3] - bx[1]), 0)
                md = ImageDraw.Draw(m)
                sh = lambda ring: [(x - bx[0], y - bx[1]) for x, y in q(ring)]
                md.polygon(sh(poly.exterior), fill=1)
                for r in poly.interiors:
                    md.polygon(sh(r), fill=0)
                im.paste(Image.new("F", m.size, float(MID[c])), bx[:2], m)
                dr = ImageDraw.Draw(im)
    d = np.asarray(im, dtype="float32")
    depth.append(gaussian_filter(d, 1.6))
    print(p, "ngập km2", round(float((d > 0).sum()) * px * px / 1e6, 1))

# 2. Địa hình: hạ nền dưới nước để mặt nước ngày 20/11 phẳng và mịn, rồi cắt ô terrarium.
dem = np.load(SRC / "dem.npy").astype("float64")
bx0, bx1, by0, by1 = mx(B[0]), mx(B[2]), my(B[1]), my(B[3])
gx = OX + (x0 + (np.arange(NX) + 0.5) * px) / K
gy = OY + (y1 - (np.arange(NY) + 0.5) * px) / K


def sample(arr, X, Y):
    c = (X - bx0) / (bx1 - bx0) * arr.shape[1] - 0.5
    r = (by1 - Y) / (by1 - by0) * arr.shape[0] - 0.5
    rr, cc = np.meshgrid(r, c, indexing="ij")
    return map_coordinates(arr, [rr, cc], order=1, mode="nearest")


dem = np.maximum(gaussian_filter(dem, 0.8), 0)
g0 = sample(dem, gx, gy)
wet = depth[0] > 0.02
s = 160 / px
norm = gaussian_filter(wet.astype("float64"), s)
surf = gaussian_filter(np.where(wet, g0 + depth[0], 0), s) / np.maximum(norm, 1e-6)
w = np.clip(gaussian_filter(binary_dilation(wet, iterations=3).astype("float64"), 4), 0, 1)
ground = np.maximum(g0 * (1 - w) + np.maximum(surf - depth[0], 0) * w, 0)

tiles = OUT / "dem"
shutil.rmtree(tiles, ignore_errors=True)
HALF, n = math.pi * R, 0
for z in range(8, 14):
    sz = 2 * HALF / 2**z
    for tx in range(int((bx0 + HALF) // sz), int((bx1 + HALF) // sz) + 1):
        for ty in range(int((HALF - by1) // sz), int((HALF - by0) // sz) + 1):
            u = (np.arange(256) + 0.5) / 256 * sz
            X, Y = -HALF + tx * sz + u, HALF - ty * sz - u
            v = sample(dem, X, Y)
            c = ((X - OX) * K - x0) / px - 0.5
            r = (y1 - (Y - OY) * K) / px - 0.5
            rr, cc = np.meshgrid(r, c, indexing="ij")
            inside = (rr >= 0) & (cc >= 0) & (rr < NY - 1) & (cc < NX - 1)
            v = np.where(inside, map_coordinates(ground, [rr, cc], order=1, mode="nearest"), v) + 32768
            d = tiles / str(z) / str(tx)
            d.mkdir(parents=True, exist_ok=True)
            Image.fromarray(np.dstack([v // 256, v % 256, (v * 256) % 256]).astype("uint8")).save(d / f"{ty}.png", optimize=True)
            n += 1
print("ô địa hình", n)

# Ảnh độ sâu: R, G, B = ba ngày, 0,02 m một nấc. Ảnh nền đất: R cao byte, G thấp byte, 0,05 m một nấc.
Image.fromarray(np.dstack([np.clip(d / 0.02, 0, 255) for d in depth]).astype("uint8")).save(OUT / "water.png", optimize=True)
g = ground[::4, ::4]
q = np.clip(g / 0.05, 0, 65535).astype("uint16")
Image.fromarray(np.dstack([q >> 8, q & 255, np.zeros_like(q)]).astype("uint8")).save(OUT / "ground.png", optimize=True)

# 3. Nhà: hình chữ nhật xoay nhỏ nhất của mỗi nền nhà.
b = gpd.read_file(SRC / "overture.geojson", bbox=W)[["geometry"]]
b = b[b.geometry.type.isin(["Polygon", "MultiPolygon"])].reset_index(drop=True)
bl = local(b)
area = bl.area
keep = area > 6
b, bl, area = b[keep].reset_index(drop=True), bl[keep].reset_index(drop=True), area[keep].reset_index(drop=True)
cen = gpd.GeoDataFrame(geometry=bl.centroid.values)
cls = []
for f in floods:
    fl = gpd.GeoDataFrame({"c": f["c"].values}, geometry=local(f).values)
    cls.append(gpd.sjoin(cen, fl, how="left", predicate="within")["c"].groupby(level=0).max().fillna(0).astype("uint8").values)
com = gpd.read_file("web/public/geo/dak-lak-communes.geojson")
ward = com[com.contains(Point(109.335, 12.978))]
cen["in"] = cen.within(local(ward).union_all())
rec = np.zeros((len(b), 5))
for i, g in enumerate(bl):
    r = list(g.minimum_rotated_rectangle.exterior.coords)
    e0, e1 = math.dist(r[0], r[1]), math.dist(r[1], r[2])
    p, q2 = (r[0], r[1]) if e0 >= e1 else (r[1], r[2])
    L, S = max(e0, e1), max(min(e0, e1), 1.5)
    k = math.sqrt(min(g.area / (L * S), 1))  # giữ đúng diện tích mái khi nền nhà không vuông
    c = g.centroid
    rec[i] = c.x, c.y, L * k, S * k, math.atan2(q2[1] - p[1], q2[0] - p[0]) % math.pi
inb = (rec[:, 0] > x0) & (rec[:, 0] < x1) & (rec[:, 1] > y0) & (rec[:, 1] < y1)
rec, area = rec[inb], area.values[inb]
cls = [c[inb] for c in cls]
ward_in = cen["in"].values[inb]
rng = np.random.default_rng(7)
# ƯỚC TÍNH: không có nguồn mở cho chiều cao; mái nhỏ 1 tầng, mái lớn 1-2 tầng.
eave = np.round(np.where(area > 110, 4.6, 3.1) + rng.uniform(-0.4, 0.6, len(area)), 1)
zg = map_coordinates(ground, [(y1 - rec[:, 1]) / px - 0.5, (rec[:, 0] - x0) / px - 0.5], order=1, mode="nearest")
order = np.lexsort((((rec[:, 0] - x0) // 600), ((rec[:, 1] - y0) // 600)))  # gom theo ô 600 m
N = len(order)
u16 = np.stack([(rec[:, 0] - x0) / (x1 - x0) * 65535, (rec[:, 1] - y0) / (y1 - y0) * 65535, rec[:, 2] / 0.02, rec[:, 3] / 0.02,
                rec[:, 4] / math.pi * 65535, zg / 0.05], 1)[order]
u8 = np.stack([eave / 0.1, cls[0], cls[1], cls[2], ward_in, rng.integers(0, 255, N)], 1)[order]
(OUT / "houses.bin").write_bytes(np.clip(np.round(u16), 0, 65535).astype("<u2").tobytes() + u8.astype("u1").tobytes())
counts = [[int(((c >= lo) & (c <= hi) & ward_in).sum()) for lo, hi in ((1, 2), (3, 3), (4, 5))] for c in cls]
print("nhà", N, "trong phường", int(ward_in.sum()), counts)

# 4. Đường: tìm tuyến tránh ngập trên đoạn ngắn 25 m; cầu không tính là ngập.
rd = gpd.read_file(SRC / "roads.geojson", bbox=W)
main = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "motorway"]
rd = rd[(rd.subtype == "road") & rd["class"].isin(main)].reset_index(drop=True)
flag = rd["road_flags"].astype(str).str.contains("bridge") if "road_flags" in rd else pd.Series(False, index=rd.index)
rl = local(rd)
G = nx.Graph()
d0 = depth[0]
for g, br in zip(rl, flag):
    for part in getattr(g, "geoms", [g]):
        pts = [tuple(np.round(c[:2], 1)) for c in part.coords]
        for p, q3 in zip(pts, pts[1:]):
            L = math.dist(p, q3)
            if L == 0:
                continue
            k = max(int(L // 25), 1)
            t = (np.arange(k) + 0.5) / k
            xs, ys = p[0] + (q3[0] - p[0]) * t, p[1] + (q3[1] - p[1]) * t
            dd = map_coordinates(d0, [(y1 - ys) / px - 0.5, (xs - x0) / px - 0.5], order=1, cval=0)
            bad = 0.0 if br else float((dd >= 0.5).mean()) * L
            G.add_edge(p, q3, l=L, bad=bad, w=(L - bad) + bad * 12)
cc = np.array(list(max(nx.connected_components(G), key=len)))


def near(lo, la):
    X, Y = (mx(lo) - OX) * K, (my(la) - OY) * K
    return tuple(cc[np.argmin((cc[:, 0] - X) ** 2 + (cc[:, 1] - Y) ** 2)])


def lonlat(p):
    X, Y = p[0] / K + OX, p[1] / K + OY
    return [round(math.degrees(X / R), 6), round(math.degrees(2 * math.atan(math.exp(Y / R)) - math.pi / 2), 6)]


src, dst = near(109.315, 13.052), near(109.335, 12.978)
routes = {}
for key, wt in (("short", "l"), ("safe", "w")):
    p = nx.shortest_path(G, src, dst, weight=wt)
    ed = [G[i][j] for i, j in zip(p, p[1:])]
    ls = LineString(p).simplify(2)
    routes[key] = {"km": round(sum(e["l"] for e in ed) / 1000, 1), "floodedKm": round(sum(e["bad"] for e in ed) / 1000, 1),
                   "line": [lonlat(c) for c in ls.coords]}
    print(key, routes[key]["km"], "km, ngập >=0,5 m:", routes[key]["floodedKm"])
rd = rd[rd["class"].isin(["trunk", "primary", "secondary", "motorway"])][["class", "geometry"]]
rd["geometry"] = rd.simplify(0.00002)
rd.to_file(OUT / "roads.geojson", driver="GeoJSON", COORDINATE_PRECISION=5)
w2 = ward[["geometry"]].copy()
w2["geometry"] = w2.simplify(0.00005)
w2.to_file(OUT / "ward.geojson", driver="GeoJSON", COORDINATE_PRECISION=5)
# Mép ảnh nền mờ dần vào nền tối để không lộ cạnh tấm ảnh.
base_img = Image.open(SRC / "s2.jpg").convert("RGB")
bw, bh = base_img.size
fx = np.minimum(np.arange(bw), np.arange(bw)[::-1]) / (0.09 * bw)
fy = np.minimum(np.arange(bh), np.arange(bh)[::-1]) / (0.09 * bh)
fade = np.clip(np.minimum(fx[None, :], fy[:, None]), 0, 1)
base_img.putalpha(Image.fromarray((fade * fade * (3 - 2 * fade) * 255).astype("uint8")))
base_img.save(OUT / "base.webp", quality=86, method=6)
json.dump({"origin": O, "extent": [x0, y0, x1, y1], "houses": N, "wardHouses": int(ward_in.sum()), "counts": counts,
           "dates": ["2025-11-20", "2025-11-22", "2025-11-26"], "baseBounds": B, "exaggeration": EX, "routes": routes},
          open(OUT / "meta.json", "w", encoding="utf-8"), separators=(",", ":"))
print("tổng MB", round(sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e6, 1))

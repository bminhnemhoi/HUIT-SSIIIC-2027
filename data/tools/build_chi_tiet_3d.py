"""Dựng lớp chi tiết gần cho màn Toàn cảnh 3D: cây và mạng đường, ghi vào web/public/geo3d/dong-hoa.

Chạy sau build_toan_canh_3d.py (dùng meta.json và water.png của nó):
  uv run --no-project --with geopandas,scipy,pillow,pyogrio,rasterio python data/tools/build_chi_tiet_3d.py --src <thư mục>

--src gồm roads.geojson (Overture). Chiều cao tán cây đọc thẳng qua mạng từ bản đồ Meta & WRI (2024), CC BY 4.0.
trees.bin: 8 byte một cây (x, y uint16 trong khung chi tiết; cao 0,1 m; bán kính tán 0,05 m; hạt; 0).
net.json: nút (mét cục bộ, số nguyên 0,1 m) và đoạn đường [nút, nút, hạng, cầu, ngập ngày 1, 2, 3 theo cm, ...điểm giữa].
"""
import argparse, json, math, os
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from scipy.spatial import cKDTree
from shapely import affinity
from shapely.geometry import Point

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--out", default="web/public/geo3d/dong-hoa")
ap.add_argument("--center", default="109.3368,12.9768", help="tâm khu chi tiết")
ap.add_argument("--half", type=float, default=1000, help="nửa cạnh khu chi tiết (m)")
a = ap.parse_args()
OUT = Path(a.out)
meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
x0, y0, x1, y1 = meta["extent"]
O = meta["origin"]
K, R = math.cos(math.radians(O[1])), 6378137.0
mx = lambda lo: math.radians(lo) * R
my = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2)) * R
OX, OY = mx(O[0]), my(O[1])
clon, clat = map(float, a.center.split(","))
cx, cy = (mx(clon) - OX) * K, (my(clat) - OY) * K
D = (cx - a.half, cy - a.half, cx + a.half, cy + a.half)

# 1. Cây: đỉnh tán trên lưới khoảng 1 m (EPSG:3857).
n = 2**9
qx, qy = int((clon + 180) / 360 * n), int((1 - my(clat) / (math.pi * R)) / 2 * n)
qk = "".join(str(((qx >> i) & 1) + 2 * ((qy >> i) & 1)) for i in range(8, -1, -1))
url = f"https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{qk}.tif"
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")
with rasterio.open("/vsicurl/" + url) as ds:
    w = from_bounds(D[0] / K + OX, D[1] / K + OY, D[2] / K + OX, D[3] / K + OY, ds.transform)
    chm = ds.read(1, window=w).astype("float32")
    res = ds.res[0] * K
    print("chm", chm.shape, "ô", round(res, 2), "m", "cao nhất", float(chm.max()), "phủ >=3 m:", round(float((chm >= 3).mean()) * 100, 1), "%")
sm = gaussian_filter(chm, 1.0)
peak = (sm == maximum_filter(sm, size=5)) & (sm >= 2.6)
r, c = np.nonzero(peak)
h = np.maximum(maximum_filter(chm, size=3)[r, c], 3)
tx, ty = D[0] + (c + 0.5) * res, D[3] - (r + 0.5) * res
order = np.argsort(-h)
tx, ty, h = tx[order], ty[order], h[order]
# Bỏ cây mọc trong nền nhà và cây quá sát nhau.
raw = (OUT / "houses.bin").read_bytes()
N = meta["houses"]
u16 = np.frombuffer(raw, "<u2", N * 6).reshape(N, 6).astype("float64")
hx, hy = x0 + u16[:, 0] / 65535 * (x1 - x0), y0 + u16[:, 1] / 65535 * (y1 - y0)
L, S, ang = u16[:, 2] * 0.02, u16[:, 3] * 0.02, u16[:, 4] / 65535 * math.pi
tree = cKDTree(np.c_[hx, hy])
keep = np.ones(len(tx), bool)
for i, ids in enumerate(tree.query_ball_point(np.c_[tx, ty], 30)):
    for j in ids:
        dx, dy = tx[i] - hx[j], ty[i] - hy[j]
        u, v = dx * math.cos(ang[j]) + dy * math.sin(ang[j]), -dx * math.sin(ang[j]) + dy * math.cos(ang[j])
        if abs(u) < L[j] / 2 + 0.6 and abs(v) < S[j] / 2 + 0.6:
            keep[i] = False
            break
tx, ty, h = tx[keep], ty[keep], h[keep]
pts, alive = cKDTree(np.c_[tx, ty]), np.ones(len(tx), bool)
for i, ids in enumerate(pts.query_ball_point(np.c_[tx, ty], 2.2)):
    if alive[i]:
        for j in ids:
            if j > i:
                alive[j] = False
tx, ty, h = tx[alive], ty[alive], h[alive]
rng = np.random.default_rng(11)
rad = np.clip(h * rng.uniform(0.26, 0.40, len(h)), 1.1, 4.2)
T = len(h)
pos = np.c_[(tx - D[0]) / (D[2] - D[0]) * 65535, (ty - D[1]) / (D[3] - D[1]) * 65535].round().astype("<u2")
rest = np.c_[np.clip(h / 0.1, 0, 255), rad / 0.05, rng.integers(0, 256, T), np.zeros(T)].astype("u1")
(OUT / "trees.bin").write_bytes(pos.tobytes() + rest.tobytes())
print("cây", T)

# 2. Mạng đường cả khung, kèm độ sâu ngập lớn nhất trên từng đoạn để tìm đường theo ngày.
water = np.asarray(Image.open(OUT / "water.png").convert("RGB")).astype("float32") * 0.02
px = (x1 - x0) / water.shape[1]
rd = gpd.read_file(Path(a.src) / "roads.geojson")
RANK = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 1, "tertiary": 2, "unclassified": 3, "residential": 3, "living_street": 4, "service": 4, "track": 5, "path": 5}
rd = rd[(rd.subtype == "road") & rd["class"].isin(RANK)].reset_index(drop=True)
bridge = rd["road_flags"].astype(str).str.contains("bridge") if "road_flags" in rd else [False] * len(rd)
node, nodes, edges = {}, [], []
use = {}
lines = []
for g, k, br in zip(rd.to_crs(3857).geometry, rd["class"], bridge):
    for part in getattr(g, "geoms", [g]):
        p = [(round((x - OX) * K, 1), round((y - OY) * K, 1)) for x, y, *_ in part.coords]
        p = [q for i, q in enumerate(p) if i == 0 or q != p[i - 1]]
        if len(p) > 1 and all(x0 < x < x1 and y0 < y < y1 for x, y in p):
            lines.append((p, RANK[k], bool(br)))
            for q in set(p):
                use[q] = use.get(q, 0) + 1
            for q in (p[0], p[-1]):
                use[q] = use.get(q, 0) + 1


def nid(p):
    if p not in node:
        node[p] = len(nodes)
        nodes.append([round(p[0] * 10), round(p[1] * 10)])
    return node[p]


def wet(p):
    q = []
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        m = max(int(math.dist((ax, ay), (bx, by)) // 8), 1)
        q += [(ax + (bx - ax) * i / m, ay + (by - ay) * i / m) for i in range(m + 1)]
    q = np.array(q)
    rc = [(y1 - q[:, 1]) / px - 0.5, (q[:, 0] - x0) / px - 0.5]
    return [int(round(float(map_coordinates(water[..., d], rc, order=1, mode="nearest").max()) * 100)) for d in range(3)]


for p, k, br in lines:
    s = 0
    for i in range(1, len(p)):
        if i == len(p) - 1 or use[p[i]] > 1:
            seg = p[s : i + 1]
            mid = [round(v * 10) for q in seg[1:-1] for v in q]
            edges.append([nid(seg[0]), nid(seg[-1]), k, int(br), *([0, 0, 0] if br else wet(seg)), *mid])
            s = i
json.dump({"nodes": nodes, "edges": edges}, open(OUT / "net.json", "w"), separators=(",", ":"))
meta["detail"] = {"bounds": [round(v, 2) for v in D], "trees": T}
json.dump(meta, open(OUT / "meta.json", "w", encoding="utf-8"), separators=(",", ":"))
print("nút", len(nodes), "đoạn", len(edges), "cầu", sum(e[3] for e in edges), "KB", (OUT / "net.json").stat().st_size // 1000, (OUT / "trees.bin").stat().st_size // 1000)

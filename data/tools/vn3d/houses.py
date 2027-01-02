"""Nhà: src/buildings/*.parquet -> houses-3.pmtiles (ô z14 nhị phân, z6-z13 bảng đếm).

  python houses.py stage [số tệp...]   đọc từng tệp nguồn, tính hình chữ nhật, ghi src/stage/houses/*.npy (chạy lại thì bỏ qua tệp đã xong)
  python houses.py tiles [vùng] [thư mục ra]

Ô z14 (gzip, little-endian): u32 n; u16[n] x, y, dài, rộng, góc; u8[n] cao, nguồn cao, hạt giống; đệm 0 tới bội số 4;
u32 m; u32[m] chỉ số; u16[m] cao thật (0,1 m) cho nhà có số liệu cao quá 25,4 m (ở mảng cao ghi 255).
  x, y: tâm, 0-65535 của ô, y từ bắc xuống nam. dài, rộng: 0,02 m thật. góc: 0-65535 = 0-pi, ngược chiều kim đồng hồ từ hướng đông.
  nguồn cao: 1 = cột height của Overture; 0 = ước tính theo số tầng nếu có, còn lại theo diện tích (minh họa).
Ô z6-z13 (gzip): u32[64*64] số nhà mỗi ô con, hàng đầu là phía bắc.
"""
import gzip
import math
import sys
import zlib
from pathlib import Path

import numpy as np
from common import HALF, OUT, SRC, TileStore, lonlat, merc, region_box, vn_tiles
from san_bai import SanBai

Z = 14
N14 = 2**Z
SIZE = 2 * HALF / N14
DT = np.dtype([("t", "<u4"), ("x", "<u2"), ("y", "<u2"), ("l", "<u2"), ("w", "<u2"), ("a", "<u2"), ("h", "<u2"), ("s", "u1"), ("r", "u1")])
STAGE = SRC / "stage" / "houses"
ISLES = 110.5  # kinh độ: phía đông là Hoàng Sa, Trường Sa
TEN = "houses-3"  # đổi số khi dựng lại để trình duyệt không dùng bản cũ trong bộ nhớ đệm


# Quanh hai cửa sông biên giới (Móng Cái, Hà Tiên) chỉ nhận nhà nằm hẳn trong ranh giới tỉnh, để không lấy nhà nước láng giềng.
BORDER = [(107.90, 21.44, 108.12, 21.70), (104.30, 10.34, 104.56, 10.55)]


def offshore(x, y):
    """Nhà nằm ngoài ranh giới tỉnh nhưng thuộc Việt Nam: ranh giới nguồn cắt sát mép nước (nhà ven biển, nhà trên bến, đất lấn biển)
    và vẽ lệch ở vài đảo. Nhận nhà cách ranh giới dưới 1 km và cách bờ biển dưới 2 km; quanh Hoàng Sa, Trường Sa dưới 5 km."""
    import geopandas as gpd
    import shapely

    lon, lat = lonlat(x, y)
    pt = shapely.points(x, y)

    def near(g, d):
        return np.isin(np.arange(len(pt)), shapely.STRtree(g).query(pt, predicate="dwithin", distance=d)[0])

    vn = shapely.get_parts(gpd.read_parquet(SRC / "stage" / "provinces.parquet").geometry.values)
    coast = gpd.read_parquet(SRC / "stage" / "coastline.parquet").geometry.values
    sea = near(vn, 1000) & near(coast, 2000)
    for w, s, e, n in BORDER:
        sea &= ~((lon > w) & (lon < e) & (lat > s) & (lat < n))
    return sea | ((lon > ISLES) & near(vn, 5000))


def rects(g):
    """Hình chữ nhật nhỏ nhất ôm nền (mét thật tại vĩ độ của nhà): tâm mercator, dài, rộng, góc; co đều để giữ đúng diện tích nền."""
    import shapely

    q = shapely.transform(g, lambda c: np.column_stack(merc(c[:, 0], c[:, 1])))
    cen = shapely.centroid(q)
    cx, cy = shapely.get_x(cen), shapely.get_y(cen)
    k = 1 / np.cosh(cy / 6378137.0)  # cos(vĩ độ)
    ring, idx = shapely.get_coordinates(shapely.get_exterior_ring(shapely.oriented_envelope(q)), return_index=True)
    first = np.searchsorted(idx, np.arange(len(g)))
    assert len(ring) == 5 * len(g) and (idx[first] == np.arange(len(g))).all()
    e0, e1 = ring[first + 1] - ring[first], ring[first + 2] - ring[first + 1]
    d0, d1 = np.hypot(*e0.T), np.hypot(*e1.T)
    e = np.where((d0 >= d1)[:, None], e0, e1)
    long, short = np.maximum(d0, d1), np.minimum(d0, d1)
    f = np.sqrt(np.minimum(shapely.area(q) / (long * short), 1)) * k
    return cx, cy, long * f, short * f, np.arctan2(e[:, 1], e[:, 0]) % math.pi, k


KHU = 300_000  # m2: khung bao lớn hơn mức này mà nền chiếm chưa tới nửa thì là đường bao khu đất, đập, không phải một căn nhà


def tach(g):
    """Nhà lớn hình gãy khúc (chữ L, chữ U, nhiều cánh) -> nhiều mảnh gần chữ nhật, vì mỗi dòng chỉ vẽ được một khối chữ nhật.
    -> (các hình, chỉ số căn gốc của từng hình); đường bao khu đất thì bỏ."""
    import shapely

    def cat(p, k2, sau):
        ring = shapely.get_coordinates(shapely.oriented_envelope(p))
        if len(ring) != 5:
            return []
        m2, khung = p.area * k2, np.hypot(*(ring[1] - ring[0])) * np.hypot(*(ring[2] - ring[1])) * k2
        if m2 < 400 or m2 >= 0.75 * khung or sau == 6:
            return [p]
        a, b, c, d = ring[:4] if np.hypot(*(ring[1] - ring[0])) >= np.hypot(*(ring[2] - ring[1])) else ring[1:5]
        u, v = (a + b) / 2, (c + d) / 2
        half = [p.intersection(shapely.Polygon(h)) for h in ([a, u, v, d], [u, b, c, v])]
        return [x for h in half for q in shapely.get_parts(h) if q.geom_type == "Polygon" and q.area * k2 > 40 for x in cat(q, k2, sau + 1)]

    q = shapely.transform(g, lambda c: np.column_stack(merc(c[:, 0], c[:, 1])))
    k2 = 1 / np.cosh(shapely.get_y(shapely.centroid(q)) / 6378137.0) ** 2
    m2 = shapely.area(q) * k2
    to = np.flatnonzero(m2 > 2000)
    khung = shapely.area(shapely.oriented_envelope(q[to])) * k2[to]
    bo = (khung > KHU) & (m2[to] < 0.5 * khung)
    gay = to[~bo & (m2[to] < 0.7 * khung)]
    giu = np.ones(len(g), bool)
    giu[to[bo]] = giu[gay] = False
    idx = np.flatnonzero(giu)
    manh, chu = [], []
    for i in gay:
        for p in shapely.get_parts(shapely.make_valid(q[i])):
            if p.geom_type == "Polygon":
                ms = cat(p, k2[i], 0)
                manh, chu = manh + ms, chu + [i] * len(ms)
    if not manh:
        return g[idx], idx
    m = shapely.transform(np.array(manh), lambda c: np.column_stack(lonlat(c[:, 0], c[:, 1])))
    return np.concatenate([g[idx], m]), np.concatenate([idx, np.array(chu)])


def unique(r):
    """Xếp theo ô và bỏ nhà trùng hẳn tâm và kích thước (nguồn có vài căn ghi hai mã); giữ căn đứng trước trong tệp."""
    r = r[np.argsort(r["t"], kind="stable")]
    a = r["t"].astype("u8") << 32 | r["x"].astype("u8") << 16 | r["y"]
    b = r["l"].astype("u4") << 16 | r["w"]
    o = np.lexsort((b, a))
    same = (a[o][1:] == a[o][:-1]) & (b[o][1:] == b[o][:-1])
    return np.delete(r, o[1:][same])


def stage(path, touch, inside):
    import geopandas as gpd
    import pyarrow.parquet as pq
    import shapely

    dst = STAGE / (path.stem + ".npy")
    if dst.exists():
        return
    prov = gpd.read_parquet(SRC / "stage" / "provinces.parquet").geometry.values
    for p in prov:
        shapely.prepare(p)
    out, seen, bad, clipped, off = [], 0, 0, 0, 0
    for b in pq.ParquetFile(path).iter_batches(150_000, columns=["id", "height", "num_floors", "geometry"]):
        g = shapely.from_wkb(b.column("geometry").to_numpy(zero_copy_only=False))
        seen += len(g)
        # Lọc sơ bằng ô z14 của tâm khung bao trước khi tính, để bỏ nhanh nhà ngoài Việt Nam.
        bb = shapely.bounds(g)
        mx, my = merc((bb[:, 0] + bb[:, 2]) / 2, (bb[:, 1] + bb[:, 3]) / 2)
        near = np.isin(((mx + HALF) // SIZE).astype("i8") * N14 + ((HALF - my) // SIZE).astype("i8"), touch)
        ok = near & (shapely.area(g) > 0)
        bad += int((near & ~ok).sum())
        g = g[ok]
        if not len(g):
            continue
        g, can = tach(g)
        cx, cy, L, W, A, _k = rects(g)
        fx, fy = (cx + HALF) / SIZE, (HALF - cy) / SIZE
        tx, ty = fx.astype("i8"), fy.astype("i8")
        t = tx * N14 + ty
        keep = np.isin(t, inside)
        edge = np.flatnonzero(~keep & np.isin(t, touch))
        for p in prov:
            if len(edge):
                hit = shapely.contains_xy(p, cx[edge], cy[edge])
                keep[edge[hit]] = True
                edge = edge[~hit]
        if len(edge):
            sea = offshore(cx[edge], cy[edge])
            keep[edge[sea]] = True
            off += int(sea.sum())
        h = b.column("height").to_numpy(zero_copy_only=False).astype("f8")[ok][can]
        fl = b.column("num_floors").to_numpy(zero_copy_only=False).astype("f8")[ok][can]
        seed = np.array([zlib.crc32(i.encode()) & 255 for i in b.column("id").to_pylist()], "u1")[ok][can]
        src = np.isfinite(h) & (h > 0)
        est = np.where(L * W > 110, 4.6, 3.1) + seed / 255 - 0.4
        est = np.where(np.isfinite(fl) & (fl > 0), fl * 3.3, est)
        r = np.zeros(len(g), DT)
        clipped += int((keep & (L > 1310.7)).sum())
        for name, v in (("t", t), ("x", np.minimum((fx - tx) * 65536, 65535)), ("y", np.minimum((fy - ty) * 65536, 65535)),
                        ("l", np.clip(np.round(L / 0.02), 1, 65535)), ("w", np.clip(np.round(W / 0.02), 1, 65535)),
                        ("a", np.round(A / math.pi * 65536) % 65536), ("h", np.clip(np.round(np.where(src, h, est) * 10), 1, 65535)), ("s", src), ("r", seed)):
            r[name] = v
        out.append(r[keep])
    r = np.concatenate(out) if out else np.zeros(0, DT)
    n = len(r)
    r = unique(r)
    tmp = dst.with_name("tmp_" + dst.name)
    np.save(tmp, r)
    tmp.replace(dst)
    print(path.stem, "nguồn trong khung", seen, "trong Việt Nam", len(r), "(ngoài ranh giới, ven biển:", off, ")", "bỏ trùng", n - len(r), "có chiều cao", int(r["s"].sum()), "hình rỗng", bad, "dài quá 1310 m", clipped, flush=True)


def encode(r):
    n = len(r)
    h = np.where(r["h"] > 254, 255, r["h"]).astype("u1")
    tall = np.flatnonzero(r["h"] > 254)
    b = np.uint32(n).tobytes() + b"".join(r[c].tobytes() for c in "xylwa") + h.tobytes() + r["s"].tobytes() + r["r"].tobytes()
    b += bytes(-len(b) % 4)
    return b + np.uint32(len(tall)).tobytes() + tall.astype("<u4").tobytes() + r["h"][tall].tobytes()


def decode(b):
    n = int(np.frombuffer(b, "<u4", 1)[0])
    r, o = np.zeros(n, DT), 4
    for c, d in (("x", "<u2"), ("y", "<u2"), ("l", "<u2"), ("w", "<u2"), ("a", "<u2"), ("h", "u1"), ("s", "u1"), ("r", "u1")):
        r[c] = np.frombuffer(b, d, n, o)
        o += n * np.dtype(d).itemsize
    o += -o % 4
    m = int(np.frombuffer(b, "<u4", 1, o)[0])
    r["h"][np.frombuffer(b, "<u4", m, o + 4)] = np.frombuffer(b, "<u2", m, o + 4 + 4 * m)
    assert o + 4 + 6 * m == len(b)
    return r


def tiles(region, out):
    from pmtiles.tile import Compression, TileType

    box = region_box(region)
    x0, y0 = merc(box[0], box[1])
    x1, y1 = merc(box[2], box[3])
    tx0, tx1, ty0, ty1 = int((x0 + HALF) // SIZE), int((x1 + HALF) // SIZE), int((HALF - y1) // SIZE), int((HALF - y0) // SIZE)
    files = [np.load(f, mmap_mode="r") for f in sorted(STAGE.glob("part-*.npy"))]
    keys = [np.array(f["t"]) for f in files]
    store, total, meas, san = TileStore(out / f"{TEN}.pmtiles"), 0, 0, SanBai()
    counts = {z: {} for z in range(6, 14)}
    # Mỗi lượt một cột ô x: các tệp đã xếp theo mã ô nên chỉ đọc đúng đoạn cần.
    for tx in range(tx0, tx1 + 1):
        cut = [(f, *np.searchsorted(k, [tx * N14 + ty0, tx * N14 + ty1 + 1])) for f, k in zip(files, keys, strict=False)]
        r = [np.array(f[a:b]) for f, a, b in cut if b > a]
        if not r:
            continue
        r = np.concatenate(r)
        r = r[np.argsort(r["t"], kind="stable")]
        r = r[san.giu(r, tx, SIZE)]
        if not len(r):
            continue
        t, start = np.unique(r["t"], return_index=True)
        for i, q in zip(t, np.split(r, start[1:]), strict=False):
            ty = int(i) % N14
            store.add(Z, tx, ty, gzip.compress(encode(q), 6, mtime=0))
            total, meas = total + len(q), meas + int(q["s"].sum())
            for z in counts:
                s = Z - z  # ô z14 nằm trong ô z, lưới con 64x64
                key = (tx >> s, ty >> s)
                a = counts[z].setdefault(key, np.zeros((64, 64), "<u4"))
                px = (((tx & ((1 << s) - 1)) * 65536 + q["x"].astype("i8")) * 64) >> (16 + s)
                py = (((ty & ((1 << s) - 1)) * 65536 + q["y"].astype("i8")) * 64) >> (16 + s)
                np.add.at(a, (py, px), 1)
    for z, d in counts.items():
        assert sum(int(a.sum()) for a in d.values()) == total
        for (x, y), a in d.items():
            store.add(z, x, y, gzip.compress(a.tobytes(), 6, mtime=0))
    store.close(TileType.UNKNOWN, Compression.GZIP, box, 6, Z, {
        "name": "Nhà", "houses": total, "measured_height": meas, "format": __doc__,
        "attribution": "Overture Maps Foundation, OpenStreetMap contributors (ODbL), Microsoft, Google"})
    print("nhà", total, "có chiều cao", meas, "bỏ vì nằm trên sân, hồ bơi, đường băng", san.bo)


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        STAGE.mkdir(parents=True, exist_ok=True)
        def code(a):
            return np.sort(a[:, 0].astype("i8") * N14 + a[:, 1])
        isle = vn_tiles(Z, 5000)[0]
        touch = code(np.unique(np.r_[vn_tiles(Z, 1000)[0], isle[isle[:, 0] > (ISLES + 180) / 360 * N14]], axis=0))
        inside = code(vn_tiles(Z)[1])
        for p in sorted((SRC / "buildings").glob("part-*.parquet")):
            if len(sys.argv) < 3 or p.stem[-3:] in sys.argv[2:]:
                stage(p, touch, inside)
    else:
        tiles((sys.argv[2:] or ["ca-nuoc"])[0], Path(sys.argv[3]) if len(sys.argv) > 3 else OUT)

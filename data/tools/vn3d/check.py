"""Kiểm bộ ô (khoảng một phút): python check.py [vùng] [thư mục ra]. Thoát mã 1 nếu sai.

Nhà: đọc lại ô z14, đếm so với src/stage/houses (đã lọc từ nguồn), dò bản ghi trùng, so bảng đếm z6-z13. Đông Hòa: so houses.bin.
Địa hình: 200 điểm ngẫu nhiên so thẳng tệp GLO-30. Đường, nước, ranh giới: giải mã ô mẫu, đếm xã, tìm Hoàng Sa và Trường Sa.
"""
import contextlib
import gzip
import io
import json
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mapbox_vector_tile
import numpy as np
import rasterio
from common import HALF, OUT, SRC, lonlat, merc, region_box, tile_range, vn_tiles
from houses import N14, SIZE, STAGE, Z, decode
from mvt import connect
from PIL import Image
from pmtiles.reader import MmapSource, Reader, all_tiles
from pmtiles.tile import zxy_to_tileid

REPO = Path(__file__).resolve().parents[3]
region = (sys.argv[1:] or ["ca-nuoc"])[0]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
bad = []


def ok(name, cond, note=""):
    print(("ĐẠT " if cond else "SAI ") + name, note, flush=True)
    if not cond:
        bad.append(name)


def pick(t, *a):
    return tuple(int(v) for v in np.percentile(t, a))


def houses():
    box = region_box(region)
    x0, y0 = merc(box[0], box[1])
    x1, y1 = merc(box[2], box[3])
    tx0, tx1, ty0, ty1 = int((x0 + HALF) // SIZE), int((x1 + HALF) // SIZE), int((HALF - y1) // SIZE), int((HALF - y0) // SIZE)
    want = 0
    for f in STAGE.glob("part-*.npy"):
        t = np.load(f, mmap_mode="r")["t"]
        tx, ty = t // N14, t % N14
        want += int(((tx >= tx0) & (tx <= tx1) & (ty >= ty0) & (ty <= ty1)).sum())
    n = dup = tall = meas = 0
    sizes, low = [], dict.fromkeys(range(6, 14), 0)
    with (out / "houses-3.pmtiles").open("rb") as f:
        for (z, _, _), b in all_tiles(MmapSource(f)):
            raw = gzip.decompress(b)
            if z < Z:
                low[z] += int(np.frombuffer(raw, "<u4").sum())
                continue
            r = decode(raw)
            sizes.append(len(b))
            n, meas, tall = n + len(r), meas + int(r["s"].sum()), tall + int((r["h"] > 254).sum())
            key = r["x"].astype("u8") << 48 | r["y"].astype("u8") << 32 | r["l"].astype("u8") << 16 | r["w"]
            dup += len(r) - len(np.unique(key))
    # houses.py còn bỏ vài nghìn căn nằm trên mặt sân, hồ bơi, đường băng (san_bai.py).
    ok("nhà: số trong ô = số trong nguồn đã lọc, trừ căn trên sân bãi", 0 <= want - n <= want * 1e-4, f"{n} / {want}, bỏ {want - n}, có chiều cao {meas}, cao trên 25,4 m {tall}")
    ok("nhà: không trùng (cùng tâm và kích thước)", dup == 0, f"{dup} bản ghi")
    ok("nhà: bảng đếm z6-z13 khớp", all(v == n for v in low.values()))
    print(f"    ô z14: {len(sizes)}, trung vị {np.median(sizes) / 1024:.1f} KB, 95% {np.percentile(sizes, 95) / 1024:.0f} KB, lớn nhất {max(sizes) / 1024:.0f} KB")


def raw_source():
    """Đếm lại thẳng từ tệp Overture (DuckDB, tâm nền nhà) tại 20 ô nằm trọn trong Việt Nam, không qua bước lọc của houses.py."""
    inside = vn_tiles(Z)[1]
    a, b = tile_range(region_box(region), Z)[:2], tile_range(region_box(region), Z)[2:]
    inside = inside[((inside >= a) & (inside <= b)).all(1)]
    with (out / "houses-3.pmtiles").open("rb") as f:
        rd = Reader(MmapSource(f))
        pick, got = [], []
        for x, y in np.random.default_rng(5).permutation(inside):
            if q := rd.get(Z, int(x), int(y)):
                pick.append((int(x), int(y)))
                got.append(len(decode(gzip.decompress(q))))
            if len(pick) == 20:
                break
    c = connect("1200MB", 4)
    cond = []
    for x, y in pick:
        (w, s) = lonlat(x * SIZE - HALF, HALF - (y + 1) * SIZE)
        (e, n) = lonlat((x + 1) * SIZE - HALF, HALF - y * SIZE)
        cond.append(f"select {x} tx, {y} ty, {w!r}::double w, {s!r}::double s, {e!r}::double e, {n!r}::double n".replace("np.float64(", "").replace(")::", "::"))
    c.execute("create table b as " + " union all ".join(cond))
    have = dict(((x, y), n) for x, y, n in c.execute(f"""select tx, ty, count(*) from (select b.*, ST_Centroid(geometry) p from read_parquet('{(SRC / "buildings" / "part-*.parquet").as_posix()}') h
        join b on h.x1>=b.w and h.x0<=b.e and h.y1>=b.s and h.y0<=b.n) where ST_X(p)>=w and ST_X(p)<e and ST_Y(p)>s and ST_Y(p)<=n group by all""").fetchall())
    d = [abs(have.get(k, 0) - g) for k, g in zip(pick, got, strict=True)]
    # Nhà lớn hình gãy khúc được tách thành nhiều mảnh (houses.tach) nên số trong ô có thể nhỉnh hơn nguồn.
    ok("nhà: 20 ô ngẫu nhiên khớp tệp nguồn thô", all(v <= max(1, 0.03 * g) for v, g in zip(d, got, strict=True)), f"{sum(got)} nhà trong ô, {sum(have.values())} trong nguồn, lệch lớn nhất {max(d)} (nhà có tâm đúng mép ô)")


def dong_hoa():
    from scipy.spatial import cKDTree

    d = REPO / "web/public/geo3d/dong-hoa"
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    raw, n = (d / "houses.bin").read_bytes(), m["houses"]
    u = np.frombuffer(raw, "<u2", n * 6).reshape(n, 6)
    ox, oy = merc(*m["origin"])
    k = math.cos(math.radians(m["origin"][1]))
    e = m["extent"]
    hx, hy = e[0] + u[:, 0] / 65535 * (e[2] - e[0]), e[1] + u[:, 1] / 65535 * (e[3] - e[1])
    got = []
    with (out / "houses-3.pmtiles").open("rb") as f:
        rd = Reader(MmapSource(f))
        X, Y = np.array(e)[[0, 2]] / k + ox, np.array(e)[[1, 3]] / k + oy
        for tx in range(int((X[0] + HALF) // SIZE), int((X[1] + HALF) // SIZE) + 1):
            for ty in range(int((HALF - Y[1]) // SIZE), int((HALF - Y[0]) // SIZE) + 1):
                if b := rd.get(Z, tx, ty):
                    r = decode(gzip.decompress(b))
                    x = ((tx + r["x"] / 65536) * SIZE - HALF - ox) * k
                    y = (HALF - (ty + r["y"] / 65536) * SIZE - oy) * k
                    got.append(np.c_[x, y, r["l"] * 0.02, r["w"] * 0.02, r["a"] / 65536 * math.pi])
    g = np.concatenate(got)
    dist, i = cKDTree(g[:, :2]).query(np.c_[hx, hy])
    hit = dist < 1
    dl, dw = np.abs(g[i, 2] - u[:, 2] * 0.02)[hit], np.abs(g[i, 3] - u[:, 3] * 0.02)[hit]
    da = np.abs(g[i, 4] - u[:, 4] / 65535 * math.pi)[hit]
    da = np.degrees(np.minimum(da, math.pi - da))
    print(f"    Đông Hòa: {n} nhà cũ, {hit.mean() * 100:.2f}% có nhà mới trong 1 m; lệch tâm trung vị {np.median(dist):.3f} m, 95% {np.percentile(dist, 95):.3f} m, lớn nhất {dist.max():.1f} m;"
          f" lệch dài 95% {np.percentile(dl, 95):.2f} m, rộng 95% {np.percentile(dw, 95):.2f} m, góc 95% {np.percentile(da, 95):.2f} độ")
    ok("nhà: khớp Đông Hòa", np.median(dist) < 0.5 and hit.mean() > 0.98)


def terrain():
    rng, cells = random.Random(7), sorted((SRC / "dem").glob("N*.tif"))
    w, s, e, n = region_box(region)
    pts, dif = [], []
    with (out / "terrain.pmtiles").open("rb") as f:
        rd = Reader(MmapSource(f))
        while len(pts) < 200:
            p = rng.choice(cells)
            lat, lon = int(p.stem[1:3]) + rng.random(), int(p.stem[4:]) + rng.random()
            if not (w < lon < e and s < lat < n):
                continue
            fx, fy = (merc(lon, lat)[0] + HALF) / (2 * HALF) * 4096, (HALF - merc(lon, lat)[1]) / (2 * HALF) * 4096
            tile = rd.get(12, int(fx), int(fy))
            if tile is None:
                continue
            # So tại đúng tâm điểm ảnh của ô, nguồn đọc song tuyến độc lập bằng rasterio.
            i, j = int(fx % 1 * 256), int(fy % 1 * 256)
            lo, la = lonlat((int(fx) + (i + 0.5) / 256) / 4096 * 2 * HALF - HALF, HALF - (int(fy) + (j + 0.5) / 256) / 4096 * 2 * HALF)
            with rasterio.open(p) as d:
                c, r = ~d.transform * (float(lo), float(la))
                c, r = c - 0.5, r - 0.5
                if not (0 <= c < 3599 and 0 <= r < 3599):
                    continue
                q = d.read(1, window=((int(r), int(r) + 2), (int(c), int(c) + 2))).astype("f8")
            a, b = r % 1, c % 1
            src = float(np.array([1 - a, a]) @ q @ np.array([1 - b, b]))
            v = np.asarray(Image.open(io.BytesIO(tile)).convert("RGB")).astype("f8")[j, i]
            pts.append(src)
            dif.append(abs(v[0] * 256 + v[1] + v[2] / 256 - 32768 - src))
        sizes = [len(b) for (z, _, _), b in all_tiles(MmapSource(f)) if z == 12]
    ok("địa hình: 200 điểm khớp GLO-30", max(dif) < 0.1, f"lệch trung vị {np.median(dif):.3f} m, lớn nhất {max(dif):.3f} m; độ cao mẫu {min(pts):.0f} tới {max(pts):.0f} m")
    print(f"    ô z12: {len(sizes)}, trung vị {np.median(sizes) / 1024:.0f} KB, lớn nhất {max(sizes) / 1024:.0f} KB")


def vector(name):
    with (out / f"{name}.pmtiles").open("rb") as f:
        src = MmapSource(f)
        rd = Reader(src)
        zmax = rd.header()["max_zoom"]
        sizes, zs, top, codes, provs, layers = [], set(), 0, set(), set(), {}
        for (z, x, y), b in all_tiles(src):
            zs.add(z)
            sizes.append(len(b))
            full = name == "communes" and z == 8
            if full or zxy_to_tileid(z, x, y) % 997 == 0 or len(b) > top:
                top = max(top, len(b))
                for ln, ly in mapbox_vector_tile.decode(gzip.decompress(b)).items():
                    layers[ln] = layers.get(ln, 0) + len(ly["features"])
                    if full:
                        (codes if ln == "communes" else provs).update(q["properties"]["code"] for q in ly["features"])
    ok(f"{name}: ô mẫu giải mã được, đủ mức z5-z{zmax}", bool(layers) and zs == set(range(5, zmax + 1)), str(layers))
    print(f"    {len(sizes)} ô, trung vị {np.median(sizes) / 1024:.1f} KB, lớn nhất {max(sizes) / 1024:.0f} KB")
    if name == "communes" and region == "ca-nuoc":
        ok("ranh giới: đủ 34 tỉnh, 3.321 xã, có Hoàng Sa và Trường Sa ở z8", len(codes) == 3321 and len(provs) == 34 and {"20333", "22736"} <= codes, f"{len(provs)} tỉnh, {len(codes)} xã")


def communes_json():
    d = json.loads((out / "communes.json").read_text(encoding="utf-8"))
    c = {q["code"]: q for q in d["communes"]}
    ok("communes.json: có số nhà, có Hoàng Sa và Trường Sa", all(isinstance(q["houses"], int) for q in c.values()) and (region != "ca-nuoc" or (len(c) == 3321 and {"20333", "22736"} <= set(c))),
       f"{len(c)} xã, {sum(q['houses'] for q in c.values())} nhà")


def run(name, *a):
    """Chạy một mục trong tiến trình con; trả chữ in ra và các lỗi."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            globals()[name](*a)
        except Exception as e:
            ok(f"{name}{a}", False, repr(e))
    return buf.getvalue(), bad[:]


if __name__ == "__main__":
    jobs = [("houses",), ("raw_source",), ("terrain",), ("vector", "water"), ("vector", "roads-2"), ("vector", "communes"), ("communes_json",)]
    if region in ("ca-nuoc", "66"):
        jobs.append(("dong_hoa",))
    wrong = []
    with ProcessPoolExecutor(2, max_tasks_per_child=1) as ex:
        for f in [ex.submit(run, *j) for j in jobs]:
            text, b = f.result()
            print(text, end="", flush=True)
            wrong += b
    print("KẾT QUẢ:", "ĐẠT TẤT CẢ" if not wrong else f"SAI {len(wrong)}: {wrong}")
    sys.exit(bool(wrong))

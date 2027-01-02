"""Bề mặt đất và cây: src/cay (Meta và WRI, khoảng 1 m) + src/loai-dat (ESA WorldCover 2021, 10 m) -> be-mat.pmtiles.

  python be_mat.py stage [mã z9...]     mỗi ô z9 một tệp src/stage/be-mat/<mã>.npz; chạy lại thì bỏ qua ô đã xong, chờ tệp đang tải
  python be_mat.py tiles [mã z9...]     gom thành out/be-mat.pmtiles và manifest-be-mat.json; có mã thì ra out/be-mat-thu.pmtiles

Ô z14, 256x256, PNG RGB 8 bit, WebMercator, hàng đầu là phía bắc:
  R = loại đất: 1 cây, 2 bụi, 3 cỏ, 4 ruộng, 5 xây dựng, 6 đất trống, 7 tuyết, 8 nước, 9 đầm lầy, 10 rừng ngập mặn, 0 không có dữ liệu (lấy mẫu gần nhất).
  B = tỉ lệ điểm nguồn cao từ 2 m, 0-255. G = chiều cao trung bình của đúng các điểm đó, đơn vị 0,2 m, bão hòa ở 51 m; B = 0 thì G = 0.
Mỗi điểm ảnh gộp đúng 8x8 điểm nguồn cây.
B = 0 KHÔNG chắc là không có cây: nguồn cây có lỗ hổng theo dải ảnh vệ tinh và theo mây nhưng ghi số 0, không có mã trống. Nơi R = 1 hoặc 10
mà cả vùng B = 0 thì coi là chưa rõ chiều cao: dựa vào R để trồng cây minh họa. Manifest ghi tỉ lệ này theo từng ô z9.
"""

import hashlib
import json
import os
import struct
import sys
import time
import zlib
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, ThreadPoolExecutor, wait
from datetime import date

import numpy as np
import rasterio
from common import HALF, OUT, SRC, TileStore, lonlat, region_box, vn_tiles
from fetch_be_mat import jobs
from houses import N14, STAGE, Z

os.environ.setdefault("GDAL_CACHEMAX", "64")  # MB mỗi tiến trình; mặc định 5% RAM làm ba tiến trình vượt 3 GB

STAGE_BM = SRC / "stage" / "be-mat"
CELL, NODATA, TREE = 36000, 255, 2  # cạnh tệp ESA; mã trống của nguồn cây; ngưỡng cây (m)
CODE = np.zeros(256, "u1")
CODE[[10, 20, 30, 40, 50, 60, 70, 80, 90, 95]] = range(1, 11)
SOURCES = [
    {
        "name": "High Resolution Canopy Height Maps v1 (Meta và World Resources Institute)",
        "url": "https://registry.opendata.aws/dataforgood-fb-forests/",
        "license": "CC BY 4.0",
        "folder": "cay",
    },
    {
        "name": "ESA WorldCover 10 m 2021 v200",
        "url": "https://esa-worldcover.org/en/data-access",
        "license": "CC BY 4.0",
        "folder": "loai-dat",
    },
]
ATTRIBUTION = (
    "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium; "
    "High Resolution Canopy Height Maps by WRI and Meta (2024), source imagery © 2016 Maxar (CC BY 4.0)"
)


def quadkey(x, y, z=9):
    return "".join(str(((x >> i) & 1) | (((y >> i) & 1) << 1)) for i in range(z - 1, -1, -1))


def corner(q):
    return int("".join(str(int(c) & 1) for c in q), 2) * 32, int("".join(str(int(c) >> 1) for c in q), 2) * 32


def wanted():
    """Ô z14 chạm lãnh thổ, cộng ô ven biển có nhà nằm ngoài đường ranh giới (xem houses.offshore)."""
    t = vn_tiles(Z)[0]
    h = np.unique(
        np.concatenate([np.unique(np.load(f, mmap_mode="r")["t"]) for f in STAGE.glob("part-*.npy")])
    ).astype("i8")
    return np.union1d(t[:, 0].astype("i8") * N14 + t[:, 1], h)


def groups():
    g = {}
    for k in wanted():
        g.setdefault(quadkey(int(k // N14) >> 5, int(k % N14) >> 5), []).append(int(k))
    return g


def land(lon, lat):
    """Mã loại đất tại lưới lon x lat; điểm ESA chứa đúng tâm điểm ảnh."""
    r, c = np.floor((90 - lat) * 12000).astype(int), np.floor(lon * 12000).astype(int)
    out = np.zeros((len(r), len(c)), "u1")
    for i in np.unique(r // CELL):
        for j in np.unique(c // CELL):
            p = SRC / "loai-dat" / f"ESA_WorldCover_10m_2021_v200_N{87 - 3 * i:02d}E{3 * j:03d}_Map.tif"
            if p.exists():
                a, b = np.flatnonzero(r // CELL == i), np.flatnonzero(c // CELL == j)
                rr, cc = r[a] - i * CELL, c[b] - j * CELL
                with rasterio.open(p) as d:
                    v = d.read(1, window=((rr[0], rr[-1] + 1), (cc[0], cc[-1] + 1)))
                out[np.ix_(a, b)] = v[np.ix_(rr - rr[0], cc - cc[0])]
    return CODE[out]


def canopy(a):
    """(G, B, số điểm nguồn trống) từ 2048x2048 điểm nguồn."""

    def cells(v):
        return v.reshape(256, 8, 256, 8).sum((1, 3), dtype="u4")

    empty = a == NODATA
    m = (a >= TREE) & ~empty
    n, bad = cells(m), cells(empty)
    g = np.minimum(np.round(cells(a * m) / np.maximum(n, 1) * 5), 255)
    return g, np.round(n / np.maximum(64 - bad, 1) * 255), int(bad.sum())


def png(a):
    """PNG RGB không lọc dòng: với dữ liệu này nhỏ hơn cách tự chọn bộ lọc của Pillow khoảng 6%."""

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))

    h, w, _ = a.shape
    raw = np.c_[np.zeros((h, 1), "u1"), a.reshape(h, -1)].tobytes()
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def gaps(b):
    """(số điểm ESA ghi là cây hoặc rừng ngập mặn, trong đó B = 0) của một PNG do png() ghi."""
    a = np.frombuffer(zlib.decompress(b[41:-16]), "u1").reshape(256, 769)[:, 1:].reshape(256, 256, 3)
    t = (a[..., 0] == 1) | (a[..., 0] == 10)
    return int(t.sum()), int((t & (a[..., 2] == 0)).sum())


def build(q, keys):
    t0, (x0, y0), size = time.time(), corner(q), 2 * HALF / N14
    path, have = SRC / "cay" / f"{q}.tif", set(keys)
    blobs, no_land, empty = [], 0, 0
    u = (np.arange(8192) + 0.5) / 256 * size
    src = rasterio.open(path) if path.exists() else None
    if src:
        t = src.transform
        assert (
            src.shape == (65536, 65536)
            and src.dtypes[0] == "uint8"
            and abs(t.c - (x0 * size - HALF)) < 0.01
            and abs(t.f - (HALF - y0 * size)) < 0.01
        ), path
    keys = []
    for y in range(32):
        row = [x for x in range(32) if (x0 + x) * N14 + y0 + y in have]
        if not row:
            continue
        lon, lat = lonlat(x0 * size - HALF + u, HALF - (y0 + y) * size - u[:256])
        ground = land(lon, lat)
        trees = (
            src.read(1, window=((y * 2048, (y + 1) * 2048), (0, 65536))) if src else None
        )  # tệp nén theo dòng nên đọc cả dải
        for x in row:
            o = np.zeros((256, 256, 3), "u1")
            o[..., 0] = ground[:, x * 256 : (x + 1) * 256]
            if src:
                o[..., 1], o[..., 2], bad = canopy(trees[:, x * 2048 : (x + 1) * 2048])
                empty += bad
            no_land += not o[..., 0].any()
            keys.append((x0 + x) * N14 + y0 + y)
            blobs.append(png(o))
    if src:
        src.close()
    tmp = STAGE_BM / f"{q}.tmp.npz"
    np.savez(
        tmp,
        keys=np.array(keys),
        sizes=np.array([len(b) for b in blobs]),
        data=np.frombuffer(b"".join(blobs), "u1"),
        stats=np.array([0 if src else len(keys), no_land, empty]),
    )
    tmp.replace(STAGE_BM / f"{q}.npz")
    return (
        f"{q}: {len(keys)} ô, {time.time() - t0:.0f} giây, {sum(map(len, blobs)) / len(keys) / 1024:.1f} KB mỗi ô"
        + ("" if src else ", KHÔNG có dữ liệu cây")
    )


def stage(only):
    STAGE_BM.mkdir(parents=True, exist_ok=True)
    g, asked = groups(), {p.stem for _, p in jobs()}
    todo = [q for q in only or sorted(g) if not (STAGE_BM / f"{q}.npz").exists()]
    print("ô z9 cần làm", len(todo), "ô z14", sum(len(g[q]) for q in todo), flush=True)

    def ready(q):
        p = SRC / "cay" / q
        return q not in asked or p.with_suffix(".tif").exists() or p.with_suffix(".khong-co").exists()

    run = set()
    with ProcessPoolExecutor(3) as ex:
        while todo or run:
            for q in [q for q in todo if ready(q)][: 3 - len(run)]:
                todo.remove(q)
                run.add(ex.submit(build, q, g[q]))
            if run:
                done, run = wait(run, 20, FIRST_COMPLETED)
                for f in done:
                    print(time.strftime("%H:%M"), f.result(), "| còn", len(todo) + len(run), flush=True)
            elif time.time() - max(p.stat().st_mtime for p in (SRC / "cay").iterdir()) > 1800:
                raise SystemExit(
                    f"30 phút không có tệp cây mới, còn thiếu {todo}: chạy lại fetch_be_mat.py rồi chạy lại lệnh này"
                )
            else:
                time.sleep(20)
    print("XONG", flush=True)


def tiles(only):
    from pmtiles.tile import Compression, TileType

    g = groups()
    want = only or sorted(g)
    if lack := [q for q in want if not (STAGE_BM / f"{q}.npz").exists()]:
        raise SystemExit(f"chưa xong {len(lack)} ô z9: {lack}")
    name = "be-mat-thu" if only else "be-mat"
    path = OUT / f"{name}.pmtiles"
    store, total, no_tree, edge = TileStore(path), np.zeros(3, "i8"), {}, [N14, N14, 0, 0]
    wood, hole, share, pool = 0, 0, {}, ThreadPoolExecutor(4)
    for q in want:
        with np.load(STAGE_BM / f"{q}.npz") as d:
            keys, data, end, stats = d["keys"], d["data"], np.cumsum(d["sizes"]), d["stats"]
        assert keys.tolist() == sorted(g[q], key=lambda k: (k % N14, k // N14)), (
            f"{q}: danh sách ô đã đổi, xóa tệp npz rồi chạy lại"
        )
        blobs = [data[a:b].tobytes() for a, b in zip([0, *end[:-1]], end, strict=True)]
        t, z = np.sum(list(pool.map(gaps, blobs)), 0).tolist()
        wood, hole = wood + t, hole + z
        if t:
            share[q] = round(z / t, 3)
        for k, b in zip(keys.tolist(), blobs, strict=True):
            x, y = divmod(k, N14)
            store.add(Z, x, y, b)
            edge = [min(edge[0], x), min(edge[1], y), max(edge[2], x + 1), max(edge[3], y + 1)]
        total += stats
        if stats[0]:
            no_tree[q] = int(stats[0])
    size = 2 * HALF / N14
    (w, n), (e, s) = (
        lonlat(edge[0] * size - HALF, HALF - edge[1] * size),
        lonlat(edge[2] * size - HALF, HALF - edge[3] * size),
    )
    box = tuple(float(v) for v in (w, s, e, n)) if only else region_box("ca-nuoc")
    count = len(store.index)
    store.close(
        TileType.PNG,
        Compression.NONE,
        box,
        Z,
        Z,
        {"name": "Bề mặt đất và cây", "tileSize": 256, "format": __doc__, "attribution": ATTRIBUTION},
    )
    h = hashlib.sha256()
    with path.open("rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    src = []
    for s in SOURCES:
        files = sorted((SRC / s["folder"]).glob("*.tif"))
        day = [date.fromtimestamp(f(p.stat().st_mtime for p in files)).isoformat() for f in (min, max)]
        src.append(
            {
                **{k: v for k, v in s.items() if k != "folder"},
                "retrieved": day,
                "files": len(files),
                "bytes": sum(p.stat().st_size for p in files),
            }
        )
    info = {
        "file": path.name,
        "bytes": path.stat().st_size,
        "sha256": h.hexdigest(),
        "date": f"{date.today()}",
        "zoom": Z,
        "tiles": count,
        "tiles_no_canopy": int(total[0]),
        "no_canopy_z9": no_tree,
        "tiles_no_land_cover": int(total[1]),
        "canopy_nodata_points": int(total[2]),
        "tree_cover_without_canopy": round(hole / max(wood, 1), 3),
        "tree_cover_without_canopy_z9": share,
        "note": "tree_cover_without_canopy: phần diện tích ESA ghi là cây hoặc rừng ngập mặn mà B = 0; gồm lỗ hổng của nguồn chiều cao cây (dải ảnh, mây) và chỗ hai nguồn khác nhau, chưa tách được hai phần",
        "attribution": ATTRIBUTION,
        "sources": src,
    }
    tmp = OUT / f"manifest-{name}.json.tmp"
    tmp.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(OUT / f"manifest-{name}.json")
    print(
        json.dumps({k: v for k, v in info.items() if k not in ("sources", "attribution")}, ensure_ascii=False)
    )


if __name__ == "__main__":
    {"stage": stage, "tiles": tiles}[sys.argv[1]](sys.argv[2:])

"""Kiểm be-mat (dưới một phút): python check_be_mat.py [be-mat|be-mat-thu]. Thoát mã 1 nếu sai.

200 điểm ngẫu nhiên tính lại thẳng từ tệp gốc bằng tọa độ (không dùng lại hàm gộp của be_mat.py); mép ô kề nhau; số ô so với ô có nhà;
cây trên nước ở 5 hồ và 5 đoạn biển ven bờ, hình nước lấy từ Overture (src/stage/water.parquet), độc lập với hai nguồn đang kiểm.
"""

import hashlib
import io
import json
import sys

import geopandas as gpd
import numpy as np
import rasterio
import shapely
from be_mat import groups
from common import HALF, OUT, SRC, lonlat, merc
from houses import N14, STAGE, Z
from PIL import Image
from pmtiles.reader import MmapSource, Reader
from pmtiles.tile import deserialize_directory, zxy_to_tileid
from rasterio.windows import from_bounds

name = (sys.argv[1:] or ["be-mat"])[0]
SIZE, PX = 2 * HALF / N14, 2 * HALF / N14 / 256
LAKES = {
    "Hồ Tây": (105.814, 21.058),
    "Hồ Ba Bể": (105.615, 22.419),
    "Hồ Thác Bà": (104.934, 21.879),
    "Hồ Dầu Tiếng": (106.385, 11.459),
    "Hồ Trị An": (107.153, 11.18),
}
COASTS = {
    "Sầm Sơn": (105.91, 19.74),
    "Thuận An (Huế)": (107.65, 16.57),
    "Đông Hòa": (109.40, 12.97),
    "Nha Trang": (109.20, 12.24),
    "Vũng Tàu": (107.10, 10.34),
}
bad = []


def ok(what, cond, note=""):
    print(("ĐẠT " if cond else "SAI ") + what, note, flush=True)
    if not cond:
        bad.append(what)


f = (OUT / f"{name}.pmtiles").open("rb")
read = MmapSource(f)
head = Reader(read).header()


def index(off, n):
    """Mục lục cả tệp, mã ô -> (vị trí, độ dài); đọc một lần vì Reader.get giải nén lại mục lục ở mỗi lần gọi."""
    for e in deserialize_directory(read(off, n)):
        if e.run_length == 0:
            yield from index(head["leaf_directory_offset"] + e.offset, e.length)
        else:
            for i in range(e.run_length):
                yield e.tile_id + i, (head["tile_data_offset"] + e.offset, e.length)


where = dict(index(head["root_offset"], head["root_length"]))


def tile(x, y):
    at = where.get(zxy_to_tileid(Z, int(x), int(y)))
    if at is None:
        return None
    im = Image.open(io.BytesIO(read(*at)))
    assert im.mode == "RGB" and im.size == (256, 256)
    return np.asarray(im).astype(int)


def esa(px, py):
    """Mã ESA gốc của điểm chứa từng tọa độ mercator (đọc bằng rasterio.sample, không qua be_mat.land)."""
    lon, lat = lonlat(px, py)
    out = np.zeros(len(lon), int)
    cell = np.c_[lat // 3 * 3, lon // 3 * 3].astype(int)
    for la, lo in np.unique(cell, axis=0):
        p, m = (
            SRC / "loai-dat" / f"ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map.tif",
            (cell == (la, lo)).all(1),
        )
        if p.exists():
            with rasterio.open(p) as d:
                out[m] = [v[0] for v in d.sample(np.c_[lon[m], lat[m]])]
    return np.where(out == 95, 10, out // 10)


def points(keys, rng):
    """R so với điểm ESA chứa tâm điểm ảnh; G, B tính lại từ cửa sổ nguồn cây cắt theo tọa độ."""
    wrong, seen, tree, hi = [], [], 0, 0
    while len(seen) < 200:
        k = int(rng.choice(keys))
        x, y = divmod(k, N14)
        i, j = rng.integers(0, 256, 2)
        a = tile(x, y)
        mx, my = x * SIZE - HALF + (j + 0.5) * PX, HALF - y * SIZE - (i + 0.5) * PX
        want = [int(esa(np.array([mx]), np.array([my]))[0]), 0, 0]
        q = "".join(str((x >> s & 1) + 2 * (y >> s & 1)) for s in range(13, 4, -1))
        p = SRC / "cay" / f"{q}.tif"
        if p.exists():
            with rasterio.open(p) as d:
                w = (
                    from_bounds(mx - PX / 2, my - PX / 2, mx + PX / 2, my + PX / 2, d.transform)
                    .round_offsets()
                    .round_lengths()
                )
                v = d.read(1, window=w).astype(float)
            assert v.shape == (8, 8)
            v = v[v != 255]
            t = v[v >= 2]
            if len(t):
                want[1:] = [min(t.mean() / 0.2, 255), len(t) / len(v) * 255]
                tree, hi = tree + 1, max(hi, t.mean())
        got = a[i, j]
        if got[0] != want[0] or abs(got[1] - want[1]) > 0.51 or abs(got[2] - want[2]) > 0.51:
            wrong.append((k, i, j, got.tolist(), want))
        seen.append(want[0])
    ok(
        "200 điểm khớp tệp ESA và tệp cây gốc",
        not wrong,
        f"{tree} điểm có cây, cao trung bình tới {hi:.1f} m; loại đất gặp {dict(zip(*(v.tolist() for v in np.unique(seen, return_counts=True)), strict=True))} {wrong[:3]}",
    )


def seams(keys, rng):
    """Qua mép ô: R hai bên mép phải đúng mã ESA; chênh lệch G, B phải ngang chênh lệch qua đường giữa ô (cột, hàng 127|128).
    Không so với cột bất kỳ: nguồn cây được Meta suy luận theo mảnh 1024 điểm, có sẵn đường nối ở cả mép ô lẫn giữa ô."""
    have, u = set(keys.tolist()), (np.arange(256) + 0.5) * PX
    for what, step, z9 in (
        ("đông-tây", N14, False),
        ("bắc-nam", 1, False),
        ("đông-tây qua mép tệp z9", N14, True),
        ("bắc-nam qua mép tệp z9", 1, True),
    ):
        pos = keys // N14 if step == N14 else keys % N14
        c = [k for k in keys[(pos % 32 == 31) == z9].tolist() if k + step in have]
        if not c:
            print(f"    không có cặp ô {what} trong tệp này")
            continue
        s, inner, wrong = np.zeros(2), np.zeros(2), 0
        for n, k in enumerate(rng.permutation(c)[:120]):
            (x, y), (x2, y2) = divmod(int(k), N14), divmod(int(k) + step, N14)
            a, b = tile(x, y), tile(x2, y2)
            if step == N14:
                a, b = a.transpose(1, 0, 2), b.transpose(1, 0, 2)
            if n < 10:
                for v, d in ((a[-1], -PX / 2), (b[0], PX / 2)):
                    ew, ns = np.full(256, x2 * SIZE - HALF + d), np.full(256, HALF - y2 * SIZE - d)
                    wrong += int(
                        (
                            v[:, 0]
                            != (esa(ew, HALF - y * SIZE - u) if step == N14 else esa(x * SIZE - HALF + u, ns))
                        ).sum()
                    )
            for t, (p, q) in ((s, (a[-1], b[0])), (inner, (a[127], a[128])), (inner, (b[127], b[128]))):
                t += abs(p[:, 1:] - q[:, 1:]).mean(0)
        r = s / np.maximum(inner / 2, 1e-9)
        ok(
            f"khớp mép {what}",
            wrong == 0 and (abs(r - 1) < 0.25).all(),
            f"{min(len(c), 120)} cặp; tỉ số chênh tại mép / giữa ô (G, B): {np.round(r, 2).tolist()}; R sai so với ESA {wrong} điểm",
        )


def count(keys):
    house = np.unique(
        np.concatenate([np.unique(np.load(p, mmap_mode="r")["t"]) for p in STAGE.glob("part-*.npy")])
    ).astype("i8")
    if name != "be-mat":
        z9 = {(k // N14 >> 5, k % N14 >> 5) for k in keys.tolist()}
        house = np.array([k for k in house.tolist() if (k // N14 >> 5, k % N14 >> 5) in z9])
    ok(
        "mọi ô có nhà đều có ô bề mặt",
        np.isin(house, keys).all(),
        f"{len(keys)} ô bề mặt, {len(house)} ô có nhà",
    )
    m = json.loads((OUT / f"manifest-{name}.json").read_text(encoding="utf-8"))
    h = hashlib.sha256()
    f.seek(0)
    while b := f.read(1 << 24):
        h.update(b)
    ok(
        "đủ ô, manifest đúng số ô và SHA-256",
        len(where) == len(keys) == m["tiles"] and h.hexdigest() == m["sha256"],
        f"{len(where)} ô, {m['bytes'] / 1e9:.2f} GB, thiếu dữ liệu cây {m['tiles_no_canopy']} ô, thiếu loại đất {m['tiles_no_land_cover']} ô",
    )


def on_water(geom, x0, y0, x1, y1):
    """Mọi điểm ảnh có tâm trong hình nước (mercator) và khung: (số điểm, tỉ lệ có cây, tỉ lệ có cây tính trên điểm R=8, tỉ lệ R là nước)."""
    shapely.prepare(geom)
    out = []
    for x in range(int((x0 + HALF) // SIZE), int((x1 + HALF) // SIZE) + 1):
        for y in range(int((HALF - y1) // SIZE), int((HALF - y0) // SIZE) + 1):
            if (a := tile(x, y)) is not None:
                u = (np.arange(256) + 0.5) * PX
                px, py = np.meshgrid(x * SIZE - HALF + u, HALF - y * SIZE - u)
                out.append(a[shapely.contains_xy(geom, px, py)])
    a = np.concatenate(out) if out else np.zeros((0, 3), int)
    if not len(a):
        return None
    w = a[:, 0] == 8
    return len(a), a[:, 2].mean() / 255, a[w, 2].mean() / 255 if w.any() else 0.0, w.mean()


def water():
    g = gpd.read_parquet(
        SRC / "stage" / "water.parquet"
    )  # tọa độ là mét WebMercator dù nhãn CRS trong tệp ghi kinh vĩ độ
    for kind, places in (("hồ", LAKES), ("biển", COASTS)):
        for n, (lon, lat) in places.items():
            cx, cy = merc(lon, lat)
            d = 6000 if kind == "hồ" else 4000
            box = shapely.box(cx - d, cy - d, cx + d, cy + d)
            s = g[(g["class"] == "ocean") == (kind == "biển")]
            s = s[s.intersects(box)]
            if kind == "hồ":
                s = s[s.name == n]
            # Lùi 100 m khỏi bờ: loại đất chỉ chi tiết 10 m và mực nước hồ thay đổi.
            geom = shapely.intersection(
                shapely.buffer(shapely.union_all(shapely.make_valid(s.geometry.values)), -100), box
            )
            r = None if geom.is_empty else on_water(geom, *geom.bounds)
            if r is None:
                (
                    ok(f"{kind} {n}", False, "không có điểm nào")
                    if name == "be-mat"
                    else print(f"    {kind} {n}: ngoài tệp thử")
                )
                continue
            ok(
                f"cây trên nước, {kind} {n}",
                r[1] < 0.02,
                f"{r[0]} điểm, có cây {r[1] * 100:.2f}% diện tích (riêng điểm ESA là nước {r[2] * 100:.2f}%), ESA là nước {r[3] * 100:.1f}%",
            )


if __name__ == "__main__":
    want = {zxy_to_tileid(Z, *divmod(k, N14)): k for g in groups().values() for k in g}
    keys = np.array(sorted(want[i] for i in where if i in want))
    if name == "be-mat":
        ok("mọi ô chạm lãnh thổ có trong tệp", len(keys) == len(want), f"{len(keys)} / {len(want)}")
    rng = np.random.default_rng(11)
    points(keys, rng)
    seams(keys, rng)
    count(keys)
    water()
    print("KẾT QUẢ:", "ĐẠT TẤT CẢ" if not bad else f"SAI {len(bad)}: {bad}")
    sys.exit(bool(bad))

"""Vá mây trên ảnh nền bằng Sentinel-2 L2A không mây: out/anh-va-3.pmtiles.

Thứ tự (chạy lại được, khung nào xong thì bỏ qua):
  python va_may.py luoi                  # lưới khung z12 phủ mọi xã -> src/anh-va/quet.json
  node web/scripts/chup-anh-nen.mjs src/anh-va/quet.json <thư mục quét> --muc=12
  python va_may.py tim <thư mục quét>    # chỗ trắng như mây trong ranh các xã -> thêm khung z14 vào src/anh-va/khung.json
  python va_may.py khung <điểm.json>     # hoặc thêm khung từ danh sách điểm [[kinh độ, vĩ độ], ...] tự chọn
  python va_may.py ghep [số luồng]       # trung vị các cảnh ít mây nhất của từng khung -> src/anh-va/s2/<khung>.npy
  node web/scripts/chup-anh-nen.mjs <thư mục ảnh nền>   # ảnh nền nhìn thẳng xuống, chỉ để tìm mây và khớp màu; dùng xong thì xóa
  python va_may.py khop <thư mục ảnh nền> <số tiến trình> [thư mục xem thử] # tìm mây, khớp màu từng khung
  python va_may.py dong                  # đóng ô

Nguồn: Copernicus Sentinel-2 L2A, bản COG công khai trên AWS (sentinel-cogs), tra bằng Earth Search STAC. Dữ liệu Copernicus
dùng tự do, kể cả thương mại, phải ghi công: "Contains modified Copernicus Sentinel data".
"""

import io
import json
import sys
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from common import HALF, OUT, SRC, TileStore, lonlat, merc

DIR = SRC / "anh-va"
Z = 14
SCAN_Z = 12
# Chỉ vá khung có tổng diện tích mây từ mức này (m²); lúc tìm thì cứ 40 điểm ảnh mây lấy một điểm.
CLOUD_M2, EVERY = 2.5e6, 40
RES = 2 * HALF / 2**Z / 256
W, H = 1856, 1072
STEP = (1728, 944)
SCENES = 9
READERS = 10
STAC = "https://earth-search.aws.element84.com/v1/search"
# Nhãn SCL bỏ đi: không có số liệu, hỏng, bóng mây, mây vừa, mây dày, mây ti.
BAD = np.isin(np.arange(256), [0, 1, 3, 8, 9, 10])
GDAL = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MAX_RETRY": "4",
    "GDAL_HTTP_RETRY_DELAY": "1",
    "GDAL_CACHEMAX": 64,
    "VSI_CACHE": False,
}


def frames():
    return json.loads((DIR / "khung.json").read_text())


def grid(px, py):
    """Các khung (theo điểm ảnh) chứa những điểm này."""
    return {
        (int(a // STEP[0]), int(b // STEP[1])): {
            "id": f"{int(a // STEP[0])}-{int(b // STEP[1])}",
            "x": int(a // STEP[0]) * STEP[0] - (W - STEP[0]) // 2,
            "y": int(b // STEP[1]) * STEP[1] - (H - STEP[1]) // 2,
        }
        for a, b in zip(px, py, strict=True)
    }


def write(name, cells):
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = DIR / f"{name}.tmp"
    tmp.write_text(json.dumps(sorted(cells, key=lambda f: f["id"])))
    tmp.replace(DIR / name)
    print(len(cells), "khung")


def add_frames(lon, lat, least=1):
    """Thêm các khung chứa ít nhất `least` điểm trong danh sách."""
    x, y = merc(np.asarray(lon, float), np.asarray(lat, float))
    px, py = (x + HALF) / RES, (HALF - y) / RES
    count = Counter(zip((px // STEP[0]).astype(int), (py // STEP[1]).astype(int), strict=True))
    have = {f["id"]: f for f in frames()} if (DIR / "khung.json").exists() else {}
    new = {f["id"]: f for cell, f in grid(px, py).items() if count[cell] >= least}
    write("khung.json", (have | new).values())


def make_frames(points):
    add_frames(*np.array(json.loads(Path(points).read_text(encoding="utf-8")), float)[:, :2].T)


def commune_boxes():
    return np.array([c["bbox"] for c in json.loads((OUT / "communes.json").read_text("utf-8"))["communes"]])


def scan_grid():
    res = 2 * HALF / 2**SCAN_Z / 256
    spots = []
    for w, s, e, n in commune_boxes():
        lon, lat = np.meshgrid(np.linspace(w, e, 9), np.linspace(s, n, 9))
        spots.append(np.stack(merc(lon.ravel(), lat.ravel())))
    x, y = np.concatenate(spots, 1)
    write("quet.json", grid((x + HALF) / res, (HALF - y) / res).values())


def find_clouds(folder):
    from PIL import Image
    from scipy import ndimage as nd

    res = 2 * HALF / 2**SCAN_Z / 256
    boxes = commune_boxes()
    found = []
    for f in json.loads((DIR / "quet.json").read_text()):
        shot = Path(folder) / f"{f['id']}.png"
        if not shot.exists():
            print("thiếu", f["id"])
            continue
        a = np.asarray(Image.open(shot).convert("RGB"), np.float32) / 255
        top = a.max(2)
        # Mây: sáng, nhạt màu, mềm mép và rộng từ khoảng 0,1 km²; mái nhà xưởng cũng lọt nhưng bước `khop` sẽ loại.
        white = nd.binary_opening((a @ LUM > 0.66) & (top - a.min(2) < 0.14 * top), iterations=2)
        lab = nd.label(white)[0]
        if lab.any():
            size = np.bincount(lab.ravel())
            for k, at in enumerate(nd.find_objects(lab), 1):
                if size[k] < 70:
                    continue
                ys, xs = np.nonzero(lab[at] == k)
                pick = slice(None, None, EVERY)
                found += zip(xs[pick] + at[1].start + f["x"], ys[pick] + at[0].start + f["y"], strict=True)
    px, py = np.array(found, float).T
    lon, lat = lonlat(px * res - HALF, HALF - py * res)
    # Bỏ chỗ ngoài ranh các xã: biển và nước bạn.
    keep = [
        ((boxes[:, 0] < a) & (boxes[:, 2] > a) & (boxes[:, 1] < b) & (boxes[:, 3] > b)).any()
        for a, b in zip(lon, lat, strict=True)
    ]
    add_frames(np.asarray(lon)[keep], np.asarray(lat)[keep], CLOUD_M2 / EVERY / (res * 0.95) ** 2)


def bounds(f):
    """Tây, nam, đông, bắc theo mét Mercator."""
    return f["x"] * RES - HALF, HALF - (f["y"] + H) * RES, (f["x"] + W) * RES - HALF, HALF - f["y"] * RES


def find(box):
    q = {
        "collections": ["sentinel-2-l2a"],
        "bbox": box,
        "datetime": "2023-01-01T00:00:00Z/2026-12-20T00:00:00Z",
        "query": {"eo:cloud_cover": {"lt": 25}},
        "limit": 60,
        "sortby": [{"field": "properties.eo:cloud_cover", "direction": "asc"}],
    }
    r = urllib.request.Request(STAC, json.dumps(q).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.load(f)["features"]


def middle(v, bad):
    """Trung vị theo cảnh (trục đầu), bỏ điểm hỏng; không cảnh nào tốt thì 0. Sắp xếp uint8 cho nhẹ hơn np.ma.median."""
    v = np.sort(np.where(bad[:, None], np.uint8(255), v), 0)
    n = (~bad).sum(0)
    low, high = (
        np.take_along_axis(v, np.broadcast_to(np.maximum(k, 0), v.shape[1:])[None], 0)[0].astype(np.uint16)
        for k in ((n - 1) // 2, n // 2)
    )
    return np.where(n > 0, (low + high) // 2, 0).astype(np.uint8)


def compose(f):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.vrt import WarpedVRT

    out = DIR / "s2" / f"{f['id']}.npy"
    if out.exists():
        return f["id"], 0
    x0, y0, x1, y1 = bounds(f)
    lon, lat = lonlat([x0, x1], [y0, y1])
    grid = {"crs": "EPSG:3857", "transform": from_origin(x0, y1, RES, RES), "width": W, "height": H}

    def read(asset, how):
        with rasterio.Env(**GDAL):
            for _ in range(2):
                try:
                    with rasterio.open(asset["href"]) as s, WarpedVRT(s, resampling=how, **grid) as v:
                        return v.read()
                except rasterio.errors.RasterioError:
                    continue
        return None

    # Đọc lớp mây của mọi ứng viên trước, chỉ tải ảnh màu của những cảnh được chọn. Toàn chờ mạng nên đọc song song.
    items = find([float(lon[0]), float(lat[0]), float(lon[1]), float(lat[1])])[:30]
    with ThreadPoolExecutor(READERS) as pool:
        masks = list(pool.map(lambda i: read(i["assets"]["scl"], Resampling.nearest), items))
        chosen, clear = [], np.zeros((H, W), np.uint8)
        for item, m in sorted(
            ((i, BAD[m[0]]) for i, m in zip(items, masks, strict=True) if m is not None),
            key=lambda t: t[1].mean(),
        ):
            # Đủ số cảnh rồi thì chỉ thêm cảnh nhìn rõ được chỗ còn thiếu.
            if len(chosen) < SCENES or (((clear < 5) & ~m).mean() > 0.01 and len(chosen) < SCENES + 6):
                chosen.append((item, m))
                clear += ~m
        shots = list(pool.map(lambda c: read(c[0]["assets"]["visual"], Resampling.bilinear), chosen))
    stack = [
        (rgb, m | (rgb.max(0) == 0)) for (_, m), rgb in zip(chosen, shots, strict=True) if rgb is not None
    ]
    done = np.zeros((H, W, 3), np.uint8)
    for r in range(0, H, 134):
        at = np.s_[r : r + 134]
        done[at] = np.moveaxis(
            middle(np.stack([v[:, at] for v, _ in stack]), np.stack([m[at] for _, m in stack])), 0, 2
        )
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_suffix(".tmp.npy")
    np.save(tmp, done)
    tmp.replace(out)
    return f["id"], len(stack)


def compose_all(workers):
    todo = [f for f in frames() if not (DIR / "s2" / f"{f['id']}.npy").exists()]
    print(len(todo), "khung cần ghép", flush=True)
    with ThreadPoolExecutor(workers) as pool:
        for i, job in enumerate(as_completed([pool.submit(compose, f) for f in todo])):
            try:
                print(i + 1, *job.result(), flush=True)
            except Exception as e:  # một khung hỏng mạng không được làm dừng cả lượt; chạy lại sẽ làm tiếp
                print(i + 1, "LỖI", repr(e)[:200], flush=True)


LUM = np.array([0.3, 0.59, 0.11], np.float32)


def spread(v, on, size):
    """Trung bình có trọng số quanh mỗi điểm, chỉ lấy chỗ `on`; tính ở lưới thưa 1/8 cho nhẹ."""
    from PIL import Image
    from scipy import ndimage as nd

    h, w = on.shape

    def small(a):
        return a.reshape(h // 8, 8, w // 8, 8).mean((1, 3))

    k = small(on.astype(np.float32))
    out = np.empty_like(v)
    weight = nd.gaussian_filter(k, size / 8) + 1e-5
    # Hố mây rộng hơn tầm lọc thì mượn số từ vòng lọc rộng gấp năm.
    wide = nd.gaussian_filter(k, size * 5 / 8) + 1e-6
    for c in range(3):
        d = small(np.where(on, v[..., c], 0))
        near, far = nd.gaussian_filter(d, size / 8) / weight, nd.gaussian_filter(d, size * 5 / 8) / wide
        trust = np.clip(weight * 8, 0, 1)
        out[..., c] = np.asarray(
            Image.fromarray((near * trust + far * (1 - trust)).astype(np.float32)).resize(
                (w, h), Image.BICUBIC
            )
        )
    return out


def swing(v, middle, on):
    """Phương sai quanh mỗi điểm; cộng một mức nền để chỗ phẳng lì không bị khuếch đại nhiễu."""
    return spread((v - middle) ** 2, on, 112).mean(2, keepdims=True) + 4e-4


def keep(mask, least):
    """Bỏ các mảng nhỏ hơn `least` điểm ảnh."""
    from scipy import ndimage as nd

    lab = nd.label(mask)[0]
    return (np.bincount(lab.ravel()) >= least)[lab] & (lab > 0)


def patch(base, sky):
    """Trả (ảnh vá đã khớp màu ảnh nền, độ phủ 0-1). `base`: ảnh nền có mây, `sky`: ảnh Sentinel-2 sạch; đều 0-1."""
    from scipy import ndimage as nd

    lum = nd.uniform_filter(base @ LUM, 9)
    sat = nd.uniform_filter((base.max(2) - base.min(2)) / np.maximum(base.max(2), 0.03), 9)
    # Mặt nước rộng: ảnh Sentinel-2 phẳng lì.
    bright = sky @ LUM
    rough = nd.uniform_filter(bright**2, 15) - nd.uniform_filter(bright, 15) ** 2
    sea = nd.binary_dilation(keep(rough < 1.5e-4, 20000), iterations=6)
    # Trên nước, mây và lóa nắng thì sần; nước đục ven bờ cũng nhạt màu nhưng lì, để nguyên.
    fine = base @ LUM
    cloudy = ~sea | (lum > 0.85) | (nd.uniform_filter((fine - nd.gaussian_filter(fine, 8)) ** 2, 41) > 3e-4)
    shore = nd.gaussian_filter(sea.astype(np.float32), 2)[..., None]
    # Mây xám phủ cả vùng thì không sáng, nhưng lộ ra ở chỗ ảnh nền không có màu mà Sentinel-2 thấy cây, đất.
    tinted = nd.uniform_filter((sky.max(2) - sky.min(2)) / np.maximum(sky.max(2), 0.03), 9) > 0.25
    gone = nd.binary_dilation(
        ((lum > 0.62) & (sat < 0.17)) | ((lum > 0.3) & (sat < 0.13) & tinted), iterations=20
    )
    for _ in range(3):
        on = ~gone & (sky.max(2) > 0)
        if on.mean() < 0.03:
            on = lum < np.quantile(lum, 0.2)
        # Khớp trung bình và độ tương phản theo từng vùng, đất riêng nước riêng: gộp chung thì biển phẳng làm đảo và phố cháy sáng.
        fit = np.zeros_like(sky)
        for part, share in ((on & ~sea, 1 - shore), (on & sea, shore)):
            if part.mean() < 0.002:
                part = on
            a, b = spread(base, part, 56), spread(sky, part, 56)
            fit += (
                a + (sky - b) * np.clip(np.sqrt(swing(base, a, part) / swing(sky, b, part)), 0.4, 1.1)
            ) * share
        gap = lum - nd.uniform_filter(fit @ LUM, 9)
        # Mây sáng hơn mặt đất đã biết và nhạt màu; mái nhà, cồn cát trắng thì Sentinel-2 cũng thấy trắng.
        cloud = keep(nd.binary_opening((gap > 0.09) & (sat < 0.3) & (lum > 0.34) & cloudy, iterations=4), 700)
        close = nd.distance_transform_edt(~cloud) < 190 if cloud.any() else cloud
        shade = keep(nd.binary_opening((gap < -0.065) & close & ~sea, iterations=4), 500)
        gone = nd.binary_dilation(nd.binary_closing(cloud | shade, iterations=6), iterations=14)
    alpha = np.clip(nd.distance_transform_edt(gone) / 12, 0, 1).astype(np.float32)
    return np.clip(fit, 0, 1), alpha * alpha * (3 - 2 * alpha)


def edge_weight():
    def ramp(n, m):
        return np.minimum(np.minimum(np.arange(n) + 1, n - np.arange(n)) / m, 1)

    return np.outer(ramp(H, H - STEP[1]), ramp(W, W - STEP[0])).astype(np.float32)


def match(args):
    """Vá một khung rồi lưu ảnh RGBA vào src/anh-va/khop, để máy có tắt giữa chừng cũng không phải tính lại."""
    from PIL import Image

    name, shot, look = args
    base = np.asarray(Image.open(shot).convert("RGB"), np.float32) / 255
    sky = np.load(DIR / "s2" / f"{name}.npy").astype(np.float32) / 255
    rgb, alpha = patch(base, sky)
    out = DIR / "khop" / f"{name}.png"
    tmp = out.with_suffix(".tmp")
    Image.fromarray((np.dstack([rgb, alpha]) * 255).astype(np.uint8)).save(tmp, "PNG", compress_level=1)
    tmp.replace(out)
    if look:
        a = alpha[..., None]
        pair = np.hstack([base, rgb * a + base * (1 - a)])[::2, ::2]
        Image.fromarray((pair * 255).astype(np.uint8)).save(Path(look) / f"{name}.jpg", quality=88)


def match_all(folder, workers, look=None):
    (DIR / "khop").mkdir(exist_ok=True)
    names = [f["id"] for f in frames()]
    ready = [n for n in names if (Path(folder) / f"{n}.png").exists() and (DIR / "s2" / f"{n}.npy").exists()]
    todo = [n for n in ready if not (DIR / "khop" / f"{n}.png").exists()]
    print(f"{len(names)} khung, đủ ảnh {len(ready)}, còn {len(todo)}", flush=True)
    with ProcessPoolExecutor(int(workers)) as pool:
        for _ in pool.map(match, [(n, Path(folder) / f"{n}.png", look) for n in todo]):
            pass


def clusters(todo):
    """Các khung gần nhau thành một cụm: không cụm nào chung ô z11 với cụm khác, nên đóng từng cụm một cho nhẹ RAM."""
    left, out = list(todo), []
    while left:
        group, queue = [], [left.pop()]
        while queue:
            a = queue.pop()
            group.append(a)
            close = [
                b for b in left if max(abs(a["x"] - b["x"]) / STEP[0], abs(a["y"] - b["y"]) / STEP[1]) < 4.5
            ]
            left = [b for b in left if b not in close]
            queue += close
        out.append(group)
    return out


def webp(a, **how):
    from PIL import Image

    f = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f, "WEBP", **how)
    return f.getvalue()


def gather(group):
    """Ô z14 của một cụm: màu và độ phủ, chỗ hai khung chồng nhau thì hòa dần."""

    from PIL import Image

    edge = edge_weight()
    tiles = defaultdict(lambda: np.zeros((256, 256, 5), np.float32))
    for f in group:
        rgba = np.asarray(Image.open(DIR / "khop" / f"{f['id']}.png"))
        rgb, alpha = rgba[..., :3], rgba[..., 3]
        for ty in range(f["y"] // 256, (f["y"] + H - 1) // 256 + 1):
            for tx in range(f["x"] // 256, (f["x"] + W - 1) // 256 + 1):
                y0, x0 = max(ty * 256, f["y"]), max(tx * 256, f["x"])
                y1, x1 = min(ty * 256 + 256, f["y"] + H), min(tx * 256 + 256, f["x"] + W)
                at = np.s_[y0 - f["y"] : y1 - f["y"], x0 - f["x"] : x1 - f["x"]]
                if not alpha[at].any() and (tx, ty) not in tiles:
                    continue
                to = np.s_[y0 - ty * 256 : y1 - ty * 256, x0 - tx * 256 : x1 - tx * 256]
                w = edge[at]
                t = tiles[tx, ty]
                t[(*to, slice(0, 3))] += rgb[at] * w[..., None]
                t[(*to, 3)] += alpha[at] * w
                t[(*to, 4)] += w
    return {
        k: np.where(v[..., 4:] > 0, v[..., :4] / np.maximum(v[..., 4:], 1e-6), 0) for k, v in tiles.items()
    }


def quarters(v):
    """Một ô z14 thành các ô z16 cho lớp nhìn gần, chỉ lấy ô có mây: chỗ vá đặc (đã trừ mép tan dần) gần trùng với mây."""
    from PIL import Image

    rgb = Image.fromarray(np.clip(v[..., :3], 0, 255).astype(np.uint8))
    out = []
    for j in range(4):
        for i in range(4):
            if (v[j * 64 : j * 64 + 64, i * 64 : i * 64 + 64, 3] > 250).mean() > 0.03:
                box = (i * 64, j * 64, i * 64 + 64, j * 64 + 64)
                out.append(
                    (i, j, webp(np.asarray(rgb.resize((256, 256), Image.BICUBIC, box=box)), quality=84))
                )
    return out


def pack():
    """Đóng ô: anh-va (z11-14, mép tan dần) phủ lên bản đồ; anh-va-gan (z16, đặc) thay ảnh cho lớp nhìn gần."""

    from pmtiles.tile import Compression, TileType

    todo = [f for f in frames() if (DIR / "khop" / f"{f['id']}.png").exists()]
    boxes = np.array([bounds(f) for f in todo])
    lon, lat = lonlat([boxes[:, 0].min(), boxes[:, 2].max()], [boxes[:, 1].min(), boxes[:, 3].max()])
    box = [float(lon[0]), float(lat[0]), float(lon[1]), float(lat[1])]
    note = {
        "attribution": "Contains modified Copernicus Sentinel data 2023-2026",
        "name": "Vá mây Sentinel-2",
    }
    close, store, near = TileStore(OUT / "anh-va-gan-3.pmtiles"), TileStore(OUT / "anh-va-3.pmtiles"), []
    pool = ThreadPoolExecutor(6)
    for group in clusters(todo):
        level = gather(group)
        for (x, y), parts in zip(level, pool.map(quarters, level.values()), strict=True):
            for i, j, data in parts:
                close.add(16, x * 4 + i, y * 4 + j, data)
                near.append(f"{x * 4 + i}/{y * 4 + j}")
        for z in range(Z, 10, -1):
            shown = {k: v for k, v in level.items() if v[..., 3].max() >= 4}
            for (x, y), data in zip(
                shown, pool.map(lambda v: webp(v, quality=88, exact=True), shown.values()), strict=True
            ):
                store.add(z, x, y, data)
            up = defaultdict(lambda: np.zeros((256, 256, 4), np.float32))
            for (x, y), v in level.items():
                flat = v.copy()
                flat[..., :3] *= flat[..., 3:]
                m = flat.reshape(128, 2, 128, 2, 4).mean((1, 3))
                m[..., :3] /= np.maximum(m[..., 3:], 1e-6)
                up[x // 2, y // 2][
                    (y % 2) * 128 : (y % 2) * 128 + 128, (x % 2) * 128 : (x % 2) * 128 + 128
                ] = m
            level = up
        print(len(group), "khung", flush=True)
    close.close(TileType.WEBP, Compression.NONE, box, 16, 16, note | {"tiles": near})
    store.close(TileType.WEBP, Compression.NONE, box, 11, Z, note)
    print(f"{len(todo)} khung, {len(near)} ô nhìn gần")


if __name__ == "__main__":
    step, *rest = sys.argv[1:]
    if step == "luoi":
        scan_grid()
    elif step == "tim":
        find_clouds(rest[0])
    elif step == "khung":
        make_frames(rest[0])
    elif step == "ghep":
        compose_all(int(rest[0]) if rest else 3)
    elif step == "khop":
        match_all(*rest)
    elif step == "dong":
        pack()

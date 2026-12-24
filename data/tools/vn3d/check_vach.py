"""Kiểm vach-3.pmtiles: python check_vach.py [phần thứ mấy] [tổng số phần]   (không có gì sai thì mã thoát 0; chia phần để chạy song song)

Từng ô z14: ngoài vùng của da_voi.py độ cao phải trùng số đo terrain.pmtiles; trong vùng thì đỉnh núi, nhà và mặt đường giữ nguyên,
và phần 20% cao nhất của mỗi ngọn không được phẳng hơn số đo.
"""
import io
import sys

import geopandas as gpd
import numpy as np
import shapely
from common import HALF, OUT, SRC, lonlat
from PIL import Image
from pmtiles.reader import MmapSource, all_tiles
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy.ndimage import label, maximum_filter
from vach import PX, Base, Z, disc, house_spots, reader, smooth_source

STEP = 1 / 8  # bước ghi độ cao của tệp (m)


def slope(z, real):
    gy, gx = np.gradient(z, real)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def crowns(z, src, inside, real):
    """Từng ngọn cao trên 60 m: diện tích 20% cao nhất, phần dưới 10 độ trong đó, độ dốc lưng chừng (bách phân vị 75). Trả về theo số đo và theo tệp."""
    q, out = round(250 / real), []
    near, sl = disc(q), (slope(src, real), slope(z, real))
    for i, j in np.argwhere((src == maximum_filter(src, 2 * round(200 / real) + 1)) & (inside > 0)):
        if min(i, j) < q or max(i, j) >= 256 - q or src[i, j] - src[i - q : i + q + 1, j - q : j + q + 1][near].min() < 60:
            continue
        w, row = np.s_[i - q : i + q + 1, j - q : j + q + 1], []
        for h, d in zip((src, z), sl, strict=True):
            low, top = h[w][near].min(), h[i, j]
            k = label((h[w] >= top - 0.2 * (top - low)) & near)[0]
            crown, flank = k == k[q, q], near & (h[w] > low + 0.3 * (top - low)) & (h[w] < low + 0.7 * (top - low))
            row += [crown.sum(), (d[w][crown] < 10).sum(), np.percentile(d[w][flank], 75) if flank.any() else 0]
        out.append(row)
    return np.array(out, "f8").reshape(-1, 6)


def main(part, parts):
    zone = gpd.read_parquet(SRC / "da-voi" / "vung-2.parquet").to_crs(3857).geometry.union_all()
    shapely.prepare(zone)
    base, homes = Base(reader("terrain")), reader("houses")
    far, tops, houses, hills, tiles, block, spots = 0.0, [], [], [], 0, None, None
    with (OUT / "vach-3.pmtiles").open("rb") as f:
        for (z, x, y), data in all_tiles(MmapSource(f)):
            if z != Z or (x >> 3) % parts != part:
                continue
            tiles += 1
            a = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"), "f4")
            v = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
            cols, rows = np.arange(x * 256, x * 256 + 256), np.arange(y * 256, y * 256 + 256)
            west, north = cols[0] * PX - HALF, HALF - rows[0] * PX
            box = shapely.box(west, north - 256 * PX, west + 256 * PX, north)
            inside = np.full((256, 256), zone.contains(box), "u1") if zone.contains(box) or not zone.intersects(box) else rasterize([zone.intersection(box)], (256, 256), transform=Affine(PX, 0, west, 0, -PX, north), dtype="u1")
            plain = base.at(cols, rows)
            if not inside.all():
                far = max(far, float(np.abs(v - plain)[inside == 0].max()))
            src = smooth_source(*lonlat((cols + 0.5) * PX - HALF, HALF - (rows + 0.5) * PX))
            # Đỉnh: cao nhất trong bán kính chừng 200 m và cao hơn xung quanh rõ rệt.
            peak = (src == maximum_filter(src, 47)) & (inside > 0) & (src - src.min() > 60)
            peak[[0, -1]] = peak[:, [0, -1]] = False
            tops.append((v - src)[peak])
            hills.append(crowns(v, src, inside, PX * np.cos(np.radians(lonlat(west, north)[1]))))
            if (x >> 3, y >> 3) != block:
                block = (x >> 3, y >> 3)
                spots = house_spots(homes, *block).astype(int)
            s = spots[(spots[:, 0] // 256 == x) & (spots[:, 1] // 256 == y)] % 256
            # Mép vùng pha giữa hai phép nội suy của cùng số đo (z12 và nguồn 30 m): chỉ phần vượt ra ngoài hai giá trị đó mới là do làm vách.
            off = np.maximum(np.maximum(np.minimum(src, plain) - v, v - np.maximum(src, plain)), 0)
            houses.append(off[s[:, 1], s[:, 0]][inside[s[:, 1], s[:, 0]] > 0])
    tops, houses = np.concatenate(tops), np.concatenate(houses)
    print(f"{tiles} ô z14; ngoài vùng lệch nhiều nhất {far:.2f} m")
    print(f"{len(tops)} đỉnh: lệch trung vị {np.median(tops):+.2f} m, 1%..99% {np.percentile(tops, 1):+.1f}..{np.percentile(tops, 99):+.1f} m")
    print(f"{len(houses)} nhà trong vùng: lệch 50% {np.median(houses):.2f} m, 99% {np.percentile(houses, 99):.2f} m, lớn nhất {houses.max():.2f} m")
    h = np.concatenate(hills)
    was, now = h[:, 1].sum() / h[:, 0].sum(), h[:, 4].sum() / h[:, 3].sum()
    flatter = (h[:, 4] / h[:, 3] > h[:, 1] / h[:, 0] + 0.02).mean()
    print(f"{len(h)} ngọn: phẳng dưới 10 độ trong 20% cao nhất {was:.1%} -> {now:.1%}, {flatter:.1%} số ngọn phẳng thêm quá 2 điểm; lưng chừng dốc trung vị {np.median(h[:, 2]):.0f} -> {np.median(h[:, 5]):.0f} độ")
    if now > was or flatter > 0.05 or far > STEP or abs(np.median(tops)) > 1 or np.percentile(houses, 99) > 1:
        sys.exit("CHƯA ĐẠT")


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1))

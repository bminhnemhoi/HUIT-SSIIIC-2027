"""Ảnh vá mây cho màn 3D Đông Hòa: cắt từ bộ vá cả nước (data/tools/vn3d/va_may.py) thành một ảnh trong suốt, chạy được khi mất mạng.

Chạy: python -X utf8 data/tools/build_va_may_3d.py <anh-va-2.pmtiles>
Nguồn: Copernicus Sentinel-2 L2A ("Contains modified Copernicus Sentinel data 2023-2026").
Cần pmtiles, numpy, pillow, scipy; không thuộc phụ thuộc của backend.
"""

import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pmtiles.reader import MmapSource, Reader
from scipy import ndimage

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/dong-hoa"
Z, N = 14, 2**14
# Cạnh dài nhất (điểm ảnh) để vừa bộ nhớ card đồ họa yếu.
MOST = 2048
# Mảng nhỏ hơn chừng này điểm ảnh thì bỏ.
LEAST = 1500

meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
west, south, east, north = meta["demBounds"]


def tile(lon: float, lat: float) -> tuple[int, int]:
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2
    return int((lon + 180) / 360 * N), int(y * N)


def lonlat(px: float, py: float) -> tuple[float, float]:
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / 256 / N))))
    return round(px / 256 / N * 360 - 180, 6), round(lat, 6)


(x0, y0), (x1, y1) = tile(west, north), tile(east, south)
sheet = Image.new("RGBA", ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
with open(sys.argv[1], "rb") as f:
    tiles = Reader(MmapSource(f))
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if data := tiles.get(Z, x, y):
                sheet.paste(Image.open(io.BytesIO(data)).convert("RGBA"), ((x - x0) * 256, (y - y0) * 256))

# Chỉ giữ mảng gần như toàn rừng: phố, bãi cát, hồ cạn và nước nông vốn sáng màu, bộ dò hay nhận nhầm là mây, phủ lên thì mất nét.
pix = np.asarray(sheet).copy()
spots, _ = ndimage.label(pix[..., 3] > 8)
for i, at in enumerate(ndimage.find_objects(spots), 1):
    mine = spots[at] == i
    r, g, b = pix[at][mine][:, :3].astype(int).T
    if ((g > np.maximum(r, b) + 4) & (r < 80)).mean() < 0.8 or mine.sum() < LEAST:
        pix[at][..., 3][mine] = 0
sheet = Image.fromarray(pix)
alpha = pix[..., 3] > 8
cols, rows = np.flatnonzero(alpha.any(0)), np.flatnonzero(alpha.any(1))
left, top, right, bottom = int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1
cut = sheet.crop((left, top, right, bottom))
cut.thumbnail((MOST, MOST), Image.Resampling.LANCZOS)
cut.save(OUT / "va-may.webp", quality=86, method=6)
w, n = lonlat(x0 * 256 + left, y0 * 256 + top)
e, s = lonlat(x0 * 256 + right, y0 * 256 + bottom)
meta["patch"] = [w, s, e, n]
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(cut.size, meta["patch"], (OUT / "va-may.webp").stat().st_size // 1024, "KB")

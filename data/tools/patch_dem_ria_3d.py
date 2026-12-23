"""Vá độ cao quanh rìa màn 3D Đông Hòa bằng số đo Copernicus GLO-30 thật.

`build_toan_canh_3d.py` chỉ có độ cao trong `baseBounds`, ngoài đó kéo dài giá trị ở mép nên biển bị đội lên thành đồi.
Script này viết lại các điểm ảnh ngoài khung, thêm ô còn thiếu, và ghi `demBounds` vào meta.json. Chạy sau script kia.
Chạy: python -X utf8 data/tools/patch_dem_ria_3d.py <thư mục có N12E109.tif, N13E109.tif>
Cần rasterio, scipy, numpy, pillow; không thuộc phụ thuộc của backend.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.merge import merge
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/dong-hoa"
WIDE = (109.08, 12.70, 109.70, 13.27)  # tây, nam, đông, bắc

meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
bw, bs, be, bn = meta["baseBounds"]
files = [rasterio.open(Path(sys.argv[1]) / f"{n}.tif") for n in ("N12E109", "N13E109")]
real, tf = merge(files, bounds=(WIDE[0] - 0.05, WIDE[1] - 0.05, WIDE[2] + 0.05, WIDE[3] + 0.05), nodata=0)
real = np.maximum(gaussian_filter(np.nan_to_num(real[0].astype("float64")), 0.8), 0)


def tile_of(lon: float, lat: float, z: int) -> tuple[float, float]:
    n = 2**z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


new = fixed = 0
for z in range(8, 14):
    n = 2**z
    (ax, ay), (cx, cy) = tile_of(WIDE[0], WIDE[3], z), tile_of(WIDE[2], WIDE[1], z)
    for tx in range(int(ax), int(cx) + 1):
        for ty in range(int(ay), int(cy) + 1):
            u = (np.arange(256) + 0.5) / 256
            lon = (tx + u) / n * 360 - 180
            lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (ty + u) / n))))
            rr, cc = np.meshgrid((lat - tf.f) / tf.e - 0.5, (lon - tf.c) / tf.a - 0.5, indexing="ij")
            v = map_coordinates(real, [rr, cc], order=1, mode="constant", cval=0)
            f = OUT / "dem" / str(z) / str(tx) / f"{ty}.png"
            if f.exists():
                p = np.asarray(Image.open(f).convert("RGB")).astype("float64")
                old = p[..., 0] * 256 + p[..., 1] + p[..., 2] / 256 - 32768
                la, lo = np.meshgrid(lat, lon, indexing="ij")
                outside = (lo < bw) | (lo > be) | (la < bs) | (la > bn)
                if not outside.any():
                    continue
                v = np.where(outside, v, old)
                fixed += 1
            else:
                f.parent.mkdir(parents=True, exist_ok=True)
                new += 1
            v = v + 32768
            Image.fromarray(np.dstack([v // 256, v % 256, (v * 256) % 256]).astype("uint8")).save(f, optimize=True)
meta["demBounds"] = list(WIDE)
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("ô mới", new, "ô sửa rìa", fixed)

"""Cắt lớp đất trồng trọt của phường Đông Hòa cho màn Toàn cảnh 3D.

Nguồn: ESA WorldCover 10 m 2021 v200 (CC BY 4.0), lớp 40 "Cropland", đọc thẳng cửa sổ cần dùng từ kho công khai của ESA:
  https://esa-worldcover.org/en/data-access
© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.

WorldCover chỉ biết đây là đất trồng trọt, không biết trồng cây gì: hình cây lúa trên màn 3D là minh họa.

  uv run --with rasterio --with pillow python data/tools/build_dat_trong_3d.py
Ra web/public/geo3d/dong-hoa/dat-trong.png: ảnh xám, cùng khung và phép chiếu với base.webp, 255 là đất trồng trọt.
"""

import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds

DIR = Path(__file__).resolve().parents[2] / "web/public/geo3d/dong-hoa"
URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N12E108_Map.tif"
CROPLAND = 40
WIDTH = 1530

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bounds = transform_bounds("EPSG:4326", "EPSG:3857", *json.loads((DIR / "meta.json").read_text("utf-8"))["baseBounds"])
    height = round(WIDTH * (bounds[3] - bounds[1]) / (bounds[2] - bounds[0]))
    with rasterio.open(f"/vsicurl/{URL}") as src:
        # Đọc dày gấp đôi rồi thu lại, để mép ruộng mịn thay vì bậc thang 10 m.
        with WarpedVRT(src, crs="EPSG:3857", transform=from_bounds(*bounds, WIDTH * 2, height * 2), width=WIDTH * 2, height=height * 2, resampling=Resampling.nearest) as vrt:
            crop = vrt.read(1) == CROPLAND
    im = Image.fromarray((crop * 255).astype(np.uint8)).resize((WIDTH, height), Image.Resampling.BOX)
    im.save(DIR / "dat-trong.png", optimize=True)
    print(im.size, f"{crop.mean():.1%} đất trồng trọt", (DIR / "dat-trong.png").stat().st_size // 1024, "KB")

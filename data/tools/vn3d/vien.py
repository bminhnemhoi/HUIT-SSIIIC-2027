"""Vành địa hình ngoài biên giới phía tây và bắc -> vien.pmtiles, cùng kiểu ô với terrain.pmtiles (z5-z12).

  python vien.py [thư mục ra]     khoảng vài phút, dưới 1 GB bộ nhớ

terrain.pmtiles dừng ở khung common.BOXES: đứng ở Đồng Văn hay Điện Biên nhìn ra thì núi cụt thành vực. Tệp này chứa ô z12 trong common.RIM và mọi ô cha của
chúng, ô cha ghép đủ cả hai bên. Web đọc tệp này trước, không có mới đọc terrain.pmtiles (sharp-dem.ts).
"""
import io
import sys
import time
from pathlib import Path

import numpy as np
from common import BOXES, OUT, RIM, TileStore, tile_range
from PIL import Image
from pmtiles.reader import MmapSource, Reader
from pmtiles.tile import Compression, TileType
from terrain import ZMAX, ZMIN, encode, join, sample, tile_lonlat


def tiles(boxes):
    out = set()
    for b in boxes:
        x0, y0, x1, y1 = tile_range(b, ZMAX)
        out |= {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    return out


def main(out):
    with (OUT / "terrain.pmtiles").open("rb") as f:
        base = Reader(MmapSource(f))
    new = tiles(RIM) - tiles(BOXES)
    want = {ZMAX: new}
    for z in range(ZMAX, ZMIN, -1):
        want[z - 1] = {(x >> 1, y >> 1) for x, y in want[z]}
    store, t0 = TileStore(out / "vien.pmtiles"), time.time()

    def build(z, x, y):
        if (x, y) not in want[z]:
            b = base.get(z, x, y)
            if not b:
                return None
            a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), "f4")
            return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        v = sample(*tile_lonlat(z, x, y)) if z == ZMAX else join([build(z + 1, 2 * x + i, 2 * y + j) for j in (0, 1) for i in (0, 1)])
        store.add(z, x, y, encode(np.zeros((256, 256), "f4") if v is None else v))
        return v

    for k, (x, y) in enumerate(sorted(want[ZMIN], key=lambda t: (t[1], t[0]))):
        build(ZMIN, x, y)
        print(f"  gốc {k + 1}/{len(want[ZMIN])}, {time.time() - t0:.0f} giây", flush=True)
    w, s = min(b[0] for b in RIM), min(b[1] for b in RIM)
    e, n = max(b[2] for b in RIM), max(b[3] for b in RIM)
    store.close(TileType.PNG, Compression.NONE, [w, s, e, n], ZMIN, ZMAX, {
        "name": "Địa hình ngoài biên giới", "encoding": "terrarium", "tileSize": 256,
        "attribution": "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"})


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)

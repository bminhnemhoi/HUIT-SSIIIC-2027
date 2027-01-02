"""Cắt dữ liệu độ cao Copernicus DEM GLO-30 quanh các vùng ngập tham chiếu cho sa bàn 3D.

Chạy:  python -I web/scripts/build-dem.py --raw <thư mục chứa các ô .tif> --zones data/reference/flood_zones.geojson --out web/public/dem

Đầu vào: các ô GeoTIFF 1°x1° của Copernicus DEM GLO-30 (tải từ s3://copernicus-dem-30m, tên Copernicus_DSM_COG_10_<N..>_00_<E...>_00_DEM).
Đầu ra:  s1-glo30.json (mô tả, nguồn, mã băm đầu vào, câu ghi nguồn bắt buộc) và s1-glo30.bin (int16 little-endian, đơn vị decimét).

Mỗi vùng ngập có một cửa sổ riêng (hộp bao + 0,005° mỗi phía, khoảng 550 m); điểm nằm ngoài mọi cửa sổ thì sa bàn dùng nền phẳng.
Dữ liệu là mô hình BỀ MẶT (DSM, gồm cả tán cây và mái nhà), nên làm trơn bằng trung vị 3x3 để bớt gai nhọn của từng ngôi nhà
hay cây lẻ; việc này là "chỉnh sửa" theo giấy phép, nên câu ghi nguồn dùng dạng "produced using ...".
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

CELL_DEG = 1 / 3600
MARGIN_DEG = 0.005
# Giấy phép Copernicus WorldDEM-30, Điều 6(b) và 6(c): nguyên văn câu bắt buộc.
NOTICE = (
    "produced using Copernicus WorldDEM-30 \u00a9 DLR e.V. 2010-2014 and \u00a9 Airbus Defence and Space GmbH 2014-2018 "
    "provided under COPERNICUS by the European Union and ESA; all rights reserved"
)
DISCLAIMER = "The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30."
TILE_RE = re.compile(r"N(\d+)_00_E(\d+)_00")


def digest(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def median3(a: np.ndarray) -> np.ndarray:
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    stack = [p[dy : dy + h, dx : dx + w] for dy in range(3) for dx in range(3)]
    return np.median(np.stack(stack), axis=0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--zones", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    tiles: dict[tuple[int, int], np.ndarray] = {}
    inputs = []
    for tif in sorted(args.raw.glob("*.tif")):
        m = TILE_RE.search(tif.name)
        if not m:
            continue
        lat0, lon0 = int(m.group(1)), int(m.group(2))
        im = Image.open(tif)
        arr = np.array(im, dtype=np.float32)
        assert arr.shape == (3600, 3600), (tif.name, arr.shape)
        # Điểm gốc (góc tây bắc) lấy từ thẻ ModelTiepoint của chính tệp, đối chiếu với tên ô.
        tie = im.tag_v2[33922]
        assert abs(tie[3] - lon0) < 1e-9 and abs(tie[4] - (lat0 + 1)) < 1e-9, (tif.name, tie)
        scale = im.tag_v2[33550]
        assert abs(scale[0] - CELL_DEG) < 1e-12 and abs(scale[1] - CELL_DEG) < 1e-12, scale
        tiles[(lat0, lon0)] = arr
        inputs.append({"name": tif.name, "bytes": tif.stat().st_size, "md5": digest(tif, "md5"), "sha256": digest(tif, "sha256")})
    if not tiles:
        print("không có ô .tif nào", file=sys.stderr)
        return 1

    # Ghép các ô thành một mảnh (có vùng vắt qua ranh giữa hai ô) rồi mới làm trơn, để đường ghép không để lại vết.
    lats = [k[0] for k in tiles]
    lons = [k[1] for k in tiles]
    lat_min, lat_max, lon_min, lon_max = min(lats), max(lats), min(lons), max(lons)
    mosaic = np.full(((lat_max - lat_min + 1) * 3600, (lon_max - lon_min + 1) * 3600), np.nan, dtype=np.float32)
    for (lat0, lon0), arr in tiles.items():
        r = (lat_max - lat0) * 3600
        c = (lon0 - lon_min) * 3600
        mosaic[r : r + 3600, c : c + 3600] = arr
    smooth = median3(mosaic)
    north0, west0 = lat_max + 1, lon_min

    zones = json.loads(args.zones.read_text(encoding="utf-8"))["features"]
    windows, chunks, offset = [], [], 0
    for f in zones:
        ring = f["geometry"]["coordinates"][0]
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        c0 = int(np.floor((min(xs) - MARGIN_DEG - west0) / CELL_DEG))
        c1 = int(np.ceil((max(xs) + MARGIN_DEG - west0) / CELL_DEG))
        r0 = int(np.floor((north0 - (max(ys) + MARGIN_DEG)) / CELL_DEG))
        r1 = int(np.ceil((north0 - (min(ys) - MARGIN_DEG)) / CELL_DEG))
        assert 0 <= c0 < c1 <= mosaic.shape[1] and 0 <= r0 < r1 <= mosaic.shape[0], f"{f['properties']['zone_id']} nằm ngoài các ô đã tải"
        crop = smooth[r0:r1, c0:c1]
        assert not np.isnan(crop).any(), f"{f['properties']['zone_id']} có ô thiếu dữ liệu"
        dm = np.clip(np.rint(crop * 10), -32768, 32767).astype("<i2")
        windows.append(
            {
                "id": f["properties"]["zone_id"],
                "west": round(west0 + c0 * CELL_DEG, 10),
                "north": round(north0 - r0 * CELL_DEG, 10),
                "cols": int(dm.shape[1]),
                "rows": int(dm.shape[0]),
                "offset": offset,
                "min_m": float(dm.min()) / 10,
                "max_m": float(dm.max()) / 10,
            }
        )
        chunks.append(dm.tobytes())
        offset += dm.size

    args.out.mkdir(parents=True, exist_ok=True)
    blob = b"".join(chunks)
    (args.out / "s1-glo30.bin").write_bytes(blob)
    meta = {
        "version": 1,
        "source": "Copernicus DEM GLO-30 (WorldDEM-30), digital surface model, 1 arc-second",
        "unit": "decimetre",
        "cell_deg": CELL_DEG,
        "pixel_model": "area: pixel (i, j) covers [west + i*cell, west + (i+1)*cell]; samples are taken at cell centres",
        "smoothing": "median 3x3",
        "notice": NOTICE,
        "disclaimer": DISCLAIMER,
        "inputs": inputs,
        "bin_sha256": hashlib.sha256(blob).hexdigest(),
        "bin_bytes": len(blob),
        "windows": windows,
    }
    (args.out / "s1-glo30.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(windows)} cửa sổ, {offset} ô, {len(blob)} byte")
    for w in windows:
        print(f"  {w['id']}: {w['cols']}x{w['rows']}  độ cao {w['min_m']:.1f} đến {w['max_m']:.1f} m")
    return 0


if __name__ == "__main__":
    sys.exit(main())

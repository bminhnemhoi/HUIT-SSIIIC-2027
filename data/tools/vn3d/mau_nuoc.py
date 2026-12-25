"""Màu nước sông hồ cả nước -> web/public/geo3d/vat-lieu/mau-nuoc.webp, để web kéo ảnh chụp sông về một màu theo vùng.

  python mau_nuoc.py tai     đọc bản thu nhỏ 80 m của ảnh trung vị Sentinel-2 cả năm, chỉ giữ điểm nước -> src/mau-nuoc
  python mau_nuoc.py ghep    tấm màu, và in màu vài con sông để so bằng mắt

Nguồn: ESA WorldCover 2021 v200, Sentinel-2 RGBNIR composite (CC BY 4.0, chứa dữ liệu Copernicus Sentinel 2021 đã chỉnh sửa),
https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com. Điểm nước lấy theo đa giác sông hồ trong src/stage/water.parquet.
Tấm: nửa trái là sông, nửa phải là hồ (hồ cạnh sông phù sa vẫn xanh). Mỗi nửa: kinh độ 102-110, vĩ độ 8-23,6 (hàng chia đều theo Mercator), mỗi điểm khoảng 1,8 km. Nâu hay xanh là theo số đo.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import numpy as np
import rasterio
import shapely
from common import SRC
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from scipy import ndimage as nd

D = SRC / "mau-nuoc"
RA = Path(__file__).parents[3] / "web/public/geo3d/vat-lieu/mau-nuoc.webp"
URL = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/N{a:02d}/ESA_WorldCover_10m_2021_v200_N{a:02d}E{o:03d}_S2RGBNIR.tif"
W, S, E, N = 102.0, 8.0, 110.0, 23.6
COT = 480
PX = 1500  # điểm một cạnh của ô 1 độ
NHO = 20000  # m2 trên lưới Mercator: bỏ ao nhỏ, điểm 80 m của nó lẫn bờ


def my(lat):
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


HANG = round(COT * (my(N) - my(S)) / np.radians(E - W))


def mot_o(v):
    a, o, hinh, la_ho = v
    dst = D / f"N{a:02d}E{o:03d}.npz"
    if dst.exists():
        return f"{dst.stem} có rồi"
    if not hinh:
        return f"{dst.stem} không có sông"
    try:
        with rasterio.open(URL.format(a=a, o=o)) as r:
            b = r.read(out_shape=(4, PX, PX)).astype("f4") / 1e4
    except rasterio.errors.RasterioIOError as e:
        return f"{dst.stem} LỖI {str(e)[:80]}"
    phu = rasterize(zip(hinh, np.where(la_ho, 2, 1), strict=True), (PX, PX), transform=from_bounds(o, a, o + 1, a + 1, PX, PX), dtype="u1")
    # Bỏ một điểm sát bờ khi sông đủ rộng; bãi cát nổi và bèo có cận hồng ngoại cao nên bị loại.
    trong = nd.binary_erosion(phu > 0, np.ones((3, 3)))
    ok = (phu > 0) & (b[:3].min(0) > 0) & (b[3] < b[1]) & (b[:3].max(0) < 0.3)
    y, x = np.nonzero(ok)
    tam = dst.with_suffix(".tmp.npz")
    np.savez_compressed(tam, x=o + (x + 0.5) / PX, y=a + 1 - (y + 0.5) / PX, pxa=b[:, y, x].T, trong=trong[y, x], ho=phu[y, x] == 2)
    tam.replace(dst)
    return f"{dst.stem} {len(y)} điểm nước"


def tai():
    D.mkdir(parents=True, exist_ok=True)
    c = duckdb.connect()
    c.execute("load spatial")
    d = c.execute(f"""select ST_AsWKB(ST_Transform(geometry,'EPSG:3857','OGC:CRS84',true)), class not in ('river','canal','stream','tidal_channel','dock') from '{(SRC / "stage/water.parquet").as_posix()}'
        where class not in ('ocean','lagoon','salt_pond','fishpond','wastewater') and ST_Area(geometry)>{NHO}""").fetchall()
    g, ho = shapely.from_wkb([bytes(r[0]) for r in d]), np.array([r[1] for r in d])
    t = shapely.STRtree(g)
    viec = []
    for a in range(int(S), 24):
        for o in range(int(W), int(E)):
            i = t.query(shapely.box(o, a, o + 1, a + 1), predicate="intersects")
            viec.append((a, o, list(g[i]), ho[i]))
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="60", GDAL_HTTP_MAX_RETRY="3", GDAL_CACHEMAX=128), ThreadPoolExecutor(6) as ex:
        for s in ex.map(mot_o, viec):
            print(s, flush=True)


def hop_canh(c, ho):
    """Tỉ lệ đỏ / lục đo được chọn chỗ đứng trên dải màu: sông từ xanh lục tới nâu phù sa, hồ chỉ tới xanh ô liu vì hồ đục là do tảo.
    Các màu của dải là tô tay cho hợp cảnh, không phải số đo."""
    t = c[..., 0] / np.maximum(c[..., 1], 1e-4)
    do = [0.170, 0.225, 0.275, 0.310] if ho else [0.170, 0.225, 0.300, 0.450]
    return np.stack([np.interp(t, [0.60, 0.72, 0.83, 0.89], k) for k in (do, [0.325, 0.365, 0.388, 0.392], [0.315, 0.315, 0.297, 0.282])], -1)


def mot_nua(o, ho):
    """Gom điểm nước của sông (hoặc hồ) vào lưới; chỗ không có số đo lấy theo nước cùng loại quanh đó, gần trước xa sau."""
    tong, can = np.zeros((HANG, COT, 3)), np.zeros((HANG, COT))
    for d in o:
        # Điểm lẫn bãi cát, cỏ, bèo sáng ở cận hồng ngoại: bỏ hẳn. Nước sát bờ chỉ dùng khi quanh đó không có nước nào khác.
        ok = (d["ho"] == ho) & (d["pxa"][:, 3] < 0.55 * d["pxa"][:, 1])
        nang = np.where(d["trong"], 1.0, 0.1)[ok]
        i = ((my(N) - my(d["y"][ok])) / (my(N) - my(S)) * HANG).astype(int).clip(0, HANG - 1)
        j = ((d["x"][ok] - W) / (E - W) * COT).astype(int).clip(0, COT - 1)
        np.add.at(can, (i, j), nang)
        for k in range(3):
            np.add.at(tong[..., k], (i, j), d["pxa"][ok, k] * nang)
    ra, du = np.zeros_like(tong), np.zeros_like(can)
    for s, k in ((1.2, 1.0), (4, 0.05), (14, 2e-3), (60, 1e-5)):
        ra += k * np.stack([nd.gaussian_filter(tong[..., c], s) for c in range(3)], -1)
        du += k * nd.gaussian_filter(can, s)
    return ra / np.maximum(du, 1e-12)[..., None], can


def ghep():
    o = [dict(np.load(p)) for p in sorted(D.glob("N??E???.npz"))]
    nua = [mot_nua(o, ho) for ho in (False, True)]
    v = np.concatenate([hop_canh(p, ho) for ho, (p, _) in enumerate(nua)], 1)
    Image.fromarray(np.round(v * 255).astype("u1")).save(RA, lossless=True, quality=100, method=6)
    print(RA.name, v.shape, RA.stat().st_size // 1024, "KB")
    for ten, (o, a) in {"Hồng ở Hà Nội": (105.87, 21.04), "Đuống": (105.95, 21.07), "Hậu ở Cần Thơ": (105.80, 10.03), "Tiền ở Vĩnh Long": (105.95, 10.27), "Hàn": (108.227, 16.07), "Nhật Lệ": (106.62, 17.47),
                        "Đà Rằng": (109.29, 13.08), "Hương": (107.57, 16.45), "Sài Gòn": (106.72, 10.79), "Lam": (105.70, 18.65), "Mã": (105.85, 19.80), "hồ Tây": (105.825, 21.055), "hồ Vũng Tàu": (107.10, 10.37), "hồ Hòa Bình": (105.2, 20.78)}.items():
        i, j = int((my(N) - my(a)) / (my(N) - my(S)) * HANG), int((o - W) / (E - W) * COT)
        ho = ten.startswith("hồ")
        print(f"{ten:18s}", np.round(v[i, j + COT * ho] * 255).astype(int), "đo", np.round(nua[ho][0][i, j], 3), "cân", round(float(nua[ho][1][i, j]), 1))


if __name__ == "__main__":
    {"tai": tai, "ghep": ghep}[sys.argv[1]]()

"""Biển: bờ, độ sâu, độ đục, bãi cát -> bien.pmtiles (ô z0-z13) để web vẽ mặt nước thay ảnh chụp.

  python bien.py tai            tải nguồn vào src/bien (có rồi thì bỏ qua)
  python bien.py nen            lưới thô 30 giây cung và đa giác bãi, rạn, kè -> src/bien/nen (khoảng một phút)
  python bien.py goc [i n]      dựng các ô gốc z9 vào src/bien/goc; i n: phần thứ i trong n phần, để chạy song song
  python bien.py ghep [thu]     out/bien.pmtiles và out/manifest-bien.json

Ô: WebP không mất dữ liệu, 258 x 516 điểm, RGB. Mỗi nửa 258 x 258 gồm 256 điểm của ô và viền một điểm của ô bên cạnh.
  Nửa trên  R bờ: khoảng cách tới đất (m), biển dương, đất âm: 128 + 127 * asinh(d / 60) / asinh(1600 / 60)
            G sâu: 255 * ln(1 + m / 3) / ln(2001), sát bờ hạ dần về 0 theo khoảng cách
            B phủ: phần ô là biển, 0-255
  Nửa dưới  R bãi: 255 là bờ cát hướng ra biển (chỗ có bọt sóng), 0 là đá, kè, cảng, trong sông
            G đục: 255 * ln(kd / 0,03) / ln(3 / 0,03), kd là hệ số tắt sáng Kd490 (1/m)
            B nước sông: 255 là biển hẳn, giảm về 0 ở chỗ giáp cửa sông
Mức z10-z13 chỉ có ở gần bờ và rạn; nơi không có ô thì lấy ô cha. Độ sâu chỉ để tô màu, không dùng cho hàng hải.
"""
import io
import json
import math
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import numpy as np
from common import BOXES, HALF, OUT, SRC, TileStore, lonlat, merc

B = SRC / "bien"
O_GOC = B / os.environ.get("BIEN_GOC", "goc")  # dựng lại thì ghi sang thư mục mới, giữ bản cũ
UA = {"User-Agent": "open-map-tiles-builder/1.0"}
ETOPO = "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data"
KD = "https://oceanwatch.pifsc.noaa.gov/erddap/griddap/noaa_snpp_kd490_monthly"
VUNG = (95.0, 0.0, 125.0, 28.0)  # Biển Đông: có mức z7-z9
RONG = (60.0, -35.0, 160.0, 55.0)  # khung kéo được của bản đồ: tới z6
GOC, DAY, XA = 9, 13, 6
PAD = 96  # điểm đệm quanh ô gốc ở z13, khoảng 1,7 km
XA_BO = 1600.0
TRIEU = (106.88, 10.33, 107.02, 10.42)  # bãi triều Cần Giờ: OpenStreetMap ghi là đất, WorldCover ghi nước quanh năm


# ---------- tải ----------
def lay(url, dst, data=None):
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        t = dst.with_name(dst.name + ".tmp")
        with urllib.request.urlopen(urllib.request.Request(url, data, UA), timeout=180) as r, t.open("wb") as f:
            while b := r.read(1 << 20):
                f.write(b)
        t.replace(dst)
    print(dst.name, dst.stat().st_size, flush=True)


def tai():
    viec = [(f"{ETOPO}/15s/15s_surface_elev_gtif/ETOPO_2022_v1_15s_{k}_surface.tif", B / f"ETOPO_2022_v1_15s_{k}_surface.tif") for k in ("N15E090", "N15E105", "N30E090", "N30E105", "N15E120", "N30E120")]
    viec += [(f"{ETOPO}/60s/60s_surface_elev_gtif/ETOPO_2022_v1_60s_N90W180_surface.tif", B / "ETOPO_2022_v1_60s_N90W180_surface.tif"),
             ("https://naciscdn.org/naturalearth/10m/physical/ne_10m_land.zip", B / "ne_10m_land.zip")]
    with urllib.request.urlopen(urllib.request.Request(f"{KD}.csv?time", headers=UA), timeout=60) as r:
        gio = [t for t in r.read().decode().split()[2:] if t[5:7] in ("03", "04", "05", "06", "07", "08", "09")]
    # Tháng 3 đến tháng 9: ít mây và ít gió mùa đông bắc khuấy bùn.
    viec += [(f"{KD}.nc?" + urllib.parse.quote(f"kd_490[({t})][(28):(-1)][(95):(126)]"), B / "kd" / f"{t[:7]}.nc") for t in gio[-32:]]
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda v: lay(*v), viec))
    for ten, (w, s, e, n) in (("hoang-sa", BOXES[1]), ("truong-sa", BOXES[2])):
        k = f"({s},{w},{n},{e})"
        q = f'[out:json][timeout:90];(nwr[natural~"^(reef|shoal|beach|sand|coastline)$"]{k};nwr[place~"^(island|islet|reef)$"]{k};);out geom;'
        lay("https://overpass-api.de/api/interpreter", B / f"ran-{ten}.json", urllib.parse.urlencode({"data": q}).encode())


# ---------- lưới thô ----------
BUOC = 1 / 120
W, H = round((VUNG[2] - VUNG[0]) / BUOC), round((VUNG[3] - VUNG[1]) / BUOC)


def mo(a, ok, sigma):
    """Làm mịn chỉ bằng những điểm có số đo; chỗ trống xa quá thì lấy điểm có số gần nhất."""
    from scipy import ndimage as nd

    w = nd.gaussian_filter(ok.astype("f4"), sigma)
    v = nd.gaussian_filter(np.where(ok, a, 0).astype("f4"), sigma) / np.maximum(w, 1e-6)
    i = nd.distance_transform_edt(w < 0.02, return_distances=False, return_indices=True)
    return v[tuple(i)]


def dat_xa():
    import geopandas as gpd

    return gpd.read_file(f"zip://{(B / 'ne_10m_land.zip').as_posix()}").geometry


def to(shapes, tr, shape, **k):
    from rasterio.features import rasterize

    shapes = [g for g in shapes if g is not None and not g.is_empty]
    return rasterize(shapes, shape, transform=tr, fill=0, default_value=1, dtype="u1", **k) if shapes else np.zeros(shape, "u1")


def nen():
    import geopandas as gpd
    import rasterio
    import shapely
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject
    from scipy import ndimage as nd

    d = B / "nen"
    d.mkdir(exist_ok=True)
    tr = from_origin(VUNG[0], VUNG[3], BUOC, BUOC)
    z = np.full((H, W), np.nan, "f4")
    for p in sorted(B.glob("ETOPO_2022_v1_15s_*.tif")):
        with rasterio.open(p) as s:
            t = np.full((H, W), np.nan, "f4")
            reproject(rasterio.band(s, 1), t, dst_transform=tr, dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=Resampling.average)
            z = np.where(np.isnan(z), t, z)
    sea = z < -0.2
    # Hai quần đảo và thềm san hô giữ hình rạn; thềm lục địa làm mịn hơn để không lộ vết tàu đo.
    lon = VUNG[0] + (np.arange(W) + 0.5) * BUOC
    lat = VUNG[3] - (np.arange(H) + 0.5) * BUOC
    ran = nd.gaussian_filter(((lon[None, :] > 110.6) & (lat[:, None] < 17.6)).astype("f4"), 12)
    sau = np.exp(mo(np.log(np.maximum(-z, 0.3)), sea, 2.2) * (1 - ran) + mo(np.log(np.maximum(-z, 0.3)), sea, 0.7) * ran).astype("f4")

    # Độ đục: trung vị nhiều năm, lưới 4 km.
    from scipy.io import netcdf_file

    kd = []
    for p in sorted((B / "kd").glob("*.nc")):
        with netcdf_file(p, mmap=False) as s:  # GDAL đọc loại tệp này ra toàn ô trống
            a, x, y = (np.array(s.variables[k][:]).squeeze() for k in ("kd_490", "longitude", "latitude"))
        kd.append(np.where((a > 0) & (a < 20), a, np.nan).astype("f4"))
        kt = from_origin(x[0] - (x[1] - x[0]) / 2, y[0] + (y[0] - y[1]) / 2, x[1] - x[0], y[0] - y[1])
    kd = np.array(kd)
    ok = np.isfinite(kd).sum(0) >= 4
    med = np.where(ok, np.nanmedian(np.where(ok, kd, 1), 0), 0)
    lg = mo(np.log(np.maximum(med, 0.02)), ok, 0.9).astype("f4")
    duc = np.zeros((H, W), "f4")
    reproject(lg, duc, src_transform=kt, src_crs="EPSG:4326", dst_transform=tr, dst_crs="EPSG:4326", resampling=Resampling.bilinear)
    duc = np.exp(nd.gaussian_filter(duc, 3))

    # Bờ hướng ra biển: phần là biển trong vòng khoảng 4,5 km.
    o = gpd.read_parquet(SRC / "stage" / "water.parquet")
    o = o[o["class"] == "ocean"].geometry
    ll = o.set_crs(3857, allow_override=True).to_crs(4326)
    xa = to(dat_xa(), tr, (H, W)) == 0
    co = to([shapely.box(*g.bounds) for g in ll] + [shapely.box(*b) for b in BOXES], tr, (H, W)) == 1
    ho = nd.uniform_filter(np.where(co, to(ll, tr, (H, W)) == 1, xa).astype("f4"), 9)
    np.savez(d / "luoi.npz", sau=sau, duc=duc, ho=ho)

    # Đa giác bãi, rạn, đá và công trình bờ (mét Mercator).
    da = {"bai": [], "ran": [], "cat": [], "cung": []}
    c = duckdb_ket_noi()
    osm = (SRC / "osm").as_posix()
    dk = {"bai": "tags['natural'] in ('beach','sand') and coalesce(tags['surface'],'') not in ('sandstone','unhewn_cobblestone')", "ran": "tags['natural'] in ('reef','shoal')",
          "cung": "tags['natural'] in ('bare_rock','cliff') or tags['man_made'] in ('breakwater','groyne','pier','quay') or tags['industrial']='port' or tags['landuse'] in ('port','harbour')"}
    for k, q in dk.items():
        c.execute(f"""create or replace table w as select id,tags,refs from '{osm}/ways.parquet' where {q};
            create or replace table r as select id,unnest(refs) m,unnest(ref_types) mt from '{osm}/rels.parquet' where {q};
            create or replace table rw as select r.id rid,x.id,x.refs from r join '{osm}/ways.parquet' x on r.m=x.id and r.mt='way'
              union select r.id,x.id,x.refs from r join (select id,refs from st_readosm('{osm}/vietnam.osm.pbf') where kind='way' and tags is null) x on r.m=x.id and r.mt='way';
            create or replace table a as select -id g,refs,id from w union all select rid,refs,id from rw;
            create or replace table nd as select n.id,lon,lat from '{osm}/nodes.parquet' n semi join (select distinct unnest(refs) id from a) using(id)""")
        nhom = {}
        for g, xy in c.execute("select any_value(g),list([lon,lat] order by i) from (select g,id,unnest(refs) ref,generate_subscripts(refs,1) i from a) t join nd on nd.id=t.ref group by g,t.id").fetchall():
            if len(xy) > 1:
                nhom.setdefault(g, []).append(np.column_stack(merc(*np.array(xy).T)))
        for lines in nhom.values():
            vong = [x for x in lines if len(x) > 3 and np.allclose(x[0], x[-1])]
            if len(vong) == len(lines):
                da[k] += [shapely.make_valid(shapely.Polygon(x)) for x in vong]
            else:
                m = shapely.get_parts(shapely.polygonize([shapely.unary_union([shapely.LineString(x) for x in lines])]))
                da[k] += list(m) if len(m) else [shapely.LineString(x).buffer(12) for x in lines] if k == "cung" else []
    for ten in ("hoang-sa", "truong-sa"):
        for e in json.loads((B / f"ran-{ten}.json").read_text("utf-8"))["elements"]:
            t = e.get("tags", {}).get("natural")
            k = {"reef": "ran", "shoal": "ran", "beach": "cat", "sand": "cat"}.get(t)
            if not k:
                continue
            ds = [e] if e["type"] == "way" else [m for m in e.get("members", []) if m["type"] == "way" and m.get("role") != "inner"]
            lines = [shapely.LineString(np.column_stack(merc(*np.array([(q["lon"], q["lat"]) for q in m["geometry"]]).T))) for m in ds if len(m.get("geometry") or []) > 1]
            if lines:
                da[k] += list(shapely.get_parts(shapely.polygonize([shapely.unary_union(lines)])))
    for k, v in da.items():
        gpd.GeoDataFrame(geometry=[shapely.make_valid(g) for g in v if not g.is_empty], crs=3857).to_parquet(d / f"{k}.parquet")
        print(k, len(v), flush=True)
    for (x, y), ten in {(109.3, 12.2): "Nha Trang", (108.3, 16.1): "Đà Nẵng", (107.1, 20.85): "Hạ Long", (106.75, 20.3): "Ba Lạt", (109.9, 11.5): "khơi Nam Trung Bộ"}.items():
        i, j = int((VUNG[3] - y) / BUOC), int((x - VUNG[0]) / BUOC)
        print(ten, "sâu", round(float(sau[i, j]), 1), "kd", round(float(duc[i, j]), 3), "hở", round(float(ho[i, j]), 2))


def duckdb_ket_noi():
    from diem import ket_noi

    return ket_noi()


# ---------- ô gốc ----------
def ma_bo(d):
    return np.clip(np.round(128 + 127 * np.arcsinh(d / 60) / math.asinh(XA_BO / 60)), 0, 255).astype("u1")


def ma_sau(m):
    return np.clip(np.round(255 * np.log1p(np.maximum(m, 0) / 3) / math.log(2001)), 0, 255).astype("u1")


def ma_duc(k):
    return np.clip(np.round(255 * np.log(np.maximum(k, 0.03) / 0.03) / math.log(100)), 0, 255).astype("u1")


def cach(co):
    """Khoảng cách (điểm ảnh) tới chỗ gần nhất có `co`, và vị trí chỗ đó. Bằng distance_transform_edt nhưng tính theo dải hàng, đỡ hơn nửa GB RAM."""
    from scipy import ndimage as nd

    j = nd.distance_transform_edt(~co, return_distances=False, return_indices=True)
    k, cot = np.empty(co.shape, "f4"), np.arange(co.shape[1])
    for a in range(0, co.shape[0], 256):
        o = slice(a, a + 256)
        k[o] = np.hypot(j[0, o] - np.arange(a, a + j[0, o].shape[0])[:, None], j[1, o] - cot)
    return k, j


def cay(gs):
    import shapely

    gs = np.asarray(gs)
    return gs, shapely.STRtree(gs)


def gan(kho, box):
    gs, t = kho
    return list(gs[t.query(box)])


class Nguon:
    def __init__(self):
        import geopandas as gpd
        import shapely

        n = np.load(B / "nen" / "luoi.npz")
        self.sau, self.duc, self.ho = np.log(n["sau"]), np.log(n["duc"]), n["ho"]
        w = gpd.read_parquet(SRC / "stage" / "water.parquet")
        g, o = w.geometry.values, (w["class"] == "ocean").values
        self.bien = cay(g[o])
        self.co = shapely.union_all([shapely.box(*x.bounds) for x in g[o]] + [shapely.box(*np.ravel(np.column_stack([merc(*b[:2]), merc(*b[2:])]).T)) for b in BOXES])
        self.dam = cay(g[(w["class"] == "lagoon").values])
        self.song = cay(g[~o & w["class"].isin(["river", "stream", "canal", "water", "tidal_channel", "lake", "basin", "reservoir"]).values])
        for k in ("bai", "ran", "cat", "cung"):
            setattr(self, k, cay(gpd.read_parquet(B / "nen" / f"{k}.parquet").geometry.values))
        xa = dat_xa().set_crs(4326, allow_override=True).clip((55, -40, 165, 60)).to_crs(3857).explode(index_parts=False)
        self.dat = cay(xa.values)

    def luoi(self, a, lon, lat):
        from scipy import ndimage as nd

        # Từng dải hàng một, để ô 4288 điểm không cần thêm nửa GB RAM.
        cot, ra = (lon - VUNG[0]) / BUOC - 0.5, np.empty((len(lat), len(lon)), "f4")
        for i in range(0, len(lat), 256):
            nd.map_coordinates(a, np.meshgrid((VUNG[3] - lat[i : i + 256]) / BUOC - 0.5, cot, indexing="ij"), ra[i : i + 256], order=1, mode="nearest")
        return ra


def phu_dat(lop, lon, lat, tr, N):
    """Chỗ ESA WorldCover ghi lớp `lop`."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT

    co = np.zeros((N, N), bool)
    for p in sorted((SRC / "loai-dat").glob("*_Map.tif")):
        a, b = int(p.stem.split("_")[5][1:3]), int(p.stem.split("_")[5][4:7])
        if b < lon[-1] and b + 3 > lon[0] and a < lat[0] and a + 3 > lat[-1]:
            with rasterio.open(p) as s, WarpedVRT(s, crs="EPSG:3857", transform=tr, width=N, height=N, resampling=Resampling.nearest) as v:
                co |= v.read(1) == lop
    return co


def dung(ng, x, y, z, pad):
    """Sáu kênh của ô gốc (x, y) mức z9, tính ở độ mịn của mức z, có viền `pad` điểm."""
    import shapely
    from rasterio.transform import from_origin
    from scipy import ndimage as nd

    n = 256 << (z - GOC)
    m = 2 * HALF / 2**GOC / n
    x0, y1 = x * n * m - HALF - pad * m, HALF - y * n * m + pad * m
    N = n + 2 * pad
    khung = shapely.box(x0, y1 - N * m, x0 + N * m, y1)
    tr, tr2 = from_origin(x0, y1, m, m), from_origin(x0, y1, m / 2, m / 2)
    lon, lat = lonlat(x0 + (np.arange(N) + 0.5) * m, y1 - (np.arange(N) + 0.5) * m)
    met = m * math.cos(math.radians(float(lat[N // 2])))

    o = to([shapely.intersection(g, khung) for g in gan(ng.bien, khung)], tr2, (2 * N, 2 * N))
    if not shapely.contains(ng.co, khung):
        ngoai = to([shapely.intersection(ng.co, khung)], tr2, (2 * N, 2 * N)) == 0
        o[ngoai] = 1 - to(gan(ng.dat, khung), tr2, (2 * N, 2 * N))[ngoai]
    # Đầm, phá ven biển cũng là mặt biển vẽ, nhưng nông, đục, và còn lờ mờ thấy ảnh chụp (đăng, đìa nuôi trong đầm).
    dam = to([shapely.intersection(shapely.make_valid(g), khung) for g in gan(ng.dam, khung)], tr2, (2 * N, 2 * N)) if len(gan(ng.dam, khung)) else None
    if dam is not None:
        dam &= 1 - o
        o |= dam
        dam = dam.reshape(N, 2, N, 2).mean((1, 3), dtype="f4")
    phu = o.reshape(N, 2, N, 2).mean((1, 3), dtype="f4")
    del o
    bien = phu >= 0.5
    sau = np.exp(ng.luoi(ng.sau, lon, lat))
    duc = np.exp(ng.luoi(ng.duc, lon, lat))
    if not bien.any():
        return None
    song = (to([shapely.intersection(shapely.make_valid(g), khung) for g in gan(ng.song, khung)], tr, (N, N)) == 1) & ~bien
    tay, nam, dong, bac = TRIEU
    if z == DAY and tay < lon[-1] and dong > lon[0] and nam < lat[0] and bac > lat[-1]:
        # Mở hình 5 điểm (rộng chừng 190 m) để bỏ ao, rạch và dải lệch bờ, chỉ còn bãi triều lớn.
        t = phu_dat(80, lon, lat, tr, N) & ~song & (lon > tay) & (lon < dong) & ((lat > nam) & (lat < bac))[:, None]
        t = nd.binary_opening(t | bien, iterations=5) & t
        phu[t], bien = 1, bien | t
        del t
    dat = ~bien & ~song
    bai = np.zeros((N, N), "f4")
    rieng = np.ones((N, N), "f4")
    if dat.any():
        trong = cach(~dat)[0]
        kc, i = cach(dat)
        d = np.where(dat, -np.minimum(trong * met, 100), np.minimum(kc * met, XA_BO)).astype("f4")
        del trong
        # Tâm điểm tới mép đất lệch nửa điểm.
        d += np.where(dat, np.float32(met / 2), np.float32(-met / 2)) * (np.abs(d) < XA_BO)
        if z == DAY:
            cat = phu_dat(60, lon, lat, tr, N).astype("f4")
            # Vịnh Hạ Long, Bái Tử Long: đất trống ven bờ phần lớn là đất lấn biển, chỉ nhận bãi có trong OSM.
            cat[np.ix_((lat > 20.68) & (lat < 21.25), (lon > 106.7) & (lon < 107.6))] = 0
            cat = np.maximum(cat, to(gan(ng.bai, khung), tr, (N, N)))
            cung = nd.binary_dilation(to(gan(ng.cung, khung), tr, (N, N), all_touched=True) == 1, iterations=2)
            # Cát trong dải năm điểm quanh mép nước.
            ti = nd.uniform_filter(cat * (np.abs(d) < 100), 5) * (~cung)
            # Cát ven sông không phải bãi biển: chỉ nhận dải đất sát mặt biển.
            ti *= nd.binary_dilation(bien, iterations=max(1, round(45 / met)))
            del cat, cung
            hai = ((ti > 0.16) * np.clip((ng.luoi(ng.ho, lon, lat) - 0.27) / 0.1, 0, 1)).astype("f4")
            del ti
            hai = np.where((d < 420) & ~song, hai[tuple(i)], 0)
            del i, kc
            bai = nd.gaussian_filter(hai, 3.5)
            del hai
        giap = song & nd.binary_dilation(bien, iterations=1)
        if giap.any() and z == DAY:
            # Cồn cát cắt ranh cửa sông thành nhiều đoạn: các đoạn cách nhau dưới 240 m tính là một cửa.
            kg, j = cach(giap)
            nhan, k = nd.label(kg * met < 120, np.ones((3, 3)))
            rong = (np.r_[0, np.bincount(nhan[giap], minlength=k + 1)[1:]] * met).astype("f4")
            r = rong[nhan[tuple(j)]]
            kg *= met
            del j, nhan
            t = np.clip(kg / np.clip(r * 0.9, 45, 650), 0, 1)
            rieng = np.where(r > 40, t * t * (3 - 2 * t), 1).astype("f4")
            duc = np.maximum(duc, np.where(r > 90, 1.1 * np.exp(-kg / np.clip(r * 1.6, 150, 700)), 0))
            del kg, r, t
        if dam is not None:
            e = nd.gaussian_filter(dam, 6 if z == DAY else 1)
            sau = np.exp(np.log(sau) * (1 - e) + np.log(np.minimum(sau, 2.5)) * e)
            duc = np.exp(np.log(duc) * (1 - e) + np.log(np.maximum(duc, 0.45)) * e)
            rieng = rieng * (1 - 0.28 * e)
            del e
        sau = sau * (1 - np.exp(-np.maximum(d, 0) / 420))
    else:
        d = np.full((N, N), XA_BO, "f4")
    ran = to(gan(ng.ran, khung), tr, (N, N))
    if ran.any():
        e = nd.gaussian_filter(ran.astype("f4"), 1.6 if z == DAY else 0.6)
        sau = np.exp(np.log(sau + 0.05) * (1 - e) + np.log(np.minimum(sau, 1.6) + 0.05) * e)
        # Rạn giữa vùng nước đục (Móng Cái) thì vẫn đục như xung quanh.
        duc = duc * (1 - 0.5 * e * np.clip((0.16 - duc) / 0.08, 0, 1))
    cat = to(gan(ng.cat, khung), tr, (N, N))
    if cat.any():
        sau = sau * (1 - 0.93 * nd.gaussian_filter(cat.astype("f4"), 0.8))
    can = ran.any() or cat.any()
    return np.stack([ma_bo(d), ma_sau(sau), np.round(phu * 255).astype("u1"), np.round(np.clip(bai, 0, 1) * 255).astype("u1"), ma_duc(duc), np.round(rieng * 255).astype("u1")]), can


def nua(a):
    a = a[:, : a.shape[1] // 2 * 2, : a.shape[2] // 2 * 2].astype("u2")
    return ((a[:, ::2, ::2] + a[:, 1::2, ::2] + a[:, ::2, 1::2] + a[:, 1::2, 1::2] + 2) >> 2).astype("u1")


def anh(a):
    """(6, 258, 258) -> WebP."""
    from PIL import Image

    b = io.BytesIO()
    Image.fromarray(np.concatenate([a[:3], a[3:]], 1).transpose(1, 2, 0)).save(b, "WEBP", lossless=True, quality=60, method=3)
    return b.getvalue()


def mot_goc(ng, x, y):
    import shapely

    dst = O_GOC / f"{x}_{y}.npz"
    if dst.exists():
        return
    size = 2 * HALF / 2**GOC
    khung = shapely.box(x * size - HALF, HALF - (y + 1) * size, (x + 1) * size - HALF, HALF - y * size)
    trong = shapely.intersects(ng.co, khung)
    # Dò ở độ mịn thấp trước: ô toàn khơi hoặc toàn đất thì khỏi tính mịn.
    r = dung(ng, x, y, GOC, 4)
    ra, ten = [], []
    if r:
        a, can = r
        if trong and (can or a[2].min() < 255 or gan(ng.ran, khung) or gan(ng.cat, khung)):
            a, _ = dung(ng, x, y, DAY, PAD)
            pad, lop = PAD, {DAY: a}
            for z in range(DAY - 1, GOC - 1, -1):
                lop[z] = nua(lop[z + 1])
        else:
            pad, lop = 4 << (DAY - GOC), {GOC: a}
        for z, a in lop.items():
            p, k = pad >> (DAY - z), 1 << (z - GOC)
            o = [[a[:, p + j * 256 - 1 : p + (j + 1) * 256 + 1, p + i * 256 - 1 : p + (i + 1) * 256 + 1] for i in range(k)] for j in range(k)]
            co = np.array([[bool(c[2].any()) for c in h] for h in o])
            # Ô cần chi tiết: có bờ, có rạn hay nước rất nông. Ô toàn đất chỉ ghi khi cạnh nó có biển, để khỏi lấy ô cha bị nhòe.
            ke = np.pad(co, 1)
            for j in range(k):
                for i in range(k):
                    c = o[j][i]
                    if z > GOC and not (c[2].min() < 255 or c[0].min() < 235 or c[1].min() < 60):
                        continue
                    if z > GOC and not co[j, i] and not ke[j : j + 3, i : i + 3].any():
                        continue
                    ra.append(anh(c))
                    ten.append((z, x * k + i, y * k + j))
        g = lop[GOC]
        p = pad >> (DAY - GOC)
        nho = nua(g[:, p : p + 256, p : p + 256])
    else:
        nho = np.zeros((6, 128, 128), "u1")
        nho[5] = 255
    t = dst.with_suffix(".tmp")
    with t.open("wb") as f:
        np.savez(f, ten=np.array(ten, "i4").reshape(-1, 3), dai=np.array([len(b) for b in ra], "i8"), du=np.frombuffer(b"".join(ra), "u1"), nho=nho)
    t.replace(dst)
    print(x, y, len(ra), "ô", sum(map(len, ra)) >> 10, "KB", flush=True)


def cac_goc():
    from common import tile_range

    x0, y0, x1, y1 = tile_range(VUNG, GOC)
    # Bắt đầu và kết thúc ở ô z8 chẵn để ghép mức dưới cho gọn.
    return [(x, y) for y in range(y0 & ~1, y1 | 1) for x in range(x0 & ~1, x1 | 1)]


def goc(i=0, n=1, chi=None):
    O_GOC.mkdir(exist_ok=True)
    ng = Nguon()
    for x, y in chi or cac_goc()[i::n]:
        mot_goc(ng, x, y)


# ---------- ghép ----------
def ghep(thu=False):
    """thu: ghép phần đã có để xem trước."""
    from PIL import Image
    from pmtiles.tile import Compression, TileType

    ds = cac_goc()
    X0, Y0 = ds[0]
    X1, Y1 = ds[-1]
    store = TileStore(OUT / "bien.pmtiles")
    k = 128
    # Khung rộng ở z6; phần Biển Đông thay bằng bản mịn. Mảng z8 mở ra cho khớp ranh ô z6, phần dư lấy từ bản rộng.
    xa, (ax, ay) = bien_xa()
    gx, gy, hx, hy = X0 // 8, Y0 // 8, X1 // 8 + 1, Y1 // 8 + 1
    nho = xa[:, (gy - ay) * 256 : (hy - ay) * 256, (gx - ax) * 256 : (hx - ax) * 256]
    lon8 = np.stack([np.asarray(Image.fromarray(c).resize((c.shape[1] * 4, c.shape[0] * 4), Image.BILINEAR)) for c in nho])
    rong, lon8 = lon8, lon8.copy()
    X0, Y0 = gx * 8, gy * 8
    dem = {}
    for x, y in ds:
        p = O_GOC / f"{x}_{y}.npz"
        if thu and not p.exists():
            continue
        d = np.load(p)
        at = 0
        for (z, tx, ty), dai in zip(d["ten"], d["dai"], strict=True):
            store.add(int(z), int(tx), int(ty), d["du"][at : at + dai].tobytes())
            at += dai
            dem[int(z)] = dem.get(int(z), 0) + 1
        lon8[:, (y - Y0) * k : (y - Y0 + 1) * k, (x - X0) * k : (x - X0 + 1) * k] = d["nho"]

    def cat_o(a, z, ox, oy):
        """Cắt mảng `a` (góc trên trái là ô ox, oy) thành ô có viền."""
        p = np.pad(a, ((0, 0), (1, 1), (1, 1)), "edge")
        for j in range(a.shape[1] // 256):
            for i in range(a.shape[2] // 256):
                c = p[:, j * 256 : j * 256 + 258, i * 256 : i * 256 + 258]
                store.add(z, ox + i, oy + j, anh(c))
                dem[z] = dem.get(z, 0) + 1

    # Quanh mép Biển Đông, độ sâu và độ đục chuyển dần sang bản rộng trong 3 độ; ngoài mép lấy hẳn bản rộng.
    n = 2 * HALF / 2**8 / 256
    kinh, vi = lonlat((np.arange(lon8.shape[2]) + 0.5) * n + (X0 // 2) * n * 256 - HALF, HALF - (Y0 // 2) * n * 256 - (np.arange(lon8.shape[1]) + 0.5) * n)
    w = np.clip(np.minimum(np.minimum(kinh - VUNG[0], VUNG[2] - kinh)[None, :], np.minimum(vi - VUNG[1], VUNG[3] - vi)[:, None]) / 3, 0, 1).astype("f4")
    for c in range(6):
        m = w if c in (1, 4) else (w > 0).astype("f4")
        lon8[c] = np.round(lon8[c] * m + rong[c] * (1 - m)).astype("u1")
    del rong, w
    a, ox, oy = lon8, X0 // 2, Y0 // 2
    for z in (8, 7):
        cat_o(a, z, ox, oy)
        a, ox, oy = nua(a), ox // 2, oy // 2
    xa[:, (gy - ay) * 256 : (hy - ay) * 256, (gx - ax) * 256 : (hx - ax) * 256] = a
    a, ox, oy = xa, ax, ay
    for z in range(XA, -1, -1):
        cat_o(a, z, ox, oy)
        px, py = ox % 2 * 256, oy % 2 * 256
        a = np.pad(a, ((0, 0), (py, -(a.shape[1] + py) % 512), (px, -(a.shape[2] + px) % 512)), "edge")
        a, ox, oy = nua(a), ox // 2, oy // 2
    ghi = "ETOPO 2022 (NOAA, public domain); Kd490 S-NPP VIIRS (NOAA CoastWatch); © OpenStreetMap contributors, Overture Maps Foundation (ODbL); ESA WorldCover 2021 (CC BY 4.0); Natural Earth"
    store.close(TileType.WEBP, Compression.NONE, RONG, 0, DAY, {"name": "Biển", "attribution": ghi})
    p = OUT / "manifest-bien.json"
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps({"ngay": date.today().isoformat(), "o_theo_muc": dem, "mb": round((OUT / "bien.pmtiles").stat().st_size / 1e6, 1), "nguon": ghi, "ghi_chu": "Độ sâu và độ đục chỉ để tô màu, không dùng cho hàng hải."}, ensure_ascii=False, indent=1), "utf-8")
    t.replace(p)


def bien_xa():
    """Khung rộng ở z6 từ ETOPO 60 giây và Natural Earth."""
    import rasterio
    from common import tile_range
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject
    from scipy import ndimage as nd

    x0, y0, x1, y1 = tile_range(RONG, XA)
    size = 2 * HALF / 2**XA
    h, w = (y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256
    tr = from_origin(x0 * size - HALF, HALF - y0 * size, size / 256, size / 256)
    z = np.zeros((h, w), "f4")
    with rasterio.open(B / "ETOPO_2022_v1_60s_N90W180_surface.tif") as s:
        reproject(rasterio.band(s, 1), z, dst_transform=tr, dst_crs="EPSG:3857", resampling=Resampling.average)
    dat = to(dat_xa().clip((55, -40, 165, 60)).set_crs(4326, allow_override=True).to_crs(3857), from_origin(x0 * size - HALF, HALF - y0 * size, size / 512, size / 512), (2 * h, 2 * w))
    phu = 1 - dat.reshape(h, 2, w, 2).mean((1, 3), dtype="f4")
    sau = np.exp(mo(np.log(np.maximum(-z, 0.3)), z < -0.2, 0.6))
    # Ngoài Biển Đông chưa có số đo độ đục: ước theo độ sâu, thềm nông thì đục hơn.
    kd = np.clip(0.3 * np.exp(-sau / 45) + 0.032, 0.03, 0.4)
    d = np.where(phu < 0.5, -100, XA_BO)
    a = np.stack([ma_bo(d), ma_sau(sau), np.round(phu * 255).astype("u1"), np.zeros((h, w), "u1"), ma_duc(nd.gaussian_filter(kd, 2)), np.full((h, w), 255, "u1")])
    return a, (x0, y0)


if __name__ == "__main__":
    v = sys.argv[1]
    if v == "goc":
        goc(int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) == 4 and "," not in sys.argv[2] else goc(chi=[tuple(map(int, q.split(","))) for q in sys.argv[2:]] or None)
    elif v == "ghep":
        ghep("thu" in sys.argv)
    else:
        {"tai": tai, "nen": nen}[v]()

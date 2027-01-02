"""Kiểm độ đúng 1:1 của houses-3.pmtiles và roads-2.pmtiles so với OpenStreetMap -> out/do-dung.json.  python check_dung_1_1.py

34 tỉnh x 20 căn (mỗi căn trong tỉnh có cơ hội như nhau) và 34 tỉnh x 10 điểm đường, so với bản OSM ở src/osm (chạy `diem.py tai` trước).
Overture lấy phần lớn nhà ở nơi có OSM và gần như toàn bộ đường TỪ OSM, nên so như vậy chỉ chứng minh đường ống của ta không làm lệch, không chứng minh
khớp thực địa. Phép so độc lập: nhà trong bộ ô (Google, Microsoft) với nền nhà OSM mới vẽ sau ngày Overture chụp OSM.
Cột sources của Overture đọc từ S3 đúng nhóm hàng cần, có đệm ở src/stage/nguon-mau.json.
"""
import gzip
import json
import math
import sys
import time
from collections import Counter, defaultdict

import duckdb
import mapbox_vector_tile
import numpy as np
import shapely
from common import HALF, OUT, RELEASE, SRC, lonlat, merc
from houses import SIZE, decode, rects
from pmtiles.reader import MmapSource, Reader

OSM = (SRC / "osm").as_posix()


def tinh():
    import geopandas as gpd

    g = gpd.read_parquet(SRC / "stage" / "provinces.parquet")
    return list(zip(g.code, g.name, g.geometry, strict=True))


def o_trong_tinh(rd, g):
    """Số nhà của từng ô z14 chạm khung tỉnh, đọc từ bảng đếm z8 (lưới con 64x64 đúng bằng ô z14)."""
    x0, y0, x1, y1 = g.bounds
    a, b, c, d = int((x0 + HALF) // SIZE), int((x1 + HALF) // SIZE), int((HALF - y1) // SIZE), int((HALF - y0) // SIZE)
    ds, n = [], []
    for tx in range(a >> 6, (b >> 6) + 1):
        for ty in range(c >> 6, (d >> 6) + 1):
            if t := rd.get(8, tx, ty):
                m = np.frombuffer(gzip.decompress(t), "<u4").reshape(64, 64)
                j, i = np.nonzero(m)
                X, Y = tx * 64 + i, ty * 64 + j
                k = (a <= X) & (b >= X) & (c <= Y) & (d >= Y)
                ds.append(np.c_[X, Y][k])
                n.append(m[j, i][k])
    return np.concatenate(ds), np.concatenate(n)


def mau_nha(rng):
    out = []
    with (OUT / "houses-3.pmtiles").open("rb") as f:
        rd = Reader(MmapSource(f))
        for ma, ten, g in tinh():
            shapely.prepare(g)
            o, n = o_trong_tinh(rd, g)
            p, k = n / n.sum(), 0
            while k < 20:
                tx, ty = o[rng.choice(len(o), p=p)]
                r = decode(gzip.decompress(rd.get(14, int(tx), int(ty))))
                q = r[rng.integers(len(r))]
                x, y = (tx + q["x"] / 65536) * SIZE - HALF, HALF - (ty + q["y"] / 65536) * SIZE
                if shapely.contains_xy(g, x, y):
                    lon, lat = lonlat(x, y)
                    out.append({"ma": ma, "tinh": ten, "x": x, "y": y, "lon": float(lon), "lat": float(lat), "dai": q["l"] * 0.02, "rong": q["w"] * 0.02, "goc": q["a"] / 65536 * math.pi})
                    k += 1
    return out


def mau_duong(rng):
    out = []
    with (OUT / "roads-2.pmtiles").open("rb") as f:
        rd = Reader(MmapSource(f))
        for ma, ten, g in tinh():
            shapely.prepare(g)
            x0, y0, x1, y1 = g.bounds
            k = 0
            while k < 10:
                x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
                if not shapely.contains_xy(g, x, y):
                    continue
                tx, ty = int((x + HALF) // SIZE), int((HALF - y) // SIZE)
                if not (t := rd.get(14, tx, ty)):
                    continue
                fs = [shapely.geometry.shape(q["geometry"]) for q in mapbox_vector_tile.decode(gzip.decompress(t), default_options={"y_coord_down": True})["roads"]["features"]]
                w = np.array([q.length for q in fs])
                ln = fs[rng.choice(len(fs), p=w / w.sum())]
                p = ln.interpolate(rng.uniform(0, ln.length))
                X, Y = (tx + p.x / 4096) * SIZE - HALF, HALF - (ty + p.y / 4096) * SIZE
                if not shapely.contains_xy(g, X, Y):
                    continue
                lon, lat = lonlat(X, Y)
                out.append({"ma": ma, "tinh": ten, "x": X, "y": Y, "lon": float(lon), "lat": float(lat)})
                k += 1
    return out


def ket_noi():
    c = duckdb.connect()
    c.execute(f"load spatial;set memory_limit='1500MB';set threads=4;set temp_directory='{(SRC / 'tmp').as_posix()}'")
    return c


def way_quanh(c, pts, met, dk):
    """Way OSM thỏa dk có nút trong ô vuông ±met quanh các điểm -> [(id, tọa độ lon/lat)]."""
    k = met / 111195
    c.execute("create or replace table o(gx int, gy int)")
    # Lưới 0,01 độ quanh điểm để lọc nút nhanh, rồi lấy đủ nút của way.
    cells = {(gx, gy) for p in pts for gx in range(math.floor((p["lon"] - k) * 100), math.floor((p["lon"] + k) * 100) + 1) for gy in range(math.floor((p["lat"] - k) * 100), math.floor((p["lat"] + k) * 100) + 1)}
    c.executemany("insert into o values (?,?)", sorted(cells))
    c.execute(f"""create or replace table gan as select id from '{OSM}/nodes.parquet' semi join o on gx=floor(lon*100)::int and gy=floor(lat*100)::int;
        create or replace table w as select id,refs from '{OSM}/ways.parquet' where {dk} and len(refs)>1;
        create or replace table w2 as select * from w where id in (select id from (select id,unnest(refs) r from w) semi join gan on gan.id=r)""")
    return lay_way(c, "w2")


def lay_way(c, bang):
    return [(i, np.array(xy)) for i, xy in c.execute(f"""with u as (select id,unnest(refs) r,generate_subscripts(refs,1) k from {bang}),
        nd as (select id,lon,lat from '{OSM}/nodes.parquet' semi join (select distinct r id from u) using(id))
        select u.id,list([lon,lat] order by k) from u join nd on nd.id=u.r group by u.id order by u.id""").fetchall()]


def da_giac(ws):
    """Way khép kín -> (id, đa giác lon/lat)."""
    v = [(i, a) for i, a in ws if len(a) >= 4 and (a[0] == a[-1]).all()]
    g = np.array([shapely.Polygon(a) for _, a in v])
    ok = shapely.is_valid(g) & (shapely.area(g) > 0)
    return np.array([i for i, _ in v])[ok], g[ok]


def hinh(p):
    """Hình chữ nhật của căn mẫu, mét mercator."""
    f = np.cosh(p["y"] / 6378137.0)
    a, b, s, c = p["dai"] / 2 * f, p["rong"] / 2 * f, math.sin(p["goc"]), math.cos(p["goc"])
    return shapely.Polygon([(p["x"] + u * a * c - v * b * s, p["y"] + u * a * s + v * b * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def khop(pts, ids, g):
    """Gắn vào mỗi căn mẫu nền OSM chồng nhiều nhất (IoU từ 0,1): lệch tâm và kích thước, mét thật."""
    gm = shapely.transform(g, lambda q: np.column_stack(merc(q[:, 0], q[:, 1])))
    t = shapely.STRtree(gm)
    for p in pts:
        h, best = hinh(p), (0.1, None)
        for j in t.query(h, predicate="intersects"):
            a = shapely.intersection(h, gm[j]).area
            iou = a / (h.area + gm[j].area - a)
            if iou > best[0]:
                best = (iou, j)
        if best[1] is not None:
            j = best[1]
            cx, cy, L, W, _, k = (float(v[0]) for v in rects(g[j:j + 1]))
            p |= {"osm": int(ids[j]), "iou": round(best[0], 3), "lech_tam": math.hypot(cx - p["x"], cy - p["y"]) * k, "lech_dai": abs(L - p["dai"]), "lech_rong": abs(W - p["rong"])}


def nguon_overture(c, pts):
    """Nguồn gốc (sources) của từng căn mẫu: tìm mã trong src/buildings rồi đọc cột sources trên S3, chỉ các nhóm hàng chứa mã đó."""
    dem = SRC / "stage" / "nguon-mau.json"
    if dem.exists():
        d = json.loads(dem.read_text(encoding="utf-8"))
        if d["mau"] == [round(p["x"], 2) for p in pts]:
            return d
    from concurrent.futures import ThreadPoolExecutor

    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.fs as pafs
    import pyarrow.parquet as pq

    c.execute("create table m(i int, lon double, lat double)")
    c.executemany("insert into m values (?,?,?)", [(i, p["lon"], p["lat"]) for i, p in enumerate(pts)])
    # Nối theo ô lưới 0,01 độ của góc khung nhà (góc tây nam nằm ở ô của điểm hoặc ô liền trước), nhanh hơn nhiều so với so khoảng.
    rows = c.execute(f"""with o as (select i,lon,lat,floor(lon*100)::int-a gx,floor(lat*100)::int-b gy from m,range(2) t(a),range(2) u(b)),
        k as (select o.i,o.lon,o.lat,h.id,h.filename,h.geometry from read_parquet('{(SRC / 'buildings').as_posix()}/part-*.parquet', filename=true) h
          join o on floor(h.x0*100)::int=o.gx and floor(h.y0*100)::int=o.gy where o.lon<=h.x1 and o.lon>=h.x0 and o.lat<=h.y1 and o.lat>=h.y0)
        select i,id,filename,st_distance(st_centroid(geometry),st_point(lon,lat)) d from k qualify row_number() over (partition by i order by d)=1""").fetchall()
    print("  tìm được mã Overture của", len(rows), "căn", flush=True)
    s3 = pafs.S3FileSystem(anonymous=True, region="us-west-2", request_timeout=60, connect_timeout=20)
    goc = f"overturemaps-us-west-2/release/{RELEASE}/theme=buildings/type=building"
    ten = {f.base_name[:10]: f.path for f in s3.get_file_info(pafs.FileSelector(goc))}
    can = defaultdict(dict)
    for i, ma, fn, _ in rows:
        can[fn.replace("\\", "/").rsplit("/", 1)[1][:10]][ma] = i
    kho = SRC / "stage" / "nguon-mau"
    kho.mkdir(exist_ok=True)

    def mot(tep):
        """Một tệp nguồn; ghi đệm riêng từng tệp để đứt giữa chừng thì tiếp."""
        dem1, ma_can = kho / f"{tep}.json", sorted(can[tep])
        if dem1.exists() and (e := json.loads(dem1.read_text(encoding="utf-8")))["can"] == ma_can:
            return e
        f = pq.ParquetFile(ten[tep], filesystem=s3, pre_buffer=True)
        md = f.metadata
        cot = {md.row_group(0).column(j).path_in_schema: j for j in range(md.num_columns)}
        hop = []
        for g in range(md.num_row_groups):
            r = md.row_group(g)
            q = [r.column(cot[f"bbox.{k}"]).statistics for k in ("xmin", "ymin", "xmax", "ymax")]
            hop.append((q[0].min, q[1].min, q[2].max, q[3].max))
        hop = np.array(hop)
        rg = set()
        for i in can[tep].values():
            x, y = pts[i]["lon"], pts[i]["lat"]
            rg |= set(np.flatnonzero((hop[:, 0] <= x) & (x <= hop[:, 2]) & (hop[:, 1] <= y) & (y <= hop[:, 3])).tolist())
        ds, lon_nhat = {}, 0
        for g in sorted(rg):
            t = f.read_row_group(g, columns=["id", "sources"])
            nguon = pc.list_element(t["sources"], 0)
            k = pc.is_in(t["id"], pa.array(ma_can))
            ds |= dict(zip(t["id"].filter(k).to_pylist(), pc.struct_field(nguon, "dataset").filter(k).to_pylist(), strict=True))
            w = pc.extract_regex(pc.struct_field(nguon, "record_id"), r"^w(?P<n>\d+)@").drop_null()
            if len(w):
                lon_nhat = max(lon_nhat, pc.max(pc.cast(pc.struct_field(w, "n"), pa.int64())).as_py())
        e = {"can": ma_can, "ds": ds, "way": lon_nhat}
        dem1.write_text(json.dumps(e), encoding="utf-8")
        print("  nguồn", tep, len(ma_can), "căn,", len(rg), "/", len(hop), "nhóm hàng", flush=True)
        return e

    with ThreadPoolExecutor(2) as ex:
        ket = dict(zip(can, ex.map(mot, can), strict=True))
    pafs.finalize_s3()
    d = {"mau": [round(p["x"], 2) for p in pts], "nguon": {str(can[t][m]): v for t, e in ket.items() for m, v in e["ds"].items()}, "way_lon_nhat": max(e["way"] for e in ket.values())}
    dem.with_suffix(".tmp").write_text(json.dumps(d), encoding="utf-8")
    dem.with_suffix(".tmp").replace(dem)
    return d


def tk(v):
    return {"n": len(v), "trung_vi_m": round(float(np.median(v)), 2), "p95_m": round(float(np.percentile(v, 95)), 2), "lon_nhat_m": round(float(max(v)), 2)} if len(v) else {"n": 0}


def bo_so(v):
    return {"lech_tam": tk([p["lech_tam"] for p in v]), "lech_dai": tk([p["lech_dai"] for p in v]), "lech_rong": tk([p["lech_rong"] for p in v])}


def main():
    t0, rng = time.time(), np.random.default_rng(34)
    nha, duong = mau_nha(rng), mau_duong(rng)
    print("mẫu", len(nha), len(duong), f"{time.time() - t0:.0f}s", flush=True)
    c = ket_noi()
    khop(nha, *da_giac(way_quanh(c, nha, 200, "tags['building'] is not null and tags['building']<>'no'")))
    print("nền OSM quanh căn mẫu:", sum("osm" in p for p in nha), f"{time.time() - t0:.0f}s", flush=True)
    d = nguon_overture(c, nha)
    for i, p in enumerate(nha):
        p["nguon"] = d["nguon"].get(str(i), "không rõ")
    co = [p for p in nha if "osm" in p]
    print("nhà", len(co), "căn có nền OSM", Counter(p["nguon"] for p in nha), f"{time.time() - t0:.0f}s", flush=True)

    # Đường: khoảng cách tới tim đường OSM gần nhất.
    ln = [shapely.LineString(np.column_stack(merc(a[:, 0], a[:, 1]))) for _, a in way_quanh(c, duong, 1500, "tags['highway'] is not null")]
    i, dd = shapely.STRtree(ln).query_nearest([shapely.Point(p["x"], p["y"]) for p in duong], return_distance=True, all_matches=False)
    for a, b in zip(i[0], dd, strict=True):
        duong[a]["lech"] = float(b * math.cos(math.radians(duong[a]["lat"])))
    print("đường", tk([p["lech"] for p in duong]), f"{time.time() - t0:.0f}s", flush=True)

    # So độc lập: way nhà có mã lớn hơn mọi mã OSM thấy trong Overture, tức vẽ sau ngày Overture chụp OSM.
    c.execute(f"""create or replace table moi as select id,refs from '{OSM}/ways.parquet' where tags['building'] is not null and tags['building']<>'no' and id>{d['way_lon_nhat']} order by hash(id) limit 4000""")
    n_moi = c.execute(f"select count(*) from '{OSM}/ways.parquet' where tags['building'] is not null and id>{d['way_lon_nhat']}").fetchone()[0]
    ids, g = da_giac(lay_way(c, "moi"))
    dl = nha_quanh(g)
    khop(dl, ids, g)
    # Mỗi nền OSM chỉ giữ căn chồng nhiều nhất.
    tot = {}
    for p in dl:
        if "osm" in p and p["iou"] > tot.get(p["osm"], {"iou": 0})["iou"]:
            tot[p["osm"]] = p
    dl = list(tot.values())
    cung = [p for p in dl if p["lech_tam"] < 0.15 and p["lech_dai"] < 0.15 and p["lech_rong"] < 0.15]
    dl = [p for p in dl if p not in cung]
    print("độc lập", n_moi, len(g), bo_so(dl), f"{time.time() - t0:.0f}s", flush=True)

    tinh_kq = []
    for ma, ten, _ in tinh():
        v, w = [p for p in nha if p["ma"] == ma], [p for p in duong if p["ma"] == ma]
        s = [p for p in v if "osm" in p]
        tinh_kq.append({"ma": ma, "ten": ten, "nha_mau": len(v), "nha_co_osm_de_so": len(s), "nha_khong_co_gi_de_so": len(v) - len(s), "nha_so_doc_lap": sum(p["nguon"] != "OpenStreetMap" for p in s),
                        "lech_tam_trung_vi_m": round(float(np.median([p["lech_tam"] for p in s])), 2) if s else None, "duong_mau": len(w), "duong_lech_trung_vi_m": round(float(np.median([p["lech"] for p in w])), 2)})
    kq = {
        "ghi_chu": "Lệch so với OpenStreetMap, không phải so với thực địa. Căn không có nền OSM thì KHÔNG kiểm được bằng cách này. Căn Overture lấy từ OSM thì phép so không độc lập: chỉ cho biết đường ống tạo ô không làm lệch.",
        "nha": {"mau": len(nha), "nguon_cua_mau": dict(Counter(p["nguon"] for p in nha)), "co_nen_osm": len(co), "khong_co_gi_de_so": len(nha) - len(co),
                "khong_doc_lap_nguon_osm": bo_so([p for p in co if p["nguon"] == "OpenStreetMap"]), "doc_lap_trong_mau": bo_so([p for p in co if p["nguon"] != "OpenStreetMap"])},
        "nha_so_doc_lap_mo_rong": {"cach_lam": f"nền nhà OSM vẽ sau ngày Overture chụp OSM (mã way lớn hơn {d['way_lon_nhat']}), so với nhà trong bộ ô ở cùng chỗ; đã bỏ căn trùng khít dưới 0,15 m",
                                   "nen_osm_moi_ca_nuoc": n_moi, "nen_osm_lay_mau": len(g), "co_nha_trong_bo_o": len(dl), "trung_khit_da_bo": len(cung), "khong_co_nha_chong_len": len(g) - len(dl) - len(cung), "chong_tot_iou_tu_0_5": sum(p["iou"] >= 0.5 for p in dl), **bo_so(dl),
                                   "luu_y": "Chỉ gồm cặp chồng nhau từ IoU 0,1 nên lệch lớn bị bỏ sót; nền OSM mới tập trung ở vài nơi, không đại diện cả nước. Hai bên đều vẽ từ ảnh vệ tinh, có thể cùng lệch so với thực địa."},
        "duong": {"mau": len(duong), "lech": tk([p["lech"] for p in duong]), "duoi_1_m": sum(p["lech"] < 1 for p in duong), "doc_lap": False, "luu_y": "Overture lấy đường từ OSM nên phép so này không độc lập. Ô z14 làm tròn tọa độ khoảng 0,6 m."},
        "tinh": tinh_kq, "tinh_khong_co_can_nao_so_duoc": [t["ten"] for t in tinh_kq if not t["nha_co_osm_de_so"]],
        "nguon": {"overture": RELEASE, "osm": "Geofabrik vietnam 2026-12-21, ODbL-1.0", "ngay": time.strftime("%Y-%m-%d")},
    }
    f = OUT / "do-dung.json"
    f.with_suffix(".tmp").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    f.with_suffix(".tmp").replace(f)
    print(json.dumps({k: v for k, v in kq.items() if k != "tinh"}, ensure_ascii=False, indent=1))
    k = kq["nha"]["khong_doc_lap_nguon_osm"]["lech_tam"]
    dat = k["n"] > 0 and k["trung_vi_m"] < 0.5 and kq["duong"]["lech"]["trung_vi_m"] < 1
    print("KẾT QUẢ:", "ĐẠT" if dat else "SAI", f"{time.time() - t0:.0f}s")
    sys.exit(not dat)


def nha_quanh(g):
    """Mọi nhà của bộ ô có tâm cách khung bao các đa giác dưới khoảng 30 m."""
    b = shapely.bounds(g)
    x0, y0 = merc(b[:, 0], b[:, 1])
    x1, y1 = merc(b[:, 2], b[:, 3])
    o = defaultdict(list)
    for i in range(len(g)):
        for tx in range(int((x0[i] - 30 + HALF) // SIZE), int((x1[i] + 30 + HALF) // SIZE) + 1):
            for ty in range(int((HALF - y1[i] - 30) // SIZE), int((HALF - y0[i] + 30) // SIZE) + 1):
                o[tx, ty].append(i)
    out = []
    with (OUT / "houses-3.pmtiles").open("rb") as f:
        rd = Reader(MmapSource(f))
        for (tx, ty), idx in o.items():
            if not (t := rd.get(14, tx, ty)):
                continue
            r = decode(gzip.decompress(t))
            X, Y = (tx + r["x"] / 65536) * SIZE - HALF, HALF - (ty + r["y"] / 65536) * SIZE
            k = shapely.STRtree(shapely.points(X, Y)).query(shapely.box(x0[idx] - 30, y0[idx] - 30, x1[idx] + 30, y1[idx] + 30), predicate="intersects")[1]
            for j in np.unique(k):
                q = r[j]
                out.append({"x": X[j], "y": Y[j], "dai": q["l"] * 0.02, "rong": q["w"] * 0.02, "goc": q["a"] / 65536 * math.pi})
    return out


if __name__ == "__main__":
    main()

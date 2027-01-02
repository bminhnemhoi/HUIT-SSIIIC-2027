"""Điểm hữu ích cho đội cứu hộ: Overture Places + OpenStreetMap -> diem-2.pmtiles (lớp diem, z8-z14) và diem.json (đếm theo tỉnh).

  python diem.py tai   tải nguồn vào src/places, src/osm (có rồi thì bỏ qua)
  python diem.py do    đo tỉ lệ điểm Overture đúng chỗ so với OpenStreetMap, trước và sau khi soát
  python diem.py       lọc, soát vị trí, khử trùng, ghi ô (khoảng một phút)

Trường: loai, ten, nguon (OSM | Overture | OSM+Overture), tin_cay (điểm tin cậy 0-1 của Overture; OSM không có điểm này nên bỏ trống).
Đây chỉ là công trình có trong nguồn mở, CHƯA ai xác nhận là an toàn hay dùng để sơ tán được. Không lấy số điện thoại, email, tên người.
"""
import gzip
import json
import math
import random
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import duckdb
import numpy as np
from common import BOXES, HALF, OUT, RELEASE, SRC, TileStore, merc
from soat_diem import noi_khac

PLACES, OSM = SRC / "places", SRC / "osm"
PBF = "https://download.geofabrik.de/asia/vietnam-latest.osm.pbf"
UA = {"User-Agent": "open-map-tiles-builder/1.0"}
ISLES = 110.5  # phía đông kinh độ này là Hoàng Sa, Trường Sa
GAN = 80  # mét, ngưỡng khử trùng của phiếu
CHAC = 0.9  # tin cậy của Overture
LAP = 5000  # mét: cùng tên, cùng loại trong khoảng này coi là một nơi bị ghim nhiều chỗ
TEN = "diem-2"  # đổi số khi dựng lại để trình duyệt không dùng bản cũ trong bộ nhớ đệm
MIN_CONF = 0.5  # dưới mức này Overture phần lớn là trang mạng xã hội cũ hoặc gắn sai loại
MINZ = {"benh_vien": 8, "chuyen_khoa": 12, "cuu_hoa": 8, "ben_thuyen": 9, "ubnd": 10, "cong_an": 10, "tram_y_te": 11, "cau": 11, "tram_xang": 11, "cho": 12, "truong_hoc": 12}

# Overture: phải khớp cả tên lẫn nhóm. Nhóm rộng (government_office, None) chấp nhận được vì tên đã neo ở đầu chuỗi.
CHUNG = {None, "community_and_government", "government_office", "social_or_community_service", "public_service", "geographic_entities"}
YTE = {"hospital", "health_care", "medical_service", "surgery", "outpatient_care_facility", "primary_care_or_general_clinic", "specialized_health_care", None}
HOC = {"education", "elementary_school", "preschool", "middle_school", "high_school", "place_of_learning", "campus_building", "college_university", "educational_facility", None}
OVT = {
    "tram_y_te": (r"(trạm y tế|trạm xá)", YTE | CHUNG),
    "benh_vien": (r"(bệnh viện|bv |trung tâm y tế|ttyt )", YTE),
    "truong_hoc": (r"(trường (tiểu|trung học|mầm|mẫu|thcs|thpt|pt|phổ thông|đại học|cao đẳng|th |mn )|tiểu học|thcs|thpt|mầm non|mẫu giáo|đại học)", HOC),
    "ubnd": (r"(trụ sở )?(ubnd|[uủ][yỷ] ban nhân dân)", CHUNG),
    "cuu_hoa": (r"(đội|phòng|sở|trạm|trụ sở|công an|cảnh sát)\b.*(pccc|cứu h[oỏ]|chữa cháy)", CHUNG | {"fire_station", "police_station"}),
    "cong_an": (r"(trụ sở )?(công an|đồn công an)", CHUNG | {"police_station"}),
    "ben_thuyen": (r"(bến (phà|đò|tàu|thuyền|cảng|du thuyền)|cảng|cầu cảng|phà )", {"marina", "pier", "public_transit_facility_or_service", "travel_and_transportation", "ferry_service", None}),
    "cau": (r"cầu ", {"bridge"}),
    "tram_xang": (r".*(xăng|petrol|oil|comeco|mipec|saigon ?petro|\bshell\b|fuel|chxd|idemitsu)", {"gas_station", "fueling_station"}),
    "cho": (r"chợ ", {"farmers_market", "market", "food_and_beverage_store", "shopping", None}),
}
SAI = {
    "benh_vien": r"thú |thẩm m[ỹĩ]|điện thoại|laptop|máy tính|đồng hồ|ô tô|xe |giày|túi|đồ (da|gỗ|chơi|điện)|\btóc\b|búp bê|cây cảnh|cây xanh|cây trồng|nhà thuốc|căng tin|implant|nha khoa|trồng răng|\bspa\b|hội đông y|tiêm |bãi đậu|vnvc",
    "cho": r"chợ (xe|đồ (cũ|si|da|gỗ|điện|chơi)|sim|ô tô|tốt|nhà đất|bđs|bất động|điện thoại|laptop|sỉ|thuốc|phụ tùng)\b|online|mua bán|thanh lý",
    "ben_thuyen": r"hàng không|sân bay|nhà hàng|cà phê|coffee|quán|cảng cạn|\bicd\b|cảng vụ",
    "truong_hoc": r"cựu|hội phụ huynh|\blớp \d|\bk\d\d\b|lái xe|đồng phục|photo|confession|đoàn trường|\bfan\b",
    "cong_an": r"nhân dân tỉnh.*báo|trại|tạm giam|tạm giữ",
    "ubnd": r"quán|cổng ",
    "cau": r"cầu (lông|thang|đường|nguyện|mây shop)",
}
# Bệnh viện thật nhưng không phải nơi đưa người bị nạn tới trước: tách loại riêng để đội không tới nhầm.
CHUYEN_KHOA = re.compile(r"\bmắt\b|răng hàm mặt|da liễu|tâm thần|cổ truyền|đông y|phục hồi|điều dưỡng|nam khoa|nam học|hiếm muộn|vô sinh|\bivf\b|dinh dưỡng|vật lý trị liệu|chăm sóc sức kho", re.I)
# Quân sự: bỏ hết, kể cả bệnh viện quân y (thuộc quân đội).
QUAN_SU = (r"quân sự|quân khu|quân đội|quân đoàn|quân y|quân chủng|quốc phòng|bộ đội|biên phòng|doanh trại|hải quân|không quân|sư đoàn|trung đoàn|lữ đoàn|tiểu đoàn|"
           r"sĩ quan|sỹ quan|cảnh sát biển|vùng \d hải|ra ?đa\b|phòng không|binh chủng|tăng thiết giáp|lục quân|đặc công|hậu cần|bộ tư lệnh|cảnh sát cơ động|(viện|bv) (tw |trung ương |số )?(4|7a?|7b|13|17|87|91|103|105|108|109|110|120|121|175|211|268|354)\b|quan su|quan doi|quan y|military|army|naval|navy")
TEN_LA = r"thành phố tam sa\b|sansha|xisha|nansha|zhongsha|yongxing|paracel|spratly|kalayaan|pag-?asa|taiping|itu aba|fiery cross|mischief|subi reef|woody island"
# Hoàng Sa, Trường Sa: name:vi trong OSM phần lớn là phiên âm tên Trung Quốc đặt, nên chỉ nhận tên chứa địa danh của Việt Nam.
TEN_DAO = (r"hoàng sa|phú lâm|linh côn|tri tôn|quang h[oò][aà]|duy mộng|quang ảnh|hữu nhật|trường sa|song tử|sơn ca|sinh tồn|nam yết|phan vinh|an bang|đá (tây|lát|đông|lớn|nam|thị)|"
           r"thuyền chài|tốc tan|núi le|tiên nữ|len đao|cô lin|phúc nguyên|tư chính|huyền trân|phúc tần|quế đường|ba kè")
CHU_LA = re.compile(r"[\u0e00-\u0eff\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
SDT = re.compile(r"(?:\+?84|0)[\s.\-]?\d(?:[\s.\-]?\d){7,9}")
LA = "tên trái chủ quyền, chữ nước ngoài, hoặc không mang địa danh Việt Nam ở Hoàng Sa và Trường Sa"
BAC_SI = re.compile(r"\b(bs|ths|bác s[ĩỹ])\b", re.I)
NGUOI = re.compile(r"(Nguyễn|Trần|Lê|Phạm|Hoàng|Huỳnh|Phan|Vũ|Võ|Đặng|Bùi|Đỗ|Hồ|Ngô|Dương|Lý) (Văn|Thị) ")
DUONG = "'motorway','trunk','primary','secondary','tertiary'"


# ---------- tải ----------
def tai():
    PLACES.mkdir(parents=True, exist_ok=True)
    OSM.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as ex:  # tối đa hai lời gọi cùng lúc
        list(ex.map(tai_places, ("00012", "00013", "00014", "00015")))
    p = OSM / "vietnam.osm.pbf"
    if not p.exists():
        with urllib.request.urlopen(urllib.request.Request(PBF, headers=UA), timeout=120) as r, p.with_suffix(".tmp").open("wb") as f:
            while b := r.read(1 << 20):
                f.write(b)
        p.with_suffix(".tmp").replace(p)
    c = ket_noi()
    src = f"ST_ReadOSM('{p.as_posix()}')"
    for name, q in (("ways", f"select id,tags,refs from {src} where kind='way' and tags is not null"),
                    ("rels", f"select id,tags,refs,ref_roles,ref_types from {src} where kind='relation' and tags is not null"),
                    ("nodes", f"select id,lon,lat,case when cardinality(tags)>0 then tags end tags from {src} where kind='node'")):
        dst = OSM / f"{name}.parquet"
        if not dst.exists():
            c.execute(f"copy ({q}) to '{dst.with_suffix('.tmp').as_posix()}' (format parquet, compression zstd)")
            dst.with_suffix(".tmp").replace(dst)
    # Bản Geofabrik cắt mất Hoàng Sa và phần lớn Trường Sa: lấy riêng bằng Overpass, lần lượt từng khung.
    for name, (w, s, e, n) in (("hoang-sa", BOXES[1]), ("truong-sa", BOXES[2])):
        dst = OSM / f"{name}.json"
        if dst.exists():
            continue
        b = f"({s},{w},{n},{e})"
        q = f"""[out:json][timeout:120];(nwr[amenity~"^(hospital|clinic|school|kindergarten|college|university|townhall|police|fire_station|ferry_terminal|fuel|marketplace)$"]{b};
          nwr[healthcare]{b};nwr[office=government]{b};nwr[man_made~"^(pier|bridge)$"]{b};nwr[leisure=marina]{b};nwr[harbour]{b};nwr[military]{b};nwr[landuse=military]{b};);out center tags;"""
        dst.write_bytes(overpass(q))


def tai_places(part):
    dst = PLACES / f"part-{part}.parquet"
    if dst.exists():
        return
    c = ket_noi()
    c.execute("install httpfs;load httpfs;set s3_region='us-west-2';set http_retries=8;set http_timeout=120")
    w = " or ".join(f"(bbox.xmin between {a} and {d} and bbox.ymin between {b} and {e})" for a, b, d, e in BOXES)
    tmp = PLACES / f"tmp_{part}.parquet"
    c.execute(f"""copy (select id,names.primary ten,confidence,basic_category,operating_status,list_distinct(list_transform(sources,lambda s:s.dataset)) ds,
        list_distinct(list_transform(sources,lambda s:s.license)) lic,bbox.xmin lon,bbox.ymin lat
        from read_parquet('s3://overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/part-{part}-*') where {w}) to '{tmp.as_posix()}' (compression zstd)""")
    tmp.replace(dst)


def overpass(q):
    may = ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter")  # máy chủ công cộng, đổi lượt khi quá tải
    for k in range(8):
        try:
            r = urllib.request.Request(may[k % 2], urllib.parse.urlencode({"data": q}).encode(), UA)
            with urllib.request.urlopen(r, timeout=180) as f:
                b = f.read()
            if "remark" not in json.loads(b):  # remark = hết giờ hoặc hết bộ nhớ, kết quả thiếu
                return b
        except OSError as e:
            print("Overpass:", e, flush=True)
        time.sleep(15 * 2 ** (k // 2))
    raise SystemExit("Overpass không trả lời")


def ket_noi():
    c = duckdb.connect()
    c.execute(f"install spatial;load spatial;set memory_limit='1500MB';set threads=4;set preserve_insertion_order=false;set temp_directory='{(SRC / 'tmp').as_posix()}'")
    return c


# ---------- đọc nguồn ----------
def tach_vien(lo, ten):
    n = unicodedata.normalize("NFC", ten or "").lower()
    return "chuyen_khoa" if lo == "benh_vien" and "đa khoa" not in n and CHUYEN_KHOA.search(n) else lo


def loai_osm(t):
    """Thẻ OSM -> loại, hoặc None."""
    a, n = t.get("amenity"), (t.get("name") or "").lower()
    if any(k.startswith(("disused:", "abandoned:", "demolished:")) for k in t) or t.get("disused") == "yes" or t.get("abandoned") == "yes":
        return None
    if a == "fire_station" or (a == "police" and re.search(r"pccc|cứu h[oỏ]|phòng cháy|chữa cháy", n)):
        return "cuu_hoa"
    if re.match(r"(trạm y tế|trạm xá|tyt )", n) and (a in ("clinic", "hospital", "doctors", "health_post") or t.get("healthcare")):
        return "tram_y_te"
    if a == "hospital" or t.get("healthcare") == "hospital":
        return None if re.search(r"phòng khám|nha khoa|vnvc|tiêm chủng|" + SAI["benh_vien"], n) else "benh_vien"
    if a == "clinic" and n.startswith("trung tâm y tế"):
        return "benh_vien"
    if a in ("school", "kindergarten", "college", "university"):
        return "truong_hoc"
    if a == "police":
        return "cong_an"
    if a == "townhall" or t.get("office") == "government":
        # Chỉ cấp xã; không rõ tên hoặc tên cấp khác thì bỏ, trừ townhall không tên (thẻ này ở Việt Nam dùng cho trụ sở UBND).
        return "ubnd" if re.search(r"ubnd|[uủ][yỷ] ban|^(xã|phường|thị trấn)", n) or (a == "townhall" and not n) else None
    if a == "ferry_terminal" or t.get("man_made") == "pier" or t.get("leisure") == "marina":
        return "ben_thuyen"
    return {"fuel": "tram_xang", "marketplace": "cho"}.get(a)


def doc_osm(c):
    """-> danh sách điểm OSM và danh sách đa giác quân sự (kinh, vĩ độ)."""
    import shapely

    o = OSM.as_posix()
    dk = """(tags['amenity'] in ('hospital','clinic','doctors','health_post','school','kindergarten','college','university','townhall','police','fire_station','ferry_terminal','fuel','marketplace')
        or tags['healthcare'] is not null or tags['office']='government' or tags['man_made']='pier' or tags['leisure']='marina')"""
    qs = "(tags['landuse']='military' or tags['military'] is not null)"
    cau = f"""((tags['bridge'] is not null and tags['bridge']<>'no' and (tags['highway'] in ({DUONG}) or (tags['highway'] in ('unclassified','residential','service','living_street','track')
        and (tags['bridge:name'] is not null or lower(tags['name']) like 'cầu %')))) or (tags['man_made']='bridge' and tags['name'] is not null))"""
    c.execute(f"""create table w as select 'w' k,id,tags,refs,{dk} poi,{qs} qs,{cau} cau from '{o}/ways.parquet' where {dk} or {qs} or {cau};
        create table r as select id,tags,{dk} poi,{qs} qs,unnest(refs) m,unnest(ref_types) mt from '{o}/rels.parquet' where {dk} or {qs};
        create table rw as select r.id rid,x.id wid,x.refs from r join '{o}/ways.parquet' x on r.m=x.id and r.mt='way'
          union all select r.id,x.id,x.refs from r join (select id,refs from st_readosm('{o}/vietnam.osm.pbf') where kind='way' and tags is null) x on r.m=x.id and r.mt='way';
        create table can as select distinct unnest(refs) id from (select refs from w union all select refs from rw);
        create table nd as select n.id,lon,lat from '{o}/nodes.parquet' n semi join can using(id)""")
    pts = [(t, lon, lat, 0.0, "n") for t, lon, lat in c.execute(f"select tags,lon,lat from '{o}/nodes.parquet' where tags is not null and {dk}").fetchall()]
    mil, cauv = [], []
    for _, tags, poi, quan, la_cau, xy in c.execute("""select w.id,any_value(tags),any_value(poi),any_value(qs),any_value(cau),list([lon,lat] order by i)
        from (select id,tags,poi,qs,cau,unnest(refs) ref,generate_subscripts(refs,1) i from w) w join nd on nd.id=w.ref group by w.id order by w.id""").fetchall():
        xy = np.array(xy)
        if quan and len(xy) > 3 and (xy[0] == xy[-1]).all():
            mil.append(shapely.make_valid(shapely.Polygon(xy)))
        if poi:
            pts.append((tags, *(xy.min(0) + xy.max(0)) / 2, 0.0, "w"))
        if la_cau:
            m = xy * [math.cos(math.radians(xy[0, 1])), 1] * 111195
            seg = np.r_[0, np.cumsum(np.hypot(*np.diff(m, axis=0).T))]
            if tags.get("man_made") == "bridge":
                cauv.append((tags, *(xy.min(0) + xy.max(0)) / 2, float(np.hypot(*np.ptp(m, axis=0)))))
            else:
                cauv.append((tags, float(np.interp(seg[-1] / 2, seg, xy[:, 0])), float(np.interp(seg[-1] / 2, seg, xy[:, 1])), float(seg[-1])))
    for tags, poi, quan, lines in c.execute("""select any_value(r.tags),any_value(r.poi),any_value(r.qs),list(l.xy) from (select distinct id,tags,poi,qs from r) r join
        (select rid,wid,list([lon,lat] order by i) xy from (select rid,wid,unnest(refs) ref,generate_subscripts(refs,1) i from rw) a join nd on nd.id=a.ref group by rid,wid) l on l.rid=r.id
        group by r.id order by r.id""").fetchall():
        xy = np.array([p for ln in lines for p in ln])
        if poi:
            pts.append((tags, *(xy.min(0) + xy.max(0)) / 2, 0.0, "w"))
        if quan:
            mil += list(shapely.get_parts(shapely.polygonize([shapely.LineString(ln) for ln in lines if len(ln) > 1])))
    for f in ("hoang-sa", "truong-sa"):
        for e in json.loads((OSM / f"{f}.json").read_text(encoding="utf-8"))["elements"]:
            p = e.get("center", e)
            t = e.get("tags", {})
            t["quan_su"] = bool(t.get("military") or t.get("landuse") == "military")
            pts.append((t, p["lon"], p["lat"], 0.0, "n"))
    out = []
    for t, lon, lat, _, k in pts:
        if (lo := loai_osm(t)):
            out.append({"loai": tach_vien(lo, ten_osm(t)), "ten": ten_osm(t), "lon": lon, "lat": lat, "src": "OSM", "tc": None, "uu": 0 if k == "w" else 1, "qs": bool(t.get("quan_su")), "la": bool(CHU_LA.search(t.get("name") or ""))})
    out += [{"loai": "cau", "ten": n, "lon": x, "lat": y, "src": "OSM", "tc": None, "uu": 0, "qs": False, "la": False} for n, x, y in gop_cau(cauv)]
    return out, mil


def ten_osm(t):
    n = t.get("name")
    if (n is None or CHU_LA.search(n)) and t.get("name:vi"):
        n = t["name:vi"]
    return n or t.get("official_name") or (t.get("brand") if t.get("amenity") == "fuel" else None)


def gop_cau(v):
    """Một cầu trong OSM hay bị cắt thành nhiều đoạn, hai chiều thành hai đường: nối các đoạn cùng tên chạm nhau rồi lấy đoạn gần giữa nhất."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    ten = []
    for t, *_ in v:
        n = t.get("bridge:name") or t.get("name") or ""
        ten.append(n if n.lower().startswith("cầu") or t.get("bridge:name") or t.get("man_made") == "bridge" else None)
    xy, ln = met([q[1] for q in v], [q[2] for q in v]), np.array([q[3] for q in v])
    pair = cKDTree(xy).query_pairs(3000, output_type="ndarray")
    d = np.hypot(*(xy[pair[:, 0]] - xy[pair[:, 1]]).T)
    pair = pair[d <= (ln[pair[:, 0]] + ln[pair[:, 1]]) / 2 + 60]
    pair = np.array([(a, b) for a, b in pair if (ten[a] or "").lower() == (ten[b] or "").lower()])
    _, nhom = connected_components(coo_matrix((np.ones(len(pair)), pair.T), (len(v), len(v))), directed=False)
    g = defaultdict(list)
    for i, k in enumerate(nhom):
        g[k].append(i)
    for idx in g.values():
        idx = np.array(idx)
        mid = np.average(xy[idx], axis=0, weights=ln[idx] + 1)
        i = idx[np.hypot(*(xy[idx] - mid).T).argmin()]
        yield ten[i], v[i][1], v[i][2]


def doc_overture(c):
    out = []
    # Nhiều nơi khác tên nằm đúng một tọa độ: ghim mặc định ở giữa phường, thành phố chứ không phải vị trí thật.
    chong = {(a, b): n for a, b, n in c.execute(f"""select round(lon,5),round(lat,5),count(distinct ten) from '{PLACES.as_posix()}/part-*.parquet'
        group by 1,2 having count(distinct ten)>1""").fetchall()}
    q = c.execute(f"""select ten,basic_category,confidence,lon,lat from '{PLACES.as_posix()}/part-*.parquet' where confidence>={MIN_CONF} and ten is not null
        and coalesce(operating_status,'open')='open' order by confidence desc,id""")
    while rows := q.fetchmany(100_000):
        for ten, cat, cf, lon, lat in rows:
            n = unicodedata.normalize("NFC", ten).lower().strip()
            for lo, (rx, nhom) in OVT.items():
                if cat in nhom and re.match(rx, n):
                    if not (lo in SAI and re.search(SAI[lo], n)):
                        out.append({"loai": tach_vien(lo, ten), "ten": ten.strip(), "lon": lon, "lat": lat, "src": "Overture", "tc": round(cf, 2), "uu": 2, "qs": False, "la": False, "chong": chong.get((round(lon, 5), round(lat, 5)), 1)})
                    break
    return out


# ---------- lọc ----------
def met(lon, lat):
    """Tọa độ mét gần đúng (co theo vĩ độ từng điểm qua Mercator) đủ dùng để tìm láng giềng; khoảng cách chính xác tính bằng cach()."""
    x, y = merc(np.asarray(lon, float), np.asarray(lat, float))
    return np.column_stack([x, y]) * math.cos(math.radians(16))


def cach(a, b):
    k = math.cos(math.radians((a["lat"] + b["lat"]) / 2))
    return math.hypot((a["lon"] - b["lon"]) * k, a["lat"] - b["lat"]) * 111195


def loc(pts, mil, bo):
    import geopandas as gpd
    import shapely
    from houses import offshore

    x, y = merc(np.array([p["lon"] for p in pts]), np.array([p["lat"] for p in pts]))
    pt = shapely.points(x, y)
    g = gpd.read_parquet(SRC / "stage" / "provinces.parquet")
    tinh = np.full(len(pts), -1)
    i, j = shapely.STRtree(pt).query(g.geometry.values, predicate="intersects")
    tinh[j] = i
    ngoai = np.flatnonzero(tinh < 0)
    ven = ngoai[offshore(x[ngoai], y[ngoai])]  # cầu cảng, nhà ven biển: ranh giới nguồn cắt sát mép nước
    tinh[ven] = shapely.STRtree(g.geometry.values).nearest(pt[ven])
    keep = []
    for p, k in zip(pts, tinh, strict=True):
        if k < 0:
            bo["ngoài lãnh thổ"].append(p["loai"])
            continue
        p["tinh"] = g.code.iloc[k]
        t = p["ten"] = unicodedata.normalize("NFC", re.sub(r"\s+", " ", p["ten"])).strip() if p["ten"] else None
        dao = p["lon"] > ISLES
        if t and not dao and CHU_LA.search(t):  # tên song ngữ (cầu biên giới, trường ngoại ngữ): chỉ giữ phần chữ Việt nếu có
            v = re.sub(r"[\s\-–(/|]+$", "", re.split(CHU_LA, t)[0])
            if re.search(r"[À-ỹĐđ]", v):
                bo["bỏ phần chữ nước ngoài trong tên song ngữ (giữ điểm)"].append(t)
                t = p["ten"] = v
        n = (t or "").lower()
        if p["qs"] or re.search(QUAN_SU, n):
            bo["quân sự (thẻ hoặc tên)"].append(t)
        elif re.search(TEN_LA, n) or (t and CHU_LA.search(t)) or (dao and (p["la"] or not re.search(TEN_DAO, n))):
            bo[LA].append(f"{p['loai']}: {t} ({p['lon']:.4f}, {p['lat']:.4f}, {p['src']})")
        elif p["loai"] == "ubnd" and t and re.search(r"tỉnh|huyện|quận|thành phố|thị xã|tp\b", n) and not re.search(r"\bxã\b(?! hội)|phường|thị trấn|đặc khu|\bp\.", re.sub("thị xã", "", n)):
            bo["UBND không phải cấp xã"].append(t)
        elif p["loai"] == "cong_an" and re.search(r"trại|tạm giam|tạm giữ", n):
            bo["nơi giam giữ"].append(t)
        else:
            if t and (BAC_SI.search(t) or (p["loai"] == "tram_xang" and NGUOI.search(t))):
                bo["xóa tên vì có tên người (giữ điểm)"].append(p["loai"])
                p["ten"] = None
            if t and SDT.search(t):
                bo["xóa tên vì có số điện thoại (giữ điểm)"].append(p["loai"])
                p["ten"] = None
            keep.append(p)
    ll = shapely.points([p["lon"] for p in keep], [p["lat"] for p in keep])
    quan = np.zeros(len(keep), bool)
    quan[shapely.STRtree(ll).query(np.array(mil), predicate="intersects")[1]] = True
    out = []
    for p, m in zip(keep, quan, strict=True):
        if m:
            bo["nằm trong đất quân sự (OSM)"].append(p["ten"])
        else:
            out.append(p)
    return out


VIET_TAT = [("uy ban nhan dan", "ubnd"), ("tieu hoc", "th"), ("trung hoc co so", "thcs"), ("trung hoc pho thong", "thpt"), ("mam non", "mn"), ("mau giao", "mn"), ("dai hoc", "dh"), ("cao dang", "cd"),
            ("benh vien", "bv"), ("trung tam y te", "ttyt"), ("cua hang xang dau", ""), ("tram xang dau", ""), ("tram xang", ""), ("cay xang", ""), ("xang dau", "")]
CAP = {"th", "thcs", "thpt", "mn", "dh", "cd"}
THUA = {"truong", "bv", "ttyt", "tram", "y", "te", "xa", "ubnd", "phuong", "p", "tt", "thi", "tran", "cong", "an", "cho", "cau", "ben", "pha", "cang", "do", "tau", "da", "khoa", "huyen", "quan", "tinh", "thanh", "pho", "tp", "q", "h", "so", "co", "va"}


@lru_cache(None)
def khoa(ten):
    """Tên -> (cấp học, số, từ riêng) để so."""
    n = unicodedata.normalize("NFD", ten.lower().replace("đ", "d"))
    n = re.sub(r"[^a-z0-9]+", " ", "".join(ch for ch in n if not unicodedata.combining(ch)))
    for a, b in VIET_TAT:
        n = n.replace(a, b)
    w = set(n.split())
    return w & CAP, {q for q in w if q.isdigit()}, frozenset(w - CAP - THUA) or frozenset(w - CAP)


def giong(a, b):
    """Hai tên có thể là một nơi. Thiếu tên một bên thì coi là giống (cùng loại, đã gần nhau)."""
    if not a or not b:
        return True
    (ca, sa, ra), (cb, sb, rb) = khoa(a), khoa(b)
    if (ca and cb and not ca & cb) or (sa and sb and not sa & sb):
        return False
    return not ra or not rb or len(ra & rb) / min(len(ra), len(rb)) >= 0.6


def trung(a, b):
    return a["loai"] == b["loai"] and (d := cach(a, b)) <= GAN and (giong(a["ten"], b["ten"]) or (a["loai"] == "tram_xang" and d <= 40))


def khu_trung(pts):
    """Tham lam: điểm OSM có tên trước, rồi Overture theo điểm tin cậy, rồi điểm không tên. Điểm sau trùng điểm đã giữ thì nhập vào điểm gần nhất."""
    pts = sorted(pts, key=lambda p: (p["ten"] is None, p["uu"], -(p["tc"] or 0), p["lon"], p["lat"]))
    o = defaultdict(list)
    keep = []
    for p in pts:
        cx, cy = int(p["lon"] * 1000), int(p["lat"] * 1000)  # ô khoảng 105-110 m, lớn hơn GAN
        near = [q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in o[cx + dx, cy + dy] if trung(p, q)]
        if near:
            q = min(near, key=lambda q: cach(p, q))
            q["ng"].add(p["src"])
            if p["src"] != q["src"] and q["lech"] is None:
                q["lech"] = cach(p, q)
            q["tc"] = max((v for v in (q["tc"], p["tc"]) if v is not None), default=None)
        else:
            p["ng"], p["lech"] = {p["src"]}, None
            o[cx, cy].append(p)
            keep.append(p)
    return keep


def khoa_noi(p):
    """Khóa để biết hai điểm cùng nói về một nơi; None nếu tên không đủ riêng."""
    if not p["ten"]:
        return None
    c, s, r = khoa(p["ten"])
    # Bệnh viện và trung tâm y tế cùng tên địa phương thường là hai cơ sở.
    tt = bool(re.search(r"trung tâm y tế|ttyt", p["ten"].lower()))
    return (p["tinh"], p["loai"], tt, frozenset(c), frozenset(s), r) if r else None


def soat(ovt, osm, bo):
    """Bỏ điểm Overture có dấu hiệu ghim sai chỗ. Điểm tin cậy cao xét trước, nên trong các điểm cùng tên luôn còn lại một."""
    o, giu, keep = defaultdict(list), defaultdict(list), []
    for q in osm:
        o[khoa_noi(q)].append(q)
    for p in sorted(ovt, key=lambda p: (-p["tc"], p["lon"], p["lat"])):
        k = khoa_noi(p)
        dao, d = p["lon"] > ISLES, min((cach(p, q) for q in o[k]), default=math.inf) if k else math.inf
        if p["ten"] and not dao and d > GAN:
            # Đo riêng từng nhóm: tin cậy từ CHAC trở lên thì tên lạ hay chồng đôi vẫn thường đúng chỗ; bệnh viện lớn còn có khoa, nhà thuốc dùng chung tọa độ.
            chac = p["tc"] >= CHAC
            if not chac and noi_khac(p):
                ly = "Overture: tên nói về nơi khác chỗ ghim"
            elif p["chong"] > 1 and not (chac and (p["chong"] == 2 or p["loai"] in ("benh_vien", "chuyen_khoa"))):
                ly = "Overture: nhiều nơi chồng một tọa độ"
            elif d <= LAP:
                ly = "Overture: OpenStreetMap đã có nơi này ở chỗ khác"
            elif k and any(cach(p, q) <= LAP for q in giu[k]):
                ly = "Overture: cùng tên với điểm tin cậy hơn ở gần"
            else:
                ly = None
            if ly:
                bo[ly].append(p["ten"])
                continue
        giu[k].append(p)
        keep.append(p)
    return keep


def do():
    """Lấy các nơi mà OpenStreetMap chỉ có đúng một điểm cùng tên trong tỉnh làm chuẩn. Cách trên 5 km có thể là hai nơi trùng tên nên tỉ lệ sai là mức trần."""
    c = ket_noi()
    osm, mil = doc_osm(c)
    tho = loc(osm + doc_overture(c), mil, defaultdict(list))
    o = defaultdict(list)
    for p in tho:
        if p["src"] == "OSM" and p["lon"] < ISLES:
            o[khoa_noi(p)].append(p)
    ovt = [p for p in tho if p["src"] == "Overture"]
    for ten, ds in (("trước khi soát", ovt), ("sau khi soát, chưa nhìn OpenStreetMap", soat(ovt, [], defaultdict(list)))):
        d = np.array([cach(p, o[k][0]) for p in ds if (k := khoa_noi(p)) and len(o.get(k, ())) == 1])
        print(f"{ten}: {len(ds)} điểm, đối chiếu được {len(d)}, trong 200 m {np.mean(d <= 200):.0%}, 200 m-5 km {np.mean((d > 200) & (d <= LAP)):.0%}, trên 5 km {np.mean(d > LAP):.0%}")


def doi_chieu(chon, tho):
    """Mỗi điểm trong chon: nguồn còn lại có cùng nơi (cùng loại, tên giống) trong 500 m không, lệch bao nhiêu mét."""
    o = defaultdict(list)
    for p in tho:
        if p["ten"]:
            o[p["src"], p["loai"], int(p["lon"] * 200), int(p["lat"] * 200)].append(p)
    rows = []
    for p in chon:
        cx, cy, kia = int(p["lon"] * 200), int(p["lat"] * 200), "OSM" if p["src"] == "Overture" else "Overture"
        d = [(cach(p, q), q["ten"]) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in o.get((kia, p["loai"], cx + dx, cy + dy), ()) if giong(p["ten"], q["ten"])]
        m = min((v for v in d if v[0] <= 500), default=(None, None))
        rows.append({"loai": p["loai"], "ten": p["ten"], "nguon": p["src"], "ten_nguon_kia": m[1], "lech_m": None if m[0] is None else round(m[0]),
                     "ket_qua": "khong_thay_o_nguon_kia" if m[0] is None else "khop" if m[0] <= GAN else "lech_80_500_m"})
    n = Counter(r["ket_qua"] for r in rows)
    co = n["khop"] + n["lech_80_500_m"]
    return {"so_diem": len(rows), **n, "ti_le_lech_tren_diem_co_o_ca_hai": round(n["lech_80_500_m"] / co, 3) if co else None, "chi_tiet": rows}


# ---------- ghi ----------
def ghi(keep):
    from mapbox_vector_tile import encode
    from pmtiles.tile import Compression, TileType

    store = TileStore(OUT / f"{TEN}.pmtiles")
    x, y = merc(np.array([p["lon"] for p in keep]), np.array([p["lat"] for p in keep]))
    minz = np.array([MINZ[p["loai"]] for p in keep])
    for z in range(8, 15):
        n = 2**z
        fx, fy = (x + HALF) / (2 * HALF) * n, (HALF - y) / (2 * HALF) * n
        o = defaultdict(list)
        for i in np.flatnonzero(minz <= z):
            o[int(fx[i]), int(fy[i])].append(i)
        for (tx, ty), idx in o.items():
            fs = [{"geometry": f"POINT({int((fx[i] - tx) * 4096)} {int((fy[i] - ty) * 4096)})",
                   "properties": {k: v for k, v in (("loai", keep[i]["loai"]), ("ten", keep[i]["ten"]), ("nguon", "+".join(sorted(keep[i]["ng"]))), ("tin_cay", keep[i]["tc"])) if v is not None}} for i in idx]
            store.add(z, tx, ty, gzip.compress(encode({"name": "diem", "features": fs}, default_options={"y_coord_down": True}), 6, mtime=0))
    box = (min(b[0] for b in BOXES), min(b[1] for b in BOXES), max(b[2] for b in BOXES), max(b[3] for b in BOXES))
    store.close(TileType.MVT, Compression.GZIP, box, 8, 14, {
        "name": "Điểm hữu ích", "description": __doc__, "minzoom_theo_loai": MINZ,
        "vector_layers": [{"id": "diem", "fields": {"loai": "String", "ten": "String", "nguon": "String", "tin_cay": "Number"}, "minzoom": 8, "maxzoom": 14}],
        "attribution": "OpenStreetMap contributors (ODbL); Overture Maps Foundation, Meta, Microsoft (CDLA-Permissive-2.0); Foursquare (Apache-2.0); AllThePlaces (CC0)"})


def main():
    import geopandas as gpd

    c = ket_noi()
    osm, mil = doc_osm(c)
    ovt = doc_overture(c)
    c.close()
    bo = defaultdict(list)
    tho = loc(osm + ovt, mil, bo)
    print("thô", Counter(p["src"] for p in tho), "bỏ", {k: len(v) for k, v in bo.items()}, flush=True)
    osm = [p for p in tho if p["src"] == "OSM"]
    keep = khu_trung([dict(p) for p in osm + soat([p for p in tho if p["src"] == "Overture"], osm, bo)])
    print("sau soát, khử trùng", len(keep), flush=True)
    ghi(keep)
    ten = gpd.read_parquet(SRC / "stage" / "provinces_ll.parquet").set_index("code")["name"]
    dem = defaultdict(Counter)
    for p in keep:
        dem[p["tinh"]][p["loai"]] += 1
    lech = [p["lech"] for p in keep if p["lech"] is not None]
    d = {
        "ghi_chu": "Công trình có trong nguồn mở, chưa ai xác nhận là an toàn hay dùng để sơ tán được. Thiếu trong danh sách không có nghĩa là ngoài thực tế không có. Tên theo nguồn, có thể là tên xã cũ trước 1/7/2025.",
        "tong": len(keep), "theo_loai": dict(Counter(p["loai"] for p in keep).most_common()), "theo_nguon": dict(Counter("+".join(sorted(p["ng"])) for p in keep)),
        "khong_ten": dict(Counter(p["loai"] for p in keep if not p["ten"])),
        "tinh": [{"ma": k, "ten": ten[k], "tong": sum(dem[k].values()), **{lo: dem[k][lo] for lo in MINZ}} for k in sorted(ten.index)],
        "hoang_sa_truong_sa": {"giu": [{"loai": p["loai"], "ten": p["ten"], "lon": round(p["lon"], 5), "lat": round(p["lat"], 5)} for p in keep if p["lon"] > ISLES]},
        "ten_la_da_loai": sorted(bo[LA]),
        "da_bo": {k: len(v) for k, v in bo.items()},
        "gop_hai_nguon": {"so_diem": len(lech), "lech_trung_vi_m": round(float(np.median(lech)), 1), "lech_95_m": round(float(np.percentile(lech, 95)), 1), "luu_y": f"chỉ gồm cặp cách nhau dưới {GAN} m nên đã bị chặn trên"},
        "mau_60": doi_chieu(random.Random(60).sample([p for p in keep if p["ten"]], 60), tho),
        "doi_chieu_moi_diem_overture": {k: v for k, v in doi_chieu([p for p in tho if p["src"] == "Overture" and p["ten"]], tho).items() if k != "chi_tiet"},
        "nguon": [{"ten": f"Overture Maps Places {RELEASE}", "url": "https://docs.overturemaps.org/attribution/", "giay_phep": "CDLA-Permissive-2.0 (Meta, Microsoft và nguồn khác), Apache-2.0 (Foursquare), CC0-1.0 (AllThePlaces)", "ngay_tai": "2026-12-23", "luu_y": f"chỉ nhận tin cậy từ {MIN_CONF}"},
                  {"ten": "OpenStreetMap, bản cắt Geofabrik 2026-12-21; Hoàng Sa, Trường Sa qua Overpass", "url": "https://download.geofabrik.de/asia/vietnam.html", "giay_phep": "ODbL-1.0", "ngay_tai": "2026-12-23"}],
    }
    tmp = OUT / "diem.json.tmp"
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(OUT / "diem.json")
    print(json.dumps({k: v for k, v in d.items() if k not in ("tinh", "mau_60", "nguon")}, ensure_ascii=False)[:3000])
    print({k: v for k, v in d["mau_60"].items() if k != "chi_tiet"})


if __name__ == "__main__":
    {"tai": tai, "do": do}.get((sys.argv[1:] or [""])[0], main)()

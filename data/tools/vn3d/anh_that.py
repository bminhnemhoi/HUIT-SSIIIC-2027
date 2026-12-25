"""Ảnh thật có tọa độ quanh danh thắng, trung tâm 34 tỉnh và Đông Hòa -> out/anh-that.json (chỉ siêu dữ liệu và đường dẫn, không tải ảnh).

  python anh_that.py          Wikimedia Commons và Panoramax (không cần khóa); có đệm ở src/anh, chạy lại thì tiếp chỗ dở
  python anh_that.py do-phu   đo độ phủ tại 40 điểm -> src/anh/do-phu.json

Mỗi ảnh: lon, lat, tieu_de, tac_gia, giay_phep, trang_goc, anh_nho (cùng noi, nguon, nam). Chỉ CC0, CC BY, CC BY-SA, phạm vi công cộng.
Khi hiện ảnh phải ghi tác giả, giấy phép và liên kết trang gốc.
Lọc theo chữ (tiêu đề, thể loại, mô tả), không nhìn ảnh, nên vẫn có thể sót; danh sách từ ở BO. Người điều phối nên xem lướt trước khi đưa lên giao diện.
"""
import hashlib
import html
import json
import math
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import duckdb
from common import OUT, SRC

UA = {"User-Agent": "open-map-photo-index/1.0"}  # tên chung theo luật dự án; gọi lần lượt từng lời gọi một
DEM = SRC / "anh"
MOI_NOI = 12  # ảnh Commons tối đa mỗi nơi
# Trung tâm hành chính tỉnh sau 1/7/2025: mã tỉnh -> tên điểm place trong OSM.
TAM = {"01": "Hà Nội", "04": "Cao Bằng", "08": "Tuyên Quang", "11": "Điện Biên Phủ", "12": "Lai Châu", "14": "Sơn La", "15": "Yên Bái", "19": "Thái Nguyên", "20": "Lạng Sơn",
       "22": "Quảng Ninh", "24": "Bắc Giang", "25": "Việt Trì", "31": "Hải Phòng", "33": "Phố Hiến", "37": "Hoa Lư", "38": "Hạc Thành", "40": "Thành Vinh", "42": "Hà Tĩnh", "44": "Đồng Hới",
       "46": "Huế", "48": "Đà Nẵng", "51": "Quảng Ngãi", "52": "Quy Nhơn", "56": "Nha Trang", "66": "Buôn Ma Thuột", "68": "Đà Lạt", "75": "Đồng Nai", "79": "Thành phố Hồ Chí Minh",
       "80": "Tân An", "82": "Mỹ Tho", "86": "Vĩnh Long", "91": "Rạch Giá", "92": "Cần Thơ", "96": "Cà Mau"}
# Danh thắng: mã tỉnh, tên, [mã OSM khi tên trong OSM khác]. Vị trí lấy từ OSM, không nhập tay.
DANH_THANG = [
    ("01", "Lăng Chủ tịch Hồ Chí Minh"), ("01", "Khuê Văn Các"), ("01", "Hồ Hoàn Kiếm", "relation/198437"), ("04", "Thác Bản Giốc"), ("08", "Cột cờ Lũng Cú"), ("11", "Tượng đài chiến thắng Điện Biên Phủ"),
    ("12", "Đèo Ô Quy Hồ"), ("14", "Nhà tù Sơn La"), ("15", "Sa Pa"), ("15", "Fansipan", "node/13282179825"), ("19", "Hồ Ba Bể", "relation/7109450"), ("20", "Động Tam Thanh"), ("22", "Đảo Ti Tốp", "way/342805164"), ("22", "Cầu Bãi Cháy"),
    ("24", "Chùa Dâu"), ("25", "Đền Hùng", "node/11395352271"), ("31", "Nhà hát lớn Hải Phòng", "way/242055606"), ("33", "Chùa Keo"), ("37", "Chùa Bái Đính"), ("37", "Nhà thờ Phát Diệm", "way/161664822"), ("38", "Thành nhà Hồ"), ("38", "Cầu Hàm Rồng"),
    ("40", "Khu di tích Kim Liên"), ("42", "Ngã ba Đồng Lộc"), ("44", "Động Phong Nha"), ("44", "Thành cổ Quảng Trị"), ("46", "Ngọ Môn"), ("46", "Chùa Thiên Mụ"), ("48", "Cầu Rồng"),
    ("48", "Chùa Cầu"), ("48", "Mỹ Sơn"), ("51", "Nhà thờ gỗ Kon Tum", "way/464462559"), ("52", "Tháp Đôi"), ("56", "Tháp Bà Ponagar", "way/146780347"), ("66", "Tháp Nhạn"), ("66", "Gành Đá Đĩa", "way/1229067977"), ("68", "Ga Đà Lạt"),
    ("75", "Văn miếu Trấn Biên"), ("79", "Nhà thờ Đức Bà"), ("79", "Landmark 81", "node/11868700660"), ("79", "Chợ Bến Thành"), ("80", "Tòa Thánh Tây Ninh", "node/6232956185"), ("82", "Chùa Vĩnh Tràng"), ("86", "Cầu Mỹ Thuận"),
    ("91", "Miếu Bà Chúa Xứ"), ("91", "Dinh Cậu"), ("92", "Cầu Cần Thơ", "way/166552096"), ("92", "Bến Ninh Kiều", "way/168524339"), ("96", "Mũi Cà Mau", "node/6274203261"),
]
# Bỏ: chân dung, người, người gặp nạn, quân sự, tư liệu chiến tranh, ảnh không phải cảnh tại chỗ.
BO = {
    "người": r"portrait|chân dung|people(?!.s committee)|person|usaid|patient|pharmacist|teacher|receives|beneficiar|treatment|health care|ngày hội|\bm[ae]n\b|wom[ae]n|girl|boy|child|children|\bkids?\b|baby|family|couple|wedding|selfie|student|vendor|seller|farmer|worker|monk|tourist|model|bride|crowd|festival|parade|ceremony|"
             r"concert|meeting|conference|summit|president|minister|visit of|delegation|athlete|football|player|dancer|người|cô gái|trẻ em|phụ nữ|đám cưới|lễ hội|hội nghị|ambassador|secretary|wikimedian|wikipedian|"
             r"meetup|street food vendor|cosplay|miss |singer|actor|by name|births|deaths",
    "người gặp nạn": r"victim|casualt|dead|death|corpse|funeral|injur|accident|disaster|rescue|flood|storm|typhoon|earthquake|fire in|fires in|massacre|nạn nhân|tai nạn|lũ lụt|bão |tử vong|tang lễ|thảm sát|skull|execution|prison|torture",
    "quân sự": r"military|army|navy|naval|air force|soldier|troop|marine corps|weapon|\btanks?\b|missile|aircraft|fighter|helicopter|bunker|barrack|base camp|\bwar\b|wartime|warship|\bgun|cannon|artillery|bomb|quân đội|quân sự|hải quân|bộ đội|chiến tranh|"
               r"\busaf\b|\bus navy\b|\bvietcong\b|\barvn\b|border guard|biên phòng|police|công an|veteran",
    "không phải ảnh cảnh": r"\bmaps?\b|bản đồ|logo|flag of|coat of arms|diagram|drawing|painting|poster|stamp|banknote|coin|document|text|screenshot|satellite|landsat|sentinel|nasa|iss0|museum|artefact|artifact|exhibit|interior|food|dish|cuisine|"
                           r"\bph[oở]\b|bánh|drink|beer|coffee|insect|bird|flower|plant|butterfl|animal|\bcat\b|\bdog\b|fish|snake|spider|herbarium|menu|portrait|sign\b|signs\b|vehicle|motorcycle|locomotive|\bcars?\b|\bbus\b|newspaper|"
                           r"\bsuv\b|vinfast|nokia|samsung|iphone|propaganda|banner|flora of|botan|\bseed|\bfruit|\bwood\b|youth league|receipt|packag|bottle|toilet|product|"
                           r"oppo|xperia|lenovo|realme|casio|masstel|viettel|pavilion|ideapad|remote|phones?\b|laptop|inaturalist|species|idae\b|fauna|fossil|blossom|hoa sen|restaurant|dinner|milkshake|cake|hàng ăn|vịt|"
                           r"nhà hàng|nha hang|beauty|mỹ phẩm|vitamin|graffiti|nội quy|pearl|botany|\btrees?\b|nepenthes|petrea|goly",
}
GIAY = re.compile(r"^(cc0|cc[ -]by([ -]sa)?[ -]\d|public domain|pd\b|cc[ -]pd)", re.I)


def goi(url, cho=2.5):
    """Lấy JSON, có đệm trên đĩa; 429/5xx thì chờ lâu dần."""
    f = DEM / "dem" / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                d = json.loads(r.read())
            if "error" in d and d["error"].get("code") in ("maxlag", "ratelimited"):
                raise OSError(d["error"]["code"])
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            time.sleep(cho)
            return d
        except OSError as e:
            if isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503, 504):
                raise
            print("  chờ rồi gọi lại:", repr(e)[:120], url[:60], flush=True)
            time.sleep(max(15 * 2**k, int((getattr(e, 'headers', None) and e.headers.get('Retry-After')) or 0)))
    raise SystemExit(f"không gọi được {url[:100]}")


def commons(lat, lon, ban_kinh, n=500):
    """Ảnh Commons quanh một điểm: gọi geosearch lấy tên tệp, rồi lấy thông tin theo lô 50."""
    q = {"action": "query", "format": "json", "formatversion": 2, "maxlag": 5}
    u = "https://commons.wikimedia.org/w/api.php?"
    ids = [g["pageid"] for g in goi(u + urllib.parse.urlencode({**q, "list": "geosearch", "gscoord": f"{lat:.5f}|{lon:.5f}", "gsradius": ban_kinh, "gsnamespace": 6, "gslimit": n}))["query"]["geosearch"]][:150]  # gần nhất trước; đủ chọn 12 ảnh mà không làm nặng máy chủ
    out = []
    for i in range(0, len(ids), 50):
        p = {**q, "prop": "imageinfo|coordinates|categories", "pageids": "|".join(map(str, ids[i:i + 50])), "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 500, "colimit": 500, "cllimit": 500, "clshow": "!hidden",
             "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|DateTimeOriginal|ImageDescription|AttributionRequired|Restrictions"}
        out += goi(u + urllib.parse.urlencode(p))["query"]["pages"]
    return out


def chu(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def loc(pg, bo):
    """Một trang Commons -> bản ghi, hoặc None và đếm lý do bỏ."""
    ii = (pg.get("imageinfo") or [{}])[0]
    m = {k: v.get("value", "") for k, v in (ii.get("extmetadata") or {}).items()}
    ten = re.sub(r"\.\w+$", "", pg["title"].removeprefix("File:"))
    giay, tac = chu(m.get("LicenseShortName")), chu(m.get("Artist"))
    van = " | ".join([ten, chu(m.get("ImageDescription")), *(c["title"].removeprefix("Category:") for c in pg.get("categories", []))]).lower()
    nam = re.search(r"(19|20)\d\d", chu(m.get("DateTimeOriginal")))
    ly = None
    if not pg.get("coordinates"):
        ly = "không có tọa độ"
    elif ii.get("mime") != "image/jpeg" or min(ii["width"], ii["height"]) < 700:
        ly = "không phải ảnh chụp hoặc quá nhỏ"
    elif re.search(r"[\u3400-\u9fff]|detian", ten, re.I):
        ly = "tiêu đề chữ Hán hoặc tên Trung Quốc (có thể gọi tên địa danh trái với tên Việt Nam)"
    elif re.match(r"[A-Z][a-z]+ [a-z]+, Vietnam \d+$", ten) or (re.match(r"[A-Z][a-z]+ [a-z]+(-| \d|, Vietnam| - |$)", ten) and not re.search(r"\b(bay|city|bridge|market|street|river|temple|tower|pagoda|lake|station|cathedral|scene|skyline|church|square)\b", ten.lower()) and re.search(r"(us|is|a|um|ens|ae)\b", ten.split()[1])):
        ly = "tên khoa học của loài"
    elif not GIAY.match(giay) or re.search(r"\b(nc|nd)\b", giay, re.I):
        ly = "giấy phép ngoài danh sách"
    elif not tac and not re.match(r"cc0|public|pd", giay, re.I):
        ly = "thiếu tác giả"
    elif not nam or int(nam[0]) < 2005:
        ly = "không rõ năm hoặc trước 2005 (tránh tư liệu chiến tranh)"
    else:
        ly = next((k for k, rx in BO.items() if re.search(rx, van)), None)
    if ly:
        bo[ly] += 1
        return None
    c = pg["coordinates"][0]
    return {"lon": round(c["lon"], 6), "lat": round(c["lat"], 6), "tieu_de": ten, "tac_gia": tac[:120] or "không ghi", "giay_phep": giay, "trang_goc": ii["descriptionurl"], "anh_nho": ii["thumburl"].split("?")[0],
            "nguon": "Wikimedia Commons", "nam": int(nam[0])}


def panoramax(lat, lon, d, n):
    k = d / 111195
    b = f"{lon - k / math.cos(math.radians(lat)):.5f},{lat - k:.5f},{lon + k / math.cos(math.radians(lat)):.5f},{lat + k:.5f}"
    return goi(f"https://api.panoramax.xyz/api/search?bbox={b}&limit={n}")["features"]


def doc_panoramax(f):
    giay = next((ln["href"] for ln in f["links"] if ln["rel"] == "license"), "")
    ten = {"CC-BY-SA-4.0": "CC BY-SA 4.0", "by-sa/4.0": "CC BY-SA 4.0", "CC0-1.0": "CC0"}
    g = next((v for k, v in ten.items() if k in giay), None)
    if g is None:
        return None
    lon, lat = f["geometry"]["coordinates"]
    inst = next((ln for ln in f["links"] if ln["rel"] == "via"), {})
    tac = ", ".join(p["name"] for p in f.get("providers", []) if p.get("name")) or "không ghi"
    ngay = f["properties"].get("datetime", "")[:10]
    return {"lon": round(lon, 6), "lat": round(lat, 6), "tieu_de": f"Ảnh đường phố {ngay}", "tac_gia": tac, "giay_phep": g, "trang_goc": f"https://api.panoramax.xyz/#focus=pic&pic={f['id']}",
            "anh_nho": f["assets"]["thumb"]["href"], "nguon": f"Panoramax ({inst.get('instance_name', '?')})", "nam": int(ngay[:4] or 0)}


def khong_dau(s):
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def vi_tri(c, o, ma):
    """Tâm khung bao của một đối tượng OSM (node/way/relation)."""
    k, i = ma.split("/")
    if k == "node":
        return c.execute(f"select lon,lat from '{o}/nodes.parquet' where id={i}").fetchone()
    way = f"select refs from '{o}/ways.parquet' where id={i}" if k == "way" else (
        f"select refs from st_readosm('{o}/vietnam.osm.pbf') where kind='way' and id in (select unnest(refs) from '{o}/rels.parquet' where id={i})")
    return c.execute(f"select (min(lon)+max(lon))/2,(min(lat)+max(lat))/2 from '{o}/nodes.parquet' where id in (select unnest(refs) from ({way}))").fetchone()


def cac_noi():
    """-> [(nhóm, tên, mã tỉnh, lon, lat, mã OSM)]; vị trí tra trong bản OSM đã tải."""
    f = DEM / "noi.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    import geopandas as gpd
    from shapely import Point

    o = (SRC / "osm").as_posix()
    c = duckdb.connect()
    c.execute("load spatial;set memory_limit='1500MB';set threads=4")
    c.execute(f"""create table n as select id,tags,lon,lat from '{o}/nodes.parquet' where tags is not null and tags['name'] is not null;
        create table w as select id,tags,refs from '{o}/ways.parquet' where tags['name'] is not null and (tags['highway'] is null or tags['bridge'] is not null)""")
    v = [("node", i, t, x, y) for i, t, x, y in c.execute("select id,tags,lon,lat from n").fetchall()]
    g = gpd.read_parquet(SRC / "stage" / "provinces_ll.parquet").set_index("code").geometry
    can = {khong_dau(t) for _, t, *_ in DANH_THANG} | {khong_dau(t) for t in TAM.values()}
    rows = c.execute("select id,tags,refs from w").fetchall()
    rows = [r for r in rows if khong_dau(r[1]["name"]) in can or any(khong_dau(r[1]["name"]).startswith(q) for q in can)]
    c.execute("create table nid(id bigint)")
    c.executemany("insert into nid values (?)", [(q,) for q in {q for r in rows for q in r[2]}])
    xy = {i: (x, y) for i, x, y in c.execute(f"select id,lon,lat from '{o}/nodes.parquet' semi join nid using(id)").fetchall()}
    for i, t, refs in rows:
        p = [xy[q] for q in refs if q in xy]
        if p:
            v.append(("way", i, t, (min(a for a, _ in p) + max(a for a, _ in p)) / 2, (min(b for _, b in p) + max(b for _, b in p)) / 2))
    v = [(*q, khong_dau(q[2]["name"])) for q in v]

    def tim(ma, ten, dk):
        k = khong_dau(ten)
        tu = [q for q in v if (q[5] == k or q[5].startswith(k + " ")) and dk(q[2]) and g[ma].contains(Point(q[3], q[4]))]
        return min(tu, key=lambda q: (q[5] != k, q[0] != "way", -len(q[2]), q[1]), default=None)

    out = []
    for ma, ten in TAM.items():
        q = tim(ma, ten, lambda t: t.get("place") in ("city", "town", "suburb", "quarter"))
        out.append(("trung tâm tỉnh", ten, ma, *(q[3:5] if q else (None, None)), f"{q[0]}/{q[1]}" if q else None))
    for ma, ten, *ma_osm in DANH_THANG:
        if ma_osm:
            out.append(("danh thắng", ten, ma, *vi_tri(c, o, ma_osm[0]), ma_osm[0]))
            continue
        q = tim(ma, ten, lambda t: any(k in t for k in ("tourism", "historic", "amenity", "building", "natural", "man_made", "bridge", "waterway", "railway", "leisure", "place")) and t.get("highway") != "bus_stop"
                and t.get("amenity") not in ("restaurant", "cafe", "parking") and t.get("tourism") not in ("hotel", "hostel", "guest_house", "information") and "shop" not in t)
        out.append(("danh thắng", ten, ma, *(q[3:5] if q else (None, None)), f"{q[0]}/{q[1]}" if q else None))
    out.append(("Đông Hòa", "Đông Hòa", "66", 109.33, 12.985, None))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def main():
    noi, bo, thay, anh = cac_noi(), Counter(), set(), []
    dem = []
    for nhom, ten, ma, lon, lat, osm in noi:
        if lon is None:
            dem.append({"nhom": nhom, "ten": ten, "ma_tinh": ma, "anh": 0, "ghi_chu": "không tìm thấy vị trí trong OSM"})
            continue
        r = 1000 if nhom == "danh thắng" else 5000 if nhom == "Đông Hòa" else 3000
        v = [q for q in (loc(p, bo) for p in commons(lat, lon, r)) if q]
        v = sorted(v, key=lambda q: math.hypot((q["lon"] - lon) * math.cos(math.radians(lat)), q["lat"] - lat))
        p = [q for q in map(doc_panoramax, panoramax(lat, lon, r, 100)) if q]
        # Ảnh đường phố chụp liên tiếp gần như giống nhau: chọn thưa.
        p = p[:: max(1, len(p) // 4)][:4]
        them, nguoi = [], Counter()
        for q in v:
            if q["trang_goc"] not in thay and nguoi[q["tac_gia"]] < 5 and len(them) < MOI_NOI:  # mỗi tác giả tối đa 5 ảnh một nơi cho đa dạng
                nguoi[q["tac_gia"]] += 1
                them.append(q)
        them += [q for q in p if q["trang_goc"] not in thay]
        thay |= {q["trang_goc"] for q in them}
        anh += [{**q, "noi": ten} for q in them]
        dem.append({"nhom": nhom, "ten": ten, "ma_tinh": ma, "lon": round(lon, 5), "lat": round(lat, 5), "vi_tri_osm": osm, "ban_kinh_m": r, "anh": len(them), "commons_dat_loc": len(v)})
        print(ten, len(v), len(p), "->", len(them), flush=True)
    d = {"ghi_chu": "Ảnh chụp thật do cộng đồng đăng, có thể đã cũ; không phải ảnh hiện trường. Lọc theo chữ, chưa có người xem từng ảnh. Khi hiện phải ghi tác giả, giấy phép và liên kết trang gốc.",
         "ngay_lay": time.strftime("%Y-%m-%d"), "tong": len(anh), "theo_giay_phep": dict(Counter(a["giay_phep"] for a in anh)), "theo_nguon": dict(Counter(a["nguon"] for a in anh)),
         "da_bo": dict(bo), "noi": dem, "anh": anh}
    tmp = OUT / "anh-that.json.tmp"
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(OUT / "anh-that.json")
    print(len(anh), "ảnh", d["theo_giay_phep"], d["theo_nguon"], dict(bo))


def do_phu():
    """40 điểm: 10 thành phố, 10 xã đồng bằng/ven biển, 14 vùng núi, 6 ở Đông Hòa. Đếm ảnh trong 1 km (Commons, KartaView, Panoramax)."""
    import random

    com = json.loads((SRC / "stage" / "communes.json").read_text(encoding="utf-8"))
    tp = [(f"TP {t}", x, y) for n, t, m, x, y, _ in cac_noi() if n == "trung tâm tỉnh" and m in ("01", "31", "40", "46", "48", "56", "66", "79", "92", "96")]
    nui = {"04", "08", "11", "12", "14", "15", "20"}
    rng = random.Random(40)
    tam = [(f"{c['name']}, {c['province']}", (c["bbox"][0] + c["bbox"][2]) / 2, (c["bbox"][1] + c["bbox"][3]) / 2, c["province_code"], c["name"]) for c in com if c["name"].startswith("Xã")]
    xa = rng.sample([q for q in tam if q[3] in ("33", "37", "38", "42", "44", "52", "82", "86", "91", "96")], 10)
    mn = rng.sample([q for q in tam if q[3] in nui], 14)
    dh = [("Đông Hòa " + h, 109.33 + dx, 12.985 + dy) for h, dx, dy in (("tâm", 0, 0), ("bắc", 0, 0.04), ("nam", 0, -0.04), ("tây", -0.04, 0), ("đông", 0.03, 0), ("tây bắc", -0.03, 0.03))]
    out = []

    def do(q, loai):
        ten, lon, lat = q[:3]
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "list": "geosearch", "gscoord": f"{lat:.5f}|{lon:.5f}", "gsradius": 1000, "gsnamespace": 6, "gslimit": 500, "maxlag": 5})
        return {"loai": loai, "ten": ten, "lon": round(lon, 5), "lat": round(lat, 5), "commons": len(goi(u)["query"]["geosearch"]), "panoramax": len(panoramax(lat, lon, 1000, 500)), "kartaview": kartaview(lat, lon)}

    with ThreadPoolExecutor(1) as ex:
        out = list(ex.map(lambda a: do(*a), [(q, "thành phố") for q in tp] + [(q, "xã") for q in xa] + [(q, "vùng núi") for q in mn] + [(q, "Đông Hòa") for q in dh]))
    tk = {n: {k: {"diem": sum(r["loai"] == n for r in out), "co_anh": sum(r["loai"] == n and r[k] > 0 for r in out)} for k in ("commons", "panoramax", "kartaview")} for n in dict.fromkeys(r["loai"] for r in out)}
    (DEM / "do-phu.json").write_text(json.dumps({"tom_tat": tk, "mapillary": "không đo được: cần khóa", "diem": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(tk, ensure_ascii=False))


def kartaview(lat, lon):
    f = DEM / "dem" / f"kv_{lat:.5f}_{lon:.5f}.json"
    if not f.exists():
        d = urllib.parse.urlencode({"lat": lat, "lng": lon, "radius": 1000, "ipp": 1000}).encode()
        with urllib.request.urlopen(urllib.request.Request("https://api.kartaview.org/1.0/list/nearby-photos/", d, UA), timeout=60) as r:
            b = r.read()
        f.write_bytes(b)
        time.sleep(0.6)
    return len(json.loads(f.read_text(encoding="utf-8")).get("currentPageItems", []))


if __name__ == "__main__":
    DEM.mkdir(parents=True, exist_ok=True)
    do_phu() if sys.argv[1:] == ["do-phu"] else main()

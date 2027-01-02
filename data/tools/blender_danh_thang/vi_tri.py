"""Bảng vị trí danh thắng: neo vào đối tượng thật, tự kiểm rồi ghi data/reference/danh-thang.json.

python data/tools/blender_danh_thang/vi_tri.py <kairos-geo/src>

Cần các .bin đã dựng, src/danh-thang/osm/*.json (tai_nguon.py) và src/stage/provinces_ll.parquet. Không cần Blender.
Mỗi dòng NOI: id: (tên, mã tỉnh, neo, goc, nguồn chiều cao, mục ước tính). `neo` là mã OSM (tâm khung nhỏ nhất) hoặc (lon, lat, ghi chú).
`goc` là hướng la bàn của mặt trước, cách đặt xem khoi.py. dai (trục trước - sau), rong, cao đo từ tệp .bin, không gõ tay.
Kiểm: đủ 34 mã tỉnh, tâm nằm đúng tỉnh, nền mẫu phủ khít nền OSM theo KHIT. In LỖI và thoát mã 1 nếu sai.
"""

import glob
import json
import math
import struct
import sys
from pathlib import Path

import duckdb
from shapely import wkb
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tim_cau

GOC_REPO = Path(__file__).resolve().parents[3]
W = "https://vi.wikipedia.org/wiki/"
OV = "Overture buildings"
UOC = "không tìm được số công khai; ước theo ảnh"


def TIM(k):
    return (*tim_cau.dat(k)[:2], "tim cầu theo OSM way " + ", ".join(map(str, tim_cau.OSM[k][0])))


def HUONG(k):
    return round(tim_cau.dat(k)[2], 3)


NOI = {
    "lang-bac": (
        "Lăng Chủ tịch Hồ Chí Minh",
        "01",
        "w37625751",
        101,
        W + "Lăng_Chủ_tịch_Hồ_Chí_Minh: 21,6 m",
        (),
    ),
    "van-mieu": ("Khuê Văn Các, Văn Miếu - Quốc Tử Giám", "01", "w702185155", 200, UOC, ("cao",)),
    "cao-bang": ("Chùa Phật Tích Trúc Lâm Bản Giốc", "04", "w1415191977", 321, UOC, ("cao",)),
    "lung-cu": (
        "Cột cờ Lũng Cú",
        "08",
        "w504649258",
        186,
        W + "Cột_cờ_Lũng_Cú: trên 30 m, cán cờ 9 m; chia phần thân theo ảnh",
        ("cao", "goc"),
    ),
    "dien-bien": (
        "Tượng đài Chiến thắng Điện Biên Phủ",
        "11",
        "w1333769529",
        279,
        W + "Tượng_đài_Chiến_thắng_Điện_Biên_Phủ: tượng 12,6 m, bệ 3,6 m",
        (),
    ),
    "lai-chau": (
        "Trung tâm Hội nghị Văn hóa tỉnh Lai Châu",
        "12",
        "w571557101",
        125,
        "OSM ghi 4 tầng; chiều cao, mặt đứng và mái là minh họa",
        ("cao",),
    ),
    "pa-uon": (
        "Cầu Pá Uôn",
        "14",
        "w470512232",
        96.2,
        W + "Cầu_Pá_Uôn: dài 918 m, rộng 9 m; độ cao mặt cầu trên mặt hồ là ước tính, đổi theo mực nước",
        ("cao",),
    ),
    "sa-pa": ("Nhà thờ Sa Pa", "15", "w1379648108", 311, UOC, ("cao",)),
    "thai-nguyen": ("Bảo tàng Văn hóa các dân tộc Việt Nam", "19", "w888793509", 182, UOC, ("cao",)),
    "lang-son": ("Ga Lạng Sơn", "20", "w1207689406", 243, "mặt đứng và chiều cao là minh họa", ("cao",)),
    "ha-long": (
        "Vịnh Hạ Long: Hòn Gà Chọi và cụm đảo lân cận",
        "22",
        (107.018, 20.899, "đường bờ từng đảo theo OSM natural=coastline, xem dao_ha_long.json"),
        180,
        "Copernicus DEM GLO-30: đảo cao nhất 59 m; Hòn Gà Chọi hơn 10 m theo "
        + W
        + "Vịnh_Hạ_Long; các đảo khác ước theo cỡ đảo",
        ("cao",),
    ),
    "chua-dau": (
        "Chùa Dâu",
        "24",
        (106.042505, 21.035561, OV + " 74a78736, abdead92, e989c10b"),
        269,
        W + "Chùa_Dâu: tháp Hòa Phong khoảng 17 m",
        (),
    ),
    "den-hung": ("Đền Thượng, Đền Hùng", "25", "w1504768247", 180, UOC, ("cao",)),
    "hai-phong": ("Nhà hát lớn Hải Phòng", "31", "w242055606", 180, UOC, ("cao",)),
    "chua-keo": (
        "Gác chuông chùa Keo",
        "33",
        (106.297128, 20.361338, OV + " a160f499: khối vuông cuối trục chùa, suy ra là gác chuông"),
        166,
        W + "Chùa_Keo_(Thái_Bình): khoảng 11 m",
        ("vi_tri",),
    ),
    "bai-dinh": (
        "Bảo tháp chùa Bái Đính",
        "37",
        "w474584441",
        116,
        W + "Chùa_Bái_Đính: 13 tầng, 100 m; thẻ height của OSM lại ghi 50",
        ("cao",),
    ),
    "thanh-nha-ho": (
        "Cổng Nam Thành Nhà Hồ",
        "38",
        "w641694093",
        149,
        W + "Thành_nhà_Hồ: cổng 33,8 x 15,17 x 9,5 m",
        (),
    ),
    "nghe-an": (
        "Tượng đài Chủ tịch Hồ Chí Minh, Vinh",
        "40",
        "n4628808389",
        237,
        "18 m là số chưa xác nhận: không tìm được nguồn ghi chiều cao",
        ("cao", "goc", "dai", "rong"),
    ),
    "dong-loc": (
        "Tháp chuông Đồng Lộc",
        "42",
        "w1056630240",
        137,
        "37 m là số chưa xác nhận, không có trong trang đã tải",
        ("cao", "goc"),
    ),
    "hien-luong": (
        "Cầu Hiền Lương",
        "44",
        "w87429694",
        53.7,
        W + "Cầu_Hiền_Lương: 7 nhịp, dài 178 m, rộng 4 m; độ cao mặt cầu ước tính",
        ("cao",),
    ),
    "ngo-mon": (
        "Ngọ Môn, Hoàng thành Huế",
        "46",
        "w172657562",
        143.5,
        "chiều cao lầu ước theo ảnh",
        ("cao",),
    ),
    "cau-rong": (
        "Cầu Rồng",
        "48",
        "w694831926",
        178.1,
        "cách chia nhịp (nhịp chính 200 m) chưa xác nhận; độ cao vòm và mặt cầu ước theo ảnh",
        ("cao", "vi_tri"),
    ),
    "chua-cau": (
        "Chùa Cầu, Hội An",
        "48",
        "w631074476",
        5,
        W + "Chùa_Cầu: dài khoảng 18 m; chiều cao ước theo ảnh",
        ("cao",),
    ),
    "my-son": ("Thánh địa Mỹ Sơn, nhóm B, C, D", "48", "w627379348", 110, UOC, ("cao",)),
    "kon-tum": (
        "Nhà thờ gỗ Kon Tum",
        "51",
        "w464462559",
        356,
        "mặt tiền 24 m là số chưa xác nhận, không có trong trang đã tải",
        ("cao",),
    ),
    "thap-doi": (
        "Tháp Đôi, Quy Nhơn",
        "52",
        (109.2110385, 13.7862665, OV + " b4e3334b, 768c8463"),
        91,
        UOC,
        ("cao", "goc"),
    ),
    "po-nagar": (
        "Tháp Bà Po Nagar",
        "56",
        "w196896047",
        90,
        W + "Tháp_Po_Nagar: khoảng 23 m; các tháp nhỏ ước theo ảnh",
        (),
    ),
    "thap-nhan": (
        "Tháp Nhạn, Tuy Hòa",
        "66",
        "w1228824726",
        91,
        W + "Tháp_Nhạn: khoảng 23,5 m, cạnh chân 10 m",
        (),
    ),
    "ga-da-lat": (
        "Ga Đà Lạt",
        "68",
        (108.454426, 11.941575, OV + " 53885715"),
        237,
        W + "Ga_Đà_Lạt: 66,5 x 11,4 x 11 m, chưa kể cột trên chóp",
        (),
    ),
    "dong-nai": ("Văn miếu Trấn Biên", "75", "w984292069", 175, UOC, ("cao",)),
    "duc-ba": (
        "Nhà thờ Đức Bà Sài Gòn",
        "79",
        "w801950766",
        134,
        W + "Nhà_thờ_chính_tòa_Đức_Bà_Sài_Gòn: tháp 57,6 m, thánh giá 3,5 m",
        (),
    ),
    "landmark-81": (
        "Landmark 81",
        "79",
        "w622296615",
        141,
        W + "The_Landmark_81 và thẻ height của OSM: 461,2 m; cao từng ống ước theo ảnh",
        (),
    ),
    "toa-thanh": (
        "Tòa Thánh Tây Ninh",
        "80",
        "w1410833383",
        272,
        "hai lầu 36 m theo mia.vn; " + W + "Tòa_Thánh_Tây_Ninh ghi 27 m, các nguồn không thống nhất",
        ("cao",),
    ),
    "dong-thap": ("Chùa Vĩnh Tràng", "82", "w695981299", 184, UOC, ("cao",)),
    "vinh-long": (
        "Chùa Âng",
        "86",
        ("w288574348", "chỉ có ranh khuôn viên, chính điện đặt ở tâm"),
        80,
        UOC,
        ("cao", "vi_tri"),
    ),
    "mieu-ba": (
        "Miếu Bà Chúa Xứ Núi Sam",
        "91",
        "w1159104301",
        27,
        "hướng suy từ địa hình: miếu quay lưng vào núi; chiều cao ước theo ảnh",
        ("cao", "goc"),
    ),
    "cau-can-tho": (
        "Cầu Cần Thơ",
        "92",
        "w908825458",
        140.9,
        W + "Cầu_Cần_Thơ: trụ tháp 175,3 m, nhịp chính 550 m; chỗ chia cầu dẫn hai bờ ước tính",
        ("vi_tri",),
    ),
    "mui-ca-mau": ("Mốc tọa độ quốc gia GPS 0001, Mũi Cà Mau", "96", "w1031726653", 102, UOC, ("cao", "goc")),
    "cot-co-ca-mau": (
        "Cột cờ Hà Nội tại Mũi Cà Mau",
        "96",
        "w1228650506",
        188,
        "phần xây 41 m theo báo chí (có báo ghi 45 m); cao trong bảng gồm cả cán cờ, ước theo ảnh",
        ("cao",),
    ),
    "den-ngoc-son": (
        "Đền Ngọc Sơn và cầu Thê Húc",
        "01",
        (105.8523435, 21.0307123, "bờ đảo, nền đền và cầu theo OSM way 178995262, 178995271, 9566542"),
        180,
        "OSM ghi đền cao 12 m; cầu 15 nhịp, 16 đôi cột: https://en.wikipedia.org/wiki/Thê_Húc_Bridge; mặt đứng và độ vồng ước theo ảnh",
        ("cao",),
    ),
    "phat-linh-ung": (
        "Tượng Phật Quan Âm, chùa Linh Ứng Sơn Trà",
        "48",
        (108.277017, 16.099686, "tâm nền tượng, OSM way 420947244"),
        205,
        W + "Chùa_Linh_Ứng: 67 m; tòa sen 35 m theo báo chí; hướng mặt suy từ hướng ra biển",
        ("goc",),
    ),
    "cau-thuan-phuoc": (
        "Cầu Thuận Phước",
        "48",
        TIM("cau-thuan-phuoc"),
        HUONG("cau-thuan-phuoc"),
        W + "Cầu_Thuận_Phước: dài 1.856 m, rộng 18 m, cao 92 m, tĩnh không 27 m, phần treo 655 m; nhịp giữa 405 m: https://en.wikipedia.org/wiki/Thuận_Phước_Bridge",
        ("vi_tri",),
    ),
    "cau-bai-chay": (
        "Cầu Bãi Cháy",
        "22",
        TIM("cau-bai-chay"),
        HUONG("cau-bai-chay"),
        W + "Cầu_Bãi_Cháy: dài 903 m, rộng 25,3 m, nhịp chính 435 m, tĩnh không 50 m; tháp 90 m trên mặt cầu: https://structurae.net/en/structures/bai-chay-bridge; các nhịp biên ước tính",
        ("vi_tri",),
    ),
    "cau-thi-nai": (
        "Cầu Thị Nại",
        "52",
        TIM("cau-thi-nai"),
        HUONG("cau-thi-nai"),
        W + "Cầu_Thị_Nại: phần chính 2.477,3 m, rộng 14,5 m, 54 nhịp, nhịp lớn 120 m; độ cao mặt cầu và chỗ đặt nhịp lớn ước tính",
        ("cao", "vi_tri"),
    ),
    "cau-bach-dang": (
        "Cầu Bạch Đằng",
        "22",
        TIM("cau-bach-dang"),
        HUONG("cau-bach-dang"),
        "tháp giữa 99,74 m, hai tháp biên 94,5 m, tĩnh không 48,8 m theo báo chí; vị trí ba tháp theo OSM node 12743808914, 12743808918, 12743808919",
        (),
    ),
    "cau-ham-rong": (
        "Cầu Hàm Rồng",
        "38",
        TIM("cau-ham-rong"),
        HUONG("cau-ham-rong"),
        "rộng khoảng 17 m, trụ giữa bê tông, hai nhịp dàn thép: https://www.vietnamtourism.com/vi/cau-ham-rong-thanh-hoa-lich-su-cach-tham-quan-va-nhung-diem; chiều cao dàn và mặt cầu ước theo ảnh",
        ("cao",),
    ),
}
# Cầu và đảo: z = 0 là mặt nước, không phải mặt đất.
NUOC = {"ha-long", "cau-rong", "cau-can-tho", "hien-luong", "pa-uon", "chua-cau", "den-ngoc-son", "cau-thuan-phuoc", "cau-bai-chay", "cau-thi-nai", "cau-bach-dang", "cau-ham-rong"}
# Nền OSM dùng để kiểm độ khít: các khối phải được mẫu phủ (tỉ lệ diện tích OSM nằm trong bao lồi từng khối mẫu).
KHIT = {
    "dong-nai": ("w984292070", "w984292069", "w984292071", "w984292072", "w984292068", "w984292073"),
    "cao-bang": ("w1415191977", "w1415191976", "w1415191974"),
    "po-nagar": ("w196896047", "w196896048", "w196896049", "w196896050"),
    "my-son": ("w627379348", "w1360680182", "w198804453", "w198804455"),
}
KHIT |= {
    k: (n[2],)
    for k, n in NOI.items()
    if k not in KHIT
    and k not in NUOC
    and isinstance(n[2], str)
    and n[2][0] == "w"
    and k not in ("thap-nhan", "mui-ca-mau", "dong-loc")
}


def doc(path):
    """Bản gần: đỉnh (m) và tam giác; kèm số tam giác bản xa."""
    raw, at, out = path.read_bytes(), 0, []
    for _ in range(2):
        nv, ni, buoc, _z = struct.unpack_from("<IIfI", raw, at)
        v = [
            tuple(c * buoc for c in p[:3])
            for p in struct.iter_unpack("<8h", raw[at + 16 : at + 16 + nv * 16])
        ]
        i = struct.unpack_from(f"<{ni}H", raw, at + 16 + nv * 16)
        out.append((v, list(zip(i[::3], i[1::3], i[2::3], strict=True))))
        at += (16 + nv * 16 + ni * 2 + 3) // 4 * 4
    return out[0], len(out[1][1])


class Dat:
    """Đổi giữa trục mẫu (m) và kinh vĩ độ."""

    def __init__(self, lon, lat, goc):
        self.lon, self.lat, g = lon, lat, math.radians(goc)
        self.kx, self.ky = (
            111320 * math.cos(math.radians(lat)),
            110574 + 1120 * math.sin(math.radians(lat)) ** 2,
        )
        self.c, self.s = math.cos(g), math.sin(g)

    def ra(self, x, y):
        return self.lon + (-x * self.c - y * self.s) / self.kx, self.lat + (x * self.s - y * self.c) / self.ky

    def vao(self, lon, lat):
        e, n = (lon - self.lon) * self.kx, (lat - self.lat) * self.ky
        return -e * self.c + n * self.s, -e * self.s - n * self.c


def tam_khung(diem):
    lon, lat = diem[0]
    d = Dat(lon, lat, 180)
    c = MultiPoint([d.vao(*p) for p in diem]).minimum_rotated_rectangle.centroid
    return d.ra(c.x, c.y)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    src, loi, ra = Path(sys.argv[1]), [], []
    osm = {}
    for f in glob.glob(str(src / "danh-thang/osm/*.json")):
        for e in json.loads(Path(f).read_text(encoding="utf-8"))["elements"]:
            osm[e["type"][0] + str(e["id"])] = (
                [(p["lon"], p["lat"]) for p in e["geometry"]] if "geometry" in e else [(e["lon"], e["lat"])]
            )
    db = duckdb.connect()
    db.execute("load spatial")
    tinh = {
        m: (t, wkb.loads(bytes(g)))
        for m, t, g in db.execute(
            f"select code, name, st_aswkb(geometry) from '{(src / 'stage/provinces_ll.parquet').as_posix()}'"
        ).fetchall()
    }
    for k, (ten, ma, neo, goc, n_cao, uoc) in NOI.items():
        ghi = None
        if isinstance(neo, tuple) and len(neo) == 3:
            lon, lat, ghi = neo
        else:
            neo, ghi = neo if isinstance(neo, tuple) else (neo, None)
            lon, lat = tam_khung(osm[neo])
            loai = {"w": "way", "n": "node"}[neo[0]]
            ghi = f"https://www.openstreetmap.org/{loai}/{neo[1:]}" + (f" ({ghi})" if ghi else "")
        f = GOC_REPO / f"web/public/geo3d/danh-thang/{k}.bin"
        (v, tri), xa = doc(f)
        d = Dat(lon, lat, goc)
        lo, hi = [[g(p[a] for p in v) for a in range(3)] for g in (min, max)]
        # Chỉ phần cao hơn 1,5 m mới thay nhà; nền sân thấp thì không.
        manh = [Polygon([v[i][:2] for i in t]) for t in tri if max(v[i][2] for i in t) > 1.5]
        khoi = unary_union([m.buffer(0.4, join_style=2) for m in manh if m.area > 0.02])
        khoi = [g for g in getattr(khoi, "geoms", [khoi]) if g.area > 6]
        khoi = unary_union([Polygon(g.exterior) for g in khoi]).simplify(0.4)
        khoi = list(getattr(khoi, "geoms", [khoi]))
        phu = unary_union(khoi)
        for w in KHIT.get(k, ()):
            nen = Polygon([d.vao(*p) for p in osm[w]]).buffer(0)
            ti = nen.intersection(phu).area / nen.area
            tran = phu.difference(nen.buffer(3)).area / nen.area if len(KHIT[k]) == 1 else 0
            print(f"  {k:14} {w:12} mẫu phủ {ti:4.0%} nền OSM, tràn quá 3 m {tran:4.0%}")
            if ti < 0.8:
                loi.append(f"{k}: mẫu chỉ phủ {ti:.0%} nền {w}")
        # Cầu qua sông ranh giới và đảo ngoài khơi: đòi mẫu chạm tỉnh, vì đa giác tỉnh có thể dừng giữa sông hoặc ở bờ.
        bao = (
            MultiPoint([d.ra(x, y) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]).convex_hull
            if k in NUOC
            else Point(lon, lat)
        )
        cach = tinh[ma][1].distance(bao) * 111
        if cach > 0:
            print(f"  {k}: cách đa giác {tinh[ma][0]} {cach:.1f} km")
        if cach > (5 if k == "ha-long" else 0):
            loi.append(f"{k}: nằm ngoài {tinh[ma][0]}")
        thay = (
            []
            if k in NUOC and k != "den-ngoc-son"
            else [
                [
                    [round(c, 7) for c in d.ra(*p)]
                    for p in g.buffer(0.6, join_style=2).simplify(1.0).exterior.coords
                ]
                for g in khoi
            ]
        )
        ra.append(
            {
                "id": k,
                "ten": ten,
                "tinh": tinh[ma][0],
                "ma_tinh": ma,
                "lon": round(lon, 7),
                "lat": round(lat, 7),
                "goc": goc,
            }
            | {
                "dai": round(hi[1] - lo[1], 1),
                "rong": round(hi[0] - lo[0], 1),
                "cao": round(hi[2], 1),
                "mat_0": "nuoc" if k in NUOC else "dat",
            }
            | {
                "uoc_tinh": bool(uoc),
                "muc_uoc_tinh": list(uoc),
                "nguon": [f"vị trí, nền: {ghi}", f"cao: {n_cao}"],
            }
            | {
                "file": f"/geo3d/danh-thang/{k}.bin",
                "tam_giac": len(tri),
                "tam_giac_xa": xa,
                "thay_nha": thay,
            }
        )
    thieu = set(tinh) - {r["ma_tinh"] for r in ra}
    if thieu or len(tinh) != 34:
        loi.append(f"thiếu tỉnh {sorted(thieu)}, bảng tỉnh có {len(tinh)}")
    if loi:
        print("\n".join("LỖI " + e for e in loi))
        return 1
    out = GOC_REPO / "data/reference/danh-thang.json"
    dau = {
        "mo_ta": "Danh thắng 3D. dai, rong, cao là cỡ mẫu trong tệp .bin (m), dai theo trục trước - sau; goc là hướng la bàn mặt trước; mat_0 cho biết z = 0 là mặt đất hay mặt nước. Khuôn tệp: data/tools/blender_danh_thang/khoi.py. Chi tiết mặt đứng dựng theo ảnh, là minh họa.",
        "nguon_chung": [
            "© OpenStreetMap contributors, ODbL 1.0 (trích xuất vietnam.osm.pbf)",
            "Overture Maps buildings, ODbL 1.0",
            "Wikipedia tiếng Việt, CC BY-SA 4.0 (chỉ lấy số đo), xem 2026-12-23",
        ],
    }
    text = (
        json.dumps(dau, ensure_ascii=False, indent=1)[:-2]
        + ',\n "noi": [\n'
        + ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in ra)
        + "\n ]\n}\n"
    )
    json.loads(text)
    out.with_suffix(".tmp").write_text(text, encoding="utf-8", newline="\n")
    out.with_suffix(".tmp").replace(out)
    print(f"ĐẠT {len(ra)} nơi, {len(tinh)} tỉnh, {out.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

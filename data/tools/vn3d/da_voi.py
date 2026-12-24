"""Vùng núi đá vôi được làm dốc vách -> src/da-voi/vung.parquet.

  python da_voi.py        ghép ranh giới (khoảng nửa phút), in diện tích từng vùng

Chỉ nhận nơi có nguồn công khai xác nhận là đá vôi; vùng khác giữ nguyên số đo. Khu bảo tồn, vườn quốc gia, di sản: lấy trọn ranh giới OSM.
Huyện thuộc công viên địa chất: chỉ lấy phần WOKAM ghi là đá cacbonat liên tục. Không dùng WOKAM một mình: bản đồ thế giới này quá thô, ở nước ta nó gọi cả Sơn Trà
và vùng bazan là đá vôi. WOKAM: https://www.whymap.org, nguồn "WHYMAP WOKAM © BGR & UNESCO", doi 10.25928/b2.21_sfkq-r406, tải 24/12/2026.
"""
import duckdb
import geopandas as gpd
import shapely
from common import SRC

OUT = SRC / "da-voi" / "vung.parquet"
WOKAM = SRC / "da-voi/wokam/goi/WHYMAP_WOKAM/shp/whymap_karst__v1_poly.shp"
DONG_VAN = "https://en.wikipedia.org/wiki/Dong_Van_Karst_Plateau_Geopark"
CAO_BANG = "https://vi.wikipedia.org/wiki/Công_viên_địa_chất_Non_nước_Cao_Bằng"
# loại, mã OSM, tên, nguồn xác nhận là đá vôi
ZONES = [
    ("way", 1362978856, "Quần thể danh thắng Tràng An", "https://whc.unesco.org/en/list/1438"),
    ("relation", 19465352, "Vịnh Hạ Long - Quần đảo Cát Bà", "https://whc.unesco.org/en/list/672"),
    ("relation", 7039289, "Vườn quốc gia Phong Nha - Kẻ Bàng", "https://whc.unesco.org/en/list/951"),
    ("relation", 7110785, "Vườn quốc gia Ba Bể", "https://whc.unesco.org/en/tentativelists/5944/"),
    ("relation", 15882261, "Vườn quốc gia Cúc Phương", "https://en.wikipedia.org/wiki/C%C3%BAc_Ph%C6%B0%C6%A1ng_National_Park"),
    ("relation", 13552106, "Khu bảo tồn đất ngập nước Vân Long", "https://rsis.ramsar.org/ris/2360"),
    ("relation", 15979700, "Vườn quốc gia Cát Bà", "https://en.wikipedia.org/wiki/C%C3%A1t_B%C3%A0_Island"),
]
# Huyện cũ trong công viên địa chất; Cát Hải để lấy phần đảo Cát Bà ngoài vườn quốc gia.
PARTS = [
    ("relation", 7099308, "Đồng Văn", DONG_VAN),
    ("relation", 7099320, "Mèo Vạc", DONG_VAN),
    ("relation", 7099302, "Yên Minh", DONG_VAN),
    ("relation", 7099241, "Quản Bạ", DONG_VAN),
    ("relation", 7102797, "Trùng Khánh", CAO_BANG),
    ("relation", 20354976, "Trà Lĩnh", CAO_BANG),
    ("relation", 7103193, "Hạ Lang", CAO_BANG),
    ("relation", 7103106, "Quảng Hòa", CAO_BANG),
    ("relation", 7102525, "Hà Quảng", CAO_BANG),
    ("relation", 3185925, "Cát Hải", "https://en.wikipedia.org/wiki/C%C3%A1t_B%C3%A0_Island"),
    ("relation", 17369040, "Khu bảo tồn thiên nhiên Pù Luông", "WOKAM"),
]


def main():
    c = duckdb.connect()
    c.execute("install spatial; load spatial; set memory_limit='1200MB'; set threads=4")
    osm = SRC / "osm"
    rels = ",".join(str(i) for k, i, *_ in ZONES + PARTS if k == "relation")
    members = {}
    for i, refs, roles, types in c.execute(f"select id, refs, ref_roles, ref_types from '{(osm / 'rels.parquet').as_posix()}' where id in ({rels})").fetchall():
        members[i] = [(r, role) for r, role, t in zip(refs, roles, types, strict=True) if str(t) == "way"]
    ways = {i for k, i, *_ in ZONES if k == "way"} | {r for m in members.values() for r, _ in m}
    # Đường viền phần lớn không có thẻ nên phải đọc thẳng từ tệp gốc.
    lines = dict(c.execute(f"select id, refs from ST_ReadOSM('{(osm / 'vietnam.osm.pbf').as_posix()}') where kind='way' and id in ({','.join(map(str, ways))})").fetchall())
    ids = sorted({n for v in lines.values() for n in v})
    c.execute("create temp table want as select unnest(?::bigint[]) id", [ids])
    at = {i: (x, y) for i, x, y in c.execute(f"select n.id, n.lon, n.lat from '{(osm / 'nodes.parquet').as_posix()}' n join want using (id)").fetchall()}

    def area(refs):
        got = [shapely.LineString([at[n] for n in lines[r] if n in at]) for r in refs if r in lines]
        return shapely.union_all(list(shapely.get_parts(shapely.polygonize([shapely.unary_union(got)])))) if got else shapely.Polygon()

    rock = gpd.read_file(WOKAM, bbox=(102, 8, 110, 24))
    rock = shapely.make_valid(rock[rock.rock_type == 1].geometry.union_all())
    rows = []
    for kind, i, name, source in ZONES + PARTS:
        m = members.get(i, [(i, "outer")]) if kind == "relation" else [(i, "outer")]
        lost = [r for r, _ in m if r not in lines]
        g = area([r for r, role in m if role != "inner"])
        hole = area([r for r, role in m if role == "inner"])
        g = shapely.make_valid(g.difference(hole))
        share = g.intersection(rock).area / g.area
        if (kind, i, name, source) in PARTS:
            g = g.intersection(rock)
        rows.append({"osm": f"{kind}/{i}", "ten": name, "nguon": source, "geometry": g})
        print(f"{name}: thiếu {len(lost)}/{len(m)} đoạn viền, WOKAM ghi đá vôi {share:.0%}", flush=True)
    f = gpd.GeoDataFrame(rows, crs=4326)
    print((f.to_crs(32648).area / 1e6).round(0).tolist(), "km²")
    f.to_parquet(OUT)


if __name__ == "__main__":
    main()

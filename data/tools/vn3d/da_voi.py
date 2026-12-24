"""Vùng núi đá vôi được làm dốc vách -> src/da-voi/vung-2.parquet.

  python da_voi.py        ghép ranh giới (khoảng một phút), in diện tích từng vùng

Chỉ nhận nơi có nguồn công khai xác nhận là đá vôi; vùng khác giữ nguyên số đo. Khu di sản, vườn quốc gia: lấy trọn ranh giới OSM.
Huyện và khu bảo tồn chỉ có một phần đá vôi: trong ranh giới OSM, chỉ lấy chỗ số đo 30 m có hố trũng kín (nước không có lối thoát trên mặt), dấu hiệu riêng của
địa hình đá vôi. Đo ở 8 nơi đá vôi: hố sâu trên 5 m chiếm 4,6-21,8% diện tích; ở 8 vùng núi khác (Fansipan, Bà Nà, Ngọc Linh...): 0-0,6%.
"""
import heapq

import duckdb
import geopandas as gpd
import numpy as np
import shapely
from common import SRC
from rasterio.features import shapes
from rasterio.transform import Affine
from scipy.ndimage import uniform_filter
from terrain import grid

OUT = SRC / "da-voi" / "vung-2.parquet"
DONG_VAN = "https://en.wikipedia.org/wiki/Dong_Van_Karst_Plateau_Geopark"
CAO_BANG = "https://vi.wikipedia.org/wiki/Công_viên_địa_chất_Non_nước_Cao_Bằng"
PIT_M, PIT_SHARE, WINDOW = 5, 0.02, 133  # hố sâu hơn 5 m chiếm trên 2% diện tích trong ô 4 km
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
    ("relation", 17369040, "Khu bảo tồn thiên nhiên Pù Luông", "https://vi.wikipedia.org/wiki/Khu_bảo_tồn_thiên_nhiên_Pù_Luông"),
]


def fill(z):
    """Mực nước đầy từng hố kín (Priority-Flood từ mép vào)."""
    h, w = z.shape
    out, done = z.tolist(), np.zeros((h, w), bool)
    done[[0, -1]] = done[:, [0, -1]] = True
    q = [(out[i][j], i, j) for i, j in np.argwhere(done).tolist()]
    heapq.heapify(q)
    done = done.tolist()
    while q:
        v, i, j = heapq.heappop(q)
        for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
            if 0 <= a < h and 0 <= b < w and not done[a][b]:
                done[a][b] = True
                out[a][b] = max(out[a][b], v)
                heapq.heappush(q, (out[a][b], a, b))
    return np.array(out, "f4")


def pitted(g):
    """Phần của `g` nằm trong địa hình có hố trũng kín."""
    w, s, e, n = g.bounds
    rows = np.arange(int((90 - n) * 3600) - WINDOW, int((90 - s) * 3600) + WINDOW)
    cols = np.arange(int(w * 3600) - WINDOW, int(e * 3600) + WINDOW)
    z = grid(rows, cols)
    share = uniform_filter((fill(z) - z > PIT_M).astype("f4"), WINDOW)
    at = Affine(1 / 3600, 0, (cols[0] - 0.5) / 3600, 0, -1 / 3600, 90 - (rows[0] - 0.5) / 3600)
    hit = [shapely.geometry.shape(p) for p, v in shapes((share > PIT_SHARE).astype("u1"), transform=at) if v]
    return shapely.make_valid(g.intersection(shapely.union_all(hit)))


def main():
    c = duckdb.connect()
    c.execute("install spatial; load spatial; set memory_limit='350MB'; set threads=2")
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

    rows = []
    for kind, i, name, source in ZONES + PARTS:
        m = members.get(i, [(i, "outer")]) if kind == "relation" else [(i, "outer")]
        lost = [r for r, _ in m if r not in lines]
        g = area([r for r, role in m if role != "inner"])
        hole = area([r for r, role in m if role == "inner"])
        g = shapely.make_valid(g.difference(hole))
        whole = g.area
        if (kind, i, name, source) in PARTS:
            g = pitted(g)
        rows.append({"osm": f"{kind}/{i}", "ten": name, "nguon": source, "geometry": g})
        print(f"{name}: thiếu {len(lost)}/{len(m)} đoạn viền, lấy {g.area / whole:.0%} ranh giới", flush=True)
    f = gpd.GeoDataFrame(rows, crs=4326)
    print((f.to_crs(32648).area / 1e6).round(0).tolist(), "km²")
    f.to_parquet(OUT)


if __name__ == "__main__":
    main()

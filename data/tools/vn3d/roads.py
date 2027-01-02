"""Đường: src/segments -> src/stage/roads.parquet (cắt đoạn cầu, hầm theo road_flags) -> roads-2.pmtiles z5-z14.

  python roads.py stage | nuoc | tiles [vùng] [thư mục ra]
Thuộc tính lớp roads: class (cấp Overture), name, bridge, tunnel. Giữ đường trong Việt Nam và khoảng 2 km ngoài biên.
Bỏ đường đang thi công, bỏ hoang và đường mang tên dự án, quy hoạch: bản đồ cứu hộ chỉ vẽ đường đi được.
Bước `nuoc` soát đường nằm trên sông hồ mà nguồn không ghi là cầu, luật ở `verdict`.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
from common import HALF, OUT, SRC, merc, region_box, vn_tiles
from mvt import build, connect

S = SRC / "stage"
MINZ = {"motorway": 5, "trunk": 5, "primary": 7, "secondary": 9, "tertiary": 10, "unclassified": 12, "residential": 12, "living_street": 13,
        "service": 13, "track": 13, "unknown": 13, "pedestrian": 14, "path": 14, "footway": 14, "cycleway": 14, "steps": 14, "bridleway": 14}


GONE = {"is_under_construction", "is_abandoned"}
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary"}
STEP_M = 5
ISLES = 110.5  # kinh độ: phía đông là Hoàng Sa, Trường Sa, hình nước của nguồn phủ cả phần đất bồi nên không soát
"""Hai quãng ướt cách nhau dưới mức này là một; cầu dài thêm BANK_M mỗi đầu để gác lên bờ."""
GAP_M, BANK_M = 15, 4


def cuts(flags):
    """road_flags -> [(đầu, cuối, cầu, hầm)] của những phần đi được; phần đang thi công hay bỏ hoang không có mặt."""
    span = []
    for f in flags or []:
        v, b = f["values"] or [], f["between"] or [0.0, 1.0]
        if GONE.intersection(v) or "is_bridge" in v or "is_tunnel" in v:
            span.append((b[0], b[1], "is_bridge" in v, "is_tunnel" in v, bool(GONE.intersection(v))))
    at = sorted({0.0, 1.0, *(p for s in span for p in s[:2])})
    has = lambda k, a, b: any(s[k] and s[0] <= a and s[1] >= b for s in span)
    return [(a, b, has(2, a, b), has(3, a, b)) for a, b in itertools.pairwise(at) if b - a > 1e-9 and not has(4, a, b)]


def verdict(cls, water, wet, depth, through):
    """Một quãng đường nằm trên nước, nguồn không ghi cầu -> "cau" | "bo" | "giu".
    wet: dài bao nhiêu mét; depth: chỗ xa bờ nhất (m); through: hai đầu quãng đều lên bờ."""
    sea, flow = water in ("ocean", "lagoon", "bay"), water in ("river", "canal", "stream", "tidal_channel")
    if wet < 8:
        return "giu"
    if depth < 12:  # lạch hẹp thì có cầu nhỏ; còn lại là đường ven bờ, hình nước vẽ lấn sang
        return "cau" if flow and through and wet < 60 else "giu"
    if cls == "unknown":  # tuyến phà, đê chắn sóng: không phải đường đi được
        return "bo"
    if cls in MAJOR or sea:
        return "cau"
    if not through:
        return "bo"
    return "cau" if depth < (40 if flow else 60) else "bo"


def stage():
    z = 12
    size = 2 * HALF / 2**z
    t = vn_tiles(z, 2000)[0]
    c = connect()
    c.register("vn", {"tx": t[:, 0].astype("i4"), "ty": t[:, 1].astype("i4")})
    mz = "case class " + " ".join(f"when '{k}' then {v}" for k, v in MINZ.items()) + " else 14 end"
    c.create_function("cuts", lambda f: [{"a": a, "b": b, "br": br, "tu": tu} for a, b, br, tu in cuts(f)],
                      ['STRUCT("values" VARCHAR[], "between" DOUBLE[])[]'], "STRUCT(a DOUBLE, b DOUBLE, br BOOLEAN, tu BOOLEAN)[]")
    # Tên chữ Hán (đường ở Hoàng Sa, vùng giáp biên) bỏ, không hiển thị.
    c.execute(f"""create table r as select id, class, case when regexp_matches(name,'[\\x{{3400}}-\\x{{9FFF}}]') then null else name end as name, road_flags,
        ST_Transform(geometry,'OGC:CRS84','EPSG:3857',true) g from read_parquet('{(SRC / "segments" / "part-*.parquet").as_posix()}') s
        where subtype='road' and not regexp_matches(lower(coalesce(name,'')),'dự án|quy hoạch') and exists (select 1 from vn where tx=floor(((x0+x1)/2+180)/360*{2**z})::int
          and ty=floor(({HALF}-6378137*ln(tan(pi()/4+radians((y0+y1)/2)/2)))/{size})::int)""")
    c.execute(f"""copy (with f as (select *, len(list_filter(coalesce(road_flags,[]), lambda x: list_has_any(x.values,['is_bridge','is_tunnel','is_under_construction','is_abandoned'])))>0 h from r)
        select id,class,name,false as bridge,false as tunnel,{mz} minz,g as geometry from f where not h
        union all select id,class,name,u.br,u.tu,{mz},ST_LineSubstring(g,u.a,u.b) from (select *,unnest(cuts(road_flags)) u from f where h)
        ) to '{(S / "roads.parquet").as_posix()}'""")
    print(c.execute(f"""select count(distinct id),count(*),count(*) filter (bridge),count(*) filter (tunnel),count(name),
        (sum(ST_Length(geometry)*cos(radians(16)))/1000)::int from '{(S / "roads.parquet").as_posix()}'""").fetchone(), "(đường, đoạn, cầu, hầm, có tên, km xấp xỉ)")


def nuoc():
    """Đường trên nước: nước là bên hỏi, đường nằm trong cây tìm kiếm; lấy điểm dọc đường 5 m một rồi hỏi có trong nước không."""
    import pyarrow as pa
    import shapely

    c, src = connect(), S / "roads.parquet"
    wkb = lambda a: shapely.from_wkb([bytes(x) for x in a])
    w = c.execute(f"""select coalesce(class,'') k, ST_AsWKB(geometry) g from '{(S / "water.parquet").as_posix()}' where ST_Area(geometry)>1500
        and coalesce(class,'') not in ('fishpond','salt_pond','swimming_pool','wastewater','fountain')""").fetchnumpy()
    water, kind = wkb(w["g"]), w["k"]
    shapely.prepare(water)
    r = c.execute(f"select file_row_number n, class k, ST_AsWKB(geometry) g from read_parquet('{src.as_posix()}', file_row_number=true) where not bridge and not tunnel").fetchnumpy()
    road = wkb(r.pop("g"))
    wi, ri = shapely.STRtree(road).query(water, predicate="intersects")
    edge = {int(i): shapely.boundary(water[i]) for i in np.unique(wi)}
    shapely.prepare(list(edge.values()))
    k, east = np.cos(np.radians(16)), merc(ISLES, 0)[0]
    out, count, order = {"n": [], "a": [], "b": [], "br": []}, {"cau": 0, "bo": 0, "giu": 0}, np.argsort(ri, kind="stable")
    for group in np.split(order, np.flatnonzero(np.diff(ri[order])) + 1):
        i = ri[group[0]]
        if shapely.get_x(shapely.get_point(road[i], 0)) > east:
            continue
        m = shapely.length(road[i]) * k
        n = max(int(np.ceil(m / STEP_M)), 2)
        p = shapely.line_interpolate_point(road[i], (np.arange(n) + 0.5) / n, normalized=True)
        depth, cls = np.zeros(n), np.full(n, "", dtype=object)
        for j in wi[group]:
            hit = np.flatnonzero(shapely.contains_xy(water[j], shapely.get_x(p), shapely.get_y(p)))
            d = shapely.distance(edge[int(j)], p[hit]) * k
            more = d > depth[hit]
            depth[hit[more]], cls[hit[more]] = d[more], kind[j]
        wet = np.flatnonzero(depth > 0)
        if not len(wet):
            continue
        keep = [(0.0, 1.0, False)]
        for run in np.split(wet, np.flatnonzero(np.diff(wet) * m / n > GAP_M) + 1):
            a, b = run[0] / n, (run[-1] + 1) / n
            v = verdict(r["k"][i], cls[run[np.argmax(depth[run])]], (b - a) * m, depth[run].max(), run[0] > 0 and run[-1] < n - 1)
            count[v] += 1
            if v == "giu":
                continue
            if v == "cau":
                a, b = max(a - BANK_M / m, 0), min(b + BANK_M / m, 1)
            x, _, _ = keep.pop()
            a = max(a, x)
            keep += [(x, a, False)] * bool(a - x > 1e-9) + [(a, b, True)] * (v == "cau") + [(b, 1.0, False)]
        if keep == [(0.0, 1.0, False)]:
            continue
        for a, b, br in keep or [(0.0, 0.0, False)]:
            for f, x in zip(out, (int(r["n"][i]), a, b, br), strict=True):
                out[f].append(x)
    c.register("sua", pa.table(out))
    new = S / "roads-moi.parquet"
    c.execute(f"""copy (with r as (select *, file_row_number n from read_parquet('{src.as_posix()}', file_row_number=true))
        select * exclude (n, file_row_number) from r where n not in (select n from sua)
        union all select r.id,r.class,r.name,sua.br,r.tunnel,r.minz,ST_LineSubstring(r.geometry,sua.a,sua.b) from r join sua using(n) where sua.b-sua.a>1e-9) to '{new.as_posix()}'""")
    c.close()
    new.replace(src)
    print(count, "(quãng trên nước: dựng cầu, bỏ, giữ)", len(set(out["n"])), "đường đã sửa")


if __name__ == "__main__":
    if sys.argv[1] in ("stage", "nuoc"):
        {"stage": stage, "nuoc": nuoc}[sys.argv[1]]()
    else:
        region = (sys.argv[2:] or ["ca-nuoc"])[0]
        build((Path(sys.argv[3]) if len(sys.argv) > 3 else OUT) / "roads-2.pmtiles", {"roads": (S / "roads.parquet", ["class", "name", "bridge", "tunnel"], False)},
              region_box(region), 5, 14, {"name": "Đường", "attribution": "Overture Maps Foundation, OpenStreetMap contributors (ODbL)"})

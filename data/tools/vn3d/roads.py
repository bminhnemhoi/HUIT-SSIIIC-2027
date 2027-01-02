"""Đường: src/segments -> src/stage/roads.parquet (cắt đoạn cầu, hầm theo road_flags) -> roads.pmtiles z5-z14.

  python roads.py stage | tiles [vùng] [thư mục ra]
Thuộc tính lớp roads: class (cấp Overture), name, bridge, tunnel. Giữ đường trong Việt Nam và khoảng 2 km ngoài biên.
"""
import itertools
import sys
from pathlib import Path

from common import HALF, OUT, SRC, region_box, vn_tiles
from mvt import build, connect

S = SRC / "stage"
MINZ = {"motorway": 5, "trunk": 5, "primary": 7, "secondary": 9, "tertiary": 10, "unclassified": 12, "residential": 12, "living_street": 13,
        "service": 13, "track": 13, "unknown": 13, "pedestrian": 14, "path": 14, "footway": 14, "cycleway": 14, "steps": 14, "bridleway": 14}


def cuts(flags):
    """road_flags -> [(đầu, cuối, cầu, hầm)] phủ kín 0..1."""
    span = []
    for f in flags or []:
        v, b = f["values"] or [], f["between"] or [0.0, 1.0]
        if "is_bridge" in v or "is_tunnel" in v:
            span.append((b[0], b[1], "is_bridge" in v, "is_tunnel" in v))
    at = sorted({0.0, 1.0, *(p for s in span for p in s[:2])})
    return [(a, b, any(s[2] and s[0] <= a and s[1] >= b for s in span), any(s[3] and s[0] <= a and s[1] >= b for s in span))
            for a, b in itertools.pairwise(at) if b - a > 1e-9]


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
        where subtype='road' and exists (select 1 from vn where tx=floor(((x0+x1)/2+180)/360*{2**z})::int
          and ty=floor(({HALF}-6378137*ln(tan(pi()/4+radians((y0+y1)/2)/2)))/{size})::int)""")
    c.execute(f"""copy (with f as (select *, len(list_filter(coalesce(road_flags,[]), lambda x: list_has_any(x.values,['is_bridge','is_tunnel'])))>0 h from r)
        select id,class,name,false as bridge,false as tunnel,{mz} minz,g as geometry from f where not h
        union all select id,class,name,u.br,u.tu,{mz},ST_LineSubstring(g,u.a,u.b) from (select *,unnest(cuts(road_flags)) u from f where h)
        ) to '{(S / "roads.parquet").as_posix()}'""")
    print(c.execute(f"""select count(distinct id),count(*),count(*) filter (bridge),count(*) filter (tunnel),count(name),
        (sum(ST_Length(geometry)*cos(radians(16)))/1000)::int from '{(S / "roads.parquet").as_posix()}'""").fetchone(), "(đường, đoạn, cầu, hầm, có tên, km xấp xỉ)")


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        stage()
    else:
        region = (sys.argv[2:] or ["ca-nuoc"])[0]
        build((Path(sys.argv[3]) if len(sys.argv) > 3 else OUT) / "roads.pmtiles", {"roads": (S / "roads.parquet", ["class", "name", "bridge", "tunnel"], False)},
              region_box(region), 5, 14, {"name": "Đường", "attribution": "Overture Maps Foundation, OpenStreetMap contributors (ODbL)"})

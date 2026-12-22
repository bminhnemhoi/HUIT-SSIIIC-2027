"""Nước: src/water -> src/stage/{water,waterway,coastline}.parquet -> water.pmtiles z5-z14.

  python water.py stage | tiles [vùng] [thư mục ra]
Lớp water: biển, sông, hồ, ao (đa giác; class, name, is_salt). Lớp waterway: tim sông, kênh, suối. Lớp coastline: bờ biển, lấy từ mép đa giác biển.
Tên biển không ghi trong ô. Tên không phải chữ La-tinh bỏ; quanh Hoàng Sa, Trường Sa chỉ giữ tên tiếng Việt có dấu. Sông hồ ngoài biên quá khoảng 2 km bỏ; biển giữ đủ khung.
"""
import sys
from pathlib import Path

import geopandas as gpd
import shapely

from common import HALF, OUT, SRC, region_box, vn_tiles
from mvt import build, connect

S = SRC / "stage"


def coastline(c):
    """Biển trong Overture cắt sẵn theo ô 1 độ: gộp lại rồi lấy mép, bỏ cạnh nằm trên khung ngoài của phần đã tải."""
    g = shapely.from_wkb([bytes(r[0]) for r in c.execute("select ST_AsWKB(geometry) from w where subtype='ocean'").fetchall()])
    cells = shapely.union_all(shapely.envelope(g))
    line = shapely.difference(shapely.boundary(shapely.union_all(g)), shapely.buffer(shapely.boundary(cells), 2e-3))
    p = shapely.get_parts(shapely.line_merge(line))
    d = gpd.GeoDataFrame({"class": "coastline", "minz": 5}, geometry=p, crs=4326, index=range(len(p))).to_crs(3857)
    d.to_parquet(S / "coastline.parquet")
    print("bờ biển", len(p), "đoạn, km", round(gpd.GeoSeries(p, crs=4326).to_crs("ESRI:54009").length.sum() / 1000))


def stage():
    t = vn_tiles(12, 2000)[0]
    c = connect()
    c.register("vn", {"tx": t[:, 0].astype("i4"), "ty": t[:, 1].astype("i4")})
    ty = f"floor(({HALF}-6378137*ln(tan(pi()/4+radians(%s)/2)))/{2 * HALF / 4096})::int"
    c.execute(f"""create table w as select * from read_parquet('{(SRC / "water" / "part-*.parquet").as_posix()}')
        where subtype not in ('physical','spring') and coalesce(class,'')<>'swimming_pool' and ST_Dimension(geometry)>0
        and (subtype='ocean' or exists (select 1 from vn where tx between floor((x0+180)/360*4096)::int and floor((x1+180)/360*4096)::int
          and ty between {ty % "y1"} and {ty % "y0"}))""")
    for name, dim in (("water", 2), ("waterway", 1)):
        c.execute(f"""copy (select coalesce(class,subtype) as class, case when subtype='ocean' or not regexp_full_match(name,'[\\p{{Latin}}\\p{{M}}\\p{{N}}\\p{{P}}\\s]*')
            or (x0>110.5 and not regexp_matches(lower(name),'[ăâđêôơưàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]')) then null else name end as name,
            coalesce(is_salt,false) as is_salt, case when {dim}=2 then 5 when class='river' then 8 when class='canal' then 11 when class='stream' then 12 else 13 end minz,
            ST_Transform(geometry,'OGC:CRS84','EPSG:3857',true) geometry from w where ST_Dimension(geometry)={dim}) to '{(S / f"{name}.parquet").as_posix()}'""")
        print(name, c.execute(f"select class,count(*),count(name) from '{(S / f'{name}.parquet').as_posix()}' group by all order by 2 desc").fetchall())
    coastline(c)


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        stage()
    else:
        region = (sys.argv[2:] or ["ca-nuoc"])[0]
        build((Path(sys.argv[3]) if len(sys.argv) > 3 else OUT) / "water.pmtiles",
              {"water": (S / "water.parquet", ["class", "name", "is_salt"], True), "waterway": (S / "waterway.parquet", ["class", "name"], False),
               "coastline": (S / "coastline.parquet", ["class"], False)},
              region_box(region), 5, 14, {"name": "Nước", "attribution": "Overture Maps Foundation, OpenStreetMap contributors (ODbL)"})

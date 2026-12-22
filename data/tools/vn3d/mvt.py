"""Cắt lớp vector (parquet EPSG:3857, cột minz) thành ô MVT và ghi PMTiles bằng DuckDB spatial."""
import gzip
from concurrent.futures import ThreadPoolExecutor

import duckdb
from pmtiles.tile import Compression, TileType

from common import HALF, SRC, TileStore, merc


def connect(mem="1800MB", threads=6):
    c = duckdb.connect()
    tmp = SRC / "tmp"
    tmp.mkdir(exist_ok=True)
    c.execute(f"install spatial;load spatial;set memory_limit='{mem}';set threads={threads};set temp_directory='{tmp.as_posix()}';set preserve_insertion_order=false")
    return c


def build(out, layers, box, zmin, zmax, metadata):
    """layers: {tên lớp: (tệp parquet, [cột thuộc tính], có phải đa giác lớn)}."""
    c, store = connect(), TileStore(out)
    x0, y0 = merc(box[0], box[1])
    x1, y1 = merc(box[2], box[3])
    for name, (path, cols, _) in layers.items():
        c.execute(f"""create table s_{name} as select {",".join(cols)}, minz, geometry g, ST_XMin(geometry) x0, ST_YMin(geometry) y0, ST_XMax(geometry) x1,
            ST_YMax(geometry) y1 from '{path.as_posix()}' where ST_XMax(geometry)>={x0} and ST_XMin(geometry)<={x1} and ST_YMax(geometry)>={y0} and ST_YMin(geometry)<={y1}""")
    field = {}
    for z in range(zmin, zmax + 1):
        size, parts = 2 * HALF / 2**z, []
        # Ô chạm khung vùng; đường và đa giác được làm gọn dưới 1/4 điểm ảnh màn hình (ô 512 px), mức lớn nhất giữ nguyên.
        X0, X1, Y0, Y1 = int((x0 + HALF) // size), int((x1 + HALF) // size), int((HALF - y1) // size), int((HALF - y0) // size)
        tol = 0 if z == zmax else size / 2048
        for name, (_, cols, big) in layers.items():
            if big and z in (8, 11, 13):  # chia nhỏ đa giác lớn theo ô z-1 để các mức sau khỏi cắt lại cả hình
                p = 2 * HALF / 2 ** (z - 1)
                c.execute(f"""create table p as with a as (select *, unnest(range(floor((x0+{HALF})/{p})::int, floor((x1+{HALF})/{p})::int+1)) tx from s_{name}),
                    b as (select *, unnest(range(floor(({HALF}-y1)/{p})::int, floor(({HALF}-y0)/{p})::int+1)) ty from a),
                    d as (select * exclude (g,x0,y0,x1,y1,tx,ty), ST_Intersection(g, ST_MakeEnvelope((tx-0.03)*{p}-{HALF}, {HALF}-(ty+1.03)*{p}, (tx+1.03)*{p}-{HALF}, {HALF}-(ty-0.03)*{p})) g, tx, ty from b)
                    select * exclude (tx,ty), greatest(ST_XMin(g), tx*{p}-{HALF}+1e-3) x0, greatest(ST_YMin(g), {HALF}-(ty+1)*{p}+1e-3) y0,
                      least(ST_XMax(g), (tx+1)*{p}-{HALF}-1e-3) x1, least(ST_YMax(g), {HALF}-ty*{p}-1e-3) y1 from d where not ST_IsEmpty(g)""")
                c.execute(f"drop table s_{name};alter table p rename to s_{name};delete from s_{name} where x1<x0 or y1<y0")
            geom = f"ST_Simplify(g,{tol})" if tol else "g"
            small = f"and greatest(x1-x0,y1-y0)>{size / 1024}" if z < zmax else ""
            st = ",".join(f"'{k}':{k}" for k in cols)
            parts.append(f"""select tx,ty,ST_AsMVT({{{st},'geom':m}},'{name}',4096,'geom') t from (
                select * exclude g, ST_AsMVTGeom(g, ST_Extent(ST_TileEnvelope({z},tx::int,ty::int)),4096,64,true) m from (
                  select *, unnest(range(greatest(floor(({HALF}-y1)/{size})::int,{Y0}), least(floor(({HALF}-y0)/{size})::int,{Y1})+1)) ty from (
                    select {",".join(cols)},y0,y1,{geom} g, unnest(range(greatest(floor((x0+{HALF})/{size})::int,{X0}), least(floor((x1+{HALF})/{size})::int,{X1})+1)) tx
                    from s_{name} where minz<={z} {small})) where g is not null and not ST_IsEmpty(g)) where m is not null and not ST_IsEmpty(m) group by tx,ty""")
            field[name] = cols
        cur, n = c.execute(f"select tx,ty,list(t) from ({' union all '.join(parts)}) group by tx,ty"), 0
        with ThreadPoolExecutor(4) as ex:
            while rows := cur.fetchmany(2000):
                for (tx, ty, _), d in zip(rows, ex.map(lambda r: gzip.compress(b"".join(r[2]), 6, mtime=0), rows), strict=False):
                    store.add(z, tx, ty, d)
                n += len(rows)
        print(f"  {store.path.name} z{z}: {n} ô", flush=True)
    c.close()
    vl = [{"id": k, "fields": {a: "Boolean" if a in ("bridge", "tunnel", "is_salt") else "String" for a in v}, "minzoom": zmin, "maxzoom": zmax} for k, v in field.items()]
    store.close(TileType.MVT, Compression.GZIP, box, zmin, zmax, {"vector_layers": vl, **metadata})

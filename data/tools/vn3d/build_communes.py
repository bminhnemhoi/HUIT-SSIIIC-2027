"""Ghi communes-2.pmtiles (lớp provinces, communes; z5-z12) cho một vùng. Chạy sau communes.py.  python build_communes.py [vùng] [thư mục ra]"""
import sys
from pathlib import Path

from common import OUT, SRC, region_box
from mvt import build, connect

region = (sys.argv[1:] or ["ca-nuoc"])[0]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
S = SRC / "stage"
c = connect()
for n, z, extra in (("communes", 8, ",province,province_code"), ("provinces", 5, "")):
    c.execute(f"copy (select code,name{extra},{z} minz,geometry from '{(S / f'{n}.parquet').as_posix()}') to '{(S / f'{n}_t.parquet').as_posix()}'")
c.close()
build(out / "communes-2.pmtiles", {"provinces": (S / "provinces_t.parquet", ["code", "name"], True),
                                 "communes": (S / "communes_t.parquet", ["code", "name", "province", "province_code"], True)},
      region_box(region), 5, 12, {"name": "Ranh giới hành chính sau 1/7/2025", "status": "chờ duyệt pháp lý",
                                  "attribution": "thanglequoc/vietnamese-provinces-database (MIT); sapnhap.bando.com.vn"})

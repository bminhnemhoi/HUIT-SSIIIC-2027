"""Tải phần Việt Nam của Overture (nhà, đường, nước) về src/, từng tệp một; chạy lại thì bỏ qua tệp đã xong.

  python data/tools/vn3d/fetch_overture.py [buildings|segments|water ...]
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import duckdb

from common import BOXES, RELEASE, SRC

S3 = f"s3://overturemaps-us-west-2/release/{RELEASE}"
HIT = [f"(bbox.xmax>={w} and bbox.xmin<={e} and bbox.ymax>={s} and bbox.ymin<={n})" for w, s, e, n in BOXES]
# Mỗi khung một câu lệnh AND để DuckDB bỏ qua khối ngoài khung; khung sau loại phần khung trước đã lấy.
WHERE = [" and not ".join([h, *HIT[:i]]) for i, h in enumerate(HIT)]
# Số thứ tự tệp chạm khung Việt Nam ở bản RELEASE (đọc từ thống kê bbox của parquet); đổi bản thì phải dò lại.
BB = "bbox.xmin x0,bbox.ymin y0,bbox.xmax x1,bbox.ymax y1"
SETS = {
    "buildings": ("theme=buildings/type=building", f"id,height,num_floors,{BB},geometry",
                  # Đắk Lắk trước, rồi Bắc Bộ và miền Trung, rồi phần còn lại. 376 có Hoàng Sa, Trường Sa. Các tệp 342-375 không ghi ở đây nằm trọn ngoài Việt Nam.
                  (369, 370, 372, 374, 373, 375, 371, 376, 367, 366, 365, 368, 361, 343, 346, 347, 342)),
    "segments": ("theme=transportation/type=segment",
                 f"id,subtype,class,names.primary as name,road_flags,rail_flags,{BB},geometry",
                 (97, 99, 103, 108, 109, 110, 115, 120)),
    "water": ("theme=base/type=water", f"id,subtype,class,names.primary as name,is_salt,{BB},geometry", range(24, 28)),
}


def connect():
    c = duckdb.connect()
    c.execute("install httpfs;load httpfs;install spatial;load spatial;set s3_region='us-west-2';set memory_limit='1GB';"
              "set threads=6;set preserve_insertion_order=false;set http_retries=8;set http_timeout=120")
    return c


def one(job):
    name, url, cols = job
    dst = SRC / name / (url.rsplit("/", 1)[1][:10] + ".parquet")
    if dst.exists():
        return
    tmp = dst.with_name("tmp_" + dst.name)
    for k in range(6):
        try:
            t = time.time()
            c = connect()
            q = " union all ".join(f"select {cols} from read_parquet('{url}') where {w}" for w in WHERE)
            c.execute(f"copy ({q}) to '{tmp.as_posix()}' (compression zstd)")
            n = c.execute(f"select count(*) from '{tmp.as_posix()}'").fetchone()[0]
            c.close()
            tmp.replace(dst)
            print(name, dst.name, n, f"{time.time() - t:.0f}s", flush=True)
            return
        except duckdb.Error as e:
            print("thử lại", dst.name, str(e)[:120], flush=True)
            time.sleep(5 * (k + 1))
    raise SystemExit(f"không tải được {url}")


jobs = []
for name in sys.argv[1:] or SETS:
    path, cols, parts = SETS[name]
    (SRC / name).mkdir(parents=True, exist_ok=True)
    files = sorted(r[0] for r in connect().execute(f"select file from glob('{S3}/{path}/*')").fetchall())
    jobs += [(name, files[i], cols) for i in parts]
with ThreadPoolExecutor(2) as ex:
    list(ex.map(one, jobs))
print("xong", len(jobs), "tệp")

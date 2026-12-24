"""Dựng tệp .bin cho danh thắng.

blender -b --factory-startup --python data/tools/blender_danh_thang/dung.py -- <thư mục ra> [thư mục ảnh xem trước] [id,id,...]

Không ghi id thì dựng tất cả. Có thư mục ảnh thì chụp hai góc cho bản gần và một góc cho bản xa. Khuôn tệp xem khoi.py.
"""

import importlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import khoi

GOC = {}  # góc chụp riêng: id -> ((tên, hướng), ...)
NUOC = {"ha-long", "cau-rong", "cau-can-tho", "hien-luong", "pa-uon", "chua-cau", "mui-ca-mau", "den-ngoc-son", "cau-thuan-phuoc", "cau-bai-chay", "cau-thi-nai", "cau-bach-dang", "cau-ham-rong"}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    ds = {}
    for m in ("mau_bac", "mau_bac_2", "mau_trung", "mau_nam", "mau_bien"):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + ".py")):
            ds.update(importlib.import_module(m).MAU)
    ids = args[2].split(",") if len(args) > 2 else list(ds)
    os.makedirs(args[0], exist_ok=True)
    hong = []
    for k in ids:
        t = time.time()
        path = os.path.join(args[0], k + ".bin")
        try:
            gan, xa = ds[k](False), ds[k](True)
            dz = khoi.ha_day(gan)
            khoi.ha_day(xa)
            a, b = khoi.ghi(path, gan, xa)
        except AssertionError as e:
            hong.append(f"{k}: {e}")
            continue
        print(
            f"DUNG {k} gan {a} xa {b} byte {os.path.getsize(path)} day {dz:.2f} {time.time() - t:.1f}s",
            flush=True,
        )
        if len(args) > 1 and args[1] != "-":
            os.makedirs(args[1], exist_ok=True)
            nuoc = k in NUOC
            khoi.chup(gan, os.path.join(args[1], k), GOC.get(k, khoi.chup.__defaults__[0]), nuoc=nuoc)
            khoi.chup(xa, os.path.join(args[1], k + "-xa"), (khoi.chup.__defaults__[0][1],), nuoc=nuoc)

    if hong:
        raise SystemExit("Error: " + "; ".join(hong))


main()

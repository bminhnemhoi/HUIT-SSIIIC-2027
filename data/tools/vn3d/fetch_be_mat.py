"""Tải chiều cao cây 1 m (Meta và WRI, CC BY 4.0) và loại đất 10 m (ESA WorldCover 2021, CC BY 4.0) phủ các xã Việt Nam.

Khoảng 65 GB vào src/cay và src/loai-dat. Đứt giữa chừng thì chạy lại, tệp dở được tải tiếp. Tự dừng khi ổ đĩa còn dưới 60 GB.
Chạy sau communes.py và finalize.py (cần out/communes.json)."""
import ctypes
import json
import math
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import OUT, SRC

MIN_FREE = 60e9
CAY = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{}.tif"
DAT = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{}"


def tile(lon, lat, z=9):
    n = 2**z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def jobs():
    raw = json.loads((OUT / "communes.json").read_text(encoding="utf-8"))
    boxes = [c["bbox"] for c in (raw["communes"] if isinstance(raw, dict) else raw)]
    land, trees = set(), set()
    for w, s, e, n in boxes:
        (x0, y0), (x1, y1) = tile(w, n), tile(e, s)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                trees.add("".join(str(((x >> i) & 1) | (((y >> i) & 1) << 1)) for i in range(8, -1, -1)))
        for la in range(math.floor(s / 3) * 3, math.floor(n / 3) * 3 + 1, 3):
            for lo in range(math.floor(w / 3) * 3, math.floor(e / 3) * 3 + 1, 3):
                land.add(f"ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map.tif")
    return [(DAT.format(f), SRC / "loai-dat" / f) for f in sorted(land)] + [(CAY.format(q), SRC / "cay" / f"{q}.tif") for q in sorted(trees)]


def fetch(job):
    url, dst = job
    part, none = dst.with_suffix(".part"), dst.with_suffix(".khong-co")
    if dst.exists() or none.exists():
        return True
    for k in range(40):
        if shutil.disk_usage(dst.parent).free < MIN_FREE:
            print("dừng: ổ đĩa còn dưới 60 GB", flush=True)
            return False
        have = part.stat().st_size if part.exists() else 0
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={have}-"})
            with urllib.request.urlopen(req, timeout=60) as r:
                total = int(r.headers["Content-Range"].rsplit("/", 1)[1])
                with part.open("ab") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
            if part.stat().st_size == total:
                part.replace(dst)
                print(time.strftime("%H:%M"), "xong", dst.name, round(total / 1e6), "MB", flush=True)
                return True
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                none.touch()
                return True
            if e.code == 416:
                part.unlink(missing_ok=True)
        except (OSError, TypeError) as e:
            print("thử lại", dst.name, k, e, flush=True)
        time.sleep(min(60, 2**k))
    return False


if __name__ == "__main__":
    if sys.platform == "win32":  # giữ máy không ngủ, chỉ trong lúc tiến trình này còn chạy
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    todo = jobs()
    for d in ("cay", "loai-dat"):
        (SRC / d).mkdir(parents=True, exist_ok=True)
    print("số tệp", len(todo), "tiến trình", os.getpid(), flush=True)
    with ThreadPoolExecutor(4) as ex:
        bad = [j[1].name for j, ok in zip(todo, ex.map(fetch, todo), strict=True) if not ok]
    print("XONG, thiếu:", bad or "không", flush=True)
    raise SystemExit(bool(bad))

"""Tải Copernicus DEM GLO-30 (kho AWS mở) cho các khung trong common.BOXES và common.RIM vào src/dem; ô biển không có tệp thì ghi vào khong-co.txt."""
import math
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import BOXES, RIM, SRC

D = SRC / "dem"
D.mkdir(parents=True, exist_ok=True)
MISS = D / "khong-co.txt"
missing = set(MISS.read_text().split()) if MISS.exists() else set()


def cell(c):
    lat, lon = c
    name = f"Copernicus_DSM_COG_10_{'N' if lat >= 0 else 'S'}{abs(lat):02d}_00_E{lon:03d}_00_DEM"
    dst = D / f"N{lat:02d}E{lon:03d}.tif"
    if dst.exists() or dst.stem in missing:
        return None
    for k in range(6):
        try:
            tmp = dst.with_suffix(".tmp")
            with urllib.request.urlopen(f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif", timeout=60) as r, tmp.open("wb") as f:
                while b := r.read(1 << 20):
                    f.write(b)
                if f.tell() != int(r.headers["Content-Length"]):
                    raise OSError("tải thiếu")
            tmp.replace(dst)
            return None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return dst.stem
        except OSError as e:
            print("thử lại", dst.stem, k, e, flush=True)
    raise SystemExit(f"không tải được {dst.stem}")


M = 0.09  # ô z12 rộng 0,088 độ có thể thò ra ngoài khung
cells = sorted({(la, lo) for w, s, e, n in BOXES + RIM for la in range(math.floor(s - M), math.ceil(n + M)) for lo in range(math.floor(w - M), math.ceil(e + M))})
with ThreadPoolExecutor(6) as ex:
    missing |= {m for m in ex.map(cell, cells) if m}
MISS.write_text("\n".join(sorted(missing)))
print("ô cần", len(cells), "có tệp", len(list(D.glob("*.tif"))), "không có (biển)", len(missing))

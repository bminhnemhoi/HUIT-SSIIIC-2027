"""Đếm nhà theo xã -> communes.json; 30 căn mẫu -> check-points.csv; manifest.json.  python finalize.py [vùng] [thư mục ra]"""
import csv
import hashlib
import json
import math
import sys
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from common import HALF, OUT, RELEASE, SRC, lonlat, region_box
from houses import N14, SIZE, STAGE
from pmtiles.reader import MmapSource, Reader

region = (sys.argv[1:] or ["ca-nuoc"])[0]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
SAMPLE = ("01", "15", "44", "66", "79", "91")  # Hà Nội, Lào Cai, Quảng Trị, Đắk Lắk, TP.HCM, An Giang


def load():
    """Mọi nhà xếp theo ô z14; tọa độ giữ dạng u16 trong ô để đỡ bộ nhớ."""
    a = [np.load(f, mmap_mode="r") for f in sorted(STAGE.glob("part-*.npy"))]
    t = np.concatenate([q["t"] for q in a])
    o = np.argsort(t, kind="stable").astype("u4")
    return a, o, t[o], np.concatenate([q["x"] for q in a])[o], np.concatenate([q["y"] for q in a])[o]


def merc_of(t, x, y, i):
    k = t[i]
    return (k // N14 + x[i] / 65536) * SIZE - HALF, HALF - (k % N14 + y[i] / 65536) * SIZE


def count(g, t, x, y, seen):
    """Đánh dấu nhà nằm trong một xã, trả các đoạn chỉ số: ô nằm trọn trong xã thì lấy cả ô, ô ở rìa thì xét từng nhà."""
    idx = []
    for p in shapely.get_parts(g):
        x0, y0, x1, y1 = p.bounds
        tx, ty = np.meshgrid(np.arange(int((x0 + HALF) // SIZE), int((x1 + HALF) // SIZE) + 1),
                             np.arange(int((HALF - y1) // SIZE), int((HALF - y0) // SIZE) + 1))
        tx, ty = tx.ravel(), ty.ravel()
        key = (tx * N14 + ty).astype(t.dtype)  # cùng kiểu với t, nếu không numpy chép lại cả mảng mỗi lần gọi
        a, b = np.searchsorted(t, key), np.searchsorted(t, key, side="right")
        k = b > a
        tx, ty, a, b = tx[k], ty[k], a[k], b[k]
        shapely.prepare(p)
        full = shapely.contains_properly(p, shapely.box(tx * SIZE - HALF, HALF - (ty + 1) * SIZE, (tx + 1) * SIZE - HALF, HALF - ty * SIZE))
        for i, j, whole in zip(a, b, full, strict=True):
            r = np.arange(i, j)
            if not whole:
                r = r[shapely.contains_xy(p, *merc_of(t, x, y, r))]
            idx.append(r[~seen[r]])  # nhà đúng đường chung của hai xã chỉ tính một lần
            seen[idx[-1]] = True
    return idx


def heart(t, x, y, idx):
    """Khu đông nhà nhất của xã: ô 250 m nhiều nhà nhất, lấy trung bình vị trí nhà trong đó. Web hạ xuống đây khi mở xã."""
    mx, my = merc_of(t, x, y, np.concatenate(idx))
    _, cell, n = np.unique(np.floor(mx / 250).astype("i8") * (1 << 20) + np.floor(my / 250).astype("i8"), return_inverse=True, return_counts=True)
    k = cell == n.argmax()
    return [round(float(v), 5) for v in lonlat(mx[k].mean(), my[k].mean())]


def main():
    com = gpd.read_parquet(SRC / "stage" / "communes.parquet")
    if region != "ca-nuoc":
        com = com[com.province_code.isin(region.split(","))]
    meta = {c["code"]: c for c in json.loads((SRC / "stage" / "communes.json").read_text(encoding="utf-8"))}
    files, order, t, x, y = load()
    rows, pool, seen = [], {}, np.zeros(len(t), bool)
    for code, prov, g in zip(com.code, com.province_code, com.geometry, strict=True):
        idx = count(g, t, x, y, seen)
        n = sum(map(len, idx))
        rows.append({**meta[code], "houses": n, **({"heart": heart(t, x, y, idx)} if n else {})})
        if idx and prov in SAMPLE:
            pool.setdefault(prov, []).extend(idx)
    if region == "ca-nuoc":  # nhà ven biển ngoài đường ranh giới (houses.offshore): tính cho xã gần nhất
        left = np.flatnonzero(~seen)
        i, j = shapely.STRtree(com.geometry.simplify(20).values).query_nearest(shapely.points(*merc_of(t, x, y, left)), max_distance=5000, all_matches=False)
        for k, n in zip(*np.unique(j, return_counts=True), strict=True):
            rows[k]["houses"] += int(n)
            rows[k]["houses_offshore"] = int(n)
        print("nhà ngoài ranh giới tính cho xã gần nhất", len(i), "không xã nào nhận", len(left) - len(i))
    status = "chờ duyệt pháp lý"
    (out / "communes.json").write_text(json.dumps({"status": status, "note": "houses: số nền nhà trong dữ liệu Overture, không phải số hộ dân. Số 0 nghĩa là không có trong dữ liệu. houses_offshore: phần nằm ngoài đường ranh giới (ven biển, đảo) tính cho xã gần nhất. heart: khu đông nhà nhất.",
                                                   "communes": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("xã", len(rows), "nhà", sum(r["houses"] for r in rows), "xã không có nhà trong dữ liệu:", [r["name"] for r in rows if not r["houses"]])
    if region == "ca-nuoc":
        rng = np.random.default_rng(2026)
        start = np.cumsum([0, *(len(f) for f in files)])
        with (out / "check-points.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["province", "lon", "lat", "dai_m", "rong_m", "goc_do_tu_huong_dong_nguoc_kim"])
            for p in SAMPLE:
                for i in rng.choice(np.concatenate(pool[p]), 5, replace=False):
                    k = int(np.searchsorted(start, order[i], side="right") - 1)
                    r = files[k][order[i] - start[k]]
                    lo, la = lonlat(*merc_of(t, x, y, i))
                    w.writerow([next(q["province"] for q in rows if q["province_code"] == p), f"{lo:.6f}", f"{la:.6f}", f"{r['l'] * 0.02:.2f}", f"{r['w'] * 0.02:.2f}", f"{math.degrees(r['a'] / 65536 * math.pi):.1f}"])
    overture = {"name": f"Overture Maps {RELEASE}", "url": "https://docs.overturemaps.org/attribution/", "retrieved": "2026-12-22"}
    src = {
        "houses-2.pmtiles": {**overture, "license": "ODbL-1.0 (chủ đề buildings)"},
        "roads-2.pmtiles": {**overture, "license": "ODbL-1.0 (chủ đề transportation)"},
        "water.pmtiles": {**overture, "license": "ODbL-1.0 (chủ đề base)"},
        "terrain.pmtiles": {"name": "Copernicus DEM GLO-30", "url": "https://registry.opendata.aws/copernicus-dem/", "retrieved": "2026-12-22",
                            "license": "Licence for the use of Copernicus WorldDEM-30 (bắt buộc giữ câu ghi nguồn trong siêu dữ liệu tệp)"},
        "communes-2.pmtiles": {"name": "thanglequoc/vietnamese-provinces-database @8b78ba51, hình gốc từ sapnhap.bando.com.vn; đã bỏ hai hình đảo Poulo Wai khỏi An Giang", "retrieved": "2026-12-22",
                             "url": "https://github.com/thanglequoc/vietnamese-provinces-database", "license": "MIT (theo kho); điều khoản của trang gốc: chưa xác nhận", "status": status},
    }
    src["communes.json"] = src["communes-2.pmtiles"]
    info = {}
    for n, s in src.items():
        p = out / n
        h = hashlib.sha256()
        with p.open("rb") as f:
            while b := f.read(1 << 22):
                h.update(b)
        info[n] = {"bytes": p.stat().st_size, "sha256": h.hexdigest(), "source": s}
        if p.suffix == ".pmtiles":
            with p.open("rb") as f:
                q = Reader(MmapSource(f)).header()
            info[n].update(minzoom=q["min_zoom"], maxzoom=q["max_zoom"], tiles=q["addressed_tiles_count"])
    (out / "manifest.json").write_text(json.dumps({"version": f"{date.today():%Y.%m.%d}", "date": f"{date.today()}", "region": region,
                                                   "bbox": [round(v, 5) for v in region_box(region)], "files": info}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("tổng MB", round(sum(v["bytes"] for v in info.values()) / 1e6, 1))


main()

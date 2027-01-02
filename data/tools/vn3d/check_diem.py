"""Kiểm diem-2.pmtiles, diem.json và anh-that.json (dưới một phút): python check_diem.py. Thoát mã 1 nếu sai."""
import gzip
import json
import re
import sys
from collections import Counter

import geopandas as gpd
import mapbox_vector_tile
import numpy as np
import shapely
from common import HALF, OUT, SRC, lonlat
from diem import BAC_SI, CHU_LA, ISLES, MINZ, QUAN_SU, SDT, TEN_DAO, TEN_LA, khu_trung
from houses import offshore
from pmtiles.reader import MmapSource, Reader, all_tiles

bad = []


def ok(name, cond, note=""):
    print(("ĐẠT " if cond else "SAI ") + name, note, flush=True)
    if not cond:
        bad.append(name)


def diem():
    d = json.loads((OUT / "diem.json").read_text(encoding="utf-8"))
    pts, muc, thuoc = [], Counter(), set()
    with (OUT / "diem-2.pmtiles").open("rb") as f:
        h = Reader(MmapSource(f)).header()
        for (z, x, y), b in all_tiles(MmapSource(f)):
            fs = mapbox_vector_tile.decode(gzip.decompress(b), default_options={"y_coord_down": True})["diem"]["features"]
            muc[z] += len(fs)
            for q in fs:
                p = q["properties"]
                thuoc |= set(p)
                if z == 14:
                    s = 2 * HALF / 2**14
                    X, Y = (x + q["geometry"]["coordinates"][0] / 4096) * s - HALF, HALF - (y + q["geometry"]["coordinates"][1] / 4096) * s
                    lon, lat = lonlat(X, Y)
                    pts.append({"loai": p["loai"], "ten": p.get("ten"), "nguon": p["nguon"], "tc": p.get("tin_cay"), "X": X, "Y": Y, "lon": float(lon), "lat": float(lat), "src": p["nguon"], "uu": 0})
    ok("mức thu phóng z8-z14", (h["min_zoom"], h["max_zoom"]) == (8, 14) and sorted(muc) == list(range(8, 15)), dict(sorted(muc.items())))
    ok("chỉ có đúng bốn trường", thuoc == {"loai", "ten", "nguon", "tin_cay"}, thuoc)
    ok("đủ 10 loại, z14 khớp diem.json", Counter(p["loai"] for p in pts) == Counter(d["theo_loai"]) and set(d["theo_loai"]) == set(MINZ), d["theo_loai"])
    g = gpd.read_parquet(SRC / "stage" / "provinces.parquet")
    pt = shapely.points([p["X"] for p in pts], [p["Y"] for p in pts])
    tinh = np.full(len(pts), -1)
    i, j = shapely.STRtree(pt).query(g.geometry.values, predicate="intersects")
    tinh[j] = i
    ngoai = np.flatnonzero(tinh < 0)
    ven = offshore(np.array([pts[k]["X"] for k in ngoai]), np.array([pts[k]["Y"] for k in ngoai]))
    # Ô làm tròn 0,6 m có thể đẩy điểm sát ranh giới ra ngoài: cho phép 2 m.
    sat = np.isin(np.arange(len(ngoai)), shapely.STRtree(shapely.get_parts(g.geometry.values)).query(pt[ngoai], predicate="dwithin", distance=2)[0])
    ok("mọi điểm trong lãnh thổ", (ven | sat).all(), f"{len(pts)} điểm, {len(ngoai)} ở ven bờ ngoài đường ranh giới, {int((~(ven | sat)).sum())} sai")
    tinh[ngoai] = shapely.STRtree(g.geometry.values).nearest(pt[ngoai])
    dem = Counter(g.code.iloc[k] for k in tinh)
    lech = sum(abs(dem[t["ma"]] - t["tong"]) for t in d["tinh"])
    ok("đếm theo tỉnh khớp, đủ 34 tỉnh đều có điểm", lech <= 10 and len(d["tinh"]) == 34 and all(t["tong"] for t in d["tinh"]), f"lệch cộng dồn {lech} (điểm sát ranh giới)")
    ok("tổng theo loại của từng tỉnh cộng lại đúng", all(sum(t[k] for t in d["tinh"]) == d["theo_loai"][k] for k in MINZ))
    con = len(khu_trung([dict(p) for p in pts]))
    ok("không trùng (cùng loại, gần 80 m, tên giống)", len(pts) - con <= 5, f"{len(pts) - con} cặp (tọa độ làm tròn 0,6 m quanh ngưỡng)")
    ten = [p["ten"] for p in pts if p["ten"]]
    la = [t for t in ten if re.search(TEN_LA, t.lower()) or CHU_LA.search(t) or re.search(QUAN_SU, t.lower())]
    ok("không có tên trái chủ quyền, chữ nước ngoài, công trình quân sự", not la, la[:5])
    ok("không có số điện thoại, email, bác sĩ", not [t for t in ten if SDT.search(t) or re.search(r"\S@\S+\.", t) or BAC_SI.search(t)])
    ok("tin cậy trong 0-1, chỉ có khi có Overture", all((p["tc"] is not None) == ("Overture" in p["nguon"]) and 0 <= (p["tc"] or 0) <= 1 for p in pts))
    dao = [p for p in pts if p["lon"] > ISLES]
    ts, hs = [p for p in dao if p["lat"] < 12], [p for p in dao if p["lat"] > 15]
    ok("Trường Sa có điểm, tên của Việt Nam", ts and all(re.search(TEN_DAO, (p["ten"] or "").lower()) for p in dao), [p["ten"] for p in ts])
    hoang = [t for t in d["ten_la_da_loai"] if 111 < float(re.search(r"\((\d+\.\d+),", t)[1]) < 113 and float(re.search(r", (\d+\.\d+), ", t)[1]) > 15]
    print(f"    Hoàng Sa: {len(hs)} điểm giữ, {len(hoang)} điểm trong nguồn bị loại vì tên do Trung Quốc đặt hoặc không tên")
    ok("ghi chú không gọi là nơi sơ tán hay an toàn", "chưa ai xác nhận" in d["ghi_chu"])


def anh():
    f = OUT / "anh-that.json"
    if not f.exists():
        ok("anh-that.json có mặt", False)
        return
    d = json.loads(f.read_text(encoding="utf-8"))
    a = d["anh"]
    can = ("lon", "lat", "tieu_de", "tac_gia", "giay_phep", "trang_goc", "anh_nho")
    ok("ảnh: đủ trường, liên kết https", all(all(q.get(k) not in (None, "") for k in can) and q["trang_goc"].startswith("https://") and q["anh_nho"].startswith("https://") for q in a), f"{len(a)} ảnh")
    giay = {q["giay_phep"] for q in a}
    ok("ảnh: chỉ CC0, CC BY, CC BY-SA, phạm vi công cộng", all(re.match(r"(CC0|CC BY(-SA)? \d|Public domain)", v, re.I) and not re.search(r"\b(NC|ND)\b", v) for v in giay), sorted(giay))
    ok("ảnh: không trùng trang gốc", len({q["trang_goc"] for q in a}) == len(a))
    vn = shapely.union_all(shapely.buffer(gpd.read_parquet(SRC / "stage" / "provinces_ll.parquet").geometry.simplify(0.001).values, 0.02))
    ok("ảnh: tọa độ trong lãnh thổ (nới 2 km)", all(shapely.contains_xy(vn, q["lon"], q["lat"]) for q in a))
    print("    nơi không có ảnh:", [n["ten"] for n in d["noi"] if not n["anh"]] or "không")


if __name__ == "__main__":
    diem()
    anh()
    print("KẾT QUẢ:", "ĐẠT TẤT CẢ" if not bad else f"SAI {len(bad)}: {bad}")
    sys.exit(bool(bad))

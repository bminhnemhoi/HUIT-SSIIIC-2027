"""Soát vị trí điểm chỉ có trong Overture: tên nhắc tới nơi khác, nhiều nơi chồng một tọa độ, nơi đó đã có ở OSM chỗ khác.

Overture Places phần lớn lấy từ trang Meta do người dùng tự đặt ghim nên vị trí hay sai cả chục km. Mỗi luật dưới đây đã đo trên các điểm có ở cả hai nguồn
(python diem.py do); luật nào không bắt đúng điểm sai thì không dùng.
"""
import math
import re
import sqlite3
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

# Bảng tên xã, huyện, tỉnh trước và sau 1/7/2025 kèm khung tọa độ: gói vietnamadminunits (MIT), backend đã dùng.
DVHC = Path(__file__).resolve().parents[3] / "backend/.venv/Lib/site-packages/vietnamadminunits/data/dataset.db"
NOI = 0.02  # độ, nới khung mỗi đơn vị vì khung nguồn chỉ gần đúng
# Tên huyện, tỉnh cũng là tên người hay từ thường, trường học khắp nước đặt theo.
NGUOI_HAY_TU = {"hai ba trung", "ngo quyen", "le chan", "hong bang", "tran van thoi", "hoa binh", "thong nhat", "binh minh", "thai binh", "hoang mai", "tan binh", "binh tan", "phu tan", "tan phu", "tan hiep", "chau thanh", "phu yen", "hoa vang", "long bien"}
MOC = r"xa|phuong|thi tran|p|tt|huyen|quan|thi xa|tx|tp|thanh pho|tinh"


@lru_cache(None)
def tran(s):
    n = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in n if not unicodedata.combining(c))).split())


@lru_cache(None)
def bang():
    """-> (xã, huyện, tỉnh): tên không dấu -> danh sách khung (tây, nam, đông, bắc); và các cặp (xã, huyện)."""
    c = sqlite3.connect(DVHC)

    def khung(b):
        (s, w), (n, e) = ((float(v) for v in q.split(",")) for q in b.split(" – "))
        return w - NOI, s - NOI, e + NOI, n + NOI

    xa, huyen, tinh, cap = (defaultdict(set) for _ in range(4))
    for t, h, x, bt, bh, bx in c.execute("select provinceShort,districtShort,wardShort,provinceBounds,districtBounds,wardBounds from admin_units_legacy"):
        if bt:
            tinh[tran(t)].add(khung(bt))
        if bh and h:
            huyen[tran(h)].add(khung(bh))
        if bx and x:
            k = khung(bx)
            xa[tran(x)].add(k)
            for cha in (h, t):
                if cha:
                    cap[tran(x), tran(cha)].add(k)
    for _, x, la, lo, km2 in c.execute("select provinceShort,wardShort,wardLat,wardLon,wardAreaKm2 from admin_units"):
        r = math.sqrt(max(km2 or 1, 1)) / 111  # nguồn chỉ có tâm và diện tích: lấy ô vuông rộng gấp đôi
        xa[tran(x)].add((lo - r - NOI, la - r - NOI, lo + r + NOI, la + r + NOI))
    c.close()
    return xa, huyen, tinh, cap


def trong(khung, lon, lat):
    return any(w <= lon <= e and s <= lat <= n for w, s, e, n in khung)


def cuoi(w, bangten, dai=4):
    """Tên dài nhất trong bảng khớp đúng phần cuối của danh sách từ."""
    for k in range(min(dai, len(w)), 1, -1):
        if (t := " ".join(w[-k:])) in bangten:
            return t
    return None


def noi_khac(p):
    """Luật nào cho thấy tên của điểm nói về một nơi khác chỗ đang ghim; None nếu không có."""
    xa, huyen, tinh, cap = bang()
    n, lon, lat = tran(p["ten"]), p["lon"], p["lat"]
    w = n.split()
    # 1. Có chữ xã, phường, huyện... đứng ngay trước tên.
    for m in re.finditer(rf"\b({MOC}) (?=[a-z])", n):
        sau, loai = n[m.end():].split(), m[1]
        nguon = xa if loai in ("xa", "phuong", "thi tran", "p", "tt") else tinh if loai == "tinh" else {**tinh, **huyen} if loai in ("tp", "thanh pho") else huyen
        for k in range(min(4, len(sau)), 0, -1):
            t = " ".join(sau[:k])
            if t in nguon and (k > 1 or len(t) > 3):
                if not trong(nguon[t], lon, lat):
                    return "ghi_ro"
                break
    # 2. Trụ sở và trạm y tế xã: phần cuối tên chính là tên xã.
    if p["loai"] in ("ubnd", "cong_an", "tram_y_te") and (t := cuoi(w, xa)) and not trong(xa[t] | huyen.get(t, set()) | tinh.get(t, set()), lon, lat) and not cuoi(w, huyen) and not cuoi(w, tinh):
        return "ten_xa"
    # 3. Tên có cả xã lẫn huyện hoặc tỉnh của nó, kiểu "Chợ Bồng Sơn Hoài Nhơn".
    cum = [(i, i + k, " ".join(w[i:i + k])) for i in range(len(w)) for k in (2, 3) if i + k <= len(w)]
    for _, j, a in cum:
        if a in xa:
            for i2, _, b in cum:
                if i2 >= j and (a, b) in cap and not trong(cap[a, b], lon, lat):
                    return "xa_huyen"
    # 4. Trường "số 1 Cát Khánh": số thứ tự đi với tên xã.
    if p["loai"] == "truong_hoc" and (m := re.search(r"\bso (?:\d|i{1,3}) ([a-z ]+)$|\b([a-z]+ [a-z]+) (?:so )?\d$", n)):
        t = " ".join((m[1] or m[2]).split()[:2])
        if t in xa and not trong(xa[t], lon, lat):
            return "so_xa"
    # 5. Kết thúc bằng tên huyện, tỉnh.
    t = cuoi(w, huyen) or cuoi(w, tinh)
    if t and t not in NGUOI_HAY_TU and not trong(huyen.get(t, set()) | tinh.get(t, set()) | xa.get(t, set()), lon, lat):
        return "cuoi_huyen_tinh"
    return None

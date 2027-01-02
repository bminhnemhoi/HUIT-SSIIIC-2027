"""Nhà do máy nhận nhầm trên mặt cỏ, đường chạy, hồ bơi, đường băng: houses.py bỏ các căn này khi ghi ô.

Bộ nhà của Overture gồm nhiều căn do máy dò từ ảnh, có khi lấy cả mặt sân bóng làm một mái nhà. OpenStreetMap biết đó là sân thì tin OpenStreetMap.
Bỏ căn nằm gần trọn trong mặt sân, và căn lớn trùm lên cả sân bóng (viền ngoài sân vận động bị dựng thành một mái kín). Sân hay có mái che (tennis, cầu lông,
bóng rổ...) thì không xét.
"""
import io
import json
from pathlib import Path

import numpy as np
from common import HALF, OUT, SRC, merc

TRUM = 0.6  # phần sân bóng bị một căn nhà che để coi căn đó là viền sân vận động
SAN_LON, NHA_LON = 2500, 2000  # m2: sân bóng ngoài trời đủ lớn, và nhà đủ lớn để trùm lên nó
LOP = 0.6  # phần căn nhà nằm trong mặt sân để coi là nhận nhầm
MAI_NHAM = Path(__file__).with_name("mai_nham.json")  # mái lớn nguồn ghi sai, đã soi từng cái trên ảnh Sentinel-2 năm 2024
TRONG_NHA = ("yes", "building", "indoor", "roof", "covered")


def mat_san():
    """-> (đa giác mặt sân, đa giác sân vận động chưa vẽ riêng mặt cỏ), tọa độ mét WebMercator."""
    import shapely
    from diem import ket_noi

    c, o = ket_noi(), (SRC / "osm").as_posix()
    c.execute(f"""create table w as select id,tags,refs from '{o}/ways.parquet' where tags['leisure'] in ('pitch','track','stadium','swimming_pool') or tags['aeroway'] in ('runway','taxiway');
        create table nd as select id,lon,lat from '{o}/nodes.parquet' semi join (select distinct unnest(refs) id from w) using(id)""")
    san, svd = [], []
    for t, xy in c.execute("""select any_value(tags),list([lon,lat] order by i) from (select id,tags,unnest(refs) r,generate_subscripts(refs,1) i from w) w
            join nd on nd.id=w.r group by w.id order by w.id""").fetchall():
        p = np.column_stack(merc(*np.array(xy).T))
        kin = len(p) > 3 and (p[0] == p[-1]).all()
        if "building" in t or t.get("indoor") in TRONG_NHA or t.get("covered") in TRONG_NHA or t.get("location") in TRONG_NHA:
            continue
        if a := t.get("aeroway"):
            if kin and t.get("area") == "yes":
                san.append(shapely.make_valid(shapely.Polygon(p)))
            elif len(p) > 1:
                san.append(shapely.LineString(p).buffer(22 if a == "runway" else 9, cap_style="flat"))
        elif kin:
            g, lo, mon = shapely.make_valid(shapely.Polygon(p)), t["leisure"], t.get("sport")
            if lo == "stadium":
                svd.append(g)
            elif lo in ("track", "swimming_pool") or mon in ("soccer", "athletics") or (mon is None and g.area > 2500):
                san.append(g)
    c.close()
    return np.array(san), np.array(svd)


class SanBai:
    def __init__(self):
        import shapely
        from pmtiles.reader import MmapSource, Reader

        self.san, self.svd = mat_san()
        self.cay, self.cay_svd = shapely.STRtree(self.san), shapely.STRtree(self.svd)
        rong = shapely.area(self.san) / np.cosh(shapely.get_y(shapely.centroid(self.san)) / 6378137) ** 2
        self.lon = self.san[(rong > SAN_LON) & (rong < 30000)]  # trên 3 ha là đường băng
        self.cay_lon = shapely.STRtree(self.lon)
        self.dat = Reader(MmapSource((OUT / "be-mat.pmtiles").open("rb")))
        self.bo = 0
        nham = np.array([m[:2] for m in json.loads(MAI_NHAM.read_text(encoding="utf-8"))["mai"]], float).reshape(-1, 2)
        self.cay_nham = shapely.STRtree(shapely.points(*merc(nham[:, 0], nham[:, 1])))

    def la_co(self, g, tx, ty, size):
        """Quá nửa căn nhà nằm trên điểm cỏ của ESA WorldCover."""
        import shapely
        from PIL import Image

        b = self.dat.get(14, tx, ty)
        if not b:
            return False
        a, x0, y0, d = np.asarray(Image.open(io.BytesIO(b)))[..., 0], tx * size - HALF, HALF - ty * size, size / 256
        w, s, e, n = g.bounds
        c0, c1 = max(int((w - x0) / d), 0), min(int((e - x0) / d) + 1, 256)
        r0, r1 = max(int((y0 - n) / d), 0), min(int((y0 - s) / d) + 1, 256)
        cc, rr = np.meshgrid(np.arange(c0, c1), np.arange(r0, r1))
        t = shapely.contains_xy(g, x0 + (cc + 0.5) * d, y0 - (rr + 0.5) * d)
        return bool(t.any()) and float((a[rr[t], cc[t]] == 3).mean()) >= 0.5

    def giu(self, r, tx, size):
        """Mặt nạ các căn được giữ trong một cột ô z14."""
        import shapely

        x = tx * size - HALF + r["x"] / 65536 * size
        ty = r["t"].astype("i8") % 2**14
        y = HALF - (ty + r["y"] / 65536) * size
        tam, giu = shapely.points(x, y), np.ones(len(r), bool)
        for cay, vung, svd in ((self.cay, self.san, False), (self.cay_svd, self.svd, True)):
            for i, j in zip(*cay.query(tam, predicate="intersects"), strict=True):
                if not giu[i]:
                    continue
                g = self.hinh(r[i], x[i], y[i])
                if g.intersection(vung[j]).area >= LOP * g.area and (not svd or self.la_co(g, tx, int(ty[i]), size)):
                    giu[i] = False
        for i in np.flatnonzero(giu & (r["l"].astype(float) * r["w"] * 4e-4 > NHA_LON)):
            g = self.hinh(r[i], x[i], y[i])
            if any(g.intersection(self.lon[j]).area >= TRUM * self.lon[j].area for j in self.cay_lon.query(g, predicate="intersects")):
                giu[i] = False
        lon = np.flatnonzero(giu & (r["l"].astype(float) * r["w"] * 4e-4 > NHA_LON))
        giu[lon[self.cay_nham.query(tam[lon], predicate="dwithin", distance=15)[0]]] = False
        self.bo += int((~giu).sum())
        return giu

    @staticmethod
    def hinh(q, x, y):
        import shapely

        k = np.cosh(y / 6378137)  # mét thật -> mét WebMercator
        a, lo, w = q["a"] / 65536 * np.pi, q["l"] * 0.01 * k, q["w"] * 0.01 * k
        u, v = np.array([np.cos(a), np.sin(a)]) * lo, np.array([-np.sin(a), np.cos(a)]) * w
        return shapely.Polygon([(x, y) + s * u + t * v for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])

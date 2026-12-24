"""Công trình ven biển và cầu lớn: đền Ngọc Sơn và cầu Thê Húc, tượng Quan Âm chùa Linh Ứng, năm cây cầu.

Tim cầu theo OSM (tim_cau.py), số đo có nguồn ghi ở vi_tri.py. Chỗ chia nhịp dẫn, cỡ trụ và chi tiết mặt ngoài là minh họa.
Hai đầu cầu dừng đúng độ cao mặt đất của Copernicus GLO-30 để nối với đường; z = 0 là mặt nước.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tim_cau
from khoi import BT, CAY, DA, DUONG, GO, KIM, KINH, NGOI, VOI, Khoi, P, mau

NHUA, VACH = mau(DUONG, "55575A"), mau(DUONG, "DADAD4")


class Cau(Khoi):
    """Khối chạy theo tim cầu: s là lý trình (m) từ đầu cầu, y là khoảng cách ngang so với tim."""

    def __init__(self, xa, k):
        super().__init__(xa)
        self.tim = tim_cau.dat(k)[3]
        self.moc = [0.0]
        for a, b in zip(self.tim, self.tim[1:]):
            self.moc.append(self.moc[-1] + math.dist(a, b))
        self.dai = self.moc[-1]

    def tai(self, s):
        """Điểm trên tim và hướng dọc cầu."""
        s = min(max(s, 0.0), self.dai)
        i = next((j for j in range(1, len(self.moc)) if self.moc[j] >= s), len(self.moc) - 1)
        a, b = self.tim[i - 1], self.tim[i]
        u = (s - self.moc[i - 1]) / (self.moc[i] - self.moc[i - 1])
        a0, b0 = self.tim[max(i - 3, 0)], self.tim[min(i + 2, len(self.tim) - 1)]
        d = math.dist(a0, b0)
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, (b0[0] - a0[0]) / d, (b0[1] - a0[1]) / d

    def d(self, s, y, z):
        x0, y0, tx, ty = self.tai(s)
        return (x0 - ty * y, y0 + tx * y, z)

    def keo(self, m, ss, cat):
        """Kéo mặt cắt cat(s) = [(y, z), ...] dọc cầu."""
        self.vong(m, [[P(*self.d(s, y, z)) for y, z in cat(s)] for s in ss])

    def tru(self, m, s, y, tang):
        """Cột chữ nhật theo hướng cầu: tang = [(nửa dọc, nửa ngang, z, lệch ngang thêm)]."""
        x0, y0, tx, ty = self.tai(s)
        rows = []
        for a, b, z, *lech in tang:
            c = y + (lech[0] if lech else 0)
            rows.append(
                [
                    P(x0 + tx * a * p - ty * (c + b * q), y0 + ty * a * p + tx * (c + b * q), z)
                    for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                ]
            )
        self.vong(m, rows)

    def doan(self, s0, s1, buoc):
        n = max(1, round((s1 - s0) / buoc))
        return [s0 + (s1 - s0) * i / n for i in range(n + 1)]

    def mat_cau(self, z, rong, dam, day, lan=1, giua=0.0, buoc=16, s0=0.0, s1=None):
        """Bản mặt cầu, dầm dưới, mặt nhựa, gờ lan can, vạch sơn. z(s) là cao độ mặt đường; day(s) là chiều cao dầm."""
        s1 = self.dai if s1 is None else s1
        ss = self.doan(s0, s1, buoc if not self.xa else max(self.dai / 14, 60))
        w = rong / 2
        self.keo(
            dam,
            ss,
            lambda s: [
                (-w, z(s) - 0.05),
                (-w, z(s) - 0.45),
                (-w * 0.5, z(s) - day(s)),
                (w * 0.5, z(s) - day(s)),
                (w, z(s) - 0.45),
                (w, z(s) - 0.05),
            ],
        )
        ben = [(-w + 0.6, -giua / 2), (giua / 2, w - 0.6)] if giua else [(-w + 0.6, w - 0.6)]
        for a, b in ben:
            self.keo(NHUA, ss, lambda s, a=a, b=b: [(a, z(s) - 0.1), (a, z(s) + 0.05), (b, z(s) + 0.05), (b, z(s) - 0.1)])
        go = mau(BT, "D8D6CE")
        for y in (-w + 0.25, w - 0.25) + ((-giua / 2, giua / 2) if giua and not self.xa else ()):
            self.keo(go, ss, lambda s, y=y: [(y - 0.22, z(s) - 0.1), (y - 0.16, z(s) + 0.95), (y + 0.16, z(s) + 0.95), (y + 0.22, z(s) - 0.1)])
        if self.xa:
            return
        for a, b in ben:
            for j in range(1, lan + 1):
                y = a + (b - a) * j / (lan + 1)
                for s in self.doan(s0 + 6, s1 - 12, 24)[:-1]:
                    self.keo(VACH, (s, s + 7), lambda q, y=y: [(y - 0.11, z(q)), (y - 0.11, z(q) + 0.08), (y + 0.11, z(q) + 0.08), (y + 0.11, z(q))])

    def tru_dan(self, m, s, z_day, ngang, doc=1.2, chan=-1.0):
        """Trụ cầu dẫn: thân và xà mũ; z_day là đáy dầm."""
        if z_day < 1.5:
            return
        if self.xa:
            self.tru(m, s, 0, [(doc, ngang * 0.45, chan), (doc, ngang * 0.85, z_day)])
            return
        for y in (-ngang * 0.42, ngang * 0.42):
            self.tru(m, s, y, [(doc, 0.95, chan), (doc, 0.95, z_day - 1.2)])
        self.tru(m, s, 0, [(doc * 1.15, ngang * 0.62, z_day - 1.5), (doc * 1.15, ngang * 0.85, z_day - 0.7), (doc * 1.15, ngang * 0.85, z_day + 0.1)])

    def cap(self, m, a, b, r):
        self.ong(m, a, b, r, n=4)


def doc_doi(giua, z_giua, nua, z0, z1, dai):
    """Trắc dọc: parabol quanh `giua`, rồi dốc đều xuống hai đầu; hai đoạn nối trơn vì cùng độ dốc."""

    def z(s):
        t = s - giua
        L, ze = (giua, z0) if t < 0 else (dai - giua, z1)
        g = 2 * (z_giua - ze) / (2 * L - nua)  # độ dốc đoạn thẳng
        t = abs(t)
        return z_giua - g * t * t / (2 * nua) if t < nua else z_giua - g * nua / 2 - g * (t - nua)

    return z


def cau_thuan_phuoc(xa):
    """Cầu treo dây võng, nhịp 125 + 405 + 125 m, rộng 18 m, trụ tháp 92 m, tĩnh không 27 m."""
    o = Cau(xa, "cau-thuan-phuoc")
    bt, dam, cap_ = mau(BT, "D3D1C8"), mau(KIM, "C9CDCB"), mau(KIM, "E6E4DC")
    G = 1001
    z = doc_doi(G, 31.0, 260, 5.0, 5.4, o.dai)
    o.mat_cau(z, 18, dam, lambda s: 2.4, lan=3)
    for s in o.doan(40, G - 327.5, 45)[:-1] + o.doan(G + 327.5, o.dai - 35, 45)[1:]:
        if not xa or int(s / 45) % 3 == 0:
            o.tru_dan(bt, s, z(s) - 2.4, 14)
    dinh, y_cap = 90.0, 9.6
    vong = lambda s: z(G) + 3.2 + (dinh - z(G) - 3.2) * ((s - G) / 202.5) ** 2
    for h in (-1, 1):
        st = G + h * 202.5
        o.tru(bt, st, 0, [(10, 17, -2), (10, 17, 3.0), (7, 15, 4.0)])
        for y in (-1, 1):
            o.tru(bt, st, y * 12.2, [(3.0, 2.3, 3.8), (2.5, 1.9, z(st)), (2.1, 1.7, 88, -y * 2.6), (2.3, 1.9, 92, -y * 2.6)])
        for zz, w in ((z(st) - 5.5, 12.0), (60, 10.6), (86, 10.0)):
            o.tru(bt, st, 0, [(1.7, w, zz), (1.7, w, zz + 3.4)])
        neo = G + h * 327.5
        o.tru(bt, neo, 0, [(9, 11.5, -2), (7, 11.5, z(neo) - 2.4)])
        for y in (-y_cap, y_cap):
            n = o.n(7, 2)
            bien = [(st + h * 125 * i / n, dinh + (z(neo) + 0.6 - dinh) * (i / n) - 5 * math.sin(math.pi * i / n)) for i in range(n + 1)]
            for (a, za), (b, zb) in zip(bien, bien[1:]):
                o.ong(cap_, o.d(a, y, za), o.d(b, y, zb), 0.32 if not xa else 0.45, n=6)
            if not xa:
                for i in range(1, 12):
                    t = i / 12
                    s = st + h * 125 * t
                    zc = dinh + (z(neo) + 0.6 - dinh) * t - 5 * math.sin(math.pi * t)
                    if zc > z(s) + 1.5:
                        o.cap(cap_, o.d(s, y, zc), o.d(s, y * 0.92, z(s)), 0.08)
    ss = o.doan(G - 202.5, G + 202.5, 14 if not xa else 58)
    for y in (-y_cap, y_cap):
        for a, b in zip(ss, ss[1:]):
            o.ong(cap_, o.d(a, y, vong(a)), o.d(b, y, vong(b)), 0.32 if not xa else 0.45, n=6)
        for s in o.doan(G - 202.5, G + 202.5, 9 if not xa else 50)[1:-1]:
            o.cap(cap_, o.d(s, y, vong(s)), o.d(s, y * 0.92, z(s)), 0.08 if not xa else 0.2)
    return o


def cau_bai_chay(xa):
    """Cầu dây văng một mặt phẳng dây, dài 903 m, rộng 25,3 m, nhịp chính 435 m; trụ tháp cao 90 m trên mặt cầu."""
    o = Cau(xa, "cau-bai-chay")
    bt, cap_ = mau(BT, "D6D4CB"), mau(KIM, "E3D9B8")
    G = o.dai / 2
    z = doc_doi(G, 56.0, 200, 41.0, 41.5, o.dai)
    cao = lambda s: 3.5 + 2.6 * max(0.0, 1 - abs(abs(s - G) - 217.5) / 26)
    o.mat_cau(z, 25.3, bt, cao, lan=2, giua=2.6, buoc=11)
    for h in (-1, 1):
        for s, a in ((217.5 + 129.5, 4.0), (217.5 + 129.5 + 81, 3.0)):
            s = G + h * s
            o.tru(bt, s, 0, [(a * 0.6, 5.5, 0), (a * 0.5, 5.5, z(s) - cao(s) - 1.5), (a * 0.6, 7.0, z(s) - cao(s) + 0.2)])
        st = G + h * 217.5
        zd = z(st)
        o.tru(bt, st, 0, [(11, 13, -2), (11, 13, 3.5), (6.0, 9.0, 5.0)])
        o.tru(bt, st, 0, [(5.0, 7.5, 4.5), (3.6, 5.2, zd - 14), (4.6, 6.8, zd - 5.6)])
        o.tru(bt, st, 0, [(3.4, 1.35, zd - 1), (2.8, 1.2, zd + 34), (2.2, 1.15, zd + 88), (1.7, 1.0, zd + 90)])
        n = o.n(26, 6)
        for k in (-1, 1):
            xa_nhat = 211 if k * h < 0 else 125
            for i in range(n):
                t = (i + 1) / n
                s = st + k * (13 + (xa_nhat - 13) * t)
                zt = zd + 38 + 48 * t
                for y in (-0.55, 0.55) if not xa else (0,):
                    o.cap(cap_, o.d(st + k * 1.9, y * 0.7, zt), o.d(s, y, z(s) + 0.2), 0.13 if not xa else 0.3)
    return o


def cau_thi_nai(xa):
    """Cầu vượt đầm Thị Nại: phần chính 2.477 m, 54 nhịp, rộng 14,5 m; năm nhịp giữa đúc hẫng, lớn nhất 120 m."""
    o = Cau(xa, "cau-thi-nai")
    bt = mau(BT, "CFCDC4")
    G = o.dai / 2
    z = doc_doi(G, 23.0, 320, 3.6, 7.0, o.dai)
    lon = [G - 260, G - 180, G - 60, G + 60, G + 180, G + 260]
    cao = lambda s: 2.1 if abs(s - G) > 262 else 2.4 + 3.6 * max(0.0, 1 - min(abs(s - q) for q in lon[1:-1]) / 52) ** 1.7
    if xa:
        o.mat_cau(z, 14.5, bt, cao, buoc=60)
    else:
        for a, b, d in ((0, G - 270, 45), (G - 270, G + 270, 10), (G + 270, o.dai, 45)):
            o.mat_cau(z, 14.5, bt, cao, lan=1, buoc=d, s0=a, s1=b)
    for s in lon:
        day = z(s) - cao(s)
        o.tru(bt, s, 0, [(5, 8, -1.5), (5, 8, 1.5), (1.7, 3.6, 1.9), (1.7, 3.9, day + 0.1)])
    dan = [G - 260 - 40 * i for i in range(1, 29)] + [G + 260 + 40 * i for i in range(1, 29)]
    for s in dan:
        if 8 < s < o.dai - 8 and (not xa or int(abs(s - G) / 40) % 4 == 0):
            o.tru_dan(bt, s, z(s) - 2.1, 11.5, 0.9)
    return o


def cau_bach_dang(xa):
    """Cầu dây văng ba trụ tháp chữ H, bốn nhịp dây văng; tháp giữa 99,74 m, hai tháp biên 94,5 m; rộng 25 m, tĩnh không 48,8 m."""
    o = Cau(xa, "cau-bach-dang")
    bt, cap_ = mau(BT, "D9D7CF"), mau(KIM, "E9C24A")
    G, T = 1483, (1241, 1483, 1725)
    z = doc_doi(G, 52.0, 330, 4.0, 4.4, o.dai)
    cao = lambda s: 2.8
    if xa:
        o.mat_cau(z, 25, bt, cao, giua=1.4)
    else:
        for a, b, d in ((0, G - 360, 50), (G - 360, G + 360, 20), (G + 360, o.dai, 50)):
            o.mat_cau(z, 25, bt, cao, lan=2, giua=1.4, buoc=d, s0=a, s1=b)
    for s in o.doan(50, G - 352, 50) + o.doan(G + 352, o.dai - 50, 50):
        if not xa or int(s / 50) % 5 == 0:
            o.tru_dan(bt, s, z(s) - 2.8, 19, 1.3)
    for st in T:
        zd, dinh = z(st), 99.74 if st == G else 94.5
        o.tru(bt, st, 0, [(12, 23, -2), (12, 23, 3), (9, 21, 4)])
        for y in (-1, 1):
            o.tru(bt, st, y * 15.2, [(4.0, 2.6, 3.8), (3.2, 2.0, zd - 4), (2.7, 1.8, dinh - 3), (2.9, 2.0, dinh)])
        for zz in (zd - 7, zd + (dinh - zd) * 0.55):
            o.tru(bt, st, 0, [(2.0, 14.5, zz), (2.0, 14.5, zz + 3.4)])
        n = o.n(14, 3)
        for k in (-1, 1):
            het = 104 if (st == T[0] and k < 0) or (st == T[2] and k > 0) else 116
            for i in range(n):
                t = (i + 1) / n
                s = st + k * (11 + (het - 11) * t)
                zt = zd + (dinh - zd) * (0.42 + 0.50 * t)
                for y in (-1, 1):
                    o.cap(cap_, o.d(st + k * 2.6, y * 14.6, zt), o.d(s, y * 12.2, z(s) + 0.2), 0.12 if not xa else 0.28)
    return o


def cau_ham_rong(xa):
    """Cầu dàn thép hai nhịp, trụ giữa bê tông; đường sắt chạy trong lòng dàn, hai bên là đường bộ, rộng khoảng 17 m."""
    o = Cau(xa, "cau-ham-rong")
    thep, bt, ray, go = mau(KIM, "7C8784"), mau(BT, "B9B5AA"), mau(KIM, "6B5A4E"), mau(GO, "5E4B3C")
    L, H, w = o.dai, 11.0, 2.9
    # Mố và trụ.
    for s, a in ((3, 3.0), (L - 3, 3.0)):
        o.tru(bt, s, 0, [(a, 9.0, -2), (a, 9.0, 7.9)])
    o.tru(bt, L / 2, 0, [(4.2, 9.2, -2), (4.2, 9.2, 1.2), (2.6, 7.6, 1.8), (2.3, 7.2, 7.9)])
    hop = lambda s0, s1, y0, y1, z0, z1, m=thep: o.keo(m, (s0, s1), lambda s: [(y0, z0), (y0, z1), (y1, z1), (y1, z0)])
    for y in (-1, 1):
        a, b = sorted((y * 3.6, y * 8.4))
        hop(0, L, a, b, 8.6, 9.1, bt)
        hop(0, L, a + 0.3, b - 0.3, 9.05, 9.22, NHUA)
        hop(0, L, y * 8.35 - 0.08, y * 8.35 + 0.08, 10.1, 10.25)
        if not xa:
            hop(0, L, y * 8.35 - 0.05, y * 8.35 + 0.05, 9.6, 9.68)
            for s in o.doan(1, L - 1, 3):
                hop(s - 0.06, s + 0.06, y * 8.35 - 0.07, y * 8.35 + 0.07, 9.0, 10.2)
            hop(0, L, y * 0.5 - 0.04, y * 0.5 + 0.04, 9.1, 9.35, ray)
    hop(0, L, -3.4, 3.4, 8.3, 8.75)
    if not xa:
        for s in o.doan(1, L - 1, 1.5):
            hop(s - 0.12, s + 0.12, -1.25, 1.25, 8.75, 9.12, go)
    # Hai nhịp dàn biên song song.
    for a, b in ((6, L / 2 - 1.5), (L / 2 + 1.5, L - 6)):
        n = 10 if not xa else 6
        p = [a + (b - a) * i / n for i in range(n + 1)]
        for y in (-3.3, 3.3):
            q = lambda s, zz, y=y: o.d(s, y, zz)
            hop(a, b, y - 0.3, y + 0.3, 8.2, 8.9)
            hop(p[1], p[-2], y - 0.3, y + 0.3, 8.6 + H - 0.6, 8.6 + H)
            r = 0.26
            o.ong(thep, q(p[0], 8.6), q(p[1], 8.4 + H), 0.34, n=4)
            o.ong(thep, q(p[-1], 8.6), q(p[-2], 8.4 + H), 0.34, n=4)
            for i in range(1, n):
                o.ong(thep, q(p[i], 8.6), q(p[i], 8.4 + H), r * 0.8, n=4)
                if i < n - 1:
                    u, v = (8.4 + H, 8.6) if i < n / 2 else (8.6, 8.4 + H)
                    o.ong(thep, q(p[i], u), q(p[i + 1], v), r, n=4)
        for i in range(1, n):
            o.ong(thep, o.d(p[i], -w, 8.3 + H), o.d(p[i], w, 8.3 + H), 0.2, n=4)
            if not xa and i < n - 1:
                for y in (-1, 1):
                    o.ong(thep, o.d(p[i], -w * y, 8.3 + H), o.d(p[i + 1], w * y, 8.3 + H), 0.12, n=4)
    return o


def phat_linh_ung(xa):
    """Tượng Quan Thế Âm cao 67 m, tòa sen đường kính 35 m. Mặt tượng nhìn ra -Y. Nếp áo và nét mặt là minh họa."""
    o = Khoi(xa)
    trang, da_, toc, xam = mau(VOI, "F2F1EC"), mau(DA, "C9C4B8"), mau(VOI, "E9E7E0"), mau(VOI, "DEDCD3")
    # Bệ hai cấp và lan can.
    o.tron(da_, 0, 0, [(24, 0), (24, 2.2)], 32)
    o.tron(trang, 0, 0, [(19, 2.2), (19, 4.4), (17.2, 4.8)], 32)
    if not xa:
        for i in range(48):
            a = i / 48 * math.tau
            o.cot(xam, 23.4 * math.cos(a), 23.4 * math.sin(a), 0.18, 2.2, 3.4, 5)
    o.bac(da_, -4.5, 4.5, -23, -29, 2.2)
    # Tòa sen: ba lớp cánh.
    o.tron(trang, 0, 0, [(12.5, 4.6), (15.0, 7.0), (14.6, 9.6)], 28)
    for lop, (r0, r1, z0, z1, n) in enumerate(((13.2, 17.5, 4.7, 8.2, 18), (13.4, 16.4, 6.2, 10.4, 18), (12.6, 14.6, 8.0, 11.8, 16))):
        n = o.n(n, 8)
        k = o.n(5, 2)
        for i in range(n):
            a = (i + 0.5 * (lop % 2)) / n * math.tau
            ca, sa = math.cos(a), math.sin(a)
            rows = []
            for j in range(k + 1):
                t = j / k
                b = math.tan(math.pi / n) * r0 * 1.12 * math.sqrt(max(0.0, math.sin(math.pi * (0.18 + 0.80 * t))))
                r = r0 + (r1 - r0) * math.sin(math.pi * 0.62 * t)
                zz = z0 + (z1 - z0) * t
                rows.append([P(ca * (r + e) - sa * f, sa * (r + e) + ca * f, zz) for e, f in ((-0.35, -b), (0.35, -b * 0.55), (0.35, b * 0.55), (-0.35, b))])
            o.vong(trang, rows)
    # Thân: các vòng bầu dục có nếp áo; (z, nửa rộng, nửa dày, lệch y, độ sâu nếp).
    n = o.n(56, 13)
    than = [(10.5, 9.0, 7.6, 0.0, 0.5), (14, 8.4, 6.9, 0.0, 0.62), (20, 7.5, 6.0, 0.1, 0.62), (27, 7.1, 5.5, 0.2, 0.55), (34, 7.3, 5.3, 0.3, 0.45), (40, 7.7, 5.2, 0.3, 0.36), (45, 7.8, 5.0, 0.35, 0.28), (49.5, 7.2, 4.6, 0.4, 0.2), (52.5, 5.6, 3.9, 0.4, 0.12), (54.3, 3.2, 2.9, 0.3, 0.05), (55.6, 2.2, 2.2, 0.1, 0)]
    if xa:
        than = than[::2] + than[-1:]

    def vong_ao(z, a, b, dy, nep):
        out = []
        for i in range(n):
            g = i / n * math.tau
            f = 1 + (0 if xa else nep / 8 * math.sin(g * 14 + z * 0.05) * (0.6 + 0.4 * math.sin(g * 5 + z * 0.11)))
            out.append(P(math.cos(g) * a * f, math.sin(g) * b * f + dy, z))
        return out

    o.vong(trang, [vong_ao(*r) for r in than])
    # Áo choàng phía sau từ đầu xuống lưng, trùm quanh khuôn mặt.
    o.vong(trang, [vong_ao(z, a, b, dy, e) for z, a, b, dy, e in ((44, 6.6, 2.6, 3.2, 0.25), (50, 5.6, 2.8, 2.4, 0.2), (55, 4.0, 2.9, 1.5, 0.12), (59.5, 3.5, 2.9, 1.15, 0.05), (62.6, 2.8, 2.5, 1.0, 0), (64.4, 1.5, 1.5, 0.9, 0))])
    # Đầu, tóc, mũ có hình Phật nhỏ phía trước.
    mat_ = [(54.8, 1.5, 1.5, -0.2), (56.0, 2.1, 2.1, -0.65), (57.6, 2.55, 2.5, -0.8), (59.4, 2.6, 2.55, -0.75), (61.0, 2.3, 2.3, -0.5), (62.0, 1.7, 1.8, -0.2)]
    o.vong(toc, [vong_ao(z, a, b, dy, 0) for z, a, b, dy in mat_])
    o.vong(trang, [vong_ao(z, a, b, dy, 0) for z, a, b, dy in ((61.2, 2.55, 2.5, -0.25), (62.8, 2.2, 2.2, 0.0), (64.6, 1.5, 1.6, 0.2), (66.2, 0.9, 0.95, 0.2), (67.0, 0.25, 0.25, 0.2))])
    if not xa:
        o.phang(xam, [(-1.1, 61.0), (1.1, 61.0), (0.95, 63.0), (0, 64.4), (-0.95, 63.0)], lambda u, v, d: P(u, -2.55 + (v - 61) * 0.30 - d, v), 0, 0.35)
        # Mũi, mắt, môi rất nông: đủ thấy khuôn mặt khi có nắng xiên.
        o.vong(toc, [[P(x, y, z) for x, y in ((-w, -3.1), (w, -3.1), (w * 0.4, -3.1 - e), (-w * 0.4, -3.1 - e))] for z, w, e in ((57.7, 0.42, 0.62), (58.2, 0.36, 0.5), (59.6, 0.18, 0.22))])
        for s in (-1, 1):
            o.hop(xam, s * 0.45, s * 1.35, -3.24, -3.0, 59.15, 59.3)
        o.hop(xam, -0.5, 0.5, -3.32, -3.0, 56.85, 57.05)
    # Tay trái (bên +X khi nhìn từ trước là bên phải ảnh) cầm bình cam lồ, tay phải giơ trước ngực; tay áo rộng rủ xuống.
    for s, khuyu, ban in ((-1, (-7.2, -3.2, 41.5), (-3.6, -6.8, 48.5)), (1, (7.2, -3.0, 41.0), (2.7, -7.0, 41.5))):
        vai = (s * 6.2, -0.4, 49.5)
        o.ong(trang, (s * 4.0, 0.1, 51.6), vai, 1.0, 2.2, n=12)
        o.ong(trang, vai, khuyu, 2.2, 2.1, n=12)
        o.ong(trang, khuyu, tuple(a + (b - a) * 0.72 for a, b in zip(khuyu, ban)), 2.0, 1.55, n=12)
        o.ong(toc, tuple(a + (b - a) * 0.68 for a, b in zip(khuyu, ban)), ban, 0.8, 0.62, n=8)
        rows = []
        for t, r in ((0.0, 1.0), (0.45, 0.85), (1.0, 0.35)):
            cx, cy, cz = (a + (b - a) * 0.45 for a, b in zip(khuyu, ban))
            rows.append([P(cx + s * 0.6 * t + math.cos(g / 10 * math.tau) * 2.3 * r, cy + 1.2 * t + math.sin(g / 10 * math.tau) * 1.9 * r, cz - 0.6 - 13 * t) for g in range(10)])
        o.vong(trang, rows)
    o.ong(toc, (-3.6, -6.8, 48.3), (-3.5, -6.9, 51.0), 0.72, 0.3, n=8)
    if not xa:
        o.tron(trang, 2.4, -7.5, [(0.5, 39.6), (1.05, 40.6), (1.1, 41.8), (0.5, 43.2), (0.42, 44.2), (0.75, 44.8)], 12)
        # Dải áo dọc phía trước.
        for x in (-1.6, 0, 1.6):
            o.vong(xam, [[P(x + e * w, -b - f, z) for e, f in ((-1, -0.4), (1, -0.4), (0.6, 0.22), (-0.6, 0.22))] for z, b, w in ((12.5, 6.9, 0.42), (20, 5.75, 0.34), (28, 5.15, 0.3), (37, 4.85, 0.24))])
    return o


BO_DAO = ((-0.7, -24.4), (0.7, -33.6), (8.7, -33.6), (18.9, -30.5), (17.4, -20.4), (24.7, -8.8), (26.5, 1.0), (26.3, 10.3), (21.8, 17.7), (14.5, 21.0), (10.0, 21.4), (-2.8, 19.1), (-12.1, 14.4), (-17.1, 4.8), (-17.5, -2.6), (-15.0, -12.5))


def den_ngoc_son(xa):
    """Đảo Ngọc với đền Ngọc Sơn, đình Trấn Ba và cầu Thê Húc. z = 0 là mặt hồ; x hướng đông, cầu ở phía +x."""
    o = Khoi(xa)
    ngoi, bo_, do, tuong, da_ = mau(NGOI, "7B4A3A"), mau(VOI, "B9A98F"), mau(GO, "B3261E"), mau(VOI, "D8C08A"), mau(DA, "A39C8C")
    toi, dat_, cay = mau(KINH, "2A2320"), mau(DA, "B7AC95"), mau(CAY, "5F7440")
    N = 2.9  # mặt sân đảo
    # Kè theo đường bờ đảo trong OSM; mỗi vòng co dần về tâm.
    tx, ty = 4.6, -4.0
    dao = lambda co, z: [P(tx + (x - tx) * co, ty + (y - ty) * co, z) for x, y in BO_DAO]
    o.vong(da_, [dao(1.0, -1.5), dao(1.0, 1.1), dao(0.98, 1.2)])
    o.vong(cay, [dao(0.98, 1.0), dao(0.82, N - 0.15), dao(0.79, N - 0.02)])
    song = 0.0 if xa else 0.9

    dao_, den = o, Khoi(xa)
    o.nhe = den.nhe = xa

    def nha(o, cx, cy, a, b, z0, cao, noc, tang2=False):
        """Nhà ba gian: tường, cột son, cửa, mái ngói bốn dốc góc cong."""
        o.hop(da_, cx - a - 0.9, cx + a + 0.9, cy - b - 0.9, cy + b + 0.9, z0 - 0.2, z0 + 0.45)
        z = z0 + 0.45
        o.hop(tuong, cx - a, cx + a, cy - b, cy + b, z, z + cao)
        for s in (-1, 1):
            if not xa:
                for i in range(5):
                    o.cot(do, cx - a + 2 * a * i / 4, cy + s * (b + 0.45), 0.17, z, z + cao, 8)
            f = o.mat(cx, cy + s * b, 0 if s < 0 else 180)
            for u in (-a * 0.5, 0, a * 0.5) if not xa else (0,):
                o.cua(f, u, z, a * (0.36 if not xa else 1.4), cao * 0.78, toi, do if not xa else None)
        o.mai(ngoi, cx, cy, a + 1.5, b + 1.5, z + cao - 0.1, a * 0.62, 0, z + cao + noc, cong=0.7, song=song, bo=bo_, dua=(a, b))
        if tang2:
            z2 = z + cao + noc * 0.72
            o.hop(tuong, cx - a * 0.55, cx + a * 0.55, cy - b * 0.45, cy + b * 0.45, z2 - 1.2, z2 + 1.3)
            o.mai(ngoi, cx, cy, a * 0.55 + 1.2, b * 0.45 + 1.2, z2 + 1.2, a * 0.34, 0, z2 + 3.2, cong=0.6, song=song, bo=bo_, dua=(a * 0.55, b * 0.45))

    # Ba lớp nhà theo nền OSM (khoảng 24 x 25 m, xoay 8,3 độ), cao nhất khoảng 12 m tính từ sân.
    den.hop(dat_, -13, 13, -14, 14.5, N - 0.6, N)
    nha(den, 0, -7.2, 9.6, 2.9, N, 3.4, 2.6)
    nha(den, 0, 0.6, 9.2, 3.5, N, 3.9, 3.0, True)
    nha(den, 0, 9.0, 4.6, 3.4, N, 3.6, 2.6)
    dao_.gop(den, 3.4, 1.4, xoay=8.3)
    # Đình Trấn Ba phía nam: tám cột, hai tầng mái, sát mép nước.
    o = Khoi(xa)
    o.nhe = xa
    cx, cy = 0.0, 0.0
    o.hop(da_, cx - 5.2, cx + 5.2, cy - 5.2, cy + 5.6, 0.2, N)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for r in (3.6, 1.9):
                o.cot(da_ if r > 3 else do, cx + sx * r, cy + sy * r, 0.2, N - 0.3, N + (3.0 if r > 3 else 5.0), 8)
    o.mai(ngoi, cx, cy, 5.0, 5.0, N + 2.9, 2.0, 2.0, N + 4.6, cong=0.7, song=song, bo=bo_, dua=(3.6, 3.6))
    o.mai(ngoi, cx, cy, 2.9, 2.9, N + 5.2, 0.15, 0.15, N + 7.4, cong=0.6, song=song, bo=bo_, dua=(1.9, 1.9))
    dao_.gop(o, 8.8, -24.8, xoay=8.3)
    o = dao_
    # Lầu Đắc Nguyệt ở đầu cầu phía đảo: cổng hai tầng, cửa tròn hai bên.
    gx, gy = 20.0, 8.6
    o.hop(da_, 16, 23, gy - 3.4, gy + 3.4, -0.5, N)
    o.hop(tuong, gx - 1.7, gx + 1.7, gy - 2.8, gy + 2.8, N, N + 3.4)
    o.cua(o.mat(gx + 1.7, gy, 90), 0, N, 1.7, 2.7, toi, None, vom=0.85)
    o.cua(o.mat(gx - 1.7, gy, 270), 0, N, 1.7, 2.7, toi, None, vom=0.85)
    o.mai(ngoi, gx, gy, 2.7, 3.7, N + 3.3, 1.7, 1.9, N + 4.3, cong=0.5, song=song, bo=bo_, dua=(1.7, 2.8))
    o.hop(tuong, gx - 1.3, gx + 1.3, gy - 1.6, gy + 1.6, N + 4.0, N + 6.0)
    if not xa:
        for h in (90, 270):
            f = o.mat(gx + (1.3 if h == 90 else -1.3), gy, h)
            o.tam(do, f, 0, N + 4.35, 1.3, 1.3, -0.05, 0.1, 0.65)
    o.mai(ngoi, gx, gy, 2.2, 2.5, N + 5.9, 0.12, 1.2, N + 7.4, cong=0.6, song=song, bo=bo_, dua=(1.3, 1.6))
    # Cầu Thê Húc: 15 nhịp, 16 đôi cột, vồng lên ở giữa, dài 46 m theo OSM.
    x0, L, w = 22.6, 46.0, 1.3
    zc = lambda t: 2.9 + 0.9 * math.sin(math.pi * t) + 0.5 * t
    yc = lambda t: gy - 4.5 * t
    n = 15 if not xa else 5
    q = [(x0 + L * i / n, yc(i / n), zc(i / n)) for i in range(n + 1)]
    for a, b in zip(q, q[1:]):
        for m, y0, y1, d0, d1 in ((mau(GO, "8C3B2A"), -w, w, -0.16, 0.0), (do, -w - 0.12, -w + 0.06, -0.42, 0.02), (do, w - 0.06, w + 0.12, -0.42, 0.02), (do, -w - 0.09, -w + 0.05, 0.86, 1.0), (do, w - 0.05, w + 0.09, 0.86, 1.0), (do, -w - 0.05, -w + 0.02, 0.42, 0.5), (do, w - 0.02, w + 0.05, 0.42, 0.5))[: 5 if xa else 7]:
            o.vong(m, [[P(p[0], p[1] + y, p[2] + d) for y, d in ((y0, d0), (y0, d1), (y1, d1), (y1, d0))] for p in (a, b)])
        if not xa:
            for j in range(6):
                t = j / 6
                for s in (-1, 1):
                    o.ong(do, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + s * (w + 0.02), a[2] + (b[2] - a[2]) * t), (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + s * (w + 0.02), a[2] + (b[2] - a[2]) * t + 0.9), 0.045, n=4)
    for p in q:
        for s in (-1, 1):
            o.cot(do, p[0], p[1] + s * (w - 0.1), 0.16 if not xa else 0.2, -1.5, p[2] + (1.12 if not xa else 0), 8 if not xa else 4)
        if xa:
            continue
        o.hop(do, p[0] - 0.12, p[0] + 0.12, p[1] - w - 0.25, p[1] + w + 0.25, p[2] - 0.62, p[2] - 0.4)
    return o


MAU = {
    "den-ngoc-son": den_ngoc_son,
    "phat-linh-ung": phat_linh_ung,
    "cau-thuan-phuoc": cau_thuan_phuoc,
    "cau-bai-chay": cau_bai_chay,
    "cau-thi-nai": cau_thi_nai,
    "cau-bach-dang": cau_bach_dang,
    "cau-ham-rong": cau_ham_rong,
}

"""Danh thắng miền Bắc, phần hai (và Nghệ An). Mỗi hàm nhận `xa` và trả về một Khoi; số đo và nguồn ghi ở vi_tri.py."""

import json
import math
import os
import random

from khoi import CAY, DA, GACH, KIM, KINH, NGOI, VAI, VOI, Khoi, P, mau
from mathutils import Vector, noise
from mathutils.geometry import delaunay_2d_cdt
from mau_bac import (
    CO_XANH,
    GO_DO,
    GO_NAU,
    GO_TOI,
    KEM,
    NGOI_DO,
    NGOI_SAM,
    SAN_DA,
    SAN_GACH,
    TOI,
    TRANG,
    XAM,
    nha_co,
)

DONG = mau(KIM, "54453A")


def nguoi(o, m, x, y, z, h, dang=0.12, nghieng=0.0, tay=()):
    """Tượng người đơn giản cao h: hai chân, thân, đầu; `tay` là danh sách (khuỷu, bàn tay) tính theo tỉ lệ h từ vai."""
    q = lambda a, b, c: (x + a * h, y + b * h, z + c * h)
    hong, vai = (nghieng * 0.4, 0, 0.5), (nghieng, 0, 0.8)
    for s in (-1, 1):
        goi = (s * dang * 0.65 + nghieng * 0.2, -0.03, 0.27)
        o.ong(m, q(s * dang, 0, 0), q(*goi), h * 0.045, h * 0.055)
        o.ong(m, q(*goi), q(hong[0] + s * 0.045, 0, 0.51), h * 0.055, h * 0.07)
        o.hop(
            m,
            x + (s * dang - 0.04) * h,
            x + (s * dang + 0.04) * h,
            y - 0.1 * h,
            y + 0.04 * h,
            z,
            z + 0.04 * h,
        )
    o.ong(m, q(*hong), q(nghieng * 0.8, 0, 0.68), h * 0.095, h * 0.115)
    o.ong(m, q(nghieng * 0.8, 0, 0.67), q(*vai), h * 0.115, h * 0.085)
    o.ong(m, q(vai[0], 0, 0.8), q(vai[0], 0, 0.88), h * 0.04)
    o.tron(
        m,
        *q(nghieng * 1.05, 0, 0)[:2],
        [
            (h * a, z + h * b)
            for a, b in ((0.03, 0.855), (0.056, 0.885), (0.06, 0.93), (0.045, 0.975), (0.012, 1.0))
        ],
        10,
    )
    for s, (k, b) in zip((-1, 1), tay):
        v = (vai[0] + s * 0.1, 0, 0.79)
        o.ong(m, q(*v), q(v[0] + k[0], k[1], v[2] + k[2]), h * 0.042, h * 0.035)
        o.ong(m, q(v[0] + k[0], k[1], v[2] + k[2]), q(v[0] + b[0], b[1], v[2] + b[2]), h * 0.035, h * 0.028)


def cao_bang(xa):
    """Chùa Phật Tích Trúc Lâm Bản Giốc: chính điện 32,9 x 11,6 m, nhà hai tầng mái phía trước, nhà ngang."""
    o = Khoi(xa)
    o.nhe = True
    o.hop(SAN_GACH, -31.5, 18, -27, 7, 0, 0.6)
    nha_co(o, 0, 0, 14.6, 4.6, 0.6, 4.6, 4.6, NGOI_DO, TRANG, dua=1.8, cong=1.0, gian=7, song=0.4)
    # Nhà hai tầng mái.
    o.hop(SAN_DA, -4.8, 10.6, -22.4, -11.4, 0.6, 1.2, 0.05)
    o.hop(KEM, -2, 7.8, -20, -13.8, 1.2, 5)
    for i in range(4):
        for y in (-21.6, -12.2):
            o.cot(GO_DO, -3.6 + i * 4.33, y, 0.22, 1.2, 5, 8)
    f = o.mat(2.9, -20, 0)
    o.day_cua(f, (-3.2, 0, 3.2), 1.2, 2.4, 3, GO_TOI, GO_DO)
    o.mai(NGOI_DO, 2.9, -16.9, 8.4, 6.2, 4.7, 4.6, 2.9, 6.9, 0.9, song=0.4, bo=TRANG, dua=(6, 4))
    o.hop(GO_DO, -1.3, 7.1, -19.4, -14.4, 6.6, 8.6)
    if not xa:
        o.day_cua(o.mat(2.9, -19.4, 0), (-2.8, 0, 2.8), 7, 1.8, 1.2, GO_TOI, KEM)
    o.mai(NGOI_DO, 2.9, -16.9, 6.2, 4.4, 8.4, 3.6, 0, 11.6, 0.9, song=0.4, bo=TRANG, dua=(4.2, 2.5))
    # Nhà ngang bên hông.
    t = Khoi(xa)
    t.nhe = True
    nha_co(t, 0, 0, 11, 5.0, 0.6, 3.8, 3.8, NGOI_DO, TRANG, dua=1.4, cong=0.8, gian=5, song=0.4)
    o.gop(t, -24.3, -10.7, 0, 90)
    for a, b in (
        ((-31.3, -26.8), (-6, -26.8)),
        ((12, -26.8), (17.8, -26.8)),
        ((17.8, -26.8), (17.8, 6.8)),
        ((-31.3, -26.8), (-31.3, 6.8)),
    ):
        o.lan_can(TRANG, a, b, 0.6, 1.0, 2.2, 0.2)
    return o


def dien_bien(xa):
    """Tượng đài Chiến thắng Điện Biên Phủ: bệ 3,6 m ba tầng chữ nhật xếp chéo, tượng đồng 12,6 m."""
    o = Khoi(xa)
    for i, (a, b, g) in enumerate(((8.7, 5.5, 0), (7.4, 4.7, 5), (6.2, 4.0, -4))):
        t = Khoi(xa)
        t.hop(XAM if i % 2 else SAN_DA, -a, a, -b, b, i * 1.2, (i + 1) * 1.2, 0.08)
        o.gop(t, xoay=g)
    z = 3.6
    # Ba chiến sĩ chung lưng; người bên trái nâng em bé cầm hoa, người giữa giương cờ.
    nguoi(
        o,
        DONG,
        -2.1,
        -0.5,
        z,
        7.6,
        0.19,
        0.03,
        (((-0.12, -0.05, 0.12), (-0.04, -0.05, 0.27)), ((0.12, -0.08, -0.12), (0.2, -0.1, -0.02))),
    )
    nguoi(
        o,
        DONG,
        1.9,
        -0.7,
        z,
        7.8,
        0.2,
        -0.04,
        (((-0.13, -0.08, -0.1), (-0.2, -0.12, 0.02)), ((0.14, 0, 0.08), (0.12, 0, 0.26))),
    )
    nguoi(
        o,
        DONG,
        0.1,
        1.2,
        z,
        8.0,
        0.18,
        0.0,
        (((-0.14, 0, 0.05), (-0.2, 0, 0.18)), ((0.13, 0, 0.1), (0.16, 0, 0.26))),
    )
    nguoi(
        o,
        DONG,
        -2.4,
        -0.4,
        z + 7.3,
        3.2,
        0.12,
        0.0,
        (((-0.1, -0.05, 0.12), (-0.12, -0.05, 0.3)), ((0.12, -0.05, 0.02), (0.18, -0.05, 0.12))),
    )
    # Lá cờ Quyết chiến Quyết thắng vút lên bên phải.
    o.ong(DONG, (1.0, 1.0, z + 5.0), (3.5, 1.0, z + 12.55), 0.14, 0.1)
    n = o.n(8, 3)
    top = lambda t: P(3.45 - 3.6 * t, 1.0 + 0.45 * math.sin(t * 5), 0)
    for i in range(n):
        q = []
        for t in (i / n, (i + 1) / n):
            c = top(t)
            zt, zb = z + 12.5 - 2.9 * t, z + 8.7 - 2.6 * t
            q.append([P(c[4], c[5] + d, zz) for zz in (zb, zt) for d in (-0.16, 0.16)])
        a, b = q
        o.add(
            a + b, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6), (0, 4, 5, 1)], DONG
        )
    return o


def lai_chau(xa):
    """Trung tâm Hội nghị Văn hóa tỉnh Lai Châu: nền vuông 64 m có bốn khối góc xoay 45 độ. Mặt đứng và mái là minh họa."""
    o = Khoi(xa)
    tuong, de, mai = mau(VOI, "E4DDCB"), mau(DA, "A79D8C"), mau(NGOI, "9C4B38")
    kinh = mau(KINH, "3C5666")
    o.hop(de, -33.5, 33.5, -33.5, 33.5, 0, 1.2)
    o.hop(tuong, -31.6, 31.6, -31.4, 31.4, 1.2, 16.2)
    o.hop(TRANG, -32.3, 32.3, -32.1, 32.1, 15.6, 16.8, 0.1)
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        f = o.mat(math.sin(a) * 31.6, -math.cos(a) * 31.4, h)
        for i in range(o.n(13, 5)):
            u = (i - (o.n(13, 5) - 1) / 2) * o.n(4.1, 10.5)
            if h == 0 and abs(u) < 11:
                continue
            o.tam(kinh, f, u, 2.4, o.n(2.6, 7), 12, -0.05, 0.1)
            if not xa:
                for z in (5.2, 8.7, 12.0):
                    o.tam(tuong, f, u, z, 2.8, 0.8, -0.05, 0.22)
                o.tam(TRANG, f, u + 2.05, 1.2, 0.6, 14.4, -0.05, 0.55)
    for x in (-1, 1):
        for y in (-1, 1):
            t = Khoi(xa)
            t.hop(de, -2.4, 2.4, -2.4, 2.4, 0, 18.2, 0.1)
            t.mai(mai, 0, 0, 3.1, 3.1, 18.2, 0.1, 0.1, 20.4, dua=(2.4, 2.4))
            o.gop(t, x * 31.8, y * 31.6, 0, 45)
    # Sảnh trước có hàng cột và khối hội trường nhô lên giữa mái.
    o.hop(TRANG, -13, 13, -36.5, -31, 13.4, 15.2, 0.1)
    for i in range(6):
        o.cot(TRANG, -11.5 + i * 4.6, -35.3, 0.65, 1.2, 13.4, 12)
    o.tam(kinh, o.mat(0, -31.4, 0), 0, 1.3, 21, 11, -0.05, 0.12)
    o.bac(SAN_DA, -13, 13, -33.5, -41.5, 1.2)
    o.hop(tuong, -19, 19, -17, 21, 16.2, 20.5)
    o.mai(mai, 0, 2, 21.5, 21.5, 20.3, 6, 6, 25, song=0.8, bo=TRANG, bo_r=0.25, dua=(19, 19))
    o.hop(TRANG, -6, 6, -4, 8, 24.8, 25.6)
    return o


def thai_nguyen(xa):
    """Bảo tàng Văn hóa các dân tộc Việt Nam: khối chính nền chữ T 78,3 m, mặt tiền ốp đá hồng có hàng cột."""
    o = Khoi(xa)
    hong, dam, nhat = mau(DA, "C29A8C"), mau(DA, "94695E"), mau(DA, "D9BDB0")
    kinh = mau(KINH, "2F3D46")
    z = 2.4
    o.hop(SAN_DA, -39.6, 39.6, -18, -0.8, 0, z)
    o.hop(SAN_DA, -12, 16.2, -1, 18, 0, z)
    o.hop(hong, -39, 39, -16.4, -1.6, z, 9.6)
    o.hop(hong, -11.6, 15.7, -1.8, 17.4, z, 10.4)
    o.hop(hong, -13.5, 13.5, -14.6, -1.2, z, 12.6)
    for x0, x1, y0, y1, h in (
        (-39.4, 39.4, -16.8, -1.2, 9.3),
        (-14.2, 14.2, -18.2, -0.9, 12.3),
        (-12, 16.1, -2, 17.8, 10.1),
    ):
        o.hop(nhat, x0, x1, y0, y1, h, h + 1.0, 0.1)
    # Sảnh cột.
    for i in range(6):
        x = -12.6 + i * 5.04
        o.hop(hong, x - 0.6, x + 0.6, -18.0, -17.0, z, 12.4, 0.08)
    o.hop(hong, -13.7, 13.7, -18.0, -14.5, 10.6, 12.4)
    o.tam(kinh, o.mat(0, -16.4, 0), 0, z, 24.5, 7.4, -0.05, 0.1)
    if not xa:
        for i in range(-4, 5):
            o.tam(dam, o.mat(0, -16.4, 0), i * 2.75, z, 0.25, 7.4, 0, 0.2)
        o.tam(mau(VAI, "B22A25"), o.mat(0, -18.0, 0), 0, 10.95, 17, 0.9, 0, 0.08)
    for s in (-1, 1):
        f = o.mat(s * 26.5, -16.4, 0)
        for i in range(o.n(8, 3)):
            u = (i - (o.n(8, 3) - 1) / 2) * o.n(2.9, 7.6)
            o.tam(kinh, f, u, z + 1.2, o.n(1.3, 3.4), 4.8, -0.05, 0.08)
            if not xa:
                o.tam(nhat, f, u + 1.45, z, 0.5, 6.9, -0.05, 0.35)
        o.tam(kinh, o.mat(s * 39, -9, s * 90), 0, z + 1.2, 9, 4.8, -0.05, 0.08)
        # Tường chắn hai bên bậc.
        o.prism(nhat, [(-18, 0), (-18, z + 0.9), (-24.2, 0.9), (-24.2, 0)], *sorted((s * 14.5, s * 15.7)))
        o.co_(s * 2.2, -9, 13.4, 2.4, 1.6, 0.06, 6)
    o.bac(SAN_DA, -14.5, 14.5, -18, -24, z)
    f = o.mat(2, 17.4, 180)
    o.day_cua(f, [(-9 + 4.5 * i) for i in range(5)], z + 1.2, 1.8, 4.6, kinh, nhat)
    return o


def lang_son(xa):
    """Ga Lạng Sơn: nền 60,7 x 20,1 m theo OSM, tường vàng, mái ngói; mặt đứng minh họa theo lối ga miền Bắc."""
    o = Khoi(xa)
    vang, vien = mau(VOI, "DDB765"), mau(VOI, "F1EBDD")
    kinh = mau(KINH, "3A4C50")
    o.hop(SAN_DA, -30.9, 30.9, -10.6, 14.5, 0, 0.4)
    for x0, x1, y0, y1, h in (
        (-30.2, -12.6, -9.0, 4.0, 4.6),
        (17.2, 30.2, -6.5, 9.8, 4.6),
        (-13, 17.6, -7.4, 10, 8.4),
    ):
        cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        o.hop(vang, x0, x1, y0, y1, 0.4, h)
        o.hop(vien, x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, h - 0.45, h, 0.05)
        o.mai(
            NGOI_DO,
            cx,
            cy,
            a + 0.9,
            b + 0.9,
            h - 0.05,
            a - b * 0.72,
            0,
            h + b * 0.55,
            song=0.4,
            bo=mau(NGOI, "8E4634"),
            dua=(a, b),
        )
        for hg, yy in ((0, y0), (180, y1)):
            f = o.mat(cx, yy, hg)
            k = o.n(max(3, round(a * 2 / 3.0)), 3)
            for i in range(k):
                u = (i - (k - 1) / 2) * (2 * a - 1.6) / k
                o.cua(
                    f, u, 0.4 if h > 5 else 1.3, 1.5, 2.7 if h > 5 else 2.0, kinh, vien, 0.75 if h > 5 else 0
                )
                if h > 5:
                    o.cua(f, u, 5.0, 1.4, 1.9, kinh, vien)
    # Khối giữa nhô ra có đồng hồ.
    o.hop(vang, -7.7, 12.3, -10, -7, 0.4, 9.4)
    o.hop(vien, -8, 12.6, -10.3, -7, 9.0, 9.7, 0.05)
    f = o.mat(2.3, -10, 0)
    o.phang(vang, [(-5, 9.6), (5, 9.6), (3.4, 11.6), (-3.4, 11.6)], f, -1.2, 0.1)
    o.phang(vien, [(-3.7, 11.5), (3.7, 11.5), (3.7, 11.85), (-3.7, 11.85)], f, -1.3, 0.25)
    k = o.n(20, 8)
    for r, m, d in ((0.85, vien, 0.18), (0.68, TRANG, 0.24)):
        o.phang(
            m,
            [(math.cos(i / k * math.tau) * r, 10.55 + math.sin(i / k * math.tau) * r) for i in range(k)],
            f,
            0,
            d,
        )
    o.day_cua(f, (-6.6, -3.3, 0, 3.3, 6.6), 0.4, 2.1, 3.6, kinh, vien, 1.05)
    o.day_cua(f, (-6.6, -3.3, 0, 3.3, 6.6), 5.4, 1.7, 2.4, kinh, vien)
    o.hop(vien, -8.5, 13.1, -12.4, -10, 4.4, 4.7)
    for i in range(6):
        o.cot(vien, -8 + i * 4.12, -12, 0.18, 0, 4.4, 8)
    # Mái che ke ga phía sau.
    o.hop(mau(KIM, "8D9BA0"), -29, 29, 9.9, 14.3, 4.3, 4.55)
    for i in range(o.n(11, 5)):
        x = -28 + i * 56 / (o.n(11, 5) - 1)
        o.cot(mau(KIM, "6E7A7E"), x, 13.6, 0.12, 0.4, 4.3, 6)
    return o


def dao_da(o, q, cao, buoc, hat, lech):
    """Đảo đá vôi: vách gần thẳng đứng quanh đường bờ OSM, chân bị sóng khoét, đỉnh nhấp nhô phủ cây."""
    p = q["p"]
    A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2
    p = p if A > 0 else p[::-1]
    # Chia nhỏ đường bờ.
    ring = []
    for a, b in zip(p, p[1:] + p[:1]):
        n = max(1, round(math.dist(a, b) / buoc)) if not o.xa else 1
        ring += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    n = len(ring)
    xs, ys = [c[0] for c in ring], [c[1] for c in ring]
    pts = list(ring)

    def xa_bo(x, y):
        d = 1e9
        for a, b in zip(p, p[1:] + p[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
            d = min(d, math.hypot(x - a[0] - t * dx, y - a[1] - t * dy))
        return d

    def trong(x, y):
        c = False
        for a, b in zip(p, p[1:] + p[:1]):
            if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                c = not c
        return c

    lon_nhat, y = 1.0, min(ys) + buoc / 2
    trong_ = []
    rng = random.Random(q["osm"])
    while y < max(ys):
        x = min(xs) + buoc / 2
        while x < max(xs):
            u, v = x + rng.uniform(-0.3, 0.3) * buoc, y + rng.uniform(-0.3, 0.3) * buoc
            if trong(u, v):
                d = xa_bo(u, v)
                if d > buoc * 0.42:
                    trong_.append((u, v, d))
                    lon_nhat = max(lon_nhat, d)
            x += buoc
        y += buoc
    pts += [t[:2] for t in trong_]
    # Độ cao: vách ở mép rồi các chỏm; chỏm cao nhất bằng `cao`.
    f = lambda x, y, d: (
        (0.5 + 0.5 * min(1, d / lon_nhat) ** 0.5)
        * (0.7 + 0.75 * noise.noise(Vector((x / hat, y / hat, lech))))
        + 0.1 * noise.noise(Vector((x / hat * 2.7, y / hat * 2.7, lech)))
    )
    ho = [max(0.1, 0.85 * f(x, y, 0)) for x, y in ring] + [f(*t) for t in trong_]
    k = cao / max(ho)
    ho = [h * k for h in ho]
    dt = [(i, (i + 1) % n) for i in range(n)]
    v2, _, tri, goc, _, _ = delaunay_2d_cdt([Vector(c) for c in pts], dt, [list(range(n))], 1, 1e-4)
    hh = [ho[g[0]] if g else cao * 0.4 for g in goc]
    da, dam, la, la2 = (mau(DA, "9A978C"), mau(DA, "77756C"), mau(CAY, "4F6B38"), mau(CAY, "5F7D42"))
    for t in tri:
        c = [Vector((*v2[i], hh[i])) for i in t]
        m = (c[1] - c[0]).cross(c[2] - c[0])
        if m.length < 1e-6:
            continue
        doc = abs(m.z) / m.length
        r = noise.noise(Vector((c[0].x / 9, c[0].y / 9, 3)))
        o.mat_ho(c, da if doc < 0.6 + 0.2 * r else (la if r < 0.05 else la2))
    # Vách: mép trên, thân, ngấn nước, chân khoét vào.
    tam = Vector((sum(xs) / n, sum(ys) / n))
    khoet = min(2.0, lon_nhat * 0.25)

    def vong(i, z, vao):
        a, b, c = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % n])
        d = c - a
        d = Vector((-d.y, d.x)).normalized() if d.length > 1e-6 else (tam - b).normalized()
        s = b + d * vao
        return Vector((s.x, s.y, z))

    for i in range(n):
        j = (i + 1) % n
        tang = lambda i: (
            [vong(i, 0, khoet)]
            + ([vong(i, 1.6, khoet * 0.9), vong(i, 3.0, 0.1)] if not o.xa else [])
            + (
                [
                    vong(
                        i,
                        ho[i] * 0.55,
                        khoet * 0.35 * (1 + noise.noise(Vector((ring[i][0] / 7, ring[i][1] / 7, 9)))),
                    )
                ]
                if not o.xa and ho[i] > 6
                else []
            )
            + [vong(i, ho[i], 0)]
        )
        a, b = tang(i), tang(j)
        if len(a) != len(b):
            a, b = [a[0], a[-1]], [b[0], b[-1]]
        for s in range(len(a) - 1):
            r = noise.noise(Vector((ring[i][0] / 14, ring[i][1] / 14, s * 5)))
            m = dam if s == 0 and not o.xa else (da if r < 0.3 else (la if s else da))
            o.mat_ho([a[s], b[s], b[s + 1]], m)
            o.mat_ho([a[s], b[s + 1], a[s + 1]], m)


def ha_long(xa):
    """Chín đảo quanh Hòn Đỉnh Hương và Hòn Gà Chọi: đường bờ OSM; độ cao từ DEM khi DEM có số hợp lý, còn lại ước tính."""
    o = Khoi(xa)
    ds = json.load(
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dao_ha_long.json"), encoding="utf-8")
    )
    for k, q in enumerate(ds):
        if q["ten"].startswith("Hòn Gà"):
            # Hai khối đá đứng đối nhau, cao chừng 12 m, thắt ở chân.
            xs = [c[0] for c in q["p"]]
            ys = [c[1] for c in q["p"]]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            for s in (-1, 1):
                r = [
                    (2.6, 0),
                    (2.2, 1.6),
                    (4.0, 4.2),
                    (4.6, 7.4),
                    (3.6, 10),
                    (1.6, 11.6 + 0.4 * s),
                    (0.2, 12.0 + 0.4 * s),
                ]
                v = []
                for a, z in r:
                    lech = -s * max(0, z - 5) * 0.28
                    v.append(
                        [
                            P(
                                cx
                                + s * 7.5
                                + lech
                                + math.cos(t / 9 * math.tau)
                                * a
                                * (1.25 + 0.25 * noise.noise(Vector((t * 1.7, z, s)))),
                                cy + math.sin(t / 9 * math.tau) * a * 0.85,
                                z,
                            )
                            for t in range(9)
                        ]
                    )
                o.vong(mau(DA, "8C897E"), v)
                o.tron(
                    mau(CAY, "4F6B38"), cx + s * 7.5 - s * 1.8, cy, [(1.6, 11.3), (1.9, 12.0), (0.9, 12.9)], 7
                )
            continue
        cao = CAO_DAO[q["osm"]]
        buoc = (
            (14.0 if q["dt"] > 1e5 else 8.0 if q["dt"] > 2e4 else 5.0 if q["dt"] > 1000 else 2.6)
            if not xa
            else math.sqrt(q["dt"]) / (5.5 if q["dt"] > 1000 else 2.5)
        )
        dao_da(o, q, cao, buoc, max(12.0, math.sqrt(q["dt"]) / 4.5), k * 7.3)
    return o


# Mét trên mặt nước, theo mã OSM. 59,0 và 20,3 là đỉnh trong DEM; các số khác ước tính theo cỡ đảo vì DEM coi đảo là mặt nước.
CAO_DAO = {
    142109180: 59.0,
    142109171: 52.0,
    142109107: 34.0,
    142109091: 38.0,
    251761303: 24.0,
    251161893: 26.0,
    142109182: 22.0,
    251761304: 9.0,
}


def chua_dau(xa):
    """Chùa Dâu: tiền đường, tháp Hòa Phong ba tầng gạch cao 17 m chân 7 m, tam bảo 28 x 20 m, hậu đường."""
    o = Khoi(xa)
    o.nhe = True
    o.hop(SAN_GACH, -15.5, 15.5, -25, 38, 0, 0.25)
    nha_co(o, 0, -19.5, 13.6, 3.6, 0.25, 2.7, 3.6, dua=1.0, cong=0.6, gian=7, song=0.4, noc_co=0.8)
    # Tháp Hòa Phong.
    gach, vien = mau(GACH, "A4644A"), mau(GACH, "7E4836")
    y = -5.5
    z = 0.25
    o.hop(vien, -3.9, 3.9, y - 3.9, y + 3.9, z, 1.0, 0.05)
    z = 1.0
    for r, h in ((3.4, 5.4), (2.75, 4.4), (2.15, 3.3)):
        o.khoi(gach, 0, y, [(r, r, z), (r * 0.95, r * 0.95, z + h)])
        for i, e in enumerate((0.15, 0.4, 0.65) if not xa else (0.5,)):
            o.hop(
                vien,
                -r - e,
                r + e,
                y - r - e,
                y + r + e,
                z + h - 0.75 + i * 0.25,
                z + h - (0.5 if not xa else 0) + i * 0.25 + 0.01,
            )
        for g in (0, 90, 180, 270):
            a = math.radians(g)
            o.cua(
                o.mat(math.sin(a) * r, y - math.cos(a) * r, g),
                0,
                z + (0 if r > 3 else 0.6),
                1.5 * r / 3.4,
                h * 0.52,
                TOI,
                vien,
                0.75 * r / 3.4,
            )
        z += h
    o.khoi(vien, 0, y, [(2.6, 2.6, z - 0.02), (1.5, 1.5, z + 0.7), (0.8, 0.8, z + 1.2)])
    o.tron(gach, 0, y, [(0.6, z + 1.1), (0.75, z + 1.7), (0.35, z + 2.5), (0.05, z + 2.9)], 8)
    # Tam bảo: hai nếp mái và gian giữa nối (nội công ngoại quốc), hành lang hai bên, hậu đường.
    nha_co(o, 0, 9.0, 9.6, 3.8, 0.25, 3.2, 4.2, dua=1.2, cong=0.8, gian=5, song=0.4)
    nha_co(o, 0, 23.0, 9.6, 3.6, 0.25, 3.2, 4.0, dua=1.2, cong=0.8, gian=5, song=0.4)
    t = Khoi(xa)
    t.hop(KEM, -5, 5, -3, 3, 0, 3.2)
    t.mai_hoi(NGOI_SAM, 0, 0, 5.6, 4.2, 2.95, 6.2, song=0.4, bo=mau(NGOI, "7A4A3A"))
    o.gop(t, 0, 16, 0.4, 90)
    for s in (-1, 1):
        t = Khoi(xa)
        t.hop(KEM, -17.5, 17.5, -1.6, 1.6, 0, 2.6)
        if not xa:
            for i in range(11):
                t.cua(t.mat(0, -1.6, 0), (i - 5) * 3.1, 0, 1.5, 2.1, GO_NAU, GO_TOI)
        t.mai_hoi(NGOI_SAM, 0, 0, 18, 2.4, 2.4, 4.4, song=0.4, bo=mau(NGOI, "7A4A3A"))
        o.gop(t, s * 13, 13, 0.25, -s * 90)
    nha_co(o, 0, 33.5, 14.0, 3.3, 0.25, 2.8, 3.6, dua=1.0, cong=0.6, gian=7, song=0.4, noc_co=0.8)
    return o


def den_hung(xa):
    """Đền Thượng trên núi Nghĩa Lĩnh: nghi môn đá bốn trụ phía trước, tiền tế và hậu cung mái ngói."""
    o = Khoi(xa)
    da, nhat = mau(DA, "A3A39B"), mau(DA, "C4C2B6")
    o.hop(SAN_DA, -10, 10, -10.6, 10, 0, 1.0)
    o.bac(SAN_DA, -3.6, 3.6, -10.6, -14, 1.0)
    # Nghi môn: tường đá, bốn trụ, cửa vòm, bức cuốn phía trên.
    o.hop(da, -8.6, 8.6, -9.2, -8.5, 1.0, 5.4)
    o.hop(nhat, -8.9, 8.9, -9.4, -8.3, 5.2, 5.6, 0.05)
    f = o.mat(0, -9.2, 0)
    o.tam(da, f, 0, 5.5, 7.4, 1.5, -0.6, 0.0, 0.5)
    o.tam(nhat, f, 0, 5.7, 5.2, 0.8, -0.1, 0.12)
    if not xa:  # rồng chầu trên bức cuốn, chỉ gợi dáng
        for s in (-1, 1):
            q = [(s * (0.9 + i * 0.55), -8.9, 7.25 + 0.28 * math.sin(i * 1.7) - i * 0.06) for i in range(8)]
            for a, b in zip(q, q[1:]):
                o.ong(nhat, a, b, 0.14, n=5)
        o.tron(nhat, 0, -8.9, [(0.1, 7.0), (0.42, 7.35), (0.42, 7.6), (0.08, 7.95)], 10)
    o.cua(f, 0, 1.0, 2.9, 3.7, TOI, nhat, 1.45)
    for x in (-8.3, -3.0, 3.0, 8.3):
        o.hop(nhat, x - 0.5, x + 0.5, -9.8, -8.8, 1.0, 6.3, 0.06)
        o.hop(da, x - 0.65, x + 0.65, -9.95, -8.65, 6.1, 6.5, 0.05)
        o.tron(nhat, x, -9.3, [(0.42, 6.5), (0.5, 6.9), (0.18, 7.5), (0.03, 7.9)], 8)
    for s in (-1, 1):
        o.cua(f, s * 5.6, 1.0, 1.5, 2.6, mau(VOI, "D8CDB0"), nhat, 0.75)
    nha_co(o, 0, -3.4, 7.8, 3.6, 1.0, 3.2, 3.8, dua=1.1, cong=0.9, gian=5, bo=nhat, nen=0.3)
    nha_co(o, 4.4, 4.6, 4.2, 3.7, 1.0, 3.2, 3.6, dua=1.0, cong=0.8, gian=3, bo=nhat, nen=0.3)
    o.hop(SAN_DA, -9.6, -0.6, 0.6, 9.6, 1.0, 1.15)
    return o


def bai_dinh(xa):
    """Bảo tháp chùa Bái Đính: 13 tầng bát giác, cao 100 m, đường kính nền 24,6 m theo OSM."""
    o = Khoi(xa)
    tuong, vien, ngoi = mau(GACH, "A97E5E"), mau(DA, "C9BFA9"), mau(NGOI, "5E4336")
    t0 = math.pi / 8
    o.hop(SAN_DA, -18.5, 18.5, -18.5, 18.5, 0, 0.8)
    o.tron(vien, 0, 0, [(13.3, 0.8), (13.3, 2.4)], 8, t0)
    for g in (0, 90, 180, 270):
        t = Khoi(xa)
        t.bac(SAN_DA, -2.6, 2.6, -12, -16.5, 2.4)
        o.gop(t, xoay=g)
    z, H = 2.4, 86.0
    hs = [1.35] + [1 - 0.022 * i for i in range(12)]
    for i in range(13):
        r = 11.0 - 6.0 * (i / 12) ** 1.15
        h = (H - 2.4) * hs[i] / sum(hs)
        o.tron(tuong, 0, 0, [(r, z), (r * 0.985, z + h)], 8, t0)
        # Mái nhô có góc vểnh nhẹ.
        r2, ra = r * 0.96, r + 2.0 - 0.05 * i
        ze = z + h * 0.72
        n = 8 if xa else 32
        ring = []
        for rr, zz, c in (
            (r2, ze - 0.3, 0),
            (ra, ze - 0.35, 0.75),
            (ra, ze - 0.05, 0.75),
            (r2 + 0.5, z + h, 0),
        ):
            v = []
            for k in range(n):
                a = t0 + k / n * math.tau
                m = (k % (n // 8)) / (n // 8)
                s = abs(2 * m - 1)
                can = math.cos(math.pi / 8) / math.cos((m - 0.5) * math.pi / 4)
                v.append(P(math.cos(a) * rr * can, math.sin(a) * rr * can, zz + c * s**4))
            ring.append(v)
        o.vong(ngoi, ring)
        if not xa:
            for k in range(8):
                g = k * 45
                a = math.radians(g)
                R = r * math.cos(math.pi / 8)
                f = o.mat(math.sin(a) * R, -math.cos(a) * R, g)
                if k % 2 == 0:
                    o.cua(f, 0, z + (0 if i == 0 else 0.7), r * 0.26, h * 0.5, TOI, vien, r * 0.13)
                else:
                    o.tam(vien, f, 0, z + 1.0, r * 0.4, h * 0.42, -0.05, 0.1)
                    o.tam(tuong, f, 0, z + 1.2, r * 0.32, h * 0.36, -0.05, 0.16)
            for k in range(8):
                a, b = (t0 + (k + j) * math.pi / 4 for j in (0, 1))
                R = r + 0.55
                if i:
                    o.lan_can(
                        vien,
                        (R * math.cos(a), R * math.sin(a)),
                        (R * math.cos(b), R * math.sin(b)),
                        z + 0.02,
                        0.8,
                        9,
                        0.14,
                    )
        z += h
    # Mái chóp và cột phướn.
    o.tron(ngoi, 0, 0, [(6.2, z - 0.3), (3.2, z + 2.2), (1.3, z + 4.6)], 8, t0)
    v = mau(10, "C99A3B")
    o.tron(v, 0, 0, [(1.3, z + 4.4), (1.7, z + 5.2), (0.6, z + 5.9)], 12)
    for i in range(o.n(6, 2)):
        zz = z + 6 + i * o.n(0.95, 2.8)
        o.tron(v, 0, 0, [(0.3, zz - 0.2), (1.15 - i * o.n(0.13, 0.35), zz + 0.2), (0.3, zz + 0.6)], 12)
    o.ong(v, (0, 0, z + 5), (0, 0, 100.0), 0.25, 0.05)
    return o


def nghe_an(xa):
    """Tượng đài Bác Hồ ở Quảng trường Hồ Chí Minh, Vinh: tượng đá granit đứng trên bệ, tổng 18 m."""
    o = Khoi(xa)
    da, dam, be = mau(DA, "A89C92"), mau(DA, "8C8078"), mau(DA, "B8AEA2")
    for a, b, z0, z1 in ((20, 11, 0, 0.6), (14, 8, 0.6, 1.2), (9, 6, 1.2, 1.8)):
        o.hop(SAN_DA, -a, a, -b, b, z0, z1, 0.05)
    o.khoi(
        be,
        0,
        0,
        [
            (3.4, 3.4, 1.8),
            (3.4, 3.4, 2.3),
            (2.7, 2.7, 2.6),
            (2.4, 2.4, 5.4),
            (2.9, 2.9, 5.6),
            (2.9, 2.9, 6.0),
        ],
    )
    z, h = 6.0, 12.0
    q = lambda s: s * h
    n = 18

    # Áo dài tới gối, quần thẳng, hai tay buông, tay phải cầm mũ.
    def khuc(m, x, y, rows, k=n):
        k = o.n(k, 8)
        o.vong(
            m,
            [
                [
                    P(
                        x + dx + math.cos(i / k * math.tau) * a,
                        y + dy + math.sin(i / k * math.tau) * b,
                        z + zz,
                    )
                    for i in range(k)
                ]
                for a, b, zz, dx, dy in rows
            ],
        )

    for s in (-1, 1):
        khuc(
            da,
            s * q(0.052),
            0,
            [
                (q(0.05), q(0.05), 0.1, 0, 0),
                (q(0.052), q(0.052), q(0.25), 0, 0),
                (q(0.058), q(0.06), q(0.47), 0, 0),
            ],
            12,
        )
        khuc(
            dam,
            s * q(0.055),
            -q(0.02),
            [
                (q(0.045), q(0.085), 0, 0, 0),
                (q(0.045), q(0.08), q(0.025), 0, 0),
                (q(0.03), q(0.035), q(0.045), 0, 0),
            ],
            10,
        )
    khuc(
        da,
        0,
        0,
        [
            (q(0.128), q(0.09), q(0.4), 0, 0),
            (q(0.118), q(0.085), q(0.52), 0, 0),
            (q(0.112), q(0.078), q(0.6), 0, 0),
            (q(0.13), q(0.085), q(0.72), 0, 0),
            (q(0.135), q(0.075), q(0.79), 0, 0),
            (q(0.075), q(0.055), q(0.835), 0, 0),
            (q(0.036), q(0.036), q(0.85), 0, 0),
        ],
    )
    khuc(
        da,
        0,
        -q(0.008),
        [
            (q(0.034), q(0.036), q(0.84), 0, 0),
            (q(0.038), q(0.045), q(0.872), 0, 0),
            (q(0.05), q(0.056), q(0.905), 0, 0),
            (q(0.051), q(0.058), q(0.95), 0, 0),
            (q(0.036), q(0.042), q(0.985), 0, 0),
            (q(0.008), q(0.01), h, 0, 0),
        ],
    )
    o.khoi(da, 0, -q(0.055), [(q(0.008), q(0.012), z + q(0.835)), (q(0.022), q(0.016), z + q(0.88))])
    for s in (-1, 1):
        a, b, c = (
            (s * q(0.125), 0, z + q(0.775)),
            (s * q(0.165), -q(0.005), z + q(0.6)),
            (s * q(0.165), -q(0.045), z + q(0.45)),
        )
        o.ong(da, a, b, q(0.042), q(0.036), 10)
        o.ong(da, b, c, q(0.036), q(0.03), 10)
        o.ong(da, c, (c[0], c[1] - q(0.005), c[2] - q(0.045)), q(0.026), q(0.018), 8)
    if not xa:
        for s in (-1, 1):  # túi áo và nẹp áo
            for zz in (0.5, 0.68):
                o.hop(
                    dam,
                    s * q(0.06) - 0.35,
                    s * q(0.06) + 0.35,
                    -q(0.0905 if zz < 0.6 else 0.083),
                    -q(0.07),
                    z + q(zz),
                    z + q(zz) + 0.07,
                )
    for s in (-1, 1):
        o.hop(CO_XANH, s * 10.5, s * 13.2, -6.8, 6.8, 1.2, 1.7, 0.1)
    return o


MAU = {
    "cao-bang": cao_bang,
    "dien-bien": dien_bien,
    "lai-chau": lai_chau,
    "thai-nguyen": thai_nguyen,
    "lang-son": lang_son,
    "ha-long": ha_long,
    "chua-dau": chua_dau,
    "den-hung": den_hung,
    "bai-dinh": bai_dinh,
    "nghe-an": nghe_an,
}

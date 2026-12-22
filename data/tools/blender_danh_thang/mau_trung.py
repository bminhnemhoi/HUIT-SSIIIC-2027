"""Danh thắng miền Trung và Tây Nguyên. Mỗi hàm nhận `xa` và trả về một Khoi; số đo và nguồn ghi ở vi_tri.py."""

import math

from khoi import BT, DA, DUONG, GACH, GO, GOM, KIM, KINH, NGOI, VOI, Khoi, P, mau
from mau_bac import (
    CO_XANH,
    GO_DO,
    GO_TOI,
    SAN_DA,
    SAN_GACH,
    TOI,
    TRANG,
    XAM,
)

GACH_CHAM, GACH_SAM, GACH_SANG = mau(GACH, "985338"), mau(GACH, "74402F"), mau(GACH, "A8623F")
DA_CHAM = mau(DA, "8A8377")
VANG_LY, XANH_LY = mau(NGOI, "D39A35"), mau(NGOI, "4F7A55")


def ngo_mon(xa):
    o = Khoi(xa)
    o.nhe = True
    gach, da = mau(GACH, "8F7B66"), mau(DA, "A39C8D")
    # Đài chữ U theo nền OSM, cao 5 m, hơi thu vào ở trên.
    # Đặt cân qua trục giữa.
    nen = [
        (-28, -12.1),
        (-13.5, -12.1),
        (-13.5, -3),
        (13.5, -3),
        (13.5, -12.1),
        (28, -12.1),
        (28, 8.4),
        (21.2, 8.4),
        (21.2, 12.7),
        (-21.2, 12.7),
        (-21.2, 8.4),
        (-28, 8.4),
    ]
    vong = [[P(x * k, (y - 0.3) * k + 0.3, z) for x, y in nen] for k, z in ((1.0, 0), (0.975, 4.9))]
    n = len(nen)
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    cap = tessellate_polygon([[Vector((x, y, 0)) for x, y in nen]])
    o.add(
        vong[0] + vong[1],
        [tuple(t) for t in cap]
        + [tuple(n + i for i in t) for t in cap]
        + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
        gach,
    )
    for i in range(n):
        a, b = (tuple(vong[1][j % n][4:6]) for j in (i, i + 1))
        o.lan_can(da, a, b, 4.9, 1.0, 1.5, 0.22)
    # Ba cửa giữa chữ nhật, hai cửa vòm trong cánh.
    f = o.mat(0, -2.98, 0)
    o.cua(f, 0, 0, 3.4, 4.1, TOI, da)
    for s in (-1, 1):
        o.cua(f, s * 6.2, 0, 2.5, 3.5, TOI, da)
        o.cua(o.mat(s * 13.45, -7.4, -s * 90), 0, 0, 2.4, 3.8, TOI, da, 1.2)
        for h, y in ((180, 12.7),):
            o.cua(o.mat(s * 6.2, y, h), 0, 0, 2.5, 3.5, TOI, da)
            o.cua(o.mat(s * 16.5, y, h), 0, 0, 2.4, 3.8, TOI, da, 1.2)
        if not xa:  # ô chữ thọ tròn trên cánh
            k = 16
            o.phang(
                da,
                [
                    (math.cos(i / k * math.tau) * 0.6, 2.9 + math.sin(i / k * math.tau) * 0.6)
                    for i in range(k)
                ],
                o.mat(s * 21, -11.95, 0),
                -0.1,
                0.12,
            )
    o.cua(o.mat(0, 12.7, 180), 0, 0, 3.4, 4.1, TOI, da)
    # Lầu Ngũ Phụng: chín bộ mái, giữa ngói vàng, hai bên ngói xanh. Hai tầng.
    z = 4.9
    o.hop(da, -23.2, 23.2, -1.8, 7.6, z, z + 1.0)
    for s in (-1, 1):
        o.hop(da, s * 14.3, s * 23.2, -10.8, -1.8, z, z + 1.0)
    z += 1.0

    def cot_day(x0, x1, y0, y1, zz, cao, bx, by):
        k, m = max(1, round((x1 - x0) / bx)), max(1, round((y1 - y0) / by))
        for i in range(k + 1):
            for j in range(m + 1):
                if i in (0, k) or j in (0, m):
                    if not xa or (i in (0, k) and j in (0, m)):
                        o.cot(GO_DO, x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * j / m, 0.17, zz, zz + cao, 8)

    cot_day(-22.6, 22.6, -1.2, 7.0, z, 2.7, 2.8, 2.8)
    o.hop(GO_DO, -20.5, 20.5, 1.0, 6.0, z, z + 3.0)
    o.hop(GO_DO, -15.0, 15.0, 1.6, 5.2, z + 3.0, z + 5.0)
    for s in (-1, 1):
        x = sorted((s * 14.9, s * 22.6))
        cot_day(*x, -10.2, -1.2, z, 2.7, 2.6, 2.8)
        o.hop(GO_DO, s * 16.6, s * 21.0, -8.6, 3, z, z + 3.0)
    # Mái tầng dưới: dải liền quanh chữ U.
    song = 0.46
    kw = dict(song=song, bo=TRANG, bo_r=0.13)
    o.mai(VANG_LY, 0, 2.9, 14.6, 5.9, z + 2.5, 13.4, 3.4, z + 3.9, 0.2, dua=(13.9, 4.6), **kw)
    for s in (-1, 1):
        o.mai(XANH_LY, s * 18.75, -1.6, 5.6, 10.4, z + 2.4, 3.2, 8.0, z + 3.8, 0.6, dua=(4.2, 9.2), **kw)
    # Tầng trên.
    o.mai(VANG_LY, 0, 3.4, 8.6, 4.3, z + 5.5, 7.4, 0, z + 9.0, 0.5, dua=(7.4, 2.6), **kw)
    o.hop(GO_DO, -6.6, 6.6, 1.6, 5.2, z + 3.6, z + 5.8)
    for s in (-1, 1):
        o.mai(VANG_LY, s * 11.6, 3.4, 4.6, 3.6, z + 4.7, 3.7, 0, z + 7.4, 0.3, dua=(4, 2.4), **kw)
        o.hop(GO_DO, s * 15.9, s * 21.6, -9.2, -3.6, z + 3.4, z + 5.6)
        o.mai(XANH_LY, s * 18.75, -6.4, 4.2, 4.2, z + 5.0, 1.9, 0, z + 7.9, 0.7, dua=(2.9, 2.9), **kw)
        o.hop(GO_DO, s * 16.6, s * 20.9, -2.4, 5.0, z + 3.4, z + 4.9)
        o.mai(XANH_LY, s * 18.75, 2.0, 3.6, 4.0, z + 4.4, 1.6, 0, z + 6.6, 0.4, dua=(2.2, 2.8), **kw)
    f = o.mat(0, 1.6, 0)
    o.day_cua(f, [(i - 2) * 2.4 for i in range(5)], z + 4.1, 1.5, 1.2, GO_TOI, None)
    return o


def chua_cau(xa):
    o = Khoi(xa)
    go, da, hong, ngoi = mau(GO, "6A3F30"), mau(DA, "8D8374"), mau(VOI, "D98C84"), mau(NGOI, "6D564B")
    trang = mau(GOM, "C9CBC4")
    # Cầu chạy theo x, vồng ở giữa; y từ 0,3 tới 7. Miếu ở phía -y.
    yc, w = 3.65, 1.75
    # Mố và trụ đá có vòm.
    f = o.mat(0, yc - 2.0, 0)
    poly = [(-9.2, 0), (-5.6, 0)]
    vom = lambda c, r, h: [
        (
            c + r * math.cos(math.pi * (1 - i / o.n(8, 4))),
            h * 0.55 + h * 0.45 * math.sin(math.pi * i / o.n(8, 4)),
        )
        for i in range(o.n(8, 4) + 1)
    ]
    for c, r, h in ((-4.2, 1.1, 2.0), (0, 1.7, 2.5), (4.2, 1.1, 2.0)):
        poly += [(c - r, 0), *vom(c, r, h), (c + r, 0)]
    poly += (
        [(5.6, 0), (9.2, 0), (9.2, 2.6)]
        + [(9.2 - 18.4 * i / 12, 2.6 + 0.75 * math.sin(math.pi * i / 12)) for i in range(1, 12)]
        + [(-9.2, 2.6)]
    )
    o.phang(da, poly, f, -4.0, 0)
    san = lambda x: 2.62 + 0.75 * math.sin(math.pi * (x + 9.2) / 18.4)
    n = 6
    for i in range(n + 1):
        x = -6.0 + 12.0 * i / n
        for y in (yc - w, yc + w):
            o.hop(go, x - 0.11, x + 0.11, y - 0.11, y + 0.11, san(x) - 0.2, san(x) + 2.6)
    for y in (yc - w - 0.12, yc + w + 0.12):
        for i in range(n):
            x0, x1 = (-6.0 + 12.0 * k / n for k in (i, i + 1))
            if abs((x0 + x1) / 2) < 1.2 and y < yc:
                continue
            for a in (0.25, 0.85):
                o.add(
                    [P(x, y + d, san(x) + a + h) for h in (0, 0.12) for d in (-0.05, 0.05) for x in (x0, x1)],
                    [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                    go,
                )
            for k in range(o.n(6, 0)):
                x = x0 + (x1 - x0) * (k + 0.5) / 6
                o.hop(go, x - 0.04, x + 0.04, y - 0.04, y + 0.04, san(x) + 0.25, san(x) + 0.9)
    # Mái cầu vồng theo nhịp: các đoạn mái hai dốc nối nhau.
    k = o.n(16, 6)
    for s in (-1, 1):
        rows = []
        for i in range(k + 1):
            x = -7.2 + 14.4 * i / k
            z = 5.0 + 0.85 * math.sin(math.pi * (x + 7.2) / 14.4) ** 0.8 if 0 < i < k else 5.0
            y0, y1 = yc + s * 2.75, yc
            q = [
                (y0, z - 0.12),
                (y0, z),
                ((y0 + y1) / 2, z + 0.75),
                (y1, z + 1.6),
                (y1, z + 1.42),
                ((y0 + y1) / 2, z + 0.6),
            ]
            rows.append([P(x, *c) for c in q])
        o.vong(ngoi, rows)
    pts = [(-7.3 + 14.6 * i / k, yc, 6.68 + 0.85 * math.sin(math.pi * i / k) ** 0.8) for i in range(k + 1)]
    for a, b in zip(pts, pts[1:]):
        o.ong(trang, a, b, 0.17, n=6)
    if not xa:
        for x in (-7.2, -2.4, 0, 2.4, 7.2):
            z = 6.7 + 0.85 * math.sin(math.pi * (x + 7.2) / 14.4) ** 0.8 if abs(x) < 7.1 else 6.7
            o.phang(
                trang,
                [(-0.5, 0), (0.5, 0), (0.28, 0.5), (0.45, 0.85), (0, 0.6), (-0.45, 0.85), (-0.28, 0.5)],
                o.mat(x, yc, 0),
                -0.1,
                0.1,
            )
    # Tường hồng và cổng hai đầu cầu.
    for s in (-1, 1):
        o.hop(hong, s * 7.0, s * 9.2, yc - 2.9, yc - 2.0, 2.6, 5.0)
        o.hop(hong, s * 7.0, s * 9.2, yc + 2.0, yc + 2.9, 2.6, 5.0)
        o.hop(hong, s * 7.0, s * 7.5, yc - 2.9, yc + 2.9, 4.6, 5.9)
        o.prism(
            ngoi,
            [(yc - 3.2, 5.8), (yc + 3.2, 5.8), (yc + 1.2, 6.4), (yc - 1.2, 6.4)],
            *sorted((s * 6.8, s * 7.9)),
        )
        for y in (yc - 2.45, yc + 2.45):
            o.prism(ngoi, [(y - 0.65, 4.95), (y + 0.65, 4.95), (y, 5.45)], *sorted((s * 7.2, s * 9.4)))
    # Miếu Bắc Đế Trấn Vũ: phía -y, dựng trên trụ đá giữa lạch.
    for x in (-3.4, 0, 3.4):
        o.hop(da, x - 0.5, x + 0.5, -6.4, 1.7, 0, 3.0)
    o.hop(da, -4.2, 4.2, -6.9, 1.7, 2.9, 3.35)
    o.hop(go, -3.7, 3.7, -6.3, 1.0, 3.35, 5.7)
    for h, x, y in ((0, 0, -6.3), (90, 3.7, -2.6), (270, -3.7, -2.6)):
        o.day_cua(o.mat(x, y, h), (-1.7, 1.7) if h else (-2.1, 0, 2.1), 3.8, 1.2, 1.4, GO_TOI, GO_DO)
    o.mai(ngoi, 0, -2.7, 4.4, 4.35, 5.5, 2.9, 0, 7.5, 0.4, song=0.3, bo=trang, bo_r=0.12, dua=(3.8, 3.8))
    return o


# ---- Tháp Chăm ----
def vom_lua(o, f, z0, w, h, day):
    """Cửa giả: các lớp vòm hình mũi giáo lồng nhau."""
    lop = (
        ((1.0, 0.45, GACH_SANG), (0.74, 0.62, GACH_CHAM), (0.5, 0.75, GACH_SAM))
        if not o.xa
        else ((1.0, 0.6, GACH_SAM),)
    )
    for k, d, m in lop:
        o.tam(m, f, 0, z0, w * k, h * (0.55 + 0.45 * k), -0.1, day * d, h * 0.42 * k)


def thap_cham(o, cx, cy, r, than, tang, dinh, cua=90, tien_sanh=2.4, ti=0.7, goc=True, day_ngang=1.0):
    """Tháp Chăm vuông: chân đế, thân có trụ áp, cửa giả ba mặt, `tang` tầng thu nhỏ có tháp góc, chóp đá ở độ cao `dinh`.

    r: nửa cạnh thân; than: cao thân; cua: hướng cửa thật.
    """
    rx, ry = r, r * day_ngang
    o.khoi(
        GACH_SAM,
        cx,
        cy,
        [
            (rx + 0.75, ry + 0.75, 0),
            (rx + 0.75, ry + 0.75, than * 0.06),
            (rx + 0.45, ry + 0.45, than * 0.08),
            (rx + 0.45, ry + 0.45, than * 0.14),
            (rx + 0.15, ry + 0.15, than * 0.17),
        ],
    )
    zc = than * 0.86
    o.khoi(GACH_CHAM, cx, cy, [(rx, ry, than * 0.1), (rx * 0.97, ry * 0.97, zc)])
    for i, e in enumerate((0.18, 0.42, 0.68) if not o.xa else (0.5,)):  # diềm nhô dần
        k = 3 if not o.xa else 1
        o.hop(
            GACH_SANG if i % 2 else GACH_CHAM,
            cx - rx - e,
            cx + rx + e,
            cy - ry - e,
            cy + ry + e,
            zc + (than - zc) * i / k,
            zc + (than - zc) * (i + 1) / k + 0.02,
        )
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        rr, w = (ry, rx) if h % 180 == 0 else (rx, ry)
        f = o.mat(cx + math.sin(a) * rr, cy - math.cos(a) * rr, h)
        for u in (-0.9, -0.62, 0.62, 0.9) if not (o.xa and o.nhe) else ():
            o.tam(GACH_SANG, f, u * w, than * 0.15, w * 0.17, zc - than * 0.13, -0.3, 0.28)
        if h == cua:
            g = Khoi(o.xa)
            d = tien_sanh
            ww, hh = w * 0.42, than * 0.56
            g.hop(GACH_CHAM, -ww, ww, -d, 0.3, 0, hh)
            g.hop(GACH_SANG, -ww - 0.2, ww + 0.2, -d - 0.2, 0.3, hh - 0.35, hh)
            ff = g.mat(0, -d, 0)
            g.tam(GACH_SANG, ff, 0, hh - 0.05, ww * 2.0, hh * 0.42, -d, 0.1, hh * 0.4)
            g.cua(ff, 0, than * 0.08, ww * 0.95, hh * 0.72, TOI, DA_CHAM)
            g.bac(DA_CHAM, -ww * 0.8, ww * 0.8, -d, -d - 1.6, than * 0.08)
            o.gop(g, cx + math.sin(a) * rr, cy - math.cos(a) * rr, 0, h)
        else:
            vom_lua(o, f, than * 0.12, w * 0.75, than * 0.62, 0.95)
    z, k = than, 1.0
    cao = [ti**i for i in range(tang)]
    tong = (dinh - than) * 0.84
    for i in range(tang):
        hh = tong * cao[i] / sum(cao)
        k0, k = k, k * ti
        x1, y1 = rx * k, ry * k
        o.khoi(
            GACH_CHAM,
            cx,
            cy,
            [
                (rx * k0 * 0.92, ry * k0 * 0.92, z - 0.05),
                (rx * k0 * 0.9, ry * k0 * 0.9, z + hh * 0.12),
                (x1 * 1.04, y1 * 1.04, z + hh * 0.14),
                (x1, y1, z + hh * 0.72),
                (x1 * 1.14, y1 * 1.14, z + hh * 0.78),
                (x1 * 1.14, y1 * 1.14, z + hh),
            ],
        )
        for h in (0, 90, 180, 270):
            a = math.radians(h)
            rr, w = (y1, x1) if h % 180 == 0 else (x1, y1)
            f = o.mat(cx + math.sin(a) * rr, cy - math.cos(a) * rr, h)
            if not o.xa or (i == 0 and not o.nhe):
                vom_lua(o, f, z + hh * 0.12, w * 0.85, hh * 0.85, 0.5 * k)
        if goc and not (o.xa and o.nhe and i):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    q = min(rx, ry) * k0 * 0.17
                    x, y = cx + sx * rx * k0 * 0.86, cy + sy * ry * k0 * 0.86
                    o.khoi(
                        GACH_SANG,
                        x,
                        y,
                        [
                            (q, q, z - 0.05),
                            (q, q, z + hh * 0.34),
                            (q * 1.25, q * 1.25, z + hh * 0.36),
                            (q * 1.2, q * 1.2, z + hh * 0.44),
                            (q * 0.6, q * 0.6, z + hh * 0.5),
                            (q * 0.12, q * 0.12, z + hh * 0.72),
                        ],
                    )
        z += hh
    # Chóp đá hình búp sen.
    q = min(rx, ry) * k
    o.khoi(GACH_CHAM, cx, cy, [(q * 0.95, q * 0.95, z - 0.05), (q * 0.55, q * 0.55, z + (dinh - z) * 0.35)])
    o.tron(
        DA_CHAM,
        cx,
        cy,
        [
            (q * 0.55, z + (dinh - z) * 0.3),
            (q * 0.62, z + (dinh - z) * 0.5),
            (q * 0.4, z + (dinh - z) * 0.8),
            (0.03, dinh),
        ],
        8,
        math.pi / 8,
    )


def thap_khmer(o, cx, cy, r, than, dinh, cua=90):
    """Tháp kiểu Tháp Đôi: thân vuông, bộ mái cong nhiều lớp khối gạch thu dần, không có tháp góc nhỏ."""
    o.khoi(
        DA_CHAM,
        cx,
        cy,
        [(r + 0.8, r + 0.8, 0), (r + 0.8, r + 0.8, 0.7), (r + 0.4, r + 0.4, 0.9), (r + 0.4, r + 0.4, 1.5)],
    )
    o.khoi(GACH_CHAM, cx, cy, [(r, r, 1.4), (r * 0.97, r * 0.97, than - 1.2)])
    for i, e in enumerate((0.2, 0.5, 0.35) if not o.xa else (0.4,)):
        n = 3 if not o.xa else 1
        o.hop(
            (GACH_SANG, DA_CHAM, GACH_CHAM)[i],
            cx - r - e,
            cx + r + e,
            cy - r - e,
            cy + r + e,
            than - 1.3 + 1.3 * i / n,
            than - 1.3 + 1.3 * (i + 1) / n + 0.02,
        )
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        f = o.mat(cx + math.sin(a) * r, cy - math.cos(a) * r, h)
        for u in (-0.86, 0.86):
            o.tam(GACH_SANG, f, u * r, 1.4, r * 0.24, than - 2.6, -0.3, 0.22)
        g = Khoi(o.xa)
        w, hh, d = r * 0.46, than * 0.62, 1.3 if h == cua else 0.8
        g.hop(GACH_CHAM, -w, w, -d, 0.3, 0.8, hh)
        ff = g.mat(0, -d, 0)
        g.tam(GACH_SANG, ff, 0, hh - 0.05, w * 2.3, than * 0.24, -d, 0.12, than * 0.23)
        g.cua(ff, 0, 1.4, w * 0.9, hh * 0.62, TOI if h == cua else GACH_SAM, DA_CHAM)
        o.gop(g, cx + math.sin(a) * r, cy - math.cos(a) * r, 0, h)
    # Mái: các lớp gạch thu theo đường cong, có gờ góc.
    n = o.n(9, 4)
    H = dinh - than
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        q0, q1 = (r * 0.98 * math.sqrt(max(0.0, 1 - (t * 0.93) ** 2.1)) for t in (t0, t1))
        z0, z1 = than + H * t0, than + H * t1
        o.khoi(
            GACH_CHAM if i % 2 else GACH_SAM,
            cx,
            cy,
            [
                (q0, q0, z0 - 0.02),
                (q0 * 0.985, q0 * 0.985, z0 + (z1 - z0) * 0.72),
                (min(q0, q1 * 1.02), min(q0, q1 * 1.02), z1),
            ],
        )
        if not o.xa and i < n - 1:
            for h in (0, 90, 180, 270):
                a = math.radians(h)
                f = o.mat(cx + math.sin(a) * q0, cy - math.cos(a) * q0, h)
                for u in (-0.92, -0.46, 0, 0.46, 0.92):
                    o.tam(
                        GACH_SANG,
                        f,
                        u * q0 * 0.93,
                        z0,
                        q0 * 0.17,
                        (z1 - z0) * 1.05,
                        -0.4,
                        0.13,
                        (z1 - z0) * 0.3,
                        4,
                    )


def thap_nhan(xa):
    o = Khoi(xa)
    o.hop(SAN_GACH, -10, 10, -10, 10, 0, 0.35)
    t = Khoi(xa)
    thap_cham(t, 0, 0, 5.0, 11.6, 3, 23.2, cua=0, tien_sanh=1.6, ti=0.7)
    return o.gop(t, 0, 0, 0.3)


def thap_doi(xa):
    o = Khoi(xa)
    for x, r, than, dinh in THAP_DOI:
        thap_khmer(o, x, 0, r, than, dinh, cua=0)
    return o


# Tâm hai nền trong Overture cách nhau 11,2 m theo trục bắc - nam; tháp lớn ở phía bắc (+x khi mặt trước nhìn đông).
THAP_DOI = ((5.6, 4.3, 11.5, 20.0), (-5.6, 3.6, 10.0, 18.0))


def kon_tum(xa):
    """Nhà thờ gỗ: thân nâu đen, tường trắng, mái ngói, mặt tiền giật bốn cấp cao 24 m có hoa hồng. Nền 52,7 x 35,6 m theo OSM."""
    o = Khoi(xa)
    go, dam, tuong, ngoi, kinh = (
        mau(GO, "6B3E26"),
        mau(GO, "3E2418"),
        mau(VOI, "EFE8D6"),
        mau(NGOI, "A0563C"),
        mau(KINH, "5C7C86"),
    )
    o.hop(SAN_DA, -11.5, 11.5, -26.3, 26.3, 0, 1.0)
    o.bac(SAN_DA, -5, 5, -26.3, -28.8, 1.0)
    than = Khoi(xa)
    # Hiên cột chạy hai bên, thân giữa cao hơn (nóc theo x rồi xoay 90 độ).
    than.hop(tuong, -24.8, 25.2, -6.6, 6.6, 1.0, 5.4)
    than.hop(tuong, -24.8, 25.2, -3.9, 3.9, 5.4, 8.6)
    for s in (-1, 1):
        than.prism(ngoi, [(s * 9.6, 4.5), (s * 9.6, 4.72), (s * 3.9, 7.1), (s * 3.9, 6.85)], -25.0, 25.7)
        for i in range(o.n(15, 6)):
            x = -24.2 + 49 * i / (o.n(15, 6) - 1)
            than.hop(go, x - 0.14, x + 0.14, s * 9.0 - 0.14, s * 9.0 + 0.14, 1.0, 4.8)
        f = than.mat(0.5, s * 6.6, 0 if s < 0 else 180)
        than.day_cua(f, [(i - 6) * 3.5 for i in range(0, 13, o.n(1, 3))], 1.4, 1.5, 3.0, dam, go, 0.7)
        if not xa:
            than.day_cua(
                than.mat(0.5, s * 3.9, 0 if s < 0 else 180),
                [(i - 6) * 3.5 for i in range(13)],
                7.2,
                1.2,
                1.0,
                kinh,
                go,
            )
    than.mai_hoi(ngoi, 2.0, 0, 23.8, 4.8, 8.3, 12.6, hoi=go, bo=ngoi, song=0.4)
    o.gop(than, 0, 0, 0, 90)
    # Cánh ngang phía sau.
    o.hop(SAN_DA, -17.8, 17.8, -4.8, 13.0, 0, 1.0)
    o.hop(tuong, -17.2, 17.2, -4.2, 12.4, 1.0, 5.6)
    o.mai_hoi(ngoi, 0, 4.1, 17.9, 9.4, 5.1, 11.4, hoi=go, bo=ngoi, song=0.4)
    for s in (-1, 1):
        o.cua(o.mat(s * 17.2, 4.1, s * 90), 0, 1.6, 2.4, 3.4, kinh, go, 1.2)
    # Mặt tiền bốn cấp.
    y0 = -25.3
    for a, z0, z1, d in (
        (8.6, 1.0, 6.6, 0.0),
        (6.0, 6.6, 12.0, 0.25),
        (3.7, 12.0, 16.4, 0.5),
        (1.7, 16.4, 20.6, 0.7),
    ):
        o.hop(go, -a, a, y0 + d, y0 + 4.6 - d, z0, z1)
        o.hop(dam, -a - 0.25, a + 0.25, y0 + d - 0.25, y0 + 4.85 - d, z1 - 0.35, z1)
        for s in (-1, 1):
            o.hop(dam, s * (a - 0.45), s * (a + 0.02), y0 + d - 0.12, y0 + d + 0.3, z0, z1)
    for s in (-1, 1):  # mái vẩy hai bên từng cấp
        for a0, a1, z, h in ((8.6, 6.0, 6.6, 2.6), (6.0, 3.7, 12.0, 2.6), (3.7, 1.7, 16.4, 2.4)):
            f = o.mat(0, y0 + 0.9, 0)
            poly = [(s * a1, z), (s * a0, z), (s * a1, z + h)]
            o.phang(ngoi, poly if s > 0 else poly[::-1], f, -2.8, 0)
    f = o.mat(0, y0, 0)
    for u in (-5.4, 0, 5.4):
        o.cua(f, u, 1.0, 2.6 if u == 0 else 2.0, 4.6 if u == 0 else 3.8, dam, tuong, 1.3 if u == 0 else 1.0)
    g = o.mat(0, y0 + 0.25, 0)
    k = o.n(24, 8)
    vong = lambda r: [
        (math.cos(i / k * math.tau) * r, 9.3 + math.sin(i / k * math.tau) * r) for i in range(k)
    ]
    for r, m, d in ((1.9, dam, 0.12), (1.6, kinh, 0.18), (0.45, tuong, 0.26)):
        o.phang(m, vong(r), g, -0.05, d)
    if not xa:
        for i in range(8):
            t = i / 8 * math.tau
            c, s = math.cos(t), math.sin(t)
            o.phang(
                tuong,
                [
                    (c * r - s * w, 9.3 + s * r + c * w)
                    for r, w in ((0.3, -0.06), (1.6, -0.06), (1.6, 0.06), (0.3, 0.06))
                ],
                g,
                0.05,
                0.24,
            )
        for u in (-4.2, 4.2):
            o.cua(g, u, 7.6, 1.2, 3.0, kinh, tuong, 0.6)
    for u in (-1.6, 0, 1.6):
        o.cua(o.mat(0, y0 + 0.5, 0), u, 12.8, 0.9, 2.6, dam, tuong, 0.45)
    o.cua(o.mat(0, y0 + 0.7, 0), 0, 17.0, 1.3, 2.4, dam, tuong, 0.65)
    o.khoi(ngoi, 0, y0 + 2.3, [(2.1, 2.0, 20.6), (0.1, 0.1, 23.2)])
    o.hop(dam, -0.09, 0.09, y0 + 2.2, y0 + 2.4, 23.0, 25.0)
    o.hop(dam, -0.6, 0.6, y0 + 2.2, y0 + 2.4, 24.1, 24.3)
    return o


# ---- Cầu ----
def day_cap(o, m, a, b, r):
    o.ong(m, a, b, r, n=4 if o.xa else 5)


def cau_rong(xa):
    """Cầu Rồng, tim cầu theo x, đầu rồng ở phía +x (bờ biển). Mặt nước z = 0. Nhịp 64+72+128+200+128+72 = 664 m."""
    o = Khoi(xa)
    be, nhua, vang, vang2 = mau(BT, "BEBCB4"), mau(DUONG, "55575A"), mau(KIM, "F2B62B"), mau(KIM, "E08A1E")
    L = 332
    moc = [-332, -268, -196, -68, 132, 260, 332]
    zd = lambda x: 11.0 - 4.6 * (abs(x) / L) ** 2
    k = o.n(44, 14)
    for i in range(k):
        x0, x1 = (-L + 2 * L * j / k for j in (i, i + 1))
        for m, w, t0, t1 in ((be, 18.75, -1.6, -0.1), (nhua, 15.2, -0.15, 0.0)):
            o.add(
                [P(x, y, zd(x) + t) for t in (t0, t1) for y in (-w, w) for x in (x0, x1)],
                [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                m,
            )
        for s in (-1, 1):
            o.add(
                [P(x, s * (18.6 + d), zd(x) + t) for t in (0, 1.0) for d in (-0.12, 0.12) for x in (x0, x1)],
                [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                XAM,
            )
        if not xa:
            o.add(
                [
                    P(x, y, zd(x) + t)
                    for t in (-3.4, -1.55)
                    for y in (-5.5 if t < -2 else -8.0, 5.5 if t < -2 else 8.0)
                    for x in (x0, x1)
                ],
                [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                be,
            )
            for s in (-1, 1):  # vạch sơn
                xm = (x0 + x1) / 2
                o.hop(
                    mau(DUONG, "D8D8D2"),
                    xm - 3,
                    xm + 3,
                    s * 7 - 0.12,
                    s * 7 + 0.12,
                    zd(xm) - 0.02,
                    zd(xm) + 0.05,
                )
    for x in moc[1:-1]:
        o.khoi(be, x, 0, [(3.4, 9.0, 0), (3.4, 9.0, 1.6), (1.9, 6.5, 2.0), (2.2, 7.5, zd(x) - 1.5)])

    # Thân rồng: chùm năm ống uốn sóng dọc tim cầu; đỉnh cao nhất ở nhịp 200 m.
    def cung(x):
        """Vòm: parabol giữa các mố trụ để đỉnh tròn, chân gọn."""
        nhip = [(-268, -196, 7.5), (-196, -68, 18.0), (-68, 132, 27.0), (132, 252, 17.0)]
        for a, b, h in nhip:
            if a <= x <= b:
                t = 2 * (x - a) / (b - a) - 1
                return h * (1 - t * t)
        return 0.0

    tru = lambda x: zd(x) + 1.2 + cung(x)
    n = o.n(92, 34)
    xs = [-268 + 520 * i / n for i in range(n + 1)]
    ong_ = (
        ((0, 0.75, 0.62), (0.85, 0.1, 0.62), (-0.85, 0.1, 0.62), (0.5, -0.8, 0.62), (-0.5, -0.8, 0.62))
        if not xa
        else ((0, 0, 1.5),)
    )
    for dy, dz, r in ong_:
        for a, b in zip(xs, xs[1:]):
            o.ong(vang, (a, dy * 1.05, tru(a) + dz * 1.05), (b, dy * 1.05, tru(b) + dz * 1.05), r, n=6)
    if not xa:
        for a, b in zip(xs, xs[1:]):  # vảy lưng
            m, z = (a + b) / 2, tru((a + b) / 2) + 1.7
            d = (tru(b) - tru(a)) / (b - a)
            o.phang(
                vang2,
                [(-1.9, -1.9 * d - 0.2), (1.9, 1.9 * d - 0.2), (0.7, 0.7 * d + 1.5)],
                o.mat(m, 0, 0),
                -0.1,
                0.1,
            )
        for a in xs[::1]:
            if cung(a) > 3:  # cáp treo thẳng đứng
                o.ong(XAM, (a, 0, zd(a)), (a, 0, tru(a) - 0.8), 0.09, n=4)
    # Đuôi: hình bông sen vểnh lên ở đầu tây.
    p = [(-268, 1.2), (-278, 5.0), (-286, 9.5), (-291, 14.0), (-290, 18.0)]
    for (a, u), (b, v) in zip(p, p[1:]):
        o.ong(
            vang, (a, 0, zd(a) + u), (b, 0, zd(b) + v), 1.5 - (a + 268) * -0.02, 1.3 - (b + 268) * -0.02, n=8
        )
    for t in (-50, -20, 10, 40, 70):
        a = math.radians(t + 90)
        z = zd(-290) + 18
        o.phang(
            vang2,
            [
                (-290 - 0.9 * math.sin(a), z + 0.9 * math.cos(a) - 0.5),
                (-290 + 0.9 * math.sin(a), z - 0.9 * math.cos(a) - 0.5),
                (-290 + math.cos(a) * 5.2, z + math.sin(a) * 5.2),
            ],
            o.mat(0, 0, 0),
            -0.35,
            0.35,
        )
    # Đầu rồng: cổ vươn, hàm há, sừng, bờm, mắt.
    co = [(252, 1.2), (260, 4.5), (266, 9.5), (270, 13.5)]
    for (a, u), (b, v) in zip(co, co[1:]):
        o.ong(vang, (a, 0, zd(a) + u), (b, 0, zd(b) + v), 1.7, 1.9, n=8)
    z = zd(270) + 13.5
    f = o.mat(270, 0, 0)
    o.phang(
        vang,
        [
            (-3.2, -2.2),
            (1.0, -1.6),
            (4.5, 0.2),
            (9.0, 0.6),
            (10.2, 2.0),
            (8.2, 3.0),
            (5.0, 2.8),
            (2.6, 4.6),
            (-1.0, 4.4),
            (-3.4, 2.4),
        ],
        lambda u, v, d: f(u, v + z, d),
        -1.6,
        1.6,
    )
    o.phang(
        vang,
        [(-1.8, -2.4), (2.0, -3.0), (7.4, -2.2), (8.6, -1.2), (4.6, -1.3), (1.2, -1.0)],
        lambda u, v, d: f(u, v + z, d),
        -1.2,
        1.2,
    )
    o.phang(
        mau(KIM, "B8321F"),
        [(1.5, -1.5), (4.8, -1.3), (4.6, 0.1), (1.6, -1.0)],
        lambda u, v, d: f(u, v + z, d),
        -0.9,
        0.9,
    )
    for s in (-1, 1):
        o.ong(vang2, (269.5, s * 1.0, z + 4.0), (264.5, s * 2.2, z + 7.2), 0.45, 0.12, n=6)
        o.ball(TRANG, (273.6, s * 1.65, z + 2.4), 0.75, o.n(10, 4), o.n(6, 2))
        for k in range(o.n(4, 1)):
            o.phang(
                vang2,
                [
                    (-2.0 - k * 0.5, 3.2 - k * 1.6),
                    (-1.4 - k * 0.5, 1.6 - k * 1.6),
                    (-6.6 - k * 0.2, 3.0 - k * 1.9),
                ],
                lambda u, v, d, s=s: f(u, v + z, d + s * 1.3),
                -0.25,
                0.25,
            )
        o.ong(vang2, (278.8, s * 1.0, z + 1.6), (283.5, s * 3.0, z - 1.6), 0.2, 0.08, n=5)
    if not xa:  # đèn đường
        for i in range(17):
            x = -304 + 38 * i
            for s in (-1, 1):
                o.ong(XAM, (x, s * 15.6, zd(x)), (x, s * 15.6, zd(x) + 9), 0.13, 0.08, n=4)
                o.ong(XAM, (x, s * 15.6, zd(x) + 9), (x, s * 13.2, zd(x) + 9.5), 0.08, n=4)
    return o


def hien_luong(xa):
    """Cầu phục chế dài 182,97 m, bảy nhịp, rộng 4 m; nửa xanh (bờ bắc) nửa vàng. Tim cầu theo x, bờ bắc ở +x. Kèm cổng, cột cờ bờ bắc."""
    o = Khoi(xa)
    xanh, vang, go, be = mau(KIM, "4F9FD0"), mau(KIM, "EDC23C"), mau(GO, "8A6B4E"), mau(BT, "A8A398")
    L, n, zd = 91.5, 7, 6.2
    nhip = 2 * L / n
    for i in range(n + 1):
        x = -L + nhip * i
        if 0 < i < n:
            for s in (-1, 1):
                o.hop(be, x - 0.5, x + 0.5, s * 1.4, s * 2.4, 0, zd - 1.2)
            o.hop(be, x - 0.7, x + 0.7, -2.9, 2.9, zd - 1.6, zd - 0.8)
            o.hop(be, x - 0.45, x + 0.45, -2.2, 2.2, 1.6, 2.2)
        else:
            o.hop(be, x - 1.0 if i == 0 else x - 0.2, x + 0.2 if i == 0 else x + 1.0, -3.4, 3.4, 0, zd - 0.1)
    for c, x0, x1 in ((vang, -L, 0), (xanh, 0, L)):
        for s in (-1, 1):
            y = s * 2.3
            for z0, z1, w in ((-0.75, -0.35, 0.16), (1.35, 1.55, 0.1), (0.0, 0.16, 0.1)):
                o.hop(c, x0, x1, y - w, y + w, zd + z0, zd + z1)
            if not xa:
                m = 30
                for i in range(m):  # giàn thép ô chéo
                    a, b = (x0 + (x1 - x0) * k / m for k in (i, i + 1))
                    mm = (a + b) / 2
                    o.hop(c, a - 0.06, a + 0.06, y - 0.08, y + 0.08, zd - 0.4, zd + 1.4)
                    for p, q in ((a, mm), (b, mm)):
                        o.ong(c, (p, y, zd - 0.35), (q, y, zd + 1.4), 0.055, n=4)
            else:
                for i in range(7):
                    a, b = (x0 + (x1 - x0) * k / 7 for k in (i, i + 1))
                    o.ong(c, (a, y, zd - 0.35), (b, y, zd + 1.4), 0.1)
    o.hop(go, -L, L, -2.05, 2.05, zd - 0.3, zd)
    if not xa:
        for i in range(90):
            x = -L + 2 * L * (i + 0.5) / 90
            o.hop(mau(GO, "75583F"), x - 0.06, x + 0.06, -2.0, 2.0, zd - 0.05, zd + 0.03)
    # Cổng chào vàng ở đầu bắc.
    v, chi = mau(VOI, "E0A83A"), mau(VOI, "F0D48A")
    x = L + 14
    o.hop(SAN_DA, L + 0.8, L + 26, -4, 4, 0, zd - 0.1)
    for s in (-1, 1):
        o.hop(v, x - 1.1, x + 1.1, s * 3.0, s * 5.0, 0, zd + 6.2)
        o.hop(chi, x - 1.3, x + 1.3, s * 2.8, s * 5.2, zd + 6.0, zd + 6.5)
    f = o.mat(x, 0, 90)
    k = o.n(12, 4)
    o.phang(
        v,
        [(5, zd + 6.2), (5, zd + 8.6), (-5, zd + 8.6), (-5, zd + 6.2), (-3, zd + 6.2)]
        + [(-3 * math.cos(math.pi * i / k), zd + 4.6 + 3 * math.sin(math.pi * i / k)) for i in range(k + 1)],
        f,
        -1.0,
        1.0,
    )
    o.hop(chi, x - 1.3, x + 1.3, -5.3, 5.3, zd + 8.4, zd + 8.9)
    k = o.n(16, 6)
    o.phang(
        mau(VOI, "C9392B"),
        [(math.cos(i / k * math.tau) * 1.1, zd + 10 + math.sin(i / k * math.tau) * 1.1) for i in range(k)],
        f,
        -0.3,
        0.3,
    )
    return o


def pa_uon(xa):
    """Cầu Pá Uôn 918 m, rộng 9 m, trụ rỗng cao; mặt nước hồ z = 0. Dầm hộp vút ở các nhịp chính 130 m."""
    o = Khoi(xa)
    be, nhua = mau(BT, "C2BFB6"), mau(DUONG, "5C5E60")
    L = 459
    tru = [-374, -334, -268, -195, -65, 65, 195, 268, 308, 348, 388]
    zd = 26.0
    chinh = [-195, -65, 65, 195]

    def day(x):
        """Chiều cao dầm hộp: dày ở trụ chính, mỏng giữa nhịp."""
        if -260 < x < 260:
            d = min(abs(x - t) for t in chinh)
            return 2.9 + 4.6 * max(0.0, 1 - d / 62) ** 1.7
        return 2.4

    k = o.n(120, 34)
    for i in range(k):
        x0, x1 = (-L + 2 * L * j / k for j in (i, i + 1))
        hop = [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)]
        o.add(
            [
                P(x, y * 2.6, zd - (day(x) if b == 0 else 0.35))
                for b in (0, 1)
                for y in (-1, 1)
                for x in (x0, x1)
            ],
            hop,
            be,
        )
    o.hop(be, -L, L, -4.5, 4.5, zd - 0.4, zd - 0.05)
    o.hop(nhua, -L, L, -3.9, 3.9, zd - 0.1, zd)
    for s in (-1, 1):
        o.hop(XAM, -L, L, s * 4.2, s * 4.5, zd - 0.06, zd + 0.45)
        if not xa:
            o.hop(XAM, -L, L, s * 4.3, s * 4.4, zd + 0.85, zd + 0.98)
            for i in range(115):
                x = -L + 4 + 8 * i
                o.hop(XAM, x - 0.08, x + 0.08, s * 4.28, s * 4.42, zd + 0.4, zd + 0.9)
    for x in tru:
        c = x in chinh
        w, t = (3.4, 2.6) if c else (2.6, 1.3)
        o.khoi(be, x, 0, [(t * 1.15, w * 1.15, 0), (t, w, zd - day(x) + 0.1)])
    return o


def dong_loc(xa):
    """Tháp chuông Đồng Lộc bảy tầng, cao 37 m."""
    o = Khoi(xa)
    o.nhe = True
    voi, vien, ngoi = mau(VOI, "E8DEC6"), mau(VOI, "C9B48C"), mau(NGOI, "9B4B33")
    o.hop(SAN_DA, -11, 11, -11, 11, 0, 0.6)
    o.hop(SAN_DA, -8.2, 8.2, -8.2, 8.2, 0.6, 1.5)
    for h in (0, 90, 180, 270):
        b = Khoi(xa)
        b.bac(SAN_DA, -2.2, 2.2, -8.2, -10.6, 1.5)
        o.gop(b, 0, 0, 0, h)
    z, r = 1.5, 4.6
    for t in range(7):
        cao = 5.3 if t == 0 else 4.35 - 0.12 * t
        for x in (-1, 1):
            for y in (-1, 1):
                o.hop(voi, x * (r - 1.1), x * r, y * (r - 1.1), y * r, z, z + cao)
        if t:
            o.hop(voi, -r + 0.35, r - 0.35, -r + 0.35, r - 0.35, z - 0.1, z + 0.15)
        if xa:  # bản xa: vòm thay bằng một dải ngang
            o.hop(voi, -r + 0.2, r - 0.2, -r + 0.2, r - 0.2, z + cao * 0.78, z + cao - 0.2)
        for h in () if xa else (0, 90, 180, 270):
            a = math.radians(h)
            f = o.mat(math.sin(a) * (r - 0.25), -math.cos(a) * (r - 0.25), h)
            k, w = o.n(10, 4), (r - 1.1) * 0.92
            y = z + cao - 0.2
            o.phang(
                voi,
                [
                    (r - 0.6, y - w * 0.95),
                    (r - 0.6, y),
                    (-r + 0.6, y),
                    (-r + 0.6, y - w * 0.95),
                    (-w, y - w * 0.95),
                ]
                + [
                    (-w * math.cos(math.pi * i / k), y - w * 0.95 + w * 0.75 * math.sin(math.pi * i / k))
                    for i in range(1, k)
                ]
                + [(w, y - w * 0.95)],
                f,
                -0.5,
                0.1,
            )
            if t and not xa:
                g = o.mat(math.sin(a) * (r - 0.2), -math.cos(a) * (r - 0.2), h)
                q = [g(u, 0, 0)[4:6] for u in (-w, w)]
                o.lan_can(vien, q[0], q[1], z + 0.1, 0.8, 0.7, 0.1)
        o.mai(
            ngoi,
            0,
            0,
            r + 1.0,
            r + 1.0,
            z + cao - 0.2,
            r - 0.6,
            r - 0.6,
            z + cao + 0.75,
            0.35,
            song=0.4,
            bo=vien,
            bo_r=0.09,
            dua=(r, r),
            nv=3 if not xa else 1,
        )
        z += cao + 0.45
        r *= 0.9
    if not xa:
        o.tron(mau(KIM, "7C6A3C"), 0, 0, [(0.5, 25.0), (1.1, 25.0), (0.95, 26.6), (0.4, 27.4)], 16)
    o.khoi(ngoi, 0, 0, [(r + 0.3, r + 0.3, z - 0.1), (0.5, 0.5, z + 1.9)])
    o.tron(vien, 0, 0, [(0.55, z + 1.7), (0.7, z + 2.2), (0.25, z + 2.8), (0.05, 37.0)], 10)
    return o


def thanh_nha_ho(xa):
    """Cổng nam ba vòm: 33,8 m x 15,17 m x 9,5 m, đá khối lớn; kèm hai đoạn tường thành."""
    o = Khoi(xa)
    import random

    rng = random.Random(1397)
    tone = [mau(DA, c) for c in ("8E887C", "9A9386", "857F74", "A39C8F")]
    f = o.mat(0, -7.58, 0)
    a, H, D = 16.9, 9.5, 15.17
    cua = ((-10.2, 2.65, 5.5), (0, 2.9, 5.8), (10.2, 2.65, 5.5))
    k = o.n(14, 6)
    poly = [(-a, 0)]
    for c, r, h in cua:
        poly += (
            [(c - r, 0)]
            + [
                (c - r * math.cos(math.pi * i / k), h - r + r * math.sin(math.pi * i / k))
                for i in range(k + 1)
            ]
            + [(c + r, 0)]
        )
    poly += [(a, 0), (a, H), (-a, H)]
    o.phang(tone[0], poly, f, -D, 0)
    if not xa:  # đá khối ốp mặt trước, sau
        for h, y in ((0, -7.58), (180, 7.59)):
            g = o.mat(0, y, h)
            z = 0.0
            while z < H - 0.3:
                hh = min(rng.uniform(1.05, 1.45), H - z)
                u = -a
                while u < a - 0.2:
                    w = min(rng.uniform(1.6, 3.6), a - u)
                    q = [
                        (u + 0.03, z + 0.03),
                        (u + w - 0.03, z + 0.03),
                        (u + w - 0.03, z + hh - 0.03),
                        (u + 0.03, z + hh - 0.03),
                    ]

                    def dinh(c, r, h, p):  # điểm nằm trong lòng vòm (kể cả vành múi bưởi)
                        R = r + 0.75
                        return (abs(p[0] - c) < R and p[1] < h - r) or math.hypot(
                            p[0] - c, p[1] - (h - r)
                        ) < R

                    if not any(
                        dinh(c, r, h_, p)
                        for c, r, h_ in cua
                        for p in q
                        + [
                            ((q[0][0] + q[1][0]) / 2, (q[0][1] + q[2][1]) / 2),
                            ((q[0][0] + q[1][0]) / 2, q[0][1]),
                        ]
                    ):
                        o.phang(rng.choice(tone), q, g, -0.1, rng.uniform(0.04, 0.14))
                    u += w
                z += hh
            for c, r, h_ in cua:  # múi bưởi quanh vòm
                n = 11
                for i in range(n):
                    t0, t1 = (math.pi * (j) / n for j in (i + 0.04, i + 0.96))
                    q = [
                        (c - rr * math.cos(t), h_ - r + rr * math.sin(t))
                        for rr, t in ((r, t0), (r + 0.7, t0), (r + 0.7, t1), (r, t1))
                    ]
                    o.phang(rng.choice(tone), q, g, -0.1, 0.12)
    # Vọng lâu đã mất: chỉ còn mặt nền có hàng lỗ cột; tường thành đá thấp hai bên, sau lưng là lũy đất.
    o.hop(tone[1], -a, a, -7.58, -6.7, H, H + 0.35)
    for s in (-1, 1):
        o.hop(tone[2], s * a, s * 58, -6.8, -4.6, 0, 6.0)
        o.prism(CO_XANH, [(-4.6, 0), (-4.6, 5.9), (-1.5, 5.6), (9, 0)], *sorted((s * a, s * 58)))
        if not xa:
            g = o.mat(0, -6.8, 0)
            for j in range(5):
                u = a
                while u < 57.5:
                    w = min(rng.uniform(1.8, 3.8), 58 - u)
                    x = sorted((s * (u + 0.04), s * (u + w - 0.04)))
                    o.phang(
                        rng.choice(tone),
                        [
                            (x[0], j * 1.2 + 0.03),
                            (x[1], j * 1.2 + 0.03),
                            (x[1], j * 1.2 + 1.17),
                            (x[0], j * 1.2 + 1.17),
                        ],
                        g,
                        -0.1,
                        rng.uniform(0.04, 0.14),
                    )
                    u += w
    return o


MAU = {
    "ngo-mon": ngo_mon,
    "chua-cau": chua_cau,
    "thap-nhan": thap_nhan,
    "thap-doi": thap_doi,
    "kon-tum": kon_tum,
    "cau-rong": cau_rong,
    "hien-luong": hien_luong,
    "pa-uon": pa_uon,
    "dong-loc": dong_loc,
    "thanh-nha-ho": thanh_nha_ho,
}

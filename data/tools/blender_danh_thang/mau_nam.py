"""Danh thắng miền Nam, Nam Trung Bộ và Mỹ Sơn. Mỗi hàm nhận `xa` và trả về một Khoi; số đo và nguồn ghi ở vi_tri.py."""

import math

from khoi import BT, DA, DUONG, GACH, KIM, KINH, NGOI, VANG, VOI, Khoi, P, mau
from mathutils import Vector
from mau_bac import (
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
from mau_trung import DA_CHAM, GACH_CHAM, GACH_SAM, GACH_SANG, day_cap, thap_cham, vom_lua

NGOI_XANH = mau(NGOI, "4E8A66")


def nha_thuyen(o, cx, cy, a, b, than, dinh, cua=90):
    """Tháp Chăm mái hình thuyền: thân chữ nhật (nửa a theo x, nửa b theo y), tầng trên nhỏ hơn, nóc cong võng dọc theo y."""
    if not o.xa:
        o.khoi(
            GACH_SAM,
            cx,
            cy,
            [(a + 0.45, b + 0.45, 0), (a + 0.45, b + 0.45, than * 0.1), (a + 0.1, b + 0.1, than * 0.16)],
        )
    o.khoi(GACH_CHAM, cx, cy, [(a, b, 0 if o.xa else than * 0.1), (a * 0.97, b * 0.97, than * 0.88)])
    for i, e in enumerate((0.15, 0.35, 0.5) if not o.xa else (0.4,)):
        k = o.n(3, 1)
        o.hop(
            GACH_SANG if i % 2 else GACH_CHAM,
            cx - a - e,
            cx + a + e,
            cy - b - e,
            cy + b + e,
            than * (0.88 + 0.12 * i / k),
            than * (0.88 + 0.12 * (i + 1) / k) + 0.01,
        )
    a2, b2, z2 = a * 0.68, b * 0.82, than + (dinh - than) * 0.42
    o.khoi(
        GACH_CHAM,
        cx,
        cy,
        [
            (a2, b2, than - 0.05),
            (a2, b2, z2 - 0.3),
            (a2 + 0.25, b2 + 0.25, z2 - 0.2),
            (a2 + 0.25, b2 + 0.25, z2),
        ],
    )
    for h in (0, 90, 180, 270):
        r = math.radians(h)
        d, w = (b, a) if h % 180 == 0 else (a, b)
        f = o.mat(cx + math.sin(r) * d, cy - math.cos(r) * d, h)
        k = max(2, round(w / 0.9))
        for i in range(0 if o.xa else k + 1):
            o.tam(GACH_SANG, f, (i / k * 2 - 1) * (w - 0.25), than * 0.14, 0.42, than * 0.72, -0.1, 0.2)
        if h == cua:
            o.tam(GACH_SANG, f, 0, 0.3, 2.3, than * 0.78, -0.1, 0.75, o.n(than * 0.22, 0))
            o.tam(TOI, f, 0, 0.3, 1.15, than * 0.45, 0, 0.8)
        d, w = (b2, a2) if h % 180 == 0 else (a2, b2)
        f = o.mat(cx + math.sin(r) * d, cy - math.cos(r) * d, h)
        if not o.xa:
            for i in range(k + 1):
                o.tam(GACH_SANG, f, (i / k * 2 - 1) * (w - 0.2), than, 0.3, z2 - than - 0.3, -0.1, 0.14)
    # Nóc thuyền: các mặt cắt dọc y, hai đầu cao hơn giữa.
    n = o.n(8, 2)
    rows = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        y, top = cy + t * (b2 + 0.2), dinh - (dinh - z2) * 0.22 * (1 - t * t)
        rows.append(
            [
                P(cx + x * (a2 + 0.15), y, z2 - 0.05 + (top - z2) * q)
                for x, q in ((-1, 0), (1, 0), (0.86, 0.45), (0.22, 1), (-0.22, 1), (-0.86, 0.45))
            ]
        )
    o.vong(GACH_SAM, rows)


def my_son(xa):
    """Mỹ Sơn, nhóm B, C, D. Vị trí từng tháp theo OSM; gốc là tháp B5, mặt trước nhìn 110 độ. Chiều cao ước tính."""
    o = Khoi(xa)
    o.nhe = True
    o.hop(mau(GACH, "9A7A5E"), -14, 62, -48, 30, 0, 0.12)
    r = math.radians(20)
    at = lambda x, y: (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r))
    nha_thuyen(o, 0, 0, 2.7, 4.8, 5.4, 9.6)
    # C1 và C3 cũng mái thuyền.
    nha_thuyen(o, *at(38.5, -2.2), 2.4, 4.6, 5.2, 9.0, cua=0)
    nha_thuyen(o, *at(28.0, -11.5), 1.7, 2.6, 3.2, 5.6, cua=90)
    t = Khoi(xa)
    t.nhe = True
    thap_cham(t, *at(5.5, 19.4), 1.9, 4.4, 2, 8.6, cua=0, tien_sanh=0.9, ti=0.66)
    thap_cham(t, *at(6.0, 6.9), 2.1, 4.0, 1, 6.8, cua=0, tien_sanh=0.9, ti=0.62, goc=False)
    o.gop(t)
    # B1: chỉ còn chân đá sa thạch.
    x, y = at(26.5, 13.7)
    o.khoi(
        DA_CHAM,
        x,
        y,
        [(5.6, 5.0, 0), (5.6, 5.0, 0.7), (5.1, 4.5, 0.9), (4.9, 4.3, 1.9), (5.2, 4.6, 2.1), (5.2, 4.6, 2.5)][
            :: o.n(1, 5)
        ],
    )
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if not xa else ():
        o.cot(DA_CHAM, x + i * 3.6, y + j * 3.1, 0.38, 2.5, 3.2 + 0.4 * i, 8)
    o.hop(mau(DA, "6D675C"), x - 1, x + 1, y - 1, y + 1, 2.5, 3.0)
    # Các miếu nhỏ và cổng.
    for (u, v), q, h in (
        ((9.8, -11.1), 1.7, 4.8),
        ((20.9, -9.0), 1.6, 4.4),
        ((32.6, -20.9), 1.7, 5.0),
        ((43.8, -21.3), 1.3, 3.6),
        ((46.6, -11.9), 1.4, 3.9),
        ((49.0, -5.7), 1.3, 3.6),
        ((51.3, 1.0), 1.5, 4.2),
        ((12.1, -43.1), 1.2, 2.6),
        ((-4.5, -21.7), 1.2, 2.8),
    ):
        x, y = at(u, v)
        if xa and h < 3.7:
            continue
        if xa:
            o.khoi(GACH_CHAM, x, y, [(q, q, 0), (q, q, h * 0.68), (q * 0.4, q * 0.4, h)])
            continue
        o.khoi(GACH_SAM, x, y, [(q + 0.3, q + 0.3, 0), (q + 0.3, q + 0.3, 0.4), (q, q, 0.5)])
        o.khoi(
            GACH_CHAM,
            x,
            y,
            [
                (q, q, 0.4),
                (q * 0.95, q * 0.95, h * 0.6),
                (q + 0.25, q + 0.25, h * 0.64),
                (q + 0.25, q + 0.25, h * 0.7),
            ],
        )
        o.khoi(
            GACH_SAM,
            x,
            y,
            [(q * 0.75, q * 0.75, h * 0.69), (q * 0.7, q * 0.7, h * 0.85), (q * 0.35, q * 0.35, h)],
        )
        for g in (0, 90, 180, 270):
            a = math.radians(g)
            o.tam(
                TOI if g % 180 == 0 else GACH_SAM,
                o.mat(x + math.sin(a) * q, y - math.cos(a) * q, g),
                0,
                0.4,
                q * 0.8,
                h * 0.4,
                -0.05,
                0.1,
                0.4,
            )
    # Hai nhà dài D1, D2: tường gạch, mái che trưng bày.
    for u, v in ((6, -26.9), (27.2, -32.1)):
        x, y = at(u, v)
        o.hop(GACH_CHAM, x - 3.9, x + 3.9, y - 7.6, y + 7.6, 0, 3.4)
        for s in (-1, 1):
            f = o.mat(x + s * 3.9, y, s * 90)
            o.tam(TOI, f, 0, 0, 1.4, 2.4, -0.05, 0.1)
            for i in range(o.n(7, 0)):
                o.tam(GACH_SANG, f, (i - 3) * 2.2 + 0.01, 0.2, 0.5, 3.1, -0.05, 0.22)
        t = Khoi(xa)
        t.mai_hoi(NGOI_SAM, 0, 0, 8.2, 4.7, 3.3, 5.4, hoi=GACH_SAM, song=0.4)
        o.gop(t, x, y, 0, 90)
    return o


def po_nagar(xa):
    """Tháp Po Nagar: tháp chính (A) cao 23 m, tháp nam (B) 12 m, tháp đông nam (C) mái thuyền, tháp tây bắc (F)."""
    o = Khoi(xa)
    o.hop(SAN_GACH, -31, 21, -13, 22, 0, 0.3)
    t = Khoi(xa)
    t.nhe = True
    thap_cham(t, 0, 0, 5.2, 10.4, 3, 22.7, cua=0, tien_sanh=3.2, ti=0.68, day_ngang=1.08)
    o.gop(t, 0, 0, 0.3)
    # Tháp nam: chóp một khối hình linga.
    x, y = -14.2, -2.0
    o.khoi(GACH_SAM, x, y, [(3.4, 3.7, 0.3), (3.4, 3.7, 0.9), (3.0, 3.3, 1.1)])
    o.khoi(GACH_CHAM, x, y, [(2.9, 3.2, 1.0), (2.8, 3.1, 6.6), (3.2, 3.5, 6.9), (3.2, 3.5, 7.3)])
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        r, w = (3.2, 2.9) if h % 180 == 0 else (2.9, 3.2)
        f = o.mat(x + math.sin(a) * r, y - math.cos(a) * r, h)
        for u in (-0.82, 0.82):
            o.tam(GACH_SANG, f, u * w, 1.2, 0.7, 5.3, -0.2, 0.16)
        if h:
            vom_lua(o, f, 1.2, 2.2, 4.3, 0.5)
        else:
            o.tam(GACH_SANG, f, 0, 0.9, 2.5, 4.9, -0.2, 1.2, 1.5)
            o.tam(TOI, f, 0, 0.9, 1.2, 2.7, 0, 1.26)
    o.khoi(
        GACH_CHAM,
        x,
        y,
        [(2.7, 3.0, 7.2), (2.6, 2.9, 8.2), (2.1, 2.4, 9.8), (1.3, 1.5, 11.0), (0.7, 0.8, 11.5)],
    )
    o.tron(DA_CHAM, x, y, [(0.6, 11.4), (0.62, 11.9), (0.05, 12.4)], 8)
    nha_thuyen(o, -24.1, -2.6, 1.8, 3.1, 4.4, 7.4, cua=0)
    t = Khoi(xa)
    t.nhe = True
    thap_cham(t, -2.6, 15.5, 1.75, 4.2, 1, 7.4, cua=0, tien_sanh=0.8, ti=0.7, goc=False)
    return o.gop(t, 0, 0, 0.3)


def ga_da_lat(xa):
    """Ga Đà Lạt: dài 66,5 m, rộng 11,4 m, cao 11 m; ba mái chóp gợi đỉnh Langbiang, mái ngói dốc hai bên."""
    o = Khoi(xa)
    vang, kem, gach = mau(VOI, "D9A545"), mau(VOI, "F0E6CC"), mau(GACH, "8E3F38")
    kinh, ngoi = mau(KINH, "56707A"), mau(NGOI, "A0563E")
    o.hop(SAN_DA, -33.6, 33.6, -8.6, 10.5, 0, 0.3)
    o.hop(gach, -24, 24, -5.7, 5.7, 0.3, 1.2)
    o.hop(vang, -24, 24, -5.7, 5.7, 1.2, 5.8)
    for s in (-1, 1):  # hai chái thấp
        o.hop(gach, s * 24, s * 33.2, -4.6, 4.6, 0.3, 1.2)
        o.hop(vang, s * 24, s * 33.2, -4.6, 4.6, 1.2, 3.5)
        o.mai(ngoi, s * 28.4, 0, 5.4, 5.6, 3.3, 2.6, 0, 5.6, song=0.4, dua=(4.6, 4.6))
        # Mái chính hai bên: dốc gãy khúc, dốc về đầu hồi.
        o.mai(ngoi, s * 16.6, 0, 8.4, 6.7, 5.7, 7.0, 4.0, 8.6, vong=1.0, song=0.4, dua=(7.6, 5.7))
        o.mai(ngoi, s * 15.6, 0, 7.9, 4.05, 8.5, 6.2, 0, 9.8, vong=1.0, song=0.4, dua=(7, 3.8))
        for sy in (0, 180):
            f = o.mat(s * 16.6, -5.7 if sy == 0 else 5.7, sy)
            o.tam(kinh, f, 0, 4.2, 13.6, 1.1, -0.05, 0.08)
            o.day_cua(
                f,
                [(i - (o.n(5, 3) - 1) / 2) * o.n(2.7, 4.5) for i in range(o.n(5, 3))],
                0.9,
                1.8,
                2.3,
                kinh,
                kem,
            )
            if not xa:
                for i in range(9):
                    o.tam(kem, f, (i - 4) * 1.6, 4.2, 0.25, 1.1, 0, 0.16)
                o.tam(kem, f, 0, 5.35, 14.6, 0.22, 0, 0.3)
                o.tam(kem, f, 0, 3.85, 14.6, 0.22, 0, 0.3)
    # Khối giữa: ba chóp nhọn ở mặt trước và mặt sau.
    o.hop(vang, -8.9, 8.9, -6.2, 6.2, 0.3, 6.4)
    for i in (-1, 0, 1):
        x = i * 5.7
        tam = [(-2.95, 3.4), (2.95, 3.4), (2.95, 5.6), (2.3, 7.4), (0, 11.0), (-2.3, 7.4), (-2.95, 5.6)]
        o.phang(vang, tam, lambda u, v, d, x=x: P(x + u, -6.5 + 13.0 * d, v), 0, 1)
        # Mái ngói lợp hai sườn chóp, chừa viền mặt tiền.
        for s in (-1, 1):
            o.add(
                [
                    P(x + s * u, y, z + e)
                    for e in (0.02, 0.2)
                    for y in (-6.75, 6.75)
                    for u, z in ((2.42, 7.4), (0, 11.0))
                ],
                [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
                ngoi,
            )
        for h in (0, 180):
            f = o.mat(x, -6.5 if h == 0 else 6.5, h)
            o.tam(kem, f, 0, 4.3, 3.9, 3.7, -0.05, 0.1)
            o.tam(kinh, f, 0, 4.5, 3.5, 3.3, 0, 0.14)
            if not xa:
                for k in (-0.87, 0, 0.87):
                    o.tam(kem, f, k, 4.5, 0.14, 3.3, 0, 0.2)
                for k in range(1, 4):
                    o.tam(kem, f, 0, 4.5 + k * 0.82, 3.5, 0.12, 0, 0.2)
                if i == 0:
                    for r, m, d in ((0.72, TOI, 0.16), (0.6, TRANG, 0.2)):
                        o.phang(
                            m,
                            [
                                (math.cos(k / 18 * math.tau) * r, 8.85 + math.sin(k / 18 * math.tau) * r)
                                for k in range(18)
                            ],
                            f,
                            0,
                            d,
                        )
            o.cua(f, 0, 0.3, 2.6, 2.8, TOI, gach)
    # Mái hắt cong trên lối vào.
    for x in (-5.7, 5.7):
        for m, r, z0, z1 in ((kem, 3.6, 3.1, 3.4), (gach, 3.5, 3.4, 3.55)):
            k = o.n(12, 5)
            o.san(
                m,
                [(x - r, -6.4)]
                + [
                    (x - r * math.cos(math.pi * i / k), -6.4 - 2.6 * math.sin(math.pi * i / k))
                    for i in range(1, k)
                ]
                + [(x + r, -6.4)],
                z0,
                z1,
            )
    o.hop(kem, -24.6, 24.6, -7.6, -5.6, 3.35, 3.55)
    o.hop(mau(KIM, "8F9698"), -30, 30, 5.6, 10.2, 3.5, 3.7)
    for i in range(o.n(12, 5)):
        x = -29 + i * 58 / (o.n(12, 5) - 1)
        o.cot(gach, x, 9.7, 0.14, 0.3, 3.5, 6)
    for s in (-1, 1):
        o.co_(s * 2.9, 0, 7.6, 1.5, 1.0, 0.04, 4.6)
    return o


def dong_nai(xa):
    """Văn miếu Trấn Biên: đại điện, hai nhà bia và tả hữu, khổng tử đình, Khuê Văn Các, cổng; mái ngói men xanh. Vị trí theo OSM."""
    o = Khoi(xa)
    o.nhe = True
    k = dict(ngoi=NGOI_XANH, bo=mau(NGOI, "3C6E51"), song=0.8, nen=0.8)
    o.hop(SAN_GACH, -48, 49, -52, 16, 0, 0.5)
    # Đại điện hai tầng mái.
    o.hop(SAN_DA, -23, 23, -13, 13, 0.5, 1.5)
    o.hop(KEM, -18.5, 18.5, -8.2, 8.6, 1.5, 6.6)
    for i in range(8) if not xa else (0, 7):
        o.cot(GO_NAU, -20.3 + i * 5.8, -11.3, 0.3, 1.5, 6.4, 8)
    f = o.mat(0, -8.2, 0)
    o.day_cua(
        f, [(i - 3) * 4.9 for i in range(7)] if not xa else (0,), 1.5, o.n(3.7, 33), 4.0, GO_TOI, GO_NAU
    )
    o.mai(
        NGOI_XANH,
        0,
        0,
        23.1,
        13.0,
        6.0,
        15.5,
        5.6,
        9.6,
        0.9,
        song=0.85,
        bo=None if xa else mau(NGOI, "3C6E51"),
        dua=(18.5, 9),
    )
    o.hop(KEM, -15.2, 15.2, -5.3, 5.3, 9.3, 11.6)
    if not xa:
        for i in range(9):
            o.tam(GO_TOI, o.mat(0, -5.3, 0), (i - 4) * 3.3, 10.0, 2.4, 1.1, -0.05, 0.08)
    o.mai(
        NGOI_XANH,
        0,
        0,
        17.4,
        7.6,
        11.4,
        13.2,
        0,
        15.8,
        0.9,
        song=0.85,
        bo=mau(NGOI, "3C6E51"),
        dua=(15.2, 5.3),
    )
    o.bac(SAN_DA, -5, 5, -13, -15, 1.5)
    # Hai nhà hai bên sân, quay vào giữa.
    for x, y, a, b, g, z in (
        (-38.2, -33.2, 11.2, 6.8, 90, 0.5),
        (35, -33.7, 11.6, 4.4, -90, 0.5),
        (-38, -97.3, 14.2, 8.0, 90, 0.0),
        (39.2, -98.6, 14.2, 8.0, -90, 0.0),
    ):
        t = Khoi(xa)
        t.nhe = True
        nha_co(t, 0, 0, a, b, 0, 3.6, b * 0.62, gian=5, dua=1.2, cong=0.6, cot=GO_NAU, **k)
        o.gop(t, x, y, z, g)
    # Đình thờ Khổng Tử, Khuê Văn Các hai tầng, cổng.
    for x, y, a, b, h, tang, z0 in (
        (-0.6, -42.5, 5.2, 3.5, 3.6, 1, 0.5),
        (-0.4, -130.2, 6.7, 4.9, 4.2, 2, 0),
        (0.0, -154.1, 4.1, 3.8, 4.4, 1, 0),
    ):
        o.hop(SAN_DA, x - a - 0.4, x + a + 0.4, y - b - 0.4, y + b + 0.4, z0, z0 + 0.5)
        z = z0 + 0.5
        for i in range(tang):
            q = 1 - 0.25 * i
            for sx in (-1, 0, 1) if a > 5 else (-1, 1):
                for sy in (-1, 1):
                    o.cot(GO_NAU, x + sx * a * 0.85 * q, y + sy * b * 0.85 * q, 0.25, z, z + h, 8)
            if i:
                o.hop(KEM, x - a * 0.5, x + a * 0.5, y - b * 0.45, y + b * 0.45, z, z + h)
            last = i == tang - 1
            o.mai(
                NGOI_XANH,
                x,
                y,
                (a + 1.2) * q,
                (b + 1.2) * q,
                z + h - 0.2,
                a * (0.5 if last else 0.75),
                0 if last else b * 0.72,
                z + h + (b * 0.75 if last else 1.4),
                0.6,
                song=0.5,
                bo=mau(NGOI, "3C6E51"),
                dua=(a * q, b * q),
            )
            z += h + (0 if last else 1.2)
    # Hồ Tịnh Quang và đường đi quanh.
    o.hop(SAN_DA, -26.5, 26.5, -116.5, -66, 0, 0.35)
    o.hop(mau(KINH, "4C7A74"), -19, 19, -110, -73, 0.3, 0.4)
    return o


def duc_ba(xa):
    """Nhà thờ Đức Bà: thân gạch đỏ 93 m, hai tháp chuông 57,6 m, thánh giá tới 60,5 m, vòm mái 21 m."""
    o = Khoi(xa)
    o.nhe = True
    gach, vien, chop = mau(GACH, "A9593F"), mau(DA, "D6C6A8"), mau(KIM, "AEB6BC")
    ngoi, kinh = mau(NGOI, "A65A42"), mau(KINH, "3B4A58")
    o.hop(SAN_DA, -18, 18, -45.6, 45, 0, 0.6)
    y0, y1 = -36, 26
    # Gian bên và gian giữa.
    o.hop(gach, -13.2, 13.2, y0, y1, 0.6, 10.5)
    o.hop(vien, -13.4, 13.4, y0, y1, 10.0, 10.6)
    o.hop(gach, -6.8, 6.8, y0, y1 + 3, 10.5, 16.8)
    o.hop(vien, -7, 7, y0, y1 + 3, 16.4, 16.9)
    for s in (-1, 1):  # mái gian bên
        o.add(
            [
                P(s * x, y, z + e)
                for e in (0, 0.25)
                for y in (y0 + 3, y1)
                for x, z in ((13.6, 10.5), (6.8, 13.4))
            ],
            [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
            ngoi,
        )
    t = Khoi(xa)
    t.mai_hoi(ngoi, 0, 0, (y1 + 3 - y0) / 2, 7.6, 16.7, 22.0, song=0.6, hoi=gach)
    o.gop(t, 0, (y0 + y1 + 3) / 2, 0, 90)
    # Cánh ngang.
    o.hop(gach, -17, 17, -4.4, 7, 0.6, 12.5)
    t = Khoi(xa)
    t.mai_hoi(ngoi, 0, 0, 17.4, 6.3, 12.4, 17.8, song=0.6, hoi=gach, dua=0.3)
    o.gop(t, 0, 1.3)
    # Hậu cung tròn và các nhà nguyện quanh.
    k = o.n(16, 8)
    o.tron(gach, 0, 28, [(7.6, 0.6), (7.6, 14.4)], k)
    o.tron(vien, 0, 28, [(7.8, 14.2), (7.8, 14.7)], k)
    o.tron(ngoi, 0, 28, [(8.0, 14.6), (0.3, 20.4)], k)
    for i in range(5) if not xa else ():
        a = math.radians(-20 + i * 55)
        x, y = 10.4 * math.cos(a), 30 + 10.0 * math.sin(a)
        o.tron(gach, x, y, [(3.6, 0.6), (3.6, 7.2)], o.n(10, 6))
        o.tron(ngoi, x, y, [(3.9, 7.1), (0.2, 10.4)], o.n(10, 6))
    for s in (-1, 1):
        f, g = o.mat(s * 13.2, 0, s * 90), o.mat(s * 6.8, 0, s * 90)
        for i in range(o.n(9, 3)):
            u = (-31 + i * o.n(6.0, 22)) * s
            if -6 < u * s < 9:
                continue
            o.cua(f, u, 3.2, 2.0, 5.2, kinh, vien, 1.0)
            if not xa:
                o.cua(g, u, 13.7, 1.6, 2.2, kinh, vien, 0.8)
            if not xa:
                o.tam(gach, f, u + 3.0, 0.6, 1.0, 9.0, -0.1, 0.9)
        o.cua(o.mat(s * 17, 1.3, s * 90), 0, 3, 4.2, 7.4, kinh, vien, 2.1)
    # Mặt tiền giữa hai tháp.
    f = o.mat(0, -40, 0)
    o.hop(gach, -6.4, 6.4, -40, y0, 0.6, 18)
    o.phang(gach, [(-6.4, 18), (6.4, 18), (0, 25.2)], f, -4, 0)
    if not xa:
        for s in (-1, 1):
            o.phang(vien, [(s * 6.6, 17.8), (s * 6.6, 18.5), (0, 25.8), (0, 25.1)], f, -0.2, 0.25)
    o.day_cua(f, (-4.2, 0, 4.2), 0.6, 2.5, 5.2, TOI, vien, 1.25)
    o.day_cua(f, (-3.4, 0, 3.4), 8.0, 1.5, 2.8, kinh, vien, 0.75)
    n = o.n(24, 8)
    vong = lambda r, z: [
        (math.cos(i / n * math.tau) * r, z + math.sin(i / n * math.tau) * r) for i in range(n)
    ]
    o.phang(vien, vong(2.75, 14.4), f, -0.1, 0.2)
    o.phang(kinh, vong(2.3, 14.4), f, 0, 0.26)
    if not xa:
        for i in range(8):
            a = i * math.pi / 4
            o.phang(
                vien,
                vong(0.5, 0)
                and [
                    (
                        1.5 * math.cos(a) + 0.42 * math.cos(j / 8 * math.tau),
                        14.4 + 1.5 * math.sin(a) + 0.42 * math.sin(j / 8 * math.tau),
                    )
                    for j in range(8)
                ],
                f,
                0,
                0.32,
            )
    o.phang(TRANG, vong(1.1, 21), f, 0, 0.25)  # đồng hồ
    # Hai tháp chuông.
    for s in (-1, 1):
        x, y, r = s * 9.9, -40.4, 3.9
        o.hop(gach, x - r, x + r, y - r, y + r, 0.6, 36.6)
        for z in (7.6, 15.6, 24.6, 35.7):
            o.hop(vien, x - r - 0.3, x + r + 0.3, y - r - 0.3, y + r + 0.3, z, z + 0.7, 0.05)
        for h in (0, 90, 180, 270):
            a = math.radians(h)
            g = o.mat(x + math.sin(a) * r, y - math.cos(a) * r, h)
            if xa and h == 180:
                continue
            if not xa or h == 0:
                o.cua(g, 0, 1.0 if h == 0 else 2.4, 2.4, 5.4 if h == 0 else 3.8, TOI, vien, 1.2)
            for u in (-1.2, 1.2) if not xa else (0,):
                w = 1.3 if not xa else 3.4
                o.cua(g, u, 9.4, w, 4.0, kinh, vien, 0.6)
                if xa:
                    o.tam(TOI, g, 0, 26.8, 3.2, 6.4, -0.05, 0.08)
                    continue
                o.cua(g, u, 17.6, w, 4.6, kinh, vien, 0.65)
                o.cua(g, u, 26.8, w, 6.6, TOI, vien, 0.65)
            for u in (-3.45, 3.45) if not xa else ():
                o.tam(vien, g, u, 0.6, 0.6, 36, -0.05, 0.14)
        # Chóp kim loại tám cạnh, có cửa mái ở chân.
        o.tron(chop, x, y, [(4.5, 36.5), (4.5, 37.0), (3.3, 38.6), (0.22, 57.4)], 8, math.pi / 8)
        for h in (0, 90, 180, 270) if not xa else ():
            a = math.radians(h)
            g = o.mat(x + math.sin(a) * 3.6, y - math.cos(a) * 3.6, h)
            o.phang(chop, [(-0.95, 37), (0.95, 37), (0.95, 40), (0, 43), (-0.95, 40)], g, -1.8, 0)
            o.tam(TOI, g, 0, 37.6, 1.0, 2.6, -0.1, 0.06, 0.6)
            for q in (-1, 1):
                o.tron(
                    chop,
                    x + q * 3.7 * math.cos(a) - 3.7 * math.sin(a),
                    y + q * 3.7 * math.sin(a) + 3.7 * math.cos(a),
                    [(0.4, 36.9), (0.4, 38.8), (0.03, 41)],
                    4,
                    math.pi / 4,
                )
        o.hop(chop, x - 0.12, x + 0.12, y - 0.12, y + 0.12, 57.2, 60.5)
        o.hop(chop, x - 1.0, x + 1.0, y - 0.12, y + 0.12, 58.9, 59.2)
    o.bac(SAN_DA, -6, 6, -45.6, -47.4, 0.6)
    return o


def landmark_81(xa):
    """Landmark 81: bó ống vuông cao thấp khác nhau quanh lõi, đế thương mại, cao 461,2 m."""
    o = Khoi(xa)
    kinh, kinh2, nep = mau(KINH, "7FA3B8"), mau(KINH, "6A8FA6"), mau(KIM, "C6D0D6")
    de = mau(DA, "CFCBC2")
    # Đế theo đường nền OSM (rút gọn các góc).
    nen = [
        (-42.8, -31.1),
        (-34.7, -31.1),
        (-34.7, -50.3),
        (-25.7, -51.1),
        (-25.5, -61.7),
        (-16.3, -62.5),
        (-16.4, -72.6),
        (9.3, -72.4),
        (9.2, -63.4),
        (17.6, -62.9),
        (18.2, -53.5),
        (27.9, -44.7),
        (35.3, -44.9),
        (35.8, -36.9),
        (49.1, -39.0),
        (53.4, -18.3),
        (62.8, -17.5),
        (63.1, -10.8),
        (45.9, -9.7),
        (47.7, 35.2),
        (16.2, 36.1),
        (16.6, 64.7),
        (-6.2, 66.5),
        (-7.7, 46.3),
        (-39.8, 46.8),
    ]
    o.san(de, nen, 0, 22)
    o.san(kinh2, [(x * 1.004, y * 1.004) for x, y in nen], 4, 9)
    o.san(kinh2, [(x * 1.004, y * 1.004) for x, y in nen], 12, 19)
    o.san(XAM, [(x * 0.97, y * 0.97) for x, y in nen], 21.9, 22.4)
    # Ống vuông: 6 x 5 ô phủ khối 56 x 62 m, cao dần về lõi (phần 300 m theo OSM lệch về +x).
    cao = [
        [0, 176, 212, 188, 0],
        [168, 236, 292, 262, 180],
        [214, 306, 366, 340, 236],
        [226, 330, 392, 366, 252],
        [180, 268, 318, 284, 196],
        [0, 186, 222, 198, 0],
    ]
    dx, dy = 55.8 / 5, 62.2 / 6
    for i, row in enumerate(cao):
        for j, h in enumerate(row):
            if not h:
                continue
            x, y = -12.7 + (j + 0.5) * dx, -28.8 + (i + 0.5) * dy
            m = kinh if (i + j) % 2 else kinh2
            o.hop(m, x - dx / 2 + 0.25, x + dx / 2 - 0.25, y - dy / 2 + 0.25, y + dy / 2 - 0.25, 22, h)
            o.hop(nep, x - dx / 2 + 0.6, x + dx / 2 - 0.6, y - dy / 2 + 0.6, y + dy / 2 - 0.6, h, h + 1.2)
            if xa:
                continue
            lang = lambda a, b: cao[a][b] if 0 <= a < 6 and 0 <= b < 5 else 22
            for g, z0 in (
                (0, lang(i - 1, j)),
                (180, lang(i + 1, j)),
                (90, lang(i, j + 1)),
                (270, lang(i, j - 1)),
            ):
                z0 = max(z0, 22)
                if h - z0 < 8:
                    continue
                w, d = (dx, dy) if g % 180 == 0 else (dy, dx)
                a = math.radians(g)
                f = o.mat(x + math.sin(a) * (d / 2 - 0.25), y - math.cos(a) * (d / 2 - 0.25), g)
                for u in (-0.44, 0, 0.44):
                    o.tam(nep, f, u * w, z0, 0.45 if u else 0.28, h - z0 + 1.0, -0.05, 0.4)
                z = z0 + 7.6 - (z0 - 22) % 7.6
                while z < h - 2:
                    o.tam(nep, f, 0, z, w - 0.6, 0.5, -0.05, 0.22)
                    z += 7.6
    # Đỉnh: ba khối thu nhỏ và cột ăng-ten.
    x, y = -12.7 + 2.5 * dx, -28.8 + 3.5 * dy
    for r, z0, z1 in ((4.2, 392, 408), (3.0, 408, 424), (1.9, 424, 440)):
        o.hop(kinh, x - r, x + r, y - r, y + r, z0, z1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                o.hop(nep, x + sx * r - 0.3, x + sx * r + 0.3, y + sy * r - 0.3, y + sy * r + 0.3, z0, z1 + 1)
    o.ong(nep, (x, y, 439), (x, y, 461.2), 0.9, 0.25)
    return o


def toa_thanh(xa):
    """Tòa Thánh Tây Ninh: thân 91,6 x 23,6 m, hai lầu chuông trống cao 36 m, Nghinh Phong Đài và Bát Quái Đài trên mái."""
    o = Khoi(xa)
    o.nhe = True
    vang, kem, xanh = mau(VOI, "E0AE4E"), mau(VOI, "F1E2B5"), mau(VOI, "3F62A8")
    ngoi, do = mau(NGOI, "A14B34"), mau(VOI, "B23A33")
    o.hop(SAN_GACH, -12, 12, -44, 45.8, 0, 1.2)
    # Thân: hiên cột hai bên, tường, mái ba cấp giật từ trước ra sau.
    n = o.n(9, 3)
    for i in range(n):
        ya, yb = -35 + i * 74 / n, -35 + (i + 1) * 74 / n
        z = 1.2 + i * 0.18
        o.hop(vang, -8.6, 8.6, ya, yb, 1.2, 9.2 + i * 0.18)
        for s in (-1, 1):
            o.add(
                [
                    P(s * x, y, zz + e + i * 0.18)
                    for e in (0, 0.22)
                    for y in (ya, yb + 0.25)
                    for x, zz in ((12.4, 5.9), (8.2, 7.4))
                ],
                [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
                ngoi,
            )
            o.hop(kem, s * 11.6, s * 12.0, ya, yb, 5.2 + i * 0.18, 5.9 + i * 0.18)
            o.cot(kem, s * 11.7, ya + 0.5, 0.34, 1.2, 5.4 + i * 0.18, 8)
            f = o.mat(s * 8.6, (ya + yb) / 2, s * 90)
            o.cua(f, 0, 1.6, 3.2, 3.4, xanh, kem)
            if not xa:
                o.cot(kem, s * 11.7, (ya + yb) / 2 + 0.5, 0.34, 1.2, 5.4 + i * 0.18, 8)
                o.tam(xanh, f, 0, 7.8 + i * 0.18, 5.6, 0.9, 0, 0.1)
                o.lan_can(xanh, (s * 11.9, ya + 0.6), (s * 11.9, yb - 0.4), 1.2, 0.8, 2, 0.12)
        t = Khoi(xa)
        t.mai_hoi(ngoi, 0, 0, (yb - ya) / 2 + 0.2, 9.4, 0, 3.6, hoi=vang, song=0.9)
        o.gop(t, 0, (ya + yb) / 2, 9.1 + i * 0.18, 90)
    # Mặt tiền giữa: sảnh, ban công, tầng trên có Thiên Nhãn, tượng Di Lặc trên nóc.
    o.hop(vang, -5.4, 5.4, -43, -34, 1.2, 15.4)
    f = o.mat(0, -43, 0)
    o.cua(f, 0, 1.2, 4.2, 4.6, TOI, kem)
    for x in (-4.4, -2.9, 2.9, 4.4) if not xa else ():
        o.cot(do, x, -44.6, 0.32, 1.2, 6.2, 10)
    k = o.n(10, 4)
    o.san(
        kem,
        [(-5.6, -42.8)]
        + [(-5.6 * math.cos(math.pi * i / k), -43.4 - 2.4 * math.sin(math.pi * i / k)) for i in range(k + 1)]
        + [(5.6, -42.8)],
        6.1,
        6.6,
    )
    q = [(-5.4 * math.cos(math.pi * i / k), -43.4 - 2.2 * math.sin(math.pi * i / k)) for i in range(k + 1)]
    for a, b in zip(q, q[1:]) if not xa else ():
        o.lan_can(xanh, a, b, 6.6, 0.9, 1.0, 0.12)
    o.day_cua(f, (-3.3, 0, 3.3), 6.7, 1.7, 2.9, TOI, xanh, o.n(0.85, 0))
    o.mai(ngoi, 0, -39.6, 6.6, 4.9, 10.6, 5.0, 3.4, 11.6, 0.5, bo=xanh, dua=(5.4, 3.6))
    o.tam(kem, f, 0, 11.6, 3.2, 3.0, -0.05, 0.12)
    r = o.n(16, 8)
    o.phang(
        xanh,
        [(math.cos(i / r * math.tau) * 1.15, 13.1 + math.sin(i / r * math.tau) * 1.15) for i in range(r)],
        f,
        0,
        0.2,
    )
    o.phang(TRANG, [(-0.8, 13.1), (0, 12.75), (0.8, 13.1), (0, 13.5)], f, 0, 0.28)
    o.day_cua(f, (-3.7, 3.7), 11.8, 1.5, 2.2, TOI, xanh, o.n(0.75, 0))
    o.mai(ngoi, 0, -39, 6.7, 5.0, 15.1, 3.4, 1.4, 17.2, 0.6, bo=xanh, dua=(5.4, 4))
    o.tron(
        vang,
        0,
        -40.5,
        [(1.0, 17.0), (1.0, 17.5), (0.75, 17.8), (0.85, 18.3), (0.5, 18.9), (0.36, 19.4), (0.05, 19.8)][
            :: o.n(1, 3)
        ],
        12,
    )
    # Hai lầu Chuông, Trống.
    for s in (-1, 1):
        x, y = s * 8.7, -40.4
        z = 1.2
        for i, (a, h) in enumerate(((3.3, 9.0), (3.0, 3.6), (2.55, 11.0), (2.75, 3.6), (2.2, 4.0))):
            o.hop(vang, x - a, x + a, y - a, y + a, z, z + h, 0.05)
            for g in (0, 90, 180, 270):
                c = math.radians(g)
                w = o.mat(x + math.sin(c) * a, y - math.cos(c) * a, g)
                if xa and (g in (180, 90 if s < 0 else 270) or i != 2):
                    continue
                if i in (0, 2):
                    if not xa:
                        o.tam(
                            kem,
                            w,
                            0,
                            z + h * 0.42 if i == 0 else z + 1.0,
                            a * 1.15,
                            h * 0.45 if i == 0 else h * 0.8,
                            -0.05,
                            0.1,
                        )
                    o.tam(
                        xanh,
                        w,
                        0,
                        z + h * 0.45 if i == 0 else z + 1.4,
                        a * 0.85,
                        h * 0.39 if i == 0 else h * 0.72,
                        0,
                        0.16,
                    )
                    if i == 0:
                        o.tam(mau(VOI, "3E6B4B"), w, 0, z + 0.8, a * 0.85, 2.4, -0.05, 0.12)
                elif not xa:
                    o.phang(
                        TOI,
                        [
                            (
                                math.cos(j / 14 * math.tau) * 0.75,
                                z + h * 0.5 + math.sin(j / 14 * math.tau) * 0.75,
                            )
                            for j in range(14)
                        ],
                        w,
                        0,
                        0.1,
                    )
            z += h
            if i < 4 and xa:
                o.khoi(ngoi, x, y, [(a + 0.9, a + 0.9, z - 0.1), (a * 0.92, a * 0.92, z + 0.55)])
                z += 0.4
            elif i < 4:
                o.mai(
                    ngoi,
                    x,
                    y,
                    a + 1.0,
                    a + 1.0,
                    z - 0.1,
                    a * 0.92,
                    a * 0.92,
                    z + 0.55,
                    0.45,
                    bo=do,
                    bo_r=0.12,
                    dua=(a, a),
                    nv=2,
                    nu=o.n(6, 2),
                )
                z += 0.4
            if i == 3:
                for p, q in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                    if not xa:
                        o.lan_can(
                            do,
                            (x + p[0] * 2.7, y + p[1] * 2.7),
                            (x + q[0] * 2.7, y + q[1] * 2.7),
                            z,
                            0.8,
                            0.9,
                            0.1,
                        )
        if xa:
            o.khoi(ngoi, x, y, [(3.0, 3.0, z - 0.1), (0.3, 0.3, z + 2.0)])
            continue
        o.mai(
            ngoi,
            x,
            y,
            3.0,
            3.0,
            z - 0.1,
            0.5,
            0.5,
            z + 1.2,
            0.5,
            bo=do,
            bo_r=0.12,
            dua=(2.2, 2.2),
            nv=2,
            nu=o.n(6, 2),
        )
        o.tron(
            mau(VANG, "C99A3B"), x, y, [(0.3, z + 1.1), (0.55, z + 1.6), (0.15, z + 2.1), (0.03, z + 2.6)], 8
        )
    # Nghinh Phong Đài giữa mái: đế vuông, thân tròn, vòm.
    y = -14
    o.hop(vang, -3.2, 3.2, y - 3.2, y + 3.2, 11, 15.5, 0.05)
    o.tron(vang, 0, y, [(2.8, 15.4), (2.8, 18.6), (3.5, 18.8), (3.5, 19.1)][:: o.n(1, 3)], 16)
    for i in range(o.n(8, 0)):
        o.tam(
            TOI,
            o.mat(math.sin(i * math.pi / 4) * 2.75, y - math.cos(i * math.pi / 4) * 2.75, i * 45),
            0,
            16,
            1.0,
            2.0,
            -0.1,
            0.1,
            0.5,
        )
    o.tron(
        mau(VOI, "9CB4C9"),
        0,
        y,
        [(3.0, 19.1), (2.7, 20.4), (1.8, 21.6), (0.5, 22.3), (0.05, 23.4)][:: o.n(1, 2)],
        16,
    )
    # Bát Quái Đài tám cạnh ở cuối, ba tầng mái.
    y, t0 = 38.4, math.pi / 8
    z = 1.2
    for a, h in ((9.0, 8.6), (6.6, 5.6), (4.6, 4.4), (3.0, 3.0)):
        o.tron(vang, 0, y, [(a, z), (a, z + h)], 8, t0)
        o.tron(
            ngoi,
            0,
            y,
            [
                (a - 0.2, z + h - 0.5),
                (a + 1.1, z + h - 0.45),
                (a + 1.1, z + h - 0.25),
                (a * 0.72, z + h + 0.9),
            ][o.n(0, 2) :],
            8,
            t0,
        )
        for i in range(8 if not xa else 0):
            c = i * math.pi / 4
            R = a * math.cos(math.pi / 8)
            o.cua(
                o.mat(math.sin(c) * R, y - math.cos(c) * R, i * 45),
                0,
                z + h * 0.25,
                a * 0.3,
                h * 0.45,
                xanh,
                kem,
                a * 0.15,
            )
        z += h + 0.2
    o.tron(
        vang,
        0,
        y,
        [(2.2, z), (2.0, z + 1.4), (1.2, z + 2.4), (0.3, z + 3.0), (0.05, z + 4.2)][:: o.n(1, 2)],
        12,
    )
    o.bac(SAN_DA, -5, 5, -44, -45.9, 1.2)
    return o


def dong_thap(xa):
    """Chùa Vĩnh Tràng: dãy nhà nối nhau 75,6 x 23,6 m, mặt tiền vàng kiểu Á Âu có vòm cung và ba đỉnh trang trí."""
    o = Khoi(xa)
    o.nhe = True
    vang, kem, nau = mau(VOI, "DDA93F"), mau(VOI, "F3E3B4"), mau(VOI, "A8653A")
    o.hop(SAN_DA, -11.8, 11.8, -37.7, 37.8, 0, 1.2)
    # Mặt tiền: hành lang vòm và hai đầu nhô ra.
    o.hop(vang, -11.4, 11.4, -34.2, -30, 1.2, 7.4)
    for s in (-1, 1):
        o.hop(vang, s * 7.6, s * 11.7, -37.4, -30, 1.2, 8.4)
        o.hop(kem, s * 7.4, s * 11.9, -37.6, -30, 7.6, 8.1, 0.05)
        f = o.mat(s * 9.65, -37.4, 0)
        o.cua(f, 0, 1.4, 2.3, 4.6, TOI, kem, 1.15)
        o.phang(vang, [(-2, 8.3), (2, 8.3), (1.7, 9.5), (0.8, 10.4), (-0.8, 10.4), (-1.7, 9.5)], f, -0.5, 0)
        if not xa:
            o.phang(
                kem, [(-1.3, 8.6), (1.3, 8.6), (1.0, 9.4), (0.5, 9.9), (-0.5, 9.9), (-1.0, 9.4)], f, 0, 0.12
            )
            for u in (-1.85, 1.85):
                o.tron(
                    kem,
                    s * 9.65 + u,
                    -37.2,
                    [(0.25, 8.3), (0.25, 9.2), (0.4, 9.4), (0.3, 9.8), (0.04, 10.2)],
                    8,
                )
                o.tam(nau, f, u, 1.2, 0.45, 6.3, 0, 0.15)
        o.cua(o.mat(s * 11.7, -33.8, s * 90), 0, 1.4, 2.3, 4.6, TOI, kem, 1.15)
    f = o.mat(0, -34.2, 0)
    o.day_cua(f, [(i - 2) * 2.95 for i in range(5)], 1.4, 1.9, 4.3, TOI, kem, 0.95)
    for i in range(6 if not xa else 0):
        o.cot(nau, (i - 2.5) * 2.95, -34.6, 0.2, 1.2, 6.2, 10)
    o.hop(kem, -7.6, 7.6, -34.9, -30, 6.4, 7.0, 0.05)
    o.hop(vang, -7.6, 7.6, -34.7, -34.1, 7.0, 8.0)
    # Đỉnh giữa nhiều cấp.
    for a, z0, z1 in ((4.2, 8.0, 9.2), (2.6, 9.2, 10.4), (1.3, 10.4, 12.0)):
        o.hop(vang, -a, a, -34.7, -34.0, z0, z1)
        o.hop(kem, -a - 0.2, a + 0.2, -34.9, -33.8, z1 - 0.25, z1, 0.04)
    o.phang(mau(NGOI, "B5532F"), [(-1.8, 12), (1.8, 12), (0, 13.6)], f, -0.2, 0.6)
    o.lan_can(kem, (-7.4, -36.2), (-2.4, -36.2), 1.2, 0.9, 0.8, 0.16)
    o.lan_can(kem, (2.4, -36.2), (7.4, -36.2), 1.2, 0.9, 0.8, 0.16)
    o.bac(SAN_DA, -2.2, 2.2, -37.7, -39.6, 1.2)
    # Các nếp nhà phía sau: tiền đường, chính điện, nhà tổ, nhà hậu; xen sân trong.
    for y, b, h, noc in (
        (-24, 6.0, 4.6, 4.2),
        (-10, 7.0, 4.8, 4.8),
        (12, 6.0, 4.4, 4.0),
        (30, 7.0, 4.4, 4.2),
    ):
        o.hop(vang, -11, 11, y - b, y + b, 1.2, 1.2 + h)
        o.mai(
            NGOI_DO, 0, y, 12.0, b + 0.9, 1.0 + h, 8.6, 0, 1.2 + h + noc, 0.4, song=0.45, bo=kem, dua=(11, b)
        )
        for s in (-1, 1):
            o.day_cua(
                o.mat(s * 11, y, s * 90),
                (-3, 0, 3) if not xa else (0,),
                2.2,
                1.4 if not xa else 5,
                2.4,
                GO_TOI,
                kem,
            )
    for s in (-1, 1):
        o.hop(vang, s * 8.4, s * 11, -3, 23, 1.2, 4.6)
        t = Khoi(xa)
        t.mai_hoi(NGOI_DO, 0, 0, 13, 2.0, 4.4, 5.9, song=0.45)
        o.gop(t, s * 9.7, 10, 0, 90)
    return o


def vinh_long(xa):
    """Chùa Âng: chính điện Khmer 36 x 24 m trên nền 2 m, mái ba cấp, đầu hồi nhọn, đầu đao rắn Naga."""
    o = Khoi(xa)
    vang, kem, ngoi, ngoi2 = mau(VOI, "D8AE4C"), mau(VOI, "EBD9A0"), mau(NGOI, "A9523A"), mau(NGOI, "8A3F2E")
    o.hop(SAN_DA, -12, 12, -18, 18, 0, 1.0, 0.05)
    o.hop(mau(DA, "9FA39C"), -10.4, 10.4, -16.4, 16.4, 1.0, 2.0, 0.05)
    for sy in (0, 180):
        t = Khoi(xa)
        for x in (-5.5, 5.5):
            t.bac(SAN_DA, x - 1.4, x + 1.4, -16.4, -20, 2.0)
        o.gop(t, xoay=sy)
    for a, b in (
        ((-10.2, -16.2), (10.2, -16.2)),
        ((10.2, -16.2), (10.2, 16.2)),
        ((10.2, 16.2), (-10.2, 16.2)),
        ((-10.2, 16.2), (-10.2, -16.2)),
    ):
        o.lan_can(vang, a, b, 2.0, 0.8, 1.6, 0.2)
    # Hàng hiên cột vòm bao quanh, tường trong.
    o.hop(vang, -6.2, 6.2, -11.4, 11.4, 2.0, 9.2)
    for h, d, L, k in ((0, 14.2, 17.2, 6), (180, 14.2, 17.2, 6), (90, 8.8, 27.8, 9), (270, 8.8, 27.8, 9)):
        a = math.radians(h)
        f = o.mat(math.sin(a) * d, -math.cos(a) * d, h)
        o.tam(vang, f, 0, 5.4, L, 0.9, -0.4, 0.1)
        for i in range(k):
            u = (i / (k - 1) - 0.5) * (L - 0.5)
            o.tam(kem, f, u, 2.0, 0.55, 3.6, -0.5, 0.0)
            if i < k - 1 and not xa:
                w = (L - 0.5) / (k - 1) - 0.55
                m = u + (L - 0.5) / (k - 1) / 2
                q = (
                    [(m - w / 2, 5.5), (m - w / 2, 4.6)]
                    + [
                        (m - w / 2 * math.cos(math.pi * j / 8), 4.6 + 0.75 * math.sin(math.pi * j / 8))
                        for j in range(1, 8)
                    ]
                    + [(m + w / 2, 4.6), (m + w / 2, 5.5)]
                )
                o.phang(vang, q, f, -0.35, 0.02)
        g = o.mat(
            math.sin(a) * (11.4 if h % 180 == 0 else 6.2), -math.cos(a) * (11.4 if h % 180 == 0 else 6.2), h
        )
        o.day_cua(
            g,
            (-3.2, 3.2) if h % 180 == 0 else (-8, -4, 0, 4, 8) if not xa else (-6, 0, 6),
            2.0,
            1.6,
            3.0,
            GO_DO,
            kem,
        )
    # Mái hiên bao quanh rồi hai cấp mái dốc, mỗi cấp ba nếp lùi dần.
    o.mai(ngoi, 0, 0, 10.2, 15.6, 6.1, 6.1, 11.3, 8.4, 0.3, vong=1.0, song=0.5, bo=kem, dua=(8.8, 14.2))
    for i, (b, L, z0, z1) in enumerate(
        ((7.2, 12.2, 8.85, 12.0), (5.2, 11.0, 11.0, 15.4), (4.6, 7.4, 12.4, 17.0))
    ):
        t = Khoi(xa)
        t.mai_hoi(ngoi if i % 2 == 0 else ngoi2, 0, 0, L, b, z0, z1, hoi=kem, dua=0.7, song=0.5, bo=vang)
        o.gop(t, 0, 0, 0, 90)
        for s in (-1, 1):
            f = o.mat(0, s * (L - 0.7), 0 if s < 0 else 180)
            if i:
                o.phang(
                    mau(VANG, "C48F2F"),
                    [(-b * 0.5, z0 + 0.5), (b * 0.5, z0 + 0.5), (0, z1 - (z1 - z0) * 0.32)],
                    f,
                    -0.05,
                    0.12,
                )
            # Đuôi rắn Naga ở nóc và diềm.
            pts = [(0, 0), (0.5, 0.9), (0.45, 1.8), (0.95, 2.9)]
            for p, q in zip(pts, pts[1:]):
                o.ong(
                    vang,
                    (0, s * (L + p[0]), z1 + p[1]),
                    (0, s * (L + q[0]), z1 + q[1]),
                    0.18 - 0.03 * p[1],
                    0.15 - 0.03 * p[1],
                    5,
                )
            if not xa:
                for e in (-1, 1):
                    o.ong(vang, (e * b, s * L, z0), (e * (b + 0.9), s * (L + 0.3), z0 + 0.9), 0.16, 0.05, 5)
    # Tháp nhọn trên nóc.
    o.tron(
        vang,
        0,
        0,
        [(1.2, 16.2), (1.2, 17.4), (0.7, 17.8), (0.75, 18.6), (0.35, 19.2), (0.35, 19.8), (0.04, 22.0)],
        8,
    )
    return o


def mieu_ba(xa):
    """Miếu Bà Chúa Xứ Núi Sam: nền 28 x 25,8 m chữ quốc, mái tam cấp ngói xanh, góc vểnh như cánh buồm."""
    o = Khoi(xa)
    o.nhe = True
    kem, da, bo = mau(VOI, "ECE8D8"), mau(DA, "A69F8E"), mau(NGOI, "C9D3C0")
    o.hop(SAN_GACH, -14.6, 14.6, -13.4, 13.4, 0, 0.5)
    o.hop(kem, -12.2, 12.2, -11.2, 11.2, 0.5, 5.0)
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        d, w = (11.2, 12.2) if h % 180 == 0 else (12.2, 11.2)
        f = o.mat(math.sin(a) * d, -math.cos(a) * d, h)
        # Mảng tường đá có ô tròn ở góc, cửa gỗ ở giữa.
        for s in (-1, 1):
            o.tam(da, f, s * (w - 2.6), 0.5, 5.2, 4.0, -0.05, 0.25)
            k = o.n(18, 8)
            for r, m, e in ((1.15, KEM, 0.32), (0.95, GO_TOI, 0.36)):
                o.phang(
                    m,
                    [
                        (s * (w - 2.6) + math.cos(i / k * math.tau) * r, 2.5 + math.sin(i / k * math.tau) * r)
                        for i in range(k)
                    ],
                    f,
                    0,
                    e,
                )
        k = o.n(5, 3)
        o.day_cua(
            f,
            [(i - (k - 1) / 2) * 2 * (w - 5.4) / k for i in range(k)],
            0.6,
            2 * (w - 5.4) / k * 0.72,
            3.1,
            mau(KINH, "6B4A32"),
            GO_NAU,
        )
        if not xa:
            for i in range(7):
                o.tam(GO_NAU, f, (i / 6 * 2 - 1) * (w - 0.3), 0.5, 0.45, 4.3, -0.05, 0.4)
    # Mái hiên rồi ba lớp mái chồng lên.
    z = 4.8
    for a, b, a2, b2, h, tuong, cong in (
        (15.4, 14.4, 9.8, 9.0, 2.2, 1.5, 1.1),
        (11.3, 10.5, 7.6, 6.9, 1.7, 1.2, 1.2),
        (9.0, 8.3, 4.6, 4.2, 1.9, 2.9, 1.2),
    ):
        o.mai(
            NGOI_XANH, 0, 0, a, b, z, a2, b2, z + h, cong, song=0.55, bo=bo, bo_r=0.2, dua=(a - 2.2, b - 2.2)
        )
        z += h - 0.15
        o.hop(kem, -a2 + 0.4, a2 - 0.4, -b2 + 0.4, b2 - 0.4, z, z + tuong)
        if not xa:
            for g in (0, 90, 180, 270):
                c = math.radians(g)
                d, w = (b2 - 0.4, a2 - 0.4) if g % 180 == 0 else (a2 - 0.4, b2 - 0.4)
                f = o.mat(math.sin(c) * d, -math.cos(c) * d, g)
                k = max(3, round(w))
                for i in range(k):
                    o.tam(
                        GO_DO if tuong > 2 else GO_TOI,
                        f,
                        (i - (k - 1) / 2) * 2 * w / k,
                        z + 0.3,
                        1.2 * w / k,
                        tuong - 0.6,
                        -0.05,
                        0.08,
                    )
        z += tuong - 0.15
    o.mai(NGOI_XANH, 0, 0, 6.4, 5.9, z, 0.5, 0.5, z + 3.3, 1.3, song=0.55, bo=bo, bo_r=0.2, dua=(4.2, 3.8))
    o.tron(bo, 0, 0, [(0.5, z + 3.2), (0.75, z + 3.7), (0.3, z + 4.3), (0.04, z + 5.0)], 10)
    # Sảnh trước có mái riêng.
    for x in (-3.2, 3.2):
        o.cot(mau(DA, "A8766A"), x, -16.4, 0.35, 0, 4.6, 12)
    o.hop(SAN_GACH, -4.4, 4.4, -17.4, -13.3, 0, 0.35)
    o.mai(NGOI_XANH, 0, -14.8, 4.9, 3.4, 4.6, 2.6, 0, 7.4, 0.9, song=0.55, bo=bo, bo_r=0.16, dua=(3.4, 2))
    # Nền OSM dài 28,1 m theo trục trước - sau, rộng 25,8 m.
    a, b = 25.8 / 28.1, 28.1 / 25.8
    o.tri = [
        ([(Vector((c.x * a, c.y * b, c.z)), Vector((n.x / a, n.y / b, n.z)).normalized()) for c, n in row], m)
        for row, m in o.tri
    ]
    return o


def cau_can_tho(xa):
    """Cầu Cần Thơ, tim cầu theo x, đầu Vĩnh Long ở +x. Mặt sông z = 0. Nhịp chính 550 m, đoạn dây văng 1.010 m, trụ chữ Y ngược 175,3 m."""
    o = Khoi(xa)
    bt, dam, cap = mau(BT, "C9C7BF"), mau(BT, "A9A79F"), mau(KIM, "D9A93A")
    duong, vach = mau(DUONG, "55575A"), mau(VOI, "ECEBE6")
    X0, L = 155.0, 1375.0
    tru = (X0 - 275, X0 + 275)
    # Mặt cầu: phẳng cong nhẹ ở giữa, hai đầu dẫn thấp dần tới 6 m.
    z_mat = lambda x: (
        43.5 - 3.0 * ((x - X0) / 505) ** 2
        if abs(x - X0) <= 505
        else 40.5 - (abs(x - X0) - 505) * (34.5 / ((L - X0 if x > X0 else L + X0) - 505))
    )
    k = o.n(110, 11)
    xs = [-L + 2 * L * i / k for i in range(k + 1)]
    for m, y0, y1, d0, d1 in (
        (bt, -11.55, 11.55, -2.7, 0.0),
        (duong, -9.6, -0.5, -0.1, 0.06),
        (duong, 0.5, 9.6, -0.1, 0.06),
    ):
        poly = [(x, z_mat(x) + d1) for x in xs] + [(x, z_mat(x) + d0) for x in xs[::-1]]
        o.phang(m, poly, lambda u, v, d, y0=y0, y1=y1: P(u, y1 + (y0 - y1) * d, v), 0, 1)
    for y in (-11.3, 11.3):
        poly = [(x, z_mat(x) + 1.0) for x in xs] + [(x, z_mat(x) - 0.05) for x in xs[::-1]]
        o.phang(vach, poly, lambda u, v, d, y=y: P(u, y + 0.2 - 0.4 * d, v), 0, 1)
    if not xa:
        for i in range(170):
            x = -L + 10 + i * 16.1
            for y in (-5.2, 5.2):
                o.hop(vach, x, x + 6, y - 0.12, y + 0.12, z_mat(x) - 0.3, z_mat(x + 3) + 0.12)
    # Trụ dẫn mỗi 50 m và trụ neo của đoạn dây văng.
    x = -L + 25
    while x < L:
        if abs(x - X0) > 430 and not (xa and int((x + L) / 50) % 3):
            h = z_mat(x) - 2.6
            for y in (-5.5, 5.5) if not xa else (0,):
                o.hop(dam, x - 1.1, x + 1.1, y - 1.3, y + 1.3, 0, h - 1.5)
            if xa:
                x += 50
                continue
            o.hop(dam, x - 1.4, x + 1.4, -9.5, 9.5, h - 1.8, h)
        x += 50
    # Trụ tháp chữ Y ngược.
    for xt in tru:
        o.hop(dam, xt - 11, xt + 11, -20, 20, 0, 5.5, 0.3)
        zd = z_mat(xt)
        for s in (-1, 1):
            o.vong(
                bt,
                [
                    [P(xt + a * w, s * yy + b * d, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    for z, yy, w, d in (
                        (5.4, 11.5, 4.2, 2.6),
                        (zd - 4, 15.5, 3.8, 2.4),
                        (118, 3.2, 3.4, 2.5),
                        (128, 2.0, 3.3, 2.2),
                    )
                ],
            )
        o.hop(bt, xt - 3.2, xt + 3.2, -15, 15, zd - 7.5, zd - 3.4)
        o.khoi(bt, xt, 0, [(3.5, 5.2, 119), (3.3, 3.8, 128), (3.1, 3.4, 171), (2.6, 2.9, 175.3)])
        # 216 bó cáp, hai mặt phẳng.
        n = o.n(27, 5)
        for h in (-1, 1):
            for i in range(n):
                t = (i + 1) / n
                xa_ = (
                    xt + h * (14 + (258 - 14) * t) if (h > 0) == (xt < X0) else xt + h * (14 + (226 - 14) * t)
                )
                zt = 130 + 40 * t
                for s in (-1, 1):
                    day_cap(
                        o, cap, (xt + h * 2.4, s * 2.6, zt), (xa_, s * 10.9, z_mat(xa_) + 0.3), o.n(0.16, 0.3)
                    )
    return o


def mui_ca_mau(xa):
    """Mốc tọa độ quốc gia GPS 0001: bệ đá, khối mốc sao đỏ, sân tròn đường kính 31,7 m theo lối đi trong OSM. Cỡ mốc ước tính."""
    o = Khoi(xa)
    da, trang, do = mau(DA, "BDB7AB"), mau(DA, "E7E3D8"), mau(VOI, "C0322B")
    k = o.n(40, 12)
    o.tron(SAN_GACH, 0, 0, [(15.8, 0), (15.8, 0.4)], k) if not xa else o.san(
        SAN_GACH,
        [(15.8 * math.cos(i / k * math.tau), 15.8 * math.sin(i / k * math.tau)) for i in range(k)],
        0,
        0.4,
    )
    o.tron(da, 0, 0, [(7.6, 0.4), (7.6, 0.7), (7.2, 0.7), (7.2, 1.0)], o.n(32, 8))
    # Hoa văn sao bốn cánh chỉ hướng quanh mốc.
    for i in range(8):
        a = i * math.pi / 4
        R = 6.6 if i % 2 == 0 else 4.6
        o.san(
            do if i % 2 == 0 else mau(DA, "8F8A80"),
            [
                (R * math.cos(a), R * math.sin(a)),
                (1.7 * math.cos(a + math.pi / 8), 1.7 * math.sin(a + math.pi / 8)),
                (0.2 * math.cos(a + math.pi), 0.2 * math.sin(a + math.pi)),
                (1.7 * math.cos(a - math.pi / 8), 1.7 * math.sin(a - math.pi / 8)),
            ],
            0.98,
            1.05,
        )
    o.tron(trang, 0, 0, [(1.7, 1.0), (1.7, 1.35), (1.35, 1.35), (1.35, 1.6)], o.n(8, 4), math.pi / 4)
    o.khoi(trang, 0, 0, [(0.62, 0.62, 1.6), (0.5, 0.5, 2.7), (0.44, 0.44, 2.8)])
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        f = o.mat(math.sin(a) * 0.56, -math.cos(a) * 0.56, h)
        o.phang(
            do,
            [
                (
                    math.cos(math.pi / 2 + i * math.pi / 5) * 0.24 * (1 if i % 2 == 0 else 0.382),
                    2.2 + math.sin(math.pi / 2 + i * math.pi / 5) * 0.24 * (1 if i % 2 == 0 else 0.382),
                )
                for i in range(10)
            ],
            f,
            -0.05,
            0.06,
        )
    for i in range(24 if not xa else 0):
        a, b = (i + j for j in (0, 1))
        if i in (17, 18):
            continue
        p, q = ((15.3 * math.cos(v / 24 * math.tau), 15.3 * math.sin(v / 24 * math.tau)) for v in (a, b))
        o.lan_can(trang, p, q, 0.4, 0.9, 2.0, 0.16)
    # Biểu tượng con thuyền phía sau mốc.
    n = o.n(12, 5)
    rows = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        w, z0, z1 = 1.5 * (1 - abs(t) ** 2.2) + 0.08, 0.5 + 1.5 * abs(t) ** 2.4, 2.0 + 1.9 * abs(t) ** 2.0
        rows.append(
            [
                P(7.6 * t, 10.6 - w * 0.45, z0),
                P(7.6 * t, 10.6 + w * 0.45, z0),
                P(7.6 * t, 10.6 + w, z1),
                P(7.6 * t, 10.6 - w, z1),
            ]
        )
    o.vong(trang, rows)
    o.ong(trang, (0.6, 10.6, 1.5), (0.6, 10.6, 10.4), 0.16, 0.1)
    k = o.n(8, 3)
    buom = []
    for i in range(k + 1):
        t = i / k
        z, w = 2.8 + 7.2 * t, 4.4 * (1 - t) ** 0.8 + 0.15
        cong = 0.8 * math.sin(math.pi * t)
        buom.append(
            [P(0.4 - w, 10.45 - cong, z), P(0.4, 10.45, z), P(0.4, 10.6, z), P(0.4 - w, 10.6 - cong, z)]
        )
    o.vong(mau(VOI, "D95B3A"), buom)
    return o


def cot_co_ca_mau(xa):
    """Cột cờ Hà Nội tại Mũi Cà Mau: ba bậc đế vuông theo nền OSM 48,3 x 45,2 m, thân bát giác, lầu đỉnh; cao 41 m."""
    o = Khoi(xa)
    gach, dam, vien = mau(GACH, "9C6A50"), mau(GACH, "7F5441"), mau(DA, "CDBFA6")
    z = 0
    for a, b, h in ((21.6, 23.6, 3.6), (14.6, 15.4, 4.2), (8.4, 8.4, 5.2)):
        o.khoi(gach, 0, 0, [(a, b, z), (a - 0.35, b - 0.35, z + h)])
        o.hop(vien, -a, a, -b, b, z + h - 0.4, z + h + 0.03, 0.05)
        q = [(-a + 0.2, -b + 0.2), (a - 0.2, -b + 0.2), (a - 0.2, b - 0.2), (-a + 0.2, b - 0.2)]
        for i in range(4):
            o.lan_can(dam, q[i], q[(i + 1) % 4], z + h, 1.0, 2.4, 0.3)
        for g in (0, 90, 180, 270):
            c = math.radians(g)
            d = b if g % 180 == 0 else a
            o.cua(
                o.mat(math.sin(c) * (d - 0.15), -math.cos(c) * (d - 0.15), g),
                0,
                z,
                2.2,
                h * 0.72,
                TOI,
                vien,
                1.1,
            )
        if z == 0:
            for g in (0, 180):
                t = Khoi(xa)
                t.bac(SAN_DA, 4, 8, -b, -b - 6.5, h)
                o.gop(t, xoay=g)
        z += h
    t0 = math.pi / 8
    o.tron(dam, 0, 0, [(4.6, z), (4.6, z + 1.0)], 8, t0)
    o.tron(gach, 0, 0, [(3.9, z + 0.9), (2.9, 33.0)], 8, t0)
    if not xa:
        for k in range(8):
            c = k * math.pi / 4
            for i in range(5):
                zz = z + 4 + i * 3.1
                r = (3.9 - (zz - z) * 0.05) * math.cos(math.pi / 8)
                o.phang(
                    TOI,
                    [(-0.35, zz), (0.35, zz), (0.35, zz + 0.5), (0, zz + 0.85), (-0.35, zz + 0.5)],
                    o.mat(math.sin(c) * r, -math.cos(c) * r, k * 45),
                    -0.1,
                    0.12,
                )
    o.tron(vien, 0, 0, [(3.0, 32.7), (3.9, 33.4), (3.9, 33.9)], 8, t0)
    o.tron(gach, 0, 0, [(2.7, 33.8), (2.7, 37.2)], 8, t0)
    for k in range(8):
        c = k * math.pi / 4
        r = 2.7 * math.cos(math.pi / 8)
        o.tam(
            TOI,
            o.mat(math.sin(c) * r, -math.cos(c) * r, k * 45),
            0,
            34.4,
            1.1,
            2.0,
            -0.1,
            0.08,
            0 if xa else 0.5,
        )
    o.tron(vien, 0, 0, [(3.2, 37.1), (3.2, 37.6)], 8, t0)
    o.tron(dam, 0, 0, [(2.8, 37.5), (0.5, 39.2), (0.5, 41.0)], 8, t0)
    o.co_(0, 0, 40.8, 9, 6, 0.14, 11.5)
    return o


MAU = {
    "my-son": my_son,
    "po-nagar": po_nagar,
    "ga-da-lat": ga_da_lat,
    "dong-nai": dong_nai,
    "duc-ba": duc_ba,
    "landmark-81": landmark_81,
    "toa-thanh": toa_thanh,
    "dong-thap": dong_thap,
    "vinh-long": vinh_long,
    "mieu-ba": mieu_ba,
    "cau-can-tho": cau_can_tho,
    "mui-ca-mau": mui_ca_mau,
    "cot-co-ca-mau": cot_co_ca_mau,
}

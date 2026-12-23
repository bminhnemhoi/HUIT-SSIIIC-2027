"""Danh thắng miền Bắc. Mỗi hàm nhận `xa` và trả về một Khoi; số đo và nguồn ghi ở vi_tri.py."""

import math

from khoi import CAY, DA, GACH, GO, KIM, KINH, NGOI, VOI, Khoi, P, mau

NGOI_DO, NGOI_SAM, BO = mau(NGOI, "A2513A"), mau(NGOI, "84503E"), mau(NGOI, "7A4A3A")
GO_DO, GO_NAU, GO_TOI = mau(GO, "8E3326"), mau(GO, "6B4630"), mau(GO, "3A261C")
TRANG, KEM, XAM = mau(VOI, "E9E5DA"), mau(VOI, "E6D9B8"), mau(DA, "9C9A95")
KINH_TOI, TOI = mau(KINH, "26323B"), mau(VOI, "2B2A2A")
CO_XANH, SAN_GACH, SAN_DA = mau(CAY, "6E8B4A"), mau(GACH, "B0705A"), mau(DA, "B9B4A8")


def nha_co(
    o,
    cx,
    cy,
    a,
    b,
    z0,
    cao,
    noc,
    ngoi=NGOI_SAM,
    bo=BO,
    tuong=KEM,
    cot=GO_DO,
    dua=1.4,
    cong=0.7,
    gian=5,
    hien=1.4,
    nen=0.5,
    noc_co=0.62,
    song=0.32,
):
    """Nhà gỗ truyền thống: nền đá, hàng cột hiên, tường, cửa bức bàn, mái bốn dốc góc đao."""
    if nen:
        o.hop(SAN_DA, cx - a - 0.6, cx + a + 0.6, cy - b - 0.6, cy + b + 0.6, z0, z0 + nen, 0.05)
    z = z0 + nen
    o.hop(tuong, cx - a, cx + a, cy - b + hien, cy + b, z, z + cao)
    f = o.mat(cx, cy - b + hien, 0)
    for i in range(gian):
        u = (i - (gian - 1) / 2) * 2 * a / gian
        o.cua(f, u, z, 2 * a / gian * 0.8, cao * 0.82, GO_DO if not o.xa else GO_NAU, GO_TOI)
        if not o.xa:
            for k in range(-1, 2):
                o.tam(GO_TOI, f, u + k * 2 * a / gian * 0.2, z, 0.06, cao * 0.8, 0.1, 0.2)
    for i in range(gian + 1):
        x = cx + (i - gian / 2) * 2 * (a - 0.15) / gian
        if not o.xa or i in (0, gian):
            o.cot(cot, x, cy - b + 0.2, 0.17, z, z + cao, 8)
    ze = z + cao - 0.25
    o.mai(
        ngoi, cx, cy, a + dua, b + dua, ze, a * noc_co, 0.0, z + cao + noc, cong, song=song, bo=bo, dua=(a, b)
    )
    return z + cao + noc


def lang_bac(xa):
    o = Khoi(xa)
    da, dam, sang, do = mau(DA, "8F8C88"), mau(DA, "6E6A67"), mau(DA, "A9A6A1"), mau(DA, "5E2A2A")
    # Ba bậc nền tam cấp, trên có dải cây; lối chính giữa.
    for a, b, z0, z1 in (
        (20.55, 18.15, 0, 2.6),
        (17.6, 16.4, 2.6, 5.2),
        (15.4, 14.6, 5.2, 7.8),
        (13.55, 12.95, 7.8, 9.4),
        (11.55, 11.2, 9.4, 10.4),
    ):
        o.hop(da, -a, a, -b, b, z0, z1, 0.08)
        o.hop(sang, -a - 0.12, a + 0.12, -b - 0.12, b + 0.12, z1 - 0.35, z1 + 0.02)
    if not xa:
        for z, a, b in ((2.62, 19.3, 17.4), (5.22, 16.6, 15.6)):
            for s in (-1, 1):
                o.hop(CO_XANH, s * 6, s * a, -b - 0.35, -b + 0.35, z, z + 0.6, 0.1)
                o.hop(CO_XANH, s * a - 0.35, s * a + 0.35, -b, b, z, z + 0.6, 0.1)
    o.bac(sang, -4.2, 4.2, -14.6, -21.5, 5.2)
    for s in (-1, 1):
        o.hop(dam, s * 4.2, s * 5.2, -20.5, -14.5, 0, 5.9, 0.05)
    # Cửa vào và khối sảnh.
    o.hop(da, -5.2, 5.2, -16.4, -12, 5.2, 10.2, 0.05)
    f = o.mat(0, -16.4, 0)
    o.cua(f, 0, 5.2, 3.6, 3.9, TOI, dam)
    # Lõi và hàng cột năm chiếc mỗi mặt.
    o.hop(dam, -7.4, 7.4, -7.35, 7.35, 10.4, 18.25)
    n = 5
    for i in range(n):
        for j in range(n):
            if i in (0, n - 1) or j in (0, n - 1):
                x, y = (i / (n - 1) - 0.5) * 17.6, (j / (n - 1) - 0.5) * 17.4
                o.hop(sang, x - 0.62, x + 0.62, y - 0.62, y + 0.62, 10.4, 17.6, 0.1)
    # Mái ba cấp.
    o.hop(da, -9.1, 9.1, -9.0, 9.0, 17.4, 18.4)
    o.hop(sang, -9.75, 9.75, -9.65, 9.65, 18.25, 20.5, 0.15)
    o.hop(da, -8.25, 8.25, -8.15, 8.15, 20.5, 20.9)
    o.hop(sang, -6.4, 6.4, -6.3, 6.3, 20.9, 21.6, 0.1)
    # Dòng chữ đỏ mận ở mặt trước: chỉ là các vạch, không chép kiểu chữ.
    g = o.mat(0, -9.65, 0)
    for i in range(1 if xa else 17):
        if xa:
            o.tam(do, g, 0, 19.0, 11, 0.8, -0.05, 0.06)
        elif i not in (3, 8, 11, 15):
            o.tam(do, g, (i - 8) * 0.68, 18.95, 0.46, 0.85, -0.05, 0.06)
    # Hai lễ đài dài 65 m ở hai bên.
    for x, y in ((60.3, -9.7), (-61.8, -12.1)):
        o.hop(da, x - 30, x + 30, y + 1.2, y + 8.1, 0, 5.2, 0.05)
        k = o.n(9, 3)
        o.prism(
            sang,
            [(y + 1.2, 0), (y + 1.2, 5.0)]
            + [
                q
                for i in range(k)
                for q in (
                    (y + 1.2 - 9.0 * i / k, 5.0 - 4.2 * i / k),
                    (y + 1.2 - 9.0 * (i + 1) / k, 5.0 - 4.2 * i / k),
                )
            ][1:]
            + [(y - 7.8, 0)],
            x - 32.8,
            x + 32.8,
        )
    return o


def khue_van_cac(xa):
    o = Khoi(xa)
    voi = mau(VOI, "D9CDB4")
    o.hop(SAN_GACH, -3.4, 3.4, -3.4, 3.4, 0, 0.55, 0.05)
    o.bac(SAN_DA, -1.2, 1.2, -3.4, -4.3, 0.55)
    for x in (-1, 1):
        for y in (-1, 1):
            o.hop(voi, x * 1.35, x * 2.35, y * 1.35, y * 2.35, 0.55, 4.3, 0.06)
            o.hop(voi, x * 1.27, x * 2.43, y * 1.27, y * 2.43, 4.0, 4.25)
    # Gác gỗ sơn đỏ, bốn mặt cửa tròn tỏa tia.
    o.hop(GO_DO, -2.65, 2.65, -2.65, 2.65, 4.3, 4.6)
    o.hop(GO_DO, -1.75, 1.75, -1.75, 1.75, 4.6, 6.9)
    for x in (-1, 1):
        for y in (-1, 1):
            o.cot(GO_DO, x * 2.3, y * 2.3, 0.13, 4.6, 6.75, 8)
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        f = o.mat(math.sin(a) * 1.75, -math.cos(a) * 1.75, h)
        vong = lambda r, n: [
            (math.cos(i / n * math.tau) * r, 5.8 + math.sin(i / n * math.tau) * r) for i in range(n)
        ]
        o.phang(mau(GO, "C4543A"), vong(0.92, o.n(24, 8)), f, -0.05, 0.08)
        o.phang(TOI, vong(0.72, o.n(24, 8)), f, 0, 0.11)
        if not xa:
            for i in range(12):
                t = i / 12 * math.tau
                c, s = math.cos(t), math.sin(t)
                o.phang(
                    GO_DO,
                    [
                        (c * r - s * w, 5.8 + s * r + c * w)
                        for r, w in ((0.2, -0.04), (0.8, -0.05), (0.8, 0.05), (0.2, 0.04))
                    ],
                    f,
                    0.05,
                    0.15,
                )
            o.phang(GO_DO, vong(0.24, 12), f, 0.05, 0.16)
        g = o.mat(math.sin(a) * 2.55, -math.cos(a) * 2.55, h)
        q = [g(u, 0, 0)[4:6] for u in (-2.5, 2.5)]
        o.lan_can(GO_DO, q[0], q[1], 4.6, 0.65, 0.42, 0.08)
    # Hai tầng mái ngói.
    o.mai(
        NGOI_DO, 0, 0, 3.55, 3.55, 6.55, 1.75, 1.75, 7.45, 0.45, song=0.26, bo=TRANG, bo_r=0.1, dua=(2.4, 2.4)
    )
    o.hop(GO_DO, -1.6, 1.6, -1.6, 1.6, 7.3, 7.95)
    o.mai(NGOI_DO, 0, 0, 2.65, 2.65, 7.75, 1.15, 0, 9.1, 0.42, song=0.26, bo=TRANG, bo_r=0.1, dua=(1.6, 1.6))
    # Tường và hai cửa bên Bi Văn, Súc Văn.
    for s in (-1, 1):
        o.hop(voi, s * 2.6, s * 14.9, -0.22, 0.22, 0, 2.0)
        o.hop(voi, s * 18.1, s * 24, -0.22, 0.22, 0, 2.0)
        for x0, x1 in ((2.6, 14.9), (18.1, 24)):
            o.prism(NGOI_DO, [(-0.45, 1.95), (0.45, 1.95), (0, 2.4)], *sorted((s * x0, s * x1)))
        o.hop(voi, s * 14.9, s * 18.1, -0.65, 0.65, 0, 3.2, 0.03)
        for h in (0, 180):
            o.cua(o.mat(s * 16.5, -0.65 if h == 0 else 0.65, h), 0, 0, 1.4, 2.4, TOI, TRANG, 0.7)
        o.mai(
            NGOI_DO,
            s * 16.5,
            0,
            2.0,
            1.05,
            3.1,
            1.1,
            0,
            4.0,
            0.25,
            song=0.26,
            bo=TRANG,
            bo_r=0.08,
            dua=(1.5, 0.6),
        )
    return o


def lung_cu(xa):
    o = Khoi(xa)
    da, dam, vien = mau(DA, "CBBFA6"), mau(DA, "8D8577"), mau(DA, "E2D8C2")
    t = math.pi / 8
    o.tron(SAN_DA, 0, 0, [(9.3, 0), (9.3, 0.9)], 8, t)
    o.tron(dam, 0, 0, [(6.2, 0.9), (6.2, 1.5)], 8, t)
    for i in range(8):
        a, b = (t + (i + k) * math.pi / 4 for k in (0, 1))
        if i != 5:
            o.lan_can(
                vien,
                (9.0 * math.cos(a), 9.0 * math.sin(a)),
                (9.0 * math.cos(b), 9.0 * math.sin(b)),
                0.9,
                0.9,
                1.7,
                0.16,
            )
    o.bac(SAN_DA, -2.2, 2.2, -8.55, -10.4, 0.9)
    # Chân tháp phình, thân bát giác 3,8 m, đài trên loe ra, tổng 20,25 m.
    o.tron(
        da,
        0,
        0,
        [
            (3.6, 1.5),
            (3.6, 4.6),
            (3.2, 5.1),
            (2.15, 5.6),
            (1.98, 17.2),
            (2.2, 17.6),
            (3.0, 18.7),
            (3.0, 19.15),
        ],
        8,
        t,
    )
    o.tron(vien, 0, 0, [(3.75, 4.35), (3.75, 4.75)], 8, t)
    o.tron(vien, 0, 0, [(2.25, 16.6), (2.25, 16.95)], 8, t)
    o.tron(vien, 0, 0, [(3.12, 18.7), (3.12, 19.15)], 8, t)
    for i in range(8):
        a, b = (t + (i + k) * math.pi / 4 for k in (0, 1))
        o.lan_can(
            vien,
            (2.95 * math.cos(a), 2.95 * math.sin(a)),
            (2.95 * math.cos(b), 2.95 * math.sin(b)),
            19.15,
            1.1,
            1.0,
            0.12,
        )
        h = i * 45
        c = math.radians(h)
        f = o.mat(math.sin(c) * 3.33, -math.cos(c) * 3.33, h)
        if h == 0:
            o.cua(f, 0, 1.5, 1.2, 2.2, GO_TOI, vien)
        elif not xa:  # phù điêu mặt trống đồng
            n = 20
            for r, m, d in (
                (1.0, mau(KIM, "8A6A3A"), 0.08),
                (0.72, mau(KIM, "A9854A"), 0.12),
                (0.3, mau(KIM, "8A6A3A"), 0.16),
            ):
                o.phang(
                    m,
                    [
                        (math.cos(k / n * math.tau) * r, 3.05 + math.sin(k / n * math.tau) * r)
                        for k in range(n)
                    ],
                    f,
                    -0.05,
                    d,
                )
        if i % 2 == 0 and not xa:
            g = o.mat(math.sin(c) * 1.9, -math.cos(c) * 1.9, h)
            for z in (8, 11, 14):
                o.cua(g, 0, z, 0.4, 0.9, TOI, vien, nep=0.08)
    o.co_(0, 0, 19.15, 9, 6, 0.12, 14.0)
    return o


def nha_hat_hai_phong(xa):
    o = Khoi(xa)
    vang, chi, xanh = mau(VOI, "E9BE5C"), mau(VOI, "F4DDA0"), mau(GO, "3F5B4A")
    ngoi = mau(NGOI, "8A8F92")
    # Khối chính 49 x 29 m theo nền OSM; mặt trước là cạnh hẹp hơn 18,6 m nhô ra.
    o.hop(SAN_DA, -14.4, 14.4, -24.5, 24.5, 0, 0.9)
    o.bac(SAN_DA, -10.5, 10.5, -24.5, -28.0, 0.9, 6)
    # Hiên hai bên một tầng.
    for s in (-1, 1):
        o.hop(vang, s * 9.3, s * 13.2, -17, 20, 0.9, 5.4)
        o.prism(xanh, [(-17.6, 5.3), (20.6, 5.3), (20.6, 5.7), (-17.6, 5.7)], *sorted((s * 9.2, s * 14.2)))
        o.day_cua(
            o.mat(s * 13.2, 1.5, s * 90), [(i - 3) * 5.2 for i in range(7)], 1.2, 1.7, 3.2, KINH_TOI, chi
        )
        o.lan_can(chi, (s * 14.2, -24.2), (s * 14.2, 24.2), 0.9, 0.8, 2.2, 0.2)
    # Thân khán phòng và khối sân khấu cao phía sau.
    o.hop(vang, -9.3, 9.3, -19.5, 23.5, 0.9, 13.0)
    o.hop(chi, -9.6, 9.6, -19.7, 23.7, 12.6, 13.2)
    o.mai(ngoi, 0, 2, 9.3, 21.2, 13.2, 0.8, 13, 15.6, day=0.1, dua=(9, 21))
    o.hop(vang, -8.4, 8.4, 11.5, 23.0, 13.0, 17.4)
    o.hop(chi, -8.7, 8.7, 11.2, 23.3, 17.2, 17.7)
    for s in (-1, 1):
        o.day_cua(o.mat(s * 9.3, 2, s * 90), [(i - 3) * 5.4 for i in range(7)], 7.0, 1.6, 3.4, KINH_TOI, chi)
    # Mặt tiền: bốn cột cao suốt hai tầng giữa hai trụ, ba cửa vòm, mái đua, tường chắn.
    o.hop(vang, -9.9, 9.9, -23.2, -19.4, 0.9, 14.0)
    f = o.mat(0, -23.2, 0)
    for u in (-4.3, 0, 4.3):
        o.cua(f, u, 0.9, 2.3, 4.6, KINH_TOI, chi, 1.15)
        o.cua(f, u, 6.8, 2.1, 4.2, KINH_TOI, chi)
        o.tam(chi, f, u, 6.0, 3.2, 0.7, 0, 0.35)
    for s in (-1, 1):
        o.hop(vang, s * 7.4, s * 10.2, -24.2, -22, 0.9, 14.0)
        o.hop(chi, s * 7.7, s * 9.9, -24.35, -24.1, 1.6, 12.6)
        o.cua(o.mat(s * 8.8, -24.35, 0), 0, 7.2, 1.0, 2.6, KINH_TOI, vang)
    for u in (-6.45, -2.15, 2.15, 6.45):
        o.cot(chi, u, -23.9, 0.48, 1.7, 12.0, 14, 0.4)
        o.hop(chi, u - 0.65, u + 0.65, -24.5, -23.2, 0.9, 1.75)
        o.hop(chi, u - 0.68, u + 0.68, -24.5, -23.2, 11.9, 12.5)
    o.hop(chi, -10.5, 10.5, -24.9, -19.2, 12.5, 13.3)
    o.hop(vang, -10.2, 10.2, -24.5, -19.4, 13.3, 15.4)
    o.hop(chi, -10.5, 10.5, -24.8, -19.2, 15.4, 15.8)
    o.hop(chi, -3.4, 3.4, -24.7, -23.8, 15.8, 16.6)
    for u in (-9.6, -5, 5, 9.6):
        o.tron(chi, u, -24.1, [(0.3, 15.8), (0.45, 16.4), (0.2, 16.8), (0.05, 17.2)], 8)
    return o


def chua_keo(xa):
    """Gác chuông ba tầng mái, cao 11,04 m; nền gạch vuông."""
    o = Khoi(xa)
    o.hop(SAN_GACH, -5.6, 5.6, -5.6, 5.6, 0, 0.45, 0.05)
    o.hop(SAN_DA, -4.6, 4.6, -4.6, 4.6, 0.45, 0.85, 0.05)
    go = mau(GO, "6E4A33")

    def tang(z, r, cao, n):
        for i in range(n):
            for j in range(n):
                if i in (0, n - 1) or j in (0, n - 1):
                    o.cot(
                        go,
                        (i / (n - 1) - 0.5) * 2 * r,
                        (j / (n - 1) - 0.5) * 2 * r,
                        0.2 if r > 3 else 0.14,
                        z,
                        z + cao,
                        8,
                    )

    def con_son(z, r, ra):  # các lớp con sơn đỡ mái
        for h in (0, 90, 180, 270):
            a = math.radians(h)
            f = o.mat(math.sin(a) * r, -math.cos(a) * r, h)
            k = 9
            for i in range(k):
                u = (i / (k - 1) - 0.5) * 2 * r
                for q in range(3):
                    o.phang(
                        go,
                        [
                            (u - 0.07, z + q * 0.22),
                            (u + 0.07, z + q * 0.22),
                            (u + 0.07, z + q * 0.22 + 0.15),
                            (u - 0.07, z + q * 0.22 + 0.15),
                        ],
                        f,
                        0,
                        ra * (q + 1) / 3,
                    )

    # Tầng dưới: tường ván, cửa bốn mặt.
    tang(0.85, 3.7, 3.2, 4)
    o.hop(go, -2.5, 2.5, -2.5, 2.5, 0.85, 4.2)
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        o.cua(o.mat(math.sin(a) * 2.5, -math.cos(a) * 2.5, h), 0, 0.85, 2.0, 2.6, GO_TOI, GO_DO)
    if not xa:
        con_son(3.55, 3.5, 1.5)
    o.mai(NGOI_SAM, 0, 0, 5.3, 5.3, 3.95, 2.75, 2.75, 5.5, 0.8, song=0.3, bo=BO, bo_r=0.13, dua=(3.7, 3.7))
    # Tầng hai: lan can, chuông.
    o.hop(go, -2.9, 2.9, -2.9, 2.9, 5.4, 5.65)
    tang(5.6, 2.35, 1.5, 3)
    for h in (0, 90, 180, 270):
        a = math.radians(h)
        g = o.mat(math.sin(a) * 2.75, -math.cos(a) * 2.75, h)
        q = [g(u, 0, 0)[4:6] for u in (-2.7, 2.7)]
        o.lan_can(go, q[0], q[1], 5.65, 0.6, 0.45, 0.08)
    o.hop(GO_TOI, -1.5, 1.5, -1.5, 1.5, 5.6, 7.4)
    if not xa:
        con_son(6.55, 2.35, 1.2)
    o.mai(NGOI_SAM, 0, 0, 3.9, 3.9, 6.95, 1.9, 1.9, 8.1, 0.65, song=0.3, bo=BO, bo_r=0.12, dua=(2.4, 2.4))
    o.hop(go, -2.0, 2.0, -2.0, 2.0, 8.0, 8.2)
    tang(8.2, 1.6, 1.0, 3)
    o.hop(GO_TOI, -1.0, 1.0, -1.0, 1.0, 8.2, 9.3)
    if not xa:
        con_son(8.6, 1.6, 1.0)
    o.mai(NGOI_SAM, 0, 0, 2.95, 2.75, 9.0, 1.5, 0, 10.7, 0.6, song=0.3, bo=BO, bo_r=0.12, dua=(1.6, 1.6))
    return o


def sa_pa(xa):
    o = Khoi(xa)
    da, chi, ngoi = mau(DA, "B9AE97"), mau(DA, "D3C9B2"), mau(NGOI, "9A4A36")
    # Thân chữ thập dọc theo y, tháp chuông ở mặt trước.
    o.hop(SAN_DA, -9.5, 9.5, -20.5, 20, 0, 0.6)
    o.bac(SAN_DA, -5, 5, -20.5, -22.5, 0.6)
    than = Khoi(xa)
    than.hop(da, -17.5, 17.5, -5.2, 5.2, 0.6, 6.0)
    than.mai_hoi(ngoi, 0, 0, 17.8, 5.8, 5.7, 11.0, hoi=da, dua=0.35, bo=ngoi, song=0.4)
    for s in (0, 180):
        f = than.mat(0, -5.2 if s == 0 else 5.2, s)
        than.day_cua(
            f, [(i - 3) * 4.4 for i in range(7) if abs(i - 3) != 2], 1.9, 1.2, 3.2, KINH_TOI, chi, 1.0
        )
        for i in range(8):
            than.phang(
                da,
                [
                    ((i - 3.5) * 4.4 - 0.35, 0.6),
                    ((i - 3.5) * 4.4 + 0.35, 0.6),
                    ((i - 3.5) * 4.4 + 0.35, 4.6),
                    ((i - 3.5) * 4.4 - 0.35, 5.2),
                ],
                f,
                0,
                0.7,
            )
    o.gop(than, 0, 2, 0, 90)
    o.hop(da, -9.0, 9.0, 6.5, 13.0, 0.6, 5.4)
    o.mai_hoi(ngoi, 0, 9.75, 9.4, 3.7, 5.2, 9.0, hoi=da, bo=ngoi, song=0.4)
    for s in (-1, 1):
        o.cua(o.mat(s * 9.0, 9.75, s * 90), 0, 1.6, 1.8, 4.2, KINH_TOI, chi, 1.5)
    # Mặt tiền thu hồi, tháp chuông 20 m có hai khe dọc dưới vòm nhọn.
    f = o.mat(0, -15.6, 0)
    o.phang(da, [(-6.3, 0.6), (6.3, 0.6), (6.3, 6.4), (0, 12.6), (-6.3, 6.4)], f, -0.6, 0.35)
    o.phang(chi, [(-6.6, 6.2), (0, 12.7), (6.6, 6.2), (6.6, 6.7), (0, 13.2), (-6.6, 6.7)], f, -0.7, 0.5)
    o.hop(da, -2.4, 2.4, -17.6, -13.0, 0.6, 17.4)
    for h, y in ((0, -17.6), (180, -13.0)):
        o.phang(da, [(-2.4, 17.4), (2.4, 17.4), (0, 20.0)], o.mat(0, y, h), -4.4 if h == 0 else -0.2, 0)
    for s in (-1, 1):
        o.add(
            [
                P(x, y, z)
                for z0, z1 in ((17.2, 20.05), (17.45, 20.3))
                for y in (-17.9, -12.7)
                for x, z in ((s * 2.75, z0), (0, z1))
            ],
            [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
            chi,
        )
    g = o.mat(0, -17.6, 0)
    o.cua(g, 0, 6.6, 2.7, 11.0, da, chi, 1.9, nep=0.25)
    for s in (-1, 1):
        o.cua(g, s * 0.55, 6.6, 0.55, 8.6, KINH_TOI, None, 0.5, day=0.2)
        o.tam(KINH_TOI, g, s * 0.55, 6.6, 0.55, 8.4, 0.1, 0.17, 0.4)
        o.hop(da, s * 2.4, s * 3.1, -17.4, -16.2, 0.6, 12.0)
    # Sảnh cửa có mái dốc.
    o.hop(da, -2.9, 2.9, -20.0, -17.0, 0.6, 4.6)
    p = Khoi(xa)
    p.mai_hoi(chi, 0, 0, 1.8, 3.3, 4.5, 7.0, hoi=da, dua=0.3)
    o.gop(p, 0, -18.6, 0, 90)
    o.cua(o.mat(0, -20.0, 0), 0, 0.6, 2.7, 4.2, TOI, chi, 1.7)
    # Thánh giá trên đỉnh.
    o.hop(XAM, -0.07, 0.07, -15.4, -15.2, 20.0, 21.6)
    o.hop(XAM, -0.42, 0.42, -15.4, -15.2, 20.95, 21.1)
    return o


MAU = {
    "lang-bac": lang_bac,
    "van-mieu": khue_van_cac,
    "lung-cu": lung_cu,
    "hai-phong": nha_hat_hai_phong,
    "chua-keo": chua_keo,
    "sa-pa": sa_pa,
}

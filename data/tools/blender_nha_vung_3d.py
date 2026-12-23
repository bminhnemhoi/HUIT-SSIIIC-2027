"""Dựng nhà vùng miền cho màn 3D cả nước: web/public/geo3d/vat-lieu/nha-vung.bin.

blender -b --factory-startup --python data/tools/blender_nha_vung_3d.py -- <thư mục ra> [thư mục ảnh xem trước] [lọc tên ảnh]

Khuôn đỉnh neo và mã phần y hệt nha.bin (xem blender_nha_3d.py); chỉ khác số mẫu. Kiểu nhà là minh họa, tự dựng toàn bộ.
Thứ tự mẫu (gần 0-9, xa 10-15), kèm cỡ dựng gốc dài x rộng x cao tường x cao mái (m):
  0 / 10 nhà ống phố Hà Nội 15 x 4,2 x 14,2 x 3,3. Mặt trước +X. Cao mái là chiều cao tầng 5: 0 thì còn 4 tầng.
  1 / 11 nhà sàn miền núi phía Bắc 12 x 8 x 5,2 x 3,4. Mặt trước -Y, sàn cao 2,2 m.
  2 / 12 nhà dài Tây Nguyên 36 x 6 x 3,9 x 3,0. Cửa chính ở đầu +X, sàn cao 1,1 m. Nên đặt màu mái nâu rơm.
  3 / 13 nhà ven kênh miền Tây 10 x 7 x 3,3 x 1,5. Mặt -Y là phía KÊNH (cọc xuống -2,6 m), +Y là phía đường.
  4, 5, 6 chung cư 40 x 18: đế (tầng 1, cao 4,2), MỘT tầng điển hình (cao 3,2), mái (cao tường = 0). 14: cả khối bản xa, 12 tầng.
  7, 8, 9 cao ốc kính 30 x 30: đế hai tầng (cao 9), MỘT tầng điển hình (cao 3,8), mái (cao tường = 0). 15: cả khối bản xa, 22 tầng.
Cách ghép khối cao tầng nhìn gần: đặt đế ở mặt đất; đặt mẫu tầng n lần, mỗi lần nâng thêm đúng cao tầng; đặt mẫu mái trên cùng.
Bản xa kéo giãn theo cao tường nên chỉ cần một lần đặt. Mẫu tầng và mái không có viền báo ngập.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_nha_3d import (BAR, CLOTH, DARK, GLASS, MOLD, PLAIN, RING, ROOF, SHEET, SHUTTER, SLAB, STEEL, TILE, TONE, WOOD, H, House, far_tank, lerp, pack, preview)

NEAR = ["ong-ha-noi", "nha-san", "nha-dai", "ven-kenh", "chung-cu-de", "chung-cu-tang", "chung-cu-mai", "cao-oc-de", "cao-oc-tang", "cao-oc-mai"]
FAR = ["ong-ha-noi-xa", "nha-san-xa", "nha-dai-xa", "ven-kenh-xa", "chung-cu-xa", "cao-oc-xa"]
FRONT_X = ("ong-ha-noi", "nha-dai")
SIDES = ("front", "back", "left", "right")


def bars(h, f, ua, u0, u1, za, z0, z1, d, n, w=0.02):
    for i in range(n):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        h.quad(BAR, f(ua, u - w, za, z0, d), f(ua, u + w, za, z0, d), f(ua, u + w, za, z1, d), f(ua, u - w, za, z1, d))


def ong_ha_noi(far=False):
    h = House(15, 4.2, 14.2, 3.3, 5)
    n, dep = 4, 0 if far else 0.14
    fl = lambda k: (k / n, 0 if k else -1.6)
    glass, wood, roll = (h.pane(), h.pane(WOOD), h.pane(SHUTTER)) if far else (h.casement(hood=False, bars=False), h.leaves(2), h.shutter())
    f = h.side("right")
    h.wall("right", fl(0), fl(1), [(0, 0.25, 1.35, (0, 0.05), (0, 2.75), roll), (0, -1.55, 0.35, (0, 0.05), (0, 2.4), h.pane(WOOD))], depth=dep)
    h.wall("left", fl(0), (1, 0), [(0, 0, 0.45, (k / n, 1.0 if k else 0.1), (k / n, 2.3), h.pane(GLASS if k else WOOD)) for k in range(1)], depth=0)
    for s in ("front", "back"):
        small = [] if far else [(-0.12, 0, 0.35, (0.5, 1.3), (0.5, 2.2), h.pane())]
        h.wall(s, fl(0), (0.5, 0))
        h.wall(s, (0.5, 0), (0.75, 0), small, depth=0)
        h.wall(s, (0.75, 0), (1, 0))

    def balcony(z, w, top=1):
        y = lambda s, o=0: (H, s * H, z, 0, o)
        h.box(SLAB, (H, -H, z, 0, 0, 0.05, -0.14), (H, H, z, 0, w, -0.05, 0.08))
        g = lambda a, x, q: (H, a * H, z, 0, x, -a * 0.08, q)
        for q in (0.92,) if far else (0.12, 0.5, 0.92):
            t = 0.05
            h.quad(BAR, g(-1, w - 0.04, q), g(1, w - 0.04, q), g(1, w - 0.04, q + t), g(-1, w - 0.04, q + t))
            for a in (-1, 1):
                h.quad(BAR, g(a, 0, q), g(a, w - 0.04, q), g(a, w - 0.04, q + t), g(a, 0, q + t))
        for i in range(5 if far else 22):
            y0 = -2.0 + 4.0 * i / (4 if far else 21)
            h.quad(BAR, *((H, 0, z, 0, w - 0.04, y0 + d, q) for d, q in ((-0.013, 0.1), (0.013, 0.1), (0.013, 0.95), (-0.013, 0.95))))

    for k in range(1, n):
        z = k / n
        h.wall("right", fl(k), fl(k + 1), [(0, -0.5, 0.85, (z, 0.1), (z, 2.55), wood), (0, 1.25, 0.42, (z, 0.95), (z, 2.55), glass)], depth=dep)
        if not far:
            # Phào quanh cửa và chỉ ngang từng tầng, kiểu nhà phố cũ.
            h.plate(f, MOLD, 0, -1.55, 0.55, z, 2.65, 2.8, -0.12, 0)
            h.plate(f, MOLD, 0, 0.72, 1.78, z, 2.65, 2.8, -0.12, 0)
        balcony(z, 0.95 if k < 3 else 0.6)
        if not far:
            h.strip(f, MOLD, (-H, 0), (H, 0), z, -0.3, -0.14, 0.1)
            if k == 2:  # khung sắt quây ban công
                for a in (-1, 1):
                    bars(h, lambda ua, u, za, q, d, a=a: (H, a * H, za, 0, u, -a * 0.09, q), 0, 0, 0.9, z, 0.95, 3.2, 0, 5, 0.012)
                for i in range(18):
                    y0 = -2.0 + 4.0 * i / 17
                    h.quad(BAR, *((H, 0, z, 0, 0.91, y0 + d, q) for d, q in ((-0.012, 0.95), (0.012, 0.95), (0.012, 3.2), (-0.012, 3.2))))
                for q in (2.0, 3.16):
                    h.box(BAR, (H, -H, z, 0, 0.89, 0.09, q), (H, H, z, 0, 0.93, -0.09, q + 0.04))
    # Trụ góc mặt tiền, mái hiên tôn tầng 1, biển hiệu, vỉa hè.
    for s in (-1, 1):
        lo, hi = sorted((0, -s * 0.24))
        h.hexa([f(s * H, o, z, q, d) for z, q in ((0, -1.6), (1, 0.0)) for d in (-0.1, 0.0) for o in (lo, hi)], MOLD)
    eave = lambda a, x, q: (H, a * H, 1 / n, 0, x, 0, q)
    if far:
        h.quad(SHEET, eave(-1, 1.6, -0.75), eave(1, 1.6, -0.75), eave(1, 0.02, -0.4), eave(-1, 0.02, -0.4))
    else:
        h.corrugated(lambda a: eave(a, 1.6, -0.78), lambda a: eave(a, 0.02, -0.4), 20, 0.03)
        h.fbox(f, CLOTH, 0, -1.9, 1.9, 1 / n, -0.36, 0.5, -1.06, -0.98)
        h.fbox(f, SHUTTER, 0, 1.95, 2.05, 2 / n, 0.3, 3.0, -1.35, -0.85)
        for k in (1, 2):
            h.aircon(h.side("back"), 0.36, k / n, 2.0)
        for y in (-1.9, 1.9):
            h.tube(MOLD, (H, 0, 0, 0, 0.12, y, 0), (H, 0, 1, 0, 0.12, y, -0.1), 0.045, n=5, cap=False)
    h.box(SLAB, (H, -H, 0, 0, 0, 0, -1.2), (H, H, 0, 0, 1.5, 0, 0.05))
    # Sàn tầng 4, lan can sân trước tầng 5, tường tầng 5 lùi vào.
    h.quad(SLAB, (-H, -H, 1, 0, 0, 0, 0), (H, -H, 1, 0, 0, 0, 0), (H, H, 1, 0, 0, 0, 0), (-H, H, 1, 0, 0, 0, 0))
    cut = 0.2
    wall = lambda x0, x1, y0, y1, q: h.box(PLAIN, (x0[0], y0[0], 1, 0, x0[1], y0[1], -0.02), (x1[0], y1[0], 1, 0, x1[1], y1[1], q))
    wall((H, -0.12), (H, 0), (-H, 0), (H, 0), 0.95)
    for y0, y1 in (((-H, 0), (-H, 0.12)), ((H, -0.12), (H, 0))):
        wall((-H, 0), (H, 0), y0, y1, 0.95)
    if not far:
        h.box(MOLD, (H, -H, 1, 0, -0.16, -0.04, 0.95), (H, H, 1, 0, 0.1, 0.04, 1.05))
        h.box(MOLD, (H, -0.2, 1, 0, -0.12, 0, 1.05), (H, 0.2, 1, 0, 0.04, 0, 1.4))
        for x in (-0.6, -1.4):
            h.plant(H, H, 1, x, -0.4, 0.0, 1.0)
            h.plant(H, -H, 1, x, 0.4, 0.0, 0.9)
    start, high = len(h.v), h.dim[3]
    rear = ((-H, 0.0), (cut, 0.0), (-H, 0.12), (H, -0.12))
    up = (1, high)
    h.wall("right", (1, 0), up, [(0, -0.6, 0.6, (1, 0.05), (1, 2.3), wood), (0, 0.95, 0.5, (1, 0.9), (1, 2.3), glass)], depth=0 if far else 0.1, rect=rear)
    h.wall("left", (1, 0), up, [(0, 0, 0.45, (1, 1.0), (1, 2.2), h.pane())], depth=0, rect=rear)
    for s in ("front", "back"):
        h.wall(s, (1, 0), up, depth=0, rect=rear)
    h.upper(start, high)
    # Mái tôn dốc hai bên trên tầng 5, bồn nước.
    for s in (-1, 1):
        e = lambda x, t: ((-H if x < 0 else cut), s * H, 1, 1, x * 0.5, s * 0.1, t - 0.02)
        r = lambda x, t: ((-H if x < 0 else cut), 0, 1, 1, x * 0.5, 0, t + 0.85)
        if far:
            h.quad(ROOF, e(-1, 0), e(1, 0), r(1, 0), r(-1, 0))
        else:
            a, b = e(-1, 0), e(1, 0)
            c, d = r(-1, 0), r(1, 0)
            h.corrugated(lambda x: lerp(a, b, (x + 1) / 2), lambda x: lerp(c, d, (x + 1) / 2), 36, 0.03, ROOF)
        for x in (-H, cut):
            h.add([(x, 0, 1, 1, 0, 0, -0.02), (x, s * H, 1, 1, 0, -s * 0.12, -0.02), (x, 0, 1, 1, 0, 0, 0.84)], [(0, 1, 2)], PLAIN)
    far_tank(h, 0.32, 0, 1, 0, 0.8) if far else h.tank(0.32, 0, 1, 0, 0.8)
    h.flood_ring()
    return h


def slope_roof(h, ends, eaves, ridge, thick=0.12, edge=WOOD):
    """Mái có bề dày: `eaves(x, s, t)` và `ridge(x, t)` là điểm giọt gianh và nóc; `ends` = True thì có hai chái."""
    for s in (-1, 1):
        for t, part in ((thick, ROOF), (0, edge)):
            h.quad(part, eaves(-1, s, t), eaves(1, s, t), ridge(1, t), ridge(-1, t))
        h.quad(edge, eaves(-1, s, 0), eaves(1, s, 0), eaves(1, s, thick), eaves(-1, s, thick))
    for x in (-1, 1):
        if ends:
            for t, part in ((thick, ROOF), (0, edge)):
                h.add([eaves(x, -1, t), eaves(x, 1, t), ridge(x, t)], [(0, 1, 2)], part)
            h.quad(edge, eaves(x, -1, 0), eaves(x, 1, 0), eaves(x, 1, thick), eaves(x, -1, thick))
        else:
            for s in (-1, 1):
                h.quad(edge, eaves(x, s, 0), ridge(x, 0), ridge(x, thick), eaves(x, s, thick))


def courses(h, eaves, ridge, n, thick=0.12):
    """Gờ ngang nổi trên mặt mái: lớp ngói, lớp tranh."""
    for s in (-1, 1):
        for i in range(1, n):
            a, b = (lerp(eaves(x, s, thick), ridge(x, thick), i / n) for x in (-1, 1))
            c, d = (lerp(eaves(x, s, thick), ridge(x, thick), (i - 0.28) / n) for x in (-1, 1))
            up = lambda p: (*p[:6], p[6] + 0.05)
            h.quad(ROOF, up(c), up(d), b, a)
            h.quad(ROOF, c, d, up(d), up(c))


def stairs(h, part, at, n, width, run, rise):
    """Bậc gỗ hở và hai cốn; at(u, d, z): u ngang, d ra ngoài, z cao tính từ sàn xuống."""
    for i in range(n):
        d, z = run * (i + 0.5) / n, -rise * (i + 1) / (n + 1)
        c = [at(u, q, z + t) for t in (0, 0.05) for q in (d - 0.13, d + 0.13) for u in (-width, width)]
        h.hexa(c, part)
    for s in (-1, 1):
        lo, hi = sorted((s * width, s * (width + 0.07)))
        h.hexa([at(u, q, z + t) for t in (-0.12, 0.08) for q, z in ((0, 0), (run + 0.1, -rise)) for u in (lo, hi)], part)


def nha_san(far=False):
    h = House(12, 8, 5.2, 3.4, 7)
    deck = 2.2
    foot, top = (0, deck), (1, 0)
    lo, hi = (0, deck + 0.7), (0, deck + 2.1)
    win, door = (h.pane(DARK), h.pane(DARK)) if far else (h.casement(hood=False, bars=False, part=WOOD), h.leaves(2))
    # Hiên trước lùi vào 1,6 m, có lan can.
    room = ((-H, 0.0), (H, 0.0), (-H, 1.6), (H, 0.0))
    dep = 0 if far else 0.1
    h.wall("front", foot, top, [(0.12, 0, 0.75, (0, deck + 0.05), hi, door), (-0.28, 0, 0.55, lo, hi, win), (0.36, 0, 0.55, lo, hi, win)], WOOD, dep, room)
    h.wall("back", foot, top, [(-0.25, 0, 0.5, lo, hi, win), (0.25, 0, 0.5, lo, hi, win)], WOOD, dep, room)
    for s in ("left", "right"):
        h.wall(s, foot, top, [(0, 0, 0.5, lo, hi, win)], WOOD, dep, room)
    h.box(WOOD, (-H, -H, 0, 0, -0.1, -0.1, deck - 0.22), (H, H, 0, 0, 0.1, 0.1, deck + 0.02))
    nx, ny = (4, 3) if far else (5, 4)
    for i in range(nx):
        for j in range(ny):
            ax, ay = i / (nx - 1) - H, j / (ny - 1) - H
            ox, oy = -0.32 * ax * 2, -0.32 * ay * 2
            if far:
                h.post(WOOD, ax, ay, ox, oy, (0, -0.6), (0, deck - 0.2), 0.11)
            else:
                h.tube(WOOD, (ax, ay, 0, 0, ox, oy, -1.2), (ax, ay, 0, 0, ox, oy, deck - 0.2), 0.13, n=8, cap=False)
                h.tube(SLAB, (ax, ay, 0, 0, ox, oy, -1.0), (ax, ay, 0, 0, ox, oy, 0.14), 0.24, 0.19, n=8)
        ax = i / (nx - 1) - H
        h.post(WOOD, ax, -H, -0.24 * ax * 2, 0.1, (0, deck), (1, 0.05), 0.08)
    if not far:
        f = h.side("front", room)
        for i in range(33):  # nẹp đứng vách ván
            a = i / 32 - H
            if abs(a - 0.12) > 0.075 and abs(a + 0.28) > 0.06 and abs(a - 0.36) > 0.06:
                h.quad(WOOD, f(a, -0.03, 0, deck, -0.03), f(a, 0.03, 0, deck, -0.03), f(a, 0.03, 1, 0, -0.03), f(a, -0.03, 1, 0, -0.03))
    for a, b in ((-H, -0.3), (-0.12, H)):  # lan can, chừa lối thang
        for q in (0.5, 0.92):
            h.box(WOOD, (a, -H, 0, 0, 0.1, -0.02, deck + q), (b, -H, 0, 0, -0.1, 0.05, deck + q + 0.07))
        for i in range(3 if far else 9):
            p = lerp((a, 0.2), (b, -0.2), i / (2 if far else 8))
            h.quad(WOOD, *((p[0], -H, 0, 0, p[1] + d, 0.0, deck + q) for d, q in ((-0.03, 0), (0.03, 0), (0.03, 0.95), (-0.03, 0.95))))
    at = lambda u, d, z: (-0.21, -H, 0, 0, u, -0.1 - d, deck + z)
    if far:
        h.quad(WOOD, at(-0.6, 0, 0), at(0.6, 0, 0), at(0.6, 1.9, -deck), at(-0.6, 1.9, -deck))
    else:
        stairs(h, WOOD, at, 8, 0.6, 1.9, deck)
    # Mái bốn dốc cao, nóc ngắn hơn thân nhà.
    e = lambda x, s, t: (x * H, s * H, 1, 0, x * 0.9, s * 0.95, t - 0.5)
    r = lambda x, t: (x * H, 0, 1, 1, -x * 2.6, 0, t)
    slope_roof(h, True, e, r)
    if not far:
        courses(h, e, r, 9)
        for x in (-1, 1):
            for s in (-1, 1):
                h.tube(ROOF, e(x, s, 0.14), r(x, 0.16), 0.11, n=6)
        # Khau cút: thanh gỗ bắt chéo ở hai đầu nóc.
        for x in (-1, 1):
            for s in (-1, 1):
                h.tube(WOOD, (x * H, 0, 1, 1, -x * 2.6, -s * 0.1, 0.05), (x * H, 0, 1, 1, -x * 2.5, s * 0.55, 0.95), 0.05, 0.03, n=5)
    h.tube(ROOF, r(-1, 0.16), r(1, 0.16), 0.14, n=4 if far else 8)
    h.flood_ring()
    return h


def nha_dai(far=False):
    h = House(36, 6, 3.9, 3.0, 9)
    deck, out = 1.1, 0.35
    sill, head = deck + 0.85, deck + 1.55
    # Vách nghiêng ra ngoài theo chiều cao: dựng thẳng bằng wall rồi đẩy đỉnh đầu vách ra.
    start = len(h.v)
    n = 9
    lit = [((i + 0.5) / n - H, 0, 0.4, (0, sill), (0, head), h.pane(DARK)) for i in range(n)]
    for s in ("front", "back"):
        h.wall(s, (0, deck), (1, 0), lit, WOOD, 0)
    for s in ("left", "right"):
        h.wall(s, (0, deck), (1, 0), [(0, 0, 0.6, (0, deck + 0.05), (0, deck + 1.9), h.pane(DARK))], WOOD, 0)
    span = h.dim[2] - deck
    lean = lambda p: out * (p[2] * h.dim[2] + p[6] - deck) / span
    h.v[start:] = [(*p[:5], p[5] + (1 if p[1] > 0 else -1) * lean(p) * min(1, abs(p[1] + p[5] / 6) * 2), *p[6:]) for p in h.v[start:]]
    h.box(WOOD, (-H, -H, 0, 0, -0.8, -0.05, deck - 0.2), (H, H, 0, 0, 2.6, 0.05, deck))
    m = 5 if far else 13
    for i in range(m):
        for s in (-1, 1):
            ax = i / (m - 1) - H
            ox = -0.3 * ax * 2 if i < m - 1 else -0.3
            if far:
                h.post(WOOD, ax, s * H, ox, -s * 0.35, (0, -0.4), (0, deck - 0.15), 0.12)
            else:
                h.tube(WOOD, (ax, s * H, 0, 0, ox, -s * 0.35, -1.2), (ax, s * H, 0, 0, ox, -s * 0.35, deck - 0.15), 0.14, n=7, cap=False)
    for s in (-1, 1):
        for x in (0.9, 2.3):
            h.post(WOOD, H, s * H, x, -s * 0.35, (0, -1.0), (0, deck - 0.15), 0.12)
    if not far:
        for name in ("front", "back"):  # nẹp vách nứa
            s = -1 if name == "front" else 1
            for i in range(4 * n + 1):
                a = i / (4 * n) - H
                if i % 4 != 2:
                    h.quad(BAR, *((a, s * H, z, 0, d, s * (0.03 + o), q) for z, o, q, d in ((0, 0, deck, -0.04), (0, 0, deck, 0.04), (1, out, 0, 0.04), (1, out, 0, -0.04))))
            for z, q in ((0.55, 0.0), (0.85, 0.0)):
                o = out * (z * h.dim[2] - deck) / span + 0.04
                h.quad(WOOD, *((x, s * H, z, 0, 0, s * o, q + t) for x, t in ((-H, 0), (H, 0), (H, 0.08), (-H, 0.08))))
        # Hai thang đẽo từ thân cây ở sàn khách.
        for y in (-1.3, 1.3):
            stairs(h, WOOD, lambda u, d, z, y=y: (H, 0, 0, 0, 2.6 + d, y + u, deck + z), 5, 0.32, 1.1, deck)
        h.box(WOOD, (H, -0.12, 0, 0, 0.6, 0, deck + 0.35), (H, 0.12, 0, 0, 0.95, 0, deck + 0.42))
    else:
        h.quad(WOOD, *((H, 0, 0, 0, x, y, z) for x, y, z in ((2.6, -1.6, deck), (2.6, 1.6, deck), (3.7, 1.6, 0), (3.7, -1.6, 0))))
    # Mái tranh hình thuyền: nóc dài hơn giọt gianh, đầu hồi xòe ra.
    e = lambda x, s, t: (x * H, s * H, 1, 0, x * 0.7, s * 0.95, t - 0.55)
    r = lambda x, t: (x * H, 0, 1, 1, x * 2.4, 0, t)
    slope_roof(h, False, e, r, 0.22, WOOD)
    if not far:
        courses(h, e, r, 8, 0.22)
    for x in (-1, 1):  # vách đầu hồi, nan chéo
        h.add([(x * H, -H, 1, 0, x * 0.0, -out, 0), (x * H, H, 1, 0, 0, out, 0), (x * H, 0, 1, 1, x * 0.9, 0, -0.15)], [(0, 1, 2)], WOOD)
        if not far:
            for s in (-1, 1):
                h.tube(BAR, e(x, s, -0.05), r(x, -0.05), 0.07, n=5)
                h.tube(BAR, r(x * 0.995, 0.1), (x * H, 0, 1, 1, x * 2.7, s * 0.5, 0.75), 0.05, 0.03, n=5)
    h.tube(ROOF, r(-1, 0.24), r(1, 0.24), 0.2, n=4 if far else 8)
    h.flood_ring()
    return h


def ven_kenh(far=False):
    h = House(10, 7, 3.3, 1.5, 11)
    floor = 0.25
    lo, hi = (0, 1.05), (0, 2.25)
    win, door = (h.pane(), h.pane(WOOD)) if far else (h.casement(hood=False, part=SHUTTER), h.leaves(2))
    room = ((-H, 0.0), (H, 0.0), (-H, 1.7), (H, 0.0))
    dep = 0 if far else 0.08
    foot, top = (0, floor - 0.2), (1, 0)
    h.wall("back", foot, top, [(0, 0, 0.8, (0, floor), (0, 2.35), door), (-0.33, 0, 0.55, lo, hi, win), (0.33, 0, 0.55, lo, hi, win)], PLAIN, dep, room)
    h.wall("front", foot, top, [(-0.18, 0, 0.7, (0, floor), (0, 2.3), door), (0.25, 0, 0.55, lo, hi, win)], SHEET, dep, room)
    for s in ("left", "right"):
        h.wall(s, foot, top, [(0.1, 0, 0.5, lo, hi, win)], SHEET, dep, room)
        if not far:
            f = h.side(s, room)
            for i in range(41):  # gân tôn vách
                a = i / 40 - H
                if abs(a - 0.1) > 0.12:
                    h.quad(SHEET, f(a, -0.03, *foot, -0.025), f(a, 0.03, *foot, -0.025), f(a, 0.03, 1, 0, -0.025), f(a, -0.03, 1, 0, -0.025))
    # Sàn: nửa phía kênh nằm trên cọc bê tông, nửa phía đường có nền đắp.
    h.box(SLAB, (-H, 0, 0, 0, -0.1, 0, -1.6), (H, H, 0, 0, 0.1, 1.2, floor - 0.02))
    h.box(WOOD, (-H, -H, 0, 0, -0.1, -0.1, floor - 0.18), (H, 0, 0, 0, 0.1, 0, floor))
    for i in range(5):
        for ay in (-H, -0.24):
            h.post(SLAB, i / 4 - H, ay, -0.2 * (i / 4 - H) * 2, 0.12, (0, -2.6), (0, floor - 0.18), 0.1)
        h.post(WOOD, i / 4 - H, -H, -0.12 * (i / 4 - H) * 2, 0.06, (0, floor), (1, -0.35), 0.05)
    # Lan can hiên phía kênh, cầu thang xuống bến, sàn nước.
    for a, b in ((-H, 0.1), (0.24, H)):
        for q in (0.45, 0.88):
            h.box(WOOD, (a, -H, 0, 0, 0, 0.03, floor + q), (b, -H, 0, 0, 0, 0.09, floor + q + 0.06))
        for i in range(0 if far else 10):
            p = lerp((a, 0.1), (b, -0.1), i / 9)
            h.quad(WOOD, *((p[0], -H, 0, 0, p[1] + d, 0.06, floor + q) for d, q in ((-0.02, 0), (0.02, 0), (0.02, 0.9), (-0.02, 0.9))))
    at = lambda u, d, z: (0.17, -H, 0, 0, u, -0.1 - d, floor + z)
    if far:
        h.quad(WOOD, at(-0.5, 0, 0), at(0.5, 0, 0), at(0.5, 1.7, -1.6), at(-0.5, 1.7, -1.6))
    else:
        stairs(h, WOOD, at, 7, 0.5, 1.7, 1.6)
    dock = lambda x, y, z: (0.17, -H, 0, 0, x, -1.8 + y, floor - 1.7 + z)
    h.box(WOOD, dock(-1.6, -1.2, 0), dock(1.6, 0, 0.1))
    for x in (-1.5, 1.5):
        h.post(WOOD, 0.17, -H, x, -2.9, (0, -2.6), (0, -0.9), 0.07)
    if not far:
        for i in range(3):
            h.plant(-0.38, H, 0, i * 0.75, 0.55, floor, 1.0, jar=True)
        # Xuồng ba lá buộc ở bến.
        rows = [(-2.4, 0.05, 0.42), (-1.4, 0.4, 0.3), (0, 0.55, 0.26), (1.4, 0.4, 0.3), (2.4, 0.05, 0.42)]
        b = lambda x, y, z: (-0.25, -H, 0, 0, x, -2.6 + y, -1.55 + z)
        for (x0, w0, z0), (x1, w1, z1) in zip(rows, rows[1:]):
            for s in (-1, 1):
                h.quad(WOOD, b(x0, 0, z0 - 0.25), b(x1, 0, z1 - 0.25), b(x1, s * w1, z1), b(x0, s * w0, z0))
        for x in (-0.8, 0.8):
            h.box(WOOD, b(x - 0.12, -0.42, 0.2), b(x + 0.12, 0.42, 0.24))
        h.tank(0.36, H, 0, floor, 0.75)
    # Mái tôn hai dốc, hiên thấp dần ra kênh.
    e = lambda x, s, t: (x * H, s * H, 1, 0, x * 0.35, s * (0.5 if s < 0 else 0.7), t - (0.42 if s < 0 else 0.3))
    r = lambda x, t: (x * H, 0, 1, 1, x * 0.35, 0.3, t)
    if far:
        slope_roof(h, False, e, r, 0.06, SHEET)
    else:
        for s in (-1, 1):
            h.corrugated(lambda x: e(x, s, 0.05), lambda x: r(x, 0.05), 44, 0.035, ROOF)
            h.quad(SHEET, e(-1, s, 0), e(1, s, 0), r(1, 0), r(-1, 0))
        h.tube(ROOF, r(-1, 0.06), r(1, 0.06), 0.12, n=6)
    for x in (-1, 1):
        h.add([(x * H, -H, 1, 0, 0, 1.7, 0), (x * H, H, 1, 0, 0, 0, 0), (x * H, 0, 1, 1, 0, 0.3, 0)], [(0, 1, 2)], SHEET)
    h.flood_ring()
    return h


# Khối cao tầng: mỗi mẫu là một khúc, mặt ngoài chia ô theo phần của dài và rộng nên co giãn được.
def face_box(h, f, part, a0, a1, za, z0, zb, z1, d0, d1):
    h.add([f(a, 0, z, q, d) for z, q in ((za, z0), (zb, z1)) for d in (d0, d1) for a in (a0, a1)], [(0, 1, 5, 4), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)], part)


def slab_top(h, part, z, q, grow=0.0):
    h.quad(part, *((x * H, y * H, z, 0, x * grow, y * grow, q) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))))


def ring_band(h, part, z0, z1, out):
    """Dải viền chạy quanh nền nhà, nhô ra `out` mét."""
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    p = lambda k, z: (c[k % 4][0] * H, c[k % 4][1] * H, z[0], 0, c[k % 4][0] * out, c[k % 4][1] * out, z[1])
    for k in range(4):
        h.quad(part, p(k, z0), p(k + 1, z0), p(k + 1, z1), p(k, z1))
    return p


def parapet(h, part, high, t=0.2, z=1):
    for lo, hi in (((-H, -H, 0, 0), (H, -H, 0, t)), ((-H, H, 0, -t), (H, H, 0, 0)), ((-H, -H, 0, t), (-H, H, t, -t)), ((H, -H, -t, t), (H, H, 0, -t))):
        h.box(part, (lo[0], lo[1], z, 0, lo[2], lo[3], -0.02), (hi[0], hi[1], z, 0, hi[2], hi[3], high))


def chung_cu_de():
    h = House(40, 18, 4.2, 0)
    glass = h.pane()
    n = 8
    for s in SIDES:
        m = n if s in ("front", "back") else 3
        doors = [((i + 0.5) / m - H, 0, 1.9, (0, 0.15), (0, 3.2), glass) for i in range(m)]
        h.wall(s, (0, -1.6), (1, 0), doors, TILE, 0.2)
        f = h.side(s)
        for i in range(m + 1):
            a = i / m - H
            h.fbox(f, MOLD, a, -0.3 if i else 0, 0.3 if i < m else 0, 0, -1.2, 4.0, -0.25, 0)
    c = ring_band(h, MOLD, (1, -0.55), (1, 0), 0.5)
    for q, z in ((0, -0.55), (1, 0)):
        for k in range(4):
            a, b = c(k, (1, z)), c(k + 1, (1, z))
            h.quad(MOLD, a, b, (*b[:4], 0, 0, z), (*a[:4], 0, 0, z))
    h.box(SHEET, (0, -H, 0, 0, -3.2, -3.6, 3.55), (0, -H, 0, 0, 3.2, 0, 3.8))
    for x in (-2.9, 2.9):
        h.tube(STEEL, (0, -H, 0, 0, x, -3.3, 0), (0, -H, 0, 0, x, -3.3, 3.55), 0.12, n=8, cap=False)
    h.box(SLAB, (-H, -H, 0, 0, -1.2, -1.2, -1.2), (H, H, 0, 0, 1.2, 1.2, 0.12))
    h.flood_ring()
    return h


def chung_cu_tang():
    h = House(40, 18, 3.2, 0)
    glass = h.pane()
    n = 8
    for s in ("front", "back"):
        f = h.side(s)
        holes = []
        for i in range(n):
            a = (i + 0.5) / n - H
            holes += [(a, -1.0, 0.75, (0, 0.12), (0, 2.4), glass), (a, 1.3, 0.6, (0, 0.95), (0, 2.4), glass)]
        h.wall(s, (0, 0), (1, 0), holes, PLAIN, 0.12)
        for i in range(n):
            a = (i + 0.5) / n - H
            h.fbox(f, SLAB, a, -2.0, 0.4, 0, 0, 0.12, -1.15, 0)
            h.fbox(f, MOLD, a, -2.0, 0.4, 0, 0.12, 0.45, -1.15, -1.05)
            h.quad(BAR, *(f(a, u, 0, q, -1.1) for u, q in ((-2.0, 0.95), (0.4, 0.95), (0.4, 1.05), (-2.0, 1.05))))
            bars(h, f, a, -2.0, 0.4, 0, 0.45, 0.95, -1.1, 6, 0.025)
            for u in (-2.0, 0.32):
                h.fbox(f, MOLD, a, u, u + 0.08, 0, 0.12, 1.05, -1.1, 0)
            if i % 2:
                h.fbox(f, MOLD, a, 0.5, 1.3, 0, 0.2, 0.75, -0.4, -0.05)
    for s in ("left", "right"):
        h.wall(s, (0, 0), (1, 0), [(a, 0, 0.6, (0, 0.95), (0, 2.4), glass) for a in (-0.3, 0, 0.3)], PLAIN, 0.12)
    ring_band(h, MOLD, (0, 0), (0, 0.14), 0.05)
    return h


def chung_cu_mai():
    h = House(40, 18, 0, 0)
    slab_top(h, SLAB, 0, 0.02)
    ring_band(h, MOLD, (0, -0.02), (0, 0.25), 0.25)
    parapet(h, PLAIN, 1.2, z=0)
    for a in (-0.28, 0.28):
        h.box(PLAIN, (a, 0, 0, 0, -3.0, -3.2, 0), (a, 0, 0, 0, 3.0, 3.2, 3.6))
        h.box(MOLD, (a, 0, 0, 0, -3.4, -3.6, 3.6), (a, 0, 0, 0, 3.4, 3.6, 3.85))
        h.box(WOOD, (a, 0, 0, 0, -0.5, -3.24, 0), (a, 0, 0, 0, 0.5, -3.2, 2.1))
        for x in (-1.3, 1.3):
            h.tank(a, 0, 0, 3.85, x)
    for i in range(6):
        h.box(MOLD, (0, 0, 0, 0, -4.0 + i * 1.5, 4.0, 0), (0, 0, 0, 0, -3.0 + i * 1.5, 5.0, 1.1))
    h.tube(BAR, (0.28, 0, 0, 0, 0, 0, 3.8), (0.28, 0, 0, 0, 0, 0, 8.0), 0.06, 0.03, n=6)
    return h


def chung_cu_xa():
    n = 12
    h = House(40, 18, 3.2 * n + 1, 0)
    for s in SIDES:
        h.wall(s, (0, -1.6), (1, 0))
        f = h.side(s)
        m = 8 if s in ("front", "back") else 0
        for i in range(m):  # chồng ban công
            a = (i + 0.5) / m - H
            q = lambda u, d, z: f(a, u, *z, d)
            for z in ((1 / n, 0),):
                h.quad(PLAIN, q(-2, -1.0, z), q(0.4, -1.0, z), q(0.4, -1.0, (1, -0.4)), q(-2, -1.0, (1, -0.4)))
                for u in (-2, 0.4):
                    h.quad(PLAIN, q(u, 0, z), q(u, -1.0, z), q(u, -1.0, (1, -0.4)), q(u, 0, (1, -0.4)))
        for k in range(n):
            if m:
                z0, z1 = (k / n, 0.9), (k / n, 2.3)
                h.quad(GLASS, f(-0.49, 0, *z0, -0.05), f(0.49, 0, *z0, -0.05), f(0.49, 0, *z1, -0.05), f(-0.49, 0, *z1, -0.05))
        for a in () if m else (-0.3, 0, 0.3):
            h.quad(GLASS, *(f(a, u, *z, -0.05) for u, z in ((-0.4, (1 / n, 0)), (0.4, (1 / n, 0)), (0.4, (1, -0.8)), (-0.4, (1, -0.8)))))
    slab_top(h, SLAB, 1, 0)
    parapet(h, PLAIN, 1.2)
    for a in (-0.28, 0.28):
        h.box(PLAIN, (a, 0, 1, 0, -3.0, -3.2, 0), (a, 0, 1, 0, 3.0, 3.2, 3.8))
    h.flood_ring()
    return h


def cao_oc_de():
    h = House(30, 30, 9, 0)
    for s in SIDES:
        f = h.side(s)
        h.wall(s, (0, -1.6), (0, 0.4), part=TILE)
        h.quad(GLASS, f(-H, 0, 0, 0.4, 0.6), f(H, 0, 0, 0.4, 0.6), f(H, 0, 1, -1.2, 0.6), f(-H, 0, 1, -1.2, 0.6))
        n = 6
        for i in range(n + 1):
            a = i / n - H
            h.fbox(f, MOLD, a, -0.4 if i else 0, 0.4 if i < n else 0, 0, 0.3, 7.8, 0, 0.8)
        for i in range(24):
            a = (i + 0.5) / 24 - H
            h.plate(f, STEEL, a, -0.04, 0.04, 0, 0.4, 7.8, 0.45, 0.6)
        h.plate(f, STEEL, 0, -14.9, 14.9, 0, 4.2, 4.5, 0.4, 0.6)
    c = ring_band(h, STEEL, (1, -1.2), (1, 0), 0.3)
    for z in (-1.2, 0):
        for k in range(4):
            a, b = c(k, (1, z)), c(k + 1, (1, z))
            t = 1.0
            h.quad(STEEL, a, b, (*b[:4], b[4] - t * b[0] * 2, b[5] - t * b[1] * 2, z), (*a[:4], a[4] - t * a[0] * 2, a[5] - t * a[1] * 2, z))
    # Mái sảnh và cửa chính phía -Y.
    h.box(STEEL, (0, -H, 0, 0, -5, -4.5, 4.4), (0, -H, 0, 0, 5, 0.4, 4.75), 0.05)
    for x in (-4.4, 4.4):
        h.tube(STEEL, (0, -H, 0, 0, x, -4.0, 0), (0, -H, 0, 0, x, -4.0, 4.4), 0.18, n=10, cap=False)
    h.fbox(h.side("front"), DARK, 0, -2.4, 2.4, 0, 0.4, 3.4, 0.3, 0.6)
    h.box(SLAB, (-H, -H, 0, 0, -2, -5, -1.2), (H, H, 0, 0, 2, 2, 0.15))
    h.flood_ring()
    return h


def cao_oc_tang():
    h = House(30, 30, 3.8, 0)
    for s in SIDES:
        f = h.side(s)
        h.quad(GLASS, f(-H, 0, 0, 0.7, 0), f(H, 0, 0, 0.7, 0), f(H, 0, 1, 0, 0), f(-H, 0, 1, 0, 0))
        n = 14
        for i in range(1, n):
            a = i / n - H
            face = [f(a, u, z, q, d) for z, q in ((0, 0.7), (1, 0)) for u, d in ((-0.04, 0), (-0.04, -0.14), (0.04, -0.14), (0.04, 0))]
            h.add(face, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], STEEL)
    ring_band(h, SHUTTER, (0, 0), (0, 0.7), 0.1)
    c = ring_band(h, STEEL, (0, 0.64), (0, 0.72), 0.18)
    for k in range(4):
        a, b = c(k, (0, 0.72)), c(k + 1, (0, 0.72))
        h.quad(STEEL, a, b, (*b[:4], 0, 0, 0.72), (*a[:4], 0, 0, 0.72))
    return h


def cao_oc_mai():
    h = House(30, 30, 0, 0)
    slab_top(h, SLAB, 0, 0.02)
    ring_band(h, STEEL, (0, 0), (0, 2.6), 0.1)
    c = ring_band(h, STEEL, (0, 0.05), (0, 2.6), -0.25)
    for k in range(4):
        a, b = c(k, (0, 2.6)), c(k + 1, (0, 2.6))
        h.quad(STEEL, a, b, (*b[:4], b[0] * 0.2, b[1] * 0.2, 2.6), (*a[:4], a[0] * 0.2, a[1] * 0.2, 2.6))
    h.box(PLAIN, (-0.22, -0.18, 0, 0, 0, 0, 0), (0.22, 0.2, 0, 0, 0, 0, 5.0))
    h.box(MOLD, (-0.22, -0.18, 0, 0, -0.3, -0.3, 5.0), (0.22, 0.2, 0, 0, 0.3, 0.3, 5.3))
    for i in range(4):
        x = -9.0 + i * 4.2
        h.box(SHUTTER, (0, 0.3, 0, 0, x, 0, 0), (0, 0.3, 0, 0, x + 3.2, 3.4, 2.4), 0.05)
        h.tube(DARK, (0, 0.3, 0, 0, x + 1.6, 1.7, 2.4), (0, 0.3, 0, 0, x + 1.6, 1.7, 2.6), 1.2, n=14)
    h.tank(-0.1, 0, 0, 5.3)
    h.tank(0.05, 0, 0, 5.3)
    h.tube(BAR, (0.18, 0.1, 0, 0, 0, 0, 5.3), (0.18, 0.1, 0, 0, 0, 0, 14), 0.12, 0.04, n=6)
    return h


def cao_oc_xa():
    n = 22
    h = House(30, 30, 3.8 * n + 5.2, 0)
    for s in SIDES:
        h.wall(s, (0, -1.6), (1, 0), part=GLASS)
    for k in range(1, n):
        ring_band(h, SHUTTER, (k / n, 0), (k / n, 0.75), 0.12)
    ring_band(h, STEEL, (1, 0), (1, 2.6), 0.1)
    for s in SIDES:
        f = h.side(s)
        for i in range(4):
            a = (i + 0.5) / 4 - H
            h.quad(STEEL, f(a, -0.12, 0, 0, -0.2), f(a, 0.12, 0, 0, -0.2), f(a, 0.12, 1, 0, -0.2), f(a, -0.12, 1, 0, -0.2))
    slab_top(h, SLAB, 1, 0.02)
    h.box(PLAIN, (-0.22, -0.18, 1, 0, 0, 0, 0), (0.22, 0.2, 1, 0, 0, 0, 5.0))
    h.flood_ring()
    return h


def stack(base, floor, roof, n):
    """Ghép thử đế, n tầng và mái cho ảnh xem trước."""
    z, out = 0.0, []
    for part in [base] + [floor] * n + [roof]:
        out.append((part, z))
        z += part.dim[2]
    return out


def clean(h):
    """Bỏ tam giác có hai đỉnh trùng nhau (đỉnh chóp của khối tròn xoay) rồi dồn lại danh sách đỉnh."""
    key = lambda i: tuple(round(c, 4) for c in h.v[i])
    keep = [t for t in h.f if len({key(i) for i in t}) == 3]
    v, f = h.v, []
    h.v = []
    for t in keep:
        f.append(tuple(range(len(h.v), len(h.v) + 3)))
        h.v += [v[i] for i in t]
    h.f = f
    return h


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    near = [ong_ha_noi(), nha_san(), nha_dai(), ven_kenh(), chung_cu_de(), chung_cu_tang(), chung_cu_mai(), cao_oc_de(), cao_oc_tang(), cao_oc_mai()]
    far = [ong_ha_noi(True), nha_san(True), nha_dai(True), ven_kenh(True), chung_cu_xa(), cao_oc_xa()]
    os.makedirs(args[0], exist_ok=True)
    path = os.path.join(args[0], "nha-vung.bin")
    with open(path + ".tmp", "wb") as out:
        for i, m in enumerate(near + far):
            out.write(pack(clean(m), 6000 if i < len(near) else 350))
    os.replace(path + ".tmp", path)
    if len(args) < 2:
        return
    os.makedirs(args[1], exist_ok=True)
    shots = {n: [(m, 0.0)] for n, m in zip(NEAR[:4] + FAR, near[:4] + far)}
    shots["chung-cu"] = stack(*near[4:7], 11)
    shots["cao-oc"] = stack(*near[7:], 22)
    for name, parts in shots.items():
        if len(args) > 2 and args[2] not in name:
            continue
        v, f, p = [], [], []
        for m, z in parts:
            base = len(v)
            for q in m.v:
                x, y, up = m.pos(q)
                v.append((x, y, up + z))
            for t in m.f:
                if m.v[t[0]][7] != RING:
                    f.append(tuple(base + i for i in t))
                    p.append(m.v[t[0]][7])
        tone = {**TONE, ROOF: (0.23, 0.17, 0.1)} if name.startswith("nha-") else TONE
        preview(v, f, p, tone, os.path.join(args[1], name), side_x=name.startswith(FRONT_X), ground=-1.4 if name.startswith("ven-kenh") else 0.0)


if __name__ == "__main__":
    main()

"""Dựng mẫu nhà Việt Nam chi tiết cho màn Toàn cảnh 3D: nhà cấp 4 mái ngói, mái tôn, nhà ống 2 và 3 tầng.

blender -b --factory-startup --python data/tools/blender_nha_3d.py -- <thư mục ra> [thư mục ảnh xem trước]

Mỗi đỉnh lưu neo (phần của dài, rộng, cao tường, cao mái) và độ lệch bằng mét, nên một mẫu vừa nhiều cỡ nền nhà mà cửa,
song sắt, ban công vẫn đúng cỡ thật. Hình khối tự dựng toàn bộ, không lấy mô hình ngoài. Kiểu nhà là minh họa.
Tệp ra nha.bin: các mẫu nối nhau, mỗi mẫu [số đỉnh u32, số chỉ số u32, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte].
"""
import math
import os
import random
import struct
import sys

import bmesh
import bpy
from mathutils import Vector

# Khớp PART trong web/src/components/province3d/kit.ts.
WALL, ROOF, PORCH, SLAB, TRIM, STEEL, RAIL, SHED, RING = range(9)
PLAIN, GLASS, WOOD, SHUTTER, BAR, LEAF, POT, TILE, MOLD, DARK, CLOTH, SHEET = range(9, 21)
H = 0.5
BOX = [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6)]
BOTTOM = [(0, 2, 3, 1)]


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class House:
    def __init__(self, length, width, eave, rise, seed=1):
        self.dim = (length, width, eave, rise)
        self.v, self.f = [], []
        self.rng = random.Random(seed)

    def pos(self, p):
        l, w, e, r = self.dim
        return Vector((p[0] * l + p[4], p[1] * w + p[5], p[2] * e + p[3] * r + p[6]))

    def add(self, verts, faces, part, bevel=0.0):
        if bevel:
            bm = bmesh.new()
            src = [self.pos(p) for p in verts]
            made = [bm.verts.new(s) for s in src]
            for f in faces:
                bm.faces.new([made[i] for i in f])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
            bm.verts.index_update()
            out = []
            for v in bm.verts:
                # Neo lấy theo góc gốc gần nhất, phần còn lại là độ lệch tính bằng mét.
                k = min(range(len(src)), key=lambda i: (src[i] - v.co).length_squared)
                d = v.co - src[k]
                p = verts[k]
                out.append((*p[:4], p[4] + d.x, p[5] + d.y, p[6] + d.z))
            verts, faces = out, [[v.index for v in f.verts] for f in bm.faces]
            bm.free()
        base = len(self.v)
        self.v += [(*p, part) for p in verts]
        for f in faces:
            for i in range(1, len(f) - 1):
                self.f.append((base + f[0], base + f[i], base + f[i + 1]))

    def quad(self, part, *p):
        self.add(p, [(0, 1, 2, 3)], part)

    def hexa(self, c, part, bevel=0.0):
        """Khối sáu mặt từ tám góc, xếp theo cao, rồi sâu, rồi ngang."""
        self.add(c, BOX + BOTTOM, part, bevel)

    def box(self, part, lo, hi, bevel=0.0):
        pick = lambda i, j, m: tuple((hi if (i if k in (0, 4) else j if k in (1, 5) else m) else lo)[k] for k in range(7))
        self.hexa([pick(i, j, m) for m in (0, 1) for j in (0, 1) for i in (0, 1)], part, bevel)

    def tube(self, part, a, b, r0, r1=None, n=8, cap=True, span=math.tau):
        """Ống nối hai điểm neo; `span` nhỏ hơn một vòng thì thành máng."""
        r1 = r0 if r1 is None else r1
        d = (self.pos(b) - self.pos(a)).normalized()
        s = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t = s.cross(d)
        m = n if span > 6.2 else n + 1
        verts = []
        for p, r in ((a, r0), (b, r1)):
            for i in range(m):
                w = span * i / n
                o = (s * math.cos(w) + t * math.sin(w)) * r
                verts.append((*p[:4], p[4] + o.x, p[5] + o.y, p[6] + o.z))
        faces = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(n)]
        if cap:
            faces += [tuple(range(m)), tuple(range(m, 2 * m))]
        self.add(verts, faces, part)

    def lathe(self, part, rings, n):
        """Các vòng điểm liên tiếp nối thành mặt tròn xoay."""
        self.add([p for ring in rings for p in ring], [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)], part)

    def side(self, name):
        """Mặt tường: f(neo dọc, lệch dọc, neo cao, lệch cao, sâu vào trong)."""
        return {
            "front": lambda a, o, z, q, d: (a, -H, z, 0, o, d, q),
            "back": lambda a, o, z, q, d: (a, H, z, 0, o, -d, q),
            "right": lambda a, o, z, q, d: (H, a, z, 0, -d, o, q),
            "left": lambda a, o, z, q, d: (-H, a, z, 0, d, o, q),
        }[name]

    def fbox(self, f, part, ua, u0, u1, za, z0, z1, d0, d1, bevel=0.0):
        self.hexa([f(ua, u, za, z, d) for z in (z0, z1) for d in (d0, d1) for u in (u0, u1)], part, bevel)

    def strip(self, f, part, l, r, za, z0, z1, d, bevel=0.0):
        """Dải ngang chạy giữa hai mép neo khác nhau, nhô ra `d` mét."""
        self.hexa([f(*e, za, z, q) for z in (z0, z1) for q in (-d, 0.0) for e in (l, r)], part, bevel)

    def wall(self, name, z0, z1, holes, part=PLAIN, depth=0.16):
        """Mảng tường từ z0 tới z1 (neo, lệch), chừa ô cửa lõm `depth`. Ô: (neo, lệch, nửa rộng, đáy, đỉnh, kiểu)."""
        f = self.side(name)
        axis = 0 if name in ("front", "back") else 1
        holes = sorted(holes, key=lambda q: self.pos(f(q[0], q[1], 0, 0, 0))[axis])
        cuts = [(-H, 0.0)]
        for a, o, w, *_ in holes:
            cuts += [(a, o - w), (a, o + w)]
        cuts.append((H, 0.0))
        put = lambda l, r, lo, hi: self.quad(part, f(*l, *lo, 0), f(*r, *lo, 0), f(*r, *hi, 0), f(*l, *hi, 0))
        for i in range(len(cuts) - 1):
            l, r = cuts[i], cuts[i + 1]
            if i % 2 == 0:
                put(l, r, z0, z1)
                continue
            q = holes[i // 2]
            lo, hi, kind = q[3:]
            put(l, r, z0, lo)
            put(l, r, hi, z1)
            for e in (l, r):
                self.quad(part, f(*e, *lo, 0), f(*e, *lo, depth), f(*e, *hi, depth), f(*e, *hi, 0))
            self.quad(MOLD, f(*l, *lo, 0), f(*r, *lo, 0), f(*r, *lo, depth), f(*l, *lo, depth))
            self.quad(part, f(*l, *hi, 0), f(*r, *hi, 0), f(*r, *hi, depth), f(*l, *hi, depth))
            kind(f, q, depth)

    # Ruột ô cửa
    def frame(self, f, q, d, part, t=0.07, foot=True):
        a, o, w, (za, lo), (_, hi), _ = q
        for s in (-1, 1):
            self.fbox(f, part, a, *sorted((o + s * w, o + s * (w - t))), za, lo, hi, d - 0.07, d, 0.008)
        self.fbox(f, part, a, o - w, o + w, za, hi - t, hi, d - 0.07, d, 0.008)
        if foot:
            self.fbox(f, part, a, o - w, o + w, za, lo, lo + t, d - 0.07, d, 0.008)

    def window(self, shutters=False, hood=True):
        part = WOOD if shutters else MOLD

        def kind(f, q, d):
            a, o, w, (za, lo), (_, hi), _ = q
            self.quad(GLASS, f(a, o - w, za, lo, d), f(a, o + w, za, lo, d), f(a, o + w, za, hi, d), f(a, o - w, za, hi, d))
            self.frame(f, q, d, part)
            self.fbox(f, part, a, o - 0.03, o + 0.03, za, lo, hi, d - 0.06, d)
            mid = lo + (hi - lo) * 0.7
            self.fbox(f, part, a, o - w, o + w, za, mid - 0.025, mid + 0.025, d - 0.05, d)
            n = max(int(w * 2 / 0.13), 4)
            for i in range(1, n):
                u = o - w + 2 * w * i / n
                self.fbox(f, BAR, a, u - 0.009, u + 0.009, za, lo, hi, 0.03, 0.048)
            for k in (0.33, 0.67):
                z = lo + (hi - lo) * k
                self.fbox(f, BAR, a, o - w, o + w, za, z - 0.012, z + 0.012, 0.026, 0.052)
            self.fbox(f, MOLD, a, o - w - 0.09, o + w + 0.09, za, lo - 0.08, lo, -0.09, 0.02, 0.012)
            if hood:
                self.fbox(f, MOLD, a, o - w - 0.18, o + w + 0.18, za, hi + 0.10, hi + 0.18, -0.42, 0, 0.015)
            if shutters:
                for s in (-1, 1):
                    u0, u1 = sorted((o + s * (w + 0.04), o + s * (w * 2 - 0.02)))
                    self.fbox(f, WOOD, a, u0, u1, za, lo + 0.02, hi - 0.02, -0.055, -0.015, 0.006)
                    for i in range(9):
                        z = lo + 0.10 + (hi - lo - 0.2) * (i + 0.5) / 9
                        self.fbox(f, WOOD, a, u0 + 0.07, u1 - 0.07, za, z - 0.03, z + 0.022, -0.078, -0.055)

        return kind

    def door(self, leaves=2):
        def kind(f, q, d):
            a, o, w, (za, lo), (_, hi), _ = q
            self.frame(f, q, d, WOOD, 0.08, False)
            iw = 2 * (w - 0.08) / leaves
            span = hi - lo - 0.1
            for i in range(leaves):
                u0 = o - w + 0.08 + iw * i
                self.fbox(f, WOOD, a, u0 + 0.008, u0 + iw - 0.008, za, lo + 0.01, hi - 0.09, d - 0.045, d, 0.006)
                self.fbox(f, WOOD, a, u0 + 0.1, u0 + iw - 0.1, za, lo + span * 0.05, lo + span * 0.36, d - 0.062, d - 0.04, 0.008)
                self.fbox(f, GLASS, a, u0 + 0.1, u0 + iw - 0.1, za, lo + span * 0.42, lo + span * 0.95, d - 0.062, d - 0.04)
                for k in (0.33, 0.67):
                    z = lo + span * (0.42 + 0.53 * k)
                    self.fbox(f, WOOD, a, u0 + 0.1, u0 + iw - 0.1, za, z - 0.02, z + 0.02, d - 0.072, d - 0.05)
                g = u0 + (iw - 0.09 if i % 2 == 0 else 0.05)
                self.fbox(f, STEEL, a, g, g + 0.035, za, lo + 0.95, lo + 1.15, d - 0.1, d - 0.05, 0.006)

        return kind

    def shutter(self):
        """Cửa cuốn: nan ngang thật, hộp cuốn phía trên, thanh đáy và ray hai bên."""

        def kind(f, q, d):
            a, o, w, (za, lo), (_, hi), _ = q
            n = 22
            step = (hi - 0.32 - lo) / n
            for i in range(n):
                z = lo + step * i
                rows = [(z, d - 0.02), (z + step * 0.5, d - 0.062), (z + step, d - 0.02)]
                self.add([f(a, u, za, zz, dd) for zz, dd in rows for u in (o - w, o + w)], [(0, 1, 3, 2), (2, 3, 5, 4)], SHUTTER)
            self.fbox(f, SHUTTER, a, o - w, o + w, za, hi - 0.32, hi, d - 0.12, d, 0.02)
            self.fbox(f, STEEL, a, o - w, o + w, za, lo, lo + 0.07, d - 0.09, d, 0.01)
            for s in (-1, 1):
                self.fbox(f, STEEL, a, *sorted((o + s * w, o + s * (w - 0.07))), za, lo, hi, d - 0.1, d, 0.006)

        return kind

    # Đồ đạc quanh nhà
    def tank(self, ax, ay, az, base, y=0.0):
        """Bồn nước inox nằm trên chân đế."""
        P = lambda dx, dy, dz: (ax, ay, az, 0, dx, y + dy, base + dz)
        for sx in (-0.62, 0.62):
            for sy in (-0.42, 0.42):
                self.tube(BAR, P(sx, sy, 0), P(sx, sy * 0.8, 0.78), 0.028, n=5, cap=False)
            self.tube(BAR, P(sx, -0.42, 0.4), P(sx, 0.42, 0.4), 0.02, n=4, cap=False)
        n = 18
        prof = [(-0.98, 0.0), (-0.95, 0.26), (-0.86, 0.45), (-0.78, 0.52), (-0.4, 0.52), (-0.38, 0.54), (-0.34, 0.54), (-0.32, 0.52)]
        prof += [(-x, r) for x, r in reversed(prof)]
        self.lathe(STEEL, [[P(px, math.cos(i / n * math.tau) * r, 1.24 + math.sin(i / n * math.tau) * r) for i in range(n)] for px, r in prof], n)
        self.tube(STEEL, P(0, 0, 1.72), P(0, 0, 1.84), 0.2, n=12)
        self.tube(BAR, P(0.7, 0.4, 0.95), P(0.7, 0.4, 0), 0.025, n=5, cap=False)

    def plant(self, ax, ay, az, x, y, z, size=1.0, jar=False):
        P = lambda dx, dy, dz: (ax, ay, az, 0, x + dx * size, y + dy * size, z + dz * size)
        n = 10
        pot = [(0.12, 0), (0.17, 0.12), (0.21, 0.28), (0.23, 0.30), (0.23, 0.34), (0.19, 0.34), (0.18, 0.28)]
        lu = [(0.22, 0), (0.36, 0.2), (0.42, 0.45), (0.38, 0.68), (0.27, 0.8), (0.3, 0.86), (0.25, 0.86), (0.24, 0.7)]
        self.lathe(POT, [[P(math.cos(i / n * math.tau) * r, math.sin(i / n * math.tau) * r, g) for i in range(n)] for r, g in (lu if jar else pot)], n)
        if jar:
            return
        for i in range(16):
            a = i * 2.399 + self.rng.uniform(-0.2, 0.2)
            up, out = self.rng.uniform(0.3, 0.75), self.rng.uniform(0.18, 0.45)
            c, s = math.cos(a), math.sin(a)
            pts = [(0.03, 0.3, 0.02), (out * 0.45, 0.3 + up * 0.75, 0.055), (out * 0.8, 0.3 + up, 0.044), (out * 1.15, 0.3 + up * 0.86, 0.004)]
            self.add([P(c * r - s * k, s * r + c * k, g) for r, g, q in pts for k in (-q, q)], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], LEAF)

    def aircon(self, f, ua, za, zo):
        """Cục nóng điều hòa treo tường, có quạt và giá đỡ."""
        self.fbox(f, MOLD, ua, -0.4, 0.4, za, zo, zo + 0.55, -0.36, -0.08, 0.02)
        n = 14
        ring = [f(ua, -0.1 + math.cos(i / n * math.tau) * 0.21, za, zo + 0.275 + math.sin(i / n * math.tau) * 0.21, -0.365) for i in range(n)]
        self.add(ring, [tuple(range(n))], DARK)
        for s in (-0.3, 0.3):
            self.fbox(f, BAR, ua, s - 0.02, s + 0.02, za, zo - 0.05, zo, -0.38, 0)

    def motorbike(self, ax, ay, x, y, z):
        """Xe máy dựng bên hiên, đủ dáng để nhận ra từ tầm flycam."""
        P = lambda dx, dy, dz: (ax, ay, 0, 0, x + dx, y + dy, z + dz)
        slab = lambda x0, x1, y0, z0, z1, xx0, xx1, y1: [P(a, b, c) for c, (p, q), w in ((z0, (x0, x1), y0), (z1, (xx0, xx1), y1)) for b in (-w, w) for a in (p, q)]
        n = 14
        for cx in (-0.6, 0.6):
            prof = [(0.29, -0.04), (0.29, 0.04), (0.2, 0.04), (0.2, -0.04), (0.29, -0.04)]
            self.lathe(DARK, [[P(cx + math.cos(i / n * math.tau) * r, dy, 0.29 + math.sin(i / n * math.tau) * r) for i in range(n)] for r, dy in prof], n)
            self.tube(STEEL, P(cx, -0.05, 0.29), P(cx, 0.05, 0.29), 0.07)
        self.hexa(slab(-0.75, 0.05, 0.09, 0.44, 0.67, -0.85, 0.1, 0.06), CLOTH, 0.02)
        self.hexa(slab(-0.72, 0.08, 0.11, 0.68, 0.78, -0.7, 0.02, 0.09), DARK, 0.02)
        self.hexa(slab(0.28, 0.36, 0.17, 0.3, 0.9, 0.36, 0.46, 0.13), CLOTH, 0.02)
        self.hexa(slab(0.0, 0.34, 0.09, 0.25, 0.34, 0.0, 0.34, 0.09), DARK)
        self.tube(DARK, P(0.36, -0.32, 1.0), P(0.36, 0.32, 1.0), 0.022, n=6)
        self.tube(STEEL, P(0.6, 0, 0.29), P(0.4, 0, 0.98), 0.03, n=6)
        for s in (-1, 1):
            self.tube(BAR, P(0.36, s * 0.22, 1.0), P(0.33, s * 0.28, 1.2), 0.01, n=4, cap=False)
            self.box(DARK, P(0.32, s * 0.28 - 0.05, 1.18), P(0.34, s * 0.28 + 0.05, 1.27))

    def corrugated(self, edge0, edge1, waves, amp, part=SHEET):
        """Tấm tôn sóng thật giữa hai mép, mỗi mép là hàm của x trong khoảng -1..1."""
        n = waves * 4
        v = []
        for i in range(n + 1):
            for e in (edge0, edge1):
                p = e(-1 + 2 * i / n)
                v.append((*p[:6], p[6] + (0, 1, 1, 0)[i % 4] * amp))
        self.add(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], part)

    def flood_ring(self):
        c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        q = lambda t, d: (t[0] * H, t[1] * H, 0, 0, t[0] * d, t[1] * d, 0)
        for k in range(4):
            a, b = c[k], c[(k + 1) % 4]
            self.quad(RING, q(a, 1.65), q(b, 1.65), q(b, 0.5), q(a, 0.5))


def gable(iron=False):
    """Nhà cấp 4, mái ngói hoặc mái tôn: hiên tôn, cửa gỗ, cửa sổ lá sách, song sắt, gạch thông gió, lu nước, xe máy."""
    h = House(11.5, 7.2, 3.5, 1.95, 3)
    foot, top = (0, -1.6), (1, 0)
    sill, head = (0, 1.0), (0, 2.35)
    h.wall("front", foot, top, [(0, 0, 0.92, (0, 0.17), (0, 2.45), h.door(2)), (-0.32, 0, 0.62, sill, head, h.window(True)), (0.32, 0, 0.62, sill, head, h.window(True))])
    h.wall("back", foot, top, [(-0.3, 0, 0.5, sill, head, h.window()), (0.12, 0, 0.45, (0, 0.1), (0, 2.2), h.door(1)), (0.36, 0, 0.35, (0, 1.6), head, h.window())])
    for s in ("left", "right"):
        h.wall(s, foot, top, [(-0.2, 0, 0.55, sill, head, h.window()), (0.24, 0, 0.55, sill, head, h.window())])
    # Chân tường ốp gạch, gờ chỉ dưới mái.
    ends = ((-H, -0.03), (H, 0.03))
    for s in ("front", "back", "left", "right"):
        f = h.side(s)
        gap = {"front": ((0, -1.0), (0, 1.0)), "back": ((0.12, -0.5), (0.12, 0.5))}.get(s)
        for l, r in ([(ends[0], gap[0]), (gap[1], ends[1])] if gap else [ends]):
            h.strip(f, TILE, l, r, 0, -1.6, 0.62, 0.03)
            h.strip(f, MOLD, l, r, 0, 0.62, 0.68, 0.05)
        h.strip(f, MOLD, (-H, -0.06), (H, 0.06), 1, -0.34, -0.2, 0.06)
    # Đầu hồi có ô gạch thông gió.
    for x in (-1, 1):
        h.add([(x * H, -H, 1, 0, 0, 0, 0), (x * H, H, 1, 0, 0, 0, 0), (x * H, 0, 1, 1, 0, 0, 0)], [(0, 1, 2)], PLAIN)
        at = lambda dx, y, z: (x * H, 0, 1, 0, x * dx, y, z)
        for i in range(3):
            for j in range(2):
                y, z = (i - 1) * 0.34, 0.38 + j * 0.34
                h.box(MOLD, at(0, y - 0.15, z), at(0.05, y + 0.15, z + 0.3))
                for q in (-0.07, 0.07):
                    h.box(DARK, at(0.045, y + q - 0.045, z + 0.05), at(0.056, y + q + 0.045, z + 0.25))
    # Mái ngói: mặt mái, diềm gỗ, đầu ngói ở giọt gianh, ngói bò trên nóc và hai bờ chảy.
    ex, ey, drop = 0.4, 0.55, 0.16
    for s in (-1, 1):
        e = lambda x, t: (x * H, s * H, 1, 0, x * ex, s * ey, -drop + t)
        r = lambda x, t: (x * H, 0, 1, 1, x * ex, 0, t)
        if iron:
            h.corrugated(lambda x: e(x, 0.12), lambda x: r(x, 0.12), 56, 0.035, ROOF)
            h.quad(ROOF, lerp(e(-1, 0.18), r(-1, 0.18), 0.93), lerp(e(1, 0.18), r(1, 0.18), 0.93), r(1, 0.2), r(-1, 0.2))
        else:
            h.quad(ROOF, e(-1, 0.14), e(1, 0.14), r(1, 0.14), r(-1, 0.14))
        h.quad(WOOD, e(-1, 0.02), e(1, 0.02), r(1, 0.02), r(-1, 0.02))
        h.quad(WOOD, e(-1, -0.1), e(1, -0.1), e(1, 0.1), e(-1, 0.1))
        for i in range(0 if iron else 46):
            c = lerp(e(-1, 0.115), e(1, 0.115), (i + 0.5) / 46)
            v = [(*c[:4], c[4] + math.cos(math.pi * k / 4) * rad, c[5] + s * y, c[6] + math.sin(math.pi * k / 4) * rad + lift) for y, rad, lift in ((0.05, 0.085, 0), (-0.32, 0.075, 0.17)) for k in range(5)]
            h.add(v, [(k, k + 1, k + 6, k + 5) for k in range(4)] + [(0, 1, 2, 3, 4)], ROOF)
        for x in (-1, 1):
            a, b = e(x, 0.13), r(x, 0.13)
            for i in range(0 if iron else 15):
                h.tube(ROOF, lerp(a, b, i / 15), lerp(a, b, (i + 1.12) / 15), 0.125, 0.10, n=5, span=math.pi)
            h.quad(WOOD, e(x, -0.12), r(x, -0.12), r(x, 0.12), e(x, 0.12))
    a, b = (-H, 0, 1, 1, -ex, 0, 0.12), (H, 0, 1, 1, ex, 0, 0.12)
    for i in range(0 if iron else 27):
        h.tube(ROOF, lerp(a, b, i / 27), lerp(a, b, (i + 1.1) / 27), 0.17, 0.145, n=6, span=math.pi)
    # Hiên: tôn sóng, xà thép, cột, nền và bậc thềm.
    d = 2.1
    h.corrugated(lambda x: (x * H, -H, 1, 0, x * 0.1, -d, -0.93), lambda x: (x * H, -H, 1, 0, x * 0.1, 0, -0.38), 48, 0.035)
    h.box(BAR, (-H, -H, 1, 0, -0.05, -d + 0.12, -1.02), (H, -H, 1, 0, 0.05, -d + 0.2, -0.93))
    for i in range(9):
        h.hexa([(i / 8 - 0.5, -H, 1, 0, x, y, z0 + dz) for dz in (0, 0.06) for y, z0 in ((-d + 0.05, -1.0), (0, -0.45)) for x in (-0.03, 0.03)], BAR)
    for i in range(4):
        a, ox = i / 3 - 0.5, (0.15, 0, 0, -0.15)[i]
        h.tube(MOLD, (a, -H, 0, 0, ox, -d + 0.18, -1.2), (a, -H, 1, 0, ox, -d + 0.18, -1.0), 0.075, n=12, cap=False)
        h.box(MOLD, (a, -H, 0, 0, ox - 0.14, -d + 0.04, 0.12), (a, -H, 0, 0, ox + 0.14, -d + 0.32, 0.42), 0.015)
        h.box(MOLD, (a, -H, 1, 0, ox - 0.12, -d + 0.06, -1.12), (a, -H, 1, 0, ox + 0.12, -d + 0.3, -1.02), 0.01)
    h.box(SLAB, (-H, -H, 0, 0, 0, -d - 0.12, -1.2), (H, -H, 0, 0, 0, 0, 0.16), 0.02)
    h.box(SLAB, (0, -H, 0, 0, -1.1, -d - 0.45, -1.2), (0, -H, 0, 0, 1.1, -d - 0.1, 0.05), 0.02)
    # Đồ trong sân: chậu cây, lu nước, ghế băng, xe máy, bồn nước, ăng-ten.
    for a, x in ((-H, 0.5), (-0.14, -0.5), (0.14, 0.5), (H, -0.5)):
        h.plant(a, -H, 0, x, -d + 0.35, 0.16, 1.05)
    h.plant(H, -H, 0, 0.7, 0.5, -0.05, 1.1, True)
    h.plant(H, -H, 0, 0.75, 1.5, -0.05, 0.95, True)
    h.motorbike(0.32, -H, 0, -1.05, 0.16)
    bench = lambda x, y, z: (-0.32, -H, 0, 0, x, y, z)
    h.box(WOOD, bench(-0.7, -0.55, 0.56), bench(0.7, -0.15, 0.61), 0.01)
    for x in (-0.6, 0.6):
        h.box(WOOD, bench(x - 0.04, -0.5, 0.16), bench(x + 0.04, -0.2, 0.56))
    h.tank(-0.3, H, 0, 0.0, 1.0)
    aerial = lambda x, y, z, k=1: (0.3, H, k, 0, x, y, z)
    h.tube(BAR, aerial(0, 0.12, 0, 0), aerial(0, 0.12, 2.6), 0.025, n=5)
    h.tube(BAR, aerial(0, -0.4, 2.5), aerial(0, 0.65, 2.5), 0.012, n=4, cap=False)
    for i in range(6):
        y, w = 0.12 + (i - 2.5) * 0.18, 0.5 - i * 0.04
        h.tube(BAR, aerial(-w, y, 2.5), aerial(w, y, 2.5), 0.008, n=3, cap=False)
    h.flood_ring()
    return h


def tube(floors):
    """Nhà ống: cửa cuốn, ban công song sắt, cửa kính nhiều cánh, mái hiên tôn, tum, bồn inox, dây phơi, cục nóng."""
    h = House(14.5, 4.8, 3.55 * floors, 0, 5 + floors)
    foot = (0, -1.6)
    fl = lambda k, o=0.0: (k / floors, o)
    f = h.side("right")
    h.wall("right", foot, fl(1), [(0, 0, 1.55, (0, 0.05), (0, 2.75), h.shutter())])
    h.wall("left", foot, fl(1), [(0, 0, 0.45, (0, 0.1), (0, 2.2), h.door(1))])
    for s in ("front", "back"):
        h.wall(s, foot, fl(1), [(-0.28, 0, 0.3, (0, 1.7), (0, 2.4), h.window())])
    for k in range(1, floors):
        z = k / floors
        h.wall("right", fl(k), fl(k + 1), [(-0.12, 0, 1.0, (z, 0.12), (z, 2.4), h.door(4 if k == 1 else 2)), (0.3, 0, 0.38, (z, 1.0), (z, 2.4), h.window(hood=False))])
        h.wall("left", fl(k), fl(k + 1), [(-0.18, 0, 0.5, (z, 1.0), (z, 2.3), h.window()), (0.24, 0, 0.3, (z, 1.5), (z, 2.3), h.window())])
        for s in ("front", "back"):
            h.wall(s, fl(k), fl(k + 1), [(-0.3, 0, 0.42, (z, 1.1), (z, 2.2), h.window()), (0.1, 0, 0.3, (z, 1.5), (z, 2.2), h.window())])
    # Trụ góc, mảng ốp gạch và gờ trên cửa cuốn.
    for s in (-1, 1):
        l, r = sorted((0, -s * 0.28))
        h.hexa([f(s * H, o, z, q, d) for z, q in ((0, -1.6), (1, 0.85)) for d in (-0.12, 0.0) for o in (l, r)], MOLD, 0.015)
        h.strip(f, TILE, (s * H, -s * 0.28), (0, s * 1.62), 0, -1.6, 2.75, 0.05)
    h.strip(f, MOLD, (-H, 0), (H, 0), 0, 2.82, 3.1, 0.1, 0.015)
    # Ban công từng tầng: sàn, gờ, song sắt, tay vịn, chậu cây.
    deep = 1.15
    for k in range(1, floors):
        z = k / floors
        h.box(SLAB, (H, -H, z, 0, 0, 0, -0.12), (H, H, z, 0, deep, 0, 0.06), 0.02)
        h.box(MOLD, (H, -H, z, 0, deep - 0.02, -0.02, -0.16), (H, H, z, 0, deep + 0.05, 0.02, 0.16), 0.02)
        for i in range(31):
            a = i / 30 - 0.5
            h.box(BAR, (H, a, z, 0, deep - 0.035, -0.009, 0.14), (H, a, z, 0, deep - 0.017, 0.009, 0.98))
        for zz, t in ((0.98, 0.028), (0.24, 0.014), (0.82, 0.014)):
            h.box(BAR, (H, -H, z, 0, deep - 0.026 - t, 0, zz - t), (H, H, z, 0, deep - 0.026 + t, 0, zz + t))
        for s in (-1, 1):
            for i in range(8):
                x = 0.1 + i * 0.135
                h.box(BAR, (H, s * H, z, 0, x, -s * 0.03 - 0.009, 0.06), (H, s * H, z, 0, x + 0.018, -s * 0.03 + 0.009, 0.98))
            h.tube(BAR, (H, s * H, z, 0, 0, -s * 0.03, 0.98), (H, s * H, z, 0, deep, -s * 0.03, 0.98), 0.028, n=6)
        for a, y, size in ((-H, 0.3, 0.9), (-0.25, 0, 0.75), (H, -0.3, 1.0), (0.32, 0, 0.7)):
            h.plant(H, a, z, deep - 0.3, y, 0.06, size)
    h.aircon(h.side("front"), 0.36, 1 / floors, 0.5)
    # Mái hiên tôn che vỉa hè, giá thép chéo.
    eave = lambda a, x, y, z: (H, a, 1 / floors, 0, x, y, z)
    h.corrugated(lambda y: eave(y * H, 2.05, y * -0.05, -0.82), lambda y: eave(y * H, 0.12, y * -0.05, -0.36), 22, 0.03)
    for a in (-0.42, 0.0, 0.42):
        h.tube(BAR, eave(a, 0.1, 0, -0.42), eave(a, 2.0, 0, -0.86), 0.025, n=5)
        h.tube(BAR, eave(a, 0.1, 0, -1.05), eave(a, 1.2, 0, -0.68), 0.018, n=5)
    h.tube(BAR, eave(-H, 2.0, 0.05, -0.86), eave(H, 2.0, -0.05, -0.86), 0.025, n=5)
    # Sân thượng: sàn, tường chắn có gờ, tum mái tôn, bồn nước, dây phơi.
    h.quad(SLAB, (-H, -H, 1, 0, 0, 0, 0), (H, -H, 1, 0, 0, 0, 0), (H, H, 1, 0, 0, 0, 0), (-H, H, 1, 0, 0, 0, 0))
    t = 0.14
    for lo, hi in (((-H, -H, 0, 0), (H, -H, 0, t)), ((-H, H, 0, -t), (H, H, 0, 0)), ((-H, -H, 0, 0), (-H, H, t, 0)), ((H, -H, -t, 0), (H, H, 0, 0))):
        h.box(PLAIN, (*lo[:2], 1, 0, *lo[2:], 0), (*hi[:2], 1, 0, *hi[2:], 0.85))
        h.box(MOLD, (*lo[:2], 1, 0, lo[2] - 0.04, lo[3] - 0.04, 0.85), (*hi[:2], 1, 0, hi[2] + 0.04, hi[3] + 0.04, 0.93), 0.015)
    h.box(PLAIN, (-0.3, -H, 1, 0, 0, 0.2, 0), (-0.02, 0.1, 1, 0, 0, 0, 2.4))
    h.corrugated(lambda y: (-0.02, y * 0.3 - 0.2, 1, 0, 0.45, 0, 2.42), lambda y: (-0.3, y * 0.3 - 0.2, 1, 0, -0.25, 0, 2.66), 14, 0.03)
    h.door(1)(lambda a, o, za, z, d: (-0.02, -0.18, 1, 0, -d, o, z), (0, 0, 0.42, (0, 0.05), (0, 2.05), None), -0.03)
    h.tank(-0.4, 0.22, 1, 0.0)
    line = lambda a, x, y, z: (a, 0.12, 1, 0, x, y, z)
    for a in (0.08, 0.34):
        for y in (-0.55, 0.55):
            h.tube(BAR, line(a, 0, y, 0), line(a, 0, 0, 1.7), 0.018, n=5)
    h.tube(BAR, line(0.08, 0, 0, 1.7), line(0.34, 0, 0, 1.7), 0.014, n=5)
    for i in range(6):
        a, w, l = 0.1 + i * 0.04, h.rng.uniform(0.18, 0.26), h.rng.uniform(0.55, 0.95)
        h.quad(CLOTH, line(a, -w, 0, 1.7), line(a, w, 0, 1.7), line(a, w * 1.05, 0.05, 1.7 - l), line(a, -w, 0.03, 1.7 - l * 0.96))
    # Ống thoát nước và bậc hè trước nhà.
    for s in ("front", "back"):
        g = h.side(s)
        for a in (0.44, -0.46):
            h.tube(MOLD, g(a, 0, 0, 0, -0.07), g(a, 0, 1, 0.1, -0.07), 0.045, n=6, cap=False)
    h.box(SLAB, (H, -H, 0, 0, 0, 0, -1.2), (H, H, 0, 0, 1.6, 0, 0.05), 0.02)
    h.flood_ring()
    return h


def pack(h):
    seen, idx = {}, []
    for p in h.v:
        k = (*(round(x * 10000) for x in p[:4]), *(round(x * 1000) for x in p[4:7]), p[7])
        idx.append(seen.setdefault(k, len(seen)))
    tri = [idx[i] for f in h.f for i in f]
    assert len(seen) < 65536, len(seen)
    raw = struct.pack("<II", len(seen), len(tri)) + b"".join(struct.pack("<8h", *v) for v in seen) + struct.pack(f"<{len(tri)}H", *tri)
    print(f"MAU dinh {len(seen)} tam giac {len(tri) // 3} byte {len(raw)}")
    return raw + b"\0" * (-len(raw) % 4)


# Màu chỉ dùng cho ảnh xem trước; trên web màu do shader quyết định theo từng căn.
TONE = {
    WALL: (0.9, 0.8, 0.55), PLAIN: (0.85, 0.74, 0.5), ROOF: (0.5, 0.17, 0.1), PORCH: (0.4, 0.5, 0.56), SLAB: (0.45, 0.43, 0.4),
    TRIM: (0.7, 0.68, 0.6), STEEL: (0.75, 0.78, 0.8), RAIL: (0.85, 0.83, 0.76), SHED: (0.5, 0.55, 0.6), RING: (0.3, 0.7, 0.9),
    GLASS: (0.05, 0.08, 0.1), WOOD: (0.2, 0.09, 0.045), SHUTTER: (0.3, 0.37, 0.4), BAR: (0.08, 0.085, 0.09), LEAF: (0.1, 0.27, 0.05),
    POT: (0.45, 0.2, 0.11), TILE: (0.35, 0.2, 0.14), MOLD: (0.82, 0.81, 0.76), DARK: (0.025, 0.025, 0.03), CLOTH: (0.5, 0.07, 0.07),
    SHEET: (0.22, 0.38, 0.5),
}  # fmt: skip


def material(name, color, rough=0.75, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def preview(h, path, eye, sun_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    keep = [f for f in h.f if h.v[f[0]][7] != RING]
    me = bpy.data.meshes.new("nha")
    me.from_pydata([h.pos(p) for p in h.v], [], keep)
    slot = {}
    for part, c in TONE.items():
        slot[part] = len(me.materials)
        me.materials.append(material(str(part), c, 0.18 if part in (GLASS, STEEL) else 0.75, 0.9 if part == STEEL else 0))
    for poly, f in zip(me.polygons, keep):
        poly.material_index = slot[h.v[f[0]][7]]
    s.collection.objects.link(bpy.data.objects.new("nha", me))
    bpy.ops.mesh.primitive_plane_add(size=300)
    bpy.context.object.data.materials.append(material("dat", (0.22, 0.19, 0.13)))
    sun = bpy.data.objects.new("nang", bpy.data.lights.new("nang", "SUN"))
    sun.data.energy, sun.data.angle = 4.2, 0.02
    sun.rotation_euler = Vector(sun_dir).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(sun)
    s.world = bpy.data.worlds.new("troi")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.68, 0.85, 1), 0.6
    cam = bpy.data.objects.new("may", bpy.data.cameras.new("may"))
    cam.data.lens = 40
    cam.location = eye
    cam.rotation_euler = (Vector((0, 0, h.dim[2] * 0.55)) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.engine = "CYCLES"
    s.cycles.samples = 48
    bpy.ops.preferences.addon_enable(module="cycles")
    pref = bpy.context.preferences.addons["cycles"].preferences
    try:
        pref.compute_device_type = "OPTIX"
        pref.get_devices()
        for dv in pref.devices:
            dv.use = dv.type == "OPTIX"
        s.cycles.device = "GPU"
    except TypeError:
        print("Không có OptiX, dựng ảnh bằng CPU")
    s.render.resolution_x, s.render.resolution_y = 1400, 900
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


args = sys.argv[sys.argv.index("--") + 1 :]
models = [("cap4", gable()), ("ton", gable(True)), ("ong2", tube(2)), ("ong3", tube(3))]
os.makedirs(args[0], exist_ok=True)
with open(os.path.join(args[0], "nha.bin"), "wb") as out:
    for _, m in models:
        out.write(pack(m))
if len(args) > 1:
    preview(models[0][1], os.path.join(args[1], "cap4.png"), (9, -16, 7), (-0.55, 0.62, -0.7))
    preview(models[2][1], os.path.join(args[1], "ong2.png"), (20, -10, 9), (-0.75, 0.45, -0.7))

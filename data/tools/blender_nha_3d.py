"""Dựng mẫu nhà Việt Nam cho màn Toàn cảnh 3D: bản gần (nha.bin) và bản xa dưới 350 tam giác (nha-xa.bin).

blender -b --factory-startup --python data/tools/blender_nha_3d.py -- <thư mục ra> [thư mục ảnh xem trước] [lọc tên ảnh]

Thứ tự mẫu trong cả hai tệp: 0 cấp 4 mái ngói, 1 cấp 4 mái tôn, 2 nhà ống 2 tầng, 3 nhà ống 3 tầng,
4 mái bằng 1-2 tầng, 5 kho xưởng, 6 trường học 2 tầng, 7 quán mặt đường. Mặt trước là -Y, riêng nhà ống là +X.
Mỗi đỉnh lưu neo (phần của dài, rộng, cao tường, cao mái) và độ lệch bằng mét, nên một mẫu vừa nhiều cỡ nền nhà mà cửa,
song sắt, ban công vẫn đúng cỡ thật. Hình khối tự dựng toàn bộ, không lấy mô hình ngoài. Kiểu nhà là minh họa.
Mỗi mẫu trong tệp: [số đỉnh u32, số chỉ số u32, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte]; đỉnh là 4 neo x 10000,
3 độ lệch (mm), mã phần. Pháp tuyến không lưu, shader tự tính.
Mẫu 4: cao mái (aMeta.z) là chiều cao tầng 2. Để 0 thì tầng 2 xẹp hẳn và còn nhà một tầng; để khoảng 3,4 thì thành hai tầng.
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
FULL = ((-H, 0.0), (H, 0.0), (-H, 0.0), (H, 0.0))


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

    def side(self, name, rect=FULL):
        """Mặt tường: f(neo dọc, lệch dọc, neo cao, lệch cao, sâu vào trong). `rect`: mép x0, x1, y0, y1, mỗi mép (neo, lệch)."""
        x0, x1, y0, y1 = rect
        lx = lambda a: lerp(x0, x1, a + H)
        ly = lambda a: lerp(y0, y1, a + H)
        return {
            "front": lambda a, o, z, q, d: (lx(a)[0], y0[0], z, 0, lx(a)[1] + o, y0[1] + d, q),
            "back": lambda a, o, z, q, d: (lx(a)[0], y1[0], z, 0, lx(a)[1] + o, y1[1] - d, q),
            "right": lambda a, o, z, q, d: (x1[0], ly(a)[0], z, 0, x1[1] - d, ly(a)[1] + o, q),
            "left": lambda a, o, z, q, d: (x0[0], ly(a)[0], z, 0, x0[1] + d, ly(a)[1] + o, q),
        }[name]

    def upper(self, start, high):
        """Đổi mọi độ cao tính bằng mét của các đỉnh từ `start` thành phần của cao mái, để tầng trên xẹp được về 0."""
        self.v[start:] = [(*p[:3], p[6] / high, *p[4:6], 0.0, p[7]) for p in self.v[start:]]

    def fbox(self, f, part, ua, u0, u1, za, z0, z1, d0, d1, bevel=0.0):
        self.hexa([f(ua, u, za, z, d) for z in (z0, z1) for d in (d0, d1) for u in (u0, u1)], part, bevel)

    def strip(self, f, part, l, r, za, z0, z1, d, bevel=0.0):
        """Dải ngang chạy giữa hai mép neo khác nhau, nhô ra `d` mét."""
        self.hexa([f(*e, za, z, q) for z in (z0, z1) for q in (-d, 0.0) for e in (l, r)], part, bevel)

    def wall(self, name, z0, z1, holes=(), part=PLAIN, depth=0.16, rect=FULL):
        """Mảng tường từ z0 tới z1 (neo, lệch), chừa ô cửa lõm `depth`. Ô: (neo, lệch, nửa rộng, đáy, đỉnh, kiểu)."""
        f = self.side(name, rect)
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
            for e in (l, r) if depth else ():
                self.quad(part, f(*e, *lo, 0), f(*e, *lo, depth), f(*e, *hi, depth), f(*e, *hi, 0))
            if depth:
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

    # Kiểu cửa gọn cho mẫu có nhiều ô cửa: mỗi thanh chỉ có mặt ngoài và bốn cạnh.
    def plate(self, f, part, ua, u0, u1, za, z0, z1, d0, d1):
        c = [f(ua, u, za, z, d) for z in (z0, z1) for d in (d0, d1) for u in (u0, u1)]
        self.add(c, [BOX[0], BOX[2], BOX[3], BOX[4], BOTTOM[0]], part)

    def rim(self, f, q, d, part, foot=True):
        a, o, w, (za, lo), (_, hi), _ = q
        for s in (-1, 1):
            self.plate(f, part, a, *sorted((o + s * w, o + s * (w - 0.07))), za, lo, hi, d - 0.06, d)
        for z in (lo, hi - 0.07) if foot else (hi - 0.07,):
            self.plate(f, part, a, o - w + 0.07, o + w - 0.07, za, z, z + 0.07, d - 0.06, d)

    def pane(self, part=GLASS):
        def kind(f, q, d):
            a, o, w, (za, lo), (_, hi), _ = q
            self.quad(part, f(a, o - w, za, lo, d), f(a, o + w, za, lo, d), f(a, o + w, za, hi, d), f(a, o - w, za, hi, d))

        return kind

    def casement(self, hood=True, bars=True, part=MOLD):
        def kind(f, q, d):
            a, o, w, (za, lo), (_, hi), _ = q
            self.pane()(f, q, d)
            self.rim(f, q, d, part)
            self.plate(f, part, a, o - 0.03, o + 0.03, za, lo + 0.07, hi - 0.07, d - 0.05, d)
            for i in range(1, 6) if bars else ():
                u = o - w + w * i / 3
                self.quad(BAR, *(f(a, x, za, z, 0.04) for x, z in ((u - 0.01, lo), (u + 0.01, lo), (u + 0.01, hi), (u - 0.01, hi))))
            self.plate(f, MOLD, a, o - w - 0.08, o + w + 0.08, za, lo - 0.08, lo, -0.08, 0)
            if hood:
                self.plate(f, MOLD, a, o - w - 0.15, o + w + 0.15, za, hi + 0.1, hi + 0.18, -0.3, 0)

        return kind

    def leaves(self, n=2, part=WOOD):
        def kind(f, q, d):
            a, o, w, (za, lo), (_, hi), _ = q
            self.rim(f, q, d, part, False)
            iw, span = 2 * (w - 0.07) / n, hi - lo
            for i in range(n):
                u0 = o - w + 0.07 + iw * i
                self.plate(f, part, a, u0 + 0.006, u0 + iw - 0.006, za, lo, hi - 0.07, d - 0.04, d)
                self.plate(f, part, a, u0 + 0.1, u0 + iw - 0.1, za, lo + span * 0.06, lo + span * 0.36, d - 0.06, d - 0.04)
                self.plate(f, GLASS, a, u0 + 0.1, u0 + iw - 0.1, za, lo + span * 0.43, lo + span * 0.93, d - 0.055, d - 0.04)
                g = u0 + (iw - 0.08 if i % 2 == 0 else 0.05)
                self.plate(f, STEEL, a, g, g + 0.03, za, lo + 0.95, lo + 1.12, d - 0.09, d - 0.04)

        return kind

    def post(self, part, ax, ay, ox, oy, z0, z1, w):
        """Cột vuông không nắp; `z0`, `z1` là (neo, lệch)."""
        c = [(ax, ay, z, 0, ox + sx * w, oy + sy * w, q) for z, q in (z0, z1) for sy in (-1, 1) for sx in (-1, 1)]
        self.add(c, BOX[:4], part)

    # Đồ đạc quanh nhà
    def tank(self, ax, ay, az, base, y=0.0, aw=0):
        """Bồn nước inox nằm trên chân đế."""
        P = lambda dx, dy, dz: (ax, ay, az, aw, dx, y + dy, base + dz)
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


def flat():
    """Nhà mái bằng: tầng trệt lùi sau hiên cột, sân thượng phía trước, tầng 2 phía sau (xẹp được, xem đầu tệp)."""
    h = House(11, 8, 3.6, 3.4, 11)
    ground = ((-H, 0.0), (H, 0.0), (-H, 1.5), (H, 0.0))
    foot, top = (0, -1.6), (1, 0)
    sill, head = (0, 1.0), (0, 2.4)
    win, door = h.casement(), h.leaves(2)
    h.wall("front", foot, top, [(-0.33, 0, 0.65, sill, head, win), (-0.04, 0, 0.8, (0, 0.17), (0, 2.5), door), (0.3, 0, 0.75, sill, head, win)], rect=ground)
    h.wall("back", foot, top, [(-0.3, 0, 0.5, sill, head, win), (0.08, 0, 0.42, (0, 0.1), (0, 2.2), h.leaves(1)), (0.34, 0, 0.3, (0, 1.7), head, h.casement(bars=False))], rect=ground)
    for s in ("left", "right"):
        h.wall(s, foot, top, [(-0.2, 0, 0.55, sill, head, win), (0.24, 0, 0.55, sill, head, win)], rect=ground)
    for s in ("front", "back", "left", "right"):
        f = h.side(s, ground)
        gap = {"front": ((-0.04, -0.82), (-0.04, 0.82)), "back": ((0.08, -0.44), (0.08, 0.44))}.get(s)
        ends = ((-H, 0), (H, 0))
        for l, r in ([(ends[0], gap[0]), (gap[1], ends[1])] if gap else [ends]):
            h.strip(f, TILE, l, r, 0, -1.6, 0.6, 0.03)
    # Hiên: nền, bậc thềm, cột; sàn mái đua ra quanh nhà, có gờ.
    h.box(SLAB, (-H, -H, 0, 0, 0, 0, -1.2), (H, -H, 0, 0, 0, 1.5, 0.16), 0.02)
    h.box(SLAB, (-0.04, -H, 0, 0, -1.1, -0.35, -1.2), (-0.04, -H, 0, 0, 1.1, 0.02, 0.05), 0.02)
    for a, x in ((-H, 0.16), (-0.18, 0), (0.14, 0), (H, -0.16)):
        h.post(MOLD, a, -H, x, 0.16, (0, -1.2), (1, -0.18), 0.12)
        h.box(TILE, (a, -H, 0, 0, x - 0.16, 0.0, 0.16), (a, -H, 0, 0, x + 0.16, 0.32, 0.7), 0.012)
    h.box(MOLD, (-H, -H, 1, 0, -0.35, -0.35, -0.2), (H, H, 1, 0, 0.35, 0.35, 0.02), 0.02)
    h.quad(SLAB, *((x * H, y * H, 1, 0, x * 0.3, y * 0.3, 0.035) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))))
    # Lan can sân thượng: trụ, tay vịn, song sắt.
    cut = -0.1
    rail = lambda a, b, y0, x, y, z: (a, b, 1, 0, x, y + y0, z)
    for i in range(5):
        h.box(MOLD, rail(i / 4 - H, -H, 0, -0.09, -0.02, 0), rail(i / 4 - H, -H, 0, 0.09, 0.16, 1.0), 0.012)
    for s in (-1, 1):
        h.box(MOLD, rail(s * H, cut, 0, -0.08, -0.16, 0), rail(s * H, cut, 0, 0.08, 0, 1.0), 0.012)
    for z, t in ((0.9, 0.03), (0.16, 0.016)):
        h.box(BAR, rail(-H, -H, 0.07, 0, -t, z - t), rail(H, -H, 0.07, 0, t, z + t))
        for s in (-1, 1):
            h.box(BAR, rail(s * H, -H, 0.1, -t, 0, z - t), rail(s * H, cut, 0, t, 0, z + t))
    for i in range(1, 40):
        if i % 10:
            h.post(BAR, i / 40 - H, -H, 0, 0.07, (1, 0.16), (1, 0.9), 0.009)
    for s in (-1, 1):
        for i in range(1, 13):
            h.post(BAR, s * H, lerp((-H,), (cut,), i / 13)[0], 0, 0, (1, 0.16), (1, 0.9), 0.009)
    # Tầng 2: dựng bằng mét trên mặt sàn rồi đổi hết sang phần của cao mái.
    start, high = len(h.v), h.dim[3]
    rear = ((-H, 0.0), (H, 0.0), (cut, 0.0), (H, 0.0))
    up, low, tip = (1, high), (1, 1.0), (1, 2.35)
    h.wall("front", (1, 0), up, [(-0.3, 0, 0.7, low, tip, win), (0, 0, 0.75, (1, 0.06), (1, 2.35), door), (0.3, 0, 0.7, low, tip, win)], rect=rear)
    h.wall("back", (1, 0), up, [(-0.28, 0, 0.55, low, tip, win), (0.2, 0, 0.55, low, tip, win)], rect=rear)
    for s in ("left", "right"):
        h.wall(s, (1, 0), up, [(0, 0, 0.55, low, tip, win)], rect=rear)
    h.upper(start, high)
    h.box(MOLD, (-H, cut, 1, 1, -0.33, -0.85, -0.14), (H, H, 1, 1, 0.33, 0.33, 0.06), 0.02)
    for lo, hi in (((-H, cut, 0, 0), (H, cut, 0, 0.12)), ((-H, H, 0, -0.12), (H, H, 0, 0)), ((-H, cut, 0, 0.12), (-H, H, 0.12, -0.12)), ((H, cut, -0.12, 0.12), (H, H, 0, -0.12))):
        h.box(PLAIN, (*lo[:2], 1, 1, *lo[2:], 0.05), (*hi[:2], 1, 1, *hi[2:], 0.45), 0.015)
    h.tank(-0.26, 0.24, 1, 0.06, aw=1)
    # Ống thoát nước, cục nóng, chậu cây.
    for a in (0.46, -0.46):
        g = h.side("back")
        h.tube(MOLD, g(a, 0, 0, 0, -0.07), g(a, 0, 1, -0.2, -0.07), 0.045, n=6, cap=False)
    h.aircon(h.side("right"), 0.02, 0, 2.55)
    for a, x in ((-0.3, 0), (0.22, 0)):
        h.plant(a, -H, 0, x, 0.55, 0.16, 1.05)
    h.plant(H, -H, 1, -0.6, 0.6, 0.04, 0.9)
    h.flood_ring()
    return h


def eave_ridge(ex, ey, drop, s):
    """Hai mép của một mái dốc: giọt gianh và nóc, là hàm của x trong khoảng -1..1 và độ nâng t."""
    return (lambda x, t: (x * H, s * H, 1, 0, x * ex, s * ey, -drop + t)), (lambda x, t: (x * H, 0, 1, 1, x * ex, 0, t))


def warehouse():
    """Kho xưởng: tường gạch thấp, tôn sóng, cột kèo thép lộ ở gian đầu hồi để trống, cửa lùa, cửa trời, quả cầu hút gió."""
    h = House(30, 15, 6, 1.8, 13)
    bays = 5
    cut = H - 1 / bays
    room = ((-H, 0.0), (cut, 0.0), (-H, 0.0), (H, 0.0))
    foot, base, top = (0, -1.6), (0, 1.1), (1, 0)
    for s in ("front", "back", "left", "right"):
        f = h.side(s, room)
        h.wall(s, foot, base, rect=room)
        h.wall(s, base, top, part=SHEET, rect=room)
        h.strip(f, MOLD, (-H, 0), (H, 0), 0, 1.1, 1.18, 0.05)
        n = 32 if s in ("front", "back") else 20
        for i in range(n):
            a = (i + 0.5) / n - H
            rib = [f(a, u, za, q, d) for za, q in ((0, 1.18), (1, -0.05)) for u, d in ((-0.09, 0), (-0.045, -0.035), (0.045, -0.035), (0.09, 0))]
            h.add(rib, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], SHEET)
        if s in ("front", "back"):
            for i in range(bays - 1):
                a = (i + 0.5) / (bays - 1) - H
                h.plate(f, MOLD, a, -1.35, 1.35, 1, -1.35, -0.55, -0.06, 0)
                h.quad(GLASS, *(f(a, u, 1, z, -0.07) for u, z in ((-1.27, -1.27), (1.27, -1.27), (1.27, -0.63), (-1.27, -0.63))))
                for u in (-0.42, 0.42):
                    h.plate(f, MOLD, a, u - 0.03, u + 0.03, 1, -1.27, -0.63, -0.09, -0.06)
            for i in range(bays):
                a = i / (bays - 1) - H
                h.plate(f, BAR, a, -0.1, 0.1, 0, -1.6, 1.1, -0.1, 0)
                h.hexa([f(a, u, z, q, d) for z, q in ((0, 1.1), (1, -0.05)) for d in (-0.1, 0) for u in (-0.1, 0.1)], BAR)
    # Tam giác đầu hồi: hai đầu phần có tường.
    for a in (-H, cut):
        h.add([(a, -H, 1, 0, 0, 0, 0), (a, H, 1, 0, 0, 0, 0), (a, 0, 1, 1, 0, 0, 0)], [(0, 1, 2)], SHEET)
    # Khung thép ở gian trống: cột chữ I, kèo hai cánh, thanh giằng, xà gồ.
    for a, x in ((H, -0.15), (cut + 0.1, 0)):
        for s in (-1, 1):
            c = lambda dx, dy, z, q: (a, s * H, z, 0, x + dx, -s * dy, q)
            for y0, y1, w in ((0.02, 0.05, 0.11), (0.33, 0.36, 0.11), (0.05, 0.33, 0.012)):
                h.hexa([c(dx, dy, z, q) for z, q in ((0, -1.2), (1, -0.1)) for dy in (y0, y1) for dx in (-w, w)], BAR)
            h.box(MOLD, tuple(c(-0.3, 0.6 if s > 0 else -0.05, 0, -1.2)), tuple(c(0.3, -0.05 if s > 0 else 0.6, 0, 0.45)), 0.02)
            e = lambda t, dz: (*lerp((s * H, 1, 0), (0, 1, 1), t), dz)
            chord = lambda t, dz, dx: (a, e(t, 0)[0], 1, e(t, 0)[2], x + dx, 0, dz)
            for z0, z1, w in ((-0.12, -0.08, 0.1), (-0.62, -0.58, 0.1)):
                h.hexa([chord(t, z, dx) for z in (z0, z1) for t in (0, 1) for dx in (-w, w)], BAR)
            for i in range(6):
                h.tube(BAR, chord(i / 6, (-0.6, -0.1)[i % 2], 0), chord((i + 1) / 6, (-0.1, -0.6)[i % 2], 0), 0.03, n=4, cap=False)
            h.tube(BAR, c(0, 0.3, 1, -1.6), chord(0.16, -0.6, 0), 0.04, n=5, cap=False)
    for s in (-1, 1):
        for i in range(6):
            t = 0.04 + i * 0.185
            at = lambda a, x, dy, dz: (a, s * H * (1 - t), 1, t, x, dy, dz)
            h.box(BAR, at(cut, 0, -0.04, -0.08), at(H, 0.4, 0.04, 0.02))
    h.box(SLAB, (cut, -H, 0, 0, 0, 0, -1.2), (H, H, 0, 0, 0.3, 0, 0.12), 0.02)
    crate = lambda x, y, z: (cut, 0, 0, 0, 0.9 + x, y, 0.12 + z)
    for x, y, z, w in ((0, -3.4, 0, 1.1), (0, -2.1, 0, 1.1), (0, -2.8, 1.1, 1.0), (0.1, 2.4, 0, 1.2), (1.4, 2.6, 0, 0.9)):
        h.box(WOOD, crate(x, y, z), crate(x + w, y + w, z + w), 0.03)
    # Mái tôn sóng, mặt dưới, tấm úp nóc, diềm, máng nước.
    ex, ey, drop = 0.5, 0.5, 0.06
    for s in (-1, 1):
        e, r = eave_ridge(ex, ey, drop, s)
        h.corrugated(lambda x: e(x, 0.05), lambda x: r(x, 0.05), 90, 0.04, ROOF)
        h.quad(SHEET, e(-1, 0.03), e(1, 0.03), r(1, 0.03), r(-1, 0.03))
        h.quad(ROOF, lerp(e(-1, 0.11), r(-1, 0.11), 0.95), lerp(e(1, 0.11), r(1, 0.11), 0.95), r(1, 0.13), r(-1, 0.13))
        for x in (-1, 1):
            h.quad(MOLD, e(x, -0.1), r(x, -0.1), r(x, 0.12), e(x, 0.12))
        y = sorted((s * ey, s * (ey + 0.16)))
        h.box(STEEL, (-H, s * H, 1, 0, -ex, y[0], -0.2), (H, s * H, 1, 0, ex, y[1], -0.04))
        g = h.side("front" if s < 0 else "back")
        for a in (-0.48, 0.28):
            h.tube(MOLD, g(a, 0, 0, 0, -0.16), g(a, 0, 1, -0.2, -0.16), 0.06, n=6, cap=False)
    # Cửa trời chạy dọc nóc.
    vent = lambda x, y, z: (x, 0, 1, 1, 0, y, z)
    for s in (-1, 1):
        h.quad(DARK, vent(-0.4, s * 0.8, -0.1), vent(0.25, s * 0.8, -0.1), vent(0.25, s * 0.8, 0.6), vent(-0.4, s * 0.8, 0.6))
        for i in range(3):
            z = 0.12 + i * 0.16
            h.quad(MOLD, vent(-0.4, s * 0.98, z - 0.06), vent(0.25, s * 0.98, z - 0.06), vent(0.25, s * 0.82, z + 0.06), vent(-0.4, s * 0.82, z + 0.06))
        h.hexa([(x, 0, 1, 1, ox, y, z + t) for t in (0, 0.05) for y, z in ((s * 1.15, 0.58), (0, 0.86)) for x, ox in ((-0.4, -0.2), (0.25, 0.2))], ROOF)
    for x in (-0.4, 0.25):
        h.add([vent(x, -0.8, -0.1), vent(x, 0.8, -0.1), vent(x, 0.8, 0.66), vent(x, 0, 0.86), vent(x, -0.8, 0.66)], [(0, 1, 2, 3, 4)], SHEET)
    for a in (-0.3, 0.0, 0.3):
        n = 10
        c = lambda dx, dy, dz: (a, 0.22, 1, 0.56, dx, dy, dz)
        h.lathe(STEEL, [[c(math.cos(i / n * math.tau) * r, math.sin(i / n * math.tau) * r, z) for i in range(n)] for r, z in ((0.2, -0.1), (0.2, 0.25), (0.33, 0.36), (0.37, 0.5), (0.28, 0.66), (0.02, 0.73))], n)
    # Cửa lùa hai cánh treo ngoài tường, một cánh mở hé; mái che cửa có giằng.
    f = h.side("front", room)
    h.quad(DARK, *(f(0, u, 0, z, -0.045) for u, z in ((-2.3, 0.05), (2.3, 0.05), (2.3, 4.1), (-2.3, 4.1))))
    for u0, d in ((-2.35, -0.14), (0.75, -0.22)):
        h.fbox(f, SHUTTER, 0, u0, u0 + 2.35, 0, 0.08, 4.15, d, d + 0.06)
        for i in range(8):
            u = u0 + 0.2 + i * 0.28
            h.plate(f, SHUTTER, 0, u - 0.04, u + 0.04, 0, 0.2, 4.05, d - 0.03, d)
        for z in (0.08, 2.0, 4.03):
            h.plate(f, BAR, 0, u0, u0 + 2.35, 0, z, z + 0.12, d - 0.04, d)
    h.fbox(f, BAR, 0, -2.5, 3.3, 0, 4.15, 4.28, -0.26, 0)
    h.hexa([f(0, u, 0, z + t, d) for t in (0, 0.07) for d, z in ((-1.9, 4.35), (0, 4.6)) for u in (-2.9, 3.5)], PORCH)
    for u in (-2.6, 0.3, 3.2):
        h.tube(BAR, f(0, u, 0, 4.38, -1.75), f(0, u, 1, -0.7, -0.05), 0.022, n=5, cap=False)
    h.box(SLAB, (-0.1, -H, 0, 0, -2.8, -1.9, -1.2), (-0.1, -H, 0, 0, 3.4, 0, 0.06), 0.02)
    h.flood_ring()
    return h


def school(far=False):
    """Trường 2 tầng, bốn phòng mỗi tầng; hành lang nằm TRONG nền nhà để kích thước đúng nền đo từ ảnh."""
    h = House(36, 8, 7.2, 2.16, 17)
    deep = 0.0 if far else 0.16
    rect = ((-H, 0.0), (H, 0.0), (-H, 2.0), (H, 0.0))
    win, back, door = (h.pane(), h.pane(), h.pane(WOOD)) if far else (h.casement(False), h.casement(), h.leaves(2))
    room = [(i + 0.5) / 4 - H for i in range(4)]
    for k in range(2):
        z, z0, z1 = k / 2, (k / 2, 0 if k else -1.6), ((k + 1) / 2, 0)
        sill, head = (z, 1.15), (z, 2.5)
        if far:
            fr = [(c - 0.085, 0, 0.55, (z, 0.3), head, door) for c in room] + [(c + 0.035, 0, 1.5, sill, head, win) for c in room]
            bk = [(c, 0, 2.6, sill, head, back) for c in room]
        else:
            fr = [(c - 0.085, 0, 0.55, (z, 0.3 - k * 0.24), head, door) for c in room] + [(c + a, 0, 0.62, sill, head, win) for c in room for a in (-0.01, 0.07)]
            bk = [(c + a, 0, 0.62, sill, head, back) for c in room for a in (-0.065, 0.065)]
        h.wall("front", z0, z1, fr, depth=deep, rect=rect)
        h.wall("back", z0, z1, bk, depth=deep, rect=rect)
        for s in ("left", "right"):
            h.wall(s, z0, z1, rect=rect)
    for x in (-1, 1):
        h.add([(x * H, -H, 1, 0, 0, 0, 0), (x * H, H, 1, 0, 0, 0, 0), (x * H, 0, 1, 1, 0, 0, 0)], [(0, 1, 2)], PLAIN)
    # Mái dốc có bề dày, bờ nóc.
    ex, ey, drop = 0.5, 0.6, 0.12
    for s in (-1, 1):
        e, r = eave_ridge(ex, ey, drop, s)
        h.quad(ROOF, e(-1, 0.16), e(1, 0.16), r(1, 0.16), r(-1, 0.16))
        h.quad(MOLD, e(-1, 0), e(1, 0), r(1, 0), r(-1, 0))
        h.quad(MOLD, e(-1, 0), e(1, 0), e(1, 0.16), e(-1, 0.16))
        for x in (-1, 1):
            h.quad(MOLD, e(x, 0), r(x, 0), r(x, 0.16), e(x, 0.16))
            if not far:
                a, b = e(x, 0.17), r(x, 0.17)
                h.hexa([(*p[:4], p[4] + dx, *p[5:6], p[6] + t) for t in (0, 0.12) for p in (a, b) for dx in sorted((0, -x * 0.25))], ROOF)
    # Hành lang: nền, sàn tầng 2, trần, dầm, cột, lan can.
    run = lambda x, y, z, q: (x * H, -H, z, 0, 0, y, q)
    h.box(SLAB, run(-1, 0, 0, -1.2), run(1, 2, 0, 0.3))
    n = 8
    if far:
        h.quad(ROOF, *((x * H, 0, 1, 1, x * ex, s * 0.18, 0.2) for x, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))))
        h.quad(MOLD, run(-1, 2, 0.5, 0), run(1, 2, 0.5, 0), run(1, 0, 0.5, 0), run(-1, 0, 0.5, 0))
        h.quad(MOLD, run(-1, 0, 0.5, -0.45), run(1, 0, 0.5, -0.45), run(1, 0, 0.5, 0.95), run(-1, 0, 0.5, 0.95))
        h.quad(MOLD, run(-1, 0.02, 1, -0.45), run(1, 0.02, 1, -0.45), run(1, 0.02, 1, 0), run(-1, 0.02, 1, 0))
        h.quad(CLOTH, *((0, -H, 0.5, 0, x, -0.1, q) for x, q in ((-2.6, 0.1), (2.6, 0.1), (2.6, 0.95), (-2.6, 0.95))))
    else:
        h.tube(ROOF, (-H, 0, 1, 1, -ex, 0, 0.12), (H, 0, 1, 1, ex, 0, 0.12), 0.16, n=6)
        for z in (0.5, 1):
            h.box(SLAB, run(-1, 0, z, -0.12), run(1, 2, z, 0.05 if z < 1 else -0.01))
            h.box(MOLD, run(-1, -0.03, z, -0.45), run(1, 0.22, z, -0.12), 0.015)
        h.box(MOLD, run(-1, 0.04, 0.5, 0.05), run(1, 0.16, 0.5, 0.6))
        for z in (0.8, 1.0):
            h.box(BAR, run(-1, 0.075, 0.5, z - 0.025), run(1, 0.125, 0.5, z + 0.025))
        for i in range(n * 4):
            h.post(BAR, (i + 0.5) / (n * 4) - H, -H, 0, 0.1, (0.5, 0.6), (0.5, 1.0), 0.015)
        for k in range(2):
            h.box(SLAB, (0, -H, 0, 0, -3.0 + k * 0.3, -0.7 + k * 0.35, -1.2), (0, -H, 0, 0, 3.0 - k * 0.3, 0, 0.1 + k * 0.1), 0.015)
        for s in ("back", "left", "right"):
            f = h.side(s, rect if s == "back" else FULL)
            h.strip(f, MOLD, (-H, 0), (H, 0), 0.5, -0.12, 0.05, 0.04)
        f = h.side("back")
        for a in (-0.49, -0.25, 0.0, 0.25, 0.49):
            h.tube(MOLD, f(a, 0, 0, 0, -0.08), f(a, 0, 1, -0.2, -0.08), 0.05, n=6, cap=False)
        # Biển trường để trống chữ.
        h.box(CLOTH, (0, -H, 0.5, 0, -2.6, -0.1, 0.1), (0, -H, 0.5, 0, 2.6, -0.02, 0.95), 0.01)
    for i in range(n + 1):
        x = 0.16 if i == 0 else -0.16 if i == n else 0
        c = [(i / n - H, -H, z, 0, x + dx, dy, q) for z, q in ((0, 0.3), (1, -0.1)) for dy in (-0.01, 0.31) for dx in (-0.15, 0.15)]
        h.add(c, [BOX[0], BOX[2], BOX[3]] if far else BOX[:4], MOLD)
    h.flood_ring()
    return h


def shop():
    """Quán mặt đường: mặt tiền dài quay ra đường, hai cửa cuốn (một mở nửa), biển hiệu trống chữ, hiên tôn, bàn ghế nhựa."""
    h = House(10, 8, 3.9, 0, 19)
    foot, top = (0, -1.6), (1, 0)

    def half_open(f, q, d):
        a, o, w, (za, lo), (_, hi), _ = q
        self, back = h, 2.4
        p = lambda u, z, e: f(a, o + u * w, za, z, e)
        for part, c in ((DARK, ((-1, lo, back), (1, lo, back), (1, hi, back), (-1, hi, back))), (SLAB, ((-1, lo, d), (1, lo, d), (1, lo, back), (-1, lo, back))), (DARK, ((-1, hi, d), (1, hi, d), (1, hi, back), (-1, hi, back)))):
            self.quad(part, *(p(*x) for x in c))
        for u in (-1, 1):
            self.quad(PLAIN, p(u, lo, d), p(u, lo, back), p(u, hi, back), p(u, hi, d))
        h.shutter()(f, (a, o, w, (za, hi - 1.0), (za, hi), None), d)
        h.fbox(f, WOOD, a, o - w + 0.15, o + w - 0.5, za, lo, lo + 0.95, 1.0, 1.5, 0.02)
        for k in range(3):
            z = lo + 0.6 + k * 0.5
            h.plate(f, WOOD, a, o - w + 0.05, o + w - 0.05, za, z, z + 0.04, back - 0.35, back)
            for i in range(6):
                u = o - w + 0.2 + i * 0.36
                h.plate(f, (CLOTH, STEEL, POT)[(i + k) % 3], a, u, u + 0.24, za, z + 0.04, z + 0.3, back - 0.28, back - 0.05)

    h.wall("front", foot, top, [(-0.33, 0, 1.28, (0, 0.1), (0, 2.8), h.shutter()), (0, 0, 1.28, (0, 0.1), (0, 2.8), half_open), (0.33, 0, 1.0, (0, 0.1), (0, 2.6), h.leaves(4, MOLD))])
    h.wall("back", foot, top, [(-0.3, 0, 0.42, (0, 0.1), (0, 2.2), h.leaves(1)), (0.2, 0, 0.55, (0, 1.1), (0, 2.3), h.casement())])
    for s in ("left", "right"):
        h.wall(s, foot, top, [(0.2, 0, 0.5, (0, 1.2), (0, 2.3), h.casement())])
    f = h.side("front")
    for a, u0, u1 in ((-H, -0.02, 0.24), (H, -0.24, 0.02)):
        h.fbox(f, TILE, a, u0, u1, 0, -1.6, 2.9, -0.05, 0)
    # Tường chắn mái trước, hai bên thấp dần; mái tôn dốc về sau nấp phía sau.
    hi, lo = 1.15, 0.2
    h.box(PLAIN, (-H, -H, 1, 0, 0, 0, 0), (H, -H, 1, 0, 0, 0.14, hi))
    h.box(MOLD, (-H, -H, 1, 0, -0.05, -0.06, hi), (H, -H, 1, 0, 0.05, 0.2, hi + 0.09), 0.015)
    for s in (-1, 1):
        x = sorted((0, -s * 0.14))
        h.hexa([(s * H, y, 1, 0, o, dy, q) for z in (0, 1) for y, dy, t in ((-H, 0.14, 0.75), (H, 0, lo)) for o in x for q in (z * t,)], PLAIN)
    h.corrugated(lambda x: (x * H, H, 1, 0, -x * 0.14, 0.35, 0.02), lambda x: (x * H, -H, 1, 0, -x * 0.14, 0.14, 0.55), 40, 0.035, ROOF)
    h.quad(MOLD, (-H, H, 1, 0, 0, 0.35, -0.05), (H, H, 1, 0, 0, 0.35, -0.05), (H, H, 1, 0, 0, 0.35, 0.04), (-H, H, 1, 0, 0, 0.35, 0.04))
    # Biển hiệu: khung và mặt biển, không chữ.
    h.fbox(f, MOLD, 0, -3.6, 3.6, 1, -0.35, 0.85, -0.14, 0, 0.015)
    h.plate(f, CLOTH, 0, -3.5, 3.5, 1, -0.26, 0.76, -0.17, -0.14)
    h.plate(f, MOLD, 0, -3.5, 3.5, 1, -0.1, -0.04, -0.18, -0.17)
    for u in (-2.7, 0, 2.7):
        h.tube(BAR, f(0, u, 1, 0.85, -0.05), f(0, u, 1, 1.0, -0.6), 0.015, n=4, cap=False)
        h.fbox(f, BAR, 0, u - 0.12, u + 0.12, 1, 0.94, 1.0, -0.72, -0.55)
    # Mái hiên tôn, xà, cột thép.
    d = 2.3
    h.corrugated(lambda x: (x * H, -H, 1, 0, x * 0.1, -d, -1.0), lambda x: (x * H, -H, 1, 0, x * 0.1, 0, -0.5), 44, 0.035)
    h.box(BAR, (-H, -H, 1, 0, -0.05, -d + 0.1, -1.1), (H, -H, 1, 0, 0.05, -d + 0.18, -1.0))
    for i in range(7):
        h.hexa([(i / 6 - H, -H, 1, 0, x, y, z + dz) for dz in (0, 0.06) for y, z in ((-d + 0.05, -1.07), (0, -0.57)) for x in (-0.025, 0.025)], BAR)
    for a, x in ((-H, 0.12), (-0.165, 0), (0.165, 0), (H, -0.12)):
        h.tube(BAR, (a, -H, 0, 0, x, -d + 0.14, -1.2), (a, -H, 1, 0, x, -d + 0.14, -1.05), 0.045, n=8, cap=False)
    h.box(SLAB, (-H, -H, 0, 0, 0, -d - 0.1, -1.2), (H, -H, 0, 0, 0, 0, 0.1), 0.02)
    # Tủ mát, bàn ghế nhựa, chậu cây, xe máy, cục nóng, bồn nước.
    fridge = lambda x, y, z: (0.165, -H, 0, 0, x, y, 0.1 + z)
    h.box(STEEL, fridge(-0.32, -0.65, 0), fridge(0.32, -0.05, 1.85), 0.02)
    h.box(GLASS, fridge(-0.25, -0.67, 0.3), fridge(0.25, -0.64, 1.7))
    for a in (-0.3, -0.02):
        at = lambda x, y, z: (a, -H, 0, 0, x, -1.45 + y, 0.1 + z)
        h.tube(STEEL, at(0, 0, 0.68), at(0, 0, 0.71), 0.4, n=14)
        h.tube(BAR, at(0, 0, 0), at(0, 0, 0.68), 0.03, n=5, cap=False)
        h.tube(BAR, at(0, 0, 0), at(0, 0, 0.03), 0.22, n=8)
        for x, y in ((0.62, 0.1), (-0.62, -0.1), (0.08, 0.58)):
            h.tube(CLOTH, at(x, y, 0), at(x, y, 0.42), 0.17, 0.13, n=8)
    h.plant(-H, -H, 0, 0.35, -d + 0.45, 0.1, 1.0)
    h.plant(H, -H, 0, -0.35, -0.4, 0.1, 1.1)
    h.motorbike(0.34, -H, 0, -1.35, 0.1)
    h.aircon(h.side("right"), -0.2, 1, -0.95)
    h.tank(0.3, 0.2, 1, 0.12)
    h.flood_ring()
    return h


# Bản xa: cùng cỡ, cùng chỗ cửa, bỏ chi tiết dưới khoảng 20 cm. Cửa là ô phẳng cắt vào tường nên không nháy hình.
def far_tank(h, ax, ay, az, base, y=0.0, aw=0):
    P = lambda dx, dy, dz: (ax, ay, az, aw, dx, y + dy, base + dz)
    n = 6
    h.lathe(STEEL, [[P(x, math.cos(i / n * math.tau) * 0.53, 1.24 + math.sin(i / n * math.tau) * 0.53) for i in range(n)] for x in (-0.95, 0.95)], n)
    for x in (-0.95, 0.95):
        h.add([P(x, math.cos(i / n * math.tau) * 0.53, 1.24 + math.sin(i / n * math.tau) * 0.53) for i in range(n)], [tuple(range(n))], STEEL)
    for x in (-0.62, 0.62):
        h.quad(BAR, P(x, -0.4, 0), P(x, 0.4, 0), P(x, 0.35, 0.8), P(x, -0.35, 0.8))


def far_porch(h, d, zo, zi, posts, part=SHEET):
    p = lambda x, out, t: (x * H, -H, 1, 0, x * 0.1, -d if out else 0, (zo if out else zi) + t)
    h.quad(part, p(-1, True, 0.03), p(1, True, 0.03), p(1, False, 0.03), p(-1, False, 0.03))
    h.quad(BAR, p(-1, True, -0.08), p(1, True, -0.08), p(1, True, 0.03), p(-1, True, 0.03))
    for a, x in posts:
        h.post(MOLD, a, -H, x, -d + 0.18, (0, 0), (1, zo), 0.07)


def far_gable():
    h = House(11.5, 7.2, 3.5, 1.95)
    foot, top, sill, head = (0, -1.6), (1, 0), (0, 1.0), (0, 2.35)
    glass, wood = h.pane(), h.pane(WOOD)
    h.wall("front", foot, top, [(0, 0, 0.92, (0, 0.17), (0, 2.45), wood)] + [(s * 0.32, 0, 1.2, sill, head, wood) for s in (-1, 1)], depth=0)
    h.wall("back", foot, top, [(-0.3, 0, 0.5, sill, head, glass), (0.12, 0, 0.45, (0, 0.1), (0, 2.2), wood)], depth=0)
    for s in ("left", "right"):
        h.wall(s, foot, top, [(-0.2, 0, 0.55, sill, head, glass), (0.24, 0, 0.55, sill, head, glass)], depth=0)
    for x in (-1, 1):
        h.add([(x * H, -H, 1, 0, 0, 0, 0), (x * H, H, 1, 0, 0, 0, 0), (x * H, 0, 1, 1, 0, 0, 0)], [(0, 1, 2)], PLAIN)
    for s in (-1, 1):
        e, r = eave_ridge(0.4, 0.55, 0.16, s)
        h.quad(ROOF, e(-1, 0.16), e(1, 0.16), r(1, 0.16), r(-1, 0.16))
        h.quad(WOOD, e(-1, 0.02), e(1, 0.02), r(1, 0.02), r(-1, 0.02))
        h.quad(WOOD, e(-1, -0.08), e(1, -0.08), e(1, 0.16), e(-1, 0.16))
        for x in (-1, 1):
            h.quad(WOOD, e(x, -0.1), r(x, -0.1), r(x, 0.16), e(x, 0.16))
    h.box(ROOF, (-H, 0, 1, 1, -0.4, -0.16, 0.1), (H, 0, 1, 1, 0.4, 0.16, 0.28))
    far_porch(h, 2.1, -0.95, -0.4, [(i / 3 - H, (0.15, 0, 0, -0.15)[i]) for i in range(4)])
    h.box(SLAB, (-H, -H, 0, 0, 0, -2.22, -1.2), (H, -H, 0, 0, 0, 0, 0.16))
    far_tank(h, -0.3, H, 0, 0.0, 1.0)
    h.flood_ring()
    return h


def far_tube(floors):
    h = House(14.5, 4.8, 3.55 * floors, 0)
    fl = lambda k: (k / floors, 0 if k else -1.6)
    glass, wood, roll = h.pane(), h.pane(WOOD), h.pane(SHUTTER)
    f = h.side("right")
    h.wall("right", fl(0), fl(1), [(0, 0, 1.55, (0, 0.05), (0, 2.75), roll)], depth=0)
    for s in ("front", "back"):
        h.wall(s, fl(0), (1, 0))
    h.wall("left", fl(0), fl(1), [(0, 0, 0.45, (0, 0.1), (0, 2.2), wood)], depth=0)
    for k in range(1, floors):
        z = k / floors
        h.wall("right", fl(k), fl(k + 1), [(-0.12, 0, 1.0, (z, 0.12), (z, 2.4), wood), (0.3, 0, 0.38, (z, 1.0), (z, 2.4), glass)], depth=0)
        h.wall("left", fl(k), fl(k + 1), [(-0.18, 0, 0.5, (z, 1.0), (z, 2.3), glass)], depth=0)
        rail = lambda a, x, q: (H, a * H, z, 0, x, 0, q)
        h.box(SLAB, rail(-1, 0, -0.14), rail(1, 1.17, 0.1))
        h.quad(BAR, rail(-1, 1.12, 0.88), rail(1, 1.12, 0.88), rail(1, 1.12, 1.0), rail(-1, 1.12, 1.0))
        for s in (-1, 1):
            h.quad(BAR, rail(s, 0, 0.88), rail(s, 1.12, 0.88), rail(s, 1.12, 1.0), rail(s, 0, 1.0))
        for i in range(7):
            a = i / 3 - 1
            h.quad(BAR, *((H, a * H, z, 0, 1.12, y, q) for y, q in ((-0.03, 0.1), (0.03, 0.1), (0.03, 0.9), (-0.03, 0.9))))
    for s in (-1, 1):
        h.hexa([f(s * H, o, z, q, d) for z, q in ((0, -1.6), (1, 0.85)) for d in (-0.12, 0.0) for o in sorted((0, -s * 0.28))], MOLD)
    # Mái hiên tôn, sân thượng, tường chắn, tum, bồn nước.
    eave = lambda a, x, q: (H, a * H, 1 / floors, 0, x, 0, q)
    h.quad(SHEET, eave(-1, 2.05, -0.8), eave(1, 2.05, -0.8), eave(1, 0.02, -0.34), eave(-1, 0.02, -0.34))
    h.quad(SLAB, (-H, -H, 1, 0, 0, 0, 0), (H, -H, 1, 0, 0, 0, 0), (H, H, 1, 0, 0, 0, 0), (-H, H, 1, 0, 0, 0, 0))
    for lo, hi in (((-H, -H, 0, 0), (H, -H, 0, 0.14)), ((-H, H, 0, -0.14), (H, H, 0, 0)), ((-H, -H, 0, 0), (-H, H, 0.14, 0)), ((H, -H, -0.14, 0), (H, H, 0, 0))):
        c = [(*(hi if i else lo)[:1], (hi if j else lo)[1], 1, 0, (hi if i else lo)[2], (hi if j else lo)[3], q) for q in (0, 0.92) for j in (0, 1) for i in (0, 1)]
        h.add(c, BOX, PLAIN)
    h.add([(x, y, 1, 0, 0, o, q) for q in (0, 2.4) for y, o in ((-H, 0.2), (0.1, 0)) for x in (-0.3, -0.02)], BOX[:4], PLAIN)
    h.quad(SHEET, (-0.02, -H, 1, 0, 0.45, 0, 2.42), (-0.02, 0.1, 1, 0, 0.45, 0.2, 2.42), (-0.3, 0.1, 1, 0, -0.25, 0.2, 2.66), (-0.3, -H, 1, 0, -0.25, 0, 2.66))
    far_tank(h, -0.4, 0.22, 1, 0.0)
    h.box(SLAB, (H, -H, 0, 0, 0, 0, -1.2), (H, H, 0, 0, 1.6, 0, 0.05))
    h.flood_ring()
    return h


def far_flat():
    h = House(11, 8, 3.6, 3.4)
    ground = ((-H, 0.0), (H, 0.0), (-H, 1.5), (H, 0.0))
    foot, top, sill, head = (0, -1.6), (1, 0), (0, 1.0), (0, 2.4)
    glass, wood = h.pane(), h.pane(WOOD)
    h.wall("front", foot, top, [(-0.33, 0, 0.65, sill, head, glass), (-0.04, 0, 0.8, (0, 0.17), (0, 2.5), wood), (0.3, 0, 0.75, sill, head, glass)], depth=0, rect=ground)
    h.wall("back", foot, top, [(-0.3, 0, 0.5, sill, head, glass), (0.08, 0, 0.42, (0, 0.1), (0, 2.2), wood)], depth=0, rect=ground)
    for s in ("left", "right"):
        h.wall(s, foot, top, [(-0.2, 0, 0.55, sill, head, glass), (0.24, 0, 0.55, sill, head, glass)], depth=0, rect=ground)
    h.box(SLAB, (-H, -H, 0, 0, 0, 0, -1.2), (H, -H, 0, 0, 0, 1.5, 0.16))
    for a, x in ((-H, 0.16), (-0.18, 0), (0.14, 0), (H, -0.16)):
        h.post(MOLD, a, -H, x, 0.16, (0, 0.16), (1, -0.18), 0.12)
    h.box(MOLD, (-H, -H, 1, 0, -0.35, -0.35, -0.2), (H, H, 1, 0, 0.35, 0.35, 0.02))
    h.quad(SLAB, *((x * H, y * H, 1, 0, x * 0.3, y * 0.3, 0.05) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))))
    cut = -0.1
    c = lambda x, y, q: (x * H, y, 1, 0, 0, 0.07 if y == -H else 0, q)
    for a, b in (((-1, -H), (1, -H)), ((-1, -H), (-1, cut)), ((1, -H), (1, cut))):
        h.quad(BAR, c(*a, 0.82), c(*b, 0.82), c(*b, 0.95), c(*a, 0.95))
    for i in range(5):
        h.post(MOLD, i / 4 - H, -H, 0, 0.07, (1, 0.03), (1, 1.0), 0.08)
    start, high = len(h.v), h.dim[3]
    rear = ((-H, 0.0), (H, 0.0), (cut, 0.0), (H, 0.0))
    up, low, tip = (1, high), (1, 1.0), (1, 2.35)
    h.wall("front", (1, 0), up, [(-0.3, 0, 0.7, low, tip, glass), (0, 0, 0.75, (1, 0.06), (1, 2.35), wood), (0.3, 0, 0.7, low, tip, glass)], depth=0, rect=rear)
    h.wall("back", (1, 0), up, [(-0.28, 0, 0.55, low, tip, glass), (0.2, 0, 0.55, low, tip, glass)], depth=0, rect=rear)
    for s in ("left", "right"):
        h.wall(s, (1, 0), up, [(0, 0, 0.55, low, tip, glass)], depth=0, rect=rear)
    h.upper(start, high)
    h.box(MOLD, (-H, cut, 1, 1, -0.33, -0.85, -0.14), (H, H, 1, 1, 0.33, 0.33, 0.06))
    h.add([(x * H, y, 1, 1, 0, 0, q) for q in (0.06, 0.45) for y in (cut, H) for x in (-1, 1)], BOX[:4], PLAIN)
    far_tank(h, -0.26, 0.24, 1, 0.06, aw=1)
    h.flood_ring()
    return h


def far_warehouse():
    h = House(30, 15, 6, 1.8)
    cut = H - 0.2
    room = ((-H, 0.0), (cut, 0.0), (-H, 0.0), (H, 0.0))
    foot, base, top = (0, -1.6), (0, 1.1), (1, 0)
    glass = h.pane()
    for s in ("front", "back", "left", "right"):
        h.wall(s, foot, base, rect=room)
        lit = [((i + 0.5) / 4 - H, 0, 1.3, (1, -1.3), (1, -0.6), glass) for i in range(4)] if s in ("front", "back") else []
        h.wall(s, base, top, lit, part=SHEET, depth=0, rect=room)
    for a in (-H, cut):
        h.add([(a, -H, 1, 0, 0, 0, 0), (a, H, 1, 0, 0, 0, 0), (a, 0, 1, 1, 0, 0, 0)], [(0, 1, 2)], SHEET)
    for s in (-1, 1):
        e, r = eave_ridge(0.5, 0.5, 0.06, s)
        h.quad(ROOF, e(-1, 0.09), e(1, 0.09), r(1, 0.09), r(-1, 0.09))
        h.quad(SHEET, e(-1, -0.03), e(1, -0.03), r(1, -0.03), r(-1, -0.03))
        h.quad(MOLD, e(-1, -0.12), e(1, -0.12), e(1, 0.09), e(-1, 0.09))
        for x in (-1, 1):
            h.quad(MOLD, e(x, -0.1), r(x, -0.1), r(x, 0.1), e(x, 0.1))
        h.post(BAR, H, s * H, -0.15, -s * 0.19, (0, 0), (1, -0.05), 0.15)
        h.quad(BAR, *((H, s * H * k, 1, 1 - k, -0.15, 0, q) for k, q in ((1, -0.65), (0, -0.65), (0, -0.05), (1, -0.05))))
        vent = lambda x, y, z: (x, 0, 1, 1, 0, y, z)
        h.quad(DARK, vent(-0.4, s * 0.8, -0.1), vent(0.25, s * 0.8, -0.1), vent(0.25, s * 0.8, 0.62), vent(-0.4, s * 0.8, 0.62))
        h.quad(ROOF, vent(-0.41, s * 1.15, 0.6), vent(0.26, s * 1.15, 0.6), vent(0.26, 0, 0.9), vent(-0.41, 0, 0.9))
    for x in (-0.4, 0.25):
        h.add([(x, 0, 1, 1, 0, y, z) for y, z in ((-0.8, -0.1), (0.8, -0.1), (0.8, 0.66), (0, 0.86), (-0.8, 0.66))], [(0, 1, 2, 3, 4)], SHEET)
    h.box(SLAB, (cut, -H, 0, 0, 0, 0, -1.2), (H, H, 0, 0, 0.3, 0, 0.12))
    f = h.side("front", room)
    for u0, d in ((-2.35, -0.14), (0.75, -0.22)):
        h.plate(f, SHUTTER, 0, u0, u0 + 2.35, 0, 0.05, 4.2, d, 0)
    h.plate(f, DARK, 0, 0, 0.75, 0, 0.05, 4.2, -0.06, 0)
    h.hexa([f(0, u, 0, z + t, d) for t in (0, 0.07) for d, z in ((-1.9, 4.35), (0, 4.6)) for u in (-2.9, 3.5)], PORCH)
    h.flood_ring()
    return h


def far_shop():
    h = House(10, 8, 3.9, 0)
    foot, top = (0, -1.6), (1, 0)
    glass, wood = h.pane(), h.pane(WOOD)
    lo = (0, 0.1)
    h.wall("front", foot, top, [(-0.33, 0, 1.28, lo, (0, 2.8), h.pane(SHUTTER)), (0, 0, 1.28, lo, (0, 2.8), h.pane(DARK)), (0.33, 0, 1.0, lo, (0, 2.6), glass)], depth=0)
    h.wall("back", foot, top, [(-0.3, 0, 0.42, lo, (0, 2.2), wood), (0.2, 0, 0.55, (0, 1.1), (0, 2.3), glass)], depth=0)
    for s in ("left", "right"):
        h.wall(s, foot, top, [(0.2, 0, 0.5, (0, 1.2), (0, 2.3), glass)], depth=0)
    h.box(PLAIN, (-H, -H, 1, 0, 0, 0, 0), (H, -H, 1, 0, 0, 0.14, 1.24))
    for s in (-1, 1):
        h.hexa([(s * H, y, 1, 0, o, dy, z * t) for z in (0, 1) for y, dy, t in ((-H, 0.14, 0.75), (H, 0, 0.2)) for o in sorted((0, -s * 0.14))], PLAIN)
    h.quad(ROOF, (-H, H, 1, 0, 0.14, 0.35, 0.05), (H, H, 1, 0, -0.14, 0.35, 0.05), (H, -H, 1, 0, -0.14, 0.14, 0.58), (-H, -H, 1, 0, 0.14, 0.14, 0.58))
    h.plate(h.side("front"), CLOTH, 0, -3.6, 3.6, 1, -0.35, 0.85, -0.17, 0)
    far_porch(h, 2.3, -1.0, -0.5, ((-H, 0.12), (-0.165, 0), (0.165, 0), (H, -0.12)))
    h.box(SLAB, (-H, -H, 0, 0, 0, -2.4, -1.2), (H, -H, 0, 0, 0, 0, 0.1))
    far_tank(h, 0.3, 0.2, 1, 0.12)
    h.flood_ring()
    return h


def pack(h, limit):
    seen, idx = {}, []
    for p in h.v:
        k = (*(round(x * 10000) for x in p[:4]), *(round(x * 1000) for x in p[4:7]), p[7])
        idx.append(seen.setdefault(k, len(seen)))
    tri = [idx[i] for f in h.f for i in f]
    assert len(seen) < 65536, len(seen)
    assert len(tri) // 3 < limit, f"{len(tri) // 3} tam giác, quá mức {limit}"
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


def material(name, color, rough=0.75, metal=0.0, red_back=False):
    """`red_back`: mặt sau phát màu đỏ tím để lộ mặt lật."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if red_back:
        geo, glow, mix = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeMixShader")
        glow.inputs[0].default_value = (1, 0, 1, 1)
        t.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        t.links.new(b.outputs[0], mix.inputs[1])
        t.links.new(glow.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs[0])
    return m


def preview(verts, faces, parts, tone, path, side_x=False, red_back=False, ground=0.0):
    """Ba ảnh 960x540: `path`-truoc.png (mặt trước tầm thấp), `path`-flycam.png (chéo từ trên), `path`-sau.png (phía sau)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    me = bpy.data.meshes.new("mau")
    me.from_pydata(verts, [], faces)
    slot = {}
    for part in sorted(set(parts)):
        slot[part] = len(me.materials)
        me.materials.append(material(str(part), tone[part], 0.18 if part in (GLASS, STEEL) else 0.75, 0.9 if part == STEEL else 0, red_back))
    for poly, p in zip(me.polygons, parts):
        poly.material_index = slot[p]
    s.collection.objects.link(bpy.data.objects.new("mau", me))
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, ground))
    bpy.context.object.data.materials.append(material("dat", (0.22, 0.19, 0.13) if ground == 0 else (0.16, 0.13, 0.08)))
    sun = bpy.data.objects.new("nang", bpy.data.lights.new("nang", "SUN"))
    sun.data.energy, sun.data.angle = 3.0, 0.02
    sun.rotation_euler = Vector((-0.75, 0.4, -0.7) if side_x else (-0.55, 0.62, -0.7)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(sun)
    s.world = bpy.data.worlds.new("troi")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.68, 0.85, 1), 0.45
    cam = bpy.data.objects.new("may", bpy.data.cameras.new("may"))
    cam.data.lens = 40
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 32
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x, s.render.resolution_y = 960, 540
    bpy.context.view_layer.update()
    seen = [v for v in verts if v[2] >= ground - 0.01]
    dep = bpy.context.evaluated_depsgraph_get()
    front = {"truoc": (0.18, -1, 0.16), "flycam": (0.75, -1, 0.75), "sau": (-0.7, 1, 0.45)}
    for name, (x, y, z) in front.items():
        away = Vector((-y, x if name == "truoc" else -x, z) if side_x else (x, y, z))
        cam.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        at, _ = cam.camera_fit_coords(dep, [c for v in seen for c in v])
        cam.location = at + away.normalized() * max((at - Vector((0, 0, at.z / 2))).length * 0.08, 0.2)
        s.render.filepath = f"{path}-{name}.png"
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    names = ["cap4", "ton", "ong2", "ong3", "mai-bang", "kho", "truong", "quan"]
    near = [gable(), gable(True), tube(2), tube(3), flat(), warehouse(), school(), shop()]
    far = [far_gable(), far_gable(), far_tube(2), far_tube(3), far_flat(), far_warehouse(), school(True), far_shop()]
    os.makedirs(args[0], exist_ok=True)
    for file, models in (("nha.bin", near), ("nha-xa.bin", far)):
        with open(os.path.join(args[0], file), "wb") as out:
            for i, m in enumerate(models):
                out.write(pack(m, 350 if m in far else 6000 if i > 3 else 20000))
    if len(args) < 2:
        return
    shots = [(n + k, m) for k, models in (("", near), ("-xa", far)) for n, m in zip(names, models)]
    one = flat()
    one.dim = (*one.dim[:3], 0)
    shots.append(("mai-bang-1tang", one))
    for name, m in shots:
        if len(args) > 2 and args[2] not in name:
            continue
        keep = [f for f in m.f if m.v[f[0]][7] != RING]
        preview([m.pos(p) for p in m.v], keep, [m.v[f[0]][7] for f in keep], TONE, os.path.join(args[1], name), side_x=name.startswith("ong"))


if __name__ == "__main__":
    main()

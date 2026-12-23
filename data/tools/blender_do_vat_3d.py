"""Dựng đồ vật nhỏ trên mặt đất (do-vat.bin) cho màn Toàn cảnh 3D: rác lũ, bụi chuối, hàng rào tre, rào gỗ, tường gạch, khóm lúa, bụi cỏ, đá, cây rơm, lu nước.

blender -b --factory-startup --python data/tools/blender_do_vat_3d.py -- <thư mục ra>

Khuôn tệp: các mẫu nối nhau theo thứ tự KINDS, mỗi mẫu [số đỉnh u32, số chỉ số u32, đỉnh 16 byte, chỉ số u16, đệm tròn 4 byte],
little-endian. Mỗi đỉnh: x, y, z i16 (mm), 0 i16; pháp tuyến i8 x 3 (chia 127), độ bóng u8; màu tuyến tính u8 x 3 (căn bậc hai
rồi nhân 255, để màu tối không bị bậc), 0 u8. Z lên, đáy ở z = 0.
Màu đã nhân sẵn phần khuất sáng tính bằng dò tia, nên nếp túi và lòng thùng tối đúng chỗ mà web không phải tính thêm.
Hình khối tự dựng toàn bộ, không nhãn hiệu, không theo sản phẩm của hãng nào.
"""
import math
import os
import random
import struct
import sys

from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

# Màu tuyến tính, độ bóng, bo mịn pháp tuyến.
PART = {
    "bag": ((0.030, 0.033, 0.040), 0.95, True), "bag_blue": ((0.035, 0.105, 0.20), 0.8, True),
    "bag_white": ((0.52, 0.53, 0.52), 0.7, True), "straw": ((0.46, 0.34, 0.15), 0.05, True), "dead": ((0.20, 0.105, 0.04), 0.05, True),
    "twig": ((0.085, 0.060, 0.038), 0.1, True), "grass": ((0.19, 0.29, 0.08), 0.0, True), "grass_tip": ((0.46, 0.53, 0.19), 0.0, True),
    "grass_dry": ((0.44, 0.37, 0.17), 0.0, True),
    "foam": ((0.80, 0.79, 0.74), 0.10, False), "foam_in": ((0.62, 0.60, 0.55), 0.05, False),
    "carton": ((0.37, 0.235, 0.125), 0.03, False), "carton_in": ((0.26, 0.165, 0.09), 0.02, False), "tape": ((0.50, 0.37, 0.20), 0.5, False),
    "jerry": ((0.025, 0.14, 0.42), 0.55, True), "cap": ((0.60, 0.05, 0.03), 0.5, False),
    "bottle": ((0.46, 0.62, 0.62), 1.0, True), "bottle_green": ((0.07, 0.30, 0.11), 1.0, True), "label": ((0.60, 0.10, 0.06), 0.4, True),
    "crate": ((0.55, 0.045, 0.03), 0.45, False), "basin": ((0.62, 0.10, 0.16), 0.6, True), "tyre": ((0.022, 0.022, 0.023), 0.25, True),
    "sole": ((0.50, 0.13, 0.05), 0.2, False), "strap": ((0.05, 0.05, 0.05), 0.2, False),
    "wood": ((0.20, 0.13, 0.075), 0.05, True), "plank": ((0.30, 0.215, 0.13), 0.05, False), "hyacinth": ((0.085, 0.235, 0.035), 0.55, True),
    "leaf": ((0.12, 0.27, 0.040), 0.5, True), "leaf_old": ((0.34, 0.27, 0.09), 0.1, True), "stem": ((0.25, 0.28, 0.11), 0.2, True),
    "rice": ((0.50, 0.46, 0.18), 0.0, True), "ear": ((0.88, 0.68, 0.30), 0.0, True),
    "bamboo": ((0.52, 0.41, 0.22), 0.25, True), "bamboo_grey": ((0.42, 0.37, 0.28), 0.1, True),
    "stone": ((0.33, 0.31, 0.27), 0.08, False), "stone_pale": ((0.56, 0.53, 0.46), 0.08, False), "stone_rust": ((0.34, 0.24, 0.15), 0.05, False),
    "plaster": ((0.50, 0.45, 0.35), 0.04, False), "plaster_old": ((0.25, 0.24, 0.19), 0.02, False), "brick": ((0.36, 0.11, 0.055), 0.04, False), "coping": ((0.34, 0.32, 0.29), 0.05, False),
    "timber": ((0.19, 0.125, 0.065), 0.05, True), "clay": ((0.18, 0.072, 0.028), 0.75, True), "hay": ((0.52, 0.37, 0.14), 0.0, False), "hay_dark": ((0.28, 0.19, 0.07), 0.0, False),
}
UP = Vector((0, 0, 1))


class Prop:
    def __init__(self):
        self.faces, self.at = [], Matrix.Identity(4)

    def place(self, x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0):
        self.at = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
        return self

    def add(self, verts, faces, part, group=None):
        pts = [self.at @ Vector(p) for p in verts]
        key = group if group is not None else len(self.faces)
        for f in faces:
            self.faces.append(([pts[i] for i in f], part, key))

    def tube(self, path, radii, part, n=6, caps=True):
        path = [Vector(p) for p in path]
        verts = []
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = d.cross(UP if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            up = d.cross(side)
            verts += [p + radii[i] * (math.cos(a) * side + math.sin(a) * up) for a in (math.tau * k / n for k in range(n))]
        faces = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(len(path) - 1) for k in range(n)]
        first = (verts[1] - verts[0]).cross(verts[n] - verts[0])
        assert first.dot(verts[0] - path[0]) >= 0 or radii[0] < 1e-6, 'mặt ống quay vào trong'
        self.add(verts, faces, part)
        if caps:
            self.add(verts, [list(range(n))[::-1]], part)
            self.add(verts, [[(len(path) - 1) * n + k for k in range(n)]], part)

    def box(self, sx, sy, sz, part, x=0.0, y=0.0, z=0.0):
        c = [(x + i * sx / 2, y + j * sy / 2, z + k * sz) for k in (0, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(c, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], part)

    def tray(self, sx, sy, sz, wall, part, inner, taper=1.0):
        """Thùng hở nắp: vỏ ngoài, miệng và lòng thùng, không có mặt thừa."""
        ring = lambda w, z, k: [(i * (sx / 2 - w) * k, j * (sy / 2 - w) * k, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        v = ring(0, 0, taper) + ring(0, sz, 1) + ring(wall, sz, 1) + ring(wall, wall, taper)
        side = lambda a, b: [[a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k] for k in range(4)]
        self.add(v, side(0, 4) + side(4, 8) + [[3, 2, 1, 0]], part)
        self.add(v, side(8, 12) + [[12, 13, 14, 15]], inner)


def bag(o, part, r, seed, squash):
    """Túi rác buộc miệng: thân xệ, nếp chạy dọc hội về nút buộc."""
    n, rings, verts = 14, 7, []
    for i in range(rings + 1):
        t = i / rings
        for k in range(n):
            a = math.tau * k / n
            d = Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, t * 2.4 + seed))
            fold = (0.05 + 0.13 * t) * (1 if k % 2 else -1) * (0.6 + 0.8 * noise.noise(d * 2.3))
            rr = r * math.sin(math.pi * (0.13 + 0.82 * t)) ** 0.60 * (1 + 0.24 * noise.noise(d) + fold)
            z = r * squash * 0.95 * (1 - math.cos(math.pi * t)) * (1 + 0.16 * noise.noise(d * 0.8 + Vector((3, 0, 0))))
            verts.append((rr * math.cos(a), rr * math.sin(a), max(z, 0)))
    faces = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(rings) for k in range(n)]
    o.add(verts, faces, part)
    top = r * squash * 1.86
    for a in (0.4, 1.9, 3.5, 5.0):
        c, s = math.cos(a), math.sin(a)
        o.add([(0, 0, top - 0.03), (c * r * 0.40 - s * 0.07, s * r * 0.40 + c * 0.07, top + r * 0.34), (c * r * 0.46 + s * 0.07, s * r * 0.46 - c * 0.07, top + r * 0.20)], [[0, 1, 2]], part)


def bag_big(o, rng):
    bag(o, "bag", 0.40, 1.7, 0.74)


def bag_pair(o, rng):
    bag(o.place(-0.20, 0, 0, rz=1.1), "bag", 0.31, 5.2, 0.80)
    bag(o.place(0.30, 0.10, 0, rz=0.2, rx=0.35), "bag_white", 0.22, 9.4, 0.62)


def foam_box(o, rng):
    o.place(ry=0.05).tray(0.62, 0.42, 0.36, 0.045, "foam", "foam_in", 0.95)


def foam_lid(o, rng):
    o.place(0, 0, 0.01, rx=0.04, ry=-0.05).box(0.64, 0.44, 0.05, "foam")
    o.place(0.40, 0.24, 0.0, rz=0.9, ry=0.12).box(0.24, 0.17, 0.045, "foam")
    o.place(-0.44, -0.12, 0.0, rz=2.2).box(0.15, 0.11, 0.04, "foam_in")


def carton(o, rng):
    o.place(rx=0.04, ry=-0.03).tray(0.50, 0.38, 0.30, 0.012, "carton", "carton_in")
    for s in (-1, 1):
        o.add([(-0.25, s * 0.19, 0.30), (0.25, s * 0.19, 0.30), (0.24, s * 0.37, 0.24 - 0.05 * s), (-0.24, s * 0.36, 0.27)], [[0, 1, 2, 3]], "carton")
        o.add([(s * 0.25, -0.19, 0.30), (s * 0.25, 0.19, 0.30), (s * 0.41, 0.17, 0.22), (s * 0.40, -0.18, 0.18)], [[0, 1, 2, 3]], "carton")
        o.add([(s * 0.2515, -0.03, 0.02), (s * 0.2515, 0.03, 0.02), (s * 0.2515, 0.03, 0.29), (s * 0.2515, -0.03, 0.29)], [[0, 1, 2, 3]], "tape")


def bottles(o, rng):
    """Ba chai nhựa dạt vào nhau: một chai đơn lẻ nhìn từ xa quá nhỏ."""
    prof = ((0, 0.72), (0.015, 1), (0.10, 0.93), (0.19, 1), (0.245, 0.58), (0.28, 0.36), (0.30, 0.36))
    for x, y, rz, part, k in ((0, 0, 0.4, "bottle", 1.1), (0.17, -0.12, 2.0, "bottle_green", 1.0), (-0.22, 0.13, 2.9, "bottle", 1.25)):
        r = 0.042 * k
        o.place(x, y, r, rx=math.pi / 2, rz=rz)
        o.tube([(0, 0, z * k) for z, _ in prof], [r * q for _, q in prof], part, 7, caps=False)
        o.tube([(0, 0, 0.105 * k), (0, 0, 0.18 * k)], [r * 1.04, r * 1.04], "label", 7, caps=False)
        o.tube([(0, 0, 0.295 * k), (0, 0, 0.32 * k)], [r * 0.46, r * 0.46], "cap", 5)


def jerrycan(o, rng):
    o.place(0, 0, 0.115, rx=math.pi / 2, rz=0.2)
    o.box(0.34, 0.22, 0.38, "jerry", z=-0.19)
    o.box(0.25, 0.13, 0.05, "jerry", z=0.19)
    o.tube([(0.10, 0, 0.23), (0.10, 0, 0.30)], [0.035, 0.035], "cap", 7)
    o.tube([(-0.12, 0, 0.23), (-0.09, 0, 0.31), (0.03, 0, 0.31), (0.05, 0, 0.23)], [0.017] * 4, "jerry", 4, caps=False)


def crate(o, rng):
    """Két nhựa: khung thanh ngang, hở khe."""
    o.place(rx=0.05, ry=0.10)
    o.box(0.46, 0.34, 0.02, "crate")
    for z in (0.02, 0.12, 0.22):
        for s in (-1, 1):
            o.box(0.46, 0.02, 0.055, "crate", 0, s * 0.16, z)
            o.box(0.02, 0.30, 0.055, "crate", s * 0.22, 0, z)


def basin(o, rng):
    n = 14
    o.place(rx=0.10)
    ring = lambda r, z: [(r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z) for k in range(n)]
    v = ring(0.19, 0) + ring(0.29, 0.15) + ring(0.32, 0.155) + ring(0.32, 0.145)
    side = lambda a, b: [[a + k, a + (k + 1) % n, b + (k + 1) % n, b + k] for k in range(n)]
    o.add(v, side(0, n), "basin")
    o.add(v, side(n, 2 * n), "basin")
    o.add(v, [list(range(n))], "basin")


def tyre(o, rng):
    n, m, R, r = 16, 6, 0.24, 0.085
    v = [((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), 0.075 + 0.075 * math.sin(b)) for a in (math.tau * i / n for i in range(n)) for b in (math.tau * j / m for j in range(m))]
    o.add(v, [[i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n) for j in range(m)], "tyre")


def sandals(o, rng):
    for x, y, rz in ((0, 0, 0.5), (0.26, -0.13, 2.4)):
        o.place(x, y, 0, rz=rz)
        out = ((0, -0.7), (0, 0.7), (0.5, 0.8), (0.8, 1.0), (1, 0.5), (1, -0.5), (0.8, -1.0), (0.5, -0.8))
        v = [(0.052 * k * (1.1 if t > 0.5 else 0.85), t * 0.27, z) for z in (0.0, 0.026) for t, k in out]
        o.add(v, [list(range(8, 16))[::-1]] + [[k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k] for k in range(8)], "sole")
        o.tube([(-0.05, 0.12, 0.025), (0, 0.19, 0.065), (0.05, 0.12, 0.025)], [0.011] * 3, "strap", 3, caps=False)


def driftwood(o, rng):
    """Cành khô và ván vỡ nằm chồng nhau, dạng hay thấy nhất ở mép nước."""
    for i in range(9):
        o.place(rng.uniform(-0.5, 0.5), rng.uniform(-0.22, 0.22), 0.02 + 0.012 * i, rz=rng.gauss(0, 0.35) + (math.pi if i % 2 else 0))
        long, r = rng.uniform(0.7, 1.5), rng.uniform(0.012, 0.032)
        o.tube([(-long / 2, 0, 0), (0, rng.uniform(-0.08, 0.08), rng.uniform(0, 0.05)), (long / 2, rng.uniform(-0.14, 0.14), rng.uniform(0, 0.08))], [r, r * 0.8, r * 0.35], "wood", 4, caps=False)
    for y, rz, long in ((0.12, 0.25, 1.15), (-0.16, -0.12, 0.8)):
        o.place(0.1, y, 0.10, rz=rz, ry=0.05)
        o.box(long, 0.11, 0.022, "plank")


def hyacinth(o, rng):
    """Đám bèo lục bình trôi: lá tròn xòe quanh từng gốc."""
    for _ in range(11):
        cx, cy = rng.gauss(0, 0.40), rng.gauss(0, 0.26)
        turn = rng.uniform(0, 6.28)
        for k in range(5):
            a = turn + k * 1.257 + rng.uniform(-0.2, 0.2)
            c, s, lean, w = math.cos(a), math.sin(a), rng.uniform(0.08, 0.15), rng.uniform(0.05, 0.075)
            z = rng.uniform(0.07, 0.17)
            o.place(cx, cy, 0)
            p = lambda u, v, h: (c * u - s * v, s * u + c * v, h)
            o.add([p(0.01, 0, 0.01), p(lean, -w, z), p(lean + w * 1.3, -w * 0.7, z + 0.035), p(lean + w * 1.3, w * 0.7, z + 0.035), p(lean, w, z)], [[0, 1, 2, 3, 4]], "hyacinth")


def leaf(o, rng, root, a, length, pitch, old):
    """Tàu chuối cong, hai nửa phiến gập quanh sống, mép rách so le."""
    out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    n, p, ang, spine = 7, root.copy(), pitch, []
    for i in range(n + 1):
        spine.append(p.copy())
        p = p + (out * math.cos(ang) + UP * math.sin(ang)) * length / n
        ang -= (0.13 if old else 0.27) * (1 + i * 0.09)
    width = length * (0.10 if old else 0.17)
    group = object()
    for s in (-1, 1):
        for i in range(1, n):
            w = [width * math.sin(math.pi * min(1, 0.14 + t * 0.86)) ** 0.6 for t in (i / n, (i + 1) / n)]
            drop = rng.uniform(0.0, 0.10) * length
            q0, q1 = spine[i], spine[i + 1]
            cut = (q1 - q0) * -0.14 * rng.random()
            quad = [q0, q0 + side * s * w[0] + UP * (w[0] * 0.30 - drop), q1 + side * s * w[1] + UP * (w[1] * 0.30 - drop) + cut, q1]
            o.add(quad, [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], "leaf_old" if old else "leaf", group)


def banana(o, rng):
    for x, y, h, lean in ((0, 0, 3.1, 0.10), (0.85, 0.30, 2.5, 0.22), (-0.60, 0.70, 2.1, 0.26), (0.15, -0.80, 1.3, 0.30)):
        away = math.atan2(y, x) if x or y else 0.7
        top = Vector((x + math.cos(away) * lean * h, y + math.sin(away) * lean * h, h))
        r = 0.055 + 0.032 * h
        o.place().tube([(x, y, -0.1), top], [r * 1.25, r * 0.6], "stem", 6, caps=False)
        count = 5 + round(h * 1.2)
        for i in range(count):
            old = i < 2 and h > 1.8
            leaf(o, rng, top - UP * (0.12 * h * (1 - i / count)), away + i * 2.399 + rng.uniform(-0.25, 0.25), h * rng.uniform(0.64, 0.80), -0.5 if old else rng.uniform(0.65, 1.25) * (0.75 + 0.5 * i / count), old)


def fence(o, rng):
    """Một khoang rào tre dài 3 m theo trục x, lặp nối được."""
    for x in (0.0, 1.5):
        o.tube([(x, 0, -0.1), (x + 0.01, 0, 1.35)], [0.055, 0.048], "bamboo_grey", 5)
    for z in (0.35, 1.0):
        o.tube([(-0.05, -0.05, z), (3.05, -0.05, z + 0.01)], [0.028, 0.026], "bamboo_grey", 4, caps=False)
    x = 0.13
    while x < 2.95:
        if abs(x - 1.5) > 0.07 and rng.random() > 0.07:
            o.tube([(x, 0, -0.05), (x + rng.uniform(-0.05, 0.05), 0.005, rng.uniform(1.0, 1.32))], [0.024, 0.019], "bamboo" if rng.random() > 0.35 else "bamboo_grey", 4, caps=False)
        x += rng.uniform(0.13, 0.18)


def rice(o, rng):
    """Dải khóm lúa chín dài 1,5 m theo trục x: lá thẳng ở dưới, bông vàng trĩu xuống ở ngọn. Mỗi lá là một dải mảnh gập đôi."""
    for i in range(8):
        x, y, turn = -0.70 + i * 0.20 + rng.uniform(-0.03, 0.03), rng.uniform(-0.17, 0.17), rng.uniform(0, 6.28)
        for k in range(5):
            a = turn + k * 1.257 + rng.uniform(-0.25, 0.25)
            out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            h, lean, w = rng.uniform(0.46, 0.68), rng.uniform(0.10, 0.20), rng.uniform(0.022, 0.034)
            root = Vector((x, y, -0.03))
            top = root + out * lean + UP * h
            tip = top + out * rng.uniform(0.09, 0.15) - UP * rng.uniform(0.08, 0.17)
            o.add([root - side * w * 0.8, root + side * w * 0.8, top + side * w, top - side * w], [[0, 1, 2, 3]], "rice")
            o.add([top - side * w * 1.25, top + side * w * 1.25, tip], [[0, 1, 2]], "ear")


def scrap(o, rng, x, y, part, r):
    """Mảnh nhựa nhàu: tứ giác méo, hai góc vênh."""
    a = rng.uniform(0, 6.28)
    v = [(x + math.cos(a + k * 1.571) * r * rng.uniform(0.5, 1.3), y + math.sin(a + k * 1.571) * r * rng.uniform(0.5, 1.3), rng.uniform(0.02, 0.075)) for k in range(4)]
    o.add(v, [[0, 1, 2, 3]], part)


def litter(o, rng):
    """Thảm rác đọng ở mép nước, dài theo trục x: rơm, lá khô, cành vụn và mảnh nhựa. Đồ lớn đặt đè lên thảm này."""
    o.place()
    for i in range(58):
        x, y, a = rng.gauss(0, 0.52), rng.gauss(0, 0.15), rng.gauss(0, 0.55)
        long, w, z = rng.uniform(0.14, 0.42), rng.uniform(0.008, 0.018), 0.008 + rng.random() * 0.045
        d, s = Vector((math.cos(a), math.sin(a), 0)) * long / 2, Vector((-math.sin(a), math.cos(a), 0)) * w
        p, lift = Vector((x, y, z)), UP * rng.uniform(-0.008, 0.03)
        o.add([p - d - s, p - d + s, p + d + s + lift, p + d - s + lift], [[0, 1, 2, 3]], "twig" if i % 7 == 0 else "dead" if i % 5 == 0 else "straw")
    for i in range(16):
        x, y, a, r = rng.gauss(0, 0.50), rng.gauss(0, 0.19), rng.uniform(0, 6.28), rng.uniform(0.035, 0.085)
        c, s = math.cos(a), math.sin(a)
        p = lambda u, v, h: (x + c * u - s * v, y + s * u + c * v, h)
        o.add([p(-r, 0, 0.02), p(0, r * 0.45, 0.035), p(r, 0, 0.05), p(0, -r * 0.45, 0.028)], [[0, 1, 2, 3]], "dead" if i % 3 else "leaf_old")
    for part, r in (("bag_white", 0.085), ("foam", 0.045), ("foam", 0.030), ("bag_blue", 0.060), ("cap", 0.040), ("bag", 0.095)):
        scrap(o, rng, rng.gauss(0, 0.45), rng.gauss(0, 0.15), part, r)


def tuft(o, rng):
    """Bụi cỏ dại: lá mảnh cong, vài lá đã úa."""
    o.place()
    for i in range(10):
        a = i * 2.399 + rng.uniform(-0.3, 0.3)
        out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        root = out * rng.uniform(0.01, 0.14) - UP * 0.02
        h, lean, w = rng.uniform(0.17, 0.40), rng.uniform(0.04, 0.15), rng.uniform(0.014, 0.024)
        mid = root + out * lean * 0.45 + UP * h * 0.75
        tip = root + out * (lean + rng.uniform(0.03, 0.09)) + UP * h * rng.uniform(0.82, 1.0)
        dry = i % 6 == 5
        o.add([root - side * w, root + side * w, mid + side * w * 0.7, mid - side * w * 0.7], [[0, 1, 2, 3]], "grass_dry" if dry else "grass")
        o.add([mid - side * w * 0.7, mid + side * w * 0.7, tip], [[0, 1, 2]], "grass_dry" if dry else "grass_tip")


def rocks(o, rng):
    """Cụm đá: vài hòn góc cạnh to nhỏ, chìm một phần xuống đất."""
    o.place()
    g = (1 + 5**0.5) / 2
    ico = [Vector(p).normalized() for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    faces = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    for x, y, r, part in ((0, 0, 0.27, "stone"), (0.38, 0.16, 0.16, "stone_pale"), (-0.30, 0.24, 0.12, "stone_rust"), (0.16, -0.34, 0.10, "stone"), (-0.42, -0.18, 0.075, "stone_pale"), (0.52, -0.20, 0.06, "stone_rust")):
        turn, tall = Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z"), rng.uniform(0.50, 0.78)
        v = []
        for d in ico:
            k = r * rng.uniform(0.72, 1.30)
            p = turn @ Vector((d.x * k * 1.15, d.y * k * 0.90, d.z * k * tall))
            v.append((x + p.x, y + p.y, max(p.z + r * tall * 0.45, -0.02)))
        o.add(v, faces, part)


def wall(o, rng):
    """Khoang tường gạch trát vữa dài 3 m: chân ẩm sẫm màu, mũ xi măng, trụ hai đầu, vài chỗ tróc lộ gạch."""
    o.place(1.5, 0, 0)
    o.box(3.0, 0.13, 0.20, "plaster_old", z=-0.02)
    o.box(3.0, 0.11, 0.62, "plaster", z=0.18)
    o.box(3.02, 0.17, 0.07, "coping", z=0.80)
    for x in (-1.5, 0.0, 1.5):
        o.box(0.21, 0.21, 0.96, "plaster", x=x, z=-0.02)
        o.box(0.27, 0.27, 0.07, "coping", x=x, z=0.94)
    for x, z, w, h in ((-0.95, 0.30, 0.42, 0.20), (0.55, 0.52, 0.26, 0.17), (1.05, 0.22, 0.34, 0.13)):
        for s in (-1, 1):
            y = s * 0.0565
            q = [(x - w / 2, y, z), (x + w / 2, y, z + rng.uniform(-0.04, 0.04)), (x + w * 0.3, y, z + h), (x - w * 0.42, y, z + h * rng.uniform(0.6, 1.0))]
            o.add(q if s < 0 else q[::-1], [[0, 1, 2, 3]], "brick")


def rail(o, rng):
    """Khoang rào gỗ tạp dài 3 m: cọc xiêu, hai thanh ngang không thẳng."""
    o.place()
    for x in (0.0, 1.0, 2.0, 3.0):
        o.tube([(x, 0, -0.1), (x + rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0.92, 1.12))], [0.06, 0.047], "timber", 5)
    for z in (0.42, 0.78):
        o.tube([(x, rng.uniform(-0.03, 0.03) - 0.055, z + rng.uniform(-0.07, 0.07)) for x in (-0.05, 1.0, 2.0, 3.05)], [0.03] * 4, "timber", 4, caps=False)


def haystack(o, rng):
    """Cây rơm quanh cọc, thân phình, đỉnh nhọn, rơm xổ ra."""
    o.place()
    n = 16
    prof = ((-0.05, 0.70), (0.30, 1.02), (0.85, 1.17), (1.50, 1.02), (2.00, 0.74), (2.40, 0.42), (2.68, 0.07))
    v = []
    for i, (z, r) in enumerate(prof):
        for k in range(n):
            a = math.tau * k / n
            d = Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, z * 2.6))
            rr = r * (1 + 0.17 * noise.noise(d) + (0.05 if k % 2 else -0.05))
            v.append((rr * math.cos(a), rr * math.sin(a), z + (0.09 * noise.noise(d * 1.7) if i else 0)))
    for i in range(len(prof) - 1):
        o.add(v, [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for k in range(n)], "hay_dark" if i == 0 else "hay")
    for i in range(46):
        ring = rng.randrange(1, len(prof) - 1)
        p = Vector(v[ring * n + rng.randrange(n)])
        out = Vector((p.x, p.y, 0)).normalized()
        side = Vector((-out.y, out.x, 0)) * rng.uniform(0.02, 0.045)
        o.add([p - side, p + side, p + out * rng.uniform(0.10, 0.28) - UP * rng.uniform(0.08, 0.30)], [[0, 1, 2]], "hay_dark" if i % 3 == 0 else "hay")
    o.tube([(0, 0, 2.55), (0.03, 0, 3.15)], [0.055, 0.035], "timber", 5)


def jars(o, rng):
    """Hai lu sành hứng nước mưa, một cái đậy nắp gỗ."""
    for x, y, k, lid in ((0, 0, 1.0, True), (0.62, 0.10, 0.72, False)):
        o.place(x, y, 0)
        prof = ((-0.02, 0.17), (0.12, 0.27), (0.34, 0.345), (0.55, 0.31), (0.68, 0.205), (0.75, 0.245))
        o.tube([(0, 0, z * k) for z, _ in prof], [r * k for _, r in prof], "clay", 12, caps=False)
        o.tube([(0, 0, 0.72 * k), (0, 0, (0.775 if lid else 0.69) * k)], [0.25 * k, (0.25 if lid else 0.20) * k], "timber" if lid else "stone", 12)


# Thứ tự này phải khớp KINDS trong web/src/components/province3d/ground-props.ts.
KINDS = [bag_big, bag_pair, foam_box, foam_lid, carton, bottles, jerrycan, crate, basin, tyre, sandals, driftwood, hyacinth, banana, fence, rice, litter, tuft, rocks, wall, rail, haystack, jars]


def open_sky(bvh, p, n, reach):
    """Phần bầu trời một điểm nhìn thấy, trọng số cosin; mặt đất z = 0 cũng che."""
    side = n.cross(UP if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
    up, seen, rays = n.cross(side), 0, 48
    for i in range(rays):
        u, a = (i + 0.5) / rays, i * 2.399963
        d = (n * math.sqrt(1 - u) + (side * math.cos(a) + up * math.sin(a)) * math.sqrt(u)).normalized()
        if (d.z >= 0 or (p.z + 0.004) / -d.z > reach) and bvh.ray_cast(p + n * 0.004, d, reach)[0] is None:
            seen += 1
    return seen / rays


def pack(o, kind):
    verts, polys = [], []
    for pts, _, _ in o.faces:
        polys.append(list(range(len(verts), len(verts) + len(pts))))
        verts += pts
    bvh = BVHTree.FromPolygons(verts, polys)
    normal = lambda pts: sum(((pts[i] - pts[0]).cross(pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)), Vector())
    at = lambda key, p: (key, round(p.x, 4), round(p.y, 4), round(p.z, 4))
    smooth = {}
    for pts, _, key in o.faces:
        for p in pts:
            smooth[at(key, p)] = smooth.get(at(key, p), Vector()) + normal(pts)
    thin = kind in (banana, hyacinth, rice, litter, tuft)
    reach = max(max(p.x for p in verts) - min(p.x for p in verts), 0.3) * 0.6
    seen, tri, sky = {}, [], {}
    for pts, part, key in o.faces:
        (r, g, b), gloss, soft = PART[part]
        flat = normal(pts).normalized()
        ids = []
        for p in pts:
            n = smooth[at(key, p)].normalized() if soft and smooth[at(key, p)].length > 1e-9 else flat
            k = at(key, p) + tuple(round(q, 2) for q in n)
            if k not in sky:
                # Lá mỏng nhận sáng cả hai mặt: lấy mặt thoáng hơn.
                sky[k] = max(open_sky(bvh, p, n, reach), open_sky(bvh, p, -n, reach)) if thin else open_sky(bvh, p, n, reach)
            f = 0.30 + 0.70 * sky[k]
            if kind is rice:  # gốc chìm trong thảm lúa, ngọn sáng như mặt ruộng
                f = 0.45 + 0.62 * min(1, max(0, p.z) / 0.5)
            if kind is tuft:  # gốc tối, ngọn bắt nắng
                f = 0.55 + 0.55 * min(1, max(0, p.z) / 0.3)
            if kind in (wall, rocks):  # khối lồng vào nhau và vào đất: dò tia ra đỉnh đen thui, nên chỉ tối dần về chân
                f = 0.62 + 0.38 * min(1, max(0, p.z) / (0.55 if kind is wall else 0.16))
            f *= 1 + 0.16 * noise.noise(p * 9.0)
            row = (*(round(q * 1000) for q in p), 0, *(round(q * 127) for q in n), round(gloss * 255), *(min(255, max(0, round(math.sqrt(q * f) * 255))) for q in (r, g, b)), 0)
            ids.append(seen.setdefault(row, len(seen)))
        for i in range(1, len(ids) - 1):
            tri += [ids[0], ids[i], ids[i + 1]]
    raw = struct.pack("<II", len(seen), len(tri)) + b"".join(struct.pack("<4h3bB4B", *v) for v in seen) + struct.pack(f"<{len(tri)}H", *tri)
    print(f"MAU {kind.__name__}: dinh {len(seen)}, tam giac {len(tri) // 3}, byte {len(raw)}")
    return raw + b"\0" * (-len(raw) % 4)


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "do-vat.bin"), "wb") as f:
        for kind in KINDS:
            o = Prop()
            kind(o, random.Random(38))
            f.write(pack(o, kind))


main()

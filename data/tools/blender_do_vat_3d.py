"""Dựng đồ vật nhỏ trên mặt đất (do-vat.bin) cho màn Toàn cảnh 3D: rác lũ, bụi chuối, hàng rào tre, khóm lúa.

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
    "bag": ((0.016, 0.017, 0.020), 0.95, True), "bag_blue": ((0.035, 0.105, 0.20), 0.8, True),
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
    bag(o.place(0.30, 0.10, 0, rz=0.2, rx=0.35), "bag_blue", 0.22, 9.4, 0.70)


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


# Thứ tự này phải khớp KINDS trong web/src/components/province3d/ground-props.ts.
KINDS = [bag_big, bag_pair, foam_box, foam_lid, carton, bottles, jerrycan, crate, basin, tyre, sandals, driftwood, hyacinth, banana, fence, rice]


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
    thin = kind in (banana, hyacinth, rice)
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

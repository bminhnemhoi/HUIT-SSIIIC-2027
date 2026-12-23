"""Dựng phương tiện cứu hộ (cuu-ho.bin) và mô đun cầu, cột điện hạ thế (cau.bin) cho màn Toàn cảnh 3D.

blender -b --factory-startup --python data/tools/blender_cuu_ho_cau_3d.py -- <thư mục ra> [thư mục ảnh xem trước] [lọc tên ảnh]

Khuôn tệp: các mẫu nối nhau, mỗi mẫu [số đỉnh u32, số chỉ số u32, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte], little-endian.
Mỗi đỉnh: x, y, z (mm, chia 1000 ra mét), pháp tuyến nx, ny, nz (chia 32767), mã vật liệu, 0 (để dành).
Z lên, đáy ở z = 0, hướng trước là -Y, mặt ngoài ngược chiều kim đồng hồ. Mã vật liệu xem bảng PAINT ở dưới, 5 và 9-20 trùng PART của nhà.
Kích thước theo cỡ phổ biến ngoài đời, không theo một kiểu xe hay hãng nào. Hình khối tự dựng toàn bộ.

cuu-ho.bin: 0 xuồng máy ba người mặc áo phao (đặt gốc thấp hơn mặt nước 0,25 m), 1 xe bán tải cứu hộ, 2 xe tải thùng bạt.
cau.bin, gốc ở tim cầu:
  0 nhịp: dài đúng 12 m (y từ -6 tới 6), rộng 8 m, mặt đường ở z = 1,15. Lặp theo y; muốn cầu rộng hẹp khác thì co giãn x.
  1 lan can: một bên, dài đúng 12 m, z = 0 đặt lên mặt bản (z = 1,10 của nhịp), x = 0 là tim gờ. Đặt ở x = ±(nửa rộng - 0,2).
  2 trụ: đáy bệ z = 0, mặt gối z = 7,0 là chỗ đặt đáy nhịp. Đặt giữa hai nhịp; nước nông thì hạ cả trụ xuống.
  3 đầu cầu (mố): mặt trước -Y đỡ nhịp, mặt gối z = 3,0, mặt đường z = 4,15; tường sau ở y = 0,6 là chỗ nhịp kết thúc.
  4 cột điện hạ thế: cột ly tâm dài 8,5 m chôn 1,4 m nên nhô 7,1 m. Bốn điểm buộc dây (m): x = 0,24; y = 0; z = WIRE_Z.
"""
import math
import os
import struct
import sys

import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_nha_3d import BAR, DARK, GLASS, MOLD, SHUTTER, STEEL, TONE, WOOD, House, preview

BODY, ACCENT, RUBBER, LAMP, BEACON, VEST, SKIN, CANVAS, CONCRETE, ASPHALT, CERAMIC, HULL = range(21, 33)
PAINT = {
    **TONE,
    BODY: (0.80, 0.80, 0.78),  # sơn thân xe
    ACCENT: (0.62, 0.05, 0.04),  # sơn đỏ cứu hộ
    RUBBER: (0.03, 0.03, 0.032),  # lốp, đệm cao su
    LAMP: (0.90, 0.88, 0.75),  # đèn trước
    BEACON: (0.85, 0.04, 0.03),  # đèn ưu tiên, đèn hậu
    VEST: (0.95, 0.27, 0.03),  # áo phao, phao tròn
    SKIN: (0.55, 0.33, 0.22),
    CANVAS: (0.16, 0.22, 0.12),  # bạt thùng xe
    CONCRETE: (0.52, 0.51, 0.48),
    ASPHALT: (0.09, 0.09, 0.095),
    CERAMIC: (0.33, 0.12, 0.06),  # sứ cách điện
    HULL: (0.75, 0.25, 0.05),  # vỏ xuồng
}
WIRE_Z = (6.85, 6.60, 6.35, 6.10)
SMOOTH = math.cos(math.radians(38))
P = lambda x, y, z: (0, 0, 0, 0, x, y, z)


class Solid(House):
    """Dùng lại các khối của House với neo bằng 0. Mỗi lần thêm là một khối kín, nên hướng mặt ngoài luôn xác định được."""

    def __init__(self):
        super().__init__(1, 1, 1, 1)
        self.tri = []

    def add(self, verts, faces, part, bevel=0.0):
        bm = bmesh.new()
        made = [bm.verts.new(p[4:7]) for p in verts]
        for f in faces:
            bm.faces.new([made[i] for i in f])
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=2e-4)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        assert all(e.is_manifold for e in bm.edges), f"khối hở, vật liệu {part}"
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        for f in bm.faces:
            if f.calc_area() < 1e-7:
                continue
            row = []
            for v in f.verts:
                n = Vector()
                for near in sorted(tuple(g.normal * g.calc_area()) for g in v.link_faces if g.normal.dot(f.normal) > SMOOTH):
                    n += Vector(near)
                row.append((v.co.copy(), n.normalized()))
            self.tri.append((row, part))
        bm.free()

    def b(self, part, x0, x1, y0, y1, z0, z1, bevel=0.0):
        self.box(part, P(x0, y0, z0), P(x1, y1, z1), bevel)

    def prism(self, part, poly, x0, x1):
        """Đa giác (y, z), có thể lõm, kéo theo x. `x0`, `x1` là số hoặc hàm của z."""
        n = len(poly)
        at = lambda x, z: x(z) if callable(x) else x
        verts = [P(at(x, z), y, z) for x in (x0, x1) for y, z in poly]
        caps = tessellate_polygon([[Vector((y, z, 0)) for y, z in poly]])
        self.add(verts, [t for t in caps] + [tuple(n + i for i in t) for t in caps] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], part)

    def along(self, part, poly, y0, y1):
        """Mặt cắt (x, z) kéo dọc theo y."""
        n = len(poly)
        caps = tessellate_polygon([[Vector((x, z, 0)) for x, z in poly]])
        self.add([P(x, y, z) for y in (y0, y1) for x, z in poly], [t for t in caps] + [tuple(n + i for i in t) for t in caps] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], part)

    def ball(self, part, c, r, n=10, m=6, low=0.0, squash=1.0):
        """Khối cầu, hoặc phần trên của nó khi `low` > 0 (tính theo góc)."""
        rings = []
        for k in range(m + 1):
            a = -math.pi / 2 + low + (math.pi - low) * k / m
            rings.append([P(c[0] + math.cos(a) * r * math.cos(i / n * math.tau), c[1] + math.cos(a) * r * math.sin(i / n * math.tau), c[2] + math.sin(a) * r * squash) for i in range(n)])
        faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m) for i in range(n)]
        if low:
            faces.append(tuple(range(n)))
        self.add([p for ring in rings for p in ring], faces, part)

    def wheel(self, x, y, r, w):
        """Bánh xe trục ngang: lốp vát cạnh, mâm và nắp trục."""
        s = 1 if x > 0 else -1
        n = 24  # chia hết cho 4 để có đỉnh chạm đúng mặt đất
        ring = lambda dx, q: [P(x + dx, y + math.cos(i / n * math.tau) * q, r + math.sin(i / n * math.tau) * q) for i in range(n)]
        rows = [ring(dx, q) for dx, q in ((-w / 2, r * 0.9), (-w / 2 + 0.03, r), (w / 2 - 0.03, r), (w / 2, r * 0.9))]
        faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)]
        self.add([p for q in rows for p in q], faces + [tuple(range(n)), tuple(range(3 * n, 4 * n))], RUBBER)
        out = x + s * w / 2
        self.tube(STEEL, P(out - s * 0.05, y, r), P(out + s * 0.012, y, r), r * 0.62, r * 0.58, n=14)
        self.tube(DARK, P(out, y, r), P(out + s * 0.035, y, r), r * 0.2, n=8)

    def person(self, x, y, seat, face=-1, reach=0.42, drop=0.12):
        """Người ngồi mặc áo phao, đội mũ. `seat`: cao mặt ghế; `face` = -1 là quay về mũi (-Y)."""
        for s in (-1, 1):
            hip, knee, foot = P(x + s * 0.1, y, seat + 0.09), P(x + s * 0.13, y + face * 0.42, seat + 0.1), P(x + s * 0.13, y + face * 0.4, seat - 0.28)
            self.tube(DARK, hip, knee, 0.085, 0.07, n=7)
            self.tube(DARK, knee, foot, 0.068, 0.055, n=7)
            shoulder, elbow, hand = P(x + s * 0.21, y, seat + 0.5), P(x + s * 0.27, y + face * 0.12, seat + 0.27), P(x + s * 0.18, y + face * reach, seat + 0.5 - drop - 0.12)
            self.tube(SHUTTER, shoulder, elbow, 0.058, 0.048, n=6)
            self.tube(SHUTTER, elbow, hand, 0.047, 0.038, n=6)
            self.ball(SKIN, hand[4:7], 0.048, 6, 4)
        torso = lambda w, d, z0, z1, top: [P(x + sx * w * k, y + sy * d * k, z) for z, k in ((z0, 1), (z1, top)) for sy in (-1, 1) for sx in (-1, 1)]
        self.hexa(torso(0.15, 0.1, seat, seat + 0.58, 0.9), SHUTTER, 0.03)
        self.hexa(torso(0.215, 0.165, seat + 0.1, seat + 0.55, 0.84), VEST, 0.04)
        self.b(LAMP, x - 0.187, x + 0.187, y - 0.17, y + 0.17, seat + 0.29, seat + 0.33)
        self.tube(SKIN, P(x, y, seat + 0.54), P(x, y, seat + 0.66), 0.055, n=7)
        self.ball(SKIN, (x, y + face * 0.01, seat + 0.75), 0.105, 10, 6, squash=1.15)
        self.ball(ACCENT, (x, y, seat + 0.775), 0.128, 10, 5, low=1.45)


def loft(o, part, rows):
    """Các vòng điểm cùng số đỉnh nối nhau thành khối kín; hai đầu bịt bằng đa giác, có thể lõm."""
    n = len(rows[0])
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rows) - 1) for i in range(n)]
    for k in (0, len(rows) - 1):
        cap = tessellate_polygon([[Vector((p[0], p[2], 0)) for p in rows[k]]])
        faces += [tuple(k * n + i for i in t) for t in cap]
    o.add([P(*p) for row in rows for p in row], faces, part)


def boat():
    """Xuồng vỏ cứng dài khoảng 5,6 m, rộng 1,9 m, máy treo ngoài."""
    o = Solid()
    # y, nửa rộng, cao mạn, đáy, cạnh hông, sàn
    st = [(2.55, 0.90, 0.70, 0.0, 0.2, 0.31), (1.0, 0.95, 0.70, 0.0, 0.2, 0.31), (-0.6, 0.92, 0.73, 0.0, 0.22, 0.31), (-1.6, 0.74, 0.80, 0.05, 0.3, 0.38), (-2.3, 0.46, 0.90, 0.2, 0.46, 0.54), (-2.75, 0.16, 0.98, 0.46, 0.68, 0.76)]
    rows = []
    for y, w, zs, zk, zc, zf in st:
        i, g = max(w - 0.09, 0.05), max(w * 0.8 - 0.07, 0.03)
        half = [(w * 0.8, zc), (w, zs), (i, zs), (g, zf)]
        rows.append([(0, y, zk)] + [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)])
    loft(o, HULL, rows)
    o.prism(HULL, [(2.45, 0.28), (2.45, 0.68), (2.6, 0.68), (2.57, 0.12), (2.5, 0.12)], -0.86, 0.86)
    o.prism(HULL, [(-2.758, 0.72), (-2.758, 0.97), (-2.0, 0.84), (-2.0, 0.80), (-2.3, 0.74)], -0.12, 0.12)
    o.b(BODY, -0.19, 0.19, -2.83, -2.7, 0.93, 1.03, 0.03)
    o.b(RUBBER, -0.2, 0.2, -2.82, -2.7, 0.86, 0.95, 0.03)
    for s in (-1, 1):
        for a, b in zip(st, st[1:]):
            o.tube(RUBBER, P(s * a[1], a[0], a[2] - 0.05), P(s * b[1], b[0], b[2] - 0.05), 0.045, n=6)
            o.tube(BODY, P(s * (a[1] - 0.045), a[0], a[2] + 0.005), P(s * (b[1] - 0.045), b[0], b[2] + 0.005), 0.05, n=6)
    for y in (1.75, 0.55, -0.75):
        o.b(WOOD, -0.8, 0.8, y - 0.15, y + 0.15, 0.53, 0.58, 0.01)
        o.b(BODY, -0.12, 0.12, y - 0.1, y + 0.1, 0.3, 0.53)
    # Máy: nắp vát, thân, chân vịt, cần lái.
    cowl = lambda k, y0, y1, z: [P(sx * k, y, z) for y in (y0, y1) for sx in (-1, 1)]
    o.hexa(cowl(0.17, 2.6, 3.05, 0.72) + cowl(0.14, 2.62, 2.98, 1.08), DARK, 0.04)
    o.b(ACCENT, -0.173, 0.173, 2.66, 3.0, 0.82, 0.86)
    o.b(STEEL, -0.07, 0.07, 2.7, 2.9, 0.12, 0.74, 0.02)
    o.b(DARK, -0.14, 0.14, 2.66, 2.96, 0.14, 0.17)
    o.b(DARK, -0.12, 0.12, 2.5, 2.68, 0.42, 0.72, 0.02)
    o.tube(STEEL, P(0, 2.66, 0.06), P(0, 3.0, 0.06), 0.06, 0.035, n=8)
    for k in range(3):
        a = k * math.tau / 3
        c, s = math.cos(a), math.sin(a)
        o.hexa([P(c * r - s * w, 3.0 + dy, 0.06 + s * r + c * w) if r else P(-s * w, 3.0 + dy, 0.06 + c * w) for r in (0, 0.055) for dy in (-0.01, 0.01) for w in (-0.02, 0.02)], STEEL)
    o.tube(DARK, P(0.02, 2.62, 0.9), P(0.28, 1.58, 0.94), 0.025, n=6)
    # Ba người: một lái, hai ngồi giữa.
    o.person(0.12, 1.75, 0.58, reach=0.2, drop=0.05)
    o.person(-0.42, 0.55, 0.58)
    o.person(0.36, -0.75, 0.58)
    # Phao tròn, can xăng, cuộn dây, mái chèo.
    n, m = 14, 6
    ring = [[P(0.45 + math.cos(i / n * math.tau) * (0.27 + math.cos(j / m * math.tau) * 0.075), 0.95 + math.sin(i / n * math.tau) * (0.27 + math.cos(j / m * math.tau) * 0.075), 0.66 + math.sin(j / m * math.tau) * 0.07) for j in range(m)] for i in range(n)]
    o.add([p for q in ring for p in q], [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(n) for j in range(m)], VEST)
    o.b(ACCENT, -0.6, -0.25, 2.0, 2.3, 0.31, 0.56, 0.03)
    o.tube(BODY, P(0, -1.6, 0.36), P(0, -1.6, 0.46), 0.2, n=12)
    o.tube(WOOD, P(-0.68, 1.9, 0.6), P(-0.68, -0.3, 0.6), 0.02, n=5)
    o.b(WOOD, -0.70, -0.66, -0.8, -0.3, 0.58, 0.74, 0.008)
    return o


def arch(cy, r, cz, z, n=8):
    """Vòm bánh từ mép trước ra mép sau, bắt đầu và kết thúc ở cao độ z."""
    a0 = math.asin(max(min((z - cz) / r, 1), -1))
    return [(cy - math.cos(a0 + (math.pi - 2 * a0) * i / n) * r, cz + math.sin(a0 + (math.pi - 2 * a0) * i / n) * r) for i in range(n + 1)]


def pickup():
    """Bán tải cabin kép 5,3 x 1,86 x 1,8 m (chưa kể đèn ưu tiên), chiều dài cơ sở 3,1 m."""
    o = Solid()
    hw, r = 0.93, 0.39
    front, rear = -1.70, 1.40
    lower = [(-2.6, 0.45), *arch(front, 0.45, r, 0.42), *arch(rear, 0.45, r, 0.42), (2.58, 0.5), (2.6, 0.86), (0.82, 0.86), (0.8, 1.1), (-1.1, 1.12), (-1.3, 1.08), (-2.35, 0.98), (-2.6, 0.86)]
    side = lambda s: lambda z, e=0.0: s * (hw - 0.07 * (z - 0.42) + e)
    o.prism(BODY, lower, side(-1), side(1))
    # Cabin thu vào phía trên, kính là các tấm ốp lên mặt cabin.
    cab = lambda k: lambda z: k * (0.87 - (z - 1.05) * 0.2)
    o.prism(BODY, [(-1.12, 1.08), (-0.42, 1.70), (-0.2, 1.78), (0.5, 1.77), (0.62, 1.70), (0.79, 1.08)], cab(-1), cab(1))
    for s in (-1, 1):
        lo, hi = cab(s), lambda z, s=s: cab(s)(z) + s * 0.012
        for poly in ([(-0.88, 1.16), (-0.36, 1.63), (-0.16, 1.67), (-0.16, 1.16)], [(-0.07, 1.16), (-0.07, 1.67), (0.44, 1.66), (0.53, 1.6), (0.64, 1.16)]):
            o.prism(GLASS, poly, lo, hi)
        x = s * (hw - 0.045)
        skin = lambda part, y0, y1, z0, z1, e, s=s: o.prism(part, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], lambda z: side(s)(z, -0.02), lambda z: side(s)(z, e))
        for y in (-0.97, -0.115, 0.70):
            skin(DARK, y - 0.007, y + 0.007, 0.5, 1.06, 0.004)
        for y in (-0.3, 0.52):
            o.b(DARK, *sorted((x, x + s * 0.045)), y - 0.09, y + 0.09, 0.93, 0.96, 0.006)
        skin(ACCENT, -1.18, 0.88, 0.66, 0.8, 0.008)
        skin(ACCENT, 1.92, 2.55, 0.66, 0.8, 0.008)
        o.b(DARK, *sorted((s * 0.8, s * 0.96)), -1.12, 0.82, 0.36, 0.41, 0.01)
        for y in (front, rear):
            o.wheel(s * 0.79, y, r, 0.25)
            pts, big = arch(y, 0.45, r, 0.42), arch(y, 0.5, r, 0.42)
            o.prism(DARK, pts + big[::-1], *sorted((s * (hw - 0.08), s * (hw + 0.025))))
        # Gương, đèn, thành thùng.
        o.b(DARK, *sorted((s * 0.84, s * 1.04)), -0.88, -0.78, 1.14, 1.3, 0.02)
        o.b(LAMP, *sorted((s * 0.56, s * 0.875)), -2.63, -2.4, 0.76, 0.88, 0.015)
        o.b(BEACON, *sorted((s * 0.79, s * 0.9)), 2.52, 2.625, 0.86, 1.08, 0.01)
        o.b(BODY, *sorted((s * 0.8, s * 0.885)), 0.8, 2.6, 0.82, 1.12, 0.012)
    o.b(BODY, -0.8, 0.8, 2.52, 2.6, 0.82, 1.12, 0.012)
    o.b(DARK, -0.2, 0.2, 2.58, 2.615, 0.98, 1.03)
    glass = lambda a, b, w0, w1: [P(sx * w, y + dy, z + dz) for (y, z), w in ((a, w0), (b, w1)) for dy, dz in ((0, 0), (-0.012 if a[0] < 0 else 0.014, 0.012)) for sx in (-1, 1)]
    o.hexa(glass((-1.05, 1.142), (-0.47, 1.656), 0.8, 0.7), GLASS)
    o.hexa(glass((0.765, 1.16), (0.645, 1.61), 0.76, 0.68), GLASS)
    o.b(DARK, -0.54, 0.54, -2.635, -2.5, 0.66, 0.88, 0.012)
    for z in (0.72, 0.77, 0.82):
        o.b(STEEL, -0.52, 0.52, -2.645, -2.6, z - 0.008, z + 0.008)
    o.b(DARK, -0.9, 0.9, -2.68, -2.42, 0.42, 0.62, 0.03)
    o.b(DARK, -0.88, 0.88, 2.45, 2.68, 0.45, 0.6, 0.03)
    o.prism(ACCENT, [(-2.25, 0.96), (-1.4, 1.04), (-1.4, 1.078), (-2.25, 0.998)], -0.42, 0.42)
    # Lòng hốc bánh, gầm, trục.
    for y in (front, rear):
        o.prism(DARK, arch(y, 0.43, r, 0.42) + arch(y, 0.453, r, 0.42)[::-1], -0.905, 0.905)
    o.b(DARK, -0.6, 0.6, -2.4, 2.45, 0.32, 0.5)
    for y in (front, rear):
        o.tube(DARK, P(-0.7, y, r), P(0.7, y, r), 0.05, n=6)
    # Đèn ưu tiên, khung thép sau cabin, đồ cứu hộ trong thùng.
    o.b(DARK, -0.55, 0.55, 0.0, 0.26, 1.775, 1.82)
    o.b(BEACON, -0.55, -0.12, 0.02, 0.24, 1.82, 1.92, 0.02)
    o.b(BEACON, 0.12, 0.55, 0.02, 0.24, 1.82, 1.92, 0.02)
    o.b(LAMP, -0.12, 0.12, 0.03, 0.23, 1.82, 1.9, 0.01)
    for s in (-1, 1):
        o.tube(BAR, P(s * 0.74, 0.95, 0.85), P(s * 0.66, 0.95, 1.72), 0.032, n=8)
        o.tube(BAR, P(s * 0.74, 1.6, 1.1), P(s * 0.66, 0.95, 1.6), 0.026, n=6)
    o.tube(BAR, P(-0.68, 0.95, 1.72), P(0.68, 0.95, 1.72), 0.032, n=8)
    o.b(VEST, -0.68, -0.05, 1.1, 1.75, 0.84, 1.2, 0.04)
    o.b(STEEL, 0.08, 0.7, 1.05, 1.6, 0.84, 1.16, 0.02)
    o.tube(CANVAS, P(-0.65, 2.1, 0.99), P(0.65, 2.1, 0.99), 0.15, n=10)
    o.tube(BODY, P(0.4, 1.8, 0.84), P(0.4, 1.8, 0.98), 0.17, n=10)
    return o


def truck():
    """Xe tải nhẹ 7,3 x 2,3 x 3,05 m, thùng mui bạt."""
    o = Solid()
    r, front, rear = 0.46, -2.5, 1.75
    o.prism(BODY, [(-3.6, 0.55), *arch(front, 0.56, r, 0.55), (-1.72, 0.55), (-1.72, 2.3), (-1.85, 2.42), (-3.12, 2.42), (-3.3, 2.32), (-3.63, 1.4)], lambda z: -1.07 + max(z - 1.4, 0) * 0.07, lambda z: 1.07 - max(z - 1.4, 0) * 0.07)
    side = lambda s, e: lambda z: s * (1.07 - max(z - 1.4, 0) * 0.07 + e)
    wind = lambda t, e, w: [P(sx * w, -3.63 + 0.33 * t - e, 1.4 + 0.92 * t) for sx in (-1, 1)]
    o.hexa(wind(0.08, -0.01, 0.97) + wind(0.08, 0.014, 0.97) + wind(0.9, -0.01, 0.92) + wind(0.9, 0.014, 0.92), GLASS)
    for s in (-1, 1):
        o.prism(GLASS, [(-3.28, 1.45), (-3.02, 2.2), (-2.12, 2.2), (-2.12, 1.45)], side(s, -0.01), side(s, 0.012))
        for y in (-3.38, -2.02):
            o.b(DARK, *sorted((s * 1.04, s * 1.0745)), y - 0.007, y + 0.007, 1.05, 1.4)
        o.b(DARK, *sorted((s * 1.05, s * 1.1)), -2.3, -2.1, 1.28, 1.32, 0.006)
        o.b(ACCENT, *sorted((s * 1.0, s * 1.078)), -3.45, -1.74, 1.08, 1.24)
        # Gương trên tay đỡ, bậc lên xuống, đèn.
        o.tube(BAR, P(s * 1.0, -3.36, 2.0), P(s * 1.26, -3.5, 1.98), 0.014, n=5)
        o.b(DARK, *sorted((s * 1.18, s * 1.34)), -3.54, -3.48, 1.62, 2.02, 0.015)
        o.b(DARK, *sorted((s * 0.85, s * 1.08)), -1.95, -1.74, 0.38, 0.56, 0.015)
        o.b(LAMP, *sorted((s * 0.62, s * 1.0)), -3.66, -3.5, 0.72, 0.9, 0.015)
        o.wheel(s * 0.93, front, r, 0.27)
        o.wheel(s * 0.98, rear, r, 0.24)
        o.wheel(s * 0.7, rear, r, 0.24)
        for y in (front, rear):
            a, c = arch(y, 0.56, r, 0.5), arch(y, 0.6, r, 0.5)
            o.prism(DARK, a + c[::-1], *sorted((s * (0.78 if y < 0 else 0.58), s * 1.1)))
        # Thành thùng, cọc, cản hông, đèn hậu.
        o.b(BODY, *sorted((s * 1.1, s * 1.15)), -1.55, 3.65, 1.18, 1.75)
        for i in range(6):
            y = -1.5 + i * 1.02
            o.b(DARK, *sorted((s * 1.14, s * 1.175)), y - 0.035, y + 0.035, 1.1, 1.78)
        o.b(ACCENT, *sorted((s * 1.14, s * 1.156)), -1.55, 3.65, 1.4, 1.56)
        for z in (0.6, 0.8):
            o.b(BAR, *sorted((s * 1.02, s * 1.06)), -1.4, 1.05, z - 0.03, z + 0.03)
        for y in (-1.2, 0.95):
            o.b(BAR, *sorted((s * 0.98, s * 1.02)), y - 0.03, y + 0.03, 0.57, 1.06)
        o.b(BEACON, *sorted((s * 0.8, s * 1.08)), 3.52, 3.64, 0.61, 0.74, 0.01)
        o.b(DARK, *sorted((s * 0.36, s * 0.44)), -3.3, 3.55, 0.68, 0.9)
    o.prism(DARK, arch(front, 0.54, r, 0.55) + arch(front, 0.563, r, 0.55)[::-1], -1.065, 1.065)
    o.b(DARK, -1.05, 1.05, -3.72, -3.5, 0.45, 0.7, 0.03)
    o.b(DARK, -0.7, 0.7, -3.645, -3.55, 1.02, 1.3, 0.015)
    for z in (1.09, 1.16, 1.23):
        o.b(STEEL, -0.66, 0.66, -3.655, -3.62, z - 0.01, z + 0.01)
    for y in (front, rear):
        o.tube(DARK, P(-0.8, y, r), P(0.8, y, r), 0.08, n=8)
    o.b(DARK, -1.0, 1.0, 3.5, 3.62, 0.5, 0.62, 0.01)
    for s in (-1, 1):
        o.b(DARK, *sorted((s * 0.38, s * 0.44)), 3.45, 3.52, 0.55, 0.72)
    o.tube(STEEL, P(-0.72, -1.2, 0.78), P(-0.72, -0.2, 0.78), 0.24, n=12)
    for i in range(6):
        y = -1.4 + i * 0.95
        o.b(DARK, -1.05, 1.05, y - 0.04, y + 0.04, 0.9, 1.07)
    # Sàn, thành trước sau, mui bạt cong có khung.
    o.b(BODY, -1.15, 1.15, -1.55, 3.65, 1.06, 1.18)
    o.b(BODY, -1.1, 1.1, -1.55, -1.5, 1.18, 1.75)
    o.b(BODY, -1.1, 1.1, 3.6, 3.65, 1.18, 1.75)
    o.b(ACCENT, -1.1, 1.1, 3.64, 3.656, 1.4, 1.56)
    bow = lambda e: [(-1.12 - e, 1.7), (-1.12 - e, 2.62), (-0.95 - e * 0.7, 2.85 + e * 0.7), (-0.5, 2.99 + e), (0, 3.03 + e), (0.5, 2.99 + e), (0.95 + e * 0.7, 2.85 + e * 0.7), (1.12 + e, 2.62), (1.12 + e, 1.7)]
    o.along(CANVAS, bow(0.0), -1.52, 3.62)
    for i in range(6):
        y = -1.5 + i * 1.02
        o.along(CANVAS, bow(0.018), y - 0.03, y + 0.03)
    for x in (-0.55, 0.55):
        o.b(BAR, x - 0.02, x + 0.02, 3.6, 3.635, 1.75, 2.8)
    # Đèn ưu tiên trên nóc cabin.
    o.b(DARK, -0.6, 0.6, -2.75, -2.45, 2.41, 2.46)
    for s in (-1, 1):
        o.b(BEACON, *sorted((s * 0.12, s * 0.6)), -2.73, -2.47, 2.46, 2.58, 0.02)
    return o


SPAN = 6.0


def deck():
    """Nhịp bê tông 12 m: bản mặt cầu, bốn dầm chữ I, dầm ngang, lớp nhựa, khe co giãn, ống thoát nước."""
    o = Solid()
    o.along(CONCRETE, [(-4, 0.92), (-3.4, 0.86), (3.4, 0.86), (4, 0.92), (4, 1.10), (-4, 1.10)], -SPAN, SPAN)
    for x in (-2.85, -0.95, 0.95, 2.85):
        half = [(0.24, 0), (0.24, 0.16), (0.10, 0.28), (0.10, 0.66), (0.28, 0.80), (0.28, 0.87)]
        o.along(CONCRETE, [(x + a, z) for a, z in half] + [(x - a, z) for a, z in reversed(half)], -SPAN + 0.02, SPAN - 0.02)
    for y in (-5.6, 0, 5.6):
        for x in (-1.9, 0, 1.9):
            o.b(CONCRETE, x - 0.86, x + 0.86, y - 0.1, y + 0.1, 0.2, 0.87)
    o.b(ASPHALT, -3.6, 3.6, -SPAN + 0.04, SPAN - 0.04, 1.09, 1.15)
    for y0, y1 in ((-SPAN, -SPAN + 0.04), (SPAN - 0.04, SPAN)):
        o.b(RUBBER, -3.6, 3.6, y0, y1, 1.09, 1.145)
    for s in (-1, 1):
        for y in (-3, 3):
            o.tube(MOLD, P(s * 3.72, y, 0.6), P(s * 3.72, y, 0.93), 0.06, n=8)
    return o


def rail():
    """Lan can một bên: gờ bê tông, cột bê tông cách 2 m, hai tay vịn ống thép chạy suốt để nối liền giữa các nhịp."""
    o = Solid()
    o.along(CONCRETE, [(-0.2, 0), (0.2, 0), (0.2, 0.22), (0.17, 0.27), (-0.17, 0.27), (-0.2, 0.22)], -SPAN, SPAN)
    for i in range(6):
        y = -5 + i * 2
        o.b(CONCRETE, -0.1, 0.1, y - 0.11, y + 0.11, 0.26, 1.05, 0.02)
        o.b(CONCRETE, -0.12, 0.12, y - 0.13, y + 0.13, 1.05, 1.1, 0.015)
    for z in (0.58, 0.88):
        o.tube(STEEL, P(0, -SPAN, z), P(0, SPAN, z), 0.045, n=8)
    return o


def pier():
    """Trụ hai cột tròn: bệ, cột, xà mũ vát hai đầu, đá kê gối. Mặt gối ở z = 7,0."""
    o = Solid()
    o.b(CONCRETE, -3.2, 3.2, -1.0, 1.0, 0, 0.7, 0.04)
    for s in (-1, 1):
        o.tube(CONCRETE, P(s * 2.0, 0, 0.65), P(s * 2.0, 0, 6.1), 0.45, n=20)
    o.prism(CONCRETE, [(-0.6, 6.0), (0.6, 6.0), (0.6, 6.88), (-0.6, 6.88)], lambda z: -2.9 - min((z - 6.0) * 2, 0.9), lambda z: 2.9 + min((z - 6.0) * 2, 0.9))
    for x in (-2.85, -0.95, 0.95, 2.85):
        for y in (-0.3, 0.3):
            o.b(CONCRETE, x - 0.26, x + 0.26, y - 0.2, y + 0.2, 6.87, 6.95)
            o.b(RUBBER, x - 0.19, x + 0.19, y - 0.14, y + 0.14, 6.95, 7.0)
    return o


def abutment():
    """Mố cầu: tường thân, bệ gối, tường đỉnh, hai tường cánh dốc xuống phía đường, nền đường giữa hai cánh."""
    o = Solid()
    o.b(CONCRETE, -4.3, 4.3, -0.6, 1.4, 0, 0.6, 0.03)
    o.b(CONCRETE, -4.0, 4.0, -0.1, 1.0, 0.55, 2.88)
    o.b(CONCRETE, -4.0, 4.0, 0.62, 1.0, 2.8, 4.09)
    for x in (-2.85, -0.95, 0.95, 2.85):
        o.b(CONCRETE, x - 0.26, x + 0.26, 0.02, 0.5, 2.87, 2.95)
        o.b(RUBBER, x - 0.19, x + 0.19, 0.1, 0.42, 2.95, 3.0)
    for s in (-1, 1):
        x = sorted((s * 3.7, s * 4.0))
        o.prism(CONCRETE, [(0.98, 0.55), (2.2, 0.55), (5.0, 2.9), (5.0, 4.1), (0.98, 4.1)], *x)
        o.b(CONCRETE, *sorted((s * 3.6, s * 4.0)), 0.62, 5.0, 4.09, 4.37, 0.02)
        for i in range(3):
            y = 1.0 + i * 1.85
            o.b(CONCRETE, *sorted((s * 3.7, s * 3.9)), y - 0.11, y + 0.11, 4.36, 5.15, 0.02)
        for z in (4.68, 4.98):
            o.tube(STEEL, P(s * 3.8, 0.62, z), P(s * 3.8, 5.0, z), 0.045, n=8)
    o.b(ASPHALT, -3.6, 3.6, 0.62, 5.0, 4.0, 4.15)
    return o


def pole():
    """Cột điện hạ thế bê tông ly tâm, giá bốn sứ, hộp công tơ, cần đèn đường."""
    o = Solid()
    o.tube(CONCRETE, P(0, 0, 0), P(0, 0, 7.1), 0.127, 0.08, n=16)
    o.b(CONCRETE, -0.3, 0.3, -0.3, 0.3, 0, 0.08, 0.015)
    # Giá chữ U đỡ sứ ở phía +x.
    top, low = WIRE_Z[0] + 0.12, WIRE_Z[-1] - 0.12
    o.b(STEEL, 0.07, 0.1, -0.03, 0.03, low, top)
    for z in WIRE_Z:
        for dz in (-0.075, 0.075):
            o.b(STEEL, 0.09, 0.27, -0.02, 0.02, z + dz - 0.005, z + dz + 0.005)
        n = 10
        prof = [(0, -0.055), (0.045, -0.055), (0.045, -0.02), (0.028, 0), (0.045, 0.02), (0.045, 0.055), (0, 0.055)]
        o.lathe(CERAMIC, [[P(0.24 + math.cos(i / n * math.tau) * r, math.sin(i / n * math.tau) * r, z + q) for i in range(n)] for r, q in prof], n)
    for z in (low + 0.06, top - 0.06):
        o.tube(STEEL, P(0, 0, z - 0.02), P(0, 0, z + 0.02), 0.1, n=16)
    # Hai hộp công tơ treo mặt trước, ống luồn cáp.
    for x in (-0.17, 0.17):
        o.b(MOLD, x - 0.15, x + 0.15, -0.36, -0.14, 2.3, 2.85, 0.015)
        o.b(GLASS, x - 0.09, x + 0.09, -0.367, -0.35, 2.52, 2.74)
    for z in (2.4, 2.75):
        o.b(STEEL, -0.3, 0.3, -0.15, -0.09, z - 0.02, z + 0.02)
    o.tube(DARK, P(0.0, -0.13, 2.84), P(0.06, -0.1, 6.0), 0.022, n=6)
    o.tube(STEEL, P(0, -0.06, 5.55), P(0, -1.35, 6.05), 0.028, n=8)
    o.hexa([P(sx * w, y, z + dz) for dz, k in ((-0.05, 1), (0.03, 0.6)) for y, z in ((-1.75, 6.12), (-1.25, 6.03)) for sx in (-1, 1) for w in (0.11 * k,)], MOLD, 0.01)
    o.b(LAMP, -0.08, 0.08, -1.68, -1.36, 6.015, 6.045)
    return o


def pack(o):
    # Blender không giữ thứ tự mặt giữa các lần chạy, nên xếp lại để cùng mã thì ra cùng tệp.
    rows = [[(*(round(c * 1000) for c in co), *(round(c * 32767) for c in n), part, 0) for co, n in row] for row, part in o.tri]
    rows = sorted(min(r[k:] + r[:k] for k in range(3)) for r in rows)
    seen, idx = {}, []
    for r in rows:
        idx += [seen.setdefault(k, len(seen)) for k in r]
    # Tam giác mất diện tích khi làm tròn về mm thì bỏ.
    keys, tri = list(seen), []
    for i in range(0, len(idx), 3):
        a, b, c = (Vector(keys[j][:3]) for j in idx[i : i + 3])
        if (b - a).cross(c - a).length > 0.5:
            tri += idx[i : i + 3]
    assert len(seen) < 65536, len(seen)
    raw = struct.pack("<II", len(seen), len(tri)) + b"".join(struct.pack("<8h", *v) for v in seen) + struct.pack(f"<{len(tri)}H", *tri)
    print(f"MAU dinh {len(seen)} tam giac {len(tri) // 3} byte {len(raw)}")
    return raw + b"\0" * (-len(raw) % 4)


def mesh(parts):
    """Gộp các mẫu đã dời chỗ thành danh sách đỉnh, mặt, vật liệu cho ảnh xem trước."""
    v, f, m = [], [], []
    for o, at in parts:
        for row, part in o.tri:
            f.append((len(v), len(v) + 1, len(v) + 2))
            v += [co + Vector(at) for co, _ in row]
            m.append(part)
    return v, f, m


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    models = {"xuong": boat(), "ban-tai": pickup(), "xe-tai": truck(), "nhip": deck(), "lan-can": rail(), "tru": pier(), "mo": abutment(), "cot-dien": pole()}
    os.makedirs(args[0], exist_ok=True)
    names = list(models)
    for file, group in (("cuu-ho.bin", names[:3]), ("cau.bin", names[3:])):
        with open(os.path.join(args[0], file), "wb") as out:
            for n in group:
                out.write(pack(models[n]))
    if len(args) < 2:
        return
    shots = {n: [(o, (0, 0, 0))] for n, o in models.items()}
    # Ghép thử: mố, hai nhịp, trụ ở giữa. Mặt gối trụ và mố cùng cao độ 3,0 nên trụ hạ 4 m.
    d, r, a = models["nhip"], models["lan-can"], models["mo"]
    shots["ghep-cau"] = [(d, (0, y, 3)) for y in (-5.4, -17.4)] + [(r, (s * 3.8, y, 4.1)) for s in (-1, 1) for y in (-5.4, -17.4)] + [(models["tru"], (0, -11.4, -4)), (a, (0, 0, 0))]
    for name, parts in shots.items():
        if len(args) < 3 or args[2] in name:
            preview(*mesh(parts), PAINT, os.path.join(args[1], name), red_back=True, ground=0.25 if name == "xuong" else 0.0)


if __name__ == "__main__":
    main()

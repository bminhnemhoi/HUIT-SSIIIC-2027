"""Bộ khối dựng danh thắng: hộp, cột, vòm, mái cong, tháp Chăm, cáp cầu; ghi tệp .bin và ảnh xem trước.

Khuôn tệp web/public/geo3d/danh-thang/<id>.bin (little-endian), mở rộng từ cuu-ho.bin vì tọa độ mm trong i16 chỉ tới 32 m:
  đúng HAI mẫu nối nhau: mẫu 0 bản gần, mẫu 1 bản xa (dưới 1.500 tam giác). Mỗi mẫu:
  [số đỉnh u32, số chỉ số u32, bước tọa độ f32 (m), 0 u32, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte]
  Mỗi đỉnh: x, y, z (nhân bước ra mét), pháp tuyến nx, ny, nz (chia 32767), mã vật liệu, màu sRGB RGB565 (đọc như u16).
Trục: mét, Z lên, đáy ở z = 0, mặt trước là -Y, mặt ngoài ngược chiều kim đồng hồ. Gốc là tâm nền ở (lon, lat).
Đặt lên bản đồ với `goc` = hướng la bàn (độ, thuận kim đồng hồ từ bắc) mà mặt trước -Y nhìn ra, g = radian(goc):
  đông = -x*cos(g) - y*sin(g);  bắc = x*sin(g) - y*cos(g)
Mã vật liệu: 0 vôi vữa, 1 ngói, 2 đá, 3 gỗ, 4 kim loại, 5 kính, 6 cây cỏ, 7 gạch, 8 vải, 9 bê tông, 10 mạ vàng, 11 mặt đường, 12 gốm men.
"""

import math
import os
import struct
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from blender_cuu_ho_cau_3d import P, Solid

VOI, NGOI, DA, GO, KIM, KINH, CAY, GACH, VAI, BT, VANG, DUONG, GOM = range(13)


def mau(ma, hexa):
    return (ma, tuple(int(hexa[i : i + 2], 16) / 255 for i in (0, 2, 4)))


class Khoi(Solid):
    """`xa` = True là đang dựng bản xa: các khối tự giảm số cạnh và bỏ chi tiết nhỏ."""

    def __init__(self, xa=False):
        super().__init__()
        self.xa = xa
        self.nhe = False  # bản xa có rất nhiều mái: bỏ bờ mái, mái chỉ một đoạn dốc

    def mat_ho(self, c, m):
        """Một tam giác lẻ của mặt hở (địa hình); mặt ngoài ngược chiều kim đồng hồ."""
        n = (c[1] - c[0]).cross(c[2] - c[0])
        if n.length > 1e-9:
            self.tri.append(([(Vector(q), n.normalized()) for q in c], m))

    def n(self, gan, xa):
        return xa if self.xa else gan

    def gop(self, o, x=0.0, y=0.0, z=0.0, xoay=0.0, co=1.0):
        """Chép khối `o` vào đây; `xoay` tính bằng độ, ngược kim đồng hồ."""
        m, d = Matrix.Rotation(math.radians(xoay), 3, "Z"), Vector((x, y, z))
        self.tri += [([(m @ c * co + d, m @ n) for c, n in row], p) for row, p in o.tri]
        return self

    def hop(self, m, x0, x1, y0, y1, z0, z1, vat=0.0):
        self.b(m, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, 0 if self.xa else vat)

    def khoi(self, m, cx, cy, tang):
        """Chồng các hình chữ nhật (nửa x, nửa y, z) thành khối liền."""
        rows = [
            [P(cx + sx * a, cy + sy * b, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for a, b, z in tang
        ]
        self.vong(m, rows)

    def vong(self, m, rows):
        """Nối các vòng điểm cùng số đỉnh thành khối kín."""
        n = len(rows[0])
        f = [
            (k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
            for k in range(len(rows) - 1)
            for i in range(n)
        ]
        f += [tuple(range(n)), tuple(range((len(rows) - 1) * n, len(rows) * n))]
        self.add([p for r in rows for p in r], f, m)

    def tron(self, m, x, y, prof, n=16, lech=0.0):
        """Khối tròn xoay đứng; `prof` là danh sách (bán kính, z). `n` = 4, 6, 8 thì ra khối đa giác."""
        n = max(4, n if not self.xa else min(n, 8))
        self.vong(
            m,
            [
                [
                    P(
                        x + math.cos(lech + i / n * math.tau) * max(r, 0.002),
                        y + math.sin(lech + i / n * math.tau) * max(r, 0.002),
                        z,
                    )
                    for i in range(n)
                ]
                for r, z in prof
            ],
        )

    def cot(self, m, x, y, r, z0, z1, n=10, r1=None):
        self.tron(
            m, x, y, [(r, z0), (r if r1 is None else r1, z1)], self.n(n, 4), math.pi / 4 if self.xa else 0
        )

    def ong(self, m, a, b, r, r1=None, n=8):
        self.tube(m, P(*a), P(*b), r, r1, n=self.n(n, 4))

    def san(self, m, pts, z0, z1):
        """Đa giác nhìn từ trên (ngược kim đồng hồ), kéo từ z0 tới z1."""
        self.phang(m, pts, lambda u, v, d: P(u, v, z0 if d == 0 else z1), 0, 1)

    def phang(self, m, poly, at, d0, d1):
        """Đa giác (u, v), có thể lõm, kéo dày từ d0 tới d1; `at(u, v, d)` trả về điểm."""
        n = len(poly)
        cap = tessellate_polygon([[Vector((u, v, 0)) for u, v in poly]])
        self.add(
            [at(u, v, d) for d in (d0, d1) for u, v in poly],
            [tuple(t) for t in cap]
            + [tuple(n + i for i in t) for t in cap]
            + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
            m,
        )

    def mat(self, x, y, huong):
        """Hệ trục của một mặt đứng: gốc (x, y), nhìn ra `huong` độ (0 là -Y, 90 là +X). Trả về at(u, z, d) với d nhô ra ngoài."""
        a = math.radians(huong)
        nx, ny = math.sin(a), -math.cos(a)
        return lambda u, z, d: P(x - ny * u + nx * d, y + nx * u + ny * d, z)

    def tam(self, m, f, u, z0, w, h, d0=-0.05, d1=0.05, vom=0.0, n=10):
        """Tấm đứng rộng w cao h trên mặt `f`; `vom` là chiều cao phần vòm trong h (bằng w/2 là vòm tròn, lớn hơn là vòm nhọn)."""
        r = w / 2
        poly = [(u - r, z0), (u + r, z0)]
        if vom > 0:
            k = self.n(n, 4)
            for i in range(k + 1):
                t = i / k
                if vom <= r * 1.01:
                    a = math.pi * t
                    poly.append((u + r * math.cos(a), z0 + h - vom + vom * math.sin(a)))
                else:  # vòm nhọn
                    s = 1 - 2 * t
                    poly.append((u + r * s, z0 + h - vom + vom * (1 - abs(s) ** 1.8)))
        else:
            poly += [(u + r, z0 + h), (u - r, z0 + h)]
        self.phang(m, poly, f, d0, d1)

    def cua(self, f, u, z0, w, h, kinh, vien=None, vom=0.0, day=0.12, nep=0.18):
        """Cửa: tấm viền nhô ra và ruột tối; bản xa chỉ còn ruột."""
        if vien and not self.xa:
            chan = nep * 0.5 if z0 > 0.1 else 0
            self.tam(
                vien,
                f,
                u,
                z0 - chan,
                w + 2 * nep,
                h + nep + chan,
                -0.05,
                day,
                vom * (1 + 2 * nep / w) if vom else 0,
            )
            self.tam(kinh, f, u, z0, w, h, day - 0.02, day + 0.03, vom)
        else:
            self.tam(kinh, f, u, z0, w, h, -0.05, 0.08, vom, 6)

    def day_cua(self, f, us, z0, w, h, kinh, vien=None, vom=0.0, **k):
        for u in us:
            self.cua(f, u, z0, w, h, kinh, vien, vom, **k)

    def lan_can(self, m, a, b, z, cao=0.9, buoc=1.6, day=0.12):
        """Lan can thẳng giữa hai điểm (x, y)."""
        L = math.dist(a, b)
        k = max(1, round(L / buoc))
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        q = (-d[1] * day / 2, d[0] * day / 2)
        for z0, z1 in ((z + cao - 0.14, z + cao),) if not self.xa else ((z, z + cao),):
            self.add(
                [P(p[0] + s * q[0], p[1] + s * q[1], zz) for zz in (z0, z1) for s in (-1, 1) for p in (a, b)],
                [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                m,
            )
        if not self.xa:
            for i in range(k + 1):
                x, y = a[0] + d[0] * L * i / k, a[1] + d[1] * L * i / k
                self.b(m, x - day * 0.7, x + day * 0.7, y - day * 0.7, y + day * 0.7, z, z + cao + 0.08)

    def bac(self, m, x0, x1, y_trong, y_ngoai, z, bac=None):
        """Bậc thềm phía -Y: từ (y_trong, z) xuống (y_ngoai, 0)."""
        k = self.n(bac or max(2, round(z / 0.17)), 3)
        poly = [(y_trong, 0.0), (y_trong, z)]
        for i in range(k):
            zz = z * (1 - i / k)
            y0, y1 = (y_trong + (y_ngoai - y_trong) * j / k for j in (i, i + 1))
            poly += ([] if i == 0 else [(y0, zz)]) + [(y1, zz)]
        poly += [(y_ngoai, 0.0)]
        self.prism(m, poly, x0, x1)

    def mai(
        self,
        m,
        cx,
        cy,
        a,
        b,
        ze,
        a2,
        b2,
        z2,
        cong=0.0,
        vong=1.25,
        day=0.18,
        song=0.0,
        bo=None,
        bo_r=0.16,
        dua=None,
        nu=None,
        nv=None,
    ):
        """Mái bốn dốc lõm nhẹ, góc vểnh `cong` mét, từ diềm (nửa a, nửa b, cao ze) lên (a2, b2, z2); b2 = 0 là nóc.

        `song`: bước sóng ngói (m), 0 là phẳng. `bo`: vật liệu bờ nóc và bờ chảy. `dua`: (nửa a, nửa b) của tường dưới mái.
        """
        nv = nv or self.n(5, 1 if self.nhe else 2)
        bo = None if self.xa and self.nhe else bo
        nu = nu or self.n(8, 2)
        k = [max(2, round(2 * q / song / 2) * 2) if song and not self.xa else nu for q in (a, b)]
        goc = ((-1, -1), (1, -1), (1, 1), (-1, 1))

        def ring(v, off, song_ngoi):
            out = []
            aa, bb = a + (a2 - a) * v, b + (b2 - b) * v
            for i in range(4):
                p, q = goc[i], goc[(i + 1) % 4]
                c = k[i % 2]
                for j in range(c):
                    t = j / c
                    s = abs(2 * t - 1)
                    x, y = (p[0] + (q[0] - p[0]) * t) * aa, (p[1] + (q[1] - p[1]) * t) * bb
                    z = ze + (z2 - ze) * v**vong + cong * s**5 * (1 - v) ** 2
                    # Diềm hơi cong ra ngoài ở góc.
                    g = 1 + (cong * 0.25 / max(a, b)) * s**5 * (1 - v) ** 2
                    if song_ngoi and song and j % 2 and v < 1:
                        z += min(song * 0.32, 0.12)
                    out.append(P(cx + x * g, cy + y * g, z + off))
            return out

        top = [ring(i / nv, 0, True) for i in range(nv + 1)]
        w = dua or (a * 0.8, b * 0.8)
        va = min(0.9, max(0.02, 1 - (w[0] - a2) / max(a - a2, 1e-6))) if a > a2 else 0.3
        vb = min(0.9, max(0.02, 1 - (w[1] - b2) / max(b - b2, 1e-6))) if b > b2 else 0.3
        v = min(va, vb)
        low = [ring(0, -day, False), [(*p[:6], p[6] - day - 0.05) for p in ring(v, 0, False)]]
        rows = [low[1], low[0], *top]
        n = len(rows[0])
        f = [
            (r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i)
            for r in range(len(rows) - 1)
            for i in range(n)
        ]
        verts = [p for r in rows for p in r]
        # Nắp dưới và nắp trên là quạt quanh điểm giữa.
        for r, zc in ((0, rows[0]), (len(rows) - 1, rows[-1])):
            if r and b2 < 0.01:
                continue
            zm = sum(p[6] for p in zc) / n
            verts.append(P(cx, cy, zm))
            f += [(r * n + i, r * n + (i + 1) % n, len(verts) - 1) for i in range(n)]
        self.add(verts, f, m)
        if bo:
            self.bo_noc(bo, cx, cy, a, b, ze, a2, b2, z2, cong, vong, bo_r)

    def bo_noc(self, m, cx, cy, a, b, ze, a2, b2, z2, cong, vong, r):
        """Bờ nóc và bốn bờ chảy của mai()."""
        k = self.n(6, 2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts = []
                for i in range(k + 1):
                    v = i / k
                    g = 1 + (cong * 0.25 / max(a, b)) * (1 - v) ** 2
                    pts.append(
                        (
                            cx + sx * (a + (a2 - a) * v) * g,
                            cy + sy * (b + (b2 - b) * v) * g,
                            ze + (z2 - ze) * v**vong + cong * (1 - v) ** 2 + r * 0.6,
                        )
                    )
                if cong and not self.xa:  # đầu đao cuộn lên
                    p = pts[0]
                    pts.insert(0, (p[0] + sx * r * 2.2, p[1] + sy * r * 2.2, p[2] + r * 4))
                for p, q in zip(pts, pts[1:]):
                    self.ong(m, p, q, r, n=5)
        if b2 < 0.01:
            self.hop(m, cx - a2 - r, cx + a2 + r, cy - r, cy + r, z2 - r * 0.5, z2 + r * 3)
            if not self.xa:
                for s in (-1, 1):
                    self.phang(
                        m,
                        [(0, 0), (r * 5, 0), (r * 2.4, r * 4), (r * 3.4, r * 8), (0, r * 5)],
                        lambda u, w, d, s=s: P(cx + s * (a2 - r * 3 + u), cy + d, z2 + r * 2 + w),
                        -r * 0.9,
                        r * 0.9,
                    )
        else:
            for s in (-1, 1):
                self.hop(m, cx - a2, cx + a2, cy + s * b2 - r, cy + s * b2 + r, z2, z2 + r * 2)
                self.hop(m, cx + s * a2 - r, cx + s * a2 + r, cy - b2, cy + b2, z2, z2 + r * 2)

    def mai_hoi(self, m, cx, cy, a, b, ze, z2, day=0.16, dua=0.4, hoi=None, bo=None, song=0.0):
        """Mái hai dốc, nóc theo x; `hoi` là vật liệu tường đầu hồi, `dua` là phần mái nhô ra khỏi hồi."""
        if hoi:
            self.prism(
                hoi, [(cy - b + 0.3, ze), (cy + b - 0.3, ze), (cy, z2 - 0.1)], cx - a + dua, cx + a - dua
            )
        k = max(1, round(2 * a / song)) if song and not self.xa else 1
        for s in (-1, 1):
            if k == 1:
                self.add(
                    [
                        P(cx + x, y, z + t)
                        for t in (-day, 0)
                        for y, z in ((cy + s * b, ze), (cy, z2))
                        for x in (-a, a)
                    ],
                    [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                    m,
                )
                continue
            poly = [(-a, -day), (a, -day)] + [
                (a - 2 * a * i / (2 * k), 0.09 if i % 2 else 0) for i in range(2 * k + 1)
            ]
            self.phang(
                m, poly, lambda u, t, d, s=s: P(cx + u, cy + s * b * (1 - d), ze + (z2 - ze) * d + t), 0, 1
            )
        if bo:
            self.hop(bo, cx - a - 0.05, cx + a + 0.05, cy - 0.16, cy + 0.16, z2 - 0.05, z2 + 0.32)

    def co_(self, x, y, z, w, h, cot_r=0.06, cao=None, vang=True):
        """Cột cờ và cờ đỏ sao vàng bay theo +X."""
        do, sao = mau(VAI, "D0202A"), mau(VAI, "FFD93B")
        self.ong(mau(KIM, "C9CCCF"), (x, y, z), (x, y, z + (cao or h * 2)), cot_r, cot_r * 0.6)
        top = z + (cao or h * 2) - h * 0.03
        k = self.n(8, 2)
        wave = lambda t: math.sin(t * math.tau * 1.1) * w * 0.05 * t
        for i in range(k):
            t0, t1 = i / k, (i + 1) / k
            self.add(
                [
                    P(x + w * t, y + wave(t) + d, zz)
                    for zz in (top - h, top)
                    for d in (-0.02, 0.02)
                    for t in (t0, t1)
                ],
                [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)],
                do,
            )
        r = h * 0.3
        star = [
            (
                math.cos(math.pi / 2 + i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.382),
                math.sin(math.pi / 2 + i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.382),
            )
            for i in range(10)
        ]
        off = w * 0.06
        self.phang(
            sao, star, lambda u, v, d: P(x + w / 2 + u, y + wave(0.5 + u / w) + d, top - h / 2 + v), -off, off
        )


def goi(o, buoc):
    """Đóng gói một mẫu; xếp lại mặt để cùng mã thì ra cùng tệp."""
    r5 = lambda c: (round(c[0] * 31) << 11) | (round(c[1] * 63) << 5) | round(c[2] * 31)
    i16 = lambda u: u - 65536 if u > 32767 else u
    rows = [
        [
            (*(round(c / buoc) for c in co), *(round(c * 32767) for c in n), p[0], i16(r5(p[1])))
            for co, n in row
        ]
        for row, p in o.tri
    ]
    rows = sorted(min(r[k:] + r[:k] for k in range(3)) for r in rows)
    seen, tri = {}, []
    for r in rows:
        a, b, c = (Vector(q[:3]) for q in r)
        g = (b - a).cross(c - a)
        # Bỏ tam giác mất diện tích hoặc lật mặt khi làm tròn.
        if g.length < 0.5 or any(g.dot(Vector(q[3:6])) <= 0 for q in r):
            continue
        tri += [seen.setdefault(q, len(seen)) for q in r]
    assert len(seen) < 65536, f"{len(seen)} đỉnh"
    raw = (
        struct.pack("<IIfI", len(seen), len(tri), buoc, 0)
        + b"".join(struct.pack("<8h", *v) for v in seen)
        + struct.pack(f"<{len(tri)}H", *tri)
    )
    return raw + b"\0" * (-len(raw) % 4), len(tri) // 3


def ha_day(o):
    """Đưa đáy về đúng 0 và trả về phần đã dời."""
    z = min(c.z for row, _ in o.tri for c, _ in row)
    if abs(z) > 1e-6:
        for row, _ in o.tri:
            for c, _ in row:
                c.z -= z
    return z


def ghi(path, gan, xa):
    """Ghi hai mẫu, trả về số tam giác của từng mẫu."""
    big = max(abs(q) for o in (gan, xa) for row, _ in o.tri for c, _ in row for q in c)
    buoc = max(0.001, math.ceil(big / 32000 * 1000) / 1000)
    a, na = goi(gan, buoc)
    b, nb = goi(xa, buoc)
    assert na < 25000 and nb < 1500, f"{path}: {na} / {nb} tam giác"
    with open(path + ".tmp", "wb") as f:
        f.write(a + b)
    os.replace(path + ".tmp", path)
    return na, nb


def lin(c):
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c)


def chup(o, path, goc=(("truoc", (0.35, -1, 0.28)), ("flycam", (0.8, -1, 0.85))), dat="6F7A55", nuoc=False):
    """Ảnh xem trước 960x540, mỗi góc một tệp <path>-<tên góc>.png."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    verts, faces, slot, idx = [], [], {}, []
    me = bpy.data.meshes.new("mau")
    for row, p in o.tri:
        faces.append((len(verts), len(verts) + 1, len(verts) + 2))
        verts += [c for c, _ in row]
        if p not in slot:
            slot[p] = len(slot)
            m = bpy.data.materials.new("m")
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*lin(p[1]), 1)
            b.inputs["Roughness"].default_value = {KINH: 0.15, KIM: 0.35, VANG: 0.3, GOM: 0.4}.get(p[0], 0.85)
            b.inputs["Metallic"].default_value = 0.4 if p[0] in (KIM, VANG) else 0
            me.materials.append(m)
        idx.append(slot[p])
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("material_index", idx)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.normals_split_custom_set([n for row, _ in o.tri for _, n in row])
    s.collection.objects.link(bpy.data.objects.new("mau", me))
    size = max(max(abs(q) for q in v) for v in verts)
    bpy.ops.mesh.primitive_plane_add(size=size * 60, location=(0, 0, -0.02 - size * 1e-4))
    g = bpy.data.materials.new("dat")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
        *lin(mau(0, "3E6470" if nuoc else dat)[1]),
        1,
    )
    g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    bpy.context.object.data.materials.append(g)
    sun = bpy.data.objects.new("nang", bpy.data.lights.new("nang", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, 0.01
    sun.rotation_euler = Vector((-0.6, 0.55, -0.75)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(sun)
    s.world = bpy.data.worlds.new("troi")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.6, 0.72, 0.88, 1), 0.55
    cam = bpy.data.objects.new("may", bpy.data.cameras.new("may"))
    cam.data.lens = 45
    cam.data.clip_end, cam.data.clip_start = size * 100, max(0.1, size / 500)
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 24
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x, s.render.resolution_y = 960, 540
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    flat = [c for v in verts for c in v]
    for name, d in goc:
        d = Vector(d)
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        at, _ = cam.camera_fit_coords(dep, flat)
        cam.location = at + d.normalized() * size * 0.12
        s.render.filepath = f"{path}-{name}.png"
        bpy.ops.render.render(write_still=True)

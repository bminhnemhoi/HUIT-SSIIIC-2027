"""Dựng mẫu mặt tiền nhà cao tầng cho màn 3D cả nước: web/public/geo3d/vat-lieu/nha-cao.bin.

blender -b --factory-startup --python data/tools/blender_nha_cao_3d.py -- <thư mục ra> [thư mục ảnh xem trước]

Mỗi mẫu 0-5 là MỘT ô cửa của MỘT tầng: neo x theo bề rộng ô, neo z theo chiều cao tầng, mặt tường ở y = 0, phía ngoài là -y.
Web đặt ô lặp lại đúng nhịp mà hàm facade() trong nation3d/towers-glsl.ts vẽ ở tầm xa, nên hai bản trùng nhau. Đổi số đo ô cửa ở
đây thì phải đổi cả bên đó. Khuôn tệp và mã phần y hệt nha.bin (xem blender_nha_3d.py). Kiểu nhà là minh họa, tự dựng toàn bộ.
  0 ô ban công chung cư 4,2 x 3,3; 1 ô cửa sổ có cục nóng 4,2 x 3,3; 2 ô khách sạn 3,9 x 3,5; 3 ô vách kính 3,0 x 3,8
  4 ô cửa băng ngang 3,6 x 3,7; 5 ô tầng đế 4,2 x 4,6
  6, 7 mái chung cư, mái cao ốc: neo x, y theo dài, rộng tòa nhà; neo z theo chiều cao tum
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_nha_3d import (BAR, CLOTH, DARK, GLASS, MOLD, PLAIN, SHUTTER, SLAB, STEEL, TILE, TONE, WOOD, H, House, pack, preview)

NAMES = ["ban-cong", "cua-so", "khach-san", "vach-kinh", "bang-ngang", "de", "mai-chung-cu", "mai-cao-oc"]


def span(h, f, part, z0, z1, d, inset=0.0):
    """Mảng phẳng chạy hết bề rộng ô; `z0`, `z1` là (neo, lệch)."""
    h.quad(part, f(-H, inset, *z0, d), f(H, -inset, *z0, d), f(H, -inset, *z1, d), f(-H, inset, *z1, d))


def beam(h, f, part, z0, z1, d0, d1, inset=0.0):
    """Thanh ngang hết bề rộng ô, đủ sáu mặt trừ mặt sau."""
    c = [f(a, -2 * a * inset, *z, d) for z in (z0, z1) for d in (d0, d1) for a in (-H, H)]
    h.add(c, [(0, 1, 5, 4), (1, 3, 7, 5), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)], part)


def ban_cong():
    h = House(4.2, 0, 3.3, 0)
    f = h.side("front")
    h.wall("front", (0, 0), (1, 0), [(0, 0, 1.45, (0, 0.1), (0, 2.45), h.pane())], PLAIN, 0.2)
    h.rim(f, (0, 0, 1.45, (0, 0.1), (0, 2.45), None), 0.2, STEEL)
    for u in (-0.72, 0, 0.72):
        h.plate(f, STEEL, 0, u - 0.035, u + 0.035, 0, 0.17, 2.38, 0.12, 0.2)
    beam(h, f, SLAB, (0, -0.15), (0, 0.1), -1.05, 0, 0.12)
    beam(h, f, MOLD, (0, 0.1), (0, 0.42), -1.05, -0.95, 0.12)
    beam(h, f, BAR, (0, 1.02), (0, 1.09), -1.04, -0.97, 0.12)
    for a, s in ((-H, 1), (H, -1)):
        u0, u1 = sorted((s * 0.12, s * 0.2))
        h.plate(f, MOLD, a, u0, u1, 0, 0.1, 0.42, -0.95, 0)
        h.plate(f, BAR, a, u0, u1, 0, 1.02, 1.09, -0.97, 0)
        for d in (-0.75, -0.5, -0.25):
            u = s * 0.16
            h.quad(BAR, f(a, u, 0, 0.42, d - 0.015), f(a, u, 0, 0.42, d + 0.015), f(a, u, 0, 1.02, d + 0.015), f(a, u, 0, 1.02, d - 0.015))
    for i in range(16):
        a = -0.45 + 0.9 * i / 15
        h.quad(BAR, *(f(a, u, 0, z, -1.0) for u, z in ((-0.016, 0.42), (0.016, 0.42), (0.016, 1.02), (-0.016, 1.02))))
    return h


def cua_so():
    h = House(4.2, 0, 3.3, 0)
    f = h.side("front")
    h.wall("front", (0, 0), (1, 0), [(0, -0.35, 0.8, (0, 0.95), (0, 2.4), h.casement(bars=False))], PLAIN, 0.16)
    beam(h, f, MOLD, (0, 0), (0, 0.12), -0.06, 0)
    h.aircon(lambda a, o, z, q, d: f(a, o + 1.12, z, q, d), 0, 0, 0.55)
    return h


def khach_san():
    h = House(3.9, 0, 3.5, 0)
    f = h.side("front")
    hole = (0, 0, 1.3, (0, 0.4), (0, 2.8), h.pane())
    h.wall("front", (0, 0), (1, 0), [hole], PLAIN, 0.22)
    h.rim(f, hole, 0.22, STEEL)
    h.plate(f, STEEL, 0, 0.36, 0.42, 0, 0.47, 2.73, 0.15, 0.22)
    # Khung hộp nhô quanh cửa, lan can kính thấp, gờ tầng, nan đứng ở mép ô.
    for u0, u1, z0, z1 in ((-1.48, -1.3, 0.22, 2.98), (1.3, 1.48, 0.22, 2.98), (-1.3, 1.3, 0.22, 0.4), (-1.3, 1.3, 2.8, 2.98)):
        h.fbox(f, MOLD, 0, u0, u1, 0, z0, z1, -0.24, 0)
    h.plate(f, BAR, 0, -1.3, 1.3, 0, 1.2, 1.25, -0.1, -0.05)
    beam(h, f, MOLD, (0, 0), (0, 0.14), -0.12, 0)
    for a, u0, u1 in ((-H, 0, 0.11), (H, -0.11, 0)):
        h.quad(SHUTTER, f(a, u0, 0, 0.14, -0.3), f(a, u1, 0, 0.14, -0.3), f(a, u1, 1, 0, -0.3), f(a, u0, 1, 0, -0.3))
        u = u1 if a < 0 else u0
        h.quad(SHUTTER, f(a, u, 0, 0.14, -0.3), f(a, u, 0, 0.14, 0), f(a, u, 1, 0, 0), f(a, u, 1, 0, -0.3))
    return h


def vach_kinh():
    h = House(3.0, 0, 3.8, 0)
    f = h.side("front")
    span(h, f, GLASS, (0, 0.8), (1, 0), 0.04)
    span(h, f, CLOTH, (0, 0), (0, 0.8), 0.04)
    beam(h, f, STEEL, (0, 0.76), (0, 0.84), -0.06, 0.04)
    beam(h, f, STEEL, (0, -0.03), (0, 0.05), -0.06, 0.04)
    for a, u0, u1, d in ((-H, 0, 0.05, 0.2), (H, -0.05, 0, 0.2), (0, -0.025, 0.025, 0.09)):
        for p in (((u0, -d), (u1, -d)), ((u0, 0.04), (u0, -d)), ((u1, -d), (u1, 0.04))):
            (x0, d0), (x1, d1) = p
            h.quad(STEEL, f(a, x0, 0, 0, d0), f(a, x1, 0, 0, d1), f(a, x1, 1, 0, d1), f(a, x0, 1, 0, d0))
    return h


def bang_ngang():
    h = House(3.6, 0, 3.7, 0)
    f = h.side("front")
    lo, hi = (0, 0.95), (0, 2.95)
    span(h, f, PLAIN, (0, 0), lo, 0)
    span(h, f, PLAIN, hi, (1, 0), 0)
    span(h, f, GLASS, lo, hi, 0.2)
    for z, part in ((lo, MOLD), (hi, PLAIN)):
        h.quad(part, f(-H, 0, *z, 0), f(H, 0, *z, 0), f(H, 0, *z, 0.2), f(-H, 0, *z, 0.2))
    beam(h, f, STEEL, (0, 0.95), (0, 1.02), 0.12, 0.2)
    for a, u0, u1 in ((-H, 0, 0.06), (H, -0.06, 0), (0, -0.04, 0.04)):
        h.plate(f, STEEL, a, u0, u1, 0, 1.02, 2.95, 0.1, 0.2)
    beam(h, f, MOLD, (0, 2.97), (0, 3.07), -0.6, 0)
    beam(h, f, SHUTTER, (0, 0.05), (0, 0.17), -0.05, 0)
    return h


def de():
    h = House(4.2, 0, 4.6, 0)
    f = h.side("front")
    top = (1, -1.1)
    span(h, f, GLASS, (0, 0.2), top, 0.3)
    beam(h, f, TILE, (0, -0.4), (0, 0.2), 0.0, 0.3)
    for z in (0.2, 2.9):
        beam(h, f, STEEL, (0, z), (0, z + 0.08), 0.2, 0.3)
    for a in (-0.18, 0.18):
        h.quad(STEEL, f(a, -0.035, 0, 0.2, 0.22), f(a, 0.035, 0, 0.2, 0.22), f(a, 0.035, *top, 0.22), f(a, -0.035, *top, 0.22))
    for a, u0, u1, u in ((-H, 0, 0.32, 0.32), (H, -0.32, 0, -0.32)):  # trụ ốp đá
        h.quad(TILE, f(a, u0, 0, -0.4, -0.18), f(a, u1, 0, -0.4, -0.18), f(a, u1, *top, -0.18), f(a, u0, *top, -0.18))
        h.quad(TILE, f(a, u, 0, -0.4, -0.18), f(a, u, 0, -0.4, 0.3), f(a, u, *top, 0.3), f(a, u, *top, -0.18))
    beam(h, f, PLAIN, top, (1, -0.2), -0.2, 0.3)
    beam(h, f, MOLD, (1, -0.2), (1, 0.12), -0.4, 0)
    return h


def tum(h, part):
    h.box(part, (-0.22, -0.2, 0, 0, 0, 0, 0), (0.22, 0.2, 1, 0, 0, 0, -0.18))
    h.box(MOLD, (-0.22, -0.2, 1, 0, -0.2, -0.2, -0.18), (0.22, 0.2, 1, 0, 0.2, 0.2, 0))
    h.box(WOOD, (0, -0.2, 0, 0, -0.5, -0.05, 0), (0, -0.2, 0, 0, 0.5, 0, 2.1))


def mai_chung_cu():
    h = House(36, 18, 4.2, 0)
    tum(h, PLAIN)
    for ax in (-0.36, 0.36):
        h.tank(ax, -0.3, 0, 0)
        for i in (-0.55, 0.55):
            h.box(MOLD, (ax, 0.3, 0, 0, i - 0.42, -0.3, 0.12), (ax, 0.3, 0, 0, i + 0.42, 0.3, 1.0), 0.03)
    for ay in (-0.12, 0.12):
        h.tube(BAR, (-0.45, ay, 0, 0, 0, 0, 0.25), (-0.22, ay, 0, 0, 0, 0, 0.25), 0.07, n=6)
    return h


def mai_cao_oc():
    h = House(32, 30, 4.2, 0)
    tum(h, SHUTTER)
    for ax in (-0.36, 0.36):  # tháp giải nhiệt và máy lạnh
        h.box(MOLD, (ax, 0.3, 0, 0, -0.9, -0.9, 0.2), (ax, 0.3, 0, 0, 0.9, 0.9, 1.7), 0.04)
        h.tube(DARK, (ax, 0.3, 0, 0, 0, 0, 1.7), (ax, 0.3, 0, 0, 0, 0, 1.95), 0.7, n=16)
        for i in range(3):
            h.box(SHUTTER, (ax, -0.3, 0, 0, -0.9, -0.95 + i * 0.68, 0.15), (ax, -0.3, 0, 0, 0.9, -0.4 + i * 0.68, 1.25), 0.03)
    for i in range(7):  # lam che máy trên tum
        h.box(STEEL, (-0.2 + i * 0.066, -0.2, 0, 0, -0.04, -0.12, 0.5), (-0.2 + i * 0.066, -0.2, 1, 0, 0.04, -0.02, -0.3))
    return h


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    models = [ban_cong(), cua_so(), khach_san(), vach_kinh(), bang_ngang(), de(), mai_chung_cu(), mai_cao_oc()]
    path = os.path.join(args[0], "nha-cao.bin")
    with open(path + ".tmp", "wb") as out:
        for i, m in enumerate(models):
            out.write(pack(m, 400 if i < 6 else 2500))
    os.replace(path + ".tmp", path)
    if len(args) < 2:
        return
    os.makedirs(args[1], exist_ok=True)
    for name, m in zip(NAMES, models):
        # Ô cửa xem theo mảng 4 x 3 cho thấy nhịp thật.
        grid = [(i, k) for i in range(4) for k in range(3)] if m.dim[1] == 0 and name != "de" else [(i, 0) for i in range(4)] if name == "de" else [(0, 0)]
        v, f, p = [], [], []
        for i, k in grid:
            base = len(v)
            for q in m.v:
                x, y, z = m.pos(q)
                v.append((x + i * m.dim[0], y, z + k * m.dim[2]))
            for t in m.f:
                f.append(tuple(base + j for j in t))
                p.append(m.v[t[0]][7])
        preview(v, f, p, TONE, os.path.join(args[1], name), ground=-0.4 if name == "de" else -0.16)


if __name__ == "__main__":
    main()

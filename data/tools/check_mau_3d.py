"""Kiểm các mẫu 3D trong web/public/geo3d/vat-lieu mà không cần Blender. Thoát mã 1 nếu có lỗi.

python data/tools/check_mau_3d.py [thư mục chứa .bin]

Khuôn tệp xem đầu blender_nha_3d.py (nhà), blender_cuu_ho_cau_3d.py (xe, xuồng, cầu) và blender_danh_thang/khoi.py (danh thắng).
Danh thắng kiểm thêm: 34 tỉnh, tọa độ, cỡ tệp nén và khớp data/reference/danh-thang.json.
Kiểm: số mẫu, số tam giác, kích thước (m), chỉ số, mã vật liệu, đáy ở 0, pháp tuyến dài 1 và cùng phía mặt tam giác.
"""

import gzip
import json
import struct
import sys
from pathlib import Path

NAMES = ["cấp 4 ngói", "cấp 4 tôn", "nhà ống 2", "nhà ống 3", "mái bằng", "kho xưởng", "trường học", "quán"]
# Cỡ nền nhà dùng để đo thử: dài, rộng, cao tường, cao mái.
DIMS = [
    (11.5, 7.2, 3.5, 1.95),
    (11.5, 7.2, 3.5, 1.95),
    (14.5, 4.8, 7.1, 0),
    (14.5, 4.8, 10.65, 0),
    (11, 8, 3.6, 3.4),
    (30, 15, 6, 1.8),
    (36, 8, 7.2, 2.16),
    (10, 8, 3.9, 0),
]
RING = 8
# nha-vung.bin (blender_nha_vung_3d.py): tên, cỡ thử, số tam giác cho phép, có viền báo ngập hay không.
VUNG = [
    ("ống Hà Nội", (15, 4.2, 14.2, 3.3), 6000, True),
    ("nhà sàn", (12, 8, 5.2, 3.4), 6000, True),
    ("nhà dài", (36, 6, 3.9, 3.0), 6000, True),
    ("ven kênh", (10, 7, 3.3, 1.5), 6000, True),
    ("chung cư đế", (40, 18, 4.2, 0), 6000, True),
    ("chung cư tầng", (40, 18, 3.2, 0), 6000, False),
    ("chung cư mái", (40, 18, 0, 0), 6000, False),
    ("cao ốc đế", (30, 30, 9, 0), 6000, True),
    ("cao ốc tầng", (30, 30, 3.8, 0), 6000, False),
    ("cao ốc mái", (30, 30, 0, 0), 6000, False),
    ("ống Hà Nội xa", (15, 4.2, 14.2, 3.3), 350, True),
    ("nhà sàn xa", (12, 8, 5.2, 3.4), 350, True),
    ("nhà dài xa", (36, 6, 3.9, 3.0), 350, True),
    ("ven kênh xa", (10, 7, 3.3, 1.5), 350, True),
    ("chung cư xa", (40, 18, 39.4, 0), 350, True),
    ("cao ốc xa", (30, 30, 88.8, 0), 350, True),
]
# Kích thước mong đợi x, y, z (m), sai số 0,02.
SOLIDS = {
    "cuu-ho.bin": [("xuồng máy", None), ("xe bán tải", None), ("xe tải", None)],
    "cau.bin": [
        ("nhịp", (8.0, 12.0, 1.15)),
        ("lan can", (0.4, 12.0, 1.1)),
        ("trụ", (7.6, 2.0, 7.0)),
        ("đầu cầu", None),
        ("cột điện", None),
    ],
}
# Khoảng cỡ thật chấp nhận được cho mẫu không có số cố định: (nhỏ nhất, lớn nhất) theo x, y, z.
RANGE = {
    "xuồng máy": ((1.7, 2.2), (5.0, 6.5), (1.3, 1.8)),
    "xe bán tải": ((1.8, 2.2), (5.1, 5.6), (1.7, 2.05)),
    "xe tải": ((2.2, 2.8), (6.8, 7.8), (2.7, 3.3)),
    "đầu cầu": ((8.0, 8.8), (5.0, 6.0), (4.8, 5.4)),
    "cột điện": ((0.5, 0.7), (1.5, 2.3), (7.05, 7.15)),
}
errors: list[str] = []


def need(ok: bool, text: str) -> None:
    if not ok:
        errors.append(text)


def read(path: Path):
    """Trả về từng mẫu: danh sách đỉnh (8 số nguyên) và danh sách tam giác."""
    raw, at, out = path.read_bytes(), 0, []
    while at < len(raw):
        nv, ni = struct.unpack_from("<II", raw, at)
        end = at + 8 + nv * 16 + ni * 2
        if nv == 0 or ni % 3 or end > len(raw):
            raise ValueError(f"{path.name}: mẫu {len(out)} hỏng ở byte {at}")
        v = list(struct.iter_unpack("<8h", raw[at + 8 : at + 8 + nv * 16]))
        i = struct.unpack_from(f"<{ni}H", raw, at + 8 + nv * 16)
        out.append((v, list(zip(i[::3], i[1::3], i[2::3], strict=True))))
        at = (end + 3) // 4 * 4
    return out


def cross(a, b, c):
    p, q = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
    return (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])


def report(tag, pts, tris, count):
    size = [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]
    print(
        f"{tag:32} {len(tris):6} tam giác {count:6} đỉnh  {size[0]:6.2f} x {size[1]:6.2f} x {size[2]:5.2f} m"
    )
    return size


def check_houses(path: Path, spec) -> list:
    """`spec`: từng mẫu là (tên, cỡ thử, giới hạn tam giác, có viền báo ngập)."""
    models, sizes = read(path), []
    need(len(models) == len(spec), f"{path.name}: cần {len(spec)} mẫu, có {len(models)}")
    for i, ((v, tris), (name, dim, limit, ring)) in enumerate(zip(models, spec, strict=False)):
        tag = f"{path.name} {i} {name}"
        if any(k >= len(v) for t in tris for k in t):
            need(False, f"{tag}: chỉ số vượt số đỉnh")
            sizes.append(None)
            continue
        need(len({k for t in tris for k in t}) == len(v), f"{tag}: có đỉnh thừa")
        need(len(tris) < limit, f"{tag}: {len(tris)} tam giác, quá {limit}")
        need(all(0 <= p[7] <= 20 for p in v), f"{tag}: mã phần ngoài 0-20")
        # Ngói bờ chồng lên nhau nên neo được phép quá mép tới 1%.
        need(all(abs(p[0]) <= 5100 and abs(p[1]) <= 5100 for p in v), f"{tag}: neo ngang ngoài nền nhà")
        need(all(0 <= p[2] <= 10100 and -100 <= p[3] <= 10100 for p in v), f"{tag}: neo cao ngoài 0-1")
        rings = sum(v[t[0]][7] == RING for t in tris)
        need(rings == 8 * ring, f"{tag}: viền báo ngập có {rings} tam giác, phải là {8 * ring}")
        pos = [
            (
                p[0] / 1e4 * dim[0] + p[4] / 1e3,
                p[1] / 1e4 * dim[1] + p[5] / 1e3,
                p[2] / 1e4 * dim[2] + p[3] / 1e4 * dim[3] + p[6] / 1e3,
            )
            for p in v
        ]
        flat = sum(max(map(abs, cross(*(pos[k] for k in t)))) < 1e-7 for t in tris)
        need(flat <= len(tris) * 0.01, f"{tag}: {flat} tam giác không có diện tích")
        shown = [q for q, p in zip(pos, v, strict=True) if p[7] != RING and q[2] >= 0]
        sizes.append(report(tag, shown, tris, len(v)))
    return sizes


def check_solids(path: Path, spec) -> None:
    models = read(path)
    need(len(models) == len(spec), f"{path.name}: cần {len(spec)} mẫu, có {len(models)}")
    for i, ((v, tris), (name, want)) in enumerate(zip(models, spec, strict=False)):
        tag = f"{path.name} {i} {name}"
        if any(k >= len(v) for t in tris for k in t):
            need(False, f"{tag}: chỉ số vượt số đỉnh")
            continue
        need(len(tris) < 6000, f"{tag}: {len(tris)} tam giác, quá 6000")
        need(all((p[6] == 5 or 9 <= p[6] <= 32) and p[7] == 0 for p in v), f"{tag}: mã vật liệu lạ")
        worst = max(abs((p[3] ** 2 + p[4] ** 2 + p[5] ** 2) ** 0.5 / 32767 - 1) for p in v)
        need(worst < 1e-3, f"{tag}: pháp tuyến lệch độ dài 1 tới {worst:.4f}")
        turned = flat = 0
        for t in tris:
            n = cross(*(v[k] for k in t))
            flat += not any(n)
            turned += any(sum(n[k] * v[j][3 + k] for k in range(3)) <= 0 for j in t)
        need(flat == 0, f"{tag}: {flat} tam giác không có diện tích")
        need(turned == 0, f"{tag}: {turned} tam giác ngược phía pháp tuyến")
        pos = [tuple(c / 1e3 for c in p[:3]) for p in v]
        need(abs(min(p[2] for p in pos)) < 0.002, f"{tag}: đáy ở {min(p[2] for p in pos)}, phải là 0")
        size = report(tag, pos, tris, len(v))
        bounds = [(w - 0.02, w + 0.02) for w in want] if want else RANGE[name]
        need(
            all(a <= s <= b for s, (a, b) in zip(size, bounds, strict=True)), f"{tag}: kích thước {size} sai"
        )


def check_landmarks(root: Path, table: Path) -> None:
    places = json.loads(table.read_text(encoding="utf-8"))["noi"]
    need(len({p["ma_tinh"] for p in places}) == 34, "danh-thang.json: chưa đủ 34 tỉnh")
    need(
        {p["id"] for p in places} == {f.stem for f in root.glob("*.bin")}
        and len(places) == len({p["id"] for p in places}),
        "danh-thang.json: danh sách không khớp các tệp .bin",
    )
    for place in places:
        tag, path = place["id"], root / f"{place['id']}.bin"
        need(place["file"] == f"/geo3d/danh-thang/{tag}.bin", f"{tag}: sai đường dẫn tệp")
        need(102 < place["lon"] < 110 and 8 < place["lat"] < 23.5, f"{tag}: tọa độ ngoài Việt Nam")
        need(0 <= place["goc"] < 360 and bool(place["nguon"]), f"{tag}: thiếu hướng hoặc nguồn")
        need(all(r[0] == r[-1] and len(r) > 3 for r in place["thay_nha"]), f"{tag}: đa giác thay_nha hở")
        raw, at, counts, sizes = path.read_bytes(), 0, [], []
        packed = len(gzip.compress(raw, 6)) / 1024
        need(packed < 600, f"{tag}: nén còn {packed:.0f} KB, quá 600")
        while at < len(raw):
            nv, ni, step, _ = struct.unpack_from("<IIfI", raw, at)
            mid, end = at + 16 + nv * 16, at + 16 + nv * 16 + ni * 2
            v = list(struct.iter_unpack("<7hH", raw[at + 16 : mid]))
            idx = struct.unpack_from(f"<{ni}H", raw, mid)
            tris = list(zip(idx[::3], idx[1::3], idx[2::3], strict=True))
            at = (end + 3) // 4 * 4
            if not nv or max(idx) >= nv:
                need(False, f"{tag}: chỉ số vượt số đỉnh")
                break
            need(all(0 <= p[6] <= 12 for p in v), f"{tag}: mã vật liệu lạ")
            worst = max(abs((p[3] ** 2 + p[4] ** 2 + p[5] ** 2) ** 0.5 / 32767 - 1) for p in v)
            need(worst < 1e-3, f"{tag}: pháp tuyến lệch độ dài 1 tới {worst:.4f}")
            flat = turned = 0
            for t in tris:
                n = cross(*(v[k] for k in t))
                size = sum(c * c for c in n) ** 0.5
                flat += size == 0
                # Tọa độ làm tròn theo bước lưới nên mảnh rất mỏng được phép lệch.
                turned += size > 400 and any(sum(n[k] * v[j][3 + k] for k in range(3)) <= 0 for j in t)
            need(flat == 0, f"{tag}: {flat} tam giác không có diện tích")
            need(turned == 0, f"{tag}: {turned} tam giác ngược phía pháp tuyến")
            need(abs(min(p[2] for p in v) * step) < 0.05, f"{tag}: đáy không ở 0")
            counts.append(len(tris))
            sizes.append([(max(p[k] for p in v) - min(p[k] for p in v)) * step for k in range(3)])
        need(len(counts) == 2, f"{tag}: cần đúng 2 mẫu gần và xa, có {len(counts)}")
        if len(counts) != 2:
            continue
        need(counts[0] < 25000 and counts[1] < 1500, f"{tag}: {counts} tam giác, quá 25000/1500")
        need(counts == [place["tam_giac"], place["tam_giac_xa"]], f"{tag}: số tam giác khác bảng")
        want = [place["rong"], place["dai"], place["cao"]]
        need(
            all(abs(a - b) < 0.2 for a, b in zip(sizes[0], want, strict=True)),
            f"{tag}: cỡ {sizes[0]} khác bảng {want}",
        )
        need(
            all(abs(a - b) < max(2.5, a * 0.08) for a, b in zip(*sizes, strict=True)),
            f"{tag}: bản xa {sizes[1]} lệch cỡ bản gần {sizes[0]}",
        )
        w, d, h = sizes[0]
        print(
            f"{tag:14} {counts[0]:6} / {counts[1]:4} tam giác {packed:4.0f} KB nén {w:7.1f} x {d:7.1f} x {h:5.1f} m"
        )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    here = Path(__file__).resolve().parents[2] / "web/public/geo3d/vat-lieu"
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else here
    spec = [(n, d, 6000 if i > 3 else 20000, True) for i, (n, d) in enumerate(zip(NAMES, DIMS, strict=True))]
    near = check_houses(root / "nha.bin", spec)
    far = check_houses(root / "nha-xa.bin", [(n, d, 350, True) for n, d in zip(NAMES, DIMS, strict=True)])
    vung = check_houses(root / "nha-vung.bin", VUNG)
    for (name, *_), a, b in zip(VUNG[:4], vung[:4], vung[10:14], strict=False):
        need(
            bool(a and b) and all(abs(p - q) < 2.2 for p, q in zip(a, b, strict=True)),
            f"{name}: bản xa lệch cỡ bản gần",
        )
    for name, a, b in zip(NAMES, near, far, strict=False):
        # Bản xa bỏ đồ đạc sân và ăng-ten nên chỉ đòi dáng tổng thể không lớn hơn và không hụt quá 1,5 m.
        need(
            bool(a and b) and all(-0.3 < p - q < 1.5 for p, q in zip(a, b, strict=True)),
            f"{name}: bản xa lệch cỡ bản gần",
        )
    for file, spec in SOLIDS.items():
        check_solids(root / file, spec)
    if len(sys.argv) == 1:
        repo = Path(__file__).resolve().parents[2]
        check_landmarks(repo / "web/public/geo3d/danh-thang", repo / "data/reference/danh-thang.json")
    for e in errors:
        print("LỖI", e)
    print("HỎNG" if errors else "ĐẠT")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

"""Đóng gói vật liệu ảnh chụp và cây cho màn Toàn cảnh 3D.

Nguồn: Poly Haven (CC0). Dừa tự dựng trong Blender (blender_cay_3d.py).
  python data/tools/build_vat_lieu_3d.py <thư mục tex> <thư mục ảnh chụp cây>
Ra web/public/geo3d/vat-lieu/:
  be-mat.webp    các lớp 512 px xếp dọc, chia cho màu trung bình để web nhuộm lại theo ảnh vệ tinh
  be-mat-n.webp  R, B: pháp tuyến; G: độ nhám
  cay.webp       4 loài, mỗi loài 8 x 8 góc nhìn, 256 px một góc
  cay-n.webp     R, B: pháp tuyến theo góc chụp; G: độ che
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/vat-lieu"
SIDE = 512
# Thứ tự phải khớp MAT trong web/src/components/province3d/materials.ts.
LAYERS = [
    "clay_roof_tiles_02",
    "corrugated_iron_02",
    "painted_plaster_wall",
    "leafy_grass",
    "brown_mud_dry",
    "asphalt_02",
    "concrete_floor_worn_001",
    "brown_mud_leaves_01",
]
TREES = ["isl1", "isl2", "small", "palm"]
N, PX = 8, 256


def load(path: Path, size: int | None = None) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    if size:
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    return np.asarray(im, np.float32) / 255


def find(root: Path, name: str) -> Path:
    return next(p for p in root.iterdir() if p.stem == name)


def surfaces(root: Path) -> None:
    color, normal = [], []
    for name in LAYERS:
        c = load(find(root, f"{name}_Diffuse"), SIDE)
        mean = c.mean((0, 1), keepdims=True)
        color.append(np.clip(c / mean * 0.5, 0, 1))
        n = load(find(root, f"{name}_nor_gl"), SIDE)
        rough = load(find(root, f"{name}_Rough"), SIDE)[..., 0]
        normal.append(np.stack([n[..., 0], rough, n[..., 1]], -1))
    save(np.concatenate(color), "be-mat.webp", 88)
    save(np.concatenate(normal), "be-mat-n.webp", 92)


def fill(rgb: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Lan màu lá ra vùng trong suốt để mép lá không viền đen khi thu nhỏ."""
    pyramid = [(rgb * a[..., None], a)]
    while pyramid[-1][1].shape[0] > 1:
        c, w = pyramid[-1]
        h = c.shape[0] // 2
        pyramid.append((c.reshape(h, 2, h, 2, 3).mean((1, 3)), w.reshape(h, 2, h, 2).mean((1, 3))))
    out = pyramid[-1][0] / max(float(pyramid[-1][1].max()), 1e-4)
    for c, w in reversed(pyramid[:-1]):
        up = out.repeat(2, 0).repeat(2, 1)
        k = np.clip(w * 4, 0, 1)[..., None]
        out = c / np.maximum(w, 1e-4)[..., None] * k + up * (1 - k)
    return out


def frame_axes(i: int, j: int) -> np.ndarray:
    u, v = i / (N - 1) * 2 - 1, j / (N - 1) * 2 - 1
    x, y = (u + v) / 2, (u - v) / 2
    d = np.array([x, y, max(1 - abs(x) - abs(y), 0)])
    d /= np.linalg.norm(d)
    r = np.cross([0, 0, 1], d)
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(d, r), d])


def trees(root: Path) -> None:
    side = N * PX
    color = np.zeros((side * 2, side * 2, 3), np.float32)
    extra = np.full_like(color, 0.5)
    for t, name in enumerate(TREES):
        for j in range(N):
            for i in range(N):
                c = np.asarray(Image.open(root / name / f"c_{j}_{i}.png").convert("RGBA"), np.float32) / 255
                n = np.asarray(Image.open(root / name / f"n_{j}_{i}.png").convert("RGBA"), np.float32) / 255
                view = (n[..., :3] * 2 - 1) @ frame_axes(i, j).T.astype(np.float32)
                view[view[..., 2] < 0] *= -1
                view = fill(view * 0.5 + 0.5, n[..., 3])
                # Hàng 0 là phía trên ảnh, đúng chiều tọa độ web dùng.
                y, x = (t // 2) * side + j * PX, (t % 2) * side + i * PX
                color[y : y + PX, x : x + PX] = fill(c[..., :3], c[..., 3])
                extra[y : y + PX, x : x + PX] = np.stack([view[..., 0], c[..., 3], view[..., 1]], -1)
    save(color, "cay.webp", 86)
    save(extra, "cay-n.webp", 90)


def save(a: np.ndarray, name: str, quality: int) -> None:
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(OUT / name, quality=quality, method=4, use_sharp_yuv=True)
    print(name, im.size, (OUT / name).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    surfaces(Path(sys.argv[1]))
    trees(Path(sys.argv[2]))

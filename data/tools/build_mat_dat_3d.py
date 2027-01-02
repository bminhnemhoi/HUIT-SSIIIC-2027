"""Đóng gói vật liệu mặt đất chụp từ trên cao cho màn Toàn cảnh 3D Đông Hòa.

Nguồn: Poly Haven (CC0), tác giả Rob Tuytel, bản 1k, mỗi vật liệu cần <tên>_Diffuse.jpg và <tên>_nor_gl.jpg:
  https://polyhaven.com/a/aerial_grass_rock   cỏ thưa lẫn đất, sỏi      15 m
  https://polyhaven.com/a/coast_sand_01       đất nện lẫn sỏi           15 m
  https://polyhaven.com/a/dirt_aerial_02      đất trống, chỗ mòn sáng   20 m
  https://polyhaven.com/a/aerial_beach_02     phù sa, cát ẩm có gợn     20 m

Lớp thứ năm là tán lúa chín nhìn từ trên xuống, tự dựng bằng mã: khóm cấy 20 x 25 cm, mỗi khóm có lá và bông trĩu.

  python data/tools/build_mat_dat_3d.py <thư mục ảnh>
Ra web/public/geo3d/vat-lieu/mat-dat.webp: mỗi hàng một vật liệu (thứ tự LAYERS, khớp LAND trong ground.ts), bốn cột ảnh xám
512 px: pháp tuyến x, pháp tuyến y, độ sáng chia trung bình, độ phủ (cỏ dày, đất sáng...). Web gộp bốn cột thành một ảnh RGBA nên
mỗi vật liệu chỉ phải đọc một lần.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/vat-lieu/mat-dat.webp"
SIDE = 1024
LAYERS = ["aerial_grass_rock", "coast_sand_01", "dirt_aerial_02", "aerial_beach_02"]

RICE_M = 4.0  # cạnh ô lúa, khớp RICE_M trong ground.ts


def load(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((SIDE, SIDE), Image.Resampling.LANCZOS)
    return np.asarray(im, np.float32) / 255


def blur(a: np.ndarray, radius: float) -> np.ndarray:
    """Làm mờ có lặp mép, để ảnh vẫn ghép liền."""
    pad = int(radius * 3)
    im = Image.fromarray((np.pad(a, pad, mode="wrap") * 255).clip(0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), np.float32)[pad:-pad, pad:-pad] / 255


def stretch(a: np.ndarray) -> np.ndarray:
    lo, hi = np.percentile(a, [3, 97])
    return ((a - lo) / (hi - lo)).clip(0, 1)


def pack(root: Path, name: str) -> np.ndarray:
    c = load(root / f"{name}_Diffuse.jpg")
    n = load(root / f"{name}_nor_gl.jpg")
    luma = c @ np.array([0.30, 0.59, 0.11], np.float32)
    # Bỏ mảng sáng tối rất rộng của ảnh gốc: để lại thì mắt nhận ra ô lặp 15 m.
    even = luma / (0.35 * luma.mean() + 0.65 * blur(luma, 130)) * 0.5
    if name == "aerial_grass_rock":
        cover = stretch(blur(1 - c[..., 2] / np.maximum(c.max(-1), 0.05), 1.2))
    else:
        cover = stretch(blur(luma, 5))
    return np.concatenate([n[..., 0], n[..., 1], even.clip(0, 1), cover], 1)


def rice() -> np.ndarray:
    """Tán lúa: rải điểm dọc từng lá, từng bông theo đường cong, điểm nào cao hơn thì đè lên. Mép ô lặp liền."""
    rng = np.random.default_rng(38)
    row, hill = np.meshgrid(np.arange(16) * 0.25, np.arange(20) * 0.20)
    centre = np.stack([row.ravel(), hill.ravel()], 1) + rng.normal(0, 0.018, (320, 2)) + 0.1
    vigour = rng.uniform(0.82, 1.12, 320)
    x, y, z, light, ear = [], [], [], [], []

    def strokes(per_hill: int, reach: tuple, top: tuple, droop: float, width: float, bright: tuple, is_ear: bool) -> None:
        n = 320 * per_hill
        h = np.repeat(np.arange(320), per_hill)
        way = rng.uniform(0, 2 * np.pi, n)
        long, high, tone = rng.uniform(*reach, n) * vigour[h], rng.uniform(*top, n) * vigour[h], rng.uniform(*bright, n)
        t = np.linspace(0.12, 1, 90)[None]
        out = long[:, None] * t**1.25
        side = rng.normal(0, 1, (n, 90)) * width * (1.15 - t if not is_ear else np.where(t > 0.45, 1.0, 0.25))
        x.append(centre[h, 0, None] + out * np.cos(way)[:, None] - side * np.sin(way)[:, None])
        y.append(centre[h, 1, None] + out * np.sin(way)[:, None] + side * np.cos(way)[:, None])
        z.append(high[:, None] * (1 - (1 - np.minimum(t * 1.7, 1)) ** 2) - droop * np.maximum(t - 0.55, 0) ** 1.6)
        grain = rng.uniform(0.78, 1.18, (n, 90)) if is_ear else 1 - 0.18 * np.abs(side) / width
        light.append(tone[:, None] * grain)
        ear.append(np.full((n, 90), 1.0 if is_ear else 0.0) * (t > 0.45))

    strokes(22, (0.10, 0.34), (0.50, 0.82), 0.55, 0.0045, (0.55, 0.95), False)
    strokes(9, (0.14, 0.27), (0.74, 0.92), 0.75, 0.0075, (0.95, 1.30), True)
    x, y, z, light, ear = (np.concatenate([a.ravel() for a in v]) for v in (x, y, z, light, ear))
    order = np.argsort(z)
    c = (x[order] / RICE_M * SIDE).astype(int) % SIDE
    r = (y[order] / RICE_M * SIDE).astype(int) % SIDE
    height, luma, seed = np.zeros((SIDE, SIDE)), np.full((SIDE, SIDE), 0.16), np.zeros((SIDE, SIDE))
    for dr, dc in ((0, 0), (0, 1), (1, 0)):
        height[(r + dr) % SIDE, (c + dc) % SIDE] = z[order]
        # Càng sâu trong tán càng khuất trời.
        luma[(r + dr) % SIDE, (c + dc) % SIDE] = light[order] * (0.22 + 0.78 * (z[order] / 0.9).clip(0, 1) ** 1.7)
        seed[(r + dr) % SIDE, (c + dc) % SIDE] = ear[order]
    height, luma, seed = height.astype(np.float32), luma.astype(np.float32), seed.astype(np.float32)
    soft = blur(height, 2.2)
    gx = (np.roll(soft, 1, 1) - np.roll(soft, -1, 1)) * 5
    gy = (np.roll(soft, -1, 0) - np.roll(soft, 1, 0)) * 5
    size = np.sqrt(gx**2 + gy**2 + 1)
    even = luma / (0.3 * luma.mean() + 0.7 * blur(luma, 90)) * 0.42
    return np.concatenate([gx / size * 0.5 + 0.5, gy / size * 0.5 + 0.5, even.clip(0, 1), blur(seed, 0.7)], 1)


if __name__ == "__main__":
    grey = np.concatenate([*(pack(Path(sys.argv[1]), name) for name in LAYERS), rice()])
    # Ở mức phóng gần nhất một điểm ảnh màn hình còn rộng hơn 3 cm, nên ô 512 là đủ nét mà nhẹ bằng một phần tư. Gộp 2x2 sau khi
    # dựng: ô nào cũng bắt đầu ở bội của SIDE nên không lẫn sang ô bên cạnh.
    h, w = grey.shape
    grey = grey.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    Image.fromarray((grey * 255 + 0.5).astype(np.uint8)).convert("RGB").save(OUT, quality=82, method=6)
    print(OUT.name, grey.shape[::-1], OUT.stat().st_size // 1024, "KB")

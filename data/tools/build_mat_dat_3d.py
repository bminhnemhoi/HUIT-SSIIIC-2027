"""Đóng gói vật liệu mặt đất chụp từ trên cao cho màn Toàn cảnh 3D Đông Hòa.

Nguồn: Poly Haven (CC0), tác giả Rob Tuytel, bản 1k, mỗi vật liệu cần <tên>_Diffuse.jpg và <tên>_nor_gl.jpg:
  https://polyhaven.com/a/aerial_grass_rock   cỏ thưa lẫn đất, sỏi      15 m
  https://polyhaven.com/a/coast_sand_01       đất nện lẫn sỏi           15 m
  https://polyhaven.com/a/dirt_aerial_02      đất trống, chỗ mòn sáng   20 m
  https://polyhaven.com/a/aerial_beach_02     phù sa, cát ẩm có gợn     20 m

  python data/tools/build_mat_dat_3d.py <thư mục ảnh>
Ra web/public/geo3d/vat-lieu/mat-dat.webp: mỗi hàng một vật liệu (thứ tự LAYERS, khớp LAND trong ground.ts), bốn cột ảnh xám
1024 px: pháp tuyến x, pháp tuyến y, độ sáng chia trung bình, độ phủ (cỏ dày, đất sáng...). Web gộp bốn cột thành một ảnh RGBA nên
mỗi vật liệu chỉ phải đọc một lần.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/vat-lieu/mat-dat.webp"
SIDE = 1024
LAYERS = ["aerial_grass_rock", "coast_sand_01", "dirt_aerial_02", "aerial_beach_02"]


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


if __name__ == "__main__":
    grey = np.concatenate([pack(Path(sys.argv[1]), name) for name in LAYERS])
    Image.fromarray((grey * 255 + 0.5).astype(np.uint8)).convert("RGB").save(OUT, quality=80, method=6)
    print(OUT.name, grey.shape[::-1], OUT.stat().st_size // 1024, "KB")

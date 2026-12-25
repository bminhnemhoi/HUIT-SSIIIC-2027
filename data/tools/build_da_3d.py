"""Vân đá cho sườn núi của màn 3D cả nước: web/public/geo3d/vat-lieu/da.webp và da-n.webp.

Nguồn: Poly Haven (CC0, https://polyhaven.com/license), tải qua API công khai của họ.
  python data/tools/build_da_3d.py <thư mục tải>
Mỗi vật liệu một lớp 512 px xếp dọc, chia cho màu trung bình: web nhuộm lại theo màu đất đá tại chỗ.
  da.webp    màu, 0,5 là giữ nguyên
  da-n.webp  R, B: pháp tuyến; G: độ cao trong ảnh (khe nứt tối)
"""

import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/vat-lieu"
SIDE = 512
# Thứ tự phải khớp ROCK trong web/src/components/nation3d/slope-layer.ts.
LAYERS = ["rock_face_03", "rock_boulder_dry", "aerial_rocks_02", "aerial_grass_rock"]
MAPS = {"Diffuse": "d", "nor_gl": "n", "Displacement": "h"}


def fetch(root: Path, name: str) -> dict[str, Path]:
    ask = {"User-Agent": "texture-build"}
    out = {k: root / f"{name}_{s}.jpg" for k, s in MAPS.items()}
    if not all(p.exists() for p in out.values()):
        with urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{name}", headers=ask), timeout=30) as r:
            files = json.load(r)
        for k, p in out.items():
            with urllib.request.urlopen(urllib.request.Request(files[k]["1k"]["jpg"]["url"], headers=ask), timeout=60) as r:
                p.write_bytes(r.read())
    return out


def load(p: Path) -> np.ndarray:
    im = Image.open(p)
    if im.mode.startswith("I"):
        im = Image.fromarray((np.asarray(im, np.float32) / 257).astype(np.uint8))
    return np.asarray(im.convert("RGB").resize((SIDE, SIDE), Image.Resampling.LANCZOS), np.float32) / 255


def save(a: np.ndarray, name: str, quality: int) -> None:
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(OUT / name, quality=quality, method=4)
    print(name, im.size, (OUT / name).stat().st_size // 1024, "KB")


def main(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    color, extra = [], []
    for name in LAYERS:
        f = fetch(root, name)
        c, n, h = load(f["Diffuse"]), load(f["nor_gl"]), load(f["Displacement"])[..., 0]
        # Bỏ màu riêng của ảnh, chỉ giữ một phần tư, để đá ở đâu theo màu ở đó.
        lum = c.mean(-1, keepdims=True)
        c = lum + (c - lum) * 0.25
        color.append(np.clip(c / c.mean((0, 1), keepdims=True) * 0.5, 0, 1))
        lo, hi = np.percentile(h, [1, 99])
        extra.append(np.stack([n[..., 0], np.clip((h - lo) / max(hi - lo, 1e-3), 0, 1), n[..., 1]], -1))
    save(np.concatenate(color), "da.webp", 84)
    save(np.concatenate(extra), "da-n.webp", 88)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

"""Dấu vân tay ảnh 64 bit (F21 T011; research.md R-05). Viết thay Vai C (Minh, 16/12/2026); chủ F21 rà lại."""

from __future__ import annotations

import io
import time
from pathlib import Path

from cuunan.fusion.image_hash import fingerprint, hamming, nearest
from PIL import Image, ImageDraw


def _scene(seed: int) -> Image.Image:
    """Ảnh vẽ sẵn có cấu trúc (mái nhà, mặt nước, hai hình người), khác nhau theo ``seed``."""
    img = Image.new("RGB", (640, 480), (120 + seed * 7 % 60, 160, 200))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 300 - seed * 9, 640, 480), fill=(70, 90, 60 + seed * 13 % 80))
    d.polygon([(120 + seed * 11, 260), (320, 120 + seed * 5), (520 - seed * 3, 260)], fill=(150, 60, 40))
    for i in range(2 + seed % 3):
        x = 200 + i * 80 + seed * 4
        d.ellipse((x, 180, x + 30, 210), fill=(240, 200, 160))
        d.rectangle((x + 5, 210, x + 25, 250), fill=(30, 30 + seed * 20 % 200, 120))
    return img


def _jpeg(img: Image.Image, quality: int = 92) -> bytes:
    out = io.BytesIO()
    img.save(out, "JPEG", quality=quality)
    return out.getvalue()


def test_phash_robust_to_recompress_and_crop():
    base = _scene(1)
    h = fingerprint(_jpeg(base))
    w, hh = base.size
    variants = {
        "nén lại 60": _jpeg(base, 60),
        "đổi cỡ 50%": _jpeg(base.resize((w // 2, hh // 2))),
        "cắt 10% mỗi cạnh": _jpeg(base.crop((w // 10, hh // 10, w - w // 10, hh - hh // 10))),
    }
    texted = base.copy()
    ImageDraw.Draw(texted).text((10, 10), "CHIA SE NGAY", fill=(255, 255, 255))
    variants["chèn chữ"] = _jpeg(texted)
    for name, data in variants.items():
        d = hamming(h, fingerprint(data))
        assert d <= 10, f"{name}: khoảng cách {d}"


def test_different_images_are_far_apart():
    a = fingerprint(_jpeg(_scene(1)))
    b = fingerprint(_jpeg(_scene(4)))
    c = fingerprint(_jpeg(Image.new("RGB", (400, 300), (10, 10, 10)).rotate(0)))
    assert hamming(a, b) > 10
    assert hamming(a, c) > 10


def test_fingerprint_is_unsigned_64_bit_and_deterministic():
    data = _jpeg(_scene(2))
    h = fingerprint(data)
    assert 0 <= h < 2**64
    assert fingerprint(data) == h


def test_nearest_returns_closest_within_threshold():
    a = fingerprint(_jpeg(_scene(1)))
    b = fingerprint(_jpeg(_scene(4)))
    probe = fingerprint(_jpeg(_scene(1), 60))
    assert nearest(probe, {"img_a": a, "img_b": b}, max_distance=10) == ("img_a", hamming(probe, a))
    assert nearest(probe, {"img_b": b}, max_distance=10) is None


def test_fingerprint_is_fast_enough():
    data = _jpeg(_scene(3))
    fingerprint(data)
    t0 = time.perf_counter()
    for _ in range(5):
        fingerprint(data)
    assert (time.perf_counter() - t0) / 5 < 0.05


def test_fingerprint_module_does_not_import_numpy():
    import cuunan.fusion.image_hash as m

    assert "numpy" not in Path(m.__file__).read_text(encoding="utf-8")

"""Dấu vân tay ảnh 64 bit (F21 T011; research.md R-05). Viết thay Vai C (Minh, 16/12/2026); chủ F21 rà lại."""

from __future__ import annotations

import io
import random
import time
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageEnhance

from cuunan.fusion.image_hash import (
    _open,
    fingerprint,
    fingerprints,
    from_signed,
    in_plain_frame,
    match_distance,
    nearest,
    to_signed,
)


def _scene(seed: int) -> Image.Image:
    """Ảnh vẽ sẵn: 25 hình chữ nhật và hình elip màu ngẫu nhiên theo ``seed`` (tất định)."""
    r = random.Random(seed)
    img = Image.new("RGB", (640, 480), tuple(r.randrange(256) for _ in range(3)))
    d = ImageDraw.Draw(img)
    for _ in range(25):
        x0, y0 = r.randrange(600), r.randrange(440)
        box = (x0, y0, x0 + r.randrange(40, 260), y0 + r.randrange(40, 200))
        fill = tuple(r.randrange(256) for _ in range(3))
        if r.random() < 0.5:
            d.rectangle(box, fill=fill)
        else:
            d.ellipse(box, fill=fill)
    return img


def _jpeg(img: Image.Image, quality: int = 92) -> bytes:
    out = io.BytesIO()
    img.save(out, "JPEG", quality=quality)
    return out.getvalue()


def test_phash_robust_to_recompress_and_crop():
    base = _scene(1)
    h = fingerprints(_jpeg(base))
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
        d = match_distance(h, fingerprints(data))
        assert d <= 10, f"{name}: khoảng cách {d}"
        assert match_distance(fingerprints(data), h) == d


@pytest.mark.parametrize("page", [(255, 255, 255), (18, 18, 20)])
def test_photo_inside_a_phone_screenshot_is_still_recognised(page):
    """Chụp màn hình bài đăng: ảnh gốc chỉ chiếm một phần, trên dưới là chữ và nút trên nền trơn (SC-003)."""
    for seed in range(6):
        photo = _scene(seed)
        w = 460
        small = photo.resize((w, round(photo.height * w / photo.width)))
        shot = Image.new("RGB", (w, 750), page)
        shot.paste(small, (0, 150))
        draw = ImageDraw.Draw(shot)
        ink = tuple(255 - c for c in page)
        for y in (12, 60, 95, 120, 150 + small.height + 25, 150 + small.height + 70):
            draw.rectangle((18, y, 190, y + 9), fill=ink)
        assert match_distance(fingerprints(_jpeg(photo)), fingerprints(_jpeg(shot, 80))) <= 10


DEV = Path(__file__).resolve().parents[2] / "data" / "media" / "dev" / "images"


def _dev(number: int) -> Image.Image:
    return Image.open(DEV / f"th-{number:02d}.jpg").convert("RGB")


def _torch(photo: Image.Image, radius: float) -> Image.Image:
    """Ảnh đêm soi đèn pin: giữa sáng, tối dần ra bốn mép."""
    lit = Image.radial_gradient("L").point(
        lambda v: max(0, min(255, round(255 * (radius + 0.35 - v / 181) / 0.35)))
    )
    return Image.composite(photo, Image.new("RGB", photo.size, (3, 3, 4)), lit.resize(photo.size))


@pytest.mark.parametrize("page", [(255, 255, 255), (24, 25, 26), (0, 0, 0)])
def test_a_photo_pasted_on_a_plain_page_is_seen_as_framed(page):
    for number in (1, 10, 22, 31):
        photo = _dev(number).resize((760, 570))
        shot = Image.new("RGB", (760, 1150), page)
        shot.paste(photo, (0, 250))
        assert in_plain_frame(_jpeg(shot, 50)), number
        assert not in_plain_frame(_jpeg(photo)), number


@pytest.mark.parametrize("number", [1, 9, 10, 22, 24, 28, 31])
def test_a_torch_lit_or_overexposed_photo_is_not_a_frame(number):
    """Người kẹt trong đêm soi đèn pin, hay ảnh cháy sáng, không được mang tiếng là ảnh đăng lại."""
    photo = _dev(number)
    for radius in (0.3, 0.5, 0.7):
        assert not in_plain_frame(_jpeg(_torch(photo, radius))), radius
    for gain in (0.15, 0.5, 1.5, 2.5, 3, 4):
        assert not in_plain_frame(_jpeg(ImageEnhance.Brightness(photo).enhance(gain))), gain


def test_an_all_black_or_all_white_picture_is_not_a_frame():
    for shade in (0, 255):
        assert not in_plain_frame(_jpeg(Image.new("RGB", (640, 480), (shade,) * 3)))


def test_different_images_are_far_apart():
    prints = [fingerprints(_jpeg(_scene(s))) for s in range(12)]
    for i, a in enumerate(prints):
        for b in prints[:i]:
            assert match_distance(a, b) > 10


def test_fingerprint_is_unsigned_64_bit_and_deterministic():
    data = _jpeg(_scene(2))
    h = fingerprint(data)
    assert 0 <= h < 2**64
    assert fingerprint(data) == h
    assert fingerprints(data)[0] == h
    assert from_signed(to_signed(h)) == h
    assert -(2**63) <= to_signed(h) < 2**63


def test_nearest_returns_closest_within_threshold():
    a = fingerprints(_jpeg(_scene(1)))
    b = fingerprints(_jpeg(_scene(4)))
    probe = fingerprints(_jpeg(_scene(1), 60))
    assert nearest(probe, {"img_a": a, "img_b": b}, max_distance=10) == ("img_a", match_distance(probe, a))
    assert nearest(probe, {"img_b": b}, max_distance=10) is None


def test_fingerprint_is_fast_enough():
    data = _jpeg(_scene(3))
    fingerprint(data)
    t0 = time.perf_counter()
    for _ in range(5):
        fingerprint(data)
    # Ngưỡng 50 ms là DoD trên máy dev; CI dùng chung máy nên nới gấp ba để không đỏ ngẫu nhiên
    assert (time.perf_counter() - t0) / 5 < 0.15


def test_a_phone_sized_png_is_shrunk_before_it_is_scanned():
    """Ảnh chụp màn hình thường là PNG lớn, không giải mã nhỏ được như JPEG: quét từng điểm ảnh mất gần một giây."""
    page = Image.new("RGB", (1440, 3200), (255, 255, 255))
    page.paste(_dev(1).resize((1440, 1080)), (0, 800))
    out = io.BytesIO()
    page.save(out, "PNG")
    assert min(_open(out.getvalue()).size) < 512
    assert in_plain_frame(out.getvalue())
    assert match_distance(fingerprints(_jpeg(_dev(1))), fingerprints(out.getvalue())) <= 10


def test_fingerprint_module_does_not_import_numpy():
    import cuunan.fusion.image_hash as m

    src = Path(m.__file__).read_text(encoding="utf-8")
    assert "import numpy" not in src
    assert "from numpy" not in src

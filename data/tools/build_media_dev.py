"""Draw the development pictures of F21 (T005, T016) that are made by code, not taken by a camera.

    backend/.venv/Scripts/python.exe data/tools/build_media_dev.py    # writes data/media/dev/*.png

Everything here is SYNTHETIC: plain shapes, no photo, no real person or house. The picture was drawn once, before any model
saw it, and is not adjusted to make a model answer right (eval/cases/image.yaml, case "mo-ta-anh-mai-nha").
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "media" / "dev"
SCALE = 3  # drawn three times larger, then shrunk, for smooth edges
SIZE = (960, 720)
SKIN, HAIR, INK = (214, 160, 122), (38, 30, 28), (48, 52, 58)


def two_people_on_a_roof() -> Image.Image:
    """Nước ngập tới mép mái; một người lớn và một em nhỏ ngồi trên nóc, tay giơ lên gọi."""
    img = Image.new("RGB", (SIZE[0] * SCALE, SIZE[1] * SCALE), (176, 188, 198))
    d = ImageDraw.Draw(img)

    def pts(points):
        return [(x * SCALE, y * SCALE) for x, y in points]

    def shape(points, fill):
        d.polygon(pts(points), fill=fill)

    def limb(points, fill, width):
        d.line(pts(points), fill=fill, width=width * SCALE, joint="curve")
        for x, y in (points[0], points[-1]):
            disc(x, y, width / 2, fill)

    def disc(x, y, r, fill):
        d.ellipse([(x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE], fill=fill)

    for x, y, r in ((120, 70, 60), (200, 60, 70), (290, 80, 55), (640, 60, 62), (730, 50, 74), (830, 74, 58)):
        disc(x, y, r, (138, 150, 162))
    for x in range(-40, 960, 38):  # rain
        for y in range(130, 420, 70):
            limb([(x + y % 31, y), (x + y % 31 - 6, y + 22)], (158, 172, 184), 2)
    d.rectangle([0, 430 * SCALE, SIZE[0] * SCALE, SIZE[1] * SCALE], fill=(134, 112, 82))  # flood
    for cx, top in ((90, 330), (880, 320)):  # tree tops out of the water
        limb([(cx, top + 60), (cx, 450)], (92, 70, 50), 14)
        for dx, dy, r in ((-34, 34, 40), (32, 30, 42), (0, 0, 46)):
            disc(cx + dx, top + dy, r, (72, 108, 66))
    shape(
        [(300, 300), (660, 300), (790, 520), (170, 520)], (176, 74, 52)
    )  # tiled roof, eaves at the water line
    for i in range(1, 7):
        y = 300 + i * 32
        half = 180 + (y - 300) * 130 / 220
        limb([(480 - half, y), (480 + half, y)], (146, 56, 40), 3)
    for i in range(-5, 6):
        limb([(480 + i * 34, 304), (480 + i * 58, 518)], (146, 56, 40), 2)
    limb([(296, 300), (664, 300)], (120, 44, 34), 12)

    def person(x, seat, size, shirt, trousers):
        """Người ngồi trên nóc, nhìn thẳng: hai chân co, hai tay giơ cao."""

        def at(dx, dy):
            return (x + dx * size, seat + dy * size)

        for side in (-1, 1):
            limb([at(side * 12, -6), at(side * 30, 22), at(side * 26, 60)], trousers, int(19 * size))
            limb([at(side * 26, 60), at(side * 36, 64)], INK, int(12 * size))
            limb([at(side * 20, -66), at(side * 46, -96), at(side * 40, -140)], SKIN, int(12 * size))
            limb([at(side * 18, -66), at(side * 32, -81)], shirt, int(17 * size))
            disc(*at(side * 40, -145), 9 * size, SKIN)
        shape([at(-25, -74), at(25, -74), at(22, 4), at(-22, 4)], shirt)
        limb([at(0, -84), at(0, -74)], SKIN, int(13 * size))
        disc(*at(0, -108), 25 * size, HAIR)
        disc(*at(0, -101), 21 * size, SKIN)
        for side in (-1, 1):
            disc(*at(side * 8, -103), 2.6 * size, INK)
        disc(*at(0, -91), 4.5 * size, (120, 50, 46))

    person(412, 298, 1.0, (226, 178, 40), (52, 66, 98))
    person(560, 298, 0.74, (42, 118, 168), (70, 70, 76))
    d.rectangle([0, 520 * SCALE, SIZE[0] * SCALE, SIZE[1] * SCALE], fill=(134, 112, 82))
    for row, y in enumerate(range(534, 716, 26)):
        for x in range(-60 + (row % 2) * 70, 960, 150):
            limb([(x, y), (x + 34, y - 5), (x + 72, y)], (164, 144, 112), 3)
    for x0, x1 in ((150, 400), (430, 640), (670, 806)):  # water lapping at the eaves
        limb([(x0, 522), (x1, 522)], (192, 174, 142), 4)
    img = img.resize(SIZE, Image.Resampling.LANCZOS)
    ImageDraw.Draw(img).text((10, SIZE[1] - 18), "HINH VE TONG HOP", fill=INK)
    return img


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "mai-nha-hai-nguoi.png"
    two_people_on_a_roof().save(path, "PNG", optimize=True)
    print(f"{path} ({path.stat().st_size} byte)")
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main())

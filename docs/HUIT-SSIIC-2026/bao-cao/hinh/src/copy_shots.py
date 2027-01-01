"""Cắt ảnh chụp màn hình thật vào hinh/ theo tên của báo cáo (Hình 4.1–4.9).

Nguồn: thư mục do chup-chung-ket.mjs ghi ra (biến môi trường SHOTS, bắt buộc). Ảnh chụp ở khung nhìn 1366 × 768, mỗi
điểm màn hình thành 1,5 điểm ảnh. Hình 4.2 giữ nguyên cả cửa sổ; các hình khác chỉ cắt lấy vùng được bàn tới trong bài
để chữ in ra đọc được, không thêm, xóa hay sửa gì trong vùng cắt. Phiếu dài được cắt thành hai phần đặt cạnh nhau,
(a) bên trái, (b) bên phải. Mỗi ảnh ghi dpi để bộ dựng in đúng bề rộng định sẵn.

    SHOTS=<thư mục ảnh> python copy_shots.py
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent
LIMIT = 420 * 1024
Box = tuple[int, int, int, int]
# tệp ra → (bề rộng in ra theo cm, các phần: (ảnh nguồn, hộp cắt (trái, trên, phải, dưới) theo điểm ảnh; None là cả ảnh))
FIGURES: dict[str, tuple[float, list[tuple[str, Box | None]]]] = {
    "h4-1-cong-nguoi-dan.png": (12.5, [("cong-a", None), ("cong-b", None)]),
    "h4-2-ban-truc-tong-quan.png": (16.0, [("ban-truc", None)]),
    "h4-3-su-vu-ten-xa-cu-luat-tinh-mang.png": (
        14.0,
        [("phieu-ten-cu", (0, 0, 599, 1125)), ("phieu-ten-cu", (0, 1388, 599, 2440))],
    ),
    "h4-4-bang-bang-chung.png": (
        14.0,
        [("phieu-bang-chung", (0, 1448, 599, 2071)), ("phieu-bang-chung", (0, 2071, 599, 2772))],
    ),
    "h4-5-tin-ngoai-dia-ban.png": (8.0, [("phieu-ngoai-dia-ban", None)]),
    "h4-6-phuong-an-dieu-dong.png": (14.0, [("phuong-an", (860, 72, 2049, 1066))]),
    "h4-7-pol-004-chan.png": (9.0, [("pol-004", (1452, 628, 2049, 1066))]),
    "h4-8-kiem-tra-chuoi-bam.png": (13.0, [("nhat-ky", (998, 68, 2049, 872))]),
    "h4-9-the-nhiem-vu-doi.png": (13.0, [("doi", (84, 272, 605, 1318)), ("doi", (84, 1318, 605, 1958))]),
}


def save(img: Image.Image, dst: Path, width_cm: float) -> None:
    dpi = round(img.width / (width_cm / 2.54), 1)
    img.save(dst, optimize=True, dpi=(dpi, dpi))
    if dst.stat().st_size > LIMIT:  # ảnh quá nặng: giảm bảng màu, vẫn giữ chữ sắc
        img.quantize(256, dither=Image.Dither.NONE).save(dst, optimize=True, dpi=(dpi, dpi))


def side_by_side(parts: list[Image.Image], width_cm: float) -> Image.Image:
    """Đặt các phần cạnh nhau, viền mảnh, nhãn (a), (b) cỡ 11 pt khi in."""
    gap = 36
    w = sum(p.width + 2 for p in parts) + gap * (len(parts) - 1)
    size = round(11 / 72 * w / (width_cm / 2.54))
    h = max(p.height for p in parts) + 2 + round(size * 1.5)
    canvas = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/times.ttf", size)
    x = 0
    for part, tag in zip(parts, ("(a)", "(b)"), strict=True):
        draw.rectangle([x, 0, x + part.width + 1, part.height + 1], outline="#9A9A9A")
        canvas.paste(part, (x + 1, 1))
        at = x + (part.width + 2 - draw.textlength(tag, font=font)) / 2
        draw.text((at, part.height + 2 + size * 0.2), tag, fill="#222222", font=font)
        x += part.width + 2 + gap
    return canvas


def main() -> None:
    shots = Path(os.environ["SHOTS"])
    for name, (width_cm, pieces) in FIGURES.items():
        parts = []
        for src, box in pieces:
            with Image.open(shots / f"{src}.png") as im:
                parts.append((im.crop(box) if box else im.copy()).convert("RGB"))
        save(parts[0] if len(parts) == 1 else side_by_side(parts, width_cm), OUT / name, width_cm)
        with Image.open(OUT / name) as im:
            print(f"{name}: {im.size[0]}x{im.size[1]} px, {(OUT / name).stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

"""Chép ảnh chụp màn hình demo vào hinh/ theo tên của báo cáo (Hình 4.1–4.8).

Nguồn: demo-assets/shots/ (biến SHOTS, mặc định D:/Huit_cuocthi02_duanmoi/demo-assets/shots). Ảnh chụp ở khung nhìn
1366 × 768. Hình 4.2 giữ nguyên cả cửa sổ; Hình 4.3–4.8 chỉ cắt lấy vùng được bàn tới trong bài (khung chi tiết, bảng
bằng chứng, phương án, khối POL-004, kết quả kiểm chuỗi) để chữ in ra đọc được, không thêm, xóa hay sửa gì trong vùng
cắt. Ảnh cắt được ghi dpi để bộ dựng in đúng bề rộng định sẵn. Hình 4.1 ghép hai ảnh cổng người dân cạnh nhau:
(a) gửi tin dùng tên xã cũ, không dấu; (b) mã theo dõi được cấp. Ảnh lớn hơn khoảng 600 KB thì nén lại bằng Pillow.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(os.environ.get("SHOTS", "D:/Huit_cuocthi02_duanmoi/demo-assets/shots"))
OUT = Path(__file__).resolve().parent.parent
LIMIT = 600 * 1024
COPIES = {
    "h4-2-ban-truc-tong-quan.png": "03-ban-truc-cum-su-vu-chu-giai-mo.png",
}
# tệp ra → (ảnh nguồn, hộp cắt (trái, trên, phải, dưới) theo điểm ảnh, bề rộng in ra theo cm)
CROPS = {
    "h4-3-su-vu-ten-xa-cu-luat-tinh-mang.png": (
        "11-ban-truc-tin-ten-xa-cu-da-doi-ten-moi.png",
        (903, 72, 1366, 455),
        10.0,
    ),
    "h4-4-bang-bang-chung.png": ("07-su-vu-p1-bang-chung-tin-da-gop.png", (903, 72, 1366, 452), 10.0),
    "h4-5-tin-ngoai-dia-ban.png": (
        "13-ban-truc-tin-ngoai-dia-ban-cho-nguoi-duyet.png",
        (903, 72, 1366, 578),
        10.0,
    ),
    "h4-6-phuong-an-dieu-dong.png": (
        "14-dieu-dong-phuong-an-de-xuat-giai-thich-eta.png",
        (20, 90, 940, 600),
        15.0,
    ),
    "h4-7-pol-004-chan.png": ("15-dieu-dong-pol-004-chan-can-bo-truc-xa.png", (20, 365, 940, 735), 15.0),
    "h4-8-kiem-tra-chuoi-bam.png": ("23-bao-cao-kiem-tra-chuoi-bam-hop-le.png", (10, 185, 1196, 456), 15.0),
}
PAIR = (
    "h4-1-cong-nguoi-dan.png",
    "09-cong-nguoi-dan-tin-ten-xa-cu-khong-dau.png",
    "10-cong-nguoi-dan-ma-theo-doi.png",
)


def save(img: Image.Image, dst: Path) -> None:
    img.save(dst, optimize=True)
    if dst.stat().st_size > LIMIT:  # ảnh quá nặng: giảm bảng màu, vẫn giữ chữ sắc
        img.convert("P", palette=Image.Palette.ADAPTIVE, colors=256).save(dst, optimize=True)


def pair() -> None:
    name, left, right = PAIR
    a, b = (Image.open(SHOTS / f).convert("RGB") for f in (left, right))
    gap, label_h, border = 36, 44, 1
    w = a.width + b.width + gap + 4 * border
    h = max(a.height, b.height) + label_h + 2 * border
    canvas = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 28)
    x = 0
    for img, tag in ((a, "(a)"), (b, "(b)")):
        draw.rectangle([x, 0, x + img.width + 2 * border - 1, img.height + 2 * border - 1], outline="#9A9A9A")
        canvas.paste(img, (x + border, border))
        tw = draw.textlength(tag, font=font)
        draw.text(
            (x + (img.width + 2 * border - tw) / 2, img.height + 2 * border + 6),
            tag,
            fill="#222222",
            font=font,
        )
        x += img.width + 2 * border + gap
    save(canvas, OUT / name)


def crop(dst: str, src: str, box: tuple[int, int, int, int], width_cm: float) -> None:
    img = Image.open(SHOTS / src).convert("RGB").crop(box)
    dpi = round(img.width / (width_cm / 2.54), 1)
    img.save(OUT / dst, optimize=True, dpi=(dpi, dpi))


def main() -> None:
    pair()
    for dst, (src, box, width_cm) in CROPS.items():
        crop(dst, src, box, width_cm)
    for dst, src in COPIES.items():
        path = SHOTS / src
        if path.stat().st_size > LIMIT:
            save(Image.open(path).convert("RGB"), OUT / dst)
        else:
            shutil.copyfile(path, OUT / dst)
    for f in [PAIR[0], *COPIES, *CROPS]:
        p = OUT / f
        with Image.open(p) as im:
            print(f"{f}: {im.size[0]}x{im.size[1]} px, {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

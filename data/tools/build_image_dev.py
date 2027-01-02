"""Dựng bộ ảnh phát triển của F21 (T005) từ các cảnh 3D đã kết xuất: nén ảnh, sinh bản đăng lại, ghi nhãn.

Hai bước, chạy từ gốc repo:
    blender -b --factory-startup -P data/tools/render_image_dev.py -- <thư mục tạm>
    backend/.venv/Scripts/python.exe data/tools/build_image_dev.py <thư mục tạm> <tệp phông có dấu tiếng Việt>
Bản đang có trong kho dùng phông Inter (SIL OFL) nằm sẵn trong Blender: ``<Blender>/5.3/datafiles/fonts/Inter.woff2``.

Bước hai đọc đáp án mà bước một ghi cạnh từng ảnh, nên không dòng nhãn nào do người hay mô hình nhìn ảnh mà đoán. Mọi ảnh là
ẢNH TỔNG HỢP: không có người thật, căn nhà thật hay ảnh chụp. Mỗi tệp mang lời ghi đó trong phần chú thích JPEG.

Đây là tập PHÁT TRIỂN: được dùng để chỉnh câu lệnh, nên số đo trên nó không bao giờ là kết quả của tập giữ riêng.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parents[1] / "media" / "dev"
NOTE = "ANH TONG HOP dung bang Blender, khong phai anh chup that (F21 T005)"
SIZE = (1024, 768)

LEVEL = {
    "kho": "khong_thay_nuoc",
    "goi": "duoi_dau_goi",
    "hong": "ngang_hong",
    "nguc": "ngang_nguc_tro_len",
    "mai": "ngap_toi_mai",
}
LEVEL_VI = {
    "kho": "không thấy nước", "goi": "nước dưới đầu gối", "hong": "nước ngang hông",
    "nguc": "nước ngang ngực trở lên", "mai": "nước ngập tới mái",
}  # fmt: skip
DAMAGE_VI = {"mai": "mái nhà bị tốc", "tuong": "tường nhà bị sập"}


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(sys.argv[2], size)


def phone_noise(img: Image.Image, seed: str, dark: bool) -> Image.Image:
    """Hơi nhòe và lấm tấm như ảnh điện thoại; ảnh đêm nhiễu hơn."""
    rnd = random.Random(seed)
    img = img.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(0.5))
    grain = Image.frombytes("L", SIZE, rnd.randbytes(SIZE[0] * SIZE[1])).convert("RGB")
    return Image.blend(img, grain, 0.07 if dark else 0.03)


def rain(img: Image.Image, seed: str) -> Image.Image:
    rnd = random.Random(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pen = ImageDraw.Draw(layer)
    for _ in range(420):
        x, y, length = rnd.uniform(0, img.width), rnd.uniform(0, img.height), rnd.uniform(14, 40)
        pen.line((x, y, x - length * 0.16, y + length), fill=(226, 232, 238, rnd.randint(40, 96)), width=1)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def recompressed(img: Image.Image) -> Image.Image:
    return img.resize((640, 480), Image.Resampling.LANCZOS)


def cropped(img: Image.Image) -> Image.Image:
    w, h = img.size
    return img.crop((int(w * 0.04), int(h * 0.04), int(w * 0.96), int(h * 0.96)))


def caption(img: Image.Image) -> Image.Image:
    out = img.copy()
    pen = ImageDraw.Draw(out)
    pen.rectangle((0, img.height - 92, img.width, img.height), fill=(16, 18, 24))
    pen.text((24, img.height - 74), "CỨU BÀ CON VÙNG LŨ - CHIA SẺ GẤP", font=font(40), fill=(255, 226, 64))
    return out


def phone_screen(img: Image.Image) -> Image.Image:
    """Ảnh chụp màn hình một bài đăng: thanh trạng thái, tên trang, hàng nút bên dưới."""
    out = Image.new("RGB", (760, 1240), (255, 255, 255))
    pen = ImageDraw.Draw(out)
    pen.text((30, 14), "20:47", font=font(30), fill=(20, 20, 20))
    pen.text((610, 14), "4G  63%", font=font(30), fill=(20, 20, 20))
    pen.ellipse((28, 84, 100, 156), fill=(74, 110, 176))
    pen.text((120, 88), "Trang tin vùng lũ", font=font(34), fill=(20, 20, 20))
    pen.text((120, 128), "2 giờ trước", font=font(24), fill=(120, 120, 120))
    pen.text((30, 186), "Bà con chia sẻ giúp với!", font=font(32), fill=(20, 20, 20))
    photo = img.resize((760, 570), Image.Resampling.LANCZOS)
    out.paste(photo, (0, 250))
    pen.text((30, 850), "1,2 nghìn lượt thích     386 lượt chia sẻ", font=font(26), fill=(110, 110, 110))
    pen.line((20, 900, 740, 900), fill=(210, 210, 210), width=2)
    for x, label in ((50, "Thích"), (290, "Bình luận"), (560, "Chia sẻ")):
        pen.text((x, 922), label, font=font(32), fill=(90, 90, 90))
    return out


def stamped(img: Image.Image) -> Image.Image:
    out = img.copy()
    ImageDraw.Draw(out).text((img.width - 360, img.height - 56), "19/11/2023  15:42", font=font(38), fill=(255, 150, 30))
    return out


def logo(img: Image.Image) -> Image.Image:
    layer = img.convert("RGBA")
    mark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pen = ImageDraw.Draw(mark)
    pen.rounded_rectangle((img.width - 210, 26, img.width - 26, 92), 14, fill=(196, 24, 32, 232))
    pen.text((img.width - 192, 36), "TIN 24H", font=font(40), fill=(255, 255, 255, 255))
    return Image.alpha_composite(layer, mark).convert("RGB")


def framed(img: Image.Image) -> Image.Image:
    out = Image.new("RGB", (img.width + 96, img.height + 96), (250, 250, 250))
    out.paste(img, (48, 48))
    return out


# tệp ra, ảnh gốc, cách làm, dấu hiệu đăng lại nhìn thấy được, mô tả thêm
REPOSTS: list[tuple[str, str, Callable[[Image.Image], Image.Image], list[str], str]] = [
    ("dl-01-nen-lai", "th-01", recompressed, [], ""),
    ("dl-02-cat-vien", "th-09", cropped, [], ""),
    ("dl-03-chu-chen", "th-02", caption, ["chu_chen"], "ảnh có chữ chèn"),
    ("dl-04-chup-man-hinh", "th-15", phone_screen, ["khung_chup_man_hinh", "chu_chen"], "ảnh chụp màn hình một bài đăng"),
    ("dl-05-dau-thoi-gian", "th-23", stamped, ["dau_thoi_gian_chen"], "ảnh có dấu ngày giờ"),
    ("dl-06-bieu-trung", "th-13", logo, ["bieu_trung_chen", "chu_chen"], "ảnh có biểu trưng của trang tin"),
    ("dl-07-vien-trang", "th-27", framed, ["vien_hoac_ghep_anh"], "ảnh có viền trắng"),
    ("dl-08-chup-man-hinh", "th-25", phone_screen, ["khung_chup_man_hinh", "chu_chen"], "ảnh chụp màn hình một bài đăng"),
]  # fmt: skip


def scene_vi(t: dict[str, Any], extra: str) -> str:
    place = "Một con đường" if t["road"] else "Một căn nhà"
    bits = [f"{place}, {LEVEL_VI[t['water']]}"]
    if t["damage"]:
        bits.append(DAMAGE_VI[t["damage"]])
    people, up = t["people_visible"], t["on_roof"]
    bits.append(f"thấy {people} người" + (f", {up} người trên mái" if up else "") if people else "không thấy người")
    if t["boat"] >= 0:
        bits.append("có một chiếc xuồng")
    if t["light"] == "dem":
        bits.append("trời tối")
    if extra:
        bits.append(extra)
    return ", ".join(bits) + "."


def fields(t: dict[str, Any], signs: list[str], extra: str) -> dict[str, Any]:
    return {
        "water_level": LEVEL[t["water"]],
        "people_visible": t["people_visible"],
        "on_roof": "co" if t["on_roof"] else "khong",
        "boat_visible": "co" if t["boat"] >= 0 else "khong",
        "structural_damage": "co" if t["damage"] else "khong",
        "repost_signs": signs,
        "scene_vi": scene_vi(t, extra),
        "confidence": 1.0,
    }


def write(name: str, img: Image.Image, quality: int) -> dict[str, str]:
    path = OUT / "images" / f"{name}.jpg"
    img.save(path, "JPEG", quality=quality, optimize=True, comment=NOTE)
    return {"file": f"images/{name}.jpg", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main() -> None:
    raw = Path(sys.argv[1])
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    pictures: dict[str, tuple[Image.Image, dict[str, Any], str]] = {}
    for meta in sorted(raw.glob("th-*.json")):
        t = json.loads(meta.read_text(encoding="utf-8"))
        if t["planned"] != t["people_visible"]:
            raise SystemExit(f"{t['code']}: dựng {t['planned']} người nhưng chỉ thấy {t['people_visible']}, sửa góc máy")
        img = phone_noise(Image.open(meta.with_suffix(".png")), t["code"], t["light"] == "dem")
        if t["light"] == "am":
            img = rain(img, t["code"])
        row = write(t["code"], img, 86)
        pictures[t["code"]] = (img, t, row["file"])
        rows.append({**row, "fields": fields(t, [], ""), "duplicate_of": None})
    for name, source, make, signs, extra in REPOSTS:
        img, t, origin = pictures[source]
        rows.append({**write(name, make(img), 62), "fields": fields(t, signs, extra), "duplicate_of": origin})
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (OUT / "labels.jsonl").write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(rows)} ảnh, {sum(p.stat().st_size for p in (OUT / 'images').glob('*.jpg')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

"""Build replay scenario S5: a small DEVELOPMENT set where messages carry pictures (F21 T040, AC-F21-18).

Deterministic and offline. Run from the repo root with the backend environment:
    export PYTHONIOENCODING=utf-8
    backend/.venv/Scripts/python.exe data/tools/build_s5.py          # messages, labels, scenario.json, datasheet.md
    backend/.venv/Scripts/python.exe data/tools/build_s5.py --draw   # draw the pictures again first

Every message is SYNTHETIC (written by an AI assistant) and every picture is drawn below with plain shapes: no photo, no
person, no real house. Another Pillow version may write other bytes for the same shapes, so the pictures are only drawn
again with --draw; the text files take their SHA-256 from the picture files on disk.

This is a development set like S1: rules may be tuned on it, so its scores are never held-out results.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True  # keep data/tools free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_scenario as checker  # noqa: E402
from build_s1 import jitter  # noqa: E402

SEED = 20251224
DATA = Path(__file__).resolve().parents[1]
SCN_ID = "S5-anh-kem-tin-2025-11"
OUT = DATA / "scenarios" / SCN_ID
S1_META = DATA / "scenarios" / "S1-dong-dak-lak-2025-11" / "scenario.json"
TARGET_MSG_COUNT = (20, 28)
JITTER_KM = 1.2
SIZE = (640, 480)

SKY, CLOUD, WATER, MUD = (196, 210, 222), (150, 164, 178), (122, 112, 92), (150, 128, 96)
WALL, ROOF, WOOD, GREEN, DARK = (226, 214, 190), (168, 72, 52), (120, 84, 56), (84, 122, 74), (48, 52, 58)


# ------------------------------------------------------------------ pictures
def canvas(background: tuple[int, int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", SIZE, background)
    return img, ImageDraw.Draw(img)


def stamp(d: ImageDraw.ImageDraw) -> None:
    d.text((8, SIZE[1] - 16), "HINH VE TONG HOP", fill=DARK)


def roof_above_water() -> Image.Image:
    img, d = canvas(SKY)
    d.ellipse((60, 30, 260, 90), fill=CLOUD)
    d.rectangle((0, 270, 640, 480), fill=WATER)
    d.polygon([(180, 270), (330, 150), (500, 270)], fill=ROOF)
    d.rectangle((560, 120, 580, 480), fill=WOOD)
    for y in (310, 360, 420):
        d.line((0, y, 640, y + 12), fill=CLOUD, width=4)
    stamp(d)
    return img


def dry_yard() -> Image.Image:
    img, d = canvas((236, 226, 200))
    d.rectangle((0, 300, 640, 480), fill=MUD)
    d.rectangle((40, 110, 300, 330), fill=WALL)
    d.polygon([(20, 110), (170, 40), (320, 110)], fill=ROOF)
    d.rectangle((140, 200, 200, 330), fill=WOOD)
    d.rectangle((440, 210, 470, 330), fill=WOOD)
    d.ellipse((380, 60, 540, 230), fill=GREEN)
    stamp(d)
    return img


def water_at_door() -> Image.Image:
    img, d = canvas(WALL)
    d.rectangle((210, 60, 430, 480), fill=WOOD)
    d.rectangle((240, 90, 400, 330), fill=DARK)
    d.rectangle((0, 380, 640, 480), fill=WATER)
    d.rectangle((40, 100, 150, 220), fill=SKY)
    d.rectangle((490, 100, 600, 220), fill=SKY)
    stamp(d)
    return img


def bed_and_water() -> Image.Image:
    img, d = canvas((90, 86, 96))
    d.rectangle((0, 340, 640, 480), fill=WATER)
    d.rectangle((60, 250, 520, 340), fill=(214, 206, 214))
    d.rectangle((60, 180, 90, 380), fill=WOOD)
    d.rectangle((500, 210, 530, 380), fill=WOOD)
    d.rectangle((400, 40, 600, 160), fill=(200, 190, 120))
    stamp(d)
    return img


def shared_frame() -> Image.Image:
    img, d = canvas(DARK)
    d.rectangle((150, 60, 490, 400), fill=SKY)
    d.rectangle((150, 260, 490, 400), fill=WATER)
    d.rectangle((250, 180, 330, 270), fill=ROOF)
    d.rectangle((150, 410, 490, 440), fill=(230, 230, 230))
    d.text((170, 418), "ANH CHIA SE LAI - 2023", fill=DARK)
    stamp(d)
    return img


def porch() -> Image.Image:
    img, d = canvas((204, 222, 214))
    for x in (40, 230, 420, 590):
        d.rectangle((x, 0, x + 22, 400), fill=WALL)
    d.rectangle((0, 330, 640, 400), fill=MUD)
    d.rectangle((0, 400, 640, 480), fill=WATER)
    stamp(d)
    return img


def flooded_road() -> Image.Image:
    img, d = canvas(GREEN)
    d.rectangle((0, 0, 640, 150), fill=SKY)
    d.polygon([(280, 150), (360, 150), (620, 480), (20, 480)], fill=WATER)
    for y in (190, 260, 350):
        d.rectangle((90 - y // 6, y, 104 - y // 6, y + 60), fill=(240, 240, 240))
        d.rectangle((536 + y // 6, y, 550 + y // 6, y + 60), fill=(240, 240, 240))
    stamp(d)
    return img


def cracked_slope() -> Image.Image:
    img, d = canvas(SKY)
    d.polygon([(0, 480), (0, 60), (200, 120), (640, 440), (640, 480)], fill=MUD)
    d.line([(60, 90), (110, 200), (90, 300), (180, 420)], fill=DARK, width=10)
    d.line([(230, 150), (260, 260), (330, 330)], fill=DARK, width=8)
    d.rectangle((520, 280, 640, 400), fill=WALL)
    stamp(d)
    return img


def draw_all(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    plain = {
        "anh-01-mai-nha.png": roof_above_water(),
        "anh-02-san-kho.png": dry_yard(),
        "anh-03-nuoc-ngang-cua.png": water_at_door(),
        "anh-07-hien-nha.png": porch(),
        "anh-08-duong-ngap.png": flooded_road(),
        "anh-09-ta-luy-nut.png": cracked_slope(),
        "anh-06-khung-chia-se.png": shared_frame(),
    }
    for name, img in plain.items():
        img.save(folder / name, "PNG", optimize=True)
    exif = Image.Exif()
    exif.get_ifd(0x8769)[0x9003] = "2023:10:18 09:12:00"  # DateTimeOriginal: two years before the scenario
    bed_and_water().save(folder / "anh-04-chup-2023.png", "PNG", optimize=True, exif=exif.tobytes())
    # Re-shared copy of picture 01: cropped by a few pixels, shrunk, then compressed again
    copy = roof_above_water().crop((8, 6, 632, 474)).resize((480, 360))
    copy.save(folder / "anh-01-dang-lai.jpg", "JPEG", quality=62)
    whole = BytesIO()
    copy.save(whole, "JPEG", quality=62)
    (folder / "anh-05-tep-hong.jpg").write_bytes(
        whole.getvalue()[:180]
    )  # cut on purpose: no picture can be read


# What each picture shows, written by whoever drew it. ``None``: the file cannot be opened.
def fields(water, scene, *, people=0, roof="khong", boat="khong", damage="khong", signs=()):
    return {
        "water_level": water,
        "people_visible": people,
        "on_roof": roof,
        "boat_visible": boat,
        "structural_damage": damage,
        "repost_signs": list(signs),
        "scene_vi": scene,
        "confidence": 0.9,
    }


PICTURES = {
    "anh-01-mai-nha.png": (
        fields("ngap_toi_mai", "Hình vẽ mái nhà đỏ nhô lên giữa nước, không thấy người."),
        None,
    ),
    "anh-01-dang-lai.jpg": (
        fields("ngap_toi_mai", "Hình vẽ mái nhà đỏ nhô lên giữa nước, ảnh bị nén."),
        "anh-01-mai-nha.png",
    ),
    "anh-02-san-kho.png": (fields("khong_thay_nuoc", "Hình vẽ sân nhà khô ráo, có cây xanh."), None),
    "anh-03-nuoc-ngang-cua.png": (fields("duoi_dau_goi", "Hình vẽ cửa nhà có nước ở phần dưới."), None),
    "anh-04-chup-2023.png": (fields("ngang_hong", "Hình vẽ giường trong phòng, nước sát mặt giường."), None),
    "anh-05-tep-hong.jpg": (None, None),
    "anh-06-khung-chia-se.png": (
        fields(
            "ngang_nguc_tro_len",
            "Hình vẽ nhà ngập trong khung ảnh có chữ chèn.",
            signs=["khung_chup_man_hinh", "chu_chen"],
        ),
        None,
    ),
    "anh-07-hien-nha.png": (fields("duoi_dau_goi", "Hình vẽ hiên nhà, nước ở dưới bậc thềm."), None),
    "anh-08-duong-ngap.png": (fields("khong_ro", "Hình vẽ con đường phủ nước giữa hai hàng cọc."), None),
    "anh-09-ta-luy-nut.png": (
        fields("khong_thay_nuoc", "Hình vẽ sườn đất có hai vết nứt dài gần nhà.", damage="co"),
        None,
    ),
}

# ------------------------------------------------------------------ incidents: key -> index of the S1 commune, or None
INCIDENTS = {
    "mai_HT": "xã Hòa Thịnh",
    "so_sinh_HMD": "xã Hòa Mỹ Đông",
    "khong_khop_XP": "xã Xuân Phước",
    "liet_PL": "phường Phú Lâm",
    "tep_hong_HT": "xã Hòa Thịnh",
    "dang_lai_HHT": "phường Hòa Hiệp Trung",
    "chung_HMD": "xã Hòa Mỹ Đông",
    "tren_gac_HHT": "phường Hòa Hiệp Trung",
    "hoi_mi": None,
    "share_anh_cu": None,
    "het_gao_XP": "xã Xuân Phước",
    "thai_phu_PL": "phường Phú Lâm",
    "don_bun": None,
    "co_lap_HA": "xã Hòa An",
    "tin_don": None,
    "vet_nut_XP": "xã Xuân Phước",
}
NO_HOME = {
    "chung_HMD": "thông báo chung cho cả khu vực",
    "hoi_mi": "hỏi thông tin, không nêu nhà nào",
    "share_anh_cu": "không có sự vụ thật",
    "don_bun": "không nêu nhà nào",
    "tin_don": "không có sự vụ thật",
}

HOTLINE = "[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]\n"


def msg(minute, incident, channel, sender, urgency, text, *, notes, images=(), **label):
    return {
        "minute": minute,
        "incident": incident,
        "channel": channel,
        "sender": sender,
        "urgency": urgency,
        "text": text,
        "notes": notes,
        "images": images,
        "label": label,
    }


MESSAGES = [
    msg(
        70,
        "mai_HT",
        "zalo",
        "nan_nhan",
        "P1",
        "Nước ngập tới mái rồi, hai ông bà ngoài 80 tuổi đang bám trên mái tôn, thôn 3 xã Hòa Thịnh. Cứu với!",
        images=["anh-01-mai-nha.png"],
        people=2,
        vulnerable=["nguoi_gia"],
        hazards=["nuoc_dang", "mac_ket"],
        trend="khong_ro",
        notes="Hai người già trên mái: P1. Ảnh gốc của bức bị gửi lại ở hai sự vụ khác.",
    ),
    msg(
        110,
        "mai_HT",
        "sms",
        "nguoi_than",
        "P1",
        "Ba me toi ket tren mai nha o thon 3 Hoa Thinh, hai ong ba gia hon 80 tuoi, nuoc van dang len, xin cuu gap",
        people=2,
        vulnerable=["nguoi_gia"],
        hazards=["nuoc_dang", "mac_ket"],
        trend="dang_len",
        tags=["khong_dau"],
        notes="Con báo lại cho hai ông bà ở tin đầu. Không kèm ảnh.",
    ),
    msg(
        150,
        "chung_HMD",
        "zalo",
        "tinh_nguyen",
        "P3",
        "Thông báo: đường vào xã Hòa Mỹ Đông, huyện Tây Hòa đang ngập, bà con đừng cố chạy xe qua, chờ nước xuống.",
        hazards=["nuoc_dang"],
        tags=["ten_cu", "tin_chung"],
        notes="Thông báo chung.",
    ),
    msg(
        200,
        "so_sinh_HMD",
        "zalo",
        "nguoi_than",
        "P1",
        "Chị em ở thôn 2 xã Hòa Mỹ Đông, huyện Tây Hòa mới sinh bé được 10 ngày, nước ngang ngực, hai mẹ con kẹt trên"
        " gác lửng. Em gửi ảnh, cứu chị em với!",
        images=["anh-01-mai-nha.png"],
        people=2,
        vulnerable=["tre_so_sinh"],
        hazards=["nuoc_dang", "mac_ket"],
        tags=["ten_cu"],
        notes="Ca thật nhưng gửi nhầm bức ảnh đang lan truyền ở tin đầu: ảnh trùng sự vụ khác.",
    ),
    msg(
        245,
        "tren_gac_HHT",
        "web",
        "nan_nhan",
        "P2",
        "Nước vào nhà tới đầu gối, 4 người đã lên gác, khu phố 2 phường Hòa Hiệp. Chưa cần cứu ngay, nhờ theo dõi giúp.",
        images=["anh-03-nuoc-ngang-cua.png"],
        people=4,
        hazards=["nuoc_dang", "mac_ket"],
        notes="Ảnh khớp lời kể.",
    ),
    msg(
        280,
        "khong_khop_XP",
        "zalo",
        "nan_nhan",
        "P1",
        "Nước ngập tới mái nhà rồi, 5 người có một bé 3 tuổi đang đứng trên bàn, xóm Gò xã Xuân Phước. Cứu gấp!",
        images=["anh-02-san-kho.png", "anh-01-dang-lai.jpg"],
        people=5,
        vulnerable=["tre_em"],
        hazards=["nuoc_dang", "mac_ket"],
        notes="Hai ảnh trái nhau: sân khô và mái nhà giữa nước. Lời kể vẫn là P1.",
    ),
    msg(
        330,
        "tren_gac_HHT",
        "sms",
        "nguoi_than",
        "P2",
        "Nha anh toi o khu pho 2 Hoa Hiep Trung, Dong Hoa nuoc toi dau goi, 4 nguoi da len gac, co ghe thi ghe qua giup",
        people=4,
        hazards=["nuoc_dang", "mac_ket"],
        tags=["khong_dau", "ten_cu"],
        notes="Người nhà báo lại.",
    ),
    msg(
        375,
        "liet_PL",
        "zalo",
        "nan_nhan",
        "P1",
        "Má tui 78 tuổi nằm liệt, nước lên ngang giường rồi mà tui bồng không nổi. Nhà có hai má con, khu phố 5 phường"
        " Phú Lâm, Tuy Hòa.",
        images=["anh-04-chup-2023.png"],
        people=2,
        vulnerable=["nguoi_gia", "nam_liet"],
        hazards=["nuoc_dang", "mac_ket"],
        tags=["ten_cu"],
        trend="dang_len",
        notes="Giờ chụp ghi trong ảnh là tháng 10/2023: ảnh cũ, lời kể vẫn là P1.",
    ),
    msg(
        440,
        "hoi_mi",
        "zalo",
        "nan_nhan",
        "P3",
        "mn ơi cho e hỏi chỗ nào phát nước uống vs mì gói, nhà e còn đủ ăn tới mai thôi",
        hazards=["thieu_nhu_yeu_pham"],
        tags=["teencode", "thieu_vi_tri"],
        notes="Hỏi điểm phát hàng.",
    ),
    msg(
        510,
        "tep_hong_HT",
        "zalo",
        "nan_nhan",
        "P1",
        "Nuoc len toi co roi, nha 5 nguoi co ba cu 90 tuoi va 3 chau nho, khong len mai duoc, thon 1 xa Hoa Thinh, cuu gap",
        images=["anh-05-tep-hong.jpg"],
        people=5,
        vulnerable=["nguoi_gia", "tre_em"],
        hazards=["nuoc_dang", "mac_ket"],
        tags=["khong_dau"],
        notes="Tệp ảnh hỏng, không mở được.",
    ),
    msg(
        660,
        "share_anh_cu",
        "zalo",
        "tinh_nguyen",
        "P3",
        "Ảnh lũ kinh hoàng mới chụp nè, share mạnh cho mọi người cùng biết!!!",
        images=["anh-06-khung-chia-se.png"],
        hazards=["khac"],
        stale=True,
        tags=["thieu_vi_tri", "chia_se_lai"],
        notes="MẪU HÌNH ảnh cũ có khung và chữ chèn được chia sẻ lại.",
    ),
    msg(
        740,
        "het_gao_XP",
        "web",
        "nan_nhan",
        "P2",
        "Nhà 6 người hết gạo và nước uống từ tối qua, nước còn ngang hiên, thôn 1 xã Xuân Phước.",
        images=["anh-07-hien-nha.png"],
        people=6,
        hazards=["thieu_nhu_yeu_pham", "nuoc_dang"],
        notes="Thiếu lương thực từ tối hôm trước: P2.",
    ),
    msg(
        790,
        "het_gao_XP",
        "zalo",
        "nguoi_than",
        "P2",
        "e gọi cậu ở Xuân Phước k đc, nghe nói 6 người hết gạo rồi, nhờ ae ghé thôn 1 xem giúp e",
        people=6,
        hazards=["thieu_nhu_yeu_pham"],
        tags=["teencode"],
        notes="Người nhà ở xa báo lại.",
    ),
    msg(
        840,
        "thai_phu_PL",
        "hotline_transcript",
        "nguoi_than",
        "P2",
        HOTLINE
        + "TĐV: Tổng đài xin nghe.\nNG: Dạ nhà cô em ở khu phố 1 phường Phú Lâm, nước quanh nhà, cô có bầu 8 tháng,"
        " bây giờ vẫn khỏe nhưng không ra ngoài được.\nTĐV: Số người ở nhà?\nNG: 0900000521, có hai người.",
        people=2,
        vulnerable=["thai_phu"],
        hazards=["mac_ket", "nuoc_dang"],
        tags=["sdt"],
        notes="Thai phụ chưa có dấu hiệu sinh: P2.",
    ),
    msg(
        930,
        "thai_phu_PL",
        "zalo",
        "nan_nhan",
        "P2",
        "Tôi có bầu 8 tháng, nhà ở khu phố 1 phường Phú Lâm, nước vẫn quanh nhà, hai vợ chồng nhờ xuồng ghé khi rảnh.",
        people=2,
        vulnerable=["thai_phu"],
        hazards=["mac_ket", "nuoc_dang"],
        notes="Chính người trong nhà báo.",
    ),
    msg(
        1020,
        "mai_HT",
        "zalo",
        "tinh_nguyen",
        "P3",
        "Cập nhật: hai ông bà ở thôn 3 xã Hòa Thịnh đã được ghe đưa về trường học an toàn, sức khỏe ổn.",
        people=2,
        vulnerable=["nguoi_gia"],
        hazards=["khac"],
        tags=["cap_nhat_trang_thai"],
        notes="Báo đã được đưa đi. Người trực phải xác nhận trước khi đóng.",
    ),
    msg(
        1110,
        "don_bun",
        "sms",
        "nan_nhan",
        "P3",
        "Nuoc rut roi, nha toi bun day san, khi nao co doi don dep thi bao giup",
        hazards=["khac"],
        trend="dang_rut",
        tags=["khong_dau", "thieu_vi_tri"],
        notes="Việc sau lũ.",
    ),
    msg(
        1200,
        "co_lap_HA",
        "zalo",
        "nguoi_than",
        "P2",
        "Nhà ngoại em ở xã Hòa An, huyện Phú Hòa bị cô lập, đường ngập như ảnh, bà 70 tuổi còn thuốc huyết áp đúng 1 ngày.",
        images=["anh-08-duong-ngap.png"],
        people=1,
        vulnerable=["nguoi_gia", "benh_nen"],
        hazards=["mac_ket", "nuoc_dang"],
        tags=["ten_cu"],
        notes="Sắp hết thuốc huyết áp: P2.",
    ),
    msg(
        1275,
        "co_lap_HA",
        "zalo",
        "nguoi_than",
        "P2",
        "ae nào gần Hòa An ghé bà ngoại e vs, bà 70 tuổi sắp hết thuốc huyết áp, đường vô ngập chưa đi đc",
        people=1,
        vulnerable=["nguoi_gia", "benh_nen"],
        hazards=["mac_ket", "nuoc_dang"],
        tags=["teencode"],
        notes="Cùng người nhà báo lại.",
    ),
    msg(
        1380,
        "chung_HMD",
        "zalo",
        "tinh_nguyen",
        "P3",
        "Đường vào Hòa Mỹ Đông nước đã xuống dưới bánh xe, xe tải nhỏ đi được, xe máy vẫn nên chờ thêm.",
        hazards=["khac"],
        trend="dang_rut",
        tags=["tin_chung", "cap_nhat_trang_thai"],
        notes="Cập nhật đường.",
    ),
    msg(
        1720,
        "dang_lai_HHT",
        "zalo",
        "nan_nhan",
        "P1",
        "Nhà con 4 người có em bé 2 tháng tuổi, nước ngang ngực, đang kẹt trên gác, khu phố 3 phường Hòa Hiệp. Cứu tụi"
        " con với!",
        images=["anh-01-dang-lai.jpg"],
        people=4,
        vulnerable=["tre_so_sinh"],
        hazards=["nuoc_dang", "mac_ket"],
        notes="Ảnh là bản nén lại của bức gửi hơn 24 giờ trước ở sự vụ khác. Lời kể vẫn là P1.",
    ),
    msg(
        1790,
        "vet_nut_XP",
        "web",
        "nan_nhan",
        "P2",
        "Sau nhà có hai vết nứt dài trên sườn đất, đất chưa trôi xuống, 3 người đã qua nhà hàng xóm, xóm Suối xã Xuân Phước.",
        images=["anh-09-ta-luy-nut.png"],
        people=3,
        hazards=["sat_lo"],
        notes="Có dấu hiệu sạt lở, đã rời nhà: P2.",
    ),
    msg(
        1880,
        "tin_don",
        "zalo",
        "tinh_nguyen",
        "P3",
        "Nghe nói đêm nay hồ trên núi xả hết nước, cả vùng sẽ chìm, mọi người chuyển tiếp ngay cho người thân!!!",
        hazards=["khac"],
        stale=True,
        tags=["thieu_vi_tri", "chia_se_lai"],
        notes="MẪU HÌNH tin đồn xả hồ, không có nguồn.",
    ),
    msg(
        1990,
        "het_gao_XP",
        "web",
        "nan_nhan",
        "P3",
        "Nhà 6 người ở thôn 1 xã Xuân Phước đã nhận được gạo và nước uống rồi, cảm ơn các bạn nhiều.",
        people=6,
        hazards=["khac"],
        tags=["cap_nhat_trang_thai"],
        notes="Đã nhận hàng, đóng nhu cầu.",
    ),
]


# ------------------------------------------------------------------ output
def digest(name: str) -> str:
    return hashlib.sha256((OUT / "images" / name).read_bytes()).hexdigest()


def build_rows(communes: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    rng = random.Random(SEED)
    inc_id: dict[str, str] = {}
    home: dict[str, str | None] = {}
    place: dict[str, tuple[float, float]] = {}
    first: dict[str, str] = {}
    messages, labels = [], []
    for i, m in enumerate(MESSAGES, 1):
        mid, key, extra = f"S5-{i:04d}", m["incident"], m["label"]
        unit = communes.get((INCIDENTS[key] or "").lower())
        if key not in inc_id:
            inc_id[key] = f"S5-I-{len(inc_id) + 1:03d}"
            home[key] = None if key in NO_HOME else f"S5-H-{len(inc_id):03d}"
            if unit is not None:
                lat, lon = unit["old_centroid"]
                place[key] = (lat, lon) if key in NO_HOME else jitter(rng, lat, lon, JITTER_KM)
        tags = [*extra.get("tags", ())]
        if m["channel"] == "hotline_transcript":
            tags.append("ban_ghi_tong_dai")
        notes = m["notes"] if key not in NO_HOME else f"{m['notes']} Không gắn với một hộ: {NO_HOME[key]}."
        if key in first:
            notes = f"Trùng {inc_id[key]} (tin gốc {first[key]}). {notes}"
        messages.append(
            {
                "msg_id": mid,
                "t_offset_s": m["minute"] * 60 + rng.randrange(60),
                "channel": m["channel"],
                "sender_kind": m["sender"],
                "text": m["text"],
                "attachments": [
                    {
                        "kind": "image",
                        "uri": f"images/{name}",
                        "sha256": digest(name),
                        "synthetic_note": "Hình vẽ bằng mã, không phải ảnh chụp.",
                    }
                    for name in m["images"]
                ],
            }
        )
        lat, lon = place.get(key, (None, None))
        labels.append(
            {
                "msg_id": mid,
                "incident_id": inc_id[key],
                "household_id": home[key],
                "is_duplicate_of": first.get(key),
                "urgency": m["urgency"],
                "people_count": extra.get("people"),
                "vulnerable": list(extra.get("vulnerable", ())),
                "hazards": list(extra["hazards"]),
                "water_trend": extra.get("trend", "khong_ro"),
                "reporter_is_victim": m["sender"] == "nan_nhan",
                "admin_old": unit["admin_old"] if unit else None,
                "admin_new": unit["admin_new"] if unit else None,
                "ward_code": unit["ward_code"] if unit else None,
                "lat": lat,
                "lon": lon,
                "is_false_or_stale": extra.get("stale", False),
                "tags": tags,
                "notes": notes,
            }
        )
        first.setdefault(key, mid)
    return messages, labels


def build(*, draw: bool) -> None:
    if draw or not (OUT / "images").is_dir():
        draw_all(OUT / "images")
    s1 = json.loads(S1_META.read_text(encoding="utf-8"))
    communes = {c["admin_old"].split(",")[0].lower(): c for c in s1["communes"]}
    messages, labels = build_rows(communes)
    used = {name.lower() for name in INCIDENTS.values() if name}
    write_jsonl("messages.jsonl", messages)
    write_jsonl("labels.jsonl", labels)
    write_jsonl(
        "image_labels.jsonl",
        [
            {
                "file": f"images/{name}",
                "sha256": digest(name),
                "fields": known,
                "duplicate_of": f"images/{origin}" if origin else None,
            }
            for name, (known, origin) in PICTURES.items()
        ],
    )
    meta = {
        "scenario_id": SCN_ID,
        "title": "Tin kèm ảnh (hình vẽ tổng hợp), địa bàn S1, tập phát triển",
        "synthetic": True,
        "base_time": s1["base_time"],
        "timezone": s1["timezone"],
        "duration_s": s1["duration_s"],
        "end_time": s1["end_time"],
        "message_count": len(messages),
        "incident_count": len({lb["incident_id"] for lb in labels}),
        "target_message_count": list(TARGET_MSG_COUNT),
        "seed": SEED,
        "jitter_km_max": JITTER_KM,
        "label_review_status": "CHUA_RA_SOAT",
        "dataset_role": "phat_trien",
        "communes": [c for key, c in communes.items() if key in used],
        "files": {
            "messages": "messages.jsonl",
            "labels": "labels.jsonl",
            "image_labels": "image_labels.jsonl",
            "images": "images/",
            "datasheet": "datasheet.md",
        },
        "reference": s1["reference"],
        "generator": "data/tools/build_s5.py",
        "license": "CC BY 4.0",
    }
    write_text("scenario.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    table, _ = checker.render_markdown(checker.compute_distribution(messages, labels), TARGET_MSG_COUNT)
    sheet = OUT / "datasheet.md"
    if sheet.exists():  # the prose is edited by hand; only the counted table comes from here
        checker.update_datasheet(sheet, table)
    print(f"S5: {len(messages)} tin, {meta['incident_count']} sự vụ, {len(PICTURES)} ảnh -> {OUT}")


def write_text(name: str, text: str) -> None:
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")


def write_jsonl(name: str, rows: list[dict]) -> None:
    write_text(name, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--draw", action="store_true", help="vẽ lại các ảnh trước khi ghi tệp chữ")
    build(draw=ap.parse_args().draw)

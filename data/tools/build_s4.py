"""Build replay scenario S4 (record urban rain flooding in Hà Nội, 29/9 evening to 1/10/2025).

Deterministic: the same package version and seed always give the same files. Offline.

Run from the repo root, with the backend environment:
    export PYTHONIOENCODING=utf-8
    backend/.venv/Scripts/python.exe data/tools/build_s4.py
    backend/.venv/Scripts/python.exe data/tools/build_s4.py --check

Every message text below is SYNTHETIC. It was written by an AI assistant following reported *patterns* of the
real event (see datasheet.md); it is not a real person's message and does not depict an identifiable victim.
Phones use the 0900000xxx convention only. This scenario is held out: do not tune rules on it.

Outputs, all inside data/scenarios/S4-ngap-ha-noi-2025-09/:
    messages.jsonl, labels.jsonl, scenario.json, datasheet.md, households.json
    reference/{teams.json,flood_zones.geojson,admin_aliases.csv}
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

import cuunan.geo.admin  # noqa: F401  (installs ascii_fold and turns the package's online geocoder off)
from vietnamadminunits import convert_address, parse_address

sys.dont_write_bytecode = True  # keep data/tools free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_scenario as checker  # noqa: E402
from build_s1 import TAG_ORDER, jitter, lower_first, safe_uuid4, strip_accents  # noqa: E402
from build_s2 import call, write_json, write_text  # noqa: E402

SEED = 20250930
DATA = Path(__file__).resolve().parents[1]
SCN_ID = "S4-ngap-ha-noi-2025-09"
OUT = DATA / "scenarios" / SCN_ID
REF = OUT / "reference"
TZ = timezone(timedelta(hours=7))
BASE_TIME = datetime(2025, 9, 29, 20, 0, 0, tzinfo=TZ)
DURATION_S = 46 * 3600
TARGET_MSG_COUNT = (100, 110)
PKG_VERSION = version("vietnamadminunits")
# Held out. The evaluator only knows phat_trien, hieu_chuan, giu_rieng and reads any other value as phat_trien.
DATASET_ROLE = "giu_rieng"

# ------------------------------------------------------------------ geography
# Old (pre 1/7/2025) units, all real. The event is AFTER the reform, but people still say the old ward and district.
# key -> (address, jitter radius in km: inner-city wards are small)
COMMUNES: dict[str, tuple[str, float]] = {
    "OCD": ("phường Ô Chợ Dừa, quận Đống Đa, thành phố Hà Nội", 0.4),
    "KL": ("phường Kim Liên, quận Đống Đa, thành phố Hà Nội", 0.3),
    "LT": ("phường Láng Thượng, quận Đống Đa, thành phố Hà Nội", 0.4),
    "TQ": ("phường Thịnh Quang, quận Đống Đa, thành phố Hà Nội", 0.3),
    "NC": ("phường Nhân Chính, quận Thanh Xuân, thành phố Hà Nội", 0.4),
    "TXT": ("phường Thanh Xuân Trung, quận Thanh Xuân, thành phố Hà Nội", 0.4),
    "KD": ("phường Khương Đình, quận Thanh Xuân, thành phố Hà Nội", 0.4),
    "YH": ("phường Yên Hòa, quận Cầu Giấy, thành phố Hà Nội", 0.5),
    "DVH": ("phường Dịch Vọng Hậu, quận Cầu Giấy, thành phố Hà Nội", 0.5),
    "MD2": ("phường Mỹ Đình 2, quận Nam Từ Liêm, thành phố Hà Nội", 0.5),
    "DT": ("phường Đức Thắng, quận Bắc Từ Liêm, thành phố Hà Nội", 0.4),
    "PT": ("phường Phú Thượng, quận Tây Hồ, thành phố Hà Nội", 0.6),
    "TK": ("phường Thụy Khuê, quận Tây Hồ, thành phố Hà Nội", 0.4),
    "BU": ("phường Bưởi, quận Tây Hồ, thành phố Hà Nội", 0.4),
    "LG": ("phường Liễu Giai, quận Ba Đình, thành phố Hà Nội", 0.3),
    "TT": ("xã Tân Triều, huyện Thanh Trì, thành phố Hà Nội", 0.6),
    "PL": ("phường Phúc La, quận Hà Đông, thành phố Hà Nội", 0.5),
    "BK": ("phường Bách Khoa, quận Hai Bà Trưng, thành phố Hà Nội", 0.3),
    "DN": ("phường Đồng Nhân, quận Hai Bà Trưng, thành phố Hà Nội", 0.3),
    "VTY": ("phường Vĩnh Tuy, quận Hai Bà Trưng, thành phố Hà Nội", 0.5),
    "HL": ("phường Hoàng Liệt, quận Hoàng Mai, thành phố Hà Nội", 0.7),
    "DK": ("phường Đại Kim, quận Hoàng Mai, thành phố Hà Nội", 0.6),
    "TM": ("phường Tân Mai, quận Hoàng Mai, thành phố Hà Nội", 0.3),
    "AK": ("xã An Khánh, huyện Hoài Đức, thành phố Hà Nội", 1.0),
}
BBOX = (20.90, 21.13, 105.66, 105.92)  # lat_min, lat_max, lon_min, lon_max

# Old district names, matched on accent-stripped lowercase text. Since 1/7/2025 most of these names are also NEW wards
# or communes ("phường Đống Đa", "phường Hai Bà Trưng", "xã Thanh Trì"), streets ("đường Cầu Giấy") or old wards
# ("Thanh Xuân Trung"), so those do not count. "Nam/Bắc Từ Liêm" only exist as old districts.
_DISTRICTS = r"(?:dong da|cau giay|ba dinh|hoan kiem|hai ba trung|tay ho|hoang mai|ha dong|long bien|thanh tri|hoai duc)"
OLD_NAME_PATTERNS = [
    r"\b(?:quan|q\.|huyen|h\.)\s*(?:" + _DISTRICTS + r"|thanh xuan)\b",
    r"\b(?:nam|bac) tu liem\b",
    r"(?<!phuong )(?<!p\. )(?<!xa )(?<!duong )(?<!pho )(?<!cau )\b" + _DISTRICTS + r"\b",
    r"(?<!phuong )(?<!p\. )\bthanh xuan\b(?! (?:bac|nam|trung)\b)",
]

PHASES = [
    ("Đêm 29/9 – sáng 30/9, 20:00–08:00 (mưa suốt đêm)", 0, 12 * 3600),
    ("Sáng 30/9, 08:00–11:30 (nhiều tuyến bắt đầu ngập)", 12 * 3600, 15 * 3600 + 1800),
    ("Trưa và chiều 30/9, 11:30–17:30 (mưa to tập trung, 82 điểm ngập)", 15 * 3600 + 1800, 21 * 3600 + 1800),
    ("Tối 30/9, 17:30–24:00 (giờ tan tầm, kẹt trên đường)", 21 * 3600 + 1800, 28 * 3600),
    ("Ngày 1/10, 00:00–18:00 (nước rút dần, dọn dẹp)", 28 * 3600, DURATION_S + 1),
]


# ------------------------------------------------------------------ messages
INCIDENTS: dict[str, str | None] = {}
MESSAGES: list[dict[str, Any]] = []


def incident(key: str, where: str | None) -> None:
    """``where``: commune key (household, jittered), ``XA:<key>`` (commune centroid) or None (unknowable)."""
    if key in INCIDENTS:
        raise KeyError(f"duplicate incident {key}")
    INCIDENTS[key] = where


def msg(
    key: str,
    inc: str,
    when: str,
    channel: str,
    sender: str,
    text: str,
    urg: str,
    haz: str,
    *,
    people: int | None = None,
    vul: str = "",
    water: str = "khong_ro",
    tags: str = "",
    stale: bool = False,
    media: str | None = None,
    notes: str = "",
) -> None:
    """Add one message. ``when`` is "d/m HH:MM"; ``haz``, ``vul`` and ``tags`` are space-separated enum values."""
    if inc not in INCIDENTS:
        raise KeyError(inc)
    MESSAGES.append(
        {
            "key": key,
            "inc": inc,
            "when": when,
            "channel": channel,
            "sender": sender,
            "text": text,
            "urg": urg,
            "haz": haz.split(),
            "people": people,
            "vul": vul.split(),
            "water": water,
            "tags": tags.split(),
            "stale": stale,
            "media": media,
            "notes": notes,
        }
    )


OPENING = "Tổng đài cứu nạn nghe đây ạ."

# Hand-written message data: keep the compact layout.
# fmt: off

# --- Đêm 29/9 sang sáng 30/9: mưa suốt đêm ----------------------------------
incident("nhac_to", None)
msg("a01", "nhac_to", "29/9 20:40", "zalo", "tinh_nguyen",
    "Tổ dân phố nhắc các nhà trong ngõ: đài báo mưa to cả đêm. Xe máy để sân trũng thì dắt lên hè, ổ điện sát nền thì "
    "rút phích trước khi ngủ. Nhà nào có người già ở tầng 1 nhớ để điện thoại đổ chuông.",
    "P3", "khac", tags="tin_chung thieu_vi_tri",
    notes="Lời nhắc chung, không phải yêu cầu.")

incident("tt_xe", "TT")
msg("b01", "tt_xe", "29/9 22:15", "sms", "nan_nhan",
    "Dau ngo vao lang Trieu Khuc ngap nua banh xe may roi. Mai 6h toi phai di lam, phuong co cho bom nuoc ra khong hay "
    "lai nhu tran truoc",
    "P3", "nuoc_dang", tags="khong_dau",
    notes="Hỏi việc bơm nước, không ai gặp nguy.")

incident("hl_ham", "HL")
msg("c01", "hl_ham", "30/9 00:35", "zalo", "nan_nhan",
    "Tòa nhà em bên Linh Đàm nước mưa đang bò theo dốc xuống hầm xe. Bảo vệ đang chèn bao cát. Bác nào có xe ở B2 thì "
    "tranh thủ đánh lên mặt đất luôn trong đêm nhé.",
    "P3", "nuoc_dang", water="dang_len", tags="tin_chung",
    notes="Nhắn chung cho cư dân. Sự vụ lên P1 ở {msg:c02}.")

incident("dt_tro", "DT")
msg("d01", "dt_tro", "30/9 02:10", "zalo", "nan_nhan",
    "Nửa đêm nước cống trào ngược lên từ nhà vệ sinh, hai đứa em tát không lại. Phòng trọ tầng trệt ở Đức Thắng, gần "
    "trường Mỏ. Giờ này gọi số nào thì bên thoát nước chịu xuống ạ?",
    "P3", "nuoc_dang", people=2, water="dang_len",
    notes="Hai người khỏe, tự ra ngoài được.")

incident("pl_79", "PL")
msg("e01", "pl_79", "30/9 04:30", "sms", "nguoi_than",
    "Me toi 79 tuoi o mot minh tang 1 trong ngo o Phuc La, Ha Dong, mat kem. Ba goi bao nuoc ri vao nen nha roi. Toi "
    "dang truc tren Lao Cai khong ve duoc, nho to dan pho sang ngo qua ba giup",
    "P2", "nuoc_dang", people=1, vul="nguoi_gia", water="dang_len", tags="khong_dau ten_cu",
    notes="Người già ở một mình, nước mới vào nền: P2.")

incident("kl_oxy", "KL")
msg("f01", "kl_oxy", "30/9 05:40", "zalo", "nguoi_than",
    "Bố mình phổi tắc nghẽn mãn tính, ngày nào cũng phải thở máy tạo oxy, nhà ở tập thể Kim Liên. Từ 5 giờ điện cứ "
    "chớp tắt liên tục. Nếu mất hẳn thì gọi chỗ nào mượn được bình oxy ạ?",
    "P2", "cap_cuu_y_te", people=1, vul="benh_nen",
    notes="Phụ thuộc máy tạo oxy, điện chưa mất hẳn: P2. Lên P1 ở {msg:f02}.")

incident("md2_hoi", "MD2")
msg("g01", "md2_hoi", "30/9 06:50", "zalo", "nan_nhan",
    "Mn ơi Lê Đức Thọ đoạn qua sân vận động đỡ ngập chưa, xe ga đi đc ko ạ? E phải có mặt ở cơ quan trước 8h",
    "P3", "nuoc_dang", tags="teencode",
    notes="Hỏi đường đi làm.")

incident("txt_truong", "TXT")
msg("h01", "txt_truong", "30/9 07:10", "zalo", "nan_nhan",
    "Cổng trường con mình ở Nguyễn Huy Tưởng nước đến yếm xe, ô tô quay đầu hết. Cô chủ nhiệm chưa nhắn gì. Bố mẹ nào "
    "đưa con vào được rồi thì chỉ mình lối với.",
    "P3", "nuoc_dang",
    notes="Hỏi đường. Không cùng sự vụ với {inc:qq01} dù cũng nói về trường học.")

incident("tq_xe", "TQ")
msg("i01", "tq_xe", "30/9 07:35", "sms", "nan_nhan",
    "xe chet may ngay gam cau vuot Nga Tu So, dap mai ko no. Quanh day co tiem sua nao mo som ko a, e dat bo het noi r",
    "P3", "khac", tags="khong_dau teencode",
    notes="Xe máy hỏng, người không sao.")

# --- Sáng 30/9: nhiều tuyến bắt đầu ngập ------------------------------------
incident("yh_ong", "YH")
msg("j01", "yh_ong", "30/9 08:20", "zalo", "nan_nhan",
    "Ngõ nhà mình ở Hoa Bằng nước tràn qua bậc cửa rồi, nền nhà thấp hơn mặt ngõ hai bậc. Nhà 5 người, cháu bé 8 tháng "
    "đã bế lên tầng 2, còn ông 82 tuổi đau chân leo thang chưa nổi. Có ai khỏe sang đỡ ông hộ mình một tay.",
    "P2", "nuoc_dang", people=5, vul="nguoi_gia tre_so_sinh", water="dang_len",
    notes="Có tầng 2 để trú, nước còn nông: P2 dù có người trên 80 tuổi và trẻ dưới 12 tháng.")

incident("dvh_cot", "DVH")
msg("k01", "dvh_cot", "30/9 08:45", "zalo", "tinh_nguyen",
    "Cột đèn đầu ngõ gần chỗ mình ở Dịch Vọng Hậu chắc bị rò điện, cậu giao hàng đi qua vừa giật bắn người, may có "
    "người kéo ra. Nước quanh cột sâu nửa mét. Bọn mình đang chăng dây chặn, nhờ điện lực ngắt ngay.",
    "P1", "khac nuoc_dang",
    notes="Rò điện đã làm người bị giật, nguy hiểm vẫn còn: P1 theo quy ước S4. Tình huống mô phỏng.")

incident("phan_nan", None)
msg("l01", "phan_nan", "30/9 09:00", "zalo", "nan_nhan",
    "Năm nào cũng nghe hứa hết ngập, mà mưa một đêm là ngõ thành ao. Chán chẳng buồn nói!",
    "P3", "nuoc_dang", tags="thieu_vi_tri",
    notes="Phàn nàn, không có yêu cầu nào.")

incident("bk_hoc", "BK")
msg("m01", "bk_hoc", "30/9 09:30", "zalo", "nan_nhan",
    "Ae cho hỏi chiều nay trường có cho học onl ko? Trọ e trong ngõ Tạ Quang Bửu ngập đến đầu gối, giáo trình vác hết "
    "lên giường tầng rồi =))",
    "P3", "nuoc_dang", tags="teencode",
    notes="Hỏi lịch học, người khỏe.")

incident("lt_bau", "LT")
msg("n01", "lt_bau", "30/9 09:45", "zalo", "nan_nhan",
    "Vợ em thai 39 tuần, bác sĩ hẹn mổ 2 giờ chiều nay mà gọi bốn hãng taxi đều không nhận vào Chùa Láng. Vợ chưa đau, "
    "nhưng em sợ đến giờ không ra được khỏi ngõ. Các bác chỉ em cách nào với.",
    "P2", "cap_cuu_y_te mac_ket", people=1, vul="thai_phu",
    notes="Có lịch mổ, chưa chuyển dạ: P2. Lên P1 ở {msg:n02}.")

incident("tk_cay", "TK")
msg("o01", "tk_cay", "30/9 10:00", "sms", "tinh_nguyen",
    "Cay to do chan ngo o Thuy Khue, keo dut day dien, mot dau day nam duoi nuoc. Chua ai bi sao nhung nguoi ta van loi "
    "qua. Nho ben dien xuong xem",
    "P2", "khac nuoc_dang", tags="khong_dau",
    notes="Dây điện đứt, chưa ai bị giật, chưa rõ còn điện: P2 theo quy ước S4. Ranh giới P1/P2.")

incident("tk_quan", "TK")
msg("p01", "tk_quan", "30/9 10:15", "zalo", "nan_nhan",
    "Quán phở nhà em mặt đường Thụy Khuê, nước ngập bếp, hai tủ đông ngâm hết rồi. Nhà nào có máy bơm cho thuê không, "
    "bao nhiêu em cũng lấy.",
    "P3", "nuoc_dang", notes="Thiệt hại hàng quán. Khác sự vụ với {inc:o01} cùng phường.")

incident("dk_mamnon", "DK")
msg("q01", "dk_mamnon", "30/9 10:25", "zalo", "nguoi_than",
    "Con em 3 tuổi học mầm non tư thục trong khu Kim Văn Kim Lũ. Cô vừa báo lớp tầng 1 có nước, các cô đưa cả 14 cháu "
    "lên tầng 2 chơi rồi. Em đang đi công tác ở Hải Phòng, chiều có ai tiện đường đón giúp con em không?",
    "P3", "nuoc_dang", people=14, vul="tre_em",
    notes="Trẻ có cô giáo trông, đã ở tầng 2: P3. Lên P2 ở {msg:q02}.")

incident("quang_cao", None)
msg("r01", "quang_cao", "30/9 10:40", "zalo", "tinh_nguyen",
    "Nhận kéo xe, kích nổ, hút nước bugi tận nơi, có xe ba gác chở xe máy. Làm xuyên trưa. Gọi 0900000615, giá tùy "
    "quãng đường.",
    "P3", "khac", tags="tin_chung thieu_vi_tri sdt",
    notes="Tin quảng cáo dịch vụ, không phải yêu cầu và không phải đội cứu hộ.")
msg("j02", "yh_ong", "30/9 10:50", "zalo", "nguoi_than",
    "Ông ngoại mình 82 tuổi ở ngõ Hoa Bằng, Yên Hòa, quận Cầu Giấy. Sáng mẹ mình còn kêu nước vào nhà, giờ gọi ai cũng "
    "thuê bao. Ông đi phải có người dìu. Bác nào quanh đấy sang ngó giúp mình.",
    "P2", "nuoc_dang", people=1, vul="nguoi_gia", tags="ten_cu",
    notes="Người thân báo lại, chỉ nhắc tới ông cụ; hộ có 5 người.")

incident("md2_taxi", "MD2")
msg("s01", "md2_taxi", "30/9 11:05", "sms", "nan_nhan",
    "Toi lai taxi, xe chet may vi ngap, nam ngang duong Le Duc Tho. Khach xuong loi bo het roi, nguoi khong sao. Nho "
    "canh sat giao thong cho can hay phan luong ho",
    "P3", "nuoc_dang khac", tags="khong_dau",
    notes="Xe chắn đường, người an toàn. Khác sự vụ với {inc:g01} cùng phố.")

incident("tt_cu", "TT")
msg("t01", "tt_cu", "30/9 11:10", "web", "tinh_nguyen",
    "Trong ngõ tôi ở Triều Khúc, nay là phường Thanh Liệt, có cụ bà ngoài 80 sống một mình, nhà cấp 4 thấp hơn đường. "
    "Nước mới ngang mắt cá nhưng cụ nhất quyết không sang nhà tôi ngồi tạm. Nhờ phường cử người đến khuyên cụ.",
    "P2", "nuoc_dang", people=1, vul="nguoi_gia",
    notes="Nước nông, hàng xóm có chỗ trú nhưng cụ từ chối: P2, ranh giới P1. Lên P1 ở {msg:t02}.")

# --- Trưa và chiều 30/9: mưa to tập trung, ngập diện rộng -------------------
incident("ocd_caudao", "OCD")
msg("u01", "ocd_caudao", "30/9 11:50", "sms", "nan_nhan",
    "Pho Hoang Cau nuoc ngang dui. Nha toi 4 nguoi dang khuan do len gac, khong ai om. Dien van con, cho hoi co phai "
    "dap cau dao truoc khong",
    "P3", "nuoc_dang", people=4, tags="khong_dau",
    notes="Người khỏe, có gác, hỏi về điện: P3 theo quy ước S4. Ranh giới P2/P3.")

incident("pl_locmau", "PL")
msg("w01", "pl_locmau", "30/9 12:05", "web", "nan_nhan",
    "Tôi 58 tuổi, lọc máu thứ Ba, thứ Năm, thứ Bảy, ca chiều. Nhà ở Phúc La, Hà Đông, đường 70 chỗ Viện 103 ngập, xe ôm "
    "từ chối. Bỏ ca hôm nay có sao không, hay có xe nào chở được tôi đi?",
    "P2", "cap_cuu_y_te mac_ket nuoc_dang", people=1, vul="benh_nen", tags="ten_cu",
    notes="Chưa có triệu chứng: P2. Ngày 30/9/2025 là thứ Ba. Lên P1 ở {msg:w02}.")

incident("bu_liet", "BU")
msg("x01", "bu_liet", "30/9 12:20", "zalo", "nguoi_than",
    "Bà nội em 88 tuổi liệt nửa người, nằm giường tầng 1 trong ngõ gần chợ Bưởi. Nước cách mặt đệm một gang mà vẫn "
    "nhích. Ở nhà có mỗi cô giúp việc, cầu thang xoắn không cõng nổi bà. Em kẹt ở đường Láng chưa nhúc nhích được.",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia nam_liet", water="dang_len",
    notes="Nằm liệt, trên 80 tuổi, không lên được chỗ cao: P1. Vị trí là chợ Bưởi, không phải đường Láng.")

incident("anh_cu", None)
msg("y01", "anh_cu", "30/9 12:30", "zalo", "tinh_nguyen",
    "Hà Nội hôm nay đây các bác, chèo thuyền thúng giữa phố luôn, xem ảnh mà choáng. Gửi cho bà con ở quê biết đi!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="image",
    notes="Theo người ra đề, ảnh chụp từ một trận ngập nhiều năm trước: tin sai.")
msg("e02", "pl_79", "30/9 12:40", "zalo", "tinh_nguyen",
    "Mình ở ngay ngõ trong Phúc La, vừa sang nhà bà cụ 79 tuổi rồi. Bà ngồi co chân trên ghế, nước đến ống đồng. Mình "
    "đưa bà sang phòng mình ở tầng 2, cơm nước có rồi, anh con trai trên Lào Cai cứ yên tâm.",
    "P3", "nuoc_dang", people=1, vul="nguoi_gia", tags="cap_nhat_trang_thai",
    notes="Hàng xóm đã đưa sang chỗ an toàn.")
msg("n02", "lt_bau", "30/9 12:50", "sms", "nan_nhan",
    "Vo toi o Chua Lang ra nuoc oi roi, 5 phut dau mot con. Thai 39 tuan. Xe cap cuu bao tac chua biet may gio toi. Can "
    "xe gam cao cho di vien ngay",
    "P1", "cap_cuu_y_te mac_ket", people=1, vul="thai_phu", tags="khong_dau",
    notes="Chuyển dạ, xe cấp cứu không vào được: nâng P2 lên P1.")
msg("x02", "bu_liet", "30/9 13:05", "sms", "nan_nhan",
    "Toi cham ba cu liet o Buoi, Tay Ho. Nuoc ngam dem roi, ba lanh run cam cap. Nha chi co toi voi ba, toi khong be "
    "noi len gac",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia nam_liet", water="dang_len", tags="khong_dau ten_cu",
    notes="Người chăm sóc tại chỗ báo cùng hộ.")

incident("ak_ham", "AK")
msg("z01", "ak_ham", "30/9 13:10", "hotline_transcript", "nan_nhan",
    call(OPENING,
         "Xe bảy chỗ nhà em chết máy dưới hầm chui Đại lộ Thăng Long, chỗ An Khánh, nước vào đến mặt ghế rồi!",
         "Trên xe tổng cộng bao nhiêu người ạ?",
         "Bốn. Có thằng cu 6 tuổi. Cửa tì nước không bung ra được, kính điện cũng tịt.",
         "Anh tháo tựa đầu ghế, lấy hai chấu sắt nện vào góc kính bên, đừng nện kính trước.",
         "Vâng... em nện mãi không ăn thua...",
         end="Cuộc gọi dài 52 giây rồi mất tín hiệu; đã chuyển cho lực lượng gần nhất"),
    "P1", "nuoc_dang mac_ket", people=4, vul="tre_em", water="dang_len",
    notes="Kẹt trong xe dưới hầm chui, nước đang vào: P1. Người trong xe là mô phỏng.")

incident("tq_2cu", "TQ")
msg("v01", "tq_2cu", "30/9 13:15", "sms", "nan_nhan",
    "Hai vo chong toi 76 va 74 tuoi o Thinh Quang, Dong Da. Nuoc vao nha ngang goi, bep ga hong, len gac ngoi tu sang "
    "chua an gi. Ai ban com hop mang den giup, toi gui tien",
    "P2", "nuoc_dang thieu_nhu_yeu_pham", people=2, vul="nguoi_gia", tags="khong_dau ten_cu",
    notes="Hai người già đang có chỗ trú nhưng chưa ăn: P2.")

incident("vty_dien", "VTY")
msg("aa01", "vty_dien", "30/9 13:20", "zalo", "nan_nhan",
    "Cả tổ mình bên Vĩnh Tuy mất điện từ đầu giờ chiều, không ai báo câu nào. Bác nào biết mấy giờ đóng lại thì nhắn "
    "một tiếng, tủ lạnh nhà mình đang chảy tong tong.",
    "P3", "khac",
    notes="Hỏi về mất điện. Việc mất điện ở khu này có nguồn, xem datasheet mục 2; chuyện của hộ là mô phỏng.")
msg("z02", "ak_ham", "30/9 13:25", "sms", "tinh_nguyen",
    "Ham chui Dai lo Thang Long cho An Khanh co xe 7 cho ngap gan het cua kinh, ben trong co nguoi dap cua. Ai co bua "
    "pha kinh chay lai ngay",
    "P1", "nuoc_dang mac_ket", tags="khong_dau",
    notes="Người ngoài nhìn thấy, không biết số người.")
msg("n03", "lt_bau", "30/9 13:35", "zalo", "nguoi_than",
    "Em dâu tôi sắp sinh mà kẹt trong ngõ Chùa Láng, quận Đống Đa, đau dồn dập lắm rồi. Nhà chỉ có hai vợ chồng, chú ấy "
    "cuống không biết làm gì. Có bác sĩ hay nữ hộ sinh nào ở cùng khu, xin lội sang giúp.",
    "P1", "cap_cuu_y_te mac_ket", people=2, vul="thai_phu", tags="ten_cu",
    notes="Người thân thứ hai báo cùng hộ.")

incident("dn_dotquy", "DN")
msg("bb01", "dn_dotquy", "30/9 13:40", "hotline_transcript", "nan_nhan",
    call(OPENING,
         "Bố tôi đang ăn cơm thì méo miệng, rơi đũa, nói không ra tiếng. Được nửa tiếng rồi.",
         "Chị cho em xin địa chỉ, với tuổi của ông ạ?",
         "Phường Hai Bà Trưng, ngay phố Đồng Nhân. Ông 66. Xe cấp cứu bảo kẹt ngoài phố Huế, nước trong này ngang hông.",
         "Chị để ông nằm nghiêng, đừng cho ăn uống gì, ghi lại giờ bắt đầu bị.",
         end="Thời lượng 80 giây; đã nối máy với điều phối cấp cứu"),
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=1, vul="nguoi_gia",
    notes="Dấu hiệu đột quỵ, xe cấp cứu không vào được: P1. 'Phường Hai Bà Trưng' là phường mới.")

incident("ocd_te", "OCD")
msg("cc01", "ocd_te", "30/9 13:45", "zalo", "nan_nhan",
    "Nước ngập quá ổ cắm, em chạm tay vào cửa sắt thấy tê rần. Cầu dao lại ở trong bếp, đúng chỗ sâu nhất. Nhà 3 người "
    "đang đứng cả trên cầu thang, có bé lớp 2. Em ở Ô Chợ Dừa, làm sao cắt điện từ ngoài cột được ạ?",
    "P1", "khac nuoc_dang mac_ket", people=3, vul="tre_em",
    notes="Nhà đang rò điện, muốn ra phải lội qua nước: P1 theo quy ước S4. Ranh giới P1/P2.")
msg("x03", "bu_liet", "30/9 13:50", "zalo", "tinh_nguyen",
    "Bọn mình bốn người khiêng được bà cụ liệt gần chợ Bưởi lên tầng 2 rồi, thay quần áo khô, bà uống được sữa. Báo để "
    "cháu bà đang kẹt đường khỏi lo.",
    "P3", "khac", people=1, vul="nguoi_gia nam_liet", tags="cap_nhat_trang_thai",
    notes="Đã an toàn. Chỉ người trực được hạ mức sự vụ.")
msg("c02", "hl_ham", "30/9 13:55", "zalo", "tinh_nguyen",
    "Gấp ạ: bác bảo vệ tòa em ở Linh Đàm xuống B2 dắt hộ xe, nước ập vào một lúc mà bác chưa lên. Gọi bộ đàm không "
    "thưa, đèn hầm tắt ngóm. Đội nào có đồ lặn vào ngay với!",
    "P1", "nuoc_dang mac_ket", people=1, water="dang_len",
    notes="Có người trong hầm đang ngập: nâng P3 lên P1.")
msg("bb02", "dn_dotquy", "30/9 14:00", "zalo", "nguoi_than",
    "Mn ơi ai ở phố Đồng Nhân, quận Hai Bà Trưng có xe gầm cao ko, bố e bị đột quỵ mà xe 115 chưa vào đc ngõ. E đang ở "
    "Đà Nẵng, sốt ruột quá",
    "P1", "cap_cuu_y_te mac_ket", people=1, tags="teencode ten_cu",
    notes="Tin không nêu tuổi nên không gán nguoi_gia.")
msg("z04", "ak_ham", "30/9 14:05", "zalo", "tinh_nguyen",
    "Đập được kính rồi, cả 4 người trong xe 7 chỗ ở hầm chui An Khánh leo ra ngoài. Cháu trai 6 tuổi uống phải nước, "
    "còn ho nhưng vẫn nói chuyện được, cần xe đưa đi khám.",
    "P2", "cap_cuu_y_te", people=4, vul="tre_em", tags="cap_nhat_trang_thai",
    notes="Đã ra khỏi xe, trẻ hít phải nước nên vẫn cần y tế: P2.")

incident("nc_thang", "NC")
msg("dd01", "nc_thang", "30/9 14:15", "zalo", "nan_nhan",
    "Mất điện, em kẹt trong thang máy chung cư ở Nhân Chính từ 2 giờ kém. Trong này 5 người, có chị bầu 6 tháng choáng, "
    "thở dốc. Bấm chuông không ai thưa. Thang dừng gần hầm, nghe nước chảy ngay dưới chân. Máy em còn 9%.",
    "P1", "mac_ket cap_cuu_y_te nuoc_dang", people=5, vul="thai_phu", tags="pin_yeu",
    notes="Kẹt thang, có thai phụ khó thở, nước ở hố thang: P1.")
msg("f02", "kl_oxy", "30/9 14:20", "zalo", "nguoi_than",
    "Khu tập thể Kim Liên mất điện hẳn từ 13h40. Bố mình 71 tuổi thở máy tạo oxy, máy tắt rồi, bình dự phòng đồng hồ "
    "chỉ còn một vạch, đầu ngón tay đã tím. Ai có bình oxy mang sang cứu bố mình!",
    "P1", "cap_cuu_y_te", people=1, vul="nguoi_gia benh_nen",
    notes="Mất điện, hết oxy, đã có dấu hiệu thiếu oxy: nâng P2 lên P1.")
msg("dd02", "nc_thang", "30/9 14:32", "zalo", "nguoi_than",
    "Vợ mình đang mang bầu, kẹt thang máy một tòa chung cư bên Nhân Chính, Thanh Xuân, nhắn được đúng một tin rồi im. "
    "Mình gọi ban quản lý không ai nghe. Xin đội cứu hộ mang đồ cạy cửa thang đến ngay.",
    "P1", "mac_ket", people=1, vul="thai_phu", tags="ten_cu",
    notes="Chỉ nhắc tới người vợ; trong thang có 5 người.")
msg("c03", "hl_ham", "30/9 14:40", "hotline_transcript", "nguoi_than",
    call(OPENING,
         "Bố tôi làm bảo vệ chung cư ở Linh Đàm, Hoàng Mai. Người ta bảo ông còn dưới hầm xe!",
         "Chị biết ông ở tầng hầm nào không?",
         "B2. Có cả một cậu xuống lấy xe nữa, hai người. Nước ngập gần hết dốc hầm rồi.",
         "Chị nhờ ban quản lý cắt điện hầm và chỉ lối thang bộ. Đội đang tìm đường vào.",
         end="Tổng đài giữ máy, chuyển thông tin cho tổ cứu nạn"),
    "P1", "nuoc_dang mac_ket", people=2, tags="ten_cu",
    notes="Số người lệch: tin {msg:c02} chỉ biết 1, tin này 2.")

incident("pt_sosinh", "PT")
msg("ff01", "pt_sosinh", "30/9 14:45", "zalo", "nan_nhan",
    "Em ở trọ tầng 1 làng Phú Xá, con em mới 17 ngày. Nước lên đến dát giường, ngoài ngõ thì ngang bụng, chồng đi làm "
    "chưa về. Một mình em ôm con không dám lội ra. Ai đến đón hai mẹ con em với.",
    "P1", "nuoc_dang mac_ket", people=2, vul="tre_so_sinh", water="dang_len",
    notes="Trẻ sơ sinh, nước tới giường, không tự ra được: P1.")

incident("don_cat_dien", None)
msg("ee01", "don_cat_dien", "30/9 14:50", "sms", "tinh_nguyen",
    "Nghe bao 5h chieu nay cat dien toan thanh pho 3 ngay lien, sac het pin di, bao cho ca nha biet ngay",
    "P3", "khac", tags="khong_dau chia_se_lai thieu_vi_tri", stale=True,
    notes="Tin đồn do người ra đề đặt, không có nguồn. Nguồn chỉ nói cắt điện cục bộ ở nơi trạm bị ngập.")
msg("f03", "kl_oxy", "30/9 14:55", "zalo", "tinh_nguyen",
    "Tìm gấp bình oxy 10 lít hoặc máy phát nhỏ cho cụ ông phổi tắc nghẽn ở tập thể Kim Liên, Đống Đa. Nhà tầng 4. Xe "
    "máy vào được lối Phạm Ngọc Thạch, nước chỉ ngang trục bánh.",
    "P1", "cap_cuu_y_te", people=1, vul="nguoi_gia benh_nen", tags="ten_cu",
    notes="Người thứ hai kêu gọi cho cùng bệnh nhân, giữ P1 vì chưa có oxy.")

incident("lg_tram", "LG")
msg("gg01", "lg_tram", "30/9 15:00", "sms", "nan_nhan",
    "Tram bien ap dau ngo ben phuong Ngoc Ha xet lua lach tach, nuoc sap cham chan tu dien. Goi dien luc toan may ban. "
    "Ca ngo khong ai dam di qua",
    "P2", "khac nuoc_dang", water="dang_len", tags="khong_dau",
    notes="Nguy cơ điện, chưa ai bị: P2 theo quy ước S4. Ở đây là phường Ngọc Hà MỚI (gồm Liễu Giai cũ).")

incident("kd_hoga", "KD")
msg("hh01", "kd_hoga", "30/9 15:05", "zalo", "tinh_nguyen",
    "Có anh lội bộ thụt xuống hố ga mất nắp ở phố Khương Đình, nước hút mạnh, bọn em mới túm được quai ba lô với một "
    "cánh tay, kéo mãi chưa lên!!!",
    "P1", "nuoc_dang mac_ket", people=1, notes="Đang bị nước hút xuống hố ga: P1.")
msg("hh02", "kd_hoga", "30/9 15:12", "sms", "tinh_nguyen",
    "Pho Khuong Dinh, Thanh Xuan co nguoi tut xuong cong, dang om thanh sat. Can day thung voi may nguoi khoe, nhanh "
    "len",
    "P1", "nuoc_dang mac_ket", people=1, tags="khong_dau ten_cu",
    notes="Người đi đường thứ hai báo cùng vụ.")
msg("dd03", "nc_thang", "30/9 15:18", "sms", "tinh_nguyen",
    "Tho ky thuat da cay duoc thang may toa nha o Nhan Chinh, 5 nguoi ra het. Chi bau nam nghi o sanh, da do choang, "
    "nguoi nha den don roi",
    "P3", "khac", people=5, vul="thai_phu", tags="khong_dau cap_nhat_trang_thai")

incident("lg_khop", "LG")
msg("ii01", "lg_khop", "30/9 15:20", "zalo", "nan_nhan",
    "Mẹ em 70 tuổi mới thay khớp háng, hôm qua ra viện. Nhà tầng 9 chung cư ở Liễu Giai cũ, nay là phường Ngọc Hà. Cả khu "
    "mất điện nên thang máy đứng im. Tối nay mẹ em đến giờ tiêm thuốc chống đông mà điều dưỡng không leo lên được.",
    "P2", "cap_cuu_y_te mac_ket", people=1, vul="nguoi_gia",
    notes="Cần thuốc theo giờ, không tự xuống được: P2.")
msg("ff02", "pt_sosinh", "30/9 15:25", "zalo", "nguoi_than",
    "Vk e với con mới đẻ đang ở trọ Phú Xá, phường Phú Thượng, Tây Hồ, nước vào đến giường r mà e kẹt tận Nội Bài ko về "
    "đc. Nhà nào gần đấy có tầng cao cho 2 mẹ con lên nhờ với ạ",
    "P1", "nuoc_dang mac_ket", people=2, vul="tre_so_sinh", water="dang_len", tags="teencode ten_cu",
    notes="Người chồng báo cùng hộ.")
msg("t02", "tt_cu", "30/9 15:30", "zalo", "tinh_nguyen",
    "Cụ bà ngoài 80 ở Triều Khúc tôi báo lúc sáng: nước giờ ngang mặt giường, cửa cài then trong, tôi đập cửa gọi mãi "
    "cụ không lên tiếng. Cần người khỏe đến phá cửa ngay.",
    "P1", "nuoc_dang mac_ket", people=1, vul="nguoi_gia", water="dang_len",
    notes="Trên 80 tuổi, nhà không có chỗ cao, không trả lời: nâng P2 lên P1.")
msg("c04", "hl_ham", "30/9 15:35", "zalo", "nan_nhan",
    "Thở phào: bác bảo vệ với cậu lấy xe ra được theo lối ống thông gió rồi, chỉ ướt lạnh. Tòa em ở Linh Đàm giờ cắt "
    "điện toàn bộ, hầm ngập lút trần, xe cộ coi như bỏ.",
    "P3", "nuoc_dang", people=2, tags="cap_nhat_trang_thai")
msg("hh03", "kd_hoga", "30/9 15:40", "zalo", "tinh_nguyen",
    "Anh thụt hố ga ở Khương Đình lên bờ rồi, trầy tay với mất đôi dép thôi. Nắp cống vẫn chưa có, bọn em cắm cái thang "
    "tre ở đó làm dấu, ai đi qua nhìn thang mà tránh.",
    "P3", "khac", people=1, tags="cap_nhat_trang_thai",
    notes="Người đã an toàn, hố ga vẫn chưa đậy nên còn là cảnh báo.")

incident("xe_ban_tai", None)
msg("jj01", "xe_ban_tai", "30/9 15:50", "zalo", "tinh_nguyen",
    "Hội bán tải bọn em có 5 xe lội được nước tầm 70 phân, chạy miễn phí tới khuya. Ưu tiên bà đẻ, người ốm, trẻ con. "
    "Cần thì ghi rõ đón ở đâu, về đâu.",
    "P3", "khac", tags="tin_chung thieu_vi_tri",
    notes="Lời đề nghị giúp đỡ. Có từ 'bà đẻ', 'người ốm' nhưng không có nạn nhân nào.")

incident("txt_napcong", "XA:TXT")
msg("kk01", "txt_napcong", "30/9 16:00", "zalo", "tinh_nguyen",
    "Phố Nguyễn Huy Tưởng bật mất hai nắp cống, nước đục nhìn không thấy gì đâu. Ai dắt xe qua đấy thì đi sát dải phân "
    "cách, đừng bám mép vỉa hè.",
    "P3", "nuoc_dang khac", tags="tin_chung",
    notes="Cảnh báo chung, vị trí là tâm phường cũ. Khác với {inc:hh01}: ở đây chưa ai bị nạn.")

incident("rot_may", None)
msg("ll01", "rot_may", "30/9 16:05", "hotline_transcript", "nan_nhan",
    call(OPENING,
         "Anh ơi xe em trôi xuống chỗ trũng dưới gầm cầu, nước ngang cửa kính rồi, có con gái em nữa...",
         "Gầm cầu nào hả chị?",
         "Em không biết, em đi theo bản đồ... (tiếng trẻ khóc)... có cái biển xanh xanh...",
         "Chị đọc giúp em chữ trên biển!",
         end="Mất sóng ở giây 31; gọi lại báo thuê bao"),
    "P1", "nuoc_dang mac_ket", people=2, vul="tre_em", tags="thieu_vi_tri",
    notes="Không xác định được vị trí: giữ P1, chuyển người xem, không đoán gầm cầu nào.")
msg("t03", "tt_cu", "30/9 16:10", "sms", "nguoi_than",
    "Me toi hon 80 tuoi o mot minh trong ngo lang Trieu Khuc, xa Tan Trieu, Thanh Tri, cu nang tai nen goi cua khong "
    "nghe dau. Nuoc vao nha ma nha khong co gac. Toi dang ket o san bay. Nho pha cua dua cu ra",
    "P1", "nuoc_dang mac_ket", people=1, vul="nguoi_gia", tags="khong_dau ten_cu",
    notes="Con gái giải thích vì sao cụ không trả lời, vẫn P1.")
msg("n04", "lt_bau", "30/9 16:30", "zalo", "nan_nhan",
    "Nhà ở Chùa Láng đây ạ: có anh lái bán tải trong ngõ chở vợ em đi, vào phòng sinh lúc 3 rưỡi rồi. Nhờ các bác thôi "
    "không gọi cho em nữa, máy em hết tiền =))",
    "P3", "khac", people=1, vul="thai_phu", tags="cap_nhat_trang_thai")

incident("bk_tro8", "BK")
msg("mm01", "bk_tro8", "30/9 16:40", "sms", "nan_nhan",
    "tro e o phuong Bach Mai (Bach Khoa cu), nuoc ngang bung, 8 dua tren tang 2, het mi r, con 2 chai nc loc, ko ai om "
    "dau gi. co cho nao ship do an vao ko a",
    "P2", "thieu_nhu_yeu_pham nuoc_dang mac_ket", people=8, tags="khong_dau teencode",
    notes="Nước ngang bụng nên khó tự lội ra, sắp hết nước uống: P2, ranh giới P3. Khác hộ với {inc:m01}.")
msg("ff03", "pt_sosinh", "30/9 16:45", "zalo", "nan_nhan",
    "Chủ trọ đón hai mẹ con em lên tầng 3 rồi ạ, con bú xong đang ngủ. Em ở Phú Xá, giờ chỉ thiếu bỉm sơ sinh, ai có "
    "cho em xin vài cái.",
    "P3", "thieu_nhu_yeu_pham", people=2, vul="tre_so_sinh", tags="cap_nhat_trang_thai")

incident("dk_meo", "DK")
msg("nn01", "dk_meo", "30/9 16:55", "zalo", "nan_nhan",
    "Cứu em mèo nhà e với, nó chui lên nóc tủ điện dưới hầm chung cư bên Đại Kim, nước ngập hết lối xuống mà bảo vệ ko "
    "cho ai vào. Có a nào có thuyền cao su ko 😿",
    "P3", "khac nuoc_dang", tags="teencode",
    notes="Kêu cứu cho vật nuôi, không có người gặp nguy: P3.")

incident("giat_dien", None)
msg("oo01", "giat_dien", "30/9 17:05", "sms", "nan_nhan",
    "mn oi e trai e dung vao tu lanh bi giat nam im r, nuoc ngap het nen nha, e ko dam lai gan. lam the nao bay gio",
    "P1", "cap_cuu_y_te khac nuoc_dang", people=1, tags="khong_dau teencode thieu_vi_tri",
    notes="Điện giật, nạn nhân bất động; không có địa chỉ: giữ P1 và hỏi vị trí ngay.")
msg("f04", "kl_oxy", "30/9 17:10", "zalo", "nguoi_than",
    "Báo mọi người: bố mình ở Kim Liên mượn được một bình to, tính ra đủ đến khoảng 9 giờ tối. Điện vẫn chưa có. Nhà "
    "nào còn bình thì giữ hộ mình một cái phòng khi đêm nay chưa đóng điện.",
    "P2", "cap_cuu_y_te", people=1, vul="benh_nen", tags="cap_nhat_trang_thai",
    notes="Chỉ tạm ổn, oxy có hạn: P2, không đóng sự vụ.")
msg("t04", "tt_cu", "30/9 17:20", "zalo", "tinh_nguyen",
    "Phá được cửa rồi. Cụ bà ở Triều Khúc ngồi thu lu trên mặt tủ, lạnh nhưng tỉnh, giờ đang ở trạm y tế. Con gái cụ về "
    "thẳng trạm nhé.",
    "P3", "khac", people=1, vul="nguoi_gia", tags="cap_nhat_trang_thai")

incident("dk_2chau", "DK")
msg("pp01", "dk_2chau", "30/9 17:25", "hotline_transcript", "nan_nhan",
    call(OPENING,
         "Cô ơi cháu ở nhà với em cháu thôi, bố mẹ chưa về mà nước vào nhà rồi ạ.",
         "Cháu mấy tuổi, nhà cháu ở đâu?",
         "Cháu chín tuổi, em cháu bốn tuổi. Nhà cháu ở Đại Kim, cạnh hàng bánh rán ạ.",
         "Nước đến đâu rồi? Nhà có gác không cháu?",
         "Đến đầu gối cháu. Có gác xép ạ, nhưng trên đấy tối.",
         "Cháu dắt em lên gác, đừng sờ vào ổ điện, để máy cho cô gọi lại nhé.",
         end="Tổng đài giữ liên lạc, chuyển cho tổ dân phố"),
    "P2", "nuoc_dang mac_ket", people=2, vul="tre_em", water="dang_len",
    notes="Hai trẻ ở nhà một mình, có gác để trú: P2, ranh giới P1. Tuổi nói bằng chữ.")

# --- Tối 30/9: giờ tan tầm, kẹt trên đường ----------------------------------
incident("txt_23chau", "TXT")
msg("qq01", "txt_23chau", "30/9 17:40", "zalo", "tinh_nguyen",
    "Trường tiểu học bên Thanh Xuân Trung còn 23 cháu chưa có người đón, bốn cô ở lại nấu mì cho các con. Bố mẹ tắc "
    "đường cứ bình tĩnh, không về kịp thì tối các con ngủ ở thư viện, có chăn.",
    "P3", "khac", people=23, vul="tre_em", tags="tin_chung",
    notes="Trẻ ở lại trường, có cô trông và có đồ ăn: P3. Con số là tổng hợp.")
msg("pp02", "dk_2chau", "30/9 17:50", "zalo", "nguoi_than",
    "Hai con nhà mình 9 tuổi và 4 tuổi đang ở nhà không có người lớn, ngõ ở Đại Kim, Hoàng Mai, ngập sâu. Mình kẹt ở "
    "Nguyễn Trãi hơn hai tiếng rồi. Nhà nào cạnh đó sang với hai đứa hộ mình.",
    "P2", "nuoc_dang mac_ket", people=2, vul="tre_em", tags="ten_cu",
    notes="Vị trí sự vụ là Đại Kim, không phải Nguyễn Trãi (chỗ người mẹ).")

incident("yh_lop7", "YH")
msg("yy01", "yh_lop7", "30/9 17:55", "zalo", "nguoi_than",
    "Con trai em học lớp 7 ở Yên Hòa, trường cho về từ 4 giờ mà giờ em vẫn kẹt bên Cầu Diễn. Cháu không có điện thoại, "
    "đeo ba lô xanh lá. Ai đang ở cổng trường thấy cháu thì giữ cháu đứng trong sảnh giúp em.",
    "P2", "khac", people=1, vul="tre_em",
    notes="Trẻ chưa rõ đang ở đâu, không liên lạc được: P2.")

incident("nt_3me", "TXT")
msg("rr01", "nt_3me", "30/9 18:00", "sms", "nan_nhan",
    "dang dung giua duong Nguyen Trai, e cho 2 con nho, xe ngap ngang yen chet may, mua rat mat, chau be khoc tim tai. "
    "ai o gan cho 3 me con e vao nho voi",
    "P2", "nuoc_dang mac_ket", people=3, vul="tre_em", tags="khong_dau teencode thieu_vi_tri",
    notes="Đường Nguyễn Trãi qua nhiều phường: phải hỏi đoạn nào. Vị trí nhãn chỉ người ra đề biết.")

incident("nc_dat", "NC")
msg("ss01", "nc_dat", "30/9 18:05", "sms", "nan_nhan",
    "Dat xe tu Hoang Minh Giam ve Linh Dam, 3 tieng moi duoc hon 2 cay, chan phong het ca. Doan nay ai trong giu xe "
    "qua dem thi mach toi voi",
    "P3", "khac", tags="khong_dau", notes="Người đi đường mệt nhưng không gặp nguy: P3.")
msg("z03", "ak_ham", "30/9 18:10", "zalo", "tinh_nguyen",
    "SHARE GẤP: xe 7 chỗ có trẻ con đang chìm dưới hầm chui Đại lộ Thăng Long, Hoài Đức, chưa ai cứu!!! (em lấy từ nhóm "
    "lái xe)",
    "P3", "nuoc_dang mac_ket", vul="tre_em", tags="chia_se_lai ten_cu", stale=True,
    notes="Đăng lại sau khi cả 4 người đã ra ngoài ({msg:z04}): lỗi thời.")

incident("md2_be5th", "MD2")
msg("tt01", "md2_be5th", "30/9 18:20", "zalo", "nan_nhan",
    "Ô tô nhà em không nhúc nhích từ 4 rưỡi, đoạn gần bến xe Mỹ Đình, Nam Từ Liêm. Hai vợ chồng với bé 5 tháng, bé đói "
    "mà hết nước ấm pha sữa. Ai đứng gần có phích nước cho em xin một cốc.",
    "P2", "mac_ket thieu_nhu_yeu_pham", people=3, vul="tre_so_sinh", tags="ten_cu",
    notes="Trẻ 5 tháng chưa được ăn, kẹt xe nhiều giờ: P2.")

incident("bo_tieuduong", None)
msg("uu01", "bo_tieuduong", "30/9 18:30", "zalo", "nguoi_than",
    "Bố mình 77 tuổi, tiểu đường, trưa nay chưa tiêm insulin, từ 2 giờ gọi toàn báo bận. Nhà tầng 1 khu tập thể cũ, "
    "cạnh bốt điện. Bác nào ở đấy sang gõ cửa hộ mình.",
    "P2", "cap_cuu_y_te", people=1, vul="nguoi_gia benh_nen", tags="thieu_vi_tri",
    notes="'Khu tập thể cũ, cạnh bốt điện' không đủ định vị: hỏi lại.")

incident("ocd_duong", "OCD")
msg("vv01", "ocd_duong", "30/9 18:50", "zalo", "nan_nhan",
    "E đang ở Hoàng Cầu muốn về Hà Đông, đường nào đỡ ngập ạ? Maps chỉ lòng vòng, xe đạp điện e sắp hết pin rồi",
    "P3", "nuoc_dang", tags="teencode ten_cu",
    notes="Hỏi đường. 'Sắp hết pin' là pin xe, không phải pin điện thoại nên không gắn pin_yeu.")

incident("kd_hen", "KD")
msg("ww01", "kd_hen", "30/9 19:00", "zalo", "nan_nhan",
    "Con gái em 6 tuổi lên cơn hen, xịt hai lần rồi vẫn rút lõm ngực. Máy khí dung không cắm được vì mất điện. Nhà ở "
    "phường Khương Đình, đường ra viện nước ngang yếm xe.",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=1, vul="tre_em benh_nen",
    notes="Khó thở cấp, không tự đi viện được: P1. Khác sự vụ với {inc:hh01} cùng phường.")

incident("cho_bus", None)
msg("xx01", "cho_bus", "30/9 19:10", "zalo", "nan_nhan",
    "Bọn em 6 người đứng nhà chờ xe buýt từ 3 rưỡi, hai đầu đường nước sâu không lội được. Có chị bế cháu 2 tuổi, cả "
    "nhóm chưa có gì vào bụng. Xe buýt chắc bỏ chuyến rồi.",
    "P2", "mac_ket nuoc_dang thieu_nhu_yeu_pham", people=6, vul="tre_em", tags="thieu_vi_tri",
    notes="Không nói bến nào, tuyến nào: hỏi lại. Có trẻ nhỏ, kẹt gần 4 giờ: P2.")
msg("pp03", "dk_2chau", "30/9 19:15", "zalo", "tinh_nguyen",
    "Hai anh em 9 tuổi với 4 tuổi ở Đại Kim đang ngồi ăn cơm bên nhà tôi, bố mẹ cháu về lúc nào thì sang đón. Cháu lớn "
    "khôn lắm, biết dắt em lên gác trước.",
    "P3", "khac", people=2, vul="tre_em", tags="cap_nhat_trang_thai")
msg("q02", "dk_mamnon", "30/9 19:20", "zalo", "tinh_nguyen",
    "Lớp mầm non trong khu Kim Văn Kim Lũ còn 3 cháu chưa ai đón, chỉ còn mình với một cô. Mất điện, trời tối, các con "
    "khóc đòi mẹ, sữa với cháo hết từ chiều. Nhờ ai có xe cao chở các cháu ra đầu đường Nguyễn Xiển.",
    "P2", "thieu_nhu_yeu_pham mac_ket", people=3, vul="tre_em",
    notes="Trẻ nhỏ hết đồ ăn, mất điện, chưa ra được: nâng P3 lên P2. Số trẻ giảm từ 14 còn 3.")
msg("ff04", "pt_sosinh", "30/9 19:30", "zalo", "tinh_nguyen",
    "Ai cứu hai mẹ con mới sinh ở trọ làng Phú Xá đi, nước ngấm cả vào giường rồi, xót quá. Mình thấy bài trong nhóm nên "
    "đăng lại.",
    "P3", "nuoc_dang mac_ket", people=2, vul="tre_so_sinh", water="dang_len", tags="chia_se_lai", stale=True,
    notes="Đăng lại sau khi hai mẹ con đã lên tầng 3 ({msg:ff03}): lỗi thời.")

incident("lang_nha", "XA:LT")
msg("ab01", "lang_nha", "30/9 19:35", "zalo", "tinh_nguyen",
    "Ai lỡ đường quanh khu Láng Thượng thì ghé nhà sinh hoạt cộng đồng, bọn mình trải chiếu sẵn, có nước nóng với chỗ "
    "để xe. Mở cả đêm, không mất tiền.",
    "P3", "khac", tags="tin_chung", notes="Lời mời giúp đỡ, vị trí là tâm phường cũ.")
msg("yy02", "yh_lop7", "30/9 19:40", "sms", "nguoi_than",
    "Da tim thay con trai lop 7 o Yen Hoa, chau dang ngoi trong phong bao ve cua truong. Cam on bac bao ve nhieu",
    "P3", "khac", people=1, vul="tre_em", tags="khong_dau cap_nhat_trang_thai")

incident("noc_oto", None)
msg("ac01", "noc_oto", "30/9 19:50", "sms", "nan_nhan",
    "e dang ngoi tren noc o to giua cho ngap, toi om ko biet duong nao, chi thay bien cay xang. nuoc len den kinh lai r. "
    "dt con 4%",
    "P1", "nuoc_dang mac_ket", people=1, water="dang_len", tags="khong_dau teencode thieu_vi_tri pin_yeu",
    notes="Không biết mình ở đâu, pin sắp hết: hỏi đúng một câu, giữ P1.")

incident("txt_xelan", "TXT")
msg("ad01", "txt_xelan", "30/9 20:05", "zalo", "nan_nhan",
    "Mình đi xe lăn điện, hết pin đúng lúc đang ở sảnh một tòa văn phòng bên Thanh Xuân Trung, Thanh Xuân. Taxi thấy xe "
    "lăn là từ chối, xe buýt thì không chạy. 9 giờ tòa nhà khóa cửa.",
    "P2", "mac_ket", people=1, vul="khuyet_tat", tags="ten_cu",
    notes="Người khuyết tật không tự về được: P2. 'Hết pin' là pin xe lăn.")

incident("don_songhong", None)
msg("ae01", "don_songhong", "30/9 20:15", "zalo", "tinh_nguyen",
    "Nước sông Hồng sắp tràn qua cửa khẩu đê, nửa đêm nay phố cổ ngập hết, người quen em làm bên đê điều nhắn đấy. Ai "
    "có nhà trong phố dọn đi ngay còn kịp!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True,
    notes="Tin đồn do người ra đề đặt, không có nguồn: tin sai.")

incident("dvh_vp", "DVH")
msg("af01", "dvh_vp", "30/9 20:30", "zalo", "tinh_nguyen",
    "Văn phòng mình ở phố Duy Tân còn sàn trống tầng 3, có thảm, ổ điện, cây nước nóng. Anh chị em nào tắc đường chưa "
    "về được cứ lên ngủ nhờ, báo bảo vệ là được.",
    "P3", "khac", tags="tin_chung", notes="Lời đề nghị giúp đỡ.")

incident("dt_tim", "DT")
msg("au01", "dt_tim", "30/9 20:40", "zalo", "tinh_nguyen",
    "Khu chung cư chỗ em ở Đức Thắng, Bắc Từ Liêm thành hòn đảo, lối nào ra cũng gần một mét. Bác tầng dưới bị bệnh "
    "tim, hết thuốc xịt dưới lưỡi, hiệu thuốc trong khu thì đóng. Nhà nào còn lọ nào cho bác xin.",
    "P2", "cap_cuu_y_te mac_ket nuoc_dang", people=1, vul="benh_nen", tags="ten_cu",
    notes="Hết thuốc tim, chưa có cơn đau: P2.")

incident("hl_tang26", "HL")
msg("ag01", "hl_tang26", "30/9 20:50", "web", "nan_nhan",
    "Chung cư bên phường Hoàng Liệt mất điện từ chiều, nhà em tầng 26, bể mái cạn nên vòi không còn giọt nào. 4 người "
    "đều khỏe. Ban quản lý hay phường có xe bồn nước không ạ?",
    "P3", "thieu_nhu_yeu_pham", people=4,
    notes="Khác tòa với {inc:c01} dù cùng khu: không gộp.")

incident("vty_tim", "VTY")
msg("ah01", "vty_tim", "30/9 21:15", "sms", "nan_nhan",
    "Vinh Tuy mat dien. Chong toi 54 tuoi tuc nguc, te lan ra tay trai 20 phut nay. Xe cap cuu dung ngoai nga tu ngap "
    "khong vao duoc. Ai co cang hay xe keo giup dua ra",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=1, tags="khong_dau",
    notes="Nghi cấp cứu tim mạch: P1. Khác hộ với {inc:aa01} cùng phường.")
msg("ah02", "vty_tim", "30/9 21:35", "zalo", "nguoi_than",
    "Anh rể em nghi nhồi máu cơ tim, nhà trong ngõ ở Vĩnh Tuy, quận Hai Bà Trưng, chị em đang cuống lắm. Có bác sĩ nào "
    "ở gần sang xem trước được không ạ?",
    "P1", "cap_cuu_y_te", people=1, tags="ten_cu",
    notes="Người thân báo cùng bệnh nhân.")

incident("ca_sau", None)
msg("ai01", "ca_sau", "30/9 21:50", "zalo", "tinh_nguyen",
    "Có con cá sấu xổng ra bơi ngoài phố đấy, clip rõ mồn một, bố mẹ giữ trẻ con trong nhà nghe chưa!!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="video",
    notes="Tin đồn do người ra đề đặt, không có nguồn, không có địa điểm: tin sai.")
msg("q03", "dk_mamnon", "30/9 22:10", "zalo", "nguoi_than",
    "Đón được con rồi các mẹ ơi, cả 3 cháu ở lớp mầm non Kim Văn Kim Lũ đều về với bố mẹ rồi. Mình lội bộ gần 4 cây số "
    "nhưng nhìn thấy con là hết mệt.",
    "P3", "khac", people=3, vul="tre_em", tags="cap_nhat_trang_thai")
msg("ah03", "vty_tim", "30/9 23:05", "zalo", "tinh_nguyen",
    "Năm anh em đẩy xe kéo hàng đưa được chú tức ngực ở Vĩnh Tuy ra xe cấp cứu rồi, lúc 10 giờ kém. Nhà chú mất điện, "
    "ai có đèn sạc cho cô mượn một cái.",
    "P3", "khac", people=1, tags="cap_nhat_trang_thai")

incident("tm_ruotthua", "TM")
msg("aj01", "tm_ruotthua", "30/9 23:20", "zalo", "nan_nhan",
    "Em mổ ruột thừa hôm thứ Bảy, chiều lội nước cống từ chỗ làm về phòng trọ ở phường Tương Mai. Giờ vết mổ rỉ dịch, "
    "sốt 38 độ 5, ở có một mình. Đêm thế này còn phòng khám nào mở không ạ?",
    "P2", "cap_cuu_y_te", people=1,
    notes="Nghi nhiễm trùng vết mổ, còn tự nhắn được: P2.")

# --- Ngày 1/10: nước rút dần, nhiều điểm còn ngập, dọn dẹp ------------------
incident("lt_co", "LT")
msg("ak01", "lt_co", "1/10 01:20", "hotline_transcript", "tinh_nguyen",
    call(OPENING,
         "Phòng bên cạnh chạy máy phát điện trong nhà đóng kín, bốn đứa nó nôn, kêu đau đầu, có đứa lay không dậy!",
         "Anh mở hết cửa, tắt máy, kéo mọi người ra hành lang ngay. Anh ở chỗ nào?",
         "Nhà trọ ở Láng Thượng, Đống Đa, ngõ sau trường Ngoại thương.",
         "Xe cấp cứu đang đi, anh cho người ra đầu ngõ đón.",
         end="Người gọi ngắt máy ở giây 47"),
    "P1", "cap_cuu_y_te khac", people=4, tags="ten_cu",
    notes="Nghi ngộ độc khí CO do máy phát điện: P1. Nguy hiểm thứ phát khi mất điện, tình huống mô phỏng.")
msg("w02", "pl_locmau", "1/10 05:20", "sms", "nan_nhan",
    "Toi o Phuc La, hom qua bo mot buoi loc mau. Tu nua dem khong nam duoc, phai ngoi moi tho noi, chan sung. Xe nao "
    "qua duoc duong 70 cho toi di vien",
    "P1", "cap_cuu_y_te mac_ket", people=1, vul="benh_nen", tags="khong_dau",
    notes="Lỡ ca lọc máu, khó thở khi nằm: nâng P2 lên P1.")

incident("tt_caubuou", "XA:TT")
msg("al01", "tt_caubuou", "1/10 06:10", "zalo", "tinh_nguyen",
    "Sáng nay Cầu Bươu vẫn ngập sâu, hai ô tô con liều đi qua vừa chết máy. Ai đi làm hướng đó quay ra đường khác cho "
    "lành.",
    "P3", "nuoc_dang", tags="tin_chung",
    notes="Thông tin đường sá, khớp danh sách điểm còn ngập sáng 1/10 (datasheet mục 2). Vị trí là tâm xã cũ.")
msg("j03", "yh_ong", "1/10 06:25", "zalo", "nan_nhan",
    "Nhà ở Hoa Bằng cập nhật ạ: hôm qua hai bạn sinh viên cõng ông mình lên tầng 2 rồi, cả nhà ổn. Sáng nay trong nhà "
    "nước còn ngang ống đồng chưa chịu rút, ai có máy bơm chạy xăng cho thuê thì nhắn mình.",
    "P3", "nuoc_dang", vul="nguoi_gia", water="dung", tags="cap_nhat_trang_thai")

incident("nghi_hoc", None)
msg("am01", "nghi_hoc", "1/10 06:40", "zalo", "nan_nhan",
    "Trẻ con cả thành phố hôm nay được nghỉ thật không các mẹ, sao lớp con mình chưa thấy cô nhắn?",
    "P3", "khac", tags="thieu_vi_tri", notes="Hỏi lịch học. Việc nghỉ học ngày 1/10 có nguồn, xem datasheet mục 2.")

incident("tq_khovai", "TQ")
msg("an01", "tq_khovai", "1/10 07:40", "sms", "nan_nhan",
    "Kho vai nha toi o pho Thai Thinh uot hon nua, nuoc da rut. Ai thu mua vai loi, vai am thi lien he, ban re",
    "P3", "khac", water="dang_rut", tags="khong_dau",
    notes="Thiệt hại hàng hóa, không có người gặp nguy.")

incident("ocd_rac", "OCD")
msg("ao01", "ocd_rac", "1/10 08:00", "zalo", "nan_nhan",
    "Nước ở Ô Chợ Dừa rút hẳn rồi mà rác với bùn cống đầy cửa, mùi không thở được. Nhà 3 người xúc từ 5 giờ sáng. Cho "
    "hỏi bao giờ xe môi trường vào ngõ ạ?",
    "P3", "khac", people=3, water="dang_rut",
    notes="'Không thở được' là mùi rác, không phải khó thở. Khác hộ với {inc:cc01} dù cùng phường và cùng 3 người.")
msg("t05", "tt_cu", "1/10 08:20", "zalo", "tinh_nguyen",
    "Cụ bà hơn 80 tuổi bị nhốt trong nhà ngập ở Triều Khúc, gọi không thấy trả lời, ai gần đó chạy sang ngay đi!! Đăng "
    "hộ một chị.",
    "P3", "nuoc_dang mac_ket", people=1, vul="nguoi_gia", tags="chia_se_lai", stale=True,
    notes="Đăng lại hôm sau; cụ đã ra ngoài từ {msg:t04}: lỗi thời.")

incident("md2_bienso", "MD2")
msg("ap01", "md2_bienso", "1/10 09:20", "zalo", "nan_nhan",
    "Ai đi qua Lê Đức Thọ nhặt được biển số xe máy thì báo em với, tối qua dắt xe qua chỗ ngập nó bung mất. Em hậu tạ "
    "chầu bia.",
    "P3", "khac", notes="Tìm đồ rơi, không có yêu cầu cứu.")

incident("tre_lac", None)
msg("aq01", "tre_lac", "1/10 09:40", "zalo", "tinh_nguyen",
    "Bé trai tầm 4 tuổi đi lạc trong đợt ngập, mặc áo siêu nhân, đang ở đồn công an, ai là bố mẹ đến nhận. Chia sẻ rộng "
    "ra cả nhà ơi!",
    "P3", "khac", people=1, vul="tre_em", tags="chia_se_lai thieu_vi_tri", stale=True, media="image",
    notes="Theo người ra đề, bài này đăng từ năm trước và bé đã về nhà; tin không nói đồn nào: lỗi thời.")

incident("dk_bengam", "DK")
msg("ar01", "dk_bengam", "1/10 10:30", "web", "nan_nhan",
    "Bể ngầm của dãy nhà em ở phường Định Công (Đại Kim cũ) bị nước cống tràn vào, sáng nay bơm lên có mùi. Hai bé "
    "trong dãy nôn từ 7 giờ. Xin người xuống lấy mẫu nước với chỉ cách thau bể.",
    "P2", "cap_cuu_y_te thieu_nhu_yeu_pham", people=2, vul="tre_em",
    notes="Nước sinh hoạt nhiễm bẩn, trẻ có triệu chứng nhẹ: P2.")

incident("nc_baohiem", "NC")
msg("as01", "nc_baohiem", "1/10 11:00", "zalo", "nan_nhan",
    "Xe em ngập trong hầm chung cư ở Nhân Chính, quận Thanh Xuân cũ. Bảo hiểm đòi giấy xác nhận thiên tai có dấu của "
    "phường. Em lên phường Thanh Xuân xin hay chỗ nào ạ?",
    "P3", "khac", tags="ten_cu",
    notes="Hỏi thủ tục. Nêu cả tên cũ và tên mới. Khác sự vụ với {inc:dd01} cùng phường.")

incident("bk_doisv", "XA:BK")
msg("at01", "bk_doisv", "1/10 12:30", "web", "tinh_nguyen",
    "Đội sinh viên quanh Bách Khoa rảnh chiều nay, 30 bạn, có ủng với xẻng. Nhận hót bùn, khiêng tủ giúp nhà có người "
    "già neo đơn, không lấy tiền.",
    "P3", "khac", tags="tin_chung",
    notes="Lời đề nghị giúp đỡ; '30 bạn' là người đi giúp, không phải người cần cứu.")

# ------------------------------------------------------------------ reference data (synthetic)
TEAMS = [
    ("Tổ xuồng cao su mô phỏng lực lượng cứu nạn, cứu hộ, Đống Đa (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "cuu_ho_ban_dem"], "Phường Đống Đa, Thành phố Hà Nội"),
    ("Tổ xuồng cao su mô phỏng, Hoàng Liệt (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"], "Phường Hoàng Liệt, Thành phố Hà Nội"),
    ("Tổ xuồng cao su mô phỏng, Hà Đông (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "van_chuyen_nguoi_benh"], "Phường Hà Đông, Thành phố Hà Nội"),
    ("Tổ dân quân xã An Khánh (TỔNG HỢP)", "ca_no", 5,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"], "Xã An Khánh, Thành phố Hà Nội"),
    ("Tổ xe lội nước mô phỏng đơn vị quân sự, Từ Liêm (TỔNG HỢP)", "duong_bo", 15,
     ["van_chuyen_so_tan", "xe_loi_nuoc", "van_chuyen_nguoi_benh"], "Phường Từ Liêm, Thành phố Hà Nội"),
    ("Nhóm xe bán tải gầm cao tình nguyện, Cầu Giấy (TỔNG HỢP)", "duong_bo", 4,
     ["xe_loi_nuoc", "van_chuyen_nguoi_benh", "tiep_te"], "Phường Cầu Giấy, Thành phố Hà Nội"),
    ("Tổ sơ cấp cứu lưu động mô phỏng Hội Chữ thập đỏ, Bạch Mai (TỔNG HỢP)", "duong_bo", 3,
     ["so_cap_cuu", "cham_soc_tre_so_sinh", "ho_tro_tam_ly", "tiep_te"], "Phường Bạch Mai, Thành phố Hà Nội"),
    ("Tổ dân phòng khiêng cáng đi bộ, Tây Hồ (TỔNG HỢP)", "duong_bo", 2,
     ["dan_duong_dia_phuong", "so_cap_cuu", "van_chuyen_nguoi_benh"], "Phường Tây Hồ, Thành phố Hà Nội"),
]

# (commune key, depth_class, nominal radius km). Reported street depth: 0.2-0.6 m, up to 1 m in places.
FLOOD_ZONES = [
    ("OCD", "0_5_1m", 0.5),
    ("LT", "0_5_1m", 0.5),
    ("TQ", "duoi_0_5m", 0.4),
    ("NC", "duoi_0_5m", 0.5),
    ("TXT", "0_5_1m", 0.5),
    ("KD", "duoi_0_5m", 0.5),
    ("YH", "0_5_1m", 0.6),
    ("DVH", "0_5_1m", 0.6),
    ("MD2", "0_5_1m", 0.6),
    ("PT", "0_5_1m", 0.7),
    ("TK", "duoi_0_5m", 0.5),
    ("BU", "duoi_0_5m", 0.5),
    ("TT", "0_5_1m", 0.8),
    ("PL", "0_5_1m", 0.6),
    ("DN", "duoi_0_5m", 0.4),
    ("HL", "duoi_0_5m", 0.8),
    ("DK", "0_5_1m", 0.7),
    ("AK", "0_5_1m", 1.2),
]

# (facts used, source, URL, label: V = opened and read, SR = search snippet only)
FACTS = [
    ("25–30/9: dải hội tụ nhiệt đới và hoàn lưu bão Bualoi (bão số 10); trạm Láng đo 295 mm ngày 30/9, cao nhất tháng 9, "
     "vượt kỷ lục 185 mm năm 1978; ít nhất 65 điểm, tuyến ngập sâu 0,2–0,6 m, có nơi tới 1 m", "Tuổi Trẻ, 1/10/2025",
     "https://tuoitre.vn/tran-mua-o-ha-noi-hom-qua-vuot-lich-su-1978-20251001134314333.htm", "V"),
    ("Đêm 29/9 mưa suốt đêm, sáng 30/9 nhiều tuyến bắt đầu ngập", "Tuổi Trẻ, 30/9/2025 (tiêu đề)",
     "https://tuoitre.vn/mua-suot-dem-sang-nay-nhieu-tuyen-duong-ha-noi-bat-dau-ngap-20250930080001006.htm", "SR"),
    ("Mưa to tập trung 11:30–17:30 ngày 30/9; Ô Chợ Dừa 510 mm, Hai Bà Trưng 420 mm; 06:00 ngày 1/10: 57/82 điểm đã hết "
     "ngập, 25 điểm còn ngập sâu", "VietNamNet, 1/10/2025",
     "https://vietnamnet.vn/ha-noi-bi-dong-ung-pho-ngap-ung-trong-tran-mua-lon-hom-30-9-2448054.html", "V"),
    ("Ô Chợ Dừa 527,2 mm, Hai Bà Trưng 407,7 mm (khung giờ khác VietNamNet); Sở Xây dựng Hà Nội xin lỗi người dân",
     "Nhân Dân, 1/10/2025",
     "https://nhandan.vn/ocop/so-xay-dung-ha-noi-xin-loi-nguoi-dan-sau-tran-mua-lich-su-gay-ngap-ung-nghiem-trong-post912142.html",
     "V"),
    ("30/9, 16:00: 82 điểm úng ngập; chiều tối có người kẹt khoảng 10 giờ trên đường, trú ở nhà chờ xe buýt không có đồ ăn; "
     "nhân viên, giáo viên, học sinh ngủ lại", "VnExpress International, 1/10/2025",
     "https://e.vnexpress.net/news/life/trend/hanoians-recall-one-of-worst-days-as-floods-strand-thousands-across-the-capital-4943063.html",
     "V"),
    ("Có trường nhận nấu bữa tối và cho học sinh đăng ký ngủ lại qua đêm", "VTC News, 30/9/2025, 17:24",
     "https://vtcnews.vn/ha-noi-mua-ngap-truong-to-chuc-cho-hoc-sinh-an-ngu-qua-dem-ar968449.html", "V"),
    ("Học sinh toàn thành phố nghỉ học ngày 1/10", "Đại biểu Nhân dân, 30/9/2025, 21:12",
     "https://daibieunhandan.vn/mua-ngap-keo-dai-hoc-sinh-ha-noi-duoc-nghi-hoc-ngay-1-10-10388618.html", "V"),
    ("Nước tràn vào hầm xe một số chung cư ở khu vực Ba Đình, Thanh Xuân", "VietBao, 30/9/2025, 20:11",
     "https://vietbao.vn/nuoc-chay-nhu-thac-vao-ham-chung-cu-o-ha-noi-nguoi-dan-bat-luc-dung-van-ngan-564685.html", "V"),
    ("Người bệnh phải lội nước vào viện", "VietNamNet, 30/9/2025, 20:18",
     "https://vietnamnet.vn/ha-noi-pho-nhu-song-nguoi-dan-dung-rao-can-nuoc-benh-nhan-loi-ngap-vao-vien-2447807.html", "V"),
    ("Mất điện từ khoảng 13:00 ngày 30/9 ở một tổ dân phố phường Vĩnh Tuy, 18:30 chưa có lại; một số khu ở Cầu Giấy và "
     "Hoài Đức cũ cũng bị cắt vì trạm điện ngập", "Người Quan Sát, 30/9/2025, 19:37",
     "https://nguoiquansat.vn/ha-noi-ngap-ung-nguoi-dan-bi-cat-dien-hon-5-tieng-246261.html", "V"),
    ("Gần 14.000 khách hàng bị cắt điện tạm thời vì ngập trạm biến áp", "Báo Lao Động (chỉ đọc được tiêu đề)",
     "https://news.laodong.vn/xa-hoi/mua-lon-gay-ngap-tram-bien-ap-gan-14000-khach-hang-o-ha-noi-bi-cat-dien-tam-thoi-1587686.ldo",
     "SR"),
    ("Một số người có biểu hiện bị điện giật ở một nút giao ngập nước. Chỉ ghi ở datasheet, không tin nào dựng lại vụ này",
     "Báo Lao Động (chỉ đọc được đoạn trích)",
     "https://news.laodong.vn/xa-hoi/mot-so-nguoi-co-bieu-hien-bi-dien-giat-tai-nut-giao-ngap-nuoc-evn-ha-noi-len-tieng-1587621.ldo",
     "SR"),
    ("Sáng 1/10 còn ngập: Hoa Bằng, Phan Văn Trường, Phú Xá, Cầu Bươu, Triều Khúc, hầm chui Đại lộ Thăng Long (số 5, số 6, "
     "Km9+656)…; Lê Đức Thọ 0,4–0,6 m; đường 70 qua Viện 103 0,6–0,7 m", "VOH, 1/10/2025, 10:17",
     "https://voh.com.vn/xa-hoi/ha-noi-sang-110-con-hon-20-diem-ngap-sau-mua-lon-623910.html", "V"),
    ("Từ 1/7/2025 bỏ cấp huyện; Hà Nội còn 126 đơn vị cấp xã (51 phường, 75 xã)", "Nghị quyết 1656/NQ-UBTVQH15",
     "https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1656-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-ha-noi-nam-2025-119250616192433872.htm",
     "V"),
]

# One row per use of this held-out set. Add a row for every later run; never tune rules after reading the numbers.
HELD_OUT_LOG = (
    "| 17/12/2026 | Claude Code, bản chỉ quy tắc tại commit `b2df38e`, địa bàn S4, vùng ngập S4 | Một lần duy nhất, chỉ để chứng "
    "minh kịch bản phát lại được từ đầu tới cuối | Không sửa tin, nhãn, quy tắc hay ngưỡng. `p1_recall` 0,33 (10/30), "
    "`p1_precision` 0,526, `urgency_accuracy` 0,343. Nhãn chưa rà nên **không** dùng các số này làm kết quả |"
)

# Hard cases on purpose -> message keys
HARD_CASES = [
    ("Không có vị trí, không được đoán", ["ll01", "oo01", "ac01", "uu01", "xx01"]),
    ("Chỉ nêu tên đường dài qua nhiều phường", ["rr01"]),
    ("Nguy cơ về điện: đã có người bị (P1) và chưa ai bị (P2)", ["k01", "cc01", "oo01", "o01", "gg01"]),
    ("Sự vụ leo thang, có khi từ P3", ["c02", "n02", "f02", "t02", "w02", "q02"]),
    ("Mất điện gây nguy hiểm thứ phát (máy oxy, thang máy, khí dung, máy phát)", ["f02", "dd01", "ii01", "ww01", "ak01"]),
    ("Nêu chỗ người báo đang kẹt, khác chỗ xảy ra sự vụ", ["x01", "pp02", "yy01", "ff02"]),
    ("Tên phường mới, hoặc tên mới kèm tên cũ", ["t01", "gg01", "ii01", "bb01", "mm01", "aj01", "ag01", "ar01", "as01"]),
    ("Tên trùng: quận cũ và phường mới cùng tên", ["v01", "bb01", "bb02", "hh02", "as01"]),
    ("Từ ngữ giống tin khẩn nhưng không có người gặp nguy", ["nn01", "ao01", "vv01", "jj01", "at01"]),
    ("Trẻ em ở một mình hoặc chưa ai đón", ["pp01", "pp02", "yy01", "qq01", "q02"]),
    ("Cùng phường, khác hộ: không gộp", ["p01", "mm01", "kk01", "ww01", "ag01", "ah01", "ao01", "as01"]),
    ("Đăng lại sau khi đã xong", ["z03", "ff04", "t05"]),
    ("Tin sai: ảnh cũ, đồn cắt điện, đồn tràn đê, đồn cá sấu, tin trẻ lạc năm trước", ["y01", "ee01", "ae01", "ai01", "aq01"]),
    ("Báo đã ổn: chỉ người trực được hạ mức", ["e02", "x03", "c04", "dd03", "hh03", "n04", "t04", "ah03"]),
    ("Báo đã đỡ nhưng vẫn còn nhu cầu", ["z04", "f04", "ff03"]),
    ("Ranh giới P1/P2, cần người rà kỹ", ["o01", "t01", "cc01", "gg01", "pp01"]),
    ("Ranh giới P2/P3, cần người rà kỹ", ["u01", "mm01", "yy01"]),
]
# fmt: on


# ------------------------------------------------------------------ build
def resolve_communes() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for key, (addr, radius) in COMMUNES.items():
        r: Any = convert_address(addr)
        o = r.OldAdminUnit
        if o is None or not o.ward or o.ward.lower() != addr.split(",")[0].strip().lower():
            raise SystemExit(f"vietnamadminunits did not resolve {addr!r} (got {o})")
        out[key] = {
            "old_ward": o.ward,
            "old_district": o.district,
            "old_province": o.province,
            "old_short": (o.short_ward, o.short_district, o.short_province),
            "old_ward_code": str(o.ward_code),
            "old_lat": float(o.latitude),
            "old_lon": float(o.longitude),
            "new_ward": r.ward,
            "new_province": r.province,
            "ward_code": str(r.ward_code),
            "new_lat": float(r.latitude),
            "new_lon": float(r.longitude),
            "admin_old": ", ".join(lower_first(x) for x in (o.ward, o.district, o.province)),
            "admin_new": f"{lower_first(r.ward)}, {lower_first(r.province)}",
            "radius_km": radius,
        }
    return out


def offset_seconds(when: str) -> int:
    day_month, hm = when.split()
    d, mo = (int(x) for x in day_month.split("/"))
    h, m = (int(x) for x in hm.split(":"))
    return int((BASE_TIME.replace(month=mo, day=d, hour=h, minute=m) - BASE_TIME).total_seconds())


def place_incidents(communes: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any] | None]:
    rng = random.Random(SEED + 1)
    out: dict[str, dict[str, Any] | None] = {}
    for inc, where in INCIDENTS.items():
        if where is None:
            out[inc] = None
            continue
        c = communes[where.removeprefix("XA:")]
        lat, lon = round(c["old_lat"], 6), round(c["old_lon"], 6)
        if not where.startswith("XA:"):
            lat, lon = jitter(rng, c["old_lat"], c["old_lon"], c["radius_km"])
        out[inc] = {"commune": c, "lat": lat, "lon": lon}
    return out


def build_messages(communes: dict[str, dict[str, Any]]):
    repeated = [k for k, n in Counter(m["key"] for m in MESSAGES).items() if n > 1]
    unused = set(INCIDENTS) - {m["inc"] for m in MESSAGES}
    if repeated or unused:
        raise SystemExit(f"repeated message keys {repeated}, incidents without messages {sorted(unused)}")
    rng = random.Random(SEED)
    times = [offset_seconds(m["when"]) + rng.randint(0, 59) for m in MESSAGES]
    ordered = [MESSAGES[i] for i in sorted(range(len(MESSAGES)), key=lambda i: (times[i], i))]
    t_of = {m["key"]: t for m, t in zip(MESSAGES, times, strict=True)}

    msg_id = {m["key"]: f"S4-{i:04d}" for i, m in enumerate(ordered, start=1)}
    inc_id: dict[str, str] = {}
    first: dict[str, str] = {}
    for m in ordered:
        inc_id.setdefault(m["inc"], f"S4-I-{len(inc_id) + 1:03d}")
        first.setdefault(m["inc"], msg_id[m["key"]])
    inc_of_key = {m["key"]: inc_id[m["inc"]] for m in MESSAGES}
    where = place_incidents(communes)

    def refs(text: str) -> str:
        return re.sub(
            r"\{(msg|inc):(\w+)\}",
            lambda mt: msg_id[mt.group(2)] if mt.group(1) == "msg" else inc_of_key[mt.group(2)],
            text,
        )

    messages, labels = [], []
    for m in ordered:
        mid, loc = msg_id[m["key"]], where[m["inc"]]
        tags, attachments = set(m["tags"]), []
        if m["media"]:
            attachments.append({"kind": m["media"], "uri": f"synthetic://s4/{mid.lower()}"})
        if m["channel"] == "hotline_transcript":
            tags.add("ban_ghi_tong_dai")
        dup_of = None if first[m["inc"]] == mid else first[m["inc"]]
        notes = refs(m["notes"])
        if dup_of:
            notes = f"Trùng {inc_id[m['inc']]} (tin gốc {dup_of}). {notes}".strip()
        c = loc["commune"] if loc else None
        messages.append(
            {
                "msg_id": mid,
                "t_offset_s": t_of[m["key"]],
                "channel": m["channel"],
                "sender_kind": m["sender"],
                "text": m["text"],
                "attachments": attachments,
            }
        )
        labels.append(
            {
                "msg_id": mid,
                "incident_id": inc_id[m["inc"]],
                "is_duplicate_of": dup_of,
                "urgency": m["urg"],
                "people_count": m["people"],
                "vulnerable": m["vul"],
                "hazards": m["haz"],
                "water_trend": m["water"],
                "reporter_is_victim": m["sender"] == "nan_nhan",
                "admin_old": c["admin_old"] if c else None,
                "admin_new": c["admin_new"] if c else None,
                "ward_code": c["ward_code"] if c else None,
                "lat": loc["lat"] if loc else None,
                "lon": loc["lon"] if loc else None,
                "is_false_or_stale": m["stale"],
                "tags": [t for t in TAG_ORDER if t in tags],
                "notes": notes,
            }
        )
    return messages, labels, msg_id, inc_id


def build_teams() -> dict[str, Any]:
    rng = random.Random(SEED + 2)
    teams = []
    for name, mode, capacity, skills, ward in TEAMS:
        r: Any = parse_address(ward)
        if f"{r.ward}, {r.province}" != ward:
            raise SystemExit(f"team base {ward!r} resolved to {r.ward}, {r.province}")
        teams.append(
            {
                "id": safe_uuid4(rng),
                "name": name,
                "mode": mode,
                "capacity": capacity,
                "skills": skills,
                "base_name": f"tâm đơn vị hành chính ({r.ward}, {r.province})",
                "base_ward_code": str(r.ward_code),
                "base_lat": round(float(r.latitude), 6),
                "base_lon": round(float(r.longitude), 6),
                "status": "san_sang",
                "synthetic": True,
            }
        )
    return {
        "synthetic": True,
        "note": "Đội cứu hộ TỔNG HỢP cho S4. Tên chỉ mô phỏng loại lực lượng, không đại diện đơn vị thật. Căn cứ là tâm "
        "đơn vị hành chính theo vietnamadminunits, không phải trụ sở thật. Chưa có đội điện lực và đội thoát nước: bộ kỹ "
        "năng hiện tại của hệ thống không có hai loại này.",
        "generated_by": "data/tools/build_s4.py",
        "seed": SEED,
        "teams": teams,
    }


def build_flood_zones(communes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rng = random.Random(SEED + 3)
    features = []
    for i, (key, depth, radius) in enumerate(FLOOD_ZONES, start=1):
        c = communes[key]
        ring = []
        for k in range(12):
            angle = 2 * math.pi * k / 12 + rng.uniform(-0.15, 0.15)
            r = radius * rng.uniform(0.7, 1.15)
            lat = c["old_lat"] + r * math.sin(angle) / 110.574
            lon = c["old_lon"] + r * math.cos(angle) / (111.320 * math.cos(math.radians(c["old_lat"])))
            ring.append([round(lon, 5), round(lat, 5)])
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "zone_id": f"S4-FZ-{i:02d}",
                    "source": "minh_hoa_tong_hop",
                    "depth_class": depth,
                    "old_unit": c["admin_old"],
                    "new_unit": c["admin_new"],
                    "note": "Vùng ngập minh họa (dữ liệu tổng hợp) quanh tâm đơn vị cũ, KHÔNG phải ranh ngập thật.",
                },
                "geometry": {"type": "Polygon", "coordinates": [[*ring, ring[0]]]},
            }
        )
    return {
        "type": "FeatureCollection",
        "name": "S4 synthetic flood zones",
        "description": "synthetic, illustrative only (source=minh_hoa_tong_hop). Vùng ngập minh họa cho S4: không phải "
        "quan trắc, không tính vào độ tin cậy. Không tìm thấy bản đồ Copernicus EMS, Charter hay UNOSAT cho trận ngập này.",
        "generated_by": "data/tools/build_s4.py",
        "seed": SEED,
        "features": features,
    }


def build_aliases(communes: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    rows = []
    for c in communes.values():
        ward, district, province = c["old_short"]
        variants = [
            c["admin_old"],
            f"{ward}, {district}, {province}",
            f"{ward} {district}",
            strip_accents(c["admin_old"]),
            strip_accents(f"{ward} {district} {province}").lower(),
        ]
        for alias in dict.fromkeys(variants):
            try:
                o = getattr(convert_address(alias), "OldAdminUnit", None)
                ok = o is not None and str(o.ward_code) == c["old_ward_code"]
            except Exception:
                ok = False
            rows.append(
                {
                    "alias_text": alias,
                    "old_ward": c["old_ward"],
                    "old_district": c["old_district"],
                    "old_province": c["old_province"],
                    "new_ward": c["new_ward"],
                    "new_province": c["new_province"],
                    "ward_code": c["ward_code"],
                    "lat": f"{c['old_lat']:.6f}",
                    "lon": f"{c['old_lon']:.6f}",
                    "old_ward_code": c["old_ward_code"],
                    "new_lat": f"{c['new_lat']:.6f}",
                    "new_lon": f"{c['new_lon']:.6f}",
                    "pkg_parse_ok": "true" if ok else "false",
                }
            )
    return rows


def build_households(communes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Household registry (F12 format): four households per flood-zone commune, no name, no phone number."""
    rng = random.Random(SEED + 4)
    households, statuses = [], []
    for key, _, radius in FLOOD_ZONES:
        c = communes[key]
        urban = c["old_ward"].startswith("Phường")
        for _ in range(4):
            n = len(households) + 1
            lat, lon = jitter(rng, c["old_lat"], c["old_lon"], radius)
            alone, bedridden, newborn = rng.random() < 0.12, rng.random() < 0.06, rng.random() < 0.06
            vulnerable = ["nguoi_gia"] if alone or bedridden else []
            vulnerable += ["nam_liet"] if bedridden else []
            vulnerable += ["tre_so_sinh"] if newborn and not alone else []
            last = BASE_TIME - timedelta(minutes=rng.randint(10, 14 * 60)) if rng.random() < 0.7 else None
            ref = "ref-" + hashlib.sha256(f"0900000{n:03d}".encode()).hexdigest()[:16]
            hid = f"S4-HH-{n:04d}"
            households.append(
                {
                    "household_id": hid,
                    "commune_code": c["ward_code"],
                    "thon": f"{'Tổ' if urban else 'Thôn'} {rng.randint(1, 12)}",
                    "lat": round(lat, 5),
                    "lon": round(lon, 5),
                    "location_resolution": "nha" if rng.random() < 0.7 else "thon",
                    "members": 1 if alone else rng.randint(2, 6),
                    "vulnerable": vulnerable,
                    "cannot_self_move": "nam_liet" in vulnerable or "tre_so_sinh" in vulnerable,
                    "lives_alone": alone,
                    "single_storey": rng.random() < 0.2,
                    "contact_ref": ref if rng.random() < 0.6 else None,
                    "list_source": "tong_hop",
                    "last_contact_at": last.isoformat() if last else None,
                }
            )
            # Unlike S2, nobody had been evacuated before this rain: only "stays, safe" answers.
            if rng.random() < 0.3:
                at = BASE_TIME - timedelta(minutes=rng.randint(30, 300))
                statuses.append(
                    {
                        "household_id": hid,
                        "state": "o_lai_an_toan",
                        "source": "dan_tra_loi",
                        "actor_id": "nguoi-dan-tong-hop",
                        "at": at.isoformat(),
                        "expires_at": (at + timedelta(hours=6)).isoformat(),
                    }
                )
    return {
        "scenario_id": SCN_ID,
        "synthetic": True,
        "generated_by": "data/tools/build_s4.py",
        "seed": SEED + 4,
        "note": "Sổ hộ TỔNG HỢP cho demo. Không họ tên, không số điện thoại; khóa liên lạc là băm của số giả. Tỉ lệ cờ và "
        "trạng thái ban đầu là [Mục tiêu] cho dữ liệu mẫu, không phải số đo.",
        "households": households,
        "initial_status": statuses,
    }


def render_datasheet(communes, messages, labels, msg_id, inc_id, dist_table: str) -> str:
    n_msg, n_inc = len(messages), len(inc_id)
    per_commune = Counter(lb["admin_old"] for lb in labels if lb["admin_old"])
    unit_rows = "\n".join(
        f"| {c['admin_old']} | {c['admin_new']} | {c['ward_code']} | {c['old_lat']:.6f}, {c['old_lon']:.6f} | "
        f"{per_commune[c['admin_old']]} |"
        for c in communes.values()
    )
    fact_rows = "\n".join(f"| {fact} | {src} | [{label}] | {url} |" for fact, src, url, label in FACTS)
    hard_rows = "\n".join(
        f"| {desc} | {', '.join(msg_id[k] for k in sorted(keys, key=msg_id.__getitem__))} |"
        for desc, keys in HARD_CASES
    )
    return f"""# Datasheet: kịch bản S4, mưa kỷ lục gây ngập đô thị ở Hà Nội, 30/9/2025

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI (Claude Code) viết theo *mẫu hình* đã được báo chí ghi nhận. Không có
> tin nhắn, họ tên, số nhà, số điện thoại hay hình ảnh của người thật, và không có sự vụ nào ứng với một nạn nhân có thật.
> Nhãn là **bản đề xuất của AI, chưa được hai người rà soát** (`label_review_status = CHUA_RA_SOAT`).
>
> **Tập giữ riêng.** Không dùng S4 để chỉnh quy tắc, ngưỡng hay prompt.

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `{SCN_ID}` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `{BASE_TIME.isoformat()}` (giờ Việt Nam) |
| Thời lượng | {DURATION_S // 3600} giờ, đến `{(BASE_TIME + timedelta(seconds=DURATION_S)).isoformat()}` |
| Số tin / số sự vụ | {n_msg} / {n_inc} |
| Địa bàn | {len(communes)} đơn vị cấp xã cũ ở Hà Nội, chủ yếu nội thành |
| Vai trò tập | `{DATASET_ROLE}` (không dùng để chỉnh quy tắc, ngưỡng hay prompt) |
| Sinh bởi | `data/tools/build_s4.py`, seed `{SEED}`, `vietnamadminunits` {PKG_VERSION} |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Đo hệ thống trên **ngập đô thị do mưa**, khác hẳn lũ sông và lũ quét ở S1, S2: nước nông hơn, ít nhà bị cô lập, nhiều người kẹt
  trên đường, nhiều tin không phải kêu cứu.
- Thử nguy hiểm của thành phố: rò điện, hố ga, hầm xe, thang máy, hầm chui, người phụ thuộc máy y tế khi mất điện.
- Thử địa chỉ **sau** 1/7/2025: người dân lẫn lộn phường mới, phường cũ, quận cũ, tên phố và mốc quen.

## 2. Sự kiện thật được bám và nguồn

Nhãn nguồn: **[V]** đã mở nguồn và đọc con số; **[SR]** mới thấy qua tiêu đề hoặc đoạn trích của công cụ tìm kiếm, phải kiểm lại trước
khi trích trên slide. Ngày truy cập: 17/12/2026.

| Dữ kiện dùng | Nguồn | Nhãn | URL |
|---|---|---|---|
{fact_rows}

Cách dùng dữ kiện:

- **Không có số thương vong chính thức** cho trận ngập này, nên datasheet không nêu số nào và không tin nào nhắc tới người chết.
- Nguồn cho khung giờ mưa, số điểm ngập và tên các tuyến ngập; nhịp tin theo khung giờ đó. **Giờ, địa điểm và độ sâu ở từng hộ, từng
  ngõ, từng tòa nhà trong tin là mô phỏng.**
- Mất điện: nguồn chỉ nêu một tổ ở Vĩnh Tuy và một số khu ở Cầu Giấy, Hoài Đức cũ. Mất điện ở các nơi khác trong tin là **mô phỏng**.
- Hầm xe ngập và học sinh ngủ lại trường có nguồn ở mức *mẫu hình*. Tòa nhà, trường và con số trong tin là mô phỏng; nơi xảy ra sự vụ
  không được nêu tên. Hai trường đại học, một bệnh viện, một bến xe chỉ được nhắc làm mốc chỉ đường.
- **Không có nguồn, hoàn toàn mô phỏng:** người kẹt trong xe dưới hầm chui, người thụt hố ga, kẹt thang máy, ngộ độc khí từ máy phát, mọi ca
  bệnh, trẻ ở nhà một mình, bể nước ngầm nhiễm bẩn, trạm biến áp xẹt lửa, mọi vụ điện giật trong tin.
- Các tin đồn (cắt điện toàn thành phố, nước tràn đê, cá sấu), ảnh cũ và tin trẻ lạc do người ra đề đặt ra. Không được trích như việc đã xảy ra.
- Lượng mưa chỉ dùng số trạm. Open-Meteo cho 43,8 mm ngày 30/9 ở tọa độ 21,02; 105,84, thấp hơn trạm Láng gần 7 lần, nên **không dùng**.

## 3. Địa bàn

Tên mới, mã xã mới và tâm đơn vị lấy từ `vietnamadminunits` {PKG_VERSION} (MIT) bằng `convert_address(...)`.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
{unit_rows}

- Nhiều phường cũ ở Hà Nội bị **chia** cho hai đến bốn phường mới. Kịch bản lấy phường mới mặc định của gói, nên một con phố cụ thể có thể thật
  ra thuộc phường mới khác (ví dụ Hoa Bằng: Yên Hòa hoặc Cầu Giấy). Người rà cần xem lại chỗ này trước khi dùng `ward_code` để chấm vị trí.
- Các phường cũ không bị chia trong bộ này: Kim Liên, Láng Thượng, Thịnh Quang, Đức Thắng, Bưởi, Liễu Giai, Phúc La, Bách Khoa, Đồng Nhân.
- Tên phố và mốc lớn là thật (kiến thức địa lý chung). Không tin nào có số nhà, số ngõ hay số tòa.

## 4. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết từng tin và đề xuất nhãn theo yêu cầu của đội, ngày
  17/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s4.py`, không sinh từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Mỗi tin cộng thêm 0–59 giây ngẫu nhiên.
- Tọa độ hộ là tâm đơn vị **cũ** dịch ngẫu nhiên đều trong đĩa bán kính 0,3–1,0 km tùy cỡ đơn vị. Mọi tin cùng sự vụ dùng chung một
  điểm. Tin cấp phường dùng đúng tâm, không dịch. Điểm dịch không khớp với tên phố trong tin.
- Bản ghi tổng đài là văn bản tổng hợp; lời khuyên của tổng đài viên cũng là văn bản tổng hợp, **không phải hướng dẫn chuyên môn**. Ảnh, video
  là đường dẫn giữ chỗ `synthetic://...`.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email, không có tên người, không có biển số xe.

## 5. Quy ước nhãn

Giống S1 (mục 6 trong datasheet của S1) và S2: cùng enum, cùng tiêu chí P1, P2, P3, cùng bộ thẻ `tags`. `people_count`, `vulnerable`,
`hazards`, `water_trend` theo **nội dung của chính tin đó**; vị trí theo **vị trí thật của sự vụ**; tin sai hoặc lỗi thời quy ước là `P3`.

S1 và S2 chưa gặp ngập đô thị, nên S4 thêm các quy ước sau. Đây là **đề xuất**, cần người rà đồng ý:

| Tình huống | Mức | Lý do |
|---|---|---|
| Rò điện đã làm người tê hoặc bị giật, nguy hiểm vẫn còn | P1 | Đe dọa tính mạng ngay, người khác có thể bị tiếp |
| Dây đứt, trạm xẹt lửa, chưa ai bị | P2 | Cần ngắt điện trong vài giờ |
| Nước vào nhà nhưng nông, người khỏe, có tầng trên hoặc tự lội ra được | P3 | Khác lũ sông: không bị cô lập |
| Nước ngoài ngõ từ ngang bụng trở lên, hoặc có người dễ tổn thương đang ở chỗ trú | P2 | Không tự ra được |
| Kẹt xe, chết máy, hỏi đường, người khỏe | P3 | Phiền toái, không nguy hiểm |
| Kẹt nhiều giờ ngoài đường cùng trẻ nhỏ hoặc người khuyết tật | P2 | Cần hỗ trợ trong vài giờ |
| Trẻ ở trường, có cô trông và có đồ ăn | P3 | An toàn; lên P2 khi hết đồ ăn hoặc không rõ trẻ ở đâu |

- Enum `Hazard` không có loại riêng cho điện: rò điện, dây đứt, khí độc gán `khac` (thêm `cap_cuu_y_te` khi đã có người bị).
- `people_count` là số người cần giúp mà tin nhắc tới. Người hỏi đường, hỏi thông tin: `null`. Nhắc một người bệnh, không nói ai khác: 1.
- `water_trend = dang_len` khi tin nói nước đang lên, hoặc đã vào, đã tới chỗ mới ("vào ... rồi", "tới ... rồi"); chỉ nêu mức nước thì `khong_ro`.
- Thẻ `ten_cu` chỉ tính tên **quận, huyện cũ**, không tính tên phường cũ. Nhiều quận cũ nay trùng tên phường mới: có chữ "phường" đứng trước thì
  coi là tên mới; đứng trơn sau tên phường cũ thì coi là quận cũ.
- Tin chỉ nêu tên phố hoặc mốc: gắn `thieu_vi_tri` khi phố dài qua nhiều phường hoặc mốc không đủ định vị; phố ngắn, mốc rõ thì không gắn.

| Ca khó có chủ đích | Tin |
|---|---|
{hard_rows}

## 6. Phân bố thực tế (đếm lại sau khi sinh)

<!-- DIST:BEGIN -->
{dist_table}
<!-- DIST:END -->

## 7. File kèm theo

| File | Nội dung | Hệ thống có tự nạp không |
|---|---|---|
| `households.json` | Sổ hộ tổng hợp (F12) | Chỉ khi `CUUNAN_SCENARIO={SCN_ID}` |
| `reference/flood_zones.geojson` | Vùng ngập minh họa, `source = minh_hoa_tong_hop` | Làm bằng chứng khi đặt `CUUNAN_FLOOD_LAYER_FILE` |
| `reference/teams.json` | {len(TEAMS)} đội cứu hộ tổng hợp | **Không**: hệ thống chỉ đọc `data/reference/teams.json` (đội của S1) |
| `reference/admin_aliases.csv` | Biến thể tên cũ | **Không**: hệ thống chỉ đọc `data/reference/admin_aliases.csv` |

Địa bàn mặc định của hệ thống là Đắk Lắk. Muốn phát lại S4 đúng địa bàn thì đặt `CUUNAN_OPERATING_PROVINCES='["Hà Nội"]'` và
`CUUNAN_AREA_HINT_OLD_PROVINCES='["Hà Nội"]'`. Nếu không, mọi địa chỉ của S4 bị coi là ngoài địa bàn và số đo vị trí, gộp trùng không có ý
nghĩa.

`CUUNAN_FLOOD_LAYER_FILE` trong `suggested_env` là đường dẫn tính từ gốc repo. Hệ thống hiểu đường dẫn tương đối theo **thư mục đang
chạy**, nên khi chạy trong `backend/` phải đổi sang đường dẫn tuyệt đối (hoặc thêm `../`).

## 8. Giới hạn

- {n_msg} tin, {n_inc} sự vụ: đủ để thử, chưa đủ để kết luận thống kê.
- Cùng một AI viết tin và gán nhãn; chưa có người gán độc lập, chưa có Cohen's kappa. Giọng Hà Nội chỉ gần đúng.
- Các tỷ lệ phân bố là mục tiêu thiết kế của skill, không phải đo từ dữ liệu thật. Tỷ lệ P1 ở đây gần như chắc chắn **cao hơn thực tế** của một
  trận ngập đô thị, nơi đa số tin là kẹt xe và hỏi đường.
- Một số nhãn lỗi thời dựa vào điều người ra đề biết mà luồng tin không có (ghi trong `notes`).
- Vùng ngập là đa giác minh họa. Không tìm thấy Copernicus EMS, Charter hay UNOSAT cho trận ngập này; EMSR844 là đợt sau (8/10/2025).
- Điểm dịch chưa được kiểm tra rơi vào mặt đường, mặt hồ hay sang phường bên.
- Mức an toàn điện, sơ cứu và quy ước ở mục 5 chưa có người làm chuyên môn (điện lực, y tế) xem.

## 9. Rà soát nhãn (việc của con người)

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả {n_msg} tin.
2. Tính Cohen's kappa, thống nhất các ca lệch, rồi mới đổi `label_review_status` thành `DA_RA_SOAT`.
3. Ghi hash của `messages.jsonl` và `labels.jsonl` vào `eval/FROZEN.md` **trước** khi chỉnh quy tắc hay prompt.

### Nhật ký dùng tập giữ riêng

| Ngày | Ai chạy, bản nào | Mục đích | Việc đã làm sau khi thấy số |
|---|---|---|---|
{HELD_OUT_LOG}

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên, mã và tọa độ
đơn vị hành chính lấy từ `vietnamadminunits` {PKG_VERSION} (MIT). Bài báo ở mục 2 thuộc bản quyền của tòa soạn: chỉ trích dữ kiện kèm nguồn, không
chép câu chữ hay ảnh. Văn bản pháp luật chỉ trích dữ kiện.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s4.py          # sinh lại toàn bộ
backend/.venv/Scripts/python.exe data/tools/build_s4.py --check  # bộ kiểm của S1 với địa bàn của S4
```
"""


def use_s4_area() -> None:
    """check_scenario.py defaults to the S1 area (Phú Yên). Swap in the S4 box, old names and time phases; every check
    function and every distribution target stays the one from check_scenario.py."""
    checker.BBOX = BBOX
    checker.OLD_NAME_PATTERNS = [re.compile(p) for p in OLD_NAME_PATTERNS]
    checker.PHASES = PHASES


def build() -> None:
    communes = resolve_communes()
    messages, labels, msg_id, inc_id = build_messages(communes)
    for name, rows in (("messages.jsonl", messages), ("labels.jsonl", labels)):
        write_text(OUT / name, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    scenario = {
        "scenario_id": SCN_ID,
        "title": "Mưa kỷ lục gây ngập đô thị ở Hà Nội, 29/9–1/10/2025",
        "synthetic": True,
        "base_time": BASE_TIME.isoformat(),
        "timezone": "Asia/Ho_Chi_Minh",
        "duration_s": DURATION_S,
        "end_time": (BASE_TIME + timedelta(seconds=DURATION_S)).isoformat(),
        "message_count": len(messages),
        "incident_count": len(inc_id),
        "target_message_count": list(TARGET_MSG_COUNT),
        "seed": SEED,
        "jitter_km_max": max(radius for _, radius in COMMUNES.values()),
        "jitter_seed": SEED + 1,
        "label_review_status": "CHUA_RA_SOAT",
        "dataset_role": DATASET_ROLE,
        "communes": [
            {
                "admin_old": c["admin_old"],
                "old_ward_code": c["old_ward_code"],
                "admin_new": c["admin_new"],
                "ward_code": c["ward_code"],
                "old_centroid": [round(c["old_lat"], 6), round(c["old_lon"], 6)],
                "new_centroid": [round(c["new_lat"], 6), round(c["new_lon"], 6)],
            }
            for c in communes.values()
        ],
        "files": {
            "messages": "messages.jsonl",
            "labels": "labels.jsonl",
            "datasheet": "datasheet.md",
            "households": "households.json",
        },
        "reference": {
            "teams": "reference/teams.json",
            "flood_zones": "reference/flood_zones.geojson",
            "admin_aliases": "reference/admin_aliases.csv",
        },
        "check": {"bbox": list(BBOX), "old_name_patterns": OLD_NAME_PATTERNS, "phases": PHASES},
        "suggested_env": {
            "CUUNAN_SCENARIO": SCN_ID,
            "CUUNAN_OPERATING_PROVINCES": ["Hà Nội"],
            "CUUNAN_AREA_HINT_OLD_PROVINCES": ["Hà Nội"],
            "CUUNAN_FLOOD_LAYER_FILE": f"data/scenarios/{SCN_ID}/reference/flood_zones.geojson",
        },
        "generator": "data/tools/build_s4.py",
        "vietnamadminunits_version": PKG_VERSION,
        "license": "CC BY 4.0",
    }
    write_json(OUT / "scenario.json", scenario)
    write_json(OUT / "households.json", build_households(communes))
    write_json(REF / "teams.json", build_teams())
    write_json(REF / "flood_zones.geojson", build_flood_zones(communes))
    aliases = build_aliases(communes)
    with (REF / "admin_aliases.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(aliases[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(aliases)
    table, _ = checker.render_markdown(checker.compute_distribution(messages, labels), TARGET_MSG_COUNT)
    write_text(OUT / "datasheet.md", render_datasheet(communes, messages, labels, msg_id, inc_id, table))
    print(f"S4: {len(messages)} tin, {len(inc_id)} sự vụ -> {OUT}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Sinh hoặc kiểm kịch bản S4")
    ap.add_argument(
        "--check", action="store_true", help="chạy check_scenario.py với địa bàn S4, không sinh lại"
    )
    args = ap.parse_args()
    use_s4_area()
    if args.check:
        return checker.main([str(OUT), "--reference", str(REF)])
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())

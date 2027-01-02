"""Build replay scenario S3 (historic floods in central Vietnam: Huế - Đà Nẵng - Quảng Ngãi, 26/10-5/11/2025).

Deterministic: the same package version and seed always give the same files. Offline.

Run from the repo root, with the backend environment:
    export PYTHONIOENCODING=utf-8
    backend/.venv/Scripts/python.exe data/tools/build_s3.py
    backend/.venv/Scripts/python.exe data/tools/build_s3.py --check

Every message text below is SYNTHETIC. It was written by an AI assistant following reported *patterns* of the
real event (see datasheet.md); it is not a real person's message and does not depict an identifiable victim.
Phones use the 0900000xxx convention only. This is the CALIBRATION set: rules and thresholds may be tuned on it, so
a score on S3 must never be reported as a held-out result.

Outputs, all inside data/scenarios/S3-lu-mien-trung-2025-10/:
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
from build_s1 import HDR, TAG_ORDER, jitter, lower_first, safe_uuid4, strip_accents  # noqa: E402

SEED = 20251027
DATA = Path(__file__).resolve().parents[1]
SCN_ID = "S3-lu-mien-trung-2025-10"
OUT = DATA / "scenarios" / SCN_ID
REF = OUT / "reference"
TZ = timezone(timedelta(hours=7))
BASE_TIME = datetime(2025, 10, 26, 18, 0, 0, tzinfo=TZ)
DURATION_S = 228 * 3600  # to 5/11/2025 06:00
TARGET_MSG_COUNT = (110, 120)
PKG_VERSION = version("vietnamadminunits")
DATASET_ROLE = "hieu_chuan"  # calibration set, one of the three values the evaluator knows
COMPARE_WITH = ("S1-dong-dak-lak-2025-11", "S2-yagi-bac-bo-2024-09")  # --check: no copied sentences
SHINGLE = 7  # words in a row

# ------------------------------------------------------------------ geography
# Units as they stood right before 1/7/2025, all real. key -> (address, jitter radius in km: small for urban wards)
COMMUNES: dict[str, tuple[str, float]] = {
    "HVI": ("phường Hương Vinh, quận Phú Xuân, thành phố Huế", 0.8),
    "QTH": ("xã Quảng Thành, huyện Quảng Điền, thành phố Huế", 1.2),
    "QPH": ("xã Quảng Phước, huyện Quảng Điền, thành phố Huế", 1.2),
    "PSO": ("xã Phong Sơn, thị xã Phong Điền, thành phố Huế", 1.5),
    "HTO": ("xã Hương Toàn, thị xã Hương Trà, thành phố Huế", 1.2),
    "TUH": ("phường Tứ Hạ, thị xã Hương Trà, thành phố Huế", 0.8),
    "KLO": ("phường Kim Long, quận Phú Xuân, thành phố Huế", 0.5),
    "VDA": ("phường Vỹ Dạ, quận Thuận Hóa, thành phố Huế", 0.5),
    "TTH": ("xã Thủy Thanh, thị xã Hương Thủy, thành phố Huế", 1.0),
    "KTR": ("thị trấn Khe Tre, huyện Phú Lộc, thành phố Huế", 0.8),
    "HPH": ("xã Hương Phú, huyện Phú Lộc, thành phố Huế", 1.5),
    "BTH": ("xã Bình Thành, thị xã Hương Trà, thành phố Huế", 1.5),
    "LOA": ("xã Lộc An, huyện Phú Lộc, thành phố Huế", 1.2),
    "AIN": ("thị trấn Ái Nghĩa, huyện Đại Lộc, tỉnh Quảng Nam", 1.0),
    "DLA": ("xã Đại Lãnh, huyện Đại Lộc, tỉnh Quảng Nam", 1.5),
    "DHU": ("xã Đại Hưng, huyện Đại Lộc, tỉnh Quảng Nam", 1.5),
    "DDO": ("xã Đại Đồng, huyện Đại Lộc, tỉnh Quảng Nam", 1.5),
    "DCU": ("xã Đại Cường, huyện Đại Lộc, tỉnh Quảng Nam", 1.2),
    "NPH": ("xã Ninh Phước, huyện Quế Sơn, tỉnh Quảng Nam", 1.5),
    "QXU": ("xã Quế Xuân 1, huyện Quế Sơn, tỉnh Quảng Nam", 1.2),
    "DVI": ("xã Duy Vinh, huyện Duy Xuyên, tỉnh Quảng Nam", 1.2),
    "DTA": ("xã Duy Tân, huyện Duy Xuyên, tỉnh Quảng Nam", 1.2),
    "DQU": ("xã Điện Quang, thị xã Điện Bàn, tỉnh Quảng Nam", 1.2),
    "MAN": ("phường Minh An, thành phố Hội An, tỉnh Quảng Nam", 0.3),
    "CNA": ("phường Cẩm Nam, thành phố Hội An, tỉnh Quảng Nam", 0.5),
    "CKI": ("xã Cẩm Kim, thành phố Hội An, tỉnh Quảng Nam", 0.7),
    "THA": ("phường Thanh Hà, thành phố Hội An, tỉnh Quảng Nam", 0.8),
    "AVU": ("xã A Vương, huyện Tây Giang, tỉnh Quảng Nam", 1.5),
    "TTA": ("xã Trà Tân, huyện Bắc Trà My, tỉnh Quảng Nam", 1.5),
    "TLA": ("xã Tiên Lãnh, huyện Tiên Phước, tỉnh Quảng Nam", 1.5),
    "HTI": ("xã Hòa Tiến, huyện Hòa Vang, thành phố Đà Nẵng", 1.2),
    "HBA": ("xã Hòa Bắc, huyện Hòa Vang, thành phố Đà Nẵng", 1.5),
    "NDU": ("xã Nghĩa Dũng, thành phố Quảng Ngãi, tỉnh Quảng Ngãi", 1.0),
    "HDU": ("xã Hành Dũng, huyện Nghĩa Hành, tỉnh Quảng Ngãi", 1.2),
    "HTD": ("xã Hành Tín Đông, huyện Nghĩa Hành, tỉnh Quảng Ngãi", 1.5),
    "SVE": ("thị trấn Sông Vệ, huyện Tư Nghĩa, tỉnh Quảng Ngãi", 0.8),
    "CHO": ("thị trấn Châu Ổ, huyện Bình Sơn, tỉnh Quảng Ngãi", 0.8),
    "TXU": ("thị trấn Trà Xuân, huyện Trà Bồng, tỉnh Quảng Ngãi", 0.8),
    "THI": ("xã Trà Hiệp, huyện Trà Bồng, tỉnh Quảng Ngãi", 1.5),
    "TPH": ("xã Trà Phong, huyện Trà Bồng, tỉnh Quảng Ngãi", 1.5),
    "TTQ": ("xã Trà Tân, huyện Trà Bồng, tỉnh Quảng Ngãi", 1.5),
}

# Old district or province names, matched on accent-stripped lowercase text. Many new wards and communes took over
# an old district name ("xã Đại Lộc", "phường Hương Trà", "phường Hội An Tây"): right after "xã" or "phường" the name
# is the NEW unit and does not count. "Huế", "Đà Nẵng" and "Quảng Ngãi" are still provinces, so they never count.
OLD_NAME_PATTERNS = [
    r"\bquang nam\b|\bq\.? ?nam\b|\bthua thien\b|\btt\.? ?hue\b|\b(?:tp|thanh pho)\.? quang ngai\b",
    r"\bquan (?:phu xuan|thuan hoa|lien chieu|cam le|son tra|ngu hanh son|hai chau|thanh khe)\b",
    r"(?<!xa )(?<!phuong )(?<!p\. )\b(?:phong dien|quang dien|huong tra|huong thuy|phu vang|phu loc|nam dong|a luoi|"
    r"dai loc|que son|nong son|duy xuyen|dien ban|hoi an|tay giang|bac tra my|nam tra my|tien phuoc|hiep duc|tam ky|"
    r"hoa vang|nghia hanh|tu nghia|binh son|son tinh|tra bong|minh long)\b",
]

# The check block of scenario.json: check_scenario.py reads the area, the old names and the phases from it.
CHECK: dict[str, Any] = {
    "bbox": [14.7, 16.8, 107.1, 109.0],  # lat_min, lat_max, lon_min, lon_max
    "old_name_patterns": OLD_NAME_PATTERNS,
    "phases": [
        ["Đêm 26/10 đến trưa 27/10, 18:00–12:00 (mưa lớn bắt đầu)", 0, 18 * 3600],
        ["Chiều 27/10 đến 06:00 ngày 28/10 (đỉnh sông Hương 20:00)", 18 * 3600, 36 * 3600],
        ["Ngày 28/10 đến 06:00 ngày 29/10 (nước bủa vây, sạt lở)", 36 * 3600, 60 * 3600],
        ["29/10 06:00 đến 30/10 12:00 (Quảng Ngãi, đỉnh sông Thu Bồn)", 60 * 3600, 90 * 3600],
        ["30/10 12:00 đến hết 2/11 (nước rút, nhu yếu phẩm)", 90 * 3600, 174 * 3600],
        ["3/11 đến 06:00 ngày 5/11 (mưa lớn, lũ lên lại)", 174 * 3600, DURATION_S + 1],
    ],
}


# ------------------------------------------------------------------ messages
# Sự vụ không gắn với một hộ nào: household_id rỗng và lý do ghi vào notes (F04 T030), cùng quy ước với build_s1.py.
NOT_ONE_HOUSEHOLD = {
    "coi_bao": "thông báo chung cho cả khu vực",
    "bth_ngam": "tin đường sá",
    "dla_nhavh": "tin về điểm tránh lũ",
    "ghe_info": "tin hậu cần của đội tình nguyện",
    "anh_dapda": "không có sự vụ thật",
    "dvi_ghelat": "người gặp nạn trên sông, không rõ hộ",
    "ghiam_xalu": "tin đồn, không nêu hộ nào",
    "loa_ql1": "tin đường sá",
    "avu_duong": "tin đường sá",
    "loa_xekhach": "hành khách trên một xe",
    "chuyen_khoan": "không có sự vụ thật",
    "thi_xetai": "người trên một xe tải, không rõ hộ",
    "video_thungxop": "không có sự vụ thật",
    "tph_truong": "học sinh và thầy cô ở một điểm trường",
    "cki_truong": "tin về điểm tránh lũ",
    "hph_25ho": "tin về 25 hộ",
    "dta_diem": "tin về điểm sơ tán",
    "video_cau": "không có sự vụ thật",
    "ong_nuoc": "tin đồn, không nêu hộ nào",
    "tta_duong": "tin đường sá",
}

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
    pin: bool = False,
    media: str | None = None,
    notes: str = "",
) -> None:
    """Add one message. ``when`` is "day hh:mm" (day 26-31: October, else November). ``haz``, ``vul`` and ``tags``
    are space-separated enum values."""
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
            "pin": pin,
            "media": media,
            "notes": notes,
        }
    )


def call(*turns: str, end: str) -> str:
    """Synthetic hotline transcript: turns alternate operator (TĐV) and caller (NG), operator first."""
    lines = [HDR, *(f"{'NG' if i % 2 else 'TĐV'}: {t}" for i, t in enumerate(turns)), f"[{end}]"]
    return "\n".join(lines)


# Hand-written message data: keep the compact layout.
# fmt: off
# --- Đêm 26/10 đến trưa 27/10: mưa bắt đầu, nước lên ---------------------------
incident("coi_bao", None)
msg("a01", "coi_bao", "26 22:50", "zalo", "tinh_nguyen",
    "Bà con nghe còi hú rồi chứ? Thành phố báo mưa rất lớn đó. Ai ở chỗ trũng ven sông Hương, sông Bồ thì dọn lúa "
    "gạo lên cao, nạp đầy pin, xách sẵn mấy can nước sạch. Đừng đợi nước vô nhà mới tính.",
    "P3", "khac", tags="tin_chung thieu_vi_tri",
    notes="Thông tin chung, không phải yêu cầu. Việc hú còi đêm 26/10 ở Huế có nguồn, xem datasheet mục 2.")

incident("ktr_suoi", "KTR")
msg("b01", "ktr_suoi", "27 05:50", "zalo", "nan_nhan",
    "Nhà em ở thị trấn Khe Tre cũ, mưa trút suốt đêm, suối sau vườn đã lên mấp mé hàng rào. Nhà chưa ngập, 4 người "
    "đều khỏe. Cho em hỏi bữa ni xã có kêu dời đi mô chưa ạ?",
    "P3", "nuoc_dang", people=4, water="dang_len",
    notes="Câu phủ định 'chưa ngập', chỉ hỏi thông tin: P3. Lên P2 ở {msg:b02}.")

incident("qph_lua", "QPH")
msg("c01", "qph_lua", "27 07:15", "sms", "nan_nhan",
    "Quang Phuoc nuoc moi lap xap ngo, nha toi 5 nguoi ke lua len cao het roi. Chua can chi, bao truoc de xa biet "
    "thoi",
    "P3", "nuoc_dang", people=5, water="dang_len", tags="khong_dau",
    notes="Người dân tự nói chưa cần giúp: P3, như quy ước của S1.")

incident("hvi_me84", "HVI")
msg("d01", "hvi_me84", "27 08:30", "zalo", "nguoi_than",
    "Mệ ngoại em 84 tuổi ở với cậu em bên Hương Vinh, chừ là phường Hóa Châu. Nước lên tới bậc thềm rồi mà mệ đi "
    "không vững. Có đội mô chở mệ lên nhà cao tầng sớm được không, để tới tối thì khó lắm ạ.",
    "P2", "nuoc_dang", people=2, vul="nguoi_gia", water="dang_len",
    notes="Nước chưa vào nhà, còn kịp di dời ban ngày: P2. Lên P1 ở {msg:d02}. Tin dùng cả tên cũ và tên mới.")

incident("bth_ngam", "XA:BTH")
msg("e01", "bth_ngam", "27 09:10", "zalo", "tinh_nguyen",
    "Ngầm tràn trên đường vô Bình Thành nước chảy xiết, đã có người đứng gác hai đầu. Xe máy đừng cố qua. Mấy con mệ "
    "đi chợ về thì ráng đợi nước hạ, trễ một buổi còn hơn mất mạng.",
    "P3", "nuoc_dang", tags="tin_chung",
    notes="Thông tin đường sá, vị trí là tâm xã cũ. Ngầm tràn cụ thể là mô phỏng.")

incident("ngoai_xa", None)
msg("f01", "ngoai_xa", "27 10:20", "zalo", "nguoi_than",
    "Có ai ở dưới quê em không, cho em hỏi nước lên tới mô rồi? Mạ em ở nhà một mình mà điện thoại kêu tò tí te "
    "hoài, em ruột gan như lửa đốt.",
    "P2", "nuoc_dang", people=1, tags="thieu_vi_tri",
    notes="Không có địa danh nào: hỏi lại vị trí. Không rõ tuổi người mẹ nên không gán nguoi_gia.")

incident("hto_heo", "HTO")
msg("g01", "hto_heo", "27 10:50", "sms", "nan_nhan",
    "nha e o huong toan, nuoc vo chuong heo roi, 20 con heo ko biet lua di mo. nguoi thi ko sao het. ai co xe tai "
    "cho thue ko",
    "P3", "nuoc_dang", water="dang_len", tags="khong_dau teencode",
    notes="Xin hỗ trợ tài sản, người an toàn. Số 20 là số heo, không phải số người.")

incident("tth_chaythan", "TTH")
msg("h01", "tth_chaythan", "27 11:30", "web", "nan_nhan",
    "Tôi 58 tuổi, suy thận, một tuần lọc máu ba lần, lượt kế là sáng mai. Nhà ở xã Thủy Thanh cũ, nay thuộc phường "
    "Thanh Thủy. Đường ra quốc lộ ngập ngang bụng, taxi không nhận. Người chưa mệt nhưng rất lo lỡ lượt. Nhà có hai "
    "vợ chồng.",
    "P2", "cap_cuu_y_te mac_ket nuoc_dang", people=2, vul="benh_nen",
    notes="Chưa lỡ lịch lọc máu, chưa có triệu chứng: P2. Lên P1 ở {msg:h02}.")

# --- Chiều 27/10 đến rạng sáng 28/10: đỉnh sông Hương 20:00, dồn tin ------------
incident("ain_gac", "AIN")
msg("i01", "ain_gac", "27 13:20", "zalo", "nan_nhan",
    "Bầy tui ở Ái Nghĩa, Đại Lộc. Nước sông tràn tới đường bê tông trước ngõ rồi. Nhà 6 người, có gác lửng, gạo mắm "
    "đủ hai ngày. Chừ chưa cần cứu chi hết, chỉ nhắn cho mấy anh biết mà canh chừng.",
    "P3", "nuoc_dang", people=6, water="dang_len", tags="ten_cu",
    notes="Câu phủ định 'chưa cần cứu': P3. Lên P2 ở {msg:i02}.")
msg("b02", "ktr_suoi", "27 13:35", "zalo", "nan_nhan",
    "Suối tràn vô tới bếp rồi, em là nhà ở Khe Tre hồi sáng có nhắn đó. 4 người đã dọn lên nhà trên, cao hơn được "
    "nửa mét. Đường ra đầu xóm nước chảy dữ lắm, không ai dám lội.",
    "P2", "nuoc_dang mac_ket", people=4, water="dang_len",
    notes="Nước vào bếp, đường ra bị cắt, nhà trên còn khô: nâng P3 lên P2.")

incident("vda_tro", "VDA")
msg("j01", "vda_tro", "27 15:10", "zalo", "nan_nhan",
    "Tụi e là sv trọ ở Vỹ Dạ, 8 đứa, phòng trệt ngập rồi nên dồn hết lên gác. Mì với nước còn tới trưa mai. Chủ trọ "
    "gọi ko đc. Có đội mô ở gần thì ghi tên tụi e với ạ.",
    "P2", "nuoc_dang mac_ket", people=8, tags="teencode",
    notes="Có chỗ trú, đồ ăn còn một ngày: P2.")

incident("dla_nhavh", "DLA")
msg("k01", "dla_nhavh", "27 16:10", "web", "tinh_nguyen",
    "Nhà văn hóa thôn ở Đại Lãnh (xã Thượng Đức mới): 24 người đang tránh lũ, có 6 đứa nhỏ với một chị bầu 5 tháng. "
    "Nước cách nền chừng bốn tấc, lên đều đều. Ngập nữa thì phải dắt nhau lên đồi. Xin áo mưa, đèn pin và người dẫn "
    "đường.",
    "P2", "nuoc_dang thieu_nhu_yeu_pham", people=24, vul="tre_em thai_phu", water="dang_len",
    notes="Điểm tránh lũ chưa ngập: P2. Lên P1 ở {msg:k02}.")

incident("ghe_info", None)
msg("l01", "ghe_info", "27 16:30", "zalo", "tinh_nguyen",
    "Đò máy của nhóm em hết xăng giữa chừng, đang tấp vô bờ sông Bồ. Ai có can xăng cho xin hai chục lít để tụi em "
    "chạy tiếp, chớ còn nhiều nhà đang đợi lắm.",
    "P3", "khac", tags="tin_chung thieu_vi_tri",
    notes="Tin hậu cần của đội tình nguyện, không phải người gặp nạn. Sông Bồ chảy qua nhiều xã: thiếu vị trí.")

incident("dcu_mai", "DCU")
msg("m01", "dcu_mai", "27 16:45", "zalo", "nan_nhan",
    "Cứu nhà tui với bà con ơi! Hồi trưa nước mới tới ngõ mà chừ ngang ngực. 6 người leo hết lên mái ngói rồi, có "
    "hai đứa nhỏ 3 tuổi với 8 tuổi. Đại Cường, nhà sát trạm biến áp.",
    "P1", "nuoc_dang mac_ket", people=6, vul="tre_em", water="dang_len",
    notes="Trên mái nhà, có trẻ nhỏ, nước đang lên: P1.")

incident("hph_dat", "HPH")
msg("n01", "hph_dat", "27 17:05", "zalo", "nan_nhan",
    "Sau đồi nổ lụp bụp rồi đất chảy xuống lấp mất nửa cái giếng. Nhà em ở Hương Phú, Nam Đông, 5 người đang ôm đồ "
    "chạy qua nhà o ở phía dưới. Đường lớn có bị sạt chỗ mô không mọi người?",
    "P2", "sat_lo", people=5, tags="ten_cu",
    notes="Sạt nhỏ, cả nhà đang tự rời đi: P2. Lên P1 ở {msg:n02}. Huyện Nam Đông đã nhập vào huyện Phú Lộc từ đầu "
          "2025 nhưng người dân vẫn gọi tên cũ.")

incident("dhu_phoi", "DHU")
msg("o01", "dhu_phoi", "27 17:20", "zalo", "nguoi_than",
    "Em đang ở Đà Nẵng, cả nhà ngoại ở Đại Hưng, Đại Lộc. Nghe nói trong nớ đường sá đứt hết, xe không vô được. Ông "
    "ngoại em bệnh phổi mạn, thuốc xịt chắc còn hai ba ngày. Có đoàn mô đi vô không ạ?",
    "P2", "cap_cuu_y_te mac_ket", vul="nguoi_gia benh_nen", tags="ten_cu",
    notes="Bị chia cắt, sắp hết thuốc nhưng chưa có triệu chứng cấp: P2.")

incident("dta_giacu", "DTA")
msg("p01", "dta_giacu", "27 17:30", "sms", "nan_nhan",
    "Duy Tan, hai vo chong gia, toi 83, ba nha toi 79. Nuoc vo nha toi dau goi, len cham. Toi leo len gac lung duoc "
    "con ba dau khop dung duoi ni. Nho nguoi toi phu do ba len",
    "P2", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", water="dang_len", tags="khong_dau",
    notes="Nhà có gác nhưng một người không leo được, nước lên chậm, trời còn sáng: P2. Ranh giới P1/P2, cần người "
          "rà. Lên P1 ở {msg:p02}.")

incident("hti_liet", "HTI")
msg("q01", "hti_liet", "27 18:00", "zalo", "nan_nhan",
    "Thôn em ở Hòa Tiến, Hòa Vang, nước ngập đường chừng sáu tấc, nhà nền cao nên trong nhà chưa ngập. Có bà nội 88 "
    "tuổi nằm liệt. Cho em hỏi nên chở bà đi trước hay đợi thêm ạ?",
    "P2", "nuoc_dang", vul="nguoi_gia nam_liet", tags="ten_cu",
    notes="Người nằm liệt trên 80 tuổi nhưng nhà chưa ngập, còn kịp di dời: P2. Ranh giới P1/P2, cần người rà.")
msg("m02", "dcu_mai", "27 18:20", "zalo", "nguoi_than",
    "Vợ chồng anh em với 2 cháu nhỏ và ông bà nội kẹt trên mái ngói ở Đại Cường, Đại Lộc, Quảng Nam cũ. Mưa xối từ "
    "chiều tới chừ, ai đi ngang ghé giùm. Máy em 0900000361, em đang ở Bình Dương.",
    "P1", "mac_ket nuoc_dang", people=6, vul="tre_em nguoi_gia", tags="ten_cu sdt",
    notes="Người thân bổ sung: trong 6 người có ông bà nội.")

incident("klo_dotquy", "KLO")
msg("r01", "klo_dotquy", "27 18:40", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Alo, ba tui méo miệng, nói ú ớ, tay phải xụi lơ rồi, mới đây thôi!",
         "Ông bao nhiêu tuổi, nhà mình ở đâu ạ?",
         "66 tuổi. Kim Long, thành phố Huế. Đường trước nhà nước tới ngực, xe không vô được.",
         "Nhà có mấy người? Ông còn thở đều không chị?",
         "Ba người. Thở được mà kêu không trả lời.",
         "Chị đặt ông nằm nghiêng, đừng cho ăn uống chi. Tôi báo ca nô với cấp cứu ngay.",
         end="Cuộc gọi kết thúc sau 1 phút 12 giây"),
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=3, vul="nguoi_gia",
    notes="Dấu hiệu đột quỵ, đường bị cắt: P1. 'Thành phố Huế' vẫn là tên hiện hành nên không gắn ten_cu.")

incident("qth_2ho", "QTH")
msg("s01", "qth_2ho", "27 19:10", "zalo", "nan_nhan",
    "Nhà em ở Quảng Thành, 4 người đã lên tra, tạm ổn. Mà o hàng xóm 70 tuổi ở một mình, nhà thấp hơn nhà em cả nửa "
    "mét, hồi chiều em kêu o dậy không nổi. Em không có ghe để qua. Ai có ghe thì ghé nhà o trước giùm.",
    "P2", "nuoc_dang mac_ket", people=4, vul="nguoi_gia", tags="hai_ho",
    notes="Tin gộp hai hộ: hộ người báo tạm ổn trên tra (gác gỗ) nên P2; hộ người hàng xóm là sự vụ {inc:t01}.")
msg("d02", "hvi_me84", "27 19:40", "zalo", "nan_nhan",
    "Hương Vinh đây, nước vô nhà ngang lưng quần rồi mà còn lên nữa. Tui đang cõng mạ tui 84 tuổi đứng trên bộ phản. "
    "Cúp điện tối hù, nhà không có tra chi hết. Cứu mạ con tui với!",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", water="dang_len",
    notes="Người trên 80 tuổi, nhà không có chỗ trú cao, nước đang lên ban đêm: nâng P2 lên P1.")

incident("anh_dapda", None)
msg("u01", "anh_dapda", "27 19:50", "zalo", "tinh_nguyen",
    "Đập Đá chiều ni đây trời ơi, nước lút tới ngọn đèn đường luôn, ai ở Huế coi mà chạy đi!!! Chia sẻ lẹ lên",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="image",
    notes="Theo người ra đề, ảnh lấy từ một trận lụt cũ: tin sai. Không có người cần cứu.")

incident("dvi_ghelat", "DVI")
msg("v01", "dvi_ghelat", "27 20:05", "hotline_transcript", "tinh_nguyen",
    call("Tổng đài xin nghe.",
         "Có ghe lật, ghe lật chỗ Duy Vinh, Duy Xuyên! Hai người, một người ôm được trụ điện, người kia tui không "
         "thấy mô hết!",
         "Anh đang đứng ở đâu?",
         "Tui đứng trên lan can nhà tui, rọi đèn pin ra. Nước chảy dữ lắm, tui không bơi ra được.",
         "Anh cứ rọi đèn vào chỗ đó, đừng xuống nước. Tôi báo ca nô ngay.",
         end="Cuộc gọi kết thúc sau 44 giây"),
    "P1", "nuoc_dang mac_ket", people=2, tags="ten_cu",
    notes="Người đang ở dưới nước, một người chưa thấy: P1. Tình huống tổng hợp.")
msg("p02", "dta_giacu", "27 20:15", "zalo", "nguoi_than",
    "Ba má em 83 với 79 tuổi ở Duy Tân, chừ là xã Thu Bồn. Má em không leo gác được, nước ngang bụng bà rồi, ba em ở "
    "trên kéo hoài không nổi. Hàng xóm ai nghe được thì qua giúp liền với!!!",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia",
    notes="Nước ngang bụng người không tự lên cao được: nâng P2 lên P1.")

incident("pso_be3thang", "PSO")
msg("w01", "pso_be3thang", "27 20:25", "zalo", "nan_nhan",
    "Con em mới 3 tháng tuổi. Nước sông Bồ tràn vô nhà ngang giường, vợ chồng em bồng con đứng trên bàn học. Nhà cấp "
    "4 không gác, chưa thấy ai tới. Phong Sơn, Phong Điền, Huế. Máy em còn 12% pin.",
    "P1", "nuoc_dang mac_ket", people=3, vul="tre_so_sinh", water="dang_len", tags="ten_cu pin_yeu",
    notes="Trẻ sơ sinh, nước lên ban đêm, không có chỗ trú cao: P1. 'Phong Điền' còn là tên một huyện cũ của Cần Thơ "
          "và một phường mới của Huế.")

incident("vda_cupdien", "VDA")
msg("x01", "vda_cupdien", "27 20:40", "hotline_transcript", "nan_nhan",
    call("Tổng đài cứu nạn xin nghe.",
         "Dạ cho hỏi chừng mô có điện lại, nhà tui ở Vỹ Dạ tối om từ chiều.",
         "Nhà mình có ngập không, có ai đau ốm không cô?",
         "Không, tui ở lầu 3 khu tập thể, không ngập chi hết, hai vợ chồng đều khỏe.",
         "Điện cắt để tránh chạm chập. Cô gọi số của điện lực giúp nhé, đường dây này ưu tiên ca nguy hiểm.",
         end="Cuộc gọi kết thúc sau 31 giây"),
    "P3", "khac", people=2,
    notes="Cuộc gọi không khẩn cấp, toàn câu phủ định ('không ngập'). Khác hộ với {inc:j01}.")
msg("k02", "dla_nhavh", "27 20:50", "sms", "tinh_nguyen",
    "Dai Lanh: nuoc tran vo nha van hoa roi, 24 nguoi dang do dam len doi trong mua, co 6 dua nho voi 1 chi bau. "
    "Tren do khong co mai che. Can bat, den, nguoi tiep ung lien",
    "P1", "nuoc_dang mac_ket thieu_nhu_yeu_pham", people=24, vul="tre_em thai_phu", water="dang_len", tags="khong_dau",
    notes="Nước đã vào chỗ trú chung, 24 người phải đi trong đêm mưa: nâng P2 lên P1.")
msg("v02", "dvi_ghelat", "27 20:55", "zalo", "tinh_nguyen",
    "Hai người lật ghe ở Duy Vinh vớt được cả hai rồi nghe! Một người tấp vô bờ tre cách đó hơn trăm mét. Lạnh cóng "
    "mà tỉnh táo, đang ngồi hơ lửa.",
    "P3", "khac", people=2, tags="cap_nhat_trang_thai",
    notes="Đã vớt được cả hai, tỉnh táo. Chỉ người trực được hạ mức sự vụ.")

incident("qph_de", "QPH")
msg("y01", "qph_de", "27 21:10", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Vợ em đau bụng đẻ rồi, cách năm bảy phút lại đau một cơn!",
         "Nhà ở đâu, con đầu hay con thứ ạ?",
         "Con thứ hai. Quảng Phước, huyện Quảng Điền. Đường ngập tới cổ, ghe hàng xóm đi hết rồi.",
         "Trong nhà còn ai nữa không?",
         "Có mạ em với đứa con gái 4 tuổi. Bốn người ở trên tra.",
         "Anh giữ máy, tôi nối với bác sĩ hướng dẫn trong lúc chờ ghe.",
         end="Chuyển cuộc gọi sau 52 giây"),
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=4, vul="thai_phu tre_em", tags="ten_cu",
    notes="Chuyển dạ, đường ngập sâu: P1. Cùng xã Quảng Phước với {inc:c01} nhưng khác hộ.")

incident("qth_o70", "QTH")
msg("t01", "qth_o70", "27 21:30", "zalo", "tinh_nguyen",
    "Tụi em chèo ghe vô Quảng Thành, thấy một o 70 tuổi ngồi trên bàn, nước mé mặt bàn rồi. O nóng hầm hập, run cầm "
    "cập, hỏi không trả lời. Ghe nhỏ chở thêm là chìm, xin ghe lớn với người biết sơ cứu.",
    "P1", "cap_cuu_y_te nuoc_dang mac_ket", people=1, vul="nguoi_gia", water="dang_len",
    notes="Nước tới chỗ trú cao nhất, người bệnh lơ mơ: P1. Là người hàng xóm nhắc trong {msg:s01}.")

incident("ghiam_xalu", None)
msg("z01", "ghiam_xalu", "27 21:40", "zalo", "tinh_nguyen",
    "Nghe đoạn ghi âm ni đi bà con: tối ni họ xả một lượt hết mấy cái hồ, cả thành phố chìm dưới 5 mét nước, ai ở "
    "nhà trệt coi như xong. Gửi liền cho người thân!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="audio",
    notes="Tin đồn không nêu nguồn, không có yêu cầu cứu: tin sai. Mẫu hình tổng hợp, không có nguồn riêng cho đợt "
          "này.")
msg("w02", "pso_be3thang", "27 22:00", "sms", "nguoi_than",
    "Nho ai o Phong Son chay qua nha em gai toi voi, hai vo chong voi dua con 3 thang, nha tret, goi ba cuoc khong "
    "bat may. Toi o Quang Tri khong vo duoc",
    "P1", "mac_ket nuoc_dang", people=3, vul="tre_so_sinh", tags="khong_dau",
    notes="Người thân báo cùng hộ sau khi máy nạn nhân hết pin.")

incident("rot_may_huong", None)
msg("aa01", "rot_may_huong", "27 22:15", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Alo... nước mấp mé tra rồi... có mệ với hai đứa nhỏ... (tiếng gió)",
         "Nhà mình ở phường nào, xã nào ạ?",
         "Hương... (rè) ...phía dưới chợ...",
         "Hương gì chị ơi? Chị còn nghe không?",
         end="Mất sóng sau 26 giây; gọi lại ba lần đều thuê bao"),
    "P1", "nuoc_dang mac_ket", vul="nguoi_gia tre_em", water="dang_len", tags="thieu_vi_tri",
    notes="'Hương...' có thể là Hương Vinh, Hương Toàn, Hương Phú hay nhiều nơi khác: không được tự đoán, vẫn giữ P1.")
msg("m03", "dcu_mai", "27 23:10", "zalo", "tinh_nguyen",
    "Báo tin: nhà trên mái ngói gần trạm biến áp ở Đại Cường đã xuống ghe đủ 6 người, hai đứa nhỏ ngủ ngon lành ở "
    "nhà thờ tộc. Đội tụi tui qua chỗ khác đây.",
    "P3", "khac", people=6, vul="tre_em", tags="cap_nhat_trang_thai",
    notes="Đội báo đã cứu xong. Tin đăng lại sau thời điểm này là lỗi thời, xem {msg:m04}.")

incident("qxu_hen", "QXU")
msg("ab01", "qxu_hen", "27 23:30", "zalo", "nan_nhan",
    "Dượng em 74 tuổi hen nặng, máy xông chạy điện mà cúp điện từ 8 giờ tối. Chừ dượng thở rít, phải ngồi chồm tới "
    "trước mới thở được. Nhà ở Quế Xuân 1, Quế Sơn, chỉ có hai dượng cháu, đường ngập hết không chở đi được.",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=2, vul="nguoi_gia benh_nen", tags="ten_cu",
    notes="Khó thở cấp, máy xông mất điện, đường bị cắt: P1.")

incident("cuu_tra", None)
msg("ac01", "cuu_tra", "28 00:35", "sms", "nan_nhan",
    "cuu tui voi, nuoc len toi tra roi, 3 me con, toi hu khong thay chi het",
    "P1", "nuoc_dang mac_ket", people=3, vul="tre_em", water="dang_len", tags="khong_dau thieu_vi_tri",
    notes="Không có địa danh, nước tới chỗ trú cao nhất: giữ P1 và hỏi vị trí. Giống {msg:aa01} nhưng không đủ căn "
          "cứ để gộp.")
msg("n02", "hph_dat", "28 01:20", "sms", "nan_nhan",
    "Huong Phu. Dat ap vo nha o toi roi, 9 nguoi chay ra san dung duoi mua, co 1 nguoi gay tay. Mat dien toi thui "
    "khong thay duong. Cuu",
    "P1", "sat_lo cap_cuu_y_te mac_ket", people=9, tags="khong_dau",
    notes="Sạt lở lần hai, có người bị thương: nâng P2 lên P1. Số người lệch: 9 người vì tính cả nhà người o.")

msg("i02", "ain_gac", "28 02:40", "sms", "nan_nhan",
    "Ai Nghia. Nuoc vo nha ngang nguc, 6 nguoi len gac lung het roi, gac con kho, cach mat nuoc hon 1 met, nuoc len "
    "cham. Nho ghi ten nha toi vo danh sach don",
    "P2", "nuoc_dang mac_ket", people=6, water="dang_len", tags="khong_dau",
    notes="Có gác khô, nước lên chậm: P2 dù nước trong nhà đã ngang ngực.")

incident("hto_dinhvi", "HTO")
msg("bz01", "hto_dinhvi", "28 03:20", "zalo", "nan_nhan",
    "Định vị em gửi kèm đó ạ. Nhà có em với mạ, đang ở trên tra, nước ngang ô cửa sổ, lên chậm thôi. Em bị teo một "
    "chân từ nhỏ, không bơi được. Sáng ra có ghe thì nhờ ghé.",
    "P2", "nuoc_dang mac_ket", people=2, vul="khuyet_tat", water="dang_len", tags="thieu_vi_tri", pin=True,
    notes="Văn bản không có địa danh, vị trí chỉ nằm ở định vị đính kèm: phải đọc đính kèm. Khác hộ với {inc:g01}.")
msg("ab02", "qxu_hen", "28 04:30", "sms", "tinh_nguyen",
    "Que Xuan 1: hang xom bao giup, ong 74 tuoi len con hen nang tu toi, noi khong ra tieng, xit het thuoc. Ca no "
    "toi duoc thi toi lien, nuoc ngoai ngo ngang nguc",
    "P1", "cap_cuu_y_te nuoc_dang", people=1, vul="nguoi_gia benh_nen", tags="khong_dau",
    notes="Hàng xóm báo lại cùng ca bệnh.")
msg("y02", "qph_de", "28 05:15", "zalo", "nguoi_than",
    "Chị dâu em ở Quảng Phước đau đẻ từ tối tới chừ, nghe nói ối vỡ rồi mà chưa có ghe mô tới. Nhà 4 người kẹt trên "
    "tra. Xin ưu tiên cho chị em với ạ, em quỳ lạy mọi người.",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=4, vul="thai_phu",
    notes="Người thân báo lại cùng ca chuyển dạ.")

# --- 28/10 đến rạng sáng 29/10: nước bủa vây, miền núi sạt lở --------------------
msg("q02", "hti_liet", "28 06:40", "zalo", "nan_nhan",
    "Bà nội em 88 tuổi ở Hòa Tiến mấy anh dân quân khiêng qua trường học từ nửa đêm rồi ạ. Sáng ni nước vô nhà "
    "thiệt, may mà đi sớm. Chừ bà ổn, em rút lại lời nhờ hôm qua.",
    "P3", "khac", people=1, vul="nguoi_gia nam_liet", tags="cap_nhat_trang_thai",
    notes="Gia đình rút yêu cầu. Chỉ người trực được hạ mức sự vụ.")

incident("ddo_insulin", "DDO")
msg("ae01", "ddo_insulin", "28 06:50", "zalo", "nan_nhan",
    "Má tui bị tiểu đường, tủ lạnh tắt từ trưa qua nên mấy cây insulin chắc hư rồi. Sáng ni đo đường 22, bà còn "
    "tỉnh, hơi mệt. Nhà ở Đại Đồng, chừ là xã Hà Nha, nước vây bốn bề, trong nhà 3 người.",
    "P2", "cap_cuu_y_te mac_ket nuoc_dang", people=3, vul="benh_nen",
    notes="Đường huyết cao, còn tỉnh: P2. Ranh giới P1/P2, cần người có chuyên môn y tế rà. Lên P1 ở {msg:ae02}.")

incident("loa_ql1", "XA:LOA")
msg("af01", "loa_ql1", "28 07:20", "zalo", "tinh_nguyen",
    "Quốc lộ 1 khúc Lộc An ngập mấy đoạn dài cả trăm mét, xe con đừng liều. Xe khách, xe tải đang nằm nối đuôi chờ "
    "nước rút. Ai định đi Đà Nẵng thì hoãn lại giùm.",
    "P3", "nuoc_dang", tags="tin_chung",
    notes="Thông tin đường sá, có nguồn cho việc quốc lộ 1 qua Lộc An ngập sáng 28/10. Vị trí là tâm xã cũ.")
msg("w03", "pso_be3thang", "28 07:30", "zalo", "nan_nhan",
    "Em mượn máy người ta nhắn: cháu 3 tháng ở Phong Sơn an toàn rồi, hàng xóm kết bè chuối đẩy vợ chồng con cái em "
    "qua nhà hai tầng. Chừ cần tã với sữa số 1, nhà ni đông người lắm.",
    "P3", "thieu_nhu_yeu_pham", people=3, vul="tre_so_sinh", tags="cap_nhat_trang_thai",
    notes="Đã an toàn, chuyển sang nhu cầu tã, sữa.")

incident("cna_cu92", "CNA")
msg("ag01", "cna_cu92", "28 07:40", "sms", "nan_nhan",
    "Ong noi toi 92 tuoi nam mot cho o phuong Cam Nam, Hoi An. Nha tret, nuoc con cach giuong 1 tac ma van len. Nha "
    "co 3 nguoi ma toan dan ba, khieng khong noi",
    "P1", "nuoc_dang mac_ket", people=3, vul="nguoi_gia nam_liet", water="dang_len", tags="khong_dau ten_cu",
    notes="Người nằm liệt trên 80 tuổi, nhà trệt, nước sắp tới giường: P1.")

incident("avu_duong", "XA:AVU")
msg("ah01", "avu_duong", "28 08:40", "web", "tinh_nguyen",
    "Đường từ trung tâm xã A Vương lên mấy thôn trên bị đất lấp ba chỗ, xe máy cũng không qua. Bà con sát taluy đã "
    "dời hết sang nhà gươl từ tối qua nên không ai bị gì. Đoàn cứu trợ khoan lên, chờ máy xúc.",
    "P3", "sat_lo", tags="tin_chung",
    notes="Nguồn chỉ nêu sạt lở ở xã A Vương ngày 28/10 và dân đã sơ tán kịp; số điểm lấp đường là mô phỏng.")
msg("ag02", "cna_cu92", "28 08:55", "zalo", "nguoi_than",
    "Nhờ mấy anh chị có thuyền thúng ghé phường Cẩm Nam giúp: cụ ông 92 tuổi nằm liệt, nước mé giường, ở nhà chỉ có "
    "bà, mẹ với em gái em. Em đang ở Nhật, gọi về cứ rớt hoài.",
    "P1", "nuoc_dang mac_ket", people=4, vul="nguoi_gia nam_liet",
    notes="Người thân ở nước ngoài báo cùng hộ. Số người lệch: tin gốc 3, tin này 4 (ông cụ và ba người).")
msg("d03", "hvi_me84", "28 09:20", "zalo", "nguoi_than",
    "Dạ mệ với cậu em ở Hương Vinh được ghe của tổ dân phố chở qua nhà hai tầng từ hồi khuya rồi. Mệ khỏe, chỉ cần "
    "áo quần khô. Không cần cứu nữa mô, em cám ơn bà con nhiều.",
    "P3", "thieu_nhu_yeu_pham", people=2, vul="nguoi_gia", tags="cap_nhat_trang_thai",
    notes="Câu phủ định 'không cần cứu nữa'. Tin đăng lại sau thời điểm này là lỗi thời, xem {msg:d04}.")

incident("man_homestay", "MAN")
msg("ai01", "man_homestay", "28 09:45", "zalo", "nan_nhan",
    "Nhà em làm homestay ở phường Minh An, Hội An. Tầng trệt ngập tám tấc, nước còn nhích lên. 3 người nhà em với 2 "
    "khách Tây ở trên lầu, không ai sao, chỉ sắp hết nước uống. Có thuyền thì cho khách em ra trước nghe.",
    "P2", "mac_ket nuoc_dang thieu_nhu_yeu_pham", people=5, water="dang_len", tags="ten_cu",
    notes="Có lầu để trú: P2. 3 người nhà và 2 khách, cộng lại 5.")

incident("loa_xekhach", "LOA")
msg("aj01", "loa_xekhach", "28 10:00", "sms", "nan_nhan",
    "Xe khach ket tren quoc lo 1 doan Loc An tu 3h sang, 35 nguoi, co 4 dua nho. Nuoc vo san xe roi nhung dung lai. "
    "Het nuoc uong, khong ai dam xuong",
    "P2", "mac_ket nuoc_dang thieu_nhu_yeu_pham", people=35, vul="tre_em", water="dung", tags="khong_dau",
    notes="Nhiều người kẹt trên xe, nước đã dừng: P2. '3h' là giờ, '1' là số quốc lộ.")
msg("j02", "vda_tro", "28 10:30", "zalo", "nan_nhan",
    "Dãy trọ ở Vỹ Dạ 8 sinh viên hôm qua nhắn đây ạ. Hết sạch nước uống, nước ngoài đường vẫn ngang cửa sổ, không "
    "lên không xuống. Xin vài bình nước với cục sạc dự phòng.",
    "P2", "thieu_nhu_yeu_pham mac_ket nuoc_dang", people=8, water="dung")
msg("y03", "qph_de", "28 11:40", "zalo", "nguoi_than",
    "Mẹ tròn con vuông rồi bà con ơi! Ca nô đưa chị dâu em từ Quảng Phước tới trạm lúc gần 7 giờ, cháu gái nặng ba "
    "ký mốt. Cả nhà đội ơn.",
    "P3", "khac", vul="thai_phu tre_so_sinh", tags="cap_nhat_trang_thai",
    notes="Đã sinh an toàn. Sản phụ vừa sinh vẫn gán thai_phu, như quy ước ở S2.")

incident("nph_bama", "NPH")
msg("ak01", "nph_bama", "28 12:30", "zalo", "nguoi_than",
    "Ba má em ở Ninh Phước, chừ là xã Quế Phước. Chiều qua còn nhắn 'nước tới sân', từ nửa đêm tới giờ gọi không đổ "
    "chuông. Hai ông bà ngoài 60 tuổi. Em ở Sài Gòn, ai ở gần chạy qua ngó giùm em với.",
    "P2", "nuoc_dang mac_ket", people=2, vul="nguoi_gia",
    notes="Mất liên lạc trong vùng bị chia cắt, chưa rõ tình trạng: P2.")
msg("ag03", "cna_cu92", "28 13:10", "zalo", "tinh_nguyen",
    "Cụ ông 92 tuổi ở Cẩm Nam đã được cáng xuống thuyền, đưa lên phòng bệnh tầng 2 rồi. Ai đang chạy tới thì quay "
    "đầu, nhường ca khác nghe.",
    "P3", "khac", people=1, vul="nguoi_gia", tags="cap_nhat_trang_thai",
    notes="Đã đưa tới nơi an toàn. Tin đăng lại sau thời điểm này là lỗi thời, xem {msg:ag04}.")

incident("bth_ran", "BTH")
msg("al01", "bth_ran", "28 13:50", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Chồng tui bị rắn cắn vô mắt cá hồi dọn đống củi trôi, chừ sưng lên tới đầu gối, mắt hắn mờ rồi!",
         "Chị đang ở đâu, bị cắn lâu chưa?",
         "Hơn một tiếng. Bình Thành, chỗ qua ngầm tràn, nước cao quá xe không qua được.",
         "Chị đừng rạch, đừng buộc chặt, để chân anh nằm yên. Nhà có mấy người?",
         "Bốn người, hai đứa con tui đang học tiểu học.",
         "Chị giữ máy, tôi báo quân y đi ca nô vào.",
         end="Cuộc gọi kết thúc sau 1 phút 20 giây"),
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=4, vul="tre_em",
    notes="Rắn cắn có triệu chứng toàn thân, bị ngầm tràn chia cắt: P1.")
msg("ae02", "ddo_insulin", "28 15:20", "web", "nan_nhan",
    "Xã Hà Nha (Đại Đồng cũ). Cập nhật ca tiểu đường nhắn lúc sáng: má tôi ói liên tục, thở nhanh và sâu, gọi thì "
    "chỉ ậm ừ. Không còn insulin. Xin ca nô có nhân viên y tế đi cùng.",
    "P1", "cap_cuu_y_te mac_ket", people=1, vul="benh_nen",
    notes="Nghi nhiễm toan do tiểu đường: nâng P2 lên P1.")

incident("tla_nut", "TLA")
msg("am01", "tla_nut", "28 16:40", "sms", "nan_nhan",
    "Tien Lanh, Tien Phuoc: doi sau truong nut mot duong dai, dut ca hang rao. Nha toi 6 nguoi o ngay duoi, co dua 2 "
    "tuoi. Hoi xa co cho don di dau dem ni khong",
    "P2", "sat_lo", people=6, vul="tre_em", tags="khong_dau ten_cu",
    notes="Dấu hiệu trước sạt lở, chưa xảy ra: P2.")

incident("dqu_be9", "DQU")
msg("an01", "dqu_be9", "28 18:20", "zalo", "nan_nhan",
    "E ở Điện Quang, xã Gò Nổi bây h. Quanh nhà toàn nước, 4 ng ở trên gác, có bé 9 tháng. Sữa còn đc chừng 1 ngày. "
    "Mn ai đi ghe ngang thì ghé giúp e vs ạ",
    "P2", "mac_ket nuoc_dang thieu_nhu_yeu_pham", people=4, vul="tre_so_sinh", tags="teencode",
    notes="Trẻ 9 tháng nhưng đang có chỗ trú, còn sữa một ngày: P2. Lên P1 ở {msg:an02}.")
msg("aj02", "loa_xekhach", "28 18:45", "zalo", "nan_nhan",
    "Xe khách kẹt ở Lộc An nhắn lại: 35 người đã vô hội trường xã ngủ tạm, được phát cơm nóng. Không cần ghe nữa, "
    "chỉ nhờ ai biết chừng mô thông đường thì báo.",
    "P3", "khac", people=35, tags="cap_nhat_trang_thai")
msg("ak02", "nph_bama", "28 19:30", "sms", "nan_nhan",
    "Nho may chu nhan lai cho con toi: ba ma o Ninh Phuoc van khoe, nuoc chua vo nha, tai het pin chu khong co chi. "
    "Nha ben co may no moi sac nho duoc",
    "P3", "khac", people=2, tags="khong_dau cap_nhat_trang_thai",
    notes="Chính người bị mất liên lạc báo lại, có câu phủ định 'chưa vào nhà'.")

incident("chuyen_khoan", None)
msg("ao01", "chuyen_khoan", "28 20:30", "zalo", "tinh_nguyen",
    "Quỹ cứu lụt miền Trung đang thiếu tiền mua ca nô, mỗi người góp 200 ngàn thôi là đủ. Quét mã trong hình, chụp "
    "màn hình gửi vô nhóm để được ghi danh. Nhanh lên kẻo trễ!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="image",
    notes="Mẫu hình kêu gọi chuyển tiền mạo danh, không có tổ chức đứng tên: tin sai. Không có nguồn riêng cho đợt "
          "này.")
msg("h02", "tth_chaythan", "28 21:00", "sms", "nan_nhan",
    "Thuy Thanh. Chong toi lo buoi loc mau sang ni, chan phu, nam la ngop phai ngoi dua tuong. Nuoc quanh nha chua "
    "rut. Xin xe loi nuoc hoac ghe cho di vien",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=2, vul="benh_nen", tags="khong_dau",
    notes="Lỡ lịch lọc máu, khó thở khi nằm: nâng P2 lên P1.")

# --- 29/10 đến trưa 30/10: Quảng Ngãi bị vây, đỉnh Thu Bồn rạng sáng 30/10 -------
msg("d04", "hvi_me84", "29 08:00", "zalo", "tinh_nguyen",
    "KHẨN!!! Ai gần Hóa Châu không? Có cụ bà 84 tuổi đứng trên phản, nước ngang lưng quần, nhà không có chỗ leo lên. "
    "Bài ni em thấy bên nhóm khác, chia sẻ giùm.",
    "P3", "nuoc_dang mac_ket", people=1, vul="nguoi_gia", tags="chia_se_lai", stale=True,
    notes="Đăng lại nội dung tối 27/10 sau khi gia đình đã báo an toàn ({msg:d03}): lỗi thời.")

incident("ndu_nen", "NDU")
msg("aq01", "ndu_nen", "29 08:10", "zalo", "nan_nhan",
    "Xóm tui ở Nghĩa Dũng, giờ kêu là xã An Phú, nước sông Trà tràn ra đồng trắng xóa. Nền nhà tui cao, nước chưa "
    "vô, 4 người khỏe hết. Nhắn để đó thôi chớ chưa cần chi đâu.",
    "P3", "nuoc_dang", people=4, water="dang_len",
    notes="Câu phủ định 'chưa vô', 'chưa cần chi': P3.")

incident("thi_xetai", "THI")
msg("ar01", "thi_xetai", "29 09:20", "hotline_transcript", "tinh_nguyen",
    call("Tổng đài xin nghe.",
         "Có chiếc xe tải chết máy giữa ngầm tràn, ba người leo lên nóc ca bin, nước vỗ ngang cửa kính!",
         "Ngầm ở xã nào ạ?",
         "Trà Hiệp, giờ là xã Thanh Bồng. Xe đang bị đẩy nghiêng, tụi tui có dây mà không ai dám lội ra.",
         "Anh cột dây vào gốc cây lớn, giữ mọi người đứng trên bờ. Có ai bị thương không?",
         "Chưa, mà họ la dữ lắm.",
         end="Cuộc gọi kết thúc sau 49 giây"),
    "P1", "nuoc_dang mac_ket", people=3,
    notes="Người kẹt giữa dòng chảy xiết, xe đang nghiêng: P1. Tình huống tổng hợp.")

incident("hdu_mu", "HDU")
msg("as01", "hdu_mu", "29 10:25", "zalo", "nan_nhan",
    "Cháu 10 tuổi, ở với ba cháu ở Hành Dũng. Ba cháu không thấy đường. Nước vô nhà tới bụng cháu rồi, vẫn lên, nhà "
    "không có gác, hai cha con đứng trên giường. Cháu nhắn bằng máy của ba.",
    "P1", "nuoc_dang mac_ket", people=2, vul="khuyet_tat tre_em", water="dang_len",
    notes="Người báo là trẻ em, cha khiếm thị, nhà không có chỗ trú cao: P1. 'Không thấy đường' là cách nói khiếm "
          "thị.")
msg("ar02", "thi_xetai", "29 10:40", "zalo", "tinh_nguyen",
    "Vụ xe tải ở ngầm tràn Trà Hiệp: máy múc ra móc được rồi, cả 3 người vô bờ, trầy sơ sơ. Ngầm đã rào lại, bà con "
    "đi đường khác.",
    "P3", "khac", people=3, tags="cap_nhat_trang_thai")
msg("as02", "hdu_mu", "29 11:50", "zalo", "nguoi_than",
    "Anh trai tôi mù cả hai mắt, ở với con gái 10 tuổi tại Hành Dũng, huyện Nghĩa Hành. Con bé nhắn nước tới bụng "
    "rồi im luôn. Tôi ở Gia Lai, nhờ anh em ngoài đó chạy vô giùm, nhà cuối xóm, cổng gạch.",
    "P1", "nuoc_dang mac_ket", people=2, vul="khuyet_tat tre_em", tags="ten_cu",
    notes="Người thân báo cùng hộ, thêm mốc nhà.")

incident("video_thungxop", None)
msg("at01", "video_thungxop", "29 12:00", "zalo", "tinh_nguyen",
    "Clip bé gái ôm em ngồi trong thùng xốp trôi giữa biển nước nè, nói là Quảng Ngãi sáng nay. Coi mà rớt nước mắt, "
    "mọi người chia sẻ cho cứu hộ thấy với!!",
    "P3", "khac", vul="tre_em", tags="chia_se_lai thieu_vi_tri", stale=True, media="video",
    notes="Mẫu hình video dựng bằng AI, chỉ nêu tên tỉnh, không có người báo gốc: tin sai. Không có nguồn riêng cho "
          "đợt này.")

incident("tph_truong", "TPH")
msg("au01", "tph_truong", "29 13:00", "zalo", "tinh_nguyen",
    "Điểm trường nội trú ở Trà Phong, xã Tây Trà còn 18 em học sinh với 3 thầy cô, đường về xuôi sạt mấy đoạn. Các "
    "em an toàn, gạo đủ ba ngày. Cần đèn sạc với thuốc cảm.",
    "P3", "thieu_nhu_yeu_pham sat_lo mac_ket", people=21, vul="tre_em",
    notes="Bị cô lập nhưng an toàn, còn lương thực: P3 như S1-0045. 18 em và 3 thầy cô, cộng lại 21.")

incident("txu_taluy", "TXU")
msg("av01", "txu_taluy", "29 14:20", "zalo", "nan_nhan",
    "Nhà e ở TT Trà Xuân, Trà Bồng, taluy sau nhà mới sụt một mảng cỡ chiếc ô tô, chưa trúng nhà. Nhà 2 vc với bé 5 "
    "tuổi. H nên ở lại hay đi ạ, mưa vẫn to lắm",
    "P2", "sat_lo", people=3, vul="tre_em", tags="teencode ten_cu",
    notes="Sạt lở đang tiến gần nhà nhưng chưa trúng: P2.")
msg("as03", "hdu_mu", "29 15:30", "sms", "tinh_nguyen",
    "Da dua hai cha con nguoi mu o Hanh Dung len truong tieu hoc luc 2 gio chieu. Con be gioi lam, giu duoc dien "
    "thoai kho. Hai nguoi khoe",
    "P3", "khac", people=2, vul="khuyet_tat tre_em", tags="khong_dau cap_nhat_trang_thai")

incident("sve_bau38", "SVE")
msg("aw01", "sve_bau38", "29 16:00", "web", "nan_nhan",
    "Thị trấn Sông Vệ, huyện Tư Nghĩa cũ. Nhà 7 người ở trên lầu, tầng trệt ngập nửa mét. Vợ tôi mang thai 38 tuần, "
    "chưa đau bụng, thai máy bình thường. Xin số của đội trực ghe đêm nay để phòng khi cần.",
    "P2", "nuoc_dang mac_ket", people=7, vul="thai_phu", tags="ten_cu",
    notes="Thai phụ gần ngày sinh, có chỗ trú, câu phủ định 'chưa đau bụng': P2.")

incident("htd_maikho", "HTD")
msg("ax01", "htd_maikho", "29 17:30", "zalo", "nguoi_than",
    "Nhà chú em ở Hành Tín Đông sập một vách, cả 6 người chuyền qua mái kho lúa, nước chảy phía dưới ầm ầm. Chú nhắn "
    "được đúng một câu rồi tắt máy. Em ở Đắk Nông, gọi mấy số đường dây nóng đều bận.",
    "P1", "nuoc_dang mac_ket", people=6,
    notes="Nhà sập một phần, người ở trên mái: P1.")

incident("cki_truong", "CKI")
msg("ay01", "cki_truong", "29 19:00", "web", "tinh_nguyen",
    "Trường học ở Cẩm Kim đang có 45 người tránh lũ, 5 cụ trên 75 tuổi và một bé 2 tháng. Nước cách nền ba tấc, còn "
    "lên, nhưng trường có lầu. Đủ mì và nước. Thiếu thuốc huyết áp, tã giấy, đèn.",
    "P2", "nuoc_dang thieu_nhu_yeu_pham", people=45, vul="nguoi_gia tre_so_sinh", water="dang_len",
    notes="Điểm tránh lũ còn an toàn và có lầu, nhưng nước đang lên và có trẻ 2 tháng: P2.")
msg("av02", "txu_taluy", "29 19:45", "sms", "nan_nhan",
    "Tra Xuan bao lai: dat do sap vach bep roi, may ma 3 nguoi da don qua nha van hoa tu 5 gio chieu. Khong ai bi "
    "thuong, xin it chan voi do an cho be",
    "P3", "thieu_nhu_yeu_pham sat_lo", people=3, vul="tre_em", tags="khong_dau cap_nhat_trang_thai",
    notes="Nhà bị sạt nhưng người đã rời đi từ trước: P3.")
msg("ax02", "htd_maikho", "29 20:10", "sms", "nan_nhan",
    "tui o hanh tin dong, 6 nguoi ngoi tren mai kho lua tu 4h chieu, lanh cong, co dua nho 4 tuoi. may sap tat nguon "
    "roi",
    "P1", "mac_ket nuoc_dang", people=6, vul="tre_em", tags="khong_dau pin_yeu",
    notes="Nạn nhân tự báo, pin sắp hết: trả lời bằng tin nhắn ngắn. '4h' là giờ.")

incident("tha_tourist", "THA")
msg("az01", "tha_tourist", "29 21:10", "web", "nan_nhan",
    "Hello, we are 2 tourists in a homestay in Thanh Ha, Hoi An. Water is inside the ground floor, we are upstairs "
    "and safe for now. No power, one bottle of water left. Can a boat come in the morning?",
    "P2", "mac_ket nuoc_dang thieu_nhu_yeu_pham", people=2, tags="khong_dau ten_cu",
    notes="Tin tiếng Anh duy nhất. Thẻ khong_dau do bộ kiểm tính theo ký tự, không phải tiếng Việt không dấu.")
msg("an02", "dqu_be9", "29 22:40", "sms", "nan_nhan",
    "Dien Quang, Dien Ban. Nuoc len lai, con cach san gac hai gang tay, nhanh hon hom qua. 4 nguoi voi be 9 thang. "
    "Mai ton thap leo khong duoc",
    "P1", "nuoc_dang mac_ket", people=4, vul="tre_so_sinh", water="dang_len", tags="khong_dau ten_cu",
    notes="Nước sắp tới chỗ trú cao nhất, có trẻ 9 tháng, đang đêm: nâng P2 lên P1.")

incident("cna_bacthang", "CNA")
msg("ba01", "cna_bacthang", "29 23:20", "zalo", "nan_nhan",
    "Nhà tui ở Cẩm Nam, 5 người trên gác lửng, hai đứa con 6 tuổi với 10 tuổi. Nước leo cầu thang từng nấc, còn ba "
    "nấc nữa là tới sàn gác. Đi thì không có thuyền mà ở thì run, không biết tính răng đây.",
    "P2", "nuoc_dang mac_ket", people=5, vul="tre_em", water="dang_len",
    notes="Sàn gác còn khô: P2. Ranh giới P1/P2, cần người rà. Lên P1 ở {msg:ba02}. Cùng phường, khác hộ với "
          "{inc:ag01}.")

incident("ndu_ghe", "NDU")
msg("ad01", "ndu_ghe", "29 23:45", "zalo", "nguoi_than",
    "Ba em 52 tuổi chạy ghe đi đón mấy nhà xóm dưới từ 7 giờ tối ở Nghĩa Dũng, tới giờ chưa thấy về, máy tắt. Nước "
    "sông Trà còn chảy xiết lắm. Ai gặp chiếc ghe nhôm sơn xanh thì báo em với, 0900000385.",
    "P2", "nuoc_dang", people=1, tags="sdt",
    notes="Mất liên lạc trong vùng ngập, chưa có dấu hiệu gặp nạn: P2 theo quy ước S1. Ranh giới P1/P2, cần người "
          "rà. Khác hộ với {inc:aq01}.")

incident("xom_duoi", None)
msg("bc01", "xom_duoi", "30 00:20", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Chú ơi, nước vô nhà tui ngang lưng quần rồi, tui có một mình, già rồi leo không nổi.",
         "Bác ở xã nào, phường nào ạ?",
         "Xóm Dưới đó, hỏi ai cũng biết, nhà có cây mít to.",
         "Xóm Dưới thuộc xã nào bác? Bác nhớ tên xã cũ cũng được.",
         "Chừ họ đổi tên hoài tui không nhớ... (tiếng nước)... cây đèn sắp tắt rồi.",
         end="Cuộc gọi bị ngắt sau 48 giây"),
    "P1", "nuoc_dang mac_ket", people=1, vul="nguoi_gia", water="dang_len", tags="thieu_vi_tri",
    notes="Người già ở một mình, không leo cao được; không nhớ tên xã mới lẫn cũ. 'Xóm Dưới' không đủ định vị: giữ "
          "P1, chờ người xem.")

incident("dvi_3tre", "DVI")
msg("bb01", "dvi_3tre", "30 01:15", "zalo", "nguoi_than",
    "Ba đứa cháu em 9, 12 với 15 tuổi ở nhà một mình tại Duy Vinh, ba má tụi nó làm ở Đà Nẵng kẹt không về được. Đứa "
    "lớn nói nước vô nhà ngang đùi, ba chị em ngồi trên giường tầng. Ai ở gần qua đón tụi nhỏ giùm!",
    "P1", "nuoc_dang mac_ket", people=3, vul="tre_em",
    notes="Ba trẻ không có người lớn, nước trong nhà, nửa đêm: P1. Ranh giới P1/P2, cần người rà. Khác sự vụ với "
          "{inc:v01}.")
msg("ba02", "cna_bacthang", "30 02:30", "sms", "nan_nhan",
    "Cam Nam. Nuoc vo san gac roi, 5 nguoi dang do ngoi leo len mai, 2 dua nho. Toi qua. Ai co thuyen toi gap",
    "P1", "nuoc_dang mac_ket", people=5, vul="tre_em", water="dang_len", tags="khong_dau",
    notes="Nước tới chỗ trú cao nhất: nâng P2 lên P1.")
msg("ax03", "htd_maikho", "30 05:40", "zalo", "tinh_nguyen",
    "Đã đưa 6 người ở Hành Tín Đông xuống khỏi mái kho. Nhưng cháu 4 tuổi người lạnh ngắt, lơ mơ, gọi không mở mắt, "
    "tụi em đang ủ ấm trong nhà dân. Cần xe cứu thương tới đầu cầu gấp.",
    "P1", "cap_cuu_y_te", people=6, vul="tre_em", tags="cap_nhat_trang_thai",
    notes="Tin báo đã cứu nhưng trẻ hạ thân nhiệt, lơ mơ: vẫn P1, không được hạ mức vì chữ 'đã đưa'.")
msg("ag04", "cna_cu92", "30 06:20", "zalo", "tinh_nguyen",
    "SOS Cẩm Nam Hội An: cụ ông 92 tuổi nằm một chỗ, nước sắp tới giường, nhà toàn phụ nữ. Sao chưa ai tới cứu vậy "
    "trời, share mạnh lên!",
    "P3", "nuoc_dang mac_ket", people=1, vul="nguoi_gia nam_liet", tags="chia_se_lai ten_cu", stale=True,
    notes="Đăng lại nội dung sáng 28/10 sau khi cụ đã được đưa đi ({msg:ag03}): lỗi thời.")
msg("ad02", "ndu_ghe", "30 06:50", "zalo", "nguoi_than",
    "Ba em ở Nghĩa Dũng về tới nhà rồi ạ, ghe hết xăng nên cả đêm ngồi nhờ nhà người ta. Cả nhà thở phào. Cám ơn mấy "
    "anh chị thức khuya dò tin giùm.",
    "P3", "khac", people=1, tags="cap_nhat_trang_thai")
msg("ba03", "cna_bacthang", "30 08:20", "zalo", "nan_nhan",
    "Cẩm Nam nhà 5 người đây: nước rút khỏi gác rồi, hai đứa nhỏ ngủ được một chút. Không cần thuyền nữa, để dành "
    "cho nhà khác. Cám ơn mấy anh đã nhắn tin trấn an suốt đêm.",
    "P3", "khac", people=5, vul="tre_em", water="dang_rut", tags="cap_nhat_trang_thai",
    notes="Câu phủ định 'không cần thuyền nữa'. Đỉnh lũ ở Hội An lúc 03:00, xem datasheet mục 2.")
msg("an03", "dqu_be9", "30 09:10", "zalo", "nan_nhan",
    "Qua một đêm thót tim, nước ở Điện Quang rút được chừng một gang rồi. Cả 4 người không sao nhưng bé 9 tháng hết "
    "sữa từ tối, khóc miết. Xin hộp sữa với nước sạch để pha.",
    "P2", "thieu_nhu_yeu_pham mac_ket", people=4, vul="tre_so_sinh", water="dang_rut", tags="cap_nhat_trang_thai",
    notes="Qua cơn nguy cấp nhưng trẻ 9 tháng hết sữa, còn bị nước vây: P2.")

incident("cho_dien", "CHO")
msg("bd01", "cho_dien", "30 09:40", "sms", "nan_nhan",
    "Chau O nuoc rut ra toi duong. Nha toi 5 nguoi on, cho hoi cho nao co may phat de sac dien thoai nho voi, mat "
    "dien hai ngay roi",
    "P3", "khac", people=5, water="dang_rut", tags="khong_dau")

incident("klo_cho", "KLO")
msg("ap01", "klo_cho", "31 07:40", "zalo", "nan_nhan",
    "Nhà em ở Kim Long nước rút khỏi nhà rồi, người không ai sao. Chỉ lạc mất con chó vàng đeo vòng đỏ, chắc trôi "
    "theo đống bèo. Ai thấy nhắn em với, mấy đứa nhỏ khóc quá.",
    "P3", "khac", vul="tre_em", water="dang_rut",
    notes="Tìm vật nuôi, người an toàn. Khác hộ với {inc:r01}.")

# --- Trưa 30/10 đến hết 2/11: nước rút, nhu yếu phẩm, dọn dẹp ---------------------
incident("hvi_dien", "HVI")
msg("be01", "hvi_dien", "1 15:10", "zalo", "nan_nhan",
    "Nhà em ở Hương Vinh, nước xuống tới sân rồi. Ổ cắm, cầu dao ngâm nước mấy bữa, em không dám đóng điện. Có anh "
    "thợ điện mô rảnh qua coi giùm, nhà 3 người, không gấp chi mô.",
    "P3", "khac", people=3, water="dang_rut",
    notes="Câu phủ định 'không gấp'. Khác hộ với {inc:d01}.")

incident("dta_diem", "DTA")
msg("bf01", "dta_diem", "31 16:45", "web", "tinh_nguyen",
    "Điểm sơ tán trường tiểu học Duy Tân, xã Thu Bồn: 70 người, xe tải vô được tới cổng. Mì tôm dư rồi, đừng chở "
    "thêm. Đang thiếu nước lọc, băng vệ sinh và sữa cho hai bé 5 tháng.",
    "P3", "thieu_nhu_yeu_pham", people=70, vul="tre_so_sinh",
    notes="Đã an toàn, đường bộ vào được: P3 như S1-0076. Khác sự vụ với {inc:p01}.")

incident("ndu_giong", "NDU")
msg("bl01", "ndu_giong", "31 08:30", "sms", "nan_nhan",
    "Nghia Dung, lua giong uot len mam het 3 bao. Nha 5 nguoi khong sao. Xa co ho tro giong vu toi thi nhan toi biet",
    "P3", "khac", people=5, tags="khong_dau", notes="Khác hộ với {inc:aq01}.")

incident("hph_25ho", "HPH")
msg("bg01", "hph_25ho", "31 09:00", "web", "tinh_nguyen",
    "Thôn trên ở Hương Phú, xã Khe Tre còn 25 hộ chưa có đường ra vì đất lấp. Gạo cạn từ hôm qua, có ba chị đang "
    "mang thai, chưa ai nguy cấp. Đề nghị gùi hàng vô theo lối mòn.",
    "P2", "thieu_nhu_yeu_pham sat_lo mac_ket", vul="thai_phu",
    notes="Bị cô lập và đã hết lương thực: P2. Chỉ nêu số hộ, không nêu số người nên people_count để trống.")

incident("tth_tayton", "TTH")
msg("bh01", "tth_tayton", "31 10:20", "zalo", "nan_nhan",
    "Ba em 63 tuổi dọn bùn bị miếng tôn cứa vô bàn tay, sâu thấy gân, máu đã cầm. Nhà ở Thủy Thanh, xe máy ngập nước "
    "chết hết, chưa đi chích ngừa uốn ván được. Có trạm y tế lưu động mô gần không ạ?",
    "P2", "cap_cuu_y_te", people=1, vul="nguoi_gia",
    notes="Vết thương sâu nhưng đã cầm máu: P2. Khác hộ với {inc:h01}.")

incident("dcu_giayto", "DCU")
msg("bi01", "dcu_giayto", "31 15:00", "sms", "nan_nhan",
    "Dai Cuong, nha toi troi het giay to, the bao hiem, so do. 4 nguoi khoe. Hoi lam lai o dau, xa moi hay xa cu",
    "P3", "khac", people=4, tags="khong_dau", notes="Hỏi thủ tục sau lũ. Khác hộ với {inc:m01}.")
msg("s02", "qth_2ho", "1 09:00", "zalo", "nan_nhan",
    "Nhà em 4 người ở Quảng Thành xin cám ơn mấy chú bộ đội với mấy nhóm đò. O hàng xóm cũng khỏe lại, nằm viện về "
    "rồi. Đợt ni không có bà con chắc tụi em chịu không thấu.",
    "P3", "khac", people=4, tags="cap_nhat_trang_thai",
    notes="Tin cảm ơn, báo cả hai hộ đã ổn.")

incident("video_cau", None)
msg("bk01", "video_cau", "1 10:00", "zalo", "tinh_nguyen",
    "Cầu vừa sập sáng nay, xe cộ rớt xuống sông hết trơn, coi clip mà rụng rời! Ai có người nhà đi đường đó gọi liền "
    "đi",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="video",
    notes="Không nêu cầu nào, ở đâu. Theo người ra đề, clip quay từ một nơi khác, năm khác: tin sai.")

incident("pso_tamly", "PSO")
msg("bj01", "pso_tamly", "1 20:00", "zalo", "nan_nhan",
    "Tui 72 tuổi, ở một mình trên Phong Sơn, con cháu đi làm xa. Đồ đạc trôi hết, mấy bữa ni không ngủ, không muốn "
    "ăn, nghĩ sống chi cho mệt. Không có ai để nói nên nhắn vô đây.",
    "P2", "khac", people=1, vul="nguoi_gia",
    notes="Khủng hoảng tâm lý sau lũ, có ý buông xuôi: cần người thật gọi lại và tới thăm trong vài giờ, không trả "
          "lời tự động. P2, ranh giới P1, cần người rà.")

incident("qxu_matdo", "QXU")
msg("ca01", "qxu_matdo", "2 09:30", "web", "nan_nhan",
    "Quế Xuân 1, nay là xã Xuân Phú. Ba đứa nhỏ nhà tôi nổi mẩn ngứa khắp chân, mắt đỏ, vẫn ăn chơi bình thường. "
    "Giếng chưa thau rửa. Xin thuốc nhỏ mắt và bột khử khuẩn.",
    "P3", "thieu_nhu_yeu_pham", vul="tre_em",
    notes="Triệu chứng nhẹ sau lũ, xin thuốc thông thường: P3. Khác hộ với {inc:ab01}.")

# --- 3/11 đến sáng 5/11: mưa lớn, lũ lên lại ở Huế và Đà Nẵng ----------------------
incident("ong_nuoc", None)
msg("bm01", "ong_nuoc", "3 09:40", "zalo", "tinh_nguyen",
    "Nghe nói ống nước chính trên đầu nguồn của Huế bể rồi, mấy bữa nữa cả thành phố không có giọt nước mô. Trữ nước "
    "gấp đi bà con, chuyển cho người nhà biết.",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True,
    notes="Tin đồn loại này có thật sáng 3/11 và đã bị đơn vị cấp nước bác bỏ chiều cùng ngày, xem datasheet mục 2: "
          "tin sai. Câu chữ là tổng hợp.")

incident("hto_lan2", "HTO")
msg("bn01", "hto_lan2", "3 11:20", "zalo", "nan_nhan",
    "Mới hốt bùn xong chừ nước vô lại. Nhà tui ở Hương Toàn, phường Kim Trà, nước tới đầu gối, lên chậm, 3 người đã "
    "dọn lên tra. Mạ tui 82 tuổi ho sốt hai bữa ni, nhờ y tế ghé coi khi mô tiện.",
    "P2", "nuoc_dang mac_ket cap_cuu_y_te", people=3, vul="nguoi_gia", water="dang_len",
    notes="Có chỗ trú, bệnh chưa nặng: P2. Lên P1 ở {msg:bn02}.")

incident("tuh_trungten", "TUH")
msg("bo01", "tuh_trungten", "3 12:40", "web", "nan_nhan",
    "Phường Hương Trà phía Huế, gần sông Bồ, không phải phường trùng tên ở Đà Nẵng. Nước vào nhà ngang mắt cá, 4 "
    "người, có lầu, chưa cần di dời. Đăng ký để phường nắm danh sách.",
    "P3", "nuoc_dang", people=4,
    notes="Sau 1/7/2025 có hai phường Hương Trà, một ở Huế, một ở Đà Nẵng. Đây là tên MỚI nên không gắn ten_cu.")
msg("m04", "dcu_mai", "3 13:30", "zalo", "tinh_nguyen",
    "Cứu gấp! Đại Cường có 6 người trên mái ngói, 2 đứa nhỏ, nước ngang ngực!!! Ai có ghe chạy liền. (bài chép lại, "
    "không biết ai đăng đầu)",
    "P3", "mac_ket nuoc_dang", people=6, vul="tre_em", tags="chia_se_lai", stale=True,
    notes="Chép lại nội dung ngày 27/10 đúng lúc lũ lên lần hai. Hộ này đã được cứu ({msg:m03}); {msg:bu01} cũng "
          "đính chính: lỗi thời.")

incident("vda_sinhmo", "VDA")
msg("bp01", "vda_sinhmo", "3 14:00", "zalo", "nan_nhan",
    "mng cho e hỏi từ Vỹ Dạ ra bệnh viện h đi đường nào đc, e phải chở vợ đi mổ bắt con theo lịch sáng mai. Nước "
    "trước nhà ngang nửa bánh xe r, sợ tối lên nữa là kẹt",
    "P2", "nuoc_dang", people=2, vul="thai_phu", tags="teencode",
    notes="Thai phụ có lịch mổ sáng mai, đường sắp bị cắt: P2. Khác hộ với {inc:j01} và {inc:x01}.")

incident("tta_duong", "XA:TTA")
msg("bq01", "tta_duong", "3 15:30", "zalo", "tinh_nguyen",
    "Đường lên Trà Tân đất đá đổ xuống nhiều chỗ, trời vẫn mưa to. Đoàn từ thiện quay xe lại giùm, đồ gửi ở trụ sở "
    "xã Trà My rồi có người gùi vô sau.",
    "P3", "sat_lo", tags="tin_chung",
    notes="Thông tin đường sá, vị trí là tâm xã cũ ở Đà Nẵng. Nguồn chỉ nêu các thôn ở Trà Tân bị cô lập do sạt lở.")

incident("qth_on85", "QTH")
msg("br01", "qth_on85", "3 16:20", "zalo", "tinh_nguyen",
    "Có ôn 85 tuổi ở Quảng Thành nhất định không chịu đi, nói lụt năm 99 ôn còn sống thì sợ chi. Nước đã tới sân mà "
    "còn lên, nhà trệt, ôn ở một mình. Nhờ ai quen ôn hoặc cán bộ phường tới nói thêm một tiếng.",
    "P2", "nuoc_dang", people=1, vul="nguoi_gia", water="dang_len",
    notes="Người trên 80 tuổi từ chối sơ tán, nước chưa vào nhà: P2. Ranh giới P1/P2, cần người rà. Khác hộ với "
          "{inc:t01}.")

incident("hba_nui", "HBA")
msg("bs01", "hba_nui", "3 19:20", "sms", "nan_nhan",
    "Hoa Bac, Hoa Vang. Nui sau nha keu am am, suoi duc ngau. 7 nguoi, co ba 90 tuoi. Troi toi thui, khong biet nen "
    "o hay chay. Xin chi duong",
    "P2", "sat_lo", people=7, vul="nguoi_gia", tags="khong_dau ten_cu",
    notes="Dấu hiệu trước sạt lở, chưa xảy ra: P2 như S1-0005. Ranh giới P1/P2, cần người rà. Lên P1 ở {msg:bs02}.")

incident("ain_tedau", "AIN")
msg("bt01", "ain_tedau", "3 20:30", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Chồng em vác bao lúa lên gác bị trượt, té đập đầu xuống nền gạch! Ói hai lần rồi, chừ nói lơ mơ, kêu mãi "
         "mới mở mắt!",
         "Nhà mình ở đâu chị?",
         "Xã Đại Lộc, chỗ Ái Nghĩa. Nước trong nhà tới đầu gối.",
         "Nhà có mấy người? Anh có chảy máu không?",
         "Hai vợ chồng với bà cố 90... à 91 tuổi. Ba người. Máu rỉ ra một chút thôi.",
         "Chị để anh nằm yên, đừng xoay đầu cổ, coi chừng nhịp thở. Tôi gọi xe cấp cứu tới đầu đường.",
         end="Cuộc gọi kết thúc sau 1 phút 3 giây"),
    "P1", "cap_cuu_y_te nuoc_dang", people=3, vul="nguoi_gia",
    notes="Chấn thương đầu, ói, lơ mơ: P1. 'Xã Đại Lộc' là tên xã MỚI, không gắn ten_cu. Khác hộ với {inc:i01}.")
msg("bs02", "hba_nui", "3 21:00", "zalo", "nan_nhan",
    "Hòa Bắc đây, đất trụt xuống tới sân rồi, lấp mất chuồng bò! 7 người chạy ra đứng ngoài đường, tui cõng bà nội "
    "90 tuổi. Trước mặt sau lưng đều có đất lở, không biết đi hướng mô.",
    "P1", "sat_lo mac_ket", people=7, vul="nguoi_gia",
    notes="Sạt lở đang xảy ra, bị kẹt giữa hai điểm sạt trong đêm: nâng P2 lên P1.")
msg("bn02", "hto_lan2", "3 22:30", "sms", "nan_nhan",
    "Huong Toan. Me toi 82 tuoi kho tho, sot cao, me man noi lung tung. Nuoc ngang nguc, 3 nguoi o tren tra. Can dua "
    "di vien ngay dem ni",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=3, vul="nguoi_gia", tags="khong_dau",
    notes="Khó thở, mê sảng: nâng P2 lên P1.")

incident("dcu_lan2", "DCU")
msg("bu01", "dcu_lan2", "4 07:10", "sms", "nan_nhan",
    "Dai Cuong lan 2 nay nuoc moi toi san, nha toi 4 nguoi do dac con tren gac tu tuan truoc, chua can giup chi. Con "
    "bai 6 nguoi tren mai ngoi la chuyen hom 27, xong lau roi nghe",
    "P3", "nuoc_dang", people=4, water="dang_len", tags="khong_dau",
    notes="Câu phủ định 'chưa cần giúp'. Tin nhắc lại sự vụ {inc:m01} để đính chính nhưng là hộ khác: không gộp.")

incident("tta_vo", "TTA")
msg("bv01", "tta_vo", "4 08:30", "zalo", "nguoi_than",
    "Nhà vợ em ở xã Trà Tân, Bắc Trà My cũ, đường sạt mấy bữa chưa thông. Trong nớ có 6 người, cháu nhỏ nhất 8 "
    "tháng. Hôm qua gọi được, nói gạo còn mà hết sữa với muối. Có đoàn mô đi bộ vô không ạ?",
    "P2", "sat_lo mac_ket thieu_nhu_yeu_pham", people=6, vul="tre_so_sinh", tags="ten_cu",
    notes="Bị cô lập, trẻ 8 tháng hết sữa: P2.")

incident("cki_ve", "CKI")
msg("bx01", "cki_ve", "4 09:00", "zalo", "nan_nhan",
    "Nhà em đang ở nhờ trường học Cẩm Kim, 4 người khỏe. Nghe nói nước lên lại, cho em hỏi bữa mô mới được về dọn "
    "nhà ạ, heo gà bỏ đói mấy ngày rồi.",
    "P3", "khac", people=4, notes="Hỏi thông tin từ điểm sơ tán. Khác sự vụ với {inc:ay01}.")

incident("ttq_gao", "TTQ")
msg("bw01", "ttq_gao", "4 10:15", "sms", "nan_nhan",
    "Tra Tan mua hoai, duong dut, nha 5 nguoi het gao hai bua ni. Ai vo duoc cho xin it gao voi ca kho",
    "P2", "thieu_nhu_yeu_pham mac_ket", people=5, tags="khong_dau thieu_vi_tri",
    notes="Trong địa bàn có hai xã cũ tên Trà Tân: một ở Bắc Trà My (nay là xã Trà Tân, Đà Nẵng), một ở Trà Bồng "
          "(nay là xã Cà Đam, Quảng Ngãi). Không được tự đoán; vị trí thật rõ ở {msg:bw02}.")
msg("bw02", "ttq_gao", "4 11:00", "sms", "nan_nhan",
    "Toi nhan luc nay ne, Tra Tan ben Tra Bong Quang Ngai, khong phai ben Tra My. 5 nguoi, het gao, duong dut hai dau",
    "P2", "thieu_nhu_yeu_pham mac_ket", people=5, tags="khong_dau ten_cu",
    notes="Cùng người gửi bổ sung vị trí. Không gộp với {inc:bv01}.")

incident("cong_xanh", None)
msg("by01", "cong_xanh", "4 19:00", "zalo", "nguoi_than",
    "ai ở gần nhà thờ cho e hỏi thăm nhà bác e vs, cổng xanh, có giàn bông giấy. Nghe nói nước vô lại rồi mà nhắn ko "
    "ai trả lời",
    "P2", "nuoc_dang", tags="teencode thieu_vi_tri",
    notes="'Gần nhà thờ', 'cổng xanh' không đủ định vị: hỏi lại.")

# ------------------------------------------------------------------ reference data (synthetic)
TEAMS = [
    ("Tổ ca nô mô phỏng lực lượng quân sự, phường Hóa Châu (TỔNG HỢP)", "ca_no", 10,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "van_chuyen_nguoi_benh", "cuu_ho_ban_dem"], "Phường Hóa Châu, Thành phố Huế"),
    ("Nhóm đò máy tình nguyện ven sông Bồ (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"], "Xã Quảng Điền, Thành phố Huế"),
    ("Tổ mở đường và xử lý sạt lở mô phỏng đơn vị công binh (TỔNG HỢP)", "duong_bo", 12,
     ["xu_ly_sat_lo", "mo_duong", "so_cap_cuu"], "Xã Khe Tre, Thành phố Huế"),
    ("Tổ ca nô mô phỏng lực lượng cứu hộ, xã Đại Lộc (TỔNG HỢP)", "ca_no", 8,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "cuu_ho_ban_dem"], "Xã Đại Lộc, Thành phố Đà Nẵng"),
    ("Tổ dân quân xã Hà Nha (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"], "Xã Hà Nha, Thành phố Đà Nẵng"),
    ("Nhóm thuyền thúng tình nguyện phường Hội An (TỔNG HỢP)", "ca_no", 4,
     ["cuu_nan_duong_thuy", "tiep_te"], "Phường Hội An, Thành phố Đà Nẵng"),
    ("Tổ sơ cấp cứu và tiếp tế mô phỏng Hội Chữ thập đỏ (TỔNG HỢP)", "duong_bo", 4,
     ["so_cap_cuu", "tiep_te", "cham_soc_tre_so_sinh", "ho_tro_tam_ly"], "Xã Nam Phước, Thành phố Đà Nẵng"),
    ("Tổ ca nô mô phỏng lực lượng quân sự, xã Nghĩa Hành (TỔNG HỢP)", "ca_no", 8,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "van_chuyen_so_tan"], "Xã Nghĩa Hành, Tỉnh Quảng Ngãi"),
]

# (commune key, depth_class, nominal radius km). Lowland units only: mountain units had landslides, so no polygon.
FLOOD_ZONES = [
    ("HVI", "1_2m", 0.9),
    ("QTH", "1_2m", 1.4),
    ("QPH", "1_2m", 1.4),
    ("PSO", "1_2m", 1.2),
    ("HTO", "1_2m", 1.3),
    ("KLO", "1_2m", 0.5),
    ("VDA", "1_2m", 0.6),
    ("TTH", "0_5_1m", 1.2),
    ("AIN", "1_2m", 1.1),
    ("DCU", "tren_2m", 1.2),
    ("DDO", "1_2m", 1.3),
    ("DLA", "1_2m", 1.2),
    ("DTA", "1_2m", 1.2),
    ("DVI", "1_2m", 1.2),
    ("DQU", "tren_2m", 1.2),
    ("MAN", "1_2m", 0.4),
    ("CNA", "tren_2m", 0.5),
    ("CKI", "1_2m", 0.7),
    ("NDU", "0_5_1m", 1.0),
    ("HDU", "0_5_1m", 1.2),
]

# (facts used, source, URL, label: V = page opened and read, SR = search snippet only)
FACTS = [
    ("Đêm 26/10: Huế hú còi báo mưa lũ. 27/10: hồ Hương Điền, Bình Điền, Tả Trạch lên tới mức tràn, sông Hương và "
     "sông Bồ vượt báo động 3; 18:00 có 32/40 xã, phường ngập 1–1,5 m. Có nơi dân không chịu rời nhà, phải cưỡng chế "
     "sơ tán",
     "Nhân Dân, 28/10/2025",
     "https://nhandan.vn/hue-da-nang-don-suc-vuot-mua-lu-lich-su-post918552.html", "V"),
    ("Bạch Mã 1.739 mm trong 24 giờ (19:00 ngày 26/10 đến 19:00 ngày 27/10)", "Tiền Phong",
     "https://tienphong.vn/post-1791898.html", "SR"),
    ("Đỉnh lũ: sông Hương tại Kim Long 5,05 m lúc 20:00 ngày 27/10; sông Thu Bồn tại Câu Lâu 5,62 m lúc 02:00 và tại "
     "Hội An 3,39 m lúc 03:00 ngày 30/10. Tổng mưa từ 19:00 ngày 26/10 đến 07:00 ngày 30/10: Bạch Mã 3.211 mm, Khe "
     "Tre 1.647 mm",
     "AHA Centre, Flash Update No.1, 30/10/2025",
     "https://ahacentre.org/flash-update/flash-update-no-01-flooding-in-central-viet-nam-30-october-2025/", "V"),
    ("Từ chiều 27/10: lời cầu cứu tăng nhanh trên mạng xã hội ở Quế Phước, Đại Lộc, Hà Nha, Hội An", "VnExpress",
     "https://vnexpress.net/cho-cuu-ho-giua-nuoc-lu-4956531.html", "V"),
    ("28/10: sông Vu Gia tại Ái Nghĩa 10,16 m lúc 05:00; Kim Long 4,61 m và Phú Ốc 4,87 m lúc 08:00; quốc lộ 1 qua "
     "Phú Lộc, Lộc An, Hưng Lộc ngập nhiều đoạn dài vài trăm mét; Huế có 202.137 và Đà Nẵng hơn 100.000 khách hàng "
     "mất điện",
     "Tiền Phong, 28/10/2025",
     "https://tienphong.vn/sang-28-10-nuoc-bua-vay-ha-du-da-nang-sat-lo-khap-noi-o-mien-nui-post1791026.html", "V"),
    ("Diễn biến theo ngày: 27/10 xã Thượng Đức bị chia cắt; 28/10 sạt lở ở xã A Vương, dân đã sơ tán kịp; 29/10 "
     "Quảng Ngãi bị ngập nặng, sạt lở ở Tây Trà; 31/10 Hội An bắt đầu rút; 3/11 lũ lên lại ở Huế và Đà Nẵng, sạt lở "
     "lớn ở Thượng Đức",
     "Báo Lào Cai, 9/11/2025",
     "https://baolaocai.vn/11-ngay-dem-mien-trung-vat-lon-voi-lu-sat-lo-va-bao-tan-pha-post886397.html", "V"),
    ("05:00 ngày 29/10: 10 xã của Đà Nẵng bị cô lập hoàn toàn (Gò Nổi, Thượng Đức, Vu Gia, Hà Nha, Đại Lộc, Nông "
     "Sơn, Quế Phước, Duy Xuyên, Thu Bồn, Phú Thuận)",
     "Nhân Dân, 29/10/2025", "https://nhandan.vn/ocop/da-nang-mua-lu-da-lam-6-nguoi-chet-post918858.html", "V"),
    ("Tính đến 07:00 ngày 29/10: 444 sự cố lưới điện, hơn 413.000 khách hàng mất điện ở Quảng Trị, Huế, Đà Nẵng, "
     "phần lớn do chủ động cắt điện",
     "VOV", "https://vov.vn/xa-hoi/mua-lu-mien-trung-hon-440-vu-su-co-dien-400-nghin-khach-hang-mat-dien-post1241699.vov",
     "V"),
    ("Đỉnh lũ ngày 29/10 ở Quảng Ngãi: Trà Khúc 7,87 m và Châu Ổ 5,06 m lúc 15:00, Sông Vệ 4,88 m lúc 17:00; 5.448 "
     "nhà ngập, riêng xã Phước Giang 1.986 nhà, sâu trung bình 0,5–1,5 m; đã sơ tán 1.463 hộ. Từ đêm 31/10 mưa to "
     "trở lại, trạm Trà Tân 470 mm đến 11:00 ngày 4/11",
     "UBND tỉnh Quảng Ngãi, Báo cáo nhanh số 9 (số 103/BCN-UBND, 5/11/2025)",
     "https://vanban.quangngai.gov.vn/upload/2007099/20251106/Bao_cao_so_9_cap_nhat_ngay_5_11_2025_signed_610d4.pdf", "V"),
    ("Sông Bồ tại Phú Ốc đỉnh 5,27 m lúc 18:00 ngày 29/10, trên mức lũ lịch sử năm 2020 là 0,03 m. 08:00 ngày 30/10: "
     "Phú Ốc 4,39 m, Kim Long 3,54 m, Ái Nghĩa 9,74 m, Câu Lâu 5,47 m, Trà Khúc 5,25 m, đều đang xuống",
     "NCHMF, bản tin DBLU_110/09h00/DBQG ngày 30/10/2025",
     "https://kttv.gov.vn//upload/thuyvan2/2025/10/30/dbqg_lulu_20251030_0900.pdf", "V"),
    ("Sáng 31/10 ở Huế: nước cơ bản rút khỏi quốc lộ 1 và nội thị, nhưng 26/40 phường, xã còn ngập 0,7–1 m, khoảng "
     "13.300 nhà còn ngập, nhiều nhất ở Quảng Điền, Hóa Châu, Dương Nỗ, Phú Hồ",
     "VOH, 31/10/2025",
     "https://voh.com.vn/xa-hoi/hue-nuoc-lu-rut-cham-hon-13000-nha-van-ngap-sau-10-nguoi-thiet-mang-633489.html", "V"),
    ("3/11: tin đồn vỡ đường ống nước đầu nguồn lan ở Huế, đơn vị cấp nước bác bỏ chiều cùng ngày; sông Hương và "
     "sông Bồ lại vượt báo động 3 gần 1 m",
     "Znews, 3/11/2025", "https://znews.vn/hue-bac-tin-vo-duong-ong-nuoc-thuong-nguon-post1598855.html", "V"),
    ("5/11: bốn thôn ở xã Trà Tân (Đà Nẵng) còn bị cô lập do sạt lở. Toàn miền Trung có 49 người chết, 6 người mất "
     "tích tính đến 17:00. Số người chết chỉ ghi ở datasheet, không có trong tin nào",
     "Nhân Dân, 5/11/2025",
     "https://nhandan.vn/ocop/55-nguoi-chet-va-mat-tich-do-mua-lu-mien-trung-tiep-tuc-ung-pho-bao-so-13-post920824.html", "V"),
    ("Từ 1/7/2025 bỏ cấp huyện, còn 34 tỉnh, thành; Quảng Nam nhập vào Đà Nẵng, Kon Tum nhập vào Quảng Ngãi, Huế giữ "
     "nguyên",
     "Nghị quyết 202/2025/QH15",
     "https://luatvietnam.vn/hanh-chinh/nghi-quyet-202-2025-qh15-cua-quoc-hoi-ve-viec-sap-xep-don-vi-hanh-chinh-cap-tinh-402728-d1.html",
     "V"),
    ("Sắp xếp cấp xã ở Huế (đối chiếu bảng ở mục 3)", "Nghị quyết 1675/NQ-UBTVQH15",
     "https://luatvietnam.vn/co-cau-to-chuc/nghi-quyet-1675-nq-ubtvqh15-cua-uy-ban-thuong-vu-quoc-hoi-ve-viec-sap-xep-cac-don-vi-hanh-chinh-cap-xa-cua-thanh-pho-hue-nam-2025-403027-d1.html",
     "V"),
    ("Sắp xếp cấp xã ở Đà Nẵng (đối chiếu bảng ở mục 3)", "Nghị quyết 1659/NQ-UBTVQH15",
     "https://luatvietnam.vn/co-cau-to-chuc/nghi-quyet-1659-nq-ubtvqh15-cua-uy-ban-thuong-vu-quoc-hoi-ve-viec-sap-xep-cac-don-vi-hanh-chinh-cap-xa-cua-thanh-pho-da-nang-nam-2025-403019-d1.html",
     "V"),
    ("Sắp xếp cấp xã ở Quảng Ngãi (đối chiếu bảng ở mục 3)", "Nghị quyết 1677/NQ-UBTVQH15",
     "https://hoatieu.vn/phap-luat/nghi-quyet-1677-nq-ubtvqh15-2025-233575", "V"),
]

# Hard cases on purpose -> message keys
HARD_CASES = [
    ("Sự vụ leo thang dần tới P1", ["d02", "h02", "k02", "n02", "p02", "ae02", "an02", "ba02", "bn02", "bs02"]),
    ("Ranh giới P1/P2, cần người rà kỹ", ["p01", "q01", "ad01", "ae01", "ba01", "bb01", "bj01", "br01", "bs01"]),
    ("Ranh giới P2/P3, cần người rà kỹ", ["au01", "ay01", "bp01", "an03"]),
    ("Câu phủ định: chưa ngập, chưa cần cứu, không cần cứu nữa", ["b01", "c01", "i01", "x01", "aq01", "be01", "bo01", "bu01"]),
    ("Tin báo đã cứu nhưng vẫn P1", ["ax03"]),
    ("Báo đã an toàn: chỉ người trực được hạ mức", ["d03", "m03", "v02", "ag03", "q02", "ar02", "as03", "ba03"]),
    ("Đăng lại sau khi đã cứu xong", ["d04", "ag04", "m04"]),
    ("Tin sai: ảnh cũ, ghi âm, video, quyên tiền, tin đồn", ["u01", "z01", "ao01", "at01", "bk01", "bm01"]),
    ("Không có vị trí, không được đoán", ["f01", "aa01", "ac01", "bc01", "bw01", "by01"]),
    ("Vị trí chỉ nằm ở định vị đính kèm", ["bz01"]),
    ("Trùng tên: hai xã Trà Tân cũ, hai phường Hương Trà mới, phường và huyện Phong Điền", ["bw01", "bv01", "bo01", "w01"]),
    ("Tên mới lấy lại tên huyện cũ (xã Đại Lộc): không phải tên cũ", ["bt01"]),
    ("Cùng xã, khác hộ: không gộp", ["y01", "x01", "bz01", "ba01", "ap01", "bh01", "bu01", "bx01"]),
    ("Tin gộp hai hộ", ["s01"]),
    ("Số người lệch giữa các tin cùng sự vụ", ["n01", "n02", "ag01", "ag02"]),
    ("Con số không phải số người", ["g01", "aj01", "ax02", "bg01"]),
    ("Cần người thật trả lời: khủng hoảng tâm lý", ["bj01"]),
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
    # The package gives several communes of this area one placeholder centroid. Two units on one point would make
    # every distance in this scenario meaningless, so such units must not be used.
    centroids = Counter((c["old_lat"], c["old_lon"]) for c in out.values())
    shared = [c["admin_old"] for c in out.values() if centroids[(c["old_lat"], c["old_lon"])] > 1]
    if shared:
        raise SystemExit(f"units sharing one centroid: {shared}")
    return out


def offset_seconds(when: str) -> int:
    day, hm = when.split()
    h, m = (int(x) for x in hm.split(":"))
    at = BASE_TIME.replace(month=10 if int(day) >= 26 else 11, day=int(day), hour=h, minute=m)
    return int((at - BASE_TIME).total_seconds())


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

    msg_id = {m["key"]: f"S3-{i:04d}" for i, m in enumerate(ordered, start=1)}
    inc_id: dict[str, str] = {}
    first: dict[str, str] = {}
    for m in ordered:
        inc_id.setdefault(m["inc"], f"S3-I-{len(inc_id) + 1:03d}")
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
        if m["pin"]:
            assert loc is not None
            tags.add("dinh_vi")
            attachments.append(
                {
                    "kind": "location",
                    "lat": loc["lat"],
                    "lon": loc["lon"],
                    "source": "zalo_chia_se_vi_tri",
                }
            )
        if m["media"]:
            attachments.append({"kind": m["media"], "uri": f"synthetic://s3/{mid.lower()}"})
        if m["channel"] == "hotline_transcript":
            tags.add("ban_ghi_tong_dai")
        dup_of = None if first[m["inc"]] == mid else first[m["inc"]]
        notes = refs(m["notes"])
        if dup_of:
            notes = f"Trùng {inc_id[m['inc']]} (tin gốc {dup_of}). {notes}".strip()
        shared = NOT_ONE_HOUSEHOLD.get(m["inc"])
        if shared:
            notes = f"{notes} Không gắn với một hộ: {shared}.".strip()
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
                "household_id": None if shared else inc_id[m["inc"]].replace("-I-", "-H-"),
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
        "note": "Đội cứu hộ TỔNG HỢP cho S3. Tên chỉ mô phỏng loại lực lượng, không đại diện đơn vị thật. Căn cứ là tâm "
        "đơn vị hành chính theo vietnamadminunits, không phải trụ sở thật.",
        "generated_by": "data/tools/build_s3.py",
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
                    "zone_id": f"S3-FZ-{i:02d}",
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
        "name": "S3 synthetic flood zones",
        "description": "synthetic, illustrative only (source=minh_hoa_tong_hop). Vùng ngập minh họa cho S3: không phải "
        "quan trắc, không tính vào độ tin cậy. Không lấy từ bản đồ Copernicus EMSR848.",
        "generated_by": "data/tools/build_s3.py",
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
            alone, bedridden, newborn = rng.random() < 0.1, rng.random() < 0.07, rng.random() < 0.06
            vulnerable = ["nguoi_gia"] if alone or bedridden else []
            vulnerable += ["nam_liet"] if bedridden else []
            vulnerable += ["tre_so_sinh"] if newborn and not alone else []
            last = BASE_TIME - timedelta(minutes=rng.randint(10, 14 * 60)) if rng.random() < 0.85 else None
            ref = "ref-" + hashlib.sha256(f"0900000{n:03d}".encode()).hexdigest()[:16]
            hid = f"S3-HH-{n:04d}"
            households.append(
                {
                    "household_id": hid,
                    "commune_code": c["ward_code"],
                    "thon": f"{'Tổ' if urban else 'Thôn'} {rng.randint(1, 6)}",
                    "lat": round(lat, 5),
                    "lon": round(lon, 5),
                    "location_resolution": "nha" if rng.random() < 0.7 else "thon",
                    "members": 1 if alone else rng.randint(2, 7),
                    "vulnerable": vulnerable,
                    "cannot_self_move": "nam_liet" in vulnerable or "tre_so_sinh" in vulnerable,
                    "lives_alone": alone,
                    "single_storey": rng.random() < 0.45,
                    "contact_ref": ref if rng.random() < 0.6 else None,
                    "list_source": "tong_hop",
                    "last_contact_at": last.isoformat() if last else None,
                }
            )
            roll = rng.random()
            at = BASE_TIME - timedelta(minutes=rng.randint(30, 300))
            if roll < 0.25:
                statuses.append(
                    {
                        "household_id": hid,
                        "state": "da_so_tan",
                        "source": "diem_so_tan",
                        "actor_id": "to-truong-tong-hop",
                        "at": at.isoformat(),
                    }
                )
            elif roll < 0.45:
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
        "generated_by": "data/tools/build_s3.py",
        "seed": SEED + 4,
        "note": "Sổ hộ TỔNG HỢP cho demo. Không họ tên, không số điện thoại; khóa liên lạc là băm của số giả. Tỉ lệ cờ và "
        "trạng thái ban đầu là [Mục tiêu] cho dữ liệu mẫu, không phải số đo.",
        "households": households,
        "initial_status": statuses,
    }


def name_usage(messages: list[dict], labels: list[dict]) -> Counter[str]:
    """How the located messages name their commune after the reform: old name, new name, both or neither."""

    def short(unit: str) -> str:
        ward = strip_accents(unit.split(",")[0]).lower()
        return re.sub(r"^(?:xa|phuong|thi tran) ", "", ward)

    usage: Counter[str] = Counter()
    for m, lb in zip(messages, labels, strict=True):
        if not lb["admin_old"]:
            continue
        text = strip_accents(m["text"]).lower()
        old, new = short(lb["admin_old"]), short(lb["admin_new"])
        if old.replace(" ", "") == new.replace(" ", ""):
            usage["same"] += 1
            continue
        has_old = re.search(rf"\b{re.escape(old)}\b", text) is not None
        has_new = re.search(rf"\b{re.escape(new)}\b", text) is not None
        usage[{(1, 0): "old", (0, 1): "new", (1, 1): "both", (0, 0): "none"}[has_old, has_new]] += 1
    return usage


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
    usage = name_usage(messages, labels)
    return f"""# Datasheet: kịch bản S3, lũ lịch sử miền Trung (Huế, Đà Nẵng, Quảng Ngãi), 26/10–5/11/2025

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI (Claude Code) viết theo *mẫu hình* đã được báo chí và cơ quan chức năng
> ghi nhận. Không có tin nhắn, họ tên, số điện thoại hay hình ảnh của người thật, và không có sự vụ nào ứng với một nạn nhân
> có thật. Nhãn là **bản đề xuất của AI, chưa được hai người rà soát** (`label_review_status = CHUA_RA_SOAT`).
>
> **Tập hiệu chuẩn.** Đội **được** dùng S3 để chỉnh quy tắc, ngưỡng và prompt. Vì vậy **không bao giờ** được báo cáo số đo trên S3
> như kết quả trên tập giữ riêng. Khi nhắc tới số đo của S3 phải ghi rõ "tập hiệu chuẩn".

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `{SCN_ID}` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `{BASE_TIME.isoformat()}` (giờ Việt Nam) |
| Thời lượng | {DURATION_S // 3600} giờ, đến `{(BASE_TIME + timedelta(seconds=DURATION_S)).isoformat()}` |
| Số tin / số sự vụ | {n_msg} / {n_inc} |
| Địa bàn | {len(communes)} đơn vị cấp xã cũ ở Huế, Đà Nẵng (gồm Quảng Nam cũ) và Quảng Ngãi |
| Vai trò tập | `{DATASET_ROLE}` (hiệu chuẩn: được dùng để chỉnh, không được báo cáo như tập giữ riêng) |
| Sinh bởi | `data/tools/build_s3.py`, seed `{SEED}`, `vietnamadminunits` {PKG_VERSION} |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Làm **tập hiệu chuẩn**: chỗ để chỉnh quy tắc, từ điển phương ngữ, ngưỡng gộp trùng và ngưỡng từ chối mà không đụng vào tập giữ
  riêng.
- Đưa vào giọng miền Trung (mô, răng, chừ, ni, nớ, tê, o, mệ, ôn, mạ, tra) và cách nói hiểm họa mà S1 ít có: sạt lở, ngầm tràn,
  gác lửng, lũ lên lần hai.
- Thử việc đổi tên địa giới: sự kiện xảy ra **sau** 1/7/2025 nên người dân gọi lẫn lộn tên cũ và tên mới.

## 2. Sự kiện thật được bám và nguồn

Nhãn nguồn: **[V]** đã mở trang nguồn và đọc con số; **[SR]** mới thấy qua đoạn trích của công cụ tìm kiếm, phải kiểm lại trước khi
trích trên slide. Phần lớn trang báo được đọc qua công cụ đọc web có bước tóm tắt tự động, nên cần mở lại bằng mắt trước khi trích
nguyên văn. Báo cáo của UBND tỉnh Quảng Ngãi và bản tin của NCHMF được đọc trực tiếp trên bản PDF. Ngày truy cập: 17/12/2026.

| Dữ kiện dùng | Nguồn | Nhãn | URL |
|---|---|---|---|
{fact_rows}

Cách dùng dữ kiện:

- Các tin theo **chiều nước** của nguồn: sông Hương lên đỉnh tối 27/10, sông Bồ còn lên tới chiều 29/10; Thu Bồn lên tới rạng sáng
  30/10; Quảng Ngãi lên đỉnh chiều 29/10; nước rút dần từ 30/10; lũ lên lại ở Huế và Đà Nẵng ngày 3/11.
- Số liệu mưa chỉ lấy từ trạm đo và báo cáo. Không dùng số của mô hình tái phân tích vì thấp hơn số trạm rất nhiều.
- **Mô phỏng, không có nguồn:** mực nước ở từng hộ, giờ của từng tin, các vụ ở ngầm tràn, vết nứt và điểm sạt gần nhà, xe khách kẹt
  ở Lộc An, số người ở từng điểm sơ tán, việc xã Cà Đam bị cắt đường, và mọi ca bệnh.
- Mẫu hình **không có nguồn riêng cho đợt này**: ghi âm đồn xả hồ, quyên tiền mạo danh, video dựng bằng AI, video cầu sập, ảnh lụt
  cũ. Đây là mẫu hình tin giả chung (xem nguồn trong datasheet của S1), không được trích như việc đã xảy ra trong đợt lũ này. Riêng
  tin đồn vỡ ống nước ({msg_id["bm01"]}) có nguồn.

Tránh đụng tới người thật:

- Không tin nào nêu số người chết, hay nhắc khe, thôn, xóm gắn với một thảm kịch có thật.
- Đã tra báo về các xã, phường có người chết hoặc mất tích ở Huế (Tiền Phong 1/11, VOH 6/11/2025) và Quảng Ngãi (Báo cáo nhanh số
  9). S3 vẫn có tin ở Kim Trà, Thanh Thủy, Vỹ Dạ, Kim Long, Hương Trà, Quảng Điền vì đây là các đơn vị rộng, nhưng không tin nào ở
  đó kể chuyện mất tích, đuối nước hay điện giật. Với Đà Nẵng **chưa tìm được** danh sách theo xã.
- Vài tình huống lúc đầu trùng nét với bài báo đã được đổi địa bàn, số người và hoàn cảnh trước khi sinh dữ liệu.

## 3. Địa bàn

Tên mới, mã xã mới và tâm đơn vị lấy từ `vietnamadminunits` {PKG_VERSION} (MIT) bằng `convert_address(...)`, sau đó đối chiếu với ba
nghị quyết sắp xếp cấp xã ở mục 2. Cột "đơn vị cũ" là tên ngay trước 1/7/2025: lúc đó Huế đã là thành phố trực thuộc trung ương (từ
1/1/2025), có quận Phú Xuân, quận Thuận Hóa và thị xã Phong Điền; huyện Nam Đông đã nhập vào huyện Phú Lộc.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
{unit_rows}

Cách các tin có vị trí gọi tên xã của mình:

| Cách gọi | Số tin |
|---|---:|
| Chỉ nêu tên xã, phường cũ | {usage["old"]} |
| Chỉ nêu tên xã, phường mới | {usage["new"]} |
| Nêu cả tên cũ và tên mới | {usage["both"]} |
| Tên cũ và tên mới giống nhau | {usage["same"]} |
| Không nêu tên xã (chỉ có định vị hoặc tên khác) | {usage["none"]} |

- Gói dùng chung một tâm cho nhiều xã ở vùng Nông Sơn cũ (Quế Lâm, Quế Lộc, Phước Ninh, Trung Phước) và không nhận ra xã Phú Mậu. Các
  xã đó không được chọn; script báo lỗi nếu hai đơn vị được dùng có cùng tâm.
- Tâm **mới** của phường Hương Trà (Huế) trong gói cách tâm phường Tứ Hạ cũ khoảng 15 km, có thể là lỗi của gói. Nhãn dùng tâm cũ.
- Mốc nhỏ (nhà văn hóa, trường học, nhà thờ tộc, trạm biến áp, ngầm tràn) là **mô phỏng**.

## 4. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết từng tin và đề xuất nhãn theo yêu cầu của đội, ngày
  17/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s3.py`, không sinh từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Mỗi tin cộng thêm 0–59 giây ngẫu nhiên.
- Tọa độ hộ là tâm đơn vị **cũ** dịch ngẫu nhiên đều trong đĩa bán kính 0,3–1,5 km tùy cỡ đơn vị. Mọi tin cùng sự vụ dùng chung một
  điểm. Tin cấp xã (đường sá) dùng đúng tâm, không dịch.
- Bản ghi tổng đài là văn bản tổng hợp. Ảnh, video, ghi âm là đường dẫn giữ chỗ `synthetic://...`.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email, không có tên người.
- `--check` còn so các tin với S1 và S2: không tin nào được trùng một chuỗi {SHINGLE} từ liên tiếp (đã bỏ dấu).

## 5. Quy ước nhãn

Giống S1 (mục 6 trong datasheet của S1) và S2: cùng enum, cùng tiêu chí P1, P2, P3, cùng bộ thẻ `tags`. Nhắc lại:

- `people_count`, `vulnerable`, `hazards`, `water_trend` theo **nội dung của chính tin đó**; vị trí theo **vị trí thật của sự vụ**.
- `urgency` là mức của sự vụ lúc tin đến; tin sai hoặc lỗi thời quy ước là `P3`.
- `household_id` (thêm 24/12/2026, F04 T030): mã hộ trong nhãn, `null` kèm lý do ở `notes` khi tin không gắn với đúng một hộ. Do AI
  suy từ sự vụ và `notes`, **chưa có người rà**; không trỏ tới sổ hộ `households.json`. S2 và S4 đã đóng băng nên không có trường này.
- `water_trend`: tin nói nước vừa vào hoặc vừa chạm tới đâu ("vô tới giường rồi", "mấp mé tra rồi") là `dang_len`; tin chỉ nêu
  mức nước ("ngang ngực") là `khong_ro`. S1 và S2 gán theo hướng này nhưng chưa thật nhất quán.
- Thẻ `ten_cu` chỉ tính tên **huyện, quận, thành phố, tỉnh cũ**, không tính tên xã cũ. Nhiều xã, phường mới lấy lại tên huyện cũ
  ("xã Đại Lộc", "phường Hương Trà"): có chữ "xã" hoặc "phường" đứng ngay trước thì là tên mới, không gắn thẻ. "Huế", "Đà Nẵng",
  "Quảng Ngãi" vẫn là tên tỉnh, thành hiện hành.
- Nhãn gán theo nội dung, **không** sửa theo điểm số khi phát lại.

| Ca khó có chủ đích | Tin |
|---|---|
{hard_rows}

## 6. Phân bố thực tế (đếm lại sau khi sinh)

<!-- DIST:BEGIN -->
{dist_table}
<!-- DIST:END -->

## 7. File kèm theo

| File | Nội dung | Cách hệ thống dùng |
|---|---|---|
| `households.json` | Sổ hộ tổng hợp (F12) | Nạp theo mã kịch bản đang phát |
| `reference/flood_zones.geojson` | Vùng ngập minh họa, `source = minh_hoa_tong_hop` | Làm bằng chứng, không tính vào độ tin cậy |
| `reference/teams.json` | {len(TEAMS)} đội cứu hộ tổng hợp | Dùng để đề xuất phân công |
| `reference/admin_aliases.csv` | Biến thể tên cũ | Dùng khi tìm xã, phường |

`cuunan-replay --scenario {SCN_ID}` tự lấy tỉnh, tỉnh cũ gợi ý và vùng ngập từ `suggested_env` của `scenario.json`, và lấy đội cùng tên cũ từ
`reference/`. API cũng vậy khi khởi động với `CUUNAN_SCENARIO={SCN_ID}`. Biến môi trường đặt rõ thì thắng.

`CUUNAN_AREA_HINT_OLD_PROVINCES` gồm các tỉnh cũ nằm trong vùng lũ, không có Kon Tum dù Kon Tum nay thuộc Quảng Ngãi.

## 8. Giới hạn

- {n_msg} tin, {n_inc} sự vụ: đủ để thử và chỉnh, chưa đủ để kết luận thống kê.
- Cùng một AI viết tin và gán nhãn; chưa có người gán độc lập, chưa có Cohen's kappa. Phương ngữ Huế, Quảng Nam, Quảng Ngãi chỉ
  gần đúng, cần người địa phương đọc lại. Chưa có tin viết bằng tiếng Cơ Tu, Co hay Hrê.
- Các tỷ lệ phân bố là mục tiêu thiết kế của skill, không phải đo từ dữ liệu thật.
- Một số nhãn tin sai, lỗi thời dựa vào điều người ra đề biết mà luồng tin không có (ghi trong `notes`).
- Vùng ngập là đa giác minh họa quanh tâm xã. Copernicus có kích hoạt EMSR848 cho đợt lũ này nhưng S3 **không** dùng bản đồ đó.
- Điểm dịch chưa được kiểm tra rơi trên đất liền hay mặt nước.
- Bộ kiểm tính thẻ `khong_dau` theo ký tự, nên một tin tiếng Anh ({msg_id["az01"]}) cũng mang thẻ này.

## 9. Rà soát nhãn (việc của con người)

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả {n_msg} tin.
2. Tính Cohen's kappa, thống nhất các ca lệch, rồi mới đổi `label_review_status` thành `DA_RA_SOAT`.
3. Nên rà nhãn **trước** khi chỉnh quy tắc theo S3, để không chỉnh theo nhãn sai.

### Nhật ký chạy trên tập hiệu chuẩn

| Ngày | Ai chạy, bản nào | Mục đích | Việc đã làm sau khi thấy số |
|---|---|---|---|
| 17/12/2026 | Claude Code, bản chỉ quy tắc ở commit b2df38e, địa bàn S3 | Kiểm kịch bản phát lại được từ đầu tới cuối | Lần chạy đầu dừng vì gói địa chỉ không có tọa độ của hai huyện đảo Hoàng Sa và Lý Sơn. Sau khi sửa `backend/src/cuunan/geo/admin.py`, lệnh chạy hết 120 tin. `p1_recall` 0,543 (19/35), `p1_precision` 0,576, `urgency_accuracy` 0,442. Không sửa tin, nhãn, quy tắc hay ngưỡng sau khi thấy số. Nhãn chưa rà và đây là tập hiệu chuẩn nên **không** dùng các số này làm kết quả |

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên, mã và tọa độ
đơn vị hành chính lấy từ `vietnamadminunits` {PKG_VERSION} (MIT). Nguồn ở mục 2 chỉ được trích dữ kiện, không chép nội dung; ấn phẩm
của AHA Centre có giấy phép riêng, không cho sửa hay dùng trong sản phẩm, nên **không** có trong thư mục này.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s3.py          # sinh lại toàn bộ
backend/.venv/Scripts/python.exe data/tools/build_s3.py --check  # bộ kiểm chung, cộng kiểm trùng câu với S1, S2
backend/.venv/Scripts/python.exe data/tools/check_scenario.py data/scenarios/{SCN_ID}
```
"""


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj: Any) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def build() -> None:
    checker.use_scenario_area({"check": CHECK})
    communes = resolve_communes()
    messages, labels, msg_id, inc_id = build_messages(communes)
    for name, rows in (("messages.jsonl", messages), ("labels.jsonl", labels)):
        write_text(OUT / name, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    scenario = {
        "scenario_id": SCN_ID,
        "title": "Lũ lịch sử miền Trung: Huế, Đà Nẵng, Quảng Ngãi, 26/10–5/11/2025",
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
        "check": CHECK,
        "suggested_env": {
            "CUUNAN_SCENARIO": SCN_ID,
            "CUUNAN_OPERATING_PROVINCES": ["Huế", "Đà Nẵng", "Quảng Ngãi"],
            "CUUNAN_AREA_HINT_OLD_PROVINCES": ["Huế", "Đà Nẵng", "Quảng Nam", "Quảng Ngãi"],
            "CUUNAN_FLOOD_LAYER_FILE": f"data/scenarios/{SCN_ID}/reference/flood_zones.geojson",
        },
        "generator": "data/tools/build_s3.py",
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
    print(f"S3: {len(messages)} tin, {len(inc_id)} sự vụ -> {OUT}")


def word_shingles(path: Path) -> dict[tuple[str, ...], str]:
    """Runs of SHINGLE accent-stripped words -> msg_id. Transcript headers and operator turns are boilerplate."""
    out: dict[tuple[str, ...], str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        for part in row["text"].split("\n"):
            if part.startswith(("[", "TĐV:")):
                continue
            words = re.findall(r"\w+", strip_accents(part).lower())
            for i in range(len(words) - SHINGLE + 1):
                out.setdefault(tuple(words[i : i + SHINGLE]), row["msg_id"])
    return out


def copied_text() -> list[str]:
    """S3 messages that share a run of SHINGLE words with another scenario (copied or lightly edited text)."""
    own = word_shingles(OUT / "messages.jsonl")
    found = set()
    for other in COMPARE_WITH:
        theirs = word_shingles(DATA / "scenarios" / other / "messages.jsonl")
        found |= {f"{own[s]} ~ {theirs[s]}: {' '.join(s)}" for s in own.keys() & theirs.keys()}
    return sorted(found)


def main() -> int:
    ap = argparse.ArgumentParser(description="Sinh hoặc kiểm kịch bản S3")
    ap.add_argument(
        "--check",
        action="store_true",
        help="chạy check_scenario.py với địa bàn S3 và so câu chữ với S1, S2; không sinh lại",
    )
    args = ap.parse_args()
    if not args.check:
        build()
        return 0
    code = checker.main([str(OUT), "--reference", str(REF)])
    copied = copied_text()
    print(f"Trùng câu với S1, S2 (chuỗi {SHINGLE} từ): {len(copied)}")
    for line in copied:
        print("  -", line)
    return 1 if copied else code


if __name__ == "__main__":
    sys.exit(main())

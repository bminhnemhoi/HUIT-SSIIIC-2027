"""Build replay scenario S2 (Typhoon Yagi floods, Yên Bái - Bảo Yên - Hà Nội, 9-11/9/2024).

Deterministic: the same package version and seed always give the same files. Offline.

Run from the repo root, with the backend environment:
    export PYTHONIOENCODING=utf-8
    backend/.venv/Scripts/python.exe data/tools/build_s2.py
    backend/.venv/Scripts/python.exe data/tools/build_s2.py --check

Every message text below is SYNTHETIC. It was written by an AI assistant following reported *patterns* of the
real event (see datasheet.md); it is not a real person's message and does not depict an identifiable victim.
Phones use the 0900000xxx convention only. This scenario is held out: do not tune rules on it.

Outputs, all inside data/scenarios/S2-yagi-bac-bo-2024-09/:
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

SEED = 20240910
DATA = Path(__file__).resolve().parents[1]
SCN_ID = "S2-yagi-bac-bo-2024-09"
OUT = DATA / "scenarios" / SCN_ID
REF = OUT / "reference"
TZ = timezone(timedelta(hours=7))
BASE_TIME = datetime(2024, 9, 9, 6, 0, 0, tzinfo=TZ)
DURATION_S = 64 * 3600
TARGET_MSG_COUNT = (100, 120)
PKG_VERSION = version("vietnamadminunits")
# Held out. The evaluator only knows phat_trien, hieu_chuan, giu_rieng and reads any other value as phat_trien.
DATASET_ROLE = "giu_rieng"

# ------------------------------------------------------------------ geography
# Old (pre 1/7/2025) units, all real. key -> (address, jitter radius in km: small for urban wards)
COMMUNES: dict[str, tuple[str, float]] = {
    "HH": ("phường Hồng Hà, thành phố Yên Bái, tỉnh Yên Bái", 0.5),
    "NTH": ("phường Nguyễn Thái Học, thành phố Yên Bái, tỉnh Yên Bái", 0.5),
    "YN": ("phường Yên Ninh, thành phố Yên Bái, tỉnh Yên Bái", 0.5),
    "HM": ("phường Hợp Minh, thành phố Yên Bái, tỉnh Yên Bái", 0.8),
    "GP": ("xã Giới Phiên, thành phố Yên Bái, tỉnh Yên Bái", 1.0),
    "AL": ("xã Âu Lâu, thành phố Yên Bái, tỉnh Yên Bái", 1.0),
    "CP": ("thị trấn Cổ Phúc, huyện Trấn Yên, tỉnh Yên Bái", 1.0),
    "BD": ("xã Báo Đáp, huyện Trấn Yên, tỉnh Yên Bái", 1.5),
    "MA": ("thị trấn Mậu A, huyện Văn Yên, tỉnh Yên Bái", 1.0),
    "YH": ("xã Yên Hợp, huyện Văn Yên, tỉnh Yên Bái", 1.5),
    "PR": ("thị trấn Phố Ràng, huyện Bảo Yên, tỉnh Lào Cai", 1.0),
    "PK": ("xã Phúc Khánh, huyện Bảo Yên, tỉnh Lào Cai", 1.5),
    "VT": ("xã Việt Tiến, huyện Bảo Yên, tỉnh Lào Cai", 1.5),
    "XT": ("xã Xuân Thượng, huyện Bảo Yên, tỉnh Lào Cai", 1.5),
    "BH": ("xã Bảo Hà, huyện Bảo Yên, tỉnh Lào Cai", 1.5),
    "PT": ("phường Phúc Tân, quận Hoàn Kiếm, thành phố Hà Nội", 0.4),
    "CD": ("phường Chương Dương, quận Hoàn Kiếm, thành phố Hà Nội", 0.4),
    "TG": ("xã Trung Giã, huyện Sóc Sơn, thành phố Hà Nội", 1.2),
    "TH": ("xã Tân Hưng, huyện Sóc Sơn, thành phố Hà Nội", 1.2),
    "VL": ("xã Việt Long, huyện Sóc Sơn, thành phố Hà Nội", 1.2),
    "XG": ("xã Xuân Giang, huyện Sóc Sơn, thành phố Hà Nội", 1.2),
}
BBOX = (20.9, 22.5, 104.1, 106.1)  # lat_min, lat_max, lon_min, lon_max

# Old district or province names, matched on accent-stripped lowercase text. "phường Yên Bái", "xã Bảo Yên",
# "xã Trấn Yên", "xã Sóc Sơn" and "phường Hoàn Kiếm" are NEW units (since 1/7/2025), so they do not count.
OLD_NAME_PATTERNS = [
    r"(?<!phuong )(?<!p\. )\byen bai\b",
    r"(?<!xa )\b(?:bao yen|van yen|tran yen|soc son)\b",
    r"(?<!phuong )\bhoan kiem\b",
]

PHASES = [
    ("Ngày 9/9, 06:00–18:00 (nước sông bắt đầu lên)", 0, 12 * 3600),
    ("Đêm 9–10/9, 18:00–05:00 (nước lên nhanh, mất điện)", 12 * 3600, 23 * 3600),
    ("Sáng 10/9, 05:00–12:00 (lũ quét, sạt lở ở vùng Bảo Yên cũ)", 23 * 3600, 30 * 3600),
    ("Chiều và tối 10/9, 12:00–24:00 (đỉnh lũ sông Thao 17:00)", 30 * 3600, 42 * 3600),
    ("Ngày 11/9, 00:00–22:00 (Yên Bái rút, Hà Nội sơ tán)", 42 * 3600, 64 * 3600 + 1),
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
    pin: bool = False,
    media: str | None = None,
    notes: str = "",
) -> None:
    """Add one message. ``haz``, ``vul`` and ``tags`` are space-separated enum values."""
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


def call(*turns: str, end: str = "") -> str:
    """Synthetic hotline transcript: turns alternate operator (TĐV) and caller (NG), operator first."""
    lines = [HDR]
    lines += [f"{'TĐV' if i % 2 == 0 else 'NG'}: {t}" for i, t in enumerate(turns)]
    if end:
        lines.append(f"[{end}]")
    return "\n".join(lines)


# Hand-written message data: keep the compact layout.
# fmt: off

# --- Ngày 9/9: nước sông bắt đầu lên ---------------------------------------
incident("thacba_info", None)
msg("a01", "thacba_info", "9 07:20", "zalo", "tinh_nguyen",
    "Thông tin cho bà con: sáng nay thủy điện Thác Bà mở cửa xả mặt thứ ba. Nhà nào ở vùng thấp ven sông Chảy phía "
    "hạ du thì kê đồ lên cao, sạc đầy điện thoại, để ý loa của thôn. Ai cần người giúp dọn đồ thì nhắn nhóm.",
    "P3", "khac", tags="tin_chung thieu_vi_tri",
    notes="Thông tin chung, không phải yêu cầu. Giờ mở cửa xả bám nguồn [SR], xem datasheet mục 2.")

incident("hh_to3", "HH")
msg("b01", "hh_to3", "9 08:35", "zalo", "nan_nhan",
    "Nước sông lên sát mặt đường rồi các bác ơi. Nhà em ở tổ 3 phường Hồng Hà, nhà cấp 4, 4 người, có cháu 2 tuổi. "
    "Phường có chỗ nào cho gửi đồ với tránh tạm không ạ?",
    "P2", "nuoc_dang", people=4, vul="tre_em", water="dang_len",
    notes="Nước chưa vào nhà, hỏi chỗ tránh sớm. Sự vụ lên P1 ở {msg:b02}.")

incident("gp_bacu", "GP")
msg("c01", "gp_bacu", "9 10:05", "web", "nan_nhan",
    "Thôn 2 xã Giới Phiên. Nhà có hai ông bà, ông 78 tuổi, bà 75 tuổi, con cái đi làm xa. Nước đã vào vườn, cách thềm "
    "khoảng 30 cm. Xin đăng ký người đến giúp đưa ông bà lên nhà văn hóa trước khi trời tối.",
    "P2", "nuoc_dang", people=2, vul="nguoi_gia", water="dang_len")

incident("ma_kho", "MA")
msg("d01", "ma_kho", "9 11:30", "sms", "nan_nhan",
    "Kho gao nha toi o Mau A sap ngap, nha 3 nguoi dang khuan len gac. Nguoi van an toan. Ai co bat voi xe tai cho "
    "muon",
    "P3", "nuoc_dang", people=3, water="dang_len", tags="khong_dau",
    notes="Xin hỗ trợ tài sản, người an toàn.")

incident("yn_ngo", "YN")
msg("e01", "yn_ngo", "9 13:10", "zalo", "nan_nhan",
    "Ngõ nhà em ở phường Yên Ninh nước đã ngang bắp chân, nước cống đùn lên chứ chưa phải nước sông. Nhà 5 người, có "
    "tầng 2. Cho em hỏi tối nay có phải di dời không?",
    "P2", "nuoc_dang", people=5, water="dang_len",
    notes="Có tầng 2 để trú: P2.")

incident("cp_baubi", "CP")
msg("f01", "cp_baubi", "9 14:20", "zalo", "nguoi_than",
    "Em gái em bầu 8 tháng đang ở một mình tại thị trấn Cổ Phúc, huyện Trấn Yên, chồng đi công trình chưa về được. Nước "
    "mấp mé sân rồi. Có ai gần đó qua đưa em ấy lên chỗ cao giúp với ạ, em đang ở Bắc Ninh.",
    "P2", "nuoc_dang", people=1, vul="thai_phu", water="dang_len", tags="ten_cu",
    notes="Thai phụ ở một mình, nước chưa vào nhà: P2. Lên P1 ở {msg:f02}.")

incident("nth_xe", "NTH")
msg("g01", "nth_xe", "9 15:00", "sms", "nan_nhan",
    "Mn cho hoi duong qua Nguyen Thai Hoc con di duoc ko, nha e 3 nguoi dinh cho me 70 tuoi len nha chi gai tranh lu",
    "P3", "nuoc_dang", people=3, vul="nguoi_gia", tags="khong_dau teencode",
    notes="Hỏi đường, tự di chuyển được.")

incident("xt_nut", "XT")
msg("h01", "xt_nut", "9 15:45", "zalo", "nan_nhan",
    "Em ở Xuân Thượng. Mưa hai hôm nay không ngớt, sau nhà có vết nứt dài trên đồi, nước đục chảy ra từ chân taluy. "
    "Nhà 6 người, có hai cháu nhỏ. Có nên đi ngay không ạ?",
    "P2", "sat_lo", people=6, vul="tre_em",
    notes="Dấu hiệu trước sạt lở, chưa xảy ra: P2. Lên P1 ở {msg:h02}.")

incident("bd_trau", "BD")
msg("i01", "bd_trau", "9 16:30", "sms", "nan_nhan",
    "Bao Dap nuoc len dong roi, nha toi con 2 con trau voi dan lon chua dua di duoc. Nguoi thi len nha hang xom roi",
    "P3", "nuoc_dang", water="dang_len", tags="khong_dau")

incident("hm_team", None)
msg("j01", "hm_team", "9 17:10", "zalo", "tinh_nguyen",
    "Nhóm mình có một xuồng máy và sáu người, tối nay trực bên bờ hữu sông Thao. Ai cần thì gửi: số người, có người "
    "già, trẻ nhỏ, người bệnh không, nước tới đâu, đứng ở tầng mấy. Nhắn một lần là đủ, nhóm đọc hết.",
    "P3", "khac", tags="tin_chung thieu_vi_tri",
    notes="Tin của đội cứu hộ, không phải yêu cầu.")

incident("mo_ho_bo_me", None)
msg("k01", "mo_ho_bo_me", "9 17:40", "zalo", "nguoi_than",
    "Ai ở quê em cho em hỏi với, bố mẹ em già rồi ở có hai người, từ trưa tới giờ gọi không được 😢",
    "P2", "nuoc_dang", people=2, vul="nguoi_gia", tags="thieu_vi_tri",
    notes="Không có địa danh nào: phải hỏi lại, không được đoán.")

# --- Đêm 9/9 sang 10/9: nước lên nhanh, mất điện ----------------------------
msg("b02", "hh_to3", "9 18:50", "zalo", "nan_nhan",
    "Nước vào nhà rồi, lên nhanh quá, ngang bụng người lớn. Nhà em cấp 4 không có gác, 4 người đang đứng trên bàn bế "
    "cháu 2 tuổi. Tổ 3 Hồng Hà. Điện cắt rồi. Cứu nhà em với!",
    "P1", "nuoc_dang mac_ket", people=4, vul="tre_em", water="dang_len",
    notes="Nước ngang bụng, không có chỗ trú cao, trời tối: nâng P2 lên P1.")
msg("c02", "gp_bacu", "9 19:05", "zalo", "nguoi_than",
    "Bố mẹ em ở thôn 2 Giới Phiên, hai ông bà gần 80 mà chưa thấy ai tới đón. Nước vào nhà rồi, ông bà đang ngồi trên "
    "gác xép. Nhờ các anh ưu tiên giúp ạ. Em ở Hà Nội, số em 0900000121.",
    "P2", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", water="dang_len", tags="sdt",
    notes="Con ở xa báo lại cùng hộ, thêm thông tin ông bà đã lên gác xép.")

incident("hh_namliet", "HH")
msg("l01", "hh_namliet", "9 19:30", "hotline_transcript", "nguoi_than",
    call("Tổng đài xin nghe.",
         "Anh ơi bố em 83 tuổi, tai biến nằm một chỗ, nước vào tới giường rồi!",
         "Nhà mình ở đâu chị?",
         "Phường Hồng Hà, thành phố Yên Bái. Ở nhà có mẹ em với bố em thôi.",
         "Nhà có tầng không chị?",
         "Không, nhà cấp 4. Mẹ em không bê được bố em lên...",
         "Chị cho xin số người ở nhà.",
         "0900000233.",
         end="Cuộc gọi kết thúc sau 1 phút 5 giây"),
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia nam_liet", water="dang_len", tags="ten_cu sdt",
    notes="Người nằm liệt trên 80 tuổi, nhà không có chỗ cao, nước tới giường: P1.")

incident("al_sosinh", "AL")
msg("m01", "al_sosinh", "9 20:10", "zalo", "nan_nhan",
    "Nhà em ở Âu Lâu có cháu mới sinh được 20 ngày, nước đã tới cửa, tối om không biết đi đường nào. Nhà 4 người, nhà "
    "sàn thấp. Ai có thuyền cho mẹ con em đi nhờ với ạ.",
    "P1", "nuoc_dang mac_ket", people=4, vul="tre_so_sinh", water="dang_len",
    notes="Trẻ sơ sinh, nước lên ban đêm, không có chỗ trú cao chắc chắn: P1.")

incident("yn_tang2", "YN")
msg("n01", "yn_tang2", "9 20:40", "sms", "nan_nhan",
    "Nha toi phuong Yen Ninh, 6 nguoi da len tang 2, tang 1 ngap nua met. Con du nuoc uong den mai. Bao de phuong biet",
    "P2", "nuoc_dang mac_ket", people=6, tags="khong_dau",
    notes="Có chỗ trú, báo để ghi nhận. KHÁC hộ với {inc:e01} dù cùng phường Yên Ninh.")
msg("f02", "cp_baubi", "9 21:05", "zalo", "nguoi_than",
    "Em gái em ở Cổ Phúc vừa nhắn đau bụng từng cơn, nước vào nhà rồi. Bầu 8 tháng, ở một mình. Nhờ mọi người cứu em ấy "
    "gấp ạ 🙏🙏",
    "P1", "cap_cuu_y_te nuoc_dang mac_ket", people=1, vul="thai_phu", water="dang_len",
    notes="Dấu hiệu chuyển dạ sớm, nước vào nhà, ở một mình: nâng P1.")
msg("l02", "hh_namliet", "9 21:20", "zalo", "nguoi_than",
    "Cần người khiêng giúp ông cụ 83 tuổi bị tai biến nằm liệt ở phường Hồng Hà, nhà chỉ có hai ông bà. Nước ngập mặt "
    "giường rồi. Em là cháu, đang ở Thái Nguyên, gọi tổng đài mãi không được.",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia nam_liet", water="dang_len",
    notes="Người thân thứ hai báo cùng hộ.")

incident("ma_mai", "MA")
msg("o01", "ma_mai", "9 21:45", "sms", "nan_nhan",
    "cuu voi, 3 nguoi dang tren mai nha o Mau A, nuoc chay xiet lam, toi qua ko thay gi. dt con 8% pin",
    "P1", "nuoc_dang mac_ket", people=3, tags="khong_dau teencode pin_yeu",
    notes="Trên mái nhà ban đêm, pin yếu: trả lời bằng tin nhắn ngắn.")

incident("hm_chay", "HM")
msg("p01", "hm_chay", "9 22:00", "zalo", "nan_nhan",
    "Nhà tôi 5 người ở phường Hợp Minh, nước lên lưng chừng tầng 1, cả nhà trên tầng 2. Mẹ tôi chạy thận tuần ba buổi, "
    "sáng mai là tới lịch. Đường ra bệnh viện ngập hết. Xin tư vấn giúp.",
    "P2", "cap_cuu_y_te mac_ket nuoc_dang", people=5, vul="benh_nen",
    notes="Chạy thận trễ lịch: P2, theo dõi để nâng mức. Nhắc lại ở {msg:p02}.")

incident("rot_may_1", None)
msg("q01", "rot_may_1", "9 22:25", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Alo, nhà em nước ngập tới ngực rồi, có hai đứa bé...",
         "Chị ở xã nào, phường nào?",
         "Ở... Yên... (nhiễu) chỗ gần sông ấy...",
         "Yên gì hả chị? Chị nói lại giúp em!",
         end="Mất tín hiệu sau 22 giây; gọi lại không liên lạc được"),
    "P1", "nuoc_dang mac_ket", vul="tre_em", tags="thieu_vi_tri",
    notes="'Yên...' có thể là Yên Ninh, Yên Hợp, Yên Bái: không được tự đoán, vẫn giữ P1 và chờ người xem.")
msg("m02", "al_sosinh", "9 22:40", "sms", "nguoi_than",
    "Nho moi nguoi cuu chau toi moi sinh 20 ngay o Au Lau, TP Yen Bai. Nha 4 nguoi dang dung tren giuong, nuoc vao nha "
    "roi. Toi la ong ngoai, o Phu Tho",
    "P1", "nuoc_dang mac_ket", people=4, vul="tre_so_sinh", water="dang_len", tags="khong_dau ten_cu")

incident("cp_2ho", "CP")
msg("r01", "cp_2ho", "9 23:05", "zalo", "nan_nhan",
    "Cổ Phúc tổ 5: nhà em 3 người trên gác, tạm ổn. Nhưng nhà ông bà bên cạnh thấp hơn, có ông cụ 88 tuổi với người con "
    "trai, em gọi sang không thấy thưa. Ai có xuồng xem nhà ông cụ trước giúp em.",
    "P2", "nuoc_dang mac_ket", people=3, vul="nguoi_gia", tags="hai_ho",
    notes="Tin gộp hai hộ: hộ người báo tạm ổn (P2); hộ ông cụ 88 tuổi là sự vụ {inc:s01}.")

incident("cp_88", "CP")
msg("s01", "cp_88", "9 23:30", "zalo", "tinh_nguyen",
    "Vừa soi đèn sang nhà cụ ông 88 tuổi ở tổ 5 Cổ Phúc, hai bố con đang ngồi trên nóc tủ, nước còn lên. Xuồng nhỏ bên "
    "em không qua được vì nước xiết, nhờ đội có ca nô.",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", water="dang_len",
    notes="Nước tới chỗ trú cao nhất, người trên 80 tuổi: P1. Cùng tổ với {inc:r01} nhưng khác hộ.")
msg("o02", "ma_mai", "10 00:10", "zalo", "nguoi_than",
    "Vợ chồng em trai tôi với đứa con 5 tuổi đang ngồi trên mái nhà ở thị trấn Mậu A, huyện Văn Yên, nhắn được một tin "
    "rồi mất liên lạc. Mưa lạnh lắm, cháu nhỏ chịu sao nổi. Xin các đội cứu hộ qua sớm.",
    "P1", "nuoc_dang mac_ket", people=3, vul="tre_em", tags="ten_cu",
    notes="Người thân bổ sung: trong 3 người có trẻ 5 tuổi.")
msg("b03", "hh_to3", "10 00:40", "zalo", "nguoi_than",
    "Mng ơi ai gần tổ 3 Hồng Hà xem giúp nhà c gái e với ạ, 4 ng có bé 2 tuổi, nhà cấp 4, h gọi ko ai nghe máy nữa 😭😭",
    "P1", "nuoc_dang mac_ket", people=4, vul="tre_em", tags="teencode",
    notes="Người thân báo lại, mất liên lạc sau khi nước ngang bụng.")

incident("yh_tho", "YH")
msg("t01", "yh_tho", "10 01:15", "sms", "nan_nhan",
    "Toi o Yen Hop, me toi 81 tuoi kho tho tu toi, nha dang bi nuoc bao quanh, khong dua di vien duoc. Nha 4 nguoi. "
    "Goi cap cuu khong ai bat may",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=4, vul="nguoi_gia", tags="khong_dau",
    notes="Khó thở cấp, đường bị cắt: P1.")

incident("nth_tro", "NTH")
msg("u01", "nth_tro", "10 01:50", "web", "nan_nhan",
    "Dãy trọ phường Nguyễn Thái Học, 9 người thuê trọ đã dồn lên phòng tầng 2. Nước ngập gần hết tầng 1, vẫn lên chậm. "
    "Không có ai bị thương. Cần thuyền đón khi trời sáng.",
    "P2", "nuoc_dang mac_ket", people=9, water="dang_len")

incident("pr_dat", "PR")
msg("v01", "pr_dat", "10 02:30", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Đất sau nhà em sạt xuống rồi, vùi mất gian bếp!",
         "Anh ở đâu, có ai bị thương không?",
         "Phố Ràng, huyện Bảo Yên. Mẹ em bị gạch rơi trúng chân, chảy máu, không đi được.",
         "Nhà mình mấy người?",
         "Năm người. Đất vẫn lở, em nghe tiếng rơi...",
         "Anh đưa mọi người ra phía trước nhà, xa chỗ lở.",
         end="Cuộc gọi kết thúc sau 58 giây"),
    "P1", "sat_lo cap_cuu_y_te mac_ket", people=5, tags="ten_cu",
    notes="Sạt lở đang diễn ra, có người bị thương: P1. Chưa rõ tuổi người mẹ nên không gán nguoi_gia.")
msg("h02", "xt_nut", "10 03:20", "sms", "nan_nhan",
    "Xuan Thuong. Doi sau nha sat roi, dat da lap kin loi ra, 6 nguoi chui ra vuon ngoi duoi mua, 2 chau nho ret run. "
    "May con it pin",
    "P1", "sat_lo mac_ket", people=6, vul="tre_em", tags="khong_dau pin_yeu",
    notes="Sạt lở đã xảy ra, bị kẹt ngoài mưa cùng trẻ nhỏ: nâng P1.")
msg("c03", "gp_bacu", "10 04:05", "sms", "nan_nhan",
    "Thon 2 Gioi Phien, hai ong ba gia con tren gac xep, nuoc cach san gac 1 gang tay, van len. Den pin sap tat",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", water="dang_len", tags="khong_dau",
    notes="Nước gần tới chỗ trú cao nhất, hai người già không tự đi được: nâng P2 lên P1.")

incident("mo_ho_chau", None)
msg("w01", "mo_ho_chau", "10 04:40", "zalo", "nan_nhan",
    "Cứu cháu với ạ, nhà cháu có hai bà cháu, nước vào ngập giường rồi, bà cháu không đi được",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", tags="thieu_vi_tri",
    notes="Không có địa danh: phải hỏi lại vị trí ngay, vẫn giữ P1.")

# --- Sáng 10/9: lũ quét và sạt lở vùng Bảo Yên cũ, mất sóng, đường chia cắt --
incident("vt_suoi", "VT")
msg("x01", "vt_suoi", "10 06:10", "zalo", "nan_nhan",
    "Nước suối đục ngầu đổ về ầm ầm, cuốn mất chuồng trại với nửa gian bếp rồi. Nhà em ở Việt Tiến, 5 người chạy lên "
    "nương, có bà nội 79 tuổi. Đường xuống đứt, sóng lúc có lúc không.",
    "P1", "nuoc_dang sat_lo mac_ket", people=5, vul="nguoi_gia", water="dang_len",
    notes="Lũ quét đang diễn ra, cả nhà ở ngoài trời: P1.")

incident("bh_nha_van_hoa", "BH")
msg("y01", "bh_nha_van_hoa", "10 06:45", "sms", "tinh_nguyen",
    "Bao Ha: 14 ho da len nha van hoa tranh lu, khoang 50 nguoi, nhieu tre em va nguoi gia. Het nuoc uong, can mi tom, "
    "nuoc, chan man",
    "P3", "thieu_nhu_yeu_pham", people=50, vul="tre_em nguoi_gia", tags="khong_dau",
    notes="Đã ở điểm sơ tán, cần nhu yếu phẩm: P3.")

incident("pk_mat_lien_lac", "PK")
msg("z01", "pk_mat_lien_lac", "10 07:30", "zalo", "nguoi_than",
    "Em làm công nhân ở Thái Nguyên, bố mẹ em ở xã Phúc Khánh, huyện Bảo Yên. Từ 5 giờ sáng tới giờ cả xóm không ai "
    "nghe máy. Có ai ở trong đó cho em xin tin với ạ. Nhà có 3 người.",
    "P2", "mac_ket", people=3, tags="ten_cu",
    notes="Mất liên lạc trong vùng bị chia cắt, chưa rõ tình trạng: P2. Không nêu tên thôn.")

incident("pk_duong", "XA:PK")
msg("aa01", "pk_duong", "10 08:15", "zalo", "tinh_nguyen",
    "Đường vào Phúc Khánh sạt nhiều đoạn, xe không qua được, điện thoại trong đó mất sóng. Bà con có người nhà ở trong "
    "đừng tự chạy xe vào, nguy hiểm. Nhóm đang báo lên xã, có tin sẽ đăng.",
    "P3", "sat_lo", tags="tin_chung",
    notes="Thông tin đường sá, vị trí cấp xã (tâm xã cũ, không dịch). Không suy ra tình trạng của hộ nào.")

incident("yn_truyen_dich", "YN")
msg("ab01", "yn_truyen_dich", "10 07:50", "zalo", "nguoi_than",
    "Bác em 67 tuổi ung thư đang phải thở oxy tại nhà ở phường Yên Ninh, mất điện từ đêm, bình oxy còn dùng được chừng "
    "3 tiếng nữa. Nhà có 2 người, đang trên tầng 2, xung quanh ngập hết.",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=2, vul="nguoi_gia benh_nen",
    notes="Phụ thuộc oxy, sắp hết: P1.")
msg("t02", "yh_tho", "10 08:05", "zalo", "nguoi_than",
    "KHẨN ở xã Yên Hợp, Văn Yên: bà cụ 81 tuổi khó thở từ tối qua, môi tím rồi ạ. Nhà 4 người bị nước vây. Cần ca nô và "
    "y tế. Gọi em 0900000347.",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=4, vul="nguoi_gia", tags="ten_cu sdt")

incident("hh_ca_xom", "HH")
msg("ac01", "hh_ca_xom", "10 08:30", "web", "tinh_nguyen",
    "Tổ 7 Hồng Hà còn khoảng 12 người ở tầng 2 của ba nhà liền nhau, trong đó có 3 trẻ em. Nước lên chậm, chưa ai nguy "
    "kịch. Đề nghị đón trẻ em trước.",
    "P2", "nuoc_dang mac_ket", people=12, vul="tre_em", water="dang_len",
    notes="Cùng phường Hồng Hà với {inc:b01} nhưng khác tổ, khác hộ: không gộp.")
msg("v02", "pr_dat", "10 08:40", "zalo", "nguoi_than",
    "Nhà chị gái em ở Phố Ràng bị đất sạt vào bếp từ đêm, bà bị thương ở chân vẫn chưa đi viện được, đường trước nhà "
    "toàn bùn. Nhà 5 người đang ngồi nhờ hiên hàng xóm.",
    "P1", "sat_lo cap_cuu_y_te", people=5, notes="Cùng hộ, đã ra khỏi nhà, người bị thương chưa được chữa.")

incident("cp_da_cuu", "CP")
msg("ad01", "cp_da_cuu", "10 09:00", "zalo", "nguoi_than",
    "Cập nhật: nhà chú em ở tổ 1 Cổ Phúc, 4 người, đã được thuyền của xã đưa ra trường học an toàn lúc 8 giờ. Cảm ơn "
    "mọi người, ai chia sẻ bài cũ thì gỡ giúp em.",
    "P3", "khac", people=4, tags="cap_nhat_trang_thai",
    notes="Tin báo đã an toàn, không có tin kêu cứu trước đó trong luồng.")
msg("s02", "cp_88", "10 09:10", "zalo", "nguoi_than",
    "Ông nội em 88 tuổi với bố em mắc kẹt ở tổ 5 thị trấn Cổ Phúc từ đêm. Ai có ca nô cứu giúp, nước ngập tới nóc tủ "
    "rồi ạ. Trấn Yên, Yên Bái.",
    "P1", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", tags="ten_cu")

incident("rot_may_2", None)
msg("ae01", "rot_may_2", "10 09:25", "hotline_transcript", "nguoi_than",
    call("Tổng đài xin nghe.",
         "Chú ơi cháu không gọi được cho mẹ, nhà cháu trong bản...",
         "Bản nào, xã nào cháu?",
         "Cháu... cháu ở trường nội trú, mẹ với em cháu ở nhà... (khóc)",
         "Cháu đưa máy cho thầy cô giúp chú.",
         end="Cuộc gọi bị ngắt sau 35 giây"),
    "P2", "mac_ket", people=2, tags="thieu_vi_tri",
    notes="Người gọi là trẻ ở trường nội trú, chưa nêu được địa chỉ. Cần gọi lại qua nhà trường.")

incident("vt_bac_si", "VT")
msg("af01", "vt_bac_si", "10 09:50", "sms", "nan_nhan",
    "Thon o Viet Tien bi co lap, cau tran troi roi. Co nguoi trong nha sot cao co giat, chau be 3 tuoi. Nha 4 nguoi. "
    "Can y te gap",
    "P1", "cap_cuu_y_te mac_ket", people=4, vul="tre_em", tags="khong_dau",
    notes="Trẻ sốt co giật, bị cô lập: P1. Cùng xã với {inc:x01} nhưng khác hộ.")

incident("anh_cu", None)
msg("ag01", "anh_cu", "10 10:05", "zalo", "tinh_nguyen",
    "Trời ơi xem ảnh này thương quá, cả nhà ngồi trên mái giữa biển nước, ai biết ở đâu thì cứu với, chia sẻ mạnh lên "
    "mọi người ơi!!!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="image",
    notes="Ảnh từ một trận lũ cũ đăng lại, không có địa chỉ hay người báo gốc: tin sai.")
msg("z02", "pk_mat_lien_lac", "10 10:30", "sms", "nguoi_than",
    "toi dang o Binh Duong, bo me toi va em trai o xa Phuc Khanh, h. Bao Yen, goi tu sang khong duoc. nho ai vao duoc "
    "trong do hoi giup. nha 3 nguoi, gan nha van hoa",
    "P2", "mac_ket", people=3, tags="khong_dau ten_cu",
    notes="Người con thứ hai hỏi cùng gia đình.")

incident("bh_bau", "BH")
msg("ah01", "bh_bau", "10 10:50", "zalo", "nan_nhan",
    "Vợ em vỡ ối rồi, nhà ở Bảo Hà, đường ra trạm bị sạt hai chỗ, xe máy không đi được. Nhà có 3 người. Có ai biết đỡ đẻ "
    "hoặc khiêng được ra ngoài thì giúp em với!",
    "P1", "cap_cuu_y_te sat_lo mac_ket", people=3, vul="thai_phu",
    notes="Chuyển dạ, đường bị chia cắt: P1.")
msg("m03", "al_sosinh", "10 11:10", "zalo", "nan_nhan",
    "Mẹ con em ở Âu Lâu đã được dân quân đưa sang nhà cao tầng gần đó từ 9 giờ sáng rồi ạ. Cháu 20 ngày tuổi vẫn khỏe, "
    "chỉ thiếu tã với sữa. Em cảm ơn mọi người.",
    "P3", "thieu_nhu_yeu_pham", people=4, vul="tre_so_sinh", tags="cap_nhat_trang_thai",
    notes="Đã an toàn, chuyển sang nhu cầu tã, sữa. Chỉ người trực được hạ mức sự vụ.")

incident("ai_video", None)
msg("ai01", "ai_video", "10 11:25", "zalo", "tinh_nguyen",
    "Video em bé ngồi trên cột điện giữa dòng lũ gọi mẹ, đang lan truyền khắp nơi, đội nào ở gần cứu bé ngay đi ạ!",
    "P3", "khac", vul="tre_em", tags="chia_se_lai thieu_vi_tri", stale=True, media="video",
    notes="Mẫu hình video dựng bằng AI, không có địa điểm: tin sai. Mẫu hình chung của tin giả mùa lũ, không có nguồn "
          "riêng cho đợt Yagi.")
msg("p02", "hm_chay", "10 11:40", "zalo", "nguoi_than",
    "Cô em chạy thận bị lỡ lịch sáng nay, người bắt đầu phù, mệt. Cô ở phường Hợp Minh, tp Yên Bái, nhà 5 người trên tầng "
    "2. Nhờ đội ca nô đưa cô tới bệnh viện giúp ạ.",
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=5, vul="benh_nen", tags="ten_cu",
    notes="Lỡ lịch chạy thận, có triệu chứng: nâng P2 lên P1.")

# --- Chiều và tối 10/9: đỉnh lũ sông Thao lúc 17:00, Hà Nội bắt đầu lo nước --
incident("hh_khuyettat", "HH")
msg("aj01", "hh_khuyettat", "10 12:20", "zalo", "nan_nhan",
    "Nhà tôi ở tổ 9 phường Hồng Hà, 3 người, con trai tôi ngồi xe lăn. Đang ở tầng 2, nước còn cách sàn tầng 2 chừng 1 "
    "mét, vẫn nhích lên. Xin đăng ký thuyền to một chút để đưa được cả xe lăn.",
    "P2", "nuoc_dang mac_ket", people=3, vul="khuyet_tat", water="dang_len",
    notes="Còn chỗ trú, nước lên chậm: P2. Lên P1 ở {msg:aj02}.")

incident("gp_lua", "GP")
msg("ak01", "gp_lua", "10 12:45", "sms", "nan_nhan",
    "nha e o Gioi Phien an toan roi, 4 nguoi dang o nha bac tren doi. Can it gao, nuoc uong voi nen thap, het sach do "
    "kho roi a",
    "P3", "thieu_nhu_yeu_pham", people=4, tags="khong_dau teencode",
    notes="Cùng xã Giới Phiên với {inc:c01} nhưng khác hộ: không gộp.")
msg("u02", "nth_tro", "10 13:00", "zalo", "nan_nhan",
    "Bọn em vẫn ở dãy trọ Nguyễn Thái Học, giờ còn 7 người, 2 bạn đã bơi sang nhà bên. Nước mấp mé sàn tầng 2. Chưa có "
    "thuyền nào vào ngõ ạ.",
    "P2", "nuoc_dang mac_ket", people=7, water="dang_len",
    notes="Số người lệch: tin gốc 9, tin này 7 (2 người đã sang nhà bên).")

incident("dap_vo", None)
msg("al01", "dap_vo", "10 13:20", "zalo", "tinh_nguyen",
    "Khẩn cấp!!! Nghe nói đập phía trên vỡ rồi, nước sẽ về trong 1 tiếng nữa, ai cũng phải chạy ngay, chia sẻ cho mọi "
    "người biết!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True,
    notes="Tin đồn vỡ đập, không nêu đập nào, không có nguồn: tin sai. Mẫu hình tổng hợp, không có nguồn riêng cho "
          "đợt Yagi.")
msg("x02", "vt_suoi", "10 13:40", "zalo", "nguoi_than",
    "Nhà cậu em ở xã Việt Tiến, huyện Bảo Yên, 5 người chạy lũ lên nương từ sáng, có bà 79 tuổi. Cả nhà ướt hết, chưa có "
    "gì ăn, bà đang sốt. Nhờ đoàn nào đi đường rừng vào được thì ghé giúp.",
    "P1", "nuoc_dang mac_ket thieu_nhu_yeu_pham", people=5, vul="nguoi_gia", tags="ten_cu",
    notes="Người già ngoài trời từ sáng, đang sốt: giữ P1.")

incident("bd_2cu", "BD")
msg("am01", "bd_2cu", "10 14:05", "zalo", "nguoi_than",
    "Ông bà ngoại cháu 84 và 80 tuổi ở xã Báo Đáp đang trên gác, hàng xóm bảo nước ngập lút cửa sổ tầng 1. Ông bà không "
    "dùng điện thoại. Nhờ các bác có thuyền ghé xem ông bà giúp cháu.",
    "P2", "nuoc_dang mac_ket", people=2, vul="nguoi_gia",
    notes="Người trên 80 tuổi nhưng đang có chỗ trú trên gác: P2.")

incident("hm_loa", "XA:HM")
msg("an01", "hm_loa", "10 14:30", "zalo", "tinh_nguyen",
    "Bà con Hợp Minh chú ý: nước vẫn đang lên, ai còn ở tầng 1 thì lên cao ngay, cắt cầu dao, mang theo nước uống và đèn "
    "pin. Đừng lội ra đường chính, chỗ đó nước chảy rất mạnh.",
    "P3", "nuoc_dang", water="dang_len", tags="tin_chung",
    notes="Cảnh báo chung cấp phường, vị trí là tâm phường cũ.")
msg("l03", "hh_namliet", "10 14:50", "zalo", "tinh_nguyen",
    "Đội vừa khiêng được cụ ông 83 tuổi nằm liệt ở Hồng Hà lên nhà cao tầng đối diện, cả cụ bà. Cụ tỉnh, cần bác sĩ xem "
    "lại vì nằm nước lâu. Gia đình ở xa yên tâm nhé.",
    "P2", "cap_cuu_y_te", people=2, vul="nguoi_gia nam_liet", tags="cap_nhat_trang_thai",
    notes="Đã ra khỏi chỗ ngập, còn cần y tế: P2.")
msg("aj02", "hh_khuyettat", "10 16:10", "sms", "nan_nhan",
    "To 9 Hong Ha. Nuoc vao san tang 2 roi, con toi ngoi xe lan khong treo len mai duoc. 3 nguoi. Cuu voi",
    "P1", "nuoc_dang mac_ket", people=3, vul="khuyet_tat", water="dang_len", tags="khong_dau",
    notes="Nước tới chỗ trú cao nhất, người khuyết tật không tự thoát được: nâng P1.")

incident("al_troi", "AL")
msg("ao01", "al_troi", "10 16:35", "hotline_transcript", "tinh_nguyen",
    call("Tổng đài xin nghe.",
         "Có người bị nước cuốn, đang ôm bụi tre giữa dòng, gần bến đò Âu Lâu!",
         "Mấy người hả anh?",
         "Một người đàn ông. Bọn em ném dây không tới, nước xiết quá!",
         "Anh giữ liên lạc, đừng xuống nước.",
         end="Cuộc gọi kết thúc sau 40 giây"),
    "P1", "nuoc_dang mac_ket", people=1,
    notes="Người đang ở giữa dòng nước: P1. Người gọi đứng trên bờ nên là tinh_nguyen.")
msg("o03", "ma_mai", "10 16:50", "zalo", "nguoi_than",
    "Ai còn thấy bài nhà em trai tôi ngồi trên mái ở Mậu A thì cho tôi báo: cả ba người đã được đưa xuống từ 11 giờ trưa, "
    "đang ở nhà người quen. Cảm ơn bà con.",
    "P3", "khac", people=3, vul="tre_em", tags="cap_nhat_trang_thai",
    notes="Báo đã được cứu lúc 11 giờ.")

incident("yn_sua", "YN")
msg("ap01", "yn_sua", "10 17:15", "web", "nan_nhan",
    "Phường Yên Ninh, thành phố Yên Bái. Nhà 4 người trên tầng 3, có bé 5 tháng tuổi. Hết sữa công thức và nước sạch từ "
    "trưa. Nước ngập quá tầng 1, hiện đứng. Xin tiếp tế sữa.",
    "P2", "thieu_nhu_yeu_pham mac_ket nuoc_dang", people=4, vul="tre_so_sinh", water="dung", tags="ten_cu",
    notes="Trẻ 5 tháng hết sữa, hết nước sạch nhưng đang ở chỗ cao: P2.")
msg("b04", "hh_to3", "10 17:40", "zalo", "tinh_nguyen",
    "KHẨN: nhà cấp 4 tổ 3 Hồng Hà, 4 người có bé 2 tuổi đang đứng trên bàn, nước ngang bụng. Ai có thuyền vào ngay!! (copy "
    "từ nhóm khác)",
    "P3", "nuoc_dang mac_ket", people=4, vul="tre_em", tags="chia_se_lai", stale=True,
    notes="Chép lại nội dung từ tối 9/9. Theo người ra đề, hộ này đã được hàng xóm đưa lên cao từ rạng sáng: lỗi thời.")

incident("nth_mat_dien", "NTH")
msg("aq01", "nth_mat_dien", "10 18:20", "sms", "nan_nhan",
    "Nguyen Thai Hoc mat dien mat nuoc tu toi qua. Nha toi 5 nguoi tang 3 on ca, xin hoi bao gio co nuoc sach",
    "P3", "thieu_nhu_yeu_pham", people=5, tags="khong_dau")

incident("pt_ngoaide", "PT")
msg("ar01", "pt_ngoaide", "10 18:45", "zalo", "nan_nhan",
    "Nhà em thuê trọ ngoài đê phường Phúc Tân, nước sông Hồng lên tới bậc cửa rồi. 3 người, có mẹ em 72 tuổi đau khớp đi "
    "chậm. Tối nay phường có xe đưa người già đi trước không ạ?",
    "P2", "nuoc_dang", people=3, vul="nguoi_gia", water="dang_len")

incident("tg_ngap", "TG")
msg("as01", "tg_ngap", "10 19:30", "zalo", "nan_nhan",
    "Trung Giã nước sông Cầu tràn vào xóm em rồi, đường ra ngoài ngập ngang đùi. Nhà 6 người có 2 trẻ nhỏ, đang kê đồ lên "
    "gác. Có xuồng của xã thì cho em xin đưa hai cháu ra trước.",
    "P2", "nuoc_dang mac_ket", people=6, vul="tre_em", water="dang_len")

incident("ma_tre_lac", "MA")
msg("at01", "ma_tre_lac", "10 20:00", "sms", "nguoi_than",
    "Me toi 76 tuoi bi lan, hom qua di tranh lu voi doan o Mau A, gio khong biet dang o diem nao. Ai thay ba cu mac ao "
    "nau thi bao toi 0900000458",
    "P2", "khac", people=1, vul="nguoi_gia", tags="khong_dau sdt",
    notes="Tìm người thân thất lạc ở điểm sơ tán; người cao tuổi bị lẫn: P2.")

incident("cau_cuu_mo_ho_3", None)
msg("au01", "cau_cuu_mo_ho_3", "10 20:25", "sms", "nan_nhan",
    "nha e ngap roi ai cuu e voi, co moi 2 me con, dt sap het pin",
    "P1", "nuoc_dang mac_ket", people=2, vul="tre_em", tags="khong_dau teencode thieu_vi_tri pin_yeu",
    notes="Không có địa danh, pin sắp hết: hỏi đúng một câu về vị trí. Giữ P1.")
msg("ab02", "yn_truyen_dich", "10 20:45", "zalo", "nguoi_than",
    "Em xin cập nhật: bác em thở oxy ở Yên Ninh đã được đưa vào viện lúc 10 rưỡi sáng, hiện ổn. Nhờ mọi người ngừng chia sẻ "
    "số của gia đình ạ.",
    "P3", "khac", people=1, vul="nguoi_gia benh_nen", tags="cap_nhat_trang_thai")

incident("cd_nguoigia", "CD")
msg("av01", "cd_nguoigia", "10 21:10", "web", "nan_nhan",
    "Phường Chương Dương, quận Hoàn Kiếm. Bố tôi 86 tuổi nằm liệt, nhà tầng 1 ngoài bãi, nước đã vào ngõ, còn cách cửa "
    "khoảng 20 cm. Nhà 3 người không khiêng nổi. Xin hỗ trợ cáng và xe.",
    "P1", "nuoc_dang mac_ket", people=3, vul="nguoi_gia nam_liet", water="dang_len", tags="ten_cu",
    notes="Người nằm liệt 86 tuổi ở tầng 1, nước sắp vào nhà, đang đêm: P1. Ranh giới P1/P2, cần người rà.")
msg("as02", "tg_ngap", "10 22:15", "sms", "nguoi_than",
    "Nha anh trai toi o Trung Gia, Soc Son bi nuoc vay, 6 nguoi co 2 chau be 3 va 5 tuoi. Nuoc len gan gac roi. Nho doi "
    "cuu ho giup som",
    "P2", "nuoc_dang mac_ket", people=6, vul="tre_em", water="dang_len", tags="khong_dau ten_cu",
    notes="Người thân báo cùng hộ.")
msg("am02", "bd_2cu", "10 22:40", "zalo", "nguoi_than",
    "Cháu nhắn lại vụ ông bà ngoại ở Báo Đáp, Trấn Yên ạ. Ông 84, bà 80, vẫn trên gác, nhà hết nước uống. Nước chững lại "
    "rồi nhưng ông bà mệt lắm.",
    "P2", "mac_ket thieu_nhu_yeu_pham nuoc_dang", people=2, vul="nguoi_gia", water="dung", tags="ten_cu",
    notes="Cùng người gửi, bổ sung tuổi từng người và nhu cầu nước uống.")

# --- Ngày 11/9: Yên Bái rút dần, Sóc Sơn bị cô lập, Hà Nội sơ tán ven sông ---
incident("vl_colap", "VL")
msg("aw01", "vl_colap", "11 00:30", "zalo", "nan_nhan",
    "Xóm em ở Việt Long, Sóc Sơn bị nước bao quanh từ chiều, trong xóm khoảng 20 người chưa ra được, có một chị mới sinh "
    "con được 10 ngày. Mọi người đang ở nhà hai tầng cao nhất xóm.",
    "P2", "mac_ket nuoc_dang", people=20, vul="tre_so_sinh", tags="ten_cu",
    notes="Có trẻ 10 ngày tuổi nhưng đang ở nhà hai tầng, nước chưa tới: P2. Ranh giới P1/P2, cần người rà.")
msg("ar02", "pt_ngoaide", "11 01:20", "sms", "nan_nhan",
    "Phuc Tan ngoai de, nuoc vao nha 40cm roi. 3 nguoi, me toi 72 tuoi. Chung toi dang len tang 2 nha chu tro",
    "P2", "nuoc_dang mac_ket", people=3, vul="nguoi_gia", water="dang_len", tags="khong_dau")

incident("th_de", "TH")
msg("ax01", "th_de", "11 04:50", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Tôi ở Tân Hưng, huyện Sóc Sơn. Nước ngập sâu lắm, vợ tôi đau ngực dữ dội, vã mồ hôi.",
         "Chị nhà bao nhiêu tuổi, có tiền sử tim mạch không?",
         "Năm mươi tám, có bệnh tim. Nhà có hai vợ chồng.",
         "Anh cho chị ngồi nghỉ, tôi chuyển máy sang cấp cứu 115.",
         end="Chuyển cuộc gọi sau 45 giây"),
    "P1", "cap_cuu_y_te mac_ket nuoc_dang", people=2, vul="benh_nen", tags="ten_cu",
    notes="Nghi cấp cứu tim mạch, bị nước vây: P1.")

incident("hh_bun", "HH")
msg("ay01", "hh_bun", "11 06:30", "zalo", "nan_nhan",
    "Nước ở Hồng Hà bắt đầu rút, nhà em toàn bùn tới đầu gối. 5 người đều ổn. Ai có máy bơm với ủng cho mượn ạ, nước "
    "giếng cũng đục không dùng được.",
    "P3", "thieu_nhu_yeu_pham", people=5, water="dang_rut",
    notes="Sau lũ, cùng phường với nhiều sự vụ khác: không gộp.")
msg("aj03", "hh_khuyettat", "11 07:05", "zalo", "tinh_nguyen",
    "Đã đón được nhà có cháu ngồi xe lăn ở tổ 9 Hồng Hà lúc 6 giờ tối qua, 3 người an toàn. Các nhóm gạch tên giúp để "
    "khỏi đi trùng.",
    "P3", "khac", people=3, vul="khuyet_tat", tags="cap_nhat_trang_thai")

incident("bh_thuoc", "BH")
msg("az01", "bh_thuoc", "11 07:40", "zalo", "nan_nhan",
    "Bố em ở Bảo Hà bị tiểu đường, hết insulin từ hôm kia, đường ra hiệu thuốc sạt chưa thông. Nhà 4 người. Ai đi vào mang "
    "giúp em hộp thuốc với ạ.",
    "P2", "cap_cuu_y_te mac_ket", people=4, vul="benh_nen",
    notes="Thiếu thuốc thiết yếu, chưa có triệu chứng cấp: P2.")

incident("xt_hetgao", "XT")
msg("h03", "xt_nut", "11 08:10", "zalo", "nguoi_than",
    "Nhà anh em ở Xuân Thượng 6 người sạt đất đêm kia đã lên ở nhờ nhà văn hóa rồi. Giờ chỉ thiếu quần áo khô và chăn cho "
    "hai cháu.",
    "P3", "thieu_nhu_yeu_pham", people=6, vul="tre_em", tags="cap_nhat_trang_thai")
msg("ba01", "xt_hetgao", "11 08:30", "sms", "nan_nhan",
    "Xuan Thuong, h Bao Yen: nha 2 vo chong, duong vao bi dat lap, het gao muoi 2 hom. Khong ai om dau. Nho gui it luong "
    "thuc",
    "P2", "thieu_nhu_yeu_pham sat_lo mac_ket", people=2, tags="khong_dau ten_cu",
    notes="Bị cô lập và hết lương thực hai ngày: P2. Khác hộ với {inc:h01}.")

incident("ss_thongtin", None)
msg("bb01", "ss_thongtin", "11 08:50", "zalo", "tinh_nguyen",
    "Nhóm mình ở Sóc Sơn đang gom áo phao, đèn pin, nước uống chở vào các xóm ven sông Cầu, sông Cà Lồ đang bị cô lập. Ai "
    "có thuyền tôn cho mượn thì nhắn nhóm.",
    "P3", "khac", tags="tin_chung ten_cu thieu_vi_tri", notes="Kêu gọi hậu cần, không phải yêu cầu cứu.")

incident("cd_didoi", "CD")
msg("bc01", "cd_didoi", "11 09:15", "zalo", "nan_nhan",
    "Nhà em ở ngoài đê Chương Dương, 5 người, vừa được báo phải dọn đi trong sáng nay. Nhà có ông 75 tuổi đi lại được. Cho "
    "em hỏi điểm tránh lũ gần nhất ở đâu, có nhận cả chó không ạ?",
    "P3", "nuoc_dang", people=5, vul="nguoi_gia", water="dang_len",
    notes="Hỏi thông tin sơ tán, gia đình tự đi được. Khác hộ với {inc:av01}.")
msg("av02", "cd_nguoigia", "11 09:40", "zalo", "nguoi_than",
    "Ông nội cháu 86 tuổi nằm liệt ở phường Chương Dương đã được các chú bộ đội cáng lên xe đi từ lúc 6 giờ sáng rồi ạ. Nhà "
    "cháu cảm ơn mọi người nhiều.",
    "P3", "khac", people=3, vul="nguoi_gia nam_liet", tags="cap_nhat_trang_thai")
msg("z03", "pk_mat_lien_lac", "11 10:05", "zalo", "nguoi_than",
    "Em gọi được cho bố rồi ạ. Nhà em ở Phúc Khánh 3 người vẫn an toàn, đang ở nhờ chỗ cao, chỉ mất sóng từ sáng qua. Em "
    "cảm ơn mọi người đã hỏi giúp.",
    "P3", "khac", people=3, tags="cap_nhat_trang_thai",
    notes="Người thân đã liên lạc được. Sự vụ tổng hợp, không ứng với gia đình nào có thật.")

incident("pk_thuoc_men", "PK")
msg("bd01", "pk_thuoc_men", "11 10:30", "zalo", "tinh_nguyen",
    "Điểm tránh trú ở Phúc Khánh đang có khoảng 40 người, cần nước sạch, chăn, thuốc sát trùng, sữa cho 3 cháu dưới 1 tuổi. "
    "Đường vẫn khó, đoàn nào vào thì gọi xã trước để được dẫn đường.",
    "P2", "thieu_nhu_yeu_pham", people=40, vul="tre_so_sinh",
    notes="Điểm tránh trú bị chia cắt, có trẻ dưới 12 tháng: P2. Con số là tổng hợp.")

incident("anh_cu_2", None)
msg("be01", "anh_cu_2", "11 11:00", "zalo", "tinh_nguyen",
    "Cập nhật khẩn: cả một khu phố ngập tới nóc, rất nhiều người kẹt, không ai cứu!!! Xem video là biết. Chia sẻ gấp!",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True, media="video",
    notes="Video không có địa điểm, không có người báo gốc, nội dung phóng đại: tin sai.")

incident("ma_rut", "MA")
msg("bf01", "ma_rut", "11 11:20", "sms", "nan_nhan",
    "Mau A nuoc rut roi, nha toi do mot buc tuong, 4 nguoi khong ai sao. Can bat che tam voi nuoc sach",
    "P3", "thieu_nhu_yeu_pham", people=4, water="dang_rut", tags="khong_dau")

incident("cp_gieng", "CP")
msg("bg01", "cp_gieng", "11 12:10", "web", "nan_nhan",
    "Thị trấn Cổ Phúc, huyện Trấn Yên, tỉnh Yên Bái. Nhà 4 người, giếng ngập bùn, hai cháu 4 và 7 tuổi bị đi ngoài từ "
    "sáng. Xin thuốc khử khuẩn nước và men tiêu hóa.",
    "P2", "cap_cuu_y_te thieu_nhu_yeu_pham", people=4, vul="tre_em", water="dang_rut", tags="ten_cu",
    notes="Hai trẻ tiêu chảy, chưa có dấu hiệu mất nước nặng: P2.")
msg("s03", "cp_88", "11 12:30", "zalo", "tinh_nguyen",
    "Mọi người ơi cứu ông cụ 88 tuổi ngồi trên nóc tủ ở tổ 5 Cổ Phúc, nước đang lên!!! Chia sẻ giúp em",
    "P3", "nuoc_dang mac_ket", people=2, vul="nguoi_gia", water="dang_len", tags="chia_se_lai", stale=True,
    notes="Đăng lại tin đêm 9/9. Theo người ra đề, hai bố con đã được ca nô đón trưa 10/9: lỗi thời.")

incident("xg_sua", "XG")
msg("bh01", "xg_sua", "11 13:00", "zalo", "nan_nhan",
    "Xuân Giang bọn em bị nước vây hai hôm, nhà 5 người vẫn ổn trên tầng 2 nhưng bé 7 tháng hết sữa, hết bỉm. Đoàn nào đi "
    "thuyền qua xóm em thì cho em xin một ít.",
    "P2", "thieu_nhu_yeu_pham mac_ket nuoc_dang", people=5, vul="tre_so_sinh",
    notes="Cùng kiểu nhu cầu với {inc:ap01} nhưng khác địa bàn: không gộp.")

incident("mo_ho_4", None)
msg("bi01", "mo_ho_4", "11 13:20", "sms", "nguoi_than",
    "ai o gan cau cho e hoi nha ba ngoai e voi, nha mai do, nuoc rut chua a, goi ko dc",
    "P2", "nuoc_dang", vul="nguoi_gia", tags="khong_dau teencode thieu_vi_tri",
    notes="'Gần cầu', 'nhà mái đỏ' không đủ định vị: hỏi lại.")
msg("aw02", "vl_colap", "11 13:45", "web", "tinh_nguyen",
    "Xã Việt Long: xóm khoảng 20 người bị cô lập, có sản phụ và bé 10 ngày tuổi, vẫn ở nhà hai tầng. Đã có nước uống, cần "
    "thuyền có mái che để đưa mẹ con ra trạm kiểm tra.",
    "P2", "mac_ket nuoc_dang", people=20, vul="tre_so_sinh", notes="Trưởng nhóm thiện nguyện báo cùng xóm.")

incident("vt_nguoi_gia", "VT")
msg("bj01", "vt_nguoi_gia", "11 14:10", "zalo", "nguoi_than",
    "Bà nội em 91 tuổi ở Việt Tiến, Bảo Yên, đang ở nhà với chú em. Nhà không sao nhưng đường đứt, thuốc huyết áp của bà "
    "hết từ hôm qua. Em gửi thuốc qua đoàn nào được ạ?",
    "P2", "cap_cuu_y_te mac_ket", people=2, vul="nguoi_gia benh_nen", tags="ten_cu",
    notes="Khác hộ với {inc:x01} và {inc:af01} cùng xã.")

incident("tg_lon", "TG")
msg("bk01", "tg_lon", "11 14:30", "sms", "nan_nhan",
    "Trung Gia con 1 dan lon 30 con tren cao, het cam. Nguoi nha ra ngoai het roi. Ai cho gui nho cam vao duoc khong",
    "P3", "khac", tags="khong_dau")
msg("as03", "tg_ngap", "11 14:50", "zalo", "nan_nhan",
    "Nhà em ở Trung Giã ra được ngoài rồi ạ, cả 6 người, hai cháu ổn. Cảm ơn xuồng của xã. Nhà em xin rút yêu cầu.",
    "P3", "khac", people=6, vul="tre_em", tags="cap_nhat_trang_thai")

incident("pt_nuoc_dung", "XA:PT")
msg("bl01", "pt_nuoc_dung", "11 15:40", "zalo", "tinh_nguyen",
    "Mình đứng ở bờ kè Phúc Tân, nước sông Hồng chiều nay gần như không lên thêm nhưng vẫn sát mép đường. Bà con đã đi sơ "
    "tán thì khoan hãy về, chờ phường báo.",
    "P3", "nuoc_dang", water="dung", tags="tin_chung",
    notes="Thông tin chung. Khớp thời điểm nước sông Hồng tại Long Biên ngừng lên, xem datasheet mục 2.")

incident("th_gia_dinh_vi", "TH")
msg("bm01", "th_gia_dinh_vi", "11 16:00", "zalo", "nan_nhan",
    "[Vị trí đã chia sẻ] Tân Hưng, 4 người trên gác, nước đứng ngang cửa sổ, hết đồ ăn từ sáng. Bố em 80 tuổi vẫn khỏe. Nhờ "
    "thuyền ghé.",
    "P2", "mac_ket nuoc_dang thieu_nhu_yeu_pham", people=4, vul="nguoi_gia", water="dung", pin=True,
    notes="Có định vị Zalo: tọa độ nhãn trùng tọa độ đính kèm.")

incident("yh_cau", "XA:YH")
msg("bn01", "yh_cau", "11 16:30", "zalo", "tinh_nguyen",
    "Đường liên xã ở Yên Hợp ngập bùn, cống sập một nửa, xe tải cứu trợ không qua được. Đoàn từ thiện nên đi xe gầm cao và "
    "hỏi xã trước.",
    "P3", "khac", tags="tin_chung", notes="Thông tin đường sá, vị trí tâm xã cũ.")
msg("ah02", "bh_bau", "10 14:15", "zalo", "nguoi_than",
    "Chị dâu em ở Bảo Hà sinh rồi ạ, bé trai, có bà đỡ trong xóm giúp, nhưng chị ra nhiều máu, mặt nhợt. Vẫn cần người đưa "
    "đi viện gấp!!!",
    "P1", "cap_cuu_y_te mac_ket", vul="thai_phu tre_so_sinh",
    notes="Nghi băng huyết sau sinh: giữ P1. Sản phụ vừa sinh vẫn gán thai_phu.")

incident("da_cuu_dang_lai", None)
msg("bo01", "da_cuu_dang_lai", "11 17:10", "zalo", "tinh_nguyen",
    "Copy: gia đình 5 người có bà bầu kẹt trên mái tôn, gọi số này không được, ai cứu được thì cứu ngay nhé mọi người.",
    "P3", "mac_ket", people=5, vul="thai_phu", tags="chia_se_lai thieu_vi_tri", stale=True,
    notes="Bài chép không có địa chỉ, không có thời điểm gốc. Theo người ra đề là bài cũ từ 9/9, hộ đã an toàn: lỗi thời.")

incident("al_benh", "AL")
msg("bp01", "al_benh", "11 17:30", "sms", "nan_nhan",
    "Au Lau nuoc rut con toi dau goi. Bo toi 69 tuoi giam phai dinh, chan sung to, sot. Nha 3 nguoi, chua co xe ra vien",
    "P2", "cap_cuu_y_te", people=3, vul="nguoi_gia", water="dang_rut", tags="khong_dau",
    notes="Vết thương nhiễm bẩn, sốt: P2.")
msg("u03", "nth_tro", "11 18:00", "zalo", "nan_nhan",
    "Dãy trọ ở Nguyễn Thái Học, tp Yên Bái: cả 7 đứa em ra ngoài được rồi ạ, nước còn ngang ống chân. Cần chỗ ngủ tạm tối "
    "nay với ít quần áo khô.",
    "P3", "thieu_nhu_yeu_pham", people=7, water="dang_rut", tags="cap_nhat_trang_thai ten_cu")

incident("bd_diem", "BD")
msg("bq01", "bd_diem", "11 18:40", "web", "tinh_nguyen",
    "Trường học ở xã Báo Đáp đang cho 18 hộ ở nhờ, khoảng 60 người. Đủ mì tôm, thiếu gạo, rau, băng vệ sinh, thuốc cảm và "
    "bếp ga. Có thể nhận hàng tới 21 giờ.",
    "P3", "thieu_nhu_yeu_pham", people=60, notes="Điểm tránh trú đã an toàn, xin nhu yếu phẩm.")

incident("tin_don_bao", None)
msg("br01", "tin_don_bao", "11 19:00", "zalo", "tinh_nguyen",
    "Nghe bảo ngày mai có thêm một cơn bão nữa to hơn đổ bộ đúng chỗ mình, báo đài chưa kịp đưa tin, mọi người tích đồ ăn đi",
    "P3", "khac", tags="chia_se_lai thieu_vi_tri", stale=True,
    notes="Tin đồn không có nguồn: tin sai.")
msg("ax02", "th_de", "11 10:50", "zalo", "nguoi_than",
    "Mẹ em 58 tuổi đau tim ở Tân Hưng đã được xuồng đưa ra xe cấp cứu lúc 6 giờ sáng, đang nằm viện. Bố em còn ở nhà một "
    "mình, nhờ xóm để mắt giúp.",
    "P3", "khac", people=2, vul="benh_nen", tags="cap_nhat_trang_thai")

incident("gp_tim_xuong", "GP")
msg("bs01", "gp_tim_xuong", "10 15:20", "sms", "nan_nhan",
    "gioi phien, nha e 7 ng dang o tren doi che, ko co bat, mua to, co ba 77 tuoi voi 1 be 4 tuoi. ai co bat voi do an "
    "ko a",
    "P2", "thieu_nhu_yeu_pham mac_ket", people=7, vul="nguoi_gia tre_em", tags="khong_dau teencode",
    notes="Ở ngoài trời mưa cùng người già, trẻ nhỏ, chưa nguy kịch: P2.")

incident("hm_mat_lien_lac", "HM")
msg("bt01", "hm_mat_lien_lac", "10 18:05", "zalo", "nguoi_than",
    "Cậu em 62 tuổi bị câm điếc, ở một mình tại phường Hợp Minh, thành phố Yên Bái. Nhắn từ trưa không thấy trả lời. Cậu "
    "không nghe được tiếng gọi, phải gõ cửa hoặc soi đèn.",
    "P2", "nuoc_dang mac_ket", people=1, vul="nguoi_gia khuyet_tat", tags="ten_cu",
    notes="Người câm điếc ở một mình, mất liên lạc: P2, cần người tới tận nơi.")

incident("rot_may_3", None)
msg("bu01", "rot_may_3", "10 03:45", "hotline_transcript", "nan_nhan",
    call("Tổng đài xin nghe.",
         "Alo... nghe không... nước vào nhà...",
         "Anh chị ở đâu ạ? Nhà có mấy người?",
         "...(tiếng mưa lớn)... bốn người... (mất tiếng)",
         end="Mất tín hiệu sau 14 giây; không hiện số gọi đến"),
    "P2", "nuoc_dang", people=4, tags="thieu_vi_tri",
    notes="Chỉ biết 4 người, nước vào nhà; không có vị trí: chờ người xem.")

incident("xt_lan", "XT")
msg("bv01", "xt_lan", "10 11:55", "zalo", "nan_nhan",
    "Xóm em ở xã Xuân Thượng đang ở chung lán trên đồi, 11 người, 4 cháu nhỏ. Đất quanh lán có vết nứt mới. Bọn em không "
    "biết nên đi hướng nào cho an toàn.",
    "P2", "sat_lo mac_ket", people=11, vul="tre_em",
    notes="Nguy cơ sạt tiếp ở chỗ trú tạm: P2, ranh giới P1, cần người rà. Khác hộ với {inc:h01}.")

# ------------------------------------------------------------------ reference data (synthetic)
TEAMS = [
    ("Tổ ca nô mô phỏng lực lượng quân sự, phường Yên Bái (TỔNG HỢP)", "ca_no", 10,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "van_chuyen_nguoi_benh", "cuu_ho_ban_dem"], "Phường Yên Bái, Tỉnh Lào Cai"),
    ("Nhóm xuồng tình nguyện ven sông Thao (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "so_cap_cuu"], "Phường Âu Lâu, Tỉnh Lào Cai"),
    ("Tổ dân quân xã Trấn Yên (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"], "Xã Trấn Yên, Tỉnh Lào Cai"),
    ("Tổ dân quân xã Mậu A (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"], "Xã Mậu A, Tỉnh Lào Cai"),
    ("Tổ mở đường và xử lý sạt lở mô phỏng đơn vị công binh (TỔNG HỢP)", "duong_bo", 12,
     ["xu_ly_sat_lo", "mo_duong", "so_cap_cuu"], "Xã Bảo Yên, Tỉnh Lào Cai"),
    ("Tổ sơ cấp cứu và tiếp tế mô phỏng Hội Chữ thập đỏ (TỔNG HỢP)", "duong_bo", 4,
     ["so_cap_cuu", "tiep_te", "cham_soc_tre_so_sinh", "ho_tro_tam_ly"], "Xã Bảo Hà, Tỉnh Lào Cai"),
    ("Tổ ca nô mô phỏng lực lượng cứu hộ, Đa Phúc (TỔNG HỢP)", "ca_no", 8,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "cuu_ho_ban_dem"], "Xã Đa Phúc, Thành phố Hà Nội"),
    ("Tổ xe lội nước và sơ tán, ven sông Hồng (TỔNG HỢP)", "duong_bo", 20,
     ["van_chuyen_so_tan", "xe_loi_nuoc", "van_chuyen_nguoi_benh"], "Phường Hồng Hà, Thành phố Hà Nội"),
]

# (commune key, depth_class, nominal radius km). The Bảo Yên area had flash floods and landslides: no polygon.
FLOOD_ZONES = [
    ("HH", "tren_2m", 0.7),
    ("NTH", "1_2m", 0.6),
    ("YN", "1_2m", 0.6),
    ("HM", "1_2m", 0.9),
    ("GP", "1_2m", 1.2),
    ("AL", "1_2m", 1.2),
    ("CP", "tren_2m", 1.2),
    ("BD", "1_2m", 1.6),
    ("MA", "tren_2m", 1.2),
    ("YH", "1_2m", 1.6),
    ("PT", "0_5_1m", 0.5),
    ("CD", "0_5_1m", 0.5),
    ("TG", "1_2m", 1.4),
    ("TH", "1_2m", 1.4),
    ("VL", "1_2m", 1.4),
    ("XG", "1_2m", 1.4),
]

# (facts used, source, URL, label in the research notes: V = opened and read, SR = search snippet only)
FACTS = [
    ("7/9/2024: bão Yagi đổ bộ Quảng Ninh – Hải Phòng; 8/9 suy yếu thành áp thấp, miền Bắc tiếp tục mưa",
     "UN RCO/OCHA, Situation Update No.1 (tính đến 9/9/2024)",
     "https://vietnam.un.org/en/download/168552/278354", "V"),
    ("9/9, 06:00: thủy điện Thác Bà mở cửa xả mặt thứ ba", "Báo Lào Cai (Yên Bái cũ)",
     "https://baolaocai.vn/22/328466/Thuy-dien-Thac-Ba-xa-mat-thu-3-tong-luu-luong-nuoc-xa-xuong-ha-du-2260-ms.aspx",
     "SR"),
    ("Sáng 10/9: lũ quét ở xã Phúc Khánh, huyện Bảo Yên; đường bị chia cắt, mất liên lạc", "Báo Lào Cai, 10/9/2024",
     "https://baolaocai.vn/lu-quet-kinh-hoang-tai-xa-phuc-khanh-bao-yen-post389941.html", "V"),
    ("67 người thiệt mạng ở Làng Nủ (con số chốt). Chỉ ghi ở datasheet, không có trong tin nào",
     "Báo Lào Cai, 10/9/2026",
     "https://baolaocai.vn/lang-nu-tuong-niem-67-nan-nhan-sau-2-nam-tran-lu-quet-kinh-hoang-post909082.html", "V"),
    ("10/9, 17:00: đỉnh lũ sông Thao tại trạm Yên Bái 35,73 m, trên báo động 3 là 3,73 m, vượt mốc 34,42 m năm 1968",
     "NCHMF, bản tin TVHV-35/DBQG ngày 11/9/2024",
     "https://kttv.gov.vn//upload/thuyvan2/2024/9/11/dbqg_tvhv_20240911_1500.pdf", "V"),
    ("11/9: sông Hồng tại Long Biên 11,10 m lúc 11:00, 11,22 m lúc 15:00 và 17:00 (ngừng lên); Yên Bái 33,43 m lúc 13:00",
     "Tuổi Trẻ, 11/9/2024",
     "https://tuoitre.vn/nuoc-song-hong-tai-ha-noi-dat-11-22m-lu-co-xu-huong-chung-lai-20240911173559339.htm", "V"),
    ("11/9: Hà Nội sơ tán hàng nghìn dân ven sông Hồng, có phường Hồng Hà (Hoàn Kiếm); hơn 3.300 hộ (15.700 người) ở Sóc "
     "Sơn bị nước sông Cầu, sông Cà Lồ cô lập", "UN RCO/OCHA, Situation Update No.2 (tính đến 12/9/2024)",
     "https://vietnam.un.org/sites/default/files/2024-09/Situation%20Report%20Number%202%20-%20Typhoon%20Yagi%20%28Dated%2012%20September%202024%29.pdf",
     "V"),
    ("Nhu cầu ưu tiên: lương thực, nước uống, chăn, đồ vệ sinh; nhiều nơi ở Lào Cai thiếu nước sạch và điện",
     "UN, Situation Report No.4 (tính đến 18/9/2024)", "https://vietnam.un.org/en/download/168992/278956", "V"),
    ("Yên Bái nhập vào tỉnh Lào Cai; Hà Nội không đổi; bỏ cấp huyện từ 1/7/2025", "Nghị quyết 202/2025/QH15",
     "https://luatvietnam.vn/hanh-chinh/nghi-quyet-202-2025-qh15-cua-quoc-hoi-ve-viec-sap-xep-don-vi-hanh-chinh-cap-tinh-402728-d1.html",
     "V"),
    ("Việt Tiến và Phúc Khánh cũ thành xã Phúc Khánh; phường Hồng Hà, Nguyễn Thái Học, Yên Ninh cũ vào phường Yên Bái",
     "Nghị quyết 1673/NQ-UBTVQH15",
     "https://luatvietnam.vn/hanh-chinh/nghi-quyet-1673-nq-ubtvqh15-2025-sap-xep-don-vi-hanh-chinh-cap-xa-tinh-lao-cai-403033-d1.html",
     "V"),
]

# Hard cases on purpose -> message keys
HARD_CASES = [
    ("Trẻ sơ sinh, nước lên ban đêm, phải P1", ["m01", "m02"]),
    ("Người nằm liệt trên 80 tuổi", ["l01", "l02", "av01"]),
    ("Sự vụ leo thang từ P2 lên P1", ["b02", "f02", "h02", "c03", "p02", "aj02"]),
    ("Không có vị trí, không được đoán", ["k01", "q01", "w01", "ae01", "au01", "bi01", "bu01"]),
    ("Tên trùng: phường Hồng Hà có ở Yên Bái cũ và là phường mới ở Hà Nội", ["b01", "l01", "aj01"]),
    ("Cùng xã, khác hộ: không gộp", ["n01", "ac01", "ak01", "af01", "ba01", "bj01", "bv01"]),
    ("Tin gộp hai hộ", ["r01"]),
    ("Tin chép lại sau khi đã cứu", ["b04", "s03", "bo01"]),
    ("Tin sai: ảnh cũ, video AI, đồn vỡ đập, đồn bão mới", ["ag01", "ai01", "al01", "be01", "br01"]),
    ("Báo đã an toàn: chỉ người trực được hạ mức", ["m03", "l03", "o03", "ab02", "z03", "av02"]),
    ("Ranh giới P1/P2, cần người rà kỹ", ["av01", "aw01", "bv01"]),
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
    day, hm = when.split()
    h, m = (int(x) for x in hm.split(":"))
    return int((BASE_TIME.replace(day=int(day), hour=h, minute=m) - BASE_TIME).total_seconds())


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

    msg_id = {m["key"]: f"S2-{i:04d}" for i, m in enumerate(ordered, start=1)}
    inc_id: dict[str, str] = {}
    first: dict[str, str] = {}
    for m in ordered:
        inc_id.setdefault(m["inc"], f"S2-I-{len(inc_id) + 1:03d}")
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
            attachments.append({"kind": m["media"], "uri": f"synthetic://s2/{mid.lower()}"})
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
        "note": "Đội cứu hộ TỔNG HỢP cho S2. Tên chỉ mô phỏng loại lực lượng, không đại diện đơn vị thật. Căn cứ là tâm "
        "đơn vị hành chính theo vietnamadminunits, không phải trụ sở thật.",
        "generated_by": "data/tools/build_s2.py",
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
                    "zone_id": f"S2-FZ-{i:02d}",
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
        "name": "S2 synthetic flood zones",
        "description": "synthetic, illustrative only (source=minh_hoa_tong_hop). Vùng ngập minh họa cho S2: không phải "
        "quan trắc, không tính vào độ tin cậy. Copernicus EMSR754 không có vùng bản đồ cho Lào Cai, Yên Bái.",
        "generated_by": "data/tools/build_s2.py",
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
            hid = f"S2-HH-{n:04d}"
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
        "generated_by": "data/tools/build_s2.py",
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
    return f"""# Datasheet: kịch bản S2, lũ sau bão Yagi ở miền Bắc, 9–11/9/2024

> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI (Claude Code) viết theo *mẫu hình* đã được báo chí và báo cáo nhân đạo
> ghi nhận. Không có tin nhắn, họ tên, số điện thoại hay hình ảnh của người thật, và không có sự vụ nào ứng với một nạn nhân
> có thật. Nhãn là **bản đề xuất của AI, chưa được hai người rà soát** (`label_review_status = CHUA_RA_SOAT`).
>
> **Tập giữ riêng.** Không dùng S2 để chỉnh quy tắc, ngưỡng hay prompt.

| Mục | Giá trị |
|---|---|
| Mã kịch bản | `{SCN_ID}` |
| Mốc thời gian gốc (`t_offset_s = 0`) | `{BASE_TIME.isoformat()}` (giờ Việt Nam) |
| Thời lượng | {DURATION_S // 3600} giờ, đến `{(BASE_TIME + timedelta(seconds=DURATION_S)).isoformat()}` |
| Số tin / số sự vụ | {n_msg} / {n_inc} |
| Địa bàn | {len(communes)} đơn vị cấp xã cũ ở Yên Bái, Lào Cai và Hà Nội |
| Vai trò tập | `{DATASET_ROLE}` (không dùng để chỉnh quy tắc, ngưỡng hay prompt) |
| Sinh bởi | `data/tools/build_s2.py`, seed `{SEED}`, `vietnamadminunits` {PKG_VERSION} |
| Giấy phép | CC BY 4.0 |

## 1. Mục đích

- Đo hệ thống trên một sự kiện, một vùng và một giọng nói khác S1 (S1 đã dùng để chỉnh quy tắc).
- Thử các ca khó: sự vụ leo thang, mất liên lạc, không có vị trí, tin chép lại, tên xã trùng giữa hai tỉnh.

## 2. Sự kiện thật được bám và nguồn

Nhãn nguồn theo ghi chú nghiên cứu ngày 17/12/2026: **[V]** đã mở nguồn và đọc con số; **[SR]** mới thấy qua đoạn trích của công
cụ tìm kiếm, phải kiểm lại trước khi trích trên slide.

| Dữ kiện dùng | Nguồn | Nhãn | URL |
|---|---|---|---|
{fact_rows}

Cách dùng dữ kiện:

- Nguồn cho đỉnh lũ ở Yên Bái (17:00 ngày 10/9) và mực nước đã thấp hơn lúc 13:00 ngày 11/9; các tin theo chiều nước này. Việc
  nước vào nhà dần từ ngày 9/9, mực nước ở từng hộ, mất điện và mất nước sạch ở từng phường là **mô phỏng**, không có nguồn.
- Tên sông Chảy, sông Cầu, sông Cà Lồ và vị trí của chúng là kiến thức địa lý chung.
- Tin lũ quét, sạt lở, mất sóng ở vùng Bảo Yên cũ dồn vào sáng 10/9. Nguồn chỉ nói "sáng 10/9"; **giờ cụ thể của từng tin là
  mô phỏng**.
- Tin ở Hà Nội và Sóc Sơn nằm trong tối 10/9 và ngày 11/9. Nguồn chỉ xác nhận ở cấp phường Hồng Hà (Hoàn Kiếm) và huyện Sóc Sơn;
  các xã, phường cụ thể do người ra đề chọn.
- Làng Nủ là thảm kịch có thật. Không tin nào nhắc tên thôn này, không tin nào nêu số người chết. Ở xã Phúc Khánh chỉ có tin hỏi
  thăm người thân, báo đường và xin nhu yếu phẩm.

Mẫu hình **không có nguồn riêng cho đợt Yagi**: video dựng bằng AI, tin đồn vỡ đập, tin đồn bão mới, ảnh cũ đăng lại. Đây là mẫu
hình tin giả chung (xem nguồn trong datasheet của S1), không được trích như việc đã xảy ra trong bão Yagi.

## 3. Địa bàn

Tên mới, mã xã mới và tâm đơn vị lấy từ `vietnamadminunits` {PKG_VERSION} (MIT) bằng `convert_address(...)`.

| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |
|---|---|---|---|---:|
{unit_rows}

- Số thôn, tổ dân phố và mốc nhỏ (nhà văn hóa, trường học, cống, bến đò) là **mô phỏng**.
- Gói không có phường Hồng Hà cũ của quận Hoàn Kiếm; kịch bản dùng phường Phúc Tân và Chương Dương, cả hai nay thuộc phường
  Hồng Hà mới.

## 4. Cách sinh dữ liệu

- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết từng tin và đề xuất nhãn theo yêu cầu của đội, ngày
  17/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s2.py`, không sinh từ khuôn mẫu.
- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Mỗi tin cộng thêm 0–59 giây ngẫu nhiên.
- Tọa độ hộ là tâm đơn vị **cũ** dịch ngẫu nhiên đều trong đĩa bán kính 0,4–1,5 km tùy cỡ đơn vị (S1 dùng chung 1,5 km; phường nội
  thành ở đây nhỏ hơn nhiều). Mọi tin cùng sự vụ dùng chung một điểm. Tin cấp xã dùng đúng tâm, không dịch.
- Bản ghi tổng đài là văn bản tổng hợp. Ảnh, video là đường dẫn giữ chỗ `synthetic://...`.
- Số điện thoại chỉ có dạng `0900000xxx`; không có email, không có tên người.

## 5. Quy ước nhãn

Giống S1 (mục 6 trong datasheet của S1): cùng enum, cùng tiêu chí P1, P2, P3, cùng bộ thẻ `tags`. Nhắc lại ba điểm:

- `people_count`, `vulnerable`, `hazards`, `water_trend` theo **nội dung của chính tin đó**; vị trí theo **vị trí thật của sự vụ**.
- `urgency` là mức của sự vụ lúc tin đến; tin sai hoặc lỗi thời quy ước là `P3`.
- Thẻ `ten_cu` chỉ tính tên **huyện, quận, thành phố, tỉnh cũ**, không tính tên xã cũ. Sự kiện xảy ra trước 1/7/2025 nên người dân
  thật khi đó đều dùng tên cũ; tỷ lệ 15–25% là mục tiêu thiết kế của skill, không phải đo từ thực tế.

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

Địa bàn mặc định của hệ thống là Đắk Lắk. Muốn phát lại S2 đúng địa bàn thì đặt
`CUUNAN_OPERATING_PROVINCES='["Lào Cai","Hà Nội"]'` và `CUUNAN_AREA_HINT_OLD_PROVINCES='["Yên Bái"]'`. Nếu không, mọi địa chỉ của
S2 bị coi là ngoài địa bàn và số đo vị trí, gộp trùng không có ý nghĩa.

## 8. Giới hạn

- {n_msg} tin, {n_inc} sự vụ: đủ để thử, chưa đủ để kết luận thống kê.
- Cùng một AI viết tin và gán nhãn; chưa có người gán độc lập, chưa có Cohen's kappa. Giọng miền Bắc và miền núi chỉ gần đúng, chưa
  có tin viết bằng tiếng dân tộc thiểu số.
- Các tỷ lệ phân bố là mục tiêu thiết kế của skill, không phải đo từ dữ liệu thật.
- Một số nhãn lỗi thời dựa vào điều người ra đề biết mà luồng tin không có (ghi trong `notes`).
- Vùng ngập là đa giác minh họa. Copernicus EMSR754 (bão Yagi) không có vùng bản đồ cho Lào Cai, Yên Bái.
- Điểm dịch chưa được kiểm tra rơi trên đất liền hay mặt nước.

## 9. Rà soát nhãn (việc của con người)

1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả {n_msg} tin.
2. Tính Cohen's kappa, thống nhất các ca lệch, rồi mới đổi `label_review_status` thành `DA_RA_SOAT`.
3. Ghi hash của `messages.jsonl` và `labels.jsonl` vào `eval/FROZEN.md` **trước** khi chỉnh quy tắc hay prompt.

### Nhật ký dùng tập giữ riêng

| Ngày | Ai chạy, bản nào | Mục đích | Việc đã làm sau khi thấy số |
|---|---|---|---|
| 17/12/2026 | Claude Code, bản chỉ quy tắc sau PR #137, địa bàn S2 | Kiểm kịch bản phát lại được từ đầu tới cuối | Không sửa tin, nhãn, quy tắc hay ngưỡng. `p1_recall` 0,71 (22/31), `p1_precision` 0,524, `urgency_accuracy` 0,44. Nhãn chưa rà nên **không** dùng các số này làm kết quả |

## 10. Giấy phép

Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Tên, mã và tọa độ
đơn vị hành chính lấy từ `vietnamadminunits` {PKG_VERSION} (MIT). Nguồn ở mục 2 chỉ được trích dữ kiện, không chép nội dung.

## 11. Tái tạo

```bash
export PYTHONIOENCODING=utf-8
backend/.venv/Scripts/python.exe data/tools/build_s2.py          # sinh lại toàn bộ
backend/.venv/Scripts/python.exe data/tools/build_s2.py --check  # bộ kiểm của S1 với địa bàn của S2
```
"""


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj: Any) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def use_s2_area() -> None:
    """check_scenario.py hard-codes the S1 area (Phú Yên). Swap in the S2 box, old names and time phases; every check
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
        "title": "Lũ sau bão Yagi: Yên Bái, Bảo Yên, Hà Nội, 9–11/9/2024",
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
            "CUUNAN_OPERATING_PROVINCES": ["Lào Cai", "Hà Nội"],
            "CUUNAN_AREA_HINT_OLD_PROVINCES": ["Yên Bái"],
            "CUUNAN_FLOOD_LAYER_FILE": f"data/scenarios/{SCN_ID}/reference/flood_zones.geojson",
        },
        "generator": "data/tools/build_s2.py",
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
    print(f"S2: {len(messages)} tin, {len(inc_id)} sự vụ -> {OUT}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Sinh hoặc kiểm kịch bản S2")
    ap.add_argument(
        "--check", action="store_true", help="chạy check_scenario.py với địa bàn S2, không sinh lại"
    )
    args = ap.parse_args()
    use_s2_area()
    if args.check:
        return checker.main([str(OUT), "--reference", str(REF)])
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())

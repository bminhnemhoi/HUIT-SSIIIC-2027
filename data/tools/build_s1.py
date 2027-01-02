"""Build replay scenario S1 (Đông Đắk Lắk / former Phú Yên, flood 19–21/11/2025).

Deterministic: the same package version and seed always give the same files.

Run from the repo root:
    PYTHONIOENCODING=utf-8 uv run --no-project --with vietnamadminunits \
        python data/tools/build_s1.py
    PYTHONIOENCODING=utf-8 uv run --no-project --with vietnamadminunits \
        python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11

Every message text below is SYNTHETIC. It was hand-written by an AI assistant
following press-reported *patterns* of the real event (see datasheet.md); it is
not a real person's message. Phones use the 0900000xxx convention only.

Outputs:
    data/scenarios/S1-dong-dak-lak-2025-11/{messages.jsonl,labels.jsonl,
        scenario.json,datasheet.md}
    data/reference/{teams.json,flood_zones.geojson,admin_aliases.csv}
"""

from __future__ import annotations

import csv
import json
import math
import random
import re
import sys
import unicodedata
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from pathlib import Path

from cuunan.geo.ascii_fold import install as _install_ascii_fold

_install_ascii_fold()  # vietnamadminunits không dùng Unidecode (GPL, ADR-0007)

from vietnamadminunits import convert_address, parse_address

sys.dont_write_bytecode = True  # keep data/tools free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_scenario import (
    PHONE,
    compute_distribution,
    render_markdown,
)

SEED = 20251119
DATA = Path(__file__).resolve().parents[1]
SCN_ID = "S1-dong-dak-lak-2025-11"
OUT = DATA / "scenarios" / SCN_ID
REF = DATA / "reference"
TZ = timezone(timedelta(hours=7))
BASE_TIME = datetime(2025, 11, 19, 18, 0, 0, tzinfo=TZ)
DURATION_S = 36 * 3600
JITTER_KM = 1.5
TARGET_MSG_COUNT = (72, 80)
PKG_VERSION = version("vietnamadminunits")

HDR = "[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]"

# ------------------------------------------------------------------ geography
# Old (pre 1/7/2025) communes of the former Phú Yên province, all real units.
COMMUNES = {
    "HT": "xã Hòa Thịnh, huyện Tây Hòa, tỉnh Phú Yên",
    "HMD": "xã Hòa Mỹ Đông, huyện Tây Hòa, tỉnh Phú Yên",
    "STD": "xã Sơn Thành Đông, huyện Tây Hòa, tỉnh Phú Yên",
    "HTG": "xã Hòa Thắng, huyện Phú Hòa, tỉnh Phú Yên",
    "HA": "xã Hòa An, huyện Phú Hòa, tỉnh Phú Yên",
    "PL": "phường Phú Lâm, thành phố Tuy Hòa, tỉnh Phú Yên",
    "HHT": "phường Hòa Hiệp Trung, thị xã Đông Hòa, tỉnh Phú Yên",
    "AH": "xã An Hiệp, huyện Tuy An, tỉnh Phú Yên",
    "XP": "xã Xuân Phước, huyện Đồng Xuân, tỉnh Phú Yên",
    "LH": "thị trấn La Hai, huyện Đồng Xuân, tỉnh Phú Yên",
    "SH": "xã Sơn Hà, huyện Sơn Hòa, tỉnh Phú Yên",
}


def lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    norm = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")


def resolve_communes() -> dict[str, dict]:
    out = {}
    for key, addr in COMMUNES.items():
        r = convert_address(addr)
        o = r.OldAdminUnit
        expected_ward = addr.split(",")[0].strip().lower()
        if o is None or o.ward.lower() != expected_ward:
            raise SystemExit(f"vietnamadminunits did not resolve {addr!r} (got {o})")
        out[key] = {
            "key": key,
            "old_ward": o.ward,
            "old_district": o.district,
            "old_province": o.province,
            "old_ward_type": o.ward_type,
            "old_short_ward": o.short_ward,
            "old_district_type": o.district_type,
            "old_short_district": o.short_district,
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
        }
    return out


def jitter(rng: random.Random, lat: float, lon: float, max_km: float):
    """Uniform point in a disc of radius max_km around (lat, lon)."""
    r = max_km * math.sqrt(rng.random())
    theta = rng.uniform(0, 2 * math.pi)
    dlat = r * math.cos(theta) / 110.574
    dlon = r * math.sin(theta) / (111.320 * math.cos(math.radians(lat)))
    return round(lat + dlat, 6), round(lon + dlon, 6)


# ------------------------------------------------------------------ incidents
# key -> location spec: commune key (household, jittered), "XA:<key>" (commune
# centroid, no jitter) or None (location unknowable / no real incident).
INCIDENTS = {
    "bedridden84_HT": "HT",
    "kp3_PL": "PL",
    "info_HTG": "XA:HTG",
    "pregnant_HMD": "HMD",
    "landslide_XP": "XP",
    "roof_mother_child_HT": "HT",
    "newborn_HHT": "HHT",
    "two_bedridden_HA": "HA",
    "kp1_PL": "PL",
    "grandma87_STD": "STD",
    "heart_AH": "AH",
    "collapse_LH": "LH",
    "two_households_HT": "HT",
    "grandma90_HT": "HT",
    "team_info": None,
    "swept_HTG": "HTG",
    "elderly_couple_HMD": "HMD",
    "landslide_safe_SH": "SH",
    "roof3_HHT": "HHT",
    "dropped_call": None,
    "calm_HTG": "HTG",
    "fever_child_HT": "HT",
    "pin_HMD": "HMD",
    "alone86_LH": "LH",
    "disabled_PL": "PL",
    "isolated15_XP": "XP",
    "vague_phuyen": None,
    "shelter_STD": "STD",
    "alone_grandma_HT": "HT",
    "fake_video": None,
    "dam_rumor": None,
    "dialysis_PL": "PL",
    "pregnant7_HTG": "HTG",
    "landslide_injured_SH": "SH",
    "thon3_lost": None,
    "shelter12_HT": "HT",
    "kp2_supplies_PL": "PL",
    "second_rise_XP": "XP",
    "xom_supplies_HTG": "HTG",
    "evac_HA": "HA",
    "kp6_HHT": "HHT",
    "vague7": None,
    "boat_lost_AH": "AH",
    "stroke_HA": "HA",
    "cau_sat": None,
    "diarrhea_STD": "STD",
    "old_photo": None,
    "kp1_mud_HHT": "HHT",
    "cracked_LH": "LH",
    "thon3_again": None,
    "evac_list_HT": "XA:HT",
    "heart_kp3_PL": "PL",
}

# Sự vụ không gắn với một hộ nào: household_id rỗng và lý do ghi vào notes (F04 T030). Sự vụ khác là nhu cầu của đúng
# một hộ; mã hộ trong nhãn (S1-H-001) độc lập với sổ hộ households.json (S1-HH-0001).
NOT_ONE_HOUSEHOLD = {
    "info_HTG": "thông báo chung cho cả khu vực",
    "team_info": "tin của đội cứu hộ",
    "isolated15_XP": "tin về khoảng 15 hộ",
    "shelter_STD": "tin về điểm tránh lũ",
    "evac_list_HT": "danh sách 14 hộ đã sơ tán",
    "fake_video": "không có sự vụ thật",
    "dam_rumor": "tin đồn, không nêu hộ nào",
    "old_photo": "không có sự vụ thật",
    "evac_HA": "tin về điểm sơ tán",
    "xom_supplies_HTG": "nhu cầu chung của khoảng 20 hộ",
}

# ------------------------------------------------------------------ messages
MESSAGES: list[dict] = []


def M(
    key: str,
    inc: str,
    when: str,
    channel: str,
    sender: str,
    text: str,
    *,
    urg: str,
    haz: list[str],
    people: int | None = None,
    vul: tuple[str, ...] | list[str] = (),
    water: str = "khong_ro",
    tags: tuple[str, ...] | list[str] = (),
    stale: bool = False,
    notes: str = "",
    attach: list[dict] | None = None,
) -> None:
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
            "haz": list(haz),
            "people": people,
            "vul": list(vul),
            "water": water,
            "tags": list(tags),
            "stale": stale,
            "notes": notes,
            "attach": attach or [],
        }
    )


PIN = {"kind": "location", "source": "zalo_chia_se_vi_tri"}  # coords filled later

# Hand-written message data: keep the compact layout.
# fmt: off

# --- Tối 19/11: nước bắt đầu lên -------------------------------------------
M(
    "a1", "bedridden84_HT", "19 18:25", "zalo", "nan_nhan",
    "Nước sông Ba lên nhanh quá bà con ơi, mới 6 giờ chiều mà vô tới nửa nhà rồi. "
    "Nhà tui ở thôn 2 xã Hòa Thịnh, nhà trệt không có gác, má tui 84 tuổi nằm một chỗ "
    "không đi được. Cả nhà 5 người. Ai có ghe xuồng ghé giúp tui với!!",
    urg="P1", people=5, vul=["nguoi_gia", "nam_liet"], haz=["nuoc_dang", "mac_ket"],
    water="dang_len",
    notes="Người nằm liệt trên 80 tuổi, nhà không có gác, nước đang lên, sắp tối: P1.",
)
M(
    "c1", "info_HTG", "19 18:50", "zalo", "tinh_nguyen",
    "Cập nhật từ nhóm tình nguyện: khu vực Hòa Thắng, Phú Hòa cũ nước đang lên nhanh, "
    "nhiều nhà đã vô nước. Bà con dọn đồ lên cao, sạc đầy điện thoại, chuẩn bị đèn pin. "
    "Ai cần di dời người già, trẻ nhỏ thì nhắn vị trí cho nhóm.",
    urg="P3", haz=["nuoc_dang"], water="dang_len", tags=["ten_cu", "tin_chung"],
    notes="Tin thông báo chung, không phải yêu cầu cứu cụ thể. Vị trí cấp xã (tâm xã cũ, không jitter).",
)
M(
    "b1", "kp3_PL", "19 19:05", "sms", "nan_nhan",
    "KP3 phuong Phu Lam nuoc vo nha gan 4 tac roi, nha co lau, ca nha 4 nguoi da dua do "
    "dac len lau. Neu nuoc len nua thi co ai di tan khong, co ghe khong vay",
    urg="P2", people=4, haz=["nuoc_dang"], water="dang_len", tags=["khong_dau"],
    notes="Có tầng lầu để trú, nước 40 cm và đang lên: hỏi di tản, P2.",
)
M(
    "d1", "pregnant_HMD", "19 20:30", "zalo", "nguoi_than",
    "Mọi người cho em hỏi gấp, chị dâu em bầu 9 tháng, bác sĩ hẹn tuần sau sanh. Nhà ở "
    "xã Hòa Mỹ Đông, nước mới vô tới sân nhưng đường ra quốc lộ ngập hết rồi. Lỡ đêm nay "
    "chị chuyển dạ thì đưa đi đâu, có đội nào trực ca nô gần đó không ạ?",
    urg="P2", vul=["thai_phu"], haz=["nuoc_dang", "mac_ket"], water="dang_len",
    notes="Thai phụ sắp sinh, nước mới tới sân, đường bị cắt: P2. Sự vụ được nâng P1 ở {msg:d2}.",
)
M(
    "e1", "landslide_XP", "19 20:50", "sms", "nan_nhan",
    "Xuân Phước mưa to quá, nước suối sau nhà lên mạnh, nghe tiếng đá lăn lộp độp trên "
    "đồi. Nhà 3 người có ông già 81 tuổi đi lại khó. Có nên đi không, mà đi đâu bây giờ?",
    urg="P2", people=3, vul=["nguoi_gia"], haz=["sat_lo", "nuoc_dang"], water="dang_len",
    notes="Nguy cơ sạt lở, chưa xảy ra: P2. Sự vụ được nâng P1 ở {msg:e2}.",
)
# --- Đêm 19–20/11: dồn tin, mất điện, gọi không được ------------------------
M(
    "f1", "roof_mother_child_HT", "19 21:35", "sms", "nan_nhan",
    "Cuu voi. 2 me con dang ngoi tren mai nha, nuoc ngap het nha roi. Hoa Thinh gan cho. "
    "Dt con 5% pin",
    urg="P1", people=2, vul=["tre_em"], haz=["nuoc_dang", "mac_ket"],
    tags=["khong_dau", "pin_yeu"],
    notes="Người báo chính là nạn nhân, pin yếu: phải trả lời ngắn, không gọi lại nhiều lần.",
)
M(
    "g1", "newborn_HHT", "19 22:05", "zalo", "nan_nhan",
    "Nhà em có bé mới sanh được 1 tháng rưỡi, nước lên ngang giường rồi mà vẫn còn lên, "
    "nhà không có gác, cúp điện tối thui. Khu phố 4 Hòa Hiệp Trung, nhà có 3 người. Em gọi "
    "112 hoài không được, gọi 113 cũng báo bận. Cứu mẹ con em với 😢",
    urg="P1", people=3, vul=["tre_so_sinh"], haz=["nuoc_dang", "mac_ket"], water="dang_len",
    notes="Ca khó bắt buộc P1: trẻ 1,5 tháng tuổi + nước đang lên + ban đêm + không có chỗ trú cao.",
)
M(
    "h1", "two_bedridden_HA", "19 22:40", "hotline_transcript", "nguoi_than",
    HDR
    + "\nTĐV: Tổng đài xin nghe."
    "\nNG: Dạ em gọi từ Sài Gòn, nhà ba má em ở xã Hòa An, huyện Phú Hòa. Hai ông bà trên "
    "80 nằm liệt một chỗ, nước lên tới giường rồi, ở nhà có mình thằng em trai, nó không "
    "bồng nổi hai ông bà."
    "\nTĐV: Chị cho xin thôn, xóm?"
    "\nNG: Dạ thôn... gần nhà thờ họ... (ngắt quãng)"
    "\nTĐV: Số điện thoại người ở nhà?"
    "\nNG: 0900000412."
    "\nTĐV: Tổng đài đã ghi nhận, sẽ chuyển cho lực lượng tại chỗ.",
    urg="P1", people=3, vul=["nguoi_gia", "nam_liet"], haz=["nuoc_dang", "mac_ket"],
    water="dang_len", tags=["ten_cu", "sdt"],
    notes="Mẫu hình 'hai người nằm liệt giường trên 80 tuổi'. Người gọi ở TP.HCM; số gọi lại là số tổng hợp.",
)
M(
    "i1", "kp1_PL", "19 23:10", "web", "nan_nhan",
    "Khu phố 1, phường Phú Lâm. Nhà 2 tầng, tầng trệt ngập khoảng 1m6, cả nhà 6 người (có "
    "2 cháu nhỏ 3 và 6 tuổi) đang ở tầng 2. Tạm thời an toàn nhưng nước vẫn lên chậm. Xin "
    "đăng ký di dời khi có ca nô. Cảm ơn.",
    urg="P2", people=6, vul=["tre_em"], haz=["nuoc_dang", "mac_ket"], water="dang_len",
)
M(
    "j1", "grandma87_STD", "19 23:30", "zalo", "nguoi_than",
    "Có ai cứu nhà ngoại em với, nghe nói chỗ ngoại ngập sâu lắm, gọi hoài không ai bắt "
    "máy 😭😭😭",
    urg="P2", vul=["nguoi_gia"], haz=["nuoc_dang"], tags=["thieu_vi_tri"],
    notes="Ca khó: tin không có vị trí. Cùng người gửi bổ sung 'Sơn Thành Đông' ở {msg:j2}; "
    "nhãn vị trí là vị trí thật của sự vụ. 'Ngoại' (bà ngoại) suy ra người già.",
)
M(
    "a2", "bedridden84_HT", "19 23:40", "zalo", "nguoi_than",
    "Mọi người ơi em ở Sài Gòn, gọi về nhà không ai bắt máy nữa 😭 Lần cuối anh em nhắn "
    "nước tới cổ rồi, đang tìm cách đưa má lên nóc tủ. Má em 84 tuổi liệt giường. Nhà ở "
    "thôn 2 Hòa Thịnh, nhà có 6 người tính luôn 2 đứa nhỏ. Ai ở gần giúp nhà em với ạ 🙏🙏",
    urg="P1", people=6, vul=["nguoi_gia", "nam_liet", "tre_em"],
    haz=["nuoc_dang", "mac_ket"], water="dang_len",
    notes="Người báo ở TP.HCM. Số người lệch: tin gốc 5, tin này 6 (tính cả 2 trẻ).",
)
M(
    "j2", "grandma87_STD", "20 00:05", "zalo", "nguoi_than",
    "Dạ nhà ngoại em ở xã Sơn Thành Đông, gần cầu, nhà mái tôn xanh. Có ngoại 87 tuổi với "
    "cậu em, 2 người. Nhà có gác gỗ, cậu nhắn được 1 tin là đã đưa ngoại lên gác rồi.",
    urg="P2", people=2, vul=["nguoi_gia"], haz=["nuoc_dang", "mac_ket"],
    notes="Bổ sung vị trí cho tin trước của cùng người gửi; đã lên gác: P2.",
)
M(
    "f2", "roof_mother_child_HT", "20 00:15", "zalo", "nguoi_than",
    "Mn ơi giúp e với, chị e với bé 4 tuổi ngồi trên mái nhà từ 9h tối tới giờ, nhà gần "
    "chợ Hòa Thịnh, Tây Hòa. Nhắn tin ko trả lời nữa chắc hết pin rồi. Ae cứu hộ nào ở "
    "gần làm ơn ghé giúp 🙏🙏🙏",
    urg="P1", people=2, vul=["tre_em"], haz=["mac_ket", "nuoc_dang"],
    tags=["teencode", "ten_cu"],
)
M(
    "k1", "heart_AH", "20 00:30", "sms", "nan_nhan",
    "Nha toi gan dam O Loan, nuoc dam dang tran vo, nha 4 nguoi, ong nha toi bi benh tim. "
    "Chua nguy hiem lam nhung so dem nay nuoc len nua",
    urg="P2", people=4, vul=["benh_nen"], haz=["nuoc_dang"], water="dang_len",
    tags=["khong_dau", "thieu_vi_tri"],
    notes="Chỉ có mốc 'gần đầm Ô Loan' (đầm giáp nhiều xã): thiếu vị trí cấp xã. {msg:k2} bổ sung xã An Hiệp.",
)
M(
    "u1", "calm_HTG", "20 00:40", "web", "nan_nhan",
    "Xã Hòa Thắng: nhà tôi 3 người, nước vào nhà khoảng 1m2, đã kê đồ lên cao, mọi người "
    "đều khỏe. Hiện nước đứng, chưa cần cứu, nhờ ghi nhận để nếu nước lên tiếp thì có "
    "người hỗ trợ.",
    urg="P3", people=3, haz=["nuoc_dang"], water="dung",
    notes="Đăng ký theo dõi, người dân tự nói chưa cần cứu.",
)
M(
    "g2", "newborn_HHT", "20 00:50", "sms", "nguoi_than",
    "Vo con toi o KP4 Hoa Hiep Trung, tx Dong Hoa, Phu Yen. Con nho moi 45 ngay tuoi. Toi "
    "di lam o Binh Duong goi ve khong duoc tu 11h dem. Lam on cuu giup vo con toi",
    urg="P1", people=2, vul=["tre_so_sinh"], haz=["mac_ket"], tags=["khong_dau", "ten_cu"],
    notes="Người báo ở xa (Bình Dương). Số người lệch: 2 (mẹ con) so với 3 trong tin gốc.",
)
M(
    "w1", "pin_HMD", "20 00:55", "zalo", "nan_nhan",
    "[Vị trí đã chia sẻ] 4 người trên gác, nước đứng ngang cửa sổ. Hòa Mỹ Đông. Sáng ra "
    "nhờ ca nô đón giùm.",
    urg="P2", people=4, haz=["mac_ket", "nuoc_dang"], water="dung", attach=[PIN],
    notes="Có định vị Zalo đính kèm: tọa độ nhãn trùng tọa độ đính kèm.",
)
M(
    "l1", "collapse_LH", "20 01:05", "zalo", "nan_nhan",
    "La Hai nuoc song Ky Lo len qua troi, vach nha tui bat dau sup 1 ben roi, 5 nguoi co 2 "
    "dua nho, chay qua nha hang xom ko kip. Cuu tui voi!!!",
    urg="P1", people=5, vul=["tre_em"], haz=["nuoc_dang", "mac_ket"], water="dang_len",
    tags=["khong_dau", "teencode"],
)
M(
    "d2", "pregnant_HMD", "20 01:20", "hotline_transcript", "nan_nhan",
    HDR
    + "\nTĐV: Tổng đài xin nghe."
    "\nNG: Alo, alo, vợ tui đau bụng sanh rồi, đau từng cơn, nước lên tới giường rồi!"
    "\nTĐV: Anh bình tĩnh, nhà anh ở đâu?"
    "\nNG: Hòa Mỹ Đông, xóm... gần trường tiểu học... (tiếng ồn)"
    "\nTĐV: Nhà mấy người? Có ai đỡ đẻ được không?"
    "\nNG: Ba người, có má tui... (tín hiệu chập chờn)"
    "\n[Cuộc gọi bị ngắt sau 41 giây]",
    urg="P1", people=3, vul=["thai_phu"], haz=["cap_cuu_y_te", "nuoc_dang", "mac_ket"],
    water="dang_len",
    notes="Nâng P2 lên P1: chuyển dạ, nước tới giường. Người gọi là chồng (cùng hộ) nên là nạn nhân.",
)
M(
    "m1", "two_households_HT", "20 01:30", "zalo", "nan_nhan",
    "Nhà em 4 người ở thôn 5 Hòa Thịnh đang ở trên gác lửng, nước đứng rồi, còn cách gác "
    "chừng 5 tấc. Mà nhà bác kế bên có bà cụ 90 tuổi với 2 vợ chồng bác, nhà bác thấp hơn, "
    "em kêu qua không nghe ai trả lời. Ai có ghe ghé coi nhà bác trước giúp em",
    urg="P2", people=4, vul=["nguoi_gia"], haz=["nuoc_dang", "mac_ket"], water="dung",
    tags=["hai_ho"],
    notes="Ca khó: tin gộp HAI hộ. Hộ người báo (4 người, an toàn trên gác: P2) và hộ bên cạnh "
    "(bà cụ 90 tuổi + 2 người, chưa rõ tình trạng) là sự vụ {inc:n1}. Hệ thống cần tách thành "
    "2 yêu cầu; 'nguoi_gia' thuộc hộ bên cạnh.",
)
M(
    "v1", "fever_child_HT", "20 01:45", "zalo", "nan_nhan",
    "Con em 2 tuổi sốt 39 độ từ chiều, nhà bị nước bao quanh ở Hòa Thịnh không đưa đi "
    "trạm y tế được, thuốc hạ sốt còn có 1 gói. Có ai có thuốc hay y tá ở gần chỉ em cách "
    "với 😭",
    urg="P2", vul=["tre_em"], haz=["cap_cuu_y_te", "mac_ket"],
    notes="Sốt cao nhưng chưa có dấu hiệu cấp tính (co giật, li bì): P2, cần theo dõi để nâng mức.",
)
M(
    "l2", "collapse_LH", "20 01:50", "hotline_transcript", "nguoi_than",
    HDR
    + "\nTĐV: Tổng đài xin nghe."
    "\nNG: Anh ơi nhà em gái tôi ở thị trấn La Hai, huyện Đồng Xuân, nhà sụp một bên rồi!"
    "\nTĐV: Trong nhà bao nhiêu người?"
    "\nNG: Năm... à không, sáu người, có hai đứa nhỏ."
    "\nTĐV: Khu phố mấy, gần chỗ nào?"
    "\nNG: Gần cầu... khu phố... (mất tín hiệu)"
    "\n[Cuộc gọi bị ngắt sau 37 giây]",
    urg="P1", people=6, vul=["tre_em"], haz=["mac_ket", "nuoc_dang"], tags=["ten_cu"],
    notes="Người gọi tự sửa 5 thành 6 người, nạn nhân nhắn 5: cần xác minh khi gọi lại.",
)
M(
    "o1", "team_info", "20 02:00", "zalo", "tinh_nguyen",
    "Đội mình có 2 ca nô đang ở khu Hòa Mỹ, nước chảy xiết quá chưa vô sâu được, chờ trời "
    "hửng sáng. Bà con ai kẹt thì gửi định vị Zalo + số người + có người già, em bé, người "
    "bệnh không. Đừng gửi trùng nhiều lần nha, tụi mình đọc hết.",
    urg="P3", haz=["khac"], tags=["tin_chung"],
    notes="Tin của đội cứu hộ, không phải yêu cầu. Vị trí trong tin là của đội nên không gán tọa độ sự vụ.",
)
M(
    "x1", "alone86_LH", "20 02:05", "zalo", "tinh_nguyen",
    "Bà cụ 86 tuổi sống một mình ở khu phố 2 thị trấn La Hai, gần chợ. Nhà bà không có "
    "gác. Tui là hàng xóm, đã cõng bà qua nhà lầu của tui rồi, nhưng bà lạnh run, không có "
    "thuốc huyết áp. Nhờ y tế ghé giúp.",
    urg="P2", people=1, vul=["nguoi_gia", "benh_nen"],
    haz=["cap_cuu_y_te", "thieu_nhu_yeu_pham"],
    notes="Người báo là hàng xóm đã đưa bà tới chỗ an toàn nên sender_kind = tinh_nguyen.",
)
M(
    "h2", "two_bedridden_HA", "20 02:15", "zalo", "nguoi_than",
    "Ai ở Hòa An (giờ là phường Tuy Hòa) làm ơn cứu ba má tui, 2 ông bà 82 với 85 tuổi "
    "liệt giường. Thằng em tui ở nhà nhắn nước lên ngang ngực rồi, nó cõng không nổi. SĐT "
    "em tui 0900000412. Tui ở Hà Nội sốt ruột quá 😭",
    urg="P1", people=3, vul=["nguoi_gia", "nam_liet"], haz=["nuoc_dang", "mac_ket"],
    water="dang_len", tags=["sdt"],
    notes="Người thân thứ hai (Hà Nội) báo cùng hộ; dùng tên mới 'phường Tuy Hòa' kèm tên xã cũ.",
)
M(
    "t1", "dropped_call", "20 02:20", "hotline_transcript", "nan_nhan",
    HDR
    + "\nNG: Alo! Cứu với, nhà tui ngập tới mái rồi, có con nhỏ..."
    "\nTĐV: Chị ở đâu? Chị nói lại địa chỉ giúp em!"
    "\nNG: ...Phú... (nhiễu)... gần cái... (mất tín hiệu)"
    "\n[Cuộc gọi kéo dài 19 giây; số gọi đến không hiển thị; gọi lại không liên lạc được]",
    urg="P1", vul=["tre_em"], haz=["nuoc_dang", "mac_ket"], tags=["thieu_vi_tri"],
    notes="Không xác định được vị trí: 'Phú...' có thể là Phú Lâm, Phú Hòa hoặc tên khác. Không được "
    "tự đoán; đưa vào hàng Cần người xem và vẫn giữ P1.",
)
M(
    "v2", "fever_child_HT", "20 02:30", "sms", "nan_nhan",
    "con em van con sot, da chuom khan uot roi. nha em thon 1 hoa thinh, nha mai ton xanh "
    "canh tram bom",
    urg="P2", vul=["tre_em"], haz=["cap_cuu_y_te"], tags=["khong_dau"],
    notes="Cùng người gửi, chuyển từ Zalo sang SMS, bổ sung thôn và mốc nhà.",
)
M(
    "p1", "swept_HTG", "20 02:35", "sms", "nguoi_than",
    "Anh toi (anh Q.) di keo ghe bi nuoc cuon, dang bam cay gan cong lang Hoa Thang, "
    "h.Phu Hoa. Ai co ca no lam on toi lien. Goi 0900000538",
    urg="P1", people=1, haz=["nuoc_dang", "mac_ket"], tags=["khong_dau", "ten_cu", "sdt"],
    notes="Người bị nước cuốn, đang bám cây giữa dòng: P1.",
)
M(
    "q1", "elderly_couple_HMD", "20 02:50", "zalo", "nguoi_than",
    "Ông bà ngoại tui 2 người, 83 với 85 tuổi, ở một mình bên Hòa Mỹ Đông, nhà gần mương "
    "thủy lợi. Hàng xóm nhắn nói ông bà đã lên gác, nước ngập lưng chừng nhà. Sáng ra ai có "
    "ghe ghé đưa ông bà ra giúp tui.",
    urg="P2", people=2, vul=["nguoi_gia"], haz=["nuoc_dang", "mac_ket"],
    notes="Người già trên 80 nhưng đã lên gác, nước chưa tới chỗ trú: P2.",
)
M(
    "e2", "landslide_XP", "20 03:10", "hotline_transcript", "nan_nhan",
    HDR
    + "\nTĐV: Tổng đài xin nghe."
    "\nNG: Tui ở Xuân Phước đây, đất sau nhà lở xuống rồi, đất đá tràn vô tới bếp!"
    "\nTĐV: Trong nhà có ai bị thương không?"
    "\nNG: Chưa... mà ông già tui 81 tuổi đi không nổi, phía trước nước suối chảy dữ quá "
    "không ra được."
    "\nTĐV: Nhà mấy người?"
    "\nNG: Ba người."
    "\nTĐV: Anh đưa mọi người qua phía xa chỗ lở, giữ máy nghe..."
    "\n[Cuộc gọi kết thúc sau 1 phút 12 giây]",
    urg="P1", people=3, vul=["nguoi_gia"], haz=["sat_lo", "mac_ket", "nuoc_dang"],
    water="dang_len",
    notes="Sạt lở đã xảy ra, bị kẹt giữa đất lở và nước suối: nâng P2 lên P1.",
)
M(
    "r1", "landslide_safe_SH", "20 03:30", "sms", "nan_nhan",
    "Thon 2 xa Son Ha, Son Hoa. Doi sau nha sat lo, da dua ca nha 7 nguoi qua nha van hoa "
    "thon tranh. Duong ra QL25 bi dat lo chan. Khong ai bi thuong. Bao chinh quyen biet giup",
    urg="P2", people=7, haz=["sat_lo", "mac_ket"], tags=["khong_dau", "ten_cu"],
    notes="Đã sơ tán an toàn nhưng bị cô lập: P2.",
)
M(
    "i2", "kp1_PL", "20 03:40", "zalo", "nguoi_than",
    "nha co 6 nguoi o kp1 phu lam tp tuy hoa dang o tang 2, nuoc len gan toi san tang 2 roi "
    "thi dung lai. nho ghi nhan giup, sang ra can ca no dua 2 dua nho ra",
    urg="P2", people=6, vul=["tre_em"], haz=["nuoc_dang", "mac_ket"], water="dung",
    tags=["khong_dau", "ten_cu"],
)
M(
    "s1", "roof3_HHT", "20 03:55", "sms", "nan_nhan",
    "Kp2 hoa hiep trung. 3 nguoi tren noc nha kho. nuoc chay xiet. pin con 3%. dung goi "
    "lai, nhan tin thoi",
    urg="P1", people=3, haz=["nuoc_dang", "mac_ket"], tags=["khong_dau", "pin_yeu"],
    notes="Ca khó: người báo là nạn nhân, pin 3%, dặn đừng gọi lại: phản hồi phải bằng tin nhắn ngắn.",
)
# --- Sáng 20/11 -------------------------------------------------------------
M(
    "k2", "heart_AH", "20 04:20", "web", "nguoi_than",
    "Nhờ hỗ trợ gia đình ông T. (65 tuổi, bệnh tim, đang uống thuốc hằng ngày) ở xã An "
    "Hiệp, sát đầm Ô Loan. Nhà 4 người, nước đầm dâng vào nhà, mất liên lạc từ khoảng 1 giờ "
    "sáng. Thuốc của ông chỉ còn đủ 1 ngày.",
    urg="P2", people=4, vul=["nguoi_gia", "benh_nen"],
    haz=["nuoc_dang", "thieu_nhu_yeu_pham"], water="dang_len",
)
M(
    "N2", "vague7", "20 04:45", "sms", "nan_nhan",
    "Nha minh 7 nguoi dang o tren gac, nuoc khong len nua nhung het do an tu chieu qua, co "
    "2 be nho. Lam on gui ghe toi",
    urg="P2", people=7, vul=["tre_em"], haz=["mac_ket", "thieu_nhu_yeu_pham"], water="dung",
    tags=["khong_dau", "thieu_vi_tri"],
    notes="Không có vị trí: bot phải hỏi lại vị trí hoặc xin chia sẻ định vị.",
)
M(
    "N1", "kp6_HHT", "20 05:15", "zalo", "nan_nhan",
    "Khu phố 6 Hòa Hiệp Trung, nhà 2 vợ chồng với ba tui 78 tuổi, đã lên gác lửng, nước "
    "đứng ngang cửa sổ, gác còn khô. Trời sáng có ghe nhờ đưa ông qua chỗ cao giùm, ông bị "
    "huyết áp.",
    urg="P2", people=3, vul=["nguoi_gia", "benh_nen"], haz=["mac_ket", "nuoc_dang"],
    water="dung",
)
M(
    "y1", "disabled_PL", "20 05:40", "zalo", "nan_nhan",
    "KP5 Phú Lâm, nhà tui có thằng con 20 tuổi bị bại não không tự đi được. Nước ngập ngang "
    "bụng, tui với ổng đã đưa nó lên gác, giờ nước đứng rồi. Nhà 3 người. Trời sáng nhờ ca "
    "nô chở nó ra chỗ khô giúp tui.",
    urg="P2", people=3, vul=["khuyet_tat"], haz=["nuoc_dang", "mac_ket"], water="dung",
)
M(
    "a3", "bedridden84_HT", "20 06:10", "web", "nguoi_than",
    "CAU CUU: ba noi em 84 tuoi bi liet nam mot cho, o thon 2 xa Hoa Thinh, h. Tay Hoa, "
    "P.Yen (cu). Ca nha mat lien lac tu toi qua, nha khong co gac. SDT nguoi nha: "
    "0900000137. Em o Ha Noi khong ve duoc, xin moi nguoi giup",
    urg="P1", vul=["nguoi_gia", "nam_liet"], haz=["mac_ket"],
    tags=["khong_dau", "ten_cu", "sdt"],
    notes="Người báo ở Hà Nội, viết tắt tên cũ (h., P.Yen). Giữ P1 vì chưa có xác nhận đã cứu.",
)
M(
    "y2", "disabled_PL", "20 06:30", "zalo", "nguoi_than",
    "Nhờ cứu giúp nhà dì em ở khu phố 5 Phú Lâm, có em trai bị bại não 20 tuổi, nhà 3 người "
    "đang ở trên gác. Dì em nói nước cao lắm, em ở Hà Nội gọi về lúc được lúc không.",
    urg="P2", people=3, vul=["khuyet_tat"], haz=["nuoc_dang", "mac_ket"],
)
M(
    "n1", "grandma90_HT", "20 06:40", "web", "nguoi_than",
    "Mẹ tôi 90 tuổi ở cùng vợ chồng em trai tại thôn 5, xã Hòa Thịnh, huyện Tây Hòa. Nhà cấp "
    "4 thấp, không có gác. Từ tối qua tới giờ không liên lạc được. Xin đội cứu hộ kiểm tra "
    "giúp, tôi ở TP.HCM không về kịp.",
    urg="P1", people=3, vul=["nguoi_gia"], haz=["mac_ket", "nuoc_dang"], tags=["ten_cu"],
    notes="Hộ này đã được nhắc kèm trong tin hai hộ {msg:m1}. Không có gác + người 90 tuổi + mất liên lạc: P1.",
)
M(
    "aa1", "vague_phuyen", "20 07:10", "sms", "nan_nhan",
    "nha toi ngap het roi o phu yen ai cuu voi",
    urg="P2", haz=["nuoc_dang"], tags=["khong_dau", "ten_cu", "thieu_vi_tri"],
    notes="Ca khó: chỉ có tên tỉnh cũ; thiếu xã, số người, tình trạng. P2 tạm thời, hỏi lại ngay.",
)
M(
    "g3", "newborn_HHT", "20 07:30", "zalo", "nguoi_than",
    "da lien lac duoc roi mn oi, hang xom boi ghe qua dua 2 me con qua nha lau ben canh tu "
    "5h sang, nuoc dung roi. nhung be dang sot nhe, can sua bot voi thuoc ha sot cho tre so sinh",
    urg="P2", people=2, vul=["tre_so_sinh"], haz=["cap_cuu_y_te", "thieu_nhu_yeu_pham"],
    water="dung", tags=["khong_dau", "teencode", "thieu_vi_tri", "cap_nhat_trang_thai"],
    notes="Cập nhật: đã sang nhà lầu an toàn. Hạ P1 xuống P2 là quyết định của người rà soát, "
    "không tự động. Trẻ sơ sinh sốt nhẹ, cần sữa và thuốc.",
)
M(
    "cc1", "alone_grandma_HT", "20 08:00", "hotline_transcript", "nan_nhan",
    HDR
    + "\nNG (giọng người lớn tuổi): Con ơi cứu bà với, nước vô tới giường rồi con..."
    "\nTĐV: Dạ bà ở thôn nào, xã nào ạ?"
    "\nNG: Thôn 3... Hòa Thịnh... gần nhà ông giáo..."
    "\nTĐV: Nhà bà có mấy người?"
    "\nNG: Có mình bà, con cháu đi làm xa hết..."
    "\nTĐV: Bà leo lên chỗ cao được không ạ?"
    "\nNG: Không được con ơi, chân bà yếu..."
    "\n[Tổng đài viên giữ máy, đã chuyển thông tin cho lực lượng tại chỗ]",
    urg="P1", people=1, vul=["nguoi_gia"], haz=["nuoc_dang", "mac_ket"],
    notes="Người già ở một mình, nước tới giường, không tự lên cao được: P1.",
)
M(
    "q2", "elderly_couple_HMD", "20 08:15", "zalo", "nguoi_than",
    "ong ba ngoai e o hoa my dong tay hoa phu yen, 2 nguoi tren 80, ong bi tieu duong. tu "
    "toi qua ko lien lac dc. ai o gan qua coi giup e voi a",
    urg="P2", people=2, vul=["nguoi_gia", "benh_nen"], haz=["mac_ket"],
    tags=["khong_dau", "teencode", "ten_cu"],
    notes="Người thân khác báo cùng hộ, thêm chi tiết bệnh tiểu đường.",
)
M(
    "z1", "isolated15_XP", "20 08:40", "web", "tinh_nguyen",
    "Thông tin từ nhóm tình nguyện: thôn 3 xã Xuân Phước có khoảng 15 hộ (gần 60 người) bị "
    "cô lập do sạt lở đường, nước đã rút bớt. Bà con thiếu gạo, nước uống, đèn pin. Chưa "
    "ghi nhận người bị thương.",
    urg="P3", people=60, haz=["thieu_nhu_yeu_pham", "sat_lo"], water="dang_rut",
    notes="Nhu cầu tiếp tế cho nhóm lớn, không có nguy hiểm tính mạng: P3. 'Gần 60 người' lấy 60.",
)
M(
    "N3", "boat_lost_AH", "20 09:05", "hotline_transcript", "nan_nhan",
    HDR
    + "\nTĐV: Tổng đài xin nghe."
    "\nNG: Tui ở xã An Hiệp, ghe tui bị nước cuốn mất rồi, nhà ngập. Bốn người nhà tui đã "
    "lên nhà văn hóa thôn ở, ổn rồi."
    "\nTĐV: Có ai bị thương hay cần cấp cứu không?"
    "\nNG: Không, chỉ xin báo xã ghi tên để nhận gạo với nước."
    "\nTĐV: Dạ tổng đài ghi nhận.",
    urg="P3", people=4, haz=["thieu_nhu_yeu_pham"],
    notes="Chỉ xin ghi nhận để nhận tiếp tế: P3.",
)
M(
    "x2", "alone86_LH", "20 09:20", "web", "nguoi_than",
    "Bà nội tôi 86 tuổi ở một mình tại khu phố 2, thị trấn La Hai, huyện Đồng Xuân, Phú Yên "
    "(cũ). Từ đêm qua gọi không được. Xin kiểm tra giúp. Liên hệ: 0900.000.624",
    urg="P2", people=1, vul=["nguoi_gia"], haz=["mac_ket"], tags=["ten_cu", "sdt"],
    notes="Người thân ở xa chưa biết hàng xóm đã đưa bà sang nhà lầu ({msg:x1}). Nhu cầu y tế vẫn "
    "còn nên không tính là lỗi thời. SĐT viết có dấu chấm.",
)
M(
    "bb1", "shelter_STD", "20 09:45", "zalo", "tinh_nguyen",
    "Điểm tránh lũ ở trường tiểu học xã Sơn Thành Đông hiện có khoảng 40 người, thiếu nước "
    "uống, mì gói, sữa cho 3 bé dưới 2 tuổi. Ai tiếp tế được xin liên hệ 0900000751. Đường "
    "bộ vô được, không cần ca nô.",
    urg="P3", people=40, vul=["tre_em"], haz=["thieu_nhu_yeu_pham"], tags=["sdt"],
    notes="Ca khó: chỉ xin nhu yếu phẩm, người đã an toàn: P3.",
)
M(
    "N11", "evac_list_HT", "20 10:05", "web", "tinh_nguyen",
    "Danh sách sơ bộ đã đưa ra điểm sơ tán sáng nay tại thôn 1 và thôn 2 xã Hòa Thịnh: 14 "
    "hộ, 47 người, đang ở trường THCS. Người nhà cần tìm thông tin xin liên hệ ban chỉ huy "
    "xã, đừng gọi tổng đài cứu hộ để giữ đường dây.",
    urg="P3", people=47, haz=["khac"], tags=["cap_nhat_trang_thai", "tin_chung"],
    notes="Có thể bao gồm hộ của {inc:a1} (thôn 2) và {inc:v1} (thôn 1) nhưng không nêu cụ thể: "
    "KHÔNG tự đóng sự vụ, phải gọi lại xác minh. Vị trí cấp xã (tâm xã cũ).",
)
# --- Ngày 20/11 -------------------------------------------------------------
M(
    "dd1", "fake_video", "20 10:30", "zalo", "tinh_nguyen",
    "Mọi người xem video này nè, ông cụ ôm con chó ngồi trên nóc nhà kêu cứu ở Hòa Thịnh, "
    "nước cuồn cuộn xung quanh!!! Share mạnh để đội cứu hộ thấy 😭😭",
    urg="P3", people=1, vul=["nguoi_gia"], haz=["mac_ket", "nuoc_dang"],
    tags=["chia_se_lai"], stale=True,
    attach=[
        {
            "kind": "video",
            "uri": "synthetic://S1/media/video-ai-01.mp4",
            "synthetic_note": "Tệp giữ chỗ, không có nội dung. Mô phỏng video do AI dựng.",
        }
    ],
    notes="MẪU HÌNH tin giả: video do AI dựng (tháng 11/2025 Bộ Công an cảnh báo loại video này). "
    "Không có sự vụ thật nên không gán vị trí; vị trí tự nhận trong tin: Hòa Thịnh.",
)
M(
    "h3", "two_bedridden_HA", "20 10:50", "zalo", "nguoi_than",
    "Ba má mình ở Hòa An được bộ đội đưa lên xuồng ra trạm y tế rồi, cảm ơn mọi người nhiều "
    "lắm. Ai lỡ share bài của mình hôm qua thì gỡ giúp, đừng share nữa kẻo đội cứu hộ chạy "
    "lòng vòng 🙏",
    urg="P3", people=2, vul=["nguoi_gia", "nam_liet"], haz=["khac"],
    tags=["cap_nhat_trang_thai"],
    notes="Cập nhật 'đã được cứu, đừng share nữa'. Đóng sự vụ sau khi xác minh; các tin sau về hộ này là lỗi thời.",
)
M(
    "ee1", "dam_rumor", "20 11:05", "sms", "nguoi_than",
    "Nghe noi dap thuy dien tren nguon sap vo, bao nguoi nha o vung ha du chay len cao het "
    "di!!! Chuyen tiep cho moi nguoi gap",
    urg="P3", haz=["khac"], tags=["khong_dau", "chia_se_lai"], stale=True,
    notes="MẪU HÌNH tin đồn vỡ đập (VOV ghi nhận tin đồn tương tự ở Khánh Hòa, 11/2025). Không nêu "
    "đập nào, không có nguồn chính thức: đối chiếu thông báo của chính quyền.",
)
M(
    "N4", "stroke_HA", "20 11:40", "zalo", "nguoi_than",
    "Nhờ đội cứu hộ ghé xã Hòa An coi giùm nhà chú tui, chú bị tai biến nằm một chỗ 3 năm "
    "nay, có thím chăm. Nghe nói nước đã rút bớt nhưng nhà không còn gì ăn, thuốc của chú "
    "cũng ướt hết.",
    urg="P2", people=2, vul=["nam_liet", "benh_nen"],
    haz=["thieu_nhu_yeu_pham", "cap_cuu_y_te"], water="dang_rut",
    notes="Ca khó cho gộp trùng: cùng xã Hòa An và cùng có người nằm liệt như {inc:h1} nhưng KHÁC hộ.",
)
M(
    "ff1", "dialysis_PL", "20 12:10", "web", "nguoi_than",
    "Ba tôi 72 tuổi chạy thận nhân tạo, lỡ lịch lọc máu từ hôm qua vì nước ngập không ra "
    "được. Giờ ông phù, khó thở, nói không ra hơi. Nhà ở khu phố 6 Phú Lâm, gần bờ sông. Cần "
    "đưa đi bệnh viện gấp.",
    urg="P1", people=1, vul=["nguoi_gia", "benh_nen"], haz=["cap_cuu_y_te", "mac_ket"],
    notes="Cấp cứu y tế cấp tính (khó thở do lỡ lọc máu): P1.",
)
M(
    "N5", "cau_sat", "20 12:55", "web", "tinh_nguyen",
    "Ở gần cầu sắt có nhà ông cụ ở một mình, mấy bữa nay không thấy ra ngoài. Ai đi ngang "
    "ghé coi giúp ông với.",
    urg="P2", people=1, vul=["nguoi_gia"], haz=["khac"], tags=["thieu_vi_tri"],
    notes="Chỉ có mốc 'gần cầu sắt', không có xã: không tự đoán vị trí.",
)
M(
    "f3", "roof_mother_child_HT", "20 13:20", "web", "nguoi_than",
    "Em gái tôi và cháu 4 tuổi đã ngồi trên mái nhà 16 tiếng, từ 9 giờ tối qua. Cháu bị "
    "lạnh, run, môi tím tái. Chưa có ai tới. Địa chỉ: gần chợ xã Hòa Thịnh (Tây Hòa, Phú Yên "
    "cũ), nay là xã Hòa Thịnh, tỉnh Đắk Lắk. Xin ưu tiên giúp gia đình tôi.",
    urg="P1", people=2, vul=["tre_em"], haz=["mac_ket", "cap_cuu_y_te"], tags=["ten_cu"],
    notes="Mẫu hình 'ngồi trên mái nhà 16 tiếng, trẻ bị lạnh' (24h/PLO 20/11/2025). Ghi cả tên cũ và tên mới.",
)
M(
    "gg1", "pregnant7_HTG", "20 13:50", "sms", "nan_nhan",
    "5 người đang ở trên gác từ 5h sáng, có vợ tôi bầu 7 tháng, đói và lạnh. Nước đứng. Hòa "
    "Thắng, nhà cạnh trường mẫu giáo",
    urg="P2", people=5, vul=["thai_phu"], haz=["mac_ket", "thieu_nhu_yeu_pham"], water="dung",
)
M(
    "N6", "diarrhea_STD", "20 14:10", "sms", "nan_nhan",
    "Sơn Thành Đông, nước rút chậm, nhà tôi 5 người ở trên lầu 2 ngày rồi, thằng nhỏ 3 tuổi "
    "bị tiêu chảy, hết nước uống sạch.",
    urg="P2", people=5, vul=["tre_em"], haz=["cap_cuu_y_te", "thieu_nhu_yeu_pham"],
    water="dang_rut",
)
M(
    "gg2", "pregnant7_HTG", "20 14:30", "zalo", "nguoi_than",
    "Em gái mình đang bầu 7 tháng, cả nhà 6 người ở trên gác từ sáng, gần trường mẫu giáo xã "
    "Hòa Thắng. Đói và lạnh lắm rồi, nhờ ai có ghe chở giúp ra chỗ khô 🙏",
    urg="P2", people=6, vul=["thai_phu"], haz=["mac_ket", "thieu_nhu_yeu_pham"],
    notes="Số người lệch: 6 so với 5 trong tin của nạn nhân.",
)
M(
    "f5", "roof_mother_child_HT", "20 14:55", "zalo", "nguoi_than",
    "Cập nhật: chị em với bé được ca nô bộ đội đưa vô trường học lúc 2 giờ 40 chiều rồi, bé "
    "đang được ủ ấm. Cảm ơn mọi người nhiều lắm. Mọi người đừng share bài cũ nữa nha, để đội "
    "cứu hộ đi chỗ khác 🙏",
    urg="P3", people=2, vul=["tre_em"], haz=["khac"],
    tags=["thieu_vi_tri", "cap_nhat_trang_thai"],
    notes="Cập nhật: đã được cứu lúc 14:40. Tin đăng lại sau thời điểm này về hộ này là lỗi thời.",
)
M(
    "hh1", "landslide_injured_SH", "20 15:30", "hotline_transcript", "tinh_nguyen",
    HDR
    + "\nNG: Tôi là dân quân thôn 1 xã Sơn Hà, Sơn Hòa. Có một căn nhà bị đất lở vùi một "
    "phần, một người bị kẹt chân, đang chảy máu."
    "\nTĐV: Trong nhà mấy người?"
    "\nNG: Ba người, hai người kia ra được rồi. Đường ô tô không vô được, phải đi bộ chừng 2 "
    "cây số."
    "\nTĐV: Đã sơ cứu chưa anh?"
    "\nNG: Đang buộc garô tạm..."
    "\n[Cuộc gọi tiếp tục, tổng đài chuyển cho tổ dân quân và y tế]",
    urg="P1", people=3, haz=["sat_lo", "cap_cuu_y_te", "mac_ket"], tags=["ten_cu"],
    notes="Sạt lở vùi nhà, người bị thương chảy máu: P1. Người gọi là dân quân tại chỗ.",
)
M(
    "N7", "old_photo", "20 15:45", "zalo", "tinh_nguyen",
    "Ảnh này cả nhà ông bà cụ ngồi trên mái nhà kêu cứu, nước mênh mông, ai biết ở đâu không, "
    "share giúp cho đội cứu hộ!!!",
    urg="P3", vul=["nguoi_gia"], haz=["mac_ket"], tags=["thieu_vi_tri", "chia_se_lai"],
    stale=True,
    attach=[
        {
            "kind": "image",
            "uri": "synthetic://S1/media/anh-cu-01.jpg",
            "synthetic_note": "Tệp giữ chỗ, không có nội dung. Mô phỏng ảnh cũ bị đăng lại.",
        }
    ],
    notes="MẪU HÌNH ảnh cũ từ đợt lũ trước bị đăng lại. Không có sự vụ thật, không gán vị trí.",
)
M(
    "h4", "two_bedridden_HA", "20 16:20", "web", "tinh_nguyen",
    "KHẨN: 2 ông bà 82 và 85 tuổi liệt giường ở xã Hòa An, huyện Phú Hòa, nước ngang ngực! "
    "Ai có ca nô đi giúp. SĐT người nhà 0900000412. Share giùm cho nhiều người biết!!!",
    urg="P3", people=2, vul=["nguoi_gia", "nam_liet"], haz=["nuoc_dang", "mac_ket"],
    tags=["ten_cu", "sdt", "chia_se_lai"], stale=True,
    notes="Người lạ đăng lại sau khi gia đình báo đã được cứu ({msg:h3}, 10:50): lỗi thời. Cùng SĐT với tin gốc.",
)
M(
    "ii1", "thon3_lost", "20 16:50", "zalo", "nguoi_than",
    "Ai ở thôn 3 cho em hỏi tình hình với, nhà em mất liên lạc từ tối qua tới giờ 😢 nhà có "
    "ba má em với bà nội",
    urg="P2", people=3, vul=["nguoi_gia"], haz=["khac"], tags=["thieu_vi_tri"],
    notes="Chỉ có 'thôn 3': nhiều xã có thôn 3 (ví dụ Hòa Thịnh, Xuân Phước). Hộ 3 người, khác "
    "{inc:cc1} (bà ở một mình): không được tự gộp.",
)
M(
    "jj1", "shelter12_HT", "20 17:20", "sms", "nan_nhan",
    "Nha toi o thon 4 hoa thinh dang cho 12 nguoi tranh lu, co 3 nguoi gia voi 2 dua nho, "
    "het nuoc uong tu trua, mi goi cung het. Nuoc dung, chua rut",
    urg="P2", people=12, vul=["nguoi_gia", "tre_em"], haz=["thieu_nhu_yeu_pham", "mac_ket"],
    water="dung", tags=["khong_dau"],
)
# --- Đêm 20/11 – sáng 21/11 -------------------------------------------------
M(
    "d3", "pregnant_HMD", "20 18:30", "zalo", "nguoi_than",
    "Cập nhật nhà chị dâu em ở Hòa Mỹ Đông: chị đã sanh ở nhà lúc gần sáng, có bà mụ hàng "
    "xóm đỡ, bé trai khỏe. Nhưng tới giờ chị ra máu nhiều, mặt tái, lạnh run. Xin đội y tế, "
    "ca nô đưa chị ra bệnh viện gấp!!!",
    urg="P1", people=2, vul=["tre_so_sinh"], haz=["cap_cuu_y_te"],
    notes="Băng huyết sau sinh: P1. Sản phụ không còn là thai phụ nên không gán thai_phu.",
)
M(
    "N8", "kp1_mud_HHT", "20 19:10", "zalo", "nan_nhan",
    "Hòa Hiệp Trung khu phố 1 nước rút rồi, nhà cửa toàn bùn. Cho hỏi chỗ nào phát nước sạch "
    "với đồ khô, nhà có 4 người, ai cũng khỏe.",
    urg="P3", people=4, haz=["thieu_nhu_yeu_pham"], water="dang_rut",
)
M(
    "f4", "roof_mother_child_HT", "20 19:40", "zalo", "tinh_nguyen",
    "CẦN CỨU GẤP!!! 2 mẹ con ngồi trên mái nhà gần chợ Hòa Thịnh, điện thoại sắp hết pin. "
    "Ai ở gần giúp với. (chia sẻ lại từ nhóm khác)",
    urg="P3", people=2, vul=["tre_em"], haz=["mac_ket", "nuoc_dang"],
    tags=["chia_se_lai"], stale=True,
    notes="Đăng lại sau khi hộ đã được cứu lúc 14:40 ({msg:f5}): lỗi thời.",
)
M(
    "kk1", "kp2_supplies_PL", "20 20:15", "web", "nan_nhan",
    "Khu phố 2 Phú Lâm nước đã rút còn tới đầu gối, nhà tôi 5 người không sao. Xin hỗ trợ ít "
    "nước uống, mì tôm, nến. Cảm ơn các đội cứu hộ đã vất vả.",
    urg="P3", people=5, haz=["thieu_nhu_yeu_pham"], water="dang_rut",
)
M(
    "N9", "cracked_LH", "20 20:40", "web", "nan_nhan",
    "Khu phố 4 La Hai: nước rút nhưng tường nhà bị nứt toác, sợ sập. Nhà có tui 75 tuổi với "
    "đứa cháu 8 tuổi. Nhờ cán bộ xuống kiểm tra, cho bà cháu ở nhờ chỗ nào an toàn.",
    urg="P2", people=2, vul=["nguoi_gia", "tre_em"], haz=["khac"], water="dang_rut",
    notes="Nhà nứt sau lũ, nguy cơ sập: cần kiểm tra trong vài giờ, P2.",
)
M(
    "q3", "elderly_couple_HMD", "20 21:10", "zalo", "tinh_nguyen",
    "[Chia se lai] ong ba ngoai e o hoa my dong tay hoa phu yen, 2 nguoi tren 80, ong bi "
    "tieu duong. tu toi qua ko lien lac dc. ai o gan qua coi giup e voi a",
    urg="P3", people=2, vul=["nguoi_gia", "benh_nen"], haz=["mac_ket"],
    tags=["khong_dau", "teencode", "ten_cu", "chia_se_lai"], stale=True,
    notes="Bản sao nguyên văn của {msg:q2}. Ông bà đã được đưa ra điểm sơ tán khoảng 11:30 ngày "
    "20/11 (nhật ký đội, tổng hợp, không có trong luồng tin): lỗi thời.",
)
M(
    "N12", "heart_kp3_PL", "20 21:30", "zalo", "nguoi_than",
    "Mình ở Hà Nội, nhà bác mình ở khu phố 3 Phú Lâm (nay thuộc phường Phú Yên) mất liên lạc "
    "2 ngày nay, bác trai bị bệnh tim. Ai ở đó cho mình xin tin với ạ.",
    urg="P2", vul=["benh_nen"], haz=["khac"],
    notes="Ca khó: cùng khu phố 3 Phú Lâm với {inc:b1} nhưng khác hộ (không được gộp). "
    "'Phường Phú Yên' là tên phường MỚI, không phải tỉnh cũ.",
)
M(
    "ll1", "second_rise_XP", "20 23:30", "zalo", "nan_nhan",
    "Xuân Phước mưa lại rồi, suối dâng lên lần 2, nhà tui 4 người có má tui 92 tuổi. Nhà "
    "chưa vô nước nhưng đường ra lộ ngập sâu, có gì đêm nay ai vô được không?",
    urg="P2", people=4, vul=["nguoi_gia"], haz=["nuoc_dang", "mac_ket"], water="dang_len",
    notes="Nước lên lần hai nhưng nhà chưa ngập: P2, theo dõi.",
)
M(
    "N10", "thon3_again", "21 00:20", "sms", "nan_nhan",
    "Thon 3 nuoc lai len, nha co 2 ong ba gia. Co ai o gan khong",
    urg="P2", people=2, vul=["nguoi_gia"], haz=["nuoc_dang"], water="dang_len",
    tags=["khong_dau", "thieu_vi_tri"],
    notes="Chỉ có 'thôn 3', không có xã: không gộp với {inc:cc1} hay {inc:ii1} khi chưa xác minh.",
)
M(
    "l3", "collapse_LH", "21 01:30", "sms", "tinh_nguyen",
    "CUU GAP nha sap o thi tran La Hai, Dong Xuan, 5 nguoi co 2 tre nho!!! Chia se giup cho "
    "doi cuu ho",
    urg="P3", people=5, vul=["tre_em"], haz=["mac_ket"],
    tags=["khong_dau", "ten_cu", "chia_se_lai"], stale=True,
    notes="Đăng lại khoảng 24 giờ sau tin gốc; hộ đã được đưa ra an toàn sáng 20/11 (nhật ký đội, "
    "tổng hợp, không có trong luồng tin): lỗi thời.",
)
M(
    "nn1", "evac_HA", "21 04:30", "zalo", "tinh_nguyen",
    "Điểm sơ tán nhà văn hóa thôn ở Hòa An (nay thuộc P. Tuy Hòa) có 25 người, cần chăn mền, "
    "quần áo khô, sữa bột cho 2 bé dưới 1 tuổi và băng vệ sinh.",
    urg="P3", people=25, vul=["tre_so_sinh"], haz=["thieu_nhu_yeu_pham"],
    notes="Tiếp tế cho điểm sơ tán: P3. 'Dưới 1 tuổi' gán tre_so_sinh theo quy ước của kịch bản.",
)
M(
    "mm1", "xom_supplies_HTG", "21 05:20", "web", "tinh_nguyen",
    "Xóm gần trường mẫu giáo xã Hòa Thắng: nước rút rồi, khoảng 20 hộ cần nước sạch, "
    "Cloramin B, thuốc tiêu chảy, sữa và cháo cho trẻ nhỏ. Đường bộ đã đi được bằng xe máy.",
    urg="P3", vul=["tre_em"], haz=["thieu_nhu_yeu_pham"], water="dang_rut",
)

# Press patterns the scenario imitates -> message keys (rendered in datasheet).
PATTERNS = [
    ("Ngồi trên mái nhà 16 tiếng với đứa trẻ bị lạnh", "24h/PLO", ["f1", "f2", "f3"]),
    ("Người nằm liệt giường trên 80 tuổi (có ca hai người)", "24h/PLO", ["h1", "h2", "a1"]),
    ("Em bé 1,5 tháng tuổi khi nước lên ban đêm", "24h/PLO", ["g1", "g2"]),
    ("Lời cầu cứu kèm số điện thoại để lại trên mạng", "24h/PLO", ["a3", "h2", "p1", "x2"]),
    ("Gọi tổng đài không được, mất sóng, hết pin", "Viettimes; RFA", ["g1", "f1", "s1", "t1", "d2"]),
    ("Người thân ở xa báo hộ", "VnExpress 21/11/2025", ["a2", "a3", "g2", "h2", "n1", "x2", "N12"]),
    ("Thông tin rời rạc, trùng lặp", "Kenh14", ["a1", "a2", "a3", "q1", "q2"]),
    ("Đã được cứu nhưng bài vẫn bị chia sẻ", "Nippon.com (Noto)", ["h3", "h4", "f5", "f4", "q3", "l3"]),
    ("Video AI dựng cảnh kêu cứu", "Tiền Phong; Báo Đồng Tháp; VnExpress", ["dd1"]),
    ("Tin đồn vỡ đập gây hoảng loạn", "VOV", ["ee1"]),
    ("Thiếu địa chỉ hoặc nhu cầu đặc biệt", "Zou và cs. (Harvey)", ["j1", "t1", "aa1", "ii1", "N2", "N5", "N10"]),
]

SOURCES = [
    ("24h.com.vn / PLO, 20/11/2025", ("Hàng trăm lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh: "
     "phụ nữ trên mái nhà 16 tiếng với đứa trẻ bị lạnh, hai người nằm liệt giường trên 80 tuổi, em bé 1,5 tháng tuổi."),
     "https://www.24h.com.vn/tin-tuc-trong-ngay/hang-loat-loi-cau-cuu-tren-mang-co-nguoi-noi-da-o-tren-mai-nha-16-tieng-c46a1715556.html", "không gắn [S]"),
    ("Viettimes", ("Phó Thủ tướng yêu cầu không để người dân kêu cứu trên mái nhà trong đêm; gần 1,2 triệu khách hàng "
     "mất điện, 552 trạm BTS gián đoạn, 75/301 xã mất mạng truyền số liệu chuyên dùng."),
     "https://viettimes.vn/pho-thu-tuong-khong-de-nguoi-dan-phai-keu-cuu-tren-mai-nha-trong-dem-post191755.html", "[S]"),
    ("VnExpress, 21/11/2025 (mục 1.4 bản mô tả)", "Bản đồ hỗ trợ người dân vùng lũ thêm chế độ gửi tọa độ hộ người thân.",
     "https://vnexpress.net/ban-do-ho-tro-nguoi-dan-vung-lu-gui-toa-do-de-xin-nhan-cuu-tro-4970799.html", "không gắn [S]"),
    ("Kenh14, 11/10/2025", "Tin cầu cứu sau bão Matmo rời rạc, trùng lặp, thiếu hệ thống.",
     "https://kenh14.vn/khi-mot-dong-code-cuu-duoc-mang-nguoi-cau-chuyen-ve-nen-tang-cuu-ho-chay-chi-sau-4-gio-vibe-coding-215251011081927471.chn", "không gắn [S]"),
    ("Tiền Phong", "Tin giả về bão lũ miền Trung câu view.",
     "https://tienphong.vn/phan-no-dung-tin-gia-ve-bao-lu-mien-trung-cau-view-bat-chap-post1798486.tpo", "[S]"),
    ("Báo Đồng Tháp, 11/2025", "Bộ Công an cảnh báo tin giả dùng AI xuyên tạc về mưa lũ miền Trung.",
     "https://baodongthap.vn/phap-luat-an-ninh-trat-tu/202511/bo-cong-an-canh-bao-tin-gia-ai-xuyen-tac-ve-mua-lu-mien-trung-1052552/", "[S]"),
    ("VnExpress", "52 tài khoản đăng tin sai về mưa lũ miền Trung bị xử lý.",
     "https://vnexpress.net/52-tai-khoan-dang-tin-sai-ve-mua-lu-mien-trung-bi-xu-ly-4984273.html", "[S]"),
    ("VOV", "Tin đồn vỡ đập Am Chúa/Suối Dầu gây hoảng loạn ở Khánh Hòa.",
     "https://vov.vn/xa-hoi/mua-lu-mien-trung-tin-gia-bung-phat-nhieu-loan-cong-tac-cuu-tro-post1248772.vov", "[S]"),
    ("RFA, 10/9/2024 (Yagi)", ("Lời kêu cứu lên Facebook vì đường dây khẩn cấp máy bận, điện thoại hết pin. "
     "Đài nước ngoài có lập trường phê phán, chỉ coi là một lời kể."),
     "https://rfa.org/vietnamese/in_depth/yagi-typhoon-people-cry-for-help-on-social-media-09102024085422.html", "lời kể"),
    ("Nippon.com", "Sau động đất Noto 2024, khoảng 10% bài xin cứu hộ chứa thông tin sai, nhiều bài sao chép.",
     "https://www.nippon.com/en/japan-data/h02108/", "[S]"),
    ("Zou và cs., arXiv:2111.07187 (Harvey 2017)", "Gần 40% tweet xin cứu thiếu thông tin cần thiết; nhiều địa chỉ trùng.",
     "https://arxiv.org/abs/2111.07187", "không gắn [S]"),
]

# ------------------------------------------------------------------ reference data
TEAMS = [
    ("Đội ca nô tình nguyện Tuy Hòa (TỔNG HỢP)", "ca_no", 8,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "cuu_ho_ban_dem"],
     "Phường Phú Yên, Tỉnh Đắk Lắk", "khu vực phường Phú Yên, ven sông Đà Rằng"),
    ("Nhóm ca nô tình nguyện Tây Hòa (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "so_cap_cuu"],
     "Xã Tây Hòa, Tỉnh Đắk Lắk", "khu vực xã Tây Hòa"),
    ("Tổ dân quân xã Hòa Thịnh (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "dan_duong_dia_phuong"],
     "Xã Hòa Thịnh, Tỉnh Đắk Lắk", "khu vực xã Hòa Thịnh"),
    ("Tổ cơ động mô phỏng đơn vị Bộ đội Biên phòng (TỔNG HỢP)", "ca_no", 12,
     ["cuu_nan_duong_thuy", "so_cap_cuu", "van_chuyen_nguoi_benh", "cuu_ho_ban_dem"],
     "Phường Hòa Hiệp, Tỉnh Đắk Lắk", "khu vực phường Hòa Hiệp, ven biển"),
    ("Tổ xe lội nước mô phỏng đơn vị quân đội (TỔNG HỢP)", "duong_bo", 20,
     ["van_chuyen_so_tan", "xe_loi_nuoc", "van_chuyen_nguoi_benh"],
     "Phường Tuy Hòa, Tỉnh Đắk Lắk", "khu vực phường Tuy Hòa"),
    ("Tổ sơ cấp cứu và tiếp tế mô phỏng Hội Chữ thập đỏ (TỔNG HỢP)", "duong_bo", 4,
     ["so_cap_cuu", "tiep_te", "cham_soc_tre_so_sinh", "ho_tro_tam_ly"],
     "Phường Bình Kiến, Tỉnh Đắk Lắk", "khu vực phường Bình Kiến"),
    ("Tổ dân quân xã Đồng Xuân (TỔNG HỢP)", "ca_no", 6,
     ["cuu_nan_duong_thuy", "xu_ly_sat_lo"],
     "Xã Đồng Xuân, Tỉnh Đắk Lắk", "khu vực La Hai cũ, ven sông Kỳ Lộ"),
    ("Tổ dân quân xã Sơn Hòa (TỔNG HỢP)", "duong_bo", 8,
     ["xu_ly_sat_lo", "so_cap_cuu", "mo_duong"],
     "Xã Sơn Hòa, Tỉnh Đắk Lắk", "khu vực xã Sơn Hòa, dọc QL25"),
]

# fmt: on

# (commune key, depth_class, nominal radius km)
FLOOD_ZONES = [
    ("HT", "tren_2m", 2.4),
    ("PL", "tren_2m", 1.8),
    ("HMD", "1_2m", 2.2),
    ("STD", "1_2m", 2.0),
    ("HTG", "1_2m", 2.0),
    ("HA", "1_2m", 1.8),
    ("HHT", "1_2m", 1.8),
    ("LH", "1_2m", 1.6),
    ("AH", "0_5_1m", 1.6),
    ("XP", "0_5_1m", 1.4),
]

TAG_ORDER = [
    "khong_dau",
    "teencode",
    "ten_cu",
    "thieu_vi_tri",
    "sdt",
    "hai_ho",
    "pin_yeu",
    "chia_se_lai",
    "cap_nhat_trang_thai",
    "tin_chung",
    "dinh_vi",
    "ban_ghi_tong_dai",
]


# ------------------------------------------------------------------ build
def offset_seconds(when: str) -> int:
    day, hm = when.split()
    h, m = (int(x) for x in hm.split(":"))
    t = BASE_TIME.replace(day=int(day), hour=h, minute=m)
    return int((t - BASE_TIME).total_seconds())


def safe_uuid4(rng: random.Random) -> str:
    while True:
        u = str(uuid.UUID(int=rng.getrandbits(128), version=4))
        if not PHONE.search(u):  # keep the PII scanner quiet on hex runs
            return u


def build_messages(communes: dict[str, dict]):
    rng_time = random.Random(SEED)
    rng_geo = random.Random(SEED + 1)

    keys = [m["key"] for m in MESSAGES]
    dup_keys = [k for k, c in Counter(keys).items() if c > 1]
    if dup_keys:
        raise SystemExit(f"duplicate message keys: {dup_keys}")

    for i, m in enumerate(MESSAGES):
        m["t"] = offset_seconds(m["when"]) + rng_time.randint(0, 59)
        m["order"] = i
    ordered = sorted(MESSAGES, key=lambda m: (m["t"], m["order"]))

    msg_id = {m["key"]: f"S1-{i:04d}" for i, m in enumerate(ordered, start=1)}
    inc_id: dict[str, str] = {}
    for m in ordered:
        inc_id.setdefault(m["inc"], f"S1-I-{len(inc_id) + 1:03d}")
    unused = set(INCIDENTS) - set(inc_id)
    if unused:
        raise SystemExit(f"incidents without messages: {sorted(unused)}")
    inc_by_msgkey = {m["key"]: inc_id[m["inc"]] for m in MESSAGES}
    first_msg_of_inc: dict[str, str] = {}
    for m in ordered:
        first_msg_of_inc.setdefault(m["inc"], msg_id[m["key"]])

    # incident truth locations (definition order -> deterministic)
    inc_loc: dict[str, dict | None] = {}
    for inc, spec in INCIDENTS.items():
        if spec is None:
            inc_loc[inc] = None
            continue
        if spec.startswith("XA:"):
            c = communes[spec[3:]]
            lat, lon = round(c["old_lat"], 6), round(c["old_lon"], 6)
        else:
            c = communes[spec]
            lat, lon = jitter(rng_geo, c["old_lat"], c["old_lon"], JITTER_KM)
        inc_loc[inc] = {"commune": c, "lat": lat, "lon": lon}

    def resolve_refs(text: str) -> str:
        def sub(mt: re.Match) -> str:
            kind, key = mt.group(1), mt.group(2)
            return msg_id[key] if kind == "msg" else inc_by_msgkey[key]

        return re.sub(r"\{(msg|inc):(\w+)\}", sub, text)

    messages, labels = [], []
    for m in ordered:
        mid = msg_id[m["key"]]
        loc = inc_loc[m["inc"]]
        attachments = []
        for a in m["attach"]:
            a = dict(a)
            if a["kind"] == "location":
                a = {
                    "kind": "location",
                    "lat": loc["lat"],
                    "lon": loc["lon"],
                    "source": a["source"],
                }
            attachments.append(a)
        tags = set(m["tags"])
        if m["channel"] == "hotline_transcript":
            tags.add("ban_ghi_tong_dai")
        if any(a["kind"] == "location" for a in attachments):
            tags.add("dinh_vi")
        first = first_msg_of_inc[m["inc"]]
        dup_of = None if first == mid else first
        notes = resolve_refs(m["notes"])
        if dup_of:
            notes = f"Trùng {inc_id[m['inc']]} (tin gốc {dup_of}). {notes}".strip()
        shared = NOT_ONE_HOUSEHOLD.get(m["inc"])
        if shared:
            notes = f"{notes} Không gắn với một hộ: {shared}.".strip()
        messages.append(
            {
                "msg_id": mid,
                "t_offset_s": m["t"],
                "channel": m["channel"],
                "sender_kind": m["sender"],
                "text": m["text"],
                "attachments": attachments,
            }
        )
        c = loc["commune"] if loc else None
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


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )


def build_teams() -> dict:
    rng = random.Random(SEED + 2)
    teams = []
    for name, mode, cap, skills, ward, base_desc in TEAMS:
        r = parse_address(ward)
        teams.append(
            {
                "id": safe_uuid4(rng),
                "name": name,
                "mode": mode,
                "capacity": cap,
                "skills": skills,
                "base_name": f"{base_desc} ({r.ward}, {r.province})",
                "base_ward_code": str(r.ward_code),
                "base_lat": round(float(r.latitude), 6),
                "base_lon": round(float(r.longitude), 6),
                "status": "san_sang",
                "synthetic": True,
            }
        )
    return {
        "synthetic": True,
        "note": "Đội cứu hộ TỔNG HỢP cho demo. Tên chỉ mô phỏng loại lực lượng (tình nguyện, dân quân, "
        "biên phòng, quân đội, chữ thập đỏ), không đại diện đơn vị thật. Tọa độ căn cứ là tâm đơn vị hành "
        "chính theo vietnamadminunits, không phải trụ sở thật. capacity = số người chở được mỗi chuyến.",
        "generated_by": "data/tools/build_s1.py",
        "seed": SEED,
        "teams": teams,
    }


def build_flood_zones(communes: dict[str, dict]) -> dict:
    rng = random.Random(SEED + 3)
    feats = []
    for i, (key, depth, radius) in enumerate(FLOOD_ZONES, start=1):
        c = communes[key]
        lat0, lon0 = c["old_lat"], c["old_lon"]
        n = 12
        ring = []
        for k in range(n):
            ang = 2 * math.pi * k / n + rng.uniform(-0.15, 0.15)
            r = radius * rng.uniform(0.7, 1.15)
            lat = lat0 + r * math.sin(ang) / 110.574
            lon = lon0 + r * math.cos(ang) / (111.320 * math.cos(math.radians(lat0)))
            ring.append([round(lon, 5), round(lat, 5)])
        ring.append(ring[0])
        feats.append(
            {
                "type": "Feature",
                "properties": {
                    "zone_id": f"S1-FZ-{i:02d}",
                    # minh họa: hệ thống hiện bằng chứng nhưng không tính vào độ tin cậy C
                    "source": "minh_hoa_tong_hop",
                    "depth_class": depth,
                    "old_unit": c["admin_old"],
                    "new_unit": c["admin_new"],
                    "note": "Vùng ngập minh họa (dữ liệu tổng hợp) quanh tâm đơn vị cũ, KHÔNG phải ranh ngập thật.",
                },
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            }
        )
    return {
        "type": "FeatureCollection",
        "name": "S1 synthetic flood zones",
        "description": "synthetic, illustrative only (source=minh_hoa_tong_hop), for demo; replace with "
        "Copernicus EMSR848 when downloaded. Vùng ngập minh họa (dữ liệu tổng hợp) cho demo S1: không phải "
        "quan trắc, không tính vào độ tin cậy, không dùng cho quyết định thật.",
        "depth_classes": {
            "duoi_0_5m": "dưới 0,5 m",
            "0_5_1m": "0,5 đến 1 m",
            "1_2m": "1 đến 2 m",
            "tren_2m": "trên 2 m",
        },
        "generated_by": "data/tools/build_s1.py",
        "seed": SEED,
        "features": feats,
    }


WT_ABBR = {
    "Xã": ("xa", "xa"),
    "Phường": ("phuong", "p."),
    "Thị trấn": ("thi tran", "tt"),
}
DT_ABBR = {
    "Huyện": ("huyen", "h."),
    "Thị xã": ("thi xa", "tx"),
    "Thành phố": ("thanh pho", "tp"),
}


def alias_variants(c: dict) -> list[str]:
    w, d = c["old_short_ward"], c["old_short_district"]
    wt, dt = c["old_ward_type"], c["old_district_type"]
    w_nd, d_nd = strip_accents(w), strip_accents(d)
    wt_full, wt_ab = WT_ABBR[wt]
    dt_full, dt_ab = DT_ABBR[dt]
    variants = [
        f"{wt.lower()} {w}, {dt.lower()} {d}, tỉnh Phú Yên",
        f"{w}, {d}, Phú Yên",
        f"{w}, {d}, P.Yên",
        f"{wt_full} {w_nd} {dt_full} {d_nd} tinh Phu Yen",
        f"{wt_ab} {w_nd}, {dt_ab} {d_nd}, P.Yen",
        f"{w_nd.lower()} {d_nd.lower()} phu yen",
        f"{w_nd}, {d_nd}, PY",
    ]
    return list(dict.fromkeys(variants))


def build_aliases(communes: dict[str, dict]) -> list[dict]:
    rows = []
    for c in communes.values():
        for alias in alias_variants(c):
            try:
                r = convert_address(alias)
                ok = r.OldAdminUnit is not None and str(r.OldAdminUnit.ward_code) == c["old_ward_code"]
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


def render_datasheet(communes, messages, labels, msg_id, inc_id, dist_table) -> str:
    n_msg, n_inc = len(messages), len({lb["incident_id"] for lb in labels})
    lab_by = {lb["msg_id"]: lb for lb in labels}
    per_commune = Counter()
    for lb in labels:
        if lb["admin_old"]:
            per_commune[lb["admin_old"]] += 1

    lines: list[str] = []
    add = lines.append
    add("# Datasheet: kịch bản S1, Đông Đắk Lắk (vùng Phú Yên cũ), lũ 19–21/11/2025")
    add("")
    add(
        "> **Dữ liệu TỔNG HỢP.** Toàn bộ tin nhắn do trợ lý AI viết theo *mẫu hình* báo chí đã đưa tin. "
        "Không có tin nhắn, họ tên, số điện thoại, đường dẫn mạng xã hội hay hình ảnh của người thật. "
        "Nhãn vàng là **bản đề xuất của AI, chưa được con người rà soát** "
        "(`label_review_status = CHUA_RA_SOAT` trong `scenario.json`)."
    )
    add("")
    add("| Mục | Giá trị |")
    add("|---|---|")
    add(f"| Mã kịch bản | `{SCN_ID}` |")
    add(f"| Mốc thời gian gốc (`t_offset_s = 0`) | `{BASE_TIME.isoformat()}` (giờ Việt Nam) |")
    end = BASE_TIME + timedelta(seconds=DURATION_S)
    add(f"| Thời lượng | {DURATION_S // 3600} giờ, đến `{end.isoformat()}` |")
    add(f"| Số tin / số sự vụ | {n_msg} / {n_inc} |")
    add(f"| Địa bàn | {len(communes)} xã, phường, thị trấn cũ của tỉnh Phú Yên, nay thuộc tỉnh Đắk Lắk |")
    add(f"| Sinh bởi | `data/tools/build_s1.py`, seed `{SEED}`, `vietnamadminunits` {PKG_VERSION} |")
    add("| Giấy phép | CC BY 4.0 |")
    add("")
    add("## 1. Mục đích")
    add("")
    add(
        "- Làm luồng tin cho **trình phát lại** trong demo Vòng Loại 12/12/2026: tin đổ về theo đúng nhịp thời gian, "
        "có lúc dồn dập ban đêm."
    )
    add(
        "- Làm **tập đánh giá nhỏ** cho các bước: trích xuất (Intake), công cụ vị trí (tên cũ sang tên mới, tọa độ), "
        "kiểm chứng và gộp trùng, phân loại ưu tiên."
    )
    add(
        "- Chứa sẵn các ca khó để thử hệ thống: trẻ sơ sinh và nước lên ban đêm (phải là P1), tin không có vị trí, "
        "tin lỗi thời, tin chỉ xin nhu yếu phẩm (P3), tin có số điện thoại, tin gộp hai hộ, nạn nhân tự báo khi pin yếu, "
        "và các cặp tin giống nhau nhưng **không** được gộp."
    )
    add("- Không dùng để huấn luyện mô hình rồi lại đánh giá trên chính nó.")
    add("")
    add("## 2. Sự kiện thật được bám và nguồn mẫu hình")
    add("")
    add(
        "Tháng 11/2025, mưa lũ lớn ở phía đông tỉnh Đắk Lắk (vùng Phú Yên cũ, sáp nhập vào Đắk Lắk từ 1/7/2025). "
        "Theo báo chí, hàng trăm người dân để lại lời cầu cứu kèm số điện thoại trên mạng xã hội; nhiều người kẹt trên "
        "mái nhà qua đêm; điện và mạng di động bị gián đoạn diện rộng. Kịch bản S1 chỉ **bám mẫu hình** của các lời kêu cứu "
        "đó (ai báo, báo thế nào, thiếu gì, trùng ra sao). Không có tin nào chép hay viết lại từ tin thật."
    )
    add("")
    add(
        "Nguồn lấy từ mục 1.3 và 1.4 của `reports/Nâng cấp Aegis cho SSIIC 2026.md`. Nhãn `[S]` giữ nguyên quy ước "
        "của bản mô tả: mới thấy qua đoạn trích, chưa mở trang gốc, phải kiểm lại trước khi trích trên slide."
    )
    add("")
    add("| Nguồn | Mẫu hình dùng trong S1 | Nhãn trong bản mô tả | URL |")
    add("|---|---|---|---|")
    for name, desc, url, rel in SOURCES:
        add(f"| {name} | {desc} | {rel} | {url} |")
    add("")
    add("Mẫu hình và tin minh họa trong S1:")
    add("")
    add("| Mẫu hình | Nguồn | Tin minh họa |")
    add("|---|---|---|")
    for desc, src, keys in PATTERNS:
        add(f"| {desc} | {src} | {', '.join(msg_id[k] for k in keys)} |")
    add("")
    add("## 3. Địa bàn")
    add("")
    add(
        "Mười một đơn vị cấp xã **có thật** trước 1/7/2025. Tên mới, mã xã mới và tâm đơn vị lấy từ gói "
        f"`vietnamadminunits` {PKG_VERSION} (MIT) bằng `convert_address(...)`."
    )
    add("")
    add("| Đơn vị cũ (admin_old) | Đơn vị mới (admin_new) | Mã xã mới | Tâm đơn vị cũ (lat, lon) | Số tin |")
    add("|---|---|---|---|---:|")
    for c in communes.values():
        add(
            f"| {c['admin_old']} | {c['admin_new']} | {c['ward_code']} | "
            f"{c['old_lat']:.6f}, {c['old_lon']:.6f} | {per_commune.get(c['admin_old'], 0)} |"
        )
    add("")
    add(
        "Tên thôn, khu phố (thôn 1 đến 5, khu phố 1 đến 6) và mốc như 'gần chợ', 'gần cầu', 'trường mẫu giáo' "
        "là **mô phỏng**, chưa đối chiếu với thôn, khu phố thật. Các mốc địa lý lớn có thật: sông Ba, sông Kỳ Lộ, "
        "đầm Ô Loan, QL25."
    )
    add("")
    add("## 4. Dòng thời gian")
    add("")
    add(
        f"- Mốc gốc `{BASE_TIME.isoformat()}`; `t_offset_s` là số giây tính từ mốc này. Bản sao mốc nằm trong `scenario.json`."
    )
    add("- Tối 19/11: nước bắt đầu vào nhà ở Tây Hòa, Phú Hòa, Tuy Hòa; tin còn thưa.")
    add(
        "- Đêm 19 rạng sáng 20/11: dồn tin. Mất điện, gọi 112 không được, bản ghi tổng đài bị ngắt, pin yếu, người thân "
        "ở TP.HCM, Hà Nội, Bình Dương báo hộ."
    )
    add(
        "- Sáng và ngày 20/11: tiếp tục kêu cứu; có tin 'đã được cứu, đừng share nữa'; xuất hiện video AI giả, tin đồn vỡ đập, "
        "ảnh cũ đăng lại; mẫu hình 'trên mái nhà 16 tiếng' lúc khoảng 13 giờ."
    )
    add(
        "- Đêm 20 đến sáng 21/11: nước rút dần ở hạ du, mưa lại ở Đồng Xuân; nhiều tin xin nhu yếu phẩm và tin cũ bị đăng lại."
    )
    add(
        "- Mỗi tin cộng thêm 0–59 giây ngẫu nhiên (seed cố định) để giờ không tròn. Đây là dòng thời gian **phỏng theo**, "
        "không phải số liệu thủy văn thật."
    )
    add("")
    add("## 5. Cách sinh dữ liệu")
    add("")
    add(
        "- **Có dùng AI.** Trợ lý AI (Claude Code, mô hình Claude Opus 5.5) viết tay từng tin nhắn và đề xuất nhãn vàng "
        "theo yêu cầu của đội, ngày 09/12/2026. Văn bản nằm trực tiếp trong `data/tools/build_s1.py`, không sinh ngẫu nhiên "
        "từ khuôn mẫu."
    )
    add(
        "- Script tất định: cùng seed và cùng phiên bản gói thì ra cùng file. Script gán `msg_id` theo thứ tự thời gian, "
        "gán `incident_id` theo lần xuất hiện đầu tiên, tính `is_duplicate_of` (trỏ tới tin đầu của sự vụ) và tọa độ."
    )
    add(
        f"- Tọa độ hộ dân = tâm đơn vị **cũ** (`OldAdminUnit.latitude/longitude`) dịch ngẫu nhiên đều trong đĩa bán kính "
        f"{str(JITTER_KM).replace('.', ',')} km, seed `{SEED + 1}`. Mọi tin của cùng một sự vụ dùng chung một điểm. Tin thông tin cấp xã dùng đúng "
        "tâm xã, không dịch. Điểm dịch chưa được kiểm tra rơi trên đất liền hay mặt nước."
    )
    add(
        "- Bản ghi tổng đài (`hotline_transcript`) là văn bản **tổng hợp**, không chuyển từ ghi âm thật; mỗi bản ghi mở đầu bằng "
        f"`{HDR}`. Ký hiệu: TĐV là tổng đài viên, NG là người gọi."
    )
    add(
        "- Tệp đính kèm ảnh, video là đường dẫn giữ chỗ `synthetic://...`, không có nội dung. Định vị Zalo là tọa độ tổng hợp."
    )
    add("- Số điện thoại chỉ có dạng `0900000xxx`; không có email; tên người chỉ dạng 'ông T.', 'anh Q.'.")
    add("")
    add("## 6. Định dạng và quy ước nhãn")
    add("")
    add(
        "`messages.jsonl` đúng định dạng của skill `tao-kich-ban-phat-lai`. `attachments` là danh sách object có `kind` "
        "thuộc `location`, `image`, `video`, `audio`."
    )
    add("")
    add("`labels.jsonl` giữ mọi trường của skill và **mở rộng** thêm:")
    add("")
    add("| Trường | Ý nghĩa |")
    add("|---|---|")
    add(
        "| `hazards` | Danh sách con của `nuoc_dang, mac_ket, sat_lo, cap_cuu_y_te, thieu_nhu_yeu_pham, khac` (enum Hazard, mục 5.4). Luôn có ít nhất 1 giá trị. |"
    )
    add("| `water_trend` | `dang_len`, `dung`, `dang_rut` hoặc `khong_ro`, theo nội dung tin. |")
    add(
        "| `reporter_is_victim` | `true` khi người gửi ở trong hộ gặp nạn (`sender_kind = nan_nhan`). Hàng xóm đã an toàn tính là `tinh_nguyen`. |"
    )
    add(
        "| `ward_code` | Mã xã, phường **mới** (5 chữ số) theo `vietnamadminunits`; `null` khi không có vị trí. |"
    )
    add("| `tags` | Đặc điểm văn bản, dùng để đếm phân bố (xem 6.3). |")
    add(
        "| `household_id` | Mã hộ trong nhãn (`S1-H-001`, thêm 24/12/2026, F04 T030): hai hộ khác nhau có hai mã. `null` khi tin không gắn với đúng một hộ (thông báo chung, điểm tránh lũ, tin sai), lý do ghi ở `notes`."
        " Tin gộp hai hộ mang mã của hộ người báo. Do AI suy từ `incident_id` và `notes`, **chưa có người rà**; không trỏ tới sổ hộ `households.json` (`S1-HH-0001`). |"
    )
    add("")
    add("Quy ước đọc nhãn:")
    add("")
    add(
        "- `people_count`, `vulnerable`, `hazards`, `water_trend`: theo **nội dung của chính tin đó** (nhãn trích xuất). "
        "Vì vậy các tin trùng có thể lệch nhau, ví dụ 5 người và 6 người; `notes` ghi rõ chỗ lệch."
    )
    add(
        "- `admin_old`, `admin_new`, `ward_code`, `lat`, `lon`: vị trí **thật của sự vụ**, kể cả khi tin không nêu vị trí "
        "(tin đó có thẻ `thieu_vi_tri`). Khi đánh giá bước trích xuất vị trí, bỏ các tin có thẻ `thieu_vi_tri` hoặc kỳ vọng "
        "đầu ra là 'khong_ro'. Sự vụ không thể xác định vị trí, tin của đội cứu hộ, tin giả: các trường vị trí là `null`."
    )
    add(
        "- `urgency`: mức ưu tiên của sự vụ **tại thời điểm tin đến**, theo hiểu biết đầy đủ của người ra đề. Tin sai hoặc "
        "lỗi thời quy ước là `P3`; hệ thống được kỳ vọng gắn cờ chứ không tự xóa (chỉ con người được hạ P1)."
    )
    add(
        "- `is_duplicate_of`: `msg_id` của tin **đầu tiên** cùng `incident_id`; tin đầu có giá trị `null`. Cập nhật trạng thái "
        "và tin đăng lại của cùng hộ cũng tính là trùng."
    )
    add(
        "- `tre_so_sinh` dùng cho trẻ dưới 12 tháng tuổi; `tre_em` cho trẻ lớn hơn hoặc không rõ tuổi; `nguoi_gia` từ 60 tuổi "
        "(các ca trên 80 tuổi ghi rõ tuổi trong tin)."
    )
    add("")
    add("### 6.1 Tiêu chí mức ưu tiên dùng khi gán nhãn")
    add("")
    add(
        "- **P1**, đe dọa tính mạng ngay: người trên mái hoặc nóc nhà, bị nước cuốn, nhà sập hoặc đang sập, sạt lở vùi người; "
        "nước đã tới chỗ trú cao nhất hoặc nhà không có chỗ trú cao khi có người nằm liệt, trẻ sơ sinh, người từ 80 tuổi; "
        "cấp cứu y tế cấp tính (chuyển dạ, băng huyết, khó thở, chảy máu)."
    )
    add(
        "- **P2**, cần hỗ trợ trong vài giờ: kẹt nhưng đang có chỗ trú tạm (gác, tầng 2), nước đứng hoặc lên chậm; nhóm dễ tổn "
        "thương chưa nguy cấp; mất liên lạc trong vùng ngập; bệnh cần thuốc; tin thiếu thông tin cần hỏi lại."
    )
    add(
        "- **P3**: xin nhu yếu phẩm khi đã an toàn, thông tin chung, cập nhật trạng thái, tin sai hoặc lỗi thời."
    )
    add("")
    add("### 6.2 Ca khó có chủ đích")
    add("")
    hard = [
        ("Trẻ sơ sinh, nước lên ban đêm, phải P1", ["g1"]),
        ("Tin mơ hồ không có vị trí", ["j1", "t1", "aa1", "N2", "N5"]),
        ("Tin lỗi thời (đã cứu nhưng vẫn đăng lại)", ["h4", "f4", "q3", "l3"]),
        ("Tin chỉ xin nhu yếu phẩm (P3)", ["bb1", "kk1", "N8", "mm1"]),
        ("Tin có số điện thoại tổng hợp", ["a3", "h1", "p1", "x2", "bb1"]),
        ("Tin gộp hai hộ", ["m1"]),
        ("Nạn nhân tự báo, pin yếu", ["f1", "s1"]),
        (
            "Tin giống nhưng KHÔNG được gộp (cùng xã hoặc cùng thôn, khác hộ)",
            ["N4", "N12", "ii1", "N10"],
        ),
        ("Tin giả: video AI, tin đồn vỡ đập, ảnh cũ", ["dd1", "ee1", "N7"]),
        ("Danh sách sơ tán có thể chứa hộ đang chờ, không được tự đóng sự vụ", ["N11"]),
    ]
    add("| Ca khó | Tin |")
    add("|---|---|")
    for desc, keys in hard:
        add(f"| {desc} | {', '.join(msg_id[k] for k in keys)} |")
    for desc, keys in hard:
        for k in keys:
            assert lab_by[msg_id[k]] is not None, desc
    add("")
    add("### 6.3 Thẻ `tags`")
    add("")
    add("| Thẻ | Nghĩa |")
    add("|---|---|")
    tag_desc = {
        "khong_dau": "viết không dấu (máy kiểm tra: không có ký tự có dấu)",
        "teencode": "viết tắt kiểu chat: ko, mn, e, ae, dc...",
        "ten_cu": "dùng tên huyện, thị xã, thành phố hoặc tỉnh cũ (Tây Hòa, Phú Hòa, Đồng Xuân, Phú Yên, P.Yen...)",
        "thieu_vi_tri": "riêng văn bản tin không cho vị trí rõ đến cấp xã",
        "sdt": "có số điện thoại (dạng tổng hợp)",
        "hai_ho": "một tin nói về hai hộ",
        "pin_yeu": "nạn nhân tự báo và nói pin yếu",
        "chia_se_lai": "đăng lại hoặc chuyển tiếp nội dung của người khác",
        "cap_nhat_trang_thai": "cập nhật: đã cứu, đã sang chỗ an toàn, danh sách sơ tán",
        "tin_chung": "thông tin chung, không phải yêu cầu cụ thể",
        "dinh_vi": "có đính kèm định vị",
        "ban_ghi_tong_dai": "bản ghi cuộc gọi tổng hợp",
    }
    for t in TAG_ORDER:
        add(f"| `{t}` | {tag_desc[t]} |")
    add("")
    add(
        "`check_scenario.py` đối chiếu thẻ `khong_dau`, `ten_cu`, `sdt`, `teencode`, `dinh_vi`, `ban_ghi_tong_dai` với "
        "chính văn bản, nên thẻ không thể lệch nội dung mà không bị báo lỗi."
    )
    add("")
    add("## 7. Phân bố thực tế (đếm lại sau khi sinh)")
    add("")
    add(
        "Bảng do `data/tools/check_scenario.py` tính và ghi vào. Tỷ lệ tính trên tổng số tin; mục tiêu lấy từ skill "
        "`tao-kich-ban-phat-lai`, riêng tổng số tin lấy theo yêu cầu S1 (72–80)."
    )
    add("")
    add("<!-- DIST:BEGIN -->")
    add(dist_table)
    add("<!-- DIST:END -->")
    add("")
    add("## 8. Giới hạn")
    add("")
    add(f"- Nhỏ: {n_msg} tin, {n_inc} sự vụ. Đủ cho demo và kiểm thử nhanh, không đủ để kết luận thống kê.")
    add(
        "- Tin do AI viết nên có thể gọn và 'sạch' hơn tin thật: ít lỗi chính tả ngẫu nhiên, ít tin rất dài, chưa có tin "
        "thoại hay ảnh thật. Giọng địa phương Phú Yên chỉ được mô phỏng gần đúng (tui, ổng, sanh, giùm, ghe)."
    )
    add("- Các tỷ lệ phân bố là **mục tiêu thiết kế** của skill, không phải đo từ dữ liệu thật của đợt lũ.")
    add(
        "- Nhãn do một AI đề xuất, chưa có người gán độc lập, chưa có hệ số đồng thuận Cohen's kappa. "
        "Ranh giới P1 và P2 ở vài tin có thể còn tranh luận (ghi trong `notes`)."
    )
    add(
        "- Thôn, khu phố và mốc nhỏ là mô phỏng; tọa độ chỉ là tâm xã cũ cộng nhiễu, không phải địa chỉ thật."
    )
    add(
        "- Hai tin lỗi thời dựa vào 'nhật ký đội' không có trong luồng tin; hệ thống chỉ phát hiện được nhờ tuổi của tin "
        "hoặc gọi lại xác minh."
    )
    add(
        "- Phát lại S1 dùng ảnh vệ tinh thật `data/reference/flood_zones_emsr848.geojson` (Copernicus EMS, EMSR848 AOI17, Sentinel-1) và mưa mô hình `data/reference/rainfall_s1.json` (Open-Meteo), khai ở `suggested_env` của `scenario.json`. "
        "Ảnh chụp 05:36 ngày 21/11/2025, gần cuối kịch bản, nên với hầu hết tin đây là nhìn lại sau sự việc; bằng chứng ghi rõ ảnh chụp sau tin bao nhiêu giờ. Vị trí trong tin tổng hợp chỉ tới tâm xã hay thôn, nên nước trên ảnh chỉ được ghi, không tính vào độ tin cậy; chỗ ngoài ảnh thì ghi là không có ảnh. "
        'Lớp tổng hợp `data/reference/flood_zones.geojson` (đa giác đặt quanh chính các tâm xã, `source = minh_hoa_tong_hop`) còn dùng cho S5 và kiểm thử; bằng chứng từ lớp này mang nhãn "Vùng ngập minh họa (dữ liệu tổng hợp)" và không tính vào độ tin cậy.'
    )
    add("- Tên mới và tâm đơn vị phụ thuộc phiên bản `vietnamadminunits`; đổi phiên bản có thể đổi tọa độ.")
    add("")
    add("## 9. Rà soát nhãn và Vai trò trong đánh giá")
    add("")
    add(
        "- **Vai trò trong đánh giá**: **`phat-trien`** (tập phát triển). S1 đã được dùng để phát triển, đối chiếu và chỉnh "
        "quy tắc/từ điển; không dùng số đo trên S1 để công bố như kết quả trên tập giữ riêng (AG8; tập giữ riêng là S2 và "
        "các tệp đóng băng của F24 trong `eval/FROZEN.md`)."
    )
    add("")
    add(
        "1. Hai thành viên rà độc lập `urgency`, `is_duplicate_of`, `is_false_or_stale`, `vulnerable` cho cả "
        f"{n_msg} tin, ghi bất đồng vào `notes` hoặc một file riêng."
    )
    add(
        "2. Tính Cohen's kappa cho `urgency` và cho quyết định trùng hay không trùng; thống nhất các ca lệch."
    )
    add(
        "3. Đổi `label_review_status` trong `scenario.json` thành `DA_RA_SOAT`, ghi tên người rà vào "
        "`docs/KHAI-BAO-SU-DUNG-AI.md` (bảng Dữ liệu)."
    )
    add(
        "4. Nếu dùng cho đánh giá Chung kết: ghi hash của `messages.jsonl` và `labels.jsonl` vào `eval/FROZEN.md` "
        "trước khi tinh chỉnh prompt."
    )
    add("")
    add("## 10. Giấy phép")
    add("")
    add(
        "Dữ liệu tổng hợp của đội [Tên dự án], phát hành theo **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). "
        f"Tên đơn vị hành chính, mã và tọa độ tâm đơn vị lấy từ gói `vietnamadminunits` {PKG_VERSION} (giấy phép MIT). "
        "Nguồn báo chí ở mục 2 chỉ được tham khảo mẫu hình, không chép nội dung."
    )
    add("")
    add("## 11. Tái tạo")
    add("")
    add("```bash")
    add("export PYTHONIOENCODING=utf-8")
    add("uv run --no-project --with vietnamadminunits python data/tools/build_s1.py")
    add(
        f"uv run --no-project --with vietnamadminunits python data/tools/check_scenario.py data/scenarios/{SCN_ID}"
    )
    add("```")
    add("")
    return "\n".join(lines)


def main() -> int:
    communes = resolve_communes()
    messages, labels, msg_id, inc_id = build_messages(communes)
    OUT.mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)

    write_jsonl(OUT / "messages.jsonl", messages)
    write_jsonl(OUT / "labels.jsonl", labels)

    scenario = {
        "scenario_id": SCN_ID,
        "title": "Đông Đắk Lắk (vùng Phú Yên cũ), lũ 19–21/11/2025",
        "synthetic": True,
        "base_time": BASE_TIME.isoformat(),
        "timezone": "Asia/Ho_Chi_Minh",
        "duration_s": DURATION_S,
        "end_time": (BASE_TIME + timedelta(seconds=DURATION_S)).isoformat(),
        "message_count": len(messages),
        "incident_count": len(inc_id),
        "target_message_count": list(TARGET_MSG_COUNT),
        "seed": SEED,
        "jitter_km_max": JITTER_KM,
        "jitter_seed": SEED + 1,
        "label_review_status": "CHUA_RA_SOAT",
        "dataset_role": "phat_trien",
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
        },
        "reference": {
            "teams": "../../reference/teams.json",
            "flood_zones": "../../reference/flood_zones.geojson",
            "admin_aliases": "../../reference/admin_aliases.csv",
        },
        # ảnh ngập và mưa thật của đúng ba ngày này; lớp tổng hợp ở "reference" vẫn giữ cho kịch bản khác và cho kiểm thử
        "suggested_env": {
            "CUUNAN_FLOOD_LAYER_FILE": "data/reference/flood_zones_emsr848.geojson",
            "CUUNAN_RAINFALL_FILE": "data/reference/rainfall_s1.json",
        },
        "generator": "data/tools/build_s1.py",
        "vietnamadminunits_version": PKG_VERSION,
        "license": "CC BY 4.0",
    }
    (OUT / "scenario.json").write_text(
        json.dumps(scenario, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    dist_table, _ = render_markdown(compute_distribution(messages, labels), TARGET_MSG_COUNT)
    (OUT / "datasheet.md").write_text(
        render_datasheet(communes, messages, labels, msg_id, inc_id, dist_table),
        encoding="utf-8",
    )

    (REF / "teams.json").write_text(
        json.dumps(build_teams(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (REF / "flood_zones.geojson").write_text(
        json.dumps(build_flood_zones(communes), ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    rows = build_aliases(communes)
    with (REF / "admin_aliases.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    print(f"S1: {len(messages)} tin, {len(inc_id)} sự vụ -> {OUT}")
    print(f"reference: teams {len(TEAMS)}, flood zones {len(FLOOD_ZONES)}, aliases {len(rows)} -> {REF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

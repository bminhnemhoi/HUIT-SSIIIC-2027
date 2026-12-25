"""Validate a synthetic replay scenario and print its distribution vs the SKILL targets.

Usage (from the repo root):
    python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
    python data/tools/check_scenario.py <scenario_dir> --update-datasheet

Checks:
  * messages.jsonl / labels.jsonl parse, required keys, types, enums;
  * every msg_id has exactly one label, duplicate links are consistent;
  * every label has a household_id (null needs a reason in notes); labels frozen before the field existed only warn;
  * PII convention: phone numbers only 0900000xxx, e-mails only @example.com,
    no social-network links, scanned over every text file under data/;
  * text features declared in `tags` agree with the text (no diacritics,
    old district/province names, phone number present, teencode tokens);
  * attachments: `synthetic://` placeholders, or a picture inside the folder with the declared SHA-256;
  * reference data (teams.json, flood_zones.geojson, admin_aliases.csv);
  * distribution vs the targets of .claude/skills/tao-kich-ban-phat-lai/SKILL.md.

Standard library only. If `vietnamadminunits` is importable (e.g. run through
`uv run --no-project --with vietnamadminunits`), admin_old -> admin_new is
cross-checked with the package as well.

Exit code 0 when there is no error and every distribution is inside its target.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
import uuid
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------- enums
CHANNELS = {"zalo", "sms", "web", "hotline_transcript"}
SENDER_KINDS = {"nan_nhan", "nguoi_than", "tinh_nguyen"}
URGENCY = {"P1", "P2", "P3"}
VULNERABLE = {
    "tre_so_sinh",
    "tre_em",
    "nguoi_gia",
    "thai_phu",
    "khuyet_tat",
    "benh_nen",
    "nam_liet",
}
HAZARDS = {
    "nuoc_dang",
    "mac_ket",
    "sat_lo",
    "cap_cuu_y_te",
    "thieu_nhu_yeu_pham",
    "khac",
}
WATER_TREND = {"dang_len", "dung", "dang_rut", "khong_ro"}
TAGS = {
    "khong_dau",  # text written without Vietnamese diacritics
    "teencode",  # chat abbreviations (ko, mn, e, ae, dc, ...)
    "ten_cu",  # uses an old (pre 1/7/2025) district or province name
    "thieu_vi_tri",  # text alone gives no clear commune-level location
    "sdt",  # contains a (synthetic) phone number
    "hai_ho",  # one message mixes two households
    "pin_yeu",  # reporter is the victim and says the battery is low
    "chia_se_lai",  # re-post / forward of someone else's content
    "cap_nhat_trang_thai",  # status update (rescued, moved, list of evacuees)
    "tin_chung",  # general information, not a concrete request
    "dinh_vi",  # carries a shared-location attachment
    "ban_ghi_tong_dai",  # synthetic hotline call transcript
}
ATTACHMENT_KINDS = {"location", "image", "video", "audio"}
TEAM_MODES = {"ca_no", "duong_bo"}
DEPTH_CLASSES = {"duoi_0_5m", "0_5_1m", "1_2m", "tren_2m"}

MSG_KEYS = ["msg_id", "t_offset_s", "channel", "sender_kind", "text", "attachments"]
LABEL_KEYS = [
    "msg_id",
    "incident_id",
    "is_duplicate_of",
    "urgency",
    "people_count",
    "vulnerable",
    "hazards",
    "water_trend",
    "reporter_is_victim",
    "admin_old",
    "admin_new",
    "ward_code",
    "lat",
    "lon",
    "is_false_or_stale",
    "tags",
    "notes",
]
# Nhãn đếm nguồn (F10 T025, specs/010-evidence-credibility/data-model.md mục 6): tùy chọn, dùng từ S2
OPTIONAL_LABEL_KEYS = ["observer_id", "source_kind"]
HOUSEHOLD_KEY = "household_id"  # F04 T030; mã hộ trong nhãn (S1-H-001), khác mã của sổ hộ (S1-HH-0001)
HOUSEHOLD_ID = re.compile(r"S\d+-H-\d{3}")
SOURCE_KINDS = {"truc_tiep", "gian_tiep", "chia_se_lai", "dong_loat", "bao_sai"}
ALIAS_COLUMNS = [
    "alias_text",
    "old_ward",
    "old_district",
    "old_province",
    "new_ward",
    "new_province",
    "ward_code",
    "lat",
    "lon",
]

# SKILL targets: (label, low, high) as fractions of all messages.
TARGETS = {
    "trung": ("Tin trùng (báo lại cùng một sự vụ)", 0.25, 0.35),
    "khong_dau_teencode": ("Không dấu hoặc teencode", 0.20, 0.30),
    "ten_cu": ("Dùng tên huyện/tỉnh cũ", 0.15, 0.25),
    "thieu_vi_tri": ("Thiếu vị trí rõ", 0.10, 0.20),
    "sai_loi_thoi": ("Sai hoặc lỗi thời", 0.05, 0.10),
    "p1": ("Mức P1", 0.20, 0.30),
}
REQUIRED_VULNERABLE = ("nguoi_gia", "tre_so_sinh", "nam_liet")

# Operating area: former Phú Yên province, generous box.
BBOX = (12.6, 13.9, 108.6, 109.6)  # lat_min, lat_max, lon_min, lon_max

# ---------------------------------------------------------------- PII patterns
# Same phone pattern as .claude/hooks/scan_pii.py, then normalised and matched strictly.
PHONE = re.compile(r"(?<![\d.])(?:\+?84|0)[\s.-]?(?:3|5|7|8|9)(?:[\s.-]?\d){8}(?!\d)")
SYNTHETIC_PHONE = re.compile(r"^0900000\d{3}$")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[A-Za-z]{2,}")
SOCIAL_LINK = re.compile(r"(?:facebook\.com|fb\.com|fb\.me|fb\.watch|zalo\.me|tiktok\.com)", re.IGNORECASE)
HTTP_LINK = re.compile(r"https?://", re.IGNORECASE)
PII_SCAN_SUFFIXES = {
    ".json",
    ".jsonl",
    ".csv",
    ".tsv",
    ".txt",
    ".md",
    ".yaml",
    ".yml",
    ".py",
    ".geojson",
}

# ---------------------------------------------------------------- text features
VI_DIACRITIC = re.compile(
    "[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
    "ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]"
)
OLD_DISTRICTS = r"(?:dong xuan|tuy an|son hoa|phu hoa|tay hoa|dong hoa|tuy hoa|song cau|song hinh)"
OLD_COMMUNES = (
    r"(?:hoa thinh|hoa my dong|hoa my tay|hoa my|son thanh dong|son thanh tay|hoa thang|"
    r"hoa an|phu lam|hoa hiep trung|an hiep|xuan phuoc|la hai|son ha)"
)
OLD_NAME_PATTERNS = [
    # "phường Phú Yên" is a NEW ward name (since 1/7/2025), not the old province
    re.compile(r"(?<!phuong )(?<!p\. )phu yen|\bp\.\s?yen\b|\bpy\b"),
    re.compile(r"\b(?:huyen|h\.|tx|thi xa|tp|thanh pho)\s*" + OLD_DISTRICTS + r"\b"),
    re.compile(r"\b" + OLD_COMMUNES + r"[\s,\-]+" + OLD_DISTRICTS + r"\b"),
]
TEENCODE = re.compile(r"(?<!\w)(?:mn|ae|ko|k|hok|dc|đc|vs|j|e|z|r|bn|nx|ib)(?!\w)", re.IGNORECASE)


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    norm = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")


def has_diacritics(text: str) -> bool:
    return bool(VI_DIACRITIC.search(text))


def uses_old_name(text: str) -> bool:
    plain = strip_accents(text).lower()
    return any(p.search(plain) for p in OLD_NAME_PATTERNS)


def find_phones(text: str) -> list[str]:
    out = []
    for m in PHONE.finditer(text):
        digits = re.sub(r"[\s.-]", "", m.group())
        if digits.startswith("+84"):
            digits = "0" + digits[3:]
        elif digits.startswith("84"):
            digits = "0" + digits[2:]
        out.append(digits)
    return out


def in_bbox(lat: float, lon: float) -> bool:
    return BBOX[0] <= lat <= BBOX[1] and BBOX[2] <= lon <= BBOX[3]


def point_in_ring(lat: float, lon: float, ring: list) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


# ---------------------------------------------------------------- loading
def read_jsonl(path: Path, errors: list[str]) -> list[dict]:
    rows = []
    if not path.exists():
        errors.append(f"thiếu file {path}")
        return rows
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}:{n}: JSON lỗi ({exc})")
            continue
        if not isinstance(obj, dict):
            errors.append(f"{path.name}:{n}: mỗi dòng phải là object")
            continue
        rows.append(obj)
    return rows


# ---------------------------------------------------------------- validation
def check_media(mid: str, item: dict, folder: Path | None, errors: list[str]) -> None:
    """Tệp giữ chỗ ``synthetic://``, hoặc ảnh có thật trong thư mục kịch bản, kèm đúng sha256 (F21 T040)."""
    uri = str(item.get("uri", ""))
    if uri.startswith("synthetic://"):
        return
    path = (folder / uri).resolve() if folder is not None and uri else None
    if item["kind"] != "image" or path is None or folder.resolve() not in path.parents:
        errors.append(f"{mid}: tệp đính kèm phải là synthetic:// hoặc ảnh nằm trong thư mục kịch bản")
    elif not path.is_file():
        errors.append(f"{mid}: không thấy ảnh {uri}")
    elif hashlib.sha256(path.read_bytes()).hexdigest() != item.get("sha256"):
        errors.append(f"{mid}: ảnh {uri} không khớp sha256 đã khai")


def validate_messages(
    msgs: list[dict], errors: list[str], duration_s: int | None, folder: Path | None = None
) -> None:
    seen = set()
    last_t = -1
    for m in msgs:
        mid = m.get("msg_id", "?")
        missing = [k for k in MSG_KEYS if k not in m]
        if missing:
            errors.append(f"{mid}: tin thiếu khóa {missing}")
            continue
        if not re.fullmatch(r"S\d+-\d{4}", str(mid)):
            errors.append(f"{mid}: msg_id sai định dạng")
        if mid in seen:
            errors.append(f"{mid}: msg_id trùng")
        seen.add(mid)
        t = m["t_offset_s"]
        if not isinstance(t, int) or t < 0:
            errors.append(f"{mid}: t_offset_s phải là số nguyên >= 0")
        else:
            if t < last_t:
                errors.append(f"{mid}: t_offset_s không tăng dần")
            last_t = t
            if duration_s is not None and t > duration_s:
                errors.append(f"{mid}: t_offset_s {t} vượt thời lượng kịch bản {duration_s}")
        if m["channel"] not in CHANNELS:
            errors.append(f"{mid}: channel '{m['channel']}' không hợp lệ")
        if m["sender_kind"] not in SENDER_KINDS:
            errors.append(f"{mid}: sender_kind '{m['sender_kind']}' không hợp lệ")
        if not isinstance(m["text"], str) or not m["text"].strip():
            errors.append(f"{mid}: text rỗng")
        if not isinstance(m["attachments"], list):
            errors.append(f"{mid}: attachments phải là list")
            continue
        for a in m["attachments"]:
            if not isinstance(a, dict) or a.get("kind") not in ATTACHMENT_KINDS:
                errors.append(f"{mid}: attachment không hợp lệ {a}")
            elif a["kind"] == "location":
                if not in_bbox(a.get("lat", 0), a.get("lon", 0)):
                    errors.append(f"{mid}: tọa độ đính kèm ngoài địa bàn")
            else:
                check_media(mid, a, folder, errors)


def _check_source_labels(lbl: dict, errors: list[str]) -> None:
    """``observer_id`` là bí danh (``OBS-012``), không phải số điện thoại hay tên; ``source_kind`` thuộc tập cố định."""
    mid = lbl["msg_id"]
    if "observer_id" in lbl and not re.fullmatch(r"OBS-\d{3,}", str(lbl["observer_id"])):
        errors.append(f"{mid}: observer_id phải là bí danh dạng OBS-012")
    if "source_kind" in lbl and lbl["source_kind"] not in SOURCE_KINDS:
        errors.append(f"{mid}: source_kind '{lbl['source_kind']}' không hợp lệ")


def _check_label_fields(lbl: dict, errors: list[str], warnings: list[str]) -> None:
    mid = lbl["msg_id"]
    _check_source_labels(lbl, errors)
    extra = [k for k in lbl if k not in {*LABEL_KEYS, *OPTIONAL_LABEL_KEYS, HOUSEHOLD_KEY}]
    if extra:
        warnings.append(f"{mid}: nhãn có khóa lạ {extra}")
    if lbl["urgency"] not in URGENCY:
        errors.append(f"{mid}: urgency '{lbl['urgency']}' không hợp lệ")
    pc = lbl["people_count"]
    if pc is not None and (not isinstance(pc, int) or isinstance(pc, bool) or not 1 <= pc <= 500):
        errors.append(f"{mid}: people_count phải là null hoặc số nguyên 1..500")
    for field, enum in (
        ("vulnerable", VULNERABLE),
        ("hazards", HAZARDS),
        ("tags", TAGS),
    ):
        val = lbl[field]
        if not isinstance(val, list) or any(v not in enum for v in val) or len(set(val)) != len(val):
            errors.append(f"{mid}: {field} có giá trị ngoài enum hoặc lặp: {val}")
    if not lbl["hazards"]:
        errors.append(f"{mid}: hazards phải có ít nhất 1 giá trị")
    if lbl["water_trend"] not in WATER_TREND:
        errors.append(f"{mid}: water_trend '{lbl['water_trend']}' không hợp lệ")
    for field in ("reporter_is_victim", "is_false_or_stale"):
        if not isinstance(lbl[field], bool):
            errors.append(f"{mid}: {field} phải là bool")
    lat, lon = lbl["lat"], lbl["lon"]
    if (lat is None) != (lon is None):
        errors.append(f"{mid}: lat và lon phải cùng có hoặc cùng null")
    if lat is not None and not in_bbox(lat, lon):
        errors.append(f"{mid}: tọa độ ({lat}, {lon}) ngoài địa bàn")
    if (lbl["admin_new"] is None) != (lbl["ward_code"] is None):
        errors.append(f"{mid}: admin_new và ward_code phải cùng có hoặc cùng null")
    if lbl["admin_new"] is not None and lat is None:
        errors.append(f"{mid}: có admin_new nhưng thiếu tọa độ")
    if lbl["ward_code"] is not None and not re.fullmatch(r"\d{5}", str(lbl["ward_code"])):
        errors.append(f"{mid}: ward_code phải là 5 chữ số")
    if not isinstance(lbl["notes"], str):
        errors.append(f"{mid}: notes phải là chuỗi")
    if not re.fullmatch(r"S\d+-I-\d{3}", str(lbl["incident_id"])):
        errors.append(f"{mid}: incident_id sai định dạng")


def _check_label_vs_message(lbl: dict, msg: dict, errors: list[str]) -> None:
    mid = lbl["msg_id"]
    text = msg["text"]
    tags = set(lbl["tags"])
    lat, lon = lbl["lat"], lbl["lon"]
    if lbl["reporter_is_victim"] != (msg["sender_kind"] == "nan_nhan"):
        errors.append(f"{mid}: reporter_is_victim không khớp sender_kind")
    if lbl["is_false_or_stale"] and lbl["urgency"] != "P3":
        errors.append(f"{mid}: tin sai/lỗi thời quy ước gán P3")
    if ("ban_ghi_tong_dai" in tags) != (msg["channel"] == "hotline_transcript"):
        errors.append(f"{mid}: tag ban_ghi_tong_dai không khớp channel")
    if msg["channel"] == "hotline_transcript" and "TỔNG HỢP" not in text:
        errors.append(f"{mid}: bản ghi tổng đài phải ghi rõ là dữ liệu TỔNG HỢP")
    pins = [a for a in msg["attachments"] if isinstance(a, dict) and a.get("kind") == "location"]
    if ("dinh_vi" in tags) != bool(pins):
        errors.append(f"{mid}: tag dinh_vi không khớp attachment location")
    for a in pins:
        if lat is None or abs(a["lat"] - lat) > 5e-4 or abs(a["lon"] - lon) > 5e-4:
            errors.append(f"{mid}: tọa độ đính kèm khác tọa độ nhãn")
    # text-feature tags must agree with the text itself
    if ("khong_dau" in tags) != (not has_diacritics(text)):
        errors.append(f"{mid}: tag khong_dau không khớp văn bản")
    if ("ten_cu" in tags) != uses_old_name(text):
        errors.append(f"{mid}: tag ten_cu không khớp văn bản (phát hiện={uses_old_name(text)})")
    if ("sdt" in tags) != bool(find_phones(text)):
        errors.append(f"{mid}: tag sdt không khớp văn bản")
    if "teencode" in tags and not TEENCODE.search(text):
        errors.append(f"{mid}: gắn teencode nhưng không thấy từ viết tắt kiểu chat")


def validate_labels(msgs: list[dict], labels: list[dict], errors: list[str], warnings: list[str]) -> None:
    by_msg = {m["msg_id"]: m for m in msgs if "msg_id" in m}
    order = {m["msg_id"]: i for i, m in enumerate(msgs) if "msg_id" in m}
    seen = Counter(lbl.get("msg_id") for lbl in labels)
    for mid in by_msg:
        if seen[mid] == 0:
            errors.append(f"{mid}: không có nhãn")
        elif seen[mid] > 1:
            errors.append(f"{mid}: có {seen[mid]} nhãn")
    for mid in seen:
        if mid not in by_msg:
            errors.append(f"nhãn {mid}: không có tin tương ứng")

    first_of_incident: dict[str, str] = {}
    for lbl in sorted(labels, key=lambda x: order.get(x.get("msg_id"), 10**9)):
        mid = lbl.get("msg_id", "?")
        missing = [k for k in LABEL_KEYS if k not in lbl]
        if missing:
            errors.append(f"{mid}: nhãn thiếu khóa {missing}")
            continue
        _check_label_fields(lbl, errors, warnings)
        # duplicate integrity: the first message of an incident is canonical
        inc = lbl["incident_id"]
        if inc not in first_of_incident:
            first_of_incident[inc] = mid
            if lbl["is_duplicate_of"] is not None:
                errors.append(f"{mid}: tin đầu của {inc} phải có is_duplicate_of = null")
        elif lbl["is_duplicate_of"] != first_of_incident[inc]:
            errors.append(f"{mid}: is_duplicate_of phải trỏ tới {first_of_incident[inc]} (tin đầu của {inc})")
        if mid in by_msg:
            _check_label_vs_message(lbl, by_msg[mid], errors)


def check_households(labels: list[dict], errors: list[str], warnings: list[str], *, frozen: bool) -> None:
    """Mọi nhãn có ``household_id`` (F04 T030, AC-F04-17). Rỗng thì ``notes`` phải nói vì sao tin không gắn với một hộ.

    ``frozen``: tệp nhãn đã nằm trong sổ đóng băng nên không sửa được; thiếu trường thì cảnh báo kèm số đếm.
    """
    missing = [lbl for lbl in labels if HOUSEHOLD_KEY not in lbl]
    if missing and frozen:
        warnings.append(
            f"{len(missing)}/{len(labels)} nhãn chưa có {HOUSEHOLD_KEY}: tệp đã đóng băng trong eval/FROZEN.md trước khi "
            "có trường này"
        )
    elif missing:
        errors += [f"{lbl.get('msg_id', '?')}: nhãn thiếu {HOUSEHOLD_KEY}" for lbl in missing]
    homes: dict[str, set] = {}
    for lbl in labels:
        if HOUSEHOLD_KEY not in lbl:
            continue
        mid, home = lbl.get("msg_id", "?"), lbl[HOUSEHOLD_KEY]
        homes.setdefault(str(lbl.get("incident_id")), set()).add(home)
        if home is None:
            if not str(lbl.get("notes") or "").strip():
                errors.append(f"{mid}: {HOUSEHOLD_KEY} rỗng thì notes phải có ghi chú lý do")
        elif not HOUSEHOLD_ID.fullmatch(str(home)):
            errors.append(f"{mid}: {HOUSEHOLD_KEY} sai định dạng (cần dạng S1-H-001)")
    errors += [f"{inc}: một sự vụ có nhiều mã hộ" for inc, found in sorted(homes.items()) if len(found) > 1]


def labels_are_frozen(scn: Path) -> bool:
    """Đúng nội dung ``labels.jsonl`` này (theo xuống dòng LF) có trong sổ đóng băng ``eval/FROZEN.md``."""
    register = scn.parents[2] / "eval" / "FROZEN.md"
    if not register.exists():
        return False
    digest = hashlib.sha256((scn / "labels.jsonl").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    row = f"| data/scenarios/{scn.name}/labels.jsonl | {digest} |"
    return any(line.startswith(row) for line in register.read_text(encoding="utf-8").splitlines())


def check_pii_text(where: str, text: str, errors: list[str]) -> None:
    for digits in find_phones(text):
        if not SYNTHETIC_PHONE.match(digits):
            errors.append(f"{where}: số điện thoại không đúng dạng tổng hợp 0900000xxx: {digits}")
    for m in EMAIL.finditer(text):
        if not m.group().lower().endswith("@example.com"):
            errors.append(f"{where}: email không thuộc @example.com: {m.group()}")
    if SOCIAL_LINK.search(text):
        errors.append(f"{where}: có đường dẫn mạng xã hội")


def scan_messages_pii(msgs: list[dict], labels: list[dict], errors: list[str]) -> None:
    for m in msgs:
        check_pii_text(m.get("msg_id", "?"), json.dumps(m, ensure_ascii=False), errors)
        if HTTP_LINK.search(m.get("text", "")):
            errors.append(f"{m.get('msg_id')}: tin nhắn không được chứa đường dẫn http(s)")
    for lbl in labels:
        check_pii_text(
            f"nhãn {lbl.get('msg_id', '?')}",
            json.dumps(lbl, ensure_ascii=False),
            errors,
        )


def scan_tree_pii(root: Path, errors: list[str]) -> int:
    n = 0
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in PII_SCAN_SUFFIXES:
            n += 1
            text = path.read_text(encoding="utf-8", errors="replace")
            check_pii_text(str(path.relative_to(root.parent)), text, errors)
    return n


def _validate_teams(path: Path, errors: list[str], info: list[str]) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    teams = data.get("teams", []) if isinstance(data, dict) else []
    if not isinstance(data, dict) or data.get("synthetic") is not True:
        errors.append("teams.json: thiếu cờ synthetic=true")
    if not 6 <= len(teams) <= 8:
        errors.append(f"teams.json: cần 6–8 đội, có {len(teams)}")
    ids = set()
    for t in teams:
        name = t.get("name")
        try:
            if uuid.UUID(t["id"]).version != 4:
                errors.append(f"teams.json: id {t['id']} không phải uuid4")
        except (KeyError, ValueError):
            errors.append(f"teams.json: id không hợp lệ {t.get('id')}")
        ids.add(t.get("id"))
        if t.get("mode") not in TEAM_MODES:
            errors.append(f"teams.json: mode sai ở {name}")
        if not isinstance(t.get("capacity"), int) or t["capacity"] < 1:
            errors.append(f"teams.json: capacity sai ở {name}")
        if not isinstance(t.get("skills"), list) or not t["skills"]:
            errors.append(f"teams.json: skills rỗng ở {name}")
        if t.get("status") != "san_sang" or t.get("synthetic") is not True:
            errors.append(f"teams.json: status/synthetic sai ở {name}")
        if not in_bbox(t.get("base_lat", 0), t.get("base_lon", 0)):
            errors.append(f"teams.json: căn cứ ngoài địa bàn ở {name}")
    if len(ids) != len(teams):
        errors.append("teams.json: id trùng")
    info.append(f"teams.json: {len(teams)} đội")


def _validate_zones(path: Path, errors: list[str], info: list[str]) -> list[dict]:
    zones = []
    fc = json.loads(path.read_text(encoding="utf-8"))
    if fc.get("type") != "FeatureCollection":
        errors.append("flood_zones.geojson: phải là FeatureCollection")
    if "synthetic" not in str(fc.get("description", "")).lower():
        errors.append("flood_zones.geojson: thiếu mô tả 'synthetic'")
    seen = set()
    for f in fc.get("features", []):
        p = f.get("properties", {})
        g = f.get("geometry", {})
        zid = p.get("zone_id")
        # minh_hoa_tong_hop: backend hiện bằng chứng là "Vùng ngập minh họa" và không tính vào độ tin cậy
        if p.get("source") != "minh_hoa_tong_hop" or p.get("depth_class") not in DEPTH_CLASSES:
            errors.append(f"flood_zones.geojson: properties sai ở {zid}")
        if zid in seen:
            errors.append(f"flood_zones.geojson: zone_id trùng {zid}")
        seen.add(zid)
        if g.get("type") != "Polygon":
            errors.append(f"flood_zones.geojson: {zid} không phải Polygon")
            continue
        ring = g["coordinates"][0]
        if len(ring) < 4 or ring[0] != ring[-1]:
            errors.append(f"flood_zones.geojson: vòng {zid} chưa khép kín")
        if any(not in_bbox(lat, lon) for lon, lat in ring):
            errors.append(f"flood_zones.geojson: {zid} ngoài địa bàn")
        zones.append(f)
    info.append(f"flood_zones.geojson: {len(zones)} vùng ngập tổng hợp")
    return zones


def _validate_aliases(path: Path, errors: list[str], info: list[str]) -> None:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    cols = list(rows[0].keys()) if rows else []
    if cols[: len(ALIAS_COLUMNS)] != ALIAS_COLUMNS:
        errors.append(f"admin_aliases.csv: cột phải bắt đầu bằng {ALIAS_COLUMNS}")
    for r in rows:
        if not re.fullmatch(r"\d{5}", r.get("ward_code", "")):
            errors.append(f"admin_aliases.csv: ward_code sai ở '{r.get('alias_text')}'")
        if not in_bbox(float(r["lat"]), float(r["lon"])):
            errors.append(f"admin_aliases.csv: tọa độ ngoài địa bàn ở '{r.get('alias_text')}'")
    ok = sum(1 for r in rows if r.get("pkg_parse_ok") == "true")
    units = len({(r["old_ward"], r["old_district"]) for r in rows})
    info.append(
        f"admin_aliases.csv: {len(rows)} biến thể cho {units} đơn vị cũ; "
        f"gói tự phân tích đúng {ok}/{len(rows)}"
    )


def validate_reference(ref: Path, errors: list[str], info: list[str]) -> list[dict]:
    zones: list[dict] = []
    for name, fn in (
        ("teams.json", _validate_teams),
        ("flood_zones.geojson", _validate_zones),
        ("admin_aliases.csv", _validate_aliases),
    ):
        path = ref / name
        if not path.exists():
            errors.append(f"thiếu reference/{name}")
            continue
        result = fn(path, errors, info)
        if name == "flood_zones.geojson":
            zones = result
    return zones


def cross_check_admin(labels: list[dict], errors: list[str], info: list[str]) -> None:
    try:
        from cuunan.geo.ascii_fold import install  # type: ignore

        install()  # vietnamadminunits không dùng Unidecode (GPL, ADR-0007)
        from vietnamadminunits import convert_address  # type: ignore
    except ImportError:
        info.append("vietnamadminunits chưa cài: bỏ qua đối chiếu admin_old -> admin_new")
        return
    cache: dict[str, tuple[str, str]] = {}
    for lbl in labels:
        old = lbl.get("admin_old")
        if not old:
            continue
        if old not in cache:
            r = convert_address(old)
            cache[old] = (f"{r.ward}, {r.province}".lower(), str(r.ward_code))
        new_expected, code = cache[old]
        if (lbl.get("admin_new") or "").lower() != new_expected or lbl.get("ward_code") != code:
            errors.append(
                f"{lbl['msg_id']}: admin_new/ward_code không khớp vietnamadminunits ({new_expected}, {code})"
            )
    info.append(f"đối chiếu vietnamadminunits: {len(cache)} địa chỉ cũ khác nhau, khớp")


# ---------------------------------------------------------------- distribution
PHASES = [
    ("Tối 19/11, 18:00–21:00 (nước bắt đầu lên)", 0, 3 * 3600),
    ("Đêm 19–20/11, 21:00–04:00 (dồn tin, mất điện)", 3 * 3600, 10 * 3600),
    ("Sáng 20/11, 04:00–10:00", 10 * 3600, 16 * 3600),
    ("Ngày 20/11, 10:00–18:00", 16 * 3600, 24 * 3600),
    ("Đêm 20/11 – sáng 21/11, 18:00–06:00", 24 * 3600, 36 * 3600 + 1),
]


def compute_distribution(msgs: list[dict], labels: list[dict]) -> dict:
    lab = {lbl["msg_id"]: lbl for lbl in labels}
    rows = [lab[m["msg_id"]] for m in msgs if m["msg_id"] in lab]
    counts = {
        "trung": sum(1 for r in rows if r["is_duplicate_of"] is not None),
        "khong_dau_teencode": sum(1 for r in rows if {"khong_dau", "teencode"} & set(r["tags"])),
        "ten_cu": sum(1 for r in rows if "ten_cu" in r["tags"]),
        "thieu_vi_tri": sum(1 for r in rows if "thieu_vi_tri" in r["tags"]),
        "sai_loi_thoi": sum(1 for r in rows if r["is_false_or_stale"]),
        "p1": sum(1 for r in rows if r["urgency"] == "P1"),
    }
    phases = [(name, sum(1 for m in msgs if lo <= m["t_offset_s"] < hi)) for name, lo, hi in PHASES]
    return {
        "n": len(msgs),
        "incidents": len({r["incident_id"] for r in rows}),
        "counts": counts,
        "urgency": Counter(r["urgency"] for r in rows),
        "channel": Counter(m["channel"] for m in msgs),
        "sender_kind": Counter(m["sender_kind"] for m in msgs),
        "vulnerable": Counter(v for r in rows for v in r["vulnerable"]),
        "hazards": Counter(h for r in rows for h in r["hazards"]),
        "tags": Counter(t for r in rows for t in r["tags"]),
        "phases": phases,
        "span_s": (msgs[-1]["t_offset_s"] - msgs[0]["t_offset_s"]) if msgs else 0,
        "no_location": sum(1 for r in rows if r["lat"] is None),
        # narrower reading of "trùng": re-reports only, status updates excluded
        "dup_no_updates": sum(
            1 for r in rows if r["is_duplicate_of"] is not None and "cap_nhat_trang_thai" not in r["tags"]
        ),
    }


def pct(x: int, n: int) -> str:
    return f"{100 * x / n:.1f}%".replace(".", ",") if n else "—"


def _fmt_counter(counter: Counter, keys: list[str] | None = None) -> str:
    keys = keys or sorted(counter, key=lambda k: (-counter[k], k))
    return ", ".join(f"{k} {counter.get(k, 0)}" for k in keys)


def render_markdown(dist: dict, n_range: tuple[int, int] | None = None) -> tuple[str, bool]:
    n = dist["n"]
    ok_all = True
    lines = [
        "| Chỉ số | Đếm | Tỷ lệ | Mục tiêu | Kết quả |",
        "|---|---:|---:|---|---|",
    ]
    if n_range:
        ok = n_range[0] <= n <= n_range[1]
        ok_all &= ok
        lines.append(
            f"| Tổng số tin | {n} | — | {n_range[0]}–{n_range[1]} | {'đạt' if ok else 'KHÔNG ĐẠT'} |"
        )
    for key, (label, lo, hi) in TARGETS.items():
        c = dist["counts"][key]
        ok = n > 0 and lo <= c / n <= hi
        ok_all &= ok
        lines.append(
            f"| {label} | {c} | {pct(c, n)} | {int(lo * 100)}–{int(hi * 100)}% | "
            f"{'đạt' if ok else 'KHÔNG ĐẠT'} |"
        )
    for v in REQUIRED_VULNERABLE:
        c = dist["vulnerable"].get(v, 0)
        ok = c > 0
        ok_all &= ok
        lines.append(
            f"| Có nhóm dễ tổn thương `{v}` | {c} | {pct(c, n)} | ≥ 1 tin | {'đạt' if ok else 'KHÔNG ĐẠT'} |"
        )
    span = f"{dist['span_s'] / 3600:.1f}".replace(".", ",")
    lines += [
        "",
        "| Phân bố phụ | Giá trị |",
        "|---|---|",
        f"| Số sự vụ khác nhau (incident_id) | {dist['incidents']} |",
        (
            f"| Tin trùng nếu không tính tin cập nhật trạng thái | "
            f"{dist['dup_no_updates']} ({pct(dist['dup_no_updates'], n)}) |"
        ),
        f"| Mức ưu tiên | {_fmt_counter(dist['urgency'], ['P1', 'P2', 'P3'])} |",
        f"| Kênh | {_fmt_counter(dist['channel'])} |",
        f"| Người gửi | {_fmt_counter(dist['sender_kind'])} |",
        f"| Nhóm dễ tổn thương (số tin nhắc tới) | {_fmt_counter(dist['vulnerable'])} |",
        f"| Hiểm họa (số tin) | {_fmt_counter(dist['hazards'])} |",
        f"| Thẻ (tags) | {_fmt_counter(dist['tags'])} |",
        f"| Tin không xác định được vị trí sự vụ (lat/lon null) | {dist['no_location']} |",
        f"| Khoảng thời gian từ tin đầu đến tin cuối | {span} giờ |",
    ]
    for name, c in dist["phases"]:
        lines.append(f"| Số tin: {name} | {c} |")
    return "\n".join(lines), ok_all


def update_datasheet(path: Path, table: str) -> None:
    text = path.read_text(encoding="utf-8")
    begin, end = "<!-- DIST:BEGIN -->", "<!-- DIST:END -->"
    if begin not in text or end not in text:
        raise SystemExit(f"{path} thiếu marker {begin} / {end}")
    head, rest = text.split(begin, 1)
    _, tail = rest.split(end, 1)
    path.write_text(f"{head}{begin}\n{table}\n{end}{tail}", encoding="utf-8")


def use_scenario_area(meta: dict) -> None:
    """Optional `check` block of scenario.json: area box, old names, time phases. Absent (S1): the defaults above."""
    global BBOX, OLD_NAME_PATTERNS, PHASES
    cfg = meta.get("check") or {}
    if "bbox" in cfg:
        BBOX = tuple(cfg["bbox"])
    if "old_name_patterns" in cfg:
        OLD_NAME_PATTERNS = [re.compile(p) for p in cfg["old_name_patterns"]]
    if "phases" in cfg:
        PHASES = [tuple(p) for p in cfg["phases"]]


# ---------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("scenario_dir", type=Path)
    ap.add_argument("--reference", type=Path, default=None, help="mặc định: <data>/reference")
    ap.add_argument(
        "--update-datasheet",
        action="store_true",
        help="ghi bảng phân bố vào datasheet.md",
    )
    args = ap.parse_args(argv)

    scn: Path = args.scenario_dir.resolve()
    data_root = scn.parents[1]
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []

    meta = {}
    if (scn / "scenario.json").exists():
        meta = json.loads((scn / "scenario.json").read_text(encoding="utf-8"))
    use_scenario_area(meta)
    declared = (meta.get("reference") or {}).get("teams")
    ref = (args.reference or ((scn / declared).parent if declared else data_root / "reference")).resolve()
    duration = meta.get("duration_s")
    n_range = tuple(meta.get("target_message_count", (60, 80)))

    msgs = read_jsonl(scn / "messages.jsonl", errors)
    labels = read_jsonl(scn / "labels.jsonl", errors)
    validate_messages(msgs, errors, duration, scn)
    validate_labels(msgs, labels, errors, warnings)
    if labels:
        check_households(labels, errors, warnings, frozen=labels_are_frozen(scn))
    scan_messages_pii(msgs, labels, errors)
    n_files = scan_tree_pii(data_root, errors)
    info.append(f"quét PII: {n_files} file văn bản dưới {data_root.name}/")
    zones = validate_reference(ref, errors, info)
    cross_check_admin(labels, errors, info)

    # informational: located P1/P2 incidents that fall inside a synthetic flood zone
    if zones and labels:
        rings = [z["geometry"]["coordinates"][0] for z in zones]
        firsts: dict[str, tuple[float, float]] = {}
        for lbl in labels:
            if lbl.get("lat") is not None and lbl.get("urgency") in ("P1", "P2"):
                firsts.setdefault(lbl["incident_id"], (lbl["lat"], lbl["lon"]))
        inside = sum(1 for lat, lon in firsts.values() if any(point_in_ring(lat, lon, r) for r in rings))
        info.append(f"sự vụ P1/P2 có tọa độ nằm trong vùng ngập tổng hợp: {inside}/{len(firsts)}")

    if errors:
        print(f"LỖI ({len(errors)}):")
        for e in errors:
            print("  -", e)
    for w in warnings:
        print("  cảnh báo:", w)
    for i in info:
        print("  thông tin:", i)

    dist_ok = False
    structural = any("nhãn thiếu khóa" in e or "JSON lỗi" in e for e in errors)
    if msgs and labels and not structural:
        dist = compute_distribution(msgs, labels)
        table, dist_ok = render_markdown(dist, n_range)
        print()
        print(table)
        if args.update_datasheet:
            update_datasheet(scn / "datasheet.md", table)
            print(f"\nđã ghi bảng phân bố vào {scn / 'datasheet.md'}")

    passed = not errors and dist_ok
    print(
        f"\nKết quả kiểm tra: {'ĐẠT' if passed else 'CHƯA ĐẠT'} "
        f"({len(errors)} lỗi, phân bố {'đạt' if dist_ok else 'chưa đạt'})"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

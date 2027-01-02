"""Mã Plus Code (Open Location Code) tự cài đặt theo đặc tả công khai.

Người dân hay gửi mã ngắn như ``V7G5+XQ Hòa Thịnh`` thay vì tọa độ. Mã đầy đủ giải trực tiếp;
mã ngắn khôi phục bằng một điểm tham chiếu gần (tâm xã đã giải được từ cùng tin nhắn). Việc kiểm mã ngắn
có thật sự thuộc xã đó không nằm ở ``geo/locate.py``.
Đặc tả: https://github.com/google/open-location-code/blob/main/docs/specification.md
"""

from __future__ import annotations

import re

ALPHABET = "23456789CFGHJMPQRVWX"
SEP = "+"
SEP_POS = 8
PAIR_RES = (20.0, 1.0, 0.05, 0.0025, 0.000125)
GRID_ROWS, GRID_COLS = 5, 4

PLUS_CODE_RE = re.compile(
    r"(?<![0-9A-Za-z])([23456789CFGHJMPQRVWX]{2,8}\+[23456789CFGHJMPQRVWX]{0,3})(?![0-9A-Za-z])", re.I
)


def is_full(code: str) -> bool:
    return code.index(SEP) == SEP_POS


def encode(lat: float, lon: float, length: int = 10) -> str:
    lat = min(max(lat, -90.0), 90.0)
    if lat == 90.0:
        lat -= PAIR_RES[-1] / 2
    lon = ((lon + 180.0) % 360.0) - 180.0
    lat += 90.0
    lon += 180.0
    out = []
    for i in range(min(length, 10) // 2):
        res = PAIR_RES[i]
        d_lat = int(lat // res)
        d_lon = int(lon // res)
        lat -= d_lat * res
        lon -= d_lon * res
        out += [ALPHABET[d_lat], ALPHABET[d_lon]]
    code = "".join(out)
    return code[:SEP_POS] + SEP + code[SEP_POS:]


def decode(code: str) -> tuple[float, float]:
    """Trả về TÂM ô của một mã đầy đủ."""
    code = code.upper()
    if not is_full(code):
        raise ValueError("cần mã đầy đủ (8 ký tự trước dấu +)")
    digits = code.replace(SEP, "").rstrip("0")
    lat, lon = -90.0, -180.0
    lat_res = lon_res = 0.0
    for i in range(0, min(len(digits), 10), 2):
        res = PAIR_RES[i // 2]
        lat += ALPHABET.index(digits[i]) * res
        lon += ALPHABET.index(digits[i + 1]) * res
        lat_res = lon_res = res
    if len(digits) > 10:  # tinh chỉnh lưới 5x4
        lat_res, lon_res = PAIR_RES[-1], PAIR_RES[-1]
        for ch in digits[10:15]:
            lat_res /= GRID_ROWS
            lon_res /= GRID_COLS
            idx = ALPHABET.index(ch)
            lat += (idx // GRID_COLS) * lat_res
            lon += (idx % GRID_COLS) * lon_res
    return lat + lat_res / 2, lon + lon_res / 2


def recover(short_code: str, ref_lat: float, ref_lon: float) -> tuple[float, float]:
    """Khôi phục mã ngắn quanh điểm tham chiếu (thuật toán recoverNearest của đặc tả)."""
    short_code = short_code.upper()
    if is_full(short_code):
        return decode(short_code)
    padding = SEP_POS - short_code.index(SEP)
    resolution = 20.0 ** (2 - padding / 2)
    half = resolution / 2
    lat, lon = decode(encode(ref_lat, ref_lon)[:padding] + short_code)
    if ref_lat + half < lat and lat - resolution >= -90:
        lat -= resolution
    elif ref_lat - half > lat and lat + resolution <= 90:
        lat += resolution
    if ref_lon + half < lon:
        lon -= resolution
    elif ref_lon - half > lon:
        lon += resolution
    return lat, lon


def expand(short_code: str, lat: float, lon: float) -> str:
    """Mã đầy đủ của một mã ngắn đã khôi phục ra (lat, lon); giữ nguyên mọi ký tự người gửi đã ghi.

    Không mã hóa lại từ tọa độ: tọa độ là tâm ô nên mã 11 ký tự sẽ bị cắt còn 10.
    """
    short_code = short_code.upper()
    padding = SEP_POS - short_code.index(SEP)
    return encode(lat, lon)[:padding] + short_code


def recovery_half_window_deg(short_code: str) -> float:
    """Nửa cửa sổ khôi phục (độ): mã ngắn chỉ giải đúng khi điểm thật cách tham chiếu ít hơn số này."""
    if is_full(short_code):
        return float("inf")
    padding = SEP_POS - short_code.index(SEP)
    return 20.0 ** (2 - padding / 2) / 2


def cell_size_deg(code: str) -> tuple[float, float]:
    """Kích thước ô (vĩ độ, kinh độ) của mã, tính cả phần khôi phục từ tham chiếu nếu là mã ngắn."""
    before, after = code.upper().split(SEP)
    digits = len(before.rstrip("0")) if "0" in before else SEP_POS + len(after)
    if digits <= 10:
        res = PAIR_RES[max(digits, 2) // 2 - 1]
        return res, res
    extra = min(digits, 15) - 10
    return PAIR_RES[-1] / GRID_ROWS**extra, PAIR_RES[-1] / GRID_COLS**extra


def _well_formed(code: str) -> bool:
    """Theo đặc tả: số ký tự trước dấu + là số chẵn, và sau dấu + không được đúng một ký tự."""
    before, after = code.split(SEP)
    return len(before) % 2 == 0 and len(after) != 1


def find_plus_code(text: str) -> str | None:
    for m in PLUS_CODE_RE.finditer(text):
        code = m.group(1).upper()
        if _well_formed(code):
            return code
    return None

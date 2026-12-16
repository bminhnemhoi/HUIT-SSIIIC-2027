"""Khôi phục dấu cho cụm từ khóa trong từ điển đóng (F06 GĐ1, T032, AC-F06-15).

Chỉ khôi phục cụm nằm trong từ điển đóng khi ngữ cảnh rõ; chữ nhập nhằng ("ba toi", "nam nay", "hong" đứng riêng)
không bao giờ bị đoán dấu. Mọi cụm trả về đều khớp ``fold(restored) == normalize_for_match(surface)``.
"""

from __future__ import annotations

import re

from cuunan.nlp.normalize import fold, normalize_for_match
from cuunan.nlp.schema import KeyPhrase, KeyPhraseGroup

# Từ điển đóng (cụm có dấu, nhóm). Sắp dài trước để ưu tiên cụm đầy đủ ("bà bầu 8 tháng" trước "bà bầu").
_STATIC_PHRASES: tuple[tuple[str, KeyPhraseGroup], ...] = (
    # Nguy hiểm & mắc kẹt
    ("nước lên tới mái", "nguy_hiem"),
    ("nước lên tới nóc", "nguy_hiem"),
    ("nước ngập tới mái", "nguy_hiem"),
    ("nước ngập tới nóc", "nguy_hiem"),
    ("nước ngập tới cổ", "nguy_hiem"),
    ("nước ngập tới ngực", "nguy_hiem"),
    ("nước ngập tới giường", "nguy_hiem"),
    ("nước ngập nửa nhà", "nguy_hiem"),
    ("mắc kẹt trên mái", "nguy_hiem"),
    ("mắc kẹt trong nhà", "nguy_hiem"),
    ("kẹt trên mái", "nguy_hiem"),
    ("kẹt trong nhà", "nguy_hiem"),
    ("bị nước cuốn", "nguy_hiem"),
    ("sạt lở đất", "nguy_hiem"),
    ("hết nước uống", "nguy_hiem"),
    ("hết đồ ăn", "nguy_hiem"),
    ("nước dâng", "nguy_hiem"),
    ("mắc kẹt", "nguy_hiem"),
    ("sạt lở", "nguy_hiem"),
    ("sập nhà", "nguy_hiem"),
    ("cuốn trôi", "nguy_hiem"),
    ("cấp cứu", "nguy_hiem"),
    ("chuyển dạ", "nguy_hiem"),
    ("vỡ ối", "nguy_hiem"),
    ("khó thở", "nguy_hiem"),
    ("ngất xỉu", "nguy_hiem"),
    ("chảy máu", "nguy_hiem"),
    ("cô lập", "nguy_hiem"),
    ("chia cắt", "nguy_hiem"),
    # Xu hướng nước
    ("nước đang lên nhanh", "xu_huong_nuoc"),
    ("nước đang lên", "xu_huong_nuoc"),
    ("nước lên nhanh", "xu_huong_nuoc"),
    ("nước vẫn lên", "xu_huong_nuoc"),
    ("nước đang rút", "xu_huong_nuoc"),
    ("nước đã rút", "xu_huong_nuoc"),
    ("nước đứng", "xu_huong_nuoc"),
    # Nhóm dễ tổn thương (cụm rõ ngữ cảnh; KHÔNG có "ba", "nam" đứng riêng)
    ("nằm liệt giường", "nhom_de_ton_thuong"),
    ("trẻ sơ sinh", "nhom_de_ton_thuong"),
    ("bà bầu", "nhom_de_ton_thuong"),
    ("thai phụ", "nhom_de_ton_thuong"),
    ("em bé", "nhom_de_ton_thuong"),
    ("trẻ nhỏ", "nhom_de_ton_thuong"),
    ("người già", "nhom_de_ton_thuong"),
    ("bà ngoại", "nhom_de_ton_thuong"),
    ("bà nội", "nhom_de_ton_thuong"),
    ("ông ngoại", "nhom_de_ton_thuong"),
    ("ông nội", "nhom_de_ton_thuong"),
    ("cụ già", "nhom_de_ton_thuong"),
    ("nằm liệt", "nhom_de_ton_thuong"),
    ("liệt giường", "nhom_de_ton_thuong"),
    ("khuyết tật", "nhom_de_ton_thuong"),
    ("tai biến", "nhom_de_ton_thuong"),
    ("tiểu đường", "nhom_de_ton_thuong"),
    ("chạy thận", "nhom_de_ton_thuong"),
    ("bệnh nền", "nhom_de_ton_thuong"),
    ("liệt", "nhom_de_ton_thuong"),
)

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def _folded_tokens(original: str) -> list[tuple[int, int, str]]:
    """Danh sách (start, end, token_da_gap) giữ đúng tọa độ ký tự trong ``original``."""
    out: list[tuple[int, int, str]] = []
    for m in _TOKEN_RE.finditer(original):
        folded = fold(m.group())
        if folded:
            out.append((m.start(), m.end(), folded))
    return out


# Ánh xạ chuỗi từ đã gấp → (cụm có dấu, nhóm)
_PHRASE_MAP: dict[tuple[str, ...], tuple[str, KeyPhraseGroup]] = {
    tuple(fold(restored).split()): (restored, group) for restored, group in _STATIC_PHRASES
}
_MAX_PHRASE_LEN = max(len(k) for k in _PHRASE_MAP)

_AGE_TOKEN = re.compile(r"^(\d{1,3})(?:t|tuoi)$")
_MONTH_TOKEN = re.compile(r"^(\d{1,2})(?:th|thg|thang)$")
_PEOPLE_TOKEN = re.compile(r"^(\d+)(nguoi)$")
_UNIT_WORDS: dict[str, str] = {
    "nguoi": "người",
    "tuoi": "tuổi",
    "thang": "tháng",
}
_ELDER_REL = {
    ("ba", "ngoai"): "bà ngoại",
    ("ba", "noi"): "bà nội",
    ("ong", "ngoai"): "ông ngoại",
    ("ong", "noi"): "ông nội",
}


def _match_age_at(tokens: list[tuple[int, int, str]], i: int) -> tuple[int, str, str] | None:
    """Khớp cụm tuổi/tháng bắt đầu tại ``i`` → (end_token_idx, số, đơn vị có dấu)."""
    tok = tokens[i][2]
    m_age = _AGE_TOKEN.match(tok)
    if m_age:
        return i + 1, m_age.group(1), "tuổi"
    m_mon = _MONTH_TOKEN.match(tok)
    if m_mon:
        return i + 1, m_mon.group(1), "tháng"
    if tok.isdigit() and i + 1 < len(tokens):
        nxt = tokens[i + 1][2]
        if nxt in {"t", "tuoi"}:
            return i + 2, tok, "tuổi"
        if nxt in {"th", "thg", "thang"}:
            return i + 2, tok, "tháng"
    return None


def find_key_phrases(original: str) -> list[KeyPhrase]:
    """Tìm mọi cụm từ khóa không chồng vị trí trong ``original``, sắp theo ``start``."""
    tokens = _folded_tokens(original)
    found: list[KeyPhrase] = []
    i = 0
    n = len(tokens)
    while i < n:
        matched: tuple[int, str, KeyPhraseGroup] | None = None

        # 1. Cụm ghép động có số: "bà bầu 8 tháng", "bà ngoại 80t", "em bé 2th"
        if i + 2 <= n:
            pair = (tokens[i][2], tokens[i + 1][2]) if i + 1 < n else ("", "")
            if pair == ("ba", "bau") and i + 2 < n:
                age = _match_age_at(tokens, i + 2)
                if age and age[2] == "tháng":
                    matched = (age[0], f"bà bầu {age[1]} tháng", "nhom_de_ton_thuong")
            elif pair in _ELDER_REL and i + 2 < n:
                age = _match_age_at(tokens, i + 2)
                if age and age[2] == "tuổi":
                    matched = (age[0], f"{_ELDER_REL[pair]} {age[1]} tuổi", "nhom_de_ton_thuong")
            elif pair == ("em", "be") and i + 2 < n:
                age = _match_age_at(tokens, i + 2)
                if age and age[2] in {"tháng", "tuổi"}:
                    matched = (age[0], f"em bé {age[1]} {age[2]}", "nhom_de_ton_thuong")

        # 2. Cụm tĩnh trong từ điển đóng (ưu tiên cụm dài nhất)
        if matched is None:
            for length in range(min(_MAX_PHRASE_LEN, n - i), 0, -1):
                key = tuple(tokens[k][2] for k in range(i, i + length))
                entry = _PHRASE_MAP.get(key)
                if entry is not None:
                    matched = (i + length, entry[0], entry[1])
                    break

        # 3. Số lượng có đơn vị rõ: "4 người", "80 tuổi", "2 tháng"
        if matched is None:
            tok = tokens[i][2]
            m_ppl = _PEOPLE_TOKEN.match(tok)
            if m_ppl:
                matched = (i + 1, f"{m_ppl.group(1)} người", "so_luong")
            elif tok.isdigit() and i + 1 < n and tokens[i + 1][2] in _UNIT_WORDS:
                matched = (i + 2, f"{tok} {_UNIT_WORDS[tokens[i + 1][2]]}", "so_luong")
            else:
                age = _match_age_at(tokens, i)
                if age is not None:
                    matched = (age[0], f"{age[1]} {age[2]}", "so_luong")

        if matched is not None:
            end_tok, restored, group = matched
            start_pos = tokens[i][0]
            end_pos = tokens[end_tok - 1][1]
            surface = original[start_pos:end_pos]
            if normalize_for_match(restored) == normalize_for_match(surface):
                found.append(
                    KeyPhrase(start=start_pos, end=end_pos, surface=surface, restored=restored, group=group)
                )
                i = end_tok
                continue
        i += 1
    return found

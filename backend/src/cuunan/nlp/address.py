"""Tách đoạn địa chỉ trong văn bản gốc, giữ nguyên tên đơn vị hành chính cũ (F06 GĐ1, T033, AC-F06-16).

F06 chỉ tách đoạn địa chỉ, gắn nhãn cấp (``so_nha``, ``thon``, ``xa``, ``huyen``, ``tinh``) và cờ
``has_old_admin_word``; việc đổi tên cũ sang tên mới và gán tọa độ thuộc F08 (``cuunan.geo``).
"""

from __future__ import annotations

import re

from cuunan.nlp.normalize import fold
from cuunan.nlp.schema import AddressSegment

# Từ khóa mở đầu từng cấp hành chính (dạng gấp không dấu), ưu tiên cụm 3 từ → 2 từ → 1 từ.
_LEVEL_MARKERS: tuple[tuple[tuple[str, ...], str, bool], ...] = (
    (("to", "dan", "pho"), "thon", False),
    (("so", "nha"), "so_nha", False),
    (("nha", "so"), "so_nha", False),
    (("khu", "pho"), "thon", False),
    (("thi", "tran"), "xa", False),
    (("thi", "xa"), "huyen", True),
    (("thanh", "pho"), "tinh", False),
    (("sn",), "so_nha", False),
    (("thon",), "thon", False),
    (("xom",), "thon", False),
    (("ap",), "thon", False),
    (("buon",), "thon", False),
    (("plei",), "thon", False),
    (("lang",), "thon", False),
    (("kp",), "thon", False),
    (("to",), "thon", False),
    (("xa",), "xa", False),
    (("phuong",), "xa", False),
    (("huyen",), "huyen", True),
    (("quan",), "huyen", True),
    (("tinh",), "tinh", False),
)

# Các tỉnh cũ trước sáp nhập 1/7/2025 để gắn cờ ``has_old_admin_word`` (F08 tự giải tên mới).
_OLD_PROVINCES = frozenset(
    {
        "phu yen",
        "binh dinh",
        "quang nam",
        "ninh thuan",
        "binh thuan",
        "kon tum",
        "dak nong",
        "hai duong",
        "ha nam",
        "nam dinh",
        "thai binh",
        "vinh phuc",
        "hoa binh",
        "yen bai",
        "bac giang",
        "bac kan",
        "quang binh",
        "ben tre",
        "tra vinh",
        "soc trang",
        "bac lieu",
        "hau giang",
        "kien giang",
        "tien giang",
        "long an",
        "binh phuoc",
        "binh duong",
        "ba ria vung tau",
    }
)

# Từ báo hiệu hết đoạn địa chỉ, sang phần mô tả tình trạng cứu nạn.
_CLAUSE_STOP = frozenset(
    {
        "nuoc",
        "ngap",
        "lut",
        "lu",
        "dang",
        "bi",
        "mac",
        "ket",
        "cuu",
        "can",
        "co",
        "nha",
        "nhung",
        "pin",
        "goi",
        "sdt",
        "lh",
        "gap",
        "sat",
        "lo",
        "chay",
        "het",
        "da",
        "khong",
        "ko",
        "chua",
    }
)
# Ranh giới vế câu ngắt giữa các đoạn địa chỉ hoàn toàn tách biệt (không ngắt dấu phẩy nối giữa các cấp).
_HARD_BREAK = re.compile(r"[.!?\n;]")
_TOKEN_RE = re.compile(r"[\w/]+", re.UNICODE)
_MAX_VALUE_WORDS = 4


def _match_marker(tokens: list[tuple[int, int, str]], i: int) -> tuple[int, str, bool] | None:
    n = len(tokens)
    for words, level, is_old in _LEVEL_MARKERS:
        k = len(words)
        if i + k <= n and tuple(tokens[i + j][2] for j in range(k)) == words:
            return i + k, level, is_old
    return None


def _has_hard_break(original: str, prev_end: int, next_start: int) -> bool:
    return bool(_HARD_BREAK.search(original[prev_end:next_start]))


def _has_comma(original: str, prev_end: int, next_start: int) -> bool:
    return "," in original[prev_end:next_start]


def find_address_segments(original: str) -> list[AddressSegment]:
    """Tách các đoạn địa chỉ có ít nhất một cấp hành chính hợp lệ, giữ nguyên tọa độ trong ``original``."""
    tokens = [(m.start(), m.end(), fold(m.group())) for m in _TOKEN_RE.finditer(original)]
    n = len(tokens)
    segments: list[AddressSegment] = []
    i = 0
    while i < n:
        marker = _match_marker(tokens, i)
        if marker is None:
            i += 1
            continue
        seg_start = tokens[i][0]
        seg_end = tokens[i][1]
        levels: dict[str, str] = {}
        has_old = False
        cur = i
        while cur < n:
            if cur > i and _has_hard_break(original, tokens[cur - 1][1], tokens[cur][0]):
                break
            m = _match_marker(tokens, cur)
            if m is None:
                break
            val_start_idx, level, is_old = m
            # Đọc phần tên của cấp này (1..4 từ), dừng khi gặp cấp kế tiếp, từ báo vế cứu nạn hoặc dấu ngắt
            val_end_idx = val_start_idx
            while val_end_idx < n and val_end_idx - val_start_idx < _MAX_VALUE_WORDS:
                if val_end_idx > val_start_idx:
                    gap_prev = tokens[val_end_idx - 1][1]
                    gap_next = tokens[val_end_idx][0]
                    if _has_hard_break(original, gap_prev, gap_next) or _has_comma(
                        original, gap_prev, gap_next
                    ):
                        break
                elif val_end_idx > cur and _has_hard_break(
                    original, tokens[val_end_idx - 1][1], tokens[val_end_idx][0]
                ):
                    break
                if _match_marker(tokens, val_end_idx) is not None:
                    break
                if tokens[val_end_idx][2] in _CLAUSE_STOP:
                    break
                val_end_idx += 1
            if val_end_idx == val_start_idx:
                # Từ khóa cấp hành chính đứng không kèm tên (ví dụ "ở xa quá") → không phải địa chỉ
                break
            level_text = original[tokens[val_start_idx][0] : tokens[val_end_idx - 1][1]]
            levels[level] = level_text
            if is_old:
                has_old = True
            seg_end = tokens[val_end_idx - 1][1]
            cur = val_end_idx
            # Nếu sau cấp này có dấu phẩy và kế tiếp KHÔNG phải cấp hành chính nữa → dừng đoạn địa chỉ
            if (
                cur < n
                and _has_comma(original, seg_end, tokens[cur][0])
                and _match_marker(tokens, cur) is None
            ):
                break

        if levels:
            seg_text = original[seg_start:seg_end]
            folded_seg = fold(seg_text)
            if any(p in folded_seg for p in _OLD_PROVINCES):
                has_old = True
            segments.append(
                AddressSegment(
                    start=seg_start,
                    end=seg_end,
                    text=seg_text,
                    levels=levels,
                    has_old_admin_word=has_old,
                )
            )
            i = max(cur, i + 1)
        else:
            i += 1
    return segments


def address_hint(original: str) -> str | None:
    """Trả về đoạn địa chỉ đầu tiên làm gợi ý cho bước vị trí F08 (khi mô hình không tách riêng)."""
    segs = find_address_segments(original)
    return segs[0].text if segs else None

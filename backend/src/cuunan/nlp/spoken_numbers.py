"""Số điện thoại đọc hay gõ từng chữ số thành lời → chữ số (F20 T045, research R7, AC-F20-20).

``redact_phones`` gọi ngay trước khi che: mẫu số điện thoại chỉ bắt chữ số, nên "không chín không …" sẽ lọt vào bản lưu.
Chỉ đổi dãy có dáng một số điện thoại; số người, tuổi, tọa độ, giờ giữ nguyên. Số nằm ở hai lượt lời khác nhau không được
ghép. Chưa nhận cách đọc gộp ("năm số không", "chín mươi").
"""

from __future__ import annotations

import re
import unicodedata

_WORDS = {
    "không": "0",
    "một": "1",
    "mốt": "1",
    "hai": "2",
    "ba": "3",
    "bốn": "4",
    "tư": "4",
    "năm": "5",
    "lăm": "5",
    "sáu": "6",
    "bảy": "7",
    "bẩy": "7",
    "tám": "8",
    "chín": "9",
}
# Tin gõ không dấu: "khong chin khong…"
_WORDS |= {
    "khong": "0",
    "mot": "1",
    "bon": "4",
    "tu": "4",
    "nam": "5",
    "lam": "5",
    "sau": "6",
    "bay": "7",
    "tam": "8",
    "chin": "9",
}
# Cụm chữ số viết lẫn trong lời đọc ("09 không không…"). Số thập phân, giờ và ngày không phải cụm này.
_WRITTEN = r"(?<![\w.,:/])\d{1,4}(?![\w:/]|[.,]\d)"
_TOKEN = re.compile(rf"\b(?:{'|'.join(_WORDS)})\b|{_WRITTEN}", re.IGNORECASE)
_PAUSE = re.compile(r"[ \t]*[,.…\-–]{0,3}[ \t]*")
# Di động, máy bàn (dài trước ngắn), rồi số có mã nước
_PHONE = re.compile(r"0[35789]\d{8}|02\d{9}|02\d{8}|84[35789]\d{8}")
_NO_ZERO = re.compile(r"[35789]\d{8}")  # chín chữ số: bộ nhận dạng hay làm mất tiếng "không" ở đầu
_MIN_SPOKEN = (
    4  # ít nhất chừng này chữ số được đọc thành lời; số viết hẳn bằng chữ số đã có ``redact_phones`` lo
)

_Digit = tuple[str, int, int, bool]  # chữ số, vị trí đầu và cuối trong văn bản, đọc bằng lời


def _runs(text: str) -> list[list[_Digit]]:
    runs: list[list[_Digit]] = []
    end = -1
    for m in _TOKEN.finditer(text):
        word = _WORDS.get(m.group().lower())
        digits: list[_Digit] = (
            [(word, m.start(), m.end(), True)]
            if word
            else [(ch, m.start() + i, m.start() + i + 1, False) for i, ch in enumerate(m.group())]
        )
        if runs and _PAUSE.fullmatch(text, end, m.start()):
            runs[-1].extend(digits)
        else:
            runs.append(digits)
        end = m.end()
    return runs


def digits_from_speech(text: str) -> str:
    """Đổi mỗi số điện thoại đọc bằng lời thành chữ số liền nhau; phần còn lại của văn bản không đổi."""
    text = unicodedata.normalize("NFC", text)
    out, done = "", 0
    for run in _runs(text):
        said = "".join(d[0] for d in run)
        phones = [(m.start(), m.end(), m.group()) for m in _PHONE.finditer(said)]
        if not phones and _NO_ZERO.fullmatch(said):
            phones = [(0, len(said), f"0{said}")]
        for first, last, number in phones:
            if sum(d[3] for d in run[first:last]) < _MIN_SPOKEN:
                continue
            out += text[done : run[first][1]] + number
            done = run[last - 1][2]
    return out + text[done:]

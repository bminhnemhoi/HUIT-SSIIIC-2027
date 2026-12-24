"""Dấu hiệu sắp sạt lở phía trên chỗ có người ở: vết nứt, đồi núi kêu, nước suối đục bất thường, đất đá lăn xuống.

Chưa ai bị vùi nên không phải P1, nhưng người ở dưới phải được đưa đi trong vài giờ: ít nhất P2 (``triage/scoring.py``). Chỉ
tính khi tin nói có nhà, có người ở đó và đang xảy ra; lời dặn, lời cảnh báo chung, tiếng sấm, tiếng máy thì không. Đọc trên
bản gốc NFC chữ thường, nhận cả từ gõ không dấu: "đồi" và "đội", "nứt" và "nút" cùng dạng gấp.
"""

from __future__ import annotations

import re

from cuunan.nlp.normalize import fold

_SLOPE = r"(?:đồi|doi|núi|nui|sườn|suon|dốc|ta\s*luy|vách|vach|khe|suối|suoi)"
_GROUND = rf"(?:{_SLOPE}|đất|dat|nền|nen|vườn|vuon)"
_NOISE = (
    r"(?:ầm\s*ầm|am\s+am|ì\s*ầm|i\s+am|ùng\s+ục|ung\s+uc|rền|rung\s+(?:chuyển|chuyen|lắc|lac|rinh)"
    r"|lụp\s+bụp|lục\s+bục|lộp\s+độp|răng\s+rắc|nổ\s+(?:lớn|to|ầm)|no\s+(?:lon|to|am))"
)
_MUD = r"(?:(?:đục|đỏ|duc|do|vàng|vang)\s+(?:ngầu|ngau|quánh|quanh|khè|khe)|đặc\s+bùn|dac\s+bun|toàn\s+bùn|toan\s+bun|đổi\s+màu|doi\s+mau)"
_SIGNS = re.compile(
    "|".join(
        (
            rf"\b{_GROUND}(?:\s+\w+){{0,5}}\s+(?:nứt|nut)\b|\b(?:nứt|nut)(?:\s+\w+){{0,5}}\s+{_GROUND}\b",
            rf"\b(?:{_SLOPE}|đất|dat)(?:\s+\w+){{0,4}}\s+{_NOISE}|\b{_NOISE}(?:\s+\w+){{0,4}}\s+{_SLOPE}\b",
            rf"\b{_SLOPE}(?:\s+\w+){{0,5}}\s+{_MUD}\b|\b{_MUD}(?:\s+\w+){{0,3}}\s+(?:trên|tren|từ|tu)\s+{_SLOPE}\b",
            r"\b(?:suối|suoi)(?:\s+\w+){0,3}\s+(?:bỗng|tự\s+nhiên|đột\s+ngột|bong|tu\s+nhien|dot\s+ngot)(?:\s+\w+){0,2}\s+(?:cạn|can)\b",
            r"\b(?:đất|bùn)(?:\s+\w+){0,2}\s+chảy\s+xuống\b",
            # "sạt chắn đường" là báo đường
            r"\b(?:ta\s*luy|sườn|suon|vách|vach|đồi)(?:\s+\w+){0,4}\s+(?:sụt|sạt|sut|sat)\b(?!(?:\s+\w+){0,3}\s+(?:đường|duong|đèo)\b)",
            r"\b(?:đất|đá|dat|da)(?:\s+\w+){0,2}\s+(?:lăn|lan|rơi|roi|rớt|rot|tuôn|tuon)(?:\s+\w+){0,3}\s+(?:xuống|xuong)"
            r"(?:\s+\w+){0,2}\s+(?:nhà|nha|vườn|vuon|bếp|bep)\b",
            r"\b(?:ta\s*luy|sườn|suon|vách|vach|đồi|núi)(?:\s+\w+){0,4}\s+(?:phình|phinh|nghiêng|nghieng|lún|lun|trượt|truot|xệ)\b",
        )
    )
)
_OTHER_NOISE = re.compile(
    r"\b(?:sấm|sét|máy(?! nhà)|mìn|loa|pháo|trực\s+thăng|sam|tieng\s+may|may\s+(?:no|xuc|bay|cay)|phao|truc\s+thang)\b"
)
_SOMEONE_LIVES_THERE = re.compile(
    r"\b(nha|xom|lang|gia dinh|ho dan|\d+ ho|nguoi|ca (ban|thon)|ban (minh|em|con|toi|tui)|dan (ban|lang|o|con)|tui em|chung (toi|em))\b"
)
_NOT_AT_A_HOME_NOW = re.compile(
    r"\bdau hieu (sap|cua|nhan biet|bao truoc|truoc)\b|\b(cac|nhung|mot so) dau hieu\b|\bcanh bao (sat lo|nguoi dan|ba con|lu)\b"
    r"|\b(neu|khi|luc nao|he) (nghe|thay|co|phat hien)\b|\b(tuyen truyen|huong dan|du bao|dien tap)\b"
    r"|\b(da|duoc) (duoc )?(lap|xu ly|gia co|khac phuc)\b|\b(khong|chua) (thay|co|con)( \w+)? nut\b"
)


def landslide_signs(orig: str) -> bool:
    """``orig``: bản NFC chữ thường của tin."""
    if not any(_SIGNS.search(c) and not _OTHER_NOISE.search(c) for c in re.split(r"[,.;!?\n]+", orig)):
        return False
    t = fold(orig)
    return bool(_SOMEONE_LIVES_THERE.search(t)) and not _NOT_AT_A_HOME_NOW.search(t)

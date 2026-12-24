"""Người không thở, hoặc lay gọi không tỉnh: cấp cứu, dù tin chỉ có vài chữ.

Đọc trên bản gốc NFC chữ thường, vì dạng gấp trùng với chuyện khác: "không tỉnh" và "không tính", "không dậy" và "không
dạy", "hết thở" và "hết thợ". Từ gõ không dấu chỉ nhận khi hết ý ở đó hoặc đi với "lại", "nữa", "rồi".
"""

from __future__ import annotations

import re

_NOT = r"(?:không|chưa|chẳng|hông|khong|chua|chang)"
# Hết ý: hết câu, hết vế, hoặc sang địa chỉ, lời gọi. "ba khong tinh tien", "khong tho sua dien" còn nói tiếp chuyện khác.
_END = (
    r"(?=\s*(?:[.,;:!?\n]|$)|\s+(?:nữa|nua|rồi|roi|luôn|luon|từ|tu|cứu|cuu|giúp|giup|xã|xa|thôn|thon|ấp|ap|xóm|xom)\b"
    r"|\s+(?:lại|lai)\b(?!\s+(?:tiền|tien)))"
)
_NOT_BREATHING = re.compile(
    r"\b(?:không|chẳng)\s+(?:còn\s+)?thở\b(?!\s+(?:phào|than|dài|gấp|dốc|rít|mạnh|khò|hổn))"
    rf"|\b(?:khong|chang)\s+(?:con\s+)?tho{_END}|\bhết\s+thở\b(?!\s+than)|\bhet\s+tho{_END}"
)
_PERSON = (
    r"\b(?:ông|bà|ba|má|mẹ|bố|cha|vợ|chồng|cụ|chú|bác|cô|dì|anh|chị|em|cháu|con|bé|người|nội|ngoại|nó"
    r"|ong|me|bo|vo|chong|cu|chu|bac|co|di|chi|chau|be|nguoi|noi|ngoai)\b"
)
_NOT_AWAKE = re.compile(rf"{_PERSON}(?:\s+\w+){{0,3}}\s+{_NOT}\s+(?:thấy\s+|thay\s+)?(?:tỉnh|tinh){_END}")
_CANNOT_WAKE = re.compile(
    rf"\b(?:lay|gọi|goi|kêu|keu|đánh\s+thức|danh\s+thuc)(?:\s+\w+){{0,5}}\s+{_NOT}\s+(?:chịu\s+|thấy\s+)?(?:tỉnh|tinh|dậy|day)"
    rf"(?:\s+(?:được|duoc|nổi|noi))?{_END}"
)
# Lời dặn chung, chưa có ai như vậy
_ADVICE = re.compile(
    r"\b(?:nếu|neu|trường\s+hợp|truong\s+hop|hướng\s+dẫn|huong\s+dan|tập\s+huấn|tap\s+huan)\b"
)
_SENTENCE = re.compile(r"[.;!?\n]+")

# Nói vui, nói quá: thở không nổi vì cười, vì coi đá banh. "cuoi xom" là cuối xóm.
_BREATH = (
    r"(?:(?:không|chưa|khong)\s+(?:kịp\s+)?(?:thở|tho)|(?:ngộp|ngưng|nghẹt|ngop|ngung|nghet)\s+(?:thở|tho))"
)
BREATHLESS_FOR_FUN = re.compile(
    rf"\b(?:cười|cuoi(?!\s+(?:xom|thon|ap|duong|ngo|hem|nam|tuan)\b)|(?:coi|xem)\s+(?:phim|đá\s+banh|bóng\s+đá))(?:\s+\w+){{0,4}}?\s+{_BREATH}(?:\s+(?:nổi|được|noi|duoc)\b)?"
    rf"|\b{_BREATH}(?:\s+(?:nổi|được|luôn|noi|duoc|luon))*\s+(?:vì|do|tại|khi|vi|tai)\s+(?:\w+\s+)?(?:cười|cuoi|coi|xem)\b"
)


def unresponsive(orig: str) -> bool:
    """``orig``: bản NFC chữ thường của tin hoặc của một vế."""
    text = BREATHLESS_FOR_FUN.sub(" ", orig)
    return any(
        (_NOT_BREATHING.search(s) or _NOT_AWAKE.search(s) or _CANNOT_WAKE.search(s)) and not _ADVICE.search(s)
        for s in _SENTENCE.split(text)
    )

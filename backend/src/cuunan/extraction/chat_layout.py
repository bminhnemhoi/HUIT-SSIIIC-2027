"""Đưa cách ngắt câu kiểu nhắn tin về dấu câu thường trước khi bộ quy tắc đọc (F07).

Nhiều luật xét từng vế, và vế được cắt ở dấu chấm, dấu phẩy. Người nhắn tin thì ngắt bằng gạch ngang, xuống dòng hay biểu tượng
mặt khóc, hoặc viết liền lời cảm ơn vào sau câu báo. Nghĩa không đổi nên mức cũng không được đổi: ``tests/test_same_meaning.py``.
"""

from __future__ import annotations

import re
import unicodedata

from cuunan.nlp.normalize import fold

# " - " giữa hai vế. Giữa hai số ("3 - 4 người", "0900 - 000") là khoảng hay số điện thoại, để nguyên.
_DASH = re.compile(r"(?<=[^\W\d_])[^\S\n]+[-–—]+[^\S\n]+(?=[^\W\d_])")
_LINE = re.compile(r"(?<=[^\s.,;:!?…])[^\S\n]*\n[^\S\n]*(?=[^\W_])")
_WHO = r"(?:em|e|cháu|con|tôi|tui|mình|gia đình|nhà em|chau|toi|minh)"
_THANKS = re.compile(
    rf"(?<=\w)[^\S\n]+(?=(?:(?:{_WHO}\s+)(?:xin\s+|chân thành\s+|chan thanh\s+)*|xin\s+|chân thành\s+)(?:cảm|cám|cam|đội|doi)\s+(?:ơn|on)\b)",
    re.IGNORECASE,
)
# "mẹ hết thuốc, mệt 0900…": số để lại sau câu báo. Sau "gọi", "số" thì số thuộc về câu
_PHONE = re.compile(
    r"(?=\s)(?<=\w)(?<!gọi)(?<!goi)(?<!số)(?<!so)(?<!đt)(?<!dt)(?<!zalo)(?<!hệ)(?<!he)(?<!lh)(?<!máy)(?<!may)[^\S\n]+(?=0\d{8,10}\b)",
    re.IGNORECASE,
)
# "chẳng hạn", "chẳng qua" không phải lời phủ định; "chang" không dấu còn là "chàng", "chặng"
_NOT = re.compile(
    r"\bchẳng\b(?!\s+(?:hạn|qua|những)\b)|\bchang\b(?=\s+(?:con|co|biet|duoc|dc|thay|ai|noi|an|uong|tho|tinh|day|thua|the|kip|ra|di)\b)",
    re.IGNORECASE,
)
_WATER = re.compile(r"\bnc\b", re.IGNORECASE)


def _is_picture(ch: str) -> bool:
    return (unicodedata.category(ch) in ("So", "Sk", "Cs") and ch != "°") or ch in "\ufe0f\u200d"


def usual_breaks(text: str) -> str:
    if not text.isascii():
        text = "".join(" " if _is_picture(ch) else ch for ch in text).strip()
    text = _LINE.sub(_stop, _DASH.sub(_stop, text))
    text = _PHONE.sub(", ", _THANKS.sub(", ", text))
    text = _NOT.sub(_plain_not, text)
    if _WATER.search(text) is None:
        return text
    return "".join(_WATER.sub("nuoc" if run.isascii() else "nước", run) for run in typed_runs(text))


# Dòng bị ngắt giữa câu vì hết chỗ ("hết⏎ôxy rồi", "nuoc ngap k⏎ra duoc"): từ cuối dòng còn cần bổ ngữ. So theo chữ đã gõ, vì "cửa" và
# "của" cùng dạng gấp mà "nhà thuốc đóng cửa⏎hết insulin" là hai vế.
_UNFINISHED = frozenset(
    {
        "không",
        "chưa",
        "của",
        "cho",
        "với",
        "là",
        "bị",
        "đang",
        "đã",
        "sẽ",
        "tại",
        "và",
        "hay",
        "hoặc",
        "rất",
        "những",
        "mỗi",
        "ko",
        "k",
        "hông",
        "hổng",
        "khong",
        "chua",
        "bi",
        "voi",
        "dang",
        "se",
        "hoac",
        "rat",
        "nhung",
        "va",
        "hong",
    }
)
_RUN_OUT = re.compile(
    r"(?:hết|het|thiếu|thieu)\s*\n\s*(?:[oô]xy|[oô]xi|insulin|thuốc|thuoc|gạo|gao|sữa|sua|pin)\b",
    re.IGNORECASE,
)


def _stop(m: re.Match[str]) -> str:
    """Sau chỗ ngắt viết hoa thì là câu mới. "Hòa Thành - Phú Yên" là tên ghép: từ đứng trước cũng viết hoa."""
    last = m.string[: m.start()].split()[-1]
    if m.string[m.end()].isupper():
        return ", " if last[0].isupper() else ". "
    wrapped = last.lower() in _UNFINISHED or _RUN_OUT.match(m.string, m.start() - len(last))
    return " " if wrapped and "\n" in m.group() else ", "


def _plain_not(m: re.Match[str]) -> str:
    return "khong" if m.group().isascii() else "không"


# ---- tin nửa có dấu nửa không: địa chỉ chọn từ danh sách đứng cạnh lời gõ không dấu. Dạng không dấu mơ hồ ("con" là "còn" hay
# "con") phải đọc theo cách gõ của chính câu đó, không theo cả tin.
_CLAUSE = re.compile(r"[^.,;:!?…\n]+[.,;:!?…\n]*|[.,;:!?…\n]+")
# Tiếng tận cùng bằng c, ch, p, t luôn mang dấu sắc hay nặng, còn "ie", "uo" luôn là "iê", "ươ", "uô": viết trần là gõ thiếu dấu.
_UNMARKED = re.compile(
    r"\b(?:(?:[bcdghklmnprstvx]|ch|gh|gi|kh|ng|ngh|nh|ph|qu|th|tr)?(?:(?:a|e|i|o|u|y|oa|oe|ua|ue|uy)(?:ch|c|p|t)|(?:ie|ye|uo|uye)(?:ng|[cimnptu]))"
    r"|khong|nha|roi|cuu|bi|me|voi|toi|chang|benh|dang|gio|deu|troi|dau|phoi|tren|len|nghen|cung|cua|ngoai|binh|tho)\b",
    re.IGNORECASE,
)


_LETTERS = re.compile(r"[a-z]+", re.IGNORECASE)


def typed_runs(text: str) -> list[str]:
    """``text`` chữ thường, cắt thành các đoạn cùng kiểu gõ; ghép lại đúng bằng ``text``. Tin một kiểu thì trả một đoạn."""
    if text.isascii():
        return [text]
    clauses = _CLAUSE.findall(text)
    kinds = [None if c.isascii() else False for c in clauses]
    for i, clause in enumerate(clauses):
        if kinds[i] is None:
            hits, words = len(_UNMARKED.findall(clause)), len(_LETTERS.findall(clause))
            # khoảng một phần tư số tiếng Việt không mang dấu, nên năm tiếng liền không dấu nào gần như chắc là gõ thiếu dấu
            kinds[i] = True if hits > 1 or words > 4 or (hits and words > 3) else None
    if True not in kinds:
        return [text]
    runs: list[str] = []
    last = next(k for k in kinds if k is not None)
    for clause, kind in zip(clauses, kinds, strict=True):
        now = last if kind is None else kind  # vế ngắn không rõ kiểu gõ thì theo vế trước
        if runs and now == last:
            runs[-1] += clause
        else:
            runs.append(clause)
        last = now
    return runs


# ---- tin viết liền, không dấu câu nào. Cả tin thành một vế thì một cụm "trước giờ", "khỏi lo" gạt luôn chỗ đang nguy. Chèn dấu
# phẩy trước từ mở vế mới; chỉ dùng cho lượt đọc thứ hai (``rules.analyse``), nên chèn nhầm không làm mất gì của lượt đầu.
_LONG = 8  # số từ
_PUNCTUATED = re.compile(r"[.,;:!?…\n]\s*\w")
_KIN = r"(?:ong|ba|cu|me|ma|cha|bo|noi|ngoai|chong|vo|anh|chi|em|chau|con|bac|chu|co|di|cau|thang|be|dua)"
_OPENS = re.compile(
    r"\b(?:truoc gio|bay gio|hien gio|toi gio|gio(?! (?:do|te|to|ma)\b)|hoi (?:nay|chieu|toi|sang|khuya)|luc nay|hom (?:qua|kia|truoc)|sang nay|toi qua"
    r"|nhung|ai ngo|co (?:nguoi|ai|\d+ nguoi)|mau (?:phun|chay|ra|uot|tuon)|dang (?:noi|kho|bi|co|sot|chay|tho)"
    r"|(?:xa|thon|xom|ap) \w+ \w+$|tong dai|mot bac si|may anh"
    rf"|{_KIN} (?:(?:em|toi|tui|minh|chau|con|noi|ngoai|lon|nho|ut|hai|ba|tu|nam|sau|bay|tam) )?(?:bi|con|dang|o|dau|nam|khong|van|moi|te|het|kho|sot|ngat|xiu|sap|chua)\b)"
)
# Từ đứng trước còn cần bổ ngữ ("đè vợ tôi", "ở nhà bà nội") thì chưa hết vế
_HOLDS = re.compile(
    r"(?:^|\b(?:cua|cho|voi|la|bi|cuu|dua|cho|goi|keu|bao|noi|o|tai|trong|ben|tren|duoi|ca|nha|hang xom|de|cuon|can|dam|dung|thay|nho|xin|giup|don|hoi"
    r"|tu|den|toi|luc|khi|neu|hay|hoac|va|do|moi|hai|ba|bon|may|nhung|mot|\d+|thi|ma|roi ma|vi|nen|xe|ghe|con|cha|chang|khong|chua))$"
)


_OPENERS = frozenset(
    {
        "trước",
        "bây",
        "hiện",
        "tới",
        "giờ",
        "hồi",
        "lúc",
        "hôm",
        "sáng",
        "tối",
        "có",
        "máu",
        "đang",
        "xã",
        "xóm",
        "ấp",
        "tổng",
        "một",
        "mấy",
        "ông",
        "bà",
        "cụ",
        "mẹ",
        "má",
        "mạ",
        "cha",
        "bố",
        "nội",
        "ngoại",
        "chồng",
        "vợ",
        "chị",
        "cháu",
        "bác",
        "chú",
        "cô",
        "dì",
        "cậu",
        "thằng",
        "bé",
        "đứa",
    }
)


def with_guessed_breaks(text: str) -> str:
    """Tin dài không có dấu câu nào ở giữa: thêm dấu phẩy trước các từ mở vế. Tin khác trả nguyên văn."""
    words = text.split()
    if len(words) < _LONG or _PUNCTUATED.search(text):
        return text
    line = " ".join(map(fold, words))
    for m in _OPENS.finditer(line):
        at = line.count(" ", 0, m.start())
        opener = words[at].lower()
        if not opener.isascii() and opener not in _OPENERS:  # "cơn đau" gấp lại cũng là "con đau"
            continue
        if at >= 2 and not _HOLDS.search(line[: m.start()].rstrip()):
            words[at - 1] += ","
    return " ".join(words)

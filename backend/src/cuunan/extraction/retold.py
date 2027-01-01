"""Đưa lời kể động từ trước về trật tự mà bộ luật đã hiểu, trước khi dò dấu hiệu nguy hiểm.

Các luật trong ``rules.py``, ``scenes.py``, ``medical.py`` đọc tốt câu kể người trước: "mẹ em bị điện giật", "mẹ em bị nước cuốn". Dân
cũng kể động từ trước, chen chữ đệm, hay nói tắt: "điện giật mẹ em rồi", "nước cuốn luôn mẹ em", "mẹ em té sông", "lớp học sập". Thêm
từng cách nói vào từng luật thì mỗi luật lại hở một chỗ khác, nên câu được xếp lại ở đây, một chỗ. Mọi chốt chặn của luật (chuyện đã
qua, giả định, tin chung) vẫn làm việc trên câu đã xếp lại.

Chạy sau ``people.common_people``, nên người hay được gọi là "mẹ em", "cháu bé", "hai người". Chỉ dùng để dò nguy hiểm.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from cuunan.nlp.normalize import fold

_COUNT = r"(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|mấy|nhiều|có)"
_MINE = r"(?: (?:của|nhà))?(?: (?:em|tôi|toi|tui|mình|cháu))\b"
_END = r"(?= (?:rồi|mất|luôn|đi)\b|\s*(?:[,.;:!?…\n]|$))"
# Người đứng sau động từ: có số đếm, có chữ "em/tôi", hoặc đứng cuối vế. "Nước cuốn bà cụ", "cuốn hai người", không phải "cuốn con bò".
_WHO = (
    rf"(?:(?:{_COUNT} )?(?:người(?! (?:ta|nào|giúp|quen|lạ|yêu|phụ|mua|sửa|cho|dân tộc)\b)|cháu bé|em bé|cháu|em trai|em gái|con trai|con gái|con rể|con dâu|mẹ con|bà cháu|cha con)"
    rf"(?:{_MINE})?|{_COUNT} (?:em|đứa|cụ|ông|bà|anh|chị)\b|(?:ông|bà)(?: (?:nội|ngoại|cụ|già))(?:{_MINE})?|(?:cụ|ông|bà) (?:ông|bà|cụ)\b"
    rf"|(?:ông|bà|ba|bố|cha|mẹ|má|mạ|tía|vợ|chồng|con|anh|chị|cụ|bé)(?:{_MINE}|{_END})|(?:ông|bà|cụ|anh|chị|bé|thằng) (?!đó|này|kia|nào|ơi)\w+{_END})"
)
_WATER = r"(?:nước|lũ|sóng|dòng nước|dòng lũ|nước lũ|lũ quét|lũ ống)"
_FILL = r"(?: (?:trôi|đi|mất|luôn|phăng|theo|sạch|hết|bay|cả|trúng|phải|lên|nhầm|ngay|vô|vào))"
_CLAUSE = r"(?:(?<=[,.;:!?…\n])\s*|^\s*)"
_CHANNEL = r"(?:sông|suối|mương|kênh|rạch|cống|giếng|ao|hồ|biển|hố ga|hố|vực)"
_PLACE = r"(?:nhà trẻ|nhà văn hóa|nhà kho|trường học|trường mầm non|trường(?! hợp)|lớp học|phòng học|trạm y tế|trạm xá|xưởng|kiốt|quán)"


@dataclass(frozen=True, slots=True)
class _Rule:
    needs: tuple[str, ...]  # không có chữ nào trong đây thì khỏi dò: rẻ hơn nhiều so với chạy mẫu
    rx: re.Pattern[str]
    into: str


def _rule(
    needs: str, pattern: str, into: str, *, plain: str | None = "", plain_into: str = ""
) -> tuple[_Rule, _Rule | None]:
    """Mẫu có dấu và mẫu cho tin gõ không dấu. ``plain=None``: bỏ dấu thì mơ hồ, chỉ đọc khi có dấu."""
    words = tuple(needs.split("|"))
    accented = _Rule(words, re.compile(pattern), into)
    if plain is None:
        return accented, None
    return accented, _Rule(
        tuple(map(fold, words)), re.compile(_bare(plain or pattern)), _bare(plain_into or into)
    )


def _bare(pattern: str) -> str:
    """Bỏ dấu một mẫu, giữ nguyên khoảng trắng và ký hiệu của biểu thức."""
    return "".join(c if c in " \n" or not c.isalpha() else fold(c) if not c.isascii() else c for c in pattern)


_RULES = [
    # ---- nước cuốn
    _rule("cuốn", rf"\b({_WATER})(?: (?:chảy|dâng|về|lên)?(?: ?(?:mạnh|xiết|lớn|nhanh|dữ))?)? cuốn{_FILL}* (?={_WHO})", r"\1 cuốn "),
    _rule("lôi|kéo|hút|nhấn|dìm", rf"\b({_WATER})(?: (?:chảy )?(?:mạnh|xiết|lớn|dữ))? (?:lôi|kéo|hút|nhấn|dìm)(?: chìm)? ({_WHO})(?= (?:đi|ra|xuống|trôi|mất|rồi))", r"\1 cuốn \2"),
    _rule("cuốn", rf"({_CLAUSE})cuốn{_FILL}+ (?={_WHO})", r"\1nước cuốn "),
    _rule("trôi", rf"({_CLAUSE})trôi(?: mất| luôn)* ({_WHO})(?= rồi| mất| luôn|\s*(?:[,.;!?…\n]|$))", r"\1nước cuốn \2",
          plain=rf"({_CLAUSE})trôi mất(?: luôn)? ({_WHO})(?= rồi| luôn|\s*(?:[,.;!?…\n]|$))"),
    _rule("trôi", rf"\b({_WHO})(?: bị)? trôi mất(?= rồi|\s*(?:[,.;!?…\n]|$))", r"\1 bị nước cuốn"),
    _rule("dìm|nhấn|lôi|kéo|hút|nuốt", rf"\bbị ({_WATER}) (?:dìm|nhấn chìm|lôi|kéo|hút|nuốt)\b(?: (?:chìm|đi|xuống|ra))?", r"bị \1 cuốn"),
    _rule("trôi|cuốn", rf"\b(?:ghe|xuồng|thuyền|xe|bè)(?: \w+)? (?:chở|có) ({_WHO}) (?:bị )?(?:trôi|cuốn)(?: mất| đi)?\b", r"xe chở \1 bị nước cuốn"),
    _rule("cuốn|trôi", rf"\b({_WHO}) (?:còn |đang )?(?:ngồi |kẹt |ở )?(?:trong|trên) (?:xe|ghe|xuồng)(?: \w+)? bị (?:nước |lũ )?(?:cuốn|trôi)", r"xe chở \1 bị nước cuốn"),
    # ---- rơi xuống nước, lặn không lên
    _rule("té|ngã|rớt|rơi|lọt", rf"\b({_WHO})((?: \w+)?) (?:té|ngã|rớt|rơi|lọt) ({_CHANNEL})\b", r"\1\2 té xuống \3"),
    _rule("chân", rf"\b({_WHO})((?: \w+)?) (?:sẩy|sảy|hụt|trượt|trật) chân (?:té |rớt |ngã )?(?:xuống|vô|vào) (?={_CHANNEL}|nước)", r"\1\2 té xuống "),
    _rule("thấy lên|thấy nổi|thấy trồi", rf"\b({_WHO})((?: \w+){{0,2}}) (?:nhảy|lặn|rớt|té|rơi|tắm|bơi|hụp)((?: \w+){{0,4}}) (?:không|chưa|chẳng|hổng) thấy (?:lên|nổi|trồi)\b", r"\1\2 bị đuối nước\3 không thấy lên"),
    _rule("đuối nước", rf"\b({_WHO}) đuối nước\b", r"\1 bị đuối nước"),
    # ---- sập, đè, vùi
    _rule("sập|đổ", rf"\b{_PLACE}(?: bị| đã| vừa| mới)?(?: đổ)? (?:sập|đổ sập)\b(?! (?:hồi|năm|tiệm))", "nhà bị sập"),
    _rule("sập", rf"\bsập (?:{_PLACE}|nhà)\b", "nhà bị sập",
          plain=rf"\bsập (?:{_PLACE}|nhà)(?=,? [^.!?\n]{{0,40}}\b(?:trong|kẹt|đè)\b)"),
    _rule("vùi|lấp|chôn|đè", rf"\b(sạt lở(?: đất)?|đất đá|đất lở|đất sạt|lở đất|lở núi|núi lở|bùn đất)(?: (?:tràn|ập|xuống|vô|vào|nhà))*(?: đã| vừa)? (?:vùi|lấp|chôn|đè)(?: lấp| vùi)?{_FILL}* ({_WHO})", r"\1 làm \2 bị đất vùi lấp"),
    _rule("đất tràn|đất ập|bùn tràn", rf"\b(?:đất|bùn) (?:tràn|ập)(?: (?:xuống|vô|vào|nhà))* (?:đè|vùi|lấp)(?: lấp)?{_FILL}* ({_WHO})", r"sạt lở làm \1 bị đất vùi lấp"),
    _rule("đè", rf"\b((?:nhà|tường|vách|trần|mái|cột|cây|giàn giáo)(?: \w+)?(?: bị)?(?: đổ| sập| ngã| gãy)*) đè{_FILL}* ({_WHO})", r"\1 làm \2 bị tường đè",
          plain=rf"\b(nhà(?: bị| do)?(?: do)?) sập đè{_FILL}* ({_WHO}){_END}"),
    _rule("nhà sập đè|nhà đổ đè", rf"\b({_WHO}) bị nhà (?:sập|đổ) đè", r"\1 bị tường đè"),
    _rule("bị sạt lở", rf"\b({_WHO}) bị sạt lở (?:đất )?(?:vùi|đè|chôn|lấp)(?: lấp)?", r"\1 bị đất vùi lấp"),
    _rule("vùi", rf"({_CLAUSE})vùi(?: lấp)?(?: mất| luôn)* ({_WHO}|cả nhà(?:{_MINE})?)(?= rồi|\s*(?:[,.;!?…\n]|$))", r"\1\2 bị đất vùi lấp",
          plain=rf"({_CLAUSE})vùi (?:lấp |mất )+({_WHO}|cả nhà(?:{_MINE})?)(?= rồi|\s*(?:[,.;!?…\n]|$))"),
    _rule("đất sập|núi sập", rf"\b(?:đất|núi) sập (?:xuống|vô|vào|trúng)( nhà[^,.;]{{0,12}}),? ({_WHO}) (?:còn|đang|bị|kẹt)", r"sạt lở vùi\1, \2 kẹt"),
    # ---- mất tích
    _rule("mất tích", rf"\bmất tích ({_WHO})", r"\1 bị mất tích", plain=None),
    _rule("tìm", rf"\b(?:không|chưa|chẳng) tìm (?:thấy|ra|được) ((?:{_COUNT} )(?:người|cháu bé|cháu|đứa|mẹ con)|cháu bé|mẹ em|em bé)\b(?: đâu)?", r"\1 bị mất tích"),
    _rule("thấy", r"\b(?:tìm )?(?:không|chưa|chẳng) thấy ((?:\d+|hai|ba|bốn|một|mấy) (?:người|cháu bé|cháu|đứa|mẹ con)) (?:đâu|về)\b", r"\1 bị mất tích"),
    _rule("thấy", rf"\btìm (?:không|chưa|chẳng|hổng) (?:thấy|ra|được) ((?:{_COUNT} )?(?:người|cháu bé|mẹ con)|{_COUNT} (?:cháu|đứa)|mẹ em|em bé)\b(?! (?:làm|sửa|lái|phụ|mua|giúp|chở|trông|nhận))", r"\1 bị mất tích"),
    # "Đang tìm tại xã" gấp lại thành "tím tái"
    _rule("tìm", r"\btìm (?=tại|tài|lại|ngắt|đến|mặt|môi)", "kiếm ", plain=None),
    # ---- điện giật, rắn cắn, xe tông, phỏng
    _rule("điện giật", rf"(?<!bị )\bđiện giật{_FILL}* ({_WHO})", r"\1 bị điện giật"),
    _rule("rắn cắn|rắn mổ", rf"(?<!bị )\brắn(?: \w+)? (?:cắn|mổ){_FILL}* ({_WHO})", r"\1 bị rắn cắn"),
    _rule("tông|cán|đụng|húc", rf"(?<!bị )\bxe(?: (?:tải|ben|máy|hơi|khách|container|ba gác|ô tô))? (?:tông|cán|đụng|húc){_FILL}* ({_WHO})", r"\1 bị xe tông",
          plain=rf"(?<!bị )\bxe(?: (?:(?:tải|ben|máy|hơi|khách) )?(?:tông|đụng|húc)| (?:tải|ben|khách) cán){_FILL}* ({_WHO})"),
    _rule("nước sôi|dầu sôi|cháo sôi", rf"\b(?:nước|dầu|cháo|canh) sôi (?:đổ|tạt|văng|trút){_FILL}* ({_WHO})", r"\1 bị phỏng nặng"),
    _rule("phỏng|bỏng", rf"\bcháy (?:phỏng|bỏng){_FILL}* ({_WHO})", r"\1 bị phỏng nặng"),
    # ---- bất động, tím, tự tử, mất điện máy thở
    _rule("nhúc nhích|động đậy|cựa quậy", rf"\b({_WHO})((?: \w+){{0,3}}) nằm im(?: re| ru)?,? (?:không|chẳng|hổng)(?: còn)? (?:nhúc nhích|động đậy|cựa quậy)", r"\1\2 nằm bất tỉnh"),
    _rule("tím", rf"\b({_WHO}) (?:bị )?tím (?:tái|hết|cả|ngắt|đen)(?: (?:hết|cả))?(?= môi| mặt| người| rồi|\s*(?:[,.;!?…\n]|$))", r"\1 tím tái",
          plain=rf"\b({_WHO}) (?:bị )?tím (?:tái|hết môi|hết người|ngắt)(?= rồi|\s*(?:[,.;!?…\n]|$))", plain_into=r"\1 khó thở"),
    _rule("tự tử|tự sát|tự vẫn", rf"\b({_WHO}|(?:anh|chị|ông|bà|chú|bác|cô|dì|thằng|con)(?: (?!muốn|đòi|định|dọa|tính|hay|từng|không|chưa|đừng|suýt)\w+){{1,2}}) (?:vừa |mới |đã )?tự (?:tử|sát|vẫn)(?=\s*(?:[,.;!?…\n]|$)| (?:ở|tại|trong)\b)", r"\1 đang tự tử", plain=None),
    _rule("không có điện|điện tắt|tắt điện|hết điện", r"\b(thở (?:máy|oxy|oxi)|máy (?:thở|tạo oxy|oxy|xông))\b((?:,? \w+){0,5}),? (?:không có điện|hết điện|điện (?:bị |đã )?tắt|tắt điện)\b", r"\1\2 cúp điện"),
    _rule("đẻ rớt", rf"\b({_WHO}) đẻ rớt\b", r"\1 chuyển dạ", plain=rf"\b({_WHO}) đẻ rớt(?= rồi|\s*(?:[,.;!?…\n]|$))"),
]  # fmt: skip
_ACCENTED = [a for a, _ in _RULES]
_PLAIN = [p for _, p in _RULES if p]
# Người đứng sau các chữ này là chủ đồ vật: "xe em rớt sông", "dép con tôi trôi mất"
_OWNED = re.compile(
    r"\b(?:của|cua|xe|ghe|xuồng|xuong|thuyền|thuyen|bè|be|dép|dep|đồ|máy|may|điện thoại|dien thoai|ví|vi|balo|cặp|cap|nón|non|áo|ao|nhà|nha|trâu|trau|bò|heo|gà|ga|vịt|vit|chó|cho|mèo|meo)"
    r"(?: (?:của|cua))? $"
)
_TAKES_SUBJECT = frozenset({"té", "chân", "trôi", "te", "chan", "troi", "thấy lên", "thay len"})
# "Coi chừng tường sập đè lên người": chưa xảy ra thì để nguyên câu
_NOT_YET = re.compile(
    r"\b(?:coi chừng|cẩn thận|đề phòng|phòng khi|cảnh báo|tránh|đừng|kẻo|lỡ|sợ|lo|nếu|suýt|xém|nguy cơ|có thể|dễ bị|nhớ|không có|không bị|chưa bị"
    r"|coi chung|can than|de phong|phong khi|canh bao|tranh|dung|keo|lo|neu|suyt|xem|nguy co|co the|de bi|khong co|khong bi|chua bi)\b[^.;!?\n]{0,45}$"
)


def retell(text: str) -> str:
    """``text``: bản NFC chữ thường. "Điện giật mẹ em rồi" -> "mẹ em bị điện giật rồi"."""
    for rule in _PLAIN if text.isascii() else _ACCENTED:
        if any(word in text for word in rule.needs):
            text = rule.rx.sub(
                lambda m, rule=rule: m.group() if _leave(m, rule) else m.expand(rule.into), text
            )
    return text


def _leave(m: re.Match[str], rule: _Rule) -> bool:
    """Chuyện chưa xảy ra, hay người đứng đó chỉ là chủ món đồ: để nguyên câu cho các luật đọc."""
    at = m.start()
    if _NOT_YET.search(m.string, max(0, at - 60), at):
        return True
    return not _TAKES_SUBJECT.isdisjoint(rule.needs) and bool(_OWNED.search(m.string, max(0, at - 14), at))

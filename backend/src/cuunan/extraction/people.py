"""Đưa các cách gọi người ít gặp về cách gọi mà bộ luật đã biết, trước khi dò dấu hiệu nguy hiểm.

"Đứa em út", "nhóc nhà em", "cô giáo", "dì Bảy", "chị bán vé số", "hai mẹ con" đều là NGƯỜI. Mỗi mẫu trong ``rules.py``,
``scenes.py``, ``medical.py`` tự kê một danh sách người riêng; thiếu cách gọi nào là mất ca đó. Cách gọi mới thì thêm ở đây, một
chỗ cho mọi luật.

Chỉ dùng để dò nguy hiểm. Bao nhiêu người, ai đã an toàn, trẻ em hay người già vẫn đọc trên lời gốc: sau bước này "chú Tư" và "cô
Út" không còn phân biệt được.
"""

from __future__ import annotations

import re

from cuunan.extraction.chat_layout import typed_runs
from cuunan.extraction.retold import retell
from cuunan.nlp.normalize import fold, once_per_message

_POSS = (
    r"(?: (?:(?:của|cua|nhà|nha) )?(?:em|tôi|toi|tui|mình|minh|cháu|con)\b(?! (?:gái|trai|út|nhỏ|gai|ut)\b))"
)
# "Cô hai", "bác ba"; "cô hai lần" thì "hai" là số đếm
_NTH = (
    r"(?: (?:hai|ba|tư|tu|năm|nam|sáu|sau|bảy|bay|tám|tam|chín|chin|mười|muoi|út|ut)\b(?! (?:người|nguoi|đứa|dua|cháu|chau|con|bé|lần|lan|ngày|ngay"
    r"|giờ|gio|tiếng|tieng|tuổi|tuoi|cái|cai|chiếc|chiec|nhà|nha|căn|can)\b))"
)
_JOB = (
    r"(?: (?:giáo viên|giáo|bảo vệ|dân quân|bộ đội|công an|bán (?:vé số|hàng|rau|cá)|xe ôm|tài xế|lái (?:xe|đò|ghe)|thợ(?: điện| hồ| lặn)?|hàng xóm|giúp việc"
    r"|công nhân|trưởng thôn|chủ trọ|kế bên|gái|giao|bao ve|dan quan|bo doi|cong an|ban ve so|xe om|tai xe|hang xom|cong nhan|gai)\b)"
)
# Chữ ngay SAU một người, kể chuyện xảy ra với người đó
_THEN = (
    r"(?:đang|đã|vừa|mới|bị|chưa|sắp|té|rớt|rơi|ngã|trượt|sẩy|lọt|trôi|chìm|đuối|kẹt|mắc kẹt|mất tích|bất tỉnh|ngất|xỉu|co giật|khó thở|hôn mê|đột quỵ"
    r"|tím|nằm|hấp hối|nguy|chết|ngưng|ngừng|không (?:thở|cử động|dậy|tỉnh|ra được)|thở|gục|lên cơn"
    r"|dang|da|vua|moi|bi|chua|te|rot|troi|chim|duoi|ket|mac ket|mat tich|bat tinh|ngat|xiu|co giat|kho tho|hon me|dot quy|nam im|chet)\b"
)
_HAPPENS = re.compile(rf" {_THEN}")
# Chữ ngay TRƯỚC một người: "nước cuốn cô Lan", "cây đè trúng bác Hùng", "chưa thấy dì Bảy"
_STRUCK = re.compile(
    r"\b(?:cuốn|trôi|mất|đi|luôn|phăng|đè|trúng|lên|vùi|lấp|chôn|cắn|giật|lôi|kéo|hút|tích|thấy|còn|có|kẹt|đốt|tông|cán|đâm|phỏng"
    r"|cuon|troi|mat|luon|phang|de|trung|len|vui|lap|chon|can|giat|loi|keo|hut|tich|thay|ket|dot|tong|phong)(?: (?:\d+|hai|ba|mấy|một|may|mot))? $"
)
# Người đứng sau các chữ này là chủ của đồ vật, không phải người gặp nạn: "xe chú Tư bị cuốn", "vườn cô Út trôi hết"
_OWNED = re.compile(
    r"\b(?:của|cua|nhà|nha|xe|ghe|xuồng|xuong|thuyền|thuyen|bè|vườn|vuon|ruộng|ruong|rẫy|ray|quán|quan|tiệm|tiem|chuồng|chuong|ao|đầm|lúa|lua|đồ|do dac"
    r"|máy|may|dép|dep|trâu|trau|bò|heo|gà|ga|vịt|vit|chó|mèo|meo|tiền|tien|phòng|trại|trai|bếp|bep|hàng|hang) $"
)
_COUNTED = re.compile(r"\b(?:\d+|một|mot|hai|ba|bốn|bon|năm|nam|mấy|may|các|cac) $")
# "Chú ý", "cô lập", "cô chú"
_COMPOUND = re.compile(r" (?:ý|thích|trọng|lập|đơn|đặc|độc|dâu|rể|sĩ|chú|cô|bác|cậu|dì|cháu|anh|chị|em)\b")
# Tên riêng đứng sau danh xưng: chỉ khi ngay sau đó là chuyện xảy ra ("bác Hùng bị cuốn"), hoặc ngay trước là chuyện xảy ra và tên
# đứng cuối vế ("nước cuốn cô Lan rồi"). Chữ tả người thì không phải tên: nuốt mất là mất dấu hiệu ("chị ngộp rồi").
_ORDINARY_WORDS = (  # noqa: SIM905 — viết thành dòng chữ dễ soát hơn danh sách
    "ý thích trọng lập đơn đặc độc dâu rể sĩ chú cô bác cậu dì cháu anh chị em ơi à ạ nhé nha hả ấy kia "
    "này đó giúp cứu gọi cho nào có không thì là và với cũng còn nhà ở đi về ra vô vào lên xuống qua tới "
    "đến nói bảo báo thấy nghe biết hỏi xin nhờ đỡ hết trai gái nội ngoại nhỏ lớn già con tôi tui mình "
    "của mà rồi xã trẻ trong ngoài trên dưới đang đã vừa mới bị chưa sắp té rớt rơi ngã trượt sẩy lọt "
    "trôi chìm đuối kẹt mắc mất bất ngất xỉu co khó hôn đột tím nằm hấp nguy chết ngưng ngừng thở gục "
    "ngộp ngạt sốt yếu mệt đau run liệt mê lịm ói nôn ho hen gãy bỏng phỏng kiệt nặng ngập đói khát lạnh "
    "cóng sưng chảy tỉnh ổn khỏe bầu mang ngủ say ngồi đứng bơi lội chạy leo trèo bám ôm đu nhảy lặn đâu"
).split(" ")
_NOT_A_NAME = rf"(?!(?:{'|'.join(dict.fromkeys(_ORDINARY_WORDS + [fold(w) for w in _ORDINARY_WORDS]))})\b)"
_NAMED_THEN = re.compile(
    rf" {_NOT_A_NAME}[^\W\d]\w*(?= (?:đang|đã|vừa|mới|bị|chưa|té|rớt|rơi|ngã|trượt|sẩy chân|lọt|trôi|chìm|đuối|kẹt|mắc kẹt|mất tích|bất tỉnh|ngất|xỉu)\b)"
)
_NAMED_LAST = re.compile(rf" {_NOT_A_NAME}[^\W\d]\w*(?= ?[,.;:!?…\n)]| ?$| (?:rồi|đi|mất|luôn|xuống|ra)\b)")
_TITLED = re.compile(
    r"\b(?:(?P<rare>chú|bác|cô|cậu|dì|mợ|thím|dượng|thầy|má|mạ|tía)|(?P<known>ông|bà|anh|chị|cụ|(?<!cháu )(?<!em )(?<!đứa )(?<!thằng )bé|thằng|ong|anh|chi)"
    rf"|(?P<plain>chu|bac|co|cau|di|mo|thim|thay|ma|tia))\b(?P<which>{_JOB}?{_NTH}?)(?P<mine>{_POSS}?)"
)
_CHILD = re.compile(
    r"\b(?:(?:thằng|con|cu|thang) )?(?:nhóc|nhoc)(?: con| tì)?\b|\b(?:tụi|bọn|mấy đứa|mấy|đứa|thằng|con|dua|thang) (?:nhỏ|bé|trẻ|nho|be)\b(?! (?:nhất|hơn|xíu|tí))"
    r"|\b(?:(?:tụi|bọn|mấy) )?con nít\b|\b(?:cậu|cô|chú) bé\b|\b(?:thằng|thang) (?:cu|út|ut)\b|\b(?:(?:em|cháu|chau) )?(?:học sinh|học trò|hoc sinh|hoc tro)\b"
    r"|\b(?:đứa|dua) (?:con (?:gái|trai|út|gai|trai|ut)|em (?:út|gái|trai|ut|gai|trai)|cháu|chau|con|em)\b"
)
_ADULT = re.compile(
    r"\b(?:(?:mẹ con|cha con|bố con|bà cháu|ông cháu|vợ chồng|me con|cha con|ba chau|ong chau|vo chong)(?! (?:khỏe|khoe|vuông|vuong))"
    r"|(?:cả|nguyên|toàn bộ|ca|nguyen) (?:gia đình|gia dinh)|(?:ông|bà|ong|ba) (?:xã|xa)(?= (?:em|tôi|toi|tui|mình)\b)"
    r"|(?:bạn(?: gái| trai| học)?|người yêu|người thân|ban|nguoi yeu|nguoi than)(?= (?:của |cua )?(?:em|tôi|toi|tui|mình|minh)\b)"
    rf"|(?:bà con|gia đình|gia dinh|thanh niên|thanh nien|cô gái|phụ nữ|phu nu|đàn ông|dan ong|du khách|công nhân|cong nhan|giáo viên|giao vien|tài xế|tai xe)(?= {_THEN}))"
    rf"{_POSS}?"
)

# "mẹ con chị Ba", "gia đình cô Út": hai chữ chỉ cùng một nhóm người
_TWICE = re.compile(r"\b(?:mẹ em|me em|gia đình|gia dinh) (mẹ em|me em)\b")


def _owner(m: re.Match[str]) -> bool:
    return bool(_OWNED.search(m.string, max(0, m.start() - 12), m.start()))


def _called(m: re.Match[str], accented: str, plain: str) -> str:
    """Tên gọi mới: "hai mẹ em" không mẫu nào nhận, "hai người" thì có."""
    counted = _COUNTED.search(m.string, max(0, m.start() - 8), m.start())
    if m.string.isascii():  # xét cả đoạn cùng kiểu gõ: "anh", "ba" gõ có dấu cũng không có dấu
        return "nguoi" if counted else plain
    return "người" if counted else accented


def _titled(text: str) -> str:
    """Danh xưng kèm nghề, thứ, tên hay "em" ("cô giáo", "dì Bảy", "bác Hùng", "má em"), và danh xưng trơ khi có chuyện xảy ra."""
    out: list[str] = []
    at = 0
    for m in _TITLED.finditer(text):
        if m.start() < at or _owner(m):
            continue
        end = m.end()
        struck = _STRUCK.search(text, max(0, m.start() - 18), m.start())
        near = bool(struck or _HAPPENS.match(text, end))
        if m["plain"]:
            person = near and bool(m["which"] or (m["mine"] and m["plain"] in ("ma", "tia", "chu", "bac")))
        else:
            name = not m["mine"] and (
                _NAMED_THEN.match(text, end) or (struck and _NAMED_LAST.match(text, end))
            )
            if name:
                person, end = True, name.end()
            elif m["rare"]:
                person = bool(m["which"] or m["mine"]) or (near and not _COMPOUND.match(text, end))
            else:
                counted = _COUNTED.search(text, max(0, m.start() - 8), m.start())
                person = near and bool(
                    m["which"] or (counted and m["known"] in ("ông", "bà", "anh", "chị", "cụ"))
                )
        if person:
            out += [text[at : m.start()], _called(m, "mẹ em", "me em")]
            at = end
    return "".join([*out, text[at:]])


def common_people(text: str) -> str:
    """``text``: bản NFC chữ thường. "Nước cuốn mất đứa em út rồi" -> "nước cuốn mất cháu bé rồi"."""
    return once_per_message(_rewrite, text)


def _rewrite(text: str) -> str:
    return "".join(map(_rewrite_run, typed_runs(text)))


def _rewrite_run(text: str) -> str:
    text = _CHILD.sub(lambda m: m.group() if _owner(m) else "chau be" if text.isascii() else "cháu bé", text)
    text = _ADULT.sub(lambda m: m.group() if _owner(m) else _called(m, "mẹ em", "me em"), text)
    return retell(_TWICE.sub(r"\1", _titled(text)))

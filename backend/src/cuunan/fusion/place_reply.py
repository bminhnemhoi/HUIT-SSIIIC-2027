"""Tin trả lời chỉ nêu chỗ ở: "thon my dien" sau khi cùng số đó đã báo nguy hiểm với mỗi tên xã.

Tên thôn đứng một mình không định vị được, nên trước đây thành sự vụ thứ hai chờ hỏi vị trí, còn sự vụ thật vẫn chỉ biết tới
xã. Hai hàm ở đây trả lời hai câu hỏi hẹp: tin có nói gì ngoài chỗ ở không, và thôn đó có nằm trong xã đã biết không. Việc
gộp hay gắn cờ do ``Deduplicator`` quyết (F09 research R3). Tất định, chạy không cần mạng.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from cuunan.domain.enums import Hazard, IncidentState
from cuunan.domain.enums import LocationResolution as R
from cuunan.domain.models import ExtractedRequest, Incident, Location
from cuunan.geo.admin import AdminResolver
from cuunan.geo.hamlets import Hamlet
from cuunan.geo.locate import locate
from cuunan.nlp.hamlet import hamlet_name_key, hamlet_tokens
from cuunan.nlp.normalize import fold

_WORD = re.compile(r"\w+", re.UNICODE)
_UNIT = r"(?:xa|x|phuong|p|thi tran|tt|thi xa|tx|huyen|h|quan|q|tinh|t|thanh pho|tp)"
# Lời thưa gửi quanh địa chỉ: "Dạ anh ơi, ... ạ", "... chị nhé". "nhà chị", "của chị" là nhà người khác, không bỏ.
_GREETING = re.compile(
    r"^(?:(?:da|vang|thua) )*(?:(?:anh|chi|co|chu|bac|ad|admin) (?:oi|a) |(?<=da )(?:anh|chi|co|chu|bac) )?"
)
_FAREWELL = re.compile(r"(?<!nha)(?<!cua) (?:anh|chi|co|chu|bac|ad)(?: (?:oi|a|nha|nhe))?$")
# "địa chỉ", "vị trí" là một cụm: "chi" đứng riêng là "chị". "nhà con" là lời xưng hô; "còn thôn ..." mở sang chỗ khác.
_PHRASES = re.compile(r"\b(?:dia chi|vi tri|nha con)\b")
_FILLER = frozenset(
    [
        "da",
        "vang",
        "a",
        "ah",
        "u",
        "nha",
        "nhe",
        "nhen",
        "nghen",
        "em",
        "toi",
        "tui",
        "minh",
        "chau",
        "chung",
        "gia",
        "dinh",
        "o",
        "tai",
        "thuoc",
        "la",
        "day",
        "cu",
    ]
)


def only_names_a_place(text: str, admin: Iterable[str | None] = ()) -> bool:
    """Tin chỉ nêu ĐÚNG MỘT thôn (có thể kèm xã, huyện, tỉnh trong ``admin``) cùng lời thưa gửi, không thêm gì khác.

    Danh sách từ được phép là danh sách đóng: gặp một từ lạ ("có 3 người", "bà Năm", "nhà hàng xóm") là không chắc.
    """
    return _only_place(text, admin) is not None


def _only_place(text: str, admin: Iterable[str | None]) -> str | None:
    """Tên thôn (dạng gấp, không có từ chỉ loại) nếu tin chỉ nêu một thôn; ngoài ra ``None``."""
    said = " ".join(fold(w) for w in _WORD.findall(text))
    names = sorted({n for phrase in admin if phrase for n in _admin_names(phrase)}, key=len, reverse=True)
    tokens = hamlet_tokens(text, max_tokens=2, stop_names=names)
    if len(tokens) != 1:
        return None
    hamlet = tokens[0]
    name = fold(hamlet.name)
    left, found = re.subn(rf"\b\w+(?: pho)? {re.escape(name)}\b", " ", said, count=1)
    if not found:
        return None
    for n in names:
        left = re.sub(rf"\b(?:{_UNIT} )?{re.escape(n)}\b", " ", left)
    left = _PHRASES.sub("nha", " ".join(left.split()))
    left = _FAREWELL.sub("", _GREETING.sub("", f"{left} ").rstrip())
    return name if set(left.split()) <= _FILLER else None


def _admin_names(phrase: str) -> list[str]:
    """ "Xã Hòa Thịnh, Huyện Tây Hòa" → ["hoa thinh", "tay hoa"]."""
    parts = (" ".join(fold(w) for w in _WORD.findall(p)) for p in phrase.split(","))
    return [n for p in parts if (n := re.sub(rf"^{_UNIT} ", "", p))]


def admin_phrases(*locations: Location) -> tuple[str | None, ...]:
    return tuple(p for loc in locations for p in (loc.commune_name, loc.old_admin_text, loc.province_name))


def adds_nothing_else(req: ExtractedRequest) -> bool:
    """Bộ trích xuất cũng không thấy người, nguy hiểm, lời kêu cứu hay ảnh nào trong tin."""
    return not (
        req.people_count
        or req.vulnerable
        or req.says_already_safe
        or req.partly_safe
        or req.asks_for_help
        or req.contact_lost
        or req.image_origins
        or set(req.hazards) - {Hazard.KHAC}
    )


def is_place_reply(req: ExtractedRequest, text: str, inc: Incident) -> bool:
    """Tin chỉ nêu một thôn nằm trong đúng xã mà sự vụ đang biết, và sự vụ chưa biết gì hẹp hơn xã đó."""
    loc = inc.location
    return (
        inc.state != IncidentState.REJECTED  # người đã bác bỏ: chỉ tin nói còn nguy hiểm mới mở lại (I6)
        and loc.resolution == R.XA
        and loc.commune_code is not None
        and req.location.resolution == R.THON_TO
        and req.location.commune_code == loc.commune_code
        and adds_nothing_else(req)
        and only_names_a_place(text, admin_phrases(req.location, loc))
    )


def place_in_known_commune(
    req: ExtractedRequest, text: str, incidents: Iterable[Incident], resolver: AdminResolver
) -> ExtractedRequest:
    """Tin chưa định vị được, chỉ nêu một thôn: tra thôn đó trong xã của sự vụ duy nhất đang mở của cùng số.

    Danh bạ của xã phải có đúng một thôn mang trọn tên đó; thôn đánh số hay thôn lạ thì chưa biết có thuộc xã không nên tin
    giữ nguyên. Người gọi chỉ dùng kết quả khi tin thật sự được gộp vào sự vụ đó.
    """
    if req.contact_ref is None or req.location.resolution != R.KHONG_RO:
        return req
    own = [
        i
        for i in incidents
        if i.state != IncidentState.RESOLVED and any(r.contact_ref == req.contact_ref for r in i.requests)
    ]
    if len(own) != 1 or own[0].location.resolution != R.XA:
        return req
    known = own[0].location
    hamlet = _hamlet_in(text, known, resolver)
    if hamlet is None:
        return req
    placed = locate(f"thôn {hamlet.name}, {known.commune_name}, {known.province_name}", resolver)
    if (placed.commune_code, placed.lat, placed.lon) != (known.commune_code, hamlet.lat, hamlet.lon):
        return req
    raw = f"{req.location.raw_text}, {known.commune_name}"[:300]
    return req.model_copy(
        update={
            "location": placed.model_copy(update={"raw_text": raw}),
            "missing_fields": [f for f in req.missing_fields if f != "location"],
        }
    )


def _hamlet_in(text: str, known: Location, resolver: AdminResolver) -> Hamlet | None:
    hamlets = resolver.area.hamlets
    if hamlets is None or known.commune_code is None:
        return None
    # "Mỹ Điền" không kèm chữ "thôn" là câu trả lời thường gặp nhất; chỉ nhận khi cả tin là tên đó
    for said in (text, f"thôn {text}"):
        name = _only_place(said, admin_phrases(known))
        found = hamlets.find(f"thôn {name}", (known.commune_code,)) if name else []
        if len(found) == 1 and hamlet_name_key(found[0].name) == hamlet_name_key(f"thôn {name}"):
            return found[0]
    return None

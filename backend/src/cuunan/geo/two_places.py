"""Tin nêu từ hai xã trở lên: xã nào là chỗ người gặp nạn (F08).

"Tôi ở xã Hòa Mỹ, nhà chị tôi ở xã Sơn Thành kẹt trên mái": lấy tên xã đầu tiên thì đội tới xã của người báo. Ở đây chọn
xã nằm trong vế kể về người gặp nạn; không đủ dấu hiệu thì không chọn. Cả hai trường hợp người trực đều thấy câu báo.
"""

from __future__ import annotations

import re

from cuunan.geo.admin import AdminMatch, AdminResolver
from cuunan.nlp.normalize import fold, normalize_for_match

# "xã A an toàn, còn xã B ..." mở vế khác; "xã B còn 2 người kẹt", "còn ngập" vẫn là vế đó
_CLAUSE = re.compile(
    r"[.,;:!?\n]+|\b(?:nhưng|nhung|còn(?!\s+(?:\d|người|một|hai|ba|bốn|mấy|kẹt|mắc|ngập|nước|đang))|mà|trong khi)\b",
    re.IGNORECASE,
)
_NOT_A_PLACE = re.compile(r"\bnhà\s+văn\s+hóa\b|\bnhà\s+văn\s+hoá\b|\bnha van hoa\b", re.IGNORECASE)
_DANGER = re.compile(
    r"\b(ket|mai|noc|ngap|nuoc|cuon|troi|sap|sat lo|cap cuu|bi thuong|co lap|mat lien lac|khong lien lac duoc|cuu voi|chet"
    r"|kho tho|liet|bat tinh|sap sinh|chuyen da|nguoi gia|con nho|em be)\b"
)
# Vế nói nơi đó đã yên thì không phải chỗ cần cứu, dù có nhắc tới nước
_FINE = re.compile(
    r"\b((?<!khong )(?<!chua )an toan|on roi|khong sao|kho rao|het ngap|(da )?rut (het|roi|can))\b"
)
# "chạy từ xã A sang xã B": người đang ở B. "Đường từ xã A đến xã B" là báo đường, không nói người ở đâu.
_MOVED_TO = re.compile(
    r"^(?!.*\b(duong|cau|tuyen|doan|quoc lo|tinh lo)\b)(?=.*\b(chay|chuyen|don|di tan|so tan|tranh|di cu)\b)"
    r".*\btu( \w+){1,6} (sang|qua|den|toi|ve|len)( xa| phuong)?$"
)
_THEIR_HOME = re.compile(
    r"\b(nha|ho|gia dinh|ba me|bo me|ba ma|cha me|ong ba|ong|ba|me|ma|bo|cha|chi|anh|em gai|em trai|co|di|chu|bac|cau|mo)"
    r"( \w+){0,3} (o|tai)\b"
)
# Vế mở đầu bằng chính người báo: "tôi ở …", "em đang ở …", "con làm ở …"
_SENDER_AT = re.compile(
    r"^(da |alo |chao \w+ )?(toi|tui|em|con|chau|minh|tui em|tui minh|chung toi)( (dang|hien|lam|hoc|song|van|con))* (o|tai)\b"
)
# Lực lượng, phương tiện hay xã bên cạnh đứng ngay trước tên xã
_HELPERS = re.compile(
    r"\b(doi|cuu ho|cuu nan|ca no|xuong may|bo doi|cong an|dan quan|xa ben|ben canh|giap|gan|cach|tu)( \w+){0,5}$"
)


def _clause_of(base: str, clauses: list[str]) -> tuple[str, str] | None:
    for clause in clauses:
        before, found, _ = f" {clause} ".partition(f" {base} ")
        if found:
            return clause, before.strip()
    return None


def _need(base: str, clauses: list[str]) -> int:
    where = _clause_of(base, clauses)
    if where is None:
        return 0
    clause, before = where
    if _FINE.search(clause):
        return -1
    if _MOVED_TO.search(before):
        return 2
    if _HELPERS.search(before):
        return -2
    danger = bool(_DANGER.search(clause.replace(base, " ")))
    if _SENDER_AT.search(before):
        return 1 if danger else -1
    return 2 * danger + bool(_THEIR_HOME.search(before))


def _as_written(base: str, text: str) -> str:
    """Tên xã đúng như người gửi gõ ("Hòa Thịnh"), để người trực đọc; không thấy thì dạng đã gấp."""
    words, want = re.findall(r"\w+", text), base.split()
    for i in range(len(words) - len(want) + 1):
        if [fold(w) for w in words[i : i + len(want)]] == want:
            return " ".join(words[i : i + len(want)])
    return base


def communes_named(text: str, resolver: AdminResolver) -> list[tuple[str, AdminMatch]]:
    """Mỗi nơi tin nêu một mục; dưới hai nơi thì rỗng. Hai tên cùng dẫn tới một xã ("Duy Tân, giờ là xã Thu Bồn") là một nơi,
    kể cả khi tên cũ còn trùng với một xã ở huyện khác."""
    codes: dict[str, set[str]] = {}
    best: dict[str, AdminMatch] = {}
    for base, match in resolver.communes_named(_NOT_A_PLACE.sub(" ", text)):
        codes.setdefault(base, set()).add(match.ward_code)
        best.setdefault(base, match)
    places: list[tuple[str, AdminMatch]] = []
    taken: list[set[str]] = []
    for base in sorted(codes, key=lambda b: len(codes[b])):  # tên chỉ dẫn tới một xã đứng trước
        if not any(codes[base] & seen for seen in taken):
            taken.append(codes[base])
            places.append((base, best[base]))
    return places if len(places) > 1 else []


def place_in_need(text: str, resolver: AdminResolver) -> str | None:
    """Tên xã của người gặp nạn khi tin nêu nhiều xã, làm gợi ý cho bước vị trí; ``None`` khi không phân định được."""
    named = communes_named(text, resolver)
    if not named:
        return None
    clauses = [normalize_for_match(c) for c in _CLAUSE.split(text)]
    ranked = sorted(((_need(base, clauses), base) for base, _ in named), reverse=True)
    return f"xã {_as_written(ranked[0][1], text)}" if ranked[0][0] > ranked[1][0] else None


def two_commune_note(text: str, chosen: AdminMatch | None, resolver: AdminResolver) -> str | None:
    names = list(dict.fromkeys(m.ward for _, m in communes_named(text, resolver)))
    if not names or (chosen is not None and chosen.ward not in names):
        return None
    took = f"tạm lấy {chosen.ward}, " if chosen is not None else ""
    return f"Tin nêu {' và '.join(names[:3])}: {took}gọi lại để hỏi chỗ cần cứu."

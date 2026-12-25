"""Tên thôn, xóm, ấp, buôn, khu phố trong lời người dân: một bộ tách dùng chung.

Dùng ở bước định vị (``geo/locate.py``: tin có nêu thôn không, thôn nào), ở truy vấn bản đồ trực tuyến
(``geo/service.py``) và, phần nhận từ chỉ loại, ở bước gộp trùng (``fusion/dedup.py``).
"""

from __future__ import annotations

import itertools
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from cuunan.nlp.normalize import PiiVault, fold, has_diacritics, redact_phones
from cuunan.policy.pii_patterns import (
    EMAIL,
    HONORIFICS,
    MIDDLE_NAMES,
    MIDDLE_NAMES_ASCII,
    SURNAMES,
    SURNAMES_ASCII,
    full_name_at,
    has_person_name,
    has_phone_or_email,
    name_follows,
)

# (từ chỉ loại đã gấp, tên hiển thị chuẩn). "kp" và "khu phố" là một loại.
_HAMLET_MARKERS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("to", "dan", "pho"), "Tổ dân phố"),
    (("tdp",), "Tổ dân phố"),
    (("khu", "pho"), "Khu phố"),
    (("thon",), "Thôn"),
    (("xom",), "Xóm"),
    (("buon",), "Buôn"),
    (("plei",), "Plei"),
    (("kp",), "Khu phố"),
    (("ap",), "Ấp"),
    (("lang",), "Làng"),
    (("khom",), "Khóm"),
)
# Dạng có dấu của từ chỉ loại. Tin gõ có dấu mà từ ấy mang dấu khác thì không phải từ chỉ loại: "buồn quá", "áp thấp",
# "lắng nghe" từng bị đọc thành buôn, ấp, làng, và tin chỉ biết xã thành "biết thôn".
_MARKER_VI = {
    "to": "tổ", "dan": "dân", "pho": "phố", "thon": "thôn", "xom": "xóm", "buon": "buôn", "ap": "ấp",
    "lang": "làng", "khom": "khóm",
}  # fmt: skip
# Tin không dấu: "buon qua", "buon ban" là "buồn quá", "buôn bán"
_NOT_A_BUON = frozenset({"qua", "ban", "lam", "ngu", "vi", "lo", "lau", "khoc", "nhi", "phien"})
# "KP3", "kp.4", "thon2": từ chỉ loại dính liền số
_GLUED = re.compile(r"\b(kp|tdp|thôn|thon|xóm|xom|ấp|ap|buôn|buon|khóm|khom)\.?(\d{1,3})\b", re.I)
_NEED_CAPITAL = frozenset({"ap", "lang"})  # "áp thấp", "làng xóm": chỉ nhận khi tên viết hoa
_NOT_MARKER_AFTER = frozenset({"hang", "lang"})  # "hàng xóm", "làng xóm" không mở đầu tên xóm
# Tên thôn có chữ hầu hết 2 tiếng ("Mỹ Xuân", "Ea Kmar"), thêm được một số ở cuối ("Phú Hòa 1").
# Giới hạn 2 để tên riêng viết liền sau tên thôn ("thôn Mỹ Xuân Lan bị kẹt") không lọt ra ngoài.
MAX_HAMLET_WORDS = 2
# Từ dừng VIẾT CÓ DẤU: tin có dấu thì so nguyên dạng chữ thường, nên "Thanh" ≠ "thành", "Tịnh" ≠ "tỉnh".
_STOP_VI = frozenset(
    {
        "xã", "phường", "thị", "trấn", "huyện", "quận", "tỉnh", "thành", "đặc",
        "khu", "thôn", "xóm", "ấp", "buôn", "làng", "tổ", "đường", "số", "hẻm", "ngõ", "kiệt",
        "ở", "tại", "có", "và", "nhà", "gần", "bên", "cạnh", "của", "đang", "bị", "nước", "cứu", "với",
        "ơi", "đi", "lên", "ngập", "kẹt", "cần", "giúp", "liên", "hệ", "gọi", "người", "em", "bé", "già",
        "tuổi", "mái", "tôi", "mình", "chúng", "hộ", "dân", "đã", "đưa", "không", "kịp", "nhắn", "nói",
        "nào", "mấy", "hơn", "cho", "hỏi", "rồi", "còn", "hết", "nay", "thuộc", "cũ", "mới", "sát",
        "phía", "trên", "dưới", "trong", "ngoài", "qua", "chỗ", "lúc", "mẹ", "cha", "con", "vợ", "chồng",
        "đó", "này", "kia", "ấy", "tránh", "tui", "tụi", "chở", "được", "cũng", "giờ",
    }
)  # fmt: skip
_STOP_ABBREV = frozenset(
    {"x", "p", "tt", "tp", "h", "q", "kp", "tdp", "sdt", "sđt", "dt", "đt", "lh", "ko", "k"}
)
# Tin KHÔNG dấu: so dạng gấp (nhập nhằng hơn; thà cắt bớt tên thôn còn hơn gửi thừa chữ ra ngoài)
_STOP_ASCII = frozenset(fold(w) for w in _STOP_VI) | _STOP_ABBREV
# "tinh"/"thanh" không dấu là "tỉnh"/"thành phố" chỉ khi đứng SAU tên thôn và có một tên khác theo sau
# ("thon my xuan tinh phu yen"); cuối tên thôn thì là "Tịnh"/"Thanh" ("thon canh tinh xa hoa thinh").
_SOFT_ASCII = frozenset({"tinh", "thanh"})
# Tiếng đầu tên thôn hay gặp mà dạng gấp trùng từ dừng ("canh" ← "cạnh", "ben" ← "bên"): tin không
# dấu thì ở vị trí đầu tên vẫn nhận ("thon canh tinh", "xom ben do").
_NAME_START_ASCII = _SOFT_ASCII | frozenset(
    {
        "canh",
        "ben",
        "cung",
        "gia",
        "minh",
        "mai",
        "cua",
        "dan",
        "ho",
        "co",
        "can",
        "moi",
        "sat",
        "qua",
        "con",
        "cho",
    }
)
_TOKEN = re.compile(r"\w+|[^\w\s]")
# "K'mar", "M'Đrắk" là một tiếng
_WHOLE_WORD = re.compile(r"[^\W_]+(?:['’‘`´][^\W_]+)*")
_WORD_OR_PUNCT = re.compile(rf"{_WHOLE_WORD.pattern}|[^\w\s]")
_APOSTROPHES = re.compile(r"['’‘`´]")


def mask_contacts(text: str) -> str:
    """Che SĐT (bằng bộ che của ``cuunan.nlp``) và email trước mọi bước tách thẻ."""
    masked, _ = redact_phones(text, PiiVault())
    return EMAIL.sub("[EMAIL]", masked)


def strip_person_names(text: str) -> str:
    """Gỡ tên người trước khi tách thẻ — tên người không được rời máy.

    * danh xưng + tên: "bà Nguyễn Thị Lan" → "bà …", "bà lan" → "bà …";
    * họ tên đầy đủ không danh xưng: "Lê Văn Tám" → "…".
    """
    words = text.split()
    out: list[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        if full_name_at(words, i):
            j = i + 3
            while (
                j < len(words) and j - i < 5 and words[j - 1][-1:] not in ",.;:!?)" and words[j][:1].isupper()
            ):
                j += 1
            out.append("…" + (words[j - 1][-1:] if words[j - 1][-1:] in ",.;:!?)" else ""))
            i = j
            continue
        out.append(w)
        bare = w.strip(".,;:!?()[]\"'").lower()
        if bare in HONORIFICS and w[-1:] not in ",.;:!?)":
            j = i + 1
            while j < len(words) and j - i <= 4 and name_follows(w, words[j]):
                ends = words[j][-1:] in ",.;:!?)"
                j += 1
                if ends:
                    break
            if j > i + 1:
                out.append("…")
                i = j
                continue
        i += 1
    return " ".join(out)


@dataclass(frozen=True, slots=True)
class HamletToken:
    """Một thẻ thôn/xóm: từ chỉ loại chuẩn ("Thôn", "Khu phố") + tên ("Mỹ Xuân", "2")."""

    marker: str
    name: str

    @property
    def numbered(self) -> bool:
        return self.name.isdigit()

    @property
    def key(self) -> str:
        """Dạng để so hai tin và tra danh bạ: bỏ dấu, số viết gọn ("Khu phố 04" → "khu pho 4")."""
        words = fold(f"{self.marker} {self.name}").split()
        return " ".join(str(int(w)) if w.isdigit() else w for w in words)

    @property
    def text(self) -> str:
        """Chuỗi đưa vào truy vấn: thôn đánh số giữ từ chỉ loại ("Thôn 2"), thôn có tên chỉ lấy tên."""
        return f"{self.marker} {self.name}" if self.numbered else self.name

    def matches(self, label: str) -> bool:
        """Nhãn gợi ý (``main_text`` của Goong) có đúng thôn này không: so NGUYÊN TỪ sau khi gấp.

        "thôn 2" không khớp "Thôn 12", "Thôn 22" hay "Khu phố 2"; "Mỹ Xuân" khớp "Mỹ Xuân" và
        "Thôn Mỹ Xuân" nhưng không khớp "Mỹ Xuân 1".
        """
        words = _TOKEN.findall(fold(label))
        marker, rest = _split_marker(words)
        if self.numbered:
            return (
                marker == self.marker
                and len(rest) == 1
                and rest[0].isdigit()
                and int(rest[0]) == int(self.name)
            )
        return rest == fold(self.name).split()


def _split_marker(folded_words: list[str]) -> tuple[str | None, list[str]]:
    for key, display in _HAMLET_MARKERS:
        if tuple(folded_words[: len(key)]) == key:
            return display, folded_words[len(key) :]
    return None, folded_words


def is_marker_word(word: str) -> bool:
    """Từ này viết đúng dạng một từ chỉ loại không: "buôn" hay "buon" thì được, "buồn" thì không."""
    low = unicodedata.normalize("NFC", word).lower()
    plain = fold(low)
    return low == plain or low == _MARKER_VI.get(plain, plain)


def hamlet_name_key(label: str) -> str:
    """Tên thôn ở dạng tra danh bạ: bỏ từ chỉ loại, dấu, dấu nháy và khoảng trắng. "Buôn Ea K'mar" → "eakmar"."""
    words = [_plain_word(w) for w in _WHOLE_WORD.findall(label)]
    _, rest = _split_marker(words)
    return "".join(rest or words)


def words_after_markers(text: str, size: int = 5) -> list[tuple[str, ...]]:
    """Các tiếng đã gấp đứng ngay sau mỗi chữ "thôn", "buôn", "khu phố"..., dừng ở dấu câu.

    Không che tên người như ``hamlet_tokens``: chỉ dùng để tra danh bạ trong máy, không đưa vào truy vấn trực tuyến.
    """
    toks = _WORD_OR_PUNCT.findall(_GLUED.sub(r"\1 \2", unicodedata.normalize("NFC", text)))
    folded = [_plain_word(t) for t in toks]
    out = []
    for i in range(len(toks)):
        for marker, _ in _HAMLET_MARKERS:
            j = i + len(marker)
            if tuple(folded[i:j]) == marker and all(is_marker_word(t) for t in toks[i:j]):
                name = list(itertools.takewhile(lambda w: w[:1].isalnum(), folded[j : j + size]))
                if name:
                    out.append(tuple(name))
                break
    return out


def _plain_word(word: str) -> str:
    """Bỏ dấu và dấu nháy; số viết gọn ("04" → "4")."""
    plain = _APOSTROPHES.sub("", fold(word))
    return str(int(plain)) if plain.isdigit() else plain


def _letters(text: str) -> int:
    return sum(ch.isalpha() for ch in text)


def hamlet_tokens(text: str, max_tokens: int = 2, stop_names: Sequence[str] = ()) -> list[HamletToken]:
    """Tên thôn/xóm/buôn/khu phố viết sau từ chỉ loại ("thôn Mỹ Xuân" → Thôn "Mỹ Xuân").

    An toàn trước hết — tên người không được lọt vào thẻ:

    * gỡ SĐT/email và tên người trước (``mask_contacts``, ``strip_person_names``);
    * dừng ở danh xưng, ở họ phổ biến (Nguyễn, Trần, Lê...), ở tên đệm Văn/Thị và ở từ đứng ngay
      trước Văn/Thị; tối đa ``MAX_HAMLET_WORDS`` tiếng (+ một số ở cuối);
    * thôn đánh số dừng ngay sau số ("thôn 2 hoa thinh" → Thôn "2");
    * dừng ở tên xã/tỉnh đã biết (``stop_names``, ví dụ "Hòa Thịnh") khi chúng đứng sau tên thôn;
    * tin có dấu so từ dừng nguyên dạng có dấu ("Thanh Bình", "Canh Tịnh" giữ nguyên); tin không dấu
      so dạng gấp.
    """
    clean = _GLUED.sub(r"\1 \2", strip_person_names(mask_contacts(text)))
    toks = _TOKEN.findall(clean)
    folded = [fold(t) for t in toks]
    accented = has_diacritics(clean)
    stops = [tuple(fold(n).split()) for n in stop_names if n and fold(n).strip()]
    found: list[HamletToken] = []
    seen: set[tuple[str, str]] = set()
    i = 0
    while i < len(toks) and len(found) < max_tokens:
        hit = next(((k, d) for k, d in _HAMLET_MARKERS if tuple(folded[i : i + len(k)]) == k), None)
        if hit is not None and not all(is_marker_word(t) for t in toks[i : i + len(hit[0])]):
            hit = None
        if hit is None or (hit[0] == ("xom",) and i > 0 and folded[i - 1] in _NOT_MARKER_AFTER):
            i += 1
            continue
        key, display = hit
        j = i + len(key)
        words = _name_words(toks, folded, j, accented, stops)
        j += len(words)
        name = " ".join(words)
        ok = (
            bool(words)
            and (words[0].isdigit() or _letters(name) >= 3)
            and not (key[0] in _NEED_CAPITAL and not (words[0][:1].isupper() or words[0].isdigit()))
            and not (key[0] == "buon" and words[0] in _NOT_A_BUON)
            and not has_phone_or_email(name)
            and not has_person_name(name)
        )
        tok = HamletToken(display, name)
        ident = (display if tok.numbered else "", fold(name))
        if ok and ident not in seen:
            seen.add(ident)
            found.append(tok)
        i = max(j, i + 1)
    return found


def _name_words(
    toks: list[str], folded: list[str], j: int, accented: bool, stops: list[tuple[str, ...]]
) -> list[str]:
    """Các tiếng của tên thôn bắt đầu từ ``toks[j]`` (xem ``hamlet_tokens``)."""
    words: list[str] = []
    while j < len(toks):
        t, f = toks[j], folded[j]
        low = t.lower()
        pos = len(words)
        if not t[:1].isalnum():
            break
        if t.isdigit():
            if len(t) <= 3:
                words.append(t)  # số kết thúc tên thôn: "thôn 2", "Phú Hòa 1"
            break
        if any(ch.isdigit() for ch in t) or pos >= MAX_HAMLET_WORDS:
            break
        if pos > 0 and any(tuple(folded[j : j + len(s)]) == s for s in stops):
            break  # "thon my xuan hoa thinh": tên xã đã biết, không thuộc tên thôn
        if _is_stop(toks, folded, j, pos, accented) or low in HONORIFICS or f in HONORIFICS:
            break
        if low in SURNAMES or (f == low and f in SURNAMES_ASCII and (t[:1].isupper() or not accented)):
            break
        if pos > 0 and (low in MIDDLE_NAMES or (f == low and f in MIDDLE_NAMES_ASCII)):
            break
        if j + 1 < len(toks) and _is_middle_name(toks, folded, j + 1):
            break  # từ đứng trước Văn/Thị là họ (kể cả họ hiếm): "Đồng Lương Văn Tám" → "Đồng"
        words.append(t)
        j += 1
    return words


def _is_middle_name(toks: list[str], folded: list[str], k: int) -> bool:
    low, f = toks[k].lower(), folded[k]
    if not (low in MIDDLE_NAMES or (f == low and f in MIDDLE_NAMES_ASCII)):
        return False
    after = folded[k + 1] if k + 1 < len(folded) else ""
    return not (f == "thi" and after in {"tran", "xa"})  # "thị trấn", "thị xã"


def _is_stop(toks: list[str], folded: list[str], j: int, pos: int, accented: bool) -> bool:
    low, f = toks[j].lower(), folded[j]
    if low in _STOP_ABBREV:
        return True
    if accented:
        if low == "thành":  # "thôn Phước Thành" là tên thôn, "thôn Phú Lương thành phố Tuy Hòa" thì không
            return folded[j + 1 : j + 2] == ["pho"]
        return low in _STOP_VI
    if f not in _STOP_ASCII:
        return False
    if pos == 0 and f in _NAME_START_ASCII:
        return False  # "thon thanh binh", "thon canh tinh": tên thôn, không phải "thành phố"/"cạnh"
    if f in _SOFT_ASCII:
        nxt = folded[j + 1] if j + 1 < len(folded) else ""
        return bool(nxt) and nxt[:1].isalnum() and nxt not in _STOP_ASCII
    return True

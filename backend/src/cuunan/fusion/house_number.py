"""Số nhà, hẻm, lô, phòng trong lời người báo: khóa phân biệt hai hộ cùng thôn hay cùng đường (F09 research R2d).

"Nhà số 6 thôn Phú Hữu" và "nhà số 14 thôn Phú Hữu" từng thành một sự vụ, và một nhà biến khỏi hàng đợi. Mô-đun này đọc số
nhà ở các cách viết thường gặp ("số nhà 14", "sn 14", "14 đường Nguyễn Huệ", "hẻm 12/3", "ngõ 5", "kiệt 41", "lô B3", "phòng
5"), rồi nói hai số có phải một nhà không.

Chỉ nhận số khi có chữ đứng cạnh nói rõ đó là số nhà. "Thôn 14", "tổ 5", "nhà 4 người", "quốc lộ 1", "đường 3/2", "bão số 13",
"ngày 14/2" không phải số nhà. Số nhà làm mốc ("cạnh nhà số 6") cũng không tính: đó là nhà bên cạnh.

Khóa sinh ra: ``nha:14``, ``nha:27/4`` (nhà 4 hẻm 27), ``nha:lo b3``, ``nha:phong 5``, ``hem:27``, và ``duong:le loi`` cho tên
đường đi liền với số nhà. Tất định, chạy không cần mạng.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass

from cuunan.fusion.reasons import Reason
from cuunan.fusion.reasons import ReasonCode as R
from cuunan.nlp.normalize import fold, has_diacritics, to_nfc_clean
from cuunan.policy.pii_patterns import MIDDLE_NAMES_ASCII, SURNAMES

# "sn14", "hẻm12/3", "K41/5": tách chữ khỏi số trước khi đọc
_GLUED = re.compile(
    r"\b(sn|số|so|hẻm|hem|ngõ|ngo|ngách|ngach|kiệt|kiet|nhà|nha|lô|phòng|phong)\.?(?=\d)", re.IGNORECASE
)
_KIET = re.compile(r"\bk(?=\d{1,3}/\d)", re.IGNORECASE)
_DASHED_PLOT = re.compile(r"\b([A-Za-z]{1,2})-(?=\d)")
_TOKEN = re.compile(r"\d+[.,]\d+|\d+[A-Za-z]?(?: ?/ ?\d+[A-Za-z]?)*(?!\w)|\w+|[^\w\s]")
_NUMBER = re.compile(r"[1-9]\d{0,3}[a-z]?(?:/[1-9]\d{0,3}[a-z]?){0,3}")
_PLOT = re.compile(r"[a-z]{1,2}\d{1,3}[a-z]?")
_LETTERS = "abcdefghijklmnopqrstuvwxyz"
_FRACTIONS = frozenset({"1/2", "1/3", "2/3", "1/4", "3/4"})

_ALLEY = {"hem": "hẻm", "ngo": "ngõ", "ngach": "ngách", "kiet": "kiệt"}
_PLACE_WORDS = frozenset(
    {"thon", "xom", "ap", "buon", "lang", "khom", "to", "tdp", "kp", "khu", "doi", "xa", "phuong", "p"}
)
# Danh từ đếm và đơn vị: số đứng trước chúng là số người, tuổi, khoảng cách, không phải số nhà
_COUNTED = frozenset(
    {
        "nguoi", "ng", "nhan", "khau", "ho", "nha", "con", "chau", "be", "dua", "tre", "em", "ong", "ba", "me", "vo",
        "cu", "anh", "chi", "tuoi", "t", "thang", "ngay", "tuan", "gio", "h", "phut", "p", "m", "met", "km", "cay", "tang",
        "lau", "phong", "cai", "chiec", "lan", "kg", "tac", "gang", "nam", "trieu", "bua", "hom", "chuc", "tram", "%",
    }
)  # fmt: skip
# Từ đứng trước cho biết số đi sau không phải số nhà: "bão số 13", "tổ số 4", "gọi số 114", "km 14 đường …"
_OTHER_NUMBER = frozenset(
    {
        "bao", "con", "to", "doi", "thon", "xom", "ap", "khu", "kp", "duong", "lo", "ql", "tl", "goi", "thoai", "sdt",
        "nong", "may", "xe", "tau", "ghe", "cong", "cua", "tram", "cot", "km", "cach", "ca", "ngay", "thang", "hon",
        "khoang", "gan", "cay", "chot", "nhom", "kenh", "sang", "trua", "chieu", "toi", "dem", "hom", "tu", "den", "luc",
    }
)  # fmt: skip
# Số nhà làm mốc: "cạnh nhà số 6", "đối diện số 20"
_NEXT_TO = frozenset(
    {"canh", "gan", "dien", "ke", "sat", "vach", "sau", "lung", "truoc", "mat", "ben", "cach"}
)
_STREET_END = frozenset(
    {
        "phuong", "p", "xa", "x", "thon", "xom", "ap", "buon", "khu", "kp", "to", "tdp", "tp", "quan", "q", "huyen", "h",
        "tinh", "t", "so", "nha", "nuoc", "ngap", "bi", "co", "dang", "o", "tai", "gan",
        "doan", "roi", "ket", "sap", "cuu", "va", "voi", "can", "khong", "ko", "toi",
    }
)  # fmt: skip
# "đường vào thôn", "đường ray", "đường nhựa": không phải tên đường
_NOT_A_STREET = frozenset(
    {
        "vao",
        "ra",
        "ray",
        "lon",
        "nhua",
        "be",
        "dat",
        "lang",
        "chinh",
        "qua",
        "di",
        "len",
        "xuong",
        "ve",
        "tren",
        "duoi",
    }
)
# Tên đường thường gặp ở phường, thị trấn. Chỉ cần khi người viết bỏ chữ "đường" và gõ thường hoặc không dấu ("27/4 le loi")
_KNOWN_STREETS = (
    "nguyen hue", "le loi", "tran hung dao", "hung vuong", "ly thuong kiet", "tran phu", "ba trieu", "hai ba trung",
    "quang trung", "nguyen trai", "le duan", "duy tan", "le thanh ton", "le hong phong", "phan chu trinh",
    "phan dinh phung", "phan boi chau", "nguyen tat thanh", "ngo quyen", "dien bien phu", "nguyen du", "le lai",
    "hoang dieu", "hoang hoa tham", "ton duc thang", "bach dang", "vo thi sau", "ly tu trong", "nguyen thi minh khai",
    "hoang van thu", "chu van an", "nguyen cong tru", "nguyen van linh", "truong chinh", "pham van dong",
    "nguyen van cu", "tran binh trong", "ly thai to", "dinh tien hoang", "phan dang luu", "mac thi buoi", "ham nghi",
)  # fmt: skip
_KNOWN_STREET_WORDS = tuple(tuple(name.split()) for name in _KNOWN_STREETS)
_MAX_STREET_WORDS = 4


@dataclass(frozen=True, slots=True)
class _Found:
    kind: str  # "nha", "hem", "lo", "phong"
    value: str


class _Reader:
    def __init__(self, text: str) -> None:
        clean = _KIET.sub("kiệt ", _GLUED.sub(r"\1 ", to_nfc_clean(text)))
        self.words = _TOKEN.findall(_DASHED_PLOT.sub(r"\1", clean))
        self.folded = [fold(w).replace(" ", "") for w in self.words]
        self.found: list[_Found] = []
        self.streets: set[str] = set()

    def at(self, i: int) -> str:
        return self.folded[i] if 0 <= i < len(self.folded) else ""

    def spelled(self, i: int, accented: str) -> bool:
        """Từ thứ ``i`` đúng là ``accented``, viết đủ dấu hay không dấu ("lo" không là "lô" khi chữ mang dấu khác)."""
        if self.at(i) != fold(accented):
            return False
        word = self.words[i].lower()
        return word == accented or not has_diacritics(word)

    def number(self, i: int, *, labelled: bool = False) -> str | None:
        """Số nhà ở vị trí ``i``; ``None`` khi là số thập phân, phân số, hay (nếu chưa có chữ "số nhà") số đếm."""
        value = self.at(i)
        if not _NUMBER.fullmatch(value) or value in _FRACTIONS:
            return None
        counted = not labelled and self.at(i + 1) in _COUNTED and self._street(i + 1) is None
        return None if counted else value

    def skip(self, i: int, *marks: str) -> int:
        return i + 1 if self.at(i) in marks else i

    def _street(self, i: int) -> tuple[str, int] | None:
        """(tên đường, vị trí sau tên) bắt đầu ở ``i``. Có chữ "đường", "phố" thì nhận mọi tên; không có thì chỉ nhận tên
        thường gặp, hoặc tên viết hoa mở đầu bằng một họ có dấu ("14 Nguyễn Trãi")."""
        i = self.skip(i, ",")
        marked = self.spelled(i, "đường") or (self.spelled(i, "phố") and self.at(i - 1) != "khu")
        marked = marked or (0 <= i < len(self.words) and self.words[i] in {"đ", "Đ"})
        j = self.skip(i + 1, ".") if marked else i
        if marked and self.at(j) in _NOT_A_STREET:
            return None
        if marked and "/" in self.at(j) and self.at(j)[0].isdigit():
            return self.at(j), j + 1  # "đường 3/2"
        if marked and self.at(j) == "so" and self.at(j + 1).isdigit():
            return f"so {self.at(j + 1)}", j + 2
        known = next((k for k in _KNOWN_STREET_WORDS if tuple(self.folded[j : j + len(k)]) == k), None)
        if known is not None:
            return " ".join(known), j + len(known)
        name: list[str] = []
        while len(name) < _MAX_STREET_WORDS and self.at(j).isalpha() and not self._ends_street(j):
            name.append(self.at(j))
            j += 1
        if not name:
            return None
        first = j - len(name)
        # "số 14, Nguyễn Văn Tư" là tên chủ nhà, không phải tên đường
        cased = len(name) >= 2 and name[1] not in MIDDLE_NAMES_ASCII and self.words[first + 1][:1].isupper()
        if marked or (cased and self.words[first][:1].isupper() and self.words[first].lower() in SURNAMES):
            return " ".join(name), j
        return None

    def _ends_street(self, i: int) -> bool:
        return self.at(i) in _STREET_END or (self.at(i) in _ALLEY and self.at(i + 1)[:1].isdigit())

    def _place_follows(self, i: int) -> bool:
        i = self.skip(i, ",", "-")
        return self.at(i) in _PLACE_WORDS or (self.at(i) in _ALLEY and self.at(i + 1)[:1].isdigit())

    def _is_landmark(self, i: int) -> bool:
        """Ngay trước vị trí ``i`` (bỏ qua chữ "nhà", "số") là "cạnh", "đối diện", "cách"."""
        k = i - 1
        while self.at(k) in {"nha", "so"}:
            k -= 1
        return self.at(k) in _NEXT_TO

    def add(self, kind: str, value: str, end: int) -> int:
        self.found.append(_Found(kind, value))
        if street := self._street(end):
            self.streets.add(street[0])
            return street[1]
        return end

    def read(self, *, address_box: bool) -> None:
        i, n = 0, len(self.folded)
        while i < n:
            i = self._one(i, address_box=address_box)

    def _one(self, i: int, *, address_box: bool) -> int:
        """Đọc một địa chỉ bắt đầu ở ``i`` nếu có; trả về vị trí đọc tiếp."""
        alley = next((k for k, vi in _ALLEY.items() if self.spelled(i, vi)), None)
        if alley is not None:
            j = self.skip(i + 1, "so")
            value = self.number(j)
            if value is None or self._is_landmark(i):
                return j
            return self.add("ngach" if alley == "ngach" else "hem", value, j + 1)
        if (self.spelled(i, "phòng") and self.at(i - 1) != "van") or (
            self.at(i) == "can" and self._is_flat(i)
        ):
            j = self.skip(self.skip(i + 1, "ho"), "so")
            value = self.number(j)
            return self.add("phong", value, j + 1) if value else i + 1
        if self.at(i) == "lo" and self.words[i].lower() in {"lô", "lo"}:
            j = self.skip(i + 1, "so")
            code = self.at(j)
            if _PLOT.fullmatch(code) or (self.words[i].lower() == "lô" and self.number(j)):
                return self.add("lo", code, j + 1)
            return i + 1
        return self._house(i, address_box=address_box)

    def _is_flat(self, i: int) -> bool:
        return self.words[i].lower() == "căn" or self.at(i + 1) == "ho"

    def _house(self, i: int, *, address_box: bool) -> int:
        f, start = self.at(i), i
        labelled = True  # "số nhà 14", "nhà số 14", "sn 14": chữ đứng trước đã nói rõ là số nhà
        if f == "sn":
            j = i + 1
        elif (self.spelled(i, "số") and self.spelled(i + 1, "nhà")) or (
            self.spelled(i, "nhà") and self.spelled(i + 1, "số")
        ):
            j = i + 2
        elif self.spelled(i, "số") or self.spelled(i, "nhà"):
            j, labelled = i + 1, False
        else:
            j, labelled = i, False
        j = self.skip(j, ":", ".") if labelled else j
        value = self.number(j, labelled=labelled)
        if value is None:
            return i + 1
        end = j + 1
        before = self.at(start - 1)
        if not labelled:
            suffixed = f == "nha" and ("/" in value or (value[-1].isalpha() and self.words[j][-1].isupper()))
            place = self._place_follows(end) and (f in {"nha", "so"} or (address_box and start == 0))
            if before in _OTHER_NUMBER or not (suffixed or place or self._street(end)):
                return i + 1
        if self._is_landmark(start):
            return end
        return self.add("nha", value, end)

    def _alleys(self) -> list[str]:
        """Đường đi trong hẻm: "ngách 3 ngõ 12" là ``12/3``. Tin kể nhiều hẻm thì mỗi hẻm một giá trị, không ghép."""
        outer = [f.value for f in self.found if f.kind == "hem"]
        inner = [f.value for f in self.found if f.kind == "ngach"]
        if len(outer) == len(inner) == 1 and "/" not in inner[0]:
            return [f"{outer[0]}/{inner[0]}"]
        return inner if len(inner) == 1 else outer + inner

    def keys(self) -> set[str]:
        alleys = self._alleys()
        houses = [f.value for f in self.found if f.kind == "nha"]
        keys = {f"nha:{f.kind} {f.value}" for f in self.found if f.kind in {"lo", "phong"}}
        keys |= {f"duong:{s}" for s in self.streets}
        if len(alleys) == 1 and len(houses) == 1 and "/" not in houses[0]:
            houses = [f"{alleys[0]}/{houses[0]}"]  # "nhà số 5 hẻm 20" là "20/5"
        elif len(alleys) == 1 and not houses and "/" in alleys[0]:
            houses = alleys  # "hẻm 27/4 Lê Lợi" là "27/4 Lê Lợi"
        else:
            keys |= {f"hem:{a}" for a in alleys}
        keys |= {f"nha:{h}" for h in houses}
        return keys | {f"hem:{h.rsplit('/', 1)[0]}" for h in houses if "/" in h}


def house_keys(text: str, *, address_box: bool = False) -> set[str]:
    """Khóa số nhà, hẻm và tên đường trong một tin. ``address_box``: ô địa chỉ của biểu mẫu, số đứng đầu là số nhà."""
    if not any(ch.isdigit() for ch in text):
        return set()
    reader = _Reader(text)
    reader.read(address_box=address_box)
    return reader.keys()


def _values(keys: Collection[str], kind: str) -> set[str]:
    return {k[len(kind) + 1 :] for k in keys if k.startswith(f"{kind}:")}


def both_give_an_address(new: Collection[str], old: Collection[str]) -> bool:
    """Lọc rẻ: đa số tin không nêu số nhà, mà bước so chạy với mọi sự vụ đang mở, dưới khóa kho."""
    kinds = ("nha:", "hem:", "duong:")
    return any(k.startswith(kinds) for k in new) and any(k.startswith(kinds) for k in old)


def _typed(value: str) -> tuple[str, str]:
    """ "lo b3" → ("lo", "b3"); "27/4" → ("", "27/4")."""
    kind, _, number = value.rpartition(" ")
    return kind, number


def _same_part(a: str, b: str) -> bool | None:
    da, db = a.rstrip(_LETTERS), b.rstrip(_LETTERS)
    if da != db:
        return False
    la, lb = a[len(da) :], b[len(db) :]
    return True if la == lb else (False if la and lb else None)


def _same_number(x: str, y: str) -> bool | None:
    """Hai số là một nhà (True), hai nhà (False), hay chưa so được (None): "45" với "45a", "số 5" với "20/5", số nhà với
    số lô."""
    kx, nx = _typed(x)
    ky, ny = _typed(y)
    if kx != ky:
        return None
    if nx == ny or kx == "lo":
        return nx == ny
    px, py = nx.split("/"), ny.split("/")
    if len(px) != len(py):
        # Người báo bỏ số hẻm; còn "14" với "14/2" là nhà mặt đường và nhà trong hẻm 14
        return None if 1 in {len(px), len(py)} and px[-1] == py[-1] else False
    parts = [_same_part(a, b) for a, b in zip(px, py, strict=True)]
    return False if False in parts else None


def _same_alley(x: str, y: str) -> bool | None:
    px, py = x.split("/"), y.split("/")
    if px == py:
        return True
    n = min(len(px), len(py))
    return None if px[:n] == py[:n] else False


def _same_street(x: str, y: str) -> bool:
    wx, wy = x.split(), y.split()
    n = min(len(wx), len(wy))
    return wx[:n] == wy[:n]


def same_street(new: Collection[str], old: Collection[str]) -> bool:
    return any(_same_street(x, y) for x in _values(new, "duong") for y in _values(old, "duong"))


def same_house(new: Collection[str], old: Collection[str]) -> set[str]:
    """Số nhà chung của hai tin, dạng hiện cho người trực ("số nhà 14", "lô b3"). Người gọi phải xét thêm cùng thôn, cùng
    đường hay cùng xã: xã nào cũng có nhà số 6."""
    if house_conflict(new, old) is not None:
        return set()
    return {
        shown_house(x) for x in _values(new, "nha") for y in _values(old, "nha") if _same_number(x, y) is True
    }


def same_alley(new: Collection[str], old: Collection[str]) -> set[str]:
    return {f"hẻm {x}" for x in _values(new, "hem") for y in _values(old, "hem") if _same_alley(x, y) is True}


def shown_house(value: str) -> str:
    kind, _, number = value.rpartition(" ")
    return {"lo": "lô ", "phong": "phòng "}.get(kind, "số nhà ") + number


def house_conflict(new: Collection[str], old: Collection[str]) -> Reason | None:
    """Mâu thuẫn mềm: hai tin nêu hai số nhà (hay hẻm, lô, phòng) khác nhau, hoặc cùng số mà hai tên đường khác nhau."""
    if not both_give_an_address(new, old):
        return None
    xs, ys = _values(new, "nha"), _values(old, "nha")
    for kind in ("", "lo", "phong"):
        a, b = ({v for v in side if _typed(v)[0] == kind} for side in (xs, ys))
        related = [m for x in a for y in b if (m := _same_number(x, y)) is not None]
        if related and not any(related):
            return _differ(map(shown_house, b), map(shown_house, a))
    a, b = _values(new, "hem"), _values(old, "hem")
    related = [m for x in a for y in b if (m := _same_alley(x, y)) is not None]
    if related and not any(related):
        return _differ((f"hẻm {v}" for v in b), (f"hẻm {v}" for v in a))
    if _values(new, "duong") and _values(old, "duong") and not same_street(new, old):
        return Reason("khác tên đường ở hai địa chỉ", R.KHAC_DUONG)
    return None


def _differ(old: Iterable[str], new: Iterable[str]) -> Reason:
    return Reason(f"khác số nhà ({', '.join(sorted(old))} và {', '.join(sorted(new))})", R.KHAC_SO_NHA)

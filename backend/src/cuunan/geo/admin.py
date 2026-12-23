"""Giải địa chỉ hành chính: tên CŨ (63 tỉnh, có huyện) → đơn vị MỚI (34 tỉnh, 2 cấp, từ 1/7/2025).

Người dân vẫn viết "xã Hòa Thịnh, huyện Tây Hòa, Phú Yên" dù Phú Yên đã nhập vào Đắk Lắk.
Thư viện ``vietnamadminunits`` (MIT) có hai hàm, mỗi hàm sai theo một kiểu (đã thử thực tế):

* ``convert_address`` (cũ → mới) đúng với chuỗi kiểu cũ nhưng không nhận chuỗi kiểu mới;
* ``parse_address`` (kiểu mới) với chuỗi kiểu cũ có thể khớp nhầm TÊN HUYỆN cũ thành tên xã
  mới trùng tên ("huyện Tây Hòa" → "Xã Tây Hòa"), và với văn bản tự do có thể khớp bậy
  ("có bà già" → "Xã Cô Ba, Cao Bằng").

Vì vậy bộ giải ở đây sinh nhiều ứng viên, CHẤM ĐIỂM bằng bằng chứng có trong chính văn bản,
loại ứng viên ngoài địa bàn hoạt động, và trả về cả điểm để tầng trên quyết định có hỏi lại không.

Người dân thường chỉ ghi TÊN XÃ TRƠN ("ở Hòa Thịnh", "KP3 Phú Lâm", "La Hai") — cả hai hàm trên
đều trượt. Bộ giải dựng thêm một danh bạ địa danh (gazetteer) của các xã/phường CŨ và MỚI thuộc
tỉnh đang hoạt động, rồi so khớp tên trơn. Tên trùng giữa hai vùng (ví dụ "Hòa Thắng" có ở Phú Hòa
cũ và ở Buôn Ma Thuột) được phân xử bằng tên huyện/tỉnh có trong câu, rồi bằng gợi ý địa bàn
(``area_hint``); vẫn hòa thì KHÔNG đoán.

Tên xã, phường trùng tên một tỉnh (phường Phú Yên mới, xã Bình Thuận cũ) chỉ được nhận khi có chữ chỉ loại
đơn vị đứng trước, hoặc có huyện của chính xã đó đứng sau (F08 R-03, ``_means_province``). Nếu không, "La Hai,
Phú Yên" bị gán vào phường Phú Yên vì tên dài hơn thắng, còn tin chỉ nêu "ở Phú Yên" thành cấp xã và không ai hỏi lại.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sqlite3
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol, TypeGuard

from cuunan.geo.ascii_fold import install as _install_ascii_fold

_install_ascii_fold()  # trước khi nạp vietnamadminunits: không dùng Unidecode (GPL, ADR-0007)

import vietnamadminunits  # noqa: E402
from vietnamadminunits import convert_address, parse_address  # noqa: E402
from vietnamadminunits.converter import converter_2025 as _vau_converter  # noqa: E402
from vietnamadminunits.parser import utils as _vau_utils  # noqa: E402

from cuunan.nlp.normalize import fold, has_diacritics  # noqa: E402


def _no_online_geocode(address: object) -> None:
    """Đứng thay geocoder trực tuyến của ``vietnamadminunits``: không gọi mạng, luôn trả None (không thấy)."""


class _OfflineGeolocator:
    """Đứng thay đối tượng ``geopy`` ``ArcGIS()`` mà thư viện tạo sẵn: ``geocode`` không gọi mạng."""

    def geocode(self, *args: object, **kwargs: object) -> None:
        """Không gọi mạng, luôn trả None."""


def disable_online_geocoder() -> None:
    """Bất biến 6 và 7: không địa chỉ nào rời máy để geocode; kết quả giải địa chỉ không phụ thuộc mạng.

    ``vietnamadminunits`` 1.0.4 có đúng một đường ra mạng. Khi xã cũ bị chia cho nhiều đơn vị mới và địa chỉ
    có phần đứng trước tên xã (thư viện coi là tên đường), ``converter_2025.convert_address_2025`` gọi
    ``get_geo_location``, tức ``geopy`` ``ArcGIS().geocode`` (requests → ``geocode.arcgis.com``), để chọn
    đơn vị mới gần nhất. Ví dụ tin S1 "KHẨN: 2 ông bà ... ở xã Hòa An, huyện Phú Hòa": máy có mạng thì địa
    chỉ người dân gửi bị gửi sang ArcGIS.

    Hàm này thay móc đó bằng hàm luôn trả None. Khi ấy thư viện dùng đơn vị mới mặc định
    (``isDefaultNewWard``), đúng như khi ArcGIS không tìm được tọa độ. Thay cả ở ``parser.utils``, nơi định
    nghĩa hàm và đối tượng ``geolocator``, phòng khi bản sau gọi từ chỗ khác. Chạy một lần khi nạp module
    này (mọi chỗ dùng thư viện trong ``cuunan`` đều qua đây); gọi lại không sao.
    ``tests/test_offline_network.py`` chặn và đếm mọi kết nối ra ngoài máy để giữ điều này.
    """
    _vau_converter.get_geo_location = _no_online_geocode
    _vau_utils.get_geo_location = _no_online_geocode
    _vau_utils.geolocator = _OfflineGeolocator()


disable_online_geocoder()


_PUNCT = re.compile(r"[^\w\s]")
_SPACES = re.compile(r"\s+")
# Dấu hiệu chuỗi viết theo địa giới CŨ: còn cấp huyện/quận/thị xã
_OLD_MARKERS = re.compile(r"\b(huyen|quan|thi xa|tx|h)\b")
# Chỗ bắt đầu một cụm địa chỉ trong câu
_ADDR_START = re.compile(r"\b(o|tai|thon|xom|ap|khu pho|kp|to|xa|phuong|p|thi tran|tt)\b")


def _clean(text: str) -> str:
    return _SPACES.sub(" ", _PUNCT.sub(" ", fold(text))).strip()


def _contains(haystack: str, needle: str | None) -> bool:
    if not needle:
        return False
    n = _clean(needle)
    return bool(n) and f" {n} " in f" {haystack} "


@dataclass(frozen=True, slots=True)
class AdminMatch:
    ward: str  # tên đầy đủ đơn vị mới, ví dụ "Xã Hòa Thịnh"
    province: str  # "Tỉnh Đắk Lắk"
    ward_code: str
    lat: float
    lon: float
    old_text: str | None  # "Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên" nếu giải từ tên cũ
    method: str  # alias | convert | parse
    score: float  # bằng chứng trong văn bản; < 2 nghĩa là chưa đủ tin


# Tên xã trùng từ thông dụng: chỉ nhận khi có tiền tố loại đơn vị ("xã Hòa Bình"), không nhận tên trơn.
_COMMON_WORD_NAMES = frozenset(
    {
        "hoa binh", "thong nhat", "doc lap", "tien bo", "quyet thang", "thanh cong", "an binh",
        "binh an", "tan tien", "doan ket", "quang trung", "le loi", "nguyen hue", "tan lap",
        "thang loi", "hung thinh", "phu loc", "an phu", "binh minh",
    }
)  # fmt: skip
_TYPE_PREFIXES = {
    "xa": ("xa", "x"),
    "phuong": ("phuong", "p"),
    "thi tran": ("thi tran", "tt"),
    "dac khu": ("dac khu",),
}
# Tên đứng sau dấu hiệu cấp huyện/tỉnh thì là tên huyện/tỉnh, không phải tên xã ("huyện Tây Hòa").
_HIGHER_LEVEL_BEFORE = re.compile(r"\b(?:huyen|h|quan|q|thi xa|tx|thanh pho|tp|tinh|t) $")
# Chữ chỉ loại đơn vị gồm hai tiếng: "xã An Phú Thành phố Tuy Hòa" không có tên "Phú Thành", "thị xã Nghi Sơn" không
# phải "xã Nghi Sơn".
_UNIT_WORDS = ("thanh pho", "thi xa", "thi tran")


@dataclass(frozen=True, slots=True)
class _Place:
    base: str  # tên trơn đã gấp: "hoa thinh"
    needles: tuple[str, ...]  # các dạng chấp nhận: "hoa thinh", "xa hoa thinh", "x hoa thinh"
    match: AdminMatch
    old_district: str | None  # tên huyện cũ (gấp) để chấm bằng chứng
    old_province: str | None
    area: frozenset[str]  # tỉnh CŨ (gấp) mà đơn vị này thuộc về — dùng cho gợi ý địa bàn


@dataclass(frozen=True, slots=True)
class _Reading:
    """Câu đã gấp, kèm chỗ đứng của tên huyện cũ, tên tỉnh và chữ chỉ loại đơn vị (``AdminResolver._read``)."""

    padded: str
    names: tuple[tuple[int, int], ...]
    units: tuple[tuple[int, int], ...]
    old_map: bool  # có tên một tỉnh không còn nữa ("Phú Yên"): người viết dùng địa giới cũ

    def mentions(self, needle: str, *, typed: bool) -> bool:
        """``needle`` có đứng trong câu như tên một xã không.

        Không tính tên đứng sau chữ chỉ cấp huyện, tỉnh. Tên trơn còn phải đứng riêng: "Tuy Hòa, Phú Yên" bỏ dấu câu
        thì có chuỗi "hoa phu" (xã Hòa Phú cũ), nhưng đó là đuôi của "Tuy Hòa" và đầu của "Phú Yên".
        """
        others = self.units if typed else self.names + self.units
        return any(
            not _HIGHER_LEVEL_BEFORE.search(self.padded[: i + 1])
            and _stands_alone(i + 1, i + 1 + len(needle), others)
            for i in _find_all(self.padded, f" {needle} ")
        )


def _stands_alone(begin: int, end: int, others: Iterable[tuple[int, int]]) -> bool:
    """Đoạn này không đè lên đoạn nào khác, trừ khi nó chứa trọn đoạn đó."""
    return all(b >= end or e <= begin or (begin <= b and e <= end) for b, e in others)


def _find_all(text: str, key: str) -> Iterator[int]:
    start = 0
    while (i := text.find(key, start)) >= 0:
        yield i
        start = i + 1


def _short_ward_needle(short_ward: str | None, ward_type: str | None) -> str | None:
    if short_ward and short_ward.isdigit():  # "Phường 9" — riêng số "9" không đủ
        return f"{ward_type or ''} {short_ward}"
    return short_ward


class AdminResolver:
    def __init__(
        self,
        operating_provinces: Iterable[str],
        aliases_csv: Path | None = None,
        *,
        area_hint: Iterable[str] = (),
        gazetteer: bool = True,
    ) -> None:
        self._provinces = {
            _clean(p).removeprefix("tinh ").removeprefix("thanh pho ") for p in operating_provinces
        }
        self._hint = frozenset(_clean(p).removeprefix("tinh ").removeprefix("thanh pho ") for p in area_hint)
        self._aliases: list[tuple[str, AdminMatch]] = []
        self._area_km2: dict[str, float] = {}  # ward_code mới → diện tích (km²), để ước bán kính xã
        self._bbox: tuple[float, float, float, float] | bool | None = False  # False = chưa tính
        if aliases_csv is not None and aliases_csv.exists():
            self._load_aliases(aliases_csv)
        self._province_names = _province_names()
        self._places: list[_Place] = self._build_gazetteer() if gazetteer and self._provinces else []
        self._districts = frozenset(pl.old_district for pl in self._places if pl.old_district)
        old_provinces = frozenset(pl.old_province for pl in self._places if pl.old_province)
        self._gone_provinces = old_provinces - self._provinces
        from cuunan.geo.area import operating_area  # area.py đọc dữ liệu gói qua các hàm của module này

        self.area = operating_area(self._provinces)  # khung địa bàn và cỡ xã, cho vị trí trung thực

    @property
    def admin_names(self) -> frozenset[str]:
        """Tên (gấp) của xã/phường, huyện cũ và tỉnh cũ trong địa bàn: "buon ma thuot", "tay hoa".

        Bộ gộp trùng dùng để không lấy "Buôn Ma Thuột" làm tên một buôn chung cho hai hộ.
        """
        names = set(self._provinces)
        for pl in self._places:
            names.update(n for n in (pl.base, pl.old_district, pl.old_province) if n)
        return frozenset(names)

    # ------------------------------------------------------------ danh bạ địa danh trong địa bàn
    def _build_gazetteer(self) -> list[_Place]:
        try:
            old_by_new = json.loads((_VAU_DATA / "converter_2025.json").read_text(encoding="utf-8"))[
                "DICT_PROVINCE"
            ]
            provinces = _vau_rows("SELECT DISTINCT provinceKey, provinceShort FROM admin_units")
        except Exception:  # dữ liệu gói thay đổi cấu trúc → chỉ mất tính năng tên trơn, không sập
            return []
        places: list[_Place] = []
        for prov in provinces:
            if _clean(prov["provinceShort"]) not in self._provinces:
                continue
            new_key = str(prov["provinceKey"])
            area_of_code: dict[str, set[str]] = {}
            for old_key in old_by_new.get(new_key, [new_key]):
                rows = _vau_rows(
                    "SELECT ward, district, province, wardShort, wardType, districtShort, provinceShort, "
                    "wardLat, wardLon FROM admin_units_legacy WHERE provinceKey = ?",
                    (old_key,),
                )
                for r in rows:
                    if r["ward"] is None:
                        continue  # huyện đảo cũ không chia xã (Lý Sơn, Côn Đảo…): đặc khu mới ở bảng dưới có đủ tọa độ
                    old_full = f"{r['ward']}, {r['district']}, {r['province']}"
                    conv = _safe(convert_address, old_full)
                    if not _complete(conv) or not self._in_scope(conv.province):
                        continue
                    code = str(conv.ward_code)
                    old_prov = _clean(r["provinceShort"])
                    area_of_code.setdefault(code, set()).add(old_prov)
                    places += _place(
                        r["wardShort"],
                        r["wardType"],
                        AdminMatch(
                            ward=conv.ward,
                            province=conv.province,
                            ward_code=code,
                            lat=float(r["wardLat"]),  # tâm xã CŨ: sát chỗ người dân hơn tâm xã mới
                            lon=float(r["wardLon"]),
                            old_text=old_full,
                            method="gazetteer",
                            score=0.0,
                        ),
                        old_district=_clean(r["districtShort"]),
                        old_province=old_prov,
                        area=frozenset({old_prov}),
                    )
            for r in _vau_rows(
                "SELECT ward, province, wardShort, wardType, wardCode, wardLat, wardLon, wardAreaKm2 "
                "FROM admin_units WHERE provinceKey = ?",
                (new_key,),
            ):
                code = str(r["wardCode"])
                if isinstance(r.get("wardAreaKm2"), int | float) and r["wardAreaKm2"] > 0:
                    self._area_km2[code] = float(r["wardAreaKm2"])
                places += _place(
                    r["wardShort"],
                    r["wardType"],
                    AdminMatch(
                        ward=r["ward"],
                        province=r["province"],
                        ward_code=code,
                        lat=float(r["wardLat"]),
                        lon=float(r["wardLon"]),
                        old_text=None,
                        method="gazetteer",
                        score=0.0,
                    ),
                    old_district=None,
                    old_province=None,
                    area=frozenset(area_of_code.get(code, set())),
                )
        return places

    def _read(self, hay: str) -> _Reading:
        padded = f" {hay} "

        def spans(words: Iterable[str]) -> tuple[tuple[int, int], ...]:
            return tuple((i + 1, i + 1 + len(w)) for w in words for i in _find_all(padded, f" {w} "))

        return _Reading(
            padded,
            names=spans(self._districts | self._province_names),
            units=spans(_UNIT_WORDS),
            old_map=any(f" {p} " in padded for p in self._gone_provinces),
        )

    def _means_province(self, base: str, reading: _Reading, old_district: str | None) -> bool:
        """Tên trơn trùng tên một tỉnh ("ở Phú Yên") thì là tên tỉnh (F08 R-03).

        Trừ khi sau nó là huyện của chính xã đó: "Yên Bài, Ba Vì" là xã, "An Nhơn, Bình Định" là tỉnh dù thị xã An
        Nhơn có phường Bình Định. Người ở phường Phú Yên mới vẫn được nhận khi viết "phường Phú Yên".
        """
        if base not in self._province_names:
            return False
        if old_district is None or old_district == base:
            return True
        at = reading.padded.find(f" {base} ")
        return reading.padded.find(f" {old_district} ", at + 1) < 0

    def _means_district(self, base: str, reading: _Reading, wards_named: Iterable[_Place]) -> bool:
        """Tên trơn trùng tên một huyện cũ thì là tên huyện khi câu còn nêu một xã của chính huyện đó ("Ea Lâm, Sông
        Hinh"), hoặc khi người viết dùng địa giới cũ ("Tuy Hòa, Phú Yên": phường Tuy Hòa mới chưa từng thuộc tỉnh Phú
        Yên). Chỉ "ở Tây Hòa" thì vẫn nhận là xã Tây Hòa mới.
        """
        if base not in self._districts:
            return False
        return reading.old_map or any(pl.old_district == base and pl.base != base for pl in wards_named)

    def _gazetteer_match(self, reading: _Reading) -> AdminMatch | None:
        padded = reading.padded
        hits: list[tuple[_Place, bool]] = []
        for pl in self._places:
            for needle in pl.needles:
                typed = needle != pl.base
                if reading.mentions(needle, typed=typed):
                    hits.append((pl, typed))
                    break
        hits = [
            (pl, typed)
            for pl, typed in hits
            if typed or not self._means_province(pl.base, reading, pl.old_district)
        ]
        named = [pl for pl, _ in hits]
        hits = [
            (pl, typed) for pl, typed in hits if typed or not self._means_district(pl.base, reading, named)
        ]
        if not hits:
            return None
        longest = max(len(pl.base) for pl, _ in hits)  # "hòa hiệp trung" thắng "hòa hiệp"
        best: dict[str, tuple[float, AdminMatch]] = {}
        for pl, typed in hits:
            if len(pl.base) != longest:
                continue
            score = (
                2.0
                + 0.5 * typed
                + 1.0 * bool(pl.old_district and f" {pl.old_district} " in padded)
                + 1.0 * bool(pl.old_province and f" {pl.old_province} " in padded)
                + 0.5 * bool(pl.area & self._hint)
            )
            code = pl.match.ward_code
            if code not in best or score > best[code][0]:
                best[code] = (score, replace(pl.match, score=score))
        ranked = sorted(best.values(), key=lambda t: t[0], reverse=True)
        if len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
            return None  # trùng tên, không đủ bằng chứng phân xử → không đoán
        return ranked[0][1]

    def _names_ward(self, base: str, ward_type: str | None, reading: _Reading) -> bool:
        """Câu có nêu tên này như tên xã không: có chữ chỉ loại đơn vị, hoặc tên trơn không phải tên tỉnh, huyện."""
        if any(
            reading.mentions(f"{p} {base}", typed=True)
            for p in _TYPE_PREFIXES.get(_clean(ward_type or ""), ())
        ):
            return True
        if self._means_province(base, reading, None) or self._means_district(base, reading, ()):
            return False
        return reading.mentions(base, typed=False)

    # ------------------------------------------------------------ gazetteer địa phương
    def _load_aliases(self, path: Path) -> None:
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                try:
                    match = AdminMatch(
                        ward=row["new_ward"],
                        province=row["new_province"],
                        ward_code=str(row["ward_code"]),
                        lat=float(row["lat"]),
                        lon=float(row["lon"]),
                        old_text=", ".join(
                            x
                            for x in (row.get("old_ward"), row.get("old_district"), row.get("old_province"))
                            if x
                        )
                        or None,
                        method="alias",
                        score=3.0,
                    )
                except (KeyError, ValueError):
                    continue
                alias = _clean(row.get("alias_text", ""))
                if len(alias) >= 4:
                    self._aliases.append((alias, match))
        self._aliases.sort(key=lambda t: len(t[0]), reverse=True)  # khớp dài nhất trước

    def _in_scope(self, province: str | None) -> bool:
        if not self._provinces:
            return True
        p = _clean(province or "").removeprefix("tinh ").removeprefix("thanh pho ")
        return p in self._provinces

    # ------------------------------------------------------------ tra cứu cho ô tìm địa chỉ (cục bộ)
    def search(self, query: str, limit: int = 8) -> list[GazetteerHit]:
        """Gợi ý xã/phường CŨ và MỚI trong địa bàn theo tên (nhận cả chữ không dấu, không cần mạng).

        Xếp hạng: trùng hẳn tên > tên bắt đầu bằng truy vấn > tên nằm trọn trong truy vấn (cộng điểm
        khi truy vấn có cả tên huyện/tỉnh cũ: "hoa thinh tay hoa") > truy vấn nằm trong tên.
        """
        q = _QUERY_TYPE_PREFIX.sub("", _clean(query)).strip()
        if len(q) < 2 or not self._places:
            return []
        padded = f" {q} "
        exact = " ".join(unicodedata.normalize("NFC", query).lower().split()) if has_diacritics(query) else ""
        scored: dict[str, tuple[float, GazetteerHit]] = {}
        for pl in self._places:
            if pl.base == q:
                score = 100.0
            elif pl.base.startswith(q):
                score = 80.0
            elif f" {pl.base} " in padded:
                score = 70.0
            elif len(q) >= 3 and q in pl.base:
                score = 50.0
            else:
                continue
            score += 10.0 * bool(pl.old_district and f" {pl.old_district} " in padded)
            score += 5.0 * bool(pl.old_province and f" {pl.old_province} " in padded)
            score += 2.0 * bool(pl.area & self._hint)
            score += 1.0 * (pl.match.old_text is None)  # cùng điểm thì ưu tiên tên mới
            hit = _hit(pl, score)
            if exact and exact in hit.label.lower():  # gõ có dấu đúng thì xếp trên tên trùng khi bỏ dấu
                score += 3.0
                hit = replace(hit, score=score)
            if hit.ref not in scored or score > scored[hit.ref][0]:
                scored[hit.ref] = (score, hit)
        ranked = sorted(scored.values(), key=lambda t: (-t[0], t[1].label))
        return [h for _, h in ranked[: max(limit, 0)]]

    def lookup(self, ref: str) -> GazetteerHit | None:
        """Tra ngược mã ``local:<ward_code>`` (xã mới) hoặc ``local:<ward_code>:<tên-xã-cũ>``."""
        if not ref.startswith("local:"):
            return None
        for pl in self._places:
            hit = _hit(pl, 0.0)
            if hit.ref == ref:
                return hit
        return None

    def commune_radius_m(self, ward_code: str | None) -> int | None:
        """Bán kính tương đương của xã mới (từ diện tích), dùng làm độ bất định của ứng viên cấp xã."""
        area = self._area_km2.get(ward_code or "")
        return int(math.sqrt(area / math.pi) * 1000) if area else None

    def in_scope(self, province: str | None) -> bool:
        return bool(province) and self._in_scope(province)

    def operating_bbox(self) -> tuple[float, float, float, float] | None:
        """Khung bao (lat_min, lon_min, lat_max, lon_max) của các tỉnh CŨ hợp thành địa bàn, nới 0,05°."""
        if self._bbox is False:
            self._bbox = self._compute_bbox()
        return self._bbox if isinstance(self._bbox, tuple) else None

    def _compute_bbox(self) -> tuple[float, float, float, float] | None:
        if not self._provinces:
            return None
        boxes: list[tuple[float, float, float, float]] = []
        try:
            old_by_new = json.loads((_VAU_DATA / "converter_2025.json").read_text(encoding="utf-8"))[
                "DICT_PROVINCE"
            ]
            for prov in _vau_rows("SELECT DISTINCT provinceKey, provinceShort FROM admin_units"):
                if _clean(prov["provinceShort"]) not in self._provinces:
                    continue
                for old_key in old_by_new.get(str(prov["provinceKey"]), [prov["provinceKey"]]):
                    for r in _vau_rows(
                        "SELECT DISTINCT provinceBounds FROM admin_units_legacy WHERE provinceKey = ?",
                        (str(old_key),),
                    ):
                        if box := _parse_bounds(r.get("provinceBounds")):
                            boxes.append(box)
        except Exception:  # dữ liệu gói đổi cấu trúc → dùng tâm xã trong danh bạ
            boxes = []
        if not boxes:
            pts = [(pl.match.lat, pl.match.lon) for pl in self._places]
            if not pts:
                return None
            boxes = [
                (
                    min(p[0] for p in pts) - 0.2,
                    min(p[1] for p in pts) - 0.2,
                    max(p[0] for p in pts) + 0.2,
                    max(p[1] for p in pts) + 0.2,
                )
            ]
        m = 0.05
        return (
            min(b[0] for b in boxes) - m,
            min(b[1] for b in boxes) - m,
            max(b[2] for b in boxes) + m,
            max(b[3] for b in boxes) + m,
        )

    # ------------------------------------------------------------ giải
    def resolve(self, text: str) -> AdminMatch | None:
        hay = _clean(text)
        if not hay:
            return None
        for alias, match in self._aliases:
            if f" {alias} " in f" {hay} ":
                return match
        reading = self._read(hay)
        best = self._gazetteer_match(reading) if self._places else None  # hòa điểm thì ưu tiên danh bạ
        for chunk in self._chunks(text, hay):
            for cand in self._candidates(chunk, hay, reading):
                if best is None or cand.score > best.score:
                    best = cand
        return best

    @staticmethod
    def _chunks(text: str, hay: str) -> list[str]:
        chunks = [text]
        m = _ADDR_START.search(hay)
        if m:
            words = hay[m.start() :].split()
            chunks.append(" ".join(words[:14]))
        return chunks

    def _candidates(self, chunk: str, hay: str, reading: _Reading) -> list[AdminMatch]:
        out: list[AdminMatch] = []
        old_style = bool(_OLD_MARKERS.search(hay))
        conv = _safe(convert_address, chunk)
        if _complete(conv) and self._in_scope(conv.province):
            old = getattr(conv, "OldAdminUnit", None)
            score = 0.0
            if old is not None:
                score += 2.0 * _contains(hay, _short_ward_needle(old.short_ward, old.ward_type))
                score += 1.0 * _contains(hay, old.short_district)
                score += 1.0 * _contains(hay, old.short_province)
            score += 0.25 * old_style
            out.append(
                AdminMatch(
                    ward=conv.ward,
                    province=conv.province,
                    ward_code=str(conv.ward_code),
                    lat=float(conv.latitude),
                    lon=float(conv.longitude),
                    # huyện đảo cũ không chia xã nên ``old.ward`` trống
                    old_text=", ".join(filter(None, (old.ward, old.district, old.province))) if old else None,
                    method="convert",
                    score=score,
                )
            )
        parsed = _safe(parse_address, chunk)
        if _complete(parsed) and self._in_scope(parsed.province):
            needle = _short_ward_needle(parsed.short_ward, parsed.ward_type)
            score = 2.0 * _contains(hay, needle) + 1.0 * _contains(hay, parsed.short_province)
            # Tên xã mới trùng tên huyện cũ có trong câu ("huyện Tây Hòa"), hay câu chỉ nêu tên tỉnh, tên huyện
            # viết trơn → gần như chắc là khớp nhầm
            n = _clean(needle or "")
            after_district_word = re.search(rf"\b(huyen|h|quan|thi xa|tx) {re.escape(n)}\b", hay)
            if n and (after_district_word or not self._names_ward(n, parsed.ward_type, reading)):
                score -= 2.5
            out.append(
                AdminMatch(
                    ward=parsed.ward,
                    province=parsed.province,
                    ward_code=str(parsed.ward_code),
                    lat=float(parsed.latitude),
                    lon=float(parsed.longitude),
                    old_text=None,
                    method="parse",
                    score=score,
                )
            )
        return out


@dataclass(frozen=True, slots=True)
class GazetteerHit:
    """Một mục danh bạ cục bộ: xã MỚI, hoặc xã CŨ kèm đơn vị mới mà nó đã nhập vào."""

    ref: str  # local:<ward_code> | local:<ward_code>:<ten-xa-cu>
    label: str  # "Xã Hòa Thịnh" hoặc "Xã Hòa Đồng (cũ)"
    secondary: str  # "Tỉnh Đắk Lắk" hoặc "Huyện Tây Hòa, Tỉnh Phú Yên → nay là Xã Hòa Thịnh, Tỉnh Đắk Lắk"
    ward: str  # tên đầy đủ xã MỚI
    province: str  # tên đầy đủ tỉnh MỚI
    ward_code: str
    lat: float  # tâm xã (xã cũ: tâm xã cũ, sát chỗ người dân hơn)
    lon: float
    old_ward: str | None
    old_district: str | None
    old_province: str | None
    score: float


_QUERY_TYPE_PREFIX = re.compile(r"^(xa|x|phuong|p|thi tran|tt|dac khu)\s+")


def _hit(pl: _Place, score: float) -> GazetteerHit:
    m = pl.match
    if m.old_text is None:
        return GazetteerHit(
            ref=f"local:{m.ward_code}",
            label=m.ward,
            secondary=m.province,
            ward=m.ward,
            province=m.province,
            ward_code=m.ward_code,
            lat=m.lat,
            lon=m.lon,
            old_ward=None,
            old_district=None,
            old_province=None,
            score=score,
        )
    parts = [p.strip() for p in m.old_text.split(",")]
    old_ward, old_district, old_province = [*parts, None, None, None][:3]
    return GazetteerHit(
        ref=f"local:{m.ward_code}:{pl.base.replace(' ', '-')}",
        label=f"{old_ward} (cũ)",
        secondary=f"{', '.join(p for p in (old_district, old_province) if p)} → nay là {m.ward}, {m.province}",
        ward=m.ward,
        province=m.province,
        ward_code=m.ward_code,
        lat=m.lat,
        lon=m.lon,
        old_ward=old_ward,
        old_district=old_district,
        old_province=old_province,
        score=score,
    )


def _parse_bounds(raw: object) -> tuple[float, float, float, float] | None:
    """ "12.70,108.67 – 13.69,109.45" → (lat_min, lon_min, lat_max, lon_max)."""
    nums = re.findall(r"-?\d+(?:\.\d+)?", str(raw or ""))
    if len(nums) != 4:
        return None
    a, b, c, d = map(float, nums)
    return min(a, c), min(b, d), max(a, c), max(b, d)


def _place(
    ward_short: str,
    ward_type: str | None,
    match: AdminMatch,
    *,
    old_district: str | None,
    old_province: str | None,
    area: frozenset[str],
) -> list[_Place]:
    base = _clean(ward_short)
    if not base:
        return []
    needles: list[str] = [f"{p} {base}" for p in _TYPE_PREFIXES.get(_clean(ward_type or ""), ())]
    bare_ok = not base.isdigit() and len(base.split()) >= 2 and base not in _COMMON_WORD_NAMES
    if bare_ok:
        needles.append(base)
    if not needles:
        return []
    return [_Place(base, tuple(needles), match, old_district, old_province, area)]


_VAU_DATA = Path(vietnamadminunits.__file__).parent / "data"


def _vau_rows(sql: str, params: tuple[str, ...] = ()) -> list[dict]:
    """Đọc CSDL đi kèm gói (chỉ đọc, có tham số) — thay cho ``database.query`` không nhận tham số."""
    uri = f"{(_VAU_DATA / 'dataset.db').as_uri()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


@lru_cache(maxsize=1)
def _province_names() -> frozenset[str]:
    """Tên (gấp) của 63 tỉnh, thành cũ và 34 tỉnh, thành mới, đọc từ dữ liệu đi kèm thư viện."""
    try:
        return frozenset(
            _clean(r["provinceShort"])
            for table in ("admin_units", "admin_units_legacy")
            for r in _vau_rows(f"SELECT DISTINCT provinceShort FROM {table}")  # noqa: S608 - tên bảng cố định ở trên
        )
    except Exception:  # dữ liệu gói thay đổi cấu trúc → chỉ mất lớp chặn này, không sập
        return frozenset()


def _complete(unit: Any) -> TypeGuard[_Unit]:
    """Kết quả của thư viện có đủ trường để dựng ``AdminMatch`` (mọi trường đều có thể là None)."""
    return unit is not None and all(
        getattr(unit, f, None) is not None for f in ("ward", "province", "ward_code", "latitude", "longitude")
    )


class _Unit(Protocol):
    ward: str
    province: str
    ward_code: str
    latitude: float
    longitude: float
    short_ward: str | None
    ward_type: str | None
    short_province: str | None


def _safe(fn, text: str):  # type: ignore[no-untyped-def]
    try:
        return fn(text)
    except Exception:  # thư viện ném nhiều kiểu lỗi khác nhau khi không khớp
        return None


@lru_cache(maxsize=4)
def get_resolver(
    provinces: tuple[str, ...], aliases_csv: str | None, area_hint: tuple[str, ...] = ()
) -> AdminResolver:
    return AdminResolver(provinces, Path(aliases_csv) if aliases_csv else None, area_hint=area_hint)

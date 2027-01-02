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
import re
import sqlite3
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Any, Protocol, TypeGuard

from cuunan.geo.ascii_fold import install as _install_ascii_fold

_install_ascii_fold()  # trước khi nạp vietnamadminunits: không dùng Unidecode (GPL, ADR-0007)

import vietnamadminunits  # noqa: E402
from vietnamadminunits import convert_address, parse_address  # noqa: E402
from vietnamadminunits.converter import converter_2025 as _vau_converter  # noqa: E402
from vietnamadminunits.parser import utils as _vau_utils  # noqa: E402

from cuunan.config import Settings  # noqa: E402
from cuunan.geo import former_units  # noqa: E402
from cuunan.geo.boundaries import CommuneMap  # noqa: E402
from cuunan.geo.hamlets import HamletMap  # noqa: E402
from cuunan.geo.reading import WARD_TYPES, Reading, accent_key, read  # noqa: E402
from cuunan.geo.reading import clean as _clean  # noqa: E402
from cuunan.geo.spelling import Respeller  # noqa: E402
from cuunan.nlp.normalize import has_diacritics  # noqa: E402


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


# Dấu hiệu chuỗi viết theo địa giới CŨ: còn cấp huyện/quận/thị xã
_OLD_MARKERS = re.compile(r"\b(huyen|quan|thi xa|tx|h)\b")
# Chỗ bắt đầu một cụm địa chỉ trong câu
_ADDR_START = re.compile(r"\b(o|tai|thon|xom|ap|khu pho|kp|to|xa|phuong|p|thi tran|tt)\b")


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
    # Xã cũ bị chia: (mã, tên) các xã mới KHÁC cũng nhận một phần của nó. ``ward`` khi đó chỉ là một khả năng.
    also: tuple[tuple[str, str], ...] = ()
    hinted: bool = False  # được cộng điểm vì thuộc địa bàn ưu tiên (``area_hint``)
    twin: AdminMatch | None = None  # xã trùng tên ở nơi khác, thua chỉ vì không thuộc địa bàn ưu tiên


# Tên xã trùng từ thông dụng: chỉ nhận khi có tiền tố loại đơn vị ("xã Hòa Bình"), không nhận tên trơn.
_COMMON_WORD_NAMES = frozenset(
    {
        "hoa binh", "thong nhat", "doc lap", "tien bo", "quyet thang", "thanh cong", "an binh",
        "binh an", "tan tien", "doan ket", "quang trung", "le loi", "nguyen hue", "tan lap",
        "thang loi", "hung thinh", "phu loc", "an phu", "binh minh",
    }
)  # fmt: skip
# Trừ điểm khi chính câu nói ngược lại ứng viên (đo trên địa chỉ thật, ``specs/008-admin-unit-location/research.md`` R-10)
OTHER_DISTRICT_PENALTY = 1.0  # câu nêu một huyện khác: người dân hay gọi lẫn huyện cạnh, nên chưa đủ để loại
OTHER_DISTRICT_TYPED_PENALTY = 1.5  # "Thành phố Nha Trang" viết đủ chữ chỉ cấp huyện
OTHER_TYPE_PENALTY = 1.0  # "phường Phước Tân" mà trong danh bạ chỉ có "xã Phước Tân"
DOUBT_PENALTY = 1.0  # tên nằm trong tên đường, hoặc lệch dấu người gửi gõ, mà không có tên nào khác khớp hơn
HINT_BONUS = 0.5  # xã thuộc địa bàn ưu tiên (``area_hint``): chỉ đủ phá hòa giữa hai xã trùng tên


@dataclass(frozen=True, slots=True)
class _Place:
    """Một tên đơn vị cấp xã trong danh bạ, cũ hay mới, và đơn vị mới mà nó dẫn tới."""

    base: str  # tên trơn đã gấp: "hoa thinh"
    needles: tuple[str, ...]  # các dạng chấp nhận: "xa hoa thinh", "x hoa thinh", "hoa thinh"
    match: AdminMatch
    unit: str  # loại đơn vị (gấp): "xa", "phuong", "thi tran", "dac khu"
    accented: str  # tên trơn còn dấu, dạng so sánh (``accent_key``); rỗng khi nguồn không có dấu
    old_district: str | None  # tên huyện cũ (gấp); None với xã mới
    old_province: str | None
    area: frozenset[str]  # tỉnh CŨ (gấp) mà đơn vị này thuộc về — dùng cho gợi ý địa bàn
    districts: frozenset[str]  # mọi tên huyện cũ (gấp) có thể đi kèm: xã mới có thể gồm xã cũ của hai huyện
    provinces: frozenset[str]  # tên tỉnh (gấp) đi kèm: tỉnh cũ của xã cũ, tỉnh hiện nay của xã mới
    former: bool = False  # đã nhập vào đơn vị khác TRƯỚC 1/7/2025 (``former_units``)

    def accepts(self, needle: str, reading: Reading) -> bool:
        """Tên trơn của đơn vị đã bỏ từ lâu chỉ được nhận khi câu nêu cả huyện của nó ("An Hải, Tuy An")."""
        if self.former and needle == self.base and not (self.districts & reading.districts.keys()):
            return False
        return reading.names_ward(needle, typed=needle != self.base)


@dataclass(frozen=True, slots=True)
class _Hit:
    """Một đơn vị trong danh bạ có tên đứng trong câu, và dạng tên đã khớp ("xã Hòa Thịnh" hay "Hòa Thịnh")."""

    place: _Place
    needle: str

    @property
    def typed(self) -> bool:
        return self.needle != self.place.base

    def doubtful(self, reading: Reading) -> bool:
        """Mọi chỗ khớp đều đáng ngờ: nằm trong tên đường, viết hoa nửa chừng ("sông Trà"), hay lệch dấu người gửi gõ."""
        return all(
            (not self.typed and (reading.in_street_name(at) or reading.split_by_case(at, self.place.base)))
            or reading.other_accents(at + len(self.needle) - len(self.place.base), self.place.accented)
            for at in reading.ward_spots(self.needle, typed=self.typed)
        )

    def contradicted(self, reading: Reading) -> float:
        """Điểm trừ khi chính câu nói ngược lại: nêu một huyện cũ khác, hay gọi tên này bằng loại đơn vị khác.

        Phường nhập đi trước 2025 không còn trong danh bạ, nên "Phường Phước Tân, Thành phố Nha Trang" chỉ khớp được
        "Xã Phước Tân" của huyện Bác Ái, cách 60 km.
        """
        kinds = set() if self.typed else reading.ward_types_of(self.place.base)
        out = OTHER_TYPE_PENALTY * (bool(kinds) and self.place.unit not in kinds)
        others = {d: typed for d, typed in reading.districts.items() if d != self.place.base}
        if others and not (self.place.districts & others.keys()):
            out += OTHER_DISTRICT_TYPED_PENALTY if any(others.values()) else OTHER_DISTRICT_PENALTY
        return out


def _drop_nested(hits: list[_Hit], reading: Reading) -> list[_Hit]:
    """Bỏ tên mà mọi chỗ đứng đều nằm trọn trong một tên xã dài hơn cũng khớp: "hòa hiệp trung" thắng "hòa hiệp"."""
    spans = {
        h.place.base: {(at, at + len(h.place.base)) for at in reading.ward_spots(h.place.base, typed=False)}
        for h in hits
    }
    every = {span for own in spans.values() for span in own}

    def nested(base: str) -> bool:
        own = spans[base]
        return bool(own) and all(
            any(b <= x and y <= e and (b, e) != (x, y) for b, e in every) for x, y in own
        )

    return [h for h in hits if not nested(h.place.base)]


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
        boundaries: CommuneMap | None = None,
        hamlets: HamletMap | None = None,
    ) -> None:
        self._provinces = {
            _clean(p).removeprefix("tinh ").removeprefix("thanh pho ") for p in operating_provinces
        }
        self._hint = frozenset(_clean(p).removeprefix("tinh ").removeprefix("thanh pho ") for p in area_hint)
        self._boundaries = boundaries
        self._aliases: list[tuple[str, AdminMatch]] = []
        if aliases_csv is not None and aliases_csv.exists():
            self._load_aliases(aliases_csv)
        self._province_names = _province_names()
        self._places, names = self._build_gazetteer() if gazetteer and self._provinces else ([], set())
        self._respell = Respeller(names, _syllables() if names else ()).fix
        self._districts = frozenset(d for pl in self._places for d in pl.districts)
        old_provinces = frozenset(pl.old_province for pl in self._places if pl.old_province)
        self._gone_provinces = old_provinces - self._provinces
        from cuunan.geo.area import operating_area  # area.py đọc dữ liệu gói qua các hàm của module này

        self.area = operating_area(self._provinces, boundaries, hamlets)  # ranh giới, khung bao, cỡ xã, thôn

    @classmethod
    def for_area(cls, s: Settings) -> AdminResolver:
        """Bộ giải theo cấu hình. Bàn trực và lệnh đo (``geo.evaluate``) cùng dựng ở đây, nên số đo là của bản đang chạy."""
        return cls(
            s.operating_provinces,
            s.reference_file("admin_aliases.csv"),
            area_hint=s.area_hint_old_provinces,
            boundaries=CommuneMap.load(
                s.reference_file("communes.geojson"), s.reference_file("communes-giap-ranh.geojson")
            ),
            hamlets=HamletMap.load(s.reference_file("thon.csv")),
        )

    @cached_property
    def admin_names(self) -> frozenset[str]:
        """Tên (gấp) của xã/phường, huyện cũ và tỉnh cũ trong địa bàn: "buon ma thuot", "tay hoa".

        Bộ gộp trùng dùng để không lấy "Buôn Ma Thuột" làm tên một buôn chung cho hai hộ.
        """
        names = set(self._provinces)
        for pl in self._places:
            names.update(n for n in (pl.base, pl.old_province, *pl.districts) if n)
        return frozenset(names)

    # ------------------------------------------------------------ danh bạ địa danh trong địa bàn
    def _build_gazetteer(self) -> tuple[list[_Place], set[str]]:
        """Danh bạ của địa bàn, và cách ghi còn dấu của mọi tên xã, huyện trong đó."""
        try:
            old_by_new = _converter_tables()["DICT_PROVINCE"]
            provinces = _vau_rows("SELECT DISTINCT provinceKey, provinceShort FROM admin_units")
        except Exception:  # dữ liệu gói thay đổi cấu trúc → chỉ mất tính năng tên trơn, không sập
            return [], set()
        syllables = _syllables()
        places: list[_Place] = []
        names_seen: set[str] = set()
        for prov in provinces:
            if _clean(prov["provinceShort"]) not in self._provinces:
                continue
            new_key = str(prov["provinceKey"])
            area_of_code: dict[str, set[str]] = {}
            districts_of_code: dict[str, set[str]] = {}
            for old_key in old_by_new.get(new_key, [new_key]):
                rows = _vau_rows(
                    "SELECT ward, district, province, wardShort, wardType, districtShort, provinceShort, "
                    "wardLat, wardLon, wardAlias, districtAlias FROM admin_units_legacy WHERE provinceKey = ?",
                    (old_key,),
                )
                for r in rows:
                    if r["ward"] is None:
                        continue  # huyện đảo cũ không chia xã (Lý Sơn, Côn Đảo…): đặc khu mới ở bảng dưới có đủ tọa độ
                    old_full = f"{r['ward']}, {r['district']}, {r['province']}"
                    conv = _safe(convert_address, old_full)
                    if not _complete(conv) or not self._in_scope(conv.province):
                        continue
                    names_seen.update((r["wardShort"], r["districtShort"]))
                    district, province = _clean(r["districtShort"]), _clean(r["provinceShort"])
                    districts = {district, *former_units.district_names(r["districtAlias"], syllables)}
                    match = self._with_heirs(
                        AdminMatch(
                            ward=conv.ward,
                            province=conv.province,
                            ward_code=str(conv.ward_code),
                            lat=float(r["wardLat"]),  # tâm xã CŨ: sát chỗ người dân hơn tâm xã mới
                            lon=float(r["wardLon"]),
                            old_text=old_full,
                            method="gazetteer",
                            score=0.0,
                        )
                    )
                    for code in (match.ward_code, *(c for c, _ in match.also)):
                        area_of_code.setdefault(code, set()).add(province)
                        districts_of_code.setdefault(code, set()).update(districts)
                    names = [(_clean(r["wardType"] or ""), r["wardShort"], False)]
                    names += [(u, n, True) for u, n in former_units.ward_names(r["wardAlias"], syllables)]
                    places += (
                        place
                        for unit, name, former in names
                        if (
                            place := _place(
                                name,
                                unit,
                                match,
                                old_district=district,
                                old_province=province,
                                area=frozenset({province}),
                                districts=frozenset(districts),
                                provinces=frozenset({province}),
                                former=former,
                            )
                        )
                    )
            for r in _vau_rows(
                "SELECT ward, province, wardShort, wardType, wardCode, wardLat, wardLon "
                "FROM admin_units WHERE provinceKey = ?",
                (new_key,),
            ):
                code = str(r["wardCode"])
                names_seen.add(r["wardShort"])
                place = _place(
                    r["wardShort"],
                    _clean(r["wardType"] or ""),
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
                    districts=frozenset(districts_of_code.get(code, set())),
                    provinces=frozenset({_clean(prov["provinceShort"])}),
                )
                places += [place] if place else []
        return places, names_seen

    def _with_heirs(self, match: AdminMatch) -> AdminMatch:
        """Ghi đủ các xã mới đã nhận một xã cũ bị chia, và chọn xã đang chứa tâm xã cũ.

        Thư viện luôn trả một xã. Trên địa chỉ thật, xã đó chỉ đúng khoảng hai phần ba số lần (R-10); có khi nó còn không
        chứa điểm ta ghim: "Hòa Trị, Phú Hòa" ra Phường Tuy Hòa trong khi tâm xã cũ nằm ở Xã Phú Hòa 2.
        """
        heirs = _split_units().get(_clean(match.old_text or ""), ())
        if not heirs:
            return match
        under = self._boundaries.at(match.lat, match.lon) if self._boundaries is not None else None
        code, ward = next(
            (h for h in heirs if under is not None and h[0] == under.code), (match.ward_code, match.ward)
        )
        return replace(match, ward_code=code, ward=ward, also=tuple(h for h in heirs if h[0] != code))

    def _means_province(self, base: str, reading: Reading, old_district: str | None) -> bool:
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

    def _means_district(self, base: str, reading: Reading, wards_named: Iterable[_Place]) -> bool:
        """Tên trơn trùng tên một huyện cũ thì là tên huyện khi câu còn nêu một xã của chính huyện đó ("Ea Lâm, Sông
        Hinh"), hoặc khi người viết dùng địa giới cũ ("Tuy Hòa, Phú Yên": phường Tuy Hòa mới chưa từng thuộc tỉnh Phú
        Yên). Tên đứng sau một tên nhỏ hơn ("thôn 5, Ea Kar", "Bàu Cá, Long Thành, Đồng Nai") cũng là tên huyện: xã mới
        thường lấy tên huyện cũ, nhưng trên địa chỉ thật kiểu này chỉ một phần ba nằm trong xã đó (R-10). Chỉ "ở Tây
        Hòa" hay "xã Tây Hòa" thì vẫn nhận là xã Tây Hòa mới.
        """
        if base not in self._districts:
            return False
        return (
            reading.old_map
            or any(base in pl.districts and pl.base != base for pl in wards_named)
            or reading.after_a_place(base)
        )

    def _named(self, reading: Reading) -> list[tuple[str, AdminMatch]]:
        """Mọi mục danh bạ có tên trong câu, kèm tên trơn đã khớp, khớp nhất đứng trước. Một xã mới có thể có hai mục (tên
        cũ và tên mới), một tên có thể thuộc hai xã."""
        hits: list[_Hit] = []
        for pl in self._places:
            needle = next((n for n in pl.needles if pl.accepts(n, reading)), None)
            if needle is not None:
                hits.append(_Hit(pl, needle))
        hits = [
            h
            for h in hits
            if h.typed or not self._means_province(h.place.base, reading, h.place.old_district)
        ]
        named = [h.place for h in hits]
        hits = [h for h in hits if h.typed or not self._means_district(h.place.base, reading, named)]
        out: list[tuple[str, AdminMatch]] = []
        for h in _drop_nested(hits, reading):
            pl = h.place
            score = (
                2.0
                + 0.5 * h.typed
                + 1.0 * (pl.old_district is not None and bool(pl.districts & reading.districts.keys()))
                + 1.0 * any(f" {p} " in reading.padded for p in pl.provinces)
                + HINT_BONUS * (hinted := bool(pl.area & self._hint))
                - h.contradicted(reading)
                - DOUBT_PENALTY * h.doubtful(reading)
            )
            out.append((pl.base, replace(pl.match, score=score, hinted=hinted)))
        return sorted(out, key=lambda named: named[1].score, reverse=True)

    def communes_named(self, text: str) -> list[tuple[str, AdminMatch]]:
        """(tên trơn đã gấp, xã) của mọi xã mà tin nêu tên, khớp nhất đứng trước."""
        reading = read(
            self._respell(text),
            districts=self._districts,
            provinces=self._province_names,
            gone=self._gone_provinces,
        )
        return [(base, m) for base, m in self._named(reading) if m.score >= 2]

    def _gazetteer_match(self, reading: Reading) -> tuple[AdminMatch | None, float]:
        """Xã khớp nhất trong danh bạ và mức điểm mà ứng viên của thư viện phải vượt.

        Hòa điểm giữa hai xã ("Tân Thành, Lâm Đồng": tên xã mới, cũng là tên một xã cũ cách đó 114 km) thì trả ``None``
        kèm mức điểm của trận hòa: thư viện chọn một trong hai mà không có thêm bằng chứng, nên không được quyền phá hòa.
        """
        best: dict[str, tuple[str, AdminMatch]] = {}
        for base, match in self._named(reading):
            best.setdefault(match.ward_code, (base, match))
        ranked = list(best.values())
        if not ranked:
            return None, 0.0
        name, top = ranked[0]
        if len(ranked) > 1 and top.score == ranked[1][1].score:
            return None, top.score  # trùng tên, không đủ bằng chứng phân xử → không đoán
        twin = next(
            (
                m
                for base, m in ranked[1:]
                if base == name and top.hinted and not m.hinted and m.score + HINT_BONUS >= top.score
            ),
            None,
        )
        return replace(top, twin=twin), top.score

    def _names_ward(self, base: str, ward_type: str | None, reading: Reading) -> bool:
        """Câu có nêu tên này như tên xã không: có chữ chỉ loại đơn vị, hoặc tên trơn không phải tên tỉnh, huyện."""
        if any(
            reading.names_ward(f"{p} {base}", typed=True) for p in WARD_TYPES.get(_clean(ward_type or ""), ())
        ):
            return True
        if self._means_province(base, reading, None) or self._means_district(base, reading, ()):
            return False
        return reading.names_ward(base, typed=False)

    # ------------------------------------------------------------ gazetteer địa phương
    def _load_aliases(self, path: Path) -> None:
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                try:
                    old = (row.get("old_ward"), row.get("old_district"), row.get("old_province"))
                    match = self._with_heirs(
                        AdminMatch(
                            ward=row["new_ward"],
                            province=row["new_province"],
                            ward_code=str(row["ward_code"]),
                            lat=float(row["lat"]),
                            lon=float(row["lon"]),
                            old_text=", ".join(x for x in old if x) or None,
                            method="alias",
                            score=3.0,
                        )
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
        query = self._respell(query)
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

    def in_scope(self, province: str | None) -> bool:
        return bool(province) and self._in_scope(province)

    # ------------------------------------------------------------ giải
    def resolve(self, text: str) -> AdminMatch | None:
        text = self._respell(text)  # "Cư Mgar", "BMT" về cách ghi của danh bạ
        hay = _clean(text)
        if not hay:
            return None
        for alias, match in self._aliases:
            if f" {alias} " in f" {hay} ":
                return match
        reading = read(
            text, districts=self._districts, provinces=self._province_names, gone=self._gone_provinces
        )
        hay = reading.padded.strip()
        best, bar = self._gazetteer_match(reading) if self._places else (None, 0.0)
        for chunk in self._chunks(text, hay):
            for cand in self._candidates(chunk, hay, reading):
                if best is not None and best.old_text is not None and cand.old_text == best.old_text:
                    bar = max(bar, cand.score)  # cùng một xã cũ: giữ mục của danh bạ, vì nó mang tâm xã cũ
                    best = replace(best, score=bar)
                elif (best is None and bar <= 0.0) or cand.score > bar:
                    best, bar = cand, cand.score
        return best

    @staticmethod
    def _chunks(text: str, hay: str) -> list[str]:
        chunks = [text]
        m = _ADDR_START.search(hay)
        if m:
            words = hay[m.start() :].split()
            chunks.append(" ".join(words[:14]))
        return chunks

    def _candidates(self, chunk: str, hay: str, reading: Reading) -> list[AdminMatch]:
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
                self._with_heirs(
                    AdminMatch(
                        ward=conv.ward,
                        province=conv.province,
                        ward_code=str(conv.ward_code),
                        lat=float(conv.latitude),
                        lon=float(conv.longitude),
                        # huyện đảo cũ không chia xã nên ``old.ward`` trống
                        old_text=", ".join(filter(None, (old.ward, old.district, old.province)))
                        if old
                        else None,
                        method="convert",
                        score=score,
                    )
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
            if self._places and _contains(hay, needle):
                return out  # tên này có trong câu nên danh bạ đã cân cùng mọi bằng chứng; thư viện không xét lại một mình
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


def _old_base(old_ward: str | None) -> str:
    """Tên trơn của xã cũ đã nhận một đơn vị bỏ từ trước 2025: gõ "An Hải" thì gợi ý là "Xã An Hòa Hải (cũ)"."""
    name = _clean(old_ward or "")
    return name if name[-1:].isdigit() else _QUERY_TYPE_PREFIX.sub("", name)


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
    now = f"nay chia cho {' và '.join((m.ward, *(n for _, n in m.also)))}" if m.also else f"nay là {m.ward}"
    return GazetteerHit(
        ref=f"local:{m.ward_code}:{(_old_base(old_ward) if pl.former else pl.base).replace(' ', '-')}",
        label=f"{old_ward} (cũ)",
        secondary=f"{', '.join(p for p in (old_district, old_province) if p)} → {now}, {m.province}",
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


def _place(name: str, unit: str, match: AdminMatch, *, former: bool = False, **where: Any) -> _Place | None:
    """Mục danh bạ cho một tên; ``None`` khi tên quá ngắn để nhận ra trong câu mà không có loại đơn vị đi kèm."""
    base = _clean(name)
    if former and base.isdigit():
        base = f"{unit} {base}"  # như ``wardShort`` của phường đánh số: "Phường 5"
    needles = [f"{p} {base}" for p in WARD_TYPES.get(unit, ())]
    if not base.isdigit() and len(base.split()) >= 2 and base not in _COMMON_WORD_NAMES:
        needles.append(base)
    if not base or not needles:
        return None
    accented = "" if former else accent_key(name)
    return _Place(
        base=base, needles=tuple(needles), match=match, unit=unit, accented=accented, former=former, **where
    )


@lru_cache(maxsize=1)
def _syllables() -> Mapping[str, int]:
    """Tần suất từng tiếng trong tên các đơn vị hành chính, để tách tên viết liền (``former_units.split``)."""
    names = [
        _clean(r["name"])
        for table, column in (
            ("admin_units", "wardShort"),
            ("admin_units_legacy", "wardShort"),
            ("admin_units_legacy", "districtShort"),
        )
        for r in _vau_rows(f"SELECT {column} AS name FROM {table} WHERE {column} IS NOT NULL")  # noqa: S608 - tên cố định ở trên
    ]
    return former_units.syllable_counts(names)


_VAU_DATA = Path(vietnamadminunits.__file__).parent / "data"


def _vau_rows(sql: str, params: tuple[str, ...] = ()) -> list[dict]:
    """Đọc CSDL đi kèm gói (chỉ đọc, có tham số) — thay cho ``database.query`` không nhận tham số."""
    uri = f"{(_VAU_DATA / 'dataset.db').as_uri()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def communes_around(codes: Iterable[str]) -> list[tuple[str, str, str]]:
    """Mọi xã, phường hiện hành của các tỉnh có chứa những mã này: ``(mã, tên, tỉnh)``, xếp theo tỉnh rồi tên."""
    units = _vau_rows(
        "SELECT wardCode, ward, province FROM admin_units WHERE wardCode IS NOT NULL ORDER BY province, ward"
    )
    wanted = {str(c) for c in codes}
    provinces = {u["province"] for u in units if str(u["wardCode"]) in wanted}
    return [
        (str(u["wardCode"]), str(u["ward"]), str(u["province"])) for u in units if u["province"] in provinces
    ]


@lru_cache(maxsize=1)
def _converter_tables() -> Mapping[str, Any]:
    """Bảng đổi đơn vị cũ sang mới (2025) đi kèm thư viện."""
    return json.loads((_VAU_DATA / "converter_2025.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _split_units() -> Mapping[str, tuple[tuple[str, str], ...]]:
    """Xã cũ bị chia, cả nước: ``{"xa hoa tri huyen phu hoa tinh phu yen": (("22303", "Xã Phú Hòa 2"), …)}``."""
    try:
        new = {
            (r["provinceKey"], r["wardKey"]): (str(r["wardCode"]), str(r["ward"]))
            for r in _vau_rows("SELECT provinceKey, wardKey, wardCode, ward FROM admin_units")
        }
        heirs = {
            old_key: tuple(new[province, part["newWardKey"]] for part in parts)
            for province, units in _converter_tables()["DICT_PROVINCE_WARD_DIVIDED"].items()
            for old_key, parts in units.items()
        }
        old = _vau_rows(
            "SELECT ward, district, province, provinceKey, districtKey, wardKey FROM admin_units_legacy "
            "WHERE ward IS NOT NULL"
        )
    except Exception:  # dữ liệu gói thay đổi cấu trúc → chỉ mất câu báo xã bị chia, không sập
        return {}
    keyed = ((f"{r['provinceKey']}_{r['districtKey']}_{r['wardKey']}", r) for r in old)
    return {
        _clean(f"{r['ward']}, {r['district']}, {r['province']}"): heirs[key]
        for key, r in keyed
        if key in heirs
    }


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

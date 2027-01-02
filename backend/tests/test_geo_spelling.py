"""F08: tên Ê Đê, M'Nông, Gia Rai gõ liền hoặc thiếu dấu nháy, và các tên khác của Buôn Ma Thuột.

Trên địa chỉ thật ở tỉnh phát triển có "Cưmgar", "Cưkuin", "EASUP"; bốn câu không gắn được xã của danh sách
``eval/geo/old_admin_names.csv`` đều thuộc loại này. Kiểm thử quét MỌI tên của tỉnh chứ không riêng các câu đó.
"""

from functools import lru_cache

import pytest

from cuunan.config import Settings
from cuunan.geo import AdminResolver, locate
from cuunan.geo.admin import _clean, _vau_rows
from cuunan.geo.spelling import Respeller


@lru_cache(maxsize=1)
def _resolver() -> AdminResolver:
    return AdminResolver.for_area(Settings(_env_file=None, operating_provinces=["Đắk Lắk"]))


def _old_units() -> list[tuple[str, str, str]]:
    rows = _vau_rows(
        "SELECT ward, wardShort, district, districtShort FROM admin_units_legacy "
        "WHERE provinceShort IN ('Đắk Lắk', 'Phú Yên') AND ward IS NOT NULL"
    )
    return [(r["ward"], r["wardShort"], r["district"]) for r in rows]


def _code(text: str) -> str | None:
    return locate(text, _resolver()).commune_code


def test_every_name_with_an_apostrophe_reads_the_same_without_it():
    units = [(ward, district) for ward, _, district in _old_units() if "'" in ward + district]
    assert len(units) > 20
    wrong = [
        (ward, district)
        for ward, district in units
        if _code(f"nhà ở {ward}, {district}".replace("'", "")) != _code(f"nhà ở {ward}, {district}")
    ]
    assert wrong == []


def test_every_highland_name_reads_the_same_when_typed_as_one_word():
    first = ("Ea ", "Cư ", "Krông ", "Buôn ")
    units = [(ward, short, district) for ward, short, district in _old_units() if short.startswith(first)]
    assert len(units) > 80
    wrong = [
        (ward, district)
        for ward, short, district in units
        if _code(f"nhà ở {ward.replace(short, short.replace(' ', ''))}, {district}")
        != _code(f"nhà ở {ward}, {district}")
    ]
    assert wrong == []


@pytest.mark.parametrize(
    ("text", "same_as"),
    [
        ("xã Hòa Xuân, Ban Mê Thuột", "xã Hòa Xuân, Buôn Ma Thuột"),
        ("xa Hoa Xuan, Buon Me Thuot", "xa Hoa Xuan, Buon Ma Thuot"),
        ("xã Hòa Xuân, TP BMT", "xã Hòa Xuân, TP Buôn Ma Thuột"),
        ("xã Ea Yông, huyện Krông Pach", "xã Ea Yông, huyện Krông Pắc"),
        ("xã Cư Króa, huyện Ma Đrắk", "xã Cư Króa, huyện M'Đrắk"),
        ("thôn 3, xã Ea Tul, huyện Cưmgar", "thôn 3, xã Ea Tul, huyện Cư M'gar"),
        ("thi tran EASUP", "thi tran Ea Sup"),
    ],
)
def test_other_common_spellings(text, same_as):
    assert _code(same_as) is not None
    assert _code(text) == _code(same_as)


@pytest.mark.parametrize(
    "text",
    [
        "Xã Hòa Thịnh, huyện Tây Hòa, nước lên cao, cần cứu 5 người",
        "nha em o buon Tring, 2 nguoi gia",
        "Ea Kar, Cư M'gar, Krông Bông, Buôn Ma Thuột",
        "mta bmtt eakarr",
        "",
    ],
)
def test_other_text_is_left_alone(text):
    assert Respeller(["Cư M'gar", "Ea Kar", "Buôn Ma Thuột"]).fix(text) == text


def test_accents_and_the_rest_of_the_sentence_are_kept():
    fix = Respeller(["Ea H'đing", "Cư M'gar", "Buôn Ma Thuột"]).fix
    assert fix("Có đội nào gần xã Ea Hđing, huyện Cư Mgar không ạ?") == (
        "Có đội nào gần xã Ea H'đing, huyện Cư M'gar không ạ?"
    )
    assert fix("ở Ban Mê Thuột") == "ở Buôn Ma Thuột"
    assert fix("o Ban Me Thuot") == "o Buon Ma Thuot"
    assert _clean(fix("eahding")) == "ea h ding"

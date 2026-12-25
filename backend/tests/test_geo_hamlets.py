"""F08 US7: thôn có tên trong danh bạ cho một điểm gần nhà hơn tâm xã; thôn đánh số thì không."""

from __future__ import annotations

import csv

import pytest

from cuunan.config import Settings
from cuunan.domain.enums import LocationResolution
from cuunan.geo.admin import AdminResolver
from cuunan.geo.coords import haversine_m
from cuunan.geo.hamlets import Hamlet, HamletMap
from cuunan.geo.locate import locate
from cuunan.nlp.hamlet import hamlet_name_key, words_after_markers

THINH, MY = "22276", "22255"  # Xã Hòa Thịnh, Xã Hòa Mỹ


def _map(*rows: tuple[str, str, float, float]) -> HamletMap:
    return HamletMap(Hamlet(*r) for r in rows)


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver.for_area(Settings(_env_file=None))


@pytest.fixture(scope="module")
def without() -> AdminResolver:
    r = AdminResolver.for_area(Settings(_env_file=None))
    return AdminResolver(["Đắk Lắk"], boundaries=r.area.communes)


# --- Đọc tên thôn trong câu


@pytest.mark.parametrize(
    ("label", "key"),
    [
        ("Buôn Ea K'mar", "eakmar"),
        ("Buôn Ea Kmar", "eakmar"),
        ("Thôn Mỹ Điền", "mydien"),
        ("Khu phố 04", "4"),
        ("Phú Hòa 1", "phuhoa1"),
    ],
)
def test_one_key_for_every_way_of_writing_a_hamlet(label, key):
    assert hamlet_name_key(label) == key


def test_only_words_right_after_a_hamlet_word_count():
    text = "Buồn quá, nhà ở thôn Mỹ Điền, xã Hòa Thịnh"
    assert words_after_markers(text) == [("my", "dien")]


# --- Tra danh bạ


HERE = (12.90, 109.20)


@pytest.mark.parametrize(
    "text",
    [
        "thôn Mỹ Điền xã Hòa Thịnh",
        "thon my dien xa hoa thinh",
        "THÔN MỸ ĐIỀN",
        "xóm Mỹ Điền",
        "thôn Mỹ Điền 3 người kẹt trên mái",
    ],
)
def test_named_hamlet_is_found(text):
    [found] = _map((THINH, "Mỹ Điền", *HERE)).find(text, [THINH])
    assert (found.lat, found.lon) == HERE


@pytest.mark.parametrize(
    "text",
    [
        "Mỹ Điền ơi cứu với",  # không có chữ "thôn": có thể là tên người
        "thôn Mỹ Điền Đông",  # một thôn khác mà danh bạ chưa có
        "thôn Mỹ Điền 3, xã Hòa Thịnh",
        "thôn Mỹ",
        "gần sông",
    ],
)
def test_a_name_the_map_does_not_have_says_nothing(text):
    assert _map((THINH, "Mỹ Điền", *HERE)).find(text, [THINH]) == []


def test_the_longest_name_wins():
    hamlets = _map((THINH, "Phú Hòa", 12.90, 109.20), (THINH, "Phú Hòa 1", 12.95, 109.25))
    assert [h.name for h in hamlets.find("thôn Phú Hòa 1", [THINH])] == ["Phú Hòa 1"]


def test_only_the_named_communes_are_searched():
    assert _map((MY, "Mỹ Điền", *HERE)).find("thôn Mỹ Điền", [THINH]) == []


def test_one_hamlet_drawn_twice_is_one_place_but_far_namesakes_are_two():
    near = _map((THINH, "Mỹ Điền", 12.9000, 109.20), (THINH, "Mỹ Điền", 12.9050, 109.20))
    far = _map((THINH, "Mỹ Điền", 12.90, 109.20), (THINH, "Mỹ Điền", 12.95, 109.20))
    assert len(near.find("thôn Mỹ Điền", [THINH])) == 1
    assert len(far.find("thôn Mỹ Điền", [THINH])) == 2


def test_missing_or_broken_file_falls_back(tmp_path):
    assert HamletMap.load(tmp_path / "khong-co.csv") is None
    (tmp_path / "hong.csv").write_text("commune_code,name,lat,lon\n22276,Mỹ Điền,x,y\n", encoding="utf-8")
    assert HamletMap.load(tmp_path / "hong.csv") is None


# --- Định vị cả câu, với danh bạ thật


def test_named_hamlet_moves_the_point_and_narrows_the_circle(resolver, without):
    text = "Cứu với, nhà em ở thôn Mỹ Điền xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước tới mái"
    before, after = locate(text, without), locate(text, resolver)
    assert after.commune_code == before.commune_code == THINH
    assert after.resolution == LocationResolution.THON_TO
    assert (
        after.uncertainty_m == 2_000 < before.uncertainty_m
    )  # chứa 94% nhà ở tỉnh phát triển, 96% ở tỉnh giữ riêng
    assert haversine_m(after.lat, after.lon, before.lat, before.lon) > 500
    assert resolver.area.commune_at(after.lat, after.lon).code == THINH
    assert after.doubt_vi is None


def test_numbered_hamlet_keeps_the_commune_centre(resolver, without):
    text = "nhà ở thôn 2 xã Hòa Thịnh huyện Tây Hòa Phú Yên"
    assert locate(text, resolver) == locate(text, without)


def test_two_places_with_the_name_keep_the_commune_centre(without):
    twice = _map((THINH, "Mỹ Điền", 12.86, 109.20), (THINH, "Mỹ Điền", 12.93, 109.27))
    r = AdminResolver(["Đắk Lắk"], boundaries=without.area.communes, hamlets=twice)
    text = "thôn Mỹ Điền xã Hòa Thịnh huyện Tây Hòa Phú Yên"
    assert locate(text, r) == locate(text, without)


def test_a_pin_still_beats_the_hamlet(resolver):
    loc = locate("thôn Mỹ Điền xã Hòa Thịnh, vị trí 12.8890, 109.2570", resolver)
    assert (loc.lat, loc.lon) == (12.889, 109.257)


def test_hamlet_tells_which_half_of_a_split_commune(without):
    text = "thôn Đồng Thử xã Hòa Trị huyện Phú Hòa Phú Yên"
    plain = locate(text, without)
    halves = dict(_split_halves(text, without))
    assert len(halves) == 2
    other = next(code for code in halves if code != plain.commune_code)
    commune = without.area.communes.get(other)
    ring = commune.polygons[0][0]
    lon, lat = (sum(p[i] for p in ring) / len(ring) for i in (0, 1))
    r = AdminResolver(
        ["Đắk Lắk"], boundaries=without.area.communes, hamlets=_map((other, "Đồng Thử", lat, lon))
    )
    loc = locate(text, r)
    assert loc.commune_code == other
    assert loc.commune_name == halves[other]
    assert f"theo tên thôn thì là {halves[other]}" in loc.doubt_vi
    assert all(name in loc.doubt_vi for name in halves.values())


def _split_halves(text, resolver):
    match = resolver.resolve(text)
    return [(match.ward_code, match.ward), *match.also]


# --- Tệp dữ liệu


def _rows():
    path = Settings(_env_file=None).reference_file("thon.csv")
    with path.open(encoding="utf-8", newline="") as fh:
        header = fh.readline()
        return header, list(csv.DictReader(fh))


def test_file_credits_openstreetmap_and_holds_only_named_hamlets_inside_their_commune(resolver):
    header, rows = _rows()
    assert "OpenStreetMap contributors, ODbL" in header
    assert len(rows) > 1_000
    assert not [r["name"] for r in rows if hamlet_name_key(r["name"]).isdigit()]
    assert not [r["name"] for r in rows if "thuột" in r["name"].lower()]
    communes = resolver.area.communes
    assert not [
        r for r in rows if not communes.get(r["commune_code"]).contains(float(r["lat"]), float(r["lon"]))
    ]

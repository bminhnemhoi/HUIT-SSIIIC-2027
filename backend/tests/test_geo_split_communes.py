"""F08: xã cũ bị chia cho nhiều xã mới ngày 1/7/2025.

Danh sách ở đây chép từ Điều 1 Nghị quyết 1660/NQ-UBTVQH15 (các khoản có chữ "một phần", "phần còn lại"), nên cũng là phép
kiểm độc lập với bảng của thư viện địa chỉ.
"""

from pathlib import Path

import pytest

from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import ReportedLocation
from cuunan.geo import AdminResolver, locate
from cuunan.geo.boundaries import CommuneMap

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"
SPLIT = {  # xã cũ, huyện cũ, tỉnh cũ: các xã mới đã nhận (số khoản)
    "Xã Hòa An, Huyện Phú Hòa, Tỉnh Phú Yên": {"Xã Phú Hòa 1", "Phường Tuy Hòa"},  # 64, 90
    "Xã Hòa Trị, Huyện Phú Hòa, Tỉnh Phú Yên": {"Xã Phú Hòa 2", "Phường Tuy Hòa"},  # 65, 90
    "Xã Hòa Bình 1, Huyện Tây Hòa, Tỉnh Phú Yên": {"Xã Tây Hòa", "Phường Phú Yên"},  # 66, 89
    "Xã Ea Bar, Huyện Sông Hinh, Tỉnh Phú Yên": {"Xã Ea Ly", "Xã Ea Bá"},  # 74, 75
    "Xã Ea Bia, Huyện Sông Hinh, Tỉnh Phú Yên": {"Xã Đức Bình", "Xã Sông Hinh"},  # 76, 77
    "Phường 9, Thành phố Tuy Hòa, Tỉnh Phú Yên": {"Phường Tuy Hòa", "Phường Bình Kiến"},  # 90, 91
    "Phường Hòa Hiệp Bắc, Thị xã Đông Hòa, Tỉnh Phú Yên": {"Phường Phú Yên", "Phường Hòa Hiệp"},  # 89, 95
    "Xã Ea BHốk, Huyện Cư Kuin, Tỉnh Đắk Lắk": {"Xã Dray Bhăng", "Xã Ea Ktur"},  # 50, 51
}


@pytest.fixture(scope="module")
def communes() -> CommuneMap:
    found = CommuneMap.load(REFERENCE / "communes.geojson", REFERENCE / "communes-giap-ranh.geojson")
    assert found is not None
    return found


@pytest.fixture(scope="module")
def resolver(communes) -> AdminResolver:
    return AdminResolver(["Đắk Lắk"], boundaries=communes)


def heirs(match) -> set[str]:
    return {match.ward, *(name for _, name in match.also)}


def test_split_communes_are_those_of_the_resolution(resolver):
    """Đúng 8 xã cũ của tỉnh bị chia, mỗi xã đúng các xã mới mà nghị quyết ghi."""
    found = {pl.match.old_text: heirs(pl.match) for pl in resolver._places if pl.match.also}
    assert found == SPLIT


@pytest.mark.parametrize("old", SPLIT)
def test_split_commune_says_so_and_asks_for_the_hamlet(resolver, old):
    loc = locate(f"nhà tôi ở {old}, nước ngập tới cửa sổ", resolver)
    assert loc.commune_name in SPLIT[old]
    assert loc.doubt_vi is not None
    assert all(name in loc.doubt_vi for name in SPLIT[old])
    assert "thôn" in loc.doubt_vi
    assert loc.confidence <= 0.5


@pytest.mark.parametrize("old", SPLIT)
def test_the_commune_shown_is_the_one_under_the_pin(resolver, communes, old):
    """Tên xã và điểm trên bản đồ phải nói cùng một nơi: thư viện chọn Phường Tuy Hòa cho xã Hòa Trị cũ, mà tâm xã cũ ở
    Xã Phú Hòa 2."""
    loc = locate(old, resolver)
    assert loc.lat is not None
    assert communes.at(loc.lat, loc.lon).name == loc.commune_name


def test_a_pin_settles_which_half(resolver, communes):
    old = "xã Hòa Trị, huyện Phú Hòa, Phú Yên"
    for name in SPLIT["Xã Hòa Trị, Huyện Phú Hòa, Tỉnh Phú Yên"]:
        commune = next(c for c in communes.own if c.name == name)
        lat, lon = _point_in(commune, near=(13.0874, 109.2524))
        loc = locate(f"nhà ở {old}, ghim {lat:.5f}, {lon:.5f}", resolver)
        assert loc.commune_name == name
        assert loc.doubt_vi is None
        vague = ReportedLocation(lat=lat, lon=lon, accuracy_m=300, source="device")
        assert locate(f"nhà ở {old} ngập", resolver, reported=vague).doubt_vi is None


def test_commune_moved_whole_or_named_by_its_new_name_has_no_doubt(resolver):
    for text in ("xã Hòa Đồng, huyện Tây Hòa, Phú Yên", "xã Phú Hòa 2, Đắk Lắk", "phường Tuy Hòa"):
        loc = locate(f"nhà ở {text} ngập", resolver)
        assert loc.resolution == LocationResolution.XA
        assert loc.doubt_vi is None


def test_old_centre_is_kept_when_the_district_word_is_written(resolver):
    """Thư viện cũng nhận ra đúng xã cũ này, nhưng trả tâm xã MỚI; tâm xã cũ sát chỗ người dân hơn."""
    short, full = (
        locate(f"nhà ở {t}", resolver)
        for t in ("Hòa Đồng, Tây Hòa, Phú Yên", "Hòa Đồng, huyện Tây Hòa, Phú Yên")
    )
    assert (full.lat, full.lon) == (short.lat, short.lon)


def _point_in(commune, near: tuple[float, float]) -> tuple[float, float]:
    """Điểm trong xã gần ``near`` nhất trên lưới 200 m."""
    grid = [(near[0] + i * 0.002, near[1] + j * 0.002) for i in range(-25, 26) for j in range(-25, 26)]
    inside = [p for p in grid if commune.contains(*p)]
    return min(inside, key=lambda p: abs(p[0] - near[0]) + abs(p[1] - near[1]))

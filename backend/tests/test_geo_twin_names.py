"""F08: tên xã có ở cả hai nửa của Đắk Lắk. Bản triển khai ưu tiên nửa Phú Yên cũ (``area_hint_old_provinces``); khi chỉ nhờ gợi
ý đó mới chọn được thì người trực phải thấy còn nơi kia."""

from __future__ import annotations

import pytest

from cuunan.config import Settings
from cuunan.domain.models import DOUBT_MAX_CHARS, ReportedLocation
from cuunan.geo import AdminResolver, locate

# tên trong tin: (xã đang chọn, xã kia). Đáp án chép từ Nghị quyết 1660/NQ-UBTVQH15.
TWINS = {
    "xã Hòa Thắng": ("Xã Phú Hòa 1", "Phường Tân Lập"),
    "xã Hòa Phong": ("Xã Tây Hòa", "Xã Cư Pui"),
    "xã Hòa Phú": ("Xã Sơn Thành", "Xã Hòa Phú"),
    "xã Hòa Thành": ("Phường Phú Yên", "Xã Dang Kang"),
    "xã Hòa An": ("Phường Tuy Hòa", "Xã Krông Pắc"),
    "xã Ea Bar": ("Xã Ea Bá", "Xã Ea Nuôl"),
}


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver.for_area(Settings(_env_file=None))


@pytest.mark.parametrize("name", TWINS)
def test_a_name_found_twice_names_the_other_place(resolver, name):
    chosen, other = TWINS[name]
    loc = locate(f"cứu với, nhà em ở {name}, nước ngập tới mái", resolver)
    assert loc.commune_name == chosen
    assert loc.doubt_vi is not None
    assert chosen in loc.doubt_vi
    assert other in loc.doubt_vi
    assert "huyện cũ" in loc.doubt_vi
    assert len(loc.doubt_vi) < DOUBT_MAX_CHARS, "câu báo không được bị cắt ngang"
    assert loc.confidence <= 0.5


@pytest.mark.parametrize(
    ("text", "commune"),
    [
        ("xã Hòa Thắng, huyện Phú Hòa", "Xã Phú Hòa 1"),
        ("xã Hòa Thắng, Phú Yên", "Xã Phú Hòa 1"),
        ("xã Hòa Thắng, Buôn Ma Thuột", "Phường Tân Lập"),
        ("xã Hòa Phong, huyện Krông Bông", "Xã Cư Pui"),
        ("xã Hòa Thịnh", "Xã Hòa Thịnh"),
        ("phường Hòa Hiệp", "Phường Hòa Hiệp"),
    ],
)
def test_no_warning_when_the_message_settles_it(resolver, text, commune):
    loc = locate(f"nhà em ở {text}, nước vô nhà", resolver)
    assert loc.commune_name == commune
    assert loc.doubt_vi is None


def test_without_a_preferred_half_the_name_stays_undecided(resolver):
    even = AdminResolver(["Đắk Lắk"])
    assert locate("nhà em ở xã Hòa Thắng, nước vô nhà", even).commune_name is None


# tâm xã Hòa Thắng cũ của Buôn Ma Thuột, nay thuộc Phường Tân Lập; và một điểm trong Xã Phú Hòa 1
AT_TWIN = "xã Hòa Thắng, Buôn Ma Thuột"
AT_CHOSEN = "xã Hòa Thắng, huyện Phú Hòa"


@pytest.mark.parametrize("source", ["device", "pin"])
@pytest.mark.parametrize(("where", "commune"), [(AT_TWIN, "Phường Tân Lập"), (AT_CHOSEN, "Xã Phú Hòa 1")])
def test_the_position_sent_along_settles_which_place(resolver, source, where, commune):
    """Người ở phía tây tỉnh gửi kèm vị trí: không được bỏ vị trí đó chỉ vì địa bàn trực nghiêng về phía đông."""
    spot = locate(where, resolver)
    assert spot.lat is not None
    assert spot.lon is not None
    sent = ReportedLocation(lat=spot.lat, lon=spot.lon, accuracy_m=20, source=source)
    loc = locate("nhà em ở xã Hòa Thắng, nước vô nhà", resolver, reported=sent)
    assert loc.commune_name == commune
    assert (loc.lat, loc.lon) == (spot.lat, spot.lon)
    assert loc.doubt_vi is None
    assert loc.old_admin_text is not None
    assert loc.old_admin_text.startswith("Xã Hòa Thắng")


def test_a_position_far_from_both_places_is_still_questioned(resolver):
    far = locate("xã Ea Súp", resolver)
    assert far.lat is not None
    assert far.lon is not None
    sent = ReportedLocation(lat=far.lat, lon=far.lon, accuracy_m=20, source="device")
    loc = locate("nhà em ở xã Hòa Thắng, nước vô nhà", resolver, reported=sent)
    assert loc.doubt_vi is not None
    assert "Máy gửi tin" in loc.doubt_vi


def test_a_known_hamlet_keeps_the_warning(resolver):
    """Danh bạ có thôn mang tên đó ở xã đang chọn chưa chứng minh được nơi kia không có thôn trùng tên."""
    chosen = locate("xã Hòa Phong", resolver).commune_code
    hamlet = resolver.area.hamlets.find("thôn Lạc Nghiệp", (chosen,))
    assert len(hamlet) == 1, "danh bạ thôn đã đổi: chọn một thôn khác của Xã Tây Hòa"
    loc = locate("thôn Lạc Nghiệp, xã Hòa Phong ngập rồi", resolver)
    assert loc.resolution == "thon_to"
    assert (loc.lat, loc.lon) == (hamlet[0].lat, hamlet[0].lon)
    assert loc.doubt_vi is not None
    assert "Xã Cư Pui" in loc.doubt_vi
    assert loc.confidence <= 0.5


def test_another_commune_in_the_message_is_not_a_twin(resolver):
    """Hai xã khác tên thì câu báo là câu "Tin nêu … và …", không phải câu trùng tên."""
    loc = locate("nhà em ở xã Hòa Mỹ Tây, đường qua xã Cư Pui bị ngập", resolver)
    assert loc.commune_name == "Xã Hòa Mỹ"
    assert loc.doubt_vi is not None
    assert "Xã Cư Pui" in loc.doubt_vi
    assert "cùng tên" not in loc.doubt_vi

"""F08 T013, T016: bán kính bất định theo nguồn tọa độ (specs/008-admin-unit-location/data-model.md mục 3)."""

import pytest

from cuunan.domain.enums import LocationResolution as R
from cuunan.domain.models import Location
from cuunan.geo import AdminResolver, locate
from cuunan.geo.precision import CENTROID_UNCERTAINTY_FLOOR_M, POINT_UNCERTAINTY_M, is_precise, uncertainty_m

RADIUS_M = 800  # dedup_radius_m mặc định


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"])


def _loc(res: R, **over: object) -> Location:
    point = {} if res == R.KHONG_RO else {"lat": 12.889, "lon": 109.257}
    return Location.model_validate({**point, "resolution": res, "confidence": 0.5, **over})


@pytest.mark.parametrize(
    ("loc", "metres", "precise"),
    [
        (_loc(R.KHONG_RO), None, False),
        (_loc(R.TOA_DO), POINT_UNCERTAINTY_M, True),
        (_loc(R.TOA_DO, uncertainty_m=35.0), 35.0, True),
        (_loc(R.TOA_DO, uncertainty_m=800.0), 800.0, True),
        (_loc(R.TOA_DO, uncertainty_m=3000.0), 3000.0, False),
        (_loc(R.SO_NHA), CENTROID_UNCERTAINTY_FLOOR_M, False),
        (_loc(R.THON_TO), CENTROID_UNCERTAINTY_FLOOR_M, False),
        (_loc(R.XA), CENTROID_UNCERTAINTY_FLOOR_M, False),
        (_loc(R.XA, uncertainty_m=7119.0), 7119.0, False),
        # Sự vụ mở từ sổ hộ, hay dịch vụ địa chỉ tìm đúng nhà: nhãn số nhà nhưng tọa độ thật của căn nhà
        (_loc(R.SO_NHA, uncertainty_m=30.0), 30.0, True),
    ],
)
def test_uncertainty_follows_coordinate_source(loc, metres, precise):
    """AC-F08-17, AC-F08-18: xét theo bán kính, không theo nhãn; số nhà mà tọa độ là tâm xã thì không "chính xác"."""
    assert uncertainty_m(loc) == metres
    assert is_precise(loc, RADIUS_M) is precise


@pytest.mark.parametrize(
    "text",
    [
        "so nha 12 thon My Xuan xa Hoa Thinh huyen Tay Hoa",
        "thôn 3 xã Xuân Phước huyện Đồng Xuân",
        "xã Hòa Thịnh, tỉnh Đắk Lắk",
    ],
)
def test_non_point_resolution_sits_on_the_commune_centre(resolver, text):
    """Bất biến mà bước gộp dựa vào: ``locate`` cho độ phân giải khác tọa độ thì tọa độ là tâm xã."""
    loc = locate(text, resolver)
    admin = resolver.resolve(text)
    assert loc.resolution != R.TOA_DO
    assert (loc.lat, loc.lon) == (admin.lat, admin.lon)
    assert uncertainty_m(loc) >= CENTROID_UNCERTAINTY_FLOOR_M
    assert not is_precise(loc, RADIUS_M)

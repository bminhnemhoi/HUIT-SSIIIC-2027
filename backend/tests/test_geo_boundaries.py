"""F08 US6 (GĐ1): ranh giới xã và vị trí do thiết bị gửi.

Ba kiểm thử còn lại của T025 (xã theo ranh giới, ghim lại tính lại xã, điểm ngoài tỉnh) chờ lớp ranh giới của T026.
"""

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import Channel, LocationResolution
from cuunan.domain.models import Location, ReportedLocation
from cuunan.geo import AdminResolver, locate
from cuunan.geo.locate import GPS_UNCERTAINTY_M


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"])


# ------------------------------------------------------------------ AC-F08-25 (T029)
def test_device_accuracy_sets_uncertainty(resolver):
    device = ReportedLocation(lat=12.8896, lon=109.2570, accuracy_m=350, source="device")
    loc = locate("cứu với nước lên tới mái", resolver, reported=device)
    assert loc.resolution == LocationResolution.TOA_DO
    assert (loc.lat, loc.lon) == (12.8896, 109.2570)
    assert loc.accuracy_m == 350
    assert loc.uncertainty_m == 350  # không phải bán kính mặc định


def test_reported_point_without_accuracy_uses_default_radius(resolver):
    pin = ReportedLocation(lat=12.8896, lon=109.2570, source="pin")
    loc = locate("cứu với", resolver, reported=pin)
    assert loc.accuracy_m is None
    assert loc.uncertainty_m == GPS_UNCERTAINTY_M


def test_reported_point_wins_over_text_but_keeps_commune_text(resolver):
    device = ReportedLocation(lat=12.8896, lon=109.2570, accuracy_m=20, source="device")
    loc = locate("nhà ở thôn Mỹ Xuân xã Hòa Thịnh", resolver, reported=device)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.commune_name == "Xã Hòa Thịnh"  # xã theo lời người dân, cho tới khi có ranh giới (T027)
    assert loc.uncertainty_m == 20


def test_too_coarse_device_fix_falls_back_to_text(resolver):
    coarse = ReportedLocation(lat=12.8896, lon=109.2570, accuracy_m=8000, source="device")
    loc = locate("nhà ở xã Hòa Thịnh", resolver, reported=coarse)
    assert loc.accuracy_m is None  # vòng 8 km rộng hơn cả xã: tâm xã theo lời người dân đáng tin hơn
    assert loc.resolution == LocationResolution.XA


@pytest.mark.parametrize(
    "kwargs",
    [
        {"accuracy_m": 350},  # không có tọa độ
        {"lat": 12.8896, "lon": 109.2570, "resolution": "xa", "accuracy_m": 350},  # không phải tọa độ
        {"lat": 12.8896, "lon": 109.2570, "resolution": "toa_do", "accuracy_m": 0},
        {"lat": 12.8896, "lon": 109.2570, "resolution": "toa_do", "accuracy_m": 5001},
    ],
)
def test_accuracy_needs_a_device_coordinate(kwargs):
    with pytest.raises(ValidationError):
        Location(**kwargs)


def test_device_location_reaches_the_incident(center):
    device = ReportedLocation(lat=12.8896, lon=109.2570, accuracy_m=350, source="device")
    res = center.ingest("cứu với nước lên tới mái nhà", Channel.WEB, reported_location=device)
    loc = center.incident(res.incident_id).location
    assert (loc.resolution, loc.uncertainty_m) == (LocationResolution.TOA_DO, 350)

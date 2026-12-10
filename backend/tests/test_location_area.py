"""Vị trí nói thật (hợp đồng C2): tọa độ ngoài địa bàn, bán kính bất định, Plus Code ngắn.

Rà soát GĐ0 tái hiện ba lỗi: tin "Hà Nội 21.0285, 105.8542" được giao cho một đội cách 941 km; mã ngắn
"8X2V+QH Hòa Thịnh" giải ra điểm cách tâm xã 55 km mà vẫn giữ độ tin cậy 0,85; nhãn thôn/số nhà khiến
người xem tưởng vị trí chính xác trong khi tọa độ vẫn là tâm xã.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest

from cuunan.domain.enums import LocationResolution
from cuunan.geo import AdminResolver, haversine_m, locate, pluscode

R = LocationResolution
DATA = Path(__file__).resolve().parents[2] / "data"
HA_NOI = "Cứu với, 3 người mắc kẹt trên mái nhà, nước lên nhanh lắm. Vị trí 21.0285, 105.8542"
HOA_THINH = (12.8896, 109.257)  # tâm xã Hòa Thịnh mới


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"])


# ------------------------------------------------------------------ địa bàn hoạt động


@pytest.mark.parametrize(
    ("name", "lat", "lon"),
    [
        ("Hòa Thịnh", *HOA_THINH),
        ("Tuy Hòa", 13.0955, 109.3209),
        ("Buôn Ma Thuột", 12.6667, 108.05),
        ("Ea Súp", 13.12, 107.83),
    ],
)
def test_points_in_the_merged_province_are_in_area(resolver, name, lat, lon):
    assert resolver.area.contains(lat, lon) is True, name


@pytest.mark.parametrize(
    ("name", "lat", "lon"),
    [
        ("Hà Nội", 21.0285, 105.8542),
        ("Pleiku, Gia Lai", 13.9833, 108.0),
        ("Nha Trang, Khánh Hòa", 12.2388, 109.1967),
        ("Quy Nhơn", 13.776, 109.2237),
        ("Gia Nghĩa", 12.0, 107.69),
        ("Đà Lạt", 11.94, 108.44),
    ],
)
def test_points_in_other_provinces_are_out_of_area(resolver, name, lat, lon):
    assert resolver.area.contains(lat, lon) is False, name


def test_no_place_we_ship_is_ever_called_out_of_area(resolver):
    """Phép thử chỉ được sai về phía 'trong địa bàn': không điểm nào của tỉnh bị đẩy ra ngoài."""
    points = [(pl.match.lat, pl.match.lon) for pl in resolver._places]  # mọi tâm xã cũ và mới
    with (DATA / "reference" / "admin_aliases.csv").open(encoding="utf-8", newline="") as fh:
        points += [(float(r["lat"]), float(r["lon"])) for r in csv.DictReader(fh)]
    teams = json.loads((DATA / "reference" / "teams.json").read_text(encoding="utf-8"))
    points += [(t["base_lat"], t["base_lon"]) for t in teams["teams"]]
    s1 = (DATA / "scenarios" / "S1-dong-dak-lak-2025-11" / "messages.jsonl").read_text(encoding="utf-8")
    points += [(float(a), float(b)) for a, b in re.findall(r"(1\d\.\d{4,})\s*,\s*(10\d\.\d{4,})", s1)]
    assert len(points) > 400
    outside = [p for p in points if resolver.area.contains(*p) is not True]
    assert outside == []


def test_area_is_unknown_when_no_operating_province(resolver):
    assert AdminResolver([]).area.contains(21.0285, 105.8542) is None


# ------------------------------------------------------------------ bán kính bất định trung thực


def test_gps_inside_and_outside_the_area(resolver):
    near = locate("nha o 13.0712, 109.2156 co 4 nguoi", resolver)
    assert (near.resolution, near.in_area, near.uncertainty_m) == (R.TOA_DO, True, 50)
    far = locate(HA_NOI, resolver)
    assert (far.resolution, far.in_area, far.uncertainty_m) == (R.TOA_DO, False, 50)


@pytest.mark.parametrize(
    ("text", "res"),
    [
        ("Hòa Thịnh, Tây Hòa, Phú Yên", R.XA),
        ("thôn Mỹ Xuân, xã Hòa Thịnh, Tây Hòa, Phú Yên", R.THON_TO),
        ("số nhà 12 xã Hòa Thịnh huyện Tây Hòa", R.SO_NHA),
    ],
)
def test_commune_centroid_keeps_a_commune_scale_radius_whatever_the_label(resolver, text, res):
    loc = locate(text, resolver)
    assert loc.resolution == res
    assert loc.commune_name == "Xã Hòa Thịnh"
    assert loc.in_area is True
    radius = resolver.area.radius_of(loc.commune_code)
    assert radius > 3_000  # cỡ cả xã, không phải cỡ một ngôi nhà
    assert loc.uncertainty_m == pytest.approx(radius, abs=1)


def test_unknown_location_has_no_radius_and_no_area_verdict(resolver):
    loc = locate("cứu với nước lên nhanh quá", resolver)
    assert (loc.uncertainty_m, loc.in_area) == (None, None)


# ------------------------------------------------------------------ Plus Code


def test_short_plus_code_near_the_named_commune_is_precise(resolver):
    full = pluscode.encode(12.8901, 109.2602)
    loc = locate(f"nha em {full[4:]} xa Hoa Thinh huyen Tay Hoa", resolver)
    assert loc.resolution == R.TOA_DO
    assert loc.confidence == 0.85
    assert (loc.in_area, loc.uncertainty_m) == (True, 15)
    assert haversine_m(loc.lat, loc.lon, 12.8901, 109.2602) < 20


def test_short_plus_code_far_from_the_named_commune_is_not_trusted(resolver):
    """Ví dụ cũ trong docstring: '8X2V+QH Hòa Thịnh' giải ra điểm cách tâm xã khoảng 55 km."""
    lat, lon = pluscode.recover("8X2V+QH", 12.877373, 109.259364)
    assert haversine_m(lat, lon, *HOA_THINH) > 40_000
    loc = locate("nha em 8X2V+QH xa Hoa Thinh huyen Tay Hoa", resolver)
    assert loc.resolution != R.TOA_DO  # không dùng tọa độ của mã mâu thuẫn với xã
    assert loc.plus_code is None
    assert loc.commune_name == "Xã Hòa Thịnh"
    assert loc.confidence <= 0.3  # mã và tên xã mâu thuẫn: hạ độ tin cậy, chờ người gọi lại
    assert loc.uncertainty_m == pytest.approx(resolver.area.radius_of(loc.commune_code), abs=1)


def test_two_character_short_code_is_too_ambiguous_for_a_commune_reference(resolver):
    """Bỏ 6 ký tự đầu thì cửa sổ khôi phục chỉ ±2,8 km: tâm xã không đủ gần để phân định."""
    full = pluscode.encode(12.8901, 109.2602)
    loc = locate(f"nha em {full[6:]} xa Hoa Thinh huyen Tay Hoa", resolver)
    assert loc.resolution != R.TOA_DO
    assert loc.plus_code is None


def test_a_number_with_a_plus_sign_is_not_a_location(resolver):
    loc = locate("có 25+ người đang kẹt ở xã Hòa Thịnh huyện Tây Hòa", resolver)
    assert loc.resolution != R.TOA_DO
    assert loc.plus_code is None


def test_full_plus_code_outside_the_province_is_flagged(resolver):
    loc = locate(f"o day {pluscode.encode(21.0285, 105.8542)} cuu voi", resolver)
    assert (loc.resolution, loc.in_area, loc.uncertainty_m) == (R.TOA_DO, False, 15)


@pytest.mark.parametrize("text", ["mã C2V+QH", "mã V7G5+X nhé", "mã 7P4FV7Q+RR"])
def test_malformed_plus_codes_are_ignored(text):
    assert pluscode.find_plus_code(text) is None


def test_plus_code_cell_size_follows_its_length():
    assert pluscode.cell_size_deg("7P4FV7Q4+RR") == pytest.approx((0.000125, 0.000125))
    assert pluscode.cell_size_deg("7P4FV7Q4+") == pytest.approx((0.0025, 0.0025))
    assert pluscode.cell_size_deg("7P4F0000+") == pytest.approx((1.0, 1.0))
    assert pluscode.cell_size_deg("V7Q4+RR") == pytest.approx((0.000125, 0.000125))

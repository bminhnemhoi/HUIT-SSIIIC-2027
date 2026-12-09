import json

import pytest

from cuunan.domain.enums import LocationResolution
from cuunan.geo import AdminResolver, FloodLayer, find_coordinates, haversine_m, locate, pluscode


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"])


@pytest.mark.parametrize(
    ("text", "ward"),
    [
        ("xa Hoa Thinh, huyen Tay Hoa, Phu Yen", "Xã Hòa Thịnh"),  # tên cũ, không dấu
        ("thôn Mỹ Xuân, xã Hòa Thịnh, Tây Hòa, P.Yen", "Xã Hòa Thịnh"),
        ("xã Hòa Thịnh, tỉnh Đắk Lắk", "Xã Hòa Thịnh"),  # tên mới
        ("xa An Ninh Dong, Tuy An", "Xã Tuy An Đông"),  # xã cũ đã sáp nhập, đổi tên
    ],
)
def test_old_and_new_names_resolve(resolver, text, ward):
    m = resolver.resolve(text)
    assert m is not None
    assert m.ward == ward
    assert m.province == "Tỉnh Đắk Lắk"


def test_district_name_trap_is_avoided(resolver):
    """'huyện Tây Hòa' không được hiểu thành 'Xã Tây Hòa' mới (lỗi thật của parse_address)."""
    m = resolver.resolve("Nhà em ở Hòa Thịnh, Tây Hòa nước lên tới nóc rồi")
    assert m is not None
    assert m.ward == "Xã Hòa Thịnh"


def test_free_text_does_not_match_out_of_scope(resolver):
    """'có bà già' từng bị khớp thành 'Xã Cô Ba, Cao Bằng' — phải bị loại vì ngoài địa bàn."""
    m = resolver.resolve("cuu voi co ba gia o nha mot minh")
    assert m is None or m.province == "Tỉnh Đắk Lắk"


def test_locate_prefers_coordinates(resolver):
    loc = locate("nha o 13.0712, 109.2156 co 4 nguoi", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.lat == pytest.approx(13.0712)


def test_locate_unknown_when_no_address(resolver):
    loc = locate("cứu với nước lên nhanh quá", resolver)
    assert loc.resolution == LocationResolution.KHONG_RO
    assert loc.lat is None


def test_locate_commune_level_is_honest(resolver):
    loc = locate("Hòa Thịnh, Tây Hòa, Phú Yên", resolver)
    assert loc.resolution == LocationResolution.XA
    assert loc.confidence <= 0.7
    assert loc.old_admin_text
    assert "Phú Yên" in loc.old_admin_text


def test_pluscode_known_vector_and_roundtrip():
    assert pluscode.encode(47.0000625, 8.0000625) == "8FVC2222+22"
    code = pluscode.encode(13.0712, 109.2156)
    lat, lon = pluscode.decode(code)
    assert haversine_m(lat, lon, 13.0712, 109.2156) < 15


def test_pluscode_short_code_recovered_near_commune(resolver):
    full = pluscode.encode(12.8901, 109.2602)
    short = full[4:]
    loc = locate(f"nha em {short} xa Hoa Thinh huyen Tay Hoa", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert haversine_m(loc.lat, loc.lon, 12.8901, 109.2602) < 20


def test_find_coordinates_ignores_out_of_vn():
    assert find_coordinates("toa do 48.85, 2.35") is None
    assert find_coordinates("https://maps.google.com/?q=12.889,109.257") == (12.889, 109.257)


def test_flood_layer_point_in_polygon(tmp_path):
    gj = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"zone_id": "Z1"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[109, 12], [110, 12], [110, 13], [109, 13], [109, 12]]],
                },
            }
        ],
    }
    p = tmp_path / "f.geojson"
    p.write_text(json.dumps(gj), encoding="utf-8")
    layer = FloodLayer.load(p)
    assert layer.zone_at(12.5, 109.5).zone_id == "Z1"
    assert layer.zone_at(14.0, 109.5) is None
    assert FloodLayer.load(tmp_path / "missing.geojson").zones == []

import json
from dataclasses import replace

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


# ---- tên xã TRƠN (không ghi huyện/tỉnh) — dạng hay gặp nhất trong tin thật


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("nhà ở Hòa Thịnh nước lên", "22276"),
        ("KP3 phuong Phu Lam nuoc vo nha", "22240"),  # Phú Lâm cũ → phường Phú Yên
        ("Khu phố 4 Hòa Hiệp Trung", "22261"),  # dài nhất thắng: không khớp "Hòa Hiệp" ở Cư Kuin
        ("La Hai nuoc song Ky Lo len", "22081"),  # thị trấn cũ → xã Đồng Xuân
        ("Tui ở xã An Hiệp, ghe tui bị cuốn", "22147"),
    ],
)
def test_bare_old_commune_names(text, code):
    m = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"]).resolve(text)
    assert m is not None
    assert m.ward_code == code


def test_ambiguous_bare_name_needs_evidence_or_hint():
    """ "Hòa Thắng" có ở Phú Hòa (Phú Yên cũ) và Buôn Ma Thuột: không gợi ý thì không đoán."""
    no_hint = AdminResolver(["Đắk Lắk"])
    assert no_hint.resolve("gần trường mẫu giáo xã Hòa Thắng") is None or (
        no_hint.resolve("gần trường mẫu giáo xã Hòa Thắng").method != "gazetteer"
    )
    by_district = no_hint.resolve("Hòa Thắng, h.Phu Hoa")
    assert by_district is not None
    assert by_district.ward_code == "22319"
    hinted = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"]).resolve("xã Hòa Thắng")
    assert hinted is not None
    assert hinted.ward_code == "22319"


def test_district_name_is_not_taken_as_commune():
    m = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"]).resolve("nhà ở huyện Tây Hòa")
    assert m is None or m.score < 1


# ------------------------------------------------------------------ danh bạ cho ô tìm địa chỉ (cục bộ)
def test_gazetteer_search_accepts_no_diacritics_and_old_names():
    r = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])
    hits = r.search("hoa thinh tay hoa", limit=3)
    assert hits[0].ref == "local:22276:hoa-thinh"  # xã cũ, có thêm tên huyện cũ trong truy vấn
    assert hits[0].old_district == "Huyện Tây Hòa"
    assert "nay là Xã Hòa Thịnh" in hits[0].secondary
    assert any(h.ref == "local:22276" for h in hits)
    old = r.search("Hòa Đồng", limit=2)[0]
    assert old.ward == "Xã Hòa Thịnh"  # xã cũ Hòa Đồng đã nhập vào Hòa Thịnh
    assert r.lookup(old.ref) == replace(old, score=0.0)
    assert r.lookup("local:22276").ward == "Xã Hòa Thịnh"
    assert r.lookup("local:khong-co") is None
    assert r.search("x") == []


def test_operating_bbox_and_commune_radius():
    r = AdminResolver(["Đắk Lắk"])
    lat_min, lon_min, lat_max, lon_max = r.operating_bbox()
    assert lat_min <= 12.8896 <= lat_max
    assert lon_min <= 109.257 <= lon_max  # Hòa Thịnh (Phú Yên cũ) nằm trong khung
    assert not (lat_min <= 21.03 <= lat_max)  # Hà Nội thì không
    assert 5000 < r.commune_radius_m("22276") < 9000
    assert r.commune_radius_m("khong-co") is None
    assert AdminResolver([], gazetteer=False).operating_bbox() is None

import json
from dataclasses import replace

import pytest

from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import Location, ReportedLocation
from cuunan.geo import AdminResolver, FloodLayer, find_coordinates, haversine_m, locate, pluscode
from cuunan.geo.admin import _COMMON_WORD_NAMES, _clean, _vau_rows, convert_address
from cuunan.geo.precision import PRECISE_MAX_M, is_precise
from cuunan.service.views import shown_as_precise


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


@pytest.mark.parametrize("area_hint", [[], ["Phú Yên"]], ids=["khong-goi-y", "goi-y-phu-yen"])
@pytest.mark.parametrize(
    ("tail", "resolution"),
    [("", LocationResolution.KHONG_RO), (", tọa độ 12.9300, 109.2100", LocationResolution.TOA_DO)],
    ids=["khong-toa-do", "co-toa-do"],
)
def test_locate_district_only_has_no_commune(area_hint, tail, resolution):
    """F08 T035 (AC-F08-06): chỉ nêu huyện thì không được gắn xã trùng tên huyện, kể cả khi tin có tọa độ."""
    loc = locate(f"nhà ở huyện Tây Hòa{tail}", AdminResolver(["Đắk Lắk"], area_hint=area_hint))
    assert loc.resolution == resolution
    assert (loc.commune_code, loc.commune_name, loc.province_name, loc.old_admin_text) == (None,) * 4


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


@pytest.mark.parametrize(
    "text",
    [
        "Kẹt trên mái, nước lên. 12°53'22.6\"N 109°15'25.2\"E",
        "12° 53' 22.6'' N, 109° 15' 25.2'' E",
        "vị trí 12°53.377′N 109°15.42′E",
        "Kẹt trên mái, nước lên. Tọa độ 12,8896 109,2570",
        "toạ độ: 12,8896; 109,257",
    ],
)
def test_find_coordinates_reads_dms_and_decimal_commas(text):
    """Ghim từ điện thoại hay bản đồ giấy: độ-phút-giây, hoặc dấu phẩy thập phân kiểu Việt Nam."""
    found = find_coordinates(text)
    assert found is not None
    assert found[0] == pytest.approx(12.8896, abs=2e-4)
    assert found[1] == pytest.approx(109.257, abs=2e-4)


@pytest.mark.parametrize(
    "text",
    [
        "48°51'24\"N 2°21'03\"E",  # Paris: ngoài Việt Nam
        "12°53'22\"S 109°15'25\"E",  # nam bán cầu
        "nhà 2 tầng, ngập 1,5 m, có 3,5 tấn gạo",
        "có 12,500 người, 109,000 hộ",
    ],
)
def test_find_coordinates_ignores_non_coordinates(text):
    assert find_coordinates(text) is None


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


# ---- F08: tên tỉnh, tên huyện cũ đứng cạnh nhau không được đọc thành tên xã


def _old_units() -> list[dict]:
    """Mọi xã, phường cũ của hai tỉnh cũ trong địa bàn, đọc từ dữ liệu đi kèm thư viện."""
    return _vau_rows(
        "SELECT ward, district, province, wardShort, districtShort, districtType, provinceShort "
        "FROM admin_units_legacy WHERE provinceShort IN ('Phú Yên', 'Đắk Lắk') AND ward IS NOT NULL"
    )


@pytest.mark.parametrize(
    "text",
    [
        "thôn 3 xã Xuân Phước huyện Đồng Xuân Phú Yên",
        "thon 3 xa Xuan Phuoc h.Dong Xuan Phu Yen",
    ],
)
def test_locate_old_admin_hamlet_dong_xuan(resolver, text):
    """AC-F08-01, AC-F08-05: tên huyện cũ viết đủ hay viết tắt đều ra xã mới, giữ lại địa chỉ cũ."""
    loc = locate(text, resolver)
    assert loc.resolution == LocationResolution.THON_TO
    assert (loc.commune_code, loc.commune_name) == ("22111", "Xã Xuân Phước")
    assert loc.province_name == "Tỉnh Đắk Lắk"
    assert loc.confidence <= 0.5
    assert loc.old_admin_text == "Xã Xuân Phước, Huyện Đồng Xuân, Tỉnh Phú Yên"


@pytest.mark.parametrize("area_hint", [[], ["Phú Yên"]], ids=["khong-goi-y", "goi-y-phu-yen"])
@pytest.mark.parametrize(
    "text", ["phường Phú Yên, nước ngập tới cổ", "p.Phu Yen nuoc ngap", "KP3 P. Phú Yên"]
)
def test_ward_named_like_province_needs_unit_word(area_hint, text):
    """AC-F08-12: người ở phường Phú Yên mới vẫn được nhận khi viết chữ chỉ loại đơn vị."""
    assert locate(text, AdminResolver(["Đắk Lắk"], area_hint=area_hint)).commune_code == "22240"


@pytest.mark.parametrize("area_hint", [[], ["Phú Yên"]], ids=["khong-goi-y", "goi-y-phu-yen"])
@pytest.mark.parametrize(
    "text",
    [
        "nha toi o Phu Yen nuoc ngap toi co",
        "nhà tôi ở tỉnh Phú Yên nước ngập",
        "khu phố 3 Phú Yên nước lên",
        "nha o Binh Thuan",  # tên tỉnh cũ khác, trùng xã Bình Thuận cũ ở Buôn Hồ
    ],
)
def test_province_name_alone_names_no_commune(area_hint, text):
    """AC-F08-04, AC-F08-12: tên tỉnh cũ hay mới, có hay không có chữ "tỉnh", không phải tên xã."""
    loc = locate(text, AdminResolver(["Đắk Lắk"], area_hint=area_hint))
    assert loc.resolution == LocationResolution.KHONG_RO
    assert (loc.commune_code, loc.lat) == (None, None)


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("nước ngập hết Hòa Hiệp Trung rồi", "22261"),
        ("mat lien lac het Hoa Tam", "22291"),
        ("nước lên nhanh La Hai", "22081"),
        ("cách Hòa Thịnh 2 cây số", "22276"),
    ],
)
def test_words_ending_in_h_or_t_are_not_unit_words(text, code):
    """Chữ tắt "h" (huyện), "t" (tỉnh) phải là một chữ riêng: "hết", "nhanh", "cách" không phải."""
    assert locate(text, AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])).commune_code == code


@pytest.mark.parametrize("area_hint", [[], ["Phú Yên"]], ids=["khong-goi-y", "goi-y-phu-yen"])
def test_old_district_and_province_never_name_a_commune(area_hint):
    """AC-F08-06 cho mọi huyện cũ của địa bàn: "Tuy Hòa, Phú Yên" từng ra Xã Sơn Thành.

    Bộ khớp đọc "Hòa, Phú" ở chỗ hai địa danh giáp nhau thành xã Hòa Phú cũ của huyện Tây Hòa.
    """
    r = AdminResolver(["Đắk Lắk"], area_hint=area_hint)
    districts = {(u["districtType"], u["districtShort"], u["provinceShort"]) for u in _old_units()}
    assert len(districts) == 24
    wrong = {}
    for unit, district, province in sorted(districts):
        texts = [f"nhà ở {unit} {district}, {province} nước lên", f"o {unit} {district} {province}"]
        if province == "Phú Yên":  # tỉnh không còn: người viết dùng bản đồ cũ, tên trơn là tên huyện
            texts += [f"nhà ở {district}, {province} nước lên", f"{district} - {province}"]
        for text in texts:
            loc = locate(text, r)
            if loc.commune_code is not None:
                wrong[text] = loc.commune_name
    assert wrong == {}


@pytest.mark.parametrize("area_hint", [[], ["Phú Yên"]], ids=["khong-goi-y", "goi-y-phu-yen"])
def test_every_old_address_resolves_to_its_own_commune(area_hint):
    """Địa chỉ cũ ghi đủ xã, huyện, tỉnh thì ra đúng xã mới: "Ea Lâm, Sông Hinh, Phú Yên" từng ra Xã Sông Hinh.

    Đáp án là kết quả đổi địa chỉ chính thức viết đầy đủ của thư viện, không lấy từ bộ giải đang kiểm.
    """
    r = AdminResolver(["Đắk Lắk"], area_hint=area_hint)
    wrong = {}
    units = _old_units()
    assert len(units) > 280
    for u in units:
        truth = str(convert_address(f"{u['ward']}, {u['district']}, {u['province']}").ward_code)
        texts = [
            f"{u['ward']}, {u['district']}, {u['province']}",
            f"{u['ward']} {u['district']} {u['province']}",
        ]
        if not u["wardShort"].isdigit() and _clean(u["wardShort"]) not in _COMMON_WORD_NAMES:
            texts.append(f"{u['wardShort']}, {u['districtShort']}, {u['provinceShort']}")
        for text in texts:
            m = r.resolve(text)
            if m is None or m.ward_code != truth:
                wrong[text] = (m.ward if m else None, truth)
    assert wrong == {}


@pytest.mark.parametrize(
    ("province", "text", "code"),
    [
        # xã trùng tên một tỉnh (Yên Bái, Vĩnh Long): tên huyện của chính xã đó là đủ, không cần chữ "xã"
        ("Hà Nội", "nhà ở Yên Bài, Ba Vì, Hà Nội", "09706"),
        ("Thanh Hóa", "Vĩnh Long, Vĩnh Lộc nước lên", "15361"),
        ("Hà Nội", "nhà ở Yên Bái nước lên", None),
        ("Gia Lai", "nhà ở An Nhơn, Bình Định", None),  # thị xã An Nhơn cũ có phường Bình Định
        ("Gia Lai", "Bình Định, An Nhơn, Bình Định", "21907"),
        # "thị xã Nghi Sơn" không phải "xã Nghi Sơn"
        ("Thanh Hóa", "nhà ở thị xã Nghi Sơn, Thanh Hóa", None),
        ("Thanh Hóa", "xã Nghi Sơn, thị xã Nghi Sơn", "16654"),
    ],
)
def test_name_rules_hold_outside_the_demo_province(province, text, code):
    m = AdminResolver([province]).resolve(text)
    assert (m.ward_code if m is not None and m.score >= 1 else None) == code


# ---- F08 T013: bán kính theo nguồn tọa độ (hợp đồng C2)


@pytest.mark.parametrize(
    ("text", "reported", "radius", "precise"),
    [
        ("nha o 13.0712, 109.2156 co 4 nguoi", None, 50, True),
        ("cứu với https://maps.google.com/?q=12.889,109.257", None, 50, True),
        (f"nha em o {pluscode.encode(12.8901, 109.2602)}", None, 15, True),
        ("nước lên tới mái", ReportedLocation(lat=12.889, lon=109.257, source="pin"), 50, True),
        (
            "nước lên tới mái",
            ReportedLocation(lat=12.889, lon=109.257, accuracy_m=35, source="device"),
            35,
            True,
        ),
        (
            "nước lên tới mái",
            ReportedLocation(lat=12.889, lon=109.257, accuracy_m=3000, source="device"),
            3000,
            False,
        ),
    ],
    ids=["cap-so", "duong-link", "plus-code", "ghim", "thiet-bi-35m", "thiet-bi-3km"],
)
def test_uncertainty_follows_coordinate_source(resolver, text, reported, radius, precise):
    """AC-F08-18: nhãn cùng là ``toa_do`` nhưng độ chính xác khác nhau tới trăm lần."""
    loc = locate(text, resolver, reported=reported)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.uncertainty_m == radius
    assert shown_as_precise(loc) is precise
    assert is_precise(loc, PRECISE_MAX_M) is precise


@pytest.mark.parametrize(
    ("text", "resolution"),
    [
        ("số nhà 12 thôn Mỹ Xuân xã Hòa Thịnh", LocationResolution.SO_NHA),
        ("thôn Mỹ Xuân xã Hòa Thịnh", LocationResolution.THON_TO),
        ("xã Hòa Thịnh", LocationResolution.XA),
    ],
)
def test_commune_centroid_is_never_a_known_point(resolver, text, resolution):
    """AC-F08-17: độ phân giải khác ``toa_do`` thì tọa độ là tâm xã, bán kính là cỡ cả xã."""
    loc = locate(text, resolver)
    centre = resolver.resolve(text)
    assert loc.resolution == resolution
    assert (loc.lat, loc.lon) == (centre.lat, centre.lon)
    assert loc.uncertainty_m == round(resolver.area.radius_of("22276")) >= 3000
    assert not shown_as_precise(loc)
    assert not is_precise(loc, 800)


def test_register_house_is_known_but_not_flagged_as_a_point():
    """Hợp đồng ``location`` mục 2: ``precise`` kéo theo ``toa_do``. Sự vụ mở từ sổ hộ có tọa độ thật của căn nhà (30 m)
    nên so khoảng cách được, nhưng bàn trực vẫn ghi "số nhà" chứ không ghi "tọa độ"."""
    house = Location(
        lat=12.889, lon=109.257, resolution=LocationResolution.SO_NHA, confidence=0.8, uncertainty_m=30.0
    )
    assert is_precise(house, PRECISE_MAX_M)
    assert not shown_as_precise(house)


def test_unknown_location_is_never_precise():
    assert not is_precise(Location(), 1_000_000)


# ---- F08: Plus Code đầy đủ cho mọi nguồn tọa độ


@pytest.mark.parametrize(
    ("text", "lat", "lon"),
    [
        ("nha o 13.0712, 109.2156 co 4 nguoi", 13.0712, 109.2156),
        ("cứu với https://maps.google.com/?q=12.889,109.257", 12.889, 109.257),
    ],
    ids=["cap-so", "duong-link"],
)
def test_locate_coordinates_give_full_plus_code(resolver, text, lat, lon):
    """AC-F08-03, AC-F08-08."""
    loc = locate(text, resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.plus_code == pluscode.encode(lat, lon)
    assert len(loc.plus_code.replace("+", "")) == 10
    assert haversine_m(*pluscode.decode(loc.plus_code), lat, lon) < 15


def test_short_plus_code_is_stored_in_full(resolver):
    """AC-F08-09: mã người dân gõ thiếu 4 ký tự đầu; đội phải nhận mã đầy đủ, dùng được ở bất cứ đâu."""
    full = pluscode.encode(12.8901, 109.2602)
    loc = locate(f"nha em {full[4:].lower()} Hoa Thinh", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.commune_code == "22276"
    assert loc.plus_code == full
    assert full[4:].lower() in loc.raw_text  # lời người dân giữ nguyên


def test_short_plus_code_keeps_the_precision_the_citizen_gave(resolver):
    """Mã 11 ký tự có ô nhỏ hơn: khôi phục không được làm rơi ký tự nào sau dấu +."""
    full = pluscode.encode(12.8901, 109.2602)
    loc = locate(f"nha em {full[4:]}2 Hoa Thinh", resolver)
    assert loc.plus_code == f"{full}2"


def test_full_plus_code_is_stored_as_given(resolver):
    full = pluscode.encode(12.8901, 109.2602)
    assert locate(f"nha em o {full.lower()}", resolver).plus_code == full


def test_short_plus_code_far_from_commune_rejected(resolver):
    """AC-F08-09: mã chỉ ra chỗ cách tâm xã 55 km thì bỏ mã, giữ vị trí cấp xã."""
    loc = locate("nha em 8X2V+QH Hoa Thinh", resolver)
    assert loc.resolution == LocationResolution.XA
    assert (loc.commune_code, loc.plus_code) == ("22276", None)
    assert loc.confidence <= 0.7


def _zone_feature(zone_id: str, source: str | None) -> dict:
    props = {"zone_id": zone_id, "depth_class": "1_2m"}
    if source is not None:
        props["source"] = source
    ring = [[109, 12], [110, 12], [110, 13], [109, 13], [109, 12]]
    return {"type": "Feature", "properties": props, "geometry": {"type": "Polygon", "coordinates": [ring]}}


def test_flood_layer_knows_which_zones_are_illustrative(tmp_path):
    gj = {
        "type": "FeatureCollection",
        "depth_classes": {"1_2m": "1 đến 2 m"},
        "features": [
            _zone_feature("A", "minh_hoa_tong_hop"),
            _zone_feature("B", "synthetic"),  # tên cũ của cùng loại dữ liệu
            _zone_feature("C", "copernicus_ems"),
            _zone_feature("D", None),
        ],
    }
    p = tmp_path / "f.geojson"
    p.write_text(json.dumps(gj), encoding="utf-8")
    zones = FloodLayer.load(p).zones
    assert [z.illustrative for z in zones] == [True, True, False, False]
    assert zones[0].depth_label == "1 đến 2 m"


def test_shipped_flood_layer_is_marked_illustrative():
    """Lớp ngập đi kèm repo là đa giác tổng hợp đặt quanh tâm xã: dữ liệu phải tự nói điều đó."""
    from cuunan.config import get_settings
    from cuunan.geo.coords import ILLUSTRATIVE_SOURCE

    layer = FloodLayer.load(get_settings().data_dir / "reference" / "flood_zones.geojson")
    assert layer.zones
    assert all(z.illustrative and z.source == ILLUSTRATIVE_SOURCE for z in layer.zones)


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


def test_locate_link_gives_plus_code(resolver):
    """AC-F08-03, AC-F08-08: link bản đồ ra tọa độ kèm Plus Code 10 ký tự để đọc qua điện thoại."""
    loc = locate("cuu voi https://maps.google.com/?q=12.889,109.257", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.plus_code == pluscode.encode(12.889, 109.257)
    assert len(loc.plus_code.replace("+", "")) == 10


def test_locate_gps_gives_full_plus_code(resolver):
    loc = locate("nha o 13.0712, 109.2156 co 4 nguoi", resolver)
    assert loc.plus_code == pluscode.encode(13.0712, 109.2156)
    assert haversine_m(*pluscode.decode(loc.plus_code), 13.0712, 109.2156) < 15


@pytest.mark.parametrize("extra", ["", "R"], ids=["10-ky-tu", "11-ky-tu"])
def test_recovered_short_plus_code_is_stored_in_full(resolver, extra):
    """AC-F08-09: mã ngắn đọc một mình thì vô nghĩa, nên lưu mã đầy đủ, giữ đủ số ký tự người dân gửi."""
    full = pluscode.encode(12.8901, 109.2602) + extra
    loc = locate(f"nha em {full[4:].lower()} xa Hoa Thinh", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.plus_code == full
    assert haversine_m(*pluscode.decode(loc.plus_code), loc.lat, loc.lon) < 1


# ------------------------------------------------------------------ F08 T009, T012: tên tỉnh trùng tên phường mới
HINTS = pytest.mark.parametrize("area_hint", [[], ["Phú Yên"]], ids=["khong-goi-y", "goi-y-phu-yen"])


@HINTS
@pytest.mark.parametrize(
    "text",
    [
        "nha toi o Phu Yen nuoc ngap toi co",
        "nhà tôi ở tỉnh Phú Yên nước ngập",
        "nuoc ngap o Phu Yen, Dak Lak",
    ],
)
def test_province_name_alone_is_not_a_ward(text, area_hint):
    """AC-F08-04: chỉ nêu tên tỉnh cũ thì chưa biết xã, phải hỏi lại, không đoán phường trùng tên."""
    loc = locate(text, AdminResolver(["Đắk Lắk"], area_hint=area_hint))
    assert (loc.resolution, loc.commune_code, loc.lat) == (LocationResolution.KHONG_RO, None, None)


@HINTS
@pytest.mark.parametrize(
    ("text", "old_ward"),
    [
        ("thị trấn La Hai, Phú Yên", "Thị trấn La Hai"),
        ("nha o La Hai Phu Yen nuoc len toi mai", "Thị trấn La Hai"),
        ("nha o An My Phu Yen nuoc ngap", "Xã An Mỹ"),
        ("xã An Cư, Phú Yên", "Xã An Cư"),
    ],
)
def test_short_commune_name_wins_over_province_name(text, old_ward, area_hint):
    """Danh bạ ưu tiên tên dài, nên "La Hai, Phú Yên" từng bị gán vào phường Phú Yên, sai hẳn xã."""
    loc = locate(text, AdminResolver(["Đắk Lắk"], area_hint=area_hint))
    assert loc.commune_code != "22240"
    assert loc.old_admin_text is not None
    assert loc.old_admin_text.casefold().startswith(old_ward.casefold())

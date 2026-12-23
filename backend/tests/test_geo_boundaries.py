"""F08 US6 (GĐ1): ranh giới xã và vị trí do thiết bị gửi."""

import json
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError

from cuunan.auth.scope import UserScope
from cuunan.domain.enums import Channel, LocationResolution
from cuunan.domain.models import OUT_OF_AREA_VI, Location, ReportedLocation
from cuunan.geo import AdminResolver, locate
from cuunan.geo.boundaries import EDGE_SLACK_M, CommuneMap
from cuunan.geo.grid import cell_id, cell_of
from cuunan.geo.locate import CONFLICT_CONFIDENCE, GPS_UNCERTAINTY_M
from cuunan.service import CommandCenter
from cuunan.service.center import ScopeDeniedError

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"
OWN, AROUND = REFERENCE / "communes.geojson", REFERENCE / "communes-giap-ranh.geojson"
HOA_THINH, XUAN_PHUOC = (12.8896, 109.2570), (13.2886, 109.0691)
AYUN_PA = (13.4094, 108.4350)  # Gia Lai, cách ranh 12 km mà vẫn trong khung bao của một huyện Đắk Lắk
VAN_NINH = (12.7000, 109.2200)  # Khánh Hòa, giáp phía nam
AT_SEA = (13.0500, 109.3900)  # ngoài khơi Tuy Hòa, trong khung bao
BUON_MA_THUOT = (12.6797, 108.0377)


@pytest.fixture(scope="module")
def communes() -> CommuneMap:
    found = CommuneMap.load(OWN, AROUND)
    assert found is not None
    return found


@pytest.fixture(scope="module")
def resolver(communes) -> AdminResolver:
    return AdminResolver(["Đắk Lắk"], boundaries=communes)


# ------------------------------------------------------------------ dữ liệu ranh giới (T026)
def test_boundary_file_matches_the_address_library(communes, resolver):
    """Đủ xã của tỉnh, cùng mã với danh bạ địa chỉ, và tâm xã của danh bạ nằm trong đa giác cùng mã."""
    centres = {pl.match.ward_code: pl.match for pl in resolver._places if pl.match.old_text is None}
    assert len(centres) == 102
    assert {c.code for c in communes.own} == set(centres)
    for c in communes.own:
        centre = centres[c.code]
        assert c.name == centre.ward
        assert c.contains(centre.lat, centre.lon), c.name


def test_boundary_files_say_where_they_come_from():
    for path in (OWN, AROUND):
        head = json.loads(path.read_text(encoding="utf-8"))
        assert head["license"] == "CC-BY-3.0-IGO"
        assert head["url"].startswith("https://data.humdata.org/")
        assert head["source_date"]
        assert head["retrieved_at"]


# ------------------------------------------------------------------ AC-F08-22, AC-F08-24 (T027)
def test_gps_gets_commune_from_boundary(resolver):
    loc = locate("ghim 12.8896, 109.2570 cuu voi", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert (loc.commune_code, loc.commune_name) == ("22276", "Xã Hòa Thịnh")
    assert loc.province_name == "Tỉnh Đắk Lắk"
    assert loc.in_area is True
    assert loc.doubt_vi is None


def test_bbox_point_outside_province_is_out_of_area(resolver):
    lat, lon = AYUN_PA
    assert resolver.area.in_boxes(lat, lon) is True  # chỉ có khung bao thì nhận nhầm
    for point in (AYUN_PA, VAN_NINH):
        loc = locate(f"ghim {point[0]:.4f}, {point[1]:.4f}", resolver)
        assert loc.in_area is False
        assert loc.commune_code is None
        assert not loc.usable


def test_device_point_gets_the_commune_it_lies_in(resolver):
    device = ReportedLocation(lat=XUAN_PHUOC[0], lon=XUAN_PHUOC[1], accuracy_m=20, source="device")
    loc = locate("cứu với nước lên tới mái", resolver, reported=device)
    assert (loc.commune_code, loc.commune_name) == ("22111", "Xã Xuân Phước")


def test_boat_off_the_coast_stays_in_area_and_keeps_the_commune_named(resolver):
    """Biển không thuộc xã nào: không được đẩy người trên thuyền ra khỏi địa bàn, cũng không đoán xã."""
    lat, lon = AT_SEA
    loc = locate(f"thuyền trôi ở {lat:.4f}, {lon:.4f}, nhà ở phường Tuy Hòa", resolver)
    assert loc.in_area is True
    assert loc.commune_name == "Phường Tuy Hòa"
    assert locate(f"thuyền trôi ở {lat:.4f}, {lon:.4f}", resolver).commune_code is None


def test_house_just_over_the_province_line_is_still_ours(communes):
    """Ranh đã đơn giản hóa và GPS có sai số: sát ranh tỉnh dưới 300 m vẫn nhận, xa hơn thì là tỉnh khác."""
    lat, lon = VAN_NINH
    assert communes.at(lat, lon) is None
    # đi thẳng lên phía bắc, mỗi bước khoảng 56 m, tới khi được nhận là trong tỉnh
    lat, edge = next(
        (la, c) for i in range(600) if (c := communes.at(la := lat + i * 0.0005, lon)) is not None
    )
    assert EDGE_SLACK_M - 60 < edge.distance_m(lat, lon) <= EDGE_SLACK_M


# ------------------------------------------------------------------ tin nêu xã này, tọa độ ở xã khác
def test_pin_far_from_the_commune_named_is_flagged(resolver):
    lat, lon = XUAN_PHUOC
    loc = locate(f"nhà mẹ em ở xã Hòa Thịnh, Tây Hòa, vị trí {lat}, {lon}", resolver)
    assert (loc.lat, loc.lon) == (lat, lon)  # người gửi tự ghi tọa độ: giữ, không tự chọn thay
    assert loc.commune_name == "Xã Xuân Phước"
    assert loc.old_admin_text is None  # tên cũ trong tin là của xã kia
    assert loc.confidence == CONFLICT_CONFIDENCE
    assert loc.doubt_vi is not None
    assert "Xã Hòa Thịnh" in loc.doubt_vi
    assert "Xã Xuân Phước" in loc.doubt_vi
    assert "km" in loc.doubt_vi
    assert str(lat) not in loc.doubt_vi


def test_neighbour_commune_named_near_the_border_is_not_a_conflict(resolver, communes):
    """Người ở sát ranh hay nêu xã bên cạnh: dưới 2 km không báo mâu thuẫn, xã vẫn theo ranh giới."""
    lat, lon = HOA_THINH
    lat, other = next(
        (la, c) for i in range(300) if (c := communes.at(la := lat + i * 0.001, lon)) and c.code != "22276"
    )
    loc = locate(f"nhà ở xã Hòa Thịnh, vị trí {lat:.5f}, {lon:.5f}", resolver)
    assert loc.commune_code == other.code
    assert loc.doubt_vi is None
    assert loc.confidence == 0.9


def _just_outside_hoa_thinh(communes) -> tuple[float, float]:
    """Điểm ở xã khác, cách ranh Xã Hòa Thịnh từ 700 tới 900 m."""
    own = communes.get("22276")
    lat, lon = HOA_THINH
    return next(
        (la, lon)
        for i in range(600)
        if 700 < own.distance_m(la := lat + i * 0.001, lon) < 900 and communes.at(la, lon) is not None
    )


def test_commune_named_is_kept_while_the_accuracy_circle_touches_it(resolver, communes):
    """Máy sai 1 km thì tâm vòng hay rơi sang xã bên: tên xã người dân nói đáng tin hơn, miễn là vòng còn chạm xã đó."""
    lat, lon = _just_outside_hoa_thinh(communes)
    there = communes.at(lat, lon)

    def named(accuracy_m: float) -> Location:
        device = ReportedLocation(lat=lat, lon=lon, accuracy_m=accuracy_m, source="device")
        return locate("nước lên nhanh, xã Hòa Thịnh, Tây Hòa", resolver, reported=device)

    assert named(1_000).commune_code == "22276"
    assert named(20).commune_code == there.code != "22276"
    assert named(1_000).doubt_vi is None
    assert named(20).doubt_vi is None


def test_coarse_fix_alone_does_not_name_a_commune(resolver):
    """Sai số 3 km thì xã của tâm vòng chỉ đúng khoảng 70% (nhà thật ở Đắk Lắk): để trống, không đoán (FR-019)."""

    def alone(accuracy_m: float) -> Location:
        device = ReportedLocation(lat=HOA_THINH[0], lon=HOA_THINH[1], accuracy_m=accuracy_m, source="device")
        return locate("cứu với, nước lên tới mái", resolver, reported=device)

    assert alone(800).commune_code == "22276"
    assert alone(3_000).commune_code is None
    assert alone(3_000).in_area is True


@pytest.mark.parametrize("where", [BUON_MA_THUOT, (10.7769, 106.7009)], ids=["trong tỉnh", "TP. Hồ Chí Minh"])
def test_phone_far_away_does_not_replace_the_commune_in_the_message(resolver, where):
    """Người thân ở xa bấm "Gửi vị trí" mà không chọn báo hộ: đội không được tới chỗ chiếc điện thoại."""
    device = ReportedLocation(lat=where[0], lon=where[1], accuracy_m=15, source="device")
    loc = locate("ba mẹ kẹt trên mái, thôn Mỹ Xuân xã Hòa Thịnh, Tây Hòa", resolver, reported=device)
    assert loc.commune_name == "Xã Hòa Thịnh"
    assert loc.resolution == LocationResolution.THON_TO
    assert loc.in_area is True
    assert loc.accuracy_m is None
    assert loc.confidence <= 0.3
    assert loc.doubt_vi is not None
    assert "Xã Hòa Thịnh" in loc.doubt_vi


def test_phone_near_the_commune_named_is_used(resolver):
    device = ReportedLocation(lat=HOA_THINH[0], lon=HOA_THINH[1], accuracy_m=15, source="device")
    loc = locate("nhà em ở xã Hòa Thịnh, Tây Hòa", resolver, reported=device)
    assert loc.resolution == LocationResolution.TOA_DO
    assert loc.doubt_vi is None
    assert loc.confidence == 0.9


# ------------------------------------------------------------------ dữ liệu thiếu, hỏng, hay của tỉnh khác
def test_without_boundaries_the_old_rule_still_works():
    plain = AdminResolver(["Đắk Lắk"])
    loc = locate("ghim 12.8896, 109.2570 cuu voi", plain)
    assert (loc.in_area, loc.commune_code) == (True, None)


def test_broken_or_missing_file_is_ignored(tmp_path, caplog):
    bad = tmp_path / "communes.geojson"
    bad.write_text('{"type": "FeatureCollection", "features": [{"properties": {}}]}', encoding="utf-8")
    assert CommuneMap.load(tmp_path / "khong-co.geojson") is None
    assert CommuneMap.load(bad) is None
    assert "communes.geojson" in caplog.text


def test_boundaries_of_another_province_are_not_used(communes):
    """Phát lại S2 tới S4 ở tỉnh khác: tệp dùng chung của Đắk Lắk không được đẩy tọa độ của họ ra ngoài địa bàn."""
    other = AdminResolver(["Quảng Ngãi"], boundaries=communes)
    assert other.area.communes is None
    assert other.area.contains(15.1205, 108.7923) is True


def test_boundaries_with_a_missing_commune_are_refused(communes, caplog):
    part = CommuneMap(communes.own[1:], communes.around)
    area = AdminResolver(["Đắk Lắk"], boundaries=part).area
    assert area.communes is None
    assert "ranh giới" in caplog.text


# ------------------------------------------------------------------ AC-F08-23 (T028)
@pytest.fixture
def center_with_map(settings, clock) -> CommandCenter:
    for path in (OWN, AROUND):
        shutil.copy(path, settings.data_dir / "reference")
    return CommandCenter(settings, use_configured_client=False, clock=clock)


def test_pin_recomputes_commune(center_with_map, operator):
    center = center_with_map
    res = center.ingest("nhà ở xã Hòa Thịnh, Tây Hòa nước ngập tới cổ, có 3 người", Channel.WEB)
    assert center.incident(res.incident_id).location.commune_code == "22276"
    center.set_location(res.incident_id, *XUAN_PHUOC, operator)
    loc = center.incident(res.incident_id).location
    assert (loc.commune_code, loc.commune_name) == ("22111", "Xã Xuân Phước")
    assert loc.old_admin_text is None
    entry = [e for e in center.ledger if e.action == "SET_LOCATION"][-1]
    assert entry.payload["commune_code"] == "22111"
    assert entry.payload["commune_from"] == "22276"
    assert center.ledger.verify()
    assert "13.28" not in json.dumps(entry.payload)  # không tọa độ thô trong nhật ký


def test_pin_in_another_province_names_the_commune(center_with_map, operator):
    center = center_with_map
    res = center.ingest("nhà ở xã Hòa Thịnh, Tây Hòa nước ngập tới cổ", Channel.WEB)
    with pytest.raises(ValueError, match="Xã Vạn Ninh, Tỉnh Khánh Hòa") as err:
        center.set_location(res.incident_id, *VAN_NINH, operator)
    assert str(err.value).startswith(OUT_OF_AREA_VI)
    assert center.incident(res.incident_id).location.commune_code == "22276"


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
    assert loc.commune_name == "Xã Hòa Thịnh"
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


def test_area_check_carries_its_commune_and_stays_in_scope(center_with_map, operator):
    """Khảo sát ô im lặng (F38): sự vụ mang xã của ô, nên người trực xã khác không tạo ra sự vụ mình không mở được."""
    center = center_with_map
    mine, theirs = cell_id(cell_of(*HOA_THINH)), cell_id(cell_of(*XUAN_PHUOC))
    center.silence.load_cells({mine: 35, theirs: 20}, source="tong_hop")
    center.scope_of = lambda actor: UserScope(frozenset({"22276"}))
    incident_id, created = center.create_area_check(mine, operator)
    assert created
    assert center.incident(incident_id).location.commune_name == "Xã Hòa Thịnh"
    with pytest.raises(ScopeDeniedError, match="Ô này không thuộc xã bạn phụ trách"):
        center.create_area_check(theirs, operator)
    [denied] = [e for e in center.ledger if e.action == "AUTH:TU_CHOI"]
    assert (denied.payload["reason"], denied.payload["cell"]) == ("pham_vi_xa", theirs)

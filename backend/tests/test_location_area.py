"""Vị trí nói thật (hợp đồng C2): tọa độ ngoài địa bàn, bán kính bất định, Plus Code ngắn.

Rà soát GĐ0 tái hiện ba lỗi: tin "Hà Nội 21.0285, 105.8542" được giao cho một đội cách 941 km; mã ngắn
"8X2V+QH Hòa Thịnh" giải ra điểm cách tâm xã 55 km mà vẫn giữ độ tin cậy 0,85; nhãn thôn/số nhà khiến
người xem tưởng vị trí chính xác trong khi tọa độ vẫn là tâm xã.
"""

from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.dispatch import plan_dispatch
from cuunan.domain.enums import Channel, IncidentState, LocationResolution, Priority
from cuunan.domain.models import OUT_OF_AREA_VI, Location
from cuunan.geo import AdminResolver, haversine_m, locate, pluscode
from cuunan.reports import CAP_NS, build_cap
from tests.conftest import T0
from tests.intake_helpers import post_incident
from tests.test_center_flow import MSG_A
from tests.test_dispatch import TEAM, _inc

S = IncidentState
R = LocationResolution
DATA = Path(__file__).resolve().parents[2] / "data"
HA_NOI = "Cứu với, 3 người mắc kẹt trên mái nhà, nước lên nhanh lắm. Vị trí 21.0285, 105.8542"
HOA_THINH = (12.8896, 109.257)  # tâm xã Hòa Thịnh mới


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"])


# ------------------------------------------------------------------ địa bàn hoạt động


@pytest.mark.parametrize(
    ("province", "text", "ward"),
    [
        ("Quảng Ngãi", "đảo Lý Sơn nước ngập, cần giúp", "Đặc khu Lý Sơn"),
        ("Đà Nẵng", "đặc khu Hoàng Sa", "Đặc khu Hoàng Sa"),
        ("Hồ Chí Minh", "ở Côn Đảo cần giúp", "Đặc khu Côn Đảo"),
        ("Quảng Trị", "đặc khu Cồn Cỏ", "Đặc khu Cồn Cỏ"),
        ("Hải Phòng", "huyện đảo Bạch Long Vĩ, Hải Phòng", "Đặc khu Bạch Long Vĩ"),
    ],
)
def test_provinces_with_an_island_district_without_communes_load(province, text, ward):
    """Năm huyện đảo cũ không chia xã: gói địa chỉ không có tên xã và tọa độ, trước đây làm sập lúc khởi động."""
    match = AdminResolver([province]).resolve(text)
    assert match is not None
    assert match.ward == ward


def test_old_name_of_an_island_district_has_no_blank_part():
    match = AdminResolver(["Quảng Ngãi"]).resolve("huyện Lý Sơn, Quảng Ngãi")
    assert match is not None
    assert match.old_text == "Huyện Lý Sơn, Tỉnh Quảng Ngãi"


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


def test_old_names_with_out_of_area_pin_asks_again():
    """AC-F01-11 (F01 T013), đúng tin không dấu của tiêu chí: tên xã, huyện, tỉnh CŨ cộng một ghim.

    Vùng là vùng dựng từ cấu hình mặc định (tỉnh Đắk Lắk mới), như ``CommandCenter`` dựng, không phải khung vẽ tay.
    Ghim ở Hà Nội: vị trí ngoài địa bàn, không dùng được để điều đội, yêu cầu ghi thiếu ``location`` để hỏi lại
    người dân, và ghim vẫn được giữ cho người trực xác minh. Ghim ở tâm xã Hòa Thịnh mới: trong địa bàn, dùng được.
    Khóa hồi quy: hành vi có từ PR #46.
    """
    from cuunan.config import Settings
    from cuunan.domain.enums import Hazard, ResultSource
    from cuunan.domain.models import ExtractedRequest

    s = Settings(_env_file=None)  # pyright: ignore[reportCallIssue]  (không đọc .env của máy)
    assert s.operating_provinces == ["Đắk Lắk"]
    configured = AdminResolver(
        s.operating_provinces, DATA / "reference" / "admin_aliases.csv", area_hint=s.area_hint_old_provinces
    )
    text = "cuu voi nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, ghim {}, {}"

    def request(lat: float, lon: float) -> ExtractedRequest:
        loc = locate(text.format(lat, lon), configured)
        return ExtractedRequest(
            report_id="m-ac-f01-11",
            channel=Channel.ZALO,
            received_at=T0,
            hazards=[Hazard.NUOC_DANG],
            location=loc,
            extraction_confidence=0.7,
            source=ResultSource.RULES,
            model_version="t",
        )

    ha_noi = request(21.0285, 105.8542)
    assert ha_noi.location is not None
    assert (ha_noi.location.resolution, ha_noi.location.in_area) == (R.TOA_DO, False)
    assert (ha_noi.location.lat, ha_noi.location.lon) == (21.0285, 105.8542)  # ghim giữ nguyên, không tự đoán
    assert not ha_noi.location.usable
    assert "location" in ha_noi.missing_fields

    hoa_thinh = request(12.8896, 109.2570)
    assert hoa_thinh.location is not None
    assert (hoa_thinh.location.resolution, hoa_thinh.location.in_area) == (R.TOA_DO, True)
    assert hoa_thinh.location.usable
    assert "location" not in hoa_thinh.missing_fields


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


def test_gps_and_map_links_get_a_plus_code(resolver):
    """F08 tiêu chí 3: link Google Maps có tọa độ → toa_do và có Plus Code."""
    loc = locate("https://maps.google.com/?q=12.889,109.257 cứu với", resolver)
    assert loc.resolution == R.TOA_DO
    assert loc.plus_code == pluscode.encode(12.889, 109.257)
    assert haversine_m(*pluscode.decode(loc.plus_code), 12.889, 109.257) < 15


def test_full_plus_code_outside_the_province_is_flagged(resolver):
    loc = locate(f"o day {pluscode.encode(21.0285, 105.8542)} cuu voi", resolver)
    assert (loc.resolution, loc.in_area, loc.uncertainty_m) == (R.TOA_DO, False, 15)


def test_full_plus_code_outside_vietnam_is_ignored_not_fatal(resolver):
    """Như tọa độ ngoài lãnh thổ: bỏ qua mã, không làm hỏng việc tiếp nhận tin."""
    loc = locate(f"o day {pluscode.encode(48.8566, 2.3522)} xa Hoa Thinh huyen Tay Hoa", resolver)
    assert loc.resolution != R.TOA_DO
    assert loc.plus_code is None
    assert loc.commune_name == "Xã Hòa Thịnh"


@pytest.mark.parametrize("text", ["mã C2V+QH", "mã V7G5+X nhé", "mã 7P4FV7Q+RR"])
def test_malformed_plus_codes_are_ignored(text):
    assert pluscode.find_plus_code(text) is None


def test_plus_code_cell_size_follows_its_length():
    assert pluscode.cell_size_deg("7P4FV7Q4+RR") == pytest.approx((0.000125, 0.000125))
    assert pluscode.cell_size_deg("7P4FV7Q4+") == pytest.approx((0.0025, 0.0025))
    assert pluscode.cell_size_deg("7P4F0000+") == pytest.approx((1.0, 1.0))
    assert pluscode.cell_size_deg("V7Q4+RR") == pytest.approx((0.000125, 0.000125))


# ------------------------------------------------------------------ luồng: không điều đội ra ngoài địa bàn


def _reasons(center, incident_id: str) -> list[str]:
    return [
        e.payload.get("reason", "")
        for e in center.ledger.for_incident(incident_id)
        if e.action.startswith("STATE:")
    ]


def test_out_of_area_report_waits_for_a_human_and_is_never_proposed(center):
    r = center.ingest(HA_NOI, Channel.ZALO)
    inc = center.incident(r.incident_id)
    assert inc.state == S.NEED_INFO
    assert inc.location.in_area is False
    assert OUT_OF_AREA_VI in _reasons(center, r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1  # vẫn là P1: người trực thấy ngay, I4 vẫn đếm giờ
    assert "R_NGOAI_DIA_BAN" in inc.triage.rule_hits
    assert OUT_OF_AREA_VI in inc.triage.rationale_vi
    assert inc.triage.actionability == 0.0
    assert "HOI_VI_TRI" in [m.template_id for m in center.store.outbox]
    plan = center.propose_dispatch()
    assert r.incident_id not in {a["incident_id"] for a in plan["assignments"]}
    assert r.incident_id not in plan["unassigned"]
    assert center.ledger.verify()


def test_solver_never_takes_an_out_of_area_incident():
    far = _inc("P1", 21.0285, 105.8542)
    far.location = Location(lat=21.0285, lon=105.8542, resolution=R.TOA_DO, confidence=0.9, in_area=False)
    plan = plan_dispatch([far], [TEAM], T0)
    assert plan.assignments == []
    # F14 T010 (AC-F14-06): không bỏ tin; sự vụ nằm trong danh sách chưa có đội với lý do "ngoài địa bàn".
    assert plan.unassigned == [far.incident_id]
    assert plan.unassigned_reasons == {far.incident_id: "NGOAI_DIA_BAN"}


def test_in_area_follow_up_reopens_an_out_of_area_report(center):
    a = center.ingest(HA_NOI, Channel.SMS, phone="0900000201")
    b = center.ingest(
        "Em gửi nhầm vị trí, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa", Channel.SMS, phone="0900000201"
    )
    assert b.merged
    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.location.in_area is True
    assert inc.location.commune_name == "Xã Hòa Thịnh"
    assert inc.state == S.TRIAGED
    assert center.propose_dispatch()["assignments"][0]["incident_id"] == a.incident_id


def test_in_area_coordinates_follow_up_reopens_an_out_of_area_report(center):
    """Cùng số, tọa độ đúng gửi sau tọa độ nhầm (cách hàng trăm km): luật cùng số R3 không coi đó là hai nhà."""
    a = center.ingest(HA_NOI, Channel.SMS, phone="0900000203")
    b = center.ingest(
        f"Em gửi nhầm, vị trí đúng {HOA_THINH[0]}, {HOA_THINH[1]}", Channel.SMS, phone="0900000203"
    )
    assert b.merged
    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.location.in_area is True
    assert inc.triage is not None
    assert inc.triage.category.value == "P1"


def test_out_of_area_follow_up_never_replaces_an_in_area_location(center):
    a = center.ingest(MSG_A, Channel.SMS, phone="0900000202")
    before = center.incident(a.incident_id).location
    b = center.ingest("nhà em ở 21.0285, 105.8542 nhé", Channel.SMS, phone="0900000202")
    assert b.merged
    inc = center.incident(a.incident_id)
    assert inc.location == before
    assert inc.state == S.TRIAGED


def test_operator_pin_outside_the_area_is_refused(center, operator):
    r = center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO)
    with pytest.raises(ValueError, match="ngoài địa bàn"):
        center.set_location(r.incident_id, 21.0285, 105.8542, operator)
    inc = center.incident(r.incident_id)
    assert inc.location.lat is None
    assert inc.state == S.NEED_INFO


def test_operator_pin_inside_the_area_has_a_pin_radius(center, operator):
    r = center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO)
    view = center.set_location(r.incident_id, 12.8901, 109.2602, operator)
    assert view["location"]["uncertainty_m"] == 30
    assert view["location"]["in_area"] is True


def test_s1_households_lie_inside_their_circle():
    """SC-004: vòng người trực nhìn thấy phải chứa ngôi nhà, kể cả khi tọa độ chỉ là tâm xã."""
    folder = DATA / "scenarios" / "S1-dong-dak-lak-2025-11"

    def rows(name: str) -> list[dict]:
        return [json.loads(line) for line in (folder / name).read_text(encoding="utf-8").splitlines() if line]

    labels = {row["msg_id"]: row for row in rows("labels.jsonl")}
    resolver = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])
    inside = []
    for message in rows("messages.jsonl"):
        label = labels[message["msg_id"]]
        if label["lat"] is None or "cấp xã" in label["notes"]:  # nhãn là tâm xã, không phải một ngôi nhà
            continue
        loc = locate(message["text"], resolver)
        if loc.lat is None:
            continue
        inside.append(haversine_m(loc.lat, loc.lon, label["lat"], label["lon"]) <= loc.uncertainty_m)
    assert len(inside) >= 60
    assert sum(inside) / len(inside) >= 0.95


# ------------------------------------------------------------------ API và CAP


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_incident_views_carry_radius_and_area_verdict(client):
    iid = post_incident(client, MSG_A)["incident_id"]
    loc = client.get(f"/api/incidents/{iid}").json()["location"]
    assert loc["in_area"] is True
    assert loc["uncertainty_m"] > 3_000  # tâm xã: cỡ cả xã dù nhãn là thôn
    assert loc["plus_code"] is None  # tâm xã không có Plus Code: mã sẽ giả vờ chính xác tới 15 m
    far = post_incident(client, HA_NOI)
    assert far["state"] == "NEED_INFO"
    row = next(r for r in client.get("/api/incidents").json() if r["incident_id"] == far["incident_id"])
    assert (row["location"]["in_area"], row["location"]["uncertainty_m"]) == (False, 50)
    assert row["location"]["plus_code"] == pluscode.encode(21.0285, 105.8542)
    pin = {"lat": 21.0285, "lon": 105.8542}
    headers = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
    r = client.post(f"/api/incidents/{far['incident_id']}/location", json=pin, headers=headers)
    assert r.status_code == 409
    assert "ngoài địa bàn" in r.json()["detail"]


def test_cap_uses_the_honest_radius_and_leaves_out_of_area_points_out(center):
    a = center.ingest(MSG_A, Channel.ZALO)
    b = center.ingest(HA_NOI, Channel.ZALO)
    assert center.incident(b.incident_id).triage.category == Priority.P1
    xml = build_cap(
        list(center.store.incidents.values()),
        sender="cuunan@example.com",
        identifier="t",
        now=T0,
        area_name="Đắk Lắk",
    )
    circles = [c.text or "" for c in ET.fromstring(xml).iter(f"{{{CAP_NS}}}circle")]
    assert len(circles) == 1
    radius_km = float(circles[0].split()[1])
    assert radius_km == pytest.approx(center.incident(a.incident_id).location.uncertainty_m / 1000, abs=0.001)

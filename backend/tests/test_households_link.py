"""F38 US7: gắn sự vụ với hộ, không tự ghép khi không chắc (AC-F38-20, AC-F38-21, AC-F38-22; research.md R-04)."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.models import ReportedLocation
from cuunan.domain.state_machine import Actor
from tests.test_household_review import hh, load

S = HouseholdState
TRUC_ACTOR = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
BASE = (12.8900, 109.2600)
TEXT = "Nước lên tới cửa sổ rồi, nhà có ba người, cứu với"


def _pinned(center, lat=BASE[0], lon=BASE[1]) -> str:
    r = center.ingest(
        TEXT, Channel.WEB, reported_location=ReportedLocation(lat=lat, lon=lon, accuracy_m=10, source="pin")
    )
    return r.incident_id


def _links(center, action):
    return [e for e in center.ledger if e.action == action]


def test_link_single_household_within_radius(center):
    load(center, hh("GAN", at=(12.89036, 109.2600)), hh("XA", at=(12.89270, 109.2600)))  # ~40 m và ~300 m
    iid = _pinned(center)
    (link,) = center.households.links_for(iid)
    assert (link.household_id, link.method) == ("GAN", "khoang_cach")
    assert link.distance_m is not None
    assert 35 < link.distance_m < 45
    assert center.households.current_state("GAN") == S.CAN_HO_TRO
    assert center.households.current_state("XA") == S.CHUA_RO
    (entry,) = _links(center, "HOUSEHOLD:LINK")
    assert entry.payload["household_id"] == "GAN"
    assert entry.payload["incident_id"] == iid
    assert entry.payload["method"] == "khoang_cach"
    assert "lat" not in entry.payload  # không tọa độ thô trong nhật ký (AC-F02-10)


@pytest.mark.parametrize("accuracy_m", [None, 4_000.0], ids=["so nha o tam xa", "may dinh vi sai 4 km"])
def test_a_household_near_a_point_that_is_not_the_house_is_left_alone(center, accuracy_m):
    """ "Nhà số 12 xã Hòa Thịnh" có nhãn số nhà nhưng tọa độ là tâm xã: hộ ở cạnh ủy ban xã không phải hộ đang kêu cứu."""
    text = "Nhà số 12 xã Hòa Thịnh, nước lên tới cửa sổ rồi, nhà có ba người, cứu với"
    where = accuracy_m and ReportedLocation(lat=BASE[0], lon=BASE[1], accuracy_m=accuracy_m, source="device")
    iid = center.ingest(text, Channel.WEB, reported_location=where or None).incident_id
    loc = center.incident(iid).location
    load(center, hh("GAN-UB", at=(loc.lat, loc.lon)))
    assert center.households.auto_link(iid) is None
    assert center.households.current_state("GAN-UB") == S.CHUA_RO
    # Người trực vẫn chọn tay được sau khi gọi hỏi
    assert [c["household_id"] for c in center.households.candidates(iid, TRUC_ACTOR)] == ["GAN-UB"]


def test_ambiguous_link_left_to_human(center):
    load(center, hh("H-50", at=(12.89045, 109.2600)), hh("H-70", at=(12.8900, 109.26065)))  # ~50 m và ~70 m
    iid = _pinned(center)
    assert center.households.links_for(iid) == []  # hai hộ trong bán kính: không tự ghép
    assert _links(center, "HOUSEHOLD:LINK") == []
    cands = center.households.candidates(iid, TRUC_ACTOR)
    assert [c["household_id"] for c in cands] == ["H-50", "H-70"]
    assert set(cands[0]) == {"household_id", "thon", "distance_m"}
    link = center.households.link_manual(iid, "H-70", TRUC_ACTOR)
    assert (link.method, link.actor_id) == ("nguoi_chon", "truc-xa-b")
    (entry,) = _links(center, "HOUSEHOLD:LINK")
    assert entry.payload["method"] == "nguoi_chon"
    assert center.households.current_state("H-70") == S.CAN_HO_TRO
    # Tối đa 5 ứng viên
    load(center, *[hh(f"N-{i}", at=(12.8900 + i * 0.0001, 109.2600)) for i in range(8)])
    assert len(center.households.candidates(iid, TRUC_ACTOR)) == 5


def test_unlink_restores_previous_state(center, clock):
    svc = load(center, hh("GAN", at=(12.89036, 109.2600)))
    svc.record_status("GAN", S.O_LAI_AN_TOAN, StatusSource.TO_TRUONG, "truc-xa", clock())
    iid = _pinned(center)
    assert svc.current_state("GAN") == S.CAN_HO_TRO
    restored = svc.unlink(iid, "GAN", TRUC_ACTOR, "ghép nhầm: tin của nhà bên cạnh")
    assert restored == S.O_LAI_AN_TOAN
    assert svc.current_state("GAN") == S.O_LAI_AN_TOAN
    assert svc.links_for(iid) == []
    (entry,) = _links(center, "HOUSEHOLD:UNLINK")
    assert entry.payload["household_id"] == "GAN"
    assert entry.payload["incident_id"] == iid
    assert entry.payload["reason"] == "ghép nhầm: tin của nhà bên cạnh"


def test_manual_merge_moves_household_link(center):
    """Gộp tay: hộ đi theo tin sang sự vụ được giữ, không bị đưa về "chưa rõ" khi sự vụ bị gộp đóng."""
    svc = load(center, hh("H-A", at=(12.8800, 109.2400)), hh("H-B", at=(12.9000, 109.2800)))
    kept = _pinned(center, 12.8800, 109.2400)
    absorbed = _pinned(center, 12.9000, 109.2800)
    center.merge_incidents(kept, absorbed, "gọi lại: cùng một gia đình báo hai địa chỉ", TRUC_ACTOR)
    assert {lk.household_id for lk in svc.links_for(kept)} == {"H-A", "H-B"}
    assert svc.links_for(absorbed) == []
    last = svc.history("H-B")[-1]
    assert (last.state, last.incident_id) == (S.CAN_HO_TRO, kept)
    moved = [e for e in _links(center, "HOUSEHOLD:LINK") if e.payload.get("from_incident_id") == absorbed]
    assert [e.payload["household_id"] for e in moved] == ["H-B"]


def test_repin_links_household(center):
    """Tin không có vị trí: chưa gắn; cán bộ ghim vị trí sát một hộ thì sự vụ được gắn (T042)."""
    svc = load(center, hh("GAN", at=(12.89036, 109.2600)))
    r = center.ingest("Cứu với, nhà tôi ngập sâu, có hai ông bà già", Channel.WEB)
    assert svc.links_for(r.incident_id) == []
    center.set_location(r.incident_id, 12.8900, 109.2600, TRUC_ACTOR)
    (link,) = svc.links_for(r.incident_id)
    assert (link.household_id, link.method) == ("GAN", "khoang_cach")

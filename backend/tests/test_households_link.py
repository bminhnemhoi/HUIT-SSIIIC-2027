"""F38 US7: gắn sự vụ với hộ, không tự ghép khi không chắc (AC-F38-20, AC-F38-21, AC-F38-22; research.md R-04)."""

from __future__ import annotations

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

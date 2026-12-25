"""Hành động có hậu quả đi qua lá chắn chính sách, có danh tính người làm và được ghi nhật ký đúng giờ."""

import hashlib

import pytest

from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision
from tests.report_data import signed_cap
from tests.test_center_flow import MSG_A


def test_refused_action_is_logged_at_system_time(center, clock, operator):
    """Dòng POLICY dùng đồng hồ hệ thống như mọi dòng khác (giờ kịch bản 2025, không phải giờ máy)."""
    a = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch(operator)
    clock.advance(minutes=7)
    with pytest.raises(PolicyViolationError):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), operator)
    refused = [e for e in center.ledger if e.action.startswith("POLICY:")]
    assert [e.at for e in refused] == [clock.t]


# ------------------------------------------------------------------ xuất CAP (hợp đồng C3, POL-006, F17)


@pytest.mark.parametrize("role", [Role.TRUC_XA, Role.DOI_TRUONG, Role.QUAN_TRI])
def test_cap_export_by_anyone_but_the_commander_is_refused_and_logged(center, clock, role):
    center.ingest(MSG_A, Channel.ZALO)
    actor = Actor(ActorKind.HUMAN, "nguoi-thu", role)
    with pytest.raises(PolicyViolationError) as refused:
        center.export_cap(actor)
    assert str(refused.value) == "POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"
    # Yêu cầu không bị bỏ: nó vào hàng chờ người chỉ huy (F18 T044), dòng POLICY_QUEUE:CHO ngay sau lần hỏi người.
    asked, queued = list(center.ledger)[-2:]
    assert asked.action == "POLICY:HOI_NGUOI"
    assert asked.payload["requested"] == "XUAT_BAO_CAO"
    assert asked.payload["by"] == "human:nguoi-thu"
    assert asked.at == clock.t
    assert queued.action == "POLICY_QUEUE:CHO"
    assert queued.payload["action_id"] == refused.value.pending_action_id
    assert not [e for e in center.ledger if e.action == "REPORT:XUAT_CAP"]


def test_cap_export_by_the_commander_is_logged_with_what_was_released(center, clock, commander):
    a = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(minutes=5)
    xml = signed_cap(center, commander)  # F17 T014: ra ngoài chỉ từ bản chỉ huy đã duyệt
    assert "<status>Exercise</status>" in xml
    last = list(center.ledger)[-1]
    assert last.action == "REPORT:XUAT_CAP"
    assert (last.actor_kind, last.actor_id, last.at) == (ActorKind.HUMAN, "chi-huy-a", clock.t)
    assert last.payload["role"] == "chi_huy"
    assert last.payload["policy"] == ["POL-006"]
    assert last.payload["incident_ids"] == [a.incident_id]
    assert last.payload["sha256"] == hashlib.sha256(xml.encode()).hexdigest()  # đúng bản đã phát hành
    assert last.payload["identifier"] in xml
    assert center.ledger.verify()

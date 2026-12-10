"""Hành động có hậu quả đi qua lá chắn chính sách, có danh tính người làm và được ghi nhật ký đúng giờ."""

import pytest

from cuunan.domain.enums import Channel
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision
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

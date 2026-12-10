"""F18 T030 (AC-F18-15): hành động được cho phép mang dấu vết của cổng trên chính bản ghi của nó.

Bản ghi ``OUTBOX``, ``PLAN:DA_DUYET`` và ``PRIORITY_OVERRIDE`` mang ``policy_version`` và mã các luật đã áp dụng.
Kết quả ``CHO_PHEP`` không sinh thêm bản ghi riêng. Tệp riêng thay vì ``test_center_flow.py`` vì #56 và #65 đang sửa tệp
đó.
"""

from __future__ import annotations

from cuunan.domain.enums import Channel, Priority, SenderKind
from cuunan.policy import POLICY_VERSION
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A


def test_allowed_actions_carry_policy_trace(center, commander, team_lead):
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    team_id = center.incident(a.incident_id).assigned_team_id
    center.team_update(team_id, a.incident_id, "nhan", team_lead)

    traced = {"OUTBOX": ["POL-002"], "PLAN:DA_DUYET": ["POL-004"]}
    seen = set()
    for entry in center.ledger:
        if entry.action in traced:
            seen.add(entry.action)
            assert entry.payload["policy_version"] == POLICY_VERSION, entry.action
            assert set(traced[entry.action]) <= set(entry.payload["policy"]), (entry.action, entry.payload)
    assert seen == set(traced)
    assert not [
        e for e in center.ledger if e.action == "POLICY:CHO_PHEP"
    ]  # không có bản ghi riêng cho "cho phép"


def test_override_trace_has_version(center, operator):
    """Hạ P1 do người: bản ghi PRIORITY_OVERRIDE mang POL-001 và phiên bản bộ luật."""
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert center.incident(a.incident_id).triage.category == Priority.P1
    center.set_priority(a.incident_id, Priority.P2, "gọi lại: nước rút, cả nhà vẫn ổn trên gác", operator)
    (override,) = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert override.payload["policy"] == ["POL-001"]
    assert override.payload["policy_version"] == POLICY_VERSION

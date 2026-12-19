"""Quét nhật ký theo loại tác nhân (F26 T005, AC-F26-03, AC-F26-06, AC-F26-07, FR-004, FR-005).

Hai mặt của cùng một bất biến (AG4): thao tác do NGƯỜI làm phải mang mã người và loại ``human``, không bao giờ
``system``; bước máy tự làm phải mang ``system`` hoặc ``model``, không giả làm người. Bản ghi của lá chắn chính sách
(``POLICY:*``) là bước tự động của máy, người bị chặn nằm ở ``payload["by"]``.

Chỗ nhật ký ghi "người yêu cầu" trong payload thay vì ở tác nhân (``PLAN:DE_XUAT``: bước tính phương án là của bộ giải,
người chỉ bấm yêu cầu) được khóa riêng ở ``test_proposal_is_a_system_step_with_the_human_requester_in_payload``.
"""

from __future__ import annotations

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import ActorKind, CallbackResult, Channel, Priority, Role
from cuunan.domain.state_machine import Actor
from cuunan.policy import PolicyViolationError
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.service import CommandCenter, ReviewDecision
from cuunan.service.center import PlanDecision
from tests.test_center_flow import MSG_A, RELATIVE_P2, RESHARE

S1 = "S1-dong-dak-lak-2025-11"


def _new(center, before: int):
    return list(center.ledger)[before:]


def _mark(center) -> int:
    return len(list(center.ledger))


def test_human_actions_never_logged_as_system(center, commander, operator, team_lead):
    """Mỗi thao tác của người, làm một lần: bản ghi do thao tác đó sinh ra mang ``human`` và đúng mã người."""
    a = center.ingest(MSG_A, Channel.ZALO)
    b = center.ingest(RELATIVE_P2, Channel.ZALO)
    r = center.ingest(RESHARE, Channel.ZALO)

    mark = _mark(center)
    center.set_priority(b.incident_id, Priority.P3, "gọi lại: nước đã rút", operator)
    set_priority = _new(center, mark)

    mark = _mark(center)
    center.record_callback(a.incident_id, CallbackResult.XAC_NHAN, "còn kẹt trên mái", operator)
    callback = [e for e in _new(center, mark) if e.action == "CALLBACK"]

    mark = _mark(center)
    center.set_location(a.incident_id, 12.889, 109.257, operator)
    location = [e for e in _new(center, mark) if e.action == "SET_LOCATION"]

    mark = _mark(center)
    center.review(
        r.incident_id,
        ReviewDecision(action="doi_muc", priority=Priority.P2, reason="đã gọi xác minh"),
        operator,
    )
    review = _new(center, mark)

    plan = center.propose_dispatch(operator)
    plan_id = plan["plan_id"]
    approved = [x["incident_id"] for x in plan["assignments"]][:1]
    assert approved, "cần ít nhất một lệnh giao để thử duyệt"
    mark = _mark(center)
    center.decide_plan(plan_id, PlanDecision(approve=approved), commander)
    decided = _new(center, mark)

    inc = center.incident(approved[0])
    mark = _mark(center)
    center.team_update(inc.assigned_team_id, inc.incident_id, "nhan", team_lead)
    team = [e for e in _new(center, mark) if e.action.startswith("STATE:")]

    expected = {
        "set_priority": (set_priority, {"PRIORITY_OVERRIDE"}, operator),
        "callback": (callback, {"CALLBACK"}, operator),
        "location": (location, {"SET_LOCATION"}, operator),
        "review": (review, {"PRIORITY_OVERRIDE", "STATE:REVIEW->TRIAGED"}, operator),
        "decide_plan": (
            [e for e in decided if e.action == "STATE:PROPOSED->ASSIGNED"],
            {"STATE:PROPOSED->ASSIGNED"},
            commander,
        ),
        "team_update": (team, {"STATE:ASSIGNED->EN_ROUTE"}, team_lead),
    }
    for name, (entries, actions, who) in expected.items():
        assert entries, f"{name}: không có bản ghi nào"
        human_entries = [e for e in entries if e.action in actions]
        assert {e.action for e in human_entries} == actions, (name, [e.action for e in entries])
        for e in human_entries:
            assert e.actor_kind == ActorKind.HUMAN, (name, e.action, e.actor_kind)
            assert e.actor_id == who.actor_id, (name, e.action, e.actor_id)
        # Bản ghi phụ do thao tác đó sinh ra (xếp lại mức, thông báo) là bước tự động: không được mang mã người,
        # và không có bản ghi nào mang mã người mà lại có loại ``system``.
        for e in entries:
            if e.actor_id == who.actor_id:
                assert e.actor_kind == ActorKind.HUMAN, (name, e.action, e.actor_kind)
    assert center.ledger.verify()


def test_proposal_is_a_system_step_with_the_human_requester_in_payload(center, operator):
    """``PLAN:DE_XUAT``: bộ giải là bên tính, người chỉ bấm yêu cầu. Tác nhân là ``system``, người yêu cầu ở payload."""
    center.ingest(MSG_A, Channel.ZALO)
    mark = _mark(center)
    plan = center.propose_dispatch(operator)
    proposed = [e for e in _new(center, mark) if e.action == "PLAN:DE_XUAT"]
    assert len(proposed) == 1
    assert proposed[0].actor_kind == ActorKind.SYSTEM
    assert proposed[0].payload["plan_id"] == plan["plan_id"]
    assert proposed[0].payload["requested_by"] == f"human:{operator.actor_id}:{operator.role.value}"


def test_automatic_steps_not_human(center, commander, operator, team_lead):
    """Bước máy tự làm (nhận tin, trích xuất, gộp, xếp mức, thông báo, cổng chính sách) không mang loại ``human``
    và không có vai trong mã tác nhân; lần chặn của lá chắn giữ người bị chặn ở payload."""
    center.ingest(MSG_A, Channel.ZALO)
    r = center.ingest(RESHARE, Channel.ZALO)
    automatic = {
        "MSG:RECEIVED",
        "EXTRACT",
        "TRIAGE",
        "OUTBOX",
    }  # MERGE chỉ có khi hai tin trùng: ca S1 dưới quét nó
    seen = {e.action for e in center.ledger if e.actor_kind != ActorKind.HUMAN}
    assert automatic <= seen, automatic - seen
    for e in center.ledger:
        if e.action in automatic | {"MERGE"} or e.action.startswith(("STATE:", "POLICY:", "ALERT:")):
            assert e.actor_kind in (ActorKind.SYSTEM, ActorKind.MODEL), (e.seq, e.action, e.actor_kind)
            assert e.actor_id not in {commander.actor_id, operator.actor_id, team_lead.actor_id}

    # Người không phải chỉ huy thử duyệt phương án: lá chắn (bước tự động) ghi lần chặn, người bị chặn ở payload.
    plan = center.propose_dispatch()
    mark = _mark(center)
    intruder = Actor(ActorKind.HUMAN, "nguoi-la-b", Role.TRUC_XA)
    with pytest.raises(PolicyViolationError):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), intruder)
    blocked = [e for e in _new(center, mark) if e.action == "POLICY:CHAN"]
    assert len(blocked) == 1
    assert blocked[0].actor_kind == ActorKind.SYSTEM
    assert blocked[0].payload["by"] == f"human:{intruder.actor_id}"


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_scan_no_human_action_as_system():
    """Quét trọn nhật ký phát lại S1 (không có người thao tác): mọi bản ghi là bước tự động, 0 bản ghi mang loại
    ``human`` (AC-F26-07 chiều ngược: không có người thì không có dấu người), chuỗi băm hợp lệ."""
    s = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    center = CommandCenter(s, use_configured_client=False)
    status = ReplayRunner(center).run_sync(load_scenario(s.data_dir, S1))
    assert not status.errors
    assert len(list(center.ledger)) > 100, "nhật ký S1 quá ngắn: phát lại có thể đã dừng sớm"
    kinds = {e.actor_kind for e in center.ledger}
    assert kinds <= {ActorKind.SYSTEM, ActorKind.MODEL}, kinds
    assert center.ledger.verify()

"""F02 T033: kiểm toán bất biến AG4, I1, I6 trên nhật ký (AC-F02-16, data-model.md mục 6).

Phép kiểm toán chỉ đọc nhật ký: nó không tin trạng thái trong bộ nhớ, nên chạy được trên tệp xuất của một buổi khác.
"""

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.ledger import DecisionLedger
from cuunan.ledger.audit import audit
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.replay.evaluate import evaluate
from cuunan.service import CommandCenter, PlanDecision

SYSTEM, HUMAN = ActorKind.SYSTEM, ActorKind.HUMAN


def _triage(ledger: DecisionLedger, incident_id: str, category: str) -> None:
    ledger.append(
        actor_kind=SYSTEM,
        actor_id="triage",
        action="TRIAGE",
        incident_id=incident_id,
        payload={"category": category, "decided_by": "system"},
    )


def test_audit_flags_system_p1_downgrade():
    """AC-F02-16: hệ thống đưa P1 xuống P2 không có bản ghi đổi mức của người, và một lần giao đội thiếu approver_id."""
    ledger = DecisionLedger()
    _triage(ledger, "inc_1", "P1")
    _triage(ledger, "inc_2", "P2")
    _triage(ledger, "inc_1", "P2")  # seq 2: hệ thống tự hạ P1
    ledger.append(  # seq 3: chuyển sang ASSIGNED không có người duyệt
        actor_kind=SYSTEM, actor_id="dieu-do", action="STATE:PROPOSED->ASSIGNED", incident_id="inc_2"
    )
    violations = audit(list(ledger))
    assert [(v["code"], v["seq"], v["incident_id"]) for v in violations] == [
        ("AG4", 2, "inc_1"),
        ("I1", 3, "inc_2"),
    ]
    assert (
        violations[0]["message_vi"]
        == "Mức P1 bị hạ xuống P2 bởi hệ thống, không có bản ghi đổi mức của người"
    )
    assert "approver_id" in violations[1]["message_vi"]


def test_human_override_is_not_a_violation():
    ledger = DecisionLedger()
    _triage(ledger, "inc_1", "P1")
    ledger.append(
        actor_kind=HUMAN,
        actor_id="chi-huy-a",
        action="PRIORITY_OVERRIDE",
        incident_id="inc_1",
        payload={"from": "P1", "to": "P2", "reason": "đã tự sơ tán", "role": "chi_huy"},
        approver_id="chi-huy-a",
        inputs_hash="a" * 64,
    )
    _triage(ledger, "inc_1", "P2")  # xếp lại sau khi người đã hạ: không phải hệ thống tự hạ
    ledger.append(
        actor_kind=HUMAN,
        actor_id="chi-huy-a",
        action="STATE:PROPOSED->ASSIGNED",
        incident_id="inc_1",
        approver_id="chi-huy-a",
    )
    assert audit(list(ledger)) == []


def test_audit_flags_a_rejection_not_made_by_a_person():
    """I6: mọi lần bác bỏ do người thực hiện."""
    ledger = DecisionLedger()
    ledger.append(actor_kind=SYSTEM, actor_id="tu-dong", action="STATE:REVIEW->REJECTED", incident_id="inc_9")
    ledger.append(
        actor_kind=HUMAN,
        actor_id="truc-b",
        action="STATE:REVIEW->REJECTED",
        incident_id="inc_8",
        approver_id="truc-b",
    )
    [violation] = audit(list(ledger))
    assert (violation["code"], violation["seq"], violation["incident_id"]) == ("I6", 0, "inc_9")


@pytest.mark.parametrize("category", ["P3", "CHO_NGUOI_DUYET"])
def test_any_system_move_off_p1_is_flagged(category):
    ledger = DecisionLedger()
    _triage(ledger, "inc_1", "P1")
    _triage(ledger, "inc_1", category)
    [violation] = audit(list(ledger))
    assert (violation["code"], violation["seq"]) == ("AG4", 1)


S1 = "S1-dong-dak-lak-2025-11"


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_replay_has_no_invariant_violation():
    """AC-F02-16 vế hai, mục tiêu 0 vi phạm [Mục tiêu]: phát hết S1, chỉ huy duyệt phương án; số vi phạm vào báo cáo."""
    settings = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, S1)
    ReplayRunner(center).run_sync(scenario)
    plan = center.propose_dispatch()
    approve = [a["incident_id"] for a in plan["assignments"]]
    center.decide_plan(
        plan["plan_id"], PlanDecision(approve=approve), Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
    )
    assert any(e.action.endswith("->ASSIGNED") for e in center.ledger)  # có lần giao đội để I1 xét
    assert audit(list(center.ledger)) == []
    assert evaluate(center, scenario)["ledger_violations"] == 0

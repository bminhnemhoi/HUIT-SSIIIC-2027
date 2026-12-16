"""POL-024: bật lại tự động hóa chỉ do người chỉ huy, kèm lý do."""

import pytest

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules import pol_024_automation_resume as rule


def _act(kind=ActorKind.HUMAN, role=Role.CHI_HUY, reason="đã rà soát", action="BAT_LAI_TU_DONG_HOA"):
    return ProposedAction(
        action=action, actor_kind=kind, actor_id="x", actor_role=role, payload={"reason": reason}
    )


def test_commander_with_reason_allowed():
    assert rule.evaluate(_act()).verdict == Verdict.CHO_PHEP


@pytest.mark.parametrize("role", [Role.TRUC_XA, Role.DOI_TRUONG, Role.QUAN_TRI, None])
def test_other_roles_blocked(role):
    assert rule.evaluate(_act(role=role)).verdict == Verdict.CHAN


@pytest.mark.parametrize("kind", [ActorKind.SYSTEM, ActorKind.MODEL])
def test_machine_blocked(kind):
    assert rule.evaluate(_act(kind=kind)).verdict == Verdict.CHAN


@pytest.mark.parametrize("reason", ["", "   ", "​​", None])
def test_blank_reason_blocked(reason):
    assert rule.evaluate(_act(reason=reason)).verdict == Verdict.CHAN


def test_other_actions_not_applicable():
    other = ProposedAction(
        action="DOI_MUC_UU_TIEN",
        actor_kind=ActorKind.HUMAN,
        actor_id="x",
        incident_id="inc-1",
        payload={"from": "P2", "to": "P3", "reason": "đã gọi lại"},
    )
    assert rule.evaluate(other) is None

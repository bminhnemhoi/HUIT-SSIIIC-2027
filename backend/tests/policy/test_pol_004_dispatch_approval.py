from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_004_dispatch_approval import evaluate


def _a(kind=ActorKind.HUMAN, role=Role.CHI_HUY, status="DA_DUYET", approver="chi-huy"):
    return ProposedAction(
        action="GIAO_NHIEM_VU",
        actor_kind=kind,
        actor_id="u",
        actor_role=role,
        incident_id="inc-1",
        payload={"plan_status": status, "approver_id": approver},
    )


def test_system_cannot_assign():
    assert evaluate(_a(kind=ActorKind.SYSTEM, role=None)).verdict == Verdict.CHAN


def test_operator_role_cannot_assign():
    assert evaluate(_a(role=Role.TRUC_XA)).verdict == Verdict.CHAN


def test_commander_with_approved_plan_allowed():
    assert evaluate(_a()).verdict == Verdict.CHO_PHEP


def test_edge_unapproved_plan_blocked():
    assert evaluate(_a(status="DE_XUAT")).verdict == Verdict.CHAN
    assert evaluate(_a(approver="")).verdict == Verdict.CHAN

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_001_p1_downgrade import evaluate


def _a(kind=ActorKind.HUMAN, role=Role.TRUC_XA, frm="P1", to="P2", reason="đã gọi lại, chỉ cần nhu yếu phẩm"):
    return ProposedAction(
        action="DOI_MUC_UU_TIEN",
        actor_kind=kind,
        actor_id="u",
        actor_role=role,
        payload={"from": frm, "to": to, "reason": reason},
    )


def test_system_cannot_downgrade_p1():
    assert evaluate(_a(kind=ActorKind.SYSTEM, role=None)).verdict == Verdict.CHAN
    assert evaluate(_a(kind=ActorKind.MODEL, role=None)).verdict == Verdict.CHAN


def test_human_with_reason_may_downgrade():
    assert evaluate(_a()).verdict == Verdict.CHO_PHEP


def test_edge_human_without_reason_blocked():
    assert evaluate(_a(reason="  ")).verdict == Verdict.CHAN


def test_not_applicable_to_upgrades_or_other_levels():
    assert evaluate(_a(frm="P2", to="P1", kind=ActorKind.SYSTEM, role=None)) is None
    assert evaluate(_a(frm="P1", to="P1")) is None

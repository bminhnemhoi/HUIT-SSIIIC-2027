from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_006_report_release import evaluate


def _a(audience, kind=ActorKind.SYSTEM, role=None):
    return ProposedAction(
        action="XUAT_BAO_CAO", actor_kind=kind, actor_id="u", actor_role=role, payload={"audience": audience}
    )


def test_internal_draft_allowed():
    assert evaluate(_a("noi_bo")).verdict == Verdict.CHO_PHEP


def test_external_needs_commander():
    assert evaluate(_a("cap_tren")).verdict == Verdict.HOI_NGUOI
    assert evaluate(_a("cap_tren", ActorKind.HUMAN, Role.CHI_HUY)).verdict == Verdict.CHO_PHEP


def test_edge_operator_cannot_release_externally():
    assert evaluate(_a("cap_tren", ActorKind.HUMAN, Role.TRUC_XA)).verdict == Verdict.HOI_NGUOI

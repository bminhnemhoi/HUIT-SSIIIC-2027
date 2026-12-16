import pytest

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy import PolicyEngine
from cuunan.policy.rules.pol_011_demo_reset import evaluate


def _a(kind=ActorKind.HUMAN, role=Role.CHI_HUY, data_status="Exercise"):
    payload = {"incidents": 59} if data_status is None else {"incidents": 59, "data_status": data_status}
    return ProposedAction(
        action="LAM_MOI_DU_LIEU_DEMO", actor_kind=kind, actor_id="u", actor_role=role, payload=payload
    )


@pytest.mark.parametrize("role", [Role.CHI_HUY, Role.QUAN_TRI])
def test_commander_or_admin_may_reset_an_exercise(role):
    assert evaluate(_a(role=role)).verdict == Verdict.CHO_PHEP
    assert evaluate(_a(role=role, data_status="Test")).verdict == Verdict.CHO_PHEP


@pytest.mark.parametrize("role", [Role.TRUC_XA, Role.DOI_TRUONG, None])
def test_other_roles_need_a_commander_or_admin(role):
    v = evaluate(_a(role=role))
    assert v.verdict == Verdict.HOI_NGUOI
    assert v.reason_vi == "Làm mới dữ liệu demo cần người chỉ huy hoặc quản trị"


@pytest.mark.parametrize("kind", [ActorKind.SYSTEM, ActorKind.MODEL])
def test_machines_never_reset(kind):
    assert evaluate(_a(kind=kind, role=None)).verdict == Verdict.CHAN


def test_real_operation_is_never_wiped_even_by_the_commander():
    v = evaluate(_a(data_status="Actual"))
    assert v.verdict == Verdict.CHAN
    assert v.reason_vi == "Đang vận hành với dữ liệu thật: không được xóa dữ liệu"


def test_edge_unknown_data_status_counts_as_real():
    """Thiếu bằng chứng là diễn tập thì coi như vận hành thật (đóng khi không rõ)."""
    assert evaluate(_a(data_status=None)).verdict == Verdict.CHAN
    assert evaluate(_a(data_status="exercise")).verdict == Verdict.CHAN


def test_other_actions_are_not_concerned():
    other = ProposedAction(
        action="XUAT_BAO_CAO", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"audience": "noi_bo"}
    )
    assert evaluate(other) is None


def test_engine_registers_the_rule():
    decision = PolicyEngine().check(_a(role=Role.TRUC_XA))
    assert decision.verdict == Verdict.HOI_NGUOI
    assert decision.reasons_vi == ["POL-011: Làm mới dữ liệu demo cần người chỉ huy hoặc quản trị"]

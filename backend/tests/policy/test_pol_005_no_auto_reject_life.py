from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_005_no_auto_reject_life import evaluate


def _a(kind, hits=()):
    return ProposedAction(
        action="DAT_TRANG_THAI",
        actor_kind=kind,
        actor_id="u",
        actor_role=Role.TRUC_XA if kind == ActorKind.HUMAN else None,
        payload={"to": "REJECTED", "rule_hits": list(hits)},
    )


def test_system_cannot_reject_life_case():
    v = evaluate(_a(ActorKind.SYSTEM, ["R_TINH_MANG_CAP_CUU_Y_TE"]))
    assert v.verdict == Verdict.CHAN
    assert "tính mạng" in v.reason_vi


def test_human_may_reject():
    assert evaluate(_a(ActorKind.HUMAN, ["R_TINH_MANG_CAP_CUU_Y_TE"])).verdict == Verdict.CHO_PHEP


def test_edge_model_cannot_reject_even_without_life_rule():
    assert evaluate(_a(ActorKind.MODEL)).verdict == Verdict.CHAN

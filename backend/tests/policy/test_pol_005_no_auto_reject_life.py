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


# F18 T012 (AC-F18-07): chỉ cán bộ trực và người chỉ huy được bác bỏ, ở mọi mức, kể cả ca có luật tính mạng.
def _human(role, hits=()):
    return ProposedAction(
        action="DAT_TRANG_THAI",
        actor_kind=ActorKind.HUMAN,
        actor_id="u",
        actor_role=role,
        payload={"to": "REJECTED", "rule_hits": list(hits)},
    )


def test_only_operator_or_commander_may_reject():
    from cuunan.ledger import DecisionLedger
    from cuunan.policy import PolicyEngine

    allowed = {Role.TRUC_XA, Role.CHI_HUY}
    for hits in ((), ["R_TINH_MANG_CAP_CUU_Y_TE"]):
        for role in allowed:
            assert evaluate(_human(role, hits)).verdict == Verdict.CHO_PHEP
        outside = [r for r in Role if r not in allowed]
        assert {Role.DOI_TRUONG, Role.QUAN_TRI} <= set(outside)
        for role in [*outside, None]:
            v = evaluate(_human(role, hits))
            assert v.verdict == Verdict.CHAN, role
            assert v.rule_id == "POL-005"
            assert "cán bộ trực" in v.reason_vi
            assert "người chỉ huy" in v.reason_vi
            ledger = DecisionLedger()
            assert PolicyEngine(ledger).check(_human(role, hits)).verdict == Verdict.CHAN
            assert [e.action for e in ledger] == ["POLICY:CHAN"]
    for kind in (ActorKind.SYSTEM, ActorKind.MODEL):
        model_claims_role = ProposedAction(
            action="DAT_TRANG_THAI",
            actor_kind=kind,
            actor_id="m",
            actor_role=Role.CHI_HUY,
            payload={"to": "REJECTED", "rule_hits": []},
        )
        assert evaluate(model_claims_role).verdict == Verdict.CHAN

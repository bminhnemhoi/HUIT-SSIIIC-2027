import pytest

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_005_no_auto_reject_life import evaluate

REASON = "tin cũ, đã gọi xác minh"


def _a(kind, hits=(), reason=REASON):
    return ProposedAction(
        action="DAT_TRANG_THAI",
        actor_kind=kind,
        actor_id="u",
        actor_role=Role.TRUC_XA if kind == ActorKind.HUMAN else None,
        incident_id="inc-1",
        payload={"to": "REJECTED", "rule_hits": list(hits), "reason": reason},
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
def _human(role, hits=(), reason=REASON):
    return ProposedAction(
        action="DAT_TRANG_THAI",
        actor_kind=ActorKind.HUMAN,
        actor_id="u",
        actor_role=role,
        incident_id="inc-1",
        payload={"to": "REJECTED", "rule_hits": list(hits), "reason": reason},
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
            incident_id="inc-1",
            payload={"to": "REJECTED", "rule_hits": []},
        )
        assert evaluate(model_claims_role).verdict == Verdict.CHAN


# AC-F18-07: hai vai được phép chỉ được bác bỏ khi "có lý do không rỗng". Lý do rỗng, toàn khoảng trắng hay toàn ký tự
# vô hình (hàm che của nhật ký bỏ đi) là không có lý do: CHAN, kể cả ca không có luật tính mạng.
@pytest.mark.parametrize(
    "reason", ["", "   ", "​​​", " ⁠﻿ ", None], ids=["rong", "khoang-trang", "zwsp", "wj-bom", "thieu"]
)
def test_reject_needs_a_reason(reason):
    for hits in ((), ["R_TINH_MANG_MAC_KET_NUOC_LEN"]):
        for role in (Role.TRUC_XA, Role.CHI_HUY):
            v = evaluate(_human(role, hits, reason=reason))
            assert v.verdict == Verdict.CHAN, (role, hits)
            assert v.rule_id == "POL-005"
            assert v.reason_vi == "Bác bỏ sự vụ phải ghi lý do"
    # Sai vai thì thông báo vẫn nêu hai vai được phép, không phải lỗi thiếu lý do.
    assert evaluate(_human(Role.DOI_TRUONG, reason=reason)).reason_vi.startswith("Chỉ cán bộ trực")

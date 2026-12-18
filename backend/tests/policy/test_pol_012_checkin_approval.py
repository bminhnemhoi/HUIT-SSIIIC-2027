"""F32 T005: POL-012 — tin điểm danh chỉ đi khi người chỉ huy đã duyệt đợt (research.md R-01)."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_012_checkin_approval import RULE_ID, evaluate


def _a(**payload) -> ProposedAction:
    base = {
        "kind": "diem_danh",
        "round_id": "DDABCDEF",
        "template_id": "DIEM_DANH",
        "approver_id": "chi-huy-a",
        "approver_role": "chi_huy",
        "round_state": "da_duyet",
    }
    return ProposedAction(
        action="GUI_TIN_DAN", actor_kind=ActorKind.SYSTEM, actor_id="diem-danh", payload={**base, **payload}
    )


def test_checkin_needs_commander():
    assert RULE_ID == "POL-012"
    ok = evaluate(_a())
    assert ok is not None
    assert ok.verdict == Verdict.CHO_PHEP
    for role in ("truc_xa", "doi_truong", None):
        v = evaluate(_a(approver_role=role))
        assert v is not None
        assert v.verdict == Verdict.CHAN
        assert v.reason_vi == "Tin điểm danh chỉ gửi khi người chỉ huy đã duyệt đợt"
    v = evaluate(_a(approver_id=None))
    assert v is not None
    assert v.verdict == Verdict.CHAN


@pytest.mark.parametrize("state", ["nhap", "dang_cho", "da_dong", "da_huy", None])
def test_round_must_be_approved(state):
    v = evaluate(_a(round_state=state))
    assert v is not None
    assert v.verdict == Verdict.CHAN
    assert v.reason_vi == "Đợt điểm danh không ở trạng thái đã duyệt"


def test_other_messages_untouched():
    plain = ProposedAction(
        action="GUI_TIN_DAN",
        actor_kind=ActorKind.SYSTEM,
        actor_id="truyen-thong",
        incident_id="inc-1",
        payload={"template_id": "TIEP_NHAN"},
    )
    assert evaluate(plain) is None
    other = ProposedAction(
        action="LAM_MOI_DU_LIEU_DEMO", actor_kind=ActorKind.SYSTEM, actor_id="x", payload={"incidents": 1}
    )
    assert evaluate(other) is None

"""POL-010 (F18 T028, AC-F18-12): chỉ đưa vào phương án điều động sự vụ đã qua bước kiểm chứng.

Sự vụ chưa có điểm tin cậy và sổ bằng chứng thì cổng chặn ở bước đề xuất, sự vụ vẫn ở hàng đợi. Sự vụ đã qua kiểm chứng
với kết quả "chưa xác minh" (đi qua ``UNCONFIRMED``, chưa ``CONFIRMED``) vẫn được đề nghị bình thường.
"""

from __future__ import annotations

from cuunan.domain.enums import ActorKind, Channel, IncidentState, Role, SenderKind, Verdict
from cuunan.domain.models import ProposedAction
from tests.test_center_flow import MSG_A


def _propose(**payload) -> ProposedAction:
    return ProposedAction(
        action="GIAO_NHIEM_VU",
        actor_kind=ActorKind.SYSTEM,
        actor_id="solver",
        incident_id="inc-1",
        payload=payload,
    )


def test_rule_cases():
    from cuunan.policy.rules.pol_010_route_only_verified import RULE_ID, evaluate

    allowed = evaluate(_propose(stage="de_xuat", verified=True))
    assert allowed is not None
    assert (allowed.rule_id, allowed.verdict) == (RULE_ID, Verdict.CHO_PHEP) == ("POL-010", Verdict.CHO_PHEP)
    for payload in (
        {"stage": "de_xuat", "verified": False},
        {"stage": "de_xuat"},
        {"stage": "de_xuat", "verified": 1},
    ):
        assert evaluate(_propose(**payload)).verdict == Verdict.CHAN  # type: ignore[union-attr]
    # bước giao (sau khi chỉ huy duyệt) thuộc POL-004, không thuộc POL-010
    approved = ProposedAction(
        action="GIAO_NHIEM_VU",
        actor_kind=ActorKind.HUMAN,
        actor_id="chi-huy",
        actor_role=Role.CHI_HUY,
        incident_id="inc-1",
        payload={"plan_status": "DA_DUYET", "approver_id": "chi-huy"},
    )
    assert evaluate(approved) is None


def test_pol_004_skips_the_proposal_stage():
    from cuunan.policy.rules.pol_004_dispatch_approval import evaluate

    assert evaluate(_propose(stage="de_xuat", verified=True)) is None


def test_unverified_incident_not_routed(center):
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    verified = center.incident(a.incident_id)
    assert verified.state == IncidentState.TRIAGED
    # Sự vụ nạp lại từ kho mà chưa qua bước kiểm chứng: có mức (bản sao P1) nhưng không có sổ bằng chứng.
    raw = verified.model_copy(
        update={"incident_id": "inc-chua-kiem-chung", "evidence": [], "credibility": 0.0}
    )
    center.store.incidents[raw.incident_id] = raw

    plan = center.propose_dispatch()
    proposed = {x["incident_id"] for x in plan["assignments"]}
    assert a.incident_id in proposed  # đã qua kiểm chứng, kết quả "chưa xác minh": vẫn được đề nghị
    assert raw.incident_id not in proposed
    assert center.incident(raw.incident_id).state == IncidentState.TRIAGED  # vẫn ở hàng đợi
    blocked = [e for e in center.ledger if e.action == "POLICY:CHAN" and e.incident_id == raw.incident_id]
    assert len(blocked) == 1
    assert [r["rule_id"] for r in blocked[0].payload["rules"]] == ["POL-010"]
    assert blocked[0].payload["requested"] == "GIAO_NHIEM_VU"

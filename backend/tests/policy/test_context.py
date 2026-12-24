"""F18 T029 (AC-F18-14, FR-016): ngữ cảnh do bên gọi tự khai không bao giờ thắng dữ liệu trong kho.

Cổng của ``CommandCenter`` nạp các khóa ở data-model.md mục 1.1 (cột "Nạp từ kho") từ kho rồi mới chạy luật. Mỗi ca dưới
đây là một lời gọi nói dối về trạng thái kho; cổng phải dùng giá trị thật và chặn, và bản ghi chặn nêu khóa đã bị ghi đè.
"""

from __future__ import annotations

import pytest

from cuunan.comms.templates import FOOTER
from cuunan.domain.enums import ActorKind, Channel, Role, SenderKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A


def _act(
    action: str, incident_id: str | None, who: tuple[ActorKind, str, Role | None], **payload
) -> ProposedAction:
    kind, actor_id, role = who
    return ProposedAction(
        action=action,
        actor_kind=kind,
        actor_id=actor_id,
        actor_role=role,
        incident_id=incident_id,
        payload=payload,
    )


def _blocked_by(center, action: ProposedAction) -> tuple[list[str], list[str]]:
    decision = center.policy.check(action)
    assert decision.verdict == Verdict.CHAN, decision
    entry = [e for e in center.ledger if e.action == "POLICY:CHAN"][-1]
    return [r["rule_id"] for r in entry.payload["rules"]], entry.payload.get("overridden", [])


@pytest.fixture
def triaged(center):
    """Một sự vụ P1 vừa xếp mức: chưa gọi lại, chưa có phương án."""
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    inc = center.incident(a.incident_id)
    assert not inc.has_successful_callback
    return inc


def test_store_context_beats_caller_claim(center, triaged, commander, operator):
    iid = triaged.incident_id
    op = (ActorKind.HUMAN, operator.actor_id, operator.role)
    cmd = (ActorKind.HUMAN, commander.actor_id, commander.role)

    # 1. Tự khai "đã gọi lại thành công" khi sổ bằng chứng không có lần gọi lại nào.
    rules, overridden = _blocked_by(
        center, _act("DAT_TRANG_THAI", iid, op, to="CONFIRMED", has_successful_callback=True)
    )
    assert rules == ["POL-008"]
    assert overridden == ["has_successful_callback"]

    # 2. Tự khai "kế hoạch đã duyệt" cho một phương án không có trong kho.
    claim = _act(
        "GIAO_NHIEM_VU", iid, cmd, plan_status="DA_DUYET", approver_id=commander.actor_id, plan_id="plan-x"
    )
    rules, overridden = _blocked_by(center, claim)
    assert rules == ["POL-004"]
    assert overridden == ["plan_status"]

    # 3. Tự khai đội đã lên đường để được hứa giờ đến.
    claim = _act("GUI_TIN_DAN", iid, (ActorKind.SYSTEM, "truyen-thong", None), template_id="DOI_DANG_DEN",
                 body_vi=f"x {FOOTER}", slots=["ticket", "eta"], incident_state="EN_ROUTE")  # fmt: skip
    assert _blocked_by(center, claim) == (["POL-009"], ["incident_state"])

    # 4. Hệ thống tự khai mức cũ là P2 để hạ một sự vụ P1 mà không cần người.
    claim = _act("DOI_MUC_UU_TIEN", iid, (ActorKind.SYSTEM, "triage", None), **{"from": "P2", "to": "P3"})
    assert _blocked_by(center, claim) == (["POL-001"], ["from"])


def test_assignment_claim_checked_against_the_pending_plan(center, triaged, commander, operator):
    """Phương án có thật và đang chờ, nhưng sự vụ không nằm trong đó, hoặc người duyệt không phải người đang thao tác."""
    plan = center.propose_dispatch()
    assert [x["incident_id"] for x in plan["assignments"]] == [triaged.incident_id]
    b = center.ingest("Nhà bà Tư ở thôn 2 cần nước uống, không ai bị thương.", Channel.SMS)
    cmd = (ActorKind.HUMAN, commander.actor_id, commander.role)
    payload = {"plan_status": "DA_DUYET", "approver_id": commander.actor_id, "plan_id": plan["plan_id"]}
    assert _blocked_by(center, _act("GIAO_NHIEM_VU", b.incident_id, cmd, **payload))[0] == ["POL-004"]
    other = {**payload, "approver_id": "chi-huy-khac"}
    assert _blocked_by(center, _act("GIAO_NHIEM_VU", triaged.incident_id, cmd, **other))[0] == ["POL-004"]
    # Đủ ba điều kiện thì cổng cho qua, và duyệt thật vẫn giao được đội.
    assert center.policy.check(_act("GIAO_NHIEM_VU", triaged.incident_id, cmd, **payload)).allowed
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[triaged.incident_id]), commander)
    assert center.incident(triaged.incident_id).assigned_team_id


def test_context_loader_failure_blocks():
    """Bộ nạp lỗi thì cổng chặn (FR-014, đóng khi lỗi), kể cả khi mọi luật khác cho qua."""
    from cuunan.ledger import DecisionLedger
    from cuunan.policy import PolicyEngine

    def broken(action: ProposedAction) -> ProposedAction:
        raise RuntimeError("kho không đọc được")

    ledger = DecisionLedger()
    action = _act("GOI_LLM_DAM_MAY", None, (ActorKind.SYSTEM, "trich-xuat", None), text="Nhà ngập tới mái")
    decision = PolicyEngine(ledger, context=broken).check(action)
    assert decision.verdict == Verdict.CHAN
    assert [v.rule_id for v in decision.verdicts if v.verdict == Verdict.CHAN] == ["POL-000"]
    assert [e.action for e in ledger] == ["POLICY:CHAN"]


def test_partner_card_and_its_approver_come_from_the_store(center, triaged, operator):
    """F36 POL-019: tự khai đã có người chỉ huy duyệt, hay tự khai nội dung thẻ, đều không qua được cổng."""
    from cuunan.interop.models import HandoffKind

    triaged.hazards = []  # MSG_A có người cần cấp cứu, việc đó gọi 115
    card = center.interop.propose(triaged.incident_id, HandoffKind.TROM_CUOP, operator)[0]
    who = (ActorKind.HUMAN, operator.actor_id, operator.role)
    claim = {
        "adapter_kind": "simulator",
        "doc_status": "Exercise",
        "approver_id": "chi-huy-a",
        "approver_role": "chi_huy",
        "body": card.body.model_dump(mode="json") | {"contact_phone": "0900000123"},
    }

    decision = center.policy.check(
        _act("GUI_DOI_TAC", triaged.incident_id, who, handoff_id=card.handoff_id, **claim)
    )
    assert decision.verdict == Verdict.HOI_NGUOI  # thẻ thật trong kho đúng trường, nhưng chưa ai duyệt
    assert decision.reason_codes == ["PARTNER_NEEDS_COMMANDER"]
    # Thẻ không có trong kho, hay là thẻ của sự vụ khác: đóng
    for incident_id, handoff_id in ((triaged.incident_id, "hf-khong-co"), ("inc-khac", card.handoff_id)):
        rules, _ = _blocked_by(center, _act("GUI_DOI_TAC", incident_id, who, handoff_id=handoff_id, **claim))
        assert rules == ["POL-019"]

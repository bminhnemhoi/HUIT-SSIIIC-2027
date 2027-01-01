"""Gọi lại "đã an toàn" đóng sự vụ ở trạng thái nào. Form gọi lại của bàn trực nói đúng điều này TRƯỚC khi ghi
(``web/src/lib/callback.ts:callbackOutcome``), nên hai bảng dưới đây là hợp đồng giữa hai bên.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import CallbackResult, Channel, SenderKind
from cuunan.domain.enums import IncidentState as S
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A

NO_PLACE = "cứu với nước lên nhanh quá có ông già 90 tuổi"  # tin mẫu C của kịch bản Chung kết


def test_a_safe_caller_closes_an_incident_that_never_had_a_place(center, clock, operator):
    """Nói chuyện được với người gặp nạn và họ đã an toàn thì không còn lý do hỏi vị trí: sự vụ đóng ngay, không đứng mãi
    trong nhóm P1. Người trực là tác nhân của mọi bước, mỗi bước một bản ghi (I7)."""
    r = center.ingest(NO_PLACE, Channel.WEB, sender_kind=SenderKind.NAN_NHAN, phone="0900000123")
    inc = center.incident(r.incident_id)
    assert inc.state == S.NEED_INFO
    clock.advance(minutes=5)

    center.record_callback(r.incident_id, CallbackResult.DA_AN_TOAN, "con đã đưa ông lên nhà bác", operator)

    assert inc.state == S.RESOLVED
    moves = [e for e in center.ledger.for_incident(r.incident_id) if e.action.startswith("STATE:")]
    assert moves[-1].action == "STATE:STALE->RESOLVED"
    assert {e.actor_id for e in moves if e.at == clock()} == {operator.actor_id}
    assert center.store.outbox[-1].template_id == "XAC_NHAN_AN_TOAN"
    assert r.incident_id not in {row["incident_id"] for row in center.callback_queue(operator)}
    assert center.ledger.verify()


def test_other_answers_leave_it_waiting_for_a_place(center, operator):
    r = center.ingest(NO_PLACE, Channel.WEB, sender_kind=SenderKind.NAN_NHAN)
    for result in (CallbackResult.XAC_NHAN, CallbackResult.CHUA_LIEN_LAC_DUOC, CallbackResult.SAI_THONG_TIN):
        center.record_callback(r.incident_id, result, "", operator)
        assert center.incident(r.incident_id).state == S.NEED_INFO


@pytest.mark.parametrize("state", [S.PROPOSED, S.ASSIGNED, S.EN_ROUTE])
def test_an_order_in_progress_is_not_closed_by_a_call(center, operator, commander, team_lead, state):
    """Đang có lệnh thì người chỉ huy hoặc đội mới gỡ được: gọi lại chỉ đổi nhãn, sự vụ giữ nguyên."""
    iid = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    plan = center.propose_dispatch()
    if state != S.PROPOSED:
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    if state == S.EN_ROUTE:
        center.team_update(center.incident(iid).assigned_team_id, iid, "nhan", team_lead)
    for result in (CallbackResult.DA_AN_TOAN, CallbackResult.SAI_THONG_TIN):
        center.record_callback(iid, result, "", operator)
        assert center.incident(iid).state == state
        assert iid not in center.pending_reviews()

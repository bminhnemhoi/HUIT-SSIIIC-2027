"""F16 GĐ0: tin báo người dân theo trạng thái và câu trả lời của người báo theo mã phiếu.

Kiểm thử T006–T008, T015–T017 của ``specs/016-citizen-feedback/tasks.md``. Mọi tin là tin TỔNG HỢP.
"""

import pytest

from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Priority, SenderKind
from cuunan.domain.models import CitizenMessage
from cuunan.service import NotFoundError, PlanDecision
from tests.test_center_flow import MSG_A, RELATIVE_P2

S = IncidentState


def _assigned(center, commander) -> tuple[str, str]:
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    inc = center.incident(r.incident_id)
    assert inc.state == S.ASSIGNED
    return r.incident_id, r.ticket_code


def _stale(center, clock) -> tuple[str, str]:
    r = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert r.priority == Priority.P2.value
    clock.advance(hours=7)
    center.tick()
    assert center.incident(r.incident_id).state == S.STALE
    return r.incident_id, r.ticket_code


# --- US1: tin theo trạng thái --------------------------------------------------------------------------------------


def test_en_route_message_sent(center, clock, commander, team_lead):
    """AC-F16-01 (khóa hành vi): đội bấm "Nhận" → đúng một tin DOI_DANG_DEN, ≤ 60 giây sau lần chuyển EN_ROUTE."""
    iid, ticket = _assigned(center, commander)
    clock.advance(minutes=3)
    center.team_update(center.incident(iid).assigned_team_id, iid, "nhan", team_lead)
    sent = [m for m in center.store.outbox if m.template_id == "DOI_DANG_DEN"]
    assert len(sent) == 1
    assert sent[0].ticket_code == ticket
    assert "Tin tự động" in sent[0].body_vi
    assert "112" in sent[0].body_vi
    log = center.ledger.for_incident(iid)
    [moved] = [e for e in log if e.action == "STATE:ASSIGNED->EN_ROUTE"]
    [out] = [e for e in log if e.action == "OUTBOX" and e.payload["template_id"] == "DOI_DANG_DEN"]
    assert 0 <= (out.at - moved.at).total_seconds() <= 60


def test_assigned_message_has_no_eta(center, commander):
    """AC-F16-05: tin "đã giao đội" không có số phút, không có chữ số nào ngoài mã phiếu, đúng câu đã chốt."""
    _, ticket = _assigned(center, commander)
    [msg] = [m for m in center.store.outbox if m.template_id == "DA_GIAO_DOI"]
    first_line = msg.body_vi.split("\n")[0]
    assert first_line == (
        f"Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại."
    )
    assert "phút" not in msg.body_vi
    assert not any(ch.isdigit() for ch in msg.body_vi.replace(ticket, "").replace("112", ""))


def _msg(channel: Channel) -> CitizenMessage:
    return CitizenMessage(
        ticket_code="ABC234", contact_ref=None, channel=channel, template_id="TIEP_NHAN", body_vi="x"
    )


def test_replay_messages_not_deliverable():
    """AC-F16-06: tin sinh từ trình phát lại không bao giờ được gửi ra kênh thật."""
    from cuunan.comms.delivery import is_deliverable

    assert is_deliverable(_msg(Channel.REPLAY)) is False
    assert is_deliverable(_msg(Channel.ZALO)) is True
    assert is_deliverable(_msg(Channel.SMS)) is True


# --- US3: người báo trả lời theo mã phiếu --------------------------------------------------------------------------


def test_citizen_safe_reply_on_stale_waits_for_callback(center, clock, operator):
    """AC-F16-04, AC-F16-10 (sửa theo quyết định Vai A 16/12/2026, giữ bảng tác nhân F01 FR-014): STALE + an_toan
    không tự đóng. Lời báo vào nhật ký với tác nhân dan:<mã>, sự vụ hiện cờ trong danh sách gọi lại; người trực gọi
    lại "đã an toàn" thì mới RESOLVED và có XAC_NHAN_AN_TOAN. Chuỗi băm còn nguyên."""
    iid, ticket = _stale(center, clock)
    out = center.citizen_reply(f"  {ticket.lower()} ", "an_toan")
    assert out["ticket_code"] == ticket
    assert out["message_vi"] == "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận."
    assert out["closed"] is False
    assert center.incident(iid).state == S.STALE
    [rep] = [e for e in center.ledger.for_incident(iid) if e.action == "CITIZEN:REPLY"]
    assert (rep.actor_kind, rep.actor_id) == (ActorKind.HUMAN, f"dan:{ticket}")
    assert rep.payload["ack"] == "SE_GOI_LAI"
    [row] = [r for r in center.callback_queue(operator) if r["incident_id"] == iid]
    assert row["citizen_reported_safe_at"] is not None

    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    assert center.incident(iid).state == S.RESOLVED
    [e] = [e for e in center.ledger.for_incident(iid) if e.action == "STATE:STALE->RESOLVED"]
    assert e.actor_id == operator.actor_id
    assert center.store.outbox[-1].template_id == "XAC_NHAN_AN_TOAN"
    assert all(r["incident_id"] != iid for r in center.callback_queue(operator))
    assert center.ledger.verify()


def test_citizen_danger_reply_requeues_stale(center, clock):
    """AC-F16-08: STALE + con_nguy_hiem → TRIAGED và có quyết định xếp ưu tiên mới."""
    iid, ticket = _stale(center, clock)
    before = len([e for e in center.ledger.for_incident(iid) if e.action.startswith("TRIAGE")])
    out = center.citizen_reply(ticket, "con_nguy_hiem")
    assert out["closed"] is False
    assert out["message_vi"].startswith("Đã ghi nhận bạn vẫn còn nguy hiểm.")
    assert center.incident(iid).state == S.TRIAGED
    # người dân không có vai nội bộ: hệ thống chuyển theo lời báo, người báo nằm ở CITIZEN:REPLY
    [move] = [e for e in center.ledger.for_incident(iid) if e.action == "STATE:STALE->TRIAGED"]
    assert move.actor_kind == ActorKind.SYSTEM
    [rep] = [e for e in center.ledger.for_incident(iid) if e.action == "CITIZEN:REPLY"]
    assert rep.actor_id == f"dan:{ticket}"
    after = len([e for e in center.ledger.for_incident(iid) if e.action.startswith("TRIAGE")])
    assert after == before + 1
    clock.advance(minutes=30)
    center.tick()  # I5 tính lại từ lúc người báo xác nhận, không đưa sự vụ về STALE ngay
    assert center.incident(iid).state == S.TRIAGED


def test_safe_reply_never_closes_active_incident(center, commander):
    """AC-F16-09: sự vụ đang xử lý nhận "đã an toàn" thì không đổi trạng thái; mã lạ không đổi sự vụ nào."""
    iid, ticket = _assigned(center, commander)
    out = center.citizen_reply(ticket, "an_toan")
    assert out["message_vi"] == "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận."
    assert out["closed"] is False
    assert center.incident(iid).state == S.ASSIGNED
    [rep] = [e for e in center.ledger.for_incident(iid) if e.action == "CITIZEN:REPLY"]
    assert rep.actor_id == f"dan:{ticket}"
    assert rep.payload["kind"] == "an_toan"
    states = {i: inc.state for i, inc in center.store.incidents.items()}
    with pytest.raises(NotFoundError):
        center.citizen_reply("ZZZZZZ", "an_toan")
    assert {i: inc.state for i, inc in center.store.incidents.items()} == states


def test_reply_after_resolved_does_not_reopen(center, clock, operator):
    """Bảng hợp đồng mục 2: sự vụ đã RESOLVED không đổi, an_toan → DA_AN_TOAN_TRUOC, con_nguy_hiem → DANG_XU_LY."""
    iid, ticket = _stale(center, clock)
    center.citizen_reply(ticket, "an_toan")
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    assert center.citizen_reply(ticket, "an_toan")["message_vi"] == "Đã ghi nhận bạn an toàn trước đó."
    again = center.citizen_reply(ticket, "con_nguy_hiem")
    assert again["message_vi"].startswith("Đã ghi nhận. Cán bộ xã đang xử lý")
    assert center.incident(iid).state == S.RESOLVED

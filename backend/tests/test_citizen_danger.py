"""Người dân bấm "Tôi vẫn còn nguy hiểm" khi sự vụ đang mở: bàn trực thấy ngay, và còn thấy tới khi có người liên lạc.

Máy chỉ báo: không đổi mức, trạng thái, đội hay phương án. Mọi tin là tin TỔNG HỢP.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import CallbackResult, Channel, SenderKind
from cuunan.domain.enums import IncidentState as S
from cuunan.service import CommandCenter, PlanDecision
from tests.durable_tools import durable, kill
from tests.test_center_flow import MSG_A, RELATIVE_P2
from tests.test_merge_manual import _two_relatives, _undo

DANGER = "DAN_CON_NGUY_HIEM"
PHONE = "0900000123"


def _alerts(center) -> list[dict]:
    return [e.data for e in center.store.events_since(0) if e.kind == "alert" and e.data["kind"] == DANGER]


def _shown(center, iid: str) -> str | None:
    """Giờ của lời báo trên dòng hàng đợi (``GET /api/incidents``)."""
    [row] = [r for r in center.queue() if r["incident_id"] == iid]
    return row["citizen_danger_at"]


def _to_call(center, operator) -> dict[str, str | None]:
    """Sự vụ trong danh sách cần gọi lại → giờ người dân báo còn nguy hiểm."""
    return {r["incident_id"]: r["citizen_reported_danger_at"] for r in center.callback_queue(operator)}


def _open(center) -> tuple[str, str]:
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=PHONE)
    assert center.incident(r.incident_id).state == S.TRIAGED
    return r.incident_id, r.ticket_code


def _assigned(center, commander) -> tuple[str, str]:
    iid, ticket = _open(center)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    assert center.incident(iid).state == S.ASSIGNED
    return iid, ticket


@pytest.mark.parametrize("dispatched", [False, True], ids=["cho-dieu-doi", "da-giao-doi"])
def test_the_desk_sees_the_press_at_once_and_nothing_else_changes(center, operator, commander, dispatched):
    iid, ticket = _assigned(center, commander) if dispatched else _open(center)
    center.record_callback(iid, CallbackResult.XAC_NHAN, "còn trên mái", operator)
    assert iid not in _to_call(center, operator)  # đã xác minh: không còn trong danh sách gọi lại
    inc = center.incident(iid)
    before = (
        inc.state,
        inc.triage.category,
        inc.triage.urgency,
        inc.assigned_team_id,
        dict(center.store.plans),
    )
    seen = center.store.events_since(0)[-1].seq

    out = center.citizen_reply(ticket, "con_nguy_hiem")

    assert out["closed"] is False
    fresh = list(center.store.events_since(seen))
    [alert] = [e.data for e in fresh if e.kind == "alert"]
    assert (alert["kind"], alert["incident_id"]) == (DANGER, iid)
    assert "vẫn còn nguy hiểm" in alert["message_vi"]
    [row] = [e.data for e in fresh if e.kind == "incident.upserted"]
    assert row["citizen_danger_at"] == center.now().isoformat() == _shown(center, iid)
    assert _to_call(center, operator)[iid] == center.now().isoformat()
    inc = center.incident(iid)
    after = (
        inc.state,
        inc.triage.category,
        inc.triage.urgency,
        inc.assigned_team_id,
        dict(center.store.plans),
    )
    assert after == before  # máy không đổi mức, không đổi trạng thái, không điều đội


@pytest.mark.parametrize("result", [CallbackResult.XAC_NHAN, CallbackResult.SAI_THONG_TIN])
def test_the_mark_stays_until_someone_reaches_the_caller(center, clock, operator, result):
    iid, ticket = _open(center)
    center.citizen_reply(ticket, "con_nguy_hiem")
    clock.advance(minutes=30)
    center.tick()
    center.record_callback(iid, CallbackResult.CHUA_LIEN_LAC_DUOC, "không bắt máy", operator)
    assert _shown(center, iid)
    assert _to_call(center, operator)[iid]

    center.record_callback(iid, result, "đã nói chuyện", operator)
    assert _shown(center, iid) is None
    assert not _to_call(center, operator).get(iid)


def test_someone_at_the_scene_or_closing_also_ends_the_mark(center, clock, operator, commander, team_lead):
    iid, ticket = _assigned(center, commander)
    center.citizen_reply(ticket, "con_nguy_hiem")
    center.record_on_site(iid, "truong_thon", "đã tới xem, nhà còn hai người", operator)
    assert _shown(center, iid) is None

    clock.advance(minutes=10)
    center.citizen_reply(ticket, "con_nguy_hiem")
    team = center.incident(iid).assigned_team_id
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "da_an_toan", team_lead)
    assert center.incident(iid).state == S.RESOLVED
    assert _shown(center, iid) is None


def test_pressing_many_times_is_one_alert_but_the_time_moves(center, clock, operator):
    iid, ticket = _open(center)
    first = len(center.incident(iid).evidence)
    for _ in range(4):
        center.citizen_reply(ticket, "con_nguy_hiem")
        clock.advance(minutes=1)
    assert len(_alerts(center)) == 1
    assert len(center.incident(iid).evidence) == first + 1
    clock.advance(minutes=4)
    center.citizen_reply(ticket, "con_nguy_hiem")  # vẫn chưa ai gọi, người dân bấm lại sau vài phút: nhắc lại
    assert len(_alerts(center)) == 2
    assert _shown(center, iid) == clock().isoformat()


def test_the_last_word_of_the_same_ticket_wins(center, clock, operator):
    """Người báo đổi ý thì theo câu sau. Người khác ở cùng sự vụ báo an toàn thì không xóa được lời kêu cứu này."""
    kept, absorbed = _two_relatives(center)
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    center.citizen_reply(kept.ticket_code, "con_nguy_hiem")
    clock.advance(minutes=1)
    center.citizen_reply(absorbed.ticket_code, "an_toan")
    assert _shown(center, kept.incident_id)
    center.citizen_reply(kept.ticket_code, "an_toan")
    assert _shown(center, kept.incident_id) is None
    [row] = [r for r in center.callback_queue(operator) if r["incident_id"] == kept.incident_id]
    assert row["citizen_reported_safe_at"]


def test_the_mark_follows_its_own_ticket_through_merge_and_split(center, operator):
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.citizen_reply(absorbed.ticket_code, "con_nguy_hiem")
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    assert _shown(center, kept.incident_id)
    assert _said_danger(kept)

    new = _undo(center, kept, report, operator)

    assert _shown(center, new.incident_id)
    assert _shown(center, kept.incident_id) is None
    assert _said_danger(new)
    assert not _said_danger(kept)


def _said_danger(inc) -> list[str]:
    return [e.detail for e in inc.evidence if "vẫn còn nguy hiểm" in e.detail]


def test_the_mark_survives_a_restart(settings, clock, operator):
    center = CommandCenter(durable(settings), clock=clock)
    iid, ticket = _open(center)
    center.citizen_reply(ticket, "con_nguy_hiem")
    kill(center)
    center = CommandCenter(durable(settings), clock=clock)
    try:
        assert _shown(center, iid)
        center.record_callback(iid, CallbackResult.XAC_NHAN, "còn trên mái", operator)
        assert _shown(center, iid) is None
    finally:
        kill(center)


def test_a_press_before_the_incident_exists_is_kept(center, operator):
    ticket = center.accept(MSG_A, Channel.WEB).ticket_code
    center.citizen_reply(ticket, "con_nguy_hiem")
    while len(center.intake_queue):
        center.run_once()
    iid = center.store.tickets[ticket]
    assert _shown(center, iid)
    assert _to_call(center, operator)[iid]


def test_a_press_counts_as_a_fresh_confirmation(center, clock):
    """I5: sáu giờ không ai xác nhận lại thì sự vụ P2 về STALE. Người dân vừa bấm thì tính lại từ lúc bấm."""
    r = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    clock.advance(hours=5)
    center.citizen_reply(r.ticket_code, "con_nguy_hiem")
    clock.advance(hours=2)
    center.tick()
    assert center.incident(r.incident_id).state == S.TRIAGED


# --- Gọi lại "đã an toàn" không còn đúng khi sau đó lại có tin -------------------------------------------------------
def _safe_but_open(center, operator, commander) -> tuple[str, str]:
    """Đội đang có lệnh thì gọi lại "an toàn" không đóng sự vụ: nhãn là "đã an toàn", sự vụ ra khỏi danh sách gọi."""
    iid, ticket = _assigned(center, commander)
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "con trai nói đã lên nhà hàng xóm", operator)
    assert center.incident(iid).state == S.ASSIGNED
    assert center._view(center.incident(iid))["verification"] == "da_an_toan"
    assert iid not in _to_call(center, operator)
    return iid, ticket


def _label(center, iid: str) -> str:
    return center._view(center.incident(iid))["verification"]


def test_still_in_danger_after_a_safe_call_needs_another_call(center, operator, commander):
    iid, ticket = _safe_but_open(center, operator, commander)
    center.citizen_reply(ticket, "con_nguy_hiem")
    assert _label(center, iid) == "chua_xac_minh"
    assert iid in _to_call(center, operator)
    center.record_callback(iid, CallbackResult.CHUA_LIEN_LAC_DUOC, "không bắt máy", operator)
    assert _label(center, iid) == "chua_xac_minh"
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "bấm nhầm, đã an toàn", operator)
    assert _label(center, iid) == "da_an_toan"


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("Nhà bà H. thôn Mỹ Xuân xã Hòa Thịnh nước vẫn lên, còn người trên mái, cứu với", "chua_xac_minh"),
        ("Bà H. thôn Mỹ Xuân xã Hòa Thịnh đã được cứu, an toàn rồi", "da_an_toan"),
    ],
    ids=["con-nguy-hiem", "da-an-toan"],
)
def test_a_new_report_after_a_safe_call_needs_another_call(
    center, clock, operator, commander, monkeypatch, text, label
):
    iid, _ = _safe_but_open(center, operator, commander)
    clock.advance(minutes=20)
    r = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=PHONE)
    assert r.incident_id == iid, "tin phải gộp vào đúng sự vụ này thì ca kiểm mới có nghĩa"
    assert _label(center, iid) == label
    assert (iid in _to_call(center, operator)) is (label == "chua_xac_minh")

"""F16 US4: định tuyến câu trả lời của bot giả lập trước luồng tiếp nhận."""

from datetime import timedelta

import pytest

from cuunan.comms.replies import ReplyPrompt, ReplyRouter
from cuunan.comms.templates import CATALOGUE
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A, RELATIVE_P2

S = IncidentState
PHONE = "0900000104"
SECOND_REPORT = (
    "Nhà bà ngoại em ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa Phú Yên, "
    "nước vào nhà, 2 người cần nước uống. Em ở xa không về được."
)


def _report(center, text: str = RELATIVE_P2):
    return center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=PHONE)


def _route(center, clock, text: str, contact_ref: str):
    return center.reply_router.try_route(text=text, contact_ref=contact_ref, channel=Channel.ZALO, at=clock())


def _merges(center) -> list:
    return [entry for entry in center.ledger if entry.action == "MERGE"]


@pytest.mark.parametrize(
    ("text", "kind", "battery"),
    [
        ("CON", "con_nguy_hiem", None),
        ("con nguy hiem", "con_nguy_hiem", None),
        ("AN TOAN", "an_toan", None),
        ("an toan roi", "an_toan", None),
        ("15%", "pin", 15),
    ],
)
def test_short_reply_routed_not_fused(center, clock, text, kind, battery):
    report = _report(center)
    contact = center.store.messages[report.msg_id].contact_ref
    clock.advance(hours=7)
    center.tick()
    inc = center.incident(report.incident_id)
    assert inc.state == S.STALE
    incidents = set(center.store.incidents)
    messages = set(center.store.messages)
    merges = _merges(center)

    result = _route(center, clock, text, contact)
    assert result.kind == "ROUTED"
    assert result.incident_id == inc.incident_id
    reply = center.store.citizen_replies[result.reply_id]
    assert (reply.incident_id, reply.contact_ref, reply.channel) == (inc.incident_id, contact, Channel.ZALO)
    assert (reply.kind, reply.battery_pct) == (kind, battery)
    assert set(center.store.incidents) == incidents
    assert set(center.store.messages) == messages
    assert _merges(center) == merges


def test_new_flood_report_is_not_a_short_reply(center, clock):
    report = _report(center)
    contact = center.store.messages[report.msg_id].contact_ref
    clock.advance(hours=7)
    center.tick()
    assert center.incident(report.incident_id).state == S.STALE

    result = _route(center, clock, "nuoc len toi mai roi", contact)
    assert result.kind == "NOT_A_REPLY"


def test_two_open_incidents_ask_to_choose(center, clock, monkeypatch):
    first = _report(center)
    second = _report(center, SECOND_REPORT)
    assert first.incident_id != second.incident_id
    contact = center.store.messages[first.msg_id].contact_ref
    assert contact == center.store.messages[second.msg_id].contact_ref
    clock.advance(hours=7)
    center.tick()
    incidents = [center.incident(report.incident_id) for report in (first, second)]
    assert all(inc.state == S.STALE for inc in incidents)
    offset = len(center.store.outbox)
    expected_codes = {first.ticket_code, second.ticket_code}

    # Mẫu chưa có người duyệt thì POL-002 chặn và tin trả lời không được xếp (F16 US7). Vai A duyệt CHON_MA ngày
    # 19/12/2026, nên phần sau chạy với bộ mẫu thật.
    approved = CATALOGUE["CHON_MA"]
    monkeypatch.setitem(
        CATALOGUE, "CHON_MA", approved.model_copy(update={"approved_by": None, "approved_on": None})
    )
    with pytest.raises(RuntimeError, match="chưa xếp được tin hỏi chọn mã phiếu"):
        center.accept("AN TOAN", Channel.ZALO, phone=PHONE)
    assert len(center.store.outbox) == offset
    assert all(inc.state == S.STALE for inc in incidents)
    assert not center.store.citizen_replies
    monkeypatch.setitem(CATALOGUE, "CHON_MA", approved)

    result = _route(center, clock, "AN TOAN", contact)
    assert result.kind == "ASKED_TO_CHOOSE"
    assert set(result.ticket_codes) == expected_codes
    [item] = center.store.outbox[offset:]
    message = getattr(item, "message", item)
    assert message.template_id == "CHON_MA"
    assert message.contact_ref == contact
    assert message.channel == Channel.ZALO
    assert all(code in message.body_vi for code in expected_codes)
    assert all(inc.state == S.STALE for inc in incidents)


def test_choice_names_the_newest_ticket_of_each_incident(clock):
    """Một người có hai mã phiếu ở cùng một sự vụ: danh sách chọn ghi mã của lần hỏi mới nhất, mã họ vừa nhận."""
    router = ReplyRouter(
        state_for=lambda _: S.TRIAGED, apply_reply=lambda _: None, send_choice=lambda _: True
    )
    for code, incident, minutes in (("HGDBJT", "nha-1", 0), ("SLNSZ9", "nha-1", 5), ("VJ8HEC", "nha-2", 0)):
        router.record_prompt(
            ReplyPrompt(incident, "ref-1", code, "CON_NGUY_HIEM", clock() + timedelta(minutes=minutes))
        )
    clock.advance(minutes=10)
    asked = router.try_route(text="AN TOAN", contact_ref="ref-1", channel=Channel.ZALO, at=clock())
    assert asked.ticket_codes == ("SLNSZ9", "VJ8HEC")


def test_safe_reply_on_active_goes_to_review(center, clock):
    report = _report(center)
    clock.advance(hours=7)
    center.tick()  # Hệ thống gửi CON_NGUY_HIEM.
    center.citizen_reply(report.ticket_code, "con_nguy_hiem")
    inc = center.incident(report.incident_id)
    assert inc.state == S.TRIAGED
    assert inc.incident_id not in center.pending_reviews()
    before = {evidence.evidence_id for evidence in inc.evidence}

    messages = set(center.store.messages)
    merges = _merges(center)
    center.accept("an toan", Channel.ZALO, phone=PHONE)
    assert set(center.store.messages) == messages
    assert _merges(center) == merges
    assert inc.state != S.RESOLVED
    assert any(
        evidence.evidence_id not in before and "người dân báo đã an toàn" in evidence.detail.lower()
        for evidence in inc.evidence
    )
    assert inc.incident_id in center.pending_reviews()


def test_safe_reply_while_team_en_route_flags_a_callback(center, clock, operator, commander, team_lead):
    """Đội đang đến mà người dân báo an toàn qua bot: đội giữ nhiệm vụ, sự vụ không tự đóng (quyết định 16/12: dân
    báo, người trực đóng) mà có cờ "người dân báo an toàn" trong danh sách gọi lại; đội đóng sự vụ thì cờ hết."""
    report = _report(center)
    clock.advance(hours=7)
    center.tick()
    center.citizen_reply(report.ticket_code, "con_nguy_hiem")
    incident_id = report.incident_id

    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[incident_id]), commander)
    inc = center.incident(incident_id)
    center.team_update(inc.assigned_team_id, incident_id, "nhan", team_lead)

    result = center.accept("AN TOAN", Channel.ZALO, phone=PHONE)
    assert result.kind == "ROUTED"
    assert inc.state == S.EN_ROUTE
    flagged = {row["incident_id"]: row for row in center.callback_queue(operator)}
    assert flagged[incident_id]["citizen_reported_safe_at"] is not None
    assert any("người dân báo đã an toàn" in e.detail.lower() for e in inc.evidence)

    center.team_update(inc.assigned_team_id, incident_id, "da_an_toan", team_lead)
    assert inc.state == S.RESOLVED
    assert incident_id not in {row["incident_id"] for row in center.callback_queue(operator)}


def test_bot_reply_retry_returns_same_result(center, clock, operator):
    """Bộ nối gửi lại cùng câu trả lời: cùng kết quả, một bản ghi trả lời, không thêm tin. Sự vụ STALE báo an toàn
    không tự đóng (quyết định 16/12) mà chờ cán bộ gọi lại."""
    report = _report(center)
    clock.advance(hours=7)
    center.tick()
    assert center.incident(report.incident_id).state == S.STALE
    kwargs = {"phone": PHONE, "idempotency_key": "bot-retry"}

    first = center.accept("AN TOAN", Channel.ZALO, **kwargs)
    assert center.incident(report.incident_id).state == S.STALE
    assert report.incident_id in {row["incident_id"] for row in center.callback_queue(operator)}
    replies = [e for e in center.ledger if e.action == "CITIZEN:REPLY"]
    second = center.accept("AN TOAN", Channel.ZALO, **kwargs)

    assert second == first
    assert [e for e in center.ledger if e.action == "CITIZEN:REPLY"] == replies
    assert len(center.store.citizen_replies) == 1
    assert len(center.store.messages) == 1
    assert center.ledger.verify()


# --- US6: câu trả lời pin thành "lần cuối thấy" (AC-F16-21) ---------------------------------------------------------
def test_battery_reply_sets_last_seen_not_priority(center, clock, settings, monkeypatch):
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    contact = center.store.messages[r.msg_id].contact_ref
    assert contact is not None
    before = center.incident(r.incident_id).triage
    assert before is not None
    assert center.incident_detail(r.incident_id)["last_seen"] is None
    clock.advance(minutes=4)

    result = _route(center, clock, "15%", contact)
    assert result.kind == "ROUTED"
    assert result.incident_id == r.incident_id
    after = center.incident(r.incident_id).triage
    assert after is not None
    assert (after.category, after.urgency, after.rule_hits) == (
        before.category,
        before.urgency,
        before.rule_hits,
    )
    seen = center.incident_detail(r.incident_id)["last_seen"]
    assert seen == {
        "at": clock().isoformat(),
        "battery_pct": 15,
        "low_battery": True,
        "source": "tra_loi_pin",
    }
    events = [e for e in center.store.events_since(0) if e.kind == "incident.upserted"]
    assert events[-1].data["incident_id"] == r.incident_id
    assert events[-1].data["last_seen"]["battery_pct"] == 15

    clock.advance(minutes=1)
    _route(center, clock, "pin 40", contact)
    seen = center.incident_detail(r.incident_id)["last_seen"]
    assert (seen["battery_pct"], seen["low_battery"]) == (40, False)

    # bàn trực đọc qua API như mọi trường của chi tiết sự vụ
    from fastapi.testclient import TestClient

    from cuunan.api import main as api

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        api_center = api.app.state.center
        rr = api_center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
        ref = api_center.store.messages[rr.msg_id].contact_ref
        api_center.reply_router.try_route(
            text="18", contact_ref=ref, channel=Channel.ZALO, at=api_center.now()
        )
        body = client.get(f"/api/incidents/{rr.incident_id}").json()
        assert body["last_seen"]["battery_pct"] == 18
        assert body["last_seen"]["low_battery"] is True


def test_battery_without_a_question_is_not_a_reply(center, clock):
    """Không có câu hỏi nào gửi cho số này thì "15%" không phải câu trả lời (vào cổng tiếp nhận như tin thường)."""
    r = _report(center, RELATIVE_P2)
    contact = center.store.messages[r.msg_id].contact_ref
    assert _route(center, clock, "15%", contact).kind == "NOT_A_REPLY"
    assert center.incident_detail(r.incident_id)["last_seen"] is None

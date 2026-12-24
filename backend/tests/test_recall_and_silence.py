"""Thu hồi lệnh giao đội và báo đội im lặng (F01 T055, T058; F34 T062; F29 AC-F29-03, AC-F29-07, AC-F29-11, AC-F29-15).

Vai A quyết 24/12/2026: chỉ người chỉ huy thu hồi, bắt buộc có lý do; máy chỉ báo, không đổi trạng thái, đội hay lệnh.
Mọi tin, đội và sự vụ là dữ liệu tổng hợp.
"""

from __future__ import annotations

import threading

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.comms.outbound import SendRules
from cuunan.domain.enums import ActorKind, Channel, IncidentState, Priority, Role, SenderKind, TeamStatus
from cuunan.domain.state_machine import SYSTEM, Actor, TransitionError
from cuunan.service import CommandCenter, PlanDecision
from cuunan.service.recall import CARD_RECALLED_VI
from tests.durable_tools import durable, kill
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_api import client as client
from tests.test_center_flow import MSG_A, MSG_B
from tests.test_dispatch_split import SUPPORT, _split_setup, _status
from tests.test_outbound_queue import FlakyAdapter

S = IncidentState
WHY = "gọi đội ba lần không ai nghe"
ADMIN = Actor(ActorKind.HUMAN, "quan-tri-1", Role.QUAN_TRI)
MODEL = Actor(ActorKind.MODEL, "llm", Role.CHI_HUY)


def _order(center, commander, msg=MSG_A) -> tuple[str, str]:
    """Một P1 đã giao đội, đội chưa bấm Nhận."""
    iid = center.ingest(msg, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    inc = center.incident(iid)
    assert (inc.state, inc.triage.category) == (S.ASSIGNED, Priority.P1)
    return iid, inc.assigned_team_id


def _actions(center, since: int = 0) -> list[str]:
    return [e.action for e in list(center.ledger)[since:]]


def _sent(center, template: str) -> list[str | None]:
    return sorted(m.ticket_code or "" for m in center.store.outbox if m.template_id == template)


# ------------------------------------------------------------------ thu hồi lệnh
def test_recall_puts_the_case_back_in_the_queue_and_frees_the_team(center, commander, clock):
    iid, team = _order(center, commander)
    card_id = center.store.active_card_ids[iid]
    clock.advance(minutes=12)
    seen = len(center.ledger)

    view = center.recall.recall(iid, WHY, commander)

    inc = center.incident(iid)
    assert (view["state"], inc.state, inc.triage.category) == ("TRIAGED", S.TRIAGED, Priority.P1)
    assert (inc.assigned_team_id, inc.support_team_ids, inc.arrived_at) == (None, [], None)
    assert center.store.teams[team].status == TeamStatus.SAN_SANG
    card = center.store.cards[card_id]
    assert (card.status, card.revoked_reason) == ("thu_hoi", CARD_RECALLED_VI)
    assert iid not in center.store.active_card_ids
    log = _actions(center, seen)
    assert log.count("STATE:ASSIGNED->TRIAGED") == 1
    assert log.count("CARD:THU_HOI") == 1
    [moved] = [e for e in center.ledger.for_incident(iid) if e.action == "STATE:ASSIGNED->TRIAGED"]
    assert (moved.actor_id, moved.approver_id) == (commander.actor_id, commander.actor_id)
    assert moved.payload == {"reason": WHY, "role": "chi_huy"}
    assert center.ledger.verify()


def test_every_person_told_assigned_gets_one_reassignment_message(center, commander, clock):
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    clock.advance(minutes=20)
    b = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert b.incident_id == a.incident_id
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    told = _sent(center, "DA_GIAO_DOI")
    assert len(told) == 2

    center.recall.recall(a.incident_id, WHY, commander)
    assert _sent(center, "PHAN_CONG_LAI") == told

    with pytest.raises(TransitionError):  # bấm lại lần hai: đã thu hồi, không tin nào gửi thêm
        center.recall.recall(a.incident_id, WHY, commander)
    assert _sent(center, "PHAN_CONG_LAI") == told


def test_waiting_messages_follow_the_latest_state(center, commander, clock):
    """Chưa kịp gửi "đã giao đội" thì người báo chỉ nhận "đang phân công lại"; giao đội lại ngay sau đó thì "đang phân
    công lại" còn chờ cũng thôi. Tin cũ không bao giờ thay tin mới."""
    iid, _ = _order(center, commander)
    center.recall.recall(iid, WHY, commander)
    adapter = FlakyAdapter(Channel.ZALO)
    rules = SendRules(on_superseded=lambda _old, _new: None)
    worker = center.outbound_worker({Channel.ZALO: adapter})
    worker.drain(lambda _: True, rules)
    sent = [template for template, _ in adapter.delivered]
    assert (sent.count("DA_GIAO_DOI"), sent.count("PHAN_CONG_LAI")) == (0, 1)
    rows = {i.message.template_id: i.status for i in center.outbound.items()}
    assert (rows["DA_GIAO_DOI"], rows["PHAN_CONG_LAI"]) == ("da_thay", "da_gui")

    for recalled in (True, False):  # giao rồi rút, rồi giao lại
        clock.advance(minutes=1)
        plan = center.propose_dispatch(commander)
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
        if recalled:
            center.recall.recall(iid, WHY, commander)
    adapter.delivered.clear()
    worker.drain(lambda _: True, rules)
    assert [template for template, _ in adapter.delivered] == ["DA_GIAO_DOI"]


@pytest.mark.parametrize("who", ["operator", "team_lead", ADMIN, SYSTEM, MODEL], ids=str)
def test_only_the_commander_recalls_and_a_refusal_is_logged_once(request, center, commander, who):
    actor = request.getfixturevalue(who) if isinstance(who, str) else who
    iid, team = _order(center, commander)
    seen = len(center.ledger)
    with pytest.raises(RoleDeniedError):
        center.recall.recall(iid, WHY, actor)
    assert _actions(center, seen) == ["AUTH:TU_CHOI"]
    assert center.ledger.last().payload["op"] == "incident.recall"
    inc = center.incident(iid)
    assert (inc.state, inc.assigned_team_id) == (S.ASSIGNED, team)
    assert center.store.cards[center.store.active_card_ids[iid]].status == "hieu_luc"
    assert _sent(center, "PHAN_CONG_LAI") == []


@pytest.mark.parametrize("reason", ["", "   ", "\u200b\u200b", "\u2060 \ufeff"])
def test_recall_needs_a_visible_reason(center, commander, reason):
    iid, _ = _order(center, commander)
    seen = len(center.ledger)
    with pytest.raises(ValueError, match="lý do"):
        center.recall.recall(iid, reason, commander)
    assert _actions(center, seen) == []
    assert center.incident(iid).state == S.ASSIGNED


def test_a_team_already_on_the_way_is_not_recalled(center, commander, team_lead):
    """spec.md F01, trường hợp biên: đội đã bấm Nhận thì chỉ có đường "không tiếp cận được"."""
    iid, team = _order(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    seen = len(center.ledger)
    with pytest.raises(TransitionError, match="Không tiếp cận được"):
        center.recall.recall(iid, WHY, commander)
    assert _actions(center, seen) == []
    assert (center.incident(iid).state, center.incident(iid).assigned_team_id) == (S.EN_ROUTE, team)


def test_recall_of_an_order_that_moved_to_another_team_is_refused(center, commander):
    """Màn hình cũ của người chỉ huy vẫn hiện đội trước: không rút nhầm lệnh của đội mới."""
    iid, team = _order(center, commander)
    with pytest.raises(TransitionError, match="đội khác"):
        center.recall.recall(iid, WHY, commander, team_id="doi-khac")
    assert center.incident(iid).state == S.ASSIGNED
    center.recall.recall(iid, WHY, commander, team_id=team)
    assert center.incident(iid).state == S.TRIAGED


def test_recall_of_a_split_case_frees_every_team(center, commander):
    iid = _split_setup(center)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    assert center.incident(iid).support_team_ids == SUPPORT
    center.recall.recall(iid, WHY, commander)
    assert center.incident(iid).support_team_ids == []
    assert set(_status(center).values()) == {TeamStatus.SAN_SANG}


def test_a_team_with_another_order_stays_busy(center, commander):
    iid, team = _order(center, commander)
    other = center.incident(iid).model_copy(
        update={"incident_id": "inc-viec-khac", "assigned_team_id": team}, deep=True
    )
    center.store.incidents["inc-viec-khac"] = other
    center.recall.recall(iid, WHY, commander)
    assert center.store.teams[team].status == TeamStatus.DANG_LAM_NHIEM_VU


def test_a_recalled_p1_raises_the_overdue_alert_again(center, commander, clock):
    """I4: về lại hàng chờ là một lần chờ mới."""
    iid = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    clock.advance(minutes=31)
    assert center.tick() == [iid]
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    center.recall.recall(iid, WHY, commander)
    assert center.tick() == [iid]
    assert center.tick() == []


@pytest.mark.parametrize("broken", ["CARD:THU_HOI", "OUTBOX"])
def test_a_recall_that_fails_half_way_leaves_the_order_in_force(center, commander, monkeypatch, broken):
    """Nhật ký hỏng sau khi trạng thái đã chuyển: kho về lúc lệnh còn hiệu lực, sự vụ vào hàng cần người xem, và lần
    thu hồi sau vẫn làm được."""
    iid, team = _order(center, commander)
    card_id = center.store.active_card_ids[iid]
    before, outbox, rows = (
        center.incident(iid).model_dump(),
        len(center.store.outbox),
        len(center.outbound.items()),
    )
    real = center.ledger.append

    def append(**kw):
        if kw["action"] == broken:
            raise OSError("đĩa đầy")
        return real(**kw)

    monkeypatch.setattr(center.ledger, "append", append)
    with pytest.raises(OSError, match="đĩa đầy"):
        center.recall.recall(iid, WHY, commander)
    monkeypatch.undo()

    after = center.incident(iid).model_dump()
    assert after == before
    assert center.store.teams[team].status == TeamStatus.DANG_LAM_NHIEM_VU
    assert center.store.active_card_ids[iid] == card_id
    assert center.store.cards[card_id].status == "hieu_luc"
    assert (len(center.store.outbox), len(center.outbound.items())) == (outbox, rows)
    assert center._view(center.incident(iid))["needs_review"] is not None

    center.recall.recall(iid, WHY, commander)
    assert center.incident(iid).state == S.TRIAGED
    assert center.store.teams[team].status == TeamStatus.SAN_SANG


def test_recall_survives_a_sudden_stop(settings, clock, commander):
    first = CommandCenter(durable(settings), clock=clock)
    iid, team = _order(first, commander)
    first.recall.recall(iid, WHY, commander)
    sent = _sent(first, "PHAN_CONG_LAI")
    kill(first)

    second = CommandCenter(durable(settings), clock=clock)
    try:
        inc = second.incident(iid)
        assert (inc.state, inc.assigned_team_id) == (S.TRIAGED, None)
        assert second.store.teams[team].status == TeamStatus.SAN_SANG
        assert iid not in second.store.active_card_ids
        assert _sent(second, "PHAN_CONG_LAI") == sent
        with pytest.raises(TransitionError):
            second.recall.recall(iid, WHY, commander)
        assert _sent(second, "PHAN_CONG_LAI") == sent
    finally:
        second.close()


def test_recall_and_accept_pressed_together_have_one_winner(center, commander, team_lead):
    """Chỉ huy bấm Thu hồi đúng lúc đội bấm Nhận: một bên thắng, bên kia nhận lời từ chối, kho nhất quán."""
    iid, team = _order(center, commander)
    start, results = threading.Barrier(2), {}

    def run(name, action):
        start.wait(10)
        try:
            action()
            results[name] = "được"
        except ValueError:
            results[name] = "từ chối"

    threads = [
        threading.Thread(target=run, args=("thu_hoi", lambda: center.recall.recall(iid, WHY, commander))),
        threading.Thread(target=run, args=("nhan", lambda: center.team_update(team, iid, "nhan", team_lead))),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    assert sorted(results.values()) == ["từ chối", "được"]
    inc = center.incident(iid)
    if results["thu_hoi"] == "được":
        assert (inc.state, inc.assigned_team_id) == (S.TRIAGED, None)
        assert center.store.teams[team].status == TeamStatus.SAN_SANG
        assert iid not in center.store.active_card_ids
    else:
        assert (inc.state, inc.assigned_team_id) == (S.EN_ROUTE, team)
        assert iid in center.store.active_card_ids


# ------------------------------------------------------------------ API
def _api_order(client) -> tuple[str, str]:
    from cuunan.api import main as api

    iid = api.app.state.center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    plan = client.post("/api/dispatch/propose", headers=CHI_HUY).json()
    client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    return iid, client.get(f"/api/incidents/{iid}").json()["assigned_team_id"]


def test_recall_endpoint(client):
    iid, team = _api_order(client)
    path = f"/api/incidents/{iid}/recall"
    for who in (TRUC, DOI, QUAN_TRI):
        r = client.post(path, json={"reason": WHY}, headers=who)
        assert (r.status_code, r.json()["op"]) == (403, "incident.recall")
    assert client.post(path, json={}, headers=CHI_HUY).status_code == 422
    assert client.post(path, json={"reason": "  "}, headers=CHI_HUY).status_code == 409
    assert (
        client.post("/api/incidents/khong-co/recall", json={"reason": WHY}, headers=CHI_HUY).status_code
        == 404
    )

    r = client.post(path, json={"reason": WHY, "team_id": team}, headers=CHI_HUY)
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["priority"], r.json()["assigned_team_id"]) == ("TRIAGED", "P1", None)
    again = client.post(path, json={"reason": WHY}, headers=CHI_HUY)
    assert again.status_code == 409
    assert "không có lệnh giao đội" in again.json()["detail"]

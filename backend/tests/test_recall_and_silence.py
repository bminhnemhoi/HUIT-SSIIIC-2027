"""Thu hồi lệnh giao đội và báo đội im lặng (F01 T055, T058; F34 T062; F29 AC-F29-03, AC-F29-07, AC-F29-11, AC-F29-15).

Vai A quyết 24/12/2026: chỉ người chỉ huy thu hồi, bắt buộc có lý do; máy chỉ báo, không đổi trạng thái, đội hay lệnh.
Mọi tin, đội và sự vụ là dữ liệu tổng hợp.
"""

from __future__ import annotations

import threading
from datetime import timedelta
from types import SimpleNamespace

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.cards.channel import TeamLink
from cuunan.cards.channel_adapter import TeamReplies, TeamUpdate
from cuunan.comms.outbound import SendRules
from cuunan.domain.enums import (
    ActorKind,
    CallbackResult,
    Channel,
    IncidentState,
    Priority,
    Role,
    SenderKind,
    TeamStatus,
    UnassignedReason,
)
from cuunan.domain.state_machine import SYSTEM, Actor, TransitionError
from cuunan.service import CommandCenter, PlanDecision, team_presses
from cuunan.service import center as center_module
from cuunan.service.center import TeamActionError
from cuunan.service.recall import CARD_RECALLED_VI
from tests.durable_tools import durable, kill
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_api import client as client
from tests.test_center_flow import MSG_A, MSG_B, MSG_OTHER_P1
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


def test_waiting_messages_follow_the_latest_state(center, commander, operator, clock):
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
            for team in center.store.teams:  # gọi được cả hai đội: lại được đề xuất
                center.team_contact.record_check(team, "lien_lac_duoc", operator)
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
    assert center.team_contact.held_off() == frozenset()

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


# ------------------------------------------------------------------ đội vừa bị thu hồi lệnh
def _proposed(center, commander) -> dict[str, str]:
    plan = center.propose_dispatch(commander)
    return {a["incident_id"]: a["team_id"] for a in plan["assignments"]}


def _only(center, team) -> None:
    for other in [t for t in center.store.teams if t != team]:
        del center.store.teams[other]


def test_the_event_of_a_recall_already_names_the_held_team(center, commander):
    """Bàn trực vẽ lại từ sự kiện, không đợi lần tải sau."""
    iid, team = _order(center, commander)
    center.recall.recall(iid, WHY, commander)
    shown = [e.data for e in center.store.events_since(0) if e.kind == "incident.upserted"][-1]
    assert (shown["incident_id"], shown["state"], shown["teams_held_off"]) == (iid, "TRIAGED", [team])


def test_the_commander_may_still_pick_the_recalled_team(center, commander, clock):
    """Máy không đề xuất, nhưng người chỉ huy đổi đội trên phương án thì được; sự vụ đóng thì không giữ gì nữa."""
    iid, team = _order(center, commander)
    center.recall.recall(iid, WHY, commander)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid], swaps={iid: team}), commander)
    assert center.incident(iid).assigned_team_id == team
    assert center._view(center.incident(iid))["teams_held_off"] == []
    center.recall.recall(iid, WHY, commander)
    assert center._view(center.incident(iid))["teams_held_off"] == [team]
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "hàng xóm đã đưa đi", commander)
    assert center.incident(iid).state == S.RESOLVED
    center.tick()
    assert center.team_contact.held_off() == frozenset()


def test_a_recalled_team_is_not_proposed_for_that_case_again(center, commander):
    """Còn đội khác thì đề xuất đội khác; hết đội thì "thiếu đội", không quay lại đội vừa im lặng. Sự vụ khác thì đội
    vẫn được xét."""
    iid, team = _order(center, commander)
    center.recall.recall(iid, WHY, commander)
    assert center._view(center.incident(iid))["teams_held_off"] == [team]
    _only(center, team)
    plan = center.propose_dispatch(commander)
    assert plan["unassigned"] == [iid]
    assert plan["unassigned_reasons"][iid] == UnassignedReason.THIEU_DOI.value

    second = center.ingest(MSG_OTHER_P1, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    assert _proposed(center, commander) == {second: team}


def test_another_team_is_proposed_after_a_recall(center, commander):
    iid, team = _order(center, commander)
    [other] = [t for t in center.store.teams if t != team]
    center.recall.recall(iid, WHY, commander)
    assert _proposed(center, commander) == {iid: other}


def test_a_person_who_reached_the_team_makes_it_available_again(center, commander, operator):
    iid, team = _order(center, commander)
    _only(center, team)
    center.recall.recall(iid, WHY, commander)
    r = center.team_contact.record_check(team, "khong_lien_lac_duoc", operator)
    assert r["incidents_held_off"] == [iid]
    assert _proposed(center, commander) == {}

    center.team_contact.record_check(team, "lien_lac_duoc", operator)
    assert _proposed(center, commander) == {iid: team}
    checks = [e for e in center.ledger if e.action == "TEAM:SILENT_CHECKED"]
    assert [e.payload["check_result"] for e in checks] == ["khong_lien_lac_duoc", "lien_lac_duoc"]
    assert {(e.actor_id, e.incident_id) for e in checks} == {(operator.actor_id, iid)}


def test_any_press_of_the_team_makes_it_available_again(center, commander, team_lead):
    """Đội bấm một nút, dù bị từ chối vì lệnh đã rút, là đội còn liên lạc được."""
    iid, team = _order(center, commander)
    _only(center, team)
    center.recall.recall(iid, WHY, commander)
    with pytest.raises(TeamActionError):
        center.team_update(team, iid, "nhan", team_lead)
    assert _proposed(center, commander) == {iid: team}


def test_a_recall_while_the_solver_runs_leads_to_a_new_solve(center, commander, monkeypatch):
    """Phương án đang giải ngoài khóa thì lệnh của sự vụ khác bị thu hồi: phương án lưu xuống phải tính sự vụ vừa về hàng
    chờ và không giao lại cho đội vừa bị rút lệnh."""
    iid, team = _order(center, commander)
    second = center.ingest(MSG_OTHER_P1, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    real, calls = center_module.solve, []

    def solve(inputs, now):
        out = real(inputs, now)
        calls.append(out)
        if len(calls) == 1:
            worker = threading.Thread(target=center.recall.recall, args=(iid, WHY, commander))
            worker.start()  # người chỉ huy ở luồng khác: khóa kho đang rảnh trong lúc giải
            worker.join(20)
            assert not worker.is_alive()
        return out

    monkeypatch.setattr(center_module, "solve", solve)
    got = _proposed(center, commander)
    assert len(calls) == 2
    assert center.incident(iid).state in {S.PROPOSED, S.TRIAGED}
    assert got.get(iid) != team
    assert second in got


def test_a_recall_while_another_plan_is_decided_waits_its_turn(center, commander, monkeypatch):
    """Duyệt phương án khác và thu hồi lệnh cùng lúc: hai việc chạy lần lượt, không việc nào thấy kho nửa chừng."""
    iid, team = _order(center, commander)
    second = center.ingest(MSG_OTHER_P1, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    plan = center.propose_dispatch(commander)
    assert [a["incident_id"] for a in plan["assignments"]] == [second]
    inside, seen = threading.Event(), []
    real = center.policy.enforce

    def enforce(action):
        if action.payload.get("team_id") and not inside.is_set():
            recaller.start()
            inside.set()
            recaller.join(0.3)  # còn chờ khóa: việc duyệt chưa xong thì chưa thu hồi được
            seen.append((recaller.is_alive(), center.incident(iid).state))
        return real(action)

    recaller = threading.Thread(target=center.recall.recall, args=(iid, WHY, commander))
    monkeypatch.setattr(center.policy, "enforce", enforce)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[second]), commander)
    recaller.join(20)
    assert seen == [(True, S.ASSIGNED)]
    assert center.incident(second).state == S.ASSIGNED
    assert (center.incident(iid).state, center.incident(iid).assigned_team_id) == (S.TRIAGED, None)
    busy = {center.incident(second).assigned_team_id}
    for t in center.store.teams.values():
        assert (t.status == TeamStatus.DANG_LAM_NHIEM_VU) == (t.team_id in busy)
    assert team not in busy


# ------------------------------------------------------------------ đội im lặng
def _alerts(center) -> list[dict]:
    return [
        e.data for e in center.store.events_since(0) if e.kind == "alert" and e.data["kind"] == "DOI_IM_LANG"
    ]


def _state(center) -> tuple:
    return (
        {i: (inc.state, inc.assigned_team_id) for i, inc in center.store.incidents.items()},
        {t: team.status for t, team in center.store.teams.items()},
        dict(center.store.active_card_ids),
        len(center.store.plans),
        len(center.store.outbox),
    )


def test_a_team_that_does_not_accept_raises_one_alert_and_changes_nothing(center, commander, clock):
    iid, team = _order(center, commander)
    before = _state(center)
    clock.advance(minutes=center.settings.team_accept_minutes, seconds=-1)
    center.tick()
    assert _alerts(center) == []
    clock.advance(seconds=1)
    for _ in range(3):
        center.tick()
        clock.advance(minutes=20)
    [alert] = _alerts(center)
    assert (alert["incident_id"], alert["team_id"]) == (iid, team)
    assert "chưa bấm Nhận sau 10 phút" in alert["message_vi"]
    [entry] = [e for e in center.ledger if e.action == "TEAM:SILENT"]
    assert (entry.actor_kind, entry.incident_id) == (ActorKind.SYSTEM, iid)
    assert entry.payload == {
        "alert_id": alert["alert_id"],
        "team_id": team,
        "stage": "chua_nhan",
        "minutes": 10,
        "last_heard_kind": None,
    }
    assert _state(center) == before
    shown = center.incident_detail(iid)["team_silence"]
    assert (shown["alert_id"], shown["stage"], shown["checked_at"]) == (alert["alert_id"], "chua_nhan", None)


def test_news_about_other_work_does_not_delay_the_first_alert(center, commander, team_lead, clock):
    """Đội còn liên lạc được mà 10 phút chưa bấm Nhận thì lệnh này vẫn chưa ai nhận: báo đúng 10 phút từ lúc giao."""
    iid, team = _order(center, commander)
    clock.advance(minutes=8)
    with pytest.raises(TeamActionError):  # bấm "Đã tới" khi chưa bấm Nhận
        center.team_update(team, iid, "da_toi", team_lead)
    clock.advance(minutes=2)
    center.tick()
    [alert] = _alerts(center)
    assert alert["incident_id"] == iid


def test_a_team_on_the_way_is_alerted_after_silence_since_its_last_news(center, commander, team_lead, clock):
    iid, team = _order(center, commander)
    clock.advance(minutes=9)
    center.team_update(team, iid, "nhan", team_lead)
    clock.advance(minutes=20)
    with pytest.raises(TeamActionError):  # bấm nhầm nút vẫn là có tin của đội
        center.team_update(team, iid, "nhan", team_lead)
    before = _state(center)
    clock.advance(minutes=29)
    center.tick()
    assert _alerts(center) == []
    clock.advance(minutes=1)
    center.tick()
    center.tick()
    [alert] = _alerts(center)
    assert "30 phút chưa có tin" in alert["message_vi"]
    assert _state(center) == before

    center.team_update(team, iid, "da_toi", team_lead)  # có tin: tắt báo, im lặng tiếp thì tính lại từ đầu
    assert center.incident_detail(iid)["team_silence"] is None
    clock.advance(minutes=29)
    center.tick()
    assert len(_alerts(center)) == 1
    clock.advance(minutes=1)
    center.tick()
    assert len(_alerts(center)) == 2
    center.team_update(team, iid, "da_an_toan", team_lead)
    clock.advance(hours=2)
    center.tick()
    assert len(_alerts(center)) == 2


def test_the_desk_records_that_it_called_the_team(center, commander, operator, clock):
    """AC-F29-15. Không gọi được: lần báo còn mở, có ghi đã gọi, không báo lại. Gọi được: đóng; im lặng thêm 10 phút mà vẫn
    chưa bấm Nhận thì báo lại."""
    iid, team = _order(center, commander)
    clock.advance(minutes=11)
    center.tick()
    center.team_contact.record_check(team, "khong_lien_lac_duoc", operator)
    shown = center.incident_detail(iid)["team_silence"]
    assert (shown["check_result"], shown["checked_at"]) == ("khong_lien_lac_duoc", clock().isoformat())
    clock.advance(hours=1)
    center.tick()
    assert len(_alerts(center)) == 1

    center.team_contact.record_check(team, "lien_lac_duoc", operator)
    assert center.incident_detail(iid)["team_silence"] is None
    clock.advance(minutes=9)
    center.tick()
    assert len(_alerts(center)) == 1
    clock.advance(minutes=1)
    center.tick()
    assert len(_alerts(center)) == 2
    assert center.incident(iid).state == S.ASSIGNED


def test_the_team_channel_counts_as_news(center, commander, team_lead, clock):
    """Đội trưởng nhắn bất cứ gì vào kênh của đội."""
    iid, team = _order(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    clock.advance(minutes=29)

    channel = SimpleNamespace(
        link=lambda ref: TeamLink("doi-truong-1", team) if ref == "7001" else None,
        client=SimpleNamespace(send_card=lambda *_args, **_kwargs: None),
    )
    replies = TeamReplies(center, channel)
    replies.accept(TeamUpdate("1", sender="7001", text="đang qua cầu"), simulated=False)
    clock.advance(minutes=29)
    center.tick()
    assert _alerts(center) == []
    replies.accept(TeamUpdate("2", sender="9999", text="người lạ"), simulated=False)
    clock.advance(minutes=1)
    center.tick()
    assert len(_alerts(center)) == 1


def test_a_failed_ledger_write_is_tried_again(center, commander, clock, monkeypatch):
    _order(center, commander)
    clock.advance(minutes=11)
    real = center.ledger.append

    def append(**kw):
        if kw["action"] == "TEAM:SILENT":
            raise OSError("đĩa đầy")
        return real(**kw)

    monkeypatch.setattr(center.ledger, "append", append)
    with pytest.raises(OSError, match="đĩa đầy"):
        center.tick()
    monkeypatch.undo()
    assert _alerts(center) == []
    center.tick()
    assert len(_alerts(center)) == 1


def test_silence_hold_and_checks_survive_a_sudden_stop(settings, clock, commander, operator):
    first = CommandCenter(durable(settings), clock=clock)
    iid, team = _order(first, commander)
    clock.advance(minutes=11)
    first.tick()
    first.team_contact.record_check(team, "khong_lien_lac_duoc", operator)
    before = first.incident_detail(iid)["team_silence"]
    kill(first)

    second = CommandCenter(durable(settings), clock=clock)
    assert second.incident_detail(iid)["team_silence"] == before
    clock.advance(minutes=30)
    second.tick()
    assert [e.action for e in second.ledger].count("TEAM:SILENT") == 1
    second.recall.recall(iid, WHY, commander)
    kill(second)

    third = CommandCenter(durable(settings), clock=clock)
    try:
        assert third._view(third.incident(iid))["teams_held_off"] == [team]
        assert _proposed(third, commander).get(iid) != team
        third.team_contact.record_check(team, "lien_lac_duoc", operator)
        assert third._view(third.incident(iid))["teams_held_off"] == []
    finally:
        third.close()


def test_only_the_desk_records_a_call_to_a_team(center, team_lead):
    seen = len(center.ledger)
    for who in (team_lead, ADMIN, SYSTEM, MODEL):
        with pytest.raises(RoleDeniedError):
            center.team_contact.record_check("doi-ca-no-1", "lien_lac_duoc", who)
    assert _actions(center, seen) == ["AUTH:TU_CHOI"] * 4


# ------------------------------------------------------------------ đội cũ bấm muộn, lần bấm gửi lại
NOTE = "đã đưa 3 người ra trường học, gọi 0900000321"


def test_a_late_safe_report_never_closes_the_case(center, commander, team_lead):
    """Đội mất sóng, lệnh đã rút, đội bấm "Đã an toàn": sự vụ đứng yên, bàn trực thấy lần bấm và lời ghi, đội biết là lệnh
    không còn của mình."""
    iid, team = _order(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "cầu sập")
    before, seen = _state(center), len(center.ledger)
    with pytest.raises(TeamActionError, match="không còn của đội") as err:
        center.team_update(team, iid, "da_an_toan", team_lead, NOTE)
    assert (err.value.code, err.value.status_code) == ("TEAM:BAO_MUON", 409)
    assert _state(center) == before
    assert center.incident(iid).state == S.TRIAGED
    [entry] = list(center.ledger)[seen:]
    [kept] = center.incident_detail(iid)["late_reports"]
    assert entry.payload == {
        "late_report_id": kept["report_id"],
        "card_id": kept["card_id"],
        "team_id": team,
        "status": "da_an_toan",
        "state": "TRIAGED",
        "has_note": True,
    }
    assert (entry.action, entry.actor_id, entry.incident_id) == ("TEAM:BAO_MUON", team_lead.actor_id, iid)
    assert "đã đưa 3 người ra trường học" in kept["note"]
    assert "0900000321" not in kept["note"]
    [alert] = [e.data for e in center.store.events_since(0) if e.data.get("kind") == "DOI_BAO_MUON"]
    assert (alert["incident_id"], alert["team_id"]) == (iid, team)
    assert 'bấm "Đã an toàn" cho lệnh đã rút' in alert["message_vi"]

    with pytest.raises(TeamActionError, match="không còn của đội"):  # bấm lại: không ghi thêm
        center.team_update(team, iid, "da_an_toan", team_lead, NOTE)
    assert len(center.ledger) == seen + 1
    assert center._view(center.incident(iid))["late_report_count"] == 1


def test_a_late_report_does_not_touch_the_new_team(center, commander, team_lead):
    iid, team = _order(center, commander)
    [other] = [t for t in center.store.teams if t != team]
    center.recall.recall(iid, WHY, commander)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    before = _state(center)
    for status in ("nhan", "da_toi", "da_an_toan", "khong_tiep_can"):
        with pytest.raises(TeamActionError, match="không còn của đội"):
            center.team_update(team, iid, status, team_lead)
    assert _state(center) == before
    assert (center.incident(iid).state, center.incident(iid).assigned_team_id) == (S.ASSIGNED, other)
    assert [r["status"] for r in center.incident_detail(iid)["late_reports"]] == [
        "nhan",
        "da_toi",
        "da_an_toan",
        "khong_tiep_can",
    ]
    center.recall.recall(iid, WHY, commander)
    assert (team, iid) in center._not_reached()  # đội tự báo không tới được: lần sau ưu tiên đội khác


def test_a_late_press_on_a_channel_button_is_kept(center, commander):
    iid, team = _order(center, commander)
    card_id = center.store.active_card_ids[iid]
    center.team_channel = SimpleNamespace(link=lambda _ref: TeamLink("doi-truong-1", team))
    center.recall.recall(iid, WHY, commander)
    for _ in range(2):
        with pytest.raises(TeamActionError, match="không còn của đội"):
            center.team_channel_reply(card_id, "da_an_toan", "7001", client_action_id="telegram:9")
    assert [r["actor_id"] for r in center.incident_detail(iid)["late_reports"]] == ["doi-truong-1"]
    assert center.team_contact.held_off() == frozenset()


def test_only_the_recalled_team_makes_a_late_report(center, commander, team_lead):
    """Đội chưa từng nhận việc, hay chỉ huy bấm hộ, thì vẫn bị từ chối như cũ và không để lại lần báo muộn nào."""
    iid, team = _order(center, commander)
    [other] = [t for t in center.store.teams if t != team]
    center.recall.recall(iid, WHY, commander)
    seen = len(center.ledger)
    for who, whose in ((team_lead, other), (commander, team)):
        with pytest.raises(TeamActionError, match="đã kết thúc"):
            center.team_update(whose, iid, "da_an_toan", who)
    assert len(center.ledger) == seen
    assert center.incident_detail(iid)["late_reports"] == []


def test_the_commander_pressing_for_a_silent_team_is_not_news(center, commander, team_lead, clock):
    """Chỉ huy bấm "Không tiếp cận được" hộ một đội không gọi được: đội vẫn chưa có tin. Bấm "Nhận" hộ thì có."""
    iid, team = _order(center, commander)
    clock.advance(minutes=9)
    center.team_update(team, iid, "nhan", commander)
    clock.advance(minutes=29)
    center.tick()
    assert _alerts(center) == []
    clock.advance(minutes=1)
    center.tick()
    [alert] = _alerts(center)
    heard = center.team_contact._heard[team]
    center.team_update(team, iid, "khong_tiep_can", commander, "không gọi được")
    assert center.team_contact._heard[team] == heard
    assert alert["team_id"] == team


@pytest.mark.parametrize("last", ["nhan", "da_toi", "da_an_toan", "khong_tiep_can"])
def test_a_resent_press_gets_the_same_answer_after_a_restart(settings, clock, commander, team_lead, last):
    first = CommandCenter(durable(settings), clock=clock)
    iid, team = _order(first, commander)
    for status in ("nhan", "da_toi", last):
        answer = first.team_update(
            team, iid, status, team_lead, "nước xiết", client_action_id=f"bam-{status}"
        )
        if status == last:
            break
    recorded = len(first.ledger.for_incident(iid))
    kill(first)

    second = CommandCenter(durable(settings), clock=clock)
    try:
        clock.advance(minutes=5)
        again = second.team_update(team, iid, last, team_lead, "nước xiết", client_action_id=f"bam-{last}")
        assert again == answer
        assert len(second.ledger.for_incident(iid)) == recorded
        with pytest.raises(TeamActionError):  # mã khác là một lần bấm khác
            second.team_update(team, iid, "nhan", team_lead, client_action_id="bam-khac")
    finally:
        second.close()


def test_a_late_report_survives_a_restart_and_is_kept_once(settings, clock, commander, team_lead):
    first = CommandCenter(durable(settings), clock=clock)
    iid, team = _order(first, commander)
    first.recall.recall(iid, WHY, commander)
    with pytest.raises(TeamActionError) as told:
        first.team_update(team, iid, "da_an_toan", team_lead, NOTE, client_action_id="bam-1")
    recorded, kept = len(first.ledger.for_incident(iid)), first.incident_detail(iid)["late_reports"]
    kill(first)

    second = CommandCenter(durable(settings), clock=clock)
    try:
        with pytest.raises(TeamActionError) as again:
            second.team_update(team, iid, "da_an_toan", team_lead, NOTE, client_action_id="bam-1")
        assert (again.value.code, str(again.value)) == (told.value.code, str(told.value))
        assert len(second.ledger.for_incident(iid)) == recorded
        assert second.incident_detail(iid)["late_reports"] == kept
    finally:
        second.close()


def test_the_kept_presses_are_bounded(center, team_lead, clock, monkeypatch):
    monkeypatch.setattr(team_presses, "APPLIED_KEPT", 3)
    for i in range(5):
        clock.advance(seconds=1)
        center.team_presses.remember("inc-1", "doi-1", "nhan", team_lead, f"bam-{i}")
    assert sorted(center.team_presses._applied.values()) == [
        clock() - timedelta(seconds=n) for n in (2, 1, 0)
    ]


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


def test_team_contact_endpoint(client):
    _, team = _api_order(client)
    path = f"/api/teams/{team}/contact"
    for who in (DOI, QUAN_TRI):
        r = client.post(path, json={"result": "lien_lac_duoc"}, headers=who)
        assert (r.status_code, r.json()["op"]) == (403, "team.contact")
    assert client.post(path, json={"result": "chac_la_on"}, headers=TRUC).status_code == 422
    assert (
        client.post("/api/teams/khong-co/contact", json={"result": "lien_lac_duoc"}, headers=TRUC).status_code
        == 404
    )
    r = client.post(path, json={"result": "lien_lac_duoc"}, headers=TRUC)
    assert (r.status_code, r.json()["team_id"], r.json()["alerts_closed"]) == (200, team, 0)

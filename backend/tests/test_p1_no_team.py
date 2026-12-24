"""P1 chưa có đội không bao giờ bị bỏ kẹt (rà soát: ESCALATED là ngõ cụt).

Hệ thống không tự chuyển sự vụ sang ESCALATED: bảng chuyển trạng thái (dòng 19) giao việc này cho
người chỉ huy, hệ thống chỉ cảnh báo. P1 không có đội phù hợp ở lại hàng chờ TRIAGED kèm cảnh báo,
nên lần đề xuất sau vẫn xét nó. Sự vụ người chỉ huy đã đề nghị cấp trên hỗ trợ (ESCALATED) vẫn được
đề xuất khi có đội xã rảnh, vẫn tính là P1 quá hạn chưa có đội (I4) và trong báo cáo nhanh, và người
đóng được khi người dân đã an toàn.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import CallbackResult, Channel, IncidentState, Priority, TeamStatus
from cuunan.domain.state_machine import SYSTEM, TransitionError, transition
from cuunan.reports import sitrep_numbers
from cuunan.service import CommandCenter, PlanDecision
from tests.test_center_flow import MSG_A

S = IncidentState
# Khác xã với MSG_A (thôn Phú Sen → xã Ô Loan), nên không bị gộp vào sự vụ của MSG_A.
SECOND_P1 = (
    "Cứu với, 2 người già mắc kẹt trên mái nhà, nước đang lên nhanh, "
    "thôn Phú Sen xã An Hiệp huyện Tuy An Phú Yên"
)


def _all_teams_busy(center: CommandCenter) -> None:
    for tid, t in list(center.store.teams.items()):
        center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})


def _alerts(center: CommandCenter, incident_id: str, kind: str) -> list[dict]:
    return [
        ev.data
        for ev in center.store.events_since(0)
        if ev.kind == "alert" and ev.data.get("kind") == kind and ev.data.get("incident_id") == incident_id
    ]


def _escalate(center: CommandCenter, incident_id: str, commander) -> None:  # type: ignore[no-untyped-def]
    inc = center.incident(incident_id)
    transition(
        inc, S.ESCALATED, actor=commander, ledger=center.ledger, reason="cần ca nô của tỉnh", at=center.now()
    )


def test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free(
    center, clock, commander, team_lead
):
    """Luồng của final_esc.py: phương án 1 đã duyệt, P1 mới tới, đề xuất lần 2 không còn đội rảnh."""
    a = center.ingest(MSG_A, Channel.ZALO)
    plan1 = center.propose_dispatch(commander)
    center.decide_plan(plan1["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    team_a = center.incident(a.incident_id).assigned_team_id
    assert team_a is not None
    _all_teams_busy(center)  # các đội còn lại đang làm nhiệm vụ khác

    clock.advance(minutes=5)
    b = center.ingest(SECOND_P1, Channel.ZALO)
    assert b.priority == Priority.P1.value
    assert not b.merged

    plan2 = center.propose_dispatch(commander)
    assert plan2["assignments"] == []
    assert plan2["unassigned"] == [b.incident_id]
    assert center.incident(b.incident_id).state == S.TRIAGED  # không tự leo thang, vẫn ở hàng chờ
    ledger_alerts = [
        e for e in center.ledger.for_incident(b.incident_id) if e.action == "ALERT:P1_KHONG_DU_DOI"
    ]
    assert len(ledger_alerts) == 1
    assert ledger_alerts[0].payload["plan_id"] == plan2["plan_id"]
    sse = _alerts(center, b.incident_id, "P1_KHONG_DU_DOI")
    assert len(sse) == 1
    # Bàn trực GĐ0 chưa có lệnh ghi "đề nghị cấp trên hỗ trợ": lời nhắc không được hứa một thao tác không có.
    assert "ngoài hệ thống" in sse[0]["message_vi"]

    center.team_update(team_a, a.incident_id, "nhan", team_lead)
    center.team_update(team_a, a.incident_id, "da_an_toan", team_lead)
    plan3 = center.propose_dispatch(commander)
    assert [x["incident_id"] for x in plan3["assignments"]] == [b.incident_id]
    center.decide_plan(plan3["plan_id"], PlanDecision(approve=[b.incident_id]), commander)
    inc = center.incident(b.incident_id)
    assert inc.state == S.ASSIGNED
    assert inc.assigned_team_id == team_a
    assert center.ledger.verify()


def test_system_never_escalates_on_its_own(center, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    _all_teams_busy(center)
    center.propose_dispatch(commander)
    center.propose_dispatch(commander)
    assert center.incident(r.incident_id).state == S.TRIAGED
    assert not [e for e in center.ledger if e.action.endswith("->ESCALATED")]
    with pytest.raises(TransitionError):  # chặn ngay ở máy trạng thái, không chỉ ở chỗ gọi
        transition(
            center.incident(r.incident_id), S.ESCALATED, actor=SYSTEM, ledger=center.ledger, reason="x"
        )


def test_escalated_p1_is_still_proposed_when_a_commune_team_frees_up(center, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    _escalate(center, r.incident_id, commander)
    plan = center.propose_dispatch(commander)
    assert [x["incident_id"] for x in plan["assignments"]] == [r.incident_id]
    assert center.incident(r.incident_id).state == S.PROPOSED
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    assert center.incident(r.incident_id).state == S.ASSIGNED
    assert center.ledger.verify()


def test_overdue_alert_is_raised_again_when_the_ledger_could_not_record_it(center, clock, monkeypatch):
    """Một lần ghi nhật ký hỏng đúng lúc báo P1 quá hạn: trước đây sự vụ bị coi là đã báo và không ai được báo nữa."""
    r = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    commit = center.ledger._commit

    def disk_full(entry) -> None:
        if entry.action == "ALERT:P1_QUA_HAN":
            raise OSError(28, "No space left on device")
        commit(entry)

    monkeypatch.setattr(center.ledger, "_commit", disk_full)
    with pytest.raises(OSError, match="No space"):
        center.tick()
    monkeypatch.undo()
    assert center.tick() == [r.incident_id]
    assert len(_alerts(center, r.incident_id, "P1_QUA_HAN")) == 1


def test_escalated_p1_still_raises_the_overdue_alert(center, clock, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    _escalate(center, r.incident_id, commander)
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    assert center.tick() == [r.incident_id]
    assert center.tick() == []  # chạy lại cùng thời điểm: không cảnh báo trùng
    assert [e.action for e in center.ledger.for_incident(r.incident_id)].count("ALERT:P1_QUA_HAN") == 1
    assert len(_alerts(center, r.incident_id, "P1_QUA_HAN")) == 1


def test_escalated_p1_counts_as_p1_without_team_in_sitrep(center, clock, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    _escalate(center, r.incident_id, commander)
    clock.advance(minutes=12)
    n = sitrep_numbers(list(center.store.incidents.values()), list(center.store.teams.values()), center.now())
    assert n["p1_unassigned"] == 1
    assert n["oldest_p1_wait_min"] == 12
    assert n["escalated"] == 1


def test_escalated_incident_is_closed_by_a_human_callback(center, commander, operator):
    r = center.ingest(MSG_A, Channel.ZALO)
    _escalate(center, r.incident_id, commander)
    with pytest.raises(TransitionError):  # hệ thống không tự đóng sự vụ đã đề nghị cấp trên
        transition(center.incident(r.incident_id), S.RESOLVED, actor=SYSTEM, ledger=center.ledger, reason="x")
    view = center.record_callback(
        r.incident_id, CallbackResult.DA_AN_TOAN, "tỉnh đã đưa ra an toàn", operator
    )
    assert view["state"] == S.RESOLVED.value
    assert center.ticket_status(r.ticket_code)["status_vi"] == "Đã an toàn"
    assert center.ledger.verify()


def test_every_alert_event_has_kind_incident_and_a_vietnamese_message(center, clock, commander):
    """Hợp đồng sự kiện ``alert`` cho bản web: mọi loại cảnh báo có ``kind``, ``incident_id`` và ``message_vi``,
    nên bản web hiện được cả loại nó chưa biết (P1_KHONG_DU_DOI, P1_CHO_DUYET) mà không cần đổi mã."""
    r = center.ingest(MSG_A, Channel.ZALO)
    _all_teams_busy(center)
    center.propose_dispatch(commander)  # P1_KHONG_DU_DOI
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    center.tick()  # P1_QUA_HAN
    alerts = [ev.data for ev in center.store.events_since(0) if ev.kind == "alert"]
    assert {a["kind"] for a in alerts} == {"P1_KHONG_DU_DOI", "P1_QUA_HAN"}
    for a in alerts:
        assert a["incident_id"] == r.incident_id
        assert isinstance(a["message_vi"], str)
        assert "P1" in a["message_vi"]


def _overdue(center: CommandCenter, incident_id: str) -> tuple[int, int]:
    """(số dòng nhật ký, số cảnh báo đẩy lên bàn trực) "P1 quá hạn" của một sự vụ."""
    logged = [e for e in center.ledger.for_incident(incident_id) if e.action == "ALERT:P1_QUA_HAN"]
    return len(logged), len(_alerts(center, incident_id, "P1_QUA_HAN"))


def test_p1_back_in_the_queue_raises_the_overdue_alert_again(center, clock, commander, team_lead):
    """Đội báo không tiếp cận được, P1 về hàng chờ: bàn trực đã gỡ nhãn quá hạn lúc có đội, nên phải có cảnh báo mới.
    Mỗi lần chờ một cảnh báo, không lặp ở mỗi vòng kiểm tra."""
    r = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    center.tick()
    assert _overdue(center, r.incident_id) == (1, 1)
    plan = center.propose_dispatch(commander)
    center.tick()  # đang có phương án chờ duyệt: chưa có đội, vẫn là lần chờ cũ
    assert _overdue(center, r.incident_id) == (1, 1)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    team = center.incident(r.incident_id).assigned_team_id
    center.team_update(team, r.incident_id, "nhan", team_lead)
    center.team_update(team, r.incident_id, "khong_tiep_can", team_lead, "nước chảy xiết")
    assert center.incident(r.incident_id).state == S.TRIAGED
    assert r.incident_id in center.tick()
    center.tick()
    assert _overdue(center, r.incident_id) == (2, 2)


def test_a_plan_that_is_turned_down_does_not_repeat_the_overdue_alert(center, clock, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    center.tick()
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[], note="chờ ca nô"), commander)
    assert center.incident(r.incident_id).state == S.TRIAGED
    center.tick()
    assert _overdue(center, r.incident_id) == (1, 1)

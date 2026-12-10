from collections import deque
from datetime import timedelta

import pytest

from cuunan.domain.enums import ActorKind, CallbackResult, EvidenceType, IncidentState, Priority, Role
from cuunan.domain.models import EvidenceItem, Incident, Location, TriageDecision
from cuunan.domain.state_machine import (
    ALLOWED,
    SYSTEM,
    Actor,
    TransitionError,
    p1_overdue,
    should_go_stale,
    transition,
)
from cuunan.ledger import DecisionLedger
from tests.conftest import T0

S = IncidentState


def _inc(state=S.UNCONFIRMED, **kw) -> Incident:
    return Incident(
        report_ids=["m1"], location=Location(), first_reported_at=T0, last_update_at=T0, state=state, **kw
    )


def test_every_state_has_rules_and_all_reachable_from_received():
    assert set(ALLOWED) == set(IncidentState)
    seen, todo = {S.RECEIVED}, deque([S.RECEIVED])
    while todo:
        for nxt in ALLOWED[todo.popleft()]:
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    assert seen == set(IncidentState)


def test_resolved_is_terminal():
    assert ALLOWED[S.RESOLVED] == frozenset()


def test_illegal_transition_rejected():
    with pytest.raises(TransitionError):
        transition(_inc(S.RECEIVED), S.ASSIGNED, actor=SYSTEM, ledger=DecisionLedger(), reason="x")


def test_i1_only_commander_assigns():
    inc, ledger = _inc(S.PROPOSED), DecisionLedger()
    with pytest.raises(TransitionError, match="I1"):
        transition(inc, S.ASSIGNED, actor=SYSTEM, ledger=ledger, reason="x")
    with pytest.raises(TransitionError, match="I1"):
        transition(
            inc, S.ASSIGNED, actor=Actor(ActorKind.HUMAN, "u", Role.TRUC_XA), ledger=ledger, reason="x"
        )
    transition(
        inc, S.ASSIGNED, actor=Actor(ActorKind.HUMAN, "u", Role.CHI_HUY), ledger=ledger, reason="duyệt"
    )
    assert inc.state == S.ASSIGNED


def test_i2_confirmed_requires_successful_callback():
    inc, ledger = _inc(), DecisionLedger()
    with pytest.raises(TransitionError, match="I2"):
        transition(inc, S.CONFIRMED, actor=SYSTEM, ledger=ledger, reason="x")
    inc.evidence = [
        EvidenceItem(
            type=EvidenceType.GOI_LAI, detail="x", source="y", at=T0, callback_result=CallbackResult.XAC_NHAN
        )
    ]
    transition(inc, S.CONFIRMED, actor=SYSTEM, ledger=ledger, reason="gọi lại")
    assert inc.state == S.CONFIRMED


def test_i6_only_humans_reject():
    inc = _inc(S.REVIEW)
    with pytest.raises(TransitionError, match="I6"):
        transition(inc, S.REJECTED, actor=SYSTEM, ledger=DecisionLedger(), reason="x")


def test_i7_one_ledger_entry_per_transition():
    inc, ledger = _inc(S.RECEIVED), DecisionLedger()
    for to in (S.NORMALISED, S.CLUSTERED, S.UNCONFIRMED, S.TRIAGED):
        transition(inc, to, actor=SYSTEM, ledger=ledger, reason="x")
    assert len(ledger) == 4
    assert [e.action for e in ledger][-1] == "STATE:UNCONFIRMED->TRIAGED"
    assert ledger.verify()


def _p1() -> TriageDecision:
    return TriageDecision(
        incident_id="i",
        urgency=90,
        credibility=0.5,
        actionability=0.5,
        criteria={},
        category=Priority.P1,
        abstained=False,
        rule_hits=["R_TINH_MANG_X"],
        rationale_vi="x",
        evidence_ids=["e"],
        ruleset_version="r",
        model_version="m",
    )


def test_i4_p1_overdue():
    inc = _inc(S.TRIAGED, triage=_p1())
    assert not p1_overdue(inc, T0 + timedelta(minutes=29), 30)
    assert p1_overdue(inc, T0 + timedelta(minutes=31), 30)
    inc.state = S.ASSIGNED
    assert not p1_overdue(inc, T0 + timedelta(hours=5), 30)


def test_i4_escalated_p1_is_still_without_a_team():
    # Đề nghị cấp trên hỗ trợ chưa phải là có đội: P1 ở ESCALATED vẫn tính quá hạn.
    inc = _inc(S.ESCALATED, triage=_p1())
    assert p1_overdue(inc, T0 + timedelta(minutes=31), 30)


def test_i4_a_p1_a_human_rejected_is_not_overdue():
    """Rà soát r6: người trực đã bác bỏ P1 thì không cảnh báo quá hạn (báo cáo nhanh cũng đếm 0); tin mới mâu thuẫn
    mở lại sự vụ về TRIAGED (I6) thì nó lại tính quá hạn."""
    inc = _inc(S.REJECTED, triage=_p1())
    assert not p1_overdue(inc, T0 + timedelta(minutes=31), 30)
    inc.state = S.TRIAGED
    assert p1_overdue(inc, T0 + timedelta(minutes=31), 30)


def test_only_a_commander_escalates_and_only_a_human_closes_an_escalation():
    ledger = DecisionLedger()
    commander, operator = Actor(ActorKind.HUMAN, "u", Role.CHI_HUY), Actor(ActorKind.HUMAN, "v", Role.TRUC_XA)
    for actor in (SYSTEM, operator):
        with pytest.raises(TransitionError, match="I4"):
            transition(_inc(S.TRIAGED), S.ESCALATED, actor=actor, ledger=ledger, reason="x")
    inc = _inc(S.TRIAGED)
    transition(inc, S.ESCALATED, actor=commander, ledger=ledger, reason="cần ca nô của tỉnh")
    with pytest.raises(TransitionError):
        transition(inc, S.RESOLVED, actor=SYSTEM, ledger=ledger, reason="x")
    transition(inc, S.PROPOSED, actor=SYSTEM, ledger=ledger, reason="có đội xã rảnh")  # vẫn đề xuất được
    closed = _inc(S.ESCALATED)
    transition(closed, S.RESOLVED, actor=operator, ledger=ledger, reason="gọi lại: đã an toàn")
    assert closed.state == S.RESOLVED


def test_i5_stale_only_for_relative_reports():
    from cuunan.domain.enums import Channel, Hazard, ResultSource
    from cuunan.domain.models import ExtractedRequest

    req = ExtractedRequest(
        report_id="m1",
        channel=Channel.ZALO,
        received_at=T0,
        hazards=[Hazard.NUOC_DANG],
        location=Location(),
        extraction_confidence=0.6,
        source=ResultSource.RULES,
        model_version="t",
        reporter_is_victim=False,
    )
    inc = _inc(S.TRIAGED, requests=[req])
    assert should_go_stale(inc, T0 + timedelta(hours=7), 6.0)
    inc.requests = [req.model_copy(update={"reporter_is_victim": True})]
    assert not should_go_stale(inc, T0 + timedelta(hours=7), 6.0)


def test_i5_never_takes_a_p1_out_of_the_queue():
    """Rà soát r4: P1 chỉ do người thân báo, quá X giờ, từng bị tick chuyển STALE và rơi khỏi đề xuất điều đội.
    P1 không tự sang STALE: nó ở lại hàng chờ, I4 vẫn cảnh báo; chỉ người mới đóng hay hạ nó."""
    from cuunan.domain.enums import Channel, Hazard, ResultSource
    from cuunan.domain.models import ExtractedRequest

    req = ExtractedRequest(
        report_id="m1",
        channel=Channel.ZALO,
        received_at=T0,
        hazards=[Hazard.MAC_KET],
        location=Location(),
        extraction_confidence=0.6,
        source=ResultSource.RULES,
        model_version="t",
        reporter_is_victim=False,
    )
    inc = _inc(S.TRIAGED, requests=[req], triage=_p1())
    assert not should_go_stale(inc, T0 + timedelta(hours=7), 6.0)
    assert p1_overdue(inc, T0 + timedelta(hours=7), 30)

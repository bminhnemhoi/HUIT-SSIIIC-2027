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


# --- F01 T006 (AC-F01-10, phần hàm chuyển): chỉ người chỉ huy được đưa sự vụ vào ESCALATED.
@pytest.mark.xfail(
    strict=True,
    reason="chờ F01 T009, T010 (Vai B, nhánh fix/gd0-an-toan): check_invariants chưa chặn tác nhân khác chỉ huy",
)
def test_only_commander_escalates():
    not_commanders = [
        SYSTEM,
        Actor(ActorKind.MODEL, "mo-hinh"),
        Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA),
    ]
    for actor in not_commanders:
        inc = _inc(S.TRIAGED, triage=_p1())
        with pytest.raises(TransitionError):
            transition(inc, S.ESCALATED, actor=actor, ledger=DecisionLedger(), reason="thiếu đội")
        assert inc.state == S.TRIAGED
    inc = _inc(S.TRIAGED, triage=_p1())
    commander = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
    transition(inc, S.ESCALATED, actor=commander, ledger=DecisionLedger(), reason="đề nghị cấp trên hỗ trợ")
    assert inc.state == S.ESCALATED


# --- F01 T020 (AC-F01-14): hàm thuần keep_p1_floor theo bảng quyết định ở data-model.md mục 2.4.
def _triage(category: Priority, **kw) -> TriageDecision:
    base = {
        "incident_id": "i",
        "urgency": 40.0,
        "credibility": 0.3,
        "actionability": 0.6,
        "criteria": {"W": 0.2, "L": 0.0},
        "category": category,
        "abstained": category == Priority.CHO_NGUOI_DUYET,
        "rule_hits": [],
        "rationale_vi": "nước đang rút",
        "evidence_ids": ["e-moi"],
        "ruleset_version": "r",
        "model_version": "m",
    }
    return TriageDecision(**{**base, **kw})


@pytest.mark.xfail(
    strict=True, reason="chờ F01 T022 (Vai B, nhánh fix/gd0-an-toan): chưa có hàm keep_p1_floor"
)
def test_keep_p1_floor_unit():
    from cuunan.domain.state_machine import keep_p1_floor  # type: ignore[attr-defined]

    p1, p2, p3 = _p1(), _triage(Priority.P2), _triage(Priority.P3)
    # Không có quyết định cũ, hoặc quyết định cũ không phải P1: giữ quyết định mới.
    assert keep_p1_floor(None, p2) == (p2, False)
    assert keep_p1_floor(p2, p3) == (p3, False)
    # Quyết định mới vẫn là P1.
    assert keep_p1_floor(p1, p1) == (p1, False)
    # Người đã quyết hạ mức (qua POL-001): không giữ sàn.
    human = _triage(Priority.P2, decided_by=ActorKind.HUMAN, override_reason="gọi lại: đã sơ tán")
    assert keep_p1_floor(p1, human) == (human, False)
    # Hệ thống đề xuất hạ mức: giữ P1 và luật tính mạng cũ, nhận số đo mới, ghi câu đề xuất.
    for proposed, label in ((p2, "P2"), (p3, "P3"), (_triage(Priority.CHO_NGUOI_DUYET), "CHO_NGUOI_DUYET")):
        kept, flag = keep_p1_floor(p1, proposed)
        assert flag is True
        assert kept.category == Priority.P1
        assert kept.rule_hits == p1.rule_hits
        assert kept.urgency == proposed.urgency
        assert kept.credibility == proposed.credibility
        assert kept.criteria == proposed.criteria
        assert kept.evidence_ids == proposed.evidence_ids
        assert f"Hệ thống đề xuất hạ mức xuống {label}, chờ người quyết." in kept.rationale_vi
        TriageDecision.model_validate(kept.model_dump())
    assert p1.urgency == 90  # quyết định cũ không bị sửa tại chỗ

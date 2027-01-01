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
    # người ghi kết quả gọi lại (bảng tác nhân, dòng 6)
    caller = Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA)
    with pytest.raises(TransitionError, match="I2"):
        transition(inc, S.CONFIRMED, actor=caller, ledger=ledger, reason="x")
    inc.evidence = [
        EvidenceItem(
            type=EvidenceType.GOI_LAI, detail="x", source="y", at=T0, callback_result=CallbackResult.XAC_NHAN
        )
    ]
    transition(inc, S.CONFIRMED, actor=caller, ledger=ledger, reason="gọi lại")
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


def test_i4_p1_overdue(settings):
    t = settings.p1_escalation_minutes  # Vai A chốt 30 phút (research.md R-07); kiểm thử không ghi số cứng
    inc = _inc(S.TRIAGED, triage=_p1())
    assert not p1_overdue(inc, T0 + timedelta(minutes=t - 1), t)
    assert p1_overdue(inc, T0 + timedelta(minutes=t + 1), t)
    assigned = inc.model_copy(
        update={"state": S.ASSIGNED}
    )  # dựng dữ liệu, không phải chuyển trạng thái (AG5)
    assert not p1_overdue(assigned, T0 + timedelta(minutes=10 * t), t)


@pytest.mark.parametrize("category", [c for c in Priority if c != Priority.P1])
def test_i4_only_p1_is_ever_overdue(settings, category):
    """Chỉ P1 mới báo quá hạn: báo cả P2, P3 thì cảnh báo thật chìm giữa cảnh báo thừa."""
    late = T0 + timedelta(days=1)
    lower = _inc(S.TRIAGED, triage=_p1().model_copy(update={"category": category}))
    assert not p1_overdue(lower, late, settings.p1_escalation_minutes)
    assert not p1_overdue(_inc(S.TRIAGED), late, settings.p1_escalation_minutes)  # chưa xếp mức


def test_transition_moves_the_update_time_and_never_back():
    """Giờ cập nhật quyết định khi nào tin cũ hết hạn (I5); đồng hồ máy chủ bị chỉnh lùi thì nó đứng yên."""
    inc, ledger, later = _inc(S.TRIAGED), DecisionLedger(), T0 + timedelta(minutes=5)
    transition(inc, S.STALE, actor=SYSTEM, ledger=ledger, reason="x", at=later)
    assert inc.last_update_at == later
    transition(inc, S.TRIAGED, actor=SYSTEM, ledger=ledger, reason="x", at=T0)
    assert inc.last_update_at == later


def test_i4_escalated_p1_is_still_without_a_team(settings):
    # Đề nghị cấp trên hỗ trợ chưa phải là có đội: P1 ở ESCALATED vẫn tính quá hạn.
    t = settings.p1_escalation_minutes
    inc = _inc(S.ESCALATED, triage=_p1())
    assert p1_overdue(inc, T0 + timedelta(minutes=t + 1), t)


def test_i4_a_p1_a_human_rejected_is_not_overdue(settings):
    """Rà soát r6: người trực đã bác bỏ P1 thì không cảnh báo quá hạn (báo cáo nhanh cũng đếm 0); tin mới mâu thuẫn
    mở lại sự vụ về TRIAGED (I6) thì nó lại tính quá hạn."""
    t = settings.p1_escalation_minutes
    inc = _inc(S.REJECTED, triage=_p1())
    assert not p1_overdue(inc, T0 + timedelta(minutes=t + 1), t)
    reopened = inc.model_copy(update={"state": S.TRIAGED})
    assert p1_overdue(reopened, T0 + timedelta(minutes=t + 1), t)


def test_only_a_commander_escalates_and_only_a_human_closes_an_escalation():
    ledger = DecisionLedger()
    commander, operator = Actor(ActorKind.HUMAN, "u", Role.CHI_HUY), Actor(ActorKind.HUMAN, "v", Role.TRUC_XA)
    # F01 T006: mô hình ngôn ngữ cũng bị từ chối với mã I4, kể cả khi mang vai chỉ huy (vai không thay được con người)
    model, model_as_chief = Actor(ActorKind.MODEL, "llm"), Actor(ActorKind.MODEL, "llm", Role.CHI_HUY)
    for actor in (SYSTEM, operator, model, model_as_chief):
        with pytest.raises(TransitionError, match=r"^I4"):
            transition(_inc(S.TRIAGED), S.ESCALATED, actor=actor, ledger=ledger, reason="x")
    assert len(ledger) == 0  # bị từ chối thì không có bản ghi chuyển trạng thái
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


# --- F01 T006 (AC-F01-10, phần hàm chuyển): chỉ người chỉ huy được đưa sự vụ vào ESCALATED. #46 thêm bất biến I4 vào
# check_invariants nên kiểm thử chạy thường (trước đây xfail strict chờ F01 T009, T010).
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


# --- F01 T020, T022 (AC-F01-14, AC-F18-06): sàn P1 là hàm thuần keep_p1_floor của lõi miền (data-model 2.4), kiểm ở
# test_keep_p1_floor_unit cuối tệp. CommandCenter._retriage gọi nó; ở mức luồng sàn P1 còn được khóa ở
# test_center_flow::test_system_retriage_cannot_downgrade_p1, test_human_review (F13 T008, T009) và test_p1_floor.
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


# ------------------------------------------------------------------ F01 T004, T005: chỉ hàm chuyển đổi trạng thái
def test_triaged_to_assigned_rejected_without_ledger_entry():
    """AC-F01-01: TRIAGED sang ASSIGNED không có trong bảng chuyển; bị từ chối và nhật ký không dài thêm."""
    inc = _inc(S.TRIAGED)
    ledger = DecisionLedger()
    with pytest.raises(TransitionError, match="không được chuyển"):
        transition(
            inc,
            S.ASSIGNED,
            actor=Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY),
            ledger=ledger,
            reason="x",
        )
    assert inc.state == S.TRIAGED
    assert len(ledger) == 0


def _state_assignments() -> list[str]:
    """Mọi phép gán thuộc tính ``state`` trong mã nghiệp vụ, trừ trong ``domain/state_machine.py``."""
    import ast
    from pathlib import Path

    import cuunan

    root = Path(cuunan.__file__).parent
    found = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        if rel == "domain/state_machine.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            targets = []
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, ast.AugAssign | ast.AnnAssign):
                targets = [node.target]
            for t in targets:
                if isinstance(t, ast.Attribute) and t.attr == "state":
                    found.append(f"{rel}:{node.lineno}")
    return found


def test_no_direct_state_assignment_outside_state_machine():
    """AC-F01-09: không bước nào tự đặt trạng thái; mọi thay đổi đi qua transition() và có bản ghi."""
    assert _state_assignments() == []


# ------------------------------------------------------------------ F01 T034, T035: AG5 lúc chạy, ghi nhật ký nguyên tử
def test_direct_state_assignment_raises():
    """AC-F01-23: gán thẳng trạng thái ngoài hàm chuyển bị từ chối lúc chạy; trạng thái không đổi."""
    inc = _inc(S.TRIAGED)
    with pytest.raises(AttributeError, match=r"^AG5: chỉ hàm chuyển trung tâm được đổi trạng thái"):
        inc.state = S.ASSIGNED
    assert inc.state == S.TRIAGED
    reloaded = Incident.model_validate(inc.model_dump(mode="json"))  # nạp lại từ kho vẫn được
    assert reloaded.state == S.TRIAGED
    transition(reloaded, S.PROPOSED, actor=SYSTEM, ledger=DecisionLedger(), reason="đề xuất")
    assert reloaded.state == S.PROPOSED


class _BrokenLedger(DecisionLedger):
    def append(self, **kwargs):  # type: ignore[override]
        raise OSError("đĩa đầy")


def test_failed_ledger_append_keeps_state():
    """AC-F01-24: kho nhật ký báo lỗi khi ghi thì trạng thái và thời điểm cập nhật giữ nguyên, lỗi lên bên gọi."""
    inc = _inc(S.TRIAGED)
    before = (inc.state, inc.last_update_at)
    with pytest.raises(OSError, match="đĩa đầy"):
        transition(
            inc,
            S.PROPOSED,
            actor=SYSTEM,
            ledger=_BrokenLedger(),
            reason="đề xuất",
            at=T0 + timedelta(hours=1),
        )
    assert (inc.state, inc.last_update_at) == before


# ------------------------------------------------------------------ F01 T033: bảng tác nhân được phép (AC-F01-22)
# Bản sao độc lập của data-model.md mục 2.1, cột "GĐ1: tác nhân được phép". "sys": hệ thống; "any": người mọi vai trò;
# còn lại là tập vai của người. Mô hình không có ở dòng nào.
_ANY, _SYS = "any", "sys"
_DESK, _FIELD = {Role.TRUC_XA, Role.CHI_HUY}, {Role.DOI_TRUONG, Role.CHI_HUY}
_CMD = {Role.CHI_HUY}
ACTOR_TABLE: dict[tuple[IncidentState, IncidentState], set] = {
    (S.RECEIVED, S.NORMALISED): {_SYS},
    (S.NORMALISED, S.NEED_INFO): {_SYS},
    (S.NEED_INFO, S.NORMALISED): {_SYS, _ANY},
    (S.NORMALISED, S.CLUSTERED): {_SYS, _ANY},
    (S.CLUSTERED, S.UNCONFIRMED): {_SYS, _ANY},
    (S.UNCONFIRMED, S.CONFIRMED): {_ANY},
    (S.UNCONFIRMED, S.TRIAGED): {_SYS, _ANY},
    (S.CONFIRMED, S.TRIAGED): {_SYS},
    (S.TRIAGED, S.REVIEW): {_SYS, _ANY},
    (S.REVIEW, S.TRIAGED): {_ANY},
    (S.REVIEW, S.REJECTED): _DESK,
    (S.TRIAGED, S.PROPOSED): {_SYS},
    (S.PROPOSED, S.ASSIGNED): _CMD,
    (S.PROPOSED, S.TRIAGED): _CMD,
    (S.ASSIGNED, S.EN_ROUTE): _FIELD,
    (S.EN_ROUTE, S.RESOLVED): _FIELD,
    (S.EN_ROUTE, S.BLOCKED): _FIELD,
    (S.BLOCKED, S.TRIAGED): {_SYS, _ANY},
    (S.TRIAGED, S.ESCALATED): _CMD,
    (S.ESCALATED, S.ASSIGNED): _CMD,
    (S.TRIAGED, S.STALE): {_SYS, _ANY},
    (S.STALE, S.TRIAGED): {_SYS, _ANY},
    (S.STALE, S.RESOLVED): {_ANY},
    (S.REJECTED, S.TRIAGED): {_SYS},
    (S.ESCALATED, S.PROPOSED): {_SYS},
    (S.ESCALATED, S.RESOLVED): {_ANY},
    (S.ESCALATED, S.TRIAGED): _CMD,  # T036 (D3, bảng 2.1b): người chỉ huy trả sự vụ về hàng chờ xã
    (S.ASSIGNED, S.TRIAGED): _CMD,  # T058 (bảng 2.1b): người chỉ huy thu hồi lệnh giao đội, có lý do
}
ACTOR_FORMS = {
    "he-thong": SYSTEM,
    "mo-hinh": Actor(ActorKind.MODEL, "llm"),
    "mo-hinh-xung-chi-huy": Actor(ActorKind.MODEL, "llm", Role.CHI_HUY),
    "truc_xa": Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA),
    "chi_huy": Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY),
    "doi_truong": Actor(ActorKind.HUMAN, "doi-c", Role.DOI_TRUONG),
    "quan_tri": Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI),
}


def _allowed_by_table(pair, actor: Actor) -> bool:
    rows = ACTOR_TABLE[pair]
    if actor.kind == ActorKind.SYSTEM:
        return _SYS in rows
    if actor.kind != ActorKind.HUMAN:
        return False
    return _ANY in rows or actor.role in rows


def test_actor_table_covers_every_transition():
    assert set(ACTOR_TABLE) == {(a, b) for a, nexts in ALLOWED.items() for b in nexts}


@pytest.mark.parametrize("form", sorted(ACTOR_FORMS))
@pytest.mark.parametrize(
    "pair", sorted(ACTOR_TABLE, key=lambda p: (p[0].value, p[1].value)), ids=lambda p: f"{p[0]}->{p[1]}"
)
def test_actor_matrix(pair, form):
    """AC-F01-22: mọi cặp (chuyển, tác nhân): chỉ cặp có trong bảng thành công, và thành công thì có đúng một bản ghi."""
    src, dst = pair
    actor = ACTOR_FORMS[form]
    inc = _inc(
        src, evidence=[_callback_ok()]
    )  # có bằng chứng gọi lại để I2 không che kết quả của bảng tác nhân
    ledger = DecisionLedger()
    if _allowed_by_table(pair, actor):
        transition(inc, dst, actor=actor, ledger=ledger, reason="kiểm bảng tác nhân")
        assert (inc.state, len(ledger)) == (dst, 1)
    else:
        with pytest.raises(TransitionError):
            transition(inc, dst, actor=actor, ledger=ledger, reason="kiểm bảng tác nhân")
        assert (inc.state, len(ledger)) == (src, 0)


def _callback_ok() -> EvidenceItem:
    return EvidenceItem(
        type=EvidenceType.GOI_LAI, detail="x", source="y", at=T0, callback_result=CallbackResult.XAC_NHAN
    )


# ------------------------------------------------------------------ F01 T032: lối ra của ESCALATED (AC-F01-21)
def test_escalated_has_human_exits():
    """Người chỉ huy trả sự vụ về hàng chờ xã (TRIAGED); người xác nhận an toàn thì đóng (RESOLVED); hệ thống thì không."""
    commander = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
    back, ledger = _inc(S.ESCALATED), DecisionLedger()
    with pytest.raises(TransitionError):
        transition(back, S.TRIAGED, actor=SYSTEM, ledger=ledger, reason="tự trả về")
    with pytest.raises(TransitionError):
        transition(
            back, S.TRIAGED, actor=Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA), ledger=ledger, reason="x"
        )
    transition(back, S.TRIAGED, actor=commander, ledger=ledger, reason="xã đã có đội rảnh")
    assert back.state == S.TRIAGED
    assert p1_overdue(
        back.model_copy(update={"triage": _p1()}), T0 + timedelta(minutes=31), 30
    )  # lại vào hàng chờ

    closed = _inc(S.ESCALATED)
    with pytest.raises(TransitionError):
        transition(closed, S.RESOLVED, actor=SYSTEM, ledger=ledger, reason="tự đóng")
    transition(
        closed,
        S.RESOLVED,
        actor=Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA),
        ledger=ledger,
        reason="an toàn",
    )
    assert closed.state == S.RESOLVED
    assert [e.action for e in ledger] == ["STATE:ESCALATED->TRIAGED", "STATE:ESCALATED->RESOLVED"]


# ------------------------------------------------------------------ F01 T055: thu hồi lệnh giao đội (AC-F01-30)
def test_commander_revokes_assignment_with_reason():
    """Chỉ người chỉ huy, có lý do: ASSIGNED → TRIAGED với đúng một bản ghi. Mọi trường hợp khác bị từ chối với mã I1,
    không bản ghi, sự vụ giữ nguyên. Đội đã bấm Nhận (EN_ROUTE) thì không thu hồi được bằng chuyển này."""
    commander = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
    inc, ledger = _inc(S.ASSIGNED), DecisionLedger()
    for form, actor in ACTOR_FORMS.items():
        if form == "chi_huy":
            continue
        with pytest.raises(TransitionError, match=r"^I1: "):
            transition(inc, S.TRIAGED, actor=actor, ledger=ledger, reason="đội im lặng")
    for blank in ("", "   ", "\u200b\u200b", "\u2060 \ufeff"):
        with pytest.raises(TransitionError, match=r"^I1: .*lý do"):
            transition(inc, S.TRIAGED, actor=commander, ledger=ledger, reason=blank)
    assert (inc.state, len(ledger)) == (S.ASSIGNED, 0)

    transition(inc, S.TRIAGED, actor=commander, ledger=ledger, reason="gọi đội ba lần không ai nghe")
    [entry] = list(ledger)
    assert inc.state == S.TRIAGED
    assert (entry.action, entry.actor_id, entry.approver_id) == (
        "STATE:ASSIGNED->TRIAGED",
        "chi-huy-a",
        "chi-huy-a",
    )
    assert entry.payload == {"reason": "gọi đội ba lần không ai nghe", "role": "chi_huy"}

    moving = _inc(S.EN_ROUTE)
    with pytest.raises(TransitionError, match="không được chuyển"):
        transition(moving, S.TRIAGED, actor=commander, ledger=ledger, reason="đội im lặng")
    assert (moving.state, len(ledger)) == (S.EN_ROUTE, 1)


def test_keep_p1_floor_unit():
    """F01 T020 (AC-F01-14, data-model mục 2.4): sàn P1 là hàm thuần của lõi miền, ra ``(quyết định, có giữ không)``."""
    from cuunan.domain.state_machine import P1_HOLD_VI, keep_p1_floor

    p1 = _p1()
    # Bốn dòng đầu của bảng: không giữ, trả nguyên quyết định mới.
    for old, new in (
        (None, _triage(Priority.P2)),
        (_triage(Priority.P2), _triage(Priority.P3)),
        (p1, _triage(Priority.P1, rule_hits=["R_TINH_MANG_Y"])),
        (
            p1,
            _triage(Priority.P2).model_copy(
                update={"decided_by": ActorKind.HUMAN, "override_reason": "gọi lại"}
            ),
        ),
    ):
        decision, kept = keep_p1_floor(old, new)
        assert kept is False
        assert decision is new
    # Dòng cuối: hệ thống đề xuất hạ mức. Giữ P1 và luật tính mạng cũ, nhận số đo mới, ghi câu đề xuất và mức tính lại.
    for proposed, shown in (
        (_triage(Priority.P2), "P2"),
        (_triage(Priority.P3, rule_hits=["R_BAO_DA_AN_TOAN"]), "P3"),
        (_triage(Priority.CHO_NGUOI_DUYET), "chờ người duyệt"),
    ):
        held, kept = keep_p1_floor(p1, proposed)
        assert kept is True
        assert held.category == Priority.P1
        assert not held.abstained
        assert held.decided_by == ActorKind.SYSTEM
        assert held.rule_hits == [*p1.rule_hits, *proposed.rule_hits]
        assert held.urgency == proposed.urgency
        assert held.credibility == proposed.credibility
        assert held.actionability == proposed.actionability
        assert held.criteria == proposed.criteria
        assert held.evidence_ids == proposed.evidence_ids
        assert P1_HOLD_VI == "hệ thống đề xuất hạ mức, chờ người quyết"
        assert P1_HOLD_VI in held.rationale_vi
        assert f"tính lại ra {shown}" in held.rationale_vi
        assert held.rationale_vi.endswith(proposed.rationale_vi)
        TriageDecision.model_validate(held.model_dump())
    # P1 do người đặt: giữ cả người đã quyết và lý do của người.
    by_human = p1.model_copy(update={"decided_by": ActorKind.HUMAN, "override_reason": "gọi lại: còn kẹt"})
    held, kept = keep_p1_floor(by_human, _triage(Priority.P3))
    assert kept is True
    assert held.category == Priority.P1
    assert held.decided_by == ActorKind.HUMAN
    assert "người trực đã quyết: gọi lại: còn kẹt" in held.rationale_vi
    assert p1.urgency == 90  # quyết định cũ không bị sửa tại chỗ


def test_keep_p1_floor_rejects_an_invalid_copy():
    """Bản sao quyết định được kiểm lại bằng model_validate (T022): lý do cộng câu giữ P1 quá 800 ký tự thì bị cắt."""
    from cuunan.domain.state_machine import keep_p1_floor

    long_reason = "x" * 790  # cộng câu giữ P1 thì quá 800
    held, kept = keep_p1_floor(_p1(), _triage(Priority.P3, rationale_vi=long_reason))
    assert kept is True
    assert len(held.rationale_vi) <= 800
    TriageDecision.model_validate(held.model_dump())


def test_a_clock_that_steps_back_keeps_the_incident_valid():
    """Máy chủ chỉnh giờ lùi giữa lúc nhận tin và lúc xử lý: sự vụ vẫn hợp lệ, nhật ký vẫn ghi giờ thật của đồng hồ."""
    inc, ledger = _inc(), DecisionLedger()
    transition(inc, S.TRIAGED, actor=SYSTEM, ledger=ledger, reason="xếp mức", at=T0 - timedelta(seconds=2))
    assert inc.last_update_at == T0
    Incident.model_validate(inc.model_dump())
    assert ledger.last().at == T0 - timedelta(seconds=2)

"""F35 T067, F24 T035: "nhận trách nhiệm" và TTO, trên nhật ký do LỆNH THẬT của sản phẩm ghi ra.

Bản đầu của phép đo dùng tên hành động mà sản phẩm không ghi (``REVIEW``, ``TEAM:UPDATE``) nên duyệt phương án và đội bấm
Nhận không được tính. Vì vậy ở đây không có bản ghi nào dựng tay: mỗi mốc là một lệnh của ``CommandCenter`` trên đồng
hồ giả, và số mong đợi là phép trừ hai giờ bấm.
"""

from __future__ import annotations

import threading
from dataclasses import replace
from datetime import timedelta

import pytest

from cuunan.domain.enums import CallbackResult, Channel, Priority
from cuunan.domain.enums import IncidentState as S
from cuunan.drills.ownership import (
    PAUSED_VI,
    PLAN_APPROVED,
    REVIEWED,
    SEEKED_VI,
    TEAM_ACCEPTED,
    ownership_kind,
    read_cases,
    read_rows,
    time_to_ownership,
)
from cuunan.replay.runner import ReplayRunner
from cuunan.service import CommandCenter, PlanDecision, ReviewDecision
from tests.test_center_flow import FLAG_A, FLAG_B, MSG_A, RESHARE
from tests.test_human_review import PHU_HIEP
from tests.test_replay_control import CHI_HUY, scenario
from tests.test_replay_rehearsal import FakeMono, wait_until


def _cases(center):
    return read_cases(read_rows(center.ledger))


def _case(center, incident_id):
    return _cases(center).cases[incident_id]


@pytest.mark.parametrize(
    "decision",
    [
        ReviewDecision(action="giu_muc", reason="gọi lại: đúng như máy xếp", priority=Priority.P2),
        ReviewDecision(action="doi_muc", reason="gọi lại: có cụ già kẹt", priority=Priority.P1),
        ReviewDecision(action="bac_bo", reason="gọi lại: tin chia sẻ cũ, không có ai kẹt"),
    ],
    ids=["giu", "doi", "bac_bo"],
)
def test_a_review_decision_gives_an_owner_but_a_callback_does_not(center, clock, operator, decision):
    a = center.ingest(RESHARE, Channel.ZALO, phone="0900000501")
    clock.advance(seconds=40)
    center.record_callback(a.incident_id, CallbackResult.SAI_THONG_TIN, "nghe máy, nói không rõ", operator)
    assert center.incident(a.incident_id).state == S.REVIEW
    assert _case(center, a.incident_id).owner is None  # gọi lại chưa phải là nhận trách nhiệm
    clock.advance(seconds=50)
    center.review(a.incident_id, decision, operator)
    case = _case(center, a.incident_id)
    assert case.owner is not None
    assert case.owner.kind == REVIEWED
    assert case.owner.row.actor_id == operator.actor_id
    assert case.tto_s == 90.0  # 40 + 50
    if decision.priority is not None:
        assert case.level_at_owner == decision.priority.value


def test_plan_approval_then_team_accept(center, clock, commander, team_lead):
    a = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(seconds=100)
    plan = center.propose_dispatch(commander)
    assert _case(center, a.incident_id).owner is None  # đề xuất của máy không phải là người nhận
    clock.advance(seconds=25)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    clock.advance(seconds=30)
    center.team_update(center.incident(a.incident_id).assigned_team_id, a.incident_id, "nhan", team_lead)

    rows = read_rows(center.ledger)
    case = read_cases(rows).cases[a.incident_id]
    assert case.owner is not None
    assert (case.owner.kind, case.owner.row.actor_id) == (PLAN_APPROVED, commander.actor_id)
    assert case.tto_s == 125.0
    # Lần duyệt không gắn vào sự vụ (PLAN:DA_DUYET) và bản ghi từng sự vụ nói cùng một điều
    (decided,) = [r for r in rows if r.action == "PLAN:DA_DUYET"]
    assert list(decided.payload["approved"]) == [a.incident_id]
    assert decided.at == case.owner.row.at
    # Đội bấm Nhận cũng là nhận trách nhiệm: bỏ lần duyệt ra khỏi cùng nhật ký đó thì đội là người nhận đầu tiên
    without_approval = [r for r in rows if ownership_kind(r) != PLAN_APPROVED]
    accepted = read_cases(without_approval).cases[a.incident_id]
    assert accepted.owner is not None
    assert (accepted.owner.kind, accepted.owner.row.actor_id) == (TEAM_ACCEPTED, team_lead.actor_id)
    assert accepted.tto_s == 155.0


def test_a_recall_keeps_the_first_owner_and_the_time_to_ownership(center, clock, commander):
    """Chỉ huy thu hồi lệnh (F01 T058): người nhận trách nhiệm vẫn là lần duyệt đầu tiên, lần giao lại không tính lại giờ."""
    a = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(seconds=100)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    before = _case(center, a.incident_id)
    clock.advance(minutes=11)
    center.tick()
    center.recall.recall(a.incident_id, "đội không trả lời bộ đàm", commander)
    recalled = _case(center, a.incident_id)
    assert (recalled.owner, recalled.tto_s) == (before.owner, 100.0)
    clock.advance(minutes=1)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    again = _case(center, a.incident_id)
    assert (again.owner, again.tto_s) == (before.owner, 100.0)


def test_an_incident_left_out_of_the_approval_has_no_owner(center, clock, commander):
    a = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch(commander)
    clock.advance(seconds=30)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[], note="chờ thêm tin"), commander)
    assert _case(center, a.incident_id).owner is None


def test_blind_final_level_is_a_review_decision(settings, clock, operator):
    center = CommandCenter(
        settings.model_copy(update={"blind_assessment": True}), use_configured_client=False, clock=clock
    )
    a = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(seconds=15)
    center.blind.assess(a.incident_id, Priority.P1, operator)
    assert _case(center, a.incident_id).owner is None  # mới chấm độc lập, chưa chốt
    clock.advance(seconds=5)
    center.blind.finalize(a.incident_id, "own", "", operator)
    case = _case(center, a.incident_id)
    assert case.owner is not None
    assert (case.owner.kind, case.tto_s, case.level_at_owner) == (REVIEWED, 20.0, "P1")


def test_the_clock_starts_at_the_first_message_of_the_incident(center, clock, operator):
    """Tin đầu tính theo các tin thuộc sự vụ lúc có người nhận: gộp tay kéo mốc về tin sớm hơn, tách thì trả lại."""
    d = center.ingest(FLAG_A, Channel.ZALO, phone="0900000331")
    clock.advance(seconds=60)
    e = center.ingest(FLAG_B, Channel.ZALO, phone="0900000331")
    assert d.incident_id != e.incident_id
    clock.advance(seconds=10)
    center.merge_incidents(e.incident_id, d.incident_id, "gọi lại: cùng một hộ", operator)
    after_merge = _cases(center)
    assert set(after_merge.cases) == {e.incident_id}  # sự vụ bị gộp không còn là một ca riêng
    kept = after_merge.cases[e.incident_id]
    assert kept.messages == [d.msg_id, e.msg_id]
    assert kept.owner is None  # đóng sự vụ bị gộp là một phần của lệnh gộp, không phải duyệt sự vụ giữ lại
    clock.advance(seconds=20)
    center.set_priority(e.incident_id, Priority.P2, "gọi lại: đã lên nhà kiên cố", operator)
    assert (
        _case(center, e.incident_id).tto_s == 90.0
    )  # 60 + 10 + 20: từ tin của sự vụ bị gộp, không phải từ tin sau

    clock.advance(seconds=30)
    out = center.split_report(e.incident_id, d.msg_id, "gọi lại: hai hộ khác nhau", operator)
    new = out["new"]["incident_id"]
    split = _cases(center)
    assert split.message_incident == center.store.msg_to_incident
    assert split.cases[new].messages == [d.msg_id]
    assert split.cases[new].owner is None  # sự vụ tách ra chưa ai nhận
    pair = frozenset((d.msg_id, e.msg_id))
    assert after_merge.pair_changed_by[pair].action == "MANUAL_MERGE"
    assert split.pair_changed_by[pair].action == "SPLIT"
    assert split.absorbed_into == {d.incident_id: e.incident_id}
    assert {i: c.last_state for i, c in split.cases.items()} == {
        i: center.incident(i).state.value for i in split.cases
    }


def test_summary_counts_unowned_and_uses_hand_computed_quantiles(center, clock, operator):
    one = center.ingest(MSG_A, Channel.ZALO).incident_id
    other = center.ingest(PHU_HIEP, Channel.ZALO).incident_id
    left = center.ingest(
        "nhà ở xã Hòa Phong huyện Tây Hòa Phú Yên, nước ngoài sân, cần nước uống", Channel.ZALO
    ).incident_id
    assert len({one, other, left}) == 3
    clock.advance(seconds=100)
    center.set_priority(one, Priority.P1, "gọi lại: đúng", operator)
    clock.advance(seconds=200)
    center.set_priority(other, Priority.P1, "gọi lại: cụ già kẹt", operator)
    out = time_to_ownership(_cases(center).cases.values())
    assert (out["n"], out["unowned"], out["unowned_incidents"]) == (2, 1, [left])
    p1 = out["by_priority"]["P1"]
    # Hai giá trị 100 và 300: trung vị 200, p90 nội suy 100 + 0,9 × 200 = 280
    assert (p1["n"], p1["median_s"], p1["p90_s"], p1["unowned"]) == (2, 200.0, 280.0, 0)
    unowned_level = center.incident(left).triage.category.value
    assert out["by_priority"][unowned_level] == {
        "n": 0,
        "median_s": None,
        "p90_s": None,
        "unowned": 1,
        "not_computable": 0,
    }
    assert out["first_owner_by"] == {REVIEWED: 2, PLAN_APPROVED: 0, TEAM_ACCEPTED: 0}


@pytest.fixture
def playing(center, data_dir):
    """Buổi phát thật với đồng hồ thực giả: ``start(offsets)`` trả (trình phát, đồng hồ thực, kịch bản)."""
    runners = []

    def start(offsets, speed=60.0):
        mono, sc = FakeMono(), scenario(data_dir, offsets)
        runner = ReplayRunner(center, monotonic=mono, stop_timeout_s=2.0)
        runners.append(runner)
        runner.start(sc, speed=speed, requested_by=CHI_HUY)
        assert wait_until(lambda: runner.status.sent == 1)
        return runner, mono, sc

    yield start
    for r in runners:
        r.stop()


def _take(center):
    (iid,) = center.store.incidents
    center.set_priority(iid, Priority.P1, "gọi lại: đúng", CHI_HUY)
    return _case(center, iid)


def test_tto_between_two_messages_of_a_replay(center, playing):
    _, mono, _ = playing([0, 6000])
    mono.advance(3)
    assert _take(center).tto_s == 180.0  # 3 giây thật ở 60x


@pytest.mark.parametrize("take_during_pause", [True, False])
def test_a_case_that_spans_a_pause_is_not_computable(center, playing, take_during_pause):
    runner, mono, _ = playing([0, 6000])
    mono.advance(1)
    runner.pause(CHI_HUY)
    mono.advance(500)  # người trực vẫn làm việc, đồng hồ kịch bản đứng
    if not take_during_pause:
        runner.resume(CHI_HUY)
    case = _take(center)
    assert case.owner is not None
    assert (case.tto_s, case.not_computable) == (None, PAUSED_VI)
    out = time_to_ownership([case])
    assert (out["n"], out["unowned"], out["not_computable"], out["median_s"]) == (0, 0, 1, None)


def test_a_pause_after_the_owner_changes_nothing(center, playing):
    runner, mono, _ = playing([0, 6000])
    mono.advance(1)
    _take(center)
    runner.pause(CHI_HUY)
    runner.resume(CHI_HUY)
    (case,) = _cases(center).cases.values()
    assert (case.tto_s, case.not_computable) == (60.0, None)


def test_a_case_that_spans_a_seek_is_not_computable(center, playing):
    runner, mono, sc = playing([0, 600, 6000])  # tin 2 được tiêm bù khi tua
    runner.seek(sc.base_time + timedelta(seconds=3000), CHI_HUY)
    assert wait_until(lambda: any(e.action == "REPLAY:TUA" for e in center.ledger))
    mono.advance(2)
    case = _take(center)
    assert (case.tto_s, case.not_computable) == (None, SEEKED_VI)


def test_an_action_during_a_seek_is_not_computable(center, playing, monkeypatch):
    """Bản ghi ``REPLAY:TUA`` chỉ được ghi khi tiêm bù xong: thao tác giữa chừng cũng nằm trong đoạn tua."""
    runner, _, sc = playing([0, 600, 1200, 6000])
    (first,) = center.store.incidents
    real, held, go = center.ingest, threading.Event(), threading.Event()

    def gate(*args, source_ref=None, **kwargs):
        if source_ref == sc.messages[2].msg_id:
            held.set()
            assert go.wait(10)
        return real(*args, source_ref=source_ref, **kwargs)

    monkeypatch.setattr(center, "ingest", gate)
    runner.seek(sc.base_time + timedelta(seconds=3000), CHI_HUY)
    assert held.wait(5)
    center.set_priority(first, Priority.P1, "gọi lại: đúng", CHI_HUY)  # tin 2 đã vào, tin 3 chưa
    go.set()
    assert wait_until(lambda: any(e.action == "REPLAY:TUA" for e in center.ledger))
    case = _case(center, first)
    assert (case.tto_s, case.not_computable) == (None, SEEKED_VI)


def test_only_a_person_can_take_a_case(center, operator):
    a = center.ingest(MSG_A, Channel.ZALO)
    center.set_priority(a.incident_id, Priority.P1, "gọi lại: đúng", operator)
    (row,) = [r for r in read_rows(center.ledger) if r.action == "PRIORITY_OVERRIDE"]
    assert ownership_kind(row) == REVIEWED
    assert ownership_kind(replace(row, actor_kind="system")) is None
    assert ownership_kind(replace(row, actor_kind="model")) is None

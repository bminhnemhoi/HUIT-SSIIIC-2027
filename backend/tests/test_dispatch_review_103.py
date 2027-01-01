"""Các lỗi Tiến tái hiện khi rà #103 (14/12/2026), F14 GĐ1: giữ đội, đổi đội, nhãn nguồn thời gian.

1. Đội giữ cho P1 đang chờ người xem lại phải được nhả ngay khi P1 rời REVIEW (xem xong rồi đề xuất lại, hoặc bị bác
   bỏ). Trước đây đội còn bị giữ tới khi phương án chứa nó được quyết, nên chính P1 đó nhận "thiếu đội" khi đội rảnh.
2. Đổi đội sang một đội đã có lệnh khác được duyệt trong cùng phương án thì bị từ chối (409): lệnh sau khi đổi chỉ tính
   một chặng từ căn cứ, nên hai hộ dồn vào một đội sẽ có thời gian đến sai và vượt sức chứa mà không ai biết. Đổi chéo
   (hai lệnh đổi đội cho nhau) vẫn được.
3. Đổi đội mà thời gian của lệnh mới là ước lượng thì nhãn nguồn của phương án nói rõ, không giữ nguyên
   ``bang-theo-duong:<phiên bản>`` (AC-F14-12, AC-F14-16).

Mọi tin, số điện thoại và đội là dữ liệu tổng hợp.
"""

from __future__ import annotations

import json
import re

import pytest

from cuunan.domain.enums import Channel, IncidentState, Priority, SenderKind, TeamStatus
from cuunan.service import PlanDecision, ReviewDecision
from tests.test_center_flow import MSG_A
from tests.test_dispatch_edit import MSG_C, _p1, _team_of
from tests.test_p1_floor import OTHER_P2, _p1_sent_to_review_by_a_callback

S = IncidentState


def _only_free(center, keep):
    for tid, t in list(center.store.teams.items()):
        if tid not in keep:
            center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})


def _free(center, team_id):
    center.store.teams[team_id] = center.store.teams[team_id].model_copy(
        update={"status": TeamStatus.SAN_SANG}
    )


# ------------------------------------------------------------------ lỗi 1: nhả đội giữ khi P1 rời REVIEW
@pytest.mark.parametrize("action", ["giu_muc", "bac_bo"])
def test_held_team_is_released_once_the_p1_leaves_review(center, clock, commander, operator, action):
    _only_free(center, set(sorted(center.store.teams)[:2]))
    iid = _p1_sent_to_review_by_a_callback(center, operator)
    clock.advance(minutes=5)
    b = center.ingest(OTHER_P2, Channel.ZALO, phone="0900000223")
    assert center.incident(b.incident_id).triage.category == Priority.P2

    first = center.propose_dispatch(commander)
    assert first["held_for_review"] == [iid]
    assert first["status"] == "DE_XUAT"  # P2 nhận đội còn lại, phương án còn chờ duyệt
    [row] = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"]
    held = row.payload["held_for_review"][iid]

    center.review(iid, ReviewDecision(action=action, reason="gọi lại: đã rõ tình hình"), operator)
    assert center.incident(iid).state != S.REVIEW

    if action == "giu_muc":
        again = center.propose_dispatch(commander)
        assert iid not in again["unassigned"]
        assert _team_of(again, iid) == held
    else:
        # P1 đã bị bác bỏ: đội từng giữ cho nó là đội rảnh, người chỉ huy đổi sang được.
        decided = center.decide_plan(
            first["plan_id"], PlanDecision(approve=[b.incident_id], swaps={b.incident_id: held}), commander
        )
        assert _team_of(decided, b.incident_id) == held


# ------------------------------------------------------------------ lỗi 2: đổi sang đội đã có lệnh được duyệt khác
def _two_orders(center, commander):
    a, c = _p1(center, MSG_A), _p1(center, MSG_C)
    plan = center.propose_dispatch(commander)
    ta, tc = _team_of(plan, a), _team_of(plan, c)
    assert ta != tc, "kiểm thử cần hai lệnh ở hai đội khác nhau"
    return plan, a, c, ta, tc


def test_swap_onto_a_team_with_another_approved_order_is_rejected(center, commander):
    plan, a, c, _, tc = _two_orders(center, commander)
    before = center.store.plans[plan["plan_id"]].model_dump()
    seen = len(center.ledger)

    with pytest.raises(
        ValueError, match=re.escape(f"{center.store.teams[tc].name} đã có lệnh khác được duyệt")
    ):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[a, c], swaps={a: tc}), commander)

    assert center.store.plans[plan["plan_id"]].model_dump() == before  # phương án không đổi, còn chờ duyệt
    assert center.store.plans[plan["plan_id"]].status == "DE_XUAT"
    assert [e.action for e in list(center.ledger)[seen:] if e.action.startswith(("PLAN:", "STATE:"))] == []


def test_swap_onto_a_team_whose_other_order_is_not_approved_is_allowed(center, commander):
    plan, a, c, _, tc = _two_orders(center, commander)
    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[a], swaps={a: tc}), commander)
    assert _team_of(decided, a) == tc
    assert center.incident(c).state == S.TRIAGED


def test_cross_swap_is_allowed(center, commander):
    plan, a, c, ta, tc = _two_orders(center, commander)
    decided = center.decide_plan(
        plan["plan_id"], PlanDecision(approve=[a, c], swaps={a: tc, c: ta}), commander
    )
    assert (_team_of(decided, a), _team_of(decided, c)) == (tc, ta)
    assert center.incident(a).assigned_team_id == tc
    assert center.incident(c).assigned_team_id == ta


# ------------------------------------------------------------------ lỗi 4: nhãn nguồn sau khi đổi đội
def test_swapped_order_with_an_estimated_time_relabels_the_plan(center, settings, commander):
    r = center.ingest(MSG_C, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    inc = center.incident(r.incident_id)
    first = center.propose_dispatch(commander)
    proposed = _team_of(first, r.incident_id)
    center.decide_plan(first["plan_id"], PlanDecision(approve=[], note="kiểm thử: đề xuất lại"), commander)

    team = center.store.teams[proposed]
    others = sorted(t for t in center.store.teams if t != proposed)
    _only_free(center, {proposed})  # đội kia đang làm nhiệm vụ lúc đề xuất, nên không có trong ma trận
    # Bảng phủ đúng căn cứ đội được đề xuất và sự vụ, không phủ căn cứ đội kia.
    table = {
        "version": "review-103",
        "source": "tổng hợp cho kiểm thử",
        "license": "không áp dụng",
        "snap_m": 50,
        "points": [
            {"id": "can-cu", "lat": team.lat, "lon": team.lon},
            {"id": "su-vu", "lat": inc.location.lat, "lon": inc.location.lon},
        ],
        "seconds": {team.mode.value: [[0, 600], [600, 0]]},
    }
    folder = settings.data_dir / "reference" / "travel_time"
    folder.mkdir(parents=True)
    (folder / "travel_times.json").write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")

    second = center.propose_dispatch(commander)
    assert _team_of(second, r.incident_id) == proposed
    assert second["travel_time_source"] == "bang-theo-duong:review-103"
    _free(center, others[0])  # đội kia vừa xong nhiệm vụ, người chỉ huy đổi sang nó

    decided = center.decide_plan(
        second["plan_id"],
        PlanDecision(approve=[r.incident_id], swaps={r.incident_id: others[0]}),
        commander,
    )
    assert decided["travel_time_source"].startswith("bang-theo-duong:review-103")
    assert "uoc-luong" in decided["travel_time_source"]
    [row] = [
        e for e in center.ledger if e.action == "PLAN:DA_DUYET" and e.payload["plan_id"] == second["plan_id"]
    ]
    assert row.payload["travel_time_source"] == decided["travel_time_source"]


def test_swap_within_the_table_keeps_the_road_label(center, settings, commander):
    r = center.ingest(MSG_C, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    inc = center.incident(r.incident_id)
    first = center.propose_dispatch(commander)
    proposed = _team_of(first, r.incident_id)
    center.decide_plan(first["plan_id"], PlanDecision(approve=[], note="kiểm thử: đề xuất lại"), commander)
    other = next(t for t in sorted(center.store.teams) if t != proposed)
    _only_free(center, {proposed})
    t1, t2 = center.store.teams[proposed], center.store.teams[other]
    pts = [(t1.lat, t1.lon), (t2.lat, t2.lon), (inc.location.lat, inc.location.lon)]
    if len(set(pts)) < 3:
        pytest.skip("hai đội cùng căn cứ")
    grid = [[0, 900, 600], [900, 0, 700], [600, 700, 0]]
    table = {
        "version": "review-103b",
        "points": [{"id": f"p{k}", "lat": p[0], "lon": p[1]} for k, p in enumerate(pts)],
        "seconds": dict.fromkeys({t1.mode.value, t2.mode.value}, grid),
    }
    folder = settings.data_dir / "reference" / "travel_time"
    folder.mkdir(parents=True)
    (folder / "travel_times.json").write_text(json.dumps(table), encoding="utf-8")
    second = center.propose_dispatch(commander)
    assert second["travel_time_source"] == "bang-theo-duong:review-103b"
    _free(center, other)
    decided = center.decide_plan(
        second["plan_id"], PlanDecision(approve=[r.incident_id], swaps={r.incident_id: other}), commander
    )
    assert decided["travel_time_source"] == "bang-theo-duong:review-103b"
    assert next(a for a in decided["assignments"] if a["incident_id"] == r.incident_id)[
        "eta_minutes"
    ] == pytest.approx(700 / 60, abs=0.1)

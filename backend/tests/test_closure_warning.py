"""Không có bộ tìm đường (cấu hình Chung kết): vùng chặn vừa vẽ phải hiện thành cảnh báo trên từng lệnh cắt qua nó.

Máy không tránh được vùng nào khi ``CUUNAN_ROUTER=none``, nên điều duy nhất nó làm được là nói rõ lệnh nào đi qua. Cờ không đổi
phân công: đội và số lệnh giữ nguyên, P1 không mất đội. Kèm các việc cùng gốc: phương án đang chờ phải báo mỗi lần lớp chặn đổi
và báo cả người mở màn sau khi dữ kiện đã đổi.

Đa giác, đội và tin đều là dữ liệu tổng hợp.
"""

from __future__ import annotations

import re

import pytest

from cuunan.cards.builder import revoked_notice, update_card
from cuunan.dispatch.flood import mark_crossings
from cuunan.domain.enums import ActorKind, Channel, Role, SenderKind, TeamMode, TeamStatus
from cuunan.domain.models import DispatchPlan
from cuunan.domain.state_machine import Actor
from cuunan.service import CommandCenter, PlanDecision
from cuunan.service.center import (
    CARD_CLOSED_BY_DESK_VI,
    CARD_NOT_REACHED_BY_DESK_VI,
    CARD_NOT_REACHED_VI,
)
from cuunan.service.plan_version import PLAN_CHANGED_VI
from tests.conftest import T0
from tests.durable_tools import durable, kill
from tests.test_center_flow import MSG_A
from tests.test_dispatch import _inc
from tests.test_dispatch_split import _split_setup
from tests.test_flood_routing import _boat, _layer, _road

LEAD = Actor(ActorKind.HUMAN, "doi-truong-1", Role.DOI_TRUONG)


def _box(lat, lon, dlat=0.02, dlon=0.1):
    return [
        [lon - dlon, lat - dlat],
        [lon + dlon, lat - dlat],
        [lon + dlon, lat + dlat],
        [lon - dlon, lat + dlat],
        [lon - dlon, lat - dlat],
    ]


ACROSS = _box(
    13.0, 109.275
)  # giữa căn cứ đội dân quân (13.08, 109.29) và tâm xã Hòa Thịnh (12.8896, 109.257)
AWAY = _box(13.0, 108.9, 0.01, 0.01)
AWAY_2 = _box(13.1, 108.9, 0.01, 0.01)


def _keep_modes(center, *modes):
    for tid, team in list(center.store.teams.items()):
        if team.mode not in modes:
            center.store.teams[tid] = team.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})


def _case(center) -> str:
    return center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id


def _pending(center, commander) -> dict:
    _case(center)
    return center.propose_dispatch(commander)


def _now(center, plan) -> dict:
    return center.plan_view(center.store.plans[plan["plan_id"]])


# ------------------------------------------------------------------ cờ trên từng lệnh
def test_a_drawn_closure_flags_the_order_that_crosses_it_without_a_router(center, commander, operator):
    _keep_modes(center, TeamMode.DUONG_BO)
    before = _pending(center, commander)
    [a] = before["assignments"]
    assert center.router is None
    # Vùng ngập lưu sẵn quanh tâm xã đã có cờ riêng; chưa ai vẽ gì
    assert (a["crosses_closure"], a["crosses_drawn"]) == (True, False)
    center.decide_plan(before["plan_id"], PlanDecision(approve=[]), commander)

    center.add_closure(ACROSS, "sạt lở cắt ngang đường", operator)
    after = center.propose_dispatch(commander)
    [b] = after["assignments"]
    assert (b["crosses_closure"], b["crosses_drawn"]) == (True, True)
    # chỉ báo: vẫn đúng đội đó, đúng giờ đó, sự vụ không mất đội
    assert (b["team_id"], b["eta_minutes"], b["route_source"]) == (
        a["team_id"],
        a["eta_minutes"],
        a["route_source"],
    )
    assert "vùng chặn người trực vẽ, máy chưa tìm đường tránh" in after["explanation"]["text_vi"]


def test_a_closure_elsewhere_or_removed_gives_no_warning(center, commander, operator):
    _keep_modes(center, TeamMode.DUONG_BO)
    center.add_closure(AWAY, "cầu hỏng", operator)
    gone = center.add_closure(ACROSS, "sạt lở", operator)["closure_id"]
    center.remove_closure(gone, "đã thông đường", operator)
    [a] = _pending(center, commander)["assignments"]
    assert a["crosses_drawn"] is False


def test_a_boat_is_never_warned_about_a_road_closure(center, commander, operator):
    _keep_modes(center, TeamMode.CA_NO)
    center.add_closure(ACROSS, "sạt lở", operator)
    [a] = _pending(center, commander)["assignments"]
    assert (a["mode"], a["crosses_closure"], a["crosses_drawn"]) == ("ca_no", False, False)


def test_a_closure_drawn_while_the_plan_was_solved_marks_the_plan(center, commander, operator, monkeypatch):
    """Vùng vẽ xen giữa hai bước đề xuất vẫn phải vào cờ của phương án vừa lập."""
    from cuunan.service import center as module

    real = module.solve

    def slow(*args, **kwargs):
        out = real(*args, **kwargs)
        center.add_closure(ACROSS, "sạt lở", operator)
        return out

    _keep_modes(center, TeamMode.DUONG_BO)
    monkeypatch.setattr(module, "solve", slow)
    [a] = _pending(center, commander)["assignments"]
    assert a["crosses_drawn"] is True


def test_the_swapped_team_gets_its_own_flag(center, commander, operator):
    """Đổi ca nô sang xe: cờ tính cho đội mới, trên lớp chặn lúc duyệt."""
    _keep_modes(center, TeamMode.CA_NO)
    plan = _pending(center, commander)
    [a] = plan["assignments"]
    truck = next(t for t in center.store.teams.values() if t.mode == TeamMode.DUONG_BO)
    center.store.teams[truck.team_id] = truck.model_copy(update={"status": TeamStatus.SAN_SANG})
    center.add_closure(ACROSS, "sạt lở", operator)
    iid = a["incident_id"]
    done = center.decide_plan(
        plan["plan_id"], PlanDecision(approve=[iid], swaps={iid: truck.team_id}), commander
    )
    [b] = [x for x in done["assignments"] if x["team_id"] == truck.team_id]
    assert (b["crosses_closure"], b["crosses_drawn"]) == (True, True)


def test_later_stops_and_support_teams_are_flagged_too():
    """Xe chạy điểm 1 rồi điểm 2: chặng đầu cắt vùng thì lệnh sau cũng cắt. Đội hỗ trợ có cờ như đội chính."""
    ring = _box(13.0, 109.10, 0.005, 0.005)
    first, second = _inc("P1", 13.0, 109.12), _inc("P1", 13.0, 109.14)
    truck, helper, boat = (
        _road("xe-1", 13.0, 109.08),
        _road("xe-2", 13.0, 109.07),
        _boat("ca-no", 13.0, 109.08),
    )

    def order(team, inc, eta, **kw):
        return {
            "incident_id": inc.incident_id,
            "team_id": team.team_id,
            "mode": team.mode,
            "eta_minutes": eta,
            "route_source": "mat_nuoc" if team.mode == TeamMode.CA_NO else "bang_luu_san",
            **kw,
        }

    plan = DispatchPlan(
        solver="vroom",
        solver_version="kiem-thu",
        closures_snapshot="bang",
        assignments=[order(truck, second, 30.0), order(truck, first, 10.0)],
        support_assignments=[
            order(helper, first, 12.0, role="ho_tro"),
            order(boat, first, 14.0, role="ho_tro"),
        ],
        created_at=T0,
    )
    teams = {t.team_id: t for t in (truck, helper, boat)}
    out = mark_crossings(plan, _layer(ring), teams, {i.incident_id: i for i in (first, second)})
    assert [a.crosses_closure for a in out.assignments] == [True, True]
    assert [a.crosses_closure for a in out.support_assignments] == [True, False]
    assert not any(a.crosses_closure for a in plan.assignments)  # bản cũ giữ nguyên


# ------------------------------------------------------------------ phương án đang chờ
def test_every_later_closure_is_news_and_locks_the_approval(center, commander, operator):
    plan = _pending(center, commander)
    iid = plan["assignments"][0]["incident_id"]
    assert (plan["closures_changed"], plan["closures_now"]) == (False, None)
    seen = []
    for ring in (AWAY, AWAY_2):
        center.add_closure(ring, "cầu hỏng", operator)
        seen.append(_now(center, plan))
    assert [v["closures_changed"] for v in seen] == [True, True]
    assert len({plan["version"], *(v["version"] for v in seen)}) == 3
    assert len({v["closures_now"] for v in seen}) == 2
    with pytest.raises(ValueError, match=re.escape(PLAN_CHANGED_VI)):  # chỉ huy mới xem vùng thứ nhất
        center.decide_plan(
            plan["plan_id"], PlanDecision(approve=[iid], seen_version=seen[0]["version"]), commander
        )
    done = center.decide_plan(
        plan["plan_id"], PlanDecision(approve=[iid], seen_version=seen[1]["version"]), commander
    )
    assert done["status"] == "DA_DUYET"


def test_a_plan_opened_after_the_facts_changed_says_what_moved(center, commander, operator):
    plan = _pending(center, commander)
    iid = plan["assignments"][0]["incident_id"]
    assert (plan["proposed_version"], plan["moved_m"]) == (plan["version"], {})
    center.set_location(iid, 13.08, 109.05, operator, "ghim lại")
    late = _now(center, plan)
    assert late["proposed_version"] == plan["version"] != late["version"]
    assert late["moved_m"][iid] > 10_000
    assert "109.05" not in str({k: late[k] for k in ("proposed_version", "moved_m")})
    done = center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    assert "moved_m" not in done  # đã quyết: màn hình không còn hỏi xem lại
    assert center._proposed == {}


def test_what_the_plan_was_made_from_survives_a_restart(settings, commander, operator, clock):
    config = durable(settings)
    center = CommandCenter(config, use_configured_client=False, clock=clock)
    plan = _pending(center, commander)
    iid = plan["assignments"][0]["incident_id"]
    center.set_location(iid, 13.08, 109.05, operator, "ghim lại")
    kill(center)
    again = CommandCenter(config, use_configured_client=False, clock=clock)
    late = _now(again, plan)
    assert late["proposed_version"] == plan["version"]
    assert late["moved_m"][iid] > 10_000
    kill(again)


# ------------------------------------------------------------------ đội và thẻ
def test_support_teams_are_in_the_incident_view(center, commander):
    iid = _split_setup(center)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    inc = center.incident(iid)
    assert inc.support_team_ids
    assert center.incident_detail(iid)["support_team_ids"] == inc.support_team_ids


@pytest.mark.parametrize(
    ("press", "by_team", "by_desk"),
    [
        ("khong_tiep_can", CARD_NOT_REACHED_VI, CARD_NOT_REACHED_BY_DESK_VI),
        ("da_an_toan", "đã xong", CARD_CLOSED_BY_DESK_VI),
    ],
)
@pytest.mark.parametrize("who", ["doi_truong", "chi_huy"])
def test_the_card_says_who_ended_the_order(center, commander, who, press, by_team, by_desk):
    """Chỉ huy bấm hộ đội mất liên lạc: thẻ của đội không được nói chính đội đã báo, nếu không màn của đội im lặng."""
    plan = _pending(center, commander)
    iid, team = plan["assignments"][0]["incident_id"], plan["assignments"][0]["team_id"]
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    center.team_update(team, iid, "nhan", LEAD)
    center.team_update(team, iid, press, LEAD if who == "doi_truong" else commander, "nước chảy xiết")
    [card] = center.team_cards(team, commander, include_revoked=True)
    reason = by_team if who == "doi_truong" else by_desk
    assert (card.status, card.revoked_reason) == ("thu_hoi", reason)
    assert revoked_notice(card).revoked_reason == reason
    if press == "khong_tiep_can":  # lần đề xuất sau không giao lại đúng đội vừa không tới được, dù ai bấm
        assert (team, iid) in center._not_reached()


def test_moving_the_place_marks_the_card_time_as_old(center, commander, operator):
    plan = _pending(center, commander)
    iid = plan["assignments"][0]["incident_id"]
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    card = center.store.cards[center.store.active_card_ids[iid]]
    assert card.eta_outdated is False
    center.set_location(iid, 13.08, 109.05, operator, "ghim lại")
    moved = center.store.cards[center.store.active_card_ids[iid]]
    assert (moved.eta_outdated, moved.route_ref, moved.eta_minutes) == (True, None, card.eta_minutes)
    # lần sửa sau không được xóa cờ: ``changed_fields`` chỉ giữ lần sửa cuối
    inc = center.incident(iid).model_copy(update={"people_count": 9})
    later = update_card(moved, inc, center.now(), has_contact=moved.has_contact)
    assert (later.changed_fields, later.eta_outdated) == (["people_count"], True)

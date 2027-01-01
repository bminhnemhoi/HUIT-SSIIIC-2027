"""F14 User Story 3 (GĐ1): người chỉ huy đổi đội trước khi duyệt; đội đang giữ cho phương án chờ duyệt không bị dùng
lại (AC-F14-03, AC-F14-13; hợp đồng ``contracts/dispatch-api.md``, ``POST /api/dispatch/{plan_id}/decision``).

- Đổi đội rồi duyệt: chỉ lệnh đã duyệt được thực thi, với đội mới; nhật ký có bản đề xuất (``PLAN:DE_XUAT``, đội cũ)
  và bản đã sửa (``PLAN:DA_DUYET`` mang ``swaps`` và các lệnh sau khi đổi).
- Đổi sang đội không có thật, đội đang làm nhiệm vụ, hoặc đội đang giữ cho phương án khác còn chờ duyệt: bị từ chối
  với lời tiếng Việt nêu lý do, phương án không đổi và vẫn chờ duyệt, không tác dụng phụ nào.
- Đội đã nằm trong một phương án ``DE_XUAT`` không vào phương án mới; quyết xong phương án đó thì đội được dùng lại.
"""

from __future__ import annotations

import re
from collections import Counter

import pytest

from cuunan.domain.enums import Channel, IncidentState, Priority, SenderKind, TeamStatus, UnassignedReason
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A

S = IncidentState
# Một hộ khác, cách hộ của MSG_A vài cây số: là sự vụ riêng, không gộp với MSG_A.
MSG_C = "Cứu với, nước ngập tới mái nhà ở thôn Phú Thứ, xã Tây Hòa, có trẻ sơ sinh"
TEAMS = ("doi-ca-no-1", "doi-dan-quan-2")


def _p1(center, text):
    r = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    return r.incident_id


def _team_of(plan, incident_id):
    [team] = [a["team_id"] for a in plan["assignments"] if a["incident_id"] == incident_id]
    return team


def _other(team_id):
    [other] = [t for t in TEAMS if t != team_id]
    return other


def _set_status(center, team_id, status):
    center.store.teams[team_id] = center.store.teams[team_id].model_copy(update={"status": status})


def _plan_entries(center, plan_id, action):
    return [e for e in center.ledger if e.action == action and e.payload.get("plan_id") == plan_id]


def _snapshot(center, plan_id, incident_ids):
    """Mọi thứ một lần đổi đội bị từ chối không được chạm vào."""
    return (
        center.store.plans[plan_id].model_dump(),
        {i: (center.incident(i).state, center.incident(i).assigned_team_id) for i in incident_ids},
        {t: center.store.teams[t].status for t in TEAMS},
        len(center.store.outbox),
        len(center.ledger),
    )


# ------------------------------------------------------------------ AC-F14-03
def test_commander_swaps_team_then_approves(center, commander):
    a = _p1(center, MSG_A)
    plan = center.propose_dispatch(commander)
    proposed = _team_of(plan, a)
    swapped = _other(proposed)

    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[a], swaps={a: swapped}), commander)

    assert decided["status"] == "DA_DUYET"
    assert _team_of(decided, a) == swapped  # phương án lưu bản đã sửa
    inc = center.incident(a)
    assert inc.state == S.ASSIGNED
    assert inc.assigned_team_id == swapped
    assert center.store.teams[swapped].status == TeamStatus.DANG_LAM_NHIEM_VU
    assert center.store.teams[proposed].status == TeamStatus.SAN_SANG  # đội đề xuất ban đầu không bị giao
    assert Counter(m.template_id for m in center.store.outbox)["DA_GIAO_DOI"] == 1

    [de_xuat] = _plan_entries(center, plan["plan_id"], "PLAN:DE_XUAT")
    [da_duyet] = _plan_entries(center, plan["plan_id"], "PLAN:DA_DUYET")
    assert {x["incident_id"]: x["team_id"] for x in de_xuat.payload["assignments"]}[a] == proposed
    assert da_duyet.payload["swaps"] == {a: {"from": proposed, "to": swapped}}
    assert {x["incident_id"]: x["team_id"] for x in da_duyet.payload["assignments"]}[a] == swapped
    assert da_duyet.inputs_hash == de_xuat.inputs_hash  # cùng một phương án được đề xuất
    assigned = [e for e in center.ledger.for_incident(a) if e.action == "STATE:PROPOSED->ASSIGNED"]
    assert len(assigned) == 1
    assert swapped in assigned[0].payload["reason"]
    assert center.ledger.verify()


def test_swap_recomputes_travel_time_and_capacity_for_the_new_team(center, commander):
    """Lệnh sau khi đổi mang thời gian và cảnh báo sức chứa của đội mới, không giữ số của đội cũ."""
    a = _p1(center, MSG_A)
    plan = center.propose_dispatch(commander)
    before = next(x for x in plan["assignments"] if x["incident_id"] == a)
    swapped = _other(before["team_id"])

    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[a], swaps={a: swapped}), commander)

    after = next(x for x in decided["assignments"] if x["incident_id"] == a)
    team = center.store.teams[swapped]
    assert after["mode"] == team.mode.value
    assert after["eta_minutes"] > 0
    assert after["eta_minutes"] != before["eta_minutes"]
    assert after["people_total"] == before["people_total"]


def test_swap_to_the_proposed_team_is_not_a_swap(center, commander):
    a = _p1(center, MSG_A)
    plan = center.propose_dispatch(commander)
    same = _team_of(plan, a)

    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a], swaps={a: same}), commander)

    [da_duyet] = _plan_entries(center, plan["plan_id"], "PLAN:DA_DUYET")
    assert da_duyet.payload["swaps"] == {}
    assert center.incident(a).assigned_team_id == same


# ------------------------------------------------------------------ AC-F14-13
@pytest.mark.parametrize("case", ["khong_co", "dang_lam", "dang_giu", "ngoai_phuong_an", "khong_duyet"])
def test_swap_to_busy_or_reserved_team_rejected(center, commander, case):
    a = _p1(center, MSG_A)
    first = center.propose_dispatch(commander)
    target_plan, target_inc = first, a
    if case == "dang_giu":
        # đội của phương án thứ nhất (còn chờ duyệt) được giữ; phương án thứ hai giao đội kia cho sự vụ mới
        c = _p1(center, MSG_C)
        second = center.propose_dispatch(commander)
        assert second["status"] == "DE_XUAT"
        target_plan, target_inc = second, c
        team = _team_of(first, a)
        message = f"{center.store.teams[team].name} đang được giữ cho phương án"  # tên đội, không phải mã
    elif case == "khong_co":
        team, message = "doi-khong-co-that", "không có đội"
    elif case == "dang_lam":
        team = _other(_team_of(first, a))
        _set_status(center, team, TeamStatus.DANG_LAM_NHIEM_VU)
        message = f"{center.store.teams[team].name} đang làm nhiệm vụ"
    elif case == "ngoai_phuong_an":
        team, message = _other(_team_of(first, a)), "không có trong phương án"
        target_inc = "inc-khong-co"
    else:
        team, message = _other(_team_of(first, a)), "chỉ đổi đội cho lệnh được duyệt"

    pid = target_plan["plan_id"]
    approve = [] if case == "khong_duyet" else [x["incident_id"] for x in target_plan["assignments"]]
    incidents = [x["incident_id"] for x in target_plan["assignments"]]
    before = _snapshot(center, pid, incidents)

    with pytest.raises(ValueError, match=re.escape(message)):
        center.decide_plan(pid, PlanDecision(approve=approve, swaps={target_inc: team}), commander)

    assert _snapshot(center, pid, incidents) == before
    # phương án vẫn chờ duyệt: người chỉ huy sửa lựa chọn rồi duyệt lại được
    decided = center.decide_plan(pid, PlanDecision(approve=incidents), commander)
    assert decided["status"] == "DA_DUYET"
    assert center.ledger.verify()


def test_reserved_team_not_reproposed(center, commander):
    # Sự vụ C (MSG_C) tự nó được giao đội dân quân (đường bộ, tới nhanh hơn). Cho phương án thứ nhất giữ đúng đội đó:
    # tạm cho ca nô bận lúc đề xuất cho A, rồi trả ca nô về sẵn sàng.
    _set_status(center, "doi-ca-no-1", TeamStatus.DANG_LAM_NHIEM_VU)
    a = _p1(center, MSG_A)
    first = center.propose_dispatch(commander)
    held = _team_of(first, a)
    assert held == "doi-dan-quan-2"
    _set_status(center, "doi-ca-no-1", TeamStatus.SAN_SANG)

    c = _p1(center, MSG_C)
    second = center.propose_dispatch(commander)

    assert second["status"] == "DE_XUAT"
    assert held not in {x["team_id"] for x in second["assignments"]}
    assert _team_of(second, c) == "doi-ca-no-1"
    assert center.store.teams[held].status == TeamStatus.SAN_SANG  # giữ chỗ không phải giao việc


def test_without_a_pending_plan_the_new_incident_takes_its_preferred_team(center, commander):
    """Đối chứng của ca trên: không có phương án nào chờ duyệt thì C nhận đội dân quân."""
    c = _p1(center, MSG_C)
    plan = center.propose_dispatch(commander)
    assert _team_of(plan, c) == "doi-dan-quan-2"


def test_no_free_team_left_means_lack_of_team_not_out_of_reach(center, commander):
    """Đội bị giữ được tính là bận: sự vụ mới thiếu đội (``THIEU_DOI``), không phải ngoài tầm với."""
    a = _p1(center, MSG_A)
    first = center.propose_dispatch(commander)
    other = _other(_team_of(first, a))
    _set_status(center, other, TeamStatus.DANG_LAM_NHIEM_VU)

    c = _p1(center, MSG_C)
    second = center.propose_dispatch(commander)

    assert second["status"] == "KHONG_CO_LENH"
    assert second["unassigned_reasons"][c] == UnassignedReason.THIEU_DOI.value
    assert center.incident(c).state == S.TRIAGED


def test_reservation_ends_when_the_plan_is_decided(center, commander):
    """Phương án bị từ chối thì đội được nhả: phương án sau dùng lại được đội đó."""
    a = _p1(center, MSG_A)
    first = center.propose_dispatch(commander)
    held = _team_of(first, a)
    center.decide_plan(first["plan_id"], PlanDecision(approve=[], note="chờ nước rút"), commander)
    assert center.store.plans[first["plan_id"]].status == "TU_CHOI"

    c = _p1(center, MSG_C)
    other = _other(held)
    _set_status(center, other, TeamStatus.DANG_LAM_NHIEM_VU)
    second = center.propose_dispatch(commander)

    assert second["status"] == "DE_XUAT"
    assert held in {x["team_id"] for x in second["assignments"]}
    assert {x["incident_id"] for x in second["assignments"]} >= {a, c}

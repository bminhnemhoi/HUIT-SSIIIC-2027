"""Quyết định thứ hai cho cùng một phương án bị từ chối, không có tác dụng phụ (F03 T009, AC-F03-11).

Đồ thị điều động dừng ở ``interrupt()`` chờ người chỉ huy. Sau khi đã quyết, phương án rời trạng thái ``DE_XUAT``
và phiên đồ thị bị gỡ, nên lần quyết thứ hai (bấm đúp, hay hai máy cùng bấm) phải bị từ chối chứ không giao đội lần nữa.
"""

from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter
from cuunan.service.center import PlanDecision
from tests.test_api import CHI_HUY, TRUC
from tests.test_center_flow import MSG_A


def _count(center: CommandCenter, action: str, plan_id: str | None = None) -> int:
    return sum(
        1
        for e in center.ledger
        if e.action == action and (plan_id is None or e.payload.get("plan_id") == plan_id)
    )


def test_second_decision_rejected_no_side_effect(center: CommandCenter, operator, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch(operator)
    plan_id = plan["plan_id"]
    approve = [a["incident_id"] for a in plan["assignments"]]
    assert r.incident_id in approve

    center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    inc = center.incident(r.incident_id)
    team_id = inc.assigned_team_id
    assert team_id is not None
    ledger_after_first = len(list(center.ledger))
    outbox_after_first = len(center.store.outbox)
    assigned = _count(center, "STATE:PROPOSED->ASSIGNED")
    approved = _count(center, "PLAN:DA_DUYET")
    assert approved == 1

    with pytest.raises(ValueError, match="không còn chờ duyệt"):
        center.decide_plan(plan_id, PlanDecision(approve=approve), commander)

    # Không có lệnh giao thứ hai, không đổi đội, không bản ghi mới, không tin mới cho người dân.
    assert center.incident(r.incident_id).assigned_team_id == team_id
    assert _count(center, "STATE:PROPOSED->ASSIGNED") == assigned
    assert _count(center, "PLAN:DA_DUYET") == 1
    assert len(list(center.ledger)) == ledger_after_first
    assert len(center.store.outbox) == outbox_after_first
    assert center.store.plans[plan_id].status == "DA_DUYET"
    assert center.ledger.verify()


def test_decision_for_an_unknown_plan_is_not_found(center: CommandCenter, commander):
    from cuunan.service import NotFoundError

    with pytest.raises(NotFoundError):
        center.decide_plan("plan-khong-co", PlanDecision(approve=[]), commander)


def _decide_from_two_threads(center: CommandCenter, plan_id: str, approve: list[str], commander) -> list:
    """Hai chỉ huy bấm Duyệt cùng lúc: cả hai luồng qua một rào cản rồi cùng gọi `decide_plan`."""
    barrier = threading.Barrier(2)
    outcomes: list = []

    def worker() -> None:
        barrier.wait(5)
        try:
            outcomes.append(center.decide_plan(plan_id, PlanDecision(approve=approve), commander))
        except ValueError as exc:
            outcomes.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for th in threads:
        th.start()
    for th in threads:
        th.join(10)
    assert not any(th.is_alive() for th in threads)
    return outcomes


def test_concurrent_approvals_only_one_takes_effect(center: CommandCenter, operator, commander):
    """F03 T013 (AC-F03-11): hai luồng cùng duyệt một phương án thì đúng một quyết định có hiệu lực, một lệnh giao."""
    r = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch(operator)
    plan_id = plan["plan_id"]
    approve = [a["incident_id"] for a in plan["assignments"]]
    assert r.incident_id in approve

    outcomes = _decide_from_two_threads(center, plan_id, approve, commander)

    errors = [o for o in outcomes if isinstance(o, ValueError)]
    assert len(outcomes) == 2
    assert len(errors) == 1, "đúng một luồng bị từ chối"
    assert _count(center, "PLAN:DA_DUYET", plan_id) == 1
    assert _count(center, "STATE:PROPOSED->ASSIGNED") == 1
    assert center.store.plans[plan_id].status == "DA_DUYET"
    assert center.ledger.verify()


@pytest.mark.xfail(
    strict=True,
    reason="chờ F03 T018: quyết định thứ hai trả 409 theo hợp đồng needs-review-api.md mục 3",
    raises=AssertionError,
)
def test_concurrent_approvals_one_effective(settings, monkeypatch):
    """F03 T013 qua API: hai chỉ huy cùng duyệt, một người nhận 200, người sau nhận 409 với `code` và `message_vi`
    theo hợp đồng ("Phương án này đã có quyết định lúc {giờ:phút}.")."""
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        client.post("/api/messages", json={"text": MSG_A, "channel": "web"})
        plan = client.post("/api/dispatch/propose", headers=TRUC).json()
        approve = [a["incident_id"] for a in plan["assignments"]]
        barrier = threading.Barrier(2)
        results: list = []

        def work() -> None:
            barrier.wait(5)
            results.append(
                client.post(
                    f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": approve}, headers=CHI_HUY
                )
            )

        threads = [threading.Thread(target=work) for _ in range(2)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(10)
        assert sorted(r.status_code for r in results) == [200, 409]
        [loser] = [r.json() for r in results if r.status_code == 409]
        assert loser.get("code") == "PLAN:DA_CO_QUYET_DINH"
        assert str(loser.get("message_vi", "")).startswith("Phương án này đã có quyết định lúc ")

"""F23 T002: phương án điều động GĐ0 nói thật là chưa tính vùng ngập.

GĐ0 chưa có tuyến tránh ngập (F23 dời sang GĐ1). Phương án và bản ghi ``PLAN:DE_XUAT`` vì thế phải ghi rõ "chưa
tính vùng ngập" và không được mang mã dạng ``lớp@băm``: một mã như vậy đọc như thể đã áp một lớp vùng ngập cụ thể
vào tuyến. Nguồn thời gian di chuyển (đường chim bay ×1,4) đã được F14 T016 kiểm
(``test_dispatch_approval.py::test_plan_records_estimated_travel_time_source``), tệp này không kiểm lại.

Chấp nhận cả chuỗi hiện tại ``"chua co OSRM/vung ngap"`` lẫn ``"chưa tính vùng ngập"`` của nhánh ``feat/goong-geo``.
"""

from __future__ import annotations

import re

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.domain.enums import Channel, SenderKind, TeamMode
from cuunan.nlp.normalize import fold
from tests.conftest import T0
from tests.test_center_flow import MSG_A
from tests.test_dispatch import TEAM, _inc

# mã tham chiếu lớp dữ liệu kèm băm, ví dụ "flood_zones@3f9a1c2b": dấu hiệu đã áp một lớp chặn cụ thể
LAYER_REF = re.compile(r"[\w.-]+@[0-9a-fA-F]{6,}")


def says_flood_not_routed(snapshot: str) -> bool:
    text = fold(snapshot)
    return "vung ngap" in text and "chua" in text and LAYER_REF.search(snapshot) is None


@pytest.mark.parametrize(
    ("snapshot", "honest"),
    [
        ("uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)", True),
        (
            "duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h · chưa tính vùng ngập",
            True,
        ),
        ("valhalla exclude_polygons flood_zones@3f9a1c2b", False),
        ("chưa tính vùng ngập · flood_zones@3f9a1c2b", False),
        ("uoc-luong-duong-chim-bay-x1.4", False),
    ],
)
def test_honesty_check_itself(snapshot, honest):
    assert says_flood_not_routed(snapshot) is honest


def test_plan_without_flood_routing_says_so(center, commander):
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch(commander)
    assert r.incident_id in {a["incident_id"] for a in plan["assignments"]}
    assert says_flood_not_routed(plan["closures_snapshot"]), plan["closures_snapshot"]

    proposed = [
        e for e in center.ledger if e.action == "PLAN:DE_XUAT" and e.payload["plan_id"] == plan["plan_id"]
    ]
    assert len(proposed) == 1
    assert proposed[0].payload["matrix"] == plan["closures_snapshot"]

    # phương án rỗng (không có đội rảnh) cũng không được tự nhận đã tính vùng ngập
    empty = plan_dispatch([_inc("P1", 12.89, 109.25)], [], T0)
    assert says_flood_not_routed(empty.closures_snapshot)


def test_live_matrix_plan_still_says_flood_not_routed():
    """Khi có ma trận Goong (#16, gộp 18/12/2026): nguồn ngoài cho thời gian đường bộ, vẫn chưa tránh vùng ngập."""
    from cuunan.dispatch.solver import matrix_request
    from cuunan.geo.matrix import ModeResult, PrefetchedMatrix, point_key, travel_s

    teams = [TEAM, TEAM.model_copy(update={"team_id": "t2", "mode": TeamMode.DUONG_BO})]
    incidents = [_inc("P1", 12.89, 109.25)]
    req = matrix_request(incidents, teams)
    assert req is not None
    rows, cols = req.needs[TeamMode.DUONG_BO]
    table: dict = {
        (point_key(req.points[i]), point_key(req.points[j])): travel_s(
            req.points[i], req.points[j], TeamMode.DUONG_BO
        )
        for i in rows
        for j in cols
        if point_key(req.points[i]) != point_key(req.points[j])
    }
    live = PrefetchedMatrix({TeamMode.DUONG_BO: ModeResult([], "Goong car (live)", table, live_calls=1)})
    plan = plan_dispatch(incidents, teams, T0, matrix=live)
    assert plan.assignments
    assert plan.travel_time_source.startswith("goong-ma-tran:duong_bo")
    assert says_flood_not_routed(plan.closures_snapshot), plan.closures_snapshot

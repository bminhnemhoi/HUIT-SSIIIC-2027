"""F23 T038 (GĐ1): thời gian lập phương án có tuyến cho khoảng 60 sự vụ và 8 đội, bộ định tuyến giả lập có độ trễ.

Đây là phép đo trên máy chạy kiểm thử, không phải trên laptop demo: ngưỡng dưới đây là lưới an toàn chống chậm bất
thường, còn SC-003 giữ nhãn [Mục tiêu] tới khi đo trên laptop demo. Bộ định tuyến giả lập trả đường thẳng sau
``DELAY_S`` giây (mô phỏng chờ dịch vụ cục bộ); vùng chặn đặt xa nên đường thẳng không cắt và mọi tuyến được nhận.
Dữ liệu tổng hợp.
"""

from __future__ import annotations

import time

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.flood import prefetch_routes
from cuunan.domain.enums import TeamMode
from cuunan.domain.models import Team
from cuunan.geo.routing import Route
from tests.conftest import T0
from tests.test_dispatch import _inc
from tests.test_flood_routing import _layer

DELAY_S = 0.02
BUDGET_S = 20.0  # [Mục tiêu] lưới an toàn của kiểm thử, không phải SC-003
FAR = [[109.60, 13.40], [109.62, 13.40], [109.62, 13.42], [109.60, 13.42], [109.60, 13.40]]


class SlowStraight:
    name = "gia-lap-tre"

    def __init__(self) -> None:
        self.calls = 0

    def route(self, origin, dest, *, exclude):
        self.calls += 1
        time.sleep(DELAY_S)
        return Route(coords=(origin, dest), meters=1000.0, seconds=600.0, source=self.name)


def _scene():
    incs = [
        _inc("P1" if k % 4 == 0 else "P2", 12.90 + (k % 10) * 0.01, 109.10 + (k // 10) * 0.02)
        for k in range(60)
    ]
    modes = [TeamMode.DUONG_BO] * 3 + [TeamMode.CA_NO] * 4 + [TeamMode.DI_BO]
    teams = [
        Team(team_id=f"doi-{k}", name=f"Đội {k}", mode=m, capacity=8, lat=12.95 + k * 0.005, lon=109.12)
        for k, m in enumerate(modes)
    ]
    return incs, teams


def test_plan_with_routes_for_60_incidents_and_8_teams_is_timed():
    incs, teams = _scene()
    router = SlowStraight()
    start = time.perf_counter()
    flood = prefetch_routes(router, _layer(FAR), teams, incs)
    fetched = time.perf_counter()
    plan = plan_dispatch(incs, teams, T0, flood=flood)
    done = time.perf_counter()
    assert flood is not None
    assert router.calls == 3 * 60  # mỗi cặp đội đường bộ – sự vụ đúng một lượt, không gọi cho ca nô hay đi bộ
    assert plan.assignments
    print(
        f"\nT038: hỏi tuyến {fetched - start:.2f} s ({router.calls} lượt, trễ {DELAY_S} s), giải {done - fetched:.2f} s"
    )
    assert done - start < BUDGET_S

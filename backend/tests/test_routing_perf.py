"""F23 T038 (GĐ1): thời gian lập phương án có tuyến cho khoảng 60 sự vụ và 8 đội, bộ định tuyến giả lập có độ trễ.

Đây là phép đo trên máy chạy kiểm thử, không phải trên laptop demo: ngưỡng dưới đây là lưới an toàn chống chậm bất
thường, còn SC-003 giữ nhãn [Mục tiêu] tới khi đo trên laptop demo. Bộ định tuyến giả lập trả đường thẳng chia thành
``POINTS`` điểm sau ``DELAY_S`` giây (mô phỏng chờ dịch vụ cục bộ và độ dày điểm của tuyến thật). Mười vùng chặn, mỗi vùng
13 đỉnh như lớp S1, đặt sát quanh khu vực: tuyến phải được kiểm với từng vùng nhưng không cắt vùng nào. Dữ liệu tổng hợp.
"""

from __future__ import annotations

import math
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
POINTS = 300  # số điểm của một tuyến; tuyến thật dài hơn chục km thường có vài trăm điểm
BUDGET_S = 10.0  # bằng mức của SC-003 [Mục tiêu], nhưng đo ở máy này thì chỉ là lưới an toàn


def _zones():
    """Mười vùng 13 đỉnh trên đường bao quanh khu vực có đội và sự vụ (kinh độ 109,10–109,20, vĩ độ 12,90–12,99)."""
    rings = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        lon, lat = 109.15 + 0.09 * math.cos(a), 12.945 + 0.085 * math.sin(a)
        ring = [
            [lon + 0.01 * math.cos(b), lat + 0.01 * math.sin(b)] for b in (math.pi * j / 6 for j in range(12))
        ]
        rings.append([*ring, ring[0]])
    return rings


class SlowStraight:
    name = "gia-lap-tre"

    def __init__(self) -> None:
        self.calls = 0

    def route(self, origin, dest, *, exclude):
        self.calls += 1
        time.sleep(DELAY_S)
        steps = [k / (POINTS - 1) for k in range(POINTS)]
        coords = tuple(
            (origin[0] + (dest[0] - origin[0]) * t, origin[1] + (dest[1] - origin[1]) * t) for t in steps
        )
        return Route(coords=coords, meters=1000.0, seconds=600.0, source=self.name)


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
    flood = prefetch_routes(router, _layer(*_zones()), teams, incs)
    fetched = time.perf_counter()
    plan = plan_dispatch(incs, teams, T0, flood=flood)
    done = time.perf_counter()
    assert flood is not None
    assert router.calls == 3 * 60  # mỗi cặp đội đường bộ – sự vụ đúng một lượt, không gọi cho ca nô hay đi bộ
    assert flood.fallback_pairs == 0  # không tuyến nào bị loại: thời gian đo gồm cả phép kiểm giao hình học
    assert plan.assignments
    print(
        f"\nT038: hỏi tuyến {fetched - start:.2f} s ({router.calls} lượt, trễ {DELAY_S} s), giải {done - fetched:.2f} s"
    )
    assert done - start < BUDGET_S

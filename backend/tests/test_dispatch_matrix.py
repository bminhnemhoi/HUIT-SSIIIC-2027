"""F14 User Story 4 (GĐ1), AC-F14-16: bảng thời gian di chuyển theo đường lưu sẵn (FR-015).

- Có bảng phủ đủ các điểm: phương án dùng thời gian trong bảng và ghi tên nguồn cùng phiên bản (``travel_time_source``).
- Bảng thiếu một điểm: cặp điểm đó quay về ước lượng đường chim bay, và nhãn nói rõ phương án có phần ước lượng.
- Chưa có bảng: như GĐ0, nhãn ước lượng.

Bảng ở đây là bảng tổng hợp ba điểm, số giây chọn tay để khác hẳn ước lượng. Bảng thật của S1 được kiểm ở
``test_road_data.py``.
"""

from __future__ import annotations

import json

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.matrix import ESTIMATE_SOURCE, RoadTable, load_road_table
from cuunan.dispatch.solver import _travel_s, order_for
from cuunan.domain.enums import Channel, SenderKind, TeamMode
from cuunan.geo.matrix import ModeResult, PrefetchedMatrix, point_key
from cuunan.service import PlanDecision
from tests.conftest import T0
from tests.test_dispatch import TEAM, _inc

BASE = (12.95, 109.27)  # căn cứ của TEAM (ca nô)
A = (12.89, 109.25)
B = (12.93, 109.26)
TABLE = {
    "version": "s1-test-1",
    "source": "tổng hợp cho kiểm thử",
    "license": "không áp dụng (số chọn tay)",
    "snap_m": 50,
    "points": [
        {"id": "can-cu", "lat": BASE[0], "lon": BASE[1]},
        {"id": "diem-a", "lat": A[0], "lon": A[1]},
        {"id": "diem-b", "lat": B[0], "lon": B[1]},
    ],
    # giây; hàng là điểm đi, cột là điểm đến, theo thứ tự "points"
    "seconds": {"ca_no": [[0, 3000, 2400], [3000, 0, 900], [2400, 900, 0]]},
}
ROAD = RoadTable.model_validate(TABLE)


def _eta(plan, inc):
    [a] = [x for x in plan.assignments if x.incident_id == inc.incident_id]
    return a.eta_minutes


def test_an_order_says_how_far_the_truck_stops_from_the_place():
    """Thời gian trong bảng đã gồm quãng nối ngoài đường, nên lệnh phải nói quãng đó dài bao nhiêu. Chỉ với đội đi xe."""
    points = [p | {"off_road_m": 3400 if p["id"] == "diem-a" else 0} for p in TABLE["points"]]
    seconds = TABLE["seconds"]["ca_no"]
    road = RoadTable.model_validate(
        TABLE | {"points": points, "seconds": {m.value: seconds for m in TeamMode}}
    )
    far, near = _inc("P1", *A), _inc("P1", *B)
    for mode, want in ((TeamMode.DUONG_BO, 3400), (TeamMode.DI_BO, 0), (TeamMode.CA_NO, 0)):
        team = TEAM.model_copy(update={"mode": mode})
        plan = plan_dispatch([far], [team], T0, road=road)
        assert [a.off_road_m for a in plan.assignments] == [want], mode
        assert order_for(far, team, road).off_road_m == want
        assert order_for(near, team, road).off_road_m == 0
    truck = TEAM.model_copy(update={"mode": TeamMode.DUONG_BO})
    assert (
        order_for(far, truck).off_road_m == 0
    )  # ước lượng chim bay: không biết đường ở đâu thì không bịa số


def test_road_table_used_and_versioned():
    inc = _inc("P1", *A)
    plan = plan_dispatch([inc], [TEAM], T0, road=ROAD)
    assert _eta(plan, inc) == pytest.approx(3000 / 60.0)  # 50 phút theo bảng
    assert _travel_s(BASE, A, TeamMode.CA_NO) / 60.0 != pytest.approx(50.0)  # khác hẳn ước lượng
    assert plan.travel_time_source == "bang-theo-duong:s1-test-1"
    # Điểm lệch vài mét (tọa độ làm tròn) vẫn khớp điểm của bảng trong bán kính snap_m.
    near = _inc("P1", A[0] + 0.0002, A[1])
    assert _eta(plan_dispatch([near], [TEAM], T0, road=ROAD), near) == pytest.approx(50.0)


def test_missing_point_falls_back_to_estimate():
    off = (12.97, 109.24)  # không có trong bảng
    inc = _inc("P1", *off)
    plan = plan_dispatch([inc], [TEAM], T0, road=ROAD)
    assert _eta(plan, inc) == pytest.approx(_travel_s(BASE, off, TeamMode.CA_NO) / 60.0, abs=0.1)
    assert plan.travel_time_source.startswith("bang-theo-duong:s1-test-1")
    assert "uoc-luong" in plan.travel_time_source  # nói rõ có phần ước lượng
    # Phương tiện không có trong bảng: cũng ước lượng.
    car = TEAM.model_copy(update={"team_id": "xe", "mode": TeamMode.DUONG_BO})
    at_a = _inc("P1", *A)
    plan = plan_dispatch([at_a], [car], T0, road=ROAD)
    assert _eta(plan, at_a) == pytest.approx(_travel_s(BASE, A, TeamMode.DUONG_BO) / 60.0, abs=0.1)
    assert "uoc-luong" in plan.travel_time_source


def test_each_order_says_whether_its_time_came_from_the_table():
    """Mỗi lệnh ghi đúng nguồn của nó. Chuyến có một chặng ước lượng thì mọi lệnh từ chặng đó trở đi là ước lượng."""
    road = RoadTable.model_validate(
        {**TABLE, "seconds": dict.fromkeys(("ca_no", "duong_bo"), TABLE["seconds"]["ca_no"])}
    )
    car = TEAM.model_copy(update={"team_id": "xe", "mode": TeamMode.DUONG_BO})
    off = (BASE[0] + 0.002, BASE[1])  # bảng không có điểm này
    plan = plan_dispatch([_inc("P1", *A), _inc("P1", *B)], [car], T0, road=road)
    assert [a.route_source for a in plan.assignments] == ["bang_luu_san"] * 2
    # Căn cứ ngoài bảng: chặng đầu ước lượng, chặng A – B có trong bảng nhưng giờ tới vẫn cộng cả chặng đầu.
    outside = car.model_copy(update={"lat": off[0], "lon": off[1]})
    plan = plan_dispatch([_inc("P1", *A), _inc("P1", *B)], [outside], T0, road=road)
    assert [a.route_source for a in plan.assignments] == ["uoc_luong"] * 2
    [boat] = plan_dispatch([_inc("P1", *A)], [TEAM], T0, road=road).assignments
    assert boat.route_source == "uoc_luong"  # ca nô không bao giờ mang nhãn đường bộ
    assert order_for(_inc("P1", *A), car, road).route_source == "bang_luu_san"  # người chỉ huy đổi đội
    assert order_for(_inc("P1", *off), car, road).route_source == "uoc_luong"
    assert order_for(_inc("P1", *A), car).route_source == "uoc_luong"
    # Có cả ma trận Goong: thời gian lấy từ Goong nên không được ghi là của bảng.
    cell = {(point_key(BASE), point_key(A)): 1234}
    goong = PrefetchedMatrix({TeamMode.DUONG_BO: ModeResult([], "Goong car (live)", cell, live_calls=1)})
    [a] = plan_dispatch([_inc("P1", *A)], [car], T0, road=road, matrix=goong).assignments
    assert a.eta_minutes == pytest.approx(1234 / 60, abs=0.1)
    assert a.route_source != "bang_luu_san"


def test_without_a_table_the_label_is_the_estimate():
    inc = _inc("P1", *A)
    plan = plan_dispatch([inc], [TEAM], T0)
    assert plan.travel_time_source == ESTIMATE_SOURCE


def test_table_shape_is_checked(tmp_path):
    with pytest.raises(ValueError):
        RoadTable.model_validate({**TABLE, "seconds": {"ca_no": [[0, 1], [1, 0]]}})  # 2x2 cho 3 điểm
    with pytest.raises(ValueError):
        RoadTable.model_validate({**TABLE, "seconds": {"tau_bay": TABLE["seconds"]["ca_no"]}})
    path = tmp_path / "travel_times.json"
    assert load_road_table(path) is None
    path.write_text("{hỏng", encoding="utf-8")
    assert load_road_table(path) is None  # hỏng: ghi log, quay về ước lượng
    path.write_text(json.dumps(TABLE, ensure_ascii=False), encoding="utf-8")
    assert load_road_table(path) == ROAD


def test_center_logs_the_travel_time_source(center, settings, commander):
    center.ingest(
        "Cứu với, nước ngập tới mái nhà ở thôn Phú Thứ, xã Tây Hòa, có trẻ sơ sinh",
        Channel.ZALO,
        sender_kind=SenderKind.NAN_NHAN,
    )
    first = center.propose_dispatch(commander)
    entry = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"][-1]
    assert entry.payload["travel_time_source"] == ESTIMATE_SOURCE  # kiểm thử chưa có bảng
    assert first["travel_time_source"] == ESTIMATE_SOURCE  # màn điều động đọc nhãn từ phương án
    center.decide_plan(first["plan_id"], PlanDecision(approve=[], note="kiểm thử: đề xuất lại"), commander)

    folder = settings.data_dir / "reference" / "travel_time"
    folder.mkdir()
    (folder / "travel_times.json").write_text(json.dumps(TABLE, ensure_ascii=False), encoding="utf-8")
    second = center.propose_dispatch(commander)
    entry = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"][-1]
    # Bảng ba điểm không phủ căn cứ đội của kiểm thử: dùng bảng nhưng nói rõ có phần ước lượng.
    assert entry.payload["travel_time_source"] == second["travel_time_source"]
    assert second["travel_time_source"].startswith("bang-theo-duong:s1-test-1")
    assert "uoc-luong" in second["travel_time_source"]

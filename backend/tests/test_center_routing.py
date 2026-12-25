"""Đề xuất điều động với ma trận Goong: gọi mạng NGOÀI khóa kho, mặc định không đổi, OFFLINE không gọi."""

from __future__ import annotations

import json
import threading

import httpx
import pytest
from pydantic import SecretStr

from cuunan.config import OperatingMode
from cuunan.dispatch import MATRIX_NOTE
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service import CommandCenter
from tests.goong_fixtures import FAKE_KEY, MatrixServer, forbid_network

MSG = (
    "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, "
    "có bà 85 tuổi nằm liệt. SĐT 0900000123"
)
GOONG_ROUTING = {
    "mode": OperatingMode.ONLINE,
    "geo_provider": "goong",
    "goong_api_key": SecretStr(FAKE_KEY),
    "goong_base_url": "https://goong.test",
    "geo_allow_coords_online": True,
    "routing_provider": "goong",
}


def _center(settings, clock, handler, *, keep_flood: bool = False, **overrides) -> CommandCenter:
    """Trung tâm dùng ma trận Goong giả. Lớp chặn rỗng, trừ khi ``keep_flood``: F23 T032 (AC-F23-14) cấm đội đường bộ
    dùng Goong khi lớp chặn có vùng ngập, nên các kiểm thử về Goong ở đây chạy trên lớp rỗng."""
    if not keep_flood:
        flood = settings.data_dir / "reference" / "flood_zones.geojson"
        flood.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
    s = settings.model_copy(update={**GOONG_ROUTING, **overrides})
    center = CommandCenter(
        s, use_configured_client=False, clock=clock, geo_transport=httpx.MockTransport(handler)
    )
    assert center.routing is not None
    center.routing._min_interval_s = 0  # kiểm thử: không giãn lượt gọi
    return center


def _triaged(center: CommandCenter) -> str:
    r = center.ingest(MSG, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert center.incident(r.incident_id).state == IncidentState.TRIAGED
    return r.incident_id


def _plan_entry(center: CommandCenter):
    return next(e for e in reversed(list(center.ledger)) if e.action == "PLAN:DE_XUAT")


def test_default_routing_is_haversine_and_ledger_is_unchanged(center):
    assert center.routing is None
    _triaged(center)
    plan = center.propose_dispatch()
    assert plan["closures_snapshot"] == MATRIX_NOTE
    entry = _plan_entry(center)
    assert entry.payload["matrix"] == MATRIX_NOTE
    assert "routing" not in entry.payload


def test_goong_matrix_is_fetched_outside_the_store_lock(settings, clock):
    server = MatrixServer()
    seen: list[bool] = []
    holder: dict = {}

    def probe(request: httpx.Request) -> httpx.Response:
        got: list[bool] = []

        def other_thread() -> None:
            ok = holder["lock"].acquire(timeout=1)
            if ok:
                holder["lock"].release()
            got.append(ok)

        t = threading.Thread(target=other_thread)
        t.start()
        t.join()
        seen.append(got[0])
        return server(request)

    center = _center(settings, clock, probe)
    holder["lock"] = center.store.lock
    iid = _triaged(center)
    plan = center.propose_dispatch()
    assert seen
    assert all(seen)  # luồng khác lấy được khóa kho trong lúc đang "gọi mạng"
    assert plan["closures_snapshot"].startswith(
        "duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay"
    )
    assert plan["closures_snapshot"].endswith(" · chưa tính vùng ngập")
    assert center.incident(iid).state == IncidentState.PROPOSED
    routing = _plan_entry(center).payload["routing"]
    assert routing["provider"] == "goong"
    assert routing["live_calls"] == len(server.requests) >= 1
    assert routing["fallback_modes"] == []
    dumped = "".join(e.model_dump_json() for e in center.ledger)
    assert FAKE_KEY not in dumped
    assert "0900000123" not in "".join(str(r.url) for r in server.requests)  # chỉ tọa độ, không SĐT


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"mode": OperatingMode.OFFLINE}, "Chế độ OFFLINE"),
        ({"geo_allow_coords_online": False}, "POL-007 chặn gửi tọa độ ra ngoài"),
    ],
)
def test_goong_routing_falls_back_without_network(settings, clock, overrides, reason):
    center = _center(settings, clock, forbid_network, **overrides)
    _triaged(center)
    plan = center.propose_dispatch()
    snapshot = plan["closures_snapshot"]
    assert snapshot.startswith("duong_bo: ước lượng đường chim bay ×1,4 ở 20 km/h (không dùng Goong: ")
    assert reason in snapshot
    assert center.geo.client_constructed is False
    assert _plan_entry(center).payload["routing"]["fallback_modes"] == ["duong_bo"]
    assert plan["assignments"]  # vẫn có phương án bằng đường chim bay


def test_goong_routing_plan_matches_haversine_when_goong_is_unavailable(settings, clock, center):
    """Cùng tin, cùng đội: Goong không dùng được thì phân công giống hệt đường chim bay mặc định."""
    _triaged(center)
    default = center.propose_dispatch()
    offline = _center(settings, clock, forbid_network, mode=OperatingMode.OFFLINE)
    _triaged(offline)
    fallback = offline.propose_dispatch()

    def strip(plan):
        return [(a["team_id"], a["eta_minutes"]) for a in plan["assignments"]]

    assert strip(fallback) == strip(default)

"""F19 US6, T026 (AC-F19-17, AC-F19-18): dịch vụ bản đồ của bên thứ ba chỉ được gọi ở ONLINE và khi đã bật trong cấu hình.

Mọi "Goong" ở đây là ``httpx.MockTransport`` với khóa giả, đếm từng yêu cầu rời máy. Mỗi ca "0 lời gọi" đi cùng một ca
đối chứng ở ONLINE, chạy đúng chuỗi thao tác ấy và đếm được lời gọi, để con số 0 không phải vì thao tác chẳng gọi gì.
Đổi chế độ lúc chạy dùng ``ModeService`` như nút trên màn hình, không dựng lại trung tâm.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuunan.api import main as api
from cuunan.config import OperatingMode as M
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind, Channel, Role, SenderKind
from cuunan.domain.state_machine import Actor
from cuunan.modes import ModeChangeRequest
from cuunan.service.center import CommandCenter
from tests.goong_fixtures import FAKE_KEY, FakeGoong
from tests.test_center_flow import MSG_A

TRUC = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
CHI_HUY = Actor(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY)
TRUC_ACTOR = Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA)
GOONG = {
    "geo_provider": "goong",
    "goong_api_key": SecretStr(FAKE_KEY),
    "goong_base_url": "https://goong.test",
    "routing_provider": "goong",
    "geo_allow_coords_online": True,  # POL-007: mặc định không gửi tọa độ ra ngoài; bật để đường tính thời gian có thể gọi
}


class Desk:
    """Một trung tâm với máy chủ Goong giả, cùng chuỗi thao tác của người trực chạm tới dịch vụ bản đồ."""

    def __init__(self, settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
        self.fake = FakeGoong()
        self.center = CommandCenter(
            settings, use_configured_client=False, geo_transport=self.fake.transport()
        )
        monkeypatch.setattr(api, "get_settings", lambda: settings)
        self.client = TestClient(api.app)
        self.client.__enter__()
        self.client.app.state.center = self.center
        self._queries = itertools.count(1)

    def close(self) -> None:
        self.client.__exit__(None, None, None)

    def search(self) -> dict[str, int]:
        """Gợi ý địa chỉ rồi tra một địa điểm; trả số yêu cầu rời máy của từng thao tác.

        Mỗi lượt dùng truy vấn và mã địa điểm mới, để bộ đệm của lượt trước không che mất lời gọi của lượt sau.
        """
        n = next(self._queries)
        counts: dict[str, int] = {}

        before = len(self.fake.requests)
        r = self.client.get("/api/geo/suggest", params={"q": f"thôn Mỹ Xuân {n}", "live": True}, headers=TRUC)
        assert r.status_code == 200, r.text
        counts["suggest"] = len(self.fake.requests) - before

        before = len(self.fake.requests)
        r = self.client.get("/api/geo/place", params={"ref": f"goong:pid-moi-{n}"}, headers=TRUC)
        assert r.status_code in {200, 404, 503}, r.text  # 503: cần gọi mà đang không được phép
        counts["place"] = len(self.fake.requests) - before
        return counts

    def dispatch(self) -> int:
        """Nhận một tin P1 rồi đề xuất điều động (đường tính thời gian di chuyển); trả số yêu cầu rời máy."""
        before = len(self.fake.requests)
        self.center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
        plan = self.center.propose_dispatch(TRUC_ACTOR)
        assert plan["assignments"], "không có lệnh nào thì không có gì để tính đường"
        return len(self.fake.requests) - before

    def walk(self) -> dict[str, int]:
        return {**self.search(), "dispatch": self.dispatch()}

    def switch(self, to: M) -> None:
        now = self.center.mode_state.mode
        if now != to:
            self.center.modes.change(
                ModeChangeRequest(from_mode=now, to_mode=to, reason="kiểm thử cổng bản đồ"), CHI_HUY
            )


NOTHING = {"suggest": 0, "place": 0, "dispatch": 0}


@pytest.fixture
def desk(settings, data_dir, monkeypatch) -> Iterator:
    # Lớp ngập thử nằm trong địa bàn thì đội đường bộ không được dùng thời gian của Goong (F23 AC-F23-14), và đường tính
    # thời gian sẽ không gọi ra ngoài ở bất kỳ chế độ nào. Bỏ lớp ấy để con số 0 ở đây là do chế độ.
    (data_dir / "reference" / "flood_zones.geojson").write_text(
        '{"type": "FeatureCollection", "features": []}', encoding="utf-8"
    )
    opened: list[Desk] = []

    def open_desk(**update) -> Desk:
        opened.append(Desk(settings.model_copy(update={**GOONG, **update}), monkeypatch))
        return opened[-1]

    yield open_desk
    for d in opened:
        d.close()


def test_online_with_the_service_enabled_does_call_it(desk):
    """Đối chứng cho các ca dưới: cùng chuỗi thao tác, ở ONLINE và đã bật thì thao tác nào cũng có lời gọi ra ngoài."""
    counts = desk(mode=M.ONLINE).walk()
    assert all(n > 0 for n in counts.values()), counts


@pytest.mark.parametrize("mode", [M.DEGRADED, M.OFFLINE])
def test_no_geo_call_outside_online(desk, mode):
    """AC-F19-17: DEGRADED (cờ ``geo_live_in_degraded`` mặc định tắt) và OFFLINE không gọi dịch vụ bên thứ ba."""
    d = desk(mode=mode)
    assert d.center.settings.geo_live_in_degraded is False
    assert d.walk() == NOTHING
    assert d.fake.requests == []


def test_suggestions_outside_online_are_local_candidates_only(desk):
    """AC-F19-17: gợi ý ngoài ONLINE vẫn có, lấy từ dữ liệu cục bộ, chỉ là ứng viên chờ người chọn."""
    d = desk(mode=M.OFFLINE)
    body = d.client.get("/api/geo/suggest", params={"q": "Hòa Thịnh", "live": True}, headers=TRUC).json()
    assert body["live_used"] is False
    assert body["items"]
    assert all(item["place_ref"].startswith("local:") for item in body["items"] if item["place_ref"])
    assert any(item["place_ref"] for item in body["items"])
    assert d.fake.requests == []


def test_online_geo_disabled_by_default(desk):
    """AC-F19-18: ONLINE mà chưa bật trong cấu hình thì vẫn không có lời gọi nào, kể cả khi đã có khóa."""
    assert Settings.model_fields["geo_provider"].default == "none"
    assert Settings.model_fields["routing_provider"].default == "haversine"
    d = desk(mode=M.ONLINE, geo_provider="none", routing_provider="haversine")
    assert d.walk() == NOTHING
    assert d.fake.requests == []


def test_lowering_the_mode_at_runtime_stops_the_very_next_call(desk):
    """Hạ chế độ là ngừng gọi ngay ở lượt kế tiếp, nâng lại thì gọi lại, không cần khởi động lại."""
    d = desk(mode=M.ONLINE)
    assert all(n > 0 for n in d.search().values())
    for lower in (M.OFFLINE, M.DEGRADED):
        d.switch(lower)
        assert d.search() == {"suggest": 0, "place": 0}, lower
    d.switch(M.ONLINE)
    assert all(n > 0 for n in d.search().values())


def test_lowering_the_mode_before_a_dispatch_keeps_travel_times_local(desk):
    """Đường tính thời gian di chuyển: khởi động ở ONLINE, hạ xuống OFFLINE rồi mới đề xuất, chưa có gì trong bộ đệm."""
    d = desk(mode=M.ONLINE)
    d.switch(M.OFFLINE)
    assert d.dispatch() == 0
    assert d.fake.requests == []

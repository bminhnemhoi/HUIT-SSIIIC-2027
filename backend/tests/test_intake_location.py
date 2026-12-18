"""F05 T034, T035 (AC-F05-17, AC-F05-18): đường dẫn bản đồ và loại người báo đi qua cổng nguyên vẹn (khóa hành vi)."""

import socket

import pytest

from cuunan.domain.enums import Channel, LocationResolution, SenderKind
from cuunan.service import CommandCenter
from tests.intake_helpers import submit
from tests.test_api import client as client

LINK = "https://www.google.com/maps/@13.0912,109.2345,17z"
PAIR = "toa do 13.0912, 109.2345"
SHORT = "https://maps.app.goo.gl/AbCdEf123"


@pytest.mark.parametrize("where", [LINK, PAIR])
def test_map_link_survives_gateway(center: CommandCenter, where: str):
    r = center.ingest(f"Nuoc len toi mai, 3 nguoi ket. {where}", Channel.WEB)
    assert where in center.store.messages[r.msg_id].text, "đường dẫn/cặp số phải còn nguyên trong bản lưu"
    loc = center.incident(r.incident_id).location
    assert loc.resolution == LocationResolution.TOA_DO
    assert (loc.lat, loc.lon) == (13.0912, 109.2345)


def test_short_link_is_not_fetched(center: CommandCenter, monkeypatch: pytest.MonkeyPatch):
    attempts: list[object] = []
    real = socket.socket.connect

    def spy(self: socket.socket, address: object) -> None:
        attempts.append(address)
        return real(self, address)  # type: ignore[arg-type]

    monkeypatch.setattr(socket.socket, "connect", spy)
    r = center.ingest(f"Nuoc len mai 3 nguoi ket {SHORT}", Channel.WEB)
    assert SHORT in center.store.messages[r.msg_id].text, "đường dẫn rút gọn lưu nguyên văn"
    assert center.incident(r.incident_id).location.resolution == LocationResolution.KHONG_RO
    assert attempts == [], "không được mở kết nối nào để mở đường dẫn rút gọn"


def test_form_sender_kind_reaches_message(client):
    posted = client.post(
        "/api/messages",
        json={"text": "Nuoc len toi mai, 3 nguoi ket o thon 2", "sender_kind": "nguoi_than"},
    )
    assert posted.status_code == 201
    center: CommandCenter = client.app.state.center
    kinds = {m.sender_kind for m in center.store.messages.values()}
    assert kinds == {SenderKind.NGUOI_THAN}


# --- F05 T037 (AC-F05-16): vị trí từ nút "Gửi vị trí của tôi" đi tới RawMessage.reported_location, nguồn luôn là device.
DEVICE = {"lat": 12.889, "lon": 109.257, "accuracy_m": 35.0}


def test_device_location_reaches_message(client):
    posted = client.post(
        "/api/messages",
        json={"text": "Nuoc len toi mai, 3 nguoi ket o thon 2", "location": DEVICE},
    )
    assert posted.status_code == 201
    [msg] = client.app.state.center.store.messages.values()
    assert msg.reported_location is not None
    assert (msg.reported_location.lat, msg.reported_location.lon) == (12.889, 109.257)
    assert msg.reported_location.accuracy_m == 35.0
    assert msg.reported_location.source == "device"


@pytest.mark.parametrize(
    "bad",
    [
        {**DEVICE, "lat": 91},
        {**DEVICE, "lon": -181},
        {**DEVICE, "accuracy_m": 0},
        {**DEVICE, "source": "pin"},  # người ngoài không được tự đặt nguồn
    ],
)
def test_bad_device_location_is_rejected(client, bad):
    posted = client.post("/api/messages", json={"text": "Nuoc len toi mai, 3 nguoi ket", "location": bad})
    assert posted.status_code == 422
    assert len(client.app.state.center.store.messages) == 0


def test_message_without_location_has_none(client):
    submit(client, {"text": "Nuoc len toi mai, 3 nguoi ket"})
    [msg] = client.app.state.center.store.messages.values()
    assert msg.reported_location is None

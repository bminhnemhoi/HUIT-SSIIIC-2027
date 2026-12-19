"""F27 T012: tin thực địa sau lượt phát S1, chế độ OFFLINE với bộ quy tắc.

Phát hết S1 qua API như lúc diễn tập, rồi gửi một tin không dấu có tên huyện cũ. Sự vụ phải vào hàng đợi, vị trí
thuộc Đắk Lắk, có nhãn nguồn kết quả; /health báo OFFLINE. Đỏ vì bước vị trí hay trình phát thì báo chủ F08 hoặc F04.
"""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.intake_helpers import settle

CHI_HUY = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
FIELD = "nuoc len toi mai roi, 3 nguoi ket tren noc nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa"


@pytest.fixture
def real_data(settings):
    # Kịch bản S1 và dữ liệu địa danh thật của repo; trạng thái vẫn ở thư mục tạm của kiểm thử.
    from cuunan.config import get_settings

    return settings.model_copy(update={"data_dir": get_settings().data_dir})


@pytest.fixture
def client(real_data, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: real_data)
    with TestClient(api.app) as c:
        yield c


def test_field_message_after_replay_reaches_queue_offline(client, real_data):
    assert real_data.llm_provider == "none"
    health = client.get("/health").json()
    assert health["mode"] == "OFFLINE"

    started = client.post(
        "/api/replay/start", json={"scenario": "S1-dong-dak-lak-2025-11", "speed": 100_000}, headers=CHI_HUY
    )
    assert started.status_code == 200, started.text
    deadline = time.monotonic() + 60
    while client.get("/api/replay").json()["running"] and time.monotonic() < deadline:
        time.sleep(0.2)
    status = client.get("/api/replay").json()
    assert status["running"] is False, "lượt phát S1 chưa xong sau 60 giây"
    assert status["sent"] > 0

    r = client.post("/api/messages", json={"text": FIELD, "channel": "web"})
    assert r.status_code == 201, r.text
    assert set(r.json()) == {"ticket_code", "ack_vi", "automated"}  # F05 GĐ1: chỉ biên nhận
    incident_id = settle(client, r.json()["ticket_code"])["incident_id"]

    queue = {i["incident_id"] for i in client.get("/api/incidents").json()}
    assert incident_id in queue
    view = client.get(f"/api/incidents/{incident_id}").json()
    assert view["location"]["province"].endswith("Đắk Lắk"), view["location"]
    assert view["result_sources"], "sự vụ phải có nhãn nguồn kết quả"
    assert "rules" in view["result_sources"]
    assert view["people_count"] == 3
    assert client.get("/health").json()["mode"] == "OFFLINE"

from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.service import CommandCenter
from tests.test_api import client as client
from tests.test_center_flow import MSG_A
from tests.test_intake_concurrency import SLOW, GatedLlm


@pytest.mark.parametrize(
    "extra",
    [{"channel": "replay"}, {"received_at": "2025-11-19T21:00:00+07:00"}],
)
def test_public_form_cannot_set_channel_or_time(client, extra):
    response = client.post("/api/messages", json={"text": MSG_A, **extra})
    assert response.status_code == 422
    assert "không" in response.text
    assert len(client.app.state.center.store.messages) == 0


def test_public_reply_hides_internal_fields(client):
    response = client.post("/api/messages", json={"text": MSG_A})
    assert response.status_code == 201
    receipt = response.json()
    assert set(receipt) == {"ticket_code", "ack_vi", "automated"}
    assert len(receipt["ticket_code"]) == 6
    assert "chưa phải xác nhận cứu hộ" in receipt["ack_vi"]
    assert receipt["automated"] is True


def test_public_form_returns_before_background_extraction(settings, monkeypatch):
    llm = GatedLlm(gate_on=SLOW)
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api, "CommandCenter", lambda s: CommandCenter(s, client=llm))
    with TestClient(api.app) as client, ThreadPoolExecutor(max_workers=1) as executor:
        sent = executor.submit(client.post, "/api/messages", json={"text": MSG_A})
        try:
            assert llm.entered.wait(5)
            response = sent.result(timeout=3)
            assert response.status_code == 201
            code = response.json()["ticket_code"]
            assert client.get(f"/api/tickets/{code}").json()["status_vi"] == "Đã nhận"
            assert client.get("/api/incidents").json() == []
        finally:
            llm.release.set()

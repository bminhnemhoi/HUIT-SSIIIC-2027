"""F05 T040 (AC-F05-20): cán bộ trực nhập cuộc gọi vào cổng tiếp nhận."""

import pytest

from cuunan.domain.enums import Channel
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_api import client as client

PHONE = "0900000123"
BODY = {"text": f"Nuoc len toi mai, 3 nguoi ket o thon 2. So goi lai {PHONE}", "phone": PHONE}


def test_manual_call_requires_truc_xa(client):
    assert client.post("/api/intake/calls", json=BODY).status_code == 401
    for who in (CHI_HUY, DOI, QUAN_TRI):
        r = client.post("/api/intake/calls", json=BODY, headers=who)
        assert r.status_code == 403, who
        assert r.json()["op"] == "intake.call"
    assert len(client.app.state.center.store.messages) == 0

    r = client.post("/api/intake/calls", json=BODY, headers=TRUC)
    assert r.status_code == 201
    receipt = r.json()
    assert len(receipt["ticket_code"]) == 6
    center = client.app.state.center
    [msg] = center.store.messages.values()
    assert msg.channel == Channel.HOTLINE
    assert PHONE not in msg.text, "số điện thoại chỉ ở kho PII"
    assert msg.contact_ref is not None
    entry = next(e for e in center.ledger if e.action == "CALL:ENTERED")
    assert (entry.actor_kind, entry.actor_id) == ("human", TRUC["X-Actor-Id"])
    assert entry.payload["msg_id"] == msg.msg_id
    assert PHONE not in str(entry.payload)


@pytest.mark.parametrize("body", [{"text": "ab"}, {"text": "Nuoc len toi mai", "extra": 1}])
def test_manual_call_rejects_bad_body(client, body):
    assert client.post("/api/intake/calls", json=body, headers=TRUC).status_code == 422

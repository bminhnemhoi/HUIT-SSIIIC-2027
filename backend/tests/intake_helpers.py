"""Wait for background intake before testing the resulting incident."""

from typing import Any

from fastapi.testclient import TestClient

from cuunan.service import CommandCenter


def wait_for_incident(client: TestClient, ticket_code: str) -> str:
    center: CommandCenter = client.app.state.center
    with center._intake_turn:
        assert center._intake_turn.wait_for(lambda: ticket_code in center.store.tickets, timeout=5)
        return center.store.tickets[ticket_code]


def post_incident(client: TestClient, text: str) -> dict[str, Any]:
    response = client.post("/api/messages", json={"text": text})
    assert response.status_code == 201, response.text
    incident_id = wait_for_incident(client, response.json()["ticket_code"])
    return client.get(f"/api/incidents/{incident_id}").json()

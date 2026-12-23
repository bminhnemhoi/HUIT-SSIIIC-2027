"""Kiểm thử qua cổng tiếp nhận GĐ1 (F05): ``POST /api/messages`` chỉ trả biên nhận, tiến trình nền xử lý sau.

Kiểm thử cần sự vụ thì gửi qua ``submit`` (form người dân) hoặc ``deliver`` (kênh khác, như bộ nối kênh và trình phát
lại vẫn gọi thẳng cổng trong máy chủ). Cả hai trả về dạng ``IngestResult`` của GĐ0 để đọc ``incident_id``,
``priority``... như trước.
"""

import time
from dataclasses import asdict
from datetime import datetime
from typing import Any

from fastapi.testclient import TestClient

from cuunan.domain.enums import Channel, SenderKind
from cuunan.service import CommandCenter

WAIT_S = 10.0


def _center(client: TestClient) -> CommandCenter:
    return client.app.state.center  # pyright: ignore[reportAttributeAccessIssue]


def wait_for_incident(client: TestClient, ticket_code: str) -> str:
    """Chờ tin của mã phiếu được lập hoặc gộp vào một sự vụ; trả mã sự vụ.

    Chạy hàng chờ ngay trên luồng kiểm thử (``run_once``, đúng việc tiến trình nền làm) để không phải chờ nhịp quét
    của tiến trình nền. Tin đang được tiến trình nền xử lý dở thì chờ nó xong.
    """
    center = _center(client)
    while center.run_once() is not None:
        pass
    with center._intake_turn:  # pyright: ignore[reportPrivateUsage]
        assert center._intake_turn.wait_for(  # pyright: ignore[reportPrivateUsage]
            lambda: ticket_code in center.store.tickets, timeout=WAIT_S
        ), f"mã phiếu {ticket_code} chưa có sự vụ sau {WAIT_S} giây"
        return center.store.tickets[ticket_code]


def settle(client: TestClient, ticket_code: str) -> dict[str, Any]:
    """Kết quả xử lý của tin mang mã phiếu này, dạng ``IngestResult`` của GĐ0."""
    incident_id = wait_for_incident(client, ticket_code)
    center = _center(client)
    with center.store.lock:
        msg_id = center.intake_queue.codes[ticket_code]
        receipt = center.intake_queue.receipts[msg_id]
        inc = center.incident(incident_id)
        return {
            "msg_id": msg_id,
            "incident_id": incident_id,
            "ticket_code": ticket_code,
            "state": inc.state.value,
            "priority": inc.triage.category.value if inc.triage else None,
            "merged": not receipt.is_primary,
            "image_ids": list(center.store.messages[msg_id].attachments),
        }


def submit(
    client: TestClient, body: dict[str, Any], *, headers: dict[str, str] | None = None
) -> dict[str, Any]:
    """Gửi form người dân (201 kèm biên nhận) rồi chờ tin được xử lý."""
    response = client.post("/api/messages", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return settle(client, response.json()["ticket_code"])


def wait_for_images(client: TestClient) -> None:
    """Chờ mọi ảnh đã gửi được mô tả xong.

    Đọc trạng thái của từng ảnh, không đọc cờ ``idle``: sự vụ hiện ra trước khi việc mô tả ảnh được xếp hàng, nên lúc đó
    luồng ảnh vẫn đang rảnh.
    """
    center = _center(client)
    deadline = time.monotonic() + WAIT_S
    while time.monotonic() < deadline:
        with center.store.lock:  # trạng thái và cờ của ảnh đổi cùng lúc dưới khóa này
            if "cho_mo_ta" not in center.images.status.values():
                return
        time.sleep(0.01)
    raise AssertionError(f"ảnh chưa được mô tả sau {WAIT_S} giây")


def post_incident(client: TestClient, text: str) -> dict[str, Any]:
    """Gửi một tin qua form người dân; trả chi tiết sự vụ (như ``GET /api/incidents/{id}``)."""
    incident_id = submit(client, {"text": text})["incident_id"]
    return client.get(f"/api/incidents/{incident_id}").json()


def deliver(
    client: TestClient,
    text: str,
    channel: Channel | str,
    *,
    phone: str | None = None,
    sender_kind: SenderKind | str = SenderKind.KHONG_RO,
    received_at: datetime | None = None,
) -> dict[str, Any]:
    """Tin đến từ kênh khác form web (Zalo, SMS, tổng đài) hoặc mang giờ nhận đặt sẵn: đi thẳng vào cổng tiếp nhận
    như bộ nối kênh và trình phát lại, xử lý ngay."""
    result = _center(client).ingest(
        text, Channel(channel), received_at, sender_kind=SenderKind(sender_kind), phone=phone
    )
    out = asdict(result)
    out["image_ids"] = list(result.image_ids)
    return out

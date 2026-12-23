"""F20 T013, T022 (AC-F20-09): nghe lại tin thoại trên bàn trực. Âm thanh tổng hợp, không có giọng người."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Channel
from cuunan.store.audio import AUDIO_KEEP
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, client

__all__ = ["client"]

OGG = b"OggS" + b"\x00" * 60
AAC = b"\xff\xf1" + b"\x11" * 60


def send_voice(center, *notes: tuple[bytes, str], text: str = "") -> str:
    """Một tin thoại qua cổng tiếp nhận; trả mã tin."""
    refs = [center.audio.put(data, mime, center.now() + AUDIO_KEEP) for data, mime in notes]
    body = text or "[Tin thoại] nuoc ngap toi mai o thon 2 xa Hoa Thinh, 3 nguoi"
    msg_id = center.accept(body, Channel.TELEGRAM, contact_ref="pii://account/a1", audio_refs=refs).msg_id
    while center.run_once() is not None:
        pass
    with center._intake_turn:  # tiến trình nền của API có thể đang xử lý dở tin này
        assert center._intake_turn.wait_for(lambda: msg_id in center.store.msg_to_incident, timeout=10)
    return msg_id


@pytest.fixture
def center(client):
    return client.app.state.center


def _denials(center) -> int:
    return sum(e.action == "AUTH:TU_CHOI" for e in center.ledger)


def test_audio_playback_roles(client, center):
    msg_id = send_voice(center, (OGG, "audio/ogg"))
    for who in (TRUC, CHI_HUY):
        r = client.get(f"/api/messages/{msg_id}/audio", headers=who)
        assert (r.status_code, r.content) == (200, OGG)
        assert r.headers["content-type"] == "audio/ogg"
        assert r.headers["cache-control"] == "no-store"
        assert r.headers["x-content-type-options"] == "nosniff"
    for n, who in enumerate((DOI, QUAN_TRI), start=1):
        r = client.get(f"/api/messages/{msg_id}/audio", headers=who)
        assert r.status_code == 403
        assert r.json()["detail"] == "Cần vai Cán bộ trực xã hoặc Người chỉ huy để nghe âm thanh gốc"
        assert _denials(center) == n
    assert client.get(f"/api/messages/{msg_id}/audio").status_code == 401  # kể cả ở chế độ demo


def test_each_voice_note_of_a_message_can_be_played(client, center):
    msg_id = send_voice(center, (OGG, "audio/ogg"), (AAC, "audio/aac"))
    second = client.get(f"/api/messages/{msg_id}/audio?index=1", headers=TRUC)
    assert (second.content, second.headers["content-type"]) == (AAC, "audio/aac")
    assert client.get(f"/api/messages/{msg_id}/audio?index=2", headers=TRUC).status_code == 404
    incident_id = center.store.msg_to_incident[msg_id]
    (row,) = client.get(f"/api/incidents/{incident_id}", headers=TRUC).json()["requests"]
    assert (row["has_voice"], row["voice_count"]) == (True, 2)


def test_message_without_voice_is_404(client, center):
    msg_id = center.accept("nuoc ngap toi mai o thon 2 xa Hoa Thinh, 3 nguoi", Channel.WEB).msg_id
    for unknown in (msg_id, "msg-khong-co"):
        assert client.get(f"/api/messages/{unknown}/audio", headers=TRUC).status_code == 404

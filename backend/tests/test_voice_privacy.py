"""F20 US5 (AC-F20-19, AC-F20-21): âm thanh chỉ ở kho riêng, xóa có người chịu trách nhiệm và đúng hạn lưu."""

from __future__ import annotations

import hashlib
from datetime import timedelta

import pytest

from cuunan.domain.enums import IncidentState
from cuunan.domain.models import state_unlocked
from cuunan.service import CommandCenter
from cuunan.service.voice import VoiceKeptError
from cuunan.store.audio import AudioPurgedError
from tests.durable_tools import durable, kill
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, client
from tests.test_api_audio import AAC, OGG, send_voice
from tests.test_data_requests import admin

__all__ = ["admin", "client"]

S = IncidentState


def _purged(center) -> list:
    return [e for e in center.ledger if e.action == "AUDIO_PURGED"]


def _close(center, msg_id: str, state: IncidentState = S.RESOLVED) -> None:
    """Đưa sự vụ về trạng thái đóng ngay tại giờ hiện tại, không qua cả chuỗi điều đội."""
    inc = center.store.incidents[center.store.msg_to_incident[msg_id]]
    with state_unlocked():
        inc.state = state
    inc.last_update_at = center.now()


def test_audio_never_in_ledger_or_outbound(client):
    center = client.app.state.center
    msg_id = send_voice(center, (OGG, "audio/ogg"))
    incident_id = center.store.msg_to_incident[msg_id]
    (ref,) = center.store.messages[msg_id].attachments
    ledger = "".join(e.model_dump_json() for e in center.ledger)
    detail = client.get(f"/api/incidents/{incident_id}", headers=TRUC).text
    for text in (ledger, detail):
        assert ref not in text
        assert "OggS" not in text
    assert '"has_audio":true' in ledger


def test_purge_requires_quan_tri_and_reason(client):
    center = client.app.state.center
    msg_id = send_voice(center, (OGG, "audio/ogg"))
    url = f"/api/messages/{msg_id}/audio/purge"
    for who in (TRUC, CHI_HUY, DOI):
        assert client.post(url, json={"reason": "rut_dong_y"}, headers=who).status_code == 403
    assert client.post(url, json={}, headers=QUAN_TRI).status_code == 422
    assert client.post(url, json={"reason": "khac", "note": "  "}, headers=QUAN_TRI).status_code == 422
    assert client.get(f"/api/messages/{msg_id}/audio", headers=TRUC).content == OGG
    assert _purged(center) == []

    body = {"reason": "khac", "note": "Người gửi gọi lại từ 0900000456 xin xóa"}
    assert client.post(url, json=body, headers=QUAN_TRI).json() == {"msg_id": msg_id, "purged": True}
    r = client.get(f"/api/messages/{msg_id}/audio", headers=TRUC)
    assert (r.status_code, r.json()["detail"]) == (410, "Âm thanh đã xóa theo hạn lưu")
    assert client.post(url, json=body, headers=QUAN_TRI).json() == {"msg_id": msg_id, "purged": False}
    (entry,) = _purged(center)
    assert (entry.actor_id, entry.incident_id) == ("quan-tri-d", center.store.msg_to_incident[msg_id])
    assert entry.payload == {
        "msg_id": msg_id,
        "role": "quan_tri",
        "audio_sha256_16": [hashlib.sha256(OGG).hexdigest()[:16]],
        "reason": "khac",
        "note": "Người gửi gọi lại từ [SĐT] xin xóa",
    }
    assert "thon 2" in center.store.messages[msg_id].text  # chữ của tin và sự vụ không đổi


@pytest.mark.parametrize("state", [S.RESOLVED, S.REJECTED])
def test_overdue_counts_from_closing_not_from_receiving(center, clock, admin, state):
    """Hạn lưu là 30 ngày sau khi đóng sự vụ: vụ còn mở thì giữ, dù tin nhận đã lâu."""
    msg_id = send_voice(center, (OGG, "audio/ogg"), (AAC, "audio/aac"))
    clock.advance(hours=24 * 40)
    assert center.voice.overdue(admin) == []
    with pytest.raises(VoiceKeptError):
        center.voice.purge(msg_id, "het_han_luu", None, admin)
    _close(center, msg_id, state)
    clock.advance(hours=24 * 30 - 1)
    assert center.voice.overdue(admin) == []
    clock.advance(hours=1)
    (row,) = center.voice.overdue(admin)
    assert row == {
        "msg_id": msg_id,
        "incident_id": center.store.msg_to_incident[msg_id],
        "due_at": center.now(),
    }
    assert center.voice.purge(msg_id, "het_han_luu", None, admin) is True
    assert center.voice.overdue(admin) == []
    assert "note" not in _purged(center)[0].payload


def test_same_recording_in_an_open_incident_is_kept(center, clock, admin):
    """Người dân gửi lại cùng bản ghi âm: kho chỉ có một bản, nên vụ đã đóng không được xóa mất bản của vụ đang mở."""
    old = send_voice(center, (OGG, "audio/ogg"))
    _close(center, old)
    clock.advance(hours=24 * 31)
    new = send_voice(center, (OGG, "audio/ogg"), text="[Tin thoại] lại ngập ở thôn 5 xã Sơn Thành, 2 người")
    assert center.store.msg_to_incident[new] != center.store.msg_to_incident[old]
    assert center.voice.overdue(admin) == []
    with pytest.raises(VoiceKeptError):
        center.voice.purge(old, "het_han_luu", None, admin)


def test_shared_recording_is_kept_until_the_last_incident_expires(center, clock, admin):
    first = send_voice(center, (OGG, "audio/ogg"))
    clock.advance(hours=24)
    second = send_voice(
        center, (OGG, "audio/ogg"), text="[Tin thoại] lại ngập ở thôn 5 xã Sơn Thành, 2 người"
    )
    _close(center, second)
    clock.advance(hours=24 * 10)
    _close(center, first)  # tin đến trước nhưng sự vụ đóng sau
    clock.advance(hours=24 * 25)
    assert center.voice.overdue(admin) == []
    clock.advance(hours=24 * 5)
    assert {r["msg_id"] for r in center.voice.overdue(admin)} == {first, second}


def test_overdue_list_is_for_quan_tri_and_carries_no_citizen_text(client):
    center = client.app.state.center
    msg_id = send_voice(center, (OGG, "audio/ogg"))
    _close(center, msg_id)
    inc = center.store.incidents[center.store.msg_to_incident[msg_id]]
    inc.first_reported_at -= timedelta(days=31)
    inc.last_update_at -= timedelta(days=31)
    for who in (TRUC, CHI_HUY, DOI):
        assert client.get("/api/audio/overdue", headers=who).status_code == 403
    (row,) = client.get("/api/audio/overdue", headers=QUAN_TRI).json()
    assert set(row) == {"msg_id", "incident_id", "due_at"}
    assert row["msg_id"] == msg_id


def test_purge_survives_restart(settings, clock, admin):
    first = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    msg_id = send_voice(first, (OGG, "audio/ogg"))
    assert first.voice.purge(msg_id, "rut_dong_y", None, admin) is True
    (ref,) = first.store.messages[msg_id].attachments
    kill(first)
    second = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    with pytest.raises(AudioPurgedError):
        second.audio.get(ref)
    assert second.voice.purge(msg_id, "rut_dong_y", None, admin) is False

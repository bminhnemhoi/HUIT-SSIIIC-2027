"""F20 US5 (AC-F20-19, AC-F20-21): âm thanh chỉ ở kho riêng, xóa có người chịu trách nhiệm và đúng hạn lưu."""

from __future__ import annotations

import hashlib
import threading
import time
from datetime import timedelta
from types import SimpleNamespace

import pytest

from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel, IncidentState, Priority, ResultSource
from cuunan.domain.models import state_unlocked
from cuunan.extraction.asr import AsrCache
from cuunan.fusion.adjudicate import Adjudication
from cuunan.service import CommandCenter
from cuunan.service.voice import VoiceKeptError
from cuunan.store.audio import AudioPurgedError
from tests.asr_tools import HELP_VOICE, drain, said, send, tone, use_fake
from tests.durable_tools import durable, kill
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, client
from tests.test_api_audio import AAC, OGG, send_voice
from tests.test_center_flow import BORDER_FIRST, BORDER_SECOND
from tests.test_data_requests import admin
from tests.test_extraction_service import FIELDS, FakeLlm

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


class CloudLlm(FakeLlm):
    """Mô hình đám mây giả: ghi lại đúng những gì sẽ ra khỏi máy."""

    provider = "anthropic"
    cloud = True

    def __init__(self) -> None:
        super().__init__(FIELDS)
        self.sent: list[str] = []

    def extract(self, text, *, large=False):
        self.sent.append(text)
        return super().extract(text, large=large)


CALL = said("Alo tui là bà Lan, số không chín không không không không không một hai ba", HELP_VOICE)


def test_only_the_masked_transcript_may_leave_online(settings, clock, monkeypatch):
    """AC-F20-19: ONLINE, dữ liệu khai báo tổng hợp: chữ đã che số và tên đi qua POL-003; không có âm thanh hay khóa."""
    llm = CloudLlm()
    online = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    center = CommandCenter(online, client=llm, clock=clock)
    use_fake(center, {tone(1): CALL})
    asked: list[str] = []
    check = center.policy.check

    def spy(action):
        if action.action == "GOI_LLM_DAM_MAY":
            asked.append(action.payload["text"])
        return check(action)

    monkeypatch.setattr(center.policy, "check", spy)
    msg_id = send(center, tone(1))
    (sent,) = llm.sent
    assert asked == [sent]
    assert "xã Hòa Thịnh" in sent
    for secret in ("Lan", "0900000123", "một hai ba", "pii://", "RIFF"):
        assert secret not in sent
    ledger = "".join(e.model_dump_json() for e in center.ledger)
    for secret in ("Mỹ Xuân", "0900000123", center.store.messages[msg_id].attachments[0], "RIFF"):
        assert secret not in ledger


def test_real_voice_never_reaches_a_cloud_model(settings, clock):
    """FR-017: dữ liệu không khai báo tổng hợp thì bản phiên âm ở lại máy, cả khi ONLINE; tin chữ vẫn như cũ."""
    llm = CloudLlm()
    real = settings.model_copy(update={"mode": OperatingMode.ONLINE, "data_synthetic": False})
    center = CommandCenter(real, client=llm, clock=clock)
    use_fake(center, {tone(2): CALL})
    msg_id = send(center, tone(2))
    assert llm.sent == []
    assert center.store.transcripts[msg_id].synthetic is False
    inc = center.incident(center.store.msg_to_incident[msg_id])
    assert inc.requests[0].source == ResultSource.RULES
    assert inc.triage.category == Priority.P1
    center.ingest("nha o xa Hoa Thinh, nuoc vo san, 3 nguoi", Channel.WEB)
    assert len(llm.sent) == 1


@pytest.mark.parametrize("synthetic", [True, False])
def test_real_voice_is_not_judged_by_a_cloud_model(settings, clock, monkeypatch, synthetic):
    """FR-017 ở bước phân xử cặp tin: cặp có một tin thoại thật thì không cặp nào ra khỏi máy."""
    judged: list[tuple[str, str]] = []

    def judge(first, second, **_):
        judged.append((first, second))
        return Adjudication(None, "timeout")

    monkeypatch.setattr("cuunan.service.center.adjudicate_pair", judge)
    online = settings.model_copy(
        update={"mode": OperatingMode.ONLINE, "data_synthetic": synthetic, "dedup_adjudication": "goi_y"}
    )
    center = CommandCenter(online, use_configured_client=False, clock=clock)
    center._pair_writer = SimpleNamespace(cloud=True, model="gia")  # pyright: ignore[reportAttributeAccessIssue]
    use_fake(center, {tone(5): said(BORDER_FIRST)})
    send(center, tone(5), phone="0900000301")
    clock.advance(minutes=30)
    center.ingest(BORDER_SECOND, Channel.ZALO, phone="0900000302")
    assert len(judged) == (1 if synthetic else 0)


def test_placeholder_is_never_sent_to_any_model(settings, clock):
    """Chưa nghe được thì không có gì để hỏi: mô hình chỉ có thể nghĩ ra lời người gọi."""
    llm = CloudLlm()
    online = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    center = CommandCenter(online, client=llm, clock=clock)
    send(center, tone(3))
    center.ingest_audio(b"", "audio/wav", too_large=True)
    drain(center)
    assert llm.sent == []


def test_a_new_session_forgets_what_was_heard(center, commander):
    use_fake(center, {tone(4): CALL}, AsrCache())
    send(center, tone(4))
    assert center.asr.status()["cache_entries"] == 1
    center.reset_demo(commander)
    assert center.asr.status()["cache_entries"] == 0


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


def test_words_heard_while_the_audio_is_being_purged_are_not_cached(center, admin):
    """Người gửi rút đồng ý lúc máy đang nghe: bản phiên âm chưa che số không được ở lại bộ đệm."""
    engine = use_fake(center, {tone(6): CALL})
    engine.gate = threading.Event()
    msg_id = center.ingest_audio(tone(6), "audio/wav").receipt.msg_id
    listening = threading.Thread(target=drain, args=(center,))
    listening.start()
    while not engine.calls:
        time.sleep(0.01)
    assert center.voice.purge(msg_id, "rut_dong_y", None, admin) is True
    engine.gate.set()
    listening.join(20)
    assert center.store.transcripts[msg_id].text, "chữ của tin được giữ, đã che số"
    assert center.asr.status()["cache_entries"] == 0

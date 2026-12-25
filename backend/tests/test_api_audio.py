"""F20 T013, T022, T023 (AC-F20-09, AC-F20-10): gửi tin thoại, nghe lại và đọc bản phiên âm trên bàn trực.

Âm thanh tổng hợp, không có giọng người; bản phiên âm do bộ nhận dạng giả của kiểm thử trả về."""

from __future__ import annotations

import asyncio
from typing import cast

import pytest
from fastapi import Request

from cuunan.api import routes_voice
from cuunan.domain.enums import Channel
from cuunan.store.audio import AUDIO_KEEP, AudioVault
from tests.asr_tools import HELP_VOICE, entries, said, tone, use_fake
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, client

__all__ = ["client"]

OGG = b"OggS" + b"\x00" * 60
AAC = b"\xff\xf1" + b"\x11" * 60


def send_voice(center, *notes: tuple[bytes, str], text: str = "") -> str:
    """Một tin thoại qua cổng tiếp nhận; trả mã tin."""
    refs = [center.audio.put(data, mime, center.now() + AUDIO_KEEP) for data, mime in notes]
    body = text or "[Tin thoại] nuoc ngap toi mai o thon 2 xa Hoa Thinh, 3 nguoi"
    msg_id = center.accept(body, Channel.TELEGRAM, contact_ref="pii://account/a1", audio_refs=refs).msg_id
    settle(center, msg_id)
    return msg_id


def settle(center, msg_id: str) -> None:
    while center.run_once() is not None:
        pass
    with center._intake_turn:  # tiến trình nền của API có thể đang xử lý dở tin này
        assert center._intake_turn.wait_for(lambda: msg_id in center.store.msg_to_incident, timeout=10)


def upload(client, audio: bytes, mime: str = "audio/wav", **headers: str) -> dict:
    """Gửi tin thoại như trang web của người dân, chờ xử lý xong; trả biên nhận kèm mã tin."""
    center = client.app.state.center
    before = set(center.store.messages)
    r = client.post("/api/messages/audio", content=audio, headers={"Content-Type": mime, **headers})
    assert r.status_code == 202, r.text
    new = set(center.store.messages) - before
    for msg_id in new:
        settle(center, msg_id)
    return {**r.json(), "new": sorted(new)}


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


# --- T022: gửi tin thoại
def test_upload_gives_a_ticket_then_a_transcript(client, center):
    use_fake(center, {tone(1): said("Alo cứu với", (HELP_VOICE, 0.5))})
    got = upload(client, tone(1), **{"X-Sender-Phone": "0900000321", "X-Sender-Kind": "nan_nhan"})
    assert set(got) == {"ticket_code", "ack_vi", "automated", "transcript_status", "ask_text_vi", "new"}
    assert (got["transcript_status"], got["ask_text_vi"]) == ("dang_xu_ly", None)
    assert got["ticket_code"] in got["ack_vi"]
    assert client.get(f"/api/tickets/{got['ticket_code']}").status_code == 200

    (msg_id,) = got["new"]
    msg = center.store.messages[msg_id]
    assert (msg.sender_kind.value, center.vault.reveal(msg.contact_ref)) == ("nan_nhan", "0900000321")
    incident_id = center.store.msg_to_incident[msg_id]
    (row,) = client.get(f"/api/incidents/{incident_id}", headers=TRUC).json()["requests"]
    heard = row["transcript"]
    assert set(heard) == {
        "audio_available", "duration_s", "engine", "model_version", "params_version", "source", "synthetic",
        "placeholder", "segments", "reread_fields",
    }  # fmt: skip
    assert (heard["audio_available"], heard["source"], heard["placeholder"]) == (True, "live", False)
    assert [s["text"] for s in heard["segments"]] == ["Alo cứu với", HELP_VOICE]
    assert [s["confidence"] for s in heard["segments"]] == [0.95, 0.5]
    assert set(heard["reread_fields"]) == {f["field"] for f in row["reread"]} >= {"people_count", "hazard"}
    assert client.get(f"/api/messages/{msg_id}/audio", headers=TRUC).content == tone(1)

    again = upload(client, tone(1), **{"X-Sender-Phone": "0900000322"})
    row = client.get(f"/api/incidents/{center.store.msg_to_incident[again['new'][0]]}", headers=TRUC).json()
    assert {r["transcript"]["source"] for r in row["requests"] if r["report_id"] in again["new"]} == {
        "cached"
    }


def test_transcript_is_hidden_from_a_team_and_from_a_bare_reader(client, center):
    use_fake(center, {tone(2): said(HELP_VOICE)})
    (msg_id,) = upload(client, tone(2))["new"]
    url = f"/api/incidents/{center.store.msg_to_incident[msg_id]}"
    assert "Mỹ Xuân" in client.get(url, headers=TRUC).text
    assert "Mỹ Xuân" not in client.get(url, headers=DOI).text


def test_purged_audio_is_marked_unavailable(client, center):
    use_fake(center, {tone(3): said(HELP_VOICE)})
    (msg_id,) = upload(client, tone(3))["new"]
    body = {"reason": "rut_dong_y", "note": "người gửi xin xóa"}
    assert client.post(f"/api/messages/{msg_id}/audio/purge", json=body, headers=QUAN_TRI).json()["purged"]
    incident_id = center.store.msg_to_incident[msg_id]
    (row,) = client.get(f"/api/incidents/{incident_id}", headers=TRUC).json()["requests"]
    assert row["transcript"]["audio_available"] is False
    assert center.asr.status()["cache_entries"] == 0, "bản phiên âm chưa che trong bộ đệm mất cùng âm thanh"


def test_engine_missing_is_calm_and_keeps_the_note(client, center):
    """Đường sẽ gặp ở Chung kết: chưa cài bộ nhận dạng. Người gửi có mã phiếu và biết cần nhắn chữ; bàn trực biết vì sao."""
    got = upload(client, tone(4))
    assert got["transcript_status"] == "giu_cho"
    assert got["ask_text_vi"].startswith(
        f"Mã {got['ticket_code']}: hệ thống chưa nghe được tin thoại. Vui lòng nhắn chữ:"
    )
    (item,) = client.get("/api/needs-review", headers=TRUC).json()
    assert item["reason_vi"] == "Chưa bật nhận dạng giọng nói, tin thoại chờ người nghe"
    (msg_id,) = got["new"]
    assert client.get(f"/api/messages/{msg_id}/audio", headers=TRUC).content == tone(4)
    asr = client.get("/health").json()["asr"]
    assert asr == {
        "engine": "none",
        "model_version": None,
        "ready": False,
        "cache_entries": 0,
        "reason": None,
        "note": "Chưa bật nhận dạng giọng nói, tin thoại chờ người nghe",
    }


def test_a_file_too_big_to_transcribe_asks_for_text_at_once(client, center):
    """Âm thanh trên ``asr_max_bytes`` được giữ, nhưng đã biết ngay là máy sẽ không nghe."""
    use_fake(center, {}, max_bytes=100)
    got = upload(client, tone(6))
    assert (got["transcript_status"], bool(got["ask_text_vi"])) == ("giu_cho", True)
    assert client.get(f"/api/messages/{got['new'][0]}/audio", headers=TRUC).content == tone(6)


@pytest.mark.parametrize(
    ("audio", "mime", "text"),
    [
        (b"khong phai am thanh" * 20, "text/plain", "[Tin thoại không đọc được]"),
        (b"\xff\xd8\xff\xe0" + b"\x00" * 60, "audio/wav", "[Tin thoại không đọc được]"),
        (b"RIFF" + b"\x00" * 900, "audio/wav", "[Tin thoại quá lớn, không nhận được]"),
    ],
    ids=["khong-phai-am-thanh", "anh-khai-la-am-thanh", "qua-tran"],
)
def test_unusable_upload_is_still_recorded(client, center, monkeypatch, audio, mime, text):
    """AC-F20-10: không trả 4xx, tin có mã phiếu và vào hàng "Cần người xem"."""
    monkeypatch.setattr(routes_voice, "MAX_VOICE_BODY", 600)
    use_fake(center, {})
    got = upload(client, audio, mime)
    assert (got["transcript_status"], bool(got["ask_text_vi"])) == ("giu_cho", True)
    msg = center.store.messages[got["new"][0]]
    assert (msg.text, msg.attachments) == (text, [])
    (item,) = client.get("/api/needs-review", headers=TRUC).json()
    assert (item["msg_id"], item["reason"]) == (msg.msg_id, "khong_co_am_thanh")
    assert item["reason_vi"] == "Không nhận được tệp tin thoại; cần gọi lại người gửi"
    (rejected,) = entries(center, "MSG:ATTACHMENT_REJECTED")
    assert rejected["msg_id"] == msg.msg_id


def test_an_endless_upload_is_cut_while_reading(monkeypatch):
    """Trần kích thước áp trong lúc đọc: bỏ byte đã giữ khi quá trần, và thôi đọc hẳn sau bốn lần trần."""
    monkeypatch.setattr(routes_voice, "MAX_VOICE_BODY", 600)
    read = 0

    class Endless:
        async def stream(self):
            nonlocal read
            while read < 100_000:
                read += 100
                yield bytes(100)

    body = asyncio.run(routes_voice._audio_body(cast(Request, Endless())))
    assert (body.data, body.too_large) == (b"", True)
    assert read <= 4 * 600 + 100


def test_missing_audio_is_the_only_refusal(client, center):
    r = client.post("/api/messages/audio", headers={"Content-Type": "audio/wav"})
    assert (r.status_code, r.json()["detail"]) == (422, "Thiếu tệp âm thanh")
    assert not center.store.messages


def test_browser_recording_is_accepted_by_its_declared_type(client, center):
    webm = b"\x1a\x45\xdf\xa3" + b"\x01" * 60
    use_fake(center, {webm: said(HELP_VOICE)})
    (msg_id,) = upload(client, webm, "audio/webm;codecs=opus")["new"]
    r = client.get(f"/api/messages/{msg_id}/audio", headers=TRUC)
    assert (r.headers["content-type"], r.content) == ("audio/webm", webm)


@pytest.mark.parametrize("mime", ["", "application/octet-stream", "video/webm"])
@pytest.mark.parametrize(
    ("head", "stored"),
    [
        (b"\x1a\x45\xdf\xa3", "audio/webm"),
        (b"\x00\x00\x00\x20ftypiso5", "audio/mp4"),
        (b"\x00\x00\x00\x18ftyp3gp4", "audio/mp4"),
        (b"fLaC\x00\x00\x00\x22", "audio/flac"),
    ],
)
def test_recording_with_a_wrong_or_missing_type_is_kept(client, center, head, stored, mime):
    """Điện thoại ghi webm, mp4 mà khai sai hay không khai kiểu: bỏ âm thanh là mất lời kêu cứu."""
    audio = head + b"\x01" * 60
    r = client.post("/api/messages/audio", content=audio, headers={"Content-Type": mime} if mime else {})
    assert r.status_code == 202
    (msg_id,) = center.store.messages
    settle(center, msg_id)
    heard = client.get(f"/api/messages/{msg_id}/audio", headers=TRUC)
    assert (heard.content, heard.headers["content-type"]) == (audio, stored)


def test_retried_upload_is_one_message(client, center):
    engine = use_fake(center, {tone(5): said(HELP_VOICE)})
    key = {"Idempotency-Key": "tin-thoai-1"}
    first, second = upload(client, tone(5), **key), upload(client, tone(5), **key)
    assert second["ticket_code"] == first["ticket_code"]
    assert (second["transcript_status"], second["new"]) == ("xong", [])
    assert engine.calls == 1


def test_full_disk_never_loses_a_voice_note(client, center, monkeypatch, tmp_path):
    """Đĩa đầy: người gửi vẫn có mã phiếu, bàn trực vẫn thấy tin và nghe được âm thanh."""
    center.audio = AudioVault(tmp_path / "audio")

    def full(*_: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr("cuunan.store.audio.os.replace", full)
    got = upload(client, tone(7))
    assert client.get(f"/api/messages/{got['new'][0]}/audio", headers=TRUC).content == tone(7)
    assert len(client.get("/api/needs-review", headers=TRUC).json()) == 1


def test_lost_audio_file_is_said_plainly(client, center):
    """Tệp âm thanh mất trên đĩa (đĩa hỏng, hay chưa kịp ghi thì máy tắt): báo không còn, không phải lỗi máy chủ."""
    gone = "pii://audio/0123456789abcdef"
    msg_id = center.accept("[Tin thoại]", Channel.TELEGRAM, audio_refs=[gone]).msg_id
    settle(center, msg_id)
    assert client.get(f"/api/messages/{msg_id}/audio", headers=TRUC).status_code == 404
    (item,) = client.get("/api/needs-review", headers=TRUC).json()
    assert (item["msg_id"], item["reason"]) == (msg_id, "khong_co_am_thanh")
    body = {"reason": "rut_dong_y"}
    r = client.post(f"/api/messages/{msg_id}/audio/purge", json=body, headers=QUAN_TRI)
    assert (r.status_code, r.json()["purged"]) == (200, False)

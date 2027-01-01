"""Ảnh của form người dân tải lên trước khi gửi tin (F05 T038; specs/005-multichannel-intake/contracts/intake-http.md mục 2)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.api import routes_attachments
from cuunan.service.center import CommandCenter
from cuunan.store.staged import StagedImages
from tests.test_image_intake import jpeg_b64

TEXT = "Nhà em ở thôn Phú Thứ xã Hòa Thịnh, nước vào nhà, cần giúp"
CHI_HUY = {"X-Actor-Id": "chi-huy-01", "X-Actor-Role": "chi_huy"}


def jpeg(seed: int = 1) -> bytes:
    return base64.b64decode(jpeg_b64(seed))


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def upload(c: TestClient, data: bytes, mime: str = "image/jpeg") -> str:
    r = c.post("/api/attachments", content=data, headers={"content-type": mime})
    assert r.status_code == 201, r.text
    return r.json()["attachment_id"]


def center(c: TestClient):
    return c.app.state.center  # type: ignore[attr-defined]


def images_of_last_message(c: TestClient) -> list[str]:
    msg = list(center(c).store.messages.values())[-1]
    return [center(c).images.attachments[i].sha256 for i in msg.attachments]


def test_uploaded_photos_travel_with_the_message(client):
    """Tải trước hai ảnh rồi gửi tin kèm mã: tin mang đúng hai ảnh, theo thứ tự, và biên nhận nói đã nhận hai ảnh."""
    ids = [upload(client, jpeg(1)), upload(client, jpeg(2))]
    assert ids[0] == hashlib.sha256(jpeg(1)).hexdigest()
    r = client.post("/api/messages", json={"text": TEXT, "attachment_ids": ids})
    assert r.status_code == 201
    assert r.json()["images_received"] == 2
    msg = list(center(client).store.messages.values())[-1]
    atts = [center(client).images.attachments[i] for i in msg.attachments]
    assert [(a.width, a.height, a.exif_stripped) for a in atts] == [(640, 480, True)] * 2
    assert atts[0].sha256 != atts[1].sha256


def test_the_raw_photo_waits_in_memory_only(client, settings):
    """Ảnh gốc còn EXIF: chưa gửi tin thì không có tệp nào trên đĩa."""
    upload(client, jpeg(3))
    assert not [p for p in settings.media_dir.rglob("*") if p.is_file()]


@pytest.mark.parametrize("missing", ["0" * 64, "khong-phai-ma"])
def test_an_unknown_photo_never_blocks_the_words(client, missing):
    """Máy chủ khởi động lại hay ảnh quá hạn giữ: vẫn nhận lời kêu cứu, và nói thật là không có ảnh."""
    r = client.post("/api/messages", json={"text": TEXT, "attachment_ids": [missing]})
    assert r.status_code == 201
    assert r.json()["images_received"] == 0
    assert images_of_last_message(client) == []


def test_only_photos_and_none_left_asks_for_words(client):
    before = len(center(client).store.messages)
    r = client.post("/api/messages", json={"attachment_ids": ["0" * 64]})
    assert r.status_code == 422
    assert "Hãy chọn lại ảnh hoặc nhắn vài chữ" in r.json()["detail"]
    assert len(center(client).store.messages) == before


def test_photo_only_message_is_accepted(client):
    r = client.post("/api/messages", json={"attachment_ids": [upload(client, jpeg(4))]})
    assert r.status_code == 201
    assert r.json()["images_received"] == 1


def test_resending_with_the_same_key_is_one_message(client):
    """Mất mạng sau khi máy chủ đã nhận: gửi lại cùng khóa, cùng mã ảnh thì trả lại mã phiếu cũ, không thêm tin hay ảnh."""
    body = {"text": TEXT, "attachment_ids": [upload(client, jpeg(5))]}
    head = {"Idempotency-Key": "gui-lai-anh-0001"}
    first = client.post("/api/messages", json=body, headers=head).json()
    again = client.post("/api/messages", json=body, headers=head).json()
    assert again == first
    assert len(center(client).store.messages) == 1
    assert len(center(client).images.attachments) == 1


@pytest.mark.parametrize(
    "data", [b"%PDF-1.7 khong phai anh", b"OggS\x00\x02am thanh", b"MZ\x90\x00", b"<svg xmlns='x'/>"]
)
def test_other_files_are_refused_by_content(client, data):
    r = client.post("/api/attachments", content=data, headers={"content-type": "image/jpeg"})
    assert r.status_code == 415
    assert "không phải ảnh" in r.json()["detail"]


def test_an_empty_upload_is_refused(client):
    assert client.post("/api/attachments", content=b"").status_code == 422


def test_an_iphone_photo_is_kept_even_if_the_server_cannot_read_it(client):
    """HEIC nằm trong hợp đồng: giữ làm tệp và gắn cờ cho người trực, không báo sai loại."""
    heic = b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic" + b"\x00" * 64
    r = client.post(
        "/api/messages", json={"text": TEXT, "attachment_ids": [upload(client, heic, "image/heic")]}
    )
    assert r.json()["images_received"] == 1
    (att,) = center(client).images.attachments.values()
    assert att.mime == "khac"


def test_too_large_a_photo_is_refused_while_reading(client, monkeypatch):
    """Trần đếm trên byte thật nhận được, kể cả thân gửi từng khúc không báo trước độ dài."""
    monkeypatch.setattr(routes_attachments, "MAX_ATTACHMENT_BYTES", 5000)
    data = jpeg(6)
    assert len(data) > 5000
    whole = client.post("/api/attachments", content=data)
    chunks = client.post("/api/attachments", content=(data[i : i + 1000] for i in range(0, len(data), 1000)))
    for r in (whole, chunks):
        assert r.status_code == 413
        assert "quá lớn" in r.json()["detail"]
    assert client.post("/api/attachments", content=data[:5000]).status_code == 201


def test_ten_photos_counting_both_ways_of_sending(client):
    image = {"mime": "image/jpeg", "data_b64": jpeg_b64(1)}
    body = {"text": TEXT, "images": [image] * 5, "attachment_ids": ["0" * 64] * 6}
    r = client.post("/api/messages", json=body)
    assert r.status_code == 422
    assert "tối đa 10 ảnh" in r.text


def test_a_new_session_forgets_waiting_photos(client):
    key = upload(client, jpeg(7))
    assert client.post("/api/demo/reset", headers=CHI_HUY).status_code == 200
    assert center(client).images.staged.get(key) is None


def test_waiting_photos_expire_and_never_fill_the_memory():
    """Ảnh không đi với tin nào thì quá 30 phút là bỏ; bị gửi dồn thì bỏ ảnh cũ nhất, giữ ảnh mới nhất."""
    now = [0.0]
    staged = StagedImages(ttl_s=60, max_bytes=100, clock=lambda: now[0])
    old = staged.put(b"a" * 60, "image/jpeg")
    now[0] = 30
    new = staged.put(b"b" * 60, "image/jpeg")
    assert staged.get(old) is None  # quá trần bộ nhớ
    assert staged.get(new) is not None
    now[0] = 89.9
    assert staged.get(new) is not None
    now[0] = 90
    assert staged.get(new) is None


def test_uploading_the_same_photo_again_keeps_it_longer():
    now = [0.0]
    staged = StagedImages(ttl_s=60, clock=lambda: now[0])
    key = staged.put(b"a", "image/jpeg")
    now[0] = 50
    assert staged.put(b"a", "image/jpeg") == key
    now[0] = 100
    assert staged.get(key) is not None


def test_an_unsent_photo_leaves_memory_even_when_nobody_uploads_again(settings):
    """Ảnh gốc còn EXIF có vị trí: máy chủ vắng khách cũng phải bỏ đúng hạn, không đợi lần tải lên kế tiếp."""
    now = [0.0]
    desk = CommandCenter(settings)
    desk.images.staged = staged = StagedImages(ttl_s=60, clock=lambda: now[0])
    staged.put(b"a", "image/jpeg")

    async def some_beats() -> None:
        task = asyncio.create_task(api._probe_forever(desk, 0.01))
        await asyncio.sleep(0.2)
        task.cancel()

    asyncio.run(some_beats())
    assert len(staged._items) == 1  # chưa tới hạn
    now[0] = 60
    asyncio.run(some_beats())
    assert not staged._items


@pytest.mark.parametrize("text", [TEXT, ""], ids=["co_chu", "chi_anh"])
def test_resending_after_the_waiting_photos_expired_is_still_one_message(client, text):
    """Trả lời của lần đầu bị mất, người dân có mạng lại sau 30 phút: ảnh tạm đã hết hạn nhưng tin thì đã nhận rồi."""
    now = [0.0]
    center(client).images.staged = StagedImages(ttl_s=60, clock=lambda: now[0])
    body = {"text": text, "attachment_ids": [upload(client, jpeg(6)), upload(client, jpeg(7))]}
    head = {"Idempotency-Key": "gui-lai-sau-han-01"}
    first = client.post("/api/messages", json=body, headers=head)
    assert first.json()["images_received"] == 2
    now[0] = 61.0
    again = client.post("/api/messages", json=body, headers=head)
    assert again.status_code == 201, again.text
    assert again.json() == first.json()  # cùng mã phiếu, và vẫn nói đúng là đã nhận hai ảnh
    assert len(center(client).store.messages) == 1
    actions = [e.action for e in center(client).ledger]
    assert "MSG:IDEMPOTENCY_MISMATCH" not in actions


def test_the_same_key_with_other_photos_is_a_new_message(client):
    """Cùng khóa mà ảnh khác là tin khác: không bao giờ nuốt một tin kêu cứu."""
    head = {"Idempotency-Key": "gui-lai-anh-0002"}
    first = client.post(
        "/api/messages", json={"text": TEXT, "attachment_ids": [upload(client, jpeg(8))]}, headers=head
    )
    other = client.post(
        "/api/messages", json={"text": TEXT, "attachment_ids": [upload(client, jpeg(9))]}, headers=head
    )
    assert other.json()["ticket_code"] != first.json()["ticket_code"]
    assert len(center(client).store.messages) == 2


def test_a_known_key_does_not_let_an_empty_message_in(client):
    """Khóa đã dùng mà nội dung là ảnh khác, đã hết hạn: không còn gì để nhận, phải bảo người dân chọn lại ảnh."""
    head = {"Idempotency-Key": "gui-lai-anh-0003"}
    client.post("/api/messages", json={"attachment_ids": [upload(client, jpeg(10))]}, headers=head)
    r = client.post("/api/messages", json={"attachment_ids": ["0" * 64]}, headers=head)
    assert r.status_code == 422
    assert "Hãy chọn lại ảnh" in r.json()["detail"]
    assert len(center(client).store.messages) == 1

"""Giới hạn thân yêu cầu (F21 contracts/image-api.md: quá 40 MB thì 413 và không tạo tin) với cả thân gửi từng khúc,
loại không báo trước độ dài. Trần thật được thu nhỏ để kiểm thử không phải dựng 40 MB."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import body_limit
from cuunan.api import main as api

LIMIT = 20_000
JSON = {"content-type": "application/json"}


@pytest.fixture
def small(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(body_limit, "MAX_MESSAGE_BODY", LIMIT)
    with TestClient(api.app) as c:
        yield c


def _chunks(size: int) -> Iterator[bytes]:
    """Một tin hợp lệ, phần thừa là khoảng trắng ở cuối."""
    head = '{"text": "nước vào nhà ở thôn Phú Thứ, cần giúp"}'.encode()
    yield from (head, *[b" " * 1000] * ((size - len(head)) // 1000))


def test_a_body_without_a_declared_length_has_the_same_limit(small: TestClient):
    center = api.app.state.center
    before = len(center.store.messages)
    r = small.post("/api/messages", content=_chunks(3 * LIMIT), headers=JSON)
    assert r.status_code == 413
    assert "gửi lại tin không kèm ảnh" in r.json()["detail"]
    assert len(center.store.messages) == before

    declared = small.post("/api/messages", content=b"".join(_chunks(3 * LIMIT)), headers=JSON)
    assert (declared.status_code, declared.json()) == (413, r.json())
    assert small.post("/api/messages", content=_chunks(LIMIT // 2), headers=JSON).status_code == 201


@pytest.mark.parametrize("path", ["/api/auth/login", "/api/incidents/khong-co/on-site"])
def test_every_other_door_has_the_limit_too(small: TestClient, path: str):
    who = {"X-Actor-Id": "truc-xa-01", "X-Actor-Role": "truc_xa"}
    r = small.post(path, content=_chunks(3 * LIMIT), headers=JSON | who)
    assert r.status_code == 413

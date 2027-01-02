"""Cấu hình cho buổi demo có điện thoại cùng mạng LAN (cổng người dân trên máy khác).

Trước đây API cố định 127.0.0.1:8000 và CORS chỉ nhận localhost:3000, nên điện thoại không gửi được tin. Mặc định
vẫn chỉ mở cho chính máy này; mở LAN là việc có chủ đích qua ``CUUNAN_API_HOST`` và ``CUUNAN_CORS_ORIGINS``.
"""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from cuunan.api import main as api
from cuunan.config import Settings

LAN = "http://192.168.1.10:3000"
LOCAL = ["http://localhost:3000", "http://127.0.0.1:3000"]


def _settings(monkeypatch, **env: str) -> Settings:
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return Settings(_env_file=None)  # type: ignore[call-arg]  # không đọc .env của máy chạy test


def test_defaults_stay_on_this_machine(monkeypatch):
    for k in ("CUUNAN_API_HOST", "CUUNAN_API_PORT", "CUUNAN_CORS_ORIGINS"):
        monkeypatch.delenv(k, raising=False)
    s = _settings(monkeypatch)
    assert (s.api_host, s.api_port, s.cors_origins) == ("127.0.0.1", 8000, LOCAL)


def test_origins_from_a_comma_list(monkeypatch):
    s = _settings(monkeypatch, CUUNAN_CORS_ORIGINS=f" http://localhost:3000 , {LAN}/ ,")
    assert s.cors_origins == ["http://localhost:3000", LAN]  # bỏ khoảng trắng, dấu / cuối, mục rỗng


def test_origins_from_json_like_other_list_settings(monkeypatch):
    s = _settings(monkeypatch, CUUNAN_CORS_ORIGINS=f'["{LAN}", "https://ban-truc.example.com"]')
    assert s.cors_origins == [LAN, "https://ban-truc.example.com"]


@pytest.mark.parametrize(
    "bad", ["*", f"{LAN},*", "192.168.1.10:3000", f"{LAN}/ban-truc", "ftp://x.example.com"]
)
def test_wildcard_and_malformed_origins_are_refused(monkeypatch, bad):
    """Không có xác thực thật, nên ``*`` cho mọi trang web người trực mở được gọi API; origin sai dạng thì lặng lẽ
    không khớp. Cả hai đều phải báo lỗi ngay khi khởi động."""
    with pytest.raises(ValidationError, match="CUUNAN_CORS_ORIGINS"):
        _settings(monkeypatch, CUUNAN_CORS_ORIGINS=bad)


def test_bind_host_and_port_from_env(monkeypatch):
    s = _settings(monkeypatch, CUUNAN_API_HOST="0.0.0.0", CUUNAN_API_PORT="8010")
    assert (s.api_host, s.api_port) == ("0.0.0.0", 8010)


def test_run_binds_where_configured_and_warns_when_open_to_the_lan(settings, monkeypatch, caplog):
    calls: list[dict] = []
    monkeypatch.setattr("uvicorn.run", lambda app, **kw: calls.append({"app": app, **kw}))
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with caplog.at_level(logging.WARNING, logger=api.log.name):
        api.run()
    assert calls == [{"app": "cuunan.api.main:app", "host": "127.0.0.1", "port": 8000, "reload": False}]
    assert caplog.records == []
    lan = settings.model_copy(update={"api_host": "0.0.0.0", "api_port": 8010})
    monkeypatch.setattr(api, "get_settings", lambda: lan)
    with caplog.at_level(logging.WARNING, logger=api.log.name):
        api.run()
    assert (calls[-1]["host"], calls[-1]["port"]) == ("0.0.0.0", 8010)
    assert "không phải xác thực" in caplog.text


def _preflight(client: TestClient, origin: str):
    return client.options(
        "/api/messages",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )


def test_cors_follows_the_configured_origins(settings, monkeypatch):
    lan = settings.model_copy(update={"cors_origins": [*LOCAL, LAN]})
    monkeypatch.setattr(api, "get_settings", lambda: lan)
    monkeypatch.setattr(api.app, "middleware_stack", None)  # dựng lại chuỗi middleware theo cấu hình này
    with TestClient(api.app) as c:
        ok = _preflight(c, LAN)
        assert ok.status_code == 200
        assert ok.headers["access-control-allow-origin"] == LAN
        assert (
            _preflight(c, "http://localhost:3000").headers["access-control-allow-origin"]
            == "http://localhost:3000"
        )
        other = _preflight(c, "http://192.168.1.99:3000")
        assert other.status_code == 400
        assert "access-control-allow-origin" not in other.headers


def test_default_cors_does_not_open_the_lan(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api.app, "middleware_stack", None)
    with TestClient(api.app) as c:
        assert _preflight(c, LAN).status_code == 400
        assert _preflight(c, "http://127.0.0.1:3000").status_code == 200

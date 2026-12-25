"""F25 T005: khung gói obs. Tắt mặc định thì không làm gì; thiếu nhóm phụ thuộc obs thì vẫn chạy được."""

from __future__ import annotations

import builtins
import logging
import socket

import pytest

from cuunan.config import Settings
from cuunan.obs import Tracing
from cuunan.obs.export import TraceState


def test_tracing_disabled_by_default_is_noop(settings, monkeypatch):
    assert Settings.model_fields["trace_enabled"].default is False
    assert settings.trace_enabled is False

    def no_socket(*args: object, **kwargs: object) -> None:
        raise AssertionError("truy vết tắt không được mở kết nối")

    monkeypatch.setattr(socket, "create_connection", no_socket)
    tracing = Tracing(settings)
    with tracing.span("Tiếp nhận tin", root=True) as span:
        assert span is None
    tracing.shutdown()
    assert tracing.health()["state"] == TraceState.TAT
    assert tracing.health()["dropped_spans"] == 0


def test_missing_obs_group_still_runs(settings, monkeypatch, caplog):
    real_import = builtins.__import__

    def without_otel(name: str, *args: object, **kwargs: object) -> object:
        if name.startswith("opentelemetry"):
            raise ImportError(name)
        return real_import(name, *args, **kwargs)  # pyright: ignore[reportArgumentType]

    monkeypatch.setattr(builtins, "__import__", without_otel)
    caplog.set_level(logging.WARNING)
    enabled = settings.model_copy(
        update={"trace_enabled": True, "trace_endpoint": "http://127.0.0.1:4318/v1/traces"}
    )
    tracing = Tracing(enabled)
    with tracing.span("Tiếp nhận tin", root=True) as span:
        assert span is None
    assert tracing.health()["state"] == TraceState.THIEU_GOI
    assert [r for r in caplog.records if "chưa cài nhóm phụ thuộc obs" in r.getMessage()]


@pytest.mark.parametrize("key", ["cuunan.chua_co", "phone", "text"])
def test_set_attrs_drops_keys_outside_allowlist(span_sink, key):
    from cuunan.obs.tracing import set_attrs

    with span_sink.tracing.span("Tiếp nhận tin", root=True) as span:
        set_attrs(span, **{key: "giá trị", "cuunan.channel": "zalo"})
    (finished,) = span_sink.spans()
    attrs = dict(finished.attributes or {})
    assert key not in attrs
    assert attrs["cuunan.channel"] == "zalo"

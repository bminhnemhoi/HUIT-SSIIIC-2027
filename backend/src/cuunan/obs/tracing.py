"""Vết OpenTelemetry cho luồng tiếp nhận, mặc định tắt."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from ipaddress import ip_address
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlsplit, urlunsplit

from cuunan.config import OperatingMode, Settings

if TYPE_CHECKING:
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SpanExporter
    from opentelemetry.trace import Span, Tracer

log = logging.getLogger(__name__)
_current: ContextVar[Tracing | None] = ContextVar("cuunan_tracing", default=None)
_ALLOWED_KEYS = frozenset(
    {
        "cuunan.node",
        "cuunan.msg_id",
        "cuunan.incident_id",
        "cuunan.channel",
        "cuunan.mode",
        "cuunan.is_new",
        "cuunan.state",
        "cuunan.priority",
        "cuunan.lock_wait_ms",
        "cuunan.scenario_time",
        "error.type",
    }
)
_PRIVATE_TEXT = re.compile(
    r"pii://\S+|[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?<!\w)\+?\d(?:[ .-]?\d){8,}|\d{9,}",
    re.IGNORECASE,
)
_GENERATED_ID = {
    "cuunan.msg_id": re.compile(r"msg-[0-9a-f]{10}"),
    "cuunan.incident_id": re.compile(r"inc-[0-9a-f]{10}"),
}


def _endpoint(settings: Settings) -> str | None:
    try:
        parts = urlsplit(settings.trace_endpoint)
        host = parts.hostname
        port = parts.port
        if (
            parts.scheme not in {"http", "https"}
            or not host
            or parts.username is not None
            or parts.password is not None
            or parts.fragment
        ):
            return None
        if host == "localhost":
            # Ghim địa chỉ vòng lặp thay vì phân giải tên trong chế độ ngoại tuyến.
            parts = parts._replace(netloc=f"127.0.0.1:{port}" if port else "127.0.0.1")
            return urlunsplit(parts)
        try:
            address = ip_address(host)
        except ValueError:
            address = None
        if address is not None and address.is_loopback:
            return settings.trace_endpoint
        if settings.mode != OperatingMode.OFFLINE and host in settings.trace_allowed_hosts:
            return settings.trace_endpoint
    except ValueError:
        return None
    return None


def _headers(settings: Settings) -> dict[str, str]:
    headers = {}
    if settings.trace_headers:
        for entry in settings.trace_headers.get_secret_value().split(","):
            key, separator, value = entry.partition("=")
            if separator:
                headers[unquote(key.strip())] = unquote(value.strip())
    return headers


class Tracing:
    """Nguồn vết riêng của một bàn trực, không cài tracer toàn cục."""

    def __init__(self, settings: Settings, *, exporter: SpanExporter | None = None) -> None:
        self._provider: TracerProvider | None = None
        self._tracer: Tracer | None = None
        if not settings.trace_enabled:
            return
        endpoint = _endpoint(settings)
        if endpoint is None and exporter is None:
            log.warning(
                "đích gửi vết không phải máy cục bộ và không có trong danh sách cho phép; không gửi vết"
            )
            return
        try:
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

            if exporter is not None:
                processor = SimpleSpanProcessor(exporter)
            else:
                from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
                from requests import Session

                session = Session()
                session.trust_env = False
                transport = OTLPSpanExporter(
                    endpoint=endpoint, headers=_headers(settings), timeout=2.0, session=session
                )
                processor = BatchSpanProcessor(
                    transport, max_queue_size=2048, max_export_batch_size=512, schedule_delay_millis=2000
                )
        except ImportError:
            log.warning("chưa cài nhóm phụ thuộc obs; không gửi vết")
            return
        except (OSError, ValueError):
            log.warning("không khởi tạo được bộ gửi vết; xử lý tin vẫn chạy bình thường")
            return
        self._provider = TracerProvider(resource=Resource({"service.name": "cuunan"}), shutdown_on_exit=False)
        self._provider.add_span_processor(processor)
        self._tracer = self._provider.get_tracer("cuunan.intake")

    @contextmanager
    def span(self, name: str, *, root: bool = False) -> Iterator[Span | None]:
        if self._tracer is None:
            yield None
            return
        from opentelemetry.context import Context
        from opentelemetry.trace import StatusCode

        token = _current.set(self)
        try:
            with self._tracer.start_as_current_span(
                name,
                context=Context() if root else None,
                record_exception=False,
                set_status_on_exception=False,
            ) as span:
                try:
                    yield span
                except Exception as error:
                    set_attrs(span, **{"error.type": type(error).__name__})
                    span.set_status(StatusCode.ERROR)
                    raise
        finally:
            _current.reset(token)

    def shutdown(self) -> None:
        provider, self._provider = self._provider, None
        self._tracer = None
        if provider is not None:
            provider.shutdown()


def set_attrs(span: Span | None, **attrs: str | int | float | bool | None) -> None:
    if span is None:
        return
    for key, value in attrs.items():
        if key in _ALLOWED_KEYS and value is not None:
            if isinstance(value, str):
                generated = _GENERATED_ID.get(key)
                if generated is None or not generated.fullmatch(value):
                    value = _PRIVATE_TEXT.sub("[đã che]", value)
            span.set_attribute(key, value)


def traced_node[**P, R](code: str, name: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorate(node: Callable[P, R]) -> Callable[P, R]:
        @wraps(node)
        def run(*args: P.args, **kwargs: P.kwargs) -> R:
            tracing = _current.get()
            if tracing is None:
                return node(*args, **kwargs)
            with tracing.span(name) as span:
                set_attrs(span, **{"cuunan.node": code})
                return node(*args, **kwargs)

        return run

    return decorate

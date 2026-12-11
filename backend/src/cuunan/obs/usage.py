"""Lần gọi mô hình và số token trong vết (F25 T010, T011; data-model.md mục 1.1, 2, 3).

Máy khách mô hình gọi ``report_usage`` khi phản hồi có số token; dịch vụ trích xuất mở ``model_call`` quanh mỗi lần gọi.
Khi truy vết tắt, mọi hàm ở đây không làm gì.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from cuunan.obs.tracing import _current, set_attrs

CostStatus = Literal["do_duoc", "mo_hinh_cuc_bo", "chua_do"]


@dataclass(slots=True)
class LlmUsage:
    """Một lần gọi mô hình. ``input_tokens`` là None khi phản hồi không báo số token (chưa đo)."""

    provider: str
    model: str
    escalated: bool
    local: bool
    input_tokens: int | None = None
    output_tokens: int | None = None
    duration_ms: float = 0.0
    price_as_of: date | None = None
    ok: bool = True
    _started: float = field(default_factory=time.perf_counter, repr=False)

    @property
    def cost_status(self) -> CostStatus:
        if self.local:
            return "mo_hinh_cuc_bo"
        # Chưa có bảng giá (T012): mô hình đám mây luôn "chưa đo", không đoán giá.
        return "chua_do"

    @property
    def cost_usd(self) -> float | None:
        return 0.0 if self.cost_status == "mo_hinh_cuc_bo" and self.ok else None


_call: ContextVar[LlmUsage | None] = ContextVar("cuunan_llm_call", default=None)


def report_usage(input_tokens: Any, output_tokens: Any) -> None:
    """Máy khách báo số token của phản hồi; giá trị không phải số nguyên không âm thì bỏ (vẫn là chưa đo)."""
    usage = _call.get()
    if usage is None:
        return
    for name, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens)):
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            setattr(usage, name, value)


def mark(**attrs: str | int | float | bool | None) -> None:
    """Ghi thuộc tính (đã qua danh sách cho phép và bộ lọc) lên đoạn đang mở, ví dụ ``cuunan.source`` của Trích xuất."""
    if _current.get() is None:
        return
    from opentelemetry import trace

    set_attrs(trace.get_current_span(), **attrs)


@contextmanager
def cache_lookup() -> Iterator[None]:
    tracing = _current.get()
    if tracing is None:
        yield
        return
    with tracing.span("Tra bộ đệm") as span:
        set_attrs(span, **{"cuunan.source": "cached"})
        yield


@contextmanager
def model_call(provider: str, model: str, *, local: bool, escalated: bool = False) -> Iterator[LlmUsage]:
    """Đoạn "Gọi mô hình". Lỗi chỉ để lại ``error.type`` (Tracing.span lo), token và chi phí bỏ trống."""
    usage = LlmUsage(provider=provider, model=model, escalated=escalated, local=local)
    token = _call.set(usage)
    tracing = _current.get()
    try:
        if tracing is None:
            try:
                yield usage
            except Exception:
                usage.ok = False
                raise
            return
        with tracing.span("Gọi mô hình") as span:
            set_attrs(
                span,
                **{
                    "gen_ai.system": provider,
                    "gen_ai.request.model": model,
                    "cuunan.source": "live",
                    "cuunan.escalated": escalated,
                },
            )
            if not local:
                # SDK đám mây tự thử lại bên trong; số lần thử không đo được (research R5).
                set_attrs(span, **{"cuunan.inner_retries": "khong_do_duoc"})
            try:
                yield usage
            except Exception:
                usage.ok = False
                raise
            finally:
                usage.duration_ms = (time.perf_counter() - usage._started) * 1000
            set_attrs(
                span,
                **{
                    "gen_ai.usage.input_tokens": usage.input_tokens,
                    "gen_ai.usage.output_tokens": usage.output_tokens,
                    "cuunan.cost_status": usage.cost_status,
                    "gen_ai.usage.cost": usage.cost_usd,
                },
            )
    finally:
        _call.reset(token)

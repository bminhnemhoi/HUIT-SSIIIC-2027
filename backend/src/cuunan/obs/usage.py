"""Lần gọi mô hình, số token, chi phí và bảng dùng mô hình của lượt chạy (F25; data-model.md mục 1.1, 2, 3, 7).

Máy khách mô hình gọi ``report_usage`` khi phản hồi có số token; dịch vụ trích xuất mở ``model_call`` quanh mỗi lần gọi.
Khi truy vết tắt, đoạn vết không được ghi nhưng ``UsageCounter`` vẫn đếm (AC-F25-17).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from cuunan.obs.pricing import CostStatus, active_price_table, price_call
from cuunan.obs.tracing import _current, set_attrs

RunCostStatus = Literal["do_duoc", "mo_hinh_cuc_bo", "chua_du", "khong_goi_mo_hinh"]
RowCostStatus = Literal["do_duoc", "mo_hinh_cuc_bo", "chua_do", "chua_du"]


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
    cost_usd: float | None = None
    cost_status: CostStatus = "chua_do"
    price_as_of: date | None = None
    ok: bool = True
    _started: float = field(default_factory=time.perf_counter, repr=False)

    def finish(self) -> None:
        """Đóng lần gọi: thời lượng đồng hồ thật, chi phí theo bảng giá hiện hành, rồi kiểm validator mục 3."""
        self.duration_ms = (time.perf_counter() - self._started) * 1000
        if not self.ok:
            self.input_tokens = self.output_tokens = None
        self.cost_usd, self.cost_status, self.price_as_of = price_call(
            None if self.local else active_price_table(),
            self.provider,
            self.model,
            local=self.local,
            ok=self.ok,
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
        )
        self.validate()

    def validate(self) -> None:
        for value in (self.input_tokens, self.output_tokens, self.cost_usd):
            if value is not None and value < 0:
                raise ValueError("token và chi phí không được âm")
        if self.cost_status == "do_duoc" and (self.cost_usd is None or self.price_as_of is None):
            raise ValueError("do_duoc phải có chi phí và ngày bảng giá")
        if self.cost_status == "mo_hinh_cuc_bo" and self.cost_usd != 0:
            raise ValueError("mô hình cục bộ có chi phí 0")
        if self.cost_status == "chua_do" and self.cost_usd is not None:
            raise ValueError("chưa đo thì không có chi phí")

    @property
    def measured(self) -> bool:
        return self.input_tokens is not None and self.output_tokens is not None


@dataclass(frozen=True, slots=True)
class CostSummary:
    """Tổng chi phí của một nhóm lần gọi (gốc vết của một tin, hay cả lượt chạy)."""

    cost_status: RunCostStatus
    total_cost_usd: float | None
    calls_unmeasured: int


def summarize(calls: Iterable[LlmUsage]) -> CostSummary:
    """``chua_du`` khi còn lần gọi đám mây chưa có chi phí; khi đó không có tổng (không cộng một phần thành tổng)."""
    calls = list(calls)
    if not calls:
        return CostSummary("khong_goi_mo_hinh", 0.0, 0)
    unmeasured = sum(not c.measured for c in calls)
    if any(c.cost_status == "chua_do" for c in calls):
        return CostSummary("chua_du", None, unmeasured)
    total = sum(c.cost_usd or 0.0 for c in calls)
    status: RunCostStatus = "mo_hinh_cuc_bo" if all(c.local for c in calls) else "do_duoc"
    return CostSummary(status, total, unmeasured)


class UsageCounter:
    """Bộ đếm trong tiến trình của một lượt chạy: các lần gọi mô hình và nguồn kết quả của từng tin."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._calls: list[LlmUsage] = []
        self._sources: dict[str, int] = {"live": 0, "cached": 0, "rules": 0}

    def record_call(self, usage: LlmUsage) -> None:
        with self._lock:
            self._calls.append(usage)

    def record_source(self, source: str) -> None:
        with self._lock:
            if source in self._sources:
                self._sources[source] += 1

    @property
    def calls(self) -> list[LlmUsage]:
        with self._lock:
            return list(self._calls)

    def table(self, price_table_version: str | None) -> dict[str, Any]:
        """Khóa ``llm_usage`` theo contracts/replay-llm-usage.schema.json."""
        with self._lock:
            calls = list(self._calls)
            sources = dict(self._sources)
        groups: dict[tuple[str, str], list[LlmUsage]] = {}
        for call in calls:
            groups.setdefault((call.provider, call.model), []).append(call)
        rows = [_row(provider, model, group) for (provider, model), group in sorted(groups.items())]
        run = summarize(calls)
        return {
            "price_table_version": price_table_version,
            "messages": sum(sources.values()),
            "messages_cached": sources["cached"],
            "messages_rules_only": sources["rules"],
            "cost_status": run.cost_status,
            "total_cost_usd": run.total_cost_usd,
            "models": rows,
        }


def _row(provider: str, model: str, calls: list[LlmUsage]) -> dict[str, Any]:
    run = summarize(calls)
    status: RowCostStatus
    if run.cost_status == "chua_du":
        status = "chua_do" if all(c.cost_status == "chua_do" for c in calls) else "chua_du"
    else:
        status = "mo_hinh_cuc_bo" if run.cost_status == "mo_hinh_cuc_bo" else "do_duoc"
    dates = sorted({c.price_as_of for c in calls if c.price_as_of is not None})
    return {
        "provider": provider,
        "model": model,
        "calls": len(calls),
        "calls_escalated": sum(c.escalated for c in calls),
        "calls_unmeasured": run.calls_unmeasured,
        "calls_failed": sum(not c.ok for c in calls),
        "input_tokens": sum(c.input_tokens or 0 for c in calls),
        "output_tokens": sum(c.output_tokens or 0 for c in calls),
        "cost_usd": run.total_cost_usd,
        "cost_status": status,
        # Đổi bảng giá giữa lượt chạy thì có nhiều ngày; ghi ngày mới nhất, các lần gọi cũ không tính lại.
        "price_as_of": dates[-1].isoformat() if dates else None,
        "wall_seconds": round(sum(c.duration_ms for c in calls) / 1000, 6),
    }


_counters_lock = threading.Lock()
_counters: list[UsageCounter] = []


@contextmanager
def counting() -> Iterator[UsageCounter]:
    """Đếm mọi lần gọi mô hình và mọi tin trích xuất trong khối này, ở mọi luồng của tiến trình."""
    counter = UsageCounter()
    with _counters_lock:
        _counters.append(counter)
    try:
        yield counter
    finally:
        with _counters_lock:
            _counters.remove(counter)


def _active_counters() -> list[UsageCounter]:
    with _counters_lock:
        return list(_counters)


_call: ContextVar[LlmUsage | None] = ContextVar("cuunan_llm_call", default=None)
_message_calls: ContextVar[list[LlmUsage] | None] = ContextVar("cuunan_message_llm_calls", default=None)


@contextmanager
def collecting() -> Iterator[list[LlmUsage]]:
    """Gom các lần gọi mô hình của một tin (khối gốc vết "Tiếp nhận tin") để ghi tổng lên gốc (AC-F25-06, AC-F25-07)."""
    calls: list[LlmUsage] = []
    token = _message_calls.set(calls)
    try:
        yield calls
    finally:
        _message_calls.reset(token)


def root_cost_attrs(calls: Iterable[LlmUsage]) -> dict[str, str | int | float]:
    """Thuộc tính chi phí của gốc vết (data-model.md mục 2).

    Không gọi mô hình: chi phí 0, không có trạng thái. Còn lần gọi chưa có chi phí (thiếu token hay thiếu giá):
    ``chua_du`` kèm số lần đó và không có tổng, không cộng một phần thành tổng (AG8). Còn lại: tổng các lần gọi.
    """
    calls = list(calls)
    if not calls:
        return {"gen_ai.usage.cost": 0.0, "cuunan.calls_unmeasured": 0}
    unmeasured = sum(c.cost_status == "chua_do" for c in calls)
    if unmeasured:
        return {"cuunan.cost_status": "chua_du", "cuunan.calls_unmeasured": unmeasured}
    status = "mo_hinh_cuc_bo" if all(c.local for c in calls) else "do_duoc"
    total = sum(c.cost_usd or 0.0 for c in calls)
    return {"cuunan.cost_status": status, "gen_ai.usage.cost": total, "cuunan.calls_unmeasured": 0}


def report_usage(input_tokens: Any, output_tokens: Any) -> None:
    """Máy khách báo số token của phản hồi; giá trị không phải số nguyên không âm thì bỏ (vẫn là chưa đo)."""
    usage = _call.get()
    if usage is None:
        return
    for name, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens)):
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            setattr(usage, name, value)


def mark(**attrs: str | int | float | bool | None) -> None:
    """Ghi thuộc tính (đã qua danh sách cho phép và bộ lọc) lên đoạn đang mở, ví dụ ``cuunan.source`` của Trích xuất.

    ``cuunan.source`` cũng được đếm vào bảng dùng mô hình của lượt chạy, kể cả khi truy vết tắt.
    """
    source = attrs.get("cuunan.source")
    if isinstance(source, str):
        for counter in _active_counters():
            counter.record_source(source)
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
def _measured(usage: LlmUsage) -> Iterator[None]:
    token = _call.set(usage)
    try:
        yield
    except Exception:
        usage.ok = False
        raise
    finally:
        _call.reset(token)
        usage.finish()
        for counter in _active_counters():
            counter.record_call(usage)
        if (message_calls := _message_calls.get()) is not None:
            message_calls.append(usage)


@contextmanager
def model_call(provider: str, model: str, *, local: bool, escalated: bool = False) -> Iterator[LlmUsage]:
    """Đoạn "Gọi mô hình". Lỗi chỉ để lại ``error.type`` (Tracing.span lo), token và chi phí bỏ trống."""
    usage = LlmUsage(provider=provider, model=model, escalated=escalated, local=local)
    tracing = _current.get()
    if tracing is None:
        with _measured(usage):
            yield usage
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
        with _measured(usage):
            yield usage
        set_attrs(
            span,
            **{
                "gen_ai.usage.input_tokens": usage.input_tokens,
                "gen_ai.usage.output_tokens": usage.output_tokens,
                "cuunan.cost_status": usage.cost_status,
                "gen_ai.usage.cost": usage.cost_usd,
                "cuunan.price_as_of": usage.price_as_of.isoformat() if usage.price_as_of else None,
            },
        )

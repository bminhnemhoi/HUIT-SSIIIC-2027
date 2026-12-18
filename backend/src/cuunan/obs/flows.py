"""Vết cho luồng duyệt và luồng điều động (F25 T013, data-model.md mục 1.2).

Mỗi lượt chạy đồ thị (một ``invoke``) là một vết: gốc "Duyệt sự vụ" hoặc "Điều động", con là từng nút. Nút gọi
``interrupt()`` lần đầu dừng chờ người: LangGraph ném ngoại lệ, đoạn được đóng với ``cuunan.paused_for_human`` và
không bị coi là lỗi. Lần chạy lại sau điểm dừng ghi ``cuunan.rerun_after_pause`` và thời gian chờ (đồng hồ thật). Nút áp
quyết định chỉ đọc khóa ``role`` của quyết định; không ghi mã người dùng, lý do, ghi chú.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Mapping
from functools import wraps
from typing import Any

from cuunan.obs.tracing import _current, set_attrs

_paused_at: dict[str, float] = {}
_resumed: set[str] = set()
_lock = threading.Lock()


def _is_pause(error: BaseException) -> bool:
    try:
        from langgraph.errors import GraphBubbleUp
    except ImportError:  # pragma: no cover - langgraph là phụ thuộc chính
        return False
    return isinstance(error, GraphBubbleUp)


def flow_node[**P, R](
    code: str,
    name: str,
    thread_of: Callable[[Any], str],
    *,
    human: bool = False,
    decision_key: str | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Bọc một nút của luồng duyệt hoặc điều động.

    ``human``: nút gọi ``interrupt()``. ``decision_key``: khóa trong trạng thái chứa quyết định của người (chỉ đọc
    ``role``). ``thread_of`` trả mã thread từ trạng thái, để nối lần dừng với lần chạy lại.
    """

    def decorate(node: Callable[P, R]) -> Callable[P, R]:
        @wraps(node)
        def run(*args: P.args, **kwargs: P.kwargs) -> R:
            tracing = _current.get()
            if tracing is None:
                return node(*args, **kwargs)
            state: Mapping[str, Any] = args[0] if args else kwargs["state"]  # pyright: ignore[reportAssignmentType]
            thread = thread_of(state)
            paused: BaseException | None = None
            with tracing.span(name) as span:
                set_attrs(span, **{"cuunan.node": code})
                try:
                    result = node(*args, **kwargs)
                except Exception as error:
                    if not (human and _is_pause(error)):
                        raise
                    with _lock:
                        _paused_at[thread] = time.monotonic()
                    set_attrs(span, **{"cuunan.paused_for_human": True})
                    paused = error
                else:
                    with _lock:
                        started = _paused_at.pop(thread, None) if human else None
                        if started is not None:
                            _resumed.add(thread)
                        rerun = thread in _resumed
                        if not human and decision_key is not None:
                            _resumed.discard(thread)
                    if human:
                        set_attrs(span, **{"cuunan.paused_for_human": False})
                    if rerun:
                        set_attrs(span, **{"cuunan.rerun_after_pause": True})
                    if started is not None:
                        set_attrs(span, **{"cuunan.human_wait_s": round(time.monotonic() - started, 3)})
                    if decision_key is not None:
                        decision = state.get(decision_key)
                        role = decision.get("role") if isinstance(decision, Mapping) else None
                        set_attrs(span, **{"cuunan.decider_role": role if isinstance(role, str) else None})
                    return result
            assert paused is not None
            raise paused

        return run

    return decorate

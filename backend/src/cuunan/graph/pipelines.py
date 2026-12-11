"""Supervisor tất định = ba đồ thị LangGraph ``StateGraph`` có checkpoint.

* ``intake``  : extract → [dừng] → fuse → triage → notify (một luồng cho mỗi tin; không có LLM tự chọn bước).
  ``extract`` (quy tắc + LLM, tới ``llm_timeout_s``) chạy ngoài khóa kho và không ghi gì; đồ thị dừng sau nó
  (``interrupt_after``), phần còn lại chạy tiếp dưới khóa, theo thứ tự nhận tin (``CommandCenter.ingest``).
* ``review``  : ask —interrupt()→ apply  (một luồng cho mỗi sự vụ cần người duyệt).
* ``dispatch``: propose → (có phương án?) —interrupt()→ apply (một luồng cho mỗi kế hoạch).

Mọi tác dụng phụ ra ngoài (giao đội, bác bỏ, hạ mức) chỉ chạy ở nút SAU ``interrupt()``
(bất biến 3). Checkpointer mặc định trong bộ nhớ (GĐ0); SQLite/Postgres ở GĐ1 (ADR-0005).
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Required, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from cuunan.obs import traced_node
from cuunan.obs.flows import flow_node

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter


class IntakeState(TypedDict, total=False):
    msg_id: Required[str]
    source: str
    incident_id: str
    is_new: bool
    state: str


class ReviewState(TypedDict, total=False):
    incident_id: Required[str]
    resolution: dict[str, Any]


class DispatchState(TypedDict, total=False):
    thread: Required[str]
    plan_id: str
    has_assignments: bool
    decision: dict[str, Any]


# Biến môi trường của vết chạy v1 (LangChainTracerV1) mà langchain-core đã bỏ nhưng vẫn đọc
_LEGACY_TRACING_ENV = ("LANGCHAIN_TRACING", "LANGCHAIN_HANDLER")


def disable_remote_tracing() -> None:
    """Tắt vết chạy gửi sang LangSmith; ``CommandCenter`` gọi ở chế độ OFFLINE (bất biến 6 và 7).

    LangGraph (qua langchain-core) tự gửi vết chạy của đồ thị sang ``api.smith.langchain.com`` khi môi trường
    có ``LANGSMITH_TRACING=true`` hay ``LANGCHAIN_TRACING_V2=true``, không qua cấu hình nào của ``cuunan``.
    Dự án không dùng LangSmith. Hàm này tắt hẳn cho cả tiến trình, bất kể biến môi trường. Gói ``langsmith``
    là phụ thuộc gián tiếp của langgraph; không có gói thì không có gì để tắt.

    Hàm cũng xóa hai biến của vết chạy v1 đã bỏ (``LANGCHAIN_TRACING``, ``LANGCHAIN_HANDLER``) khỏi môi trường của
    tiến trình: khi vết v2 tắt mà một biến v1 còn bật, langchain-core ném ``RuntimeError`` ở mọi lần chạy đồ thị và
    OFFLINE không nhận được tin nào.
    """
    for legacy in _LEGACY_TRACING_ENV:
        os.environ.pop(legacy, None)
    try:
        from langsmith import run_trees
    except ImportError:
        return
    run_trees.configure(enabled=False)


def build_intake_graph(center: CommandCenter):  # type: ignore[no-untyped-def]
    @traced_node("extract", "Trích xuất")
    def extract(state: IntakeState) -> dict[str, Any]:
        return center.step_extract(state["msg_id"])

    @traced_node("fuse", "Gộp")
    def fuse(state: IntakeState) -> dict[str, Any]:
        return center.step_fuse(state["msg_id"])

    @traced_node("triage", "Xếp mức")
    def triage(state: IntakeState) -> dict[str, Any]:
        return center.step_triage(_need(state.get("incident_id")))

    @traced_node("notify", "Phản hồi")
    def notify(state: IntakeState) -> dict[str, Any]:
        return center.step_notify(
            _need(state.get("incident_id")), state.get("is_new", False), state["msg_id"]
        )

    g = StateGraph(IntakeState)
    g.add_node("extract", extract)
    g.add_node("fuse", fuse)
    g.add_node("triage", triage)
    g.add_node("notify", notify)
    g.add_edge(START, "extract")
    g.add_edge("extract", "fuse")
    g.add_edge("fuse", "triage")
    g.add_edge("triage", "notify")
    g.add_edge("notify", END)
    return g.compile(checkpointer=InMemorySaver(), interrupt_after=["extract"], name="intake")


def _need(value: str | None) -> str:
    if value is None:  # bước trước chưa gán — lỗi lập trình, không phải dữ liệu xấu
        raise RuntimeError("thiếu incident_id trong trạng thái đồ thị")
    return value


def build_review_graph(center: CommandCenter):  # type: ignore[no-untyped-def]
    def review_thread(state: ReviewState) -> str:
        return f"review:{state['incident_id']}"

    @flow_node("ask", "Hỏi người duyệt", review_thread, human=True)
    def ask(state: ReviewState) -> ReviewState:
        inc = center.incident(state["incident_id"])
        answer = interrupt(
            {
                "kind": "review",
                "incident_id": inc.incident_id,
                "priority": inc.triage.category.value if inc.triage else None,
                "rationale_vi": inc.triage.rationale_vi if inc.triage else None,
            }
        )
        return {"incident_id": state["incident_id"], "resolution": answer}

    @flow_node("apply", "Áp quyết định", review_thread, decision_key="resolution")
    def apply(state: ReviewState) -> ReviewState:
        center.apply_review(state["incident_id"], state.get("resolution") or {})
        return {"incident_id": state["incident_id"]}

    g = StateGraph(ReviewState)
    g.add_node("ask", ask)
    g.add_node("apply", apply)
    g.add_edge(START, "ask")
    g.add_edge("ask", "apply")
    g.add_edge("apply", END)
    return g.compile(checkpointer=InMemorySaver(), name="review")


def build_dispatch_graph(center: CommandCenter):  # type: ignore[no-untyped-def]
    def dispatch_thread(state: DispatchState) -> str:
        return state["thread"]

    @flow_node("propose", "Đề xuất phương án", dispatch_thread)
    def propose(state: DispatchState) -> DispatchState:
        plan_id = center.step_propose(state["thread"])
        return {
            "thread": state["thread"],
            "plan_id": plan_id,
            "has_assignments": bool(center.store.plans[plan_id].assignments),
        }

    @flow_node("await_approval", "Chờ người chỉ huy duyệt", dispatch_thread, human=True)
    def await_approval(state: DispatchState) -> DispatchState:
        answer = interrupt({"kind": "dispatch_approval", "plan_id": state.get("plan_id")})
        return {"thread": state["thread"], "decision": answer}

    @flow_node("apply", "Áp quyết định", dispatch_thread, decision_key="decision")
    def apply(state: DispatchState) -> DispatchState:
        center.apply_plan_decision(_need(state.get("plan_id")), state.get("decision") or {})
        return {"thread": state["thread"]}

    def route(state: DispatchState) -> str:
        return "await_approval" if state.get("has_assignments") else END

    g = StateGraph(DispatchState)
    g.add_node("propose", propose)
    g.add_node("await_approval", await_approval)
    g.add_node("apply", apply)
    g.add_edge(START, "propose")
    g.add_conditional_edges("propose", route, ["await_approval", END])
    g.add_edge("await_approval", "apply")
    g.add_edge("apply", END)
    return g.compile(checkpointer=InMemorySaver(), name="dispatch")

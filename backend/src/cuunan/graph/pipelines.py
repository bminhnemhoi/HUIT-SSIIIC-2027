"""Supervisor tất định = ba đồ thị LangGraph ``StateGraph`` có checkpoint.

* ``intake``  : extract → fuse → triage → notify (một luồng cho mỗi tin; không có LLM tự chọn bước).
* ``review``  : ask —interrupt()→ apply  (một luồng cho mỗi sự vụ cần người duyệt).
* ``dispatch``: propose → (có phương án?) —interrupt()→ apply (một luồng cho mỗi kế hoạch).

Mọi tác dụng phụ ra ngoài (giao đội, bác bỏ, hạ mức) chỉ chạy ở nút SAU ``interrupt()``
(bất biến 3). Checkpointer mặc định trong bộ nhớ (GĐ0); SQLite/Postgres ở GĐ1 (ADR-0005).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter


class IntakeState(TypedDict, total=False):
    msg_id: str
    source: str
    incident_id: str
    is_new: bool
    state: str


class ReviewState(TypedDict, total=False):
    incident_id: str
    resolution: dict[str, Any]


class DispatchState(TypedDict, total=False):
    thread: str
    plan_id: str
    has_assignments: bool
    decision: dict[str, Any]


def build_intake_graph(center: CommandCenter):  # type: ignore[no-untyped-def]
    g: StateGraph = StateGraph(IntakeState)
    g.add_node("extract", lambda s: center.step_extract(s["msg_id"]))
    g.add_node("fuse", lambda s: center.step_fuse(s["msg_id"]))
    g.add_node("triage", lambda s: center.step_triage(s["incident_id"]))
    g.add_node("notify", lambda s: center.step_notify(s["incident_id"], s.get("is_new", False)))
    g.add_edge(START, "extract")
    g.add_edge("extract", "fuse")
    g.add_edge("fuse", "triage")
    g.add_edge("triage", "notify")
    g.add_edge("notify", END)
    return g.compile(checkpointer=InMemorySaver(), name="intake")


def build_review_graph(center: CommandCenter):  # type: ignore[no-untyped-def]
    def ask(s: ReviewState) -> ReviewState:
        inc = center.incident(s["incident_id"])
        answer = interrupt(
            {
                "kind": "review",
                "incident_id": inc.incident_id,
                "priority": inc.triage.category.value if inc.triage else None,
                "rationale_vi": inc.triage.rationale_vi if inc.triage else None,
            }
        )
        return {"resolution": answer}

    def apply(s: ReviewState) -> ReviewState:
        center.apply_review(s["incident_id"], s["resolution"])
        return {}

    g: StateGraph = StateGraph(ReviewState)
    g.add_node("ask", ask)
    g.add_node("apply", apply)
    g.add_edge(START, "ask")
    g.add_edge("ask", "apply")
    g.add_edge("apply", END)
    return g.compile(checkpointer=InMemorySaver(), name="review")


def build_dispatch_graph(center: CommandCenter):  # type: ignore[no-untyped-def]
    def propose(s: DispatchState) -> DispatchState:
        plan_id = center.step_propose(s["thread"])
        return {"plan_id": plan_id, "has_assignments": bool(center.store.plans[plan_id].assignments)}

    def await_approval(s: DispatchState) -> DispatchState:
        answer = interrupt({"kind": "dispatch_approval", "plan_id": s["plan_id"]})
        return {"decision": answer}

    def apply(s: DispatchState) -> DispatchState:
        center.apply_plan_decision(s["plan_id"], s["decision"])
        return {}

    g: StateGraph = StateGraph(DispatchState)
    g.add_node("propose", propose)
    g.add_node("await_approval", await_approval)
    g.add_node("apply", apply)
    g.add_edge(START, "propose")
    g.add_conditional_edges(
        "propose", lambda s: "await_approval" if s.get("has_assignments") else END, ["await_approval", END]
    )
    g.add_edge("await_approval", "apply")
    g.add_edge("apply", END)
    return g.compile(checkpointer=InMemorySaver(), name="dispatch")

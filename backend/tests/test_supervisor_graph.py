"""Hình dạng của Supervisor tất định (F03 T002, AC-F03-01, AC-F03-02).

Thứ tự bước tiếp nhận là cố định và do mã quyết; không mô hình nào chọn bước kế tiếp. Cạnh điều kiện duy nhất của cả
ba đồ thị là cạnh sau ``propose`` của luồng điều động, và nó đọc trường ``has_assignments`` do mã đặt từ kho kế hoạch
(``bool(plan.assignments)``), không đọc đầu ra của mô hình.
"""

from __future__ import annotations

from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter
from tests.test_center_flow import MSG_A


def _edges(graph) -> list[tuple[str, str, bool]]:
    return [(e.source, e.target, e.conditional) for e in graph.get_graph().edges]


def test_intake_edges_fixed_order(center: CommandCenter):
    g = center.intake_graph.get_graph()
    assert [n for n in g.nodes if not n.startswith("__")] == ["extract", "fuse", "triage", "notify"]
    assert _edges(center.intake_graph) == [
        ("__start__", "extract", False),
        ("extract", "fuse", False),
        ("fuse", "triage", False),
        ("triage", "notify", False),
        ("notify", "__end__", False),
    ]


def test_review_edges_fixed_order(center: CommandCenter):
    assert _edges(center.review_graph) == [
        ("__start__", "ask", False),
        ("ask", "apply", False),
        ("apply", "__end__", False),
    ]


def test_dispatch_has_one_conditional_edge_after_propose(center: CommandCenter):
    conditional = [e for e in _edges(center.dispatch_graph) if e[2]]
    assert sorted(conditional) == [
        ("propose", "__end__", True),
        ("propose", "await_approval", True),
    ]
    unconditional = [e for e in _edges(center.dispatch_graph) if not e[2]]
    assert ("await_approval", "apply", False) in unconditional
    assert ("apply", "__end__", False) in unconditional


def test_no_model_chooses_next_step(center: CommandCenter):
    """Hàm chọn nhánh duy nhất chỉ đọc trường ``has_assignments`` do mã đặt từ kho kế hoạch; cùng trạng thái vào thì
    cùng nhánh ra, và thiếu trường thì kết thúc (không giao việc khi chưa có lệnh giao)."""
    route = center.dispatch_graph.builder.branches["propose"]["route"].path.func
    assert route({"thread": "t", "has_assignments": True}) == "await_approval"
    assert route({"thread": "t", "has_assignments": False}) == "__end__"
    assert route({"thread": "t"}) == "__end__"
    assert route({"thread": "t", "has_assignments": True}) == route({"thread": "t", "has_assignments": True})


def test_branch_input_comes_from_the_plan_store_not_the_model(center: CommandCenter, operator):
    """Không có tin thì phương án rỗng và đồ thị kết thúc, không dừng chờ duyệt; có tin P1 thì dừng chờ người chỉ huy."""
    empty = center.propose_dispatch(operator)
    assert empty["assignments"] == []
    assert center.store.plans[empty["plan_id"]].status != "DE_XUAT"
    center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch(operator)
    assert plan["assignments"]
    assert plan["status"] == "DE_XUAT"

"""F25 T008, T013: AC-F25-09. Luồng duyệt và luồng điều động có đoạn từng nút, cờ dừng chờ người, cờ chạy lại sau
điểm dừng, thời gian chờ, chỉ vai người quyết; không có lý do, ghi chú hay mã người dùng trong vết."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Channel, Priority
from cuunan.service import PlanDecision
from cuunan.service.center import ReviewDecision
from tests.obs_scan import scan_spans
from tests.test_center_flow import MSG_A, RESHARE

pytest.importorskip("opentelemetry.sdk")

REASON = "video cũ, đã xác minh qua 0900 000 777"
NOTE = "ghi chú riêng của chỉ huy"


def _named(spans, name):
    return [s for s in spans if s.name == name]


def _attrs(span):
    return dict(span.attributes or {})


def _no_private_text(spans, *texts):
    for span in spans:
        for value in [span.name, *(_attrs(span).values())]:
            for text in texts:
                assert text not in str(value)


def test_review_flow_pause_then_rerun(span_sink, operator):
    center = span_sink.center()
    r = center.ingest(RESHARE, Channel.ZALO)
    spans = span_sink.spans()
    (root1,) = _named(spans, "Duyệt sự vụ")
    (ask1,) = _named(spans, "Hỏi người duyệt")
    assert ask1.parent.span_id == root1.context.span_id
    assert _attrs(ask1)["cuunan.node"] == "ask"
    assert _attrs(ask1)["cuunan.paused_for_human"] is True
    assert ask1.status.status_code.name != "ERROR"
    assert "error.type" not in _attrs(ask1)
    assert _attrs(root1)["cuunan.incident_id"] == r.incident_id
    assert not _named(spans, "Áp quyết định")

    span_sink.exporter.clear()
    center.review(
        r.incident_id, ReviewDecision(action="doi_muc", priority=Priority.P3, reason=REASON), operator
    )
    spans = span_sink.spans()
    (root2,) = _named(spans, "Duyệt sự vụ")
    (ask2,) = _named(spans, "Hỏi người duyệt")
    (apply,) = _named(spans, "Áp quyết định")
    assert root2.context.trace_id != root1.context.trace_id
    assert _attrs(ask2)["cuunan.paused_for_human"] is False
    assert _attrs(ask2)["cuunan.rerun_after_pause"] is True
    assert _attrs(ask2)["cuunan.human_wait_s"] >= 0
    assert _attrs(apply)["cuunan.rerun_after_pause"] is True
    assert _attrs(apply)["cuunan.decider_role"] == operator.role.value
    _no_private_text(spans, REASON, operator.actor_id)
    assert scan_spans(spans) == []


def test_dispatch_flow_pause_then_rerun(span_sink, commander):
    center = span_sink.center()
    a = center.ingest(MSG_A, Channel.ZALO)
    assert center.incident(a.incident_id).triage.category == Priority.P1
    span_sink.exporter.clear()
    plan = center.propose_dispatch()
    spans = span_sink.spans()
    (root1,) = _named(spans, "Điều động")
    (propose,) = _named(spans, "Đề xuất phương án")
    (wait1,) = _named(spans, "Chờ người chỉ huy duyệt")
    assert _attrs(root1)["cuunan.plan_id"] == plan["plan_id"]
    assert _attrs(propose)["cuunan.node"] == "propose"
    assert _attrs(wait1)["cuunan.paused_for_human"] is True

    span_sink.exporter.clear()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id], note=NOTE), commander)
    spans = span_sink.spans()
    (wait2,) = _named(spans, "Chờ người chỉ huy duyệt")
    (apply,) = _named(spans, "Áp quyết định")
    assert _attrs(wait2)["cuunan.rerun_after_pause"] is True
    assert _attrs(wait2)["cuunan.human_wait_s"] >= 0
    assert _attrs(apply)["cuunan.decider_role"] == commander.role.value
    assert not _named(spans, "Đề xuất phương án")
    _no_private_text(spans, NOTE, commander.actor_id)
    assert scan_spans(spans) == []


def test_pause_marks_are_per_desk_and_cleared_on_demo_reset(span_sink, commander):
    from cuunan.obs import Tracing
    from tests.conftest import SpanSink

    center = span_sink.center()
    other = SpanSink(span_sink.settings)
    center.ingest(RESHARE, Channel.ZALO)
    assert center.tracing.flow_paused
    assert not other.tracing.flow_paused
    assert isinstance(other.tracing, Tracing)
    other.tracing.shutdown()
    center.reset_demo(commander)
    assert not center.tracing.flow_paused
    assert not center.tracing.flow_resumed


def test_flows_untraced_when_tracing_off(center, operator):
    r = center.ingest(RESHARE, Channel.ZALO)
    center.review(r.incident_id, ReviewDecision(action="bac_bo", reason=REASON), operator)
    assert center.tracing.health()["state"] == "tat"

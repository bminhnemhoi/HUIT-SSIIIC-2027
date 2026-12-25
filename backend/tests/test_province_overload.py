"""F33 T026 (AC-F33-02, phần máy chủ): dấu quá tải của một xã và hai con số làm ra nó. Mọi tin là tổng hợp."""

from __future__ import annotations

import pytest

from cuunan.api.deps import UNKNOWN_ACTOR
from cuunan.api.routes_communes import province_overview
from cuunan.domain.enums import Channel, Priority
from cuunan.domain.enums import IncidentState as S
from cuunan.province.overview import OVERLOAD_RULE, overload_status
from cuunan.service import PlanDecision

HOA_THINH = "22276"
P1_TEXTS = (
    "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
    "nước lên tới mái, hai vợ chồng già đang kẹt trên mái ở thôn Phú Hiệp xã Hòa Thịnh huyện Tây Hòa",
    "bà bầu 8 tháng kẹt trên mái nhà, nước lên tới mái ở thôn Phước Mỹ xã Hòa Thịnh huyện Tây Hòa",
    "xe khách lật, 12 người bám trên nóc xe, nước lên tới mái ở thôn Mỹ Lâm xã Hòa Thịnh huyện Tây Hòa",
)


def _row(center):
    found = province_overview(center, UNKNOWN_ACTOR)
    return next(r for r in found.communes if r.commune_code == HOA_THINH)


@pytest.mark.parametrize(
    ("unassigned", "p1_open", "overloaded"),
    [(3, 7, False), (3, 5, True), (2, 2, False), (3, 6, True), (3, 3, True), (0, 0, False), (0, 9, False)],
)
def test_overload_rule(unassigned, p1_open, overloaded):
    status = overload_status(unassigned, p1_open)
    assert status.overloaded is overloaded
    assert (status.p1_unassigned, status.p1_open) == (unassigned, p1_open)
    assert status.text_vi.startswith("Quá tải: " if overloaded else "Chưa tới ngưỡng quá tải: ")
    if p1_open:
        assert f"{unassigned} trên {p1_open} ca P1 đang mở chưa có đội" in status.text_vi


def test_the_rule_states_its_thresholds_as_targets():
    assert (OVERLOAD_RULE.min_p1_unassigned, OVERLOAD_RULE.min_ratio) == (3, 0.5)
    assert "từ 3 ca P1 chưa có đội" in OVERLOAD_RULE.text_vi
    assert "50%" in OVERLOAD_RULE.text_vi
    assert "[Mục tiêu]" in OVERLOAD_RULE.text_vi


def test_overload_rule_and_latency(center, commander):
    """AC-F33-02: dấu đổi ngay ở lần đọc sau khi sự vụ đổi (đồng hồ giả đứng yên); ca đã leo thang vẫn là chưa có đội."""
    ids = [
        center.ingest(t, Channel.ZALO, phone=f"090000072{k}").incident_id for k, t in enumerate(P1_TEXTS[:3])
    ]
    assert len(set(ids)) == 3
    assert {center.incident(i).triage.category for i in ids} == {Priority.P1}
    row = _row(center)
    assert (row.p1_unassigned, row.overload.overloaded) == (3, True)

    center.escalate(ids[0], "xã hết ca nô", commander)
    assert center.incident(ids[0]).state == S.ESCALATED
    row = _row(center)
    assert (row.p1_unassigned, row.p1_escalated, row.overload.overloaded) == (3, 1, True)

    plan = center.propose_dispatch(commander)
    sent = [i for i in ids if i in {a["incident_id"] for a in plan["assignments"]}][:1]
    assert sent
    center.decide_plan(plan["plan_id"], PlanDecision(approve=sent), commander)
    row = _row(center)
    assert (row.p1_unassigned, row.by_priority[Priority.P1]) == (2, 3)
    assert row.overload.overloaded is False
    assert row.overload.text_vi == "Chưa tới ngưỡng quá tải: 2 trên 3 ca P1 đang mở chưa có đội"

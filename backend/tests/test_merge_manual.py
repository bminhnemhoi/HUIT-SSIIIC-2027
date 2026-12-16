"""F09 T026 (AC-F09-18): gộp tay hai sự vụ mang cờ "có thể trùng"; đảo ngược được bằng lệnh tách.

Đường đóng sự vụ bị gộp theo research.md R6 (TRIAGED → REVIEW → REJECTED do chính người gộp). R6 còn chờ chủ F01 và
F13 xác nhận (F09 T028); nếu đổi, chỉ sửa ca khẳng định đường chuyển trạng thái ở đây.
"""

import pytest

from cuunan.domain.enums import Channel, Priority
from cuunan.domain.enums import IncidentState as S
from cuunan.service import NotFoundError
from tests.test_center_flow import FLAG_A, FLAG_B

RANK = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}


def _flagged_pair(center, phone="0900000331"):
    a = center.ingest(FLAG_A, Channel.ZALO, phone=phone)
    b = center.ingest(FLAG_B, Channel.ZALO, phone=phone)
    inc_a, inc_b = center.incident(a.incident_id), center.incident(b.incident_id)
    assert [c.incident_id for c in inc_b.possible_duplicates] == [inc_a.incident_id]
    return inc_a, inc_b


def test_manual_merge_keeps_highest_priority_and_is_reversible(center, operator):
    inc_a, inc_b = _flagged_pair(center)
    highest = min((inc_a.triage.category, inc_b.triage.category), key=RANK.__getitem__)
    old_ticket, moved = inc_a.ticket_code, list(inc_a.report_ids)
    n = len(center.ledger)

    out = center.merge_incidents(inc_b.incident_id, inc_a.incident_id, "Đã gọi lại: cùng nhà bà H.", operator)

    assert out["kept"]["incident_id"] == inc_b.incident_id
    assert out["absorbed"] == {
        "incident_id": inc_a.incident_id,
        "ticket_code": old_ticket,
        "state": "REJECTED",
    }
    assert inc_b.report_ids[-len(moved) :] == moved
    assert all(center.store.msg_to_incident[m] == inc_b.incident_id for m in moved)
    assert RANK[inc_b.triage.category] <= RANK[highest]  # không thấp hơn mức cao nhất của hai sự vụ
    assert inc_a.state == S.REJECTED
    assert inc_b.possible_duplicates == [] and inc_a.possible_duplicates == []  # noqa: PT018
    rows = list(center.ledger)[n:]
    [merge] = [e for e in rows if e.action == "MANUAL_MERGE"]
    assert merge.incident_id == inc_b.incident_id
    assert merge.actor_id == operator.actor_id
    assert merge.payload["absorbed_incident_id"] == inc_a.incident_id
    assert merge.payload["absorbed_ticket_code"] == old_ticket
    assert merge.payload["moved_report_ids"] == moved
    closing = [e for e in rows if e.incident_id == inc_a.incident_id and e.action.startswith("STATE:")]
    assert closing[-1].action == "STATE:REVIEW->REJECTED"
    assert all(e.actor_id == operator.actor_id for e in closing)
    status = center.ticket_status(old_ticket)  # mã phiếu cũ vẫn tra được
    assert status["merged_into"] == inc_b.ticket_code
    assert inc_b.ticket_code in status["status_vi"]

    back = center.split_report(inc_b.incident_id, moved[0], "Gộp nhầm, tách lại", operator)  # đảo ngược được
    assert center.incident(back["new"]["incident_id"]).report_ids == moved


def test_manual_merge_rejects_dispatching_or_wrong_role(center, operator, commander):
    from cuunan.domain.enums import ActorKind, Role
    from cuunan.domain.state_machine import Actor

    inc_a, inc_b = _flagged_pair(center, phone="0900000332")
    waiting = center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO)  # NEED_INFO
    team_lead = Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG)
    n = len(center.ledger)
    with pytest.raises(ValueError, match="chính nó"):
        center.merge_incidents(inc_a.incident_id, inc_a.incident_id, "cùng hộ", operator)
    with pytest.raises(ValueError, match="TRIAGED"):
        center.merge_incidents(inc_a.incident_id, waiting.incident_id, "cùng hộ", operator)
    with pytest.raises(ValueError, match="lý do"):
        center.merge_incidents(inc_a.incident_id, inc_b.incident_id, " ", operator)
    with pytest.raises(PermissionError):
        center.merge_incidents(inc_a.incident_id, inc_b.incident_id, "cùng hộ", team_lead)
    with pytest.raises(NotFoundError):
        center.merge_incidents(inc_a.incident_id, "inc-khong-co", "cùng hộ", operator)
    assert [e.action for e in list(center.ledger)[n:]] in ([], ["AUTH:TU_CHOI"])
    assert inc_a.state != S.REJECTED and inc_b.state != S.REJECTED  # noqa: PT018
    center.merge_incidents(inc_a.incident_id, inc_b.incident_id, "cùng hộ", commander)  # chi_huy được

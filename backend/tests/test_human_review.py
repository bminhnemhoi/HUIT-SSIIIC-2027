"""F13: người trực và chỉ huy vẫn thao tác được trên sự vụ, kể cả khi hệ thống thiếu đội."""

import pytest

from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Priority
from cuunan.domain.models import DecisionLogEntry

S = IncidentState

TWO_P1 = [
    (
        "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
        "0900000211",
    ),
    (
        "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa",
        "0900000212",
    ),
]


@pytest.fixture
def one_team_center(settings, clock, data_dir):
    import json

    from cuunan.service import CommandCenter
    from tests.conftest import TEAMS

    (data_dir / "reference" / "teams.json").write_text(
        json.dumps(TEAMS[:1], ensure_ascii=False), encoding="utf-8"
    )
    return CommandCenter(settings, use_configured_client=False, clock=clock)


# --- F13 T023 (AC-F13 US4): một đội, hai P1. Ca chưa có đội ở TRIAGED, người vẫn đổi mức, ghi gọi lại, ghim vị trí.
# Đã sửa ở #46 (D2: P1 thiếu đội ở lại TRIAGED kèm ALERT:P1_KHONG_DU_DOI), nên bỏ xfail.
def test_p1_without_team_stays_actionable_by_human(one_team_center, operator):
    center = one_team_center
    ids = [center.ingest(text, Channel.ZALO, phone=phone).incident_id for text, phone in TWO_P1]
    plan = center.propose_dispatch()
    assigned = {a["incident_id"] for a in plan["assignments"]}
    [left] = [i for i in ids if i not in assigned]
    assert center.incident(left).state == S.TRIAGED

    before = len(center.ledger.for_incident(left))
    center.set_priority(left, Priority.P2, "gọi lại: cả nhà đã lên được nhà văn hóa thôn", operator)
    center.record_callback(left, CallbackResult.XAC_NHAN, "còn kẹt, nước ngang cửa sổ", operator)
    center.set_location(left, 12.9, 109.26, operator, note="người dân gửi ghim")
    human = [
        e
        for e in center.ledger.for_incident(left)[before:]
        if e.actor_kind.value == "human" and e.actor_id == operator.actor_id
    ]
    actions = {e.action for e in human}
    assert {"PRIORITY_OVERRIDE", "CALLBACK", "SET_LOCATION"} <= actions
    assert center.ledger.verify()


# --- F13 T008, T009 (AC-F13 US1): quyết định của người được giữ khi tin mới làm hệ thống xếp lại. Khóa hành vi.
NOT_P1 = "nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, cần nước uống"
SUPPLIES = "nhà cần nước uống và mì tôm"
BECOMES_P1 = "giờ cả nhà mắc kẹt trên mái rồi, nước đang lên nhanh"
P1_MSG = (
    "Cứu với, cả nhà 3 người đang mắc kẹt trên mái, nước đang lên nhanh, "
    "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên"
)
RECEDING = "nước đang rút rồi nhưng vẫn còn kẹt trên mái"
RAISED_NOTE = "Nâng lên P1 do tin mới"
# Câu bắt buộc của F01 khi hệ thống giữ sàn P1 (AC-F01-14, AC-F18-06); nằm ở domain.state_machine.P1_HOLD_VI (F01 T022).
HOLD_PHRASE = "hệ thống đề xuất hạ mức, chờ người quyết"


def _new_entries(center, seen: int) -> list[DecisionLogEntry]:
    return list(center.ledger)[seen:]


def test_human_p1_kept_on_lower_retriage(center, operator):
    """T008: P1 do người đặt giữ nguyên khi tin mới làm hệ thống tính ra mức thấp hơn."""
    phone = "0900000241"
    a = center.ingest(NOT_P1, Channel.ZALO, phone=phone)
    assert a.priority != Priority.P1.value
    center.set_priority(
        a.incident_id, Priority.P1, "gọi lại: cụ già không đi lại được, nước lên nhanh", operator
    )
    seen = len(list(center.ledger))

    b = center.ingest(SUPPLIES, Channel.ZALO, phone=phone)

    assert b.incident_id == a.incident_id  # tin mới gộp vào đúng sự vụ
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.triage.decided_by == ActorKind.HUMAN
    new = _new_entries(center, seen)
    assert [e.payload["category"] for e in new if e.action == "TRIAGE"] == ["P1"]
    assert not [e for e in new if e.action == "PRIORITY_OVERRIDE"]


def test_human_p2_raised_with_note_on_new_life_sign(center, operator):
    """T008: P2 do người đặt được nâng P1 kèm ghi chú khi tin mới có dấu hiệu tính mạng mới."""
    phone = "0900000242"
    a = center.ingest(NOT_P1, Channel.ZALO, phone=phone)
    center.set_priority(a.incident_id, Priority.P2, "gọi lại: nhà còn ở được, cần nước uống", operator)
    assert center.incident(a.incident_id).triage.category == Priority.P2

    b = center.ingest(BECOMES_P1, Channel.ZALO, phone=phone)

    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert RAISED_NOTE in inc.triage.rationale_vi
    human = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "PRIORITY_OVERRIDE"]
    assert [(e.actor_kind, e.actor_id, e.payload["to"]) for e in human] == [
        (ActorKind.HUMAN, operator.actor_id, "P2")
    ]


def test_floor_hold_then_human_downgrade(center, operator):
    """T009: sau lần F01 giữ sàn, chỉ người có lý do hạ được P1, đúng một bản ghi mang mã người."""
    phone = "0900000243"
    a = center.ingest(P1_MSG, Channel.ZALO, phone=phone)
    assert a.priority == Priority.P1.value
    center.ingest(RECEDING, Channel.ZALO, phone=phone)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert HOLD_PHRASE in inc.triage.rationale_vi
    seen = len(list(center.ledger))

    center.set_priority(
        a.incident_id, Priority.P2, "gọi lại: nước đã rút, cả nhà sang nhà hàng xóm", operator
    )

    overrides = [e for e in _new_entries(center, seen) if e.action == "PRIORITY_OVERRIDE"]
    assert len(overrides) == 1
    o = overrides[0]
    assert (o.actor_kind, o.actor_id) == (ActorKind.HUMAN, operator.actor_id)
    assert (o.payload["from"], o.payload["to"]) == ("P1", "P2")
    assert center.incident(a.incident_id).triage.category == Priority.P2
    # Không lần nào máy hạ P1: mọi dòng TRIAGE trước lần người hạ đều ghi P1.
    before = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "TRIAGE" and e.seq < o.seq]
    assert before
    assert {e.payload["category"] for e in before} == {"P1"}


# ------------------------------------------------------------------ F13 US8 (T044): tách, gộp tay của F09
def test_split_creates_new_ticket_and_blocks_auto_remerge(center, operator):
    """AC-F13-26: người trực thấy một sự vụ gộp nhầm hai hộ; tách ra mã phiếu mới, hệ thống không ghép lại cặp này."""
    from tests.test_center_flow import MSG_A, MSG_B

    a = center.ingest(MSG_A, Channel.WEB, phone="0900000341")
    b = center.ingest(MSG_B, Channel.ZALO, phone="0900000342")
    assert a.incident_id == b.incident_id
    origin = center.incident(a.incident_id)
    old_ticket = origin.ticket_code
    n = len(center.ledger)

    out = center.split_report(origin.incident_id, b.msg_id, "Hai hộ khác nhau, đã gọi lại xác nhận", operator)

    new = center.incident(out["new"]["incident_id"])
    assert new.ticket_code
    assert new.ticket_code != old_ticket
    assert new.report_ids == [b.msg_id]
    assert origin.ticket_code == old_ticket
    assert new.triage is not None  # cả hai được xếp lại
    assert origin.triage is not None
    [row] = [e for e in list(center.ledger)[n:] if e.action == "SPLIT"]
    assert (row.payload["report_id"], row.actor_id) == (b.msg_id, operator.actor_id)
    center.ingest(
        MSG_B, Channel.ZALO, phone="0900000343"
    )  # tin nhắc lại: vào một sự vụ, không ghép lại cặp đã tách
    center.tick()
    assert new.state not in (S.REJECTED, S.RESOLVED)
    assert new.report_ids[0] == b.msg_id
    assert b.msg_id not in origin.report_ids
    assert all(c.incident_id != new.incident_id for c in origin.possible_duplicates)
    assert all(c.incident_id != origin.incident_id for c in new.possible_duplicates)


def test_merge_keeps_higher_priority_and_old_ticket(center, operator):
    """AC-F13-27: gộp hai sự vụ cùng hộ; mức không thấp hơn; nguồn rời hàng đợi, mang "đã gộp vào"; mã cũ tra ra đích."""
    from tests.test_center_flow import FLAG_A, FLAG_B

    rank = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}
    src = center.incident(center.ingest(FLAG_A, Channel.ZALO, phone="0900000344").incident_id)
    dst = center.incident(center.ingest(FLAG_B, Channel.ZALO, phone="0900000344").incident_id)
    higher = min(src.triage.category, dst.triage.category, key=rank.__getitem__)
    reports = [*dst.report_ids, *src.report_ids]
    n = len(center.ledger)

    center.merge_incidents(dst.incident_id, src.incident_id, "Cùng một hộ, đã gọi lại", operator)

    assert sorted(dst.report_ids) == sorted(reports)
    assert rank[dst.triage.category] <= rank[higher]
    assert src.merged_into == dst.incident_id
    [row] = [v for v in center.queue() if v["incident_id"] == src.incident_id]
    assert row["state"] == "REJECTED"  # đã đóng: rời hàng đợi việc cần làm
    assert row["merged_into"] == dst.incident_id  # ghi chú "đã gộp vào" ở danh sách và chi tiết
    assert center.ticket_status(src.ticket_code)["merged_into"] == dst.ticket_code
    assert [e.action for e in list(center.ledger)[n:]].count("MANUAL_MERGE") == 1

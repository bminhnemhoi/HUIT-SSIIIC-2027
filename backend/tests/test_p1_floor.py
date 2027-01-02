"""Bất biến 4 / I3: chỉ con người được hạ P1 (AC-F01-14, AC-F18-06).

Tin gộp vào sau có thể làm mức tính lại thấp hơn (ví dụ "nước đang rút" làm tắt luật mắc kẹt khi
nước lên). Khi đó hệ thống GIỮ P1 và giữ nguyên trạng thái sự vụ: sự vụ ở TRIAGED vẫn nằm trong hàng chờ
điều động (không sang REVIEW, nơi bước đề xuất không giao đội). Đề nghị hạ mức của hệ thống đi qua cổng chính
sách và bị POL-001 chặn, đúng một dòng ``POLICY:CHAN`` cho mỗi lần giữ; lý do của lần xếp mức ghi "hệ thống đề
xuất hạ mức, chờ người quyết". Chỉ người có vai trò, có lý do, qua POL-001 mới hạ được P1. Nâng lên P1 thì vẫn
tự động.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable
from itertools import permutations

import pytest

from cuunan.dispatch.solver import eligible
from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Priority, TeamStatus
from cuunan.domain.models import DecisionLogEntry
from cuunan.domain.state_machine import SYSTEM, Actor
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyViolationError
from cuunan.service import CommandCenter, PlanDecision, ReviewDecision
from cuunan.service import center as center_module
from tests.conftest import Clock

S = IncidentState
PHONE = "0900000222"
P1_MSG = (
    "Cứu với, cả nhà 3 người đang mắc kẹt trên mái, nước đang lên nhanh, "
    "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên"
)
RECEDING = "nước đang rút rồi nhưng vẫn còn kẹt trên mái"
RECEDING_MORE = "nước rút bớt rồi, cả nhà vẫn ngồi trên mái"
SAFE = "cả nhà đã an toàn rồi, hàng xóm đưa đi rồi"
STILL = "nước không lên nữa, vẫn ở trên mái"
RISING = "nước lại lên nữa, vẫn kẹt trên mái"
SUPPLIES = "nhà cần nước uống và mì tôm"
BABY = "nhà có em bé 2 tháng tuổi, nước đang lên"
NOT_P1 = "nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, cần nước uống"
BECOMES_P1 = "giờ cả nhà mắc kẹt trên mái rồi, nước đang lên nhanh"
# AC-F01-14, AC-F18-06: câu bắt buộc trong lý do của lần xếp mức khi hệ thống giữ P1.
HOLD_PHRASE = "hệ thống đề xuất hạ mức, chờ người quyết"
# Dòng nhật ký của lần cổng chặn đề nghị hạ P1 của hệ thống: (hành động, hành động bị chặn, [(mã luật, kết quả)]).
SYSTEM_DOWNGRADE_BLOCK = ("POLICY:CHAN", "DOI_MUC_UU_TIEN", [("POL-001", "CHAN")])


def p1_drops_without_human(entries: Iterable[DecisionLogEntry]) -> list[str]:
    """Đọc nhật ký theo thứ tự, trả các lần một sự vụ rời P1 mà KHÔNG phải do người hạ qua POL-001.

    Mức hiện hành của sự vụ đổi ở dòng ``TRIAGE`` (hệ thống) và ``PRIORITY_OVERRIDE`` (người).
    Rời P1 chỉ hợp lệ ở dòng ``PRIORITY_OVERRIDE`` của người có vai trò, có lý do, đã qua POL-001.
    """
    current: dict[str, str] = {}
    bad: list[str] = []
    for e in entries:
        if e.incident_id is None or e.action not in {"TRIAGE", "PRIORITY_OVERRIDE"}:
            continue
        new = e.payload["category"] if e.action == "TRIAGE" else e.payload["to"]
        if current.get(e.incident_id) == "P1" and new != "P1":
            by_human = (
                e.action == "PRIORITY_OVERRIDE"
                and e.actor_kind == ActorKind.HUMAN
                and bool(e.payload.get("role"))
                and bool(str(e.payload.get("reason", "")).strip())
                and "POL-001" in e.payload.get("policy", [])
            )
            if not by_human:
                bad.append(
                    f"seq {e.seq}: {e.incident_id} P1→{new} bởi {e.actor_kind}:{e.actor_id} ({e.action})"
                )
        current[e.incident_id] = new
    return bad


def holds_without_one_block(entries: Iterable[DecisionLogEntry]) -> list[str]:
    """Mỗi lần giữ P1 (dòng ``TRIAGE`` có ``p1_held``) có đúng một ``POLICY:CHAN`` của POL-001 ngay trước nó.

    Dòng chặn là đề nghị ``DOI_MUC_UU_TIEN`` của bước xếp mức (``system:triage``). Lần xếp mức không giữ P1 thì
    không có dòng chặn nào của bước này.
    """
    blocks: dict[str, list[DecisionLogEntry]] = {}
    bad: list[str] = []
    for e in entries:
        if e.incident_id is None:
            continue
        if e.action.startswith("POLICY:") and e.payload.get("by") == "system:triage":
            rules = [(r["rule_id"], r["verdict"]) for r in e.payload["rules"]]
            if (e.action, e.payload["requested"], rules) != SYSTEM_DOWNGRADE_BLOCK:
                bad.append(f"seq {e.seq}: dòng chặn lạ {e.action} {e.payload}")
            blocks.setdefault(e.incident_id, []).append(e)
        elif e.action == "TRIAGE":
            got = len(blocks.pop(e.incident_id, []))
            want = 1 if "p1_held" in e.payload else 0
            if got != want:
                bad.append(f"seq {e.seq}: {e.incident_id} giữ P1={bool(want)} nhưng có {got} dòng chặn")
    bad.extend(f"{iid}: {len(b)} dòng chặn không kèm lần giữ P1" for iid, b in blocks.items() if b)
    return bad


def system_moved_p1_to_review(entries: Iterable[DecisionLogEntry]) -> list[str]:
    """Giữ P1 không đổi trạng thái: không có chuyển ``→ REVIEW`` nào của máy khi sự vụ đang P1."""
    current: dict[str, str] = {}
    bad: list[str] = []
    for e in entries:
        if e.incident_id is None:
            continue
        if e.action == "TRIAGE":
            current[e.incident_id] = e.payload["category"]
        elif e.action == "PRIORITY_OVERRIDE":
            current[e.incident_id] = e.payload["to"]
        elif (
            e.action.endswith("->REVIEW")
            and e.actor_kind != ActorKind.HUMAN
            and current.get(e.incident_id) == "P1"
        ):
            bad.append(f"seq {e.seq}: {e.incident_id} {e.action} bởi {e.actor_kind}:{e.actor_id}")
    return bad


def test_drop_scanner_reports_a_system_downgrade_and_accepts_a_logged_human_one():
    """Đối chứng dương cho ``p1_drops_without_human`` (F04 T017, AC-F04-14) trên nhật ký dựng tay: lỗi xếp lại đã sửa
    nên không còn kịch bản thật nào hạ P1, nhưng bộ quét vẫn phải bắt được nếu lỗi quay lại."""
    ledger = DecisionLedger()

    def triage_line(iid: str, cat: str) -> None:
        ledger.append(
            actor_kind=ActorKind.SYSTEM, actor_id="triage", action="TRIAGE", incident_id=iid,
            payload={"category": cat},
        )  # fmt: skip

    def override(iid: str, to: str, **payload: object) -> None:
        ledger.append(
            actor_kind=ActorKind.HUMAN, actor_id="op-1", action="PRIORITY_OVERRIDE", incident_id=iid,
            payload={"from": "P1", "to": to, **payload}, approver_id="op-1", inputs_hash="0" * 64,
        )  # fmt: skip

    triage_line("sys", "P1")
    triage_line("sys", "P2")  # hệ thống tự hạ: phải bị báo
    triage_line("human", "P1")
    override("human", "P3", role="truc_xa", reason="đã gọi lại, cả nhà đã sơ tán", policy=["POL-001"])
    triage_line("redacted", "P1")
    # lý do chỉ có SĐT bị che thành "[SĐT]" trước khi băm: vẫn là lý do người đã nhập
    override("redacted", "P2", role="truc_xa", reason="0900000333", policy=["POL-001"])
    triage_line("no-role", "P1")
    override("no-role", "P2", role=None, reason="nhầm", policy=["POL-001"])
    triage_line("no-policy", "P1")
    override("no-policy", "P2", role="truc_xa", reason="nhầm", policy=[])

    assert [e.payload["reason"] for e in ledger if e.incident_id == "redacted" and "reason" in e.payload] == [
        "[SĐT]"
    ]
    found = p1_drops_without_human(ledger)
    assert [line.split()[2] for line in found] == ["sys", "no-role", "no-policy"]


def _ledger_category(center: CommandCenter, incident_id: str) -> str | None:
    last = None
    for e in center.ledger.for_incident(incident_id):
        if e.action == "TRIAGE":
            last = e.payload["category"]
        elif e.action == "PRIORITY_OVERRIDE":
            last = e.payload["to"]
    return last


def _triage_entries(center: CommandCenter, incident_id: str) -> list[DecisionLogEntry]:
    return [e for e in center.ledger.for_incident(incident_id) if e.action == "TRIAGE"]


def _blocks(center: CommandCenter, incident_id: str) -> list[DecisionLogEntry]:
    return [e for e in center.ledger.for_incident(incident_id) if e.action == "POLICY:CHAN"]


def _assert_floor_held(center: CommandCenter) -> None:
    assert p1_drops_without_human(center.ledger) == []
    assert holds_without_one_block(center.ledger) == []
    assert system_moved_p1_to_review(center.ledger) == []
    assert not [
        e for e in center.ledger if e.action == "PRIORITY_OVERRIDE" and e.actor_kind != ActorKind.HUMAN
    ]
    assert center.ledger.verify()


# ------------------------------------------------------------------ tái hiện đúng ca trong báo cáo rà soát


def test_merged_receding_message_keeps_p1_and_its_place_in_the_dispatch_queue(center, clock):
    """Ca R1: tin 2 cùng SĐT 'nước đang rút ... vẫn còn kẹt' từng đưa sự vụ về P2, decided_by=system.

    AC-F01-14, AC-F18-06: mức vẫn P1, trạng thái không đổi (TRIAGED, vẫn trong hàng chờ điều động), đề nghị hạ mức
    của hệ thống bị POL-001 chặn với đúng một dòng nhật ký, lý do ghi "hệ thống đề xuất hạ mức, chờ người quyết".
    """
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.state == S.TRIAGED
    assert "R_TINH_MANG_MAC_KET_NUOC_LEN" in inc.triage.rule_hits
    clock.advance(minutes=10)
    seen = len(center.ledger)

    b = center.ingest(RECEDING, Channel.ZALO, phone=PHONE)

    assert b.merged
    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.water_trend.value == "dang_rut"  # luật mắc kẹt + nước lên không còn kích hoạt
    assert inc.triage.category == Priority.P1
    assert inc.triage.decided_by == ActorKind.SYSTEM
    assert "R_TINH_MANG_MAC_KET_NUOC_LEN" in inc.triage.rule_hits  # căn cứ của P1 vẫn hiện
    assert HOLD_PHRASE in inc.triage.rationale_vi
    assert "chỉ con người được hạ P1" in inc.triage.rationale_vi
    assert inc.state == S.TRIAGED  # trạng thái không đổi: vẫn trong hàng chờ điều động
    assert a.incident_id not in center.pending_reviews()
    assert (b.state, b.priority) == ("TRIAGED", "P1")

    new = list(center.ledger)[seen:]
    assert not [e.action for e in new if e.action.startswith("STATE:")]
    triaged = _triage_entries(center, a.incident_id)
    assert [e.payload["category"] for e in triaged] == ["P1", "P1"]
    # Mức hệ thống tính lại (bị chặn) là CHO_NGUOI_DUYET, không phải P2: tin đầu có "Cứu với", và lời kêu cứu không
    # có luật tính mạng thì không bao giờ tự xếp P2/P3 (R_KEU_CUU).
    assert triaged[-1].payload["p1_held"] == {"recomputed": "CHO_NGUOI_DUYET"}
    blocks = [e for e in new if e.action.startswith("POLICY:")]
    assert len(blocks) == 1
    block = blocks[0]
    assert block.action == "POLICY:CHAN"
    assert block.incident_id == a.incident_id
    assert block.payload["requested"] == "DOI_MUC_UU_TIEN"
    assert block.payload["by"] == "system:triage"
    assert [(r["rule_id"], r["verdict"]) for r in block.payload["rules"]] == [("POL-001", "CHAN")]
    assert block.seq < triaged[-1].seq  # đề nghị bị chặn trước, rồi lần xếp mức ghi P1 được giữ
    assert not [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    _assert_floor_held(center)


@pytest.mark.parametrize(
    ("first", "second", "phone"),
    [
        pytest.param(
            P1_MSG,
            "nuoc dang rut roi nhung ca nha van con ket tren mai o thon My Xuan",
            "0900000456",
            id="AC-F01-14",
        ),
        pytest.param(
            "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
            "nuoc dang rut roi nhung van con ket tren mai",
            "0900000457",
            id="AC-F18-06",
        ),
    ],
)
def test_spec_scenarios_keep_p1_and_state_with_one_pol001_block(center, clock, first, second, phone):
    """Hai kịch bản của spec, tin sau không dấu: mức vẫn P1, trạng thái không đổi, một dòng chặn POL-001."""
    a = center.ingest(first, Channel.ZALO, phone=phone)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    before = inc.state
    clock.advance(minutes=10)
    seen = len(center.ledger)

    b = center.ingest(second, Channel.ZALO, phone=phone)

    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    new = list(center.ledger)[seen:]
    assert _triage_entries(center, a.incident_id)[-1].payload["p1_held"]["recomputed"] != "P1"
    assert inc.triage.category == Priority.P1
    assert inc.state == before == S.TRIAGED
    assert HOLD_PHRASE in inc.triage.rationale_vi
    assert not [e.action for e in new if e.action.startswith("STATE:")]
    assert [e.action for e in new if e.action.startswith("POLICY:")] == ["POLICY:CHAN"]
    _assert_floor_held(center)


def test_p1_that_would_drop_to_abstain_is_held_too(center, clock):
    """Tin 'đã an toàn' + tin 'nước đang rút' từng biến P1 thành CHO_NGUOI_DUYET (mất thứ tự P1, mất I4)."""
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    for text in (SAFE, RECEDING):
        clock.advance(minutes=5)
        center.ingest(text, Channel.ZALO, phone=PHONE)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert not inc.triage.abstained
    assert inc.state == S.TRIAGED  # không sang REVIEW: lần đề xuất sau vẫn xét nó
    assert a.incident_id not in center.pending_reviews()
    assert _triage_entries(center, a.incident_id)[-1].payload["p1_held"] == {"recomputed": "CHO_NGUOI_DUYET"}
    assert "chờ người duyệt" in inc.triage.rationale_vi
    assert HOLD_PHRASE in inc.triage.rationale_vi
    _assert_floor_held(center)


def test_each_hold_writes_exactly_one_pol001_block_and_says_so(center, clock):
    """Hai lần giữ liên tiếp: hai dòng chặn POL-001, mỗi dòng ngay trước dòng TRIAGE giữ P1 của nó."""
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    for n, text in enumerate((RECEDING, RECEDING_MORE), start=1):
        clock.advance(minutes=10)
        center.ingest(text, Channel.ZALO, phone=PHONE)
        inc = center.incident(a.incident_id)
        assert inc.triage.category == Priority.P1
        assert inc.state == S.TRIAGED
        assert HOLD_PHRASE in inc.triage.rationale_vi
        assert len(_blocks(center, a.incident_id)) == n
        assert sum("p1_held" in e.payload for e in _triage_entries(center, a.incident_id)) == n
    _assert_floor_held(center)


def test_only_a_human_with_role_and_reason_lowers_the_held_p1(center, clock, operator):
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    clock.advance(minutes=10)
    center.ingest(RECEDING, Channel.ZALO, phone=PHONE)
    assert len(_blocks(center, a.incident_id)) == 1  # đề nghị hạ của hệ thống

    with pytest.raises(PolicyViolationError):  # tác nhân hệ thống
        center.set_priority(a.incident_id, Priority.P2, "nước đã rút", SYSTEM)
    with pytest.raises(PolicyViolationError):  # người nhưng không có vai trò
        center.set_priority(a.incident_id, Priority.P2, "nước đã rút", Actor(ActorKind.HUMAN, "khach"))
    with pytest.raises(PolicyViolationError):  # người có vai trò nhưng không ghi lý do
        center.set_priority(a.incident_id, Priority.P2, "   ", operator)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.state == S.TRIAGED
    blocked = [e for e in center.ledger if e.action == "POLICY:CHAN"]
    assert len(blocked) == 4
    assert all(r["rule_id"] == "POL-001" for e in blocked for r in e.payload["rules"])

    center.set_priority(a.incident_id, Priority.P2, "gọi lại: nước rút, cả nhà vẫn ổn trên gác", operator)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P2
    assert inc.triage.decided_by == ActorKind.HUMAN
    assert inc.state == S.TRIAGED
    override = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert len(override) == 1
    assert override[0].actor_kind == ActorKind.HUMAN
    assert override[0].actor_id == operator.actor_id
    assert override[0].payload["from"] == "P1"
    assert override[0].payload["to"] == "P2"
    assert override[0].payload["role"] == "truc_xa"
    assert override[0].payload["reason"] == "gọi lại: nước rút, cả nhà vẫn ổn trên gác"
    assert override[0].payload["policy"] == ["POL-001"]
    _assert_floor_held(center)


def _p1_sent_to_review_by_a_callback(center: CommandCenter, operator: Actor) -> str:
    """P1 ở REVIEW vì lý do khác lần giữ P1: người trực gọi lại và ghi 'thông tin sai'."""
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    center.record_callback(a.incident_id, CallbackResult.SAI_THONG_TIN, "thông tin chưa khớp", operator)
    inc = center.incident(a.incident_id)
    assert inc.state == S.REVIEW
    assert inc.triage.category == Priority.P1
    return a.incident_id


def test_p1_in_review_for_another_reason_stays_there_and_a_reviewer_may_lower_it(center, clock, operator):
    """Giữ P1 không đổi trạng thái theo cả chiều ngược lại: P1 đang ở REVIEW thì ở lại REVIEW chờ người duyệt."""
    iid = _p1_sent_to_review_by_a_callback(center, operator)
    clock.advance(minutes=10)
    seen = len(center.ledger)
    assert center.ingest(RECEDING, Channel.ZALO, phone=PHONE).incident_id == iid
    inc = center.incident(iid)
    assert inc.triage.category == Priority.P1
    assert inc.state == S.REVIEW
    assert iid in center.pending_reviews()
    new = list(center.ledger)[seen:]
    assert not [e.action for e in new if e.action.startswith("STATE:")]
    assert [e.action for e in new if e.action.startswith("POLICY:")] == ["POLICY:CHAN"]

    center.review(
        iid,
        ReviewDecision(action="doi_muc", priority=Priority.P2, reason="gọi lại lần hai: nước rút, cả nhà ổn"),
        operator,
    )
    inc = center.incident(iid)
    assert inc.triage.category == Priority.P2
    assert inc.triage.decided_by == ActorKind.HUMAN
    assert inc.state == S.TRIAGED
    override = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert [(e.payload["from"], e.payload["to"], e.payload["policy"]) for e in override] == [
        ("P1", "P2", ["POL-001"])
    ]
    _assert_floor_held(center)


def test_human_p1_is_also_held_and_stays_queued(center, clock, operator):
    """P1 người đã chốt (đặt P1 có lý do) cũng không bị tin sau hạ; sự vụ vẫn ở hàng chờ điều động."""
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    clock.advance(minutes=10)
    center.ingest(RECEDING, Channel.ZALO, phone=PHONE)
    center.set_priority(a.incident_id, Priority.P1, "gọi lại: vẫn kẹt, giữ P1", operator)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.triage.decided_by == ActorKind.HUMAN
    assert inc.state == S.TRIAGED

    clock.advance(minutes=10)
    center.ingest(RECEDING_MORE, Channel.ZALO, phone=PHONE)

    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.triage.decided_by == ActorKind.HUMAN
    assert inc.triage.override_reason == "gọi lại: vẫn kẹt, giữ P1"
    assert inc.state == S.TRIAGED
    assert a.incident_id not in center.pending_reviews()
    assert HOLD_PHRASE in inc.triage.rationale_vi
    assert "người trực đã quyết: gọi lại: vẫn kẹt, giữ P1" in inc.triage.rationale_vi
    assert len(_blocks(center, a.incident_id)) == 2
    _assert_floor_held(center)


LOST_CONTACT_ELDERLY = (
    "Mẹ tôi 90 tuổi ở thôn 5, xã Hòa Thịnh, huyện Tây Hòa. Nhà cấp 4 thấp, không có gác. "
    "Từ tối qua tới giờ không liên lạc được."
)
LOST_CONTACT_RECEDED = (
    "Nhà mẹ tôi 90 tuổi ở thôn 5 xã Hòa Thịnh huyện Tây Hòa: nước đã rút rồi, vẫn chưa liên lạc được."
)


def test_held_p1_keeps_saying_it_rests_on_the_illustrative_zone(center, clock):
    """P1 chỉ nhờ vùng ngập minh họa (conftest), rồi tin "nước đã rút" gộp vào: giữ P1 và giữ cả nhãn minh họa."""
    from cuunan.triage.scoring import ILLUSTRATIVE_ZONE_RULE

    r = center.ingest(LOST_CONTACT_ELDERLY, Channel.WEB)
    t = center.incident(r.incident_id).triage
    assert t.category == Priority.P1
    assert ILLUSTRATIVE_ZONE_RULE in t.rule_hits
    clock.advance(minutes=30)
    assert center.ingest(LOST_CONTACT_RECEDED, Channel.WEB).incident_id == r.incident_id
    t = center.incident(r.incident_id).triage
    assert t.category == Priority.P1  # chỉ người hạ P1
    assert "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP" in t.rule_hits
    assert ILLUSTRATIVE_ZONE_RULE in t.rule_hits
    assert HOLD_PHRASE in t.rationale_vi
    _assert_floor_held(center)


def test_raising_to_p1_stays_automatic(center, clock):
    a = center.ingest(NOT_P1, Channel.ZALO, phone=PHONE)
    first = center.incident(a.incident_id).triage.category
    assert first != Priority.P1
    clock.advance(minutes=10)
    b = center.ingest(BECOMES_P1, Channel.ZALO, phone=PHONE)
    assert b.merged
    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.triage.decided_by == ActorKind.SYSTEM
    assert inc.state == S.TRIAGED  # nâng mức không cần chờ người
    assert "p1_held" not in _triage_entries(center, a.incident_id)[-1].payload
    assert HOLD_PHRASE not in inc.triage.rationale_vi
    assert not [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert not [e for e in center.ledger if e.action.startswith("POLICY:")]  # nâng mức không qua lần chặn nào


def test_p1_already_in_a_plan_is_held_without_leaving_the_plan(center, clock, commander):
    """Sự vụ đang chờ chỉ huy duyệt điều đội: giữ P1, không rút khỏi phương án; chỉ huy vẫn quyết."""
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    plan = center.propose_dispatch()
    assert center.incident(a.incident_id).state == S.PROPOSED
    clock.advance(minutes=10)
    center.ingest(RECEDING, Channel.ZALO, phone=PHONE)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.state == S.PROPOSED
    assert HOLD_PHRASE in inc.triage.rationale_vi
    assert len(_blocks(center, a.incident_id)) == 1

    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    assert center.incident(a.incident_id).state == S.ASSIGNED
    _assert_floor_held(center)


OTHER_P2 = "nhà tôi ở thôn Phú Thứ xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà 0.5m, có cụ già 80 tuổi, cần hỗ trợ"


def _one_free_team(center: CommandCenter) -> str:
    keep, *rest = sorted(center.store.teams)
    for tid in rest:
        center.store.teams[tid] = center.store.teams[tid].model_copy(
            update={"status": TeamStatus.DANG_LAM_NHIEM_VU}
        )
    return keep


def test_held_triaged_p1_is_in_the_next_dispatch_proposal(center, clock, commander):
    """AC-F18-06: sự vụ giữ P1 ở TRIAGED vẫn trong hàng chờ; lần đề xuất sau giao đội rảnh duy nhất cho nó trước P2."""
    team = _one_free_team(center)
    a = center.ingest(P1_MSG, Channel.ZALO, phone=PHONE)
    clock.advance(minutes=5)
    b = center.ingest(OTHER_P2, Channel.ZALO, phone="0900000223")
    assert not b.merged
    assert b.priority == Priority.P2.value
    clock.advance(minutes=5)
    center.ingest(RECEDING, Channel.ZALO, phone=PHONE)
    assert center.incident(a.incident_id).state == S.TRIAGED
    assert center.incident(a.incident_id).triage.category == Priority.P1

    plan = center.propose_dispatch(commander)

    stops = [(x["incident_id"], x["team_id"]) for x in plan["assignments"]]
    assert stops[0] == (a.incident_id, team)  # P1 là điểm đầu của đội; P2 có thể là điểm sau
    assert a.incident_id not in plan["unassigned"]
    assert plan["held_for_review"] == []
    assert center.incident(a.incident_id).state == S.PROPOSED
    assert not [e for e in center.ledger.for_incident(a.incident_id) if e.action.startswith("ALERT:")]

    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    inc = center.incident(a.incident_id)
    assert inc.state == S.ASSIGNED
    assert inc.assigned_team_id == team
    _assert_floor_held(center)


def test_p1_waiting_for_review_keeps_its_team_from_a_p2(center, clock, commander, operator):
    """Rà soát r1: P1 ở REVIEW từng rơi khỏi đề xuất, P2 lấy mất đội rảnh duy nhất, không có cảnh báo.

    Giữ P1 nay không đưa sự vụ sang REVIEW, nhưng P1 vẫn có thể ở REVIEW vì lý do khác (ở đây: gọi lại báo thông
    tin sai). A3: mọi P1 được phục vụ trước P2. Đội solver chọn cho P1 đang chờ duyệt được giữ lại (không đề xuất
    cho sự vụ khác), phương án ghi rõ P1 đang chờ duyệt, và người chỉ huy nhận cảnh báo. Duyệt xong thì đề xuất lại.
    """
    team = _one_free_team(center)
    iid = _p1_sent_to_review_by_a_callback(center, operator)
    clock.advance(minutes=5)
    b = center.ingest(OTHER_P2, Channel.ZALO, phone="0900000223")
    assert not b.merged
    assert b.priority == Priority.P2.value

    plan = center.propose_dispatch(commander)

    assert plan["assignments"] == []  # P2 không lấy đội của P1
    assert plan["unassigned"] == [b.incident_id]  # và phương án ghi rõ P2 chưa có đội, không bỏ sót
    assert plan["held_for_review"] == [iid]
    assert center.incident(b.incident_id).state == S.TRIAGED
    assert center.incident(iid).state == S.REVIEW  # đồ thị duyệt vẫn chờ người
    held = [e for e in center.ledger.for_incident(iid) if e.action == "ALERT:P1_CHO_DUYET"]
    assert len(held) == 1
    assert held[0].payload == {"plan_id": plan["plan_id"], "reserved_team_id": team}
    sse = [
        ev.data
        for ev in center.store.events_since(0)
        if ev.kind == "alert" and ev.data.get("kind") == "P1_CHO_DUYET"
    ]
    assert [x["incident_id"] for x in sse] == [iid]
    assert "xem lại" in sse[0]["message_vi"]
    assert center.store.teams[team].name in sse[0]["message_vi"]  # người chỉ huy đọc tên đội, không đọc mã
    assert team not in sse[0]["message_vi"]
    plan_row = next(e for e in center.ledger if e.action == "PLAN:DE_XUAT")
    assert plan_row.payload["held_for_review"] == {iid: team}

    center.review(iid, ReviewDecision(action="giu_muc", reason="gọi lại: vẫn kẹt trên mái"), operator)
    again = center.propose_dispatch(commander)
    stops = [(x["incident_id"], x["team_id"]) for x in again["assignments"]]
    assert stops[0] == (iid, team)  # P1 là điểm đầu của đội; P2 có thể là điểm sau
    assert again["held_for_review"] == []
    _assert_floor_held(center)


def test_p1_waiting_for_review_without_a_team_still_raises_p1_without_team(
    center, clock, commander, operator
):
    """Không còn đội rảnh: P1 đang chờ duyệt vẫn nằm trong danh sách chưa có đội và có cảnh báo P1_KHONG_DU_DOI."""
    for tid, t in list(center.store.teams.items()):
        center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})
    iid = _p1_sent_to_review_by_a_callback(center, operator)
    plan = center.propose_dispatch(commander)
    assert plan["unassigned"] == [iid]
    assert plan["held_for_review"] == []
    assert [e.action for e in center.ledger.for_incident(iid) if e.action.startswith("ALERT:")] == [
        "ALERT:P1_KHONG_DU_DOI"
    ]


PHONE_2 = "0900000224"
P1_OTHER_HOUSE = "Ông bà tôi 2 người kẹt trên nóc nhà, nước dâng lên nhanh lắm, ở thôn Phú Thứ xã Hòa Thịnh huyện Tây Hòa Phú Yên"
RECEDING_OTHER_HOUSE = "nước đang rút rồi nhưng ông bà vẫn còn kẹt trên nóc"


def _held_triaged_p1_next_to_a_p1_in_review(
    center: CommandCenter, clock: Clock, operator: Actor
) -> tuple[str, str]:
    """Hai hộ gần nhau: X là P1 ở REVIEW (gọi lại báo thông tin sai), Y là P1 được giữ, vẫn ở TRIAGED."""
    x = _p1_sent_to_review_by_a_callback(center, operator)
    clock.advance(minutes=3)
    y = center.ingest(P1_OTHER_HOUSE, Channel.ZALO, phone=PHONE_2)
    assert not y.merged
    clock.advance(minutes=3)
    assert center.ingest(RECEDING_OTHER_HOUSE, Channel.ZALO, phone=PHONE_2).incident_id == y.incident_id
    inc = center.incident(y.incident_id)
    assert (inc.state, inc.triage.category) == (S.TRIAGED, Priority.P1)
    assert HOLD_PHRASE in inc.triage.rationale_vi
    return x, y.incident_id


def test_held_triaged_p1_takes_another_free_team_when_a_p1_in_review_holds_one(
    center, clock, commander, operator
):
    """Rà soát D1: solver từng xếp X và Y chung một đội; đội đó được giữ cho X nên Y rơi khỏi phương án, không cảnh
    báo, trong khi đội kia rảnh. Đội giữ cho P1 chờ duyệt không nhận thêm điểm nào; Y lấy đội rảnh còn lại."""
    x, y = _held_triaged_p1_next_to_a_p1_in_review(center, clock, operator)

    plan = center.propose_dispatch(commander)

    held = next(e for e in center.ledger if e.action == "PLAN:DE_XUAT").payload["held_for_review"]
    assert list(held) == [x]
    stops = {a["incident_id"]: a["team_id"] for a in plan["assignments"]}
    assert set(stops) == {y}
    assert stops[y] != held[x]  # không đi chung đội đang được giữ
    assert plan["unassigned"] == []
    assert plan["held_for_review"] == [x]
    assert center.incident(y).state == S.PROPOSED
    assert [e.action for e in center.ledger.for_incident(y) if e.action.startswith("ALERT:")] == []
    assert [e.action for e in center.ledger.for_incident(x) if e.action.startswith("ALERT:")] == [
        "ALERT:P1_CHO_DUYET"
    ]
    _assert_floor_held(center)


def test_held_triaged_p1_without_a_team_beside_a_p1_in_review_is_unassigned_and_alerted(
    center, clock, commander, operator
):
    """Chỉ một đội rảnh và đội đó được giữ cho X ở REVIEW: Y không bị bỏ sót mà nằm trong danh sách chưa có đội,
    có cảnh báo P1_KHONG_DU_DOI, và vẫn ở TRIAGED cho lần đề xuất sau."""
    team = _one_free_team(center)
    x, y = _held_triaged_p1_next_to_a_p1_in_review(center, clock, operator)

    plan = center.propose_dispatch(commander)

    assert plan["assignments"] == []
    assert plan["held_for_review"] == [x]
    assert plan["unassigned"] == [y]
    row = next(e for e in center.ledger if e.action == "PLAN:DE_XUAT")
    assert row.payload["held_for_review"] == {x: team}
    assert row.payload["unassigned"] == [y]
    alerts = [e for e in center.ledger.for_incident(y) if e.action.startswith("ALERT:")]
    assert [(e.action, e.payload["plan_id"]) for e in alerts] == [("ALERT:P1_KHONG_DU_DOI", plan["plan_id"])]
    sse = [ev.data for ev in center.store.events_since(0) if ev.kind == "alert"]
    assert sorted((d["kind"], d["incident_id"]) for d in sse) == sorted(
        [("P1_CHO_DUYET", x), ("P1_KHONG_DU_DOI", y)]
    )
    assert center.incident(y).state == S.TRIAGED
    _assert_floor_held(center)


# ------------------------------------------------------------------ kiểm thử thuộc tính trên nhiều thứ tự gộp

_MESSAGES = {
    "p1": P1_MSG,
    "rut": RECEDING,
    "rut_them": RECEDING_MORE,
    "an_toan": SAFE,
    "dung": STILL,
    "len_lai": RISING,
    "nhu_yeu": SUPPLIES,
    "em_be": BABY,
}
# Hộ thứ hai, số khác: hai sự vụ cùng chờ điều động thì phương án phải tính đủ cả hai (rà soát D1).
_SECOND_HOUSE = {"ho_2": P1_OTHER_HOUSE, "ho_2_rut": RECEDING_OTHER_HOUSE}
_ACTIONS = (
    "goi_lai_xac_nhan",
    "goi_lai_sai",
    "ghim",
    "tick",
    "de_xuat",
    "nguoi_ha",
    "he_thong_ha",
    "duyet_giu",
)


def _dispatchable(center: CommandCenter) -> set[str]:
    """Sự vụ bước đề xuất phải xét: TRIAGED, ESCALATED và P1 đang chờ người xem lại, đủ điều kiện điều động."""
    pool = [
        i
        for i in center.store.incidents.values()
        if i.state in {S.TRIAGED, S.ESCALATED}
        or (i.state == S.REVIEW and i.triage is not None and i.triage.category == Priority.P1)
    ]
    return {i.incident_id for i in eligible(pool)}


def plan_leaves_out(center: CommandCenter, want: set[str], plan: dict) -> list[str]:
    """Phương án không bỏ sót ai: mỗi sự vụ đủ điều kiện được giao, nằm trong danh sách chưa có đội, hoặc đang được giữ
    đội chờ duyệt. P1 không được giao thì có đúng một cảnh báo của chính phương án này."""
    assigned = {a["incident_id"] for a in plan["assignments"]}
    listed = assigned | set(plan["unassigned"]) | set(plan["held_for_review"])
    bad = [f"{iid}: không có trong phương án {plan['plan_id']}" for iid in sorted(want - listed)]
    for iid in sorted(listed - assigned):
        triage = center.incident(iid).triage
        if triage is None or triage.category != Priority.P1:
            continue
        alerts = [
            e.action
            for e in center.ledger.for_incident(iid)
            if e.action.startswith("ALERT:") and e.payload.get("plan_id") == plan["plan_id"]
        ]
        if len(alerts) != 1:
            bad.append(f"{iid}: P1 không được giao, cảnh báo {alerts}")
    return bad


def _step(center: CommandCenter, step: str, operator: Actor) -> list[str]:
    """Một bước của chuỗi: một tin gộp vào, hoặc một thao tác không nhằm hạ mức (trừ 'nguoi_ha').

    Trả các lỗi tìm thấy ngay ở bước này (bước đề xuất kiểm phương án không bỏ sót sự vụ nào).
    """
    if step in _MESSAGES:
        center.ingest(_MESSAGES[step], Channel.ZALO, phone=PHONE)
        return []
    if step in _SECOND_HOUSE:
        center.ingest(_SECOND_HOUSE[step], Channel.ZALO, phone=PHONE_2)
        return []
    incs = sorted(center.store.incidents.values(), key=lambda i: i.incident_id)
    problems: list[str] = []
    if step == "tick":
        center.tick()
    elif step == "de_xuat":
        want = _dispatchable(center)
        problems = plan_leaves_out(center, want, center.propose_dispatch())
    for inc in incs:
        iid = inc.incident_id
        p1 = inc.triage is not None and inc.triage.category == Priority.P1
        if step == "goi_lai_xac_nhan":
            center.record_callback(iid, CallbackResult.XAC_NHAN, "còn kẹt", operator)
        elif step == "goi_lai_sai":
            center.record_callback(iid, CallbackResult.SAI_THONG_TIN, "thông tin chưa khớp", operator)
        elif step == "ghim":
            center.set_location(iid, 12.889, 109.257, operator, "ghim theo lời kể")
        elif step == "he_thong_ha" and p1:
            with pytest.raises(PolicyViolationError):
                center.set_priority(iid, Priority.P3, "hệ thống tự hạ", SYSTEM)
        elif step == "nguoi_ha" and p1 and inc.triage is not None:
            center.set_priority(iid, Priority.P2, "gọi lại: đã sơ tán lên nhà cao tầng", operator)
        elif step == "duyet_giu" and iid in center.pending_reviews() and inc.triage is not None:
            undecided = inc.triage.category == Priority.CHO_NGUOI_DUYET
            decision = (
                ReviewDecision(action="doi_muc", priority=Priority.P2, reason="gọi lại: xếp P2")
                if undecided
                else ReviewDecision(action="giu_muc", reason="gọi lại: giữ mức")
            )
            center.review(iid, decision, operator)
    return problems


def _run_and_check(
    make_center: Callable[[], tuple[CommandCenter, Clock]], steps: list[str], operator: Actor
) -> None:
    center, clock = make_center()
    before: dict[str, Priority | None] = {}
    seen = 0
    for step in steps:
        assert _step(center, step, operator) == [], (steps, step)
        clock.advance(minutes=7)
        new_entries = list(center.ledger)[seen:]
        seen = len(center.ledger)
        humans = {
            e.incident_id
            for e in new_entries
            if e.action == "PRIORITY_OVERRIDE"
            and e.actor_kind == ActorKind.HUMAN
            and e.payload["from"] == "P1"
        }
        for inc in center.store.incidents.values():
            now = inc.triage.category if inc.triage else None
            if before.get(inc.incident_id) == Priority.P1 and now != Priority.P1:
                assert inc.incident_id in humans, f"{steps}: P1→{now} sau bước {step!r} mà không có người hạ"
            assert _ledger_category(center, inc.incident_id) == (now.value if now else None), steps
            before[inc.incident_id] = now
    assert p1_drops_without_human(center.ledger) == [], steps
    assert holds_without_one_block(center.ledger) == [], steps  # mỗi lần giữ P1: đúng một dòng chặn POL-001
    assert system_moved_p1_to_review(center.ledger) == [], steps  # giữ P1 không đổi trạng thái
    assert center.ledger.verify()


@pytest.fixture
def make_center(settings, clock, monkeypatch):
    """Mỗi chuỗi một trung tâm mới; dùng chung bộ giải địa chỉ (chỉ đọc) cho nhanh."""
    resolver = CommandCenter(settings, use_configured_client=False, clock=clock).resolver
    monkeypatch.setattr(center_module.AdminResolver, "for_area", lambda _settings: resolver)

    def make() -> tuple[CommandCenter, Clock]:
        fresh = Clock()
        return CommandCenter(settings, use_configured_client=False, clock=fresh), fresh

    return make


def test_p1_never_drops_without_a_human_over_all_orders_of_core_messages(make_center, operator):
    for order in permutations(["p1", "rut", "an_toan", "len_lai"]):
        _run_and_check(make_center, list(order), operator)


def test_dispatch_leaves_out_no_one_over_all_orders_of_two_households(make_center, operator):
    """Hộ một vào REVIEW vì gọi lại báo sai, hộ hai được giữ P1: mọi thứ tự, mỗi phương án tính đủ cả hai."""
    for order in permutations(["goi_lai_sai", "ho_2", "ho_2_rut", "de_xuat"]):
        _run_and_check(make_center, ["p1", *order, "de_xuat"], operator)


def test_p1_never_drops_without_a_human_over_random_merge_and_operator_sequences(make_center, operator):
    rng = random.Random(20261212)
    pool = [*_MESSAGES, *_SECOND_HOUSE, *_ACTIONS]
    for _ in range(40):
        steps = ["p1", *rng.choices(pool, k=rng.randint(2, 6))]
        rng.shuffle(steps)
        _run_and_check(make_center, steps, operator)

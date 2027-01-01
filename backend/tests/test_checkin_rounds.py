"""F32 US1, US2, US5, US6: soạn, xem trước, duyệt, gửi, hết hạn, hủy, đóng, tổng kết (contracts/checkin-flow.md).

Hộ và khóa liên lạc là tổng hợp. Vùng ngập của đồ gá: vĩ 12.86–12.92, kinh 109.22–109.30. Mặc định CAP ``Exercise`` là
diễn tập, nên mọi tin đi bộ nối giả lập; ca nào cần bộ nối thật thì đặt ``ACTUAL``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import timedelta, timezone
from pathlib import Path

import pytest

import cuunan
from cuunan.checkin.models import AreaSpec, CheckInMessage
from cuunan.checkin.service import CheckInError
from cuunan.comms import templates
from cuunan.comms.templates import FOOTER
from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.households import Household, HouseholdState, StatusSource
from cuunan.domain.state_machine import Actor
from cuunan.modes.state import ModeChangeRequest
from cuunan.service import CommandCenter
from cuunan.service.center import RoleDeniedError
from tests.conftest import Clock
from tests.test_household_review import hh
from tests.test_ledger_decisions import PHONE_SHAPE
from tests.test_restart_resume import durable, kill

VN = timezone(timedelta(hours=7))
CMD = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
TRUC_ACTOR = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
THON1 = AreaSpec(kind="thon", thon=["Thôn 1"])
ACTUAL = {"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-thu"}
SQUARE = [[109.22, 12.86], [109.30, 12.86], [109.30, 12.92], [109.22, 12.92], [109.22, 12.86]]


def homes(n: int, *, thon: str = "Thôn 1", prefix: str = "H", **kw) -> list[Household]:
    """``n`` hộ tổng hợp trong vùng ngập của đồ gá, mỗi hộ một khóa liên lạc riêng."""
    return [
        hh(
            f"{prefix}-{i:04d}",
            at=(12.870 + (i % 40) * 0.001, 109.230 + (i // 40) * 0.001),
            thon=thon,
            contact_ref=f"ref-{prefix.lower()}{i:04d}",
            **kw,
        )
        for i in range(n)
    ]


@dataclass
class RealConnector:
    """Bộ nối kênh thật giả dạng cho kiểm thử: chỉ ghi khóa liên lạc đã nhận tin, không gửi đi đâu."""

    channel: Channel = Channel.SMS
    simulated: bool = False
    sent: list[str] = field(default_factory=list)

    def send(self, msg: CheckInMessage) -> bool:
        self.sent.append(msg.contact_ref)
        return True


def opened(center: CommandCenter, households: list[Household], area: AreaSpec = THON1, **kw) -> str:
    center.households.load(households)
    kind, minutes = kw.get("kind", "mua_lu"), kw.get("minutes", 60)
    return center.checkin.draft(area, kind, minutes, kw.get("actor", TRUC_ACTOR)).round_id


def sent(center: CommandCenter, households: list[Household], **kw) -> str:
    """Đợt đã duyệt và đã giao tin (bộ nối giả lập)."""
    rid = opened(center, households, **kw)
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    return rid


def go_online(center: CommandCenter) -> None:
    if center.mode != OperatingMode.ONLINE:
        req = ModeChangeRequest(from_mode=center.mode, to_mode=OperatingMode.ONLINE, reason="Có mạng lại")
        center.modes.change(req, CMD)


def real_center(settings: Settings, clock: Clock) -> tuple[CommandCenter, RealConnector]:
    center = CommandCenter(settings.model_copy(update=ACTUAL), use_configured_client=False, clock=clock)
    real = RealConnector()
    center.checkin.register_connector(real)
    return center, real


def entries(center: CommandCenter, action: str) -> list:
    return [e for e in center.ledger if e.action == action]


# ------------------------------------------------------------------ US1: người chỉ huy kích hoạt
def test_no_round_without_commander(center, clock, checkin_template):
    """AC-F32-01: tin mới và nhiều giờ trôi qua không mở đợt nào; mọi đợt đã duyệt đều có người duyệt vai chi_huy."""
    center.households.load(homes(5))
    for i in range(10):
        center.ingest(f"Nha toi o thon 1 xa Hoa Thinh nuoc dang len nhanh, co {i + 2} nguoi", Channel.SMS)
        clock.advance(minutes=20)
        center.tick()
    clock.advance(hours=6)
    center.tick()
    assert center.checkin.rounds() == []
    assert not [e for e in center.ledger if e.action.startswith("CHECKIN:")]
    rid = center.checkin.draft(THON1, "mua_lu", 60, TRUC_ACTOR).round_id
    center.checkin.approve(rid, CMD)
    approved = entries(center, "CHECKIN:APPROVED")
    assert approved
    assert all(e.payload["approver_role"] == "chi_huy" for e in approved)
    assert all(e.approver_id == e.payload["approver_id"] for e in approved)


def test_only_http_drafts_rounds():
    """R-01 lớp 1: ngoài điểm HTTP soạn nháp, không mã nào của máy chủ mở đợt (không tick, không bộ nghe cảnh báo)."""
    src = Path(cuunan.__file__).parent
    callers = sorted(
        p.relative_to(src).as_posix() for p in src.rglob("*.py") if "checkin.draft(" in p.read_text("utf-8")
    )
    assert callers == ["api/checkins.py"]


def test_only_commander_approves(center, checkin_template):
    """AC-F32-05: cán bộ trực duyệt bị từ chối, hàng đợi rỗng; người chỉ huy duyệt thì đợt sang "đã duyệt"."""
    rid = opened(center, homes(3))
    with pytest.raises(RoleDeniedError, match="Người chỉ huy"):
        center.checkin.approve(rid, TRUC_ACTOR)
    assert center.checkin.round(rid).state == "nhap"
    assert center.checkin.outbox(rid) == []
    rnd, queued = center.checkin.approve(rid, CMD)
    assert rnd.state == "da_duyet"
    assert queued == 3
    (entry,) = entries(center, "CHECKIN:APPROVED")
    assert entry.payload == {
        "round_id": rid,
        "approver_id": "chi-huy-a",
        "approver_role": "chi_huy",
        "recipients": 3,
        "template_version": checkin_template.version,
    }
    with pytest.raises(CheckInError) as again:  # duyệt lần hai: đợt không còn là nháp
        center.checkin.approve(rid, CMD)
    assert again.value.status_code == 409


def test_preview_counts_five_kinds(center, checkin_template):
    """AC-F32-06: năm loại hộ, mỗi hộ đúng một loại; chỉ hộ có liên hệ riêng nhận tin; tin có đủ bản SMS và thời hạn."""
    center.households.load(
        [
            *homes(2, prefix="R"),
            hh("S-1", contact_ref="ref-chung"),
            hh("S-2", contact_ref="ref-chung"),
            hh("N-1"),
            hh("I-1", contact_ref="ref-i1"),
            hh("O-1", thon="Thôn 2", contact_ref="ref-o1"),
            hh("X-1", thon="Thôn 3", contact_ref="ref-x1"),  # ngoài vùng
        ]
    )
    center.create_check_incident("I-1", TRUC_ACTOR)  # hộ đang có sự vụ mở
    other = center.checkin.draft(AreaSpec(kind="thon", thon=["Thôn 2"]), "mua_lu", 60, TRUC_ACTOR).round_id
    center.checkin.approve(other, CMD)  # hộ đang trong một đợt khác chưa đóng
    rid = center.checkin.draft(
        AreaSpec(kind="thon", thon=["Thôn 1", "Thôn 2"]), "bao", 30, TRUC_ACTOR
    ).round_id
    p = center.checkin.preview(rid)
    assert p.in_area == 7
    assert sorted(p.recipients) == ["R-0000", "R-0001"]
    assert sorted(p.shared_contact) == ["S-1", "S-2"]
    assert p.no_contact == ["N-1"]
    assert p.open_incident == ["I-1"]
    assert p.other_round == ["O-1"]
    assert p.deadline_minutes == 30
    assert "bão" in p.body_vi
    assert "30 phút" in p.body_vi
    assert FOOTER in p.body_vi
    assert p.sms.isascii()
    assert "bao" in p.sms
    assert "112" in p.sms
    assert len(p.sms) <= 160


def test_preview_polygon_area(center, checkin_template):
    """Vùng đa giác: hộ có tọa độ trong đa giác; hộ ngoài đa giác hay chỉ có tên thôn không có tọa độ thì không tính."""
    center.households.load(
        [
            hh("A-1", contact_ref="ref-a1"),
            hh("A-2", at=(13.20, 109.50), contact_ref="ref-a2"),
            hh("A-3", at=(12.95, 109.26), contact_ref="ref-a3"),
        ]
    )
    rid = center.checkin.draft(AreaSpec(kind="polygon", polygon=SQUARE), "ngap", 120, TRUC_ACTOR).round_id
    p = center.checkin.preview(rid)
    assert p.in_area == 1
    assert p.recipients == ["A-1"]


@pytest.mark.parametrize("area", [THON1, AreaSpec(kind="polygon", polygon=SQUARE)])
def test_round_never_reaches_another_commune(center, checkin_template, area):
    """ "Thôn 1" có ở nhiều xã, và vùng vẽ có thể lấn qua ranh giới: đợt của xã này chỉ nhắn hộ của xã này (F26 FR-012).
    Hộ xã bên không nhận tin mang tên xã khác, và mã hộ của họ không hiện ở bản xem trước."""
    neighbours = homes(2, prefix="K", commune_code="22240")
    rid = opened(center, [*homes(3), *neighbours], area)
    assert center.checkin.round(rid).commune_code == "22276"
    pv = center.checkin.preview(rid)
    assert pv.in_area == 3
    assert not [hid for hid in pv.recipients if hid.startswith("K")]
    [draft] = entries(center, "CHECKIN:DRAFT")
    assert draft.payload["in_area"] == 3
    _, queued = center.checkin.approve(rid, CMD)
    assert queued == 3


def test_same_hamlet_name_goes_to_the_commune_the_officer_chose(center, checkin_template):
    """ "Thôn 1" có ở hai xã: người soạn nêu xã thì đợt thuộc đúng xã đó, dù xã kia đông hộ hơn."""
    center.households.load([*homes(3), *homes(2, prefix="K", commune_code="22240")])
    rnd = center.checkin.draft(THON1, "mua_lu", 60, TRUC_ACTOR, commune_code="22240")
    assert rnd.commune_code == "22240"
    pv = center.checkin.preview(rnd.round_id)
    assert pv.recipients == ["K-0000", "K-0001"]
    assert pv.other_commune == 0
    with pytest.raises(CheckInError, match="không có hộ nào ở xã đã chọn"):
        center.checkin.draft(THON1, "mua_lu", 60, TRUC_ACTOR, commune_code="99999")


def test_a_drawn_area_says_how_many_homes_of_other_communes_it_leaves_out(center, checkin_template):
    rid = opened(
        center,
        [*homes(3), *homes(2, prefix="K", commune_code="22240")],
        AreaSpec(kind="polygon", polygon=SQUARE),
    )
    pv = center.checkin.preview(rid)
    assert (pv.in_area, pv.other_commune) == (3, 2)


def test_hamlet_list_counts_homes_per_commune(center):
    center.households.load(
        [*homes(3), *homes(1, prefix="T", thon="Thôn 2"), *homes(2, prefix="K", commune_code="22240")]
    )
    rows = [(r.commune_code, r.thon, r.households) for r in center.checkin.areas(TRUC_ACTOR)]
    assert sorted(rows) == [("22240", "Thôn 1", 2), ("22276", "Thôn 1", 3), ("22276", "Thôn 2", 1)]
    assert all(r.commune_name for r in center.checkin.areas(TRUC_ACTOR))


def test_draft_rejects_unknown_kind_and_empty_registry(center):
    """AC-F32-10 vế 2: loại sự kiện ngoài danh sách bị từ chối khi lưu nháp; sổ hộ trống thì không mở được đợt."""
    with pytest.raises(CheckInError, match="Chưa có sổ hộ") as empty:
        center.checkin.draft(THON1, "mua_lu", 60, TRUC_ACTOR)
    assert empty.value.status_code == 409
    center.households.load(homes(2))
    with pytest.raises(CheckInError, match="loại sự kiện") as kind:
        center.checkin.draft(THON1, "dong_dat", 60, TRUC_ACTOR)
    assert kind.value.status_code == 400
    with pytest.raises(CheckInError, match="Thôn 9"):
        center.checkin.draft(AreaSpec(kind="thon", thon=["Thôn 9"]), "mua_lu", 60, TRUC_ACTOR)
    with pytest.raises(CheckInError):
        center.checkin.draft(THON1, "mua_lu", 45, TRUC_ACTOR)
    with pytest.raises(RoleDeniedError):
        center.checkin.draft(THON1, "mua_lu", 60, Actor(ActorKind.HUMAN, "doi-c", Role.DOI_TRUONG))
    assert center.checkin.rounds() == []


# ------------------------------------------------------------------ US2: đúng một tin cho mỗi hộ
@pytest.fixture
def reopen(settings, clock) -> Iterator:
    """Mở bàn trực vận hành thật (CAP Actual) trên cùng thư mục trạng thái; bản mở trước bị tắt ngang."""
    real_settings = settings.model_copy(update=ACTUAL)
    opened_: list[CommandCenter] = []

    def again() -> CommandCenter:
        if opened_:
            kill(opened_[-1])
        opened_.append(CommandCenter(durable(real_settings), use_configured_client=False, clock=clock))
        return opened_[-1]

    yield again
    if opened_:
        kill(opened_[-1])


def test_each_contact_gets_one_message(reopen, checkin_template):
    """AC-F32-02: 200 hộ; tiến trình gửi dừng sau 80 tin rồi chạy lại; mỗi liên hệ nhận đúng một tin, qua luật chặn."""
    real = RealConnector()
    center = reopen()
    center.checkin.register_connector(real)
    go_online(center)
    rid = opened(center, homes(200))
    rnd, queued = center.checkin.approve(rid, CMD)
    assert queued == 200
    assert rnd.simulated is False
    assert center.checkin.pump(limit=80) == 80
    center = reopen()  # tắt ngang rồi chạy lại
    center.checkin.register_connector(real)
    go_online(center)
    assert center.checkin.pump() == 120
    assert center.checkin.pump() == 0
    assert len(real.sent) == 200
    assert len(set(real.sent)) == 200
    items = center.checkin.outbox(rid)
    assert len(items) == 200
    assert {i.status for i in items} == {"da_gui"}
    assert all(FOOTER in i.message.body_vi and "Tin tu dong" in i.message.sms for i in items)
    out = [e for e in entries(center, "OUTBOX") if e.payload.get("round_id") == rid]
    assert len(out) == 200
    assert all({"POL-002", "POL-012"} <= set(e.payload["policy"]) for e in out)
    assert len({e.idempotency_key for e in out}) == 200
    assert len(entries(center, "CHECKIN:SENT")) == 1


def test_shared_contact_skipped(center, checkin_template):
    """AC-F32-07: liên hệ dùng chung không nhận tin; ba hộ ở mục "liên hệ dùng chung" của bản tổng kết; sổ hộ không đổi."""
    shared = [hh(f"S-{i}", contact_ref="ref-to-truong") for i in range(3)]
    rid = sent(center, [*shared, *homes(2)])
    assert "ref-to-truong" not in [i.message.contact_ref for i in center.checkin.outbox(rid)]
    center.checkin.close(rid, CMD)
    summary = center.checkin.summary(rid)
    assert sorted(summary["shared_contact"]) == ["S-0", "S-1", "S-2"]
    touched = {e.payload["household_id"] for e in entries(center, "HOUSEHOLD:STATUS")}
    assert not touched & {"S-0", "S-1", "S-2"}


def test_detail_counts_the_homes_that_were_not_asked(center, checkin_template):
    """AC-F32-20: màn theo dõi biết ngay hộ nào trong vùng không được nhắn và vì sao, không đợi bản tổng kết sau khi
    đóng; số này đứng riêng, không lẫn vào kết quả của các hộ có tin."""
    center.households.load(
        [
            *homes(2),
            hh("N-1"),
            hh("S-1", contact_ref="ref-chung"),
            hh("S-2", contact_ref="ref-chung"),
            hh("I-1", contact_ref="ref-i1"),
        ]
    )
    center.create_check_incident("I-1", TRUC_ACTOR)
    rid = center.checkin.draft(AreaSpec(kind="thon", thon=["Thôn 1"]), "mua_lu", 60, TRUC_ACTOR).round_id
    assert set(center.checkin.detail(rid)["excluded"].values()) == {0}  # chưa duyệt thì chưa chốt danh sách
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    d = center.checkin.detail(rid)
    assert d["excluded"] == {"shared_contact": 2, "no_contact": 1, "open_incident": 1, "other_round": 0}
    assert d["counts"]["da_gui"] == 2


def test_open_incident_and_other_round_skipped(center, checkin_template):
    """AC-F32-08: hộ có sự vụ mở và hộ đang trong đợt khác chưa đóng không nhận tin của đợt mới."""
    center.households.load(
        [*homes(2), hh("I-1", contact_ref="ref-i1"), hh("O-1", thon="Thôn 2", contact_ref="ref-o1")]
    )
    center.create_check_incident("I-1", TRUC_ACTOR)
    first = center.checkin.draft(AreaSpec(kind="thon", thon=["Thôn 2"]), "mua_lu", 60, TRUC_ACTOR).round_id
    center.checkin.approve(first, CMD)
    rid = center.checkin.draft(
        AreaSpec(kind="thon", thon=["Thôn 1", "Thôn 2"]), "mua_lu", 60, TRUC_ACTOR
    ).round_id
    _, queued = center.checkin.approve(rid, CMD)
    center.checkin.pump()
    assert queued == 2
    contacts = {i.message.contact_ref for i in center.checkin.outbox(rid)}
    assert contacts == {"ref-h0000", "ref-h0001"}


def test_replay_never_reaches_real_connector(settings, clock, checkin_template):
    """AC-F32-09: đợt mở khi phát lại, có bộ nối thật được đăng ký: bộ nối thật nhận 0 tin, mọi tin mang nhãn mô phỏng."""
    center, real = real_center(settings, clock)
    go_online(center)
    center.mark_replay("S1-dong-dak-lak-2025-11", running=True)
    rid = opened(center, homes(5))
    rnd, _ = center.checkin.approve(rid, CMD)
    assert center.checkin.pump() == 5
    assert real.sent == []
    assert rnd.simulated is True
    assert all(i.simulated and i.status == "da_gui" for i in center.checkin.outbox(rid))
    assert center.checkin.detail(rid)["simulated_vi"] == "Mô phỏng"


def test_exercise_never_reaches_real_connector(center, checkin_template):
    """Diễn tập (CAP Exercise, mặc định GĐ1): bộ nối thật đã đăng ký vẫn không nhận tin nào."""
    real = RealConnector()
    center.checkin.register_connector(real)
    go_online(center)
    rid = sent(center, homes(3))
    assert real.sent == []
    assert center.checkin.round(rid).simulated is True


def test_unapproved_template_blocks_round(center, monkeypatch):
    """AC-F32-10: mẫu thiếu người duyệt thì cổng trả "hỏi người", không tin nào vào hàng đợi, bàn trực báo rõ lý do."""
    tpl = replace(templates.CHECKIN_TEMPLATES["DIEM_DANH"], approved_by=None, approved_at=None)
    monkeypatch.setitem(templates.CHECKIN_TEMPLATES, "DIEM_DANH", tpl)
    rid = opened(center, homes(3))
    with pytest.raises(CheckInError, match="Mẫu tin chưa được duyệt") as err:
        center.checkin.approve(rid, CMD)
    assert err.value.status_code == 422
    assert center.checkin.outbox(rid) == []
    assert center.checkin.round(rid).state == "nhap"
    assert [e.action for e in center.ledger if e.action.startswith("POLICY:")] == ["POLICY:HOI_NGUOI"]
    assert not entries(center, "CHECKIN:APPROVED")


# ------------------------------------------------------------------ US5: im lặng không phải an toàn
def test_silence_is_not_safety(center, clock, checkin_template):
    """AC-F32-04: 10 hộ, 6 trả lời; hết hạn thì 4 hộ còn lại "chưa rõ", ở hàng rà soát kèm lý do; không hộ nào an toàn vì im."""
    rows = homes(10)
    rid = sent(center, rows)
    sent_at = center.checkin.round(rid).first_delivered_at
    assert sent_at is not None
    for h in rows[:6]:
        clock.advance(minutes=2)
        center.receive("1", Channel.SMS, contact_ref=h.contact_ref)
    clock.advance(minutes=50)
    center.tick()
    rnd = center.checkin.round(rid)
    assert rnd.state == "da_dong"
    assert rnd.close_reason == "het_han"
    silent = [h.household_id for h in rows[6:]]
    assert {center.households.current_state(hid) for hid in silent} == {HouseholdState.CHUA_RO}
    queue = {r.household_id: r for r in center.households.review_queue()}
    hhmm = sent_at.astimezone(VN).strftime("%H:%M")
    for hid in silent:
        assert f"không trả lời điểm danh lúc {hhmm}" in queue[hid].reason_vi
    assert not set(queue) & {h.household_id for h in rows[:6]}  # hộ đã trả lời "Ổn" ra khỏi hàng rà soát
    safe = [
        h for h in rows if center.households.current_state(h.household_id) == HouseholdState.O_LAI_AN_TOAN
    ]
    assert len(safe) == 6
    (closed,) = entries(center, "CHECKIN:CLOSED")
    assert closed.payload["counts"]["chua_tra_loi"] == 4


def test_evacuated_silent_household_unchanged(center, clock, checkin_template):
    """AC-F32-18: hộ "đã sơ tán" từ trước không trả lời: F32 không ghi sự kiện sổ hộ nào; bản tổng kết ghi "không trả lời"."""
    rows = homes(2)
    rid = opened(center, rows)
    center.households.record_status(
        "H-0000", HouseholdState.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "dst", center.now()
    )
    before = len(entries(center, "HOUSEHOLD:STATUS"))
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    clock.advance(minutes=61)
    center.tick()
    assert center.checkin.round(rid).state == "da_dong"
    assert len(entries(center, "HOUSEHOLD:STATUS")) == before
    assert center.households.current_state("H-0000") == HouseholdState.DA_SO_TAN
    assert sorted(center.checkin.summary(rid)["no_reply"]) == ["H-0000", "H-0001"]


def test_offline_deadline_waits_for_delivery(settings, clock, checkin_template):
    """AC-F32-19: OFFLINE và bộ nối thật: tin chờ gửi, đợt "chưa gửi", đồng hồ chưa chạy; có mạng thì tính từ tin đầu tiên."""
    center, real = real_center(settings, clock)
    assert center.mode == OperatingMode.OFFLINE
    rid = opened(center, homes(3))
    center.checkin.approve(rid, CMD)
    center.tick()
    assert real.sent == []
    assert center.checkin.round(rid).state == "da_duyet"
    assert center.checkin.detail(rid)["status_vi"] == "Chưa gửi"
    assert center.checkin.counts(rid)["cho_gui"] == 3
    clock.advance(minutes=90)
    center.tick()
    assert center.checkin.round(rid).state == "da_duyet"
    go_online(center)
    center.tick()
    rnd = center.checkin.round(rid)
    assert rnd.state == "dang_cho"
    assert rnd.first_delivered_at == center.now()
    assert len(real.sent) == 3
    clock.advance(minutes=59)
    center.tick()
    assert center.checkin.round(rid).state == "dang_cho"
    clock.advance(minutes=2)
    center.tick()
    assert center.checkin.round(rid).state == "da_dong"


# ------------------------------------------------------------------ US6: theo dõi, hủy, đóng, tổng kết
def test_cancel_and_close_rules(settings, clock, checkin_template):
    """AC-F32-21: người chỉ huy hủy đợt chưa giao tin thì mọi tin chờ bị hủy, không tin nào ra; cán bộ trực không hủy hay
    đóng được; đợt đã giao tin không hủy được, chỉ đóng."""
    center, real = real_center(settings, clock)
    rid = opened(center, homes(3))
    center.checkin.approve(rid, CMD)
    with pytest.raises(RoleDeniedError):
        center.checkin.cancel(rid, "vẽ nhầm vùng", TRUC_ACTOR)
    with pytest.raises(RoleDeniedError):
        center.checkin.close(rid, TRUC_ACTOR)
    rnd = center.checkin.cancel(rid, "vẽ nhầm vùng", CMD)
    assert rnd.state == "da_huy"
    assert {i.status for i in center.checkin.outbox(rid)} == {"da_huy"}
    go_online(center)
    center.tick()
    assert real.sent == []
    (cancelled,) = entries(center, "CHECKIN:CANCELLED")
    assert cancelled.payload["round_id"] == rid
    assert cancelled.payload["actor_id"] == "chi-huy-a"

    rid2 = center.checkin.draft(THON1, "mua_lu", 60, TRUC_ACTOR).round_id  # hộ của đợt đã hủy nhận đợt mới
    _, queued = center.checkin.approve(rid2, CMD)
    assert queued == 3
    center.tick()
    with pytest.raises(CheckInError) as late:
        center.checkin.cancel(rid2, "đổi ý", CMD)
    assert late.value.status_code == 409
    rnd2 = center.checkin.close(rid2, CMD)
    assert rnd2.state == "da_dong"
    assert rnd2.close_reason == "chi_huy_dong"
    with pytest.raises(CheckInError) as twice:
        center.checkin.close(rid2, CMD)
    assert twice.value.status_code == 409


def test_close_cancels_unsent_messages(settings, clock, checkin_template):
    """AC-F32-21: đóng đợt khi một phần tin chưa giao thì các tin đó thành "đã hủy" và không bao giờ ra, kể cả khi có mạng
    lại; tổng kết đếm đúng số đã giao."""
    center, real = real_center(settings, clock)
    rid = opened(center, homes(4))
    center.checkin.approve(rid, CMD)
    go_online(center)
    assert center.checkin.pump(limit=1) == 1
    assert center.checkin.round(rid).state == "dang_cho"
    center.checkin.close(rid, CMD)
    assert [i.status for i in center.checkin.outbox(rid)].count("da_huy") == 3
    center.tick()
    clock.advance(minutes=5)
    center.tick()
    assert len(real.sent) == 1
    counts = center.checkin.summary(rid)["counts"]
    assert (counts["da_gui"], counts["cho_gui"], counts["da_huy"]) == (1, 0, 3)


@pytest.mark.parametrize("stop", ["dong_dot", "mat_mang"])
def test_messages_stop_in_the_middle_of_a_pass(settings, clock, checkin_template, stop):
    """AC-F32-21, AC-F32-19: người chỉ huy đóng đợt, hay hệ thống về OFFLINE, khi một lượt gửi đang chạy: các tin còn
    lại của lượt đó không ra kênh thật nữa."""
    center, _ = real_center(settings, clock)
    go_online(center)

    class Stopping(RealConnector):
        def send(self, msg: CheckInMessage) -> bool:
            if len(self.sent) == 1:  # tin thứ hai đang ở bộ nối thì người chỉ huy bấm
                if stop == "dong_dot":
                    center.checkin.close(rid, CMD)
                else:
                    req = ModeChangeRequest(
                        from_mode=center.mode, to_mode=OperatingMode.OFFLINE, reason="Mất mạng"
                    )
                    center.modes.change(req, CMD)
            return super().send(msg)

    real = Stopping()
    center.checkin.register_connector(real)
    rid = opened(center, homes(5))
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    assert len(real.sent) == 2
    left = "da_huy" if stop == "dong_dot" else "cho_gui"
    assert sorted(i.status for i in center.checkin.outbox(rid)) == sorted([left] * 3 + ["da_gui"] * 2)
    if stop == "mat_mang":
        go_online(center)
        assert center.checkin.pump() == 3
        assert len(set(real.sent)) == len(real.sent) == 5


def test_round_cut_off_before_any_delivery_can_still_be_cancelled(settings, clock, checkin_template):
    """Mất mạng ngay ở tin đầu: chưa tin nào giao, nên người chỉ huy vẫn hủy được đợt (AC-F32-21)."""
    center, _ = real_center(settings, clock)
    go_online(center)

    class Dropping(RealConnector):
        def send(self, msg: CheckInMessage) -> bool:
            req = ModeChangeRequest(from_mode=center.mode, to_mode=OperatingMode.OFFLINE, reason="Mất mạng")
            center.modes.change(req, CMD)
            return False

    center.checkin.register_connector(Dropping())
    rid = opened(center, homes(3))
    center.checkin.approve(rid, CMD)
    assert center.checkin.pump() == 0
    assert center.checkin.cancel(rid, "mất mạng", CMD).state == "da_huy"


def test_refused_message_of_a_closed_round_is_not_queued_again(settings, clock, checkin_template):
    """Kênh từ chối một tin đúng lúc đợt vừa đóng: tin đó ở "đã hủy", không quay lại hàng chờ của một đợt đã đóng."""
    center, _ = real_center(settings, clock)
    go_online(center)

    class Refusing(RealConnector):
        def send(self, msg: CheckInMessage) -> bool:
            if self.sent:
                center.checkin.close(rid, CMD)
                return False
            return super().send(msg)

    center.checkin.register_connector(Refusing())
    rid = opened(center, homes(2))
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    assert sorted(i.status for i in center.checkin.outbox(rid)) == ["da_gui", "da_huy"]
    assert center.checkin.counts(rid)["cho_gui"] == 0


def test_hamlets_of_two_communes_need_two_rounds(center, checkin_template):
    """Một đợt chỉ nhắn hộ của một xã. Chọn cả thôn của xã bên thì báo ngay lúc soạn: im lặng bỏ qua thôn đó là không ai
    hỏi thăm các hộ ấy mà người trực tưởng đã hỏi."""
    center.households.load([*homes(3), *homes(2, thon="Thôn 9", prefix="K", commune_code="22285")])
    both = AreaSpec(kind="thon", thon=["Thôn 1", "Thôn 9"])
    with pytest.raises(CheckInError) as refused:
        center.checkin.draft(both, "mua_lu", 60, TRUC_ACTOR)
    assert (refused.value.code, refused.value.status_code) == ("CHECKIN:VUNG", 400)
    assert "Thôn 9" in str(refused.value)
    assert "Thôn 1" not in str(refused.value)
    assert center.checkin.rounds() == []


def test_summary_after_close(center, clock, checkin_template):
    """AC-F32-22 và AC-F32-20 (phần máy chủ): số theo kết quả, hộ "Cần giúp" kèm sự vụ, hộ không trả lời, mã băm của bản
    ghi duyệt và đóng; tổng các số khớp số hộ nhận tin; không khóa liên lạc, tên hay số điện thoại; có sự kiện SSE."""
    rows = homes(5)
    rid = sent(center, rows)
    with pytest.raises(CheckInError) as early:
        center.checkin.summary(rid)
    assert early.value.status_code == 409
    seq = center.store.events_since(0)[-1].seq
    center.receive("1", Channel.SMS, contact_ref=rows[0].contact_ref)
    events = [e for e in center.store.events_since(seq) if e.kind == "checkin"]
    assert events
    assert events[-1].data["counts"]["on"] == 1
    center.receive("3", Channel.SMS, contact_ref=rows[1].contact_ref)
    helped = center.receive("2", Channel.SMS, contact_ref=rows[2].contact_ref)
    counts = center.checkin.counts(rid)
    answered = ("on", "can_giup", "da_so_tan", "tra_loi_khac", "chua_tra_loi")
    assert sum(counts[k] for k in answered) == counts["da_gui"]
    assert counts["da_gui"] + counts["chua_gui_duoc"] + counts["cho_gui"] == 5
    center.checkin.close(rid, CMD)
    s = center.checkin.summary(rid)
    assert s["counts"]["on"] == 1
    assert s["counts"]["da_so_tan"] == 1
    assert s["counts"]["can_giup"] == 1
    assert s["counts"]["chua_tra_loi"] == 2
    assert s["can_giup"] == [{"household_id": "H-0002", "incident_id": helped["incident_id"]}]
    assert sorted(s["no_reply"]) == ["H-0003", "H-0004"]
    (approved,) = entries(center, "CHECKIN:APPROVED")
    (closed,) = entries(center, "CHECKIN:CLOSED")
    assert s["approval_hash"] == approved.hash
    assert s["close_hash"] == closed.hash
    text = json.dumps(s, ensure_ascii=False)
    assert "ref-" not in text
    assert not PHONE_SHAPE.search(text)  # dáng số điện thoại đứng riêng, không khớp nhầm giữa mã băm hex

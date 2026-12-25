"""Xóa dữ liệu theo hạn lưu (``service/retention.py``, ``docs/minh-bach/chinh-sach-luu-giu.md``): xóa đúng thứ tới hạn,
không chạm sự vụ đang mở, dừng giữa chừng thì lần sau xóa nốt, và chuỗi nhật ký vẫn kiểm được.

Mọi quy tắc chạy trên cả kho bộ nhớ lẫn kho SQLite. Tin và số điện thoại là dữ liệu tổng hợp.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import (
    Channel,
    DataRequestKind,
    DataRequestOutcome,
    IncidentState,
    ResultSource,
    SenderKind,
)
from cuunan.domain.households import Household
from cuunan.domain.models import PURGED_TEXT, DuplicateCandidate, state_unlocked
from cuunan.extraction.asr import AsrCache, Recogniser
from cuunan.extraction.image_models import ImageObservation, TriState, WaterLevel
from cuunan.intake.models import IntakeReceipt
from cuunan.ledger import DecisionLedger
from cuunan.ledger.ledger import verify_lines
from cuunan.ops.retention import holdings_on_disk
from cuunan.service import CommandCenter, PlanDecision, ReviewDecision
from cuunan.service.center import TeamActionError
from cuunan.service.images import ImageUpload
from cuunan.service.retention import ACTION, PURGED_REASON_VI, PURGED_SCENE_VI, a_year_before, plan_of
from cuunan.store.audio import AUDIO_KEEP, AudioPurgedError
from tests.asr_tools import FakeAsrEngine, drain, said, tone
from tests.durable_tools import durable, kill
from tests.test_api_audio import OGG
from tests.test_center_flow import MSG_A, MSG_B, MSG_OTHER_P1, RESHARE
from tests.test_data_requests import COMPLAINT, admin
from tests.test_image_intake import jpeg_b64

__all__ = ["admin"]

S = IncidentState
NONE_DUE = dict.fromkeys(
    ("messages", "incidents", "images", "audio", "contacts", "data_requests", "ledger_archives"), 0
)
PHONE, OTHER_PHONE = "0900000611", "0900000612"
WORDS = "cây khế già cạnh giếng cạn"  # cụm riêng của tin, để tìm lại trong mọi tệp của thư mục trạng thái
REPORT = f"Cứu với nước lên tới mái, nhà ở thôn Mỹ Xuân xã Hòa Thịnh, {WORDS}, có bà cụ nằm liệt"


@pytest.fixture(params=["memory", "sqlite"])
def desk(request, settings, clock):
    """``desk()`` mở bàn trực; gọi lại thì bản trước bị tắt ngang (chỉ có nghĩa với kho bền)."""
    opened: list[CommandCenter] = []

    def open_again() -> CommandCenter:
        if opened:
            assert request.param == "sqlite", "kho bộ nhớ không qua được lần khởi động"
            kill(opened.pop())
        chosen = durable(settings) if request.param == "sqlite" else settings
        opened.append(CommandCenter(chosen, use_configured_client=False, clock=clock))
        return opened[-1]

    open_again.durable = request.param == "sqlite"
    yield open_again
    for center in opened:
        kill(center) if request.param == "sqlite" else center.close()


only_durable = pytest.mark.parametrize("desk", ["sqlite"], indirect=True)


def report(center: CommandCenter, text: str = REPORT, phone: str = PHONE, **kw) -> str:
    """Một tin qua cổng tiếp nhận, đã thành sự vụ; trả mã tin."""
    receipt = center.accept(text, Channel.ZALO, phone=phone, sender_kind=SenderKind.NAN_NHAN, **kw)
    assert isinstance(receipt, IntakeReceipt)
    while center.run_once() is not None:
        pass
    return receipt.msg_id


def incident_of(center: CommandCenter, msg_id: str):
    return center.store.incidents[center.store.msg_to_incident[msg_id]]


def close(center: CommandCenter, msg_id: str, state: IncidentState = S.RESOLVED) -> None:
    """Đóng sự vụ của tin ngay lúc này, không qua cả chuỗi điều đội."""
    with center.store.lock:
        inc = incident_of(center, msg_id)
        with state_unlocked():
            inc.state = state
        inc.last_update_at = center.now()


def voice(center: CommandCenter, data: bytes = OGG) -> str:
    return center.audio.put(data, "audio/ogg", center.now() + AUDIO_KEEP)


def picture(seed: int = 1) -> ImageUpload:
    return ImageUpload("image/jpeg", jpeg_b64(seed))


def purges(center: CommandCenter) -> list:
    return [e for e in center.ledger if e.action == ACTION]


def files_with(root: Path, needle: str) -> list[str]:
    return [p.name for p in root.rglob("*") if p.is_file() and needle.encode() in p.read_bytes()]


# ------------------------------------------------------------------ 30 ngày sau khi đóng
def test_the_note_of_a_late_team_report_goes_with_the_case(desk, clock, admin, commander, team_lead):
    """Đội đã bị rút lệnh bấm muộn kèm lời ghi (F29): lần bấm còn, lời ghi đi theo hạn của sự vụ, kể cả khi mọi chữ khác
    của sự vụ đã xóa trước đó."""
    center = desk()
    msg_id = report(center)
    iid = incident_of(center, msg_id).incident_id
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    team = center.incident(iid).assigned_team_id
    center.recall.recall(iid, "đội không trả lời bộ đàm", commander)
    close(center, msg_id)
    clock.advance(days=30)
    center.retention.apply(admin)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE

    with pytest.raises(TeamActionError, match="không còn của đội"):
        center.team_update(team, iid, "da_an_toan", team_lead, "nhà ông Bảy cuối xóm Đình")
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE | {"incidents": 1}
    if desk.durable:
        kill(center)
        with holdings_on_disk(center.settings, clock) as held:
            assert plan_of(held).counts.as_dict() == NONE_DUE | {"incidents": 1}
        center = desk()
    center.retention.apply(admin)
    [late] = center.incident_detail(iid)["late_reports"]
    assert (late["status"], late["note"]) == ("da_an_toan", "")
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE


def test_everything_personal_goes_thirty_days_after_closing(desk, clock, admin):
    center = desk()
    msg_id = report(
        center, audio_refs=[ref := voice(center)], images=[picture()], address="xóm Đình, sau trường"
    )
    contact = center.store.messages[msg_id].contact_ref
    (attachment,) = center.images.attachments.values()
    photo = center.images.media.path_of(attachment.stored_ref)
    clock.advance(days=200)  # mở lâu bao nhiêu cũng chưa tới hạn: hạn tính từ lúc đóng
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE
    close(center, msg_id)
    clock.advance(days=29, hours=23)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE

    clock.advance(hours=1)
    plan = center.retention.plan(admin)
    assert plan.counts.as_dict() == NONE_DUE | {
        "messages": 1,
        "incidents": 1,
        "images": 1,
        "audio": 1,
        "contacts": 1,
    }
    assert purges(center) == []  # chạy thử không xóa và không ghi gì
    assert WORDS in center.store.messages[msg_id].text
    assert (photo.exists(), center.vault.reveal(contact)) == (True, PHONE)

    done, left = center.retention.apply(admin)
    assert (done.counts, left) == (plan.counts, 0)
    msg, inc = center.store.messages[msg_id], incident_of(center, msg_id)
    assert (msg.text, msg.address_hint, msg.contact_ref) == (PURGED_TEXT, None, contact)
    assert inc.location.raw_text == ""
    assert inc.location.hamlet_vi is None
    assert [r.location.raw_text for r in inc.requests] == [""]
    assert inc.location.commune_name == "Xã Hòa Thịnh"  # sự vụ có hạn riêng, 12 tháng
    assert center.vault.reveal(contact) is None
    assert not photo.exists()
    with pytest.raises(AudioPurgedError):
        center.audio.get(ref)
    seen = str(center.store.events_since(0))
    assert "xóm Đình" not in seen  # tên thôn trên thẻ sự vụ cũng rời khỏi luồng sự kiện
    assert WORDS not in seen
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE


def test_every_copy_of_the_words_goes(desk, clock, admin, operator, commander):
    """Chữ của tin còn được chép ở thẻ nhiệm vụ, cờ có thể trùng, lý do gộp, câu tả ảnh và khóa chống gửi lặp."""
    center = desk()
    first = report(center, MSG_A, images=[picture()], idempotency_key="zalo:nguoi-dung-611")
    clock.advance(minutes=20)
    second = report(center, MSG_B, OTHER_PHONE)
    inc = incident_of(center, first)
    assert incident_of(center, second) is inc
    assert center._merge_reasons[second]
    plan = center.propose_dispatch(operator)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[inc.incident_id]), commander)
    (attachment,) = center.images.attachments.values()
    with center.store.lock:
        ((card_id, card),) = center.store.cards.items()
        center.store.cards[card_id] = card.model_copy(update={"raw_place_text": WORDS})
        inc.possible_duplicates = [
            DuplicateCandidate(
                incident_id="inc-khac",
                score=0.5,
                reasons=[f"cùng nhắc {WORDS}"],
                kind="VUNG_BIEN",
                msg_id=first,
                flagged_at=center.now(),
            )
        ]
        center.images.observations[attachment.image_id] = ImageObservation(
            image_id=attachment.image_id,
            evidence_id="ev-1",
            water_level=WaterLevel.KHONG_RO,
            on_roof=TriState.KHONG_RO,
            boat_visible=TriState.KHONG_RO,
            structural_damage=TriState.KHONG_RO,
            scene_vi=f"Nước ngập quanh {WORDS}",
            confidence=0.5,
            source=ResultSource.LIVE,
            model_version="gia-lap",
            prompt_version="vision-1",
            described_at=center.now(),
        )
    close(center, first)
    clock.advance(days=30)
    if desk.durable:
        center = desk()
        inc = incident_of(center, first)
    center.retention.apply(admin)
    assert center.store.cards[card_id].raw_place_text is None
    assert center.store.cards[card_id].place_note_vi is None
    assert [d.reasons for d in inc.possible_duplicates] == [[PURGED_REASON_VI]]
    assert center.images.observations[attachment.image_id].scene_vi == PURGED_SCENE_VI
    assert second not in center._merge_reasons
    assert center.store.idempotency == {}
    if desk.durable:
        assert files_with(center.settings.state_dir, WORDS) == []


def test_nothing_of_an_open_incident_is_touched(desk, clock, admin):
    """Cùng số, cùng ảnh, cùng bản ghi âm với một sự vụ đã đóng: thứ dùng chung thì giữ."""
    center = desk()
    shared = {"audio_refs": [voice(center)], "images": [picture()]}
    old = report(center, **shared)
    clock.advance(days=1)
    new = report(center, MSG_OTHER_P1, **shared)
    assert incident_of(center, new) is not incident_of(center, old)
    close(center, old)
    clock.advance(days=31)
    before = (center.store.messages[new], incident_of(center, new).model_dump_json())

    done, _ = center.retention.apply(admin)
    assert done.counts.as_dict() == NONE_DUE | {"messages": 1, "incidents": 1}
    assert center.store.messages[old].text == PURGED_TEXT
    assert (center.store.messages[new], incident_of(center, new).model_dump_json()) == before
    assert center.vault.reveal(center.store.messages[new].contact_ref) == PHONE
    assert center.audio.get(shared["audio_refs"][0]) == OGG
    (first, _second) = center.images.attachments.values()
    assert center.images.media.path_of(first.stored_ref).exists()


def test_a_reopened_incident_counts_from_its_last_closing(desk, clock, admin, operator):
    center = desk()
    first = report(center, RESHARE)
    inc = incident_of(center, first)
    center.review(inc.incident_id, ReviewDecision(action="bac_bo", reason="tin cũ, đã xác minh"), operator)
    assert inc.state == S.REJECTED
    report(center, RESHARE, OTHER_PHONE)  # tin mới mâu thuẫn với quyết định bác bỏ: sự vụ mở lại
    assert inc.state not in (S.REJECTED, S.RESOLVED)
    clock.advance(days=40)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE

    close(center, first, S.REJECTED)
    clock.advance(days=29)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE
    clock.advance(days=1)
    assert center.retention.plan(admin).counts.messages == 2


def test_a_manual_merge_keeps_the_text_while_the_kept_incident_is_open(desk, clock, admin, operator):
    """Sự vụ bị gộp đóng ngay lúc gộp, nhưng tin của nó thuộc sự vụ giữ lại, đang mở."""
    center = desk()
    kept, absorbed = report(center), report(center, MSG_OTHER_P1, OTHER_PHONE)
    old = incident_of(center, absorbed)
    center.merge_incidents(
        incident_of(center, kept).incident_id, old.incident_id, "gọi lại: cùng một nhà", operator
    )
    assert old.state == S.REJECTED
    clock.advance(days=60)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE

    close(center, kept)
    clock.advance(days=30)
    done, _ = center.retention.apply(admin)
    assert done.counts.as_dict() == NONE_DUE | {"messages": 2, "incidents": 2, "contacts": 2}
    assert old.location.raw_text == ""


def test_a_message_without_an_incident_is_kept_and_reported(desk, clock, admin):
    center = desk()
    receipt = center.accept(REPORT, Channel.ZALO, phone=PHONE, audio_refs=[voice(center)])
    assert isinstance(receipt, IntakeReceipt)
    clock.advance(days=400)
    plan = center.retention.plan(admin)
    assert plan.counts.as_dict() == NONE_DUE
    assert plan.notes.messages_without_incident == 1


def test_photos_left_by_an_earlier_session_are_reported(desk, clock, admin, commander):
    """Làm mới dữ liệu xóa tin nhưng để lại tệp ảnh. Kho ảnh có thể dùng chung nên không tự xóa, nhưng phải nói ra."""
    center = desk()
    report(center, images=[picture()])
    assert center.retention.plan(admin).notes.unlinked_images == 0
    center.reset_demo(commander)
    report(center, images=[picture(2)])
    clock.advance(days=400)
    done, _ = center.retention.apply(admin)
    assert (done.counts.images, done.notes.unlinked_images) == (0, 1)
    assert len(list(center.images.media.root.iterdir())) == 2


def test_a_new_call_not_yet_processed_keeps_the_number_of_the_same_caller(desk, clock, admin):
    """Người cũ gọi lại, tin mới chưa thành sự vụ: số để gọi lại phải còn dù sự vụ cũ đã tới hạn."""
    center = desk()
    old = report(center)
    close(center, old)
    clock.advance(days=30)
    receipt = center.accept(MSG_OTHER_P1, Channel.ZALO, phone=PHONE)
    assert isinstance(receipt, IntakeReceipt)
    clock.advance(hours=3)
    done, _ = center.retention.apply(admin)
    assert done.counts.as_dict() == NONE_DUE | {"messages": 1, "incidents": 1}
    assert center.vault.reveal(center.store.messages[receipt.msg_id].contact_ref) == PHONE


def test_a_photo_sent_again_right_now_is_kept(desk, clock, admin):
    """Tệp ảnh được ghi trước khi tin mang nó vào kho. Lần xóa chạy đúng lúc đó không được lấy mất ảnh của tin mới."""
    center = desk()
    old = report(center, images=[picture()])
    close(center, old)
    clock.advance(days=30)
    (same,) = center.images.store_uploads([picture()], msg_id="msg-dang-vao", received_at=center.now())
    center.retention.apply(admin)
    assert center.store.messages[old].text == PURGED_TEXT
    assert center.images.media.path_of(same.stored_ref).exists()


def test_a_number_in_the_household_book_is_kept(desk, clock, admin):
    center = desk()
    msg_id = report(center)
    contact = center.store.messages[msg_id].contact_ref
    center.households.load(
        [
            Household(
                household_id="H1",
                commune_code="22276",
                thon="Mỹ Xuân",
                location_resolution="thon",
                members=2,
                contact_ref=contact,
            )
        ]
    )
    close(center, msg_id)
    clock.advance(days=30)
    assert center.retention.apply(admin)[0].counts.contacts == 0
    assert center.vault.reveal(contact) == PHONE


def test_a_second_number_in_the_text_goes_with_its_message(desk, clock, admin):
    """Số ghi thêm trong chữ của tin theo hạn của chính tin đó, dù tin khác còn sống; số mà tin sống cũng ghi thì giữ."""
    center = desk()
    old = report(center, f"{REPORT}, gọi thêm số 0900000613 hoặc 0900000614 của hàng xóm")
    clock.advance(days=1)
    alive = report(center, f"{MSG_OTHER_P1}, gọi thêm 0900000614", OTHER_PHONE)
    close(center, old)
    clock.advance(days=30)
    if desk.durable:
        center = desk()
    done, _ = center.retention.apply(admin)
    assert (done.counts.contacts, done.notes.unlinked_contacts) == (2, 0)
    assert sorted(center.vault._data.values()) == [OTHER_PHONE, "0900000614"]
    close(center, alive)
    clock.advance(days=30)
    assert center.retention.apply(admin)[0].counts.contacts == 2
    assert len(center.vault) == 0


def test_a_number_typed_in_a_staff_note_goes_when_no_message_is_alive(desk, clock, admin, commander):
    """Số do cán bộ gõ vào ghi chú không gắn với tin nào: giữ khi còn tin sống và báo số lượng, rồi xóa."""
    center = desk()
    center.accept(COMPLAINT, Channel.ZALO, phone=PHONE)
    (request,) = center.store.data_requests.values()
    center.respond_data_request(request.request_id, DataRequestKind.CUNG_CAP, commander)
    note = "đã gọi lại qua số 0900000613"
    center.close_data_request(request.request_id, DataRequestOutcome.DA_THUC_HIEN, note, commander)
    alive = report(center, MSG_OTHER_P1, OTHER_PHONE)
    clock.advance(days=365)
    done, _ = center.retention.apply(admin)
    assert (done.counts.contacts, done.notes.unlinked_contacts) == (2, 1)
    close(center, alive)
    clock.advance(days=30)
    done, _ = center.retention.apply(admin)
    assert (done.counts.contacts, done.notes.unlinked_contacts) == (2, 0)
    assert len(center.vault) == 0


def test_the_number_a_chat_account_typed_goes_while_others_are_alive(desk, clock, admin):
    """Người nhắn qua Zalo hay Telegram ghi số gọi lại trong tin: số đó là số của họ, không phải số không rõ của ai."""
    center = desk()
    ref = center.vault.store_account("telegram", "123456")
    receipt = center.accept(f"{REPORT}. SĐT {PHONE}", Channel.TELEGRAM, contact_ref=ref)
    assert isinstance(receipt, IntakeReceipt)
    while center.run_once() is not None:
        pass
    clock.advance(days=1)
    report(center, MSG_OTHER_P1, OTHER_PHONE)
    close(center, receipt.msg_id)
    clock.advance(days=30)
    center.retention.apply(admin)
    assert list(center.vault._data.values()) == [OTHER_PHONE]


def test_a_chat_account_goes_with_the_number_it_typed(desk, clock, admin):
    center = desk()
    ref = center.vault.store_account("telegram", "123456")
    receipt = center.accept(f"{REPORT}. SĐT {PHONE}", Channel.TELEGRAM, contact_ref=ref)
    assert isinstance(receipt, IntakeReceipt)
    while center.run_once() is not None:
        pass
    assert (center.vault.reveal_account(ref), center.vault.reveal(ref)) == ("123456", PHONE)
    close(center, receipt.msg_id)
    clock.advance(days=30)
    # Người đó vừa nhắn lại: bộ nối đã cất khóa tài khoản, tin chưa kịp vào kho
    center.vault.store_account("telegram", "123456")
    center.retention.apply(admin)
    assert center.vault.reveal_account(ref) == "123456"
    clock.advance(hours=2)
    center.retention.apply(admin)
    assert len(center.vault) == 0


# ------------------------------------------------------------------ phản ánh: 12 tháng
def test_a_data_request_goes_a_year_after_it_is_closed(desk, clock, admin, commander):
    center = desk()
    center.accept(COMPLAINT, Channel.ZALO, phone=PHONE)
    (request,) = center.store.data_requests.values()
    center.respond_data_request(request.request_id, DataRequestKind.CUNG_CAP, commander)
    center.close_data_request(request.request_id, DataRequestOutcome.DA_THUC_HIEN, None, commander)
    contact = center.store.data_requests[request.request_id].contact_ref
    clock.advance(days=364)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE  # số để gọi lại cũng còn
    assert center.vault.reveal(contact) == PHONE
    clock.advance(days=1)
    done, _ = center.retention.apply(admin)
    # hai số: số ở ô liên lạc, và số khác người đó ghi trong chữ phản ánh
    assert done.counts.as_dict() == NONE_DUE | {"contacts": 2, "data_requests": 1}
    assert center.store.data_requests == {}
    assert center.vault.reveal(contact) is None


def test_an_open_data_request_is_never_due(desk, clock, admin):
    center = desk()
    center.accept(COMPLAINT, Channel.ZALO, phone=PHONE)
    clock.advance(days=800)
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE


def test_a_year_before_a_leap_day():
    assert a_year_before(datetime(2028, 2, 29, 8, tzinfo=UTC)) == datetime(2027, 2, 28, 8, tzinfo=UTC)
    assert a_year_before(datetime(2026, 11, 19, tzinfo=UTC)) == datetime(2025, 11, 19, tzinfo=UTC)


# ------------------------------------------------------------------ nhật ký
def test_one_ledger_entry_with_counts_only_and_a_chain_that_verifies(desk, clock, admin):
    center = desk()
    close(center, msg_id := report(center))
    clock.advance(days=30)
    center.retention.apply(admin)
    (entry,) = purges(center)
    assert (entry.actor_kind.value, entry.actor_id, entry.incident_id) == ("human", "quan-tri-d", None)
    assert entry.payload == NONE_DUE | {
        "role": "quan_tri",
        "messages": 1,
        "incidents": 1,
        "contacts": 1,
        "live_ledger_entries": 0,
    }
    assert center.ledger.verify()
    center.retention.apply(admin)  # lần chạy không có gì tới hạn cũng để lại đúng một bản ghi
    assert [sum(e.payload[k] for k in NONE_DUE) for e in purges(center)] == [3, 0]
    assert center.store.messages[msg_id].text == PURGED_TEXT


def test_the_live_chain_is_reported_and_never_cut(desk, clock, admin):
    center = desk()
    report(center)
    entries = len(center.ledger)
    clock.advance(days=366)
    plan, _ = center.retention.apply(admin)
    assert plan.notes.live_ledger_entries == entries
    assert len(center.ledger) == entries + 1
    assert center.ledger.verify()


def test_an_archived_chain_goes_as_a_whole_after_a_year(desk, clock, admin):
    """Chuỗi cất hơn một năm trước thì xóa cả tệp; chuỗi cất sau đó còn nguyên và chuỗi đang dùng vẫn kiểm được."""
    center = desk()
    root = center.settings.state_dir / "ledger-archive"
    old = root / f"ledger-{(clock() - timedelta(days=1)).astimezone(UTC):%Y%m%dT%H%M%SZ}-cu.jsonl"
    other = DecisionLedger()
    other.append(
        actor_kind=admin.kind, actor_id="kiem-thu", action="DEMO_RESET", at=clock() - timedelta(days=1)
    )
    root.mkdir(parents=True)
    old.write_text("".join(e.model_dump_json() + "\n" for e in other), encoding="utf-8")
    old.with_suffix(".sqlite3").write_bytes(b"kho da niem")
    young = root / f"ledger-{(clock() + timedelta(days=9)).astimezone(UTC):%Y%m%dT%H%M%SZ}-moi.jsonl"
    young.write_bytes(old.read_bytes())  # giờ kịch bản trong bản ghi thì cũ, nhưng mới cất gần đây
    broken = root / "ledger-20240101T000000Z-hong.jsonl"
    broken.write_text("không phải bản ghi\n", encoding="utf-8")
    assert center.retention.plan(admin).counts.ledger_archives == 0

    clock.advance(days=366)
    plan, left = center.retention.apply(admin)
    assert (plan.counts.ledger_archives, plan.notes.unreadable_archives, left) == (1, 1, 0)
    assert sorted(p.name for p in root.iterdir()) == sorted([young.name, broken.name])
    assert verify_lines(young.read_text(encoding="utf-8").splitlines()) is not None
    assert center.ledger.verify()


# ------------------------------------------------------------------ quyền
def test_only_the_administrator_can_plan_or_purge(desk, clock, commander, operator, team_lead):
    center = desk()
    close(center, msg_id := report(center))
    clock.advance(days=30)
    for who in (commander, operator, team_lead):
        for step in (center.retention.plan, center.retention.apply):
            with pytest.raises(RoleDeniedError, match="Cần vai Quản trị"):
                step(who)
    assert WORDS in center.store.messages[msg_id].text
    assert purges(center) == []


# ------------------------------------------------------------------ dừng giữa chừng và khởi động lại
class Cut(BaseException):
    """Tiến trình chết: không khối ``except Exception`` nào bắt được."""


@only_durable
@pytest.mark.parametrize("where", ["_purge_files", "_purge_store", "_purge_incident"])
def test_a_second_run_finishes_what_a_cut_run_left(desk, clock, admin, monkeypatch, where):
    center = desk()
    msg_id = report(center, audio_refs=[ref := voice(center)], images=[picture()])
    contact = center.store.messages[msg_id].contact_ref
    close(center, msg_id)
    clock.advance(days=30)
    due = center.retention.plan(admin).counts

    def cut(*_):
        raise Cut

    monkeypatch.setattr(center.retention, where, cut)
    lock = center.store.lock
    monkeypatch.setattr(center.store, "commit", lambda: None)
    lock._commit = lambda: None  # type: ignore[attr-defined]  # tiến trình chết trước lần ghi kho
    with pytest.raises(Cut):
        center.retention.apply(admin)

    center = desk()
    assert WORDS in center.store.messages[msg_id].text  # kho còn nguyên trạng thái trước thao tác
    left = center.retention.plan(admin).counts
    assert (left.messages, left.incidents) == (due.messages, due.incidents)
    center.retention.apply(admin)
    assert center.store.messages[msg_id].text == PURGED_TEXT
    assert center.vault.reveal(contact) is None
    assert center.audio.is_purged(ref)
    assert not list(center.images.media.root.glob("*.jpg"))
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE
    assert len(purges(center)) == 2  # mỗi lần chạy một bản ghi, kể cả lần bị cắt
    assert center.ledger.verify()


def test_a_file_held_by_another_program_is_left_for_the_next_run(desk, clock, admin, monkeypatch):
    center = desk()
    close(center, report(center, audio_refs=[ref := voice(center)]))
    clock.advance(days=30)

    def held(_ref):
        raise PermissionError("tệp đang mở")

    with monkeypatch.context() as m:
        m.setattr(center.audio, "purge", held)
        _, left = center.retention.apply(admin)
    assert left == 1
    assert center.audio.get(ref) == OGG
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE | {"audio": 1}
    assert center.retention.apply(admin)[1] == 0
    assert center.audio.is_purged(ref)


@only_durable
def test_the_purge_survives_a_restart_and_leaves_no_trace_on_disk(desk, clock, admin):
    center = desk()
    msg_id = report(center, address=WORDS)
    clock.advance(days=1)
    alive = report(center, MSG_OTHER_P1, OTHER_PHONE)
    close(center, msg_id)
    clock.advance(days=30)
    root = center.settings.state_dir
    center = desk()
    assert files_with(root, WORDS), "tin phải nằm trên đĩa trước khi xóa, nếu không phép dò này vô nghĩa"
    assert files_with(root, PHONE)
    center.retention.apply(admin)
    assert files_with(root, WORDS) == []  # ngay khi bàn trực còn chạy: cả tệp chính lẫn tệp WAL
    assert files_with(root, PHONE) == []
    center = desk()
    assert center.store.messages[msg_id].text == PURGED_TEXT
    assert center.store.messages[alive].text != PURGED_TEXT
    assert center.retention.plan(admin).counts.as_dict() == NONE_DUE
    assert center.ledger.verify()
    kill(center)
    assert files_with(root, WORDS) == []
    assert files_with(root, PHONE) == []
    assert files_with(root, OTHER_PHONE)


def test_a_purged_message_teaches_the_duplicate_finder_nothing(desk, clock, admin):
    """Câu thay thế không phải lời của người gửi: hai sự vụ đã xóa nội dung không được coi là giống nhau."""
    center = desk()
    first = report(center, MSG_A)
    close(center, first)
    clock.advance(days=30)
    center.retention.apply(admin)
    if desk.durable:
        center = desk()
    assert not center.dedup._profiles.get(incident_of(center, first).incident_id)


# ---------------------------------------------------------------- lời nói trong tin thoại (F20)
SPOKEN = (
    "số tui không chín không không không không không sáu một một, "
    "số vợ không chín không không không không không sáu một hai",
    f"nhà ở thôn Mỹ Xuân xã Hòa Thịnh, {WORDS}, ba, à không, bốn người, nước lên tới cổ rồi",
)


def heard_voice(center: CommandCenter) -> str:
    """Một tin thoại đã phiên âm: có số đọc bằng lời và một trường nghe không chắc."""
    audio, path = tone(1), center.settings.state_dir / "asr_cache.json"
    on_disk = path if center.settings.state_dir.joinpath("store.sqlite").exists() else None
    center.asr = Recogniser(FakeAsrEngine({audio: said(*SPOKEN)}), AsrCache(on_disk))
    ref = center.audio.put(audio, "audio/wav", center.now() + AUDIO_KEEP)
    receipt = center.accept("[Tin thoại]", Channel.TELEGRAM, contact_ref="pii://account/x", audio_refs=[ref])
    drain(center)
    assert isinstance(receipt, IntakeReceipt)
    msg_id = receipt.msg_id
    assert WORDS in center.store.transcripts[msg_id].text
    assert center.store.reread_flags[msg_id]
    assert len([r for r in center.vault.refs() if "account" not in r]) == 2
    assert center.asr.status()["cache_entries"] == 1
    return msg_id


def test_a_voice_message_leaves_no_words_and_no_spoken_number(desk, clock, admin):
    center = desk()
    msg_id = heard_voice(center)
    report(center, "nhà ở xã Sơn Thành, nước vô sân, 2 người", phone="0900000613")  # sự vụ khác còn mở
    close(center, msg_id)
    clock.advance(days=30, hours=1)
    _, left = center.retention.apply(admin)
    assert left == 0
    assert center.store.messages[msg_id].text == PURGED_TEXT
    assert msg_id not in center.store.transcripts
    assert msg_id not in center.store.reread_flags
    assert center.asr.status()["cache_entries"] == 0
    assert len(center.vault.refs()) == 1, "chỉ còn số của sự vụ đang mở"
    if desk.durable:
        root = center.settings.state_dir
        kill(center)
        for trace in (WORDS, "không không sáu một", PHONE, OTHER_PHONE):
            assert files_with(root, trace) == [], trace


@only_durable
def test_a_transcript_cache_that_cannot_be_rewritten_is_left_for_the_next_run(
    desk, clock, admin, monkeypatch
):
    center = desk()
    close(center, heard_voice(center))
    clock.advance(days=30, hours=1)
    root = center.settings.state_dir
    with monkeypatch.context() as m:
        m.setattr(
            "cuunan.extraction.asr.os.replace", lambda *_: (_ for _ in ()).throw(PermissionError("đang mở"))
        )
        _, left = center.retention.apply(admin)
    assert left == 1
    assert "asr_cache.json" in files_with(root, WORDS)
    assert center.retention.plan(admin).counts.audio == 1
    assert center.retention.apply(admin)[1] == 0
    assert files_with(root, WORDS) == []

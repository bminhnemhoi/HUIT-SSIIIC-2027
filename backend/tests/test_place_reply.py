"""Tin trả lời chỉ nêu thôn của người đã báo với mỗi tên xã (F08 FR-010, F09 research R3).

Người gặp nạn báo "xã Hòa Thịnh", được hỏi thôn nào, trả lời "thon my dien" từ cùng số: tin đó phải làm rõ vị trí của
chính sự vụ đang mở. Một số điện thoại cũng có thể báo cho nhiều nhà, nên chỉ tin KHÔNG nói gì khác ngoài chỗ ở mới được
gộp; mọi tin khác giữ cờ "cùng số liên lạc nhưng khác hộ" như trước.
"""

import shutil
from pathlib import Path

import pytest

from cuunan.domain.enums import CallbackResult, Channel, LocationResolution
from cuunan.domain.enums import IncidentState as S
from cuunan.fusion.place_reply import only_names_a_place
from cuunan.service import ReviewDecision

PHONE = "0900000341"
ROOF = "Cứu với, nước lên tới mái, 3 người kẹt trên mái, xã Hòa Thịnh"
MY_DIEN = (12.92811, 109.25987)  # data/reference/thon.csv, xã Hòa Thịnh (22276)


@pytest.fixture
def data_dir(data_dir):
    """Thêm danh bạ thôn thật của kho vào thư mục dữ liệu kiểm thử."""
    repo = Path(__file__).resolve().parents[2]
    shutil.copy(repo / "data" / "reference" / "thon.csv", data_dir / "reference")
    return data_dir


def _place(inc):
    loc = inc.location
    return (loc.resolution, loc.commune_code, loc.lat, loc.lon, loc.uncertainty_m)


@pytest.mark.parametrize(
    "reply",
    [
        "thon my dien",
        "Thôn Mỹ Điền",
        "Dạ em ở thôn Mỹ Điền ạ",
        "da nha em o thon my dien",
        "Dạ anh ơi, nhà em ở thôn Mỹ Điền nha",
        "Thôn Mỹ Điền, xã Hòa Thịnh",
        "Địa chỉ: thôn Mỹ Điền xã Hòa Thịnh huyện Tây Hòa tỉnh Phú Yên",
        "Mỹ Điền",
        "my dien",
    ],
)
def test_hamlet_only_reply_joins_the_open_incident_and_refines_its_place(center, reply):
    first = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    inc = center.incident(first.incident_id)
    assert inc.location.resolution == LocationResolution.XA
    n = len(center.ledger)

    second = center.ingest(reply, Channel.SMS, phone=PHONE)

    assert second.merged
    assert second.incident_id == first.incident_id
    assert len(center.store.incidents) == 1
    assert _place(inc)[:4] == (LocationResolution.THON_TO, "22276", *MY_DIEN)
    assert inc.location.uncertainty_m == 2_000
    assert inc.triage.category == "P1"
    assert inc.state == S.TRIAGED
    rows = list(center.ledger)[n:]
    [merge] = [e for e in rows if e.action == "MERGE"]
    assert merge.incident_id == inc.incident_id
    assert not [e for e in rows if e.action == "DEDUP_FLAG"]
    # nhật ký không giữ lời người gửi hay tọa độ
    logged = " ".join(str(e.payload) for e in rows).lower()
    assert not any(leak in logged for leak in ("dien", "điền", "12.9281", "109.2598"))


def test_numbered_hamlet_needs_the_sender_to_name_the_commune(center):
    """Danh bạ không có thôn đánh số, nên "thon 3" một mình chưa cho biết thôn đó có thuộc xã đã biết không."""
    first = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    named = center.ingest("thôn 3 xã Hòa Thịnh", Channel.SMS, phone=PHONE)
    assert named.incident_id == first.incident_id
    assert center.incident(first.incident_id).location.resolution == LocationResolution.THON_TO


def test_operator_can_undo_the_joined_reply(center, operator):
    first = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    inc = center.incident(first.incident_id)
    before = _place(inc)
    center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    assert _place(inc) != before

    out = center.split_report(inc.incident_id, inc.report_ids[1], "Nhà khác, không phải nhà này", operator)

    assert _place(inc) == before
    assert inc.triage.category == "P1"
    assert out["new"]["incident_id"] != inc.incident_id


@pytest.mark.parametrize(
    "reply",
    [
        "thon 3",  # không kiểm được có thuộc xã đã biết không
        "thôn Mỹ Đức",  # danh bạ xã không có thôn này
        "thôn Mỹ Điền có 3 người kẹt",
        "thôn Mỹ Điền nước ngập rồi",
        "thôn Mỹ Điền cần cứu gấp",
        "nhà hàng xóm ở thôn Mỹ Điền",
        "nhà khác ở thôn Mỹ Điền",
        "hộ khác, thôn Mỹ Điền",
        "nhà bà Năm thôn Mỹ Điền",
        "nhà mẹ em ở thôn Mỹ Điền",
        "nhà chị ở thôn Mỹ Điền",
        "còn thôn Mỹ Điền nữa",
        "con thon my dien",
        "thôn Mỹ Điền cũng vậy",
        "thôn Mỹ Điền, thôn Mỹ Xuân",
        "thôn Mỹ Điền xã Xuân Phước",
        "thôn Mỹ Điền an toàn rồi",
    ],
)
def test_anything_more_than_a_place_keeps_the_flag(center, reply):
    first = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    inc = center.incident(first.incident_id)
    before = _place(inc)

    second = center.ingest(reply, Channel.SMS, phone=PHONE)

    assert not second.merged
    assert _place(inc) == before
    other = center.incident(second.incident_id)
    assert [c.incident_id for c in other.possible_duplicates] == [inc.incident_id]


def test_two_open_incidents_of_the_same_phone_are_not_guessed(center):
    a = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    b = center.ingest("Nhà bác Tư kẹt trên mái 4 người, nước lên, xã Hòa Thịnh", Channel.SMS, phone=PHONE)
    assert a.incident_id != b.incident_id
    before = [_place(center.incident(i)) for i in (a.incident_id, b.incident_id)]

    reply = center.ingest("thon my dien", Channel.SMS, phone=PHONE)

    assert not reply.merged
    assert [_place(center.incident(i)) for i in (a.incident_id, b.incident_id)] == before


def test_another_phone_naming_only_the_hamlet_does_not_join(center):
    a = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    b = center.ingest("thon my dien", Channel.SMS, phone="0900000342")
    assert b.incident_id != a.incident_id
    assert center.incident(a.incident_id).location.resolution == LocationResolution.XA


def test_reply_does_not_move_an_incident_that_already_has_a_better_place(center):
    pinned = center.ingest(ROOF + " 12.8896, 109.2570", Channel.SMS, phone=PHONE)
    before = _place(center.incident(pinned.incident_id))
    center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    assert _place(center.incident(pinned.incident_id)) == before


def test_rejected_incident_is_not_reopened_by_a_place_only_text(center, operator):
    """Người trực đã bác bỏ: chỉ tin nói còn nguy hiểm mới mở lại (I6), một tên thôn thì không."""
    r = center.ingest(
        "Share gấp giúp mọi người ơi, 3 người kẹt trên mái, xã Hòa Thịnh", Channel.SMS, phone=PHONE
    )
    inc = center.incident(r.incident_id)
    assert inc.state == S.REVIEW
    center.review(r.incident_id, ReviewDecision(action="bac_bo", reason="tin cũ, đã xác minh"), operator)
    assert inc.state == S.REJECTED
    reply = center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    assert reply.incident_id != r.incident_id
    assert inc.state == S.REJECTED


HOUSEHOLDS = [
    "Nhà em ở xã Hòa Thịnh, 3 người kẹt trên mái, nước lên nhanh",
    "thon my dien",
    "Nhà bà Năm thôn Mỹ Điền, 5 người kẹt trên gác, có cụ 80 tuổi",
    "Nhà ông Bảy thôn Mỹ Điền có người nằm liệt, nước vào nhà",
]


def test_one_phone_reporting_several_households_after_the_reply_keeps_them_apart(center):
    """Thôn biết được từ câu trả lời không phải bằng chứng cùng hộ cho tin sau nêu tên một người khác cùng thôn."""
    results = [center.ingest(m, Channel.SMS, phone=PHONE) for m in HOUSEHOLDS]
    own = center.incident(results[0].incident_id)

    assert results[1].incident_id == own.incident_id
    assert len({results[i].incident_id for i in (0, 2, 3)}) == 3
    assert own.report_ids == own.report_ids[:2]
    assert own.people_count == 3
    for r in results[2:]:
        other = center.incident(r.incident_id)
        assert own.incident_id in [c.incident_id for c in other.possible_duplicates]


def test_own_update_after_the_reply_still_joins(center):
    first = center.ingest(HOUSEHOLDS[0], Channel.SMS, phone=PHONE)
    center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    for more in ("nước lên tới cổ rồi", "Nhà em ở thôn Mỹ Điền, mẹ em khó thở"):
        assert center.ingest(more, Channel.SMS, phone=PHONE).incident_id == first.incident_id


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("Thôn Mỹ Điền", True),
        ("thôn Mỹ Điền chị ơi", True),
        ("", False),
        ("Dạ", False),
        ("xã Hòa Thịnh", False),
        ("cứu với", False),
        ("thôn Mỹ Điền nhà cô", False),
        ("Tôi báo giúp thôn Mỹ Điền", False),
    ],
)
def test_only_names_a_place(text, want):
    assert only_names_a_place(text, ("Xã Hòa Thịnh", "Tỉnh Đắk Lắk")) is want


# ---- người trực gộp tay sự vụ có vị trí vào sự vụ đang chờ hỏi vị trí (24/12/2026)


@pytest.mark.parametrize("reply", ["thon 3", "thôn Mỹ Điền có 3 người kẹt"])
def test_manual_merge_brings_a_place_to_an_incident_waiting_for_one(center, operator, reply):
    """Sự vụ giữ lại vừa có vị trí thì phải rời NEED_INFO như khi người dân bổ sung (F08 FR-010): kẹt ở đó thì P1 không bao
    giờ được đề xuất đội."""
    located = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    waiting = center.ingest(reply, Channel.SMS, phone=PHONE)
    kept = center.incident(waiting.incident_id)
    assert kept.state == S.NEED_INFO

    center.merge_incidents(waiting.incident_id, located.incident_id, "Đã gọi lại: cùng một nhà", operator)

    assert kept.location.commune_code == "22276"
    assert kept.state == S.TRIAGED
    assert kept.triage.category == "P1"
    moves = [
        e.action.removeprefix("STATE:")
        for e in center.ledger
        if e.incident_id == waiting.incident_id and e.action.startswith("STATE:")
    ]
    assert "NEED_INFO->NORMALISED" in moves


def test_remembering_a_second_message_folds_its_text_only_once(center, monkeypatch):
    """Hồ sơ hộ được ghi dưới khóa kho: gấp lại cả tin cho từng tên trong mấy nghìn tên xã làm mọi tin khác phải đứng chờ
    vài giây khi một số gửi tin dài liên tiếp."""
    from cuunan.fusion import dedup

    calls = []
    real = dedup._folded_words
    monkeypatch.setattr(dedup, "_folded_words", lambda text: calls.append(1) or real(text))
    center.ingest(ROOF, Channel.SMS, phone=PHONE)
    calls.clear()
    center.ingest("Nước lên nữa rồi, bà ngoại mệt lắm", Channel.SMS, phone=PHONE)
    assert len(calls) < 20


# --- mỗi chốt chặn của câu trả lời chỉ nêu thôn có một ca: bỏ chốt nào thì ca đó phải đỏ


@pytest.mark.parametrize(
    "first",
    [ROOF, "Tôi ở xã Hòa Mỹ, nhà ba mẹ tôi ở xã Hòa Thịnh, nước lên tới mái, 3 người kẹt trên mái"],
    ids=["mot-xa", "hai-xa-con-ngo"],
)
def test_a_hamlet_of_another_commune_does_not_join(center, first):
    """Tin nêu hai xã thì sự vụ mang câu báo còn ngờ, và chốt "khác xã" của bộ gộp không còn chặn."""
    known = center.ingest(first, Channel.SMS, phone=PHONE)
    assert center.incident(known.incident_id).location.commune_name == "Xã Hòa Thịnh"
    other = center.ingest("Thôn Phú Nhiêu, xã Hòa Mỹ", Channel.SMS, phone=PHONE)
    assert other.incident_id != known.incident_id
    assert center.incident(known.incident_id).location.commune_name == "Xã Hòa Thịnh"


def test_a_name_that_two_hamlets_of_the_commune_share_is_not_guessed(center):
    """Xã Krông Pắc có hai thôn Tân Lập cách nhau vài km: chọn hộ một thôn là đưa đội tới sai chỗ."""
    first = center.ingest(
        "Cứu với, nước lên tới mái, 3 người kẹt trên mái, xã Krông Pắc, tỉnh Đắk Lắk",
        Channel.SMS,
        phone=PHONE,
    )
    inc = center.incident(first.incident_id)
    assert inc.location.commune_code == "24490"
    reply = center.ingest("thôn Tân Lập", Channel.SMS, phone=PHONE)
    assert not reply.merged
    assert inc.location.resolution == LocationResolution.XA


def test_a_reply_does_not_reach_a_pinned_incident_of_the_same_phone(center):
    """Hai sự vụ đang mở, một đã ghim ngay thôn đó: tên thôn trả lời cho sự vụ nào thì người trực hỏi lại."""
    known = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    pinned = center.ingest(
        f"Nhà bác em 2 người cũng kẹt trên mái, {MY_DIEN[0]}, {MY_DIEN[1]}", Channel.SMS, phone=PHONE
    )
    assert pinned.incident_id != known.incident_id
    reply = center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    assert not reply.merged


def test_a_late_reply_is_flagged_not_joined(center, clock):
    first = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    clock.advance(minutes=center.settings.dedup_window_min + 5)
    late = center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    assert late.incident_id != first.incident_id
    # tin không được gộp thì không mượn xã của sự vụ kia: người trực thấy đúng điều người gửi nói
    assert center.incident(late.incident_id).location.resolution == LocationResolution.KHONG_RO


def test_an_old_closed_incident_does_not_stop_the_reply(center, operator):
    old = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    center.record_callback(old.incident_id, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    assert center.incident(old.incident_id).state == S.RESOLVED
    now = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    assert now.incident_id != old.incident_id
    reply = center.ingest("thon my dien", Channel.SMS, phone=PHONE)
    assert reply.incident_id == now.incident_id


def test_a_place_only_text_that_carries_more_is_not_a_place_reply(center):
    """Bộ trích xuất thấy người, nguy hiểm hay ảnh mà chữ không nói thì tin không chỉ là câu trả lời."""
    from cuunan.fusion.place_reply import is_place_reply

    first = center.ingest(ROOF, Channel.SMS, phone=PHONE)
    inc = center.incident(first.incident_id)
    known = inc.requests[0]
    joined = center.ingest("thôn Mỹ Điền, xã Hòa Thịnh", Channel.SMS, phone=PHONE)
    req = center.incident(joined.incident_id).requests[-1]
    inc.location = known.location
    assert is_place_reply(req, "thôn Mỹ Điền, xã Hòa Thịnh", inc)
    for more in ({"people_count": 2}, {"contact_lost": True}, {"asks_for_help": True}):
        assert not is_place_reply(req.model_copy(update=more), "thôn Mỹ Điền, xã Hòa Thịnh", inc)

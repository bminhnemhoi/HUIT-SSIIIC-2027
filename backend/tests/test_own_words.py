"""F09: hai hộ khác nhau không bị gộp chỉ vì cùng bấm một nút, cùng nhãn máy ghi, hay vì địa chỉ nằm ở ô riêng.

Gộp nhầm là bỏ sót một hộ. Dữ liệu tổng hợp; số điện thoại dạng 0900000xxx.
"""

import re
from pathlib import Path

import pytest

from cuunan.domain.enums import Channel, IncidentState, Priority, SenderKind
from cuunan.domain.models import ReportedLocation
from cuunan.nlp.own_words import QUICK_PHRASES, WORDLESS_PHRASE, own_words
from cuunan.service.center import CommandCenter
from tests.durable_tools import durable, kill

FORM = Path(__file__).resolve().parents[2] / "web" / "src" / "components" / "citizen-portal.tsx"
MESSAGE = FORM.parents[1] / "lib" / "citizen-message.ts"
WORDLESS = [
    f"[Không kèm lời nhắn] {WORDLESS_PHRASE}.",
    f"{WORDLESS_PHRASE}. [Gửi thêm cho mã phiếu AT2S7S]",
]
MY_XUAN, PHU_THU = "thôn Mỹ Xuân, xã Hòa Thịnh", "thôn Phú Thứ, xã Hòa Thịnh"
QUICK = "Mắc kẹt, không ra được"
OWN = "Nước vào nhà rồi, cả nhà đang trên gác lửng"


def _two(center, clock, text, first, second, phones=("0900000401", "0900000402")):
    """Gửi cùng một câu từ hai địa chỉ; trả mã sự vụ của từng tin."""
    out = []
    for phone, address in zip(phones, (first, second), strict=True):
        out.append(
            center.ingest(
                text, Channel.WEB, phone=phone, sender_kind=SenderKind.NAN_NHAN, address=address
            ).incident_id
        )
        clock.advance(minutes=2)
    return out


@pytest.mark.parametrize("text", [*QUICK_PHRASES, ". ".join(QUICK_PHRASES), OWN])
def test_same_words_from_two_hamlets_stay_two_incidents(center, clock, text):
    a, b = _two(center, clock, text, MY_XUAN, PHU_THU)
    assert a != b


@pytest.mark.parametrize("text", [*QUICK_PHRASES, ". ".join(QUICK_PHRASES)])
@pytest.mark.parametrize("address", [None, "xã Hòa Thịnh", MY_XUAN], ids=["khong_dia_chi", "xa", "thon"])
def test_quick_buttons_alone_never_merge_two_senders(center, clock, text, address):
    """Hai nhà cùng thôn cùng bấm một nút: vẫn là hai sự vụ, người trực thấy cờ rồi quyết."""
    a, b = _two(center, clock, text, address, address)
    assert a != b


@pytest.mark.parametrize(
    "text",
    [
        "[Tin thoại không tải được]",
        "[Tin không đọc được nội dung]",
        "[Vị trí ghim] [Tin thoại không tải được]",
        "[Tin thoại quá lớn, không nhận được]",
    ],
)
def test_unreadable_messages_from_two_senders_stay_apart(center, clock, text):
    a, b = _two(center, clock, text, None, None)
    assert a != b


@pytest.mark.parametrize("text", [QUICK, "Nước vào nhà rồi, mẹ tôi 80 tuổi không đi được"])
def test_one_number_reporting_two_homes_is_flagged_not_merged(center, clock, text):
    """Người con ở xa báo nhà mẹ rồi báo nhà chị: ô địa chỉ nói hai thôn, nhà thứ hai không được biến mất."""
    a, b = _two(center, clock, text, MY_XUAN, PHU_THU, phones=("0900000401", "0900000401"))
    assert a != b
    [flag] = center.incident(b).possible_duplicates
    assert flag.incident_id == a


def test_two_button_only_messages_are_left_to_a_person(center, clock):
    """Cùng thôn, cùng nút: có cờ, nhưng mô hình không được phân xử vì hai câu giống hệt nhau không nói gì về hộ."""
    text = "Có người già, trẻ nhỏ"
    first, second = _two(center, clock, text, MY_XUAN, MY_XUAN)
    [req] = center.incident(second).requests
    decision = center.dedup.decide(req, text, [center.incident(first)], MY_XUAN)
    assert [(c.incident_id, c.adjudicable) for c in decision.candidates] == [(first, False)]


def test_second_message_from_the_same_home_still_merges(center, clock):
    a, b = _two(center, clock, QUICK, MY_XUAN, MY_XUAN, phones=("0900000401", "0900000401"))
    assert a == b


def test_two_relatives_describing_one_home_still_merge(center, clock):
    said = ("Nhà bà H. nước tới mái, bà 84 tuổi", "Cứu bà H. 84 tuổi với, nước ngập hết nhà")
    ids = [
        center.ingest(text, Channel.WEB, phone=f"090000041{i}", address=MY_XUAN).incident_id
        for i, text in enumerate(said)
    ]
    assert ids[0] == ids[1]


def test_hamlet_number_without_a_commune_is_flagged_not_merged(center, clock):
    """Xã nào cũng có "thôn 3": tin không nêu xã thì trùng số thôn chưa phải cùng chỗ (cặp S1-I-029 và S1-I-050)."""
    said = (
        "Cứu bà với, nước vô tới giường rồi. Thôn 3 Hòa Thịnh, có mình bà, chân bà yếu",
        "Thôn 3 nước lại lên tới giường rồi, có mình bà già chân yếu, ai ở gần không",
    )
    a, b = (
        center.ingest(text, Channel.WEB, phone=f"090000043{i}").incident_id for i, text in enumerate(said)
    )
    assert a != b
    assert [c.incident_id for c in center.incident(b).possible_duplicates] == [a]


def test_split_keeps_the_address_for_later_messages(center, clock, operator):
    """Dựng lại hồ sơ sau khi tách tin vẫn nhớ ô địa chỉ: tin sau ở thôn khác không gộp vào."""
    said = ("Nhà bà H. nước tới mái, bà 84 tuổi", "Cứu bà H. 84 tuổi với, nước ngập hết nhà")
    first, second = (
        center.ingest(text, Channel.WEB, phone=f"090000042{i}", address=MY_XUAN)
        for i, text in enumerate(said)
    )
    assert first.incident_id == second.incident_id
    center.split_report(first.incident_id, second.msg_id, "hai nhà khác nhau", operator)
    clock.advance(minutes=2)
    third = center.ingest(said[0], Channel.WEB, phone="0900000429", address=PHU_THU)
    assert third.incident_id not in {first.incident_id, center.store.msg_to_incident[second.msg_id]}


def test_address_is_remembered_after_a_restart(settings, clock):
    first_run = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    first = first_run.ingest(OWN, Channel.WEB, phone="0900000441", address=MY_XUAN).incident_id
    kill(first_run)
    clock.advance(minutes=2)
    again = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    assert again.ingest(OWN, Channel.WEB, phone="0900000442", address=PHU_THU).incident_id != first
    kill(again)


def test_own_words_keeps_what_the_sender_wrote():
    assert own_words("[Vị trí ghim] Nhà bà H. ở cuối thôn [SĐT]").split() == [
        "Nhà",
        "bà",
        "H.",
        "ở",
        "cuối",
        "thôn",
    ]
    assert own_words(f"Nhà có 4 người. {QUICK}. Có người già, trẻ nhỏ").split() == [
        "Nhà",
        "có",
        "4",
        "người.",
    ]
    # người dân tự viết câu dài hơn có chứa cụm từ của nút thì giữ nguyên
    assert own_words("Nước lên tới mái nhà ông Tư rồi") == "Nước lên tới mái nhà ông Tư rồi"


@pytest.mark.parametrize("text", WORDLESS)
@pytest.mark.parametrize("address", [None, "xã Hòa Thịnh", MY_XUAN], ids=["khong_dia_chi", "xa", "thon"])
def test_two_homes_that_only_sent_a_place_stay_apart(center, clock, text, address):
    """Không gõ được, chỉ gửi vị trí hay ảnh: câu máy ghi hộ giống nhau ở mọi nhà, không phải dấu hiệu cùng một hộ."""
    a, b = _two(center, clock, text, address, address)
    assert a != b
    assert own_words(text) == ""


@pytest.mark.parametrize("text", WORDLESS)
def test_a_place_without_words_waits_for_a_person(center, text):
    """Chỉ có vị trí, không có chữ: máy không tự xếp là việc thường, người trực phải xem."""
    here = ReportedLocation(lat=12.8896, lon=109.257, accuracy_m=20, source="device")
    done = center.ingest(text, Channel.WEB, reported_location=here)
    assert (done.state, done.priority) == (IncidentState.REVIEW, Priority.CHO_NGUOI_DUYET)


def test_the_wordless_call_matches_the_form():
    assert f'CALL_VI = "{WORDLESS_PHRASE}"' in MESSAGE.read_text(encoding="utf-8")


def test_quick_phrases_match_the_form():
    """Đổi chữ trên nút của biểu mẫu thì đổi luôn ``QUICK_PHRASES``, nếu không nút mới lại làm hai hộ bị gộp."""
    listed = re.search(r"const QUICK = \[(.*?)\];", FORM.read_text(encoding="utf-8"), re.S)
    assert listed, "không thấy danh sách QUICK trong citizen-portal.tsx"
    assert tuple(re.findall(r'"([^"]+)"', listed.group(1))) == QUICK_PHRASES

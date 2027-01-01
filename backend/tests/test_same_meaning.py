"""F07: đổi cách gõ mà không đổi nghĩa thì mức không được đổi.

Mỗi câu gốc được viết lại theo các thói quen nhắn tin: gạch ngang, xuống dòng, biểu tượng, lời chào, lời cảm ơn, số điện thoại để
cuối, "chẳng" thay "không", địa chỉ có dấu đứng cạnh lời gõ không dấu. Câu gốc viết riêng cho bài kiểm tra, không lấy từ kịch bản hay
bộ ca.
"""

from __future__ import annotations

import re

import pytest

from cuunan.domain.enums import Priority
from cuunan.extraction.chat_layout import typed_runs, usual_breaks, with_guessed_breaks
from cuunan.nlp.normalize import fold
from tests.test_priority_meaning import decide

URGENT = (
    "Bà ngoại méo miệng, tay trái không nhấc lên được",
    "Nước lên tới nóc, tụi em đang ngồi trên mái",
    "Mẹ em hết insulin, người mệt lả, nhà không còn lọ nào",
    "Con tôi sốt cao, không tỉnh, nước ngập không đi viện được",
    "Chồng em bị điện giật, nằm im, gọi không trả lời",
    "Ông nội ói ra máu đỏ cả nửa thau, trước giờ ông bị xơ gan",
    "Chó nhà em nhốt rồi, bác Sáu té đập đầu, máu ướt hết cái khăn, cầm không được",
    "Má tiểu đường hết thuốc mấy hôm nay, mệt",
    "Bà cụ ở một mình, nhà cấp bốn, nước vào đến mặt giường, không có tầng trên",
    "Nhà không còn insulin",
)
ORDINARY = (
    "Nhà em còn gạo, nước rút rồi, không ai bị gì",
    "Xã cho hỏi mấy giờ phát áo phao, em ở thôn Đông",
    "Ba em hết thuốc dạ dày, vẫn khỏe, không đau gì",
)
RETYPED = {
    "gạch ngang": lambda t: t.replace(", ", " - "),
    "xuống dòng": lambda t: t.replace(", ", "\n"),
    "biểu tượng": lambda t: "🆘🆘 " + t + " 😭🙏",
    "lời chào": lambda t: "Dạ em chào anh chị. " + t,
    "cảm ơn viết liền": lambda t: t + " Em cảm ơn anh chị nhiều ạ",
    "số điện thoại viết liền": lambda t: t + " 0900000123",
    "chẳng": lambda t: re.sub(r"\bkhông\b", "chẳng", t),
    "địa chỉ có dấu, lời không dấu": lambda t: "Thôn Phú Lễ, xã Hòa Thành. " + fold(t),
    "lời không dấu, địa chỉ có dấu": lambda t: fold(t) + ". Thôn Phú Lễ, xã Hòa Thành",
}


@pytest.mark.parametrize("text", [*URGENT, *ORDINARY])
@pytest.mark.parametrize("how", RETYPED)
def test_typing_habits_do_not_move_the_level(text, how):
    assert decide(RETYPED[how](text)).category == decide(text).category


@pytest.mark.parametrize("text", URGENT)
def test_the_sentences_above_are_p1(text):
    assert decide(text).category == Priority.P1


@pytest.mark.parametrize(
    "text",
    [
        "ông nội ói ra máu đỏ cả nửa thau trước giờ ông bị xơ gan",
        "vợ em sốc phản vệ vì ăn tôm bút epipen hết hạn mất rồi đang nổi mề đay khó thở",
        "chó nhốt rồi khỏi lo nó cắn mấy anh vô lẹ giùm bác sáu té đập đầu máu ướt hết cái khăn cầm không được",
    ],
)
def test_danger_in_a_message_with_no_punctuation_reaches_a_person(text):
    """Không dấu câu nào thì chỗ ngắt là đoán: ít nhất người trực phải đọc, không được rơi xuống P2, P3."""
    assert decide(text).category in (Priority.P1, Priority.CHO_NGUOI_DUYET)


def test_shorthand_for_water_follows_the_clause():
    assert (
        usual_breaks("co nguoi duoi nc o cau tran, Em cảm ơn") == "co nguoi duoi nuoc o cau tran, Em cảm ơn"
    )
    assert usual_breaks("có người đuối nc ở cầu tràn") == "có người đuối nước ở cầu tràn"


def test_numbers_places_and_degrees_keep_their_signs():
    for text in (
        "3 - 4 người ở Hòa Thành - Phú Yên",
        "bé sốt 39° từ trưa",
        "gọi 0900000123 không ai bắt máy",
    ):
        assert usual_breaks(text).replace(",", " -") == text or usual_breaks(text) == text


def test_runs_join_back_and_split_only_mixed_typing():
    mixed = "thôn phú lễ, xã hòa thành. me em het insulin, nha khong con lo nao"
    runs = typed_runs(mixed)
    assert "".join(runs) == mixed
    assert len(runs) == 2
    for same in ("mẹ em hết insulin. em tên lan, ở đây", "me em het insulin. em ten lan"):
        assert typed_runs(same) == [same]


def test_a_line_wrapped_inside_a_sentence_is_joined():
    assert usual_breaks("chồng tôi hết\noxy rồi") == "chồng tôi hết oxy rồi"
    assert usual_breaks("nước tới gác\ncả nhà trên mái") == "nước tới gác, cả nhà trên mái"
    assert usual_breaks("nhà thuốc đóng cửa\nhết insulin") == "nhà thuốc đóng cửa, hết insulin"
    assert usual_breaks("nước tới gác\nCả nhà trên mái") == "nước tới gác. Cả nhà trên mái"


def test_a_bout_of_pain_is_not_read_as_a_child():
    """Chữ "cơn đau" gấp dấu lại giống "con đau": không được ngắt câu ở đó."""
    assert "lên, cơn" not in with_guessed_breaks("nhìn giá gạo mà em muốn lên cơn đau tim tại chỗ luôn")


def test_punctuated_or_short_messages_are_not_broken_again():
    for text in ("mẹ em té, giờ bà đau chân lắm không đi lại được nữa", "giờ bà đau chân"):
        assert with_guessed_breaks(text) == text

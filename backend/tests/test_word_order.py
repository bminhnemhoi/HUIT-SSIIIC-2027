"""F07: "thoát ra không được" phải ra cùng mức với "không thoát ra được". Người dân hay nói theo cách đầu, luật viết theo cách sau.

Câu trong tệp này viết riêng cho bài kiểm tra, không lấy từ kịch bản hay bộ ca.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Priority
from cuunan.extraction.rules import analyse
from cuunan.extraction.word_order import usual_order
from tests.test_priority_meaning import decide

P1 = Priority.P1


@pytest.mark.parametrize(
    ("spoken", "usual", "level"),
    [
        ("nước lên, cả nhà ra không được", "nước lên, cả nhà không ra được", P1),
        ("nước ngập nhà, ra ngoài không được", "nước ngập nhà, không ra ngoài được", P1),
        ("nước ngập nhà, ra ngoài không nổi", "nước ngập nhà, không ra ngoài nổi", P1),
        ("nước lên nhanh, thoát ra không được", "nước lên nhanh, không thoát ra được", P1),
        ("nước lên nhanh, thoát không nổi", "nước lên nhanh, không thoát nổi", P1),
        ("nước xiết quá, lội ra hổng được", "nước xiết quá, không lội ra được", P1),
        ("nước cuốn, bơi vô không được", "nước cuốn, không bơi vô được", P1),
        ("tường nghiêng sắp sập, tụi em ra không được", "tường nghiêng sắp sập, tụi em không ra được", P1),
        ("đất lở lấp cửa rồi, ra không được", "đất lở lấp cửa rồi, không ra được", P1),
        ("nước lên, mấy mẹ con chạy không được", "nước lên, mấy mẹ con không chạy được", P1),
        ("ngoại mệt lả, đi viện không được, nước ngập", "ngoại mệt lả, không đi viện được, nước ngập", P1),
        (
            "liên lạc không được với má em ở vùng ngập",
            "không liên lạc được với má em ở vùng ngập",
            Priority.P2,
        ),
        ("nuoc len nhanh, thoat ra ko dc", "nuoc len nhanh, ko thoat ra dc", P1),
        ("dat lo lap cua roi, ra khong noi", "dat lo lap cua roi, khong ra noi", P1),
    ],
)
def test_both_word_orders_get_the_same_level(spoken, usual, level):
    assert decide(spoken).category == level, analyse(spoken).hits
    assert decide(usual).category == level, analyse(usual).hits


@pytest.mark.parametrize(
    "text",
    [
        "nước lên nhanh, không thể thoát ra",
        "nước lên nhanh, không thể thoát ra được",
        "nước lên nhanh, thoát ra chưa được",
        "nước lên nhanh, hết thoát ra được",
        "nước lên nhanh, không cách nào thoát ra",
        "nước lên nhanh, không làm sao thoát ra được",
        "nước lên nhanh, tụi em ra không kịp",
        "nước lên nhanh, không kịp chạy",
        "nước lên nhanh, không kịp thoát ra ngoài",
        "nuoc len nhanh, ko the thoat ra",
        "ông không thể thở",
        "ngoại hết thở được",
    ],
)
def test_other_ways_to_say_cannot_are_life_danger_too(text):
    assert decide(text).category == P1, (usual_order(text), analyse(text).hits)


@pytest.mark.parametrize(
    "text",
    [
        "nước ngập, xe chạy không được",
        "nước ngập đường, ghe ra không được",
        "con chó chạy ra không được, nước ngập",
        "tiền gửi rút ra không được, mưa ngập quá",
        "nước ngập, cả nhà ra ngoài, không được tin gì",
        "nước ngập, ổng bỏ ra ngoài không nói gì",
        "nuoc ngap, ong ra ngoai khong noi gi",
        "nước ngập, tụi em ra không được bao xa",
        "nước ngập, con ra, không được đâu",
        "nước ngập, xã không thể ra quyết định ngay",
        "nước ngập, không kịp chạy đồ",
        "nước ngập, không thể ra trường đúng hạn",
        "cả nhà thoát ra hết được rồi",
    ],
)
def test_other_subjects_and_meanings_keep_their_words(text):
    assert usual_order(text) == text


def test_only_the_order_changes():
    assert usual_order("Cả nhà THOÁT RA  không nổi!  Cứu") == "Cả nhà không THOÁT RA được!  Cứu"
    assert usual_order("nước rút rồi, cả nhà ổn") == "nước rút rồi, cả nhà ổn"

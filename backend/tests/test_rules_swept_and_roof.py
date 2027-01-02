"""F07: nước chạm mái kể bằng từ khác, người không thấy đâu sau khi nước cuốn, và "thở khó".

Câu trong tệp này viết riêng cho bài kiểm tra, không lấy từ kịch bản hay bộ ca.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Priority
from cuunan.extraction.rules import analyse
from tests.test_priority_meaning import decide


@pytest.mark.parametrize(
    "text",
    [
        "nước phủ nóc nhà rồi",
        "nước mấp mé mái, tụi em còn trong nhà",
        "nuoc map me noc nha",
        "nước sát mái rồi cứu với",
        "nước liếm tới nóc",
        "cháu không thấy đâu, nước cuốn",
        "nước cuốn, thằng nhỏ đâu không thấy",
        "nuoc cuon manh, khong thay ong noi dau",
        "nước cuốn mấy đứa nhỏ, giờ không thấy đứa nào",
        "ông thở khó lắm",
        "nước cuốn mạ tui rồi",
        "nước cuốn hai cháu đi rồi",
        "tụi em leo lên mái rồi, nước còn lên",
    ],
)
def test_danger_told_in_other_words_is_p1(text):
    assert decide(text).category == Priority.P1, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "nước cuốn xe máy tui, giờ không thấy đâu",
        "nước cuốn, mấy con gà không thấy đâu",
        "phủ bạt lên mái nhà trước khi bão vô",
        "thợ sát mái tôn mới sơn",
        "cháu không thấy đâu là đường, trời mưa",
        "nước cuốn mấy chậu cây, con không thấy tiếc",
        "nước cuốn bè cá của xóm",
        "nước cuốn bờ kè",
        "nước cuốn trôi hết mạ non",
        "tui che bạt lên mái cho khỏi dột",
        "chất bao cát lên mái nhà",
        "ba tui lợp tôn lên mái",
        "nước lên, gọi hoài không thấy ai đâu bán ghe",
        "nước ngập, không thấy đứa nào đi học",
    ],
)
def test_lost_things_and_roof_work_are_not_people_in_danger(text):
    assert decide(text).category != Priority.P1, analyse(text).hits

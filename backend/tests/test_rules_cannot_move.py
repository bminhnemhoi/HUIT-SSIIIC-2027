"""F07: người không tự leo, tự đi được kể theo trật tự từ thường nói ("đi không nổi", "leo lên không được").

Luật cũ chỉ nhận "không đi được". Câu trong tệp này viết riêng cho bài kiểm tra, không lấy từ kịch bản hay bộ ca.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Priority, Vulnerable
from cuunan.extraction.rules import analyse
from tests.test_priority_meaning import decide


@pytest.mark.parametrize(
    "text",
    [
        "Nước lên rồi mà ông nội đi không nổi",
        "nuoc len roi ma ong noi di khong noi",
        "má tui chân yếu, leo không nổi, nước lên",
        "Nước vô tới giường, leo lên chỗ cao không được",
        "nuoc vo toi giuong, leo len cho cao ko dc",
        "Nước dâng nhanh, tui không leo lên gác được",
        "nước lên mà bước không nổi nữa, nhà có mình tui",
        "Nước ngập nhà, dì Sáu đứng dậy không nổi",
        "nước lên, ba trèo lên mái hông nổi",
        "nước lên, má tui dậy không nổi",
        "nước lên, má tui đi đứng không được",
        "nước lên, ngoại nhấc chân không nổi",
        "nước lên, má tui không tự đi được",
        "nước lên, bà đi không vững",
        "nước lên, nội phải có người cõng",
    ],
)
def test_someone_who_cannot_climb_or_walk_in_rising_water_is_p1(text):
    assert Vulnerable.NAM_LIET in analyse(text).vulnerable
    assert decide(text).category == Priority.P1, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "Nước lên ngoài ruộng, ổng bỏ đi không nói gì",
        "nuoc len ngoai ruong, ong bo di khong noi gi",
        "Nước lên ngoài đồng, xe máy đi không nổi",
        "Nước ngập đường, ghe leo lên bờ không được",
        "Nước lên, con mèo leo xuống không được",
        "Nước lên ngoài sông, cả nhà leo lên gác, không được tin gì từ xã",
        "Nước lên ngoài đường, đi chợ không được",
        "Nước lên ngoài sông, xã cấm, không được leo lên đê",
        "Nước lên ngoài sông, xe đẩy không được",
        "nước lên ngoài sông, trường nghỉ, cô dạy không được",
    ],
)
def test_vehicles_animals_and_other_meanings_are_not_a_person_who_cannot_move(text):
    assert Vulnerable.NAM_LIET not in analyse(text).vulnerable, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "nước vô nhà rồi, chân bà yếu lắm",
        "ông bà ở nhà có một mình, chân yếu, nước vô nhà",
        "nuoc vo nha, chan ngoai yeu",
        "má tui chân cẳng yếu, nước vô nhà",
    ],
)
def test_an_elder_told_by_weak_legs_is_read_as_old(text):
    """Người gọi xưng "bà", nói chân yếu mà không nói tuổi: trước 02/01/2027 tin này có thể ra P3."""
    assert Vulnerable.NGUOI_GIA in analyse(text).vulnerable
    assert decide(text).category not in (Priority.P3,)


@pytest.mark.parametrize(
    "text", ["phận chân yếu tay mềm, nước lên ngoài sông", "chân bàn yếu rồi", "chân đê bà con nói yếu"]
)
def test_weak_legs_of_nobody_in_particular_are_not_an_elder(text):
    assert Vulnerable.NGUOI_GIA not in analyse(text).vulnerable

"""Người không thở hoặc lay gọi không tỉnh là cấp cứu (P1), gõ có dấu hay không dấu; cùng chữ mà là chuyện khác thì không.

"tỉnh" cũng là tỉnh Đắk Lắk, "không tính" và "không dạy" gõ không dấu trùng "không tỉnh", "không dậy", "cười không thở nổi"
là nói vui. Dữ liệu tổng hợp.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Hazard
from cuunan.extraction.rules import analyse


@pytest.mark.parametrize(
    "text",
    [
        "không thở",
        "khong tho",
        "Bà không thở nữa",
        "ba khong tho nua",
        "Ông em hết thở rồi",
        "ong em het tho roi",
        "Hết thở rồi",
        "Ngưng thở",
        "chau be ngung tho roi",
        "Bà không tỉnh",
        "ba khong tinh",
        "Bà nội không tỉnh lại",
        "ba noi khong tinh lai",
        "Lay mãi mà ông không tỉnh",
        "lay mai ma ong khong tinh",
        "Gọi không dậy",
        "goi khong day",
        "Gọi hoài bà không dậy",
        "goi hoai ba khong day",
        "Kêu hoài má không dậy",
        "Bà không tỉnh, tỉnh Đắk Lắk",
        "Chồng em chưa tỉnh từ sáng tới giờ",
        "Ông ngất, không tính chuyện đi đâu được, lay không tỉnh",
    ],
)
def test_someone_not_breathing_or_not_waking_is_a_medical_emergency(text):
    assert Hazard.CAP_CUU_Y_TE in analyse(text).hazards
    place = "xa Hoa Thinh" if text.isascii() else "xã Hòa Thịnh"
    assert Hazard.CAP_CUU_Y_TE in analyse(f"{text}, {place}").hazards


@pytest.mark.parametrize(
    "text",
    [
        "Cười không thở nổi",
        "Không thở nổi vì cười",
        "khong tho noi vi cuoi",
        "Chưa dám thở phào",
        "Không thở phào được đâu",
        "khong tho phao duoc dau",
        "Không còn thở gấp nữa",
        "Tỉnh Đắk Lắk",
        "Không tỉnh nào hỗ trợ",
        "khong tinh nao ho tro",
        "Bà không ở tỉnh Đắk Lắk",
        "ba khong o tinh Dak Lak",
        "Bà không tính tiền xuồng",
        "ba khong tinh tien xuong",
        "ong khong tinh di dau",
        "Sáng nay gọi con không dậy đi học",
        "goi con khong day di hoc",
        "Thầy gọi không dạy thêm nữa",
        "khong tho mong gi",
        "khong tho sua dien nao toi",
        "het tho sua dien roi",
        "Uống cà phê mà không tỉnh ngủ",
        "Không tỉnh táo thì đừng lái xe",
        "Bà em tỉnh rồi, thở đều",
        "Hướng dẫn: nếu người bị nạn không thở thì hô hấp nhân tạo",
        "Coi đá banh hồi hộp ngưng thở luôn",
    ],
)
def test_the_same_words_about_something_else_are_not(text):
    assert Hazard.CAP_CUU_Y_TE not in analyse(text).hazards


@pytest.mark.parametrize(
    "text", ["Công việc ngập đầu không kịp thở", "Deadline ngập đầu, chết chìm trong công việc"]
)
def test_drowning_in_work_is_not_deep_water(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


def test_laughing_does_not_hide_someone_who_cannot_breathe():
    assert Hazard.CAP_CUU_Y_TE in analyse("nha cuoi xom co ong gia khong tho noi").hazards
    assert Hazard.CAP_CUU_Y_TE in analyse("Bà hồi hộp, khó thở, tay chân lạnh").hazards

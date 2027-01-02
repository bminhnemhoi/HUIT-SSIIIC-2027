"""Người được nêu tên trong tin (fusion/named_people.py): tên theo thứ, tên trùng từ thường, chữ thường; và so hai người."""

import pytest

from cuunan.fusion.named_people import person_keys, same_person


def _names(text, admin=frozenset()):
    return {k for k in person_keys(text, admin) if k.startswith("ten:")}


@pytest.mark.parametrize(
    ("text", "want"),
    [
        # Tên viết hoa trùng một từ thường khi bỏ dấu
        ("Nhà ông Ba thôn Phú Hữu", {"ten:ong ba"}),
        ("Nhà anh Minh thôn Phú Hữu", {"ten:anh minh"}),
        ("nhà anh Thành", {"ten:anh thanh"}),
        ("Chị Anh ở thôn Cảnh Tịnh", {"ten:chi anh"}),
        ("Chị Chi ẵm con", {"ten:chi chi"}),
        ("Anh Cầu bị gãy chân", {"ten:anh cau"}),
        ("nhà chị Nhã có bé sốt", {"ten:chi nha"}),
        ("Nha anh Minh thon My Lam", {"ten:anh minh"}),
        ("Nha anh Thanh thon My Lam", {"ten:anh thanh"}),
        ("nha ong Ba o cuoi thon", {"ten:ong ba"}),
        ("nhà bà Nguyễn Thị Năm", {"ten:ba nguyen thi nam"}),
        ("Nhà ông Ba Lành thôn Mỹ Xuân", {"ten:ong ba lanh"}),
        # Tên theo thứ viết thường
        ("nhà ông tư thôn cảnh tịnh", {"ten:ong tu"}),
        ("dì bảy ở thôn phước mỹ gọi khóc", {"ten:di bay"}),
        ("cô út với hai đứa nhỏ", {"ten:co ut"}),
        ("bà mười, chân yếu", {"ten:ba muoi"}),
        ("nha ong tu thon phu nhieu", {"ten:ong tu"}),
        ("nha chu sau o thon phuoc thanh", {"ten:chu sau"}),
        ("nha ba nam thon my lam", {"ten:ba nam"}),
        ("nha ba 6 o thon My Dien", {"ten:ba sau"}),
        # Tên khác viết thường: chỉ trong khung "nhà + danh xưng + tên + từ chỉ nơi"
        ("nhà anh dũng thôn phú nhiêu", {"ten:anh dung"}),
        ("nhà chị thắm ở thôn mỹ điền", {"ten:chi tham"}),
        # Viết hoa mọi chữ
        ("Nhà Ông Tư Thôn Phú Hữu Nước Ngập Nhiều Lắm", {"ten:ong tu"}),
    ],
)
def test_names_that_look_like_ordinary_words(text, want):
    assert _names(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "bà năm mươi tuổi", "bà năm nay 80 tuổi", "ông bảy mươi hai", "bà tám chục tuổi", "bà hai chân yếu",
        "cô hai con nhỏ", "hai ông ba bà", "2 ông tư tưởng", "ông ba tôi", "anh hai em kẹt trên mái", "bà tám chuyện",
        "Nhà Bà Nội Em Ở Thôn Phú Hữu Bị Ngập", "Ông Bà ngoại em", "ông Xã em đi vắng", "Bà Con ơi", "Anh Em mình", "Bác Sĩ ơi",
        "ông Mình", "nhà ông bà ở thôn phú hữu", "nhà bà nội thôn phú hữu", "nhà ông trưởng thôn", "nhà cô giáo ở thôn",
        "nhà bà cụ thôn trên", "nhà ông ngập, thôn dưới cũng ngập",
        # Không dấu: "ông bà", "nhà có ba", "bà nằm", "nhà bà bay mất mái"
        "nha ong ba thon phu huu", "Ong Ba ngoai em o thon My Xuan", "nha co ba nguoi", "nha co hai thon bi ngap nguoi",
        "nha ba nam liet giuong", "nha ba bay mai", "nha chu nha thon", "nha ba ma o thon Phu Huu", "nha chi 4 nguoi",
        "Nha Ong Ba Thon Phu Huu Nuoc Ngap", "bà 85 tuổi", "ong tu di mat roi",
        # Viết hoa mọi chữ: chữ hoa không báo tên
        "Nhà Bà Yếu Lắm Cần Ghe Vô Chở Gấp", "Nhà Cô Tám Chục Tuổi Thôn Phú Hữu Kẹt",
    ],
)  # fmt: skip
def test_ordinary_words_after_a_title_are_not_names(text):
    assert _names(text) == set()


def test_a_name_stops_before_the_commune_written_right_after_it():
    assert _names("nha ba Lan Hoa Thinh", frozenset({"hoa thinh"})) == {"ten:ba lan"}


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("nhà em sát vách nhà chị Hoa", set()),
        ("Nhà em ở gần nhà ông Tư", set()),
        ("Có ai gần nhà bà Sáu không", {"ten:ba sau"}),
        ("Tôi ở đối diện nhà anh Phước, thấy ảnh trên mái", {"ten:anh phuoc"}),
        ("Báo giùm nhà hàng xóm là nhà chị Hoa", {"ten:chi hoa"}),
    ],
)
def test_a_neighbour_named_only_to_give_directions_is_not_in_the_household(text, want):
    assert _names(text) == want


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("ong tu", "ba tu", True),
        ("ong t", "ong tu", True),
        ("ong nguyen van tu", "ong tu", True),
        ("ong ba lanh", "ong ba", True),
        ("ong ba lanh", "ong lanh", True),
        ("ong ba lanh", "ong ba duc", False),
        ("ong ba lanh", "ong tu lanh", False),
        ("ong tu", "ong ba", False),
        ("ong tu", "ong ba lanh", False),
        ("anh minh", "anh thanh", False),
    ],
)
def test_two_ways_of_calling_one_person(a, b, same):
    assert same_person(a, b) is same
    assert same_person(b, a) is same

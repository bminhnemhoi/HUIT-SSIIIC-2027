"""Số nhà trong lời người báo (fusion/house_number.py): đọc đúng cách viết thường gặp, không đọc nhầm số khác, so hai số."""

import pytest

from cuunan.fusion.house_number import house_conflict, house_keys, same_house
from cuunan.fusion.reasons import ReasonCode


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("Số nhà 14 thôn Phú Hữu", {"nha:14"}),
        ("nhà số 14, nước ngập", {"nha:14"}),
        ("so nha: 14", {"nha:14"}),
        ("nha e sn14 to 3", {"nha:14"}),
        ("14 đường Nguyễn Huệ", {"nha:14", "duong:nguyen hue"}),
        ("Nhà 52 Nguyễn Huệ, phường Tuy Hòa", {"nha:52", "duong:nguyen hue"}),
        ("em ở số 40 nguyễn huệ, phường tuy hòa", {"nha:40", "duong:nguyen hue"}),
        ("số 9, thôn Mỹ Xuân", {"nha:9"}),
        ("Nhà 45A đường Lý Thường Kiệt", {"nha:45a", "duong:ly thuong kiet"}),
        ("45a ly thuong kiet phuong tuy hoa", {"nha:45a", "duong:ly thuong kiet"}),
        ("Nhà 14/2 bị ngập", {"nha:14/2", "hem:14"}),
        ("Hẻm 12/3 Lê Lợi", {"nha:12/3", "hem:12", "duong:le loi"}),
        ("27/4 le loi phuong tuy hoa", {"nha:27/4", "hem:27", "duong:le loi"}),
        ("trong ngõ 5 thôn Mỹ Lâm", {"hem:5"}),
        ("kiet 41 duong Hung Vuong", {"hem:41", "duong:hung vuong"}),
        ("K41/5 Trần Phú", {"nha:41/5", "hem:41", "duong:tran phu"}),
        ("Nhà số 5 hẻm 20 đường Trần Phú", {"nha:20/5", "hem:20", "duong:tran phu"}),
        ("Hẻm 20 Trần Phú, nhà số 5", {"nha:20/5", "hem:20", "duong:tran phu"}),
        ("số 7 ngách 3 ngõ 12", {"nha:12/3/7", "hem:12/3"}),
        ("lô B3 khu tái định cư", {"nha:lo b3"}),
        ("lo B-3 khu tai dinh cu", {"nha:lo b3"}),
        ("Lô 12 khu tái định cư", {"nha:lo 12"}),
        ("Phòng 5 dãy trọ sau chợ", {"nha:phong 5"}),
        ("căn hộ 502 chung cư", {"nha:phong 502"}),
        ("kiet 5 duong Bach Dang", {"hem:5", "duong:bach dang"}),
        ("Nhà số 14, Nguyễn Văn Tư, thôn Phú Hữu", {"nha:14"}),
        ("số 14 đường 3/2", {"nha:14", "duong:3/2"}),
        ("số 8 đường số 5", {"nha:8", "duong:so 5"}),
    ],
)
def test_house_numbers_in_their_usual_forms(text, want):
    assert house_keys(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "thôn 14 xã Hòa Thịnh",
        "tổ 5 thôn Phú Hữu, tổ số 4",
        "nhà 4 người, 2 cháu nhỏ",
        "nha 5ng ket tren gac",
        "nhà 3 tầng, nhà 2 mẹ con",
        "bà 85 tuổi, cháu 9 tháng",
        "gọi số 114 thôn nào cũng bận",
        "quốc lộ 1 đường Nguyễn Huệ ngập",
        "km 14 đường Hồ Chí Minh sạt lở",
        "đường 3/2 ngập, ngày 14/2 đường Lê Lợi cũng ngập",
        "chiều 19/11 đường Nguyễn Huệ ngập",
        "bão số 13 thôn Phú Hữu tan hoang",
        "cả 2 đường Nguyễn Huệ và Lê Lợi đều ngập",
        "nước ngập 1,5 mét, cách nhà số 6 chừng 200m",
        "ngập 1/2 nhà, nhà 1/2 chìm trong nước",
        "nhà em cạnh nhà số 6, đối diện số 20 Nguyễn Huệ",
        "lo 3 đứa nhỏ, lo quá",
        "phòng 2 người, văn phòng 5",
        "cần 5 người khiêng",
        "KP2 phường Phú Lâm",
        "còn 5% pin",
        "nước lên tới cổ rồi",
    ],
)
def test_other_numbers_are_not_house_numbers(text):
    assert house_keys(text) == set()


def test_a_bare_number_counts_only_at_the_start_of_the_address_box():
    assert house_keys("9, thôn Mỹ Xuân", address_box=True) == {"nha:9"}
    assert house_keys("9, thôn Mỹ Xuân") == set()


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("nhà số 6", "nhà số 14"),
        ("hẻm 12/3 Lê Lợi", "hẻm 12/7 Lê Lợi"),
        ("ngõ 5", "ngõ 9"),
        ("hẻm 20", "27/4 Lê Lợi"),
        ("nhà 45A", "nhà 45C"),
        ("nhà số 14", "nhà 14/2"),
        ("lô B3", "lô B11"),
        ("lô B3 nhà số 5", "lô B3 nhà số 8"),
        ("phòng 5", "phòng 8"),
    ],
)
def test_two_numbers_are_two_houses(a, b):
    why = house_conflict(house_keys(a), house_keys(b))
    assert why is not None
    assert "khác số nhà" in why
    assert why.codes == (ReasonCode.KHAC_SO_NHA,)
    assert not same_house(house_keys(a), house_keys(b))


def test_the_same_number_on_two_streets_is_two_houses_and_the_reason_names_no_street():
    a, b = house_keys("14 đường Bà Triệu"), house_keys("14 đường Trần Phú")
    why = house_conflict(a, b)
    assert why == "khác tên đường ở hai địa chỉ"
    assert why.codes == (ReasonCode.KHAC_DUONG,)
    assert not same_house(a, b)


@pytest.mark.parametrize(
    ("a", "b", "shown"),
    [
        ("Số nhà 14 đường Nguyễn Trãi", "14 Nguyễn Trãi", {"số nhà 14"}),
        ("Hẻm 27/4 Lê Lợi", "27/4 le loi", {"số nhà 27/4"}),
        ("Nhà số 5 hẻm 20", "20/5 Trần Phú", {"số nhà 20/5"}),
        ("Lô C5", "lo c5", {"lô c5"}),
        ("nhà số 6 và nhà số 8 đều ngập", "nhà số 8", {"số nhà 8"}),
    ],
)
def test_one_house_written_two_ways(a, b, shown):
    assert house_conflict(house_keys(a), house_keys(b)) is None
    assert same_house(house_keys(a), house_keys(b)) == shown


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("nhà số 45", "nhà 45A"),  # bỏ chữ cái
        ("nhà số 5", "20/5 Trần Phú"),  # bỏ số hẻm
        ("trong hẻm 20", "20/5 Trần Phú"),  # chỉ nêu hẻm
        ("hẻm 12", "nhà số 14"),
        ("lô B3", "nhà số 14"),
        ("nhà số 6", "nước lên nhanh"),
    ],
)
def test_numbers_that_cannot_be_compared_say_nothing(a, b):
    assert house_conflict(house_keys(a), house_keys(b)) is None
    assert not same_house(house_keys(a), house_keys(b))

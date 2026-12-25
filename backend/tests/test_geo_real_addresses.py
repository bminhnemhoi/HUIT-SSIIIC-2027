"""F08: những kiểu sai thấy khi chạy bộ giải trên địa chỉ THẬT (thẻ ``addr:*`` của OpenStreetMap, 23/12/2026).

Mỗi địa chỉ dưới đây chỉ giữ tên đơn vị hành chính và tên thôn, không có tên người hay số nhà. Đáp án là xã, phường mới
có ranh giới chính thức chứa đúng tọa độ của địa điểm đó, nên không phụ thuộc bộ giải hay thư viện đang kiểm.
Chỉ dùng địa chỉ ở các tỉnh phát triển (``eval/geo/README.md``); phần giữ riêng không được mở ra để sửa quy tắc.
"""

from functools import lru_cache

import pytest

from cuunan.domain.enums import LocationResolution as R
from cuunan.geo import AdminResolver, locate
from cuunan.nlp.hamlet import hamlet_tokens


@lru_cache(maxsize=8)
def _resolver(province: str) -> AdminResolver:
    return AdminResolver([province])


def _code(province: str, text: str) -> str | None:
    return locate(text, _resolver(province)).commune_code


# ---- tên khớp nhưng ở huyện khác


@pytest.mark.parametrize(
    ("province", "text", "code", "was"),
    [
        # Các phường này đã nhập vào phường khác năm 2024 nên danh bạ không còn tên, mà tỉnh lại có xã trùng tên.
        (
            "Khánh Hòa",
            "Phường Phước Tân, Thành phố Nha Trang, Tỉnh Khánh Hòa",
            "22366",
            "Xã Bác Ái Tây (Ninh Thuận cũ), cách 60 km",
        ),
        (
            "Khánh Hòa",
            "Phường Vạn Thắng, Thành phố Nha Trang, Tỉnh Khánh Hòa",
            "22366",
            "Xã Vạn Thắng (Vạn Ninh cũ)",
        ),
        (
            "Khánh Hòa",
            "Phường Thanh Sơn, Thành phố Phan Rang-Tháp Chàm, Tỉnh Ninh Thuận",
            "22759",
            "Xã Tây Khánh Sơn",
        ),
        (
            "Nghệ An",
            "Phường Hồng Sơn, Thành phố Vinh, Tỉnh Nghệ An",
            "16690",
            "Xã Lương Sơn (Đô Lương cũ)",
        ),
    ],
)
def test_same_name_in_another_district_loses_to_the_named_city(province, text, code, was):
    assert _code(province, text) == code, was


@pytest.mark.parametrize(
    ("province", "text", "was"),
    [
        (
            "Lâm Đồng",
            "Tân Thành, Lâm Đồng",
            "xã Tân Thành mới (Bình Thuận cũ) hay xã Tân Thành cũ (Đức Trọng)",
        ),
        ("Gia Lai", "Ngô Mây, Bình Định", "phường ở Quy Nhơn hay thị trấn ở Phù Cát"),
        ("Hồ Chí Minh", "Phú Mỹ, Hồ Chí Minh", "Quận 7 hay Bà Rịa - Vũng Tàu cũ"),
    ],
)
def test_two_far_apart_communes_with_one_name_are_not_guessed(province, text, was):
    assert _code(province, text) is None, was


def test_a_hamlet_named_like_a_commune_is_a_hamlet():
    """Từng ra Xã Vĩnh Công (Long An cũ), cách 60 km, vì ở đó có xã Hòa Phú cũ."""
    assert _code("Tây Ninh", "Kp Hòa Phú, Trảng Bàng, Tây Ninh") is None
    assert _code("Đắk Lắk", "thôn Phú Hòa 1 xã Hòa Thịnh") == "22276"


@pytest.mark.parametrize(
    ("text", "code"),
    [
        # Người dân hay ghi "Tuy Hòa" cho cả vùng (huyện Tuy Hòa cũ tách thành Đông Hòa và Tây Hòa năm 2005): tên xã
        # đúng loại đơn vị và không trùng ở đâu khác thì vẫn nhận.
        ("xã Hòa Thịnh, TP Tuy Hòa, Phú Yên", "22276"),
        ("Hòa Thịnh, Tuy Hòa, Phú Yên", "22276"),
        ("xã An Ninh Đông, Tuy Hòa", "22120"),
    ],
)
def test_a_loosely_named_district_does_not_lose_a_unique_commune(text, code):
    assert _code("Đắk Lắk", text) == code


# ---- xã mới lấy tên huyện cũ: "ấp X, <tên huyện>, <tỉnh>" gần như luôn nói về huyện (đúng xã 42/122 lần trên tập phát triển)


@pytest.mark.parametrize(
    ("province", "text", "truth"),
    [
        ("Đồng Nai", "ấp Bến Đình, Nhơn Trạch, Đồng Nai", "Xã Đại Phước"),
        ("Đồng Nai", "Giồng Sắn, Nhơn Trạch, Đồng Nai", "Xã Đại Phước"),
        ("Lâm Đồng", "thôn Quảng Lạc, Đơn Dương, Lâm Đồng", "Xã D'Ran"),
        ("Đắk Lắk", "thôn 5, Ea Kar, Đắk Lắk", "không rõ xã nào của huyện Ea Kar cũ"),
        ("Đắk Lắk", "thon 5 Ea Kar Dak Lak", "không dấu, không dấu phẩy"),
    ],
)
def test_old_district_name_after_a_hamlet_is_not_the_new_commune(province, text, truth):
    assert _code(province, text) is None, truth


@pytest.mark.parametrize(
    ("province", "text", "code"),
    [
        ("Đắk Lắk", "nhà ở Ea Kar nước lên", "24373"),  # chỉ nêu một tên: vẫn nhận là xã mới
        ("Đắk Lắk", "thôn 5, xã Ea Kar, Đắk Lắk", "24373"),  # có chữ "xã": là xã mới
        ("Đồng Nai", "ấp Bến Đình, xã Nhơn Trạch, Đồng Nai", "26485"),
    ],
)
def test_the_new_commune_is_still_found_when_named_as_a_commune(province, text, code):
    assert _code(province, text) == code


# ---- tên đường mang tên người, và dấu do chính người gửi gõ


@pytest.mark.parametrize(
    ("text", "code"),
    [
        # Từng ra Xã Tuy An Bắc, cách 130 km: "Chí Thanh" bỏ dấu thành "Chí Thạnh" (thị trấn cũ của Tuy An)
        ("Đường Nguyễn Chí Thanh, Tân An, Đắk Lắk", "24163"),
        ("duong Nguyen Chi Thanh, phuong Tan An, Buon Ma Thuot", "24163"),
        ("số 5 Nguyễn Chí Thanh, phường Tân An", "24163"),
        # Gõ sai dấu mà không còn tên nào khác khớp thì vẫn nhận
        ("Chí Thanh, Tuy An, Phú Yên", "22114"),
        ("nhà ở xã Hòa Thinh, Tây Hòa", "22276"),
        ("xã Hoà Thịnh, Tây Hoà, Phú Yên", "22276"),  # kiểu đặt dấu cũ
    ],
)
def test_street_names_and_accents(text, code):
    assert _code("Đắk Lắk", text) == code


# ---- "Buôn Ma Thuột" không phải một buôn; "buồn", "áp thấp", "lắng" không phải tên thôn


@pytest.mark.parametrize(
    "text",
    [
        "phường Tân An, Buôn Ma Thuột nước ngập",
        "phuong Tan An, Buon Ma Thuot nuoc ngap",
        "buồn quá, nhà ở xã Hòa Thịnh ngập hết rồi",
        "buon qua, nha o xa Hoa Thinh ngap het roi",
        "áp thấp nhiệt đới vào, xã Hòa Thịnh ngập",
        "mọi người lắng nghe, xã Hòa Thịnh đang ngập",
        "hàng xóm xã Hòa Thịnh đang giúp",
    ],
)
def test_words_that_only_look_like_a_hamlet(text):
    """Trước đây các câu này thành cấp thôn, tức "đủ để điều đội", dù chỉ biết xã: đội sẽ tới tâm xã."""
    loc = locate(text, _resolver("Đắk Lắk"))
    assert loc.commune_code is not None
    assert loc.resolution == R.XA
    assert not loc.usable


@pytest.mark.parametrize(
    "text",
    [
        "buôn Ako Dhong, phường Tân An, Buôn Ma Thuột",
        "thon 3 xa Hoa Thinh",
        "thôn Mỹ Điền, xã Hòa Thịnh",
        "KP3 phường Phú Lâm",  # viết liền
        "kp.4 Hòa Hiệp Trung",
        "tổ dân phố 5 phường Tân An",
        "TDP 5 phường Tân An",
    ],
)
def test_real_hamlets_are_still_hamlet_level(text):
    assert locate(text, _resolver("Đắk Lắk")).resolution == R.THON_TO


def test_marker_words_follow_the_accents_the_sender_typed():
    def texts(s):
        return [t.text for t in hamlet_tokens(s)]

    assert texts("buồn quá trời ơi") == []
    assert texts("buon qua troi oi") == []
    assert texts("Buôn Triết ngập rồi") == ["Triết"]
    assert texts("KP3 Phú Lâm") == ["Khu phố 3"]
    assert texts("TDP 12") == ["Tổ dân phố 12"]
    assert texts("khóm 4 phường 2") == ["Khóm 4"]


# ---- dấu câu là ranh giới của tên


@pytest.mark.parametrize(
    ("province", "text", "code"),
    [
        # "Bình, Thành" từng ghép thành huyện Bình Thạnh, "Đắk Lắk" từng nêu huyện Lắk
        ("Hồ Chí Minh", "Phường 5, Quận Tân Bình, Thành phố Hồ Chí Minh", "26968"),
        ("Đắk Lắk", "xã Hòa Thịnh, Đắk Lắk", "22276"),
        ("Đắk Lắk", "thôn 3, xã Hòa Thịnh, Tây Hòa, Đắk Lắk", "22276"),
        ("Hồ Chí Minh", "P.2, Q.3, TP.HCM", "27154"),  # "P.2, Q.3" là phường 2 quận 3
        ("Hồ Chí Minh", "phường 2 quận 3", "27154"),
    ],
)
def test_names_stop_at_punctuation(province, text, code):
    assert _code(province, text) == code


@pytest.mark.parametrize(
    ("province", "text", "code"),
    [
        # "7 giờ tối ở Nghĩa Dũng" từng bị đọc thành số nhà + tên đường; "sông Trà" là con sông, không phải xã Sông Trà
        ("Quảng Ngãi", "từ 7 giờ tối ở Nghĩa Dũng, nước sông Trà lên nhanh", "21034"),
        ("Quảng Ngãi", "xã Sông Trà, Hiệp Đức", None),  # xã này thuộc Quảng Nam cũ, ngoài địa bàn
    ],
)
def test_time_of_day_and_river_names_are_not_addresses(province, text, code):
    assert _code(province, text) == code


# ---- đơn vị đã nhập đi trước 1/7/2025 mà người dân vẫn gọi


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Phường Thắng Lợi, Thành phố Buôn Ma Thuột, Tỉnh Đắk Lắk", "24133"),
        ("phuong thang loi buon ma thuot", "24133"),
        ("Phường 3, Tuy Hòa", "22015"),
        ("xã An Hải, Tuy An, Phú Yên", "22147"),
        ("An Hải, Tuy An", "22147"),
        ("Hòa Tân, Krông Bông", "24454"),
        ("xã Hòa Tân Krông Bông", "24454"),  # không dấu phẩy
        ("xã Ea Blang, Buôn Hồ", "24328"),
    ],
)
def test_units_merged_away_before_2025_lead_to_the_present_commune(text, code):
    assert _code("Đắk Lắk", text) == code


@pytest.mark.parametrize(
    "text",
    [
        "nhà em ở An Hải nước lên",  # tên trơn của đơn vị đã bỏ từ lâu, không nêu huyện: hỏi lại
        "Bình Ngọc ngập rồi",
    ],
)
def test_a_bare_former_name_without_its_district_is_not_enough(text):
    assert _code("Đắk Lắk", text) is None


def test_a_district_merged_away_still_names_its_communes():
    """Huyện Nam Đông nhập vào Phú Lộc từ 1/1/2025, tên huyện vẫn đi kèm tên xã trong tin."""
    assert _code("Huế", "xã Hương Phú, huyện Nam Đông") == "20161"
    assert _code("Huế", "Huong Phu, Nam Dong") == "20161"


def test_search_box_offers_the_commune_that_took_over():
    hits = _resolver("Đắk Lắk").search("An Hải")
    assert [(h.ward_code, h.label) for h in hits[:1]] == [("22147", "Xã An Hòa Hải (cũ)")]
    assert _resolver("Đắk Lắk").lookup(hits[0].ref) is not None


# ---- hai tên cùng khớp: danh bạ không phân xử được thì thư viện cũng không được chọn hộ


def test_a_tie_is_not_broken_by_the_library():
    resolver = _resolver("Lâm Đồng")
    match = resolver.resolve("Tân Thành, Lâm Đồng")
    assert match is None or match.score < 1.0

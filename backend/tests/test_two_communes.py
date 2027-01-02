"""Tin nêu hai xã: xã của người báo hay của đội cứu hộ, và xã của người gặp nạn (F08). Đội phải tới xã của người gặp nạn, và
người trực phải thấy tin còn nêu xã khác. Dữ liệu tổng hợp."""

import pytest

from cuunan.domain.enums import Channel


def _place(center, text: str):
    r = center.ingest(text, Channel.SMS, phone="0900000356")
    return center.store.incidents[r.incident_id].location


@pytest.mark.parametrize(
    ("text", "commune", "other"),
    [
        ("Tôi ở xã Hòa Mỹ, nhà chị tôi ở xã Sơn Thành kẹt trên mái, nước lên", "Sơn Thành", "Hòa Mỹ"),
        ("Em đang ở xã Hòa Mỹ, ba mẹ em ở xã Hòa Thịnh kẹt trên mái", "Hòa Thịnh", "Hòa Mỹ"),
        ("em dang o xa hoa my, ba me em o xa hoa thinh ket tren mai", "Hòa Thịnh", "Hòa Mỹ"),
        (
            "Đội cứu hộ đang ở xã Hòa Mỹ chưa qua được, nhà em ở xã Hòa Thịnh kẹt trên mái",
            "Hòa Thịnh",
            "Hòa Mỹ",
        ),
        ("Kẹt trên mái ở Hòa Thịnh, xã bên Hòa Mỹ có ghe mà chưa qua", "Hòa Thịnh", "Hòa Mỹ"),
        ("Ba mẹ em kẹt trên mái ở xã Hòa Thịnh, em ở xã Hòa Mỹ không về được", "Hòa Thịnh", "Hòa Mỹ"),
    ],
)
def test_the_commune_of_the_people_in_danger_wins_and_the_other_is_shown(center, text, commune, other):
    loc = _place(center, text)
    assert loc.commune_name is not None
    assert commune in loc.commune_name
    assert loc.doubt_vi is not None
    assert commune in loc.doubt_vi
    assert other in loc.doubt_vi
    assert loc.confidence <= 0.5
    if "Hòa" in text:
        assert commune in (loc.raw_text or "")  # người trực đọc tên xã đúng như người gửi gõ


def test_two_communes_with_no_clue_say_so(center):
    loc = _place(center, "Xã Hòa Mỹ và xã Hòa Thịnh đều ngập, xin cứu trợ")
    assert loc.doubt_vi is not None
    assert "Hòa Mỹ" in loc.doubt_vi
    assert "Hòa Thịnh" in loc.doubt_vi


@pytest.mark.parametrize(
    "text",
    [
        "4 người kẹt trên mái, xã Hòa Thịnh, huyện Tây Hòa",
        "4 người kẹt trên mái, phường Phú Lâm, TP Tuy Hòa",
        "Cả nhà đã qua nhà văn hóa thôn, xã Hòa Thịnh, đất sau nhà sạt lở",
        "Xã Hòa Thịnh, 4 người kẹt trên mái, ai ở Hòa Thịnh có ghe tới giúp",
        "4 người kẹt trên mái ở Hòa Đồng, giờ là xã Hòa Thịnh",  # tên cũ và tên mới của một nơi
        "4 người kẹt trên mái, xã Hòa Tân Đông cũ, nay là phường Đông Hòa",
        "4 người kẹt trên mái ở Ea Tam, giờ là phường Ea Kao",  # tỉnh này có hai xã cũ tên Ea Tam
    ],
)
def test_one_commune_has_no_two_commune_note(center, text):
    loc = _place(center, text)
    assert "gọi lại để hỏi chỗ cần cứu" not in (loc.doubt_vi or "")


@pytest.mark.parametrize(
    "text",
    [
        "Xã Hòa Phú an toàn rồi, xã Hòa Thịnh còn 2 người kẹt trên mái",
        "Xã Hòa Phú nước rút hết rồi, xã Hòa Thịnh thì còn ngập tới mái",
        "Em ở xã Hòa Phú nước cũng ngập, xã Hòa Thịnh có 3 người kẹt trên mái",
        "Đội ca nô xã Hòa Phú ơi, xã Hòa Thịnh cần giúp gấp",
        "Cả nhà em chạy từ xã Hòa Phú sang xã Hòa Thịnh rồi, giờ nước ngập ở đây luôn",
    ],
)
def test_the_safe_or_left_commune_is_not_the_place_in_need(center, text):
    r = center.ingest(text, Channel.WEB)
    loc = center.incident(r.incident_id).location
    assert loc.commune_name == "Xã Hòa Thịnh"
    assert "gọi lại" in loc.doubt_vi


def test_a_flooded_road_between_two_communes_picks_neither(center):
    r = center.ingest("Đường từ xã Hòa Phú đến xã Hòa Thịnh ngập sâu, xe không qua được", Channel.WEB)
    assert center.incident(r.incident_id).location.commune_name is None

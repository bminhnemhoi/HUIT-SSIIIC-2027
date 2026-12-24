"""F20 T042, T045 (AC-F20-20): số điện thoại đọc bằng lời được che như số viết. Mọi số đều là số giả 0900000xxx."""

import pytest

from cuunan.nlp.normalize import PiiVault, redact_phones
from cuunan.nlp.spoken_numbers import digits_from_speech

PHONE_VI = "không chín không không không không không bốn năm sáu"


def masked(text: str) -> tuple[str, list[str | None]]:
    vault = PiiVault()
    out, refs = redact_phones(digits_from_speech(text), vault)
    return out, [vault.reveal(r) for r in refs]


def test_spoken_phone_is_masked():
    out, phones = masked(f"số tui là {PHONE_VI}, nhà có ba người ở trên mái")
    assert out == "số tui là [SĐT], nhà có ba người ở trên mái"
    assert phones == ["0900000456"]


@pytest.mark.parametrize(
    "said",
    [
        "không chín không, không không không, không bốn năm sáu",  # ngắt nhịp
        "Không chín không. Không không không. Không bốn năm sáu",
        "không chín không... không không không… không bốn năm sáu",  # ngập ngừng
        "không chín không không không không không tư lăm sáu",
        "0 chín không không không không không bốn năm 6",  # bộ nhận dạng viết lẫn chữ và số
        "09 không không không không không 456",
        "tám bốn chín không không không không không bốn năm sáu",  # mã nước
        "chín không không không không không bốn năm sáu",  # mất tiếng "không" đầu số
    ],
)
def test_ways_to_say_the_same_number(said):
    assert masked(f"gọi {said} nghe") == ("gọi [SĐT] nghe", ["0900000456"])


def test_words_next_to_the_number_are_kept():
    """Chữ số nói liền trước hay sau số điện thoại là chuyện khác: số người không được nhập vào số điện thoại."""
    assert masked(f"{PHONE_VI} ba người trên mái") == ("[SĐT] ba người trên mái", ["0900000456"])
    assert masked(f"nghe được không {PHONE_VI}") == ("nghe được không [SĐT]", ["0900000456"])
    assert masked(f"nhà năm, {PHONE_VI}") == ("nhà năm, [SĐT]", ["0900000456"])
    assert masked(f"{PHONE_VI} {PHONE_VI}") == ("[SĐT] [SĐT]", ["0900000456"] * 2)


def test_spoken_landline_is_masked():
    out, phones = masked("nhà tui số không hai năm bảy ba tám hai ba bốn năm sáu nghe")
    assert out == "nhà tui số [SĐT] nghe"
    assert phones == ["02573823456"]


@pytest.mark.parametrize(
    "text",
    [
        "nhà có ba người, bà già tám mươi tuổi",
        "Năm... à không, sáu người!",
        "13.0455, 109.2334 năm người",
        "lúc 5 giờ 30, ngày 19/11/2025 nước lên hai mét",
        "một hai ba bốn năm sáu bảy tám",  # tám chữ số: không phải số điện thoại
        "không, không, không ai bị thương",
        "TĐV: có ai bị thương không\nNG: không chín người đều khỏe",
        "xã 22276, thôn 3, đội 5, tổ 7",
        "0900 000 456",  # số viết đã có redact_phones lo
        "",
    ],
)
def test_everything_else_is_unchanged(text):
    assert digits_from_speech(text) == text


@pytest.mark.parametrize("second", ["NG: ", ""])
def test_number_is_not_joined_across_turns(second):
    text = f"không chín không không không\n{second}không không bốn năm sáu"
    assert digits_from_speech(text) == text

import unicodedata

import pytest

from cuunan.nlp.normalize import (
    PiiVault,
    fold,
    has_diacritics,
    looks_like_phone,
    normalize_for_match,
    phone_hash,
    redact_phones,
    strip_invisible,
)


def test_fold_removes_marks_and_d():
    assert fold("Đắk Lắk  Hòa Thịnh") == "dak lak hoa thinh"


def test_fold_drops_invisible_format_characters():
    """Dán từ Zalo/Facebook hay kèm dấu cách độ rộng 0 giữa từ ("k" + U+200B + "ẹt"): phải gấp thành "ket"."""
    assert fold("k\u200bẹt trên m\u2060ái\ufeff, gạch\u00adnối") == "ket tren mai, gachnoi"


def test_strip_invisible_drops_ignorable_characters_but_keeps_vietnamese_marks():
    """Bộ chọn biến thể, dấu nối tổ hợp, ký tự lấp chỗ tiếng Hàn bị bỏ; dấu thanh tiếng Việt (kể cả dạng tổ hợp NFD do
    bộ gõ "Unicode tổ hợp" sinh ra) phải giữ nguyên."""
    assert strip_invisible("0900\u034f000\ufe0f123\u3164 \U000e0100nha") == "0900000123 nha"
    for text in (
        "Cứu với Hòa Thịnh, nước tới cổ",
        unicodedata.normalize("NFD", "Cứu với Hòa Thịnh, nước tới cổ"),
    ):
        assert strip_invisible(text) == text


def test_teencode_expansion():
    assert (
        normalize_for_match("ko lien lac dc, mn oi cuu e voi")
        == "khong lien lac duoc moi nguoi oi cuu em voi"
    )


def test_has_diacritics():
    assert has_diacritics("nước lên")
    assert not has_diacritics("nuoc len")


@pytest.mark.parametrize(
    "raw",
    ["0900000123", "0900 000 123", "0900.000.123", "+84 900 000 123", "84900000123"],
)
def test_phone_redaction_formats(raw):
    vault = PiiVault()
    text, refs = redact_phones(f"goi em {raw} nhe", vault)
    assert "[SĐT]" in text
    assert "000" not in text.replace("[SĐT]", "")
    assert vault.reveal(refs[0]) == "0900000123"


def test_same_phone_same_ref_for_dedup():
    assert phone_hash("0900000123") == phone_hash("+84 900 000 123")
    assert phone_hash("0900000123") == phone_hash("0084 900 000 123")  # tiền tố quốc tế 00


@pytest.mark.parametrize(
    ("raw", "ok"),
    [
        ("0900000123", True),
        ("+84 900 000 123", True),
        ("0084 900 000 123", True),
        ("+44 20 7946 0000", True),  # số nước ngoài, dải Ofcom dành cho phim ảnh
        ("không có", False),
        ("0", False),
        ("-", False),
        ("123", False),
    ],
)
def test_phone_field_shape(raw, ok):
    """Chỉ loại ô SĐT rác; số dạng quốc tế (00, +, số nước ngoài tới 15 chữ số theo E.164) vẫn là số liên lạc."""
    assert looks_like_phone(raw) is ok


def test_numbers_that_are_not_phones_are_kept():
    vault = PiiVault()
    text, refs = redact_phones("nha co 5 nguoi, ba 85 tuoi, nuoc cao 1.5m", vault)
    assert refs == []
    assert "85 tuoi" in text

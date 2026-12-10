import pytest

from cuunan.nlp.normalize import (
    PiiVault,
    fold,
    has_diacritics,
    normalize_for_match,
    phone_hash,
    redact_phones,
)


def test_fold_removes_marks_and_d():
    assert fold("Đắk Lắk  Hòa Thịnh") == "dak lak hoa thinh"


def test_fold_drops_invisible_format_characters():
    """Dán từ Zalo/Facebook hay kèm dấu cách độ rộng 0 giữa từ ("k" + U+200B + "ẹt"): phải gấp thành "ket"."""
    assert fold("k\u200bẹt trên m\u2060ái\ufeff, gạch\u00adnối") == "ket tren mai, gachnoi"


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


def test_numbers_that_are_not_phones_are_kept():
    vault = PiiVault()
    text, refs = redact_phones("nha co 5 nguoi, ba 85 tuoi, nuoc cao 1.5m", vault)
    assert refs == []
    assert "85 tuoi" in text

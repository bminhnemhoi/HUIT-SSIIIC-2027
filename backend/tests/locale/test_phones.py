"""F43 T066 (AC-F43-17), phần số nước ngoài: người thân ở nước ngoài nhắn hộ là chuyện thường, số của họ phải bị che như
số trong nước, ở cổng tiếp nhận, trong nhật ký và trước mô hình đám mây.

Mọi số là số tổng hợp: ``+62 812 0000 0000`` là dải không cấp (specs/043 quickstart), ``+44 7700 900xxx`` và
``+1 202 555 01xx`` là dải dành cho phim ảnh; số Việt Nam chỉ dùng 0900000xxx.
"""

from __future__ import annotations

import pytest

from cuunan.ledger.redact import redact_free_text
from cuunan.nlp.normalize import PiiVault, fingerprint, phone_hash, redact_phones
from cuunan.policy.pii_patterns import has_phone_or_email
from cuunan.service.console_detail import mask_phones

FOREIGN = [
    ("+62 812 0000 0000", "+6281200000000"),
    ("0062 812 0000 0000", "+6281200000000"),
    ("(+62) 812-0000-0000", "+6281200000000"),
    ("+62.812.0000.0000", "+6281200000000"),
    ("+66 80 000 0001", "+66800000001"),
    ("+66 080 000 0001", "+66800000001"),  # số 0 trung kế không gọi được từ nước ngoài
    ("+856 20 0000 0001", "+8562000000001"),
    ("00856 20 0000 0001", "+8562000000001"),
    ("+855 12 000 001", "+85512000001"),
    ("+65 9000 0001", "+6590000001"),
    ("006590000001", "+6590000001"),
    ("+44 7700 900123", "+447700900123"),
    ("+44 (0)7700 900123", "+447700900123"),
    ("0044 7700 900 123", "+447700900123"),
    ("+1 (202) 555-0123", "+12025550123"),
    ("+33 6 00 00 00 01", "+33600000001"),
]


@pytest.mark.parametrize(("typed", "kept"), FOREIGN)
def test_foreign_number_redacted(typed, kept):
    """Số bị che trọn, phần còn lại của câu giữ nguyên, và bàn trực vẫn có số để gọi lại, gọi được từ Việt Nam."""
    vault = PiiVault()
    text, refs = redact_phones(f"em trai ở nước ngoài, sdt {typed}, nhà có 5 người kẹt", vault)
    assert text == "em trai ở nước ngoài, sdt [SĐT], nhà có 5 người kẹt"
    assert [vault.reveal(r) for r in refs] == [kept]


@pytest.mark.parametrize(("typed", "_kept"), FOREIGN)
def test_foreign_number_never_reaches_the_ledger_or_the_console(typed, _kept):
    assert redact_free_text(f"gọi lại theo số {typed} nhé") == "gọi lại theo số [SĐT] nhé"
    assert mask_phones(f"gọi {typed} nhé") == "gọi [SĐT] nhé"


@pytest.mark.parametrize(("typed", "_kept"), FOREIGN)
def test_pol003_uses_shared_detector(typed, _kept):
    assert has_phone_or_email(f"Người nhà để lại số {typed} để liên lạc")


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        # Số người đứng ngay sau số điện thoại không bị nuốt vào dấu che
        ("gọi +65 9000 0001 5 người kẹt", "gọi [SĐT] 5 người kẹt"),
        ("gọi +62 812 0000 000 12 người kẹt", "gọi [SĐT] 12 người kẹt"),
        # Số nước ngoài đứng cạnh số trong nước: hai dấu che, không để sót chữ số nào
        ("+65 9000 0001 0900000123", "[SĐT] [SĐT]"),
        ("+62 812 0000 000 0900 000 123", "[SĐT] [SĐT]"),
        ("+62 812 0000 00 090 0000 123", "[SĐT] [SĐT]"),
        ("0900000123 +65 9000 0001", "[SĐT] [SĐT]"),
        ("sdt+6590000001", "sdt[SĐT]"),
    ],
)
def test_words_around_a_foreign_number_are_kept(text, masked):
    assert redact_phones(text, PiiVault())[0] == masked


def test_vietnamese_number_stays_the_first_contact():
    vault = PiiVault()
    _, refs = redact_phones("anh ở xa +65 9000 0001, chủ nhà 0900000123", vault)
    assert [vault.reveal(r) for r in refs] == ["0900000123", "+6590000001"]


@pytest.mark.parametrize(
    "raw",
    [
        "0900000123",
        "+84 900 000 123",
        "0084 900 000 123",
        "(+84) 900000123",
        "+84 (0) 900 000 123",
        "84900000123",
    ],
)
def test_vn_redaction_never_narrower(raw):
    vault = PiiVault()
    text, refs = redact_phones(f"gọi {raw} nhé", vault)
    assert text == "gọi [SĐT] nhé"
    assert [vault.reveal(r) for r in refs] == ["0900000123"]


def test_vn_phone_hash_unchanged():
    """Khóa liên lạc của số Việt Nam đã lưu không đổi (băm tính ở c2bd9000); hai cách viết một số nước ngoài ra một khóa."""
    assert phone_hash("+84 900 000 123", b"test-key") == "c7d21094356ccd6175fbb3c41ae86336"
    vault = PiiVault()
    assert vault.store("+62 812 0000 0000") == vault.store("0062 812 0000 0000")


@pytest.mark.parametrize(
    "text",
    [
        "vị trí +12.88912, +109.25734",
        "vị trí +12.889123456, +109.257345678",
        "vị trí +20.98765432,+105.84123456",
        "vị trí +20.98765432 +105.84123456",
        "https://maps.example/?q=+12.8891234,+109.2573456",
        "hỗ trợ +50.000.000 đồng, +200.500.000đ",
        "tiền về +20.000.000.000 và +61.500.000.000",
        "chuyển +341.500.000 VND",
        "lúc 17h00 30-11-2025 120 người",
        "từ 08:00 62 người, 08:30 81 người chờ",
        "nước +2.5 m, thêm +300 người",
        "2025-11-19T08:00:00+07:00",
        "mã inc-0062812345, inc-0065900000, plan-0044770090",
        "mã plus code 7P2X8X2V+QH",
    ],
)
def test_other_numbers_with_a_plus_or_two_zeros_are_not_phones(text):
    assert redact_phones(text, PiiVault()) == (text, [])
    assert not has_phone_or_email(text)


@pytest.mark.parametrize("text", ["lúc 17:00 20-11-2025 có 12 người", "giá 1,006,281,234,567 đồng"])
def test_dates_and_amounts_the_cloud_rule_blocks_are_still_not_masked(text):
    """Lưới rộng của POL-003 chặn nhầm các dạng này từ trước, có chủ ý; cổng tiếp nhận thì không che."""
    assert redact_phones(text, PiiVault()) == (text, [])


def test_fingerprint_ignores_a_foreign_number():
    said = "nhà em bốn người kẹt trên gác thôn Mỹ Xuân"
    assert (
        fingerprint(f"{said} +62 812 0000 0000") == fingerprint(f"{said} +65 9000 0001") == fingerprint(said)
    )

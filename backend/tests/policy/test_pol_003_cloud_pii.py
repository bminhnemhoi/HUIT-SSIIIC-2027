import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_003_cloud_pii import evaluate


def _a(text):
    return ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": text}
    )


def test_unmasked_phone_blocked():
    assert evaluate(_a("goi 0900 000 123 nhe")).verdict == Verdict.CHAN


def test_unmasked_email_blocked():
    assert evaluate(_a("mail a@example.com")).verdict == Verdict.CHAN


def test_masked_text_allowed():
    assert evaluate(_a("goi [SĐT] nhe, nha co 5 nguoi")).verdict == Verdict.CHO_PHEP


def test_edge_ages_and_counts_are_not_phones():
    assert evaluate(_a("ba 85 tuoi, nuoc cao 1.5m, 2025")).verdict == Verdict.CHO_PHEP


def test_phone_split_by_an_invisible_character_is_blocked():
    # Dán từ Zalo hay Facebook: dấu cách độ rộng 0 (U+200B) hay WORD JOINER (U+2060) chen giữa các chữ số
    for mark in ("\u200b", "\u2060", "\ufeff"):
        assert evaluate(_a(f"goi 0900{mark}000123 nhe")).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "mark",
    # Không thuộc Cf nhưng máy bỏ qua khi hiển thị (Default_Ignorable_Code_Point), và hai ký tự nhìn như khoảng trống
    [
        "\u034f",
        "\u115f",
        "\u17b4",
        "\u180b",
        "\u3164",
        "\ufe00",
        "\ufe0f",
        "\uffa0",
        "\U000e0100",
        "\u2800",
        "\u20e3",
    ],
)
def test_phone_split_by_an_ignorable_or_blank_character_is_blocked(mark):
    assert evaluate(_a(f"goi 0900{mark}000123 nhe")).verdict == Verdict.CHAN


def test_phone_typed_as_keycap_emoji_digits_is_blocked():
    keycaps = "".join(f"{d}\ufe0f\u20e3" for d in "0900000123")  # "0️⃣9️⃣0️⃣…"
    assert evaluate(_a(f"goi {keycaps} nhe")).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "raw",
    [
        "0900 - 000 - 125",
        "0900  000 126",
        "0900/000/127",
        "0900,000,123",
        "+84 (0) 900 000 123",
        "0084 900 000 123",
        "0257 3823 456",  # máy bàn
        "(0257) 3823 456",
    ],
)
def test_phone_formats_the_old_pattern_missed_are_blocked(raw):
    """Rà soát sau khi gộp #27 với #46: các dạng này từng tới LLM đám mây nguyên văn (POL-003 cho phép)."""
    assert evaluate(_a(f"Nhà bà Lan kẹt trên mái, gọi {raw} nhé")).verdict == Verdict.CHAN


def test_coordinates_are_not_phones():
    assert evaluate(_a("kẹt trên mái 12.8896, 109.2570 và 12,8896; 109,2570")).verdict == Verdict.CHO_PHEP

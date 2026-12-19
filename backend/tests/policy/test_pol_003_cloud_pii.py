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


@pytest.mark.parametrize("raw", ["(090) 0000123", "0900  000123", "+84 (0) 900000123", "(+84) 900000123"])
def test_unmasked_phone_in_less_common_formats_blocked(raw):
    assert evaluate(_a(f"goi {raw} nhe")).verdict == Verdict.CHAN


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


# --- F18 T031 (AC-F18-16): số máy bàn đầu 02, số viết chữ "O" thay số 0, danh xưng kèm tên riêng thì CHAN; văn đã che
# thì CHO_PHEP. Chỉ số tổng hợp. Ngày 11/12/2026 đo trên mã hiện tại: máy bàn đã bị chặn; chữ "O" và danh xưng kèm tên
# còn lọt. Chữ "O" đã chặn từ #134 (F06 T014); danh xưng kèm tên chờ T038, tức là dùng mô-đun mẫu dùng chung ``policy/pii_patterns.py`` của PR #16 (feat/goong-geo)
# sau khi nhánh đó gộp, để không định nghĩa mẫu lần hai. Khi T038 xong, xfail strict sẽ đỏ và nhắc bỏ đánh dấu.
_T038 = pytest.mark.xfail(strict=True, reason="T038: chờ policy/pii_patterns.py của PR #16 gộp")


@pytest.mark.parametrize("text", ["goi so may ban 028 3823 4567", "goi 0236.3823.456 nhe", "(0257) 3823 456"])
def test_landline_o_for_zero_and_names_blocked(text):
    assert evaluate(_a(text)).verdict == Verdict.CHAN


@pytest.mark.parametrize("text", ["goi O900000123", "so O9OO OOO 123 nha"])
def test_phone_written_with_letter_o_blocked(text):
    assert evaluate(_a(text)).verdict == Verdict.CHAN


@_T038
@pytest.mark.parametrize(
    "text", ["nha ba Lan o thon My Xuan", "bà Lan kẹt trên mái", "anh Tuấn đang ôm con trên nóc"]
)
def test_honorific_with_name_blocked(text):
    assert evaluate(_a(text)).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "text",
    ["gọi [SĐT], nhà [TÊN] thôn Mỹ Xuân kẹt trên mái", "bà con thôn Mỹ Xuân kẹt", "ông bà 80 tuổi nằm liệt"],
)
def test_masked_names_and_kinship_words_allowed(text):
    assert evaluate(_a(text)).verdict == Verdict.CHO_PHEP


# --- F21 T026 (AC-F21-12, FR-013): ảnh người dân không bao giờ đi tới mô hình đặt ở nước ngoài, kể cả khi đã che chữ.
@pytest.mark.parametrize(
    "payload",
    [
        {"text": "goi [SĐT] nhe", "images": ["aGluaA=="]},  # danh sách ảnh base64 đi kèm văn bản đã che
        {"text": "anh hien truong: data:image/jpeg;base64,/9j/4AAQ"},  # ảnh nhúng trong chuỗi
        {"text": "xem anh", "image_ids": ["img_0001"]},  # mã ảnh trong kho: tra ra được byte ảnh
        {"text": "DATA:IMAGE/PNG;BASE64,iVBORw0K"},
    ],
)
def test_cloud_call_with_image_blocked(payload):
    action = ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload=payload
    )
    verdict = evaluate(action)
    assert verdict.verdict == Verdict.CHAN
    assert "ảnh" in verdict.reason_vi


def test_empty_image_list_is_not_an_image():
    action = ProposedAction(
        action="GOI_LLM_DAM_MAY",
        actor_kind=ActorKind.SYSTEM,
        actor_id="s",
        payload={"text": "goi [SĐT] nhe", "images": [], "image_ids": []},
    )
    assert evaluate(action).verdict == Verdict.CHO_PHEP
